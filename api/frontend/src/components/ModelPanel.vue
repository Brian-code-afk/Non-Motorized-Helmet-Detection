<template>
  <div class="flex flex-wrap items-start gap-x-10 gap-y-5">
    <div class="min-w-[200px] flex-1">
      <p class="mono text-xs uppercase tracking-widest text-muted">Model</p>
      <p class="mono mt-1 truncate text-sm text-ink-strong">
        {{ model?.weights_file || EMPTY_TEXT }}
        <span class="text-dim">· {{ formatParams(model?.parameters) }} 参数</span>
      </p>
    </div>
    <div class="min-w-[160px] flex-1">
      <p class="mono mb-1 text-xs uppercase tracking-widest text-muted">Classes</p>
      <div class="flex flex-wrap gap-2">
        <UiTag v-for="item in model?.classes || []" :key="item.class_name" :tone="item.tone" dot>
          {{ item.class_name }}
        </UiTag>
        <span v-if="!model?.classes?.length" class="text-sm text-muted">{{ EMPTY_TEXT }}</span>
      </div>
    </div>
    <div class="shrink-0">
      <p class="mono text-xs uppercase tracking-widest text-muted">Device / Status</p>
      <p class="mono mt-1 flex items-center gap-2 text-sm text-ink-strong">
        {{ model?.device || EMPTY_TEXT }}
        <span class="h-1.5 w-1.5 rounded-full" :class="model?.loaded ? 'bg-signal' : 'bg-muted'"></span>
        {{ model?.loaded ? 'LOADED' : 'STANDBY' }}
      </p>
    </div>
    <p class="mono w-full text-xs text-dim">
      <template v-if="model?.load_time_ms">首次加载 {{ formatLatency(model.load_time_ms) }}</template>
      <template v-else>首次检测时加载权重</template>
    </p>
  </div>
</template>

<script setup>
import { EMPTY_TEXT } from '../lib/contract.js'
import { formatLatency, formatParams } from '../lib/domain.js'
import UiTag from './ui/UiTag.vue'

defineProps({ model: { type: Object, default: null } })
</script>
