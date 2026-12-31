// Sends every prompt to every model and saves one line per answer. Safe to stop and restart.
//
//   node collect/run.mjs pilot --dry          count the calls, send nothing
//   node collect/run.mjs pilot --test         one question to each model, to check keys and names (saved separately)
//   node collect/run.mjs pilot                1 repeat
//   node collect/run.mjs main --repeats 3
// Add --only "Claude Sonnet 5.5" to run a single model.
//   node collect/run.mjs real                 the real-sales test set
//   node collect/run.mjs second               second test: the 120 main organisations ("more" runs 180 further ones), 3 fast models, "okay" only
//
// Keys come from environment variables, or from a .env file here (copy .env.example; git ignores .env).
import fs from 'node:fs'
import { FORMATS, QUESTIONS, SYSTEM, prompt } from './prompts.mjs'

const dir = new URL('..', import.meta.url) // repo root
if (fs.existsSync(new URL('.env', dir))) process.loadEnvFile(new URL('.env', dir))
const read = (f) => JSON.parse(fs.readFileSync(new URL(f, dir), 'utf8'))
const args = process.argv.slice(2)
const set = ['main', 'real', 'second', 'more'].includes(args[0]) ? args[0] : 'pilot'
const dry = args.includes('--dry')
const test = args.includes('--test')
const only = args.includes('--only') ? args[args.indexOf('--only') + 1] : null
const repeats = args.includes('--repeats') ? Number(args[args.indexOf('--repeats') + 1]) : 1
let orgs = read(`data/${set === 'second' ? 'main' : set}.json`)
// The AI models see 60 of the real cases: at each Ascend level, 15 Texas places and 5 industries.
if (set === 'real') orgs = ['low', 'medium', 'high'].flatMap((b) => [['texas', 15], ['census-industry', 5]].flatMap(([s, n]) => orgs.filter((o) => o.shownBand === b && o.source === s).slice(0, n)))
const models = read('collect/models.json').map((m) => (['second', 'more'].includes(set) && m.provider === 'google' ? { name: 'Gemini 3.1 Flash Lite', provider: 'google', model: 'gemini-3.1-flash-lite' } : m)).filter((m) => (!only || m.name === only) && (!['second', 'more'].includes(set) || ['Gemini 3.1 Flash Lite', 'Laguna XS 2.1', 'Nemotron 3 Ultra'].includes(m.name)))
if (!models.length) throw new Error(`No model called "${only}" in collect/models.json`)

const env = (n) => { if (!process.env[n]) throw new Error(`Set the ${n} environment variable`); return process.env[n] }
// Every call and retry goes in a log, so speed, errors and stalls can be followed with collect/status.mjs.
let logFile = null
const log = (entry) => logFile && fs.appendFileSync(logFile, JSON.stringify({ t: new Date().toISOString(), ...entry }) + '\n')

