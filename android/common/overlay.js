// 原生悬浮窗服务没起来时，用 5+ 直接加一个系统悬浮窗。
// 动画帧放在 static/pet，云打包和标准基座里都有。

import { petHide, petIsShowing, petLastError, petShow } from './pet.js'

const state = {
  added: false,
  wm: null,
  params: null,
  image: null,
  listener: null,
  frames: [],
  index: 0,
  timer: null,
  downX: 0,
  downY: 0,
  startX: 0,
  startY: 0,
  moved: false,
  lastTap: 0
}

function runningInStandardBase() {
  try {
    const main = plus.android.runtimeMainActivity()
    return plus.android.invoke(main, 'getPackageName') === 'io.dcloud.HBuilder'
  } catch (e) {
    return false
  }
}

function appContext() {
  const main = plus.android.runtimeMainActivity()
  return plus.android.invoke(main, 'getApplication')
}

function publishFramesRoot(done) {
  let stored = ''
  try {
    const local = plus.io.convertLocalFileSystemURL('_www/static/pet') || ''
    if (local.indexOf('android_asset') >= 0) {
      stored = 'asset:' + local.split('android_asset/')[1]
    } else {
      stored = local.replace(/^file:\/\//, '')
    }
    const main = plus.android.runtimeMainActivity()
    const sp = plus.android.invoke(main, 'getSharedPreferences', 'zoro_pet', 0)
    const editor = plus.android.invoke(sp, 'edit')
    plus.android.invoke(editor, 'putString', 'frames_root', stored)
    plus.android.invoke(editor, 'commit')
  } catch (e) {}
  done(stored)
}

function screenSize(app) {
  const metrics = plus.android.invoke(plus.android.invoke(app, 'getResources'), 'getDisplayMetrics')
  return {
    w: plus.android.getAttribute(metrics, 'widthPixels') || 1080,
    h: plus.android.getAttribute(metrics, 'heightPixels') || 1920
  }
}

function decodeUrl(local) {
  const BitmapFactory = plus.android.importClass('android.graphics.BitmapFactory')
  if (!local) return null
  if (local.indexOf('android_asset') >= 0) {
    const assetPath = local.split('android_asset/')[1]
    const assets = plus.android.invoke(appContext(), 'getAssets')
    const input = plus.android.invoke(assets, 'open', assetPath)
    const BufferedInputStream = plus.android.importClass('java.io.BufferedInputStream')
    const buffered = new BufferedInputStream(input)
    const bmp = BitmapFactory.decodeStream(buffered)
    try { plus.android.invoke(buffered, 'close') } catch (e) {}
    return bmp
  }
  const path = local.replace(/^file:\/\//, '')
  return BitmapFactory.decodeFile(path)
}

function listClip(name, cb) {
  plus.io.resolveLocalFileSystemURL('_www/static/pet/' + name + '/', (dir) => {
    dir.createReader().readEntries((entries) => {
      const files = []
      for (let i = 0; i < entries.length; i++) {
        const entry = entries[i]
        if (/\.(webp|png)$/i.test(entry.name || '')) files.push(entry)
      }
      files.sort((a, b) => (a.name < b.name ? -1 : 1))
      cb(files)
    }, () => cb([]))
  }, () => cb([]))
}

function recycleFrames() {
  for (let i = 0; i < state.frames.length; i++) {
    try { plus.android.invoke(state.frames[i], 'recycle') } catch (e) {}
  }
  state.frames = []
  state.index = 0
}

function stopTimer() {
  if (state.timer) {
    clearInterval(state.timer)
    state.timer = null
  }
}

function openChat() {
  try {
    const app = appContext()
    const sp = plus.android.invoke(app, 'getSharedPreferences', 'zoro_pet', 0)
    const editor = plus.android.invoke(sp, 'edit')
    plus.android.invoke(editor, 'putString', 'pending_page', 'chat')
    plus.android.invoke(editor, 'commit')
    const pm = plus.android.invoke(app, 'getPackageManager')
    const intent = plus.android.invoke(pm, 'getLaunchIntentForPackage', plus.android.invoke(app, 'getPackageName'))
    plus.android.invoke(intent, 'addFlags', 0x10000000)
    plus.android.invoke(app, 'startActivity', intent)
  } catch (e) {
    uni.navigateTo({ url: '/pages/chat/chat?from=pet' })
  }
}

function bindTouch(image) {
  state.listener = plus.android.implements('android.view.View$OnTouchListener', {
    onTouch: function (view, event) {
      try {
        const action = plus.android.invoke(event, 'getActionMasked')
        const x = plus.android.invoke(event, 'getRawX')
        const y = plus.android.invoke(event, 'getRawY')
        if (action === 0) {
          state.downX = x
          state.downY = y
          state.startX = plus.android.getAttribute(state.params, 'x') || 0
          state.startY = plus.android.getAttribute(state.params, 'y') || 0
          state.moved = false
        } else if (action === 2) {
          const dx = x - state.downX
          const dy = y - state.downY
          if (Math.abs(dx) + Math.abs(dy) > 12) {
            state.moved = true
            plus.android.setAttribute(state.params, 'x', state.startX + dx)
            plus.android.setAttribute(state.params, 'y', state.startY + dy)
            try { plus.android.invoke(state.wm, 'updateViewLayout', state.image, state.params) } catch (e) {}
          }
        } else if (action === 1 || action === 3) {
          if (!state.moved) {
            const now = Date.now()
            if (now - state.lastTap < 280) {
              state.lastTap = 0
              openChat()
            } else {
              state.lastTap = now
            }
          }
        }
      } catch (e) {}
      return true
    }
  })
  plus.android.invoke(image, 'setOnTouchListener', state.listener)
}

function addWindow(bmp, cb) {
  try {
    const app = appContext()
    const width = plus.android.invoke(bmp, 'getWidth')
    const height = plus.android.invoke(bmp, 'getHeight')
    if (!width || !height) {
      cb('第一帧图片是空的')
      return
    }
    const screen = screenSize(app)
    const ImageView = plus.android.importClass('android.widget.ImageView')
    const image = new ImageView(app)
    plus.android.invoke(image, 'setImageBitmap', bmp)
    let type = 2038
    try {
      const Build = plus.android.importClass('android.os.Build')
      if (Build.VERSION.SDK_INT < 26) type = 2002
    } catch (e) {}
    const params = plus.android.newObject(
      'android.view.WindowManager$LayoutParams',
      width,
      height,
      type,
      8 | 32 | 256 | 512,
      -3
    )
    plus.android.setAttribute(params, 'gravity', 8388659)
    plus.android.setAttribute(params, 'x', Math.max(0, screen.w - width - 24))
    plus.android.setAttribute(params, 'y', Math.max(0, screen.h - height - 120))
    const wm = plus.android.invoke(app, 'getSystemService', 'window')
    plus.android.importClass(wm)
    plus.android.invoke(wm, 'addView', image, params)
    state.wm = wm
    state.params = params
    state.image = image
    state.added = true
    bindTouch(image)
    cb('')
  } catch (e) {
    cb('悬浮窗创建失败：' + ((e && e.message) || e))
  }
}

function playIdle(files) {
  const first = decodeUrl(files[0].toLocalURL())
  if (!first) {
    return '读不到待机动画。请重新云打包，确认 static/pet 在安装包里。'
  }
  let error = ''
  addWindow(first, (err) => { error = err })
  if (error) return error
  state.frames = [first]
  let cursor = 1
  const pump = () => {
    if (!state.added) return
    const batch = 3
    for (let n = 0; n < batch && cursor < files.length; n++, cursor++) {
      const bmp = decodeUrl(files[cursor].toLocalURL())
      if (bmp) state.frames.push(bmp)
    }
    if (cursor < files.length) setTimeout(pump, 16)
  }
  pump()
  stopTimer()
  state.timer = setInterval(() => {
    if (!state.added || state.frames.length < 2) return
    state.index = (state.index + 1) % state.frames.length
    try {
      plus.android.invoke(state.image, 'setImageBitmap', state.frames[state.index])
    } catch (e) {}
  }, 83)
  return ''
}

function startJsPet(cb) {
  if (state.added) {
    cb('')
    return
  }
  listClip('idle', (files) => {
    if (!files.length) {
      cb('安装包里没有 static/pet/idle 动画帧')
      return
    }
    cb(playIdle(files))
  })
}

export function desktopPetVisible() {
  if (state.added) return true
  try { return !!petIsShowing() } catch (e) { return false }
}

export function hideDesktopPet() {
  stopTimer()
  if (state.added && state.wm && state.image) {
    try { plus.android.invoke(state.wm, 'removeView', state.image) } catch (e) {}
  }
  state.added = false
  state.image = null
  state.params = null
  state.wm = null
  recycleFrames()
  try { petHide() } catch (e) {}
}

export function showDesktopPet() {
  return new Promise((resolve) => {
    if (runningInStandardBase()) {
      startJsPet((jsError) => {
        resolve({
          ok: !jsError,
          error: jsError || '现在用的是 HBuilder 标准调试基座，里面没有悬浮窗原生插件，一点就会闪退。请先做自定义调试基座再运行，或者直接云打包安装。'
        })
      })
      return
    }
    publishFramesRoot(() => {
      let thrown = ''
      try { thrown = petShow() || '' } catch (e) { thrown = String((e && e.message) || e) }
      setTimeout(() => {
        let showing = false
        let nativeError = ''
        try {
          showing = !!petIsShowing()
          nativeError = petLastError() || ''
        } catch (e) {
          nativeError = String((e && e.message) || e)
        }
        if (showing) {
          resolve({ ok: !nativeError, error: nativeError })
          return
        }
        startJsPet((jsError) => {
          resolve({
            ok: !jsError,
            error: jsError || nativeError || thrown || '桌宠没有显示出来'
          })
        })
      }, 1200)
    })
  })
}
