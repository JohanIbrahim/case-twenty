<script setup lang="ts">
import { Check, Dices, LoaderCircle, X } from 'lucide-vue-next'

definePageMeta({ layout: 'auth', middleware: 'guest' })
useHead({ title: 'Sign up · Case Twenty' })

const { register } = useAuth()
const form = reactive({ email: '', username: '', inGameId: '', password: '', confirm: '' })
const loading = ref(false)
const error = ref('')

// ── In-Game ID: dice roll + live availability check ──
type IdState = { status: 'empty' | 'checking' | 'ok' | 'bad', msg: string }
const idState = ref<IdState>({ status: 'empty', msg: 'Leave blank and we will assign one.' })
const rolling = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
let seq = 0

watch(() => form.inGameId, (val) => {
  clearTimeout(timer)
  const id = val.trim()
  if (!id) { idState.value = { status: 'empty', msg: 'Leave blank and we will assign one.' }; return }
  if (!/^[A-Za-z0-9_-]{3,16}$/.test(id)) { idState.value = { status: 'bad', msg: '3–16 letters, numbers, - or _.' }; return }
  idState.value = { status: 'checking', msg: 'Checking…' }
  const mine = ++seq
  timer = setTimeout(async () => {
    try {
      const r = await $fetch<{ available: boolean, id: string, reason: string | null }>('/api/auth/check-id', { query: { id } })
      if (mine !== seq) return
      idState.value = r.available ? { status: 'ok', msg: `#${r.id} is available` } : { status: 'bad', msg: r.reason ?? 'Not available.' }
    }
    catch { if (mine === seq) idState.value = { status: 'empty', msg: '' } }
  }, 350)
})

async function rollId() {
  rolling.value = true
  try {
    const { id } = await $fetch<{ id: string }>('/api/auth/random-id')
    form.inGameId = id
    useSound().play('tick')
  }
  catch (err) { error.value = errorMessage(err) }
  finally { setTimeout(() => (rolling.value = false), 450) }
}

const matches = computed(() => !form.confirm || form.password === form.confirm)

async function onSubmit() {
  error.value = ''
  if (form.password.length < 8) return (error.value = 'Password must be at least 8 characters.')
  if (form.password !== form.confirm) return (error.value = 'Passwords do not match.')
  if (idState.value.status === 'bad') return (error.value = `In-Game ID: ${idState.value.msg}`)
  loading.value = true
  try {
    await register({ email: form.email, username: form.username, password: form.password, inGameId: form.inGameId.trim() })
    useToast().success('Account created. Welcome, detective!')
    await navigateTo('/')
  }
  catch (err) {
    error.value = errorMessage(err, 'Could not create the account.')
  }
  finally {
    loading.value = false
  }
}
</script>

<template>
  <form class="space-y-4" @submit.prevent="onSubmit">
    <div>
      <h1>Create your account</h1>
      <p class="mt-1 text-sm text-ink-300">Your case record, streaks and rank are saved to it.</p>
    </div>
    <div>
      <label class="label" for="email">Email</label>
      <input id="email" v-model="form.email" class="field" type="email" autocomplete="email" required>
    </div>
    <div>
      <label class="label" for="username">Display name</label>
      <input id="username" v-model="form.username" class="field" minlength="2" maxlength="24" autocomplete="nickname" required>
    </div>
    <div>
      <label class="label" for="igid">In-Game ID <span class="font-normal text-ink-300/70">(optional)</span></label>
      <div class="flex gap-2">
        <div class="relative flex-1">
          <span class="absolute top-1/2 left-4 -translate-y-1/2 font-mono text-neon/70">#</span>
          <input
            id="igid" v-model="form.inGameId" class="field pr-10 pl-8 font-mono uppercase placeholder:normal-case" maxlength="16"
            placeholder="Your handle" :class="{ '!border-rose-500': idState.status === 'bad', '!border-emerald-400': idState.status === 'ok' }"
            aria-describedby="igid-msg"
          >
          <span class="absolute top-1/2 right-3 -translate-y-1/2">
            <LoaderCircle v-if="idState.status === 'checking'" class="size-5 animate-spin text-ink-300" />
            <Check v-else-if="idState.status === 'ok'" class="size-5 text-emerald-400" />
            <X v-else-if="idState.status === 'bad'" class="size-5 text-rose-400" />
          </span>
        </div>
        <button type="button" class="btn-ghost shrink-0 !px-4" title="Roll a random ID" aria-label="Roll a random In-Game ID" @click="rollId">
          <Dices class="size-6 text-neon transition-transform duration-500" :class="{ 'rotate-[360deg] scale-110': rolling }" />
        </button>
      </div>
      <p id="igid-msg" class="mt-1 !text-xs" :class="{ 'text-emerald-300': idState.status === 'ok', 'text-rose-300': idState.status === 'bad', 'text-ink-300/70': idState.status === 'empty' || idState.status === 'checking' }">
        {{ idState.msg }}
      </p>
    </div>
    <div>
      <label class="label" for="password">Password</label>
      <input id="password" v-model="form.password" class="field" type="password" minlength="8" autocomplete="new-password" required>
      <PasswordStrength :password="form.password" />
    </div>
    <div>
      <label class="label" for="confirm">Confirm password</label>
      <input id="confirm" v-model="form.confirm" class="field" type="password" autocomplete="new-password" required :class="{ '!border-rose-500': !matches }">
      <p v-if="!matches" class="mt-1 !text-xs text-rose-300">Passwords don't match yet.</p>
    </div>
    <Transition name="fade">
      <p v-if="error" class="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-200" role="alert">{{ error }}</p>
    </Transition>
    <button class="btn-primary w-full" :disabled="loading">{{ loading ? 'Creating…' : 'Sign up' }}</button>
    <p class="text-center text-sm text-ink-300">
      Already have an account? <NuxtLink to="/login" class="link">Log in</NuxtLink>
    </p>
  </form>
</template>
