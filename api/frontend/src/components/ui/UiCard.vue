<template>
  <section class="rounded-card border border-line bg-panel overflow-hidden">
    <header v-if="title || hint || $slots.title || $slots.extra" class="flex items-start justify-between gap-4 px-6 pt-5">
      <div class="min-w-0">
        <h2 class="text-base font-semibold tracking-wide text-ink-strong"><slot name="title">{{ title }}</slot></h2>
        <p v-if="hint || $slots.hint" class="mt-1 text-xs text-muted"><slot name="hint">{{ hint }}</slot></p>
      </div>
      <slot name="extra" />
    </header>
    <div class="px-6 py-5"><slot /></div>
  </section>
</template>

<script setup>
defineProps({ title: { type: String, default: '' }, hint: { type: String, default: '' } })
</script>
