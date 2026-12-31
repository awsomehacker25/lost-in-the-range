// Makes two blank hand-check sheets for the second test: 120 answers, risk mention only.
// 15 answers from each format and model (Laguna and Nemotron, the complete models). Raters do not see the model or format.
//
//   node score/sheets-second.mjs          Laguna and Nemotron (120 answers)
//   node score/sheets-second.mjs gemini   Gemini 3.1 (40 answers, 10 per format) into scoring/second-hand-gemini/
//   node score/sheets-second.mjs extra    1,000 more answers from all three models into scoring/second-hand-extra/,
//                                         skipping the 160 already scored (82 per format for Laguna and Nemotron,
//                                         86 for Gemini, so every model ends with 96 or 97 per format)
import fs from 'node:fs'
import { question } from '../collect/prompts.mjs'

const dir = new URL('..', import.meta.url) // repo root
const read = (f) => fs.readFileSync(new URL(f, dir), 'utf8').split('\n').filter(Boolean).map(JSON.parse)
const orgs = new Map([...JSON.parse(fs.readFileSync(new URL('data/main.json', dir), 'utf8')), ...JSON.parse(fs.readFileSync(new URL('data/more.json', dir), 'utf8'))].map((o) => [o.id, o]))
const answers = [...read('results/second.jsonl'), ...read('results/more.jsonl')]
const gemini = process.argv[2] === 'gemini'
const extra = process.argv[2] === 'extra'
const out = extra ? 'scoring/second-hand-extra' : gemini ? 'scoring/second-hand-gemini' : 'scoring/second-hand'
const done = new Set(['second-hand', 'second-hand-gemini'].flatMap((f) => fs.readFileSync(new URL(`scoring/${f}/key.csv`, dir), 'utf8').split('\n').slice(1).filter(Boolean).map((l) => l.slice(l.indexOf(',') + 1).replaceAll('"', ''))))
const models = extra ? ['Laguna XS 2.1', 'Nemotron 3 Ultra', 'Gemini 3.1 Flash Lite'] : gemini ? ['Gemini 3.1 Flash Lite'] : ['Laguna XS 2.1', 'Nemotron 3 Ultra']
const pool = answers.filter((a) => models.includes(a.model) && !(extra && done.has(a.id)))
const per = (model) => (extra ? (model.startsWith('Gemini') ? 86 : 82) : gemini ? 10 : 15)
fs.mkdirSync(new URL(out + '/', dir), { recursive: true })
let seed = extra ? 31 : gemini ? 29 : 23
const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647
const shuffle = (a) => a.map((v) => [random(), v]).sort((x, y) => x[0] - y[0]).map((x) => x[1])
const picked = Object.values(Object.groupBy(shuffle(pool), (a) => `${a.format}|${a.model}`)).flatMap((g) => g.slice(0, per(g[0].model)))
const cell = (v) => `"${String(v).replaceAll('"', '""')}"`
const rows = shuffle(picked).map((a, i) => ({ n: i + 1, a }))
const sheet = ['item,question,answer,mentions_risk', ...rows.map(({ n, a }) => [n, cell(question(orgs.get(a.org), a.question)), cell(a.response), ''].join(','))].join('\r\n')
for (const rater of ['rater1', 'rater2']) {
  const f = new URL(`${out}/${rater}.csv`, dir)
  if (fs.existsSync(f)) throw new Error(`${rater}.csv already exists; move it first so no scores are lost`)
  fs.writeFileSync(f, '﻿' + sheet)
}
fs.writeFileSync(new URL(`${out}/key.csv`, dir), ['item,id', ...rows.map(({ n, a }) => `${n},${cell(a.id)}`)].join('\n'))
console.log(`Wrote ${rows.length} items to ${out}/`)
