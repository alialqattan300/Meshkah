"""merge checked AI tashkeel from out/*.jsonl into data/hadith/<book>/tv/vNN.json (AI entries kept in "ai" too)"""
import json, re, glob, os, sys
WORK = os.environ.get('AITK', '/home/claude/aitk')   # batches: in/, out/
H = re.compile('[ً-ْٰ]')
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'data', 'hadith')
src = {}
for f in glob.glob(WORK + '/in/*.jsonl'):
    for l in open(f, encoding='utf-8'): o = json.loads(l); src[o['id']] = o['t']
by = {}
n = bad = 0
for f in sorted(glob.glob(WORK + '/out/*.jsonl')):
    for l in open(f, encoding='utf-8'):
        if not l.strip(): continue
        o = json.loads(l)
        if o['id'] not in src or H.sub('', o['tv']) != H.sub('', src[o['id']]): bad += 1; continue
        b, v, i = o['id'].split('-'); by.setdefault((b, int(v)), {})[i] = o['tv']; n += 1
for (b, v), hs in by.items():
    p = f'{R}/{b}/tv/v{v:02d}.json'
    d = json.load(open(p, encoding='utf-8'))
    d['h'].update(hs)
    d['ai'] = sorted(set(d.get('ai', [])) | set(hs), key=int)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('merged', n, 'skipped', bad)
