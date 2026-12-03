<script setup lang="ts">
import confetti from 'canvas-confetti'
import { Crosshair, Lightbulb, MessageCircleQuestion, Play, Send, Trophy } from 'lucide-vue-next'
import { HINT_AFTER, MAX_LEN, MIN_LEN } from '~/composables/useGame'
import type { OrbMood } from '~/components/AiHostOrb.vue'
import type { Profile } from '#shared/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Play · Case Twenty' })

const { game, pending, isOver, hintUsed, loadCurrent, start, ask, guess, hint } = useGame()
const { user } = useAuth()
const sound = useSound()
const toast = useToast()

const text = ref('')
const input = ref<HTMLInputElement>()
const showResult = ref(false)
const shaking = ref(false)
const spotlight = ref<{ x: number, y: number } | null>(null) // dims the screen around the card on a loss
const cardEl = ref<HTMLElement>()

const len = computed(() => text.value.trim().length)
const lenOk = computed(() => len.value >= MIN_LEN && len.value <= MAX_LEN)
const busy = computed(() => !!pending.value)

// Parsed chat, clues and suggestions
const items = computed(() => (game.value ? parseHistory(game.value.history) : []))
const clues = computed(() => collectClues(items.value))
const asked = computed(() => items.value.filter(i => i.kind === 'question').map(i => i.text))
const ideas = computed(() => (game.value ? questionIdeas(game.value.category, asked.value) : []))

// The orb follows the last thing that happened
const mood = computed<OrbMood>(() => {
  if (game.value?.status === 'won') return 'won'
  if (game.value?.status === 'lost') return 'lost'
  if (pending.value && pending.value !== 'load') return 'thinking'
  const last = items.value.at(-1)
  if (!last) return 'idle'
  if (last.kind === 'answer') return last.text === 'unclear' ? 'unsure' : last.text
  if (last.kind === 'wrong') return 'wrong'
  if (last.kind === 'hint') return 'hint'
  return 'idle'
})

// Lifetime stats: welcome screen + victory screen (streak, rank, points)
const { data: profile, refresh: refreshProfile } = await useFetch<Profile>('/api/me', { lazy: true })
const stats = computed(() => profile.value?.stats ?? null)

// Resume this player's unfinished game, if there is one
await callOnce('load-current-game', loadCurrent, { mode: 'navigation' })

async function submit(kind: 'ask' | 'guess') {
  if (!lenOk.value || busy.value) return
  sound.play('send')
  const ok = await (kind === 'ask' ? ask(text.value) : guess(text.value))
  if (ok) text.value = ''
  await nextTick()
  input.value?.focus()
}

function onKeydown(e: KeyboardEvent) {
  // Ctrl/Cmd + Enter = guess; plain Enter = ask (form submit)
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault()
    submit('guess')
  }
}

function pickIdea(q: string) {
  text.value = q
  input.value?.focus()
}

async function useHint() {
  sound.play('send')
  await hint()
}

async function newGame() {
  confetti.reset()
  showResult.value = false
  shaking.value = false
  spotlight.value = null
  text.value = ''
  await start()
  sound.play('tick')
  await nextTick()
  input.value?.focus()
}

function closeResult() {
  showResult.value = false
  spotlight.value = null
}

function celebrate() {
  const colors = ['#ffc247', '#ffe29a', '#22e4ff', '#a855f7', '#34d399', '#ffffff']
  confetti({ particleCount: 220, spread: 110, startVelocity: 55, origin: { y: 0.55 }, colors, zIndex: 60 })
  const end = Date.now() + 1800
  ;(function frame() {
    confetti({ particleCount: 6, angle: 60, spread: 65, origin: { x: 0, y: 0.75 }, colors, zIndex: 60 })
    confetti({ particleCount: 6, angle: 120, spread: 65, origin: { x: 1, y: 0.75 }, colors, zIndex: 60 })
    if (Date.now() < end) requestAnimationFrame(frame)
  })()
}

