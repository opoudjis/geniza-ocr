#!/usr/bin/env python3
"""The directory extractor (runbook D4c; 2026-10-27, the editor): the entries of an address book or directory read by tool, not by legiloj, and
written as fact lines for the persons already on the roster only.

    tools/directory-extract.py jarlibro-societies --hits HITS.tsv --tag TAG [--years 1904,1906] [--write]

jarlibro-societies: the groups-and-societies part of the *Tutmonda Jarlibro Esperantista* 1904–1910 (ÖNB ANNO e4d; the
members' lists, read across their columns by the OCR, wait for Miles's re-cut at the gutters). Each group: its name and
town, and its officers as printed («— Pr., W. H. Woodcock, esq. Sek., S. G. Throssell, Holy Bank, Latchford»; from 1908
«Prez. : … — Sek. : …», the U. E. A. delegate and the consul beside the group). An officer becomes a line only when:
  - a strong hit of the name search (HITS, `ocr-dowse.py --strong-only` over the seven volumes) on that page falls inside
    the printed name, so the person is on the roster; and
  - the person's profile bears the identification out: the group's town, or the printed initials or forename before the
    surname. A hit with neither, or with two roster persons borne out, is held, listed in the review, and makes no line.
Lines per officer: {ofico: ‹role›, ‹group›}; {loĝado: ‹town›} where an address is printed with the name; {profesio: …}
where an Esperanto occupation is. Dated by the volume's year (⟦la jaro de la jarlibro⟧). Writes, with --write:
  dowse/tutmonda-jarlibro-esperantista/facts-return-TAG-societies.md   (the lines, in the full form: for the assembler)
  dowse/tutmonda-jarlibro-esperantista/societies-TAG.tsv               (every officer parsed, with the verdict)
  dowse/tutmonda-jarlibro-esperantista/SOCIETIES-REVIEW-TAG.md         (the counts, the held, a sample of each kind)
It refuses to overwrite any of them. Without --write it prints the counts. Ezri."""
import argparse, collections, csv, glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse", "tutmonda-jarlibro-esperantista")
PROFILES = os.path.join(G, "profiles")
csv.field_size_limit(sys.maxsize)

# THE SOCIETIES' PAGES (2026-10-27, the pages with «fondita» in runs; the members' pages have none): each volume's runs
PARTS = {1904: [(5, 20), (237, 239)], 1905: [(3, 24), (303, 306)], 1906: [(5, 41), (393, 397)], 1907: [(111, 348)],
         1908: [(59, 176), (193, 193)], 1909: [(55, 188), (238, 238)], 1910: [(9, 213)]}
ITEM = "ANNO_e4d_{y}0005"
KEY = "tutmonda-jarlibro-esperantista-{y}-anno-0005"

# «fondita» as the OCR prints it: londita, Iondita, ondita, &ondita, ©ndita, fondira, fondila, o1fondita
FOND = re.compile(r"(?<![a-zĉĝĥĵŝŭ])[fFlLI1©&]?[oO0©]?n[dl][il1][tlr]a\b")
GROUPHEAD = re.compile(r"^\W{0,3}(?:G\.\s?E\.|E\.\s?G\.|E\.\s?K\.|K\.\s?E\.|Esperanta\s+(?:Klubo|Grupo|Societo)|Klubo|Societo|Grupo)(?!\w).{0,60}\ben\s+[A-ZÀ-Ž]")
PLACEHEAD = re.compile(r"^\W{0,3}[A-ZÀ-Ž][\wÀ-ž'’-]+(?:[ -][\wÀ-ž'’-]+){0,3}\s*\.?$")
# the officers' marks, first match wins at a place (so «Pr. kaj Sek.» before «Pr.», «Hon. pr.» before «Pr.»); each must be
# followed by its stop («.», «,», «:», «;»), so «Pr» inside «Königsberg-i.-Pr.» and a surname «Sek…» are not taken
ROLES = [("honora prezidanto", r"Hon(?:ora)?[^\w\s]{0,3}\s*[pP]r(?:ez(?:idanto)?)?"),
         ("prezidanto kaj sekretario", r"Pr(?:ez)?\.?\s*(?:kaj\s*|-)[Ss]ek(?:r)?"),
         ("ĝenerala sekretario", r"Sek(?:r)?\.?\s*generala"),
         ("vicprezidanto", r"V[iaĉe][cĉe]\s*-?\s*p(?:r(?:ez)?)?"),
         ("sekretario kaj kasisto", r"Sek(?:r)?\.?\s*-?\s*[Kk]as(?:isto)?"),
         ("prezidanto", r"(?<![-\w])Pr(?:ez(?:idanto)?)?"),
         ("helpanta sekretario", r"Helpanta\s+sek"),
         ("deputata sekretario", r"Deputata-?\s*Sek"),
         ("sekretariino", r"Sekretariino"),
         ("honora sekretario", r"Hon\.?\s*Sek"),
         ("sekretario", r"(?<![-\w])(?:I{1,2}\.\s*)?Sek(?:r|retario)?"),
         ("kasisto", r"(?<![-\w])Kas(?:isto)?"),
         ("bibliotekisto", r"Bibliotekisto"),
         ("korespondanto", r"korespondanto"),
         ("delegito de U. E. A.", r"Delegito\s*\(?U\.?\s*E\.?\s*A\.?\)?"),
         ("konsula agento", r"Konsul-?\s*Agento"),
         ("konsulo", r"Konsulo"),
         ("komitatano", r"Aliaj\s+[Kk]omitatanoj")]
ROLE = re.compile("(?:" + "|".join(f"(?P<r{i}>{p})" for i, (_, p) in enumerate(ROLES)) + r")(?:\s*[.,:;])+\s*")
# AN OFFICER'S ROLE WRITTEN INTO HIS NAME (the dowse runbook's «still to build»; measured 2026-12-20 00:4x, Miles: 37 of
# 11-15tf's 8,905 rows; BUILT 2026-12-20 on the editor's 00:4x): an Esperanto role word as printed, singular or plural,
# with «vic-», «honora», «aliaj» and a feminine «-in-» («vicprezidantoj», «Vickonsulino», «Aliaj komitatanoj», OCR «Alıiaj»)
RW = (r"(?:honoraj?\s+|al[iı]{1,2}aj\s+)?(?:vic-?\s?)?(?:prezidant|sekretari|kasist|komitatan|delegit|konsul|bibliotekist|"
      r"direktor|korespondant)(?:in)?oj?(?:-(?:kasist|sekretari)(?:in)?oj?)?")
RWI = re.compile(RW, re.I)

def role_word(w, paren=""):
    """the role a printed role word names: «vicprezidantoj» → «vicprezidanto», «Aliaj komitatanoj» → «komitatano»,
    «Delegito (U. E. A.)» → «delegito de U. E. A.»."""
    w = re.sub(r"^(?:al[iı]{1,2}aj)\s+", "", w.lower())
    w = re.sub(r"oj\b", "o", re.sub(r"^vic-?\s?", "vic", w))
    return w + " de U. E. A." if w.endswith("delegito") and paren and "U" in paren else w

# a heading's tail before its colon: a bracket («(U. E. A.)», «(Gr.)», «[Asocia?]») or an abbreviation («Gr.»)
HTAIL = r"\s*(\([^)]*\)?|\[[^\]]*\]?|[A-ZÀ-Ž][a-z]{0,3}\.)?\s*:\s*"

def role_bare(s):
    """a role word and nothing else but its bracket and junk: no name («kasisto», «Delegito (U. A. E.)», «loe
    Sekretarioj»). Without a role word it is never bare: an OCR «(» for «G» opens many names («(rabriel Chavet»)."""
    if not RWI.search(s):
        return False
    t = RWI.sub(" ", re.sub(r"(?i:" + RW + r")\s*\([^)]*\)?", " ", s))
    return not any(re.search(r"[A-ZÀ-Ž]", w) and len(re.sub(r"\W", "", w)) >= 2 for w in t.split())

def role_in_name(role, seg):
    """[(role, segment)] for one officer's segment, the role heading read into the name taken out (four guarded cases):
    (1) a heading with a colon at the start sets the role («vicprezidantoj : Mazen», sekretario before: 1907 PDF 198;
        «5. Direktoro : H. Hodler»); (2) one inside, after a stop, splits the segment in two officers («Henri Dupont.
        Alıiaj komitatanoj : Joseph Picquereau», 1908 PDF 84); (3) a role alone is no officer («kasisto», «Direktoro»);
    (4) a role word with no colon before a capitalised name is a title, left out, the role kept («Delegito Joseph
        Maublanc», «Direktoro F. V. Gustafsson»). The fifth case, a role after a stop at the end of the name, is cut in
        role_tail() on the name alone, so the address after it stays."""
    s = seg.strip()
    # only inside the name, the segment's first comma chunk: a heading in the address part (the 1910 volume's
    # «Vicdelegito (U. E. A.) : …» after a delegate's street) is another matter, measured apart, not taken here
    comma = s.find(",") if "," in s else len(s)
    m = re.search(r"[.;]\s+(" + RW + r")" + HTAIL + r"(?=\S)", s, re.I)
    if m and 0 < m.start() < comma and NAMEWORD.search(s[:m.start()]):   # «5. Direktoro : H. Hodler» is a heading, not a split
        return role_in_name(role, s[:m.start() + 1]) + role_in_name(role, s[m.start() + 1:])
    m = re.match(r"^\W{0,3}(?:\d+\.\s*)?(" + RW + r")" + HTAIL, s, re.I)
    if m:
        s, role = s[m.end():], role_word(m.group(1), m.group(2) or "")
    if role_bare(s):
        return []
    m = re.match(r"^\W{0,3}(?i:" + RW + r")\s*(?:\([^)]*\)?)?\s+(?=[A-ZÀ-Ž])", s)
    if m:
        s = s[m.end():]
    return [(role, s)]

def role_tail(name):
    """the name cut before a capitalised role word after a stop («Bres. Delegito (U. E», «Munuel de la Torre. Konsulo (por
    Komerco) kaj», «Isabel Gonzales Garcia. Sekretario korespondanto kaj Direktoro»)."""
    for m in re.finditer(r"\.\s+(?=(?i:" + RW + r")\b)", name):
        if m.start() > 0 and name[m.end()].isupper() and NAMEWORD.search(name[:m.start()]):   # never down to «kaj.»
            return name[:m.start() + 1]
    return name

NAMEWORD = re.compile(r"[A-ZÀ-Ž][a-zà-ž]+|[A-ZÀ-Ž]{2,}")   # a capitalised word, the least a kept name must hold
# the titles before a name, left out of it
TITLE = re.compile(r"^(?:(?:D['’'”»°o9?]*\s*r?o?\.?|Dr\.?|Dro|med\.|Prof\.?|Rev\.?|pastro|S-?ro|Sro|Sino|Sinjoro|F[i'’”\"]?[nrw]?[o9»”]?|"
                   r"Fino|Firo|Fiw|Siro|Kol\.?|Col\.?|Lt\.?|Lieut\.?|lieut\.-colonel|Sir|Hon\.?|D\.|R\. P\.|Kapitano)\s+)+")
OCC = re.compile(r"^(?:[a-zĉĝĥĵŝŭ][a-zĉĝĥĵŝŭ-]*(?:isto|ero|oro|anto|into|ulo|iko|estro|ano|ario|ento)|pastro|advokato|notario|"
                 r"instruisto|studento|lernanto|oficisto|kuracisto|presbitero|eksoficiro)(?:\s+(?:de|en|ĉe|el)\s+[^,.;]{1,40})?$")
