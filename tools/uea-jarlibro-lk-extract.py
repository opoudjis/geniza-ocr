#!/usr/bin/env python3
"""The members of the Lingva Komitato (and, by their star, of its Akademio) in the UEA and IEL yearbooks 1924–1939
(cupel 32), read by tool (runbook D4c; Ezri, 2026-12-16, on Miles's hand-over of cupel 32's name lists,
dowse/uea-jarlibro-1920-1946/MILES-TO-EZRI-C32-LISTS-HANDOVER-2026-12-16.md, and the editor's ruling, 16:5x).

The list is printed one member a line, alphabetical, the address wrapping onto the next line:

    *CORRET, Dro Pierre, 97 Rue Royale, Versailles.
    Arnhold, Dro Heinrich, Tiergartenstr. 32, Dresden.          (1929 on, the surname in mixed case)
    Alberich Jofre, S., Perez Galdös, 45, Barcelona.            (1936 on, under «Membroj de la Lingva Komitato:»)

The pages: RANGES below, found 2026-12-16 by the list's density beside an LK heading (no list in 1920–1923, 1938 not in
the cupel, none in 1945–1946). Reading starts after the list's heading on its first page (LIST_HEAD) and ends at the
range's end or at a heading after it. The star: «La anoj kun steletoj montras la anojn de l'Akademio» (1924–1928 print
it; the years whose pages carry no such note are counted, the star then read the same way and the line marked).

The persons are joined as the other list tools join them (Ezri's join, tools/oficiala-jarlibro-extract.py loaded with
«--set c32» and not changed; the society tool's person test); the surname-alone holds go through the folder's triage
(grupoj_held_triage_2026_12_15.py --stem lingvakomitato), then this tool's «--rulings».

  uea-jarlibro-lk-extract.py --show YEAR
  uea-jarlibro-lk-extract.py --hits H --tag T [--years …] [--rulings R] [--write] [--dump FILE]
"""
import argparse, collections, csv, importlib.util, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
# THE SET (cupel 33a, step 4; 2026-12-21, Garak, on Ezri's hand-over and word): «--set c33a» reads UEA's
# yearbooks 1947–1964, part I; without it, cupel 32 exactly as before. The tools that load this one (komitato, membroj,
# institucioj) pass their own «--set» through it and read SET from here
SET = _argv[_argv.index("--set") + 1] if "--set" in _argv else "c32"
assert SET in ("c32", "c33a"), "--set c32 or c33a"
if "--set" in _argv: i_ = _argv.index("--set"); _argv = _argv[:i_] + _argv[i_ + 2:]
sys.argv = [_argv[0], "--set", SET]
_spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OJ)
_spec = importlib.util.spec_from_file_location("gx", os.path.join(ROOT, "tools", "uea-jarlibro-grupoj-extract.py"))
GX = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(GX)
sys.argv = _argv
DX, D = OJ.DX, OJ.D
assert OJ.SET == SET and D.endswith({"c32": "uea-jarlibro-1920-1946", "c33a": "uea-jarlibro-1947-1964"}[SET]), f"the {SET} settings did not take"

STEM = "lingvakomitato"
RANGES = {1924: (136, 138), 1925: (134, 136), 1926: (63, 65), 1927: (123, 125), 1928: (124, 126), 1929: (32, 35),
          1930: (15, 18), 1931: (78, 80), 1932: (15, 19), 1933: (12, 16), 1934: (35, 39), 1935: (65, 68),
          1936: (37, 40), 1937: (20, 23), 1939: (32, 36)}
LIST_HEAD = re.compile(r"(?i)Lingva[\s-]*Komitatanoj|Membroj\s+de\s+la\s+Lingva\s+Komitato|la[uŭ][\s-]*alfabe\w*\s+listo|^\W{0,4}Lingva\s+Komitato\W{0,4}$")
STAR_NOTE = re.compile(r"(?i)stelet\w*\s+montras")
ENTRY = re.compile(r"^\W{0,3}?(?P<star>[*“\"]|\+)?\s?(?P<sur>[A-ZÀ-ŽĈĜĤĴŜŬ][A-Za-zÀ-žĉĝĥĵŝŭÖÜÄöüä'’\- ]{1,32}?(?:\s\[[^\]]{1,40}\])?)\s?[,;]\s+(?P<rest>\S.*)$")
# a surname in capitals closed by a full stop for its comma («LUNDGREN. John, Hedemora», 1927)
ENTRY_CAPS_DOT = re.compile(r"^\W{0,3}?(?P<star>[*“\"]|\+)?\s?(?P<sur>[A-ZÀ-ŽĈĜĤĴŜŬ]{3}[A-ZÀ-ŽĈĜĤĴŜŬ'\- ]{0,30}?)\.\s+(?P<rest>[A-ZÀ-Ž]\S*,\s.*)$")
# a heading after the list (a wrapped address line, «Mallorca.», is none: 2026-12-16 trial)
END_HEAD = re.compile(r"(?i)^\W{0,3}(?:Akademi(?:o|aj)|Esperantista\s+Akademio|Sekcio|Konstanta|Internaciaj|Universala|Oficiala|Komitato\s+de|Estraro|Supera|Centra|Naciaj)\b[^,]{0,60}$")
TITLE = re.compile(r"(?i)^(?:Prof\.?\s*)?(?:D\s?[rIl1]\s?[oO0O]|D-ro|Dr\.?|Sino|S-ino|Fino|F-ino|Sro|S-ro|Inĝ\.?|Prof\.?|Pastro|Abato)\b\.?\s*")
COUNTRY = re.compile(r"(?i)^\(?(?:Ital|Pol|Belg|Hisp|Franc|Germ|Dan|Svis|Rum|Angl|Litov|Latv|Est|Cehoslov|Ĉeĥoslov|Bulgar|Japan|Brit|Skotl|"
                     r"Nederl|Holand|Svedujo|Sved|Norv|Finn|Hung|Aŭstr|Austr|Jugosl|SHS|Ruslando|Rusl|Ukr|Usono|U\.\s?S\.\s?A|U\.\s?S\.\s?S\.\s?R|Kanad|"
                     r"Brazil|Argent|Meksik|Ĉin|Cin|Hind|Egipt|Portug|Grek|Turk|Irland|Island|Aŭstrali|Australi)\w*\.?\)?$")
