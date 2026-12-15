Task: add full Arabic tashkeel (harakat) to classical Shia hadith texts, for a reading app.

Input: $AITK/in/BATCH.jsonl — one JSON object per line: {"id": "...", "t": "<hadith text without harakat>"}.
Output: $AITK/out/BATCH.jsonl — one JSON object per line: {"id": "<same id>", "tv": "<the same text with full tashkeel>"}.

Rules:
1. Copy the text exactly and only ADD harakat: fatha, damma, kasra, sukun, shadda, tanwin (U+064B–U+0652) and superscript alef (U+0670). Never change, add, drop or reorder any letter, hamza form, space, punctuation mark, digit or quote. Keep spelling as it is even if it looks wrong (e.g. «ابي» stays «ابي», «الحديث» etc.). The check removes your harakat and compares with the input character by character.
2. Full, correct tashkeel by i'rab, the way a careful scholarly edition of al-Kafi / Tahdhib vocalizes: case endings included, narrator names in the isnad vocalized correctly (e.g. «عَنْ مُحَمَّدِ بْنِ يَحْيَى»، «زُرَارَةَ»، «أَبِي عَبْدِ اللَّهِ عَلَيْهِ السَّلامُ»). Quranic quotes as in the mushaf. If unsure of a rare word, vocalize what you are sure of and leave the uncertain letters bare rather than guess.
3. Work through the whole file, in order, about 10–15 hadiths at a time: write each group by appending lines to the output file with a short python3 script (json.dumps(..., ensure_ascii=False)). Do not rewrite lines already written. Do not use any other tool on other files and do not call any mcp__hearthbot__ tool.
4. When all are written, run: AITK=$AITK python3 tools/hadith/ai/check.py BATCH (from the repo folder) — fix every MISMATCH (rewrite that line correctly: easiest is to rebuild the whole output file with corrected entries via python) and write any missing ids, then run the check again until it reports 0 mismatched and 0 missing.
5. Final message: just the last line of check.py's output.
