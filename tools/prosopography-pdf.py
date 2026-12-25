#!/usr/bin/env python3
"""The prosopography's reading copies as PDF (ocr/method/PROSOPOGRAPHY-PUBLISHING-RUNBOOK-2026-11-10.md, step 5).

    prosopography-pdf.py gists TAG --version V [--out FILE.pdf] [--compiler NAME] [--replace] [--skip STEM ...]
    prosopography-pdf.py bio TAG (STEM ... | --all) --version V [--outdir DIR] [--compiler NAME] [--replace] [--skip STEM ...]

For the release 0.1: --skip collinson (the editor, 2026-11-11: not to be published).

gists: the gists of every person of smelt TAG (smelt/<stem>/S4-GIST-VIEW-<TAG>.md), bound into one PDF (the editor, 2026-11-10: the gists bound as one book): a cover, the table of contents, a person a section from a new page, with the pictures
the gist view places; in the card's order (bingo-card/bingo-card-*.csv, then its supplement), the rest after them by stem.
bio: one PDF a person, from smelt/<stem>/S4-LABELLED-<TAG>.md: the biography's part 1 (the summary,
the contents, the periods, the appendices) and its «Referencoj»; parts 2-4 (the writer's report) are left out.

The face (the editor's choices, 2026-11-10, specimen prosopografio-pdf/TIPARO-PROVO-2026-11-10h.pdf, approved): the bingo
card's route and style (tools/bingo-book.py: pandoc to xelatex, A4, 12 point, margins of 2.4 cm, no hyphenation); Crimson Pro
for the text; EB Garamond for every Greek and Cyrillic letter (a whole name in one face) and for what Crimson Pro lacks;
STIX General, upright, for ∴ ⚫ ⚠ (⚠ at 80%); Cardo's pilcrow ¶, scaled to the capitals. Constant line spacing
(the line spacing constant, even where a fact is set as a subscript): \\lineskiplimit=-\\maxdimen, each
label's letter a subscript that takes no height.

Stops before writing anything if a character is in no face, a picture is missing, or a person lacks a file; stops after the
run if xelatex reports a missing character. Writes create-only (--replace to overwrite). Default output folder
geniza/prosopografio-pdf/: prosopografio-v<V>-skizaj-biografioj.pdf and prosopografio-v<V>-biografio-<stem>.pdf.
Needs pandoc, xelatex, fc-query, pypdf. No network.
"""
import argparse, csv, glob, importlib.util, os, re, shutil, subprocess, sys, tempfile, urllib.parse

from PIL import Image, ImageDraw
from pypdf import PdfReader
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bio_layout as BL   # the reading copy's layout: sections, pointers, glosses, sources, italics, links (2026-12-24)
import smelt_name_guard as NG   # the name guard (2026-12-18): fold_words for the card lookup, refuse_reason for bio()
import smelt_s5_gate; smelt_s5_gate.gate("prosopography-pdf.py")   # no release PDF while a smelt's S5 is open (2026-11-13)

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.normpath(os.path.join(HERE, "..", "published", "heterophony-resources", "geniza"))
SMELT, CARD = os.path.join(G, "smelt"), os.path.join(G, "bingo-card")
FONTS = os.path.join(G, "sources", "web-2026-11-07-fonts")
STIX = "/System/Library/Fonts/Supplemental/"
PANDOC, XELATEX, FCQ = "/opt/homebrew/bin/pandoc", "/Library/TeX/texbin/xelatex", "/opt/homebrew/bin/fc-query"
OUTDIR = os.path.join(G, "prosopografio-pdf")
# the title (the editor, 2026-11-11: «La prosopografio de la Genizo» renamed «Prosopografio (personmenciaro) de pioniraj esperantistoj, de
# la projekto La Genizo de Esperanto»; the pioneer Idists a separate publication); SHORT for the running header and footer
TITLE = "Prosopografio (personmenciaro) de pioniraj esperantistoj, de la projekto La Genizo de Esperanto"
TITLE_MAIN, PROJECT = "Prosopografio (personmenciaro) de pioniraj esperantistoj", "de la projekto La Genizo de Esperanto"
SHORT = "Prosopografio de pioniraj esperantistoj"
# the titles in italics wherever the title is cited (the editor, 2026-11-11: «*Prosopografio (personmenciaro) de pioniraj
# esperantistoj*, de la projekto *La Genizo de Esperanto*»; the title in italics in the header;
# the title and the project's name in italics in «Citu kiel» too)
TITLE_IT = "\\textit{" + TITLE_MAIN + "}, de la projekto \\textit{La Genizo de Esperanto}"
SHORT_IT = "\\textit{" + SHORT + "}"

PREAMBLE = r"""\documentclass[12pt,a4paper]{article}
\usepackage{fontspec}
\setmainfont{Regular.ttf}[Path=CRIM/,BoldFont=Bold.ttf,ItalicFont=Italic.ttf,BoldItalicFont=BoldItalic.ttf]
\newfontfamily\gb{Regular.ttf}[Path=EBG/,BoldFont=Bold.ttf,ItalicFont=Italic.ttf,BoldItalicFont=BoldItalic.ttf,Ligatures=TeX]
\newfontfamily\fs{STIXGeneral.otf}[Path=STIX,ItalicFont=STIXGeneral.otf,BoldFont=STIXGeneralBol.otf,BoldItalicFont=STIXGeneralBol.otf,Scale=MatchLowercase]
\newfontfamily\cd{Regular.ttf}[Path=CARDO/,Scale=MatchUppercase]
\newfontfamily\jp{Hiragino Mincho ProN W3}
\newcommand{\jpx}[1]{{\jp #1}}
% the scripts of the Wikipedias' own titles, printed as they are (2026-12-21: it was ruled that headwords may never be garbled in this way)
\newfontfamily\amf{Noto Sans Armenian}[Scale=MatchLowercase]\newcommand{\amx}[1]{{\amf #1}}
\newfontfamily\guf{Gurmukhi Sangam MN}[Scale=0.85]\newcommand{\gux}[1]{{\guf #1}}
\newfontfamily\taf{Tamil MN}[Scale=MatchLowercase]\newcommand{\tax}[1]{{\taf #1}}
\newfontfamily\tef{Telugu MN}[Scale=MatchLowercase]\newcommand{\tlx}[1]{{\tef #1}}
\newfontfamily\arf{Geeza Pro}[Script=Arabic,Scale=MatchLowercase]\newcommand{\arx}[1]{{\arf\beginR #1\endR}}
% (2026-12-23, the 51 giants: Bengali, Devanagari, Georgian, and the Chinese letters Hiragino lacks)
\newfontfamily\bnf{Bangla Sangam MN}[Scale=0.9]\newcommand{\bnx}[1]{{\bnf #1}}
\newfontfamily\dvf{Devanagari Sangam MN}[Scale=0.9]\newcommand{\dvx}[1]{{\dvf #1}}
\newfontfamily\gef{Arial Unicode MS}[Scale=MatchLowercase]\newcommand{\gex}[1]{{\gef\mdseries\upshape #1}}
\newfontfamily\zhf{Songti SC}\newcommand{\zhx}[1]{{\zhf #1}}
\newfontfamily\kof{Apple SD Gothic Neo}[Scale=MatchLowercase]\newcommand{\kox}[1]{{\kof #1}}
\TeXXeTstate=1\newcommand{\hbx}[1]{{\cd\beginR #1\endR}}
\usepackage{graphicx}\usepackage{array}
\newcommand{\warnx}[1]{\scalebox{0.8}{\fs #1}}\newcommand{\holex}[1]{{\fs\mdseries\upshape #1}}
\newcommand{\cdx}[1]{{\cd #1}}\newcommand{\gbx}[1]{{\gb #1}}\newcommand{\fsx}[1]{{\fs #1}}
\usepackage[margin=2.4cm]{geometry}
\usepackage[colorlinks,urlcolor=blue,linkcolor=blue,bookmarksnumbered=false]{hyperref}\urlstyle{same}
\usepackage{fancyhdr}\setlength{\headheight}{14pt}\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0.3pt}\lhead{\small HEADER}
\renewcommand{\footrulewidth}{0.3pt}\lfoot{\scriptsize FOOTER}\rfoot{\scriptsize paĝo \thepage{} el \pageref{FinoDeLaDokumento}}
\fancypagestyle{plain}{\fancyhf{}\renewcommand{\headrulewidth}{0pt}\renewcommand{\footrulewidth}{0.3pt}\lfoot{\scriptsize FOOTER}\rfoot{\scriptsize paĝo \thepage{} el \pageref{FinoDeLaDokumento}}}
\providecommand{\tightlist}{\setlength{\itemsep}{2pt}\setlength{\parskip}{0pt}}
\setcounter{secnumdepth}{-1}\setcounter{tocdepth}{1}\renewcommand{\contentsname}{Enhavo}
\setlength{\parindent}{0pt}\setlength{\parskip}{6pt}
\lineskiplimit=-\maxdimen
\newcommand{\lsub}[1]{\smash{\textsubscript{#1}}}
% a source one size smaller, in black (the editor, 2026-12-24)
\usepackage{xcolor}\newcommand{\tplon}{\begingroup\color[RGB]{0,148,0}}\newcommand{\tploff}{\endgroup}
\newcommand{\srcon}{\begingroup\footnotesize}\newcommand{\srcoff}{\endgroup}
% no single line of a paragraph alone at a page's head or foot (Odo on Beauchemin, pp. 18, 25)
\widowpenalty=10000\clubpenalty=10000\displaywidowpenalty=10000
\raggedright\hyphenpenalty=10000\exhyphenpenalty=10000\tolerance=9999
% every heading kept with what follows it (the editor, 2026-11-11): a new page
% before a heading with less than five lines' room under it (needspace's test, written out: this TeX Live has no needspace)
\makeatletter
% (a heading straight after another, «Aldonoj» then «Nomoj», makes no test of its own: the first heading's test covers both,
% else the second would push itself over and leave the first alone at the page's foot)
\newcommand{\keepnext}[1]{\if@nobreak\else\par\penalty-100\begingroup\setlength{\dimen@}{#1}\dimen@ii\pagegoal\advance\dimen@ii-\pagetotal
  \ifdim\dimen@>\dimen@ii\ifdim\dimen@ii>\z@\vfil\fi\break\fi\endgroup\fi}
\makeatother
\usepackage{etoolbox}
\pretocmd{\section}{\keepnext{9\baselineskip}}{}{}
\pretocmd{\subsection}{\keepnext{5\baselineskip}}{}{}
\pretocmd{\subsubsection}{\keepnext{5\baselineskip}}{}{}
\pretocmd{\paragraph}{\keepnext{4\baselineskip}}{}{}
\begin{document}
$body$
\end{document}
"""

