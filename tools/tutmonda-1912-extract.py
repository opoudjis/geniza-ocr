#!/usr/bin/env python3
"""The *Tutmonda Jarlibro Esperantista* of 1912 and 1913-1914 and its *Aldono* (Esperantista Centra Oficejo, Paris; Gallica)
read by tool: their delegates, vice-delegates and sub-delegates of U. E. A., town by town (runbook D4c; the editor
2026-11-18 22:0x).

    tools/tutmonda-1912-extract.py --hits HITS.tsv --tag TAG [--vols 1912,1913,1913a] [--show PDF] [--write]
                                   [--part delegitoj|grupoj]

The pages are the *Oficiala Jarlibro*'s format (the directory survey's family 5) in another hand: a town line with its
region and a geographic code in brackets («Pesnes (Saone-et-Loire) (44.43).»), a line or two describing the town, the
groups («Esp. Grupo (S. F. P. E.). — Pr. : …; sek. : …»), then the delegates, SEVERAL TO A LINE («D. : Frechet; V. D. :
Issaly.»). The Gallica OCR leaves junk in both margins («IR Pesnes …», «… Grande Rue. = SA A») and misreads the codes
(«8. D.» for S. D.). So a pre-pass finds the town lines and the role codes wherever they stand on the line, splits a line
of several roles into one a role, drops the margin junk, the towns' descriptions and the groups' lines, and hands the
lines to tools/oficiala-jarlibro-extract.py's own parse, join and guards (an exact strong hit on the printed surname,
borne out by the profile; else held, into the review). The town headings the OCR lost are put back from Miles's vision
reads (LOST_PUT, LOST_SET, LOST_CARRY; round 8, 2026-11-20). Lines: {ofico: delegito / vicdelegito / subdelegito de U. E.
A., ‹town›}, {loĝado: ‹town›} with the printed address, {profesio: …}; dated by the volume's own correction date (the
Aldono by its year). --part grupoj (2026-11-20) reads the groups' officers instead (presidents, secretaries, treasurers:
group_entries, group_officers, groups_main below), {ofico: prezidanto, ‹group› en ‹town›}. Writes, with --write, refusing
to overwrite:
  dowse/tutmonda-jarlibro-1912-1913/facts-return-TAG-delegitoj.md   (the lines, for the assembler)
  dowse/tutmonda-jarlibro-1912-1913/delegitoj-TAG.tsv               (every person line parsed, with its verdict)
  dowse/tutmonda-jarlibro-1912-1913/DELEGITOJ-REVIEW-TAG.md         (the counts, the held, the lines the parse did not know)
  (with --part grupoj: facts-return-TAG-grupoj.md, grupoj-TAG.tsv, GRUPOJ-REVIEW-TAG.md)
Without --write it prints the counts. Ezri, 2026-11-18."""
import argparse, collections, csv, importlib.util, os, re, sys, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(spec); spec.loader.exec_module(OJ)
DX = OJ.DX
D = os.path.join(G, "dowse", "tutmonda-jarlibro-1912-1913")
# the delegates' pages (the page map of 2026-11-18: the towns from the first continent to the last before «Korespondantoj»)
# and the date each volume gives itself
VOLS = {"1912": ("TutmondaJarlibro_1912_bpt6k938551d", 61, 224, "1912-07-01", "Korektita ĝis la 1a de Julio 1912"),
        "1913": ("TutmondaJarlibro_1913_bpt6k938552s", 105, 289, "1913-08-15", "Korektita ĝis la 15a de Aŭgusto 1913"),
        "1913a": ("TutmondaJarlibro_1913_bpt6k9385535", 18, 99, "1914", "Aldono al la Tutmonda Jarlibro Esperantista 1913-1914, Paris 1914")}
# a town line: the town, its region in brackets, an optional second bracket («Puy-en-Velay (Le) (Haute-Loire)»), the
# geographic code («(44.43)», «(43.71)», «(412.72)»); a town line printed without the code is read only on a line that
# holds nothing else
# (round 3, 2026-11-19, the sample r4t: a stop between the brackets, «Oban (Argyll). (Skotlando) (41.38).»; a code cut to
# one figure by the OCR, «Hamilton (Skotlando) (4).»)
TOWNX = re.compile(r"(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’.\- ]{1,40}?)\s*\((?P<where>[^()\d]{2,60})\)\.?\s*(?:\((?P<second>[^()\d]{2,40})\)\s*)?\((?P<code>\d{1,4}(?:\s?[.,]\s?\d+)*)\)\s*\.?")
TOWNCODE = re.compile(r"^(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’.\- ]{1,40}?)\s*\((?P<code>\d{2,4}(?:\s?[.,]\s?\d+)*)\)\s*\.?$")
TOWNBARE = re.compile(r"^(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’.\- ]{1,40}?)\s*\((?P<where>[A-ZÀ-Ž][^()\d:;]{3,60})\)\s*\.?$")
# a role code anywhere on the line, the OCR's «8.» for «S.»; and an office («E.-O. :»)
RC = re.compile(r"(?<![\wÀ-ž'’])(?P<code>V\s?\.?[\s\"“”„'’]*D|S\s?\.\s?D|8\s?\.\s?D|D)\s?\.?\s?[:;]\s*")
# (the hyphen optional, «E.O. : V. Doleja], 15, r. des Deux-Marchés» ran into Balsiger's address: round 3, the sample r4t)
OFFX = re.compile(r"(?<![\wÀ-ž])E\s?\.?\s?-?\s?O\s?\.?\s?[:;]\s*")
# the particles a town may begin with, kept when the margin's junk is cut
PART = {"Le", "La", "Les", "L'", "St", "St.", "Ste", "Ste.", "San", "Santa", "Sta", "De", "Den", "Bad", "Al", "El", "Ny", "Am", "Rio", "Port", "Porto", "Nova", "Novo", "Alt", "Neu",
        "Los", "Las", "New", "Nov", "Sao", "São", "Fort", "Mt", "Mt.", "Lac"}   # (round 3: «Los Angeles» read «Angeles»)   # (Rio: «Rio de Janeiro», 2026-11-19)

# (2026-12-08da: «a Mac Minnville (Or.)» lost «Mac» as margin junk, «Minnville») a town's prefix is no junk
PART |= {"Mac", "Mc", "New", "Fort", "Ft", "Mont", "Mt", "Saint", "Sankt", "Los", "Las"}

def ocr_digits(name, head):
    """(2026-12-08da: «A. L0ffler» shown as «A», the word with a figure left out by clean_name) a word with a figure that is the
    profile's surname once its figures are read as letters (0 o, 1 l, 5 s) is written as the profile spells it, «Löffler»."""
    import names_register as NR
    sur = re.sub(r"\s*\(.*", "", head or "").split()[-1] if head else ""
    if not sur: return name
    def fix(w):
        if not re.search(r"\d", w): return w
        c = w.translate(str.maketrans("015", "ols"))
        return sur.title() if NR._fold(c.strip(".,;:")) == NR._fold(sur) else w
    return " ".join(fix(w) for w in name.split())