// Sound for each new host reply
watch(() => game.value?.history.length ?? 0, (now, before) => {
  if (!before || now <= before || game.value?.status !== 'playing') return
  const m = mood.value
  if (m === 'yes' || m === 'no' || m === 'sometimes' || m === 'unsure' || m === 'wrong' || m === 'hint') sound.play(m)
})

// Only react when a game *changes* to won/lost during play
watch(() => game.value?.status, async (now, before) => {
  if (before !== 'playing' || (now !== 'won' && now !== 'lost')) return
  const statsReady = refreshProfile()
  if (now === 'won') {
    sound.play('win')
    celebrate()
    await Promise.all([statsReady, new Promise(r => setTimeout(r, 1500))])
  }
  else {
    sound.play('lose')
    shaking.value = true
    const r = cardEl.value?.getBoundingClientRect()
    spotlight.value = r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : { x: innerWidth / 2, y: innerHeight / 2 }
    await Promise.all([statsReady, new Promise(r => setTimeout(r, 2300))])
  }
  showResult.value = true
})

// Fanfare when the hint unlocks
const hintJustUnlocked = ref(false)
watch(() => game.value?.hint_ready, (ready, was) => {
  if (ready && was === false) {
    hintJustUnlocked.value = true
    sound.play('unlock')
    toast.info('💡 Hint unlocked! You can use it once.')
    setTimeout(() => (hintJustUnlocked.value = false), 1500)
  }
})

const rules = [
  { icon: MessageCircleQuestion, color: 'text-neon', title: 'Interrogate', body: 'Ask yes/no questions. The host answers yes, no, sometimes or unclear.' },
  { icon: Crosshair, color: 'text-plasma', title: 'Accuse', body: 'Name the secret to win instantly. A wrong guess costs a move.' },
  { icon: Lightbulb, color: 'text-spot', title: 'Hint', body: 'Unlocks after 10 moves. One per case, costs a move.' },
  { icon: Trophy, color: 'text-emerald-300', title: 'Rank up', body: 'Fewer moves and win streaks earn more rank points.' },
]
const categories = ['🐾', '🌿', '🍌', '🚲', '📱', '☂️', '🪑']
</script>

