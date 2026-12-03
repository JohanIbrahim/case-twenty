<script setup lang="ts">
definePageMeta({ layout: 'auth', middleware: 'guest' })
useHead({ title: 'Log in · Case Twenty' })

const { login } = useAuth()
const setup = useSetup()
const resetOn = computed(() => !!setup.state.value?.emailEnabled)
const route = useRoute()
const form = reactive({ email: '', password: '' })
const loading = ref(false)
const error = ref('')

async function onSubmit() {
  error.value = ''
  loading.value = true
  try {
    await login(form.email, form.password)
    const redirect = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : '/'
    await navigateTo(redirect)
  }
  catch (err) {
    error.value = errorMessage(err, 'Could not log in.')
  }
  finally {
    loading.value = false
  }
}
</script>

<template>
  <form class="space-y-5" @submit.prevent="onSubmit">
    <div>
      <h1 class="font-display text-2xl font-bold">Welcome back</h1>
      <p class="mt-1 text-sm text-ink-300">Log in to continue your game.</p>
    </div>
    <div>
      <label class="label" for="email">Email</label>
      <input id="email" v-model="form.email" class="field" type="email" autocomplete="email" required>
    </div>
    <div>
      <div class="flex items-center justify-between">
        <label class="label" for="password">Password</label>
        <NuxtLink v-if="resetOn" to="/forgot-password" class="mb-1.5 text-sm link">Forgot password?</NuxtLink>
      </div>
      <input id="password" v-model="form.password" class="field" type="password" autocomplete="current-password" required>
      <p v-if="!resetOn" class="mt-2 !text-xs text-ink-300">
        Password reset is off. <button type="button" class="link" @click="setup.openSettings()">Add an email in Settings</button>
      </p>
    </div>
    <Transition name="fade"><p v-if="error" class="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-200" role="alert">{{ error }}</p></Transition>
    <button class="btn-primary w-full" :disabled="loading">{{ loading ? 'Logging in…' : 'Log in' }}</button>
    <p class="text-center text-sm text-ink-300">
      New here? <NuxtLink to="/register" class="link">Create an account</NuxtLink>
    </p>
  </form>
</template>
