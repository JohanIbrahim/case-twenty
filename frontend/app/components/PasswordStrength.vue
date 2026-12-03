<script setup lang="ts">
const props = defineProps<{ password: string }>()

// Simple, explainable scoring: length + variety of characters
const score = computed(() => {
  const p = props.password
  if (!p) return 0
  let s = 0
  if (p.length >= 8) s++
  if (p.length >= 12) s++
  if (/[a-z]/.test(p) && /[A-Z]/.test(p)) s++
  if (/\d/.test(p)) s++
  if (/[^A-Za-z0-9]/.test(p)) s++
  return Math.min(4, p.length < 8 ? Math.min(s, 1) : s)
})
const LEVELS = [
  { label: 'Too short', color: '#f43f5e' },
  { label: 'Weak', color: '#f43f5e' },
  { label: 'Fair', color: '#facc15' },
  { label: 'Good', color: '#34d399' },
  { label: 'Strong', color: '#22e4ff' },
]
const level = computed(() => LEVELS[score.value]!)
</script>

<template>
  <div v-if="password" class="mt-2" aria-live="polite">
    <div class="grid grid-cols-4 gap-1">
      <span
        v-for="i in 4" :key="i" class="h-1.5 rounded-full transition-all duration-300"
        :style="i <= score ? { background: level.color, boxShadow: `0 0 8px ${level.color}` } : { background: 'rgb(255 255 255 / .08)' }"
      />
    </div>
    <p class="mt-1 text-xs" :style="{ color: level.color }">
      {{ level.label }}<span v-if="score < 3" class="text-ink-300"> · use 12+ characters with numbers, capitals or symbols</span>
    </p>
  </div>
</template>
