"""Put the tashkeel of thaqalayn.net onto the hadith text of «صفحة الحديث».

Our text (OpenITI) has no harakat. thaqalayn.net has fully vocalized الكافي، الفقيه، التهذيب ج1-4 and
about twenty more books (أمالي الصدوق والمفيد، الخصال، العيون، التوحيد، كمال الدين، الغيبة…), which
الوسائل والمستدرك والبحار quote all the time. For each hadith of ours we find its report there,
line the two up letter by letter (spaces, punctuation and numbers aside), and copy the
harakat of every letter that matches onto our letter. Our letters, words and punctuation
never change: the output without harakat is exactly `t`, so `s` and every other offset still work.
Letters that do not match (a different word in the other edition) stay without harakat.

Input: the thaqalayn API data files (github.com/MohammedArab1/ThaqalaynAPI, all of V2/ThaqalaynData/<n>.json)
in src/thaqalayn/. A hadith of الوسائل والمستدرك والبحار is rebuilt from its page span exactly as hadVol()
in index.html does; the page checks again that the harakat-free text is the same before it uses it. Output: data/hadith/<book>/tv/vNN.json = {"src": ..., "h": {"<i>": "النص المشكول"}}.

    python3 tashkeel.py
"""
import json, os, re, sys, unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
SRC = os.path.join(HERE, 'src', 'thaqalayn')
BOOKS = ['kafi', 'faqih', 'tahdhib', 'istibsar', 'wasail', 'mustadrak', 'bihar']
SKIP = {17}   # كتاب الضعفاء: rijal, not hadith

MARKS = set(chr(c) for c in range(0x064B, 0x0653)) | {'ٰ'}   # the harakat we copy
DROP = MARKS | {'ٓ', 'ٔ', 'ٕ', 'ـ'}            # also ignored when reading their text
FOLD = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ى': 'ي', 'ی': 'ي', 'ئ': 'ء', 'ؤ': 'ء', 'ة': 'ه', 'ک': 'ك', 'ۀ': 'ه'})
ARABIC = re.compile(r'[ء-يٱ-ۓ]')
N = 10        # letters in an index key
MIN_RUN = 3   # shortest matching run of letters we trust
MIN_COVER = 0.6


def letters(text, keep_marks):
    """the Arabic letters of text, folded; the harakat that follow each one (when keep_marks);
    and the word of each letter (anything other than a letter or a haraka ends a word)"""
    out, marks, word = [], [], []
    w, gap = 0, False
    for ch in (unicodedata.normalize('NFC', text) if keep_marks else text):
        if ch in MARKS:
            if keep_marks and marks: marks[-1] += ch
            continue
        if ch in DROP: continue
        if ARABIC.match(ch):
            if gap and out: w += 1
            gap = False
            out.append(ch.translate(FOLD)); marks.append(''); word.append(w)
        else: gap = True
    return ''.join(out), marks, word


def clean_marks(m):
    # one vowel per letter at most, shadda first: «ـَّ» and «ـّـَ» both become shadda + fatha
    sh = '\u0651' if '\u0651' in m else ''
    rest = [c for c in m if c != '\u0651']
    return sh + (rest[0] if rest else '')


def vocalize(t, theirs, their_marks, their_word):
    """harakat only for whole words: every letter of our word inside one matching run, and that run
    there starting and ending on word edges («ولا» here may be «وَ لاَ» there, never «الحسن» from «الحسين»)"""
    mine, _, my_word = letters(t, False)
    if not mine: return None, 0
    if len(theirs) > 6 * len(mine) + 2000: return None, 0
    sm = SequenceMatcher(None, mine, theirs, autojunk=False)
    pos, run = [-1] * len(mine), [-1] * len(mine)
    for r, (a, b, size) in enumerate(sm.get_matching_blocks()):
        if size < MIN_RUN: continue
        for k in range(size): pos[a + k] = b + k; run[a + k] = r
    give = [''] * len(mine)
    got, a = 0, 0
    nt = len(theirs)
    while a < len(mine):
        z = a
        while z + 1 < len(mine) and my_word[z + 1] == my_word[a]: z += 1
        b0, b1 = pos[a], pos[z]
        if (b0 >= 0 and all(run[k] == run[a] for k in range(a, z + 1))
                and (b0 == 0 or their_word[b0 - 1] != their_word[b0])
                and (b1 == nt - 1 or their_word[b1 + 1] != their_word[b1])):
            for k in range(a, z + 1): give[k] = clean_marks(their_marks[pos[k]])
            got += z - a + 1
        a = z + 1
    cover = got / len(mine)
    if cover < MIN_COVER: return None, cover
    # a report there without harakat (some books on thaqalayn are not vocalized) gives nothing
    if sum(1 for g in give if g) < 0.4 * len(mine): return None, cover
    # our own text, character for character; a letter that already carries a haraka keeps it alone
    out, j = [], 0
    for q, ch in enumerate(t):
        out.append(ch)
        if ch in DROP or ch in MARKS: continue
        if ARABIC.match(ch):
            if not (q + 1 < len(t) and t[q + 1] in MARKS): out.append(give[j])
            j += 1
    return genitive_after_an(''.join(out)), cover


SPLIT = re.compile(r'(\s+)')
BASE = lambda w: re.sub(r'[^\u0621-\u064A]', '', ''.join(c for c in w if c not in MARKS))


