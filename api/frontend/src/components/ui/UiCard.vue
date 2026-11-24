<template>
  <section class="rounded-card border border-line/70 bg-panel shadow-card overflow-hidden">
    <header v-if="title || hint || $slots.title || $slots.extra" class="flex items-start justify-between gap-4 px-7 pt-6">
      <div>
        <h2 class="text-lg font-bold tracking-tight text-ink"><slot name="title">{{ title }}</slot></h2>
        <p v-if="hint || $slots.hint" class="mt-1 text-sm text-muted"><slot name="hint">{{ hint }}</slot></p>
      </div>
      <slot name="extra" />
    </header>
    <div class="px-7 py-6"><slot /></div>
  </section>
</template>

<script setup>
defineProps({ title: { type: String, default: '' }, hint: { type: String, default: '' } })
</script>
