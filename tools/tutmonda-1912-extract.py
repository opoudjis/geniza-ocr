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
# THE ROWS ABOVE AND THE VISION TABLE, RE-KEYED BY THE LINE'S OWN TEXT (DO10 (4), Garak, 2026-12-19 20:5x; the editor chose the second
# option, together with its safeguard): the vision table (vr52), LOST_TOWN and LOST_CARRY are keyed by line numbers of the text of 2026-11-20
# to 2026-12-10; the re-cut and re-read of 2026-12-10 (cupel29) moved every line, so from then none of the 186 rows fell
# on its line (run 2026-12-08dt, before it, had them all). Each row's old line, read on the superseded text
# (sources/ocr-preferred/_superseded/…@2026-12-10-cupel29.txt), was found again on the preferred text by its own words and
# its likeness (scratch rekey1912c.py; the nine least sure looked at by eye, each the same delegate's line): REKEY gives,
# for each old key, that line's text now, which of the page's lines with that text it is, and how many there are. The old
# keys stay the rows' names. THE GUARD: a row whose text is not on its page as many times as written, or a vision row or
# a LOST_TOWN or LOST_CARRY key with no REKEY row, stops the tool, named (a re-cut must not lose them silently again)
REKEY = {
    ('1912', '62', '2697'): ('D. : Dro Henriko Ŝipek, kuracisto, Oaze Heliopole, kontraŭ « Palace Hotel »; V. D. : Wahbé-Elissa, r. Kasr-el-Nil, 19; E.-O. : Cleopatra stationery kaj bookstore, Church Nubar Pacha.', 0, 1),
    ('1912', '63', '2745'): ('D. : Joshna-Benjamin Bagandoji, inĝeniero, Broad str.', 0, 1),
    ('1912', '65', '2859'): ('D. : Romano Frenkel, inspektoro de gimnazio, Naturscienca Instituto.', 0, 1),
    ('1912', '67', '2922'): ('D. : S. R. Karnick, Church Gate Patel str., Cowasji.', 0, 1),
    ('1912', '72', '3166'): ('D. : R. B. Moore, 181, Madison Avenue.', 0, 1),
    ('1912', '72', '3200'): ('Esp. komerc. — D. : James Underhill, Box, 67, mininĝenerio.', 0, 1),
    ('1912', '82', '3717'): ('D. : R. Graham, inĝeniero, Mech. E.', 0, 1),
    ('1912', '82', '3725'): ('D. : Dro Benjamin Maldonado, kuracisto, farmacio Aurora.', 0, 1),
    ('1912', '84', '3819'): ('D. : Murille Furtado, ŝtatoficisto, Azenha, 146; E. O. : Livraria Americana de Pintas et Cia.', 0, 1),
    ('1912', '85', '3839'): ('D. : Carlos Velloso, publika oficisto, rua 7 Septembro, 163; V. D. : Dro Toledo de Loyaula, dentisto, av. Gomes Freire, 108; D. : Onerino de Oliviera, str. Muriqui, 25, Encantado.', 0, 1),
    ('1912', '88', '4023'): ('D. : Alvarez Perez, Norte uno 55-5; D. : Pastro Marcelo Maldonado, Sur 6, no 124.', 0, 1),
    ('1912', '90', '4118'): ('D. : R. Rubčič, not. kand. Pile, ul. Sv. Andrije, 164; E.-O. : Librejo Toŝovic.', 0, 1),
    ('1912', '96', '4448'): ('U. E. A. — D. : Vojtech Kraus, urba oficisto, I. Ulice Karoliny Svetlé, 21. — E. O. : I. Ulice Karoliny Svetlé, 21. — D. : Ed. Kühnl, redaktoro, II. Dittrichova ul., 7. — E.-O. : Café Union, 342-I.', 0, 1),
    ('1912', '96', '4449'): ('U. E. A. — D. : Vojtech Kraus, urba oficisto, I. Ulice Karoliny Svetlé, 21. — E. O. : I. Ulice Karoliny Svetlé, 21. — D. : Ed. Kühnl, redaktoro, II. Dittrichova ul., 7. — E.-O. : Café Union, 342-I.', 0, 1),
    ('1912', '101', '4701'): ('U. E. A. — D. : Julio de Bulyovszky, studento, Nagymezó-u., 12; V. D. : Jenö Forster, VI, Vorösmarty u. 60; D. : Nyulaszy Géza, poŝtrevizoro, számvizsgáló, Zugló Telep-utca, 30; E.-O. : Librejo K. Stieglmayer, Hlavni námesti.', 0, 1),
    ('1912', '107', '5138'): ('D. : H. Petiau, boul. St-Lievin, 60. — D. : Jules Barbe-de-Kneef, komercisto, Kerkstraat, 125.', 0, 1),
    ('1912', '110', '5304'): ('D. : E. R. Blackett.', 0, 1),
    ('1912', '110', '5310'): ('D. : Fino A. Elisabeth Walls, 67, Victoria Rd.; E.-O. : C. J. Jimoens, 90 High str.', 0, 1),
    ('1912', '112', '5429'): ('D. : W.-F. Westmancote, poŝtisto, Fernville, Langdon Rd. D. : T. Freeman, Tivoli place.', 0, 1),
    ('1912', '113', '5501'): ('D. : J. M. Finez, agento, Admiralty House; E.-O. : Admiralty House.', 0, 1),
    ('1912', '120', '5938'): ('D. : E. E. Yelland; E.-O. : 160 Union str.', 0, 1),
    ('1912', '120', '5959'): ('D. : A. H. Mare, desegnisto, 41 Bradford Rd, Southsea; V. D. : G. Bryan, instruisto, Boy Scouts Headquarters, Marmion Rd, Southsea.', 0, 1),
    ('1912', '122', '6070'): ('D. : H. B. Hyams, arkitekturisto, 15, Palace A. Paignton.', 0, 1),
    ('1912', '123', '6108'): ('D. : A.-J. Turner, fervoja oficisto, « Gomerock », Lee Av.', 0, 1),
    ('1912', '123', '6116'): ('D. : E. J. Burnett, pastro, West View Norfolk str.', 0, 1),
    ('1912', '123', '6120'): ('D. : L. H. Leadley, 21, Jeversham Crescent; V. D. : Tom Wilkinson, 1, Minster Gate.', 0, 1),
    ('1912', '123', '6129'): ('D. : Charles. J. Edwards, Gibraltara kolonia servado; E.-O. : Librejo Beauland, Waterport str.', 0, 1),
    ('1912', '125', '6221'): ('D. : Stojan D. Marev, suboficiro, 35, Stava Planina.', 0, 1),
    ('1912', '125', '6225'): ('D. : Mihail Krajev.', 0, 1),
    ('1912', '125', '6232'): ('D. : Georgi Atanasov, muzikisto, str. Botev, 37.', 0, 1),
    ('1912', '125', '6234'): ('D. : Ivan-F. Mavidonski, poŝta oficisto.', 0, 1),
    ('1912', '129', '6431'): ('D. : Quertant, 17, boul. du Mail; D. : Poteau, r. Janvier; V. D. : Ed. Searle, 11, av. de Londres; E.-O. : Librairie Centrale de Picardie, 8, r. de la République; « A la Civette », pl. René-Goblet.', 0, 1),
    ('1912', '130', '6515'): ('D. : Narat.', 0, 1),
    ('1912', '137', '6954'): ('D. : Rousseau, licea profesoro, 37, r. Jean-Baptiste-Baudin; V. D. : Dro Blanc,', 0, 1),
    ('1912', '138', '7014'): ('D. : Ernest Leval; E.-D. : J. Prenat, 55, r. Nationale.', 0, 1),
    ('1912', '141', '7158'): ('D. : Lamant; V. D. : Grenier, urboficisto, r. Saint-Paul prolongée; E.-O. : Agence', 0, 1),
    ('1912', '153', '7925'): ('D. : Leŭtenanto-kolonelo Pillon.', 0, 1),
    ('1912', '170', '8903'): ('D. : Hans Fricke, bankoficisto, Niedenau, 30; V, D. : Karl Barthel; E.-O. :', 0, 1),
    ('1912', '172', '9041'): ('D. : W. A. Vogler, instruisto, Ferdinandstr., 65-II; D. : Albert Hoffmeister, eks-', 0, 1),
    ('1912', '172', '9042'): ('portagentejo, Rentzelst., 7, 13; D. : S. Levinson, 11, Hahnentrapp., 2-I; V. D. : Hans', 0, 1),
    ('1912', '174', '9122'): ('D. : A. P. Schwarz, 147, Hauptstrasse.', 0, 1),
    ('1912', '175', '9233'): ('D. : Dro Albin Mœbusz, Seminaridirektoro, Falkenstr., 12; V, D. : Gerg. Klefe, pro-', 0, 1),
    ('1912', '177', '9342'): ('D. : Grischow, apotekisto, Adler Apotheke.', 0, 1),
    ('1912', '180', '9492'): ('D. : Omlor; V.-D. : André, komercisto.', 0, 1),
    ('1912', '182', '9584'): ('D. : Louise Froherz, 47-I, Wilhemsallee.', 0, 1),
    ('1912', '184', '9734'): ('D. : Alfonso Sabadell, asekura agento, Diputacion, 280; D. : Juan Caparros,', 0, 1),
    ('1912', '185', '9789'): ('D. : Jaime Franzo Navarro, komercisto, San Antonio, 11; V.-D. : Teobaldo Dariez,', 0, 1),
    ('1912', '192', '10160'): ('D. : Luigi Scarselli, instruisto, Viale Cialdini, 24; V. D. : Guiletti, fervojoficisto, Via de Cervi, 35, p. 3; E.-O. : Librejo Luigi del Re, via de Pucci, 17.', 0, 1),
    ('1912', '192', '10172'): ('D. : Dro Alfredo Stromboli, industria kemiisto, via Assarotti, 54, 15; V. D. : Enrico Bologna, via Balbi, 9, 5; E.-O. : Domenika de Negri, Apoteko, via Maragliano, 12, rosso.', 0, 1),
    ('1912', '195', '10301'): ('D. : V. Nutters, Van Ostadestraat, 94-III; V. D. : W.-F.-A. Mudde, tipografisto, 2e Bloemdwarsstraat, 9; E. O. : Van Baelerstraat, 18.', 0, 1),
    ('1912', '198', '10505'): ('D. : Antonio Fontes.', 0, 1),
    ('1912', '199', '10537'): ('Federacio de la Esp. Societoj el Rumanujo. — S. : str. Coltei, 16, Bukarest; pr. : Henrich Fischer, str. Cuzavoda, 73, Galatz; D. : Dro S. Kimel, str. Coltei, 16, Bukarest.', 0, 1),
    ('1912', '212', '11447'): ('D. : Georges Stroele, instruisto, 3, Palais; V. D. : Charles Perret, kalkulisto, Côte, 88; E.-O. : Papeterie Vve Bourquin-Champord, r. du Seyon, 11.', 0, 1),
    ('1912', '214', '11567'): ('D. : Fino Margaret M. Bennett. « Durabá ».', 0, 1),
    ('1913', '110', '3240'): ('D. : Dro Henriko Ŝipek, kuracisto, Oaze Heliopole, kontraŭ « Palace Hotel »; V. D. : Wahbé-Elissa, r. Kasr-el-Nil, 19; E.-O. : Cleopatra stationery kaj bookstore, Church Nubar Pacha.', 0, 1),
    ('1913', '111', '3285'): ('D. : Jean Satry, libristo, 53, rue El Gza.', 0, 1),
    ('1913', '115', '3482'): ('D. : Aleks. Pagirev, vilaĝestro.', 0, 1),
    ('1913', '118', '3627'): ('D. : Evangelos Missailidis, oficisto ĉe Orienta Banko.', 0, 1),
    ('1913', '120', '3723'): ('D. : Rev. Chas Lang. — Esp. Oficejo kaj V. D.; Nielsen, 5^th and Front streets. E.-O. Nielsen.', 0, 1),
    ('1913', '121', '3803'): ('D. : B. K. Simonek.', 0, 1),
    ('1913', '123', '3943'): ('Esp. Grupo (E. A. N. A.). — (D. : Kleine, 180, Van Horne str.', 0, 1),
    ('1913', '126', '4111'): ('D. : E. L. Southwick.', 0, 1),
    ('1913', '130', '4338'): ('fice. » Kursoj por lernantoj, ĉiun vesperon je la sepa). — D. : N. S. Guimont; sek.-', 0, 1),
    ('1913', '133', '4509'): ('D. : Antonio Gonzalez, estro de la poŝtoficejo.', 0, 1),
    ('1913', '134', '4535'): ('D. : Eduardo Masden, komerc., Gomer, 52.', 0, 1),
    ('1913', '134', '4552'): ('D. : Isaak-G. Beato-Baker, telegrafisto, rua Marti, 73.', 0, 1),
    ('1913', '142', '5099'): ('D. : Alvarez Perez, Norte uno 55-5; D. : Pastro Marcelo Maldonado, Sur 6, n° 124.', 0, 1),
    ('1913', '149', '5557'): ('« Corda fratres ». — D. : J. Lewinsky.', 0, 1),
    ('1913', '152', '5762'): ('Svetlé, 21. — D. : Ed. Kühnl, redaktoro, II. Dittrichova ul., 7. — E.-O. : Café', 0, 1),
    ('1913', '153', '5855'): ('D. : Stanislav Nožička, imposta oficisto.', 0, 1),
    ('1913', '154', '5904'): ('D. : Max Fluhr, kontoristo; V. D. : Taubeles, apotekisto; E.-O. : str. Zdro-', 0, 1),
    ('1913', '160', '6253'): ('D. : Ferenz Hugai, profesoro.', 0, 1),
    ('1913', '161', '6295'): ('D. : Elemér Bazar, inĝeniero, Florián utca.', 0, 1),
    ('1913', '164', '6513'): ('D. : H. Petiau, boul. St-Lievin, 60. — D. : Jules Barbe-de-Kneef, komercisto,', 0, 1),
    ('1913', '165', '6576'): ('S. D. : Oscar Delavignette, inĝeniero.', 0, 1),
    ('1913', '167', '6657'): ('D. : F. Rommel.', 0, 1),
    ('1913', '171', '6997'): ('199, High str.; E.-D. : E. C. J. Jermyn, Time Ball Tower.', 0, 1),
    ('1913', '171', '7004'): ('D. : James Potter.', 0, 1),
    ('1913', '176', '7397'): ('L. D. : Andrew Lochhead, desegnisto, Eastcliffe.', 0, 1),
    ('1913', '178', '7583'): ('D. : Isaak H. Wright, 66, Harlestone Rd.', 0, 1),
    ('1913', '183', '7895'): ('D. : Charles. J. Edwards, Gibraltara kolonia servado; Grand Hotel. E.-O. : Librejo Beauland, Waterport str.', 0, 1),
    ('1913', '194', '8699'): ('D. : Jean Renaud, entreprenisto de publikaj laboroj.', 0, 1),
    ('1913', '199', '9024'): ('D. : Marius Caleyron; E.-D. : J. Prenat, 55, r. Nationale.', 0, 1),
    ('1913', '199', '9054'): ('D. : Michel Gachet, skribisto; 20, r. du Victor-Hugo.', 0, 1),
    ('1913', '202', '9257'): ("D. : L. Poncet, 78, r. de l'Hôtel de Ville (de la 5a ĝis la 6a horo); V. D. : Ch. Bégel, 19, r. de Marseille; E.-O. : Sino Farges, librejo, r. Victor Hugo, 36, Esperantista oficejo.", 0, 1),
    ('1913', '214', '10168'): ('S. D. : Ernest Aufroy, instruisto, 1, pl. de la Forge.', 0, 1),
    ('1913', '216', '10289'): ('S. D. : Sino Chapuis-Ponnelle, komercistino.', 0, 1),
    ('1913', '217', '10323'): ('D. : Auguste-Marie Koch, prof. ĉe la kolegio, 128, r. [Campenon?].', 0, 1),
    ('1913', '232', '11312'): ('D. : W. A. Vogler, instruisto, Ferdinandstr., 65-II; D. : Albert Hoffmeister, eksportagentejo, Rentzelst., 7, 13; D. : S. Levinson, 11, Hahnentrapp., 2-I; V. D. : Elsa Jenckel instruistino, 14-II-Reismühl; E.-O. : 41, Nuerwal.', 0, 1),
    ('1913', '232', '11313'): ('D. : W. A. Vogler, instruisto, Ferdinandstr., 65-II; D. : Albert Hoffmeister, eksportagentejo, Rentzelst., 7, 13; D. : S. Levinson, 11, Hahnentrapp., 2-I; V. D. : Elsa Jenckel instruistino, 14-II-Reismühl; E.-O. : 41, Nuerwal.', 0, 1),
    ('1913', '233', '11400'): ('D. : Les Jolliet; poŝtasistanto.', 0, 1),
    ('1913', '233', '11423'): ('D. : Wassermann, prokuristo. S. D. : Adolf Junker, arkitekturisto.', 0, 1),
    ('1913', '236', '11597'): ('D. : Dro Albin Mœbusz, Seminaridirektoro, Falkenstr., 12; V, D. : Gerg. Klefe, prokuristo, Untertrave, 8; E.-O. : Librejo R. Quitzow, Breitestr., 97.', 0, 1),
    ('1913', '236', '11608'): ('D. : Philipp Helm.', 0, 1),
    ('1913', '241', '11945'): ('D. : Johannes May, poŝtsekretario, Dudweilerstr., 16, I.', 0, 1),
    ('1913', '241', '11950'): ('D. : Omlor; V.-D. : André, komercisto.', 0, 1),
    ('1913', '242', '12011'): ('D. : Faber.', 0, 1),
    ('1913', '248', '12364'): ('D. : Jose Garzon y Ruiz; S. D. : Manuel Terrones del Rino, inst. Segismundo', 0, 1),
    ('1913', '248', '12374'): ('D. : Jaime Franzo Navarro, komercisto, San Antonio, 11; V.-D. : Teobaldo Dariez,', 0, 1),
    ('1913', '248', '12400'): ('D. : Paul Linares; V. D. : Laureano de Tapia, ŝtatoficisto, str. Juderia, 13, Callejon.', 0, 1),
    ('1913', '251', '12535'): ('D. : Pedro Roqué.', 0, 1),
    ('1913', '253', '12672'): ('D. : Johano Solé Granell, Rambla de San Juan, 27.', 0, 1),
    ('1913', '254', '12726'): ('T. E. K. A. — D. : Dro Romualdo Aguilar Blanch, oftalmologia kuracisto, str.', 0, 1),
    ('1913', '255', '12778'): ('Esp. Jur. — D. : Emilio Gaston, str. D. Jaime, 68.', 0, 1),
    ('1913', '263', '13339'): ('D. : M- P. Pleyler, libropresisto, Kaiserstratt, 9.', 0, 1),
    ('1913', '266', '13490'): ('Esp. Grupo. — Sek : D. : Fino Gudrun Kaavnie, kontoristino.', 0, 1),
    ('1913', '266', '13499'): ('D. : V. Petterson, Karlsmindergat, 16; V. D. Olof, S. Jensen.', 0, 1),
    ('1913', '267', '13563'): ("D. : B. Martins d'Almeida, r. da Barroca, 135; V. D. : José Carvalhido, skribofic-", 0, 1),
    ('1913', '267', '13565'): ('Penamacor. — D. : J. E. de Mendonca, formacisto.', 0, 1),
    ('1913', '269', '13704'): ('D.: Mkrtiĉjan.', 0, 1),
    ('1913', '269', '13715'): ('D. : Abrahamo Ĥalfin, studento, Severjanskaja ul. d. Lipnickoj.', 0, 1),
    ('1913', '270', '13775'): ('D. : J. Ruokonen, instruisto.', 0, 1),
    ('1913', '273', '13989'): ('D. : Minailo Ivanoviĉ Ĵukov, prezidanto de la juĝejo por orfaj aferoj, Puŝkinskaja.', 0, 1),
    ('1913', '275', '14102'): ('D. : Mikail Cimbalisty. Sobornaja, 246; V. D. : N. Barabanov, Astrakankajastr.', 0, 1),
    ('1913', '278', '14304'): ('D. : G. O. Gehrmann, 27, Nikolaevska; E.-O. : H. Krupnick, Kvierskaja ul.', 0, 1),
    ('1913', '279', '14330'): ('U. E. A. — D. : Don Settimio Nicolini, pastro,', 0, 1),
    ('1913', '282', '14531'): ('D. : Jakob Schmid, Federala oficisto, Handelsdepartement, Bundeshaus.', 0, 1),
    ('1913', '282', '14562'): ('D. : Dro W. Marchand, villa Luginsland.', 0, 1),
    ('1913', '285', '14723'): ('D. : Osc. Sachse, Baubureau Hartmann.', 0, 1),
    ('1913', '288', '14880'): ('D. : Gerald Whiteford, Lamington, Kilda Road; E.-O. : 152, Elizabeth str.', 0, 1),
    ('1913a', '23', '740'): ('D. : Prof. J. S. Horn.', 0, 1),
    ('1913a', '24', '759'): ('D. : Pastro J. L. Smiley, 130, Prince George str.', 0, 1),
    ('1913a', '24', '785'): ('Esperantista Poŝta Instituto. — D. : Chas. P. Lang.', 0, 1),
    ('1913a', '25', '807'): ('D. : V. O. Dibble Jr., 76, Wentworth str.', 0, 1),
    ('1913a', '25', '812'): ('D. : Dro B. K. Šimonek, 1669, Blue Island Ave.', 0, 1),
    ('1913a', '25', '831'): ('D. : W. V. Oglesby.', 0, 1),
    ('1913a', '27', '907'): ('D. : Warren A. Sherwood.', 0, 1),
    ('1913a', '28', '921'): ('D. : Alfred O. Hicks.', 0, 1),
    ('1913a', '28', '936'): ('D. : Dro Z. D. Walter.', 0, 1),
    ('1913a', '28', '942'): ('D. : Dro Eugene Kerr.', 0, 1),
    ('1913a', '28', '945'): ('D. : John L. Stanyan.', 0, 1),
    ('1913a', '29', '979'): ('D. : Georges A. Corson, 15, Dey str. D. : Jos. Silbernik, 240, E. 18th str.', 0, 1),
    ('1913a', '29', '985'): ('D. : Sino F. M. Wyman.', 0, 1),
    ('1913a', '29', '987'): ('D. : A. M. Flesher.', 0, 1),
    ('1913a', '29', '989'): ('D. : E. C. Smith.', 0, 1),
    ('1913a', '29', '1003'): ('D. : H. W. Hetzel, 48th kaj Walnut str.', 0, 1),
    ('1913a', '30', '1034'): ('D. : Louis Alfred Kearney, 4917-64, Street East.', 0, 1),
    ('1913a', '30', '1044'): ('D. : Pastro J. B. Spiers, 901, W. Main str.', 0, 1),
    ('1913a', '31', '1068'): ('D. : W. Murphy, ĉe Southern Citizens Bank.', 0, 1),
    ('1913a', '31', '1069'): ('D. : J. A. Mayer, 68, E. Main str.', 0, 1),
    ('1913a', '31', '1075'): ('D. : C. J. Picker.', 0, 1),
    ('1913a', '31', '1097'): ('D. : Pastro Chas. P. Lang.', 0, 1),
    ('1913a', '32', '1105'): ('D. : Pastro H. H. Fazel, 724, Taylor str.', 0, 1),
    ('1913a', '32', '1111'): ('D. : Edw. P. Foreman.', 0, 1),
    ('1913a', '32', '1114'): ('D. : C. E. Nickles, 122, Florida Ave, N. W.', 0, 1),
    ('1913a', '32', '1141'): ('D. : Walter Simson, komercisto, P. O. Box, 321. — V. D. : Harry Perkins, 29, Spruce Court, Spruce str.', 0, 1),
    ('1913a', '32', '1145'): ('D. : Ellwood Wilson.', 0, 1),
    ('1913a', '34', '1230'): ('D. : J. M. de Souza, Avenida Hilda Garcia.', 0, 1),
    ('1913a', '36', '1305'): ('D. : A. Valousek, instruisto, Medlanky ap. Brno.', 0, 1),
    ('1913a', '37', '1352'): ('D. : Myhajlo Ivantyŝyn, Vyznyj.', 0, 1),
    ('1913a', '37', '1361'): ('D. : Richard Malzacher, Jubileumstr.', 0, 1),
    ('1913a', '37', '1364'): ('D. : J. U. E. A. kaj « Corda Fratres ». Mareš.', 0, 1),
    ('1913a', '40', '1498'): ('D. : J. Kopecky.', 0, 1),
    ('1913a', '40', '1512'): ('Hungarlanda Esperanta Societo. — Ĉefsekr. : Dro Jozefo Takacs; sek. : Ferdinando Beck; S. : Budapest, IV, Karoly utca, 1.', 0, 1),
    ('1913a', '40', '1517'): ('D. : Antal Ander, prof. de reallernejo.', 0, 1),
    ('1913a', '41', '1567'): ('D. : Dro R. A. J. de Szöke, V. D. : Julio Tapaszto, Kaposi utca, 5.', 0, 1),
    ('1913a', '45', '1795'): ('D. : Vincent F. Middlehurst, Crankwood Rd.', 0, 1),
    ('1913a', '47', '1862'): ('D. : W. J. Albone, 124, Bath str.', 0, 1),
    ('1913a', '47', '1891'): ('D. : J. St. Smith, « Weston » Padgate Lane, Padgate. V. D. : La sekretario de la Grupo.', 0, 1),
    ('1913a', '48', '1914'): ('D. : Georgi V. Granĉarov, instruisto.', 0, 1),
    ('1913a', '48', '1916'): ('D. : St. Minkov, 49, str. Chare Planina.', 0, 1),
    ('1913a', '48', '1925'): ('D. : Edv. Alfred Hansen, 24, Prinsensgade.', 0, 1),
    ('1913a', '48', '1927'): ('D. : Ch. P. Heilskov, 25, Heibergsgade; V. D. : E. A. Etzerodt, 29, Östergade; E. O. : Leth Bang, St-Clemenstorv, 9.', 0, 1),
    ('1913a', '50', '2016'): ('D. : Sino Etienne, 14, r. du Bourg-Neuf.', 0, 1),
    ('1913a', '51', '2072'): ('D. : Lesegretain. V. D. : Léon Chardenot, r. de Bootz.', 0, 1),
    ('1913a', '52', '2089'): ('D. : Leblanc, 15, r. Saint-Liesne.', 0, 1),
    ('1913a', '54', '2194'): ('D. : René Hug, ĉe la stacidomo.', 0, 1),
    ('1913a', '59', '2463'): ('D. : A Mendelson, Johannisstr., 10, III.', 0, 1),
    ('1913a', '59', '2498'): ('D. : S. Lewinson, Gärtnerstr., 92.', 0, 1),
    ('1913a', '60', '2507'): ('D. : Karl Link, Häusserstr., 33.', 0, 1),
    ('1913a', '60', '2510'): ('D. : Dro Alfred Mulert, Erziehungsheim, Schloss, Hemsbach.', 0, 1),
    ('1913a', '64', '2795'): ('D. : A. Haeussler, komerc-agento, Forststr., 753. V. D. : P. Christaller.', 0, 1),
    ('1913a', '64', '2797'): ('Esp. Komercistoj. — D. : P. Lechler, teknikaj Fabrikbezonaĵoj, Kronenstr., 50; K. Vordermayer, monŝrankoj, Alexanderstr., 30; Werner ü. Müller, trikotaĵoj, Dorotheenplatz, 2.', 0, 1),
    ('1913a', '66', '2918'): ('D. : Manuel Esteban, 48/50, San Juan. V. D. : Lamberta Martinez.', 0, 1),
    ('1913a', '67', '2945'): ('V. D. : Eugenio Cid, leŭtenanto, reg. inf. de Asturias, nº 31.', 0, 1),
    ('1913a', '71', '3189'): ('D. : N. Vrazovskij, kontoro. D. G. Agababova. V. D. : Fino N. Sutirino, Sapoĵnikovskaja d. Valoua.', 0, 1),
    ('1913a', '72', '3210'): ('D. : Vasilij Joz. Ivanenko, gimnazia instruisto, Bulvarnaja, 50.', 0, 1),
    ('1913a', '72', '3240'): ('D. : V. Setälä V. D. : Stino Hilma Hall, Aggelby, apud Helsinki.', 0, 1),
    ('1913a', '73', '3268'): ('D. : Flor Naumenko. V. D. : Stino Antonina Merinova.', 0, 1),
    ('1913a', '73', '3299'): ('D. : J. Ellert : Kladbiŝĉenskaja, 3.', 0, 1),
    ('1913a', '74', '3315'): ('D. : Aleksandro Kolĉin, fervoja oficisto, 273, Samarskaja, loĝ. 3.', 0, 1),
    ('1913a', '74', '3324'): ('D. : Serg. Surovcev, Severn. Ĵel. dorog. Krasilno apreturnaja fabriko Poljakova.', 0, 1),
    ('1913a', '74', '3339'): ('D. : C. Polak, Komerĉeskoje uĉiliŝĉe.', 0, 1),
    ('1913a', '75', '3371'): ('D. : Arnov. Joh. Ahti, Ise Hämeenkatu.', 0, 1),
    ('1913a', '77', '3481'): ('D. : Emile Müller, Zähringerstr., 32; V. D. : H. J. Unger, Hauptpostfach, 6104.', 0, 1),
    ('1913a', '77', '3487'): ('Ĉef. Del. : Dro A. Stamatiadis. D. : Godpraiser-Shanovich, 13, Kutschuck Hendeck.', 0, 1),
}
def rekey(k):
    """An old key (vol, pdf, line) → its line number in the preferred text now, as a string; None if it is not found."""
    if k not in REKEY: return None
    text, nth, of = REKEY[k]
    hits = [n for n, l in DX.page_lines(VOLS[k[0]][0]).get(int(k[1]), []) if l == text]
    return str(hits[nth]) if len(hits) == of else None
