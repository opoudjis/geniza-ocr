# Runbook: publishing the prosopography

*Published in `geniza-ocr` release v1.10 from the project's working file as it stood on 25 December 2026. This undated file is always a copy of the newest dated one beside it; the earlier dated files are kept unchanged. The editor's rulings are given as dated paraphrases, not as quotations. The board, the QUEUE, the handovers and the other files it names that are not in this repository are the project's internal records, not published. Commands and paths are given as they were run. `genizo-dl-push.py` works only with the project's own website and is not part of this repository.*

*Written 2026-11-10 by Ezri, at the editor's request; streamlined 2026-11-20 (how its rules came about: the dowse's failure record, `DOWSE-FAILURE-RECORD-2026-11-04.md`, row F6). Steps 2, 4 and 5 and the record of the sources' stages are built; the «Not built yet» lines say what is not. The editor's rulings are given in paraphrase; his words are in the QUEUE and QUEUE-DONE.md.*

A release of the prosopography is cut from one smelt: every person whose biography that smelt finished. It has three parts, and the bingo card goes with it (step 7):
- **the machine tables**, the evidence layer as CSV;
- **the reading copies**, as PDF;
- **the website**, updated from the release.

All commands are run from the `carney/` folder. `tools/…` and `published/genizo/…` are read from there; every other path here (`smelt/`, `profiles/`, `dowse/`, `bingo-card/`, `sources/`, `prosopografio-eldono/`, `prosopografio-pdf/`) is under the geniza folder, `published/heterophony-resources/geniza/`.

## Reading map

Sizes in thousands of characters. Every run reads this header and «When to run it» (about 2.2).

| The job | Read |
|---|---|
| **a full release** | everything (about 15.6) |
| **the sources' stages and the sources page** | «The sources' stages» (1.7), step 8 (1.4) |
| **the machine tables, made or checked** | steps 1 (0.8), 2 (2.5), 4 (1.3), 6 (0.6) |
| **the PDFs** | steps 1, 5 (3.1), 6 |
| **the bingo card into a release** | step 5's eminence row, step 7 (1.3), step 8 |
| **a copyright question** (a new source, an `ask` to settle) | step 4 |
| **the website after a release** | steps 7 and 8 |
| **one of the other tables, built** | step 2's IDs, step 3 (0.8), step 4 if it carries anchors |

## When to run it

- After a smelt is finished for every person it is to publish, and the editor has said to publish.
- Not after a harvest alone: a harvest changes the profiles, not the smelt's frozen copies, and the release is cut from the frozen copies.
- **The release's date** (the editor, 2026-11-11): the day he names as the day the smelting was done, which can be earlier than his word to publish. Release 0.1 is dated 2026-11-10.

## The sources' stages at the release

As of the release's date, every source the project holds is recorded at one of four stages (the editor, 2026-11-11):
- **blank**: held, not yet worked;
- **cupel**: its OCR cleaned and checked, not yet read for facts;
- **dowse**: read for facts, not yet harvested into the profiles;
- **sinter**: harvested and folded into the profiles. The dress is part of sinter and is not reported apart.

A source that arrived after the smelt but before the release's date stands at the stage it had reached by that date.

The site's page of sources (`published/genizo/pages/legitaj-fontoj.md`) lists every source the project holds, in one table for each current stage: sinter, dowse, cupel, blank (the editor, 2026-11-11). Each table reports the stages in a column **Etapo**: each version with the stage the source had reached by it, and nothing further once sinter is reached. *Lingvo Internacia* reads «0.1 sinter»; *Germana Esperantisto* reads «0.1 dowse», and «0.1 dowse 0.2 sinter» once release 0.2 has it at sinter. Every signed source has a row of its own; the minor sources without a siglum are gathered, one row a kind for each stage (the editor, 2026-11-11).

- `tools/source-stages.py snapshot <version> <date> --write` records every item's stage as of the date to `dowse/ETAPOJ.tsv`, one row an item and a version.
- `tools/dowse-done.py` draws the page from it at each run: the sinter table with its «Etapo», then one table each for dowse, cupel and blank.

*Not built yet:* the holdings never put through OCR (the ÖNB titles not yet fetched, the Temerov batch) in the blank table; blank holds only the item table's items with no text.

## 1. The inputs, person by person

