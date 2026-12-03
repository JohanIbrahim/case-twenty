/** Category & secret icons (the secret's icon is only used after the game ends) */
export const CATEGORY_ICONS: Record<string, string> = {
  animal: '🐾', plant: '🌿', food: '🍌', vehicle: '🚲', electronic: '📱', object: '☂️', furniture: '🪑', place: '🏛️',
}
// What the silhouette on the mystery card looks like for each category
export const CATEGORY_SILHOUETTES: Record<string, string> = {
  animal: '🐘', plant: '🌳', food: '🍎', vehicle: '🚗', electronic: '💻', object: '📦', furniture: '🛋️', place: '🏛️',
}
export const SECRET_ICONS: Record<string, string> = {
  elephant: '🐘', cat: '🐈', dog: '🐕', fish: '🐟', eagle: '🦅', snake: '🐍', butterfly: '🦋',
  tree: '🌳', rose: '🌹', banana: '🍌', car: '🚗', aeroplane: '✈️', bicycle: '🚲',
  smartphone: '📱', laptop: '💻', television: '📺', umbrella: '☂️', chair: '🪑', book: '📖', clock: '⏰',
}
export const categoryIcon = (c: string) => CATEGORY_ICONS[c] ?? '❓'
export const categorySilhouette = (c: string) => CATEGORY_SILHOUETTES[c] ?? '❓'
export const secretIcon = (s: string | null | undefined) => (s && SECRET_ICONS[s.toLowerCase()]) || '🔍'
