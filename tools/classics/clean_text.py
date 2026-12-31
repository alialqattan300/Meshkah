#!/usr/bin/env python3
"""Clean web-edition leftovers out of the OpenITI books of «مشكاة» — conservatively, as a DRY RUN by default.

WHAT IT FIXES (each rule is counted on its own in the report):

  link      A block (paragraph / heading) whose whole text is only a link or an image left by the
            web edition the OpenITI text was taken from: "[](http://www.masaha.org)",
            "<http://www.masaha.org>", "http://www.masaha.org", "[![](../Images/logo4.png)](http://…)",
            "![](../Images/1260-logo.jpg)". The whole block goes. A link INSIDE real text is never touched.
  rights    The block "جميع الحقوق محفوظة لفريق مساحة حرة" (the web edition's copyright line). Whole block.
  titlepage The web edition's title page, but only when it stands right before a "link" / "rights"
            block: the run of short blocks made of the book's title, "الجزء …", "تأليف" / "تحقيق" /
            "تصنيف", the one line after it (the author's name) and the rights line. The run must hold
            the title or "تأليف" to count, every block in it must be one of those kinds, and it is at
            most 8 blocks long. This is the block that shows «إرشاد القلوب / تأليف / الحسن الديلمي /
            الجزء الثاني» in the middle of the first page. Whole blocks go. Only on the first and the
            last page of a book: in the middle of a book (a set of volumes kept as one book, like
            «تحرير المجلة») it marks where the next volume starts, so it stays there.
  tags      HTML tags that the web edition left as visible TEXT inside a paragraph:
            "<div>", "<div class="explanation">", "</div>", "<span class="quran">", "</span>",
            "<span class="title2">", and the "<table class="poem"><tr><td>…</td>…" of a verse
            (a verse's two halves are joined with " * ", as in the rest of the library).
            Only the tag text goes; the words between the tags stay as they are.
  heading   A heading (<h4 class="ttl"> / "## ") made only of square-bracket groups AND written the
            markdown way: a footnote number glued to the bracket, "[ المقدمة ](1)", or two groups,
            "[ باب ] [ في فضائله (عليه السلام) ]". The brackets go, the words and the footnote number
            stay: "المقدمة (1)", "باب في فضائله (عليه السلام)". A heading in ONE plain bracket pair,
            "[في حديث الجام]", is the printed edition's own sign of a title added by its editor and is
            left as it is unless --all-bracket-headings is given. Brackets in the body text (an
            editor's addition, "[ 10 ]" numbers, "[ابن](5)") are never touched.
            Turn this rule off with --no-headings.

WHAT IT NEVER DOES
  - It never adds, removes or reorders a page (chapter), so every page index "u", every printed page
    number (pno / "p"), every footnote, bookmark and reading position keeps pointing at the same page.
  - It does not join two paragraphs that the removed title page split in two.
  - It cannot add tashkeel: the OpenITI texts have none, and that is not something a cleanup can fix.

SAVED HIGHLIGHTS
  A highlight is stored as {u, start, end, text}: character offsets into the text of page u (see
  drawHighlights in index.html). Removing text from page u moves every highlight that starts AFTER the
  removed text. So for every changed page the report keeps "first_change": the offset in the page's
  old text where the first removal starts. In apply mode a page is changed only if no saved highlight
  of any user on that page starts at or after that offset; otherwise that page is left as it is and
  listed under "skipped_for_highlights". (On 2026-12-22 no synced highlight existed on any book.
  Highlights kept only on a device and never synced cannot be checked from here.)

WHERE THE TEXT LIVES
  - Books with ids like "b<24 hex>" (825 of them, "source":"OpenITI"): only in the storage bucket
    "midad-books" as JSON {v:2, title, chapters:[{title, html}], pno, source}. The reader reads that file.
    The search index is the table midad_pages (bk, u, p, t), one row per page, t = the page's text.
  - "cls-…" / "bihar-…" books: built by the app from data/classics/<book>/vNNN.json (field "pages":
    plain text per page) when the owner presses «أضف كتب الحديث»; a new "rev" in index.json makes
    the app upload them again under a new file name.

USAGE
  1. Download the originals (read-only, with the public key; no writes):
       python3 tools/classics/clean_text.py fetch  --out /path/originals
  2. Dry run (default; writes ONLY local files):
       python3 tools/classics/clean_text.py dry-run --orig /path/originals --repo . --out /path/cleaned
     It writes /path/cleaned/<storage file name> for every changed book, report.json (every change,
     per rule, per page, with the removed text), and samples.md if --samples is given.
  3. Apply — NOT RUN YET, and it refuses to run without all of:
       --apply-for-real  the confirmation flag,
       SUPABASE_SERVICE_KEY in the environment (a key that may write; never put it in the repo),
       a dry-run report.json from the same originals (--report).
     What it would write, book by book, for the "b…" books in the report:
       a. storage: upload the cleaned JSON as a NEW object "<id>.r2.json" (or the next free .rN) in
          the bucket midad-books. The old object is NOT deleted, it stays as the rollback copy.
       b. table midad_books: set storage_path to the new object and size to its size. The ".rN.json"
          name makes every device drop its saved copy and download the new one (loadBookFile).
       c. table midad_pages: for each changed page (bk, u), set t to the page's new text (built the
          same way as bksIndex in index.html). p is not changed.
     For the "cls-" books (repo text), apply only rewrites data/classics/<book>/vNNN.json in the repo
     and raises their "rev" in data/classics/index.json; the owner's «أضف كتب الحديث» button then
     uploads them (the app's usual route), after that change is merged.
  ROLLBACK
     Set midad_books.storage_path (and size) back to the old object name kept in the report
     ("old_path"); put back midad_pages.t from the backup's pages.json. For the repo books, revert the
     commit and raise "rev" once more. The backup folder also holds every original JSON file.
"""
import argparse, concurrent.futures as cf, html as H, json, os, re, sys, unicodedata, urllib.request
from pathlib import Path

