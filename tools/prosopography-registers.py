#!/usr/bin/env python3
"""The prosopography's other tables, the five registers (the publishing runbook, step 3; the editor 2026-12-08 19:5x; item (5) of his list, asked for the
registers to be updated and the new ones to be published, handed to Ezri 23:4x; the design approved 23:5x), and the Wikidata columns of the person registers (d19, the
editor 19:5x). Beside prosopography-release.py, whose tables come first. No tokens.

    prosopography-registers.py tables TAG VERSION [--skip STEM ...] [--replace] [--out DIR]
    prosopography-registers.py index
    prosopography-registers.py wikidata [--write]

tables: for every person of smelt TAG (smelt/<stem>/PROFILE-FROZEN-<TAG>.md, as prosopography-release.py tables takes them),
into geniza/prosopografio-eldono/<VERSION>/ beside its four tables (create-only for these five unless --replace):
  people.csv     one row a person: person (the frozen profile's head), full_name and card (the newest bingo card: its main
                 table's row number, «suplemento N», «LK 1905 N», «Nia Diligenta Kolegaro N» or «la tiama gazetaro N»), born and died (the card ribbon's year; the date the
                 frozen profile's birth or death lines give most often within that year, where one leads; the place their
                 «naskiĝis/mortis … en X» names, as the gazetteer's eo.wikipedia title, where one leads), born_facts and
                 died_facts (the lines' IDs), gist_pdf and bio_pdf (the release's file names), wikidata and wikidata_source
                 (the card's article, bingo-card/EOWIKI-BIRTHS-DEATHS-*.tsv, through the index below)
  names.csv      one row a name of a release person in profiles/NAMES-REGISTER.tsv (the runbook: from the live register):
                 the rows whose main_form or same_as is the person's head; not «keep apart», «fact key» or «superseded»
  offices.csv    one row an office span the smelt's tool found (S3-COMPRESSED-<TAG>.md, the S items of kind «ofico»):
                 span id, person, office, from, to, the lines' IDs
  relations.csv  one row a person another names, from the frozen profile's lines of kind renkonto, konflikto,
                 interkonsento, influo, rilato: the object in capitals (role «objekto»), «far:» (role «far»: the other acts
                 on the person), «kun:» (role «kun»: the other shares the act), a copy «⟦kopio el X⟧» whose object is the
                 person (X, role «far»); the other only where a profile of that name exists (profiles/<slug>.md); fact id,
                 date, kind, label, siglum
  works.csv      one row a work, the works list as checked (smelt_works: the list's entries with the reader's merges and
                 splits of WORKS-RETURN-<TAG>.md applied): work id, person, title, also (the merged titles), from (the
                 language or work it was translated from), co_authors, first_date, facts, eble (an uncertain merge or split)

index: one pass over eo.wikipedia's pages-articles dump of 2026-10-01 (sources/web-2026-10-14-scope-register/), every
article and redirect of the main namespace, title -> page id (a redirect -> its target's), and the page-properties dump of the
same date (sources/web-2026-10-29-gazetteer/, as tools/gazetteer.py reads it), page id -> Wikidata id; written to
sources/ocr-work/eowiki-20261001-wikidata.tsv (untracked; remade by this command). A few minutes on one core: not beside a
harvest.

wikidata: the columns «wikidata» and «wikidata_source» at the end of profiles/NAMES-REGISTER.tsv, profiles/SCOPE-REGISTER.tsv
and the newest dowse/IDO-NAMES-<tag>.tsv, set again at every run, every other column untouched; ONLY where the row itself
names an eo.wikipedia article: the register's «eo.wikipedia «Title»» (source or evidence), or, in IDO-NAMES (whose sources
say «eo.wikipedia» without a title), the row's full name that is an article's exact title. Never a guess from a name alone
(namesakes). And dowse/ROSTER-WIKIDATA-<date>.tsv, the full roster's ids by profile stem (the roster is a generated list read
as it stands: a table beside it, not a column), from those rows and the card's; a stem two ids claim is listed, not given.
Without --write, the counts only. SIGLA.tsv's periodicals: after Miles's next commit of it (Miles, 2026-12-09 00:0x).
Ezri, 2026-12-09."""
import bz2, collections, csv, glob, gzip, html, importlib.util, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import factline as FL

