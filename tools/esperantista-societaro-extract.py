#!/usr/bin/env python3
"""esperantista-societaro-extract.py: the Esperantista Centra Oficejo's «Statistika parto (a) Esperantista Societaro», corrected to 30 June 1906
and to 30 June 1907 (cupel 27a), read by tool (Garak, 2026-12-22; Ezri 15:12, the editor 15:30, 16:0x).

    tools/esperantista-societaro-extract.py --hits HITS --tag TAG [--jobs 9] [--write]      the dry run prints the counts
    tools/esperantista-societaro-extract.py --check                                          1906 against its own index of persons
    tools/esperantista-societaro-extract.py --show 06|07 PDF                                 one page as read

HITS: the strong name search over the two texts (ocr-dowse.py --strong-only --items "*Esperantista Societaro*"). Read: the societies by country and
town, each with its committee («Komitato : Pr., NAME, address; V. Pr., …; Sekr., …; Kas., …; Membr., …»), the consulates (1907), and the Lingva Komitato
of 1907 (PDF 93–95). A person with no office of his own after «;» shares the one before; with none he is a komitatano. A surname alone in 1906
takes its forename from the book's own index where one person of that surname stands there for that town. Joined as D4c wants (OJ.join), then the card
persons' gate and the second sign for a join on one initial (uea33_second_sign.py); the Lingva Komitato's card persons as Ezri read them by hand
(LK_STOOD; Villareal is Federico). Both years kept: each is its own evidence for its date (Ezri). The lines:
  {ofico: OFFICE de la Esperanto-grupo | de «SOCIETY», TOWN}, {ofico: esperantista konsulo, TOWN}, {ofico: membro, Lingva Komitato}
  {loĝado: TOWN} where a street or number is printed, {profesio: …} where a trade is
Measured: against the 1906 index, 1,331 of 1,451 surnames read, 1,178 of them in their town; by a blind 40 of 2026-12-22, the person right 40 of 40, 16 of them
on a surname and town alone; the reading's faults it found (a town's heading in the line before, a society with no word for one) are mended.
Writes, with --write, into dowse/esperantista-societaro-1906-1907/, refusing to overwrite: facts-return-TAG-societaro.md, societaro-TAG.tsv,
SOCIETARO-REVIEW-TAG.md."""
import argparse, collections, csv, difflib, glob, importlib.util, os, re, sys, time, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = os.path.join(ROOT, "tools") + "/"
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza"); D = os.path.join(G, "dowse", "esperantista-societaro-1906-1907")
_a = sys.argv[:]; sys.argv = ["x"]; sys.path.insert(0, T)
def mod(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
OJ = mod("oj", T + "oficiala-jarlibro-extract.py"); S2 = mod("uea33_second_sign", T + "uea33_second_sign.py"); DX, GZ = OJ.DX, OJ.GZ
S2.STOOD.clear()   # those stands are cupel 33a's rows
sys.argv = _a
ITEMS = {1906: ("Statistika parto (a) Esperantista Societaro Korektita gis la 30a de junio 1906", 25, 106, "1906-06-30"),
         1907: ("Statistika parto (a) Esperantista Societaro (konsulejoj, societoj kaj gazetoj) (30 jun 1907)", 31, 142, "1907-06-30")}
INDEX = (107, 120)
def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().replace("ł", "l").replace("ø", "o").replace("ß", "ss").replace("æ", "ae")
COUNTRY = {fold(x) for x in ("Afriko Ameriko Azio Eŭropo Oceanio Alĝerio Brazilo Ĉilio Kanado Meksiklando Meksikio Peruo Peruolando Urugvajo Japanujo Hindujo Aŭstrujo-Hungarujo Aŭstrujo Hungarujo Aŭstrio Belgujo Britujo Bulgarujo "
           "Danujo Francujo Germanujo Hispanujo Holandujo Italujo Islando Malto Monako Norvegujo Portugalujo Rusujo Svedujo Svisujo Tuniso Tunisujo Grekujo Rumanujo Serbujo Turkujo Aŭstralio Tonkino Madagaskaro Argentino "
           "Bolivio Kubo Luksemburgo Egiptujo Maroko Kaŭkazo Siberio").split()} | {"granda britujo", "unuigitaj statoj", "unuigitaj stato", "franca gvineo", "gvineo (franca)", "rusa azio", "azia rusujo", "nova zelando", "austrujo hungarujo", "aŭstrujo - hungarujo", "austrujo - hungarujo", "gibraltar", "sud-afriko", "suda afriko"}
GROUP = re.compile(r"(?i)\b(?:grou?p(?:o|a|eto)|grup(?:o|a|eto)|union|kurso|taömento|klubo|societo|soci[ée]t[eéa]|asocio|association|club|society|groupe|sekcio|section|unuiĝo|ligo|federacio|rondo|verein|kolegio|akademio|sociedad|socidad|filio|instituto|esperantistaro|stelo|espero|progreso|centro)\b|^\W*[«\"„][^»\"“]{3,}")
FIELD = re.compile(r"^\W{0,4}(?:[FSKO]\s?\.\s?,|[FSKO]\.\s+(?=[a-zĉĝĥĵŝŭ\d])|F,,|Eld\b|Filioj?\b\s*:|Sekcioj?\b\s*:|Esp\.?\s?-?\s?Of|Esperant[oa]\s+Oficejo|Hospe|Telegraf|Organ|Notelo|\d+\s*[Kk]urs|Kurs|O\.\s?,)")
MIDFIELD = re.compile(r"\s[-—–]*\s*(?:F[EŬ]?\s?\.\s?,|F,,|F\.\s+(?=la\b|en\b))|[—–]\s*(?:[SKO]\s?\.\s?,)|\s[—–]\s")
KOM = re.compile(r"(?i)\W{0,6}\bk?omi[tl]a[tl]o\b\s*[:;.]?\s*")
KONS = re.compile(r"(?i)\W{0,6}\bkonsulej(?:o|oj)\b\s*(?:\([^)]*\))?\s*:\s*")
RUN = re.compile(r"^\W*(?:[\dxX*”“\"'#»€a-zA-Z]{0,5}\W{0,3}\d{0,3}\W*)?(?P<h>[A-ZĈĜĤĴŜŬÀ-Ž][A-ZĈĜĤĴŜŬÀ-Ž\s.,'()/-]{3,40}?)\W*(?:[*x#»”“\"€]?\s*[\dA-Zxi]{1,4})?\W*$")
ALIKE = str.maketrans("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧАВЕКМНОРСТХІ", "ABEZHIKMNOPTYXABEKMHOPCTXI")   # Greek and Cyrillic capitals the reading took for Latin ones («ΜΟΝΑΚΟ», 1907 PDF 127)
def isc(s):
    f = re.sub(r"\s+", " ", re.sub(r"[^a-z -]", " ", fold(s))).strip(" -"); f0 = re.sub(r"\s*paris$", "", f).strip()
    return f in COUNTRY or f0 in COUNTRY or any(f0.startswith(c + " ") and len(f0) - len(c) < 5 for c in COUNTRY)
SHORT = {"EU", "GAP", "PAU", "DAX", "AIX", "ULM", "HUY", "SPA", "ALÈS"}   # towns of two or three letters: no page clutter
DOUBLED = {(1906, 62): "K., 5 fr.; 9 fr. 50. Komitato : Honora Prezidanto, Eugène Motte"}   # the text sets Roubaix's committee a second time under ROUEN: by the line's own words
def canon(s):
    """The country a line names, whatever junk or «(PARIS)» follows it."""
    f = re.sub(r"\s+", " ", re.sub(r"[^a-z -]", " ", fold(s))).strip(" -")
    return max([c for c in COUNTRY if f == c or f.startswith(c + " ")] or [""], key=len)
def town_heading(s):
    """The town of a heading in capitals («BAR - SUR - AUBE», «EVERETT ( MASS . )»), or ''."""
    if re.match(r"^\W*\(", s): return ""   # «( ESPIRITO» under «ITAPEMIRIM»
    s = re.sub(r"^[\W_]+(?=[A-ZÀ-ŽĈĜĤĴŜŬ])", "", s.strip()); s = re.sub(r"\s+apud\b.*$", "", s)
    if ")" in s and "(" not in s: return ""   # the tail of the heading before («… ( ESPIRITO» / «SANTO )»)
    t = re.sub(r"\([^)]*\)?|\{[^}]*\}?|\|.*$", " ", s).strip(" .,;:|°•*'\"»«-–—"); t = re.sub(r"\s*-\s*", "-", t)
    L = re.sub(r"[^A-Za-zÀ-žĀ-ſ]", "", t)
    if t in SHORT: return t
    if t in ("SCHOOL", "CLUB"): return ""
    if len(L) < 3 or len(t) > 34 or sum(c.isupper() for c in L) < 0.85 * len(L) or re.search(r"\d|[;:=<>]", t) or isc(t) or canon(t) or GROUP.search(t) or re.search(r"(?i)societoj|gazetoj|parto\b|konsulej|geografi|tabelo|^(?:eŭropo|azio)$", t): return ""
    w0 = re.sub(r"[^a-z]", "", fold(t.split(".")[0].split()[0]))   # a running head misread («BHITUJO. KOJ», «NIISPANUJO»), a scrap («F. P. E.», «D'OR»)
    if len(w0) >= 6 and any(difflib.SequenceMatcher(None, w0, c).ratio() >= 0.84 for c in COUNTRY if " " not in c) or re.fullmatch(r"(?:[A-ZÀ-Ž]\.\s*){1,5}[A-ZÀ-Ž]?|D['’]\s?OR", t): return ""
    if re.search(r"(?i)\bvidu\b", s): return "-"
    return re.sub(r"\s+", " ", t).strip(" ,.?!")
ORD = r"(?:[1-3]\s?[aª^]*\s*|Dua\s+|Unua\s+)?"
ROLES = [("honora prezidanto", r"Hon(?:ora|\.)?\s*Pr(?:ez(?:idant[oi]n?o?)?)?"), ("honora vicprezidanto", r"Honora\s+V\.?\s*Pr"), ("honora sekretario", r"Honora\s+Sekr(?:etario)?"), ("honora membro", r"Honoraj?\s+[Mm]embroj?"),
         ("prezidanto de sekcio", r"Prez?\s*\.?\s+de\s+la\s+[^,;]{3,30}"), ("prezidanto kaj sekretario", r"Pr(?:ez)?\s?\.?\s*(?:kaj|-)\s*Sekr?"), ("vicprezidanto", ORD + r"(?:V|Vic)\s?[.-]?\s?[.-]?\s*-?\s*[Pp][rR](?:ez(?:idanto)?)?"),
         ("vicsekretario", r"(?:Vic|Helpa|V)\s?\.?\s?-?\s*Sekr?(?:etario)?"), ("ĝenerala sekretario", r"[GĜ]en(?:erala)?\s?\.?\s?-?\s*Sekr?(?:etario)?"), ("sekretario kaj kasisto", r"Sekr?\s?\.?\s?-?\s?[Kk]as|Kas\s?\.?\s?-\s?Sekr?|Sekr?\.?\s+kaj\s+[Kk]as"),
         ("sekretario kaj arĥivisto", r"Sekr?\s?\.?\s?-\s?Ar[hĥ]\w*"), ("sekretario kaj bibliotekisto", r"Sekr?\s?\.?\s?-\s?Bibl"), ("kasisto kaj bibliotekisto", r"Kas\s?\.?\s?-\s?(?:Ar[hĥ]\w*\s?\.?\s?-\s?)?Bibl"), ("prezidanto", ORD + r"(?:Prez(?:idant(?:o|ino))?|P[rRT])"),
         ("sekretario", ORD + r"Sekr?(?:etari(?:o|ino))?"), ("kasisto", r"(?:Vic\.?-?\s*)?Kas(?:ist(?:o|ino))?"), ("bibliotekisto", r"Bib(?:l(?:iotekist(?:o|ino))?)?"), ("arĥivisto", r"Ar[hĥ](?:iv(?:isto)?)?"), ("direktoro", r"Direktoro"), ("komitatano", r"[Mm]embr(?:oj?)?")]
MARK = re.compile(r"(?:(?<=[\s;.,:—(])|^)(?:" + "|".join(f"(?P<r{i}>{p})" for i, (_n, p) in enumerate(ROLES)) + r")\s?(?:[.,:;]\s?){1,3}\s*(?=\S)")
TITLE = re.compile(r"^(?:(?P<f>[SF][^\w\s]{0,2}\s?[iı]?[nz][oa»>]?j?\b[»>]?|F[iı][nz][»>oa]|Sino|Fin[oae]j?|Miss|Mrs|Mme|Mlle|S[iı]n[o»]j?)|(?P<m>D['’^”]{1,3}[\w?»]{0,2}|D-?\s?r[oO0]|Dro|Dr|Sro|S-ro|Prof|P['’]{1,2}|[Pp]rofesoro|[Pp]astro|Rev|Sir|[Kk]apitano|[Aa]bato|[Gg]eneralo|[Kk]olonelo|[Mm]ajoro|[Rr]ektoro|[Gg]rafo|[Bb]arono|M))\s?\.?\s+")
STREET = re.compile(r"(?i)\b(?:rue|r\.|avenue|av|boulevard|bd|place|pl|quai|cours|faubourg|passage|impasse|villa|chemin|route|street|st|road|rd|lane|terrace|square|sq|crescent|park|grove|gardens?|house|view|str|strasse|\w*stra[sß]+e|\w*str\.?|gasse|\w*gasse|platz|\w*platz|allee|weg|ul|ulica|utca|gatan|\w*gatan|gade|\w*gade|calle|plaza|paseo|rambla|via|viale|piazza|corso|largo|straat|\w*straat|laan|\w*laan|gracht|box|hotel|h[oô]tel|bureau|office|building|college|lernejo|school|ĉe|chez|poŝt\w*|post\w*|apart\w*)\b")
TRADEW = re.compile(r"(?i)(?:ist[oi]n?o?|estro|estrino|isto|advokato|kapitano|kuracisto|profesoro?|prof\.?|inst\.?|direktoro|ingeniero|inĝeniero|studento|pastro|abato|oficiro|kolonelo|leŭtenanto|negocisto|notario|farmaciisto|apotekisto|doktoro|ulo|juĝisto|bankiero|inspektoro|prokuristo|libristo|fabrikanto|deputato|urbestro)\b")
def mended(L):
    """The lines run together, a broken word mended; and where each line's text starts: [(offset, pdf, line)]."""
    s, at = "", []
    for p, n, t in L:
        t = re.sub(r"\s+([.,;:)])", r"\1", re.sub(r"\(\s+", "(", t.strip())); t = re.sub(r"^\|\s*|\s*\|$", "", t)
        if s.endswith("-") and re.match(r"[a-zà-žĉĝĥĵŝŭ]", t): s = s[:-1]
        elif s and not s.endswith("-"): s += " "
        t = re.sub(r"(?:(?<=[\s.,;:])|^)(?:[*∗%<>×•]+|k«|mx(?=\s)|[xXk](?=\s+[A-ZÀ-Ž])|[xX](?=\s+[A-ZÀ-Ž]))\s*", "", t); at.append((len(s), p, n)); s += t   # the correspondent's sign goes
    return s, at
def people(seg, role):
    """[(name, [the rest], role, offset)] of an office's text: persons set off by «;», members also by commas."""
    out, first = [], True
    seg = re.sub(r":(?=\s+(?:(?:[SF]\W?ino|D\W?ro)\s+)?[A-ZÀ-ŽĈĜĤĴŜŬ])", ";", seg)   # a colon for the semicolon between two persons («G. Goswold : R. Mascall»)
    for m in re.finditer(r"[^;]+", seg):
        t = m.group(0); off = m.start() + len(t) - len(t.lstrip(" .,:*xX•")); t = t.strip(" .,:*•"); t = re.sub(r"^[xX*]\s+", "", t)
        if not re.search(r"[A-Za-zÀ-ž]{2}", t): continue
        par = []; u = re.sub(r"\(([^)]*)\)?", lambda k: par.append(k.group(1).strip()) or f" \x01{len(par) - 1} ", t)
        parts = [x.strip(" .") for x in re.split(r",|(?<=[a-zà-ž]{3})\.\s+(?=[A-ZÀ-Ž][a-zà-ž]{3,}(?:$|,))", u) if x.strip(" .")]
        cur = None
        for x in parts:
            inner = [par[int(k)] for k in re.findall(r"\x01(\d+)", x)]; y = re.sub(r"\s*\x01\d+\s*", " ", x).strip()
            named = bool(y) and not re.search(r"\d", y) and not STREET.search(y) and not TRADEW.search(y) and re.match(r"^(?:[A-ZÀ-ŽĈĜĤĴŜŬ]|de\s|d['’]|von\s|van\s|du\s|la\s|le\s|di\s|af\s)", y) and len(y.split()) <= 6
            if cur is None:
                if not named and not (y and re.match(r"[A-ZÀ-Ž]", y) and not re.search(r"\d", y)): break
                cur = [y, inner[:], role if first or role in ("komitatano", "honora membro", "vicprezidanto", "sekretario", "kasisto", "bibliotekisto") else "komitatano", off]; out.append(cur); first = False
            elif named and any(TRADEW.search(k) for k in inner) and len(y.split()) <= 4: cur = [y, inner[:], cur[2], off]; out.append(cur)
            elif named and role in ("komitatano", "honora membro", "vicprezidanto") and not cur[1] and len(y.split()) <= 3 and not re.match(r"(?i)(?:jr|jun|junior|sen|fils|pere)\b", y): cur = [y, inner[:], cur[2], off]; out.append(cur)
            else: cur[1] += ([y] if y else []) + inner
    return out
def clean_name(s):
    s = re.sub(r"^(?:[\W_]+|\d+\.\s+)+", "", s).strip(); fem = False
    for _ in range(3):
        m = TITLE.match(s)
        if not m: break
        fem |= bool(m.group("f")); s = s[m.end():]
    return re.sub(r"\s+", " ", re.sub(r"[*•|~_]", " ", s)).strip(" .,;:-—"), fem
def read(year):
    item, a, b, date = ITEMS[year]; P = DX.page_lines(item); out = []; soc = []
    country = town = group = ""; gl = None; seg = None; kind = ""
    def close():
        nonlocal seg
        if seg:
            s, at = mended(seg); here = lambda o: next((p, n) for q, p, n in reversed(at) if q <= o)
            if kind == "konsulejo":
                for nm, rest, _r, o in people(re.sub(r"(?:(?<=\d)|(?<=[a-zà-ž]{3}))\.\s+(?=[A-ZÀ-Ž][\w.]*\s+(?:[A-Z]\.\s*)*(?:Mac\s)?[A-ZÀ-Ž][a-zà-ž]+\s*,)|(?<=\d)\.\s+(?=[A-ZÀ-Ž])", "; ", s), "konsulo"): out.append((year, *here(o), country, town, "Konsulejo", "konsulo", nm, rest, s))
            else:
                ms = list(MARK.finditer(s)); cut = [(0, "komitatano", 0)] + [(m.start(), next(ROLES[i][0] for i in range(len(ROLES)) if m.group(f"r{i}")), m.end()) for m in ms]
                for (st, role, e), nx in zip(cut, [c[0] for c in cut[1:]] + [len(s)]):
                    for nm, rest, r, o in people(s[e:nx], role): out.append((year, *here(e + o), country, town, group, r, nm, rest, s))
            soc.append((town, group, kind))
        seg = None
    for p in range(a, b + 1):
        L = [(n, t.translate(ALIKE)) for n, t in P.get(p, []) if re.search(r"\w", t)]
        for k, (n, t) in enumerate(L):
            s = t.strip()
            if re.search(r"Internacia Instituto de Paco|Grupo (?:de|en) Mona[ck]o", s): close(); country, town = "monako", "MONAKO"
            if (year, p) in DOUBLED and s.startswith(DOUBLED[(year, p)]): close(); continue
            if k < 4 and p > a:   # a running head is no new country: the town stands; it may be cut into two or three lines
                m = RUN.match(s); hd = bool(m and isc(m.group("h"))) or bool(canon(s) and len(re.sub(r"[^A-Za-zÀ-ž]", "", s)) <= len(canon(s)) + 6 and re.search(r"\d|\*|PARIS", s))
                hd = hd or bool(re.fullmatch(r"\W*[A-Z]{1,4}\W+([A-ZŬ]+)\W*", s) and canon(re.findall(r"[A-ZŬ]+", s)[-1]))   # «ADO AUSTRIO.», the head cut
                if hd or (re.fullmatch(r"\W*[\dxXa-zA-Z*]{0,3}\W*\d{0,3}\W*", s) and s.strip(" .|•*") not in SHORT) or fold(s).strip(" .*") in ("granda", "unuigitaj", "statoj"):
                    if hd and re.search(r"(?i)\bparis\b", s) and not town: town = "PARIS"
                    if canon(s) == "monako": close(); country, town, group = "monako", "MONAKO", ""
                    if hd and not country: country = canon(m.group("h"))
                    continue
            if re.fullmatch(r"\W*\d{1,3}\W*", s): continue
            if len(re.sub(r"[^A-Za-zÀ-ž]", "", s)) >= 4 and isc(s) and s.upper() == s:
                if canon(s) != canon(country): close(); country = canon(s); group = ""; town = "MONAKO" if country == "monako" else ""
                continue
            h = town_heading(s)
            if h == "CITY" and town in ("GARDEN", "GARDEN CITY"): town = "GARDEN CITY"; continue   # the heading in two pieces, its society between them
            if h and not (seg and re.search(r"\(\s*$", seg[-1][2])): close(); town, group, gl = ("" if h == "-" else h), "", None; continue
            m = KONS.search(s)
            if m and m.start() < 6: close(); kind = "konsulejo"; seg = [(p, n, s[m.end():])] if s[m.end():].strip() else [(p, n, "")]; continue
            m = KOM.search(s)
            if m and (m.start() < 6 or re.search(r":\s*$", s[:m.end()].rstrip() + " ")) and re.search(r"[:;]|^\W*[Kk]omi", s[m.start():m.end()]): close(); kind = "komitato"; seg = [(p, n, s[m.end():])]; gl = None; continue
            if FIELD.match(s): close(); gl = None; continue
            g = GROUP.search(s) and not re.search(r";", s) and not MARK.search(s) and (seg is None or re.search(r"[.)\]]\s*$", seg[-1][2])) and re.match(r"^\W{0,4}(?:[oOő°]{1,2}\s+)?[A-ZÀ-ŽĈĜĤĴŜŬ«\"„]", s)
            if g and not (seg and re.search(r"\d", s) and STREET.search(s)):
                close(); x = MIDFIELD.split(s)[0]; group = re.sub(r"^\W*(?:[oOő°]{1,2}\s+)?", "", x if "«" not in x[:4] else x.replace("•", "")).strip(" .-—–"); gl = None if MIDFIELD.search(s) else (p, n); continue
            if gl and seg is None and (MIDFIELD.search(s) or not re.search(r"\d", s)) and len(s) < 70: group = MIDFIELD.split(group + " " + s)[0].strip(" .-—–"); gl = None; continue
            if seg is None and town and not group and re.search(r"[a-zà-žĉĝĥĵŝŭ]{4}", s) and not re.match(r"^\W*\d+\s*(?:fr|kurs|mark|ŝil|sh)", s, re.I):
                x = MIDFIELD.split(s)[0]; x = re.sub(r"^\W*(?:[oO0ő°©]{1,2}\s+)?", "", x).strip(" .-—–")
                if len(re.sub(r"[^A-Za-zÀ-ž]", "", x)) >= 6 and not re.search(r"[;\d]|\brue\b", x) and re.match(r"[A-ZÀ-ŽĈĜĤĴŜŬ«\"„]", x): group = x; gl = None if MIDFIELD.search(s) else (p, n); continue
            if seg is not None and kind == "konsulejo" and re.match(r"^\W{0,3}(?:Esperantista\s+|Loka\s+)?(?:Grupo|Klubo|Societo)\b", s): close(); group = MIDFIELD.split(s)[0].strip(" .-—–•|"); gl = None; continue
            if seg is not None: seg.append((p, n, s))
    close(); return out, soc
IDX = re.compile(r"^(?P<sur>[^(—]{2,45}?)\s*(?P<br>\([^—]*?)?\.?\s*,?\s*(?:—|–|\s-)\s*(?P<c>.+)$")
def index():
    """The 1906 index: [(surname, bracket, town, line)]."""
    P = DX.page_lines(ITEMS[1906][0]); out = []
    for p in range(INDEX[0], INDEX[1] + 1):
        for n, t in P[p]:
            t = t.strip(); m = IDX.match(t)
            if not m or "PARTO" in t: continue
            place = re.sub(r"\(.*", "", m["c"]).strip(" ."); tw = re.split(r"[.,]\s*", place, maxsplit=1)[-1] if re.search(r"[.,]\s*\w", place) else place
            tw = re.sub(r"^(?:Brit|Rusa|Ung)\W+", "", tw); out.append((m["sur"].strip(" .[]?"), (m["br"] or "").strip("()."), tw.strip(" ."), n))
    return out

# THE CARD PERSONS' GATE (cupel 33a only; Ezri 09:5x, 2026-12-22, the editor's yes). Ezri's
# reading of k33b and m33a: card persons joined on an initial or a town, at least 69 of 156 rows wrong (J. Guillaume to
# Charles-Édouard, H. Hodler, L. and Wanda Zamenhof, K. E. Gustafsson, A. Schäfer 1955, M. M. Villareal 1962 after the card
# person's death; Atanas Atanasov, J. Lloyd, L. Azeredo Coutinho other men). The boards' rule of e33d carried here, stricter:
# (1) no line dated after the card's †; (2) a card person stands only where the printed name gives one of the card's own
# forenames in full; (3) else the row is held «karta persono, por mana legado», except the rows Ezri stood as hand reader
# (STAND46; not L. Azeredo Coutinho). The card: the bingo card v1.1.3 (its stems, full names, †) and the smelt's frozen
# profiles (the boards tool's CARD33; a stem only there gives its forenames from its own words, and no †). Loaded on the
# first call, so cupel 32 never reads it.
_C46 = {}
STAND46 = []   # the stands of cupel 33a are its own rows


def _fold46(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def _card46():
    if not _C46:
        import glob
        g = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
        card = {}
        for f in sorted(glob.glob(os.path.join(g, "bingo-card", "bingo-card-v1.1.3*.csv"))):
            for r in csv.DictReader(open(f, encoding="utf-8")): card.setdefault(r["stem"], r)
        smelt = {os.path.basename(os.path.dirname(p)) for f in ("2026-12-14s", "2026-12-21s")
                 for p in glob.glob(os.path.join(g, "smelt", "*", f"PROFILE-FROZEN-{f}.md"))}
        for s in set(card) | smelt:
            r = card.get(s)
            words = re.findall(r"[^\W\d_]+", r["full_name"]) if r else s.split("-")[:-1]
            sur = {_fold46(w) for w in s.split("-")} if r else {_fold46(s.split("-")[-1])}   # a card person known by the smelt's stem only: its forename is in the stem (OTTO-SIMON)
            fore = {_fold46(w) for w in words if len(w) >= 3 and _fold46(w) not in sur}
            d = re.search(r"† (\d{4})", r["tags_in_sequence"]) if r else None
            _C46[s] = (fore, int(d.group(1)) if d else None)
    return _C46


def gate46(label, name, town, year):
    """None where the join stands; else the held verdict."""
    c = _card46().get(label)
    if not c: return None
    fore, dy = c
    if dy and year > dy: return f"held: post la morto de la karta persono (†{dy})"
    if any(_fold46(w.strip(".,")) in fore for w in name.split()): return None
    if any(s == label and re.search(r"(?:^|\s)" + rx + r"\W*$", name) for s, rx in STAND46): return None
    if label == "coutinho" and name.strip(" .,") == "Coutinho" and "Rio" in town: return None   # bare Coutinho of Rio (Ezri)
    return "held: karta persono, por mana legado"


LK_STOOD = set(['A Millidge', 'A Schmidt', 'A Zinoviev', 'A. L Villanueva', 'A. P Beauchemin', 'Adolf Ebner', 'Alfonso Sabadell', 'Allum', 'Anton Grabowski', 'Avilov', 'Capé', 'Ch Lambert', 'Ch Meray', "Ch. 'Ed Guillaume", 'D" Zamenhof', 'E Boirac', 'E Dragoumis', 'E Krikortz', 'Edw Gauntlett', 'Ernesto Villareal', 'F. W Gustafsson', 'Guilbeau', 'Gustav Busuttil', 'J Emeric', 'J Hanauer', 'J Jamin', 'J Schroder', 'J Twombly', 'Josef Miletz', 'L. E Meier', 'L. de Beaufront', 'Matton', 'Mybs', 'Otto Simon', 'P Christaller', 'Paul Ahlberg', 'Peltier', 'Pollen', 'Rafaelo Bagnulo', 'Rene Lemaire', 'Sebert', 'Th Renard', 'V Gernet', 'Wackrill', 'Zakrzewski'])

# Ezri's hand reading of the Lingva Komitato (2026-12-22, 15:56 and 16:08; Belmont is Leopold Blumenthal, Thisell Hilda Cederblad): name as read → (profile, name shown, town)
LK_RULED = {"A. J Asnes": ("asnes", "A. J. Asnes", "S. Peterburgo"), "R Benoist": ("benoist", "R. Benoist", "Paris"), "L Blumenthal": ("belmont", "L. Blumenthal", "Varsovio"), "Hilda Cederblad": ("thisell", "Hilda Cederblad", "Marianelund"),
            "Costa e Almeida": ("costa-e-almeida", "M. Costa e Almeida", "Rezende"), "A Dombrowski": ("dambrauskas", "A. Dombrowski", "S. Peterburgo"), "Dor": ("dor", "Dor", "Lyon"), "R Geoghegan": ("geoghegan", "R. Geoghegan", "Eastsound"),
            "Kofmann": ("kofman", "Kofmann", "Odessa"), "Eda Kühnl": ("eduard-kuhnl", "Eda Kühnl", "Praha"), "J. C O’Connor": ("o-connor", "J. C. O’Connor", "London"), "Anselme Morin": ("anselmo-morin", "Anselme Morin", "Santa-Rosa"),
            "A Saint-Marlin": ("saint-martin", "A. Saint-Martin", "Montreal"), "Schneeberger": ("schneeberger", "Schneeberger", "Lüsslingen"), "F. de Skeel-Giörling": ("skeel-giorling", "F. de Skeel-Giörling", "Aalborg"),
            "J. J Sussmulh": ("sussmuth", "J. J. Süssmuth", "Budapest"), "Thorsteinsson": ("thorsteinsson", "Thorsteinsson", "Reykjavik"),
            "Ch Lambert": ("charles-lambert", "Charles Lambert", "Dijon"), "Charles Lemaire": ("charles-lemaire", "Charles Lemaire", "Bruxelles"), "Rene Lemaire": ("rene-lemaire", "René Lemaire", "Epernay"), "L. E Meier": ("ludwig-emil-meier", "Ludwig Emil Meier", "München"),
            "A Schmidt": ("adolf-schmidt", "D-ro Adolf Schmidt", "Potsdam"), "Otto Simon": ("otto-simon", "Otto Simon", "Ung. Hradisch"), "A Millidge": ("millidge", "A. Millidge", "London")}
MOD = {"austrujo-hungarujo": "Aŭstrujo-Hungarujo", "austrujo": "Aŭstrujo", "austrio": "Aŭstrio", "granda britujo": "Britujo", "unuigitaj statoj": "Usono", "unuigitaj stato": "Usono"}
def lk07():
    """The Lingva Komitato of 1907, PDF 93–95: «Surname (Forename), address; …»."""
    P = DX.page_lines(ITEMS[1907][0]); L = [(p, n, t) for p in (93, 94, 95) for n, t in P[p] if re.search(r"\w", t) and not re.match(r"^\W*(?:FRANCUJO|\*?\s*9[12]\W*$)", t.strip())]
    i = next(k for k, x in enumerate(L) if "Membroj : Ahlberg" in x[2]); j = next(k for k, x in enumerate(L) if k > i and "Konsulejoj" in x[2])
    s, at = mended([(p, n, t.split("Membroj :")[-1] if k == i else t) for k, (p, n, t) in enumerate(L) if i <= k < j]); out = []
    s = s.replace("Morin (Anselme.;,", "Morin (Anselme),")   # the page's stray semicolon (Ezri 16:08)
    s = re.sub(r":(?=\s+[A-ZÀ-Ž][\w'’-]+(?:\s[A-ZÀ-Ž][\w'’-]+)?\s\()", ";", s)
    for m in re.finditer(r"[^;]+", re.sub(r"\((Portugalujo|His-?panujo|Kanado|Islandujo);", r"(\1);", s)):
        t = m.group(0).strip(" .,:"); x = re.match(r"([A-ZÀ-ŽČ][^,(]{1,30}?)\s*(?:[(ı\\{]+([^)]{1,30}?)[).;,}]+)?\s*,\s*(.+)$", t)
        if not x: continue
        off = m.start() + 1; p, n = next((p, n) for q, p, n in reversed(at) if q <= off); fn = (x[2] or "").strip()
        inv = re.fullmatch(r"(?:kapitano|majoro|subkolonelo|kolonelo|pastro|grafo|generalo)", fn, re.I)
        places = [re.sub(r"\(.*", "", w).strip(" .") for w in re.split(r",", x[3]) if not re.search(r"\d", w)]; land = lambda w: bool(canon(w)) or w in ("Moravio", "Smaland", "Svedujo", "Portugalujo", "Mexique", "Japanujo", "Danujo", "Lando", "Bohemujo", "Finnlando", "Surrey", "Brit", "U. S. A", "Mass", "Wash", "Cas", "Ver", "Conn", "Penn", "Ill") or bool(re.search(r"(?:ujo|lando)$", w)); tw = next((w for w in reversed(places) if re.match(r"[A-ZÀ-Ž][a-zà-ž]", w) and not STREET.search(w) and not land(w)), "")
        out.append((1907, p, n, "", tw, "Esperantista Lingva Komitato", "membro", (("" if inv else fn + " ") + x[1]).strip(), [x[3]], t))
    return out
def rows():
    ix = collections.defaultdict(list)
    for s, br, tw, n in index(): ix[(re.sub(r"[^a-z]", "", fold(s)), re.sub(r"[^a-z]", "", fold(tw))[:5])].append(br)
    for y in (1906, 1907):
        for r in read(y)[0]:
            nm, fem = clean_name(r[7]); nt = ""
            if y == 1906 and nm and " " not in nm:   # a surname alone: the index's forename for the same surname and town
                b = [x for x in ix.get((re.sub(r"[^a-z]", "", fold(nm)), re.sub(r"[^a-z]", "", fold(r[4]))[:5]), []) if re.search(r"[A-ZÀ-Ž]", re.sub(r"[SF]\W?ino", "", x))]
                if len(b) == 1: nm = re.sub(r"\W+$", "", re.sub(r"\)?\s*\(?[SF]\W?ino.*", "", b[0])) + " " + nm; nt = "la antaŭnomo laŭ la indekso"
            yield (*r[:7], nm, fem, r[8], nt)
    for r in lk07(): nm, fem = clean_name(r[7]); yield (*r[:7], nm, fem, r[8], "")
# read by hand, by year, PDF page and the name as printed: the same office of the same group in Brazila Esperantisto, 1907-05 (PDF 18, l. 827)
HAND = {(1907, 33, "Manoel T. de Paiva Araujo"): ("paiva-araujo", "mana legado (Garak, 2026-12-22: la sama ofico de la sama grupo en Brazila Esperantisto, 1907-05)")}
def work(R):
    H = HITS_READ; out = []   # read once by main, before the fork
    for y, p, n, ctry, town, group, role, name, fem, rest, note in R:
        item, date = ITEMS[y][0], ITEMS[y][3]; DX.SELF_KEY = KEY[y]; tn = town.title() if town.isupper() else town; tn = re.sub(r"\s*[(\[].*$", "", tn).strip(" -)"); label = how = s2 = ""
        full = ("F-ino " if fem else "") + name; ruled = LK_RULED.get(name) if group == "Esperantista Lingva Komitato" else None
        if ruled: tn = ruled[2]
        if len(re.sub(r"[^A-Za-zÀ-ž]", "", name)) < 3 or re.search(r"\d", name) or GROUP.search(name) or STREET.search(name) or re.fullmatch(r"(?i)(?:sekr?|kas|pr|bibl?|membr|v|hon|prof|prez\w*|honora|patrono|instruisto|sekt|libre?jo\b.*|librairie\b.*)\W*(?:pr\w*)?", name): v, cands = "ne persono", ""
        elif not tn: v, cands = "held: sen urbo", ""
        else:
            label, v, how, cands = OJ.join(H, item, p, name, tn, " | ".join(rest))
            if label and (g := gate46(label, name, tn, y)):
                if group == "Esperantista Lingva Komitato" and name in LK_STOOD: how = "mana legado (Ezri, 2026-12-22: la adreso aŭ la sidloko en la aliaj listoj de la komitato)" + ("; presite «Ernesto», la filo, mortinta 1905-04-29: Apart. 927 estas de Federico" if "Villareal" in name else "")
                else: label, v = "", g
            elif group == "Esperantista Lingva Komitato" and "Simon" in name and not label: label, v, how = "otto-simon", "line", "mana legado (Ezri, 2026-12-22)"
            if not label and (y, p, name) in HAND: label, how = HAND[(y, p, name)]; v = "line"
            if label:
                c = MOD.get(ctry, ctry.title()) if ctry else ""
                hv, s2 = S2.second(label, full, y, " | ".join(rest), how, country=c or None, town=tn)
                if hv: label, v = "", hv
        if ruled: label, v, s2, how = ruled[0], "line", "", "mana legado (Ezri, 2026-12-22: la adreso kaj la sidloko en la aliaj listoj de la komitato)"
        out.append((y, p, n, ctry, tn, group, role, name, "F" if fem else "", " | ".join(rest), note, cands, label, how, s2.strip("; "), v))
    return out

HITS = ""; HITS_READ = None
CUT = set()   # pages whose lines stand cut in two (1907, 59 and 60, whole again since the chain of 2026-12-24, gutter3)
KEY = {1906: "statistika-parto-a-esperantista-societaro-korektita-gis-la-30a-de-junio-1906", 1907: "statistika-parto-a-esperantista-societaro-konsulejoj-societoj-kaj-gazetoj-30-jun-1907"}
LOW = {"sur", "de", "la", "le", "les", "du", "en", "am", "an", "on", "upon", "in", "del", "di", "da", "apud", "of", "and"}
def townname(t):
    t = re.sub(r"^[a-z]\s+(?=[A-Z])", "", t); t = re.sub(r"\s*,\s*\w$", "", t); t = {"Long Wy": "Longwy", "LONG WY": "Longwy"}.get(t, t); t = t.title() if t.isupper() else t
    return re.sub(r"[^\W\d_]+", lambda m: m.group(0).lower() if m.start() and m.group(0).lower() in LOW else m.group(0), t)
AFF = re.compile(r"\s*\(\s*(?:[Pp]arte\s+)?(?:[A-ZΑ-ΩА-Я0-9l§]{1,2}\s?[.,']?\s*,?\s*){2,6}\)?.*$|\s*\(\s*G[eE]rmana Esperantista Societo\).*$|\s+(?:[SBHAG]\.\s?){1,2}(?:F\.|P\.|E\.|L\.)[^«]*$")
TAILS = re.compile(r"\s*(?:[.,]\s*)?(?:\s[-–—]\s*F\b|(?:\s|(?<=\.))[-–—](?:\s|$)|\bS\.\s*,|\bSekr\b|\bV\.\s*Pr\b|\bvia\s|\bnue\b|\bsekretario\b|\bChurch St\b|\bcastle$|\be road\b|\btuto$|\bcistoj\b|\bbro\b|\bInternacia la$|\bNov(?:embro)?\b|\bnovembro\b|\ben\s+1\d{3}|\(NORD\)|H[ôo]tel de Ville|\s1\d{3}\b).*$")
KNOWNWORD = re.compile(r"(?i)\b(?:grou?p\w*|grupo|klubo?|club|societ\w*|soci[ée]t[ée]\w*|society|asocio|association|sekcio|section|unuiĝo|union|ligo|federacio|rondo|verein|förening|\w*förening|centre|komitato|instituto|kurso|kunvenoj|stelaro|amikaro|pacifisto|stelo|rondeto)\b")
SOC_READ = {"“Pacifisto” Internaeia. Societo Esperantista Paco": "“Pacifisto”, Internacia Societo Esperantista de Paco", "Pacifisto Internaeia. Societo Esperantista Paco": "“Pacifisto”, Internacia Societo Esperantista de Paco", "Holanda Soeiete Esperantista “La estonto estas nia”": "Holanda Societo Esperantista “La estonto estas nia”", "Esperanto fĉrening": "Esperanto förening",
            "Batiey Grammar School Esperantista Grupo": "Batley Grammar School Esperantista Grupo", "Administracia Sekcio de l'Grupo Pariza": "Administracia Sekcio de la Grupo Pariza", "Administracia Sekcio de l’Grupo Pariza": "Administracia Sekcio de la Grupo Pariza",
            "Schauflergasse, 6 kaj Esperanta Klubo Wien XIII-2": "Esperanta Klubo", "Grupo Esperantista de la Kastelo de 1l’Popolo kaj de la Universatoj popolaj": "Grupo Esperantista de la Kastelo de l’popolo kaj de la Universatoj popolaj", "Esperanta Societo Zuriña": "Esperanta Societo",
            "The “Hull Esperanto Society”": "The Hull Esperanto Society", "Esperantista Klubo de la Terkultura Kolegio de Massachus sets": "Esperantista Klubo de la Terkultura Kolegio de Massachussets", "Klubo Esperantista Fine ĝi venko": "Klubo Esperantista “Fine ĝi venko”", "Esperantista Klubo de Brenest": "Esperantista Klubo de Brenets"}
DOUBT = re.compile(r"(?i)^(?:instituto|filio|federacio|klubo|societo|society|grupo|union|stelo|knabina kolegio|freienstrasse|esp\W+pariza|norda afriko|internacia societo(?: de septembro)?|l klubo|grupo\s+(?:[A-Z]\W+){2,}[A-Z]?)\W*$|\bFr\. ")
def society(g):
    """The society as printed, the affiliation's letters and whatever ran on after the name left out; where in doubt «la Esperanto-grupo» (Ezri 16:34)."""
    g = re.sub(r"[{}·|]", "", g).strip(" .,;"); g = re.sub(r"\s+([.,)])", r"\1", re.sub(r"\(\s+", "(", g)); g = "«" + g if "»" in g and "«" not in g.split("»")[0] else g; g = re.sub(r"«\s*([^«»]*?)\s*»", r"“\1”", g); g = re.sub(r"\.\s+“", " “", re.sub(r"”\s+,", "”,", g)); g = re.sub(r"\s*‘.*$", "", g); g = re.sub(r"[«»]\s*", "", g)
    for _ in range(2): g = TAILS.sub("", AFF.sub("", g)).strip(" .,;:-")
    g = re.sub(r"\s*\([^)]*$", "", g); g = re.sub(r"\s*\([^)]{19,}\)\s*$", "", g); g = re.sub(r"^([^(]*)\)$", r"\1", g).strip(" .,;:-"); g = re.sub(r"\s+", " ", g); g = re.sub(r"(“[^”]*)$", lambda m: m[1] + "”", g); g = SOC_READ.get(g, g)
    g = re.sub(r"\s+[A-ZΑ-Ω]$", "", g)
    g = re.sub(r"^“([^“”]*)”$", r"\1", g)   # a name wholly in quotation marks wants no second pair
    plain = re.fullmatch(r"(?i)(?:(?:esperantista|esperanta|loka)\s+(?:grou?po|grupo|grupe)|(?:grou?po|grupo|grupe|groupe)\s+esp[ée]rantist[aeo]|grupo)\W*", g)
    if not g or plain or DOUBT.match(g) or re.search(r"[:;\d]|&", g) and not re.search(r"^“", g) or re.match(r"[a-zĉĝĥĵŝŭ]", g) or not KNOWNWORD.search(g) or len(g) > 110: return "la Esperanto-grupo"
    return f"«{g}»"
_J = {}
def quoted(y, p, n, name, lk, note):
    """(PDF, line, the quotation): from the person's own name on, twelve words, over the line's end; None where the name is not found again."""
    if y not in _J: _J[y] = [(q, k, x.strip()) for q, L in PL[y].items() for k, x in L if x.strip()]
    J = _J[y]; i = next((k for k, x in enumerate(J) if x[0] == p and x[1] >= n), None)
    if i is None: return None
    W = lambda w: r"(?:-\s+)?".join(re.escape(c) for c in w); ws = [w for w in re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", name)]
    if not ws: return None
    long_ = max(ws[-2:] if len(ws) > 1 else ws, key=len); sep = r"[\s\W]{0,8}"
    pats = ([W(ws[-1]) + sep + sep.join(map(W, ws[:-1]))] if lk and len(ws) > 1 else []) + ([sep.join(map(W, ws))] if not note else []) + [r"(?<![^\W\d_])" + W(ws[-1]) + r"(?![^\W\d_])", W(long_)]
    for back in (0, 2):
        seg = J[max(0, i - back):i + 8]; s, at = "", []
        for q, k, x in seg: at.append((len(s), q, k)); s += x + " "
        for pt in pats:
            m = re.search(pt, s.translate(ALIKE))
            if m:
                q, k = next((q, k) for o, q, k in reversed(at) if o <= m.start())
                return q, k, re.sub(r"\s+", " ", re.sub(r"[{}·]", "", " ".join(s[m.start():].split()[:12])))
    return None
def facts(out):
    lines, seen = [], set(); lost = []
    for y, p, n, ctry, tn, group, role, name, w, rest, note, cands, label, how, s2, v in out:
        if v != "line": continue
        head, _t, hp = DX.profile(label); date = ITEMS[y][3]; tn = townname(tn); shown = DX.clean_name(name) or name; lkm = group == "Esperantista Lingva Komitato"
        q_ = quoted(y, p, n, name, lkm, note)
        if q_: p, n, anc = q_
        else: lost.append((y, p, n, name)); anc = re.sub(r"[{}·]", "", " ".join(next((t for k, t in PL[y].get(p, []) if k == n), "").split()[:14]))
        thin = how.startswith("la inicialoj") and len(how.split()) == 3
        conf = (f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «Korektita ĝis la 30a de junio {y}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧" + (f"; {s2}" if s2 else "") + (f"; ⟦{note} de la sama libro⟧" if note else "") + ")")
        tail = f"· {anc} · {KEY[y]}, PDF {p}, l. {n}"
        if lkm and label == "villareal": shown = "Federico Villareal"
        elif lkm and name in LK_RULED: shown = LK_RULED[name][1]
        if lkm: kind, say = "ofico: membro, Lingva Komitato", f"{shown} estas membro de la Esperantista Lingva Komitato" + (" ⟦presite «Ernesto», la filo, mortinta 1905-04-29⟧" if label == "villareal" else "")
        elif role == "konsulo": kind, say = f"ofico: esperantista konsulo, {tn}", f"{shown} estas esperantista konsulo en {tn}"
        else: so = "la Esperanto-grupo" if (y, p) in CUT else society(group); kind, say = f"ofico: {role} de {so}, {tn}", f"{shown} estas {role} de {so} en {tn}"
        if (y, label, kind) in seen: continue
        seen.add((y, label, kind)); lines.append(f"- $$$ {hp} **{date}** · {{{kind}}} · {say}. {tail} · [G] · {conf}")
        pieces = [{"prof": "profesoro", "inst": "instruisto"}.get(x.lower(), re.sub(r"^prof\. ", "profesoro ", x)) for x in (z.strip(" .;:") for z in rest.split(" | ")) if x]; trade = [x for x in pieces if TRADEW.search(x) and not re.search(r"\d", x) and not STREET.search(x) and len(x) < 60]
        if lkm: addr = rest; home = tn; street = bool(re.search(r"\d", rest))
        else:
            a = [x for x in pieces if x not in trade]; street = any(re.search(r"\d", x) for x in a) and any(STREET.search(x) or re.search(r"[A-ZÀ-Ž][a-zà-ž]{3}", x) for x in a); addr = ", ".join(a)
            i = max([k for k, x in enumerate(a) if re.search(r"\d", x) or STREET.search(x)] or [-1]); after = [x for x in a[i + 1:] if re.fullmatch(r"[A-ZÀ-Ž][\wÀ-ž' -]{2,30}", x) and S2.fold(x) in S2.TOWN]; home = after[0] if after else tn
        if street and (y, p) not in CUT and len(addr) < 140 and not re.search(r"—|Societo|Klubo|Grupo|B\. E\. A", addr) and (y, label, "loĝado", home) not in seen and not re.search(r"[|\x01]|Sekr|Kas\b|Membr", addr):
            seen.add((y, label, "loĝado", home)); lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {home}}} · {shown} loĝas ĉe {re.sub(r'[{}·]', '', addr)}{'' if home in addr else f' ({home})'}. {tail} · [?] · {conf}")
        for o in dict.fromkeys(trade[:2]):
            if (y, label, "profesio", o) in seen: continue
            seen.add((y, label, "profesio", o)); lines.append(f"- $$$ {hp} **{date}** · {{profesio: {re.sub(r'[{}·]', '', o)}}} · {shown} estas {re.sub(r'[{}·]', '', o)}. {tail} · [?] · {conf}")
    print("quotations that do not find the name again:", len(lost), lost[:12])
    return lines
PL = {}
def main():
    global HITS, HITS_READ
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true"); ap.add_argument("--jobs", type=int, default=9); ap.add_argument("--check", action="store_true"); ap.add_argument("--show", nargs=2, metavar=("YY", "PDF"))
    ap.add_argument("--out", help="another folder for what --write makes (a trial)"); a = ap.parse_args()
    if a.show:
        for r in read(1900 + int(a.show[0]))[0]:
            if r[1] == int(a.show[1]): print(f"{r[2]} {r[3]} | {r[4]} | {r[5][:46]} | {r[6]} | «{clean_name(r[7])[0]}» | {r[8]}")
        return
    if a.check:
        key = lambda t: re.sub(r"[^a-z]", "", fold(t)); near = lambda x, y: x == y or (min(len(x), len(y)) >= 4 and (x in y or y in x or difflib.SequenceMatcher(None, x, y).ratio() >= 0.8))
        R = [(key(clean_name(r[7])[0]), key(r[4])) for r in read(1906)[0]]; ix = index(); got = own = 0
        for s, _br, tw, _n in ix:
            k = key(s); h = [t for q, t in R if k and (k in q or near(k, q[-len(k):]))]; got += bool(h); own += any(near(t, key(tw)) or t[:5] == key(tw)[:5] for t in h)
        print(f"the index of 1906: {len(ix)} entries, the surname read {got}, in its own town {own}"); return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --check, or --show)")
    HITS, d = a.hits, a.out or D; outs = {k: os.path.join(d, f) for k, f in (("ret", f"facts-return-{a.tag}-societaro.md"), ("tsv", f"societaro-{a.tag}.tsv"), ("rev", f"SOCIETARO-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    import gc, multiprocessing as mp
    HITS_READ = OJ.load_hits(HITS, [ITEMS[y][0] for y in ITEMS]); [m._gz() for m in {id(m): m for m in (DX, getattr(OJ, 'DX', DX), getattr(S2, 'DX', DX))}.values() if hasattr(m, '_gz')]; gc.freeze()   # both read once, for every worker
    R = list(rows()); pg = collections.defaultdict(list)
    for i, r in enumerate(R): pg[(r[0], r[1])].append((i, r))
    B = sorted(pg.values(), key=len, reverse=True)   # a page at a time, the fullest first
    with mp.get_context("fork").Pool(max(1, a.jobs)) as pool: res = pool.map(work, [[r for _i, r in b] for b in B], chunksize=1)
    out = [x for _i, x in sorted((i, x) for b, xs in zip(B, res) for (i, _r), x in zip(b, xs))]
    for y in ITEMS: PL[y] = DX.page_lines(ITEMS[y][0])
    lines = facts(out); msg = []
    k = lambda h: "la urbo" if h.startswith("la urbo") else "la antaŭnomo" if h.startswith("la persona") else "mana legado" if h.startswith("mana") else "unu inicialo kun dua signo" if len(h.split()) == 3 else "pluraj inicialoj"
    for y, l in ((1906, 0), (1907, 0), (1907, 1)):
        E = [r for r in out if r[0] == y and (r[5] == "Esperantista Lingva Komitato") == bool(l)]; J = [r for r in E if r[15] == "line"]
        msg.append(f"{y}{', the Lingva Komitato' if l else ''}: {len(E)} entries, {len(J)} joined to {len({r[12] for r in J})} profiles, by " + ", ".join(f"{x} {n}" for x, n in collections.Counter(k(r[13]) for r in J).most_common()) + f"; a surname alone printed {sum(' ' not in r[7] for r in J)}; "
                   + ", ".join(f"{x} {n}" for x, n in collections.Counter(re.sub(r"\(†\d+\)", "(†)", r[15]) for r in E if r[15] != "line").most_common()))
    msg.append(f"lines {len(lines)}: " + ", ".join(f"{x} {n}" for x, n in collections.Counter(re.search(r"\{(\w+)", l).group(1) for l in lines).most_common())); print("\n".join(msg))
    if not a.write: print("(dry run: --write to write)"); return
    os.makedirs(d, exist_ok=True)
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(["year", "pdf", "line", "country", "town", "group", "role", "name as printed", "woman", "the rest", "note", "roster hits (borne out by)", "stem", "how", "second sign", "verdict"]); w.writerows(out)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-societaro.md\n\n`[Written by tools/esperantista-societaro-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the societies' committees and the consulates of the Centra Oficejo's Esperantista Societaro to 30 June 1906 and to 30 June 1907, and the Lingva Komitato of 1907; roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n" + "\n".join(lines) + "\n")
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Esperantista Societaro of 1906 and 1907, read by tool ({a.tag})\n\n`[GENERATED by tools/esperantista-societaro-extract.py. Do not hand-edit — re-run it.]`\n\n" + "".join(f"- {m}\n" for m in msg))
        for t, f in (("The Lingva Komitato of 1907, every entry", lambda r: r[5] == "Esperantista Lingva Komitato"), ("Joined on a surname alone and its town", lambda r: r[15] == "line" and " " not in r[7]), ("Card persons held for a hand reading", lambda r: "karta" in r[15]), ("Held: other", lambda r: r[15].startswith("held") and "karta" not in r[15])):
            E = [r for r in out if f(r)]; fh.write(f"\n## {t}: {len(E)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4] or '—'} · {r[6]} · «{r[7]}» · {r[9][:80] or '—'} · {r[12] or '—'} · {r[13] or r[15]}\n" for r in E))
    print("written:", ", ".join(outs.values()))
if __name__ == "__main__": main()
