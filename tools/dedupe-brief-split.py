#!/usr/bin/env python3
"""A dedupe brief too long for one legilo, cut in pieces by its pairs (2026-11-11; The British Esperantist's 396,000
characters were cut by hand into four on 2026-11-11; Esperanto (UEA)'s 612,000 the reason to make it a tool).

    tools/dedupe-brief-split.py SOURCE TAG [--pieces N | --max-chars C] [--write]

Reads dowse/SOURCE/dedupe-brief-TAG.md (as `harvest-facts.py --dedupe-brief` writes it: a head, «## La paroj», then one
«### P‹n› · …» section a pair). Writes dowse/SOURCE/dedupe-brief-TAG-p1.md … -pN.md (create-only): each the head with
its title marked «parto K el N: Pa–Pb» and a provenance line, then its pairs, the numbers the whole brief's; and
dowse/SOURCE/workflow-dedupe-TAG-pieces.json, the readers for tools/workflows/carney-readers.js, each filed as
dedupe-return-TAG-pK.md. After the run: an agents table naming the pieces, `dowse-file-returns.py`, then the pieces
joined into dedupe-return-TAG.md (one agents line with that destination: the tool joins the pieces when they are all
there). Default --max-chars 90000. Without --write, the plan. Ezri."""
import argparse, json, math, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("source"); ap.add_argument("tag")
    ap.add_argument("--pieces", type=int); ap.add_argument("--max-chars", type=int, default=90000)
    ap.add_argument("--write", action="store_true"); a = ap.parse_args()
    D = os.path.join(G, "dowse", a.source); bp = os.path.join(D, f"dedupe-brief-{a.tag}.md")
    t = open(bp, encoding="utf-8").read()
    i = t.index("\n## La paroj\n") + len("\n## La paroj\n")
    head, rest = t[:i], t[i:]
    pairs = re.split(r"(?m)^(?=### P\d+ · )", rest)
    lead, pairs = pairs[0], [p for p in pairs[1:] if p.strip()]
    n = a.pieces or max(1, math.ceil(len(rest) / a.max_chars))
    per = math.ceil(len(pairs) / n)
    chunks = [pairs[k:k + per] for k in range(0, len(pairs), per)]
    n = len(chunks)
    title = head.split("\n", 1)[0]; body = head.split("\n", 1)[1]
    readers = []
    for k, ch in enumerate(chunks, 1):
        lo = re.match(r"### P(\d+)", ch[0]).group(1); hi = re.match(r"### P(\d+)", ch[-1]).group(1)
        txt = (f"{title}, parto {k} el {n}: P{lo}–P{hi}\n\n`[Ezri, tools/dedupe-brief-split.py: piece {k} of {n} of "
               f"dedupe-brief-{a.tag}.md, the pairs P{lo}–P{hi} only (the whole, {len(t):,} characters, too long for one "
               f"legilo); the numbers are the whole brief's. The returns are joined into dedupe-return-{a.tag}.md by "
               f"tools/dowse-file-returns.py.]`\n" + body + lead + "".join(ch))
        out = os.path.join(D, f"dedupe-brief-{a.tag}-p{k}.md")
        print(f"p{k}: P{lo}–P{hi}, {len(ch)} pairs, {len(txt):,} characters")
        readers.append({"label": f"geniza/dowse/{a.source}/dedupe-return-{a.tag}-p{k}.md",
                        "prompt": f"Read the brief {out} and carry out the task it gives, section «La briefo». Your final message is the report it asks for."})
        if a.write:
            if os.path.exists(out): sys.exit("exists: " + out)
            open(out, "x", encoding="utf-8").write(txt)
    if a.write:
        wp = os.path.join(D, f"workflow-dedupe-{a.tag}-pieces.json")
        if os.path.exists(wp): sys.exit("exists: " + wp)
        json.dump({"readers": readers}, open(wp, "x", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", os.path.relpath(wp, ROOT))

if __name__ == "__main__":
    main()
