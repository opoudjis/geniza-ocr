#!/usr/bin/env python3
r"""biblio-trial.py — the bibliography by the person, tried on a few biographies (the design's step 4-5, by tool alone).

    python3 tools/biblio-trial.py STEM [STEM ...] [--tag 2026-12-14s]     writes geniza/smelt/BIBLIO-TRIAL-<today>.md

WHY (ocr/method/BIBLIOGRAPHY-BY-PERSON-DESIGN-2026-12-19.md, sections 8-9; the editor 2026-12-19 11:3x). The section «Verkoj laŭ la fontoj» becomes the person's bibliography (ruled 09:2x: one
section): each work a library holds is cited in full; a work known only from our sources keeps its present form; a work the
libraries hold that no source mentions is added at its date. RULED 09:2x: ruled by the editor.

HOW. The «Verkoj laŭ la fontoj» entries of the biography's S4-LABELLED view («- **Title** (ankaŭ «…»): unue DATE [refs]») against
the catalogue works of sources/web-2026-12-19-catalogue-authors/TRIAGE.tsv (kind «verko»; tools/catalogue-authors.py). An entry
and a work are joined where a folded title (the entry's or an «ankaŭ» form) and the work's title proper are equal, or one begins
the other over 15 letters or more, and the years are within two (an undated side joins on the title). Nothing is decided by a
reader here: the trial shows what the tool alone gives. Write-set: the trial file only. Ezri, 2026-12-19."""
import csv, datetime, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
TRI = os.path.join(G, "sources", "web-2026-12-19-catalogue-authors", "TRIAGE.tsv")
ENTRY = re.compile(r"^- \*\*(.+?)\*\*(?: \((.*)\))?: (?:unue (\S+)|sen dato) (\[.*\])\s*$")
SERVER = {"onb": "Aŭstra Nacia Biblioteko", "slsp": "swisscovery", "dnb": "Germana Nacia Biblioteko", "bnf": "Franca Nacia Biblioteko",
          "sudoc": "SUDOC", "libris": "LIBRIS", "bnpl": "Pola Nacia Biblioteko", "trove": "Trove", "uea": "Biblioteko de UEA",
          # printed bibliographies and indexes (2026-12-24; tools/works-indexes.py, profiles/WORKS-INDEXES.tsv); no comma in a name
          "rs-csp": "Catalogue of Scientific Papers", "icsl": "International Catalogue of Scientific Literature", "dietrich": "Dietrich",
          "polybiblion": "Polybiblion", "rgpl": "Readers' Guide", "poole": "Poole's Index"}


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9а-я]+", " ", s).strip()


def proper(t):
    """a catalogue title's title proper: before « / » (the statement of responsibility) and before « = » (a parallel title)"""
    return re.split(r"\s+[/=]\s+", re.sub(r"[\x88\x89\x98\x9c]", "", t))[0].strip()   # the catalogues' non-sorting marks out (2026-12-21)


def same(a, b):
    a, b = fold(a), fold(b)
    if not a or not b: return False
    if a == b: return True
    s, l = sorted((a, b), key=len)
    return len(s) >= 15 and l.startswith(s)


def year(s):
    m = re.search(r"1[6-9]\d\d|20\d\d", s or "")
    return int(m.group(0)) if m else None


def author(heading, surname=""):
    """«Lloyd, Richard J. 1846-1906 (DE-588)… aut» → «Lloyd, Richard J.»"""
    h = re.sub(r"^(?:\d{3}-\d\d|\d+\\p)\s+", "", heading)
    h = re.sub(r"<<(de|du|von|van|della|di)>>", r"\1", h)
    # the codes of the catalogues out of the name (2026-12-21): «1\p», «Verfasser», «(RERO)A00…», «(IDREF)…», «cre», the BnF's «(02)» and roles
    h = re.split(r"\s+(?:\(?\d{4}|1\d\.\.|\((?:DE-588|RERO|IDREF)\)|\(\d\d\)|\((?:Dr|Mme|Mlle|Prof)\.?\)|<<|Verfasser|Adressat|Abgebildet|MitarbeiterIn|"
                 r"(?:aut|cre|trl|edt|oth|ctb|abg|rcp|cmp|wpr|aui|fon|ive|sng)\b)|\.\s+(?=[A-ZÉ][a-zé]{4,})", h)[0]
    h = h.strip(" ,.")
    ws = h.split()
    if "," not in h and len(ws) > 1 and surname and fold(ws[-1]) == fold(surname): h = f"{ws[-1]}, {' '.join(ws[:-1])}"   # «Felix Moscheles»
    return h + ("." if re.search(r"\b[A-Z]$", h) else "")


