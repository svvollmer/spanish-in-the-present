# Spanish in the Present — project notes for Claude Code

## What this is
A lightweight Spanish study system for adult learners who already understand a fair amount of
spoken Spanish and want to close the gap fast: old-school textbook chapters paired with fast
drills, for people who have never studied from a textbook and find other apps too slow.
Latin American Spanish throughout.

> Private working notes — the roadmap, who is testing, and anything commercial — live in
> `NOTES.private.md`, which is deliberately **not** in version control. This file is public:
> keep it to how the code works.

## Status
- First version built in claude.ai, moved here as a git repo.
- **Live.** Public repo `svvollmer/spanish-in-the-present`; GitHub Pages serves `main` / root at
  <https://svvollmer.github.io/spanish-in-the-present/>
- Commits use the GitHub noreply address, so the public repo carries no personal email.
- The same page is also published as a private claude.ai artifact, which is where the **Mac
  app** comes from (see below). This repo is the source of truth; the artifact is republished
  from these files.

## Architecture
Static site, no build step, no framework.
- `index.html` — everything: CSS, chapter HTML, and all JS (routing, verb sheet, drills, phrases). Hash routes: `#book`, `#verbs`, `#drill`, `#phrases`, and `#ch0`…`#ch12` for chapters.
- `verbs.json` — 128 verbs × 11 tenses. Loaded with `fetch`, so the site must be served over HTTP (`python3 -m http.server`), not opened as a file. Written one tense per line so a regeneration has a reviewable diff.
- `tools/verbs_list.py` — verb list + English glosses in rough frequency order.
- `tools/build_verbs.py` — regenerates `verbs.json` using the `verbecc` library (`pip install -r requirements.txt`; first run trains a small model, ~20 s).
- `words.json` — 54 common words x 90 uses. Hand-authored, not generated from a corpus; see
  `tools/words_list.py` for why. Loaded separately from `verbs.json` so a failure in one cannot
  take out the other.
- `tools/words_list.py` — the word data, as Python literals. The source of truth.
- `tools/build_words.py` — validates and emits `words.json` (`python3 tools/build_words.py`).
  The validation is the point: the gap-fill drill is generated at runtime by blanking a word out
  of its own example, so the builder refuses an example that does not contain its headword.
- `requirements.txt` — pins **verbecc 2.1.0**. Verified 2026-11-20: on 2.1.0 the script reproduces the committed `verbs.json` byte for byte. Do not float this version; a different one can silently rewrite all 6,784 forms.

### Data shape (`verbs.json`)
`{inf, en, type: "regular"|"spelling"|"irregular", ger, part, t: {pres, pret, imp, fut, cond, perf, plus, subj, subjimp, cmd, neg}}`
Optional fields, set from `SKIP` / `DATIVE` / `NOTES` in `build_verbs.py`:
- `skip: ["cmd","neg"]` — tenses that exist on paper but nobody says. Hidden from the sheet and the cards, excluded from drills, the reverse index and distractors.
- `dative: true` — a backwards verb (`gustar`): only person indices 2 and 4 are shown or drilled, the rest render as "—".
- `note: "…"` — shown at the top of the verb's card.
- 5-person tenses are ordered `[yo, tú, él/ella/Ud., nosotros, ellos/Uds.]`. No vosotros (Latin American Spanish by design).
- `cmd` / `neg` are `[tú, usted, nosotros, ustedes]`.
- Stem-changing verbs are classed as `irregular`.

