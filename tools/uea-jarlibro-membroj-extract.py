#!/usr/bin/env python3
"""UEA's honorary members, life members and guarantors in the UEA yearbooks 1920–1936 (cupel 32), read by tool
(runbook D4c; Ezri, 2026-12-16, the second of the name lists' kinds, the editor, 16:5x, and approved 18:1x; after the Lingva Komitato's members, tools/uea-jarlibro-lk-extract.py, whose parse this
tool loads).

The three lists stand together, after the Central Office, in every volume 1920–1934 and in 1936 (RANGES, found
2026-12-16 by the lists' density; 1935, 1937 and 1939 print none in either layout):

    Honoraj Membroj.        Generalo H. SEBERT. Fondinto de la Esperantista Centra Oficejo; …      (one a line, a title)
    Dumvivaj Membroj.       Sroj ARAKELOV, J. A., Lozovaja, Ruslando; BÜNEMANN, P., Patras; …      (run on, to 1928)
    Listo de la Garantiantoj.  AAE, S., Horsens, Dan. — ALKSNIS, J., Riga. — …                    (run on, to 1928)
                            Aae, S., Horsens.                                                      (one a line, 1929 on)

A section opens at its heading, read loosely for the OCR of 1932 on («Dumvivar Memhrnı»); «Patronoj» is left for the
third kind (UEA's committee, patrons and staff). Lines: {honoro: honora membro, UEA}; {aliĝo: UEA, dumviva membro};
{interkonsento: UEA, Garantia Kapitalo, garantianto}; {loĝado: ‹town›} — the forms the profiles already hold. The join
and the triage as the other list tools (grupoj_held_triage_2026_12_15.py --stem membroj).

  uea-jarlibro-membroj-extract.py --show YEAR
  uea-jarlibro-membroj-extract.py --hits H --tag T [--years …] [--rulings R] [--write] [--dump FILE]
"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
# THE SET (cupel 33a, step 4; 2026-12-22, Garak; the editor 02:1x): «--set c33a» passes through to the LK
# tool (and so to Ezri's join) and reads UEA's yearbooks 1947–1964, part I (main33 below); without it, cupel 32 exactly as before
SET = _argv[_argv.index("--set") + 1] if "--set" in _argv else "c32"
if "--set" in _argv: i_ = _argv.index("--set"); _argv = _argv[:i_] + _argv[i_ + 2:]
sys.argv = [_argv[0]] + (["--set", SET] if SET != "c32" else [])
_spec = importlib.util.spec_from_file_location("lk", os.path.join(ROOT, "tools", "uea-jarlibro-lk-extract.py"))
LK = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LK)
sys.argv = _argv
assert LK.SET == SET, f"the {SET} settings did not take"
OJ, GX, DX, D = LK.OJ, LK.GX, LK.DX, LK.D

STEM = "membroj"
RANGES = {1920: (108, 109), 1921: (71, 73), 1922: (110, 112), 1923: (116, 118), 1924: (188, 190), 1925: (246, 249),
          1926: (167, 169), 1927: (202, 205), 1928: (219, 222), 1929: (20, 25), 1930: (71, 76), 1931: (86, 89),
          1932: (78, 82), 1933: (110, 115), 1934: (97, 102), 1936: (23, 29)}
LAST_RUNON = 1928
J = r"^\W{0,4}(?:\[?\d{2,6}\s+|[a-zı]\s+)?"   # OCR junk before a heading («[20975 Listo de la Garantiantoj.»)
SECTION = [("honora", re.compile(J + r"(?i:Honora\w*\s+membr\w*)\b")),
           ("patrono", re.compile(J + r"(?i:Patron\w*)\b")),
           ("garantianto", re.compile(J + r"(?i:(?:Listo\s+de\s+la\s+)?Garanti\w*|GARANTIA\s+KAPITALO)\b")),
           ("dumviva", re.compile(J + r"(?i:D\w{0,2}mviv\w*|Person\w*\s+\w{0,12}\s*D\w{0,2}mviv\w*|Person\w*\s+far\w*)"))]
ROLE = {"honora": ("honoro: honora membro, UEA", "estas honora membro de UEA"),
        "dumviva": ("aliĝo: UEA, dumviva membro", "estas dumviva membro de UEA"),
        "dumviva-gk": ("aliĝo: UEA, dumviva membro", "estas dumviva membro de UEA ⟦en la listo «Dumvivaj Membroj (1913 ĝis 1920)», la garantiantoj de la Garantia Kapitalo⟧"),
        "garantianto": ("interkonsento: UEA, Garantia Kapitalo, garantianto", "estas garantianto de la Garantia Kapitalo de UEA")}
SEP = re.compile(r"\s+[—–]\s+|\s*;\s+|\s+[—–](?=\s*[A-ZÀ-Ž])")
# an entry: SURNAME, rest («AAE, S., Horsens», «Sroj ARAKELOV, J. A., Lozovaja», «Sino MıLsom, Geneve», «Aae, S., Horsens.»)
PIECE = re.compile(r"^\W{0,3}(?:Sroj|Sro|S-roj|S-ro)?\s*(?P<title>Sino|S-ino|Fino|F-ino|Dro|D-ro|Prof\.?)?\s*(?P<sur>[A-ZÀ-ŽĈĜĤĴŜŬ][A-Za-zÀ-žĉĝĥĵŝŭÖÜÄöüäı'’\- ]{1,30}?)\s*[*“\"”']*\s*,\s*[*“\"”']*\s*(?P<rest>.+)$")
HONOR = re.compile(r"^\W{0,3}(?:Generalo|Sro|S-ro|Sino|S-ino|Fino|F-ino|Prof\.?|Dro|D-ro|Lia\s+Moŝto|Mr\.?)?\s*(?:Prof\.?\s*)?(?:D\s?[rI]\s?[oO0]\.?\s*)?"
                   r"(?P<name>(?:[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’\-]*\.?\s+){0,3}[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-žı'’\-]{2,})\s*(?:[.,]|(?=\())\s*(?P<desc>.*)$")
COUNT = re.compile(r"\s*\(\s*\d{1,3}\s*\)\s*\.?$")
# the old life members' mark: «La sep personoj kun “ estas samtempe Garantiantoj» (1920–1931), the quote after the
# surname («CAMESCASSE,” J.», «YFLECK,“ FR.», «f MuDIE» H. B.»; 1930 «Linares, *P»): read, not dropped (DO7, 2026-12-19)
MARK = re.compile(r"^[^,]{2,40}?[“”\"»*]\s*,|^[^,]{2,40},\s*[“”\"»*]|^[^,;]{2,40}?»")


def where(offs, k):
    """The (pdf, line) of the line a piece starts on, by its offset in the joined text."""
    best = offs[0]
    for o in offs:
        if o[0] <= k: best = o
        else: break
    return best[1], best[2]


def sections(y):
    """[(section, text, pdf, line)]: the entries of each list, in order."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); lo, hi = RANGES[y]
    seq = [(p, n, re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")) for p in range(lo, hi + 1) for n, raw in pl.get(p, [])]
    seq = [x for x in seq if x[2]]
    sec, out, buf = None, [], []
    def flush():
        if sec in ("dumviva", "dumviva-gk", "garantianto") and buf and y <= LAST_RUNON:
            text = ""
            for p, n, s in buf:
                text = (text[:-1] if text.endswith("-") else text + " ") + s
            # each piece keeps the page and line of the line it starts on
            pos, k = [], 0
            for p, n, s in buf: pos.append((k, p, n)); k += len(s) + 1
            # a guarantor's count with the next entry run on after it, no dash between («BARTHOLOMEW, E. M., Letchworth,
            # Anglio, (2). W. BAYES, Leicester», 1921; DO7, 2026-12-19): the count closes the entry
            text = re.sub(r"\(\s*\d{1,3}\s*\)\s*[.,]?\s+(?=[A-ZÀ-ŽĈĜĤĴŜŬ])", " ; ", text)
            for m in re.finditer(r"[^—;]+", re.sub(SEP, " ; ", text)):
                piece = m.group(0).strip(" .,")
                if piece: out.append((sec, piece, *where(pos, m.start())))
    for p, n, s in seq:
        hit = None if s.lstrip(" |").startswith("(") else next((name for name, rx in SECTION if rx.match(s) and len(s) < 70), None)
        if hit == "garantianto" and sec == "garantianto": hit = None   # «Garantia Kapitalo: Unua serio.» inside the list
        if re.match(r"^\W{0,3}\(?\s*Stato\s*:", s) and sec in ("dumviva", "dumviva-gk", "garantianto") and y > LAST_RUNON: flush(); buf = []; sec = None; continue
        if hit:
            flush(); buf = []; sec = hit; continue
        # «Dumvivaj Membroj» / «(1913 ĝis 1920)»: the guarantors of the Garantia Kapitalo under a life members' heading
        # (1930, 1931, 1933, 1936; the blind 40 2026-12-16ma could not judge their role without the heading)
        if sec in ("dumviva", "dumviva-gk") and re.match(r"^\W{0,3}\(?\s*1913\s+\W?\w{0,3}is\s+1920", s):
            if y > LAST_RUNON: sec = "dumviva-gk"
            continue
        if sec is None or sec == "patrono": continue
        if re.match(r"(?i)^\W{0,3}(?:Garantia\s+Kapitalo|Atestoj\s+po|Unua\s+serio|Dua\s+serio|kiu\s+valoris|ordigita|\(?1[89]\d\d\s+[ĝg$]is|Regularo|personoj\s+kun|sonoj\s+kun|o\s+[ĝg]is)", s) \
                or re.search(r"(?i)kiu\s+valoris|estas\s+samtempe|konforme\s+al\s+la", s): continue
        if re.search(r"(?i)\bJen\s+la\b|\bEldonejo\b|\bPrezoj\b|Adresaro\s+de|Delegitoj", s) and not PIECE.match(s): sec = None; continue
        if sec == "honora":
            if HONOR.match(s) and re.search(r"[A-ZÀ-Ž]{2}|^\W{0,3}(?:Generalo|Sro|S-ro|Sino|S-ino|Prof|Dro|D-ro)", s): out.append((sec, s, p, n))
            # «Georges Baire, Boulogne sur Mer, Francujo.» (1930 PDF 72: the twenty years' delegates made honorary
            # members, their «S-ro» in a column of its own; DO7, 2026-12-19): a name, a town and a country, no title
            elif re.match(r"^\W{0,3}(?:[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’.\-]*\s+){1,4}[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’\-]{2,}\s*[,;]\s*[A-ZÀ-ŽĈĜĤĴŜŬ]", s) \
                    and (re.search(r",\s*\W?[A-ZÀ-ŽĈĜĤĴŜŬ]?\w*(?:ujo|io|ando|ujo)\W*$", s) or re.search(r"\(mortis", s)) and len(s) < 90:
                out.append((sec, s, p, n))
            continue
        if y <= LAST_RUNON: buf.append((p, n, s))
        elif len([x for x in SEP.split(s) if x.strip(" .,")]) > 1 and sum(bool(PIECE.match(x.strip()) or CAPSPIECE.search(x)) for x in SEP.split(s)) >= 2:
            # the old life members printed run on in a one-a-line year (1930, 1931: «S-roj Arakelov, J.A., Lozovaja; …»)
            for x in SEP.split(s):
                if x.strip(" .,"): out.append((sec, COUNT.sub("", x).strip(" ."), p, n))
        elif PIECE.match(s): out.append((sec, COUNT.sub("", s).strip(" ."), p, n))
        elif out and out[-1][0] == sec and len(s) < 40 and not out[-1][1].endswith("⏎"):   # one short wrap at most
            out[-1] = (sec, out[-1][1] + " " + s + "⏎", out[-1][2], out[-1][3])
    flush()
    return out


CAPSPIECE = re.compile(r"(?P<sur>[A-ZÀ-ŽĈĜĤĴŜŬ]{3}[A-ZÀ-ŽĈĜĤĴŜŬa-zà-žı'’\- ]{0,25}?)\s*[*“\"”']*\s*,\s*[*“\"”']*\s*(?P<rest>.+)$")


def parse_short(sur, rest):
    """«SURNAME, [initials,] Town[, Country]» (these lists; not the LK's «Surname, Forename, address»: «MARTINET, Paris»
    was read as a man called Paris, the dry run m1)."""
    rest = re.sub(r"\(\s*(?:Fino|Sino|D\w{1,2}|Dro|Prof\.?)\s*\)", "", rest)
    rest = re.sub(r"^((?:[A-ZÀ-Ž]\.\s?){1,3})\.?\s+(?=[A-ZÀ-Ž][a-zà-ž])", r"\1, ", rest)   # «Linares, P.. Cordoba» (ma, E12)
    ch = [c.strip(" ;*“”\"'") for c in rest.split(",")]
    ch = [c if re.fullmatch(r"(?:[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-ž]{0,3}\.\s?)+", c) else c.strip(" .") for c in ch]
    ch = [c for c in ch if c]
    fore = ""
    if ch and (re.fullmatch(r"(?:[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-ž]{0,3}\.\s?){1,3}", ch[0]) or (len(ch) > 1 and re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ]{3,}(?:\s[A-ZÀ-Ž]{2,})?", ch[0]))):
        fore = ch.pop(0)
    fore = re.sub(r"(?<![\w.])([A-ZÀ-ŽĈĜĤĴŜŬ]|Th|Ch|Fr|Ed|Edv)(?=\s|$)", r"\1.", fore)
    tw = [c for c in ch if not (LK.COUNTRY.match(c) or LK.ISCOUNTRY.search(c))]
    town = re.sub(r"\s*\(.*$", "", tw[0]).strip(" .“”\"'") if tw else ""
    town = re.sub(r"[\[\]{}]", "", town).strip()   # the OCR's brackets and braces («Seacombe }», 1936): the facts check refuses them
    town = re.sub(r"\s+[+†tf]$", "", town)   # the dagger after a town («Bath t», «Hildesheim +»: the blind 40 2026-12-16ma)
    if re.search(r"\d", town) or DX.STREET.search(town) or len(town.split()) > 4: town = ""
    return f"{fore} {sur}".strip(), ", ".join(ch), town


def person(sec, text):
    """(name, address, town) of one entry."""
    if sec == "honora":
        m = HONOR.match(text)
        if not m: return "", "", ""
        desc = m.group("desc")
        tm = re.match(r"([A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž\-]+(?:[\s-][A-ZÀ-Ž]?[\wÀ-ž\-]+){0,2})\s*\(", desc)   # «Dresden (Germanujo)»
        tc = re.match(r"([A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž\-]+(?:\s[A-ZÀ-Ž][\wÀ-ž\-]+)?)\s*,\s*([^,.]+)", desc)   # «Tulle, Francujo.»
        town = tm.group(1) if tm else (tc.group(1) if tc and (LK.COUNTRY.match(tc.group(2).strip()) or LK.ISCOUNTRY.search(tc.group(2).strip())) else "")
        return re.sub(r"\s+", " ", m.group("name")).strip(), desc[:80], town
    text = COUNT.sub("", text)
    m = PIECE.match(text)
    if m and not re.search(r"[A-ZÀ-Ž]{3}", m.group("sur")) and CAPSPIECE.search(text[:12] + text[12:]):
        mc = CAPSPIECE.search(text)
        if mc and mc.start() <= 8: m = mc
    if not m:
        m = CAPSPIECE.search(text)
        if not m or m.start() > 8: return "", "", ""   # junk before a surname in capitals («ciO. CAMESCASSE,” J.»), up to 8 characters
    sur = re.sub(r"[*“\"'”]+", "", m.group("sur")).strip()
    sur = re.sub(r"^(?:[†+fTy]\s)", "", sur)
    sur = re.sub(r"^[TYf†](?=[BCDFGHJKLMNPQRSTVWXZ][A-Z])", "", sur)   # a dagger fused to the name («YFLECK», «TFORESTIER»)
    return parse_short(sur, m.group("rest"))


# ===== CUPEL 33a (UEA 1947–1964, part I; step 4; 2026-12-22, Garak; the editor 02:1x) =====
# UEA's member lists, before the delegates (found 2026-12-22, scratchpad c33a/membheads33.py): «Honora Membraro» (40–75 a year),
# «Dumviva Membraro» (200–400), «Membro-Subtenantoj 1954» (1947–1955, 300–500, the list's year printed), «PATRONARO» /
# «Patronoj» (patrons as a class of member; 1949–1958), «DUMVIVA PATRONARO» (1958); each page of a list under its running head
# («DUMVIVA MEMBRARO»). One entry a line, the SURNAME FIRST and a title: «Adamson, S-ro E., Göteborg (Svedujo)»; «Baghy, S-ro J.,
# Budapest, Hungarujo.»; «1. Zollinger, S-ro R.. la Chaux-de-Fonds, Svislando» (a patrons' list numbered). A list ends at a heading
# in capitals that is no list's («NIAJ MORTINTOJ»: the year's dead, never members), a donors' line («Lewin, S-ro M.: 50 gld.»),
# the advertisements for life membership; not read: «Honoraj Prezidantoj» (past and present together, with their years; the
# committee tool has the presidents of the year), the contents pages. Lines in the forms the profiles hold: {honoro: honora
# membro, UEA}; {aliĝo: UEA, dumviva membro}; {aliĝo: UEA, membro-subtenanto}; {aliĝo: UEA, patrono}; {loĝado: ‹town›}.
DEL33 = {}
for _l in open(os.path.join(D, "INTAKE-2026-12-19.md"), encoding="utf-8") if SET == "c33a" else []:
    _m = re.match(r"\|\s*(19\d\d)\s*\|\s*\d+\s*\|\s*(\d+)–", _l)
    if _m: DEL33[int(_m.group(1))] = int(_m.group(2))
SEC33 = [("honora", r"Honora\s+[Mm]embraro|HONORA\s+MEMBRARO"), ("dumviva patrono", r"DUMVIVA\s+PATRONARO"),
         ("dumviva", r"Dumviva\s+Mem\w{3,5}|DUMVIVA\s+MEMBRAR\w|\w{0,4}VIVA\s+[A-Z]{6,}"),   # 1950's «LULUVIVA IVIGIIDIAIO»
         ("membro-subtenanto", r"(?:I\.E\.L\.\s+)?Membro-?\s?Subtenant\w*|MEMBRO-?\s?SUBTENANT\w*"),
         ("patrono", r"PATRONARO|Patronoj"), (None, r"Honoraj\s+Prezidantoj|NIAJ\s+MORTINTOJ")]
SEC33RX = re.compile(r"^(?:\S{1,4}\s+)?\W{0,3}(?:" + "|".join(f"(?P<s{i}>{rx})" for i, (_k, rx) in enumerate(SEC33)) + r")[\s.,:|]*(?P<yr>19\d\d)?\s*:?\s*(?P<tail>.{0,20})$")   # a tail: the next column's spill («Honora Membraro Noll, F-ir», 1950)
TITLE33 = r"(?:S-?ro|S-?ino|F-?ino|F#ino|D-?ro|D-?rino|Prof\.?|Pastro|Inĝ\.?|Ing\.?|Int\.-Gen|Mag\.?|Kap\.?|Gen\.?|Dott\.?|Ir\.?|S5-ro|5-ro|S-r0|Sro|Sino|Fino)(?![a-zà-ž])"   # not «Kapabligo»
ENTRY33 = re.compile(r"^(?:(?!\d)\S{1,4}\s+)?\W{0,2}(?P<num>\d{1,4}\s?[.,]\s*)?(?P<sur>[A-ZÀ-Žd'’][^,:;]{1,35}?)\s*,\s*(?P<t>" + TITLE33 + r")(?P<tc>\.?\s*,)?\.?\s*(?P<rest>.*)$")
ENDS33 = re.compile(r"\d\W{0,3}\s*gld|kostas|FARI[ĜG]U|Fari[ĝg]u|Varbu|Kial|ricevas|kotizo", re.I)
KIND33 = {"honora": ("honoro: honora membro, UEA", "honora membro de UEA"), "dumviva": ("aliĝo: UEA, dumviva membro", "dumviva membro de UEA"),
          "membro-subtenanto": ("aliĝo: UEA, membro-subtenanto", "membro-subtenanto de UEA"), "patrono": ("aliĝo: UEA, patrono", "patrono de UEA"),
          "dumviva patrono": ("aliĝo: UEA, dumviva patrono", "dumviva patrono de UEA")}


def parse33(sur, rest, no_fore=False):
    """(name, town) from «S-ro E., Göteborg (Svedujo)» after the surname: the forename or initials (a particle after them: «M. de
    Freitas»), then the town before a bracket or the country; no forename where the title stands alone («Christaller, Prof.,
    Stuttgart», «Hromada, S-ro, Praha»)."""
    rest = re.sub(r"\s*\([^)]*\)", "", rest)   # «A. D. (Agro)»
    rest = re.sub(r"^(?:" + TITLE33 + r"\.?\s*)+", "", rest.strip(" .'’‘\""))   # a second title («Prof. D-ro Ivo»)
    rest = re.sub(r"(?<=[A-ZÀ-Ž])['’](?=[.\s,]|[a-z])|(?<=\.)['’]", "", rest)   # the OCR's quote in initials («T'. J.», «F.'W.», «T'j.»)
    rest = re.sub(r"^((?:[A-ZÀ-Ž][a-z]{0,2}\.\s?){1,3})\.?\s+(?=[A-ZÀ-Ž][a-zà-ž])", r"\1, ", rest)   # «R.. la Chaux-de-Fonds»
    ch = [c.strip(" .;'’‘\"") for c in rest.split(",")]
    fore = ""
    if not no_fore and ch and len(ch) > 1 and re.fullmatch(r"(?:(?:[A-ZÀ-Ž][a-zà-ž]{0,3}\.?\s?){1,5}|[A-ZÀ-Ž][a-zà-ž]+(?:\s+[A-ZÀ-Ž][a-zà-ž]*\.?){0,2})(?:\s+(?:da|de|do|dos|van|von|del|della|di)(?:\s+(?:[A-ZÀ-Ž][a-zà-ž]+|(?:[A-ZÀ-Ž]\.?\s?)+))?)?", ch[0]):   # «M. de L. V.», «I.A.J.M.»
        fore = ch.pop(0)
    fore = re.sub(r"(?<![\w.])([A-ZÀ-Ž])(?=\s|$)", r"\1.", fore)
    town = ""
    for c in ch:
        c = re.sub(r"\s*\(.*$", "", c).strip(" .“”\"'")
        if not c or re.search(r"\d", c) or LK.COUNTRY.match(c) or LK.ISCOUNTRY.search(c) or LK.COUNTRY33.match(c) or LK.CUT33.match(c) and re.fullmatch(r"[\wÀ-ž\-]+", c): continue
        if re.fullmatch(r"(?:[A-ZÀ-Ž][a-z]{0,4}\.\s?)+|[A-Z]{1,3}", c): continue   # «Calif.», «P. de C.»
        town = c; break
    town = re.sub(r"[\[\]{}]|\s+[+†tf]$", "", town).strip()
    if re.search(r"\d", town) or DX.STREET.search(town) or len(town.split()) > 4: town = ""
    sur = re.sub(r"^\W+|\W+$", "", sur)
    return (f"{fore} {sur}".strip() if fore else sur), town


def entries33(y):
    """[(kind, list year, name, town, pdf, line, raw)] for year y."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); out = []
    kind, ly, lys = None, None, {}
    for p in sorted(pl):
        if p < 6: continue   # the contents
        if p >= DEL33.get(y, 9999): break
        for n, raw in pl.get(p, []):
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")
            if not s or OJ.junk(s): continue
            ms = SEC33RX.match(s)
            if ms and len(s) < 70 and ".." not in s and not ENTRY33.match(s):
                k = next(SEC33[i][0] for i in range(len(SEC33)) if ms.group(f"s{i}"))
                kind = k
                if ms.group("yr"): lys[k] = int(ms.group("yr"))
                ly = lys.get(k)   # a running head without the year keeps the list's («MEMBRO-SUBTENANTOJ» after «Membro-Subtenantoj 1954»)
                continue
            if kind is None: continue
            letters = re.sub(r"[^A-Za-zÀ-ž]", "", s)
            if ENDS33.search(s) or (len(letters) >= 6 and letters.isupper() and len(s.split()) >= 2):
                kind = None; continue   # another heading, a donors' list, an advertisement
            m = ENTRY33.match(s)
            if not m: continue
            if m.group("num") and kind in ("honora", "dumviva"):
                kind = None; continue   # a numbered list after the life members with its heading lost (the patrons: «5. Domingues, D-ro C., …», 1959)
            sur = re.sub(r"^(?:" + TITLE33 + r"\.?\s+)+", "", m.group("sur"))   # «S-ino M. de Rycke» (the supporters of 1947–1949, forename first)
            name, town = parse33(sur, m.group("rest"), no_fore=bool(m.group("tc")) or len(sur.split()) > 1 and m.group("sur") != sur)
            out.append((kind, ly, name, town, p, n, s))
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
STAND46 = [("privat", r"(?:E\.|Edmond)\s*Privat"), ("coutinho", r"A\.\s*(?:C\.|Caetano)\s*Coutinho"),
           ("stamatiadis", r"A\.\s*Stamatiadis"), ("cejka", r"Th?\.?\s*[ČĈC]ejka"), ("nylen", r"Paul\s+Nyl[eé]n"),
           ("deligny", r"E\.\s*Deligny")]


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
            sur = {_fold46(w) for w in s.split("-")}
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



_S2 = None
def second33(*a, **k):
    """tools/uea33_second_sign.py, loaded on the first call (cupel 33a only)."""
    global _S2
    if _S2 is None:
        s_ = importlib.util.spec_from_file_location("uea33_second_sign", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uea33_second_sign.py"))
        _S2 = importlib.util.module_from_spec(s_); s_.loader.exec_module(_S2)
    return _S2.second(*a, **k)


def main33(a):
    """UEA's honorary members, life members, supporting members and patrons in cupel 33a: the join and the lines as the other lists'."""
    if a.rulings: sys.exit("--rulings is cupel 32's only")
    years = [int(x) for x in a.years.split(",")] if a.years else list(range(1947, 1965))
    if a.show:
        es = entries33(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(f"{e[0]} {e[1] or ''}".strip() for e in es).items()))
        for kind, ly, name, town, p, n, raw in es: print(f"  PDF {p} l. {n} {kind[:12]:12} «{name}» · town «{town}» · {raw[:60]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"MEMBROJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = entries33(y)
        years_seen.append((y, collections.Counter(f"{e[0]} {e[1] or ''}".strip() for e in es)))
        for kind, ly, name, town, p, n, raw in es:
            cnt[f"read: {kind}"] += 1
            if not name or not GX.looks_like_person(name, "S-ro " + name, [town]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 6: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            if label in getattr(LK, "SAME33", {}): label = LK.SAME33[label][0]
            if label and (g46 := gate46(label, name, town, int(str(ly or date)[:4]))): label, verdict, how_ = "", g46, ""   # the card persons' gate
            s2 = ""
            if label:   # one initial alone wants a second sign (Ezri 14:55, 2026-12-22)
                v2, s2 = second33(label, name, y, raw, how_, town=town)
                if v2: label, verdict, how_ = "", v2, ""
            rows.append([y, p, n, town, kind, ly or "", name, raw, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(raw.split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            lnote = f"; ⟦la jaro de la listo: {ly}⟧" if ly else ""
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}{lnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧{s2})"
            shown = DX.clean_name(name) or name
            kd, what = KIND33[kind]
            when = str(ly) if ly else date
            lines.append(f"- $$$ {hp} **{when}** · {{{kd}}} · {shown} estas {what}. · {anc} · {loc} · [G] · {conf}")
            if town:
                lines.append(f"- $$$ {hp} **{when}** · {{loĝado: {town}}} · {shown} loĝas en {town}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, c in years_seen: print(f"  {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "list year", "name as printed", "the line", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-membroj-extract.py --set c33a, {a.tag}, from the name search {os.path.basename(a.hits)}: UEA's honorary members, life members, supporting members and patrons in UEA's yearbooks 1947–1964, part I (cupel 33a), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's honorary, life and supporting members and patrons, UEA yearbooks 1947–1964, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-membroj-extract.py --set c33a. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + "\n" for y, c in years_seen))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4]} · «{r[6]}» · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years"); ap.add_argument("--show", type=int, metavar="YEAR")
    ap.add_argument("--rulings", help=f"{STEM}-held-rulings-TAG.tsv (grupoj_held_triage_2026_12_15.py --stem {STEM}): a «sama» lands as a line")
    ap.add_argument("--dump", help="a dry run's rows to this file (outside the dowse folder), for a look")
    a = ap.parse_args()
    if SET == "c33a": return main33(a)
    if a.show:
        es = sections(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(e[0] for e in es).items()))
        for sec, text, p, n in es:
            name, addr, town = person(sec, text.replace("⏎", ""))
            print(f"  {sec[:5]} PDF {p} l. {n} «{name}» · town «{town}» · {text[:70]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(RANGES)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"MEMBROJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in RANGES: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = sections(y)
        years_seen.append((y, collections.Counter(e[0] for e in es)))
        for sec, text, p, n in es:
            text = text.replace("⏎", "")
            name, addr, town = person(sec, text)
            cnt[f"read: {sec}"] += 1
            if not name or not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 7: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            if verdict == "held: nur la familia nomo" and (y, p, name) in ruled:
                st_, ru, why = ruled[(y, p, name)]
                if ru == "sama" and DX.profile(st_): label, verdict, how_ = st_, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
            kind, verb = ROLE[sec]
            marked = sec == "dumviva" and bool(MARK.search(text))
            if marked: cnt["marked «also a guarantor»"] += 1
            rows.append([y, p, n, town, sec, "UEA", name, addr, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            raw = text if len(text) < 120 else text[:117] + "…"
            anc = " ".join(re.sub(r"[\[\]{}]", "", raw).split()[:12])   # «['COHENDY, E., Lyon» (1922): a «[» reads as the theme field
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧)"
            shown = DX.clean_name(name) or name
            lines.append(f"- $$$ {hp} **{date}** · {{{kind}}} · {shown} {verb}. · {anc} · {loc} · [G] · {conf}")
            if marked:
                lines.append(f"- $$$ {hp} **{date}** · {{interkonsento: UEA, Garantia Kapitalo, garantianto}} · {shown} estas samtempe garantianto de la Garantia Kapitalo de UEA ⟦la signo ‹“› en la listo de la dumvivaj membroj: ‹La sep personoj kun “ estas samtempe Garantiantoj›⟧. · {anc} · {loc} · [G] · {conf}")
            if town and sec != "honora":  # (dumviva-gk too)
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} loĝas en {town}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, c in years_seen: print(f"  {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-membroj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: UEA's honorary members, life members and guarantors in the UEA yearbooks 1920–1936 (cupel 32), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's honorary members, life members and guarantors, UEA yearbooks 1920–1936, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-membroj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + "\n" for y, c in years_seen))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4]} · «{r[6]}» · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


if __name__ == "__main__":
    main()
