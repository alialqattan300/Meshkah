import json, subprocess, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import fw2vol
O = 'out/classics'
N = 'تقرير بحث الميرزا النائيني'
ORD = {1:'الأول',2:'الثاني',3:'الثالث',4:'الرابع'}
books = [
  ('ajwad_naini', 'أجود التقريرات', 'السيد أبو القاسم الخوئي', 'أصول الفقه', ['ajwad1','ajwad2']),
  ('muniya_naini', 'منية الطالب في حاشية المكاسب', 'الشيخ موسى الخوانساري', 'فقه', ['muniya1','muniya2','muniya3']),
  ('salat_kazimi', 'كتاب الصلاة', 'الشيخ محمد علي الكاظمي الخراساني', 'فقه', ['salat1','salat2']),
  ('makasib_amuli', 'المكاسب والبيع', 'الشيخ محمد تقي الآملي', 'فقه', ['makasib1','makasib2']),
]
idx = []
for book, name, by, cat, pdfs in books:
    os.makedirs(f'{O}/{book}', exist_ok=True)
    for i, p in enumerate(pdfs, 1):
        title = f'{name} - {N} - الجزء {ORD[i]}'
        subprocess.run(['python3', '-I', 'tools/pdf2vol.py', f'pdf/{p}.pdf', f'{O}/{book}/v{i:03d}.json', str(i), title], check=True)
        n = len(json.load(open(f'{O}/{book}/v{i:03d}.json'))['pages'])
        idx.append({'book': book, 'name': name + ' (' + N + ')', 'by': by, 'vol': i, 'title': title, 'pages': n, 'file': f'{book}/v{i:03d}.json', 'cat': cat})
# فوائد الأصول: three printed volumes (ج1-2 in one, ج3, ج4)
fw = [('01', 'الجزء الأول والثاني'), ('03', 'الجزء الثالث'), ('04', 'الجزء الرابع')]
os.makedirs(f'{O}/fawaid_naini', exist_ok=True)
for i, (d, part) in enumerate(fw, 1):
    ps = fw2vol.pages(d)
    title = f'فوائد الأصول - {N} - {part}'
    json.dump({'vol': i, 'title': title, 'pno': [n for n, _ in ps], 'pages': ['\n'.join(t) for _, t in ps]},
              open(f'{O}/fawaid_naini/v{i:03d}.json', 'w', encoding='utf-8'), ensure_ascii=False)
    idx.append({'book': 'fawaid_naini', 'name': 'فوائد الأصول (' + N + ')', 'by': 'الشيخ محمد علي الكاظمي الخراساني', 'vol': i, 'title': title, 'pages': len(ps), 'file': f'fawaid_naini/v{i:03d}.json', 'cat': 'أصول الفقه'})
order = ['fawaid_naini', 'ajwad_naini', 'muniya_naini', 'makasib_amuli', 'salat_kazimi']
idx.sort(key=lambda v: (order.index(v['book']), v['vol']))
json.dump(idx, open('out/index-add.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for v in idx: print(v['title'], v['pages'])
