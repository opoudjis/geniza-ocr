#!/usr/bin/env python3
r"""cupel-look-strips — C2's cut look and overlap look on STRIPS, the default since cupel 28.

    python3 tools/cupel-look-strips.py cut     <batch-dir>      → <batch-dir>/look-strips/
    python3 tools/cupel-look-strips.py overlap <batch-dir>      → <batch-dir>/look-strips-overlap/
    python3 tools/cupel-look-strips.py tally   <strips-dir> --verdict CLEAN|SAFE --returns 'R-*.md'|'O-*.md'

WHY (the editor 2026-11-27 13:2x, the cheaper form of the cut look, after the whole-spread look was priced at 4.2 points
for cupel 28's 1,155 spreads: the band round each cut, every cut still looked at; 14:2x: ruled by the editor, the overlap look on the failed spreads only, on strips). Built 2026-11-28 by Miles from the four
scratch scripts of cupel 28 (cupel28-cut-strips.py, cupel28-overlap-strips.py, cupel28-strips-tally.py, cupel28-overlap-tally.py),
which the run sheet's C2 marked «Not built yet» as a tool; the behaviour is theirs, the batch folder an argument.

cut      Each book's cut-look images (`<batch-dir>/<stem>/look/NN.png`, a spread with a red line at the cut; folders ending
         `.new` or `-overlap` skipped) cut to a strip 300 px wide centred on the red line (the column with most pure-red
         pixels, if they fill 30% of its height; else the image's centre, counted as «not found»), labelled on a white band
         with its code (the book's letter, A-Z in stem order, and the image's number: «C-017»), six to a sheet.
overlap  (1) Each book with a strip that `tally` did not pass: its `-overlap` build's SPLIT.tsv fold against the first build's,
         frame by frame (FOLDS.tsv); a fold moved more than 5 px sends that spread to the look too. (2) Each such spread's
         overlap look image (`<stem>-overlap/look/<same name>`) cut to a band 460 px wide centred between its blue and orange
         lines (found by colour), labelled with the first look's code, six to a sheet.
tally    The readers' returns (`<strips-dir>/returns/<pattern>`, rows «| CODE | VERDICT | note |») against STRIPS.tsv:
         verdicts by book, codes missing, doubled or stray, and every row not --verdict listed, into TALLY.md. `overlap` reads
         the cut look's TALLY.md («- CODE (» lines), so `tally` of the cut look comes first.

WRITE-SET: cut: the new folder look-strips/ (sheet-NNN.png, STRIPS.tsv, BOOKS.tsv); overlap: the new folder look-strips-overlap/
(sheet-NNN.png, STRIPS.tsv, FOLDS.tsv); tally: TALLY.md in the strips folder, refused if it exists. Each refuses an existing
output. Needs numpy and Pillow (python3.14 here).
"""
import argparse, collections, glob, os, re, sys
# A–Z, then AA–ZZ for a batch of more than 26 books (cupel 33b's 37, 2026-12-19, Miles: the tool refused «37 books, more
# than the 26 letters»); a batch of 26 or fewer keeps its one-letter codes as before
_A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LETTERS = list(_A) + [x + y for x in _A for y in _A]
PER, BAND = 6, 60
CODE = r"[A-Z]{1,2}-\d+"


def font():
    from PIL import ImageFont
    try:
        return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 40)
    except OSError:
        return ImageFont.load_default()


def sheets(out, items, half, base):
    """items: (code, strip image, stem, source path, x); six to a sheet; returns the STRIPS.tsv rows"""
    from PIL import Image, ImageDraw
    rows, n, f = [], 0, font()
    for k in range(0, len(items), PER):
        group = items[k:k + PER]
        h = max(st.height for _, st, *_ in group) + BAND
        sheet = Image.new("RGB", (PER * (2 * half + 20), h), "white"); d = ImageDraw.Draw(sheet); n += 1
        for j, (code, st, s, p, x) in enumerate(group):
            x0 = j * (2 * half + 20) + 10
            d.text((x0 + 10, 8), code, fill="black", font=f); sheet.paste(st, (x0, BAND))
            rows.append(f"{n:03d}\t{j + 1}\t{code}\t{s}\t{os.path.relpath(p, base)}\t{x}")
        sheet.save(os.path.join(out, f"sheet-{n:03d}.png"))
    return rows, n


