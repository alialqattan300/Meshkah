"""Mechanical checks on the corrected text of معجم رجال الحديث; fixes the few that are safe.

Usage: python3 check.py <corrected file> <report.md>   (the file is rewritten in place)
Safe fixes: a doubled small word («عن عن», «بن بن»), a page mark glued between two letters.
Everything else is only listed in the report for a human to look at against the printed book.
"""
import re, sys, collections
from pathlib import Path

p, rep = Path(sys.argv[1]), Path(sys.argv[2])
t = p.read_text(encoding='utf-8')
fixed = collections.Counter()

# 1. a doubled small word
SMALL = 'عن|بن|في|من|إلى|على|روى|وروى|و'
def dbl(m):
    fixed['كلمة مكررة: ' + m.group(1)] += 1
    return m.group(1)
t = re.sub(r'(?<![\u0621-\u064A])(' + SMALL + r')(?:\s+\1)(?![\u0621-\u064A])', dbl, t)

# 2. a page mark glued inside a word: «الحس PageV03P010 ين»
def glue(m):
    fixed['علامة صفحة داخل كلمة'] += 1
    return m.group(1) + m.group(3) + ' ' + m.group(2)
t = re.sub(r'([\u0621-\u064A])(PageV\d+P\d+)([\u0621-\u064A]+)', glue, t)
p.write_text(t, encoding='utf-8')

# report only
body = t.split('#META#Header#End#', 1)[-1]
entries = re.split(r'^### \$ (\d+) - ', body, flags=re.M)
notes = collections.defaultdict(list)
for k in range(1, len(entries) - 1, 2):
    n, e = int(entries[k]), entries[k + 1]
    txt = re.sub(r'PageV\w+|~:section:|<[^>]*>|EDITOR|ENDNOTES', '', e)
    if txt.count('(') != txt.count(')'):
        notes['قوس ناقص'].append(n)
    if txt.count('"') % 2:
        notes['علامة تنصيص ناقصة'].append(n)
    if re.search(r'[A-Za-z]{2,}', re.sub(r'~~|#', '', txt)):
        notes['حروف لاتينية'].append(n)
    if re.search(r'[\u0621-\u064A]\d|\d[\u0621-\u064A]', txt):
        notes['رقم ملتصق بكلمة'].append(n)
    if len(re.sub(r'\s+', ' ', re.sub(r'[#~]', '', txt)).strip()) < 8:
        notes['ترجمة فاضية أو قصيرة جداً'].append(n)
    head = e.split('\n', 1)[0]
    if len(head.split()) > 16:
        notes['عنوان طويل (قد يكون فيه نص من الترجمة)'].append(n)

with rep.open('w', encoding='utf-8') as f:
    f.write('# فحص نص معجم رجال الحديث\n\n## صُحح آلياً\n\n')
    for k, v in fixed.most_common():
        f.write(f'- {k}: {v}\n')
    f.write('\n## للمراجعة مع المطبوع (أرقام التراجم)\n\n')
    for k, v in notes.items():
        f.write(f'### {k} ({len(v)})\n\n' + '، '.join(map(str, v[:400])) + (' …' if len(v) > 400 else '') + '\n\n')
print(dict(fixed), {k: len(v) for k, v in notes.items()})
