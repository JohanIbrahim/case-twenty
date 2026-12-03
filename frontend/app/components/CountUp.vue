<script setup lang="ts">
// Animates a number from 0 to `to` when it appears
const props = withDefaults(defineProps<{ to: number, duration?: number, delay?: number, decimals?: number }>(), { duration: 1100, delay: 0, decimals: 0 })
const shown = ref(0)
let raf = 0
function run() {
  cancelAnimationFrame(raf)
  const start = performance.now() + props.delay
  const step = (t: number) => {
    const k = Math.min(1, Math.max(0, (t - start) / props.duration))
    shown.value = props.to * (1 - (1 - k) ** 3)
    if (k < 1) raf = requestAnimationFrame(step)
  }
  raf = requestAnimationFrame(step)
}
onMounted(run)
watch(() => props.to, run)
onBeforeUnmount(() => cancelAnimationFrame(raf))
</script>

<template>
  <span class="tabular-nums">{{ shown.toFixed(decimals) }}</span>
</template>
