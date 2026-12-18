"""Redo the rulings of data/rawi.json from the entries it already holds, with build.py's current rules.

build.py needs entries.json (the parsed OpenITI books) to run. When only the ruling rules change, this script
reads the text of every entry from rawi.json itself, takes the ruling code (sections 3 and the verdict) straight
out of build.py, and writes the new ruling, verdict, note and sect labels. Names, groups, entries and links stay.

    python3 tools/rawi/rerule.py data/rawi.json
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
src = (HERE / 'build.py').read_text(encoding='utf-8')
lines = src.split('\n')
head = '\n'.join(l for l in lines[:lines.index('# ---------- 1. tidy entries and give each a name ----------')] if 'entries.json' not in l)
rules = src[src.index('# ---------- 3. rulings ----------'):src.index('# ---------- 4. teachers')]
verdict = src[src.index('BOOK_ORDER = list(BOOK_INFO)'):src.index('# ---------- 4b.')]
ns = {'__file__': str(HERE / 'build.py')}
exec(head + '\n' + rules + '\n' + verdict, ns)
sys.path.insert(0, str(HERE))
import salam  # noqa: E402
import split  # noqa: E402
import fixes  # noqa: E402
sys.path.insert(0, str(HERE / 'khoei'))
from merge import own_verdict  # noqa: E402


def redo(d):
    rul = []
    for x in d['e']:
        e = {'book': x['b'], 'text': x['t'], 'section': x['s'] or '', 'n': x['n']}
        for r in ns['rulings_for'](e):
            r['b'] = x['b']
            rul.append(r)
        for (book, frag), (lab, kind) in ns['SECTION_VERDICT'].items():
            if x['b'] == book and frag in e['section']:
                rul.append({'t': lab, 'k': kind, 'b': book, 'c': '', 'w': '', 'sec': 1})
    rul = split.own_rulings(d['name'], rul)
    rul = fixes.own_rulings(d['name'], rul)
    v, note = fixes.own_verdict(d['name'], *ns['verdict_of'](rul))
    seen, uniq = set(), []
    for r in rul:
        if (r['t'], r['b']) not in seen:
            seen.add((r['t'], r['b']))
            uniq.append(r)
    d['v'], d['vn'], d['r'] = v, note, uniq
    d['m'] = sorted({r['t'] for r in uniq if r['k'] == 'madhhab' and ns['sect_counts'](r)})


if __name__ == '__main__':
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding='utf-8'))
    for d in data['n']:
        redo(d)
    salam.apply(data['n'])
    for d in data['n']:
        own_verdict(d)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
