"""Fill word_examples.tsv: one example sentence and a register label (polite,
casual...) for every word on the Words and Verbs decks, shown on their cards
(2026-12-05, user's request: "a lot of the words need more context. give
sample as well ... formal informal etc").

The sentence is a Tatoeba sentence whose EDRDG index (examples.utf B line)
lists the word, and is the easiest one:
  1. the fewest other words outside the N5/N4 lists and the user's decks
     (particles and です/だ don't count);
  1b. the word in its first sense (the index's [01], or unmarked), as the
     card's meaning starts with it (2026-12-05);
  2. one EDRDG marked as a good example of the word (~) before others;
  3. not too short or long (MIN_LEN-MAX_LEN characters), then the shortest.
The register is JMdict's usage label on the word's first sense, if any
(REGISTERS: hon -> honorific, pol -> polite, fam -> casual, ...); most words
have none, so the card shows nothing.

Rows are only added, never changed: edit the sentence or the register by
hand, or blank them to drop the line. Delete a row to have it re-picked.

The furigana column (2026-12-05, user's request; romaji rejected as a
crutch) is the sentence with each kanji word marked {漢字|かんじ}: the
reading of each word comes from the B line (or, when it gives none, the
word's only JmdictFurigana reading, else JMdict's first), split per kanji by
JmdictFurigana, and applied to the word as written in the sentence (作った:
作 keeps つく). A blank furigana cell is filled; a sentence edited by hand
gets none (its ids no longer match), so fill it by hand.

Sources: Tatoeba (https://tatoeba.org), CC BY 2.0 FR, via EDRDG's
examples.utf (tools/cache/examples.utf.gz, from tools/readable_sentences.py);
JMdict, (c) EDRDG, CC BY-SA 4.0 (the release pinned in check_data.py).

Usage:
  python3 tools/add_word_examples.py           # list the rows it would add
  python3 tools/add_word_examples.py --write   # add them
"""

import gzip
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_data import load_full_jmdict, words_of  # noqa: E402
import main  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "word_examples.tsv"
HEADER = """\
# Example sentence and register for each Words / Verbs card (the faded
#   "例" line and the register after the level). Added by
#   tools/add_word_examples.py; edit by hand (blank a cell to drop it).
# Sentences: Tatoeba (https://tatoeba.org), CC BY 2.0 FR; ids = Japanese_English
#   Tatoeba sentence ids, for attribution. Index: EDRDG examples.utf.
# Registers: JMdict usage labels, (c) EDRDG, CC BY-SA 4.0.
# Columns: word, kana, register, japanese, english, ids, furigana ({漢字|かんじ};
#   JmdictFurigana, CC BY-SA 4.0, Doublevil)
"""
MIN_LEN, MAX_LEN = 6, 28
# Sentences never used (Tatoeba ids): unpleasant content.
BAD_IDS = {"293199_110487",
           "296383_100654"}  # 鼻が高い: an idiom (proud), not "high" on 高い
# Hand picks (word -> Tatoeba ids), used whenever the sentence qualifies.
# A pick is used even when the index lists the word inside a phrase
# (電話をかける), which the matching below can't see.
PICK = {"久しぶり": "71719_234344",  # the greeting (user, 2026-12-05), not 「ほんと随分…」
        "かける": "26104_188957",    # 電話をかけた, the card's sense (2026-12-07)
        "けれども": "299095_104595"}  # indexed as けど
# One-kana prefixes: the index can't tell お～ from the interjection お.
NO_SENTENCE = {"お～", "ご～"}
REGISTERS = {"hon": "honorific", "hum": "humble", "pol": "polite", "form": "formal",
             "fam": "casual", "col": "colloquial", "sl": "slang", "male": "male speech",
             "fem": "female speech", "chn": "children's word", "vulg": "vulgar",
             "dated": "dated", "arch": "archaic", "sens": "sensitive"}
_TOKEN = re.compile(r"^([^(\[{~|]+)(?:\(([^)#][^)]*)\))?")
_SURFACE = re.compile(r"\{([^}]+)\}")


def _stem(word):
    """The word without trailing okurigana: 早い -> 早; kana words whole."""
    stem = re.sub(r"[ぁ-ん]+$", "", word)
    return stem or word


