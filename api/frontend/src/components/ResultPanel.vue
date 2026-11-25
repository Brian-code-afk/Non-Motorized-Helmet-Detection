<template>
  <div class="space-y-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <UiTag :tone="stateTone" dot>{{ result.state_text }}</UiTag>
        <span class="text-sm text-muted">{{ result.filename }} · {{ result.created_at }}</span>
      </div>
      <span class="text-xs text-muted">请求 {{ result.request_id }}</span>
    </div>

    <div class="grid gap-3 sm:grid-cols-3">
      <UiStat label="目标总数" :value="totalCount(result.count)" />
      <UiStat label="推理耗时" :value="formatLatency(result.latency_ms)" />
      <UiStat label="推算帧率" :value="result.fps ? `${result.fps} fps` : EMPTY_TEXT" />
    </div>
    <p class="-mt-2 text-xs text-muted">
      耗时仅统计模型推理，不含首次加载权重（约 10 秒）；首次检测整体更慢，后续会快很多。
    </p>

    <div class="flex flex-wrap items-center gap-2">
      <UiTag v-for="row in result.classes" :key="row.class_name" :tone="row.tone" dot>
        {{ row.label }} × {{ row.count }}
      </UiTag>
    </div>

    <div class="grid gap-4 lg:grid-cols-2">
      <figure class="m-0">
        <figcaption class="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">原图</figcaption>
        <img v-if="previewUrl" :src="previewUrl" alt="原图预览"
             class="w-full rounded-xl border border-line object-contain" />
      </figure>
      <figure class="m-0">
        <figcaption class="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">检测结果</figcaption>
        <img v-if="annotated" :src="annotated" alt="标注图"
             class="w-full rounded-xl border border-line object-contain" />
      </figure>
    </div>

    <div v-if="result.detections.length" class="overflow-hidden rounded-xl border border-line">
      <table class="w-full text-left text-sm">
        <thead class="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-muted">
          <tr><th class="px-4 py-3">类别</th><th class="px-4 py-3">置信度</th><th class="px-4 py-3">框坐标 (x1,y1,x2,y2)</th></tr>
        </thead>
        <tbody class="divide-y divide-line">
          <tr v-for="(item, index) in result.detections" :key="index" class="hover:bg-slate-50/60">
            <td class="px-4 py-3"><UiTag :tone="item.class_name === 'no_helmet' ? 'danger' : 'success'" dot>{{ item.label }}</UiTag></td>
            <td class="px-4 py-3 font-mono text-xs text-ink">{{ item.confidence_text }}</td>
            <td class="px-4 py-3 font-mono text-xs text-muted">{{ item.xyxy.join(', ') }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="rounded-xl bg-slate-50 px-4 py-3 text-sm text-muted">未检测到目标。</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { EMPTY_TEXT } from '../lib/contract.js'
import { annotatedUrl } from '../lib/api.js'
import { formatLatency, totalCount } from '../lib/domain.js'
import UiStat from './ui/UiStat.vue'
import UiTag from './ui/UiTag.vue'

const props = defineProps({ result: { type: Object, required: true }, previewUrl: { type: String, default: '' } })

const annotated = computed(() => annotatedUrl(props.result.annotated_image))
const stateTone = computed(() => props.result.state === 'alert' ? 'danger' : props.result.state === 'safe' ? 'success' : 'neutral')
</script>
