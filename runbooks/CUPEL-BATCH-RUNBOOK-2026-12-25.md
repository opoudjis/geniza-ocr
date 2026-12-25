# The cupel: from page images to text we can rely on

*New items. Made from the project's working runbook as it stood on 25 December 2026. Together with* The cupel again *it replaces the run sheet of 8 December, which stays beside them. The commands are run from the root of the repository.*

*Published in release v1.10 of `geniza-ocr`. This undated file is always a copy of the newest dated one beside it. Every program it names is in `tools/`.*

## What this describes

Our sources are scans of old print: journals, books, yearbooks, mostly from 1880 to 1940. Programs that turn images into text (OCR) are good, but not good enough to believe without checking. Names suffer most, and names are what we are looking for.

The cupel takes new scans, turns them into text, repairs what can be repaired, and then answers one question for every item: **if a name isn't found in this text, does that mean anything?**

A silence can have three causes: the page is blank, the program failed to read it, or the name really isn't there. The tests are there to tell these apart. Only when an item has passed them, and a person has signed for it, may we say of it that somebody was not found.

The runbook for items that are already in the collection is a separate one, *The cupel again*.

## Words used here

- **An item** is one scanned book, volume or issue.
- **A batch** is a group of items that goes through all steps together. A single item is also a batch.
- **A reading** is the result of one attempt to read a page. A page may have many.
- **The chain** is the program that puts the best readings together and tests the result.
- **A signed line** is the statement, signed by a person, of what may be concluded from an item.

## The five tests

| Test | Question | How |
|---|---|---|
| **G1** | Was a page not read at all? | The only test that looks at the image. If a page has less than a quarter of the usual text, but ink in lines, it wasn't read. |
| **G2** | Is there a second language? | Then a reading made for that language must exist. |
| **G3** | Is the page a list or a table? | Then it must also have been read column by column. |
| **G4** | Are the words real words? | On a typical page (the median), at least 75% of the words must be in the dictionary, or 65% for lists. |
| **G5** | Is all this true? | Blind judges list up to ten names from each of 40 pages, and we search for them. A page with two or more names not found counts against the class. At most one such page is allowed. If a class has fewer than 40 pages, all of them are judged, and none is allowed. |

G5 tests the other tests. It is done last, on the text exactly as it will be searched.

**What the tests can't see:** handwriting, a language in another alphabet, and a page that was never scanned. Somebody has to look for these.

**Special cases:**

- **G2** is passed if 95% of the pages have a reading in the second language, or if every page that needs one has it. Pages copied from the image count as read.
- **G4 on pages in two alphabets** is measured on the Esperanto side alone. The Russian side has a test of its own.
- **G4 and old spelling.** German has two old spellings, from before 1901 and from before 1996. Both of them, Swedish from before 1906, and older Danish, Dutch and Portuguese are compared with the dictionary in modernised form. The text itself isn't changed.
- **Novial** has no dictionary. It is measured against Occidental's, and the result says so.
- **«Occidental»** in our tables means any language of that naturalistic kind, above all before 1922.

## The classes

| Class | What it allows |
|---|---|
| **Absence admissible** | «X was not found» may be said of the whole item |
| **With exceptions** | the same, except for named pages, a named block, or one of two alphabets |
| **Special handling** | the same, but only if every reading of each page is searched |
| **Presence only** | what is found counts; silence says nothing |
| **Pending** | not yet tested |

## Rules for every step

1. **Work must survive an interruption.** Every page is saved as soon as it is done. If the program is started again, it goes on where it stopped. It reports its progress every minute. If there is no new page for ten minutes, something is wrong.
2. **Nothing is overwritten.** Every new result gets a new name, and a failed one is kept.
3. **One chain at a time,** and never while somebody is searching the texts. The programs lock each other out:

```
python3 tools/corpus_locks.py show
```

4. **A step that changes nothing on any page is suspect.** Once our programs couldn't open their temporary files, read nothing at all, and reported that no page could be improved.
5. **Look at the page beside it before you call a page lost.** Print sometimes comes off on the facing page and looks like text in mirror writing.
6. **Nothing is called missing** until the lists, the files and the pages themselves have been checked. A file named after one issue may contain a whole year.
7. **One request at a time to a library's server.** At the first refusal, stop.
8. **Scans under copyright are never published,** and neither is the text made from them. Only facts and short quotations are.
9. **If a step fails, stop.** Write down what happened, leave everything in place, and don't repair a program just to get past a check.

