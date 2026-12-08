#!/usr/bin/env python3
"""page-read.py: the OCR text around the lines of a review, many rows in one run, read-only (the sinter's page reads, 2026-11-08;
the editor 23:2x). It replaces the
session scripts page_read.py, grep_issues.py, unclear_build.py and heads_unclear_build.py.

    python3 tools/page-read.py LOC [LOC …] [--pattern REGEX] [--around N]
    python3 tools/page-read.py --rows FILE.tsv [--col locator] [--quote-col evidence] [--label-cols id,person] [--out FILE.md]
    python3 tools/page-read.py --grep GLOB REGEX [--max 40]

LOC is a fact line's locator, «ITEM, PDF N (prese …), l. M» or «ITEM, ¶ N», or the short form «ITEM:PDF[:LINE]».
- With a line number: the lines M-N … M+N of the item's OCR text (--around, default 18).
- With a page only: that page's lines from its «=== page N ===» mark (at most 70), or with --pattern only the matching lines,
  2 around each.
- With «¶ N» (an unpaged text): around the first place the row's quoted words occur («…» in --quote-col), else the paragraph count.
The item's text: `OCR-ITEM-KEYS.tsv` (item → key) gives `sources/ocr-preferred/<key>.txt`; else a file in sources/ocr-preferred/,
then anywhere under sources/, whose name normalised («.», «_», « » → «-», lower case) is the item's.
--rows: a TSV with a header; each row gets a heading from --label-cols and its context. --out writes a review document
(create-only), for a legilo to read whole; without it the text is printed.
--grep: every line matching REGEX in sources/ocr-preferred/GLOB.txt, with its file and page (cut to 170 characters, --max a file).
Nothing is written but --out. Each text file is read once in a run."""
import argparse, csv, glob, os, re, sys

G = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "published", "heterophony-resources", "geniza")
S = os.path.join(G, "sources")

def norm(s): return re.sub(r"[ ._]", "-", s.lower())

_idx, _cache = None, {}
def index():
    global _idx
    if _idx is None:
        _idx = {}
        for p in glob.glob(f"{S}/ocr-preferred/*.txt") + glob.glob(f"{S}/**/*.txt", recursive=True):
            _idx.setdefault(norm(os.path.basename(p)[:-4]), p)
        kp = os.path.join(G, "OCR-ITEM-KEYS.tsv")
        if os.path.exists(kp):
            for r in open(kp, encoding="utf-8").read().splitlines():
                f = r.split("\t")
                if len(f) >= 2 and not r.startswith("#") and os.path.exists(f"{S}/ocr-preferred/{f[0]}.txt"):
                    _idx[norm(f[1])] = f"{S}/ocr-preferred/{f[0]}.txt"
    return _idx

def text(item):
    p = index().get(norm(item))
    if p and p not in _cache: _cache[p] = open(p, encoding="utf-8", errors="replace").read().splitlines()
    return p, _cache.get(p)

LOC = re.compile(r"(?P<item>.+?), (?:PDF (?P<pdf>\d+)(?: \([^)]*\))?(?:, l\. (?P<ln>\d+))?|¶ (?P<par>\d+))")
def parse(loc):
    if ":" in loc and ", " not in loc:
        item, pdf, *ln = loc.split(":")
        return item, pdf, (ln[0] if ln else None), None
    m = LOC.match(loc.strip())
    if not m: return None
    return m.group("item").strip(), m.group("pdf"), m.group("ln"), m.group("par")

def context(loc, quote="", pattern=None, around=18):
    p = parse(loc)
    if not p: return f"(not a locator: {loc})"
    item, pdf, ln, par = p
    path, T = text(item)
    if not T: return f"(no text file for {item})"
    marks = [i for i, x in enumerate(T) if x.startswith("=== page ")]
    if ln:
        k = int(ln); rng = range(max(0, k - around - 1), min(len(T), k + around))
    elif pdf:
        pg = [i for i in marks if T[i].strip() == f"=== page {pdf} ==="]
        if not pg: return f"(page {pdf} not marked in {os.path.basename(path)}, {len(marks)} pages)"
        a = pg[0]; b = next((i for i in marks if i > a), len(T))
        if pattern:
            pat = re.compile(pattern, re.I); keep = []
            for i in (i for i in range(a, b) if pat.search(T[i])):
                keep += [j for j in range(max(a, i - 2), min(b, i + 3)) if j not in keep]
            rng = keep
        else: rng = range(a, min(b, a + 70))
    else:
        q = re.search(r"«([^»]{8,})", quote or "")
        w = re.split(r"…|\.\.\.", q.group(1))[-1].strip()[:24] if q else ""
        hits = [i for i, x in enumerate(T) if w and w in x]
        if not hits: return f"(¶ {par}: «{w}» not found in {os.path.basename(path)})"
        k = hits[0]; rng = range(max(0, k - around), min(len(T), k + around))
    return f"  [{os.path.basename(path)}]\n" + "\n".join(f"    {j+1}: {T[j][:240]}" for j in rng)

def grep(globpat, rx, mx):
    pat = re.compile(rx)
    for p in sorted(glob.glob(f"{S}/ocr-preferred/{globpat}.txt")):
        n, pg = 0, "?"
        for i, x in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if x.startswith("=== page"): pg = x.strip()[4:-4]
            if pat.search(x):
                n += 1
                if n <= mx: print(f"{os.path.basename(p)[:-4]} | {pg} | l.{i}: {x.strip()[:170]}")
        if n > mx: print(f"{os.path.basename(p)[:-4]} | … {n - mx} more")

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("loc", nargs="*")
    ap.add_argument("--pattern"); ap.add_argument("--around", type=int, default=18)
    ap.add_argument("--rows"); ap.add_argument("--col", default="locator"); ap.add_argument("--quote-col", default="evidence")
    ap.add_argument("--label-cols", default=""); ap.add_argument("--out")
    ap.add_argument("--grep", nargs=2, metavar=("GLOB", "REGEX")); ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args()
    if a.grep: return grep(a.grep[0], a.grep[1], a.max)
    out = []
    if a.rows:
        R = list(csv.DictReader(open(a.rows, encoding="utf-8"), delimiter="\t"))
        if R and a.col not in R[0]: sys.exit(f"no column «{a.col}» in {a.rows}: {list(R[0])}")
        labels = [c for c in a.label_cols.split(",") if c]
        for n, r in enumerate(R, 1):
            head = " · ".join(r.get(c, "") for c in labels) or f"row {n}"
            out.append(f"## {head}: {r[a.col]}\n\n{context(r[a.col], r.get(a.quote_col, ''), a.pattern, a.around)}\n")
    for loc in a.loc:
        out.append(f"## {loc}\n\n{context(loc, '', a.pattern, a.around)}\n")
    txt = "\n".join(out)
    miss = sum(txt.count(k) for k in ("(no text file", "not marked in", "not found in", "(not a locator"))
    if a.out:
        with open(a.out, "x", encoding="utf-8") as fh: fh.write(txt)
        print(f"wrote {a.out}: {len(out)} rows, {len(txt)} characters, {miss} without their text")
    else:
        print(txt); print(f"-- {len(out)} rows, {miss} without their text", file=sys.stderr)

if __name__ == "__main__":
    main()
