# The dress: from readers' notes to checked facts

*Made from the project's working runbook as it stood on 25 December 2026. It replaces the edition of 8 December, which stays beside it. The commands are run from the root of the repository.*

*Published in release v1.10 of `geniza-ocr`. This undated file is always a copy of the newest dated one beside it. Every program it names is in `tools/`.*

## What this describes

We are collecting what the printed sources say about the first Esperantists and Idists: more than a million and a half statements about people, taken from journals, yearbooks, congress lists, letters and later histories. AI readers do the reading. This document describes what happens to their notes afterwards, up to the point where the notes can be relied on.

The work has six stages, and each has a short name:

| Stage | What it does |
|---|---|
| **cupel** | turns page images into corrected text |
| **dowse** | AI readers go through the text and write down each fact about each person |
| **dress** | the notes become one file of facts for each source, in a fixed form, dated and checked against the text |
| **harvest** | the facts of all the sources are gathered into one profile for each person |
| **sinter** | accounts of the same act are brought together, and real disagreements between the sources are marked |
| **smelt** | a biography is written from the profile |

The dress begins when the last reader has finished a source. It ends when that source's facts are in the profiles and the checks on them have passed.

It exists because the readers' notes can't be used as they come. Readers work side by side and can't see each other's notes, so they spell one person three ways, or date the same event differently. They sometimes put down what they know instead of what the page says. Most of these faults can be found by a program, as long as every fact is written in the same form and carries its own evidence. Most of the dress consists of making sure that it does.

## One fact, one line

Each fact is a single line of text. This one comes from an Italian journal of February 1904. The facts themselves are written in Esperanto, and the evidence stays in the language of the source:

> **MORIN** (Anselmo) · **1904-02** · {fondo: Meksika Societo Esperantista} · A. Morin fondis en Veracruz la Meksikan Societon Esperantistan · «Messico — A Vera-Cruz, il sig. A. Morin ha» · item 1324, PDF page 6 (printed 6), line 573 · 📣 (no source given; dated by the issue)

In order, it gives:

1. **The person**, in the form the project's register of names uses. The forename in brackets is there only when several people share the surname.
2. **The date** of the event. If the source gives none, the line says so, or takes the date of the issue and says that instead.
3. **The kind of event and what it concerned**: here *fondo*, a founding, of the Mexican Esperanto Society. The kinds come from a closed list.
4. **The fact**, in one sentence that can be understood without the lines around it.
5. **The evidence**: six or more consecutive words of the source, exactly as printed, which occur only once on that page.
6. **The place**: the item, the page of the scan, the page number as printed, and the line.
7. **Whose word it is**: ✅ when the author of the source is the one acting or gives a judgement of their own, 📣 when the source is telling us what somebody else did, said or was. Here it is 📣: the journal reports what Morin did.

The fifth part matters most. A program can look for those words on that page. If they aren't there, the reader has misquoted, given the wrong page or made something up, and the line is reported, so that somebody looks at it before it is relied on.

## Rules for a line

**Who gets a line.** We follow Esperantists who joined in 1908 or earlier, and Idists who joined before 1931. People known to be neither are left out. When the source leaves it open, the person stays in, marked as provisional. We never settle the question by assuming that a date is a misprint.

**A line is about a person.** A fact about a journal or a firm goes under the person who acted. A bare name in a list isn't a fact.

**One act, one line.** Somebody who left Esperanto for Ido did two things, and gets two lines: one for leaving and one for joining. If several people did the same thing together, there is one line, which names them all, and the harvest copies it to each of them. Writing it once keeps the copies from drifting apart.

**An opinion is not an event.** When a historian explains why something happened, that is an interpretation, and it has its own kind. Suppose an author guesses that a payment was really a legacy. If the guess were filed under the same kind as the payment, the profile would seem to hold two payments. A judgement is dated by when it was said. An interpretation is dated by the event it explains.

**A claim that is refuted is still recorded.** The refutation is one line and the refuted claim another. Otherwise a later reader who meets the claim somewhere else will take it for news.

**Voice and doubt are kept apart.** Every line says whose word it is, ✅ or 📣. A line may also be marked doubtful (⚠) or uncertain (❓). A journal can be quite sure of something it only heard, and an eyewitness can be unsure, so one mark can't do both jobs. A line that depends on another author names that author.

**Readers don't use what they know.** An AI reader has read a great deal about these people already, and will recognise a surname and fill in the rest. It may do so only from the lists it was given for that source. If they don't settle who is meant, the reader leaves the surname bare and puts its suggestion in its report.

**The notes themselves are never edited.** Every correction goes into a separate file for that source, and a program applies the corrections each time the file of facts is built. So a source can be built again from the start without losing anything. A correction that no longer finds the line it was meant for stops the work until somebody has looked at it. We insist on this because a correction that silently does nothing looks exactly like one that worked.

### Special cases: who and what

- **The members of the Delegation of 1907** aren't left out as a group. Baudouin de Courtenay, for one, was an Esperantist from 1904 or 1905.
- **Followers of Occidental** aren't followed as such. Idists of the Interhelpo cooperative are.
- **After our main period** (1914 for Esperanto, 1931 for Ido), facts about people we follow are still recorded, but we don't claim to have them all.
- **A meeting** is an exchange between people. If somebody only heard a speech, or heard of a person, the line says what they did and isn't called a meeting.
- **An office without a date** stays undated. A date given with an office is a moment within it, not its beginning.
- **An intended act** has the kind of the act, marked as planned: `{fondo: Esperanta Hejmo, planita}`.
- **If no kind fits,** the kind is `alia` (other), and the reader suggests one.
- **If it isn't clear whether a mention is a fact** or only a name in a list, it is recorded.
- **People inside the kind field** are in capitals and carry the same qualifier as at the head of a line: `{renkonto: POSTNIKOV (Fjodor)}`. In a meeting, a quarrel or an agreement they stand in alphabetical order.
- **A short quotation** of fewer than six words is allowed if the text itself is short and the words occur only once in it, or if the line of the text is given.
- **What a source doesn't say** is never a line. The one exception is a record that was read whole, such as a census page: «not on this page» is then a statement about the record, and is labelled `metafakto`.

### Special cases: is the source independent?

Every statement that a source passes on carries a label saying how close the source was to the event. For large sources the label is set by rule:

| Source | Independent (`sendependa`) | No source given (`sen fontindiko`) |
|---|---|---|
| A journal of the time | reports from the issue's own time | later issues looking back |
| A book | the author's own judgements and interpretations, and events within two years of the book | everything else |
| A modern magazine looking back | the author's own judgements and interpretations, and facts from within two years of the issue | the other facts |
| A text without a date | as for a book, if its name gives a year; otherwise judgements only | everything else |

