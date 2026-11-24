/**
 * 组件收敛层闸门：业务组件不直接写第三方组件标签、不直引主题变量、
 * 不绕过语义按钮包装。退出码 0 = 通过，1 = 违规。
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const src = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'src')
const targets = []
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(full)
    else if (entry.name.endsWith('.vue') && !full.includes(`${path.sep}ui${path.sep}`)) targets.push(full)
  }
}
walk(src)

const rules = [
  { name: '第三方组件标签', re: /<el-[a-z-]+/ },
  { name: '第三方主题变量直引', re: /--el-[a-z-]+/ },
  { name: '绕过 UiButton 语义包装', re: /<button\b/ }
]
const hits = []
for (const file of targets) {
  fs.readFileSync(file, 'utf8').split('\n').forEach((line, index) => {
    for (const rule of rules) {
      if (rule.re.test(line)) hits.push(`${path.relative(src, file)}:${index + 1} [${rule.name}] ${line.trim()}`)
    }
  })
}

if (hits.length) {
  console.error(`[FAIL] 发现 ${hits.length} 处绕过组件收敛层：`)
  hits.forEach((hit) => console.error('  ' + hit))
  process.exit(1)
}
console.log('[PASS] 组件收敛层校验通过：业务组件只使用语义包装组件。')
