<script setup lang="ts">
import { Check, Copy, Flame, KeyRound, Medal, PencilLine, Target, Trophy } from 'lucide-vue-next'
import type { Profile } from '#shared/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Profile · Case Twenty' })

const { user, updateUsername, changePassword } = useAuth()
const toast = useToast()

const { data, refresh } = await useFetch<Profile>('/api/me')
const stats = computed(() => data.value?.stats)

// Next rank title and progress towards it
const next = computed(() => {
  const pts = stats.value?.points ?? 0
  const upcoming = RANK_TITLES.find(r => r.min > pts)
  const current = [...RANK_TITLES].reverse().find(r => pts >= r.min)!
  return upcoming
    ? { title: upcoming.title, need: upcoming.min - pts, frac: (pts - current.min) / (upcoming.min - current.min) }
    : null
})

// ── Player card 3D tilt follows the pointer ──
const tilt = reactive({ x: 0, y: 0, gx: 50, gy: 50 })
function onMove(e: PointerEvent) {
  const el = e.currentTarget as HTMLElement
  const r = el.getBoundingClientRect()
  const px = (e.clientX - r.left) / r.width
  const py = (e.clientY - r.top) / r.height
  tilt.x = (0.5 - py) * 14
  tilt.y = (px - 0.5) * 18
  tilt.gx = px * 100
  tilt.gy = py * 100
}
function onLeave() { Object.assign(tilt, { x: 0, y: 0, gx: 50, gy: 50 }) }

const copied = ref(false)
async function copyId() {
  try {
    await navigator.clipboard.writeText(`#${user.value?.inGameId}`)
    copied.value = true
    setTimeout(() => (copied.value = false), 1400)
  }
  catch { toast.error('Could not copy the ID.') }
}

// ── display name ──
const username = ref(user.value?.username ?? '')
const savingName = ref(false)
async function saveName() {
  savingName.value = true
  try {
    await updateUsername(username.value)
    toast.success('Display name updated.')
    await refresh()
  }
  catch (err) { toast.error(errorMessage(err)) }
  finally { savingName.value = false }
}

// ── password ──
const pw = reactive({ current: '', next: '', confirm: '' })
const savingPw = ref(false)
async function savePassword() {
  if (pw.next.length < 8) return toast.error('New password must be at least 8 characters.')
  if (pw.next !== pw.confirm) return toast.error('New passwords do not match.')
  savingPw.value = true
  try {
    await changePassword(pw.current, pw.next)
    Object.assign(pw, { current: '', next: '', confirm: '' })
    toast.success('Password changed.')
  }
  catch (err) { toast.error(errorMessage(err)) }
  finally { savingPw.value = false }
}
</script>