**Somebody's own memories are always independent**, however long afterwards they were written: memoirs, interviews, a participant's account. This holds from the author's fifteenth year, and only for passages in the author's own voice. If those can't be cleanly separated from the rest, as in a journalist's report full of quotations, the general rule applies to the whole text.

**A book that looks back isn't a journal of its time.** The program that sets these labels has one rule for each (`--issue-rule` and `--looking-back`). Under the first, a line dated by the issue counts as independent, as if the source had been there. We had used it for six modern biographies, and 35 of 360 lines came out with the wrong label.

```
python3 tools/dowse-6b-mend.py SOURCE@TAG --looking-back SOURCE --write
```

## Whose name is it?

The hardest part of the dress is deciding which person a printed name belongs to. A yearbook prints «H. Lehner, Bern». We have a profile for a Lehner. Is it the same man?

At first a program joined such entries by surname and town. That was too generous. The Lehner we knew was Walter, a schoolteacher in Basel. The program had given him an initial H. from yearbook entries it had joined to him earlier, and it then took that initial as proof that the next «H. Lehner» was him as well.

The mistake fed itself. From this comes the rule that matters most here: **a join made by a program is never evidence for another join.** Only independent lines count, meaning lines that a reader took from running text.

The other rules follow from cases that went wrong:

| What is printed | What we do |
|---|---|
| An initial that doesn't fit the person we know | No join, even if the town is the same. It is somebody else until a text shows otherwise. |
| Two spellings of one forename (Karl and Carl, Josefo and Giuseppe) | The join stands. |
| Two different forenames with the same first letter (Rose and René, Jules and Jean) | No join. The entry is held for a decision. A short form, or a spelling one letter apart, still agrees. |
| A forename or an initial, but we know no forename for the person | The join stands, marked as resting on the town. If entries with different initials would all join the same person, none of them does. |
| No initial, and one person of that name in the town | The join stands, marked as resting on the town. |
| No initial, and two or more such people | The entry is held. |
| A title («Fr.», «D-ro», «S-ino») | Never read as an initial. |
| A particle («van den Hout») | The surname is Hout, never Den. |
| Half of a double surname («H. J. Howard» for Howard Hulme) | No join, unless the last part of the surname is printed too. |
| The same street and number in the same town | Decides between two people of one name, unless both are known at that address. It can't overrule a forename that disagrees. |
| The same profession | Decides only if it names an institution or a rank. «Teacher», «doctor» and «merchant» never do on their own. |

«Held» means that the entry is kept, with a question mark, and joined to nobody. This is the normal outcome when the evidence is thin. A missing join can be added later. A wrong one puts one person's acts into another's life, and is hard to see once it's there.

### Special cases: names and towns

**Initials**

- An initial that fits another bearer of the name, but nobody in this town: held. The exception is a person who accounts for at least half of the profile's own mentions. They stay joined.
- Two initials that can stand for one sound (C and K, V and W, I and J) agree only between spellings of one name, never between languages. «G.» isn't Giovanni for a John.
- Several initials that all agree, together with the same town in an independent line, are enough for a join. A single one is enough only if nobody else of that surname in the town has a forename with the same letter.
- An abbreviation of two letters fits a forename only if it begins with the first letter and contains the second one after it: «Wm.» is William, «Ap.» isn't Adolf. «Fr.», «Br.» and «Sr.» may be titles, so if they don't fit, the entry is held and not rejected.
- An initial that a profile has only from earlier joins isn't an initial of that person.

**Forenames**

- Two forenames written out agree only as forms of one name, as a short form, or if they are one letter apart through a misreading. *Josĉ* and *Renĉ* are misreadings of José and René.
- A full forename and the same town in an independent line are enough for a join, even if that line stands alone. With the same address or trade instead of the town, a person decides. The forename alone is never enough: there are too many people called Luis Garcia, Francis Smith and Erik Andersson.
- A profile whose heading has a forename in brackets, such as ZAMENHOF (KLARA), takes no entry with a different forename or initial.

**A surname in the town without a forename.** «Dr Blake» was president of the group in Ventnor in 1907, and Victor Blake in 1908. Such entries are joined if all of the following hold: the office is the same in the same group, or the profession is the same in the same town; they are at most five years apart; and nothing disagrees, neither a forename nor the sex. For a profession alone, nobody else of that name may be known in the town. So far we use this rule in one series of yearbooks only, because there the program knows what office each person held.

**Surnames**

- If a double surname appears with only its first part, but with the same full forename and the same town, a person decides. Ventura Reyes in Toledo is Reyes Prosper.
- If a printed name matches one heading exactly, a similar heading is no rival. If it contains a longer heading whole, the longer one wins.
- Someone whose surname really is Den or Van takes only entries that have no other surname after that word.

**Addresses.** The same street without a number on one side also counts. An address helps only with entries that are held. If the forename differs, a person decides: Thomas Walls and Miss Walls lived at one address in Bedford.

### The letter M

«M.» deserves a warning of its own, because the right answer depends on the book. In the list of those who attended the 1905 congress in Boulogne, 74% of the single initials are an M. There it nearly always stands for *monsieur*, so we don't count it as an initial. In the large yearbooks it is only between 4.5% and 6.4% of the single initials, and there we do count it. If nobody of that surname in the town has a forename beginning with M, the entry is held, because it could still be a *monsieur*. We found this only by counting; no general rule about French would have given it.

### What we tried and had to correct

- **Counting too many people.** To protect against wrong joins, the program looked for a second person of the same name in the town. It took «Junulino» (young woman), «Peru» and «Bankhaus» for forenames, and so found people who never existed. In one yearbook series that cost 391 joins. Now a second person counts only if a known forename is written out in full, or if two independent documents give the same initial.
- **Trusting initials without a town.** Of the joins already published, 8,335 rest on initials alone, and 6,622 of those on a single letter. New joins of that kind are no longer made. The old ones stay until they have been counted by source and a sample has been read.

## The exact form of a line

The tools read the lines, so the form is strict. The example above looks like this in the file:

```
- $$$ MORIN $$$ (Anselmo) **1904-02** · {fondo: Meksika Societo Esperantista} · A. Morin fondis en Veracruz la Meksikan Societon Esperantistan · Messico — A Vera-Cruz, il sig. A. Morin ha · item-1324, PDF 6 (prese 6), l. 573 · [G] · 📣 (sen fontindiko; ⟦la dato de la numero⟧)
```

The fields are separated by « · »:

| Field | Form |
|---|---|
| Person | `$$$ NAME $$$`, then a qualifier in brackets if several people share the name |
| Date | in bold, in one of the forms listed under «Dates» below |
| Kind | `{kind: object}`; a second kind after `; +`; other people who did the same thing after `kun:`, joined by `kaj` |
| Fact | one sentence in Esperanto |
| Evidence | the source's own words |
| Place | `item, PDF N (prese M), l. K` for a scan, `item, ¶ N` for a text without pages. `prese` is the printed page number. |
| Themes | codes in square brackets |
| Voice | ✅ or 📣, then ⚠ or ❓ if needed, then labels in brackets |

The labels say where a statement comes from: `sendependa` (independent), `derivita ↤ …` (taken from the author named), `sen fontindiko` (no source given), `refutas: …` (refutes a claim). Anything we add ourselves stands in double brackets, ⟦…⟧, so our words are never mistaken for the source's.

There is one file for each source, `profiles/by-source/<source>-dowse.md`, headed `facts-format: 4`. The settings for the source, including every correction, are in `dowse/<source>/facts-config.json`. Decisions made by a person are in `dowse/<source>/DECISIONS.tsv`. Each decision is tied to a place and a phrase in the source, so it can be applied again after a new reading.

### Special cases: places in a source

- **Pages without a number** are described in one of five ways: outer cover, inner cover, inner back cover, back cover, or «without a number».
- **A text without pages** is cited by paragraph (`¶ N`), counted in a numbered copy made once and kept. A saved web page is cited by line.
- **Several copies of one work** are all cited, separated by a semicolon, with the work itself first.
- **A search through a whole run of journals** that found nothing, or that only counted, names the journals and the years instead of a page: `sweep: … 1917–1923`.
- **Files made by hand,** for finds outside the systematic reading, have the same form. As long as their sources aren't in our table of items, they are headed `facts-kinds: 4`, and are checked less strictly. They are never overwritten by a new reading.

## Dates

A date has to sort correctly and still say no more than the source does. There are seventeen permitted forms. The main ones are:

| Form | Meaning |
|---|---|
| `1904-02-13`, `1904-02`, `1904` | the day, the month or the year |
| `de 1911 ĝis 1912` | something that lasted from one to the other |
| `inter 1911 kaj 1912` | something that happened once, between the two |
| `antaŭ X`, `post X` | before X, after X |
| `dum aŭ antaŭ X`, `dum aŭ post X` | in or before X, in or after X |
| `ĉirkaŭ 1908` | about 1908 |
| `[ĝenerala]` | a standing state, not an act |
| `[sen dato]` | an act the source doesn't date |

The difference between *de … ĝis* and *inter … kaj* is easy to miss. «1911–1912» after an office means that it was held for two years. After a birth it means that we don't know which year it was. The program chooses by the kind of event, and leaves unclear kinds to a reader.

**Dates that depend on something else.** Journals write «last month», «on the 3rd» or «during the congress in Cambridge». Readers copy the words as they stand. The program then works out the date from the date of the issue or from a calendar of events, and keeps the original words in a note. «Lately» and «a few days ago» are not worked out. A reprinted letter may be months older than the issue it appears in, so those go to a reader.

**Dates by the issue.** When a journal reports a state of affairs without dating it, the line takes the date of the issue, and a note says so. An entry in an annual index is different: it takes the date of the issue that holds the page it points to, not the date of the index.

**The Russian calendar.** A single date in a document written in the Russian Empire before February 1918 may be taken as old style, and is marked `m.s.`, even if the document doesn't mention it. If both dates are printed, the new one is used and the old one is kept in a note.

**Misprints.** If a year is contradicted by the text around it, it is corrected from that text, and a note gives what was printed. A paragraph may, for example, date a journal to 1989 and then say «as early as 1889».

To list the dates that still have no permitted form, and to test the conversion of relative dates:

```
python3 tools/harvest-facts.py --check --dates-outside FILE
python3 tools/harvest-facts.py --test-relative
```

### Special cases: dates

- **Double issues.** «February–March 1916» becomes *inter … kaj …*. A range of days, «9–14 August», is a range and not a double date.
- **Seasons** become their months in the northern hemisphere, with the season in a note: spring is March to May, winter December to February.
- **Dates in words** become figures, with an ordinal as well («the 19th of October 1900»), and also after *ĝis*, *post*, *antaŭ* and *ekde*. In «from A to B», A takes its year from B if it has none of its own. A file built earlier gets this the next time it is built.
- **«About»** goes with a single year worked out from a round number: «a hundred years ago», written in 2008, is `ĉirkaŭ 1908`. It never goes with a range. «About 1933 or 1934» is simply between the two.
- **A congress without a number of its own,** such as «during the Third Congress», may belong to any of several series, so a reader decides.
- **A book about a congress** often appears months later. A day and month in it may belong to either year. For such books the dates of both are given to the reader beforehand.
- **An index entry** takes the date of the issue it points to only if it is about a published work, gives an explicit page number, and that page is in an earlier issue of the same volume. Lists of errata also point to earlier pages, but keep their own date.
- **A judgement that quotes another author's year** doesn't automatically take that year. We tried this, and in 12 of 40 cases the year belonged to something else, usually a later book in which the words were quoted. It is now decided line by line.
- **A guess is never shown as a date.** If a line has to stay undated, the profile may show a guess beside it, marked as one. Where even the guess would mislead, the line is entered in a list and gets none.

## Plans

Movements announce a great deal that never happens. A planned event is dated by the day it was planned for, with the mark ☞ after the date (`1914-08-05☞`), so it can never be confused with something that took place. The date of the announcement goes in a note.

The profile shows a plan twice: once at the announcement, and once at the planned day with what became of it:

- **carried out**, if another item reports the event with a date that fits;
- **failed**, if a source says so, or the calendar shows that the congress in question was never held;
- **postponed**;
- **the event took place**, if the congress was held but nothing shows that this person was there;
- **not confirmed**, in all other cases.

Finding out whether a plan was carried out proved difficult, because the report often uses other words than the announcement. We built a search for this. In three blind samples it was right 13, 23 and 23 times, and wrong 27, 15 and 15 times, so we didn't switch it on. We then let it answer in two grades, *carried out* and *possibly carried out*. In a new sample of the stronger grade it was right 27 times and wrong 8, with 5 that could go either way. That version is in use.

Two smaller rules came out of the same work. Giving a talk after which a group was founded isn't founding the group. And a wish that a group should exist is recorded as a plan.

### Special cases: plans and foundings

