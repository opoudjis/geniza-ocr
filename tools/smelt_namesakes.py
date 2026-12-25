#!/usr/bin/env python3
"""smelt_namesakes.py: the lines of a FROZEN profile that are another bearer's, by the rules the harvest now has (2026-12-22, Ezri;
the editor 10:3x, to Miles's name lists feeding the giants' S4 briefs). The freeze of 2026-12-14 is older than the card's
split into namesakes, so its S3 returns cite other men's lines. smelt-periods.py --s4 takes these lines out of every writer's
S4-LINES and names them in the brief (para()).

    tools/smelt_namesakes.py <tag> <stem> …      the count for each person, and the lines (reads only)

A line is another's where harvest-facts.py would file it so: the first REASSIGN pattern of the head that its claim matches, or a row
of profiles/NAMESAKE-LINES.tsv with its file, one of its locators and its claim. A line reworded since the freeze matches no row and
stays; tools/namesake-contamination.py, run on the finished biography, is the second net."""
import importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
_HF = {}

def hf():
    if not _HF:
        s = importlib.util.spec_from_file_location("hf_sn", os.path.join(ROOT, "tools", "harvest-facts.py")); m = importlib.util.module_from_spec(s)
        saved, sys.argv = sys.argv, ["x"]
        try: s.loader.exec_module(m)
        finally: sys.argv = saved
        tb = os.environ.get("NAMESAKE_TABLE")   # another table than profiles/NAMESAKE-LINES.tsv, for a trial or while a harvest reads it
        _HF["m"] = m; _HF["t"] = m._namesake_table() if not tb else {(m.slug(c[0]), c[2], c[3], m._nl_claim(c[4])): c[1] for l in open(tb, encoding="utf-8")
                                                                    for c in [l.rstrip("\n").split("\t")] if len(c) >= 5 and not l.startswith("#") and c[0] != "head"}
    return _HF["m"]

def others(lines):
    """{L: (the bearer, the claim)} for the frozen profile's lines ({L: line}) that are another's."""
    H, out = hf(), {}
    for n, l in lines.items():
        m = re.match(r"- \$\$\$ (.+?) \$\$\$", l); src = re.search(r"⟵ `([^`]+)`\s*$", l)
        if not m or not src or src.group(1).startswith("namesakes-"): continue
        p = l.split(" · "); i = 2 if len(p) > 2 and p[1].startswith("{") else 1
        if len(p) <= i: continue
        claim = p[i]; who = H.canon(m.group(1)); anchor = p[i + 1] if len(p) > i + 1 else ""
        t = next((x for x, rx in H.REASSIGN.get(who, ()) if re.search(rx, f"{claim} «{anchor}»")), None)
        if not t:
            k = H._nl_claim(claim)
            for loc in {q for x in p[i + 1:] for q in [x] + x.split("; ")}:
                t = _HF["t"].get((H.slug(who), src.group(1), loc.strip(), k))
                if t: break
        if t and H.slug(t) != H.slug(who): out[n] = (t, claim)
    return out

def own(prof):
    """The frozen profile's lines (a list, line n at prof[n - 1]) with the others' blanked, their numbers kept: for the works
    (smelt_works.py, smelt-s4-view.py) and the throughlines, 2026-12-22."""
    o = others({i: l for i, l in enumerate(prof, 1) if l.startswith("- $$$")})
    return ["" if i in o else l for i, l in enumerate(prof, 1)]

def para(cited, name):
    """The brief's paragraph for one part: cited = {L: (bearer, claim)}, the others' lines its S3 return names."""
    by = {}
    for n in sorted(cited): by.setdefault(cited[n][0], []).append(n)
    ls = "; ".join(f"{t}: " + ", ".join(f"L{n}" for n in ns) for t, ns in sorted(by.items()))
    return (f"\n\n**Linioj de samnomuloj, elprenitaj de ilo** (2026-12-22): la profilo estis frostigita, antaŭ ol la samnomuloj estis "
            f"disigitaj, do la epizodoj kaj grupoj de via parto citas ankaŭ liniojn pri aliaj personoj de la sama nomo. Jen ili, laŭ la "
            f"persono, al kiu ili apartenas: {ls}. Ili ne staras en via eltiraĵo. **Ne citu ilin, kaj ne rakontu ilian enhavon kiel fakton "
            f"pri {name}.** Epizodon aŭ grupon, kiu ripozas nur sur ili, lasu flanke kaj nomu en la parto 2 de la raporto, kun la kialo "
            f"«samnomulo»; kie epizodo miksas ilin kun linioj pri {name}, uzu nur la liniojn, kiuj staras en via eltiraĵo.")

if __name__ == "__main__":
    tag, tot = sys.argv[1], 0
    for st in sys.argv[2:]:
        f = os.path.join(G, "smelt", st, f"PROFILE-FROZEN-{tag}.md")
        if not os.path.exists(f): print(f"{st}: no frozen profile of {tag}"); continue
        L = {i + 1: l for i, l in enumerate(open(f, encoding="utf-8").read().split("\n")) if l.startswith("- $$$")}
        o = others(L); tot += len(o); by = {}
        for n, (t, c) in o.items(): by.setdefault(t, []).append((n, c))
        print(f"{st}: {len(o)} of {len(L)} lines are others'" + (": " + ", ".join(f"{t} {len(v)}" for t, v in sorted(by.items(), key=lambda x: -len(x[1]))) if by else ""))
        if len(sys.argv) == 3:
            for t, v in by.items():
                for n, c in v: print(f"  L{n} {t} | {c[:160]}")
    if len(sys.argv) > 3: print("all:", tot)