For each person (`smelt/<stem>/`, tag `<tag>`) the release reads:
- `PROFILE-FROZEN-<tag>.md`: the facts;
- `LABELS-<tag>.tsv`: each fact's label;
- `S3-INPUT-<tag>.md` and `S3-RETURN-<tag>.md`: the tool's groups, the readers' groups and the episodes;
- `S4-LABELLED-<tag>.md`: the full biography, with labels and references;
- `S4-GIST-VIEW-<tag>.md`: the gist, with its pictures;
- `WORKS-LIST-<tag>.tsv` and the works check: the works.

**Check:** every person has every file, and none is older than the person's S4 return. A person who lacks one is held out of the release (`--skip STEM` in steps 2 and 5) and listed, never published half.

*Built 2026-12-08 (Miles):* the input check, `python3 tools/prosopography-release.py check <tag> [<tag> ...] [--skip STEM ...]`. It reads only. For a person whose frozen profile has no work it does not ask for the works list. It prints who lacks what, and the «--skip» list for steps 2 and 5, and exits 1 if anyone is held out. The first run held out three of 2026-11-09s (Collinson and Emeric, no S3-RETURN; de Beaufront, his gist view older than his S4 return) and three of 2026-11-16s (de Saussure, the same; Sepúlveda Cuadra and Zinoviev, frozen but not smelted under that tag). All six were the check's fault, not the people's, and it was mended the same night (approved by the editor): a person written under a later tag (a frozen profile and a whole S4 return there) is listed as superseded and not checked, and several tags are checked in one run. `check 2026-11-16s 2026-11-16t --skip collinson` holds out no one (Collinson was taken out of the PDFs in 0.1 by the editor; his only tag is 2026-11-09s).

## 2. The machine tables

The machine tables are the release's machine artefact: the facts, the groups and the episodes, linked by their IDs (the editor, 2026-11-10).

Every ID carries the person and the smelt, since a line number belongs to one frozen profile and an episode number to one smelt:
- **a fact:** `<stem>:<tag>:L<n>`, for example `de-beaufront:2026-11-09s:L5201`;
- **a group:** `<stem>:<tag>:G<n>`, the tool's (below G1000) and the readers' (G1001 and up) alike;
- **a single line the tool stated:** `<stem>:<tag>:U<n>`;
- **a span or a recurrence the tool found** (from `S3-COMPRESSED-<tag>.md`): `<stem>:<tag>:S<n>`, `<stem>:<tag>:R<n>`;
- **an episode:** `<stem>:<tag>:E<n>`.

### facts.csv, one row a fact line

- **id**: the fact's ID.
- **person**: the head of the line, in the register's main form.
- **date**: as the line gives it («1907-10-24», «inter 1911-07 kaj 1911-08», «[sen dato]»).
- **kind**: the event kind and its object («konflikto: ZAMENHOF»).
- **fact**: the fact, in Esperanto, as the line states it.
- **anchor**: the source's own words, about six, **left empty unless the line is out of copyright** (step 4).
- **label**: the fact label (siglum, place, letter: «BelgSon 1904.23:12a»).
- **siglum**: the work's short code, a key into sources.csv.
- **locator**: the full locator of the line.
- **voice**: who says it («📣» the source itself, or the author named).
- **status**: what the line carries of its standing (a copy, a derived line, a refutation).

### groups.csv, one row a group member

- **group**: the group's ID.
- **made_by**: `tool` or `reader`.
- **kind**, **object**: the group's kind and object.
- **statement**: the group's statement (a reader's group), or the best line's fact (a tool's group).
- **status**: the reader's standing of it («asertita», «konfirmita», …), where given.
- **fact**: one member's fact ID.

### episodes.csv, one row an episode

- **episode**: the episode's ID.
- **title**, **date**: as the reader gave them.
- **groups**, **facts**: the IDs it rests on, separated by spaces.
- **circumstances**: the reader's circumstances, its approximations and notes, as written.
- **see_also**: the episodes it points to («vidu E…»).

### sources.csv, one row a siglum the facts cite

