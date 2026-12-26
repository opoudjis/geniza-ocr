#!/usr/bin/env python3
"""UEA's officers, its Komisiono and Komitato, and the Central Office's staff, in the UEA yearbooks 1920–1936
(cupel 32), read by tool (runbook D4c; Ezri, 2026-12-16, the third of the name lists' kinds, the editor 16:5x and approved 21:5x; it loads the LK tool for its countries and the join).

The pages (PAGES, found 2026-12-16 by their headings): the UEA page («Universala Esperanto-Asocio», «Komitato de
UEA», 1920 and 1927–1936) and the Central Office's («Centra Oficejo de UEA», 1920–1936). Three layouts:

    Prezidanto: Dro EDMOND PRIVAT, 12 Bd. du Théâtre, Genève.        a role, the holder (or the holder on the next line)
    Komisiono de UEA. / Sroj BLAISE, BOUVIER, GENERMONT, …            run on, surnames only
    Komitato de UEA. / P. BLAISE, Manor Way, …, Middlesex, Angl.      one a line, the forename first, the address
    Oficistoj: J. HUMBEL, Fino E. DAMON-PICHAT.                       run on

A window ends at the next list's heading (honorary or life members, guarantors, the Lingva Komitato, the Akademio).
Lines in the forms the profiles hold: {ofico: prezidanto, UEA}, {ofico: vicprezidanto, UEA}, {ofico: komitatano, UEA},
{ofico: direktoro, UEA} …; {loĝado: ‹town›} for an address.

  uea-jarlibro-komitato-extract.py --show YEAR
  uea-jarlibro-komitato-extract.py --hits H --tag T [--years …] [--rulings R] [--write] [--dump FILE]
"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
# THE SET (cupel 33a, step 4; 2026-12-22, Garak; the editor 01:1x): «--set c33a» passes through to the LK tool (and so to
# Ezri's join) and reads UEA's yearbooks 1947–1964, part I (main33 below); without it, cupel 32 exactly as before
SET = _argv[_argv.index("--set") + 1] if "--set" in _argv else "c32"
if "--set" in _argv: i_ = _argv.index("--set"); _argv = _argv[:i_] + _argv[i_ + 2:]
sys.argv = [_argv[0]] + (["--set", SET] if SET != "c32" else [])
_spec = importlib.util.spec_from_file_location("lk", os.path.join(ROOT, "tools", "uea-jarlibro-lk-extract.py"))
LK = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LK)
sys.argv = _argv
assert LK.SET == SET, f"the {SET} settings did not take"
OJ, GX, DX, D = LK.OJ, LK.GX, LK.DX, LK.D

STEM = "komitato"
PAGES = {1920: [107], 1921: [71], 1922: [110], 1923: [116], 1924: [188], 1925: [246], 1926: [167], 1927: [121, 122, 202],
         1928: [122, 123, 222], 1929: [19, 20, 31], 1930: [70, 71, 82], 1931: [83, 84], 1932: [75, 76], 1933: [108, 109],
         1934: [94, 95], 1935: [9, 10, 17], 1936: [11, 12, 13]}
END = re.compile(r"(?i)^\W{0,4}(?:Honora\w*\s+membr|HONORA\s+MEMBRARO|D\w{0,2}mviv|Personoj\s+far|(?:Listo\s+de\s+la\s+)?Garanti|Lingva[\s-]*Komitat|Akademi|Patron)")
ROLES = [("honora prezidanto", r"Honora\s+prezid\w*"), ("prezidanto", r"Prezid\w*(?:\s+de\s+U\.?\s?[EÉ]\.?\s?A\.?)?(?:\s*\([^)]*\))?"),
         ("vicprezidanto", r"Vi[ce]e?-?\s?prezid\w*"), ("ĝenerala sekretario", r"[ĜGC]enerala\s+Sekretari\w*"),
         ("direktoro", r"Direktor\w*(?:\s+de\s+UEA)?"), ("sekretario de «Esperanto»", r"Sekretario\s+de\s+.{0,3}Esperanto.{0,3}"),
         ("sekretario-kasisto", r"Sekr\w*\.?\s*-\s*Kasist\w*"),   # 1930 PDF 82 «Sekr.-Kasistino:» (DO8, 2026-12-19)
         ("sekretario", r"Sekretari\w*"), ("kasisto", r"Kasist\w*"), ("oficisto (korespondado)", r"Korespondado"),
         ("oficisto", r"Oficist\w*"), ("redaktoro", r"Redaktor\w*")]
ROLE_RX = re.compile(r"(?i)^\W{0,3}(?P<role>" + "|".join(f"(?P<r{i}>{rx})" for i, (_n, rx) in enumerate(ROLES)) + r")(?:\s*[:;.]\s*(?P<rest>.*)|\s*$)")   # a role with no colon, its holder below («Prezidanio de UEA», 1931)
KOMITATO = re.compile(r"(?i)^\W{0,3}(?:[a-zĵı]\s+)?Komitato(?:\s+de\s+U\S{1,6})?\W{0,3}:?\s*$")   # «Komitato de UEÄ» (1934), «KOMITATO DE UEA:»
KOMISIONO = re.compile(r"(?i)^\W{0,3}(?:Administra\s+)?Komisiono(?:\s+de\s+U\.?\s?E\.?\s?A\.?)?\W{0,3}:?\s*(?P<rest>.*)$")
TITLES = r"(?:Kortega\s+Konsilisto|Le\wt\.-Kolonelo|Kolonelo|Intendanto-Generalo|Kort\.|Kons\.|Generalo|Rektoro|Prof\.?|Pro|D\s?[rI]\s?[oO0]\.?|D-ro|Dr\.?|Sro|S-ro|Sroj|S-roj|Sino|S-ino|Fino|F-ino|Inĝ\.?|Ing\.|Pastro|Kapitano)"
KIND = {"komitatano": "ofico: komitatano, UEA", "komisionano": "ofico: membro de la Komisiono, UEA"}


def holder(text):
    """(name, address, town) from «NAME, address, Town, Country.», the forename first."""
    text = re.sub(r"^\W*(?:" + TITLES + r"\s+)+", "", text.strip()).strip()
    text = re.sub(r"(?<=[.,])\s+[lI|!]\s*$", "", text)   # a stray letter after the close («Germanio. l», 1928)
    raw = [c for c in text.split(",") if c.strip(" .;")]
    ch = [c.strip(" .;") for c in raw]
    if not ch: return "", "", ""
    name = re.sub(r"\s+(?:" + TITLES + r")$", "", ch[0]).strip(" .")
    name = re.sub(r"\s*\(.*$", "", name)
    rest = ch[1:]

    def notown(c, r):
        c0, r0 = re.sub(r"\s*\(.*$", "", c).strip(" ."), re.sub(r"\s*\(.*$", "", r).strip()
        return (LK.COUNTRY.match(c) or LK.ISCOUNTRY.search(c) or re.fullmatch(r"[A-Z]{1,3}|[IVX]+", c)
                or re.search(r"\set\s", c0)                                        # a département («Saone et Loire», 1928)
                or re.fullmatch(r"(?:[A-ZÀ-Ž]\.\s*)+[A-ZÀ-Ž]?\.?", r0)            # initials: a title («L. K.», 1934) or «N. Y.»
                or (re.fullmatch(r"(?:[A-ZÀ-Ž]\.\s*)+\S+", r0) and LK.COUNTRY.match(r0.split()[-1].strip(" .")))   # «N. Y. Usono»
                or (re.match(r"([^\s.]+)\.\s", c0) and LK.COUNTRY.match(re.match(r"([^\s.]+)\.\s", c0).group(1)))   # «Polujo. Andreo Ce», the next member run in (1930)
                or (re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-žĉĝĥĵŝŭ]+io", c0) and c0 != "Tokio"))   # a country in -io («Sudslavio»)
    pairs = [(c, r) for c, r in zip(rest, raw[1:]) if not notown(c, r)]
    # an abbreviation of a region, two or three letters and a stop («Sa. (Germ.)» for Saxony, 1932–1934), never the
    # town while another chunk is left
    keep = [c for c, r in pairs if not re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]{0,2}\.", re.sub(r"\s*\(.*$", "", r).strip())]
    tw = keep or [c for c, _r in pairs]
    town = re.sub(r"\s*\(.*$", "", tw[-1]).strip(" .“”\"'") if tw else ""
    town = re.sub(r"\s+[A-Z]\.\s?[A-Z]\.\s?\w?$|\s+[A-Z][a-z]{1,7}\.\)$", "", town)   # «London W.C.l», «Philadelphia Pennsyl.)»
    town = re.sub(r"\s+(?:[IVX]+|\d+\s?\w{0,2}|[A-Z]{1,2}\s?\d*|[A-Z]\.?\s?\d+)\.?$", "", town).strip(" .,-")
    if re.search(r"\d", town) or DX.STREET.search(town) or len(town.split()) > 3: town = ""
    return name, ", ".join(rest), town


def entries(y):
    """[(role, name, address, town, pdf, line, raw)] for year y."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); out = []
    mode, pending, plural, lastp, fako, country_next = None, None, False, None, None, False
    staff = None   # the staff run on over lines (DO8, 2026-12-19): (pdf, line, raw, text)
    for p in PAGES[y]:
        if lastp is None or p != lastp + 1: mode, pending, fako = None, None, None   # a list runs on to the next page (1930's committee)
        lastp = p
        for n, raw in pl.get(p, []):
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")
            if staff is not None:
                # «Oficistoj: F-ino Mary L. Kapfer (Membro-registrado, servoj); / F-ino Renée Rivollet (…); Alfred / Rehmann
                # (…)» (1932–1933): the lines after are the list's while it is open (it ends «;» or on no stop)
                if s and not ROLE_RX.match(s) and not END.match(s) and staff_open(staff[3]):
                    staff = (staff[0], staff[1], staff[2] + " " + s, staff[3] + " " + s); continue
                out += staff_rows(staff); staff = None
            if not s: continue
            if END.match(s) and len(s) < 70:
                mode, pending, fako = None, None, None
                continue
            mo = re.match(r"(?i)^\W{0,3}(?:(?P<co>C\w{3,6}\s+Oficejo|Internacia\s+Esperanto-Oficejo)|Universala\s+Esperanto)", s)
            if mo: mode, pending, fako = ("oficejo" if mo.group("co") else "uea"), None, None; continue
            mf = re.match(r"^\W{0,3}Fako\s+de\s+(?P<f>[A-ZÀ-Ž][\wÀ-ž]+\s+Aferoj)\s*:?\s*$", s)   # «Fako de Eksteraj Aferoj:» (1934)
            if mf: fako, pending = f"Fako de {mf.group('f')} de UEA", None; continue
            if KOMITATO.match(s): mode, pending, fako = "komitatano", None, None; continue
            mk = KOMISIONO.match(s)
            if mk and len(s) < 120:
                mode = "komisionano"
                if mk.group("rest").strip(): out += [("komisionano", c, "", "", p, n, s) for c in run_on(mk.group("rest"))]
                continue
            if re.match(r"^\W{0,3}\((?:Oficda|Honora\s+kaj)", s): continue
            mr = ROLE_RX.match(s)
            if mr and len(mr.group("role")) < 45:
                role = next(ROLES[i][0] for i in range(len(ROLES)) if mr.group(f"r{i}"))
                # the group: a Fako's under its heading (1934); a secretary or cashier on the Central Office's page its (1929)
                ro = role + (f"|{fako}" if fako else "|Centra Oficejo de UEA" if mode == "oficejo" and role in ("sekretario", "kasisto", "sekretario-kasisto") else "")
                rest = (mr.group("rest") or "").strip()
                if not rest: pending = ro; plural = bool(re.search(r"oj\b", mr.group("role"))); continue
                if role == "oficisto" and "(" in rest:   # the staff with their tasks in brackets (DO8)
                    staff = (p, n, s, rest); continue
                if (role == "oficisto" and "," in rest and not re.search(r"\d", rest)) or (role in ("oficisto", "vicprezidanto") and " kaj " in rest):   # 1929: «Johannes Karsch, Dresdener Str. Go» is one holder
                    out += [(ro, c, "", "", p, n, s) for c in run_on(rest)]
                else:
                    name, addr, town = holder(rest); out.append((ro, name, addr, town, p, n, s))
                continue
            if pending:
                # a plural role keeps its holders line by line («Vic-prezidantoj :» and two names, 1935)
                if plural and out and out[-1][0] == pending and not re.match(r"^\W{0,3}(?:" + TITLES + r"\s+)*[A-ZÀ-Ž][\wÀ-ž.'\-]*\s", s):
                    pending = None
                else:
                    name, addr, town = holder(s); out.append((pending, name, addr, town, p, n, s))
                    if not plural: pending = None
                    continue
            prefixed = False
            if mode == "komitatano":
                if re.fullmatch(r"\W{0,3}[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž\-]+(?:\s[A-Z][\wÀ-ž]+)?\s*:\s*", s): country_next = True; continue   # «Svislando :» alone, its member below (1935)
                s2 = re.sub(r"^\W{0,3}[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž\-]+(?:\s[A-Z][\wÀ-ž]+)?\s*:\s*", "", s)   # «Aŭstrio : NAME, …» (1935 on)
                prefixed, s, country_next = s2 != s or country_next, s2, False
                if re.match(r"^\W{0,3}[IVX1l]{1,3}\.\s+Membroj", s): continue
            if mode == "komisionano" and (re.match(r"^\W{0,3}(?:S-?roj|[A-ZÀ-Ž]{3})", s) or (re.search(r"[;,]", s) and not re.search(r"\d", s) and len(s) < 100)):
                out += [("komisionano", c, "", "", p, n, s) for c in run_on(s)]; continue
            if mode == "komitatano":
                # two members run on one line («…Bratislava. Prof. Ing. C. Scholze, …», 1935–1936): split at a stop and a
                # title; a title left alone at the end is the next line's («Bratislava. Prof,» / «Ing. CĈ. Scholze», 1935)
                s = re.sub(r"(?<=\.)\s+(?:" + TITLES + r")[.,]?\s*$", "", s)
                parts = re.split(r"(?<=\.)\s+(?=(?:(?:" + TITLES + r")[.,]?\s+)+[A-ZÀ-Ž])", s, maxsplit=1)
                if re.fullmatch(r"\W*(?:(?:" + TITLES + r")[.,]?\s*)+", parts[0]): parts = [s]   # «Prof. D-ro St. Kamaryt» is one
                for k, s in enumerate(parts):
                    prefixed = prefixed or k > 0
                    mn = re.match(r"^\W{0,3}(?P<t>(?:" + TITLES + r"\s+)*)(?P<nm>(?:[a-zà-ž][\wÀ-ž]{0,2}\.\s+)?(?:(?:['’‘]?[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’.\-]*|3\.|de|da|del|di|du|la|le|van|von|der|den|ten)\s+){0,3}[A-ZÀ-ŽĈĜĤĴŜŬ!][\wÀ-žı'’!\-]{2,})\s*[,(]", s)
                    last = out[-1] if out and out[-1][0] == "komitatano" and out[-1][4] == p else None
                    # a wrapped address line is no member («St. Liĉvin, Gand.», «Asocio, High Holborn», 1935): a new member
                    # needs a country before it, or the last line closed, and a name of two words or a title; after an unclosed
                    # line a title, an initial or a surname in capitals will do (1927–1928 end a line with «,»: «Usono,» /
                    # «HENRI PETIAU»), never «West Philadelphia» (1929–1931) or «St. Liĉvin» (1935); a garbled
                    # initial («löd. Stettler», 1935) and a particle («M. Rollet de !’Isle», 1936) are the name's
                    strong = mn and (mn.group("t") or re.search(r"(?:^|\s)[A-ZÀ-Ž]\.", mn.group("nm")) or re.search(r"\b[A-ZÀ-ŽĈĜĤĴŜŬ]{3,}\b", mn.group("nm")))
                    if mn and not prefixed and (last and not strong and not re.search(r"[.)]\s*\W?$", last[6]) or not (mn.group("t") or len(mn.group("nm").split()) >= 2)):
                        mn = None
                    if mn:
                        name, addr, town = holder(s); out.append(("komitatano", name, addr, town, p, n, s))
                    elif out and out[-1][0] == "komitatano" and out[-1][4] == p:   # an address wrapped onto the next line
                        r_, nm, ad, tw_, pp, nn, rw = out[-1]
                        _n2, ad2, tw2 = holder(rw + " " + s)   # the raw line keeps its commas («lim., / Milano.», 1935)
                        out[-1] = (r_, nm, ad2, tw2 or tw_, pp, nn, rw + " " + s)
    if staff is not None: out += staff_rows(staff)
    return out