ADDR = re.compile(r"\d|\w(?:str|strasse|straße|gatan|gade|weg|gasse|platz|ulica|utca)\b|\b(?:str|street|rd|road|rue|place|avenue|ave|ter|terrace|square|lane|ul|ulica|platz|gasse|weg|calle|"
                  r"plaza|via|straat|laan|boul|bd)\b\.?", re.I)
STREET = re.compile(ADDR.pattern.split("|", 1)[1], re.I)
DEGREE = re.compile(r"^(?:esq|B\.\s?A|M\.\s?A|L\.\s?L\.\s?D|C\.\s?I\.\s?E|F\.\s?R\.\s?P\.\s?S|D\.\s?lit|A\.\s?C\.\s?P|F\.\s?B\.\s?E\.\s?A|\[[PS]\]?|\(?[PS]\)?)\.?$", re.I)
STOPW = {"esq", "kaj", "de", "la", "en", "ĉe", "of", "the", "and", "von", "van", "der", "den", "le", "du", "des", "y",
         # titles, read or misread, never a forename («Blondel … laŭ la persona nomo Fino», F^ino; «Abato Boudier»:
         # the members' run w, 2026-10-31)
         "fino", "fine", "fire", "fin", "sino", "simo", "siuo", "abato", "pastro", "doktoro", "docteur", "madame", "mademoiselle",
         "monsieur", "miss", "mrs", "mme", "mlle", "sra", "srta", "fils", "père"}

def page_lines(item):
    """{pdf page: [(line number in the text, line)]} of the item's preferred text."""
    out, p = {}, None
    with open(os.path.join(G, "sources", "ocr-preferred", item + ".txt"), encoding="utf-8") as fh:
        for n, l in enumerate(fh, 1):
            m = re.match(r"=== page (\d+) ===", l)
            if m: p = int(m.group(1)); out[p] = []; continue
            if p is not None: out[p].append((n, l.rstrip("\n")))
    return out

def norm(w):
    return re.sub(r"[^\wĉĝĥĵŝŭ'-]", "", w.lower()).strip("'-")

def entries(pages, runs, late=False):
    """The groups in the pages: [{pdf, line, group, town, body: [(n, text)]}], a group from its «fondita» line to the
    next group's heading. The heading: the line's text before «fondita», else the last non-empty line above it."""
    seq = [(p, n, t) for a, b in runs for p in range(a, b + 1) for n, t in pages.get(p, [])]
    starts = []
    for i, (p, n, t) in enumerate(seq):
        m = FOND.search(t)
        if not m or m.start() > 90:
            # a group's name with no «fondita» the OCR could read below it («G. E. Fajrero en Rusĉuk (Roustchouk),» /
            # «pon la 159 Ae februaro 1903», 1904 PDF 9): its name starts it all the same, or its officers go to the
            # group above
            if GROUPHEAD.match(t.strip()) and not any(FOND.search(seq[x][2]) for x in range(i, min(i + 3, len(seq)))):
                starts.append((i, i, t.strip(" ,;|")))
            continue
        head = lead(t[:m.start()].strip(" ,;|"))
        j = i
        if len(re.sub(r"[^A-Za-zÀ-ž]", "", head)) < 4:
            j = i - 1
            while j >= 0 and len(seq[j][2].strip()) < 4: j -= 1
            above = seq[j][2].strip(" ,;|") if j >= 0 else ""
            # a region in brackets on a line of its own, under the town's heading («Johnstown» / «(G. Wales),» / «E. G.,
            # fondita …», 1910 PDF 102; «Brisbane» / «(Queensland).» / «k E. K., fondita …», 1909): no name, the short
            # one before «fondita» stands («E. G.»: the third check, 2026-10-27, lines 25 and 34)
            if re.fullmatch(r"\W*\([^()]{2,40}\)\W*", above) and re.sub(r"[^A-Za-zÀ-ž]", "", head): j = i
            else: head = above
        # a name over two lines («Societo Esperanto por ellernado kaj dissemado de Esperanto» / «inter Angleparolantaj
        # popoloj,»): the line above joins it when this one starts in lower case
        if head[:1].islower() and j > 0:
            x = j - 1
            while x >= 0 and not seq[x][2].strip(): x -= 1
            if x >= 0: head = seq[x][2].strip(" ,;|") + " " + head; j = x
        starts.append((j, i, head))
    # FROM 1908 THE TOWN HEADS ITS GROUPS, on a line of its own («Brighton» / «(Sussex).»), and the U. E. A. delegate and the
    # consul stand under it, before or after the group: a town's heading ends the group above, and opens the body of the
    # first group under it
    # the heading with the margin's junk taken off both ends («Paisley I», «| Preston. 3», «iu Oldham. E», 1908); a line in
    # capitals is a running head or a country, never a town
    place = {x: re.sub(r"(?:\s+(?:[^\w\s]+|\d+|[A-Za-z]|[A-Z]{2,3}))+\s*$", "", lead(t.strip())) for x, (p, n, t) in enumerate(seq)} if late else {}
    # (nor an address's last word run on to a line of its own: «… 49, Kleine» / «Beerstraal.», 1908 PDF 83, taken for the
    # Antwerp group's town, Istace «loĝas en Beerstraal»: the third accuracy check, 2026-10-27, line 18)
    heads = [x for x, (p, n, t) in enumerate(seq) if late and PLACEHEAD.match(place[x]) and not FOND.search(t)
             and not ROLE.search(t) and len(place[x].split()) <= 4 and not place[x].isupper() and not ADDR.search(place[x])
             and not STREETW.search(place[x].strip(" ."))
             # a capital first (PLACEHEAD's «À-Ž» takes in «ĉ»: «ĉiu grupo.», 1908 PDF 83, the town of «La Verda Stelo»)
             and re.sub(r"^\W+", "", place[x])[:1].isupper()] if late else []
    out = []
    for k, (j, i, head) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(seq)
        town, b0 = "", i
        if late:
            ph = [x for x in heads if x < j]
            nx = [x for x in heads if x > i]
            if nx: end = min(end, nx[0])
            # only the first group under a heading takes its town: a second may be under a heading the OCR lost («Reading»,
            # 1908 PDF 100, ran into the line above, and its society took Putney), so it takes none
            if ph and (k == 0 or ph[-1] > starts[k - 1][1]):
                town = re.sub(r"[^\wÀ-ž' -]", "", place[ph[-1]]).strip(); b0 = ph[-1] + 1
        body = [(seq[x][0], seq[x][1], seq[x][2]) for x in range(b0, end)]
        ht = head_town(head)
        if ht: town = ht
        out.append({"pdf": seq[i][0], "line": seq[i][1], "group": re.sub(r"\s+", " ", head), "town": town, "body": body})
    # THE SIGNALS, for each officer's own group and town (2026-10-27, the accuracy check: 9 of 40 lines named the group or
    # town of the block the officer was parsed into, not his own: Beale under the London club, not its Forest-Gate branch;
    # Paal under Omsk, not Pernov): every group's heading, and every town's heading, by its place in the pages; a town's
    # heading in capitals that is no country nor running head («FOREST-GATE», a branch) counts in every volume
    # a town with a word under three letters is the margin's junk («Mej aj Machhlipith», «Si p Lj», 1909 PDF 80, 84), not a town
    towns = [(x, re.sub(r"[^\wÀ-ž' -]", "", place[x]).strip()) for x in heads
             if all(len(w) >= 3 or (k and w.lower() in PARTICLES | {"on", "am", "in"}) for k, w in enumerate(re.sub(r"[^\wÀ-ž' -]", "", place[x]).split()))]
    for x, (p, n, t) in enumerate(seq):
        c = lead(t.strip()).strip(" .,:;|—-")
        if c.isupper() and 1 <= len(c.split()) <= 3 and len(re.sub(r"\W", "", c)) >= 4 and not COUNTRY.search(c):
            towns.append((x, c.title()))
    sig = {"idx": {(p, n): x for x, (p, n, t) in enumerate(seq)}, "groups": [(j, head, head_town(head)) for j, i, head in starts],
           "towns": sorted(towns)}
    for e in out: e["sig"] = sig
    return out

# a street's word ending a heading: no town («Beerstraal», the OCR's «Beerstraat»)
STREETW = re.compile(r"(?:straat|straal|strasse|straße|str|gasse|gatan|gata|gade|vej|vägen|ulica|rue|road|street|lane)$", re.I)
# a firm's address after the person's own («Monteusstraal, 59 (Bergerhoul): F» [rma Verbeeck. Walvisch str., 23»: the
# third check's line 18, two addresses run together): the person's address stops before it
FIRM = re.compile(r"\bF\W{0,3}[i\[|]?\W{0,2}rma\b|\bFirmo\b|\bc/o\b", re.I)

COUNTRY = re.compile(r"(?:UJO|IO|ANDO|IKO|AJO|ARIO|ALO|ILO)\b|ESPERANT|TUTMONDA|JARLIBRO|SOCIET|ADRESARO|REGISTRO|KOMITAT|"
                     r"INSTITUCI|ASOCI|GRUPOJ|SOCIETOJ|AMERIKO|EŬROPO|EUROPO|AZIO|AFRIKO|OCEANIO|MALTA|KANADA|USONO|TRANSVAAL")

def head_town(head):
    """The town a group's heading names: «G. E. en Warrington», or a town before the group on its line («Pernov. E.G.»)."""
    m = re.search(r"\ben\.?\s+([A-ZÀ-Ž][\w'’.-]+(?:[\s-]+(?:on|in|i\.|am|upon|de|del|la|le|sur|les)?[\s-]*[A-ZÀ-Ž][\w'’.-]+)*)", head)
    if m: return m.group(1).strip(" .,")
    m = re.match(r"^\W*([A-ZÀ-Ž][\wÀ-ž'’-]+(?:[ -][A-ZÀ-Ž][\wÀ-ž'’-]+)?)(?:\s*\([^)]{2,30}\))?\.\s*(?:E\.\s?G|G\.\s?E|E\.\s?K|K\.\s?E|Esp|Soc|Grup|Klub)", head)
    return m.group(1) if m else ""

def resolve(sig, p, n, role):
    """(group, town, far) for the officer on page P, line N: the nearest group heading above his line, and the nearest
    town heading; a town heading below the group's means a branch or a group whose name the OCR lost: «grupo en ‹town›».
    The U. E. A. delegate and the consul belong to the town, not to a group."""
    x = sig["idx"].get((p, n))
    if x is None: return "", "", True
    gs = [g for g in sig["groups"] if g[0] <= x]
    ts = [t for t in sig["towns"] if t[0] <= x]
    g, t = (gs[-1] if gs else None), (ts[-1] if ts else None)
    prev = gs[-2][0] if len(gs) > 1 else -1
    if role in ("delegito de U. E. A.", "konsulo", "konsula agento"):
        # (the second accuracy check, 2026-10-27: Mills under Reading, not Rhos; Gustafsson under Elizavetpol, not
        # Helsinki; the town heading the OCR missed, the one above taken): only a town heading a few lines above
        town = t[1] if t and x - t[0] <= 4 else ""
        return ("Universala Esperanto-Asocio" if town else ""), town, not town
    if not g or x - g[0] > 10: return (g[1] if g else ""), "", True
    if t and t[0] > g[0]: return "grupo", t[1], False
    # a town heading far above the group's line is another town's, its own heading lost (Gustafsson of «La Polusstelo»,
    # Helsinki, took Bjelostok): six lines at most
    town = g[2] or (t[1] if t and prev < t[0] <= g[0] and g[0] - t[0] <= 6 else "")
    return g[1], town, False

