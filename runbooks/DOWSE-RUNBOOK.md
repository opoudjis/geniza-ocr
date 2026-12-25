# The dowse: finding people in print

*Made from the project's working runbook as it stood on 25 December 2026. It replaces the edition of 8 December, which stays beside it. The commands are run from the root of the repository.*

*Published in release v1.10 of `geniza-ocr`. This undated file is always a copy of the newest dated one beside it. Every program it names is in `tools/`.*

## What this describes

We want to know what the printed sources say about the early Esperantists and Idists. We look for everyone in the movement whose name we know, tens of thousands of names in all, and write biographies of some 160 people. The sources come to about 62 million words: journals, yearbooks, address books, letters, congress reports, later histories. Nobody can read all of that for every person. The dowse is how we find the places that matter, and have them read.

It has two halves:

1. **Search.** A program looks for every person, in every form of their name, in every text.
2. **Reading.** AI readers go through the pages where somebody was found, and write down each fact about each person as one line.

It answers two questions: where is each person mentioned, and what may be said about the texts in which they were *not* found? The second is harder than it looks.

After the dowse comes the dress, which turns the readers' notes into checked facts. It has a runbook of its own, which also explains the form of the lines. The texts come from the cupel, which turns page images into corrected text.

## What a search can prove

**Finding somebody is evidence. Not finding them usually isn't.** A name may be missing from a text because the person wasn't mentioned, or because the scanner misread it. So a text counts as evidence of silence only if its quality has been tested, and signed off by a person, and then only for names of the kind it was tested on. We call this a signed line. Every text has one of these standings:

- **signed**: a silence means something, within the limits that were measured;
- **presence only**: whatever is found counts, but silence says nothing. This applies to poor scans, and to texts of which we hold only a part;
- **not signed**: it is searched all the same, but its silence says nothing.

**A hit is a candidate, not a fact,** until somebody has looked at the page.

**Never limit a search.** If a program stops after a certain number of hits, its result can never support the statement that somebody is mentioned nowhere.

**Don't build on other people's scans.** The text layers of archive.org, Gallica, Google Books and similar sites are neither searched nor quoted, because we don't know how good they are. (There is one exception, for very large indexes; see step 1.) If such an item matters, we take its page images and make our own text. Transcriptions typed by people, such as those of Project Gutenberg and Wikisource, are accepted.

## Before you start

### Which text, and in what order?

Not every word matters equally. A program gives each text a tier, and the sources are read in that order:

```
python3 tools/dowse-triage.py
```

| Tier | What |
|---|---|
| 1 | the first journals, and letters of the time |
| 2 | the international journals of the crisis of 1907 and 1908, and the congress records |
| 3 | the major later histories |
| 2b | the national journals of the crisis |
| 4 | other texts up to 1914 |
| 5 | texts after 1914 |
| 6 | other later literature |
| F | dictionaries: the forewords only |
| S | bibliographies and catalogues: read by a program, not by readers |

**Special cases:**

- **A new title** gets its tier from the program as a proposal. A person confirms it.
- **One journal, one tier.** A single early year goes with the years that follow it.
- **A text is done** only if readers or a program have gone through it, or a person has read it whole. That another source quotes it doesn't make it done, and neither does its being short.
- **Second copies** are kept and read where they matter. Two copies of one journal have different scanning errors, so each finds what the other lost.

### What is a primary source?

Anything written in 1914 or earlier counts as primary. For texts in Ido, Occidental, Novial, Idiom Neutral or Latino sine flexione, or by those movements about their languages, it is anything written before 1931. An anthology of early texts is primary, except for what its editor wrote. In a volume that covers several years, each page takes the year of its own issue.

Every text is searched, whatever its kind. The kind decides how much weight a silence has and how the profiles are ordered.

**Special case: two copies of one text.** A printed page is read in only one of them if both have been compared, both are of good quality, and a person has approved it. A page that a book itself repeats is read once, where it can be read better.

### When only part of a source is wanted

A file for the source (`dowse/SOURCE/scope.tsv`) names the pages to be read, with the reason.

