# Scripture of All Truths — Bereshith to Revelation, with the Apocrypha

A static web reader for the canon, built directly from the source PDFs in `SCRIPTURE/`.
Each chapter has its own dedicated page that **renders the verse text extracted from
the original PDF in PDF order**, so verse numbering and chapter arrangement match the
source. A "PDF" link on each chapter page lets you cross-reference the original
typesetting. Hebrew transliterations (BERĔSHITH, SHEMOTH, YAHUSHA, …) are used in all
navigation.

## Structure

```
index.html            # HOME — Daily Bread, continue reading, reader, marks
books.html            # Book table of contents (106 books grouped by section)
book.html             # Chapter index for a single book (?id=<bookid>)
chapter.html          # Renders verses for a chapter (?id=<bookid>&ch=<n>)
search.html           # Find a verse or phrase across all 106 books (?q=…)
manifest.webmanifest  # Install as an app (with sw.js, the offline cache)
sw.js                 # Service worker: pages, fonts and every book read stay on the device
besorah-offline.html  # Standalone single-file reader (open with file://)
start.bat             # One-click launcher (Windows)
start.command         # One-click launcher (macOS)
start.sh              # One-click launcher (Linux)
assets/
  style.css           # Site theme (Dark / Light / Sepia, print layout)
  besorah-ui.js       # Settings ("Aa"), glossary, quick picker, ← → and swipe, copy/share
  besorah-search.js   # Full-text verse search (web pages and offline edition)
  fonts/              # Cardo, bundled (SIL OFL) — no font service needed
  icons/              # App icons
  besorah-ids.js      # Book ids that have changed, and what they changed to
  besorah-marks.js    # Bookmarks, marked text + last-read (localStorage)
  besorah-tts.js      # Read-aloud player: recorded narration where a chapter
                      #   has one, else the device voice (Web Speech API; offline)
  besorah-home.js     # The home page panels (shared with the offline edition)
  DailyBread.js       # 480 daily portions, each a whole passage (generated)
  pronunciation.js    # How the Hebrew-roots vocabulary is spoken
  words.js            # How a word must appear on the page
  daily-bread.json    # The hand-written portions DailyBread.js is built from
  index.json          # Book → chapter → PDF page mapping
  text/<bookid>.json  # Extracted verses per book (generated)
SCRIPTURE/
  *.pdf               # Original source PDFs (do not edit)
scripts/
  sweep_text.py       # Audits/repairs every book (markers, word forms, markup)
  build_daily_bread.py # Checks daily-bread.json, builds assets/DailyBread.js
  unify_names.py      # One name, one spelling: finds and settles variant forms
  extract_index.py    # Builds assets/index.json by scanning the PDFs
  extract_text.py     # Builds assets/text/*.json by extracting verse text
  transliterate.py    # Applies CLAUDE.md Hebrew-roots transliteration rules
  fix_broken_words.py # Repairs words split by PDF line breaks (e.g. "moun tains" -> "mountains")
  build_offline.py    # Bundles everything into besorah-offline.html
  audit_against_source.py # Every verse, word for word, against its PDF page
  narrate.py          # Records chapters in a natural voice (Kokoro)
  narration_phonemes.py # Every Hebrew word as exact phonemes for that voice
narration/
  manifest.json       # Which chapters are recorded, in which voices
  <voice>/<book>/<n>.mp3 + .json   # A chapter's reading and its verse timings
  samples/            # The one-minute voice sampler, in four voices
```

## Sections covered

- **Torah** (5 books) — Bereshith, Shamoth, Wayyiqra, Bamidbar, Dabarim
- **Nabi'im** (22 books) — Yahusha through Mal'aki
- **Kethubim** (12 books) — Tehillim, Mishle, Iyob, … 2 Dibre haYamim
- **Messianic Writings** (27 books) — Mattithyahu through Ḥazon (Revelation)
- **Apocryphal Books** (4) — Ḥanok (Enoch), Yashar (Jasher), First & Second
  Book of Adam and Eve
- **Testaments of the Twelve Patriarchs** (12)
- **Ethiopic & Eastern Apocrypha** (23) — 1–4 Maccabees, Tobit, Judith, Sirach,
  Wisdom, Baruch, Jubilees, 1 Enoch, the Book of Giants, 1 Clements,
  Shepherd of Hermas, …
- **Dead Sea Scrolls — Additions** (1) — Tehillim 151–174, the psalms the
  Dead Sea Scrolls carry beyond the 150 (11QPsᵃ and the fragmentary
  scrolls), numbered on from Tehillim as the edition numbers them

Total: **106 books**.

## Reading comforts

