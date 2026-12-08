#!/usr/bin/env python3
"""The second-copy check: which texts of a list repeat a text the corpus already holds, page by page (Miles, 2026-11-29;
the editor, via Ezri 17:5x: row 7's second-copy check; approved 17:5x).

    /opt/homebrew/bin/python3.14 tools/dowse-second-copies.py --row7 --out-stem <geniza>/ocr/runs/ROW7-SECOND-COPIES-<date> [--workers N] [--dry]
    /opt/homebrew/bin/python3.14 tools/dowse-second-copies.py --items FILE --out-stem …        (one item a line)

THE MEASURE is the editor's for Ludovikito's *Ludovikologiaj biografetoj* (2026-11-22 22:5x, he agreed that the second copies of Ludovikito’s Ludovikologiaj biografetoj should be left out;
dowse/PICARD-2026-11-11-BATCHES.md, «Redundant»): each page's six-word runs looked up in every other item's search text;
a run found in more than 5 items is dropped (a formula, a masthead, a common phrase); a page is SHARED with another item
where 8 runs or more, and a sixth or more of the page's runs, are in it. An item is HELD by another where half its judged
pages or more are shared with that one item; IN PART where 2 pages or more are shared with one item; else not held. A page
of fewer than 30 runs is not judged («short»).

THE TEXTS: the search text `sources/ocr-rendersearch/<item>.txt` (what `tools/ocr-dowse.py` searches), pages by its
«=== page N ===» lines; a born-digital text (`sources/born-digital-text/<item>.txt`) where it has no search text, by its
own page lines where it has them, else in blocks of 300 words («w1-300»). Words are folded for the match: lower case,
accents dropped (OCR loses them unevenly), letters and digits only, a hyphen at a line's end joined.

ROW 7 (`--row7`): «other secondary» of «The rest, not yet built» (the batches doc, 2026-11-25): each text's tier by
`tools/dowse-triage.py`'s own rules (imported, per item, as its main() does), tier 6; less the dowsed (its
DOWSED-ITEMS-LATEST.tsv rows with a readers tag), less row 2's born-digital backlog (`dowse/BORN-DIGITAL-UNBUILT-2026-11-21.tsv`),
less every item a dowse folder's `brief-config.json` names in «texts» (built).

EACH MATCH'S STATE: dowsed / built (a brief-config names it) / row7 (the list itself: dowse one of the two) / not built.

WRITES (create-only): <stem>.tsv, one row per item checked; <stem>-PAGES.tsv, one row per shared page (the evidence:
counts only, no text); <stem>.md, the review document for the editor's rulings (proposals only; the doubles method: read
both only on the editor's word). `--dry` prints the list's counts and writes nothing. Reads only the corpus; no corpus
lock taken (Ezri 18:0x: ruled by the editor). Workers: half the cores by default.
"""
import argparse, csv, glob, hashlib, importlib.util, json, os, re, sys, unicodedata
from collections import defaultdict, Counter
from multiprocessing import Pool
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
S = os.path.join(G, "sources")
RS = os.path.join(S, "ocr-rendersearch")
BD = os.path.join(S, "born-digital-text")
N, MAX_ITEMS, MIN_SHARED, FRACTION, MIN_RUNS, BLOCK = 6, 5, 8, 1 / 6, 30, 300
PAGE = re.compile(r"^=== page (\S+) ===\s*$", re.M)
WORD = re.compile(r"[^\W_]+")


