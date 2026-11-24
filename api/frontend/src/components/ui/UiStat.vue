<template>
  <div class="rounded-xl border border-line/60 bg-slate-50/80 px-4 py-3">
    <span class="text-xs text-muted">{{ label }}</span>
    <strong class="mt-1 block text-xl font-bold tracking-tight text-ink"><slot>{{ value }}</slot></strong>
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
