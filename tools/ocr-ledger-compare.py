#!/usr/bin/env python3
r"""ocr-ledger-compare — every class move between two absence ledgers, as markdown (M4.3).

    tools/ocr-ledger-compare.py <old ledger tsv> <new ledger tsv> [<out.md>] [--items @ITEMS.txt|a,b,…] [--removed @FILE|a,b,…]

WHY. After every chain the moves against the last ledger are recorded, each with its reason (the step that compares
it with the last ledger and records every class move). Used on 2 Oct for 10-01a → 10-02b (which exposed the
English code fault: 239 items to PRESENCE ONLY) and 10-01a → 10-02c (14 moves, all the ad ruling).

WHAT. Prints: a table of items and pages per class, before and after; every item that changed class, grouped by move,
with its pages, its G4 before and after and the new ledger's reason; and how many items kept their class but changed
notes. Paths are taken as given (absolute, or relative to the working directory). Writes nothing, unless a third
argument names the report file: then it is written there instead, refused if it exists (the box-free cupel, 2026-10-24:
C8 as one plain call, no `>`).

THE CHECK (C8's, written at the end since 2026-12-17; built that day, Miles, the editor to the debt review's step 2,
CU7): PASS where every move is `(absent) → <class>`, no item kept its class with changed notes, and the other classes'
totals are unchanged; else STOP, with what failed.
--items: the batch's items. Their rows in the OLD ledger are left out before comparing, so a batch the CURRENT ledger
already holds (a chain run after the batch's C4 put its readings in place: cupel 31) shows as new, `(absent) → <class>`,
as the runbook's check reads it; the report names how many such rows were left out. A move of an item NOT in --items is
a STOP, as ever.
--removed: the items whose removal the editor has ruled since the CURRENT ledger (cupel 32's withdrawn 1938 copy).
Their `<class> → (absent)` is listed as a RULED REMOVAL and the verdict says so («PASS, WITH n RULED REMOVALS»: name them
on the board); any other removal is a STOP.
THE OLD LEDGER'S NAME (2026-12-24, Miles; failure map R184: cupel 35's C8 made against 34a's chain ledger, not the signed
and CURRENT one): where <old ledger> is not the CURRENT ledger that geniza/OCR-STATUS.md names first, the report and the
console say so and name the right one. A note, not a refusal: two steps of one batch are rightly compared with each other.
"""
import argparse, csv, os, re, sys, collections, contextlib


