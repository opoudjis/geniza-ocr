#!/usr/bin/env python3
"""The initials' rulings written into the harvest, by three grades (the dress runbook's step 10f.4, designed 2026-11-04 and
built 2026-12-08, build debt «10f step 4»; the editor, 2026-11-04: initials often hide a name; doubtful initials will always
remain, so the heads are not ruled one by one).

    tools/initials-apply.py TAG [--write] [--signed FILE]   (--signed: another rulings file, for a test)

Reads dowse/initials/INITIALS-PROPOSALS-<TAG>.tsv (P, head, initials, source, candidate, line ids), the reading pass's
inputs INITIALS-INPUT-<TAG>-N.md (each line «N.k» in full), INITIALS-CANDIDATES-<TAG>.tsv, and the editor's signed rulings
dowse/initials/INITIALS-SIGNED-<TAG>.tsv (proposal, grade, ruling, date; grade «firm», «likely» or «no»), written from his
words on INITIALS-RULINGS-<TAG>.md. Then:
  firm     each line of the proposal gets a DECISIONS row of kind «name» in dowse/<source>/DECISIONS.tsv (its locator and
           its anchor's opening; the value the candidate): the line is his at the next assembly, the initials kept as
           printed in its quotation;
  likely   a row of kind «name-likely»: the line goes under the candidate with «❓» in its confidence field and the label
           «⟦verŝajne: «P. B.» = BERTHELOT⟧» (dowse-facts-assemble.py);
  no       the candidate struck from the head's list (the editor rules him out by what is known of him);
  and every head without a firm or likely ruling: «possible but undecided», its remaining candidates written to
           profiles/build/INITIALS-POSSIBLE-LATEST.tsv (candidate, initials, source, lines, line ids), which the smelt's S4
           brief lists in each candidate's biography as a possibility, never as his facts (smelt-s2-prep.py).
Without --write: the counts and the rows it would add; INITIALS-POSSIBLE-LATEST.tsv is written either way (generated, read
only by the smelt). The DECISIONS rows go in only from signed rulings. Ezri, 2026-12-08."""
import csv, glob, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse", "initials")


def tsv(p):
    if not os.path.exists(p): return []
    return list(csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))


PUT = {}   # (initials, source) -> the candidates put to the readers


def input_lines(tag):
    """{line id: (initials, source, the line as the dowse file has it)}, and {head: (initials, source)}."""
    lines, heads = {}, {}
    for f in glob.glob(os.path.join(D, f"INITIALS-INPUT-{tag}-*.md")):
        cur = None
        for l in open(f, encoding="utf-8"):
            m = re.match(r"### (\d+)\. «(.+?)» en (\S+) \((\d+) linioj\)", l)
            if m: cur = m.group(1); heads[cur] = (m.group(2), m.group(3)); PUT[(m.group(2), m.group(3))] = set(); continue
            m = re.match(r"\*\*Kandidato (.+?)\*\*", l)
            if m and cur: PUT[heads[cur]].add(m.group(1).strip()); continue
            m = re.match(r"- (\d+\.\d+) - (.*)$", l.rstrip("\n"))
            if m and cur and m.group(1).split(".")[0] == cur: lines[m.group(1)] = (*heads[cur], m.group(2))
    return lines, heads


def key_of(line):
    """(locator, phrase) for a DECISIONS row: the field with «, PDF N» or «, ¶ N», and the anchor's opening (the last «…» of
    the fact, or the anchor field of format 4)."""
    ps = [p.strip() for p in line.split(" · ")]
    loc = next((p for p in ps if re.search(r", (?:PDF|¶) ?\d", p)), "")
    q = re.findall(r"«([^«»]{12,})»", line)
    phrase = (q[-1] if q else (ps[3] if len(ps) > 6 else ""))[:45].strip()
    return loc.split(";")[0].strip(), phrase