| Feature | Where |
|---|---|
| **Light, Sepia or Dark** — or follow the device (the default) | the round **Aa** button, bottom-right of every page |
| **Text size**, 85%–170% | Aa → Text size; everything scales, menus included |
| **Compact reading** — "(YAHUAH) HWHY" reads as Yahuah, and the bracketed English after a Hebrew word ("qadash (Set Apart)") steps aside | Aa → Compact reading |
| **Glossary** — tap any dotted Hebrew word (shamayim, berith, naḇi, chesed …) for its meaning and how to say it, with a 🔊 button. Names are tappable too — Ya'aqoḇ ("heel-holder — Jacob"), Mosheh, Yerushalayim, the Name's titles (Aluahim, Mashiach, Yasharal) and the Watchers and giants of Ḥanoḵ — underlined more lightly; the canon's spellings of one name (Ya'aqoḇ / Ya‛aqoḇ, Yoseph / Yosĕph) share one entry, and a people (Kena'anites, Yasharalites) is explained through its name. About 330 names, covering 85% of the Hebrew names in the text | any verse, every book |
| **Search the text** — words in order, ignoring case, diacritics and apostrophe style; a reference ("Bereshith 1:1", "John 3:16") offers a Go-to link | 🔍 in the chapter bar, Search on the home page, `search.html` |
| **Go to** — pick a book and chapter from the chapter bar | tap the book name ▾ |
| **Turn chapters** with ← / → or a horizontal swipe on the text | chapter page |
| **Copy / Share a verse** with its reference ("— Tehillim 23:1 (The Besorah)") and a link to it | tap a verse |
| **Print** — just the text, black on white | the browser's Print |
| **Install** — add to the home screen / install the app; opened once over http(s), it works offline, and Aa → "Keep all 106 books on this device" saves the whole canon | any page |

All of it lives in `assets/besorah-ui.js` and `assets/besorah-search.js`,
shared by the web pages and the single-file offline edition. Preferences
stay on the device (`localStorage`), and are applied before first paint so
a Light reader never sees a flash of Dark. Keyboard focus is always visible,
and the icon-only controls carry screen-reader labels.

The glossary and compact mode work by wrapping words in spans as a chapter
is drawn — never by changing a character of the text — so marks (which are
stored as character offsets), read-aloud and copying are unaffected. A
check over all 48,487 verses confirms the text is identical before and after.

## The home page

Opening the reader lands on the home page (`index.html`, or `#/` in the
offline edition), which gathers everything you need to start reading:

| Panel | What it does |
|---|---|
| **Daily Bread** | A portion of scripture with a short reflection, chosen for the day — see below. Press **Read to me** to have it spoken, or open the whole chapter. |
| **Continue reading** | Picks up at the last chapter you had open. |
| **Choose your reader** | Who reads to you: the voices installed on your device, with a speed slider and a **Hear this reader** sample so you can compare them. Your choice is remembered and used on every chapter. |
| **Tehillim** | Today's psalm (the 150 songs walk through the year), a taste of it, a "go to chapter" box, and every chapter one tap away. |
| **Mishle** | The same, following the day of the month — the traditional way to read the 31 proverbs. |
| **Marked text** | Every passage you have marked while reading, quoted with its reference. Click one to jump straight back to it in the chapter. |
| **Bookmarks** | Whole chapters and single verses saved with ☆, plus Export/Import of everything you have kept. |

The full table of contents now lives on **All Books** (`books.html`).

The taste on the Tehillim and Mishle panels is not simply the chapter's first
line. A book can open with its own title ("The proverbs of Shelomoh son of
Dawiḏ, sovereign of Yasharal:"), and one line of a psalm usually stops well
before the thought does, so the taste passes over a heading, runs on verse by
verse until it has a whole sentence to show, and ends at the end of a sentence
or a clause rather than in the middle of a word.

### Daily Bread

`assets/daily-bread.json` holds the portions: **480 of them**, so a reader
receives a different one every day for well over a year before any comes
round again — and the cycle only restarts once every one has been served.
The card itself says nothing about this; it just shows the day's portion.

**Every portion is chosen and written by hand.** An earlier version picked
passages by keyword and gave each a line from a bank of stock sayings filed
under a theme. Those lines were written for a theme, never for the passage,
and read as generic beside the verses they sat under; the keyword search
also served things no one would choose (the sign-off of a letter, the middle
of an argument). Both are gone. Now:

- the **title** is a phrase from the passage itself;
- the **reflection** is written for that passage alone — who is speaking, to
  whom and when, what these verses say in their own words (quoted), and
  where Scripture takes the same words up again. No sentence is shared
  between two portions;
- a portion is a **passage, never a lone line**: two or more consecutive
  verses, beginning where a sentence begins and ending where one lands;
- the Names in the reflection carry the same styling as in the verses.

`scripts/build_daily_bread.py` checks every entry against the canon (the
verses exist and run in order, nothing begins mid-sentence, no verse is
served twice, no reflection repeats another) and refuses to build if any
fails. It also lists every quoted phrase that is not in the passage printed
above it, so quotations from elsewhere can be checked by eye. Then it writes
`assets/DailyBread.js`. Only references are stored — the verse text is read
from `assets/text/` at run time, so a portion can never drift from the canon.

Check and regenerate after any change to the portions or the text:

```bash
python3 scripts/build_daily_bread.py
```

## Beyond the text — Extra Features

Three companion pages live in `Extra Features/`, dressed in the same
parchment-on-dark gold as the reader and linked from the home page under
**Beyond the text** (each page links back, and to its two companions):

- **The Earth** (`earth.html`) — the world within the firmament, drawn on a
  full-screen canvas: the earth stands fast while the sun and moon run
  their courses overhead, with the clock and moʽedim of the day in the
  corner. The sites of the Scriptures — Shekem, Bĕyth Ăl, Mount Moriyah,
  Sedom, and dozens more — **appear as you actually read**: the reader
  keeps a quiet ledger of which chapters you have opened (`besorah:visited`
  in localStorage, written by the chapter pages and the offline edition
  alike), and each site is revealed when your walk through Berĕshith,
  Shamoth, Bamiḏbar or Daḇarim reaches it. A button shows all sites at
  once if you would rather not wait.
- **The Calendar of Ḥanoḵ** (`calendar-of-hanok.html`) — the 364-day year
  of the courses of the lights, month by month with the Shabbath columns,
  the seasons of the sun's course, and every appointed time marked in its
  day.
- **The Appointed Times** (`appointed-times.html`) — the seven moʽedim on
  the wheel of the year, each with the Scriptures that command it and a
  count of the days until the next.
- **The Ten Words** (`ten-commandments.html`) — Aseret haDeḇarim engraved
  on the two tablets in Paleo-Hebrew, each Word with its Scripture, and
  the ancient aleph-bĕyth card by card, each sign with the picture it
  bears and the meaning it carries.

## Marking text

**Touch any verse** and a small menu opens where you touched, with two
options: **✎ Mark Text** and **▶ Start Reader**. Nothing happens until you
choose — touching a verse never starts the reader on its own.

- **Mark Text** keeps the whole verse. To keep just a phrase, select the
  words first and the same menu appears for the selection.
- **Start Reader** begins reading aloud from that verse.
- Touching an existing highlight offers **✕ Remove Mark** and **Start
  Reader**.

Marked passages are highlighted in gold and gathered in the Marked text panel
on the home page. Marks work in verses and in the long-form prose books, may
span divine names, and merge when they overlap.

Marks are stored in your browser's `localStorage`, exactly like bookmarks —
nothing is sent anywhere. They are included in the home page's **Export** file,
so they move with your bookmarks between devices or browsers.

## Reading features

Each chapter page includes a **🔊 Read aloud** player. It uses the browser's
built-in speech engine (the Web Speech API) and the voices already installed on
your device, so it needs **no internet, no account, and no external service** —
it works the same offline as online, including inside `besorah-offline.html`.

- **Read / Pause / Stop** the current chapter.
- Each verse is **highlighted and scrolled to** as it is spoken.
- **Touch any verse** for a menu offering **Start Reader** (read from there)
  or **Mark Text** — the reader never starts on its own from a touch.
  Touching the verse *number* still toggles a bookmark, as before.
- A **speed slider** and **voice picker** let you tune the narration; your
  choices are remembered on your device (`localStorage`) and never leave it.
  The same settings are on the home page under **Choose your reader**.

### Fullscreen

Every page — the home page, the book lists, every chapter, and the offline
edition — carries a small **⛶ fullscreen button** in the bottom-right
corner. Click or tap it (or press **F**) to read with nothing on screen but
the text; press it again, or **Esc**, to come back. It works on desktop
browsers and Android phones through the standard Fullscreen API.

iPhones do not offer that API to web pages, so there the button stays out
of the way; instead, every page carries the "add to home screen" metadata —
open the site in Safari, share → **Add to Home Screen**, and the Besorah
opens fullscreen from its own icon, no browser chrome at all.
- The player defaults to the **best-sounding voice** your device offers
  (preferring "natural"/"neural"/enhanced voices) until you pick another.

**Pronunciation** lives in `assets/pronunciation.js`. Generic device voices have
no idea what to do with "Ya'aqoḇ" or "Yahrushalayim", so the player feeds the
speech engine a **phonetic respelling** — the text on screen is never changed,
only what is spoken. Three layers, in order:

1. a **lexicon** of 430+ respellings covering the vocabulary that actually
   occurs in these books, written as hyphenated syllables ("yah-oo-wah",
   "meez-beh-akh") because every engine treats a hyphen as a syllable break;
2. **affix rules** so possessives, Hebrew plurals and the welded "ha-" article
   resolve through their stem (`mizbe'achot`, `Aluahim's`, `haMashiach`);
3. **orthographic rules** for the long tail — ḇ→v, ḥ/ḵ→kh, ĕ→e, q→k, the ayin
   mark dropped, and the characteristic endings (-yahu, -im, -oth) spelled the
   way an English voice reads them.

Together they cover **93% of every set-apart word spoken across the canon**;
`python3 scripts/sweep_text.py` reports that figure and names the most common
words still falling through to the rules, so the lexicon can be extended where
it matters. To refine one pronunciation, edit its line in
`assets/pronunciation.js` and rerun `build_offline.py`.

**Punctuation is never spoken.** Voices differ wildly in what they read out —
some announce "slash", "dash", "asterisk", even "comma" — so every mark is
taken out of the string handed to the engine. The pauses survive, because
they do not come from the marks: the player has already cut the passage into
sentence-sized utterances, and the gap between two utterances is what a
listener hears as the end of a sentence. A hyphen becomes a space rather than
vanishing, since it is what separates the syllables of a respelling.

Voice quality still depends on the voices your operating system provides. If a
chapter has no extractable text, the player hides itself for that chapter.

### Recorded narration — a natural voice that knows the Hebrew

A device voice is only as good as the device, and even with respellings it
guesses at "Ya'aqoḇ". So the canon can also be **recorded** with
[Kokoro](https://github.com/hexgrad/kokoro), an open neural voice (Apache
licence, runs on an ordinary computer, no account or API). Where a chapter
has a recording the player uses it automatically; everywhere else it reads
with the device voice exactly as before.

- The voice list on a recorded chapter begins with **Recorded — …**. Pick a
  device voice there to switch back; the choice is remembered.
- Each verse is lit from the recording's own timings, **Start Reader** on a
  verse jumps the recording to that verse, and the speed slider changes the
  playback rate without changing the pitch.
- The lock screen / headset play-pause buttons work where the browser
  offers them.

**No Hebrew word is left to the voice's guesswork.** A neural voice reads
spelling, and transliteration is not English spelling. So before a verse
reaches the voice, `scripts/narration_phonemes.py` replaces every Hebrew
word with exact phonemes built from the *same* lexicon the device reader
uses (`assets/pronunciation.js`, which follows the pronunciation column of
`CLAUDE.md`):

| written | lexicon | spoken as |
|---|---|---|
| Yahuah | yah-oo-wah | `jɑuwˈɑ` |
| Dawiḏ | dah-weed | `dɑwˈid` |
| Ya'aqoḇ | yah-ah-kohv | `jɑˌɑkˈOv` |
| shamayim | shah-mah-yeem | `ʃɑmˈɑjim` |
| Ruach | roo-akh | `ɹˈuɑx` |
| Yahrushalayim | yah-roo-shah-lah-yeem | `jˌɑɹuʃɑlˈɑjim` |

Across the canon that is 70,029 words from the lexicon and 3,785 more —
rarer names that carry a Hebrew mark — read letter by letter with the same
sound values. Stress follows Hebrew: the last syllable, except the
well-known penultimate shapes (sha-MA-yim, Ali-YA-hu, RU-akh, ME-lek); the
`STRESS` table in that file overrides the rule for any single word. English
is left to the voice. What is spoken is the verse as a listener should hear
it: footnotes, the paleo letters and the bracketed glosses are left out,
and "(YAHUAH) HWHY" is simply "Yahuah". Each chapter opens with its name
("Bereshith, chapter one.").

To change how one word is said, edit its line in `assets/pronunciation.js`
(both readers follow it), then re-record; only chapters whose spoken words
changed are recorded again.

```bash
pip install -r scripts/narration-requirements.txt    # once; ffmpeg is needed too
python3 scripts/narration_phonemes.py Yahuah Dawiḏ   # how a word will be said
python3 scripts/narrate.py --sample --voice am_michael   # a one-minute voice sampler
python3 scripts/narrate.py tehillim:23 bereshith:1-3     # some chapters
python3 scripts/narrate.py mattithyahu                   # a whole book
python3 scripts/narrate.py --all --shard 1/8             # the canon, one part of eight
python3 scripts/narrate.py --all --plan                  # how big the job is
```

Each chapter becomes `narration/<voice>/<book>/<chapter>.mp3` with a small
`.json` of verse timings beside it, and `narration/manifest.json` lists
what exists — that file is all the reader page consults. Voices are
Kokoro's (`af_heart`, `af_bella`, `am_michael`, `am_fenrir` …); `--speed`
defaults to 0.92, a reading pace.

**The size of the whole canon.** 2,115 chapters are about **160 hours** of
audio. Kokoro records at 4–5× real time on a four-core computer with no
graphics card, so the whole canon is roughly **35–40 hours of computing**
for one voice — a weekend on one machine, or an hour or two split across
several with `--shard` — and about **2.2 GB** as 32 kbps MP3. That is more
than a GitHub Pages site may hold (1 GB), so the full library should live
somewhere else — a second repository's Pages site, the Internet Archive,
any static file host — with its address in the `"base"` field of
`narration/manifest.json` (e.g. `"base": "https://example.org/narration/"`).
The player fetches the timings and the audio from there. This repository
carries a starter set of chapters so the feature can be heard at once, and
`narration/samples/` holds the same one-minute sampler in four voices.

**Recording it without your own computer.** `.github/workflows/narrate.yml`
does the same job on GitHub's machines. It never runs by itself: open the
repository's **Actions** tab → **Record narration** → **Run workflow**, choose
a voice, and it splits the canon across sixteen machines (two to three
hours each), then leaves one artifact, `narration-<voice>`, holding every
mp3, its timings and the manifest — download it and upload the folder to
wherever the recordings will live.

The single-file `besorah-offline.html` cannot reach recordings (a page
opened from disk may not fetch them), so it keeps the device voice.

## Keeping the text clean

The canon is extracted from typeset PDFs, and extraction leaves scars: a word
split across a column break ("command ments"), a word welded to its neighbour
("becausethey"), or a verse number the typesetter printed inline — `[19]`, which
the scanner reads as `[19J` — sitting in the middle of a sentence.

`assets/words.js` is the single place where the correct form of a word is
recorded (`JOINS`, `SPLITS`, `TYPOS`), and `scripts/sweep_text.py` reads those
same tables so the data and the site can never disagree:

```bash
python3 scripts/sweep_text.py            # audit all 106 books (exit 1 on issues)
python3 scripts/sweep_text.py --fix      # repair, then report every change
python3 scripts/sweep_text.py --verbose  # list each issue individually
node scripts/check_render.js             # render all 48,487 verses, fail on anything visible
python3 scripts/check_words_parity.py    # prove words.js and the sweeper agree
```

`check_render.js` is the exhaustive check: it runs every verse through the
same repair and escaping the chapter page uses, then fails on a stray
bracket, asterisk, minus sign, verse marker, unescaped tag, scanner quote
scar, doubled space or empty render. `check_words_parity.py` runs both
implementations of the rules — the browser's and the sweeper's — over every
verse and fails if they ever differ, which is what keeps the page and the
data in step.

### Word for word against the page

`scripts/audit_against_source.py` is the widest check: it lines **every
verse** up against the words printed on its PDF page and reports each place
where the two differ — a word on the page that the reader lacks, a word in
the reader the page does not print, a different word. The page is read
twice, by two independent extractors (`--columns` selects the second), and
a difference only counts when both readings show it; that removes the
noise of two-column layouts, running heads and letter-spaced titles.

```bash
python3 scripts/audit_against_source.py --pairs            # every book
python3 scripts/audit_against_source.py --columns iyob     # second reading, one book
```

It carries the page text through the same transliteration the reader got,
so what remains is either the edition's deliberate house wording (Favour →
Chen, high priest → kohen gadol, Set-apart Spirit → Ruach HaQadash) or a
real defect. The last full run found the 66 canonical books in agreement
with their pages; the defects it and a spelling pass over all 48,487 verses
turned up — scan misreads (carne/came, corne/come), footnote letters welded
onto words ("childswho"), words run together or broken at a line end, lost
hyphens in compound names, a study note run on to Estĕr 10:3, English words
the El→Al rule had caught ("Alevated") — are repaired in
`restore_source_defects.py` and recorded there verse by verse.

### Nothing may go missing

A scar a reader can see is one thing; a verse that never arrived is
another. Two checks answer for the second, and they answer differently, so
both are needed.

```bash
python3 scripts/find_missing_text.py              # every book against its PDF
python3 scripts/find_missing_text.py adam-eve-1   # one or more books
python3 scripts/find_missing_text.py --all        # keep the page apparatus too
```

`find_missing_text.py` re-reads each book's own pages out of the source PDF,
runs that raw English through the same transliteration the reader sees so
the two sides speak one vocabulary, and then asks of every word on the page:
does it sit inside any run of five consecutive words that also appears
anywhere in `assets/text/`? Words that fail are gathered into runs, and a run
of ten or more is text the extractor dropped. The comparison is made against
the whole canon rather than the one book, because the page a book ends on
carries the opening of the next — that opening is not missing, it is in the
neighbouring file. Chapter headings, running headers and page numbers are
counted but not printed: they are on the page, and the extractor is right to
leave them off it.

The check has one blind spot, and it is instructive. Luke 10:27 went missing
for a while without this script noticing, because the words of the Great
Commandment also stand in Mattithyahu and Mark — the five-gram matched
there. What caught it was the second check, on structure rather than
wording: a chapter whose verse numbers skip, or a verse that ends on a
dangling "and", is a verse that has been swallowed. `sweep_text.py` reports
inline markers; the numbering itself is worth reading whenever a book is
re-extracted.

Between them the two found, and the extractors now recover:

| Where | What had gone |
|---|---|
| Prayer of Azariah 29-68 | the whole Song of the Three Young Men — the book stopped at "praised and esteemed and baruk Aluahim in the furnace, saying:" and said no more |
| The Testaments of the Twelve Patriarchs | every testament's opening sentences, and a versification that cut verses off mid-sentence |
| Luke 10:26-27 | the Great Commandment, lost to a verse number the volume itself misprints |
| Ḥanoḵ (Ethiopic) 49:1, 52:1, 102:1 | chapter openings whose marker the scanner read as a letter |
| Yoḇelim 10:21, 18:13, 25:13, 35:20, 46:1 | lines dropped at a number the sequence could not take |
| Adam & Ḥawwah 1 3:6 | "…these were 5,000 and 500 years; and how One would then come and save him and his descendants" |
| Adam & Ḥawwah 2 13:13 | Lemeḵ and the young shepherd, dropped over a misprinted verse number |

A second, stricter pass — `scripts/audit_structure.py`, which demands every
chapter run 1..N and every verse number follow its neighbour — then found
what the word-level scan could not, because the missing words also stand
elsewhere in the canon or were never printed at all:

| Where | What had gone |
|---|---|
| 1 Esdras 4:52-57, 2 Esdras 4:52, 15:52, 1 Maccabees 6:55, 9:8, 9:18, 10:88, 11:1, 11:36, 2 Maccabees 8:1, 13:8, 13:16, 13:18, 14:1 | verses whose bracketed numbers the scan set as letters or ate a bracket — `[S2]`, `[lS]`, `[551`, `136]`, `[lJ` — recovered by trusting a repaired reading only when it lands on exactly the next verse |
| Sirach 12:8, 16:1-6, 11:28 and more | the same fault across the Wisdom of Sirach |
| Shepherd of Hermas 16:9, 76:2, 105:6-8, 106:1, 107:1 | markers garbled to "8116:9", "27[1 04]:1" |
| Yoḇelim 2:5-8, 13:11, 14:21, 14:23, 16:31, 19:15, 46:1 | verse numbers welded to their first word ("21Abram rejoiced") or set as letters ("S On the third day") |
| Ḥanoḵ (Ethiopic) 12:5-8, 16:3, 20:4-8, 69:22 | page numbers landing mid-verse and bracketed restorations the marker rules refused |
| Luke 21:2, Yirmeyahu 51:2 | the volume never printed the "2"; the words sat inside verse 1 |
| Yaḥezqĕl 37:18 | printed pages out of order — its words sit between 37:6 and 37:7 in the page flow |
| Mishlĕ 12:13 | its marker clipped to "3" at the column edge |
| Ḥanoḵ (Jay Winter) 9:31 | marker set as "3l" |
| Miḵah 7:17, Iyoḇ 24:21, and verse 1 of the Prayer of Azariah, Prayer of Menashsheh, Tehillah 151 and Shoshannah | the printings omit these verses outright; they are supplied in the edition's own voice and carry a footnote saying so |

The page-number scars are gone at the root: every extractor that reads the
Lumpkin volume now removes the printed folio beside the running banner — and
only that page's own number, because a verse marker often opens the line
right after the banner. Lumpkin's own commentary ("[Author's note: …]") is
likewise removed from the reading: it is apparatus, and its inner numbers
were spawning phantom verses (Ḥanoḵ 84 grew a "verse 10" out of "See Daniyal
Chapter 10").

A production audit (November 2026) then went after what both checks let
through. The word-level scan only reports runs of ten words or more, and the
structural audit only sees numbering — so a single line lost where a verse
crosses a page passed both: the verse number is present, the sentence just
jumps ("pronounce him clean. garments and be clean."). Testing the first
line under every running header of the two Besorah volumes, and re-running
the word scan at two words with the edition's later vocabulary folded in,
found them. Each is restored verbatim from the page by the `COMPLETES` table
in `scripts/restore_source_defects.py`:

| Where | What had gone |
|---|---|
| Bereshith 22:9, 37:2 · Wayyiqra 13:6 · Bamidbar 16:5 · Dabarim 12:18 | the first line of the next page |
| Yahusha 2:1, 10:34, 21:32 · Shophetim 18:23 · 1 Shamu'Al 15:1 | the same, including "HWHY sent me to anoint you" |
| 1 Malakim 4:33, 7:40, 10:22 · 2 Malakim 15:25 · 2 Dibre haYamim 21:2 | the same; 21:2 had lost six of the seven brothers' names |
| Yashayahu 33:6, 40:4 · Yirmayahu 7:10, 15:15 · Ḥabaqquq 2:6 · Ekah 2:2 | the same |
| Tehillim 3:7, 8:1, 31:11, 37:35, 55:4, 69:5, 81:14, 86:4, 99:6, 107:42, 109:15, 146:9 · Mishle 25:1, 25:28, 31:3 · Neḥemyah 3:30 | a line at the page top, or a line of a two-column page shuffled into the other column |
| Ḥazon 22:21, 2 Dibre haYamim 36:23 | the opposite fault — the back pages ("Ten Words", a study essay) ran on as part of the book's last verse; `TRUNCATES` cuts them off |
| 2 Esdras 7:106-140 | thirty-five verses printed "36(106)" sat inside 7:105; `UNMERGES` splits them |
| Ḥanoḵ (Ethiopic) 89:1-9 | came out as a second copy of 85:1-8, with the true 89:1-9 buried in a 4,800-character 89:9; `REBUILDS` restores them |

The same audit found the transliterator styling **heathen gods and human
lords as the Name**: its divine rules matched without regard to case and took
a plural "s", so "my lord the king" became "my Yahuah", "their gods" became
"their Aluahims", and Ba'als/Lords became "Ba'als/Yahuahs" — 285 places,
almost all in Yashar, Judith, 1 Esdras, the Letter of Jeremiah and Jubilees.
The sources mark the difference by case, so each lowercase "lord", "lords",
"god" and "gods" in the PDFs was aligned to its place in the text and
rendered as the Besorah itself renders them — master, masters, aluah, mighty
ones ("Elohim of mighty ones and Master of masters", Dabarim 10:17).
`transliterate.py` now matches a divine name only with its capital and never
pluralises it, and `verify_transliteration.py` fails on any "Aluahims" or
"Yahuahs". The ayin mark ‛ is now guarded the way ' and ’ already were, so
Yishma‛ĕl, Yizre‛ĕl, Ya‛ĕl and El‛azar are names (Yahshma‛al, Al‛azar), not
the Name inside a name.

A second round then brought the text into line with CLAUDE.md where it
had drifted, through the `NAMES` and `HOUSE` tables in `assets/words.js`
(so the sweeper and the page agree): atonement → kippur (Day of Atonement →
Yom Kippur), mercy → chesed, prophesy → naḇa, hypocrite(s) →
chaneph/chanephim, Hebrews → Iḇrim, kohen gadols → kohanim gedolim,
Dani’al → Dani'Al, and Yahsra'Alite(s) → Yasharalite(s) — 585 places. The
Yi/Ye → Yah spellings (Yahtsḥaq, Yahrushalayim …) are kept: they were a
standing instruction for this project, applied in commit 8bde543.

It also mended what the print itself got wrong, from the parallel the
Besorah prints elsewhere — 2 Dibre haYamim 18:22 carried the end of 18:33
(restored from 1 Malakim 22:34), 36:23 read "Yahuḏah. whoever", Ya'aqoḇ 4:8
"cleanse hands, sinners" — and split eight Testaments verses whose margin
numbers the scan left inline (`MARGIN_SPLITS`; where a number itself was
lost, the gap is listed in `audit_structure.py`). An agent pass over the
apocrypha against their PDFs then fixed 72 scan misreads ("5ennacherib",
"oid age", "1 have"), running heads and title pages run into verses, and
seven more places where a man's "lord" had become the Name.

### The Book of Giants (Gibborim)

`scripts/add_book_of_giants.py` builds `apoc-giants` from
`SCRIPTURE/The-Book-of-Giants-Lumpkin.pdf` (Joseph B. Lumpkin), taking the
Book of Giants alone: the volume's copy of 1 Enoch, which the canon already
has, and Lumpkin's commentary are left out. It sits in the Ethiopic &
Eastern Apocrypha straight after Ḥanoḵ (Ethiopic), and reads like the books
around it — six chapters of numbered verses, transliterated by the canon's
rules, with the names in the forms Ḥanoḵ already prints (Semjaza, Azazal,
Baraqal, Raphaal). Chapters 1–4 are the Aramaic version, the Qumran
fragments (1Q23, 2Q26, 4Q530–532, 6Q8) in Lumpkin's order with the one
passage he adds from the Manichean version (3:13–18): the Watchers' sin and
the giants' violence; the giants' fear and dreams; Mahway's flight to Ḥanoḵ;
Ḥanoḵ's tablet to Semjaza. Chapters 5–6 are the Manichean (Middle Persian)
fragments of the giants' story; the "Five Elements" and "Hearers" pages that
follow them are Manichaean teaching, not the story, and are not included.
Each fragment is split at its sentences (and, where long, at its gaps) into
verses of the canon's length. The brackets become "…" and
`<span class="rs">` restorations as for the Dead Sea Scrolls psalms below.
The gaps are then filled with conjectured words from
`scripts/giants_conjectures.py` — drawn from 1 Enoch 6–16, Bereshith 6, the
fuller translations of the same scrolls, Henning's Middle Persian edition, and
a paraphrase reconstruction ("The Book of Giants — the reconstruction, based
on biblical texts") followed in chapters 1–4 wherever it offers a reading.
They are set as `<span class="cj">`, lighter and in italic like the editors'
restorations, so the scroll's own words always stand apart from what is
supplied; two gaps where nothing sensible can be offered stay "…".
`sweep_text.py --fix` then applies the house words.

### Tehillim 151–174 (Dead Sea Scrolls)

`scripts/add_psalms_dss.py` builds the book from
`SCRIPTURE/Psalms-151-174-Dead-Sea-Scrolls.pdf` (Bethabara Scriptures,
public domain), then `sweep_text.py --fix` gives it the house words like
every other book. Its chapters are numbered 151–174 (`"first_chapter":
151` in the index), so it reads and is cited as Tehillim 155:3; the
Tehillim card on the home page carries on past 150 into it, and a search for
"Tehillim 155" goes there. Each psalm's heading ("A HalleluYah of Dawiḏ son
of Yahshai") is its unnumbered opening. The scrolls' square brackets become
the reader's own marks: words lost and not restored read "…", and words the
editors restored where a scroll is damaged are set lighter and in italic
(`<span class="rs">`), so the scroll's own words can always be told from the
restoration. The Hebrew acrostic letters beside Psalms 157 and 161 are not
printed, as they are not for Tehillim 119.

Two openings the source prints before verse 1, with no number of their own
— the superscription of Jubilees and the salutation of 1 Clement — are kept
as the chapter's `intro` (the `INTROS` table) and shown unnumbered, in
italic, above verse 1; `check_render.js` checks them like verses. And
Lumpkin's inline New Testament cross-references in Ḥanoḵ (Ethiopic) 71:15,
71:17, 100:3 and 108:12 ("JOH 17:24 …", "HEB 4:3 …") are cut: they are his
apparatus, not Enoch's words.

A third pass then went after the vouched list itself, and closed every gap
whose words could honestly be recovered. Seven turned out to be merges the
scan had hidden — the "missing" verse's words were sitting inside the verse
before it, behind a marker the scan had garbled ("67" left inline in Yashar
23, "n" standing for 11 in Yoḇelim 32 and 41, "S" for 8 in Yoḇelim 48) —
and were split back out at the print's own marker: Yashar 23:67 and 63:24,
Yoḇelim 19:25, 19:26, 32:11, 41:11 and 48:8. One more, Sirach 7:3, survived
in the scan only as garbage bytes ending "…a sevenfold crop" and was
restored with the RSV wording the volume is set from, marked with a
footnote. The 66 canonical books were then compared, chapter for chapter
and verse for verse, against the standard versification
(`scripts/verify_versification.py`): **all 66 match exactly** — the one
difference it found was Miḵah 7:20 duplicated into the end of Naḥum 3,
which is now removed.

What remains is `scripts/audit_structure.py`'s vouched list: 26 numbering
gaps that mirror the printed pages themselves — and behind the pages, the
RSV translation those books are set from. The RSV-lineage apocrypha omit
those verses as unattested (most of Sirach's, 4 Maccabees 10:4 and 11:7-8 —
the RSV itself runs 11:6 straight to 11:9), or group them into ranges
("[15-26]"), and Additions to Esther opens at verse 2 because the print
sets the Greek colophon at the book's end (7:11). Each was checked against
its page before being listed, and the audit fails on any gap that is not on
that list. Filling them would mean splicing a different translation into
the reading, so they stand as the edition prints them.

The apocryphal books add a fourth kind of scar, because they were set from
scholarly editions rather than from the Besorah plates. The Torah, the
Prophets, the Writings and the Messianic books contain **no** brackets, no
asterisks and no minus signs at all; those books arrived with 417 brackets,
131 minus signs and 48 asterisks between them. `words.js` names each one:

| Glyph | What it was | What is done |
|---|---|---|
| `[ ]` `{ }` | a translator's insertion, often left unbalanced because the pair straddles a verse | the words stay, the brackets go |
| `−` | a minus sign standing in for a hyphen (`hard−hearted`) or a dash (`Ḥanoḵ−for he had shown`) | hyphen inside a compound, em dash before a function word |
| `*` `**` | a footnote mark | the mark goes; a note behind it is kept and shown as a footnote |
| `/'` `/,` `./I` | a closing quote the scanner broke apart (`"Yea, lady/' I said"`) | the quote is restored — a slash between two words, `language/lip`, is a real alternative and is left alone |
| `[4S]` `[SO]` | a verse number whose digits were read as letters | un-mangled, then promoted into a real verse |
| `6` | a verse number with no brackets at all, left mid-sentence where the PDF wrapped it into the middle of a line | promoted into a real verse when it continues the chapter's numbering — never stripped, because a bare number is more often part of the reading (`5,000 and 500 years`) |
| `--` `—` | a dash typed as two hyphens, 135 times | the en dash the rest of the canon uses (1,358 times against a single em dash) |

### Names

The books were extracted from editions that did not agree with each
other, so the same name arrived spelled more than one way — Zeḵaryah
beside Zeḵaryahu, Shemu'al beside Shemu’al with a different apostrophe.
The `NAMES` table in `words.js` settles each one, and it is applied to
the book names in `assets/index.json` at the same time.

Two patterns run through it. **The first vowel is an a, not an e:**

| Was | Now |
|---|---|
| Yeshayahu | Yashayahu |
| Yirmeyahu | Yirmayahu |
| Melaḵim | Malaḵim |
| Shemoth | Shamoth |
| Bemiḏbar | Bamiḏbar |
| Deḇarim | Daḇarim |
| neḇi'im, Nebi'im | naḇi'im, Nabi'im |
| Ruach haQodesh | Ruach HaQadash |

**Qodash for the place, Qadash for the verb.** The two senses of the one
root are kept apart, so a reader can tell at a glance whether a verse is
naming a place or doing something:

| Sense | Reads | Count |
|---|---|---:|
| the place | **Qodash (Set Apart Place)** | 271 |
| the place, innermost | **Qodash haQodashim (Most Set Apart Place)** | 21 |
| the verb, and the adjective from it | **qadash (Set Apart)** | 965 |
| the ones set apart | **qadashiyms (Set Apart Ones)** | 145 |
| the One | **qadash (Set Apart One)** | 79 |
| the Ruach | **Ruach HaQadash** | 134 |

**And the theophoric ending is Al** (אֵל), the singular root behind
Aluahim, capitalised because it is the Name inside the name:

| Was | Now |
|---|---|
| Shemu'ĕl | Shamu'Al |
| Yeḥezq'ĕl | Yahazq'Al |
| Dani'ĕl | Dani'Al |
| Yo'ĕl | Yo'Al |

Three more take the long form of the theophoric *-yahu*: **Oḇadyahu**,
**Tsephanyahu**, **Zaḵaryahu**.

A book's id is its file name and its place in every link, so the ids
followed the names — `yeshayahu` became `yashayahu`. Anything a reader
had already saved (a bookmark, a marked passage, "continue reading")
still holds the old id, and so does any link they shared. **`assets/besorah-ids.js`**
keeps every old id for good: the three pages resolve through it before
they look a book up, and `besorah-marks.js` runs the saved state through
it once on load. A link to `?id=zekaryah` still opens ZAḴARYAHU.

### House style

The Torah, the Prophets, the Writings and the Messianic writings contain no
"holy", no "glory", no "sacred", no "saints", no "sanctify", no "ungodly",
no "cross", no "hell" — not one occurrence between them. The apocryphal
books were set from other editions and arrived carrying the church words,
so the `HOUSE` table in `words.js` brings all 106 books into one style.

The canon's own word for what is set apart is **qadash**, its plural
**qadashiyms**, and both now stand everywhere with the English alongside in
brackets so no reading is lost:

| Was | Now | Count |
|---|---|---:|
| holy, sacred, hallowed, sanctified, consecrated, set-apart | qadash (Set Apart) | 965 |
| holy place | Qodash (Set Apart Place) | 271 |
| holy ones, saints | qadashiyms (Set Apart Ones) | 145 |
| Holy One, saint | qadash (Set Apart One) | 79 |
| holy of holies | Qodash haQodashim (Most Set Apart Place) | 21 |
| Holy Spirit, Set-apart Ruach | Ruach HaQadash | 134 |

Yashayahu 6:3 reads *"Qadash (Set Apart), qadash (Set Apart), qadash (Set
Apart) is (YAHUAH) HWHY of hosts"*. The bracket is for the eye: the reader
strips exactly these glosses before speaking, so it says **kah-dahsh**, not
"qadash Set Apart", while every other parenthesis in the canon still speaks.

The rest, each one what the main books already say in the parallel place:

| Was | Now | Where the main books say it |
|---|---|---|
| glory, glorify, glorious | esteem, esteemed | Romans 3:23, Yahuchanon 17:1 |
| glory in, glorying | boast in, boasting | 1 Corinthians 1:31 |
| ungodly, godless, impious | wicked | Romans 5:6, Yahudah 1:15 |
| unholy | profane | the canon's own opposite of qadash |
| godly | chasid (Faithful) | chasid (חָסִיד), faithful, devoted |
| godliness, piety, devout | reverence, reverent | 1 Timothy 2:2, Titus 2:12 |
| majesty | Greatness | Ibrim 8:1, "the throne of the Greatness" |
| majestic | splendid | Yashayahu 4:2, "splendid and esteemed" |
| honour (verb) | respect | Shamoth 20:12, 1 Kepha 2:17 |
| honour (noun), honourable | esteem, esteemed | Ibrim 5:4, Mishle 3:9 |
| dishonour | disrespect | Romans 1:24, 2:23 |
| divinity, deity, godhead | Aluahim | אֱלֹהִים, with Al and Aluah its roots |
| divine (adjective), Godlike | Mighty-like | 2 Kepha 1:3 |
| cross | stake | Mattithyahu 16:24, Philippians 2:8 |
| crucified, crucify | impaled, impale | "impaled" 48 times, "crucified" never |
| hell | Sheol | the verses gloss it themselves — "hell (Sheol)" |

Capitalisation is inherited word by word, so "Holy One" becomes "Qadash
(Set Apart One)" rather than losing its capital; names that carry their own
capitalisation are listed in `LOCKED_CASE` so "Set-apart Ruach" resolves to
"Ruach HaQadash" and not "Ruach HAQADASH".

Four things are deliberately left alone: the **Church of the Holy
Sepulcher**, a building with a name; the **verb** "divine" (Mikah 3:11,
"her naḇi'im divine for a price"), which is why the adjective is listed by
its collocations; **"set-apartness"**, which has no single Hebrew noun in
this canon; and the **verb** "set … apart" (Shamoth 19:10), which stays
English because only the adjective and noun take the Hebrew.

**[docs/house-style-report.md](docs/house-style-report.md)** has the full
account: every rendering with its verse evidence, the counts, what survives
a search of all 48,487 verses and why each survivor is correct.

The sweep checks every verse of every book for inline verse markers, word
forms, stray glyphs, markup that isn't the whitelisted `<span class="dn">` /
`<span class="hwhy">` / `<span class="fn">`, chapter counts against
`index.json`, verse numbering, empty text and stray whitespace. Inline markers are promoted into **real verses**
when the numbering allows it (this is how Azaryah 1:18–28 and Sirach 15:13–26
were recovered), and `words.js` runs again at render time, so a book
re-extracted from its PDF is still shown correctly.

Entries are added by hand on purpose: no dictionary pass can tell "showbread"
(one word, correct) from "goodlooking" (two words, welded), and joining a pair
whose halves are both ordinary English would wreck a sentence like "dealt with
in precisely the same fashion".

## Running locally

You have three ways to read the canon offline. Pick whichever is easiest.

### Option 1 — Just double-click `besorah-offline.html` (zero setup)

A single self-contained HTML file at the repo root bundles every book
and every chapter inline — including the home page, the Daily Bread pool
and marked text. No web server, no Python, no internet required.
Download the repo, open `besorah-offline.html` in any modern browser,
and read.

The only feature that needs the full repo (rather than just the one
file) is the **PDF** cross-reference link on each chapter — that opens
the matching page from `SCRIPTURE/`, so keep the file alongside the
`SCRIPTURE/` folder if you want PDF lookups.

### Option 2 — One-click launcher (full site, with sticky URLs)

Double-click the launcher matching your OS:

| OS      | File             | Notes                                                |
|---------|------------------|------------------------------------------------------|
| Windows | `start.bat`      | Just double-click.                                   |
| macOS   | `start.command`  | First time: run `chmod +x start.command` once.       |
| Linux   | `start.sh`       | First time: run `chmod +x start.sh` once.            |

Each script starts a local Python HTTP server on port 8000 and opens
the reader in your default browser. Close the terminal window (or
press Ctrl+C) to stop the server. Requires Python 3 to be installed —
the script will tell you where to download it if it's missing.

### Option 3 — Manual server

```bash
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Re-generating from the PDFs

If a source PDF is replaced or updated:

```bash
pip install pypdf pdfplumber english-words pythonbible
python3 scripts/extract_index.py       # writes scripts/index.json
cp scripts/index.json assets/index.json
python3 scripts/extract_text.py        # writes assets/text/*.json (one file per book)
python3 scripts/reextract_apoc_books.py    # 1/2 Esdras, Maccabees, Baruch, Sirach,
                                       #   Wisdom, Tobit, Judith, Prayer of Azariah
python3 scripts/reextract_apoc3.py     # re-extracts 1 Clements, Shepherd of Hermas
                                       #   and Additions to Esther (marker-based;
                                       #   also syncs their index.json chapter maps)
python3 scripts/reextract_adam_eve.py  # both books of Adam and Ḥawwah
python3 scripts/reextract_testaments.py    # the Twelve Patriarchs
python3 scripts/transliterate.py       # applies CLAUDE.md Hebrew-roots transliterations
python3 scripts/fix_broken_words.py    # repairs words split across PDF line breaks
python3 scripts/verify_transliteration.py  # checks divine names are wrapped & no Hebrew "disappeared"
python3 scripts/sweep_text.py --fix    # verse markers, word forms, markup, whitespace
python3 scripts/restore_source_defects.py  # re-applies the repairs the PRINTS need
                                       #   (verses their plates merged, misplaced
                                       #   or omitted; see below)
python3 scripts/find_missing_text.py   # nothing printed in the PDFs was left behind
python3 scripts/audit_structure.py     # every chapter 1..N, every verse contiguous
python3 scripts/verify_versification.py    # all 66 canonical books match the
                                       #   standard versification exactly
                                       #   (pip install pythonbible)
python3 scripts/build_offline.py       # rebuilds besorah-offline.html
```

### Re-extracting one book

`extract_text.py`, `transliterate.py` and `reextract_apoc_books.py` each take
book ids, so a single book can go round the loop without disturbing the other
103:

```bash
python3 scripts/extract_text.py luke        # ENGLISH text for one book
python3 scripts/transliterate.py luke       # then the Hebrew-roots pass
python3 scripts/fix_broken_words.py         # (reads the whole corpus, writes what changed)
python3 scripts/sweep_text.py --fix
```

Name the ids rather than rebuilding everything. The transliteration passes are
**not** idempotent — run over a book that has already been through them, the
`Ĕl → Al` prefix rule takes a second bite — so a finished book must only be
transliterated again if it has just been re-extracted in English.

To change what the Daily Bread serves, edit `assets/daily-bread.json` — each
entry is a book id, chapter, verse range, theme and reflection; the verse text
itself is always read from `assets/text/`, so a portion can never drift from
the canon. Run `build_daily_bread.py` to check it and rebuild `DailyBread.js`,
then `build_offline.py` to refresh the offline edition.

`verify_transliteration.py` cross-checks the rendered text against the
CLAUDE.md mapping tables (imported from `transliterate.py`): it fails if a
divine name is left unwrapped, an anglicised source name survives, or markup
is corrupted. Run it after any text change; `--fix` wraps the safe misses.

```bash
python3 scripts/verify_transliteration.py        # report (exit 1 on any issue)
python3 scripts/verify_transliteration.py --fix  # wrap unambiguous divine names
```
