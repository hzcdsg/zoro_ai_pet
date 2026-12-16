// 系统文字转语音。不选语音包时沿用手机当前的默认引擎和中文语音。

import { loadAiConfig } from './storage.js'

let engine = null
let initListener = null
let ready = false
let booting = false
let waiters = []
let poll = null
let boundEngine = ''
let boundVoice = ''
const pins = []

function asInt(value, fallback) {
  if (typeof value === 'number' && !isNaN(value)) return value
  try {
    const boxed = plus.android.invoke(value, 'intValue')
    if (typeof boxed === 'number' && !isNaN(boxed)) return boxed
  } catch (e) {}
  const parsed = parseInt(String(value == null ? '' : value), 10)
  return isNaN(parsed) ? fallback : parsed
}
function voiceChoice() {
  const config = loadAiConfig()
  return {
    engine: config.ttsEngine || '',
    voice: config.ttsVoice || ''
  }
}

function failWaiters(message) {
  const pending = waiters.splice(0)
  booting = false
  ready = false
  pending.forEach((callback) => callback(false, message))
}

function shutdownEngine() {
  if (poll) {
    clearInterval(poll)
    poll = null
  }
  if (engine) {
    try { plus.android.invoke(engine, 'stop') } catch (e) {}
    try { plus.android.invoke(engine, 'shutdown') } catch (e) {}
  }
  engine = null
  initListener = null
  ready = false
  booting = false
}

function mediaMuted() {
  try {
    const main = plus.android.runtimeMainActivity()
    const audio = plus.android.invoke(main, 'getSystemService', 'audio')
    return plus.android.invoke(audio, 'getStreamVolume', 3) === 0
  } catch (e) {
    return false
  }
}

function eachJava(collection, visit) {
  if (!collection) return
  const iterator = plus.android.invoke(collection, 'iterator')
  if (!iterator) return
  while (plus.android.invoke(iterator, 'hasNext')) visit(plus.android.invoke(iterator, 'next'))
}

function applyLanguage(target) {
  const Locale = plus.android.importClass('java.util.Locale')
  const locales = [new Locale('zh', 'CN'), Locale.CHINESE]
  let lang = -2
  for (let i = 0; i < locales.length; i++) {
    try {
      lang = plus.android.invoke(target, 'setLanguage', locales[i])
    } catch (e) {
      lang = -2
    }
    if (asInt(lang, -2) >= 0) return lang
  }
  return lang
}

function findVoice(target, voiceName) {
  if (!voiceName) return null
  try {
    const voices = plus.android.invoke(target, 'getVoices')
    let found = null
    eachJava(voices, (voice) => {
      try { plus.android.importClass(voice) } catch (e) {}
      const name = String(plus.android.invoke(voice, 'getName') || '')
      if (!found && name === voiceName) found = voice
    })
    return found
  } catch (e) {
    return null
  }
}

function releaseEngine() {
  if (engine) {
    try { plus.android.invoke(engine, 'stop') } catch (e) {}
    try { plus.android.invoke(engine, 'shutdown') } catch (e) {}
  }
  engine = null
  initListener = null
  ready = false
}

function askAppList(done) {
  let finished = false
  const finish = () => {
    if (finished) return
    finished = true
    done()
  }
  if (typeof plus === 'undefined' || !plus.android || typeof plus.android.requestPermissions !== 'function') {
    finish()
    return
  }
  setTimeout(finish, 15000)
  try {
    plus.android.requestPermissions(
      ['com.android.permission.GET_INSTALLED_APPS', 'android.permission.GET_INSTALLED_APPS'],
      finish,
      finish
    )
  } catch (e) {
    finish()
  }
}

function openAppPermission() {
  try {
    const main = plus.android.runtimeMainActivity()
    const Intent = plus.android.importClass('android.content.Intent')
    const pkg = String(plus.android.invoke(main, 'getPackageName') || '')
    try {
      const intent = new Intent('miui.intent.action.APP_PERM_EDITOR')
      intent.setClassName('com.miui.securitycenter', 'com.miui.permcenter.permissions.PermissionsEditorActivity')
      intent.putExtra('extra_pkgname', pkg)
      main.startActivity(intent)
      return
    } catch (e) {}
    const Uri = plus.android.importClass('android.net.Uri')
    const intent = new Intent('android.settings.APPLICATION_DETAILS_SETTINGS')
    intent.setData(Uri.parse('package:' + pkg))
    intent.addFlags(0x10000000)
    main.startActivity(intent)
  } catch (e) {}
}