# THE ROLES (the editor, 2026-12-21; 172 of 453 works were printed as the person's own
# though the library has him as editor, translator …). From DETAILS.tsv (catalogue-authors.py details): an author by a library's code
# is the author; else the coded roles, named after the name; a library without codes (LIBRIS, Trove, UEA, the Polish one) counts as
# author only where no other names a role; a swisscovery «added» name without a code gets no claim
AUTHOR = {"aut", "cre", "author.", "070", "Auteur_du_texte", "Auteur_du_texte_/_Autrice_du_texte", "Auteur_ou_responsable_intellectuel",
          "Auteur_adapté", "lyr", "Verfasser"}
ROLES = {"trl": "tradukinto", "730": "tradukinto", "Traducteur": "tradukinto", "edt": "redaktinto", "340": "redaktinto", "Rédacteur": "redaktinto",
         "Éditeur_scientifique": "redaktinto", "ctb": "kunlaborinto", "oth": "kunlaborinto", "205": "kunlaborinto", "Collaborateur": "kunlaborinto",
         "aui": "aŭtoro de la antaŭparolo", "wpr": "aŭtoro de la antaŭparolo", "080": "aŭtoro de la antaŭparolo", "Préfacier": "aŭtoro de la antaŭparolo",
         "cmp": "komponinto", "230": "komponinto", "Compositeur": "komponinto", "sng": "kantinto", "721": "kantinto", "Chant": "kantinto",
         "fon": "fondinto", "ive": "intervjuito", "651": "eldondirektoro", "pbd": "eldondirektoro", "Directeur_de_publication": "eldondirektoro",
         "ill": "ilustrinto", "440": "ilustrinto", "Illustrateur": "ilustrinto", "pbl": "eldoninto", "650": "eldoninto"}
NOT_HIS = {"abg", "rcp", "dte", "660", "280", "Auteur_de_lettres", "Destinataire_de_lettres"}   # depicted, a letter to him, a dedication: no work of his


def role(w, det):
    """-> (the role in Esperanto, "" for the author; True where the record is no work of his: a picture, a letter to him)"""
    cs = [c for i in w["ids"].split() for c in det.get((w["stem"], i), "").split()]
    coded = [c for c in cs if not c.startswith("-")]
    if any(c in AUTHOR for c in coded): return "", False
    if coded and all(c in NOT_HIS for c in coded): return "", True
    names = list(dict.fromkeys(ROLES[c] for c in coded if c in ROLES))
    if names: return " kaj ".join(names), False
    if "-main" in cs or any(s in w["servers"].split(",") for s in ("libris", "bnpl", "trove", "uea")): return "", False
    return ("rolo ne indikita" if cs else ""), False


def bal(s):
    """an entry's title with its closing quotation mark, where the list's maker cut it off («artikolo en «The Law Times»)"""
    n = s.count("«") - s.count("»")
    return s + "»" * n if n > 0 else s


def formal(w):
    """the work cited formally: Author (role, if not the author). Year. *Title*. Place: Publisher. — or, in a host: «Title». *Host*, parts."""
    au = re.sub(r",? (?:author|editor|translator)\.?$", "", author(w["heading"], w["head"].split("(")[0].strip()))
    if w.get("rolo"): au = f"{au} ({w['rolo'].replace('tradukinto', 'trad.')})"   # «(trad.)», the editor's form, 2026-12-24 22:43
    y = w["year"] or "s.d"
    t = proper(w["title"]).rstrip(" .:;,/")
    if w.get("host"):
        host, _, parts = w["host"].partition("; ")
        cit = f"{au.rstrip('.')}. {y}. «{t}». *{host.strip()}*" + (f", {parts.strip()}" if parts.strip() else "") + "."
    else:
        # the catalogues' English for «no place, no publisher» (Javal 1905, 2026-12-24)
        eo = lambda x, k: k if re.search(r"not identified", x or "", re.I) else x
        imp = ": ".join(x for x in (eo(w.get("place", ""), "[s.l.]"), eo(w.get("publisher", ""), "[s.n.]")) if x)
        cit = f"{au.rstrip('.')}. {y}. *{t}*." + (f" {imp}." if imp else "")
    libs = ", ".join(SERVER.get(s, s) for s in w["servers"].split(","))
    if w.get("cito"): return w["cito"] + f" ⟨{libs}⟩"   # from a printed index: the judged citation as it stands
    return re.sub(r"[\x88\x89\x98\x9c]", "", cit) + f" ⟨{libs}⟩"   # the non-sorting marks, in any part


