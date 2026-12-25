#!/usr/bin/env python3
"""page-cache-prune — the page-image cache folders past their week, listed, then deleted on the editor's word (2026-10-31).

    python3 tools/page-cache-prune.py --report <new .md>                     # lists only
    python3 tools/page-cache-prune.py --report <new .md> --delete [--orphans]  # deletes what the report calls DUE
    … [--as-of YYYY-MM-DD]   # the week counted from that day: a batch's cache taken early, on the editor's word only

--as-of (2026-11-13): the editor ruled cupel23's cache (signed 2026-11-07, due 2026-11-14) deleted a day early, the disk at
56 GiB free before cupel24a's C0; the report's heading names the day used.

WHY (run sheet C13: a batch's cached page images go one week after its signature, the editor 2026-10-14; the editor,
2026-10-31 18:2x: the cache had not been cleared back past a week, «OraLibroDeLaEsperantoMovado_1887_kul46892 modified
14 Oct, 2 GB»). C13 put each batch's date in the QUEUE and left the deletion to be remembered; it was not done.
(2026-12-17, the editor to the debt review's step 2, CU8: the newest full list by its date, not its name; a
WITHDRAWN copy past its week DUE even with no PDF; WAIT rows listed; the report written first and each deletion added
as it is done.)
WHAT. Every folder of geniza/sources/page-image-cache.noindex/ is one item's renders, filed as:
  DUE       signed (an ACCEPTED or WITHDRAWN line in a geniza/ocr/lines/*SIGNED* file) 7 or more days ago, by the
            file's date; its PDF on the newest full list exists (a later pass renders again from it);
  WAIT      signed less than 7 days ago, or on the list and not yet signed (a batch running);
  ORPHAN    on no full list (a withdrawn or ruled-out copy, or renders made outside the cupel): deleted only with
            --orphans;
  NO-PDF    signed and due, but its PDF is not on disk: kept, named;
  SINTER    signed and past its week, but not yet through the sinter (2026-12-17, CU23; the cupel runbook's rule 2, the
            editor 2026-12-13 22:2x: a batch's cache is kept until the sources it fed have been through the sinter):
            released only when a round of `geniza/dowse/SINTER-ROUNDS.tsv` (Ezri's, one row a round) is closed on a
            harvest later than the item's dowse, the newest dowse return (`dowse/*/facts-return-*.md`, joined ones)
            that cites the item by its stem or its key (OCR-ITEM-KEYS.tsv); an item no return cites is not dowsed yet,
            and held. With no closed round, every signed item is held. A WITHDRAWN copy is never dowsed: DUE as
            before. --ignore-sinter, on the editor's word only, skips the test (the report says so).
Reading the returns takes a minute or so (about 36,000 files). Sizes from the files' bytes. Not the G1 ink cache (geniza/sources/ocr-work/g1-ink-cache.noindex/), never touched.
WRITE-SET: --report (create-only); with --delete, the DUE (and with --orphans the ORPHAN) folders removed, each listed in
the report. Refuses to delete while the chain lock stands (tools/corpus_locks.py).
"""
import argparse, datetime, glob, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
G = os.path.join(REPO, "published", "heterophony-resources", "geniza")
CACHE = os.path.join(G, "sources", "page-image-cache.noindex")
LINE = re.compile(r"^(ACCEPTED|WITHDRAWN): (.+?) \| ")   # the whole stem, spaces and all (2026-12-15: «\S+» missed six cupel 29 books)


def signed_dates():
    """stem → (the latest signed file's date, its line's kind: ACCEPTED or WITHDRAWN)"""
    out = {}
    for f in glob.glob(os.path.join(G, "ocr", "lines", "*SIGNED*")):
        d = re.search(r"(\d{4}-\d\d-\d\d)", os.path.basename(f))
        if not d: continue
        for l in open(f, encoding="utf-8"):
            m = LINE.match(l)
            if m and d[1] >= out.get(m[2], ("", ""))[0]: out[m[2]] = (d[1], m[1])
    return out


