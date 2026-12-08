#!/usr/bin/env python3
r"""ocr-mask-jpn — blank out the Japanese blocks, then read and clean the rest as Esperanto, for the gate.

    tools/ocr-mask-jpn.py <root> --pdfs <list> --items =a,b,c --models <garbage-filter models dir> [--jobs 6] [--work <dir>]

WHY (the editor 2026-11-20 10:1x; the route: `geniza/ocr/method/JAPANESE-ROUTE-MEASUREMENT-2026-11-20.md`, its
point 3). The Esperanto model turns the Japanese of *Japana Esperantisto* into Latin junk, so a page half Japanese would
be judged as failed Esperanto. As `tools/ocr-mask-kathye.py` does for Georgian and Armenian: the blocks `tools/ocr-jpn.py`
called Japanese (their boxes in `page-NNNN.jpn.json`, on the same page image, `ocr_page_images`) are filled white; the
masked image is read at psm 6 with `epo+eng` → `page-NNNN.masked.eo.txt`; it is cleaned as `ocr-garbage-filter.py apply`
cleans a bi-script page's Esperanto → `eo-gate` (strict) and `eo-clean`, the gate's Esperanto (`ocr-accept.py` reads
`eo-gate` first: it can understate, never flatter). An `eo-gate` or `eo-clean` already there is kept as
`page-NNNN.<name>.prejpn.txt`. No Russian is read (the batch has none; a Cyrillic item goes through the Russian steps
and `ocr-mask-kathye.py`). The Japanese stays PRESENCE ONLY (its own reading, `ocr-rendersearch-jpn/`, untouched); the
combined Esperanto text (the citation text) is not touched.
ONCE an item: it refuses an item that already has `MASK-JPN.json` (the record it writes), so a second run cannot
mask an already-masked set of files. Crops and masked images in --work (default `<root>/../.work-ocr-mask-jpn`), not
$TMPDIR (Tesseract cannot open files under /tmp/claude-* inside the sandbox); threads, not processes.
"""
import os, re, sys, glob, json, argparse, subprocess, tempfile, shutil, importlib.util
import concurrent.futures as fut
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("OMP_THREAD_LIMIT", "1")
from ocr_page_images import page_images
_s = importlib.util.spec_from_file_location("gf", os.path.join(HERE, "ocr-garbage-filter.py"))
GF = importlib.util.module_from_spec(_s); _s.loader.exec_module(GF)
Image.MAX_IMAGE_PIXELS = None
WORK = None


def do_page(job):
    d, pdf, n, M = job
    j = json.load(open(os.path.join(d, f"page-{n:04d}.jpn.json"), encoding="utf-8"))
    jb = [b for b in j.get("blocks", []) if b.get("script") == "jpn"]
    rec = {"page": n, "jpn_blocks": len(jb)}
    work = tempfile.mkdtemp(prefix="ocrmaskjpn-", dir=WORK)
    try:
        img = page_images(pdf, work, jobs=1, pages=[n]).get(n)
        if not img:
            rec["skipped"] = "no image"; return d, rec
        im = Image.open(img).convert("RGB"); dr = ImageDraw.Draw(im)
        for b in jb:
            l, t, r, bb = b["box"]; dr.rectangle([l - 4, t - 4, r + 4, bb + 4], fill=(255, 255, 255))
        mp = os.path.join(work, "masked.png"); im.save(mp)
        eo = subprocess.run(["tesseract", mp, "-", "-l", "epo+eng", "--psm", "6"], capture_output=True,
                            encoding="utf-8", errors="replace").stdout
        open(os.path.join(d, f"page-{n:04d}.masked.eo.txt"), "w", encoding="utf-8").write(eo)
        out = {"eo-clean": GF.clean(eo, M["eo"], M["jlat"], 0.0, protect=GF.protected_latin)[0],
               "eo-gate": GF.clean(eo, M["eo"], M["jlat"], 0.0, protect=GF.protected_latin, strict=True)[0]}
        for name, text in out.items():
            p = os.path.join(d, f"page-{n:04d}.{name}.txt")
            if os.path.exists(p):
                shutil.copy(p, os.path.join(d, f"page-{n:04d}.{name}.prejpn.txt"))
            open(p, "w", encoding="utf-8").write(text)
        rec.update(masked=len(jb), eo_words=len(eo.split()), gate_words=len(out["eo-gate"].split()))
    except Exception as e:
        rec.update(skipped="error", error=f"{type(e).__name__}: {e}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return d, rec


def main():
    global WORK
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root"); ap.add_argument("--pdfs", required=True); ap.add_argument("--items", required=True)
    ap.add_argument("--models", required=True, help="garbage-filter model dir (eo.json, jlat.json)")
    ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--work", default=None)
    a = ap.parse_args()
    WORK = a.work or os.path.join(os.path.dirname(os.path.abspath(a.root)), ".work-ocr-mask-jpn")
    os.makedirs(WORK, exist_ok=True)
    M = {k: GF.Model.load(json.load(open(os.path.join(a.models, k + ".json")))) for k in ("eo", "jlat")}
    items = set(a.items.lstrip("=").split(","))
    pdfs = {os.path.splitext(os.path.basename(l.strip()))[0]: l.strip() for l in open(a.pdfs) if l.strip()}
    jobs, refused = [], []
    for it in sorted(items):
        d = os.path.join(a.root, it)
        if os.path.exists(os.path.join(d, "MASK-JPN.json")):
            refused.append(it); continue
        for f in sorted(glob.glob(os.path.join(d, "page-*.jpn.json"))):
            j = json.load(open(f, encoding="utf-8"))
            if j.get("jpn_blocks"):
                jobs.append((d, pdfs[it], j["page"], M))
    if refused:
        print(f"refused (MASK-JPN.json exists, masked already): {', '.join(refused)}", flush=True)
    print(f"{len(jobs)} pages with Japanese blocks in {len(items) - len(refused)} items", flush=True)
    recs = {}
    with fut.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for d, rec in ex.map(do_page, jobs):
            recs.setdefault(d, []).append(rec)
    errs = 0
    for d, rr in recs.items():
        rr.sort(key=lambda r: r["page"]); errs += sum(1 for r in rr if r.get("skipped"))
        json.dump({"tool": "ocr-mask-jpn.py", "models": a.models, "pages": rr},
                  open(os.path.join(d, "MASK-JPN.json"), "w", encoding="utf-8"), indent=1)
        print(os.path.basename(d), f"{len(rr)} pages masked, {sum(r.get('gate_words', 0) for r in rr)} Esperanto words "
              f"kept for the gate, {sum(1 for r in rr if r.get('skipped'))} skipped", flush=True)
    print(f"page errors {errs}", flush=True)
    try:
        os.rmdir(WORK)
    except OSError:
        pass


if __name__ == "__main__":
    main()