ROOT = os.path.dirname(HERE)
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
SM, CARD, PROF = os.path.join(G, "smelt"), os.path.join(G, "bingo-card"), os.path.join(G, "profiles")
DUMP = os.path.join(G, "sources", "web-2026-10-14-scope-register", "eowiki-20261001-pages-articles.xml.bz2")
PROPS = os.path.join(G, "sources", "web-2026-10-29-gazetteer", "eowiki-20261001-page_props.sql.gz")
QIDS = os.path.join(G, "sources", "ocr-work", "eowiki-20261001-wikidata.tsv")
SRC = "eo.wikipedia «{}», Wikidata by the page-properties dump of 2026-10-01"
CARD_ALIAS = {"thisell": "cederblad", "twombly": "twombley",   # as tools/prosopography-pdf.py
              "wahl": "de-wahl", "belmont": "blumenthal", "sepulveda-cuadra": "sepulveda", "fjodor-a-postnikov": "postnikov"}   # Miles, 2026-12-25, release 0.3
REL = {"renkonto", "konflikto", "interkonsento", "influo", "rilato"}
NAMES_OUT = {"keep apart", "fact key"}
_UP = "A-ZÀ-ÖØ-ÞĀ-ſƀ-ɏ"   # every Latin capital (harvest-facts.py's _UP), and Latin Extended's small letters among them
PERSON = re.compile(rf"((?:[{_UP}][{_UP}'’\-]*)(?:\s+[{_UP}][{_UP}'’\-]*)*)(?: \(([^)]{{1,40}})\))?")


def hf():
    """tools/harvest-facts.py as a module, for slug() and canon() (its main() is guarded)"""
    if "_HF" not in globals():
        argv, sys.argv = sys.argv, ["x"]
        s = importlib.util.spec_from_file_location("hf", os.path.join(HERE, "harvest-facts.py"))
        m = importlib.util.module_from_spec(s); s.loader.exec_module(m); globals()["_HF"] = m
        sys.argv = argv
    return globals()["_HF"]


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower().strip()


def rows_tsv(p):
    return list(csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))


# ---------------------------------------------------------------- the Wikidata index

def index():
    pages, redirect = {}, {}
    T, I, R, NS = re.compile(r"<title>(.*?)</title>"), re.compile(r"<id>(\d+)</id>"), re.compile(r'<redirect title="(.*?)"'), re.compile(r"<ns>(\d+)</ns>")
    title = pid = None; ns = None
    for l in bz2.open(DUMP, "rt", encoding="utf-8", errors="replace"):
        if "<title>" in l:
            m = T.search(l); title, pid, ns = html.unescape(m.group(1)) if m else None, None, None; continue
        if title is None: continue
        if ns is None and "<ns>" in l: ns = NS.search(l).group(1); continue
        if pid is None and "<id>" in l:
            pid = I.search(l).group(1)
            if ns == "0": pages[title] = pid
            continue
        if "<redirect" in l and ns == "0":
            m = R.search(l)
            if m: redirect[title] = html.unescape(m.group(1))
            continue
        if "<revision>" in l and pid is not None: title = None
    q = {}
    for line in gzip.open(PROPS, "rt", encoding="utf-8", errors="replace"):
        for p, x in re.findall(r"\((\d+),'wikibase_item','(Q\d+)'", line): q[p] = x
    os.makedirs(os.path.dirname(QIDS), exist_ok=True)
    n = collections.Counter()
    with open(QIDS, "w", encoding="utf-8") as fh:
        fh.write("title\tpageid\tredirect_to\twikidata\n")
        for t, p in pages.items():
            to = redirect.get(t, "")
            qq = q.get(pages.get(to, ""), "") if to else q.get(p, "")
            fh.write(f"{t}\t{p}\t{to}\t{qq}\n"); n["redirect" if to else "article"] += 1; n["with id"] += bool(qq)
    print(f"{os.path.relpath(QIDS, G)}: {n['article']:,} articles, {n['redirect']:,} redirects, {n['with id']:,} with a Wikidata id")


def qids():
    if not os.path.exists(QIDS): sys.exit(f"no {os.path.relpath(QIDS, G)}: run `prosopography-registers.py index` first")
    out = {}
    for l in open(QIDS, encoding="utf-8").read().split("\n")[1:]:
        f = l.split("\t")
        if len(f) == 4: out[f[0]] = (f[3], f[2])
    return out


