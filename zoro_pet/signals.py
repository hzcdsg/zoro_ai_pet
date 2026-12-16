"""桌宠与聊天窗口之间的本地 UDP 心跳：告诉桌宠什么时候播放说话动作。"""
import socket
import threading
import time

from .config import TALK_PORT, TALK_TIMEOUT


def send_talk(talking, port=TALK_PORT):
    payload = b"talk" if talking else b"idle"
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.sendto(payload, ("127.0.0.1", port))
        finally:
            sock.close()
    except OSError:
        pass


class TalkSignal:
    """桌宠进程内的接收端。没收到心跳就自动回到待机。"""

    def __init__(self, port=TALK_PORT, timeout=TALK_TIMEOUT):
        self.timeout = timeout
        self._talking = False
        self._last = 0.0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.sock = None
        self._thread = None
        self.port = port
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(("127.0.0.1", port))
            sock.settimeout(0.5)
            self.sock = sock
            self.port = sock.getsockname()[1]
        except OSError:
            return
        self._thread = threading.Thread(target=self._loop, name="talk-signal", daemon=True)
        self._thread.start()

    def _loop(self):
        while not self._stop.is_set():
            try:
                data, _ = self.sock.recvfrom(64)
            except socket.timeout:
                continue
            except OSError:
                break
            if data == b"talk":
                self._set(True)
            elif data == b"idle":
                self._set(False)

    def _set(self, talking):
        with self._lock:
            self._talking = talking
            self._last = time.monotonic()

    def active(self):
        with self._lock:
            return self._talking and time.monotonic() - self._last < self.timeout

    def close(self):
        self._stop.set()
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass


class TalkBeacon:
    """聊天进程内的发送端，每隔一秒补发一次心跳。"""

    def __init__(self, port=TALK_PORT, interval=1.0):
        self.port = port
        self.interval = interval
        self._talking = False
        self._lock = threading.Lock()
        self._stop = threading.Event()
        send_talk(False, self.port)
        self._thread = threading.Thread(target=self._loop, name="talk-beacon", daemon=True)
        self._thread.start()

    def _loop(self):
        while not self._stop.wait(self.interval):
            with self._lock:
                send_talk(self._talking, self.port)

    def set(self, talking):
        with self._lock:
            self._talking = talking
        send_talk(talking, self.port)

    def close(self):
        self.set(False)
        self._stop.set()
