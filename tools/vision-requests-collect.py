#!/usr/bin/env python3
"""The OCR damage the dowse's readers named, collected as rows for ocr/VISION-REQUESTS.tsv (2026-10-27; the editor:
, on; the runbook D4b, whose request rows were written by hand until now).

    tools/vision-requests-collect.py --kept-tag TAGPREFIX [--kept-tag …] [--accuracy DATE] [--write]

Two inputs:
  - every dowse/<source>/UNDATED-KEPT.tsv row with the verdict PAĜO whose tag starts with a --kept-tag prefix and whose
    reason names OCR damage («OCR difektita», «misa», «nelegebla» …: dowse-undated.py's OCR_WORDS);
  - with --accuracy DATE, every dowse/<source>/accuracy-return-DATE.md row with a cell «OCR difektita», and the numbers a
    return lists under «vida legado», each line's locator taken from accuracy-sample-DATE.md.
One row a (locator key, PDF page), the lines and reasons of that page together; a page already in the file (any row) is
left out. The «what the OCR prints» field holds the readers' words, which quote it; «why» their judgement in short. Without
--write it prints the rows; with it, it appends them, ids VR-<today>-<n> after the file's last of the day. Ezri.

A page vision cannot help is left out too, and listed (failure map R156, 2026-11-30: 17 requests written on the Enciklopedio,
a typeset transcription, whose page prints what its text does): (a) an item the register has already called unreadable by
vision, born-digital or typeset (any row's status, by its locator key or its item name); (b) a page of the item's PDF
under sources/ that holds no image (`pdfimages -list` empty for that page), so its text is the typesetter's, not an OCR's."""
import argparse, csv, datetime, glob, importlib.util, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
VR = os.path.join(G, "ocr", "VISION-REQUESTS.tsv")
spec = importlib.util.spec_from_file_location("du", os.path.join(ROOT, "tools", "dowse-undated.py"))
DU = importlib.util.module_from_spec(spec); argv, sys.argv = sys.argv, ["x"]; spec.loader.exec_module(DU); sys.argv = argv
LOC = re.compile(r"([a-z0-9][a-z0-9.-]*), PDF (\d+)(?: \(prese ([^)]*)\))?(?:, l\. (\d+))?")

def item_names():
    k2n = {}
    with open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") as fh:
        for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"):
            if (r.get("key") or "").strip(): k2n[r["key"].strip()] = r["item"]
    return k2n

NO_VISION = re.compile(r"(?:not|cannot|can't|un)\s*(?:be\s*)?read(?:able)?\s+by\s+vision|born.digital|typeset", re.I)

def no_vision_items(rows, k2n):
    """Keys and item names the register has called unreadable by vision (R156): both forms, since rows use either."""
    out = set()
    for r in rows[1:]:
        if len(r) > 3 and any(NO_VISION.search(x) for x in r[9:]):
            out.update({r[2].strip(), r[3].strip(), k2n.get(r[2].strip(), "")})
    out.discard("")
    return out

_PDFS = None
def pdf_of(item):
    """The item's PDF under sources/ (three levels down at most, as tools/ocr-confusion-snippets.py finds it, skipping the
    .noindex caches and ocr-rendersearch); None unless exactly one."""
    global _PDFS
    if _PDFS is None:
        _PDFS = {}; src = os.path.join(G, "sources")
        for d, subs, files in os.walk(src):
            if d[len(src):].count(os.sep) >= 3: subs[:] = []
            subs[:] = [s for s in subs if not s.endswith(".noindex") and s != "ocr-rendersearch"]
            for f in files:
                if f.endswith(".pdf"): _PDFS.setdefault(f[:-4], []).append(os.path.join(d, f))
    hits = _PDFS.get(item, [])
    return hits[0] if len(hits) == 1 else None

