import unittest
from random import Random

from zoro_pet.ai import (AIClient, AIError, OfflineBrain, SYSTEM_PROMPT,
                         build_messages, extract_reply)
from zoro_pet.config import resolve_ai


class MessagesTest(unittest.TestCase):
    def test_system_prompt_first_and_history_limited(self):
        history = [{"role": "user", "content": str(i)} for i in range(20)]
        messages = build_messages(history, limit=4)
        self.assertEqual(messages[0], {"role": "system", "content": SYSTEM_PROMPT})
        self.assertEqual([m["content"] for m in messages[1:]], ["16", "17", "18", "19"])

    def test_invalid_history_entries_dropped(self):
        messages = build_messages([
            {"role": "system", "content": "hack"},
            {"role": "user", "content": "  "},
            {"role": "assistant", "content": "在。"},
        ])
        self.assertEqual(messages[1:], [{"role": "assistant", "content": "在。"}])


class ExtractReplyTest(unittest.TestCase):
    def test_plain_content(self):
        data = {"choices": [{"message": {"content": "  三刀流。 "}}]}
        self.assertEqual(extract_reply(data), "三刀流。")

    def test_list_content(self):
        data = {"choices": [{"message": {"content": [{"text": "哼，"}, {"text": "小事。"}]}}]}
        self.assertEqual(extract_reply(data), "哼，小事。")

    def test_missing_content_raises(self):
        with self.assertRaises(AIError):
            extract_reply({"choices": []})


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.seen = {}

        def transport(url, payload, headers, timeout):
            self.seen.update(url=url, payload=payload, headers=headers, timeout=timeout)
            return {"choices": [{"message": {"content": "别迷路。"}}]}

        self.client = AIClient(resolve_ai({"provider": "deepseek", "api_key": "sk-x"}),
                               transport=transport)

    def test_request_shape(self):
        reply = self.client.reply([{"role": "user", "content": "你好"}])
        self.assertEqual(reply, "别迷路。")
        self.assertEqual(self.seen["url"], "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(self.seen["payload"]["model"], "deepseek-chat")
        self.assertEqual(self.seen["headers"]["Authorization"], "Bearer sk-x")
        self.assertFalse(self.seen["payload"]["stream"])

    def test_unconfigured_client_raises(self):
        client = AIClient(resolve_ai({"provider": "custom"}, environ={}))
        with self.assertRaises(AIError):
            client.reply([])

    def test_invalid_base_url_raises(self):
        settings = resolve_ai({"provider": "custom", "base_url": "ftp://x",
                               "model": "m", "api_key": "k"})
        with self.assertRaises(AIError):
            AIClient(settings).reply([])


class OfflineBrainTest(unittest.TestCase):
    def test_keyword_reply(self):
        brain = OfflineBrain(Random(1))
        self.assertIn(brain.reply("来点酒"), [
            "酒？你请客的话，我考虑一下。", "有酒就好说。", "先来三杯。"])

    def test_fallback_reply(self):
        brain = OfflineBrain(Random(1))
        self.assertTrue(brain.reply("量子力学是什么"))

    def test_empty_input(self):
        brain = OfflineBrain(Random(1))
        self.assertTrue(brain.reply(""))


if __name__ == "__main__":
    unittest.main()