def staff_open(text):
    """A staff list still running: it ends «;» or with no stop or bracket closing it."""
    t = text.rstrip()
    return t.endswith(";") or not re.search(r"[.)]\W?$", t)


def staff_rows(st):
    """The staff as rows, each with the task in its brackets: «oficisto (membro-registrado, servoj)»."""
    p, n, raw, text = st; out = []; depth = 0; cur = ""
    for ch in text:
        depth += (ch == "(") - (ch == ")")
        if ch == ";" and depth <= 0: out.append(cur); cur = ""
        else: cur += ch
    out.append(cur)
    rows = []
    for c in out:
        m = re.match(r"^\s*(?P<nm>[^()]+?)\s*(?:\((?P<f>[^)]*)\)*)?\s*\.?\s*$", c)
        if not m: continue
        nm = re.sub(r"^(?:" + TITLES + r"\s+)+", "", m.group("nm").strip(" .,;")).strip()
        if not nm or not re.search(r"[A-ZÀ-Ž]", nm) or re.search(r"\d", nm): continue
        f = (m.group("f") or "").strip(" .,").lower()
        rows.append(("oficisto" + (f" ({f})" if f else ""), nm, "", "", p, n, raw))
    return rows


def run_on(text):
    """Names run on at commas and «kaj» («Sroj BLAISE, BOUVIER, Dro PRIVAT»; «J. HUMBEL, Fino E. DAMON-PICHAT»)."""
    text = re.sub(r"^\W*(?:S-?roj|Sroj)\s+", "", text.strip()).rstrip(" .")
    text = re.sub(r"\b([A-ZÀ-Ž])\s*,\s*(?=[A-ZÀ-Ž]\.?\s)", r"\1. ", text)   # «E, DAMON-PICHAT»
    out = []
    for c in re.split(r"[,;]\s*|\s+kaj\s+|\s*—\s*", text):
        c = re.sub(r"^(?:" + TITLES + r"\s+)+", "", c.strip(" .;")).strip()
        if c and re.search(r"[A-ZÀ-Ž]", c) and not re.search(r"\d", c): out.append(c)
    return out