def cut(a):
    import numpy as np
    from PIL import Image
    B = a.dir.rstrip("/") + "/"; OUT = B + "look-strips/"; HALF = 150
    if os.path.exists(OUT): sys.exit(f"refusing: {OUT} exists")
    stems = sorted(d for d in os.listdir(B) if os.path.isdir(B + d + "/look") and not d.endswith((".new", "-overlap")))
    if len(stems) > len(LETTERS): sys.exit(f"refusing: {len(stems)} books, more than the {len(LETTERS)} letters")
    imgs = [(LETTERS[i], s, p) for i, s in enumerate(stems) for p in sorted(glob.glob(B + s + "/look/*.png"))]
    if not imgs: sys.exit(f"no look images under {B}*/look/")
    os.makedirs(OUT)
    items, nored = [], 0
    for letter, s, p in imgs:
        im = Image.open(p).convert("RGB"); px = np.asarray(im).astype(int)
        red = ((px[:, :, 0] > 200) & (px[:, :, 1] < 70) & (px[:, :, 2] < 70)).sum(axis=0)
        x = int(red.argmax()) if red.max() > px.shape[0] * 0.3 else None
        if x is None: nored += 1; x = px.shape[1] // 2
        items.append((f"{letter}-{os.path.splitext(os.path.basename(p))[0]}",
                      im.crop((max(0, x - HALF), 0, min(im.width, x + HALF), im.height)), s, p, x))
    rows, n = sheets(OUT, items, HALF, B)
    open(OUT + "STRIPS.tsv", "w", encoding="utf-8").write("sheet\tslot\tcode\tstem\tlook image\tred x\n" + "\n".join(rows) + "\n")
    open(OUT + "BOOKS.tsv", "w", encoding="utf-8").write("letter\tstem\timages\n" + "".join(
        f"{LETTERS[i]}\t{s}\t{sum(1 for x in imgs if x[1] == s)}\n" for i, s in enumerate(stems)))
    print(f"{len(imgs)} cuts from {len(stems)} books on {n} sheets; red line not found (centre used): {nored}")


def overlap(a):
    import numpy as np
    from PIL import Image
    C = a.dir.rstrip("/") + "/"; OUT = C + "look-strips-overlap/"; HALF = 230
    if os.path.exists(OUT): sys.exit(f"refusing: {OUT} exists")
    T = C + "look-strips/TALLY.md"
    if not os.path.exists(T): sys.exit(f"no {T}: run `tally` on the cut look first")
    key = {}
    for l in open(C + "look-strips/STRIPS.tsv", encoding="utf-8").read().splitlines()[1:]:
        sh, slot, code, stem, img, x = l.split("\t"); key[code] = (stem, os.path.basename(img))
    failed = [m.group(1) for m in re.finditer(rf"^- ({CODE}) \(", open(T, encoding="utf-8").read(), re.M)]
    stems = sorted({key[c][0] for c in failed})
    def split(p):
        return {r.split("\t")[0]: r.split("\t")[3] for r in open(p, encoding="utf-8").read().splitlines()[1:]}
    folds, moved = [], []
    for s in stems:
        if not os.path.exists(C + s + "-overlap/SPLIT.tsv"): sys.exit(f"no overlap build for {s} ({s}-overlap/SPLIT.tsv)")
        x1, x2 = split(C + s + "/SPLIT.tsv"), split(C + s + "-overlap/SPLIT.tsv")
        for fr in x1:
            xa, xb = x1.get(fr, ""), x2.get(fr, "")
            d = abs(int(xa) - int(xb)) if xa.isdigit() and xb.isdigit() else None
            folds.append(f"{s}\t{fr}\t{xa}\t{xb}\t{'' if d is None else d}")
            if d is not None and d > 5: moved.append((s, fr))
    # a moved frame's look image: the look images are numbered by spread in order, the frame number the spread number, for
    # books whose every frame is a spread (a frame like «16a» has no look image of its own and is skipped)
    codes = list(failed)
    for s, fr in moved:
        if not fr.isdigit(): continue
        c = next((c for c, v in key.items() if v[0] == s and int(os.path.splitext(v[1])[0]) == int(fr)), None)
        if c and c not in codes: codes.append(c)
    codes.sort(key=lambda c: (c[0], int(c.split("-")[1])))
    os.makedirs(OUT)
    items, nofind = [], 0
    for c in codes:
        s, img = key[c]; p = C + s + "-overlap/look/" + img
        im = Image.open(p).convert("RGB"); px = np.asarray(im).astype(int); R, G, Bl = px[:, :, 0], px[:, :, 1], px[:, :, 2]
        blue = ((Bl > 180) & (R < 90) & (G < 150)).sum(axis=0); orng = ((R > 220) & (G > 100) & (G < 190) & (Bl < 80)).sum(axis=0)
        h = px.shape[0]
        if blue.max() > h * 0.3 and orng.max() > h * 0.3: x = (int(blue.argmax()) + int(orng.argmax())) // 2
        else: nofind += 1; x = px.shape[1] // 2
        items.append((c, im.crop((max(0, x - HALF), 0, min(im.width, x + HALF), im.height)), s, p, x))
    rows, n = sheets(OUT, items, HALF, C)
    open(OUT + "STRIPS.tsv", "w", encoding="utf-8").write("sheet\tslot\tcode\tstem\tlook image\tcentre x\n" + "\n".join(rows) + "\n")
    open(OUT + "FOLDS.tsv", "w", encoding="utf-8").write("stem\tframe\tfirst fold\toverlap fold\tdifference\n" + "\n".join(folds) + "\n")
    print(f"failed {len(failed)}; frames compared {len(folds)}; moved > 5 px {len(moved)}: {moved[:10]}; strips {len(codes)} "
          f"on {n} sheets; lines not found {nofind}")


