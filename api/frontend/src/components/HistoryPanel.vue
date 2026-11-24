<template>
  <div>
    <p v-if="!history.length" class="rounded-xl bg-slate-50 px-4 py-6 text-center text-sm text-muted">
      暂无检测记录，上传一张图片开始吧。
    </p>
    <ul v-else class="divide-y divide-line">
      <li v-for="item in history" :key="item.request_id" class="flex items-center justify-between gap-4 py-3.5">
        <div class="flex min-w-0 items-center gap-3">
          <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-soft text-brand">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
                 stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <rect x="3" y="4" width="18" height="16" rx="2" />
              <circle cx="8.5" cy="9.5" r="1.5" />
              <path d="m21 16-5-5L5 20" />
            </svg>
          </span>
          <div class="min-w-0">
            <p class="truncate text-sm font-semibold text-ink">{{ item.filename }}</p>
            <p class="font-mono text-xs text-muted">{{ item.created_at }}</p>
          </div>
        </div>
        <div class="flex shrink-0 items-center gap-3">
          <UiTag :tone="item.state === 'alert' ? 'danger' : item.state === 'safe' ? 'success' : 'neutral'" dot>
            {{ item.state_text }}
          </UiTag>
          <span class="hidden font-mono text-xs text-muted sm:inline">
            {{ item.total }} 目标 · {{ formatLatency(item.latency_ms) }}
          </span>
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