def parse_entries(lines):
    out = []
    for l in lines:
        e = ENTRY.match(l)
        if e:
            al = re.findall(r"«([^«»]+)»", re.sub(r"◊\?[^;]*", "", e.group(2) or ""))   # the «ankaŭ» forms, not an «eble» note's
            out.append({"title": e.group(1), "also": al, "date": e.group(3) or "", "refs": e.group(4), "line": l})
    return out


def verkoj(stem, tag):
    p = os.path.join(G, "smelt", stem, f"S4-LABELLED-{tag}.md")
    t = open(p, encoding="utf-8").read()
    m = re.search(r"^#+ (?:\d+\. )?Verkoj laŭ la fontoj\s*$(.*?)(?=^#)", t, re.M | re.S)
    out = []
    for l in (m.group(1).split("\n") if m else []):
        e = ENTRY.match(l)
        if e:
            al = re.findall(r"«([^«»]+)»", e.group(2) or "")
            out.append({"title": e.group(1), "also": al, "date": e.group(3), "refs": e.group(4), "line": l})
    return out


FOLDER = {"postnikov": "fjodor-a-postnikov", "lemaire": "charles-lemaire", "atanasov": "georgi-atanasov", "morin": "anselmo-morin", "lojko": "ivan-markovic-lojko",
          "trompeter": "w-h-trompeter", "meier": "ludwig-emil-meier", "sepulveda": "sepulveda-cuadra", "lambert": "charles-lambert", "simon": "otto-simon",
          "schmidt": "adolf-schmidt", "kuhnl": "eduard-kuhnl", "blumenthal": "belmont", "de-wahl": "wahl", "cederblad": "thisell"}   # as smelt-portraits.py SAME_PERSON


