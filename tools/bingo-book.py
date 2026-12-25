#!/usr/bin/env python3
"""The bingo card's visual form bound into one PDF (the editor, 2026-11-06; the preface).

    bingo-book.py --preface FILE.md --out FILE.pdf --version V --cover IMAGE [--compiler NAME] [--aligned LINE] [--appendix FILE.md [--appendix-size PT]] [--replace]

The book, in order: the front cover (the editor, 2026-11-07: its wording his, the caricature on it); the preface up to its «## Kreditoj» heading; the Lingva Komitato's photograph of 1907 (visual/lk-1907.jpg, by tools/bingo-lk1907.py, 2026-12-08), when it is there; the key; the album's plates in page order; the pages of the people outside the album; the counts; the appendix, when given (since 2026-12-11: the LK ledger, 9 pt, portrait); the credits.
Reads bingo-card/visual/ (key.png, plate-NN.jpg, rest-NN.jpg, as tools/bingo-visual.py left them) and FILE.md (the English summary, a <details> block, and the caricature, a <div class="genizo-karikaturo"> block, both for the site, are left out).
The text is set in Crimson Pro; Cyrillic runs, which it lacks, in EB Garamond (2026-12-01).
Needs pandoc and xelatex. Writes FILE.pdf, refused if it exists unless --replace. No network.
"""
import argparse, glob, os, re, shutil, subprocess, sys, tempfile

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter

HERE = os.path.dirname(os.path.abspath(__file__))
VISUAL = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza", "bingo-card", "visual")
WIDTH = 595.0   # points: the width of an A4 page, every picture page set to it
FONTDIR = os.path.join(VISUAL, "..", "..", "sources", "web-2026-11-07-fonts", "Crimson-Pro")   # the editor, 2026-11-07; OFL, Google Fonts
# Crimson Pro has no Cyrillic: Cyrillic runs are set in EB Garamond, the same Garamond look (the editor, 2026-12-01: Postnikov's
# Cyrillic name in the preface the editor reported that Postnikov’s Cyrillic name had not appeared correctly in the preface); OFL, Google Fonts. Digits never go to it (the EB Garamond digit gotcha).
CYRDIR = os.path.join(VISUAL, "..", "..", "sources", "web-2026-11-07-fonts", "EB-Garamond")
CYR = re.compile(r"[Ѐ-ӿ]+(?:[  \-]+[Ѐ-ӿ]+)*")


TEMPLATE = r"""\documentclass[12pt,a4paper]{article}
\usepackage{fontspec}
\setmainfont{Regular.ttf}[Path=FONTDIR/,BoldFont=Bold.ttf,ItalicFont=Italic.ttf,BoldItalicFont=BoldItalic.ttf]
\newfontfamily\cyrfont{Regular.ttf}[Path=CYRDIR/,BoldFont=Bold.ttf,ItalicFont=Italic.ttf,BoldItalicFont=BoldItalic.ttf,Scale=MatchLowercase]
\newcommand{\cyr}[1]{{\cyrfont #1}}
% the appendix's needs (2026-12-11, the LK ledger, Ezri's table): pandoc's long tables; the cause icons in Symbola 8.0 (2015, from
% before its licence was narrowed), the red circle coloured, since in one colour it is the black one; the Japanese name in Hiragino Mincho
\usepackage{longtable,booktabs,array,calc}\usepackage{xcolor}
\newfontfamily\symfont{Symbola}\newcommand{\sym}[1]{{\symfont #1}}
\newfontfamily\cjkfont{Hiragino Mincho ProN}\newcommand{\cjk}[1]{{\cjkfont #1}}
\usepackage[margin=2.4cm]{geometry}
\usepackage[colorlinks,urlcolor=blue,linkcolor=blue]{hyperref}\urlstyle{same}
\usepackage{fancyhdr}\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0.3pt}\lhead{\small HEADER}\cfoot{\small\thepage}
\providecommand{\tightlist}{\setlength{\itemsep}{2pt}\setlength{\parskip}{0pt}}
\setcounter{secnumdepth}{-1}
\setlength{\parindent}{0pt}\setlength{\parskip}{6pt}
\raggedright\hyphenpenalty=10000\exhyphenpenalty=10000\tolerance=9999   % no word or link broken at a line's end: the engine has no Esperanto patterns
\begin{document}
\setcounter{page}{STARTPAGE}
SIZE
$body$
\end{document}
"""


