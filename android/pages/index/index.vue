<template>
  <view class="page">
    <image class="hero" src="/static/preview.png" mode="widthFix" />
    <text class="name">罗罗诺亚 · 索隆</text>
    <text class="status">{{ statusText }}</text>
    <text v-if="error" class="error">{{ error }}</text>

    <button class="primary" :disabled="putting" @click="putPet">{{ primaryLabel }}</button>
    <button class="ghost" @click="openChat">和索隆聊天</button>
    <button class="ghost" @click="openSettings">AI 设置</button>

    <view class="row">
      <text class="row-label">空闲时每 10 秒随机动作</text>
      <switch :checked="randomOn" color="#93c27c" @change="onRandom" />
    </view>

    <view class="tips">
      <text class="tip">拖动可以搬家。点一下会跳，点两下打开聊天。按住弹出动作菜单。两指左右拖可以转身，松开回到正面。</text>
      <text class="tip">小米、华为、OPPO、vivo 还要在系统里把电池设成无限制，否则回到桌面后桌宠会被关掉。</text>
    </view>

    <view class="links">
      <text class="link" @click="openBattery">允许后台运行</text>
      <text class="link" @click="openDetails">应用详情</text>
    </view>
    <text class="foot">角色模型仅供个人学习，不要商用或公开再分发。</text>
  </view>
</template>

<script>
import { petCanOverlay, petGetRandom, petLastError, petOpenOverlaySettings, petSetRandom } from '../../common/pet.js'
import { desktopPetVisible, hideDesktopPet, showDesktopPet } from '../../common/overlay.js'

export default {
  data() {
    return {
      showing: false,
      allowed: false,
      randomOn: true,
      error: '',
      putting: false
    }
  },
  computed: {
    statusText() {
      if (this.showing) return '索隆在桌面上'
      if (!this.allowed) return '还没允许显示在其他应用上层'
      return '点下面把索隆放到桌面'
    },
    primaryLabel() {
      if (this.putting) return '正在放上去…'
      if (this.showing) return '收起桌宠'
      if (!this.allowed) return '允许悬浮窗'
      return '放到桌面'
    }
  },
  onShow() {
    this.refresh()
  },
  methods: {
    refresh() {
      this.allowed = petCanOverlay()
      this.showing = desktopPetVisible()
      this.randomOn = petGetRandom()
      this.error = petLastError()
    },
    requestNotif() {
      // #ifdef APP-PLUS
      try {
        plus.android.requestPermissions(['android.permission.POST_NOTIFICATIONS'], () => {}, () => {})
      } catch (e) {}
      // #endif
    },
    putPet() {
      if (this.showing) {
        hideDesktopPet()
        this.showing = false
        this.error = ''
        setTimeout(() => this.refresh(), 300)
        return
      }
      this.requestNotif()
      this.putting = true
      this.error = ''
      showDesktopPet().then((result) => {
        this.putting = false
        this.refresh()
        if (result && result.ok) {
          this.showing = true
          this.error = ''
          return
        }
        const message = (result && result.error) || '桌宠没有显示出来'
        this.error = message
        uni.showModal({
          title: '桌宠没出现',
          content: message,
          showCancel: false
        })
        if (message.indexOf('权限') >= 0) petOpenOverlaySettings()
      })
    },
    onRandom(event) {
      const on = !!(event.detail && event.detail.value)
      this.randomOn = on
      petSetRandom(on)
    },
    openChat() {
      uni.navigateTo({ url: '/pages/chat/chat' })
    },
    openSettings() {
      uni.navigateTo({ url: '/pages/settings/settings' })
    },
    openBattery() {
      // #ifdef APP-PLUS
      try {
        const main = plus.android.runtimeMainActivity()
        const Intent = plus.android.importClass('android.content.Intent')
        const Settings = plus.android.importClass('android.provider.Settings')
        const Uri = plus.android.importClass('android.net.Uri')
        const intent = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
        intent.setData(Uri.parse('package:' + main.getPackageName()))
        main.startActivity(intent)
      } catch (e) {
        this.openDetails()
      }
      // #endif
    },
    openDetails() {
      // #ifdef APP-PLUS
      try {
        const main = plus.android.runtimeMainActivity()
        const Intent = plus.android.importClass('android.content.Intent')
        const Settings = plus.android.importClass('android.provider.Settings')
        const Uri = plus.android.importClass('android.net.Uri')
        const intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
        intent.setData(Uri.parse('package:' + main.getPackageName()))
        main.startActivity(intent)
      } catch (e) {}
      // #endif
    }
  }
}
</script>

<style>
.page {
  min-height: 100vh;
  padding: 28rpx 40rpx 48rpx;
  box-sizing: border-box;
  background: #121618;
}
.hero {
  width: 420rpx;
  margin: 12rpx auto 0;
  display: block;
}
.name {
  display: block;
  text-align: center;
  color: #ece7d9;
  font-size: 40rpx;
  margin-top: 8rpx;
}
.status {
  display: block;
  text-align: center;
  color: #8b9a95;
  font-size: 26rpx;
  margin: 12rpx 0 28rpx;
}
.error {
  display: block;
  color: #e08d7d;
  font-size: 24rpx;
  line-height: 1.5;
  margin-bottom: 20rpx;
}
.primary,
.ghost {
  margin: 0 0 18rpx;
  border-radius: 16rpx;
  font-size: 30rpx;
}
.primary {
  background: #93c27c;
  color: #10170f;
}
.primary[disabled] {
  background: #39443f;
  color: #8b9a95;
}
.ghost {
  background: #1b2226;
  color: #ece7d9;
}
.row {
  margin-top: 12rpx;
  padding: 22rpx 8rpx;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}
.row-label {
  color: #ece7d9;
  font-size: 28rpx;
}
.tips {
  margin-top: 8rpx;
}
.tip {
  display: block;
  color: #8b9a95;
  font-size: 24rpx;
  line-height: 1.6;
  margin-bottom: 12rpx;
}
.links {
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  margin-top: 8rpx;
}
.link {
  color: #93c27c;
  font-size: 26rpx;
}
.foot {
  display: block;
  margin-top: 36rpx;
  color: #5f6d68;
  font-size: 22rpx;
  line-height: 1.5;
}
</style>
