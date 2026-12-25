"""Serial ports without extra packages: Win32 API on Windows, termios elsewhere.

list_ports() -> [(name, description)]
open_port(name, baud, bits, parity, stop, flow) -> object with
    read()          waits up to 50 ms, returns the received bytes
    write(data)     returns when the bytes are sent
    line_errors()   names of the errors since the last call
    cancel()        ends a write that waits
    close()
All errors are OSError with a message for the user.
"""
import os

BAUD_RATES = (1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600,
              1000000, 2000000, 3000000)
PARITIES = ("Yok", "Tek", "Çift", "Mark", "Space")      # the index is the value in the Win32 API
STOP_BITS = ("1", "1,5", "2")
FLOWS = ("Yok", "RTS/CTS", "XON/XOFF")
READ_WAIT_MS = 50


def _check(baud, bits, parity, stop, flow):
    if not 1 <= baud <= 100000000:
        raise ValueError("Baud rate 1 ile 100000000 arasında olmalı")
    if bits not in (5, 6, 7, 8) or parity not in PARITIES or stop not in STOP_BITS or flow not in FLOWS:
        raise ValueError("Geçersiz port ayarı")


if os.name == "nt":
    import ctypes
    import winreg
    from ctypes import byref, wintypes
    from ctypes.wintypes import BOOL, BYTE, DWORD, HANDLE, LPCWSTR, LPVOID, WORD

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _setup = ctypes.WinDLL("setupapi", use_last_error=True)
    _advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    _INVALID = HANDLE(-1).value

    class _Dcb(ctypes.Structure):
        _fields_ = [("DCBlength", DWORD), ("BaudRate", DWORD), ("Flags", DWORD), ("wReserved", WORD),
                    ("XonLim", WORD), ("XoffLim", WORD), ("ByteSize", BYTE), ("Parity", BYTE), ("StopBits", BYTE),
                    ("XonChar", ctypes.c_char), ("XoffChar", ctypes.c_char), ("ErrorChar", ctypes.c_char),
                    ("EofChar", ctypes.c_char), ("EvtChar", ctypes.c_char), ("wReserved1", WORD)]

    class _Timeouts(ctypes.Structure):
        _fields_ = [(n, DWORD) for n in ("ReadIntervalTimeout", "ReadTotalTimeoutMultiplier", "ReadTotalTimeoutConstant",
                                         "WriteTotalTimeoutMultiplier", "WriteTotalTimeoutConstant")]

    class _ComStat(ctypes.Structure):
        _fields_ = [("Flags", DWORD), ("cbInQue", DWORD), ("cbOutQue", DWORD)]

    class _Overlapped(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_void_p), ("InternalHigh", ctypes.c_void_p), ("Offset", DWORD),
                    ("OffsetHigh", DWORD), ("hEvent", HANDLE)]

    class _Guid(ctypes.Structure):
        _fields_ = [("Data1", DWORD), ("Data2", WORD), ("Data3", WORD), ("Data4", BYTE * 8)]

    class _DevInfo(ctypes.Structure):
        _fields_ = [("cbSize", DWORD), ("ClassGuid", _Guid), ("DevInst", DWORD), ("Reserved", ctypes.c_void_p)]

    def _declare(dll, name, result, *arguments):
        function = getattr(dll, name)
        function.restype, function.argtypes = result, arguments
        return function

    _P = ctypes.POINTER
    _CreateFile = _declare(_k32, "CreateFileW", HANDLE, LPCWSTR, DWORD, DWORD, LPVOID, DWORD, DWORD, HANDLE)
    _CloseHandle = _declare(_k32, "CloseHandle", BOOL, HANDLE)
    _CreateEvent = _declare(_k32, "CreateEventW", HANDLE, LPVOID, BOOL, BOOL, LPCWSTR)
    _ReadFile = _declare(_k32, "ReadFile", BOOL, HANDLE, LPVOID, DWORD, _P(DWORD), _P(_Overlapped))
    _WriteFile = _declare(_k32, "WriteFile", BOOL, HANDLE, LPVOID, DWORD, _P(DWORD), _P(_Overlapped))
    _GetOverlappedResult = _declare(_k32, "GetOverlappedResult", BOOL, HANDLE, _P(_Overlapped), _P(DWORD), BOOL)
    _CancelIoEx = _declare(_k32, "CancelIoEx", BOOL, HANDLE, LPVOID)
    _GetCommState = _declare(_k32, "GetCommState", BOOL, HANDLE, _P(_Dcb))
    _SetCommState = _declare(_k32, "SetCommState", BOOL, HANDLE, _P(_Dcb))
    _SetCommTimeouts = _declare(_k32, "SetCommTimeouts", BOOL, HANDLE, _P(_Timeouts))
    _SetupComm = _declare(_k32, "SetupComm", BOOL, HANDLE, DWORD, DWORD)
    _PurgeComm = _declare(_k32, "PurgeComm", BOOL, HANDLE, DWORD)
    _ClearCommError = _declare(_k32, "ClearCommError", BOOL, HANDLE, _P(DWORD), _P(_ComStat))
    _GetClassDevs = _declare(_setup, "SetupDiGetClassDevsW", HANDLE, _P(_Guid), LPCWSTR, HANDLE, DWORD)
    _EnumDeviceInfo = _declare(_setup, "SetupDiEnumDeviceInfo", BOOL, HANDLE, DWORD, _P(_DevInfo))
    _OpenDevRegKey = _declare(_setup, "SetupDiOpenDevRegKey", HANDLE, HANDLE, _P(_DevInfo), DWORD, DWORD, DWORD, DWORD)
    _GetProperty = _declare(_setup, "SetupDiGetDeviceRegistryPropertyW", BOOL, HANDLE, _P(_DevInfo), DWORD, LPVOID,
                            LPVOID, DWORD, LPVOID)
    _DestroyList = _declare(_setup, "SetupDiDestroyDeviceInfoList", BOOL, HANDLE)
    _RegQueryValue = _declare(_advapi, "RegQueryValueExW", wintypes.LONG, HANDLE, LPCWSTR, LPVOID, LPVOID, LPVOID, _P(DWORD))
    _RegCloseKey = _declare(_advapi, "RegCloseKey", wintypes.LONG, HANDLE)

    def _friendly_names():
        """COM name -> name in the device manager"""
        names = {}
        ports = _Guid(0x4D36E978, 0xE325, 0x11CE, (BYTE * 8)(0xBF, 0xC1, 0x08, 0x00, 0x2B, 0xE1, 0x03, 0x18))
        devices = _GetClassDevs(byref(ports), None, None, 2)            # DIGCF_PRESENT
        if devices == _INVALID:
            return names
        info = _DevInfo(cbSize=ctypes.sizeof(_DevInfo))
        index = 0
        while _EnumDeviceInfo(devices, index, byref(info)):
            index += 1
            key = _OpenDevRegKey(devices, byref(info), 1, 0, 1, 0x20019)    # DICS_FLAG_GLOBAL, DIREG_DEV, KEY_READ
            if key == _INVALID:
                continue
            port, size = ctypes.create_unicode_buffer(64), DWORD(126)
            found = _RegQueryValue(key, "PortName", None, None, port, byref(size)) == 0
            _RegCloseKey(key)
            text = ctypes.create_unicode_buffer(256)
            if found and _GetProperty(devices, byref(info), 12, None, text, 510, None):     # SPDRP_FRIENDLYNAME
                names[port.value] = text.value.replace(f"({port.value})", "").strip()
        _DestroyList(devices)
        return names

    def list_ports():
        ports = []
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as key:
                for i in range(winreg.QueryInfoKey(key)[1]):
                    ports.append(str(winreg.EnumValue(key, i)[1]))
        except OSError:                                 # the key does not exist without ports
            pass
        try:
            names = _friendly_names()
        except OSError:
            names = {}

        def order(port):
            digits = "".join(c for c in port if c.isdigit())
            return (int(digits or 0), port)
        return [(p, names.get(p, "")) for p in sorted(set(ports), key=order)]

    class _WindowsPort:
        def __init__(self, name, baud, bits, parity, stop, flow):
            self.name, self._handle = name, None
            path = name if name.startswith("\\\\") else "\\\\.\\" + name
            handle = _CreateFile(path, 0xC0000000, 0, None, 3, 0x40000000, None)    # read/write, exclusive, overlapped
            if handle == _INVALID:
                error = ctypes.get_last_error()
                if error in (2, 3):
                    raise OSError(f"{name} bulunamadı. Kabloyu kontrol edin ve portu listeden yeniden seçin.")
                if error == 5:
                    raise OSError(f"{name} başka bir programda açık. Önce o programda portu kapatın.")
                raise self._error("açılamadı", error)
            self._handle, self._errors = handle, 0
            self._buffer = ctypes.create_string_buffer(65536)
            self._read_io = _Overlapped(hEvent=_CreateEvent(None, True, False, None))
            self._write_io = _Overlapped(hEvent=_CreateEvent(None, True, False, None))
            try:
                self._configure(baud, bits, parity, stop, flow)
            except OSError:
                self.close()
                raise

        def _error(self, what, code=None):
            code = ctypes.get_last_error() if code is None else code
            return OSError(f"{self.name} {what}: {ctypes.FormatError(code).strip()} (Windows hatası {code})")

        def _configure(self, baud, bits, parity, stop, flow):
            _SetupComm(self._handle, 65536, 65536)
            dcb = _Dcb(DCBlength=ctypes.sizeof(_Dcb))
            if not _GetCommState(self._handle, byref(dcb)):
                raise self._error("ayarları okunamadı")
            dcb.BaudRate, dcb.ByteSize = baud, bits
            dcb.Parity, dcb.StopBits = PARITIES.index(parity), STOP_BITS.index(stop)
            flags = 0x0001 | 0x0010 | 0x1000                # binary, DTR on, RTS on
            if parity != "Yok":
                flags |= 0x0002                             # check the parity
            if flow == "RTS/CTS":
                flags = (flags & ~0x3000) | 0x2000 | 0x0004
            elif flow == "XON/XOFF":
                flags |= 0x0300
                dcb.XonChar, dcb.XoffChar, dcb.XonLim, dcb.XoffLim = b"\x11", b"\x13", 2048, 512
            dcb.Flags = flags
            if not _SetCommState(self._handle, byref(dcb)):
                raise OSError(f"{self.name} bu ayarı desteklemiyor: {baud} baud, {bits} veri biti, "
                              f"parite {parity.lower()}, {stop} dur biti")
            per_byte = max(1, -(-24000 // baud))            # writing may take twice the time the bytes need + 2 s
            if not _SetCommTimeouts(self._handle, byref(_Timeouts(0, 0, READ_WAIT_MS, per_byte, 2000))):
                raise self._error("ayarlanamadı")
            _PurgeComm(self._handle, 0x000F)

        def _transfer(self, function, data, size, io, what):
            """Reads or writes and returns the number of bytes, less than size after a timeout."""
            count = DWORD()
            done = function(self._handle, data, size, byref(count), byref(io))
            if not done and ctypes.get_last_error() == 997:         # ERROR_IO_PENDING
                done = _GetOverlappedResult(self._handle, byref(io), byref(count), True)
            if not done and ctypes.get_last_error() != 1460:        # ERROR_TIMEOUT, only Wine calls this an error
                raise self._error(what)
            return count.value

        def read(self):
            errors, state = DWORD(), _ComStat()
            if not _ClearCommError(self._handle, byref(errors), byref(state)):
                raise self._error("okunamadı")
            self._errors |= errors.value
            size = min(state.cbInQue, len(self._buffer)) or 1       # all waiting bytes, or wait for one
            return self._buffer[:self._transfer(_ReadFile, self._buffer, size, self._read_io, "okunamadı")]

        def write(self, data):
            sent = self._transfer(_WriteFile, bytes(data), len(data), self._write_io, "üzerinden gönderilemedi")
            if sent != len(data):
                _PurgeComm(self._handle, 0x0005)
                raise TimeoutError(f"{self.name}: {len(data)} baytın yalnızca {sent} baytı gönderilebildi. "
                                   "Akış kontrolü açıksa karşı taraf hazır değil.")

        def line_errors(self):
            errors, self._errors = self._errors, 0
            return [text for bit, text in ((0x08, "framing"), (0x04, "parite"), (0x02, "overrun"), (0x01, "alma kuyruğu dolu"),
                                           (0x10, "break")) if errors & bit]

        def cancel(self):
            _CancelIoEx(self._handle, None)

        def close(self):
            if self._handle is not None:
                _CloseHandle(self._handle)
                self._handle = None
                _CloseHandle(self._read_io.hEvent)
                _CloseHandle(self._write_io.hEvent)

    _Port = _WindowsPort

else:
    import glob
    import select
    import termios
    import time

    def list_ports():
        found = []
        for pattern in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/ttyAMA*", "/dev/ttymxc*", "/dev/cu.*"):
            found += sorted(glob.glob(pattern))
        return [(name, "") for name in found]

    class _PosixPort:
        def __init__(self, name, baud, bits, parity, stop, flow):
            self.name = name
            speed = getattr(termios, f"B{baud}", None)
            if speed is None or parity in ("Mark", "Space") or stop == "1,5":
                raise OSError(f"{name} bu ayarı desteklemiyor: {baud} baud, parite {parity.lower()}, {stop} dur biti")
            try:
                self._fd = os.open(name, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            except OSError as e:
                raise OSError(f"{name} açılamadı: {e.strerror}") from None
            self._cancelled = False
            control = termios.CREAD | termios.CLOCAL | {5: termios.CS5, 6: termios.CS6, 7: termios.CS7, 8: termios.CS8}[bits]
            if parity != "Yok":
                control |= termios.PARENB | (termios.PARODD if parity == "Tek" else 0)
            if stop == "2":
                control |= termios.CSTOPB
            if flow == "RTS/CTS":
                control |= termios.CRTSCTS
            inputs = termios.INPCK if parity != "Yok" else 0
            if flow == "XON/XOFF":
                inputs |= termios.IXON | termios.IXOFF
            try:
                chars = termios.tcgetattr(self._fd)[6]
                termios.tcsetattr(self._fd, termios.TCSANOW, [inputs, 0, control, 0, speed, speed, chars])
                termios.tcflush(self._fd, termios.TCIOFLUSH)
            except termios.error as e:
                os.close(self._fd)
                raise OSError(f"{name} ayarlanamadı: {e.args[-1]}") from None

        def read(self):
            if not select.select([self._fd], [], [], READ_WAIT_MS / 1000)[0]:
                return b""
            try:
                data = os.read(self._fd, 65536)
            except BlockingIOError:
                return b""
            except OSError as e:
                raise OSError(f"{self.name} okunamadı: {e.strerror}") from None
            if not data:
                raise OSError(f"{self.name} kapandı")
            return data

        def write(self, data):
            view, limit = memoryview(bytes(data)), time.monotonic() + 5
            while view:
                if self._cancelled or time.monotonic() > limit:
                    raise TimeoutError(f"{self.name}: gönderilemedi, karşı taraf hazır değil")
                if select.select([], [self._fd], [], 0.05)[1]:
                    try:
                        view = view[os.write(self._fd, view):]
                    except BlockingIOError:
                        pass
                    except OSError as e:
                        raise OSError(f"{self.name} üzerinden gönderilemedi: {e.strerror}") from None

        def line_errors(self):
            return []

        def cancel(self):
            self._cancelled = True

        def close(self):
            os.close(self._fd)

    _Port = _PosixPort


def open_port(name, baud, bits=8, parity="Yok", stop="1", flow="Yok"):
    _check(baud, bits, parity, stop, flow)
    return _Port(name, baud, bits, parity, stop, flow)
