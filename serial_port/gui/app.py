"""Sends and receives the packets of serial_port.c over a COM port.

    python app.py

Needs only Python 3.8+ with tkinter, no extra packages.
"""
import csv
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import comport
from demo import DemoPort
from link import LINE, SENT, Link
from packet import (CRC, CRC_SIZE, CRCS, DAMAGES, DATA_OFFSET, HEADER_SIZE, INCOMPLETE, LENGTH, NOISE, VALID, Crc32, Format,
                    parse_hex, to_hex, to_text)

TITLE = "Seri Port Aracı"
INK, MUTED, GOOD, BAD = "#1d2733", "#66717e", "#1b7f4b", "#b3261e"
BG, PANEL, LINE_COLOR, ACCENT = "#eef1f4", "#ffffff", "#cfd6dd", "#1f5fa8"
MAX_ROWS = 20000                    # rows kept in the list
SHOWN_BYTES = 64                    # bytes in one row of the list, all of them are in the details

DEMO = "DEMO – kart gerekmez, simülasyon"
CUSTOM = "Özel"
ORDERS = {"MSB önce": "big", "LSB önce": "little"}
CRC_FROM = {"Header + length + data": 0, "Length + data": HEADER_SIZE, "Yalnız data": DATA_OFFSET}
RESULTS = {VALID: "Geçerli", NOISE: "Gürültü", LENGTH: "Length hatası", CRC: "CRC hatası", INCOMPLETE: "Yarım paket",
           LINE: "Hat hatası", SENT: "Gönderildi"}
ERRORS = (NOISE, LENGTH, CRC, INCOMPLETE, LINE)
SHOW = {"Hepsi": tuple(RESULTS), "Alınan": (VALID,) + ERRORS, "Gönderilen": (SENT,), "Hatalar": ERRORS}
CHOICES = {"bits": ("8", "7", "6", "5"), "parity": comport.PARITIES, "stop": comport.STOP_BITS, "flow": comport.FLOWS,
           "order": tuple(ORDERS), "crc": (*CRCS, CUSTOM), "crc_from": tuple(CRC_FROM), "mode": ("Hex", "Metin"),
           "damage": tuple(DAMAGES), "show": tuple(SHOW)}

# Everything the user can set, saved when the program is closed. The packet settings fit UART0 in serial_port_config.c.
SETTINGS = {
    "port": "", "baud": "115200", "bits": "8", "parity": "Yok", "stop": "1", "flow": "Yok",
    "tx_header": "AA 55 01", "rx_header": "AA 55 02", "order": "MSB önce", "rx_min": "1", "rx_max": "1024",
    "crc": next(iter(CRCS)), "crc_poly": "04C11DB7", "crc_start": "FFFFFFFF", "crc_xor": "FFFFFFFF", "crc_reflected": "1",
    "crc_from": "Header + length + data", "idle": "200",
    "mode": "Hex", "data": to_hex(range(16)), "plain": "0", "damage": "Yok", "repeat": "0", "period": "100", "show": "Hepsi",
}


def settings_file():
    return Path(os.environ.get("APPDATA") or Path.home() / ".config") / "SeriPortAraci" / "ayarlar.json"


def read_number(text, label, low, high):
    try:
        number = int(text)
    except ValueError:
        number = None
    if number is None or not low <= number <= high:
        raise ValueError(f"{label} {low} ile {high} arasında bir sayı olmalı")
    return number


