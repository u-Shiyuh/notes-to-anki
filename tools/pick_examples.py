"""Re-pick the example word (8th column, word|kana|gloss|JLPT level) of every
row in kanji_top1000.tsv and kanji_extra.tsv: the "e.g." line under On: on
Core Kanji cards (2026-12-04, user's request: 懸's example was 懸命, N2, though
一生懸命, N4 and on their Words deck, uses the same reading).

The example is a word that reads the kanji with one of its on'yomi (per
JmdictFurigana), and is not the kanji alone (十 is not an example of 十).
Among those, in order:
  1. the easiest JLPT level (N5, then N4 ... N1), any length;
  2. a word on the user's own decks (words.tsv, verbs.tsv) before others;
  3. the main (first) on'yomi before the others;
  4. the JLPT list's own order (roughly frequency).
A word on the user's decks shows its own meaning there (so both cards
agree); others the JLPT list's gloss.

Common JMdict words that no JLPT list has compete too (2026-12-05, user:
"still a lot of N2-N1 only examples": 三's was 再三, N2, though 三月 is all
N5 kanji), if they appear at least MIN_USES times in the Tatoeba example
sentences (EDRDG's examples.utf, CC BY; so everyday words, not 言質). Such
a word counts as 1.5 levels harder than its hardest kanji (the kanji
files' jlpt column; a kanji with none counts as harder than N1): 三月 (all
N5 kanji) beats an N3 word but not an N4 one. Among them, the most used in
Tatoeba first. The card shows no level for these.

A row's example is only replaced by an easier one (same-level ones stay,
as they may be hand-picked); rows in KEEP are left alone. A replaced
example of N3 or easier moves to the example2 column, so the card shows
both.

Sources: as tools/add_kanji_extra.py (JLPT lists, JMdict, JmdictFurigana),
plus EDRDG's Tatoeba examples.utf (CC BY), as tools/readable_sentences.py.

Usage:
  python3 tools/pick_examples.py           # list the changes
  python3 tools/pick_examples.py --write   # apply them
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_kanji_extra as ake  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KANJI_FILES = [ROOT / "kanji_top1000.tsv", ROOT / "kanji_extra.tsv"]
EXAMPLE, EXAMPLE2 = 7, 11  # 0-based columns
# Non-JLPT words never picked: 出来 (a piece of 出来る in Tatoeba's index),
# and ones too formal for a first example (2026-12-05).
SKIP = {"出来", "割譲", "貸借"}
KEEP = {"夏", "歳"}  # hand-picked: 夏季 (2026-11-06), 何歳 (2026-12-05)


def own_words():
    """(word, kana) -> meaning, from words.tsv and verbs.tsv."""
    out = {}
    for name, w, k, m in (("words.tsv", 1, 2, 3), ("verbs.tsv", 2, 3, 4)):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                c = line.split("\t")
                if len(c) > m:
                    out.setdefault((c[w], c[k]), c[m])
    return out


def kanji_levels():
    """Kanji -> 0 for N5 ... 4 for N1 (5 if it has no JLPT level)."""
    out = {}
    for p in KANJI_FILES:
        for line in p.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                c = line.split("\t")
                out[c[1]] = 5 - int(c[3]) if c[3].isdigit() else 5
    return out


MIN_USES = 10
EXAMPLES = ROOT / "tools" / "cache" / "examples.utf.gz"  # from tools/readable_sentences.py


def word_uses():
    """Headword -> how many Tatoeba sentences use it (examples.utf B: lines)."""
    import collections
    import gzip
    import re
    out = collections.Counter()
    with gzip.open(EXAMPLES, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("B:"):
                out.update({re.split(r"[({\[~]", t)[0] for t in line[2:].split()})
    return out


def word_level(text, levels):
    """How hard a non-JLPT word is: its hardest kanji, plus 1.5 levels."""
    return max(levels.get(c, 5) if ake.KANJI.match(c) else 0 for c in text) + 1.5


def pick(k, ons, furi, jlpt, common, have, mine, levels, uses):
    main = ons[0].lstrip("*") if ons else None
    plain = [r.lstrip("*") for r in ons]
    best = None
    for n, i, text, kana, g, lv in jlpt:
        if k not in text or text == k or not ake.KANJI.search(text):
            continue
        r = ake.on_used(text, kana, k, plain, furi)
        if r:
            own = (text, kana) in mine
            key = (n, not own, r != main, i)
            if best is None or key < best[0]:
                gloss = ake.gloss(mine[(text, kana)]) if own else g
                best = (key, f"{text}|{kana}|{gloss}|{lv}")
    listed = {t for _, _, t, *_ in jlpt}
    for i, text, kana, g in common:
        if (k not in text or text == k or text in listed or uses[text] < MIN_USES
                or text in SKIP):
            continue
        r = ake.on_used(text, kana, k, plain, furi)
        if r:
            own = (text, kana) in mine
            key = (word_level(text, levels), not own, r != main, -uses[text], i)
            if best is None or key < best[0]:
                gloss = ake.gloss(mine[(text, kana)]) if own else g
                best = (key, f"{text}|{kana}|{gloss}|")
    if best:
        return best[1]
    return ake.example(k, ons, furi, [], common, have)


def rank(example, levels):
    """0 for N5 ... 4 for N1; a word with no JLPT level as word_level; 6 for
    no example."""
    parts = example.split("|")
    if len(parts) < 4 or not parts[0]:
        return 6
    if parts[3] in ("N5", "N4", "N3", "N2", "N1"):
        return ["N5", "N4", "N3", "N2", "N1"].index(parts[3])
    return word_level(parts[0], levels)


def main(argv):
    write = "--write" in argv
    furi, jlpt, common = ake.load_furigana(), ake.jlpt_words(), ake.common_words()
    mine = own_words()
    levels = kanji_levels()
    uses = word_uses()
    have = {line.split("\t")[1] for p in KANJI_FILES
            for line in p.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")}
    for path in KANJI_FILES:
        lines = path.read_text(encoding="utf-8").split("\n")
        changed = 0
        for i, line in enumerate(lines):
            if not line or line.startswith("#"):
                continue
            cols = line.split("\t")
            if cols[1] in KEEP:
                continue
            ons = [r for r in cols[5].split("、") if r]
            new = pick(cols[1], ons, furi, jlpt, common, have, mine, levels, uses)
            # Only for an easier level (or a level where there was none), so
            # same-level examples, which may be hand-picked, stay.
            if new and new.split("|")[0] not in SKIP and rank(new, levels) < rank(cols[EXAMPLE], levels):
                old = cols[EXAMPLE].split("|")
                nw = new.split("|")
                print(f"{path.name}: {cols[1]} {old[0]} {old[-1] if len(old) > 3 else ''}"
                      f" -> {nw[0]} {nw[-1]}")
                # A replaced N3-N5 example stays as the second one (column 12).
                cols += [""] * (EXAMPLE2 + 1 - len(cols))
                if rank(cols[EXAMPLE], levels) <= 2 and not cols[EXAMPLE2]:
                    cols[EXAMPLE2] = cols[EXAMPLE]
                cols[EXAMPLE] = new
                lines[i] = "\t".join(cols)
                changed += 1
        print(f"{path.name}: {changed} line(s) to change")
        if write and changed:
            path.write_text("\n".join(lines), encoding="utf-8")
    if not write:
        print("Dry run; pass --write to apply.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
