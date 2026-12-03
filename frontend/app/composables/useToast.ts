export type ToastKind = 'error' | 'success' | 'info'
export interface Toast { id: number, kind: ToastKind, message: string }

let nextId = 1

export function useToast() {
  const toasts = useState<Toast[]>('toasts', () => [])

  function dismiss(id: number) {
    toasts.value = toasts.value.filter(t => t.id !== id)
  }
  function push(kind: ToastKind, message: string, ms = 4500) {
    const id = nextId++
    toasts.value = [...toasts.value, { id, kind, message }]
    if (import.meta.client) setTimeout(() => dismiss(id), ms)
  }
  return {
    toasts,
    dismiss,
    error: (m: string) => push('error', m, 6000),
    success: (m: string) => push('success', m),
    info: (m: string) => push('info', m),
  }
}

/** Pull the readable message out of a $fetch error ({ detail, code } from FastAPI) */
export function errorMessage(err: unknown, fallback = 'Something went wrong.'): string {
  const e = err as { data?: { detail?: unknown, statusMessage?: string, message?: string }, statusMessage?: string }
  const detail = e?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return 'Please check what you typed.'
  return e?.data?.statusMessage || e?.statusMessage || fallback
}

/** The machine-readable reason FastAPI attached to an error (e.g. "key_rejected", "reset_off") */
export function errorCode(err: unknown): string | null {
  return (err as { data?: { code?: string | null } })?.data?.code ?? null
}
