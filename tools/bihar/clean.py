"""Clean OpenITI leftovers out of Meshkah page text.

Used by split.py for new books, and run on its own to fix the volumes already in data/classics:
    python3 clean.py <data/classics folder>
It rewrites only the volumes whose text changes and gives each one a higher "rev" in index.json,
so the library's «أضف كتب الحديث» button uploads them again.

- NoteV01P013N01: an OpenITI footnote anchor, not part of the text.
- a lone "$": an OpenITI marker before each hadith in التهذيب and الاستبصار.
- "12 - باب ...": a chapter, turned into a "## " heading (books listed in BAB_BOOKS). When the
  first hadith follows on the same line, it moves to its own line under the heading.
"""
import json, re, sys
from pathlib import Path

BAB_BOOKS = {'wasail', 'mahasin', 'basair'}
D = '[0-9٠-٩]'
NOTE = re.compile(r'[ \t]*NoteV\d+P\d+N\d+[ \t]*')
DOLLAR = re.compile(r'(?:(?<=\s)|^)\$(?=\s|$)', re.M)
BAB = re.compile(rf'^{D}+\s*-\s*باب\b')
ABWAB = re.compile(r'^أبواب\s')
# where the first hadith starts after a chapter title:
#   "(6605) 1 - محمد بن يعقوب" (الوسائل)، "397 - عنه" (المحاسن)، "(1) حدثنا" (البصائر)
HADITH = re.compile(rf'\s(?:\({D}+\)\s*)?{D}+\s*-\s|\s\({D}+\)\s+(?=حدثنا|حدثني|أخبرنا|اخبرنا|أخبرني|عن\s|روى|قال)')
TITLE_MAX = 250


def strip_markers(text):
    text = NOTE.sub(' ', text)
    text = DOLLAR.sub('', text)
    return '\n'.join(re.sub(r'[ \t]+', ' ', l).strip() for l in text.split('\n') if l.strip())


def bab_lines(line):
    """A chapter line as a heading, and the hadith that shares its line (if any) after it."""
    m = HADITH.search(line, BAB.match(line).end())
    if m:
        title, rest = line[:m.start()].strip(), line[m.start():].strip()
        return ['## ' + title, rest] if title else [line]
    return ['## ' + line] if len(line) <= TITLE_MAX else [line]


def headings(text):
    out = []
    for line in text.split('\n'):
        if line.startswith('## '):
            out.append(line)
        elif ABWAB.match(line):
            m = re.search(rf'\s(?={D}+\s*-\s*باب\b)', line)
            if m:
                out.append('## ' + line[:m.start()].strip())
                out.extend(bab_lines(line[m.start():].strip()))
            else:
                out.append('## ' + line if len(line) <= TITLE_MAX else line)
        elif BAB.match(line):
            out.extend(bab_lines(line))
        else:
            out.append(line)
    return '\n'.join(out)


def clean_page(text, bab=False):
    text = strip_markers(text)
    return headings(text) if bab else text


def main(root):
    root = Path(root)
    index_path = root / 'index.json'
    index = json.loads(index_path.read_text(encoding='utf-8'))
    changed = 0
    for v in index['vols']:
        path = root / v['file']
        data = json.loads(path.read_text(encoding='utf-8'))
        pages = [clean_page(p, v['book'] in BAB_BOOKS) for p in data['pages']]
        if pages == data['pages']:
            continue
        data['pages'] = pages
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        v['rev'] = v.get('rev', 1) + 1
        changed += 1
        print(v['file'], 'rev', v['rev'])
    if changed:
        index_path.write_text(json.dumps(index, ensure_ascii=False), encoding='utf-8')
    print(changed, 'volumes changed')


if __name__ == '__main__':
    main(sys.argv[1])
