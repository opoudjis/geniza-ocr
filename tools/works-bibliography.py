#!/usr/bin/env python3
"""works-bibliography.py — the bibliography sections of a card person's biography from the works register and its details
(Ezri, 2026-12-09; the editor).

    python3 tools/works-bibliography.py --head BOURLET        (the three blocks for one person, to stdout)
    python3 tools/works-bibliography.py --all                 (dowse/works-review-2026-12-09/BIBLIOGRAPHY-DRAFT.md, everyone)

Three blocks (the smelt runbook, «The bibliography about the person»): «Literaturo pri ‹nomo›» (kind literaturo; an autobiography
is literaturo), the additions to «Kie troviĝas la fontoj» (kind fonto: an archive's or library's holding of his papers, letters
or pictures), and the lines for the biography's own legacy section (kind memoro). Kind «verko» (his own writings) is left out:
his bibliography is a later pass. Each entry in the venture's bibliography style, Chicago author-date in Esperanto, no English
metalanguage («En», «red.», «p.», «n-ro», «vol.»), titles as printed; it ends «— ne vidita» or, for a work La Genizo holds,
with its siglum (the editor, 2026-12-09 10:1x); a held work without a siglum yet is flagged «⟦siglo mankas⟧», never printed bare. Read-only except BIBLIOGRAPHY-DRAFT.md.
"""
import csv, os, re, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(R, "published", "heterophony-resources", "geniza")
REG = os.path.join(G, "profiles", "WORKS-REGISTER.tsv")
DET = os.path.join(G, "profiles", "WORKS-DETAILS.tsv")
DETH = os.path.join(G, "profiles", "WORKS-DETAILS-HAND.tsv")   # by hand, over the tool's (2026-12-09 16:3x)
import importlib.util as _u
_s = _u.spec_from_file_location("wr", os.path.join(R, "tools", "works-register.py")); WR = _u.module_from_spec(_s); _s.loader.exec_module(WR)
LIBS = {"Aŭstra Nacia Biblioteko": "Aŭstra Nacia Biblioteko", "Franca Nacia Biblioteko": "Franca Nacia Biblioteko"}

WORDS = [(r"\b(\d+)\s*S\b\.?", r"\1 p."), (r"\bS\.\s*", "p. "), (r"\bSeiten?\b", "p."), (r"\bBl(?:att|ätter)\b", "f."), (r"\bBlatt\b", "f."), (r"\bFotografien?\b", "foto"),
         (r"\bum (\d{4})", r"ĉ. \1"), (r"\bBd\.", "vol."), (r"\bJg\.", "jaro"), (r"\bNr\.", "n-ro"), (r"\bHeft\b", "kajero"),
         (r"\bPostkarte\b", "poŝtkarto"), (r"\bManuskript\b", "manuskripto"), (r"\bin Behältnis\b", "en ujo"), (r"\bpages?\b", "p."),
         (r"\bp\.\s*p\.", "p."), (r"\bfolios?\b", "f."), (r"\bill\.", "ilustr."), (r"\bportr\.", "portr."), (r"\[s\.n\.\]", "[sen eldonejo]"),
         (r"\[s\.l\.\]", "[sen loko]"), (r"\bca\.\s*(\d{4})", r"ĉ. \1"),
         (r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", lambda m: f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}")]   # the views' ISO dates
KINDNAME = {"foto": "foto", "eltondaĵo": "gazeteltondaĵo", "manuskripto": "manuskripto", "sonregistraĵo": "sonregistraĵo",
            "muzikaĵo": "muzikaĵo", "filmo": "filmo", "objekto": "objekto", "periodaĵo": "periodaĵo"}


def eo(x):
    for a, b in WORDS: x = re.sub(a, b, x or "")
    return re.sub(r"\s+", " ", x).strip(" ;,")


