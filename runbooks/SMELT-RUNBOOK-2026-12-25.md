# The smelt: from facts to a biography

*Made from the project's working runbook as it stood on 25 December 2026. It replaces the edition of 8 December, which stays beside it. The commands are run from the root of the repository.*

*Published in release v1.10 of `geniza-ocr`. This undated file is always a copy of the newest dated one beside it. Every program it names is in `tools/`.*

## What this describes

By now every person has a profile: all the facts the sources give about them, one to a line, each with its date, its place in the source and the source's own words. A profile may have thirty lines or ten thousand. Nobody would read it for pleasure, and it repeats itself, because many sources tell the same story.

The smelt turns a profile into a biography. It separates the metal from the slag:

1. it brings together the lines that tell the same fact;
2. it builds episodes from them: a journey, a quarrel, a term of office;
3. it writes the life, with a source for every sentence;
4. it checks the result, and sends the faults it finds back to where they arose.

AI readers do the bringing together and the writing. Programs prepare their work and check it. A person decides what remains open.

**What the biography is for.** It is a tool for finding the sources, not a book. It should be short, readable, and never say more than its sources do.

**What the smelt never does.** It never changes a fact. If a line is wrong, that is recorded, and corrected in the file of facts from the page of the source.

## Before you start

### Who gets a biography?

Esperantists who joined in 1908 or earlier, and Idists who joined in 1918 or earlier. If the date is uncertain, the person is provisionally in. The earlier stages cast a wider net (Idists up to 1930), so the limit can be widened later without reading anything again.

### The profile must hold one person only

**This is the most important check of all, and we learned it the hard way.** One profile of 566 lines, for Jonko Davidov, held 240 lines about another man, Georgo Davidov. Six readers and writers worked on it, and wove both men into one life. Counting how often the right forename occurs shows nothing: «Jonko» was there 214 times.

So before anything else, go through the profile:

1. Sort the lines by the person they name in their own words: the forename, its misreadings, the initials, the town, the work.
2. Read every line that names none of these.
3. If a line belongs to somebody else, or can't be placed, the profile isn't clean. Move those lines to a profile of their own first.

A namesake, once found, is written down at once in two ways: as a fact about the namesake, and as a rule that keeps the two apart in future.

Then look at the open questions about the person's name: spellings that may be the same person, and acts that two people seem to share.

```
python3 tools/smelt-person-pairs.py STEM --all
```

`STEM` is the short name of a profile, such as `de-beaufront`.

**Special cases:**

- **Lines that can't be placed** go to a profile called «uncertain», never to the person by default.
- **Marking a line isn't enough.** If a reader marks lines as belonging to a namesake, only those are moved. The unmarked ones, which are the dangerous ones, stay behind.
- **A biography already published** that contains a line about a namesake is corrected at that point only.
- **Each person has a folder of their own.** Both Davidovs once shared one, and the better-known man went into the main series under the other's name and with the other's face. A namesake who gets a biography now has a separate folder. If they aren't on our list, a table keeps them out of the main series.
- **«No namesakes»** may be said only after all profiles with the same surname have been looked at, not just this one. We had printed it for a man with a well-known namesake in the movement. A program now refuses such a sentence as long as there are other profiles of that name, unless a person has checked them: some are relatives, whom the biography mentions anyway, and some are the same person in another spelling.

### Freeze the profile

Profiles are built anew after every harvest, and their line numbers change. So the smelt works on a frozen copy. Everything it writes refers to the line numbers of that copy (L1, L2 …).

**A round is one moment in time.** Everyone in one round is written from the same state of the data. What is found in the meantime waits for the next round. Otherwise two biographies of the same quarrel would rest on different evidence.

## Bringing together what belongs together

A reader gets the lines and forms **groups**. A group is one fact, however many sources report it.

- **What counts is the act,** not the date or the subject. That somebody fell ill in 1877 isn't the same fact as that they became a tutor in that year.
- **A group is as small as possible.** «President in 1912» and «president in 1913» are two facts. The term of office is put together later, in the episode.
- **A request and its outcome** may form one group.
- **Two lines from one page are one witness.** So are two works by the same author. A source that copied from another isn't a witness at all.
- **Never join by inference.** If no line says that two things are the same, they stay apart, with a mark for a person to decide.

