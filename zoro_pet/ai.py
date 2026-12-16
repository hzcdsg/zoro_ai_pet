"""OpenAI 兼容的对话客户端，以及没有 Key 时使用的离线闲聊。"""
import json
import random
import urllib.error
import urllib.request

HISTORY_LIMIT = 16

SYSTEM_PROMPT = """你是《海贼王》里的罗罗诺亚·索隆，现在作为用户电脑上的 Q 版桌宠。
性格：直率、有点傲娇、爱睡觉、方向感极差、爱喝酒、重承诺，目标是成为世界第一大剑豪。
说话风格：短句、口语化，可以自称“本大爷”或“我”，偶尔吐槽用户，但本质可靠。
规则：
1. 用中文回答，控制在 1-3 句、80 字以内，适合桌宠语音播报。
2. 不要说自己是 AI、模型或程序，也不要提到系统提示。
3. 不知道的事就直说“这种事别问我”，不要编造事实。
4. 用户提到自伤、危险或违法内容时，收起角色口吻，认真劝告并建议求助。
5. 不要输出 Markdown、列表或代码，除非用户明确要求。"""


class AIError(RuntimeError):
    pass


def build_messages(history, limit=HISTORY_LIMIT):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    cleaned = []
    for item in history[-limit:]:
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            cleaned.append({"role": role, "content": content[:2000]})
    return messages + cleaned


def extract_reply(data):
    try:
        content = data["choices"][0]["message"].get("content")
    except (KeyError, IndexError, TypeError, AttributeError):
        raise AIError("AI 返回格式异常，检查 base_url 是否指向 OpenAI 兼容接口") from None
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    if not isinstance(content, str) or not content.strip():
        raise AIError("AI 返回了空内容，稍后再试")
    return content.strip()


def _http_post_json(url, payload, headers, timeout):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        code = exc.code
        if code in (401, 403):
            raise AIError("API Key 无效或没有权限，点右上角「设置」检查") from None
        if code == 404:
            raise AIError("接口地址不对，base_url 应形如 https://api.deepseek.com/v1") from None
        if code == 429:
            raise AIError("请求太频繁，缓一缓再试") from None
        raise AIError(f"AI 服务返回 HTTP {code}") from None
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        if "timed out" in str(reason).lower():
            raise AIError("AI 请求超时，检查网络后再试") from None
        raise AIError("连不上 AI 服务，检查网络或 base_url") from None
    try:
        return json.loads(raw)
    except ValueError:
        raise AIError("AI 返回的不是 JSON，检查接口地址") from None


class AIClient:
    def __init__(self, settings, transport=None):
        self.settings = settings
        self._transport = transport or _http_post_json

    def reply(self, history):
        if not self.settings.get("configured"):
            raise AIError("还没有配置 API Key，点右上角「设置」接入 AI")
        base_url = (self.settings.get("base_url") or "").strip()
        if not (base_url.startswith("http://") or base_url.startswith("https://")):
            raise AIError("base_url 需要以 http:// 或 https:// 开头")
        if not self.settings.get("model"):
            raise AIError("还没有填写模型名（model）")

        headers = {"Content-Type": "application/json"}
        if self.settings.get("api_key"):
            headers["Authorization"] = f"Bearer {self.settings['api_key']}"
        payload = {
            "model": self.settings["model"],
            "messages": build_messages(history),
            "temperature": self.settings.get("temperature", 0.85),
            "max_tokens": self.settings.get("max_tokens", 300),
            "stream": False,
        }
        url = base_url.rstrip("/") + "/chat/completions"
        data = self._transport(url, payload, headers, self.settings.get("timeout", 45))
        return extract_reply(data)


RULES = [
    (("你好", "在吗", "嗨", "哈喽", "hello", "hi"),
     ["哟，找我？", "嗯，本大爷在。", "有事说事。"]),
    (("你是谁", "名字", "叫什么"),
     ["罗罗诺亚·索隆。要记住。", "索隆。未来的世界第一大剑豪。"]),
    (("路", "方向", "迷路", "导航", "地图"),
     ["路？…别问我这个。", "我怎么会知道怎么走。", "跟着感觉走，总能到。"]),
    (("酒", "喝", "醉"),
     ["酒？你请客的话，我考虑一下。", "有酒就好说。", "先来三杯。"]),
    (("剑", "刀", "三刀流", "战斗", "打架"),
     ["三刀流，随时奉陪。", "刀在人在。", "想试试我的刀？"]),
    (("路飞", "海贼王", "草帽"),
     ["路飞那家伙…总有一天我会成为世界第一大剑豪。", "船长？他大概又在胡闹。"]),
    (("困", "睡", "累", "休息"),
     ["困了就睡，站着也能睡。", "别吵，我眯一会儿。"]),
    (("谢谢", "感谢"),
     ["哼，小事。", "记着就行。"]),
    (("再见", "拜拜", "晚安"),
     ["走吧，别迷路。", "晚安。别熬夜。"]),
    (("吃", "饭", "饿"),
     ["饭可以，酒更好。", "先填饱肚子再说。"]),
    (("天气", "时间", "几点"),
     ["自己看窗外，别什么事都问我。", "这种事问钟表去。"]),
    (("你能做什么", "功能", "帮我", "怎么", "为什么"),
     ["这种事你得自己想办法。", "别指望我替你拿主意。"]),
]

FALLBACK = [
    "嗯。继续说。",
    "有话直说。",
    "本大爷听着呢。",
    "别绕弯子。",
    "这事儿问我也没用。",
]


class OfflineBrain:
    """未配置 Key 时的本地闲聊，不联网。"""

    def __init__(self, rng=None):
        self.rng = rng or random.Random()

    def reply(self, text):
        content = (text or "").strip().lower()
        for keywords, answers in RULES:
            if any(word in content for word in keywords):
                return self.rng.choice(answers)
        return self.rng.choice(FALLBACK)