def junk_tok(w):
    """A margin token: marks only, capitals of four letters or fewer, small letters of two or fewer, a figure (marks before
    or after allowed: «„ATOJ», the repair of 2026-11-19, Saint Gallen's heading behind it)."""
    c = re.sub(r"^[\W_]+|[\W_]+$", "", w)
    if c != w and (not c or re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ]{1,4}|[a-zà-ž]{1,2}|\d{1,2}", c)): return True
    return bool(re.fullmatch(r"[\W_]+|[A-ZÀ-ŽĈĜĤĴŜŬ]{1,4}[\W_]*|[a-zà-ž]{1,2}[\W_]*|\d{1,2}[\W_]*|[A-ZÀ-Ž][a-zà-ž]{1,2}[,:;]?", w))

def lstrip_junk(s):
    ws = s.split()
    while ws and junk_tok(ws[0]) and ws[0].rstrip(".") not in PART and len(ws) > 1: ws.pop(0)
    return " ".join(ws)

def rstrip_tail(s):
    """The junk after a person's last full stop («… Grande Rue. = SA A», «… instruistino. Le DINA»): cut, where every token
    after the stop is margin-like; a «;» or «,» at the end is left off."""
    s = s.strip()
    m = re.search(r"\.(?=\s)([^.]*)$", s)
    if m and m.group(1).strip() and all(junk_tok(w) or len(w) <= 4 for w in m.group(1).split()): s = s[:m.start() + 1]
    return s.strip(" ;,")

# THE ALDONO'S CORRECTED TOWN (the repair round 2, 2026-11-19, the changed-lines sample r3t: Pascale under Rosario for Cordoba,
# Tullo under Dunstable for Edinburgh): the Aldono 1913-1914 heads a correction by the town's name and a stop alone, behind the
# margin's marks («“Cordoba. : EII», «eu A “Edinburgh. E.»), no region and no code; taken only where the gazetteer knows it
ALDONO = VOLS["1913a"][0]
TOWNDOT = re.compile(r"[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’\- ]{2,40}\.")
_js = importlib.util.spec_from_file_location("jm", os.path.join(ROOT, "tools", "jarlibro-members.py"))
JM = importlib.util.module_from_spec(_js); _sv = sys.argv; sys.argv = ["x"]
try: _js.loader.exec_module(JM)
finally: sys.argv = _sv
def aldono_town(s):
    # (the margin's junk and a colon before the town, «Oo. : Juiz de Fora. a A |»: round 3, the sample r4t; a role code
    # before the colon is a person's line, never a town's)
    m = re.match(r"^\s*(\S{1,3})\s*[:;]\s*", s)
    if m and not RC.match(s.strip()): s = s[m.end():]
    ws = lstrip_junk(s).split()
    while len(ws) > 1 and (junk_tok(ws[-1]) or len(ws[-1]) <= 3): ws.pop()
    c = re.sub(r"^[\W_]+", "", " ".join(ws)).rstrip(" :;")
    if not TOWNDOT.fullmatch(c) or re.search(r"\d|Paĝo|Sek|Pr\b|Korektu", c): return ""
    return c[:-1] if JM.town_anywhere(c[:-1]) else ""

# THE LOST TOWN HEADINGS, READ BY VISION (round 8, 2026-11-20; the editor 2026-11-19 17:0x
#): the 186 entries of round 6's LOST-HEADINGS-2026-11-19r6.tsv, each a delegate whose town heading the
# OCR lost, so the parse carried the town before; Miles's vision reads vr52 give the heading as printed
# (ocr/runs/TUTMONDA-1912-LOST-HEADINGS-VISION-2026-11-20-vr52.tsv, verbatim in OCR-VISION-TRANSCRIPTIONS-2026-11-20-vr52.md).
# A heading read is put into the prepass just before the delegate's line, so the vice- and sub-delegates under it follow it to
# the next heading; an entry with no heading on its page («above the page»: the town is the page before's, which the reader
# did not see), or under a territory's or a country's heading, has its town set here: named where vision states it, else
# none (held: sen urbo), never a town guessed («presumably Amsterdam», «very likely Washington»)
LOSTH = os.path.join(G, "ocr", "runs", "TUTMONDA-1912-LOST-HEADINGS-VISION-2026-11-20-vr52.tsv")
LOST_TOWN = {("1912", "123", "6129"): "Gibraltar", ("1913", "183", "7895"): "Gibraltar",   # under the territory heading GIBRALTAR (46.82)
             ("1913", "152", "5762"): "Praha"}                                              # «Praha, continued from the previous page»
# (round 8b, 15:3x: an entry above its page's first heading is under the page before's last town, and the prepass carries
# that one, the inserted headings included; vision's «differs» there only says it had no heading to compare. The carry
# stands where it fits vision's country and the alphabet, the join still borne out by the profile: Gand, Barrow-in-Furness,
# Spa, Cadiz (before Calafell); Hoffmeister and Levinson (before Hanau) are left to the parse, which carries no town across
# that page and holds them, as in round 7 (Hamburg-Altona the page before's last heading, but one lost at its foot not
# ruled out). Held, sen urbo: Nutters (Viggiu, in the Dutch
# section), Kimel (Rumanujo's national entry), Guimont (Utopia, the text names Washington), Roqué (Noya, the line above
# «Geron provinca Esp. Ligo»))
LOST_CARRY = {("1912", "107", "5138"), ("1912", "110", "5304"), ("1913", "167", "6657"), ("1913", "232", "11312"),
              ("1913", "232", "11313"), ("1913", "248", "12364")}
def heading_line(h):
    """A heading as vision printed it, as the prepass writes a town line; None where it is no heading."""
    h = re.sub(r"\s+", " ", h).strip()
    if not h or h[0] == "(" or re.match(r"(?i)none\b|no town heading", h): return None
    m = TOWNX.search(h)
    if m: return f"{lstrip_junk(m.group('town')).strip(' .,')} ({(m.group('second') or m.group('where')).strip(' ,.')})."
    m = TOWNCODE.match(h)
    if m: return f"{m.group('town').strip(' .,')} (sen regiono)."
    m = TOWNBARE.match(h)
    if m: return f"{m.group('town').strip(' .,')} ({m.group('where').strip(' ,.')})."
    # (the forms none of the three reads: «Ponce.», «Annapolis (Md.).», «Dubrobnik-Raguza (Dalmatio) (43.69.)», «Omsk 5(7).»,
    # «Plovdiv (aŭ Philippopoli)»: the town before the first bracket or figure)
    t = re.split(r"\s*[()]|\s+\d", h)[0].strip(" .,")
    return f"{t} (sen regiono)." if t else None
