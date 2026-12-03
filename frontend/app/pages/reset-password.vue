<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useHead({ title: 'Reset password · Case Twenty' })

const { resetPassword } = useAuth()
const route = useRoute()
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))
const form = reactive({ password: '', confirm: '' })
const loading = ref(false)
const error = ref('')

async function onSubmit() {
  error.value = ''
  if (form.password.length < 8) return (error.value = 'Password must be at least 8 characters.')
  if (form.password !== form.confirm) return (error.value = 'Passwords do not match.')
  loading.value = true
  try {
    await resetPassword(token.value, form.password)
    useToast().success('Password updated. Log in with your new password.')
    await navigateTo('/login')
  }
  catch (err) {
    error.value = errorMessage(err, 'Could not reset the password.')
  }
  finally {
    loading.value = false
  }
}
</script>

<template>
  <div v-if="!token" class="space-y-4 text-center">
    <h1 class="font-display text-2xl font-bold">Link missing</h1>
    <p class="text-sm text-ink-300">This page needs the link from your reset email.</p>
    <NuxtLink to="/forgot-password" class="btn-primary">Request a new link</NuxtLink>
  </div>
  <form v-else class="space-y-5" @submit.prevent="onSubmit">
    <div>
      <h1 class="font-display text-2xl font-bold">Choose a new password</h1>
      <p class="mt-1 text-sm text-ink-300">At least 8 characters.</p>
    </div>
    <div>
      <label class="label" for="password">New password</label>
      <input id="password" v-model="form.password" class="field" type="password" minlength="8" autocomplete="new-password" required>
      <PasswordStrength :password="form.password" />
    </div>
    <div>
      <label class="label" for="confirm">Confirm new password</label>
      <input id="confirm" v-model="form.confirm" class="field" type="password" autocomplete="new-password" required>
    </div>
    <Transition name="fade"><p v-if="error" class="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-200" role="alert">
      {{ error }} <NuxtLink v-if="error.includes('expired')" to="/forgot-password" class="link">Get a new link</NuxtLink>
    </p></Transition>
    <button class="btn-primary w-full" :disabled="loading">{{ loading ? 'Saving…' : 'Reset password' }}</button>
  </form>
</template>
