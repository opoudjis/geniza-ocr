#!/usr/bin/env python3
r"""ocr-jpn — JAPANESE text on the pages that carry it, as a reading of its own (the Japanese route, cupel24b).

    tools/ocr-jpn.py <root> --pdfs <list> --items <glob> --out-jpn <dir> [--jobs 6] [--work <dir>]
    e.g. tools/ocr-jpn.py $R --pdfs <NEW list> --items 'ANNO_e7q_*' --out-jpn $G/sources/ocr-rendersearch-jpn

WHY (the editor 2026-11-20 10:1x, the route built before cupel24b runs; the measurement and the proposed route:
`geniza/ocr/method/JAPANESE-ROUTE-MEASUREMENT-2026-11-20.md`). *Japana Esperantisto* (1906-1916, 45 ANNO PDFs) prints
Japanese beside Esperanto: on the three measured issues three pages in four carry some Japanese and most pages are mixed,
so the sort is by block, not by page. The Latin reading turns the Japanese into junk; the Japanese reading, kept apart,
is PRESENCE ONLY for names (about 79% of characters right, names about one in three: the measurement, step 3).

HOW, per page, on the model of `tools/ocr-kat-hye.py` (the same psm 3 blocks of the epo+eng reading, the same gutter
split of `tools/ocr-layout-mixed.py`, blocks of 1% of the page or more): each block read at psm 6 with `jpn`; where han
and kana make SHARE (30%) or more of that reading's characters, also with `epo` (psm 6) and `jpn_vert` (psm 5). The block
is JAPANESE if the jpn mean word confidence is MIN_CONF (40) or more and MARGIN (8) points above epo; where jpn_vert
beats jpn by MARGIN (a block set in columns: on the measured issues, advertisements only) the vertical reading is kept
instead. The share test is needed: the jpn model reads Latin print at about 70, so its confidence alone does not sort.
Other blocks are left to the Esperanto passes (`tools/ocr-mask-jpn.py` blanks the Japanese blocks for the gate).

WRITES per page `page-NNNN.jpn.json` (always; marks it done, so a killed run resumes): each block's box, area, the three
confidences, the han and kana share, its script; `jpn_blocks`, and `jpn_area`, the Japanese blocks' share of the page's
text-block area (read by `tools/ocr_second_scripts.py`). Where Japanese blocks exist, `page-NNNN.jpn.txt` holding only
them, in layout order. Per item, `<out-jpn>/<item>.txt` in the combined files' format — a SIBLING folder of
`ocr-rendersearch/`, as `ocr-rendersearch-kat/`, so no `*.txt` lister counts it as items. The crops are cut in --work
(default `<out-jpn>/.work-ocr-jpn/`, emptied as it goes), not in $TMPDIR: inside the sandbox Tesseract cannot open files
under /tmp/claude-* (found 2026-11-20). Threads, not processes: the work is Tesseract subprocesses, and the sandbox
refuses a process pool's semaphore check. Nothing existing is touched; the Esperanto reading stays as it is.
"""
import os, re, sys, glob, json, argparse, subprocess, tempfile, shutil, statistics, importlib.util
import concurrent.futures as fut
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cupel_progress as CP   # CU19: --progress
os.environ.setdefault("OMP_THREAD_LIMIT", "1")
from ocr_page_images import page_images
_spec = importlib.util.spec_from_file_location("lm", os.path.join(HERE, "ocr-layout-mixed.py"))
lm = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(lm)
Image.MAX_IMAGE_PIXELS = None
MIN_CONF, MARGIN, SHARE = 40, 8, 0.30
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿々〆ヵヶ]")
WORK = None


def read(img, lang, psm):
    # stderr decoded leniently: Tesseract's error lines can quote an image's bytes (2026-11-20)
    out = subprocess.run(["tesseract", img, "-", "-l", lang, "--psm", str(psm), "tsv"], capture_output=True,
                         encoding="utf-8", errors="replace").stdout
    ws = [f for f in (r.split("\t") for r in out.splitlines()[1:]) if len(f) == 12 and f[0] == "5" and f[11].strip()]
    if not ws:
        return 0.0, ""
    lines = {}
    for f in ws:
        lines.setdefault((f[2], f[3], f[4]), []).append(f[11])
    return statistics.mean(float(f[10]) for f in ws), "\n".join(" ".join(v) for v in lines.values())


def share_of(text):
    chars = len(re.sub(r"\s", "", text))
    return len(CJK.findall(text)) / chars if chars else 0.0


