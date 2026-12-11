"""Clean OpenITI leftovers out of Meshkah page text.

Used by split.py for new books, and run on its own to fix the volumes already in data/classics:
    python3 clean.py <data/classics folder>
It rewrites only the volumes whose text changes and gives each one a higher "rev" in index.json,
so the library's «أضف كتب الحديث» button uploads them again.

- NoteV01P013N01: an OpenITI footnote anchor, not part of the text.
- a lone "$": an OpenITI marker before each hadith in التهذيب and الاستبصار.
- <a class="quran" href=…>﴿…﴾</a>: a web link around a verse, left in the text by the source; the
  verse stays, the tags go.
- PageV0MP001, "ms 0183", "## EDITOR|", "## | باب", a "#" after a word: other OpenITI tags.
- "(1) المجلس الأول …": a session of الأمالي, turned into a "## " heading (books in MAJLIS_BOOKS).
- "$$" / "$$$": OpenITI markers before a name in the rijal books; "@QUR@04" / "@HAD021": quote tags;
  "~:section:": a section tag; "[empty]": a page OpenITI left blank. All go.
- "%~%": OpenITI's mark between the two halves of a verse, written " * " as in the rest of the books.
- "[INTRODUCTION]": OpenITI's English label for an introduction heading, written "[مقدمة]".
- "## الباب (7) حيدر، رجلان [] 1 - حيدر …" and "## [title] long text": a heading that took the first
  entry or paragraph with it; the text moves to its own line under the heading.
- "12 - باب ...": a chapter, turned into a "## " heading (books listed in BAB_BOOKS). When the
  first hadith follows on the same line, it moves to its own line under the heading.
"""
import json, re, sys
from pathlib import Path

BAB_BOOKS = {'wasail', 'mahasin', 'basair'}
MAJLIS_BOOKS = {'amali_tusi', 'amali_mufid'}
D = '[0-9٠-٩]'
NOTE = re.compile(r'[ \t]*NoteV ?\d+P\d+N\d+[ \t]*')
DOLLAR = re.compile(r'(?:(?<=\s)|^)\$(?=\s|$)', re.M)
LINK = re.compile(r'<a\b[^>]*>|</a>', re.I)
OTHER = re.compile(r'[ \t]*(?:PageV\d+MP\d+|\bms ?\d{3,}\b|\bms(?=[ \t]|$)|~~)[ \t]*', re.M)
MID_HEADING = re.compile(r'(?<=\S)[ \t]*##[ \t]*\|*[ \t]*')
STRAY_HASH = re.compile(r'(?<=[^\s#])#(?!#)|(?<=[ \t])#(?=[ \t])')
TAG_LINE = re.compile(r'^(?:## [A-Z]+\||here)$')
MAJLIS = re.compile(rf'^(?:[(\[]{D}+[)\]]\s*)?المجلس\s+ال')
# where a session's text starts after its title: "بسم الله", or a hadith "1 / 1 - " or "12 - "
MAJLIS_END = re.compile(rf'\s(?=بسم الله|{D}+\s*/\s*{D}+\s*-\s|{D}+\s*-\s)')
BAB = re.compile(rf'^{D}+\s*-\s*باب\b')
ABWAB = re.compile(r'^أبواب\s')
# where the first hadith starts after a chapter title:
#   "(6605) 1 - محمد بن يعقوب" (الوسائل)، "397 - عنه" (المحاسن)، "(1) حدثنا" (البصائر)
HADITH = re.compile(rf'\s(?:\({D}+\)\s*)?{D}+\s*-\s|\s\({D}+\)\s+(?=حدثنا|حدثني|أخبرنا|اخبرنا|أخبرني|عن\s|روى|قال)')
TITLE_MAX = 250
MULTI_DOLLAR = re.compile(r'(?:(?<=\s)|^)\${2,3}(?=\s|$)', re.M)
QUOTE_TAG = re.compile(r'[ \t]*@(?:QUR|HAD)@?\d+[ \t]*')
SECTION_TAG = re.compile(r'[ \t]*~:[a-z]+:[ \t]*')
HEMISTICH = re.compile(r'[ \t]*%~%[ \t]*')
# "## [عنوان] نص طويل": the bracketed part is the heading, the rest a paragraph that came with it
BRACKET_HEAD = re.compile(r'^## (\[[^\]]{3,}\])\s+(?!\[)(.{80,})$')


