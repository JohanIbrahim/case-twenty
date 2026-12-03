<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useHead({ title: 'Forgot password · Case Twenty' })

const { forgotPassword } = useAuth()
const setup = useSetup()
const resetOn = computed(() => !!setup.state.value?.emailEnabled)
const email = ref('')
const loading = ref(false)
const sent = ref('')
const error = ref('')

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    const res = await forgotPassword(email.value)
    sent.value = res.message
  }
  catch (err) {
    error.value = errorMessage(err)
    if (errorCode(err) === 'reset_off') await setup.refresh()
  }
  finally {
    loading.value = false
  }
}
</script>

<template>
  <div v-if="sent" class="space-y-4 text-center">
    <div class="mx-auto grid size-14 place-items-center rounded-full bg-neon/15 text-2xl">✉️</div>
    <h1 class="font-display text-2xl font-bold">Check your inbox</h1>
    <p class="text-sm text-ink-300">{{ sent }}</p>
    <NuxtLink to="/login" class="link inline-block text-sm">Back to log in</NuxtLink>
  </div>
  <div v-else-if="!resetOn" class="space-y-4 text-center">
    <div class="mx-auto grid size-14 place-items-center rounded-full bg-white/5 text-2xl">🔒</div>
    <h1 class="font-display text-2xl font-bold">Password reset is off</h1>
    <p class="text-sm text-ink-300">
      This game can only send a reset link if an email address was added in Settings.
      Without one, a forgotten password can't be recovered.
    </p>
    <button type="button" class="btn-primary" @click="setup.openSettings()">Add an email in Settings</button>
    <p><NuxtLink to="/login" class="link text-sm">Back to log in</NuxtLink></p>
  </div>
  <form v-else class="space-y-5" @submit.prevent="onSubmit">
    <div>
      <h1 class="font-display text-2xl font-bold">Forgot your password?</h1>
      <p class="mt-1 text-sm text-ink-300">Enter your email and we'll send a reset link (valid 30 minutes).</p>
    </div>
    <div>
      <label class="label" for="email">Email</label>
      <input id="email" v-model="email" class="field" type="email" autocomplete="email" required>
    </div>
    <Transition name="fade"><p v-if="error" class="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-200" role="alert">{{ error }}</p></Transition>
    <button class="btn-primary w-full" :disabled="loading">{{ loading ? 'Sending…' : 'Send reset link' }}</button>
    <p class="text-center text-sm"><NuxtLink to="/login" class="link">Back to log in</NuxtLink></p>
  </form>
</template>