def table(p):
    return [r for r in csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t")]


def people(s, kind):
    """«Surname, Forename» first author, then «kaj» the others; roles in Esperanto; the portrayed person of a photo dropped"""
    out = []
    s = re.sub(r"\.\s*(Auteur du texte|Collecteur|Éditeur scientifique|Traducteur|Illustrateur|Photographe|Préfacier|Éditeur commercial|Imprimeur|Compositeur)\.?",
               lambda m: {"Collecteur": " (kolektinto)", "Éditeur scientifique": " (red.)", "Traducteur": " (trad.)", "Illustrateur": " (ilustr.)",
                          "Photographe": " (foto)", "Préfacier": " (antaŭparolo)", "Compositeur": " (muz.)"}.get(m.group(1), ""), s or "")
    s = s.replace(" kaj ", "; ")
    for p in [x.strip() for x in s.split(";") if x.strip()]:
        m = re.match(r"(.*?)\s*\(([^)]*)\)$", p)
        name, role = (m.group(1), m.group(2)) if m else (p, "")
        name = re.sub(r",?\s*\d{4}-(\d{4})?\.?$", "", re.sub(r"\(DE-588\)\S+", "", name)).strip(" ,")
        role = ", ".join(r for r in (x.strip() for x in role.split(",")) if r and r not in ("oth", "cre", "aut", "Abgebildet", "dpc", "ctb"))
        if kind == "foto" and m and "Abgebildet" in m.group(2): continue
        role = {"rcp": "ricevinto", "editor": "red.", "editor.": "red."}.get(role, role)
        if name and "," not in name and not name.startswith(("Vikipedio", "Wikipedia", "Office", "Grupo", "Universala")) and re.fullmatch(r"[A-ZÀ-Ž][\w'’.-]+( [a-zà-ž]{1,3})?( [A-ZÀ-Ž][\w'’-]+){1,2}", name):
            w = name.split(); name = f"{w[-1]}, {' '.join(w[:-1])}"   # «Raoul Bricard» to «Bricard, Raoul»
        if name and not any(o.split(",")[0] == name.split(",")[0] and o.startswith(name.split(" (")[0]) for o in out):
            out.append(name + (f", {role}" if role else ""))
    main = [o for o in out if not o.endswith(", trad.")] or out
    TRANS[:] = [" ".join(reversed(o[:-7].split(", ", 1))) for o in out if o.endswith(", trad.") and main is not out]
    return " kaj ".join(main[:3]) + (" k. a." if len(main) > 3 else "")


TRANS = []   # the translators people() took out of the author slot, for entry() to give after the title


def mark(r):
    if r.get("seen") == "vidimus":
        m = re.search(r"siglo: ([^;]+)", r.get("held_at") or "")
        sg = m.group(1).strip().split(" (")[0] if m else ""
        if not sg or "ankoraŭ neniu" in sg:
            item = (re.search(r"tenata: ([^;]+)", r.get("held_at") or "") or [None, ""])[1].strip()
            sg = WR.siglum_of(item) if item else ""
            if not sg: sg = WR.siglum_of(r["key"])   # an eo.wikipedia row's key is its item (Miles 15:07: EoWikip takes eowiki-)
            if sg.startswith("EoWikip") or sg.startswith("EnWikip"): sg = f"{sg.split()[0]} {r['title'].replace(' ', '_')}"
            else: sg = sg.split(" (")[0]
        return f" — **{sg}**" if sg and "ankoraŭ neniu" not in sg else " — ⟦siglo mankas⟧"   # the siglum bold (the editor 16:3x)
    return " — ne vidita"


def holdings_details(r):
    """a row of the holdings review (works-holdings.py) has no catalogue record: its details from the reader's «aperis: …» (where it
    appeared), as an article in that host, or a page of that site (2026-12-09 18:3x, the 0.2 rebuild: Korĵenkov's Sezonoj pieces
    printed as books)"""
    # (2026-12-17 23:0x: up to a later dated note of ours, «; 2026-12-09 17:5x: only the catalogue record is held …», which had
    # been printed into Busuttil's entry as part of its host)
    m = re.search(r"aperis: (.+?)(?:; \d{4}-\d\d-\d\d \d\d:\d[\dx]:.*)?$", r.get("recorded_in") or "")
    if not m or not r.get("seeded_from", "").startswith("works-holdings"): return None
    host = m.group(1).strip().rstrip(".")
    for en, eo_ in EN_EO: host = re.sub(en, eo_, host)
    host, _, parts = host.partition(", ")   # «Sezonoj (La Ondo de Esperanto)», «30 marto 2015, rubriko Nia trezoro»
    return {"type": "artikolo", "people": FULL.get(r["author"].strip(), r["author"]), "title": r["title"], "date": r["year"], "host": host,
            "host_editors": "", "host_place_date": "", "host_parts": parts, "_hand": "1"}


EN_EO = [(r"\bvolume (?=\d)", "vol. "), (r"\(blog\)", "(blogo)"), (r"\bblog\b", "blogo"), (r"\(website\)", "(retejo)"), (r"\bwebsite\b", "retejo"), (r"\bslides\b", "lumbildoj"), (r"\(republished\)", "(represo)"), (r"\breprint(ed)?\b", "represo"),
         (r"\bpp?\.\s*", "p. ")] + [(rf"\b{m}\b", e) for m, e in zip(
         ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December",
          "Januaro", "Februaro", "Marto", "Aprilo", "Majo", "Junio", "Julio", "Aŭgusto", "Septembro", "Oktobro", "Novembro", "Decembro"],
         ["januaro", "februaro", "marto", "aprilo", "majo", "junio", "julio", "aŭgusto", "septembro", "oktobro", "novembro", "decembro"] * 2)]


