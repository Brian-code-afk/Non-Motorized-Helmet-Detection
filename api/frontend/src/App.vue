<template>
  <div class="min-h-screen bg-slate-50">
    <header class="sticky top-0 z-30 border-b border-line bg-panel/80 backdrop-blur-md">
      <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
        <div>
          <h1 class="text-2xl font-bold tracking-tight text-ink">非机动车头盔检测</h1>
          <p class="mt-0.5 text-sm text-muted">YOLOv8 迁移学习 · 模型应用展示 · FastAPI + Vue3 单端口</p>
        </div>
        <div class="flex items-center gap-2">
          <UiTag tone="brand" dot>演示模式</UiTag>
          <UiButton size="sm" variant="ghost" aria-label="缩小字号" @click="changeScale(-0.1)">A−</UiButton>
          <span class="w-10 text-center text-xs text-muted">{{ Math.round(prefs.fontScale * 100) }}%</span>
          <UiButton size="sm" variant="ghost" aria-label="放大字号" @click="changeScale(0.1)">A+</UiButton>
        </div>
      </div>
    </header>

    <main class="mx-auto max-w-6xl space-y-6 px-6 py-8">
      <UiCard title="上传图片并检测" hint="将图片拖入虚线区域，或点击选择文件；检测由后端模型实时推理">
        <DetectPanel
          ref="detectPanel"
          v-model:conf="prefs.conf"
          v-model:imgsz="prefs.imgsz"
          :busy="busy"
          :error="error"
          @detect="onDetect"
        />
      </UiCard>

      <UiCard v-if="result" title="检测结果" hint="左侧为上传原图，右侧为模型标注图">
        <template #extra>
          <UiButton size="sm" variant="ghost" @click="reset">清空结果</UiButton>
        </template>
        <ResultPanel :result="result" :preview-url="previewUrl" />
      </UiCard>

      <UiCard v-for="module in modules" :key="module.id" :title="module.title" :hint="module.hint">
        <component :is="module.component" v-bind="moduleProps(module.id)" />
      </UiCard>
    </main>

    <!-- 推理期间半透明遮罩：首次加载模型约 10 秒，避免用户以为页面卡死 -->
    <transition enter-active-class="transition-opacity duration-200" enter-from-class="opacity-0"
                leave-active-class="transition-opacity duration-200" leave-to-class="opacity-0">
      <div v-if="busy" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30 backdrop-blur-[2px]">
        <div class="flex items-center gap-4 rounded-2xl border border-line bg-panel px-8 py-6 shadow-xl">
          <svg class="h-7 w-7 animate-spin text-brand" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle class="opacity-20" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
            <path class="opacity-90" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <div>
            <p class="text-base font-bold text-ink">模型推理中…</p>
            <p class="mt-0.5 text-xs text-muted">首次加载权重约需 10 秒，请稍候</p>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { detectImage, getDetectHistory, getModelInfo } from './lib/api.js'
import { clampNumber, stateLabel } from './lib/domain.js'
import { MODULES } from './lib/modules.js'
import DetectPanel from './components/DetectPanel.vue'
import ResultPanel from './components/ResultPanel.vue'
import UiButton from './components/ui/UiButton.vue'
import UiCard from './components/ui/UiCard.vue'
import UiTag from './components/ui/UiTag.vue'

// 用户偏好持久化；业务数据与瞬时 UI 分开存放，互不污染。
const prefs = reactive({ conf: 0.25, imgsz: 640, fontScale: 1 })
const modelInfo = ref(null)
const history = ref([])
const result = ref(null)
const previewUrl = ref('')
const busy = ref(false)
const error = ref('')
const detectPanel = ref(null)
const modules = MODULES

function readPref(key, min, max, fallback) {
  // localStorage 未写过时返回 null；Number(null) 会是 0，直接 clamp 会错落到最小值。
  const raw = localStorage.getItem(key)
  return raw === null ? fallback : clampNumber(raw, min, max, fallback)
}

function loadPrefs() {
  try {
    prefs.conf = readPref('helmet.conf.v2', 0.05, 0.95, 0.25)
    prefs.imgsz = readPref('helmet.imgsz.v2', 320, 1280, 640)
    prefs.fontScale = readPref('helmet.fontScale.v2', 0.8, 1.4, 1)
    localStorage.removeItem('helmet.conf')
    localStorage.removeItem('helmet.imgsz')
    localStorage.removeItem('helmet.fontScale')
  } catch (_) { /* 隐私模式：用默认偏好 */ }
}

watch(prefs, (value) => {
  try {
    localStorage.setItem('helmet.conf.v2', String(value.conf))
    localStorage.setItem('helmet.imgsz.v2', String(value.imgsz))
    localStorage.setItem('helmet.fontScale.v2', String(value.fontScale))
  } catch (_) { /* 偏好存不下去不影响功能 */ }
  document.documentElement.style.setProperty('--font-scale', String(value.fontScale))
}, { deep: true })

function changeScale(delta) {
  prefs.fontScale = clampNumber(prefs.fontScale + delta, 0.8, 1.4, 1)
}

function moduleProps(id) {
  if (id === 'model') return { model: modelInfo.value }
  if (id === 'history') return { history: history.value }
  return {}
}

async function refreshHistory() {
  try {
    history.value = await getDetectHistory()
  } catch (_) { /* 历史失败不影响主流程 */ }
}

async function onDetect(file) {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = URL.createObjectURL(file)
  result.value = null
  error.value = ''
  busy.value = true
  try {
    result.value = await detectImage(file, prefs.conf, prefs.imgsz)
    if (!result.value.state_text) result.value.state_text = stateLabel(result.value.state)
    await refreshHistory()
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function reset() {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
  result.value = null
  error.value = ''
  detectPanel.value?.clear()
}

onMounted(async () => {
  loadPrefs()
  document.documentElement.style.setProperty('--font-scale', String(prefs.fontScale))
  try {
    modelInfo.value = await getModelInfo()
  } catch (err) {
    error.value = `模型信息加载失败：${err.message}`
  }
  await refreshHistory()
})
</script>
