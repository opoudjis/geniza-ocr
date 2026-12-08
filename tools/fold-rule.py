#!/usr/bin/env python3
"""A ruling on the fold candidates written by tool, a chain of garbles at once (build debt r27; the dress runbook's «Not
built yet (two spellings)»: «chain folding as an act: the tool follows a target to its target and marks an end the tests
refuse, but a ruling still names one pair»; the editor 2026-12-08 14:5x). Miles, 2026-12-08.

    tools/fold-rule.py HEAD same --why TEXT [--chain | --to TARGET] [--who WHO] [--write]
    tools/fold-rule.py HEAD two  --why TEXT [--to TARGET] [--who WHO] [--write]

HEAD: a head as profiles/build/FOLD-CANDIDATES-LATEST.tsv names it (tools/name-fold-candidates.py --write). Its target is
the one that tool's chains follow: its best pair at the +1 bar, the bigger target first; --to names another.

«same»: the pair joined: a row in profiles/FOLD-RULINGS.tsv (the two slugs, same, who, date, why) and a «fact key» row in
profiles/NAMES-REGISTER.tsv (the head, filed under the target's main form: the register's main form for it where it has
one), status «confirmed» where WHO is the editor, else «proposed». --chain: every link of HEAD's chain to its end, each
filed under the END (TOLSTOY → TOLSTOI → TOLSTOJ: TOLSTOY and TOLSTOI both under TOLSTOJ, two rulings and two rows in one
act); refused where the end is a form the phonotactic tests refuse (the table's «refused» note): name the head to keep
with --to. «two»: the pair kept apart, a FOLD-RULINGS row only, so it is not asked again.

A pair already ruled, or a head the register already files, is reported and not written again. Without --write it prints
the rows and writes nothing; with --write it appends to the two files. The harvest then reads the fact keys."""
import argparse, csv, datetime, importlib.util, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
TABLE = os.path.join(G, "profiles", "build", "FOLD-CANDIDATES-LATEST.tsv")
RULINGS = os.path.join(G, "profiles", "FOLD-RULINGS.tsv")
REGISTER = os.path.join(G, "profiles", "NAMES-REGISTER.tsv")
csv.field_size_limit(10**8)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("head"); ap.add_argument("verdict", choices=["same", "two"]); ap.add_argument("--why", required=True)
    ap.add_argument("--who", default="the editor"); ap.add_argument("--to"); ap.add_argument("--chain", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.chain and (a.to or a.verdict != "same"): sys.exit("--chain: with «same» and without --to")
    saved, sys.argv = sys.argv, ["x"]
    s = importlib.util.spec_from_file_location("harvest_facts", os.path.join(ROOT, "tools", "harvest-facts.py"))
    HF = importlib.util.module_from_spec(s); s.loader.exec_module(HF); sys.argv = saved
    def slug(n): return HF.slug(HF.canon(n))
    with open(TABLE, encoding="utf-8") as fh:
        rd = csv.reader(fh, delimiter="\t"); head = next(rd); rows = [r for r in rd if len(r) >= 15]
    # columns: class smaller_lines name lines files target lines files spelling evidence given given_names features direction chain …
    best = {}
    for r in rows:
        if float(r[8]) >= 1 and (r[2] not in best or (int(r[6]), float(r[8])) > (int(best[r[2]][6]), float(best[r[2]][8]))): best[r[2]] = r
    if a.head not in best and not a.to: sys.exit(f"{a.head}: no pair at the +1 bar in {os.path.relpath(TABLE, ROOT)} (name its target with --to)")
    if a.to:
        links, end = [a.head], a.to
        row = next((r for r in rows if r[2] == a.head and r[5] == a.to), None)
        how = f"the pair {a.head} ~ {a.to}" + (f", spelling {float(row[8]):+.1f}, given names {row[11]}" if row else ", not in the table")
    else:
        links, end = [a.head], best[a.head][5]
        if a.chain:
            while end in best and end not in links: links.append(end); end = best[end][5]
            if "refused by the tests" in best[a.head][14]:
                sys.exit(f"refusing: the chain ends on {end}, {best[a.head][14]}; name the head to keep with --to")
        r0 = best[a.head]
        how = (f"the chain {' → '.join(links + [end])}" if len(links) > 1 else f"the pair {a.head} ~ {end}") + f", spelling {float(r0[8]):+.1f}, given names {r0[11]}"
    # the register's main form for the end, where it files it
    reg = list(csv.reader((l for l in open(REGISTER, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))
    filed = {r[0].strip(): r[2].strip() for r in reg[1:] if len(r) > 2 and r[0].strip()}
    main_form = filed.get(end) or end
    ruled = {frozenset(l.split("\t")[:2]) for l in open(RULINGS, encoding="utf-8") if not l.startswith("#") and "\t" in l}
    today = datetime.date.today().isoformat()
    new_rul, new_reg, report = [], [], []
    for x in links:
        if slug(x) == slug(end): report.append(f"{x} ~ {end}: one profile already (the harvest's own spelling key joins them)"); continue
        pair = frozenset((slug(x), slug(end)))
        if pair in ruled: report.append(f"{x} ~ {end}: ruled already")
        else:
            ruled.add(pair)   # (two links of one profile, POLANSKI and POLANSKIJ: one ruling, a register row each)
            new_rul.append("\t".join([slug(x), slug(end), a.verdict, a.who, today, f"{a.why} ({how}; tools/fold-rule.py)"]))
        if a.verdict == "same":
            if x in filed: report.append(f"{x}: the register files it already, under {filed[x]}"); continue
            new_reg.append("\t".join([x, "", main_form, "fact key", "", "", f"{os.path.relpath(TABLE, G)}, {how}",
                                      "confirmed" if a.who == "the editor" else "proposed", f"{a.who} {today}: {a.why} (tools/fold-rule.py)"]))
    print(f"{a.verdict}: {how}; {len(new_rul)} rulings, {len(new_reg)} register rows" + ("" if a.write else " (not written: --write)"))
    for l in new_rul: print("  FOLD-RULINGS:", l)
    for l in new_reg: print("  NAMES-REGISTER:", l)
    for x in report: print("  NOT WRITTEN:", x)
    if not a.write: return
    for p, new in ((RULINGS, new_rul), (REGISTER, new_reg)):
        if not new: continue
        old = open(p, encoding="utf-8").read(); assert old.endswith("\n"), p
        with open(p, "a", encoding="utf-8") as fh: fh.write("\n".join(new) + "\n")
    print("written")


if __name__ == "__main__":
    main()