def load_works():
    """TRIAGE's works (kind «verko»), one work twice across libraries under a misspelt title («Noveau précis», LIBRIS) made one:
    same year, titles 90% alike; its ids joined"""
    import difflib
    works = [r for r in csv.DictReader(open(TRI, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE) if r["kind"] == "verko"]
    kept = []
    for w in works:
        twin = next((k for k in kept if k["stem"] == w["stem"] and k["year"] == w["year"]
                     and difflib.SequenceMatcher(None, fold(proper(k["title"])), fold(proper(w["title"]))).ratio() >= 0.9), None)
        if twin:
            twin["servers"] = ",".join(sorted(set(twin["servers"].split(",")) | set(w["servers"].split(","))))
            twin["ids"] = twin["ids"] + " " + w["ids"]
        else: kept.append(w)
    # WHAT THE RECORDS SAY (2026-12-21): the role; the place, publisher and host of a record OF THAT YEAR (triage took the earliest year
    # from one library and the first place from another: «Renaskita Manfred» 1891, the original, with the reprint's Saarbrücken);
    # SUDOC's title before its parallel title
    rd = lambda f: csv.DictReader(open(os.path.join(os.path.dirname(TRI), f), encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)
    det, ti, cand = {}, {}, {}
    for r in rd("DETAILS.tsv"):
        k = (r["stem"], r["url"]); det[k] = (det.get(k, "") + " " + r["codes"]).strip()
        if r["title"]: ti[k] = r["title"]
    for r in rd("CANDIDATES.tsv"): cand.setdefault((r["stem"], r["url"] or r["id"]), []).append(r)
    for w in kept:
        w["rolo"], w["ne_lia"] = role(w, det)
        rs = [(i, r) for i in w["ids"].split() for r in cand.get((w["stem"], i), [])]
        for i, r in rs:
            if r["server"] == "sudoc" and r["title"] == w["title"] and (w["stem"], i) in ti: w["title"] = ti[(w["stem"], i)]; break
        of = [r for _i, r in rs if r["year"] == w["year"]]
        if of and any(w.get(p) and w[p] not in {r[p] or "" for r in of} for p in ("place", "publisher", "host")):
            best = max(of, key=lambda r: sum(bool(r[p]) for p in ("place", "publisher", "host")))
            for p in ("place", "publisher", "host"): w[p] = best[p] or ""
    # THE CARD'S SHORT NAME AND THE BIOGRAPHY'S FOLDER (2026-12-24): the libraries were asked by the card («blumenthal», «kuhnl»,
    # «de-wahl»), the biography stands in smelt/belmont, eduard-kuhnl, wahl: their works were found on 19 December and never printed
    for w in kept: w["stem"] = FOLDER.get(w["stem"], w["stem"])
    # THE PRINTED INDEXES (2026-12-24): each work judged his by a reader («strong»); one a catalogue gives already, by title and year,
    # is left to the catalogue, unless the two name different journals (a paper printed in two is two works)
    p = os.path.join(G, "profiles", "WORKS-INDEXES.tsv")
    if os.path.exists(p):
        alike = lambda a, b, r: difflib.SequenceMatcher(None, fold(proper(a)), fold(proper(b))).ratio() >= r
        lib = list(kept)
        for w in csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE):
            m = re.search(r"».? \*([^*]+)\*", w["cito"]); host = m[1] if m else ""
            if any(k["stem"] == w["stem"] and k["year"] == w["year"] and alike(k["title"], w["title"], 0.9)
                   and (not k.get("host") or not host or alike(k["host"].split("; ")[0], host, 0.6)) for k in lib): continue
            kept.append(dict(w, strength="strong: judged", rolo="", ne_lia=False, host=host, place="", publisher="", head=w["stem"], kind="verko"))
    return kept


def kkey(w):
    """a catalogue work's lasting key: its first library id (the ids are the libraries' own), else the folded title and year"""
    ids = sorted(w["ids"].split())
    return ids[0] if ids else f"{fold(proper(w['title']))[:60]}|{w['year']}"


JOINS = {}
LEDGER_ON = []
OTHERS = {}   # the reader's «alia»: a namesake's work the triage let through, left out
PROVEN = {}   # «lia»: a work known only from catalogues, without fitting life dates there, shown by reading to be his
BLOCKED = {}  # «kunigo», malakceptita: the pairs the title test may not join again
UNPROVEN = {} # the works left out for want of a proof, by person (tools/biblio-check.py lists them)
RANK = {"legilo": 0, "ezri": 1, "decidita": 2}   # whose row stands: the editor's ruling, then Ezri's (2026-12-21), then a reader's

def ledger_for(st, es, ws):
    """the ledger's standing judgements for one person turned into this run's numbers (JOINS, ABOUT, EDITIONS, OTHERS): an entry
    by any of its folded forms, a work by its first library id; the latest row a pair wins, the editor's  over a reader's"""
    import csv as _c
    for d in (JOINS, ABOUT, EDITIONS, OTHERS, PROVEN, BLOCKED): d.pop(st, None)   # graft() runs twice a person (S4-VIEW, S4-LABELLED): 470 mentions were printed twice in the second
    p = os.path.join(G, "profiles", "WORKS-JOINS.tsv")
    if not os.path.exists(p): return
    last = {}
    for r in _c.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t", quoting=_c.QUOTE_NONE):
        if r["stem"] != st: continue
        k = ("lia" if r["tipo"] == "alia" else r["tipo"], fold(r["e_title"]) or r["e_key"], r["k_key"], r["run"] if r["tipo"] == "eldono" else "")
        if k in last and RANK.get(last[k]["status"], 0) > RANK.get(r["status"], 0): continue
        last[k] = r
    # an entry by its own title first, then by its «ankaŭ» forms (an alias may be another entry's title: Méray's «unua traktato
    # pri kalkulo» has «Nouveau précis…» among its forms, the next entry's title)
    ek = {}
    for i, e in enumerate(es): ek.setdefault(fold(e["title"]), i)
    for i, e in enumerate(es):
        for f in e["also"]: ek.setdefault(fold(f), i)
    kk = {kkey(w): i for i, w in enumerate(ws)}
    eds = {}
    for r in last.values():
        ei = ek.get(fold(r["e_title"]), ek.get(r["e_key"]))   # the entry's title as the reader saw it, then its key
        if r["tipo"] == "dato":   # an entry's first date, misread in the source and mended since in the profile: k_year has the right one
            if ei is not None:
                es[ei]["line"] = es[ei]["line"].replace(f"unue {es[ei]['date']}", f"unue {r['k_year']}", 1); es[ei]["date"] = r["k_year"]
            continue
        ki = kk.get(r["k_key"])
        if ki is None: continue
        if r["certeco"] == "malakceptita":
            if r["tipo"] == "kunigo" and ei is not None: BLOCKED.setdefault(st, set()).add((ei, ki))
            continue
        if r["tipo"] == "jaro": ws[ki]["year"] = r["k_year"]; continue
        if r["tipo"] == "rolo": ws[ki]["rolo"] = r["kial"]; continue
        if r["tipo"] == "lia": PROVEN.setdefault(st, set()).add(ki); continue
        # AN UNPROVEN MATCH IS NOT PRINTED (2026-12-21): a «verŝajna» stays in the ledger for a later release; here the two stand apart
        if r["certeco"] == "verŝajna" and r["tipo"] in ("kunigo", "eldono"): continue
        if r["tipo"] == "kunigo" and ei is not None: JOINS.setdefault(st, []).append((ei, ki, r["certeco"]))
        elif r["tipo"] == "pri": ABOUT.setdefault(st, set()).add(ki)
        elif r["tipo"] == "alia": OTHERS.setdefault(st, set()).add(ki)
        elif r["tipo"] == "eldono": eds.setdefault((r["run"], r["kial"]), []).append(ki)
    for ks in eds.values():
        if len(ks) > 1: EDITIONS.setdefault(st, []).append(ks)

ABOUT, EDITIONS = {}, {}   # the join reader's «pri» (works about him) and «eldono» (editions of one work), by the brief's numbers
BRIEF = []

def write_brief(path, stems, tag, works, ret=None, known=None):
    """THE JOIN READER'S BRIEF (the editor, 2026-12-19 12:2x): for each person, the «Verkoj laŭ la fontoj» entries and the catalogue works, numbered; the reader joins an entry to a
    work where they are one work (a translation's original, an edition, a described «du vortaroj» against a dictionary's title),
    names catalogue works that are ABOUT the person, and editions of one work; it writes a TSV return. All in the brief; no files."""
    ret = ret or os.path.abspath(os.path.join(os.path.dirname(path), os.path.basename(path).replace("BRIEF", "RETURN").replace(".md", ".tsv")))
    known = known or {}
    L = ["# La kunigo de verkoj: legila provo", "",
         "Por ĉiu persono sube staras du numeritaj listoj: (E) la verkoj, kiujn niaj fontoj mencias («Verkoj laŭ la fontoj»: titolo aŭ "
         "priskribo, aliaj formoj, la dato de la unua mencio), kaj (K) la verkoj de la persono en bibliotekaj katalogoj (jaro, titolo, "
         "loko kaj eldonejo aŭ gazeto). Via tasko: diri, kiu E kaj kiu K estas la sama verko.", "",
         "**Reguloj.**", "",
         "1. Kunigu E kun K, kiam ili estas unu verko: la sama titolo en alia lingvo aŭ alia skribo; priskribo, kiu evidente nomas la "
         "katalogan verkon («du vortaroj», 1908, kaj vortaro de 1908 en la katalogo); artikolo en gazeto kaj la sama artikolo katalogita "
         "kun sia gazeto. Unu E povas iri al pluraj K (eldonoj) kaj pluraj E al unu K (pluraj priskriboj de unu verko).", "",
         "2. La jaroj: la unua mencio povas antaŭi la aperon (anonco, «planita») aŭ sekvi ĝin multe; tio ne malhelpas, se la titolo aŭ "
         "priskribo kongruas. Sed «planita» verko, kiu neniam aperis, ne iras al K.", "",
         "3. Certeco: **certa** (la titoloj kongruas aŭ la priskribo ne lasas dubon), **verŝajna** (forte kongruas, sed alia verko "
         "same eblus). Ne skribu malfortajn kunigojn: ili ne estas kunigoj.", "",
         "4. Ankaŭ notu: (a) K-verko, kiu estas PRI la persono, ne DE li (ekz. nekrologo, «Notice sur la vie…»): tipo «pri»; (b) du "
         "K-verkoj, kiuj estas eldonoj de unu verko: tipo «eldono»; (c) K, kiu ne estas lia verko sed alies (samnomulo): tipo «alia».", "",
         f"**Via redono.** Skribu per la ilo Write la dosieron `{ret}`, TSV kun tabo inter la kampoj, unua linio la kapo:", "",
         "    stem<TAB>tipo<TAB>E<TAB>K<TAB>certeco<TAB>kial", "",
         "kie «tipo» estas «kunigo», «pri», «eldono» aŭ «alia»; E kaj K la numeroj (E-numero malplena por «pri», «eldono», «alia»; "
         "por «eldono» K donu ambaŭ numerojn, ekz. «K3 K7»); «kial» unu mallonga frazo en Esperanto. Via fina mesaĝo: nur "
         "«Fino: N linioj.»", "", "---", ""]
    for st in stems:
        ws = [w for w in works if w["stem"] == st]
        es = verkoj(st, tag)
        head = ws[0]["head"] if ws else st.upper()
        L += [f"## {head} (stem: {st})", "", "**E, laŭ la fontoj:**", ""]
        L += [f"E{k}. {e['title']}" + (f" (ankaŭ: {'; '.join(e['also'])})" if e["also"] else "") + f" — unue {e['date']}" for k, e in enumerate(es, 1)]
        if known.get(st):   # an incremental run: what earlier readers settled for this person, as context, not to be judged again
            L += ["", "**Jam deciditaj de antaŭaj legiloj (nur por kunteksto; ne ripetu ilin):**", ""] + [f"- {x}" for x in known[st]]
        L += ["", "**K, en la katalogoj:**", ""]
        L += [f"K{k}. {w['year'] or 's.d.'}. {proper(w['title'])}" + (f" — {w['host']}" if w.get("host") else
              (f" — {': '.join(x for x in (w.get('place', ''), w.get('publisher', '')) if x)}" if w.get("place") or w.get("publisher") else ""))
              for k, w in enumerate(ws, 1)]
        L += [""]
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"wrote {path} ({len(open(path, encoding='utf-8').read())} characters); the return: {ret}")