def lost_headings():
    """({(item, pdf, line): the heading line put before it}, {(vol, pdf, line): the town set, "" for none})."""
    put, town = {}, {}
    if not os.path.exists(LOSTH): return put, town
    for r in csv.DictReader(open(LOSTH, encoding="utf-8"), delimiter="\t"):
        k = (r["vol"], r["pdf"], r["line"])
        hl = heading_line(r["town heading as printed"]) if r["position"] == "under the heading" else None
        if k in LOST_CARRY: continue
        if k in LOST_TOWN: town[k] = LOST_TOWN[k]
        elif hl: put[(VOLS[r["vol"]][0], r["pdf"], r["line"])] = hl
        else: town[k] = ""
    return put, town
LOST_PUT, LOST_SET = lost_headings()

def prepass(item):
    """{pdf: [(line no., line)]}: the town lines as «Town (Region).», the persons one a line as «D : …», «VD : …», «SD : …»,
    «E.-O : …», a wrapped line after a person not yet closed by a full stop; nothing else. A lost heading read by vision
    (LOST_PUT) goes in before its delegate's line."""
    out = {}
    for p, lines in DX.page_lines(item).items():
        keep, open_person = [], False
        # (ROUND 4: a bare «Town.» heading in any volume where the town's description follows within two lines, «Idaho
        # Springs. Kk.» then «En ŝtato …», and no person's line is open: the description, not the gazetteer, tells a heading
        # from a wrapped address's own line, «Boisson.», «Pilar.»; the second-«D» check, 15:5x)
        DESC = re.compile(r"loĝantoj|\bEn (?:ŝtato|provinco|departemento|gub\.|regiono|distrikto|kantono|graflando)\b|\bSur (?:rivero|lago|insulo|maro)\b|ĉefurbo|haveno")
        def bare_heading(i, s_):
            ws = lstrip_junk(re.sub(r"^\s*\S{1,3}\s*[:;]\s*", "", s_)).split()
            while len(ws) > 1 and (junk_tok(ws[-1]) or len(ws[-1]) <= 3): ws.pop()
            c = re.sub(r"^[\W_]+", "", " ".join(ws)).rstrip(" :;")
            if not TOWNDOT.fullmatch(c) or re.search(r"\d|Paĝo|Sek|Pr\b|Korektu|Esp\b", c) or c.isupper() or len(c.split()) > 4: return ""
            if re.fullmatch(r"(?i)(?:surfaco|loĝantoj|ĉefurbo|haveno|komerco|industrio|provinco|regiono|insulo|lando)\.", c): return ""
            # (the description before any person's line: «Craigie.», a group's address, had Cowie's «D. :» line and then
            # the next town's description below it)
            for _m, x in lines[i + 1:i + 3]:
                if RC.search(x): return ""
                if DESC.search(x): return c[:-1]
            return ""
        # (2026-12-08da) a heading the OCR lost whole: a town's description («… 6000 loĝantoj») after a group or person, with
        # no heading since the last description: the town unknown, «[sen nomo]», its entries held, not given the town before
        # (Padilla's group in a town of Bío-Bío went under Melipilla)
        desc_seen, content, klen = False, False, 0
        for i_, (n, l) in enumerate(lines):
            if len(keep) != klen and TOWNL.match(keep[-1][1]): desc_seen, content = False, False
            hl = LOST_PUT.get((item, str(p), str(n)))
            if hl: keep.append((n, hl)); open_person = False
            s = re.sub(r"\s+", " ", l.replace("^", "")).strip()
            klen = len(keep)
            if not s: continue
            # (2026-12-08da: «Barnaul (B74).» missed, Zorin under Yokosuka) a town's code with the OCR's letters among its
            # figures read as figures, where it holds one figure at least
            s = re.sub(r"\(([\dBOSIl]{2,4}(?:\s?[.,]\s?[\dBOSIl]+)*)\)", lambda k: "(" + k.group(1).translate(str.maketrans("BOSIl", "80511")) + ")" if re.search(r"\d", k.group(1)) else k.group(0), s)
            # (only where the description comes straight after a group's or a person's line, and no country's heading in
            # capitals, «KAP-LANDO (687).», «INSULO MAURICO», came between: the first run marked 120 such gaps, most of them a
            # country's own description or a column's interleaving)
            if re.search(r"^\W*[A-ZĈĜĤĴŜŬ'’-]{3,}(?: [A-ZĈĜĤĴŜŬ'’-]{2,}){0,3}\s*\(\d", s): desc_seen, content = False, False
            elif re.search(r"\d[\d ]*\s*loĝantoj", s) and not TOWNX.search(s):
                if desc_seen and content: keep.append((n, "[sen nomo] (sen regiono).")); klen = len(keep)
                desc_seen, content = True, False
            else: content = bool(desc_seen and (RC.search(s) or re.search(r"\bEsp\.|Grupo|Societo|\bPr\s?\.", s)))
            m = TOWNX.search(s)
            if m:
                town = lstrip_junk(m.group("town")).strip(" .,")
                where = m.group("second") or m.group("where")
                keep.append((n, f"{town} ({where.strip(' ,.')}).")); open_person = False
                s = s[m.end():]
            # (round 4 tried the bare «Town.» heading in the main volumes too, and took it back: a wrapped address's own line,
            # «Boisson.», «Pilar.», «Carouge.», «Babinec.», passed the gazetteer; 15 entries moved wrongly. The Aldono only)
            elif item == ALDONO and aldono_town(s):
                keep.append((n, f"{aldono_town(s)} (sen regiono).")); open_person = False; continue
            # (bare_heading(i_, s) is NOT USED: tried in round 4 and taken back, as many wrong towns as right, «Ledru-Rollin»,
            # «Metalurgio», «Schmetz», «Bloore» beside Rahova, Køge; the lost headings go to vision requests)
            else:
                b = lstrip_junk(s)
                # a town with its code and no region («Colombo (54.87).»; a country's or an island's heading in capitals,
                # «CEYLON INSULO (54.87).», is not a town)
                # (the margin's tokens after the code cut one by one, «Arrezzo (45.57). seĝo F», the repair of 2026-11-19)
                ws_ = b.split()
                while len(ws_) > 1 and not re.search(r"\(\d", ws_[-1]) and (len(ws_[-1]) <= 4 or junk_tok(ws_[-1])) and re.search(r"\(\d[\d., ]*\)", " ".join(ws_[:-1])): ws_.pop()
                mc = TOWNCODE.match(re.sub(r"\s+\S{1,4}$", "", " ".join(ws_)) if not re.search(r"\)\.?$", " ".join(ws_)) else " ".join(ws_))
                if mc and not re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ .-]+", mc.group("town")):
                    keep.append((n, f"{mc.group('town').strip(' .,')} (sen regiono).")); open_person = False; continue
                # (the margin's tokens after the bracket cut one by one, «Cupar (Skotlando, Pife). I A,»: round 3, the sample r4t)
                wb = b.split()
                while len(wb) > 1 and not re.search(r"\)\.?$", wb[-1]) and (len(wb[-1]) <= 4 or junk_tok(wb[-1])) and re.search(r"\([^()]+\)", " ".join(wb[:-1])): wb.pop()
                mb = TOWNBARE.match(" ".join(wb) if re.search(r"\)\.?$", " ".join(wb)) else re.sub(r"\s+\S{1,4}$", "", b))
                if mb and ":" not in b and not re.search(r"\bEsp\.|Grupo|Societo", b):
                    keep.append((n, f"{mb.group('town').strip(' .,')} ({mb.group('where').strip(' ,.')}).")); open_person = False; continue
                # (A TOWN AND ITS CODE BEHIND A SHORT JUNK PREFIX the margin strip cannot take, «pens. ; LL | Habana (799.44). - ==
                # EAS»: J. M. de Villa fell under Caibarien, then Guantanamo; round 3, 2026-11-19, Miles's harvest check of 12:0x.
                # A line with a role code or an office is a person's, never a town's)
                # (round 4: «=» marks before the town too, «= ; = Sidi-bel-Abbes (652). pirato»: the second-«D» check, 15:5x)
                ms = re.search(r"(?:^|[|;:=]\s*)(?:[=~\-\"“„*]+\s*)*(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’\-]{2,}(?: (?:de |del |la )?[A-ZÀ-Ž][\wÀ-ž'’\-]+){0,2})\s*\((?P<code>\d{2,4}(?:\s?[.,]\s?\d+)*)\)", s)
                if ms and ms.start("town") <= 16 and not ms.group("town").isupper() and not RC.search(s) and not OFFX.search(s) and not re.search(r"\bEsp\.|Grupo|Societo", s):
                    keep.append((n, f"{ms.group('town')} (sen regiono).")); open_person = False; continue
            marks = sorted([(x.start(), x.end(), "E.-O") for x in OFFX.finditer(s)] +
                           [(x.start(), x.end(), OJ.code_of(x.group("code").replace("8", "S"))) for x in RC.finditer(s)])
            # a code inside another's span (the «D» of «V. D.») is the same code
            marks = [mk for i, mk in enumerate(marks) if not any(o[0] <= mk[0] < o[1] for j, o in enumerate(marks) if j != i and o[1] - o[0] > mk[1] - mk[0])]
            if marks:
                for i, (a, b2, code) in enumerate(marks):
                    rest = s[b2:marks[i + 1][0]] if i + 1 < len(marks) else s[b2:]
                    # (THE NEXT TOWN'S HEADING AT THE END OF A PERSON'S LINE, «… Gomer, 52: EIE “Manzanillo (724.4).»: the
                    # person before it, the town after; Puig Mestre fell under Habana; round 3, 2026-11-19)
                    nt = re.search(r"[\s“\"„]([A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’\-]{2,}(?: (?:de |del |la )?[A-ZÀ-Ž][\wÀ-ž'’\-]+){0,2})\s*\((\d{2,4}(?:\s?[.,]\s?\d+)*)\)", rest) if i + 1 == len(marks) else None
                    if nt and nt.group(1).isupper(): nt = None   # (a country's heading in capitals, «PUERTO RIKO (…)», is no town)
                    if nt: rest = rest[:nt.start()]
                    rest = rstrip_tail(rest)
                    if len(re.sub(r"[^A-Za-zÀ-ž]", "", rest)) >= 3:
                        keep.append((n, f"{code} : {rest}"))
                        open_person = not rest.endswith(".")
                    if nt: keep.append((n, f"{nt.group(1)} (sen regiono).")); open_person = False
                continue
            if open_person:
                c = lstrip_junk(s)
                if c and not re.search(r"\bEsp\.|Grupo|Societo|loĝantoj|kilometroj|ĉefurbo", c):
                    # (the next town's heading at the end of a wrapped line too, «52: EIE “Manzanillo (724.4).»: round 3)
                    nt = re.search(r"[\s“\"„]([A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’\-]{2,}(?: (?:de |del |la )?[A-ZÀ-Ž][\wÀ-ž'’\-]+){0,2})\s*\((\d{2,4}(?:\s?[.,]\s?\d+)*)\)", c)
                    if nt and nt.group(1).isupper(): nt = None   # (a country's heading in capitals is no town)
                    if nt:
                        if rstrip_tail(c[:nt.start()]): keep.append((n, rstrip_tail(c[:nt.start()])))
                        keep.append((n, f"{nt.group(1)} (sen regiono).")); open_person = False; continue
                    keep.append((n, rstrip_tail(c))); open_person = not c.rstrip().endswith(".")
                    continue
            open_person = False
        out[p] = keep
    return out

