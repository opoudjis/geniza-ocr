#!/usr/bin/env python3
"""The editor's finds never made into facts lines (2026-12-07 23:2x, the editor, of Emeric's 1917 rescue and Avilov after 1923): every per-source file in profiles/by-source/ with no facts line («- $$$»), and the web folders of
sources/ named for one of the people of the current smelt tag that no per-source file cites. The first run (2026-12-07 23:2x,
from Ezri's scratch): 21 per-source files with no facts line, 16 web folders cited by none, most of them portraits.

    tools/undowsed-finds.py [--tag 2026-11-16s]

Files and folders read and found to hold no new fact, or hand-dowsed elsewhere, are listed in profiles/UNDOWSED-CHECKED.tsv
(name, checked, by, why) and left out of the print (Miles, 2026-12-08, the audit's first pass; its hand lines in
profiles/by-source/undowsed-finds-hand-lines-2026-12-08-dowse.md).

Read-only: prints only. Ezri, 2026-12-07 (moved from scratch to tools 2026-12-08, the editor)."""
import argparse, glob, os

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(HERE), "published", "heterophony-resources", "geniza")
CHECKED = os.path.join(G, "profiles", "UNDOWSED-CHECKED.tsv")   # read and checked: name, checked, by, why (Miles, 2026-12-08)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="2026-11-16s", help="the smelt tag whose people name the web folders to look for")
    a = ap.parse_args()
    stems = sorted(f.split(os.sep)[-2] for f in glob.glob(os.path.join(G, "smelt", "*", f"S4-LABELLED-{a.tag}.md")))
    checked = set()
    if os.path.exists(CHECKED):
        for row in open(CHECKED, encoding="utf-8").read().split("\n")[1:]:
            if row.strip(): checked.add(row.split("\t")[0])
    nofacts, cited, held = [], "", 0
    for f in sorted(glob.glob(os.path.join(G, "profiles", "by-source", "*.md"))):
        t = open(f, encoding="utf-8", errors="replace").read()
        cited += t
        if "- $$$" in t or "- ⏸ $$$" in t: continue
        if os.path.basename(f) in checked: held += 1; continue
        nofacts.append((os.path.basename(f), len(t)))
    print(len(nofacts), "per-source files with no facts line (characters, file):")
    for b, l in nofacts: print(f"  {l:7} {b}")
    print()
    print(f"web folders named for a person of the {len(stems)} of {a.tag}, cited by no per-source file:")
    for d in sorted(os.listdir(os.path.join(G, "sources"))):
        if not d.startswith("web-"): continue
        who = [s for s in stems if s.split("-")[-1] in d]
        if who and d not in cited:
            if d in checked: held += 1; continue
            print("  ", d, "->", ", ".join(who))
    print()
    print(held, "files and folders left out as read and checked (profiles/UNDOWSED-CHECKED.tsv)")


if __name__ == "__main__":
    main()