<template>
  <div class="mx-auto max-w-5xl space-y-6">
    <div class="grid gap-6 lg:grid-cols-[minmax(0,26rem)_1fr]">
      <!-- Player card -->
      <div class="[perspective:1000px]">
        <div
          class="relative overflow-hidden rounded-3xl border border-neon/40 bg-gradient-to-br from-ink-700 via-ink-900 to-ink-950 p-6 shadow-2xl shadow-neon/10 transition-transform duration-200 ease-out will-change-transform"
          :style="{ transform: `rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)` }"
          @pointermove="onMove" @pointerleave="onLeave"
        >
          <!-- holographic sheen that follows the pointer -->
          <div class="pointer-events-none absolute inset-0 opacity-60 mix-blend-screen" :style="{ background: `radial-gradient(circle at ${tilt.gx}% ${tilt.gy}%, rgb(34 228 255 / .25), rgb(168 85 247 / .12) 35%, transparent 60%)` }" />
          <div class="relative flex items-center justify-between font-mono text-[11px] tracking-[.3em] text-neon/80 uppercase">
            <span>Detective ID card</span><span>Case 20</span>
          </div>
          <div class="relative mt-5 flex items-center gap-4">
            <div class="grid size-20 place-items-center rounded-2xl bg-gradient-to-br from-neon to-plasma font-display text-4xl font-bold text-ink-950 shadow-lg shadow-neon/30">
              {{ user?.username?.[0]?.toUpperCase() }}
            </div>
            <div class="min-w-0">
              <h1 class="truncate font-display text-3xl font-bold">{{ user?.username }}</h1>
              <button class="mt-1 inline-flex items-center gap-1.5 rounded-md border border-white/10 bg-white/5 px-2 py-0.5 font-mono text-sm text-neon hover:border-neon/60" @click="copyId">
                #{{ user?.inGameId }} <Check v-if="copied" class="size-3.5 text-emerald-400" /><Copy v-else class="size-3.5 opacity-60" />
              </button>
            </div>
          </div>
          <div v-if="stats" class="relative mt-6">
            <div class="flex items-center justify-between">
              <span class="inline-flex items-center gap-1.5 rounded-lg border border-spot/50 bg-spot/15 px-2.5 py-1 font-display font-bold text-spot"><Medal class="size-4" /> {{ stats.title }}</span>
              <span class="font-display text-2xl font-bold">{{ stats.points }}<span class="text-sm text-ink-300"> pts</span></span>
            </div>
            <div v-if="next" class="mt-3">
              <div class="h-2 overflow-hidden rounded-full bg-white/10">
                <div class="h-full rounded-full bg-gradient-to-r from-neon to-plasma shadow-[0_0_10px_#22e4ff]" :style="{ width: `${Math.max(4, next.frac * 100)}%` }" />
              </div>
              <p class="mt-1 text-xs text-ink-300">{{ next.need }} pts to <span class="text-ink-100">{{ next.title }}</span></p>
            </div>
            <div class="mt-5 grid grid-cols-3 gap-2 text-center">
              <div class="rounded-xl bg-white/5 p-2.5"><p class="text-[11px] text-ink-300">Rank</p><p class="font-display text-xl font-bold">{{ stats.rank ? `#${stats.rank}` : '—' }}</p></div>
              <div class="rounded-xl bg-white/5 p-2.5"><p class="text-[11px] text-ink-300">Streak</p><p class="font-display text-xl font-bold text-orange-300">{{ stats.streak }}</p></div>
              <div class="rounded-xl bg-white/5 p-2.5"><p class="text-[11px] text-ink-300">Best streak</p><p class="font-display text-xl font-bold">{{ stats.bestStreak }}</p></div>
            </div>
          </div>
          <p class="relative mt-5 truncate font-mono text-[11px] text-ink-300">{{ user?.email }}</p>
        </div>
      </div>

      <!-- Stats badges -->
      <div v-if="stats" class="grid grid-cols-2 content-start gap-3">
        <div
          v-for="(s, i) in [
            { label: 'Cases played', value: stats.played, icon: Target, color: 'text-neon' },
            { label: 'Cases solved', value: stats.wins, icon: Trophy, color: 'text-emerald-300' },
            { label: 'Win rate', value: `${Math.round(stats.winRate * 100)}%`, icon: Medal, color: 'text-spot' },
            { label: 'Avg questions to solve', value: stats.avgQuestions == null ? '—' : stats.avgQuestions.toFixed(1), icon: Flame, color: 'text-orange-300' },
          ]" :key="s.label"
          class="card animate-rise p-5" :style="{ animationDelay: `${i * 80}ms` }"
        >
          <component :is="s.icon" class="size-5" :class="s.color" />
          <p class="mt-3 text-xs text-ink-300">{{ s.label }}</p>
          <p class="font-display text-4xl font-bold">{{ s.value }}</p>
        </div>
        <div v-if="stats.bestScore" class="card col-span-2 flex items-center justify-between p-5">
          <span class="text-ink-300">Best case: solved in</span>
          <span class="font-display text-3xl font-bold text-spot gold-text">{{ stats.bestScore }} moves</span>
        </div>
      </div>
    </div>

    <div class="grid gap-6 md:grid-cols-2">
      <form class="card glass-edge space-y-4 p-6" @submit.prevent="saveName">
        <h2 class="flex items-center gap-2 font-display text-xl font-bold"><PencilLine class="size-5 text-neon" /> Display name</h2>
        <div>
          <label class="label" for="username">Shown on the leaderboard</label>
          <input id="username" v-model="username" class="field" minlength="2" maxlength="24" required>
        </div>
        <p class="text-xs text-ink-300/70">Your In-Game ID <span class="font-mono text-neon/80">#{{ user?.inGameId }}</span> is permanent.</p>
        <button class="btn-primary" :disabled="savingName || username.trim() === user?.username">
          {{ savingName ? 'Saving…' : 'Save name' }}
        </button>
      </form>

      <form class="card glass-edge space-y-4 p-6" @submit.prevent="savePassword">
        <h2 class="flex items-center gap-2 font-display text-xl font-bold"><KeyRound class="size-5 text-plasma" /> Change password</h2>
        <div>
          <label class="label" for="cur">Current password</label>
          <input id="cur" v-model="pw.current" class="field" type="password" autocomplete="current-password" required>
        </div>
        <div>
          <label class="label" for="new">New password</label>
          <input id="new" v-model="pw.next" class="field" type="password" minlength="8" autocomplete="new-password" required>
          <PasswordStrength :password="pw.next" />
        </div>
        <div>
          <label class="label" for="conf">Confirm new password</label>
          <input id="conf" v-model="pw.confirm" class="field" type="password" autocomplete="new-password" required>
        </div>
        <button class="btn-primary" :disabled="savingPw">{{ savingPw ? 'Updating…' : 'Update password' }}</button>
      </form>
    </div>

    <div v-if="data?.recent?.length" class="card glass-edge p-6">
      <h2 class="mb-3 font-display text-xl font-bold">Case history</h2>
      <ul class="divide-y divide-white/5">
        <li v-for="g in data.recent" :key="g.apiGameId" class="flex items-center gap-3 py-2.5 text-sm">
          <span class="text-xl">{{ secretIcon(g.answer) }}</span>
          <span class="rounded-md px-2 py-0.5 text-xs font-bold uppercase" :class="g.status === 'won' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'">{{ g.status === 'won' ? 'Solved' : 'Unsolved' }}</span>
          <span class="font-semibold capitalize">{{ g.answer }}</span>
          <span class="text-ink-300 capitalize">· {{ g.category }}</span>
          <span v-if="g.hintUsed" class="text-xs text-spot" title="Hint used">💡</span>
          <span class="ml-auto tabular-nums text-ink-300">{{ g.used }} moves</span>
          <span class="w-16 text-right font-semibold tabular-nums" :class="g.points.total ? 'text-spot' : 'text-ink-300/60'">+{{ g.points.total }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
