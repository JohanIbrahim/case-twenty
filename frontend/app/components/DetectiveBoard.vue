<script setup lang="ts">
import { Pin, PinOff, SearchX } from 'lucide-vue-next'
import type { Clues } from '~/utils/history'

/** Sorted clues plus "pinned leads": favourite clues the player sticks to the top of the board */
const props = defineProps<{ clues: Clues, gameId: string }>()

const key = computed(() => `c20-pins-${props.gameId}`)
const pins = ref<string[]>([])
function load() {
  try { pins.value = JSON.parse(localStorage.getItem(key.value) ?? '[]') }
  catch { pins.value = [] }
}
onMounted(load)
watch(key, load)
watch(pins, (v) => {
  try { localStorage.setItem(key.value, JSON.stringify(v)) }
  catch {}
}, { deep: true })

function togglePin(q: string) {
  pins.value = pins.value.includes(q) ? pins.value.filter(p => p !== q) : [...pins.value, q]
}

const columns = [
  { key: 'yes', label: 'Yes', dot: 'bg-emerald-400', text: 'text-emerald-300', pinnable: true },
  { key: 'sometimes', label: 'Sometimes', dot: 'bg-amber-400', text: 'text-amber-300', pinnable: true },
  { key: 'no', label: 'No', dot: 'bg-rose-400', text: 'text-rose-300', pinnable: true },
  { key: 'unsure', label: 'Unclear', dot: 'bg-violet-400', text: 'text-violet-300', pinnable: false },
] as const
const answerOf = (q: string) => (['yes', 'sometimes', 'no'] as const).find(k => props.clues.byAnswer[k].includes(q)) ?? 'yes'
const NOTE = { yes: 'bg-emerald-200 text-emerald-950', sometimes: 'bg-amber-200 text-amber-950', no: 'bg-rose-200 text-rose-950' }
const pinned = computed(() => pins.value.filter(q => Object.values(props.clues.byAnswer).some(l => l.includes(q))))
const empty = computed(() => Object.values(props.clues.byAnswer).every(l => !l.length) && !props.clues.wrongGuesses.length && !props.clues.hint)
</script>

<template>
  <div>
    <h3 class="mb-3 flex items-center gap-2 font-mono text-xs font-bold tracking-[.25em] text-ink-300 uppercase">🕵️ Detective board</h3>

    <!-- pinned sticky notes -->
    <div v-if="pinned.length" class="mb-4 grid grid-cols-2 gap-2.5">
      <TransitionGroup enter-active-class="animate-pop-in">
        <button
          v-for="(q, i) in pinned" :key="q" type="button"
          class="note relative rounded-sm px-2.5 pt-4 pb-2.5 text-left text-[13px] leading-snug font-medium shadow-lg shadow-black/40 transition hover:scale-[1.03]"
          :class="NOTE[answerOf(q)]" :style="{ rotate: `${i % 2 ? 2 : -2}deg` }"
          title="Unpin" @click="togglePin(q)"
        >
          <span class="absolute -top-1.5 left-1/2 size-3 -translate-x-1/2 rounded-full bg-rose-500 shadow ring-2 ring-rose-900/40" />
          <span class="block text-[10px] font-bold tracking-wider uppercase opacity-60">{{ answerOf(q) }}</span>
          {{ q }}
        </button>
      </TransitionGroup>
    </div>

    <p v-if="empty" class="text-sm text-ink-300/70">Clues you collect land here. Pin <Pin class="inline size-3.5" /> the ones that matter most.</p>
    <div v-else class="space-y-3 text-sm">
      <div v-if="clues.hint" class="rounded-lg border border-spot/40 bg-spot/10 px-3 py-2">💡 {{ clues.hint }}</div>
      <template v-for="c in columns" :key="c.key">
        <div v-if="clues.byAnswer[c.key].length">
          <p class="mb-1 flex items-center gap-2 text-xs font-bold uppercase" :class="c.text">
            <span class="size-2 rounded-full" :class="c.dot" /> {{ c.label }} · {{ clues.byAnswer[c.key].length }}
          </p>
          <ul class="space-y-1">
            <li v-for="(q, i) in clues.byAnswer[c.key]" :key="q + i" class="group flex items-start gap-2 rounded-md bg-white/[.04] px-2.5 py-1.5 leading-snug">
              <span class="flex-1">{{ q }}</span>
              <button
                v-if="c.pinnable" type="button"
                class="mt-0.5 shrink-0 transition"
                :class="pins.includes(q) ? 'text-rose-400' : 'text-ink-300/40 hover:text-neon group-hover:text-ink-300'"
                :aria-label="pins.includes(q) ? `Unpin: ${q}` : `Pin: ${q}`" @click="togglePin(q)"
              >
                <PinOff v-if="pins.includes(q)" class="size-4" /><Pin v-else class="size-4" />
              </button>
            </li>
          </ul>
        </div>
      </template>
      <div v-if="clues.wrongGuesses.length">
        <p class="mb-1 flex items-center gap-1 text-xs font-bold text-rose-300 uppercase"><SearchX class="size-3.5" /> Ruled out</p>
        <div class="flex flex-wrap gap-1.5">
          <span v-for="g in clues.wrongGuesses" :key="g" class="rounded-md bg-rose-500/10 px-2 py-0.5 text-rose-200 line-through decoration-rose-400/70">{{ g }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
