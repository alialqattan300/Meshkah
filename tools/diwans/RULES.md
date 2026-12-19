# Transcription rules (Arabic book page images → exact text)

You transcribe scanned pages of an Arabic book EXACTLY as printed. Never correct spelling, dialect, grammar or tashkeel. Keep every letter and every diacritic (fatha, damma, kasra, sukun, shadda, tanween) that is printed. Do not add diacritics that are not printed. Keep ى vs ي, ه vs ة, ا vs أ/إ/آ exactly as printed. Keep printed punctuation and brackets. Keep honorific glyphs as text: write ﷺ for the prophet's ligature; for (عليه السلام)/(عليها السلام)/(عليهم السلام) ligatures write the words in parentheses like «(عليه السلام)», «(عليها السلام)», «(عليهم السلام)»; ﷻ / (عجل الله فرجه) likewise.

For each page image /home/claude/epub/<book>_hi/p-NNN.jpg write /home/claude/epub/<book>_txt/NNN.txt (NNN = 3-digit file page number). Format, one item per line:
- `@@ <printed page number in western digits>` as the FIRST line if a page number is printed, else `@@ -`.
- `## <heading text>` for a heading/title of a poem or section (a heading over two lines → one `##` line, joined with a space).
- A verse of poetry laid out in two halves: `<right half> ||| <left half>` (the right-hand half is the first hemistich). One verse per line, in reading order, top to bottom.
- A line of poetry that is centered alone: `|| <text>`.
- Prose: one paragraph per line (join the printed line breaks of a paragraph with single spaces; if a word is hyphen-split across lines, join it).
- Footnotes: `^^ <text>` lines at the end.
- A table of contents line: `<title> .... <page number>` as printed.
- Blank page / decoration only: just the `@@` line and `%% blank`.
- Cover or image-only page: `%% image: <short description in Arabic of the printed words on it>` plus any printed words as normal lines.
Do NOT write the running header or the page-number frame text other than in `@@`.
Use western digits only in `@@`; keep the book's own digits (٠١٢…) everywhere else as printed.

Procedure for EVERY page: (1) Read the image with the Read tool and write the file. (2) Read the image AGAIN and compare your file word by word, including diacritics; fix any difference with Edit. If a word is truly unreadable write it as best you can and append `⟦?⟧` right after it. Work page by page; do not skip pages. Do not read the PDF directly; use the jpg pages.

Extra layout cases:
- A verse printed in three columns (two halves plus a refrain on the left): `a ||| b ||| c`.
- Separators like «* * *» on their own line: `|| * * *`.
- A verse printed as two staggered lines (first flush right, second indented): pair them into one `right ||| left` line.
- Prose books: keep every paragraph; quoted verses inside prose still use `|||`.
