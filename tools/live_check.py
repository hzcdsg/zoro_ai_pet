"""Live checks: random action playback and the pause toggle.

Run after the pet is started: python tools/live_check.py
Prints a per-sample frame difference; a sustained jump means an action played.
Then opens the tray menu and toggles the random switch off/on via keyboard.
"""
import ctypes
import ctypes.wintypes as wt
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from capture_pet import capture  # noqa: E402

u = ctypes.WinDLL("user32", use_last_error=True)
try:
    u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except AttributeError:
    pass
u.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
u.FindWindowW.restype = wt.HWND
u.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
u.SetForegroundWindow.argtypes = [wt.HWND]
u.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
u.keybd_event.argtypes = [wt.BYTE, wt.BYTE, wt.DWORD, ctypes.c_size_t]
u.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
VK_DOWN, VK_RETURN, KEYUP = 0x28, 0x0D, 0x0002
WM_RBUTTONUP = 0x0205


def hwnd_or_exit():
    hwnd = u.FindWindowW(None, "ZoroPet")
    if not hwnd:
        raise SystemExit("ZoroPet window not found")
    return hwnd


def diff(a, b):
    d = ImageChops.difference(a, b).convert("L")
    hist = d.histogram()
    return sum(i * n for i, n in enumerate(hist)) / (a.width * a.height)


def sample(seconds, interval=0.5, label=""):
    base, _ = capture()
    rows = []
    best = (0.0, None)
    start = time.monotonic()
    while time.monotonic() - start < seconds:
        time.sleep(interval)
        img, _ = capture()
        d = diff(base, img)
        rows.append((round(time.monotonic() - start, 2), round(d, 2)))
        if d > best[0]:
            best = (d, img)
    active = [t for t, d in rows if d > 2.0]
    print(label, "samples", len(rows), "active_at", active)
    if best[1] is not None:
        out = ROOT / "docs" / "ui_random_live.png"
        best[1].save(out)
        print("peak diff", round(best[0], 2), "saved", out)
    return rows


def move_cursor_to_window(hwnd):
    rect = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rect))
    u.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    return rect


def press(vk):
    u.keybd_event(vk, 0, 0, 0)
    u.keybd_event(vk, 0, KEYUP, 0)
    time.sleep(0.12)


def toggle_random(downs):
    hwnd = hwnd_or_exit()
    move_cursor_to_window(hwnd)
    u.SetForegroundWindow(hwnd)
    time.sleep(0.3)
    u.PostMessageW(hwnd, WM_RBUTTONUP, 0, 0)
    time.sleep(0.8)
    for _ in range(downs):
        press(VK_DOWN)
    press(VK_RETURN)
    time.sleep(0.8)


def read_pref():
    try:
        raw = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        return bool(raw.get("pet", {}).get("random_actions", True))
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    hwnd_or_exit()
    before = read_pref()
    print("pref before", before)
    sample(13.0, label="random-on")

    toggle_random(7)
    after = read_pref()
    if after == before:
        print("7 downs did not toggle, retrying with 6")
        toggle_random(6)
        after = read_pref()
    print("pref after toggle", after)
    time.sleep(6)

    sample(12.0, label="random-off")

    toggle_random(7)
    restored = read_pref()
    if restored != True:
        print("7 downs did not restore, retrying with 6")
        toggle_random(6)
        restored = read_pref()
    print("pref restored", restored)