def full_list():
    # the newest by the date in its name, then by its time on disk (built 2026-12-17, CU8: by name alone `…-cupel32.txt`
    # sorted after `…-cupel32-3.txt`, «.» after «-», and the older list was read)
    def newest(f):
        d = re.search(r"OCR-PDF-LIST-(\d{4}-\d\d-\d\d)", os.path.basename(f))
        return (d[1] if d else "", os.path.getmtime(f))
    lists = sorted((f for f in glob.glob(os.path.join(G, "sources", "OCR-PDF-LIST-*.txt")) if not f.endswith("-NEW.txt")), key=newest)
    pdfs = {}
    for l in open(lists[-1], encoding="utf-8"):
        p = l.strip()
        if p: pdfs[os.path.basename(p)[:-4]] = os.path.join(REPO, p)
    return lists[-1], pdfs


def sinter_harvest():
    """the newest harvest a CLOSED sinter round read (YYYY-MM-DDTHH:MM), or "" (CU23)"""
    f = os.path.join(G, "dowse", "SINTER-ROUNDS.tsv")
    if not os.path.exists(f): return ""
    rows = [l.rstrip("\n").split("\t") for l in open(f, encoding="utf-8") if l.strip() and not l.startswith("#")]
    return max((r[1].strip() for r in rows[1:] if len(r) >= 4 and r[3].strip() and r[1].strip()), default="")


def dowsed(stems):
    """stem → the newest dowse return citing it (YYYY-MM-DDTHH:MM, its file's time): by the stem («(ANNO_e4g_1909…»)
    or the item's key («uea-jarlibro-1920, PDF 113»), whole words; the joined returns, not their pieces (CU23)"""
    keys = {}
    kf = os.path.join(G, "OCR-ITEM-KEYS.tsv")
    for l in open(kf, encoding="utf-8"):
        x = l.rstrip("\n").split("\t")
        if len(x) >= 2 and not l.startswith("#") and x[0] in stems: keys[x[1]] = x[0]
    names = {s: s for s in stems} | keys
    if not names: return {}
    rx = re.compile(r"(?<![\w-])(" + "|".join(re.escape(k) for k in sorted(names, key=len, reverse=True)) + r")(?![\w-])")
    last = {}
    for d in os.scandir(os.path.join(G, "dowse")):
        if not d.is_dir(): continue
        for f in os.scandir(d.path):
            if f.name.startswith("facts-return-") and f.name.endswith(".md") and not re.search(r"-p\d+\.md$", f.name):
                m = f.stat().st_mtime
                for k in set(rx.findall(open(f.path, encoding="utf-8", errors="ignore").read())):
                    s = names[k]
                    if m > last.get(s, 0): last[s] = m
    return {s: datetime.datetime.fromtimestamp(m).strftime("%Y-%m-%dT%H:%M") for s, m in last.items()}