- **Literary magazines** are read only where they deal with Esperanto itself: parody, polemic, praise of its heroes. Poems and stories are left out. If the magazine has a table of contents, a program can work this out from the headings of the pages.
- **Another movement's press.** In the Volapük journals we read the pages that mention Zamenhof, or Esperanto together with a person, or one of the people on our list, with one page on either side. A page that mentions Esperanto without any person is left out.
- **Modern journals** name somebody from our full list on nearly every page. In one, that was 84% of the pages, because its own writers are on the list too. With only the people we intend to write about, it was 23%. Only those articles are read.
- **Zamenhof** needs a rule of his own, since modern texts mention him all the time. For pages on which he is the only one of our people, a reader first decides whether the passage is about his life and work, or only uses his name: for a day, a street, a prize. No list of cue words could tell the two apart.

```
python3 tools/dowse-page-scope.py literary SOURCE --texts FILES --write
python3 tools/dowse-mention-scope.py scan SOURCE OUT.tsv
python3 tools/dowse-subject-scope.py SOURCE --scope PAGES.tsv --write
```

### Letters

In a collection of letters, «I» and «you» are different people on every page, and the editor's comments stand between them. Before reading, a program puts a line above each letter that names the sender, the recipient and the date. The facts then go under the right names. The editor's comments are treated as a report of their own.

```
python3 tools/letters-annotate.py leteroj --write
```

**Special case:** if a letter also exists as a separate text, it is read there and left out of the collection.

### Texts that didn't come from a scan

Saved web pages, typed transcriptions and our own transcriptions of documents take a short route. A program turns them into plain text that is never changed again, and a person signs the list. From then on every quotation can be found again by paragraph (`¶ N`).

```
python3 tools/born-digital-convert.py SPEC.tsv --label LABEL
```

If only one passage was transcribed, the text counts as «presence only».

## The list of names

**The search is only as good as the list.** Each person has one line, with every form in which their name may be printed:

- the form in Esperanto, and the spelling the Esperanto press used for foreign names;
- the forms in the languages of the countries they lived in;
- **always both alphabets**, Latin and Cyrillic, the latter in the old and the new spelling;
- other transliterations of the time;
- pen names, maiden names and married names.

The program ignores accents and capitals and tolerates misread letters. It can't guess a form that nobody gave it.

```
python3 tools/dowse-full-roster.py ROSTER
```

**This list isn't the register of names.** The list says what to *look for* in one search. The register says who *is* who: which names mean the same person, and whom a bare surname normally means. The search list takes forms from the register, and new forms found by a search are proposed for the register.

**Special cases:**

- **People who share a surname** each get a line, with their forenames, initials and the titles they could have:

```
Jamin | Жаменъ | Жамен || first: Joseph, Jos., J., Jozefo, Józef, Жозефъ, Ж. || titles: M.
Jamin | Жаменъ | Жамен || first: Léopold, Leopold, Leopoldo, L., Леопольдъ, Л. || titles: M., Sergent
```

- **Initials alone** can't be searched for. A word of one or two letters is found only if it matches exactly. Initials are dealt with in the dress.
- **Short surnames,** of four letters or fewer, and pen names that are ordinary words bring in a flood of false hits. Two such forms of one person go on separate lines and are judged separately.

## The search

The commands are given under «Step 1» below. The search writes down every hit before anybody judges it, and never overwrites an earlier result.

**Never search a text while it is being rebuilt.** The programs lock the texts against each other. If one of them refuses to start, wait.

### How well did it match?

| Match | What it means | How far to trust it |
|---|---|---|
| **exact** | the name, apart from accents and capitals | a strong candidate |
| **near** | one or two letters misread, or a Russian case ending | a candidate |
| **confusion** | a typical error of the scanner, such as é read as ĉ | a candidate |
| **transliteration** | Latin for Cyrillic or the reverse | weak, and floods with short names |
| **small capitals, run-together words** | | weak |
| **joined** | a word broken at the end of a line or across columns | weak on its own |

For each text, its strongest match counts:

- *Exact*, *near* and *confusion* are worth looking up.
- If only a transliteration matched, and the person has no form in that alphabet on the list, then the list is incomplete. Add the form and search again.
- If only the weakest kinds matched, it is presumably noise. One such hit in an otherwise silent text may be worth a look. Hundreds aren't.
- If nothing matched, the text is silent, with the limits described above.

### When to stop

Begin with the exact matches and add one weaker kind after the other. Go on as long as each adds a few per cent and the new forms look like the name. Stop at the first one that would drown the result in ordinary words. As a rule of thumb, surnames of five letters or fewer stop at *exact*. Don't go down the list until something turns up: with enough tolerance, something always does.

### People with the same surname

The program sorts the hits by the words next to them: a forename, an initial, a title. What remains is read in context. If a bare surname normally means one particular person, that can be laid down as a rule. But such a rule never makes the others silent: they may well be among the hits.