### When AI readers look at images

- **At most 15 images for each reader,** and five readers at once.
- **Each image is looked at once.** After many images, the first ones vanish from a reader's memory. It then opens them again, others vanish, and it never finishes.
- **It writes its results after every five images.**
- **It isn't told what we expect to see.**
- **Images it didn't see** go to a new reader.

### Choosing between two scans

- If a library shows the same issue as another, take the one with the complete pages. Some copies lack the covers.
- A smaller copy of a scan that we already have isn't a second copy. Compare one page.
- A scan taken only to fill a gap isn't a double. Only the missing pages are wanted.
- Waiting between requests: one file every one or two minutes. After a refusal, wait at least an hour and try once.

## The steps

`BATCH` is the folder of the batch, `ITEMS` the list of its items, `LIST` the list of all PDFs in the collection and `NEW-LIST` that of the batch. `READINGS` is the folder with the readings.

### C0. Is it new, and is there room?

```
python3 tools/cupel-c0-checks.py --full-list LIST --folder FOLDER --title "TITLE WORDS" --out REPORT
```

- At least 50 GB must be free.
- **Do we have it already?** Compare the name, the file itself, and the title on the first pages. A library's cover sheet can hide a book that we have under another name.
- **Do we know where it came from?** The address is recorded before anything else.
- **Does it fill a gap?** There is a register of missing pages and issues.
- **Is it assigned?** Every download has to be either in a batch or on the list of things left out, with the reason. Otherwise good scans lie forgotten in a folder.

To compare the text of a new PDF with everything we have, eight pages of it are read quickly (`--content`). If they share 30% or more of their word sequences with another item, it is probably a second copy. Between 10% and 30%, somebody looks.

**Special case:** volumes downloaded in pieces of 50 pages are joined first:

```
python3 tools/anno-pieces.py rename FOLDER
python3 tools/anno-pieces.py join FOLDER --out OUT
```

### C1. Look at it

Look at a few pages from the beginning, the middle and the end yourself.

```
python3 tools/cupel-look-render.py ranges --pdfs NEW-LIST --out OUT NAME:STEM:FIRST-LAST:100
```

1. **Is it print?** From handwriting, a program produces confident nonsense, and no later test notices.
2. **Which languages and alphabets?** As running text, or only in names and titles?
3. **Fraktur, or small capitals?** Note the pages.
4. **Does the PDF already contain text?** It is used as one more reading, and has to compete with the others.
5. **What will the item be called?** The name never changes afterwards.

**Special cases:**

- **Two printed pages on one image** are cut apart in C2.
- **Layered PDFs,** in which a page is made up of several images, must be drawn as whole pages. If only the images are taken out, parts of the page are lost.
- **PDFs printed from a web browser** may spread one page over two sheets. Take out each image once.
- **Only some pages wanted?** Of a dictionary, only the foreword is converted, not the dictionary.

### C2. Cut double pages, and look at every cut

```
python3 tools/cupel-c2-build.py --scans SCANS --batch BATCH FOLDER
python3 tools/cupel-look-strips.py cut BATCH
python3 tools/cupel-look-strips.py tally STRIPS --verdict CLEAN --returns 'R-*.md'
```

A cut through print destroys it for good, and no later test can see it. So every cut is looked at, not just a sample. To save work, the readers see only a narrow strip around each cut, six on a sheet.

**If a cut touches print,** the book is cut again with an overlap of 80 pixels, so that each page also keeps the edge of the other (`--overlap 80`). Only the cuts that failed are looked at again.

**Special case: pages of different widths.** The program looks for the fold near the place where it lies on most pages. That misled it in books with frames of several sizes. Now each frame is compared only with others of about the same width.

**What looks like a double page and isn't.** A single page printed sideways, a table, a map or a plate, may be wider than it is high. The program takes it for two pages and cuts it. In one series of yearbooks most of the suspicious cuts were of this kind. No cut is right for such a page. It is left whole.

### C3. Three lists

```
python3 tools/cupel-c3-lists.py --geniza ROOT --date DATE --batch NAME --batch-dir BATCH --old OLD-LIST --pdfs NEW-PDFS --verdicts VERDICTS
```

