<template>
  <div v-if="show" class="inline-flex items-center gap-2 text-sm text-muted" role="status">
    <span class="h-2.5 w-2.5 animate-pulse rounded-full bg-brand"></span>
    <span>{{ text }}</span>
  </div>
</template>

<script setup>
defineProps({
  show: { type: Boolean, default: false },
  text: { type: String, default: '处理中…' }
})
</script>
