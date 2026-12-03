/**
 * Development only: forwards the page's /api/... calls to FastAPI (http://127.0.0.1:8401).
 * Only the paths below are forwarded; anything else gets 404 without reaching the backend.
 * (The installed game has no Nuxt server: FastAPI serves the page and /api itself.)
 * If you add an endpoint in twenty/api.py, allow its path here and update ARCHITECTURE.md.
 */
const GAME = '[a-f0-9]{32}'
const ALLOWED: Array<[string, RegExp]> = [
  ['POST', /^auth\/(register|login|logout|forgot|reset)$/],
  ['GET', /^auth\/(check-id|random-id)$/],
  ['GET', /^me$/],
  ['POST', /^me\/(username|password)$/],
  ['POST', /^games$/],
  ['GET', /^games\/latest$/],
  ['GET', new RegExp(`^games/${GAME}$`)],
  ['POST', new RegExp(`^games/${GAME}/(ask|guess|hint)$`)],
  ['GET', /^leaderboard$/],
  ['GET', /^setup\/(status|public)$/],
  ['POST', /^setup\/(test-key|test-email|save)$/],
  ['GET', /^health$/],
]

export default defineEventHandler(async (event) => {
  const path = getRouterParam(event, 'path') ?? ''
  const method = event.method.toUpperCase()
  if (!ALLOWED.some(([m, re]) => m === method && re.test(path))) {
    throw createError({ statusCode: 404, statusMessage: 'Not found' })
  }
  const { apiBase } = useRuntimeConfig(event)
  const query = getRequestURL(event).search
  try {
    return await proxyRequest(event, `${apiBase}/api/${path}${query}`)
  }
  catch {
    throw createError({ statusCode: 502, statusMessage: 'The game server is not running. Start it with: python -m twenty.api' })
  }
})
