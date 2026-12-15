"""Batches of the hadiths of الكافي، الفقيه، التهذيب، الاستبصار that have no tashkeel yet (not in tv/), in that order,
for the AI to vocalize: $AITK/in/bNN.jsonl, about 75k characters each (one batch ≈ 175 hadiths ≈ half a million tokens).
Then one agent per batch follows PROMPT.md, check.py checks it and merge.py puts it into data/hadith/<book>/tv
(listed under "ai" so the page says the tashkeel is the AI's).

    AITK=/path/to/work python3 make_batches.py [books…]
"""
import json, os, sys
WORK = os.environ.get('AITK', '/home/claude/aitk')
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'data', 'hadith')
books = sys.argv[1:] or ['kafi', 'faqih', 'tahdhib', 'istibsar']
idx = json.load(open(os.path.join(R, 'index.json'), encoding='utf-8'))
items = []
for b in books:
    for v in idx['books'][b]['vols']:
        d = json.load(open(f'{R}/{b}/v{int(v):02d}.json', encoding='utf-8'))
        tp = f'{R}/{b}/tv/v{int(v):02d}.json'
        tv = json.load(open(tp, encoding='utf-8'))['h'] if os.path.exists(tp) else {}
        items += [{'id': f"{b}-{v}-{h['i']}", 't': h['t']} for h in d['h'] if str(h['i']) not in tv]
os.makedirs(f'{WORK}/in', exist_ok=True); os.makedirs(f'{WORK}/out', exist_ok=True)
batches, cur, n = [], [], 0
for it in items:
    if n + len(it['t']) > 75000 and cur: batches.append(cur); cur, n = [], 0
    cur.append(it); n += len(it['t'])
if cur: batches.append(cur)
for k, bt in enumerate(batches):
    with open(f'{WORK}/in/b{k:02d}.jsonl', 'w', encoding='utf-8') as f:
        for it in bt: f.write(json.dumps(it, ensure_ascii=False) + '\n')
print(len(items), 'hadiths in', len(batches), 'batches')