- **No mark** is set if the source says that the plan was given up, postponed or refused. The date is then the date of that decision.
- **No mark** is set on a date with *before* or *until*, either.
- **If only the announcement has a date,** the plan is dated «in or after» it.
- **«In vain»** in the sentence marks a plan that failed.
- **Founding through others.** «Through the efforts of», the proposal to found a group, or the money for it, do count as founding. The mere fact that somebody's address is given as the group's doesn't.
- **A plan reported once** stays one line in the file of facts. Only the profile shows it twice, and it is counted once.

## What the program does to a readers' line

Readers should spend their effort on reading, so they write as little as possible: for the place, only the printed page and the line of the text they were given. A program, `dowse-facts-assemble.py`, builds the rest.

1. **It completes the place.** From the line number it finds the item and the page of the scan. It then checks that the quotation really begins on that line. If it begins on another, the number is corrected and the change noted. If it can't be found, or is found in several places, that is noted too.
2. **It repairs the form.** Dates in words become dates in figures, missing fields are put back, and marks that were spread over several fields are brought together. A line that is already in form is left alone.
3. **It checks the printed page numbers.** Two different printed numbers on one scanned page, or a number out of step with its neighbours, usually mean a misread page number.
4. **It applies the corrections and decisions** recorded for that source.

The same checks run when a reader's notes are filed, so a fault is found while the reader is still at hand:

```
python3 tools/file-return.py --lines RETURN …
python3 tools/file-return.py --show --lines RETURN …
```

`--show` prints only the lines whose quotation had to be moved or wasn't found.

### Keeping our notes when a source is built again

A source may be built many times, and sometimes its pages are read again from the start. Our own notes on its lines have to survive that. They are kept in a register, and the program puts each one back in this order:

1. on the line with the same person, kind, fact, quotation and place;
2. if there is none, by the type of note: a correction, for instance, goes to the line whose quotation overlaps the old one;
3. if that fails too, on the line about the same person on the same page that shares the most words.

Notes that find no line are listed each time. The line number helps as well, but only where the text hasn't moved. We tried four ways of using it. Taking the nearest line first was wrong 11 times and right once. The form we kept changes ten notes out of about 9,000, of which nine are right and one could go either way. We also considered giving every line a permanent number. We dropped the idea, because a new reading would have to hand the numbers on by this same matching.

To compare a rebuilt file with the last saved one, and list every note lost or gained:

```
python3 tools/dowse-facts-assemble.py SOURCE --note-moves
```

### Special cases: corrections and notes

- **A correction names the reader's return** it was written for, and applies only there.
- **It must be written in the full form,** as the line stands in the finished file, not in the reader's short form. In the short form it matches nothing.
- **If the line number or the date has changed since,** the correction still finds its line. The program sets both aside when it looks, and takes over the line's own.
- **If a correction changes a word** by which a decision recognises the line, the decision has to be changed with it. Otherwise it silently stops applying.
- **Notes the program writes itself,** such as «date of the issue», are written afresh each time and are not kept in the register.
- **A line that would fall out** of an existing file because it no longer passes the check stops the build, and is named.
- **A file changed by anything but its settings** can't be built again without losing the change. The line numbers in 46 of our files had been brought up to date by a separate program, and about 56,000 lines would have gone back to the old ones. Each such line is now recorded in the settings, and the program refuses to build a file that isn't covered in this way.
- **A line written out in full as a correction** is frozen. If the date of its issue is found later, that line doesn't get it by itself.
- **A copy of a text that is withdrawn** in favour of a better one: the quotations are looked up on the same pages of the better copy, and the places changed.

## What the harvest does with the lines

The harvest reads every file of facts and writes one profile for each person. Some of its work is about avoiding double counting, and some about not losing anything.

- **Copies.** A meeting between two people is written once, under the first. The harvest copies it to the other and marks it as a copy, ⟦kopio el NAME⟧. Nobody gets a profile from copies alone: a person who is only ever mentioned in other people's lines has none.
- **Families.** A fact about «the Lemaire family» goes to every member we know of. The family has a profile of its own for context, which is never published.
- **People named only in passing.** If a sentence mentions someone the line doesn't list as taking part, the harvest reports it. We don't add such people automatically, because most of the apparent names turn out to be ordinary words.
- **The same fact twice in one source.** Two lines about one person, from the same place and of the same kind, that share at least 80% of their content words are listed as a pair. A reader decides whether they are one fact or two.
- **Two copies of one text.** If we hold a letter in two editions, both lines stay in the files, but the profile shows them as one, with both places.
- **Hostile witnesses.** After the split of 1907 and 1908, an Ido journal writing about an Esperantist, or the reverse, is not a neutral source. The harvest marks such lines by working out which side the source was on at the time, and which side the person was on. Readers are never asked to judge this. For a journal that changed sides, the change counts from the issue in which it declared itself, not from the first signs, nor from the formal break that came later.
- **Letters misread by the scanner.** A program expecting Esperanto will read *é* as *ĉ* and *ñ* as *ŭ*. BRÉON became BRĈON, and OSMEÑA became OSMEĤA. An Esperanto letter in a foreign name is therefore taken as a misreading, not as the writer's own Esperanto spelling, unless the page image or another copy shows it.

To find names misread in this way after a harvest:

```
python3 tools/accent-readings.py
```

### Special cases: the harvest

- **Organisations** never receive copies. They are kept in a list of their own.
- **A family** is named after its head if the sources name one («the household of Markus Zamenhof»), and otherwise after the member they connect it with. It is one generation living together, not a line of descent.
- **Two texts of one work.** Two lines count as the same only if they are of the same kind, share 80% of their content words, and differ in no number except a year.
- **A page scanned twice.** The second scan is withdrawn. A line taken from it is dropped only if the same person has the same fact on the first one.
- **Hostile witnesses.** The mark is set only if the source was written in 1939 or earlier, its year is known, and the person's change of side is dated. Texts in Occidental, Novial and Latino sine flexione count as hostile to both sides. *La Belga Sonorilo* counts as Ido from no. 90 of July 1908, and *L'Espérantiste* from its issue of May 1908.
- **Misread accents.** The usual cases are ê, é, è and ë read as ĉ, and ñ, ń and ö read as ŭ. Slavic names in -ĉ are left alone, because there the letter is often right.

### Which spelling is the main one?

Everyone has one main form, under which all the others are filed.

- **The *Enciklopedio de Esperanto*** decides, even over the spelling now usual in the person's own country. If it has no entry for the person, the form in its running text counts.
- **Russians without an entry** are written with -SKIJ, and Poles and Bulgarians with -SKI. Forenames, patronymics and places show which is which. If they don't, the more frequent form is used. Better evidence about one person, such as their own signature, always overrides this.
- **Germans, Hungarians, Swedes and Czechs** keep their own spelling.
- **The quotation** always keeps what was printed, and a biography lists the other forms.