def lost_headings():
    """({(item, pdf, line): the heading line put before it}, {(vol, pdf, line): the town set, "" for none}), the lines of
    the preferred text now (REKEY)."""
    put, town = {}, {}
    if not os.path.exists(LOSTH): return put, town
    rows = list(csv.DictReader(open(LOSTH, encoding="utf-8"), delimiter="\t"))
    lost = [k for k in sorted({(r["vol"], r["pdf"], r["line"]) for r in rows} | set(LOST_TOWN) | set(LOST_CARRY)) if rekey(k) is None]
    if lost: sys.exit("tutmonda-1912-extract.py: lost-heading rows not found on their lines (REKEY; re-key them): "
                      + "; ".join(f"{v} PDF {p} (was l. {n})" for v, p, n in lost))
    for r in rows:
        k = (r["vol"], r["pdf"], r["line"]); n = rekey(k)
        hl = heading_line(r["town heading as printed"]) if r["position"] == "under the heading" else None
        if k in LOST_CARRY: continue
        if k in LOST_TOWN: town[(k[0], k[1], n)] = LOST_TOWN[k]
        elif hl: put[(VOLS[r["vol"]][0], r["pdf"], n)] = hl
        else: town[(k[0], k[1], n)] = ""
    return put, town
LOST_PUT, LOST_SET = lost_headings()