### How the witnesses stand to each other

- **They disagree** only if they differ in fact. A rounded number, or a date on either side of New Year, isn't a disagreement. Neither are two stages of one thing, such as a draft and its printing.
- **A late retelling without a source** that contradicts a source of the time is marked as an apparent fact.
- **A passing mention** in a later book doesn't put a fact in doubt.

Each group gets exactly one of five words:

| Standing | When |
|---|---|
| asserted | somebody says so |
| confirmed | somebody else checked the fact itself |
| unconfirmed | it was doubted, and nobody has settled it |
| refuted | somebody has shown it to be wrong |
| disputed | there is a counter-claim, and we know what it rests on |

**Opinions have no standing.** What historians think about a fact is listed beside it, with their names, and doesn't count as evidence for it.

### Special cases: grouping

- **An undated line** joins a dated group only if both have the same main kind and the same object, and only if a guess at its date is within three years.
- **A copied line** goes only with other copies of the same person's act. We once had two people's joining in one group, because both lines had been copied to a third.
- **A place name in the object** isn't added by the program. UEA had its office in Rotterdam only after 1955, and yet a group about its office in Geneva was called «UEA, Rotterdam».
- **The years of a span** come only from lines with a real date and of the span's own kind, never from a guess or a dismissal.
- **A bare surname** in an object isn't automatically the best-known bearer.
- **A joining that has been refuted** counts for nothing: not for the side a person was on, nor for the dates of their life. One refuted report of 1910 had put Boirac among the Idists, and 1,911 lines about him were marked as coming from hostile witnesses.
- **Two changes of side in one year** are put in order by their months, if these are known.

### Episodes

An episode is an event with its circumstances, or something that lasted. Joining the movement, for example, includes where the person lived at the time, who told them about it, and how they described it later.

- **Time comes before subject.** A dated fact stands at its date. Another place may refer to it.
- **Facts without a date** stand where they probably belong, with the guess marked as one.
- **Lasting facts,** such as character or knowledge of languages, are gathered by subject.
- **Facts about the documents themselves,** such as where the letters are kept, come together at the end.

**Never tell a reader to use every line.** It will stuff what is left over into the nearest episode. A program lists what was not used, and the reader says why.

## Writing the life

The writer gets the episodes, the groups, the frozen profile and the register of names, and nothing else. It may not use what it knows.

### The form

1. **A summary,** without references: about 100 words, or up to 300 for a long life.
2. **The life,** one section for each period. In a long biography, each section opens with two or three sentences in italics that sum it up.
3. **After the death,** if there is something to tell.
4. **The person:** character, languages, relations with others.
5. **An appendix:** where the sources are, what the historians still disagree about, minor discrepancies, and the forms of the name.

### The rules

- **Every sentence outside the summaries has its references.**
- **One fact, one sentence.** All its sources stand behind it.
- **What nobody doubts is told plainly.** «Confirmed» isn't mentioned. Only what is unconfirmed, refuted or disputed is said to be so.
- **A disputed fact** is told as the best evidence shows it, with the name of the person who established it by their own research, and briefly who disagrees. Those who merely repeat a claim aren't listed.
- **An opinion always has a name.** What a person says about themselves is one voice among others.
- **A historian's routine remarks** go into notes at the end of the section. A judgement on which the story turns stays in the text.
- **Later research has a name too.** A note on what later research has found names the researcher. Two people may stand behind such a note: the one who did the research, and the one who wrote the article that reports it. If they are different people, the sentence has to say whose finding it is.
- **Quotation marks** are only for words that stand in the source. Our lines of fact are summaries, and are not quoted.
- **Dates we worked out** are marked, never given as if they had been found.
- **Our own work isn't mentioned.** The reader learns that something stands in the census of Grivesnes of 1911, not which of us found it there.

### Our marks

| Mark | Meaning | Example |
|---|---|---|
| = | calculated | in 1907 (= 1894 + 13) |
| ∴ | inferred, with reasonable confidence | (∴ 1891–1909) |
| ◊? | conjectured | the two contracts may be one |
| ⚫️ | a gap in the sources | |