### People who share a surname

Some lines can't be given to one bearer of a surname. They are collected in a file of their own, and a program proposes an owner for each by weighing what is already known: where each candidate lived and when, their office and profession, and the years in which they were active. The same town within three years counts strongly. A date more than five years outside a person's known activity counts against them. A forename in the line itself always decides.

```
python3 tools/harvest-facts.py --propose-bearers SURNAME
```

The program only proposes. For three surnames we tested its clear proposals blind, 40 at a time, before accepting them. If a surname fails that test, its lines go to a reader.

**Special cases:**

- A forename or initial before the surname identifies somebody only if it is the first one. «A. F. Postnikov» names an A., not an F.
- A title identifies a person only if one bearer alone had it. A single initial or a bare title never decides.
- In a line about a woman, or one that names another man of the same surname, nothing is assigned automatically.
- Lines whose qualifier says «unidentified», or that a person has already decided, are left as they are.

## Our own judgements

We have written notes and analyses of our own along the way, and they go through the same process as everyone else's. A line taken from one of them cites the source that the note relied on, not the note. Our opinion stands only in double brackets, marked as ours. If there is no source behind it, it is recorded as a ruling and not as a fact. When we change our minds, the new line names the one it replaces.

This is stricter than it sounds. Without it, our own guesses would come back to us a month later looking like evidence.

## The steps

The steps are numbered from 7, because steps 1 to 6 belong to the dowse. In the commands, `SOURCE` is the short name of a source and `TAG` is the name of one round of reading, usually its date.

| Step | What happens | Done by |
|---|---|---|
| 7 | The file of facts is built | program |
| 8 | A new reading is compared with the old one | program |
| 9 | Check, then harvest | program |
| 9c | The same fact written twice is found | program, then a reader |
| 10 | Lines the new reading lost are brought back | reader |
| 10c | Undated lines are dated | reader |
| 10d | Later mentions of a death are recognised | program |
| 10e | Misread names are repaired | program, then a reader |
| 10f | Initials are resolved | reader, then a person |
| 10g | The author of each judgement in a journal is found | reader |
| 11 | The accuracy of the readers is measured | reader |
| 12 | Repairs, and the result is saved | program |

Steps 8 and 10 are needed only if the source has been read before.

One command runs the filing of the readers' notes, the build, the comparison, the check and the harvest. It stops at the first step that fails, and can be resumed there:

```
python3 tools/dowse-facts-assemble.py SOURCE --after-readers TAG
python3 tools/dowse-facts-assemble.py SOURCE --after-readers TAG --from 7b
```

**Never run a source that has already been built from the start again under the same tag.** Our own notes and the repaired quotations would be added a second time.

### Step 7: build the file of facts

If the source has been built before, our own notes are first collected from the old file. Then corrections that no longer apply are set aside, quotations that are too short are lengthened, and the file is built: first as a trial that writes nothing, then for real.

```
python3 tools/dowse-facts-assemble.py SOURCE --interventions HEAD
python3 tools/dowse-facts-assemble.py SOURCE --prune-fixes TAG
python3 tools/dowse-anchor-extend.py SOURCE --dry-run
python3 tools/dowse-anchor-extend.py SOURCE
python3 tools/dowse-facts-assemble.py SOURCE --dry-run
python3 tools/dowse-facts-assemble.py SOURCE --replace
```

To correct a single line, never edit the file. Record the correction, and build again:

```
python3 tools/replace-line.py SOURCE RETURN --match TEXT --sub OLD NEW --note WHY --write
```

**Where a program may look for a word.** Many rules are set off by a word: *planned* sets a mark, *new* another. Such a word counts only in the field it belongs to, never inside the quotation. We learned this from a scan in which the name SEMENOVA had been read as «SEmE-NOVA», and the program took the second half for its mark for something new.

**A correction belongs to one line.** Yearbooks repeat themselves word for word, year after year: «X lives in Y». A correction that was recognised only by the opening of the sentence was once applied to every year. Corrections are now tied to the statement, the quotation and the page together.

**Special cases:**

- **Directories read by a program.** Where no reader was involved, steps 8 and 10 are left out. The program's new reading is itself the correction, and old lines that it no longer produces aren't brought back.
- **The first reading of a source.** There is nothing to compare, and no settings yet. The command writes them from the instructions given to the readers. Corrections known beforehand can go in with `--first-config TAG`.
- **A name at the head of a line** never ends in punctuation, except for the full stop of an initial.
- **A surname followed by initials** («GOLDBERG, M.») becomes a surname with a qualifier, but only if there is a comma. Without one, the first word could just as well be a forename.

### Step 8: what did the new reading lose?

A second reading finds new facts and misses old ones. The comparison lists the old lines that the new reading doesn't have. A line counts as found again only if its date is no less precise and all the people in it are still there.

```
python3 tools/dowse-compare-runs.py SOURCE --old HEAD --show 200
python3 tools/dowse-compare-runs.py SOURCE --old HEAD --write-restore
```

**Counting lines is not a check.** One source had more lines after its second reading than before, and had still lost 189 of its 466 mentions of a person on a page. So we compare who is on each page, before and after. If anyone has disappeared, the new version isn't filed until that is explained:

```
python3 tools/supersede-check.py FACTS-FILE --rev HEAD --write REPORT
```

If two readings of one text turn out to complement each other, we keep both. That happened with the *Enciklopedio de Esperanto* of 1933. On the pages both had read, only 640 of the first reading's 5,117 lines shared even a quotation with the second, and most of those were different facts taken from the same sentence.

**Special cases:**

- **A name read differently isn't a loss.** Before a line is counted as lost, look for the same fact under a similar name on the same page.
- **Two readings kept side by side** share few exact places, because their readers were given different extracts. The usual search for doubles then misses most of them. A wider search takes all pairs with the same person, page and kind, four words of the quotation in common, and half of the content words of the sentence:

```
python3 tools/harvest-facts.py --dedupe-brief SOURCE TAG --anchor-pairs
```

### Step 9: check, then harvest

The check reads every file and writes nothing. It looks at the form of each line, the dates and the kinds, and whether each quotation is on its page. The harvest runs only when the check finds no errors. It rebuilds every profile, so two harvests must never run at once, and it pays to wait until several sources are ready.

```
python3 tools/harvest-facts.py --check
python3 tools/harvest-facts.py
```

