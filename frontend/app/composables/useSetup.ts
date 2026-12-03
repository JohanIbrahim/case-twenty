/**
 * The first-run settings pop-up (OpenAI key + optional email).
 * It opens by itself when no key is saved, and again whenever OpenAI rejects the key.
 */
export interface PublicSetup { configured: boolean, emailEnabled: boolean }

export function useSetup() {
  const state = useState<PublicSetup | null>('setup-public', () => null)
  const open = useState('setup-open', () => false)
  const reason = useState<string | null>('setup-reason', () => null)

  async function refresh() {
    try {
      state.value = await $fetch<PublicSetup>('/api/setup/public')
    }
    catch {
      state.value = state.value ?? { configured: true, emailEnabled: false } // server down: don't block the page
    }
    if (!state.value.configured) open.value = true
    return state.value
  }

  async function ensure() {
    if (!state.value) await refresh()
  }

  function openSettings(why: string | null = null) {
    reason.value = why
    open.value = true
  }

  function close() {
    if (state.value?.configured) {
      open.value = false
      reason.value = null
    }
  }

  return { state, open, reason, refresh, ensure, openSettings, close }
}
