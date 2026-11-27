<template>
  <div class="space-y-4">
    <!-- 拖放区：暗色控制台风格，键盘可达，拖动态用边框与底色变化 -->
    <div
      class="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-card border border-dashed px-5 py-5 text-center transition-colors duration-150"
      :class="dragging
        ? 'border-signal bg-signal-soft'
        : 'border-line-strong bg-raised hover:border-signal-line'"
      role="button"
      tabindex="0"
      :aria-label="file ? `已选择 ${file.name}，点击更换图片` : '拖入图片或点击选择文件'"
      @click="openPicker"
      @keydown.enter.prevent="openPicker"
      @keydown.space.prevent="openPicker"
      @dragenter.prevent="dragging = true"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="onDrop"
    >
      <input ref="fileInput" class="hidden" type="file" accept="image/*" @change="onFileChange" />
      <svg
        class="h-8 w-8 shrink-0 text-signal transition-transform duration-150"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.5"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M7 18h10a4 4 0 0 0 .4-7.98A6 6 0 0 0 5.5 9.5 4.25 4.25 0 0 0 7 18Z" />
        <path d="M12 12.5V17m0-4.5-2 2m2-2 2 2" />
      </svg>
      <div class="min-w-0">
        <p class="text-sm font-semibold text-ink-strong">
          {{ file ? file.name : '拖入图片，或点击选择文件' }}
        </p>
        <p class="mono mt-1 text-xs text-muted">
          JPG / PNG · 单张 · ≤ 10 MB · {{ file ? `${(file.size / 1024).toFixed(0)} KB` : '本地处理，不上传第三方' }}
        </p>
      </div>
    </div>

    <!-- 控制条：参数与主操作，窄屏换行不挤压 -->
    <div class="flex flex-wrap items-end gap-x-6 gap-y-4">
      <UiField label="Conf">
        <input
          class="mono w-20 rounded-field border border-line-strong bg-raised px-2.5 py-1.5 text-sm text-ink-strong transition-colors duration-150 focus:border-signal focus:outline-none focus-visible:ring-2 focus-visible:ring-signal-line"
          type="number"
          :min="CONF_MIN"
          :max="CONF_MAX"
          step="0.05"
          :value="conf"
          aria-label="置信度阈值"
          @change="onConfInput"
        />
      </UiField>
      <UiField label="Imgsz">
        <input
          class="mono w-24 rounded-field border border-line-strong bg-raised px-2.5 py-1.5 text-sm text-ink-strong transition-colors duration-150 focus:border-signal focus:outline-none focus-visible:ring-2 focus-visible:ring-signal-line"
          type="number"
          :min="IMGSZ_MIN"
          :max="IMGSZ_MAX"
          step="64"
          :value="imgsz"
          aria-label="推理尺寸"
          @change="onImgszInput"
        />
      </UiField>
      <UiButton :loading="busy" :disabled="!file" @click="submit">开始检测</UiButton>
      <UiButton v-if="file || error" variant="ghost" @click="clearAll">清空</UiButton>
      <p v-if="!file && !busy" class="mono text-xs text-dim">↑ 先选择一张图片，检测按钮才会启用</p>
    </div>

    <p
      v-if="error || localError"
      class="flex items-start gap-2 rounded-card border border-fault bg-fault-soft px-4 py-2.5 text-sm text-fault"
      role="alert"
    >
      <svg class="mt-0.5 h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <circle cx="12" cy="12" r="9" /><path d="M12 8v5m0 3h.01" stroke-linecap="round" />
      </svg>
      <span>{{ error || localError }}</span>
    </p>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { CONF_MAX, CONF_MIN, DEFAULT_CONF, DEFAULT_IMGSZ, IMGSZ_MAX, IMGSZ_MIN, MAX_UPLOAD_BYTES } from '../lib/contract.js'
import { clampNumber } from '../lib/domain.js'
import UiButton from './ui/UiButton.vue'
import UiField from './ui/UiField.vue'

defineProps({
  conf: { type: Number, required: true },
  imgsz: { type: Number, required: true },
  busy: { type: Boolean, default: false },
  error: { type: String, default: '' }
})
const emit = defineEmits(['update:conf', 'update:imgsz', 'detect', 'clear'])

const fileInput = ref(null)
const file = ref(null)
const dragging = ref(false)
const localError = ref('')

function openPicker() {
  fileInput.value?.click()
}

function accept(candidate) {
  localError.value = ''
  if (!candidate) return
  if (!candidate.type?.startsWith('image/')) {
    localError.value = '请选择图片文件（jpg / png）。'
    return
  }
  if (candidate.size > MAX_UPLOAD_BYTES) {
    localError.value = '图片超过 10 MB，请换一张更小的图片。'
    return
  }
  file.value = candidate
}

function onFileChange(event) {
  accept(event.target.files?.[0] ?? null)
  event.target.value = ''
}

function onDrop(event) {
  dragging.value = false
  accept(event.dataTransfer?.files?.[0] ?? null)
}

function onConfInput(event) {
  emit('update:conf', clampNumber(event.target.value, CONF_MIN, CONF_MAX, DEFAULT_CONF))
}

function onImgszInput(event) {
  emit('update:imgsz', clampNumber(event.target.value, IMGSZ_MIN, IMGSZ_MAX, DEFAULT_IMGSZ))
}

function submit() {
  if (file.value) emit('detect', file.value)
}

function clearAll() {
  file.value = null
  localError.value = ''
  if (fileInput.value) fileInput.value.value = ''
  emit('clear')
}

defineExpose({ clear: clearAll })
</script>