def q_of(Q, title):
    """(Q, the article's title as cited, the redirect's target if any) for an eo.wikipedia title; the first letter as the
    wiki capitalises it"""
    t = title.strip().replace("_", " ")
    if t and t[0].islower(): t = t[0].upper() + t[1:]
    x = Q.get(t)
    return (x[0], t, x[1]) if x and x[0] else ("", t, "")


# ---------------------------------------------------------------- the card

def card():
    vs = sorted({re.search(r"bingo-card-v(\d+(?:\.\d+)*)\.csv$", f).group(1) for f in glob.glob(os.path.join(CARD, "bingo-card-v*.csv"))
                 if re.search(r"bingo-card-v(\d+(?:\.\d+)*)\.csv$", f)}, key=lambda v: [int(x) for x in v.split(".")])
    v = vs[-1]; out = {}
    for suffix, label in (("", "{}"), ("-supplement", "suplemento {}"), ("-lk1905", "LK 1905 {}"),
                          ("-ndk", "Nia Diligenta Kolegaro {}"), ("-gazetaro", "la tiama gazetaro {}")):   # the fourth and fifth parts (Miles, 2026-12-25)
        p = os.path.join(CARD, f"bingo-card-v{v}{suffix}.csv")
        if not os.path.exists(p): continue
        for i, r in enumerate(csv.DictReader(open(p, encoding="utf-8")), 1):
            out.setdefault(r["stem"], []).append((label.format(i), r))
    return v, out


def card_row(C, stem):
    """The person's row: by the stem or its alias; else by the stem's last word, only where the row's full name has a word that
    begins with the stem's first («rene-lemaire» is René, not Charles; until 2026-12-25 a shared surname gave René Lemaire,
    Christian Schmidt and Aleksandr Postnikov the card number, full name, birth and death of their namesakes. Miles)."""
    for want in (CARD_ALIAS.get(stem, stem), stem):
        if want in C: return C[want][0]
    given = stem.split("-")[0]
    for row in C.get(stem.split("-")[-1], []) if "-" in stem else []:
        if any(w.startswith(given) for w in hf().slug(row[1].get("full_name") or "").split("-")): return row
    return None, None


def ribbon_year(seq, marks):
    for t in filter(None, (x.strip() for x in (seq or "").split("→"))):
        if any(m in t for m in marks):
            y = re.search(r"\d{4}", t)
            return y.group(0) if y else ""
    return ""


# ---------------------------------------------------------------- the five tables

PLACE = {"naskiĝo": re.compile(rf"naski[ĝg]is\b[^.;]*?\ben ([{_UP}][\w'’\-]+(?:[ \-][{_UP}][\w'’\-]+)?)"),
         "morto": re.compile(rf"mortis\b[^.;]*?\ben ([{_UP}][\w'’\-]+(?:[ \-][{_UP}][\w'’\-]+)?)")}


def life(prof, kind, year, gz):
    """(date, place, [line numbers]) of a birth or death from the frozen profile's own lines of that kind (copies out)"""
    ls = []
    for i, l in enumerate(prof, 1):
        if not l.startswith("- $$$"): continue
        f = FL.fields(l)
        if not f or "⟦kopio el" in l: continue
        if f["kind"].strip("{}").split(";")[0].split(":")[0].strip() != kind: continue
        ls.append((i, f))
    def lead(c):
        if not c: return ""
        top = c.most_common(2)
        return top[0][0] if len(top) == 1 or top[0][1] > top[1][1] else ""
    if not year:   # not on the card's ribbon: the year the lines give most often, where one leads
        year = lead(collections.Counter(m.group(0) for _, f in ls for m in [re.match(r"\d{4}", f["date"])] if m))
    own = [(i, f) for i, f in ls if year and f["date"].startswith(year)]
    full = collections.Counter(f["date"] for _, f in own if re.fullmatch(r"\d{4}-\d\d-\d\d", f["date"]))
    month = collections.Counter(f["date"] for _, f in own if re.fullmatch(r"\d{4}-\d\d", f["date"]))
    date = lead(full) or lead(month) or year
    places = collections.Counter()
    for _, f in own or ls:
        m = PLACE[kind].search(f["fact"])
        if m and not re.match(r"\d", m.group(1)):
            t, _ = gz.resolve(m.group(1))
            if t: places[t] += 1
    return date, lead(places), [i for i, _ in (own or ls)]


