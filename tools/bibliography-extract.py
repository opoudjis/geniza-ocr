#!/usr/bin/env python3
"""The bibliographies' tool (the dowse runbook, D4c; 2026-11-14, the editor; his
ruling of 2026-10-20 on bibliographies, so a tool, not legiloj): a
bibliography's entries read by tool, a table of them, and the roster's persons among them (authors, the persons the entry's
statement of responsibility names, translators and editors among them, and publishers who are persons) written as fact
lines, joined as the directories' are.

    tools/bibliography-extract.py --book BOOK --hits HITS.tsv --tag TAG [--show N] [--write]

BOOK, one dialect each (DIALECTS below):
  bucek-1   *Superkatalogo de planlingva literaturo* 1 (1887–1920), born-digital
            (sources/born-digital-text/bucek-superkatalogo-1-1887-1920.txt): one entry a paragraph, ISBD-like,
            «1887: Einstein, Leopold: Der kleine Weltsprachekomptoirist : … / von Leopold Einstein. - Nürnberg: Schrag, 1887. - 23 p.»
  bucek-2, bucek-3   the same for vols 2 (1921–1940) and 3 (1941–1964), where some paragraphs run two entries together (split)
  ido-3     the Bibliografio di Ido, 3rd ed. 2020 (OCR text, «=== page N ===»): year headings, «Surname, Forename[; …]: Title.
            … Place Year: Publisher. N p. [holdings]», index headings («Hugon», «Janotta, Trad.») skipped; each work listed
            under each of its authors gives one line a person a work (crosslisted)
  bpeape    the Bibliografio de periodaĵoj en aŭ pri Esperanto (2007/2019): numbered entries, the persons of «Red.», «Ĉefred.»,
            «Kompilis», «Eld.»; lines {ofico: redaktoro|eldonisto, ‹title›} dated by the periodical's years
  katalogo-1912, reu-katalog-1909   booksellers' catalogues, one title a line: the name heading the line, «de X» the author
            (the heading then the translator), «trad. X» the translator
  zakrzewski   Zakrzewski's Polish and Lithuanian bibliography (1913), numbered entries in poor OCR (the numbers' misreadings
            tolerated); a name heading the entry where the first sentence is a name
  stojan    Stojan's Bibliografio de Internacia Lingvo (1929): «N Surname Initials — TITLE : translator year place publisher»
HITS: the strong name search over the book's item (`ocr-dowse.py --strong-only --mode shared`); a born-digital item's hits
cite its paragraphs as pages (¶ N), as born_digital_lines.blocks() numbers them.

The join (directory-extract.py's, D4c «The join, in every tool»): a name becomes a line only when an exact strong hit on the
entry's paragraph falls on the printed surname and the profile bears the identification out (the initials or the forename
printed with it, or for a publisher the town of publication); held, into the review, no line: a surname the profile does not
bear out, two persons borne out, a near or confusion form, an ambiguous profile, a forename that is another person's of a
profile whose heading has none (jarlibro-members.py subject_forenames), the same work's two roles for one person (one line).
Lines, dated by the entry's year (⟦la jaro de la katalogero⟧):
  the author               {verko: ‹short title›} «X verkis «title» (place: publisher, year).»
  the statement's persons  {verko: ‹short title›} as the statement names them: «tradukis» where it says translated, «redaktis»
                           where edited, else «estas nomita en la katalogero de «title»: «statement»»
  a publisher (a person)   {verko: ‹short title›, eldono} «X eldonis «title» (place, year).»
Writes, with --write, refusing to overwrite, into dowse/‹book's folder›/: facts-return-TAG-bibliografio.md (the lines),
entries-TAG.tsv (every entry parsed), persons-TAG.tsv (every name judged), BIBLIOGRAFIO-REVIEW-TAG.md (the counts, the held,
samples, the siglum proposed). Without --write it prints the counts. Ezri."""
import argparse, collections, csv, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import born_digital_lines as BDL  # noqa: E402
spec = importlib.util.spec_from_file_location("jm", os.path.join(ROOT, "tools", "jarlibro-members.py"))
JM = importlib.util.module_from_spec(spec); spec.loader.exec_module(JM)
DX, GZ = JM.DX, JM.GZ
G = DX.G
csv.field_size_limit(sys.maxsize)

# ---- the dialects -------------------------------------------------------------------------------------------------------
NAMEW = r"(?:[A-ZÀ-ŽĈĜĤĴŜŬ][\wà-žĉĝĥĵŝŭ'’-]*\.?|[A-ZÀ-Ž]\.)"
PARTS = r"(?:de|van|von|der|den|la|le|du|di|da|y|e|ten|ter|zu)"
# the author heading: «Surname, Forename(s): …»; the surname one to three words (particles allowed), the forenames up to five
# words or initials, no digit, no title words
AUTH = re.compile(rf"^(?P<sur>{NAMEW}(?:[ -](?:{PARTS}|{NAMEW})){{0,3}}), (?P<fore>(?:{NAMEW}|{PARTS})(?: (?:{NAMEW}|{PARTS}|\([^()]{{1,30}}\))){{0,5}}): (?P<rest>.+)$")
PUB = re.compile(r"(?:^|\s-\s|\.\s)(?:[^-]{0,40}?\.\s)?(?P<place>[A-ZÀ-ŽĈĜĤĴŜŬ\[][^:;\-\[\]]{1,40}?)(?:\s;\s[^:]{1,40}?)?\s?:\s(?P<pub>[^,\[\]]{1,70}?),?\s\[?(?:ca\.\s)?(?P<year>1[89]\d\d)\]?")
EXTENT = re.compile(r"\s-\s(?P<ext>(?:[IVXLC]+,\s)?\d+\s(?:p\.|folioj)[^()]*?)(?:\s\((?P<ser>[^()]{1,80})\))?(?:\s(?P<notes>.*))?$")
TRANS = re.compile(r"\b(?:trad|tradukis|tradukita|tradukis|übers|übertr|überset|overs|övers|oversættelse|oversättning|transl|traduit|"
                   r"traduc|tradotto|traduz|lovepol|lovepolam|przeł|přel|přeložil|perevod|пер)\w*", re.I)
EDIT = re.compile(r"\b(?:red\.|redakt|redig|hrsg|herausg|bearb|kompil|kunmetis|eld\.|ed\.|edited|edit\.|publ\. by|réd)\w*", re.I)