They stand in brackets before what they qualify, and are explained at the head of each biography. They are only for our own reasoning. If a source is in doubt, the text says so in words.

## A long life

A profile of thousands of lines is too much for one reader. It is divided into periods of about 150 lines, cut between years. Each period has its own reader and its own writer. This raises three problems.

**Episodes that cross the border.** A term of office that began in one period and ended in the next belongs to the period in which it began. The next one sees it, but doesn't tell it again.

**Relationships that get lost.** A friendship or a quarrel may run through forty years, and each writer sees only a piece of it. Often the explanation isn't in this profile at all, but in that of the other person. So for each important relationship a program collects both sides: the lines about the two together, and up to fifteen lines about the other one from the same years. One reader writes them up as a section of their own, «Relations through the years». The summary has to mention each of them.

```
python3 tools/smelt-throughlines.py STEM TAG
python3 tools/smelt-throughlines.py STEM TAG --insert
python3 tools/smelt-throughlines.py STEM TAG --check
```

**The same person introduced twice.** A chess partner of 1898 turned up again in 1919 with only his surname, because the second writer didn't know that the first had introduced him. Now each writer is told who has been introduced already. Afterwards a program lists everyone who appears in more than one part:

```
python3 tools/smelt-crossparts.py TAG STEM --write
```

**Special case: the year of death.** It decides what belongs to «After the death». The program takes it from the lines about deaths in the profile, which may also include that of a mother or a brother. For such people the year is entered by hand.

**Special cases:**

- **Notices that a book is on sale** are put together in one line that lists them all. A notice that says anything more stays by itself.
- **Many witnesses for one fact** can be folded for the writer: the most precise line, the earliest source and every independent one are shown in full, the others only counted. When the parts are joined, the references of the others are put back. In a trial, a writer worked from 291 lines instead of 403, and not one reference was lost. The conditions are strict. The dates must be compatible, so that «before 1901» goes with «October 1899», but «January 1901» never with «August 1901». A refuted claim is never folded, a plan never with the event, and a line that may be about somebody else is never counted in.
- **A single writer** manages up to about 500 lines. Of 22 with between 274 and 482 lines, all finished.
- **A person who dies in the middle of a period** divides it. What comes later belongs to «After the death».
- **Repairing people introduced twice.** In 13 biographies, 552 such places were examined. In 41 the text was changed.
- **The order matters.** The relationships come before the summary and the short version, which have to mention them. The programs refuse to write either as long as they are missing. We had left them out of 45 biographies by mistake.

## Finishing

- **References.** The line numbers are replaced by short titles that are the same in every biography, with the place: «AmEsp 1910 v7.3:14a» is *Amerika Esperantisto*, 1910, volume 7, number 3, page 14, the first fact on that page. The full titles stand at the end.

```
python3 tools/fact-labels.py STEM TAG
```

- **Polishing.** One reader goes over the text, translates quotations, breaks paragraphs where the subject changes and puts titles into italics. It may not change a fact or a reference. A program compares the text before and after, and refuses the result if anything else is different.

```
python3 tools/smelt-polish.py STEM TAG --prep
python3 tools/smelt-polish.py STEM TAG --check
python3 tools/smelt-polish.py STEM TAG --apply
```

- **Notes.** A program looks for empty notes, wrong numbers, and marks without a note:

```
python3 tools/smelt-notes-check.py TAG
```

- **Counting the gaps.** The number of gaps and conjectures in each biography is recorded. If it falls from one round to the next, the sources we added were worth it.

## The steps, with their commands

`TAG` names the round, usually by its date. `NAME` is the person's name in capitals, as in the profile.

### 0. A current harvest

```
python3 tools/harvest-facts.py --check
python3 tools/harvest-facts.py
```

### 1. Freeze the profile

```
python3 tools/smelt-s2-prep.py TAG STEM=NAME --episodes
```

This also forms groups by program, as a first proposal for the reader. Two lines go together if they have the same person, kind and object, and dates that fit each other. A less precise date joins a more precise one only if there is a single candidate: «1907» goes with «March 1907», but not if there is a «May 1907» as well.

### 2. Is every source ready to be cited?

```
python3 tools/fact-labels.py STEM TAG
```

