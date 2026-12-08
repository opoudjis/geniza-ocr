#!/usr/bin/env python3
"""redowse-orphan-check.py: the pages a redowse left with no reading in force (Ezri 2026-11-15; the editor).

    tools/redowse-orphan-check.py [SOURCE …] [--write REPORT.md] [--fix SOURCE --write-config]

WHY. A selective redowse (2026-11-10rc9b and its kin) gives a reader only the pages a recupel changed; the pages it
leaves out keep the earlier reading, «on purpose» in its brief. The assembler's way for that is «redowsed_pages» with
the earlier returns kept in «returns». Where instead the earlier returns were taken out of «returns», every line of
theirs on a page no reader in force has read was lost: *Esperanto* (UEA) 1905–1910, about 4,230 lines on 180 pages,
J. Emeric's letter of July 1905 among them (the editor found it by hand).

WHAT. For a source (dowse/<source>/), the numbered reader returns «facts-return-<tag>-<N>.md» (never the pieces
«-pK», never a tool's unnumbered return). A return's pages are its pages file's («facts-pages-<tag>-<N>.txt»: «===
teksto: ITEM ===», «=== page P ===» or «=== ¶ P ===»; a «kunteksto» block is context, no page read); a return with no
pages file read its whole text, and its lines name their pages. The pages in force: those of the returns in «returns»,
less none. An orphan: a line of a return not in force, on a page no return in force covers, and not on a page the
settings «superseded_accepted» list (each [tag, item, page or «*», reason]). Of several earlier tags on one page the
latest (the file's time) is the one that would stand.

--fix SOURCE: the settings that bring the orphans back the assembler's own way: the earlier returns that hold them put
back in «returns» before the ones in force, and «redowsed_pages» entries for every page the returns in force read, so
the earlier lines there are dropped as before. Printed; with --write-config written to facts-config.json (the old
«returns» kept under «returns_before_orphan_fix»). Then reassemble.

The assembler calls orphans() before it writes and refuses while any orphan stands (dowse-facts-assemble.py).
Read-only unless --write / --write-config. Ezri."""
import argparse, collections, csv, glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
DOWSE = os.path.join(G, "dowse")
csv.field_size_limit(sys.maxsize)
RET = re.compile(r"^facts-return-(?P<tag>.+)-(?P<n>\d+[a-z]?)\.md$")   # «-2a», «-2b»: a reader's pages split in two
HEAD = re.compile(r"^- \$\$\$ (.+?) \$\$\$")
_KEYS = None

def item_keys():
    """{item: key} and {key: item}, from OCR-ITEM-TABLE.tsv."""
    global _KEYS
    if _KEYS is None:
        a, b = {}, {}
        with open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") as fh:
            rows = csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t")
            for r in rows:
                if r.get("item") and r.get("key"): a[r["item"]] = r["key"]; b[r["key"]] = r["item"]
        _KEYS = (a, b)
    return _KEYS

def pages_map(pf, default_item=None):
    """(the pages covered {(item, page)}, a function l. K → (item, page) or None) of a pages file. A pages file of a
    source of one text has no «=== teksto» line: its pages are the source's item's (default_item)."""
    lines = open(pf, encoding="utf-8", errors="replace").read().split("\n")
    at, cov, item, ctx = [], set(), default_item, False
    for i, l in enumerate(lines, 1):
        mt = re.match(r"^=== teksto: (.+?) ===", l)
        if mt: item, ctx = mt.group(1).strip(), False; continue
        if l.startswith("=== kunteksto"): ctx = True; continue
        mp = re.match(r"^=== (?:page|¶) (\d+) ===", l)
        if mp and item:
            ctx = False; cov.add((item, int(mp.group(1)))); at.append((i, item, int(mp.group(1))))
    def where(k):
        best = None
        for i, it, p in at:
            if i <= k: best = (it, p)
            else: break
        return best
    return cov, where

def line_pages(line, where):
    """The (item, page) a return's line stands on: its own «key, PDF N» / «¶ N», else its «l. K» in the pages file."""
    k2i = item_keys()[1]
    m = re.search(r"(?:^|· )([a-z0-9][a-z0-9_.-]+), (?:PDF|¶) (\d+)\b", line)
    if m and m.group(1) in k2i: return (k2i[m.group(1)], int(m.group(2)))
    m = re.search(r"· l\. (\d+)\b", line)
    if m and where: return where(int(m.group(1)))
    return None

def returns_of(D):
    """{return file: (tag, n, mtime)} of a source's numbered reader returns."""
    out = {}
    for f in os.listdir(D):
        m = RET.match(f)
        if m and not re.search(r"-p\d+$", m.group("tag") + "-" + m.group("n")): out[f] = (m.group("tag"), m.group("n"), os.path.getmtime(os.path.join(D, f)))
    return out

