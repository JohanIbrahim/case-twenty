<script setup lang="ts">
import { Flame, Medal, RotateCcw, Target, Trophy, X } from 'lucide-vue-next'
import type { GameView } from '#shared/types/game'

interface Stats { streak: number, rank: number | null, totalPlayers: number, title: string, points: number }

const props = defineProps<{ game: GameView, open: boolean, stats?: Stats | null }>()
const emit = defineEmits<{ close: [], again: [] }>()

const won = computed(() => props.game.status === 'won')
// The profile is refreshed after the game ends, so its streak already includes this win
const streakBefore = computed(() => (won.value ? Math.max(0, (props.stats?.streak ?? 1) - 1) : 0))
const pts = computed(() => gamePoints(won.value, props.game.used, props.game.max, streakBefore.value))

function onKey(e: KeyboardEvent) { if (e.key === 'Escape') emit('close') }
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="open" class="fixed inset-0 z-40 grid place-items-center overflow-y-auto bg-ink-950/80 p-4 backdrop-blur-sm" @click.self="emit('close')">
        <div
          class="modal-card relative w-full max-w-lg overflow-hidden rounded-3xl border bg-ink-900/90 p-7 text-center shadow-2xl backdrop-blur-xl sm:p-9"
          :class="won ? 'border-spot/60 shadow-spot/25' : 'border-red-500/50 shadow-red-900/40'"
          role="dialog" aria-modal="true" :aria-label="won ? 'Case solved' : 'Case closed'"
        >
          <button class="absolute top-4 right-4 text-ink-300 hover:text-ink-100" aria-label="Close" @click="emit('close')"><X class="size-5" /></button>
          <div class="pointer-events-none absolute -top-28 left-1/2 size-80 -translate-x-1/2 rounded-full blur-3xl" :class="won ? 'bg-spot/30' : 'bg-red-600/25'" />

          <!-- Golden rank badge -->
          <div v-if="won" class="badge relative mx-auto mb-4 grid size-28 place-items-center">
            <svg viewBox="0 0 100 100" class="absolute inset-0 size-full drop-shadow-[0_0_24px_rgb(255_194_71/.7)]" aria-hidden="true">
              <defs>
                <linearGradient id="gold" x1="0" x2="1" y1="0" y2="1">
                  <stop offset="0" stop-color="#ffe29a" /><stop offset=".5" stop-color="#ffc247" /><stop offset="1" stop-color="#b7791f" />
                </linearGradient>
              </defs>
              <polygon points="50,3 91,26 91,74 50,97 9,74 9,26" fill="url(#gold)" stroke="#fff6d6" stroke-width="2" />
            </svg>
            <div class="shine absolute inset-0 [clip-path:polygon(50%_3%,91%_26%,91%_74%,50%_97%,9%_74%,9%_26%)]" />
            <Trophy class="relative size-11 text-ink-950" />
          </div>

          <p class="relative font-mono text-sm font-bold tracking-[.35em] uppercase" :class="won ? 'text-spot' : 'text-red-400'">
            {{ won ? 'Case solved!' : 'Case closed: unsolved' }}
          </p>
          <p class="relative mt-4 text-sm text-ink-300">The secret was</p>
          <h2 class="animate-reveal relative flex items-center justify-center gap-3 font-display text-5xl font-bold capitalize" :class="won ? 'text-spot gold-text' : 'text-red-300'">
            <span class="text-4xl">{{ secretIcon(game.answer) }}</span>{{ game.answer }}
          </h2>

          <!-- Score breakdown -->
          <div class="relative mt-7 grid grid-cols-3 gap-2">
            <div class="rounded-xl border border-white/10 bg-white/5 p-3">
              <Target class="mx-auto size-4 text-neon" />
              <p class="mt-1 text-[11px] text-ink-300">Questions used</p>
              <p class="font-display text-2xl font-bold"><CountUp :to="game.used" :delay="200" /></p>
            </div>
            <div class="rounded-xl border border-white/10 bg-white/5 p-3">
              <Flame class="mx-auto size-4 text-orange-400" />
              <p class="mt-1 text-[11px] text-ink-300">Streak bonus</p>
              <p class="font-display text-2xl font-bold text-orange-300">+<CountUp :to="pts.streakBonus" :delay="450" /></p>
            </div>
            <div class="rounded-xl border p-3" :class="won ? 'border-spot/40 bg-spot/10' : 'border-white/10 bg-white/5'">
              <Medal class="mx-auto size-4 text-spot" />
              <p class="mt-1 text-[11px] text-ink-300">Rank points</p>
              <p class="font-display text-2xl font-bold" :class="won ? 'text-spot' : ''"><CountUp :to="pts.total" :delay="700" /></p>
            </div>
          </div>

          <p v-if="stats" class="relative mt-5 text-sm text-ink-300">
            <template v-if="won">
              <span v-if="stats.streak > 1" class="font-semibold text-orange-300">🔥 {{ stats.streak }} wins in a row · </span>
              {{ stats.title }} · <span class="text-ink-100">{{ stats.points }} pts total</span>
              <span v-if="stats.rank"> · Rank <span class="font-semibold text-spot">#{{ stats.rank }}</span> of {{ stats.totalPlayers }}</span>
            </template>
            <template v-else>Your win streak resets. Every detective has a cold case.</template>
          </p>

          <div class="relative mt-7 flex gap-3">
            <button class="btn-ghost flex-1" @click="emit('close')">Review case</button>
            <button :class="won ? 'btn-gold' : 'btn-primary'" class="flex-1" @click="emit('again')"><RotateCcw class="size-4" /> New case</button>
          </div>
          <NuxtLink to="/leaderboard" class="link relative mt-4 inline-block text-sm">See the leaderboard →</NuxtLink>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.badge { animation: badge-in 900ms cubic-bezier(.34, 1.56, .64, 1) both; }
.shine { background: linear-gradient(115deg, transparent 30%, rgb(255 255 255 / .75) 50%, transparent 70%); background-size: 250% 100%; animation: shine 2.4s ease-in-out 600ms infinite; }
@keyframes badge-in { from { transform: scale(0) rotate(-200deg); opacity: 0; } to { transform: none; opacity: 1; } }
@keyframes shine { from { background-position: 150% 0; } to { background-position: -100% 0; } }
</style>