def head_of(prof, stem):
    """The person's main form: the frozen profile's heading where it is one («DE BEAUFRONT»); where it is a description
    («Commandant Charles Lemaire (Brussels; …)», the profiles split from a shared surname), the lines' own head with the
    heading's forenames as its qualifier, as the register writes them («LEMAIRE (Charles)»)."""
    m = re.match(r"# (.+?) — ", prof[0]); h = m.group(1) if m else stem.upper()
    if PERSON.fullmatch(h): return h
    c = collections.Counter(f["head"] for l in prof if l.startswith("- $$$") and "⟦kopio el" not in l for f in [FL.fields(l)] if f)
    if not c: return h
    sur = c.most_common(1)[0][0]
    fore = [w for w in re.sub(r"\s*[(«].*", "", h).split() if fold(w) not in fold(sur).split() and w != "Commandant"]
    return f"{sur} ({' '.join(fore)})" if fore else sur


def own_forenames(form, head, full):
    """True where form is «HEAD (forenames)» and every word in the brackets is one of the person's own forenames on the card, written out,
    shortened or as an initial («BOURLET (Carlo)», «BEAUCHEMIN (A. P.)»); never «DAVIDOV (Georgo K.)» on Jonko's card, nor a wife's row."""
    m = re.fullmatch(r"(.+?) \(([^()]+)\)", form or "")
    if not m or fold(m.group(1)) != re.sub(r" \([^)]*\)$", "", fold(head)): return False
    eo = lambda s: [w for w in re.findall(r"[^\W\d_]+", fold(s).replace("ł", "l").replace("ø", "o")) if w not in ("de", "da", "la", "van", "von")]
    sur = set(eo(re.sub(r" \([^)]*\)$", "", head)))
    q = re.search(r" \(([^)]*)\)$", head)   # a head with its own forenames («LEMAIRE (René)») is compared with those, not with the card
    own = [w for w in eo(q.group(1) if q else full) if w not in sur]; want = [w for w in eo(m.group(2)) if w not in sur]
    same = lambda x, y: x == y or (min(len(x), len(y)) <= 2 and (x.startswith(y) or y.startswith(x))) or (len(x) > 3 and len(y) > 3 and x[:4] == y[:4])
    return bool(want and own) and same(want[0], own[0]) and all(any(same(x, y) for y in own) for x in want)


# the full names of smelted people the bingo card has no row for (2026-12-20), for names_of()
FULL_NAMES = {"borovko": "Nikolaj Afrikanoviĉ Borovko", "collinson": "W. E. Collinson", "hankel": "Marie Hankel", "majnov": "Vladimir Vladimiroviĉ Majnov",
              "saharov": "Aleksandr Andrejeviĉ Saĥarov", "sepulveda-cuadra": "Luis Enrique Sepúlveda Cuadra", "stamatiadis": "Anakreon Stamatiadis",
              "wahl": "Edgar de Wahl", "witteryck": "A.-J. Witteryck"}


def names_of(head, reg, full=""):
    """The register's rows for the person: the main form or same_as the head itself, or (2026-12-20, Ezri: such rows were
    left out before) the head with the person's own forenames in brackets."""
    k = fold(head)
    return [r for r in reg if (fold(r.get("main_form")) == k or fold(r.get("same_as")) == k
                               or own_forenames(r.get("main_form"), head, full))
            and (r.get("relation") or "").strip() not in NAMES_OUT and not (r.get("status") or "").startswith("superseded")]


def offices(d, tag):
    out = []
    for p in sorted(glob.glob(os.path.join(d, f"S3-COMPRESSED-{tag}*.md"))):
        if "-read-" in p or p.endswith("-reader.md"): continue
        for l in open(p, encoding="utf-8"):
            m = re.match(r"^- \*\*(S\d+)\*\* · (.*)$", l.rstrip("\n"))
            if not m: continue
            hp = m.group(2).split(" · ")
            if len(hp) < 2: continue
            kind, _, obj = hp[1].partition(" / ")
            if kind.strip() != "ofico": continue
            ys = re.findall(r"\d{4}", hp[0])
            ls = [int(x) for x in re.findall(r"\bL(\d+)\b", m.group(2).rpartition(": ")[2])]
            out.append((m.group(1), re.sub(r"\s*\(atestita:.*", "", obj).strip(" |"), ys[0] if ys else "", ys[-1] if ys else "", ls))
    return out