def bucek_entries(path):
    """[{n, line, year, author_sur, author_fore, title, resp, place, pub, pubyear, ext, series, notes, text}]"""
    text = open(path, encoding="utf-8").read()
    # each block's first line in the file, for «l. N»
    starts, pos, line = {}, 0, 1
    out = []
    for n, _sec, b in BDL.blocks(text):
        i = text.find(b, pos); line += text.count("\n", pos, i); pos = i
        # vols 2 and 3 run some entries together in one paragraph («… 154 p. 1941: Budapest : …»): split them, each keeping
        # the paragraph's number and line (vol. 1 has none)
        for sub, piece in enumerate(re.split(r"(?<=[.\])])\s+(?=(?:1[89]\d\d|20\d\d): [\[\"„«A-ZÀ-ŽĈĜĤĴŜŬ])", " ".join(b.split("\n")).strip())):
            e = _bucek_entry(n, sub, line, piece)
            if e: out.append(e)
    return out

def _bucek_entry(n, sub, line, piece):
        m = re.match(r"^((?:1[89]|20)\d\d): (.+)$", piece)
        if not m: return None
        y, rest = m.group(1), m.group(2)
        e = {"n": n, "sub": sub, "line": line, "year": y, "author_sur": "", "author_fore": "", "text": " ".join(piece.split())}
        am = AUTH.match(rest)
        if am and not re.search(r"\d", am.group("sur") + am.group("fore")):
            e["author_sur"], e["author_fore"], rest = am.group("sur").strip(), am.group("fore").strip(), am.group("rest")
        area0 = re.split(r"\s-\s", rest, maxsplit=1)[0]
        t, _sl, resp = area0.partition(" / ")
        e["title"], e["resp"] = t.strip(" .:;"), resp.strip(" .")
        # the publication area: the first area after the title's that holds «Place: Publisher, Year»; an edition statement
        # before it ends at its full stop («2., verm. Ausg. Wien: …», «éd. revue Paris: …»)
        e["place"], e["pub"], e["pubyear"] = "", "", ""
        for ar in re.split(r"\s-\s", rest)[1:]:
            pm = re.search(r"(?P<place>[^:;]{1,60}?)(?:\s;\s[^:]{1,40}?)?\s?:\s(?P<pub>[^,\[\]]{1,70}?),?\s\[?(?:ca\.\s)?(?P<year>1[89]\d\d)\]?", ar)
            if not pm: continue
            # the split at a full stop after a word of two letters or more, never after an abbreviation of one («Halle a. S.»)
            pl = re.split(r"(?<=[a-zà-ž]{2})\.\s|(?<=\])\.\s|\s\[", pm.group("place"))[-1].strip(" [].,\"")
            if re.fullmatch(r"(?:S\.\s?l|s\.\s?l|k\.\s?a|o\.\s?O|s\.\s?d)\.?", pl): pl = ""   # no place printed
            e["place"], e["pub"], e["pubyear"] = pl, pm.group("pub").strip(" ."), pm.group("year")
            break
        xm = EXTENT.search(rest)
        e["ext"], e["series"], e["notes"] = ((xm.group("ext") or "").strip(), (xm.group("ser") or "").strip(), (xm.group("notes") or "").strip()) if xm else ("", "", "")
        return e

def ocr_pages(path):
    """[(pdf page, line number, text)] for an OCR text with «=== page N ===» markers."""
    out, page = [], 0
    for i, l in enumerate(open(path, encoding="utf-8"), 1):
        m = re.match(r"^=== page (\d+) ===\s*$", l)
        if m: page = int(m.group(1)); continue
        out.append((page, i, l.rstrip("\n")))
    return out

IDO_HEAD = re.compile(r"^(?P<names>[^:\d\[\]()]{3,120}?, [^:\d\[\]()]{1,80}?): (?P<rest>.+)$")
IDO_PUB = re.compile(r"(?P<place>[A-ZÀ-ŽĈĜĤĴŜŬ][^.:;\[\]\d]{1,50}?)\s/?(?:\((?:[^()]{1,30})\)\s)?/?\(?(?P<year>1[89]\d\d|20\d\d)\)?/?\s?:\s?(?P<pub>[^.\[\]]{1,70})")
IDO_RESP = re.compile(r"(?:\(|\.\s|;\s)(?P<r>(?:Trad|Tradukis|Tradukita|Tradukuro|Transl|Übers|Übertr|Red|Redakt|Redaktita|Edit|Kompil|Kompilita|Hrsg|Herausg|Bearb|Prefac|Prefaco|Enkonduko)[^()\[\]]{0,90}?)(?=\)|\.\s|$)")