# ===== CUPEL 33a (UEA 1947–1964, part I; step 4; 2026-12-22, Garak; the editor 01:1x) =====
# The UEA page, found 2026-12-22 (scratchpad c33a/lists33.py, komheads33.py): «Universala Esperanto-Asocio», the officers (a role,
# its holder on the next line: «Prezidanto: / Prof. D-ro Giorgio Canuto»), «Komitato:» and its members one an entry, the SURNAME
# FIRST («Adamson, Einar, 18 Värmlandsgatan, Göteborg, Svedujo.»; «Lapenna, Prof. D-ro Ivo, 77, Grasmere Av., …»), then
# «Observantoj:» (no Komitato members: no lines), the board («Estraro:», «ESTRARO DE U.E.A.»: its officers, «Membroj:», the Central
# Office's director and the editor of «Esperanto») and, 1952–1955, the Central Office's page (its general secretary). 1947 opens
# with the board («Estraro : / Prezidanto: Hans Kürsteiner, …»). The scan runs over the page and the four after it and stops at
# the second «Universala Esperanto-Asocio» but for a Central Office's page, whose roles are read up to its prose.
PAGES33 = {1947: [20], 1948: [8, 9], 1949: [9, 10], 1950: [8, 9], 1951: [6, 7, 8], 1952: [10, 11, 12], 1953: [8, 9, 10], 1954: [6, 7, 8],
           1955: [10, 11, 12], 1956: [14, 15, 16], 1957: [12, 13, 14, 15], 1958: [12, 13, 14, 15, 16], 1959: [22, 23, 24, 25, 26],
           1960: [10, 11, 12, 13, 14], 1961: [10, 11, 12, 13, 14], 1962: [10, 11, 12, 13, 14], 1963: [12, 13, 14, 15, 16], 1964: [8, 9, 10, 11]}
