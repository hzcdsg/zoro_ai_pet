"""Win32 分层窗口：透明置顶播放逐帧动画，支持拖动、单击小跳、双击聊天、右键菜单。

按住鼠标中键拖动会切换到静态转台查看侧面/背面，松开回到待机或说话。
"""
import ctypes
import ctypes.wintypes as wt
import math

from .config import (FPS, HOP_FRAMES, MARGIN_BOTTOM, MARGIN_RIGHT, PET_TITLE,
                     RANDOM_INTERVAL, TURNTABLE_STEP)
from .random_actions import RandomPlayer
from .states import StateMachine

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
CS_DBLCLKS = 0x0008
ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
WM_DESTROY = 0x0002
WM_TIMER = 0x0113
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_MOUSEMOVE = 0x0200
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
SPI_GETWORKAREA = 0x0030
MF_STRING = 0x0000
MF_SEPARATOR = 0x0800
MF_CHECKED = 0x0008
TPM_RETURNCMD = 0x0100
TPM_NONOTIFY = 0x0080
SW_SHOWNOACTIVATE = 4
SW_RESTORE = 9
IDC_ARROW = 32512
ERROR_CLASS_ALREADY_EXISTS = 1410
ROTATE_DEG_PER_PX = 0.5

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON), ("hCursor", wt.HANDLE),
                ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", wt.LONG), ("cy", wt.LONG)]