### Known data issues
verbecc has bugs, corrected in `build_verbs.py`:
- crashes on `pasar`, `resultar`, `suceder` → built from a model verb;
- wrong participles for `comprender`, `nacer`, `elegir`;
- `valer` tú command (`val` → `vale`); `ir` nosotros command (`vayamos` → `vamos`).
- `haber` present *él* came back as the impersonal `hay`; corrected to `ha` via `FORM_FIXES`, since the paradigm on the card is the auxiliary (`ha hablado`). `hay` is called out in haber's note.
- `haber` tú imperative came back as the archaic `hé`; haber and gustar both carry `skip: ["cmd","neg"]` instead.
Irregular verbs were hand-checked; not every one of the 128 verbs has been checked line by line. A 2026-11-20 audit confirmed 6,784 forms with no empty, missing or duplicate entries, hand-checked ~25 of the worst irregulars, and found `regularForms()` agreeing with the stored `type` on every verb. New corrections go in the FIXES dicts in `build_verbs.py`.

### Data shape (`words.json`)
`{w, pos, grp, tier: 1|2, senses: [{g, ex, en, blank?, plain?}], note?}`
- `w` is the headword, or a multi-word expression (`o sea`, `de todas formas`).
- `tier` 1 = constant in speech and must be automatic; 2 = common, worth owning next.
- `senses` are ordered, most frequent use first. `g` is the gloss for that use, `ex` a Spanish
  example, `en` its translation.
- **`ex` must contain the headword** — the gap-fill drill blanks it out at runtime. Where the
  example inflects it (`medio` -> *Media hectárea*), `blank` names the surface form to remove.
  `build_words.py` fails the build otherwise, so a question with nothing missing cannot ship.
- `blankOut()` removes **every** occurrence, not just the first: `ni ... ni` is correlative, and
  blanking one copy would leave the answer in the sentence.
- `plain: {ex, en, blank?}` — an everyday-vocabulary twin of the example, on the 41 senses whose
  main example is about land, prices and paperwork. Authored in the `PLAIN` dict in
  `words_list.py`, keyed by `(headword, sense index)`; `build_words.py` merges it in, validates it
  by the same blanking rule, and **fails if a PLAIN key matches no sense**, so renaming a word or
  reordering its senses cannot silently orphan one.

### Two example sets, one progress record
`Examples` on the Words page and in the drill panel switches between **Everyday** (the default)
and **Land & paperwork**. The property examples are right for a learner whose Spanish happens in
those conversations and wrong for anyone else — an example exists to isolate the word being
drilled, and one carrying `lindero` and `escritura` puts three unknowns in front of someone who
needed one. Measured: 41 of 90 examples had that problem; the everyday set has none.

The SRS item is the **sense**, not the sentence (`w:<word>|<sense>|<mode>`), so switching sets
shows a different sentence for the same item and never forks anyone's progress. Verified: the
pool's ids are identical under both settings. Stored in `localStorage` as `esp.exset`.
Both sets are searched on the Words page, so a word is findable whichever is on screen.

### Why the list is what it is
Not a frequency list. At 30-50% listening comprehension the blockers are not content nouns —
those are often cognates or inferable. They are the glue: one-syllable connectors, discourse
markers, and the handful of words (`ya`, `lo`, `se`, `que`, `como`) that do four unrelated jobs.
Frequency rank puts `casa` and `ya` close together; only one of them is hard. The list is also
hand-authored for provenance: published frequency lists and dictionary glosses carry licences
that do not suit a product, which is the same problem `verbs.json` already has.