The program lists sources that have no short title yet, and lines whose place can't be read. Settle both before any reader starts. Otherwise the finished biography will contain references that lead nowhere, and it is held back.

### 3. Episodes

For an ordinary profile, one reader:

```
python3 tools/smelt-compress.py STEM TAG --skip-unkinded --brief
```

For more than about 150 lines to be read, or a profile of more than about 450, several:

```
python3 tools/smelt-compress.py STEM TAG --skip-unkinded --s3-parts
python3 tools/smelt-compress.py STEM TAG --s3-general
python3 tools/smelt-compress.py STEM TAG --s3-join
```

Facts reported by one line only are formed into groups by the program. The reader isn't told to write them out again, which saves much of the work.

**Readers write their results in numbered pieces**, a section or about 15 episodes at a time, because a single answer has a maximum length. The pieces are then joined:

```
python3 tools/smelt_pieces.py join RETURN-FILE
```

**Special cases:**

- **A reader that was cut off** isn't filed. Its part is divided and read again (`--s3-parts --resplit K`), but only once. We once divided the same part again and again by mistake. One part was read eight times for each of six people, and paid for each time.
- **Less reliable lines,** from badly scanned texts, stand if nothing contradicts them. Beside a line from a sound text they count as another reading, not as a disagreement.

### 4. The biography

For a small profile, one writer:

```
python3 tools/register-evidence.py
python3 tools/smelt-s2-prep.py TAG STEM=NAME --biography
```

For a large one, one writer for each period. Afterwards come the relationships, the summary, and the joining:

```
python3 tools/smelt-compress.py STEM TAG --split-s4
python3 tools/smelt-periods.py STEM TAG --s4 --name "FULL NAME"
python3 tools/smelt-throughlines.py STEM TAG
python3 tools/smelt-periods.py STEM TAG --s4-summary
python3 tools/smelt-periods.py STEM TAG --s4-join
python3 tools/smelt-throughlines.py STEM TAG --insert
```

Each writer also gets an outline of the whole life, a list of people who have been introduced in earlier parts, and a list of episodes that belong to other parts. It refers to those and doesn't retell them.

**Who is speaking?** Every line that a reader or a writer gets ends with what we know about its voice: who wrote the piece, whom the journal is only quoting, or whose research it reports. The names come from the tables made in step 10g of the dress. They aren't kept in the file of facts but looked up when the lines are prepared. So they can't be lost when a source is built again, and a new table counts at once. This command counts the lines that have such a name:

```
python3 tools/smelt_voices.py nun
```

**What has been decided about a person** stands in a table of its own (`smelt/BRIEF-NOTES.tsv`), and is printed in every set of instructions about them. We used to write such decisions only on our list of open work, where no reader ever sees them. One of them was missed in two rounds running.

### 5. The reading copy

```
python3 tools/smelt-s4-view.py STEM TAG
```

It has the parts in order, a table of contents, the marks counted, the references with their full titles, and the place names in Esperanto.

### 6. The works

A reader goes through the works that the sources mention, joins those that are the same, separates those that aren't, and takes out what somebody else wrote *about* the person.

```
python3 tools/smelt_works.py brief STEM TAG
python3 tools/smelt_works.py check STEM TAG
```

**Special cases:**

- **Two lists.** First come the works found in library catalogues, with full details. Then come those known only from our sources.
- **A work without a title** gets a description in square brackets.
- **Later editions** stand under the first.

**Works from printed bibliographies.** The bibliographies and indexes of the time list many works that our other sources don't mention. A reader judges each entry: is it by this person or by a namesake, and do we have it already? What is confirmed is then added to the list by year, with the name of the index it comes from. The second program changes nothing else in the biography, and keeps a copy of the old text.

```
python3 tools/works-indexes.py --write
python3 tools/biblio-graft.py TAG --write --backup ARCHIVE
```

This comes before the references are written (`fact-labels.py`).

**Works that are themselves in our sources.** Sometimes we hold the work itself: an article, a letter, a poem or a translation that the person signed, or a book of theirs. Then it belongs in the first list, with a full reference, just like a work found in a library. Only a work that a source merely mentions stays in the second. A program goes to each place and looks: does the title stand there as a heading, and the person's name as a signature? What it can't decide goes to readers.