FULL = {"A. Korĵenkov": "Korĵenkov, Aleksander", "Korĵenkov, A.": "Korĵenkov, Aleksander"}   # full forenames, never initials


def entry(r, d):
    if d is None: d = holdings_details(r)
    kind = (d or {}).get("type") or "libro"
    year = (re.search(r"\d{4}", (d or {}).get("date") or r["year"] or "") or [None])[0] if re.search(r"\d{4}", (d or {}).get("date") or r["year"] or "") else "s.d."
    who = people((d or {}).get("people") if (d or {}).get("_hand") else ((d or {}).get("people") or r["author"]), kind)
    title = eo_title((d or {}).get("title") or r["title"])
    tr = f" Trad. {' kaj '.join(TRANS)}." if TRANS else ""
    place, publ = eo((d or {}).get("place", "")), (d or {}).get("publisher", "")
    pp = f"{place}: {publ}" if place and publ else (place or publ)
    ext = eo((d or {}).get("extent", ""))
    head = f"{who}. {year}." if who else f"{year}."
    # an untitled work's bracketed description stands bare, not in quotation marks (the editor's ruling 2026-12-17 22:5x)
    qt = title if re.fullmatch(r"\[[^\[\]]+\](?: \(«.*»\))?", title) else f"«{title}»"
    if kind in ("artikolo", "ĉapitro"):
        host = (d or {}).get("host", "")
        ed = (d or {}).get("host_editors", "")
        ed = re.sub(r"^(redaktoro|red\.|hrsg\.?|ed\.)\s*:?\s*", "", ed, flags=re.I)
        ed = re.sub(r"\s*\((Red\.?/?Hrsg\.?|Hrsg\.?|Red\.?|eds?\.)\)", "", ed).replace(" ; ", " kaj ").strip(" ;,")
        hpd, parts = eo((d or {}).get("host_place_date", "")), eo((d or {}).get("host_parts", ""))
        hpd = re.sub(rf",?\s*{year}$", "", hpd).strip(" ,")
        s = f"{head} {qt}. En *{host}*" + (f", red. {ed}" if ed else "") + (f", {parts}" if parts else "") + "." + (f" {hpd}." if hpd else "")
    elif kind == "eltondaĵo":
        date = eo((d or {}).get("date", ""))
        s = f"{head} {qt}. *{(d or {}).get('host') or '[gazeto ne nomita]'}*" + (f" ({place})" if place else "") + (f", {date}" if date else "") + "." \
            + f" Gazeteltondaĵo en la kolekto Hachette de la Aŭstra Nacia Biblioteko ({eo((d or {}).get('note', '')).split(', ')[-1]})."
    elif kind in KINDNAME and kind != "periodaĵo":
        s = f"{head} *{title}*" + f" ({KINDNAME[kind]}" + (f", {ext}" if ext and kind != "foto" else "") + ")." + (f" {pp}." if pp else "")
    else:
        ser = eo((d or {}).get("series", ""))
        bed = (d or {}).get("host_editors", "") if (d or {}).get("_hand") else ""   # a book's editor, by hand: «Red. kaj mallongigis …» (2026-12-09)
        s = f"{head} *{title}*.{tr}" + (f" {bed}." if bed else "") + (f" {pp}." if pp else "") + (f" ({ser})." if ser else "") + (f" {ext}." if ext and kind == "libro" else "")
    if (d or {}).get("reprint"): s += f" Represita en: {d['reprint']}."   # the reprint La Genizo read (WORKS-DETAILS-HAND.tsv, 2026-12-09)
    held = "; ".join(x for x in (r.get("held_at") or "").split("; ") if not x.startswith(("tenata:", "siglo:", "reta:")))
    sig = f" ({d['record'][4:]})" if r["kind"] == "fonto" and d and d.get("record", "").startswith("onb:") else ""
    if r["kind"] == "fonto" and held: s += f" Tenata de: {held}{sig}."
    on = re.search(r"reta: ([^\s;]+)", r.get("held_at") or "")
    if on: s += f" Rete: {on.group(1)}."
    return re.sub(r"\.\.+", ".", re.sub(r"\s+", " ", s)) + mark(r)


def eo_title(t):
    t = re.sub(r"\s*/\s*[^/]*$", "", t) if " / " in t else t   # the statement of responsibility after « / » goes; the people are given apart
    return t.strip(" :;,.")


def details():
    det = {d["key"]: d for d in table(DET)} if os.path.exists(DET) else {}
    if os.path.exists(DETH): det.update({d["key"]: dict(d, _hand="1") for d in table(DETH)})   # a hand row's empty people means anonymous
    return det


def kinds(r):
    """A row's kinds: a memorial booklet is both literaturo and memoro (the editor, 2026-12-09 16:1x), written «literaturo; memoro»"""
    return [k.strip() for k in (r.get("kind") or "literaturo").split(";") if k.strip()]


