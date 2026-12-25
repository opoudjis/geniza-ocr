#!/usr/bin/env python3
"""dowse-subject-scope — a periodical dowsed only where it names one of our subjects (dowse runbook D0 point 6).

    tools/dowse-subject-scope.py SOURCE --scope SCOPE.tsv [--card GLOB] [--write]

THE RULING (the editor, 2026-12-12 23:1x, of *Literatura Foiro*, cupel 30; 2026-12-13 00:1x: set the scope as that of
the bingo card, with the articles that concern only Zamenhof included). Our subjects are the bingo card's people, all its lists (`bingo-card/
bingo-card-v<latest>*.csv`: the card, lk1905, gazetaro, ndk, supplement); the full roster names nearly every page of a
modern magazine, whose own writers have profiles (`dowse/LF-SCOPE-SHARE-2026-12-13.md`: 84% of LF's pages, against
23% for the card). A page is in scope where it names a card person, and one page either side (an article running
over a page break; the plan the editor approved, 2026-12-12 23:5x).

THE TEST (the recupel measure's, tools/redowse-pages.py): a person's keys are the last part of the card stem and the
last word of the full name, folded, four letters or more; a page names the person where a key is among its
capitalised words (names()) in the preferred text (`sources/ocr-preferred/<item>.txt`, «=== page N ===» heads), and
the key is not a common word (common_word(), the case counts taken over the source's own texts). A word match, with no
OCR tolerance: the readers rule out a namesake or a town (Martin, Sabadell).

SCOPE.tsv: «source», «item», «pages», a row an item (the pooled search's scope; only the rows of SOURCE are read).
Writes, with --write, `dowse/<SOURCE>/scope.tsv` (create-only; dowse-brief-fill.py --propose-ranges honours it:
«text», the PDF pages in scope or «none», why) and `dowse/<SOURCE>/scope-subjects.tsv` (item, PDF page, the card keys
named there, «±1» for a page in only as a neighbour). Without --write it prints the counts. Miles, 2026-12-13.

THE ZAMENHOF-ONLY PAGES (the editor, 2026-12-13 02:5x, Ezri's QUEUE entry «LITERATURA FOIRO'S ZAMENHOF-ONLY PAGES»: «Reader
pass», over tool only, dropping them or keeping them). A page whose only card key is «zamenhof» is in scope only where a
blind reader judges a passage on it BIOGRAPHY (his life, family, deeds, writings, letters, ideas as his) and not
INVOCATION (the name as an emblem, a day, a street, a prize, a formula). Two steps:

    tools/dowse-subject-scope.py SOURCE --scope SCOPE.tsv --zamenhof-passages TAG [--parts 5] [--window 75]
        cuts the passages (WINDOW words either side of each mention, overlapping windows joined, a passage per run) and
        writes dowse/<SOURCE>/zamenhof-pass-TAG/: PASSAGES.tsv (id, item, page, words, text) and brief-pK.md, one a
        legilo, the passages inline (create-only)
    tools/dowse-subject-scope.py SOURCE --scope SCOPE.tsv --zamenhof-returns TAG --write
        reads return-pK.md («P0001<TAB>BIOGRAFIO|INVOKO», a line a passage; every passage must be judged), keeps the
        Zamenhof-only pages with a BIOGRAFIO passage, and writes scope.tsv and scope-subjects.tsv again: the old pair
        moved aside first as scope-before-TAG.tsv and scope-subjects-before-TAG.tsv (refused if those exist)"""
import argparse, collections, csv, glob, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("rp", os.path.join(ROOT, "tools", "redowse-pages.py"))
RP = importlib.util.module_from_spec(spec); spec.loader.exec_module(RP)
G = RP.G

def card_keys(pattern):
    files = sorted(glob.glob(os.path.join(G, "bingo-card", pattern)))
    if not files: sys.exit(f"no card file matches bingo-card/{pattern}")
    keys = collections.defaultdict(set)    # key -> stems
    for f in files:
        for r in csv.DictReader(open(f, encoding="utf-8")):
            for w in [r["stem"].split("-")[-1]] + r["full_name"].split()[-1:]:
                k = RP.fold(w)
                if len(k) >= 4: keys[k].add(r["stem"])
    return files, keys

def ranges(pp):
    pp = sorted(pp); out = []
    for p in pp:
        if out and p == out[-1][1] + 1: out[-1][1] = p
        else: out.append([p, p])
    return ",".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)

