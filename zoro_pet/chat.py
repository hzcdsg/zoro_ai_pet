"""索隆聊天窗口。

独立进程运行：Tk 自己的事件循环与桌宠的 Win32 消息循环互不干扰。
通过本地 UDP 心跳让桌宠在思考/朗读时播放说话动作。
"""
import ctypes
import ctypes.wintypes as wt
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageTk

from .ai import AIClient, AIError, OfflineBrain
from .config import (AI_DEFAULTS, AVATAR, CHAT_TITLE, PET_TITLE, PROVIDERS,
                     load_config, resolve_ai, sanitize_api_key, save_config)
from .signals import TalkBeacon
from .tts import Speaker

BG = "#121618"
PANEL = "#1b2226"
INPUT_BG = "#0d1112"
BUBBLE_AI = "#232c2f"
BUBBLE_USER = "#2f4b3e"
FG = "#ece7d9"
MUTED = "#8b9a95"
ACCENT = "#93c27c"
ACCENT_DARK = "#6b9a58"
WARN = "#d7a45f"
ERROR = "#e08d7d"
FONT = ("Microsoft YaHei UI", 10)
FONT_BOLD = ("Microsoft YaHei UI", 10, "bold")
FONT_SMALL = ("Microsoft YaHei UI", 8)
FONT_NAME = ("Microsoft YaHei UI", 11, "bold")
PLACEHOLDER = "和索隆说点什么…"

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_mutex = None


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


user32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
user32.FindWindowW.restype = wt.HWND
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
user32.GetParent.argtypes = [wt.HWND]
user32.GetParent.restype = wt.HWND
user32.SystemParametersInfoW.argtypes = [wt.UINT, wt.UINT, ctypes.c_void_p, wt.UINT]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
kernel32.CreateMutexW.restype = wt.HANDLE