UEA33 = PAGES33   # the years
FORE33 = {1948, 1949, 1950}   # the Komitato printed the forename first («E. Adamson, Värmlandsgatan 18, …»); else the surname first
NOOFF33 = {1957}   # the UEA page's officers OCR'd with the next column («Prezidanto: Guillaume / Prof. D-ro Giorgio Canuto Francu»): the board has them
ROLES33 = [("honora prezidanto", r"Honoraj?\s+Prezid\w*"),
           ("vicprezidanto kaj aganta prezidanto", r"Vi?[iel][ce]{1,2}-?\s?[Pp]rezid\w*\s+kaj\s+[Aa]ganta\s+[Pp]rezid\w*"),   # Holmes, 1961–1962 (Ezri, 2026-12-22 02:1x: as the yearbooks print it)
           ("vicprezidanto", r"Vi?[iel][ce]{1,2}-?\s?[Pp]rezid\w*"),
           ("prezidanto", r"Prezid\w*"), ("ĝenerala sekretario", r"[ĜGC&]en[ec]rala\s+[Ss]ekretari\w*"),
           ("direktoro", r"Direktor\w*(?:\s+de\s+la\s+Centra\s+Ofic\w*)?"), ("redaktoro de «Esperanto»", r"Redaktor\w*\s+de\s+\W{0,2}\s?Esperanto\W{0,3}"),
           ("membro de la Estraro", r"Mem\w{1,4}j"), ("administranto", r"Administrant\w*")]
