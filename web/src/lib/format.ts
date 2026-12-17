export const RANGES = [7, 30, 90] as const
export const DEFAULT_DAYS = 30
export const WEEKDAYS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb']
/** Chart colors from the design system. Canvas libraries need concrete values. */
export const COLORS = {
  ink: '#241f1a',
  orange: '#ff4b1f',
  orangeSoft: '#ff8a4d',
  orangeDeep: '#b8330f',
  sandDeep: '#ddd2b4',
  khaki: '#8c7d5f',
} as const
export const PALETTE = [COLORS.orangeDeep, COLORS.ink, COLORS.orangeSoft, COLORS.khaki, COLORS.orange]

export interface Delta { text: string; direction: 'up' | 'down' | 'flat' }

export function initialDays(): number {
  const value = Number(new URLSearchParams(location.search).get('days'))
  return (RANGES as readonly number[]).includes(value) ? value : DEFAULT_DAYS
}

export function fmt(value: number): string {
  return Number(value).toLocaleString('pt-BR')
}

/** Format a decimal with two digits, using the pt-BR comma. */
export function fmt2(value: number): string {
  return Number(value).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

export function change(current: number, previous: number): Delta | null {
  if (previous === 0) {
    return current > 0 ? { text: 'novo', direction: 'up' } : null
  }
  const pct = Math.round(((current - previous) / previous) * 100)
  if (pct === 0) {
    return { text: 'sem mudança', direction: 'flat' }
  }
  return { text: `${pct > 0 ? '+' : ''}${pct}% vs anterior`, direction: pct > 0 ? 'up' : 'down' }
}

export function isoDay(ms: number): string {
  return new Date(ms).toISOString().slice(0, 10)
}

export function memberHref(userId: string, days: number): string {
  return `/member?id=${encodeURIComponent(userId)}&days=${days}`
}

/** Blend two hex colors. t = 0 gives a, t = 1 gives b. */
export function mixHex(a: string, b: string, t: number): string {
  const parse = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
  const [ar, ag, ab] = parse(a)
  const [br, bg, bb] = parse(b)
  const channel = (x: number, y: number) =>
    Math.round(x + (y - x) * t).toString(16).padStart(2, '0')
  return `#${channel(ar, br)}${channel(ag, bg)}${channel(ab, bb)}`
}
