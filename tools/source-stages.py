#!/usr/bin/env python3
"""The stage every source has reached at a release of the prosopography (the publishing runbook, «The sources' stages at the
release»; the editor, 2026-11-11).

    source-stages.py snapshot VERSION DATE [--write]     the stage of every item now, recorded as VERSION's (dated DATE)
        --sinter-frozen   an item harvested since the last version recorded at dowse, not sinter (the smelt freeze, 2026-11-18)
        --release-facts FACTS.csv --freeze-date DATE   with --sinter-frozen: a run (a source) the release's tables cite stays
                          at sinter, every item of it harvested now and read by DATE (its readers' tag in dowse/DOWSED-ITEMS-LATEST.tsv
                          dated DATE or earlier): the release's biographies use the run (Miles, 2026-12-09; the editor; 0.2's profiles were frozen on 2026-11-16, after 0.1's snapshot of
                          11-10). A run is judged whole: judged issue by issue (whether a biography cites that issue), runs read and
                          harvested together were split into «(parte)» (the editor)
        --replace         VERSION's rows taken again (a provisional version, retaken at each page update until its release)
    source-stages.py show                                 the counts, item and source, of each stage at each version

An item's stage, the most advanced it has reached:
  sinter  its facts harvested into the profiles (dowse/DOWSED-ITEMS-LATEST.tsv, an item with a readers' tag);
  dowse   read by the readers, not yet harvested (a reader's page list in a dowse folder, «=== teksto: ITEM ===» in
          facts-pages-‹tag›-‹n›.txt, with that reader's return filed, facts-return-‹tag›-‹n›*.md);
  cupel   its text in the corpus (sources/ocr-preferred/ or born-digital-text/), not yet read;
  blank   in the item table (OCR-ITEM-TABLE.tsv), no text yet.
A source («unit»): the item's signed siglum (profiles/SIGLA.tsv), else its title key in the item table, else the item itself.
Writes dowse/ETAPOJ.tsv (item, unit, version, date, stage), adding VERSION's rows; refused if VERSION is there already.
tools/dowse-done.py reads it for the page of sources (published/genizo/pages/legitaj-fontoj.md): the column «Etapo» and one
table for each stage below sinter. Without --write, the counts only. No network. Ezri, 2026-11-11."""
import json, collections, csv, glob, os, re, sys
import sigla

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
OUT = os.path.join(G, "dowse", "ETAPOJ.tsv")
ORDER = ["blank", "cupel", "dowse", "sinter"]
csv.field_size_limit(sys.maxsize)


