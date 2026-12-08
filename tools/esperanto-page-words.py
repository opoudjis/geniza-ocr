#!/usr/bin/env python3
"""esperanto-page-words — each page's Esperanto words, for `dowse-brief-fill.py --propose-ranges --words-from` (the dowse
runbook, step 3; built 2026-12-08 by Miles from the scratch count of 2026-11-29, the editor).

    python3 tools/esperanto-page-words.py SOURCE --out FILE [--rate R]
    python3 tools/esperanto-page-words.py --calibrate TEXT [TEXT ...]

WHY. A bi-script text's other script is read as Latin-letter noise (Meĵdunarodnij Jazik's Russian, the SEU Bulteno's), and
the noise counts as words, so the readers' ranges came out three or ten times too many (the editor 2026-11-29 13:4x). The ranges are cut on the Esperanto words alone.

WHAT. For every text of dowse/SOURCE/brief-config.json, page by page («=== page N ===»): the words of four letters or more
(runs of letters, lowercased) found in tools/lexicons/esperanto.txt, divided by R, the share such words make of a clean
Esperanto text (default 0.434, *Esperanto Triumfonta*'s, 2026-11-29), rounded, and never more than the page's own words.
Writes a TSV «stem, pdf, esperanto_words, text_words» (FILE; a bare name goes into dowse/SOURCE/), refusing a file that is
there already, and prints the pages, the Esperanto share, the median page and the pages over 0.8 and under 0.2.
--calibrate prints R for clean Esperanto texts (their counted words over all their words), to set --rate for another kind.

Checked against the scratch count's two files: the same count on 92% of MJ's 2,023 pages and 71% of the Bulteno's 960, the
rest within a few words (the scratch script's tokens differed slightly; its own text is lost).
READS the texts and the lexicon; WRITES only FILE.
"""
import json, os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
LEX = os.path.join(ROOT, "tools", "lexicons", "esperanto.txt")
WORD = re.compile(r"[^\W\d_]+")


def counted(text, lex):
    return sum(1 for w in WORD.findall(text) if len(w) >= 4 and w.lower() in lex)


def pages(path):
    t = open(path, encoding="utf-8").read()
    pc = re.split(r"^=== (?:page|¶) (\d+) ===[ \t]*$", t, flags=re.M)
    return [(int(pc[i]), pc[i + 1]) for i in range(1, len(pc) - 1, 2)]


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    lex = set(open(LEX, encoding="utf-8").read().split())
    if a[0] == "--calibrate":
        if len(a) < 2: sys.exit(__doc__)
        n = w = 0
        for f in a[1:]:
            t = open(f, encoding="utf-8").read()
            n += counted(t, lex); w += len(t.split())
            print(f"  {os.path.basename(f)}: {counted(t, lex)} of {len(t.split())} words")
        if not w: sys.exit(f"refusing: no words in {' '.join(a[1:])}")
        print(f"rate {n / w:.3f} ({n} of {w} words)")
        return
    if "--out" not in a: sys.exit("refusing: no --out FILE\n" + __doc__)
    s = a[0]
    out = a[a.index("--out") + 1]
    if os.sep not in out: out = os.path.join(G, "dowse", s, out)
    rate = float(a[a.index("--rate") + 1]) if "--rate" in a else 0.434
    cf = os.path.join(G, "dowse", s, "brief-config.json")
    if not os.path.exists(cf): sys.exit(f"refusing: no dowse/{s}/brief-config.json")
    if os.path.exists(out): sys.exit(f"refusing: {out} is there already; give a new name")
    rows = []
    for x in json.load(open(cf, encoding="utf-8"))["texts"]:
        stem = os.path.basename(x)[:-4]
        for p, t in pages(os.path.join(G, x)):
            tw = len(t.split())
            rows.append((stem, p, min(tw, round(counted(t, lex) / rate)), tw))
    if not rows: sys.exit(f"refusing: no «=== page N ===» in dowse/{s}'s texts")
    with open(out, "x", encoding="utf-8") as f:
        f.write("stem\tpdf\tesperanto_words\ttext_words\n")
        for r in rows: f.write("\t".join(map(str, r)) + "\n")
    ew, tw = sum(r[2] for r in rows), sum(r[3] for r in rows)
    sh = [r[2] / r[3] for r in rows if r[3]]
    print(f"{len(rows)} pages, {ew:,} Esperanto words of {tw:,} ({ew / tw:.0%}); the median page {statistics.median(sh):.0%};"
          f" {sum(1 for x in sh if x > 0.8)} pages over 0.8, {sum(1 for x in sh if x < 0.2)} under 0.2 (rate {rate})")
    print(f"written: {out}")


if __name__ == "__main__":
    main()
