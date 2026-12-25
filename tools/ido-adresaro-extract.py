#!/usr/bin/env python3
"""The Ido *Nuva adresaro dokumentizita* (1909-1910; its folios in source nuva-adresaro-dokumentizita-1906-1914, the
items …_iiif_1-14, ÖNB) read by tool (runbook D4c; the editor 2026-11-18 22:4x).

    tools/ido-adresaro-extract.py --hits HITS.tsv --tag TAG [--items A,B] [--show ITEM:PDF] [--write]

One entry a numbered paragraph, its fields parted by «—»: «105. SCHIMPF Hedwig, Uferstr. 27 — Laubegast ap. Dresden —
Germanio — sen prof. — 20 yari — Damzelo — Germana, Ido — Koresp. per ilust. P.-K.»: the surname in capitals, the
forename, the address and town, the country (in Ido), the occupation (in Ido), the age («yari»), the civil state, the
languages, the correspondence wished. The folio's own date heads it («JANUARO 1910, FOLYO 4»). Lines, for a roster person
borne out by the profile (tools/oficiala-jarlibro-extract.py's join: an exact strong hit on the printed surname; else
held): {aperoj: Nuva adresaro dokumentizita}, ĉe ‹town›; {loĝado: ‹town›} with the address; {profesio: …} the occupation
as printed (Ido, noted); {naskiĝo} reckoned from the age at the folio's date, «inter Y-1 kaj Y», as the Oficiala Gazeto's
«Havas kvindek ses jarojn» (Mybs) is; {studo: lingvoj} the languages as printed, as the Gazeto's questionnaires are
(Vargas); {familio: edziĝinta / fraŭla / fraŭlino / vidvo / vidvino}, the children after it (the editor 2026-11-18
22:5x). An entry opened behind the number column's junk is taken (START2); a town not read
falls back to the last place before the age; a town the gazetteer does not know is joined without, its lines naming
none. Writes, with --write, refusing to overwrite: dowse/nuva-adresaro-dokumentizita-1906-1914/facts-return-TAG-ido-
adresaro.md, ido-adresaro-TAG.tsv, IDO-ADRESARO-REVIEW-TAG.md. Ezri, 2026-11-18. RUN: 2026-11-18dr (weak), 2026-11-19ir
(«ĉe Dep»), 2026-11-19is; NOT YET: its accuracy sample of 40 (runbook D4c)."""
import argparse, collections, csv, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
s_ = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(s_); s_.loader.exec_module(OJ)
DX = OJ.DX
# (jarlibro-members.py for its gazetteer test, town_anywhere(), as tools/katolika-adresaro-extract.py has it)
s_ = importlib.util.spec_from_file_location("jm", os.path.join(ROOT, "tools", "jarlibro-members.py"))
JM = importlib.util.module_from_spec(s_); _sv = sys.argv; sys.argv = ["x"]
try: s_.loader.exec_module(JM)
finally: sys.argv = _sv
ITEMS = ["13037E5E_iiif_1-14", "13038337_iiif_1-14", "130387FE_iiif_1-14", "130388DF_iiif_1-14", "1316679C_iiif_1-14"]
D = os.path.join(G, "dowse", "nuva-adresaro-dokumentizita-1906-1914")
BOOK = "Nuva adresaro dokumentizita"
MONTHS = {"januaro": 1, "februaro": 2, "marto": 3, "aprilo": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septembro": 9,
          "oktobro": 10, "novembro": 11, "decembro": 12}
