import json
import tempfile
import unittest
from pathlib import Path

from zoro_pet.config import (AI_DEFAULTS, load_config, load_pet_prefs, mask_key,
                             resolve_ai, sanitize_api_key, save_config, save_pet_prefs)


class ConfigTest(unittest.TestCase):
    def test_load_missing_file_uses_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(Path(tmp) / "missing.json")
        self.assertEqual(cfg["ai"]["provider"], AI_DEFAULTS["provider"])
        self.assertEqual(cfg["ai"]["api_key"], "")

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            ai = dict(AI_DEFAULTS, provider="openai", api_key="sk-test", tts=False)
            save_config(ai, path)
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(raw["ai"]["api_key"], "sk-test")
            loaded = load_config(path)
        self.assertEqual(loaded["ai"]["provider"], "openai")
        self.assertFalse(loaded["ai"]["tts"])

    def test_provider_defaults_fill_base_url_and_model(self):
        settings = resolve_ai({"provider": "deepseek"}, environ={})
        self.assertEqual(settings["base_url"], "https://api.deepseek.com/v1")
        self.assertEqual(settings["model"], "deepseek-chat")
        self.assertFalse(settings["configured"])

    def test_provider_specific_env_key(self):
        settings = resolve_ai({"provider": "deepseek"}, environ={"DEEPSEEK_API_KEY": "sk-env"})
        self.assertEqual(settings["api_key"], "sk-env")
        self.assertTrue(settings["configured"])

    def test_generic_env_key_wins(self):
        settings = resolve_ai(
            {"provider": "openai"},
            environ={"ZORO_PET_API_KEY": "sk-generic", "OPENAI_API_KEY": "sk-openai"})
        self.assertEqual(settings["api_key"], "sk-generic")

    def test_config_key_wins_over_env(self):
        settings = resolve_ai({"provider": "openai", "api_key": "sk-config"},
                              environ={"OPENAI_API_KEY": "sk-env"})
        self.assertEqual(settings["api_key"], "sk-config")

    def test_ollama_needs_no_key(self):
        settings = resolve_ai({"provider": "ollama"}, environ={})
        self.assertTrue(settings["configured"])
        self.assertTrue(settings["base_url"].startswith("http://127.0.0.1"))

    def test_custom_without_key_is_offline(self):
        settings = resolve_ai({"provider": "custom", "base_url": "http://x/v1",
                               "model": "m"}, environ={})
        self.assertFalse(settings["configured"])

    def test_sanitize_api_key_drops_copy_artifacts(self):
        self.assertEqual(sanitize_api_key("  sk-abc\r\n"), "sk-abc")
        self.assertEqual(sanitize_api_key('"sk-abc"'), "sk-abc")
        self.assertEqual(sanitize_api_key("Bearer sk-abc"), "sk-abc")
        self.assertEqual(sanitize_api_key("sk-ab\u200bc"), "sk-abc")
        self.assertEqual(sanitize_api_key(""), "")

    def test_resolve_sanitizes_pasted_key(self):
        settings = resolve_ai({"provider": "deepseek", "api_key": "sk-abc\n"}, environ={})
        self.assertEqual(settings["api_key"], "sk-abc")
        self.assertTrue(settings["configured"])

    def test_mask_key(self):
        self.assertEqual(mask_key(""), "")
        self.assertEqual(mask_key("short"), "•••••")
        self.assertEqual(mask_key("sk-1234567890"), "sk-…7890")

    def test_pet_prefs_default_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            prefs = load_pet_prefs(path)
            self.assertTrue(prefs["random_actions"])
            prefs["random_actions"] = False
            save_pet_prefs(prefs, path)
            self.assertFalse(load_pet_prefs(path)["random_actions"])

    def test_pet_prefs_preserve_ai_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            save_config(dict(AI_DEFAULTS, provider="ollama"), path)
            save_pet_prefs({"random_actions": False}, path)
            raw = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(raw["ai"]["provider"], "ollama")
        self.assertFalse(raw["pet"]["random_actions"])


if __name__ == "__main__":
    unittest.main()
