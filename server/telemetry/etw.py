"""Minimal real-time ETW (Event Tracing for Windows) consumer with ctypes. Needs administrator rights.

Used to count the frames each process presents (what PresentMon/RTSS measure) without any extra app.
"""
import ctypes
import threading
import uuid
from ctypes import wintypes

adv = ctypes.WinDLL("advapi32", use_last_error=True)
TRACEHANDLE = ctypes.c_uint64
INVALID_PROCESSTRACE_HANDLE = 0xFFFFFFFFFFFFFFFF
WNODE_FLAG_TRACED_GUID = 0x00020000
EVENT_TRACE_REAL_TIME_MODE = 0x00000100
PROCESS_TRACE_MODE_REAL_TIME = 0x00000100
PROCESS_TRACE_MODE_EVENT_RECORD = 0x10000000
EVENT_TRACE_CONTROL_STOP = 1
EVENT_CONTROL_CODE_ENABLE_PROVIDER = 1
ERROR_ALREADY_EXISTS = 183


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def of(cls, s: str) -> "GUID":
        return cls.from_buffer_copy(uuid.UUID(s).bytes_le)


class WNODE_HEADER(ctypes.Structure):
    _fields_ = [("BufferSize", wintypes.ULONG), ("ProviderId", wintypes.ULONG), ("HistoricalContext", ctypes.c_uint64),
                ("TimeStamp", ctypes.c_int64), ("Guid", GUID), ("ClientContext", wintypes.ULONG), ("Flags", wintypes.ULONG)]


class EVENT_TRACE_PROPERTIES(ctypes.Structure):
    _fields_ = [("Wnode", WNODE_HEADER), ("BufferSize", wintypes.ULONG), ("MinimumBuffers", wintypes.ULONG),
                ("MaximumBuffers", wintypes.ULONG), ("MaximumFileSize", wintypes.ULONG), ("LogFileMode", wintypes.ULONG),
                ("FlushTimer", wintypes.ULONG), ("EnableFlags", wintypes.ULONG), ("AgeLimit", wintypes.LONG),
                ("NumberOfBuffers", wintypes.ULONG), ("FreeBuffers", wintypes.ULONG), ("EventsLost", wintypes.ULONG),
                ("BuffersWritten", wintypes.ULONG), ("LogBuffersLost", wintypes.ULONG), ("RealTimeBuffersLost", wintypes.ULONG),
                ("LoggerThreadId", wintypes.HANDLE), ("LogFileNameOffset", wintypes.ULONG), ("LoggerNameOffset", wintypes.ULONG)]


class EVENT_DESCRIPTOR(ctypes.Structure):
    _fields_ = [("Id", wintypes.USHORT), ("Version", ctypes.c_ubyte), ("Channel", ctypes.c_ubyte), ("Level", ctypes.c_ubyte),
                ("Opcode", ctypes.c_ubyte), ("Task", wintypes.USHORT), ("Keyword", ctypes.c_uint64)]


class EVENT_HEADER(ctypes.Structure):
    _fields_ = [("Size", wintypes.USHORT), ("HeaderType", wintypes.USHORT), ("Flags", wintypes.USHORT),
                ("EventProperty", wintypes.USHORT), ("ThreadId", wintypes.ULONG), ("ProcessId", wintypes.ULONG),
                ("TimeStamp", ctypes.c_int64), ("ProviderId", GUID), ("EventDescriptor", EVENT_DESCRIPTOR),
                ("ProcessorTime", ctypes.c_uint64), ("ActivityId", GUID)]


class EVENT_RECORD(ctypes.Structure):
    _fields_ = [("EventHeader", EVENT_HEADER), ("BufferContext", ctypes.c_uint32), ("ExtendedDataCount", wintypes.USHORT),
                ("UserDataLength", wintypes.USHORT), ("ExtendedData", ctypes.c_void_p), ("UserData", ctypes.c_void_p),
                ("UserContext", ctypes.c_void_p)]


class SYSTEMTIME(ctypes.Structure):
    _fields_ = [(n, wintypes.WORD) for n in ("wYear", "wMonth", "wDayOfWeek", "wDay", "wHour", "wMinute", "wSecond", "wMilliseconds")]


class TIME_ZONE_INFORMATION(ctypes.Structure):
    _fields_ = [("Bias", wintypes.LONG), ("StandardName", wintypes.WCHAR * 32), ("StandardDate", SYSTEMTIME),
                ("StandardBias", wintypes.LONG), ("DaylightName", wintypes.WCHAR * 32), ("DaylightDate", SYSTEMTIME),
                ("DaylightBias", wintypes.LONG)]