### Look at the page

For each kind of match, all pages up to 40 are looked up in the image, and beyond that a random sample of 40. One confirmed page is enough to say that a text mentions somebody. Anything we quote in print is always checked against the image. Typed texts don't need this.

### When the text is damaged

If a page is so badly read that a fact or a date can't be made out, **nobody guesses**. The page is put on a list, with what the text prints and why it can't be right. It is then read again from the image, and afterwards the facts are taken from the new text. Until then the line stays as it is. This holds for readers too: they report the damage and don't estimate what might have stood there.

```
python3 tools/vision-requests-collect.py --kept-tag TAG --write
python3 tools/dowse-undated.py owed --list LIST
```

## What a silence may claim

If a person wasn't found, the most we ever say is: «X was not found in our text of this item.» We never say: «The item doesn't mention X.»

- The text must be signed. In a text that is only good enough for finding things, silence says nothing.
- Every such claim names the forms that were searched for, and the forms that were set aside.
- If only part of an item is reliable, the claim holds for those pages alone.
- For a run of a journal, every issue must be signed and silent, and missing issues are named.
- Each copy of a work speaks only for its own pages.
- In our signed texts, about 19 of every 20 printed names are found. So silence is evidence, but it isn't proof.

What wasn't found is written in prose at the head of the file of facts, never as a line. The exception is a record that was read whole by a person, such as a census page.

## Address books and directories

The yearbooks and address books of the movement list tens of thousands of people. AI readers would be wasted on them. Programs read them, one for each kind of layout, and the results go through the same checks as a reader's.

**Look at the book first.** Before a program is written, somebody goes through the volume: how an entry is built, which signs are used, and what else is printed. The signs change from year to year. An asterisk in the yearbook of 1905 marks every member of a group. In that of 1906 it marks «true Esperantists».

We found seven kinds of layout:

1. numbered entries, town first;
2. numbered entries, name first;
3. lists of names under a heading for the town;
4. societies with their officers;
5. lists of delegates with a code for their role;
6. plain alphabetical lists;
7. some that are like no other.

**What becomes a line?** Only people who are already on our list. Otherwise the profiles would fill up with strangers of whom we know nothing but an address. A line gives the residence, dated by the year of the book, the occupation, and every office. The age at a given date becomes a year of birth «between … and …», marked as calculated.

The programs are `adresaro-extract.py`, `jarlibro-members.py`, `directory-extract.py`, `oficiala-jarlibro-extract.py`, `tutmonda-1912-extract.py`, `katolika-adresaro-extract.py`, `dresdeno-1908-extract.py`, `cenero-1906-extract.py`, `congress-1905-extract.py`, `ido-adresaro-extract.py` and `teka-roles-extract.py`. Each takes the results of the name search, and most can show a single page without writing anything:

```
python3 tools/oficiala-jarlibro-extract.py --hits HITS --tag TAG --show PAGE
python3 tools/oficiala-jarlibro-extract.py --hits HITS --tag TAG --write
```

### Is it the same person?

This is the hard part, and we got it wrong several times. The rules for initials and towns are in the dress runbook, under «Whose name is it?». The following came from the directories themselves.

**A yearbook can't vouch for itself.** Suppose an entry of 1925 is accepted because the profile has the same person in the same town in 1924. But the entry of 1924 was itself joined by the program, on the strength of 1923. Then one weak join supports a whole chain. This is what we found. When we tested 40 such joins, 23 were right, 10 were wrong and 7 couldn't be decided. After that, 198 people were checked by readers: 117 were right, 55 wrong and 26 undecided. Now a line from a yearbook counts as evidence only if a person or a reader has confirmed it.

**One initial isn't enough.** In a sample of 35 joins that rested on a single initial, 14 were right, 11 wrong and 10 undecided. Such a join now needs a second sign: the same trade, or the same country within 25 years. The line says which sign it was. In the next sample of 32, 28 were right and none was wrong.

**A full forename is good, but not always enough.** Of 40 joins, 29 were right and 3 wrong. The rules since then:

- If the profile shows three or more different forenames, the town, the address or the trade must agree as well.
- Part of a surname isn't a forename («J. Martins de Souza»).
- In a Spanish name, the first surname decides. José Peris López is a Peris.
- «Teacher», «merchant» and «clerk» prove nothing on their own.