def orphans(source, conf=None):
    """{(item, page): (return file, [lines])} of a source's orphans (see the docstring), and a note of what was not
    measurable."""
    D = os.path.join(DOWSE, source)
    if conf is None: conf = json.load(open(os.path.join(D, "facts-config.json"), encoding="utf-8"))
    inforce = set(conf.get("returns", []))
    rets = returns_of(D)
    old = {f: v for f, v in rets.items() if f not in inforce}
    if not old: return {}, ""
    cover, whole_items, note = set(), set(), []
    for f in inforce:
        m = RET.match(f)
        if not m: continue
        pf = os.path.join(D, f"facts-pages-{m.group('tag')}-{m.group('n').rstrip('abcdefghijklmnopqrstuvwxyz')}.txt")
        if os.path.exists(pf): cover |= pages_map(pf, conf.get("item"))[0]
        elif os.path.exists(os.path.join(D, f)):
            # a reader of the whole text: its lines name their items; it covers them whole
            for l in open(os.path.join(D, f), encoding="utf-8", errors="replace"):
                lp = line_pages(l, None)
                if lp: whole_items.add(lp[0])
    acc = {}
    for e in conf.get("superseded_accepted", []):
        acc[(e[0], e[1], str(e[2]))] = e[3] if len(e) > 3 else ""
    found = {}
    TT = {}
    for f, (tag, n, mt) in sorted(old.items(), key=lambda x: TT.setdefault(x[1][0], tag_time(D, x[1][0]))):   # oldest first: the latest stands
        pf = os.path.join(D, f"facts-pages-{tag}-{n.rstrip('abcdefghijklmnopqrstuvwxyz')}.txt")
        where = pages_map(pf, conf.get("item"))[1] if os.path.exists(pf) else None
        for l in open(os.path.join(D, f), encoding="utf-8", errors="replace"):
            if not HEAD.match(l): continue
            lp = line_pages(l, where)
            if lp is None: continue
            if lp in cover or lp[0] in whole_items: continue
            if (tag, lp[0], str(lp[1])) in acc or (tag, lp[0], "*") in acc: continue
            prev = found.get(lp)
            if prev is None or prev[0] != f:
                if prev is None or TT[rets[prev[0]][0]] <= TT[tag]: found[lp] = (f, [])
            if found[lp][0] == f: found[lp][1].append(l.rstrip("\n"))
    return found, "; ".join(note)

def in_profile(source, found):
    """How many orphan lines have a line of the same head on the same key and page in the profile."""
    pp = os.path.join(G, "profiles", "by-source", f"{source}-dowse.md")
    if not os.path.exists(pp): return None
    i2k = item_keys()[0]; have = collections.defaultdict(set)
    for l in open(pp, encoding="utf-8", errors="replace"):
        m = HEAD.match(l); p = re.search(r"([a-z0-9][a-z0-9_.-]+), (?:PDF|¶) (\d+)\b", l)
        if m and p: have[(p.group(1), int(p.group(2)))].add(m.group(1))
    n = 0
    for (item, pg), (f, ls) in found.items():
        for l in ls:
            h = HEAD.match(l).group(1)
            if h in have.get((i2k.get(item, ""), pg), ()): n += 1
    return n

def tag_time(D, tag):
    """When a tag's reading was briefed: the earliest time of its pages files (briefs are written once), else of its
    returns. Tags' letters are not in time order («2026-11-09e3»), so the files' times decide."""
    ts = [os.path.getmtime(p) for p in glob.glob(os.path.join(D, f"facts-pages-{tag}-*.txt")) if re.fullmatch(re.escape(f"facts-pages-{tag}-") + r"\d+\.txt", os.path.basename(p))]
    if not ts: ts = [os.path.getmtime(os.path.join(D, f)) for f, v in returns_of(D).items() if v[0] == tag]
    return min(ts) if ts else 0

