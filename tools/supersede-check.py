#!/usr/bin/env python3
"""supersede-check.py: who is on each page, before and after (Miles, 2026-11-27; the editor). Kausch's Lised Volapükanas Tala 1901 was re-read by tool on 2026-11-17 (commit
339dad67d), the legiloj' 727 lines superseded by 737: the totals looked fine, and 189 of the legiloj' 466 people-pages
were in no line of the tool's. A count is no check; the people on each page are.

    python3 tools/supersede-check.py FACTS-FILE [--rev REV] [--item ITEM] [--write OUT.md]

FACTS-FILE: a facts file under profiles/by-source/ (its name). REV: the version before (a git revision; default HEAD),
against the working tree. ITEM: only the lines citing that item key. For each (page, person) of the version before: on
the same page now; a near spelling there (one name within the other, or 75% alike); the person on another page; else
MISSING. Exit 1 if any is MISSING, so a tool re-run that supersedes readers' lines stops before it is filed; --write
lists every MISSING person-page with its old line (create-only)."""
import argparse, collections, difflib, os, re, subprocess, sys, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BS = "published/heterophony-resources/geniza/profiles/by-source/"
LOC = re.compile(r"([\w.\-]+), (?:PDF |¶ ?)(\d+)")
def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
def rows(text, item):
    out = []
    for l in text.split("\n"):
        if not l.startswith("- $$$"): continue
        m = re.match(r"- \$\$\$ ([^$]+?) \$\$\$", l); lc = LOC.search(l)
        if not m or not lc or (item and lc.group(1) != item): continue
        out.append((lc.group(1), int(lc.group(2)), " ".join(fold(re.sub(r"\(.*", "", m.group(1))).split()), l))
    return out
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file"); ap.add_argument("--rev", default="HEAD"); ap.add_argument("--item"); ap.add_argument("--write")
    a = ap.parse_args()
    if a.write and os.path.exists(a.write): sys.exit(f"refusing: {a.write} exists")
    old = rows(subprocess.run(["git", "-C", ROOT, "show", f"{a.rev}:{BS}{a.file}"], capture_output=True, text=True, check=True).stdout, a.item)
    new = rows(open(os.path.join(ROOT, BS, a.file), encoding="utf-8").read(), a.item)
    pg, anywhere = collections.defaultdict(set), set()
    for it, p, w, _ in new: pg[(it, p)].add(w); anywhere.add((it, w))
    cnt, miss, seen = collections.Counter(), [], set()
    for it, p, w, l in old:
        if (it, p, w) in seen: continue
        seen.add((it, p, w))
        if w in pg[(it, p)]: cnt["on the same page"] += 1
        elif any(x in w or w in x or difflib.SequenceMatcher(None, x, w).ratio() >= 0.75 for x in pg[(it, p)]): cnt["a near spelling there"] += 1
        elif (it, w) in anywhere: cnt["on another page"] += 1
        else: cnt["MISSING"] += 1; miss.append((it, p, w, l))
    print(f"{a.file} ({a.rev} → the working tree{', item ' + a.item if a.item else ''}): {len(old)} lines before, {len(new)} now; "
          f"{len(seen)} person-pages before: " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()))
    for it, p, w, l in miss[:20]: print(f"  MISSING {it} p. {p}: {w}")
    if a.write:
        with open(a.write, "w", encoding="utf-8") as fh:
            fh.write(f"# supersede-check: {a.file}, {a.rev} against the working tree\n\n" + "\n".join(f"- {k}: {v}" for k, v in cnt.most_common()) + "\n\n")
            fh.write("".join(f"- {it} p. {p} · {w} · `{l[:300]}`\n" for it, p, w, l in miss))
    return 1 if miss else 0
if __name__ == "__main__": sys.exit(main())