### Page features
- **Book:** 13 chapters (0 intro … 11 hearing real Spanish, 12 Latin America vs. Spain). Each `<article class="chapter" id="chN" data-title="…">`; the TOC is built from these. Each ends with a `<details>` check-yourself section and links that preselect a tense on the sheet/drill (`data-sheet`, `data-drill`, `data-mode`).
- **Verb card uses:** 48 of the 128 verbs carry a `uses` array — `{u, ex, en}`, authored in
  `tools/verb_uses.py` and attached by `build_verbs.py` before the `t` paradigm. They render
  **above every tense** on the card (`usesBlock()`), because the forms are only worth learning
  once you know what the verb does, and for `ser`/`estar`/`haber` the use *is* the lesson. The
  80 verbs without uses are the ones with nothing to explain (`hablar`, `vivir`, `trabajar`).
  `build_verbs.py` checks each example actually contains a form of its verb, by two rules:
  a **bare** form must match exactly, accents included (the accent *is* the distinction in
  `se`/`sé` and `de`/`dé`, and folding it away let any sentence with an impersonal `se` validate
  under `ser`); an **enclitic** form matches accent-folded, because attaching the pronoun adds
  one (`deja` + `me` → `déjame`), and only the infinitive, gerund and imperative take enclitics.
  The compound tenses are split, not taken whole — a naive split put `no` into all 128 form sets
  and `ha`/`he`/`han`/`has` into all 128, so any sentence with an ordinary negation passed for
  any verb. `EXTRA_FORMS` is the escape hatch for `hay`. One ambiguity is left deliberately:
  `vela` is genuinely how Spanish spells `ve` + `la`, so it cannot be told from the noun.
- **Verb sheet:** filter/search; forms that differ from the regular -ar/-er/-ir pattern are shown in red. This is computed in JS by `regularForms()`, not stored. Click a verb for a full card (`<dialog>`).
- **Drills:** *Produce* (type the form; accent buttons; lenient-accent option) and *Recognize* (see a form, pick verb · tense · person; keys 1–4). Recognition uses a reverse index `FORMIDX` so ambiguous forms (e.g. *hablamos* present/preterite) accept any valid answer, and no wrong option shows the same form. Commands are excluded from Recognize. Leitner spaced repetition (`INTERVALS`: 0, 2 min, 10 min, 1 d, 3 d, 7 d, 21 d), weighted toward misses. 60-second sprint mode with best score.
- **Words:** `#words`. The common-word reference, grouped, with every use shown as gloss +
  Spanish example + translation. Search covers headwords, glosses, examples and notes; filters by
  tier and group. Tap any example to hear it.
- **Gap-fill** (drill mode `cloze`): a real sentence with the word blanked out and the English
  underneath — the drill for *use* rather than meaning. Typed answer, same lenient-accent option
  and accent buttons as Produce. The prompt says how many gaps there are when a word appears more
  than once.
- **Which use** (drill mode `sense`): a sentence, and the word's rival senses as the options. Only
  words with more than one sense enter this pool, since with one sense there is nothing to tell
  apart. The distractors are that word's *other* jobs, which is the actual confusion being
  resolved. Keys 1-4 work, as in Recognize.
- Word SRS ids are namespaced `w:<word>|<sense>|<mode>` so they can never collide with a verb id
  (`<inf>|<tense>|<person>|<mode>`), and so the "my weak spots" verb filter ignores them.
- **Progress:** `#progress`. The diagnosis, not the score. Everything on it is aggregation over
  records the SRS already kept, because tense, person and mode are all *in the item key* — so they
  can be aggregated out. Reports: weakest tense, weakest person (commands excluded, they use a
  different person set), accuracy and median time per drill, the hardest items, and two paired
  comparisons computed **on the same items only** — Recognise vs Produce for verbs, Which-use vs
  Gap-fill for words. Comparing all attempts in one mode against all in another would confound the
  gap with whichever mode happened to be drilled on easier material. A bucket under `MIN_N` (8)
  attempts is shown as `—` rather than as a number, and `diagnose()` says nothing about it.
  **Accuracy covers the four drills only.** The phrase deck shares the SRS but is *self-graded*,
  so folding it into a score measures generosity as much as recall — one real item at 50% plus
  ten phrase cards self-graded "knew it" read as 95% before this was scoped. The practised /
  solid / due counts still cover everything, because the drill page's own stats line does and
  the two must not disagree. `renderProgress()` is also re-run from the `words.json` handler:
  `route()` fires before that fetch resolves, so a page loaded straight at `#progress` would
  otherwise label every word item "sense 0".
  "Copy as text" puts a plain-text digest on the clipboard, for pasting into a conversation.
