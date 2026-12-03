/**
 * Points for one game. Shared by the server (profile totals) and the victory screen.
 *  - Win: 10 points for every move you had left, +10 for the winning move itself
 *  - Streak bonus: +20 for each consecutive win before this one (max +100)
 *  - Loss: 0
 */
export function gamePoints(won: boolean, used: number, max = 20, streakBefore = 0) {
  if (!won) return { base: 0, streakBonus: 0, total: 0 }
  const base = (max - used + 1) * 10
  const streakBonus = Math.min(streakBefore, 5) * 20
  return { base, streakBonus, total: base + streakBonus }
}

export const RANK_TITLES = [
  { min: 0, title: 'Rookie' },
  { min: 300, title: 'Sleuth' },
  { min: 1000, title: 'Inspector' },
  { min: 2500, title: 'Detective' },
  { min: 5000, title: 'Mastermind' },
] as const

export function rankTitle(points: number) {
  return [...RANK_TITLES].reverse().find(r => points >= r.min)!.title
}
