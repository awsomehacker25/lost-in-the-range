# Builds docs/summary.pdf (one page). Run from docs/:  python summary-source.py
# then print one.html to PDF with a headless browser (see README of this folder's history).
data={'Rater 1':[38,45,69,79],'Rater 2':[39,50,71,83]}
colors=['#12325b','#9ecae1']
names=['A: figures only','B: + median low','C: + 80% range','D: + stated chance']
W,H,base,h=720,250,205,165
svg=f'<svg viewBox="0 0 {W} {H}" width="84%">'
for v in (0,25,50,75,100):
    y=base-v*h/100; svg+=f'<line x1="40" x2="{W}" y1="{y}" y2="{y}" stroke="#e3e6ea"/><text x="34" y="{y+4}" text-anchor="end">{v}%</text>'
for g,n in enumerate(names):
    x=70+g*160
    for i,(k,v) in enumerate(data.items()):
        y=base-v[g]*h/100
        svg+=f'<rect x="{x+i*40}" y="{y}" width="37" height="{base-y}" fill="{colors[i]}"/><text x="{x+i*40+18}" y="{y-5}" text-anchor="middle">{v[g]}</text>'
    svg+=f'<text x="{x+38}" y="{base+18}" text-anchor="middle" font-weight="600">{n}</text>'
for i,k in enumerate(data): svg+=f'<rect x="{250+i*120}" y="{base+32}" width="11" height="11" fill="{colors[i]}"/><text x="{266+i*120}" y="{base+42}">{k}</text>'
svg+='</svg>'
html=f'''<!doctype html><meta charset="utf-8"><style>@page{{size:Letter;margin:.45in}}body{{font:9.6pt/1.33 'Segoe UI';color:#1c2430;margin:0}}h1{{font-size:19pt;line-height:1.2;color:#12325b;margin:0 0 4px}}h2{{font-size:11.5pt;color:#12325b;margin:10px 0 3px}}.s{{color:#5b6675}}svg text{{font:11px 'Segoe UI';fill:#1c2430}}.n{{display:flex;gap:10px;margin:12px 0}}.n div{{flex:1;background:#f1f4f8;border-radius:6px;padding:8px 10px}}.n b{{display:block;font-size:17pt;color:#12325b}}ul{{margin:0;padding-left:18px}}</style>
<h1>AI financial advice mentioned the risk of running out of cash far more often when the forecast showed a negative number</h1>
<div class="s">Lost in the Range: study summary. Aaryaman Chopra and Palash Desarda, independent researchers, USA.</div>
<div class="n"><div><b>4,560</b>model responses collected</div><div><b>310</b>simulated organizations</div><div><b>1,660</b>responses hand-scored by both authors</div><div><b>+41 / +44</b>points, full forecast over figures only</div></div>
<h2>Question</h2>When an AI turns a cash-flow forecast into advice for a small business or non-profit, does the warning that cash could run out survive? We gave openly available language models the same forecast in four cumulative formats and scored whether the advice mentioned the risk.
<h2>Main study (300 organizations, 1,160 responses): share of responses that mention the risk</h2>{svg}
<h2>What it shows</h2><ul><li>Risk mention rose from 38% with figures only to 81% with the full forecast (+41 and +44 points; organization-clustered 95% intervals +34 to +49 and +37 to +51).</li><li>The rise followed the sign of the numbers shown. When the 80% range reached below zero, adding it raised mentions by 51 points. When every number was positive, neither the median nor the range raised mentions significantly; only the stated chance did.</li><li>Most added mentions restated a value from the prompt: responses that mentioned the risk without restating one fell from 32% (figures only) to 7% (full forecast).</li><li>In the pilot (10 organizations, six models), the full forecast raised mentions by +21 and +31 points (exact p = .008 and .004), and by +12 and +15 under the final scoring guide, so we treat it as descriptive.</li></ul>
<h2>Limits</h2><ul><li>All organizations are simulated, and only free models were tested. The raters were the authors (agreement kappa 0.50 in the pilot, 0.74 in the main study).</li><li>The sign of the numbers was observed, not manipulated, so these results are associations. The forecast engine overstated risk on average, and format D can raise warnings where little risk exists.</li><li>Mentioning a risk is not proof that an owner understood it or acted on it.</li></ul>
<h2>Next</h2>Test the negative-number account directly with controlled arms, add independent raters, and study real organizations and owners.'''
open('one.html','w',encoding='utf-8').write(html)
