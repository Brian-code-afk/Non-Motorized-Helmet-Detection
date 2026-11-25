<template>
  <div class="space-y-5">
    <!-- 拖拽上传区：虚线框 + 云朵图标，替代原生文件选择 -->
    <div
      class="group flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed px-6 py-9 text-center transition-all duration-200"
      :class="dragging
        ? 'border-brand bg-brand-soft ring-2 ring-brand/20'
        : 'border-line bg-slate-50/60 hover:border-brand/60 hover:bg-brand-soft/40'"
      role="button"
      tabindex="0"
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
        class="h-11 w-11 text-brand/80 transition-transform duration-200 group-hover:-translate-y-0.5"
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
      <div>
        <p class="text-base font-semibold text-ink">
          拖拽图片到此处，或 <span class="text-brand">点击选择文件</span>
        </p>
        <p class="mt-1 text-xs text-muted">支持 jpg / png · 单张图片 · 最大 10MB</p>
      </div>
      <p v-if="file" class="rounded-full bg-brand-soft px-3 py-1 text-sm font-medium text-brand">
        已选择：{{ file.name }}
      </p>
    </div>

    <div class="flex flex-wrap items-center gap-x-6 gap-y-4">
      <UiField label="置信度">
        <input
          class="w-20 rounded-lg border border-line bg-panel px-3 py-1.5 text-sm text-ink transition focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
          type="number"
          :min="CONF_MIN"
          :max="CONF_MAX"
          step="0.05"
          :value="conf"
          @change="onConfInput"
        />
      </UiField>
      <UiField label="推理尺寸">
        <input
          class="w-24 rounded-lg border border-line bg-panel px-3 py-1.5 text-sm text-ink transition focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
          type="number"
          :min="IMGSZ_MIN"
          :max="IMGSZ_MAX"
          step="64"
          :value="imgsz"
          @change="onImgszInput"
        />
      </UiField>
      <UiButton :loading="busy" :disabled="!file" @click="submit">开始检测</UiButton>
    </div>

    <p v-if="error" class="rounded-lg border border-alert/20 bg-alert-soft px-4 py-2.5 text-sm text-alert">
      {{ error }}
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
const emit = defineEmits(['update:conf', 'update:imgsz', 'detect'])

const fileInput = ref(null)
const file = ref(null)
const dragging = ref(false)

function openPicker() {
  fileInput.value?.click()
}

function accept(candidate) {
  if (!candidate || !candidate.type?.startsWith('image/')) return
  if (candidate.size > MAX_UPLOAD_BYTES) return
  file.value = candidate
}

function onFileChange(event) {
  accept(event.target.files?.[0] ?? null)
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

defineExpose({ clear: () => { file.value = null; if (fileInput.value) fileInput.value.value = '' } })
</script>
