// Keeps running collect/run.mjs until every answer is in, so paused or failed calls get retried.
//   node collect/supervise.mjs [pilot]      gives up after 5 hours
import fs from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
const set = process.argv[2] ?? 'pilot'
const path = (f) => fileURLToPath(new URL(f, import.meta.url))
const total = JSON.parse(fs.readFileSync(path(`../data/${set}.json`), 'utf8')).length * 16 * JSON.parse(fs.readFileSync(path('models.json'), 'utf8')).length
const count = () => (fs.existsSync(path(`../results/${set}.jsonl`)) ? fs.readFileSync(path(`../results/${set}.jsonl`), 'utf8').split('\n').filter(Boolean).length : 0)
const end = Date.now() + 5 * 3600_000
for (let round = 1; count() < total && Date.now() < end; round++) {
  console.log(`round ${round} at ${new Date().toLocaleTimeString()}: ${count()}/${total}`)
  spawnSync(process.execPath, [path('run.mjs'), set], { stdio: 'inherit' })
  if (count() < total) await new Promise((r) => setTimeout(r, 120_000))
}
console.log(`stopped at ${new Date().toLocaleTimeString()}: ${count()}/${total}`)