SB_URL = 'https://gikbfmyiciabrkuikftp.supabase.co'
SB_KEY = 'sb_publishable_y3MXoYQ8_ZYySh7MOtRLBw_SMphq4W5'  # the public key that index.html ships with
BUCKET = 'midad-books'
BOOK_ID = re.compile(r'^b[0-9a-f]{24}$')

# ---------- the rules ----------
URL = r'(?:https?://|www\.)\S+'
LINK_ONLY = re.compile(
    r'^(?:\[(?:!\[[^\]]*\]\([^)]*\))?\]\(' + URL + r'\)'      # [](http…)  [![](img)](http…)
    r'|<' + URL + r'>'                                         # <http…>
    r'|' + URL +                                               # http…
    r'|!\[[^\]]*\]\([^)\s]*\.(?:png|jpe?g|gif)\))$', re.I)     # ![](../Images/x.png)
RIGHTS = re.compile(r'مساحة حرة|جميع الحقوق محفوظة')
JUZ = re.compile(r'^(?:الجزء|المجلد|ج)\s*[:.]?\s*\S+(?:\s+\S+){0,3}$')
TALIF = re.compile(r'^(?:تأليف|تاليف|تصنيف|تحقيق|إعداد|اعداد)\s*[:.]?$')
TAG_TEXT = re.compile(r'( ?)<(?:div|/div|span|/span)(?:\s+class="(?:explanation|quran|title2)")?\s*>( ?)')
POEM_SPLIT = re.compile(r'\s*</td>\s*<td[^>]*>\s*</td>\s*<td[^>]*>\s*')      # between the two halves
POEM_REST = re.compile(r'\s*</?(?:table|tr|td)\b[^>]*>\s*')
BR_HEAD = re.compile(r'^\s*(?:\[\s*[^\[\]]+?\s*\](?:\s*\(\s*[0-9٠-٩]+\s*\))?\s*)+$')
BR_GROUP = re.compile(r'\[\s*([^\[\]]+?)\s*\](\s*\(\s*[0-9٠-٩]+\s*\))?')


def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))
    s = re.sub('[أإآٱ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي').replace('ـ', '')
    return re.sub(r'[\W_]+', '', s)


def title_keys(title):
    base = re.split(r'\s+-\s+|\s+الجزء\s', title)[0]
    keys = {k for k in (norm(title), norm(base)) if len(k) >= 4}
    w = [norm(x) for x in base.split() if norm(x)]
    if len(w) >= 2: keys.add(('words', w[0], w[1]))   # "الروضة البهية (حاشية …)" for "الروضة البهية في شرح …"
    return keys