def officers(e):
    """The officers of a group: [(role, printed segment, pdf, line)], each segment from its mark to the next mark, a dash or
    the end; the committee's other members split at «;»."""
    text, where = "", []
    for p, n, t in e["body"]:
        t = t.strip()
        if not t: text += "\n"; where.append((len(text), p, n)); continue
        where.append((len(text), p, n))
        text = (text[:-1] + t) if text.endswith("-") and t[:1].islower() else (text + (" " if text and not text.endswith("\n") else "") + t)
    def at(i):
        w = [x for x in where if x[0] <= i]
        return w[-1][1:] if w else (e["pdf"], e["line"])
    marks = [(m.start(), m.end(), ROLES[int(next(k for k, v in m.groupdict().items() if v is not None)[1:])][0]) for m in ROLE.finditer(text)]
    out, branch = [], ""
    for k, (s, en, role) in enumerate(marks):
        # A BRANCH NAMED INLINE (1904 PDF 16: «Grupetoj en London'o, filioj de E. Klubo : — FOREST-GATE. Pr., Motteau.
        # Sek., J. Beale, 74, Claremont road. — HAMPSTEAD. Sek., N.»; the accuracy check 2026-10-27, line 10): a «— CAPITALS.»
        # before a mark puts the officers after it in that branch, until the next
        bm = re.findall(r"—\s*([A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ'’ -]{3,}?)\s*[.,]", text[(marks[k - 1][1] if k else 0):s])
        if bm and not COUNTRY.search(bm[-1]): branch = bm[-1].strip().title()
        stop = marks[k + 1][0] if k + 1 < len(marks) else len(text)
        seg = text[en:stop]
        # the last officer of a group runs on into what follows: cut at a blank line, a country's heading in capitals
        # («GRANDA BRITUJO»), or past 140 characters at the last comma
        # … and at the next group's name («… Lucas- Leclin Charles, 11, r. du Change. kE. G. (S. F. P. E.)», 1908 PDF 129)
        seg = re.split(r"\s—|—\s|\n|\s(?=[A-ZĈĜĤĴŜŬ]{5,}\b)|\s(?=Grupanoj\b)|[\s,]\W{0,2}\w{0,2}\W?\s?(?=(?:G\.\s?E\.|E\.\s?G\.|E\.\s?K\.|K\.\s?E\.)[\s,])", seg)[0].strip(" .,;:|")
        if len(seg) > 140: seg = seg[:140].rsplit(",", 1)[0]
        p, n = at(s)
        # several holders of one office at «;» («Vicprez. : Delseriĉs, inspektoro …; Morel, ekskolegiestro», 1908 PDF 109)
        parts = [x.strip() for x in seg.split(";")]
        for x in parts:
            if not x: continue
            # THE ANCHOR FROM THE MARK'S OWN PLACE (2026-10-27: taken by searching the line for the mark's text, Cart's line
            # in 1908 PDF 107 quoted Nicollet's, the same «Vicprez. :» standing earlier on it); a committee member's from his name
            a0 = s if x is parts[0] else max(text.find(x, en), s)
            anc = " ".join(text[a0:].split()[:max(6, min(len(x.split()) + 2, 12))])
            out.append((role, x, p, n, anc, branch))
    return out

def split_name(seg):
    """(name, rest chunks): the name is the first comma chunk, with the next one if the first is a surname alone and the
    next only initials («Barakof, P. Iv., instruisto»); titles left out."""
    ch = [c.strip() for c in lead(seg.replace("\n", " ")).split(",")]
    name = TITLE.sub("", ch[0]).strip()
    rest = ch[1:]
    if rest and len(name.split()) == 1 and re.fullmatch(r"(?:[A-ZÀ-Ž][a-z]{0,2}\.\s*-?){1,3}", rest[0]):
        name = name + ", " + rest[0]; rest = rest[1:]
    # a house number run on to the name with no comma («Edouard Steckel 186, r. Michel-Bizot»)
    m = re.match(r"(.*?[A-Za-zÀ-ž.)])\s+(\d+\w?)$", name)
    if m: name = m.group(1); rest = [m.group(2)] + rest
    return name, [r for r in rest if r]

def clean_name(name):
    """The name as the fact says it: the OCR's junk tokens left out («P"9 0. Grady» → «Grady», «1V. H. Hobson» → «H. Hobson»)."""
    ws = [w for w in name.split() if not re.search(r"[\"”»°?\d!|€$]|^['’]|['’]$", w)]
    s = " ".join(ws).lstrip(" ,.;:(").rstrip(" ,;:(")
    # a last full stop goes, unless it ends an initial: «Evstifejev, N. P.» kept «P.», not «N. P Evstifejev» (the dowse runbook's
    # build debt, done 2026-12-08, Miles); an initial is one capital, or up to three letters after a comma («Dupont, Ch.»)
    last = re.search(r"(?:^|[\s,])([A-ZÀ-Ž][a-zà-ž]{0,2})\.$", s)
    if s.endswith(".") and not (last and (len(last.group(1)) == 1 or "," in s)): s = s.rstrip(".").rstrip(" ,;:(")
    # the surname first, with a comma («Geddes, H. R», «Barakof, P. Iv.»): in the usual order
    m = re.fullmatch(r"([^,]+),\s*((?:[A-ZÀ-Ž][a-z]{0,2}\.?\s*)+)", s)
    return f"{m.group(2).strip()} {m.group(1).strip()}" if m else s

PARTICLES = {"de", "van", "von", "le", "la", "del", "du", "der", "den", "ten", "ter", "di", "da", "des", "dos"}

# never a surname of three letters («Joh», «Dro»): Miles's limit on the second mend below, 2026-12-25 20:27
ABBR = {"adv", "aug", "chr", "doc", "dro", "drs", "esp", "ĝen", "ing", "joh", "jos", "rev", "sro"}

def surname_tokens(name):
    """The words of a printed name that may be the surname: those in capitals («Gabriel CHAVET»); else the first of
    «SURNAME (Forename)» and «Surname, A. B.»; else the last, with a particle before it («J. de Haan»). The forename is
    never matched: «Gabriel» joined Chavet to GARIEL (2026-10-27, the first run).
    Two mends (Garak, 2026-12-25, on Miles's and Ezri's word; dowse/MATCHES-LOST-2026-12-25.md): (1) «C.-H. Maxwell» gave
    «C.-H» for a surname in capitals; (2) «G. Lee» gave nothing, a surname of three letters taken for an abbreviation:
    where nothing else can be the surname it is the last word, with no full stop after it, not in brackets, not in ABBR."""
    name = re.sub(r"(?<=\b[A-ZÀ-ŽĈĜĤĴŜŬ])\.-\s?(?=[A-ZÀ-ŽĈĜĤĴŜŬ])", ". ", name)          # (1)
    raw = [t for t in re.sub(r"[(),]", " ", name).split() if t.strip(".,;:()")]
    toks = [t.strip(".,;:()") for t in raw]
    caps = [t for t in toks if len(t) >= 3 and t.isupper()]
    if caps: return caps
    if "(" in name or "," in name: return toks[:1]
    words = [t for t in toks if not re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]{0,2}\.?|[A-ZÀ-Ž]{1,2}", t)]
    if (not [t for t in words if t.lower() not in PARTICLES] and len(toks) > 1 and not raw[-1].endswith(".")
            and re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-žĉĝĥĵŝŭ]{2}", toks[-1]) and toks[-1].lower() not in ABBR):   # (2)
        return toks[-2:] if toks[-2].lower() in PARTICLES else toks[-1:]
    if not words: return []
    out = words[-1:]
    if len(words) > 1 and words[-2].lower() in PARTICLES: out = words[-2:]
    return out

_PROF = {}
_OWN = {}   # each profile without the joined volume's own tool lines (borne_out), by (label, SELF_KEY)
CTX = ""   # the text of the entry being joined, its address in it (entry_text(), or the extractor's own)
WHY = {}   # (person, printed name, town): why the town, though found, does not join them
SELF_KEY = None   # the locator key of the volume being joined, set by each extractor (borne_out)
# THE SOURCE'S OWN LINES LEFT OUT (2026-12-15, cupel 32's rerun after its first harvest): a join is borne out by what the
# profile knew before this source, never by this source's own earlier run, or a rerun meets its own lines as a second
# person («J. HOWARD PEARSON» in Cicero held «du personoj» against the line the first run wrote). A caller sets SELF to a
# pattern of its items' keys before the first profile() call
SELF = None

def profile(label):
    if label not in _PROF:
        p = os.path.join(PROFILES, label + ".md")
        if not os.path.exists(p): _PROF[label] = None
        else:
            t = open(p, encoding="utf-8").read()
            if SELF: t = "\n".join(l for l in t.split("\n") if not SELF.search(l))
            # THE NAME AS ITS LINES WRITE IT, the commonest «$$$ NAME $$$ (qualifier)» of the profile; not the page's
            # heading, which for some is a description («EDUARD KÜHNL (PRAGUE; REDAKTORO OF ČASOPIS …)», the sample 2026-10-27)
            heads = collections.Counter(m.group(1).strip() + (f" $$$ ({m.group(2)})" if m.group(2) else "")
                                        for m in re.finditer(r"^- \$\$\$ (.+?) \$\$\$(?: \(([^)]{1,60})\))?", t, re.M))
            hp = heads.most_common(1)[0][0] if heads else label.upper()
            if "$$$" not in hp: hp += " $$$"
            _PROF[label] = (hp.replace(" $$$ (", " (").replace(" $$$", ""), t, hp)
    return _PROF[label]

TOWNART = {"le", "la", "les", "l", "el", "il", "lo", "los", "las", "de", "du", "des", "den", "der", "het", "s", "san", "santa",
           "santo", "são", "sao", "saint", "sainte", "st", "ste", "sankt", "bad", "new", "rio", "port", "fort", "mount", "nova", "novo",
           "nowy", "nowa", "nowe", "stary", "stara", "stare"}

# THE TOWN BY THE GAZETTEER (the runbook D4c's debt (i); the editor 2026-11-20 12:2x: he approved doing the gazetteer’s accuracy sample first and then the joining half). The plain test above bears a join out only where the printed town's longest word stands in the profile
# as printed, so «Varsovio» never met a profile's «Warszawa», «Varsovie», «Warschau». Where it fails, the printed town is
# resolved by tools/gazetteer.py (no country: eo.wikipedia's one main article, else nothing; a town, never a region), and any
# of the article's forms (its title, the bold forms of its lead, its national names, the redirects to it; four letters or
# more, never the OCR-loosened keys) found in the profile, both folded, bears the join out: «la urbo X, kiun la profilo
# skribas «F»». ON since round 7, 2026-11-20 13:2x (the editor, after three measures with and without on the unpacked
# sources, every new bearing read; scratch gaz_measure.sh); DE_GAZ=0 turns it off for a comparison; DE_GAZ_LOG=<file>
# appends each such bearing, one a line: label, printed town, article, form.
_GZ = {}
def _gz():
    if "ix" not in _GZ:
        import importlib.util
        s = importlib.util.spec_from_file_location("gazetteer", os.path.join(ROOT, "tools", "gazetteer.py"))
        gz = importlib.util.module_from_spec(s); s.loader.exec_module(gz)
        inv = collections.defaultdict(dict)
        orig = gz.Index.add
        def add(self, form, title, strength):   # the forms as given, before norm's keys and loose()'s: for the inverse
            orig(self, form, title, strength)
            k = gz.norm(form)
            if len(k.replace(" ", "")) >= 4: inv[title].setdefault(k, form)
        gz.Index.add = add
        _GZ.update(gz=gz, ix=gz.Index(), inv=inv, folded={}, res={})
    return _GZ

