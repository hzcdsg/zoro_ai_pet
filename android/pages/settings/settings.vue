<template>
  <view class="page">
    <text class="label">服务商</text>
    <view class="chips">
      <text
        v-for="item in providerList"
        :key="item.id"
        :class="item.id === form.provider ? 'chip on' : 'chip'"
        @click="pickProvider(item.id)"
      >{{ item.label }}</text>
    </view>

    <text class="label">接口地址 base_url</text>
    <input class="field" v-model="form.base_url" placeholder="https://api.deepseek.com/v1" placeholder-class="ph" />

    <text class="label">模型 model</text>
    <input class="field" v-model="form.model" placeholder="deepseek-chat" placeholder-class="ph" />

    <text class="label">API Key</text>
    <input class="field" v-model="form.api_key" password placeholder="Ollama 可以留空" placeholder-class="ph" />
    <text v-if="masked" class="hint">已保存 {{ masked }}</text>

    <text v-if="form.provider === 'ollama'" class="warn">
      手机上的 127.0.0.1 是手机自己。Ollama 在电脑上时，这里要填电脑的局域网地址，例如 http://192.168.1.8:11434/v1，并且电脑防火墙要允许这个端口。
    </text>

    <text class="label">对话风格</text>
    <textarea class="field story" v-model="form.persona" maxlength="2000" placeholder="索隆怎么说话" placeholder-class="ph" />
    <button class="ghost" @click="resetPersona">恢复默认风格</button>
    <text class="hint">这里是发给 AI 的人设。接了 DeepSeek、OpenAI 或 Ollama 之后才会按这段话说话。没填 Key 时仍是原来的离线短句，不读这段。</text>

    <view class="row">
      <text>语音播报</text>
      <switch :checked="form.tts" color="#93c27c" @change="onTts" />
    </view>

    <text class="label">语音包</text>
    <view
      v-for="item in voices"
      :key="item.id"
      :class="selectedVoice(item) ? 'voice on' : 'voice'"
      @click="pickVoice(item)"
    >
      <text>{{ item.label }}</text>
    </view>
    <button class="ghost" @click="refreshVoices">{{ loadingVoices ? '正在读取…' : '读取本机语音包' }}</button>
    <button class="ghost" @click="previewVoice">试听</button>
    <button class="ghost" @click="installVoices">安装或更换系统语音包</button>
    <text class="hint">小米会拦住正式包，不让它看见系统语音。试听时如果弹出权限，请允许「读取应用列表」。也可以到 设置 → 应用设置 → 索隆桌宠 → 权限管理，打开这一项，再点「读取本机语音包」。首选引擎用小爱即可。</text>

    <button class="primary" @click="save">保存</button>
    <text class="hint">Key 只写在这台手机里，不会上传到别的地方。对话会发给上面填写的服务。</text>
  </view>
</template>

<script>
import { PROVIDERS, SYSTEM_PROMPT, maskKey, resolveAi, sanitizeApiKey } from '../../common/ai.js'
import { loadAiConfig, saveAiConfig } from '../../common/storage.js'
import { loadVoicePacks, openVoiceSettings, speakSpeech, stopSpeech } from '../../common/tts.js'

