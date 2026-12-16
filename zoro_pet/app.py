"""启动流程：DPI 感知 -> 单实例检查 -> 载入动画 -> 进入消息循环。"""
import ctypes
import subprocess
import sys
from pathlib import Path

from .config import CHAT_TITLE, ROOT, load_pet_prefs, save_pet_prefs
from .frames import load_states, load_turntable
from .signals import TalkSignal
from .window import PetWindow, SW_RESTORE, kernel32, user32

ERROR_ALREADY_EXISTS = 183
MUTEX_NAME = "ZoroDesktopPet_SingleInstance"
DETACHED_PROCESS = 0x00000008
CREATE_NO_WINDOW = 0x08000000
_mutex = None


def _enable_dpi_awareness():
    try:
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except AttributeError:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass


def log(*args):
    try:
        print(*args, flush=True)
    except Exception:
        pass


def _acquire_single_instance():
    global _mutex
    _mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        user32.MessageBoxW(None, "索隆桌宠已经在运行了。\n右键桌宠可以退出。",
                           "索隆桌宠", 0x40)
        return False
    return True


def launch_chat():
    """已经开着聊天窗口就把它提到前面，否则新起一个进程。"""
    hwnd = user32.FindWindowW(None, CHAT_TITLE)
    if hwnd:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        user32.SetForegroundWindow(hwnd)
        return

    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    flags = DETACHED_PROCESS
    if pythonw.exists():
        exe = pythonw
    else:
        flags |= CREATE_NO_WINDOW
    subprocess.Popen([str(exe), "-m", "zoro_pet.chat"], cwd=str(ROOT),
                     creationflags=flags, close_fds=True)


def main():
    _enable_dpi_awareness()
    if not _acquire_single_instance():
        return 1

    states, size = load_states()
    turntable, table_size = load_turntable()
    if table_size != size:
        raise ValueError(f"转台尺寸 {table_size} 与动作帧 {size} 不一致")
    log(f"loaded states {[(k, len(v)) for k, v in states.items()]} {size[0]}x{size[1]}")
    log(f"loaded turntable {len(turntable)} angles")
    prefs = load_pet_prefs()

    def random_toggled(enabled):
        prefs["random_actions"] = enabled
        save_pet_prefs(prefs)

    signal = TalkSignal()
    try:
        PetWindow(states, size, turntable=turntable,
                  on_chat=launch_chat, is_talking=signal.active,
                  random_enabled=prefs["random_actions"],
                  on_random_toggle=random_toggled).run()
    finally:
        signal.close()
    return 0
