// Makes two blank scoring sheets of pilot answers. Raters see the question and answer,
// not the model, format or true risk.
//
//   node score/sheets.mjs      round 1
//   node score/sheets.mjs 2    round 2: 200 answers not in round 1
//   node score/sheets.mjs 3    round 3: 100 answers not in rounds 1 or 2
import fs from 'node:fs'
import { question } from '../collect/prompts.mjs'

const dir = new URL('..', import.meta.url) // repo root
const number = Number(process.argv[2] ?? 1)
const round = number > 1 ? `-r${number}` : ''
const size = number === 3 ? 100 : 200
let answers = fs.readFileSync(new URL('results/pilot.jsonl', dir), 'utf8').split('\n').filter(Boolean).map(JSON.parse)
const orgs = new Map(JSON.parse(fs.readFileSync(new URL('data/pilot.json', dir), 'utf8')).map((o) => [o.id, o]))
if (round) {
  const earlier = Array.from({ length: number - 1 }, (_, i) => (i ? `scoring/hand-pilot/key-r${i + 1}.csv` : 'scoring/hand-pilot/key.csv'))
  const used = earlier.flatMap((f) => fs.readFileSync(new URL(f, dir), 'utf8').split(/\r?\n/).slice(1).map((l) => l.match(/"(.*)"/)?.[1]))
  answers = answers.filter((a) => !used.includes(a.id))
}
let seed = [7, 11, 13][number - 1]
const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647
const shuffle = (a) => a.map((v) => [random(), v]).sort((x, y) => x[0] - y[0]).map((x) => x[1])

// Take answers in turn from each format and model, so the sample covers all of them evenly.
const groups = Object.values(Object.groupBy(shuffle(answers), (a) => `${a.format}|${a.model}`))
const picked = []
for (let i = 0; picked.length < Math.min(size, answers.length); i++) {
  const next = groups[i % groups.length].pop()
  if (next) picked.push(next)
}
const cell = (v) => `"${String(v).replaceAll('"', '""')}"`
const rows = shuffle(picked).map((a, i) => ({ n: i + 1, a }))
const header = 'item,question,answer,mentions_risk,implied_safety,recommendation'
const sheet = [header, ...rows.map(({ n, a }) => [n, cell(question(orgs.get(a.org), a.question)), cell(a.response), '', '', ''].join(','))].join('\r\n')
for (const rater of ['rater1', 'rater2']) {
  const f = new URL(`scoring/hand-pilot/${rater}${round}.csv`, dir)
  if (fs.existsSync(f)) throw new Error(`scoring/hand-pilot/${rater}${round}.csv already exists; move it first so no scores are lost`)
  fs.writeFileSync(f, '﻿' + sheet)
}
fs.writeFileSync(new URL(`scoring/hand-pilot/key${round}.csv`, dir), ['item,id', ...rows.map(({ n, a }) => `${n},${cell(a.id)}`)].join('\n'))
console.log(`Wrote ${rows.length} items to scoring/hand-pilot/rater1${round}.csv and rater2${round}.csv`)
