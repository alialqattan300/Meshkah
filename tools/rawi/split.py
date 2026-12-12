"""Two men the name grouping put on one page, and how to tell their entries apart.

علي بن حسان الواسطي (ثقة) and علي بن حسان بن كثير الهاشمي (ضعيف، غالٍ، واقفي) share a name, so the grouping in
build.py put both on one page and the Hashimi's weakening showed as the Wasiti's verdict. Each rule names the man who
keeps the page («keep») and the other man («other»); an entry goes to the other man when the start of its text names him,
and الكشي's narration, which speaks of both, goes to both.

build.py calls split_groups() before it assembles the narrators. On an existing data/rawi.json run
    python3 tools/rawi/split.py data/rawi.json
then tools/rawi/rerule.py, to redo the two pages' rulings.
"""
import json, re, sys
from pathlib import Path

SPLITS = [
    {'keep': 'علي بن حسان الواسطي أبو الحسين القصير',
     'other': 'علي بن حسان بن كثير الهاشمي',
     # the start of an entry that is about the other man
     'other_head': r'الهاشمي|حسان بن كثير|مولى لهم|فيه ما مر في عمه',
     'keep_head': r'الواسطي|المنمس',
     # inside an entry: the words that point at each man
     'other_mark': r'الذي عندنا|عمه عبد الرحما?ن|الهاشمي',
     'keep_mark': r'الواسطي|المنمس'},
]
HEAD = 140


def side(rule, book, text):
    """'keep', 'other' or 'both' for one entry"""
    h = text[:HEAD]
    o = re.search(rule['other_head'], h)
    k = re.search(rule['keep_head'], h)
    if book == 'kashshi' and re.search(rule['keep_head'], text) and re.search(r'عمه عبد الرحمن|الهاشمي', text):
        return 'both'
    if o and not (k and k.start() < o.start()):
        return 'other'
    return 'keep'


def own_rulings(who, rul):
    """the entries that speak of both men («أما الواسطي فهو ثقة، وأما الذي عندنا… فهو كذاب») give each man his own words:
    a ruling goes to the man named last before it. who is a group key from split_groups() or a narrator's name."""
    for i, rule in enumerate(SPLITS):
        if who in (f'split{i}:keep', rule['keep']):
            mine, theirs = rule['keep_mark'], rule['other_mark']
        elif who in (f'split{i}:other', rule['other']):
            mine, theirs = rule['other_mark'], rule['keep_mark']
        else:
            continue
        out = []
        for r in rul:
            c, w = r.get('c', ''), r.get('w', '')
            at = c.find(w) if w else -1
            if at > 0:
                last = lambda rx: max((m.start() for m in re.finditer(rx, c[:at])), default=-1)
                if last(theirs) > last(mine):
                    continue
            out.append(r)
        return out
    return rul


def split_groups(groups, dname, norm):
    """build.py: put the entries of each pair on two groups, before the narrators are assembled"""
    for i, rule in enumerate(SPLITS):
        base = norm(' '.join(rule['keep'].split()[:3]))
        names = {norm(rule['keep']), norm(rule['other']), base}
        keys = [k for k, n in dname.items() if n in names or n.startswith(norm(rule['keep']))]
        if not keys:
            continue
        pool = [e for k in keys for e in groups.pop(k)]
        for k in keys:
            dname.pop(k)
        ke = [e for e in pool if side(rule, e['book'], e['text']) in ('keep', 'both')]
        oe = [e for e in pool if side(rule, e['book'], e['text']) in ('other', 'both')]
        for tag, es, nm in (('keep', ke, rule['keep']), ('other', oe, rule['other'])):
            if es:
                groups[f'split{i}:{tag}'] = es
                dname[f'split{i}:{tag}'] = norm(nm)


def split_rawi(data):
    """move the entries of rawi.json between the pages; the other man takes the page of the bare name if there is one"""
    n = data['n']
    for rule in SPLITS:
        keep = next(d for d in n if d['name'] == rule['keep'])
        other = next((d for d in n if d['name'] in (rule['other'], ' '.join(rule['keep'].split()[:3]))), None)
        pool = keep['e'] + (other['e'] if other else [])
        if other is None:
            other = {'name': rule['other'], 'v': '', 'vn': '', 'm': [], 'imams': [], 'teach': [], 'stud': [], 'r': [], 'e': [], 'id': len(n)}
            n.append(other)
        ke, oe = [], []
        for e in pool:
            s = side(rule, e['b'], e['t'])
            if s in ('keep', 'both') and e not in ke:
                ke.append(e)
            if s in ('other', 'both') and e not in oe:
                oe.append(e)
        order = list(data['books'])
        key = lambda e: (order.index(e['b']), e['n'] or 0)
        keep['e'], other['e'], other['name'] = sorted(ke, key=key), sorted(oe, key=key), rule['other']
        yield keep, other


if __name__ == '__main__':
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding='utf-8'))
    for keep, other in split_rawi(data):
        print(keep['id'], keep['name'], len(keep['e']), '|', other['id'], other['name'], len(other['e']))
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