COVER = r"""\begin{titlepage}\begin{center}
\vspace*{3cm}
{\huge\bfseries TITLE\par}
\vspace{0.3cm}
{\Large PROJECT\par}
\vspace{0.6cm}
{\LARGE\bfseries SUBTITLE\par}
\vspace{0.6cm}
{\large COUNT\par}
\vspace{2.5cm}
{\large Kompilis COMPILER\par
Melburno 2026\par
versio VERSION\par}
\vspace{1.5cm}
Permesilo: \href{https://creativecommons.org/licenses/by-sa/4.0/deed.eo}{CC BY-SA 4.0}, krom citaĵoj kaj bildoj el aliaj fontoj\par
\vspace{0.4cm}
Projekto: La Genizo de Esperanto. \url{https://genizo.opoudjis.net}\par
\end{center}\end{titlepage}
\setcounter{page}{2}
"""   # the cover is page 1, unnumbered, so that every printed number is the PDF's page (as tools/bingo-book.py)


def charset(p):
    cs = subprocess.run([FCQ, "-i", "0", "-f", "%{charset}", p], capture_output=True, text=True, check=True).stdout.split()
    s = set()
    for r in cs:
        a, _, b = r.partition("-"); s |= set(range(int(a, 16), int(b or a, 16) + 1))
    return s


# THE FOOTER, THE INFORMATION BOX, THE PLACEHOLDER AND THE COLOPHON (the editor, 2026-11-11
# a colophon at the end, its wording his, below). The box reads the newest cut of the card (its main table, the supplement
# and the Lingva Komitato of 1905; everyone in it is on the card, by definition), draws the ribbon, the flag and the placeholder
# with tools/bingo-visual.py's own code, and adds the other spellings from profiles/NAMES-REGISTER.tsv.
SITE = "https://genizo.opoudjis.net"
FOOTER = f"{SHORT_IT} · versio VERSION · CC BY-SA 4.0 · genizo.opoudjis.net"
CARD_ALIAS = {"belmont": "blumenthal", "wahl": "de-wahl", "thisell": "cederblad", "twombly": "twombley", "sepulveda-cuadra": "sepulveda"}   # (twombly 2026-12-07, release 0.2: the card's stem misspelt) the smelt's stem where the card has another (else the stem's last word: anselmo-morin → morin)
# the countries in the prosopography's Esperanto, -ujo for a people's land (memory: the site's style), from the card's English
UJO = {"Francio": "Francujo", "Rusio": "Rusujo", "Britio": "Britujo", "Aŭstrio-Hungario": "Aŭstrujo-Hungarujo", "Germanio": "Germanujo",
       "Italio": "Italujo", "Belgio": "Belgujo", "Svedio": "Svedujo", "Hispanio": "Hispanujo", "Bulgario": "Bulgarujo", "Japanio": "Japanujo",
       "Norvegio": "Norvegujo", "Danio": "Danujo", "Grekio": "Grekujo", "Persio": "Persujo", "Portugalio": "Portugalujo", "Barato": "Hindujo",
       "Pollando": "Polujo", "Litovio": "Litovujo", "Estonio": "Estonujo", "Ukrainio": "Ukrainujo", "Svislando": "Svisujo",
       "Finnlando": "Finnlando", "Nederlando": "Nederlando"}
COLOPHON = (   # the editor's points, 2026-11-11, in Esperanto; X and Y the items read and held at the release
    "\\href{" + SITE + "}{La Genizo de Esperanto: genizo.opoudjis.net}\\par\\smallskip "
    # the editor's own wording, 2026-11-11 01:0x
    "La prosopografio estas farata per artefarita inteligenteco, kunlabore kun la redaktoro, Nick Nicholas. Ĝia metodo estas severa: "
    "ĉiu atomeca fakto estas eltirita el fonto kaj kontrolata kontraŭ pluraj fontoj, ĉiu aserto estas pravigata per siaj fontoj, kaj "
    "necertaĵoj kaj truoj agnoskiĝas eksplicite.\\par\\smallskip "
    "Iuj faktoj neeviteble preterlasiĝas, kaj kelkajn konkludojn evidentajn al homo, la AI mistrafas; sed ĉiu homo, kiu trairus cent "
    "milionojn da vortoj, farus ankaŭ siajn proprajn erarojn.\\par\\smallskip "
    "La prosopografio estas daŭre ĝisdatigata, dum ĝi kovras ĉiam pli da fontoj, kaj dum korektiĝas la eraroj en la eltirado kaj la "
    "akordigo de la faktoj. Ĉi tiu versio kovras XITEMS erojn el la YITEMS fontaj dokumentoj, kiujn la projekto havas.")
_TMP = tempfile.mkdtemp(prefix="prosopografio-")   # the drawn pictures of one run


def items_read_and_held():
    """X: the items dowsed (dowse/DOWSED-ITEMS-LATEST.tsv, at the last harvest); Y: the items the project holds, the item table's
    and the dowsed items outside it (born-digital texts)."""
    rd = lambda p: list(csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))
    held = rd(os.path.join(G, "OCR-ITEM-TABLE.tsv")); read = rd(os.path.join(G, "dowse", "DOWSED-ITEMS-LATEST.tsv"))
    hi, hk = {r["item"] for r in held}, {r["key"] for r in held}
    x = {r["item"] for r in read}
    return len(x), len(hi) + len({r["item"] for r in read if r["item"] not in hi and r["key"] not in hk})


def bv():
    """tools/bingo-visual.py, for its ribbon, flags and placeholder"""
    import importlib.util
    if "_BV" not in globals():
        sp = importlib.util.spec_from_file_location("bingo_visual", os.path.join(HERE, "bingo-visual.py"))
        m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); globals()["_BV"] = m
    return globals()["_BV"]


def card_row(stem):
    files = latest_card_csvs()
    # (2026-12-17, release 0.3: round 3 smelted people of the period-press table (Borovko, Gasse, Majnov, …) and of Nia Diligenta
    # Kolegaro's (Lorenz, Stamatiadis); both tables have the card's columns)
    files += [files[0].replace(".csv", f"-{t}.csv") for t in ("lk1905", "gazetaro", "ndk")]
    # (2026-12-18 00:2x, the name guard: the card has two rows under «lemaire», Charles and René; the fallback to the stem's last
    # word took the first, so René Lemaire's 0.3 biography carried Charles Lemaire's box. Of several rows under the fallback, only
    # one whose full_name carries the stem's other words is taken; a row alone is taken as before)
    for want in (CARD_ALIAS.get(stem, stem), stem.split("-")[-1]):
        rows = [r for f in files if os.path.exists(f) for r in csv.DictReader(open(f, encoding="utf-8")) if r.get("stem") == want]
        if want != stem and "-" in stem and want != CARD_ALIAS.get(stem):
            rest = set(stem.split("-")[:-1])
            fit = [r for r in rows if rest <= set(NG.fold_words(r.get("full_name", "")))]
            rows = fit or (rows if len(rows) == 1 else [])   # one row alone is taken (Fjodor/Feodor Postnikov); the name guard judges it
        if rows: return rows[0]
    return None


def esc(s):
    return re.sub(r"([&%#_$])", r"\\\1", s)


def placeholder_tex():
    p = os.path.join(_TMP, "placeholder.png")
    if not os.path.exists(p): bv().placeholder(400, 520).save(p)
    return f"\\begingroup\\lineskiplimit=0pt\\begin{{center}}\\includegraphics[height=6.5cm]{{{p}}}\\end{{center}}\\par\\endgroup"


