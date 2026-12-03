<script setup lang="ts">
const props = defineProps<{ ideas: string[], disabled?: boolean }>()
defineEmits<{ pick: [text: string] }>()
const shown = computed(() => props.ideas.slice(0, 4))
</script>

<template>
  <div v-if="shown.length" class="flex flex-wrap items-center gap-2">
    <span class="font-mono text-[11px] font-semibold tracking-[.2em] text-ink-300 uppercase">Ideas</span>
    <TransitionGroup enter-active-class="animate-pop-in">
      <button
        v-for="q in shown" :key="q" type="button" :disabled="disabled"
        class="max-w-full truncate rounded-full border border-white/10 bg-white/5 px-3 py-1 text-sm text-ink-100 shadow-[0_3px_0_rgb(255_255_255/.05)] transition hover:-translate-y-0.5 hover:border-neon/60 hover:text-neon active:translate-y-0.5 disabled:opacity-40"
        @click="$emit('pick', q)"
      >
        {{ q }}
      </button>
    </TransitionGroup>
  </div>
</template>
