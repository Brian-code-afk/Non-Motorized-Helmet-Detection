<template>
  <div class="min-w-0 border-b border-line py-3 last:border-b-0">
    <span class="block text-xs text-muted">{{ label }}</span>
    <strong class="mono mt-1 block text-lg font-semibold leading-tight text-ink-strong"><slot>{{ value }}</slot></strong>
    <span v-if="hint" class="mt-0.5 block text-xs text-muted">{{ hint }}</span>
  </div>
</template>

<script setup>
defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], default: '' },
  hint: { type: String, default: '' }
})
</script>
