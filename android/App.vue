<script>
export default {
  onShow() {
    setTimeout(() => this.openPending(), 80)
  },
  methods: {
    openPending() {
      // #ifdef APP-PLUS
      try {
        const main = plus.android.runtimeMainActivity()
        const sp = plus.android.invoke(main, 'getSharedPreferences', 'zoro_pet', 0)
        const page = plus.android.invoke(sp, 'getString', 'pending_page', '')
        if (!page) return
        const editor = plus.android.invoke(sp, 'edit')
        plus.android.invoke(editor, 'remove', 'pending_page')
        plus.android.invoke(editor, 'commit')
        if (page !== 'chat') return
        const pages = getCurrentPages()
        const route = pages.length ? pages[pages.length - 1].route : ''
        if (route === 'pages/chat/chat') return
        uni.navigateTo({ url: '/pages/chat/chat?from=pet' })
      } catch (e) {}
      // #endif
    }
  }
}
</script>

<style>
page {
  background-color: #121618;
  color: #ece7d9;
  font-family: "PingFang SC", "Noto Sans SC", "Microsoft YaHei", sans-serif;
}
button::after {
  border: none;
}
</style>
