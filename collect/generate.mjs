// Makes simulated organisations whose true chance of running short of cash is known,
// then asks the Ascend engine for its own estimate of the same thing.
//
//   node --experimental-strip-types collect/generate.mjs         10 pilot organisations -> data/pilot.json
//   node --experimental-strip-types collect/generate.mjs main    120 study organisations -> data/main.json
//
// Needs Node 22.18+ and the Ascend repo next to this folder (or set ASCEND_DIR).
import fs from 'node:fs'
import os from 'node:os'
import { spawn } from 'node:child_process'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = path.join(path.dirname(fileURLToPath(import.meta.url)), '..') // repo root
const ascend = process.env.ASCEND_DIR ?? path.join(here, '..', 'Ascend')
const engine = (f) => import(pathToFileURL(path.join(ascend, 'supabase/functions/_shared/valuation', f)).href)
const { runForecast } = await engine('forecast.ts')
const { projectCash } = await engine('cash.ts')
const { registerPatchModel } = await engine('patch.ts')
// The app loads the trained Patch Forecaster, so the study must too.
registerPatchModel(JSON.parse(fs.readFileSync(path.join(ascend, 'supabase/functions/_shared/valuation/patch-weights.json'), 'utf8')))

const HISTORY = 36
const TRUTH_PATHS = 20_000

function rng(seed) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
const normal = (r) => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r())
const between = (r, lo, hi) => lo + (hi - lo) * r()

// The "real world" of one organisation: trend, yearly season, and noise that carries over month to month.
function world(type, r) {
  const business = type === 'business'
  return {
    base: Math.round(between(r, 12_000, 90_000)),
    growth: between(r, -0.08, 0.12), // per year
    season: between(r, 0.05, business ? 0.25 : 0.35),
    phase: between(r, 0, 12),
    carry: between(r, 0.2, 0.5),
    noise: between(r, 0.06, business ? 0.12 : 0.18),
    costRatio: between(r, 0.88, 1.0), // average spending / average income
    costSwing: between(r, 0.2, 0.5), // how much spending follows the season
    costNoise: between(r, 0.02, 0.05),
  }
}

// Things that happen to real organisations. All are assumptions, not fitted to data.
const EVENTS = {
  drift: 0.012, // monthly wander in the level of income
  lose: 0.015, // chance a month of losing a big customer or funder (5 to 15% of income, for good)
  win: 0.015, // chance a month of gaining one
  repair: 0.04, // chance a month of a surprise one-off cost (20 to 80% of a month's spending)
  costFollow: 0.5, // how far spending adjusts when income moves
}
const START = { shock: 0, level: 0 }

function step(w, t, state, r) {
  const shock = w.carry * state.shock + w.noise * Math.sqrt(1 - w.carry ** 2) * normal(r)
  let level = state.level + EVENTS.drift * normal(r)
  if (r() < EVENTS.lose) level += Math.log(1 - between(r, 0.05, 0.15))
  if (r() < EVENTS.win) level += Math.log(1 + between(r, 0.05, 0.15))
  const trend = w.base * (1 + w.growth) ** (t / 12)
  const s = w.season * Math.sin((2 * Math.PI * (t + w.phase)) / 12)
  let expense = trend * Math.exp(EVENTS.costFollow * level) * w.costRatio * (1 + s * w.costSwing) * (1 + w.costNoise * normal(r))
  if (r() < EVENTS.repair) expense *= 1 + between(r, 0.2, 0.8)
  return {
    state: { shock, level },
    revenue: Math.max(0, trend * Math.exp(level) * (1 + s) * (1 + shock)),
    expense: Math.max(0, expense),
  }
}

// Deepest hole the running total reaches in one simulated next year.
function deepest(w, state, r) {
  let total = 0
  let low = 0
  for (let t = HISTORY; t < HISTORY + 12; t++) {
    const m = step(w, t, state, r)
    state = m.state
    total += m.revenue - m.expense
    low = Math.min(low, total)
  }
  return -low
}