# THE GROUPS' OFFICERS (--part grupoj, 2026-11-20; the QUEUE's «the yearbooks' unread parts» (a), the editor 2026-11-19 17:0x;
# 2026-11-20 16:3x): under each town, before its delegates, its groups, «Esp. Grupo (S. F. P. E.) (F. Nd.). —
# Pr. : Fresnel, 5 r. de la Gare; sek. : Tanquerel, 8, r. Basse.»; the officers by their marks (Pr., Prez., P. the president;
# Vicpr., V. Pr.; Sek.; Kas.; Direktoro; Administranto). «S. :» and «K. :» are the group's seat and its meeting place
# (sidejo, kunvenejo: «S. : 11, Lingen Road», «K. : Mairie du XVIe arr.»), «F. :» its founding, never a person: they end a
# holder, as the delegates' codes do; a «Sek. :» holding an address only («Sek. : 10, rue de la Bourse») is no person either.
# The town: the prepass's town lines before the group, the lost headings read by vision included (a heading inserted at its
# delegate's line takes the groups printed above it since the delegate line before), carried from the pages before. The
# holders, the titles and the join are the Entreprenoj's (tools/oficiala-jarlibro-extract.py); the address and profession
# lines as the delegates' below (main), the same rules written twice so that the delegates' run is not touched
BODYW = r"(?:Esp\.|Esperant\w*|Grupo|Societo|Klubo|Asocio|Ligo|Unuiĝo|Rondo|Rondeto|Sekcio|Federacio|Instituto|Kolo|Kunularo)"
GHEAD = re.compile(r"^(?P<group>[A-ZÀ-ŽĈĜĤĴŜŬ«„\"][^—–]{0,100}?\b" + BODYW + r"(?![\wÀ-ž])[^—–]{0,100}?)\s*\.?\s*[—–]\s*(?P<rest>.*)$")
TROLES = [("vicprezidanto", r"[Vv](?:ic)?\s?\.?\s?-?\s?[Pp]r(?:ez)?"), ("sekretario kaj kasisto", r"[Ss]ek\s?\.?\s?-\s?[Kk]as"),
          ("prezidanto", r"[Pp]rez|[Pp]r|P"), ("sekretario", r"[Ss]ek"), ("kasisto", r"[Kk]as"), ("direktoro", r"[Dd]irektoro|Dir"),
          ("administranto", r"[Aa]dministranto"),
          # (an office written out, «regisoro : V. Jatnin», 1912 PDF 148: the word itself the role)
          ("*", r"(?:[Vv]ic-?)?[a-zĉĝĥĵŝŭ]{3,}(?:isto|anto|oro|estro|ulo)")]