def clock(seconds, pattern="%H:%M:%S"):
    return time.strftime(pattern, time.localtime(seconds)) + f".{int(seconds % 1 * 1000):03d}"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(TITLE)
        self.scale = self.winfo_fpixels("1i") / 96          # 1.0 on a display without scaling
        width = min(self._px(1260), self.winfo_screenwidth())
        height = min(self._px(800), self.winfo_screenheight() - self._px(100))      # room for title and task bar
        self.geometry(f"{width}x{height}")
        self.minsize(min(width, self._px(1120)), min(height, self._px(640)))
        self.link = None                    # set while connected
        self.format, self.idle, self.format_key = Format(), 0.2, None       # the last valid packet settings
        self.job, self.job_key = None, None     # what the send button sends
        self.repeating = False
        self.rows, self.next_row = {}, 0    # row in the list -> Record, also of rows that are filtered out
        self.counts = dict.fromkeys(RESULTS, 0)
        self.bytes = {"TX": 0, "RX": 0}
        self.last_line_error = None
        self.refresh_pending = False
        self.posts = queue.SimpleQueue()    # functions of other threads to be called in this one
        self.vars = {name: tk.StringVar(value=value) for name, value in SETTINGS.items()}
        self._load_settings()
        self._style()
        self._build()
        for var in self.vars.values():
            var.trace_add("write", self._changed)
        self.bind("<F5>", lambda e: self.send())
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self._refresh()
        self._show_connection()
        self._pump()

    def _px(self, size):
        return round(size * self.scale)

    # ------------------------------------------------------------- settings
    def _load_settings(self):
        try:
            saved = json.loads(settings_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        for name, var in self.vars.items():
            value = saved.get(name) if isinstance(saved, dict) else None
            if isinstance(value, str) and value in CHOICES.get(name, (value,)):
                var.set(value)
        if not self.vars["port"].get():
            self.vars["port"].set(self._ports()[0])

    def _save_settings(self):
        try:
            settings_file().parent.mkdir(parents=True, exist_ok=True)
            values = {name: var.get() for name, var in self.vars.items() if name != "damage"}      # damage packets only on purpose
            settings_file().write_text(json.dumps(values, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:                     # not worth a message while closing
            pass

    # ----------------------------------------------------------------- look
    def _style(self):
        for name in ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkMenuFont"):
            tkfont.nametofont(name).configure(size=10)
        self.bold = tkfont.nametofont("TkDefaultFont").copy()
        self.bold.configure(weight="bold")
        self.mono = tkfont.nametofont("TkFixedFont").copy()
        self.mono.configure(size=10)
        self.configure(background=BG)
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=INK, bordercolor=LINE_COLOR, lightcolor=PANEL, darkcolor=LINE_COLOR,
                    troughcolor="#e1e6ea", focuscolor=ACCENT)
        s.configure("TButton", padding=(10, 5), background=PANEL, borderwidth=1, relief="solid", width=0)
        s.map("TButton", background=[("disabled", BG), ("active", "#e6eef7")], foreground=[("disabled", "#9aa4ae")])
        s.configure("Main.TButton", background=ACCENT, foreground="white")
        s.map("Main.TButton", background=[("disabled", "#b9c6d4"), ("active", "#184c88")], foreground=[("disabled", "#eef1f4")])
        s.configure("TLabelframe", relief="solid", borderwidth=1)
        s.configure("TLabelframe.Label", font=self.bold)
        row = tkfont.nametofont("TkDefaultFont").metrics("linespace") + 6
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, rowheight=row, borderwidth=1)
        s.map("Treeview", background=[("selected", "#d5e4f5")], foreground=[("selected", INK)])
        s.configure("Treeview.Heading", background="#e4e9ed", padding=(6, 4), relief="flat")
        for name in ("TEntry", "TCombobox"):
            s.configure(name, fieldbackground=PANEL, padding=3)
            s.map(name, fieldbackground=[("disabled", BG), ("readonly", PANEL)], foreground=[("disabled", MUTED)],
                  selectbackground=[("readonly", PANEL)], selectforeground=[("readonly", INK)])
        s.configure("TCombobox", arrowsize=self._px(14))
        s.configure("TScrollbar", arrowsize=self._px(14))
        for name in ("TCheckbutton", "TRadiobutton"):
            s.configure(name, indicatorsize=self._px(10))
            s.map(name, background=[("active", BG)])
        s.configure("Muted.TLabel", foreground=MUTED)
        s.configure("Bad.TLabel", foreground=BAD)

    def _text(self, master, height, **options):
        return tk.Text(master, height=height, font=self.mono, wrap="word", relief="flat", borderwidth=0, foreground=INK, background=PANEL,
                       highlightthickness=1, highlightbackground=LINE_COLOR, highlightcolor=ACCENT, padx=6, pady=4, **options)

    def _build(self):
        self._build_connection()
        status = ttk.Frame(self, padding=(12, 4))
        status.pack(side="bottom", fill="x")
        self.status_label = ttk.Label(status, style="Muted.TLabel")
        self.status_label.pack(side="left")
        self.bytes_label = ttk.Label(status, style="Muted.TLabel")
        self.bytes_label.pack(side="right")
        left = ttk.Frame(self, padding=(10, 0, 0, 0))
        left.pack(side="left", fill="y")
        right = ttk.Frame(self, padding=(10, 0))
        right.pack(side="left", fill="both", expand=True)
        self._build_packet(left)
        self._build_counts(left)
        self._build_send(right)
        self._build_list(right)

    def _build_connection(self):
        bar = ttk.Frame(self, padding=10)
        bar.pack(fill="x")
        self.port_widgets = []
        for label, name, width in (("Port", "port", 34), ("Baud rate", "baud", 9), ("Veri biti", "bits", 3), ("Parite", "parity", 6),
                                   ("Dur biti", "stop", 4), ("Akış kontrolü", "flow", 9)):
            cell = ttk.Frame(bar)
            cell.pack(side="left", padx=(0, 10))
            ttk.Label(cell, text=label, style="Muted.TLabel").pack(anchor="w")
            box = ttk.Combobox(cell, textvariable=self.vars[name], values=CHOICES.get(name, comport.BAUD_RATES), width=width)
            box.pack()
            self.port_widgets.append(box)
        self.port_widgets[0].configure(postcommand=lambda: self.port_widgets[0].configure(values=self._ports()))
        self.connect_button = ttk.Button(bar, style="Main.TButton", command=self.toggle_connection)
        self.connect_button.pack(side="left", anchor="s")
        self.state_label = ttk.Label(bar, font=self.bold)
        self.state_label.pack(side="right", anchor="s", pady=(0, 6))

    def _build_packet(self, master):
        box = ttk.LabelFrame(master, text="Paket ayarları", padding=10)
        box.pack(fill="x")
        self.crc_rows = []

        def add(label, *widgets, hint=""):
            row = box.grid_size()[1]
            text = ttk.Label(box, text=label)
            text.grid(row=row, column=0, sticky="w", padx=(0, 10), pady=3)
            cell = ttk.Frame(box)
            cell.grid(row=row, column=1, sticky="ew", pady=3)
            for make in widgets:
                make(cell).pack(side="left", padx=(0, 6))
            ttk.Label(cell, text=hint, style="Muted.TLabel").pack(side="left")
            return text, cell

        def entry(name, width):
            return lambda parent: ttk.Entry(parent, textvariable=self.vars[name], width=width)

        def choice(name, width=22):
            return lambda parent: ttk.Combobox(parent, textvariable=self.vars[name], values=CHOICES[name], width=width, state="readonly")

        add("Gönderilen header", entry("tx_header", 10), hint="kartta rxHeader")
        add("Beklenen header", entry("rx_header", 10), hint="kartta txHeader")
        add("Bayt sırası", choice("order", 10), hint="length ve CRC")
        add("Alınan data", entry("rx_min", 6), entry("rx_max", 6), hint="en az, en çok")
        add("CRC", choice("crc"))
        for label, name in (("Polinom", "crc_poly"), ("Başlangıç", "crc_start"), ("Son XOR", "crc_xor")):
            self.crc_rows += add(label, entry(name, 10), hint="hex")
        self.crc_rows += add("Bit sırası", lambda parent: ttk.Checkbutton(
            parent, variable=self.vars["crc_reflected"], onvalue="1", offvalue="0", text="ters çevrilmiş (reflected)"))
        add("CRC kapsamı", choice("crc_from"))
        add("Yarım paket", entry("idle", 6), hint="ms bayt gelmezse bırakılır")
        self.format_error = ttk.Label(box, style="Bad.TLabel", wraplength=self._px(300))
        self.format_error.grid(row=box.grid_size()[1], column=0, columnspan=2, sticky="w")

    def _build_counts(self, master):
        box = ttk.LabelFrame(master, text="Sayaçlar", padding=10)
        box.pack(fill="x", pady=(10, 0))
        box.columnconfigure(1, weight=1)
        self.count_labels = {}
        for row, (kind, text) in enumerate({**RESULTS, NOISE: "Gürültü (bayt)", VALID: "Geçerli paket"}.items()):
            ttk.Label(box, text=text).grid(row=row, column=0, sticky="w")
            self.count_labels[kind] = ttk.Label(box, text="0", font=self.bold)
            self.count_labels[kind].grid(row=row, column=1, sticky="e")

    def _build_send(self, master):
        box = ttk.LabelFrame(master, text="Gönder", padding=10)
        box.pack(fill="x")
        line = ttk.Frame(box)
        line.pack(fill="x")
        for mode in CHOICES["mode"]:
            ttk.Radiobutton(line, text=mode, value=mode, variable=self.vars["mode"], command=self._mode_chosen).pack(side="left", padx=(0, 10))
        ttk.Checkbutton(line, text="Paketsiz gönder", variable=self.vars["plain"], onvalue="1", offvalue="0").pack(side="left", padx=(10, 0))
        self.preview = ttk.Label(line, font=self.mono)
        self.preview.pack(side="right")
        self.data_text = self._text(box, 4, undo=True)
        self.data_text.insert("1.0", self.vars["data"].get())
        self.data_text.edit_reset()
        self.data_text.edit_modified(False)
        self.data_text.bind("<<Modified>>", self._data_modified)
        self.data_text.pack(fill="x", pady=6)
        line = ttk.Frame(box)
        line.pack(fill="x")
        self.send_button = ttk.Button(line, style="Main.TButton", command=self.send)
        self.send_button.pack(side="left", padx=(0, 14))
        ttk.Checkbutton(line, text="Tekrarla", variable=self.vars["repeat"], onvalue="1", offvalue="0").pack(side="left")
        ttk.Entry(line, textvariable=self.vars["period"], width=6).pack(side="left", padx=(6, 4))
        ttk.Label(line, text="ms").pack(side="left", padx=(0, 18))
        ttk.Label(line, text="Hata üret").pack(side="left", padx=(0, 6))
        self.damage_box = ttk.Combobox(line, textvariable=self.vars["damage"], values=CHOICES["damage"], width=19, state="readonly")
        self.damage_box.pack(side="left", padx=(0, 10))
        self.damage_label = ttk.Label(line, style="Muted.TLabel")
        self.damage_label.pack(side="left")

    def _build_list(self, master):
        line = ttk.Frame(master, padding=(0, 10, 0, 6))
        line.pack(fill="x")
        ttk.Label(line, text="Göster").pack(side="left", padx=(0, 6))
        box = ttk.Combobox(line, textvariable=self.vars["show"], values=CHOICES["show"], width=11, state="readonly")
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda e: self._fill_list())
        ttk.Button(line, text="CSV kaydet…", command=self.save_csv).pack(side="right")
        ttk.Button(line, text="Temizle", command=self.clear).pack(side="right", padx=(0, 6))
        self.details = self._text(master, 6, tabs=(self.mono.measure("Length   "),), state="disabled")
        self.details.tag_configure("muted", foreground=MUTED)
        self.details.pack(side="bottom", fill="x", pady=(6, 6))
        frame = ttk.Frame(master)
        frame.pack(fill="both", expand=True)
        columns = (("time", "Zaman", 100), ("way", "Yön", 80), ("result", "Sonuç", 150), ("size", "Boyut", 60),
                   ("data", "Data (hex)", 280), ("text", "Metin", 120))
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", selectmode="browse")
        for name, title, width in columns:
            anchor = "e" if name == "size" else "w"
            self.tree.heading(name, text=title, anchor=anchor)
            self.tree.column(name, width=self._px(width), minwidth=self._px(50), anchor=anchor, stretch=name in ("data", "text"))
        self.tree.tag_configure("sent", foreground=ACCENT)
        self.tree.tag_configure("error", foreground=BAD)
        bar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._show_details())
        self.tree.bind("<Double-1>", self._copy_to_send)
        self._show_details()

    # -------------------------------------------------------------- entries
    def _changed(self, *_):
        if not self.refresh_pending:
            self.refresh_pending = True
            self.after_idle(self._refresh)

    def _data_modified(self, _):
        if self.data_text.edit_modified():
            self.data_text.edit_modified(False)
            self.vars["data"].set(self.data_text.get("1.0", "end-1c"))

    def _set_data(self, text):
        self.data_text.delete("1.0", "end")
        self.data_text.insert("1.0", text)

    def _mode_chosen(self):
        """Converts the entry between hex and text."""
        text = self.data_text.get("1.0", "end-1c")
        try:
            if self.vars["mode"].get() == "Hex":
                self._set_data(to_hex(text.encode("utf-8")))
            else:
                self._set_data(parse_hex(text).decode("utf-8"))
        except ValueError:                  # also UnicodeDecodeError
            self._set_data("")

    def _read_format(self):
        get = {name: var.get() for name, var in self.vars.items()}
        headers = [parse_hex(get[name]) for name in ("tx_header", "rx_header")]
        if any(len(header) != HEADER_SIZE for header in headers):
            raise ValueError("Header 3 bayt olmalı, örnek: AA 55 01")
        low = read_number(get["rx_min"], "Alınan data en az", 1, 65535)
        high = read_number(get["rx_max"], "Alınan data en çok", low, 65535)
        idle = read_number(get["idle"], "Yarım paket bekleme süresi", 1, 60000)
        if get["crc"] == CUSTOM:
            numbers = [parse_hex(get[name]) for name in ("crc_poly", "crc_start", "crc_xor")]
            if any(len(number) != CRC_SIZE for number in numbers):
                raise ValueError("CRC değerleri 4 bayt hex olmalı, örnek: 04C11DB7")
            crc = (*(int.from_bytes(number, "big") for number in numbers), get["crc_reflected"] == "1")
        else:
            crc = CRCS[get["crc"]]
        return *headers, ORDERS[get["order"]], low, high, crc, CRC_FROM[get["crc_from"]], idle

    def _read_data(self):
        text = self.vars["data"].get()
        data = parse_hex(text) if self.vars["mode"].get() == "Hex" else text.encode("utf-8")
        if not data:
            raise ValueError("Gönderilecek data boş")
        if len(data) > 65535 and self.vars["plain"].get() == "0":
            raise ValueError(f"{len(data)} bayt length alanına sığmıyor, en çok 65535 olabilir")
        return data

    def _refresh(self):
        """Checks the entries and updates everything that depends on them."""
        self.refresh_pending = False
        for widget in self.crc_rows:
            widget.grid() if self.vars["crc"].get() == CUSTOM else widget.grid_remove()
        plain, damage = self.vars["plain"].get() == "1", self.vars["damage"].get()
        self.damage_box.configure(state="disabled" if plain else "readonly")
        self.damage_label.configure(text="" if plain or damage == "Yok" else f"Flag: {DAMAGES[damage][0]}")
        problem = ""
        try:
            key = self._read_format()
            if key != self.format_key:
                *settings, crc, crc_from, idle = key
                self.format, self.idle, self.format_key = Format(*settings, Crc32(*crc), crc_from), idle / 1000, key
                if self.link:
                    self.link.set_format(self.format, self.idle)
        except ValueError as e:
            problem = str(e)
        self.format_error.configure(text=problem)
        try:
            if problem:
                raise ValueError("Paket ayarları hatalı")
            data, period = self._read_data(), None
            if self.vars["repeat"].get() == "1":
                period = read_number(self.vars["period"].get(), "Tekrar süresi", 1, 3600000) / 1000
            self._set_job(data, plain, damage, period)
        except ValueError as e:
            self.job = self.job_key = None
            self.preview.configure(text=str(e), foreground=BAD)
        if self.repeating and self.vars["repeat"].get() == "0":
            self._stop_repeat()
        self._show_send_button()

    def _set_job(self, data, plain, damage, period):
        fmt = self.format
        if plain:
            text, note = f"{len(data)} bayt, header ve CRC eklenmez", "Paketsiz"
        else:
            raw = fmt.build(data)
            text = (f"{to_hex(raw[:HEADER_SIZE])} | {to_hex(raw[HEADER_SIZE:DATA_OFFSET])} | {len(data)} bayt data | "
                    f"{to_hex(raw[-CRC_SIZE:])}")
            note = "" if damage == "Yok" else damage
        self.preview.configure(text=text, foreground=MUTED)
        key = (data, plain, damage, period, self.format_key)
        if key != self.job_key:
            make = (lambda: (data, data)) if plain else (lambda: (DAMAGES[damage][1](fmt, data), data))
            self.job, self.job_key = (make, note, period), key
            if self.repeating and period:
                self.link.send(*self.job)

    # ----------------------------------------------------------- connection
    @staticmethod
    def _ports():
        return [f"{name} – {text}" if text else name for name, text in comport.list_ports()] + [DEMO]

    def toggle_connection(self):
        if self.link:
            self._disconnect()
            self.status("Bağlantı kapatıldı.")
            return
        get = {name: self.vars[name].get() for name in ("port", "bits", "parity", "stop", "flow")}
        name = get["port"].split(" – ")[0].strip()
        try:
            if not name:
                raise ValueError("Önce bir port seçin")
            baud = read_number(self.vars["baud"].get(), "Baud rate", 1, 100000000)
        except ValueError as e:
            self.error(e)
            return

        def work():                         # opening can take seconds, for example with Bluetooth
            try:
                port = DemoPort(lambda: self.format) if name == "DEMO" else comport.open_port(
                    name, baud, int(get["bits"]), get["parity"], get["stop"], get["flow"])
                self.posts.put(lambda: self._connected(port))
            except (OSError, ValueError) as e:
                self.posts.put(lambda e=e: (self._show_connection(), self.error(e)))

        parity = {"Yok": "N", "Tek": "O", "Çift": "E", "Mark": "M", "Space": "S"}[get["parity"]]
        self.connection = f"{name} bağlı" if name == "DEMO" else f"{name} bağlı, {baud} {get['bits']}{parity}{get['stop']}"
        self._show_connection(is_opening=True)
        threading.Thread(target=work, daemon=True).start()

    def _connected(self, port):
        self.link = Link(port, self.format, self.idle)
        self._show_connection()
        self.status("Bağlandı.")

    def _disconnect(self):
        self.repeating = False
        link, self.link = self.link, None
        link.close()
        self._show_connection()

    def _show_connection(self, is_opening=False):
        for widget in self.port_widgets:
            is_list = widget not in self.port_widgets[:2]
            widget.configure(state="disabled" if self.link or is_opening else "readonly" if is_list else "normal")
        self.connect_button.configure(text="Bağlantıyı kes" if self.link else "Bağlan", state="disabled" if is_opening else "normal")
        text, color = (self.connection, GOOD) if self.link else ("Bağlanıyor…" if is_opening else "Bağlı değil", MUTED)
        self.state_label.configure(text=f"● {text}", foreground=color)
        self._show_send_button()

    def _pump(self):
        """Handles what the other threads delivered."""
        self.after(40, self._pump)
        while not self.posts.empty():
            self.posts.get()()
        follow = self.tree.yview()[1] >= 1.0
        added = 0
        while self.link and added < 1000 and not self.link.records.empty():
            item = self.link.records.get()
            if isinstance(item, TimeoutError):
                self._stop_repeat()
                self.error(item)
            elif isinstance(item, OSError):
                self._disconnect()
                self.error(f"{item}\n\nBağlantı kapatıldı.")
            else:
                self._add(item)
                added += 1
        if added:
            self._show_counts()
            if follow:
                self.tree.yview_moveto(1.0)

    # ----------------------------------------------------------------- send
    def send(self):
        self._refresh()                     # an entry can have changed just before
        if self.repeating:
            self._stop_repeat()
        elif self.link and self.job:
            self.link.send(*self.job)
            self.repeating = self.job[2] is not None
        self._show_send_button()

    def _stop_repeat(self):
        if self.repeating:
            self.repeating = False
            self.link.stop_repeat()
        self._show_send_button()

    def _show_send_button(self):
        self.send_button.configure(text="Durdur (F5)" if self.repeating else "Gönder (F5)",
                                   state="normal" if self.link and (self.job or self.repeating) else "disabled")

    # ----------------------------------------------------------------- list
    @staticmethod
    def _cells(record, limit=None):
        sent = record.kind == SENT
        result = record.note if sent and record.note else RESULTS[record.kind]
        data = record.data or record.raw
        more = " …" if limit and len(data) > limit else ""
        return "PC → kart" if sent else "kart → PC", result, len(data), to_hex(data[:limit]) + more, to_text(data[:limit]) + more

    def _insert(self, row, record):
        if record.kind in SHOW[self.vars["show"].get()]:
            tag = "sent" if record.kind == SENT else "error" if record.kind in ERRORS else ""
            self.tree.insert("", "end", iid=row, values=(clock(record.time), *self._cells(record, SHOWN_BYTES)), tags=(tag,))

    def _add(self, record):
        self.counts[record.kind] += len(record.raw) if record.kind == NOISE else 1
        self.bytes["TX" if record.kind == SENT else "RX"] += len(record.raw)
        if record.kind == LINE:
            if record.note == self.last_line_error:     # a wrong baud rate causes one after the other
                return
            self.last_line_error = record.note
        elif record.kind == VALID:
            self.last_line_error = None
        self.rows[self.next_row] = record
        self._insert(self.next_row, record)
        self.next_row += 1
        if len(self.rows) > MAX_ROWS:
            old = list(self.rows)[:MAX_ROWS // 10]
            self.tree.delete(*(row for row in old if self.tree.exists(row)))
            for row in old:
                del self.rows[row]

    def _fill_list(self):
        self.tree.delete(*self.tree.get_children())
        for row, record in self.rows.items():
            self._insert(row, record)
        self.tree.yview_moveto(1.0)
        self._show_details()

    def clear(self):
        self.rows.clear()
        self.counts, self.bytes = dict.fromkeys(self.counts, 0), dict.fromkeys(self.bytes, 0)
        self.last_line_error = None
        self._fill_list()
        self._show_counts()

    def _show_counts(self):
        for kind, label in self.count_labels.items():
            label.configure(text=str(self.counts[kind]), foreground=BAD if self.counts[kind] and kind in ERRORS else INK)
        self.bytes_label.configure(text=f"Gönderilen {self.bytes['TX']} bayt   Alınan {self.bytes['RX']} bayt")

    def _selected(self):
        selection = self.tree.selection()
        return self.rows.get(int(selection[0])) if selection else None

    def _show_details(self):
        record, lines = self._selected(), []
        if record is None:
            note = "Bir satıra tıklayınca paketin alanları burada görünür. Çift tıklayınca data gönderme kutusuna kopyalanır."
        else:
            raw, note = record.raw, record.note
            if record.kind in (NOISE, LINE) or (record.kind == SENT and note):
                lines = [("Baytlar", raw)]
            else:
                end = len(raw) - CRC_SIZE if record.kind in (VALID, CRC, SENT) else len(raw)
                lines = [("Header", raw[:HEADER_SIZE]), ("Length", raw[HEADER_SIZE:DATA_OFFSET]), ("Data", raw[DATA_OFFSET:end]),
                         ("CRC", raw[end:])]
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        for name, data in lines:
            if data:
                self.details.insert("end", name, "muted", f"\t{to_hex(data)}\n")
        self.details.insert("end", note, "muted")
        self.details.configure(state="disabled")

    def _copy_to_send(self, _):
        record = self._selected()
        if record and record.kind != LINE:
            self.vars["mode"].set("Hex")
            self._set_data(to_hex(record.data or record.raw))

    def save_csv(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                            initialfile=time.strftime("seri_port_%Y%m%d_%H%M%S.csv"))
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                out = csv.writer(file, delimiter=";")
                out.writerow(("Zaman", "Yön", "Sonuç", "Data boyutu", "Data", "Metin", "Bütün baytlar", "Açıklama"))
                for r in self.rows.values():
                    out.writerow((clock(r.time, "%Y-%m-%d %H:%M:%S"), *self._cells(r), to_hex(r.raw), r.note))
            self.status(f"{len(self.rows)} satır kaydedildi: {path}")
        except OSError as e:
            self.error(f"Dosya kaydedilemedi:\n{e}")

    # ------------------------------------------------------------- messages
    def status(self, text, color=MUTED):
        self.status_label.configure(text=text, foreground=color)

    def error(self, text):
        self.status(str(text).split("\n")[0], BAD)
        messagebox.showerror(TITLE, str(text), parent=self)

    def report_callback_exception(self, _, error, trace):
        """A mistake in this program. Without a console nobody would see it."""
        self.status(f"Program hatası: {error!r}, satır {traceback.extract_tb(trace)[-1].lineno}", BAD)

    def quit_app(self):
        self._save_settings()
        if self.link:
            self._disconnect()
        self.destroy()


def main():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.winmm.timeBeginPeriod(1)      # exact times for repeated packets
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)      # sharp text on scaled displays
        except (AttributeError, OSError):
            pass
    App().mainloop()


if __name__ == "__main__":
    main()