def when(e):
    return f"unue {e['date']}" if e["date"] else "sen dato"


def person_lists(st, es, ws, tot, trial=False):
    """ONE PERSON'S TWO LISTS (the editor, 2026-12-19 12:2x): -> (the catalogue works cited formally, each with the source mentions
    joined to it and its later editions beneath; the sources-only entries as they stand; the works ABOUT him; how many catalogue works
    were joined). The joins: the kept ledger's (LEDGER_ON), a reader's return by number (--joins), then the tool's title test."""
    if LEDGER_ON: ledger_for(st, es, ws)
    others = OTHERS.get(st, set()) | {i for i, w in enumerate(ws) if w.get("ne_lia")}
    blocked = BLOCKED.get(st, set())
    used, rows, srows = set(), [], []
    for ei, ki, cert in JOINS.get(st, []):
        if ei < len(es) and ki < len(ws):
            es[ei].setdefault("_ws", []).append(ki); used.add(ki)
            if cert == "verŝajna": es[ei]["_v"] = True
    for ei, e in enumerate(es):
        ey = year(e["date"])
        hit = e["_ws"] if "_ws" in e else next((i for i, w in enumerate(ws) if i not in used and i not in others and (ei, i) not in blocked
                                                and any(same(x, proper(w["title"])) for x in [e["title"]] + e["also"])
                                                and (ey is None or year(w["year"]) is None or abs(ey - year(w["year"])) <= 2)), None)
        # a join to a work set aside (about him, or a namesake's) leaves the entry where it was: among the sources only
        hits = [h for h in (hit if isinstance(hit, list) else [hit] if hit is not None else []) if h not in ABOUT.get(st, set()) and h not in others]
        if hits:
            for h in hits:
                used.add(h); ws[h].setdefault("_e", []).append(e)
            tot["resolved"] += 1
        else:
            tot["sources only"] += 1
            srows.append((ey or 9999, e["line"].replace(f"**{e['title']}**", f"**{bal(e['title'])}**", 1)))
    under = {}
    for ks in EDITIONS.get(st, []):
        ks = sorted((k for k in ks if k < len(ws) and k not in others and k not in ABOUT.get(st, set())), key=lambda k: (year(ws[k]["year"]) or 9999, k))
        if not ks: continue   # every edition of the group set aside: about him, or a namesake's (2026-12-25)
        root = under.get(ks[0], ks[0])
        for k in ks[1:]:
            if k != root and k not in under: under[k] = root
    about_k = ABOUT.get(st, set())
    # THE PROOF RULE (2026-12-21): a work no source of ours mentions is printed only where its library heading carries his life dates
    # («strong»), or a reading showed it his («lia»); one such member proves the editions joined to it
    if LEDGER_ON:
        good = {under.get(i, i) for i, w in enumerate(ws) if w.get("_e") or i in used or i in PROVEN.get(st, set()) or w["strength"].startswith("strong")}
        out = {i for i in range(len(ws)) if under.get(i, i) not in good and i not in others and i not in about_k}
        UNPROVEN[st] = [(formal(ws[i]), kkey(ws[i]), ws[i]["strength"]) for i in sorted(out)]
        others = others | out
    def cite(i, flag=""):
        w = ws[i]
        s = formal(w) + flag + "".join(f"\n  - laŭ la fontoj{' (◊? verŝajne)' if e.get('_v') else ''}: **{bal(e['title'])}**, {when(e)} {e['refs']}" for e in w.get("_e", []))
        for k in sorted((k for k, r in under.items() if r == i), key=lambda k: year(ws[k]["year"]) or 9999):
            s += "\n  - alia eldono: " + formal(ws[k]) + "".join(f"\n    - laŭ la fontoj: **{bal(e['title'])}**, {when(e)} {e['refs']}"
                                                                for e in ws[k].get("_e", []) if e not in w.get("_e", []))
        return s
    for i in sorted(used):
        if i in under or i in about_k or i in others: continue
        rows.append((year(ws[i]["year"]) or 9999, "- " + cite(i)))
    for i, w in enumerate(ws):
        if i in used or i in under or i in about_k or i in others: continue
        tot["catalogues only"] += 1
        flag = ""
        if trial and re.search(r"\b" + re.escape(fold(author(w["heading"]).split(",")[0])) + r"\b", fold(proper(w["title"]))) \
                and not re.search(r"sign", w["title"], re.I):
            flag = "; ◊? verko PRI li, por «Literaturo pri»"
        rows.append((year(w["year"]) or 9999, "- " + cite(i, f" (nur en katalogoj{flag})")))
    about = ["- " + formal(ws[i]) for i in sorted(about_k) if i < len(ws)]
    return ([r for _y, r in sorted(rows, key=lambda x: x[0])], [r for _y, r in sorted(srows, key=lambda x: x[0])], about,
            len(used - set(under) - about_k - others))