BRIEF = """# Legilo {k} de {n}: ĉu biografio aŭ invoko de Zamenhof?

Sube estas {m} eltiraĵoj el la revuo *Literatura Foiro* (1971–2025), ĉiu ĉirkaŭ mencio de la nomo «Zamenhof». Por ĉiu eltiraĵo
juĝu, kiel la teksto uzas la nomon:

- **BIOGRAFIO**: la teksto diras ion pri Zamenhof mem: lia vivo, familio, devenoj, studoj, laboro kiel kuracisto, loĝlokoj,
  vojaĝoj, agoj, rilatoj kun aliaj personoj, liaj verkoj, leteroj, tradukoj aŭ ideoj (ekzemple la hilelismo aŭ homaranismo)
  kiel liaj, lia morto aŭ tombo; aŭ historia fakto pri la frua movado, en kiu li agas.
- **INVOKO**: la nomo staras nur kiel emblemo aŭ formulo: Zamenhof-tago, strato, monumento, premio, jubileo, «la lingvo de
  Zamenhof», «ekde Zamenhof», citaĵo nomata laŭ li sen io pri li, preterpasa laŭdo aŭ dediĉo, adjektivo «zamenhofa».

Se la eltiraĵo havas ambaŭ, skribu BIOGRAFIO. Se la teksto estas tro difektita por juĝi, skribu BIOGRAFIO.

**Via respondo:** skribu per la ilo Write la dosieron `{ret}`, kun unu linio por ĉiu eltiraĵo, en la ordo de la listo: la
numero, tabo, kaj BIOGRAFIO aŭ INVOKO, nenio alia. Ekzemple:

    P0001	INVOKO
    P0002	BIOGRAFIO

Poste via lasta mesaĝo estu nur «Fino: {m} linioj».

## La eltiraĵoj

"""

def cut(t, window):
    """The passages of a page: WINDOW words either side of each «Zamenhof» (any form folding to it), runs joined."""
    ws = t.split(); hit = [j for j, w in enumerate(ws) if "zamenhof" in RP.fold(w)]
    runs = []
    for j in hit:
        a0, b0 = max(0, j - window), min(len(ws), j + window + 1)
        if runs and a0 <= runs[-1][1]: runs[-1][1] = max(runs[-1][1], b0)
        else: runs.append([a0, b0])
    return [" ".join(ws[x:y]) for x, y in runs]

