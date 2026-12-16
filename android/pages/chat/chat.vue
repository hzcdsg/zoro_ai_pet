<template>
  <view class="page">
    <scroll-view class="list" scroll-y :scroll-into-view="anchor" scroll-with-animation>
      <view v-for="item in messages" :id="'m' + item.id" :key="item.id" :class="'bubble ' + item.role">
        <text>{{ item.text }}</text>
      </view>
    </scroll-view>
    <view class="bar">
      <view class="status-line">
        <text class="dot">●</text>
        <text class="status">{{ status }}</text>
        <text class="link" @click="openSettings">设置</text>
      </view>
      <view class="input-row">
        <textarea
          v-model="draft"
          class="input"
          maxlength="1000"
          auto-height
          confirm-type="send"
          placeholder="和索隆说点什么…"
          placeholder-class="placeholder"
          @confirm="send"
        />
        <button class="send" :disabled="busy" @click="send">{{ busy ? '…' : '发送' }}</button>
      </view>
      <view class="tts-row">
        <text class="hint">没声音时打开媒体音量。中文语音包在系统「文字转语音」里下载，设置页有入口。</text>
        <view class="tts">
          <text>语音播报</text>
          <switch :checked="tts" color="#93c27c" @change="onTts" />
        </view>
      </view>
    </view>
  </view>
</template>

<script>
import { loadAiConfig, saveAiConfig } from '../../common/storage.js'
import { offlineReply, requestReply, resolveAi } from '../../common/ai.js'
import { petPlay, petSetTalking } from '../../common/pet.js'
import { speakSpeech, stopSpeech } from '../../common/tts.js'

export default {
  data() {
    return {
      messages: [],
      history: [],
      draft: '',
      busy: false,
      tts: true,
      settings: resolveAi(loadAiConfig()),
      status: '离线闲聊',
      anchor: '',
      seq: 0,
      fromPet: false
    }
  },
  onLoad(query) {
    this.fromPet = !!(query && query.from === 'pet')
    this.settings = resolveAi(loadAiConfig())
    this.tts = this.settings.tts !== false
    this.updateStatus()
    this.push('assistant', '哟，找我什么事？')
    this.history.push({ role: 'assistant', content: '哟，找我什么事？' })
    if (!this.settings.configured) {
      this.push('system', '未配置 AI Key，当前是离线闲聊。点「设置」接入 DeepSeek / OpenAI，或填电脑上 Ollama 的局域网地址。')
    }
    if (!this.fromPet) petPlay('wave')
  },
  onShow() {
    this.settings = resolveAi(loadAiConfig())
    this.tts = this.settings.tts !== false
    if (!this.busy) this.updateStatus()
  },
  onUnload() {
    petSetTalking(false)
    stopSpeech()
  },
  methods: {
    push(role, text) {
      this.seq += 1
      const id = this.seq
      this.messages.push({ id, role, text })
      this.$nextTick(() => { this.anchor = 'm' + id })
    },
    updateStatus() {
      if (this.settings.configured && this.settings.provider !== 'ollama') {
        this.status = '已接入 ' + this.settings.provider
      } else if (this.settings.provider === 'ollama' && this.settings.configured) {
        this.status = 'Ollama'
      } else {
        this.status = '离线闲聊'
      }
    },
    openSettings() {
      uni.navigateTo({ url: '/pages/settings/settings' })
    },
    onTts(event) {
      this.tts = !!(event.detail && event.detail.value)
      const config = loadAiConfig()
      config.tts = this.tts
      saveAiConfig(config)
      this.settings.tts = this.tts
      if (!this.tts) {
        petSetTalking(false)
        stopSpeech()
      }
    },
    send() {
      if (this.busy) return
      const text = (this.draft || '').trim().slice(0, 1000)
      if (!text) return
      this.draft = ''
      this.push('user', text)
      this.history.push({ role: 'user', content: text })
      this.busy = true
      this.status = '索隆思考中…'
      petSetTalking(true)
      const settings = this.settings
      const history = this.history.slice()
      const finish = (reply) => {
        this.history.push({ role: 'assistant', content: reply })
        this.push('assistant', reply)
        this.busy = false
        this.updateStatus()
        if (this.tts) this.speak(reply)
        else petSetTalking(false)
      }
      const fail = (error) => {
        this.push('system', '连接失败：' + (error && error.message ? error.message : error) + '\n可以点「设置」检查 Key、网络或 base_url。')
        this.busy = false
        this.updateStatus()
        petSetTalking(false)
      }
      if (!settings.configured) {
        setTimeout(() => finish(offlineReply(text)), 350)
        return
      }
      requestReply(settings, history).then(finish).catch(fail)
    },
    speak(text) {
      // #ifdef APP-PLUS
      speakSpeech(text, () => petSetTalking(false), (message) => {
        petSetTalking(false)
        this.push('system', message)
      })
      return
      // #endif
      petSetTalking(false)
    }
  }
}
</script>

<style>
.page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #121618;
}
.list {
  flex: 1;
  height: 0;
  padding: 24rpx 24rpx 8rpx;
  box-sizing: border-box;
}
.bubble {
  max-width: 86%;
  margin-bottom: 18rpx;
  padding: 18rpx 22rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
  line-height: 1.55;
}
.bubble text {
  color: #ece7d9;
}
.assistant {
  background: #232c2f;
  margin-right: auto;
}
.user {
  background: #2f4b3e;
  margin-left: auto;
}
.system {
  background: transparent;
  max-width: 100%;
  padding: 4rpx 8rpx;
}
.system text {
  color: #d7a45f;
  font-size: 24rpx;
}
.bar {
  background: #1b2226;
  padding: 12rpx 20rpx 24rpx;
}
.status-line,
.tts-row,
.input-row {
  display: flex;
  flex-direction: row;
  align-items: center;
}
.status-line {
  margin-bottom: 10rpx;
}
.dot {
  color: #d7a45f;
  font-size: 22rpx;
  margin-right: 8rpx;
}
.status,
.hint {
  color: #8b9a95;
  font-size: 22rpx;
  flex: 1;
}
.link {
  color: #93c27c;
  font-size: 26rpx;
}
.input {
  flex: 1;
  min-height: 72rpx;
  max-height: 180rpx;
  background: #0d1112;
  color: #ece7d9;
  border-radius: 14rpx;
  padding: 16rpx 18rpx;
  font-size: 28rpx;
}
.placeholder {
  color: #8b9a95;
}
.send {
  margin-left: 12rpx;
  background: #93c27c;
  color: #10170f;
  font-size: 28rpx;
  border-radius: 14rpx;
  padding: 0 28rpx;
  height: 72rpx;
  line-height: 72rpx;
}
.send[disabled] {
  background: #39443f;
  color: #8b9a95;
}
.tts-row {
  margin-top: 10rpx;
  justify-content: space-between;
}
.tts {
  display: flex;
  flex-direction: row;
  align-items: center;
  color: #8b9a95;
  font-size: 22rpx;
}
.tts text {
  margin-right: 8rpx;
}
</style>
