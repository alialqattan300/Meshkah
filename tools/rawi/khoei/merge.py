"""Add معجم رجال الحديث of al-Khoei to data/rawi.json, with his opinion of every narrator.

    python3 merge.py <data/rawi.json> <entries.json from parse.py> <opinions.json from mufid.py> <data/classics/mujam_khoei>

- Every entry of the معجم joins the narrator of the same name (the same chain of fathers, and the
  nisbas in his entry to tell two men of the same name apart); an entry that matches nobody becomes a
  new narrator at the end of the list, so the ids of the old ones do not move.
- Each narrator gets an entry {"b": "khoei", "n", "s": "ج 1 ص 130", "vol", "a": [page, char], "z": [page, char], "t": ""}:
  the text is not copied into rawi.json (it would double it); the page cuts it out of data/classics/mujam_khoei/vNNN.json,
  from "a" (the line «N - name:») to "z" (the next entry's line, or the end of the volume), pages counted from 0.
- "kh": al-Khoei's opinion, one item per entry of his: {"n", "v", "k", "c", "ref"}; see mufid.py.
- A narrator the older books say nothing about takes al-Khoei's opinion as his verdict (vn says so).
Running it again first takes out what an earlier run added, so it can follow build.py or rerule.py.
"""
import json, re, sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
src = (HERE / 'build.py').read_text(encoding='utf-8')
lines = src.split('\n')
head = '\n'.join(l for l in lines[:lines.index('# ---------- 1. tidy entries and give each a name ----------')] if 'entries.json' not in l)
ns = {'__file__': str(HERE / 'build.py')}
exec(head, ns)
norm, chain = ns['norm'], ns['chain']

BOOK = {'title': 'معجم رجال الحديث للسيد الخوئي', 'by': 'السيد الخوئي', 'd': 1411}
VERDICT = {'ثقة': 'ثقة', 'ضعيف': 'ضعيف', 'مجهول': 'مجهول', 'لم تثبت وثاقته': 'مجهول', 'ممدوح': 'ممدوح'}
NONE = 'لم يُذكر فيه حكم'
SOURCE = 'نصوص الكتب من مشروع OpenITI المفتوح (github.com/OpenITI)، ورأي السيد الخوئي من تلخيص الشيخ محمد الجواهري «المفيد من معجم رجال الحديث»'
NOTE = 'رأي السيد الخوئي'


def unmerge(data):
    """take out what an earlier run added"""
    data['n'] = [x for x in data['n'] if not x.get('ko')]
    for x in data['n']:
        x['e'] = [e for e in x['e'] if e['b'] != 'khoei']
        if x.pop('kh', None) is not None and x.get('vn') == NOTE:
            x['v'], x['vn'] = NONE, ''
    data['books'].pop('khoei', None)


def own_verdict(x):
    """a narrator the older books leave without a verdict takes al-Khoei's (also used by rerule.py)"""
    if x.get('v') in (NONE, None, '') and x.get('kh'):
        for o in x['kh']:
            if o.get('v') in VERDICT:
                x['v'], x['vn'] = VERDICT[o['v']], NOTE
                return


def locate(entries, vols_dir):
    """where each entry starts and ends in the volumes of the library («N - name:» lines, in order)"""
    by_vol = defaultdict(list)
    for e in entries:
        by_vol[e['vol']].append(e)
    for v, es in by_vol.items():
        pages = json.loads((vols_dir / f'v{v:03d}.json').read_text(encoding='utf-8'))['pages']
        pi, off = 0, 0
        for e in es:
            first = re.escape(e['name'].split()[0]) if e['name'] else ''
            rx = re.compile(r'(?:^|\n)(' + str(e['n']) + r' - ' + first + r')')
            found = None
            for j in range(pi, len(pages)):
                m = rx.search(pages[j], off if j == pi else 0)
                if m:
                    found = (j, m.start(1))
                    break
            if found:
                e['a'] = list(found)
                pi, off = found[0], found[1] + 1
        last = [len(pages) - 1, len(pages[-1])]
        for k, e in enumerate(es):
            nxt = next((x['a'] for x in es[k + 1:] if 'a' in x), None)
            e['z'] = nxt or last


