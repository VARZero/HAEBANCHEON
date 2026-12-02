"""Boayo SDK 1: C ABI bindings, RGB332 canvases, integer quarter-degree angles."""
import ctypes as _c
import os as _os
from collections import namedtuple

__version__ = "1.0.0"

class Error(RuntimeError):
    pass

class _Rect(_c.Structure):
    _fields_ = [(n, _c.c_int32) for n in ("x", "y", "w", "h")]

class _Options(_c.Structure):
    _fields_ = [("struct_size", _c.c_uint32), ("title", _c.c_char_p),
                ("socket_path", _c.c_char_p)] + [(n, _c.c_uint32) for n in
                ("width", "height", "background", "splash")] + [
                (n, _c.c_int32) for n in ("yaw_q2", "pitch_q2", "width_q2",
                "height_q2", "padding_q2")] + [("at_view_center", _c.c_uint32)]

class _Receipt(_c.Structure):
    _fields_ = [(n, _c.c_uint64) for n in ("generation", "sequence", "copied_bytes")] + [("changed", _c.c_uint32)]

class _Event(_c.Structure):
    _fields_ = [("kind", _c.c_uint32), ("window_id", _c.c_uint32),
                ("x", _c.c_int32), ("y", _c.c_int32),
                ("shift", _c.c_uint32), ("ctrl", _c.c_uint32),
                ("target", _c.c_char * 65), ("text", _c.c_char * 1025), ("key", _c.c_char * 32)]

def _library():
    path = _os.environ.get("BOAYO_LIBRARY", "libboayo.so.1")
    try:
        lib = _c.CDLL(path)
    except OSError as exc:
        raise Error("보아요 라이브러리를 열 수 없습니다. libboayo.so.1 설치와 BOAYO_LIBRARY 경로를 확인하세요: " + str(exc)) from exc
    ptr, u, i, s = _c.c_void_p, _c.c_uint32, _c.c_int32, _c.c_char_p
    declarations = {
        "abi_version": (u, []), "last_error": (s, []),
        "options_init": (None, [_c.POINTER(_Options)]),
        "window_open": (ptr, [_c.POINTER(_Options)]), "window_close": (None, [ptr]),
        "window_id": (i, [ptr]), "window_canvas": (ptr, [ptr]),
        "window_present": (i, [ptr, i, _c.POINTER(_Receipt)]),
        "window_wait": (i, [ptr, _c.c_uint64]),
        "window_events": (i, [ptr, u, _c.POINTER(_Event), u]),
        "window_colors": (i, [ptr, u, u]), "window_move": (i, [ptr, i, i, i]),
        "window_resize": (i, [ptr, i, i, i]), "window_mapped": (i, [ptr, i, i]),
        "window_raise": (i, [ptr, i]), "canvas_create": (ptr, [u, u]),
        "canvas_destroy": (None, [ptr]), "canvas_clear": (i, [ptr, u]),
        "canvas_rect": (i, [ptr, _Rect, u]),
        "canvas_text": (i, [ptr, i, i, s, u, u, u]),
        "canvas_button": (i, [ptr, s, _Rect, s, u, u, i]),
        "canvas_target": (i, [ptr, s, _Rect, i]),
        "canvas_remove_target": (i, [ptr, s]),
        "canvas_blit": (i, [ptr, _Rect, ptr, _c.c_size_t, _c.c_size_t]),
        "canvas_save_ppm": (i, [ptr, s]), "color": (u, [u, u, u]), "text_width": (i, [s,u]),
    }
    for name, (result, args) in declarations.items():
        fn = getattr(lib, "boayo_" + name)
        fn.restype, fn.argtypes = result, args
    for name, args in (("window_activate", [ptr, i]), ("window_launch", [ptr, s, _c.POINTER(_c.c_uint64)])):
        fn = getattr(lib, "boayo_" + name, None)
        if fn is not None:
            fn.restype, fn.argtypes = i, args
    if lib.boayo_abi_version() != 1:
        raise Error("지원하지 않는 보아요 SDK ABI입니다")
    return lib

_lib = None
def _api():
    global _lib
    if _lib is None:
        _lib = _library()
    return _lib

def _check(result):
    if result == -1 or result is None:
        raise Error(_api().boayo_last_error().decode("utf-8", "replace"))
    return result