def relations(prof, head, exists):
    """[(line, other, role, kind)] for the person whose frozen profile this is"""
    me = fold(head); out = []
    for i, l in enumerate(prof, 1):
        if not l.startswith("- $$$"): continue
        f = FL.fields(l)
        if not f: continue
        parts = [x.strip() for x in f["kind"].strip("{}").split(";")]
        far = [x.split(":", 1)[1].strip() for x in parts if x.startswith("far:")]
        kun = [x.split(":", 1)[1].strip() for x in parts if x.startswith("kun:")]
        src = re.search(r"⟦kopio el ([^⟧]+?)\s*⟧", l)
        for h in [parts[0]] + [x[1:].strip() for x in parts[1:] if x.startswith("+")]:
            k, _, obj = h.partition(":")
            k = k.strip()
            if k not in REL: continue
            seg = re.match(r"^(.*?)(?:\s*[,:].*)?$", obj.strip()).group(1)
            found = []
            for p in re.split(r"\s+kaj\s+", seg):
                m = PERSON.fullmatch(p.strip())
                if m: found.append((p.strip(), "objekto"))
            for x in far:
                for p in re.split(r"\s*,\s*|\s+kaj\s+", x):
                    if PERSON.fullmatch(p.strip()): found.append((p.strip(), "far"))
            for x in kun:
                for p in re.split(r"\s*,\s*|\s+kaj\s+", x):
                    if PERSON.fullmatch(p.strip()): found.append((p.strip(), "kun"))
            if src and any(fold(o) == me for o, r in found if r == "objekto") and not far:
                found.append((src.group(1).strip(), "far"))
            seen = set()
            for o, role in found:
                if fold(o) == me or (o, role) in seen or not exists(o): continue
                seen.add((o, role)); out.append((i, o, role, k))
    return out


