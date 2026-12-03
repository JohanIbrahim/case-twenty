<script setup lang="ts">
import { CheckCircle2, ChevronDown, ExternalLink, Eye, EyeOff, KeyRound, LoaderCircle, Mail, Settings, X, XCircle } from 'lucide-vue-next'

/**
 * First-run / Settings pop-up: the player's own OpenAI key (required) and an optional email account
 * for password-reset mail. Everything is saved by FastAPI in the player's settings.json; the page only
 * ever sees the key masked (last four characters).
 */
interface Status {
  configured: boolean
  keyHint: string | null
  model: string
  emailEnabled: boolean
  mailFrom: string | null
  mailPasswordSaved: boolean
  mailHost: string | null
  mailPort: string | null
  provider: string | null
}
type Check = { state: 'idle' | 'testing' | 'ok' | 'fail', message: string, for?: string }

const setup = useSetup()
const toast = useToast()

const status = ref<Status | null>(null)
const loadError = ref('')
const form = reactive({ key: '', model: 'gpt-4o-mini', mailFrom: '', mailPassword: '', mailHost: '', mailPort: '' })
const showKey = ref(false)
const showAdvanced = ref(false)
const otherProvider = ref(false)
const keyCheck = ref<Check>({ state: 'idle', message: '' })
const mailCheck = ref<Check>({ state: 'idle', message: '' })
const saving = ref(false)

const PROVIDERS: Record<string, [string, string]> = {
  'gmail.com': ['Gmail', 'smtp.gmail.com'], 'googlemail.com': ['Gmail', 'smtp.gmail.com'],
  'outlook.com': ['Outlook', 'smtp-mail.outlook.com'], 'hotmail.com': ['Outlook', 'smtp-mail.outlook.com'],
  'live.com': ['Outlook', 'smtp-mail.outlook.com'], 'msn.com': ['Outlook', 'smtp-mail.outlook.com'],
  'yahoo.com': ['Yahoo', 'smtp.mail.yahoo.com'], 'ymail.com': ['Yahoo', 'smtp.mail.yahoo.com'],
}
const domain = computed(() => form.mailFrom.trim().toLowerCase().split('@')[1] ?? '')
const provider = computed(() => PROVIDERS[domain.value] ?? null)
const emailGiven = computed(() => form.mailFrom.trim().length > 0)
const needsServer = computed(() => emailGiven.value && (otherProvider.value || (!provider.value && domain.value.includes('.'))))

const required = computed(() => !status.value?.configured)
const typedKey = computed(() => form.key.trim())
// "Save and play" stays disabled until the typed key passed "Test key" (or a saved key is kept)
const keyReady = computed(() => typedKey.value
  ? keyCheck.value.state === 'ok' && keyCheck.value.for === typedKey.value
  : !!status.value?.configured)

async function load() {
  loadError.value = ''
  try {
    const s = await $fetch<Status>('/api/setup/status')
    status.value = s
    Object.assign(form, {
      key: '', model: s.model || 'gpt-4o-mini', mailFrom: s.mailFrom ?? '', mailPassword: '',
      mailHost: s.mailHost ?? '', mailPort: s.mailPort ?? '',
    })
    otherProvider.value = !!s.mailHost
    keyCheck.value = { state: 'idle', message: '' }
    mailCheck.value = { state: 'idle', message: '' }
  }
  catch (err) {
    loadError.value = errorMessage(err, 'Could not load the settings.')
  }
}
watch(() => setup.open.value, (isOpen) => { if (isOpen) load() }, { immediate: true })
watch(typedKey, () => { if (keyCheck.value.for !== typedKey.value) keyCheck.value = { state: 'idle', message: '' } })

async function testKey() {
  keyCheck.value = { state: 'testing', message: 'Asking OpenAI…' }
  try {
    const r = await $fetch<{ ok: boolean, message: string }>('/api/setup/test-key', {
      method: 'POST', body: { key: typedKey.value || null, model: form.model },
    })
    keyCheck.value = { state: r.ok ? 'ok' : 'fail', message: r.message, for: typedKey.value }
  }
  catch (err) {
    keyCheck.value = { state: 'fail', message: errorMessage(err) }
  }
}