FOLIO = re.compile(r"(?i)\b(januaro|februaro|marto|aprilo|mayo|junio|julio|agosto|septembro|oktobro|novembro|decembro)\s+(19[01]\d)\s*,?\s*FOLYO\s*(\d{1,2})")
# an entry's start: its number (the OCR's «L2I», «10%», «GG.» for figures), the surname with two capitals at least
# (the number often misread into marks: «G#.», «DO.», «GÆ.», «Æ%#.,», «$.»: any short token before the stop, where a
# surname in capitals, three capitals at least, follows)
START = re.compile(r"^\W{0,3}(?P<no>\S{1,5}?)\s?[.,]{1,2}\s+(?:\d{1,4}\s?[.,]\s+)?(?P<sur>(?:DE |VAN |VON |LE |LA )?[A-ZÀ-Ž][A-Za-zÀ-ž'’-]*[A-ZÀ-Ž][A-Za-zÀ-ž'’-]*)[ ,]+(?P<rest>[A-ZÀ-Ž].*)$")
# AN ENTRY OPENED BEHIND THE NUMBER COLUMN'S JUNK (START failing): «4 5%. KOLLECKER Hildegard», «k 103. MANN Georg»,
# «143. — JOUBERTON Alfred», «~ARO . « 5. GABRIELLI Louis», «1 3.MEIER Ludwig», «241 .BRAVO DEL BARRIO Andrès»: a short
# prefix ending in a stop, the surname in capitals (printed twice at times, «TESSEYRE TESSEYRE Jean-Louis»), a capitalised
# forename that is no country («BERLIN, Germanio» is a town); the cover pages' capitals have no forename after them
START2 = re.compile(r"^(?P<pre>.{0,14}?\S{0,4}\s?[.,:]{1,2}\s?(?:[—–-]\s?)?)(?P<sur>(?:(?:DE|VAN|VON|LE|LA|DEL|DI) )?[A-ZÀ-Ž]{3,}[A-ZÀ-Ž'’-]*(?: (?:DEL|DE|Y|DI) [A-ZÀ-Ž]{3,})?)(?: (?P=sur))?[ ,;]+(?P<rest>[A-ZÀ-Ž][a-zà-ž][\wÀ-ž-]*.*)$")
AGE = re.compile(r"(\d{1,2})\s*[yv]ari\b")
CIVIL = re.compile(r"(?i)^(?:mariajita|mariajit|celibo|gelibo|vidvo|vidvino|damzelo|spozino|spozo)\b")
LANGW = re.compile(r"(?i)\b(?:germana|franca|angla|anela|italiana|hispana|suedana|rusa|polona|cheka|slovena|kroata|latina|greka|ido|esperanto|holandana|dana|norvegiana|hungariana|portugalana|nederlandana)\b")

KNOWNC = re.compile(r"(?i)(?:suedo|svedo|germanio|sax-germanio|francio|france|austrio|aŭstrio|belgio|anglia|angliando|anglo|hispanio|italia|italio|rusia|rusio|polonia|polonio|svisia|suisia|holando|nederlando|danio|norvegia|norvegio|usa|kanada|hungaria|hungario|bohemia|bohemio|finlando|skotia|irlando|portugal|brazilia|argentinia|chili|mexiko|japonia)\b")
KCORE = KNOWNC.pattern[len("(?i)(?:"):].rsplit(")", 1)[0]   # the bare alternation of the country words (2026-12-08dc)
CIVMAP = [(r"mariaj", "edziĝinta"), (r"[cg]elib", "fraŭla"), (r"damzel", "fraŭlino"), (r"vidvin", "vidvino"), (r"vidv", "vidvo"),
          (r"spozin", "edziĝinta"), (r"spoz", "edziĝinta")]
# NO TOWN READ AT ALL (53 of 148 before this): the last capitalised chunk before the age, the country words, a «-Country»
# ending, a postal district («London S. E», «Paris, 17°», «Hamburg 6», «Philadelphia Pa.») and an occupation struck
# off: «Charles. 11 Woodland road, Hands- Worth, Birmingham», «Fernande. 77 Rue de Falaise, Caen Francio», «Jacques —
# Berchem-Luxemburg», «Rene — 16, Rue Abraham, Le Mans, 4 France. Registragal Impostisto». A wrong town costs nothing:
# the join does not bear it out and the line is held. Luxemburg and Malte, countries here, only when nothing else stands.
KNOWNALT = KNOWNC.pattern[7:-3]   # (the alternation inside «(?i)(?:…)\b»)
PARTW = {"on", "upon", "sur", "s", "am", "an", "der", "de", "du", "la", "le", "près", "apud", "ap", "bei", "ob", "en", "di", "del", "van"}
OCCEND = re.compile(r"(?i)(?:isto|anto|into|onto|ento|ulo|ero|oro|iko|ino|ala|ano)$")
STREET = re.compile(r"(?i)\b(?:str|strasse|straße|road|rd|rue|avenue|place|platz|gasse|gatan|via|boulevard|bd|row|lane|street|weg|allee)\b")
def town_fallback(fields, ai, given):
    # (the fields before the occupation's first, «Mc Eugène … Chicago U. S.A — Fervoyal Oficestro — 39 yari»; then with it,
    # «Gilbert H. … Works — Newcastle on Tyne — Ledro-fabrikisto, 37 yari»)
    if ai and ai >= 2:
        t = _town_fallback(fields, ai - 1, given)
        if t: return t
    return _town_fallback(fields, ai, given)

