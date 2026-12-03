export type GameStatus = 'playing' | 'won' | 'lost'

export interface HistoryLine {
  who: 'you' | 'host'
  text: string
}

/** Shape returned by FastAPI `Store.view()` */
export interface GameView {
  id: string
  category: string
  history: HistoryLine[]
  used: number
  max: number
  status: GameStatus
  hint_ready: boolean
  answer: string | null
}

export interface LeaderboardRow {
  rank: number
  userId: string
  username: string
  inGameId: string
  played: number
  wins: number
  losses: number
  winRate: number
  avgQuestions: number | null
  bestScore: number | null
}

export interface GamePoints { base: number, streakBonus: number, total: number }

export interface PlayerStats {
  played: number
  wins: number
  losses: number
  winRate: number
  avgQuestions: number | null
  bestScore: number | null
  streak: number
  bestStreak: number
  points: number
  title: string
  rank: number | null
  totalPlayers: number
}

export interface RecentGame {
  apiGameId: string
  category: string
  status: GameStatus
  used: number
  answer: string | null
  hintUsed: boolean
  finishedAt: string | null
  points: GamePoints
}

/** GET /api/me */
export interface Profile {
  user: import('./auth').User
  stats: PlayerStats
  recent: RecentGame[]
}
