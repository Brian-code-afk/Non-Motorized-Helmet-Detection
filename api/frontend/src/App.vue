<template>
  <div class="min-h-screen bg-canvas font-sans text-ink">
    <!-- 顶栏：融入画布，不用悬浮玻璃条 -->
    <header class="sticky top-0 z-30 border-b border-line bg-canvas">
      <div class="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-3 px-5 py-3.5 sm:px-8">
        <div class="flex min-w-0 items-center gap-3">
          <span class="relative flex h-2 w-2 shrink-0" aria-hidden="true">
            <span class="absolute inline-flex h-full w-full rounded-full bg-signal opacity-60"></span>
          </span>
          <div class="min-w-0">
            <h1 class="mono truncate text-base font-semibold uppercase tracking-widest text-ink-strong">
              HELMET WATCH <span class="text-muted">/ 非机动车头盔检测</span>
            </h1>
            <p class="mono mt-0.5 text-xs text-dim">YOLOv8 · FastAPI + Vue3 · 本地推理</p>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <UiTag tone="neutral">演示模式</UiTag>
          <UiButton size="sm" variant="ghost" aria-label="缩小字号" @click="changeScale(-0.1)">A−</UiButton>
          <span class="mono w-10 text-center text-xs text-muted">{{ Math.round(prefs.fontScale * 100) }}%</span>
          <UiButton size="sm" variant="ghost" aria-label="放大字号" @click="changeScale(0.1)">A+</UiButton>
        </div>
      </div>
    </header>

    <!-- 不等比双栏：主视口 + 窄状态栏 -->
    <main class="mx-auto max-w-[1400px] px-5 py-6 sm:px-8">
      <div class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_260px]">
        <!-- 主列：上传控制 + 检测结果 -->
        <div class="min-w-0 space-y-5">
          <UiCard title="图像输入" hint="拖入图片或点击选择，参数实时生效">
            <DetectPanel
              ref="detectPanel"
              v-model:conf="prefs.conf"
              v-model:imgsz="prefs.imgsz"
              :busy="busy"
              :error="error"
              @detect="onDetect"
              @clear="reset"
            />
          </UiCard>

          <UiCard v-if="result" title="检测结果" hint="左侧原图，右侧为模型标注图">
            <template #extra>
              <UiButton size="sm" variant="ghost" @click="reset">清空结果</UiButton>
            </template>
            <ResultPanel :result="result" :preview-url="previewUrl" />
          </UiCard>

          <UiCard v-else title="检测视口" hint="选择图片后点击开始检测，结果将显示在这里">
            <div class="relative aspect-[4/3] overflow-hidden rounded-card border border-line bg-raised sm:aspect-[21/9]">
              <EmptyViewport :conf="prefs.conf" :imgsz="prefs.imgsz" />
              <CornerMarks />
            </div>
          </UiCard>
        </div>

        <!-- 窄状态栏：结果概览 + 历次检测 -->
        <aside class="min-w-0 space-y-5">
          <section class="rounded-card border border-line bg-panel px-5 py-4">
            <p class="mono text-xs uppercase tracking-widest text-muted">Detection status</p>
            <div class="mt-2 flex items-baseline gap-2">
              <span class="mono text-3xl font-semibold leading-none tabular-nums" :class="result ? 'text-ink-strong' : 'text-dim'">
                {{ result ? String(totalCount(result.count)).padStart(2, '0') : '00' }}
              </span>
              <span class="text-xs text-muted">检测目标</span>
            </div>
            <div class="mt-4 divide-y divide-line">
              <UiStat label="佩戴头盔" :value="result ? (result.count?.helmet ?? 0) : EMPTY_TEXT" />
              <UiStat label="未佩戴" :value="result ? (result.count?.no_helmet ?? 0) : EMPTY_TEXT" />
              <UiStat label="推理耗时" :value="result ? formatLatency(result.latency_ms) : EMPTY_TEXT" />
            </div>
            <div class="mono mt-3 flex items-center gap-2 border-t border-line pt-3 text-xs text-muted">
              <span class="h-1.5 w-1.5 shrink-0 rounded-full" :class="busy ? 'bg-alert' : 'bg-signal'"></span>
              {{ busy ? 'INFERENCE' : 'READY' }}
            </div>
          </section>

          <UiCard title="历次检测" hint="最近 20 次，仅存于服务内存">
            <HistoryPanel :history="history" />
          </UiCard>
        </aside>
      </div>

      <!-- 底部通栏：模型身份与指标，不套卡片 -->
      <section class="mt-6 border-t border-line pt-5">
        <ModelPanel :model="modelInfo" />
      </section>
    </main>

    <!-- 推理遮罩：半透明 + 毛玻璃，状态用文字说明，不靠颜色 -->
    <transition
      enter-active-class="transition-opacity duration-150 ease-out"
      enter-from-class="opacity-0"
      leave-active-class="transition-opacity duration-150 ease-out"
      leave-to-class="opacity-0"
    >
      <div v-if="busy" class="fixed inset-0 z-50 flex items-center justify-center bg-canvas/70 backdrop-blur-sm" role="status">
        <div class="flex items-center gap-4 rounded-card border border-line bg-panel px-7 py-6 shadow-pop">
          <svg class="h-6 w-6 animate-spin text-signal" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle class="opacity-20" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
            <path class="opacity-90" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <div>
            <p class="text-sm font-semibold text-ink-strong">模型推理中…</p>
            <p class="mono mt-0.5 text-xs text-muted">首次加载权重约 10 秒，请稍候</p>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { detectImage, getDetectHistory, getModelInfo } from './lib/api.js'
import { clampNumber, formatLatency, stateLabel, totalCount } from './lib/domain.js'
import { EMPTY_TEXT } from './lib/contract.js'
import DetectPanel from './components/DetectPanel.vue'
import ResultPanel from './components/ResultPanel.vue'
import ModelPanel from './components/ModelPanel.vue'
import EmptyViewport from './components/EmptyViewport.vue'
import CornerMarks from './components/CornerMarks.vue'
import HistoryPanel from './components/HistoryPanel.vue'
import UiButton from './components/ui/UiButton.vue'
import UiCard from './components/ui/UiCard.vue'
import UiStat from './components/ui/UiStat.vue'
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
