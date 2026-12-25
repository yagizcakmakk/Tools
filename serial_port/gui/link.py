"""Reads and writes an open port in the background."""
import queue
import threading
import time

from packet import CRC, INCOMPLETE, LENGTH, NOISE, Parser, to_hex

SENT, LINE = "sent", "line"         # kinds of records in addition to the results of the parser


class Record:
    """One row of the list: a packet, bytes that are not a packet, or an error of the line."""
    __slots__ = ("time", "kind", "raw", "data", "note")

    def __init__(self, kind, raw=b"", data=b"", note=""):
        self.time, self.kind, self.raw, self.data, self.note = time.time(), kind, bytes(raw), bytes(data), note


def _note(event, fmt):
    if event.kind == NOISE:
        return "Beklenen header'a uymayan baytlar. Sürekli geliyorsa baud rate, parite veya header ayarı farklıdır."
    if event.kind == LENGTH:
        return (f"Length {event.expected}, izin verilen {fmt.rx_min} - {fmt.rx_max}. Sınırlar doğruysa bayt sırası "
                "farklı olabilir.")
    if event.kind == CRC:
        return (f"Hesaplanan CRC {to_hex(event.expected.to_bytes(4, fmt.order))}. Her pakette oluyorsa CRC türü veya "
                "kapsamı farklıdır.")
    if event.kind == INCOMPLETE:
        return f"{len(event.raw)} bayt geldi, en az {event.expected} bayt bekleniyordu."
    return ""


class Link:
    """An open port with one thread that receives and one that sends.

    records delivers a Record for everything that happens, or an OSError. TimeoutError: the bytes could not be
    sent. Any other OSError: the port is lost.
    """

    def __init__(self, port, fmt, idle):
        self.port, self.format, self.idle = port, fmt, idle
        self.records = queue.SimpleQueue()
        self._jobs = queue.SimpleQueue()
        self._closing = False
        self._threads = [threading.Thread(target=f, daemon=True) for f in (self._receive, self._send)]
        for thread in self._threads:
            thread.start()

    def set_format(self, fmt, idle):
        """idle: seconds without a byte after which an unfinished packet is given up"""
        self.format, self.idle = fmt, idle

    def send(self, make, note="", period=None):
        """Sends make() -> (all bytes, data) once, or every period seconds until the next call."""
        self._jobs.put((make, note, period))

    def stop_repeat(self):
        self._jobs.put((None, "", None))

    def close(self):
        self._closing = True
        self._jobs.put(None)
        self.port.cancel()
        for thread in self._threads:
            thread.join(2)
        self.port.close()

    def _failed(self, error):
        if not self._closing:
            self.records.put(error)

    def _receive(self):
        parser, last = Parser(self.format), time.monotonic()
        while not self._closing:
            try:
                data = self.port.read()
                errors = self.port.line_errors()
            except OSError as e:
                self._failed(e)
                return
            if parser.format is not self.format:
                parser = Parser(self.format)
            if errors:
                self.records.put(Record(LINE, note=f"{', '.join(errors)} hatası. Baud rate, veri biti, parite ve dur biti kartla aynı olmalı."))
            events = []
            if data:
                events, last = parser.feed(data), time.monotonic()
            elif time.monotonic() - last > self.idle:
                events = parser.idle()
            for event in events:
                self.records.put(Record(event.kind, event.raw, event.data, _note(event, parser.format)))

    def _send(self):
        make, note, period, due = None, "", None, 0.0
        while True:
            try:
                job = self._jobs.get(timeout=max(0.0, due - time.monotonic()) if period else None)
                if job is None:
                    return
                make, note, period = job
                due = time.monotonic()
                if make is None:
                    continue
            except queue.Empty:             # time for the next repetition
                pass
            raw, data = make()
            try:
                self.port.write(raw)
                self.records.put(Record(SENT, raw, data, note))
            except TimeoutError as e:
                self._failed(e)
                period = None
            except OSError as e:
                self._failed(e)
                return
            if period:
                due = max(due + period, time.monotonic() - period)      # after a delay catch up one packet at most