**Nobody acts after their death.** For the people we write about, no entry later than their death is accepted.

**Some lists should be left alone.** In the yearbooks after 1945, most of the names that matched on the surname belonged to other people. We tried to sort them by program. In the first sample, 17 of 40 were right and 17 wrong. We tightened the rules and tried again, and 14 were right and 11 wrong. We then gave up. Those entries stay in the published tables, and are looked up one at a time when a biography is written.

**What doesn't fit is held back.** Every guard in these programs withholds an entry instead of guessing. The held entries are listed. Some are given to readers with the profile beside them, and their verdicts are applied in the next run.

**Special cases:**

- **A wife under her husband's name** («Benoit (Mrs René)») is held.
- **A lost heading.** If the heading of a town can't be read, the people under it would be put into the town before. So a line that looks like a damaged heading ends the town, and the people after it have none, unless their own address gives it.
- **An address isn't a town, and a town isn't a telephone.** «Tel Aviv» was taken for a telephone number in 23 volumes.
- **Letters of another alphabet.** One heading had been read as «ΜΟΝΑΚΟ», in Greek capitals, and so the people of Monaco were put under Valletta. Greek and Cyrillic capitals that look Latin are now read as Latin.
- **An index in the same book** is the best check. One yearbook of societies has an index of persons. It showed how many names we had read correctly, supplied forenames, and revealed lost headings.
- **Small, closed lists** are better done by hand. For 26 pages of official bodies, a general program got 11 of 40 lines wrong. A list of the towns and people on those pages, made by hand, solved it: of 30 lines checked, all 30 were right. For a few dozen pages, reading them into lists is quicker and better than rules made for thousands.
- **Two faults to look for after every run.** One is a man's title on a woman's profile, or the reverse. The other is a town that only another person of that surname is known to have lived in. We found both in a blind check, and now a program looks for them each time.
- **Several profiles with one surname.** A line from a directory must then carry the forename. Otherwise the harvest can't tell whose it is, and files it as ambiguous.

### What each kind of list taught us

We tested every program on samples of 40 entries, judged by a reader who saw only the page and the result. The figures are the share of entries that were right, from the first sample to the last.

| List | First | Last | What was hard |
|---|---|---|---|
| groups, with their officers | 84% | 90% | where one group ends and the next begins |
| boards of national and specialist societies | 69% | 89% | which society a board belongs to |
| the same, printed as a table over two pages | – | 98% | the rows had to be matched by readers |
| editors of journals | 53% | 93% | which journal an editor belongs to |
| members of the Language Committee | 77% | 88% | addresses that run over the line |
| honorary and life members, guarantors | 89% | – | several lists under similar headings |
| the committee of UEA | 85% | – | the town |
| patrons | 100% | – | nothing |
| people seeking correspondents | 81% | 100% | what they wanted to write about |

**The person was hardly ever wrong. What was wrong was what the person was attached to:** the town, the society, the journal. An entry was cut in the wrong place, and its officers were given to the one before.

**Finding where an entry begins.** At first we looked for titles. But a title can look like anything, and each repair broke something else. It worked better the other way round. The *fields* of an entry are easy to recognise: «Founded», «Board», «Address», «Subscription». They come in a fixed order. If a field appears that should have come earlier, a new entry must have begun in between. Its title is then looked for backwards from there. In a blind comparison of 27 entries that the two methods had read differently, the new one was right in 22 and the old one in 3.

**An entry with two foundings or two editors** is really two entries. Everyone after the second mark is held.

**Keep every judged entry as a test.** After each change the program is run on all entries that have been judged so far (`dirtool-fixtures.py`). This shows at once if a repair has broken something that was right.

**Use what the book says about itself.** One yearbook states that the Language Committee has 134 members, and we read 134. An alphabetical list has its order. If a line would break it, it isn't a new entry but the rest of an address.

**A table over two facing pages** can't be put together by a program. The scanner keeps the order of each page, but not the height of the rows. Seven readers matched them, for about 280,000 tokens.

**Pages the classifier missed.** We had sorted the pages by kind beforehand, and 119 of them were in none of the lists. Whole boards were missing because of that. Now a program that reads a list also looks at the pages in between, and at those just before and after.

### Special cases: towns