COVER = r"""\documentclass[12pt,a4paper]{article}
\usepackage{fontspec}
\setmainfont{Regular.ttf}[Path=FONTDIR/,BoldFont=Bold.ttf,ItalicFont=Italic.ttf,BoldItalicFont=BoldItalic.ttf]
\usepackage[margin=2.4cm]{geometry}
\usepackage{graphicx}
\usepackage[colorlinks,urlcolor=blue,linkcolor=blue]{hyperref}\urlstyle{same}
\pagestyle{empty}\setlength{\parindent}{0pt}
\begin{document}
\begin{center}
\vspace*{0.2cm}
{\huge\bfseries La bingo-karto de la eminentaj esperantistoj\par}
\vspace{0.5cm}
{\LARGE\bfseries Kiu restis, kiu foriris post la Ido-skismo\par}
\vspace{0.9cm}
\includegraphics[width=\textwidth,height=0.5\textheight,keepaspectratio]{IMAGE}
\vspace{0.9cm}

{\large Kompilis COMPILER\par
Melburno 2026\par
versio VERSION\par
ALIGNED}
\vspace{0.9cm}
Permesilo: \href{https://creativecommons.org/licenses/by-sa/4.0/deed.eo}{CC BY-SA 4.0}, krom citaĵoj kaj bildoj el aliaj fontoj (vidu la Kreditojn)\par
\vspace{0.4cm}
Projekto: La Genizo de Esperanto. \url{https://genizo.opoudjis.net}\par
\end{center}
\end{document}
"""


def cover_pdf(image, version, compiler, out, tmp, aligned=""):
    """aligned: a line under the version (the editor, 2026-11-10 22:4x: the card), or none."""
    src = os.path.join(tmp, "cover.tex")
    open(src, "w", encoding="utf-8").write(COVER.replace("FONTDIR", os.path.abspath(FONTDIR)).replace("IMAGE", os.path.abspath(image)).replace("COMPILER", compiler).replace("VERSION", version).replace("ALIGNED", (aligned + r"\par") if aligned else ""))
    subprocess.run(["/Library/TeX/texbin/xelatex", "-interaction=batchmode", "-output-directory", tmp, src], check=True, cwd=tmp, capture_output=True)
    shutil.move(os.path.join(tmp, "cover.pdf"), out)


# the LK ledger's cause icons (2026-12-11); Ⓚ and Ⓐ, which Crimson Pro lacks too (2026-12-22, the foreword on Boulet: Ⓚ printed as an empty box)
SYM = re.compile("[⚫❓⭕⭘\U0001f534ⓀⒶ]")
CJK = re.compile("[぀-ヿ一-鿿]+")         # Japanese and Chinese runs (Asada's name, 2026-12-11)


def text_pdf(md, title, out, tmp, start, size=None):
    """start: the book's page number of the text's first page (the cover is page 1, unnumbered), so that every printed number is the PDF page.
    size: a smaller type for this text alone, in points (the appendix, 2026-12-11: 9 pt, its cells padded 2 pt a side, not 6: at 3 pt a
    full date, 41.6 pt at 9 pt, overflowed a tenth of the line by up to 1.7 pt; measured by proof, Miles)."""
    md = CYR.sub(lambda m: "`\\cyr{%s}`{=latex}" % m.group(0), md)   # each Cyrillic run to the Cyrillic font
    # the red icons in red, as the site's emoji show them: 🔴 and ⭕ (in Symbola, one colour, ⭕ is the same black ring as ⭘,
    # «eksiĝis» against «konsiderata eksiĝinta»; the editor 2026-12-11 13:0x)
    # ❓ set as a light grey ●, as the ribbons draw it (the editor 2026-12-11 16:0x: found the question mark unsuitable
    # as a symbol on the ribbons and suggested a filled grey circle)
    md = SYM.sub(lambda m: "`\\textcolor[gray]{0.67}{\\sym{●}}`{=latex}" if m.group(0) == "❓" else
                 "`%s{\\sym{%s}}`{=latex}" % ("\\textcolor{red}" if m.group(0) in ("\U0001f534", "⭕") else "", m.group(0)), md)
    md = CJK.sub(lambda m: "`\\cjk{%s}`{=latex}" % m.group(0), md)
    src = os.path.join(tmp, title + ".md"); open(src, "w", encoding="utf-8").write(md)
    sz = (r"\fontsize{%g}{%g}\selectfont\setlength{\tabcolsep}{2pt}" % (size, round(size * 1.2, 1))) if size else ""
    tpl = os.path.join(tmp, "book.tex"); open(tpl, "w", encoding="utf-8").write(TEMPLATE.replace("HEADER", HEAD[0]).replace("FONTDIR", os.path.abspath(FONTDIR)).replace("CYRDIR", os.path.abspath(CYRDIR)).replace("STARTPAGE", str(start)).replace("SIZE", sz))
    subprocess.run(["/opt/homebrew/bin/pandoc", src, "-f", "markdown-smart", "-o", out, "--pdf-engine=/Library/TeX/texbin/xelatex", "--template", tpl], check=True, cwd=tmp, capture_output=True)


