"""Graphical interface: a page in the browser, served by this program on this computer only."""

import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import VERSION, report
from .catalog import SelectionError, select, sort_key
from .cc import INSTALL, find_compiler
from .cli import CONFIG_NAME, big_stack
from .config import Config
from .engine import Project
from .testwrite import TestSuite
from .typesys import PLATFORMS

IDLE = 15 * 60          # seconds without a sign of life from the page
TITLES = {"tr": {"ilp32": "32 bit mikrodenetleyici (int 32, long 32, gösterici 32)",
                 "arm32": "ARM Cortex-M (char işaretsiz)", "lp64": "64 bit Linux/macOS", "llp64": "64 bit Windows"},
          "en": {k: p.title for k, p in PLATFORMS.items()}}
HEAD = {"tr": ("Bu klasörde .c dosyası bulunamadı.", "Klasör bulunamadı: %s", "Bir işlem zaten çalışıyor.",
               "Bilinmeyen kural: %s"),
        "en": ("No .c file was found in this folder.", "Folder not found: %s", "A job is already running.",
               "Unknown guideline: %s")}


class Failure(Exception):
    """Message for the user."""


class App(object):
    def __init__(self, project=None):
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.job = {"state": "idle"}
        self.stop = threading.Event()
        self.result, self.out, self.project = None, None, project
        self.seen = time.time()
        self.lang = "tr"
        self.kept = {"check": None, "tests": None, "key": None}

    def say(self, i, *a):
        return HEAD[self.lang][i] % a if a else HEAD[self.lang][i]

    # -- requests --------------------------------------------------------------------------
    def do_meta(self, d):
        self.lang = "en" if d.get("lang") == "en" else "tr"
        cc = find_compiler()
        return {"version": VERSION, "rules": report.rule_list(self.lang), "project": self.project,
                "platforms": [{"id": k, "title": TITLES[self.lang][k]} for k in ("ilp32", "arm32", "lp64", "llp64")],
                "compiler": cc.name if cc else None, "install": INSTALL}

    def do_ping(self, d):
        return {}

    def do_browse(self, d):
        path = os.path.abspath(os.path.expanduser(d.get("path") or "~"))
        while not os.path.isdir(path):              # nearest folder that exists
            up = os.path.dirname(path)
            if up == path:
                path = os.path.expanduser("~")
                break
            path = up
        dirs, n = [], 0
        try:
            for e in os.scandir(path):
                try:
                    if e.is_dir():
                        if not e.name.startswith((".", "$")):
                            dirs.append(e.name)
                    elif e.name.lower().endswith(".c"):
                        n += 1
                except OSError:
                    pass
        except OSError as e:
            raise Failure(str(e))
        up = os.path.dirname(path)
        drives = []
        if os.name == "nt" and up == path:
            drives = [c + ":\\" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c + ":\\" != path and os.path.exists(c + ":\\")]
        return {"path": path, "parent": up if up != path else None, "dirs": sorted(dirs, key=str.lower),
                "drives": drives, "sources": n, "sep": os.sep}

    def folder(self, path):
        path = os.path.abspath(os.path.expanduser((path or "").strip().strip('"')))
        if not os.path.isdir(path):
            raise Failure(self.say(1, path))
        return path

    def do_project(self, d):
        path = self.folder(d.get("project"))
        out = {"project": path, "out": os.path.join(path, "misracheck_out"), "config": None, "ids": []}
        f = os.path.join(path, CONFIG_NAME)
        if os.path.exists(f):
            try:
                cfg = Config.load(f)
                out["ids"] = sorted(select(cfg.rules, cfg.exclude_rules), key=sort_key)
            except (ValueError, OSError) as e:
                raise Failure("%s: %s" % (CONFIG_NAME, e))
            out["config"] = {k: getattr(cfg, k) for k in Config.DEFAULTS}
        return out

    def do_select(self, d):
        try:
            return {"ids": sorted(select(str(d.get("rules", ""))), key=sort_key)}
        except SelectionError as e:
            raise Failure(self.say(3, e))

    def do_save(self, d):
        path = os.path.join(self.folder(d.get("project")), CONFIG_NAME)
        cfg = Config(**d["config"])
        old = {}
        if os.path.exists(path):                    # options the page does not show stay as they are
            try:
                with open(path, encoding="utf-8") as f:
                    old = json.load(f)
            except (ValueError, OSError):
                old = {}
        new = {k: v for k, v in old.items() if k in Config.DEFAULTS and k not in d["config"] and k != "exclude_rules"}
        new.update({k: getattr(cfg, k) for k in d["config"] if getattr(cfg, k) != Config.DEFAULTS[k] or k == "lang"})
        with open(path, "w", encoding="utf-8") as f:
            json.dump(new, f, ensure_ascii=False, indent=2)
            f.write("\n")
        return {"path": path}

    def do_start(self, d):
        project = self.folder(d.get("project"))
        out = (d.get("out") or "").strip().strip('"') or os.path.join(project, "misracheck_out")
        out = os.path.abspath(os.path.join(project, os.path.expanduser(out)))
        base = {}
        f = os.path.join(project, CONFIG_NAME)
        if os.path.exists(f):                       # e.g. bool_types, which the page does not show
            try:
                cfg = Config.load(f)
                base = {k: getattr(cfg, k) for k in Config.DEFAULTS if k != "exclude_rules"}
            except (ValueError, OSError):
                base = {}
        base.update(d["config"])
        cfg = Config(**base)
        try:
            rel = os.path.relpath(out, project)
        except ValueError:                          # another drive on Windows
            rel = ".."
        if not rel.startswith("..") and rel != ".":
            cfg.exclude = cfg.exclude + [rel.replace(os.sep, "/")]
        with self.lock:
            if self.job["state"] == "running":
                raise Failure(self.say(2))
            self.job = {"state": "running", "done": 0, "total": 0, "text": ""}
        self.stop.clear()
        threading.Thread(target=self.work, args=(d.get("job"), project, out, cfg, bool(d.get("run"))),
                         daemon=True).start()
        return {}

    def do_cancel(self, d):
        self.stop.set()
        return {}

    def do_status(self, d):
        return dict(self.job)

    def do_result(self, d):
        return dict(self.result or {})

    def do_open(self, d):
        if not self.out or not os.path.isdir(self.out):
            raise Failure(self.say(1, self.out or ""))
        if os.name == "nt":
            os.startfile(self.out)
        else:
            tool = "open" if sys.platform == "darwin" else shutil.which("xdg-open")
            if not tool:
                raise Failure(self.out)
            subprocess.Popen([tool, self.out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {}

    # -- the job itself --------------------------------------------------------------------------
    def progress(self, done, total, text):
        self.job = {"state": "running", "done": done, "total": total, "text": text}

    def work(self, kind, project, out, cfg, run):
        try:
            state = big_stack(lambda: self.job_body(kind, project, out, cfg, run))
        except Failure as e:
            state = {"state": "error", "error": str(e)}
        except (ValueError, OSError) as e:
            state = {"state": "error", "error": str(e)}
        except Exception as e:                      # a defect of the tool must not freeze the page
            import traceback
            traceback.print_exc()
            state = {"state": "error", "error": "%s: %s" % (type(e).__name__, e)}
        self.job = state

    def job_body(self, kind, project, out, cfg, run):
        cancelled = self.stop.is_set
        key = (project, cfg.lang)
        if self.kept["key"] != key:
            self.kept = {"check": None, "tests": None, "key": key}
        if kind == "tests":
            s = TestSuite([project], cfg)
            if not s.project.sources:
                raise Failure(self.say(0))
            s.generate(self.progress, cancelled)
            if cancelled():
                return {"state": "idle"}
            folder = os.path.join(out, "tests")
            s.write(folder)
            if run:
                s.run(progress=self.progress)
            data = self.kept["tests"] = s.data()
            self.result = {"tests": data, "out": folder}
        else:
            p = Project([project], cfg)
            if not p.sources:
                raise Failure(self.say(0))
            p.run(self.progress, cancelled)
            if cancelled():
                return {"state": "idle"}
            data = self.kept["check"] = report.analysis(p, cfg.lang)
            self.result = {"check": data, "out": out}
        report.write(out, report.bundle(self.kept["check"], self.kept["tests"], cfg.lang))
        self.out = out
        return {"state": "done"}


def handler(app, server_box):
    class Handler(BaseHTTPRequestHandler):
        server_version = "misracheck"
        sys_version = ""

        def log_message(self, *a):
            pass

        def allowed(self):
            """Only pages opened from this very address; keeps other web sites out (DNS rebinding)."""
            port = self.server.server_address[1]
            return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)

        def send(self, code, body, kind):
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path, _, query = self.path.partition("?")
            if not self.allowed() or path != "/" or query != "t=" + app.token:
                return self.send(404, b"not found", "text/plain")
            with open(os.path.join(report.HERE, "web", "app.html"), encoding="utf-8") as f:
                page = f.read().replace("/*TOKEN*/", app.token, 1)
            return self.send(200, page.encode("utf-8"), "text/html")

        def do_POST(self):
            def answer(code, data):
                self.send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json")
            if not self.allowed() or not secrets.compare_digest(self.headers.get("X-Token", ""), app.token):
                return answer(403, {"error": "forbidden"})
            app.seen = time.time()
            name = self.path[5:] if self.path.startswith("/api/") else ""
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 1 << 20:
                    return answer(413, {"error": "too large"})
                body = json.loads(self.rfile.read(n) or b"{}")
                if name == "quit":
                    answer(200, {})
                    server_box["quit"].set()
                    return None
                f = getattr(app, "do_" + name, None) if name.isalpha() else None
                if f is None or not isinstance(body, dict):
                    return answer(404, {"error": "unknown request"})
                return answer(200, f(body))
            except (Failure, ValueError, KeyError, OSError) as e:
                return answer(400, {"error": str(e)})
    return Handler


def open_window(url):
    """A window of its own when Edge or Chrome is there, else a tab of the default browser."""
    if os.name == "nt":
        roots = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
        for tail in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            for r in roots:
                exe = os.path.join(r, tail)
                if r and os.path.exists(exe):
                    try:
                        subprocess.Popen([exe, "--app=" + url, "--window-size=1360,900"])
                        return
                    except OSError:
                        pass
    webbrowser.open(url)


def serve(port=0, browser=True, project=None):
    app, box = App(project), {"quit": threading.Event()}
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(app, box))
    server.daemon_threads = True
    url = "http://127.0.0.1:%d/?t=%s" % (server.server_address[1], app.token)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("misracheck %s\n%s" % (VERSION, url))
    print("Bu pencere açık kaldıkça program çalışır. Kapatmak için: Ctrl+C / "
          "The program runs while this window is open. Ctrl+C to stop.", flush=True)
    if browser:
        open_window(url)
    try:
        while not box["quit"].wait(5):
            if time.time() - app.seen > IDLE and app.job["state"] != "running":
                break
    except KeyboardInterrupt:
        pass
    app.stop.set()
    server.shutdown()
    return 0