This makes the list of new PDFs, the list of all PDFs, and the list of new names, each from the others. Programs that *read* get only the new items. Programs that *judge* get all of them, so that a change in the old ones is noticed.

### C4. Convert

```
bash tools/cupel-convert.sh NEW-LIST OLD-VERDICTS NEW-VERDICTS --mode=shared --dir=BATCH
```

Every page is read at least twice, once as one block and once as columns, and a program decides which is better. Check that no page with print has come out empty.

### C5. Which languages?

This decides which dictionary judges the item and which further readings it gets.

```
python3 tools/ocr-page-languages.py --root READINGS --items @ITEMS --out REPORT
python3 tools/ocr-text-languages.py READINGS GATE --out EVIDENCE
python3 tools/ocr-text-languages-table.py EVIDENCE LOOKS --out TABLE
```

The program counts, for each page, which language has the most words that no other has. You compare that with what you saw in C1. A person confirms the result, for each item: the main language, the others, and which pages were looked at.

**Special cases:**

- **A language counts** if there is running text in it on at least 5% of the pages. If it occurs only in names and titles, it is noted as «cited».
- **Dictionaries are never enlarged from our own texts.** Otherwise misreadings would confirm themselves.
- **Hungarian, Estonian and similar languages** have too many word forms for a list. There a spelling program with rules decides.
- **Volapük and Latino sine flexione** have dictionaries of their own. Occidental's can't stand in for the second: it accepts nearly as many words of Esperanto.
- **Printers without accented letters** wrote an apostrophe instead. For such journals the letters are restored in the searchable text, and the readings stay as they are.
- **A main language other than Esperanto** has to be declared, or the item is measured against the wrong dictionary and fails. That happened to 316 of 471 press clippings. They were in French, and had been read with the Esperanto model, which turned é into ĉ.
- **A name that is the beginning of another** needs care. A rule for «progres» would also catch «progreso».
- **A second language that isn't one.** Japanese read as Latin letters had passed for Polish. A second language now isn't believed on an item with such pages, unless somebody has seen it.
- **After the item has been read in its own language,** the languages are counted once more, on the new reading.
- **Danish and Dutch** have dictionaries with gaps. Words that aren't in them are given to the spelling program as well.

### C6. Other alphabets, missing pages, turned pages

**Russian.** Pages are read with models for the old and the new spelling. Which of them applies is decided page by page, never by the date. An *і* alone doesn't prove the old spelling, because Ukrainian has it too.

```
FORCE_ALL=1 bash tools/cupel-russian.sh NEW-LIST MODELS OUT
python3 tools/ocr-orus-choices.py READINGS --items @ITEMS
```

**Ukrainian, Georgian, Armenian and Japanese** have their own programs (`ocr-ukr-pages.py`, `ocr-kat-hye.py`, `ocr-jpn.py`). Their parts of the page are then covered, so that the rest can be judged fairly. For any other alphabet, a person decides.

**Is a page missing?** No test sees a page that was never scanned. The program follows the printed page numbers and reports gaps, jumps and repetitions:

```
python3 tools/ocr-page-sequence.py scan --out SEQUENCE --items-file ITEMS
python3 tools/ocr-page-number-look.py build --seq SEQUENCE --items ITEMS --pdfs LIST --out LOOK
python3 tools/ocr-page-sequence-reconcile.py --items ITEMS --returns 'RETURN-*.md' --report REPORT
```

- For each gap, readers look at strips with the page numbers, and then at the whole pages on either side.
- For a book, compare the number of pages given in the imprint.
- **A page that is really missing** goes into the register of gaps. It is photographed again, or taken from another copy, if that is possible.
- **Pages scanned twice** are taken out, as are a library's own cover sheets and notices:

```
python3 tools/ocr-duplicate-pages.py find --items ITEMS --out FOUND
python3 tools/ocr-duplicate-pages.py withdraw
```

- **Pages without numbers** are checked by the numbers of the issues.
- **Note where a journal has its indexes.** They will be needed to find out who wrote what (the dress runbook, step 10g). While the pages are in hand, enter for each volume which pages hold the yearly index and which the tables of contents, whether they name the authors, and where the publisher or a library has an index online. All this goes into one table (`JOURNAL-INDEXES.tsv`). A volume that has none gets a row too, so that nobody looks again. An index bound with the following year is entered under the year it covers.

