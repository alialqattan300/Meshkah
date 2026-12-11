"""Narrators whose own name carries «عليه السلام» are graded «ثقة», with no sect label.

The owner's rule (11 Dec 2026): anyone whose name in «راوي» has «عليه السلام» is «ثقة», and labels
like بتري، واقفي، زيدي are removed from them. Grouping by name can pull other men's entries (and their
rulings) into an Imam's page, so the jarh rulings and sect labels are dropped from these narrators too;
their entries stay as they are.

The rule applies when the salutation follows the name itself («محمد بن علي بن الحسين الباقر (عليه السلام»،
«العباس بن موسى بن جعفر عليه السلام»). It does not apply when it closes a description of someone else
(«بشار الأشعري لعنه الصادق عليه السلام»، «ياسر خادم الرضا عليه السلام»), or to a name the parser cut wrong
so that it starts with the salutation.

Run on its own to update data/rawi.json without rebuilding:  python3 tools/rawi/salam.py data/rawi.json
build.py calls apply() before it writes the file.
"""
import json, re, sys
from pathlib import Path

# «عليه السلام» and its forms; «عليه أفضل الصلوات» (المهدي)؛ and a bare «عليه / عليهما» where the name was
# cut off right after it («عبيد الله بن محمد بن عمر بن أمير المؤمنين عليه»)
SALAM = re.compile(r'\(?\s*(?:عليه|عليها|عليهم|عليهما)\s*(?:السلام|أفضل الصلوات)\S*\s*\)?|\(\s*ع\s*\)|\s(?:عليه|عليهما|عليهم)$')
# words that make the salutation belong to someone the narrator is described by, not to the narrator
NOT_HIS = re.compile(r'(?:^|\s)(?:لعنه|لعنها|خادم|خادمه|روى|روت|عن|مولى|مولاه|رسوله|كاتب|صاحب|أصحاب|اصحاب|وكيل|قتل|أخو|اخو|خال|سلف|زوجة|زوجته|وصفه|اه|مسائله|إلى|الى|غير|عم|رحمة|صلى)(?=\s|$)')
SECT = 'madhhab'


def is_his(name):
    m = SALAM.search(name)
    if not m:
        return False
    before, after = name[:m.start()].strip(' ('), name[m.end():].strip()
    # a fragment, not a name: «أبي طالب عليه السلام وأصحابه إلى غير ذلك»، «أم ولد لجعفر بن أبي طالب …»
    if not before or before.startswith(('أبي ', 'أم ولد')) or after.startswith('وأصحاب'):
        return False
    return not NOT_HIS.search(before)


def apply(narrators):
    changed = []
    for d in narrators:
        if not is_his(d['name']):
            continue
        old = (d['v'], list(d['m']), len(d['r']))
        d['v'] = 'ثقة'
        d['m'] = []
        d['r'] = [r for r in d['r'] if r['k'] not in ('jarh', SECT)]
        if (d['v'], d['m'], len(d['r'])) != old:
            changed.append((d['name'], old[0], old[1]))
    return changed


if __name__ == '__main__':
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding='utf-8'))
    for name, v, m in apply(data['n']):
        print(f'{name} | {v} {"، ".join(m)} -> ثقة')
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