_ATTACH = re.compile(r"[一-龯々0-9０-９ァ-ヺー]")
_NUMERAL = re.compile(r"[0-9０-９〇一二三四五六七八九十百千万何数幾]")
# Counters need a number before them (昨日本: 本 is "book" there); verb
# suffixes a verb stem (走り始める, not 今始めた).
COUNTERS = set("本 枚 冊 匹 台 個 杯 回 階 歳 時 分 日 年 週間 時間 か月 月 度 番 軒 円 おき 代".split())
STEM_SUFFIXES = {"続ける", "始める", "だす", "おわる"}


def attached(word, jpn, surface):
    """An affix must be used as one (2026-12-05, 「目は心の鏡」 on ～目):
    a counter after a number, a verb suffix after a verb stem, any other
    kanji suffix (～語, ～家) after a number, kanji or katakana word."""
    if word[-1] in "～〜":                  # prefix: 何～ needs 何本, not 何に
        k = jpn.find(surface)
        nxt = jpn[k + len(surface):k + len(surface) + 1]
        if word[:-1] == "何":                # 何本, 何人, 何時: a counter follows
            return bool(nxt) and any(jpn.startswith(c, k + len(surface))
                                     for c in COUNTERS | {"人", "曜", "回", "階"})
        return bool(nxt and _ATTACH.match(nxt))
    if word[0] not in "～〜":
        return True
    bare = word[1:]
    k = jpn.find(surface)
    prev = jpn[k - 1] if k > 0 else ""
    if bare in COUNTERS:
        return bool(prev and _NUMERAL.match(prev))
    if bare in STEM_SUFFIXES:
        # A verb stem ends in an i- or e-row kana (読み, 食べ, し), not a
        # particle (から, に, で, へ, ね) or て.
        return bool(prev) and prev in "いきぎしじちぢひびぴみりえけげせぜべぺめれ"
    if main._KANJI_CHAR.match(bare[:1]):
        return bool(prev and _ATTACH.match(prev))
    return True


def sentences():
    """(japanese, english, ids, [(head, reading, surface, good, sense)]);
    sense is the index's [NN] sense number, 0 if none."""
    with gzip.open(main.EXAMPLES_FILE, "rt", encoding="utf-8") as f:
        a = None
        for line in f:
            if line.startswith("A: "):
                a = line[3:].rstrip("\n")
            elif line.startswith("B: ") and a:
                jpn, _, rest = a.partition("\t")
                eng, _, ids = rest.partition("#ID=")
                words = []
                for tok in line[3:].split():
                    m = _TOKEN.match(tok)
                    if m:
                        s = _SURFACE.search(tok)
                        sense = re.search(r"\[(\d+)\]", tok)
                        words.append((m.group(1), m.group(2) or "", s.group(1) if s else "",
                                      "~" in tok, int(sense.group(1)) if sense else 0))
                yield jpn, eng.strip(), ids.strip(), words
                a = None


def load_furi():
    """(text, reading) -> [(start, end, kana)], and text -> [readings]."""
    furi, readings = {}, {}
    with open(ROOT / "tools" / "cache" / "furigana.txt", encoding="utf-8-sig") as f:
        for line in f:
            text, reading, parts = line.rstrip("\n").split("|")
            segs = []
            for p in parts.split(";"):
                idx, kana = p.split(":")
                a, _, b = idx.partition("-")
                segs.append((int(a), int(b or a) + 1, kana))
            furi[(text, reading)] = segs
            readings.setdefault(text, []).append(reading)
    return furi, readings


def _apply(head, segs, surface):
    """Mark `surface` by `head`'s furigana segments, as far as it follows the
    head (作る -> 作った keeps 作|つく); None if a kanji is left over."""
    runs, i = [], 0
    for a, b, kana in sorted(segs):
        if a > i:
            runs.append((head[i:a], None))
        runs.append((head[a:b], kana))
        i = b
    if i < len(head):
        runs.append((head[i:], None))
    out, j = "", 0
    for text, kana in runs:
        if surface.startswith(text, j):
            out += f"{{{text}|{kana}}}" if kana else text
            j += len(text)
        else:
            break
    rest = surface[j:]
    return None if main._KANJI_CHAR.search(rest) else out + rest