function defaultSynth() {
  try {
    const main = plus.android.runtimeMainActivity()
    const resolver = plus.android.invoke(main, 'getContentResolver')
    const Secure = plus.android.importClass('android.provider.Settings$Secure')
    return String(Secure.getString(resolver, 'tts_default_synth') || '')
  } catch (e) {
    return ''
  }
}

function startEngine(callback, choice) {
  const picked = choice || voiceChoice()
  const engineName = picked.engine || ''
  const voiceName = picked.voice || ''
  if (ready && engine && engineName === boundEngine && voiceName === boundVoice) {
    callback(true, '')
    return
  }
  if (booting && engineName === boundEngine && voiceName === boundVoice) {
    waiters.push(callback)
    return
  }
  shutdownEngine()
  boundEngine = engineName
  boundVoice = voiceName
  waiters.push(callback)
  booting = true

  const main = plus.android.runtimeMainActivity()
  let app = main
  try {
    const next = plus.android.invoke(main, 'getApplicationContext')
    if (next) app = next
  } catch (e) {}
  const seen = {}
  const attempts = []
  const push = (context, name) => {
    const engineId = name || ''
    if (/qqlive|tencent\.video/i.test(engineId)) return
    const key = (context === app ? 'a' : 'm') + '|' + engineId
    if (seen[key]) return
    seen[key] = true
    attempts.push({ context: context, engine: engineId })
  }
  push(main, engineName)
  push(main, '')
  push(main, defaultSynth())
  queryTtsEngines().slice(0, 4).forEach((item) => push(main, item.name))
  push(app, '')

  const TextToSpeech = plus.android.importClass('android.speech.tts.TextToSpeech')
  let bootGen = 0
  const beginAttempt = (index) => {
    if (!waiters.length) return
    if (index >= attempts.length) {
      const synth = defaultSynth()
      failWaiters('手机还没允许这个安装包查看语音引擎' + (synth ? '（' + synth + '）' : '') + '。请打开「读取应用列表」，允许后再试听。')
      return
    }
    const attempt = attempts[index]
    const gen = ++bootGen
    releaseEngine()
    const finish = (status) => {
      if (gen !== bootGen) return
      const target = engine
      if (!target) {
        setTimeout(() => finish(status), 40)
        return
      }
      const lang = asInt(applyLanguage(target), -2)
      if (lang < 0) {
        beginAttempt(index + 1)
        return
      }
      if (voiceName) {
        const voice = findVoice(target, voiceName)
        if (voice) {
          try { plus.android.invoke(target, 'setVoice', voice) } catch (e) {}
        }
      }
      try { plus.android.invoke(target, 'setSpeechRate', 1.0) } catch (e) {}
      ready = true
      booting = false
      const pending = waiters.splice(0)
      pending.forEach((fn) => fn(true, ''))
    }
    try {
      initListener = plus.android.implements('android.speech.tts.TextToSpeech$OnInitListener', {
        onInit: function (status) { finish(status) }
      })
      pins.push(initListener)
      engine = attempt.engine
        ? new TextToSpeech(attempt.context, initListener, attempt.engine)
        : new TextToSpeech(attempt.context, initListener)
      pins.push(engine)
    } catch (e) {
      beginAttempt(index + 1)
    }
  }
  beginAttempt(0)
}

function watchUntilQuiet(onDone) {
  if (poll) clearInterval(poll)
  let heard = false
  let ticks = 0
  poll = setInterval(() => {
    ticks += 1
    let speaking = false
    try { speaking = !!plus.android.invoke(engine, 'isSpeaking') } catch (e) {}
    if (speaking) heard = true
    if ((heard && !speaking) || ticks > 150) {
      clearInterval(poll)
      poll = null
      onDone()
    }
  }, 300)
}

export function stopSpeech() {
  if (poll) {
    clearInterval(poll)
    poll = null
  }
  if (engine) {
    try { plus.android.invoke(engine, 'stop') } catch (e) {}
  }
}