def fix(source, conf=None):
    """The settings that bring the orphans back the assembler's own way, changing nothing else: the returns holding the
    orphans put back in «returns», and «redowsed_pages» listing every page of every return then in force with the
    readings kept on it. A page a return in force reads (by its pages file, or by a line of it citing the page, a
    context page included) keeps those readings, as before the fix (two readings of one page both stand, as they did),
    and a put-back reading only where it is later than all of them, or where the page is in force only by a line
    citing it (a context page: both stand); a page no return in force reads keeps the latest
    put-back reading (an October reading the redowse left out stands). Returns (new settings, returns put back, entries,
    orphans), or raises ValueError where it cannot be done by tool (a return with no pages file; «redowsed_pages» set)."""
    D = os.path.join(DOWSE, source)
    if conf is None: conf = json.load(open(os.path.join(D, "facts-config.json"), encoding="utf-8"))
    found, _ = orphans(source, conf)
    if not found: return conf, [], [], found
    if conf.get("redowsed_pages"): raise ValueError("«redowsed_pages» is already set: merge by hand")
    inforce = list(conf.get("returns", []))
    need = sorted({f for f, _ in found.values()})
    held_in, held_back = collections.defaultdict(set), collections.defaultdict(set)   # (item, page) → tags
    read_in = set()   # the pages a return in force was given as pages (not as context, nor only cited)
    for f in inforce + need:
        m = RET.match(f)
        if not m: continue
        pf = os.path.join(D, f"facts-pages-{m.group('tag')}-{m.group('n').rstrip('abcdefghijklmnopqrstuvwxyz')}.txt")
        if not os.path.exists(pf): raise ValueError(f"{f} has no pages file: its pages are not known")
        cov, where = pages_map(pf, conf.get("item"))
        tgt = held_in if f in inforce else held_back
        for ip in cov: tgt[ip].add(m.group("tag"))
        if f in inforce: read_in |= cov
        if f in inforce:   # the pages its lines cite (a context page too): kept as before
            for l in open(os.path.join(D, f), encoding="utf-8", errors="replace"):
                if HEAD.match(l):
                    lp = line_pages(l, where)
                    if lp: held_in[lp].add(m.group("tag"))
    tt = {t: tag_time(D, t) for d in (held_in, held_back) for ts in d.values() for t in ts}
    rp = collections.defaultdict(set)
    for ip in set(held_in) | set(held_back):
        keep = set(held_in.get(ip, ()))
        back = held_back.get(ip, set())
        if keep and ip not in read_in:   # in force only by a line citing it (a context page): the earlier reading stands too
            keep |= back
        elif keep:
            keep |= {t for t in back if tt[t] > max(tt[x] for x in held_in[ip])}
        elif back:
            keep = {max(back, key=lambda t: tt[t])}
        for t in keep: rp[(ip[0], t)].add(ip[1])
    new_rp = [{"notice": "redowse-orphan-check 2026-11-15", "item": it, "pages": sorted(ps), "tag": tag}
              for (it, tag), ps in sorted(rp.items())]
    conf2 = dict(conf)
    conf2["returns_before_orphan_fix"] = inforce
    conf2["returns"] = [r for r in need if r not in inforce] + inforce
    conf2["redowsed_pages"] = new_rp
    left, _ = orphans(source, conf2)
    if left: raise ValueError(f"{sum(len(v[1]) for v in left.values())} orphan lines left after the fix")
    return conf2, need, new_rp, found

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sources", nargs="*"); ap.add_argument("--write", metavar="REPORT.md")
    ap.add_argument("--fix", metavar="SOURCE"); ap.add_argument("--write-config", action="store_true")
    a = ap.parse_args()
    if a.fix:
        try: conf2, need, new_rp, found = fix(a.fix)
        except ValueError as e: sys.exit(f"{a.fix}: not by tool: {e}")
        print(f"{a.fix}: {sum(len(v[1]) for v in found.values())} orphan lines on {len(found)} pages; returns put back: {len(need)}; "
              f"redowsed_pages entries added: {len(new_rp)}")
        if a.write_config:
            p = os.path.join(DOWSE, a.fix, "facts-config.json")
            json.dump(conf2, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("written", os.path.relpath(p, ROOT))
        return
    srcs = a.sources or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(DOWSE, "*", "facts-config.json")))
    rows = []
    for s in srcs:
        try: found, note = orphans(s)
        except Exception as e: rows.append((s, "error", str(e)[:120], "", "", "")); continue
        if not found: continue
        nl = sum(len(v[1]) for v in found.values())
        tags = collections.Counter(RET.match(v[0]).group("tag") for v in found.values())
        heads = collections.Counter(HEAD.match(l).group(1) for v in found.values() for l in v[1])
        rows.append((s, nl, len(found), ", ".join(f"{t} ({n} pages)" for t, n in tags.most_common()), in_profile(s, found),
                     ", ".join(f"{h} {n}" for h, n in heads.most_common(6))))
    print(f"{len(srcs)} sources checked; {len([r for r in rows if r[1] != 'error'])} with orphans; "
          f"{sum(r[1] for r in rows if r[1] != 'error')} orphan lines")
    for r in rows: print(" | ".join(str(x) for x in r))
    if a.write:
        if os.path.exists(a.write): sys.exit(f"refusing: {a.write} exists")
        with open(a.write, "x", encoding="utf-8") as fh:
            fh.write("# Redowse orphans: lines of earlier readings on pages no reading in force covers\n\n"
                     f"`[GENERATED by tools/redowse-orphan-check.py over {len(srcs)} sources. Do not hand-edit — re-run it.]`\n\n"
                     "| source | orphan lines | pages | the earlier tags | of them in the profile | heads most affected |\n|---|---|---|---|---|---|\n")
            for r in rows: fh.write("| " + " | ".join(str(x) for x in r) + " |\n")
        print("wrote", a.write)

if __name__ == "__main__":
    main()
