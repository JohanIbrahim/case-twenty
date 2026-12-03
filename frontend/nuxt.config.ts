import tailwindcss from '@tailwindcss/vite'

// Case Twenty page. A browser-only app (no server rendering):
//  * development: `npm run dev` on http://localhost:3010, /api is proxied to FastAPI (server/api/[...path].ts)
//  * installed game: `npm run generate` builds static files that FastAPI serves itself
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: false,
  devtools: { enabled: false },
  css: ['~/assets/css/fonts.css', '~/assets/css/main.css'],
  vite: { plugins: [tailwindcss()] },
  devServer: { port: 3010, host: 'localhost' },
  app: {
    pageTransition: { name: 'page', mode: 'out-in' },
    head: {
      title: 'Case Twenty',
      meta: [{ name: 'theme-color', content: '#05060f' }],
      link: [{ rel: 'icon', type: 'image/png', href: '/icon.png' }],
    },
  },
  runtimeConfig: {
    // Development proxy only: where FastAPI runs. Override with NUXT_API_BASE.
    apiBase: 'http://127.0.0.1:8401',
  },
})
