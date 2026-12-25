#!/usr/bin/env python3
"""dowse-second-reading.py: a second reading of a source's parts laid beside the first, and only what the first lacks added
(2026-12-24, Ezri; the editor: the recall sample of cupel 35 had flagged eight sources of eight as thin).

    python3 tools/dowse-second-reading.py SOURCE STAGE NEW TAG [TAG …] [--write]

STAGE is the first reading's tag, each TAG a second reading made by `dowse-recall.py parts` (its returns joined first:
workflow-agents.py RUN --write, dowse-file-returns.py). For each part read twice, a second line is taken as held already when
(a) a first line of the same person in the part shares three words of the anchor or half the words of the fact (the rule of
dowse-recall.py), or (b) a first line under any other head shares five words of the anchor and half the words of the fact (the fact
written under another of its people). What is left goes, in the order of the pages, to facts-return-NEW-N.md, with
facts-pages-NEW-N.txt the copy of the part's own page file, so that the assembler finds each «l. K». With --write the new returns
are added to «returns» in facts-config.json, after the first reading's (never by --after-readers, which would set «returns» to one
tag's alone). Refuses a part whose return is missing on either side, and a NEW already there. Then: dowse-6b-mend.py SOURCE@NEW
(an agents-NEW.tsv is written for it), `dowse-facts-assemble.py SOURCE --replace`, the strict check, and the doubles again
(`harvest-facts.py --dedupe-brief SOURCE NEW --anchor-pairs`), since what the two rules miss are facts worded apart."""
import glob, importlib.util, json, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s)
    saved, sys.argv = sys.argv, ["x"]
    try: s.loader.exec_module(m)
    finally: sys.argv = saved
    return m


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; write = "--write" in sys.argv
    if len(a) < 4: sys.exit(__doc__)
    src, stage, new, tags = a[0], a[1], a[2], a[3:]
    D = os.path.join(G, "dowse", src)
    if glob.glob(os.path.join(D, f"facts-return-{new}-*.md")): sys.exit(f"refusing: facts-return-{new}-*.md exist")
    R = load("rc", os.path.join(ROOT, "tools", "dowse-recall.py")); hf = load("hf", os.path.join(ROOT, "tools", "harvest-facts.py"))
    def lines_of(p):
        out = []
        for l in open(p, encoding="utf-8"):
            m = re.match(r"- \$\$\$ (.+?) \$\$\$", l)
            if not m: continue
            ps = l.rstrip("\n").split(" · ")
            k = ps[1].startswith("{") if len(ps) > 1 else False
            fact = (ps[2] if k else ps[1]) if len(ps) > (2 if k else 1) else ""
            anchor = (ps[3] if k else ps[2]) if len(ps) > (3 if k else 2) else ""
            out.append((hf.slug(hf.canon(m.group(1))), R.W(anchor), R.W(fact), l.rstrip("\n")))
        return out
    def held(x, first):
        for y in first:
            sa, sf = len(x[1] & y[1]), len(x[2] & y[2])
            if x[0] == y[0] and (sa >= 3 or sf >= max(3, 0.5 * len(x[2]))): return "same"
            if x[0] != y[0] and sa >= 5 and sf >= max(3, 0.5 * len(x[2])): return "other head"
        return None
    parts, lack = {}, []
    for t in tags:
        f = os.path.join(D, f"recall-{t}.md")
        if not os.path.exists(f): sys.exit(f"refusing: no {f}")
        for n in re.search(r"^parts: (.*)$", open(f, encoding="utf-8").read(), re.M).group(1).split(", "): parts[int(n)] = t
    for n, t in parts.items():
        for u in (stage, t):
            if not os.path.exists(os.path.join(D, f"facts-return-{u}-{n}.md")): lack.append(f"{u}-{n}")
    if lack: sys.exit("refusing, no joined return: " + ", ".join(lack))
    N1 = N2 = add = other = 0; files = []
    for n in sorted(parts):
        t = parts[n]
        one, two = lines_of(os.path.join(D, f"facts-return-{stage}-{n}.md")), lines_of(os.path.join(D, f"facts-return-{t}-{n}.md"))
        keep = []
        for x in two:
            h = held(x, one)
            if h is None: keep.append(x[3])
            elif h == "other head": other += 1
        N1 += len(one); N2 += len(two); add += len(keep)
        if keep: files.append((n, t, keep))
    print(f"{src}: {len(parts)} parts twice read; first {N1} lines, second {N2}; to add {add} (+{100 * add / max(N1, 1):.0f}%); held under another head {other}")
    if not write: print("  not written (--write)"); return
    cp = os.path.join(D, "facts-config.json"); c = json.load(open(cp, encoding="utf-8"))
    for n, t, keep in files:
        open(os.path.join(D, f"facts-return-{new}-{n}.md"), "x", encoding="utf-8").write(
            f"# Return: {src}, part {n}, second reading ({new})\n\n`[tools/dowse-second-reading.py: the lines of facts-return-{t}-{n}.md which the first reading, "
            f"facts-return-{stage}-{n}.md, lacks]`\n\n" + "\n".join(keep) + f"\n\nFino: {len(keep)} linioj.\n")
        shutil.copyfile(os.path.join(D, f"facts-pages-{t}-{n}.txt"), os.path.join(D, f"facts-pages-{new}-{n}.txt"))
        c["returns"].append(f"facts-return-{new}-{n}.md")
    open(os.path.join(D, f"agents-{new}.tsv"), "x", encoding="utf-8").write("".join(f"second-reading\tgeniza/dowse/{src}/facts-return-{new}-{n}.md\ttools/dowse-second-reading.py\n" for n, _t, _k in files))
    json.dump(c, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  wrote {len(files)} returns, added to «returns» ({len(c['returns'])} now)")


if __name__ == "__main__": main()