_TALT = "|".join(f"(?P<t{i}>{p})" for i, (_, p) in enumerate(TROLES))
TMARK = re.compile(r"(?:(?<=[\s;.,|—–])|^)(?:" + _TALT + r")\s?[.,]{0,2}\s?[:;]\s*")
TPMARK = re.compile(r"^(?:" + _TALT + r")\s?[.,]{0,2}\s?[»:]?\s*(?=\S)")
TTERM = re.compile(r"(?:(?<=[\s;.,|—–])|^)(?:[SKF]|Adr|Kunvenejo|Sidejo|Ejo)\s?\.?\s?[:;]|(?<![\wÀ-ž'’])(?:V\s?\.?[\s\"“”„'’]*D|S\s?\.\s?D|8\s?\.\s?D|D)\s?\.?\s?[:;]|"
                   + OFFX.pattern + r"|\s[—–]\s")
TOWNL = re.compile(r"^(?!(?:D|VD|SD|E\.-O) : )(.+?) \([^()]*\)\.$")
# (the sample of run g1, 2026-11-20 17:1x, 44 joined officers by eye: 3 wrong. Hallowell's class under «Greenland»: the
# Aldono's town with a state of two letters, «Hallowell (Me.).», which no town pattern reads; a national body, «Nov-Zelanda
# Esp. Asocio», under the country before's last town, Warwick: a country's heading in capitals clears the town, the national
# bodies printed before the first town get none; «Verda Stelo. (N. A. L.) (G. E. A.). — Pr. : A. Schneider» read as
# Progreso's: a group's line is also a name, a dash and an officer's mark, no word for a body needed, the margin's small
# words before it passed over)
USTOWN = re.compile(r"^(?P<town>[A-ZÀ-Ž][\wÀ-ž'’.\- ]{1,30}?)\s*\((?P<where>[A-Z][a-zA-Z]{0,3}\.(?:\s?[A-Z]\.)?)\)\s*\.?$")
CHEADT = re.compile(r"^[A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ'’\-]{2,}(?: [A-ZĈĜĤĴŜŬ'’\-]{2,}){0,3}\s*\(\d{1,4}(?:\s?[.,]\s?\d+)*\)\s*\.?$")
GHEAD2 = re.compile(r"^(?P<group>[A-ZÀ-Ž«„\"][^—–:;]{1,90}?)\s*\.?\s*[—–]+\s*(?P<rest>(?:" + _TALT + r"|[SKF85])\s?[.,]{0,2}\s?[:;].*)$")
# a country's heading behind the margin's junk: up to two short tokens before the capitals and the code, a short tail
# after with no word of five small letters (Fable, 2026-11-20 18:0x: «2a GERMANUJO (43). “roo», 1912 PDF 161 l. 8388)
CHEADT2 = re.compile(r"^(?:\S{1,3}\s+){0,2}\W{0,3}[A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ'’\-]{2,}(?: [A-ZĈĜĤĴŜŬ'’\-]{2,}){0,3}\s*\(\d{1,4}(?:\s?[.,]\s?\d+)*\)\s*\.?(?P<tail>.{0,12})$")
def ini(t):
    """A town's initial, accents off, A-Z, or \"\"."""
    c = unicodedata.normalize("NFD", t.strip(" «»\"„“"))[:1].upper()
    return c if "A" <= c <= "Z" else ""

def lead_trim(s):
    """The margin's small words before a group's name, «avo»). Verda Stelo …»: no capital, four letters or fewer."""
    ws = s.split()
    while (len(ws) > 2 and ws[0] not in PART and not re.search(r"[A-ZÀ-ŽĈĜĤĴŜŬ]", ws[0]) and len(re.sub(r"[^A-Za-zÀ-ž]", "", ws[0])) <= 4
           and not re.match(r"(?i)(?:v\.?\s?)?(?:pr|prez|sek|kas|vic)\b", ws[0])): ws.pop(0)
    return " ".join(ws)

def group_entries(item, a, b, raw, pre):
    """The groups of the delegates' pages: [{pdf, line, town, group, text, where}], where = [(offset, pdf, line)]."""
    town, ents, cur, tcountry, tpage = "", [], None, None, None
    # (round g7, 2026-11-20 18:0x, after Fable's reading of g4's two wrong towns: both a country boundary unread. A
    # country's heading behind the margin's junk, «2a GERMANUJO (43). “roo» (CHEADT2); and where no heading was read
    # at all, the alphabet starting again, Toronto → Guadalajara: the last town's groups after its first are held
    # unless the town bears the join out, and the restart listed for a vision read of the lost heading)
    st = {"cleared": False, "prev": "", "ents": []}
    group_entries.restarts = []
    def set_town(new, p, n):
        a0, b0 = ini(st["prev"]), ini(new)
        if new and st["prev"] and not st["cleared"] and a0 and b0 and ord(a0) - ord(b0) >= 5:
            for e in st["ents"][1:]: e["boundary"] = True
            group_entries.restarts.append((p, n, st["prev"], new, len(st["ents"])))
        if new: st.update(cleared=False, prev=new, ents=[])
        return new
    for p in range(a, b + 1):
        tl = sorted((n, TOWNL.match(s).group(1), LOST_PUT.get((item, str(p), str(n))) == s) for n, s in pre.get(p, []) if TOWNL.match(s))
        rclines = [n for n, l in raw.get(p, []) if RC.search(l)]
        ti, page_ents = 0, []
        # (the page's running head, «OCEANIO — NOVA ZELANDO»: a country other than the town's clears the town; the
        # sample of g2: the Nov-Zelanda Esp. Asocio under Warwick, the page before's Australian town)
        rh = next((RUNHEAD.search(l).group(1).strip() for _n, l in raw.get(p, [])[:6] if RUNHEAD.search(l)), None)
        if rh and rh != tcountry: town, tcountry = "", rh; st["cleared"] = True
        for n, l in raw.get(p, []):
            while ti < len(tl) and tl[ti][0] <= n:
                # (a «town» naming a body, «Burgonja kaj jurasa Federacio», the sample of g2: none, and no bearing by it)
                town = "" if OJ.ORGW.search(tl[ti][1]) or tl[ti][1].startswith("[") else set_town(tl[ti][1], p, tl[ti][0]); tpage = p; ti += 1; cur = None
                if rh: tcountry = rh
            s = lstrip_junk(re.sub(r"\s+", " ", l.replace("^", "")).strip())
            if not s: continue
            if CHEADT.match(s) or CHEADT2.match(re.sub(r"\s+", " ", l).strip()): town = ""; cur = None; st["cleared"] = True; continue
            mu = USTOWN.match(s) if item == ALDONO else None
            if mu: town = set_town(mu.group("town").strip(" .,"), p, n); tpage = p; cur = None; continue
            # (the heading looked for behind the margin's small words only; a holder's own line keeps them: run g2 took
            # «sek.» off «sek. : F? Mary L. Bibbey» as margin junk, and 105 of g1's joins with it)
            sh = lead_trim(s)
            m = GHEAD.match(sh) or GHEAD2.match(sh)
            if m and not RC.search(sh[:m.end("group")]) and not OFFX.search(sh[:m.end("group")]):
                cur = {"pdf": p, "line": n, "town": town, "group": m.group("group"), "text": m.group("rest"), "where": [(0, p, n)], "more": 0,
                       "carried": bool(town) and tpage != p}
                ents.append(cur); page_ents.append(cur); st["ents"].append(cur); continue
            if cur is None: continue
            if any(n == t[0] for t in tl) or cur["more"] >= 4: cur = None; continue
            # the delegates' code looked for before the margin's strip, which takes a bare «D.» for junk («=. | ĉi D. :
            # Spicq», 1912 PDF 133: Spicq read into Tanquerel's address)
            s0 = re.sub(r"\s+", " ", l.replace("^", "")).strip()
            r_ = RC.search(s0) or OFFX.search(s0)
            c = rstrip_tail(lstrip_junk(s0[:r_.start()])) if r_ else rstrip_tail(s)
            if r_ and not re.search(r"[A-Za-zÀ-ž]{3}", c): cur = None; continue
            cur["where"].append((len(cur["text"]) + 1, p, n)); cur["more"] += 1
            cur["text"] = (cur["text"][:-1] + c) if cur["text"].endswith("-") and c[:1].islower() else (cur["text"] + " " + c)
            if r_: cur = None
        # a lost heading inserted at its delegate's line: the page's groups after the delegate line before it are that town's
        for n0, t0, inserted in tl:
            if not inserted: continue
            prev = max([x for x in rclines if x < n0] or [-1])
            for e in page_ents:
                if prev < e["line"] < n0: e["town"] = t0; e["vision"] = True; e["carried"] = False
    # several groups run on in one entry (Paris's sections, 1912 PDF 148: «… r. Eugène-Flachat. Paris-Bastille. — K. : …»):
    # split at a capitalised name between a stop and a dash, as the Entreprenoj split at a heading inside an entry
    out = []
    for e in ents:
        cuts = [m for m in MIDG.finditer(e["text"]) if m.start() > 0]
        if not cuts: out.append(e); continue
        bounds = [0] + [m.start() for m in cuts] + [len(e["text"])]
        for k in range(len(bounds) - 1):
            a0, b0 = bounds[k], bounds[k + 1]
            t0 = 0 if k == 0 else cuts[k - 1].end() - a0
            w = [(x - a0, p, n) for x, p, n in e["where"] if a0 <= x < b0]
            w0 = [x for x in e["where"] if x[0] <= a0][-1]
            w = [(0, w0[1], w0[2])] + [x for x in w if x[0] > 0]
            out.append(dict(e, pdf=w[0][1], line=w[0][2], group=e["group"] if k == 0 else cuts[k - 1].group("g").strip(),
                            text=e["text"][a0:b0][t0:], where=[(max(0, x - t0), p, n) for x, p, n in w]))
    return out