- **Phrases:** `PHRASES` array in the script (~65 phrases in 6 groups, including property/negotiation vocabulary) plus flashcards on the same SRS.
- **Audio:** browser `speechSynthesis`, no hosted files. `pickVoice()` prefers a Latin American voice (es-MX, es-US, es-419, …) and falls back to anything that isn't es-ES. If no Spanish voice exists the two audio options hide themselves. Recognize can play the form and, with "Listen only", hide the text until you answer — `R` replays, "Slower" plays at rate 0.6. Produce speaks the correct answer after you check. Verb-card forms and phrases are tap-to-hear.
- **SRS record:** `{b, d, s, w}` — Leitner box, due time, times seen, times wrong — plus two
  fields added 2026-12-05 for the Mac study phase:
  - `t` — the last 5 response times, ms rounded to 100. The box says whether you get it right;
    this says whether you get it right *yet*. Only ever compared **within** a drill, because the
    audio modes include playback time. One clock, set in `next()`, so all four modes measure the
    same interval.
  - `c` — a tally of **what was chosen when wrong**, for the two choice modes. `grade(id, ok)` took
    a boolean, so the confusion pair — the actual finding — was being thrown away.
  Both ride through Export/Import untouched, because the merge replaces whole records. Recorded
  from the first session deliberately: data not captured cannot be recovered later.
- **Storage:** `localStorage` keys `esp.srs`, `esp.best`, `esp.days`, `esp.audio`, `esp.listen`, all in try/catch. Progress is per browser and does not sync. **Export / Import** on the drill page writes and reads `{app, version, exported, data:{srs,best,days}}`; import *merges* (per item, the copy with the higher `s` wins) and never replaces, so it is safe to import a file from another device. `esp.days` is capped at 400 entries.

### Running it on a Mac, with nothing hosted
`Study on this Mac.command` is double-clickable: it serves the folder on `127.0.0.1` at the first
free port from 8777, waits for the port to actually answer rather than guessing with `sleep`, and
opens the browser. Close the window to stop it.

It is a local **server** rather than just opening `index.html` for two reasons, and the second is
the one that matters:
1. The page loads `verbs.json` and `words.json` with `fetch`, which a `file://` page may not do.
2. `localStorage` on `file://` is treated inconsistently across Safari and Chrome, and all
   `file://` pages may share one bucket. The entire practice record lives in `localStorage`;
   `http://localhost` is an ordinary origin, where it persists per-browser and reliably.

Nothing is uploaded, there is no account, and binding to `127.0.0.1` keeps it off the network.