def _int(value, low=-(1 << 31), high=(1 << 31)-1):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("범위 안의 정수가 필요합니다")
    return value

def _utf8(text):
    data = text.encode("utf-8")
    if b"\0" in data:
        raise ValueError("문자열에는 NUL을 넣을 수 없습니다")
    return data

def _rect(x, y, w, h):
    return _Rect(*(_int(v) for v in (x, y, w, h)))

def q2(degrees):
    """q2(28) == 112; q2('-12.25') == -49. Floats are rejected."""
    if type(degrees) is int:
        return _int(degrees * 4)
    if not isinstance(degrees, str):
        raise ValueError("각도는 정수 또는 0.25도 단위 문자열로 지정하세요")
    import re
    match = re.fullmatch(r"([+-]?)(\d+)(?:\.(0+|25|250+|5|50+|75|750+))?", degrees)
    if not match:
        raise ValueError("각도는 0.25도 단위여야 합니다")
    sign, whole, fraction = match.groups()
    part = (fraction or "0").rstrip("0")
    value = int(whole) * 4 + {"": 0, "25": 1, "5": 2, "75": 3}[part]
    return _int(-value if sign == "-" else value)

def color(red, green, blue):
    return _api().boayo_color(*(_int(v, 0, 255) for v in (red, green, blue)))

def text_width(text, scale=1):
    return _check(_api().boayo_text_width(_utf8(text), _int(scale, 1, 4)))

# These immutable records need no dataclasses/inspect/ast startup on the board.
Receipt = namedtuple("Receipt", "generation sequence copied_bytes changed")
Event = namedtuple("Event", "kind window_id x y target text key shift ctrl",
                   defaults=(0, 0, "", "", "", False, False))

class Canvas:
    def __init__(self, width=360, height=240, *, _handle=None, _owner=None):
        self.width, self.height = _int(width, 1, 1024), _int(height, 1, 1024)
        self._owner = _owner
        self._handle = _handle or _check(_api().boayo_canvas_create(width, height))

    def _get(self):
        if not self._handle or (self._owner is not None and self._owner.closed):
            raise Error("이미 닫힌 캔버스입니다")
        return self._handle

    def close(self):
        if self._owner is not None:
            raise Error("창의 캔버스는 창과 함께 닫힙니다")
        if self._handle:
            _api().boayo_canvas_destroy(self._handle)
            self._handle = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def __del__(self):
        if getattr(self, "_owner", None) is None and getattr(self, "_handle", None):
            self.close()

    def clear(self, color=255):
        """Erase pixels AND focus targets; redraw the layout after calling this."""
        _check(_api().boayo_canvas_clear(self._get(), _int(color, 0, 255)))

    def rect(self, x, y, width, height, color):
        _check(_api().boayo_canvas_rect(self._get(), _rect(x, y, width, height), _int(color, 0, 255)))

    def text(self, x, y, text, color=37, scale=1, paper=256):
        _check(_api().boayo_canvas_text(self._get(), _int(x), _int(y), _utf8(text),
               _int(color, 0, 255), _int(scale, 1, 4), _int(paper, 0, 256)))

    def button(self, id, x, y, width, height, label, paper=219, ink=37, enabled=True):
        _check(_api().boayo_canvas_button(self._get(), _utf8(id), _rect(x, y, width, height),
               _utf8(label), _int(paper, 0, 255), _int(ink, 0, 255), bool(enabled)))

    def target(self, id, x, y, width, height, enabled=True):
        _check(_api().boayo_canvas_target(self._get(), _utf8(id), _rect(x, y, width, height), bool(enabled)))

    def remove_target(self, id):
        _check(_api().boayo_canvas_remove_target(self._get(), _utf8(id)))

    def blit(self, x, y, width, height, data, stride=None):
        """Copy packed palette indices; accepts a contiguous bytes-like object."""
        stride = width if stride is None else stride
        stride = _int(stride, 1, (1 << 31)-1)
        view = memoryview(data)
        if not view.c_contiguous:
            raise ValueError("blit에는 연속 메모리가 필요합니다")
        view = view.cast("B")
        array = (_c.c_ubyte * view.nbytes)
        buf = array.from_buffer_copy(view) if view.readonly else array.from_buffer(view)
        _check(_api().boayo_canvas_blit(self._get(), _rect(x, y, width, height), buf, view.nbytes, stride))

    def save_ppm(self, path):
        _check(_api().boayo_canvas_save_ppm(self._get(), _utf8(_os.fspath(path))))