# a chunk that is a country or a region, not the town: an Esperanto country name, U.S.S.R, a county or département
ISCOUNTRY = re.compile(r"(?i)^\W*(?:\w+(?:ujo|lando)|Malta|Belgique|Deutschland|Italia|España|Polska|Holland|France|England|Scotland|Usono|U\.?\s?S\.?\s?S\.?\s?R\.?|U\.?\s?S\.?\s?A\.?|"
                       r"Seine[\w\-]*|Gironde\W*|Surrey|Sussex|Middlesex|Kent|Essex|Yorks?\.?|Lancs?\.?|Colorado|N\.\s?Br\.?(?:\s*\(\w+\))?|Hte\.?\s?Savoie|Marche|Toscana|Lombardia|Piemonte|Bayern|Baden|Westf\w*|Sachsen|Haute\s+Savoie|Alpes[\w\-]*)(?:\s*\([^)]*\)?)?\W*$")
COUNTRY_TAIL = re.compile(r"\s*\((?:[A-ZÀ-Ž][\w\s.\-]*?)\)\s*$")


def raw_entries(y):
    """[(star, surname, rest text, pdf, line, raw)] for year y."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); lo, hi = RANGES[y]
    out, started, note = [], False, False
    seq = [(p, n, re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")) for p in range(lo, hi + 1) for n, raw in pl.get(p, [])]
    seq = [x for x in seq if x[2]]
    # a blank line between entries (1936 on): the commonest gap between entry-shaped lines on one page is 2
    gaps = collections.Counter(b[1] - a[1] for a, b in zip(seq, seq[1:]) if a[0] == b[0] and ENTRY.match(a[2]) and ENTRY.match(b[2]))
    blank_sep = bool(gaps) and gaps.most_common(1)[0][0] >= 2
    def entryish(s): return bool(ENTRY.match(s)) and not re.match(r"(?i)\W{0,3}(?:Prezidanto|Vic|Sekretari|Direktor|Sekcio|Membroj|Akademi)", s)
    for k, (p, n, s) in enumerate(seq):
            if STAR_NOTE.search(s): note = True
            if not started:
                # the list starts at the first run of entries: 4 of this and the next 5 lines (2026-12-16: the headings
                # differ every year, «Lingva-Komitatanoj.», «Nomaro de l'anoj de la Lingva Komitato», none at all)
                if entryish(s) and sum(entryish(x[2]) for x in seq[k:k + 6]) >= 4: started = True
                else: continue
            m = ENTRY.match(s) or ENTRY_CAPS_DOT.match(s)
            # a wrapped address line that looks like an entry («Carnot, St. Cloud, Seine-et-Oise», 1936), where the surname
            # is not in capitals (1929 on): in the years that set a blank line between entries (1936 on), a line straight
            # under an unclosed entry is its wrap; in the others every entry-shaped line is an entry, unless the last one
            # ends in a hyphen (the first blind 40, 2026-12-16la: the rule «closed or initials» took Chavet, Tellini,
            # Fischer and others for wraps, losing them and giving their towns to the member before)
            if m and out and not re.search(r"[A-ZÀ-Ž]{3}", m.group("sur")) and not m.group("star"):
                gap = n - seq[k - 1][1] if k and seq[k - 1][0] == p else 99
                unclosed = not re.search(r"[.)\]»]\s*\W?$", out[-1][2])
                nxt = next((x[2] for x in seq[k + 1:k + 4] if ENTRY.match(x[2])), "")
                nk = akey2(ENTRY.match(nxt).group("sur")) if nxt else ""
                # in the years without blank lines (1929–1935), a wrap sorts out of order: after the next entry, while the
                # last sorts before it («Archdeacon … Quai» / «Carnot, St. Cloud, …» / «Arnhold», 1933)
                wrap_by_order = unclosed and nk and akey2(out[-1][1]) <= nk < akey2(m.group("sur"))
                # the order test alone (1932 mixes both layouts: the blank-line rule merged Arnhold into Andrejev)
                if wrap_by_order or out[-1][2].endswith("-"):
                    m = None
            if m and not re.match(r"(?i)(?:Prezidanto|Vic|Sekretari|Direktor|Sekcio|Membroj|Akademio)\b", m.group("sur")):
                # the alphabet ends the list: past T, an entry sorting before the last one is the page's next matter
                # (1939's advertisements after «van Zon», 1932's «Eldonejo Esperantista Voco» after «Zschepank»)
                k1 = akey(m.group("sur"))
                if len(out) >= 2 and akey(out[-1][1]) >= "T" and akey(out[-2][1]) >= "T" and k1 < "T":   # two past T: one misread is no end
                    return out, note, f"the alphabet ended at «{s[:40]}», PDF {p}, l. {n}"
                out.append([m.group("star") or "", m.group("sur").strip(), m.group("rest").strip(), p, n, s, 0])
            elif out and END_HEAD.match(s) and len(out) >= 5:
                return out, note, f"ended at «{s[:50]}», PDF {p}, l. {n}"
            elif out and out[-1][6] < 2:   # an address wraps onto two lines at most
                prev = out[-1]; prev[6] += 1
                prev[2] = (prev[2][:-1] if prev[2].endswith("-") else prev[2] + " ") + s
    return out, note, ("the list heading not found" if not started else "range end")


def akey(sur):
    """The surname's letter for the alphabet guard, the particles («van», «de», «von») and marks off."""
    s = re.sub(r"(?i)^[^A-Za-zÀ-ž]*(?:(?:van|von|de|der|den|du|la|le|ten|ter)\s+)*", "", sur)
    c = unicodedata.normalize("NFD", (s[:1] or "A").upper())[0]   # Ŝ, Ĉ, Ĵ, Ü to their base letter (Ŝupichova sorted after T)
    return c if "A" <= c <= "Z" else "A"


