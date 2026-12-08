#!/usr/bin/env python3
r"""ocr-vision-batch — the VISION RECIPE in three steps: render a batch's images, print a transcriber's prompt, file the return.

    tools/ocr-vision-batch.py render --dir <run dir> --pdfs <PDF list> [--jobs 6]
    tools/ocr-vision-batch.py prompt --dir <run dir> --batch bNNN
    tools/ocr-vision-batch.py file   --dir <run dir> --batch bNNN --record <transcriptions .md>

M4.3 (2026-10-02), promoted from the scratch scripts of 30 Sep, which ran the 1,279-page vision pass (an internal
record, 2026-09-30, not published). Same recipe,
paths made parameters. Vision is used ONLY where a check showed a quality issue (standing rule), so a run starts from a
list of pages someone has already found wanting.

THE RUN DIR holds: `KEY-ALL.tsv` (batch · tag · corpus · PDF page · kind, one line per page, tags 01, 02 … within a
batch), `BRIEF-TEMPLATE.md` (the transcriber's brief between two «---» lines), and one folder per batch with its own
`KEY.tsv` (tag · corpus · page). The transcribers' returns go to `<run dir>/returns/bNNN.txt`.

render  For each page not yet rendered: the page image the CONVERSION read (`tools/ocr_page_images.py` — the same image
        rule as every other reading), greyscale, long side at most 2400 px (about 200 dpi on an A4 page), saved as
        `bNNN/<tag>.png`, plus `bNNN/<tag>.boost.png` (autocontrast, cutoff 0.5). Images are kept (never discarded).
        --channel (2026-10-28, *Dia Regno* 1912 p.11, VR-2026-10-28-71; the editor,
        and the green covers of 1910–1911): greyscale by luminance mixes a coloured paper down to mid-grey, the ink
        barely darker. `red`, `green`, `blue` take that one band; `auto` takes, page by page, the band with the widest
        spread between paper (95th percentile) and ink (5th): green for the green covers. `sat` takes the saturation, for
        a paper whose ink differs from it in hue more than in darkness (tried on 1912 p.11: it lost the text).
        Default `lum`. --interior-boost: the boost stretched by the page's middle, for faint ink inside a black frame.
        --crop top|bottom: half a page (55%, overlapping) at the scan's resolution; 1912 p.11's reader, at 2400 px for
        the whole page, read the headings only. Render the two halves as two batches, one run each.
prompt  Prints the write-mode prompt: the transcriber may use only the Read and Write tools (subagents run no shell
        commands — standing rule), reads the brief, the key and the images, and WRITES its blocks (=== 01 === … then
        === NOTES ===) to `returns/bNNN.txt`.
file    Files a return: `page-NNNN.vision.txt` in the item's folder for every block that is not «NONE», NEVER over a
        hand-keyed or ruled reading (`page-NNNN.hand.txt`, `.ruled.txt`); the returned text VERBATIM, with the batch's
        key, appended to --record; a line in `<run dir>/FILED.tsv`. A batch with no return is logged in
        `FAILED-BATCHES.txt`. --as-add: as `page-NNNN.vision-add.txt` instead, appended to the OCR, for a return that
        cut text to «[...]» (a reader's output limit): a partial page must not stand in for the whole.
"""
import os, re, sys, argparse, tempfile, shutil, collections
import concurrent.futures as fut

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
R = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "sources", "ocr-rendersearch")


def grey(img, channel):
    """The page in one band: luminance, a named colour band, or (auto) the band where paper and ink lie furthest apart."""
    if channel == "lum" or img.mode not in ("RGB", "RGBA", "P", "CMYK"): return img.convert("L")
    # sat: the paper saturated, the ink grey (Dia Regno 1912 p.11: no colour band darkened the ink, its hue did)
    if channel == "sat": return img.convert("RGB").convert("HSV").split()[1]
    bands = dict(zip("RGB", img.convert("RGB").split()))
    if channel != "auto": return bands[channel[0].upper()]

    def spread(b):
        h = b.histogram(); n = sum(h); acc = 0; lo = hi = None
        for v, k in enumerate(h):
            acc += k
            if lo is None and acc >= 0.05 * n: lo = v
            if hi is None and acc >= 0.95 * n: hi = v
        return hi - lo
    return max(bands.values(), key=spread)