def ido_entries(path):
    """The Bibliografio di Ido (3rd ed., 2020): year headings («1907» alone on a line), one entry a paragraph wrapped over
    lines, «Surname, Forename[; Surname, Forename]: Title. … Place Year: Publisher. N p. [holdings]»; cross-references
    «Beaufront, de, pseud.» skipped; an entry ends at its holdings bracket «[…]» or where the next author heading starts."""
    rows = ocr_pages(path)
    out, cur, sect = [], None, ""
    def flush():
        if cur: out.append(cur)
    for page, ln, l in rows:
        s = l.strip()
        if not s: continue
        if re.fullmatch(r"(?:1[89]\d\d|20[0-2]\d)", s):
            # a year heading: the first under 1930 (the title page's «2020» is not one), then rising by at most five
            if (not sect and int(s) < 1930) or (sect and 0 <= int(s) - int(sect) <= 5):
                flush(); cur = None; sect = s; continue
            if not sect: continue
        if re.fullmatch(r"\d{1,3}", s): continue                        # the printed page number
        if re.search(r",\s?pseud\.$", s): flush(); cur = None; continue  # a cross-reference heading
        ended = cur is None or re.search(r"\]\.?$", cur["text"])
        if (ended and ":" not in s and len(s.split()) <= 3) or re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ][\w'’-]+(?:,? (?:de|van|von|di|da))?(?:, (?:Trad|Red|Ed|Edit|Kompil|Pref)\.?)?", s):
            flush(); cur = None; continue   # an index heading («Hugon», «Janotta, Trad.»)
        head = IDO_HEAD.match(s)
        names_ok = head and len(head.group("names").split()) <= 12 and all("," in a for a in head.group("names").split("; "))
        if names_ok or cur is None or re.search(r"\]\.?$", cur["text"]):
            flush(); cur = {"n": page, "line": ln, "sect": sect, "text": s}
        else:
            cur["text"] += " " + s      # joined as the page has it (the anchor stays the source's words)
    flush()
    ents = []
    for c in out:
        if not c["sect"]: continue
        t = c["text"]
        e = {"n": c["n"], "sub": 0, "line": c["line"], "year": c["sect"], "author_sur": "", "author_fore": "", "authors": [],
             "text": t, "resp": "", "place": "", "pub": "", "pubyear": "", "ext": "", "series": "", "notes": ""}
        rest = t
        hm = IDO_HEAD.match(t)
        if hm and all("," in a for a in hm.group("names").split("; ")) and len(hm.group("names").split()) <= 12:
            for a in hm.group("names").split("; "):
                sur, _c, fore = a.replace("/", "").partition(", ")   # «P/aolo/»: the bibliography's supplied letters
                if sur.strip() and not re.search(r"\d", a): e["authors"].append((sur.strip(), fore.strip()))
            rest = hm.group("rest")
        if e["authors"]: e["author_sur"], e["author_fore"] = e["authors"][0]
        e["title"] = re.split(r"(?<=[a-zà-ž\)»”\"])\.\s(?=[A-ZÀ-Ž\[(“\"])", rest, maxsplit=1)[0].strip(" .")[:300]
        pm = IDO_PUB.search(rest[len(e["title"]):])
        if pm:
            e["place"], e["pubyear"], e["pub"] = pm.group("place").strip(" /."), pm.group("year"), pm.group("pub").strip(" ./")
            if re.match(r"(?i)autoro|aŭtoro|l'auteur|author|verfasser|s\.n", e["pub"]): e["pub"] = ""
            if int(e["pubyear"]) <= int(c["sect"]): e["year"] = e["pubyear"]
        # the statement: every sentence or bracket after the title that names a translator, editor or collaborator
        segs = re.split(r"(?<=[a-zà-ž\)])\.\s|\(|\)|\[[^\]]*\]", rest[len(e["title"]):])
        e["resp"] = "; ".join(s.strip(" .;") for s in segs if (TRANS.search(s) or EDIT.search(s) or re.search(r"(?i)collaboration|kunlabor|kunlaboro|\bvon\b|\bda\b [A-Z]|\bpar\b [A-Z]|\bby\b [A-Z]", s)) and not IDO_PUB.search(s))[:400]
        ents.append(e)
    return ents

BP_ROLE = re.compile(r"(?:^|[.;]\s|\(|\s)(?P<w>Ĉefred\.|Ĉefredaktoro:?|Red\.|Redaktis|Redaktoroj?:?|Respondeca redaktoro:?|Dir\. resp\.|Kompilis(?:/verkis)?|\[Kompilis\]|Eld\.|Eldonis)\s(?P<names>[^.;\[\]]{3,160}?)(?=\.\s|\.$|;|\[|$)")
BP_FIRM = re.compile(r"(?i)\b(?:grupo|societo|asocio|ligo|klubo|federacio|unui[ĝg]o|rondo|komitato|instituto|oficejo|centro|sekcio|"
                     r"verlag|verein|bund|club|society|association|union|group|soci[eé]t[eé]|sociedad|associa|gruppo|eld\.|eldonejo|"
                     r"esperant|direktejo|ministr|universitat|kooperativ|firmao?|redakcio|estraro|[ck]atolik|laborist|editor|publishing|company|co\b)\w*")

def bpeape_entries(path):
    """Hernández Yzal, Máthé, Molera, *Bibliografio de periodaĵoj en aŭ pri Esperanto* (2007, the web version of 2019):
    numbered entries wrapped over lines, «N. Title. Subtitle. Place (CC), dates, extent. Red. X. Eld. Y. … [id].»;
    an entry starts at its number, the next after the last (a bare «17. August 1911» inside an entry is not one)."""
    rows = ocr_pages(path)
    out, cur, last = [], None, 0
    for page, ln, l in rows:
        s = l.strip()
        if not s: continue
        if "☞" in s: continue                                   # a cross-reference («Balkanski Rabotnik. ☞ Balkana Laboristo.»)
        m = re.match(r"^(\d{1,5})\.(?:\s(?=[\w«„\"“\[(*¡¿'’-])|$)", s)
        if m and 0 < int(m.group(1)) - last <= 3:
            if cur: out.append(cur)
            last = int(m.group(1)); cur = {"no": last, "n": page, "line": ln, "text": s}
        elif cur:
            if cur["text"] == f"{cur['no']}.": cur["n"], cur["line"] = page, ln   # the number alone on its line: the entry from here
            cur["text"] += " " + s
    if cur: out.append(cur)
    ents = []
    for c in out:
        t = c["text"]
        body = re.sub(r"\b(1[89]\d\d|20[0-2]\d)(1[89]\d\d|20[0-2]\d)\b", r"\1-\2", re.sub(r"^\d{1,5}\.\s", "", t))   # «19311932»
        title = re.split(r"(?<=[\wà-ž\)»”\"])\.\s", body, maxsplit=1)[0].strip(" .")
        pm = re.search(r"(?P<place>[A-ZÀ-ŽĈĜĤĴŜŬ][^.()\[\]]{1,50}?)\s?\((?P<cc>[A-Z]{2}[^)]{0,20})\)[,.]?\s(?P<dates>[^\[]{0,60}?(?P<y1>1[89]\d\d|20[0-2]\d)(?:[^\[]{0,40}?(?P<y2>1[89]\d\d|20[0-2]\d))?)", body)
        y1 = pm.group("y1") if pm else ""; y2 = (pm.group("y2") or "") if pm else ""
        if not y1:
            ym = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", body[len(title):]); y1 = ym.group(1) if ym else ""
        if not y1: continue
        if y2 and int(y2) < int(y1): y2 = ""
        e = {"n": c["n"], "sub": 0, "line": c["line"], "year": y1, "year2": y2, "author_sur": "", "author_fore": "", "authors": [],
             "title": title[:300], "resp": "", "place": pm.group("place").strip() if pm else "", "pub": "", "pubyear": y1,
             "ext": "", "series": "", "notes": "", "text": t, "roles": []}
        for rm in BP_ROLE.finditer(body):
            w = rm.group("w")
            role = "eldonisto" if w.startswith("Eld") else "redaktoro"
            for nm in re.split(r",\s|\skaj\s|\sund\s|\sand\s|\set\s|\sy\s|\se\s|/", rm.group("names")):
                nm = nm.strip(" .:")
                # «kaj eldonis Paul Hübner», «d-ro André Albault», «Henri Sentis kun reformemaj tendencoj»: the name only
                nm = re.sub(r"^(?:(?:[a-zà-žĉĝĥĵŝŭ][\wà-žĉĝĥĵŝŭ-]*\.?|[a-zà-ž]+:)\s)+", "", nm)
                nm = re.sub(r"(?:\s[a-zà-žĉĝĥĵŝŭ][\wà-žĉĝĥĵŝŭ-]*)+$", "", nm).strip(" .:")
                nm = re.sub(r"^(?:(?:D-ro|S-ro|S-ino|F-ino|Prof\.|Dr\.?|Mgr\.?|Pastro|Sig\.|Sr\.|Mr\.|Mme|M\.)\s)+", "", nm)
                if not nm or BP_FIRM.search(nm) or not re.search(rf"{NAMEW}", nm) or len(nm.split()) > 6: continue
                e["roles"].append((role, nm))
        ents.append(e)
    return ents

CAT_HEAD = re.compile(r"^(?P<name>(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.\s?){0,3}[A-ZÀ-ŽĈĜĤĴŜŬ][\wà-žĉĝĥĵŝŭ'’]+(?:-[A-ZÀ-Ž][\wà-ž'’]+)?(?:\s(?:(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.\s?){1,3}|[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-žĉĝĥĵŝŭ]{1,9}))?)\.\s?(?P<rest>[A-ZÀ-ŽĈĜĤĴŜŬ«„\"“a-zà-ž].+)$")
CAT_TR = re.compile(r"trad\.\s(?:D-ro\s|d-ro\s|Dr\.?\s)?(?P<t>(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.\s?){0,3}[A-ZÀ-ŽĈĜĤĴŜŬ][\wà-žĉĝĥĵŝŭ'’-]+)")
CAT_DE = re.compile(r",\s?de\s(?:pastro\s|D-ro\s|d-ro\s)?(?P<a>(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.\s?){0,3}[A-ZÀ-ŽĈĜĤĴŜŬ][\wà-žĉĝĥĵŝŭ'’-]+)")

def catalogue_entries(path, year, ocr):
    """A bookseller's catalogue, one title a line: «Kabanov N. Rusaj rakontoj, de Mamin-Sibirjak. … — 10»: the name heading
    the line (the translator where the title says «de X», the author otherwise), X the author; dated by the catalogue's year."""
    if ocr:
        units = [(page, ln, l.strip()) for page, ln, l in ocr_pages(path)]
    else:
        text = open(path, encoding="utf-8").read(); units, pos, line = [], 0, 1
        for n, _sec, b in BDL.blocks(text):
            i = text.find(b, pos); line += text.count("\n", pos, i); pos = i
            units.append((n, line, " ".join(b.split())))
    ents = []
    for n, ln, s in units:
        m = CAT_HEAD.match(s)
        if not m or len(m.group("name")) < 3: continue
        rest = re.sub(r"[\s.'’,:;=—–-]{3,}.*$", "", m.group("rest"))           # the dot leaders and the price
        title = rest.strip(" .")
        if len(title) < 4: continue
        name = m.group("name")
        mm = re.fullmatch(r"(?P<i>(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.\s?){1,3})(?P<s>[A-ZÀ-ŽĈĜĤĴŜŬ][\wà-žĉĝĥĵŝŭ'’-]+)", name)
        sur, fore = (mm.group("s"), mm.group("i").strip()) if mm else (name.split()[0], " ".join(name.split()[1:]))
        dm = CAT_DE.search(title); tm = CAT_TR.search(title)
        e = {"n": n, "sub": 0, "line": ln, "year": year, "author_sur": "", "author_fore": "", "authors": [], "roles": [],
             "title": title[:300], "resp": "", "place": "", "pub": "", "pubyear": "", "ext": "", "series": "", "notes": "", "text": s}
        if tm:
            e["authors"].append((sur, fore)); e["roles"].append(("tradukinto", tm.group("t")))
        elif dm:
            e["roles"].append(("tradukinto", f"{fore} {sur}".strip()))
            e["authors"].append((dm.group("a").split(".")[-1].strip() or dm.group("a"), " ".join(dm.group("a").split(".")[:-1]).strip()))
        else:
            e["authors"].append((sur, fore))
        ents.append(e)
    return ents

ZAK_ST = re.compile(r"(?:Eldonis|Eldono de|Tradukis|Tradukita de|trad\.|Kompilis|Redaktis|Red\.|Przełożył|Przetłumaczył|Wydał|tłum\.)\s(?:D-ro\s|d-ro\s|Dr\.?\s)?(?P<n>(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.\s?){0,3}[A-ZÀ-ŽĈĜĤĴŜŬŁŚŻŹĆ][\wà-žĉĝĥĵŝŭłśżźćęąóń'’-]+(?:\s[A-ZÀ-ŽŁŚŻ][\wà-žłśżźćęąóń'’-]+)?)")

def numbered_ocr_entries(path, maxyear, margin=True):
    """A numbered bibliography in OCR with margin noise (Zakrzewski 1913): «105. A. Zakrzewski. Gramatyka … Warszawa. 1907.
    48 p.»; an entry starts at its number, the next after the last; the name heading the entry where its first sentence is a
    name («M. Zamenhof.», «Passy Frederic.»); the statement's persons («Eldonis A. Grabowski», «trad.», «tłum.»); dated by
    the entry's last printed year not after the book's own."""
    rows = ocr_pages(path)
    out, cur, last = [], None, 0
    for page, ln, l in rows:
        s = l.strip()
        if margin:
            s = re.sub(r"^[^\w„«\"]{0,4}(?:\w{1,3}[^\w\s]{0,2}\s{0,2})?\|\s*", "", s)
            s = re.sub(r"\s+\|.*$", "", s).strip()
        if not s: continue
        m = re.match(r"^[^\w]{0,3}(?:\w{1,3}\s{1,3})?(\d{1,3})\.\s(?=[A-ZÀ-ŽĈĜĤĴŜŬŁŚŻ„«\"])", s)
        # the OCR reads 3 as 5 and 7 as 1 («54» for 34, «150» for 130): a number counts when it, or such a reading of it,
        # comes 1 to 8 after the last; «1» restarts (the Lithuanian part)
        ok = None
        if m:
            g = m.group(1)
            for c in {g, g.replace("5", "3"), g.replace("1", "7"), g.replace("8", "3"), g.replace("5", "3").replace("1", "7")}:
                if 0 < int(c) - last <= 8: ok = int(c); break
            if ok is None and g == "1" and last >= 200: ok = 1     # Zakrzewski's Polish part ends at 217
        if ok is not None:
            if cur: out.append(cur)
            last = ok; cur = {"no": last, "n": page, "line": ln, "text": s[m.start(1):]}
        elif cur:
            cur["text"] += " " + s
    if cur: out.append(cur)
    ents = []
    for c in out:
        body = re.sub(r"^\d{1,3}\.\s", "", c["text"])
        ys = [y for y in re.findall(r"\b(1[89]\d\d)\b", body) if int(y) <= maxyear]
        if not ys: continue
        e = {"n": c["n"], "sub": 0, "line": c["line"], "year": ys[-1], "author_sur": "", "author_fore": "", "authors": [], "roles": [],
             "title": "", "resp": "", "place": "", "pub": "", "pubyear": ys[-1], "ext": "", "series": "", "notes": "", "text": c["text"]}
        hm = CAT_HEAD.match(body)
        first = re.split(r"(?<=[\wà-ž])\.\s", body, maxsplit=1)
        if hm and len(hm.group("name").split()) <= 3 and len(first) > 1 and first[0].strip() == hm.group("name").strip():
            name = hm.group("name")
            mm = re.fullmatch(r"(?P<i>(?:[A-ZÀ-ŽĈĜĤĴŜŬŁ]\.\s?){1,3})(?P<s>\S+)", name)
            # «A. Zakrzewski»: initials and surname; «Leo Belmont», «Passy Frederic»: either order, so both words are tried
            e["authors"].append((mm.group("s"), mm.group("i").strip()) if mm else (name, ""))
            body = hm.group("rest")
        e["title"] = re.split(r"(?<=[\wà-ž\)»”\"])\.\s", body, maxsplit=1)[0].strip(" .")[:300]
        for sm in ZAK_ST.finditer(body):
            role = "tradukinto" if TRANS.search(sm.group(0)) else "redaktoro" if EDIT.search(sm.group(0)) else "eldonisto"
            e["roles"].append((role, sm.group("n")))
        ents.append(e)
    return ents

def _stojan_name(s):
    """«CHRISTALLER MN» → («Christaller», «M. N.»); «Reynold de Chauvancy» → («Reynold de Chauvancy», «»)."""
    s = re.sub(r"[\[\]()]", "", s).strip(" .,;")
    s = re.sub(r"(?<=[a-zà-žĉĝĥĵŝŭ])([A-ZÀ-ŽĈĜĤĴŜŬ]{1,3})(?=\s|$)", r" \1", s)      # the OCR's «ZinovjevA», «RussellB»
    ws = s.split()
    if len(ws) > 1 and ws[-1].isupper() and len(ws[-1]) <= 3 and ws[-2].isupper() and len(ws[-2]) <= 3: ws = ws[:-1]   # «ZinovjevA A»
    fore = ""
    if len(ws) > 1 and re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ]{1,3}", ws[-1]):
        fore = " ".join(f"{c}." for c in ws[-1]); ws = ws[:-1]
    sur = " ".join(w if not w.isupper() or len(w) < 2 else w.capitalize() for w in ws)
    return sur, fore