def split_heading(l):
    """A heading line that took the text after it: the heading, then the text on its own line."""
    if not l.startswith('## '):
        return [l]
    if ' [] ' in l:  # خلاصة الأقوال: "## الباب (7) حيدر، رجلان [] 1 - حيدر بن نعيم …"
        title, rest = l.split(' [] ', 1)
        return [title, rest.strip()]
    m = BRACKET_HEAD.match(l)
    if m:
        return ['## ' + m.group(1), m.group(2).strip()]
    return [l]


def strip_markers(text):
    if text.strip() == '[empty]':
        return ''
    text = NOTE.sub(' ', text)
    text = MULTI_DOLLAR.sub('', text)
    text = DOLLAR.sub('', text)
    text = QUOTE_TAG.sub(' ', text)
    text = SECTION_TAG.sub('\n', text)
    text = HEMISTICH.sub(' * ', text)
    text = text.replace('[INTRODUCTION]', '[مقدمة]')
    text = LINK.sub('', text)
    text = OTHER.sub(' ', text)
    text = MID_HEADING.sub('\n## ', text)
    text = STRAY_HASH.sub('', text)
    lines = []
    for l in text.split('\n'):
        l = re.sub(r'[ \t]+', ' ', l).strip()
        l = re.sub(r'^## (?:##\s*)*\|*\s*', '## ', l)  # "## ## | أبواب" / "## | 96 - باب"
        l = re.sub(rf'^\|+\s*(?={D}+\s*-\s*باب)', '## ', l)  # "|| 181 - باب"
        if l and l != '##' and not TAG_LINE.match(l):
            for part in split_heading(l):
                # "## الباب (2) هاشم، رجلان [] 1" then "- هاشم بن عتبة …": the number joins its entry
                if lines and re.fullmatch(rf'{D}+', lines[-1]) and part.startswith('- '):
                    lines[-1] += ' ' + part
                elif part:
                    lines.append(part)
    return '\n'.join(lines)


def bab_lines(line):
    """A chapter line as a heading, and the hadith that shares its line (if any) after it."""
    m = HADITH.search(line, BAB.match(line).end())
    if m:
        title, rest = line[:m.start()].strip(), line[m.start():].strip()
        return ['## ' + title, rest] if title else [line]
    return ['## ' + line] if len(line) <= TITLE_MAX else [line]


def majlis_lines(line):
    """A session line as a heading, and the text that shares its line (if any) after it."""
    m = MAJLIS_END.search(line)
    title, rest = (line[:m.start()].strip(), line[m.start():].strip()) if m else (line, '')
    if len(title) > TITLE_MAX:  # a long opening: the first sentence is the heading
        dot = title.find('.', 30)
        if dot < 0 or dot > TITLE_MAX:
            return [line]
        title, rest = title[:dot + 1], (title[dot + 1:] + ' ' + rest).strip()
    return ['## ' + title] + ([rest] if rest else [])


def sessions(text):
    out = []
    for line in text.split('\n'):
        out.extend(majlis_lines(line) if MAJLIS.match(line) else [line])
    return '\n'.join(out)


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


def clean_page(text, bab=False, majlis=False):
    text = strip_markers(text)
    if majlis:
        text = sessions(text)
    return headings(text) if bab else text


def main(root):
    root = Path(root)
    index_path = root / 'index.json'
    index = json.loads(index_path.read_text(encoding='utf-8'))
    changed = 0
    for v in index['vols']:
        path = root / v['file']
        data = json.loads(path.read_text(encoding='utf-8'))
        pages = [clean_page(p, v['book'] in BAB_BOOKS, v['book'] in MAJLIS_BOOKS) for p in data['pages']]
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