- **A heading** counts for the entries below it only up to a certain distance, about six lines for the officers of a group. Beyond that, the entry has no town.
- **A line that looks like a heading,** but can't be read, ends the old town and begins none.
- **A population figure** after a town isn't part of its name. A bracket that opens with a country never contains a population.
- **A note about a town** isn't a heading: sentences, addresses, a single letter.
- **What isn't a town:** a street word, a meeting hall, a café, «Platz», part of a telephone number. If the entry's own address ends in another town, the address is right.
- **Malta** has no headings at all in one yearbook. The town stands at the end of each address. The first program had put 23 people from all over the island under Rabat.
- **Mistaken countries.** If the heading of a country is lost, all its towns go to the country before. We found such blocks by asking the gazetteer whether each town exists in the country it was given: Alsace had come under Algeria, British India under Vietnam, and Holland under Spain. Each was then read on the page.
- **A society of a whole country** takes the town of its own seat, or none, never that of the entry before.
- **Two columns run together.** If too many lines on a page are too long, the whole page is held, and goes back to be cut again.

### Special cases: people and offices

- **Shops, firms and cafés** aren't people. Neither is «at the delegate's».
- **The surname comes last.** If two words are printed, the second must be the surname of the profile, or the entry is held.
- **An office printed as an occupation** («Miss Avanzini, secretary») is an office. A workplace isn't an occupation. A post box isn't a residence.
- **An office that runs into the name** («Vice-presidents: Mazen») is separated from it. An office alone isn't a name.
- **National representatives** on an international board are called that, and not members of the board.
- **A sign for membership of the Academy** beside a name gives a second line. In some years the key to the sign isn't printed; then we say so.
- **Similar lists.** In one book the guarantors are called «guarantors», in the next «life members (1913 to 1920)». We keep the heading of the book and note the difference.
- **People who offered to correspond** told what about: stamps, business, tobacco growing. We record this as an interest, but it is no evidence of a hobby. It is only what somebody put into a list.

### Everything the programs read is worth keeping

Only entries for people on our list become facts. But a yearbook read by a program is useful to others, who may be looking for somebody else. So all entries are also written to tables, whether they were matched to a person or not: list, year, page, country, town, office, society, name as printed, address, and our verdict. The yearbooks from 1920 to 1946 gave 48,689 entries, of which 21,107 were matched.

### Corrections by hand must not depend on line numbers

Some places need a correction by hand: this line isn't a heading, this block belongs to Finland. We had tied such corrections to the number of the line. Then the texts were improved, the lines moved, and most of about 120 corrections fell on the wrong lines. A person's entry was read as a heading, and everybody after it lost their town. Now each correction is tied to the text of the line. If it is no longer found, the program says so and stops. In a test in which ten lines had been inserted, the old way put 282 lines wrong and the new way none, apart from the inserted lines themselves.

### Checking a program

Each program is tested on 40 entries on its first run, and again after every change, on the lines that changed. In our tests of five of them, between 87% and 93% of the entries were right the first time. A sample must ask about every field a line contains. In one, the occupations weren't asked about, and one of them had gone to the wrong man.

```
python3 tools/dirtool-accuracy.py brief --tag TAG
python3 tools/dirtool-accuracy.py tally --tag TAG
```

Before you replace an old result with a new one, compare them by person, kind and page. Comparing the text of the lines shows nothing, because every change to a program changes the text.

### Places

A town appears in many forms: misread, translated, or renamed since. A gazetteer made from the Esperanto Wikipedia and Wikidata gives each place one identity, with its Esperanto and its national name.

```
python3 tools/gazetteer.py build --tag TAG --write
python3 tools/gazetteer.py sample --tag TAG --n 40
```

Each entry says where its identity comes from. If two sources disagree, that is recorded too. A program that has to guess a town checks it against the gazetteer first, and otherwise gives none.

**When does a printed name mean a place in the gazetteer?** Only if it leads to exactly one place in the country printed beside it.

- States of the time are treated as the countries they lay in.
- Endings of Esperanto are taken off only if a country is given.
- The form must have at least four letters.
- If nothing is found, **one** typical error of the scanner may be undone, never two at once. Even then there must be exactly one town in that country.
- An old spelling, such as *Kasan* or *Ploesti*, isn't a misreading, and isn't reported as one.
- If no place is found, the town stays as printed.

A check of 40 such matches found 36 right, 3 wrong and 1 uncertain. This check is repeated whenever the gazetteer is rebuilt.

**Which errors are typical?** We found out by comparing pages that had been copied from the image with what the scanner had made of them, letter by letter. An error counts as frequent by its share of the letter, not by how often it occurs.

### Bibliographies