def tally(a):
    L = a.dir.rstrip("/") + "/"; OUT = L + "TALLY.md"
    if os.path.exists(OUT): sys.exit(f"refusing: {OUT} exists")
    key = {}
    for l in open(L + "STRIPS.tsv", encoding="utf-8").read().splitlines()[1:]:
        sh, slot, code, stem, img, x = l.split("\t"); key[code] = (stem, sh)
    rows = collections.defaultdict(list)
    for f in sorted(glob.glob(L + "returns/" + a.returns)):
        for l in open(f, encoding="utf-8"):
            m = re.match(rf"^\|\s*({CODE})\s*\|\s*([A-Z ]+?)\s*\|\s*(.*?)\s*\|?\s*$", l)
            if m: rows[m.group(1)].append((m.group(2), m.group(3), os.path.basename(f)))
    missing = [c for c in key if c not in rows]; doubled = [c for c in rows if len(rows[c]) > 1]; stray = [c for c in rows if c not in key]
    byb = collections.defaultdict(collections.Counter)
    for c, rs in rows.items():
        if c in key: byb[key[c][0]][rs[-1][0]] += 1
    out = [f"# {os.path.basename(os.path.dirname(L.rstrip('/')))}, {os.path.basename(L.rstrip('/'))}: the tally", "",
           f"`[tools/cupel-look-strips.py tally: {sum(len(v) for v in rows.values())} rows for {len(key)} codes; missing "
           f"{len(missing)}, doubled {len(doubled)}, stray {len(stray)}.]`", "", "| book | verdicts |", "|---|---|"]
    for b in sorted(byb): out.append(f"| {b} | {', '.join(f'{k} {v}' for k, v in byb[b].most_common())} |")
    out += ["", f"## Not {a.verdict}", ""]
    for c in sorted(rows, key=lambda c: (c[0], int(c.split('-')[1]))):
        v, note, f = rows[c][-1]
        if v != a.verdict: out.append(f"- {c} ({key.get(c, ('?',))[0]}, sheet {key.get(c, ('', '?'))[1]}): **{v}**: {note} ({f})")
    if missing: out += ["", "## Missing", "", ", ".join(missing)]
    if stray: out += ["", "## Stray codes", "", ", ".join(stray)]
    open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"{sum(len(v) for v in rows.values())} rows for {len(key)} codes; missing {len(missing)}, doubled {len(doubled)}, "
          f"stray {len(stray)}; not {a.verdict}: {sum(1 for c in rows if rows[c][-1][0] != a.verdict)} → {OUT}")


def main():
    ap = argparse.ArgumentParser(description="C2's looks on strips (cupel 28 on)")
    ap.add_argument("mode", choices=("cut", "overlap", "tally")); ap.add_argument("dir", help="cut/overlap: the batch folder; tally: the strips folder")
    ap.add_argument("--verdict", help="tally: the verdict that passes (CLEAN for the cut look, SAFE for the overlap look)")
    ap.add_argument("--returns", help="tally: the returns' file pattern in <strips-dir>/returns/ ('R-*.md', 'O-*.md')")
    a = ap.parse_args()
    if a.mode == "tally" and not (a.verdict and a.returns): sys.exit("tally needs --verdict and --returns")
    {"cut": cut, "overlap": overlap, "tally": tally}[a.mode](a)


if __name__ == "__main__":
    main()