# THE ADRESARO BY ENTRY NUMBER (2026-11-14, Miles, agreed with Ezri; the editor: the box to cite the entry's number, not the
# volume, and a man entered twice, as Emeric under a miscopied initial and under his right name, to have both): every entry the
# card's evidence names, in either form, «Adresaro Y, serio S, n-ro N» or the locator «adresaro-Y-serio-S[-part], ¶ N»; the
# locator's ¶ N is the N-th non-empty line of sources/born-digital-text/adresaro-Y-serio-S[-part].txt, which opens with the
# entry's number («7981. 7981. PAH?ANG …»). Numbers sorted within a volume, duplicates removed; a volume whose locator cannot be
# turned into a number is printed as the volume. The profiles' other Adresaro lines (own entries and mentions mixed) stay out.
ADR_TEXT = os.path.join(G, "sources", "born-digital-text")
_ADR_LINES = {}


def adresaro_entries(ev):
    vols = {}
    for y, s, n in re.findall(r"Adresaro (\d{4}), serio (\d+), n-ro (\d+)", ev):
        vols.setdefault((y, str(int(s))), set()).add(int(n))
    for y, s, part, p in re.findall(r"adresaro-(\d{4})-serio-(\d+)(-\d)?, ¶ ?(\d+)", ev):
        v = vols.setdefault((y, str(int(s))), set())
        f = os.path.join(ADR_TEXT, f"adresaro-{y}-serio-{s}{part}.txt")
        if f not in _ADR_LINES:
            _ADR_LINES[f] = [l for l in open(f, encoding="utf-8").read().split("\n") if l.strip()] if os.path.exists(f) else []
        L = _ADR_LINES[f]
        m = re.match(r"\s*(\d+)\.", L[int(p) - 1]) if 0 < int(p) <= len(L) else None
        if m: v.add(int(m.group(1)))
    return "; ".join(f"{y}, serio {s}" + (", " + "; ".join(f"n-ro {n}" for n in sorted(ns)) if ns else "")
                     for (y, s), ns in sorted(vols.items(), key=lambda kv: (kv[0][0], int(kv[0][1]))))


# THE FOUR EARLIER MARKS OF EMINENCE (the editor, 2026-11-17 11:4x: there are four earlier marks of the subjects’ eminence, and he wanted an entry for them in the info box; show them as a tick or a cross, since being missing from those sources also tells something): ✓ or ✗ for each, from the newest bingo-card/EMINENTECO-‹tag›.tsv (tools/eminenteco.py). The Wikipedia
# mark is read from the dump of 2026-10-01, before the prosopography could feed it (the editor: once articles draw on the
# prosopography it is once articles draw on the prosopography, it stops counting as an independent witness and is withdrawn).
def eminence(r):
    fs = sorted(glob.glob(os.path.join(CARD, "EMINENTECO-*.tsv")))
    fs = [f for f in fs if not os.path.basename(f).startswith("EMINENTECO-REVIEW")]
    if not fs: return ""
    rows = [l.rstrip("\n").split("\t") for l in open(fs[-1], encoding="utf-8") if not l.startswith("#")]
    h = rows[0]
    e = next((dict(zip(h, x)) for x in rows[1:] if x[0] == r.get("stem") and x[1] == r.get("full_name")), None)
    if not e: return ""
    yr = "; ".join(re.findall(r"(\d{4}):", e["alcalde_year"]))
    items = [(e["eowiki"], "la Vikipedio en Esperanto (la stato de 2026-10-01)"),
             (e["ede"], "\\textit{Enciklopedio de Esperanto} (1933)"),
             (e["ndk"], "\\textit{Nia diligenta kolegaro} (Korĵenkov kaj Gorecka, 2018)"),
             (e["alcalde"], "«La esperantisto de la jaro (1887–1997)» (Alcalde, 2017)" + (f": {yr}" if e["alcalde"] == "✓" and yr else ""))]
    # THE FIFTH, THE HUNDRED OF LITERATURA FOIRO (2026-12-07, Miles; the editor):
    # «Pretas jam la listo», the chief editor's provisional list of the hundred most eminent Esperantists, LF 195 (2002); a name
    # only in its margin («estos menciitaj kadre de alies biogramoj») ticked with that said; from EMINENTECO-2026-12-07c on
    if e.get("lf2002"):
        # (its name in the box, the editor 2026-12-07 21:2x)
        lf = "Listo de \\textit{Literatura Foiro} (n-ro 195, 2002)"
        items.append(("✓", lf + ", nur en la marĝeno") if e["lf2002"] == "◦" else (e["lf2002"], lf))
    # a witness not settled («?», a person added to the card after the Wikipedia table was made) is left out of the box
    items = [(m, t) for m, t in items if m in ("✓", "✗")]
    # ✓ from STIX General; the cross as «×» (Crimson Pro): no face of the book has ✗ (checked 2026-11-17)
    return " \\newline ".join(f"{ {'✗': '×'}.get(m, m)} {t}" for m, t in items)


def infobox(stem, name, kind, version, compiler):
    """The box under the pictures: from the card, -> TeX, or exit if the person is not on it."""
    r = card_row(stem)
    if not r: sys.exit(f"{stem}: not on the card (main table, supplement, the Lingva Komitato of 1905, the period press, NDK): no box")
    V = bv()
    toks = V.tokens(r["tags_in_sequence"])
    born = next((y for m, y, _ in toks if m == "*"), "") or "⚫"
    died = next((y for m, y, _ in toks if m in "†‡"), "") or "⚫"
    c = r["country"]; base = re.sub(r" \(.*", "", c); sub = re.search(r"\((.*)\)", c)
    eo = UJO.get(V.COUNTRY_EO.get(base, base), V.COUNTRY_EO.get(base, base))
    if sub: eo += f" ({UJO.get(V.SUB_EO.get(sub.group(1), sub.group(1)), V.SUB_EO.get(sub.group(1), sub.group(1)))})"
    fp = os.path.join(_TMP, f"flag-{stem}.png"); fi = Image.new("RGB", (192, 128), (255, 255, 255)); V.flag(fi, c, 0, 0, 192, 128); fi.save(fp)
    adr = adresaro_entries(r.get("evidence", "")) or "⚫"
    # the ribbon, drawn as on the card, and a key of its own marks only
    s = 46
    W = sum(w for _, w in V.band_rows(toks, 10 ** 6, s)[0][0]) + int(s * .6)   # one row, as wide as its marks
    h = V.band_height(r["tags_in_sequence"], W, s)
    bp = os.path.join(_TMP, f"band-{stem}.png"); bi = Image.new("RGB", (W, h), V.BAND); V.band(bi, (0, 0, W, h), r["tags_in_sequence"], s); bi.save(bp)
    # the key of the ribbon's own marks, «*» too (the editor, 2026-11-11): each mark drawn as on
    # the card, its meaning set in the text's face
    used = []
    for m, _, _ in toks:
        if m not in used: used.append(m)
    meaning = dict(V.KEY)
    key = []
    for i, m in enumerate(used):
        gp = os.path.join(_TMP, f"mark-{stem}-{i}.png"); gi = Image.new("RGB", (72, 72), V.BAND); V.glyph(ImageDraw.Draw(gi), m, 6, 6, 60); gi.save(gp)
        mean = meaning.get(m, "")
        # a meaning the card's key gives for one person in its second half (💚: «…antaŭ 1894; poste nur Guillaume, apoganto sen
        # lerni ĝin»): that half only in that person's box, the first half in every other (the editor, 2026-11-11
        #)
        part = re.match(r"(.*?); poste nur (\w+), (.*)$", mean)
        # the biographies' own key only (the editor, 2026-12-24): the other planned language is Occidental unless the ribbon says which
        if mean == "aliĝis al alia planlingvo": mean += " (Occidental defaŭlte)"
        if part: mean = part.group(3) if r.get("stem", "").lower() == part.group(2).lower() else part.group(1)
        key.append(f"\\hangindent=1.5em\\hangafter=1\\raisebox{{-0.2em}}{{\\includegraphics[height=1em]{{{gp}}}}}\\enspace {tex_text(mean, stem)}")
    rows = [("Naskiĝis", born), ("Mortis", died),
            ("Lando (laŭ la limoj de 1906)", f"\\raisebox{{-0.15em}}{{\\includegraphics[height=0.9em]{{{fp}}}}}\\enspace {esc(eo)}"),
            ("Faktoj en la prosopografio", f"{int(r['n_fact_lines']):,}".replace(",", " ")), ("La Adresaro de Zamenhof", adr)]
    if r.get("plate"):
        # the card's own notes inside a caption in Esperanto (the editor, 2026-11-11;
        # the same fix asked of the card's table)
        cap = r["caption"].replace("[shared legend as above]", "[la komuna surskribo, kiel supre]").replace("[shared legend, spanning TL+TR:]", "[komuna surskribo super la du supraj portretoj:]").replace("[photo credit printed under the portrait: «TRA LA MONDO»]", "[sub la portreto presita: «TRA LA MONDO»]")
        rows.append(("La albumo de Schuck", f"tabulo {esc(r['plate'].split(' ')[0])}: «{esc(cap)}»"))
    em = eminence(r)
    if em: rows.append(("Antaŭaj signoj de eminenteco", em))
    forms = names_forms(stem)
    if forms: rows.append(("Aliaj formoj", "; ".join(forms)))
    tab = "\n".join(f"{tex_text(a, stem)} & {tex_text(b, stem)}\\\\[2pt]" for a, b in rows)
    cite = (f"{compiler} (kompil.), «{'La biografio' if kind == 'bio' else 'La skiza biografio'} de {name}», en {TITLE_IT}, versio "
            f"{version}, Melburno 2026, \\url{{{SITE}}}")
    # the box's baseline at its foot ([b]) and the depth after it nothing, so that the fixed line spacing sets no line over it
    return ("\\begingroup\\lineskiplimit=0pt\\begin{center}\\fbox{\\begin{minipage}[b]{0.94\\textwidth}\\small\\setlength{\\parskip}{3pt}"
            f"\\begin{{tabular}}{{@{{}}>{{\\raggedright\\arraybackslash}}p{{5.2cm}}>{{\\raggedright\\arraybackslash}}p{{9.6cm}}@{{}}}}\n{tab}\n\\end{{tabular}}\\par\\medskip "
            # the heading and the ribbon centred, the key under the ribbon in two columns, each entry wrapping within its column
            # (the editor, 2026-11-11
            # the 💚 line ran past the column
            #); a long ribbon (Beauchemin's thirteen marks) kept within the box
            "{\\centering\\textbf{La bendo de la bingo-karto}\\par\\smallskip "
            f"\\includegraphics[width=\\linewidth,height=1.15cm,keepaspectratio]{{{bp}}}\\par\\smallskip "
            "\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{0.47\\linewidth}@{\\hspace{0.04\\linewidth}}>{\\raggedright\\arraybackslash}p{0.47\\linewidth}@{}}"
            + "\\\\[1pt] ".join(" & ".join(key[i:i + 2] + ([""] if len(key[i:i + 2]) == 1 else [])) for i in range(0, len(key), 2))
            + "\\end{tabular}\\par}\\medskip "
            f"{{\\raggedright\\textbf{{Citu kiel:}} {tex_text(cite, stem)}\\par}}"
            "\\end{minipage}}\\end{center}\\par\\prevdepth=0pt\\endgroup")