Bibliographies are also read by a program (`bibliography-extract.py`), with settings for each book. It takes the author, the translator, the editor and the publisher of each work.

**Special cases:** misread entry numbers are corrected by counting; a year later than the book itself is a misreading and is left out; a work with two authors gives a line for each of them.

## The steps of a reading

The steps are numbered 0 to 6. Steps 7 to 12 belong to the dress. `SOURCE` is the short name of a source, and `TAG` is the name of one round of reading, usually its date.

### Before you begin

- **Has the text been improved** since it was last used? If so, only the changed pages are read again; see «Reading again» below.
- **Does the source have a short title** for citations? It is needed before anything is published.
- **Records from genealogy sites** count as sources like any other. A register entry or a grave is cited as itself. A family tree compiled by a user of the site is a secondary source.

### Step 0: date the issues

A journal's facts are often dated only by the issue. So every issue needs its date before the reading starts. The program looks for the date in the heading of the first page. If it can't be read there, the page image is used. If no month is printed at all, the contents give a range.

```
python3 tools/harvest-facts.py --mastheads SOURCE
python3 tools/harvest-facts.py --issue-contents SOURCE --validate
```

**Special cases:**

- **Never trust the file name.** An archive's bundle of 50 pages may be called «1908.4» without being the April issue.
- **Months** are recognised in Esperanto, French, Ido and Volapük, and in German if that is switched on.
- **A double number** is dated by both months.
- **A day** is accepted only if it was read cleanly: «15a Junio», but not «i5a Marto».
- **A year** that is more than one away from the year of the file is taken for a misreading.
- **An issue whose heading can't be read** lies between the ones before and after it.
- **A bound volume without headings** gets the period printed on its title page.
- **Dates worked out from the contents** tend to be too late, because journals announce coming events and appear behind schedule. Read them against the text before accepting them.
- **An issue printed much later.** One number of *Lingvo Internacia* for August 1914 appeared in December 1920, because of the war. It is dated 1920.
- **A bundle that begins in the middle of an issue** takes the date of the bundle before.
- **A missed heading** widens the date of the issue before it to a range.
- **Languages for months are switched on one by one.** German months would have dated 169 pages of one journal correctly, but in others ordinary words that had been misread were taken for months.
- **«Last year» in an issue that is itself dated only by a period** covers both possible years.
- **Several journals in one source** each get their own rules.
- **Reading a journal before its issues are dated** does no harm. The dates are filled in when the source is built.

### Step 1: search

```
python3 tools/dowse-full-roster.py ROSTER
python3 tools/ocr-dowse.py --roster ROSTER --items ITEM --lexicon LEXICON --strong-only --mode shared --write RECORD
```

`--strong-only` finds what the readers need: exact, near and typically confused forms. It isn't enough for a statement about silence. That takes the full search, without this option. `--mode shared` leaves half of the machine to others.

For several sources, one search does for all, and the program divides the results among them:

```
python3 tools/redowse-pages.py pooled SCOPE.tsv TAG
```

**Special cases:**

- **Russian texts** need `--translit-strict`, and a list with Cyrillic forms (`roster-cyrillic.py`). Otherwise a Latin name hardly ever finds its Russian form.
- **A single item** is searched by a single process, and can take hours. Search at least two together.
- **A text that was never signed** isn't found by the search. Its readers would get an empty list of names without noticing. The program now refuses to go on in that case.
- **Very large sets,** such as 180,000 pages of journal indexes, aren't worth scanning again. Here we do use the archive's own text, but only to find the page. What we cite is then read from the image.
- **Memory.** Each process loads its own index of all the texts. With 14 processes and 1.8 GB of text, that took 131 GB. For large sets, use `--per-item` and fewer processes.
- **Short Russian names** (Бейн, Кабе), and names spelt by their sound (Кутюра), can't be derived from the Latin form. They have to be on the list, taken from a Russian source.
- **A stored index** of all words saves time only when the whole collection is searched again for new names. For new texts it brought nothing: 1,472 seconds instead of 1,424.

### Step 2: who is on these pages?

Each reader gets a list of the people the search found on its own pages, not the full list. It also gets a list of people to leave out: those who, as we know, joined too late or never. It skips one of them only if the source itself shows that it is the same person.

```
python3 tools/dowse-reader-roster.py SOURCE ROSTER HITS --date TAG --out-list
```

**Special case:** the program leaves out anybody born after the last year of the source. If the source is a collection of older and later texts, give that year yourself with `--last-year`.