def is_title(text, keys):
    n, w = norm(text), [norm(x) for x in text.split() if norm(x)]
    for k in keys:
        if isinstance(k, tuple):
            if len(w) >= 2 and len(w) <= 12 and (w[0], w[1]) == k[1:]: return True
        elif len(n) >= 4 and (n == k or (len(n) >= 8 and (k.startswith(n) or n.startswith(k)))): return True
    return False


def block_kinds(texts, keys):
    """Kind of each short block of a candidate title-page run (None = real text)."""
    kinds = []
    for i, t in enumerate(texts):
        t = t.strip()
        if len(t) > 90: k = None
        elif RIGHTS.search(t): k = 'rights'
        elif TALIF.match(t): k = 'talif'
        elif JUZ.match(t) and len(t) <= 30: k = 'juz'
        elif is_title(t, keys): k = 'title'
        elif i and kinds[-1] == 'talif' and len(t) <= 80 and not re.search(r'[.:؟!،]\s*$', t): k = 'author'
        else: k = None
        kinds.append(k)
    return kinds


def titlepage_run(texts, keys):
    """How many blocks at the END of texts make a title page (0 if they don't)."""
    kinds = block_kinds(texts, keys)
    n = 0
    while n < len(kinds) and n < 8 and kinds[-1 - n]:
        n += 1
    # an "author" whose "تأليف" was cut off is not one
    while n and kinds[-n] == 'author':
        n -= 1
    run = kinds[len(kinds) - n:]
    return n if ('title' in run or 'talif' in run) else 0


def clean_inline(text):
    """tags: tag text left visible inside a paragraph. Returns (new_text, removed_count)."""
    t, n = POEM_SPLIT.subn(' * ', text)
    t, n2 = POEM_REST.subn(' ', t) if '<td' in t or '</td' in t or '<table' in t else (t, 0)
    # the tag goes with the spaces around it, leaving one space between words, none at a paragraph's edge
    t, n3 = TAG_TEXT.subn(lambda m: '' if m.start() == 0 or m.end() == len(t) else (m.group(1) or m.group(2)), t)
    if n2:
        t = re.sub(r'[ \t]{2,}', ' ', t)
    return t, n + n2 + n3


ALL_BRACKETS = False   # --all-bracket-headings


def clean_heading(text):
    if '[' not in text or not BR_HEAD.match(text):
        return text
    if not ALL_BRACKETS and not re.search(r'\]\([0-9٠-٩]+\)|\]\s*\[', text):
        return text
    parts = [g.group(1).strip() + (' ' + re.sub(r'\s+', '', g.group(2)) if g.group(2) else '') for g in BR_GROUP.finditer(text)]
    return ' '.join(parts)


# ---------- the chapter-html books (storage JSON) ----------
BLOCK = re.compile(r'<(p|h3|h4)((?:\s+class="[^"]*")?)>(.*?)</\1>|<hr\s*/?>', re.S)


def split_blocks(h):
    out, pos = [], 0
    for m in BLOCK.finditer(h):
        if m.start() > pos: out.append(('raw', '', h[pos:m.start()]))
        out.append((m.group(1) or 'hr', m.group(2) or '', m.group(3) or '') if m.group(1) else ('hr', '', m.group(0)))
        pos = m.end()
    if pos < len(h): out.append(('raw', '', h[pos:]))
    return out


def join_blocks(bs):
    return ''.join(c if tag in ('raw', 'hr') else f'<{tag}{cls}>{c}</{tag}>' for tag, cls, c in bs)


def plain(inner):
    return H.unescape(re.sub(r'<[^>]+>', '', inner))


def text_content(h):
    """The page's textContent as the reader sees it (offsets of highlights count in this)."""
    return H.unescape(re.sub(r'<[^>]+>', '', h))


def search_text(h):
    """midad_pages.t for a page, as bksIndex in index.html builds it."""
    h = re.sub(r'</(p|div|h\d|li)>', r'\n</\1>', h)
    h = re.sub(r'<h3 class="pgno">.*?</h3>', '', h, flags=re.S)
    return re.sub(r'[ \t]+', ' ', H.unescape(re.sub(r'<[^>]+>', '', h))).strip()[:60000]