```
python3 tools/works-own.py STEM --tag TAG
```

- **Several lines about one article** make one entry.
- **The reference must say by itself where the piece stands.** A supplement with page numbers of its own is therefore named. The short title isn't repeated behind it.
- **A translation** is marked «(trad.)».
- **Circulars and appeals signed by several people** aren't the work of each signer. The same goes for declarations, regulations, minutes and official letters. They are told in the life. But an article, a preface or a translation that two or three people wrote together is a work of each of them.

**The list is made afresh every time** the biography is rebuilt (`biblio-graft.py TAG --anew`). At first, a list that had been added once was left as it was. More than 4,000 matches found later would have stayed out, and nothing would have told us.

### Special cases: the lists of works

A biography has up to four lists, and they mustn't be confused.

| List | What belongs there |
|---|---|
| **Works, from catalogues** | what the person wrote and a library or an index confirms, or we hold ourselves, with full details |
| **Works, from the sources only** | what the sources only mention, in the words of the sources |
| **Literature about the person** | articles and books whose subject is the person |
| **Memory** | works that carry on their memory without being about them, such as a novel |

- **A title found in the sources and a title in a catalogue** are matched by readers, not by a program. Each pair is shown only once, even in later rounds. A likely match is marked, and a person looks at it.
- **Every catalogue is searched for namesakes too.** Dates of birth and death that don't fit rule a record out, and so does a book that appeared before the person was ten. In our first search that removed 362 of 1,929 records.
- **An autobiography** is literature about the person.
- **A memorial booklet** belongs in both the third list and the fourth.
- **A work that only mentions the person** isn't literature about them, however useful it is. It is a source.
- **Encyclopedias, general histories, anthologies and Wikipedia** aren't listed as literature. An obscure general work may be.
- **A work we haven't seen** is marked «not seen», with the source that mentions it.
- **Photographs** aren't literature. They go to the pictures.
- **A reprint** is given with the original first. An earlier version, such as a typescript that went from hand to hand, is listed under the final one.
- **Papers in an archive** are named under «Where the sources are».
- **Titles stay in their own language.** Everything we add, such as a description or «vol.», is in the language of the biography.

### 7. A short version

For readers who aren't specialists, a reader writes a short portrait without references, names of sources or lists.

```
python3 tools/smelt-s2-prep.py TAG STEM=NAME --gist
```

For a biography in periods: `python3 tools/smelt-periods.py STEM TAG --s4-gist`.

**Special cases:**

- **It is written in flowing prose,** about half as long as the summaries of the sections. Doubts are expressed in words, not with our marks.
- **The title** is the fullest form of the name that is established. If the sources disagree about the name, a person decides, and all versions follow.
- **A biography is about one person.** If the sources mix several people of one surname, the others are listed at the end with one line each.

### Pictures

- The picture shows this person and no other of that surname. A program that chose pictures by the surname alone gave Charles Lemaire the face of René Lemaire.
- Each picture is credited to the album and the archive it came from. If an archive has a sharper copy, that is used.
- A caricature may stand beside the photographs. It is cut to the drawing, so that both have the same height.
- If there are several captions, they form a numbered list.

### 8. Who said it?

A journal has no opinions. Where a judgement was printed in a journal and we know who signed the article, the author is named in the sentence:

```
python3 tools/authors-in-sentences.py TAG
python3 tools/authors-in-sentences.py TAG --write
```

A likely author is given as «probably». This step comes after every renewal of the references, because that writes the text anew.

**Special cases:**

- The doubt belongs to the author, not to the statement: «*La Belga Sonorilo* (probably Jos. Jamin) calls it …».
- If several people wrote in the same journal, each name stands beside its own reference.
- If the journal only quotes somebody, the sentence is given to a person to look at.

### 9. The printed copy

The PDF is made by a program (`prosopography-pdf.py`). The layout is decided only at that point. The text itself keeps the writers' own marks, so all the other programs can go on reading it.

```
python3 tools/bio_layout.py check TAG
python3 tools/bio_layout.py renumber TAG --write
python3 tools/bio_layout.py links TAG
```

The first command looks for gaps in the numbering, the second closes them, and the third lists the issues that have no address of their own yet.

