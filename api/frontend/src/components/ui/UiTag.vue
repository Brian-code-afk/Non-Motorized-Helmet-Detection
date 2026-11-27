<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-pill border px-2.5 py-1 text-xs font-semibold leading-tight"
    :class="toneClasses"
  >
    <span v-if="dot" class="h-1.5 w-1.5 shrink-0 rounded-full bg-current"></span>
    <slot />
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  tone: { type: String, default: 'neutral' },
  dot: { type: Boolean, default: false }
})

// success=佩戴(青绿) / danger=未佩戴(琥珀告警) / fault=系统故障(玫红)，三者严格区分
const toneClasses = computed(() => ({
  success: 'border-signal-line bg-signal-soft text-signal',
  danger: 'border-alert-line bg-alert-soft text-alert',
  fault: 'border-fault bg-fault-soft text-fault',
  brand: 'border-signal-line bg-signal-soft text-signal',
  neutral: 'border-line-strong bg-neutral-soft text-muted'
}[props.tone] ?? 'border-line-strong bg-neutral-soft text-muted'))
</script>
