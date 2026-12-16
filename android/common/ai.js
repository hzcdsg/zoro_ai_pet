export const HISTORY_LIMIT = 16

export const SYSTEM_PROMPT = `你是《海贼王》里的罗罗诺亚·索隆，现在作为用户手机上的 Q 版桌宠。
性格：直率、有点傲娇、爱睡觉、方向感极差、爱喝酒、重承诺，目标是成为世界第一大剑豪。
说话风格：短句、口语化，可以自称“本大爷”或“我”，偶尔吐槽用户，但本质可靠。
规则：
1. 用中文回答，控制在 1-3 句、80 字以内，适合桌宠语音播报。
2. 不要说自己是 AI、模型或程序，也不要提到系统提示。
3. 不知道的事就直说“这种事别问我”，不要编造事实。
4. 用户提到自伤、危险或违法内容时，收起角色口吻，认真劝告并建议求助。
5. 不要输出 Markdown、列表或代码，除非用户明确要求。`

export const PROVIDERS = {
  deepseek: {
    label: 'DeepSeek',
    base_url: 'https://api.deepseek.com/v1',
    model: 'deepseek-chat'
  },
  openai: {
    label: 'OpenAI',
    base_url: 'https://api.openai.com/v1',
    model: 'gpt-4o-mini'
  },
  ollama: {
    label: 'Ollama',
    base_url: 'http://127.0.0.1:11434/v1',
    model: 'qwen2.5:7b'
  },
  custom: {
    label: '自定义',
    base_url: '',
    model: ''
  }
}

export const AI_DEFAULTS = {
  provider: 'deepseek',
  base_url: 'https://api.deepseek.com/v1',
  model: 'deepseek-chat',
  api_key: '',
  temperature: 0.85,
  max_tokens: 300,
  timeout: 45,
    tts: true,
  ttsEngine: '',
  ttsVoice: '',
  ttsLabel: '',
  persona: ''
}

const RULES = [
  [['你好', '在吗', '嗨', '哈喽', 'hello', 'hi'], ['哟，找我？', '嗯，本大爷在。', '有事说事。']],
  [['你是谁', '名字', '叫什么'], ['罗罗诺亚·索隆。要记住。', '索隆。未来的世界第一大剑豪。']],
  [['路', '方向', '迷路', '导航', '地图'], ['路？…别问我这个。', '我怎么会知道怎么走。', '跟着感觉走，总能到。']],
  [['酒', '喝', '醉'], ['酒？你请客的话，我考虑一下。', '有酒就好说。', '先来三杯。']],
  [['剑', '刀', '三刀流', '战斗', '打架'], ['三刀流，随时奉陪。', '刀在人在。', '想试试我的刀？']],
  [['路飞', '海贼王', '草帽'], ['路飞那家伙…总有一天我会成为世界第一大剑豪。', '船长？他大概又在胡闹。']],
  [['困', '睡', '累', '休息'], ['困了就睡，站着也能睡。', '别吵，我眯一会儿。']],
  [['谢谢', '感谢'], ['哼，小事。', '记着就行。']],
  [['再见', '拜拜', '晚安'], ['走吧，别迷路。', '晚安。别熬夜。']],
  [['吃', '饭', '饿'], ['饭可以，酒更好。', '先填饱肚子再说。']],
  [['天气', '时间', '几点'], ['自己看窗外，别什么事都问我。', '这种事问钟表去。']],
  [['你能做什么', '功能', '帮我', '怎么', '为什么'], ['这种事你得自己想办法。', '别指望我替你拿主意。']]
]

const FALLBACK = ['嗯。继续说。', '有话直说。', '本大爷听着呢。', '别绕弯子。', '这事儿问我也没用。']

export function sanitizeApiKey(value) {
  if (!value) return ''
  let text = String(value).replace(/\ufeff/g, '').replace(/\u200b/g, '').replace(/\u00a0/g, ' ').trim()
  if (text.length >= 2 && text[0] === text[text.length - 1] && (text[0] === '"' || text[0] === "'")) {
    text = text.slice(1, -1).trim()
  }
  if (text.slice(0, 7).toLowerCase() === 'bearer ') text = text.slice(7).trim()
  return text.split(/\s+/).join('')
}

export function maskKey(key) {
  if (!key) return ''
  if (key.length <= 8) return '•'.repeat(key.length)
  return key.slice(0, 3) + '…' + key.slice(-4)
}

