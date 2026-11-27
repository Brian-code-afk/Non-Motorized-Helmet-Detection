<template>
  <div class="space-y-5">
    <!-- 状态行：灯 + 文字 + 颜色三通道，颜色不是唯一信息 -->
    <div class="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-4">
      <div class="flex min-w-0 flex-wrap items-center gap-3">
        <UiTag :tone="stateTone" dot>{{ result.state_text }}</UiTag>
        <span class="mono truncate text-xs text-muted">{{ result.filename }} · {{ result.created_at }}</span>
      </div>
      <span class="mono shrink-0 text-xs text-dim">REQ {{ result.request_id }}</span>
    </div>

    <!-- 统计条：等宽数字 -->
    <div class="grid grid-cols-3 border-y border-line">
      <UiStat label="检测目标" :value="totalCount(result.count)" />
      <UiStat label="推理耗时" :value="formatLatency(result.latency_ms)" />
      <UiStat label="推算帧率" :value="result.fps ? `${result.fps} fps` : EMPTY_TEXT" />
    </div>
    <p class="-mt-2 text-xs text-muted">
      耗时只统计模型推理，不含首次加载权重（约 10 秒）；首次检测整体更慢。
    </p>

    <div class="flex flex-wrap items-center gap-2">
      <UiTag v-for="row in result.classes" :key="row.class_name" :tone="row.tone" dot>
        {{ row.label }} × {{ row.count }}
      </UiTag>
    </div>

    <!-- 主视觉：原图 / 标注图并排，四角定位标 -->
    <div class="grid gap-4 lg:grid-cols-2">
      <figure class="m-0 min-w-0">
        <figcaption class="mono mb-2 flex items-center gap-2 text-xs uppercase tracking-widest text-muted">
          <span class="h-px w-4 bg-line-strong"></span>INPUT / 原图
        </figcaption>
        <div class="relative aspect-[4/3] overflow-hidden rounded-card border border-line bg-raised">
          <img v-if="previewUrl" :src="previewUrl" alt="上传的原图" class="h-full w-full object-contain" />
          <EmptyViewport v-else text="已选图片 · 点击下方开始检测" conf="—" imgsz="—" />
          <CornerMarks />
        </div>
      </figure>

      <figure class="m-0 min-w-0">
        <figcaption class="mono mb-2 flex items-center gap-2 text-xs uppercase tracking-widest text-muted">
          <span class="h-px w-4 bg-signal-line"></span>OUTPUT / 标注图
        </figcaption>
        <div class="relative aspect-[4/3] overflow-hidden rounded-card border border-line-strong bg-raised">
          <img v-if="annotated" :src="annotated" alt="模型标注后的检测图" class="h-full w-full object-contain" />
          <div v-else class="flex h-full items-center justify-center px-6 text-center text-sm text-muted">
            标注图随检测结果返回
          </div>
          <CornerMarks />
        </div>
      </figure>
    </div>

    <!-- 明细表：窄屏横向滚动，列不挤压 -->
    <div v-if="result.detections.length" class="overflow-x-auto rounded-card border border-line">
      <table class="w-full min-w-[520px] text-left text-sm">
        <thead class="bg-raised text-xs text-muted">
          <tr>
            <th scope="col" class="mono px-4 py-3 font-semibold uppercase tracking-widest">类别</th>
            <th scope="col" class="mono px-4 py-3 text-right font-semibold uppercase tracking-widest">置信度</th>
            <th scope="col" class="mono px-4 py-3 text-right font-semibold uppercase tracking-widest">框坐标 (x1,y1,x2,y2)</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">
          <tr v-for="(item, index) in result.detections" :key="index" class="transition-colors duration-150 hover:bg-raised">
            <td class="px-4 py-3">
              <UiTag :tone="item.class_name === 'no_helmet' ? 'danger' : 'success'" dot>{{ item.label }}</UiTag>
            </td>
            <td class="mono px-4 py-3 text-right text-ink-strong">{{ item.confidence_text }}</td>
            <td class="mono px-4 py-3 text-right text-muted">{{ item.xyxy.join(', ') }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="rounded-card border border-line bg-raised px-4 py-3 text-sm text-muted">
      {{ result.state_text }} — 本次图片中未找到满足阈值的目标。
    </p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { EMPTY_TEXT } from '../lib/contract.js'
import { annotatedUrl } from '../lib/api.js'
import { formatLatency, totalCount } from '../lib/domain.js'
import UiStat from './ui/UiStat.vue'
import UiTag from './ui/UiTag.vue'
import EmptyViewport from './EmptyViewport.vue'
import CornerMarks from './CornerMarks.vue'

const props = defineProps({
  result: { type: Object, required: true },
  previewUrl: { type: String, default: '' }
})

const annotated = computed(() => annotatedUrl(props.result.annotated_image))
const stateTone = computed(() => {
  if (props.result.state === 'alert') return 'danger'
  if (props.result.state === 'safe') return 'success'
  if (props.result.state === 'error') return 'fault'
  return 'neutral'
})

</script>