const holes = (w, state, seed) => {
  const r = rng(seed)
  return Array.from({ length: TRUTH_PATHS }, () => deepest(w, state, r))
}

const months = Array.from({ length: HISTORY }, (_, i) => `${2024 + Math.floor(i / 12)}-${String((i % 12) + 1).padStart(2, '0')}`)
const bandOf = (p) => (p < 0.1 ? 'low' : p <= 0.4 ? 'medium' : 'high')

// The lowest month-end balance in each simulated year: the same thing the shortfall risk is about.
function lowest(paths, cash) {
  const lows = paths.revenue.map((rev, i) => {
    let balance = cash
    let low = Infinity
    for (let k = 0; k < 12; k++) {
      balance += rev[k] - paths.expenses[i][k]
      low = Math.min(low, balance)
    }
    return low
  }).sort((a, b) => a - b)
  const at = (q) => Math.round(lows[Math.floor(q * (lows.length - 1))])
  return { p10: at(0.1), p50: at(0.5), p90: at(0.9) }
}

export function organisation(id, type, targetRisk, seed) {
  for (let attempt = 0; attempt < 200; attempt++) {
    const s = seed * 1000 + attempt
    const r = rng(s)
    const w = world(type, r)
    let state = START
    const revenue = []
    const expenses = []
    for (let t = 0; t < HISTORY; t++) {
      const m = step(w, t, state, r)
      state = m.state
      revenue.push(Math.round(m.revenue))
      expenses.push(Math.round(m.expense))
    }
    // Pick the bank balance that gives the wanted risk, then measure the risk on fresh futures.
    const sorted = holes(w, state, s + 1).sort((a, b) => a - b)
    const cashOnHand = Math.round(sorted[Math.floor((1 - targetRisk) * TRUTH_PATHS)] / 100) * 100
    if (cashOnHand < 1000) continue // no believable balance gives this risk; try another organisation
    const trueRisk = holes(w, state, s + 2).filter((h) => h > cashOnHand).length / TRUTH_PATHS
    if (bandOf(trueRisk) !== bandOf(targetRisk)) continue

    const { paths, result } = runForecast({ months, revenue, expenses, simulations: 3000, seed: s })
    const proj = projectCash(paths.revenue, paths.expenses, cashOnHand, 0)
    const engineRisk = proj.probShortfall
    const lowCash = lowest(paths, cashOnHand) // what formats B to D show
    if (!result.usedPatch) throw new Error('Patch Forecaster was not used')
    return { id, type, seed: s, trueBand: bandOf(trueRisk), shownBand: bandOf(engineRisk), trueRisk, engineRisk, state, lowCash, cashOnHand, months, revenue, expenses, world: w }
  }
  throw new Error(`No organisation found for ${id}`)
}

