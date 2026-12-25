#!/usr/bin/env python3
"""Smelt: the line faults the episode readers report, gathered across people into one document, with how each is fixed
(the editor, 2026-10-17 12:2x).

    tools/smelt-faults.py <tag> --list            the faults with their ids, for triage (nothing written)
    tools/smelt-faults.py <tag> [--replace]       writes smelt/FAULTS-<tag>.md
    tools/smelt-faults.py <tag> --stems a,b,c --label b3 [--list|--replace]
                                                  a later batch under a tag already closed for an earlier one: only
                                                  those stems; smelt/FAULTS-<tag>-<label>.md, triage FAULTS-TRIAGE-<tag>-<label>.tsv
                                                  (2026-11-17; batches 2-10 share tag 2026-11-16s with batch 1)

Reads «## 5. La faŭltoj de la linioj» of every smelt/<stem>/S3-RETURN-<tag>.md (one fault a top-level «- » item, its
indented lines with it; or a numbered item; or a plain line at the margin opening «L‹n›», before any sub-heading of
the section, as a reader wrote them in 2026-11-16s, 2026-11-21); the id is <stem>-F<n> in order. The triage is smelt/FAULTS-TRIAGE-<tag>.tsv, written by Ezri:
    id <TAB> pattern <TAB> route <TAB> the problem, in English <TAB> the fix <TAB> state
route: «tool» (a fix in a tool, for every source), «line» (a DECISIONS row or a fact line, one source), «editor» (not
obvious; to the editor only if it blocks work, the rule of 2026-10-17 12:3x), «none» (no fault on checking).
The document groups the faults by pattern, the tool patterns first; under each fault the problem and the fix in English,
the reader's own words, and the lines it cites in full, in code spans (the Markdown preview reads «$$$» as mathematics).
A fault with no triage row is listed at the end as «not triaged». Ezri, 2026-10-17."""
import csv, difflib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
S = os.path.join(G, "smelt")
REF = re.compile(r"\bL(\d+)(?:\s*[–-]\s*L?(\d+))?")
ROUTES = ["tool", "line", "editor", "none"]

def refs(text):
    out = []
    for m in REF.finditer(text):
        a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else a
        if b - a > 10: continue
        out += [n for n in range(a, b + 1) if n not in out]
    return out

def code(l):
    m = re.match(r"^(.*?)((?:  ⟵ `[^`]+`)?)$", l)
    return f"`` {m.group(1)} ``{m.group(2)}"

_SP = []
def parts_section4(d, tag):
    """The S4 writers' part (4) of a biography in periods not yet joined (2026-12-22, the giants: S5 prepared before the
    abstracts and the join): each part's own, in the order and with the citations --s4-join gives them, so the ids B‹n›
    are the same before the join and after it. None where a part is not filed."""
    if not _SP:
        import importlib.util
        sp = importlib.util.spec_from_file_location("smelt_periods", os.path.join(ROOT, "tools", "smelt-periods.py"))
        m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); _SP.append(m)
    m = _SP[0]; out = []
    if not os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-pg.md")): return None
    for k in m.part_keys(d, tag):
        p = os.path.join(d, f"S4-RETURN-{tag}-p{k}.md")
        if not os.path.exists(p): return None
        t = open(p, encoding="utf-8").read(); wp = os.path.join(d, f"S4-WITNESS-{tag}-p{k}.tsv")
        if os.path.exists(wp):
            import smelt_witness as SW
            t = SW.widen(t, SW.read_map(wp))
        ls = m.trim(m.s4_parse(t)["r4"])
        if ls: out += [f"**Parto {k}:**", ""] + ls + [""]
    return out