# HEADINGS THE PREPASS DOES NOT READ, BY ROW (DO10 (4), Garak, 2026-12-19 21:0x; the editor approved putting in the
# rule on national bodies and the three repairs), keyed (volume, PDF page, the line's text), the line replaced by the heading: Antwerp's, lost
# in the margin's junk at the head of 1912 PDF 105, set at its description's first line (its groups, «Suda Lumo»,
# «Sekcio de Libera Penso» …, stood under Antoin; 1913 PDF 162 prints them under Anvers); «Elberfeld (Rheinland
# (43.42).», its bracket unclosed (1912 PDF 169, 1913 PDF 227: Thiele's, Plate's and Molz's groups under Eisenach, the
# page images of 1913 read); «Elbing.», bare, on 1913 PDF 228 (Greff's Loka Grupo). A row on no line of its page, or on
# more than one, stops the tool
HEAD_AT = {("1912", 105): [(r"Akademioj\s+de\s+pentrarto", "Anvers (sen regiono).")],
           ("1912", 169): [(r"Elberfeld\s*\(Rheinland\s*\(", "Elberfeld (Rheinland).")],
           ("1913", 227): [(r"Elberfeld\s*\(Rheinland\s*\(", "Elberfeld (Rheinland).")],
           ("1913", 228): [(r"^\W*\w{0,3}\s*Elbing\.\W*\w?\W*$", "Elbing (sen regiono).")],
           # (21:0x, the four towns where the re-key and run 12-08dt disagreed, each read on its page: two Aldono headings
           # not read, «Herne (Rejna Prusujo) (43-42).» its code hyphened, «Heidenheim a. Br. (Württemberg (43.47)» its
           # bracket unclosed, so Grodzki and the V. E. L. society stood under Hemsbach; «S. Peterburg.», bare, over its
           # five groups, under Omsk; Kristiansund, 1913 PDF 266, is right as the re-key has it)
           ("1913a", 60): [(r"^\W*Herne\s+\(Rejna\s+Prusujo\)", "Herne (Rejna Prusujo)."),
                           (r"^\W*Heidenheim\s+a\.\s*Br\.\s*\(W", "Heidenheim a. Br. (Württemberg).")],
           ("1913a", 74): [(r"^\W*S\.\s*Peterburg\.\W*$", "Peterburg (sen regiono).")]}
