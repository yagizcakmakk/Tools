"""Packets of serial_port.c: building, receiving and damaging them on purpose.

    header (3) | length (2) | data (length) | CRC (4)
"""
import random

HEADER_SIZE, LENGTH_SIZE, CRC_SIZE = 3, 2, 4
DATA_OFFSET = HEADER_SIZE + LENGTH_SIZE
OVERHEAD = DATA_OFFSET + CRC_SIZE

# name -> polynomial, start value, final XOR, bits reversed
CRCS = {
    "CRC-32 (IEEE 802.3)": (0x04C11DB7, 0xFFFFFFFF, 0xFFFFFFFF, True),
    "CRC-32/MPEG-2": (0x04C11DB7, 0xFFFFFFFF, 0x00000000, False),
    "CRC-32/BZIP2": (0x04C11DB7, 0xFFFFFFFF, 0xFFFFFFFF, False),
    "CRC-32C (Castagnoli)": (0x1EDC6F41, 0xFFFFFFFF, 0xFFFFFFFF, True),
    "CRC-32Q (AIXM)": (0x814141AB, 0x00000000, 0x00000000, False),
}

# Results of the parser
VALID, NOISE, LENGTH, CRC, INCOMPLETE = "valid", "noise", "length", "crc", "incomplete"


def _reverse(value, bits):
    return int(f"{value:0{bits}b}"[::-1], 2)


class Crc32:
    """CRC with 32 bits, given by polynomial, start value, final XOR and bit order."""

    def __init__(self, polynomial, start, final_xor, reflected):
        self.parameters = (polynomial, start, final_xor, bool(reflected))
        self.final_xor, self.reflected = final_xor, bool(reflected)
        self.table = []
        if reflected:
            self.start, polynomial = _reverse(start, 32), _reverse(polynomial, 32)
            for value in range(256):
                for _ in range(8):
                    value = (value >> 1) ^ (polynomial if value & 1 else 0)
                self.table.append(value)
        else:
            self.start = start
            for value in range(256):
                value <<= 24
                for _ in range(8):
                    value = ((value << 1) ^ (polynomial if value & 0x80000000 else 0)) & 0xFFFFFFFF
                self.table.append(value)

    def __call__(self, data):
        crc, table = self.start, self.table
        if self.reflected:
            for byte in data:
                crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]
        else:
            for byte in data:
                crc = ((crc << 8) & 0xFFFFFFFF) ^ table[(crc >> 24) ^ byte]
        return crc ^ self.final_xor


class Format:
    """Everything both sides of the line have to agree on."""

    def __init__(self, tx_header=b"\xAA\x55\x01", rx_header=b"\xAA\x55\x02", order="big",
                 rx_min=1, rx_max=1024, crc=None, crc_from=0):
        self.tx_header, self.rx_header, self.order = bytes(tx_header), bytes(rx_header), order
        self.rx_min, self.rx_max = rx_min, rx_max
        self.crc = crc or Crc32(*CRCS["CRC-32 (IEEE 802.3)"])
        self.crc_from = crc_from        # position of the first byte that is part of the CRC

    def build(self, data, header=None):
        body = (header or self.tx_header) + len(data).to_bytes(LENGTH_SIZE, self.order) + bytes(data)
        return body + self.crc(body[self.crc_from:]).to_bytes(CRC_SIZE, self.order)


class Event:
    """One result of the parser."""
    __slots__ = ("kind", "raw", "data", "expected")

    def __init__(self, kind, raw, data=b"", expected=0):
        self.kind, self.raw, self.data = kind, bytes(raw), bytes(data)
        self.expected = expected        # length field, calculated CRC or size of the whole packet


