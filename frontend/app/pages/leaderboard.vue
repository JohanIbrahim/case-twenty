<script setup lang="ts">
import { Check, Copy, Crown, Search } from 'lucide-vue-next'
import type { LeaderboardRow } from '#shared/types/game'

definePageMeta({ middleware: 'auth' })
useHead({ title: 'Leaderboard · Case Twenty' })

const { user } = useAuth()
const sorts = [
  { key: 'wins', label: 'Total wins' },
  { key: 'winRate', label: 'Win rate' },
  { key: 'avgQuestions', label: 'Fewest avg questions' },
] as const
type SortKey = (typeof sorts)[number]['key']
const sort = ref<SortKey>('winRate')
const search = ref('')

const { data, status, error } = await useFetch<{ rows: LeaderboardRow[] }>('/api/leaderboard', { query: { sort } })
const rows = computed(() => data.value?.rows ?? [])
const top3 = computed(() => rows.value.slice(0, 3))
// Podium order on screen: 2nd, 1st, 3rd
const podium = computed(() => [top3.value[1], top3.value[0], top3.value[2]].filter(Boolean) as LeaderboardRow[])
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase().replace(/^#/, '')
  return q ? rows.value.filter(r => r.username.toLowerCase().includes(q) || r.inGameId.toLowerCase().includes(q)) : rows.value
})

const pct = (n: number) => `${Math.round(n * 100)}%`
const metric = (r: LeaderboardRow) => sort.value === 'wins' ? `${r.wins} wins` : sort.value === 'winRate' ? pct(r.winRate) : r.avgQuestions == null ? '—' : `${r.avgQuestions.toFixed(1)} Qs`

const PODIUM = {
  1: { h: 'h-40', ring: 'ring-spot', grad: 'from-spot/40', text: 'text-spot', label: 'Gold', delay: '250ms' },
  2: { h: 'h-28', ring: 'ring-slate-300', grad: 'from-slate-300/30', text: 'text-slate-200', label: 'Silver', delay: '100ms' },
  3: { h: 'h-20', ring: 'ring-amber-700', grad: 'from-amber-700/40', text: 'text-amber-500', label: 'Bronze', delay: '400ms' },
} as const

const copied = ref<string | null>(null)
async function copyId(id: string) {
  try {
    await navigator.clipboard.writeText(`#${id}`)
    copied.value = id
    setTimeout(() => (copied.value = null), 1400)
  }
  catch { useToast().error('Could not copy. Select the ID and copy it manually.') }
}
</script>

