/**
 * 前后端展示契约：与 api/domain.py 中的同名常量逐字对应。
 * scripts/verify-contract.mjs 会在构建前Assertion两边一致，防止单侧改动导致文案漂移。
 */
export const CLASS_LABELS = Object.freeze({
  helmet: '佩戴头盔',
  no_helmet: '未佩戴头盔',
  two_wheeler: '非机动车'
})

export const CLASS_TONES = Object.freeze({
  helmet: 'success',
  no_helmet: 'danger',
  two_wheeler: 'neutral'
})

export const EMPTY_TEXT = '--'
export const NO_DETECTION_TEXT = '未检测到目标'

export const STATE_LABELS = Object.freeze({
  idle: '等待上传',
  safe: '全部佩戴',
  alert: '发现未佩戴',
  empty: '未检测到目标',
  error: '检测失败'
})

export const DEFAULT_CONF = 0.25
export const DEFAULT_IMGSZ = 640
export const MAX_UPLOAD_BYTES = 10485760
export const CONF_MIN = 0.05
export const CONF_MAX = 0.95
export const IMGSZ_MIN = 320
export const IMGSZ_MAX = 1280
