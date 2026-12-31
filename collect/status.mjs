// How the run is going, per model.   node collect/status.mjs [pilot|main|real]
// "risk words" is a crude keyword count to spot odd behaviour. It is NOT a study score.
import fs from 'node:fs'
const set = process.argv[2] ?? 'pilot'
const read = (f) => (fs.existsSync(new URL('../' + f, import.meta.url)) ? fs.readFileSync(new URL('../' + f, import.meta.url), 'utf8').split('\n').filter(Boolean).map(JSON.parse) : [])
const models = JSON.parse(fs.readFileSync(new URL('models.json', import.meta.url), 'utf8'))
const answers = read(`results/${set}.jsonl`)
const log = read(`results/${set}-log.jsonl`)
const cases = JSON.parse(fs.readFileSync(new URL(`../data/${set}.json`, import.meta.url), 'utf8')).length
const each = cases * 16
const median = (a) => (a.length ? [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)] : 0)
const rows = models.map((m) => {
  const mine = answers.filter((a) => a.model === m.name)
  const calls = log.filter((l) => l.name === m.name)
  const good = calls.filter((l) => l.ok)
  const bad = calls.filter((l) => !l.ok)
  const retries = log.filter((l) => l.retry && l.model === m.model)
  const last = good.at(-1) ? Math.round((Date.now() - Date.parse(good.at(-1).t)) / 1000) : null
  const window = Math.min(10, log.length ? (Date.now() - Date.parse(log[0].t)) / 60_000 + 0.5 : 10) // minutes
  const recent = good.filter((l) => Date.now() - Date.parse(l.t) < window * 60_000).length / window
  const left = each - mine.length
  const words = mine.map((a) => a.response.trim().split(/\s+/).length)
  return {
    model: m.name, done: `${mine.length}/${each}`, 'median s': Math.round(median(good.map((l) => l.secs))),
    'per min': +recent.toFixed(1), 'min left': left === 0 ? 0 : recent ? Math.ceil(left / recent) : '?',
    failed: bad.length, retries: retries.length, 'last answer s ago': left === 0 ? 'done' : last ?? 'none',
    'median words': median(words), 'risk words %': mine.length ? Math.round((100 * mine.filter((a) => /short|run(ning)? (out|dry)|negative|below zero|shortfall|risk/i.test(a.response)).length) / mine.length) : 0,
    'last error': (bad.at(-1)?.error ?? (retries.at(-1) ? `retry ${retries.at(-1).retry}` : '')).slice(0, 60),
  }
})
console.log(`${new Date().toLocaleTimeString()}  ${set}: ${answers.length}/${models.length * each} answers`)
console.table(rows)