def main():
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and sys.argv[i - 1] != "--signed"]
    if len(a) != 1: sys.exit(__doc__)
    tag, write = a[0], "--write" in sys.argv
    props = tsv(os.path.join(D, f"INITIALS-PROPOSALS-{tag}.tsv"))
    sp = sys.argv[sys.argv.index("--signed") + 1] if "--signed" in sys.argv else os.path.join(D, f"INITIALS-SIGNED-{tag}.tsv")
    signed = {r["proposal"]: r for r in tsv(sp)}
    lines, heads = input_lines(tag)
    cands = PUT   # the candidates the readers were given (not the whole candidates table)
    rows, ruled_heads, struck, bad = defaultdict(list), set(), defaultdict(set), []
    for p in props:
        s = signed.get(p["proposal"])
        if not s: continue
        g = (s.get("grade") or "").strip()
        if g == "no": struck[(p["initials"], p["source"])].add(p["candidate"]); continue
        if g not in ("firm", "likely"): bad.append(f"{p['proposal']}: grade «{g}»"); continue
        ruled_heads.add(p["head"])
        for i in p["lines"].split(","):
            if i not in lines: bad.append(f"{p['proposal']}: line {i} not in the inputs"); continue
            loc, phrase = key_of(lines[i][2])
            if not loc or not phrase: bad.append(f"{p['proposal']}: line {i} has no locator or anchor"); continue
            rows[p["source"]].append([loc, phrase, "name" if g == "firm" else "name-likely",
                                      p["candidate"] if g == "firm" else f"{p['candidate']} ⟦verŝajne: «{p['initials']}» = {p['candidate']}⟧",
                                      f"the editor, {s.get('date', '')}: {s.get('ruling', '')} (INITIALS-RULINGS-{tag}.md, {p['proposal']})",
                                      f"tools/initials-apply.py {tag}: the initials' rulings, step 10f.4, grade «{g}»"])
    # possible but undecided: every head not ruled firm or likely, its candidates less those struck
    poss = []
    for h, (ini, src) in heads.items():
        if h in ruled_heads: continue
        ids = [i for i in lines if i.split(".")[0] == h]
        for c in sorted(cands.get((ini, src), set()) - struck.get((ini, src), set())):
            poss.append([c, ini, src, str(len(ids)), ",".join(ids)])
    pp = os.path.join(G, "profiles", "build", "INITIALS-POSSIBLE-LATEST.tsv")
    with open(pp, "w", encoding="utf-8") as fh:
        fh.write(f"# GENERATED by tools/initials-apply.py {tag}: the initials-only heads without a firm or likely ruling, each with its "
                 "candidates, for the smelt's S4 brief (a possibility in the candidate's biography, never his facts). Do not edit.\n"
                 "candidate\tinitials\tsource\tlines\tline ids\n" + "".join("\t".join(r) + "\n" for r in poss))
    n = sum(len(v) for v in rows.values())
    print(f"{tag}: {len(props)} proposals, {len(signed)} signed; {n} DECISIONS rows in {len(rows)} sources "
          f"({sum(1 for v in rows.values() for r in v if r[2] == 'name')} firm, {sum(1 for v in rows.values() for r in v if r[2] == 'name-likely')} likely); "
          f"{len(poss)} possible candidacies over {len({(r[1], r[2]) for r in poss})} heads → {os.path.relpath(pp, ROOT)}")
    for b in bad: print("  refused:", b)
    if not write:
        for src, rs in rows.items():
            for r in rs[:3]: print(f"  {src}: {' · '.join(r[:4])}")
        return
    for src, rs in rows.items():
        dp = os.path.join(G, "dowse", src, "DECISIONS.tsv")
        fresh = not os.path.exists(dp)
        have = "" if fresh else open(dp, encoding="utf-8").read()
        new = [r for r in rs if "\t".join(r[:3]) not in have]
        with open(dp, "a", encoding="utf-8") as fh:
            if fresh: fh.write("locator\tphrase\tkind\tvalue\truling\tnote\n")
            elif not have.endswith("\n"): fh.write("\n")
            fh.writelines("\t".join(r) + "\n" for r in new)
        print(f"  {src}: {len(new)} rows added to {os.path.relpath(dp, ROOT)}")


if __name__ == "__main__":
    main()