async function testEmail() {
  mailCheck.value = { state: 'testing', message: 'Sending a test email…' }
  try {
    const r = await $fetch<{ ok: boolean, message: string }>('/api/setup/test-email', {
      method: 'POST',
      body: {
        mail_from: form.mailFrom, mail_password: form.mailPassword || null,
        mail_host: needsServer.value ? form.mailHost : null, mail_port: needsServer.value ? form.mailPort : null,
      },
    })
    mailCheck.value = { state: r.ok ? 'ok' : 'fail', message: r.message }
  }
  catch (err) {
    mailCheck.value = { state: 'fail', message: errorMessage(err) }
  }
}

async function save(skipEmail: boolean) {
  saving.value = true
  try {
    const noEmail = skipEmail || !emailGiven.value
    await $fetch('/api/setup/save', {
      method: 'POST',
      body: {
        key: typedKey.value || null,
        model: form.model,
        skip_email: noEmail,
        ...(noEmail
          ? {}
          : {
              mail_from: form.mailFrom,
              mail_password: form.mailPassword || null,
              mail_host: needsServer.value ? form.mailHost : '',
              mail_port: needsServer.value ? form.mailPort : '',
            }),
      },
    })
    form.key = ''
    await setup.refresh()
    setup.close()
    toast.success(noEmail ? 'Saved. Password reset stays off until you add an email.' : 'Settings saved.')
  }
  catch (err) {
    toast.error(errorMessage(err, 'Could not save the settings.'))
  }
  finally {
    saving.value = false
  }
}