def stojan_entries(path):
    """P. Stojan, *Bibliografio de Internacia Lingvo* (1929), in OCR: «NNNN Surname Initials — TITLE : Translator [year]
    Place Publisher …» (the number often misread); an entry starts at a line with « — » whose left side is a name of up to
    five words; the author(s) on the left, the persons after « : » (the translators of the literature section) up to the
    year; dated by the first year printed after the title."""
    rows = ocr_pages(path)
    out, cur = [], None
    for page, ln, l in rows:
        s = l.strip()
        if not s: continue
        m = re.match(r"^(?:\S{1,7}\s{1,3}){0,2}?(?P<left>[\[A-ZÀ-ŽĈĜĤĴŜŬ][^—]{1,60}?)\s—\s(?P<right>.+)$", s)
        if m and len(m.group("left").split()) <= 6 and not re.search(r"\d{3,}", m.group("left")):
            if cur: out.append(cur)
            cur = {"n": page, "line": ln, "left": m.group("left"), "text": s, "right": m.group("right")}
        elif cur:
            cur["text"] += " " + s; cur["right"] += " " + s
    if cur: out.append(cur)
    ents = []
    for c in out:
        right = c["right"]
        ym = re.search(r"\[?\b(1[5-9]\d\d)\b\]?", right)
        if not ym: continue
        y = ym.group(1)
        head = right[:ym.start()]
        title, _c, stmt = head.partition(" : ")
        e = {"n": c["n"], "sub": 0, "line": c["line"], "year": y, "author_sur": "", "author_fore": "", "authors": [], "roles": [],
             "title": title.strip(" .:;")[:300], "resp": "", "place": "", "pub": "", "pubyear": y, "ext": "", "series": "", "notes": "", "text": c["text"]}
        for a in re.split(r"\s&\s|,\s|\skaj\s|\s@\s", c["left"]):
            if re.search(r"[A-Za-zÀ-ž]{3}", a):
                sur, fore = _stojan_name(a)
                if sur: e["authors"].append((sur, fore))
        for nm in re.split(r",\s|\s&\s|\skaj\s|\s@\s", stmt.strip(" .;")):
            nm = re.sub(r"\[[^\]]*\]?", "", nm).strip(" .;-")
            if re.search(rf"^{NAMEW}", nm) and len(nm.split()) <= 4 and not BP_FIRM.search(nm):
                e["roles"].append(("tradukinto" if e["authors"] else "nomita", nm))
        if e["roles"]: e["resp"] = stmt.strip(" .;")[:200]
        ents.append(e)
    return ents

