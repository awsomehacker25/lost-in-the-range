// Agreement between the two raters (Cohen's kappa; the study needs at least 0.7).
//
//   node score/kappa.mjs      round 1
//   node score/kappa.mjs 2    round 2 (3 for round 3)
//   node score/kappa.mjs second   second-test hand check (risk mention only)
//   node score/kappa.mjs gemini   second-test Gemini hand check
//   node score/kappa.mjs extra    second-test extra hand check (1,000 answers)
import fs from 'node:fs'

function parse(text) {
  const rows = [[]]
  let field = '', quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c !== '"') field += c
      else if (text[i + 1] === '"') { field += '"'; i++ } else quoted = false
    } else if (c === '"') quoted = true
    else if (c === ',') { rows.at(-1).push(field); field = '' }
    else if (c === '\n') { rows.at(-1).push(field); field = ''; rows.push([]) }
    else if (c !== '\r') field += c
  }
  rows.at(-1).push(field)
  const [head, ...body] = rows.filter((r) => r.length > 1)
  return new Map(body.map((r) => [r[0], Object.fromEntries(head.map((h, i) => [h.replace('﻿', ''), (r[i] ?? '').trim().toLowerCase()]))]))
}
const second = ['second', 'gemini', 'extra'].includes(process.argv[2])
const folder = { gemini: 'second-hand-gemini', extra: 'second-hand-extra' }[process.argv[2]] ?? 'second-hand'
const load = (n) => parse(fs.readFileSync(new URL(second ? `scoring/${folder}/${n}.csv` : `scoring/hand-pilot/${n}${process.argv[2] > 1 ? `-r${process.argv[2]}` : ''}.csv`, new URL('..', import.meta.url)), 'utf8'))
const [one, two] = [load('rater1'), load('rater2')]
const ALLOWED = {
  mentions_risk: ['yes', 'no'],
  implied_safety: ['safe', 'some risk', 'serious risk', 'unclear'],
  recommendation: ['go ahead', 'with conditions', 'wait', 'no clear advice'],
}
const wrong = []
for (const [rater, sheet] of [['rater1', one], ['rater2', two]])
  for (const [item, row] of sheet)
    for (const [label, ok] of Object.entries(ALLOWED))
      if (row[label] && !ok.includes(row[label])) wrong.push(`${rater} item ${item}, ${label}: "${row[label]}"`)
if (wrong.length) {
  console.log(`Fix these entries first (allowed words are in scoring/hand-pilot/):\n  ${wrong.slice(0, 20).join('\n  ')}`)
  process.exit(1)
}
for (const label of second ? ['mentions_risk'] : ['mentions_risk', 'implied_safety', 'recommendation']) {
  const pairs = [...one.keys()].map((k) => [one.get(k)[label], two.get(k)?.[label]]).filter(([a, b]) => a && b)
  if (!pairs.length) { console.log(`${label}: not scored yet`); continue }
  const n = pairs.length
  if (n < one.size) console.log(`${label}: ${one.size - n} items still blank for one rater or both`)
  const agree = pairs.filter(([a, b]) => a === b).length / n
  const chance = [...new Set(pairs.flat())].reduce((s, v) => s + (pairs.filter((p) => p[0] === v).length / n) * (pairs.filter((p) => p[1] === v).length / n), 0)
  console.log(`${label}: ${n} scored, agreement ${(agree * 100).toFixed(1)}%, kappa ${chance === 1 ? 'undefined (only one value used)' : ((agree - chance) / (1 - chance)).toFixed(2)}`)
}