def akey2(sur):
    """The surname's first two letters, folded, for the wrap's order test."""
    s = re.sub(r"(?i)^[^A-Za-zÀ-ž]*(?:(?:van|von|de|der|den|du|la|le|ten|ter)\s+)*", "", sur)
    return "".join(c for c in unicodedata.normalize("NFD", s[:2].upper()) if "A" <= c <= "Z")


def parse(sur, rest):
    """(name as printed, forename, address, town, occupation-free rest)."""
    sur = re.sub(r"^[*“\"+]\s*", "", sur).strip()
    # an OCR space inside a surname in mixed case («Warin ghien», «U nderhill», «Uitterd yck»); not a particle («van Zon»)
    sur = re.sub(r"(?<=[A-Za-zÀ-ž])\s(?!(?:van|von|de|der|den|du|la|le|y|e|i|da|dos|del|ten|ter)\b)(?=[a-zß-ž])", "", sur)
    rest = re.sub(r"([.)])\s+\d{1,3}\s*$", r"\1", rest)   # the page's number run on at the foot («(Nederlando). 39»)
    rest = re.sub(r"\s*[—–-]+\s*\d{1,3}\s*[—–-]*\s*$", "", rest)   # «Jerusalem — 124» (the second blind 40, E32)
    ch = [c.strip(" ;") for c in rest.split(",")]
    ch = [c if re.fullmatch(r"(?:[A-ZÀ-ŽĈĜĤĴŜŬ][a-z]{0,2}\.\s?)+", c) else c.strip(" .") for c in ch]
    ch = [c for c in ch if c]
    fore = ""
    if ch:
        c0 = ch[0]
        t = TITLE.match(c0)
        c0 = TITLE.sub("", c0).strip() if t else c0
        if re.match(r"(?i)(?:Rua|Rue|Via|Calle|Strada|Ulica|ul\.|Avenida|Av\.|Avenue|Piazza|Plaza|Praça|Largo|Box|Caixa|Postkesto|Poŝtkesto)\b", c0):
            c0 = ""   # the chunk is the address (the second blind 40, E9: «Rua» taken for a forename)
        mi = re.match(r"((?:[A-ZÀ-Ž]\.\s?){1,3})\s*(\S.*)$", c0) if c0 else None
        if mi and not re.fullmatch(r"(?:[A-ZÀ-Ž]\.\s?){1,3}", c0):   # «G., Alberga. Finnlando» read as «G. Alberga» (E37)
            fore = mi.group(1).strip(); ch = [mi.group(2)] + ch[1:]; c0 = ""
        mk = re.match(r"((?:[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-žĉĝĥĵŝŭ]+\.?|(?:[A-ZÀ-Ž]\.\s?){1,3}))\s+(\S.*\d.*)$", c0)
        if mk and re.search(r"\d", c0) and not DX.STREET.search(mk.group(1)):   # «Minor, Karl. Hallerstr. 6» (blind 40, E2)
            fore = mk.group(1).rstrip("."); ch = [mk.group(2)] + ch[1:]; c0 = ""
        elif c0 and not re.search(r"\d", c0) and len(c0.split()) <= 4 and not DX.STREET.search(c0):
            fore = c0; ch = ch[1:]
        elif not c0:
            ch = ch[1:]
    # a title standing as its own chunk after the forename («KENN, Won, Dro, …»)
    while ch and TITLE.fullmatch(ch[0] + " ") or (ch and re.fullmatch(r"(?i)D\s?[rIl1]\s?[oO0]|D-ro|Prof", ch[0])): ch = ch[1:]
    addr = ", ".join(ch)
    # THE TOWN AFTER A FULL STOP (DO6, 2026-12-19: 73 entries of l6 with no town): «3 Cedar Villas, Bath. Angl. 2)»,
    # «Kilinskiego 30. Lodz, Pol.»: a chunk is cut again at a stop after a figure or after a word of three small letters
    # or more («Bath.», never «St. Maurice»), and a county glued on with a hyphen is no part of the town («Hanworth-Middlesex»)
    tw = [x.strip(" .") for c in ch for x in re.split(r"(?<=\d)\.\s+|(?<=[a-zà-žĉĝĥĵŝŭ]{3})\.\s+(?=[A-ZÀ-ŽĈĜĤĴŜŬ(])", c) if x.strip(" .")]
    tw = [re.sub(r"-(?:Middlesex|Surrey|Kent|Essex|Sussex|Herts|Hertfordshire)$", "", x) for x in tw]
    while tw and (COUNTRY.match(tw[-1]) or ISCOUNTRY.search(tw[-1]) or re.fullmatch(r"[IVX]+|\d+\w?\W?", tw[-1])): tw.pop()
    town = tw[-1] if tw else ""
    town = re.sub(r"\s*\(.*$", "", COUNTRY_TAIL.sub("", town)).strip(" “”\"'„")
    town = re.sub(r"^(?:en|ĉe|pral\.?\s*[A-Z]?\.?)\s+", "", town)   # «en Sao Paulo», «pral. A. Madrid»
    town = re.sub(r"\s+(?:[a-z]|pral\.?.*|[a-z]{1,2}\.)$", "", town).strip()   # «Kanton h», «Madrid pral.» (E16, E8): the OCR's or the address's tail   # «Epsom (Surrey», «Warszawa (Polujo)»
    town = re.sub(r"\s*\[[^\]]*\]?.*$", "", town)
    town = re.sub(r"\s+(?:[IVX]+|\d+\s?\w{0,2}|[A-Z]{1,2}\d?|W\.?\s?C\.?\s?\d?|Ve|e)\.?$", "", town).strip(" .")
    if re.search(r"\d", town) or DX.STREET.search(town): town = ""
    fore = re.sub(r"(?<![\w.])([A-ZÀ-ŽĈĜĤĴŜŬ]|Ad|Th|Ch|Edv|Ed)(?=\s|$)", r"\1.", fore)   # a bare initial («W Döhler»)
    name = f"{fore} {sur}".strip()
    return name, fore, addr, town