def table():
    rows = {}
    for r in csv.DictReader((l for l in open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        rows[r["item"]] = r
    return rows


def unit_of(item, rows, cache={}):
    if item in cache: return cache[item]
    r = rows.get(item, {})
    key = (r.get("key") or "").strip() or item
    u = None
    for rx, row, _ in sigla.load():   # a pattern may name the item's key or the item itself («^ANNO_e1a_», GermEsp)
        # (and the item's name as a key: «reu-blanke_historio_de_laborista_movado_2008.numbered» for Blan2008, 2026-11-11)
        norm = re.sub(r"\.numbered$", "", item).replace("_", "-")
        if (rx.search(key) or rx.search(item) or rx.search(norm)) and row.get("status") == "signed": u = row["siglum"]; break
    cache[item] = u or (r.get("title_key") or "").strip() or item
    return cache[item]


def stages_now():
    rows = table()
    st = {it: "blank" for it in rows}
    for sub in ("ocr-preferred", "born-digital-text"):
        for f in glob.glob(os.path.join(G, "sources", sub, "*.txt")):
            st[os.path.basename(f)[:-4]] = "cupel"
    # the readers' reads: a reader's page list names its texts; it counts once that reader's return is filed
    for d in glob.glob(os.path.join(G, "dowse", "*")):
        if not os.path.isdir(d): continue
        names = set(os.listdir(d))
        # a return counts once filed whole (its pieces «-pK.md» joined by step 6): a piece alone may be one set aside
        # (2026-11-11: Germana Esperantisto's batch 28, its pieces left out at «ge», relaunched as «ge2»)
        done = {m.group(1) for n in names for m in [re.match(r"facts-return-(.+?-\d+)\.md$", n)] if m}
        for n in names:
            m = re.match(r"facts-pages-(.+?-\d+)\.txt$", n)
            if not m or m.group(1) not in done: continue
            seen = set()
            with open(os.path.join(d, n), encoding="utf-8", errors="replace") as fh:
                for l in fh:
                    t = re.match(r"=== teksto: (.+?) ===\s*$", l)
                    if t: seen.add(t.group(1))
            # a source of one text writes no «=== teksto:» header in its pages files (2026-11-11, Miles: Blanke 1985 and
            # 1999, Clark 1907, Drezen's three books and Blanke 2008 were taken for «cupel» in 0.1's snapshot): its
            # brief-config.json's texts, then
            if not seen and "brief-config.json" in names:
                try: tx = json.load(open(os.path.join(d, "brief-config.json"), encoding="utf-8")).get("texts", [])
                except ValueError: tx = []
                if isinstance(tx, str): tx = re.findall(r"'([^']+)'", tx)
                seen = {os.path.basename(x)[:-4] if x.endswith(".txt") else os.path.basename(x) for x in tx}
            for it in seen:
                if ORDER.index(st.get(it, "blank")) < ORDER.index("dowse"): st[it] = "dowse"
    dp = os.path.join(G, "dowse", "DOWSED-ITEMS-LATEST.tsv")
    # A HAND-ENTERED SOURCE (the editor 2026-11-18: some hand-entered sources, among them AmChess Bull, BAnQ, BiogCanFr and FamSearch, were used at the dowse and even sinter stages but appear under cupel in legitaj-fontoj; the fix, his approved
    # 20:4x): a facts file written by hand has no readers' tag, so its items counted as cupel; a source with no readers' tag
    # whose dowse folder holds no filed return (not an older dowse by readers) counts by its facts file: sinter
    def hand(src, cache={}):
        if src not in cache:
            d = os.path.join(G, "dowse", src)
            cache[src] = not (os.path.isdir(d) and any(re.match(r"facts-return-.+\.md$", n) for n in os.listdir(d)))
        return cache[src]
    for r in csv.DictReader((l for l in open(dp, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        if (r.get("readers_tag") or "").strip() or hand(r["source"]): st[r["item"]] = "sinter"
    # WHAT WAITS FOR NO READER (2026-12-25, Miles; the editor: pointed out that some texts had been left out
    # deliberately and that those should not be counted): dowse/NOT-TO-READ.tsv, each text with its reason. Read by a tool or by hand: its facts are in the profiles,
    # sinter; a second copy, a text left out on purpose or not corpus: not counted. Only a text still at «cupel» is touched,
    # so one read later after all counts by its reading
    for it, v in not_to_read().items():
        if st.get(it) != "cupel": continue
        if v in READ: st[it] = "sinter"
        elif v in UNCOUNTED: del st[it]
    return st, rows


READ, UNCOUNTED = {"read-by-tool", "read-by-hand"}, {"copy", "left-out", "not-corpus"}


def not_to_read():
    p = os.path.join(G, "dowse", "NOT-TO-READ.tsv")
    if not os.path.exists(p): return {}
    return {r["item"]: r["verdict"] for r in csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE)}


def read_out():
    if not os.path.exists(OUT): return []
    return list(csv.DictReader(open(OUT, encoding="utf-8"), delimiter="\t"))


def history():
    """{item: [(version, stage), …]} in version order, and {item: unit} by the newest snapshot"""
    h, unit = collections.defaultdict(list), {}
    vkey = lambda v: [int(x) for x in re.findall(r"\d+", v)]
    for r in sorted(read_out(), key=lambda r: vkey(r["version"])):
        h[r["item"]].append((r["version"], r["stage"])); unit[r["item"]] = r["unit"]
    return h, unit


def etapo(items, h):
    """the column: each version and the stage the group's items had then (their least advanced), a stage given only when it
    changes, nothing after sinter («0.1 dowse 0.2 sinter»)"""
    vs = sorted({v for it in items for v, _ in h.get(it, [])}, key=lambda v: [int(x) for x in re.findall(r"\d+", v)])
    out, last = [], None
    for v in vs:
        ss = [s for it in items for vv, s in h.get(it, []) if vv == v]
        if not ss: continue
        s = min(ss, key=ORDER.index)
        if s != last: out.append(f"{v} {s}"); last = s
        if s == "sinter": break
    return " ".join(out)


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("snapshot", "show"): sys.exit(__doc__)
    if a[0] == "show":
        h, unit = history()
        for v in sorted({x for l in h.values() for x, _ in l}):
            c = collections.Counter(s for l in h.values() for x, s in l if x == v)
            u = collections.defaultdict(set)
            for it, l in h.items():
                for x, s in l:
                    if x == v: u[s].add(unit[it])
            print(v, {s: f"{c[s]} items, {len(u[s])} sources" for s in ORDER if c[s]})
        return
    if len(a) < 3: sys.exit("snapshot VERSION DATE [--sinter-frozen] [--replace] [--write]")
    ver, date, write = a[1], a[2], "--write" in a
    old = read_out()
    if any(r["version"] == ver for r in old) and "--replace" not in a: sys.exit(f"{ver} is already in {os.path.relpath(OUT, G)}")
    st, rows = stages_now()
    # THE SMELT FREEZE (the editor 2026-11-18 12:3x: whatever was cupelled since the last cut-off goes in as 0.2 cupel, whatever was dowsed since then as 0.2 dowse, and nothing goes in as 0.2 sinter until the smelt freeze is lifted): with
    # --sinter-frozen, an item harvested now that was not at sinter in an earlier version is recorded at dowse; with
    # --replace, VERSION's rows are taken again (a provisional version, retaken at each page update until its release)
    if "--sinter-frozen" in a:
        was = {r["item"] for r in old if r["version"] != ver and r["stage"] == "sinter"}
        cited = set()
        if "--release-facts" in a:
            import csv as _csv
            _csv.field_size_limit(sys.maxsize)
            for r in _csv.DictReader(open(a[a.index("--release-facts") + 1], encoding="utf-8")):
                cited.add((r.get("locator") or "").split(",")[0].strip())
        cited_units = {unit_of(it, rows) for it in rows if it in cited or (rows.get(it, {}).get("key") or "").strip() in cited}
        freeze = a[a.index("--freeze-date") + 1] if "--freeze-date" in a else None
        if cited and not freeze: sys.exit("--release-facts wants --freeze-date (the date the release's profiles were frozen)")
        rtag = {}
        dl = os.path.join(G, "dowse", "DOWSED-ITEMS-LATEST.tsv")
        if os.path.exists(dl):
            for l in open(dl, encoding="utf-8"):
                f = l.rstrip("\n").split("\t")
                if len(f) > 4 and not l.startswith("#"): rtag[f[0]] = f[4]
        def used(it):   # an item the tables cite always; the rest of a cited run if read by the freeze (a run re-read later
            # carries its newer readers' tag: the Enciklopedio's redowse of 2026-11-30)
            if it in cited or (rows.get(it, {}).get("key") or "").strip() in cited: return True
            if unit_of(it, rows) not in cited_units: return False
            m = re.match(r"\d{4}-\d{2}-\d{2}", rtag.get(it, ""))
            return bool(m) and m.group(0) <= freeze
        held = [it for it, s in st.items() if s == "sinter" and it not in was and not used(it)]
        if cited: print(f"the release's tables cite {len(cited_units):,} runs; their items harvested since the last version and read by {freeze}: "
                        f"{sum(1 for it, s in st.items() if s == 'sinter' and it not in was and used(it)):,}, kept at sinter")
        for it in held: st[it] = "dowse"
        print(f"the smelt freeze: {len(held):,} items harvested since the last version recorded at dowse, not sinter")
    c = collections.Counter(st.values())
    us = collections.defaultdict(set)
    for it, s in st.items(): us[s].add(unit_of(it, rows))
    print(f"{ver} ({date}): " + "; ".join(f"{s} {c[s]:,} items in {len(us[s]):,} sources" for s in reversed(ORDER)))
    if not write: print("(the counts only; --write records them)"); return
    if any(r["version"] == ver for r in old):   # --replace: the other versions' rows kept as they are, VERSION's taken anew
        keep = [l for i, l in enumerate(open(OUT, encoding="utf-8")) if i == 0 or l.split("\t")[2] != ver]
        n = len(open(OUT, encoding="utf-8").readlines()) - len(keep)
        open(OUT, "w", encoding="utf-8").write("".join(keep))
        print(f"{n:,} rows of {ver} dropped, to be taken again")
    new = not os.path.exists(OUT)
    with open(OUT, "a", encoding="utf-8") as fh:
        if new: fh.write("item\tunit\tversion\tdate\tstage\n")
        for it in sorted(st): fh.write(f"{it}\t{unit_of(it, rows)}\t{ver}\t{date}\t{st[it]}\n")
    print("written", os.path.relpath(OUT, G))


if __name__ == "__main__":
    main()
