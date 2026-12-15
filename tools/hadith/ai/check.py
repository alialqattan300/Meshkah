"""python3 check.py bNN : compares out/bNN.jsonl with in/bNN.jsonl. Prints missing ids and ids whose text,
harakat removed, is not exactly the input text (every letter, space and punctuation mark must be the same)."""
import json, os, re, sys
WORK = os.environ.get('AITK', '/home/claude/aitk')   # batches: in/, out/
H = re.compile('[ً-ْٰ]')
k = sys.argv[1]
src = {}
for l in open(f'{WORK}/in/{k}.jsonl', encoding='utf-8'):
    o = json.loads(l); src[o['id']] = o['t']
out = {}
try:
    for n, l in enumerate(open(f'{WORK}/out/{k}.jsonl', encoding='utf-8')):
        if not l.strip(): continue
        try: o = json.loads(l); out[o['id']] = o['tv']
        except Exception as e: print('bad json line', n + 1, e)
except FileNotFoundError: pass
bad = [i for i, tv in out.items() if i in src and H.sub('', tv) != H.sub('', src[i])]
missing = [i for i in src if i not in out]
for i in bad[:20]:
    a, b = H.sub('', out[i]), H.sub('', src[i])
    j = next((x for x in range(min(len(a), len(b))) if a[x] != b[x]), min(len(a), len(b)))
    print('MISMATCH', i, 'at char', j, 'yours:', repr(a[max(0, j - 15):j + 15]), 'input:', repr(b[max(0, j - 15):j + 15]))
print(f'{len(out)}/{len(src)} written, {len(bad)} mismatched, {len(missing)} missing')
if missing: print('missing:', ' '.join(missing[:40]))
