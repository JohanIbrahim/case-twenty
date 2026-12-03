import type { GameView } from '#shared/types/game'

export const MIN_LEN = 2
export const MAX_LEN = 200
export const HINT_AFTER = 10

export type MoveKind = 'ask' | 'guess' | 'hint'

/**
 * Game state for the arena page. Calls FastAPI's /api/games/* (which checks the game is yours,
 * runs the move through the LangGraph game and saves it).
 */
export function useGame() {
  const game = useState<GameView | null>('game', () => null)
  const pending = useState<MoveKind | 'start' | 'load' | null>('game-pending', () => null)
  const toast = useToast()
  const setup = useSetup()

  const remaining = computed(() => (game.value ? game.value.max - game.value.used : 0))
  const isOver = computed(() => game.value?.status === 'won' || game.value?.status === 'lost')
  const hintUsed = computed(() => !!game.value?.history.some(h => h.who === 'host' && h.text.startsWith('Hint:')))
  const hintProgress = computed(() => Math.min(1, (game.value?.used ?? 0) / HINT_AFTER))

  async function run(kind: typeof pending.value, call: () => Promise<GameView | null>) {
    if (pending.value) return false
    pending.value = kind
    try {
      const view = await call()
      game.value = view
      return true
    }
    catch (err) {
      const code = errorCode(err)
      if (code === 'key_rejected' || code === 'setup_needed') {
        // OpenAI refused the key (wrong, revoked, no credit): explain and reopen Settings
        setup.openSettings(errorMessage(err))
      }
      else {
        // 409 = BadMove from the Python rules (game over, hint locked, ...), 503 offline, ...
        toast.error(errorMessage(err, 'That move was not accepted.'))
      }
      return false
    }
    finally {
      pending.value = null
    }
  }

  const loadCurrent = () => run('load', () => $fetch<GameView | null>('/api/games/latest'))
  const start = () => run('start', () => $fetch<GameView>('/api/games', { method: 'POST' }))

  function validText(text: string) {
    const t = text.trim()
    if (t.length < MIN_LEN || t.length > MAX_LEN) {
      toast.error(`Type between ${MIN_LEN} and ${MAX_LEN} characters.`)
      return null
    }
    return t
  }

  function move(kind: 'ask' | 'guess', text: string) {
    const t = validText(text)
    if (!t || !game.value) return Promise.resolve(false)
    const id = game.value.id
    return run(kind, () => $fetch<GameView>(`/api/games/${id}/${kind}`, { method: 'POST', body: { text: t } }))
  }

  const ask = (text: string) => move('ask', text)
  const guess = (text: string) => move('guess', text)
  function hint() {
    if (!game.value) return Promise.resolve(false)
    const id = game.value.id
    return run('hint', () => $fetch<GameView>(`/api/games/${id}/hint`, { method: 'POST' }))
  }

  return { game, pending, remaining, isOver, hintUsed, hintProgress, loadCurrent, start, ask, guess, hint }
}