**The program refuses to print a biography if:**

- **the sections aren't numbered 1, 2, 3 …,** or the table of contents doesn't agree with the headings. A section had been moved to the end and had left a hole: 77 of 163 biographies had such a gap, and in six more the contents were wrong;
- **a line contains English of ours.** The biographies are in Esperanto, but our working notes are in English, and some had slipped into the references and captions. The table that the line comes from is corrected. The check is never loosened;
- **a reference has no link.** Before the final release it can be told to print a provisional mark instead. For the final release it can't.

**What the program sets:**

- **A pointer to another part** names the section («see § 9») and not the years it covers. Of 2,448 such pointers, 249 couldn't be placed, and stay in words.
- **Translations in the text** stand in quotation marks. Square brackets are kept for the references, which are also set smaller. In the lists of titles, the translation keeps its square brackets.
- **Long passages in italics,** of more than 90 words, are broken into paragraphs.
- **The key to our marks** stands at the foot of every page.
- **Links to a journal** are set in one run: the common part of the address once, and then the part that belongs to each issue.
- **A work in many volumes** is described only by the volumes that are cited.
- **A text that isn't online** is said not to be, with the name of whoever holds it, if we know.

### When is it done?

- the summary and all sections are there, in their parts;
- every reference has its full title;
- people with the same name are listed;
- the works are listed;
- the short version is written;
- the biography names the right person: a program compares the forenames in the text with those on our list, and refuses to print the biography if none of them agrees. Another spelling of the same name (Feodor and Fjodor) is approved by a person once;
- no reference is without a link where one exists, and a text that isn't online is marked as such;
- every title of an article that is cited is the article's own title.

## How large a profile needs which route?

| Lines with a kind of event | What is written |
|---|---|
| fewer than 10 | no biography; the profile and the facts are published as they are |
| 10 to 19 | a biography straight from the profile, without episodes |
| 20 or more | the full route |

For 10 to 19 lines:

```
python3 tools/smelt-compress.py STEM TAG --skip-unkinded
python3 tools/smelt-s2-prep.py TAG STEM=NAME --biography --straight
```

**Zamenhof is not included.** He has more than 20,000 facts, a fifth of all those for the people we write about. The result would be unreadable. His profile is published like any other.

## What readers cost

A reader needs about 20,000 tokens before it has read anything: instructions, rules, the register. The register is therefore cut down to the names that occur in its own lines. The cost of every reader is recorded, and each round is priced from those records before it starts.

**Not too many at once.** We once started more than 150 readers together. Many of them were turned away by the service. Now it is at most four groups, about 40 to 48 readers.

## Faults

The readers and writers of the smelt look at every fact more closely than anyone before them. They find what is wrong with it. **Collecting these faults is a required step,** not an extra. A program keeps a list of rounds, and refuses to start a new one while an earlier one is still open.

```
python3 tools/smelt_s5_gate.py status
```

1. **Collect** everything the readers reported:

```
python3 tools/smelt-faults.py TAG
```

2. **Sort.** Is it a fault in a program, in a single line, or no fault at all? Or does a person have to decide?
3. **Mend the programs first,** because one repair there corrects every source.
4. **Mend the lines, always from the page.** A reader who sees only the faulty line rewrites it to what the biography expected. So it gets the page, the faulty line, and the other facts from that page.

```
python3 tools/smelt-fix.py --prep TAG
```

5. **Names.** Proposals for the register of names go to a person in one document: spellings all together, identities one by one, and people to be kept apart one by one.

```
python3 tools/smelt-register-proposals.py TAG
```

6. **Build the sources again and harvest.** If one type of fault stays frequent, the instructions for the first reading are to blame, and are changed.
7. **Record what this round used,** so that the next can tell what has changed:

```
python3 tools/smelt-ledger.py TAG
```

8. **Close the round.**

There is one such pass for each round. What still isn't right goes on a list, and isn't tried again and again.

### Special cases: mending lines

