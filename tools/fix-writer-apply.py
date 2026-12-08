#!/usr/bin/env python3
"""The fix writers' lines into the settings (2026-11-11; the editor, to the 389 accuracy fixes of the chains
harvest-2026-11-11b and -11c): each «RIPARO» line of dowse/<source>/fix-writer-return-DATE.md becomes a «replace_lines»
entry [anchor, new line, return] of the source's facts-config.json, each «FORIGU» a «drop_keys» entry; «RESTU» is left.

    tools/fix-writer-apply.py SOURCE… [--date YYYY-MM-DD] [--write]

An entry is made only where its anchor is found in exactly one fact line («- $$$») of the source's returns (the settings'
«returns»), where the new line keeps the old line's head NAME, and where no «replace_lines» entry has the same anchor;
every other is listed, for the dowser, and left out. With --write: the settings rewritten, and
dowse/<source>/fix-writer-applied-DATE.tsv (create-only) records every item and what became of it; then run
`tools/file-return.py --fixes --lines` on the returns named and the reassembly. Without --write: the counts and the
items left out. Ezri."""
import argparse, collections, datetime, difflib, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
HEAD = re.compile(r"^- \$\$\$ (.+?) \$\$\$")

def items(path):
    """-> [(n, anchor, verdict, new line or reason)]"""
    L = open(path, encoding="utf-8").read().split("\n"); out = []
    for i, l in enumerate(L):
        m = re.match(r"B\. (\S+) · (?:«(.*?)»|([^·]+?)) · (RIPARO|FORIGU|RESTU)\b(?: · (.*))?", l)
        if not m: continue
        anc = (m.group(2) or m.group(3) or "").strip(); v = m.group(4)
        if v == "RIPARO":
            nxt = next((x.strip() for x in L[i + 1:i + 4] if x.strip()), "")
            out.append((m.group(1), anc, v, nxt if nxt.startswith("- $$$") else ""))
        else: out.append((m.group(1), anc, v, (m.group(5) or "").strip()))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("sources", nargs="+"); ap.add_argument("--date", default=f"{datetime.date.today()}")
    ap.add_argument("--write", action="store_true"); a = ap.parse_args()
    tot = collections.Counter()
    for s in a.sources:
        D = os.path.join(G, "dowse", s); rp = os.path.join(D, f"fix-writer-return-{a.date}.md"); cp = os.path.join(D, "facts-config.json")
        if not os.path.exists(rp): print(f"{s}: no return"); continue
        cfg = json.load(open(cp, encoding="utf-8"))
        lines = []   # (return, line) of every fact line of the source's returns
        for r in cfg.get("returns", []):
            p = os.path.join(D, r)
            if os.path.exists(p): lines += [(r, x) for x in open(p, encoding="utf-8").read().split("\n") if x.startswith("- $$$")]
        have = {e[0] for e in cfg.get("replace_lines", []) if isinstance(e, list)}
        rec, c = [], collections.Counter()
        for n, anc, v, x in items(rp):
            hits = [(r, l) for r, l in lines if anc and anc in l]
            # the same line in several returns (a page read twice, a redowse beside its first run): one entry for all,
            # with no return named
            same = len(hits) > 1 and len({l for _, l in hits}) == 1
            if same: hits = [("", hits[0][1])]
            key = anc
            # several different lines share the anchor (facts of one passage): the one the new line was written from, if
            # clearly the nearest (difflib), keyed by its own fact field when that is in no other fact line
            if len(hits) > 1 and v == "RIPARO" and x:
                sc = sorted(((difflib.SequenceMatcher(None, x, l).ratio(), r, l) for r, l in hits), reverse=True)
                ff = sc[0][2].split(" · ")[2] if sc[0][2].count(" · ") >= 3 else ""
                if sc[0][0] >= 0.75 and sc[0][0] - sc[1][0] >= 0.08 and ff and sum(ff in l for _, l in lines) == 1:
                    hits, key = [(sc[0][1], sc[0][2])], ff
            why = ""
            if v == "RESTU": why = "RESTU: " + x
            elif len(hits) != 1: why = f"the anchor in {len(hits)} fact lines of the returns"
            elif key in have: why = "a «replace_lines» entry with this anchor already"
            elif v == "RIPARO":
                if not x: why = "no new line after RIPARO"
                elif (HEAD.match(x) or [None, None])[1] != (HEAD.match(hits[0][1]) or [None, None])[1]: why = "the new line's NAME differs from the old"
                elif x == hits[0][1]: why = "the new line equals the old"
            if why:
                c["left"] += 1; rec.append([n, anc, v, "left out", why]);
                if v != "RESTU": print(f"  {s} B. {n} «{anc[:40]}» {v}: left out, {why}")
                else: c["restu"] += 1
                continue
            if v == "RIPARO":
                cfg.setdefault("replace_lines", []).append([key, x, hits[0][0]] if hits[0][0] else [key, x])
                c["replace"] += 1; rec.append([n, anc, v, "replace_lines", (hits[0][0] or "every return") + ("" if key == anc else f"; keyed by its fact «{key}»")])
            else: cfg.setdefault("drop_keys", []).append(anc); c["drop"] += 1; rec.append([n, anc, v, "drop_keys", x])
            have.add(key)
        tot.update(c)
        print(f"{s}: {c['replace']} replace_lines, {c['drop']} drop_keys, {c['restu']} RESTU, {c['left'] - c['restu']} left out")
        if a.write:
            op = os.path.join(D, f"fix-writer-applied-{a.date}.tsv")
            if os.path.exists(op): sys.exit("exists: " + op)
            with open(op, "x", encoding="utf-8") as f:
                f.write("B\tanchor\tverdict\tbecame\tnote\n"); [f.write("\t".join(r) + "\n") for r in rec]
            json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("in all:", dict(tot))

if __name__ == "__main__":
    main()