def load(path):
    r = {}
    for row in csv.reader((l for l in open(path, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        if row[0] == "corpus": continue
        row += [""] * (7 - len(row)); r[row[0]] = row
    return r


def tot(d):
    t = collections.defaultdict(lambda: [0, 0])
    for r in d.values(): t[r[3]][0] += 1; t[r[3]][1] += int(r[1] or 0)
    return t


def not_current(old):
    """a note where the old ledger is not the CURRENT one (OCR-STATUS.md's first ledger name, as ocr-dowse.py reads it), else «»"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "published", "heterophony-resources", "geniza", "OCR-STATUS.md")
    try: m = re.search(r"`(?:ocr/runs/)?(OCR-ABSENCE-LEDGER-[^`]+\.tsv)`", open(p, encoding="utf-8").read())
    except OSError: m = None
    if not m: return "NOTE: the CURRENT ledger was not found in OCR-STATUS.md; check the old ledger's name by hand."
    if os.path.basename(old) == m.group(1): return ""
    return (f"NOTE: the old ledger, {os.path.basename(old)}, is NOT the CURRENT one, {m.group(1)}. "
            "For C8 compare with the CURRENT ledger; right only between two steps of one batch.")


def names(arg):
    if not arg: return set()
    if arg.startswith("@"):
        return {l.strip() for l in open(arg[1:], encoding="utf-8") if l.strip() and not l.startswith("#")}
    return {x.strip() for x in arg.split(",") if x.strip()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("out", nargs="?")
    ap.add_argument("--items", default=None); ap.add_argument("--removed", default=None)
    o = ap.parse_args()
    a, b, note = load(o.old), load(o.new), not_current(o.old)
    items, removed = names(o.items), names(o.removed)
    if o.out:
        if os.path.exists(o.out): sys.exit(f"exists: {o.out}")
        with open(o.out, "x", encoding="utf-8") as f, contextlib.redirect_stdout(f):
            if note: print(f"**{note}**\n")
            v = report(a, b, items, removed)
        print("→", o.out); print(v)
        if note: print(note)
    else:
        if note: print(f"**{note}**\n")
        report(a, b, items, removed)


def report(a, b, items=frozenset(), removed=frozenset()):
    held = sorted(c for c in items if c in a)
    if held:   # the batch's rows in the old ledger: left out, so the batch counts as new (--items)
        a = {c: r for c, r in a.items() if c not in items}
        print(f"*--items: {len(held)} of the batch's {len(items)} items were in the old ledger; their rows left out, so they count as new.*\n")
    ta, tb = tot(a), tot(b)
    print("| class | before items / pages | after items / pages |\n|---|---|---|")
    for k in sorted(set(ta) | set(tb)): print(f"| {k} | {ta[k][0]:,} / {ta[k][1]:,} | {tb[k][0]:,} / {tb[k][1]:,} |")
    moves = collections.defaultdict(list)
    for c in sorted(set(a) | set(b)):
        ka = a[c][3] if c in a else "(absent)"; kb = b[c][3] if c in b else "(absent)"
        if ka != kb: moves[(ka, kb)].append(c)
    print(f"\n{sum(map(len, moves.values()))} items moved")
    for (ka, kb), cs in sorted(moves.items(), key=lambda x: -len(x[1])):
        print(f"\n### {ka} → {kb} ({len(cs)})")
        for c in cs:
            r = b.get(c) or a.get(c)
            why = (r[4] or r[5] or r[6])[:160]
            g4a = a[c][2] if c in a else ""; g4b = b[c][2] if c in b else ""
            print(f"- {c} · {r[1]} pp · G4 {g4a} → {g4b} · {why}")
    chg = [c for c in set(a) & set(b) if a[c][3] == b[c][3] and (a[c][4:7] != b[c][4:7])]
    print(f"\n{len(chg)} items kept their class but changed notes")
    for c in sorted(chg):   # named since 2026-10-24: C8's PASS needs 0, so the one changed must be found
        print(f"- {c} · {b[c][3]} · was: {(' | '.join(a[c][4:7]))[:160]} · now: {(' | '.join(b[c][4:7]))[:160]}")
    # the check (CU7)
    bad, ruled = [], []
    for (ka, kb), cs in moves.items():
        for c in cs:
            if ka == "(absent)" and (not items or c in items): continue
            if kb == "(absent)" and c in removed: ruled.append(f"{c} ({ka})"); continue
            bad.append(f"{c}: {ka} → {kb}")
    ta2 = tot({c: r for c, r in a.items() if c not in removed})
    tb2 = tot({c: r for c, r in b.items() if c in a})   # the classes of the items both hold: the totals that must not move
    moved_tot = [k for k in set(ta2) | set(tb2) if tuple(ta2[k]) != tuple(tb2[k])]
    if ruled: print(f"\n### RULED REMOVALS ({len(ruled)})\n" + "\n".join(f"- {x}" for x in sorted(ruled)))
    why = (bad and [f"{len(bad)} moves not new batch items: " + "; ".join(bad[:8])]) or []
    if chg: why.append(f"{len(chg)} items changed notes")
    if moved_tot: why.append("the totals of the items both ledgers hold changed: " + ", ".join(sorted(moved_tot)))
    v = ("STOP: " + " · ".join(why)) if why else ("PASS" + (f", WITH {len(ruled)} RULED REMOVALS (name them on the board)" if ruled else ""))
    print(f"\n**Check: {v}**")
    return v


if __name__ == "__main__":
    main()