<template>
  <div>
    <!-- ───────────── Welcome screen ───────────── -->
    <section v-if="!game" class="space-y-8">
      <div class="card glass-edge relative grid items-center gap-10 overflow-hidden p-8 sm:p-12 lg:grid-cols-[1.25fr_1fr]">
        <div class="relative z-10">
          <p class="font-mono text-sm font-bold tracking-[.3em] text-neon uppercase">Welcome back, detective {{ user?.username }}</p>
          <h1 class="mt-4 font-display text-5xl leading-[1.02] font-bold sm:text-6xl lg:text-7xl">
            I'm thinking of <span class="bg-gradient-to-r from-neon via-sky-300 to-plasma bg-clip-text text-transparent">something</span>…
          </h1>
          <p class="mt-5 max-w-lg text-lg text-ink-300">
            Twenty moves to crack the case. Interrogate the AI host, pin your best leads, and make your accusation before the energy runs out.
          </p>
          <div class="mt-8 flex flex-wrap items-center gap-4">
            <button class="btn-primary px-10 py-4 text-xl" :disabled="busy" @click="newGame">
              <Play class="size-5 fill-current" />
              {{ pending === 'start' || pending === 'load' ? 'Opening case file…' : 'Start a new case' }}
            </button>
          </div>
          <div v-if="stats && stats.played" class="mt-6 flex flex-wrap items-center gap-2 text-sm text-ink-300">
            <span class="rounded-md border border-spot/40 bg-spot/10 px-2 py-0.5 font-semibold text-spot">{{ stats.title }}</span>
            <span>{{ stats.points }} pts</span>
            <span v-if="stats.rank">· Rank #{{ stats.rank }}</span>
            <span v-if="stats.streak > 1" class="text-orange-300">· 🔥 {{ stats.streak }} win streak</span>
          </div>
        </div>

        <!-- static case file card with category icons around it -->
        <div class="relative mx-auto aspect-square w-full max-w-sm" aria-hidden="true">
          <div class="absolute inset-8 grid place-items-center rounded-[2rem] border border-neon/40 bg-gradient-to-br from-ink-700 to-ink-950 shadow-2xl shadow-neon/20">
            <span class="font-display text-[9rem] leading-none font-bold text-neon neon-text">?</span>
          </div>
          <span
            v-for="(c, i) in categories" :key="c"
            class="absolute grid size-12 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full border border-white/15 bg-ink-800 text-2xl shadow-lg"
            :style="{ left: `${50 + 47 * Math.cos((i / categories.length) * 2 * Math.PI)}%`, top: `${50 + 47 * Math.sin((i / categories.length) * 2 * Math.PI)}%` }"
          >{{ c }}</span>
        </div>
      </div>

      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div v-for="r in rules" :key="r.title" class="card p-5 transition hover:-translate-y-1 hover:border-neon/40">
          <component :is="r.icon" class="size-7" :class="r.color" />
          <p class="mt-3 font-display text-xl font-bold">{{ r.title }}</p>
          <p class="mt-1 text-sm text-ink-300">{{ r.body }}</p>
        </div>
      </div>

      <div v-if="stats && stats.played" class="card flex flex-wrap items-center gap-x-10 gap-y-4 p-6">
        <p class="font-mono text-xs font-bold tracking-[.25em] text-ink-300 uppercase">Case record</p>
        <div><p class="text-xs text-ink-300">Played</p><p class="font-display text-3xl font-bold">{{ stats.played }}</p></div>
        <div><p class="text-xs text-ink-300">Solved</p><p class="font-display text-3xl font-bold text-emerald-300">{{ stats.wins }}</p></div>
        <div><p class="text-xs text-ink-300">Win rate</p><p class="font-display text-3xl font-bold">{{ Math.round(stats.winRate * 100) }}%</p></div>
        <div><p class="text-xs text-ink-300">Best</p><p class="font-display text-3xl font-bold text-spot">{{ stats.bestScore ?? '—' }}<span v-if="stats.bestScore" class="text-base text-ink-300"> moves</span></p></div>
        <NuxtLink to="/leaderboard" class="link ml-auto">Leaderboard →</NuxtLink>
      </div>
    </section>

    <!-- ───────────── Arena ───────────── -->
    <section v-else class="space-y-5" :class="{ 'animate-shake': shaking }" @animationend="shaking = false">
      <div class="card glass-edge p-4 sm:p-5">
        <EnergyBudgetBar :used="game.used" :max="game.max" :hint-after="HINT_AFTER" :hint-ready="game.hint_ready" :hint-used="hintUsed" :category="game.category" />
      </div>

      <div class="grid gap-5 lg:grid-cols-[290px_minmax(0,1fr)_320px]">
        <!-- Left: host orb + mystery card + hint (side by side on phones/tablets) -->
        <div class="grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-1 lg:content-start">
          <div class="card glass-edge grid place-items-center p-3 sm:p-6">
            <AiHostOrb :mood="mood" :pulse-key="game.history.length" />
          </div>
          <div ref="cardEl" class="relative z-[35]">
            <MysteryRevealCard
              :category="game.category" :status="game.status" :answer="game.answer"
              :flip-delay="game.status === 'lost' ? 900 : 350" @flipped="sound.play('flip')"
            />
          </div>
          <div v-if="!isOver" class="col-span-2 lg:col-span-1" :class="{ 'animate-pop-in': hintJustUnlocked }">
            <HintButton
              class="[&_button]:w-full [&_button]:py-3"
              :ready="game.hint_ready" :used="hintUsed" :progress="Math.min(1, game.used / HINT_AFTER)"
              :used-moves="game.used" :hint-after="HINT_AFTER" :loading="pending === 'hint'"
              @click="useHint"
            />
          </div>
        </div>

        <!-- Center: chat + input -->
        <div class="flex min-w-0 flex-col gap-4">
          <div class="card glass-edge relative overflow-hidden p-3 sm:p-5">
            <div class="h-[52vh] min-h-[20rem] lg:h-[calc(100vh-30rem)]">
              <ChatFeed :history="game.history" :thinking="busy && pending !== 'load'" />
            </div>
          </div>

          <form v-if="!isOver" class="card glass-edge space-y-3 p-4" @submit.prevent="submit('ask')">
            <QuestionIdeas :ideas="ideas" :disabled="busy" @pick="pickIdea" />
            <div class="relative">
              <input
                ref="input" v-model="text" class="field py-3.5 pr-20 sm:text-lg" :maxlength="MAX_LEN"
                placeholder="Ask a yes/no question, or type your accusation…" autocomplete="off" :disabled="busy" autofocus
                @keydown="onKeydown"
              >
              <span
                class="absolute top-1/2 right-4 -translate-y-1/2 font-mono text-xs tabular-nums"
                :class="len === 0 ? 'text-ink-300/60' : lenOk ? 'text-neon/80' : 'text-rose-400'"
              >{{ len }}/{{ MAX_LEN }}</span>
            </div>
            <div class="flex flex-wrap items-center gap-3">
              <button type="submit" class="btn-primary flex-1 py-3 sm:flex-none sm:px-7 sm:text-lg" :disabled="!lenOk || busy">
                <Send class="size-4" /> {{ pending === 'ask' ? 'Asking…' : 'Ask question' }}
              </button>
              <button type="button" class="btn-ghost flex-1 py-3 sm:flex-none sm:px-7 sm:text-lg" :disabled="!lenOk || busy" @click="submit('guess')">
                <Crosshair class="size-4 text-plasma" /> {{ pending === 'guess' ? 'Checking…' : 'Make guess' }}
              </button>
              <p class="ml-auto hidden text-xs text-ink-300/70 xl:block">
                <kbd class="rounded bg-white/10 px-1.5 py-0.5">Enter</kbd> ask ·
                <kbd class="rounded bg-white/10 px-1.5 py-0.5">Ctrl</kbd>+<kbd class="rounded bg-white/10 px-1.5 py-0.5">Enter</kbd> guess
              </p>
            </div>
          </form>

          <div v-else class="card glass-edge flex flex-wrap items-center justify-between gap-3 p-5">
            <p class="text-lg">
              <span :class="game.status === 'won' ? 'text-emerald-300' : 'text-rose-300'" class="font-semibold">
                {{ game.status === 'won' ? 'Case solved!' : 'Case closed.' }}
              </span>
              The secret was <strong class="capitalize">{{ game.answer }}</strong>.
            </p>
            <div class="flex gap-2">
              <button class="btn-ghost" @click="showResult = true">Summary</button>
              <button class="btn-primary px-6" :disabled="busy" @click="newGame"><Play class="size-4 fill-current" /> New case</button>
            </div>
          </div>
        </div>

        <!-- Right: detective board -->
        <aside class="card glass-edge min-h-56 overflow-y-auto p-5 lg:max-h-[calc(100vh-16rem)]">
          <DetectiveBoard :clues="clues" :game-id="game.id" />
        </aside>
      </div>
    </section>

    <!-- Spotlight dimming on a loss -->
    <Teleport to="body">
      <Transition enter-active-class="transition-opacity duration-700" leave-active-class="transition-opacity duration-300" enter-from-class="opacity-0" leave-to-class="opacity-0">
        <div
          v-if="spotlight" class="pointer-events-none fixed inset-0 z-30"
          :style="{ background: `radial-gradient(circle at ${spotlight.x}px ${spotlight.y}px, transparent 0 150px, rgb(2 3 10 / .88) 300px)` }"
        />
      </Transition>
    </Teleport>

    <VictoryModal v-if="game && isOver" :game="game" :open="showResult" :stats="stats" @close="closeResult" @again="newGame" />
  </div>
</template>