class TRACE_LOGFILE_HEADER(ctypes.Structure):
    _fields_ = [("BufferSize", wintypes.ULONG), ("Version", wintypes.ULONG), ("ProviderVersion", wintypes.ULONG),
                ("NumberOfProcessors", wintypes.ULONG), ("EndTime", ctypes.c_int64), ("TimerResolution", wintypes.ULONG),
                ("MaximumFileSize", wintypes.ULONG), ("LogFileMode", wintypes.ULONG), ("BuffersWritten", wintypes.ULONG),
                ("LogInstanceGuid", GUID), ("LoggerName", ctypes.c_void_p), ("LogFileName", ctypes.c_void_p),
                ("TimeZone", TIME_ZONE_INFORMATION), ("BootTime", ctypes.c_int64), ("PerfFreq", ctypes.c_int64),
                ("StartTime", ctypes.c_int64), ("ReservedFlags", wintypes.ULONG), ("BuffersLost", wintypes.ULONG)]


class EVENT_TRACE_HEADER(ctypes.Structure):
    _fields_ = [("Size", wintypes.USHORT), ("FieldTypeFlags", wintypes.USHORT), ("Version", wintypes.ULONG),
                ("ThreadId", wintypes.ULONG), ("ProcessId", wintypes.ULONG), ("TimeStamp", ctypes.c_int64), ("Guid", GUID),
                ("ProcessorTime", ctypes.c_uint64)]


class EVENT_TRACE(ctypes.Structure):
    _fields_ = [("Header", EVENT_TRACE_HEADER), ("InstanceId", wintypes.ULONG), ("ParentInstanceId", wintypes.ULONG),
                ("ParentGuid", GUID), ("MofData", ctypes.c_void_p), ("MofLength", wintypes.ULONG), ("ClientContext", wintypes.ULONG)]


EVENT_RECORD_CALLBACK = ctypes.WINFUNCTYPE(None, ctypes.POINTER(EVENT_RECORD))
EVENT_FILTER_TYPE_EVENT_ID = 0x80000200
ENABLE_TRACE_PARAMETERS_VERSION_2 = 2


class EVENT_FILTER_DESCRIPTOR(ctypes.Structure):
    _fields_ = [("Ptr", ctypes.c_uint64), ("Size", wintypes.ULONG), ("Type", wintypes.ULONG)]


class ENABLE_TRACE_PARAMETERS(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("EnableProperty", wintypes.ULONG), ("ControlFlags", wintypes.ULONG),
                ("SourceId", GUID), ("EnableFilterDesc", ctypes.POINTER(EVENT_FILTER_DESCRIPTOR)),
                ("FilterDescCount", wintypes.ULONG)]


def _id_filter(ids: tuple[int, ...]):
    """Kernel-side filter: the provider only delivers these event ids (EVENT_FILTER_EVENT_ID)."""
    class EVENT_FILTER_EVENT_ID(ctypes.Structure):
        _fields_ = [("FilterIn", ctypes.c_ubyte), ("Reserved", ctypes.c_ubyte), ("Count", wintypes.USHORT),
                    ("Events", wintypes.USHORT * len(ids))]
    f = EVENT_FILTER_EVENT_ID(1, 0, len(ids), (wintypes.USHORT * len(ids))(*ids))
    d = EVENT_FILTER_DESCRIPTOR(ctypes.addressof(f), ctypes.sizeof(f), EVENT_FILTER_TYPE_EVENT_ID)
    p = ENABLE_TRACE_PARAMETERS(ENABLE_TRACE_PARAMETERS_VERSION_2, 0, 0, GUID(), ctypes.pointer(d), 1)
    return p, (f, d)  # keep f and d alive while EnableTraceEx2 runs


class EVENT_TRACE_LOGFILEW(ctypes.Structure):
    _fields_ = [("LogFileName", wintypes.LPWSTR), ("LoggerName", wintypes.LPWSTR), ("CurrentTime", ctypes.c_int64),
                ("BuffersRead", wintypes.ULONG), ("ProcessTraceMode", wintypes.ULONG), ("CurrentEvent", EVENT_TRACE),
                ("LogfileHeader", TRACE_LOGFILE_HEADER), ("BufferCallback", ctypes.c_void_p), ("BufferSize", wintypes.ULONG),
                ("Filled", wintypes.ULONG), ("EventsLost", wintypes.ULONG), ("EventRecordCallback", EVENT_RECORD_CALLBACK),
                ("IsKernelTrace", wintypes.ULONG), ("Context", ctypes.c_void_p)]


adv.StartTraceW.argtypes = [ctypes.POINTER(TRACEHANDLE), wintypes.LPCWSTR, ctypes.c_void_p]
adv.StartTraceW.restype = wintypes.ULONG
adv.ControlTraceW.argtypes = [TRACEHANDLE, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.ULONG]
adv.ControlTraceW.restype = wintypes.ULONG
adv.EnableTraceEx2.argtypes = [TRACEHANDLE, ctypes.POINTER(GUID), wintypes.ULONG, ctypes.c_ubyte, ctypes.c_uint64,
                               ctypes.c_uint64, wintypes.ULONG, ctypes.c_void_p]