def size(d):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--report", required=True)
    ap.add_argument("--delete", action="store_true"); ap.add_argument("--orphans", action="store_true")
    ap.add_argument("--as-of", help="YYYY-MM-DD: count the week from this day, not today (a batch's cache taken early, on the "
                                    "editor's word only; the day named in the report's heading)")
    ap.add_argument("--ignore-sinter", action="store_true", help="skip the sinter test (CU23): on the editor's word only")
    a = ap.parse_args()
    if os.path.exists(a.report): sys.exit(f"{a.report} exists; not overwriting it")
    if a.delete and os.path.exists(os.path.join(G, "ocr", "locks", "chain.lock")): sys.exit("refusing: a chain is running")
    today = datetime.date.fromisoformat(a.as_of) if a.as_of else datetime.date.today()
    cut = (today - datetime.timedelta(days=7)).isoformat()
    signed, (lst, pdfs) = signed_dates(), full_list()
    stems = [x for x in sorted(os.listdir(CACHE)) if os.path.isdir(os.path.join(CACHE, x))]
    harvest = sinter_harvest()
    # the dowse looked up only for the items the week would release (CU23)
    dw = {} if a.ignore_sinter else dowsed({x for x in stems if signed.get(x, ("", ""))[0] and signed[x][0] <= cut
                                             and signed[x][1] != "WITHDRAWN"})
    rows = []
    for stem in stems:
        d = os.path.join(CACHE, stem)
        s, how = signed.get(stem, ("", ""))
        # a WITHDRAWN copy past its week is DUE whether or not its PDF is on disk: no later pass renders it (CU8)
        if s and s <= cut:
            kind = "DUE" if how == "WITHDRAWN" or os.path.exists(pdfs.get(stem, "")) else "NO-PDF"
            if kind == "DUE" and how != "WITHDRAWN" and not a.ignore_sinter and not (stem in dw and harvest > dw[stem]):
                kind = "SINTER"
        elif s or stem in pdfs: kind = "WAIT"
        else: kind = "ORPHAN"
        rows.append((kind, stem, s or "", size(d)))
    go = {"DUE"} | ({"ORPHAN"} if a.orphans else set())
    gib = lambda n: f"{n / 2**30:.1f} GiB"
    L = [f"# Page-image cache: folders past their week ({today})", "",
         f"`tools/page-cache-prune.py`{' --delete' if a.delete else ''}{' --orphans' if a.orphans else ''}; the signed "
         f"lines in `ocr/lines/*SIGNED*`; the full list `{os.path.relpath(lst, G)}`; due = signed on or before {cut}.",
         "", ("The sinter test SKIPPED (--ignore-sinter, on the editor's word)." if a.ignore_sinter else
              f"The sinter (`dowse/SINTER-ROUNDS.tsv`): the newest closed round read the harvest {harvest or '(none closed: every signed item held)'}; "
              "an item is released only if its newest dowse return is older."), ""]
    for k in ("DUE", "ORPHAN", "NO-PDF", "SINTER", "WAIT"):
        rs = [r for r in rows if r[0] == k]
        L.append(f"- **{k}**: {len(rs)} folders, {gib(sum(r[3] for r in rs))}")
    L += ["", "| kind | item | signed | dowsed (newest return) | size |", "|---|---|---|---|---|"]
    # every row, WAIT too (CU8: the WAIT rows had only a sum)
    L += [f"| {k} | `{stem}` | {s} | {dw.get(stem, '—' if k in ('DUE', 'SINTER') and not a.ignore_sinter else '')} | {gib(n)} |"
          for k, stem, s, n in rows]
    # the report written before any deletion, and each deletion added as it is done (CU8: a run killed mid-way, by a
    # Finder `.DS_Store`, had left no report)
    with open(a.report, "x", encoding="utf-8") as rep_f:
        rep_f.write("\n".join(L) + "\n"); rep_f.flush()
        if a.delete:
            gone = 0
            rep_f.write(f"\n**Deleting** the {' and '.join(sorted(go))} folders, one line each as it goes:\n\n"); rep_f.flush()
            for k, stem, s, n in rows:
                if k in go:
                    shutil.rmtree(os.path.join(CACHE, stem)); gone += n
                    rep_f.write(f"- deleted `{stem}` ({gib(n)})\n"); rep_f.flush()
            rep_f.write(f"\n**Deleted**: the {' and '.join(sorted(go))} folders above, {gib(gone)}.\n")
    print(" · ".join(f"{k} {sum(1 for r in rows if r[0] == k)} ({gib(sum(r[3] for r in rows if r[0] == k))})"
                     for k in ("DUE", "ORPHAN", "NO-PDF", "SINTER", "WAIT")) + f" → {a.report}" + (" (deleted)" if a.delete else ""))


if __name__ == "__main__":
    main()