export default {
  data() {
    const saved = loadAiConfig()
    return {
      form: {
        provider: saved.provider || 'deepseek',
        base_url: saved.base_url || '',
        model: saved.model || '',
        api_key: saved.api_key || '',
        tts: saved.tts !== false,
        ttsEngine: saved.ttsEngine || '',
        ttsVoice: saved.ttsVoice || '',
        ttsLabel: saved.ttsLabel || '',
        temperature: saved.temperature,
        max_tokens: saved.max_tokens,
        timeout: saved.timeout,
        persona: saved.persona || SYSTEM_PROMPT
      },
      masked: maskKey(saved.api_key || ''),
      voices: (saved.ttsEngine || saved.ttsVoice)
        ? [
            { id: 'default', engine: '', voice: '', label: '系统默认（当前）' },
            {
              id: (saved.ttsEngine || '') + '::' + (saved.ttsVoice || ''),
              engine: saved.ttsEngine || '',
              voice: saved.ttsVoice || '',
              label: saved.ttsLabel || '已选语音包'
            }
          ]
        : [{ id: 'default', engine: '', voice: '', label: '系统默认（当前）' }],
      loadingVoices: false
    }
  },
  onUnload() {
    stopSpeech()
  },
  computed: {
    providerList() {
      return Object.keys(PROVIDERS).map((id) => ({ id, label: PROVIDERS[id].label }))
    }
  },
  methods: {
    pickProvider(id) {
      const preset = PROVIDERS[id] || PROVIDERS.custom
      this.form.provider = id
      this.form.base_url = preset.base_url
      this.form.model = preset.model
    },
    onTts(event) {
      this.form.tts = !!(event.detail && event.detail.value)
    },
    resetPersona() {
      this.form.persona = SYSTEM_PROMPT
    },
    selectedVoice(item) {
      return (this.form.ttsEngine || '') === (item.engine || '') && (this.form.ttsVoice || '') === (item.voice || '')
    },
    pickVoice(item) {
      this.form.ttsEngine = item.engine || ''
      this.form.ttsVoice = item.voice || ''
      this.form.ttsLabel = item.id === 'default' ? '' : (item.label || '')
    },
    refreshVoices() {
      // #ifdef APP-PLUS
      if (this.loadingVoices) return
      this.loadingVoices = true
      loadVoicePacks((list) => {
        this.loadingVoices = false
        this.voices = list && list.length ? list : this.voices
        if (!list || list.length < 2) {
          uni.showToast({ title: '没有读到其他语音包，先选系统默认', icon: 'none' })
        }
      })
      // #endif
      // #ifndef APP-PLUS
      uni.showToast({ title: '只有安卓安装包里可以换语音包', icon: 'none' })
      // #endif
    },
    previewVoice() {
      // #ifdef APP-PLUS
      speakSpeech('哟，这是现在的声音。', () => {}, (message) => {
        uni.showToast({ title: message, icon: 'none', duration: 3500 })
      }, {
        engine: this.form.ttsEngine || '',
        voice: this.form.ttsVoice || ''
      })
      // #endif
    },
    installVoices() {
      // #ifdef APP-PLUS
      stopSpeech()
      if (!openVoiceSettings()) {
        uni.showToast({ title: '这个系统没有打开语音设置的入口', icon: 'none' })
      }
      // #endif
    },
    save() {
      const next = {
        provider: this.form.provider,
        base_url: (this.form.base_url || '').trim(),
        model: (this.form.model || '').trim(),
        api_key: sanitizeApiKey(this.form.api_key),
        temperature: this.form.temperature,
        max_tokens: this.form.max_tokens,
        timeout: this.form.timeout,
        tts: this.form.tts !== false,
        ttsEngine: this.form.ttsEngine || '',
        ttsVoice: this.form.ttsVoice || '',
        ttsLabel: this.form.ttsLabel || '',
        persona: (this.form.persona || '').trim() === SYSTEM_PROMPT.trim() ? '' : (this.form.persona || '').trim()
      }
      const resolved = resolveAi(next)
      if (next.provider !== 'ollama' && !resolved.api_key) {
        uni.showModal({
          title: '没有填写 Key',
          content: '保存后会使用离线闲聊，不联网。',
          confirmText: '仍然保存',
          success: (res) => {
            if (res.confirm) this.write(next)
          }
        })
        return
      }
      this.write(next)
    },
    write(next) {
      saveAiConfig(next)
      this.form.api_key = next.api_key
      this.masked = maskKey(next.api_key)
      uni.showToast({ title: '已保存', icon: 'success' })
      setTimeout(() => uni.navigateBack(), 400)
    }
  }
}
</script>

<style>
.page {
  min-height: 100vh;
  padding: 28rpx 36rpx 48rpx;
  background: #121618;
  box-sizing: border-box;
}
.label {
  display: block;
  color: #8b9a95;
  font-size: 24rpx;
  margin: 22rpx 0 10rpx;
}
.chips {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
}
.chip {
  margin: 0 12rpx 12rpx 0;
  padding: 12rpx 22rpx;
  border-radius: 999rpx;
  background: #1b2226;
  color: #ece7d9;
  font-size: 26rpx;
}
.chip.on {
  background: #93c27c;
  color: #10170f;
}
.field {
  background: #0d1112;
  color: #ece7d9;
  border-radius: 14rpx;
  padding: 20rpx 18rpx;
  font-size: 28rpx;
}
.story {
  width: 100%;
  height: 360rpx;
  line-height: 1.55;
}
.ph {
  color: #5f6d68;
}
.hint,
.warn {
  display: block;
  margin-top: 14rpx;
  color: #8b9a95;
  font-size: 24rpx;
  line-height: 1.55;
}
.warn {
  color: #d7a45f;
}
.row {
  margin: 28rpx 0;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  color: #ece7d9;
  font-size: 28rpx;
}
.primary,
.ghost {
  margin-top: 12rpx;
  border-radius: 16rpx;
  font-size: 28rpx;
}
.primary {
  background: #93c27c;
  color: #10170f;
  font-size: 30rpx;
}
.ghost {
  background: #1b2226;
  color: #ece7d9;
}
.voice {
  margin-bottom: 12rpx;
  padding: 18rpx 20rpx;
  border-radius: 14rpx;
  background: #1b2226;
  color: #ece7d9;
  font-size: 26rpx;
}
.voice.on {
  background: #2f4b3e;
  color: #93c27c;
}
</style>