After each harvest there is a list of facts that were in the profiles before and are there no longer (`profiles/build/MISSING-FACTS-LATEST.md`). Every item is either explained or brought back. The list stays open until that is done.

For several sources at once, build each one up to 8c, side by side. Then harvest once, from one of them, and carry on with the others:

```
python3 tools/dowse-facts-assemble.py SOURCE --after-readers TAG --until 8c
python3 tools/dowse-facts-assemble.py ONE-SOURCE --after-readers TAG --from 9a
python3 tools/dowse-facts-assemble.py OTHER-SOURCE --after-readers TAG --from 9c
```

A larger tool does all of this for a group of sources. It stops wherever a reader or a person is needed, and remembers where it was:

```
python3 tools/harvest-chain.py start NAME TAG SOURCE …
python3 tools/harvest-chain.py next NAME --run RUN-ID
python3 tools/harvest-chain.py status
```

**The same fact written twice (9c).** The harvest lists pairs of lines that look alike. A reader sees both in full and answers *one fact*, *two facts* or *uncertain*. If it is one fact, the better line stays. If the other had the more precise date, that is carried over. Only the uncertain pairs go to a person.

```
python3 tools/harvest-facts.py --dedupe-brief SOURCE TAG
python3 tools/harvest-facts.py --dedupe-rows SOURCE TAG
python3 tools/harvest-facts.py --dedupe-accept TAG "WHO DECIDED" --source SOURCE
```

**Two spellings of one person.** After each harvest, all names are compared with each other for spellings one letter apart. The list of candidates shows the evidence for and against: forenames, years, and acts the two have in common. Lines forty years apart, or one line that names both, speak against. The program only proposes. Each decision is written down, so the question is never asked twice.

```
python3 tools/name-fold-candidates.py --write
python3 tools/fold-rule.py NAME same --to OTHER-NAME --why WHY --write
python3 tools/fold-rule.py NAME two --why WHY --write
```

**Special cases:**

- **Too many pairs for one reader.** A list of more than about 90,000 characters is divided by pairs, and the answers are put together again:

```
python3 tools/dedupe-brief-split.py SOURCE TAG --write
```

- **A name that covers several people.** If only the lines with one particular forename belong to somebody else, only those are moved. Lines without a forename are listed.
- **A chain of misreadings.** If BUSUTILL leads to BUSUTIL, and that to BUSUTTIL, all of them are filed under the last one in one act (`--chain`), unless the last one is itself an impossible form.
- **Endings in LL, LI, IL or II** are first taken for a Roman numeral. A forename with a surname of one letter is treated like initials, never joined to another such name.

### Step 10: bring back what was lost

The lost lines are still in their old form. A reader rewrites each one in the present form without touching the quotation or the place, and without adding or removing a fact. If the new reading already has the fact, or the line can't be saved even with the page at hand, it is dropped.

```
python3 tools/dowse-align-prep.py TAG SOURCE
python3 tools/dowse-align-apply.py TAG SOURCE
```

The comparison in step 8 is generous, so a fact that was found again only in part can slip through. After the next harvest, the list of missing facts is worked through once more:

```
python3 tools/dowse-compare-runs.py SOURCE --missing TAG
python3 tools/dowse-compare-runs.py SOURCE --restore-missing TAG
```

### Step 10c: the undated lines

Many lines have no date, although the sentence they come from gives one, or half of one. The check collects them. A reader looks at each and gives a date, confirms that there is none, or asks to see the page. In the last case, a second reader gets the page and the pages around it.

```
python3 tools/harvest-facts.py --check --quiet --undated LIST
python3 tools/dowse-undated.py prep SOURCE TAG --list LIST
python3 tools/dowse-undated.py apply SOURCE TAG
python3 tools/dowse-undated.py apply SOURCE TAG --write
python3 tools/dowse-undated.py prep SOURCE TAGp --page --list LIST
```

Without `--write`, `apply` only shows the proposed dates. A person reads them before they are written. Don't run it twice with `--write`: it would record everything twice.

- **Simple arithmetic is done by a program.** If a newspaper cutting has a full date, «yesterday» is the day before, and a weekday without a date is the last such day before it. One collection of cuttings had 1,592 undated lines, and 1,579 of them were of this sort. We had first allowed two days for «yesterday», because evening papers often carry the next day's date. We gave that up in favour of one plain rule.
- **«Last winter» is treated with caution.** Written in February it can mean the winter just ending or the one before, so the date covers both.
- **What remains is dated by the issue.** In a journal, an act that is still undated took place during or before the month of the issue, and the line says that this was inferred. Character, origin, health and childhood stay undated.

```
python3 tools/dowse-relative-dates.py SOURCE TAG --write
```

**Special cases:**

- **«The past Thursday»** is worked out only if a morning paper and an evening paper dated a day ahead would give the same day. Otherwise it goes to a reader.
- **A day and month without a year** take the year nearest to the date of the cutting. If a weekday is given as well, it has to agree.
- **«Recently», «a few days ago»** in a dated cutting become «in or before» its date.
- **The mark for a plan** stays when its date is worked out. Readers convert the words. They don't judge whether the plan was carried out.
- **A computed date** («at the age of 27», «ten years later») is given with the calculation in a note.
- **A line that holds two acts** with two dates is divided into two lines.
- **A decision about a date** applies to every line that contains the words it is tied to. So it is tied to the quotation only if that singles out one line, and otherwise to the beginning or the end of the sentence. After the build, compare the number of lines changed with the number of decisions.
- **A line about the future without a plan's kind** («wrote a hymn that will appear») isn't dated by the issue, because the writing came before it and the appearance after. It is listed for a person.
- **Dating by the issue** is switched on for a source only after its undated lines have been read and the pages looked at.

### Step 10d: later mentions of a death

A list of members goes on printing a cross beside a name for years, and a memorial notice may come decades later. If a death is dated only by the issue, and the same source reports it earlier as well, the later one is a mention and not a second death. It is redated to «before» that issue. If the passage itself gives a later date, the line is only listed for a person to look at.

```
python3 tools/death-dates.py --source SOURCE --report REPORT --write
```

### Step 10e: misread names

Scanners misread names more often than ordinary words, and small capitals most of all. When a reader meets a name that isn't on the list, it writes down what it sees. Afterwards a program compares every such name with those we know.

It gives each pair a score. Typical confusions of the scanner and different ways of transliterating one name count in favour. A change in a very short name, a first letter added or lost, or a form that is a real surname in its own right count against. From a score of +1 the name is corrected automatically. Below that a reader decides.

