#!/usr/bin/env python3
r"""ocr-ruled-reread — re-read single pages the editor has RULED on (G1 review), as the ruling says.

    tools/ocr-ruled-reread.py RULINGS.tsv [--root sources/ocr-rendersearch] [--dry-run]

RULINGS.tsv, one page per line, tab-separated:
    corpus   page   pdf   lang   [rotate=<deg clockwise>] [crop=<x0>,<y0>,<x1>,<y1> as fractions of the page] [only]
             [parts=<x0>,<y0>,<x1>,<y1>/<x0>,<y0>,<x1>,<y1>/… as fractions of the page AS TURNED]

PARTS (2026-11-14, the editor's ruling; cupel24a's ruled look, `sources/cupel-batch-24a/rotation/ruled-look/LOOK.md`):
the reading is chosen by its count of recognised words, and a reading that runs two columns (or the two pages of
a spread) together, line by line, counts as well as one that keeps them apart: four of cupel24a's seven ruled pages
came out so. `parts=` cuts the page, after the crop and the turn, into boxes read in the order given (a heading
across the page, the left column, the right column, a footnote) and joins their readings with a blank line; each
mode reads every box, and the mode is chosen on the joined count as before.

The G1 review (2026-09-26) put every page whose text had gone missing in front of the editor. Where
the ruling was «re-ocr», the ordinary pipeline had already read that page and failed, so this tool
does NOT repeat the ordinary recipe. It:

  1. renders the page at 400 ppi, so a page with no picture in it is not read at a picture's resolution;
  2. applies what the ruling says: a crop to the part of the page to be read (fractions of the
     page AS SCANNED, applied first), then a rotation. Measure the angle rather than trusting an
     estimate by eye: kongresa.libro.08 p.93 was ruled «45°», measured 58.5°, and read only at 58.5°;
  3. reads it four ways — psm 6 (one block), psm 4 (columns), psm 3 (automatic layout) and
     psm 11 (scattered text: captions, balloons, address panels) — with the page's languages;
  4. keeps the reading with the most recognised words (the word lists in tools/lexicons/).

The kept reading is written as `page-NNNN.ruled.txt`, with `page-NNNN.ruled.json` beside it
recording every candidate and its count. `ocr-rebuild-combined.py` ranks a ruled reading above
every OCR reading and merge, and below the editor's hand-keyed text (`.hand.txt`).
A ruled reading is still a machine reading: it is looked at before the ruling is marked done.
"""
import os, re, sys, json, argparse, subprocess, tempfile, glob
from PIL import Image
# The temp folder by its real path (built 2026-12-17, Miles, the editor to the debt review's step 2, CU9; as
# ocr-reocr-best.py and ocr-smallcaps-reread.py since 2026-12-11): inside the sandbox TMPDIR is a link, and Tesseract
# handed a file under it reads nothing.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("OMP_THREAD_LIMIT", "1")
WORD = re.compile(r"[^\W\d_]{2,}", re.UNICODE)
LEX_FOR = {"epo": ["esperanto", "ido", "occidental"], "ita": ["italian"], "dan": ["danish"],
           "deu": ["german"], "fra": ["french"], "eng": []}
PSMS = ("6", "4", "3", "11")
PPI = 400


def lexicon(langs):
    words = set()
    for l in langs:
        for n in LEX_FOR.get(l, []):
            p = os.path.join(HERE, "lexicons", n + ".txt")
            if os.path.exists(p):
                words.update(w.strip().lower() for w in open(p, encoding="utf-8", errors="ignore"))
    return words


def recognised(text, lex):
    return sum(1 for m in WORD.finditer(text) if m.group(0).lower() in lex)


# WORDS OF 5+ LETTERS, printed and recorded beside the count above (2026-11-03; failure map R82): since the word lists grew
# (Croatian, Hungarian, 2026-10-29) almost any two- or three-letter scrap of a misread page is a word somewhere, so the
# «was» of a page read as junk looked nearly as good as a real reading. The choice of reading still uses the count above.
WORD5 = re.compile(r"[^\W\d_]{5,}", re.UNICODE)


def recognised5(text, lex):
    return sum(1 for m in WORD5.finditer(text) if m.group(0).lower() in lex)