VOLOF = {VOLS[v][0]: v for v in VOLS}
def prepass(item):
    """{pdf: [(line no., line)]}: the town lines as «Town (Region).», the persons one a line as «D : …», «VD : …», «SD : …»,
    «E.-O : …», a wrapped line after a person not yet closed by a full stop; nothing else. A lost heading read by vision
    (LOST_PUT) goes in before its delegate's line."""
    out = {}
    for (v_, p_), hr in HEAD_AT.items():
        if VOLS[v_][0] != item: continue
        for rx, _h in hr:
            k_ = sum(1 for _n, l in DX.page_lines(item).get(p_, []) if re.search(rx, re.sub(r"\s+", " ", l)))
            if k_ != 1: sys.exit(f"tutmonda-1912-extract.py: HEAD_AT row {v_} PDF {p_} «{rx}» on {k_} lines, not one")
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
            ha = next((h for rx, h in HEAD_AT.get((VOLOF.get(item), p), ()) if re.search(rx, s)), None)
            if ha: keep.append((n, ha)); open_person = False; continue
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
            # A HEADING'S CODE HYPHENED OR ITS REGION'S BRACKET LEFT OPEN (DO10, Garak, 2026-12-19 23:0x; the editor):
            # «Herne (Rejna Prusujo) (43-42).», «Elberfeld (Rheinland (43.42).», «Heidenheim a. Br. (Württemberg (43.47)»
            # (1912 PDF 169, 1913 PDF 227, 1913a PDF 60: read by HEAD_AT rows, which go first) were no headings, so their
            # members stood under the town before. The hyphen read as the code's point and the open bracket closed before
            # the code, where the line holds no heading as it stands and the mended line opens on one (its junk before)
            if not m and not os.environ.get("TJ_NO_HEADFIX"):
                s2 = re.sub(r"\((\d{1,4})\s?-\s?(\d{1,3})\)", r"(\1.\2)", s)
                s2 = re.sub(r"\(([^()\d]{2,60}?)\s*\((\d{1,4}(?:\s?[.,]\s?\d+)*)\)", r"(\1) (\2)", s2)
                m2 = TOWNX.search(s2) if s2 != s else None
                if m2 and len(lstrip_junk(s2[:m2.start()] + "X")) == 1: s, m = s2, m2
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
    # A NATIONAL BODY NEVER INHERITS THE TOWN BEFORE IT (DO10 (4), Garak, 2026-12-19; Miles 20:2x: Miles stated that a
    # national body takes the town of its seat where its entry prints one, and otherwise has no town and is filed
    # under its country): where a country's heading went unread,
    # its national and regional bodies, printed before its first town, stood under the last town of the country before
    # (France's federations and the S. F. P. E. under Vejle, 1912 PDF 127; Holland's national societies under Viggiu, 1912
    # PDF 194). The seat: the entry's «S. :» (sidejo) naming a place the gazetteer knows
    for e in out:
        if not national_body(e["group"], e["text"]): continue
        e.update(town=seat_town(e["text"], e["town"]), carried=False, boundary=False, vision=False, national=True)
    return out

