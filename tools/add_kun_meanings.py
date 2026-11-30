"""Set the kun_meanings column (11th) of kanji_top1000.tsv and kanji_extra.tsv:
a short meaning for each common (bold, *) kun'yomi, so a kanji with several
meanings shows which one goes with which reading (2026-11-30, user's request:
知 "know, wisdom" didn't say that し(る) is "to know" and し(らせる) "to inform").

Format: `し(る)=to know; し(らせる)=to inform` (reading as in the kun column,
without the *). The card's Kun line shows each meaning after its bold reading.

The meaning is the first sense of the word the reading makes (知 + し(る) ->
知る, read しる): verbs.tsv or words.tsv first (so both decks agree), else
JMdict's first gloss, with parentheses removed. Prefix/suffix readings
(-ごと, うわ-) get none. Existing entries are kept (they may carry hand edits);
only missing ones are added, so rerun it after mark_readings bolds a reading.

Sources: JMdict, (c) EDRDG, CC BY-SA 4.0 (the release pinned in check_data.py).

Usage:
  python3 tools/add_kun_meanings.py           # list the changes
  python3 tools/add_kun_meanings.py --write   # apply them
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_data import load_full_jmdict  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KANJI_FILES = [ROOT / "kanji_top1000.tsv", ROOT / "kanji_extra.tsv"]
KUN, COLUMN = 6, 10  # 0-based: kun'yomi, kun_meanings


def parse(value):
    """`a=x; b=y` -> {a: x, b: y}."""
    out = {}
    for item in value.split("; "):
        if "=" in item:
            k, v = item.split("=", 1)
            out[k] = v
    return out


def short(text):
    """First item of a meaning list, parentheses dropped: "to know"."""
    text = re.split(r"[;,]", text)[0]
    return re.sub(r"\s*\([^)]*\)", "", text).strip()


def our_meanings():
    """(word, kana) -> meaning from verbs.tsv and words.tsv."""
    out = {}
    for name, w, k, m in (("verbs.tsv", 2, 3, 4), ("words.tsv", 1, 2, 3)):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                c = line.split("\t")
                if len(c) > m and c[m]:
                    out.setdefault((c[w], c[k]), c[m])
    return out


def main(argv):
    write = "--write" in argv
    ours = our_meanings()
    _, index = load_full_jmdict()

    def gloss(word, kana):
        if (word, kana) in ours:
            return short(ours[(word, kana)])
        for entry in index.get(word, []):
            if (any(k["text"] == word for k in entry["kanji"])
                    and any(k["text"] == kana for k in entry["kana"])):
                return short(entry["sense"][0]["gloss"][0]["text"])
        return ""

    for path in KANJI_FILES:
        lines = path.read_text(encoding="utf-8").split("\n")
        changed = 0
        for i, line in enumerate(lines):
            if not line or line.startswith("#"):
                continue
            cols = line.split("\t")
            cols += [""] * (COLUMN + 1 - len(cols))
            have = parse(cols[COLUMN])
            new = {}
            for r in cols[KUN].split("、"):
                if not r.startswith("*"):
                    continue
                r = r.lstrip("*")
                if "-" in r:
                    continue
                m = have.get(r) or gloss(cols[1] + re.sub(r".*\((.*)\)", r"\1", r) if "(" in r
                                         else cols[1], r.replace("(", "").replace(")", ""))
                if m:
                    new[r] = m
            value = "; ".join(f"{k}={v}" for k, v in new.items())
            if value != cols[COLUMN]:
                print(f"{path.name}: {cols[1]} {value}")
                cols[COLUMN] = value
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