def faults(tag, stems=None):
    """The S3 readers' faults (section 5, ids F‹n›), the S4 writers' (part (4), ids B‹n›, below) and, by tool, the frozen
    profile's lines whose twins' proofs differ (ids T‹n›, 2026-12-15). The S4 writers': (part (4), «Malklaraĵoj kaj faŭltoj de la
    profilo; proponoj por la registro», ids B‹n›; the editor, 2026-10-17)."""
    out = []
    for stem in sorted(os.listdir(S)):
        if stems is not None and stem not in stems: continue
        p3 = os.path.join(S, stem, f"S3-RETURN-{tag}.md")
        if not os.path.exists(p3): continue
        prof = open(os.path.join(S, stem, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read().split("\n")
        line = {i + 1: l[2:] for i, l in enumerate(prof) if l.startswith("- $$$")}
        # «## 5.» or «## (5)», «## 4.» or «## (4)»: the writers use both (2026-10-17u: the S4 returns «## 4.», which the
        # test for «## (4)» alone would have passed over, every writer's fault lost without a word)
        for p, start, letter in ((p3, lambda l: re.match(r"^## \(?5[.)]", l), "F"),
                                 (os.path.join(S, stem, f"S4-RETURN-{tag}.md"), lambda l: re.match(r"^## \(?4[.)]", l), "B")):
            unjoined = parts_section4(os.path.join(S, stem), tag) if letter == "B" and not os.path.exists(p) else None
            if not os.path.exists(p) and not unjoined: continue
            sec, on = [], False
            if unjoined: p = os.path.join(S, stem, f"S4-RETURN-{tag}-p‹k›.md")
            for l in ["## 4."] + unjoined if unjoined else open(p, encoding="utf-8").read().split("\n"):
                if start(l): on = True; continue
                if on and (l.startswith("## ") or l.startswith("Fino")): break
                if on: sec.append(l)
            # a plain line at the margin opening «L‹n›» is an item, its text whole, only in a section with no list item
            # at all and before any sub-heading (2026-11-21: saint-martin's S3 reader, 2026-11-16s, wrote its 9 faults
            # so, and the tool counted none; where the section has list items such a line continues the item above, as
            # in de-beaufront's 2026-11-09s and devjatnin's 2026-11-16s, whose triaged ids must not move; under kraus's
            # «### La linioj pri samnomuloj» it is a list, not a fault)
            plain = not any(re.match(r"^(?:- |\d+\. )", l) for l in sec)
            cur, n, sub = None, 0, False
            for l in sec:
                mi = re.match(r"^(?:- |\d+\. )", l)   # a list item, bulleted or numbered (Couturat's register proposals)
                if not mi and plain and not sub and re.match(r"^L\d+\b", l):
                    mi = re.match(r"", l)
                if mi:
                    n += 1; cur = {"id": f"{stem}-{letter}{n}", "stem": stem, "text": [l[mi.end():]], "line": line,
                                   "file": os.path.basename(p)}; out.append(cur)
                elif l.startswith("#"):
                    cur = None; sub = True               # a sub-heading («### Proponoj por la registro») ends the item
                elif cur and l.strip() and not l.startswith("**"):
                    cur["text"].append(l.strip())
        # THE TWINS' PROOFS (ids T‹n›; batch 10's S5 (a), the editor 2026-12-08 20:1x: the fix reader's at each S5, no pass of
        # its own, the flag by tool; built 2026-12-15, the instruction was to clear the outstanding work listed in the smelt runbook at once): a line the harvest merged from
        # several readings keeps every twin's ⟦pruvo: …⟧, near-identical and at times contradictory; each line whose proofs
        # differ is a fault routed «line», and the fix reader's FORIGU of the twin the page does not bear out leaves one
        n = 0
        for i, l in sorted(line.items()):
            ps = [x.strip() for x in re.findall(r"⟦pruvo:([^⟧]*)⟧", l)]
            if len(ps) >= 2 and len(set(ps)) > 1:
                n += 1
                out.append({"id": f"{stem}-T{n}", "stem": stem, "line": line, "file": f"PROFILE-FROZEN-{tag}.md",
                            "text": [f"L{i}: ĝemelaj legadoj kun {len(ps)} malsamaj pruvoj (" + " | ".join(ps) + "); "
                                     "forigu la ĝemelon, kiun la paĝo ne subtenas"]})
        # … and TWO LINES of one passage (2026-12-24, Garak; Ezri's yes, 18:08): one date, one kind, one quotation, nearly
        # one object, each with its own proof (Couturat's sitting of October 1907, read twice from one page), which the
        # harvest did not merge; the ids go on after the merged lines', so no triaged id moves
        groups = {}
        for i, l in sorted(line.items()):
            fs = l.split(" · ")
            if len(fs) < 5: continue
            d, k = re.search(r"\*\*([^*]+)\*\*", l), re.search(r"\{([^:{}]*):? ?([^{};]*)", l)
            q = re.sub(r"\W", "", fs[3].lower())
            ps = [x.strip() for x in re.findall(r"pruvo:([^⟧]*?)(?=⟧|\)  ⟵|\)$|$)", l[max(l.rfind("📣"), l.rfind("✅"), 0):])]
            if d and k and len(q) >= 20 and ps: groups.setdefault((d.group(1), k.group(1), q[:60]), []).append((i, k.group(2).lower(), ps))
        for g in groups.values():
            for x in range(len(g)):
                for y in range(x + 1, len(g)):
                    (i, a, pa), (j, b, pb) = g[x], g[y]
                    if set(pa) == set(pb) or difflib.SequenceMatcher(None, a, b).ratio() < 0.85: continue
                    n += 1
                    out.append({"id": f"{stem}-T{n}", "stem": stem, "line": line, "file": f"PROFILE-FROZEN-{tag}.md",
                                "text": [f"L{i} kaj L{j}: du linioj pri unu fakto el unu loko, kun malsamaj pruvoj (" + " | ".join(pa + pb) + "); "
                                         "forigu la ĝemelon, kiun la paĝo ne subtenas"]})
    return out

def main():
    opt = {}
    for k in ("--stems", "--label"):
        if k in sys.argv:
            i = sys.argv.index(k)
            if i + 1 >= len(sys.argv): sys.exit(f"{k} needs a value")
            opt[k] = sys.argv[i + 1]; del sys.argv[i:i + 2]
    if bool(opt.get("--stems")) != bool(opt.get("--label")): sys.exit("--stems and --label go together")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1: sys.exit(__doc__)
    tag = args[0]
    stems = [s.strip() for s in opt["--stems"].split(",") if s.strip()] if opt.get("--stems") else None
    if stems:
        miss = [s for s in stems if not os.path.exists(os.path.join(S, s, f"S3-RETURN-{tag}.md"))]
        if miss: sys.exit(f"refusing: no S3 return under {tag} for {', '.join(miss)}")
    name = tag + (f"-{opt['--label']}" if stems else "")
    fs = faults(tag, set(stems) if stems else None)
    if "--list" in sys.argv:
        for f in fs: print(f["id"], "·", " ".join(f["text"]))
        return
    tp = os.path.join(S, f"FAULTS-TRIAGE-{name}.tsv")
    tri = {}
    if os.path.exists(tp):
        for r in csv.reader(open(tp, encoding="utf-8"), delimiter="\t"):
            if not r or r[0].startswith("#"): continue
            if len(r) != 6 or r[2] not in ROUTES: sys.exit(f"refusing: a triage row not of six fields or of an unknown route: {r}")
            tri[r[0]] = dict(zip(["id", "pattern", "route", "problem", "fix", "state"], r))
    ids = {f["id"] for f in fs}
    stray = [i for i in tri if i not in ids]
    if stray: sys.exit(f"refusing: triage rows for no fault: {', '.join(stray)}")
    pats = {}
    for f in fs:
        t = tri.get(f["id"])
        key = (ROUTES.index(t["route"]), t["pattern"]) if t else (9, "not triaged")
        pats.setdefault(key, []).append(f)
    people = sorted({f["stem"] for f in fs})
    cnt = {r: sum(1 for f in fs if f["id"] in tri and tri[f["id"]]["route"] == r) for r in ROUTES}
    out = [f"# The line faults the resmelt found ({tag}" + (f", batch {opt['--label']}: {', '.join(stems)}" if stems else "") + ")", "",
           f"`[tools/smelt-faults.py from the episode readers' fault lists (section 5 of smelt/‹person›/S3-RETURN-{tag}.md) "
           f"and the triage smelt/FAULTS-TRIAGE-{name}.tsv. Every fault, grouped by its pattern, with the problem and the fix in "
           f"English, the reader's words and the lines in full.]`", "",
           f"**{len(fs)} faults, {len(people)} people** ({', '.join(people)}). "
           f"**Fixed in a tool, for every source: {cnt['tool']}. Fixed in one source's lines: {cnt['line']}. "
           f"Not obvious: {cnt['editor']}. No fault on checking: {cnt['none']}. Not triaged: {len(fs) - len(tri)}.**", "",
           "Nothing here asks for a decision. A fault that is not obvious and blocks work comes to the editor on its own, "
           "with its context (the rule of 2026-10-17 12:3x).", "", "## The patterns", "",
           "| route | pattern | faults | done |", "|---|---|---|---|"]
    for (ri, pat), lst in sorted(pats.items()):
        done = sum(1 for f in lst if tri.get(f["id"], {}).get("state", "").startswith("done"))
        out.append(f"| {ROUTES[ri] if ri < 9 else '—'} | {pat} | {len(lst)} | {done} |")
    out.append("")
    for (ri, pat), lst in sorted(pats.items()):
        out += [f"## {pat} ({ROUTES[ri] if ri < 9 else 'not triaged'}; {len(lst)})", ""]
        for f in lst:
            t = tri.get(f["id"])
            out.append(f"### {f['id']}" + (f" · {t['state']}" if t else ""))
            out.append("")
            if t: out += [f"- **The problem:** {t['problem']}", f"- **The fix:** {t['fix']}"]
            out.append(f"- **The reader's words** (smelt/{f['stem']}/{f['file']}): {' '.join(f['text'])}")
            for n in refs(" ".join(f["text"])):
                out.append(f"  - L{n} · " + (code(f["line"][n]) if n in f["line"] else "(not a fact line of the frozen profile)"))
            out.append("")
    path = os.path.join(S, f"FAULTS-{name}.md")
    with open(path, "w" if "--replace" in sys.argv else "x", encoding="utf-8") as fh:
        fh.write("\n".join(out).rstrip("\n") + "\n")
    print(f"{os.path.relpath(path, ROOT)}: {len(fs)} faults, triaged {len(tri)}")

if __name__ == "__main__":
    main()