### Step 3: divide the source among readers

How much a reader is given matters more than anything else. A reader finds less as its share grows, and at some length it stops in the middle.

- **The limit is what it writes, not what it reads.** Aim at 80 facts for each part, and never more than 100.
- **At most 15 to 20 pages** in one part.
- **Cut where the text itself has a break:** at an issue, then an article or chapter, then a paragraph. Never cut in the middle of a page or paragraph without need.
- **A journal** is divided by issues. If an issue is too long, it is cut where an article begins.
- **Everything is covered exactly once.** The program refuses gaps and overlaps.
- **Notes** at the end of a book are read together with the page that refers to them.
- **Where does an article begin?** The program looks for a heading at the top of a page, or for a signature at the foot of the page before. If it finds neither, it says that the cut is in the middle of an article. A reader then gets one part more, so that the article stays together.
- **«Continued on page …»** is reported, so that somebody can decide.
- **Pages in two alphabets** seem to hold more words than they do, because the other alphabet is read as meaningless Latin letters. For the division, only real words are counted.

The program proposes a division, judging by an earlier reading, or else by one fact for every 40 words:

```
python3 tools/dowse-brief-fill.py --propose-ranges SOURCE
python3 tools/dowse-brief-fill.py --propose-ranges SOURCE --write-readers
python3 tools/text-paragraphs.py TEXT NUMBERED-COPY
```

The last command makes the numbered copy of a text that has no pages.

**Special cases:**

- **A reader that was cut off** at its limit isn't filed. Its share is divided in two and read again.
- **A text already read elsewhere.** If half or more of a text is the same as one that has been read, it is left out (`dowse-second-copies.py`). Articles from Wikipedia are always read whole, because even where they copy, they add something.
- **A book about one of our people** is read whole, as that person's life, and not only where the movement is mentioned.
- **Wikipedia is a late source.** What it says is used only if it is found nowhere else. If it names a source for that, we look for the source.

### Step 4: write the instructions

First the program lists people who could be confused with each other. Then it writes the instructions for each reader: the rules, its pages, its list of names, the people to leave out, and the possible confusions.

```
python3 tools/dowse-candidates.py SOURCE --date TAG
python3 tools/dowse-brief-fill.py SOURCE TAG --per-reader --write-returns --group 3
```

Read one of the finished instructions yourself before any reader starts.

### Step 5: read

- **Three parts for each reader**, one after the other. It writes down its results in pieces of at most 40 facts, as soon as they are ready. If something breaks off, little is lost.
- **A reader can read and write files, and nothing else.**
- **Use the strongest model.** A smaller one, or one told to make less effort, saved nothing for each fact found.
- **Know the cost before you start.** It depends on the number of facts written, not on the pages read. Each reader also has a fixed cost of about 40,000 tokens. We never start more than two million tokens at once, because in a very large run more can go wrong.
- **Don't interrupt.** With our tools, readers also see the latest message in the conversation from which they were started. Some answered that message instead of reading. So we start them by a short message that says nothing else, and send nothing until they have finished.

**How good are they?** Two readers given the same pages differ by about 8% in each direction. What both find are the obvious facts.

**Test before a large run.** For an important source, let one reader begin, and have two of its parts read again by another. If the second finds much more, the parts are too large. The dress runbook, step 11, says what counts as much. Letters and biographies should be read at one part for each reader from the start, because at three they were read thinly every time.

**Special cases:**

- **A run that failed** is started afresh, for the unfinished parts only. Resuming it would repeat the finished ones as well.
- **Damaged text** is reported, never guessed.
- **A source read in two batches** needs care. The second must not take the place of the first, and the later steps must be run for both. We once had the second batch's results pass unchecked, because the program found the first batch's records and took the step for done.
- **An act after death.** A yearbook that prints an old list can make somebody act years after they died. Such lines are looked at.
- **Doubtful sources.** Facts from a text that is only good enough for finding things are marked as less reliable. The program adds this mark, not the reader, so it disappears when the text has been improved.
- **Later sources that depend on others** are marked as second-hand.

### Step 6: file the notes

Each reader's notes are filed exactly as they were written. The program joins the pieces, and checks every line against the form that the next stage needs.

```
python3 tools/workflow-agents.py RUN-ID --write
python3 tools/workflow-agents.py RUN-ID --cost
python3 tools/dowse-file-returns.py AGENTS-TABLE
```