```
python3 tools/name-ungarble.py measure FACTS-FILES --tag TAG --write
python3 tools/name-ungarble.py score FACTS-FILES --tag TAG
python3 tools/name-ungarble.py apply-scored SCORES --min 1 --tag TAG --review
python3 tools/name-ungarble.py apply-scored SCORES --min 1 --tag TAG --write
```

Three safeguards matter more than the score itself:

- **The correction can be undone.** The form as read stays in the line, ⟦nomo legita: OLD → NEW⟧. A biography marks every fact that depends on such a correction.
- **Some pairs are never joined:** a man's and a woman's form of a Slavic surname, *Sh-* and *Sch-*, *-skij* and *-ski*, and any form that is itself a real surname and was printed correctly.
- **A name that can't be explained stays visible.** It keeps its own profile, marked as a suspected misreading, and isn't counted as a person.

One weakness remains. When both spellings are misreadings, the program picks the commoner one. We now hold back any correction whose target looks like a misreading itself, but that doesn't catch every case.

**How the score is made up.** These are the weights in use:

| Feature | Points |
|---|---|
| A known transliteration | +2 |
| A cluster of letters that can't occur in a name | +2 |
| An X in the name | +2 |
| Every changed letter is a known confusion of the scanner | +1 to +2, by how common it is |
| The target has at least five times as many lines | +1 |
| Only a space is different | +1 |
| The target is on our list of people, and the name isn't | +0.5 |
| The scanner added a letter at the beginning or the end | −1 |
| The form is found in at least five sources | −1 |
| One letter changed in a name of five letters or fewer | −2 |
| Too many changes for the length of the name | −2 |
| The form is a real surname | −3 |
| The first letter is added or missing | −4 |
| A woman's form beside a man's | −4 |

Of the list and the number of lines, only one is counted, the list first. The same goes for transliteration and confusion. A pure transliteration is spared the penalties for short names and for the first letter.

**What counts as a transliteration:** V and W; final -I, -Y, -IJ and -IY; -EV, -EF and -EFF, -OV, -OF and -OFF; OU and U; a double and a single consonant; Ä and AE, Ö and OE, Ü and UE; TC and TZ; KH, H and Ĥ; PH and F. CH and H count only in Slavic and Greek names.

**Special cases:**

- **A misreading that recurs** may have a profile of its own by now. It is still measured, and a profile that rests on a single source and closely resembles a much larger one doesn't count as a known name.
- **Two possible targets** with enough points: nothing is corrected.
- **The endings -SKIJ and -SKI** are never corrected into each other here. They belong to the question of the main form.
- **A name only a list contains** counts as known only if it also stands at the head of some line. Otherwise a misreading would vouch for itself.
- **After new people have been added,** earlier corrections are measured again, because a better target may now exist:

```
python3 tools/name-ungarble.py reassess FACTS-FILES --tag TAG
```

### Step 10f: initials

Journals are full of «A. Z.» and «P. B.». The initials stay as printed. For each journal separately, because the A. Z. of 1897 need not be the A. Z. of 1910, a program lists the people they might stand for. A reader compares the lines, and a person gives one of three answers:

- **certain**: the line goes under the name;
- **likely**: the line goes under the name with a question mark, and says which initials it had;
- **undecided**: the candidates are mentioned in their profiles as possibilities, never as facts about them.

```
python3 tools/initials-candidates.py --write --reading-input
python3 tools/initials-review.py TAG --write
python3 tools/initials-apply.py TAG --write
```

In our first round, 24 proposals were accepted, all of them as *likely*. Many initials will never be resolved, and it is better to say so.

**Special cases:** candidates are proposed by the initial of the surname, by a known forename, by the same journal in neighbouring years, and by the same town. A known forename that doesn't fit rules a candidate out. So does anything else we know about how the person signed: Beauchemin isn't «P. B.», because he signed «A. P. Beauchemin».

### Step 10g: who is speaking?

«*Lingvo Internacia* called the proposal foolish.» A journal has no opinions; somebody wrote that. A judgement that is put down to a journal hides who made it, so for every journal we now look for the author of each judgement.

1. **List the articles**, with issue, pages, author and title. A full index of the journal gives certain answers. A yearly index gives only first pages, so it yields hints. In one modern journal with a good index, 7,578 of our 7,839 lines could be given an author without any reading.
2. **Collect the places to ask about**: judgements, descriptions of character, interpretations and remarks on historical writing that don't yet name anybody. Check first that the line numbers still fit, or the reader will be shown the wrong article.
3. **Let a reader look for the signature.** It gets the text around the passage, and after that only possible headings and signatures up to 320 lines further on. That keeps about 97 of every 100 signatures already known to us. The cost is about 3,000 tokens for each place.
4. **Check the answers.** A program looks for each name on the line given. Then 40 answers are compared with the full text.
5. **Put the names into their usual form.** A name that can't be made out stays out, and the judgement stays with the journal.
6. **Name the author in the biography:** a certain one outright, a likely one with *verŝajne* (probably).

```
python3 tools/authors-in-sentences.py TAG
python3 tools/authors-in-sentences.py TAG --write
```

More than half of the older pieces aren't signed at all, so «unsigned» is a good answer. We don't trust a single signature under a column of mixed notices or reviews: of 14 that we checked, about five were right. Such judgements stay with the journal. A single signature that closes the news from several towns can be trusted: all 16 that we checked were right.

The author of an article isn't the author of what it quotes. A letter printed in an article belongs to the person who wrote the letter. In the same way, a translator's signature isn't the author's.

**The commands.** Part 1 stays each journal's own work, because no two indexes are alike. One program does parts 2 to 5:

```
python3 tools/journal-authors.py pack SOURCE --tag TAG --write
python3 tools/journal-authors.py collect FOLDER --write
python3 tools/journal-authors.py check FOLDER --seed NUMBER
python3 tools/journal-authors.py forms TABLE --show
python3 tools/journal-authors.py forms TABLE --write
```

`pack` collects the places and prints what the reading would cost. It starts no reader. `collect` files the answers, `check` draws a sample to look at, and `forms` puts the names into their usual form. It leaves blank whatever it can't settle, and a list made by hand fills the gaps.

**Before any reader starts,** count for each source how many quotations really stand at the line given. A source with few of them has been matched with the wrong text. We found three of these in one batch.

**Special cases:**

- **Neighbouring passages** are asked about together.
- **If the text shows who is writing but nobody signs,** the judgement stays with the journal.
- **Initials and pen names** are recorded as such.
- **A book whose chapters are by different authors** needs no reader if its table of contents names them.
- **A signature that the check couldn't confirm** goes on one list, and a corrected answer on another. Both are kept beside the readers' answers, so nothing has to be judged twice.
- **Where the names are used.** They aren't written into the file of facts. They are looked up when the lines are prepared for the readers of the smelt.