def clean_page_html(h, keys, headings=True, titlepage=True):
    bs = split_blocks(h)
    if join_blocks(bs) != h:          # a page this parser does not reproduce exactly: leave it
        return h, [], {'unparsed': 1}
    drop, changes, counts = set(), [], {}
    txt = [plain(c) if tag in ('p', 'h4') else None for tag, cls, c in bs]
    for i, (tag, cls, c) in enumerate(bs):
        if tag not in ('p', 'h4') or i in drop: continue
        t = txt[i].strip()
        if LINK_ONLY.match(t) or (len(t) <= 90 and RIGHTS.search(t) and 'مساحة' in t):
            kind = 'link' if LINK_ONLY.match(t) else 'rights'
            drop.add(i); counts[kind] = counts.get(kind, 0) + 1; changes.append((kind, i, t))
            # the title page right before it (only plain paragraphs, stop at the page number)
            j, cand = i - 1, []
            while j >= 0 and len(cand) < 8 and bs[j][0] in ('p', 'h4') and 'fn' not in bs[j][1]:
                if j not in drop: cand.insert(0, j)
                j -= 1
            n = titlepage_run([txt[k] for k in cand], keys) if titlepage else 0
            for k in cand[len(cand) - n:]:
                drop.add(k); counts['titlepage'] = counts.get('titlepage', 0) + 1; changes.append(('titlepage', k, txt[k].strip()))
    # a rights line + title page left at the very top/bottom of a page without its link: not touched.
    nbs = []
    for i, (tag, cls, c) in enumerate(bs):
        if i in drop: continue
        if tag in ('p', 'h4') and '<' not in c:   # a block with real inner tags is left as it is
            t = plain(c)
            nt, n = clean_inline(t)
            if n:
                counts['tags'] = counts.get('tags', 0) + n; changes.append(('tags', i, t[:120]))
            if headings and tag == 'h4':
                ht = clean_heading(nt)
                if ht != nt:
                    counts['heading'] = counts.get('heading', 0) + 1; changes.append(('heading', i, nt.strip()))
                    nt = ht
            if nt != t:
                c = H.escape(nt, quote=True).replace('&#x27;', "'")
        nbs.append((tag, cls, c))
    return join_blocks(nbs), changes, counts


def first_change(old, new):
    a, b = text_content(old), text_content(new)
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    return i


def clean_json_book(d, headings=True):
    keys = title_keys(d.get('title', ''))
    out, pages = dict(d), []
    chs = []
    for u, ch in enumerate(d['chapters']):
        nh, changes, counts = clean_page_html(ch['html'], keys, headings, u in (0, len(d['chapters']) - 1))
        if nh != ch['html']:
            pages.append({'u': u, 'p': (d.get('pno') or [None] * (u + 1))[u], 'counts': counts,
                          'first_change': first_change(ch['html'], nh),
                          'removed': [[k, t[:160]] for k, _, t in changes],
                          'old_t': search_text(ch['html']), 'new_t': search_text(nh)})
            ch = dict(ch, html=nh)
        chs.append(ch)
    out['chapters'] = chs
    return out, pages


# ---------- the repo text books (data/classics, one string per page) ----------
def clean_page_text(text, keys, headings=True, titlepage=True):
    lines = text.split('\n')
    drop, counts, changes = set(), {}, []
    for i, ln in enumerate(lines):
        t = ln.strip()
        if i in drop or not t: continue
        if LINK_ONLY.match(t) or (len(t) <= 90 and RIGHTS.search(t) and 'مساحة' in t):
            kind = 'link' if LINK_ONLY.match(t) else 'rights'
            drop.add(i); counts[kind] = counts.get(kind, 0) + 1; changes.append((kind, t))
            j, cand = i - 1, []
            while j >= 0 and len(cand) < 8 and lines[j].strip():
                if j not in drop: cand.insert(0, j)
                j -= 1
            n = titlepage_run([re.sub(r'^##\s*', '', lines[k]) for k in cand], keys) if titlepage else 0
            for k in cand[len(cand) - n:]:
                drop.add(k); counts['titlepage'] = counts.get('titlepage', 0) + 1; changes.append(('titlepage', lines[k].strip()))
    out = []
    for i, ln in enumerate(lines):
        if i in drop: continue
        nl, n = clean_inline(ln)
        if n: counts['tags'] = counts.get('tags', 0) + n; changes.append(('tags', ln[:120]))
        if headings and nl.startswith('## '):
            hl = '## ' + clean_heading(nl[3:])
            if hl != nl: counts['heading'] = counts.get('heading', 0) + 1; changes.append(('heading', nl)); nl = hl
        out.append(nl)
    return '\n'.join(out), changes, counts