# a role, after the margin's scrap («rida) Generala Sekretario : …», «ĥ Vic-Prezidantoj :», «wl Direktorino …», 1960)
MARGIN33 = r"(?:\S{1,8}\s{2,}|[^\sA-ZÀ-Ž:][^\s:]{0,5}\s+)"   # the margin's scrap before a line («lo | Kŭhlmann», «reiro, | ESTRARO», 1951 PDF 7)
ROLE33 = re.compile(r"^" + MARGIN33 + r"?\W{0,3}(?P<role>" + "|".join(f"(?P<r{i}>{rx})" for i, (_n, rx) in enumerate(ROLES33)) + r")\s*[:;]\s*(?P<rest>.*)$")
LABEL33 = re.compile(r"^(?:[^\sA-ZÀ-Ž:][^\s:]{0,5}\s+)?\W{0,3}[A-ZÀ-Ž][\wÀ-ž]+(?:\s+[\wÀ-ž\"„”“'.]+){0,4}\s*:\s")   # «Konstanta Kongresa Sekretario: …», «Banko : …», «Helpredaktoro : …»
KOMITATO33 = re.compile(r"(?i)^\W{0,3}Kom\w{3,6}o\s*:?\s*(?:\S.{0,12})?$")   # «Komitato :», «Komiitato :», «KOMITATO:», 1957's «Komitato: Tel.: L»
ESTRARO33 = re.compile(r"(?i)^(?:\S{1,8}\s{2,})?\W{0,3}Estraro(?:\s+de\s+U\.?\s?E\.?\s?A\W{0,3})?\s*:?\s*\W{0,3}\w{0,2}$")
UEAHEAD33 = re.compile(r"(?i)^\W{0,3}Universala\s+Esperanto-?\s?.socio")
OFICEJO33 = re.compile(r"(?i)^\W{0,3}(?:Centra|Administra)\s+Oficejo\s*:?\s*$")
OFF33 = re.compile(r"(?i)^\W{0,3}(?:Observant\w*|LIBRO|Honora\s+(?:Membraro|Patron)|HONORA\s+PATRON|Patronoj|Administrado\W|Delegitoj\W)")
TITLES33 = r"(?:Prof\.?|Prot\.?|D-?ro|D-?rino|Dr\.?|Kapitano|Kap\.?|Mag\.?|In[gĝ$&ßd]\.?|In\.|lnĝ\.?|Ing\.?|Ir\.?|S-?ino|F-?ino|S-?ro|Dott\.?|Intendanto-Generalo|O\.?\s?B\.?\s?E\.?|M\.A\.?|B\.A\.?)"
ENTRY33 = re.compile(r"^\W{0,2}(?P<sur>[A-ZÀ-Ž][^\s,]+(?:\s(?:van\s|de\s|von\s)?[A-ZÀ-Ž][^\s,]+){0,2}),\s+(?P<rest>\S.*[,(].*)$")   # «Borove£ki, D-ro I., …»; a comma or bracket after: «Durham, Anglujo.» is no entry
# a forename-first member (1948–1950): titles, then initials or a forename, then the surname, and a comma
ENTRYF33 = re.compile(r"^\W{0,2}(?:" + TITLES33 + r"\s+)*(?:(?:[A-ZÀ-Ž][a-zà-ž]{0,2}\.\s?){1,3}|[A-ZÀ-Ž][a-zà-ž]+\s)(?:[a-z]{1,3}\s)?[A-ZÀ-Ž][^\s,]+(?:\s[A-ZÀ-Ž][^\s,]+)?,\s")
# a holder under a role: a title or an initial, or a bare name closed by a stop («Hans Kürsteiner.»)
HOLDER33 = re.compile(r"^\W{0,2}(?:(?:" + TITLES33 + r")\s|(?:[A-ZÀ-Ž][a-z]?\.\s?)+[A-ZÀ-Ž]|[A-ZÀ-Ž][a-zà-ž]+\s+(?:[A-ZÀ-Ž]\.\s)?[A-ZÀ-Ž][\wÀ-ž'’\-]+(?:\s+[A-ZÀ-Ž][\wÀ-ž'’\-]+)?\s*(?:[.(]|,\s*(?=\d|estraran)|,?\s*$))")   # «Norman R. Smith, estrarano pri …, 75 South Ealing Road», not «Esperanto House, Heronsgate, …»
NOCLOSE33 = {1957}   # the next column run on to every line («…, Toulouse, Francujo, Holmes, |»): each «Surname, …» line is a member
# a county or region after the town, off before the town is read («Chorleywood, Herts., Anglujo»; «Lampertheim (Hess.)»)
REGION33 = re.compile(r"(?i)^\(?(?:Herts|Hertfordshire|Lancs|Lancashire|Mddx|Midd\w{0,2}sex|Surrey|Kent|Essex|Sussex|Beds|Co\.?\s+Durham|Durham|Yorks|Cheshire|Renfrewshire|"
                      r"Clackmannanshire|Fife|Hess|Saar|Texas|Calif|California|N\.?\s?Y|Pa|M\.?\s?G|Minas\s+Gerais|B\.?\s?d\.?\s?Rh|S\.?\s?(?:et|&|8)\s?O|P\.?\s?de\s?C|"
                      r"Pyr\.?\s?Or|Seine|Bs\.?\s+Aires|B\.?\s+Aires|Florida|Ont|Tenerife|Kan\.?\s+Insulo\w*)\W*$")
BRACK33 = r"\s*\((?:Hess|Calit|Calif|Seine|Florida|Ont|Minas\s+Gerais|Allier|Vaud|B\.?\s?d\.?\s?Rh|S\.?\s?(?:et|&|8)\s?O|P\.?\s?de\s?C|Pyr\.?\s?Or|Hte\.?\s?\w+|Bs\.?\s?Aires|B\.\s?Aires)\.?\)"


def closed33(t):
    """Is an entry closed: a stop or a bracket at the very end, a number, or its country («…, Pollando,», «… Jugoslavujo»); never
    inside an open bracket («Necochea (Bs.» / «Aires), F. C. Gral Roca, Argentino», 1951)?"""
    t = t.rstrip(" |!_~")
    if t.count("(") > t.count(")"): return False
    if re.search(r"[.)][\"'”’\s]*$|\d$", t): return True
    w = re.sub(r"[^\wÀ-ž-]", "", t.split()[-1]) if t.split() else ""
    return bool(LK.CUT33.match(w) or LK.COUNTRY33.match(w))