<template>
  <div class="mx-auto max-w-5xl space-y-8">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="font-display text-4xl font-bold sm:text-5xl">Leaderboard</h1>
        <p class="mt-1 text-ink-300">Finished cases only. Averages and best scores count solved cases.</p>
      </div>
      <div class="flex flex-wrap rounded-xl border border-white/10 bg-white/5 p-1 text-sm" role="tablist">
        <button
          v-for="s in sorts" :key="s.key" role="tab" :aria-selected="sort === s.key"
          class="rounded-lg px-3 py-1.5 font-medium transition"
          :class="sort === s.key ? 'bg-neon text-ink-950 shadow-[0_3px_0_var(--color-neon-deep)]' : 'text-ink-300 hover:text-ink-100'"
          @click="sort = s.key"
        >
          {{ s.label }}
        </button>
      </div>
    </div>

    <p v-if="error" class="card p-8 text-center text-rose-300">{{ errorMessage(error) }}</p>
    <p v-else-if="status === 'success' && !rows.length" class="card p-10 text-center text-ink-300">
      No closed cases yet. <NuxtLink to="/" class="link">Be the first detective!</NuxtLink>
    </p>

    <template v-else>
      <!-- Podium -->
      <div v-if="podium.length" :key="sort" class="flex items-end justify-center gap-3 sm:gap-6">
        <div v-for="r in podium" :key="r.userId" class="animate-rise flex w-28 flex-col items-center sm:w-44" :style="{ animationDelay: PODIUM[r.rank as 1 | 2 | 3].delay }">
          <Crown v-if="r.rank === 1" class="mb-1 size-8 text-spot drop-shadow-[0_0_12px_rgb(255_194_71/.8)]" />
          <div
            class="grid size-16 place-items-center rounded-full bg-ink-800 font-display text-2xl font-bold ring-4 sm:size-20 sm:text-3xl"
            :class="[PODIUM[r.rank as 1 | 2 | 3].ring, r.userId === user?.id ? 'shadow-[0_0_24px_rgb(34_228_255/.6)]' : '']"
          >
            {{ r.username[0]?.toUpperCase() }}
          </div>
          <p class="mt-2 max-w-full truncate font-semibold">{{ r.username }}</p>
          <p class="font-mono text-xs text-ink-300">#{{ r.inGameId }}</p>
          <p class="mt-1 font-display text-lg font-bold" :class="PODIUM[r.rank as 1 | 2 | 3].text">{{ metric(r) }}</p>
          <div
            class="mt-2 grid w-full place-items-center rounded-t-xl border border-b-0 border-white/10 bg-gradient-to-b to-transparent"
            :class="[PODIUM[r.rank as 1 | 2 | 3].h, PODIUM[r.rank as 1 | 2 | 3].grad]"
          >
            <span class="font-display text-4xl font-bold sm:text-5xl" :class="PODIUM[r.rank as 1 | 2 | 3].text">{{ r.rank }}</span>
          </div>
        </div>
      </div>

      <!-- Table -->
      <div class="card glass-edge overflow-hidden">
        <div class="flex items-center gap-3 border-b border-white/10 p-4">
          <div class="relative flex-1">
            <Search class="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-300" />
            <input v-model="search" class="field !py-2 pl-9" placeholder="Search name or #ID…" aria-label="Search players">
          </div>
          <span class="text-sm whitespace-nowrap text-ink-300">{{ filtered.length }} detective{{ filtered.length === 1 ? '' : 's' }}</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full min-w-[42rem] text-sm" :class="{ 'opacity-60': status === 'pending' }">
            <thead class="text-left font-mono text-[11px] tracking-[.15em] text-ink-300 uppercase">
              <tr class="border-b border-white/10">
                <th class="px-4 py-3">Rank</th>
                <th class="px-4 py-3">Detective</th>
                <th class="px-4 py-3">In-Game ID</th>
                <th class="px-4 py-3 text-right">Played</th>
                <th class="px-4 py-3 text-right">Wins</th>
                <th class="px-4 py-3 text-right">Win rate</th>
                <th class="px-4 py-3 text-right">Best win</th>
              </tr>
            </thead>
            <TransitionGroup tag="tbody" move-class="transition duration-500">
              <tr
                v-for="r in filtered" :key="r.userId"
                class="border-b border-white/5 last:border-0"
                :class="r.userId === user?.id ? 'bg-neon/10 shadow-[inset_3px_0_0_var(--color-neon)]' : 'hover:bg-white/[.03]'"
              >
                <td class="px-4 py-3 font-display text-lg font-bold tabular-nums">{{ ['🥇', '🥈', '🥉'][r.rank - 1] ?? r.rank }}</td>
                <td class="px-4 py-3">
                  <span class="font-semibold">{{ r.username }}</span>
                  <span v-if="r.userId === user?.id" class="ml-2 rounded bg-neon px-1.5 py-0.5 text-[10px] font-bold text-ink-950 uppercase">You</span>
                </td>
                <td class="px-4 py-3">
                  <button
                    class="inline-flex items-center gap-1.5 rounded-md border border-white/10 bg-white/5 px-2 py-1 font-mono text-xs transition hover:border-neon/60 hover:text-neon"
                    :aria-label="`Copy #${r.inGameId}`" @click="copyId(r.inGameId)"
                  >
                    #{{ r.inGameId }}
                    <Check v-if="copied === r.inGameId" class="size-3.5 text-emerald-400" />
                    <Copy v-else class="size-3.5 opacity-60" />
                  </button>
                </td>
                <td class="px-4 py-3 text-right tabular-nums">{{ r.played }}</td>
                <td class="px-4 py-3 text-right tabular-nums" :class="{ 'font-semibold text-neon': sort === 'wins' }">{{ r.wins }}</td>
                <td class="px-4 py-3 text-right tabular-nums" :class="{ 'font-semibold text-neon': sort === 'winRate' }">{{ pct(r.winRate) }}</td>
                <td class="px-4 py-3 text-right tabular-nums" :class="{ 'font-semibold text-neon': sort === 'avgQuestions' }">
                  {{ r.bestScore == null ? '—' : `${r.bestScore} Qs` }}
                  <span v-if="sort === 'avgQuestions' && r.avgQuestions != null" class="block text-[11px] font-normal text-ink-300">avg {{ r.avgQuestions.toFixed(1) }}</span>
                </td>
              </tr>
            </TransitionGroup>
          </table>
          <p v-if="!filtered.length" class="p-8 text-center text-ink-300">No detective matches “{{ search }}”.</p>
        </div>
      </div>
    </template>
  </div>
</template>
