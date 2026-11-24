<template>
  <label class="inline-flex items-center gap-2 text-sm text-muted">
    <span>{{ label }}</span>
    <slot />
  </label>
</template>

<script setup>
defineProps({ label: { type: String, required: true } })
</script>
