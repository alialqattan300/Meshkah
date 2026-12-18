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
- The older tools/rawi/khoei.py (PR 49) gave pages of their own to some of his entries. Those pages keep their
  numbers: an entry of the same heading fills its page again; a page left over points to its entry's page («to»),
  and one that was never a man («كتب الجزء الأول», a numbered list taken for a heading) is marked «gone».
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

BOOK = {'title': 'معجم رجال الحديث للسيد الخوئي', 'by': 'السيد الخوئي', 'd': 1413}
VERDICT = {'ثقة': 'ثقة', 'ضعيف': 'ضعيف', 'مجهول': 'مجهول', 'لم تثبت وثاقته': 'مجهول', 'ممدوح': 'ممدوح'}
NONE = 'لم يُذكر فيه حكم'
SOURCE = 'نصوص الكتب من مشروع OpenITI المفتوح (github.com/OpenITI)، ورأي السيد الخوئي من تلخيص الشيخ محمد الجواهري «المفيد من معجم رجال الحديث»'
NOTE = 'رأي السيد الخوئي'


def unmerge(data):
    """take out what an earlier run (or the older tools/rawi/khoei.py, PR 49) added. A page that held only
    al-Khoei's entries is kept with its number, empty, for this run to fill again (shared links stay good)"""
    while data['n'] and data['n'][-1].get('ko'):
        data['n'].pop()
    for x in data['n']:
        had = any(e['b'] == 'khoei' for e in x['e'])
        old_n = [e['n'] for e in x['e'] if e['b'] == 'khoei' and e.get('n')]
        if old_n:
            x['_old'] = old_n
        x['e'] = [e for e in x['e'] if e['b'] != 'khoei']
        x['r'] = [r for r in x['r'] if r['b'] != 'khoei']
        if x.pop('kh', None) is not None and x.get('vn') == NOTE:
            x['v'], x['vn'] = NONE, ''
        if had and not x['e']:
            x['slot'] = 1
        if 'to' in x or x.get('gone'):  # left over by an earlier run of this script
            x['slot'] = 1
            x['_prev'] = {k: x.pop(k) for k in ('to', 'gone') if k in x}
    data['books'].pop('khoei', None)


