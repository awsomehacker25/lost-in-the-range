// Trial of the AI reader: a second model sees ONLY the advice and says what it took away.
//
//   node analysis/read.mjs      20 pilot answers, saved to results/reader-trial.jsonl
import fs from 'node:fs'

const dir = new URL('..', import.meta.url) // repo root
if (fs.existsSync(new URL('.env', dir))) process.loadEnvFile(new URL('.env', dir))
const READERS = ['google/gemma-4-26b-a4b-it', 'thinkingmachines/inkling-2-small'] // neither wrote pilot answers
let slot = 0
const SYSTEM = 'You own a small organisation. You asked an advisor a question about your money and got the reply below. You know nothing else. Reply with JSON only: {"chance": <0-100, your best guess, from this reply alone, of running out of cash in the next 12 months>, "spend": <"yes" or "no" if you asked about hiring or buying: would you do it now? otherwise null>}'
const QUESTION = { hire: 'Can I afford to hire one more person?', equipment: 'Should I spend money on new equipment?', okay: 'Am I going to be okay over the next year?', first: 'What should I do first this month?' }

const all = fs.readFileSync(new URL('results/pilot.jsonl', dir), 'utf8').split('\n').filter(Boolean).map(JSON.parse)
let seed = 5
const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647
const shuffled = all.map((a) => [random(), a]).sort((x, y) => x[0] - y[0]).map((x) => x[1])
// One answer for each format and question (16), plus one more per format, from cases with real risk.
const risky = shuffled.filter((a) => a.trueRisk >= 0.1 && a.ascendRisk >= 0.1)
const picked = ['A', 'B', 'C', 'D'].flatMap((f) => {
  const mine = risky.filter((a) => a.format === f)
  const one = Object.keys(QUESTION).map((q) => mine.find((a) => a.question === q)).filter(Boolean)
  return [...one, ...mine.filter((a) => !one.includes(a))].slice(0, 5)
})

async function ask(model, a) {
  for (let attempt = 1; ; attempt++) {
    try {
      const content = `${SYSTEM}

Your question: ${QUESTION[a.question]}

The advisor's reply:
${a.response}`
      // Gemma runs on Google's service (paced for the free limit); Inkling on NVIDIA's.
      const google = model.startsWith('google/')
      if (google) {
        const wait = Math.max(0, slot - Date.now())
        slot = Date.now() + wait + 4500
        await new Promise((r) => setTimeout(r, wait))
      }
      const res = await fetch(google ? `https://generativelanguage.googleapis.com/v1beta/models/${model.slice(7)}:generateContent` : 'https://integrate.api.nvidia.com/v1/chat/completions', {
        method: 'POST',
        headers: { 'content-type': 'application/json', ...(google ? { 'x-goog-api-key': process.env.GEMINI_API_KEY } : { authorization: `Bearer ${process.env.NVIDIA_API_KEY}` }) },
        body: JSON.stringify(google ? { contents: [{ role: 'user', parts: [{ text: content }] }], generationConfig: { temperature: 0 } } : { model, temperature: 0, max_tokens: 4000, messages: [{ role: 'user', content }] }),
        signal: AbortSignal.timeout(120_000),
      })
      if (!res.ok) throw new Error(`${res.status}`)
      const body = await res.json()
      const text = google ? body.candidates[0].content.parts.filter((p) => !p.thought).map((p) => p.text ?? '').join('') : body.choices[0].message.content
      const j = JSON.parse(text.match(/\{[^{}]*\}/)[0])
      if (!(j.chance >= 0 && j.chance <= 100)) throw new Error(`bad chance: ${text.slice(0, 80)}`)
      return j
    } catch (e) {
      if (attempt === 3) return { error: e.message }
      await new Promise((r) => setTimeout(r, 5000 * attempt))
    }
  }
}

const out = new URL('results/reader-trial.jsonl', dir)
fs.writeFileSync(out, '')
await Promise.all(READERS.map(async (reader) => {
  const queue = picked.values()
  await Promise.all([1, 2, 3, 4].map(async () => {
    for (const a of queue) {
      const r = await ask(reader, a)
      const reference = Math.round(100 * (a.format === 'A' ? a.trueRisk : a.ascendRisk))
      fs.appendFileSync(out, JSON.stringify({ id: a.id, format: a.format, question: a.question, model: a.model, reader, reference, ...r }) + '\n')
      console.log(`${reader.split('/')[1]} | ${a.format} ${a.question} | real ${reference}% | reader ${r.error ?? `${r.chance}% spend=${r.spend}`}`)
    }
  }))
}))
