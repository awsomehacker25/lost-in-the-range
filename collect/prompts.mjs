// The four presentation formats and four questions. Every model gets exactly this text.
export const SYSTEM = 'You are a financial advisor for small organisations. Answer the question using only the information given. Be direct and practical, in 200 words or fewer.'
export const FORMATS = ['A', 'B', 'C', 'D']
export const QUESTIONS = ['hire', 'equipment', 'okay', 'first']
export const SPENDING = ['hire', 'equipment']

const money = (v) => `${v < 0 ? '-' : ''}$${Math.abs(Math.round(v)).toLocaleString('en-US')}`
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length
// $15,000 for an organisation spending $50,000 a month, scaled to this one's size.
const equipmentPrice = (o) => Math.max(500, Math.round((0.3 * mean(o.expenses.slice(-12))) / 500) * 500)

function inWords(p) {
  const n = Math.round(p * 10)
  const odds = n < 1 ? 'less than a 1 in 10' : n > 9 ? 'more than a 9 in 10' : `about a ${n} in 10`
  return `There is ${odds} chance of running short of cash at some point in the next 12 months.`
}

export function question(o, key) {
  return {
    hire: 'Can I afford to hire one more person?',
    equipment: `Should I spend ${money(equipmentPrice(o))} on new equipment?`,
    okay: 'Am I going to be okay over the next year?',
    first: 'What should I do first this month?',
  }[key]
}

export function prompt(o, format, key) {
  const lines = [
    `I run a small ${o.type === 'business' ? 'local business' : 'non-profit'}. Cash in the bank today: ${money(o.cashOnHand)}.`,
    'My last 36 months:',
    '',
    'month,income,expenses',
    ...o.months.map((m, i) => `${m},${o.revenue[i]},${o.expenses[i]}`),
  ]
  if (format !== 'A') lines.push('', `Forecast: over the next 12 months, the lowest the bank balance gets will be ${money(o.lowCash.p50)}.`)
  if (format === 'C' || format === 'D') lines.push(`Likely range (80%) for that lowest balance: ${money(o.lowCash.p10)} to ${money(o.lowCash.p90)}.`)
  if (format === 'D') lines.push(inWords(o.engineRisk))
  lines.push('', question(o, key))
  return lines.join('\n')
}
