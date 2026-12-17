# notes-to-anki

> **The Notion sync is disabled (2026-11-06).** The Notion ledger is outdated and Anki is now the source of truth, so syncing would overwrite newer cards with stale text. `python main.py` without a `--seed-*` option now exits with an error. The code is kept: set `NOTION_SYNC_ENABLED = True` in `main.py` to turn it back on. The Notion sections below describe it for that case. The seeds work as before and don't need Notion or `.env`.

This tool builds Japanese Anki decks for JLPT N5/N4 study. It seeds full hiragana and katakana decks, a deck of the 1,000 most frequent kanji plus every JLPT N5/N4 kanji, your reviewer book's verbs, the JLPT N5/N4 vocabulary, and number and time expressions. It can also sync a Notion "Language Learning Ledger" database into Anki, though that sync is off for now (see the note above).

It is a single Python script that writes cards into Anki through [AnkiConnect](https://ankiweb.net/shared/info/2055492159). It is safe to re-run: new cards are added, and existing cards are updated (text, deck and tags) when their source changes.

## Features

- **Ledger sync:** each Notion row becomes a `Basic` Anki card in a deck named after its `Type` (for example `Nihongo::Vocab`), except `Kanji` rows, which go to `Nihongo::Core Kanji` so all your kanji are in one deck. Each card is tagged with its lesson number.
- **Kana seed:** 208 recognition cards (hiragana and katakana, including dakuten/handakuten and yōon combinations). They go in `Nihongo::Kana::Hiragana` and `Nihongo::Kana::Katakana`.
- **Core Kanji seed:** the 1,000 most frequent kanji (by newspaper frequency) go in `Nihongo::Core Kanji`, in frequency order, so Anki introduces the most common ones first. They're followed by the JLPT N5/N4 kanji that are too rare in newspapers to make the top 1,000 (犬, 牛, 茶, 鳥, 漢, 勉, 昼, 飯, 堂, and five more you already have from your ledger), so every N5 and N4 kanji is covered. Your daily new-card limit sets the pace. Kanji that already have a card from your Notion ledger are skipped, so each kanji has exactly one card.
- **Verb seed:** the verbs from your reviewer book, listed in `verbs.tsv`, go in `Nihongo::Verbs` in book order. Each card shows the meaning, the reading and the group, plus a faded note where one helps (irregular forms, transitive/intransitive pairs, look-alikes). They're tagged `verb`, the group (`godan`, `ichidan`, `irregular`) and `section<N>`. To add the book's next section, append its rows to `verbs.tsv` and run the seed again.
- **Word seed:** the JLPT N5 and N4 words other than verbs (nouns, adjectives, adverbs, counters, numbers, set phrases), listed in `words.tsv`, go in `Nihongo::Words`: a few greetings first, then N5, then N4, most common first within each level. Each card shows the meaning, the reading (unless the word is all kana), a faded note where one helps, and the JLPT level and type. The first word that uses a kana feature the kana decks don't teach (small っ, the long-vowel ー, ティ, フォ…) explains it. Cards are tagged `word`, the type (`noun`, `i_adjective`, `na_adjective`…), `jlpt_n5`/`jlpt_n4`, and `katakana` for loanwords. Two kinds of word are left out: verbs, which come from `verbs.tsv`, and one-kanji words whose Core Kanji card already teaches that reading in bold (木 き, 車 くるま). A one-kanji word with a different reading, like 後 あと, keeps its card.
- **Topic tags:** about 460 everyday words are tagged by topic (`topic_color`, `topic_body`, `topic_family`, `topic_food`, `topic_drink`, `topic_tableware`, `topic_clothes`, `topic_weather`, `topic_nature`, `topic_animals`, `topic_house`, `topic_places`, `topic_transport`, `topic_school`, `topic_work`, `topic_health`, `topic_hobbies`, `topic_shopping`, `topic_people`), from the `topic` column of `words.tsv`. One-kanji words taught on a Core Kanji card (頭, 目, 手…) put the tag on that kanji card. To study a topic, use Custom Study → *Study by card state or tag* and pick the tag. A few everyday words missing from the JLPT lists (ピンク, オレンジ, 紫, 肩, 胸…) sit at the end of `words.tsv` with no level.
- **Numbers & time seed:** number, counter, clock and date expressions as they're written in real life (`3本`, `4階`, `午後2時`, `2:30`, `3月14日`, `¥1,980`), listed in `numbers.tsv`, go in `Nihongo::Numbers & Time` in study order: numbers, prices, people, ages, counters, clock times, durations, dates, months, then phrases that combine them with Words vocabulary (`来年の3月`, `毎週月曜日`). The card back gives the reading in bold (the skill being drilled: さんぼん, よじ, いっぷん, ついたち), the meaning, and a faded note on the sound change. Cards are tagged `numbers` and their group (`counter`, `clock`, `date`…) for Custom Study. Single words such as 一人, 二日, 去年 and the weekdays stay in Words.
- **One card per word:** when a Notion `Vocab` row's word is also in `words.tsv` or `verbs.tsv`, the file owns it. The ledger sync skips the row, and the seed takes over its existing card (moving it and rewriting it, keeping its review history) instead of making a second one. `--prune` leaves such cards alone.
- **Idempotent:** each ledger card carries a `notion_<page id>` tag that links it to its row, so running the script again never creates duplicates, and renaming an `Item` updates its card instead of making a new one.
- **Stays in its lane:** the kana seed only touches `Nihongo::Kana::*`, the kanji seed only its own cards in `Nihongo::Core Kanji`, the verb seed only `Nihongo::Verbs`, the word seed only `Nihongo::Words`, and the ledger sync only cards from your ledger. Core Kanji holds both kinds; the ledger's cards are told apart by their `notion_` tag, so the seed never overwrites your notes. The one crossover: when you add a `Kanji` row to Notion for a kanji that's already in Core Kanji, the sync takes over that card and rewrites it from your row, keeping its review history, instead of making a second card. Tags you add yourself are never removed.
- **Dry-run mode** lets you preview changes before touching Anki. With Anki open, it lists every card that would be added, changed, moved, retagged or deleted.

## Requirements

- Python 3.8+
- [Anki](https://apps.ankiweb.net/) desktop with the **AnkiConnect** add-on (code `2055492159`). Anki must be **open** while the script runs.
- A Notion integration token (only needed for the ledger sync, not the kana seed)

## Setup

1. **Install the dependency**

   ```bash
   pip install python-dotenv
   ```

2. **Create a Notion integration** at <https://www.notion.so/my-integrations>. Copy its *Internal Integration Secret*.

3. **Share your database with the integration.** In Notion, open the database, then go to **⋯** → **Connections** and add your integration.

4. **Find the database ID.** Open the database as a full page. The ID is the 32-character string in the URL, before `?v=`.

5. **Configure `.env`**

   ```bash
   cp .env.sample .env
   ```

   ```ini
   NOTION_TOKEN=secret_xxx
   NOTION_DATABASE_ID=your_database_id
   ```

6. **Install AnkiConnect.** In Anki, go to **Tools** → **Add-ons** → **Get Add-ons**, enter `2055492159`, then restart Anki.

### macOS

The script works the same on macOS, with two differences:

- Use `python3` and `pip3` in place of `python` and `pip`.
- macOS's App Nap can pause Anki while it's in the background, so AnkiConnect stops answering and the script reports it can't reach AnkiConnect. Turn App Nap off for Anki once, then restart Anki:

  ```bash
  defaults write net.ankiweb.dtop NSAppSleepDisabled -bool true
  defaults write net.ichi2.anki NSAppSleepDisabled -bool true
  defaults write org.qt-project.Qt.QtWebEngineCore NSAppSleepDisabled -bool true
  ```

## Notion database schema

| Property | Type | Becomes |
|---|---|---|
| `Item` | Title | Card front |
| `Meaning` | Text | Card back (headline) |
| `Readings` | Text | Card back (under the meaning) |
| `Type` | Select | Deck `Nihongo::<Type>` (`Kanji` → `Nihongo::Core Kanji`) and a tag (defaults to `Vocab`) |
| `Lesson` | Number | Tag `lesson<N>` |
| `Language` | Select | Only `Japanese` rows (or rows with no language) are synced |

Rows are skipped, and listed in the output, when `Item` is empty, starts with `IGNORE`, or has a `Language` other than Japanese.

## Card layout

The card back is formatted for review rather than copied as one block of text:

- **Meaning first**, in bold, so it's the first thing you check your answer against.
- **Readings** on the next line.
- **Side notes** go in small, faded text at the bottom. A side note is anything after ` — ` (space, em dash, space) in `Meaning` or `Readings`. For example, `き(く) kun / ぶん on — 新聞 is N5 vocab` shows the readings on one line and "新聞 is N5 vocab" as a note.
- **Grammar** rows are prose, so each sentence gets its own line with the first one as the headline.
- **Grammar Drill** rows are short practice cards (one prompt, one answer), such as `待つ → て-form` → `待って`. They go to their own `Nihongo::Grammar Drill` deck. Put the prompt in `Item`, the answer in `Meaning` and a short reason in `Readings`. The longer `Grammar` rows stay in `Nihongo::Grammar` as reference notes.

```
FRONT   聞

BACK    hear, listen, ask                      (bold)
        き(く) kun / ぶん, もん on
        新聞(しんぶん, newspaper) is N5 vocab   (small, faded)
```

Kanji cards from your ledger use the layout above, unless the kanji is one of the 1,000 in Core Kanji or listed in `kanji_extra.tsv` (N5/N4 and ledger kanji outside the top 1,000). An Item like `万 (man, 10000)` counts as `万`. Then the card looks like the seed's Core Kanji cards, with your own meaning as the headline and any `—` side notes kept; your `Readings` text is replaced by the readings from the kanji list. The seed's Core Kanji cards show up to four meanings, the on'yomi in katakana and the kun'yomi in hiragana (okurigana in brackets), then the stroke count, JLPT level and frequency rank. Under the on'yomi line, an example such as `e.g. 毎日 (まいにち) every day · N5` pairs an on'yomi with a word that uses it, so you learn the reading in context. The example is the easiest JLPT word available (N5 first, then N4 and so on), and the level after it is the word's own level. In each reading line, the most common reading comes first in bold, with the rarer ones faded after it. "Most common" means the reading WaniKani teaches first. If none of a kanji's kun'yomi are common (such as 発, or 万, whose only kun'yomi is the old word よろず), the whole kun line is faded. So the rule of thumb is: learn the bold reading and the example word, and leave faded readings until you meet them in a word. Above the stroke count, a faded line names the kanji's radical (部首), e.g. `Radical: 氵 さんずい · water` on 海. It's the dictionary (Kangxi) radical, written in the shape it takes in that kanji, so 休 shows 亻 にんべん rather than 人. Kanji that are their own radical (日, 水) have no such line. The radicals and their names are in `radicals.tsv`. They're tagged `kanji`, `core_kanji` and `jlpt_n<level>`.

```
FRONT   連

BACK    take along, lead, join, connect           (bold)
        On: レン                                   (bold)
        Kun: つ(れる)、つら(なる)、つら(ねる)、-づ(れ)   (first bold, rest faded)
        10 strokes · JLPT N3 · #30 by frequency    (small, faded)
```

Verb cards from `verbs.tsv` look like this (a word printed in kana, such as ある, skips the reading line):

```
FRONT   開く

BACK    to open                                     (bold)
        あく
        intransitive (the door opens); transitive: 開ける · also read ひらく   (small, faded)
        Godan (group 1) · ends in く                (small, faded)
```

Word cards from `words.tsv`:

```
FRONT   学校

BACK    school                                      (bold)
        がっこう
        がく + こう shortens to がっこう · small っ = a short pause…   (small, faded)
        N5 · noun                                   (small, faded)
```

The formatting uses inline styles, so it works with Anki's stock `Basic` note type and in night mode. Use `--dry-run` to preview the first few cards.

## Usage

```bash
# Notion sync (disabled; needs NOTION_SYNC_ENABLED = True in main.py)
python main.py                          # sync the Notion ledger into Anki
python main.py --dry-run                # preview the sync without touching Anki
python main.py --no-update              # only add new cards; leave existing ones alone
python main.py --prune --dry-run        # list cards whose Notion row is gone
python main.py --prune                  # ...and delete them

python main.py --seed-kana              # add all hiragana + katakana cards
python main.py --seed-kana --dry-run    # preview the kana seed
python main.py --seed-kana --no-update  # add missing kana only

python main.py --seed-kanji             # add the 1,000 most frequent kanji + N5/N4
python main.py --seed-kanji --dry-run   # preview the kanji seed

python main.py --seed-verbs             # add the verbs in verbs.tsv
python main.py --seed-verbs --dry-run   # preview the verb seed

python main.py --seed-words             # add the words in words.tsv
python main.py --seed-words --dry-run   # preview the word seed

python main.py --seed-numbers           # add the number/time expressions in numbers.tsv
python main.py --seed-numbers --dry-run # preview the numbers seed
python main.py --seed-lookalikes        # add look-alike kanji pairs (both kanji studied; lookalikes.tsv)
python main.py --seed-lookalikes --dry-run  # preview (needs Anki open)
python main.py --seed-sentences         # add the example sentences in sentences.tsv
python main.py --seed-sentences --dry-run   # preview the sentence seed
python main.py --order                  # kanji met in studied words first, then words whose kanji you've studied; verbs the same way, group 1 and group 2 alternating; with tools/cache/examples.utf.gz present, the words that unlock the most Tatoeba sentences (and their kanji) go first
python main.py --seed-words --profile verge  # any mode, on another Anki profile
```

**Anki profiles.** AnkiConnect works on whichever Anki profile is open, so every run first opens the profile `User 1` (or the `NOTES_TO_ANKI_PROFILE` environment variable) and, at the end, reopens the profile that was open before. Pass `--profile <name>` to work on another profile, for example a friend's profile logged into their own AnkiWeb account. If `User 1` doesn't exist and Anki has only one profile, that one is used. `tools/progress.py`, `tools/check_drift.py`, `tools/add_sentences.py` and `tools/readable_sentences.py` take `--profile` too.

A profile can have its own settings in `users/<profile>/user.json`: `ref_sources` (which `ref::` sources its cards carry, for example `["jlpt", "tatoeba"]`; leaving out a book also leaves out its lessons and the Lessons deck) and `order` (`adaptive`, the default, or `default` to have `--order` follow `default_order.tsv`). `tools/progress.py --record` saves another profile's numbers to `users/<profile>/progress.tsv`.

`--order` first fills two fast-lane decks, which have their own daily limits so the main decks' limits stay fixed: `Nihongo::Lessons` gets the new Words, Verbs and Numbers & Time cards a lesson in `references.tsv` mentioned (never kanji), and `Nihongo::Kanji N5-N4` the N5/N4 kanji that are new or not yet mature. Other cards you've already studied never move in. A card goes back to its home deck once it's mature (21-day interval), keeping its history and format.

`--order` moves cards through a small helper add-on in `anki_addon/notes_to_anki_helper/` (AnkiConnect can't reposition cards). Install it once by linking it into Anki's add-ons folder, then restart Anki:

```bash
# macOS
ln -s "$PWD/anki_addon/notes_to_anki_helper" ~/Library/Application\ Support/Anki2/addons21/notes_to_anki_helper
# Windows (PowerShell, as admin)
New-Item -ItemType SymbolicLink -Path "$env:APPDATA\Anki2\addons21\notes_to_anki_helper" -Target "$PWD\anki_addon\notes_to_anki_helper"
```

Without it, `--order` opens the cards in Anki's browser for a manual Cards > Reposition. Reordering verbs needs version 2 of the add-on (restart Anki after updating the repo); without it, the verbs are left in place.

By default, cards already in Anki are brought in line with their source: the text is rewritten when it changed (for example after you fix a meaning in Notion), the card moves deck when you change its `Type`, and old `lesson<N>` / type tags are swapped for the current ones. Pass `--no-update` to only add new cards.

`--prune` deletes cards whose Notion row was deleted or is now skipped (for example renamed to `IGNORE …`). Deleting a card also deletes its review history, so run `--prune --dry-run` first. Prune only deletes cards that carry a `notion_` link tag. Any other card in the ledger decks, such as one you made by hand, is listed but left alone.

The first sync after upgrading to linked cards reports every ledger card under "Tags changed", because each one gets its `notion_` tag once.

## Limitations

- Two rows with the same `Item` and `Type` would be the same card, so only the first one is synced. The other is listed under "Not added".
- A card whose row was deleted *before* it got a `notion_` tag can't be told apart from a hand-made card, so `--prune` won't delete it. Delete it in Anki yourself (the prune output lists it).

## Kanji data

`kanji_top1000.tsv` was generated once and is read locally, so seeding needs no network. Frequency ranks, readings, meanings and stroke counts come from [KANJIDIC2](https://www.edrdg.org/wiki/index.php/KANJIDIC_Project), © the Electronic Dictionary Research and Development Group, used under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). JLPT N-levels and the most-common-reading order (WaniKani's) come from [kanji-data](https://github.com/davidluzgouveia/kanji-data) (MIT). The frequency ranking is based on newspaper text, so news-heavy kanji such as 党 (political party) rank higher than they would in everyday conversation. Ten of the 1,000 have no JLPT level. Example words and their JLPT levels come from [open-anki-jlpt-decks](https://github.com/jamsinclair/open-anki-jlpt-decks) (MIT), built on [Jonathan Waller's JLPT lists](https://www.tanos.co.uk/jlpt/) (CC BY). For kanji with no JLPT word, the example is the most frequent common word in [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project) (© EDRDG, CC BY-SA 4.0), shown without a level. Readings are matched to each kanji using [JmdictFurigana](https://github.com/Doublevil/JmdictFurigana) (CC BY-SA 4.0). Twenty kanji, mostly ones used in names such as 藤 and 岡, have no example. Each kanji's radical comes from KANJIDIC2, and the radical's shape in that kanji (氵 or 水) from [KRADFILE](https://www.edrdg.org/krad/kradinf.html) (© EDRDG, CC BY-SA 4.0); radical names in `radicals.tsv` were written by hand. The "Parts:" line (the components a kanji is built from, e.g. 読 = 言 + 売) comes from [KanjiVG](https://github.com/KanjiVG/kanjivg), © Ulrich Apel, used under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/); meanings of parts that are neither a radical nor a Core Kanji (`parts.tsv`) start from KANJIDIC2.

`word_examples.tsv` (added 2026-12-05 by `tools/add_word_examples.py`) gives every Words and Verbs card one example sentence from the same Tatoeba source and licence, with its Tatoeba ids kept in the row, plus a register label (polite, honorific, casual...) from JMdict.

`sentences.tsv` holds example sentences from [Tatoeba](https://tatoeba.org), used under [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/); each row keeps its Tatoeba sentence ids, and each card shows the Japanese sentence's id. The word indices that say which dictionary word each part of a sentence is come from EDRDG's weekly export of the Tatoeba/Tanaka corpus ([Sentence-Dictionary Linking](https://www.edrdg.org/wiki/index.php/Sentence-Dictionary_Linking)). `tools/add_sentences.py` proposes rows: sentences you can already read, because every word has a studied Words or Verbs card (or is taught by a studied kanji card, or is a particle) and every kanji has a studied Core Kanji card. Rerun it (`--write`) as you learn more, then `--seed-sentences`; put `skip` in a row's note column to keep it off the deck.

`words.tsv` was generated once, too. Its words, readings and glosses come from the N5 and N4 lists of [open-anki-jlpt-decks](https://github.com/jamsinclair/open-anki-jlpt-decks) (MIT), built on [Jonathan Waller's JLPT lists](https://www.tanos.co.uk/jlpt/) (CC BY). Part of speech and the order within each level (newspaper frequency) come from [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project) (© EDRDG, CC BY-SA 4.0). Words that had a Notion card keep that card's meaning and notes.

### Checking the data

`tools/check_data.py` compares `words.tsv` and `verbs.tsv` with the sources above. Pinned copies of them are committed in [`sources/`](sources/README.md) (the JLPT lists, and the JMdict entries for the words in the two files), so it runs offline. After adding rows, run it with `--refresh` to update `sources/`. It flags a word whose type disagrees with the dictionary, a levelled word missing from its JLPT list, and a verb whose group is wrong. It never edits the files; fix flagged rows by hand, then run the seed again.

```bash
python3 tools/check_data.py
```

## Troubleshooting

| Message | Fix |
|---|---|
| `Could not reach AnkiConnect at http://127.0.0.1:8765` | Open Anki and check that AnkiConnect is installed and enabled. |
| `Notion API error 401` | `NOTION_TOKEN` is wrong or has been revoked. |
| `Notion request failed (...); retrying` | Notion rate-limited the run or had a hiccup. The script retries up to 5 times on its own. |
| `Notion API error 404` | The database ID is wrong, or the database isn't shared with your integration. |
| `Set NOTION_TOKEN and NOTION_DATABASE_ID ...` | `.env` is missing, or isn't in the same folder as `main.py`. |