### The Mac app, with no Xcode and no second codebase
`index.html` doubles as a Mac app. The Claude desktop app can install any artifact as a real
app — its own window, Dock icon and menu bar — and inside that window
`await claude.use("desktop")` resolves a filesystem, a print call and menus. So the Mac app is
this same page, published as a private artifact (slug `a23ec97f-a576-4019-acb1-c64cb7f6f96d`,
<https://claude.ai/artifact/M31rYEBASQvCFdmtS3DwBr>) and installed from that artifact's menu.
No Swift, no WKWebView shell, no Xcode, no Apple Developer Program.

Everything in the `Mac app` block at the bottom of the script is **inert everywhere else**: on
GitHub Pages `claude` is undefined so none of it runs, and in an ordinary browser tab
`claude.use("desktop")` resolves without `fs`, which only offers the install. Verified over
`http://127.0.0.1` after the change: no notice bar, `DOWNLOADS` null, 128 verbs and 54 words
loaded, 128 rows on the sheet.

What the app buys that a web page cannot have:
- **The practice record in a real file** — `~/Documents/Spanish in the Present/progress.json`,
  in exactly the shape Export writes, so Import on a phone reads it. `localStorage` stays the
  synchronous store the page is built on; the file is read once at startup, merged in with
  `mergeProgress()` — the *same* function Import uses, because two copies of that rule would
  drift — then written back, debounced, on every change. `diskReady` guards the ordering: no
  write can be queued until the file has been read, so an empty `localStorage` cannot overwrite
  a good file. Every durable write goes through `store.set`, so that is wrapped once rather
  than calling the writer at each site that grades an answer or stamps a day.
- **Printing.** An artifact frame refuses `window.print` outright, so the landscape verb sheet
  is printable only through `desktop.window.print()` — File → Print, Cmd+P.
- **Cmd+1…6** for the six tabs, and File → Show Progress File in Finder.

Two traps the API documents, which this code obeys:
- `window.setOptions` **rebuilds the window and reloads the page** whenever the options differ
  from the ones it already has, so `WINDOW_OPTS` is a fixed constant — a computed value there
  is an infinite reload. The default title bar is kept on purpose: a hidden one needs the page
  to declare its own drag region, and the traffic lights would land on the tab strip.
- A permission dialog is **refused while the window is hidden**, which it is during the install
  itself. So `full-access` is never requested on load — `permissions.state()` is checked, and
  the request happens only from a press of the notice bar's button.

`downloads` is declared as well, for a failure that is easy to miss: **inside an artifact the
frame is never allowed to download**, so Export's `<a download>` does nothing at all, silently
— the worst possible failure for the one feature whose job is rescuing months of history off a
device. `exportProgress()` goes through `claude.downloads.save()` when it is there and keeps
the link everywhere else.

`sw.js` is deliberately **not** published to the artifact: service workers are refused in the
frame. In the app, offline comes from the app.

### Installing it on a phone
`manifest.webmanifest`, three PNG icons and `sw.js` make the site installable from Safari or
Chrome (Share -> Add to Home Screen), where it runs full screen with no browser chrome.
- `tools/build_icons.py` generates `icon-180.png` (iOS), `icon-192.png` and `icon-512.png`
  (manifest) from flat geometry with a ~20-line PNG encoder — no Pillow, no ImageMagick, so the
  icons are reproducible from source rather than committed from someone's design tool. Drawn
  full-bleed because iOS and Android apply their own corner mask.
- `sw.js` is **network-first with a cache fallback**, deliberately not cache-first. Cache-first
  is how a PWA ends up serving a weeks-old version to someone who cannot work out why; with
  three testers and three small files, always-fresh-when-online is worth far more than the
  milliseconds saved, and nobody has to remember to bump a version string. Offline still works,
  which is the point — studying somewhere with no signal.
- Deleting `sw.js` does **not** uninstall a worker already on a device. Safari: Settings ->
  Advanced -> Website Data. Chrome: DevTools -> Application -> Service Workers -> Unregister.
- **Verified live on 2026-12-05**, right after the stack merged: on
  `https://svvollmer.github.io/spanish-in-the-present/` the worker registers and reaches
  `activated`, and the `esp-offline` cache holds all eight files (root, `index.html`, both
  JSON, the manifest, three icons), so the offline fallback has something to serve. The earlier
  "unverified" note was a limit of the test environment, not a fault: the browser pane refuses
  to fetch worker scripts over `http://localhost`, and the same `sw.js` registers fine over
  HTTPS. Still unconfirmed, because only a handset can show it: Add to Home Screen, the
  standalone chrome, and actually losing signal mid-session.

### Class-name trap: `.ex` is the book's exercise block, not an example sentence
`.ex` styles the 11 `<div class="ex"><h3>Check yourself</h3>` blocks — a dashed top rule, a 24px
gap, and **`display:none` in the print stylesheet**. Two example-sentence renderers (the Words
page and, later, the verb card) had adopted the same class name and were silently inheriting all
three. Example sentences are **`.exsp`** (Spanish) / `.exen` (English). Fixed 2026-12-05; before
that, printing the Words page dropped every Spanish example on it.

### Design conventions
Mid-century grammar-textbook look: ink-blue on cool paper, ochre structural rules, red used *only* for irregular forms. Fonts: Libre Caslon Text (body/display), IBM Plex Sans Condensed (UI/tables). Colors are CSS tokens in `:root` with dark-mode overrides (`prefers-color-scheme` and `[data-theme]`). Must work on phones (~390 px), and the verb sheet prints in landscape.

### Language conventions
Latin American Spanish: `ustedes` for all plural "you", no vosotros production (chapter 12 teaches recognition only). Regional notes cover Panama and Peru. Keep explanations in plain English for the learner.

## Code review of 2026-11-20 — all findings fixed
Fixed in the same pass; kept here so the reasoning isn't lost.

1. **Streak counted UTC days.** `renderStats()` used `new Date().toISOString().slice(0,10)`, which rolls
   over at 7–8pm US Eastern, so an evening session was filed under tomorrow. Now a local-calendar
   `ymd()` helper, used for both the day stamp and the streak walk. Verified at UTC−5: 20 Nov 11:30pm
   local gave `2026-11-21` the old way, `2026-11-20` now.
2. **One answer, three verdicts.** In Produce with lenient accents off, an accent-only error incremented
   the on-screen score but was graded *wrong* in the SRS while the feedback printed red. `counted` is now
   the single verdict for score, streak and SRS. Verified both ways: lenient off → `0/0`, red, `w:1`;
   lenient on → `1/1`, green, `b:1`.
3. **`gustar` was drilled as an ordinary verb** ("yo gusto"). It now carries `dative: true`: only the
   él/ella and ellos forms appear or get drilled, the rest render "—", the card explains the pattern,
   and Produce shows a "backwards verb" hint.
4. **`haber` was missing.** Added (frequency-ranked after `estar`), with the `hay`→`ha` correction and a
   note. Its imperative and gustar's are suppressed via `skip`.
5. **`lang`.** `<html lang="en">` is correct — the book is in English — but the 209 `.es` spans and every
   JS-rendered Spanish string now carry `lang="es"`, so screen readers and `speechSynthesis` pick a
   Spanish voice rather than reading Spanish with English phonemes.
6. **`esp.days` grew without bound.** Capped at 400 entries.

Also in that pass: a dead `ks` variable in `showRecog()` was computed and never used; cross-tense
distractors now draw from it, so they stay inside the tenses the learner selected.

### Added at the same time
- **Audio** (see Page features) — the site's stated goal is understanding spoken Spanish, and until now
  Recognize printed the form it described as "what you just heard".
- **Progress export / import** — localStorage was the only copy of months of SRS history.
- **Pinned verbecc + one-tense-per-line `verbs.json`** — regeneration is now reproducible and reviewable.

### Deliberately not done (prototype stage)
CI, branch protection, a golden-file test over all 6,784 forms, splitting `index.html`, and a LICENSE.
The shape of the thing is still moving; tests would pin down data that is about to change, and the
single no-build-step file is an asset while iterating. Revisit when the content settles.

## Public/private boundary — read before writing anything down
The repo **and** the site are public. Two rules follow:
- Anything about people (who is testing, their level), the roadmap, or anything commercial goes in
  `NOTES.private.md`, which `.gitignore` excludes via `*.private.md`. Never move that content into a
  tracked file "for convenience".
- Never put an API key, token or credential anywhere in this repo. The site is static with no backend,
  so there is no safe place for one; the planned translator needs a small server precisely for this.

The site carries `<meta name="robots" content="noindex, nofollow">` and a `robots.txt` that disallows
all crawling — deliberate while it is a prototype. Do not remove either without being asked.

No licence file, deliberately: public on GitHub grants no reuse rights, so the default is
all-rights-reserved. Do not add MIT/Apache on tidiness grounds; it is a product decision.

`verbs.json`'s provenance is an open licensing question (verbecc's Spanish data is GPL-licensed) —
see "Where `verbs.json` comes from" in the README before the data ships in anything commercial.
