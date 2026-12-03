<script setup lang="ts">
import { Volume2, VolumeX } from 'lucide-vue-next'
const sound = useSound()
</script>

<template>
  <button
    type="button" class="grid size-9 place-items-center rounded-lg border border-white/10 bg-white/5 text-ink-300 transition hover:border-neon/60 hover:text-neon"
    :aria-pressed="sound.enabled.value" :aria-label="sound.enabled.value ? 'Mute sound effects' : 'Turn on sound effects'"
    :title="sound.enabled.value ? 'Sound on' : 'Sound off'"
    @click="sound.toggle"
  >
    <Volume2 v-if="sound.enabled.value" class="size-4 text-neon" />
    <VolumeX v-else class="size-4" />
  </button>
</template>
