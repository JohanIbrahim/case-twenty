<script setup lang="ts">
import type { GameStatus } from '#shared/types/game'

/**
 * 3D flip card. Front: a silhouette of the category with a scanner sweep.
 * When the game ends it springs over to reveal the secret on the back.
 */
const props = withDefaults(defineProps<{ category: string, status: GameStatus, answer: string | null, flipDelay?: number, compact?: boolean }>(), { flipDelay: 0, compact: false })
const emit = defineEmits<{ flipped: [] }>()

const flipped = ref(props.status !== 'playing')
watch(() => props.status, (s) => {
  if (s === 'playing') { flipped.value = false; return }
  setTimeout(() => { flipped.value = true; emit('flipped') }, props.flipDelay)
})
const won = computed(() => props.status === 'won')
</script>

<template>
  <div class="mystery [perspective:1200px]" :class="compact ? 'h-56' : 'h-full min-h-48 sm:min-h-0 sm:h-72'">
    <div class="flipper relative size-full [transform-style:preserve-3d]" :class="{ flipped }">
      <!-- FRONT -->
      <div class="face absolute inset-0 overflow-hidden rounded-2xl border border-neon/30 bg-gradient-to-br from-ink-800 via-ink-900 to-ink-950 glass-edge">
        <div class="absolute inset-0 opacity-30 [background:repeating-linear-gradient(0deg,transparent_0_3px,rgb(34_228_255/.08)_3px_4px)]" />
        <div class="scan absolute inset-x-0 h-16 bg-gradient-to-b from-transparent via-neon/25 to-transparent" />
        <div class="relative flex h-full flex-col items-center justify-center p-4">
          <span class="text-6xl leading-none [filter:brightness(0)_drop-shadow(0_0_1px_#22e4ff)_drop-shadow(0_0_14px_rgb(34_228_255/.7))] sm:text-[6.5rem]" aria-hidden="true">
            {{ categorySilhouette(category) }}
          </span>
          <p class="mt-3 text-center font-mono text-[10px] tracking-[.25em] text-neon/80 uppercase sm:mt-4 sm:text-xs sm:tracking-[.35em]">Subject · {{ category }}</p>
          <p class="mt-1 font-display text-lg font-bold tracking-widest text-ink-100 sm:text-2xl">? ? ? ? ?</p>
        </div>
        <span class="absolute top-2 right-2 rotate-6 rounded border sm:top-3 sm:right-3 border-plasma/60 px-2 py-0.5 font-mono text-[10px] font-bold tracking-widest text-plasma">CLASSIFIED</span>
      </div>

      <!-- BACK -->
      <div
        class="face back absolute inset-0 overflow-hidden rounded-2xl border-2 glass-edge"
        :class="won ? 'border-spot bg-gradient-to-br from-amber-500/25 via-ink-900 to-ink-950' : 'border-red-500/70 bg-gradient-to-br from-red-600/25 via-ink-900 to-ink-950'"
      >
        <div class="flex h-full flex-col items-center justify-center p-4 text-center">
          <span class="text-6xl leading-none drop-shadow-[0_0_20px_rgb(255_255_255/.35)] sm:text-[6rem]">{{ secretIcon(answer) }}</span>
          <p class="mt-3 font-mono text-[10px] tracking-[.25em] uppercase sm:text-xs sm:tracking-[.35em]" :class="won ? 'text-spot' : 'text-red-300'">
            {{ won ? 'Case solved' : 'The answer was' }}
          </p>
          <p class="font-display text-2xl font-bold capitalize sm:text-4xl" :class="won ? 'text-spot gold-text' : 'text-red-200'">{{ answer }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.face { backface-visibility: hidden; -webkit-backface-visibility: hidden; }
.back { transform: rotateY(180deg); }
.flipper { transition: transform 1.1s cubic-bezier(.34, 1.56, .64, 1); }
.flipper.flipped { transform: rotateY(180deg); }
.scan { animation: scan 3.2s ease-in-out infinite; }
@keyframes scan { 0% { top: -4rem; } 100% { top: 100%; } }
</style>