HEAD = [""]   # the running header (the editor, 2026-11-06)


CANVAS = [0, 0]   # (width, height) of every picture page's picture area: the widest picture and the tallest Schuck plate (set in main)


def picture_pdf(path, out, num):
    """One picture page: the picture top-aligned and centred on a white area of the one CANVAS size, never scaled, so that every
    picture page is the same size and a printer scales them all alike (the editor, 2026-11-10; a page wider than tall was turned by the printer); the header above, the page
    number (num, the PDF page) below."""
    src = Image.open(path).convert("RGB")
    cw, ch = max(CANVAS[0], src.width), max(CANVAS[1], src.height)
    bar = max(44, cw // 28)   # the header above the picture, and the footer below it, nothing drawn over the picture
    im = Image.new("RGB", (cw, bar + ch + bar), (255, 255, 255))
    edge = sorted(src.getpixel((x, src.height - 1)) for x in range(0, src.width, 5))
    bg = edge[len(edge) // 2]   # the picture's own background, the median of its bottom row (the people pages are cream, not white)
    im.paste(Image.new("RGB", (cw, ch), bg), (0, bar))
    im.paste(src, ((cw - src.width) // 2, bar))
    font = ImageFont.truetype(os.path.join(FONTDIR, "Regular.ttf"), bar // 2)
    d = ImageDraw.Draw(im)
    d.text((cw // 30, bar // 2), HEAD[0], font=font, fill=(40, 40, 40), anchor="lm")
    d.text((cw // 2, bar + ch + bar // 2), str(num), font=font, fill=(40, 40, 40), anchor="mm")
    im.save(out, "PDF", resolution=im.width / (WIDTH / 72), quality=90)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preface", required=True); ap.add_argument("--out", required=True); ap.add_argument("--replace", action="store_true"); ap.add_argument("--version", required=True); ap.add_argument("--cover", required=True); ap.add_argument("--compiler", default="Nick Nicholas"); ap.add_argument("--aligned", default="", help="a line under the cover's version, e.g. the prosopography version the card is aligned with")
    ap.add_argument("--appendix", default=None, help="a markdown appendix (its level-1 heading the bookmark), bound after the counts and before the credits")
    ap.add_argument("--appendix-size", type=float, default=9, help="the appendix's type size in points (default 9)")
    a = ap.parse_args()
    if os.path.exists(a.out) and not a.replace: sys.exit(f"{a.out} exists")
    md = open(a.preface, encoding="utf-8").read()
    md = re.sub(r"(?s)<details.*?</details>\s*", "", md)
    md = re.sub(r'(?s)<div class="genizo-karikaturo".*?</div>\s*', "", md)
    HEAD[0] = f"La bingo-karto de la Genizo · versio {a.version} · kompilis: {a.compiler}"
    # THE PREFACE'S VERSION SENTENCE FROM THE BUILD (the editor, 2026-12-08: he asked that the version sentence be updated automatically by the build, and said the release would go live as 1.1.0): «Ĉi tiu versio, X, estas akordigita kun la versio Y de la prosopografio» takes --version as X and the
    # last «versio N» of --aligned as Y, in the PDF only (the preface file is left as it is); refused if the sentence is gone
    ay = re.findall(r"versio (\d+(?:\.\d+)+)", a.aligned)
    vs = re.compile(r"Ĉi tiu versio, \d+(?:\.\d+)+, estas akordigita kun la versio \d+(?:\.\d+)+ de la prosopografio")
    if len(vs.findall(md)) != 1: sys.exit("refusing: the preface's sentence «Ĉi tiu versio, X, estas akordigita kun la versio Y de la prosopografio» is not there once")
    if ay: md = vs.sub(f"Ĉi tiu versio, {a.version}, estas akordigita kun la versio {ay[-1]} de la prosopografio", md)
    head, sep, credits = md.partition("## Kreditoj")
    if not sep: sys.exit("no «## Kreditoj» heading in the preface")
    plates = sorted(glob.glob(os.path.join(VISUAL, "plate-*.jpg")))
    rest = sorted(glob.glob(os.path.join(VISUAL, "rest-*.jpg")))
    counts = sorted(glob.glob(os.path.join(VISUAL, "nombroj-*.jpg")))
    sizes = [Image.open(f).size for f in plates]
    CANVAS[:] = [max(s[0] for s in sizes), max(s[1] for s in sizes)]
    w = PdfWriter()
    with tempfile.TemporaryDirectory() as tmp:
        def add(path, mark=None):
            start = len(w.pages)
            for p in PdfReader(path).pages: w.add_page(p)
            if mark: w.add_outline_item(mark, start)
        cv = os.path.join(tmp, "kovrilo.pdf"); cover_pdf(a.cover, a.version, a.compiler, cv, tmp, a.aligned); add(cv, "Kovrilo")
        one = os.path.join(tmp, "antauparolo.pdf"); text_pdf(head, "Antaŭparolo", one, tmp, len(w.pages) + 1); add(one, "Antaŭparolo")
        # the Lingva Komitato's photograph of 1907 on a page of its own after the preface (the editor, 2026-12-08: he ruled that the page goes after the introduction, the editor asked for it to go on a page of its own, placed after the introduction), as tools/bingo-lk1907.py made it, when it is there
        lk = os.path.join(VISUAL, "lk-1907.jpg")
        if os.path.exists(lk):
            n = os.path.join(tmp, "lk1907.pdf"); picture_pdf(lk, n, len(w.pages) + 1); add(n, "La Lingva Komitato en 1907")
        k = os.path.join(tmp, "key.pdf"); picture_pdf(os.path.join(VISUAL, "key.png"), k, len(w.pages) + 1); add(k, "La ŝlosilo")
        for i, f in enumerate(plates):
            n = os.path.join(tmp, f"p{i}.pdf"); picture_pdf(f, n, len(w.pages) + 1); add(n, "La albumo de Schuck" if i == 0 else None)
        for i, f in enumerate(rest):
            n = os.path.join(tmp, f"r{i}.pdf"); picture_pdf(f, n, len(w.pages) + 1); add(n, "Ekster la albumo" if i == 0 else None)
        for i, f in enumerate(counts):
            n = os.path.join(tmp, f"n{i}.pdf"); picture_pdf(f, n, len(w.pages) + 1); add(n, "Nombroj" if i == 0 else None)
        # the appendix after the counts, before the credits (the editor, 2026-12-11, by Ezri's note of 12:3x: the LK ledger,
        # tools/lk-ledger.py resumo --karto; asked for the pages to be upright rather than landscape, where that can be done), in a smaller type
        if a.appendix:
            amd = open(a.appendix, encoding="utf-8").read()
            amd = re.sub(r"(?s)<!--.*?-->\s*", "", amd)
            h = re.search(r"(?m)^# (.+)$", amd)
            ap_ = os.path.join(tmp, "aldono.pdf"); text_pdf(amd, "Aldono", ap_, tmp, len(w.pages) + 1, a.appendix_size)
            add(ap_, h.group(1).strip() if h else "Aldono")
        c = os.path.join(tmp, "kreditoj.pdf"); text_pdf(sep + credits, "Kreditoj", c, tmp, len(w.pages) + 1); add(c, "Kreditoj")
        w.add_metadata({"/Title": "La bingo-karto de la eminentaj esperantistoj: kiu restis, kiu foriris post la Ido-skismo", "/Author": a.compiler})
        with open(a.out, "wb") as f: w.write(f)
    print(a.out, len(w.pages), "pages,", os.path.getsize(a.out) // 1024 // 1024, "MB:", len(plates), "plates,", len(rest), "other pages")


if __name__ == "__main__":
    main()
