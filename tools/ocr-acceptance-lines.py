#!/usr/bin/env python3
r"""ocr-acceptance-lines — the ACCEPTED lines, one per item, from an absence ledger.

    tools/ocr-acceptance-lines.py --ledger <ledger tsv> --out <new file> [--items <stems>|@file] [--signed "<signature>"]
                                  [--scope <tsv> --gate <gate .md.json> --root <$R>]

WHY (M1 of a write-ups plan (an internal record, 2026-10-01, not published); approved by the editor, 2026-10-02). An item may be searched for
ABSENCE only if it carries an `ACCEPTED:` line; the acceptance readers treat that prefix as permission. So without
--signed the lines are written as `PROPOSED-ACCEPTED:`, which no reader takes up. With --signed (only on the editor's
word, after the editor signs the acceptance record) they are written as `ACCEPTED:` with the signature.

WHAT. One line per item the ledger classes ABSENCE-ADMISSIBLE, SPECIAL HANDLING or WITH EXCEPTIONS (PRESENCE ONLY items
get none: presence findings never needed a line). Fields: corpus | pages | class · G4 | the search the class requires |
the ledger's conditions, VERBATIM (exclusions, sides, scope) | source ledger | signature. WRITE-SET: --out only (refuses
an existing file).

WITHDRAWAL (2026-10-07; option a, the editor's ruling that the complete Gallica copy LEsperantiste.1907.5.1 replace the
ÖNB copy LEsperantiste.1907.5). Readers take the union of the signed files, the later file holding, and an item searched for
absence is one with an `ACCEPTED:` line, whatever the ledger says now. So an item the editor withdraws needs a line that
cancels its earlier one: --withdraw <item>[,<item>…] writes `WITHDRAWN: <item> | <class> | <the ledger's reason, verbatim>
| <ledger> | <signature>` (`PROPOSED-WITHDRAWN:` without --signed). The item must already be PRESENCE ONLY in --ledger (the
ruling goes into the ledger tool first); else the tool refuses. `tools/ocr-dowse.py` (signed_lines) drops an item whose
latest line is WITHDRAWN.
"""
import os, re, sys, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apostrophe_supersign as AS

SEARCH = {"ABSENCE-ADMISSIBLE": "search sources/ocr-rendersearch/<item>.txt",
          "SPECIAL HANDLING": "search EVERY reading: sources/ocr-rendersearch-all/<item>.txt",
          "WITH EXCEPTIONS": "search sources/ocr-rendersearch/<item>.txt and, where present, sources/ocr-rendersearch-rus/<item>.txt, on the side and pages the conditions admit"}

# NAME LISTS IN A SCOPED ROW (2026-11-01, the editor on cupel20a's wrappers, whose group-directory pages, read by vision,
# fell under the G4 bar on their own pages: the name exception used elsewhere applies here too): the rule of
# tools/ocr-absence-ledger.py's NAMELIST_CHECKED (editor's ruling 2026-10-01: a name list is judged by a name check on the
# images, not by G4, which counts real words) for the rows of a scope rather than a whole item. Every row of an item here
# is a name list: its own G4 under the bar is cleared by the name check, and its line says so in the same words. No «;»
# in a note (the conditions are split on it).
SCOPED_NAMELIST = {
    # cupel20a, Germana Esperantisto's wrappers, the directory pages only (ocr/runs/CUPEL-BATCH-20a-SCOPE-2.tsv): a G5 of
    # those pages on name recall (sources/cupel-batch-20a/g5e/, seed 20261105, the four wrappers with that scope): 40 of the
    # 62 pages, 0 contradicted, 400/400 names found, every page NOTHING
    "ANNO_e1a_19050090": "the group directory «Auskünfte über Esperanto» (1905), read by vision, vr22, G5 on name recall 2026-11-01: 400/400 names found over the four wrappers' directories, 70/70 on this volume's 7 pages",
    "ANNO_e1a_19060090": "the group directory «Adressen von Esperantisten-Gruppen» (1906), read by vision, vr22, G5 on name recall 2026-11-01: 400/400 names found over the four wrappers' directories, 80/80 on this volume's 8 pages",
    "ANNO_e1a_19080090": "the group directory «Adressen und Zusammenkünfte von Esperantisten-Gruppen» (1908), read by vision, vr22, G5 on name recall 2026-11-01: 400/400 names found over the four wrappers' directories, 140/140 on this volume's 14 pages",
    "ANNO_e1a_19090090": "the group directory «Adressen und Zusammenkünfte von Esperantisten-Gruppen» (1909), read by vision, vr22, G5 on name recall 2026-11-01: 400/400 names found over the four wrappers' directories, 110/110 on this volume's 11 pages",
}