def _ck(s):
    """Accents off, the case kept, punctuation a space: «Warszawa» and «WARSZAWA» differ, «Varsovie» and «Varsovié» do not."""
    import unicodedata
    s = s.replace("ß", "ss").replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("Ø", "O")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Za-z0-9]+", " ", s).strip()

def free_forms(label, town):
    """THE TOWN'S OTHER SPELLINGS ON THE PROFILE'S INDEPENDENT LINES (Ezri, 2026-12-20 18:29): the town as printed may stand only in lines the
    tools wrote («Nagazaki»), the independent ones giving «Nagasaki», which the gazetteer was then never asked for; and a name no gazetteer
    knows is another spelling of a town of those lines where only such letters differ as stand for each other («Barco de Baldeorras», Valdeorras)"""
    key = (label, SELF_KEY, town)
    if key in _FORMS: return _FORMS[key]
    import forename_evidence as FE
    ls = [l for l in _free(label) if l]; t = "\n".join(ls); out = []
    b = gaz_borne(label, town, t, ("free", label))
    if b: out.append(b.split("«")[-1].rstrip("»"))
    w = FE.fold(max(re.findall(r"[^\W\d_]+", town), key=len, default=""))   # its longest word
    if not b and len(w) >= 8 and not _gz()["res"].get(re.sub(r"\([^()]*\)", " ", town).strip(" ,.;:")) and not _gz()["ix"].resolve(w)[0]:
        like = lambda s: s.lower().translate(str.maketrans("vzcyw", "bskib"))   # b and v, s and z, c and k, i and y: never any one letter (Wallington is no Wellington)
        near = {x for x in re.findall(r"(?<![A-Za-z])[A-Z][a-z]{6,}", FE.fold(t)) if x.lower() != w.lower() and like(x) == like(w)}
        if len(near) == 1: out.append(next(iter(near)))
    _FORMS[key] = out
    return out
_FORMS = {}

def gaz_borne(label, town, t, key=None):
    if os.environ.get("DE_GAZ") == "0" or not town or len(re.sub(r"\W", "", town)) < 4: return ""
    G_ = _gz(); gz, ix = G_["gz"], G_["ix"]
    plain = re.sub(r"\([^()]*\)", " ", town).strip(" ,.;:")
    if plain not in G_["res"]:
        tt, _w = ix.resolve(plain)
        G_["res"][plain] = tt if tt and ix.places[tt].get("town") else None
    tt = G_["res"][plain]
    if not tt: return ""
    key = key or (label, SELF_KEY)
    if key not in G_["folded"]:   # one profile at a time, as profile() is read; its independent lines apart
        for k_ in [k_ for k_ in G_["folded"] if (k_[0] == "free") == (key[0] == "free")]: del G_["folded"][k_]
        G_["folded"][key] = " " + _ck(t) + " "
    ft = G_["folded"][key]
    for k, form in sorted(G_["inv"].get(tt, {}).items(), key=lambda kv: -len(kv[0])):
        # THE GUARDS (the measure of 2026-11-20 12:4x, its 301 bearings read by town and form): a form of letters only (the
        # dump's «{{lang» bore Szeged and Berlino out); a form that names this article alone in eo.wikipedia («Constantine»,
        # a village of Vully-les-Lacs and Algeria's city; «Mühlhausen»); and found with its capitals, accents off, not as a
        # common word («Bono», Beaune's Esperanto name, found in «bono»)
        if not re.fullmatch(r"[^\W\d_][^\W\d_ '’.-]*(?:[ '’.-]+[^\W\d_]+)*", form): continue
        if set(ix.by.get(k, {})) != {tt} and not (key[0] == "free" and gz.norm(tt) == k): continue
        # and a strong tie on one side at least (the second measure: «Montmagny» → Vully-les-Lacs, a Swiss commune listing
        # its villages, borne out by «Constantine», Algeria's city in the profile; both forms only national-name ties):
        # the printed town or the form found is the article's title, a redirect its text shows, or a bold form of its lead
        if max(ix.by.get(gz.norm(plain), {}).get(tt, 0), ix.by[k][tt]) < 2: continue
        if f" {_ck(form)} " in ft:
            lg = os.environ.get("DE_GAZ_LOG")
            if lg:
                with open(lg, "a", encoding="utf-8") as fh: fh.write(f"{label}\t{town}\t{tt}\t{form}\n")
            return f"la urbo {plain}, kiun la profilo skribas «{form}»"
    return ""

_EV = {}
def town_stands(label, name, town, form=""):
    """May the town alone join this printed name to this profile? THE SHARED TEST of tools/forename_evidence.py (Ezri's ruling,
    2026-12-20, the dress runbook: «The town alone never overrides an initial»; found on G. Lundgren of Hedemora, joined to J.
    Lundgren): until then the town answered first and the printed initial was never looked at. A refusal leaves the entry held.
    DE_TOWNTEST=0 turns it off (to compare a run before and after); DE_TOWNTEST_LOG=path writes each refusal."""
    if os.environ.get("DE_TOWNTEST") == "0": return True
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import forename_evidence as FE
    head, text = profile(label)[:2]
    head = re.sub(r"\s*\(.*", "", head)   # the qualifier in its bracket is no surname
    tn = re.sub(r"\([^()]*\)", " ", TOWN_ or town).strip(" ,.;:")
    key = (label, "|".join(dict.fromkeys(x for x in (re.sub(r"\([^()]*\)", " ", town).strip(" ,.;:"), form, *free_forms(label, tn)) if x)), SELF_KEY)
    if key not in _EV:
        ls = (l for l in text.split("\n") if not (SELF_KEY and "en la profilo⟧" in l and f"{SELF_KEY}, " in l))   # never this volume's own tool lines
        c, per = FE.scan(ls, head, (key[1],)); _EV[key] = (c, per[key[1]] if key[1] in per else collections.Counter())
    do, why = FE.verdict(head, name, *_EV[key], town=key[1], source=SELF_KEY or "", entry=CTX)
    if do != "keep" and ENTRYOF and why not in NOT_THESE and not why.startswith(("PARTICLE", "DOUBLE")):
        o = same_office(label, name, town, form, _EV[key][1])
        if o: OFFICED[(label, name)] = f", kaj la sama {o}"; return True
    if do != "keep": WHY[(label, name)] = why
    lg = os.environ.get("DE_TOWNTEST_LOG")
    if do != "keep" and lg:
        with open(lg, "a", encoding="utf-8") as fh: fh.write(f"{do}\t{why}\t{SELF_KEY}\t{label}\t{name}\t{town}\n")
    return do == "keep"

_FREE, _INI = {}, {}
def _free(label):
    """a profile's independent lines, their bodies: none a directory tool wrote, none joined by a town, none of «alia persono»"""
    if label not in _FREE:
        pr = profile(label)
        _FREE[label] = [re.sub(r"⟦[^⟧]*⟧|⟵.*|^- \$\$\$.*?\$\$\$(?: \([^)]*\))?", " ", l) for l in (pr[1].split("\n") if pr else [])
                        if l.startswith("- $$$") and "en la profilo⟧" not in l and "laŭ la urbo" not in l and "alia persono" not in l]
    return _FREE[label]

def other_than_bracket(label, name, town):
    """Why a printed name is not the person's whose heading has a forename in its bracket, ZAMENHOF (KLARA), or ''. Ezri's rule,
    2026-12-20 16:29 (the dress runbook): no entry with a different forename or initial; known forms, the OCR's slips, and initials or
    a second forename his own independent lines print are not different. Initials alone do not join him where the plain surname's
    profile prints them at least three times as often, on independent lines, unless such a line of his gives the same town.
    (Found on L. L. Zamenhof, honorary president of 35 groups: his family's profiles print his initials in their text.)"""
    import forename_evidence as FE
    m = re.search(r"\(([^()]+)\)\s*$", profile(label)[0])
    q = [FE.fold(w) for w in re.findall(r"[^\W\d_]+", m.group(1)) if len(w) > 2 and FE.fold(w).lower() in FE._BY] if m else []
    if not q: return ""
    sur = re.sub(r"\s*\(.*", "", profile(label)[0]); hs = FE.head_tokens(sur)
    fn = FE.forenames(name, hs)
    if not isinstance(fn, list) or not fn: return ""
    his = lambda f: any(FE.match(f, w) in ("same", "form") or (len(f) > 4 and FE.slip(f, w)) for w in q)
    ini = all(len(f) <= 2 for f in fn)
    pat = r"(?<![A-Za-z.])(?<![A-Z]\.\s)" + r"\.?[\s-]*".join(map(re.escape, fn)) + r"\.?[\s-]+" + re.escape(FE.fold(sur)) + r"(?![A-Za-z])"
    def n(l, where=""):
        k = (l, pat, where)
        if k not in _INI: _INI[k] = sum(len(re.findall(pat, b, re.I)) for b in map(FE.fold, _free(l)) if not where or re.search(r"(?<!\w)" + re.escape(FE.fold(where)) + r"(?!\w)", b, re.I))
        return _INI[k]
    if not any(map(his, fn)) and not n(label): return "ALIA ANTAŬNOMO"
    if not ini: return "" if any(len(f) > 2 and his(f) for f in fn) or n(label) else "ALIA ANTAŬNOMO"
    if town and his(fn[0]) and n(label, town): return ""
    base = re.sub(r"[^a-z0-9]+", "-", FE.fold(sur).lower()).strip("-")
    return "LA INICIALOJ DE LA SENKRAMPA" if base != label and profile(base) and n(base) >= 3 * max(1, n(label)) else ""

TOWN_ = ""   # the town whole as printed, for free_forms(); town_stands() gets its longest word alone
def borne_out(label, name, surname_tok, town):
    global TOWN_
    town = LANDA.sub("", town or "")
    TOWN_ = town
    return borne_out_(label, name, surname_tok, town)
LANDA = re.compile(r"^\s*(?:Franca|Brita|Usona|Sveda|Itala|Pola|Hungara|Belga|Svisa|Hispana|Japana|Germana|Nederlanda|Aŭstra|Dana|Norvega|Portugala|Rumana|Bulgara|Ĉeĥoslovaka|Jugoslava|Finna|Estona|Latva|Litova|Greka)\s+(?=[A-ZÀ-ŽĈĜĤĴŜŬ])"
                   r"(?!(?:Kolumbi|Gujan|Gvian|Hind|Kongo|Okcident|Orient|Afrik|Somali|Marok|Indo|Hondur|Nov|Insul))")