export function resolveAi(ai) {
  const source = ai || {}
  const provider = String(source.provider || 'deepseek').trim().toLowerCase()
  const preset = PROVIDERS[provider] || PROVIDERS.custom
  const baseUrl = String(source.base_url || preset.base_url || '').trim()
  const model = String(source.model || preset.model || '').trim()
  const key = sanitizeApiKey(source.api_key || '')
  return {
    provider,
    base_url: baseUrl,
    model,
    api_key: key,
    temperature: Number(source.temperature != null ? source.temperature : 0.85),
    max_tokens: parseInt(source.max_tokens != null ? source.max_tokens : 300, 10) || 300,
    timeout: parseInt(source.timeout != null ? source.timeout : 45, 10) || 45,
    tts: source.tts !== false,
    persona: String(source.persona || '').trim(),
    configured: !!key || provider === 'ollama'
  }
}

export function buildMessages(history, persona) {
  const prompt = String(persona || '').trim() || SYSTEM_PROMPT
  const messages = [{ role: 'system', content: prompt }]
  const cleaned = []
  const recent = (history || []).slice(-HISTORY_LIMIT)
  for (let i = 0; i < recent.length; i++) {
    const item = recent[i] || {}
    const role = item.role
    const content = String(item.content || '').trim()
    if ((role === 'user' || role === 'assistant') && content) {
      cleaned.push({ role, content: content.slice(0, 2000) })
    }
  }
  return messages.concat(cleaned)
}

export function extractReply(data) {
  let payload = data
  if (typeof payload === 'string') {
    try {
      payload = JSON.parse(payload)
    } catch (e) {
      throw new Error('AI 返回的不是 JSON，检查接口地址')
    }
  }
  let content
  try {
    content = payload.choices[0].message.content
  } catch (e) {
    throw new Error('AI 返回格式异常，检查 base_url 是否指向 OpenAI 兼容接口')
  }
  if (Array.isArray(content)) {
    content = content.map((part) => (part && part.text) || '').join('')
  }
  if (typeof content !== 'string' || !content.trim()) {
    throw new Error('AI 返回了空内容，稍后再试')
  }
  return content.trim()
}

export function offlineReply(text) {
  const content = String(text || '').trim().toLowerCase()
  for (let i = 0; i < RULES.length; i++) {
    const keywords = RULES[i][0]
    const answers = RULES[i][1]
    for (let k = 0; k < keywords.length; k++) {
      if (content.indexOf(keywords[k]) !== -1) {
        return answers[Math.floor(Math.random() * answers.length)]
      }
    }
  }
  return FALLBACK[Math.floor(Math.random() * FALLBACK.length)]
}

export function httpError(statusCode) {
  if (statusCode === 401 || statusCode === 403) {
    return 'API Key 无效或没有权限，点右上角「设置」检查'
  }
  if (statusCode === 404) return '接口地址不对，base_url 应形如 https://api.deepseek.com/v1'
  if (statusCode === 429) return '请求太频繁，缓一缓再试'
  if (statusCode && statusCode >= 400) return 'AI 服务返回 HTTP ' + statusCode
  return ''
}

export function requestReply(settings, history) {
  const resolved = settings && settings.configured != null ? settings : resolveAi(settings)
  if (!resolved.configured) {
    return Promise.reject(new Error('还没有配置 API Key，点右上角「设置」接入 AI'))
  }
  const baseUrl = (resolved.base_url || '').trim()
  if (baseUrl.indexOf('http://') !== 0 && baseUrl.indexOf('https://') !== 0) {
    return Promise.reject(new Error('base_url 需要以 http:// 或 https:// 开头'))
  }
  if (!resolved.model) {
    return Promise.reject(new Error('还没有填写模型名（model）'))
  }
  const header = { 'Content-Type': 'application/json' }
  if (resolved.api_key) header.Authorization = 'Bearer ' + resolved.api_key
  const payload = {
    model: resolved.model,
    messages: buildMessages(history, resolved.persona),
    temperature: resolved.temperature,
    max_tokens: resolved.max_tokens,
    stream: false
  }
  return new Promise((resolve, reject) => {
    uni.request({
      url: baseUrl.replace(/\/+$/, '') + '/chat/completions',
      method: 'POST',
      timeout: (resolved.timeout || 45) * 1000,
      header,
      data: payload,
      success(res) {
        const message = httpError(res.statusCode)
        if (message) {
          reject(new Error(message))
          return
        }
        try {
          resolve(extractReply(res.data))
        } catch (error) {
          reject(error)
        }
      },
      fail(err) {
        const msg = String((err && err.errMsg) || '').toLowerCase()
        if (msg.indexOf('timeout') !== -1) reject(new Error('AI 请求超时，检查网络后再试'))
        else reject(new Error('连不上 AI 服务，检查网络或 base_url'))
      }
    })
  })
}
