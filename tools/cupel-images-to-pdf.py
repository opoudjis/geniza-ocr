#!/usr/bin/env python3
r"""cupel-images-to-pdf — cupel step C2 (corrected 2026-10-25 from «C1», to match the run sheet of 2026-10-11, now archived; procedure: geniza/ocr/method/CUPEL-BATCH-RUNBOOK-2026-12-11.md): a placed scan's TIFFs → single pages (split at the gutter) → one lossless PDF.

    tools/cupel-images-to-pdf.py --stem <item> --out <new folder> [--look-all | --look N] [--all-spreads] <tiff> [<tiff> …]

WHY (the editor's decision D1, 2026-10-03 00:1x: option (b), since (a) had been done only to meet Kapis's requirement and
(b) has been working fine; RUNBOOK.md). The scans are two-page spreads; the converter reads one PDF page per printed
page, so page references and the missing-leaf check match the book.

WHAT. The TIFFs are read in the order given, every frame in order (a multi-page TIFF is a batch of spreads). A frame wider
than 1.15 × its height is a spread: it is cut at the FOLD — among the columns with no print (under 1% dark pixels), the darkest (the binding
shadow), smoothed over 15 px — into a left and a right page. Two passes: each
spread's own guess in the middle 40% of the width; then, since the book barely moves on the glass, each spread searched
within 200 px of the median confident guess of the item's spreads of its width (a blank page would otherwise draw the cut; logged as MOVED; per width since 2026-12-17, CU22). A narrower frame is one page. Nothing is deskewed or cropped. Writes, into --out (a NEW folder):
  <stem>.pdf               the pages in order, lossless (img2pdf; the scan's dpi kept)
  pages/page-NNNN.png      every page image, KEPT (the standing rule: never discard page images)
  SPLIT.tsv                frame · source · page(s) · fold x · width · the fold's ink share (print at the cut; ≥ 0.01 = no print-free column found)
  look/NN.png              with --look N: N spreads, the doubtful first, each with a red line at the cut (with --overlap:
                           two lines, the two pages' inner edges, BLUE = where the left page ends, ORANGE = where the right
                           page starts, each labelled; 2026-10-07, failure map R12) — for a blind judge (checked BEFORE any OCR)
"""
import os, sys, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None


