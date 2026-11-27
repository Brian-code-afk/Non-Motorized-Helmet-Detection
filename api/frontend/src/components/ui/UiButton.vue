<template>
  <button
    class="inline-flex items-center justify-center gap-2 rounded-field font-sans font-semibold tracking-wide transition-colors duration-150 ease-out focus:outline-none focus-visible:ring-2 focus-visible:ring-signal-line disabled:cursor-not-allowed disabled:opacity-45"
    :class="[
      size === 'sm' ? 'px-3 py-1.5 text-xs' : 'px-5 py-2.5 text-sm',
      variant === 'primary'
        ? 'bg-signal text-canvas hover:bg-brand-strong active:bg-signal'
        : 'border border-line-strong bg-transparent text-ink hover:border-signal-line hover:text-ink-strong'
    ]"
    type="button"
    :disabled="disabled || loading"
    @click="$emit('click', $event)"
  >
    <svg v-if="loading" class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
      <path class="opacity-90" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
    <slot />
  </button>
</template>

<script setup>
defineProps({
  variant: { type: String, default: 'primary' },
  size: { type: String, default: 'md' },
  disabled: { type: Boolean, default: false },
  loading: { type: Boolean, default: false }
})
defineEmits(['click'])
</script>