class ChatApp:
    def __init__(self, root):
        self.root = root
        self.beacon = TalkBeacon()
        self.speaker = Speaker()
        self.offline = OfflineBrain()
        self.queue = queue.Queue()
        self.history = []
        self.busy = False
        self.placeholder_on = False
        self.settings_window = None
        self.avatar_image = None

        self.ai_config = load_config()["ai"]
        self.settings = resolve_ai(self.ai_config)
        self.client = AIClient(self.settings) if self.settings["configured"] else None

        self._build()
        self._update_status()
        self.root.after(80, self._poll)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._greet()

    # ------------------------------------------------------------ layout
    def _build(self):
        root = self.root
        root.title(CHAT_TITLE)
        root.configure(bg=BG)
        root.minsize(400, 520)
        self._place_window(460, 620)

        header = tk.Frame(root, bg=PANEL, height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        avatar_box = tk.Frame(header, bg=PANEL)
        avatar_box.pack(side="left", padx=(14, 10), pady=8)
        self._build_avatar(avatar_box)

        info = tk.Frame(header, bg=PANEL)
        info.pack(side="left", fill="y", pady=10)
        tk.Label(info, text="罗罗诺亚 · 索隆", bg=PANEL, fg=FG,
                 font=FONT_NAME).pack(anchor="w")
        status_row = tk.Frame(info, bg=PANEL)
        status_row.pack(anchor="w", pady=(3, 0))
        self.dot = tk.Label(status_row, text="●", bg=PANEL, fg=WARN, font=FONT_SMALL)
        self.dot.pack(side="left")
        self.status_label = tk.Label(status_row, text="", bg=PANEL, fg=MUTED,
                                     font=FONT_SMALL)
        self.status_label.pack(side="left", padx=(4, 0))

        actions = tk.Frame(header, bg=PANEL)
        actions.pack(side="right", padx=10)
        self._flat_button(actions, "设置", self.open_settings).pack(side="right", padx=4)
        self._flat_button(actions, "清空", self.clear_chat).pack(side="right", padx=4)

        tk.Frame(root, bg="#0a0d0e", height=1).pack(fill="x")

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(body, orient="vertical", command=self.canvas.yview,
                                      width=8, bg=PANEL, troughcolor=BG,
                                      activebackground=MUTED, relief="flat", bd=0)
        self.canvas.configure(yscrollcommand=self._on_scroll_set)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=BG)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfigure(self.inner_id, width=e.width))
        self.root.bind_all("<MouseWheel>", self._on_wheel)

        footer = tk.Frame(root, bg=PANEL)
        # 先给底栏分配空间，避免被可扩展的消息区挤出窗口
        footer.pack(fill="x", side="bottom", before=body)
        tk.Frame(footer, bg="#0a0d0e", height=1).pack(fill="x")

        input_row = tk.Frame(footer, bg=PANEL)
        input_row.pack(fill="x", padx=10, pady=(8, 2))
        self.input = tk.Text(input_row, height=2, bg=INPUT_BG, fg=MUTED, insertbackground=ACCENT,
                             relief="flat", bd=0, wrap="word", font=FONT, padx=10, pady=8)
        self.input.pack(side="left", fill="both", expand=True)
        self.input.bind("<Return>", self._on_return)
        self.input.bind("<FocusIn>", self._on_focus_in)
        self.input.bind("<FocusOut>", self._on_focus_out)
        self._show_placeholder()

        self.send_button = tk.Button(input_row, text="发送", command=self.send, bg=ACCENT,
                                     fg="#10170f", activebackground=ACCENT_DARK,
                                     activeforeground="#10170f", relief="flat", bd=0,
                                     font=FONT_BOLD, padx=18, pady=8, cursor="hand2")
        self.send_button.pack(side="right", padx=(8, 0))

        hint_row = tk.Frame(footer, bg=PANEL)
        hint_row.pack(fill="x", padx=14, pady=(0, 7))
        tk.Label(hint_row, text="Enter 发送 · Shift+Enter 换行", bg=PANEL, fg=MUTED,
                 font=FONT_SMALL).pack(side="left")
        self.tts_var = tk.BooleanVar(value=bool(self.settings.get("tts", True)))
        tk.Checkbutton(hint_row, text="语音播报", variable=self.tts_var, command=self._toggle_tts,
                       bg=PANEL, fg=MUTED, activebackground=PANEL, activeforeground=FG,
                       selectcolor=INPUT_BG, bd=0, highlightthickness=0,
                       font=FONT_SMALL, cursor="hand2").pack(side="right")

    def _flat_button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg=PANEL, fg=MUTED,
                         activebackground=BG, activeforeground=FG, relief="flat", bd=0,
                         font=FONT_SMALL, padx=8, pady=4, cursor="hand2")

    def _build_avatar(self, parent):
        try:
            image = Image.open(AVATAR).convert("RGBA")
            image = image.resize((50, 50), Image.LANCZOS)
            self.avatar_image = ImageTk.PhotoImage(image)
            self.root.iconphoto(True, self.avatar_image)
            label = tk.Label(parent, image=self.avatar_image, bg=PANEL, bd=0)
        except (OSError, ValueError):
            label = tk.Label(parent, text="Z", bg=BUBBLE_USER, fg=ACCENT,
                             font=("Georgia", 20, "bold"), width=3, height=2)
        label.pack()

    def _place_window(self, width, height):
        work = RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
        x = work.right - width - 40
        y = work.bottom - height - 60
        pet = user32.FindWindowW(None, PET_TITLE)
        if pet:
            rect = RECT()
            user32.GetWindowRect(pet, ctypes.byref(rect))
            left = rect.left - width - 14
            if left >= work.left + 8:
                x, y = left, rect.bottom - height - 50
        x = max(work.left + 8, min(x, work.right - width - 20))
        # geometry 是客户区大小，标题栏和任务栏还要留空间
        y = max(work.top + 8, min(y, work.bottom - height - 60))
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.after(80, self._align_to_pet)

    def _align_to_pet(self):
        """Tk 的 +x+y 指向外框左上角，但 460 是客户区宽度；映射后按外框精调，避免压住桌宠。"""
        pet = user32.FindWindowW(None, PET_TITLE)
        if not pet:
            return
        pet_rect = RECT()
        user32.GetWindowRect(pet, ctypes.byref(pet_rect))
        wid = self.root.winfo_id()
        frame = user32.GetParent(wid) or wid
        own = RECT()
        user32.GetWindowRect(frame, ctypes.byref(own))
        work = RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
        width = own.right - own.left
        target_right = pet_rect.left - 14
        if target_right - width < work.left + 8:
            return
        dx = target_right - own.right
        if dx:
            self.root.geometry(f"+{self.root.winfo_x() + dx}+{self.root.winfo_y()}")

    # ------------------------------------------------------------ messages
    def _add_message(self, role, text):
        row = tk.Frame(self.inner, bg=BG)
        row.pack(fill="x", padx=12, pady=(3, 5))
        if role == "system":
            tk.Label(row, text=text, bg=BG, fg=MUTED, font=FONT_SMALL,
                     wraplength=380, justify="center").pack(anchor="center", pady=3)
        else:
            is_user = role == "user"
            color = BUBBLE_USER if is_user else BUBBLE_AI
            bubble = tk.Frame(row, bg=color)
            bubble.pack(anchor="e" if is_user else "w")
            tk.Label(bubble, text="你" if is_user else "索隆", bg=color,
                     fg=MUTED if is_user else ACCENT, font=FONT_SMALL,
                     anchor="e" if is_user else "w").pack(
                fill="x", padx=12, pady=(7, 0))
            tk.Label(bubble, text=text, bg=color, fg=FG, font=FONT, wraplength=300,
                     justify="left", anchor="w").pack(
                fill="x", padx=12, pady=(2, 9))
        self._scroll_to_bottom()

    def _scroll_to_bottom(self):
        def later():
            self.inner.update_idletasks()
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            self.canvas.yview_moveto(1.0)
        self.root.after(20, later)

    def _sync_scrollregion(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_scroll_set(self, first, last):
        self.scrollbar.set(first, last)

    def _on_wheel(self, event):
        if self.settings_window is not None and self.settings_window.winfo_exists():
            return
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # ------------------------------------------------------------ input
    def _show_placeholder(self):
        self.placeholder_on = True
        self.input.delete("1.0", "end")
        self.input.insert("1.0", PLACEHOLDER)
        self.input.config(fg=MUTED)

    def _on_focus_in(self, _event):
        if self.placeholder_on:
            self.placeholder_on = False
            self.input.delete("1.0", "end")
            self.input.config(fg=FG)

    def _on_focus_out(self, _event):
        if not self.input.get("1.0", "end").strip():
            self._show_placeholder()

    def _on_return(self, event):
        if event.state & 0x0001:  # Shift+Enter 换行
            return None
        self.send()
        return "break"

    def _read_input(self):
        if self.placeholder_on:
            return ""
        return self.input.get("1.0", "end").strip()

    def _clear_input(self):
        self.placeholder_on = False
        self.input.delete("1.0", "end")
        self.input.config(fg=FG)

    # ------------------------------------------------------------ chat flow
    def _greet(self):
        greeting = "哟，找我什么事？"
        self.history.append({"role": "assistant", "content": greeting})
        self._add_message("assistant", greeting)
        if not self.settings["configured"]:
            self._add_message(
                "system",
                "未配置 AI Key，当前是离线闲聊模式。点右上角「设置」接入 DeepSeek / OpenAI，"
                "或在本机运行 Ollama。")

    def send(self):
        if self.busy:
            return
        text = self._read_input()
        if not text:
            return
        if len(text) > 1000:
            text = text[:1000]
        self._clear_input()
        self._add_message("user", text)
        self.history.append({"role": "user", "content": text})
        self._set_busy(True)
        self._set_status("索隆思考中…", ACCENT)
        self.beacon.set(True)
        threading.Thread(target=self._work, args=(text,), daemon=True).start()

    def _work(self, text):
        try:
            if self.client is not None:
                reply = self.client.reply(self.history)
            else:
                time.sleep(0.35)
                reply = self.offline.reply(text)
            self.queue.put(("reply", reply))
        except AIError as exc:
            self.queue.put(("error", str(exc)))
        except Exception as exc:  # 网络、编码等意外错误
            self.queue.put(("error", f"出错了：{exc}"))

    def _poll(self):
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "reply":
                    self._on_reply(payload)
                elif kind == "error":
                    self._on_error(payload)
        except queue.Empty:
            pass
        self.root.after(80, self._poll)

    def _on_reply(self, text):
        self.history.append({"role": "assistant", "content": text})
        self._add_message("assistant", text)
        self._set_busy(False)
        self._update_status()
        if self.tts_var.get():
            self.speaker.speak(text, on_done=lambda: self.beacon.set(False))
        else:
            self.beacon.set(False)

    def _on_error(self, text):
        self._add_message("system", f"连接失败：{text}\n可以点右上角「设置」检查 Key、网络或 base_url。")
        self._set_busy(False)
        self._update_status()
        self.beacon.set(False)

    def _set_busy(self, busy):
        self.busy = busy
        self.send_button.config(
            state="disabled" if busy else "normal",
            text="…" if busy else "发送",
            bg="#39443f" if busy else ACCENT)

    def _toggle_tts(self):
        self.ai_config["tts"] = bool(self.tts_var.get())
        save_config(self.ai_config)
        self.settings["tts"] = bool(self.tts_var.get())
        if not self.tts_var.get():
            self.speaker.stop()

    def clear_chat(self):
        for child in self.inner.winfo_children():
            child.destroy()
        self.history.clear()
        self._add_message("system", "对话已清空。")
        self._greet()

    # ------------------------------------------------------------ status / settings
    def _update_status(self):
        settings = self.settings
        if settings["configured"]:
            if settings["provider"] == "ollama":
                text = f"本地 Ollama · {settings['model']}"
            else:
                text = f"AI 就绪 · {settings['provider']} / {settings['model']}"
            color = ACCENT
        else:
            text = "离线闲聊 · 未配置 API Key"
            color = WARN
        self.dot.config(fg=color)
        self.status_label.config(text=text, fg=color)

    def _set_status(self, text, color):
        self.dot.config(fg=color)
        self.status_label.config(text=text, fg=color)

    def open_settings(self):
        if self.settings_window is not None and self.settings_window.winfo_exists():
            self.settings_window.lift()
            return
        win = tk.Toplevel(self.root)
        self.settings_window = win
        win.title("AI 设置")
        win.configure(bg=BG)
        win.transient(self.root)
        win.resizable(False, False)
        win.grab_set()
        # 先占住底栏，窗口不够高时也露得出「保存」
        buttons = tk.Frame(win, bg=BG)
        buttons.pack(fill="x", padx=20, pady=18, side="bottom")

        cfg = dict(self.ai_config)
        provider = tk.StringVar(value=cfg.get("provider") or "deepseek")
        base_url = tk.StringVar(value=cfg.get("base_url") or "")
        model = tk.StringVar(value=cfg.get("model") or "")
        api_key = tk.StringVar(value=cfg.get("api_key") or "")
        tts = tk.BooleanVar(value=bool(cfg.get("tts", True)))
        last = {"provider": provider.get()}

        tk.Label(win, text="接入 AI", bg=BG, fg=FG, font=FONT_NAME).pack(
            anchor="w", padx=20, pady=(16, 2))
        tk.Label(win, text="支持 DeepSeek、OpenAI、Ollama 以及其他 OpenAI 兼容接口。",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=20)

        provider_box = tk.Frame(win, bg=BG)
        provider_box.pack(fill="x", padx=20, pady=(12, 4))
        tk.Label(provider_box, text="服务商", bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w")
        choices = tk.Frame(provider_box, bg=BG)
        choices.pack(fill="x", pady=(4, 0))
        for index, (value, label) in enumerate(
                [("deepseek", "DeepSeek"), ("openai", "OpenAI"),
                 ("ollama", "Ollama 本地"), ("custom", "自定义")]):
            tk.Radiobutton(choices, text=label, value=value, variable=provider,
                           bg=BG, fg=FG, selectcolor=INPUT_BG, activebackground=BG,
                           activeforeground=FG, highlightthickness=0, bd=0,
                           font=FONT, command=lambda: _provider_changed()).grid(
                row=index // 2, column=index % 2, sticky="w", padx=(0, 24), pady=3)

        def field(label, variable, show=None):
            tk.Label(win, text=label, bg=BG, fg=MUTED, font=FONT_SMALL).pack(
                anchor="w", padx=20, pady=(9, 2))
            entry = tk.Entry(win, textvariable=variable, bg=INPUT_BG, fg=FG,
                             insertbackground=ACCENT, relief="flat", font=FONT,
                             show=show, bd=0)
            entry.pack(fill="x", padx=20, ipady=6)
            return entry

        def _provider_changed():
            value = provider.get()
            before = PROVIDERS.get(last["provider"], {})
            preset = PROVIDERS.get(value, {})
            if value == "custom":
                pass
            else:
                if not base_url.get().strip() or base_url.get() == before.get("base_url"):
                    base_url.set(preset.get("base_url", ""))
                if not model.get().strip() or model.get() == before.get("model"):
                    model.set(preset.get("model", ""))
            last["provider"] = value

        field("接口地址 base_url", base_url)
        field("模型 model", model)
        key_entry = field("API Key", api_key, show="*")
        self._bind_api_key_entry(key_entry, win)
        key_count = tk.Label(win, text="", bg=BG, fg=MUTED, font=FONT_SMALL)
        key_count.pack(anchor="w", padx=20, pady=(4, 0))

        def _refresh_key_count(*_args):
            count = len(sanitize_api_key(api_key.get()))
            key_count.config(text=f"已填入 {count} 位，点保存后生效" if count else "尚未填写")

        api_key.trace_add("write", _refresh_key_count)
        _refresh_key_count()
        if not cfg.get("api_key") and self.settings.get("api_key"):
            hint = "已从环境变量读取 Key；这里留空会继续使用环境变量。"
        else:
            hint = "Key 会明文保存在 config.json，不要分享这个文件。"
        tk.Label(win, text=hint, bg=BG, fg=MUTED, font=FONT_SMALL,
                 wraplength=380, justify="left").pack(anchor="w", padx=20, pady=(10, 2))
        tk.Checkbutton(win, text="回复时语音播报", variable=tts, bg=BG, fg=FG,
                       selectcolor=INPUT_BG, activebackground=BG, activeforeground=FG,
                       highlightthickness=0, bd=0, font=FONT).pack(
            anchor="w", padx=18, pady=(10, 0))

        tk.Button(buttons, text="保存", command=lambda: _save(), bg=ACCENT, fg="#10170f",
                  activebackground=ACCENT_DARK, relief="flat", bd=0, font=FONT_BOLD,
                  padx=22, pady=7, cursor="hand2").pack(side="right")
        tk.Button(buttons, text="取消", command=win.destroy, bg=PANEL, fg=MUTED,
                  activebackground=BG, activeforeground=FG, relief="flat", bd=0,
                  font=FONT, padx=18, pady=7, cursor="hand2").pack(
            side="right", padx=(0, 8))

        def _save():
            new = dict(self.ai_config)
            new.update({
                "provider": provider.get(),
                "base_url": base_url.get().strip(),
                "model": model.get().strip(),
                "api_key": sanitize_api_key(api_key.get()),
                "tts": bool(tts.get()),
            })
            if not new["base_url"]:
                new["base_url"] = PROVIDERS.get(new["provider"], {}).get("base_url", "")
            if not new["model"]:
                new["model"] = PROVIDERS.get(new["provider"], {}).get("model", "")
            try:
                save_config(new)
            except OSError as exc:
                messagebox.showerror("保存失败", f"无法写入 config.json：{exc}", parent=win)
                return
            self.ai_config = new
            self.settings = resolve_ai(new)
            self.client = AIClient(self.settings) if self.settings["configured"] else None
            self.tts_var.set(bool(new["tts"]))
            self._update_status()
            self._add_message("system", "设置已保存。")
            win.destroy()

        win.update_idletasks()
        width = max(440, win.winfo_reqwidth())
        height = win.winfo_reqheight()
        work = RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
        avail = max(360, (work.bottom - work.top) - 48)
        if height > avail:
            height = avail
        win.geometry(f"{width}x{height}")
        win.minsize(width, min(height, 420))

        win.protocol("WM_DELETE_WINDOW", win.destroy)

    def _bind_api_key_entry(self, entry, win):
        """Ctrl+V 和右键都能粘贴。系统粘贴遇到换行会整段丢掉，这里先清掉。"""

        def paste(_event=None):
            try:
                raw = entry.clipboard_get()
            except tk.TclError:
                return "break"
            cleaned = sanitize_api_key(raw)
            if not cleaned:
                return "break"
            entry.delete(0, "end")
            entry.insert(0, cleaned)
            return "break"

        def popup(event):
            menu = tk.Menu(entry, tearoff=0, bg=PANEL, fg=FG,
                           activebackground=ACCENT, activeforeground="#10170f", bd=0)
            menu.add_command(label="粘贴", command=paste)
            menu.add_command(label="清空", command=lambda: entry.delete(0, "end"))

            def _restore_grab(_event=None):
                if win.winfo_exists():
                    win.grab_set()

            menu.bind("<Unmap>", _restore_grab)
            menu.tk_popup(event.x_root, event.y_root)
            return "break"

        entry.bind("<<Paste>>", paste)
        entry.bind("<Button-3>", popup)

    def close(self):
        try:
            self.beacon.close()
            self.speaker.stop()
        finally:
            self.root.destroy()


def _focus_existing():
    hwnd = user32.FindWindowW(None, CHAT_TITLE)
    if not hwnd:
        return False
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)
    return True


def main():
    global _mutex
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    _mutex = kernel32.CreateMutexW(None, False, "ZoroPetChat_SingleInstance")
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        _focus_existing()
        return 0
    if _focus_existing():
        return 0

    root = tk.Tk()
    ChatApp(root)
    root.attributes("-topmost", True)
    root.lift()
    root.focus_force()
    root.after(400, lambda: root.attributes("-topmost", False))
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