def town33k(addr):
    """The town: the region, a postcode and a district off («(13b) München», «684 Lampertheim», «Wien XIV/89», «London E 11»), then
    the LK tool's 33a reading."""
    addr = re.sub(BRACK33, "", addr)
    ch = []
    for c in addr.split(","):
        c = c.strip()
        if REGION33.match(c): continue
        c = re.sub(r"^\(\d{1,3}\w?\)\s*", "", c)   # «(13b) München»
        if not DX.STREET.search(c): c = re.sub(r"^\d{1,5}\s+(?=[A-ZÀ-Ž][\wÀ-ž\-]+(?:\s+\d{1,2})?$)", "", c)   # «684 Lampertheim», «2 Hamburg 20»
        c = re.sub(r"(?<=[a-zà-ž])\s+[IVXL]{1,5}(?:/\d+)?$", "", c)   # «Wien XIV/89»
        c = re.sub(r"(?<=[a-zà-ž])\s+(?:[NSEW]{1,2}\.?\s?[NSEW]?\.?\s?\d{1,2}\w?|[NSEW]B?\s?(?:\d{1,2}|ll|l1)|El1|E\s?ll)$", "", c)   # «London E 11», «London N.W.6»
        ch.append(c)
    t = LK.town33(", ".join(ch))
    return re.sub(r"(?<=[a-zà-ž])\s+(?:[NSEW]{1,2}|EB)$", "", t)


def member33(text, fore_first):
    """(name, address, town) of a Komitato entry. The surname first: «Lapenna, Prof. D-ro Ivo, 77, Grasmere Av., Wembley, Mddx.,
    Britujo. Tel.: …» → «Ivo Lapenna» (the forename is the second chunk's capitalised words after the titles; none if it is the
    address); the forename first (1948–1950): as an officer's."""
    text = re.sub(r"[.,;]?\s*\b[Tt]el\b\s*[.:,].*$", ".", text)   # the telephone and all after it
    if fore_first: return officer33(text)
    ch = [c.strip() for c in text.split(",")]
    sur = re.sub(r"^\W+", "", ch[0]).strip(" .")
    rest = ch[1:]
    fore = ""
    while rest:
        c = re.sub(r"^(?:" + TITLES33 + r"\s*)+", "", rest[0].strip()).strip()
        if not c.strip(" ."): rest = rest[1:]; continue   # a title alone («O.B.E.»)
        m = re.match(r"^(?:(?:[A-ZÀ-Ž][\wÀ-ž'’\-]*\.?|[A-ZÀ-Ž]\.)\s*){1,4}", c)
        if m and not re.search(r"\d", m.group(0)) and not DX.STREET.search(m.group(0)):
            fore = m.group(0).strip(); rest = ([c[m.end():].strip()] if c[m.end():].strip(" .") else []) + rest[1:]
        break
    while rest and re.fullmatch(r"\W*(?:" + TITLES33 + r"\W*)+", rest[0]): rest = rest[1:]
    addr = ", ".join(r for r in rest if r)
    return (f"{fore} {sur}".strip(), addr, town33k(addr))


def officer33(text):
    """(name, address, town) of a person printed the forename first («Prof. D-ro Giorgio Canuto, Via Chiabrera 37, Torino,
    Italujo.»; «E. Malmgren (Ĝeneralaj aferoj …)»; «D-ro Ivo Lapenna, estrarano pri kongresoj, 77 Gras-mere Avenue, …»), the
    margin's scraps off («j P. Petit», «E. Malmgren. A») and anything after a label («… Hans Jakob. di Helpredaktoro: …»)."""
    text = re.sub(r"\b([A-ZÀ-Ž]),\.", r"\1.", text)   # «L,. Bastien»
    text = re.sub(r"^[^()]*\)\s*,?\s*", "", text) if re.match(r"^[^()]*\)", text) and text.count(")") > text.count("(") else text   # a bracket closed from the last line
    text = re.sub(r"\s*\([^)]*\)?", "", text)   # the task in brackets
    text = re.sub(r",?\s*(?:helpsekretario\s+kaj\s+)?estraran[oe]\s+pri\s+[^,]*", "", text)
    text = re.sub(r"^([a-zà-ž])\.\s(?=[A-ZÀ-Ž])", lambda m: m.group(1).upper() + ". ", text.strip())   # «w. Herrmann»
    text = re.sub(r"\s+\S{0,3}\s*[A-ZÀ-Ž][\wÀ-ž]+(?:\s+[\wÀ-ž\"„”“'.]+){0,4}\s*:\s.*$", "", text)   # a label after: the next line's
    text = re.sub(r"^(?:[a-zà-ž]{1,4}\.?\s+|\W+\s*)", "", text.strip())
    text = re.sub(r"(?<=\.)\s+\S{1,2}\W*$", "", text)
    ch = [c.strip(" .") for c in text.split(",") if c.strip(" .")]
    while len(ch) > 1 and re.fullmatch(r"(?:(?:" + TITLES33 + r")\s*)*(?:[A-ZÀ-Ž][a-z]?\.?\s?)+", ch[0]):   # «D, Kennedy», «F-ino M. H, Vermaas», «W,. Auld»
        ch[0:2] = [ch[0].rstrip(". ") + ". " + ch[1]]
    if not ch: return "", "", ""
    name = re.sub(r"^\W*(?:" + TITLES33 + r"\s*)+", "", ch[0]).strip(" .")
    name = re.sub(r"\s+(?:" + TITLES33 + r")\W*$", "", name).strip(" .")
    name = re.split(r"(?<=[a-zà-ž]{2})\.\s+", name)[0]   # «Cecil C. Goldsmith. Esperanto House», «D. Kennedy. j D-ro I. Lapenna»: the next one's
    name = re.sub(r"(?:\s+[a-zà-ž][^)]*)?\)$", "", name).strip(" .")   # «H. Jakob)», «I. Lapenna juraj aferoj)»: a bracket's end
    rest = [c for c in ch[1:] if not re.fullmatch(r"\W*(?:" + TITLES33 + r"\W*)+", c)]
    addr = ", ".join(rest)
    return name, addr, town33k(addr) if addr else ""