def genitive_after_an(tv):
    """الوسائل والبحار add «عن» before the isnad they copy: «محمد بن يعقوب، عن محمدُ بنُ يحيى» takes the
    first name as it stands in الكافي, in the nominative. After «عن» the name and its «بن» are genitive."""
    parts = SPLIT.split(tv)
    words = [k for k in range(0, len(parts), 2)]
    for n, k in enumerate(words):
        if BASE(parts[k]) not in ('عن', 'وعن'): continue
        prev_bin = True
        for k2 in words[n + 1:n + 8]:
            w = parts[k2]; b = BASE(w)
            if not b or b in ('عن', 'وعن', 'قال', 'قالا', 'رفعه'): break
            if not (prev_bin or b in ('بن', 'ابن')): break
            fixed = re.sub('\u064F(?=[^\u0621-\u064A]*$)', '\u0650', w)       # ـُ at the end: ـِ
            fixed = re.sub('\u064C(?=[^\u0621-\u064A]*$)', '\u064D', fixed)   # ـٌ at the end: ـٍ
            parts[k2] = fixed
            prev_bin = b in ('بن', 'ابن')
            if re.search(r'[،,:؛.]', w): break
    return ''.join(parts)


def strip(s):
    return ''.join(c for c in s if c not in MARKS)


LEAD = re.compile(r'^[ \t\n\r\f\v\u00a0\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]*\(?[0-9٠-٩]+\)?\s*(?:/\s*[0-9٠-٩]+)?\s*[0-9٠-٩]*\s*-?\s*')


def span_text(pg, a):
    """hadVol() in index.html: the text of a hadith kept as a span of the library pages"""
    p0, o0, p1, o1 = a
    t = pg[p0][o0:o1] if p0 == p1 else pg[p0][o0:]
    for q in range(p0 + 1, p1): t += '\n' + pg[q]
    if p1 > p0: t += '\n' + pg[p1][:o1]
    return re.sub(r'\s+', ' ', LEAD.sub('', t, count=1)).strip()


def main():
    only = sys.argv[1:] or BOOKS
    hs = []
    for f in sorted(os.listdir(SRC), key=lambda x: int(x.split('.')[0]) if x.split('.')[0].isdigit() else 0):
        if not re.match(r'\d+\.json$', f) or int(f[:-5]) in SKIP: continue
        hs += json.load(open(os.path.join(SRC, f), encoding='utf-8'))
    if not hs: sys.exit(f'no data in {SRC}: copy V2/ThaqalaynData/*.json of the ThaqalaynAPI repo')
    their = [letters(h.get('arabicText') or '', True) for h in hs]
    index = defaultdict(list)
    for j, (s, _, _) in enumerate(their):
        seen = set()
        for q in range(0, max(1, len(s) - N + 1), 2):
            k = s[q:q + N]
            if k not in seen: seen.add(k); index[k].append(j)
    print(len(hs), 'thaqalayn hadiths indexed', flush=True)
    idx = json.load(open(os.path.join(ROOT, 'data', 'hadith', 'index.json'), encoding='utf-8'))
    stats = {}
    for arg in only:
        book, _, rng = arg.partition(':')   # «bihar:13-40» does those volumes only
        lo_v, _, hi_v = rng.partition('-')
        meta = idx['books'][book]
        d = os.path.join(ROOT, 'data', 'hadith', book)
        total = done = 0
        for v in meta['vols']:
            if rng and not int(lo_v) <= int(v) <= int(hi_v or lo_v): continue
            f = f'v{int(v):02d}.json'
            if not os.path.exists(os.path.join(d, f)): continue
            vol = json.load(open(os.path.join(d, f), encoding='utf-8'))
            pg = None
            if meta.get('pages'):
                pp = os.path.join(ROOT, meta['pages'].lstrip('/').replace('{v:03d}', f'{int(v):03d}'))
                if not os.path.exists(pp): continue
                pg = json.load(open(pp, encoding='utf-8'))['pages']
            outv = {}
            for h in vol['h']:
                total += 1
                t = h['t'] if pg is None else span_text(pg, h['a'])
                mine = letters(t, False)[0]
                votes = Counter()
                if len(mine) > 12000: continue   # long commentary spans: too slow to line up, left to the AI button
                for q in range(0, max(1, len(mine) - N + 1), 5):
                    js = index.get(mine[q:q + N], ())
                    if len(js) < 150:   # a formula found in hundreds of reports tells nothing
                        for j in js: votes[j] += 1
                if not votes: continue
                j, best = votes.most_common(1)[0]
                # a real report of the same hadith shares most of its letter runs: skip the rest before lining up
                if best < 0.2 * max(1, (len(mine) - N) // 5): continue
                # one report there can be two here or the other way round: take the neighbours too
                lo, hi = max(0, j - 1), min(len(their), j + 2)
                s = ''.join(their[k][0] for k in range(lo, hi))
                m = [x for k in range(lo, hi) for x in their[k][1]]
                # word numbers that run on across the neighbours, so a word never spans two reports
                w, base = [], 0
                for k in range(lo, hi):
                    w += [base + x for x in their[k][2]]
                    base += (their[k][2][-1] + 1) if their[k][2] else 0
                tv, cover = vocalize(t, s, m, w)
                if not tv: continue
                assert strip(tv) == strip(t), (book, f, h['i'])
                outv[str(h['i'])] = tv
                done += 1
            od = os.path.join(d, 'tv'); os.makedirs(od, exist_ok=True)
            with open(os.path.join(od, f), 'w', encoding='utf-8') as fp:
                json.dump({'src': 'thaqalayn.net', 'h': outv}, fp, ensure_ascii=False, separators=(',', ':'))
            print(book, f, f'{len(outv)}/{len(vol["h"])}', flush=True)
        stats[book] = (done, total)
        print(f'{book}: {done}/{total} ({done / max(1, total):.0%})', flush=True)


if __name__ == '__main__':
    main()
