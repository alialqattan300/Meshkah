"""Add معجم رجال الحديث للسيد الخوئي to data/rawi.json without rebuilding it.

    python3 tools/rawi/khoei.py <folder with khoei.txt> data/rawi.json

khoei.txt is OpenITI's 1425AH/data/1413TajDinKhui/1413TajDinKhui.MucjamRijal/1413TajDinKhui.MucjamRijal.Shia002992Vols-ara1.
Each of his entries joins the narrator page with the same name, or with the one longer name that begins with it
(«أبان بن تغلب» → «أبان بن تغلب بن رباح…»), or with a name he equates it to («= آدم بن إسحاق»). Two of his
entries under one name are two men, so those join only by the rest of the name he gives («: ابن داود الفحام») or by «=». An entry that
matches no page, or more than one, gets a page of its own at the end of the list, so no narrator changes number.
His rulings come from build.py's khoei_rulings (his own conclusion only), and the verdict of every page he
joins is worked out again with rerule.py.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
src_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.argv = [sys.argv[0], str(src_dir)]
import parse  # noqa: E402
import rerule  # noqa: E402
import salam  # noqa: E402

ns = rerule.ns
norm, BOOK_INFO, khoei_cap = ns['norm'], ns['BOOK_INFO'], ns['khoei_cap']
SON = {'بن', 'ابن', 'بنت'}
IMAMS = [(r'رسول الله|النبي', 'رسول الله ﷺ'), (r'أمير المؤمنين|علي عليه السلام', 'أمير المؤمنين علي (ع)'),
         (r'الحسن عليه السلام|الحسن بن علي عليهما', 'الإمام الحسن (ع)'), (r'الحسين عليه السلام', 'الإمام الحسين (ع)'),
         (r'السجاد|علي بن الحسين', 'الإمام السجاد (ع)'), (r'الباقر', 'الإمام الباقر (ع)'), (r'الصادق', 'الإمام الصادق (ع)'),
         (r'الكاظم', 'الإمام الكاظم (ع)'), (r'الرضا', 'الإمام الرضا (ع)'), (r'الجواد', 'الإمام الجواد (ع)'),
         (r'الهادي', 'الإمام الهادي (ع)'), (r'العسكري', 'الإمام العسكري (ع)')]


def imams_in(text):
    """«من أصحاب الصادق عليه السلام، رجال الشيخ»: the Imams رجال الشيخ lists him under, as he quotes it"""
    found = []
    for m in re.finditer(r'من أصحاب ([^،.:]{2,60})', text):
        for rx, nm in IMAMS:
            if re.search(rx, m.group(1)) and nm not in found:
                found.append(nm)
    return found


def main():
    data = json.loads(out.read_text(encoding='utf-8'))
    if 'khoei' in data['books']:
        sys.exit('معجم رجال الحديث موجود في الملف من قبل')
    pages = data['n']
    by = {}
    for d in pages:
        by.setdefault(norm(d['name']), []).append(d['id'])
    longer = {}
    for nm in by:
        tk = nm.split()
        for i in range(3, len(tk)):
            longer.setdefault(' '.join(tk[:i]), set()).add(nm)

    def find(name, loose=True):
        k = norm(name)
        if not k:
            return None
        if k in by:
            return by[k]
        c = longer.get(k, set())
        if loose and len(c) == 1:
            nm = next(iter(c))
            if nm.split()[len(k.split())] not in SON:
                return by[nm]
        return None

    ents = parse.parse_khoei()
    # two of his entries under one name are two men: they join a page only by the rest of the name or by «=»
    twice = {k for k, n in Counter(norm(e['name']) for e in ents).items() if n > 1}
    touched, added, joined = set(), 0, 0
    for e in ents:
        rest = e['text'].split(':', 1)[1] if ':' in e['text'] else ''
        aliases = [re.sub(r'\([^)]*\)', ' ', a).strip() for a in re.findall(r'=\s*([^=.:]{3,60}?)\s*(?==|\.|$)', rest[:300])]
        alone = norm(e['name']) not in twice
        hit = find(e['full']) if e['full'] != e['name'] else None
        if hit is None and alone:
            hit = find(e['name'])
        if hit is None:
            for a in aliases:
                hit = find(a, loose=False)
                if hit:
                    break
        entry = {'b': 'khoei', 'n': e['n'], 's': e['section'], 't': khoei_cap(e['text'])}
        if hit and len(hit) == 1:
            d = pages[hit[0]]
            d['e'].append(entry)
            for im in imams_in(e['text']):
                if im not in d['imams']:
                    d['imams'].append(im)
            joined += 1
        else:
            d = {'name': e['full'], 'v': '', 'vn': '', 'm': [], 'imams': imams_in(e['text']), 'teach': [], 'stud': [],
                 'r': [], 'e': [entry], 'id': len(pages)}
            pages.append(d)
            if alone or e['full'] != e['name']:
                by.setdefault(norm(d['name']), []).append(d['id'])
            added += 1
        touched.add(d['id'])
    for i in touched:
        rerule.redo(pages[i])
    salam.apply([pages[i] for i in touched])
    data['books']['khoei'] = {'title': BOOK_INFO['khoei'][0], 'by': BOOK_INFO['khoei'][1], 'd': BOOK_INFO['khoei'][2]}
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'{len(ents)} ترجمة: {joined} انضمت لصفحات موجودة، و{added} صفحة جديدة')


if __name__ == '__main__':
    main()
