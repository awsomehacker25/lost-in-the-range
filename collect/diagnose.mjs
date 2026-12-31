// Why does Ascend's shortfall risk differ from the true risk? Runs many simulated organisations and
// swaps in the true centre or the true spread to see which one closes the gap.
//
//   node --experimental-strip-types collect/diagnose.mjs [organisations per type, default 100]
import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { organisation, step, rng, months, runForecast, projectCash, registerPatchModel, ascend } from './generate.mjs'

const N = Number(process.argv[2] ?? 100)
const targets = [0.04, 0.07, 0.2, 0.3, 0.55, 0.65]
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length
const sd = (a) => Math.sqrt(mean(a.map((v) => (v - mean(a)) ** 2)))
const weights = JSON.parse(fs.readFileSync(path.join(ascend, 'supabase/functions/_shared/valuation/patch-weights.json'), 'utf8'))

// Running cash flow total after each of the next 12 months.
const running = (rev, exp) => { let t = 0; return rev.map((v, k) => (t += v - exp[k])) }
const columns = (paths) => paths[0].map((_, k) => paths.map((p) => p[k]))
const risk = (paths, cash) => paths.filter((p) => Math.min(...p) < -cash).length / paths.length

// Split the work over the processor cores: this script starts copies of itself, each taking every Wth organisation.
const WORKERS = Math.max(1, os.cpus().length - 2)
const shard = process.env.SHARD === undefined ? null : Number(process.env.SHARD)
const jobs = ['business', 'nonprofit'].flatMap((type, k) => Array.from({ length: N }, (_, i) => [`d-${type}-${i}`, type, targets[i % targets.length], 5000 + k * 1000 + i]))
const orgs = shard === null ? [] : jobs.filter((_, i) => i % WORKERS === shard).map((j) => organisation(...j))
const child = (i) => new Promise((resolve, reject) => {
  const p = spawn(process.execPath, [...process.execArgv, fileURLToPath(import.meta.url), String(N)], { env: { ...process.env, SHARD: String(i) }, stdio: ['ignore', 'pipe', 'ignore'] })
  let out = ''
  p.stdout.on('data', (d) => (out += d))
  p.on('close', (code) => (code === 0 ? resolve(JSON.parse(out)) : reject(new Error(`worker ${i} failed`))))
})
const parts = shard === null ? await Promise.all(Array.from({ length: WORKERS }, (_, i) => child(i))) : []
const found = {}

for (const withModel of [true, false]) {
  registerPatchModel(withModel ? weights : null)
  const mine = orgs.map((o) => {
    // True futures: continue the same process from where the history ended.
    const r = rng(o.seed + 99)
    const truth = Array.from({ length: 3000 }, () => {
      let s = o.state
      const rev = [], exp = []
      for (let t = 36; t < 48; t++) { const m = step(o.world, t, s, r); s = m.state; rev.push(m.revenue); exp.push(m.expense) }
      return running(rev, exp)
    })
    const { paths } = runForecast({ months, revenue: o.revenue, expenses: o.expenses, simulations: 3000, seed: o.seed })
    const est = paths.revenue.map((p, i) => running(p, paths.expenses[i]))
    const T = columns(truth).map((c) => [mean(c), sd(c)])
    const E = columns(est).map((c) => [mean(c), sd(c)])
    const trueCentre = est.map((p) => p.map((v, k) => v - E[k][0] + T[k][0]))
    const trueSpread = est.map((p) => p.map((v, k) => E[k][0] + ((v - E[k][0]) * T[k][1]) / E[k][1]))
    const yearly = mean(o.revenue.slice(-12)) * 12
    return {
      type: o.type, truth: o.trueRisk, ascend: projectCash(paths.revenue, paths.expenses, o.cashOnHand, 0).probShortfall,
      centre: risk(trueCentre, o.cashOnHand), spread: risk(trueSpread, o.cashOnHand),
      bias: (E[11][0] - T[11][0]) / yearly, width: E[11][1] / T[11][1],
    }
  })
  found[withModel] = shard === null ? parts.flatMap((p) => p[withModel]) : mine
  if (shard !== null) continue
  const rows = found[withModel]
  console.log(`\n=== Patch Forecaster ${withModel ? 'ON' : 'OFF'} (${rows.length} organisations) ===`)
  const err = (list, key) => +(100 * mean(list.map((x) => Math.abs(x[key] - x.truth)))).toFixed(1)
  const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)]
  console.table(['business', 'nonprofit'].map((type) => {
    const l = rows.filter((x) => x.type === type)
    return {
      type, 'avg miss (points)': err(l, 'ascend'), 'miss with true centre': err(l, 'centre'), 'miss with true spread': err(l, 'spread'),
      'mean true %': +(100 * mean(l.map((x) => x.truth))).toFixed(1), 'mean Ascend %': +(100 * mean(l.map((x) => x.ascend))).toFixed(1),
      'median spread ratio': +median(l.map((x) => x.width)).toFixed(2), 'median centre error % of income': +(100 * median(l.map((x) => Math.abs(x.bias)))).toFixed(1),
    }
  }))
}
if (shard !== null) process.stdout.write(JSON.stringify(found))
