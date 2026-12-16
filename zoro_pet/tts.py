"""用 Windows 语音合成朗读回复（不需要额外的 Python 包）。"""
import base64
import subprocess
import threading

CREATE_NO_WINDOW = 0x08000000


def _script(text):
    safe = text.replace("'", "''")
    return f"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = 1
$s.Volume = 90
try {{
  $v = $s.GetInstalledVoices() | Where-Object {{ $_.VoiceInfo.Culture.Name -like 'zh*' }} | Select-Object -First 1
  if ($v) {{ $s.SelectVoice($v.VoiceInfo.Name) }}
}} catch {{ }}
$s.Speak('{safe}')
"""


class Speaker:
    def __init__(self):
        self._proc = None
        self._lock = threading.Lock()

    def speak(self, text, on_done=None):
        cleaned = " ".join((text or "").split())[:400]
        if not cleaned:
            if on_done:
                on_done()
            return
        self.stop()
        encoded = base64.b64encode(_script(cleaned).encode("utf-16-le")).decode("ascii")
        try:
            proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                creationflags=CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            if on_done:
                on_done()
            return
        with self._lock:
            self._proc = proc

        def wait():
            try:
                proc.wait(timeout=120)
            except Exception:
                try:
                    proc.kill()
                except OSError:
                    pass
            if on_done:
                on_done()

        threading.Thread(target=wait, name="tts", daemon=True).start()

    def stop(self):
        with self._lock:
            proc = self._proc
            self._proc = None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass
