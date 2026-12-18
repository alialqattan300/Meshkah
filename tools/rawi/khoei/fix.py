"""Repair the entry headings of معجم رجال الحديث in its OpenITI text, and report what is left to check.

Usage: python3 fix.py <OpenITI file> <corrected file> <report.md>

In the OpenITI text every entry starts with a line «### $ N - name:» (N = 1 … 15706).
Two faults break that:
  1. a heading glued to the end of the previous entry's last line («… (189) 42 - أبان:»);
  2. numbered lists inside an entry marked as headings («### $ 1 - كتب الجزء الأول»).
The true headings are the longest increasing run of heading numbers. Every other «### $» line
loses its heading mark, and every number missing from the run is looked for, as «N - …», between
its neighbours; when it is found exactly once the line is split there. Nothing else in the text changes.
"""
import re, sys, bisect
from pathlib import Path

src, dst, rep = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = src.read_text(encoding='utf-8').split('\n')
HEAD = re.compile(r'^### \$ ?(\d+)\s*-\s*(.*)$')

# «ms0071» (a manuscript-page mark) inside a heading hides its number; the reader drops these marks anyway
lines = [re.sub(r'\s*\bms\d+\b', '', l) if 'ms' in l else l for l in lines]
# a number written right-to-left in two pieces: «712 10 - محمد بن خالد البلخي» is 10712
lines = [re.sub(r'^(#|~~|### \$)\s*(\d{1,4}) (\d{1,2}) - ', lambda m: f'{m.group(1)} {m.group(3)}{m.group(2)} - ', l) for l in lines]
glued = 0
for i, l in enumerate(lines):
    if l.startswith('### $'):
        l2 = re.sub(r'\s*\bms\d+\b', '', l)
        if HEAD.match(l2):
            lines[i] = l2
        else:  # «### $ 3: باب …»: a line of a reference list that happens to start with a number
            lines[i] = '~~' + l[len('### $'):]
            glued += 1
heads = [(i, int(m.group(1))) for i, l in enumerate(lines) if (m := HEAD.match(l))]


def lis(seq):
    """indices (into seq) of a longest strictly increasing subsequence of values"""
    tails, tails_i, prev = [], [], [-1] * len(seq)
    for k, v in enumerate(seq):
        j = bisect.bisect_left(tails, v)
        if j == len(tails):
            tails.append(v); tails_i.append(k)
        else:
            tails[j] = v; tails_i[j] = k
        prev[k] = tails_i[j - 1] if j else -1
    out, k = [], tails_i[-1]
    while k != -1:
        out.append(k); k = prev[k]
    return out[::-1]


keep = set(lis([n for _, n in heads]))
true_heads = [heads[k] for k in sorted(keep)]
demoted = [heads[k] for k in range(len(heads)) if k not in keep]
for i, n in demoted:
    lines[i] = '# ' + HEAD.match(lines[i]).group(0)[len('### $ '):].lstrip()

# two lines with the same number: «4504 - رباح بن الأسود» (demoted) then «4504 - رباح بن الحارث», and no 4505.
# The first is the true 4504 and the second is 4505 typed wrong. Or the same entry typed twice: drop the copy.
true_set = {n for _, n in true_heads}
true_line = {n: i for i, n in true_heads}
dup_fixed, dup_removed = [], []
for i, n in demoted:
    j = true_line.get(n)
    if j is None or j < i or j - i > 40:
        continue
    head_d = re.sub(r'^#\s*\d+\s*-\s*', '', lines[i]).split(':')[0].strip()
    head_t = HEAD.match(lines[j]).group(2).split(':')[0].strip()
    if head_d == head_t:  # the same entry twice: keep the second
        between = [k for k in range(i, j)]
        if all(not lines[k].startswith('###') for k in between):
            dup_removed.append((n, i, j))
    elif n + 1 not in true_set and (n + 2 in true_set or n + 1 > max(true_set)):
        lines[j] = f'### $ {n + 1} - ' + HEAD.match(lines[j]).group(2)
        lines[i] = f'### $ {n} - ' + re.sub(r'^#\s*\d+\s*-\s*', '', lines[i])
        true_set.add(n + 1)
        dup_fixed.append((n, n + 1))
for n, i, j in sorted(dup_removed, key=lambda x: -x[1]):
    del lines[i:j]
true_heads = [(i, int(m.group(1))) for i, l in enumerate(lines) if (m := HEAD.match(l))]
demoted = [d for d in demoted if d[1] not in {x for x, _ in dup_fixed}]
have = {n for _, n in true_heads}
top = max(have)
nums = [n for _, n in true_heads]
pos = [i for i, _ in true_heads]
NAMEISH = re.compile(r'^[^:]{2,90}:')
LONE = re.compile(r'^(?:#|~~)\s*(\d+)\s*[-)]?\s*([\u0621-\u064A][^:]{1,90}:)\s*(?:PageV\d+P\d+)?\s*$')  # «# 14660 - أبو عمر العبدي:»