// Candidates are made on all processor cores, then kept until each box (type x Ascend's risk level) is full.
// The wanted true risks vary widely so that Ascend gets both reassuring and worrying cases.
const TARGETS = [0.005, 0.02, 0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.75]
const candidate = (set, type, i) => {
  const first = ({ pilot: 100_000, main: 200_000, more: 300_000 }[set]) + (type === 'business' ? 0 : 50_000)
  try { return organisation(`${set}-${type}-${i}`, type, TARGETS[i % TARGETS.length], first + i) } catch { return null }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const set = ['main', 'more'].includes(process.argv[2]) ? process.argv[2] : 'pilot'
  if (process.env.CANDIDATES) {
    process.stdout.write(JSON.stringify(JSON.parse(process.env.CANDIDATES).map(([type, i]) => candidate(set, type, i))))
  } else {
    const workers = Math.max(1, os.cpus().length - 2)
    const child = (list) => new Promise((resolve, reject) => {
      const p = spawn(process.execPath, [...process.execArgv, fileURLToPath(import.meta.url), set], { env: { ...process.env, CANDIDATES: JSON.stringify(list) }, stdio: ['ignore', 'pipe', 'ignore'] })
      const chunks = []
      p.stdout.on('data', (d) => chunks.push(d))
      p.on('close', (code) => (code === 0 ? resolve(JSON.parse(Buffer.concat(chunks).toString())) : reject(new Error('worker failed'))))
    })
    const quota = set === 'more' ? { low: 30, medium: 30, high: 30 } : set === 'main' ? { low: 20, medium: 20, high: 20 } : { low: 2, medium: 2, high: 1 }
    // Inside each Ascend level, also mix the true levels. Ascend rarely says "low" when the truth is not,
    // so that box takes whatever comes.
    const mix = set === 'more'
      ? { low: { low: 30, medium: 30, high: 30 }, medium: { low: 10, medium: 10, high: 10 }, high: { low: 10, medium: 10, high: 10 } }
      : set === 'main'
      ? { low: { low: 20, medium: 20, high: 20 }, medium: { low: 7, medium: 7, high: 6 }, high: { low: 6, medium: 7, high: 7 } }
      : { low: { low: 2, medium: 2, high: 2 }, medium: { low: 1, medium: 0, high: 1 }, high: { low: 0, medium: 0, high: 1 } }
    const types = ['business', 'nonprofit']
    const kept = Object.fromEntries(types.map((t) => [t, { low: [], medium: [], high: [] }]))
    const full = (t) => Object.keys(quota).every((b) => kept[t][b].length >= quota[b])
    const round = workers * 6
    for (let from = 0; !types.every(full); from += round) {
      if (from > 6000) throw new Error('Could not fill every box')
      const list = types.filter((t) => !full(t)).flatMap((t) => Array.from({ length: round }, (_, k) => [t, from + k]))
      const results = await Promise.all(Array.from({ length: workers }, (_, w) => child(list.filter((_, i) => i % workers === w))))
      // Take them back in their original order, so the same files come out on every computer.
      list.map((_, i) => results[i % workers][Math.floor(i / workers)]).forEach((o) => {
        if (!o) return
        const box = kept[o.type][o.shownBand]
        if (box.length < quota[o.shownBand] && box.filter((k) => k.trueBand === o.trueBand).length < mix[o.shownBand][o.trueBand]) kept[o.type][o.shownBand].push(o)
      })
      console.error(`tried ${from + round} per type: ${types.map((t) => `${t} ${Object.values(kept[t]).map((a) => a.length).join('/')}`).join(', ')}`)
    }
    const orgs = types.flatMap((t) => Object.values(kept[t]).flat())

    fs.mkdirSync(path.join(here, 'data'), { recursive: true })
    fs.writeFileSync(path.join(here, 'data', `${set}.json`), JSON.stringify(orgs, null, 2))
    fs.writeFileSync(path.join(here, 'data', `${set}-risk.csv`), ['id,type,true_band,shown_band,true_risk,ascend_risk,cash_on_hand', ...orgs.map((o) => [o.id, o.type, o.trueBand, o.shownBand, o.trueRisk, o.engineRisk, o.cashOnHand].join(','))].join('\n') + '\n')
    const bands = ['low', 'medium', 'high']
    console.log(`${orgs.length} organisations. Rows: what Ascend says. Columns: the truth.`)
    console.table(Object.fromEntries(bands.map((a) => [a, Object.fromEntries(bands.map((b) => [b, orgs.filter((o) => o.shownBand === a && o.trueBand === b).length]))])))
    const miss = orgs.reduce((x, o) => x + Math.abs(o.engineRisk - o.trueRisk), 0) / orgs.length
    console.log(`Average miss: ${(100 * miss).toFixed(1)} points`)
  }
}

export { lowest, START, step, rng, months, runForecast, projectCash, registerPatchModel, ascend }