DIALECTS = {
    "bucek-1": {"item": "bucek-superkatalogo-1-1887-1920",
                "path": os.path.join(G, "sources", "born-digital-text", "bucek-superkatalogo-1-1887-1920.txt"),
                "dir": os.path.join(G, "dowse", "bucek-superkatalogo-1-1887-1920"), "parse": bucek_entries,
                "title": "Superkatalogo de planlingva literaturo 1 (1887–1920)", "short": "la Superkatalogo de Buček",
                "siglum": "Buček1 (the rule's cut: «Bučk», four letters of the key's first word, «Buče»; Buček1 proposed for the "
                          "editor, the volume number standing for the volume as in other multi-volume sigla)"},
    "bucek-2": {"item": "bucek-superkatalogo-2-1921-1940",
                "path": os.path.join(G, "sources", "born-digital-text", "bucek-superkatalogo-2-1921-1940.txt"),
                "dir": os.path.join(G, "dowse", "bucek-superkatalogo-2-1921-1940"), "parse": bucek_entries,
                "title": "Superkatalogo de planlingva literaturo 2 (1921–1940)", "short": "la Superkatalogo de Buček",
                "siglum": "Buček2 (as Buček1)"},
    "bucek-3": {"item": "bucek-superkatalogo-3-1941-1964",
                "path": os.path.join(G, "sources", "born-digital-text", "bucek-superkatalogo-3-1941-1964.txt"),
                "dir": os.path.join(G, "dowse", "bucek-superkatalogo-3-1941-1964"), "parse": bucek_entries,
                "title": "Superkatalogo de planlingva literaturo 3 (1941–1964)", "short": "la Superkatalogo de Buček",
                "siglum": "Buček3 (as Buček1)"},
    "ido-3": {"item": "Bibliografio di Ido 3ma ed 2020",
              "path": os.path.join(G, "sources", "ocr-preferred", "Bibliografio di Ido 3ma ed 2020.txt"),
              "dir": os.path.join(G, "dowse", "bibliografio-di-ido-2020"), "parse": ido_entries, "unit": "PDF", "crosslisted": True,
              "title": "T. Carlevaro, R. Haupenthal, T. Madonna, G. Neves, Bibliografio di Ido, 3ma edito (2020)",
              "short": "la Bibliografio di Ido",
              "siglum": "for the editor: BibIdo (the item held twice, «B8 Carlevaro et alii - …» the same file byte for byte; "
                        "only this copy parsed)"},
    "bpeape": {"item": "bpeape", "path": os.path.join(G, "sources", "ocr-preferred", "bpeape.txt"),
               "dir": os.path.join(G, "dowse", "bpeape"), "parse": bpeape_entries, "unit": "PDF", "periodical": True,
               "title": "L. M. Hernández Yzal, Á. Máthé, A. M. Molera, Bibliografio de periodaĵoj en aŭ pri Esperanto (2007; web version 2019)",
               "short": "la Bibliografio de periodaĵoj",
               "siglum": "for the editor: BPEAPE (the file's own name; the bibliography's initials)"},
    "katalogo-1912": {"item": "katalogo_1912", "path": os.path.join(G, "sources", "ocr-preferred", "katalogo_1912.txt"),
                      "dir": os.path.join(G, "dowse", "katalogo-1912"), "parse": lambda p: catalogue_entries(p, "1912", True), "unit": "PDF",
                      "title": "Katalogo de Moskva Librejo «Esperanto», 5-a eldono, januaro 1912", "short": "la katalogo de Moskva Librejo «Esperanto» (1912)",
                      "siglum": "for the editor: KatMoskvo1912"},
    "reu-katalog-1909": {"item": "reu-katalog_1909", "path": os.path.join(G, "sources", "born-digital-text", "reu-katalog_1909.txt"),
                         "dir": os.path.join(G, "dowse", "reu-katalog-1909"), "parse": lambda p: catalogue_entries(p, "1909", False), "glued_initials": os.path.join(G, "dowse", "ROSTER-FULL-CROSS-ARC-2026-11-10.txt"), "title_cut": r";\s*trad\.|\s+[А-ЯЁа-яё]|\s*\(\d+\s*к",
                         "title": "Katalog, Knigoizdatel'stvo «Esperanto», Moskva 1909 (REU's text)", "short": "la katalogo de la eldonejo «Esperanto» de Moskvo (1909)",
                         "siglum": "for the editor: KatEsperanto1909"},
    "zakrzewski": {"item": "EO Adam Zakrzewski - Esperanta-Pola kaj Esperanta-Litova bibliografio 1887-1912",
                   "path": os.path.join(G, "sources", "ocr-preferred", "EO Adam Zakrzewski - Esperanta-Pola kaj Esperanta-Litova bibliografio 1887-1912.txt"),
                   "dir": os.path.join(G, "dowse", "zakrzewski-bibliografio-1887-1912"), "parse": lambda p: numbered_ocr_entries(p, 1913), "unit": "PDF",
                   "title": "A. Zakrzewski, Esperanta-Pola kaj Esperanta-Litova bibliografio 1887-1912", "short": "la bibliografio de Zakrzewski",
                   "siglum": "for the editor: Zakrz-bibl (the rule's cut of «Zakrzewski»: «Zakr»)"},
    "stojan": {"item": "stojan-bibliografio-1929", "path": os.path.join(G, "sources", "ocr-preferred", "stojan-bibliografio-1929.txt"),
               "dir": os.path.join(G, "dowse", "stojan-bibliografio-1929"), "parse": stojan_entries, "unit": "PDF", "minyear": 1879, "maxyear": 1929,
               "title": "P. E. Stojan, Bibliografio de Internacia Lingvo (Genève 1929)", "short": "la Bibliografio de Stojan",
               "siglum": "for the editor: Stojan1929 (the rule's cut «Stoj»)"},
}