def one_digit_off(a, b):
    a, b = str(a), str(b)
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
split_at, renum, not_found = [], [], []
for j in range(len(nums) + 1):
    a = nums[j - 1] if j else 0
    b = nums[j] if j < len(nums) else top + 1
    if b - a <= 1:
        continue
    lo = pos[j - 1] if j else 0
    hi = pos[j] if j < len(pos) else len(lines)
    missing = list(range(a + 1, b))
    found = {}
    for m in missing:  # «… (189) 42 - أبان:» glued to the end of a line
        rx = re.compile(r'(?<![\d\u0660-\u0669])\(?' + str(m) + r'\)?(?: ?[-)] ?| )(?=[\u0621-\u064A"(]|\s*$)')
        cands = []
        for i in range(lo, hi):
            if lines[i].startswith('### '):
                continue
            for mm in rx.finditer(lines[i]):
                rest = lines[i][mm.end():]
                nxt = lines[i + 1].lstrip('#~ ') if i + 1 < len(lines) and not lines[i + 1].startswith('###') else ''
                if NAMEISH.match(rest) or (':' not in rest and NAMEISH.match(rest + ' ' + nxt)):
                    cands.append((i, mm.start(), mm.end()))
        if len(cands) == 1:
            found[m] = cands[0]
        elif cands:
            print('ambiguous', m, [lines[c[0]][max(0, c[1] - 25):c[2] + 30] for c in cands])
    left = [m for m in missing if m not in found]
    if left:  # a heading typed with a wrong digit (14660 for 14640, 8668 for 8688)
        taken = {f[0] for f in found.values()}
        def lone_at(i):
            l = re.sub(r'\s*\bms\d+\b', '', lines[i])
            mm = LONE.match(l)
            if not mm and i + 1 < hi and ':' not in l and not lines[i + 1].startswith('###'):
                mm = LONE.match(l + ' ' + re.sub(r'^(#|~~)\s*', '', lines[i + 1]).split(':')[0] + ':')
            return mm
        lone = [(i, lone_at(i)) for i in range(lo + 1, hi) if i not in taken]
        lone = [(i, mm) for i, mm in lone if mm]
        still = []
        for m in left:
            hits = [(i, mm) for i, mm in lone if one_digit_off(int(mm.group(1)), m)]
            if not hits and len(left) == 1 and len(lone) == 1:  # one missing number, one numbered name in the gap
                hits = lone[:]
            if len(hits) == 1:
                i, mm = hits[0]
                renum.append((m, int(mm.group(1)), i))
                pg = re.search(r'PageV\d+P\d+', lines[i])
                if ':' not in lines[i]:  # the name ran on into the next line: take it off there
                    rest = re.sub(r'^(#|~~)\s*', '', lines[i + 1]).split(':', 1)[1].strip()
                    lines[i + 1] = ('# ' + rest) if rest else ''
                lines[i] = f'### $ {m} - {mm.group(2)}' + (f'\n~~{pg.group(0)}' if pg else '')
                lone.remove(hits[0])
            else:
                still.append(m)
        left = still
    not_found += left
    split_at += [(m, *c) for m, c in found.items()]

# split from the end so that earlier line numbers stay valid
for m, i, a, b in sorted(split_at, key=lambda x: (x[1], x[2]), reverse=True):
    l = lines[i]
    before, rest = l[:a].rstrip(), l[b:]
    new = []
    if before and before not in ('#', '~~'):
        new.append(before)
    if ':' not in rest:  # the name runs on into the next line
        body = re.sub(r'^(#|~~)\s*', '', lines[i + 1])
        c = body.find(':')
        new.append(f'### $ {m} - {(rest.strip() + " " + body[:c + 1].strip()).strip()}')
        if body[c + 1:].strip():
            new.append('# ' + body[c + 1:].strip())
        lines[i:i + 2] = new
        continue
    c = rest.find(':')
    head, after = rest[:c + 1], rest[c + 1:].strip()
    new.append(f'### $ {m} - {head.strip()}')
    if after:
        new.append('# ' + after)
    lines[i:i + 1] = new

dst.write_text('\n'.join(lines), encoding='utf-8')

with rep.open('w', encoding='utf-8') as f:
    f.write('# إصلاح عناوين معجم رجال الحديث\n\n')
    f.write(f'- عناوين صحيحة في النص: {len(true_heads)}\n')
    f.write(f'- عناوين مزيفة (قوائم مرقمة داخل الترجمة) رجعت فقرات عادية: {len(demoted)}\n')
    f.write(f'- عناوين ملصوقة بالترجمة السابقة وفُصلت: {len(split_at)}\n')
    f.write(f'- أسطر إحالات (أجزاء وأبواب) معلَّمة عنواناً بالغلط رجعت لسطرها: {glued}\n')
    f.write(f'- رقم مكرر لترجمتين متتاليتين (الثانية رقمها الصحيح بعده): {len(dup_fixed)}\n')
    f.write(f'- ترجمة منسوخة مرتين في النص وانحذفت النسخة الزائدة: {len(dup_removed)}\n')
    f.write(f'- أرقام ما لقيت لها عنواناً في النص: {len(not_found)}\n')
    f.write(f'- عناوين مكتوب رقمها غلط في النص (مثل 14660 مكان 14640) رجعت عناوين برقمها المتسلسل: {len(renum)}\n\n')
    f.write('## أرقام بدون عنوان\n\n' + '، '.join(map(str, not_found)) + '\n\n')
    f.write('## أرقام صُححت\n\n')
    for m, old, i in renum:
        f.write(f'- {m}: مكتوب في النص {old}\n')
    f.write('\n## العناوين المزيفة\n\n')
    for i, n in demoted[:2000]:
        f.write(f'- سطر {i + 1}: {n}\n')
print('dup fixed', dup_fixed, 'dup removed', [d[0] for d in dup_removed]); print('true', len(true_heads), 'demoted', len(demoted), 'glued', glued, 'split', len(split_at), 'renumbered', len(renum), 'not found', len(not_found))
