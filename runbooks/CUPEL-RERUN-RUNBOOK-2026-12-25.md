# The cupel again: repairing texts we already have

*Items already in the collection. Made from the project's working runbook as it stood on 17 December 2026. Together with* The cupel *it replaces the run sheet of 8 December, which stays beside them. The commands are run from the root of the repository.*

*Published in release v1.10 of `geniza-ocr`. This undated file is always a copy of the newest dated one beside it. Every program it names is in `tools/`.*

## What this describes

*The cupel* takes new scans and turns them into tested text. This runbook is for items that have been through it already. There are three occasions to go back:

- **A. Something can be read better.** A new method exists, a fault was found, or somebody has read a page from the image.
- **B. An item was good only for finding things,** and we want to know whether more can be made of it.
- **C. An item has to go,** because we have a better copy, or because it doesn't belong in the collection.

The tests, the classes, the rules for every step and those for AI readers who look at images are the same as in the first runbook, and aren't repeated here. Neither are the commands for each reading method. This one says what is different the second time.

## Why the second time is harder

A new item has nothing depending on it. An old one has:

- **a signature,** which rests on the old text;
- **facts,** which quote the old text and cite its line numbers;
- **decisions,** which are tied to those lines.

So an improvement can do harm. The rules that follow come from this.

1. **Count the cost first.** List the items that would change and have been read for facts, and the pages that would have to be read again. A person decides whether it is worth it.

2. **Warn those who use the text.** If lines will be renumbered, whoever works with the facts has to know beforehand. The chain keeps the old text of every signed item, and writes a notice for each one that has changed. Those pages are then read again together, once a week.

3. **A repair doesn't get a chain of its own.** It is written down, and goes in with the next one.

4. **What has been signed stays as it was signed.** The improved item gets a new line and a new signature. The later one is valid.

## Before you start

- Know which state is in force: the ledger, the list of all PDFs, the choice of readings, the table of languages and the signed files.
- **Is the table of languages up to date?** If the program that makes it, or the test results it was made from, are newer, make it afresh, first as a draft. A table put in its usual place is in force at once. Every line that differs is shown to a person.
- **If two records of the state disagree,** the later entry in the log is right.
- Look at the class of each item and its conditions, and whether it is signed.
- At least 50 GB must be free.
- Nobody may be searching the texts:

```
python3 tools/corpus_locks.py show
```

## A. Reading better

### 1. Choose the items, and say why

Write down for each item what it needs. Every item that has never had the passes for columns gets them, whatever else is wrong with it.

### 2. Do only what is needed

| What is wrong | What helps |
|---|---|
| Fraktur read as ordinary print | the Fraktur model, for the whole item or for single pages |
| a second language was never read | its own model |
| the lines run across the columns | the passes for columns |
| names in small capitals are lost | reading at three times the size, or word by word from the image |
| small print on coloured paper came out empty | a threshold that adapts to each part of the page |
| the page is turned | a reading of the turned page, once a person has looked at it |
| nothing helps: photographs of print, faint typescript | copying from the image, if a person approves the cost |

**All of this comes before the chain.** Whatever is read afterwards isn't in the text that is tested.

The commands are in *The cupel*, steps C6 and C7a to C7c. The last two methods are:

```
python3 tools/ocr-reocr-best.py fraktur READINGS --pdfs LIST --list PAGES --again
python3 tools/ocr-reocr-best.py local READINGS --pdfs LIST --list PAGES --local-d 12 --local-lang LANGUAGES
```

**Special cases:**

- **Fraktur, a second time.** The program deletes an earlier Fraktur reading if the new one is no better. If an item has one already, a person decides first.
- **A leftover from an earlier run** in the folder makes the program skip steps. Look at the folder before you start.
- **A step kept nothing on any page.** That is a fault until shown otherwise. Compare what it kept with the number of pages it had to deal with. If it is a fault, move its results aside, and those of all steps that built on them, and start again. Nothing is deleted.
- **A long run comes to a standstill.** Has the computer gone to sleep? Closing the lid of a laptop stops the work, whatever the program does to prevent it. This cost us four hours.
- **Is it the run or the program?** Let the program work on the same next pages in a separate folder without writing anything. When one of our runs had stood still for 33 minutes, such a trial did 14 pages in under a minute. So it was the run.
- **How do you tell a fault from a true zero?** Look into the journal of the step. If the new readings contain no words at all, it is a fault. If they contain words and were refused because they were no better, the zero is true.
- **Which steps have to be repeated after a fault?** All those that took their pages from the faulty one. The second pass for columns depends on the first, the blocks on the second, and the additional readings on both.
- **An error on one page** mustn't stop the whole run. It is noted, and the page is looked at afterwards.
- **Try a new method on a few pages first.** Measure the share of known words, never their number: rubbish has many words.
- **Leave the languages of each item as they are.** For a batch in one language, give only that one to the passes for columns.
- **A measure for a whole batch** needs the test results of all its items. An item that is missing from them is passed over without a word.

### 3. The chain

As in C7, always with the full list of all PDFs, and with a reason that goes into the notices:

```
bash tools/ocr-chain.sh NAME --pdfs LIST --verdicts VERDICTS --why "REASON"
```

### 4. What has moved?

```
python3 tools/ocr-ledger-compare.py OLD-LEDGER NEW-LEDGER REPORT
```

This time the items were *meant* to change. **Even so, every change is shown to a person before anything else happens,** above all if the item is signed. We make no exception for the items we were working on, because that is just where one doesn't look closely.

An item that was taken out on purpose is named in the command (`--removed ITEM`). It is then reported as decided, not as lost.

**Which notices are written?**

