<template>
  <div class="space-y-4">
    <p class="text-sm font-medium text-ink">{{ model?.name || '模型信息加载中…' }}</p>
    <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <UiStat label="权重文件" :value="model?.weights_file || EMPTY_TEXT" />
      <UiStat label="参数量" :value="formatParams(model?.parameters)" />
      <UiStat label="输入尺寸" :value="model?.input_size ? `${model.input_size}px` : EMPTY_TEXT" />
      <UiStat label="设备" :value="model?.device || EMPTY_TEXT" />
    </div>
    <div class="flex flex-wrap items-center justify-between gap-3 border-t border-line/70 pt-4">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-xs text-muted">类别</span>
        <UiTag v-for="item in model?.classes || []" :key="item.class_name" :tone="item.tone" dot>
          {{ item.label }} · {{ item.class_name }}
        </UiTag>
      </div>
      <span class="text-xs text-muted">
        {{ model?.loaded ? '模型已加载' : '未加载（首次检测时加载）' }}
        <template v-if="model?.load_time_ms"> · 加载 {{ formatLatency(model.load_time_ms) }}</template>
      </span>
    </div>
  </div>
</template>

<script setup>
import { EMPTY_TEXT } from '../lib/contract.js'
import { formatLatency, formatParams } from '../lib/domain.js'
import UiStat from './ui/UiStat.vue'
import UiTag from './ui/UiTag.vue'

defineProps({ model: { type: Object, default: null } })
</script>