def word_ruby(head, reading, surface, furi, readings, index):
    """`surface` with its kanji marked {漢字|かな}, or None if unsure.
    Tried in turn: the head's furigana; the surface's own (私達 for 私たち);
    per kanji from the head (お乗り, １２月); a one-kanji-run word written
    with another kanji (速く for 早い: the stem's reading, はや)."""
    if not main._KANJI_CHAR.search(surface):
        return surface
    if not reading:
        rs = readings.get(head, [])
        if len(rs) == 1:
            reading = rs[0]
        else:
            for entry in index.get(head, []):
                kana = [k["text"] for k in entry["kana"]
                        if k["appliesToKanji"] == ["*"] or head in k["appliesToKanji"]]
                if kana:
                    reading = kana[0]
                    break
    segs = furi.get((head, reading))
    if segs is not None:
        r = _apply(head, segs, surface)
        if r is not None:
            return r
    if (surface, reading) in furi:
        r = _apply(surface, furi[(surface, reading)], surface)
        if r is not None:
            return r
    if segs:
        by_char = {head[a]: kana for a, b, kana in segs if b == a + 1}
        if all(c in by_char for c in main._KANJI_CHAR.findall(surface)):
            return "".join(f"{{{c}|{by_char[c]}}}" if c in by_char else c for c in surface)
    h = re.fullmatch(r"([一-龯々]+)([ぁ-ん]*)", head)
    m = re.fullmatch(r"([ぁ-ん]*)([一-龯々]+)([ぁ-ん]*)", surface)
    if h and m and reading and reading.endswith(h.group(2)):
        stem = reading[:len(reading) - len(h.group(2))]
        if stem:
            return f"{m.group(1)}{{{m.group(2)}|{stem}}}{m.group(3)}"
    return None


def sentence_ruby(jpn, toks, furi, readings, index):
    """The whole sentence with furigana marks; kanji it can't place stay bare."""
    out, i = "", 0
    for head, reading, surface, *_ in toks:
        surf = surface or head
        k = jpn.find(surf, i)
        if k < 0:
            continue
        r = word_ruby(head, reading, surf, furi, readings, index)
        out += jpn[i:k] + (r if r is not None else surf)
        i = k + len(surf)
    return fix_kuru(out + jpn[i:])


def fix_kuru(text):
    """来る's 来 is く only before る: き in 来た/来て/来ます, こ in
    来ない/来よう/来られる (the B line gives くる for every form; 2026-12-07)."""
    text = re.sub(r"\{来\|く\}(?=[たてま])", "{来|き}", text)
    return re.sub(r"\{来\|く\}(?=[なよらさい])", "{来|こ}", text)


def fill_furigana(write):
    """Fill blank furigana cells (7th column) from the sentence's B line."""
    lines = OUT.read_text(encoding="utf-8").split("\n")
    want = {}
    for n, line in enumerate(lines):
        if line and not line.startswith("#"):
            c = (line.split("\t") + [""] * 7)[:7]
            if c[3] and not c[6]:
                want.setdefault(c[5], []).append(n)
    if not want:
        print("furigana: nothing to fill")
        return
    furi, readings = load_furi()
    _, index = load_full_jmdict()
    done = 0
    for jpn, _, ids, toks in sentences():
        for n in want.pop(ids, []):
            c = (lines[n].split("\t") + [""] * 7)[:7]
            if c[3] != jpn:
                continue
            c[6] = sentence_ruby(jpn, toks, furi, readings, index)
            lines[n] = "\t".join(c)
            done += 1
            if done <= 12:
                print(c[0], c[6])
    print(f"furigana: {done} sentence(s) filled")
    if write and done:
        OUT.write_text("\n".join(lines), encoding="utf-8")


def spellings(index, word, meaning):
    """The index headwords a kana-only word may stand for: itself, and the
    forms of the JMdict entries read that way whose glosses share a word
    with the card's meaning (かける "to make a phone call" is 掛ける, not
    賭ける "to bet", 2026-12-07; ある "to exist" is 有る, not 或る "a certain").
    None (no limit) if no entry's glosses match."""
    want = words_of(meaning) - {"be", "do", "one", "make", "s"}
    out = set()
    for entry in index.get(word, []):
        if not any(k["text"] == word for k in entry["kana"]):
            continue
        glosses = " ".join(g["text"] for s in entry["sense"] for g in s["gloss"])
        if want & words_of(glosses):
            out |= {k["text"] for k in entry["kanji"] + entry["kana"]}
    return out | {word} if out else None