### Step 11: how good was the reading?

There are two different questions, and each has its own test.

**Is what they wrote correct?** From each source, 40 lines are drawn at random. A program checks that the quotation is on the page, that the person is named in the passage, and that the year agrees. Then a second reader compares each line with the passage. The faults found are repaired like any others.

```
python3 tools/dowse-accuracy-prep.py SOURCE
```

**Did they miss anything?** Some parts of the source are read a second time by a reader who doesn't know the first result. Two readers always differ a little, each finding things the other missed. That is normal. It is a warning only if the difference goes one way: if the second reader writes at least a quarter more, and the first lacks at least twice as much as the second. Then more parts are read again.

```
python3 tools/dowse-recall.py parts SOURCE TAG --stage-date READING-TAG --json
python3 tools/dowse-recall.py parts-compare SOURCE TAG --stage-date READING-TAG
```

A free check runs as well. It counts the lines per thousand words at the beginning and at the end of each reader's work, because a reader that is given too much grows thin towards the end:

```
python3 tools/dowse-place-check.py SOURCE
```

We looked for something in the texts that would tell us beforehand which of them would be read thinly, and found nothing. It can be detected but not predicted. The safest precaution is to give each reader less, but that costs more: a reader with a single part costs about three times as much per part as one with six. We give three as a rule, and one only where a test has raised a warning.

**Letters and biographies are an exception.** We had read seven sources of this kind at three parts for each reader, and every one raised a warning: between 15% and 37% was missing. We read them again at one part each. That took 209 readers and 22.8 million tokens, and brought 4,683 new lines, from 14% to 43% more for each source. Of eight other sources, two journals and the Volapük texts didn't show this fault. So test letters and biographies first, and read them at one part from the start. One careful reading costs less than a hasty one and a second after it.

**When a whole source is read again,** only what the first reading lacks is added. The parts are chosen and read as in the test above, and the notes filed. Then:

```
python3 tools/dowse-second-reading.py SOURCE FIRST-TAG NEW-TAG SAMPLE-TAG SECOND-TAG
python3 tools/dowse-second-reading.py SOURCE FIRST-TAG NEW-TAG SAMPLE-TAG SECOND-TAG --write
python3 tools/dowse-6b-mend.py SOURCE@NEW-TAG --write
python3 tools/dowse-facts-assemble.py SOURCE --replace
python3 tools/harvest-facts.py --dedupe-brief SOURCE NEW-TAG --anchor-pairs
```

`NEW-TAG` names what is added, `SAMPLE-TAG` the parts read for the test, and `SECOND-TAG` the rest. The last command looks for facts that both readings have in different words, which the comparison can't see.

**Special cases:**

- **Inferred dates.** Up to ten lines whose date was inferred from the issue are added to the 40, because this is where mistakes hide most easily. The reader is asked whether the act came before the issue or during it.
- **Letters and collected works.** The passage is given together with the heading of the letter. Without it, neither the date nor the addressee can be judged.
- **Quotation not found.** The reader gets the first 2,000 words of the page instead.
- **Small samples.** A warning about a one-sided reading needs at least 50 lines from the second reader. Two parts can't settle a source. The count of missed lines is also too high as a rule, because many of them are the same fact in other words.
- **A reader who is thin throughout** isn't noticed by the count at the beginning and the end. Only the second reading shows that.

### Step 12: repair and save

The faults from step 11 are recorded as corrections, the source is built again, and every correction must have found its line. Then the file of facts is saved together with its settings.

```
python3 tools/dowse-apply-fixes.py FIX-FILE:lines:SOURCE --dry-run
python3 tools/dowse-apply-fixes.py FIX-FILE:lines:SOURCE
```

If the source was read before, save only after step 10 is finished. The comparison is made with the last saved version. Once the new one has been saved, there is nothing left to compare it with, and what was lost stays lost unnoticed. This happened to us.

**Special cases:**

- **A changed date keeps its old note.** If a line was dated by the issue and a decision gives it another date, the note «date of the issue» stays and is then wrong. In that case replace the whole line instead of only the date.
- **A program that rewrites a settings file** should first build the new text completely, and only then open the file. One of ours opened it first, failed, and left it empty.

## When some pages are read again

A better scan or a better text often changes a few pages of a source and not the rest. Then only those pages are read again. The rest of the facts stay, and find their new line numbers by themselves the next time the source is built.

1. **Merge.** The new notes are added to the old ones. On the pages read again, the new reading replaces the earlier one. Lines entered by hand stay.
2. **See what was lost.** The report distinguishes a line that has only been reworded from a person who has disappeared from the page. Only the second kind needs work.
3. **Run the later steps on the new lines only.** The accuracy of the readers is measured only if there are at least 300 new lines.

```
python3 tools/redowse-pages.py merge PAGES-TABLE TAG --write
python3 tools/redowse-pages.py lost TAG --write
python3 tools/dowse-undated.py rekey SOURCE --write
python3 tools/dowse-undated.py prep SOURCE TAG --redowsed READING-TAG
python3 tools/dowse-accuracy-prep.py SOURCE --redowsed READING-TAG
```

If the page was only searched for particular people, and not read whole, use `merge` with `--add-only`. Otherwise the extracts would replace the full reading.

**Special cases:**

- **Reading for new people only.** If the pages were read again completely, but for a list of people that was too short the first time, the new reading replaces the old only on the pages that its readers were actually given.
- **Extracts** have no pages of their own to compare. Their accuracy is measured on the lines they produced, and the undated lines of the whole source are gone through.
- **Doubles** are looked for only among pairs with at least one line on a page that was read again (`--dedupe-brief SOURCE TAG --redowsed READING-TAG`).
- **The old text** may be deleted only after the new facts have been saved.

## Facts from before the present form

Our first facts, from September 2026, had no kinds. Where the same page has been read since, the old line is left out if the new reading has the same person on that page. If it doesn't, the old line is kept and listed, which also shows us what the new reading missed. The rest are brought to the present form: a program finds the quotation in the present text, and a reader adds the kind and rewrites the sentence.

```
python3 tools/old-format-supersede.py --write --tag TAG
```

Anyone starting afresh won't need this. But it is a reason to settle the form of a line before the first large reading: we changed ours afterwards, and had to go back over everything already written.

## What comes next

The dress ends with the harvest and its checks. Bringing together what several sources say about the same act, and marking where they disagree, is the work of the sinter. Writing the biographies is the work of the smelt. The line of facts is the only thing they share with the dress. That is why its form is so strict.