- **Whoever mends a line sees the other facts from that page,** so that nothing is said twice.
- **What needs no page** is mended without one: the kind, the voice, a reference. This is cheaper.
- **If two readers judge one line differently,** the one who saw the page is right.
- **Dropping one of two twins.** If two readings gave the same fact twice, and one of them is dropped, the rule for dropping must not catch the other as well. This had cost us 28 lines in 15 sources before we noticed.
- **A rule must never be tied to the place alone,** because every line from that place would match. After each repair the number of lines in the source is compared with the number before.
- **A plan and its announcement** look like a double, and aren't.
- **Two readings with contradictory evidence** for the same fact are shown to the reader who mends lines. The one that the page doesn't bear out is dropped.
- **Then check what has arrived.** Count how many of the new wordings are really in the profile. What still isn't there is written down for the next round.
- **A second round** takes what the first left over, and lines from files made by hand, which have to be changed in the file itself.

### Special cases: the register of names

- **A bare forename,** or a form that is also an ordinary word, is valid only for the lines in which it was found.
- **A form with a forename** belongs to the person with that forename. It says nothing about the bare surname.
- **A short form** may stand for a person in general only if nobody else in our sources bears it.
- **The main form** is the one in the *Enciklopedio de Esperanto*. Otherwise it is the form found most often in the sources.
- **Without a text that connects them,** two forms are kept apart, with a note on what would settle the question: a title page, a masthead, a founding notice.
- **Institutions** often use a name again. Such a name is entered with its dates.
- **A group that went over to Ido** remains one entry, with the date of the change.
- **Numbered congresses.** The congresses of UEA had their own numbers until the 1930s. Its third was in Kraków in 1912. The third Universal Congress was in Cambridge in 1907.
- **Invented places** in novels are kept apart from the real ones they resemble.
- **Acronyms** can be recognised by a program: the letters have to be the initials of a longer name in the same profile, and of only one. Of 121 found in this way, about one in fifty is wrong.
- **What an encyclopedia or Wikipedia says about a name** counts as attested. The biography then gives it as inferred, not as conjectured.
- **A short form that is only a beginning** («Colorado Springs» for the club in Colorado Springs) is never accepted by a program.

### Special cases: names of places

- A place is called by its title in the Esperanto Wikipedia: *Kembriĝo*, not *Cambridge*.
- **If it was renamed later, it keeps the name it had at the time:** *Kristianio*, not *Oslo*; *Königsberg*, not *Kaliningrado*.
- If only the language or the spelling differs, the present Esperanto form is used: *Tbiliso* for *Tiflis*.
- If the Wikipedia uses a modern name that would be out of place in our period, the older one is used. *Nov-Kaledonio* stays, although the article is called *Kanakujo*.
- A national spelling in the Wikipedia is accepted, even where we might have chosen another. The alternatives had more problems than they solved.

## Repairing a finished biography

Some faults show only when the whole life is read: a gap that another section fills; a person introduced without a word of explanation; the same event told twice. A program looks for such places, and a reader mends them:

```
python3 tools/smelt-repair.py count TAG
python3 tools/smelt-repair.py brief STEM TAG
```

**If a biography has been published** and only one point is wrong, that point is corrected. The biography isn't written again. Its references also stay as they were printed, even if the facts have been numbered differently since (`fact-labels.py STEM TAG --keep-labels`).

**If something is told twice,** it is told fully at the time it happened. Where somebody reported it later, there is only a reference to that.

### Rebuilding all of them at once

New works, new links, better short titles or the names of authors may have to reach every biography of a release that isn't out yet. One command does this. By hand it easily goes wrong, because the program for the references writes the text anew, and whatever was put in after it has to be put in again.

```
python3 tools/rebuild-bios.py TAG --archive FOLDER
python3 tools/rebuild-bios.py TAG --pdfs VERSION --archive FOLDER
```

The order is fixed: keep the old texts; the works; the references, links and lists of sources; a comparison with the old text; the names of the authors; the headings of the Wikipedia references; a check of the links. Then somebody reads a sample, and only after that come the PDFs.

- **Try three people first** (`--people a,b,c`), and compare the old text with the new.
- **Outside the references and the list of works, no word may change.** If one has, the program stops, and somebody reads the difference. `--from 5` then goes on. In our last run, 4 of 162 texts differed, all harmlessly.
- **The old texts go into a permanent folder,** not a temporary one, which a restart may empty.
- **How long it takes:** for 162 people, the references took 13 minutes on nine processors. Never run it beside a harvest or the main step of a cupel.
- **A program that builds a table out of the texts** mustn't be run on finished ones. `wikip-titles.py` collects the names of Wikipedia articles from the references. In a finished text those names have already been replaced, so a table of 906 rows shrank to 82. For new articles, use `python3 tools/wikip-titles.py TAG --verify-wikidata`, which keeps the rows that are there.