**Is a page upside down?** Then it reads as rubbish, and nothing says why. The program turns pages with few real words and tries again:

```
python3 tools/ocr-flip-check.py candidates --below 0.35 --items-file ITEMS --out CANDIDATES
python3 tools/ocr-flip-check.py test --candidates CANDIDATES --pdfs NEW-LIST --out TEST
python3 tools/ocr-flip-check.py decide --test TEST --out PASS
```

Every page that passes is looked at before it is turned.

### Special cases: page numbers

- **A jump** within an issue means that pages are missing. **A step back** to 2 usually means that a new issue begins. Check its heading first.
- **An issue that is shorter than its neighbours,** and whose last number is the same as that of the issue before, may have lost a sheet in the middle.
- **A jump that rests on a number read by the program alone** is never dismissed without looking.
- **Issues have to be put in order by date,** not by file name: April comes before February in the alphabet.
- **A double number** covers the issue that seems to be missing. So read the numbers on the headings on both sides before you call an issue lost.
- **Numbers we worked out** are never given to anybody as numbers we have read.
- **A blank back page** that wasn't scanned isn't entered as a gap.
- **Pages without numbers** in a list with numbered entries are checked by the entries.
- **A single sheet,** such as a press clipping, is complete by itself.
- **Every gap is entered once,** with what was printed on either side, which other copies were checked, and whether it can be filled. A suspicion that proved wrong is entered too, so that nobody follows it again.

### Special cases: pages that are taken out

- **Two scans of one leaf:** the second goes. Two pages that are printed alike, such as title pages and repeated advertisements, both stay.
- **A library's cover sheet** goes. A page that only bears a library's stamp stays, and so does a volume's own cover.
- **A line that a library prints at the foot of every page** is removed from the text and not from the reading.
- **The page keeps its number** in the PDF, so that references remain valid.

### Special cases: turned pages

- **A sideways page with two columns** has to be told where the columns are.
- **A page turned only in part,** such as a table, is read in that part only.
- **A reading of no words at all,** at every angle, means that the program failed, and not that the page is empty.
- **Volapük** has so many possible word forms that its dictionary accepts rubbish: 35 of 300 random strings of letters, against 6 for German. It can't be used to decide which way up a page is.

### C7. The chain

```
bash tools/ocr-chain.sh NAME --pdfs LIST --verdicts VERDICTS --dry
bash tools/ocr-chain.sh NAME --pdfs LIST --verdicts VERDICTS
```

The chain chooses the best reading of each page and builds two texts from them. One is for quoting. The other is for searching, and contains the other good readings as well, so that a name can be found even if the best reading has it wrong. Then it runs the tests G1 to G4 on the whole collection and gives every item its class.

**The price of a better text.** If an item has been read for facts before, its pages may have to be read again. So count the pages and estimate the cost before you change the text.

**Special cases:**

- **Which texts would change?** The program can measure this without writing anything (`ocr-rebuild-combined.py … --measure REPORT`).
- **The costly question has three answers:** leave the old text; change it and read the pages again; or change it and leave the facts as they are. The third is right if the readers have already used the better reading.
- **A reading that is taken away** also changes the text. We overlooked this once: 117 faulty readings had been set aside, and nobody was told that 14 signed yearbooks had changed.
- **Old texts are kept** until the facts have been taken from the new one.

### C7a and C7b. What the first chain shows

- **Fraktur** is read with its own model. The new reading is kept only if it scores higher.

```
python3 tools/ocr-reocr-best.py probe READINGS --pdfs LIST --items ITEMS.json --out PROBE
python3 tools/ocr-reocr-best.py run READINGS --pdfs LIST --probe PROBE --min-gain 5
```

- **A second language** is read with its own model where G2 asks for it:

```
bash tools/cupel-c7b1.sh BATCH GATE VERDICTS LIST
```

- **Small capitals** are the worst enemy of names. BRÉON became «Bnéow», and RUSTERHOLZ «Rusrenuotz». A first remedy is to read them at three times the size. That gains nothing if the scan is already very large. The second is to cut out words that look like misread capitals and show them to a reader on sheets:

```
python3 tools/smallcaps-signals.py pages --out PAGES --items ITEMS
python3 tools/smallcaps-signals.py select --dir PAGES --tier 1 --min 3 --out CHOSEN
python3 tools/ocr-name-crops.py build --pdfs LIST --pages-file CHOSEN --tier 1 --tier-note NOTE --out RUN
```

These readings go only into the text for searching. A page with very many such words is read whole from the image instead.

**Special cases:**

- **An item whose main language isn't Esperanto** is read once more in its own language, with the first reading as the base. That way quotations in Esperanto stay as they are.
- **How strict should the search for misread capitals be?** We began with the surest signs, on pages with at least three such words. If the standard is loosened, that applies to all earlier batches as well. For a single batch that has failed its test, an exception is possible.
- **Names that have become ordinary words** are found by no sign. «S-ro Menu» was Mudie.
- **A sheet on which hardly a word resembles the scanner's reading** was probably assigned to the wrong pictures.

### C7c. Columns, and other pages read wrongly

**This step is never left out.** We once left it out of two batches by mistake, and had to do them again. It takes hours. A batch that reaches the next step in under an hour has skipped it.

```
bash tools/cupel-c7c.sh BATCH LIST NEW-LIST GATE LANGUAGES
```

If a page has columns and the program reads straight across, the end of one line is joined to the beginning of another. Names are torn apart, and yet every word is a real word, so the dictionary test notices little. The step tries, one after the other:

1. reading by columns;
2. reading by columns with a looser standard;
3. cutting the page into the blocks the program recognises;
4. **cutting along the white space between columns**;
5. Fraktur on single pages, recognised by typical errors such as «fich» for «sich»;
6. second readings, for searching only;
7. pages that came out empty, sorted by how much ink they have.

A new reading is kept only if it is no worse than the old.

**Special case: cuts that aren't there.** In lists with long lines the gaps between words can look like the space between columns. The page was then cut down the middle, and every line torn in two. Now a cut is refused if it splits words.

In one batch of yearbooks 117 of 628 cuts were of this kind, and the test with names hadn't noticed. But the sign isn't reliable everywhere. When we applied it to all earlier batches, it reported 442 of about 21,000 pages. Of 20 that we looked at, 13 really had columns, 5 had been cut wrongly, and 2 were unclear.

**More special cases:**

- **A page cut in the wrong place** isn't mended by cutting it again in the same way. The old cuts are discarded, and the widest white strip is looked for afresh, using the positions of the words.
- **Headings that run across all columns** are kept whole.
- **Which model for columns?** We use the German one, even for Esperanto. The Esperanto model puts circumflexes on foreign names: Billières became «Billiĉres», and Borovecki «Boroveĉki». In a text for searching, names come first.
- **A reading in columns takes the place of one in two languages** only if it is no worse in any of them. Otherwise it is added for searching only.
- **The long s** (ſ) stays in the reading and becomes an s for searching.
- **Pages without text** are of three kinds. A blank one is left alone. A light one is read again with a stronger contrast. A dark one is shown to readers, who also say what colour the paper is.
- **Coloured paper with small print** can be saved by a threshold that adapts to each part of the page. For photographs of print it makes things worse.
- **A page that can't be read even from the image** is entered as lost. Another copy is the only remedy.

After this step the chain is run once more. That is the text the last tests are made on.

### C8. Has anything else changed?

```
python3 tools/ocr-ledger-compare.py OLD-LEDGER NEW-LEDGER REPORT
```

Only the new items may have moved. If an older item has changed its class, stop. A signed statement may rest on it.

**Special case:** if the old ledger already contains the batch, name the items of the batch (`--items @ITEMS`). They then count as new.

### C9. Pages with ink but no text

G1 can only say that a page has ink and little text. A reader who doesn't know what the program thinks looks at the page and the text side by side, and says whether nothing, a little or much is missing. Pages on which much is missing become exceptions.

```
python3 tools/ocr-g1-sort-build.py --g1 G1 --gate GATE --pdfs LIST --items @ITEMS --out SORT --tag TAG
```

**Special case:** items of four pages or fewer are too short for the dictionary test. They pass if every page has been looked at and found well read.

**What counts as missing?** Nothing: the text has everything, or the page has no words. A little: a masthead, a caption, a page number, at most three lines. Much: running text of more than three lines, or the text of another page altogether. If only Cyrillic, Georgian or Armenian is missing, that is said separately.