# ---------- network (read-only) ----------
def _get(url, extra=None, key=SB_KEY):
    req = urllib.request.Request(url, headers={'apikey': key, 'Authorization': 'Bearer ' + key, **(extra or {})})
    return urllib.request.urlopen(req, timeout=120).read()


def cmd_fetch(a):
    """Download every OpenITI book's JSON from storage (GET only)."""
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = []
    while True:
        b = json.loads(_get(f'{SB_URL}/rest/v1/midad_books?select=id,title,storage_path,packed,size&order=id&offset={len(rows)}&limit=1000'))
        rows += b
        if len(b) < 1000: break
    rows = [r for r in rows if r['packed'] == 'json' and BOOK_ID.match(r['id'])]

    def one(r):
        p = out / r['storage_path']
        if p.exists() and p.stat().st_size == r['size']: return r, True
        tail = _get(f"{SB_URL}/storage/v1/object/authenticated/{BUCKET}/{r['storage_path']}", {'Range': 'bytes=-200'}).decode('utf8', 'replace')
        if '"source":"OpenITI"' not in tail: return r, False
        p.write_bytes(_get(f"{SB_URL}/storage/v1/object/authenticated/{BUCKET}/{r['storage_path']}")); return r, True
    with cf.ThreadPoolExecutor(12) as ex:
        got = [r for r, ok in ex.map(one, rows) if ok]
    (out / '_books.json').write_text(json.dumps(got, ensure_ascii=False, indent=0))
    print(f'{len(got)} OpenITI books in {out}')


def cmd_dry_run(a):
    global ALL_BRACKETS
    ALL_BRACKETS = a.all_bracket_headings
    orig, out = Path(a.orig), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    books = {r['storage_path']: r for r in json.loads((orig / '_books.json').read_text())} if (orig / '_books.json').exists() else {}
    report = {'storage_books': [], 'repo_books': [], 'totals': {}}
    tot = {'books_scanned': 0, 'pages_scanned': 0, 'books_changed': 0, 'pages_changed': 0, 'by_rule': {}}

    def add(counts, bid):
        for k, n in counts.items():
            r = tot['by_rule'].setdefault(k, {'books': set(), 'pages': 0, 'blocks': 0})
            r['books'].add(bid); r['pages'] += 1; r['blocks'] += n
    for fp in sorted(orig.glob('*.json')):
        if fp.name.startswith('_'): continue
        d = json.loads(fp.read_text())
        if d.get('source') != 'OpenITI' or 'chapters' not in d: continue
        tot['books_scanned'] += 1; tot['pages_scanned'] += len(d['chapters'])
        new, pages = clean_json_book(d, not a.no_headings)
        if not pages: continue
        bid = books.get(fp.name, {}).get('id') or re.sub(r'(\.r\d+)?\.json$', '', fp.name)
        tot['books_changed'] += 1; tot['pages_changed'] += len(pages)
        for p in pages: add(p['counts'], bid)
        (out / fp.name).write_text(json.dumps(new, ensure_ascii=False, separators=(',', ':')))
        report['storage_books'].append({'id': bid, 'title': d.get('title'), 'old_path': fp.name, 'pages': pages})
    if a.repo:
        root = Path(a.repo) / 'data' / 'classics'
        idx = json.loads((root / 'index.json').read_text())
        for v in idx['vols']:
            if not v['file'].endswith('.json'): continue
            d = json.loads((root / v['file']).read_text())
            keys = title_keys(v['title']) | title_keys(v.get('name', ''))
            tot['books_scanned'] += 1; tot['pages_scanned'] += len(d['pages'])
            pages, newp = [], list(d['pages'])
            for u, t in enumerate(d['pages']):
                nt, ch, counts = clean_page_text(t, keys, not a.no_headings, u in (0, len(d['pages']) - 1))
                if nt != t:
                    newp[u] = nt
                    pages.append({'u': u, 'p': d['pno'][u], 'counts': counts, 'removed': [[k, x[:160]] for k, x in ch]})
            if pages:
                bid = f"cls-{v['book']}-v{v['vol']:03d}"
                tot['books_changed'] += 1; tot['pages_changed'] += len(pages)
                for p in pages: add(p['counts'], bid)
                dst = out / 'repo' / v['file']; dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(json.dumps(dict(d, pages=newp), ensure_ascii=False, separators=(',', ':')))
                report['repo_books'].append({'id': bid, 'file': v['file'], 'title': v['title'], 'pages': pages})
    tot['by_rule'] = {k: {'books': len(r['books']), 'pages': r['pages'], 'blocks': r['blocks']} for k, r in tot['by_rule'].items()}
    report['totals'] = tot
    (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps(tot, ensure_ascii=False, indent=1))


