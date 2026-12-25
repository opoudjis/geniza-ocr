#!/usr/bin/env python3
r"""ocr-c7c-resort-list — the pages a G1 image sort must see again after a C7c re-run: judged before, read anew since.

    python3 tools/ocr-c7c-resort-list.py --items @<batch-dir>/ITEMS.txt[,@…] --since <file or YYYY-MM-DDTHH:MM> --out <tsv>

WHY (2026-12-11, the re-run runbook's check, CHECK 4): `tools/ocr-g1-sort-build.py` never re-sends a page that an earlier
sort judged, and the ledger takes the last verdict; so a page called LOST before C7c re-cut its columns would stay LOST in
the ledger and in the line, whatever the new reading says. This lists those pages, for the build's `--list … --force`.

A page is listed when (a) it has a row in some `geniza/ocr/runs/OCR-G1-SORT-KEY-*.tsv`, and (b) some reading or marker of
it in `sources/ocr-rendersearch/<item>/` (`page-NNNN*.txt`, `.setoff`, `.blank`) is newer than --since. --since is a file
(its modification time: for a C7c re-run, `<batch-dir>/C7C.pid`, written at launch) or a local time.
Pages judged before and NOT read anew keep their verdict; pages never judged reach the ordinary build.

WRITE-SET: --out only (refused if it exists). Prints counts per item.
"""
import argparse, datetime, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza")
R = os.path.join(G, "sources", "ocr-rendersearch")
PG = re.compile(r"page-(\d+)\.")


def items(spec):
    out = set()
    for x in spec.split(","):
        x = x.strip()
        if x.startswith("@"):
            out |= {l.strip() for l in open(x[1:], encoding="utf-8") if l.strip() and not l.startswith("#")}
        elif x:
            out.add(x)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", required=True); ap.add_argument("--since", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--root", default=R)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"--out exists: {a.out}")
    since = (os.path.getmtime(a.since) if os.path.exists(a.since)
             else datetime.datetime.fromisoformat(a.since).timestamp())
    want = items(a.items)
    judged = {}
    for k in glob.glob(os.path.join(G, "ocr", "runs", "OCR-G1-SORT-KEY-*.tsv")):
        for l in open(k, encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 4 and f[2] in want and f[3].isdigit():
                judged.setdefault(f[2], set()).add(int(f[3]))
    rows = []
    for it in sorted(judged):
        d = os.path.join(a.root, it); new = set()
        for g in ("page-*.txt", "page-*.setoff", "page-*.blank"):
            for f in glob.glob(os.path.join(d, g)):
                m = PG.match(os.path.basename(f))
                if m and os.path.getmtime(f) > since:
                    new.add(int(m.group(1)))
        hit = sorted(judged[it] & new)
        print(f"{it}\tjudged {len(judged[it])}\tread anew {len(hit)}")
        rows += [(it, p) for p in hit]
    with open(a.out, "x", encoding="utf-8") as fh:
        fh.write("".join(f"{it}\t{p}\n" for it, p in rows))
    print(f"{len(rows)} pages to {a.out}")


if __name__ == "__main__":
    main()
