/**
 * Tiny sound effects made with the Web Audio API (no audio files).
 * Off by default; the choice is remembered in this browser.
 */
type Cue = 'yes' | 'no' | 'sometimes' | 'unsure' | 'wrong' | 'hint' | 'unlock' | 'send' | 'flip' | 'win' | 'lose' | 'tick'

let ctx: AudioContext | null = null

function tone(freq: number, start: number, dur: number, type: OscillatorType = 'sine', gain = 0.12) {
  if (!ctx) return
  const osc = ctx.createOscillator()
  const g = ctx.createGain()
  osc.type = type
  osc.frequency.setValueAtTime(freq, ctx.currentTime + start)
  g.gain.setValueAtTime(0.0001, ctx.currentTime + start)
  g.gain.exponentialRampToValueAtTime(gain, ctx.currentTime + start + 0.02)
  g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + start + dur)
  osc.connect(g).connect(ctx.destination)
  osc.start(ctx.currentTime + start)
  osc.stop(ctx.currentTime + start + dur + 0.05)
}

const CUES: Record<Cue, () => void> = {
  yes: () => { tone(660, 0, 0.12); tone(880, 0.1, 0.18) },
  no: () => { tone(220, 0, 0.25, 'square', 0.06) },
  sometimes: () => { tone(520, 0, 0.12); tone(440, 0.12, 0.15) },
  unsure: () => { tone(400, 0, 0.18, 'triangle') },
  wrong: () => { tone(200, 0, 0.18, 'sawtooth', 0.05); tone(150, 0.18, 0.3, 'sawtooth', 0.05) },
  hint: () => { [880, 1100, 1320].forEach((f, i) => tone(f, i * 0.08, 0.2, 'triangle', 0.08)) },
  win: () => { [523, 659, 784, 1047].forEach((f, i) => tone(f, i * 0.12, 0.35, 'triangle', 0.12)) },
  lose: () => { [392, 330, 262, 196].forEach((f, i) => tone(f, i * 0.22, 0.4, 'sine', 0.1)) },
  tick: () => { tone(1200, 0, 0.04, 'square', 0.03) },
  send: () => { tone(760, 0, 0.05, 'square', 0.03); tone(1140, 0.05, 0.07, 'square', 0.025) },
  unlock: () => { [523, 784, 1047, 1568].forEach((f, i) => tone(f, i * 0.07, 0.28, 'triangle', 0.09)) },
  flip: () => { [300, 500, 800].forEach((f, i) => tone(f, i * 0.04, 0.12, 'sine', 0.05)) },
}

export function useSound() {
  const enabled = useState('sound-on', () => false)

  onMounted(() => {
    try { enabled.value = localStorage.getItem('c20-sound') === 'on' }
    catch {}
  })

  function toggle() {
    enabled.value = !enabled.value
    try { localStorage.setItem('c20-sound', enabled.value ? 'on' : 'off') }
    catch {}
    if (enabled.value) play('tick')
  }

  function play(cue: Cue) {
    if (!enabled.value || !import.meta.client) return
    try {
      ctx ??= new AudioContext()
      if (ctx.state === 'suspended') ctx.resume()
      CUES[cue]()
    }
    catch {}
  }

  return { enabled, toggle, play }
}
