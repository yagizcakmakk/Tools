"""A simulated board behind the port "DEMO", to try the tool without hardware.

It uses the packet settings of the tool. Every 10 ms it answers the last valid packet with the same data, and
errors with the names of the flags that the driver sets. Every second it sends a counter.
"""
import queue
import time

from packet import CRC, INCOMPLETE, LENGTH, NOISE, VALID, Format, Parser

FLAGS = {NOISE: "noiseError", LENGTH: "lengthError", CRC: "crcError", INCOMPLETE: "timeoutError"}
CYCLE_S, TIMEOUT_S = 0.01, 0.5


class DemoPort:
    def __init__(self, get_format):
        self._get_format, self._format, self._parser = get_format, None, None
        self._received = queue.SimpleQueue()
        self._count, self._next_count, self._last_byte = 0, time.monotonic(), 0.0

    def write(self, data):
        self._received.put(bytes(data))

    def _answer(self, text_or_data):
        f = self._format
        return f.build(text_or_data[:f.rx_max].ljust(f.rx_min, b"\0"), f.rx_header)

    def read(self):
        time.sleep(CYCLE_S)
        now, out, events, f = time.monotonic(), b"", [], self._get_format()
        if f is not self._format:
            self._format, self._parser = f, Parser(Format(f.rx_header, f.tx_header, f.order, 1, 65535, f.crc, f.crc_from))
        while not self._received.empty():
            events += self._parser.feed(self._received.get())
            self._last_byte = now
        noise = bool(self._parser.noise)
        self._parser.noise.clear()
        if now - self._last_byte > TIMEOUT_S:
            events += [e for e in self._parser.idle() if e.kind == INCOMPLETE]
        valid = [event for event in events if event.kind == VALID]
        flags = {FLAGS[event.kind] for event in events if event.kind in FLAGS}
        if valid:
            out += self._answer(valid[-1].data)
        if len(valid) > 1:
            flags.add("overrunError")
        if noise:
            flags.add("noiseError")
        if flags:
            out += self._answer(" ".join(sorted(flags)).encode())
        if now >= self._next_count:
            self._count, self._next_count = self._count + 1, now + 1
            out += self._answer(f"DEMO {self._count}".encode())
        return out

    def line_errors(self):
        return []

    def cancel(self):
        pass

    def close(self):
        pass