export function speakSpeech(text, onDone, onFail, choice) {
  const cleaned = String(text || '').replace(/\s+/g, ' ').trim().slice(0, 400)
  if (!cleaned) {
    if (onDone) onDone()
    return
  }
  if (mediaMuted()) {
    if (onFail) onFail('媒体音量是 0。按音量加键把媒体音量打开后再听。')
    return
  }
  askAppList(() => {
  startEngine((ok, message) => {
    if (!ok) {
      openAppPermission()
      speakBySystem(cleaned, onDone, () => {
        if (onFail) onFail(message)
      })
      return
    }
    try { plus.android.invoke(engine, 'stop') } catch (e) {}
    const Bundle = plus.android.importClass('android.os.Bundle')
    const bundle = new Bundle()
    let code = -1
    try {
      code = plus.android.invoke(engine, 'speak', cleaned, 0, bundle, 'zoro' + Date.now())
    } catch (e) {
      if (onFail) onFail('朗读失败：' + ((e && e.message) || e))
      return
    }
    if (asInt(code, -1) !== 0) {
      if (onFail) onFail('系统拒绝朗读。请换一个语音包，或到系统设置里下载中文语音数据。')
      return
    }
    watchUntilQuiet(() => { if (onDone) onDone() })
  }, choice)
  })
}

function voiceLabel(engineLabel, voice) {
  let locale = ''
  let name = ''
  let network = false
  let missing = false
  try { name = plus.android.invoke(voice, 'getName') || '' } catch (e) {}
  try {
    const loc = plus.android.invoke(voice, 'getLocale')
    locale = plus.android.invoke(loc, 'toString') || ''
  } catch (e) {}
  try { network = !!plus.android.invoke(voice, 'isNetworkConnectionRequired') } catch (e) {}
  try {
    const features = plus.android.invoke(voice, 'getFeatures')
    missing = !!(features && plus.android.invoke(features, 'contains', 'notInstalled'))
  } catch (e) {}
  const title = locale || name || '语音'
  const extra = missing ? '（未下载）' : (network ? '（联网）' : '')
  return {
    name,
    locale,
    label: (engineLabel || '语音') + ' · ' + title + extra,
    zh: locale.toLowerCase().indexOf('zh') === 0
  }
}

function queryTtsEngines() {
  const found = []
  try {
    const main = plus.android.runtimeMainActivity()
    const pm = plus.android.invoke(main, 'getPackageManager')
    const Intent = plus.android.importClass('android.content.Intent')
    const intent = new Intent('android.intent.action.TTS_SERVICE')
    const list = plus.android.invoke(pm, 'queryIntentServices', intent, 0)
    const size = list ? (plus.android.invoke(list, 'size') || 0) : 0
    for (let i = 0; i < size; i++) {
      const info = plus.android.invoke(list, 'get', i)
      const service = plus.android.getAttribute(info, 'serviceInfo')
      if (!service) continue
      const pkg = String(plus.android.getAttribute(service, 'packageName') || '')
      if (!pkg) continue
      let label = pkg
      try {
        label = String(plus.android.invoke(service, 'loadLabel', pm) || pkg)
      } catch (e) {}
      found.push({ name: pkg, label: label })
    }
  } catch (e) {}
  return found
}

function speakBySystem(text, onDone, onFail) {
  if (typeof plus === 'undefined' || !plus.speech || typeof plus.speech.speak !== 'function') {
    if (onFail) onFail('这个安装包还看不见系统语音引擎。请重新云打包安装最新的 APK。')
    return
  }
  try {
    plus.speech.speak(text, {
      engine: 'system',
      lang: 'zh-cn',
      volume: 1,
      rate: 1
    }, () => {
      if (onDone) onDone()
    }, (err) => {
      if (onFail) onFail('系统朗读失败：' + ((err && err.message) || '请到系统「文字转语音」里安装中文语音'))
    })
  } catch (e) {
    if (onFail) onFail('系统朗读失败：' + ((e && e.message) || e))
  }
}

function readEngines(target) {
  const found = []
  try {
    const list = plus.android.invoke(target, 'getEngines')
    const size = plus.android.invoke(list, 'size') || 0
    for (let i = 0; i < size; i++) {
      const info = plus.android.invoke(list, 'get', i)
      plus.android.importClass(info)
      found.push({
        name: info.name || plus.android.getAttribute(info, 'name') || '',
        label: info.label || plus.android.getAttribute(info, 'label') || ''
      })
    }
  } catch (e) {}
  return found
}

