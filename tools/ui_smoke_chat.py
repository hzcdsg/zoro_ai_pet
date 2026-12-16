"""聊天窗口冒烟测试：自动发一条消息并截图到 docs/ui_chat.png。"""
import ctypes
import sys
import tkinter as tk
from pathlib import Path

from PIL import ImageGrab

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from zoro_pet.chat import ChatApp


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    app = ChatApp(root)
    app.tts_var.set(False)
    root.attributes("-topmost", True)
    root.lift()
    root.focus_force()
    root.after(400, lambda: root.attributes("-topmost", False))

    def drive():
        app.input.focus_force()
        app._clear_input()
        app.input.insert("1.0", "hello")
        app.send()

    def shot():
        root.update_idletasks()
        x, y = root.winfo_rootx(), root.winfo_rooty()
        w, h = root.winfo_width(), root.winfo_height()
        ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(
            r"D:\pydemo\zoro_ai_pet\docs\ui_chat.png")
        root.after(200, root.destroy)

    root.after(700, drive)
    root.after(3000, shot)
    root.mainloop()


if __name__ == "__main__":
    main()