# ------------------------------------------------------------------ CUPEL 33a: the Akademio (and to 1949 the Lingva Komitato)
# (Garak, 2026-12-21). 1947–1949 print «Esperantista Lingva Komitato kaj Akademio», «Membroj de la Lingva Komitato:» and mark
# the academicians «(Akademiano)»; from 1950 «Akademio de Esperanto», «Membroj de la Akademio:». Before the members, the officers:
# «Prezidanto:», «Vic-Prezidanto(j):», «Generala Sekretario:», «Direktoroj de Sekcioj:» («Gramatiko: D-ro W. Lippmann, …»). An
# entry is the name first, then the address, closed by a blank line: «Julio Baghy, Rottenbiller u. 66.1.20, Budapest VII, /
# Hungarujo.» The page carrying the heading, found 2026-12-21 (scratchpad c33a/lists33.py), and the two after it; the list ends
# at the first line after a blank one that is no entry (no comma), once five members are read. A scrap after a blank line is
# no end and is passed over (2026-12-21, after the first dry run): the scan's strip of the facing page («derlando.», «rmanujo.»,
# «3erchtes-» at the top of 1959 PDF 69, 1960 PDF 55, 1963 PDF 104), a wrapped country («„Francujo.» 1947), a margin's OCR noise
# («1 Arnd A TE nn nenn nn» 1948, «y pod» 1951): short, or opening with no capital. Pages printed with no blank lines between the
# entries (1948 PDF 51, 1951 PDF 75): after an entry closed by its country, a line opening with a name and a comma is the next
# member, the name read also as «Teo Jung», with an OCR'd initial («1. Krestanov», «[. Krestanov», «Fr, W, van Zon») or behind
# the facing column's scrap («vegujo. I. Rotkviĉ», «hames, J. R. Scherer»).
HEAD33 = {1947: 51, 1948: 50, 1949: 58, 1950: 70, 1951: 74, 1952: 76, 1953: 80, 1954: 80, 1955: 88, 1956: 62, 1957: 50, 1958: 56,
          1959: 68, 1960: 54, 1961: 56, 1962: 58, 1963: 103, 1964: 58}
SECT33 = [(re.compile(r"(?i)^\W{0,3}Membroj\s+de\s+la\s+(?:Akademio|Lingva\s+Komitato)|^\W{0,3}Mem\w{1,4}j\s+de\s+la\s+Akademio"), "membro"),   # «Mempbroj» (1950, the blind 40 la33)
          (re.compile(r"(?i)^\W{0,3}V[il][ce]-?\s?Prezidant\w*\s*:"), "vicprezidanto"),
          (re.compile(r"(?i)^\W{0,3}(?:Ĝ|G|&|C)enerala\s+Sekretari\w*\s*:"), "ĝenerala sekretario"),
          (re.compile(r"(?i)^\W{0,3}Sekretari\w*\s*:"), "sekretario"),
          (re.compile(r"(?i)^\W{0,3}Direktoroj\s+de\s+Sek\w*\s*:"), "direktoro"),
          (re.compile(r"(?i)^\W{0,3}Prezidant\w*\s*:"), "prezidanto")]
PART33 = {"van", "von", "de", "der", "den", "du", "la", "le", "ten", "ter", "da", "dos", "del", "y"}
# a profile that is another's OCR reading: a cupel 33a line joined to it goes to the other (Ezri, 2026-12-22 00:5x: «V. Setili» is
# SETÄLÄ, Vilho; SETILI's 8 lines are Vilho Setili of Finland, 1912–1914, the OCR's reading of Setälä).
# Used also by the komitato tool
SAME33 = {"setili": ("setala", "SETILI estas la OSR-legaĵo de Setälä")}
SCRAP33 = re.compile(r"^(?:[^A-ZÀ-Ž].{0,29}|.{1,16})$")   # short, or no capital first: «derlando.», «y pod», «1 Arnd A TE nn nenn nn»
DEBRIS33 = r"(?:(?:[a-zà-ž][\wà-ž]{0,7}[.,]?|[IVX]{2,4},|\W{1,2}|\d{1,3},?|[A-ZÀ-Ž][a-z]?|[A-Z]{2})\s+){0,2}"   # «vegujo. », «hames, », «VII, », «arg 13, », the margin's «I », «Mi », «1 »
RUNON33 = re.compile(r"^" + DEBRIS33 + r"\W{0,2}(?:(?:D-?ro|Prof\.?|Ing\.?|Ir\.?|Mag\.?|F-ino|S-ino)\s+){0,2}(?:"
                     r"(?:[A-ZÀ-Ž1-9\[l][a-z]{0,3}[.,]{1,2}['’]?\s?){1,4}(?:[a-z]{1,3}\s)?\W?[A-ZÀ-Ž][\wÀ-ž'’-]+"   # «1. Krestanov», «Fr, W, van Zon»
                     r"|[A-ZÀ-Ž][a-zà-ž]{1,10}\s[A-ZÀ-Ž][\wÀ-ž'’-]+)[^,]{0,30},")   # «Teo Jung,»