# A CONDITION A ROW LIES WHOLLY OUTSIDE (2026-11-22, cupel27b; the editor on Ludovikito's anthology, the anthology counts as absence-only for the pieces in it, and each self-standing item is judged separately, and approved to this column 22:1x): an optional 5th
# scope column, OUTSIDE, names by kind the item's page conditions that the row's pages lie wholly outside (comma-separated),
# filled by hand from the editor's ruling. Until then every scope row carried the whole item's conditions and class, so a
# piece far from a leaf missing elsewhere in the book read WITH EXCEPTIONS. The named condition leaves that row's line, a
# note saying so takes its place, and a row left with no condition of a WITH EXCEPTIONS item reads ABSENCE-ADMISSIBLE. Only
# NOT IN SCAN for now: it names printed pages that are not PDF pages, so the tool cannot place it and the operator does;
# a condition the tool could place (MINOR p.N) is not accepted here until it is checked against the row's pages. The
# clause is found EXACTLY as tools/ocr-absence-ledger.py writes it («NOT IN SCAN: » + its NOT_IN_SCAN note), not by
# splitting the conditions on «;», since a ledger note may hold «; » itself (Ludovikito's does: the first try, 22:2x,
# split inside it).
OUTSIDE_KINDS = ("NOT IN SCAN",)


# A ROW'S OWN EXCEPTIONS (the cupel runbook's C12 «Not built yet: a row carrying only the item's exceptions that fall on
# its own pages»; built 2026-12-17, Miles, the editor to the debt review's step 2, CU10): the ledger's MINOR and LOST
# clauses name PDF pages («MINOR p.338,344 (≤ 3 lines …)», «LOST p.103 (residual gap)»), so the tool places them: a scope
# row keeps only the pages inside its range, a clause with none left leaves the row, and a note says how many were left
# out. The row's class is not changed by it (the OUTSIDE column's rule for NOT IN SCAN is the editor's ruling for that
# kind only); a WITH EXCEPTIONS row left with no clause of its own is named on the console, for the editor.
MINOR_RE = re.compile(r"MINOR p\.([\d,]+)((?: \([^)]*\))?)")
LOST_RE = re.compile(r"LOST p\.(\d+) \(([^)]*)\)")


def own_exceptions(cond, lo, hi):
    """cond with its MINOR and LOST pages outside lo–hi left out; (new cond, how many pages left out)."""
    gone = 0
    def minor(m):
        nonlocal gone
        ps = [int(x) for x in m[1].split(",") if x]
        keep = [p for p in ps if lo <= p <= hi]; gone += len(ps) - len(keep)
        return ("MINOR p." + ",".join(map(str, keep)) + m[2]) if keep else "\x00"
    def lost(m):
        nonlocal gone
        if lo <= int(m[1]) <= hi: return m[0]
        gone += 1; return "\x00"
    c = LOST_RE.sub(lost, MINOR_RE.sub(minor, cond))
    c = "; ".join(x for x in c.split("; ") if x.strip() != "\x00").replace("\x00", "").strip()
    if gone:
        c = "; ".join(x for x in (c, f"{gone} MINOR or LOST pages of the item outside pp. {lo}–{hi} left out of this row") if x)
    return c, gone


