<template>
  <span
    class="inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold leading-tight"
    :class="toneClasses"
  >
    <span v-if="dot" class="h-1.5 w-1.5 rounded-full bg-current"></span>
    <slot />
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  tone: { type: String, default: 'neutral' },
  dot: { type: Boolean, default: false }
})

const toneClasses = computed(() => ({
  success: 'bg-ok-soft text-ok',
  danger: 'bg-alert-soft text-alert',
  brand: 'bg-brand-soft text-brand',
  neutral: 'bg-slate-100 text-muted'
}[props.tone] ?? 'bg-slate-100 text-muted'))
</script>
