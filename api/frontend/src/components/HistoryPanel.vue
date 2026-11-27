<template>
  <div>
    <p v-if="!history.length" class="rounded-card border border-dashed border-line px-4 py-6 text-center text-sm text-muted">
      暂无检测记录。上传一张图片开始检测。
    </p>
    <ul v-else class="divide-y divide-line">
      <li v-for="item in history" :key="item.request_id" class="py-3 first:pt-0 last:pb-0">
        <div class="flex items-center justify-between gap-3">
          <p class="min-w-0 truncate text-sm text-ink-strong">{{ item.filename }}</p>
          <UiTag :tone="item.state === 'alert' ? 'danger' : item.state === 'safe' ? 'success' : 'neutral'" dot>
            {{ item.state_text }}
          </UiTag>
        </div>
        <div class="mono mt-1 flex items-center justify-between gap-3 text-xs text-muted">
          <span>{{ item.created_at }}</span>
          <span>{{ item.total }} 目标 · {{ formatLatency(item.latency_ms) }}</span>
        </div>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { formatLatency } from '../lib/domain.js'
import UiTag from './ui/UiTag.vue'

defineProps({ history: { type: Array, default: () => [] } })
</script>
