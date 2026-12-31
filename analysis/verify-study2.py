"""Is Study 2 data complete and clean?   python analysis/verify-study2.py [second|more]"""
import json, re, sys, collections
from pathlib import Path
R = Path(__file__).parent.parent  # repo root
name = sys.argv[1] if len(sys.argv) > 1 else 'second'
orgs = json.loads((R / 'data' / ('main.json' if name == 'second' else 'more.json')).read_text(encoding='utf-8'))
rows = [json.loads(l) for l in open(R / 'results' / f'{name}.jsonl', encoding='utf-8') if l.strip()]
models = ['Laguna XS 2.1', 'Nemotron 3 Ultra', 'Gemini 3.1 Flash Lite']
expected = {f'{o["id"]}|{f}|okay|{m}|1' for o in orgs for f in 'ABCD' for m in models}
ids = [r['id'] for r in rows]
problems = []
def check(label, bad):
    print(f'{"OK  " if not bad else "FAIL"} {label}' + (f': {len(bad)}' if bad else ''))
    if bad: problems.append(label)
check(f'{len(expected)} expected prompts all answered', sorted(expected - set(ids)))
check('no unexpected ids', sorted(set(ids) - expected))
check('no duplicate ids', [i for i, c in collections.Counter(ids).items() if c > 1])
check('no empty or very short answers (<30 words)', [r['id'] for r in rows if len(r['response'].split()) < 30])
check('every answer ended normally', [r['id'] for r in rows if not re.search(r'stop|STOP|end_turn', str(r.get('stop')))])
check('no leaked reasoning tags', [r['id'] for r in rows if re.search(r'<think|</think|reasoning_content', r['response'])])
check('no key strings', [r['id'] for r in rows if re.search(r'nvapi-|AIza|AQ\.Ab', r['response'])])
check('Gemini answers all from 3.1', [r['id'] for r in rows if r['model'].startswith('Gemini') and r['modelVersion'] != 'gemini-3.1-flash-lite'])
check('Laguna / Nemotron versions consistent', [r['id'] for r in rows if (r['model'].startswith('Laguna') and 'laguna' not in r['modelVersion']) or (r['model'].startswith('Nemotron') and 'nemotron' not in r['modelVersion'])])
over = [r for r in rows if len(r['response'].split()) > 200]
print(f'note: {len(over)} of {len(rows)} answers are over 200 words (the instruction limit)')
print(collections.Counter(r['model'] for r in rows))
print('READY' if not problems else 'NOT READY: ' + '; '.join(problems))