def cmd_apply(a):
    """NOT RUN. Guarded write mode; see the module docstring for exactly what it writes."""
    key = os.environ.get('SUPABASE_SERVICE_KEY')
    if not (a.apply_for_real and key and a.report):
        sys.exit('apply is guarded: it needs --apply-for-real, --report <dry-run report.json> and '
                 'SUPABASE_SERVICE_KEY in the environment. Nothing was written.')
    report = json.loads(Path(a.report).read_text()); cleaned = Path(a.report).parent
    hl = json.loads(_get(f'{SB_URL}/rest/v1/midad_user_books?select=book_id,state->highlights', key=key))
    marks = {}
    for r in hl:
        for h in (r.get('highlights') or []):
            marks.setdefault((r['book_id'], h.get('u')), []).append(h.get('start', 0))
    for b in report['storage_books']:
        risky = [p['u'] for p in b['pages'] if any(s >= p['first_change'] for s in marks.get((b['id'], p['u']), []))]
        if risky:
            print(f"{b['id']}: pages {risky} have highlights after the change; rerun dry-run after excluding them"); continue
        m = re.match(r'(.*?)(?:\.r(\d+))?\.json$', b['old_path']); new_path = f"{m.group(1)}.r{int(m.group(2) or 1) + 1}.json"
        body = (cleaned / b['old_path']).read_bytes()
        req = urllib.request.Request(f'{SB_URL}/storage/v1/object/{BUCKET}/{new_path}', data=body, method='POST',
                                     headers={'apikey': key, 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'x-upsert': 'false'})
        urllib.request.urlopen(req, timeout=300).read()
        req = urllib.request.Request(f"{SB_URL}/rest/v1/midad_books?id=eq.{b['id']}", method='PATCH',
                                     data=json.dumps({'storage_path': new_path, 'size': len(body)}).encode(),
                                     headers={'apikey': key, 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=60).read()
        for p in b['pages']:
            req = urllib.request.Request(f"{SB_URL}/rest/v1/midad_pages?bk=eq.{b['id']}&u=eq.{p['u']}", method='PATCH',
                                         data=json.dumps({'t': p['new_t']}).encode(),
                                         headers={'apikey': key, 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
            urllib.request.urlopen(req, timeout=60).read()
        print(f"{b['id']}: {b['old_path']} -> {new_path}, {len(b['pages'])} pages")
    print('repo books: copy <out>/repo/data… over data/classics, raise "rev" of each in index.json, commit, merge, press «أضف كتب الحديث».')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sp = ap.add_subparsers(dest='cmd', required=True)
    f = sp.add_parser('fetch'); f.add_argument('--out', required=True); f.set_defaults(fn=cmd_fetch)
    d = sp.add_parser('dry-run'); d.add_argument('--orig', required=True); d.add_argument('--repo'); d.add_argument('--out', required=True)
    d.add_argument('--no-headings', action='store_true'); d.add_argument('--all-bracket-headings', action='store_true')
    d.set_defaults(fn=cmd_dry_run)
    p = sp.add_parser('apply'); p.add_argument('--report'); p.add_argument('--apply-for-real', action='store_true'); p.set_defaults(fn=cmd_apply)
    a = ap.parse_args(); a.fn(a)


if __name__ == '__main__':
    main()
