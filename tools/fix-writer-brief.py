#!/usr/bin/env python3
"""The fix writer briefs: one legilo a source writes the whole corrected line for each accuracy fix («B.» line) of the
dress check, so that the dowser can make them «replace_lines» entries (2026-11-11; the editor, to the 389 fixes of
the chains harvest-2026-11-11b and -11c).

    tools/fix-writer-brief.py FIXES.md [FIXES.md …] [--date YYYY-MM-DD] [--write]

FIXES.md: a chain's dowse/chains/CHAIN-accuracy-fixes.md («## source (n)» sections of «B. N · «ankro» · eraro · riparo»
lines). For each source: the fact lines of profiles/by-source/<source>-dowse.md that contain each anchor (at most 4,
with their line numbers) put under its fix; writes dowse/<source>/fix-writer-brief-DATE.md from
ocr/method/DOWSE-TEMPLATE-FIX-WRITER-BRIEF-EO-2026-11-11.md (create-only), and with --write the rows for
tools/workflows/carney-dress-readers.js (kind «c»: [c, source, key, brief, return, n]) as JSON to
dowse/chains/fix-writer-DATE.json. The return is dowse/<source>/fix-writer-return-DATE.md, filed from the transcript.
Without --write it prints the counts. Ezri."""
import argparse, datetime, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
TPL = os.path.join(G, "ocr", "method", "DOWSE-TEMPLATE-FIX-WRITER-BRIEF-EO-2026-11-11.md")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("fixes", nargs="+"); ap.add_argument("--date", default=f"{datetime.date.today()}")
    ap.add_argument("--write", action="store_true"); a = ap.parse_args()
    jp = os.path.join(G, "dowse", "chains", f"fix-writer-{a.date}.json")   # checked before any brief is written (2026-11-12 19:4x:
    if a.write and os.path.exists(jp): sys.exit("exists: " + jp + " (give another --date, e.g. 2026-11-12c)")  # it once refused after 49)
    body = open(TPL, encoding="utf-8").read().split("\n---\n", 1)[1].lstrip("\n")
    secs = {}
    for f in a.fixes:
        cur = None
        for l in open(f, encoding="utf-8"):
            m = re.match(r"## (\S+) \(\d+\)", l)
            if m: cur = m.group(1); secs.setdefault(cur, []); continue
            if cur and l.startswith("B. "): secs[cur].append(l.rstrip("\n"))
    rows, notfound, tot = [], 0, 0
    for s, bl in secs.items():
        D = os.path.join(G, "dowse", s)
        ff = os.path.join(G, "profiles", "by-source", f"{s}-dowse.md")
        if not os.path.exists(ff): print("no facts file, left out:", s); continue
        facts = open(ff, encoding="utf-8").read().split("\n")
        parts = []
        for b in bl:
            m = re.match(r"B\. \S+ · (?:«(.*?)»|([^·]+?)) ·", b)   # the anchor in «», or bare (some readers)
            anc = (m.group(1) or m.group(2) or "").strip() if m else ""
            hits = [(i + 1, l) for i, l in enumerate(facts) if anc and anc in l and l.startswith("- $$$")] if anc else []
            for cut in (anc[:24], anc[-24:], anc[:12]):   # an anchor quoted loosely: its head or tail
                if hits or len(cut) < 10: break
                hits = [(i + 1, l) for i, l in enumerate(facts) if cut in l and l.startswith("- $$$")]
            if not hits: notfound += 1
            parts.append(b + "\n\n" + ("\n".join(f"    linio {i}: {l}" for i, l in hits[:4]) if hits else "    (neniu linio de la faktodosiero enhavas la ankron)")
                         + (f"\n    (kaj {len(hits) - 4} pliaj)" if len(hits) > 4 else ""))
        tot += len(bl)
        sample = next((f"dowse/{s}/{x}" for x in [f"accuracy-sample-{d}.md" for d in sorted({x[16:26] for x in os.listdir(D) if x.startswith("accuracy-sample-")}, reverse=True)] if os.path.exists(os.path.join(D, x))), "(neniu)")
        accr = next((f"dowse/{s}/{x}" for x in sorted((x for x in os.listdir(D) if x.startswith("dress-check-return-")), reverse=True)), "(neniu)")
        absp = lambda p: os.path.join(G, p) if p.startswith("dowse/") else p
        txt = (body.replace("{source}", s).replace("{date}", a.date).replace("{n}", str(len(bl)))
               .replace("{sample}", absp(sample)).replace("{accreturn}", absp(accr)).replace("{fixes}", "\n\n".join(parts)))
        out = os.path.join(D, f"fix-writer-brief-{a.date}.md")
        if a.write:
            if os.path.exists(out): sys.exit("exists: " + out)
            open(out, "x", encoding="utf-8").write(f"# FIX-WRITER-{s}-{a.date}\n\n" + txt if not txt.startswith("# FIX") else txt)
        rows.append(["c", s, f"FIX-WRITER-{s}-{a.date}", f"fix-writer-brief-{a.date}.md", f"fix-writer-return-{a.date}.md", str(len(bl))])
    print(f"{len(rows)} briefs; {tot} fixes; {notfound} anchors found in no fact line")
    if a.write:
        jp = os.path.join(G, "dowse", "chains", f"fix-writer-{a.date}.json")
        json.dump({"base": os.path.join(G, "dowse") + "/", "rows": rows}, open(jp, "x", encoding="utf-8"), ensure_ascii=False, indent=0)
        print("wrote", os.path.relpath(jp, ROOT))

if __name__ == "__main__":
    main()