def _town_fallback(fields, ai, given):
    txt = ", ".join(fields[:ai] if ai else fields[:2])
    if given and txt.startswith(given): txt = txt[len(given):]
    out = []
    for ch in re.split(r"[,;]\s*|\.\s+|\s[—–]\s|\(|\)", txt):
        ch = re.sub(r"^[\W\d_]+|[\W_]+$", "", ch.strip())
        ch = re.sub(r"\s+(?:\d+\S*|[IVX]+|(?:[NSEW]\.?\s?){1,2}|[A-Z][a-z]?)$", "", ch).strip(" .")
        ch = re.sub(r"\s+\S+$", "", ch) if re.search(r"\s(?:" + KNOWNALT + r"|france|suisse)$", ch, re.I) else ch
        cs = re.split(r"-(?=[A-ZÀ-Ž][^-]*$)", ch)
        if len(cs) == 2 and (KNOWNC.fullmatch(re.sub(r"\s", "", cs[1])) or re.fullmatch(r"(?i)luxemburg|luxembourg|france|suisse", cs[1])): ch = cs[0]
        ch = ch.strip(" -.")
        ws = ch.split()
        if len(re.sub(r"[^A-Za-zÀ-ž]", "", ch)) < 3 or re.search(r"\d", ch) or STREET.search(ch) or len(ws) > 3: continue
        if any(re.search(r"(?i)(?:str|strasse|straße|gasse|platz|weg)$", w) for w in ws): continue
        if not all(w[:1].isupper() or w.lower() in PARTW for w in ws) or any(OCCEND.search(w) for w in ws if w[:1].isupper() and len(w) > 6): continue
        out.append(ch)
    cc = re.compile(r"(?i)^(?:" + KNOWNALT + r"|france|suisse|schweiz|england|belgique|luxemburg|luxembourg|malte|malta|U\.?S\.?A?|Hotel.*)$")
    nonc = [c for c in out if not cc.match(c)]
    return (nonc or [""])[-1]

def civil_state(s):
    """The civil state in Esperanto, the children as printed after it («sen inf.» → «sen infanoj», «un inf.» → «unu
    infano», «1 filyo, 2 filyini» kept); '' where none reads."""
    t = s.lower()
    st = next((v for k, v in CIVMAP if re.match(k, t)), "")
    if not st: return ""
    if re.search(r"sen\s+inf", t): st += ", sen infanoj"
    elif re.search(r"(?<![a-z])un\s*inf", t): st += ", unu infano"
    elif re.search(r"(\d+)\s*inf", t): st += f", {re.search(r'(\d+)\s*inf', t).group(1)} infanoj"
    # (children unnumbered, «Mariajita kun Infanti»: the sample 2026-11-19ai found them lost; «5inf.» without a space too)
    elif re.search(r"kun\s+infanto\b", t): st += ", unu infano"   # (singular, «kun Infanto»: round 2)
    elif re.search(r"kun\s+inf", t): st += ", kun infanoj"
    return st

def norm_sur(s):
    """The small capitals the OCR mixed («ScHiMPr», «Scaurz»): the surname as printed, its case left; the join folds it."""
    return s.strip(" ,.")

def NR_fold(s):
    import names_register as NR
    return NR._fold(s or "").strip()

