<script setup lang="ts">
import { Settings } from 'lucide-vue-next'

const setup = useSetup()
const categories = ['🐾', '🌿', '🍌', '🚲', '📱', '☂️', '🪑']
const points = [
  { icon: '🔎', text: 'Interrogate an AI host with 20 yes/no moves' },
  { icon: '📌', text: 'Pin your best leads on the detective board' },
  { icon: '🏆', text: 'Earn rank points and climb the leaderboard' },
]
</script>

<template>
  <div class="relative flex min-h-screen items-center justify-center px-4 py-10 sm:px-8">
    <button
      type="button" class="absolute top-4 right-4 inline-flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-sm text-ink-300 transition hover:border-neon/60 hover:text-neon"
      @click="setup.openSettings()"
    >
      <Settings class="size-4" /> Settings
    </button>
    <div class="grid w-full max-w-6xl items-center gap-10 lg:grid-cols-[1fr_minmax(0,32rem)] lg:gap-16">
      <!-- Brand side (desktop) -->
      <div class="hidden lg:block">
        <NuxtLink to="/" class="font-display text-6xl leading-none font-bold tracking-tight xl:text-7xl">
          Case <span class="text-neon neon-text">Twenty</span>
        </NuxtLink>
        <p class="mt-5 max-w-md text-xl text-ink-300">
          I'm thinking of something. Can you guess what it is before your moves run out?
        </p>
        <ul class="mt-8 space-y-4">
          <li v-for="p in points" :key="p.text" class="flex items-center gap-4 text-lg">
            <span class="grid size-12 shrink-0 place-items-center rounded-xl border border-white/10 bg-white/5 text-2xl">{{ p.icon }}</span>
            {{ p.text }}
          </li>
        </ul>
        <div class="mt-10 flex gap-3" aria-hidden="true">
          <span v-for="c in categories" :key="c" class="grid size-12 place-items-center rounded-full border border-white/15 bg-ink-800 text-2xl">{{ c }}</span>
        </div>
      </div>

      <!-- Form side -->
      <div class="mx-auto w-full max-w-lg lg:max-w-none">
        <NuxtLink to="/" class="mb-8 block text-center lg:hidden">
          <span class="font-display text-5xl font-bold tracking-tight">Case <span class="text-neon neon-text">Twenty</span></span>
        </NuxtLink>
        <!-- the arbitrary variants enlarge every field, label, heading and button on the auth pages -->
        <div
          class="card glass-edge relative overflow-hidden p-7 sm:p-10
            before:pointer-events-none before:absolute before:-top-24 before:-right-24 before:size-64 before:rounded-full before:bg-neon/15 before:blur-3xl
            [&_.btn-primary]:py-3.5 [&_.btn-primary]:text-lg
            [&_.field]:py-3.5 [&_.field]:text-lg
            [&_.label]:text-base
            [&_h1]:font-display [&_h1]:text-3xl [&_h1]:font-bold sm:[&_h1]:text-4xl
            [&_form]:space-y-6
            [&_p]:text-base"
        >
          <slot />
        </div>
      </div>
    </div>
  </div>
</template>