# ---- the join -----------------------------------------------------------------------------------------------------------
def short_title(t):
    # braces out: an OCR «}» in a title closed the line's {kind} early and the check refused the line (Stojan, ZAJCEV, 2026-11-14)
    t = re.split(r"\s:\s|\s;\s|\s=\s", re.sub(r"[{}]", "", t))[0].strip(" .")
    w = t.split()
    return " ".join(w[:8]) + ("…" if len(w) > 8 else "")

def candidates(e):
    """[(role, name as printed, the words that may be the surname, the town that may bear out)]"""
    out = []
    for a_sur, a_fore in (e.get("authors") or ([(e["author_sur"], e["author_fore"])] if e["author_sur"] else [])):
        sur = [w for w in a_sur.replace("-", " ").split() if w.lower() not in PARTS.strip("(?:)").split("|")]
        out.append(("aŭtoro", f"{a_fore} {a_sur}", sur, e["place"]))
    if e["resp"]:
        role = "tradukinto" if TRANS.search(e["resp"]) else "redaktoro" if EDIT.search(e["resp"]) else "nomita"
        for m in re.finditer(rf"{NAMEW}(?:\s+(?:{NAMEW}|{PARTS})){{0,4}}", e["resp"]):
            ws = [w.strip(".,;:") for w in m.group(0).split()]
            words = [w for w in ws if len(w) >= 3 and not re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]?", w)]
            # the author named again in the statement («/ von Leopold Einstein»): already the author's line
            if any(DX.norm(w) == DX.norm(s) for w in words for a_sur, _f in (e.get("authors") or [(e["author_sur"], "")]) for s in a_sur.split()): continue
            if words: out.append((role, m.group(0), words, e["place"]))
    for role, nm in e.get("roles", []):
        nm = re.sub(r"([A-ZÀ-ŽĈĜĤĴŜŬ]\.)(?=[A-ZÀ-ŽĈĜĤĴŜŬ])", r"\1 ", nm)    # «A.Kofman» → «A. Kofman»
        ws = [w.strip(".,;:()") for w in nm.split()]
        words = [w for w in ws if len(w) >= 3 and not re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]?", w) and w.lower() not in ("s-ro", "s-ino", "f-ino", "d-ro", "prof", "sig", "don", "pastro", "dr")]
        if words: out.append((role, nm, words, e["place"]))
    if e["pub"] and len(e["pub"].split()) <= 4 and not re.search(r"\b(?:Autoro|Edit|Edito|Imp|Druck|Tip|Typ|Verl|Verlag|Druck|Buchh|Libr|Libreria|Librairie|Impr|Imprimerie|Presse|Press|Societ|Verein|Klubo|Grupo|Ligo|Asocio|Esperant|Volapük|Sekretari|Komitat|Bureau|Office|k\.a\.|s\.n\.)", e["pub"], re.I):
        out.append(("eldonisto", e["pub"], [w.strip(".,") for w in e["pub"].split() if len(w.strip(".,")) >= 3], e["place"]))
    return out