# a national or regional body by its name: a federation, an international or national one by its word, a body «de/en …ujo»,
# or a nation's adjective before the body's word, unless a bracket names another body's initials (the local group's
# association: «Pola Esp. Societo (E. A. N. A.)», Chicago's), as against its own («Franca Societo por Propagando de
# Esperanto (S. F. P. E.)»)
NATW = re.compile(r"\b(?:Federacio|F[ée]d[ée]ration|Internacia|Universala|Tutmonda|Nacia|Landa|Tutlanda)\b|\b(?:de|en)\s+(?:la\s+)?[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+ujo\b")
NATADJ = re.compile(r"^(?:La\s+)?(?:Franca|Germana|Nederlanda|Holanda|Brita|Angla|Skota|Irlanda|Belga|Svisa|Itala|Hispana|Portugala|"
                    r"Rusa|Pola|Aŭstra|Hungara|Bohema|Ĉeĥa|Dana|Sveda|Norvega|Finna|Usona|Kanada|Aŭstralia|Japana|Ĉina|Bulgara|"
                    r"Rumana|Serba|Kroata|Greka|Turka|Brazila|Argentina|Ĉilia|Meksika|Kataluna|Skandinava|Orienta|[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+landa)\b")   # (…landa: «Hungarlanda Esperanta Societo», 1913a PDF 40)
