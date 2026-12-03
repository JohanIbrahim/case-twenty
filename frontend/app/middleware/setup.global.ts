// Every page: if no OpenAI key is saved yet, the settings pop-up opens before anything else (first run)
export default defineNuxtRouteMiddleware(async () => {
  await useSetup().ensure()
})