def split33k(text, fore_first):
    """Members run on in one entry (the blind 40 ka33, E27: «… Brno, Ĉeĥo- di slovakujo. l PF. Weeke, v. Beverningkstraat 125, Den
    Haag …», 1949): split after a stop that closes a country when a new name follows, in the year's order, the margin's scrap
    (one to three characters) passed over."""
    nxt = (r"(?:(?:" + TITLES33 + r")\s+)*(?:[A-ZÀ-Ž][A-Za-z]?\.\s?){1,4}[A-ZÀ-Ž][^\s,]+," if fore_first
           else r"[A-ZÀ-Ž][^\s,]{2,}(?:\s[A-ZÀ-Ž][^\s,]+)?,\s+(?:(?:(?:" + TITLES33 + r")\s+)+[A-ZÀ-Ž]|[A-ZÀ-Ž][a-z]?\.|[A-ZÀ-Ž][a-zà-ž]+,)")   # not «Gdansk-Chelm, Pollando»
    parts, last = [], 0
    for m in re.finditer(r"([\wÀ-ž]+)\.\s+(?:\S{1,3}\s+)?(?=" + nxt + r")", text):
        if LK.CUT33.match(m.group(1)) or LK.COUNTRY33.match(m.group(1)) or re.search(r"(?:ujo|lando)$", m.group(1)):
            parts.append(text[last:m.start(1) + len(m.group(1)) + 1]); last = m.end()
    return [p for p in parts + [text[last:]] if p.strip()]


