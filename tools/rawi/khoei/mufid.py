"""al-Khoei's opinion of each entry of معجم رجال الحديث, from الجواهري's «المفيد من معجم رجال الحديث».

al-Khoei argues his opinion across pages of an entry, so it cannot be picked out of his text by rule.
His student محمد الجواهري summed up every entry in a few dash-separated parts («… - ضعيف جزما أو لم تثبت
وثاقته - له كتاب - …»). Each summary starts with three entry numbers (Najaf, Beirut and the 24-volume
edition); the third is the number used in OpenITI's text of the معجم and in data/rawi.json.

Source: OpenITI 1450AH data/1450MuhammadJawahiri/1450MuhammadJawahiri.MufidMinMucjamRijal/
        1450MuhammadJawahiri.MufidMinMucjamRijal.Shia003021-ara1
Usage:  python3 mufid.py <that file> <out opinions.json>
Output: {"<n>": {"v": label, "k": kind, "c": the part that says it, "s": the whole summary}}
"""
import json, re, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
body = src.read_text(encoding='utf-8').split('#META#Header#End#', 1)[1]
MARKS = re.compile(r'~:section:|<[^>]*>|\bms\d+\b|PageV\w+|ج \d+ [نبط](?= |$)')

# paragraphs, with the ~~ continuation lines joined
paras, cur = [], ''
for ln in body.splitlines():
    s = ln.strip()
    if not s:
        continue
    if s.startswith('~~'):
        cur += ' ' + s[2:].strip()
        continue
    if cur:
        paras.append(cur)
    cur = s.lstrip('#').strip()
paras.append(cur)
text = '\n'.join(re.sub(r'\s+', ' ', MARKS.sub(' ', p)).strip() for p in paras)

HEAD = re.compile(r'(?:^|\s)(\d{1,5}) - (\d{1,5}) - (\d{1,5}) - ([^:\n]{2,120}?):')
heads = list(HEAD.finditer(text))

LABELS = [  # first match wins, so the stronger or more specific words come first; praise alone waits for the rest
    (r'ضعيف(?!ة)|كذاب|وضاع|ملعون|غال(?![\u0621-\u064A])|لا يعتمد على|لا يمكن الاعتماد', 'ضعيف', 'jarh'),
    (r'لم تثبت وثاقت|لم يثبت توثيق|لا دليل على (?:وثاقت|حسن)|غير موثق|ليس بثقة|غير ثقة|لا يمكن (?:الحكم ب|إثبات )?وثاقت|متعارض|تعارض', 'لم تثبت وثاقته', 'majhul'),
    (r'مجهول|مهمل', 'مجهول', 'majhul'),
    (r'لا ينبغي الشك في وثاقت|لا إشكال في وثاقت|ثقة|ثقتان|ثقات|وثاقته ثابتة|موثق|ثبتت وثاقت', 'ثقة', 'tawthiq'),
    (r'حسن|ممدوح|جليل|من الحسان|ممن يعتمد', 'ممدوح', 'madh'),
]
LAB_RX = [(re.compile(r'(?<![\u0621-\u064A])(?:' + rx + r')'), lab, kind) for rx, lab, kind in LABELS]
REF = r'(?:الثقة|الضعيف|المجهول|الممدوح|المتعارض|الذي لم تثبت وثاقته)'
SAME = re.compile(r'(?:متحد(?:\s*\(\d+\))?\s+مع|وهو|هو|بعنوان|ترجمته بعنوان)\s+([^-]{2,90}?)[\s"«]+(' + REF + r')(?![\u0621-\u064A])')
REF_LAB = {'الثقة': ('ثقة', 'tawthiq'), 'الضعيف': ('ضعيف', 'jarh'), 'المجهول': ('مجهول', 'majhul'),
           'الممدوح': ('ممدوح', 'madh'), 'المتعارض': ('لم تثبت وثاقته', 'majhul'), 'الذي لم تثبت وثاقته': ('لم تثبت وثاقته', 'majhul')}

ops = {}
for k, h in enumerate(heads):
    n = int(h.group(3))
    end = heads[k + 1].start() if k + 1 < len(heads) else len(text)
    summ = re.split(r'\n\s*باب ', text[h.end():end])[0].strip()  # the heading of the next letter is not his
    summ = re.sub(r'\s*"\s*[\u0621-\u064A] - [\u0621-\u064A]\s*"\s*', ' ', summ).strip()  # «" أ - ب "» letter marks
    parts = [p.strip(' .') for p in re.split(r'\s-\s|\s-$|^-\s', summ) if p.strip(' .')]
    hit = None
    for p in parts:
        if re.match(r'^(?:طريق|وطريق|طريقه|طرق|له كتاب|من أصحاب)', p):
            continue
        own = SAME.sub(' ', p)  # take out what is said of the man he is one with
        own = re.sub(r'(?:الآتي|المتقدم|لاحقه|سابقه)[^-]*', ' ', own)
        own = re.sub(r'طريق[^-]*', ' ', own)
        concl = re.search(r'(?:فهو|فالرجل|فيكون)\s+(.{0,40})$', own)  # «… إلا أنها ضعيفة فهو مجهول»
        if concl:
            own = concl.group(1)
        for rx, lab, kind in LAB_RX:
            mm = rx.search(own)
            if mm:
                c = p
                if len(c) > 160:  # the words around the verdict
                    w = p.find(mm.group(0))
                    lo = max(0, w - 70)
                    c = ('…' if lo else '') + p[lo:lo + 160].strip() + ('…' if lo + 160 < len(p) else '')
                # praise gives way to «ثقة» or «ضعيف», and to a bare «مجهول» when the praise was only «جليل»/«حسن»
                if not hit or (hit[1] == 'madh' and (kind in ('tawthiq', 'jarh') or (len(own.strip()) <= 16 and 'ممدوح' not in hit[2]))):
                    hit = (lab, kind, c)
                break
        if hit and hit[1] != 'madh':  # praise («جليل القدر») gives way to a «ثقة» or a «ضعيف» further on
            break
    if not hit:  # «متحد مع آدم بن المتوكل الثقة المتقدم 10»
        m = SAME.search(summ)
        if m:
            lab, kind = REF_LAB[m.group(2)]
            hit = (lab, kind, m.group(0), 1)
    ops[str(n)] = {'v': hit[0], 'k': hit[1], 'c': hit[2][:220]} if hit else {}
    if hit and len(hit) > 3:
        ops[str(n)]['ref'] = 1  # his opinion of the man this entry is one with
    ops[str(n)]['s'] = summ[:600]
    ops[str(n)]['name'] = h.group(4).strip()

out.write_text(json.dumps(ops, ensure_ascii=False), encoding='utf-8')
import collections
print(len(heads), len(ops), collections.Counter(o.get('v', '-') for o in ops.values()).most_common())