# (… but never a town's own club or group, whatever its name: «Grupo Internacia de Montevideo», «Internacia Esp. Klubo»
# of Jerusalem, «Esperanta Ronda Internacia» of Vienna, «Brazila Esp. klubo» of Rio; nor a body that meets somewhere, its
# «K. :» (kunvenejo) or a seat at a hotel or restaurant, a local section's: «Grafista Internacia Unuiĝo», S. : Hotel
# National, Reichenberg; the first measure of 2026-12-19 20:3x)
LOCALW = re.compile(r"(?i)\b(?:Klubo|Grupo|Rondo|Ronda|Rondeto|Kunularo)\b")
LOCALT = re.compile(r"(?:^|[;.]\s*)K\s?\.\s?:|(?:^|[;.]\s*)[S85]8?\s?\.?\s?:\s*(?:Hotel|Hôtel|Rest|Café|Kafej|Gasthaus|Gasthof)")
def national_body(g, text=""):
    g = re.sub(r"\s+", " ", re.sub(r"[{}·|«»„\"“”]", " ", g)).strip()
    if not (NATW.search(g) or NATADJ.search(g)) or LOCALW.search(g) or LOCALT.search(text): return False
    for b in re.findall(r"\(([A-ZÀ-Ž][A-ZÀ-Ž.\s]{2,20})\)", g):
        code = re.findall(r"[A-ZÀ-Ž]", b)
        words = re.findall(r"[A-ZÀ-Ža-zà-ž][\wÀ-ž'’\-]*", g.split("(")[0])
        if code and not all(c in {w[0].upper() for w in words} for c in code): return False
    return True