def entries(item):
    pages = DX.page_lines(item)
    text_all = "\n".join(l for p in sorted(pages) for _n, l in pages[p])
    fm = FOLIO.search(text_all)
    # (the folio's date line not read, folio 2's: the month from its key, «nuva-adresaro-dokumentizita-2-1909-12-onb-…»)
    km = re.search(r"-(19[01]\d)-(\d\d)-onb", OJ.KEYS.get(item, ""))
    date = (f"{fm.group(2)}-{MONTHS[fm.group(1).lower()]:02d}", f"{fm.group(1).upper()} {fm.group(2)}, FOLYO {fm.group(3)}") if fm else ((f"{km.group(1)}-{km.group(2)}", "") if km else ("1910", ""))
    out, cur = [], None
    def took(s):
        m = START.match(s)
        return m if m and len(re.sub(r"[^A-Z]", "", m.group("sur"))) >= (2 if re.fullmatch(r"[\dLlIGSOo%]{1,4}", m.group("no")) else 3) else None
    # (START2 only on a page of the list, one where START took an entry or an age stands, «30 yari»: the covers' capitals
    # are no entries; on folio 1's PDF 6 every start is garbled)
    listp = {p for p in pages if any(took(re.sub(r"\s+", " ", l).strip(" |#")) or AGE.search(l) for _n, l in pages[p])}
    for p in sorted(pages):
        for n, l in pages[p]:
            s = re.sub(r"\s+", " ", l).strip(" |#")
            if not s: continue
            m = START.match(s)
            if m and len(re.sub(r"[^A-Z]", "", m.group("sur"))) >= (2 if re.fullmatch(r"[\dLlIGSOo%]{1,4}", m.group("no")) else 3):
                cur = {"pdf": p, "line": n, "sur": norm_sur(m.group("sur")), "raw": m.group("rest")}
                out.append(cur); continue
            # (a capital split off its surname, «.W HITE Howard», joined first)
            m2 = START2.match(re.sub(r"(?<=[\s.])([A-Z]) (?=[A-Z]{3,}\b)", r"\1", s))
            if m2 and p in listp and not KNOWNC.match(m2.group("rest")):
                cur = {"pdf": p, "line": n, "sur": norm_sur(m2.group("sur")), "raw": m2.group("rest"), "start2": True}
                out.append(cur); continue
            if cur is not None and cur["pdf"] in (p, p - 1): cur["raw"] += " " + s
    for e in out:
        # a word broken at the line's end («Aus- trio», «fran- ca», «Zschach- witz»): joined
        raw = re.sub(r"([a-zà-ž])- ([a-zà-ž])", r"\1\2", e["raw"])
        # (2026-12-08dc: «30, Cruz.Madrid- Madrid-Hispanio» gave «Cruz») a stop joining a street and its town opened
        raw = re.sub(r"(?<=[a-zà-ž])\.(?=[A-ZÀ-Ž][a-zà-ž])", ". ", raw)
        f = [x.strip(" .;,") for x in re.split(r"\s+[—–-]{1,3}\s*|\s*[—–]{1,3}\s+|\s*--+\s*", raw)]
        f = [x for x in f if x]
        e["fields"] = f
        first = f[0] if f else ""
        gm = re.match(r"(?P<given>[A-ZÀ-Ž][a-zà-ž]+(?:[ -][A-ZÀ-Ž][a-zà-ž]+)?\.?(?:\s?[A-Z]\.)*)[,.]?\s*(?P<addr>.*)$", first)
        e["given"] = gm.group("given").strip(" .") if gm else ""
        e["given"] = re.sub(r"^Ql(?=[a-zà-ž])", "Cl", e["given"])   # (2026-12-08dc: «Qlotilde», the OCR's Q for C)
        e["addr0"] = gm.group("addr").strip(" .,") if gm else first
        age = next((int(a.group(1)) for x in f for a in [AGE.search(x)] if a), None)
        e["age"] = age
        ai = next((i for i, x in enumerate(f) if AGE.search(x)), None)
        # the country: the field before the occupation, a word in -io/-o/-ia (Germanio, Francio, Suedo, Austrio, Anglia)
        # (never an occupation's or a person's ending: «Mekanikisto», «Studento», «Instruktisto» are no country)
        CTRY = r"(?![A-Za-zÀ-ž]*(?:isto|anto|into|onto|ulo|ino|ero|oro|iko|ento)$)[A-ZÀ-Ž][a-zà-ž]+(?:io|ia|o|a)"
        ci = next((i for i, x in enumerate(f[1:ai] if ai else f[1:], 1) if re.fullmatch(CTRY, x)), None)
        # (2026-12-08dc: «Piazza Cavour — Biella — : Novara, Italio», «Biella» read as a country by its ending, «Piazza» as the
        # town) a field ending in a known country word after it wins: then the town is the field before, not a province
        # opened by «:»
        kc = next((i for i, x in enumerate(f[1:ai] if ai else f[1:], 1) if KNOWNC.search(x.split(",")[-1].strip(" .")) and re.fullmatch(r"(?i)\W*" + KNOWNC.pattern[4:] + r"\W*", x.split(",")[-1].strip(" ."))), None)
        if kc and ci and kc > ci and f[kc].lstrip().startswith(":"): ci = None
        e["country"] = f[ci] if ci else ""
        e["town"] = (f[ci - 1] if ci and ci - 1 >= 1 else (e["addr0"].split(",")[-1].strip() if e["addr0"] else "")) if ci else ""
        e["town"] = re.sub(r"^(?:\d+\S*\s+)?", "", e["town"]).strip(" ,.")
        if ci and ci - 1 == 0: e["town"] = e["addr0"].split(",")[-1].strip()
        # THE COUNTRY INSIDE THE FIRST FIELD («Pilinitzer str. 27 II. Kleinzschachwitz ap. Dresden, Germanio — Mekanikisto»):
        # its last comma's chunk the country, the one before the town, the next field the occupation
        if not ci:
            ch = [c.strip(" .") for c in e["addr0"].split(",")]
            if len(ch) >= 2 and re.fullmatch(CTRY, ch[-1]):
                e["country"], e["town"] = ch[-1], re.sub(r"^.*\b(?:str|gasse|gatan|Road|Rd|rue|via)\b\.?\s*[\d/]*\s*\S*\s*", "", ch[-2]).strip(" .") or ch[-2]
                e["addr0"] = ", ".join(ch[:-2] + ([ch[-2]] if re.search(r"\d", ch[-2]) else [])).strip(" ,")
                ci = 0
        # NO COUNTRY READ: a known country word anywhere in the first fields, any case, junk after it («Suedo sm», «suedo»,
        # «France»), the town the chunk before it; else the field before the occupation («Augustin — St-Etienne … — …
        # instruktisto — 29 yari»; «Pierre. 15 Avenue des Eperons d'or — Ixelles Bruxelles — Imprimisto — 27 yari»)
        if ci is None and ai:
            for i in range(0, ai):
                ch = [c.strip(" .") for c in re.split(r"[,.]\s+|-\s+(?=(?i:" + KCORE + r")\b)", f[i]) if c.strip(" .")]   # (and «Madrid- Hispanio», 2026-12-08dc)
                k = next((j for j, c in enumerate(ch) if KNOWNC.match(c)), None)
                if k is not None:
                    e["country"] = KNOWNC.match(ch[k]).group(0)
                    # (a province after «:» gives way to the field before, never the name's field: De Guesnet's «: St-Brieuc» is his town)
                    e["town"] = (ch[k - 1] if k >= 1 and not (ch[k - 1].lstrip().startswith(":") and i >= 2) else (f[i - 1] if i >= 2 else "")).lstrip(": ")
                    ci = i; break
            if ci is None and ai >= 2:
                e["town"] = f[ai - 2] if ai - 2 >= 1 else ""; ci = ai - 2
            e["town"] = re.sub(r"^(?:\d+\S*\s+)?", "", e["town"] or "").strip(" ,.")
            if re.search(r"\d|(?i:\b(?:rue|str|gatan|road|avenue|place|gasse)\b)", e["town"]): e["town"] = e["town"].split()[-1] if e["town"].split() else ""
        e["occ"] = (f[ci + 1] if ai and ci + 1 < ai else "") if ci is not None else ""
        # (2026-12-08dc) an occupation holding an address («16, Rue Abraham, Le Mans, 4 France. Registragal Impostisto»): what
        # follows the country word; a province and country for one («: Novara, Italio»): the next field; the town for one
        # («Newcastle on Tyne» before «Ledro-fabrikisto, 37 yari»): what precedes the age in the age's field
        km = list(re.finditer(r"(?i)\b(?:" + KCORE + r")\b\.?", e["occ"]))
        if km and (re.search(r"\d", e["occ"]) or e["occ"].lstrip().startswith(":")):
            rest_ = e["occ"][km[-1].end():].strip(" .,;:")
            if rest_: e["occ"] = rest_
            elif ci is not None and ai and ci + 2 < ai: e["occ"] = f[ci + 2]
            else: e["occ"] = ""
        if ai is not None and e["occ"] and (JM.town_anywhere(e["occ"]) or NR_fold(e["occ"]) == NR_fold(e.get("town") or "")
                                            or (e.get("town") and NR_fold(e["occ"]).startswith(NR_fold(e["town"])) and len(e["town"]) >= 4)
                                            or (len(re.split(r"[-,]", e["occ"])[0].strip()) >= 4 and re.split(r"[-,]", e["occ"])[0].strip()[:1].isupper()
                                                and JM.town_anywhere(re.split(r"[-,]", e["occ"])[0].strip()))):   # («Berchem-Luxemburg», 2026-12-08dc)
            pre = re.sub(r"[,;]?\s*\d{1,2}\s*[yv]ari.*$", "", f[ai]).strip(" ,.;")
            e["occ"] = pre if pre and not AGE.search(pre) else ""
        if not e["town"]: e["town"], e["town_fb"] = town_fallback(f, ai, e["given"]), True
        # a street and its number before the town («Brauhausplatz 6 I Cothen en Anhalt»): struck off
        if re.search(r"\d", e["town"]): e["town"] = re.sub(r"^.*\d+\S*\s+(?:[IVX]+\s+)?", "", e["town"]).strip(" ,.")
        # A TOWN THE GAZETTEER DOES NOT KNOW (nor its first word of four letters or more: «Dep», «Fervoyal Oficestro», a
        # village): joined without it, its lines naming no town, as the Catholic list's doubtful headings (the join does not
        # test the town: Pfaundler was joined by his forename and written «ĉe Dep», 2026-11-19ir)
        # (the whole first, then its capitalised pieces of four letters or more, left to right, the first the gazetteer
        # knows taken: «Niedersedlitz ap. Dresden», «Verdun-s- Meuse» → Verdun, «Rue Montaigu. Caen», «la Graz»)
        # (a river after the town, «Altona, Elbe»: the place before it; round 2, the sample r3i)
        if re.fullmatch(r"Elbe|Rhein|Main|Oder|Donau|Saale|Weser|Spree|Mosel|Neckar", e["town"] or ""):
            rv = re.search(r"([A-ZÀ-Ž][\wÀ-ž-]{2,})\W+" + e["town"], e["raw"])
            e["town"] = rv.group(1) if rv else ""
        # (2026-12-08dc) a department in brackets is no town, the place before it is («College de Lesneven (Finistere)»); a
        # «Region-Country» chunk is the region, the chunk before it the town («Fosseboudeau près Blaye, Gironde-Francio»)
        if e["town"] and len(e["town"]) >= 4 and re.search(r"\(\s*" + re.escape(e["town"][:6]) + r"[\w-]*\s*\)", raw):
            bm = re.search(r"([A-ZÀ-Ž][\wÀ-ž'’-]{2,})\s*\(\s*" + re.escape(e["town"][:6]) + r"[\w-]*\s*\)", raw)
            if bm: e["town"] = bm.group(1)
        rc = re.search(r"([^,—–]+),\s*" + re.escape(e["town"] or "\x00") + r"\s*-\s*(?:" + KCORE + r")\b", raw, re.I) if e["town"] else None
        if rc: e["town"] = rc.group(1).strip(" .")
        # «X près Y», «X ap. Y», «X b/ Y», «X bei Y»: X, named though the gazetteer may not know it («Niedersedlitz ap. Dresden»,
        # «Warstade B/ Stade»: the gazetteer took the bigger town after the marker)
        # (the second round: «Niedersedlitz. Sachsenwerk ap. Dresden», the factory before the marker; «Jaubegast ap. Dresden»,
        # the OCR's Laubegast) X where the gazetteer knows it; else a known place just before X; else «X apud Y», as printed
        near = None
        for src in (e["town"] or "", raw):
            nm_ = re.search(r"([A-ZÀ-Ž][\wÀ-ž'’-]{2,}(?:[ -][A-ZÀ-Ž][\wÀ-ž'’-]+)?)\s+(?:près|pres|ap\.?|apud|[Bb]/|bei|b\.)\s+([A-ZÀ-Ž][\wÀ-ž'’-]+)", src)
            if nm_ and (not e["town"] or e["town"] in src[nm_.start():nm_.end() + 40] or src is e["town"]):
                x, y = nm_.group(1), nm_.group(2)
                if JM.town_anywhere(x): near = x
                else:
                    before = [w for w in re.split(r"[.,;]\s*", re.split(r"[—–]", src[:nm_.start()])[-1]) if w.strip()]
                    k_ = next((w.strip() for w in reversed(before[-2:]) if len(w.strip()) >= 4 and JM.town_anywhere(w.strip())), "")
                    # (a capitalised word just before X in the same field, after a stop, is the place: «Niedersedlitz. Sachsenwerk»)
                    pv = before[-1].strip() if before and re.search(r"\.\s*$", src[:nm_.start()].rstrip()[:-len(x)] if src[:nm_.start()].rstrip().endswith(x) else src[:nm_.start()]) else ""
                    pv = pv if re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]{3,}(?:-[A-ZÀ-Ž]?[a-zà-ž]+)?", pv) and pv not in (e["given"] or "") else ""
                    near = k_ or (f"{pv} apud {y}" if pv else f"{x} apud {y}")
                break
        if near: e["town"] = near
        tw_ = e["town"]
        known = tw_ if tw_ and (JM.town_anywhere(tw_) or near) else next((w for w in re.split(r"[,;()]|\.\s*|\s+ap(?:ud)?\.?\s+|[-–:]\s*|\s+", tw_ or "")
                                                                 if len(re.sub(r"[^A-Za-zÀ-ž]", "", w)) >= 4 and w[:1].isupper() and not KNOWNC.fullmatch(w) and JM.town_anywhere(w)), "")
        e["doubt"] = bool(tw_) and not known
        if known: e["town"] = known
        e["civil"] = next((x for x in f[ai + 1:ai + 2] if CIVIL.match(x)), "") if ai is not None else ""
        # the languages: a field mostly of language names (an office beside it, «Prezidanto di la Ido Societo en Wien», is not)
        def langish(x):
            # (a field that opens on a profession is none, «Profre de Esperanto ed Ido»: the sample 2026-11-19ai)
            if re.match(r"(?i)\W*(?:prof|instrukt|direkt|redakt|sekretar|studento|oficist|general|kolonel|kapitan|leŭtenant|leutenant|major|medicin)", x): return False   # (a rank: 2026-12-08dc)
            ws = re.findall(r"[A-Za-zÀ-ž]{3,}", x)
            return bool(ws) and len(LANGW.findall(x)) * 2 >= len([w for w in ws if w.lower() not in ("poke", "lektas", "parolas", "malnuva")])
        e["langs"] = next((x for x in (f[ai + 1:ai + 4] if ai is not None else []) if langish(x) and not CIVIL.match(x) and not x.lower().startswith("kore")), "")
        e["date"], e["folio"] = date
    # (no age and fewer than three fields: the covers' and the back pages' capitals, no entry)
    return [e for e in out if e["age"] is not None or len(e["fields"]) >= 3]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--items", default=",".join(ITEMS)); ap.add_argument("--show")
    a = ap.parse_args()
    items = a.items.split(",")
    if a.show:
        it, pg = a.show.split(":")
        for e in entries(it):
            if e["pdf"] == int(pg):
                print(f"{it} PDF {e['pdf']} l. {e['line']} · {e['sur']} | {e['given']} | addr «{e['addr0']}» | town «{e['town']}» | {e['country']} | occ «{e['occ']}» | age {e['age']} | {e['civil']} | langs «{e['langs']}» | {e['folio']}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-ido-adresaro.md"), ("tsv", f"ido-adresaro-{a.tag}.tsv"), ("rev", f"IDO-ADRESARO-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, items)
    rows, lines, cnt = [], [], collections.Counter()
    for it in items:
        key = OJ.KEYS[it]; DX.SELF_KEY = key
        for e in entries(it):
            cnt["entries"] += 1
            name = f"{e['given']} {e['sur']}".strip()
            if not e["town"]: cnt["held: sen urbo"] += 1; rows.append([it, e["pdf"], e["line"], "", name, " — ".join(e["fields"]), "", "held: sen urbo"]); continue
            label, verdict, how, cands = OJ.join(hits, it, e["pdf"], name, "" if e["doubt"] else e["town"])
            if e["doubt"]: cnt["(urbo nekonata: sen urbo en la linioj)"] += 1
            cnt[verdict] += 1
            rows.append([it, e["pdf"], e["line"], e["town"], name, " — ".join(e["fields"]), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{key}, PDF {e['pdf']}, l. {e['line']}"
            ws = (e["sur"] + " " + " — ".join(e["fields"])).split(); anc = " ".join(ws[:12])
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «{e['folio'] or BOOK}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
            shown = DX.clean_name(name) or name; tw = "" if e["doubt"] else e["town"]; d = e["date"]
            lines.append(f"- $$$ {hp} **{d}** · {{aperoj: {BOOK}}} · {shown} aperas en la *{BOOK}* ({e['folio'] or d}){', ĉe ' + tw if tw else ''}. · {anc} · {loc} · [B] · {conf}")
            if tw and e["addr0"] and (re.search(r"\d", e["addr0"]) or DX.ADDR.search(e["addr0"])):
                lines.append(f"- $$$ {hp} **{d}** · {{loĝado: {tw}}} · {shown} loĝas ĉe {e['addr0']} ({tw}). · {anc} · {loc} · [?] · {conf}")
            if e["occ"] and not re.search(r"(?i)sen prof", e["occ"]):
                lines.append(f"- $$$ {hp} **{d}** · {{profesio: {e['occ'].lower()}}} · {shown} estas «{e['occ']}» (Ido). · {anc} · {loc} · [?] · {conf}")
            if e["age"] and 10 <= e["age"] <= 95:
                y = int(d[:4]); lines.append(f"- $$$ {hp} **inter {y - e['age'] - 1} kaj {y - e['age']}** · {{naskiĝo}} · {shown} havis {e['age']} jarojn en {e['folio'] or d}. · {anc} · {loc} · [BIO] · {conf[:-1]}; ⟦kalkulite: {d} − {e['age']} jaroj⟧)")
            # THE CIVIL STATE (the editor 2026-11-18 22:5x): {familio: ‹state›}, the Ido word
            # rendered, the children after it as printed («Mariajita, un inf.» → «edziĝinta, unu infano»)
            st = civil_state(e["civil"])
            if st:
                lines.append(f"- $$$ {hp} **{d}** · {{familio: {st}}} · {shown} estas {st} (la *{BOOK}*, {e['folio'] or d}). · {anc} · {loc} · [BIO] · {conf}")
            if e["langs"]:
                lines.append(f"- $$$ {hp} **{d}** · {{studo: lingvoj}} · {shown} indikas la lingvojn: {e['langs']}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["item", "pdf", "line", "town", "name", "fields", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-ido-adresaro.md\n\n`[Written by tools/ido-adresaro-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the Ido {BOOK}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[7].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Ido {BOOK}, read by tool ({a.tag})\n\n`[GENERATED by tools/ido-adresaro-extract.py. Do not hand-edit — re-run it.]`\n\n**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f"\n\n## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3] or '?'}: «{r[4]}» · {r[6]} · {r[7]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