- **siglum**: the short code.
- **entry**: its full entry as the sigla page prints it, from `profiles/SIGLA-EO.tsv`; a family's member (`GZ-LKM`, `UEADok4.1`, `UnivKong4ald`) takes its head siglum's. (Until 2026-12-25 it came from `SIGLA.tsv`'s working column, notes and all: releases 0.1 and 0.2.) **Check:** the tool prints the sigla without an entry and those whose entry holds a working note; both lists empty.
- **in_copyright**: as step 4 settles it.

**The command:** `tools/prosopography-release.py tables <tag> <version> [--skip STEM ...] [--replace]`, to `geniza/prosopografio-eldono/<version>/` (facts.csv, groups.csv, episodes.csv, sources.csv). The release's notes, in Esperanto, beside them (`NOTOJ.md`).

## 3. The other tables

The other tables are wanted, after the machine tables (the editor, 2026-11-10):
- **people.csv**: one row a person: the main form, birth and death (date and place), the card's number, the release's PDF names.
- **names.csv**: every form of every name (other scripts, patronymics, pseudonyms) with its source, from `profiles/NAMES-REGISTER.tsv`.
- **offices.csv**: who held what, from when to when (the tool's spans, the S items).
- **relations.csv**: person to person (meeting, conflict, agreement, influence), dated and sourced.
- **works.csv**: each person's works, from the works lists as checked.

sources.csv is made with the machine tables (step 2).

*Built 2026-12-09 by Ezri* (undeferred 2026-12-08 by the editor; handed from Miles to Ezri by the editor the same night): `tools/prosopography-registers.py tables TAG VERSION`, described at its head. Birth and death take the card's year, and the date and place where the person's own lines agree. Relations come only from the fact kinds meeting, conflict, agreement, influence and relationship, and only where the other person has a profile. First cut for release 0.2, from the harvest of 2026-12-09 00:03–00:15: people 64, names 295, offices 1,474, relations 8,924, works 3,487.

## 4. The anchors of works in copyright

An anchor from a work still in copyright is not published (the editor, 2026-11-10). One anchor is a fair quotation; thousands of them, each keyed to its page, would let the text be rebuilt, as a concordance would.

- **The rule** (the editor, 2026-11-11): a work published up to 1930 is out of copyright; a later one is `ask`; a periodical goes issue by issue.
- **The exceptions** come first: `profiles/COPYRIGHT.tsv` (siglum, in_copyright, basis), for example Privat's three works, in copyright to 2032.
- **The tables tool applies it line by line.** A siglum the exceptions list takes their value; otherwise the line's year decides: the label's head («AmEsp 1910.3», «Zakr1913»), else the item table's year of the line's item, else the siglum's entry. A line that comes out `no` is published with its anchor; one that comes out `yes` or `ask` with its label and locator and an empty anchor.
- **sources.csv's in_copyright** is `no`, `yes` or `ask`, or «partly (no to 1930, ask after)» for a periodical whose lines fall on both sides.
- An `ask` is for the editor; his ruling goes into `COPYRIGHT.tsv`.

**Check:** no facts.csv row has an anchor unless `COPYRIGHT.tsv` gives its siglum `no`, or, where it has no row for the siglum, the line's year is 1930 or earlier.

*Mended 2026-12-09 (Miles; this check failed on release 0.2):* the tool found the year by matching four digits anywhere (Find a Grave's memorial number «261527620» gave 1527) and took the first year of the siglum's entry (the *Ora Libro*'s «1887–1937» gave 1887, Buček's modern *Superkatalogo* its first volume's 1887), so 545 anchors of later or modern works were in facts.csv. Now a year is a whole number; the entry, the last resort, gives its latest year, read up to its first «;» where that part has a year, with download paths and full dates taken out (the cautious side: a wrong «ask» withholds an anchor, a wrong «no» publishes one); and a volume the item table leaves undated gets its year in the tool's `ITEM_YEAR`, measured from the volume's own text (*Progreso* 8, 10, 12, 14 and 16: 1931, 1933, 1935, 1937, 1946). The tool prints the sigla whose lines took their year from the entry alone: a periodical among them wants its issues' years. Release 0.1's few such anchors stay (the editor, 2026-12-09: too few to matter). Wikimedia Commons stays free (the editor: Commons asserts no copyright).

## 5. The PDFs

The gists of all the persons are bound into one PDF, each full biography is a PDF of its own, in the bingo card's style and font, and the line spacing is constant (the editor, 2026-11-10).

- **The route:** `tools/bingo-book.py`'s route: pandoc to xelatex, A4, 12 point, margins of 2.4 cm, no hyphenation (the engine has no Esperanto patterns).
- **The faces** (the editor's choices, 2026-11-10): Crimson Pro for the text (`sources/web-2026-11-07-fonts/Crimson-Pro/`); EB Garamond for every Greek and Cyrillic letter, so that a name stays in one face, and for what Crimson Pro lacks (☞ → ⅓ ⅔ ❓); STIX General, upright, for ∴ ⚫ ⚠, the last at 80%; Cardo's pilcrow, scaled to the capitals. The tool stops on any character no face has; a new script (Georgian, Armenian) needs a face added first.
- **The gists:** one PDF, a person a chapter, in the card's order, its supplement next, the rest by stem; each gist with its pictures, as `S4-GIST-VIEW` places them; a table of contents.
- **The biographies:** one PDF a person, from `S4-LABELLED-<tag>.md`, with its «Referencoj»; they leave out the writer's report (parts 2-4).
- **Constant line spacing** (no extra space between lines where a label's letter is set below the line): the template sets `\lineskiplimit=-\maxdimen`, so the engine never adds space for a tall line, and sets each label's letter (the «<sub>a</sub>» of «BelgSon 1904.23:12<sub>a</sub>») in a subscript that takes no height (`\smash`).
- **A title inside a caption** (the captions are set in italics): set upright, as in the abstracts (the editor, 2026-10-19: italics inside italics are set upright). The tool writes each inner «*T*» as «_T_», which pandoc nests inside the caption's «*…*» and LaTeX sets upright; in the gists and in every part of a biography. (Until 2026-12-08 it moved the stars instead, which failed for a title after a parenthesis, and a biography's captions after its summary were not touched at all: Mudie's «(*Esperantistaj portretoj* (Dresdeno», asterisks strewn at random in 8 biographies.) Check: no «*» in any caption of the built PDFs.
- **The cover** is page 1, unnumbered, so each printed page number is the PDF's own, as in the bingo card's book.
- **The earlier marks of eminence in the information box** (the editor's request, 2026-11-17): a row «Antaŭaj signoj de eminenteco», a mark for each of four earlier lists, ✓ where the person is in it and × where not, since absence says something too: an article of the person's own in the Esperanto Wikipedia, an entry of their own in the *Enciklopedio de Esperanto* (1933), a biography in *Nia diligenta kolegaro* (Korĵenkov and Gorecka, 2018), a year in Alcalde's «La esperantisto de la jaro (1887–1997)» (2017), the year given. The marks come from the newest `bingo-card/EMINENTECO-<tag>.tsv`, made by `tools/eminenteco.py <tag>`, which writes its doubtful matches to `EMINENTECO-REVIEW-<tag>.md`; they are rerun whenever a person joins the card. The Wikipedia mark is read from the dump of 2026-10-01, from before the prosopography was published, so it is an independent witness; once articles draw on the prosopography, the mark is withdrawn when the editor so rules, and it is never refreshed from a later dump without his word. The book has no face with ✗, so the box prints the cross as «×».

**The commands:** `tools/prosopography-pdf.py gists <tag> --version <V>` and `… bio <tag> --all --version <V>` (or named stems), to `geniza/prosopografio-pdf/`: `prosopografio-v<V>-skizaj-biografioj.pdf` and `prosopografio-v<V>-biografio-<stem>.pdf`. Run them with `python3.14`: the plain `python3` has no pypdf and stops at the import (Miles, 2026-12-09 20:0x).

**Check:** each PDF opens; the page count is above zero; every person in the release has a chapter and a biography.

## 6. The checks before release

- Step 1's input check: every person whole, or held out and listed.
- Every person's labels resolved (the smelt runbook, the compressed route's step 1b, «The sigla, before any reader»: no key without a siglum, no line without a locator); any that remain are listed in the release's notes as difektoj for future repair.
- Every picture a gist names is present.
- The copyright check of step 4 passes.
- Step 5's PDF check passes.
- The notes check passes (`tools/smelt-notes-check.py ‹tag›`, built 2026-12-09 after Twombly's empty notes reached 0.2's PDF): no empty note, no mark without its note.
- The release's notes record the smelt tag, the persons, the counts of each table and the date.

## 7. Where the release goes, and its version

- **The files:** the website's downloads (the editor, 2026-11-10), on the prosopography page (step 8). Each file is a row of `published/genizo/DOWNLOADS.tsv` (its path under `elsxutoj/`, `prosopografio/<version>/…`; its source in the repo; a line of Esperanto describing it), and `published/genizo/genizo-dl-push.py` sends up the changed files (`--dry` first; the upload on the editor's word).
- **The rows are made by a tool** (built 2026-12-25, Miles, for release 0.3's 162 biographies): `python3 tools/release-downloads.py <version> --card <X.Y.Z> --tag <tag> [--write]`. It counts the tables, names each biography by its gist view's title, and refuses while a table, the notes or the card is lacking, while the tables and the PDFs hold different people, or while any PDF links to a shadow library. A table over 20 MB goes up compressed, as `.csv.zip`; that file is committed, not the `.csv` (GitHub refuses a file over 100 MB; 0.3's facts.csv has 146).
- **A person written again under a later tag** falls out of the tables or loses their episodes there, since the tables take one tag. Where the frozen profile is the same under both, the later S3-INPUT, S3-COMPRESSED, S3-RETURN, WORKS-LIST and WORKS-RETURN are copied under the release's tag first (Davidov, 0.3).
- **The authority registers** (built 2026-12-09, Miles; the editor approved publishing them, with a mechanical scrub): `python3 tools/register-publish-copy.py --out geniza/registroj-publikaj/<date>` writes the published copies of the fourteen registers the page «Registroj» describes (the names register, the roster and its Wikidata table, the scope register, the Ido names, the gazetteer and its forms, the calendar, the sigla and their two companions, the item table and keys, the works register). Every quotation after «the editor» to the end of its clause is taken out, the attribution and date kept (the rulings are in the runbooks, paraphrased); it prints what it took and checks that a second pass finds nothing; the columns are unchanged. First run: 8,668 quotations, most in the scope register (3,990), the names register (2,050), the item table (1,705) and the sigla (886). Their `DOWNLOADS.tsv` rows sit under `prosopografio/helpregistroj/`, their sources the dated copies: a new run means a new dated folder and the rows' sources moved to it. `genizo-dl-push.py --only PREFIX` sends only the rows under PREFIX, its index pages showing those and the files already up (built the same night, so the registers could go up before release 0.2's remade PDFs).
- **The title** (the editor, 2026-11-11): «Prosopografio (personmenciaro) de pioniraj esperantistoj, de la projekto La Genizo de Esperanto»; the running header and footer use the short form «Prosopografio de pioniraj esperantistoj». The pioneer Idists will be a separate publication, «Prosopografio (personmenciaro) de pioniraj idistoj».
- **The version:** the first release is the prosopography 0.1 (the editor, 2026-11-10). The bingo card's version says which version of the prosopography it is aligned to: card 1.0.0 to prosopography 0.1.
- **The bingo card is part of the prosopography** (the editor, 2026-11-13): every release includes it. The card is rebuilt and aligned to the release, its PDF and tables go into the release's downloads beside the gists and the biographies, and no card version is published apart from a release.

## 8. The website

A release also updates the website (the editor, 2026-11-10).

1. Run the progress-pages runbook (`published/genizo/PROGRESS-PAGES-RUNBOOK.md`), so that the site's templated figures, the blocks each generator writes between its marks, follow the release. If any source or short code changed since the last run, first that runbook's steps for `legitaj-fontoj`, `siglaro` and `osr-korpuso` (its steps 1, 2 and 4). Then the two blocks a release changes above all:
   - `biografatoj`, the blocks `ESPERANTISTOJ` and `IDISTOJ`, by `tools/smeltee-list.py`: who gets a biography and whose is written;
   - `prosopografio`, the block `PROGRESO`, by `tools/prosopografio-progreso.py` (`--dry-run` first): the stages' figures; it reads the other pages, so it runs last.

   Each page's date line is today's, and nothing outside the marks moves.
2. Put the release's downloads on the prosopography page (step 7): the CSV files, the gists' PDF, the biographies' PDFs, and the bingo card's PDF. The card is not part of `tools/prosopography-release.py`: its build (`tools/bingo-book.py`) and its `DOWNLOADS.tsv` row are done by hand at each release.
3. Push the pages by the WordPress publishing reference (a note kept in the project's memory) and `carney/PUBLISHING_LEARNINGS.md`; ask the editor before the batch push (the site's firewall).

*Built 2026-12-08 (Miles):* step 2's download list on the page, `python3 tools/prosopografio-elsxutoj.py <version> --date <YYYY-MM-DD> [--dry-run]`, from the version's rows of `DOWNLOADS.tsv` (so those rows come first), between the marks «<!-- ELSXUTOJ <version>: … -->» and «<!-- /ELSXUTOJ <version> -->», which are put by hand for a new version, the newest first. Version 0.1's list is now generated (two changes from the hand list: the card's line indented, de Beaufront after Beauchemin).
