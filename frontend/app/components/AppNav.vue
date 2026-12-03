<script setup lang="ts">
import { Gamepad2, LogOut, Settings, Trophy, UserRound } from 'lucide-vue-next'

const { loggedIn, user, logout } = useAuth()
const setup = useSetup()
const links = [
  { to: '/', label: 'Play', icon: Gamepad2 },
  { to: '/leaderboard', label: 'Leaderboard', icon: Trophy },
  { to: '/profile', label: 'Profile', icon: UserRound },
]
</script>

<template>
  <header class="sticky top-0 z-30 border-b border-white/10 bg-ink-950/70 backdrop-blur-xl">
    <nav class="mx-auto flex max-w-7xl items-center gap-3 px-4 py-3 sm:gap-5 sm:px-6">
      <NuxtLink to="/" class="font-display text-xl font-bold tracking-wider">
        CASE<span class="text-neon neon-text">20</span>
      </NuxtLink>
      <div v-if="loggedIn" class="flex items-center gap-1 text-sm">
        <NuxtLink
          v-for="l in links" :key="l.to" :to="l.to"
          class="flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-ink-300 transition hover:bg-white/5 hover:text-ink-100 sm:px-3"
          active-class="!bg-neon/15 !text-neon shadow-[inset_0_0_0_1px_rgb(34_228_255/.4)]"
        >
          <component :is="l.icon" class="size-4" />
          <span class="hidden sm:inline">{{ l.label }}</span>
        </NuxtLink>
      </div>
      <div class="ml-auto flex items-center gap-2 text-sm sm:gap-3">
        <SoundToggle />
        <button
          type="button" class="grid size-9 place-items-center rounded-lg border border-white/10 bg-white/5 text-ink-300 transition hover:border-neon/60 hover:text-neon"
          aria-label="Settings (OpenAI key and email)" title="Settings" @click="setup.openSettings()"
        >
          <Settings class="size-4" />
        </button>
        <template v-if="loggedIn && user">
          <span class="hidden text-right leading-tight md:block">
            <span class="block font-semibold">{{ user.username }}</span>
            <span class="block font-mono text-xs text-neon/80">#{{ user.inGameId }}</span>
          </span>
          <button class="btn-ghost !px-3 !py-1.5 text-sm" @click="logout">
            <LogOut class="size-4" /><span class="hidden sm:inline">Log out</span>
          </button>
        </template>
        <template v-else>
          <NuxtLink to="/login" class="link">Log in</NuxtLink>
          <NuxtLink to="/register" class="btn-primary !px-3 !py-1.5 text-sm">Sign up</NuxtLink>
        </template>
      </div>
    </nav>
  </header>
</template>