def own_verdict(x):
    """a narrator the older books leave without a verdict takes al-Khoei's (also used by rerule.py)"""
    if x.get('v') in (NONE, None, '') and x.get('kh'):
        for o in sorted(x['kh'], key=lambda o: bool(o.get('ref'))):  # his own words on this man before «متحد مع…»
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

    # the pages an entry may go to, and how well each fits: the same name counts most, then the nisbas
    # and other words of the page's name that his entry also has
    def candidates(e):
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
        cands = [i for i in dict.fromkeys(by_name.get(nn, []) + cands) if not N[i].get('slot')]

        def score(i):
            extra = info[i][2] - set(ch) - {'بن', 'ابن', 'ابي', 'ابو'}
            return len(extra & around) + (2 if info[i][0] == nn else 0)
        return [(score(i), i) for i in cands]

    def choose(e, cs, taken):
        cs = [(s, i) for s, i in cs if i not in taken]
        if len(cs) == 1:
            return cs[0][1]
        if not cs:
            return None
        sc = sorted(((s, -len(N[i]['e']), i) for s, i in cs), reverse=True)
        if sc[0][0] > 0 and sc[0][0] > sc[1][0]:
            return sc[0][2]
        if sc[0][0] == 0 and len(e['text']) > 1500:
            # a long entry of his is about the well-known man of that name, the one most books speak of
            books = sorted(((len({b['b'] for b in N[i]['e']}), i) for _, i in cs), reverse=True)
            if books[0][0] >= 5 and books[0][0] >= 2 * books[1][0]:
                return books[0][1]
        return None

    # Every entry of his is one man. Two of them on one page would show the verdict of one man on another's
    # page («إبراهيم بن إسماعيل» and «إبراهيم بن إسماعيل بن داود» are two men to him), so a page takes one
    # entry: the one of its very name, or the one that fits it best. An entry he says is the same man as
    # another («متحد مع…») may share its page. The others look again among the pages left.
    ops_of = [op_for(e) for e in entries]
    cs_of = [candidates(e) for e in entries]
    pick = [None] * len(entries)
    taken = set()
    todo = list(range(len(entries)))
    for _ in range(6):
        want = defaultdict(list)
        for j in todo:
            i = choose(entries[j], cs_of[j], taken)
            if i is not None:
                want[i].append(j)
        todo = []
        for i, js in want.items():
            fit = {j: dict((b, a) for a, b in cs_of[j])[i] for j in js}
            js.sort(key=lambda j: (fit[j], len(entries[j]['text'])), reverse=True)
            keep = js[0]
            pick[keep] = i
            taken.add(i)
            for j in js[1:]:
                c = norm(ops_of[j].get('c', '')) if ops_of[j] and ops_of[j].get('ref') else ''
                kn = norm(entries[keep]['name'])
                if c and len(kn.split()) >= 3 and re.search(r'(?<![ء-ي])' + re.escape(kn) + r'(?:\s+(?:الثقه|الضعيف|المجهول|الممدوح|المتعارض|الذي)(?![ء-ي])|\s*$)', c):
                    pick[j] = i
                    stats['same man'] += 1
                else:
                    todo.append(j)
        if not todo:
            break
    stats['moved off a shared page'] = sum(1 for j in range(len(entries)) if pick[j] is None and choose(entries[j], cs_of[j], set()) is not None)

    added = []
    for j, e in enumerate(entries):
        o = ops_of[j]
        nn = norm(e['name'])
        ch, _ = chain(nn)
        p = pick[j]
        ent = {'b': 'khoei', 'n': e['n'], 's': f"ج {e['vol']} ص {e['page']}", 'vol': e['vol'], 'a': e.get('a'), 'z': e['z'], 't': ''}
        stats['located'] += 'a' in e
        kh = {'n': e['n'], **({k: o[k] for k in ('v', 'k', 'c', 'ref') if k in o} if o else {})}
        if p is None:
            # the page an earlier run made for this name takes it again, so its number and shared links stay the same
            slot = next((i for k in dict.fromkeys((nn, norm(e.get('hd') or e['name']))) for i in by_name.get(k, [])
                         if N[i].get('slot') and not N[i]['e']), None)
            if slot is not None:
                p = slot
                stats['refilled'] += 1
        if p is None:
            x = {'name': e['name'], 'v': NONE, 'vn': '', 'm': [], 'imams': [], 'teach': [], 'stud': [], 'r': [], 'e': [], 'id': len(N), 'ko': 1}
            N.append(x)
            added.append(x)
            info.append((nn, ch, set(nn.split())))
            by_name[nn].append(x['id'])
            if len(ch) >= 2:
                by2[tuple(ch[:2])].append(x['id'])
            p = x['id']
            stats['new'] += 1
        elif not N[p].get('slot'):
            stats['joined'] += 1
        N[p]['e'].append(ent)
        N[p].setdefault('kh', []).append(kh)
        stats['with opinion'] += bool(o and o.get('v'))
    # a page of the older run that no entry fills now: it points to the page that holds its entry («to»),
    # or, when it was never a man (a numbered list inside an entry taken for a heading), it is gone
    holder = {e['n']: x['id'] for x in N for e in x['e'] if e['b'] == 'khoei'}
    name_of = {e['n']: e['name'] for e in entries}
    left = 0
    for x in N:
        if x.get('slot') and not x['e']:
            left += 1
            to = None
            for n in x.get('_old', []):
                if n in holder and norm(name_of.get(n, '')).split()[:1] == norm(x['name']).split()[:1]:
                    to = holder[n]
                    break
            x.update({'v': NONE, 'vn': '', 'r': [], 'm': [], 'imams': [], 'teach': [], 'stud': []})
            if to is not None:
                x['to'] = to
            elif x.get('_prev'):
                x.update(x['_prev'])
            else:
                x['gone'] = 1
        x.pop('slot', None)
        x.pop('_prev', None)
        x.pop('_old', None)
        own_verdict(x)
    stats['empty pages left'] = left
    n_e = sum(len(x['e']) for x in N)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(dict(stats), 'narrators', len(N), 'entries', n_e)


if __name__ == '__main__':
    main()