def fold(t):
    t = re.sub(r"-\s*\n\s*", "", t)
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def pages_of(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    parts = PAGE.split(t)
    if len(parts) > 1:
        return [(parts[i], WORD.findall(fold(parts[i + 1]))) for i in range(1, len(parts) - 1, 2)]
    w = WORD.findall(fold(t))
    return [(f"w{i + 1}-{min(i + BLOCK, len(w))}", w[i:i + BLOCK]) for i in range(0, len(w), BLOCK)] or [("w0", [])]


def runs(words):
    if len(words) < N: return np.zeros(0, dtype=np.uint64)
    h = [int.from_bytes(hashlib.blake2b(" ".join(words[i:i + N]).encode(), digest_size=8).digest(), "little")
         for i in range(len(words) - N + 1)]
    return np.unique(np.array(h, dtype=np.uint64))


def text_path(it):
    p = os.path.join(RS, it + ".txt")
    return p if os.path.exists(p) else os.path.join(BD, it + ".txt")


def w_pages(it):   # pass 1: a listed item, page by page
    return it, [(lab, len(ws), runs(ws)) for lab, ws in pages_of(text_path(it))]


_R7 = None
def w_init(r7):
    global _R7; _R7 = r7
def w_hits(it):    # pass 2: any item, its runs that are also a listed item's
    allr = [r for _, ws in pages_of(text_path(it)) for r in [runs(ws)] if len(r)]
    if not allr: return it, np.zeros(0, dtype=np.uint64)
    u = np.unique(np.concatenate(allr))
    return it, u[np.isin(u, _R7, assume_unique=True)]


def load_triage():
    spec = importlib.util.spec_from_file_location("dowse_triage", os.path.join(ROOT, "tools", "dowse-triage.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def read_tsv(p):
    return list(csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))


def corpus_items():
    a = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(RS, "*.txt"))}
    return sorted(a | {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(BD, "*.txt"))})


def states():
    csv.field_size_limit(sys.maxsize)
    dowsed = {}
    for r in read_tsv(os.path.join(G, "dowse", "DOWSED-ITEMS-LATEST.tsv")):
        if r.get("readers_tag"): dowsed[re.sub(r"\.numbered$", "", r["item"])] = r["source"]
    built = {}
    for cf in glob.glob(os.path.join(G, "dowse", "*", "brief-config.json")):
        try: c = json.load(open(cf, encoding="utf-8"))
        except Exception: continue
        for t in (c.get("texts") or []) if isinstance(c, dict) else []:
            b = os.path.basename(t if isinstance(t, str) else str(t))
            built.setdefault(re.sub(r"(\.numbered)?\.txt$", "", b), os.path.basename(os.path.dirname(cf)))
    return dowsed, built


def row7(T, dowsed, built):
    """tier 6 by dowse-triage's rules, per item, as its main() keys them; less dowsed, row 2, built. → {item: (key, words)}"""
    csv.field_size_limit(sys.maxsize)
    rows = {r["item"]: r for r in read_tsv(os.path.join(G, "OCR-ITEM-TABLE.tsv"))}
    BDLABEL = {}
    for lf in sorted(glob.glob(os.path.join(G, "ocr", "lines", "BORN-DIGITAL-LINES-*-SIGNED-*.txt"))):
        for r in csv.DictReader((l for l in open(lf, encoding="utf-8") if not l.startswith("#") and l.strip()), delimiter="\t"):
            if r.get("item") and (r.get("label") or "").strip(): BDLABEL[r["item"].strip()] = r["label"].strip()
    texts = []
    for sub in ("ocr-preferred", "born-digital-text"):
        for f in glob.glob(os.path.join(S, sub, "*.txt")):
            n = len(open(f, encoding="utf-8", errors="replace").read().split())
            it = os.path.basename(f)[:-4]; r = rows.get(it)
            if not r:
                y = re.search(r"(1[89]\d\d|20[0-2]\d)", it)
                if sub == "born-digital-text" and it in BDLABEL:
                    texts.append((n, BDLABEL[it], BDLABEL[it], int(y.group(1)) if y else None, "", it)); continue
                texts.append((n, "[not in the item table] " + it, it, int(y.group(1)) if y else None, "", it)); continue
            key = (r.get("title_key") or "").strip() or it
            title = (r.get("title") or "").strip()
            if sub == "born-digital-text" and key == it and it in BDLABEL: key = BDLABEL[it]; title = title or BDLABEL[it]
            y = re.search(r"(1[6-9]\d\d|20\d\d)", r.get("year") or r.get("written") or "")
            texts.append((n, key, title, int(y.group(1)) if y else None, (r.get("kind") or "").strip(), it))
    nitems = Counter(key for _, key, _, _, _, _ in texts)
    row2 = {r["item"] for r in read_tsv(os.path.join(G, "dowse", "BORN-DIGITAL-UNBUILT-2026-11-21.tsv"))}
    out, why = {}, Counter()
    for n, key, title, year, kind, it in texts:
        if it in dowsed: why["dowsed"] += 1; continue
        t, _ = T.tier_of(key, title, year, kind, nitems[key] > 1)
        if t != "6": continue
        if it in row2: why["row 2"] += 1; continue
        if it in built: why["built"] += 1; continue
        out[it] = (key, n)
    return out, why, {it: (key, n) for n, key, _, _, _, it in texts}


