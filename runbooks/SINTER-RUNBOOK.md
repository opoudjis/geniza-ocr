# The sinter: one person or two?

*Made from the project's working runbook as it stood on 25 December 2026. It replaces the edition of 8 December, which stays beside it. The commands are run from the root of the repository.*

*Published in release v1.10 of `geniza-ocr`. This undated file is always a copy of the newest dated one beside it. Every program it names is in `tools/`.*

## What this describes

After the harvest, every person has a profile, gathered from all the sources. Some people have two, because their name was misread, or spelt in two ways, or because they signed with a pen name. And some profiles hold two people who share a name.

The sinter puts this right. It joins what belongs together and separates what doesn't. It also finds the places where the sources really disagree, so that a biography can say so.

The other stages are described in their own runbooks. What matters here is that each fact is one line of text, which names a person, a date, the kind of event and the place in the source, and quotes the source's own words. The dress runbook gives the form of the line.

## The idea

Comparing spellings has its limits. *Ĉefeĉ* and *Höveler* have hardly a letter in common, and yet they are one man: Ĉefeĉ was his pen name, made from the English names of his initials, H. F. H. What gives such cases away is what the two people did. If two sources report the same act, in the same year, about the same thing, and name different people, there are only three possibilities:

- the two names mean one person;
- one of the sources is wrong;
- two people did the same thing.

A program finds the pairs. Deciding which of the three it is takes a reader, and in the end a person.

## The steps

### 1. Find the same act under two names

After each harvest a program compares all lines by kind, object and year, and lists the pairs that could be one act:

```
python3 tools/same_act.py --write
```

**Special cases:**

- **Foundings aren't disputed.** Founding a society is the work of many people. If one source credits one founder and a second source another, both statements stand. The same goes for organising a body.
- **Doubtful readings.** Some texts are so badly scanned that they can show only that somebody was mentioned. A line from such a text is no evidence for joining two people. If it disagrees with a line from a sound text, the sound one stands, and the pair isn't treated as a dispute. If both lines come from such texts, the pair is listed, with both marked as uncertain.

### 2. Sort the pairs

A second program sorts them into those that can clearly be joined, those that clearly can't, and the rest. The result is one document, with both lines given in full for each pair:

```
python3 tools/dispute-sort.py --classes B C D
```

Pairs that have been decided before are counted but not shown again. To make that work, every decision has to be entered in a table (`dowse/SINTER-VERDICTS.tsv`), above all the decision that two people are *not* the same.

### 3. Decide

A person goes through the clear cases. The rest are read from the words of the lines, by hand or by an AI reader. We estimate the cost before each such reading.

### 4. Look at the page

If two names are far apart, and neither is an obvious misreading of the other, the lines aren't enough. Then the page itself is read, first as text:

```
python3 tools/page-read.py --rows FILE.tsv
python3 tools/page-read.py --grep FILES PATTERN
```

If the text is damaged in both places, the image of the page is read.

**Many pages at once.** Collect the questions, and look up all the pages in one run. Reading pages can go on while other programs are working, because it changes nothing.

### 5. Join

A decision to join two names is written down line by line, not name by name, because only some of the lines may belong to the other person:

```
python3 tools/fold-by-line.py PAIRS.tsv --note NOTE --ruling WHY
python3 tools/fold-by-line.py PAIRS.tsv --note NOTE --ruling WHY --write
```

Without further options, it moves only the lines in which the program found the same act under both names. `--third` also takes lines that were paired with some other name, and `--all-lines` takes every line under the name.

**Special cases:**

- **A name that covers several people.** If the table of pairs has a third column with a forename, only the lines that fit this forename are moved.
- **A line that can't be told apart from others** on its page, as in a long list, isn't moved but reported. It is then entered by hand.

### 6. Build again and check

Every source with a changed line is built again, as soon as its decisions are written. When all are done, there is one harvest. Then step 1 is run once more, and each moved line is looked up under its new name.

```
python3 tools/reassemble-sources.py --sinter-tag NOTE
python3 tools/harvest-facts.py
python3 tools/same_act.py --write
```

## Rules we learned

**A decision must be tied to the right line.** Decisions recognise their line by a place and a few words. If those words belong to somebody else's line on the same page, that person's line is moved as well. The words must come from the line that is meant.

**The person mentioned is a second question.** If A met B, and B's name is wrong, then the line stands under the right person and only the name inside it needs correcting. That is a different kind of decision (`object-qualifier`, with the value `OLD → NEW`). It is also needed after a whole name has been joined to another. Otherwise the old name lives on in other people's lines, and the harvest rebuilds its profile from them. Leave out names that are also ordinary forenames, such as ADAM.

**Separating people needs a new name, not a note.** To take a namesake out of a profile, the name itself has to change: a `name` decision with the value `NAME (LEONO)`, in capitals. A `qualifier` decision only writes the forename beside the name, and the line stays in the old profile. If the forename is written in small letters, the line can't be read, and it disappears from the file without a warning. We noticed this only because the number of lines was wrong.

**The people we write about get clean profiles.** Everyone with a biography has a profile that holds only them. Namesakes are moved to profiles of their own. Lines that don't say who is meant are read one by one. If nothing in them points to the person, they go to a profile called «uncertain». We used to leave them with the main person, and one biography was spoilt by it.

**A wrong statement is kept, as a wrong statement.** Suppose one source credits an act to the wrong man, and another source settles the matter. We used to delete the wrong line. Moving it to the right man would be worse still, since it would then name the wrong one in his own profile. Now it stays where it is, marked as refuted, together with the line that refutes it (a `refuted` decision). Nothing is worked out from it, and the biography tells it as one source's mistake. A line is deleted only if it says the same thing twice.

**Don't take something for a misreading too quickly.** Search all the sources first. Two articles with one title can be by two different people.

**Memory isn't evidence.** An AI reader or a historian may well remember who somebody was. Such an idea is written down as «from memory, unchecked», and the page decides.

**Pen names** that turn up on a page go into the register of names, as a proposal, together with the place.

**A correction to a single line** has to say which reader's notes it applies to. If it doesn't, the source can't be built. This command adds what is missing:

```
python3 tools/dowse-facts-assemble.py SOURCE --key-replace-lines
```

## What comes next

When the profiles hold one person each, the biographies are written from them. The smelt runbook describes that.