class Window:
    def __init__(self, title="보아요 앱", width=360, height=240, *, background=255, splash=41,
                 yaw_q2=0, pitch_q2=0, width_q2=112, height_q2=80, padding_q2=12,
                 at_view_center=True, socket_path=None):
        self._handle = None
        options = _Options()
        _api().boayo_options_init(_c.byref(options))
        title_bytes = _utf8(title)
        socket_bytes = _utf8(socket_path) if socket_path is not None else None
        options.title, options.socket_path = title_bytes, socket_bytes
        for name, value in (("width", width), ("height", height), ("background", background), ("splash", splash)):
            setattr(options, name, _int(value, 0, (1 << 32)-1))
        for name, value in (("yaw_q2", yaw_q2), ("pitch_q2", pitch_q2), ("width_q2", width_q2),
                            ("height_q2", height_q2), ("padding_q2", padding_q2)):
            setattr(options, name, _int(value))
        options.at_view_center = bool(at_view_center)
        self._handle = _check(_api().boayo_window_open(_c.byref(options)))
        self.canvas = Canvas(width, height, _handle=_check(_api().boayo_window_canvas(self._handle)), _owner=self)

    @property
    def closed(self):
        return not self._handle

    def _get(self):
        if self.closed:
            raise Error("이미 닫힌 창입니다")
        return self._handle

    @property
    def id(self):
        return _check(_api().boayo_window_id(self._get()))

    def close(self):
        if self._handle:
            _api().boayo_window_close(self._handle)
            self._handle = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def __del__(self):
        if getattr(self, "_handle", None):
            self.close()

    def present(self, wait=False):
        receipt = _Receipt()
        _check(_api().boayo_window_present(self._get(), bool(wait), _c.byref(receipt)))
        return Receipt(receipt.generation, receipt.sequence, receipt.copied_bytes, bool(receipt.changed))

    def wait(self, generation):
        _check(_api().boayo_window_wait(self._get(), _int(generation, 0, (1 << 64)-1)))

    def events(self, timeout_ms=1000):
        result = (_Event * 128)()
        n = _check(_api().boayo_window_events(self._get(), _int(timeout_ms, 0, 1000), result, 128))
        kinds = {1: "focus", 2: "click", 3: "text", 4: "key", 5: "closed"}
        return [Event(kinds[e.kind], e.window_id, e.x, e.y, e.target.decode("utf-8"),
                      e.text.decode("utf-8"), e.key.decode("utf-8"), bool(e.shift), bool(e.ctrl)) for e in result[:n]]

    def colors(self, background, splash):
        _check(_api().boayo_window_colors(self._get(), _int(background, 0, 255), _int(splash, 0, 255)))

    def move(self, yaw_q2, pitch_q2, wait=False):
        _check(_api().boayo_window_move(self._get(), _int(yaw_q2), _int(pitch_q2), bool(wait)))

    def resize(self, width_q2, height_q2, wait=False):
        _check(_api().boayo_window_resize(self._get(), _int(width_q2), _int(height_q2), bool(wait)))

    def mapped(self, visible, wait=False):
        _check(_api().boayo_window_mapped(self._get(), bool(visible), bool(wait)))

    def raise_window(self, wait=False):
        _check(_api().boayo_window_raise(self._get(), bool(wait)))

    def activate(self, wait=False):
        fn = getattr(_api(), "boayo_window_activate", None)
        if fn is None:
            raise Error("창 활성화 API를 지원하는 libboayo가 필요합니다")
        _check(fn(self._get(), bool(wait)))

    def launch(self, app_id):
        fn = getattr(_api(), "boayo_window_launch", None)
        if fn is None:
            raise Error("앱 실행 API를 지원하는 libboayo가 필요합니다")
        result = _c.c_uint64()
        _check(fn(self._get(), _utf8(app_id), _c.byref(result)))
        return result.value

    def run(self, on_event=None):
        """Run one event loop; the handler may return False to stop."""
        self.present(wait=True)
        while not self.closed:
            for event in self.events():
                if event.kind == "closed":
                    self.close()
                    return
                if on_event is not None and on_event(event) is False:
                    return
            if not self.closed:
                self.present()