_WORKS = []

def graft(stem, wk, name):
    """THE TWO LISTS IN THE BIOGRAPHY (the editor, 2026-12-19 12:5x; for
    tools/smelt-s4-view.py): wk, the lines smelt_works.section() made for «Verkoj laŭ la fontoj» (its «[Ln]» references, which
    fact-labels.py labels later), turned into the two lists where the person has catalogue works joined by the ledger; else wk as it
    is. The works about him are left out here: they belong to «Literaturo pri»."""
    if not wk: return wk
    if not _WORKS: _WORKS.extend(load_works())
    ws = [dict(w) for w in _WORKS if w["stem"] == stem]
    if not ws: return wk
    LEDGER_ON[:] = [True]
    es = parse_entries(wk)
    tot = {"resolved": 0, "sources only": 0, "catalogues only": 0}
    rows, srows, _about, _n = person_lists(stem, es, ws, tot)
    if not rows: return wk
    # THE CATALOGUES EXPLAINED (the editor, 2026-12-21 10:2x
    #): each catalogue the person's list names inside ⟨…⟩, said once, in the order of SERVER
    named = set()
    for r in rows:
        for m in re.finditer(r"⟨([^⟩]+)⟩", r): named.update(x.strip() for x in m.group(1).split(","))
    cats = [f"{n}, {CATALOGUE_EO[n]}" for n in SERVER.values() if n in named and n in CATALOGUE_EO]
    printed = any(w.get("cito") for w in ws)
    out = [wk[0], "",
           f"*Unue la verkoj de {name} trovitaj en bibliotekaj katalogoj{' kaj presitaj bibliografioj' if printed else ''}, plene cititaj, la {'fontoj' if printed else 'bibliotekoj'} inter ⟨…⟩, kaj sub ĉiu la "
           f"mencioj de niaj fontoj, se iu mencias ĝin («nur en katalogoj» se neniu); post la nomo la rolo, se li ne estas la aŭtoro; poste la verkoj, kiujn nur niaj fontoj mencias, "
           f"laŭ la dato de la unua mencio. La katalogoj kaj la kunigoj: ilo kaj legilo, 2026-12-19; kontrolitaj 2026-12-21: nur la pruvitaj{'; la presitaj bibliografioj: 2026-12-23' if printed else ''}.*", ""] \
        + ([f"*La katalogoj: {'; '.join(cats)}.*", ""] if cats else []) \
        + ["**En bibliotekaj katalogoj" + (" kaj presitaj bibliografioj" if printed else "") + "**", ""] + rows + ["", "**Nur laŭ la fontoj**", ""] + srows + [""]
    return out


