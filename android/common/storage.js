import { AI_DEFAULTS } from './ai.js'

const KEY = 'zoro_ai_config'

export function loadAiConfig() {
  let raw = {}
  try {
    const stored = uni.getStorageSync(KEY)
    if (stored && typeof stored === 'object') raw = stored
  } catch (e) {
    raw = {}
  }
  return Object.assign({}, AI_DEFAULTS, raw)
}

export function saveAiConfig(ai) {
  uni.setStorageSync(KEY, {
    provider: ai.provider,
    base_url: ai.base_url,
    model: ai.model,
    api_key: ai.api_key,
    temperature: Number(ai.temperature),
    max_tokens: parseInt(ai.max_tokens, 10) || 300,
    timeout: parseInt(ai.timeout, 10) || 45,
    tts: ai.tts !== false,
    ttsEngine: ai.ttsEngine || '',
    ttsVoice: ai.ttsVoice || '',
    ttsLabel: ai.ttsLabel || '',
    persona: ai.persona || ''
  })
}
