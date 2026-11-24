/**
 * 判定与格式化纯函数：不碰网络、不碰 DOM，视图只负责渲染结果。
 * 口径与 api/domain.py 保持一致，单测可直接 import 本文件断言。
 */
import {
  CLASS_LABELS,
  CLASS_TONES,
  EMPTY_TEXT,
  NO_DETECTION_TEXT,
  STATE_LABELS
} from './contract.js'

/** 按类别计数，保持首次出现顺序（图表顺序不随数据源漂移）。 */
export function countClasses(detections = []) {
  const count = {}
  for (const item of detections) {
    const name = String(item.class_name ?? item.class ?? 'unknown')
    count[name] = (count[name] ?? 0) + 1
  }
  return count
}

/** 计数装配成展示行；未命中的已知类别保留 0，便于对比。 */
export function classStats(count = {}, names = []) {
  const rows = names.map((name) => ({
    class_name: name,
    label: CLASS_LABELS[name] ?? name,
    tone: CLASS_TONES[name] ?? 'neutral',
    count: count[name] ?? 0
  }))
  for (const [name, value] of Object.entries(count)) {
    if (!rows.some((row) => row.class_name === name)) {
      rows.push({
        class_name: name,
        label: CLASS_LABELS[name] ?? name,
        tone: CLASS_TONES[name] ?? 'neutral',
        count: value
      })
    }
  }
  return rows
}

/** 展示状态判定：有未佩戴 → alert；只有佩戴 → safe；都没有 → empty。 */
export function evaluateState(count = {}) {
  if (!Object.keys(count).length) return 'empty'
  if ((count.no_helmet ?? 0) > 0) return 'alert'
  return 'safe'
}

export function stateLabel(state) {
  return STATE_LABELS[state] ?? EMPTY_TEXT
}

export function formatConfidence(value) {
  return value == null ? EMPTY_TEXT : `${Math.round(Number(value) * 100)}%`
}

export function formatLatency(ms) {
  return ms == null ? EMPTY_TEXT : `${Math.round(Number(ms))} ms`
}

export function formatParams(value) {
  if (value == null) return EMPTY_TEXT
  if (Number(value) >= 1e6) return `${(Number(value) / 1e6).toFixed(2)} M`
  return String(value)
}

export function totalCount(count = {}) {
  return Object.values(count).reduce((sum, n) => sum + Number(n), 0)
}

export function summaryText(count = {}) {
  const total = totalCount(count)
  return total ? `${total} 个目标` : NO_DETECTION_TEXT
}

export function clampNumber(value, min, max, fallback) {
  const n = Number(value)
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback
}