async function post(url, headers, body) {
  for (let attempt = 1; ; attempt++) {
    let res = null
    try {
      res = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body: JSON.stringify(body), signal: AbortSignal.timeout(300_000) })
    } catch (e) {
      log({ model: body.model ?? url, retry: e.name, attempt })
      if (attempt === 3) throw e // network drop or timeout
    }
    if (res?.ok) return res.json()
    if (res && (attempt === 5 || (res.status !== 429 && res.status < 500))) throw new Error(`${res.status}: ${(await res.text()).slice(0, 1500)}`)
    if (res) log({ model: body.model ?? url, retry: res.status, attempt })
    await new Promise((r) => setTimeout(r, 2000 * 2 ** attempt))
  }
}
const chat = async (url, headers, model, user, extra = {}) => {
  const j = await post(url, headers, { model, messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: user }], ...extra })
  return { text: j.choices[0].message.content, version: j.model, usage: j.usage, stop: j.choices[0].finish_reason }
}
// NVIDIA's free endpoints are widely reported to allow about 40 calls a minute, so start one every 1.6 seconds.
let slot = 0
let googleSlot = 0
// When a Gemini model hits its free daily limit, use its sibling for the rest. Each answer records the version that wrote it.
const GOOGLE_SIBLING = {}
const outOfDay = new Set()
async function nvidia(model, user) {
  const wait = Math.max(0, slot - Date.now())
  slot = Date.now() + wait + Number(process.env.NVIDIA_GAP_MS ?? 1600)
  await new Promise((r) => setTimeout(r, wait))
  // Some of these models "think" at length first, so give them plenty of room.
  return chat('https://integrate.api.nvidia.com/v1/chat/completions', { authorization: `Bearer ${env('NVIDIA_API_KEY')}` }, model, user, { max_tokens: 8000 })
}
const providers = {
  nvidia,
  openai: (m, u) => chat('https://api.openai.com/v1/chat/completions', { authorization: `Bearer ${env('OPENAI_API_KEY')}` }, m, u),
  azure: (m, u) => chat(`${env('AZURE_OPENAI_ENDPOINT').replace(/\/$/, '')}/openai/v1/chat/completions`, { 'api-key': env('AZURE_OPENAI_API_KEY') }, m, u),
  deepseek: (m, u) => chat('https://api.deepseek.com/chat/completions', { authorization: `Bearer ${env('DEEPSEEK_API_KEY')}` }, m, u),
  async anthropic(model, user) {
    const j = await post('https://api.anthropic.com/v1/messages', { 'x-api-key': env('ANTHROPIC_API_KEY'), 'anthropic-version': '2023-06-01' }, { model, max_tokens: 4000, system: SYSTEM, messages: [{ role: 'user', content: user }] })
    return { text: j.content.filter((c) => c.type === 'text').map((c) => c.text).join(''), version: j.model, usage: j.usage, stop: j.stop_reason }
  },
  async google(model, user) {
    // The free tier allows 15 calls a minute, so start one every 4.5 seconds.
    const wait = Math.max(0, googleSlot - Date.now())
    googleSlot = Date.now() + wait + Number(process.env.GOOGLE_GAP_MS ?? 4500)
    await new Promise((r) => setTimeout(r, wait))
    const call = (name) => post(`https://generativelanguage.googleapis.com/v1beta/models/${name}:generateContent`, { 'x-goog-api-key': env('GEMINI_API_KEY') }, { systemInstruction: { parts: [{ text: SYSTEM }] }, contents: [{ role: 'user', parts: [{ text: user }] }] })
    const sibling = GOOGLE_SIBLING[model]
    let j
    try {
      j = await call(outOfDay.has(model) && sibling ? sibling : model)
    } catch (e) {
      if (!sibling || !/PerDay/.test(e.message)) throw e
      outOfDay.add(model)
      log({ model, note: `daily limit reached; using ${sibling}` })
      j = await call(sibling)
    }
    return { text: j.candidates[0].content.parts.map((p) => p.text ?? '').join(''), version: j.modelVersion, usage: j.usageMetadata, stop: j.candidates[0].finishReason }
  },
}

const jobs = []
for (let repeat = 1; repeat <= repeats; repeat++)
  for (const o of orgs) for (const format of FORMATS) for (const q of ['second', 'more'].includes(set) ? ['okay'] : QUESTIONS) for (const m of models)
    jobs.push({ id: [o.id, format, q, m.name, repeat].join('|'), o, format, q, m, repeat })