Now have a sample read for the second time, before the dress begins, so that no work is spent on a source that has to be read again:

```
python3 tools/dowse-recall.py parts SOURCE TAG --stage-date TAG --json
python3 tools/dowse-recall.py parts-compare SOURCE TAG --stage-date TAG
```

**Special cases:**

- **A source read in several runs** is filed once, when all of them have finished.
- **A reader may finish without having said anything.** Of 20 readers, 19 once worked out their whole report, but answered only with the closing line. The reports were lost. Now the instructions ask for the whole report in the last message, with the closing line at its end. Before filing, count the judgements that are really there. An answer of 15 characters is empty.
- **Before comparing,** the pieces of the second reader must have been joined. Otherwise the comparison finds nothing and reports that all is well. The program now refuses in that case.

The dowse ends here. One command files the notes and goes on with the dress:

```
python3 tools/dowse-facts-assemble.py SOURCE --after-readers TAG
```

## Reading again

Each source has one folder, one log and one file of facts. If it is read again, the log goes on and the file is written anew. Save the old state first.

There are three reasons to read again.

**We want to know more.** Same text, same people, but new questions. The results are added.

**Something has changed:** the list of people, the text, or the program. Then compare the old and the new search first, beginning with what was lost. Only the difference is read.

```
python3 tools/dowse-diff.py OLD-HITS NEW-HITS --write REPORT
```

**Some pages have a better text.** We collect such pages and read them once a week. A program first measures whether that is worthwhile. A page is read again only if somebody new has turned up on it.

```
python3 tools/redowse-pages.py measure --date DATE --write
python3 tools/redowse-pages.py prep MEASURE.tsv TAG --pool source --write --run
```

**Special cases:**

- **A new name must be a name.** It doesn't count if it is a common word, consists only of initials, was there before in some other spelling, or is already cited on that page.
- **If only the search text has improved,** and not the text we quote from, the program compares the hits instead (`redowse-pages.py search`). Then only exact matches count.
- **Context.** A reader who gets a single page also gets the end of the one before and the beginning of the one after, marked as «only for understanding, take no facts from this».
- **Long lists** on such pages go to the programs for directories.
- **What did the reader see?** Compare the new text with the pages the readers were actually given, not with the date of an older file.
- **Many single pages.** If the pages of one source are put together, up to 100 lines for each reader, about a tenth fewer readers are needed. We don't mix sources: their names, dates and references would get confused.
- **A name with no trace in the text.** If the search found a name in a version made only for searching, the reader is told which form to look for.
- **If somebody has disappeared** from a page, it isn't read again for that reason. The earlier facts stay.
- **Never throw away the earlier notes.** We once replaced them with those of a partial reading, and lost every fact on the pages that hadn't been read again. A program now looks for facts that were lost in this way, and can bring them back:

```
python3 tools/redowse-orphan-check.py
python3 tools/redowse-orphan-check.py --fix SOURCE --write-config
```

## Making sure nothing is forgotten

The hardest thing to notice is something that never happened.

- **Lines that no file of facts contains.** Before each harvest a program looks for facts written down somewhere and never filed. If it finds any, the harvest doesn't start until they are filed, or a person has decided that they aren't needed (`orphan-facts.py`).
- **Finds in notes.** Another program lists sources with finds that nobody turned into facts:

```
python3 tools/undowsed-finds.py --tag TAG
```

- **The log.** Each source has one, written by hand: what was asked, which forms were searched, where the reading of each person stopped and why, and where the results went. Nothing in it is ever replaced.

## Searching for a theme

The same program can look for a subject instead of a person, by the beginnings of words: *reform*, *реформ*.

```
python3 tools/ocr-dowse.py STEM STEM --stem --write RESULT --mode shared
```

Give at least four letters, in every language in which the subject was discussed. Such a search only ever shows that something was mentioned. It can't show that it wasn't.

## Quoting

Quotations come from the text we have checked, never from the versions made only for searching. In anything published, misread words are corrected from the page image, and a doubtful reading is marked with [?].

## Known limits

- Initials can't be found by searching.
- Short surnames bring many false hits, and most of all between the two alphabets.
- A phrase that changes alphabet halfway isn't found as a phrase.
- Titles with raised letters (*S-ro*) are often misread.
- Faint print, small capitals and writing inside pictures still cost us a name now and then.
- «The Society» or «the Committee», with nothing else, isn't recognised as any particular body.
- An article that jumps to a later page can't be followed by a reader who has only the first part.
