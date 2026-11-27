<template>
  <div class="absolute inset-0 flex flex-col items-center justify-center gap-3 px-6">
    <!-- 待命画面的读数与网格，让空态也有信息密度 -->
    <div class="mono pointer-events-none absolute left-3 top-3 flex flex-col gap-0.5 text-xs text-dim">
      <span>STANDBY</span>
      <span class="text-muted">CONF {{ conf }} · SZ {{ imgsz }}</span>
    </div>
    <div class="mono pointer-events-none absolute bottom-3 right-3 hidden text-xs text-dim sm:block">AWAITING FRAME</div>
    <svg class="h-32 w-48" viewBox="0 0 192 116" fill="none" aria-hidden="true">
      <path d="M0 20h192M0 44h192M0 68h192M0 92h192M32 0v116M64 0v116M96 0v116M128 0v116M160 0v116" class="stroke-line" stroke-width="0.5" />
      <path d="M0 82h192" class="stroke-line-strong" stroke-width="1" />
      <path d="M26 82V56a12 12 0 0124 0v26M38 45a12 12 0 0124 11v26" class="stroke-muted" stroke-width="1.5" />
      <path d="M112 82V56a12 12 0 0124 0v26M124 45a12 12 0 0124 11v26" class="stroke-muted" stroke-width="1.5" />
      <rect x="18" y="40" width="44" height="43" rx="2" class="stroke-signal" stroke-width="1.5" stroke-dasharray="4 3" />
      <rect x="104" y="40" width="44" height="43" rx="2" class="stroke-alert" stroke-width="1.5" stroke-dasharray="4 3" />
      <path d="M18 36h44M104 36h44" class="stroke-signal" stroke-width="2" />
      <circle cx="40" cy="52" r="2" class="fill-signal" />
      <circle cx="126" cy="52" r="2" class="fill-alert" />
    </svg>
    <p class="text-center text-sm text-muted">{{ text }}</p>
  </div>
</template>

<script setup>
defineProps({
  text: { type: String, default: '等待图像输入 · 拖入或选择一张道路照片' },
  conf: { type: [String, Number], default: '' },
  imgsz: { type: [String, Number], default: '' }
})
</script>
