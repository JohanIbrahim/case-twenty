import type { HistoryLine } from '#shared/types/game'

export type Answer = 'yes' | 'no' | 'sometimes' | 'unsure' | 'unclear'
const ANSWERS = new Set<string>(['yes', 'no', 'sometimes', 'unsure', 'unclear'])

export type ChatItem =
  | { kind: 'question', text: string, n: number }
  | { kind: 'guess', text: string, n: number }
  | { kind: 'answer', text: Answer }
  | { kind: 'hint', text: string }
  | { kind: 'win' | 'wrong' | 'lost' | 'host', text: string }

/** Turn the backend's flat {who, text} log into typed chat items */
export function parseHistory(history: HistoryLine[]): ChatItem[] {
  let n = 0
  const items = history.map((line): ChatItem => {
    const t = line.text.trim()
    if (line.who === 'you') {
      n++
      const g = /^Is it (.+)\?$/.exec(t)
      return g ? { kind: 'guess', text: g[1]!, n } : { kind: 'question', text: t, n }
    }
    const lower = t.toLowerCase()
    if (ANSWERS.has(lower)) return { kind: 'answer', text: lower as Answer }
    if (t.startsWith('Hint:')) { n++; return { kind: 'hint', text: t.slice(5).trim() } }
    if (lower.startsWith('congratulations')) return { kind: 'win', text: t }
    if (lower.startsWith('out of questions')) return { kind: 'lost', text: t }
    if (lower.startsWith('nope') || lower.startsWith('no, that')) return { kind: 'wrong', text: t }
    return { kind: 'host', text: t }
  })
  // "Is it alive?" asked as a question gets a yes/no answer, so it is a question, not a guess
  return items.map((item, i) => (item.kind === 'guess' && items[i + 1]?.kind === 'answer')
    ? { ...item, kind: 'question', text: `Is it ${item.text}?` }
    : item)
}

export interface Clues {
  byAnswer: Record<'yes' | 'sometimes' | 'no' | 'unsure', string[]>
  wrongGuesses: string[]
  hint: string | null
}

/** Group what the player has learned so far, for the clue board */
export function collectClues(items: ChatItem[]): Clues {
  const clues: Clues = { byAnswer: { yes: [], sometimes: [], no: [], unsure: [] }, wrongGuesses: [], hint: null }
  items.forEach((item, i) => {
    const next = items[i + 1]
    if (item.kind === 'question' && next?.kind === 'answer') {
      const key = next.text === 'unclear' ? 'unsure' : next.text
      clues.byAnswer[key].push(item.text)
    }
    if (item.kind === 'guess' && next?.kind === 'wrong') clues.wrongGuesses.push(item.text)
    if (item.kind === 'hint') clues.hint = item.text
  })
  return clues
}

/** Starter questions; the category-specific ones help narrow things down fast */
const GENERAL = [
  'Is it bigger than a person?',
  'Can you hold it in one hand?',
  'Is it found indoors?',
  'Is it made by people?',
  'Do most people have one at home?',
  'Is it usually one colour?',
  'Does it make a sound?',
  'Is it older than 100 years?',
]
const BY_CATEGORY: Record<string, string[]> = {
  animal: ['Does it have four legs?', 'Can it fly?', 'Can it swim?', 'Is it a common pet?', 'Does it eat meat?', 'Does it have fur?', 'Is it dangerous?'],
  plant: ['Does it have flowers?', 'Is it taller than a person?', 'Can you eat it?', 'Does it smell nice?', 'Does it grow in a garden?'],
  food: ['Is it a fruit?', 'Is it sweet?', 'Do you peel it?', 'Is it yellow?', 'Does it grow on a tree?', 'Is it eaten raw?'],
  vehicle: ['Does it have an engine?', 'Can it fly?', 'Does it have two wheels?', 'Can it carry many people?', 'Does it move on roads?'],
  electronic: ['Does it have a screen?', 'Can you carry it around?', 'Does it run on a battery?', 'Can it make calls?', 'Is it in the living room?'],
  object: ['Is it used every day?', 'Is it made of paper?', 'Does it have a handle?', 'Does it tell you something?', 'Do you carry it outside?'],
  furniture: ['Do you sit on it?', 'Does it have legs?', 'Is it made of wood?', 'Is it found in an office?'],
}

export function questionIdeas(category: string, asked: string[]): string[] {
  const done = new Set(asked.map(a => a.toLowerCase().trim()))
  return [...(BY_CATEGORY[category] ?? []), ...GENERAL].filter(q => !done.has(q.toLowerCase()))
}
