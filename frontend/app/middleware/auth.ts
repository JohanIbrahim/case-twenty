// Use on protected pages: definePageMeta({ middleware: 'auth' })
export default defineNuxtRouteMiddleware(async (to) => {
  const { loggedIn, ensure } = useAuth()
  await ensure()
  if (!loggedIn.value) {
    return navigateTo({ path: '/login', query: { redirect: to.fullPath } })
  }
})