function onKey(e: KeyboardEvent) { if (e.key === 'Escape') setup.close() }
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="setup.open.value" class="fixed inset-0 z-[60] grid place-items-center overflow-y-auto bg-ink-950/85 p-4 backdrop-blur-sm" @click.self="setup.close()">
        <div class="modal-card card glass-edge relative my-6 w-full max-w-xl p-6 sm:p-8" role="dialog" aria-modal="true" aria-labelledby="setup-title">
          <button v-if="!required" class="absolute top-4 right-4 text-ink-300 hover:text-ink-100" aria-label="Close" @click="setup.close()">
            <X class="size-5" />
          </button>

          <div class="flex items-center gap-3">
            <span class="grid size-11 place-items-center rounded-xl bg-neon/15 text-neon"><Settings class="size-6" /></span>
            <div>
              <h2 id="setup-title" class="font-display text-2xl font-bold">{{ required ? 'Before you play' : 'Settings' }}</h2>
              <p class="text-sm text-ink-300">Saved only on this computer, in your own settings file.</p>
            </div>
          </div>

          <p v-if="setup.reason.value" class="mt-5 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-sm text-rose-200" role="alert">
            {{ setup.reason.value }}
          </p>
          <p v-if="loadError" class="mt-5 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-sm text-rose-200">{{ loadError }}</p>

          <!-- OpenAI key -->
          <section class="mt-6 space-y-3">
            <div class="flex items-center justify-between">
              <label class="label !mb-0 flex items-center gap-2 !text-base !text-ink-100" for="setup-key"><KeyRound class="size-4 text-neon" /> OpenAI API key <span class="text-xs text-rose-300">required</span></label>
              <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener" class="link inline-flex items-center gap-1 text-sm">Where do I get a key? <ExternalLink class="size-3.5" /></a>
            </div>
            <div class="flex gap-2">
              <div class="relative flex-1">
                <input
                  id="setup-key" v-model="form.key" :type="showKey ? 'text' : 'password'" class="field pr-11 font-mono"
                  autocomplete="off" spellcheck="false"
                  :placeholder="status?.keyHint ? `Saved key ${status.keyHint} (paste a new one to replace it)` : 'sk-…'"
                >
                <button type="button" class="absolute top-1/2 right-3 -translate-y-1/2 text-ink-300 hover:text-ink-100" :aria-label="showKey ? 'Hide key' : 'Show key'" @click="showKey = !showKey">
                  <EyeOff v-if="showKey" class="size-4" /><Eye v-else class="size-4" />
                </button>
              </div>
              <button type="button" class="btn-ghost shrink-0" :disabled="keyCheck.state === 'testing' || (!typedKey && !status?.configured)" @click="testKey">
                <LoaderCircle v-if="keyCheck.state === 'testing'" class="size-4 animate-spin" /> Test key
              </button>
            </div>
            <p v-if="keyCheck.message" class="flex items-start gap-1.5 text-sm" :class="keyCheck.state === 'ok' ? 'text-emerald-300' : keyCheck.state === 'fail' ? 'text-rose-300' : 'text-ink-300'">
              <CheckCircle2 v-if="keyCheck.state === 'ok'" class="mt-0.5 size-4 shrink-0" /><XCircle v-else-if="keyCheck.state === 'fail'" class="mt-0.5 size-4 shrink-0" />
              {{ keyCheck.message }}
            </p>
            <p class="text-xs text-ink-300/80">
              The AI host uses your own key, so OpenAI charges your account (a game costs a fraction of a cent with the default model).
            </p>
            <button type="button" class="inline-flex items-center gap-1 text-sm text-ink-300 hover:text-ink-100" @click="showAdvanced = !showAdvanced">
              <ChevronDown class="size-4 transition" :class="{ 'rotate-180': showAdvanced }" /> Advanced
            </button>
            <div v-if="showAdvanced">
              <label class="label" for="setup-model">Model</label>
              <input id="setup-model" v-model="form.model" class="field font-mono" placeholder="gpt-4o-mini">
            </div>
          </section>

          <!-- Optional email -->
          <section class="mt-7 space-y-3 border-t border-white/10 pt-6">
            <p class="flex items-center gap-2 font-semibold"><Mail class="size-4 text-plasma" /> Email for password reset <span class="text-xs font-normal text-ink-300">optional</span></p>
            <p class="text-xs text-ink-300">
              Without an email, a forgotten password can't be recovered.
            </p>
            <div>
              <label class="label" for="setup-mail">Email address (reset emails are sent from it)</label>
              <input id="setup-mail" v-model="form.mailFrom" class="field" type="email" autocomplete="email" placeholder="you@gmail.com">
              <p v-if="provider && !otherProvider" class="mt-1 text-xs text-emerald-300">{{ provider[0] }} detected ({{ provider[1] }})</p>
            </div>
            <div v-if="emailGiven">
              <label class="label" for="setup-mailpw">Email app password</label>
              <input
                id="setup-mailpw" v-model="form.mailPassword" class="field font-mono" type="password" autocomplete="new-password"
                :placeholder="status?.mailPasswordSaved ? 'Saved (type a new one to replace it)' : 'App password'"
              >
              <p class="mt-1 text-xs leading-relaxed text-ink-300">
                Only needed if you want <b>Forgot password</b> to work. This is an <b>app password</b>, not your normal email password.
                Gmail: Google Account → Security → 2-Step Verification → App passwords. Outlook and Yahoo have the same in their security settings.
              </p>
            </div>
            <div v-if="emailGiven">
              <button type="button" class="link text-sm" @click="otherProvider = !otherProvider">
                {{ otherProvider ? 'Use the detected server' : 'Other provider' }}
              </button>
              <div v-if="needsServer" class="mt-2 grid grid-cols-[1fr_7rem] gap-2">
                <div><label class="label" for="setup-host">Mail server (SMTP)</label><input id="setup-host" v-model="form.mailHost" class="field" placeholder="smtp.example.com"></div>
                <div><label class="label" for="setup-port">Port</label><input id="setup-port" v-model="form.mailPort" class="field" inputmode="numeric" placeholder="587"></div>
              </div>
            </div>
            <div v-if="emailGiven" class="flex flex-wrap items-center gap-3">
              <button type="button" class="btn-ghost" :disabled="mailCheck.state === 'testing'" @click="testEmail">
                <LoaderCircle v-if="mailCheck.state === 'testing'" class="size-4 animate-spin" /> Test email
              </button>
              <p v-if="mailCheck.message" class="flex-1 text-sm" :class="mailCheck.state === 'ok' ? 'text-emerald-300' : mailCheck.state === 'fail' ? 'text-rose-300' : 'text-ink-300'">{{ mailCheck.message }}</p>
            </div>
          </section>

          <div class="mt-8 flex flex-wrap items-center justify-end gap-3">
            <p v-if="typedKey && !keyReady" class="mr-auto text-xs text-ink-300">Press <b>Test key</b> first.</p>
            <button type="button" class="btn-ghost" :disabled="!keyReady || saving" @click="save(true)">Skip email</button>
            <button type="button" class="btn-primary px-6" :disabled="!keyReady || saving" @click="save(false)">
              <LoaderCircle v-if="saving" class="size-4 animate-spin" /> Save and play
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
