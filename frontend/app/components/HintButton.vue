<script setup lang="ts">
const props = defineProps<{ ready: boolean, used: boolean, progress: number, usedMoves: number, hintAfter: number, loading?: boolean }>()
defineEmits<{ click: [] }>()

const label = computed(() => {
  if (props.used) return 'Hint used'
  if (props.ready) return 'Use hint'
  return `Hint · ${Math.max(0, props.hintAfter - props.usedMoves)} more`
})
const tooltip = computed(() => {
  if (props.used) return 'You can only use one hint per game.'
  if (props.ready) return 'One-time hint. Costs 1 move.'
  return `Unlocks after ${props.hintAfter} questions`
})
</script>

<template>
  <div class="group relative">
    <button
      type="button"
      class="relative overflow-hidden btn border text-sm"
      :class="ready
        ? 'hint-ready border-spot bg-spot/15 text-spot hover:bg-spot/25'
        : 'border-white/10 bg-white/5 text-ink-300'"
      :disabled="!ready || loading"
      :aria-label="`${label}. ${tooltip}`"
      @click="$emit('click')"
    >
      <!-- progress fill while locked -->
      <span
        v-if="!ready && !used"
        class="absolute inset-y-0 left-0 bg-spot/15 transition-all duration-700"
        :style="{ width: `${progress * 100}%` }"
      />
      <span class="relative">{{ ready ? '💡' : used ? '✓' : '🔒' }}</span>
      <span class="relative">{{ loading ? 'Thinking…' : label }}</span>
    </button>
    <span
      role="tooltip"
      class="pointer-events-none absolute right-0 bottom-full z-10 mb-2 w-max max-w-56 rounded-lg bg-ink-700 px-3 py-1.5 text-xs text-ink-100 opacity-0 shadow-lg transition group-hover:opacity-100"
    >
      {{ tooltip }}
    </span>
  </div>
</template>

<style scoped>
.hint-ready { animation: hint-glow 1.6s ease-in-out infinite; box-shadow: 0 4px 0 #b7791f; }
@keyframes hint-glow { 0%, 100% { box-shadow: 0 4px 0 #b7791f, 0 0 0 0 rgb(255 194 71 / .55); } 50% { box-shadow: 0 4px 0 #b7791f, 0 0 22px 4px rgb(255 194 71 / .35); } }
</style>
