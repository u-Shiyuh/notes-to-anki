# Bisaya (Cebuano) plan

**Status: ON HOLD. This is a plan only and nothing is built (updated 2026-12-05, after the safety and feasibility reviews).**
Steps 0-3 can start now. **Answered 2026-12-05:** Bisaya is **for the user only** (`User 1`; no other profile ever gets `bisaya.json`), the goal is **speaking**, and **another person validates** the rows.

**Sources decided 2026-12-05: only human-written material, no bot-generated data and no AI-written card text** (the user doesn't want to sound like AI when speaking). Course: Peace Corps Cebuano materials. Dictionary: Wolff (1972). Spelling: KWF 2022 guide. Checks: the user (speaks Tagalog) and, when possible, a native speaker.

The goal is to add Bisaya decks to `User 1` with no chance of changing any of these:
- a `Nihongo::` card;
- the `Basic` note type;
- a Japanese deck preset;
- the profile of anyone who doesn't study Bisaya (`verge`, future people).

## What changed from the 2026-12-04 draft

| Draft said | Reality | Now |
|---|---|---|
| Opt in through `"languages"` in `users/<p>/user.json`; "main.py ignores the key" | `load_user` exits 1 on any unknown key (`main.py:293-298`). That would break every Japanese seed, `--order`, `check_drift` and `progress` run on that profile | Opt-in file **`users/<p>/bisaya.json`**, read only by the Bisaya tools. `user.json` is never touched |
| Leipzig for word frequency | `ceb_community_2017` is 99.9% ceb.wikipedia bot stubs (kaon ranks about 27,000th). OPUS NLLB, the other option, is machine-mined web text | **No frequency corpus.** Order comes from the Peace Corps course (lesson order), then topics |
| Claude drafts phrases and grammar rows | The user doesn't want AI-written Bisaya | **No AI-written Bisaya text.** Every Bisaya Front and example is copied from the course, Wolff, Wiktionary or Tatoeba, with its source and page. Claude may only transcribe, look up and format; English meanings and notes are paraphrased from those sources |
| binisaya.com as a source | 45,551 entries, probably Wolff-based, but no licence, no download, no API | Not used for data (no scraping). The user may use it as a lookup while studying |
| Wolff: licence unclear, about 25k entries | The book's own notice says it is public domain after 1982. It has about 15k real entries | Wolff is used only to **match and check** words. It never supplies a Front, because its 1972 spelling can't be converted mechanically |
| Tatoeba count unknown | 1,893 ceb sentences; 789 of them link to English | At most about 790 sentence cards, and realistically far fewer (see step 8) |
| No way to enforce the preset rule | `createDeck` puts new decks on Default (id 1), which the Nihongo decks may share | Clone a "Bisaya" preset and assign it to the Bisaya decks, with a guard on `saveDeckConfig` |
| Tags not mentioned | Anki tags are global. Japanese uses `topic_*`, `ref::*` and `grammar` | Every Bisaya tag sits under `bisaya` / `bisaya::` |
| Card order not mentioned | The helper add-on's `repositionNewCards(shift=True)` acts on the whole collection | Bisaya never calls it (see known contacts) |
| Step 6: `sync` and `log-lesson` take a language argument | That would change how the Japanese skills behave | Separate `sync-bisaya` and `log-lesson-bisaya` skills. The `log-lesson` description is narrowed to Japanese in step 0 |

## Isolation rules (non-negotiable)

1. **Shared code and data are not edited.**
   - This covers `main.py`, `tools/*.py`, `users/*/user.json`, `anki_addon/`, the root `*.tsv` files, `sources/*` (except attribution lines in its README) and `study/progress.tsv`.
   - The only shared files that change are agreed text and pointer lines (steps 0 and 9).
2. **`bisaya/bisaya.py` stands alone and never runs `import main`.**
   - Importing main would run `load_user` and `load_dotenv`.
   - Instead it copies the helpers listed under "Code reuse" (about 300 lines).
   - `ANKICONNECT_URL` stays a module global, so the fake Anki can override it.
   - All Bisaya code must run on Python 3.9, the macOS Command Line Tools `python3`. That means no `match` and no `X | Y` type hints.
3. **Everything lives under the deck root `Bisaya`.**
   - Every query uses both filters: `note:Bisaya "deck:Bisaya"`. Anki's `deck:Bisaya` already includes subdecks. `deck:Bisaya*` is not used, because it would also match decks such as "BisayaOld".
   - No Bisaya deck name may start with `Nihongo`.
   - Bisaya decks never go in `LANES`.
4. **Own note type `Bisaya`.**
   - It is created with `createModel` and is never a copy of Basic.
   - A hard assert stops the script if the model name is `Basic` or `Basic (and reversed card)`.
   - Nothing is copied from `ensure_card_style`.
   - Once the model exists, its field list and template count are frozen. A difference in either is **fatal (exit 1)**, because changing them forces a one-way full sync. Only template HTML and CSS may change, through `updateModelTemplates` / `updateModelStyling` on the existing template names.
5. **Own preset "Bisaya".**
   - Create it with `cloneDeckConfigId("Bisaya", cloneFrom=1)`, then call `setDeckConfigId` on `Bisaya` and every `Bisaya::*` deck.
   - `saveDeckConfig` may only target the id recorded in `bisaya/setup.json`, and only after `getDeckConfig` on every non-Bisaya deck shows that id unused. Otherwise the script exits 1.
   - AnkiConnect can't look up a preset by name. The preset id is therefore found through `getDeckConfig("Bisaya")` and cross-checked against `setup.json`. If the `Bisaya` deck is gone but `setup.json` exists, the script refuses to clone again and tells the user to fix it by hand. Otherwise a rerun would create a second "Bisaya" preset.
6. **Each profile must opt in, and the profile is resolved without Anki.**
   - The profile is `--profile`, else `$NOTES_TO_ANKI_PROFILE`, else `User 1`. There is **no** fallback to "the only profile" and no `getProfiles` call to choose one.
   - The opt-in file is `users/<p>/bisaya.json`, containing `{"about": "...", "since": "YYYY-MM-DD"}`.
   - The check runs right after the profile is resolved and **before any AnkiConnect request**, including `version`/`anki_available`, whether Anki is open or closed.
   - If the file is missing, the script exits 1 with `profile '<p>' does not study bisaya (no users/<p>/bisaya.json)`.
   - main.py only opens `user.json` (`main.py:290`), and nothing in the repo lists `users/`. A folder holding only `bisaya.json` is therefore invisible to Japanese code.
7. **bisaya.py never switches profiles.**
   - It never calls `loadProfile`. If `getActiveProfile` is not the target, it exits 1 with `open profile '<p>' in Anki first`.
   - This avoids two problems:
     - each profile switch can trigger an AnkiWeb sync nobody asked for, including on verge's own account;
     - a run killed between switch and restore would leave Anki on the wrong profile.
   - `switch_profile` and `choose_profile` are therefore not copied.
8. **The active profile is re-checked around every write.**
   - Before and after every write call or multi chunk, `write()` calls `getActiveProfile` and exits 1 on any mismatch. The profile could change partway through if someone clicks Switch Profile, or if a Japanese run or G2 runs at the same time.
   - Writes go in chunks of at most 20 actions, not 200.
   - Never run bisaya.py at the same time as a Japanese run or G2.
9. **Write guard.** Every write goes through one `write(action, params)` function, and reads go through a separate function.
   - Allowed actions: `createDeck`, `cloneDeckConfigId`, `setDeckConfigId`, `saveDeckConfig`, `createModel`, `updateModelTemplates`, `updateModelStyling`, `addNotes`, `updateNoteFields`, `addTags`, `removeTags`, `changeDeck`.
   - A deck must be `Bisaya` or start with `Bisaya::`. The model must be exactly `Bisaya`, and after setup its id must match `setup.json`. Note ids must come only from the scoped search.
   - `changeDeck` is refused for any card whose current deck is outside the Bisaya tree, for example a card sitting in a Custom Study (filtered) deck. Such cards are reported instead.
   - **Never allowed:** `repositionNewCards`, `deleteNotes`, `deleteDecks`, `clearUnusedTags`, `removeDeckConfigId`, `loadProfile`, and any action on the `Basic` model.
   - A dry run prints every write it would make.
10. **Owned tags.** Only tags starting with `bisaya` are added or removed. Every other tag on a note is left alone.
11. **No reordering beyond TSV row order.** Bisaya never calls `repositionNewCards`.
12. **A failed write is fatal.** If `anki_request` returns `None` for a write, the script exits 1. It never treats that as "no result".
13. **Setup happens once, on one machine.**
    - The first real `--setup` writes `bisaya/setup.json` (`model_id`, `preset_id`, machine, date), and the user commits it.
    - When that file exists, `--setup` and the seeds refuse to create the model or preset, unless `modelNamesAndIds` already shows that exact model id. Otherwise they exit 1 with `sync AnkiWeb first`.
    - This stops the other PC from making a second "Bisaya" note type before AnkiWeb has brought down the first one.
    - It also stops a stranger's Anki that happens to be called "User 1" from being seeded, since their collection won't have that model id.
    - `--setup` also requires an explicit `--profile`.
14. **Same repo rules as Japanese.**
    - The TSVs are the source of truth, and generators only append.
    - Every mode supports `--dry-run` and is idempotent.
    - Ask before any non-dry run.
    - Sources are pinned and attributed.

### Known one-way contacts (accepted; D3)

- **Japanese `--order` shifts the due numbers of Bisaya cards.** `_front_load` (`main.py:1616`) runs the add-on's `repositionNewCards(shift=True)`, which shifts every new card in the collection. Bisaya cards keep their relative order, but they count as changed and will sync. If this is ever unwanted, the fix is a deck filter in the add-on, which needs an Anki restart.
- **Japanese progress counts Bisaya reviews.** `tools/progress.py:251` uses `getNumCardsReviewedToday`, which counts the whole collection. So `today.reviews` in `study/progress.tsv` will include Bisaya reviews. Every other progress metric is scoped. The fix is listed under "Later", and it must pass G2.
- **Japanese runs switch profiles.** main.py's own dry runs, including G2, open the target profile and switch back. With Anki's "sync on profile open/close" setting, that syncs verge's AnkiWeb account. This is existing Japanese behaviour, not something Bisaya adds. G2 keeps it small (see G2).

## Safety gates

Every step lists the gates it must pass. A step isn't done until they pass.

- **G1 Repo diff.**
  - At step 0, save the base commit: `git rev-parse HEAD > tools/cache/bisaya/base.sha`.
  - Each run of these must print nothing, except the agreed doc and skill lines in steps 0 and 9:
    ```bash
    X=(-- . ':!bisaya' ':!docs/bisaya-plan.md' ':!users/*/bisaya.json')
    git diff --name-only "$(cat tools/cache/bisaya/base.sha)" "${X[@]}"   # commits + working tree
    git status --porcelain --untracked-files=all "${X[@]}"                 # untracked files
    ```
- **G2 Japanese unchanged, before vs after.**
  - Run G2 right before a Bisaya write ("G2-pre") and again right after it ("G2-post"), in one sitting, with no reviews and no AnkiWeb sync in between. The two outputs must be identical.
  - The step-0 output is kept only as a record. Study and TSV edits change `--order` and seed output over time, so a weeks-old baseline is not a valid comparison.
  - Run it with Anki already on the profile being checked, so main.py doesn't switch profiles:
    ```bash
    p="User 1"   # the profile open in Anki
    { for m in kana kanji verbs words numbers sentences lookalikes; do
        python3 main.py --seed-$m --dry-run --profile "$p" 2>&1 | grep -E '^Would|rror'; done
      python3 main.py --order --dry-run --profile "$p"
      python3 tools/check_drift.py --profile "$p"; } > tools/cache/bisaya/g2-$STAGE.txt
    ```
  - Run the verge half only after a step that really wrote to Anki. The user opens verge by hand first, and switches back afterwards.
- **G3 Refusal.**
  - `python3 bisaya/bisaya.py --setup --dry-run --profile verge; echo $?` must print the refusal and `1`, both with Anki open and with Anki closed.
  - After any real write, `bisaya/tools/check_isolation.py --profile verge --absent` must confirm that verge has no `Bisaya` model, no `Bisaya` deck tree and no "Bisaya" preset. It is read-only, and it needs verge open by hand.
- **G4 Fake-Anki self-test.** `python3 bisaya/tools/selftest.py` runs `--setup`, every seed and `check_drift.py` against `bisaya/tools/fake_anki.py`, a stdlib `HTTPServer` running in memory.
  - The fake starts with two profiles: Nihongo decks and notes, `Basic` with Japanese CSS, Default preset 1 shared by the Nihongo decks, and a verge collection.
  - It must assert:
    - the first run creates the model, preset and decks, adds the notes and writes `setup.json`;
    - a second run makes 0 writes;
    - editing a Meaning gives exactly one `updateNoteFields` on the same note id;
    - a tag the user added survives;
    - moving one of a note's 2 cards shows as "moved", not as a duplicate;
    - a card in a filtered deck is reported and not moved;
    - changing a seeded row from `produce=y` to `n` is refused, or reported as needing Empty Cards;
    - `Basic`, preset 1, the Nihongo notes (mod times included) and all of verge are byte-identical before and after;
    - no forbidden action was sent;
    - `--profile verge` sends no request at all;
    - an active profile that isn't the target exits 1 with no write;
    - **the fake switching to verge partway through a seed** exits 1 with nothing written to verge;
    - a "Bisaya" preset id shared with a Nihongo deck exits 1 before `saveDeckConfig`;
    - `setup.json` present but the model id missing gives exit 1 and no `createModel`;
    - a field or template-count diff on an existing model gives exit 1;
    - an AnkiConnect error gives exit 1.
- **G5 Snapshot and compare around every real write** (User 1, reads only, in the same sitting as G2-pre and G2-post).
  - Before the write, `bisaya/tools/check_isolation.py --snapshot` saves the following to `tools/cache/bisaya/snapshot.json`:
    - `findCards "deck:Nihongo"` with `cardsModTime` and `notesModTime`;
    - the `modelTemplates` and `modelStyling` of `Basic`, as a sha256;
    - `getDeckConfig` for every non-Bisaya deck;
    - `modelNamesAndIds`.
  - After the write, `--compare` must show:
    - the same Nihongo ids and mod times;
    - the same Basic sha;
    - the same Nihongo presets;
    - `Bisaya` (with the `setup.json` id) as the only new model.
- **G6 Bisaya data and drift.**
  - `python3 bisaya/tools/check_data.py` flags nothing.
  - `python3 bisaya/tools/check_drift.py` prints `No drift`, and checks that each of these returns 0:
    - `note:Bisaya -"deck:Bisaya"`;
    - `"deck:Bisaya" -note:Bisaya`;
    - the overlap between the Bisaya and Nihongo preset ids.
- **G7 Before any real write.**
  - Run `git fetch`, because the other PC also pushes.
  - **Ask the user to sync AnkiWeb on every device, or to confirm they already have.** Claude never starts an AnkiWeb sync itself.
  - Ask the user to make a backup on User 1 with File → Create Backup, and note the timestamp.
  - Show the dry run and **get the user's OK**.
  - Afterwards, the same dry run must show 0 changes.
  - If Anki ever asks for a one-way (full) sync, stop and ask the user. Never pick Upload until every device has synced, or Japanese reviews made on the phone or the other PC will be lost.

**Rollback**
- **Code:** one commit per step, so `git revert <commit>` undoes a step.
- **Anki:** everything Bisaya is the `Bisaya` deck tree, the `Bisaya` note type and the "Bisaya" preset. To undo, delete them in Anki by hand, in that order (the tools are not allowed to delete). Then delete `bisaya/setup.json`. Nihongo depends on none of them.
- **Profile:** deleting `users/<p>/bisaya.json` makes the script refuse that profile again.

## Layout

```
bisaya/
  bisaya.py              # CLI (below)
  setup.json             # written by the first real --setup: model_id, preset_id, machine, date
  phrases.tsv words.tsv grammar.tsv sentences.tsv
  references.tsv         # course lessons -> the Fronts each lesson teaches
  function_words.txt     # roots check_data accepts without a words.tsv row
  sources/               # committed trimmed copies + README (licences)
  study/profile.md       # what the user knows in Bisaya + dated log (NOT study/profile.md)
  tools/
    sources.py           # --fetch / --verify / --refresh pinned sources
    check_data.py        # TSV checks; exit 1 if anything flagged
    check_drift.py       # TSVs vs deck:Bisaya; read-only
    check_isolation.py   # --snapshot / --compare / --absent; read-only
    lemma.py             # form -> root (kaikki forms first, affix fallback; --selftest)
    add_words.py         # proposes words.tsv rows from the course vocabulary, matched to kaikki/Wolff (dry by default, --append N)
    tagalog_hints.py     # fills empty tagalog/tl_kind cells with "?" proposals
    add_sentences.py     # proposes Tatoeba rows (dry by default, --append N)
    review_sheet.py      # prints held-back rows as a table for the user
    fake_anki.py selftest.py
users/User 1/bisaya.json # opt-in (a new folder holding only this file)
```

- Downloads, snapshots and G1/G2 outputs go to `tools/cache/bisaya/`, which the existing `.gitignore` (`tools/cache/`) already ignores.
- A `bisaya/tools/cache/` folder would **not** be ignored, so don't create one.

## CLI

```
python3 bisaya/bisaya.py --setup | --seed-phrases | --seed-words | --seed-grammar | --seed-sentences
                         [--dry-run] [--no-update] [--profile NAME]
```

- The modes can't be combined. With no mode, the script exits 1.
- `--profile` defaults to `$NOTES_TO_ANKI_PROFILE`, then `User 1`. `--setup` requires it to be given explicitly.
- Seeds refuse to run until `setup.json` exists and its model id is in Anki.
- A dry run prints:
  - the profile, the opt-in result and the active Anki profile;
  - the model: "would create Bisaya (11 fields, 2 templates)", unchanged, a template/CSS diff, or a fatal field diff;
  - the decks it would create;
  - the preset id and name, its changes, and confirmation that no Nihongo deck uses that id;
  - the main.py-style summary: add (notes and cards), rewrite, retag, move, reject, plus cards it won't move (filtered decks) and Produce cards it can't remove;
  - the list of writes.
- There is no `--order`, no prune or delete, no profile switching and no Notion code.
- When this is built, update the module docstring USAGE block and `README.md`.

## Note type `Bisaya` (frozen at step 3)

Adding or removing fields or templates on a note type that already has notes forces a full AnkiWeb sync, and the other PC syncs too. So the field list and the two templates are settled once, before any notes exist. Afterwards only HTML and CSS may change (rule 4).

| # | Field | Content |
|---|---|---|
| 1 | Front | Bisaya word, phrase or sentence. Plain text, no HTML. This is the match key and the sort and duplicate field |
| 2 | Meaning | The repo's single meaning style: a short comma list, most common sense first |
| 3 | Tagalog | **bisaya.py writes it empty unless `tl_kind` is `same`, `cognate` or `false`**. A template can't test for `?`, so the check happens in code |
| 4 | TagalogKind | `same` / `cognate` / `false`, written as a CSS class |
| 5 | Literal | Word-by-word gloss (`Pila ni?` = how-much this) |
| 6 | Example | One short Bisaya example |
| 7 | ExampleMeaning | English for the example |
| 8 | Forms | Common affixed forms (`mokaon, mikaon, gikaon, kan-on`), or the grammar pattern |
| 9 | Note | Usage, register, variants, how it differs from Tagalog |
| 10 | Prompt | **Computed by bisaya.py**, not stored in a TSV. It is the front of the Produce card. If it is empty, no Produce card is made |
| 11 | Source | `Peace Corps 1993, L4 p.37`, `Tatoeba 123_456`, `Wiktionary`, `Wolff`, `user` |

**Card 1, Recognize.** The front is `{{Front}}`. The back shows, in order:
1. the Front;
2. `<hr id=answer>`;
3. the Meaning, large;
4. the Tagalog line: `same` faded, `cognate` faded italic, `false` in red as "≠ Tag. …";
5. Literal, Example with ExampleMeaning, Forms and Note, all faded;
6. Source, small.

**Card 2, Produce.** The front is `{{#Prompt}}{{Prompt}}{{/Prompt}}` and the back is the same as Recognize.

How bisaya.py builds Prompt for rows with `produce=y`:
- the Meaning, plus an optional `(hint)`;
- plus a faded `· Tag. kain` when `tl_kind` is `same` or `cognate`, because English "you" is ambiguous and the Tagalog cue settles it;
- **never** a Tagalog cue for `false`, because it would prime the wrong word.

Whether Produce cards show the Tagalog cue at all is a user choice, confirmed at step 3.

**Changing `produce`.**
- From `n` to `y`: card 2 appears on `updateNoteFields`, which is fine.
- From `y` to `n` on a note that is already seeded: clearing Prompt leaves card 2 with a blank front, and only Tools → Empty Cards removes it. So check_data refuses this change by default. If the user really wants it, the dry run tells them to run Empty Cards themselves.

**CSS.**
- Latin `system-ui` font. Front 2.2em, Prompt 1.6em.
- Every rule is scoped to `.bisaya`, and the colours are night-mode safe.
- No Japanese fonts, and nothing copied from Basic.

**Preset "Bisaya".** About 10 new cards a day (the user picks). Bury new siblings and bury review siblings are both on, so a note's two cards never come on the same day.

**Tags.**
- `bisaya`
- `bisaya::kind::<phrase|word|grammar|sentence>`
- `bisaya::topic::<slug>`
- `bisaya::tl::false`
- `bisaya::ref::<src>::<lesson>` (only with a course)

| Deck | Cards per note (default) |
|---|---|
| `Bisaya::Phrases` | 2 (Recognize and Produce) |
| `Bisaya::Words` | 2 for content words. 1 for markers and particles, which English can't prompt |
| `Bisaya::Grammar` | 1 (Recognize) |
| `Bisaya::Sentences` | 1 (Recognize) |

**One card per word.**
- A Front lives in only one Bisaya TSV, and check_data enforces this.
- Homographs share one row, with both senses in Meaning.
- A one-word phrase such as `Salamat` lives in Phrases, so Words skips it.

## TSV schemas (`bisaya/`)

Shared conventions:
- Files are UTF-8 NFC. They start with `#` attribution and licence lines, then a header row. Row order is the study order.
- `tl_kind` is one of:
  - `same`, `cognate` or `false`;
  - `?`: proposed but not confirmed, so the line is hidden and counts as a to-do;
  - empty.
- `produce` is `y` or `n`. `topic` and `situation` are slugs that become tags.
- `src` is one of `course:<code>:<lesson>:<page>`, `kaikki`, `wolff`, `kaikki+wolff`, `tatoeba:<id>`, `user` (a word the user brings from real life). There is no `own`/Claude value: AI-written Bisaya is not allowed.
- `checked` is one of:
  - empty: **held back from every seed**;
  - `kaikki+wolff`: set by a generator when both dictionaries agree;
  - `tatoeba:<id>`;
  - `user:<date>`;
  - `native:<code>:<date>`;
  - `skip`: kept so the row isn't proposed again, never seeded.

| File | Columns |
|---|---|
| `phrases.tsv` | front · meaning · literal · tagalog · tl_kind · situation · register · produce · hint · words · note · src · checked |
| `words.tsv` | front (root, modern spelling, lower case) · meaning · pos · forms · tagalog · tl_kind · topic · lesson (course, e.g. `pc93::3`) · wolff (matched Wolff headword) · produce · hint · example · example_meaning · note · src · checked |
| `grammar.tsv` | front (a real form, e.g. `mikaon`) · meaning · point (`mi-`) · pattern (`mi- + root`) · literal · tagalog (`kumain`) · tl_kind · example · example_meaning · note · src · checked |
| `sentences.tsv` | id (`ceb_eng` Tatoeba ids) · front · meaning · tagalog (from a ceb-tgl link) · words (roots used) · note · src · checked |
| `references.tsv` (Q2) | ref (`<code>::<lesson>`) · fronts |

Example rows:
```
phrases: Pila ni?	how much is this?	how-much this	Magkano 'to?	cognate	shopping		y		pila kini		course:pc93:4:p.37	user:2026-12-..
words:   kaon	eat	verb	mokaon, mikaon, nagkaon, gikaon, kan-on	kain	cognate	food	pc93::3	káun	y		Mokaon ta!	Let's eat!		kaikki+wolff	kaikki+wolff
words:   langgam	bird	noun		langgam (ant)	false	animals		langgam	y					kaikki	user:2026-12-..
```

**`check_data.py` rules:**
- **Format.** Columns are exact. No tabs, newlines or stray spaces. Text is NFC.
- **Uniqueness.** Fronts are unique across all four files.
- **Fronts are plain text everywhere.** No HTML, no `{{` and no stress accents. (Tatoeba ceb has 0 accented characters, so this rule is safe.)
- **Character set per file:**
  - `words.tsv` and the grammar fronts: lower-case `[a-zñ'-]`.
  - Phrases and sentences: capitals, digits, spaces, quotes and normal punctuation are also allowed.
  - Wolff-looking forms (`ku`, a final `-u`) are a **warning**, not an error.
- **Meanings** follow the house style, ported from `docs/tools.md`.
- **`pos`** agrees with kaikki.
- **Gloss support.** For `src` ≠ `user`, the meaning shares a content word with a kaikki or Wolff gloss. For `src=user`, a `user:` or `native:` check is required. An unknown `src` value (such as `own`) is an error.
- **Tagalog headword check.**
  - Single-token `tagalog` cells in words and grammar must be in the committed Tagalog headword list.
  - In phrases and sentences, each token is checked as a warning only (`Magkano 'to?` is not a headword).
  - `false` needs a `note`.
- **`produce`** may not go from `y` to `n` on a Front already in Anki (read from the last drift cache). Override with `note` containing `empty-cards-ok`.
- **Roots.**
  - Every root in a `words` column is in `words.tsv` or `function_words.txt`. This is a warning until Words is seeded.
  - Every grammar root is in `words.tsv`.
- **Sentences.** Sentence text equals the pinned Tatoeba text unless `note=edited`.
- **References.** `references.tsv` fronts exist.
- **Opt-in files.** `users/*/bisaya.json` files are well formed. `bisaya/setup.json`, if present, is well formed.
- **Provenance.** `src` and `checked` values are valid, and the header has an attribution line for each licence used.
- **Report.** The report also gives held-back counts by `checked` value. These are counts, not flags.

## Sources (pinned in `bisaya/tools/sources.py`: URL, date, size, sha256, licence)

| Source | Use | Licence |
|---|---|---|
| kaikki.org Cebuano `.jsonl.gz`: 19k entries, 4,668 with inflection tables, 397 "Compare Tagalog" notes | meanings, pos, **form → root map**, cognate hints | Wiktionary CC BY-SA 4.0; cite Ylonen 2022 |
| kaikki.org Tagalog `.jsonl.gz` (18,377,886 bytes; fallback: stream `lang_code=tl` out of the 2.9 GB raw dump) | Tagalog line, headword list | CC BY-SA 4.0 |
| Wolff, Gutenberg #40074 `pg40074.txt` (reject the file if the `*** END` marker is missing) | root matching, affix classes, checking | public domain (by its own notice) |
| Peace Corps Cebuano materials, first choice the 1993 *Cebuano Language Packet* (Peace Corps Manila, 368 pp., ERIC); others on Live Lingua | course: lesson order, dialogues, vocabulary, grammar notes | US government work = public domain, **but check each document** (one 1971 Peace Corps text carries a University of Hawaii copyright). Verified PD: dialogues may be copied. Not PD: words only, never sentences |
| KWF, *Giya sa ortograpiyang Sinugbuanong Binisaya* (2022) | spelling reference for Fronts | reference only, nothing copied |
| Tatoeba: ceb sentences, ceb-eng and ceb-tgl links, plus the eng and tgl sentence files | sentences | CC BY 2.0 FR, attributed by id |

**`--fetch`:**
- Downloads into `tools/cache/bisaya/` with HTTP Range resume.
- It refuses partial files: the size and sha256 must match the pin, gzip files must read cleanly to EOF, and Wolff must contain `*** END`.
- An earlier Tagalog download came out truncated (3.7 MB of 18.4 MB), so these checks are required.

**`--refresh`:**
- Rebuilds the committed trimmed copies **only from the pinned cached files**. It never downloads.
- Both kaikki per-language files are marked DEPRECATED upstream, and re-downloading would change their sha.
- It follows the Japanese `sources/` pattern and writes to `bisaya/sources/`:
  - `kaikki-ceb-slim.jsonl` (all entries, trimmed, about 2 MB);
  - `tagalog-headwords.txt` (the full list, about 34k words, a few hundred KB). This is used instead of a subset, which would be circular and couldn't support an offline check;
  - `wolff-subset.txt` (Gutenberg licence text kept);
  - `course-<code>.tsv` (lesson, Bisaya, English, page), transcribed from the verified course document;
  - `tatoeba-ceb.tsv`.

**Wolff spelling.** Wolff's 1972 `u` covers both modern u and o (ulu → ulo, but tubig and buhat keep u), so a blanket u→o replacement would corrupt words. Matching uses a key that strips accents and treats o and u as the same letter. **A Front never comes from Wolff text.** Fronts come from kaikki or from the user.

Never scrape binisaya.com (it has no licence). Don't use Leipzig, OPUS/NLLB or any other machine-mined or bot-generated corpus. No AI-written Bisaya text on any card.

## Steps

One commit per step. Each step follows the user's branch → merge flow, or goes straight to master, depending on decision D1.

### Step 0. Fix the plan text and take the baseline (docs only). Ready now
- **Files:**
  - this file;
  - `.claude/skills/log-lesson/SKILL.md`: **description line only**, changed to say Japanese, so a Bisaya lesson can't append to `words.tsv`;
  - `CLAUDE.md`: the Bisaya paragraph points at the opt-in file, and the tools rule becomes "…live in `tools/` (Bisaya: `bisaya/tools/`, with its own `check_data.py`/`check_drift.py`)".
- **Checks:**
  - Save `base.sha`.
  - Run G1.
  - Run G2 on User 1 and save it as `tools/cache/bisaya/g2-step0.txt`. This is a record only.
- **Done when:** the user has reviewed this plan and the record is saved.

### Step 1. Pin the sources (about 300 lines). Ready now
- **Files:** `bisaya/tools/sources.py`, `bisaya/sources/*`, `bisaya/sources/README.md`.
- **Checks:** G1.
- **Course first:** download the Peace Corps 1993 *Cebuano Language Packet* from ERIC and check its copyright page. Show the user what it says. If it is not public domain, pick another Peace Corps document that is, or use the course for words only. Transcribe its lessons into `bisaya/sources/course-<code>.tsv` with page numbers (copied text, never rewritten).
- **Done when:**
  - `--verify` passes offline on the committed copies;
  - a truncated download is rejected;
  - a second `--refresh` (from cache) leaves `git diff` empty.

### Step 2. Skeleton, fake Anki, isolation tool, checker and drift tool (about 1,000 lines). Ready now
- **Files:**
  - `bisaya/bisaya.py`: the copied helpers, rules 6-9, 12 and 13, `ensure_note_type`, `ensure_preset`, `--setup`;
  - `fake_anki.py`, `selftest.py`, `check_isolation.py`, `check_data.py`, `check_drift.py`;
  - the four TSVs, headers only, plus `function_words.txt` and `references.tsv`;
  - test files with bad rows;
  - `users/User 1/bisaya.json`.
- **Real Anki:** dry runs only.
- **Checks:**
  - G1, G3 and G4.
  - G2-pre and G2-post around the dry runs.
  - `check_data` exits 0 on the empty files and 1 on the bad-row files, with each rule firing.
- **Done when:** `--setup --dry-run --profile "User 1"` lists only the `Bisaya` deck tree, the `Bisaya` model and the "Bisaya" preset.

### Step 3. Freeze the card design, then run `--setup` for real (no code; needs its own approval). Waits only on the card-design OK
- **Before the write:**
  - Show 3 sample cards as text: both sides of Recognize and Produce, including a false friend.
  - The user confirms whether Produce shows the Tagalog cue, and the new cards per day.
  - Then run G7, G2-pre and G5 `--snapshot`.
- **Watch for** a full-sync prompt after `createModel` (not verified either way). If one appears, follow the G7 rule.
- **Done when:**
  - `setup.json` is committed;
  - a second run plans 0 writes;
  - G5 `--compare` is clean, and G2-post matches G2-pre;
  - G3 (`--absent` on verge, with verge opened by hand) passes;
  - G6 (structure only) passes.
- **Before the other PC runs any Bisaya command:** it must sync AnkiWeb and pull `setup.json`.

### Step 4. Phrases, the first real cards (about 60 rows plus `bisaya/study/profile.md`). **Waits on Q1**
- **Content:** the course's first lessons: greetings, courtesy, questions, shopping, transport, food, replies. Only phrases the course (or Tatoeba) actually contains.
- **Workflow:**
  1. Rows are transcribed from the course dialogues and phrase lists (`src=course:…`), or taken from Tatoeba, with `checked` empty. Claude never writes a phrase itself.
  2. `review_sheet.py` shows them as a table.
  3. The user checks every `tagalog`/`tl_kind` cell, and `checked` becomes `user:<date>`.
  4. Run G6, G7, G2-pre and the G5 snapshot.
  5. Seed.
  6. Run the G5 compare, G2-post, then the dry run again (0 changes).
  7. Run G3 and G6 (`check_drift.py`).
- **Speaking goal:** about 100 rows with `produce=y`. **Reading goal:** about 30 rows.
- **Done when:** about 60 notes are in `Bisaya::Phrases` on the "Bisaya" preset and every gate passes.

### Step 5. Core function words (about 70 rows at the top of `words.tsv`, topic `core`). **Waits on Q1**
- **Content:**
  - the pronoun sets (ako/ko/nako/akong …);
  - the markers ang/sa/si/ni/ug/nga, each with its Tagalog contrast in `note`;
  - dili, wala, naa/aduna;
  - kini/kana/kadto and their short forms;
  - time words;
  - usa–napulo, noting that Spanish numbers are used for prices and time.
- Every row comes from the course or Wolff, with its page.
- Markers and particles get `produce=n`.
- **Checks:** the same procedure and gates as step 4.

### Step 6. Course vocabulary (lesson by lesson; `lemma.py`, `add_words.py`, `tagalog_hints.py`; about 500 lines). **Waits on Q1**
- **Pipeline:**
  1. Take the vocabulary of the next course lessons from `bisaya/sources/course-<code>.tsv`, in lesson order.
  2. Map each form to a root:
     - **First** use the form → root map built from the kaikki inflection tables (kaon lists mokaon, mikaon, nikaon, magkaon, nagkaon, pagkaon).
     - **Fallback:** `lemma.py` strips mi/mo/nag/mag/gi/ma/ka/pag/naka/maka, -on/-an/-a, the -in- infix and reduplication, with a **syncope rule** (kan-on → kaon, imnon → inom) and a small exceptions file. Self-test: kaon from nagkaon, mikaon and kan-on; inom from imnon.
  3. Match the root to kaikki and to Wolff (o/u key) for the meaning and pos. `checked=kaikki+wolff` only when both agree; otherwise the row waits for the user.
  4. The Front uses the course's spelling, checked against the KWF guide; a disagreement is flagged for the user, never "fixed" by a script.
  5. `tagalog_hints.py` fills only **empty** cells from kaikki "Compare Tagalog" notes and a sound-change matcher (l↔h/r as in balay/bahay, adlaw/araw; o↔u; identical words). These cells get `tl_kind=?` until the user confirms.
- **Learner order:** lesson order. Within a lesson, `same` roots go after `cognate` and `false` ones (same words are nearly free for a Tagalog speaker); false friends are always kept.
- **Review:** the user reviews each lesson's batch through `review_sheet.py`. Seed lesson by lesson, with the step 4 procedure each time. `references.tsv` produces the `bisaya::ref::<code>::<lesson>` tags.
- **After the course:** extra words come only from Wolff/kaikki by topic, or words the user meets in real life (`src=user`), never from a frequency corpus.
- **Done when:** the course's first lessons are seeded, no `?` is left in them, and the gates pass.

### Step 7. Grammar as contrasts with Tagalog (about 40 rows, from the course's grammar notes and Wolff). **Waits on Q1**
- **Content:**
  - ang/ni/sa vs Tagalog ang/ng/sa, and si/ni/kang for names;
  - actor focus: mi-/ni-, mo-, nag-, mag-, ga-;
  - object focus: gi-, -on, -an, i-;
  - pa- and maka-;
  - the linker nga, and enclitic order.
- Each Front is one real form built from a root already in `words.tsv`, and its example is copied from the course, Wolff or Tatoeba with the source. The Tagalog contrast is confirmed by the user.
- **Speaking goal:** actor focus first. **Reading goal:** object focus and the markers first.
- **Checks:** the same procedure and gates.

### Step 8. Sentences from Tatoeba (`add_sentences.py`, about 200 lines). **Waits on Q1**
- **Selection:**
  - Keep only pairs whose roots are all Fronts in words, phrases or grammar. Allow **at most one unknown token**. Capitalised names (Tom, Mary) and numbers don't count as unknown.
  - 3-12 words, close duplicates skipped, shortest first, `--max 40` per run.
  - Unedited rows get `checked=tatoeba:<id>`.
  - Re-run as Words grows.
- **Expected yield:** small. Only 789 Tatoeba ceb sentences link to English; after about 150-370 roots expect roughly 10-40 sentences.
- **Order:** this step stays **late for both goals**. It is worth running once Words is at least about 500. Until then it gives too few cards to matter.
- **Checks:** the same procedure and gates.

### Step 9. Skills and docs (text only). Ready after step 4
- **New skills:**
  - `.claude/skills/sync-bisaya/SKILL.md`: `git fetch` → check `setup.json` → check_data → ask the user to open User 1 in Anki → Bisaya dry runs → G2-pre and snapshot → ask → seed → compare and G2-post → check_drift.
    - It never runs `--setup` and never runs alongside a Japanese run.
    - AnkiWeb sync happens only on the user's explicit confirmation.
  - `log-lesson-bisaya`: edits only `bisaya/*.tsv` and `bisaya/study/profile.md`, then runs the Bisaya check_data.
- **Existing `sync` skill:** steps unchanged, plus at most one pointer line.
- **Pointer lines:**
  - `CLAUDE.md`: Bisaya decks are never in `LANES`; Bisaya tags are `bisaya::`; never reposition with shift; never run Japanese and Bisaya runs at the same time.
  - `README.md`: a short section plus attribution.
  - `sources/README.md`: kaikki CC BY-SA, Tatoeba CC BY, Wolff PD, the Peace Corps document's verified status.
  - `docs/tools.md`, `docs/decks.md`, `study/profile.md`: one line each ("Bisaya lives in bisaya/study/profile.md").
- **Checks:** G1 (only these files) and G2-pre/post.

### Later (optional; each needs G2-pre and G2-post to match on both profiles, otherwise don't merge)
- `bisaya/tools/progress.py`, writing to `bisaya/study/progress.tsv` and never to `study/progress.tsv`.
- Scope `tools/progress.py`'s review count to Nihongo cards (for example `findCards "deck:Nihongo rated:1"`) instead of `getNumCardsReviewedToday`.
- `bisaya.py --order`, using `setNewOrder` on `deck:Bisaya` cards only, plus a `Bisaya::Lessons` lane for a course.
- A shared `anki_core.py`. This is the only change that edits main.py.
- A deck filter in the add-on's `repositionNewCards`.
- Typing the answer on Produce cards. This adds a field, so it is only possible before any notes exist, or with an accepted full sync.
- Audio.
- Opting in other people: create their `users/<p>/bisaya.json` only after asking them.

## Code reuse: copied from main.py into bisaya.py

| Copy | Change |
|---|---|
| `anki_request` (2122), `anki_available`, `_anki_try` (2141-2172) | A write that returns None counts as a failure |
| `anki_profile` (2220) | Rewritten: resolve the profile without Anki (rule 6), check opt-in, then `anki_available`, then require `getActiveProfile == target` (rule 7). No `use_user`, no `choose_profile`, no `switch_profile`, no restore |
| `anki_multi`, `_field`, `same_html`, `NOTE_OPTIONS` | Chunk size 20; each chunk goes through `write()` with profile re-checks |
| `find_notes` (2300) | `note:Bisaya "deck:Bisaya"` |
| `plan_changes` (2306) | Remove link tags, Notion, prune, adopt, `LANES` and the Japanese owned-tag rules. Owned tags are `bisaya*`. Cards in non-Bisaya decks are reported, not moved |
| `print_plan`, `summarize`, `preview_changes`, `add_or_update_notes` | No `deleteNotes`, no `ensure_card_style`; every call goes through `write()` |
| UTF-8 stdout fix (2609) | none |

New code: `resolve_profile`, `load_optin`, `load_setup`, `write`, `ensure_note_type`, `ensure_preset`, `--setup`.

## Open questions

| Question | Affects | If the answer is… |
|---|---|---|
| ~~Q1. Goal~~ **Answered: speaking** (use the Speaking order) | steps 4-8: `produce` defaults, sizes, order | **Speaking:** Phrases (about 100) → core words → roots → grammar (actor focus) → sentences late and optional. **Reading:** core words → roots (500+) → grammar (object focus) → sentences → phrases (about 30), with `produce=y` only on the top ~150 words. **Both:** the speaking order, with Produce cards on Phrases and content words |
| ~~Q2. Is there a course or textbook?~~ | — | **Answered 2026-12-05:** Peace Corps Cebuano materials (step 1 verifies the document's copyright first). Code goes in `bisaya/study/profile.md` |
| ~~Q3. Native reviewer?~~ | `checked` values | **Answered: another person validates.** Their check is `native:<code>:<date>`; rows wait (held back) until validated |

## Bad card found while studying

- In the Anki reviewer press **Cmd+1** (red flag) on a card that is wrong or sounds unnatural, and keep studying. Use **!** (suspend note) only if it must stop showing at once.
- `bisaya.py --flagged` (read-only) lists red-flagged and suspended `Bisaya` cards with their TSV rows. The row is fixed or set to `checked=skip` in the TSV, the validator re-checks it, and the seed updates the card.
- Bisaya tools never unflag or unsuspend; the user does that by hand after the fix (flag off: Cmd+1 again; unsuspend: ! again or in the Browser).

## Decisions the user must make

- **D1. Git workflow.** `CLAUDE.md` says "commit on master". The user's own "sync" habit is: branch, push, merge to master, and always `git fetch` first. This must be settled before step 9 writes `sync-bisaya`. G1 works either way, because it diffs against `base.sha`.
- **D2. Card design** at step 3: whether Produce cards show the Tagalog cue, and how many new cards a day.
- **D3. Known contacts.** Accept that:
  - Japanese `--order` shifts the due numbers of Bisaya new cards (order kept, cards re-sync);
  - Japanese progress counts Bisaya reviews in `today.reviews`.

  Or ask for the add-on deck filter and the progress fix later.
- **D4. Running G2 on verge** means the user opens verge in Anki by hand, only after steps that really wrote. Alternatively, accept main.py's existing profile switch, which may sync verge's AnkiWeb account.
