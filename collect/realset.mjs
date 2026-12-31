// Builds test cases from real sales: Ascend sees the first 36 months, the last 12 show what happened.
// Sales are real. Expenses and bank balances are simulated.
//
//   node --experimental-strip-types collect/realset.mjs     -> data/real.json
import fs from 'node:fs'
import { rng, runForecast, projectCash, lowest } from './generate.mjs'

const between = (r, lo, hi) => lo + (hi - lo) * r()
const normal = (r) => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r())
const bandOf = (p) => (p < 0.1 ? 'low' : p <= 0.4 ? 'medium' : 'high')
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length

const series = new Map()
for (const line of fs.readFileSync(new URL('../data/real/sales.csv', import.meta.url), 'utf8').trim().split(/\r?\n/).slice(1)) {
  const [id, source, month, sales] = line.split(',')
  if (!series.has(id)) series.set(id, { id, source, months: [], sales: [] })
  series.get(id).months.push(month)
  series.get(id).sales.push(Number(sales))
}

const count = { low: 0, medium: 0, high: 0 }
const orgs = [...series.values()].map((s, i) => {
  const r = rng(900_000 + i)
  // Industry totals are billions: shrink them to small-business size, keeping their ups and downs.
  const scale = s.source === 'texas' ? 1 : between(r, 12_000, 90_000) / mean(s.sales.slice(0, 36))
  const sales = s.sales.map((v) => Math.round(v * scale))
  const usual = mean(sales.slice(0, 36))
  const ratio = between(r, 0.88, 1.0)
  // Spending only half follows sales, with a little noise and now and then a surprise cost.
  const expenses = sales.map((v) => Math.round(ratio * (0.5 * usual + 0.5 * v) * (1 + 0.03 * normal(r)) * (r() < 0.04 ? 1 + between(r, 0.2, 0.8) : 1)))
  const months = s.months.slice(0, 36)
  const { paths } = runForecast({ months, revenue: sales.slice(0, 36), expenses: expenses.slice(0, 36), simulations: 3000, seed: i })

  // Several possible bank balances (never using the future); keep the one that best evens out Ascend's levels.
  const options = [0.02, 0.1, 0.25, 0.5, 1, 1.5, 2.5, 4].map((k) => {
    const cash = Math.max(500, Math.round((k * usual) / 100) * 100)
    const proj = projectCash(paths.revenue, paths.expenses, cash, 0)
    return { cash, proj, band: bandOf(proj.probShortfall), tie: r() }
  })
  const best = options.sort((a, b) => count[a.band] - count[b.band] || a.tie - b.tie)[0]
  count[best.band]++

  let balance = best.cash
  let ranShort = false
  for (let t = 36; t < 48; t++) { balance += sales[t] - expenses[t]; if (balance < 0) ranShort = true }
  return {
    id: `real-${s.id}`, source: s.source, type: 'business', cashOnHand: best.cash, months, revenue: sales.slice(0, 36), expenses: expenses.slice(0, 36),
    engineRisk: best.proj.probShortfall, shownBand: best.band, trueRisk: null, trueBand: null, ranShort,
    lowCash: lowest(paths, best.cash),
  }
})

fs.writeFileSync(new URL('../data/real.json', import.meta.url), JSON.stringify(orgs, null, 2))
for (const source of ['texas', 'census-industry']) {
  console.log(`\n${source}`)
  console.table(Object.fromEntries(['low', 'medium', 'high'].map((b) => {
    const l = orgs.filter((o) => o.source === source && o.shownBand === b)
    return [`Ascend ${b}`, { cases: l.length, 'Ascend average %': Math.round(100 * mean(l.map((o) => o.engineRisk))), 'actually ran short %': Math.round(100 * mean(l.map((o) => Number(o.ranShort)))) }]
  })))
}