# the facing column's scrap before a member's name, taken off («vegujo. I. Rotkviĉ», «arg 13, J. A. de Saldanha»); a particle stays
STRIP33 = re.compile(r"^(?:(?:(?!(?:van|von|de|der|den|du|la|le|ten|ter|da|dos|del)\s)(?:[a-zà-ž][\wà-ž]{1,7}[.,]?|[IVX]{2,4},|\d{1,3},)\s+){1,2}(?=\W{0,2}[A-ZÀ-Ž])"
                     r"|(?:\W{1,2}\s+)?(?:[A-ZÀ-Ž1-9]|\d{1,3})\s+(?=(?:D-?ro|Prof)\b)|(?:\W{1,2}\s+)?\d{1,3}\s+(?=[A-ZÀ-Ž])|[A-ZÀ-Ž][a-z]\s+(?=[A-ZÀ-Ž]\.\s))")   # «I D-ro P. Neergaard», «) 1 D-ro W. Lippmann», «Mi  J. Okamoto»


def country_closed(t):
    """Does the entry end with its country («…, Ĉeĥoslovakujo.», «… Hungarujo. h»)?"""
    t = re.sub(r"(?:\.\s+\S{1,2}\W{0,2})+$", ".", t.strip())
    if not t.endswith("."): return False
    tail = re.split(r",\s*", t[:-1])[-1].strip()
    return any(bool(COUNTRY.match(x) or ISCOUNTRY.search(x)) for x in (tail, tail.split()[-1] if tail.split() else ""))