def tables(tag, version, skip, replace, out=None):
    import smelt_works as SW
    sys.path.insert(0, HERE)
    import gazetteer as GZ
    test = out is not None   # --out DIR: a trial cut elsewhere, which may run before the index (its ids then empty)
    out = out or os.path.join(G, "prosopografio-eldono", version)
    names = ["people.csv", "names.csv", "offices.csv", "relations.csv", "works.csv"]
    there = [n for n in names if os.path.exists(os.path.join(out, n))]
    if there and not replace: sys.exit(f"{', '.join(there)} exist in {os.path.relpath(out, G)} (--replace)")
    if not test and not os.path.exists(os.path.join(out, "facts.csv")): sys.exit(f"no {os.path.relpath(out, G)}/facts.csv: prosopography-release.py tables first")
    stems = sorted(p.split(os.sep)[-2] for p in glob.glob(os.path.join(SM, "*", f"PROFILE-FROZEN-{tag}.md")) if p.split(os.sep)[-2] not in skip)
    Q = qids() if not test or os.path.exists(QIDS) else {}
    os.makedirs(out, exist_ok=True); cv, C = card(); gz = GZ.Index()
    wiki = {}
    for p in sorted(glob.glob(os.path.join(CARD, "EOWIKI-BIRTHS-DEATHS-*.tsv")))[-1:]:
        wiki = {r["stem"]: r for r in rows_tsv(p)}
    reg = rows_tsv(os.path.join(PROF, "NAMES-REGISTER.tsv"))
    H = hf()
    exists = lambda o: os.path.exists(os.path.join(PROF, H.slug(H.canon(re.sub(r" \([^)]*\)$", "", o))) + ".md")) or \
        os.path.exists(os.path.join(PROF, H.slug(H.canon(o)) + ".md"))
    labels_of = lambda stem: {int(f[0][1:]): f[1] for l in open(os.path.join(SM, stem, f"LABELS-{tag}.tsv"), encoding="utf-8")
                              for f in [l.rstrip("\n").split("\t")] if len(f) > 1 and re.match(r"L\d+$", f[0])}
    W = {n: csv.writer(open(os.path.join(out, n), "w", encoding="utf-8", newline="")) for n in names}
    W["people.csv"].writerow(["person", "full_name", "stem", "card", "born", "born_place", "born_facts", "died", "died_place",
                              "died_facts", "gist_pdf", "bio_pdf", "wikidata", "wikidata_source"])
    W["names.csv"].writerow(["person", "name", "relation", "main_form", "same_as", "from", "to", "source", "status"])
    W["offices.csv"].writerow(["span", "person", "office", "from", "to", "facts"])
    W["relations.csv"].writerow(["fact", "person", "other", "role", "kind", "date", "label", "siglum"])
    W["works.csv"].writerow(["work", "person", "title", "also", "from", "co_authors", "first_date", "facts", "eble"])
    n = collections.Counter(); nocard = []
    gist = f"prosopografio-v{version}-skizaj-biografioj.pdf"
    for stem in stems:
        d = os.path.join(SM, stem); pid = lambda x: f"{stem}:{tag}:{x}"
        prof = open(os.path.join(d, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read().split("\n")
        head = head_of(prof, stem)
        no, cr = card_row(C, stem)
        if cr is None: nocard.append(stem)
        by, dy = ribbon_year((cr or {}).get("tags_in_sequence"), "*"), ribbon_year((cr or {}).get("tags_in_sequence"), "†‡")
        b, bp, bl = life(prof, "naskiĝo", by, gz); dd, dp, dl = life(prof, "morto", dy, gz)
        w = wiki.get(CARD_ALIAS.get(stem, stem)) or wiki.get(stem)
        art = (w or {}).get("article", "")
        q, t, to = q_of(Q, art) if art and not re.match(r"(Ĝermolisto|Listo)\b", art) else ("", "", "")
        bio = f"prosopografio-v{version}-biografio-{stem}.pdf"
        W["people.csv"].writerow([head, (cr or {}).get("full_name", ""), stem, no or "", b, bp, " ".join(pid(f"L{i}") for i in bl), dd, dp,
                                  " ".join(pid(f"L{i}") for i in dl), gist, bio if os.path.exists(os.path.join(G, "prosopografio-pdf", bio)) else "",
                                  q, SRC.format(t) + (f" (a redirect to «{to}»)" if to else "") if q else ""])
        n["people"] += 1; n["wikidata"] += bool(q); n["born place"] += bool(bp); n["born full"] += bool(re.fullmatch(r"\d{4}-\d\d-\d\d", b))
        for r in names_of(head, reg, (cr or {}).get("full_name") or FULL_NAMES.get(stem, "")):
            W["names.csv"].writerow([head] + [r.get(k) or "" for k in ("name", "relation", "main_form", "same_as", "from", "to", "source", "status")]); n["names"] += 1
        for sid, off, fr, to_, ls in offices(d, tag):
            W["offices.csv"].writerow([pid(sid), head, off, fr, to_, " ".join(pid(f"L{x}") for x in ls)]); n["offices"] += 1
        lab = labels_of(stem)
        for i, o, role, k in relations(prof, head, exists):
            f = FL.fields(prof[i - 1]); lb = lab.get(i, "")
            sg = (re.match(r"([^\s:]+)", lb) or [None, ""])[1]
            W["relations.csv"].writerow([pid(f"L{i}"), head, o, role, k, f["date"], lb, "" if sg in ("?", "siglo") else sg]); n["relations"] += 1
        sure, unsure, bad, splits = SW.merges(d, tag)
        es = SW.joined(SW.entries(prof), sure, splits)
        eb = {}
        t_of = {e[5]: e[0] for e in es}
        for ks, why in unsure:
            if why.startswith("÷"): eb[ks[0]] = "eble pluraj verkoj"; continue
            for k in ks[1:]: eb.setdefault(k, f"eble la sama verko kiel «{t_of.get(ks[0], ks[0])}»")
        for j, e in enumerate(es, 1):
            W["works.csv"].writerow([pid(f"W{j}"), head, e[0], " | ".join(e[6]), e[1], " | ".join(e[2]), e[3], " ".join(pid(f"L{x}") for x in e[4]), eb.get(e[5], "")])
            n["works"] += 1
        n["bad merges"] += len(bad)
    print(f"{os.path.relpath(out, G)}: card v{cv}; {n['people']} people ({n['wikidata']} with a Wikidata id, {n['born full']} a full birth date, "
          f"{n['born place']} a birthplace); {n['names']:,} names; {n['offices']:,} office spans; {n['relations']:,} relations; "
          f"{n['works']:,} works ({n['bad merges']} merges the works tool refused)")
    if nocard: print("  not on the card:", ", ".join(nocard))


# ---------------------------------------------------------------- the registers' columns

CITED = re.compile(r"eo\.wikipedia[^«\n]{0,20}«([^»]+)»")


def set_columns(p, value_of, write):
    """the two columns at the end of a TSV register, set again for every row; comment lines and every other column kept"""
    lines = open(p, encoding="utf-8").read().split("\n")
    end = lines[-1] == ""
    if end: lines = lines[:-1]
    hi = next(i for i, l in enumerate(lines) if not l.startswith("#"))
    hdr = lines[hi].split("\t")
    had = hdr[-2:] == ["wikidata", "wikidata_source"]
    if had: hdr = hdr[:-2]
    width = len(hdr); n = collections.Counter(); out = []
    long = [i + 1 for i, l in enumerate(lines) if i > hi and not l.startswith("#") and l.strip() and len(l.split("\t")) > width + (2 if had else 0)]
    if long: sys.exit(f"{os.path.relpath(p, G)}: rows wider than the header (lines {long[:10]}): refusing, nothing written")
    for i, l in enumerate(lines):
        if i < hi or l.startswith("#"): out.append(l); continue
        if i == hi: out.append("\t".join(hdr + ["wikidata", "wikidata_source"])); continue
        if not l.strip(): out.append(l); continue
        f = l.split("\t")[:width]
        f += [""] * (width - len(f))
        r = dict(zip(hdr, f))
        q, src = value_of(r)
        n["rows"] += 1; n["with id"] += bool(q)
        out.append("\t".join(f + [q, src]))
    if write: open(p, "w", encoding="utf-8").write("\n".join(out) + ("\n" if end else ""))
    return n


def wikidata(write):
    Q = qids(); H = hf()
    by_stem = collections.defaultdict(set)
    def cited(text, stem_of, own=()):
        """the article the row cites: of the «…» in its eo.wikipedia citation (to the next «;») that are titles, the one
        the row's own names are, else the only one; or, for «a title naming the man's article» (the card's redirects
        table), the row's own name, a redirect to the article"""
        text = text or ""
        if "a title naming the man's article" in text:
            for nm in own:
                q, t, to = q_of(Q, nm or "")
                if q: break
            else: return "", ""
        else:
            ts = [x for seg in re.findall(r"eo\.wikipedia\b[^;]*", text) for x in re.findall(r"«([^»]{1,120})»", seg)]
            hits = [x for x in dict.fromkeys(ts) if q_of(Q, x)[0]]
            mine = [x for x in hits if fold(x) in {fold(re.sub(r" \([^)]*\)$", "", n or "")) for n in own} | {fold(n or "") for n in own}]
            pick = mine[0] if mine else (hits[0] if len(hits) == 1 else None)
            if not pick: return "", ""
            q, t, to = q_of(Q, pick)
        st = stem_of()
        if st: by_stem[st].add((q, t))
        return q, SRC.format(t) + (f" (a redirect to «{to}»)" if to else "")
    roster = sorted(glob.glob(os.path.join(G, "dowse", "ROSTER-FULL-CROSS-ARC-*.txt")))[-1]
    on = {l.split()[0] for l in open(roster, encoding="utf-8") if l.strip() and not l.startswith("#")}
    def stem(name):
        """the profile stem of a register's name: «SUR (Forename)» is the split profile «forename-sur» or «sur-forename»,
        never the bare surname's (a bin of namesakes); a bare «SUR» is «sur»"""
        name = (name or "").strip()
        if not name: return ""
        m = re.match(r"^(.*?) \(([^)]*)\)$", name)
        cands = [H.slug(H.canon(m.group(2) + " " + m.group(1))), H.slug(H.canon(name))] if m else [H.slug(H.canon(name))]
        hit = next((c for c in cands if c in on), None)
        if hit: return hit
        # the bare surname's profile, marked: it may hold namesakes (the table's «how»)
        bare = H.slug(H.canon(m.group(1))) if m else ""
        return f"{bare}\tsurname" if bare in on else cands[0]
    paths = {"names": os.path.join(PROF, "NAMES-REGISTER.tsv"), "scope": os.path.join(PROF, "SCOPE-REGISTER.tsv")}
    ido = sorted(glob.glob(os.path.join(G, "dowse", "IDO-NAMES-*.tsv")), key=lambda p: os.path.basename(p))
    ido = [p for p in ido if re.search(r"IDO-NAMES-\d{4}-\d\d-\d\d[a-z]*\.tsv$", p)]
    res = {}
    res["names"] = set_columns(paths["names"], lambda r: cited(r.get("source"), lambda: stem(r.get("main_form")) if re.fullmatch(rf"[{_UP}][{_UP}'’\- ]+(?: \(.*\))?", r.get("main_form") or "") else "",
                                                               (r.get("name"), r.get("same_as"), r.get("main_form"))), write)
    res["scope"] = set_columns(paths["scope"], lambda r: cited(r.get("evidence"), lambda: stem(r.get("name")), (r.get("name"),)), write)
    if ido:
        def ido_value(r):
            if "eo.wikipedia" not in (r.get("sources") or ""): return "", ""
            for full in (x.strip() for x in (r.get("full names") or "").split("|")):
                q, t, to = q_of(Q, full) if full else ("", "", "")
                if q:
                    by_stem[r["key"]].add((q, t))
                    return q, SRC.format(t) + " (the row's full name, an article's exact title; the row's sources name eo.wikipedia)"
            return "", ""
        res[os.path.basename(ido[-1])] = set_columns(ido[-1], ido_value, write)
    for p in sorted(glob.glob(os.path.join(CARD, "EOWIKI-BIRTHS-DEATHS-*.tsv")))[-1:]:
        for r in rows_tsv(p):
            a = r.get("article", "")
            if a and not re.match(r"(Ĝermolisto|Listo)\b", a):
                q, t, _ = q_of(Q, a)
                if q: by_stem[r["stem"]].add((q, t))
    for k, c in res.items(): print(f"{k}: {c['rows']:,} rows, {c['with id']:,} with a Wikidata id")
    # a stem the profile's own name reaches («name»), or only its surname («surname»: the profile may hold namesakes); the
    # surname's claims kept apart from the name's, never mixed
    claims = collections.defaultdict(set)
    for k, v in by_stem.items():
        s, _, how = k.partition("\t")
        if s in on: claims[(s, how or "name")] |= v
    named = {s for s, how in claims if how == "name"}
    rows = []
    for (s, how), v in sorted(claims.items()):
        if how == "surname" and s in named: continue
        qs = sorted(v)
        one = len({q for q, _ in qs}) == 1
        rows.append((s, qs[0][0] if one else "?", " | ".join(dict.fromkeys(f"«{t}»" if one else f"{q} «{t}»" for q, t in qs)),
                     "the profile's name" if how == "name" else "the surname only: the profile may hold namesakes"))
    date = re.search(r"(\d{4}-\d\d-\d\d[a-z]*)\.txt$", roster).group(1)
    rp = os.path.join(G, "dowse", f"ROSTER-WIKIDATA-{date}.tsv")
    c = collections.Counter(("name" if r[3].startswith("the profile") else "surname", r[1] != "?") for r in rows)
    print(f"{os.path.relpath(rp, G)}: of {os.path.basename(roster)}'s stems, {c[('name', True)]:,} by the profile's name "
          f"({c[('name', False)]} two ids), {c[('surname', True)]:,} by the surname only ({c[('surname', False)]} two ids)")
    if write:
        with open(rp, "w", encoding="utf-8") as fh:
            fh.write(f"# The full roster's Wikidata ids by profile stem (tools/prosopography-registers.py wikidata, roster {date}): from the rows\n"
                     "# of the names and scope registers and IDO-NAMES that name an eo.wikipedia article, and the card's articles. «how»: the\n"
                     "# profile's own name, or the surname only (the register's «SUR (Forename)» with no profile of its own: the bare\n"
                     "# surname's profile may hold namesakes). Two ids for one stem: «?» and both. The dumps of 2026-10-01.\n"
                     "stem\twikidata\tarticle\thow\n")
            for r in rows: fh.write("\t".join(r) + "\n")


def main():
    import smelt_s5_gate; smelt_s5_gate.gate("prosopography-registers.py")   # no release while a smelt's S5 is open, as the tables tool
    a = sys.argv[1:]
    if a[:1] == ["index"]: return index()
    if a[:1] == ["wikidata"]: return wikidata("--write" in a)
    if len(a) < 3 or a[0] != "tables": sys.exit(__doc__)
    skip = [s for s in (a[a.index("--skip") + 1:] if "--skip" in a else []) if not s.startswith("--")]
    skip = [s for s in skip if s != "--out" and (("--out" not in a) or s != a[a.index("--out") + 1])]
    tables(a[1], a[2], skip, "--replace" in a, a[a.index("--out") + 1] if "--out" in a else None)


if __name__ == "__main__":
    main()