# each catalogue of SERVER said in Esperanto, for the line «La katalogoj» (2026-12-21)
CATALOGUE_EO = {
    "Aŭstra Nacia Biblioteko": "la katalogo de la nacia biblioteko de Aŭstrio (Vieno)",
    "swisscovery": "la komuna katalogo de la sciencaj bibliotekoj de Svislando (SLSP)",
    "Germana Nacia Biblioteko": "la katalogo de la nacia biblioteko de Germanio (Leipzig kaj Frankfurto)",
    "Franca Nacia Biblioteko": "la katalogo de la nacia biblioteko de Francio (Parizo)",
    "SUDOC": "la komuna katalogo de la universitataj bibliotekoj de Francio",
    "LIBRIS": "la komuna katalogo de la bibliotekoj de Svedio",
    "Pola Nacia Biblioteko": "la katalogo de la nacia biblioteko de Pollando (Varsovio)",
    "Trove": "la komuna katalogo de la Aŭstralia Nacia Biblioteko kaj de la bibliotekoj de Aŭstralio",
    "Biblioteko de UEA": "la katalogo de la Biblioteko Hector Hodler de UEA (Roterdamo)",
    "Catalogue of Scientific Papers": "la presita katalogo de sciencaj artikoloj de la Royal Society (Londono)",
    "International Catalogue of Scientific Literature": "la presita internacia katalogo de scienca literaturo (Londono)",
    "Dietrich": "la presita bibliografio de la germanlingva gazetara literaturo, Bibliographie der deutschen Zeitschriften-Literatur",
    "Polybiblion": "la bibliografia revuo Polybiblion (Parizo)",
    "Readers' Guide": "la presita indekso de usonaj revuoj, Readers' Guide to Periodical Literature",
    "Poole's Index": "la presita indekso de anglalingvaj revuoj, Poole's Index to Periodical Literature",
}


