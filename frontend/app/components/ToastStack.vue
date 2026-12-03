<script setup lang="ts">
const { toasts, dismiss } = useToast()
const styles = {
  error: 'border-red-500/50 bg-red-950/90 text-red-100',
  success: 'border-emerald-500/50 bg-emerald-950/90 text-emerald-100',
  info: 'border-neon/40 bg-ink-800/95 text-ink-100',
}
const icons = { error: '!', success: '✓', info: 'i' }
</script>

<template>
  <div class="pointer-events-none fixed right-4 bottom-4 z-50 flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2" aria-live="polite">
    <TransitionGroup name="toast">
      <div
        v-for="t in toasts" :key="t.id" role="status"
        class="pointer-events-auto flex items-start gap-3 rounded-xl border px-4 py-3 text-sm shadow-xl backdrop-blur"
        :class="styles[t.kind]"
      >
        <span class="mt-px grid size-5 shrink-0 place-items-center rounded-full bg-white/15 text-xs font-bold">{{ icons[t.kind] }}</span>
        <p class="flex-1">{{ t.message }}</p>
        <button class="opacity-60 hover:opacity-100" aria-label="Dismiss" @click="dismiss(t.id)">✕</button>
      </div>
    </TransitionGroup>
  </div>
</template>
