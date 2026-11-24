/**
 * 令牌闸门：除 tokens.css 外，业务样式不得硬编码颜色 / 字号 / 圆角。
 * 退出码 0 = 通过，1 = 违规。
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'src')
const files = []
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(full)
    else if (/\.(vue|css|js)$/.test(entry.name) && entry.name !== 'tokens.css') files.push(full)
  }
}
walk(root)

const rules = [
  { name: '硬编码颜色', re: /#[0-9a-fA-F]{3,8}\b|rgba?\(/ },
  { name: '裸字号', re: /font-size\s*:\s*(?!var\(|calc\()\d+(?:\.\d+)?px\b/ },
  { name: '裸圆角', re: /border-radius\s*:\s*(?!var\(|calc\()\d+(?:\.\d+)?px\b/ }
]
const hits = []
for (const file of files) {
  const lines = fs.readFileSync(file, 'utf8').split('\n')
  lines.forEach((line, index) => {
    for (const rule of rules) {
      if (rule.re.test(line)) hits.push(`${path.relative(root, file)}:${index + 1} [${rule.name}] ${line.trim()}`)
    }
  })
}

if (hits.length) {
  console.error(`[FAIL] 发现 ${hits.length} 处魔法值，颜色/字号/圆角必须走 tokens.css 的变量：`)
  hits.forEach((hit) => console.error('  ' + hit))
  process.exit(1)
}
console.log('[PASS] 令牌校验通过：业务样式无硬编码颜色/字号/圆角。')
