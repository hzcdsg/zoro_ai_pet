"""路径、动画参数与 AI 配置。"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FRAMES_DIR = ASSETS / "frames"
TURNTABLE_DIR = ASSETS / "turntable"
AVATAR = ROOT / "docs" / "avatar.png"
CONFIG_PATH = ROOT / "config.json"

SCALE = 0.62          # 480x600 -> 297x372
FPS = 24
MARGIN_RIGHT = 40
MARGIN_BOTTOM = 8
HOP_FRAMES = 12

STATES = ("idle", "talk", "wave", "nod", "sit", "run", "smug")
RANDOM_ACTIONS = ("wave", "nod", "sit", "run", "smug")
RANDOM_INTERVAL = 10.0   # 秒，空闲时随机动作的间隔
TURNTABLE_STEP = 10   # 度/帧，对应 assets/turntable/angle_XXXX.png

TALK_PORT = 48766
CHAT_TITLE = "索隆 · 桌宠对话"
PET_TITLE = "ZoroPet"
TALK_TIMEOUT = 5.0

PROVIDERS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "env": "DEEPSEEK_API_KEY",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "env": "OPENAI_API_KEY",
    },
    "ollama": {
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen2.5:7b",
        "env": "",
    },
    "custom": {
        "base_url": "",
        "model": "",
        "env": "",
    },
}

AI_DEFAULTS = {
    "provider": "deepseek",
    "base_url": "",
    "model": "",
    "api_key": "",
    "temperature": 0.85,
    "max_tokens": 300,
    "timeout": 45,
    "tts": True,
}

PET_DEFAULTS = {
    "random_actions": True,
}


def _read_raw(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_raw(raw, path):
    Path(path).write_text(
        json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_config(path=CONFIG_PATH):
    raw = _read_raw(path)
    ai = dict(AI_DEFAULTS)
    ai.update(raw.get("ai") or {})
    return {"ai": ai}


def save_config(ai, path=CONFIG_PATH):
    raw = _read_raw(path)
    raw["ai"] = ai
    _write_raw(raw, path)


def load_pet_prefs(path=CONFIG_PATH):
    raw = _read_raw(path)
    pet = dict(PET_DEFAULTS)
    pet.update(raw.get("pet") or {})
    pet["random_actions"] = bool(pet.get("random_actions", True))
    return pet


def save_pet_prefs(pet, path=CONFIG_PATH):
    raw = _read_raw(path)
    raw["pet"] = pet
    _write_raw(raw, path)


def sanitize_api_key(value):
    """去掉复制时带上的换行、引号和 Bearer 前缀。

    输入框不允许换行，系统粘贴一旦遇到换行就会整段失败，所以保存前也要清一遍。
    """
    if not value:
        return ""
    text = str(value).replace("\ufeff", "").replace("\u200b", "").replace("\u00a0", " ")
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    if text[:7].lower() == "bearer ":
        text = text[7:].strip()
    return "".join(text.split())


def resolve_ai(ai, environ=None):
    """把配置补全成客户端可直接使用的设置；Key 优先读配置，其次环境变量。"""
    env = os.environ if environ is None else environ
    provider = (ai.get("provider") or "deepseek").strip().lower()
    preset = PROVIDERS.get(provider, PROVIDERS["custom"])
    base_url = (ai.get("base_url") or preset["base_url"]).strip()
    model = (ai.get("model") or preset["model"]).strip()
    key = sanitize_api_key(ai.get("api_key") or "")

    if not key:
        for name in ("ZORO_PET_API_KEY", preset.get("env", "")):
            if name and env.get(name):
                key = sanitize_api_key(env[name])
                break

    return {
        "provider": provider,
        "base_url": base_url,
        "model": model,
        "api_key": key,
        "temperature": float(ai.get("temperature", 0.85)),
        "max_tokens": int(ai.get("max_tokens", 300)),
        "timeout": int(ai.get("timeout", 45)),
        "tts": bool(ai.get("tts", True)),
        "configured": bool(key) or provider == "ollama",
    }


def mask_key(key):
    if not key:
        return ""
    if len(key) <= 8:
        return "•" * len(key)
    return key[:3] + "…" + key[-4:]
