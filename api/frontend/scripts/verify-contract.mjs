/**
 * 跨端契约闸门：前端 contract.js 的展示常量必须与后端 api/domain.py 逐字一致。
 * 字段变更必须两处同改——这里在构建前拦住单侧漂移。
 * 退出码 0 = 通过，1 = 违规。
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import * as front from '../src/lib/contract.js'

const scriptDir = path.dirname(fileURLToPath(import.meta.url))
const backendFile = path.resolve(scriptDir, '..', '..', 'domain.py')
const source = fs.readFileSync(backendFile, 'utf8')

function pyDict(name) {
  const match = source.match(new RegExp(`${name}\\s*=\\s*\\{([\\s\\S]*?)\\}`))
  if (!match) throw new Error(`后端缺少常量 ${name}`)
  const result = {}
  const re = /['"]([^'"]+)['"]\s*:\s*['"]([^'"]+)['"]/g
  for (const item of match[1].matchAll(re)) result[item[1]] = item[2]
  return result
}

function pyString(name) {
  const match = source.match(new RegExp(`${name}\\s*=\\s*['"]([^'"]+)['"]`))
  if (!match) throw new Error(`后端缺少常量 ${name}`)
  return match[1]
}

function pyNumber(name) {
  const match = source.match(new RegExp(`${name}\\s*=\\s*([0-9.]+)`))
  if (!match) throw new Error(`后端缺少常量 ${name}`)
  return Number(match[1])
}

const pairs = [
  ['CLASS_LABELS', pyDict('CLASS_LABELS'), front.CLASS_LABELS],
  ['CLASS_TONES', pyDict('CLASS_TONES'), front.CLASS_TONES],
  ['STATE_LABELS', pyDict('STATE_LABELS'), front.STATE_LABELS],
  ['EMPTY_TEXT', pyString('EMPTY_TEXT'), front.EMPTY_TEXT],
  ['NO_DETECTION_TEXT', pyString('NO_DETECTION_TEXT'), front.NO_DETECTION_TEXT],
  ['DEFAULT_CONF', pyNumber('DEFAULT_CONF'), front.DEFAULT_CONF],
  ['DEFAULT_IMGSZ', pyNumber('DEFAULT_IMGSZ'), front.DEFAULT_IMGSZ],
  ['MAX_UPLOAD_BYTES', pyNumber('MAX_UPLOAD_BYTES'), front.MAX_UPLOAD_BYTES],
  ['CONF_MIN', pyNumber('CONF_MIN'), front.CONF_MIN],
  ['CONF_MAX', pyNumber('CONF_MAX'), front.CONF_MAX],
  ['IMGSZ_MIN', pyNumber('IMGSZ_MIN'), front.IMGSZ_MIN],
  ['IMGSZ_MAX', pyNumber('IMGSZ_MAX'), front.IMGSZ_MAX]
]

const mismatches = pairs
  .filter(([, backend, frontend]) => JSON.stringify(backend) !== JSON.stringify(frontend))
  .map(([name, backend, frontend]) => `${name}: 后端=${JSON.stringify(backend)} 前端=${JSON.stringify(frontend)}`)

if (mismatches.length) {
  console.error(`[FAIL] 前后端展示契约不一致（${mismatches.length} 项）：`)
  mismatches.forEach((item) => console.error('  ' + item))
  process.exit(1)
}
console.log(`[PASS] 前后端契约一致：${pairs.length} 项展示常量对得上。`)