def interior_boost(g):
    """The contrast stretch taken from the page's middle (the central 80% each way), not the whole scan: the scanner's
    black frame filled the dark tail of autocontrast, so faint ink was hardly darkened (Dia Regno 1912 p.11)."""
    w, h = g.size; c = g.crop((w // 10, h // 10, w - w // 10, h - h // 10))
    hist = c.histogram(); n = sum(hist); acc = 0; lo = hi = None
    for v, k in enumerate(hist):
        acc += k
        if lo is None and acc >= 0.01 * n: lo = v
        if hi is None and acc >= 0.90 * n: hi = v
    if hi <= lo: return g
    return g.point(lambda v: 0 if v <= lo else 255 if v >= hi else (v - lo) * 255 // (hi - lo))


def render(a):
    sys.path.insert(0, HERE)
    import ocr_page_images as OPI
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = None
    paths = {os.path.splitext(os.path.basename(l.strip()))[0]: (l.strip() if l.strip().startswith("/") else os.path.join(ROOT, l.strip()))
             for l in open(a.pdfs) if l.strip()}
    jobs = [l.rstrip("\n").split("\t") for l in open(os.path.join(a.dir, "KEY-ALL.tsv")) if l.strip()]
    # each batch's own KEY.tsv (tag · corpus · page), which `prompt` and `file` read; written when absent (2026-10-24:
    # until then made by hand, and cupel18a's run had none, so `file` stopped)
    keys = collections.defaultdict(list)
    for b, tag, c, p, *_ in jobs: keys[b].append(f"{tag}\t{c}\t{p}\n")
    for b, rows in keys.items():
        os.makedirs(os.path.join(a.dir, b), exist_ok=True)
        k = os.path.join(a.dir, b, "KEY.tsv")
        if not os.path.exists(k): open(k, "x", encoding="utf-8").write("".join(rows))
    by = collections.defaultdict(list)
    for b, tag, c, p, *_ in jobs:
        if not os.path.exists(os.path.join(a.dir, b, f"{tag}.boost.png")): by[c].append((b, tag, int(p)))

    def corpus(c):
        work = tempfile.mkdtemp(prefix="vision-"); n = 0
        try:
            if a.via_render:   # the page as a viewer draws it (decode arrays, masks applied), not the stored image
                im = {p: r for _, _, p in by[c] if (r := OPI.render_page(paths[c], work, p))}
            else:
                im = OPI.page_images(paths[c], work, jobs=2, pages=[p for _, _, p in by[c]])
            for b, tag, p in by[c]:
                if p not in im: continue
                os.makedirs(os.path.join(a.dir, b), exist_ok=True)
                g = grey(Image.open(im[p]), a.channel)
                if a.crop:   # the top or bottom 55% at the scan's own resolution, the halves overlapping by a tenth
                    w, h = g.size
                    g = g.crop((0, 0, w, h * 55 // 100) if a.crop == "top" else (0, h * 45 // 100, w, h))
                if max(g.size) > 2400: g.thumbnail((2400, 2400))
                g.save(os.path.join(a.dir, b, f"{tag}.png"))
                (interior_boost(g) if a.interior_boost else ImageOps.autocontrast(g, cutoff=0.5)).save(
                    os.path.join(a.dir, b, f"{tag}.boost.png")); n += 1
        finally:
            shutil.rmtree(work, ignore_errors=True)   # the helper's working copies; the batch images are kept
        return c, n
    with fut.ThreadPoolExecutor(a.jobs) as ex:
        for c, n in ex.map(corpus, sorted(by)): print(c, n, flush=True)
    print("done")


def prompt(a):
    d = os.path.abspath(a.dir); out = os.path.join(d, "returns", f"{a.batch}.txt")
    print(f"USE ONLY THE Read AND Write TOOLS — no shell commands, no directory listings, no other files written. Read "
          f"{d}/BRIEF-TEMPLATE.md and follow the brief between its two «---» lines, for batch {a.batch}: read {a.batch}/KEY.tsv "
          f"in that folder for the pages (tag, source, PDF page), then the images {a.batch}/01.png, {a.batch}/01.boost.png and so "
          f"on for every tag in the key. Then WRITE the blocks the brief specifies (=== 01 === … then === NOTES ===), and nothing "
          f"else, to the file {out}. Your final reply must be ONLY the single line: WROTE {a.batch}")


def file_return(a):
    b = a.batch; ret = os.path.join(a.dir, "returns", f"{b}.txt")
    if not os.path.exists(ret):
        open(os.path.join(a.dir, "FAILED-BATCHES.txt"), "a").write(f"{b}\tno return at {ret}\n"); sys.exit(f"{b}: no return found")
    txt = open(ret, encoding="utf-8").read()
    key = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(os.path.join(a.dir, b, "KEY.tsv")) if l.strip()}
    blocks = dict(re.findall(r"=== (\d\d) ===\n(.*?)(?=\n=== (?:\d\d|NOTES) ===|\Z)", txt, re.S))
    wrote = 0; nones = []; missing = [t for t in key if t not in blocks]
    for tag, body in blocks.items():
        if tag not in key: continue
        if body.strip() == "NONE": nones.append(tag); continue
        # a page the reader could not see (vr45 b061, 2026-11-13: «NOT SEEN» had been written as the page's vision
        # reading, over the OCR): nothing filed; the length check lists it for a reader of its own
        if body.strip().upper().startswith("NOT SEEN"): nones.append(tag + ":not-seen"); continue
        _, c, p = key[tag][:3]; p = int(p); d = os.path.join(R, c)
        if os.path.exists(os.path.join(d, f"page-{p:04d}.hand.txt")) or os.path.exists(os.path.join(d, f"page-{p:04d}.ruled.txt")): continue
        # --as-add (2026-10-25, small capitals round 1b, b010): a return that cut the prose to «[...]» (a reader's output
        # limit) is no whole page: it is filed as `page-NNNN.vision-add.txt`, appended to the chosen reading, the OCR kept
        kind = "vision-add" if a.as_add else "vision"
        open(os.path.join(d, f"page-{p:04d}.{kind}.txt"), "w", encoding="utf-8").write(body.strip() + "\n"); wrote += 1
    if not os.path.exists(a.record):
        open(a.record, "w", encoding="utf-8").write(f"# Vision transcriptions — {os.path.basename(os.path.abspath(a.dir))}\n\n"
                                                    "Returned text verbatim, batch by batch (tools/ocr-vision-batch.py file).\n\n")
    with open(a.record, "a", encoding="utf-8") as f:
        f.write(f"## {b}\n\nKey (tag → corpus, page):\n\n```\n" + "".join(f"{k}\t{v[1]}\t{v[2]}\n" for k, v in sorted(key.items()))
                + "```\n\n### Returned text, verbatim\n\n" + txt.strip() + "\n\n")
    with open(os.path.join(a.dir, "FILED.tsv"), "a") as f: f.write(f"{b}\t{ret}\t{wrote}\t{','.join(nones)}\t{','.join(missing)}\n")
    print(f"{b}: {len(blocks)} blocks · {wrote} filed · NONE {nones} · missing {missing}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("render", "prompt", "file")); ap.add_argument("--dir", required=True)
    ap.add_argument("--pdfs"); ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--batch"); ap.add_argument("--record")
    ap.add_argument("--channel", choices=("lum", "red", "green", "blue", "sat", "auto"), default="lum",
                    help="render: the band the greyscale image is taken from (coloured paper: auto)")
    ap.add_argument("--crop", choices=("top", "bottom"),
                    help="render: only the top or bottom 55%% of each page, so the 2400 px cap keeps the scan's resolution")
    ap.add_argument("--via-render", action="store_true",
                    help="render: draw the page with pdftoppm (as a viewer does) instead of extracting its stored image")
    ap.add_argument("--interior-boost", action="store_true",
                    help="render: the boost image stretched by the page's middle, not the whole scan (a black frame, faint ink)")
    ap.add_argument("--as-add", action="store_true", help="file: as page-NNNN.vision-add.txt (lines added to the OCR), for a return that cut text to «[...]»")
    a = ap.parse_args()
    if a.mode == "render" and not a.pdfs: sys.exit("render needs --pdfs")
    if a.mode in ("prompt", "file") and not a.batch: sys.exit(f"{a.mode} needs --batch")
    if a.mode == "file" and not a.record: sys.exit("file needs --record")
    {"render": render, "prompt": prompt, "file": file_return}[a.mode](a)