| What has changed | Notice |
|---|---|
| the text we quote from | the item, its pages and the kind of change; the old text is kept |
| only the text for searching | the item and «reading added for searching»; no old text is needed |
| nothing | none |
| an item that isn't signed | none |

### 5. Look at the pages again

A page that somebody once judged to be badly read keeps this verdict until it is judged again. So all pages that have a new reading since then are put before a reader once more:

```
python3 tools/ocr-c7c-resort-list.py --items @ITEMS --since START-FILE --out AGAIN
python3 tools/ocr-g1-sort-build.py --g1 G1 --gate GATE --pdfs LIST --items @ITEMS --list AGAIN --force --out SORT --tag TAG
```

**Special cases:**

- **Print that has come off on the facing page.** The program that looks for it goes by the amount of ink, and misses faint cases. So pages that a reader calls lost are given to it by hand. It compares a page with those before and after it. On a frame with two pages it can miss what has come through from the other half. There a reader has to look.

```
python3 tools/ocr-setoff-check.py candidates --out CANDIDATES
python3 tools/ocr-setoff-check.py test --candidates CANDIDATES --out TEST --pdfs LIST
python3 tools/ocr-setoff-check.py review --test TEST --out FOLDER
```

- **A page confirmed as such** is taken out of both texts. The rubbish it was read as might otherwise be taken for a name.
- **That a reader can read a faint page fluently** doesn't prove that it is the right way round.

### 6. A new blind test

For every class in which something has moved, a fresh sample is drawn, with the pages of all earlier ones left out:

```
python3 tools/ocr-g5-sample.py build --ledger LEDGER --g1 G1 --pdfs LIST --out NEW-FOLDER --items @ITEMS --n 40 --seed NEW-NUMBER --avoid EARLIER-KEY
```

**Special cases:**

- **A class with 40 pages or fewer** is judged as a whole again, because there is nothing new to draw.
- **An item that may now be used for absence** never had its pages chosen for that. A person does so first.

### 7. The new signature

The line is proposed and signed as in C12, in a new file. **Programs take the latest file by its name,** so its name must come after the old one in alphabetical order. A hyphen comes before a full stop. That is why a second file on the same day gets a number at the end, and not a hyphen and a letter.

Then update the state in force, and tell those who read for facts.

### 8. When does the new state come into force?

When a person has signed the lines that rest on it. If the lines of two batches rest on one ledger, it comes into force with the later signature.

### A worked example

Two batches had gone through without the passes for columns. One was already signed, and people had taken facts from it. The other wasn't. This is how we put it right:

1. We estimated what it would cost to read the changed pages again, and asked whether it was wanted. The answer was needed only before the chain. The passes for columns write new readings beside the old ones and change no text.
2. We ran the passes on both batches, one after the other, and checked after each that all eight steps had finished.
3. Readers looked at the pages that had come out empty.
4. One chain served for both batches.
5. The comparison showed the unsigned items as new. Every change in the signed ones was shown to a person.
6. All pages with a new reading were looked at again.
7. Both batches had a new blind test, with new pages. The text that every class is searched in had changed, so every class was tested.
8. The signed batch got new lines and a new signature. The proposal for the other, which nobody had signed yet, was withdrawn and made afresh.

## B. Can more be made of it?

Some items are marked as good only for finding things. Before we accept that, we want to know why.

1. **List them,** with the test that each one fails, and put those with the same cause together.
2. **Look at a few pages from each group,** image beside text.
3. **Try the remedy on a few pages** before you use it on the whole group.
4. If it works, go on as under A.

**Sometimes the test is wrong, and not the text.** Three kinds of item can never pass the dictionary test, however well they were read:

- **Lists of names.** Hardly a word in them is in a dictionary. They are tested on names alone: 40 pages, as in the blind test. If they pass, the signed line says that this was the test.
- **Spellings that no dictionary has,** such as Schleyer's reformed German. The same test applies.
- **Very short items,** of four pages or fewer. They pass if every page has been looked at and found well read, without reservation.

**If the language was wrong,** correct it in the table of languages. A person confirms it, and the comparison must show that no other item has changed with it.

**What to write down for each item:** its name, the languages in order, which pages were looked at, and what will change.

## C. Taking an item out

### Two copies of the same thing

1. Both have been through the whole cupel.
2. Compare them page by page, over the whole run, by their text. Names and dates of files are no guide.

```
python3 tools/ocr-copy-align.py --label NAME --a-root FOLDER --a-items PATTERN --b-root FOLDER --b-items PATTERN --out TABLE.tsv --md REPORT.md
```

3. If each has pages that the other lacks or has only in poor quality, **keep both,** as two copies of one work.
4. If not, a person decides which one stays.

Then, in this order: the copy is marked as withdrawn; the ledger is made anew, and only this copy may have moved; a person signs the withdrawal; everything that cites it is changed to the other copy; a list is made of every file, with its size and checksum. **Only after that is anything deleted.** The scan itself is kept, and so are pages that somebody copied from the image.

**Special cases:**

- **The copy that stays must have passed first.** Nothing is deleted while the other is still being tested.
- **A page that belongs to another issue** turns up when copies are compared. It gets its right date, and the facts taken from it are dated again.
- **The text for searching lies in a file of its own.** We forgot it once. The next chain tested a copy that no longer existed.
- **Two entries for one file.** A library may have the same scan under two numbers. Compare the checksums.

**Special case:** the same scan, saved a second time, isn't a second copy. Compare one page. If the new file is better, it takes the place of the old one.

### An item that doesn't belong

It leaves in the same way, with one difference: its texts are moved aside and not deleted. The reason goes on a list, so that nobody brings it back by mistake.

## Afterwards

Write down what was done, what is in force now, what went wrong and how it was noticed, and what is still open. If these instructions turned out to be wrong, correct them on the same day.
