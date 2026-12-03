<script setup lang="ts">
const props = defineProps<{ answer: string }>()
const STYLES: Record<string, string> = {
  yes: 'bg-emerald-400 text-emerald-950 shadow-emerald-400/50',
  no: 'bg-rose-500 text-rose-50 shadow-rose-500/50',
  sometimes: 'bg-amber-400 text-amber-950 shadow-amber-400/50',
  unsure: 'bg-violet-500 text-violet-50 shadow-violet-500/40',
  unclear: 'bg-violet-500 text-violet-50 shadow-violet-500/40',
}
const a = computed(() => props.answer.toLowerCase())
// The backend says "unsure"; shown as UNCLEAR like the spec
const label = computed(() => (a.value === 'unsure' ? 'unclear' : a.value))
</script>

<template>
  <span class="inline-block rounded-lg px-3 py-1 font-display text-sm font-bold tracking-[.2em] uppercase shadow-lg" :class="STYLES[a] ?? STYLES.unclear">
    {{ label }}
  </span>
</template>