def drop_clause(cond, clause):
    """cond less the exact clause and its «; » join; None if the clause is not there whole."""
    if cond == clause: return ""
    if cond.startswith(clause + "; "): return cond[len(clause) + 2:]
    if cond.endswith("; " + clause): return cond[:-len(clause) - 2]
    if "; " + clause + "; " in cond: return cond.replace("; " + clause + "; ", "; ", 1)
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ledger", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--signed", help="the signature; ONLY on the editor's word")
    ap.add_argument("--g5", default="G5 2026-10-02", help="the G5 the lines rest on (a cupel batch: its own sample, e.g. «G5 2026-10-05 batch 1»)")
    ap.add_argument("--items", help="only these items (comma-separated stems, or @file): a cupel batch, written to its own "
                                    "new file (the editor's decision D3, 2026-10-03, for probity: the 2 Oct signed file is never edited)")
    # --scope <tsv> (cupel batch 1, editor 2026-10-03 01:5x–02:04): item · pages (e.g. 14-39) · kind (PRIMARY / SECONDARY).
    # Optional 4th column (2026-10-09): a label, the essay or part the row is (see below). Optional 5th (2026-11-22):
    # OUTSIDE, the item's conditions the row lies wholly outside (OUTSIDE_KINDS, above).
    # One line PER ROW, its absence confined to those pages; a SECONDARY row adds the editor's condition. Items in the
    # ledger but without a row get no line (named on the console). Implies --items = the scope's items.
    ap.add_argument("--scope", help="a scope TSV: item, pages, kind — one scoped line per row")
    # With --scope, --gate and --root (approved by the editor, 2026-10-13): each row's G4 is scored on its OWN
    # pages (tools/ocr-scope-g4.py, the gate's rule) and written into its line, «G4 <scoped> on pp. lo–hi (item <G4>)»;
    # a row UNDER the bar gets no line (named on the console, for the editor). Until then a scoped line carried its whole
    # item's G4, judged partly on pages it does not cover (measured over the 191 rows signed by then: none affected,
    # an internal record, 2026-10-13, not published).
    ap.add_argument("--gate", help="with --scope: the gate .md.json the ledger was built from")
    ap.add_argument("--root", help="with --scope: the readings root ($R)")
    ap.add_argument("--withdraw", help="items to WITHDRAW (comma-separated, or @file): each must be PRESENCE ONLY in --ledger")
    a = ap.parse_args()
    wd = None
    if a.withdraw:
        wd = (set(x.strip() for x in open(a.withdraw[1:], encoding="utf-8").read().splitlines() if x.strip())
              if a.withdraw.startswith("@") else set(x.strip() for x in a.withdraw.split(",") if x.strip()))
        if not a.items and not a.scope: a.items = "@/dev/null"   # a withdrawal alone writes no ACCEPTED line
    scope = None
    if a.scope:
        scope = [r for r in (l.rstrip("\n").split("\t") for l in open(a.scope, encoding="utf-8")
                             if l.strip() and not l.startswith("#")) if r[0] != "item"]
        bad = [r for r in scope if len(r) < 3 or r[2] not in ("PRIMARY", "SECONDARY") or not re.fullmatch(r"\d+-\d+", r[1])]
        if bad: sys.exit(f"bad scope rows: {bad}")
        if not a.items: a.items = ",".join(sorted({r[0] for r in scope}))
        if not (a.gate and a.root): sys.exit("--scope needs --gate and --root: each row's G4 is scored on its own pages")
        import importlib.util, json
        _sp = importlib.util.spec_from_file_location("ocr_scope_g4", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr-scope-g4.py"))
        SG = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(SG)
        gate = {r["corpus"]: r for r in json.load(open(a.gate))}
    under = []; own_clear = []
    want = (set([x.strip() for x in open(a.items[1:], encoding="utf-8").read().splitlines() if x.strip()]) if a.items.startswith("@") else set(a.items.split(","))) if a.items else None
    if os.path.exists(a.out): sys.exit(f"--out {a.out} exists: write only to a NEW file")
    pre = "ACCEPTED:" if a.signed else "PROPOSED-ACCEPTED:"
    sig = a.signed or "UNSIGNED — awaiting the editor"
    led = os.path.basename(a.ledger)
    rows = [l.rstrip("\n").split("\t") for l in open(a.ledger, encoding="utf-8") if not l.startswith("#")][1:]
    out, n = [], {}
    for r in rows:
        r += [""] * (7 - len(r)); c, pages, g4, k = r[0], r[1], r[2], r[3]
        if k not in SEARCH: continue
        if want is not None and c not in want: continue
        cond = r[6].strip() or "none"
        # a ledger row whose conditions say SEARCH EVERY READING (cupel20b, failure map R97: its G5 passed on every
        # reading, failed on the chosen text) gets the every-reading search field, which is what ocr-dowse.py reads to
        # pick the text; until 2026-11-03 such a row got its class's field and the dowse searched the chosen text
        srch = SEARCH["SPECIAL HANDLING"] if "SEARCH EVERY READING" in cond else SEARCH[k]
        if scope is None:
            out.append(f"{pre} {c} | {pages} pp | {k} · G4 {g4} | {srch} | conditions: {cond} | {led} · {a.g5} | {sig}")
            n[k] = n.get(k, 0) + 1
            continue
        for s in [s for s in scope if s[0] == c]:
            rng, kind = s[1], s[2]
            # an optional 4th column, a LABEL (2026-10-09, on the editor's ruling for Li kaj Ni that the judgement of
            # absence there has to be made essay by essay): the essay or part the row is, written into its SCOPE as «— label», which
            # ocr-dowse.py reads as the segment's name; no «;» in a label (the conditions are split on it)
            lab = s[3].strip() if len(s) > 3 and s[3].strip() else ""
            if ";" in lab: sys.exit(f"a scope label may not hold «;»: {lab}")
            lo, hi = map(int, rng.split("-"))
            if c not in gate: sys.exit(f"{c} is not in the gate {a.gate}")
            v, sg4, npp, bar = SG.scoped_g4(a.root, gate[c], lo, hi)
            nl = SCOPED_NAMELIST.get(c)
            if v == "UNDER" and not nl:
                under.append(f"{c} pp. {lo}–{hi}: G4 {sg4:.1f} on its own pages ({npp} scored), bar {bar} (item {g4})")
                continue
            g4f = (f"G4 {sg4:.1f} on pp. {lo}–{hi} ({npp} pp scored; item {g4})" if v in ("PASS", "UNDER-AS-ITEM", "UNDER")
                   else f"G4 {g4} (item; pp. {lo}–{hi} {'too short to score' if v == 'TOO SHORT' else 'unscoreable'})")
            if v == "UNDER":
                g4f += f", under the bar {bar}, cleared by the NAME CHECK"
            sc = f"SCOPE: absence admissible on pages {lo}–{hi} only ({hi - lo + 1} pp)" + (f" — {lab}" if lab else "") + f"; {kind}"
            if nl:
                sc += f"; NAME LIST checked on NAME RECALL, by the images ({nl}) (editor's ruling 2026-10-01)"
            if kind == "SECONDARY":
                sc += " LITERATURE — absence here shows only that this work does not mention X; it is not evidence about the event"
            if AS.applies(c):   # the note the normalisation owes its reader (the editor 2026-11-06 14:1x; tools/apostrophe_supersign.py)
                sc += "; APOSTROPHES: printed with an apostrophe for each supersign, normalised to the letters in the search and preferred texts, the readings on disk as printed"
            # an «Esperanto side» row of a bi-script item admitted on its other side only (failure map R64; the editor
            # 2026-10-24 21:4x approved, `ocr-biscript-scope.py`): the row's own pages pass on the Esperanto side, so the
            # item's «… side only» clause would contradict the row; the row says which side it admits
            rcond = cond
            if lab.startswith("Esperanto side") and v == "PASS":
                rcond = re.sub(r"SPECIAL HANDLING \(bi-script\): (.*?) — absence admissible on the (\w+) side only",
                               lambda m: f"SPECIAL HANDLING (bi-script): item {m[1]}; on pp. {lo}–{hi} the Esperanto side "
                                         f"passes alone (G4 {sg4:.1f}, bar {bar}) — absence admissible on the ESPERANTO "
                                         f"side of pp. {lo}–{hi}; the {m[2]} side as the item's own line", cond)
            rcond, _gone = own_exceptions(rcond, lo, hi)
            if _gone and k == "WITH EXCEPTIONS" and not MINOR_RE.search(rcond) and not LOST_RE.search(rcond):
                own_clear.append(f"{c} pp. {lo}–{hi}")
            kk, ksrch = k, srch
            outk = [x.strip() for x in s[4].split(",") if x.strip()] if len(s) > 4 else []
            if outk:
                badk = [x for x in outk if x not in OUTSIDE_KINDS]
                if badk: sys.exit(f"{c} pp. {lo}–{hi}: OUTSIDE may name only {OUTSIDE_KINDS}, not {badk}")
                _lp = importlib.util.spec_from_file_location("ocr_absence_ledger", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr-absence-ledger.py"))
                LED = importlib.util.module_from_spec(_lp); _lp.loader.exec_module(LED)
                rest = rcond
                for o in outk:
                    if c not in LED.NOT_IN_SCAN: sys.exit(f"{c} pp. {lo}–{hi}: OUTSIDE names {o}, but the ledger tool has no NOT_IN_SCAN entry for the item")
                    r2 = drop_clause(rest, "NOT IN SCAN: " + LED.NOT_IN_SCAN[c])
                    if r2 is None: sys.exit(f"{c} pp. {lo}–{hi}: OUTSIDE names {o}, not found whole among the item's conditions: {rcond}")
                    rest = r2
                note = ", ".join(f"the item's {o}" for o in outk) + " lies wholly outside these pages (the scope's OUTSIDE column, the editor's ruling)"
                rcond = "; ".join([x for x in (rest, note) if x])
                if not rest and k == "WITH EXCEPTIONS":
                    kk, ksrch = "ABSENCE-ADMISSIBLE", SEARCH["ABSENCE-ADMISSIBLE"]
            out.append(f"{pre} {c} | pp. {lo}–{hi} of {pages} | {kk} · {g4f} | {ksrch} | conditions: {sc}; {rcond} | {led} · {a.g5} | {sig}")
            n[kind] = n.get(kind, 0) + 1
    if own_clear:
        print("WITH EXCEPTIONS, BUT NO MINOR OR LOST PAGE OF ITS OWN (the class kept; for the editor):\n  " + "\n  ".join(own_clear))
    if under:
        print("NO LINE, SCOPE UNDER THE BAR on its own pages (for the editor):\n  " + "\n  ".join(under))
    if want is not None:
        got = {l.split(" | ")[0].split(" ", 1)[1] for l in out}
        u = {x.split(" pp. ")[0] for x in under}
        if want - got - u: print("NO LINE (PRESENCE ONLY, or not in the ledger):", sorted(want - got - u))
    if wd:
        byc = {r[0]: r for r in rows}
        bad = sorted(c for c in wd if c not in byc or byc[c][3] != "PRESENCE ONLY")
        if bad: sys.exit(f"--withdraw refused: not PRESENCE ONLY in {led} (rule it in the ledger tool first): {bad}")
        wpre = "WITHDRAWN:" if a.signed else "PROPOSED-WITHDRAWN:"
        for c in sorted(wd):
            out.append(f"{wpre} {c} | PRESENCE ONLY | {byc[c][4].strip()} | {led} | {sig}")
            n["WITHDRAWN"] = n.get("WITHDRAWN", 0) + 1
    hdr = (f"# GENERATED {datetime.date.today()} by tools/ocr-acceptance-lines.py from {led}"
           f"{' for the items ' + ', '.join(sorted(want)) if want else ''}"
           f"{' withdrawing ' + ', '.join(sorted(wd)) if wd else ''}. "
           f"{'SIGNED' if a.signed else 'NOT SIGNED: these are proposals; no item may be searched for absence on them'}. "
           f"Counts: {n}\n")
    open(a.out, "w", encoding="utf-8").write(hdr + "\n".join(out) + "\n")
    print(len(out), "lines ·", n, "→", a.out)


if __name__ == "__main__":
    main()