def _declare():
    u = user32
    u.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    u.RegisterClassExW.restype = wt.WORD
    u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
                                  ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  wt.HWND, wt.HMENU, wt.HINSTANCE, ctypes.c_void_p]
    u.CreateWindowExW.restype = wt.HWND
    u.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
    u.DefWindowProcW.restype = LRESULT
    u.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
    u.LoadCursorW.restype = wt.HANDLE
    u.UpdateLayeredWindow.argtypes = [wt.HWND, wt.HDC, ctypes.POINTER(POINT),
                                      ctypes.POINTER(SIZE), wt.HDC, ctypes.POINTER(POINT),
                                      wt.DWORD, ctypes.POINTER(BLENDFUNCTION), wt.DWORD]
    u.UpdateLayeredWindow.restype = wt.BOOL
    u.SystemParametersInfoW.argtypes = [wt.UINT, wt.UINT, ctypes.c_void_p, wt.UINT]
    u.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
    u.SetTimer.argtypes = [wt.HWND, ctypes.c_size_t, wt.UINT, ctypes.c_void_p]
    u.SetTimer.restype = ctypes.c_size_t
    u.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
    u.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    u.GetDC.argtypes = [wt.HWND]
    u.GetDC.restype = wt.HDC
    u.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
    u.ReleaseDC.restype = ctypes.c_int
    u.SetCapture.argtypes = [wt.HWND]
    u.SetCapture.restype = wt.HWND
    u.ReleaseCapture.argtypes = []
    u.SetForegroundWindow.argtypes = [wt.HWND]
    u.CreatePopupMenu.restype = wt.HMENU
    u.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
    u.TrackPopupMenu.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, wt.HWND, ctypes.c_void_p]
    u.TrackPopupMenu.restype = ctypes.c_int
    u.DestroyMenu.argtypes = [wt.HMENU]
    u.DestroyWindow.argtypes = [wt.HWND]
    u.PostQuitMessage.argtypes = [ctypes.c_int]
    u.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
    u.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
    u.DispatchMessageW.restype = LRESULT
    u.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
    u.GetMessageW.restype = wt.BOOL
    u.MessageBoxW.argtypes = [wt.HWND, wt.LPCWSTR, wt.LPCWSTR, wt.UINT]
    u.MessageBoxW.restype = ctypes.c_int
    u.GetDpiForWindow.argtypes = [wt.HWND]
    u.GetDpiForWindow.restype = wt.UINT
    u.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
    u.FindWindowW.restype = wt.HWND
    u.IsIconic.argtypes = [wt.HWND]
    u.IsIconic.restype = wt.BOOL

    g = gdi32
    g.CreateCompatibleDC.argtypes = [wt.HDC]
    g.CreateCompatibleDC.restype = wt.HDC
    g.CreateDIBSection.argtypes = [wt.HDC, ctypes.POINTER(BITMAPINFO), wt.UINT,
                                   ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
    g.CreateDIBSection.restype = wt.HBITMAP
    g.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
    g.SelectObject.restype = wt.HGDIOBJ
    g.DeleteObject.argtypes = [wt.HGDIOBJ]
    g.DeleteDC.argtypes = [wt.HDC]

    k = kernel32
    k.GetModuleHandleW.argtypes = [wt.LPCWSTR]
    k.GetModuleHandleW.restype = wt.HINSTANCE
    k.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
    k.CreateMutexW.restype = wt.HANDLE


_declare()


class PetWindow:
    CLASS_NAME = "ZoroDesktopPet"
    TITLE = PET_TITLE

    def __init__(self, states, size, turntable=None, fps=FPS, on_chat=None,
                 is_talking=None, random_enabled=True, on_random_toggle=None,
                 random_interval=RANDOM_INTERVAL):
        self.machine = StateMachine(states)
        self.turntable = turntable or []
        self.w, self.h = size
        self.fps = fps
        self.hop = None
        self.dragging = False
        self.drag_off = (0, 0)
        self.down_pos = (0, 0)
        self.moved = False
        self.animating = True
        self.rotating = False
        self.rot_angle = 0.0
        self.rot_last_x = 0
        self.once = None
        self.once_pos = 0
        self.on_chat = on_chat
        self.is_talking = is_talking or (lambda: False)
        self.random = RandomPlayer(interval=random_interval, enabled=random_enabled)
        self.on_random_toggle = on_random_toggle

        area = RECT()
        user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(area), 0)
        self.work = (area.left, area.top, area.right, area.bottom)
        self.x = area.right - self.w - MARGIN_RIGHT
        self.y = area.bottom - self.h - MARGIN_BOTTOM

        self.hinst = kernel32.GetModuleHandleW(None)
        self._wndproc_ref = WNDPROC(self._wndproc)
        self._register_class()

        self.hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST,
            self.CLASS_NAME, self.TITLE, WS_POPUP,
            self.x, self.y, self.w, self.h, None, None, self.hinst, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())

        self._create_dib()
        self.blit()
        user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
        user32.SetTimer(self.hwnd, 1, max(1, int(round(1000 / fps))), None)

    def _register_class(self):
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.style = CS_DBLCLKS
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = self.hinst
        wc.hCursor = user32.LoadCursorW(None, IDC_ARROW)
        wc.lpszClassName = self.CLASS_NAME
        if not user32.RegisterClassExW(ctypes.byref(wc)):
            if ctypes.get_last_error() != ERROR_CLASS_ALREADY_EXISTS:
                raise ctypes.WinError(ctypes.get_last_error())

    def _create_dib(self):
        self.screen_dc = user32.GetDC(None)
        self.mem_dc = gdi32.CreateCompatibleDC(self.screen_dc)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = self.w
        bmi.bmiHeader.biHeight = -self.h      # 负数 = 自上而下
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0       # BI_RGB
        self.bits = ctypes.c_void_p()
        self.dib = gdi32.CreateDIBSection(self.mem_dc, ctypes.byref(bmi), 0,
                                          ctypes.byref(self.bits), None, 0)
        if not self.dib:
            raise ctypes.WinError(ctypes.get_last_error())
        gdi32.SelectObject(self.mem_dc, self.dib)
        self.size = SIZE(self.w, self.h)
        self.src = POINT(0, 0)
        self.blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)

    def _blit_data(self, data, offset_y=0):
        ctypes.memmove(self.bits, data, len(data))
        dst = POINT(self.x, self.y + offset_y)
        user32.UpdateLayeredWindow(self.hwnd, self.screen_dc, ctypes.byref(dst),
                                   ctypes.byref(self.size), self.mem_dc,
                                   ctypes.byref(self.src), 0, ctypes.byref(self.blend),
                                   ULW_ALPHA)

    def blit(self, offset_y=0):
        self._blit_data(self.machine.frame(), offset_y)

    def _blit_turntable(self):
        if not self.turntable:
            return
        index = int(round(self.rot_angle / TURNTABLE_STEP)) % len(self.turntable)
        self._blit_data(self.turntable[index])

    def play_once(self, name):
        """播放一次动作，播完由定时器回到 idle/talk。"""
        frames = self.machine.states.get(name)
        if not frames or self.rotating:
            return
        self.hop = None
        self.once = name
        self.once_pos = 0
        self.random.reset()
        self._blit_data(frames[0])

    def _hop_offset(self):
        if not self.hop:
            return 0
        frame, total = self.hop
        t = frame / total
        offset = int(round(-self.h * 0.055 * math.sin(math.pi * t) * (1.0 - 0.25 * t)))
        self.hop = (frame + 1, total) if frame + 1 < total else None
        return offset

    def _open_chat(self):
        self.play_once("wave")
        if self.on_chat:
            try:
                self.on_chat()
            except Exception:
                pass

    def _wndproc(self, hwnd, msg, wp, lp):
        if msg == WM_TIMER:
            if self.rotating:
                return 0
            if self.once:
                frames = self.machine.states[self.once]
                self.once_pos += 1
                if self.once_pos < len(frames):
                    self._blit_data(frames[self.once_pos])
                    return 0
                self.once = None
                self.once_pos = 0
            try:
                talking = bool(self.is_talking())
            except Exception:
                talking = False
            self.machine.set_state("talk" if talking else "idle")
            if self.animating:
                self.machine.advance()
            busy = bool(self.once or self.hop or self.dragging or talking
                        or not self.animating)
            name = self.random.tick(busy)
            if name:
                self.play_once(name)
            else:
                self.blit(self._hop_offset())
            return 0
        if msg == WM_MBUTTONDOWN:
            if self.dragging:
                return 0
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            self.rotating = True
            self.rot_angle = 0.0
            self.rot_last_x = pt.x
            self.once = None
            self.once_pos = 0
            user32.SetCapture(hwnd)
            self._blit_turntable()
            return 0
        if msg == WM_MBUTTONUP:
            if self.rotating:
                self.rotating = False
                user32.ReleaseCapture()
                self.rot_angle = 0.0
                self.blit(0)
            return 0
        if msg == WM_LBUTTONDOWN:
            if self.rotating:
                return 0
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            self.dragging = True
            self.moved = False
            self.down_pos = (pt.x, pt.y)
            self.drag_off = (pt.x - self.x, pt.y - self.y)
            user32.SetCapture(hwnd)
            return 0
        if msg == WM_MOUSEMOVE:
            if self.rotating:
                pt = POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                self.rot_angle = ((self.rot_angle + (pt.x - self.rot_last_x)
                                   * ROTATE_DEG_PER_PX) % 360.0)
                self.rot_last_x = pt.x
                self._blit_turntable()
                return 0
            if self.dragging:
                pt = POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                if abs(pt.x - self.down_pos[0]) + abs(pt.y - self.down_pos[1]) > 4:
                    self.moved = True
                nx = pt.x - self.drag_off[0]
                ny = pt.y - self.drag_off[1]
                left, top, right, bottom = self.work
                sx = self.w * 2 // 3
                sy = self.h // 3
                self.x = max(left - self.w // 3, min(nx, right - sx))
                self.y = max(top - self.h // 6, min(ny, bottom - sy))
                self.blit(0)
            return 0
        if msg == WM_LBUTTONUP:
            if self.dragging:
                self.dragging = False
                user32.ReleaseCapture()
                if not self.moved:
                    self.hop = (0, HOP_FRAMES)
            return 0
        if msg == WM_LBUTTONDBLCLK:
            self._open_chat()
            return 0
        if msg == WM_RBUTTONUP:
            self._menu(hwnd)
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wp, lp)

    def _menu(self, hwnd):
        menu = user32.CreatePopupMenu()
        user32.AppendMenuW(menu, MF_STRING, 1, "和索隆聊天")
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING, 2, "挥挥手")
        user32.AppendMenuW(menu, MF_STRING, 3, "点点头")
        user32.AppendMenuW(menu, MF_STRING, 4, "坐下")
        user32.AppendMenuW(menu, MF_STRING, 5, "跑步")
        user32.AppendMenuW(menu, MF_STRING, 6, "抱胸晃脑")
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu,
                           MF_STRING | (MF_CHECKED if self.random.enabled else 0),
                           7, "每隔10秒随机动作")
        user32.AppendMenuW(menu, MF_STRING, 8, "重置位置")
        user32.AppendMenuW(menu, MF_STRING, 9, "暂停待机" if self.animating else "继续待机")
        user32.AppendMenuW(menu, MF_STRING, 10, "退出")
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        cmd = user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_NONOTIFY,
                                    pt.x, pt.y, 0, hwnd, None)
        user32.DestroyMenu(menu)
        if cmd == 1:
            self._open_chat()
        elif cmd == 2:
            self.play_once("wave")
        elif cmd == 3:
            self.play_once("nod")
        elif cmd == 4:
            self.play_once("sit")
        elif cmd == 5:
            self.play_once("run")
        elif cmd == 6:
            self.play_once("smug")
        elif cmd == 7:
            self.random.set_enabled(not self.random.enabled)
            if self.on_random_toggle:
                try:
                    self.on_random_toggle(self.random.enabled)
                except Exception:
                    pass
        elif cmd == 8:
            left, top, right, bottom = self.work
            self.x = right - self.w - MARGIN_RIGHT
            self.y = bottom - self.h - MARGIN_BOTTOM
            self.blit(0)
        elif cmd == 9:
            self.animating = not self.animating
        elif cmd == 10:
            user32.DestroyWindow(hwnd)

    def run(self):
        msg = wt.MSG()
        while True:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        gdi32.DeleteObject(self.dib)
        gdi32.DeleteDC(self.mem_dc)
        user32.ReleaseDC(None, self.screen_dc)