def nz2(s):
    return ' '.join(norm(s).split()[:3])


def main():
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding='utf-8'))
    entries = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    ops = json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'))
    locate(entries, Path(sys.argv[4]))
    unmerge(data)
    data['books']['khoei'] = BOOK
    data['source'] = SOURCE
    N = data['n']

    # the opinion of each entry: same number in الجواهري's summary, checked by the name
    def op_for(e):
        want = nz2(e['name'])
        for d in [0] + [k for j in range(1, 11) for k in (j, -j)]:
            o = ops.get(str(e['n'] + d))
            if o and o.get('name') and SequenceMatcher(None, want, nz2(o['name'])).ratio() >= (0.75 if d == 0 else 0.9):
                return o
        return None

    # index the narrators by the first two names of the chain
    info, by2 = [], defaultdict(list)
    for i, x in enumerate(N):
        nn = norm(x['name'])
        ch, rest = chain(nn)
        info.append((nn, ch, set(nn.split())))
        if len(ch) >= 2:
            by2[tuple(ch[:2])].append(i)
    by_name = defaultdict(list)
    for i, (nn, _, _) in enumerate(info):
        by_name[nn].append(i)

    stats = defaultdict(int)
    added = []
    for e in entries:
        o = op_for(e)
        nn = norm(e['name'])
        ch, rest = chain(nn)
        around = set(norm(e['text'][:500]).split()) | set(nn.split())
        around |= {w[1:] for w in around if len(w) > 4 and w[0] in 'بوفل'}  # «بالكوفي» → «الكوفي»
        cands = []
        if len(ch) >= 2:
            for i in by2.get(tuple(ch[:2]), []):
                c2 = info[i][1]
                k = min(len(c2), len(ch))
                if c2[:k] == ch[:k]:
                    cands.append(i)
        cands = list(dict.fromkeys(by_name.get(nn, []) + cands))
        pick = None
        if len(cands) == 1:
            pick = cands[0]
        elif cands:
            def score(i):
                extra = info[i][2] - set(ch) - {'بن', 'ابن', 'ابي', 'ابو'}
                return len(extra & around) + (2 if info[i][0] == nn else 0)
            sc = sorted(((score(i), -len(N[i]['e']), i) for i in cands), reverse=True)
            if sc[0][0] > 0 and (len(sc) == 1 or sc[0][0] > sc[1][0]):
                pick = sc[0][2]
            elif sc[0][0] == 0 and len(e['text']) > 1500:
                # a long entry of his is about the well-known man of that name, the one most books speak of
                books = sorted(((len({b['b'] for b in N[i]['e']}), i) for i in cands), reverse=True)
                if books[0][0] >= 5 and books[0][0] >= 2 * books[1][0]:
                    pick = books[0][1]
        ent = {'b': 'khoei', 'n': e['n'], 's': f"ج {e['vol']} ص {e['page']}", 'vol': e['vol'], 'a': e.get('a'), 'z': e['z'], 't': ''}
        stats['located'] += 'a' in e
        kh = {'n': e['n'], **({k: o[k] for k in ('v', 'k', 'c', 'ref') if k in o} if o else {})}
        if pick is None:
            x = {'name': e['name'], 'v': NONE, 'vn': '', 'm': [], 'imams': [], 'teach': [], 'stud': [], 'r': [], 'e': [], 'id': len(N), 'ko': 1}
            N.append(x)
            added.append(x)
            info.append((nn, ch, set(nn.split())))
            by_name[nn].append(x['id'])
            if len(ch) >= 2:
                by2[tuple(ch[:2])].append(x['id'])
            pick = x['id']
            stats['new'] += 1
        else:
            stats['joined'] += 1
        N[pick]['e'].append(ent)
        N[pick].setdefault('kh', []).append(kh)
        stats['with opinion'] += bool(o and o.get('v'))
    for x in N:
        own_verdict(x)
    n_e = sum(len(x['e']) for x in N)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(dict(stats), 'narrators', len(N), 'entries', n_e)


if __name__ == '__main__':
    main()
