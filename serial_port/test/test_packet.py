"""Tests of gui/packet.py. The PC tool has to build and accept exactly the packets of the C driver.

    python test/test_packet.py

Compiles the driver with the simulated UART as a library and gives both the same bytes. Needs gcc.
"""
import ctypes
import random
import subprocess
import sys
import unittest
import zlib
from ctypes import POINTER, c_size_t, c_uint8, c_uint16, c_uint32, c_void_p
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gui"))
import packet                                                   # noqa: E402

FLAGS = ("dataValid", "commError", "noiseError", "lengthError", "crcError", "timeoutError", "overrunError", "hardwareError",
         "stateError")
TRUE, OK, NO_DATA = 0xAA55, 0x5AA5, 1
DATA_SIZE_MAX = 64               # SERIAL_PORT_DATA_SIZE_MAX
PORT_SIZE = 64                  # Pointers, more than sizeof(serialPort_t)


class Config(ctypes.Structure):
    _fields_ = [("id", c_uint8), ("byteOrder", ctypes.c_uint), ("txHeader", c_uint8 * 3), ("txBuffer", POINTER(c_uint8)),
                ("txBufferSize", c_uint32), ("rxHeader", c_uint8 * 3), ("rxLengthMin", c_uint16), ("rxLengthMax", c_uint16),
                ("rxBuffer", POINTER(c_uint8)), ("rxBufferSize", c_uint32), ("rxData", POINTER(c_uint8)),
                ("rxDataSize", c_uint32), ("rxTimeoutCalls", c_uint32)]


class Flags(ctypes.Structure):
    _fields_ = [(name, c_uint16) for name in FLAGS]


class Driver:
    """The C driver as the board uses it: it receives what the tool sends and the other way round."""

    def __init__(self, library, fmt):
        self.library = library
        tx, rx = (c_uint8 * (DATA_SIZE_MAX + packet.OVERHEAD))(), (c_uint8 * (fmt.rx_max + packet.OVERHEAD))()
        self.data = (c_uint8 * fmt.rx_max)()
        self.config = Config(0, 0 if fmt.order == "big" else 1, (c_uint8 * 3)(*fmt.rx_header), tx, len(tx),
                             (c_uint8 * 3)(*fmt.tx_header), fmt.rx_min, fmt.rx_max, rx, len(rx), self.data,
                             len(self.data), 0)             # the driver keeps the address of the settings
        self.port = (c_void_p * PORT_SIZE)()
        library.uartSimReset()
        assert library.serialPortInit(ctypes.byref(self.port), ctypes.byref(self.config)) == OK

    def send(self, data):
        assert self.library.serialPortSend(ctypes.byref(self.port), bytes(data), len(data)) == OK
        size = c_size_t()
        return ctypes.string_at(self.library.uartSimLastWrite(0, ctypes.byref(size)), size.value)

    def receive(self, data):
        """Returns the flags that are set, and the data of the last valid packet or None."""
        self.library.uartSimArrive(0, bytes(data), len(data))
        assert self.library.serialPortReceive(ctypes.byref(self.port)) == OK
        out, size = (c_uint8 * len(self.data))(), c_uint16()
        status = self.library.serialPortReadData(ctypes.byref(self.port), out, c_uint32(len(out)), ctypes.byref(size))
        assert status in (OK, NO_DATA)
        values = Flags()
        assert self.library.serialPortGetFlags(ctypes.byref(self.port), ctypes.byref(values)) == OK
        flags = {name for name in FLAGS if getattr(values, name) == TRUE}
        return flags, bytes(out[:size.value]) if status == OK else None


def random_bytes(rng, size):
    return bytes(rng.randrange(256) for _ in range(size))


def random_format(rng):
    low = rng.randint(1, 20)
    headers = [bytes(rng.choice(b"\xAA\x55\x01") for _ in range(3)) for _ in range(2)]
    return packet.Format(*headers, rng.choice(("big", "little")), low, rng.randint(low, 40))


class PacketTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "build" / "driver.so"
        path.parent.mkdir(exist_ok=True)
        subprocess.run(["gcc", "-std=c99", "-shared", "-fPIC", f"-I{ROOT / 'source'}", f"-I{ROOT / 'test'}", "-o", path,
                        ROOT / "source/serial_port.c", ROOT / "source/serial_port_config.c", ROOT / "test/uart_driver_sim.c"],
                       check=True)
        cls.library = ctypes.CDLL(str(path))
        cls.library.uartSimLastWrite.restype = ctypes.c_void_p
        cls.library.uartSimArrive.argtypes = (c_uint8, ctypes.c_char_p, c_size_t)
        cls.library.serialPortSend.argtypes = (ctypes.c_void_p, ctypes.c_char_p, c_uint16)

    def test_crc_presets_have_the_published_check_values(self):
        expected = {"CRC-32 (IEEE 802.3)": 0xCBF43926, "CRC-32/MPEG-2": 0x0376E6E7, "CRC-32/BZIP2": 0xFC891918,
                    "CRC-32C (Castagnoli)": 0xE3069283, "CRC-32Q (AIXM)": 0x3010BF7F}
        self.assertEqual(expected, {name: packet.Crc32(*p)(b"123456789") for name, p in packet.CRCS.items()})

    def test_tool_and_driver_build_the_same_packets(self):
        rng = random.Random(1)
        for _ in range(500):
            fmt = random_format(rng)
            data = random_bytes(rng, rng.randint(1, DATA_SIZE_MAX))
            self.assertEqual(Driver(self.library, fmt).send(data), fmt.build(data, fmt.rx_header))

    def test_tool_and_driver_accept_and_reject_the_same_bytes(self):
        rng = random.Random(2)
        random.seed(3)
        seen = dict.fromkeys((packet.VALID, packet.NOISE, packet.LENGTH, packet.CRC), 0)
        for _ in range(300):
            fmt = random_format(rng)
            driver = Driver(self.library, fmt)
            parser = packet.Parser(packet.Format(fmt.rx_header, fmt.tx_header, fmt.order, fmt.rx_min, fmt.rx_max))
            stream = bytearray()
            for _ in range(20):
                data = random_bytes(rng, rng.randint(1, fmt.rx_max + 2))
                stream += rng.choice(list(packet.DAMAGES.values()))[1](fmt, data)
            noise = 0
            for byte in stream:
                flags, data = driver.receive([byte])
                noise += "noiseError" in flags
                kinds = {}
                for event in parser.feed([byte]):
                    kinds[event.kind] = event
                    seen[event.kind] += len(event.raw) if event.kind == packet.NOISE else 1
                    if event.kind == packet.NOISE:
                        noise -= len(event.raw)
                self.assertEqual("dataValid" in flags, packet.VALID in kinds)
                self.assertEqual("dataValid" in flags, data is not None)
                self.assertEqual("lengthError" in flags, packet.LENGTH in kinds)
                self.assertEqual("crcError" in flags, packet.CRC in kinds)
                self.assertEqual(noise, len(parser.noise))
                if data is not None:
                    self.assertEqual(data, kinds[packet.VALID].data)
        self.assertTrue(all(count > 300 for count in seen.values()), seen)

    def test_damaged_packets_set_the_flags_the_tool_shows(self):
        fmt = packet.Format(rx_min=16, rx_max=16)
        for name, (expected, damage) in packet.DAMAGES.items():
            if name == "Yarım paket":           # needs a timeout or a following packet
                continue
            with self.subTest(name):
                sent = bytes(range(16))
                flags, data = Driver(self.library, fmt).receive(damage(fmt, sent))
                self.assertEqual(flags - {"commError"}, set(expected.split(" ve ")))
                self.assertEqual(data, sent if "dataValid" in flags else None)

    def test_idle_reports_an_unfinished_packet(self):
        fmt = packet.Format()
        parser = packet.Parser(packet.Format(fmt.rx_header, fmt.tx_header))
        raw = fmt.build(b"abcd")
        self.assertEqual(parser.feed(raw[:7]), [])
        event, = parser.idle()
        self.assertEqual((event.kind, event.raw, event.expected), (packet.INCOMPLETE, raw[:7], len(raw)))
        event, = parser.feed(raw)
        self.assertEqual((event.kind, event.data), (packet.VALID, b"abcd"))
        self.assertEqual(parser.idle(), [])

    def test_crc_can_start_behind_the_header(self):
        fmt = packet.Format(crc_from=packet.DATA_OFFSET)
        self.assertEqual(fmt.build(b"abc")[-4:], zlib.crc32(b"abc").to_bytes(4, "big"))
        parser = packet.Parser(packet.Format(fmt.rx_header, fmt.tx_header, crc_from=packet.DATA_OFFSET))
        self.assertEqual([e.kind for e in parser.feed(fmt.build(b"abc"))], [packet.VALID])

    def test_hex_input(self):
        for text in ("AA 55 01", "aa5501", "0xAA, 0x55, 0x01", "AA-55-1", "AA:55:01\n"):
            self.assertEqual(packet.parse_hex(text), b"\xAA\x55\x01")
        self.assertEqual(packet.parse_hex("  "), b"")
        for text in ("AA5", "GG", "AA 5 5x"):
            with self.assertRaises(ValueError):
                packet.parse_hex(text)


if __name__ == "__main__":
    unittest.main()