def parts(head, reg=None, det=None):
    """{kind: [entry, …]} for the register's head, by year then title; literaturo, fonto and memoro only (verko waits for his
    own bibliography). Used by smelt-s4-view.py to put the three into the reading copy (2026-12-09 15:5x)."""
    if reg is None: reg = table(REG)
    if det is None: det = details()
    mine = [r for r in reg if head in [x.strip() for x in (r.get("about") or "").split(";")]]
    # eo.wikipedia's own articles are not literature about him (the editor, 2026-12-09 16:2x
    #): left out; the works its literature lists name stay
    mine = [r for r in mine if not (r.get("author") or "").startswith(("Vikipedio", "Wikipedia"))]
    # nor encyclopedias, general histories or anthologies (the editor 16:4x
    # ruled that Szerdahelyi’s anthology is to be left out as well): status
    # «ekskludita: ‹why›» in the register, the row kept; any row the editor drops is so marked
    mine = [r for r in mine if not (r.get("status") or "").startswith("ekskludita")]
    # nor are photographs sources: every photo found goes to the pictures, credited (the editor 16:2x
    #)
    mine = [r for r in mine if (det.get(r["key"]) or {}).get("type") != "foto"]
    # a second record of the same edition («sama kiel: KEY») left out; another edition («eldono de: KEY (place: publisher …)»)
    # given after the first's entry (the editor 16:2x, of Bronŝtejn's novel in UEA's catalogue
    #)
    eds = {}
    for r in mine:
        m = re.search(r"(eldono|versio) de: (\S+)(?: \((.*)\))?$", r.get("aliases") or "")
        if m: eds.setdefault(m.group(2), []).append((r, m.group(3) or "", "Alia eldono" if m.group(1) == "eldono" else "Antaŭa versio"))
    mine = [r for r in mine if not re.search(r"(sama kiel|eldono de|versio de): ", r.get("aliases") or "")]
    out = {}
    for kind in ("literaturo", "fonto", "memoro"):
        sel = sorted([r for r in mine if kind in kinds(r)], key=lambda r: (r["year"] or "9999", r["title"]))
        if sel: out[kind] = [with_editions(r, det, eds.get(r["key"], [])) for r in sel]
    return out


def with_editions(r, det, eds):
    """The entry with its other editions before the mark, one mark for all: the first's, or a held edition's siglum"""
    e = entry(r, det.get(r["key"]))
    if not eds: return e
    body, mk = e.rsplit(" — ", 1)
    for r2, txt, lab in sorted(eds, key=lambda e: e[0]["year"] or "9999"):
        body += f" {lab}: {txt or r2['year'] or 's.d.'}."
        m2 = mark(r2)
        if mk == "ne vidita" and "ne vidita" not in m2: mk = m2[3:]
    return re.sub(r"\.\.+", ".", body) + " — " + mk


def head_of(stem):
    """The register's head for a smelt folder: release 0.2's people.csv where it names the stem, else the stem in capitals (the
    catalogue search's heads are the card's stems)"""
    p = os.path.join(G, "prosopografio-eldono", "0.2", "people.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r.get("stem") == stem: return r["person"]
    return stem.upper()


def blocks(head, reg, det):
    out = []
    got = parts(head, reg, det)
    for kind, title in (("literaturo", f"Literaturo pri {head}"), ("fonto", "Kie troviĝas la fontoj (aldonoj)"), ("memoro", "Por la sekcio pri la memoro")):
        if kind not in got: continue
        out.append(f"### {title}\n")
        out += [f"- {e}" for e in got[kind]]
        out.append("")
    return "\n".join(out)


def main():
    reg, det = table(REG), details()
    if "--head" in sys.argv:
        print(blocks(sys.argv[sys.argv.index("--head") + 1], reg, det)); return
    heads = sorted({h.strip() for r in reg for h in (r.get("about") or "").split(";") if h.strip() and set(kinds(r)) & {"literaturo", "fonto", "memoro"}})
    L = ["# Bibliography sections, draft (2026-12-09)", "",
         "From profiles/WORKS-REGISTER.tsv and WORKS-DETAILS.tsv by tools/works-bibliography.py; every row «proposed», for checking. «— ne vidita»: not held; "
         "a siglum: held; «⟦siglo mankas⟧»: held, siglum still to assign.", ""]
    for h in heads:
        b = blocks(h, reg, det)
        if b: L += [f"## {h}", "", b]
    p = os.path.join(G, "dowse", "works-review-2026-12-09", "BIBLIOGRAPHY-DRAFT.md")
    open(p, "w", encoding="utf-8").write("\n".join(L)); print("wrote", os.path.relpath(p, G), len(heads), "people")


if __name__ == "__main__":
    main()
