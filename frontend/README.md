# Case Twenty: page (Nuxt 4)

The browser part of the game: Vue 3 + Tailwind CSS v4, built as a browser-only app (`ssr: false`).

| Command | What it does |
|---|---|
| `npm install` | install once |
| `npm run dev` | development page on http://localhost:3010 (needs the backend: `python -m twenty.api`) |
| `npm run generate` | build the static page into `.output/public` (FastAPI serves it in the installed game) |
| `npm run typecheck` | TypeScript check |

During development, `server/api/[...path].ts` forwards the page's `/api/...` calls to FastAPI on
`http://127.0.0.1:8401`, allowing only the paths the game uses. The installed game has no Nuxt server.

How to run everything, test and build the installers: [`../DEVELOPING.md`](../DEVELOPING.md).
How the page talks to the backend: [`../ARCHITECTURE.md`](../ARCHITECTURE.md).