def judge(hits, item, e, role, name, words, town):
    """(label, verdict, how, candidates as text)"""
    ph = hits.get((item, e["n"]), {})
    cands, tiers = {}, {}
    for w in words:
        for person, tier in ph.get(DX.norm(w), {}).items():
            if len(DX.norm(w)) >= 3: cands.setdefault(person, w); tiers.setdefault(person, tier)
    # a publisher is borne out by the town only; a person named in the entry by the initials or forename only (the town
    # of publication is no one's home)
    borne = {pp: (DX.borne_out(pp, name, w, town) if role == "eldonisto" else DX.borne_out(pp, name, w, "")) for pp, w in cands.items()}
    ok = [pp for pp, b in borne.items() if b]
    label = ok[0] if len(ok) == 1 else ""
    pr = DX.profile(label) if label else None
    verdict = ("ne en la nomaro" if not cands else "held: du personoj" if len(ok) > 1 else "held: nur la familia nomo" if not ok
               else "held: profilo ambigua" if not pr or "ambigu" in pr[1].split("\n", 1)[0].lower() or label.endswith("ambiguous")
               else f"held: {tiers[label]} formo" if tiers[label] != "exact" else "line")
    how = borne.get(label, "")
    if verdict == "line" and how.startswith("la persona nomo") and len(GZ.fold(DX.profile(label)[0] or "").split()) == 1:
        if not JM.subject_forenames(label, {GZ.fold(how.split()[-1])}): verdict = "held: alia persono de la profilo"
    return (label if verdict == "line" else ""), verdict, how, "; ".join(f"{pp} ({tiers[pp]}; {borne[pp] or '—'})" for pp in cands)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True, choices=sorted(DIALECTS)); ap.add_argument("--hits", required=True)
    ap.add_argument("--tag", required=True); ap.add_argument("--show", type=int, default=0); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    D = DIALECTS[a.book]; item = D["item"]
    DX.SELF_KEY = item
    entries = D["parse"](D["path"])
    # a book reaching back before Volapük (Stojan's universal languages from 1600) joins only from «minyear» on: an older
    # «Kircher A», «Smith A» is not the roster's homonym
    entries = [e for e in entries if int(e["year"]) >= D.get("minyear", 0)]
    # and none after the book was printed (2026-11-14: Stojan 1929 gave ten lines of 1934-1999, years misread by the OCR):
    # an entry with an impossible year is left out, its true year unknown
    late = [e for e in entries if int(e["year"]) > D.get("maxyear", 9999)]
    if late: print(f"left out: {len(late)} entries dated after {D['maxyear']}, the book's year (a misread year)")
    entries = [e for e in entries if int(e["year"]) <= D.get("maxyear", 9999)]
    if D.get("title_cut"):   # a catalogue's entry runs on into the translator, a Russian gloss and the price (2026-11-15)
        for e in entries: e["title"] = re.split(D["title_cut"], e["title"])[0].strip(" .;,")
    hits = DX.load_hits(a.hits)
    if D.get("glued_initials"):
        # initials glued to the surname («L.Zamenhof.», «A.Kofman»): the search reads the glued word whole, matches it only
        # fuzzily and to the wrong people (A.Kofman → akerman, S.Meyer → asseyer), so the join never sees the surname
        # (reu-katalog_1909, 2026-11-15; the editor). A substitute strong search: each glued word's surname looked
        # up exactly among the roster's keys (the roster the strong search read: «label» or «label | key», one a line), and
        # the people so found filed as exact hits on that paragraph.
        keys = collections.defaultdict(set)
        for l in open(D["glued_initials"], encoding="utf-8"):
            if l.startswith("#") or not l.strip(): continue
            lab, _s, k = l.strip().partition(" | ")
            keys[GZ.fold(k or lab)].add(lab)
        glued, seen = 0, set()
        with open(a.hits, encoding="utf-8") as fh:
            rows = csv.reader((l for l in fh if not l.startswith("#")), delimiter="\t")
            hd = next(rows); ix = {k: i for i, k in enumerate(hd)}
            for r in rows:
                if len(r) < len(hd) or r[ix["item"]] != item: continue
                m = re.match(r"^(?:[A-ZÀ-ŽĈĜĤĴŜŬ]\.){1,3}([A-ZÀ-ŽĈĜĤĴŜŬ][\w'’-]+)", r[ix["as_read"]])
                if not m or (r[ix["page"]], m.group(1)) in seen: continue
                seen.add((r[ix["page"]], m.group(1)))
                for lab in keys.get(GZ.fold(m.group(1)), ()):
                    hits[(item, int(r[ix["page"]]))][DX.norm(m.group(1))][lab] = "exact"; glued += 1
        print(f"glued initials: {len(seen)} glued words, {glued} exact hits filed under their surnames")
    rows, lines, cnt = [], [], collections.Counter()
    seen = set()   # (label, ¶): one line a person a work
    for e in entries:
        for role, name, words, town in candidates(e):
            label, verdict, how, cands = judge(hits, item, e, role, name, words, town)
            if label and (label, e["n"], e.get("sub", 0)) in seen: verdict, label = "held: la sama verko jam (alia rolo)", ""
            tk = (label, role, DX.norm(e["title"][:60]))
            if label and D.get("crosslisted") and tk in seen: verdict, label = "held: la sama verko jam (alia katalogero)", ""
            cnt[verdict] += 1; cnt[f"{role}: {verdict if verdict == 'line' else 'held/out'}"] += 1
            rows.append([e["year"], e["n"], e["line"], role, name, label, verdict, how, cands, e["text"][:300]])
            if not label: continue
            seen.add((label, e["n"], e.get("sub", 0))); seen.add(tk)
            head, _t, hp = DX.profile(label)
            shown = re.sub(r"[()\[\]\"“”»«°]", "", DX.clean_name(name)).strip() or name
            st = short_title(e["title"]) or "sen titolo"
            pubtxt = ", ".join(x for x in (": ".join(x for x in (e["place"], e["pub"]) if x), e["pubyear"]) if x)
            loc = f"{item}, {D.get('unit', '¶')} {e['n']}, l. {e['line']}"
            aw = e["text"].split()[:14]
            anc = " ".join(aw + ["⟨fino⟩"] * max(0, 6 - len(aw)))
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦la jaro de la katalogero⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
            t = re.sub(r"[{}]", "", e["title"]).replace("«", "‹").replace("»", "›")
            if D.get("periodical"):
                span = f"{e['place']}, " if e["place"] else ""
                span += f"{e['year']}–{e['year2']}" if e.get("year2") else f"ekde {e['year']}"
                what = "redaktis" if role == "redaktoro" else "eldonis"
                fact = f"{shown} {what} la periodaĵon «{t}» ({span}), laŭ {D['short']}."
                kind = f"{{ofico: {'redaktoro' if role == 'redaktoro' else 'eldonisto'}, {st}}}"
                conf = conf.replace("⟦la jaro de la katalogero⟧", "⟦la unua jaro de la periodaĵo; la jaroj de la ofico ne precizigitaj⟧")
                when = f"inter {e['year']} kaj {e['year2']}" if e.get("year2") else e["year"]
                lines.append(f"- $$$ {hp} **{when}** · {kind} · {fact} · {anc} · {loc} · [?] · {conf}")
                continue
            if role == "aŭtoro":
                fact = f"{shown} verkis «{t}»" + (f" ({pubtxt})" if pubtxt else "") + f", laŭ {D['short']}."
                kind = f"{{verko: {st}}}"
            elif role == "eldonisto":
                fact = f"{shown} eldonis «{t}»" + (f" ({', '.join(x for x in (e['place'], e['pubyear']) if x)})" if e["place"] or e["pubyear"] else "") + f", laŭ {D['short']}."
                kind = f"{{verko: {st}, eldono}}"
            else:
                verb = {"tradukinto": "estas nomita kiel tradukinto de", "redaktoro": "estas nomita kiel redaktoro de"}.get(role, "estas nomita en la katalogero de")
                fact = (f"{shown} {verb} «{t}»: «{e['resp']}», laŭ {D['short']}." if e["resp"] else
                        f"{shown} {'tradukis' if role == 'tradukinto' else 'redaktis'} «{t}», laŭ {D['short']}.")
                kind = f"{{verko: {st}}}"
            lines.append(f"- $$$ {hp} **{e['year']}** · {kind} · {fact} · {anc} · {loc} · [?] · {conf}")
    print(f"{len(entries)} entries; {sum(1 for e in entries if e['author_sur'])} with a personal author; names judged {len(rows)}; lines {len(lines)} "
          f"for {len({r[5] for r in rows if r[5]})} persons")
    for k, v in sorted(cnt.items(), key=lambda x: -x[1]): print(f"  {v:6d}  {k}")
    for l in lines[:a.show]: print("  ", l[:400])
    if not a.write: print("(dry run: --write writes the return, the tables and the review)"); return
    os.makedirs(D["dir"], exist_ok=True)
    paths = {k: os.path.join(D["dir"], f) for k, f in (("ret", f"facts-return-{a.tag}-bibliografio.md"), ("ent", f"entries-{a.tag}.tsv"),
                                                       ("per", f"persons-{a.tag}.tsv"), ("rev", f"BIBLIOGRAFIO-REVIEW-{a.tag}.md"))}
    for p in paths.values():
        if os.path.exists(p): sys.exit(f"refusing: {os.path.relpath(p, ROOT)} exists")
    with open(paths["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# {D['title']}: the roster's persons by tool (tools/bibliography-extract.py --book {a.book}, {a.tag})\n\n" + "\n".join(lines) + "\n")
    with open(paths["ent"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t"); w.writerow(["para", "line", "year", "author_sur", "author_fore", "title", "resp", "place", "pub", "pubyear", "ext", "series", "notes"])
        for e in entries: w.writerow([e[k] for k in ("n", "line", "year", "author_sur", "author_fore", "title", "resp", "place", "pub", "pubyear", "ext", "series", "notes")])
    with open(paths["per"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t"); w.writerow(["year", "para", "line", "role", "name", "label", "verdict", "how", "candidates", "entry"]); w.writerows(rows)
    held = [r for r in rows if r[6].startswith("held")]
    rev = [f"# The bibliographies' tool: {D['title']} ({a.tag})", "",
           f"`[tools/bibliography-extract.py --book {a.book} --hits {os.path.relpath(a.hits, G)} --tag {a.tag} --write; Ezri. The editor 2026-11-14: the editor said to begin with the bibliographic tool.]`", "",
           f"**{len(entries)} entries** parsed ({sum(1 for e in entries if e['author_sur'])} with a personal author, {sum(1 for e in entries if e['pub'])} with a publisher read); "
           f"**{len(rows)} names judged; {len(lines)} lines for {len({r[5] for r in rows if r[5]})} persons.**", "",
           "## The verdicts", ""] + [f"- {k}: {v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])] + [
           "", "## The siglum proposed (for the editor)", "", f"- {D['siglum']}", "",
           "## Samples of the lines (the first 15)", ""] + [f"- `{l[2:400]}`" for l in lines[:15]] + [
           "", "## Samples of the held (the first 30)", ""] + [f"- ¶ {r[1]} · {r[3]} · {r[4]} · {r[6]} · {r[8][:150]}" for r in held[:30]] + [""]
    open(paths["rev"], "x", encoding="utf-8").write("\n".join(rev))
    print("wrote", ", ".join(os.path.relpath(p, ROOT) for p in paths.values()))

if __name__ == "__main__":
    main()