def names_forms(stem):
    """the register's other forms of the person's main form (relation «name form»): the scripts and spellings beside the Latin"""
    head = None
    p = os.path.join(SMELT, stem, "PROFILE-FROZEN-2026-11-09s.md")
    for f in sorted(glob.glob(os.path.join(SMELT, stem, "PROFILE-FROZEN-*.md"))): p = f
    if os.path.exists(p):
        m = re.match(r"# (.+?) — ", open(p, encoding="utf-8").readline()); head = m.group(1) if m else None
    if not head: return []
    out = []
    for r in csv.DictReader((l for l in open(os.path.join(G, "profiles", "NAMES-REGISTER.tsv"), encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        if r.get("main_form") == head and r.get("relation") == "name form" and r["name"] not in out and re.search(r"[^\x00-\u024f]", r["name"]):
            out.append(r["name"])
    return out


def colophon():
    x, y = items_read_and_held()
    return ("\\par\\vfill\\begingroup\\lineskiplimit=0pt\\noindent\\rule{\\linewidth}{0.3pt}\\par\\smallskip{\\itshape\\footnotesize "
            + COLOPHON.replace("XITEMS", f"{x:,}".replace(",", " ")).replace("YITEMS", f"{y:,}".replace(",", " "))
            + "\\label{FinoDeLaDokumento}\\par}\\endgroup")


CRIM = charset(os.path.join(FONTS, "Crimson-Pro", "Regular.ttf"))
EB = charset(os.path.join(FONTS, "EB-Garamond", "Regular.ttf"))
SX = charset(os.path.join(STIX, "STIXGeneral.otf"))
HIRA = charset("/System/Library/Fonts/ヒラギノ明朝 ProN.ttc")   # a CJK run with a letter it lacks («东») is set whole in Songti SC (2026-12-23)
# (2026-12-17, release 0.3: Gauntlett's biography quotes Japanese, «行進»; the system's Hiragino Mincho for the CJK blocks only)
def cjk(o):
    return 0x3000 <= o <= 0x30ff or 0x3400 <= o <= 0x4dbf or 0x4e00 <= o <= 0x9fff or 0xff00 <= o <= 0xffef
# (the same day: Talmey's Yiddish name, «מאַקס תלמוד»; Cardo has Hebrew, set right to left by XeTeX's \beginR … \endR)
def hebrew(o):
    return 0x0590 <= o <= 0x05ff
NOFACE = {}   # character -> the stems it occurs in, where no face has it


def script(o):
    return 0x370 <= o <= 0x3ff or 0x1f00 <= o <= 0x1fff or 0x400 <= o <= 0x52f


def tex_text(s, stem):
    """A run of text (no link targets in it): each character Crimson Pro lacks, and every Greek and Cyrillic letter, put in a
    command pandoc passes through as raw TeX (a brace group it would escape): \\gbx{…} EB Garamond, \\fsx{…} STIX General,
    \\cdx{¶} Cardo, \\warnx{⚠} STIX at 80%."""
    out, run, kind = [], "", None
    def flush():
        nonlocal run, kind
        # (a right-to-left run's trailing spaces after it, or the reversal sets them before it)
        tail = run[len(run.rstrip(" ")):] if kind in ("h", "r") else ""
        if kind == "j" and any(ord(c) not in HIRA for c in run): kind = "z"
        if run: out.append({"g": "\\gbx{", "j": "\\jpx{", "h": "\\hbx{", "a": "\\amx{", "u": "\\gux{", "t": "\\tax{", "e": "\\tlx{",
                            "r": "\\arx{", "k": "\\kox{", "b": "\\bnx{", "d": "\\dvx{", "i": "\\gex{", "z": "\\zhx{"}.get(kind, "\\fsx{") + run[:len(run) - len(tail)] + "}" + tail)
        run, kind = "", None
    for ch in s:
        o = ord(ch)
        if ch == "¶": flush(); out.append("\\cdx{¶}"); continue
        if ch == "⚠": flush(); out.append("\\warnx{⚠}"); continue
        if ch == "⚫": flush(); out.append("\\holex{⚫}"); continue   # STIX has none in bold (Nylén's heading, 2026-12-23)
        if o > 127 and (o not in CRIM or script(o)):
            if hebrew(o): k = "h"
            elif o in EB: k = "g"
            elif o in SX: k = "s"
            elif cjk(o): k = "j"
            # the Wikipedias' own titles (2026-12-21): Armenian, Gurmukhi, Tamil, Telugu, and the Arabic script (Persian,
            # Punjabi), right to left as the Hebrew
            elif 0x530 <= o <= 0x58F: k = "a"
            elif 0xA00 <= o <= 0xA7F: k = "u"
            elif 0x980 <= o <= 0x9FF: k = "b"
            elif 0x900 <= o <= 0x97F: k = "d"
            elif 0x10A0 <= o <= 0x10FF or 0x1C90 <= o <= 0x1CBF: k = "i"
            elif 0xB80 <= o <= 0xBFF: k = "t"
            elif 0xC00 <= o <= 0xC7F: k = "e"
            elif 0x600 <= o <= 0x6FF or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF or o in (0x200C, 0x200D): k = "r"
            elif 0xAC00 <= o <= 0xD7AF or 0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F: k = "k"
            else: NOFACE.setdefault(ch, set()).add(stem); continue
            if kind and k != kind: flush()
            run += ch; kind = k; continue
        if run and kind in ("g", "h", "a", "u", "t", "e", "r", "k", "b", "d", "i") and ch == " ": run += ch; continue
        flush(); out.append(ch)
    flush()
    return "".join(out)


FORMS = [   # the venture's Esperanto forms, set at print time over what the writers wrote (their returns stay as written)
    # the editor, 2026-11-10
    (re.compile(r"\bOCR\b"), "OSR"),
    # the editor, 2026-11-10; a writer's gloss after the
    # German name folded into one; the writers' «Aŭstria» made «Aŭstra», its endings kept; the sigla (ÖNB2026) untouched
    (re.compile(r"Österreichischen? Nationalbibliothek\s*[\[(]Aŭstri?a Nacia Biblioteko[\])]"), "Aŭstra Nacia Biblioteko"),
    (re.compile(r"Österreichischen? Nationalbibliothek"), "Aŭstra Nacia Biblioteko"),
    (re.compile(r"\bAŭstria(n?) Nacia(n?) Biblioteko(n?)"), r"Aŭstra\1 Nacia\2 Biblioteko\3"),
    (re.compile(r"Aŭstra Nacia Biblioteko\s*[\[(]Aŭstra Nacia Biblioteko[\])]"), "Aŭstra Nacia Biblioteko"),
]


def forms(s):
    for p, r in FORMS: s = p.sub(r, s)
    return smart_quotes(s)


# TYPOGRAPHIC QUOTES AND APOSTROPHES (the editor, 2026-11-11, of «—(”Ido.”)»: a curly-quote error at a boundary,
# likely to recur; of «Uniono di l'Amiki»: a straight apostrophe there): TeX sets a straight " as a closing quote wherever it
# stands; here each straight quote is made the curly one its place calls for: opening after the start, a space, a bracket, a
# dash, a slash or «, the markdown stars and underscores looked through; closing elsewhere; an apostrophe between letters (l'Amiki,
# Ido's) the closing single quote; a curly closing quote where an opening one belongs turned round
OPENERS = set(" \t\n([{«—–/“‘") | {""}


def smart_quotes(s):
    out = []
    for i, ch in enumerate(s):
        if ch in "\"'”’":
            j = i - 1
            while j >= 0 and s[j] in "*_": j -= 1
            prev = s[j] if j >= 0 else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            opening = prev in OPENERS and nxt not in " \t\n" and not (ch in "'’" and nxt.isdigit())   # «'08» an elision
            if ch in "\"”": ch = "“" if opening else "”"
            else: ch = "‘" if opening else "’"
        out.append(ch)
    return "".join(out)


TARGET = re.compile(r"(\]\([^)\s]*\)|<https?://[^>\s]+>)")   # a link's target and an autolink: never wrapped, non-ASCII %-encoded


def tex_md(s, stem):
    s = s.replace("\ufe0f", "")
    # every backslash, dollar, caret and tilde the text holds is printed as itself, never read as TeX, mathematics, a superscript
    # or a subscript (the editor, 2026-11-10):
    # Wallon's «\Val!ou» (the OCR's reading of «Wallon», quoted as a misreading), Dragoumis's «D^r», Bourlet's «5$11»
    s = s.replace("\\", "\\\\")
    s = re.sub(r"([$^~])", r"\\\1", s)
    s = re.sub(r"<sub>([^<]*)</sub>", r"\\lsub{\1}", s)
    # A LINE MAY BREAK AFTER A HYPHEN IN A CITATION (the editor, 2026-12-21 10:2x: noted that the long Wikipedia
    # citations spoil the line spacing and asked for a line break to be allowed at a hyphen in a citation; \exhyphenpenalty=10000 forbids it everywhere): inside a run
    # of labels, «[Wikip Þorsteinn-Þorsteinsson en:¶8c]», each hyphen between letters is followed by a permitted break
    s = re.sub(r"\[((?:[^\[\]\n]|\[[^\[\]\n]*\])+)\](?!\()",
               lambda m: "[" + re.sub(r"(?<=\w)-(?=\w)", r"-\\allowbreak{}", m.group(1)) + "]"
               if re.match(r"[A-ZĈĜĤĴŜŬÖ][\w.]*[ :]", m.group(1)) and ":" in m.group(1) else m.group(0), s)
    parts = TARGET.split(s)
    for i in range(1, len(parts), 2):
        p = parts[i]
        if p.startswith("<"): parts[i] = "<" + urllib.parse.quote(p[1:-1], safe=":/?&=#%+@,;~!$*'()[]-._") + ">"
        elif not p.startswith("](#"): parts[i] = "](" + urllib.parse.quote(p[2:-1], safe=":/?&=#%+@,;~!$*'()[]-._") + ")"
    for i in range(0, len(parts), 2): parts[i] = tex_text(forms(parts[i]), stem)
    return "".join(parts)


IMG = re.compile(r'<img src="([^"]+)"[^>]*>')
MISSING_PICTURES = []
PICS = []   # the pictures' TeX, put back by put_pictures() after tex_md, which would escape its commands


def put_pictures(md):
    return re.sub(r"PICTUREBLOCK(\d+)END", lambda m: PICS[int(m.group(1))], md)


def pictures(md, base, stem):
    """A gist view's «<p><img …> <img …></p>» line: the pictures side by side, centred, each at most 6.5 cm high and within its
    share of the width."""
    def one(m):
        srcs = IMG.findall(m.group(0))
        w = 0.95 / max(1, len(srcs))
        cells = []
        for s in srcs:
            p = os.path.normpath(os.path.join(base, urllib.parse.unquote(s)))   # the view's %-encoded names (Carlo_Bourlet%2C_1908.jpg)
            if not os.path.exists(p): MISSING_PICTURES.append((stem, p)); continue
            cells.append(f"\\includegraphics[height=6.5cm,width={w:.2f}\\textwidth,keepaspectratio]{{{p}}}")
        # the fixed line spacing set aside for the pictures alone: under \lineskiplimit=-\maxdimen a picture's line would be
        # set one baseline below the line before it and overprint it
        PICS.append("\\begingroup\\lineskiplimit=0pt\\begin{center}" + "\\hspace{0.8em}".join(cells) + "\\end{center}\\par\\endgroup")
        return f"PICTUREBLOCK{len(PICS) - 1}END"
    return keep_with_next(re.sub(r"(?m)^<p>(?:\s*<img [^>]*>)+\s*</p>$", one, md))


# KEEP WITH NEXT FOR EVERY HEADING (the editor, 2026-11-11; 2026-12-08 11:2x, of
# «Pliaj portretoj» alone at the foot of Mudie's p. 123: the editor said that keeping headings with the following text is a general problem, the editor said the keep-with-next problem applies to headings in general).
# The preamble's \keepnext covers \section … \paragraph, asking 4-9 lines' room; two cases slipped past it: a heading made of a
# bold line alone («**Pliaj portretoj**», «**Parto g (la temaj sekcioj):**»), which LaTeX sees as a paragraph, and any heading
# followed by a picture block, 6.5 cm high, far more than the lines asked. A placeholder paragraph before such a heading, put back
# as raw TeX by put_pictures() (tex_md would escape it).
HEADLIKE = re.compile(r"(?m)(^|\n\n)(#{1,6} [^\n]+|\*\*[^*\n]{1,120}\*\*:?)\n\n(?=(PICTUREBLOCK\d+END)?)")


def keep_with_next(md):
    def one(m):
        if m.group(3): need = "6.5cm+3\\baselineskip"            # a picture block follows: its height and its caption's lines
        elif m.group(2).startswith("**"): need = "4\\baselineskip"   # a bold line as a heading, as \paragraph
        else: return m.group(0)                                    # a real heading before text: the preamble's test
        PICS.append(f"\\keepnext{{\\dimexpr {need}\\relax}}")
        return f"{m.group(1)}PICTUREBLOCK{len(PICS) - 1}END\n\n{m.group(2)}\n\n"
    return HEADLIKE.sub(one, md)


def inner_titles(md):
    """A picture's caption, set in italics, that holds a title in italics («*1. foto: … el *Les Prix Nobel 1920* (…)*»): the
    title set upright inside it, as the biographies' abstracts do (the editor, 2026-10-19), so that the stars pair"""
    def one(m):
        body = m.group(1)
        # every inner title «*T*» → «_T_»: pandoc nests «_…_» inside «*…*» (it never nests one star in another), and LaTeX's
        # \emph inside \emph is upright. (Until 2026-12-08 the stars were moved to close and reopen the italics, «el* T *(A.»,
        # which held only for a title after a space: Mudie's «(*Esperantistaj portretoj* (Dresdeno» after a parenthesis kept
        # its stars, and the caption's italics broke from the first title on; the editor: he reported that the first photo caption came out in italics with stray asterisks scattered through it)
        return "*" + re.sub(r"\*([^*\n]+)\*", lambda k: f"_{k.group(1)}_", body) + "*"
    md = re.sub(r"(?m)^\*(\d+\. [^\n]*\*[^*\n]+\*[^\n]*)\*$", one, md)
    # the captions of several pictures, a numbered list («2. *foto: … *Universo* 1909 …*»; 2026-12-24: only the lone caption was set)
    return re.sub(r"(?m)^(\d+\. )\*((?:foto|karikaturo): [^\n]*\*[^*\n]+\*[^\n]*)\*$", lambda m: m[1] + one(re.match(r"(.*)", m[2])), md)


def notes_out(md):
    """The tools' provenance notes («`[tools/… ]`» lines), which belong to the working copies, not the reading copies."""
    return re.sub(r"(?m)^`\[[^\n]*\]`\s*\n", "", md)


def latest_card_csvs():
    """The newest cut of the card and its supplement: the order of the people."""
    vs = sorted({re.search(r"bingo-card-v(\d+(?:\.\d+)*)", f).group(1) for f in glob.glob(os.path.join(CARD, "bingo-card-v*.csv"))},
                key=lambda v: [int(x) for x in v.split(".")])
    v = vs[-1]
    return [os.path.join(CARD, f"bingo-card-v{v}.csv"), os.path.join(CARD, f"bingo-card-v{v}-supplement.csv")]


def outside_series():
    """the people with a biography who are not on the card and not published in the main sequence (the editor, 2026-12-24, of
    Georgo Davidov: kept, but apart; the card's man of that surname is Jonko)"""
    p = os.path.join(SMELT, "EKSTER-LA-KARTO.tsv")
    return {l.split("\t")[0] for l in open(p, encoding="utf-8") if l.strip() and not l.startswith(("#", "stem\t"))} if os.path.exists(p) else set()


def order(stems):
    """the card's order: its main table, the supplement, then the Lingva Komitato of 1905; a smelt stem found under the card's
    own stem (CARD_ALIAS, or its last word)"""
    files = latest_card_csvs(); files.append(files[0].replace(".csv", "-lk1905.csv"))
    pos, n = {}, 0
    for f in files:
        if not os.path.exists(f): continue
        for r in csv.DictReader(open(f, encoding="utf-8")):
            pos.setdefault(r.get("stem"), n); n += 1
    at = lambda s: min((pos[k] for k in (CARD_ALIAS.get(s, s), s.split("-")[-1]) if k in pos), default=None)
    on = sorted((s for s in stems if at(s) is not None), key=at)
    return on + sorted(s for s in stems if at(s) is None)


def shadow_links(md):
    """the addresses in MD on a shadow library (sigla.py's list; the editor, 2026-12-24)"""
    import sigla
    return sorted({u for u in re.findall(r"https?://[^\s<>()\[\]{}\"«»]+", md) if not sigla.allowed(u)})


def compile_pdf(md, header, out, replace, footer):
    bad = shadow_links(md)   # the last gate for every PDF, biography or volume: no link to a shadow library, whatever the text holds
    if bad: sys.exit(f"refusing, {os.path.basename(out)}: links to shadow libraries (tools/sigla.py SHADOW): " + ", ".join(bad))
    if os.path.exists(out) and not replace: sys.exit(f"{out} exists (--replace to overwrite)")
    if "<img" in md or "PICTUREBLOCK" in md or "\\\\includegraphics" in md: sys.exit(f"{out}: a picture not placed, nothing written")
    pics = md.count("\\includegraphics")
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "t.md"), "w", encoding="utf-8").write(md)
        tpl = (PREAMBLE.replace("CRIM", os.path.join(FONTS, "Crimson-Pro")).replace("EBG", os.path.join(FONTS, "EB-Garamond"))
               .replace("CARDO", os.path.join(FONTS, "Cardo")).replace("Path=STIX", "Path=" + STIX).replace("HEADER", header).replace("FOOTER", footer))
        open(os.path.join(tmp, "tpl.tex"), "w", encoding="utf-8").write(tpl)
        subprocess.run([PANDOC, "t.md", "-f", "markdown-smart+gfm_auto_identifiers", "-o", "t.tex", "--template", "tpl.tex"], check=True, cwd=tmp)
        for _ in range(3):   # three times: the contents, then the pages it pushes on, then the links' targets
            r = subprocess.run([XELATEX, "-interaction=batchmode", "-halt-on-error", "t.tex"], cwd=tmp, capture_output=True, text=True)
        log = open(os.path.join(tmp, "t.log"), encoding="utf-8", errors="replace").read()
        if r.returncode or not os.path.exists(os.path.join(tmp, "t.pdf")):
            sys.exit(f"xelatex failed for {out}:\n" + log[-2500:])
        miss = sorted(set(re.findall(r"Missing character: There is no (.+?) in font ([^!]+)!", log)))
        if miss: sys.exit(f"{out}: xelatex found characters missing from their face, nothing written: {miss[:20]}")
        dead = sorted(set(re.findall(r"name\{([^}]*)\} has been referenced but does not exist", log)))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(os.path.join(tmp, "t.pdf"), out)
    n = len(PdfReader(out).pages)
    if n == 0: sys.exit(f"{out}: no pages")
    print(f"{os.path.relpath(out, G)}: {n} pages, {pics} pictures, {os.path.getsize(out) // 1024} KB" + (f"; {len(dead)} contents links with no heading: {dead[:5]}" if dead else ""))


def stop_if_faults():
    if NOFACE or MISSING_PICTURES:
        for ch, st in sorted(NOFACE.items()): print(f"no face has {ch!r} (U+{ord(ch):04X}): {', '.join(sorted(st))}", file=sys.stderr)
        for st, p in MISSING_PICTURES: print(f"{st}: picture missing: {p}", file=sys.stderr)
        sys.exit("stopped before writing: the faults above")


def captions_gate(stems, tag, kind):
    import smelt_links_check as LC
    en = [(s, x) for s in stems if os.path.exists(os.path.join(SMELT, s, f"{kind}-{tag}.md"))
          for x in LC.english_captions(open(os.path.join(SMELT, s, f"{kind}-{tag}.md"), encoding="utf-8").read())]
    if en: sys.exit("refusing, English or our working notes in a picture's caption (mend smelt/PORTRETOJ.tsv, then tools/smelt-portraits.py repicture TAG --write):\n  "
                    + "\n  ".join(f"{s}: {', '.join(w)}: {c[:140]}" for s, (c, w) in en))


def gists(a):
    files = sorted(glob.glob(os.path.join(SMELT, "*", f"S4-GIST-VIEW-{a.tag}.md")))
    stems = order([f.split(os.sep)[-2] for f in files if f.split(os.sep)[-2] not in a.skip and f.split(os.sep)[-2] not in outside_series()])
    if not stems: sys.exit(f"no smelt/*/S4-GIST-VIEW-{a.tag}.md")
    wrong = [r for r in (NG.refuse_reason(s, a.tag, card_row(s)) for s in stems) if r]   # the name guard, as in bio()
    if wrong: sys.exit("refusing, the gist's person is not the card's:\n  " + "\n  ".join(wrong))
    captions_gate(stems, a.tag, "S4-GIST-VIEW")
    body = []
    for s in stems:
        p = os.path.join(SMELT, s, f"S4-GIST-VIEW-{a.tag}.md")
        md = inner_titles(notes_out(open(p, encoding="utf-8").read()))
        md = pictures(md, os.path.dirname(p), s)
        h = re.search(r"(?m)^# (La skiza biografio de )?(.+)$", md)
        if not h: sys.exit(f"{s}: no «# » title in {os.path.relpath(p, G)}")
        # a new page for each person; the contents and the bookmarks give the name alone
        name = tex_md(h.group(2).strip(), s)
        rest = md[h.end():]
        k = re.search(r"(?m)^## ", rest)
        if not k: sys.exit(f"{s}: no «## » heading in the gist")
        lead = rest[:k.start()]
        if "PICTUREBLOCK" not in lead: PICS.append(placeholder_tex()); lead = f"\n\nPICTUREBLOCK{len(PICS) - 1}END\n\n" + lead
        rest = with_box(lead + "\n\nINFOBOXHERE\n\n" + rest[k.start():], s, h.group(2).strip(), "gist", a)
        # (put_pictures on the part before the title too: keep_with_next's placeholder stands before a title with its pictures)
        md = put_pictures(md[:h.start()]) + f"\\clearpage\n\n\\section[{name}]{{{tex_md(h.group(0)[2:].strip(), s)}}}\n" + put_pictures(tex_md(rest, s))
        body.append(md)
    stop_if_faults()
    cover = (COVER.replace("SUBTITLE", "La skizaj biografioj").replace("TITLE", TITLE_MAIN).replace("PROJECT", PROJECT).replace("COUNT", f"{len(stems)} personoj")
             .replace("COMPILER", a.compiler).replace("VERSION", a.version))
    md = "```{=latex}\n" + cover + "\\tableofcontents\n```\n\n" + "\n\n".join(body) + "\n\n```{=latex}\n" + colophon() + "\n```\n"
    out = a.out or os.path.join(OUTDIR, f"prosopografio-v{a.version}-skizaj-biografioj.pdf")
    compile_pdf(md, f"{SHORT_IT} · la skizaj biografioj · versio {a.version} · kompilis: {a.compiler}", out, a.replace, FOOTER.replace("VERSION", a.version))
    print("in order:", " ".join(stems))


def episode_refs_to_sections(stem, tag, body):
    """THE EPISODE IDS AS THE BIO'S OWN SECTIONS (2026-12-17 22:3x; the editor, of Evstifejev's «… staras en siaj periodoj (E122,
    E126, …)»: found the episode numbers valid as references to the CSV files but meaningless to a reader of the
    biography alone, and asked for a tool to turn them regularly into references to the sections of the biography). Each run of ids («E142 kaj E202», «(E107, E120,
    E122)») becomes the period sections that tell those episodes, «§ 6 kaj 8»: the period section (a year span in its heading)
    that both cites one of the episode's L-lines (from the S3 returns) and holds its first year; else the narrowest one holding
    its year; else those citing its lines. Measured on 0.3: 114 ids in four bios (Lorenz, Evstifejev, Kotzin, Gernet), every one
    mapped to one section. An id that maps nowhere stays as written, and is named on the terminal."""
    rp = os.path.join(SMELT, stem, f"S4-RETURN-{tag}.md")
    if not re.search(r"\bE\d{3,4}\b", body) or not os.path.exists(rp): return body
    t = open(rp, encoding="utf-8").read()
    p1 = re.search(r"\n## 1\..*?(?=\n## 2\.|\Z)", t, re.S)
    if not p1: return body
    per = []; k_ = 0
    # the number a section bears in the biography, not in the writer's return: its place among the sections, the end matter out
    # (2026-12-24: the sections are numbered anew once «Nomoj» has left them)
    import smelt_parts
    now = [int(x) for x in re.findall(r"(?m)^#### (\d+)\. ", body)]
    for m in re.finditer(r"\n### (\d+)\. ([^\n]*)\n(.*?)(?=\n### |\Z)", p1.group(0), re.S):
        if smelt_parts.is_end(m.group(2)): continue
        k_ += 1; no = now[k_ - 1] if k_ <= len(now) else int(m.group(1))
        yrs = [int(y) for y in re.findall(r"\b(1[89]\d\d|20[0-2]\d)\b", m.group(2))]
        if yrs: per.append((no, (min(yrs), max(yrs)), m.group(3)))
    eps = {}
    for f in sorted(glob.glob(os.path.join(SMELT, stem, "S3-RETURN-*.md"))):
        for line in open(f, encoding="utf-8"):
            m = re.match(r"(?:- )?\**(E\d{3,4})\**: ([^·]*)·\s*([^·]*)·(.*)", line)
            if m and m.group(1) not in eps:
                y = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", m.group(3))
                eps[m.group(1)] = (int(y.group(1)) if y else None, set(re.findall(r"\bL\d+\b", m.group(4))))
    def secs(e):
        if e not in eps: return None
        y, ls = eps[e]
        lhit = [x for x in per if ls & set(re.findall(r"\bL\d+\b", x[2])) and not re.search(rf"\b{e}\b", x[2])]
        yhit = [x for x in per if y and x[1][0] <= y <= x[1][1]]
        both = [x for x in lhit if x in yhit]
        if both or yhit: return [sorted(both or yhit, key=lambda x: x[1][1] - x[1][0])[0][0]]
        return [x[0] for x in lhit] or None
    def run(m):
        ids = re.findall(r"E\d{3,4}", m.group(0)); out = []
        for e in ids:
            s = secs(e)
            if s is None: print(f"  {stem}: {e} maps to no section of the bio; left as written", file=sys.stderr); return m.group(0)
            out += [n for n in s if n not in out]
        out.sort()
        return "§ " + (", ".join(map(str, out[:-1])) + " kaj " + str(out[-1]) if len(out) > 1 else str(out[0]))
    return re.sub(r"\bE\d{3,4}(?:(?:, | kaj | aŭ )E\d{3,4})*\b", run, body)


def bio_md(stem, tag):
    p = os.path.join(SMELT, stem, f"S4-LABELLED-{tag}.md")
    if not os.path.exists(p): sys.exit(f"{stem}: no {os.path.relpath(p, G)}")
    t = open(p, encoding="utf-8").read()
    m = re.search(r"(?m)^# La biografio de (.+)$", t)
    # (2026-12-07, release 0.2: Dervaux's writer headed part 1 «## 1. La biografio de Maurice Dervaux»; both accepted)
    p1 = re.search(r"(?m)^## 1\. La (?:resumo kaj la biografio|biografio de .+)\s*$", t)
    p2 = re.search(r"(?m)^## 2\. ", t)
    if not m and p1:
        # (2026-12-17, release 0.3: seven writers of round 3 gave no «# La biografio de …»: Thisell's «# Hilda Thisell, naskita
        # Cederblad (1870–1939)», six none at all; the name then comes from the gist view or smelt/TITOLOJ.tsv, below)
        m = (next((x for x in re.finditer(r"(?m)^# (?!Raporto)(.+)$", t) if x.start() < p1.start()), None)
             or re.search(r"(?m)^()(?=## 1\. )", t))
    if not (m and p1 and p2 and m.start() <= p1.start() < p2.start()): sys.exit(f"{stem}: the title, «## 1.» or «## 2.» not found in order")
    name = re.sub(r"\s*\((?:smelt )?S4, [^)]*\).*$", "", m.group(1)).strip()
    # THE NAME FROM THE GIST'S TITLE (2026-12-07 22:1x; the editor): the writers head
    # their returns as they please, a harvest label (Lojko's «(Vilna; La Esperantisto 1890–95; † 23 Jun 1905), smelt S4, …»), a
    # bare surname in capitals (BLANC, BENOIT, SAQUET, «ASADA (Eiĵi), 1865–1914»), the tag inside a bracket (Zabilon d'Her); the
    # gist view's title, made by smelt-portraits.py from smelt/TITOLOJ.tsv or the gist, is the name the gists print
    gv = os.path.join(SMELT, stem, f"S4-GIST-VIEW-{tag}.md")
    if os.path.exists(gv):
        mg = re.search(r"(?m)^# La skiza biografio de (.+)$", open(gv, encoding="utf-8").read())
        if mg: name = mg.group(1).strip()
    tp = os.path.join(SMELT, "TITOLOJ.tsv")   # the ruled full name first (2026-12-07: the editor ruled that a person’s canonical name is the full name)
    if os.path.exists(tp):
        name = next((r[1] for r in (l.split("\t") for l in open(tp, encoding="utf-8").read().split("\n")[1:] if l.strip())
                     if r[0] == stem), name)
    if not name: sys.exit(f"{stem}: no name (no «# La biografio de …», no gist view's title, no smelt/TITOLOJ.tsv row)")
    pre =inner_titles(notes_out(t[m.end():p1.start()]))
    # the writers' notes of the working files they read («Legitaj: S3-RETURN-2026-11-09s.md, …», Miletz's), which mean nothing to
    # a reader (the editor, 2026-11-11): every line naming one of our files, out
    WORKFILE = re.compile(r"\b[A-Z][A-Z0-9-]*-\d{4}-\d\d-\d\d\w*(?:-[\w-]+)?\.(?:md|tsv)\b")
    pre = "\n".join(l for l in pre.split("\n") if not WORKFILE.search(l))
    pre = re.sub(r"(?m)^# La biografio de .*\n", "", pre)   # a second title line (Brzostowski's)
    body = inner_titles(notes_out(t[p1.end():p2.start()]))   # the captions in the periods too (2026-12-08: only the summary's were set)
    body = "\n".join(l for l in body.split("\n") if not WORKFILE.search(l))
    g_ = BL.gap(t)   # THE NUMBERING'S GATE (2026-12-24): no biography goes out whose sections skip a number or whose contents differ
    if g_: sys.exit(f"refusing, {stem}: {g_} (tools/bio_layout.py renumber {tag} {stem} --write)")
    body = episode_refs_to_sections(stem, tag, body)
    body, n_ptr, left_ptr = BL.pointers(body)   # «la periodo 1859–1906» → «§ 1» (the editor, 2026-12-24)
    # the key of the signs stands in every page's footer, so not at the head too (the editor, 2026-12-24)
    KEYLINE = re.compile(r"(?m)^[*_]?=:? kalkulite · ∴:? konkludite · [^\n]*(?:\n|\Z)")
    pre, body = KEYLINE.sub("", pre), KEYLINE.sub("", body)
    sig_ = BL.sigla_of(t); bib = False; ls_ = []
    for l in BL.apart(body.split("\n")):
        # the bibliography keeps its titles' translations in square brackets; everywhere else a gloss stands in double quotes
        if re.match(r"#+ ", l): bib = bool(re.match(r"#+ (?:\d+\. )?(?:Referencoj|Verkoj laŭ la fontoj|Literaturo pri)", l))
        ls_.append(l if bib or l.startswith("#") or l.lstrip().startswith("- [") else BL.italics(BL.glosses(BL.lost_letters(l, sig_), sig_)))
    body = BL.no_catalogue("\n".join(ls_))
    lines = []
    for l in body.split("\n"):
        h = re.match(r"^(#+) (.*)$", l)
        if h:
            n = len(h.group(1))
            if n == 1: l = f"*{h.group(2).strip()}*"   # a writer's own subtitle (Dervaux's), set as a line, not a heading
            elif n == 2: l = "# " + h.group(2)            # «## Referencoj»
            else: l = "#" * (n - 2) + " " + h.group(2)    # ### → #, #### → ##
        lines.append(l)
    # the references' key, from «Kiel legi» to the first entry, in small type (the editor, 2026-11-11
    #)
    k = next((i for i, l in enumerate(lines) if l.startswith("Kiel legi la ŝlosilojn")), None)
    if k is not None:
        e = next((i for i in range(k + 1, len(lines)) if lines[i].startswith("- **") or lines[i].startswith("#")), len(lines))
        PICS.append("\\begingroup\\footnotesize"); a_ = len(PICS) - 1
        PICS.append("\\par\\endgroup"); b_ = len(PICS) - 1
        lines = lines[:k] + [f"PICTUREBLOCK{a_}END", ""] + lines[k:e] + ["", f"PICTUREBLOCK{b_}END", ""] + lines[e:]
    pre = pictures(pre, os.path.dirname(p), stem)
    if "PICTUREBLOCK" not in pre: PICS.append(placeholder_tex()); pre = f"PICTUREBLOCK{len(PICS) - 1}END\n\n" + pre
    # the other photos, at the end of part 1 (2026-12-07, the editor: in the full biographies the secondary photos belong at the end): placed as the head's are
    return name, pre + "\n\nINFOBOXHERE\n\n" + pictures("\n".join(lines), os.path.dirname(p), stem)


def with_box(md, stem, name, kind, a):
    """the information box where INFOBOXHERE stands, and the colophon at the end"""
    # (--no-box, 2026-12-17 22:1x: Georgo Davidov's biography, smelted under the card's «davidov», Jonko's, on the freeze before
    # the namesakes were parted; the editor publishes it apart: no card box for it)
    if getattr(a, "no_box", False): return md.replace("INFOBOXHERE", "", 1)
    PICS.append(infobox(stem, name, kind, a.version, a.compiler))
    return md.replace("INFOBOXHERE", f"PICTUREBLOCK{len(PICS) - 1}END", 1)


STYLES = " · m.s. / n.s. laŭ la malnova (juliana) / nova stilo"   # in the footer's key where the biography uses them (43 of 163)


def bio(a):
    stems = sorted(f.split(os.sep)[-2] for f in glob.glob(os.path.join(SMELT, "*", f"S4-LABELLED-{a.tag}.md"))) if a.all else a.stems
    stems = [s for s in stems if s not in a.skip and not (a.all and s in outside_series())]
    # a person outside the series (smelt/EKSTER-LA-KARTO.tsv) is built only by name, alone, without a box, into a folder apart
    if any(s in outside_series() for s in stems):
        if len(stems) > 1: sys.exit("a person outside the series is built alone: " + ", ".join(s for s in stems if s in outside_series()))
        a.no_box = True; a.outdir = a.outdir or os.path.join(OUTDIR, "ekster-la-karto"); os.makedirs(a.outdir, exist_ok=True)
    if not stems: sys.exit("no person named (STEM ... or --all)")
    # THE NAMESAKES' GATE (2026-12-08; the editor, of Georgi Atanasov's «Neniuj samnomuloj en la fakt-eltirado.»: that statement was plainly wrong, since Sterio Atanasov is a textbook namesake, the editor said this kind of namesake error must not be allowed to recur): no
    # biography goes out saying it has no namesakes while its surname has other profiles, unless checked by hand
    # (smelt/SAMNOMULOJ-KONTROLITAJ.tsv); all refusals listed before anything is built (tools/smelt_samesurname.py)
    import smelt_samesurname as SS
    bad = [r for r in (SS.refuse_reason(s, open(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"), encoding="utf-8").read())
                       for s in stems if os.path.exists(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"))) if r]
    if bad: sys.exit("refusing, the namesakes unchecked:\n  " + "\n  ".join(bad))
    # THE NAME GUARD (2026-12-18; the QUEUE of 2026-12-17: Georgo Davidov's biography smelted under the card's «davidov», Jonko's;
    # the entry asked for a check that prevents the same fault from happening again): no biography goes out whose own name is not the card's person, by forenames
    # (tools/smelt_name_guard.py); another spelling of one person is signed in smelt/NOMOJ-KONTROLITAJ.tsv. --no-box builds
    # (a biography outside the card) are not held to it
    if not getattr(a, "no_box", False):
        wrong = [r for r in (NG.refuse_reason(s, a.tag, card_row(s)) for s in stems) if r]
        if wrong: sys.exit("refusing, the biography's person is not the card's:\n  " + "\n  ".join(wrong))
    # THE LINKS' GATE (2026-12-17 22:5x; the editor: asked for general checks of the biographies to prevent missing
    # links of this kind): no biography goes out with a reference's place line («  - **1904#51**») without its link, unless the editor lets
    # it past with --links-deferred "his words"; all such bios listed before anything is built (tools/smelt_links_check.py)
    import smelt_links_check as LC
    nolink = [(s, len(m)) for s in stems if os.path.exists(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"))
              for m in [LC.missing(open(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"), encoding="utf-8").read())] if m]
    # NO RELEASE 1.0 WITH A REFERENCE LEFT WITHOUT ITS LINK (the editor, 2026-12-24, in paraphrase): from 1.0 on no words let it past
    if nolink and re.match(r"[1-9]", str(a.version)): sys.exit(f"refusing version {a.version}: {sum(n for _, n in nolink)} reference lines without a link in {len(nolink)} biographies; from 1.0 on every one must have its link (the smelt runbook, the rebuild)")
    if nolink and not a.links_deferred:
        sys.exit(f"refusing, {sum(n for _, n in nolink)} reference lines without a link in {len(nolink)} biographies "
                 f"(tools/smelt_links_check.py {a.tag} for the list; --links-deferred \"the editor's words\" to build all the same):\n  "
                 + ", ".join(f"{s} {n}" for s, n in nolink))
    if nolink: print(f"links deferred ({a.links_deferred}): {sum(n for _, n in nolink)} lines without a link in {len(nolink)} biographies", file=sys.stderr)
    # THE ENGLISH GATE (2026-12-17 23:0x, the editor): no biography goes out with
    # English metalanguage in its «Literaturo pri» (smelt_links_check.english_left); no words let it past: the register is mended
    en = [(s, x) for s in stems if os.path.exists(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"))
          for x in LC.english_left(open(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"), encoding="utf-8").read())]
    if en: sys.exit("refusing, English metalanguage in «Literaturo pri» (mend profiles/WORKS-REGISTER.tsv or tools/works-bibliography.py's EN_EO):\n  "
                    + "\n  ".join(f"{s}: {', '.join(w)}: {l[:140]}" for s, (l, w) in en))
    # THE CAPTIONS' GATE (2026-12-24; the editor, of Lorenz): smelt/PORTRETOJ.tsv is mended,
    # then tools/smelt-portraits.py repicture; no words let it past
    captions_gate(stems, a.tag, "S4-LABELLED")
    # THE HEADWORD GATE (2026-12-21 10:3x; the editor, of «orsteinn-orsteinsson» for «Þorsteinn Þorsteinsson»: ruled that headwords
    # must never be distorted in this way): no biography goes out with a Wikipedia reference still under the saved copy's key
    # where the article's true title is known (tools/wikip-heads.py --check; written over by tools/wikip-heads.py --write)
    _sw = importlib.util.spec_from_file_location("wikip_heads", os.path.join(HERE, "wikip-heads.py"))
    WH = importlib.util.module_from_spec(_sw); _sw.loader.exec_module(WH)
    dist = [(s, b) for s in stems if os.path.exists(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"))
            for b in [WH.check(open(os.path.join(SMELT, s, f"S4-LABELLED-{a.tag}.md"), encoding="utf-8").read())] if b]
    if dist: sys.exit("refusing, Wikipedia headwords distorted (run tools/wikip-heads.py TAG --write):\n  "
                      + "\n  ".join(f"{s}: {len(b)}, e.g. {b[0]}" for s, b in dist))
    built = []
    for s in stems:
        name, md = bio_md(s, a.tag)
        # A DEFERRED LINK IS SHOWN (2026-12-17 22:5x; the editor, asked what words to record for letting the unlinked lines
        # through until his links pass: «[ligilo provizota]»): each such place line prints «[ligilo provizota]» where its link goes
        if a.links_deferred: md = LC.mark_deferred(md)
        md = BL.legend(BL.fold_places(BL.entries(md))); sig = BL.sigla_of(md)
        # THE LAST GATE: NO ENGLISH OF OURS IN PRINT (the editor, 2026-12-24, of Jossinet's entry: objected strongly to
        # English in the printed entry and required an automatic check to prevent it): the whole biography as it is about to be set, every line; nothing lets it past but a mended source
        en_ = BL.english(md)
        if en_: sys.exit(f"refusing, {s}: English in {len(en_)} lines about to be printed (tools/bio_layout.py english TAG lists them for all):\n  " + "\n  ".join(f"{', '.join(w)}: {l[:170]}" for l, w in en_[:12]))
        doc = ("```{=latex}\n\\begin{center}{\\LARGE\\bfseries " + tex_text("La biografio de " + name, s) + "\\par}\\vspace{0.3cm}"
               + f"{{\\small {TITLE_IT}\\par versio {a.version} · kompilis {a.compiler} · Melburno 2026\\par "
               + "Permesilo: \\href{https://creativecommons.org/licenses/by-sa/4.0/deed.eo}{CC BY-SA 4.0}, krom citaĵoj kaj bildoj el aliaj fontoj\\par}"
               + "\\end{center}\n```\n\n" + put_pictures(BL.tex_marks(BL.mark_sources(tex_md(with_box(md, s, name, "bio", a), s), sig)))
               + "\n\n```{=latex}\n" + colophon() + "\n```\n")
        stop_if_faults()
        built.append((s, name, doc))
    for s, name, doc in built:
        out = os.path.join(a.outdir or OUTDIR, f"prosopografio-v{a.version}-biografio-{a.file_stem or s}.pdf")
        compile_pdf(doc, tex_text(f"La biografio de {name} · {SHORT_IT}, versio {a.version}", s), out, a.replace,
                    FOOTER.replace("VERSION", a.version) + "\\\\ " + tex_text(BL.SIGN_KEY + (STYLES if re.search(r"\b[mn]\.s\.", doc) else ""), s))   # the signs' key on every page (the editor)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gists"); g.add_argument("tag"); g.add_argument("--out")
    b = sub.add_parser("bio"); b.add_argument("tag"); b.add_argument("stems", nargs="*"); b.add_argument("--all", action="store_true"); b.add_argument("--outdir"); b.add_argument("--no-box", action="store_true"); b.add_argument("--file-stem"); b.add_argument("--links-deferred", default="")
    for p in (g, b):
        p.add_argument("--version", required=True); p.add_argument("--compiler", default="Nick Nicholas"); p.add_argument("--replace", action="store_true")
        # a person smelted but not for this release (the editor, 2026-11-11
        #)
        p.add_argument("--skip", nargs="*", default=[], metavar="STEM")
    a = ap.parse_args()
    gists(a) if a.cmd == "gists" else bio(a)


if __name__ == "__main__":
    main()