# the seat, «S. :» (read «8.», «5.», «58.» too): the town in force if the seat names it («S. : Praha II-1036», «S. :
# Luhačovice. Kursalon»), else the first of its parts the gazetteer knows as a place («S. : Hannover, Herrenhauser
# Kircheweg, 31», «S. : …, 18, Trondhjem»); a street alone names no town («S. : Calle Madera, 5»: none)
SEAT = re.compile(r"(?:^|[;.]\s*)(?:S|8|5|58|Sidejo|Ejo)\s?\.?\s?:\s*([^;]+)")
def seat_town(text, town):
    m = SEAT.search(text)
    if not m: return ""
    s = m.group(1)
    if town and JM.GZ.fold(town.split()[0]) in JM.GZ.fold(s): return town
    # (a part with a number is a street's, «Gracia 12, Sabadell»; a name in quotes a building's, «« Sv. Kral », N” 6»)
    for part in re.split(r"[,.]", re.sub(r"«[^»]*»", " ", s)):
        if re.search(r"\d", part): continue
        t = re.sub(r"\s+", " ", re.sub(r"\b[IVX]+\b|\b[A-Z]\b|[^\wÀ-ž'’\- ]", " ", part)).strip(" -")
        if len(t) >= 3 and t[:1].isupper() and JM.GZ.resolve(t, "")[0]: return t
    return ""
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