RUNHEAD = re.compile(r"(?:EŬROPO|EURO\w*|AZIO|AFRIKO|AMERIKO|OCEANIO|AŬSTRALIO)\s*[—–-]+\s*([A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ\-]{2,}(?: [A-ZĈĜĤĴŜŬ\-]{2,}){0,2})")
MIDG = re.compile(r"(?<=[.;])\s+(?P<g>[A-ZÀ-Ž«„\"][^.;:—–]{2,70}?(?:\.?\s*\([^()]{1,20}\)\.?){0,2})\s*\.?\s*[—–]\s*")

def trole(m):
    """The role of a mark: its name in TROLES, or the office word as printed («*»)."""
    g = next(g for g, v in m.groupdict().items() if v is not None)
    r = TROLES[int(g[1:])][0]
    return m.group(g).strip().lower() if r == "*" else r

def group_officers(ents):
    """[(entry, pdf, line, role, holder, anchor)]: the officers by their marks, the Entreprenoj's rules for several holders."""
    out = []
    for e in ents:
        text = e["text"]; ms = list(TMARK.finditer(text))
        for k, m in enumerate(ms):
            role = trole(m)
            stop = ms[k + 1].start() if k + 1 < len(ms) else len(text)
            tm = TTERM.search(text, m.end(), stop)
            seg = re.split(r"\s*:\s*|\.\s*\|\s", text[m.end():tm.start() if tm else stop])[0].strip(" .,;:|")
            w = [x for x in e["where"] if x[0] <= m.start()]
            p, n = w[-1][1:] if w else (e["pdf"], e["line"])
            for j, x in enumerate(x.strip(" .,;:|") for x in seg.split(";")):
                a0 = m.start() if j == 0 else max(text.find(x, m.end()), m.start())
                anc = " ".join(text[a0:].split()[:max(6, min(len(x.split()) + 2, 12))])
                r = role
                if j:
                    pm = TPMARK.match(x)
                    if pm: r = trole(pm); x = x[pm.end():].strip(" .,;:|»")
                    else: r = "+" + role
                if len(re.sub(r"[^A-Za-zÀ-ž]", "", x)) >= 3: out.append((e, p, n, r, x, anc))
    return out