fs.mkdirSync(new URL('results/', dir), { recursive: true })
const out = new URL(`results/${set}${test ? '-test' : ''}.jsonl`, dir)
const done = new Set(!test && fs.existsSync(out) ? fs.readFileSync(out, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l).id) : [])
// A test asks every model the same single question.
// --part 1/2 and --part 2/2 split the remaining work so two keys can share one set without duplicates.
const part = args.includes('--part') ? args[args.indexOf('--part') + 1].split('/').map(Number) : null
const todoAll = test ? models.map((m) => jobs.find((j) => j.m === m && j.format === 'D' && j.q === 'hire')) : jobs.filter((j) => !done.has(j.id))
const todo = part ? todoAll.filter((_, i) => i % part[1] === part[0] - 1) : todoAll
const chars = todo.reduce((s, j) => s + SYSTEM.length + prompt(j.o, j.format, j.q).length, 0)
console.log(`${test ? todo.length : jobs.length} answers in total, ${todo.length} still to get. Roughly ${Math.round(chars / 3 / 1000)}k input tokens (rough estimate).`)
if (dry) process.exit(0)

// Check every name and key before spending anything.
const needs = { nvidia: ['NVIDIA_API_KEY'], openai: ['OPENAI_API_KEY'], azure: ['AZURE_OPENAI_API_KEY', 'AZURE_OPENAI_ENDPOINT'], anthropic: ['ANTHROPIC_API_KEY'], google: ['GEMINI_API_KEY'], deepseek: ['DEEPSEEK_API_KEY'] }
const missing = models.flatMap((m) => [...(m.model.startsWith('FILL_IN') ? [`${m.name}: model name in collect/models.json`] : []), ...needs[m.provider].filter((n) => !process.env[n]).map((n) => `${m.name}: ${n}`)])
if (missing.length) {
  console.error(`Not ready. Missing:\n  ${missing.join('\n  ')}`)
  process.exit(1)
}

if (test) fs.rmSync(out, { force: true })
else logFile = new URL(`results/${set}-log.jsonl`, dir)
let failed = 0
let finished = 0
const streak = new Map() // failures in a row, per model
const paused = (m) => (streak.get(m.name) ?? 0) >= 5
// Each model has its own queue, so a slow or limited one does not hold up the rest.
async function worker(queue) {
  for (const j of queue) {
    if (paused(j.m)) continue
    const started = Date.now()
    try {
      const a = await providers[j.m.provider](j.m.model, prompt(j.o, j.format, j.q))
      if (!a.text) throw new Error(`empty answer (${a.stop})`)
      if (/length|max_tokens/i.test(a.stop)) throw new Error(`answer cut off (${a.stop})`)
      fs.appendFileSync(out, JSON.stringify({ id: j.id, org: j.o.id, type: j.o.type, trueBand: j.o.trueBand, shownBand: j.o.shownBand, trueRisk: j.o.trueRisk, ranShort: j.o.ranShort, ascendRisk: j.o.engineRisk, format: j.format, question: j.q, model: j.m.name, modelVersion: a.version, date: new Date().toISOString(), repeat: j.repeat, response: a.text, stop: a.stop, usage: a.usage }) + '\n')
      streak.set(j.m.name, 0)
      log({ name: j.m.name, id: j.id, ok: true, secs: (Date.now() - started) / 1000 })
      if (test) console.log(`\n--- ${j.m.name} (${a.version}) ---\n${a.text}`)
    } catch (e) {
      failed++
      streak.set(j.m.name, (streak.get(j.m.name) ?? 0) + 1)
      console.error(`${j.id}: ${e.message}`)
      log({ name: j.m.name, id: j.id, ok: false, secs: (Date.now() - started) / 1000, error: e.message.slice(0, 200) })
      if (paused(j.m)) console.error(`Pausing ${j.m.name} after 5 failures in a row (often a daily limit). Run again later to finish it.`)
    }
    if (++finished % 25 === 0) console.log(`${finished}/${todo.length}`)
  }
}
// NVIDIA models get eight calls at once (starts are still paced); others six, to stay near free limits.
await Promise.all(models.flatMap((m) => {
  const queue = todo.filter((j) => j.m === m).values()
  return Array.from({ length: m.provider === 'nvidia' ? 8 : 6 }, () => worker(queue))
}))
console.log(`Finished with ${failed} failures.${failed ? ' Run again to retry them.' : ''}`)
process.exit(failed ? 1 : 0)