**If a reader corrects a verdict,** the correction has to be the only one the program sees. It once read both and took the last.

### C10. What is it a source for?

For each item a person gives **two** answers:

1. **What may silence mean here?** Which pages, and as a primary or a secondary source?
2. **What should be read for facts?** Every page with history, lives, lists of members or forewords, whatever the first answer was.

They are easily confused, and then pages that are poor evidence for absence are never read at all, although they are full of people.

- **Primary** is what was written in 1914 or earlier. For Ido, Occidental, Novial, Idiom Neutral and Peano's Interlingua, it is only what was written before 1931. Volapük from 1887 on is primary, without a later limit. Whatever was written before 1887 is secondary.
- **Literature** counts only where it deals with the movement. Of other works, only the title page, the foreword and the contents.

```
python3 tools/ocr-scope-g4.py --root READINGS --gate GATE --scope SCOPE --out REPORT
```

This tests each part on its own pages. A good book may have a bad chapter.

**Special cases:**

- **A collection of essays** is judged essay by essay.
- **An item without a date** can't be judged. It is dated from its own text, or from its neighbours in the same folder, if a person agrees.
- **A page lost outside the chosen part** is no condition for that part.
- **Describe an item from its pages,** not from what its foreword says about itself.

### C11. The blind test

```
python3 tools/ocr-g5-sample.py build --ledger LEDGER --g1 G1 --pdfs LIST --out G5 --items @ITEMS --n 40 --seed NUMBER
python3 tools/ocr-g5-sample.py file --out G5 --batch b01 --table RETURN
python3 tools/ocr-g5-sample.py score --out G5 --returns RETURNS
```

For each class, 40 pages are drawn at random. The judge sees the image and the text and reports how much is missing, whether the page is turned, how much Russian it has, and up to ten names. The program then searches for the names.

**If a class fails,** find out why: which names, in which alphabet, and are they in any of the readings? After the repair, **a new sample is drawn.** The same pages are never judged twice.

**Special cases:**

- **Pages with nothing but advertisements** for ordinary goods may be excluded beforehand. Announcements of books and journals may not.
- **Only one block of a page is missing:** the page stays, with that block named as an exception.

**Reading from the image.** If nothing else helps, a reader copies the page from the image. This is expensive, so a person decides. It has raised press clippings from 57% and 44% real words to 87% and 84%.

- **«Not readable»** is an answer, and must never be filed as the text of the page.
- **Is the picture really the page?** Some PDFs contain a white dot in place of the page. A picture of less than 200 pixels is refused, and the page is drawn afresh.
- **A page that has been copied already** isn't copied again. But if an earlier reading by hand lost what the new one was meant to find, the new one takes its place.
- **A page copied in two halves** is joined, and the lines that both contain are kept once.
- **A page judged to be badly read** keeps that verdict until somebody has looked at it again.

### C12. The signature

```
python3 tools/ocr-acceptance-lines.py --ledger LEDGER --out PROPOSED --items @ITEMS --g5 "RESULT"
python3 tools/ocr-lines-signed-check.py PROPOSED SIGNED
```

The program writes the proposed line: the item, the pages, the class, the result of the tests, and every condition. **Only a person signs.** What has been signed is never changed. If something improves later, there is a new line, and the old one is kept.

**Special cases:**

- **The conditions stand in the line word for word.** One may be left out only if a person has ruled that it doesn't concern these pages, and then the line says so.
- **A known gap** in the item is named in the line.
- **Pages for one side only.** A line about the Esperanto side of an item can't be signed as long as only the Russian side has passed.
- **If a new line allows more pages to be searched than before,** those who read for facts are told, for the new pages only.

### C13. Record it

Each item gets its permanent key, title, year and kind in the table of items, without which nobody can search it:

```
python3 tools/ocr-item-table.py --pdfs LIST --out TABLE
python3 tools/ocr-words-in.py --round SIGNED --items ITEMS
```

The page images are kept until the facts from these items have been read, checked and joined into the biographies, and then deleted. The scans themselves stay.

**Special case: two copies of the same item.** Both go through all the steps. They are then compared page by page over the whole run, by their text and not by their file names. Only then is it decided whether to keep both or one.