def spans(labels):
    """page labels → «1-4, 7, 9-12» where they are numbers; else joined"""
    try: ns = sorted(int(x) for x in labels)
    except ValueError: return ", ".join(labels)
    out, a = [], None
    for i, n in enumerate(ns):
        if a is None: a = n
        if i + 1 == len(ns) or ns[i + 1] != n + 1: out.append(f"{a}" if a == n else f"{a}-{n}"); a = None
    return ", ".join(out)


STRETCH, FULL, GAP = 10, 0.75, 1   # GAP: page numbers that may be missing inside a stretch (a short page, a plate)


def whole_copies(stem):
    """WHOLE COPIES ONLY (the editor 2026-11-29 18:3x; 18:4x: ruled by the editor;
    18:5x ruled by the editor). From a check's <stem>.tsv and -PAGES.tsv: a page is a FULL REPEAT of a match where three-quarters
    of its runs or more are in it; a STRETCH is 10 or more such pages in a row (one missing page number, a short page or
    a plate, does not break it). The copy read instead is always one read whole (no chains). Only a stretch leaves, and only from the copy NOT read:
      - the match dowsed or built (A): the listed copy's stretch leaves, unless the listed copy is born-digital and the
        match is not (then kept, and flagged for the editor);
      - the match in the list itself (B): one copy read, the born-digital one where only one is, else the larger (the one
        that holds the other; a tie by name): the stretch leaves only from the other;
      - the match not built: kept, listed.
    Every other page goes to the dowse. Writes <stem>-WHOLE-COPIES.tsv and .md (create-only)."""
    csv.field_size_limit(sys.maxsize)
    outs = [stem + "-WHOLE-COPIES.tsv", stem + "-WHOLE-COPIES.md"]
    for o in outs:
        if os.path.exists(o): sys.exit(f"refused: {o} exists (create-only)")
    rows = {r["item"]: r for r in read_tsv(stem + ".tsv")}
    full, stt = defaultdict(set), {}
    for r in read_tsv(stem + "-PAGES.tsv"):
        stt[r["other"]] = r["other_state"]
        if int(r["shared"]) >= FULL * max(1, int(r["runs"])) and r["page"].isdigit(): full[(r["item"], r["other"])].add(int(r["page"]))
    bd = lambda it: os.path.exists(os.path.join(BD, it + ".txt")) and not os.path.exists(os.path.join(S, "ocr-preferred", it + ".txt"))
    W = lambda it: int(rows[it]["words"])
    def stretches(ps):
        out, cur = [], []
        for p in sorted(ps):
            if cur and p - cur[-1] > GAP + 1:
                if len(cur) >= STRETCH: out.append(cur)
                cur = []
            cur.append(p)
        if len(cur) >= STRETCH: out.append(cur)
        return out
    def read_first(x, y):   # of a pair inside the list, the copy read
        if bd(x) != bd(y): return x if bd(x) else y
        return max((x, y), key=lambda z: (W(z), z))
    res, kept = [], []
    for (it, o), ps in sorted(full.items()):
        st = stretches(ps)
        if not st: continue
        s = "row7" if o in rows else stt[o].split(" ")[0]
        n = sum(len(x) for x in st); pp = [p for x in st for p in x]
        rec = (it, o, stt.get(o, "") if o not in rows else "in the list", n, int(rows[it]["pages"]),
               round(W(it) * n / max(1, int(rows[it]["pages"]))), spans([str(p) for p in pp]))
        if s in ("dowsed", "built"):
            if bd(it) and not bd(o): kept.append(rec + ("the listed copy is born-digital, the match OCR: for the editor",))
            else: res.append(rec + ("A: the match " + s + ("; the match born-digital" if bd(o) else ""),))
        elif s == "row7":
            if read_first(it, o) == o: res.append(rec + ("B: the pair's other copy is read" + (" (born-digital)" if bd(o) and not bd(it) else " (it holds this one)"),))
            else: kept.append(rec + ("B: this is the copy read",))
        else: kept.append(rec + ("the match not built: both kept for now",))
    # NO CHAINS (18:5x): the copy read instead must itself be read whole, never one whose own stretch leaves (Tolstoj_und_
    # Esperanto's first match was the Jahrhundert volume that itself left for Esperanto_Stalinismus): an item keeps only
    # the candidates whose match is outside the list or not left out; one without any is kept whole; to a fixed point
    cands = defaultdict(list)
    for r in res: cands[r[0]].append(r)
    left = set(cands); changed = True
    while changed:
        changed = False
        for it in sorted(left):
            if not [r for r in cands[it] if r[1] not in rows or r[1] not in left]:
                left.discard(it); changed = True
                kept.extend(r[:7] + ("its other copy is itself left out: kept whole",) for r in cands[it])
    # one copy of an item leaves once: where two matches give stretches, the larger stretch
    best = {}
    for it in left:
        for r in cands[it]:
            if (r[1] not in rows or r[1] not in left) and (it not in best or r[3] > best[it][3]): best[it] = r
    res = sorted(best.values(), key=lambda r: -r[5])
    hdr = "item\tmatch\tmatch_state\tpages_left_out\titem_pages\tabout_words\tpages\twhy\n"
    with open(outs[0], "x", encoding="utf-8") as f:
        f.write(f"# GENERATED by tools/dowse-second-copies.py --whole-from: whole copies only (a stretch of {STRETCH}+ pages, each "
                f"{FULL:.0%}+ of its six-word runs in one match); LEFT OUT rows first, then KEPT rows (both read). The editor "
                f"2026-11-29 18:5x approved.\nstatus\t" + hdr)
        for r in res: f.write("LEFT OUT\t" + "\t".join(str(x) for x in r) + "\n")
        for r in kept: f.write("KEPT\t" + "\t".join(str(x) for x in r) + "\n")
    L = ["# Whole copies left out of the dowse", "",
         f"`[GENERATED by tools/dowse-second-copies.py --whole-from {os.path.basename(stem)}; the editor 2026-11-29: whole copies "
         f"only, every other page to the dowse (approved 18:5x). A stretch = {STRETCH} or more pages in a row, each repeating "
         f"{FULL:.0%} or more of its six-word runs from one other copy. Words «about»: the item's words × its pages left out ÷ "
         f"its pages.]`", "",
         f"**Left out:** {len(res)} items, {sum(r[3] for r in res):,} pages, about {sum(r[5] for r in res):,} words. "
         f"**Kept, both copies read:** {len(kept)} stretches.", "",
         "| item | pages left out (PDF) | of its pages | about words | the copy read instead | why |", "|---|---|---|---|---|---|"]
    L += [f"| `{r[0]}` | {r[6]} | {r[3]} of {r[4]} | {r[5]:,} | `{r[1]}` ({r[2]}) | {r[7]} |" for r in res]
    L += ["", "## Kept", "", "| item | its stretch | the other copy | why |", "|---|---|---|---|"]
    L += [f"| `{r[0]}` | {r[6]} ({r[3]} p.) | `{r[1]}` ({r[2]}) | {r[7]} |" for r in kept]
    open(outs[1], "x", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"wrote {outs[0]} and {outs[1]}: left out {len(res)} items, {sum(r[3] for r in res)} pages, about "
          f"{sum(r[5] for r in res):,} words; kept {len(kept)}")
    for r in res: print(f"  OUT {r[0][:55]} {r[3]}/{r[4]} ≈{r[5]:,} → {r[1][:40]} [{r[7][:40]}]")
    for r in kept: print(f"  KEPT {r[0][:55]} → {r[1][:40]} [{r[7][:50]}]")


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--row7", action="store_true"); g.add_argument("--items")
    g.add_argument("--whole-from", metavar="STEM", help="whole copies only, from a check's <STEM>.tsv and -PAGES.tsv")
    ap.add_argument("--out-stem"); ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.whole_from: return whole_copies(a.whole_from)
    if not a.out_stem: sys.exit("--out-stem is needed")
    outs = [a.out_stem + s for s in (".tsv", "-PAGES.tsv", ".md")]
    for o in outs:
        if os.path.exists(o): sys.exit(f"refused: {o} exists (create-only)")
    dowsed, built = states()
    T = load_triage()
    r7, why, allkeys = row7(T, dowsed, built)
    if a.items:
        want = [l.strip() for l in open(a.items, encoding="utf-8") if l.strip() and not l.startswith("#")]
        r7 = {it: allkeys.get(it, (it, 0)) for it in want}
    have = set(corpus_items())
    nosearch = sorted(it for it in r7 if it not in have)
    lst = sorted(it for it in r7 if it in have)
    print(f"list: {len(r7):,} items, {sum(n for _, n in r7.values()):,} words; taken out before it: {dict(why)}; "
          f"without a search or born-digital text: {len(nosearch)}; corpus texts: {len(have):,}; workers {a.workers}", flush=True)
    if a.dry:
        for it in nosearch[:10]: print("  no text:", it)
        return
    with Pool(a.workers) as p:
        P1 = dict(p.imap_unordered(w_pages, lst, chunksize=8))
    pid, H = [], []
    pages = []   # (item, label, words, nruns)
    for it in lst:
        for lab, nw, r in P1[it]:
            k = len(pages); pages.append((it, lab, nw, len(r)))
            if len(r): pid.append(np.full(len(r), k, dtype=np.int64)); H.append(r)
    H = np.concatenate(H); pid = np.concatenate(pid)
    R7 = np.unique(H)
    print(f"pass 1: {len(lst):,} items, {len(pages):,} pages, {len(H):,} page runs, {len(R7):,} distinct", flush=True)
    del P1
    hits = {}
    with Pool(a.workers, initializer=w_init, initargs=(R7,)) as p:
        for i, (it, u) in enumerate(p.imap_unordered(w_hits, sorted(have), chunksize=16)):
            if len(u): hits[it] = u
            if (i + 1) % 1000 == 0: print(f"  pass 2: {i + 1:,} of {len(have):,}", flush=True)
    allh, cnt = np.unique(np.concatenate(list(hits.values())), return_counts=True)
    keep = allh[cnt <= MAX_ITEMS]
    print(f"pass 2: {len(hits):,} items share a run with the list; runs kept {len(keep):,} of {len(allh):,} (in ≤{MAX_ITEMS} items)", flush=True)
    m = np.isin(H, keep); H, pid = H[m], pid[m]
    o = np.argsort(H, kind="stable"); H, pid = H[o], pid[o]
    kept_runs = np.bincount(pid, minlength=len(pages))
    idx = {it: k for k, it in enumerate(lst)}
    shared = defaultdict(dict)   # page id → {other: n}
    for ot, u in hits.items():
        u = u[np.isin(u, keep, assume_unique=True)]
        if not len(u): continue
        lo = np.searchsorted(H, u, "left"); hi = np.searchsorted(H, u, "right"); c = hi - lo
        tot = int(c.sum())
        if not tot: continue
        ix = np.repeat(lo, c) + (np.arange(tot) - np.repeat(np.cumsum(c) - c, c))
        pc = np.bincount(pid[ix], minlength=len(pages))
        for k in np.nonzero(pc >= MIN_SHARED)[0]:
            if pages[k][0] != ot: shared[int(k)][ot] = int(pc[k])
    def state(ot):
        if ot in dowsed: return f"dowsed (dowse/{dowsed[ot]})"
        if ot in built: return f"built (dowse/{built[ot]})"
        if ot in idx: return "row7"
        return "not built"
    byitem = defaultdict(list)
    for k, pg in enumerate(pages): byitem[pg[0]].append(k)
    rows, prow = [], []
    for it in lst:
        ks = byitem[it]; judged = [k for k in ks if pages[k][3] >= MIN_RUNS]
        per = defaultdict(list)
        for k in judged:
            for ot, n in shared.get(k, {}).items():
                if n >= pages[k][3] * FRACTION:
                    per[ot].append(k); prow.append((it, pages[k][1], pages[k][3], int(kept_runs[k]), ot, n, state(ot)))
        best = max(per, key=lambda x: (len(per[x]), x in dowsed, x in built), default="")
        nb = len(per[best]) if best else 0
        verdict = ("HELD" if judged and nb * 2 >= len(judged) else "IN PART" if nb >= 2 else "not held")
        others = "; ".join(f"{ot} [{state(ot)}] {len(ks_)} p. ({spans([pages[k][1] for k in ks_])})"
                           for ot, ks_ in sorted(per.items(), key=lambda x: -len(x[1]))[:4])
        rows.append((it, r7[it][0], r7[it][1], len(ks), len(judged), verdict, best, state(best) if best else "", nb,
                     spans([pages[k][1] for k in per[best]]) if best else "", others))
    with open(outs[0], "x", encoding="utf-8") as f:
        f.write(f"# GENERATED by tools/dowse-second-copies.py ({'row 7' if a.row7 else a.items}); the measure: six-word runs, "
                f"runs in more than {MAX_ITEMS} items dropped, a page shared at {MIN_SHARED}+ runs and a sixth of its runs; HELD = "
                f"half the judged pages (≥{MIN_RUNS} runs) shared with one item. Proposals for the editor's rulings.\n")
        f.write("item\ttitle_key\twords\tpages\tpages_judged\tverdict\tbest_match\tbest_state\tpages_shared\tshared_pages\tall_matches\n")
        for r in rows: f.write("\t".join(str(x) for x in r) + "\n")
    with open(outs[1], "x", encoding="utf-8") as f:
        f.write("# GENERATED by tools/dowse-second-copies.py: each shared page (counts only).\n")
        f.write("item\tpage\truns\truns_kept\tother\tshared\tother_state\n")
        for r in prow: f.write("\t".join(str(x) for x in r) + "\n")
    V = Counter(r[5] for r in rows)
    VW = Counter(); [VW.update({r[5]: r[2]}) for r in rows]
    ST = Counter((r[5], r[7].split(" ")[0]) for r in rows if r[5] != "not held")
    L = [f"# The second-copy check{' of row 7' if a.row7 else ''}: proposals", "",
         f"`[GENERATED by tools/dowse-second-copies.py; the evidence {os.path.basename(outs[0])} and {os.path.basename(outs[1])}. "
         f"The measure is the editor's for Ludovikito (2026-11-22): six-word runs, runs in more than {MAX_ITEMS} items dropped, a "
         f"page shared at {MIN_SHARED} runs and a sixth of its own; HELD = half the judged pages or more shared with one item; "
         f"IN PART = 2 pages or more. Read both only on the editor's word.]`", "",
         f"{len(rows):,} items checked ({sum(r[2] for r in rows):,} words); {len(nosearch)} without a text.", "",
         "| verdict | items | words |", "|---|---|---|"]
    L += [f"| {v} | {V[v]:,} | {VW[v]:,} |" for v in ("HELD", "IN PART", "not held")]
    L += ["", "| verdict | the match is | items |", "|---|---|---|"] + [f"| {v} | {s} | {n} |" for (v, s), n in sorted(ST.items())]
    for v in ("HELD", "IN PART"):
        L += ["", f"## {v}", "", "| item | words | judged | shared with | its state | pages | other matches |", "|---|---|---|---|---|---|---|"]
        for r in sorted((r for r in rows if r[5] == v), key=lambda r: (r[7], -r[2])):
            L.append(f"| {r[0].replace('|', '/')} | {r[2]:,} | {r[4]} | {r[6].replace('|', '/')} | {r[7]} | {r[8]}: {r[9]} | {r[10].replace('|', '/')[:300]} |")
    if nosearch: L += ["", "## Without a text", ""] + [f"- {x}" for x in nosearch]
    with open(outs[2], "x", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
    print(f"wrote {outs[0]}, {outs[1]}, {outs[2]}: " + ", ".join(f"{v} {V[v]}" for v in ("HELD", "IN PART", "not held")))


if __name__ == "__main__":
    main()
