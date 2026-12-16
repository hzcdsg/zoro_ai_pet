// #ifdef APP-PLUS
import {
  showPet,
  hidePet,
  playAction,
  setTalking,
  setRandomEnabled,
  getRandomEnabled,
  canOverlay,
  openOverlaySettings,
  isPetShowing,
  getLastError
} from '@/uni_modules/zoro-float'

export function petShow() {
  try {
    showPet()
    return ''
  } catch (e) {
    return String((e && (e.message || e)) || 'show failed')
  }
}
export function petHide() {
  hidePet()
}
export function petPlay(name) {
  playAction(name)
}
export function petSetTalking(on) {
  setTalking(!!on)
}
export function petSetRandom(on) {
  setRandomEnabled(!!on)
}
export function petGetRandom() {
  return !!getRandomEnabled()
}
export function petCanOverlay() {
  return !!canOverlay()
}
export function petOpenOverlaySettings() {
  openOverlaySettings()
}
export function petIsShowing() {
  return !!isPetShowing()
}
export function petLastError() {
  return getLastError() || ''
}
// #endif

// #ifndef APP-PLUS
export function petShow() {}
export function petHide() {}
export function petPlay() {}
export function petSetTalking() {}
export function petSetRandom() {}
export function petGetRandom() { return true }
export function petCanOverlay() { return false }
export function petOpenOverlaySettings() {}
export function petIsShowing() { return false }
export function petLastError() { return '' }
// #endif
