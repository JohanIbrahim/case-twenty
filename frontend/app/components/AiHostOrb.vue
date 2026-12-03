<script setup lang="ts">
/**
 * The AI host: a glowing orb whose colour, pulse speed and face follow the game.
 *  idle → calm cyan/indigo breathing · thinking → fast spinning rings + particles
 *  yes → emerald · no → crimson · sometimes → amber · unsure/unclear → violet glitch
 */
export type OrbMood = 'idle' | 'thinking' | 'yes' | 'no' | 'sometimes' | 'unsure' | 'wrong' | 'hint' | 'won' | 'lost'
const props = withDefaults(defineProps<{ mood: OrbMood, pulseKey?: number, size?: 'md' | 'lg' }>(), { pulseKey: 0, size: 'lg' })

const PALETTE: Record<OrbMood, { a: string, b: string, speed: string, label: string }> = {
  idle: { a: '#22e4ff', b: '#6366f1', speed: '4s', label: 'Listening…' },
  thinking: { a: '#a855f7', b: '#22e4ff', speed: '.7s', label: 'Thinking…' },
  yes: { a: '#34d399', b: '#059669', speed: '2.4s', label: 'YES' },
  no: { a: '#f43f5e', b: '#991b1b', speed: '2.4s', label: 'NO' },
  sometimes: { a: '#fbbf24', b: '#d97706', speed: '2.4s', label: 'SOMETIMES' },
  unsure: { a: '#a78bfa', b: '#6d28d9', speed: '1.2s', label: 'UNCLEAR' },
  wrong: { a: '#f43f5e', b: '#7f1d1d', speed: '1.6s', label: 'NOT IT' },
  hint: { a: '#ffc247', b: '#a855f7', speed: '2s', label: 'HINT' },
  won: { a: '#ffc247', b: '#34d399', speed: '1.4s', label: 'SOLVED' },
  lost: { a: '#ef4444', b: '#1e1b4b', speed: '5s', label: 'CASE CLOSED' },
}
const p = computed(() => PALETTE[props.mood])

// Face: [left eye, right eye, mouth] as SVG path data in a 100×100 box
const FACES: Record<OrbMood, { eyes: 'dot' | 'happy' | 'x' | 'line' | 'wide' | 'star', mouth: string }> = {
  idle: { eyes: 'dot', mouth: 'M38 64 Q50 70 62 64' },
  thinking: { eyes: 'line', mouth: 'M42 66 L58 66' },
  yes: { eyes: 'happy', mouth: 'M34 60 Q50 76 66 60' },
  no: { eyes: 'x', mouth: 'M38 70 Q50 62 62 70' },
  sometimes: { eyes: 'dot', mouth: 'M36 66 Q43 60 50 66 T64 66' },
  unsure: { eyes: 'wide', mouth: 'M44 67 L56 67' },
  wrong: { eyes: 'x', mouth: 'M38 70 Q50 62 62 70' },
  hint: { eyes: 'star', mouth: 'M40 64 Q50 70 60 64' },
  won: { eyes: 'happy', mouth: 'M32 58 Q50 80 68 58' },
  lost: { eyes: 'line', mouth: 'M38 70 Q50 64 62 70' },
}
const face = computed(() => FACES[props.mood])
const thinking = computed(() => props.mood === 'thinking')
const glitch = computed(() => props.mood === 'unsure')
const dim = computed(() => (props.size === 'lg' ? 'size-28 sm:size-44 lg:size-52' : 'size-32'))
</script>

