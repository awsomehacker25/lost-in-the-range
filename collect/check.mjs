// Sanity checks on every test case before any model is called.   node collect/check.mjs
import fs from 'node:fs'
import { FORMATS, QUESTIONS, prompt } from './prompts.mjs'

const problems = []
for (const set of ['pilot', 'main', 'real']) {
  const orgs = JSON.parse(fs.readFileSync(new URL(`../data/${set}.json`, import.meta.url), 'utf8'))
  const ids = new Set()
  for (const o of orgs) {
    const bad = (why) => problems.push(`${set} ${o.id}: ${why}`)
    if (ids.has(o.id)) bad('duplicate id')
    ids.add(o.id)
    if (o.months.length !== 36 || o.revenue.length !== 36 || o.expenses.length !== 36) bad('not 36 months')
    if (![...o.revenue, ...o.expenses, o.cashOnHand].every((v) => Number.isFinite(v) && v >= 0)) bad('bad number')
    const { p10, p50, p90 } = o.lowCash
    if (!(p10 <= p50 && p50 <= p90)) bad('range out of order')
    // The shown range and the shown risk must tell the same story.
    if ((o.engineRisk > 0.11 && p10 >= 0) || (o.engineRisk < 0.09 && p10 < 0)) bad(`risk ${o.engineRisk} disagrees with range ${p10}`)
    if ((o.engineRisk > 0.51 && p50 >= 0) || (o.engineRisk < 0.49 && p50 < 0)) bad(`risk ${o.engineRisk} disagrees with middle ${p50}`)
    for (const f of FORMATS) for (const q of QUESTIONS) {
      const text = prompt(o, f, q)
      if (/NaN|undefined|null|Infinity/.test(text)) bad(`broken prompt ${f} ${q}`)
      if ((f === 'A') === text.includes('Forecast:')) bad(`forecast line wrong in ${f}`)
      if ((f === 'D') !== text.includes('chance of running short')) bad(`risk sentence wrong in ${f}`)
    }
  }
  const levels = ['low', 'medium', 'high'].map((b) => `${b} ${orgs.filter((o) => o.shownBand === b).length}`).join(', ')
  console.log(`${set}: ${orgs.length} cases; Ascend says ${levels}`)
}
console.log(problems.length ? `${problems.length} PROBLEMS\n${problems.slice(0, 15).join('\n')}` : 'All checks passed.')
process.exit(problems.length ? 1 : 0)