def do_page(job):
    d, pdf, n = job
    done = os.path.join(d, f"page-{n:04d}.jpn.json")
    rec = {"page": n}
    work = tempfile.mkdtemp(prefix="ocrjpn-", dir=WORK)
    try:
        img = page_images(pdf, work, jobs=1, pages=[n]).get(n)
        if not img:
            rec["skipped"] = "no image"
        else:
            im = Image.open(img)
            if im.mode not in ("1", "L", "RGB"):
                im = im.convert("RGB")
            W, H = im.size; ink = np.asarray(im.convert("L")) < 128
            boxes, nl = {}, {}
            for row in lm.ocr(img, "epo+eng", 3).splitlines()[1:]:
                f = row.split("\t")
                if len(f) == 12 and f[0] == "5" and f[11].strip():
                    b = int(f[2]); l, t, w, h = map(int, f[6:10])
                    x = boxes.setdefault(b, [l, t, l + w, t + h])
                    x[0], x[1], x[2], x[3] = min(x[0], l), min(x[1], t), max(x[2], l + w), max(x[3], t + h)
                    nl.setdefault(b, set()).add((f[3], f[4]))
            parts = {}
            for b, bx in boxes.items():
                g = lm.gutter(ink, bx, W, H) if len(nl[b]) >= 5 else None
                if g:
                    parts[(b, 0)] = [bx[0], bx[1], g, bx[3]]; parts[(b, 1)] = [g, bx[1], bx[2], bx[3]]
                else:
                    parts[(b, 0)] = bx
            blocks, texts, area_all, area_jpn = [], [], 0, 0
            for k in sorted(parts):
                l, t, r, b = parts[k]
                area = (r - l) * (b - t)
                if area < 0.01 * W * H:
                    continue
                area_all += area
                crop = os.path.join(work, f"b{k[0]}-{k[1]}.png")
                im.crop((max(0, l - 8), max(0, t - 8), min(W, r + 8), min(H, b + 8))).save(crop)
                jc, jt = read(crop, "jpn", 6); sh = share_of(jt)
                ec = vc = None; script = None; text = jt; vertical = False
                if sh >= SHARE:
                    ec, _ = read(crop, "epo", 6); vc, vt = read(crop, "jpn_vert", 5)
                    if vc >= MIN_CONF and vc >= jc + MARGIN and vc >= ec + MARGIN and share_of(vt) >= SHARE:
                        script, text, vertical = "jpn", vt, True
                    elif jc >= MIN_CONF and jc >= ec + MARGIN:
                        script = "jpn"
                blocks.append({"block": list(k), "box": [l, t, r, b], "area": round(area / (W * H), 4),
                               "jpn": round(jc, 1), "epo": None if ec is None else round(ec, 1),
                               "jpn_vert": None if vc is None else round(vc, 1), "share": round(sh, 2),
                               "script": script, "vertical": vertical})
                if script:
                    area_jpn += area; texts.append(text)
            rec.update(blocks=blocks, jpn_blocks=len(texts),
                       jpn_area=round(area_jpn / area_all, 3) if area_all else 0.0)
            p = os.path.join(d, f"page-{n:04d}.jpn.txt")
            if texts:
                open(p, "w", encoding="utf-8").write("\n\n".join(texts) + "\n")
            elif os.path.exists(p):
                os.remove(p)
    except Exception as e:
        rec = {"page": n, "skipped": "error", "error": f"{type(e).__name__}: {e}"}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    json.dump(rec, open(done, "w", encoding="utf-8"), ensure_ascii=False)
    return d, rec


def companions(dirs, out):
    os.makedirs(out, exist_ok=True); items = pages = 0
    for d in dirs:
        stem = os.path.basename(d); body = []
        for f in sorted(glob.glob(os.path.join(d, "page-*.jpn.txt")),
                        key=lambda p: int(re.search(r"page-(\d+)\.", p).group(1))):
            n = int(re.search(r"page-(\d+)\.", f).group(1))
            body.append(f"=== page {n} ===\n{open(f, encoding='utf-8').read().rstrip()}\n")
        target = os.path.join(out, stem + ".txt")
        if body:
            open(target, "w", encoding="utf-8").write("\n" + "\n".join(body)); items += 1; pages += len(body)
        elif os.path.exists(target):
            os.remove(target)
    return items, pages


def main():
    global WORK
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root"); ap.add_argument("--pdfs", required=True); ap.add_argument("--items", required=True)
    ap.add_argument("--out-jpn", required=True)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--work", default=None, help="where the block crops are cut (default <out-jpn>/.work-ocr-jpn)")
    ap.add_argument("--progress", default=None, help="rule 0 (CU19, 2026-12-17): rewrite this PROGRESS.txt every minute and "
                    "every 25 pages (cupel_progress.Progress; a .log beside it); the pages already done are not counted")
    a = ap.parse_args()
    WORK = a.work or os.path.join(a.out_jpn, ".work-ocr-jpn"); os.makedirs(WORK, exist_ok=True)
    pdfs = {os.path.splitext(os.path.basename(l.strip()))[0]: l.strip() for l in open(a.pdfs) if l.strip()}
    dirs = [d for d in sorted(glob.glob(os.path.join(a.root, a.items))) if os.path.isdir(d) and os.path.basename(d) in pdfs]
    jobs = []
    for d in dirs:
        for p in glob.glob(os.path.join(d, "page-*.txt")):
            m = re.fullmatch(r"page-(\d+)\.txt", os.path.basename(p))
            if m and not os.path.exists(os.path.join(d, f"page-{int(m.group(1)):04d}.jpn.json")):
                jobs.append((d, pdfs[os.path.basename(d)], int(m.group(1))))
    print(f"{len(dirs)} items · {len(jobs)} pages to do", flush=True)
    P = CP.Progress(a.progress, "ocr-jpn", len(jobs), 0, 25) if a.progress else None
    with fut.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for i, (d, rec) in enumerate(ex.map(do_page, jobs), 1):
            if P: P.tick()
            if i % 25 == 0 or i == len(jobs):
                print(f"{i} of {len(jobs)} pages", flush=True)
    ji, jp = companions(dirs, a.out_jpn)
    recs = [json.load(open(f, encoding="utf-8")) for d in dirs for f in glob.glob(os.path.join(d, "page-*.jpn.json"))]
    errs = sum(1 for r in recs if r.get("skipped") == "error")
    vert = sum(1 for r in recs for b in r.get("blocks", []) if b.get("vertical"))
    heavy = sum(1 for r in recs if r.get("jpn_area", 0) >= 0.25)
    line = (f"Japanese: {ji} items, {jp} pages ({heavy} a quarter or more Japanese) · vertical blocks {vert} · "
            f"page errors {errs}")
    if P: P.finish(line)
    print(line, flush=True)
    try:
        os.rmdir(WORK)
    except OSError:
        pass


if __name__ == "__main__":
    main()