def image(pdf, page, work, rotate, crop):
    base = os.path.join(work, f"p{page:05d}")
    subprocess.run(["pdftoppm", "-r", str(PPI), "-png", "-f", str(page), "-l", str(page), pdf, base],
                   capture_output=True, check=True)
    src = glob.glob(base + "*.png")[0]
    # a very large page (2026-10-28: *Weltsprache und Wissenschaft* PDF 88, a fold-out, 311 megapixels at 400 ppi) tripped
    # Pillow's size guard; the guard lifted, and the long side capped at 8,000 px, which Tesseract reads without trouble
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(src).convert("L")
    if max(im.size) > 8000:
        im.thumbnail((8000, 8000))
    if crop:
        # crop FIRST: the box is measured on the page as scanned, before any rotation
        w, h = im.size
        x0, y0, x1, y1 = crop
        im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    if rotate:
        # PIL turns counter-clockwise; the ruling says clockwise
        im = im.rotate(-rotate, expand=True, fillcolor=255, resample=Image.BICUBIC)
    out = base + ".ready.png"
    im.save(out, dpi=(PPI, PPI))
    return out


def cut_parts(img, parts):
    """The turned page cut into the ruling's boxes (fractions of the page as turned), each saved beside it, in order."""
    im = Image.open(img)
    w, h = im.size
    outs = []
    for n, (x0, y0, x1, y1) in enumerate(parts, 1):
        o = img.replace(".ready.png", f".part{n}.png")
        im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h))).save(o, dpi=(PPI, PPI))
        outs.append(o)
    return outs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rulings")
    ap.add_argument("--root", default=os.path.join(HERE, "..", "published", "heterophony-resources",
                                                   "geniza", "sources", "ocr-rendersearch"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    refused = []
    for row in open(a.rulings, encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        f = row.rstrip("\n").split("\t")
        corpus, page, pdf, lang = f[0], int(f[1]), f[2], f[3]
        opts = dict(o.split("=", 1) for o in f[4:] if "=" in o)
        rotate = float(opts.get("rotate", 0))
        crop = [float(x) for x in opts["crop"].split(",")] if "crop" in opts else None
        parts = [[float(x) for x in b.split(",")] for b in opts["parts"].split("/")] if "parts" in opts else None
        if parts and any(len(b) != 4 for b in parts):
            raise SystemExit(f"{corpus} p.{page}: each part needs four fractions: {opts['parts']}")
        lex = lexicon(lang.split("+"))
        with tempfile.TemporaryDirectory() as work:
            img = image(pdf, page, work, rotate, crop)
            imgs = cut_parts(img, parts) if parts else [img]
            cands = {}
            for psm in PSMS:
                # errors="replace" (2026-10-13, approved by the editor; docs/FAILURE-MAP.md R28): tesseract's stderr once held
                # a byte not UTF-8, and decoding it crashed the run before anything was written
                texts = []
                for one in imgs:
                    r = subprocess.run(["tesseract", one, "-", "-l", lang, "--psm", psm],
                                       capture_output=True, text=True, errors="replace")
                    texts.append(r.stdout.strip("\n"))
                cands[psm] = "\n\n".join(texts) + "\n"
        score = {p: recognised(t, lex) for p, t in cands.items()}
        score5 = {p: recognised5(t, lex) for p, t in cands.items()}
        best = max(PSMS, key=lambda p: (score[p], p == "6"))
        d = os.path.join(a.root, corpus)
        old = os.path.join(d, f"page-{page:04d}.txt")
        oldt = open(old, encoding="utf-8", errors="ignore").read() if os.path.exists(old) else None
        was = recognised(oldt, lex) if oldt is not None else None
        was5 = recognised5(oldt, lex) if oldt is not None else None
        print(f"{corpus} p.{page}: psm6 was {was} ({was5} of 5+ letters) · " +
              " · ".join(f"psm{p} {score[p]} ({score5[p]})" for p in PSMS) + f"  → psm {best}")
        # a reading of 0 words is no result (CU9): refused, nothing written, and the run ends non-zero; a dry run that
        # reads 0 at every setting is a fault until shown otherwise (the runbook's «If a step fails»)
        if not WORD.findall(cands[best]):
            print(f"  REFUSED {corpus} p.{page}: 0 words at every setting; nothing written")
            refused.append(f"{corpus}:{page}")
            continue
        if not a.dry_run:
            open(os.path.join(d, f"page-{page:04d}.ruled.txt"), "w", encoding="utf-8").write(cands[best])
            json.dump({"pdf": pdf, "page": page, "lang": lang, "ppi": PPI, "rotate": rotate,
                       "crop": crop, "parts": parts, "chosen_psm": best, "recognised": score,
                       "recognised_before": was, "recognised_5plus": score5,
                       "recognised_before_5plus": was5}, open(os.path.join(d, f"page-{page:04d}.ruled.json"),
                                                       "w", encoding="utf-8"), indent=1)
    if refused:
        sys.exit(f"{len(refused)} pages refused, 0 words read: {', '.join(refused)}")


if __name__ == "__main__":
    main()