<template>
  <div class="flex flex-col items-center" :style="{ '--orb-a': p.a, '--orb-b': p.b, '--orb-speed': p.speed }">
    <div class="orb relative" :class="[dim, { 'orb-glitch': glitch }]" role="img" :aria-label="`Host: ${p.label}`">
      <!-- outer glow -->
      <div class="orb-glow absolute -inset-4 rounded-full sm:-inset-6" />
      <!-- neural rings -->
      <svg class="orb-ring absolute inset-0 size-full" :class="{ fast: thinking }" viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="48" fill="none" stroke="var(--orb-a)" stroke-opacity=".55" stroke-width=".8" stroke-dasharray="3 5" />
      </svg>
      <svg class="orb-ring reverse absolute inset-2 size-[calc(100%-1rem)]" :class="{ fast: thinking }" viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="48" fill="none" stroke="var(--orb-b)" stroke-opacity=".7" stroke-width="1.2" stroke-dasharray="18 10 4 10" />
      </svg>
      <!-- particles while thinking -->
      <div v-if="thinking" class="absolute inset-0" aria-hidden="true">
        <span v-for="i in 8" :key="i" class="orb-particle" :style="{ '--i': i }" />
      </div>
      <!-- core sphere -->
      <div :key="pulseKey" class="orb-core absolute inset-[16%] grid place-items-center rounded-full">
        <svg viewBox="0 0 100 100" class="size-[70%]" aria-hidden="true">
          <g fill="none" stroke="#05060f" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
            <template v-if="face.eyes === 'dot'"><circle cx="36" cy="42" r="4" fill="#05060f" /><circle cx="64" cy="42" r="4" fill="#05060f" /></template>
            <template v-else-if="face.eyes === 'happy'"><path d="M28 44 Q36 34 44 44" /><path d="M56 44 Q64 34 72 44" /></template>
            <template v-else-if="face.eyes === 'x'"><path d="M30 36 L42 48 M42 36 L30 48" /><path d="M58 36 L70 48 M70 36 L58 48" /></template>
            <template v-else-if="face.eyes === 'line'"><path d="M30 43 L42 43" /><path d="M58 43 L70 43" /></template>
            <template v-else-if="face.eyes === 'wide'"><circle cx="36" cy="42" r="7" /><circle cx="64" cy="42" r="3" fill="#05060f" /></template>
            <template v-else><path d="M36 34 L36 50 M28 42 L44 42" /><path d="M64 34 L64 50 M56 42 L72 42" /></template>
            <path :d="face.mouth" />
          </g>
        </svg>
      </div>
    </div>
    <p
      :key="`${mood}-${pulseKey}`"
      class="animate-pop-in mt-3 text-center font-display text-sm font-bold tracking-[.15em] uppercase sm:mt-5 sm:text-xl sm:tracking-[.2em]"
      :style="{ color: p.a, textShadow: `0 0 18px ${p.a}99` }"
    >
      {{ p.label }}
    </p>
  </div>
</template>

<style scoped>
.orb-glow {
  background: radial-gradient(circle, var(--orb-a) 0%, transparent 62%);
  opacity: .35;
  filter: blur(18px);
  animation: breathe var(--orb-speed) ease-in-out infinite;
  transition: background 400ms;
}
.orb-core {
  background:
    radial-gradient(circle at 32% 28%, rgb(255 255 255 / .85) 0 6%, transparent 22%),
    radial-gradient(circle at 50% 55%, var(--orb-a), var(--orb-b) 78%);
  box-shadow: 0 0 40px -4px var(--orb-a), inset 0 -10px 30px rgb(0 0 0 / .35);
  animation: breathe var(--orb-speed) ease-in-out infinite, flash 600ms ease-out;
  transition: background 400ms, box-shadow 400ms;
}
.orb-ring { animation: spin 14s linear infinite; }
.orb-ring.reverse { animation-direction: reverse; animation-duration: 20s; }
.orb-ring.fast { animation-duration: 1.1s; }
.orb-ring.reverse.fast { animation-duration: 1.6s; }
.orb-particle {
  position: absolute; left: 50%; top: 50%; width: 6px; height: 6px; margin: -3px;
  border-radius: 9999px; background: var(--orb-a); box-shadow: 0 0 10px var(--orb-a);
  animation: orbit 1.4s linear infinite; animation-delay: calc(var(--i) * -.175s);
}
.orb-glitch .orb-core { animation: breathe var(--orb-speed) ease-in-out infinite, glitch 700ms steps(2, end) 2; }

@keyframes breathe { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.06); } }
@keyframes flash { 0% { filter: brightness(2.2) saturate(1.4); transform: scale(1.18); } 100% { filter: none; } }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes orbit {
  from { transform: rotate(0deg) translateX(min(5.5rem, 46%)) scale(1); opacity: 1; }
  to { transform: rotate(360deg) translateX(min(5.5rem, 46%)) scale(.4); opacity: .2; }
}
@keyframes glitch {
  0% { transform: translate(0); filter: hue-rotate(0deg); clip-path: inset(0 0 0 0); }
  25% { transform: translate(-4px, 2px); filter: hue-rotate(60deg); clip-path: inset(10% 0 35% 0); }
  50% { transform: translate(4px, -2px); filter: hue-rotate(-60deg); clip-path: inset(45% 0 5% 0); }
  75% { transform: translate(-2px, 0); clip-path: inset(0 0 60% 0); }
  100% { transform: translate(0); filter: none; clip-path: inset(0 0 0 0); }
}
</style>
