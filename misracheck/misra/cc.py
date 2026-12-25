"""Finding a C compiler, also where Windows installers put one without adding it to PATH."""

import glob
import importlib.util
import os
import shutil
import site
import subprocess

# gcc and clang in the usual install folders; %NAME% is taken from the environment
PLACES = [
    r"C:\msys64\ucrt64\bin\gcc.exe", r"C:\msys64\mingw64\bin\gcc.exe", r"C:\msys64\clang64\bin\clang.exe",
    r"C:\mingw64\bin\gcc.exe", r"C:\winlibs*\mingw64\bin\gcc.exe", r"C:\w64devkit\bin\gcc.exe",
    r"C:\TDM-GCC-64\bin\gcc.exe", r"C:\Strawberry\c\bin\gcc.exe", r"C:\Qt\Tools\mingw*\bin\gcc.exe",
    r"%ProgramData%\mingw64\mingw64\bin\gcc.exe", r"%ProgramData%\chocolatey\bin\gcc.exe",
    r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*\mingw64\bin\gcc.exe",
    r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*\w64devkit\bin\gcc.exe",
    r"%LOCALAPPDATA%\Programs\CLion*\bin\mingw\bin\gcc.exe",
    r"%USERPROFILE%\scoop\apps\*\current\bin\gcc.exe",
    r"%ProgramFiles%\CodeBlocks\MinGW\bin\gcc.exe", r"%ProgramFiles%\mingw-w64\*\mingw64\bin\gcc.exe",
    r"%ProgramFiles%\JetBrains\CLion*\bin\mingw\bin\gcc.exe",
    r"%ProgramFiles(x86)%\Dev-Cpp\MinGW64\bin\gcc.exe", r"%ProgramFiles%\Embarcadero\Dev-Cpp\TDM-GCC-64\bin\gcc.exe",
    r"C:\MinGW\bin\gcc.exe", r"%ProgramFiles(x86)%\CodeBlocks\MinGW\bin\gcc.exe",
]
VSWHERE = r"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
INSTALL = ("python3" if os.name != "nt" else "py -3" if shutil.which("py") else "python") + " -m pip install ziglang"


class Compiler(object):
    """How a compiler is started. argv: command, env: its environment (None: this one), bits: of its programs."""

    def __init__(self, argv, name=None, env=None, bits=None):
        self.argv, self.env, self.bits = list(argv), env, bits
        self.name = name or os.path.basename(argv[0])
        self.msvc = os.path.splitext(os.path.basename(argv[0]))[0].lower() == "cl"


def quiet():
    """No console window for the compiler when started from the GUI on Windows."""
    return {"creationflags": 0x08000000} if os.name == "nt" else {}


def output(argv, env=None):
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                           timeout=60, **quiet())
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None


def gnu(path):
    """gcc or clang at path, None if it does not start."""
    env = None
    if os.name == "nt":             # gcc needs the DLLs next to it
        env = dict(os.environ, PATH=os.path.dirname(path) + os.pathsep + os.environ.get("PATH", ""))
        target = output([path, "-dumpmachine"], env)
        if target is None:
            return None
        return Compiler([path], env=env, bits=64 if target.startswith(("x86_64", "aarch64")) else 32)
    return Compiler([path])


def zig():
    """The compiler in the Python package "ziglang", or an installed zig."""
    importlib.invalidate_caches()               # it may have been installed a moment ago
    spec = importlib.util.find_spec("ziglang")
    folders = [os.path.dirname(spec.origin)] if spec and spec.origin else []
    try:                                        # a user folder made after the start is not on sys.path
        folders.append(os.path.join(site.getusersitepackages(), "ziglang"))
    except (AttributeError, TypeError):
        pass
    paths = [os.path.join(d, "zig.exe" if os.name == "nt" else "zig") for d in folders]
    path = next((p for p in paths if os.path.exists(p)), None) or shutil.which("zig")
    # without the traps that zig adds and gcc does not
    return Compiler([path, "cc", "-fno-sanitize=undefined"], "zig cc") if path else None


def visual_studio():
    """cl of the newest Visual Studio or Build Tools, with the environment that its vcvars64.bat sets."""
    text = output([os.path.expandvars(VSWHERE), "-latest", "-products", "*", "-requires",
                   "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath", "-utf8"])
    bat = os.path.join((text or "").strip(), "VC", "Auxiliary", "Build", "vcvars64.bat")
    if not text or not os.path.exists(bat):
        return None
    # a string, because cmd has its own quoting rules
    text = output('cmd /s /u /c ""%s" >nul 2>nul && set"' % bat)
    env = {}
    for line in (text or "").replace("\0", "").splitlines():
        k, eq, v = line.partition("=")
        if eq and k:
            env[k.upper()] = v
    path = shutil.which("cl", path=env.get("PATH", ""))
    return Compiler([path], env=env, bits=64) if path else None


def candidates():
    for n in ("gcc", "clang", "cc"):
        p = shutil.which(n)
        if p:
            yield gnu(p)
    p = shutil.which("cl")
    if p and os.environ.get("INCLUDE"):         # a Visual Studio command prompt
        yield Compiler([p], bits=32 if os.environ.get("VSCMD_ARG_TGT_ARCH") == "x86" else 64)
    if os.name == "nt":
        for pattern in PLACES:
            for p in sorted(glob.glob(os.path.expandvars(pattern)), reverse=True):
                yield gnu(p)
        yield visual_studio()
    yield zig()


FOUND = []


def find_compiler():
    """A usable compiler or None. One for 64-bit programs is preferred. Remembered while it exists."""
    if FOUND and os.path.exists(FOUND[0].argv[0]):
        return FOUND[0]
    second = None
    for c in candidates():
        if c is None:
            continue
        if c.bits != 32:
            FOUND[:] = [c]
            return c
        second = second or c
    FOUND[:] = [second] if second else []
    return second


def named(text):
    """Compiler that the user named: a program, or a command such as "zig cc"."""
    path = shutil.which(text)
    if path is None and " " in text:
        first, rest = text.split(" ", 1)
        if shutil.which(first):
            return Compiler([shutil.which(first)] + rest.split(), text)
    if path is None:
        raise ValueError("compiler not found: %s" % text)
    c = Compiler([path])
    return c if c.msvc else gnu(path) or c


def host_platform(c=None):
    """Data model of the programs that the compiler makes."""
    if os.name != "nt":
        return "lp64"
    return "ilp32" if c is not None and c.bits == 32 else "llp64"
