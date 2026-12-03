<script setup lang="ts">
import type { HistoryLine } from '#shared/types/game'

const props = defineProps<{ history: HistoryLine[], thinking?: boolean }>()

const items = computed(() => parseHistory(props.history))

const scroller = ref<HTMLElement>()
function toBottom(behavior: ScrollBehavior) {
  scroller.value?.scrollTo({ top: scroller.value.scrollHeight, behavior })
}
onMounted(() => toBottom('instant')) // resumed games open at the latest message
watch(() => [props.history.length, props.thinking], async () => {
  await nextTick()
  toBottom('smooth')
})
</script>

<template>
  <div ref="scroller" class="h-full space-y-3 overflow-y-auto scroll-smooth px-1 py-2 text-[15px] sm:text-base">
    <div v-if="!history.length" class="grid h-full place-items-center py-10 text-center text-ink-300">
      <div>
        <p class="text-5xl" aria-hidden="true">🔎</p>
        <p class="mt-3">Ask your first yes/no question,<br>or pick one from <span class="text-neon">Question ideas</span>.</p>
      </div>
    </div>

    <TransitionGroup name="bubble">
      <div v-for="(item, i) in items" :key="i" class="flex" :class="item.kind === 'question' || item.kind === 'guess' ? 'justify-end' : 'justify-start'">
        <!-- player question -->
        <div v-if="item.kind === 'question'" class="max-w-[80%] rounded-2xl rounded-br-md border border-neon/20 bg-neon/10 px-4 py-2.5">
          <span class="mr-2 font-mono text-xs text-neon/70">Q{{ item.n }}</span>{{ item.text }}
        </div>
        <!-- player guess -->
        <div v-else-if="item.kind === 'guess'" class="max-w-[80%] rounded-2xl rounded-br-md border border-plasma/50 bg-plasma/15 px-4 py-2.5">
          <span class="mr-2 text-xs font-bold tracking-wider text-plasma uppercase">Guess</span>
          <span class="font-semibold">{{ item.text }}</span>
        </div>
        <!-- host one-word answer -->
        <div v-else-if="item.kind === 'answer'" class="flex items-center gap-2">
          <span class="size-3 rounded-full bg-gradient-to-br from-neon to-indigo-500 shadow-[0_0_10px_#22e4ff]" />
          <AnswerBadge :answer="item.text" />
        </div>
        <!-- hint -->
        <div v-else-if="item.kind === 'hint'" class="max-w-[85%] rounded-2xl border border-spot/40 bg-gradient-to-br from-spot/20 to-transparent px-4 py-3">
          <span class="mb-1 block text-xs font-bold tracking-wider text-spot uppercase">💡 Hint</span>
          {{ item.text }}
        </div>
        <!-- wrong guess -->
        <div v-else-if="item.kind === 'wrong'" class="animate-shake max-w-[80%] rounded-2xl rounded-bl-md border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-red-200">
          {{ item.text }}
        </div>
        <div v-else-if="item.kind === 'win'" class="max-w-[80%] rounded-2xl rounded-bl-md border border-emerald-400/50 bg-emerald-500/15 px-4 py-2.5 font-semibold text-emerald-200">
          🎉 {{ item.text }}
        </div>
        <div v-else-if="item.kind === 'lost'" class="max-w-[80%] rounded-2xl rounded-bl-md border border-red-500/50 bg-red-500/15 px-4 py-2.5 font-semibold text-red-200">
          {{ item.text }}
        </div>
        <div v-else class="max-w-[80%] rounded-2xl rounded-bl-md bg-white/5 px-4 py-2.5">{{ item.text }}</div>
      </div>
    </TransitionGroup>

    <div v-if="thinking" class="flex items-center gap-2 text-ink-300">
      <span class="size-3 rounded-full bg-gradient-to-br from-neon to-indigo-500 shadow-[0_0_10px_#22e4ff]" />
      <span class="flex gap-1" aria-label="Host is thinking">
        <span v-for="d in 3" :key="d" class="size-2 animate-bounce rounded-full bg-neon" :style="{ animationDelay: `${d * 120}ms` }" />
      </span>
    </div>
  </div>
</template>