def register(index, word, kana):
    for entry in index.get(word, []) + index.get(kana, []):
        if (any(k["text"] == word for k in entry["kanji"]) or
                any(k["text"] == word for k in entry["kana"])):
            misc = entry["sense"][0].get("misc", []) if entry["sense"] else []
            return ", ".join(REGISTERS[m] for m in misc if m in REGISTERS)
    return ""


def main_(argv):
    write = "--write" in argv
    words = [(r["word"], r["kana"]) for r in main.seeded_words()]
    words += [(r["word"], r["kana"]) for r in main.load_verbs()]
    have = set()
    rows = []
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                have.add(line.split("\t")[0])
    todo = [(w, k) for w, k in dict.fromkeys(words) if w not in have]
    found_ok = {w for w, _ in todo if w not in NO_SENTENCE}
    if not todo:
        print("word_examples.tsv: nothing to add")
        fill_furigana(write)
        return
    # Match like main.WordSet; affixes (～歳) and (て) decoration stripped.
    bare = {re.sub(r"[～〜]|\(.*?\)", "", w): w for w, _ in todo}
    targets = main.WordSet((b, dict(todo)[w]) for b, w in bare.items())
    easy_rows = [r for r in main.load_words() if r["level"]] + main.load_verbs()
    easy = main.WordSet((r["word"], r["kana"]) for r in easy_rows)
    _, index = load_full_jmdict()
    meaning = {r["word"]: r["meaning"] for r in main.load_words() + main.load_verbs()}
    allowed = {b: spellings(index, b, meaning.get(w, ""))
               for b, w in bare.items() if main._KANA_ONLY.match(b)}
    best = {}
    picked = {ids: w for w, ids in PICK.items()}
    for jpn, eng, ids, toks in sentences():
        if ids in picked and picked[ids] in found_ok:
            b = next(b for b, w in bare.items() if w == picked[ids])
            best[b] = ((False,), jpn, eng, ids)
            continue
        if not MIN_LEN <= len(jpn) <= MAX_LEN:
            continue
        for t in toks:
            b = targets.find(t[:3])
            # The word as written, not another spelling of the same sound
            # (速い for 早い; もたれる, which EDRDG indexes under 持つ): its kanji
            # part, or the kana word, in the sentence's own text; and the
            # same reading when the index gives one.
            if not b or bare[b] not in found_ok or _stem(b) not in (t[2] or t[0]):
                continue
            kana = re.sub(r"[～〜]", "", dict(todo)[bare[b]])
            if t[1] and kana and t[1] != kana:    # 辛い read つらい, not からい
                continue
            if allowed.get(b) and t[0] not in allowed[b]:
                continue
            if ids in BAD_IDS or not attached(bare[b], jpn, t[2] or t[0]):
                continue
            hard = sum(1 for o in toks if o is not t and o[0] not in main.SENTENCE_GRAMMAR
                       and not easy.find(o[:3]))
            # The card teaches the word's first sense, so a sentence the
            # index marks with another one ([02]: 目 as "eye" vs "-th") is a
            # last resort; unmarked ones are fine.
            key = (PICK.get(bare[b]) != ids, hard, t[4] > 1, not t[3], len(jpn))
            if b not in best or key < best[b][0]:
                best[b] = (key, jpn, eng, ids)
    for b, w in bare.items():
        kana = dict(todo)[w]
        reg = register(index, b, kana)
        if b in best:
            _, jpn, eng, ids = best[b]
        else:
            jpn = eng = ids = ""
        rows.append([w, kana, reg, jpn, eng, ids])
        print(f"{w} [{reg or '-'}] {jpn or '(no sentence)'} {eng}")
    found = sum(1 for r in rows if r[3])
    print(f"word_examples.tsv: {len(rows)} row(s) to add, {found} with a sentence, "
          f"{sum(1 for r in rows if r[2])} with a register")
    if write:
        text = OUT.read_text(encoding="utf-8") if OUT.exists() else HEADER
        if text and not text.endswith("\n"):
            text += "\n"
        OUT.write_text(text + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
        fill_furigana(write)
    else:
        print("Dry run; pass --write to apply.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main_(sys.argv[1:])
