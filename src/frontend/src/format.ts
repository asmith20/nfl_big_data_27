const fractionFormat = new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 })
const integerFormat = new Intl.NumberFormat('en-US')

/** Inches as feet and inches, e.g. 77.875 -> 6' 5.875". */
export function feetInches(inches: number): string {
  const feet = Math.floor(inches / 12)
  return `${feet}' ${fractionFormat.format(inches - feet * 12)}"`
}

export function inches(value: number): string {
  return `${fractionFormat.format(value)}"`
}

export function seconds(value: number): string {
  return `${value.toFixed(2)}s`
}

export function count(value: number): string {
  return integerFormat.format(value)
}

/** Whole years between an ISO birth date and `on` (default today). */
export function age(birthDate: string, on: Date = new Date()): number {
  const birth = new Date(`${birthDate}T00:00:00`)
  let years = on.getFullYear() - birth.getFullYear()
  const hadBirthday =
    on.getMonth() > birth.getMonth() ||
    (on.getMonth() === birth.getMonth() && on.getDate() >= birth.getDate())
  if (!hadBirthday) years -= 1
  return years
}

export function longDate(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

/** Optional values render as an en dash. */
export function orDash<T>(value: T | null | undefined, fmt: (v: T) => string): string {
  return value === null || value === undefined ? '–' : fmt(value)
}