def main():
    a = sys.argv[1:]
    if "--brief" in a:
        bp = a[a.index("--brief") + 1]; a = [x for x in a if x not in ("--brief", bp)]; BRIEF.append(bp)
    if "--ledger" in a:   # the kept joins (tools/works-joins.py, profiles/WORKS-JOINS.tsv), by lasting key: resolved per person below
        a = [x for x in a if x != "--ledger"]; LEDGER_ON.append(True)
    if "--all" in a:   # every person of the tag with catalogue works
        a = [x for x in a if x != "--all"]
        import glob as _g
        a += sorted({p.split("/")[-2] for p in _g.glob(os.path.join(G, "smelt", "*", "S4-LABELLED-2026-12-14s.md"))} & {w["stem"] for w in load_works()})
    if "--joins" in a:   # the join reader's return (write_brief): stem, tipo, E, K, certeco, kial; its «kunigo» rows by number
        jp = a[a.index("--joins") + 1]; a = [x for x in a if x not in ("--joins", jp)]
        for l in open(jp, encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if len(c) >= 4 and c[1].strip() == "pri": ABOUT.setdefault(c[0].strip(), set()).update(int(k) - 1 for k in re.findall(r"K(\d+)", c[3]))
            if len(c) >= 4 and c[1].strip() == "eldono":
                ks = [int(k) - 1 for k in re.findall(r"K(\d+)", c[3])]
                if len(ks) > 1: EDITIONS.setdefault(c[0].strip(), []).append(ks)
            if len(c) >= 4 and c[1].strip() == "kunigo" and re.fullmatch(r"E\d+", c[2].strip()):
                for k in re.findall(r"K(\d+)", c[3]): JOINS.setdefault(c[0].strip(), []).append((int(c[2].strip()[1:]) - 1, int(k) - 1, c[4].strip() if len(c) > 4 else ""))
    tag = a[a.index("--tag") + 1] if "--tag" in a else "2026-12-14s"
    stems = [x for x in a if not x.startswith("--") and x != tag]
    works = load_works()
    L = [f"# La bibliografio laŭ la persono: provo ({datetime.date.today().isoformat()})", "",
         f"`[tools/biblio-trial.py {' '.join(stems)}: la sekcio «Verkoj laŭ la fontoj» de la biografioj {tag} kun la katalogaj verkoj de "
         "sources/web-2026-12-19-catalogue-authors/TRIAGE.tsv; nur ilo, neniu legilo.]`", "",
         "**Du listoj** (la redaktoro, 2026-12-19 12:2x). Unue la verkoj trovitaj en bibliotekaj katalogoj: plena citaĵo (aŭtoro, jaro, "
         "titolo kursive, loko kaj eldonejo, aŭ la gazeto), la bibliotekoj inter ⟨…⟩, kaj sub ĝi la mencioj en la fontoj, se iu fonto "
         "mencias ĝin; «(nur en katalogoj)» se neniu. Poste la verkoj konataj nur laŭ la fontoj, kiel ĝis nun.", ""]
    tot = {"resolved": 0, "sources only": 0, "catalogues only": 0}
    for st in stems:
        ws = [w for w in works if w["stem"] == st]
        es = verkoj(st, tag)
        rows, srows, about, n_used = person_lists(st, es, ws, tot, trial=True)
        head = ws[0]["head"] if ws else st.upper()
        L += [f"## {head} ({st})", "", f"*{len(es)} verkoj laŭ la fontoj, {len(ws)} en la katalogoj; kunigitaj {n_used}.*", ""]
        L += ["### La verkoj en la katalogoj", ""] + rows + [""]
        L += ["### Laŭ la fontoj", ""] + srows + [""]
        if about:
            L += ["### Pri li, el la katalogoj (por «Literaturo pri»)", ""] + about + [""]
    if BRIEF:
        write_brief(BRIEF[0], stems, tag, works)
        return
    out = os.path.join(G, "smelt", f"BIBLIO-TRIAL-{datetime.date.today().isoformat()}{'-all' if len(stems) > 3 else ''}.md")
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"{out}: {tot}")


if __name__ == "__main__":
    main()