def gutter(g, near=None):
    # THE FOLD (blind look 1 on Manders, 2026-10-03, and the column profile of frame 7): left text ends ~1395, a white
    # inner margin 1400–1580 (varies least: version 1 cut there, 60–100 px short — 4 TOUCHES, 1 CUTS of 20), the binding
    # shadow 1600–1650 (darkest ~1630), the right page's text from ~1860. So: among the columns with NO PRINT (under 1%
    # dark pixels), the DARKEST — the binding shadow. If no column is free of print, the least-varying one.
    # near=None: the middle 40% of the width; near=x: within 200 px of x (the item's usual fold; a blank page or a
    # shadowless fold would otherwise draw the cut).
    a = np.asarray(g, dtype=np.float32)[::4]
    w = a.shape[1]
    lo, hi = (int(w * 0.3), int(w * 0.7)) if near is None else (max(0, near - 200), min(w, near + 200))
    b = a[:, lo:hi]; k = np.ones(15) / 15
    m = np.convolve(b.mean(axis=0), k, mode="same")[7:-7]
    ink = np.convolve((b < 128).mean(axis=0), k, mode="same")[7:-7]
    s = np.convolve(b.std(axis=0), k, mode="same")[7:-7]
    # GUTTER COLUMNS (look 4, Li kaj Ni, 2026-10-03: 14 / 5 / 1 — on flat scans with no shadow the darkest print-free column
    # lay against the letters' grey edges): little ink AND little variation top to bottom — a white margin, a shadow (std
    # 10–18, ink to 0.02 on Lingvo kaj Vivo) or a thin fold line all count; text (std 40+) does not.
    free = (ink < 0.03) & (s < 25)
    if not free.any():
        i = int(np.argmin(s)); return lo + 7 + i, float(ink[i])
    depth = float(np.median(m[free]) - m[free].min())
    if depth >= 15:                                   # a real binding shadow: its darkest point (Manders, Lingvo kaj Vivo)
        i = int(np.argmin(np.where(free, m, np.inf)))
    elif near is not None:                            # flat scan: the gutter column nearest the item's usual fold
        idx = np.where(free)[0]; i = int(idx[np.argmin(np.abs(idx + lo + 7 - near))])
    else:                                             # flat scan, first pass: the middle of the widest gutter run
        idx = np.where(free)[0]; runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
        r = max(runs, key=len); i = int(r[len(r) // 2])
    return lo + 7 + i, float(ink[i])


def frames(path):
    im = Image.open(path); n = 0
    while True:
        try: im.seek(n)
        except EOFError: return
        yield n, im.copy(), im.info.get("dpi", (300, 300)); n += 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--stem", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--look", type=int, default=0)
    ap.add_argument("--look-all", action="store_true", help="every spread to the look (the cupel rule since 2026-10-04)")
    # --overlap N (editor 2026-10-03 00:4x, for Li kaj Ni: its text curves into a narrow gutter near the head of the page,
    # so no straight cut clears it — two blind looks failed): each page keeps N px past the fold, so no letter is cut
    # off; the facing page's edge may leave a few stray letters (harmless for search).
    ap.add_argument("--overlap", type=int, default=0); ap.add_argument("tiffs", nargs="+")
    # --all-spreads (2026-11-27, Miles; the editor on the Gvidlibro por Supera Ekzameno: he pointed out that each image actually holds two pages despite its portrait shape): every frame is a spread, whatever its shape (a small book's spread on a portrait
    # sheet, taller than wide); the width test is for frames of mixed kinds
    ap.add_argument("--all-spreads", action="store_true")
    a = ap.parse_args()
    spread = (lambda w, h: True) if a.all_spreads else (lambda w, h: w > 1.15 * h)
    if os.path.exists(a.out): sys.exit(f"--out {a.out} exists: write only into a NEW folder")
    os.makedirs(os.path.join(a.out, "pages")); log = ["frame\tsource\tpages\tgutter_x\twidth\tgutter_variation"]
    pages, spreads, dpi0, k = [], [], None, 0
    # FIRST PASS: each spread's own guess; the item's gutter = the median of the CONFIDENT guesses (variation < 0.1)
    first, widths = {}, {}
    for t in a.tiffs:
        for fi, im, dpi in frames(t):
            g = im.convert("L")
            if spread(*g.size): first[(t, fi)] = gutter(g); widths[(t, fi)] = g.size[0]
    # THE MEDIAN PER FRAME WIDTH (2026-12-17, CU22; the cupel runbook's C2 «A book of mixed frame sizes defeats the
    # median», cupel 32: the UEA yearbooks mix spreads about 2,500 px wide with spreads about 1,800 wide, and the one
    # median, from the large frames, moved a small spread's rightly found fold into its right-hand page). The spreads
    # are grouped by width (widths within 5% of each other, chained, one group), and each group's median of its
    # CONFIDENT guesses (else of all its guesses) is the fold its spreads are searched near. A book of one frame size
    # is one group, as before.
    groups, cur = [], []
    for key in sorted(widths, key=widths.get):
        if cur and widths[key] > 1.05 * widths[cur[-1]]: groups.append(cur); cur = []
        cur.append(key)
    if cur: groups.append(cur)
    near_of = {}
    for grp in groups:
        conf = [first[q][0] for q in grp if first[q][1] < 0.01] or [first[q][0] for q in grp]
        for q in grp: near_of[q] = int(np.median(conf))
    if len(groups) > 1:
        print(f"{a.stem}: {len(groups)} frame widths, medians " + ", ".join(
            f"{widths[g_[0]]}–{widths[g_[-1]]} px: {near_of[g_[0]]} ({len(g_)})" for g_ in groups))
    for t in a.tiffs:
        for fi, im, dpi in frames(t):
            k += 1; g = im.convert("L"); w, h = g.size; dpi0 = dpi0 or dpi
            if spread(w, h):
                x, r = gutter(g, near=near_of[(t, fi)]); x1 = first[(t, fi)][0]
                o = a.overlap
                parts = [g.crop((0, 0, min(w, x + o), h)), g.crop((max(0, x - o), 0, w, h))]; spreads.append((k, g, x))
                if abs(x1 - x) > 150: r = f"{r:.3f} MOVED (first pass {x1})"
            else:
                x, r, parts = "", "", [g]
            p0 = len(pages) + 1
            for p in parts:
                f = os.path.join(a.out, "pages", f"page-{len(pages) + 1:04d}.png"); p.save(f, dpi=dpi); pages.append(f)
            log.append(f"{k}\t{os.path.basename(t)}#{fi}\t{p0}-{len(pages)}\t{x}\t{w}\t{r if isinstance(r, str) else f'{r:.3f}'}")
    open(os.path.join(a.out, "SPLIT.tsv"), "w").write("\n".join(log) + "\n")
    # the img2pdf COMMAND (Homebrew), lossless: PNG pages go in as they are, at the dpi stored in each PNG
    r = subprocess.run(["img2pdf", *pages, "-o", os.path.join(a.out, a.stem + ".pdf")], capture_output=True, text=True)
    if r.returncode: sys.exit("img2pdf failed: " + r.stderr[-400:])
    # --look-all (the editor ruled on 2026-10-04 01:3x that a blind look at a sample of the cuts is too risky for content,
    # unlike names, and that every page must be looked at — not a blind sample of 40): EVERY spread goes to the look; the order is still shuffled
    if a.look_all:
        a.look = len(spreads)
    if a.look and spreads:
        # the look takes every DOUBTFUL spread first (MOVED, or print at the cut: ink share ≥ 0.01), then spreads evenly through the
        # item up to N; shuffled, so the judge cannot tell which were doubtful
        import random
        os.makedirs(os.path.join(a.out, "look")); n = min(a.look, len(spreads))
        doubt = [i for i, (k_, g, x) in enumerate(spreads) if "MOVED" in log[k_] or
                 (log[k_].split("\t")[5][:5].replace(".", "").isdigit() and float(log[k_].split("\t")[5].split()[0]) >= 0.01)]
        rest = [int(i) for i in np.linspace(0, len(spreads) - 1, n).round() if int(i) not in doubt]
        pick = (doubt + rest)[:n]; random.Random(7).shuffle(pick)
        for j, idx in enumerate(pick, 1):
            k_, g, x = spreads[idx]; c = g.convert("RGB"); d = ImageDraw.Draw(c)
            if not a.overlap:
                d.line([(x, 0), (x, c.size[1])], fill=(255, 0, 0), width=6)
            else:
                # with --overlap: the two page edges, each in its OWN colour and named for the page it bounds (failure map
                # R12, 2026-10-06: two red lines named LEFT and RIGHT were swapped by two of four checkers, since each
                # bounds the OPPOSITE page). BLUE at x + overlap = where the LEFT page ends (it keeps everything left of
                # it); ORANGE at x − overlap = where the RIGHT page starts (it keeps everything right of it).
                d.line([(x + a.overlap, 0), (x + a.overlap, c.size[1])], fill=(0, 90, 255), width=6)
                d.line([(x - a.overlap, 0), (x - a.overlap, c.size[1])], fill=(255, 140, 0), width=6)
            w = 3 if n > 99 else 2   # 100+ spreads: three-digit names
            c.thumbnail((2400, 2400))
            if a.overlap:
                # the labels, drawn after the scaling so they stay readable: a white band at the head, a tag on each line
                from PIL import ImageFont
                s = c.size[0] / g.size[0]; d = ImageDraw.Draw(c); f = ImageFont.load_default(size=26)
                xb, xo = int((x + a.overlap) * s), int((x - a.overlap) * s)
                d.rectangle([(0, 0), (c.size[0], 76)], fill=(255, 255, 255))
                d.text((10, 6), "BLUE line = where the LEFT page ends: the left page keeps everything to its left.", fill=(0, 90, 255), font=f)
                d.text((10, 40), "ORANGE line = where the RIGHT page starts: the right page keeps everything to its right.", fill=(200, 100, 0), font=f)
                # each tag sits OUTSIDE its line, its arrows pointing across the line to the side that page keeps
                for xx, lab, col, dx in ((xb, "<< LEFT page ends", (0, 90, 255), 8), (xo, "RIGHT page starts >>", (200, 100, 0), -8)):
                    tw = d.textlength(lab, font=f); x0 = xx + dx if dx > 0 else xx + dx - tw
                    for yy in (90, c.size[1] - 40):
                        d.rectangle([(x0 - 4, yy - 2), (x0 + tw + 4, yy + 30)], fill=(255, 255, 255)); d.text((x0, yy), lab, fill=col, font=f)
            c.save(os.path.join(a.out, "look", f"{j:0{w}d}.png"))
            open(os.path.join(a.out, "look", "KEY.tsv"), "a").write(f"{j:0{w}d}\tframe {k_}\tgutter {x}\n")
    print(f"{k} frames · {len(spreads)} spreads split · {len(pages)} pages → {a.out}/{a.stem}.pdf")


if __name__ == "__main__":
    main()