def zamenhof_passages(a, D, texts, zonly):
    P = os.path.join(D, f"zamenhof-pass-{a.zamenhof_passages}")
    os.makedirs(P, exist_ok=False)
    ps = []
    for (i, p) in zonly:
        for s in cut(texts[i][p], a.window):
            ps.append((f"P{len(ps) + 1:04d}", i, p, s))
    words = sum(len(s.split()) for *_, s in ps)
    with open(os.path.join(P, "PASSAGES.tsv"), "x", encoding="utf-8") as o:
        o.write("id\titem\tpage\twords\ttext\n")
        for pid, i, p, s in ps: o.write(f"{pid}\t{i}\t{p}\t{len(s.split())}\t{s}\n")
    per = -(-words // a.parts); parts, cur, n = [], [], 0
    for x in ps:
        if cur and n + len(x[3].split()) > per and len(parts) < a.parts - 1: parts.append(cur); cur, n = [], 0
        cur.append(x); n += len(x[3].split())
    if cur: parts.append(cur)
    for k, part in enumerate(parts, 1):
        ret = os.path.join(P, f"return-p{k}.md")
        with open(os.path.join(P, f"brief-p{k}.md"), "x", encoding="utf-8") as o:
            o.write(BRIEF.format(k=k, n=len(parts), m=len(part), ret=ret))
            for pid, i, p, s in part: o.write(f"**{pid}** — {s}\n\n")
    print(f"  Zamenhof-only pages: {len(zonly)}; passages: {len(ps)}, {words:,} words; {len(parts)} briefs "
          f"({', '.join(str(sum(len(x[3].split()) for x in pt)) for pt in parts)} words) → {os.path.relpath(P, ROOT)}")

def zamenhof_returns(a, D, zonly):
    P = os.path.join(D, f"zamenhof-pass-{a.zamenhof_returns}")
    ps = {r["id"]: (r["item"], int(r["page"])) for r in csv.DictReader(open(os.path.join(P, "PASSAGES.tsv"), encoding="utf-8"),
                                                                          delimiter="\t", quoting=csv.QUOTE_NONE)}
    got = {}
    for f in sorted(glob.glob(os.path.join(P, "return-p*.md"))):
        for l in open(f, encoding="utf-8"):
            m = re.match(r"\s*\**(P\d{4})\**\s+(BIOGRAFIO|INVOKO)\b", l)
            if m: got[m.group(1)] = m.group(2)
    miss = sorted(set(ps) - set(got))
    if miss: sys.exit(f"refused: {len(miss)} passages not judged ({', '.join(miss[:8])} …)")
    print(f"  pass {a.zamenhof_returns}: {len(ps)} passages, BIOGRAFIO {sum(1 for v in got.values() if v == 'BIOGRAFIO')}, INVOKO {sum(1 for v in got.values() if v == 'INVOKO')}")
    return {ps[k] for k, v in got.items() if v == "BIOGRAFIO"} & set(zonly)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source"); ap.add_argument("--scope", required=True)
    ap.add_argument("--card", default=None, help="glob under bingo-card/ (default: the latest version's csv files)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--zamenhof-passages", metavar="TAG"); ap.add_argument("--zamenhof-returns", metavar="TAG")
    ap.add_argument("--parts", type=int, default=5); ap.add_argument("--window", type=int, default=75)
    a = ap.parse_args()
    if a.card is None:
        vs = sorted({re.match(r"bingo-card-v(\d+(?:\.\d+)*)", os.path.basename(f)).group(1)
                     for f in glob.glob(os.path.join(G, "bingo-card", "bingo-card-v*.csv"))},
                    key=lambda v: [int(x) for x in v.split(".")])
        a.card = f"bingo-card-v{vs[-1]}*.csv"
    files, keys = card_keys(a.card)
    items = [r["item"] for r in csv.DictReader(open(a.scope, encoding="utf-8"), delimiter="\t") if r["source"] == a.source]
    if not items: sys.exit(f"no rows of {a.source} in {a.scope}")
    texts = {i: RP.pages(os.path.join(G, "sources", "ocr-preferred", i + ".txt")) for i in items}
    cap, low = collections.Counter(), collections.Counter()
    for pp in texts.values():
        for t in pp.values():
            for w in re.findall(r"[\wĉĝĥĵŝŭĈĜĤĴŜŬ'-]{4,}", t):
                f = RP.fold(w)
                if f in keys: (cap if w[0].isupper() else low)[f] += 1
    for k in keys: RP._CASE[k] = (cap[k], low[k])
    named = {}
    for i, pp in texts.items():
        for p, t in pp.items():
            ks = {k for k in RP.names(t) & set(keys) if not RP.common_word(k)}
            if ks: named[(i, p)] = ks
    D = os.path.join(G, "dowse", a.source)
    zonly = sorted(k for k, ks in named.items() if ks == {"zamenhof"})
    if a.zamenhof_passages:
        return zamenhof_passages(a, D, texts, zonly)
    why_extra = ""
    if a.zamenhof_returns:
        bio = zamenhof_returns(a, D, zonly)
        for k in zonly:
            if k not in bio: del named[k]
        why_extra = f"; the Zamenhof-only pages only where a reader judged a passage BIOGRAFIO (pass {a.zamenhof_returns}: {len(bio)} of {len(zonly)})"
        print(f"  Zamenhof-only pages: {len(zonly)}, kept as BIOGRAFIO {len(bio)}")
    scope = collections.defaultdict(set)
    for (i, p) in named:
        for q in (p - 1, p, p + 1):
            if q in texts[i]: scope[i].add(q)
    total = sum(len(pp) for pp in texts.values()); kept = sum(len(v) for v in scope.values())
    print(f"{a.source}: {len(items)} items, {total} pages; card {', '.join(os.path.basename(f) for f in files)} ({len(keys)} keys)")
    print(f"  pages naming a card person: {len(named)}; with one page either side: {kept} ({100 * kept / total:.0f}%); items with none: {sum(1 for i in items if not scope[i])}")
    if not a.write: return
    os.makedirs(D, exist_ok=True)
    if a.zamenhof_returns:   # the old pair moved aside, never overwritten (P5)
        for f in ("scope", "scope-subjects"):
            old, kept = os.path.join(D, f + ".tsv"), os.path.join(D, f"{f}-before-{a.zamenhof_returns}.tsv")
            if os.path.exists(kept): sys.exit(f"refused: {os.path.relpath(kept, ROOT)} exists")
            if os.path.exists(old): os.rename(old, kept)
    with open(os.path.join(D, "scope.tsv"), "x", encoding="utf-8") as o:
        o.write(f"# text\tpages in scope\twhy (tools/dowse-subject-scope.py, the bingo card's people; the editor 2026-12-13: set the scope as the people of the bingo card, with the articles that concern Zamenhof alone also included{why_extra})\n")
        for i in items:
            pp = scope[i]
            if not pp: o.write(f"{i}\tnone\tno card person named\n"); continue
            n = sum(1 for p in pp if (i, p) in named)
            o.write(f"{i}\t{ranges(pp)}\t{n} pages naming a card person, {len(pp) - n} beside them, of {len(texts[i])}\n")
    with open(os.path.join(D, "scope-subjects.tsv"), "x", encoding="utf-8") as o:
        o.write("item\tPDF page\tcard keys named\n")
        for i in items:
            for p in sorted(scope[i]):
                o.write(f"{i}\t{p}\t{' '.join(sorted(named[(i, p)])) if (i, p) in named else '±1'}\n")
    print(f"  wrote {os.path.relpath(D, ROOT)}/scope.tsv and scope-subjects.tsv")

if __name__ == "__main__":
    main()