def borne_out_(label, name, surname_tok, town):
    """How the profile bears the identification out: «la urbo X», «la inicialoj …», «la persona nomo …», or ''."""
    pr = profile(label)
    if not pr: return ""
    # THE SURNAME FIRST, whatever would bear it out (Ezri's rules, 2026-12-20): «van den Hout» is no DEN, «H. J. Howard» no Howard
    # Hulme, though his initials stand in the profile; and a look's «alia» holds against the initials too
    if os.environ.get("DE_TOWNTEST") != "0":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import forename_evidence as FE
        h_ = re.sub(r"\s*\(.*", "", pr[0]); r_ = FE.ruling(h_, name)
        if r_ == "alia" or (not r_ and FE.surname_fits(h_, name)): return ""
        no = other_than_bracket(label, name, town) if not r_ and pr[0].endswith(")") else ""
        if no:
            lg = os.environ.get("DE_TOWNTEST_LOG")
            if lg:
                with open(lg, "a", encoding="utf-8") as fh: fh.write(f"hold\t{no}\t{SELF_KEY}\t{label}\t{name}\t{town}\n")
            return ""
    # NO SELF-CONFIRMATION (2026-11-01, the re-check of the changed lines; the editor chose «other volumes only»): the
    # profile is read without the lines a directory tool wrote («⟦identigo: …, laŭ … en la profilo⟧») from the volume
    # being joined (SELF_KEY, set by the extractor for each volume), so a wrong town written by one run no longer bears
    # the next run's joins out (PETIT «laŭ la urbo Lebrun», the Tutmonda 1904, «Lebrun» no town); another year's or
    # another book's lines, and a legilo's of the same volume, still do
    k = (label, SELF_KEY)
    if k not in _OWN:
        _OWN[k] = pr[1] if not SELF_KEY else "\n".join(l for l in pr[1].split("\n") if not ("en la profilo⟧" in l and f"{SELF_KEY}, " in l))
    t = _OWN[k]
    # the town's longest word, never its article («Le Havre» bore Drapier out by «Le», found in any profile; Ezri,
    # 2026-10-30, the sample of the members' run t)
    # (nor a bracket's region: Sandner «borne out» by «(Hungario)», the Entreprenoj's run g)
    tw = max((w for w in re.sub(r"\([^()]*\)", " ", town or "").split() if w.lower().strip("'’") not in TOWNART), key=len, default="")
    if len(tw) >= 4 and re.search(r"(?<!\w)" + re.escape(tw) + r"(?!\w)", t, re.I):
        return f"la urbo {tw}" if town_stands(label, name, tw) else ""
    before = name.split(surname_tok)[0] if surname_tok in name else ""
    if "," in name: before = name.split(",", 1)[1]
    ini = re.findall(r"\b([A-ZÀ-Ž])[a-z]{0,2}\.", before)
    if ini:
        pat = r"\b" + r"\.?\s*-?\s*".join(ini) + r"\.?\s*-?\s*" + re.escape(surname_tok)
        if re.search(pat, t, re.I): return "la inicialoj " + " ".join(i + "." for i in ini)
    import forename_evidence as FE
    ws_ = re.findall(r"\b([A-ZÀ-Ž][a-zà-ž]{2,})\b", before); ttl = [w for w in ws_ if FE.fold(w).lower() in FE.HON and FE.fold(w).lower() not in FE._BY]
    ws_ = [w for w in ws_ if w not in ttl]
    if ttl and not ws_: ws_ = [w for w in re.findall(r"\b([A-ZÀ-Ž]{3,})\b", before) if FE.fold(w).lower() not in FE.HON | FE.PART]
    for w in ws_:
        if w.lower() not in STOPW and re.search(r"\b" + re.escape(w) + r"\b.{0,30}" + re.escape(surname_tok), t, re.I | re.S):
            return f"la persona nomo {w}"
    # last, so that every bearing the tests above already give stays as it was: only joins nothing bore out are added
    b = gaz_borne(label, town, t)
    return b if not b or town_stands(label, name, town, b.split("«")[-1].rstrip("»")) else ""

# THE SURNAME IN THE TOWN WITHOUT A FORENAME (Ezri, 2026-12-20 17:58, the dress runbook; Victor Blake, president at Ventnor 1908, met by «D-ro
# Blake», president there 1907). The entry joins where the same office in the same group, or the same profession in the same town, stands on an
# independent line at most five years away and nothing disagrees: no other forename or initial of the surname in the town on an independent
# line, no other sex by title or form. A profession alone asks besides that no line or directory show a second bearer there (sole_bearer(),
# at the run's end, when every entry is known).
ENTRYOF = {}   # the entry being joined: role, group, year, its professions, its whole text; set by the groups' run
OFFICED = {}  # (person, printed name): «, kaj la sama ofico» or «, kaj la sama profesio»
NOT_THESE = ("RULED ALIA", "RULED NECERTA", "PARTICLE", "DOUBLE SURNAME", "FORENAME", "SILENT, INITIALS DISAGREE")
FEM = re.compile(r"(?<![A-Za-z])(?:[SF]-?ino|[SF]j?inoj|sinjorino|fraulino|miss|mrs|mlle|mme|frau|fraulein|frl|frk|sekretariino|\w+(?:ist|estr|prezidant|sekretari|kasist)ino)(?![A-Za-z])", re.I)
MASC = re.compile(r"(?<![A-Za-z])(?:S-?ro|sinjoro|mr|herr|hr|abato|pastro|kapitano|kolonelo|leutenanto)(?![A-Za-z])", re.I)

def _sex(s):
    f, m = bool(FEM.search(fold(s))), bool(MASC.search(fold(s)))
    return "f" if f and not m else "m" if m and not f else ""

def _roles(s):
    out = set()
    for x in re.split(r"\s+kaj\s+|\s*[/-]\s*", fold(s)):
        x = re.sub(r"\s+de\s+u\.?\s*e\.?\s*a\.?.*", "", x).strip(" .,"); x = re.sub(r"^(?:honora|generala)\s+(?=sekretari)", "", x)
        if x: out.add(re.sub(r"ino$", "o", x))
    return out

GENERIC = re.compile(r"^(?:esp(?:erant\w*)?|grup\w*|group|societ\w*|society|club|klub\w*|e|g|s|b|a|f|p|c|h|hisp|parte|de|en|la|el|of|the|and|kaj|for|por|loka|nova|lokaj?|e?lektit\w*|reelektit\w*|nomit\w*|komitat\w*|estrar\w*|cirkauajo|k)$")
def _group(s, town):
    """the words that tell one group from another: not the generic ones, nor the town's own name («Ventnora Grupo», «Rolla Grupo»)"""
    s = fold(s); tw = [w for w in re.findall(r"[a-z]+", fold(town)) if len(w) > 2]
    out = {w for w in re.findall(r"[a-z]+", re.sub(r"\([^)]*\)?", " ", s)) if not GENERIC.match(w) and not any(w == t or len(t) > 3 and w in (t + "a", t[:-1] + "a") for t in tw)}
    return out | ({"uea"} if re.search(r"u\.?\s?e\.?\s?a\b|universala esperanto", s) else set()) - {"universala", "asocio", "u"}

def _years(d):
    ys = [int(y) for y in re.findall(r"(?<!\d)(1[89]\d\d)(?!\d)", d)]
    return (min(ys), max(ys)) if ys else None

def same_office(label, name, town, form, per):
    """«ofico», «profesio» or «»: the conditions above, but for the second bearer of a profession alone"""
    import forename_evidence as FE
    if not ENTRYOF or any(isinstance(k, tuple) and k[0] == "" and FE.names(k[1]) for k in per): return ""   # another forename or initial of the surname there
    tws = [fold(re.sub(r"\([^()]*\)", " ", x)).strip(" ,.;:") for x in (town, form) if x]
    trx = re.compile("|".join(r"(?<![a-z])(?:" + re.escape(t) + (f"|{re.escape(t)}a|{re.escape(t[:-1])}a" if len(t) > 3 else "") + r")(?![a-z])" for t in tws if len(t) > 2) or r"(?!)")
    mine, sex, found = _roles(ENTRYOF["role"]), _sex(ENTRYOF["text"]), set()
    for l in FE.own_lines(profile(label)[1].split("\n")):
        if "en la profilo⟧" in l or SELF_KEY and f"{SELF_KEY}, " in l: continue   # never this volume's own lines, a legilo's joins included
        fld = re.sub(r"⟦[^⟧]*⟧|⟵.*", "", FE.HEAD.sub("", l)).split(" · ")
        if len(fld) < 5 or not trx.search(fold(" ; ".join(fld[1:4]))): continue
        ys = _years(fld[0]); y = ENTRYOF["year"]
        if not ys or max(ys[0] - y, y - ys[1], 0) > 5: continue
        facts = re.findall(r"(?:^\{|;\s*\+)(\w+): ([^;}]*)", fld[1].strip())
        its = _sex(" ".join(fld[2:4]) + " " + " ".join(v for _k, v in facts))
        same_sex = not (its == "f" and sex != "f" or sex == "f" and its == "m")
        for k, v in facts:
            r, _, g = v.partition(",")
            if k == "ofico" and trx.search(fold(v + " ; " + fld[2])) and _roles(r) & mine:
                a, b = _group(ENTRYOF["group"], town), _group(g, town)
                if (not a and not b) or a & b:
                    if not same_sex: return ""
                    found.add("ofico")
            elif k == "profesio" and trx.search(fold(fld[1] + " ; " + " ; ".join(fld[2:4]))):
                if {re.sub(r"ino$", "o", fold(x).strip(" .")) for x in ENTRYOF["occ"]} & {re.sub(r"ino$", "o", fold(r).strip(" ."))}:
                    if not same_sex: return ""
                    found.add("profesio")
    return "ofico" if "ofico" in found else "profesio" if found else ""

def sole_bearer(label, row, rows):
    """no line of the profile, a tool's included, and no entry of the directory shows a second bearer of the surname in the town"""
    import forename_evidence as FE
    y, town, name, rest = row[0], row[4], row[6], row[7]
    head = re.sub(r"\s*\(.*", "", profile(label)[0]); hs = FE.head_tokens(head); fn = FE.forenames(name, hs); sex = _sex(name + " " + row[5] + " " + rest)
    tw = fold(re.sub(r"\([^()]*\)", " ", town)).strip(" ,.;:")
    if not isinstance(fn, list): return False
    agree = lambda f: not f or not fn or any(FE.match(a, b) in ("same", "form") or FE.match(b, a) in ("same", "form") for a in fn for b in f)
    for l in profile(label)[1].split("\n"):
        if not l.startswith("- $$$") or "alia persono" in l or not re.search(r"(?<![a-z])" + re.escape(tw) + r"(?![a-z])", fold(re.sub(r"⟦[^⟧]*⟧|⟵.*", "", l))): continue
        _c, per = FE.scan([re.sub(r"⟦identigo[^⟧]*⟧", "", l)], head, (town,)); f = [k for k in per[town] if not isinstance(k, tuple) and FE.names(k)]
        fld = l.split(" · "); s = _sex(" ".join(fld[1:4]))
        if not agree(f) or s and sex != s and "f" in (s, sex): return False
    for r in rows:
        if r is row or fold(r[4]) != fold(town) or not any(FE.in_head(t, hs) for t in FE.toks(r[6])): continue
        f = FE.forenames(r[6], hs); s = _sex(r[6] + " " + r[5] + " " + r[7])
        if isinstance(f, list) and not agree(f) or s and sex != s and "f" in (s, sex): return False
    return True

