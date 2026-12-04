# Bisaya (Cebuano) plan

Status: plan only, nothing built (2026-12-04). Goal: add Bisaya decks without any chance of changing
the Japanese cards, or touching a person's profile that doesn't study Bisaya.

## Isolation rules (non-negotiable)

1. **`main.py` is not edited** for Bisaya. The Bisaya tool is a separate script with its own small
   copy of the AnkiConnect helpers (request, profile switch, add/update by Front). Moving shared code
   into `anki_core.py` is a later, optional step (see "Later"), done only when Bisaya is stable.
2. **Own deck root: `Bisaya::…`.** Every Japanese query is scoped to `"deck:Nihongo…"`
   (`main.py` `deck_query` and the `*_SCOPE` constants), so the Japanese seeds, `--order` and
   `check_drift.py` never see Bisaya cards. The Bisaya script only queries `"deck:Bisaya…"`.
3. **Own note type: `Bisaya`.** Japanese uses the stock `Basic` note type (`NOTE_TYPE` in `main.py`);
   Bisaya must never create, change or restyle `Basic`.
4. **Own deck options preset** (e.g. `Bisaya`), so its new-card and review limits don't change the
   presets the `Nihongo` decks use.
5. **Opt-in per person.** `users/<profile>/user.json` gets `"languages": [...]`. No file or no key =
   `["ja"]` (today's behaviour). The Bisaya script exits 1 on a profile whose list lacks `"bisaya"`.
   `main.py` ignores the key, so verge and future people are unaffected.
6. Same repo rules as Japanese: `.tsv` files are the source of truth, every mode supports `--dry-run`
   and is idempotent, ask before any non-dry run, sources pinned and attributed.

## Layout

```
bisaya/
  bisaya.py          # CLI: --seed-words, --seed-phrases, --seed-grammar, --seed-sentences,
                     #      --dry-run, --profile NAME
  words.tsv          # root word, meaning, part of speech, affix/root note, tagalog, topic, note
  phrases.tsv        # survival phrases (Unsa ni?, Pila ni?, Asa ka padulong?)
  grammar.tsv        # markers ang/sa/ni, affixes mag-/mi-/-on/-an, aspect; each with an example
  sentences.tsv      # Tatoeba (ceb), CC BY
  study/profile.md   # what the user knows in Bisaya, dated log (like study/profile.md)
  tools/
    check_data.py    # TSV checks (duplicates, empty fields, meaning style)
    check_drift.py   # every Bisaya::* card has a TSV row; read-only
    add_sentences.py # pull Tatoeba ceb sentences, pinned source in tools/cache/
```

Decks: `Bisaya::Words`, `Bisaya::Phrases`, `Bisaya::Grammar`, `Bisaya::Sentences`.

## Card design

- **Production first.** The script is Latin, so recognition is cheap: Words and Phrases get two cards
  per note (Bisaya → English and English → Bisaya). Still one note per word (the same "one card per word" rule as the Japanese decks).
- **Roots plus affixes**, not every conjugated form: a `kaon` card, plus Grammar cards showing
  `mikaon / mokaon / nagkaon / kan-on`.
- **Faded Tagalog line** where a cognate exists (`balay` - Tag. *bahay*), flagged when it's a false
  friend. Like the faded kanji-meaning line on Japanese cards.
- One meaning style (short comma list, common sense first, detail in `note`), the same as the Japanese decks.
- No audio for now (Cebuano TTS is weak). No JLPT-style levels; order is by frequency/topic.

## Sources (to confirm licences before use)

- **Meanings, roots, affixes:** Wolff, *A Dictionary of Cebuano Visayan* (1972), Project Gutenberg
  #40074 (~25k entries). Gutenberg lists it public domain in the USA but the text carries a Cornell
  copyright line: use it as a checking reference and write card text in our own words, or settle the
  licence first. Pin the Gutenberg file in `tools/cache/`.
- **Structured entries:** Cebuano Wiktionary via kaikki.org (wiktextract JSON, CC BY-SA). Machine-
  readable; smaller and patchier than Wolff.
- **Frequency order:** Leipzig Corpora Collection, Cebuano (~387k sentences, 2017 community build).
  Not Cebuano Wikipedia: most of it is bot-generated species stubs, which would skew frequencies.
- **Tagalog line:** Tagalog entries from kaikki.org (same dump). The user speaks Tagalog and checks
  cognates and false friends.
- **Sentences:** Tatoeba `ceb` (CC BY), linked to English. Count unknown, probably small; check
  after the download.
- A course or textbook if the user picks one: its lessons become `ref::<source>::<lesson>` tags,
  as with Japanese.

## Steps

1. **Skeleton**: `bisaya/bisaya.py` with the AnkiConnect helpers, `languages` check, note type and
   deck/preset creation; `--dry-run` only. Verify on a fake AnkiConnect (stdlib `HTTPServer`).
2. **Phrases** (~50 survival phrases) → first real seed on `User 1`, after the user's OK.
3. **Words** (~300 most common roots, with topics and Tagalog cognates).
4. **Grammar** cards (markers, affixes, aspect).
5. **Sentences** from Tatoeba.
6. **Skills**: `sync` and `log-lesson` take a language (`ja` default, `bisaya`).

### Safety check on every Bisaya step

Before merging, run the Japanese dry runs on `User 1` and `verge`: every seed and `--order` must
report 0 changes, and `tools/check_drift.py` no drift. Then the Bisaya dry run on `verge` must exit
with "profile does not study bisaya".

## Later (optional)

- Move the duplicated helpers into `anki_core.py` shared by both scripts. Only with the same 0-change
  check on both profiles; if anything changes, don't merge.
- Fast lane for a course (`Bisaya::Lessons`), audio, more people.

## Open questions for the user

- Goal: speaking (phrases + English → Bisaya weighted) or reading (words + sentences)?
- Is there a course or textbook to follow?
- ~~Does the user speak Tagalog?~~ Yes (2026-12-04): the Tagalog line is in.