def groups_main(a, vols, raw_of, pre):
    """--part grupoj: the groups' officers as fact lines, joined as the delegates are."""
    if a.show:
        for v in vols:
            item, pa, pb = VOLS[v][:3]
            ents = group_entries(item, pa, pb, raw_of(item), pre[item])
            offs = group_officers(ents)
            for e in ents:
                if e["pdf"] == a.show: print(f"{v} PDF {e['pdf']} l. {e['line']} · {e['town'] or '?'}{' (vision)' if e.get('vision') else ''} · «{e['group']}» · {e['text'][:150]}")
            for e, p, n, r, x, anc in offs:
                if p == a.show: print(f"   l. {n} {r}: «{x}» · {DX.split_name(x)}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-grupoj.md"), ("tsv", f"grupoj-{a.tag}.tsv"), ("rev", f"GRUPOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [VOLS[v][0] for v in vols])
    rows, lines, cnt, restarts = [], [], collections.Counter(), []
    HOUSE = re.compile(r"(?i)^\s*(?:villa|vila|chalet|cottage|maison)\b")
    for v in vols:
        item, pa, pb, date, proof = VOLS[v]
        DX.SELF_KEY = OJ.KEYS[item]
        ents = group_entries(item, pa, pb, raw_of(item), pre[item])
        restarts += [(v,) + r for r in group_entries.restarts]; cnt["alphabet restarts, no country read"] += len(group_entries.restarts)
        cnt["groups"] += len(ents); cnt["groups with no officer read"] += sum(1 for e in ents if not TMARK.search(e["text"]))
        for e, p, n, role, seg, anc in group_officers(ents):
            name, rest = DX.split_name(re.sub(r"[{}·]", "", seg))
            if re.match(r"^\W*\d", seg) or (DX.STREET.search(name) and not re.search(r"[A-ZÀ-Ž][a-zà-ž]+\s+[A-ZÀ-Ž]", name)):
                cnt["an address, no person"] += 1; continue
            cnt["officers"] += 1
            name = OJ.ETITLE.sub("", name.strip(" »«\"“")).strip()
            name = re.sub(r"(?<!\S)[^\w\s]+(?!\S)", " ", name)
            name = re.sub(r"(?:\s+[a-zà-ž]{1,2})+\s*$", "", re.sub(r"\s+", " ", name)).strip(" .,;")
            if " kaj " in name: name = name.split(" kaj ")[0].strip()
            # (a title inside the name, «E. Rektoro Trarbach», the sample of g2: borne out by «la persona nomo Rektoro»)
            name = re.sub(r"\b(?:Rektoro|Profesoro|Pastro|Abato|Doktoro|Kapitano|Leŭtenanto|Kolonelo|Inĝeniero)\b\.?\s*", "", name).strip()
            # (a margin's token or a misread title before the name, the sample of g4: «IN Bouge», «prof. Guiseppe
            # Signorini», «Fe Ch. Pulvers», «D“ Romanov»; a particle kept, «De», «La»)
            for _k in range(2):   # («F'' EN Wallace»: two of them; never an initial and its stop, «F. Taylor», «D. Semple», the sample of g7)
                w0 = name.split(" ", 1)
                if len(w0) == 2 and w0[0] not in PART and re.fullmatch(r"[A-Z]{1,2}|[A-Z][a-z]|prof\.|[DSF](?!\.$)\W{1,2}", w0[0]) and w0[1][:1].isupper(): name = w0[1]
            # a margin's capital after the name's last stop («Demetrio Salas. A», the sample of g1)
            name = re.sub(r"(?<=[a-zà-ž]{3})\.\s+[A-ZÀ-Ž]{1,2}$", "", name).strip(" .,;")
            rest = [re.sub(r"[{}·]", "", r) for r in rest if r.strip(" .")]
            if rest: rest[-1] = OJ.CONSULTAIL.sub("", rest[-1])
            rest = [r for r in rest if r.strip(" .")]
            town = e["town"]
            # (the last sentence with a word of three small letters, the sample of g2: «Dresden-Striesen. Laborista Grupo»,
            # «A. Dresden. N° 7. Virina Grupo»; «Verda Stelo. (N. A. L.)» keeps «Verda Stelo»)
            gs = [x for x in re.split(r"(?<=[a-zà-ž]{3})\.\s", re.sub(r"\s+", " ", re.sub(r"[{}·|]", "", e["group"]))) if re.search(r"[a-zà-ž]{3}", x)]
            gname = (gs[-1] if gs else e["group"]).strip(" .,;—-\"“„=~")
            if gname.count("«") != gname.count("»"): gname = re.sub(r"\s+", " ", gname.replace("«", " ").replace("»", " ")).strip()
            gname = re.sub(r"\s[~=|^]+(?=\s)", "", gname)
            # the margin's tokens before the name («Ti. TUNI Esp. Grupo», 1912 PDF 133): capitals alone, a capital and a stop
            gw = gname.split()
            while len(gw) > 2 and gw[0] not in PART and (junk_tok(gw[0]) or (gw[0].isupper() and len(gw[0]) > 1) or re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]?\.", gw[0])): gw.pop(0)
            gname = " ".join(gw)
            # (no town: a national body, printed under its country's heading before the first town; joined all the same,
            # borne out by the forename or the initials, the line naming the body alone)
            if not re.search(r"[A-Za-zÀ-ž]{3}", gname): verdict, label, how, cands = "held: grupo sen nomo", "", "", ""
            elif role.startswith("+"): verdict, label, how, cands = "held: la ofico ne certa (post «;», sen marko)", "", "", ""
            elif len(name.split()) > 6 or not re.search(r"[A-Za-zÀ-ž]{3}", name): verdict, label, how, cands = "held: la nomo ne legebla", "", "", ""
            else: label, verdict, how, cands = OJ.join(hits, item, p, name, town)
            # (a town carried from the page before, its heading not on this page, bears the join out or the join is held:
            # run g3, 243 joins on such a town, 45 borne out by a forename or initials only, among them W. Nutters under
            # Viggiu, an Amsterdam heading lost, and an E. A. N. A. group under «Insulo Samos»)
            if verdict == "line" and e.get("carried") and not how.startswith("la urbo"):
                verdict, label = "held: urbo de la antaŭa paĝo, ne apogita", ""
            # (the alphabet restarted after this town with no country heading read: Fable's fix 2, run g7)
            if verdict == "line" and e.get("boundary") and not how.startswith("la urbo"):
                verdict, label = "held: urbo ĉe landlimo, ne apogita", ""
            cnt[verdict.split(" («")[0]] += 1
            rows.append([v, p, n, town, "vision" if e.get("vision") else "the page before" if e.get("carried") else "", gname, role, name, " | ".join(rest), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «{proof}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
            shown = DX.clean_name(ocr_digits(name, head)) or name
            shown = re.sub(r"^(?:[A-ZÀ-Ž][a-zà-ž]{0,3}|[A-Z]{2})\s+(?=[A-ZÀ-Ž]\.)", "", shown)
            obj = gname if not town or f" en {town}" in f" {gname}" else f"{gname} en {town}"
            de = obj if re.match(r"(?:La|The|Le|Die|Der|Het)\s", obj) else "la " + obj
            lines.append(f"- $$$ {hp} **{date}** · {{ofico: {role}, {obj}}} · {shown} estas {role} de {de}. · {anc} · {loc} · [G] · {conf}")
            # (the address and the profession: the delegates' rules, main below)
            ABBR = re.compile(r"^\s*((?:[a-zà-ž]+\s){0,3}(?:prof|stud|pred|instr|kurac|pastr|advok|inĝ|komerc)\.)\s*(.*)$")
            rest_ = []
            for r in rest:
                m_ = ABBR.match(r)
                if m_: rest_ += [m_.group(1)] + ([m_.group(2)] if m_.group(2).strip(" .") else [])
                else: rest_.append(r)
            occ_abbr = [r for r in rest_ if ABBR.match(r) and not ABBR.match(r).group(2)]
            rest_ = [r for r in rest_ if r not in occ_abbr]
            occ = [r.strip(" .;:") for r in rest_ if OJ.occupation(r) and not HOUSE.match(r)] + [r.strip(" ;:") for r in occ_abbr]
            addr = [r for r in rest_ if (HOUSE.match(r) or not OJ.occupation(r)) and not DX.DEGREE.match(r.strip())
                    and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))]
            if not any(re.search(r"\d", r) or DX.ADDR.search(r) or HOUSE.match(r) for r in addr): addr = []
            if addr and town:   # (a national body's officer: his address has no town to name)
                where_ = ", ".join(addr).strip(" .;:|[")
                said = f"havas la poŝtan adreson {where_}" if OJ.BOX.search(where_) else f"loĝas ĉe {where_}"
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} {said} ({town}). · {anc} · {loc} · [?] · {conf}")
            for o in occ:
                if OJ.SOCOFFICE.match(o):
                    lines.append(f"- $$$ {hp} **{date}** · {{ofico: {o}}} · {shown} estas {o}. · {anc} · {loc} · [G] · {conf}"); continue
                lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["vol", "pdf", "line", "town", "town from", "group", "role", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-grupoj.md\n\n`[Written by tools/tutmonda-1912-extract.py --part grupoj, {a.tag}, from the name search {os.path.basename(a.hits)}: the Tutmonda Jarlibro Esperantista's groups' officers (presidents, secretaries, treasurers), {', '.join(vols)}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[10].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Tutmonda Jarlibro 1912-1913's groups' officers, read by tool ({a.tag})\n\n`[GENERATED by tools/tutmonda-1912-extract.py --part grupoj. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every officer parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[5]} ({r[3] or '?'}) · {r[6]}: «{r[7]}» · {r[9]} · {r[10]}\n")
        fh.write(f"\n## The alphabet starting again with no country heading read: {len(restarts)} (for a vision read of the lost heading, between the two towns)\n\n")
        for v_, p_, n_, a_, b_, k_ in restarts: fh.write(f"- {v_}, PDF {p_}, l. {n_}: «{a_}» ({k_} group{'s' if k_ != 1 else ''}) → «{b_}»\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--vols", default=",".join(VOLS)); ap.add_argument("--show", type=int)
    ap.add_argument("--part", default="delegitoj", choices=["delegitoj", "grupoj"])
    a = ap.parse_args()
    vols = a.vols.split(",")
    for v in vols:
        if v not in VOLS: sys.exit(f"{v}: no such volume ({', '.join(VOLS)})")
    pre = {VOLS[v][0]: prepass(VOLS[v][0]) for v in vols}
    orig = DX.page_lines
    if a.part == "grupoj": return groups_main(a, vols, orig, pre)
    DX.page_lines = lambda item: pre[item] if item in pre else orig(item)
    if a.show:
        for v in vols:
            item = VOLS[v][0]
            out, unknown = OJ.parse(item, a.show, a.show)
            for p, n, town, where, code, t in out:
                name, rest = DX.split_name(t)
                print(f"{v} PDF {p} l. {n} · {town} ({where}) · {code} · «{name}» · {rest}")
            for p, n, s in unknown: print(f"{v} PDF {p} l. {n} · ?? «{s}»")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-delegitoj.md"), ("tsv", f"delegitoj-{a.tag}.tsv"), ("rev", f"DELEGITOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [VOLS[v][0] for v in vols])
    rows, lines, unknowns, cnt = [], [], [], collections.Counter()
    for v in vols:
        item, pa, pb, date, proof = VOLS[v]
        DX.SELF_KEY = OJ.KEYS[item]   # this volume's own tool lines bear nothing out
        out, unknown = OJ.parse(item, pa, pb)
        unknowns += [(v,) + u for u in unknown]
        cnt["unknown lines"] += len(unknown)
        for p, n, town, where, code, t in out:
            if code == "E.-O": cnt["offices"] += 1; continue
            cnt["persons"] += 1
            name, rest = DX.split_name(re.sub(r"[{}·]", "", t))
            rest = [re.sub(r"[{}·]", "", r) for r in rest]
            if rest: rest[-1] = OJ.CONSULTAIL.sub("", rest[-1])
            rest = [r for r in rest if r.strip(" .")]
            if (v, str(p), str(n)) in LOST_SET: town = LOST_SET[(v, str(p), str(n))]; cnt["town set (vision)"] += 1
            if town and town.startswith("["): town = ""   # (2026-12-08da: a heading the OCR lost whole)
            if not town: cnt["held: sen urbo"] += 1; rows.append([v, p, n, "", code, name, " | ".join(rest), "", "held: sen urbo"]); continue
            label, verdict, how, cands = OJ.join(hits, item, p, name, town)
            cnt[verdict] += 1
            rows.append([v, p, n, town, code, name, " | ".join(rest), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            role = OJ.ROLES[code]
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(f"{code} : {t}".split()[:12])
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «{proof}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
            shown = DX.clean_name(ocr_digits(name, head)) or name
            lines.append(f"- $$$ {hp} **{date}** · {{ofico: {role}, {town}}} · {shown} estas {role} en {town}. · {anc} · {loc} · [G] · {conf}")
            # (a house's name is an address, «villa Esperanto», never an occupation: round 3, 2026-11-19, the sample r4t)
            HOUSE = re.compile(r"(?i)^\s*(?:villa|vila|chalet|cottage|maison)\b")
            # (AN ABBREVIATED PROFESSION before the address, «prof., P. O. Box 2», «prof. Sociedad, 14», «rektoro kaj pred.
            # Kirchgasse», «stud., 2 Herrgardgatan»: a profession as printed, the rest the address; round 3, the sample r4t)
            ABBR = re.compile(r"^\s*((?:[a-zà-ž]+\s){0,3}(?:prof|stud|pred|instr|kurac|pastr|advok|inĝ|komerc)\.)\s*(.*)$")
            rest_ = []
            for r in rest:
                m_ = ABBR.match(r)
                if m_: rest_ += [m_.group(1)] + ([m_.group(2)] if m_.group(2).strip(" .") else [])
                else: rest_.append(r)
            rest = rest_
            occ_abbr = [r for r in rest if ABBR.match(r) and not ABBR.match(r).group(2)]
            rest = [r for r in rest if r not in occ_abbr]
            occ = [r.strip(" .;:") for r in rest if OJ.occupation(r) and not HOUSE.match(r)] + [r.strip(" ;:") for r in occ_abbr]
            addr = [r for r in rest if (HOUSE.match(r) or not OJ.occupation(r)) and not DX.DEGREE.match(r.strip())
                    and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))]
            if not any(re.search(r"\d", r) or DX.ADDR.search(r) or HOUSE.match(r) for r in addr): addr = []
            if addr:
                where_ = ", ".join(addr).strip(" .;:|[")
                said = f"havas la poŝtan adreson {where_}" if OJ.BOX.search(where_) else f"loĝas ĉe {where_}"
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} {said} ({town}). · {anc} · {loc} · [?] · {conf}")
            for o in occ:
                if OJ.SOCOFFICE.match(o):
                    lines.append(f"- $$$ {hp} **{date}** · {{ofico: {o}}} · {shown} estas {o}. · {anc} · {loc} · [G] · {conf}"); continue
                lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    os.makedirs(D, exist_ok=True)
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["vol", "pdf", "line", "town", "code", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-delegitoj.md\n\n`[Written by tools/tutmonda-1912-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the Tutmonda Jarlibro Esperantista's delegates, vice-delegates and sub-delegates of U. E. A., {', '.join(vols)}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[8].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Tutmonda Jarlibro 1912-1913's delegates, read by tool ({a.tag})\n\n`[GENERATED by tools/tutmonda-1912-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every person line parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3] or '?'} · {r[4]}: «{r[5]}» · {r[7]} · {r[8]}\n")
        fh.write(f"\n## Lines the parse did not know: {len(unknowns)}\n\n")
        for v, p, n, s in unknowns: fh.write(f"- {v}, PDF {p}, l. {n}: «{s[:160]}»\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