def page_has_image(item, pdf):
    """True/False for the item's PDF page; None when the PDF or pdfimages is missing (then the page is kept)."""
    fp = pdf_of(item); tool = shutil.which("pdfimages")
    if not tool or not fp: return None
    try:
        out = subprocess.run([tool, "-list", "-f", str(pdf), "-l", str(pdf), fp], capture_output=True, text=True, timeout=60).stdout
    except (subprocess.SubprocessError, OSError):
        return None
    return any(re.match(r"\s*\d+\s+\d+\s", l) for l in out.splitlines())

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kept-tag", action="append", default=[]); ap.add_argument("--accuracy"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--heads", action="append", default=[], metavar="SOURCE:HEAD|HEAD…",
                    help="the lines of these heads in profiles/by-source/SOURCE-dowse.md: names the OCR garbles in every reading, "
                         "which the name ungarbler cannot fold (2026-10-27; the editor)")
    ap.add_argument("--heads-by", default="the name ungarbler", help="with --heads: where they were found, for «found by»")
    a = ap.parse_args()
    found = {}   # (key, pdf) -> {"printed", "lines": [], "words": [], "by": [], "reason"}
    def add(src, loc, why, by, reason="named by the reader as OCR damage (the brief's «Difektita OCR» rule)"):
        m = LOC.search(loc or "")
        if not m: return
        f = found.setdefault((m.group(1), int(m.group(2))), {"printed": m.group(3) or "", "lines": [], "words": [], "by": [], "src": src, "reason": reason})
        if m.group(4) and m.group(4) not in f["lines"]: f["lines"].append(m.group(4))
        f["words"].append(re.sub(r"\s+", " ", why).strip()); f["by"].append(by)
    for kp in sorted(glob.glob(os.path.join(G, "dowse", "*", "UNDATED-KEPT.tsv"))):
        src = kp.split(os.sep)[-2]
        for r in csv.reader((l for l in open(kp, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            if len(r) > 5 and r[3] == "PAĜO" and any(r[5].startswith(t) for t in a.kept_tag) and DU.OCR_WORDS.search(r[4]):
                add(src, r[0], r[4], f"the undated pass, tag {r[5]}: dowse/{src}/UNDATED-KEPT.tsv")
    if a.accuracy:
        for rp in sorted(glob.glob(os.path.join(G, "dowse", "*", f"accuracy-return-{a.accuracy}.md"))):
            src = rp.split(os.sep)[-2]
            sp = os.path.join(os.path.dirname(rp), f"accuracy-sample-{a.accuracy}.md")
            if not os.path.exists(sp): continue
            sample = {int(m.group(1)): m.group(2) for m in re.finditer(r"^(\d+)\. \(linio \d+\) (.*)$", open(sp, encoding="utf-8").read(), re.M)}
            t = open(rp, encoding="utf-8").read()
            nums = {}
            for row in re.finditer(r"^\|\s*(\d+)\s*\|(.*)\|\s*$", t, re.M):
                cells = [c.strip() for c in row.group(2).split("|")]
                if any(c.lower().startswith("ocr difektita") for c in cells[:-1]): nums[int(row.group(1))] = cells[-1]
            for m in re.finditer(r"vida legado[^:\n]*:([^\n]*)", t, re.I):
                for n in re.findall(r"\b(\d{1,2})\b", m.group(1)): nums.setdefault(int(n), m.group(1))
            for n, why in sorted(nums.items()):
                if n in sample:
                    loc = next((p.strip() for p in sample[n].split(" · ") if LOC.match(p.strip())), "")
                    add(src, loc, why or "OCR difektita", f"the accuracy check {a.accuracy}, line {n}: dowse/{src}/accuracy-return-{a.accuracy}.md")
    for spec_ in a.heads:
        src, _, hs = spec_.partition(":")
        want = {h.strip() for h in hs.split("|") if h.strip()}
        fp = os.path.join(G, "profiles", "by-source", f"{src}-dowse.md")
        for l in open(fp, encoding="utf-8"):
            m = re.match(r"- \$\$\$ (.+?) \$\$\$", l)
            if not m or m.group(1).strip() not in want: continue
            ps = l.rstrip("\n").split(" · ")
            loc = next((p.strip() for p in ps if LOC.match(p.strip())), "")
            anchor = ps[3].strip() if len(ps) > 3 else ""
            add(src, loc, f"the head as read «{m.group(1).strip()}»; the anchor «{anchor}»", f"{a.heads_by}: {src}",
                "a name the OCR misreads in every reading of it here; the name ungarbler finds no clean form to fold it to")
    have = set(); last = 0; today = datetime.date.today().isoformat()
    rows = [r for r in csv.reader(open(VR, encoding="utf-8"), delimiter="\t") if r]
    for r in rows[1:]:
        if len(r) > 4 and (m := re.match(r"\s*(\d+)", r[4])): have.add((r[2].strip(), int(m.group(1))))
        if r[0].startswith(f"VR-{today}-"): last = max(last, int(r[0].rsplit("-", 1)[1]))
    k2n = item_names(); new = []; skipped = []
    nov = no_vision_items(rows, k2n)
    for (key, pdf), f in sorted(found.items()):
        if (key, pdf) in have: continue
        item = k2n.get(key, key)
        if key in nov or item in nov:
            skipped.append(f"{key} PDF {pdf}: the register calls the item unreadable by vision"); continue
        if page_has_image(item, pdf) is False:
            skipped.append(f"{key} PDF {pdf}: the page holds no image (born-digital or typeset)"); continue
        last += 1
        words = " | ".join(dict.fromkeys(f["words"]))
        new.append([f"VR-{today}-{last}", today, key, k2n.get(key, key), f"{pdf}" + (f" (prese {f['printed']})" if f["printed"] else ""),
                    ", ".join(f["lines"]) or "?", words[:500], f["reason"],
                    "; ".join(dict.fromkeys(f["by"])), "requested", "held: no judgement until the vision text and the redowse"])
    for r in new: print("\t".join(r[:6]), "\n   ", r[6][:200])
    for s in skipped: print("   left out (R156):", s)
    print(f"{len(found)} pages named; {len(new)} new, {len(skipped)} left out as beyond vision, "
          f"{len(found) - len(new) - len(skipped)} already in the file")
    if a.write and new:
        with open(VR, "a", encoding="utf-8", newline="") as fh:
            csv.writer(fh, delimiter="\t", lineterminator="\n").writerows(new)
        print(f"appended {len(new)} rows to {os.path.relpath(VR, ROOT)}")

if __name__ == "__main__":
    main()