def entry_text(item, p, name):
    """The page's text from the printed name on, three lines of it: where the entry's address stands. The neighbours' lines do no harm:
    an address counts only where the person's own profile has it in the same town."""
    if item not in _PG:
        try: _PG.clear(); _PG[item] = page_lines(item)   # one item at a time
        except OSError: _PG[item] = {}
    try: pg = [t for _n, t in _PG[item].get(int(p), [])]
    except (ValueError, TypeError): pg = []
    ws = [w for w in re.findall(r"[^\W\d_]{3,}", fold(name))]
    if not ws: return ""
    w = max(ws, key=len); out = []
    for i, l in enumerate(pg):
        j = fold(l).find(w)
        if j >= 0: out.append(" ".join([l[j:]] + pg[i + 1:i + 3]))
    return " ; ".join(out[:4])
_PG = {}

def shown_why(pp, name, b):
    """the cell of the review: what bears the person out, or «—», and why a town that was found did not join them"""
    return b or ("—" + (f" {WHY[(pp, name)]}" if (pp, name) in WHY else ""))

def headings(ok, tiers, name):
    """BETWEEN TWO HEADINGS (Ezri, 2026-12-20 17:12): a near form is no rival, nor stands in, where the print holds a heading exactly (De Haan
    beside de-haas; GUERSENT beside guersant; Villareal, refused, is no Villarreal); and where the print holds the longer heading whole,
    the longer one wins (Baggi de Araujo, Talens Rodriguez)."""
    import forename_evidence as FE
    flat = lambda s: re.findall(r"[^\W\d_]+", FE.fold(s).lower())   # «Damianı», «Sörensen», «Łaski» too
    # «BREMON y MASGRAU» holds BREMON-MASGRAU whole, «Beaudoin de Courtenay» BAUDOIN DE COURTENAY (one letter apart, six letters or more)
    flat2 = lambda s: [w for w in flat(s) if w not in ("y", "i", "e")]
    like = lambda x, y: x == y or min(len(x), len(y)) >= 6 and FE.lev1(x, y)
    pr = flat2(name); run = lambda a, b: any(all(map(like, a, b[i:i + len(a)])) for i in range(len(b) - len(a) + 1))
    ws = {pp: flat2(pp) for pp in tiers}
    whole = {pp for pp in tiers if ws[pp] and ws[pp] != ["ambiguous"] and tiers[pp] not in ("near", "confusion") and run(ws[pp], pr)}
    if whole: ok = [pp for pp in ok if tiers[pp] not in ("near", "confusion")]
    if len(ok) > 1: ok = [pp for pp in ok if not any(q != pp and q in whole and len(ws[q]) > len(ws[pp]) and run(ws[pp], ws[q]) for q in ok)]
    return ok

def exact_over_forms(ok, tier, word=None):
    """ONE EXACT NAME OVER ITS NEAR FORMS (Ezri 2026-11-15 10:1x; the editor): of the candidates
    borne out (ok), the one whose roster name is the printed surname itself, tier «exact», wins where every other borne out
    is only a near or confusion form of it. Those are other spellings the fuzzy search brought in, and a big town bears them
    out too: «Grabowski A., inĝeniero, Zorawia, 47» at Varsovio, held «du personoj» by grabowsky and sabowski (near, «la
    urbo Varsovio»), the Tutmonda 1907. Never over a borne-out part form (da-silva against silva, caetano-coutinho against
    coutinho: whether those are one person is the sinter's question), nor where two are exact. word: {person: the word
    as read}, where the caller's «exact» also covers a roster name of which the surname is one part; that one must be the
    word whole. Returns ok, or the one exact."""
    if len(ok) < 2: return ok
    whole = lambda pp: word is None or re.sub(r"[\W_]", "", fold(pp)) == re.sub(r"[\W_]", "", fold(word[pp]))
    ex = [pp for pp in ok if tier.get(pp) == "exact" and whole(pp)]
    if len(ex) == 1 and all(tier.get(pp) in ("near", "confusion") for pp in ok if pp != ex[0]): return ex
    return ok

def fold(s):
    """Lower case, the accents off («Bérard» → «berard»), ĉ ĝ ĥ ĵ ŝ ŭ kept as c g h j s u."""
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(ch))

def load_hits(path):
    """{(item, pdf): {normalised word as read: {person}}}, strong tiers only."""
    h = collections.defaultdict(lambda: collections.defaultdict(dict))
    with open(path, encoding="utf-8") as fh:
        rows = csv.reader((l for l in fh if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE)   # 2026-11-10: the roster bug
        hd = next(rows); ix = {k: i for i, k in enumerate(hd)}
        for r in rows:
            if len(r) < len(hd) or r[ix["tier"]] not in ("exact", "near", "confusion") or not r[ix["page"]].isdigit(): continue
            d = h[(r[ix["item"]], int(r[ix["page"]]))][norm(r[ix["as_read"]])]
            if d.get(r[ix["person"]]) != "exact": d[r[ix["person"]]] = r[ix["tier"]]
    return h

def anchor(pages, p, n, mark, seg):
    """Six words or more from the page, from the officer's mark on: the line's own words, then the next lines'."""
    ls = [t for m, t in pages[p] if m >= n]
    txt = " ".join(ls)
    i = txt.find(mark)
    ws = (txt[i:] if i >= 0 else txt).split()
    seg_w = len(seg.split())
    return " ".join(ws[:max(6, min(seg_w + 2, 12))])

# THE COMMITTEES (1910 only, PDF 11–17; the inspection 2026-10-27: no other volume prints them): the Akademio's officers
# and members, the Lingva Komitato's members by language («Nomaro de ĉiuj anoj la 1ᵃ de Januaro 1910»), the Konstanta
# Komitato de la Kongresoj; one member a line, «SURNAME (Forename), address (Country)»
COMM = {1910: (11, 17)}
SECTIONS = [(re.compile(r"Anoj de la Esperantista Akademio"), "Esperantista Akademio", "akademiano", ""),
            (re.compile(r"AKADEMIANOJ"), "Esperantista Akademio", "", ""),
            (re.compile(r"LINGVA KOMITATANOJ"), "Lingva Komitato", "komitatano", "1910-01-01"),
            (re.compile(r"KONSTANTA KOMITATO DE LA KONGRESOJ"), "Konstanta Komitato de la Kongresoj", "", ""),
            (re.compile(r"Anoj por la (\w+)\.? Kongreso"), "Konstanta Komitato de la Kongresoj", "ano por la {0} Kongreso", "")]
OFFICE = re.compile(r"^\W{0,4}(Honora Prezidanto|Prezidanto|Vicprezidantoj?|Ĝenerala Sekretario|Sekretario-Adjunkto por \w+|"
                    r"Gramatiko|Komuna Vortaro|Teknika Vortaro|Internaj aferoj)\s*:\s*(.*)$")
COMMISSION = {"Gramatiko": "gramatiko", "Komuna Vortaro": "la komuna vortaro", "Teknika Vortaro": "la teknika vortaro", "Internaj aferoj": "la internaj aferoj"}
LISTED = re.compile(r"^\W{0,4}(?P<name>[^,;:]{2,60}?)\s*[,.]\s*(?P<addr>.+)$")
COMMSTOP = re.compile(r"Regularo de la Kongresoj")

def committees(pages, y):
    """The committee members: [{pdf, line, grp, role, seg, town, date}]."""
    if y not in COMM: return []
    a, b = COMM[y]
    out, grp, role, date, sub, pending = [], "", "", "", "", None
    for p in range(a, b + 1):
        for n, t in pages.get(p, []):
            s = lead(t.strip())
            if COMMSTOP.search(s): return out
            sec = next(((r, g, ro, d, r.search(s)) for r, g, ro, d in SECTIONS if r.search(s)), None)
            if sec:
                grp, role, date, sub, pending = sec[1], sec[2].format(*sec[4].groups()), sec[3], "", None
                continue
            m = re.match(r"^\W{0,3}([A-ZÀ-Ž][a-zà-ž]+)\s+lingvo\s*[.,]?", s)
            if m and grp == "Lingva Komitato": sub = f" ({m.group(1).lower()} lingvo)"; continue
            m = OFFICE.match(s)
            if m:
                r = m.group(1)
                r = (f"direktoro de la komisiono pri {COMMISSION[r]}" if r in COMMISSION else
                     "vicprezidanto" if r.startswith("Vicprez") else r.lower().replace("ameriko", "Ameriko"))
                rest = m.group(2).strip(" ;:,|")
                if len(rest) < 4: pending = r; continue
                for x in rest.split(";"):
                    if x.strip(): out.append({"pdf": p, "line": n, "grp": grp, "role": r, "seg": x.strip(), "date": date})
                pending = None; continue
            if pending:
                for x in s.split(";"):
                    if x.strip(" |"): out.append({"pdf": p, "line": n, "grp": grp, "role": pending, "seg": x.strip(" |"), "date": date})
                pending = None; continue
            m = LISTED.match(s)
            if m and role and (re.search(r"[A-ZÀ-Ž]{3}", m.group("name")) or "(" in m.group("name")) and len(m.group("name").split()) <= 6:
                out.append({"pdf": p, "line": n, "grp": grp + sub, "role": role, "seg": s.strip(" |;"), "date": date})
    return out

REGIONS = {"mass", "maine", "surrey", "alaska", "sussex", "sussez", "kent", "lancashire", "yorkshire", "essex", "moravio",
           "bohemujo", "n. y", "ill", "ohio", "cal", "pa"}

def lead(s):
    """A line with the margin's OCR junk taken off its front («0 Honora Prezidanto», «ki Prezidanto», «5 BUTLER», «[A Alfonso»)."""
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"^(?:[^\w\s(]+|\(+(?=\S{1,2}\s)|\d+(?=\s)|[a-zĉĝĥĵŝŭ]{1,2}\d*(?=\s)|[A-Z](?=\s+[A-ZÀ-Ž][a-zà-ž]))\s*", "", s)
    return s

def town_of(addr):
    """The town of an address: its last comma chunk, the country in brackets dropped («Montreal (Kanado)» → Montreal), a
    county or state passed over («Bath Rd. Gamberley, Surrey» → Gamberley), a postal district left off («London N. W»)."""
    ch = [re.sub(r"\(.*", "", c).strip(" .;|:»ĵ") for c in addr.split(",")]
    ch = [c for c in ch if c]
    while len(ch) > 1 and ch[-1].lower().strip(". ") in REGIONS: ch.pop()
    if not ch: return ""
    t = re.sub(r"(?:\s+[NSEW]\.?(?:\s*[NSEW]\.?)?|\s+[A-Z]{1,2})$", "", ch[-1]).strip(" .")
    t = re.split(r"\.\s+(?=[A-ZÀ-Ž])", t)[-1]
    return t if re.match(r"[A-ZÀ-Ž][\wÀ-ž'’ .-]{2,40}$", t) and not re.search(r"\d", t) and t.lower() not in REGIONS else ""

