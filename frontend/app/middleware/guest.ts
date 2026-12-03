// Use on login/register pages: logged-in players are sent to the game
export default defineNuxtRouteMiddleware(async () => {
  const { loggedIn, ensure } = useAuth()
  await ensure()
  if (loggedIn.value) return navigateTo('/')
})