def entries33(y):
    """[(role, name, address, town, pdf, line, raw)] for year y; role «komitatano», an officer's, or «membro de la Estraro»."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); out = []
    mode, pending, seen_uea, cur, plural, taken = None, None, 0, None, False, 0   # cur: [role, kind, text, pdf, line, raw] being read
    def close():
        nonlocal cur
        if cur:
            role, kind, text, p, n, raw = cur
            if kind == "member":
                hs = [member33(t, y in FORE33) for t in split33k(text, y in FORE33)]
            else:   # several names run on one line under a plural role («L. Bastien, Hans Kürsteiner», 1950)
                parts = [x.strip(" .") for x in re.sub(r"\s*\([^)]*\)?", "", text).split(",")]
                if len(parts) > 1 and all(re.fullmatch(r"(?:(?:" + TITLES33 + r")\s*)*(?:[A-ZÀ-Ž][a-z]{0,2}\.\s?)*[A-ZÀ-Ž][\wÀ-ž'’\-]+(?:\s[A-ZÀ-Ž][\wÀ-ž'’\-]+)?", x) for x in parts) \
                        and all(len(x.split()) >= 2 for x in parts):
                    hs = [officer33(x) for x in parts]
                else:
                    hs = [officer33(text)]
            for name, addr, town in hs:
                if name and re.search(r"[A-ZÀ-Ža-zà-ž]{2}", name): out.append((role, name, addr, town, p, n, raw))
        cur = None
    for p in PAGES33[y]:
        for n, raw in pl.get(p, []):
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")
            if not s or OJ.junk(s): continue
            if UEAHEAD33.match(s):
                close(); seen_uea += 1; pending = None
                if seen_uea > 1 and mode not in (None, "uea") or seen_uea > 2: mode = "after"
                elif seen_uea == 1: mode = "uea"
                continue
            if mode == "after":
                if OFICEJO33.match(s): mode = "oficejo"
                continue
            if OFICEJO33.match(s): close(); pending = None; mode = "oficejo" if mode != "uea" else mode; continue
            if OFF33.match(s):
                close(); pending = None
                if mode == "oficejo": return out
                mode = "off"; continue
            if KOMITATO33.match(s): close(); mode, pending = "komitato", None; continue
            if ESTRARO33.match(s): close(); mode, pending = "estraro", None; continue
            if mode is None: continue
            mr = ROLE33.match(s)
            if mr and len(mr.group("role")) < 60 and mode != "komitato" or (mr and mode == "komitato" and (mr.group("rest") or "").strip()):
                close()
                if mode in ("komitato", "off"): mode = "estraro"   # a board printed with no heading (1951 PDF 7)
                role = next(ROLES33[i][0] for i in range(len(ROLES33)) if mr.group(f"r{i}"))
                if role == "membro de la Estraro" and mode == "uea" and y != 1947: role = None   # «Membroj» on the UEA page only in 1947's board
                if mode == "uea" and y in NOOFF33: role = None
                if role == "direktoro": role = "direktoro|Centra Oficejo de UEA"
                rest = mr.group("rest").strip()
                pending, plural, taken = role, bool(re.search(r"oj\b", mr.group("role"))), 0
                if rest and role: cur = [role, "officer", rest, p, n, s]; taken = 1
                continue
            if mode in ("estraro", "oficejo", "uea") and LABEL33.match(s):   # another label («Banko : …», «Konstanta Kongresa Sekretario: …»)
                close(); pending = None; continue
            if mode == "off": continue
            if mode == "komitato":
                s1 = re.sub(r"^" + MARGIN33 + r"(?=\W{0,2}[A-ZÀ-Ž“\"])", "", s) if not (ENTRYF33 if y in FORE33 else ENTRY33).match(s) else s
                me = (ENTRYF33 if y in FORE33 else ENTRY33).match(s1)
                if me and (cur is None or closed33(cur[2]) or y in NOCLOSE33):
                    close(); cur = ["komitatano", "member", s1, p, n, s]
                elif cur is not None:
                    cur[2] = (cur[2][:-1] if cur[2].endswith("-") else cur[2] + " ") + s
                continue
            if mode in ("uea", "estraro", "oficejo") and pending:
                # the holder(s) under a role: a new holder after a closed line and opening like a person («Membroj : / R. Llech-Walter,
                # … / D-ro In. Giordano Azzi, …»), else the address run on («Britujo.», «Amsterdam-O, Nederlando»)
                s2 = re.sub(r"^(?:[a-zà-ž]{1,4}\.?\s+|[^\wÀ-ž\s]+\s*)", "", s)
                if cur is not None and (not closed33(cur[2]) or not HOLDER33.match(s2)):
                    cur[2] = (cur[2][:-1] if cur[2].endswith("-") else cur[2] + " ") + s; continue
                if cur is None and not HOLDER33.match(s2): continue
                role = pending
                if not plural and taken:   # a singular role has one holder: after it, on the board, its other members («J. Guillaume (Kulturaj problemoj …)», 1955)
                    if mode != "estraro": pending = None; continue
                    role = "membro de la Estraro"
                close(); cur = [role, "officer", s2, p, n, s]; taken += 1
    close()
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
    """UEA's officers, Komitato and board in cupel 33a: the same join and the same kinds of line as cupel 32's."""
    if a.rulings: sys.exit("--rulings is cupel 32's only")
    if a.show:
        es = entries33(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(e[0] for e in es).items()))
        for role, name, addr, town, p, n, raw in es: print(f"  PDF {p} l. {n} {role[:22]:22} «{name}» · town «{town}» · {addr[:60]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(PAGES33)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"KOMITATO-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in PAGES33: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = entries33(y); seen = set()
        years_seen.append((y, collections.Counter(e[0] for e in es)))
        for role, name, addr, town, p, n, raw in es:
            role, _bar, grp = role.partition("|")
            cnt[f"read: {role}"] += 1
            if not name or not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 6: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            if label in getattr(LK, "SAME33", {}): label = LK.SAME33[label][0]   # «Setili» is SETÄLÄ (Ezri, 2026-12-22)
            if label and (g46 := gate46(label, name, town, int(str(date)[:4]))): label, verdict, how_ = "", g46, ""   # the card persons' gate
            s2 = ""
            if label:   # one initial alone wants a second sign (Ezri 14:55, 2026-12-22)
                v2, s2 = second33(label, name, y, addr, how_, town=town)
                if v2: label, verdict, how_ = "", v2, ""
            org = grp or "UEA"
            kind = KIND.get(role, f"ofico: {role}, {org}")
            if label and (label, kind) in seen: verdict = "line (jam en la jaro)"; label = ""   # the same office twice in a year (the UEA page and the board)
            rows.append([y, p, n, town, role, org, name, addr, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            seen.add((label, kind))
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(raw.split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧{s2})"
            shown = DX.clean_name(name) or name
            what = {"komitatano": "komitatano de UEA", "membro de la Estraro": "membro de la Estraro de UEA"}.get(role, f"{role} de {'la ' + org if org != 'UEA' else 'UEA'}")
            lines.append(f"- $$$ {hp} **{date}** · {{{kind}}} · {shown} estas {what}. · {anc} · {loc} · [G] · {conf}")
            if town:
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} loĝas ĉe {addr}. · {anc} · {loc} · [?] · {conf}")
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
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-komitato-extract.py --set c33a, {a.tag}, from the name search {os.path.basename(a.hits)}: UEA's officers, Komitato and board in UEA's yearbooks 1947–1964, part I (cupel 33a), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's officers, Komitato and board, UEA yearbooks 1947–1964, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-komitato-extract.py --set c33a. Do not hand-edit — re-run it.]`\n\n")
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
        es = entries(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(e[0] for e in es).items()))
        for role, name, addr, town, p, n, raw in es: print(f"  PDF {p} l. {n} {role[:14]:14} «{name}» · town «{town}» · {raw[:60]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(PAGES)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"KOMITATO-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in PAGES: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = entries(y)
        years_seen.append((y, collections.Counter(e[0] for e in es)))
        for role, name, addr, town, p, n, raw in es:
            role, _bar, grp = role.partition("|")   # «direktoro|Fako de Eksteraj Aferoj de UEA»
            cnt[f"read: {role}"] += 1
            if not name or not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 6: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            if verdict == "held: nur la familia nomo" and (y, p, name) in ruled:
                st_, ru, why = ruled[(y, p, name)]
                if ru == "sama" and DX.profile(st_): label, verdict, how_ = st_, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
            org = grp or ("Centra Oficejo de UEA" if role.startswith("oficisto") else "UEA")
            kind = KIND.get(role, f"ofico: {role}, {org}")
            rows.append([y, p, n, town, role, org, name, addr, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(raw.split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧)"
            shown = DX.clean_name(name) or name
            what = {"komitatano": "komitatano de UEA", "komisionano": "membro de la Komisiono de UEA"}.get(role, f"{role} de {'la ' + org if org != 'UEA' else 'UEA'}")
            lines.append(f"- $$$ {hp} **{date}** · {{{kind}}} · {shown} estas {what}. · {anc} · {loc} · [G] · {conf}")
            if town:
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} loĝas ĉe {addr}. · {anc} · {loc} · [?] · {conf}")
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
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-komitato-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: UEA's officers, Komisiono and Komitato and the Central Office's staff in the UEA yearbooks 1920–1936 (cupel 32), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's officers, Komisiono, Komitato and staff, UEA yearbooks 1920–1936, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-komitato-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + "\n" for y, c in years_seen))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4]} · «{r[6]}» · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


if __name__ == "__main__":
    main()