function readVoices(target, engineInfo) {
  const rows = [{
    id: (engineInfo.name || 'engine') + '::',
    engine: engineInfo.name || '',
    voice: '',
    label: (engineInfo.label || engineInfo.name || '语音引擎') + ' · 默认中文',
    zh: true
  }]
  try {
    const voices = plus.android.invoke(target, 'getVoices')
    eachJava(voices, (voice) => {
      const item = voiceLabel(engineInfo.label || engineInfo.name, voice)
      if (!item.name) return
      rows.push({
        id: (engineInfo.name || '') + '::' + item.name,
        engine: engineInfo.name || '',
        voice: item.name,
        label: item.label,
        zh: item.zh
      })
    })
  } catch (e) {}
  return rows
}

function openEngine(packageName, label, done) {
  const main = plus.android.runtimeMainActivity()
  const TextToSpeech = plus.android.importClass('android.speech.tts.TextToSpeech')
  let local = null
  let settled = false
  const finish = (rows) => {
    if (settled) return
    settled = true
    try { if (local) plus.android.invoke(local, 'shutdown') } catch (e) {}
    done(rows || [])
  }
  const timer = setTimeout(() => finish([]), 6000)
  const listener = plus.android.implements('android.speech.tts.TextToSpeech$OnInitListener', {
    onInit: function (status) {
      clearTimeout(timer)
      if (asInt(status, -1) !== 0) {
        finish([])
        return
      }
      finish(readVoices(local, { name: packageName, label: label || packageName }))
    }
  })
  pins.push(listener)
  try {
    local = packageName
      ? new TextToSpeech(main, listener, packageName)
      : new TextToSpeech(main, listener)
    pins.push(local)
  } catch (e) {
    clearTimeout(timer)
    finish([])
  }
}

export function loadVoicePacks(callback) {
  askAppList(() => loadVoicePacksNow(callback))
}

function loadVoicePacksNow(callback) {
  const rows = [{ id: 'default', engine: '', voice: '', label: '系统默认（当前）', zh: true }]
  const main = plus.android.runtimeMainActivity()
  const TextToSpeech = plus.android.importClass('android.speech.tts.TextToSpeech')
  let probe = null
  let settled = false
  const walk = (engines) => {
    if (settled) return
    settled = true
    try { if (probe) plus.android.invoke(probe, 'shutdown') } catch (e) {}
    let index = 0
    const next = () => {
      if (index >= engines.length) {
        rows.sort((a, b) => {
          if (a.id === 'default') return -1
          if (b.id === 'default') return 1
          if (a.zh !== b.zh) return a.zh ? -1 : 1
          return a.label < b.label ? -1 : 1
        })
        callback(rows.slice(0, 40))
        return
      }
      const info = engines[index]
      index += 1
      if (!info.name) {
        next()
        return
      }
      openEngine(info.name, info.label, (packRows) => {
        packRows.forEach((row) => rows.push(row))
        next()
      })
    }
    next()
  }
  const timer = setTimeout(() => walk([]), 5000)
  const listener = plus.android.implements('android.speech.tts.TextToSpeech$OnInitListener', {
    onInit: function (status) {
      clearTimeout(timer)
      const fromEngine = asInt(status, -1) === 0 ? readEngines(probe) : []
      const merged = []
      const seen = {}
      fromEngine.concat(queryTtsEngines()).forEach((item) => {
        if (!item || !item.name || seen[item.name]) return
        seen[item.name] = true
        merged.push(item)
      })
      walk(merged)
    }
  })
  pins.push(listener)
  try {
    probe = new TextToSpeech(main, listener)
    pins.push(probe)
  } catch (e) {
    clearTimeout(timer)
    walk([])
  }
}

export function openVoiceSettings() {
  const Intent = plus.android.importClass('android.content.Intent')
  const main = plus.android.runtimeMainActivity()
  const actions = [
    'com.android.settings.TTS_SETTINGS',
    'android.settings.TTS_SETTINGS',
    'android.speech.tts.engine.INSTALL_TTS_DATA'
  ]
  for (let i = 0; i < actions.length; i++) {
    try {
      const intent = new Intent(actions[i])
      intent.addFlags(0x10000000)
      main.startActivity(intent)
      return true
    } catch (e) {}
  }
  return false
}