def raw33(y):
    """[(role, name chunk, address, pdf, line, raw, academician)] for year y."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); h = HEAD33[y]
    seq = [(p, n, re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")) for p in range(h, h + 3) for n, raw in pl.get(p, [])]
    out, role, cur, members, blank = [], None, None, 0, True
    def close():
        nonlocal cur
        if cur: out.append(cur)
        cur = None
    for p, n, s in seq:
        if not s or OJ.junk(s):
            close(); blank = True; continue
        sec = next((r for rx, r in SECT33 if rx.match(s)), None)
        if sec:
            close(); role = sec; s = re.sub(r"^[^:]*:\s*", "", s) if sec != "membro" else ""; blank = True
            if not s: continue
        if role is None: continue
        if blank and role == "membro" and SCRAP33.match(s) and (re.search(r"[a-zà-ž]", s) or not re.search(r"[A-Za-zÀ-ž]", s)):
            continue   # a scrap: the facing page's strip, a wrapped country, the margin's noise (blank stays set)
        if blank and role == "membro" and members >= 5 and "," not in s:
            close(); return out, f"ended at «{s[:50]}», PDF {p}, l. {n}"
        if role == "direktoro" and re.match(r"^\W{0,3}[&A-ZÀ-Ž][\wÀ-ž ]{2,30}\s*[:;]\s+\S", s):   # «Gramatiko: D-ro W. Lippmann, …», one a line
            close(); sect, rest = re.split(r"\s*[:;]\s+", s, maxsplit=1)
            cur = ["direktoro de la sekcio " + sect.strip(" &").lower(), rest, p, n, s]; continue
        # an entry run on with no blank line before it (1947: «… Kobenhavn K, Danujo.» / «P. Nylen (Akademiano), …»): after a line
        # closed by a full stop, a line opening with initials and a surname and a comma is the next member
        if role == "membro" and cur is not None and not blank and re.search(r"\.\W{0,2}(?:\s\S{1,2}\W{0,2})?$", cur[1]) and re.match(
                r"^\W{0,2}(?:(?:D-?ro|Prof\.?|Ing\.?|Ir\.?|Mag\.?|F-ino|S-ino)\s+)?(?:[A-ZÀ-Ž][a-z]{0,3}\.\s?){1,4}(?:[a-z]{1,3}\s)?[A-ZÀ-Ž][\wÀ-ž'’-]+", s):   # «D-ro L. da Costa Porto …»
            blank = True
        elif role == "membro" and cur is not None and not blank and country_closed(cur[1]) and RUNON33.match(s):
            blank = True   # pages with no blank lines (1948 PDF 51, 1951 PDF 75): closed by its country, a name and a comma next
        # an officers' block prints one holder a line, closed or not («Prof. W. E. Collinson, Liverpool, Britujo» / «D-ro P.
        # Neergaard, Kopenhago, Danlando», 1964): a new line is a new holder unless the last broke a word or a list («Berchtes-»)
        if role != "membro" and cur is not None and not blank and not re.search(r"[-,]\s*$", cur[1]):
            blank = True
        if blank or cur is None:
            close(); cur = [role, re.sub(STRIP33, "", s) if role == "membro" else s, p, n, s]
            if role == "membro": members += 1
        else:
            cur[1] = (cur[1][:-1] if cur[1].endswith("-") else cur[1] + " ") + s
        blank = False
    close()
    return out, "range end"


def split33(role, text):
    """The holders of one block: an officers' block may hold several («J. Baghy, J. Grau Casas.», «A. Cseh, Hago, Nederlando; /
    D-ro E. Privat, Neuchätel, Svisujo.»): split at «;», and where every chunk is a name (initials and a surname), at the commas."""
    out = []
    if role == "membro":   # one member a block, but two columns run together (1951 PDF 75): split where a country closes and a name follows
        parts, last = [], 0
        for m in re.finditer(r"\b(?:[\wÀ-ž]+(?:ujo|uj|lando)|Usono|I[sz]raelo?|Brazilo)[.,]?\s+", text):
            if RUNON33.match(text[m.end():]):
                parts.append(text[last:m.end()]); last = m.end()
        parts = [re.sub(STRIP33, "", x) for x in parts + [text[last:]]]
    else:
        parts = text.split(";")
    for part in [x.strip(" .") for x in parts if x.strip(" .")]:
        ch = [c.strip(" .]") for c in part.split(",") if c.strip(" .]")]
        if role != "membro" and len(ch) >= 2 and all(re.fullmatch(r"(?:[A-ZÀ-Ž][a-z]{0,2}\.\s?)+[A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s[A-ZÀ-Ž][\wÀ-ž'’-]+)?", c) for c in ch):
            out += [(c, "") for c in ch]
        else:
            while len(ch) > 2 and re.fullmatch(r"(?:(?:Prof|D-?ro|Dr|Ing|Ir|Mag|Dipl)\.?\s*)*(?:[A-ZÀ-Ž][a-z]?\.?\s?)*", ch[0]) and ch[0].strip():   # «Fr, W, van Zon», «K, E. Vilborg», «Prof, D-ro W. E. Collinson», «D-ro W, Lippmann»
                ch[0:2] = [ch[0].rstrip(". ") + ". " + ch[1]]
            out.append((ch[0] if ch else part, ", ".join(ch[1:])))
    return out


AKAD33 = re.compile(r"\s*\(\w?kademian\w*\)", re.I)   # «(Akademiano)», the OCR's «(dkademiano)»
COUNTRY33 = re.compile(r"(?i)^(?:I[sz]raelo?|[UJ]sono|Palestin[oa]|Cyprus|Kipro|Brazilo|Kanariaj\s+Insuloj|Kanado|Aŭstralio|Argentino|Meksiko|Kubo|Peruo|Ĉilio|Urugvajo|Ĉinio|Hindio|Irano)\W*$")
CUT33 = re.compile(r"\W*(?:[\wÀ-ž]+(?:ujo|lando)|[UJ]sono|I[sz]raelo?|Palestino|Brazilo|Kanariaj\s+Insuloj)\b")   # the country opening a chunk («Brazilo. „ Evole 3»)
DEPT33 = re.compile(r"(?i)^(?:Seine(?:[- ]et[- ](?:Oise|Marne))?|Pas[- ]de[- ]Calais|Maine[- ]et[- ]Loire|Marne|Nord|Rh[ôo]ne|Gironde|Is[èe]re|Loire|"
                    r"Bouches[- ]du[- ]Rh[ôo]ne|Alpes[- ]Maritimes|H(?:au)?te\.?[- ]\w+|Somme|Oise|Aisne|Moselle|Calvados|Manche|Finist[èe]re|"
                    r"Pyr\.?\s?Or\.?|Pyr[ée]n[ée]es[- ]\w+|Doubs|Savoie|Allier|Cher|Indre|Sarthe|Orne|Eure|Yonne|Aube|Vosges|Meuse|Ardennes|"
                    r"T?Th[üuŭ]ringen|Russ\.?\s?Zone|Russ|Zone|Virginia|California|N\.?\s?Y\.?|Victoria|Surre[yv]|Middlesex|Kent|Essex|"
                    r"Sovet-?\s?Unio|Sovetunio|Sovetio)\W*$")


def name33(chunk):
    """The name as printed, forename first: «(Akademiano)» and the titles off, nothing reordered («J. Grau Casas» keeps its two
    surnames for the join)."""
    c = AKAD33.sub("", chunk).strip(" .]")
    c = re.sub(r"(?i)^(?:(?:Prof\.?|D-?ro|Dr\.?|D-?rino|Ing\.?|Inĝ\.?|Ir\.?|Dipl\.?|Gen\.?|Mag\.?|Pastro|F-ino|S-ino|S-ro|Fr\.)\s+)+", "", c).strip(" .]")
    c = re.sub(r"^\W+", "", c)
    c = re.sub(r"(?<=[A-ZÀ-Ž])\.['’]\s", ". ", c)   # «K.' Kalocsay»
    return re.sub(r"^(?:[a-z]{1,2}\.|[a-z])\s+(?=[A-ZÀ-Ž])", "", c)   # the margin's small letters before the name («m. A. R. Haferkorn», «i  J. Okamoto»)


def town33(addr):
    """The town of an address printed after the name: cupel 32's reading (parse) of the chunks, after the tail's debris of one or
    two letters («… Hungarujo. A»), the country, a French department or a region («Sevres, Seine et Oise», «Russ. Zone») are off."""
    addr = re.sub(r"(?:\.\s+\S{1,2}\W{0,2})+$", ".", addr)   # «… Usono. h», «… Svedujo. K )»: the margin's debris after the close
    addr = re.sub(r",\s*\d{1,2}\s+(?=[\wÀ-ž]+(?:ujo|lando)\b)", ", ", addr)   # «Thŭringen, 3 Germanujo»: the margin's digit before the country
    ch = [c.strip() for c in re.split(r",|(?<!\bSt)(?<!\bSte)(?<!\bS)\.\s+(?=[A-ZÀ-Ž])", addr) if c.strip(" .")]
    k = next((i for i, c in enumerate(ch) if i and (COUNTRY.match(c.strip()) or ISCOUNTRY.search(c) or CUT33.match(c.strip()))), None)
    if k is not None: ch = ch[:k]   # nothing after the country is the member's («Brazilo. „ Evole 3, Neuchatel», the next column)
    while ch and (len(re.sub(r"[^A-Za-zÀ-ž]", "", ch[-1])) <= 2 or DEPT33.match(ch[-1].strip(" .")) or COUNTRY.match(ch[-1].strip()) or ISCOUNTRY.search(ch[-1])
                  or COUNTRY33.match(ch[-1].strip()) or ch[-1].strip(" „\"'")[:1].islower()): ch.pop()   # «et L „», «verpool Ulano;»
    if not ch: return ""
    if re.search(r"\S\s+(?:California|Virginia)\W*$", ch[-1]): return ""   # «Los California», «W California»: the town lost in the wrap
    ch[-1] = re.sub(r"(?<=\S)\s+\w+(?:ujo|lando)\W*$", "", ch[-1])   # «Budapest VIII Hungarujo», «Mie panujo»: the comma lost
    while ch and len(re.sub(r"[^A-Za-zÀ-ž]", "", ch[-1])) <= 2: ch.pop()   # «Kobenhavn K. Mo Danujo»: «Mo» left
    if not ch: return ""
    return parse("Zz", "Zz, " + ", ".join(ch))[3]


# THE CARD PERSONS' GATE (cupel 33a only; Ezri 09:5x, 2026-12-22, the editor's yes). Ezri's
# reading of k33b and m33a: card persons joined on an initial or a town, at least 69 of 156 rows wrong (J. Guillaume to
# Charles-Édouard, H. Hodler, L. and Wanda Zamenhof, K. E. Gustafsson, A. Schäfer 1955, M. M. Villareal 1962 after the card
# person's death; Atanas Atanasov, J. Lloyd, L. Azeredo Coutinho other men). The boards' rule of e33d carried here, stricter:
# (1) no line dated after the card's †; (2) a card person stands only where the printed name gives one of the card's own
# forenames in full; (3) else the row is held «karta persono, por mana legado», except the rows Ezri stood as hand reader
# (STAND46; not L. Azeredo Coutinho). The card: the bingo card v1.1.3 (its stems, full names, †) and the smelt's frozen
# profiles (the boards tool's CARD33; a stem only there gives its forenames from its own words, and no †). Loaded on the
# first call, so cupel 32 never reads it. Carried into the delegates tool and lk (Ezri 12:0x, 2026-12-22: «J- Schmid» in l33c;
# the delegates' near forms, Grazzini → MEAZZINI); in the delegates a reading by hand or by a legilo takes the death gate only.
_C46 = {}
STAND46 = [("privat", r"(?:E\.|Edmond)\s*Privat"), ("coutinho", r"A\.\s*(?:C\.|Caetano)\s*Coutinho"),
           ("stamatiadis", r"A\.\s*Stamatiadis"), ("cejka", r"Th?\.?\s*[ČĈC]ejka"), ("nylen", r"Paul\s+Nyl[eé]n"),
           ("deligny", r"E\.\s*Deligny"),
           # Ezri 13:40, 2026-12-22, as hand reader: Gabriel Chavet and Paul Nylén in the Akademio; Emile Gasse, the insurer of
           # Le Havre, later of Hyères (the card's †1974 there); Carl Barthel of Frankfurt (†1960-02-10); Ágoston H. de Marich
           # (1883–1955). Left held: R. Lemaire of Lyon, A. Schmidt of Graz, Paul Blanc, every row after the †
           ("chavet", r"G\.\s*Ch[aä]vet"), ("nylen", r"P\.\s*Nyl[eé]n"), ("gasse", r"(?:E\.|Emil)\s*Gasse"),
           ("barthel", r"C\.\s*Barthel"), ("marich", r"A\.\s*H\.\s*de\s+Marich")]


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


def gate46(label, name, town, year, hand=False):
    """None where the join stands; else the held verdict."""
    c = _card46().get(label)
    if not c: return None
    fore, dy = c
    if dy and year > dy: return f"held: post la morto de la karta persono (†{dy})"
    if hand or any(_fold46(w.strip(".,")) in fore for w in name.split()): return None   # a reading by hand or by a legilo: the death gate only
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
    """The Akademio (and to 1949 the Lingva Komitato) of cupel 33a: the same join and the same lines as cupel 32's, the role printed."""
    if a.rulings: sys.exit("--rulings is cupel 32's only (cupel 33a takes no triage rulings: the editor 2026-12-21 17:53)")
    if a.show:
        es, how = raw33(a.show)
        print(f"{a.show}: {len(es)} blocks; {how}")
        for role, text, p, n, raw in es:
            for nm, addr in split33(role, text):
                name, town = name33(nm), town33(addr)
                print(f"  PDF {p} l. {n} {role:24} «{name}»{' (Akademiano)' if AKAD33.search(nm) else ''} · town «{town}» · {addr[:60]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(HEAD33)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"LINGVAKOMITATO-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    rows, lines, cnt, ends = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in HEAD33: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        body = "Lingva Komitato" if y <= 1949 else "Akademio"
        es, how = raw33(y)
        ends.append((y, len(es), how))
        for role, text, p, n, raw in es:
            for nm, addr in split33(role, text):
                name, town, addr2 = name33(nm), town33(addr), addr
                if not name: continue
                akad = bool(AKAD33.search(nm))
                cnt["persons read"] += 1
                if not GX.looks_like_person(name, "S-ro " + name, [addr2]): label, verdict, how_, cands = "", "ne persono", "", ""
                elif len(name.split()) > 7: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
                else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
                if label in SAME33: label = SAME33[label][0]
                if label and (g46 := gate46(label, name, town, int(str(date)[:4]))): label, verdict, how_ = "", g46, ""   # the card persons' gate
                s2 = ""
                if label:   # one initial alone wants a second sign (Ezri 14:55, 2026-12-22)
                    v2, s2 = second33(label, name, y, addr2, how_, town=town)
                    if v2: label, verdict, how_ = "", v2, ""
                ofico = f"{'membro' if role == 'membro' else role}, {body}"
                rows.append([y, p, n, town, ofico, body, name, addr2, cands, verdict])
                cnt[verdict] += 1
                if not label: continue
                head, _t, hp = DX.profile(label)
                loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
                anc = " ".join(raw.split()[:12])
                thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
                dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
                conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧{s2})"
                shown = DX.clean_name(name) or name
                de = "de la " + body
                rolename = "membro" if role == "membro" else role
                lines.append(f"- $$$ {hp} **{date}** · {{ofico: {ofico}}} · {shown} estas {rolename} {de}. · {anc} · {loc} · [G] · {conf}")
                if akad:
                    lines.append(f"- $$$ {hp} **{date}** · {{ofico: membro, Akademio}} · {shown} estas membro de la Akademio («Akademiano» en la listo de la Lingva Komitato). · {anc} · {loc} · [G] · {conf}")
                if town:
                    lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} loĝas ĉe {addr2}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, k, how in ends: print(f"  {y}: {k} blocks, {how}")
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-lk-extract.py --set c33a, {a.tag}, from the name search {os.path.basename(a.hits)}: the officers and members of the Akademio (to 1949 of the Lingva Komitato, its academicians marked) in UEA's yearbooks 1947–1964, part I (cupel 33a), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Akademio and the Lingva Komitato, UEA yearbooks 1947–1964, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-lk-extract.py --set c33a. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every person read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: {k} blocks; {how}\n" for y, k, how in ends))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · «{r[6]}» · {r[4]} · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years"); ap.add_argument("--show", type=int, metavar="YEAR")
    ap.add_argument("--rulings", help=f"{STEM}-held-rulings-TAG.tsv (grupoj_held_triage_2026_12_15.py --stem {STEM}): a «sama» lands as a line")
    ap.add_argument("--dump", help="a dry run's rows to this file (outside the dowse folder), for a look")
    a = ap.parse_args()
    if SET == "c33a": return main33(a)
    if a.show:
        es, note, how = raw_entries(a.show)
        print(f"{a.show}: {len(es)} entries; the star note {'printed' if note else 'NOT printed'}; {how}")
        for star, sur, rest, p, n, raw, _w in es:
            name, fore, addr, town = parse(sur, rest)
            print(f"  PDF {p} l. {n} {star or ' '} «{name}» · town «{town}» · {addr[:70]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(RANGES)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"LINGVAKOMITATO-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, cnt, ends = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in RANGES: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es, note, how = raw_entries(y)
        ends.append((y, len(es), note, how))
        if not note: cnt["years with no star note"] += 1
        for star, sur, rest, p, n, raw, _w in es:
            name, fore, addr, town = parse(sur, rest)
            cnt["members read"] += 1
            akad = star == "*"
            if akad: cnt["starred (Akademio)"] += 1
            # every entry of a members' list is a person: the society tool's test with its title route (its guards against
            # figures, streets and bodies kept), since a bare initial («W Döhler») or a surname alone failed it (dry run l1)
            if not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 7: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            # A DOUBLE SURNAME TO ITS OWN PROFILE (DO6, 2026-12-19): «J. BREMON y MASGRAU», «L. SEPULVEDA CUADRA», «A. COUTO
            # FERNANDES» went to MASGRAU, CUADRA, FERNANDEZ by the join's rule of one word over the strays, while
            # bremon-masgrau, sepulveda-cuadra, couto-fernandes (hundreds of lines each) are the men: where the entry prints
            # every word of a compound candidate and it is borne out, it wins
            # only surnames printed in capitals count (never a forename: «OTTO SIMON», «Marie HANKEL» keep their join to
            # SIMON, HANKEL, the runbook's lesson (2) of 2026-11-19), the compound's first and last words both among them,
            # a particle between them as printed («ROLLET DE L'ISLE», «BREMON y MASGRAU»); a particle never added in front
            caps = [DX.norm(x) for x in re.split(r"[\s-]+", name) if re.fullmatch(r"[A-ZÀ-ŽĈĜĤĴŜŬÖÜÄ'’]{3,}", x)]
            sw = {DX.norm(x) for x in re.split(r"[\s-]+", name) if x}
            comp = [m.group(1) for m in re.finditer(r"([\w-]+-[\w-]+) \(exact; (?!—)[^)]+\)", cands or "")
                    if len(caps) >= 2 and m.group(1).split("-")[0] in caps and m.group(1).split("-")[-1] in caps
                    and all(w in sw for w in m.group(1).split("-")) and DX.profile(m.group(1))]
            # and the compound is the man's main profile: more lines than the one-word profile the join chose («JOHN MABON
            # WARDEN» stays WARDEN's, mabon-warden a stray; bremon-masgrau 796 lines against masgrau's 39)
            size = lambda lb: DX.profile(lb)[1].count("\n- $$$") if lb and DX.profile(lb) else 0
            if len(comp) == 1 and label != comp[0] and not verdict.startswith("held: du") and size(comp[0]) > size(label):
                label, verdict, how_ = comp[0], "line", f"la duobla familia nomo ({comp[0]})"
                cnt["double surname to its compound profile"] += 1
            if verdict == "held: nur la familia nomo" and (y, p, name) in ruled:
                st_, ru, why = ruled[(y, p, name)]
                if ru == "sama" and DX.profile(st_): label, verdict, how_ = st_, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
            role = "membro, Lingva Komitato" + (" kaj Akademio" if akad else "")
            rows.append([y, p, n, town, role, "Lingva Komitato", name, addr, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(raw.split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧)"
            snote = "" if note else " ⟦la stelo ne klarigita en ĉi tiu jaro; legita kiel en 1924–1928⟧"
            shown = DX.clean_name(name) or name
            lines.append(f"- $$$ {hp} **{date}** · {{ofico: membro, Lingva Komitato}} · {shown} estas membro de la Lingva Komitato. · {anc} · {loc} · [G] · {conf}")
            if akad:
                lines.append(f"- $$$ {hp} **{date}** · {{ofico: membro, Akademio}} · {shown} estas membro de la Akademio (stelo en la listo de la Lingva Komitato). · {anc} · {loc} · [G] · {conf[:-1]};{snote})")
            if town:
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} loĝas ĉe {addr}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, k, note, how in ends: print(f"  {y}: {k} entries, star note {'yes' if note else 'no'}, {how}")
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-lk-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the members of the Lingva Komitato and, by their star, of its Akademio, in the UEA and IEL yearbooks 1924–1939 (cupel 32), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Lingva Komitato's members, UEA and IEL yearbooks 1924–1939, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-lk-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every member read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: {k} entries; the star note {'printed' if note else 'not printed'}; {how}\n" for y, k, note, how in ends))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · «{r[6]}» · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


if __name__ == "__main__":
    main()