def esp_group(g):
    # the OCR's junk before the abbreviation («Hu xxE.G», «Tu E. G», «IGI E. G.», 1909–1910)
    g = re.sub(r"^\W+", "", g)
    g = re.sub(r"^.{0,6}?(?=(?:G\.\s*E\.|E\.\s*G\.?)(?:\s|$|,))", "", g)
    return re.sub(r"^(?:G\.\s*E\.|E\.\s*G\.|G\s*-\s*E\.)\s*", lambda m: "Grupo Esperantista " if m.group(0).startswith("G") else "Esperanta Grupo ", g).strip(" ,.")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["jarlibro-societies"]); ap.add_argument("--hits", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--years", default=",".join(map(str, PARTS))); ap.add_argument("--write", action="store_true")
    ap.add_argument("--show", type=int, help="print the groups and officers parsed on this PDF page of the first year, and stop")
    ap.add_argument("--near-input", action="store_true", help="from societies-TAG.tsv, write near-input-TAG.md: each held near-form join with its page lines and the profile's lines on that surname, for one legilo (2026-10-27, the editor)")
    a = ap.parse_args()
    if a.near_input:
        out = os.path.join(D, f"near-input-{a.tag}.md")
        if os.path.exists(out): sys.exit(f"refusing to overwrite {out}")
        rows = [r for r in csv.reader(open(os.path.join(D, f"societies-{a.tag}.tsv"), encoding="utf-8"), delimiter="\t")][1:]
        rows = [r for r in rows if r[9] == "held: near formo"]
        cache, parts = {}, []
        for k, r in enumerate(rows, 1):
            y, p, n = int(r[0]), int(r[1]), int(r[2])
            if y not in cache: cache[y] = page_lines(ITEM.format(y=y))
            ctx = [t.strip() for m, t in cache[y].get(p, []) if n - 1 <= m <= n + 2 and t.strip()]
            cand = re.match(r"([^ ]+) \(near", r[8]).group(1) if re.match(r"([^ ]+) \(near", r[8]) else r[8].split(" (")[0]
            pr = profile(cand)
            plines = []
            if pr:
                for l in pr[1].split("\n"):
                    if l.startswith("- $$$"): plines.append(re.sub(r"\s+⟵.*", "", l)[:240])
                    if len(plines) >= 5: break
            parts.append(f"### {k}. {y}, PDF {p}, l. {n} · {r[5]} · {r[3]} ({r[4] or '?'})\n\n- presita nomo: «{r[6]}»; la resto: «{r[7]}»\n- la paĝo:\n"
                         + "".join(f"  > {c}\n" for c in ctx)
                         + f"- kandidato: **{pr[0] if pr else cand}** (profilo `profiles/{cand}.md`), ĝiaj unuaj linioj:\n"
                         + "".join(f"  - {l}\n" for l in plines) + "\n")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(f"# La proksimaj formoj de la Jarlibro ({a.tag}): {len(rows)} identigoj por juĝi\n\n`[GENERATED by tools/directory-extract.py --near-input. Do not hand-edit — re-run it.]`\n\n" + "".join(parts))
        print(f"{len(rows)} near-form joins → {os.path.relpath(out, ROOT)}")
        return
    if a.show:
        y = int(a.years.split(",")[0])
        for e in entries(page_lines(ITEM.format(y=y)), PARTS[y], y >= 1908):
            if e["pdf"] != a.show: continue
            print(f"## {esp_group(e['group'])} · town «{e['town']}» · l. {e['line']}")
            for role, seg, p, n, mark, branch in officers(e): print(f"   {role}{' (' + branch + ')' if branch else ''}: {split_name(seg)} [{mark}]")
        for c in committees(page_lines(ITEM.format(y=y)), y):
            if c["pdf"] == a.show: print(f"   {c['role']}, {c['grp']} {c['date']}: {split_name(c['seg'])} · town «{town_of(', '.join(split_name(c['seg'])[1]))}»")
        return
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-societies.md"), ("tsv", f"societies-{a.tag}.tsv"), ("rev", f"SOCIETIES-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = load_hits(a.hits)
    # THE NEAR FORMS' RULINGS (2026-10-27, the editor; three legiloj over near-input-TAG.md): «sama» lands the join,
    # its identification by the legilo's reason; «alia» and «necerta» stay held. Keyed by year, page, line and the printed
    # name, so a rerun's new order cannot misplace them
    near = {}
    # every tag's rulings, a later tag's over an earlier's (2026-10-31: a rerun under its own tag, 2026-10-31m, had lost
    # the 2026-10-27 rulings, Lladó and Höveler held again as near forms)
    for ni in sorted(glob.glob(os.path.join(D, "near-input-*.md"))):
        tg = os.path.basename(ni)[len("near-input-"):-3]
        heads = {int(m.group(1)): (int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5))
                 for m in re.finditer(r"^### (\d+)\. (\d{4}), PDF (\d+), l\. (\d+) · .*\n\n- presita nomo: «(.*)»; la resto", open(ni, encoding="utf-8").read(), re.M)}
        for rp in sorted(glob.glob(os.path.join(D, f"near-return-{tg}-*.md"))):
            for m in re.finditer(r"^(\d+) · (sama|alia|necerta) · .*? · (.*)$", open(rp, encoding="utf-8").read(), re.M):
                # keyed by year, page and printed name, not line: a recupel shifts the lines (the gutter cut, 2026-10-27 14:5x)
                if int(m.group(1)) in heads:
                    y_, p_, n_, nm_ = heads[int(m.group(1))]
                    near[(y_, p_, nm_)] = (m.group(2), re.sub(r"[·⟦⟧{}]", "", m.group(3)).strip(), m.group(0).split(" · ")[2].split("→")[-1].strip())   # the person the legilo named
    # EZRI'S HAND RULINGS ON THE GROUPS (EZRI-RULINGS-*.tsv): one printed name, its years and its town, to one heading; «necerta» stays held
    import difflib, forename_evidence as FE
    hand, used = [], set()
    for hp_ in sorted(glob.glob(os.path.join(D, "EZRI-RULINGS-*.tsv"))):
        for r_ in csv.DictReader((l for l in open(hp_, encoding="utf-8") if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE):
            for nm_ in r_["printed"].split(";"): hand.append((set(re.findall(r"\d{4}", r_["years"])), FE.name_key(nm_), fold(r_["town"]), r_["heading to join"].strip(), r_["ruling"].strip(), nm_.strip()))
    stem = lambda h: {"fischer": "heinrich-fischer-galati"}.get(h_ := re.sub(r"[^a-z0-9]+", "-", fold(h)).strip("-"), h_)   # the only FISCHER ruled on is Heinrich of Galați (Ezri, 18:29)
    flat_ = lambda s: " ".join(re.findall(r"[a-z]+", FE.fold(s).lower()))
    def by_hand(y, name, town, rest=""):
        k, t, best = FE.name_key(name), fold(town or ""), None
        tail = flat_(re.split(r"\s:\s", name)[-1])   # «Ka$.-Sek. : D” Hanauer», «Ku- : dolf Richter»: what follows the colon
        for i, (ys, nk, tw, hd, ru, nm) in enumerate(hand):
            if str(y) not in ys: continue
            if len(nk.split()) > 1 and k == nk and len(max(nk.split(), key=len)) > 3:   # forename and surname as ruled, in the year ruled, under whatever heading; of two such, the town's, then the later
                same = [(bool(t and w[2]) and (fold(t) == w[2] or any(a == b for a in re.findall(r"[a-z]{3,}", t) for b in re.findall(r"[a-z]{3,}", w[2]))), j) for j, w in enumerate(hand) if str(y) in w[0] and w[1] == nk]
                j = max(same)[1]; used.update(j_ for _n, j_ in same); return hand[j][3], hand[j][4]
            there = tw and any(a[:5] == b[:5] for a in re.findall(r"[a-z]{5,}", fold(rest) + " " + t) for b in re.findall(r"[a-z]{5,}", tw))
            full = flat_(nm)
            if there and " : " in name and tail.split()[-1:] == full.split()[-1:] and difflib.SequenceMatcher(None, tail, full).ratio() >= 0.75: used.add(i); return hd, ru
        for i, (ys, nk, tw, hd, ru, _n) in enumerate(hand):
            if str(y) not in ys: continue
            s = difflib.SequenceMatcher(None, k, nk).ratio()
            near_t = not t or not tw or any(a[:5] == b[:5] for a in re.findall(r"[a-z]{4,}", t) for b in re.findall(r"[a-z]{4,}", tw)) or difflib.SequenceMatcher(None, t, tw).ratio() > 0.6
            if s == 1 and near_t or s >= 0.84 and near_t and t and k.split() and nk.split():
                if best is None or s > best[0]: best = (s, i, hd, ru)
        if best: used.add(best[1])
        return best[2:] if best else None
    rows, lines, cnt = [], [], collections.Counter()
    global SELF_KEY
    for y in map(int, a.years.split(",")):
        item, key = ITEM.format(y=y), KEY.format(y=y)
        # this volume's own society lines bear none of its joins out, as in the other extractors (the dowse runbook's build
        # debt, «not yet by directory-extract.py jarlibro-societies itself»; done 2026-12-08, Miles)
        SELF_KEY = key
        pages = page_lines(item)
        recs = []   # (pdf, line, the body, its town, role, segment, the mark, date)
        for e in entries(pages, PARTS[y], y >= 1908):
            cnt["groups"] += 1
            grp = esp_group(e["group"])
            grp = grp if grp.startswith("The ") else "la " + grp
            for role, seg, p, n, mark, branch in officers(e):
                # his own group and town, by the nearest headings above his line; far from any group heading (a group
                # whose «fondita» the OCR lost: 1907 PDF 320, Schneeberger of Laufen under the Upsala club): held
                g, town, far = resolve(e["sig"], p, n, role)
                if branch and not g.startswith("Universala"): g, town = "grupo", branch
                if ROLE.search(g): g = ""
                if g == "Universala Esperanto-Asocio": role = "delegito" if role.startswith("delegito") else role
                g = esp_group(g) if g not in ("grupo", "Universala Esperanto-Asocio", "") else g
                g = "" if not g else g if g.startswith("The ") else "la " + g
                recs.append((p, n, g, town, role, seg, mark, "", False, far))
        for c in committees(pages, y):
            cnt["committee members"] += 1
            name, rest = split_name(c["seg"])
            recs.append((c["pdf"], c["line"], "la " + c["grp"], town_of(", ".join(rest)), c["role"], c["seg"], c["seg"].split()[0], c["date"], True, False))
        # the role heading read into the name (role_in_name, 2026-12-20): a segment may change its role, split in two, or go
        recs2 = []
        for r_ in recs:
            got = role_in_name(r_[4], r_[5])
            if not got: cnt["role alone, no name"] += 1
            if len(got) > 1: cnt["split at a role heading"] += 1
            recs2 += [r_[:4] + (ro, sg) + r_[6:] for ro, sg in got]
        recs = recs2
        for p, n, grp, town, role, seg, mark, date, comm, far in recs:
            cnt["officers"] += 1
            name, rest = split_name(seg)
            name = role_tail(name)
            ph = hits.get((item, p), {})
            cands, tiers = {}, {}
            for w in surname_tokens(name):
                for person, tier in ph.get(norm(w), {}).items():
                    if len(norm(w)) >= 3: cands.setdefault(person, w); tiers.setdefault(person, tier)
            if fold(name).strip(" .,") == "lingvo esperanto": cands, tiers = {}, {}   # the language, no person (Ezri, 2026-12-20)
            global CTX
            CTX = " , ".join(rest); WHY.clear(); OFFICED.clear(); ENTRYOF.clear()   # (the last entry's reasons are not this one's)
            ENTRYOF.update(role=role, group=re.sub(r"\ben\s+" + re.escape(town or "\0"), " ", grp), year=y, occ=[r.strip() for r in rest if OCC.match(r.strip())], text=" ".join([lead(seg), role]))
            borne = {pp: borne_out(pp, name, w, town) for pp, w in cands.items()}
            for pp in borne:
                if borne[pp] and (pp, name) in OFFICED: borne[pp] += OFFICED[(pp, name)]
            ok = [pp for pp, b in borne.items() if b]
            # THE GROUP AS THE OBJECT (2026-10-27, the first run's sample: from 1908 the names are generic or the OCR's
            # («Orense)», «Zi. HEA k Stiria Esperantista Societo»)): its codes in brackets left out, cut after its town
            # («… en Tirnovo. O.o., Rondiranto.J.k»), its town added where the name has none; a committee keeps its own
            # name; a group with neither a town nor «en X» is held, its office naming nothing
            # the line's own marks never inside a field («EG {IB E A; ‚ en Todmorden», 1909: the check refused it)
            base = lead(re.sub(r"\s*\([^)]*\)?|[{}·]", "", grp[3:] if grp.startswith("la ") else grp).strip(" ,.;:)"))
            name = re.sub(r"[{}·]", "", name); rest = [re.sub(r"[{}·]", "", r) for r in rest]
            m = re.match(r"(.*?\ben\s+[A-ZÀ-Ž][\wÀ-ž'’-]*(?:[\s-]+(?:on|in|am|upon|de|del|la|le|sur|les)?[\s-]*[A-ZÀ-Ž][\wÀ-ž'’-]*)*)", base)
            if m: base = m.group(1)
            obj = (base if comm or " en " in f" {base} " or (town and town in base) else
                   f"{base} en {town}" if town and len(re.sub(r"\W", "", base)) >= 4 else f"grupo en {town}" if town else "")
            ok = headings(exact_over_forms(ok, tiers, cands), tiers, name)   # one exact name over its near forms (2026-11-15; 2026-12-20)
            label = ok[0] if len(ok) == 1 else ""
            verdict = ("ne en la nomaro" if not cands else "held: du personoj" if len(ok) > 1 else "held: nur la familia nomo" if not ok
                       else "held: la nomo ne legebla" if len(name.split()) > 5 else "held: grupo sen urbo" if not obj
                       else "held: malproksime de la grupo" if far
                       else "held: profilo ambigua" if "ambigu" in profile(label)[1].split("\n", 1)[0].lower() or label.endswith("ambiguous")
                       # a near or confusion form, not an exact one: «Backman» read as WICKMAN, «Branson» as ABRAMSON,
                       # «fusche» as FISCHER in the first run, each borne out by the town alone; the right ones (Zlatel,
                       # Luly) go to the review with them
                       else f"held: {tiers[label]} formo" if tiers[label] != "exact" else "line")
            ruled = near.get((y, p, name)) if verdict != "line" else None
            held_ = lambda: "held: grupo sen urbo" if not obj else "held: malproksime de la grupo" if far else "line"
            hr = by_hand(y, name, town, " ".join(rest))
            if hr and hr[1] == "sama" and profile(stem(hr[0])): ruled, label, verdict = None, stem(hr[0]), held_(); tiers.setdefault(label, "exact"); cands.setdefault(label, ""); borne[label] = "la legilo de la grupoj (decido laŭ la presita nomo, urbo kaj jaro)"
            elif hr and hr[1] == "alia":
                if not label or label == stem(hr[0]): ruled, label, verdict = None, "", "held: alia laŭ la decido"
            elif hr: ruled, verdict = None, f"held: {'ne decidita' if hr[1] == 'necerta' else 'la kapo ne trovita: ' + hr[0]}"
            # a «sama» joins the person the legilo named, whatever near form is left (LEROUX, not leroiz; 2026-12-20)
            if ruled and ruled[0] == "sama" and profile(stem(ruled[2])): label, verdict = stem(ruled[2]), held_(); tiers.setdefault(label, "near"); cands.setdefault(label, ""); borne[label] = f"la legilo de la proksimaj formoj: «{ruled[1]}»"
            elif ruled and ruled[0] == "sama" and label and tiers.get(label) == "near": verdict = held_(); borne[label] = f"la legilo de la proksimaj formoj: «{ruled[1]}»"   # the person named has no profile of that spelling: the one near form left
            elif ruled and not verdict.endswith(" formo"): pass
            elif ruled: verdict = f"held: {verdict[6:]}, {ruled[0]} laŭ la legilo"
            cnt[verdict.split(":")[0]] += 1
            if verdict != "line": label = ""
            rows.append([y, p, n, grp, town, role, name, " | ".join(rest), "; ".join(f"{pp} ({tiers[pp]}; {shown_why(pp, name, borne[pp])})" for pp in cands), verdict])
            if not label: continue
            head, _t, hp = profile(label)
            loc = f"{key}, PDF {p}, l. {n}"
            anc = mark if not comm else anchor(pages, p, n, mark, seg)
            dnote = "⟦pruvo: «Nomaro de ĉiuj anoj la 1ᵃ de Januaro 1910»⟧" if date else "⟦la jaro de la jarlibro⟧"
            # one initial alone bears an identification out only weakly: the line carries ❓
            thin = borne[label].startswith("la inicialoj") and len(borne[label].split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {borne[label]}{'' if borne[label].startswith('la legilo') else ' en la profilo'}⟧)"
            d = date or str(y)
            shown = clean_name(name) or name
            de = obj if obj.startswith("The ") else "la " + obj
            # a consul's body is not printed (the third check, 2026-10-27, line 20: «La UEA estas aldono»): the town only
            if role in ("konsulo", "konsula agento", "vickonsulo", "vickonsulino"): obj, de = town, None
            lines.append(f"- $$$ {hp} **{d}** · {{ofico: {role}, {obj}}} · {shown} estas {role} {'de ' + de if de else 'en ' + obj}. · {anc} · {loc} · [G] · {conf}")
            # A LIST OF NAMES in one office («Hon. Prez. : D-ro Zamenhof, Subsol, Deyront, Couteau Jean, Senis, urbestro de Béthune»): what
            # follows the next name is not the first one's (Ezri, 2026-12-20)
            nx = next((i for i, r in enumerate(rest) if re.fullmatch(r"\W*[A-ZÀ-Ž][a-zà-ž]{2,}(?:[ -][A-ZÀ-Ž][a-zà-ž]+)?\W*", r) and not OCC.match(r.strip()) and not STREET.search(r)
                       and fold(r).strip(" .") not in fold(town or "") and any(norm(w) in ph for w in surname_tokens(r))), None)
            # … only in an office that several hold, never in a committee's entries (one person and his address each), and never once
            # an address has begun («13, Briardale Gardens, Hampstead»; «Central House, Street Lane»): the first form cut 36 addresses
            # (the switch to 20sw, 2026-12-20). Whatever the office, the next office's heading ends the entry («…, Kons. (U. E. A.), Jose Lopez»)
            begun = nx is not None and any(re.match(r"\s*\d+\w?\b", r) or STREET.search(r) for r in rest[:nx])
            if nx is not None and not comm and not begun and (role.startswith("honora") or (role.startswith(("komitatano", "vicprezidanto"))
                       and sum(1 for r in rest[nx:] if any(norm(w) in ph for w in surname_tokens(r))) > 1)): rest = rest[:nx]
            hx = next((i for i, r in enumerate(rest) if re.match(r"\W*(?:Kons|Sek|Prez|Vicprez|Kas|Bibl|Deleg)[a-z]*\.?\s*(?:-\w+\.?\s*)?[(:]", r)), None)
            if hx is not None and not comm: rest = rest[:hx]
            occ = [r for r in rest if OCC.match(r.strip())]
            # the address: a committee member's line after his name throughout; a group officer's from its first chunk
            # that looks like one to the end («37, Surbrunnsgatan, Stockholm»), the occupations left out
            # (2026-10-27, the accuracy check: «Herderstr., 3» came out «3», the street not being taken for one): an officer
            # with any chunk like an address has the whole rest as his address, less occupations and degrees
            # (the second check: «Fenech, farmaciisto … kl! vi E. G., fondita» and «E. Kunz, drogisto … ĝi | 1» made
            # addresses; «ĉefa redaktoro» and «commis de direction des douanes» stood in them): the address begins at its
            # first street word or house number; a chunk in lower case without a street word is an occupation, and a
            # chunk with the next group's «E. G.» or «fondita», or under three letters, is no address
            def street(r): return bool(re.match(r"\s*\d+\w?\b", r)) or bool(STREET.search(r))
            # the person's own address only: cut before a firm's (see FIRM)
            fk = next((i for i, r in enumerate(rest) if FIRM.search(r)), None)
            if fk is not None:
                cut = FIRM.split(rest[fk], 1)[0].rstrip(" .:;|[»(")
                rest = rest[:fk] + ([cut] if re.sub(r"\W", "", cut) else [])
            first = next((i for i, r in enumerate(rest) if street(r)), None)
            addr = [r for r in (rest if comm else rest[first:] if first is not None else [])
                    if r not in occ and not DEGREE.match(r.strip()) and not FOND.search(r) and not re.search(r"[EG]\.\s?[GE]\.", r)
                    and len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2
                    and not (r.strip()[:1].islower() and not STREET.search(r))]
            # a house number alone, with nothing after it, is no address («ĝi | 1»)
            if not comm and not any(STREET.search(r) or re.match(r"\s*\d+\w?,?\s+\S", r) for r in addr) and len(addr) < 2: addr = []
            if addr and town:
                where = ", ".join(addr).strip(" .;:|[")
                lines.append(f"- $$$ {hp} **{d}** · {{loĝado: {town}}} · {shown} loĝas ĉe {where}{'' if town in where else ' (' + town + ')'}. · {anc} · {loc} · [?] · {conf}")
            for o in occ:
                lines.append(f"- $$$ {hp} **{d}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    # the joins by the profession alone, now that every entry is known
    for r in rows:
        m = re.search(r"([\w.-]+) \(\w+; [^;)]*, kaj la sama profesio\)", r[8]) if r[9] == "line" else None
        if m and not sole_bearer(m.group(1), r, rows):
            r[9] = "held: nur la familia nomo"; r[8] = r[8].replace(m.group(0), re.sub(r"; [^;)]*\)$", "; — THERE WITHOUT A FORENAME)", m.group(0)))
            at = f"{KEY.format(y=r[0])}, PDF {r[1]}, l. {r[2]} "; n_ = len(lines)
            lines[:] = [l for l in lines if not (at in l and ", kaj la sama profesio" in l)]; cnt["profession alone, a second bearer"] += 1; cnt["line"] -= 1; cnt["held"] += 1
            assert len(lines) < n_, r
    cnt["lines"] = len(lines)
    for i, h_ in enumerate(hand):
        if i not in used: print("A HAND RULING WITH NO ENTRY:", h_[5], sorted(h_[0]), h_[2], h_[3])
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "group", "town", "role", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "w", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-societies.md\n\n`[Written by tools/directory-extract.py jarlibro-societies, {a.tag}, from the name search {os.path.basename(a.hits)}: the officers of the groups and societies, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "w", encoding="utf-8") as fh:
        fh.write(f"# The Tutmonda Jarlibro's groups and societies, read by tool ({a.tag})\n\n`[GENERATED by tools/directory-extract.py jarlibro-societies. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every officer parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"## Held: {len(held)} (a roster surname, not borne out by the profile, or two persons borne out)\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3]} ({r[4] or '?'}) · {r[5]}: «{r[6]}» · {r[8]} · {r[9]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