## The next round

When new sources have been added, most of a life stays as it was. The program compares the old profile with the new, line by line, and marks which episodes and sentences are untouched:

```
python3 tools/resmelt.py sort OLD-TAG NEW-TAG STEM
```

If at least a fifth of the new lines lie in episodes that are unchanged, those are kept. The readers and writers then see only what is new or altered, and a program puts the kept sentences back, word for word. If it is less than a fifth, everything is written afresh, since a reader's cost lies mostly in the reading.

```
python3 tools/resmelt.py s3 OLD-TAG NEW-TAG STEM
python3 tools/resmelt.py s3-join OLD-TAG NEW-TAG STEM
python3 tools/resmelt.py s4 OLD-TAG NEW-TAG STEM
python3 tools/resmelt.py s4-splice OLD-TAG NEW-TAG STEM
```

**Special cases:**

- **Nothing is kept more than twice.** The third time it is read afresh, so that an old mistake doesn't live for ever.
- **If a part is wholly unchanged,** it needs no reader at all.
- **Every kept sentence is accounted for:** put back, left out with a reason, or missing. Missing ones are looked into.
- **The summary, the short version and the introductions to the sections** are always written afresh.
- **A sentence that has to be changed** is given to the writer with the new line numbers. If a line has gone, it says so. An old number must never be left, because by now it belongs to another line.

## Special cases: the text of the references

- **References in a row** from the same journal are shortened: «AmEsp 1910 v7.3:14a, v7.4:2b».
- **They stand in order of time,** and within a year in alphabetical order.
- **Volumes and issues are always repeated.** Only the title is left out in a row.
- **One article cited several times** is named once: «¶1, ¶15, ¶16».
- **Articles from Wikipedia** begin with the title, then the languages. The person's own article is «~». Articles about one person in several languages stand under one heading, that of the Esperanto article if there is one. If a page was saved as text and as code, only the text is cited.
- **Which issue?** In a bound volume, the heading of the issue decides, not the name of the file. A volume of *Lingvo Internacia* called 1914.7 holds numbers 8 to 12, the last of which appeared in 1920. About half of the references to two of our journals changed when we took this into account.
- **Two works bound in one volume** have two short titles, divided by page.
- **The cover pages** of a year are told apart by the page of the scan.
- **Long lists of references** are moved to a note, so that the sentence stays readable.
- **An encyclopedia with a wrong year.** The *Enciklopedio de Esperanto* bears the year 1933, but came out in 1934 and mentions a death in October of that year. What it says about «now» is dated 1934.
- **A name must never be distorted.** The files for Þorsteinn Þorsteinsson were called *orsteinn-orsteinsson*, because file names had been limited to the plain alphabet, and that was printed. What is printed now comes from the title of the page, not from the name of the file.
- **A doubtful spelling caused by the scanner** isn't listed among the forms of a name. The register has it.
- **Relatives and namesakes** are listed at the end with a line each: forename, town and profession.
- **People known only by initials** are never credited with anything. If the initials might be theirs, that is mentioned as a possibility.

## What readers are given

Most of the cost is in what a reader has to read. We cut it as follows, without losing anything the writers used:

- the register of names, cut down to the names that occur in this reader's lines;
- the lines in a short form, with the short title in place of the full reference;
- for the reader who builds the episodes, without the quotations, which only the writer needs;
- files of at most 30,000 characters, because a longer one is returned incomplete. One writer had seen only 372 of 644 rows without noticing;
- the instruction to read each file only once.

Other ideas brought too little. Leaving out tertiary sources would have saved 2%, and shortening the lists of references 1%.

## What remains open

- The length of a biography follows the number of facts, not the importance of the person.
- Gaps are marked, but nobody yet goes through all the sources once more to fill them.
- Articles that people wrote for ordinary newspapers in their own languages are still largely missing from the lists of works.
