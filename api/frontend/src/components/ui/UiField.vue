<template>
  <label class="inline-flex items-center gap-2.5 text-xs text-muted">
    <span class="font-mono uppercase tracking-widest">{{ label }}</span>
    <slot />
  </label>
</template>

<script setup>
defineProps({ label: { type: String, required: true } })
</script>