adv.EnableTraceEx2.restype = wintypes.ULONG
adv.OpenTraceW.argtypes = [ctypes.POINTER(EVENT_TRACE_LOGFILEW)]
adv.OpenTraceW.restype = TRACEHANDLE
adv.ProcessTrace.argtypes = [ctypes.POINTER(TRACEHANDLE), wintypes.ULONG, ctypes.c_void_p, ctypes.c_void_p]
adv.ProcessTrace.restype = wintypes.ULONG
adv.CloseTrace.argtypes = [TRACEHANDLE]
adv.CloseTrace.restype = wintypes.ULONG


def _props(name: str):
    """EVENT_TRACE_PROPERTIES followed by room for the session name, as the API wants."""
    size = ctypes.sizeof(EVENT_TRACE_PROPERTIES) + (len(name) + 1) * 2 + 16
    buf = ctypes.create_string_buffer(size)
    p = EVENT_TRACE_PROPERTIES.from_buffer(buf)
    p.Wnode.BufferSize = size
    p.Wnode.Flags = WNODE_FLAG_TRACED_GUID
    p.Wnode.ClientContext = 1  # QPC timestamps
    p.BufferSize = 64  # KB
    p.MinimumBuffers, p.MaximumBuffers = 4, 16
    p.FlushTimer = 1  # deliver at least every second
    p.LogFileMode = EVENT_TRACE_REAL_TIME_MODE
    p.LoggerNameOffset = ctypes.sizeof(EVENT_TRACE_PROPERTIES)
    return buf


def stop_session(name: str) -> int:
    buf = _props(name)  # keep a reference: the API writes into it
    return adv.ControlTraceW(0, name, ctypes.addressof(buf), EVENT_TRACE_CONTROL_STOP)


class Session:
    """Real-time session: on_event(header: EVENT_HEADER) runs on the ETW thread for every event.

    providers: (guid, level, keywords, event_ids); event_ids filters in the kernel (empty = all events).
    """

    def __init__(self, name: str, providers: list[tuple[str, int, int, tuple[int, ...]]], on_event):
        self.name, self.providers, self.on_event = name, providers, on_event
        self._handle = TRACEHANDLE(0)
        self._trace = TRACEHANDLE(INVALID_PROCESSTRACE_HANDLE)
        self._thread = None
        self._cb = EVENT_RECORD_CALLBACK(self._callback)

    def _callback(self, rec):
        try:
            self.on_event(rec.contents.EventHeader)
        except Exception:
            pass

    def start(self) -> None:
        buf = _props(self.name)
        err = adv.StartTraceW(ctypes.byref(self._handle), self.name, ctypes.addressof(buf))
        if err == ERROR_ALREADY_EXISTS:  # left over from a previous run that did not stop cleanly
            stop_session(self.name)
            buf = _props(self.name)
            err = adv.StartTraceW(ctypes.byref(self._handle), self.name, ctypes.addressof(buf))
        if err:
            raise OSError(err, f"StartTrace {err} (¿falta administrador?)")
        for guid, level, keywords, ids in self.providers:
            params, keep = _id_filter(ids) if ids else (None, None)
            e = adv.EnableTraceEx2(self._handle, ctypes.byref(GUID.of(guid)), EVENT_CONTROL_CODE_ENABLE_PROVIDER,
                                   level, keywords, 0, 0, ctypes.byref(params) if params else None)
            del keep
            if e:
                self.stop()
                raise OSError(e, f"EnableTraceEx2 {guid}: {e}")
        lf = EVENT_TRACE_LOGFILEW()
        lf.LoggerName = self.name
        lf.ProcessTraceMode = PROCESS_TRACE_MODE_REAL_TIME | PROCESS_TRACE_MODE_EVENT_RECORD
        lf.EventRecordCallback = self._cb
        self._lf = lf
        self._trace = TRACEHANDLE(adv.OpenTraceW(ctypes.byref(lf)))
        if self._trace.value == INVALID_PROCESSTRACE_HANDLE:
            err = ctypes.get_last_error()
            self.stop()
            raise OSError(err, f"OpenTrace {err}")
        self._thread = threading.Thread(target=adv.ProcessTrace, args=(ctypes.byref(self._trace), 1, None, None),
                                        name="etw-" + self.name, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        stop_session(self.name)  # makes ProcessTrace return
        if self._trace.value != INVALID_PROCESSTRACE_HANDLE:
            adv.CloseTrace(self._trace)
            self._trace = TRACEHANDLE(INVALID_PROCESSTRACE_HANDLE)
        if self._thread:
            self._thread.join(2)
            self._thread = None