class Parser:
    """The state machine of serial_port.c. In addition it keeps the rejected bytes to show them."""

    def __init__(self, fmt):
        self.format = fmt
        self.buffer = bytearray()
        self.length = None              # None until the length field has been checked
        self.synced = False             # True after the header
        self.noise = bytearray()

    def restart(self):
        self.buffer.clear()
        self.length, self.synced = None, False

    def _take_noise(self):
        events = [Event(NOISE, self.noise)] if self.noise else []
        self.noise.clear()
        return events

    def feed(self, data):
        """Handles received bytes and returns the events they cause."""
        events, f, buffer = [], self.format, self.buffer
        for byte in data:
            buffer.append(byte)
            count = len(buffer)
            if not self.synced:
                if count == HEADER_SIZE:
                    if buffer == f.rx_header:
                        self.synced = True
                        events += self._take_noise()
                    else:
                        self.noise.append(buffer.pop(0))
                        if len(self.noise) >= 256:
                            events += self._take_noise()
            elif self.length is None:
                if count == DATA_OFFSET:
                    length = int.from_bytes(buffer[HEADER_SIZE:DATA_OFFSET], f.order)
                    if f.rx_min <= length <= f.rx_max:
                        self.length = length
                    else:
                        events.append(Event(LENGTH, buffer, expected=length))
                        self.restart()
            elif count == self.length + OVERHEAD:
                end = DATA_OFFSET + self.length
                crc = f.crc(buffer[f.crc_from:end])
                if int.from_bytes(buffer[end:], f.order) == crc:
                    events.append(Event(VALID, buffer, buffer[DATA_OFFSET:end]))
                else:
                    events.append(Event(CRC, buffer, buffer[DATA_OFFSET:end], crc))
                self.restart()
        return events

    def idle(self):
        """To be called when nothing has been received for a while: gives up an unfinished packet."""
        if self.synced:
            size = OVERHEAD + (self.length or 0)
            events = [Event(INCOMPLETE, self.buffer, expected=size)]
        else:
            self.noise += self.buffer
            events = self._take_noise()
        self.restart()
        return events


# Damages to test the error flags of the receiver: name -> (flags it has to report, function)
def _flip_crc(fmt, data):
    raw = bytearray(fmt.build(data))
    raw[-1] ^= 0x01
    return raw


def _flip_data(fmt, data):
    raw = bytearray(fmt.build(data))
    raw[DATA_OFFSET + random.randrange(len(data))] ^= 1 << random.randrange(8)
    return raw


def _zero_length(fmt, data):
    raw = bytearray(fmt.build(data))
    raw[HEADER_SIZE:DATA_OFFSET] = b"\0\0"
    return raw


def _flip_header(fmt, data):
    raw = bytearray(fmt.build(data))
    raw[HEADER_SIZE - 1] ^= 0xFF
    return raw


def _add_noise(fmt, data):
    # Never the first header byte, so that exactly these bytes are noise
    other = [b for b in range(256) if b != fmt.tx_header[0]]
    return bytes(random.choice(other) for _ in range(5)) + fmt.build(data)


def _cut(fmt, data):
    raw = fmt.build(data)
    return raw[:DATA_OFFSET + len(data) // 2]


def _burst(fmt, data):
    # Only the last packet has the data, the others have it inverted: the answer shows which packet the board kept
    return fmt.build(bytes(b ^ 0xFF for b in data)) * (BURST - 1) + fmt.build(data)


BURST = 4       # with two packets, each of them could still arrive in another period of the board
DAMAGES = {
    "Yok": ("dataValid", lambda fmt, data: fmt.build(data)),
    "CRC yanlış": ("crcError", _flip_crc),
    "Data'da bozuk bit": ("crcError", _flip_data),
    "Length yanlış (0)": ("lengthError ve noiseError", _zero_length),
    "Header yanlış": ("noiseError", _flip_header),
    "Önünde gürültü": ("noiseError ve dataValid", _add_noise),
    "Yarım paket": ("timeoutError veya crcError", _cut),
    f"Arka arkaya {BURST} paket": ("overrunError ve dataValid", _burst),
}


def parse_hex(text):
    """'AA 55 01', 'AA5501' or '0xAA, 0x55, 0x01' -> bytes"""
    digits = text.replace("0x", " ").replace("0X", " ")
    for separator in ",;-:\n\t":
        digits = digits.replace(separator, " ")
    out = bytearray()
    for part in digits.split():
        if len(part) == 1:
            part = "0" + part
        if len(part) % 2:
            raise ValueError(f"'{part}' tam bayt değil: her bayt iki hex hane olmalı")
        try:
            out += bytes.fromhex(part)
        except ValueError:
            raise ValueError(f"'{part}' hex değil: yalnızca 0-9 ve A-F kullanın") from None
    return bytes(out)


def to_hex(data):
    return bytes(data).hex(" ").upper()


def to_text(data):
    return "".join(chr(b) if 32 <= b < 127 else "·" for b in data)
