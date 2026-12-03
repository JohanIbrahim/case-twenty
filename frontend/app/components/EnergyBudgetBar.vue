<script setup lang="ts">
import { Lightbulb, Zap } from 'lucide-vue-next'

/** 20 glowing blocks; each move shatters one. Green → yellow → pulsing red under 5. */
const props = defineProps<{ used: number, max: number, hintAfter: number, hintReady: boolean, hintUsed: boolean, category: string }>()

const remaining = computed(() => props.max - props.used)
const level = computed(() => (remaining.value < 5 ? 'critical' : remaining.value <= 10 ? 'warn' : 'ok'))
const COLORS = { ok: '#34d399', warn: '#facc15', critical: '#f43f5e' }
const color = computed(() => COLORS[level.value])

// Blocks that were just spent get a short shatter animation
const shattering = ref(new Set<number>())
watch(() => props.used, (now, before) => {
  if (before == null || now <= before) return
  const s = new Set(shattering.value)
  for (let i = before + 1; i <= now; i++) s.add(i)
  shattering.value = s
  setTimeout(() => { shattering.value = new Set() }, 750)
})

const hintText = computed(() => {
  if (props.hintUsed) return 'Hint used'
  if (props.hintReady) return 'Hint ready!'
  if (props.used >= props.hintAfter) return 'No hint'
  return `Hint unlocks in ${Math.max(0, props.hintAfter - props.used)}`
})
</script>

<template>
  <div class="flex flex-wrap items-center gap-x-6 gap-y-3">
    <div class="flex items-center gap-3">
      <span class="grid size-11 place-items-center rounded-xl border border-white/10 bg-white/5 text-2xl" :title="`Category: ${category}`">{{ categoryIcon(category) }}</span>
      <div class="leading-tight">
        <p class="font-mono text-[11px] tracking-[.25em] text-ink-300 uppercase">Category</p>
        <p class="font-display text-xl font-bold capitalize">{{ category }}</p>
      </div>
    </div>

    <div class="min-w-64 flex-1">
      <div class="mb-1.5 flex items-center justify-between text-xs">
        <span class="flex items-center gap-1 font-mono tracking-[.2em] text-ink-300 uppercase"><Zap class="size-3.5" :style="{ color }" /> Energy</span>
        <span class="flex items-center gap-1" :class="hintReady ? 'text-spot' : 'text-ink-300'">
          <Lightbulb class="size-3.5" /> {{ hintText }}
        </span>
      </div>
      <div class="grid gap-1" :style="{ gridTemplateColumns: `repeat(${max}, minmax(0, 1fr))` }" role="meter" :aria-valuenow="remaining" :aria-valuemax="max" aria-label="Moves left">
        <span
          v-for="i in max" :key="i"
          class="seg relative h-4 rounded-[3px] sm:h-5"
          :class="[
            i <= used ? 'spent' : level === 'critical' ? 'live critical' : 'live',
            { shatter: shattering.has(i), 'hint-mark': i === hintAfter },
          ]"
          :style="i > used ? { '--c': color } : undefined"
        >
          <i v-if="shattering.has(i)" class="shard s1" /><i v-if="shattering.has(i)" class="shard s2" /><i v-if="shattering.has(i)" class="shard s3" />
        </span>
      </div>
    </div>

    <div class="text-right leading-none">
      <p class="font-display text-4xl font-bold tabular-nums" :style="{ color, textShadow: `0 0 18px ${color}88` }">{{ remaining }}</p>
      <p class="mt-1 font-mono text-[10px] tracking-[.2em] text-ink-300 uppercase">moves left</p>
    </div>
  </div>
</template>

<style scoped>
.seg { transition: background-color 400ms, box-shadow 400ms, opacity 400ms; }
.live { background: var(--c); box-shadow: 0 0 10px -1px var(--c), inset 0 1px 0 rgb(255 255 255 / .45); }
.live.critical { animation: critical 900ms ease-in-out infinite; }
.spent { background: rgb(255 255 255 / .06); box-shadow: inset 0 0 0 1px rgb(255 255 255 / .05); }
.hint-mark::after {
  content: ''; position: absolute; left: 50%; bottom: -7px; width: 5px; height: 5px; margin-left: -2.5px;
  border-radius: 9999px; background: var(--color-spot); box-shadow: 0 0 6px var(--color-spot);
}
.shatter { animation: shatter 700ms ease-out; }
.shard { position: absolute; left: 50%; top: 50%; width: 5px; height: 5px; background: #fff; border-radius: 1px; pointer-events: none; }
.s1 { animation: fly1 650ms ease-out forwards; }
.s2 { animation: fly2 650ms ease-out forwards; }
.s3 { animation: fly3 650ms ease-out forwards; }
@keyframes critical { 0%, 100% { opacity: 1; } 50% { opacity: .45; } }
@keyframes shatter {
  0% { background: #fff; transform: scale(1.35); box-shadow: 0 0 18px #fff; }
  40% { transform: scale(.85) rotate(-4deg); }
  100% { transform: none; }
}
@keyframes fly1 { to { transform: translate(-16px, -22px) rotate(90deg); opacity: 0; } }
@keyframes fly2 { to { transform: translate(14px, -26px) rotate(-120deg); opacity: 0; } }
@keyframes fly3 { to { transform: translate(4px, 22px) rotate(60deg); opacity: 0; } }
</style>
