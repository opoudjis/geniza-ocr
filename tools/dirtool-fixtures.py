#!/usr/bin/env python3
"""Regression fixtures from the blind looks of a list tool (the Fable analysis FABLE-ANALYSIS-GAZETOJ-LAYOUTS-2026-12-16.md, its
§5: Fable’s analysis advised keeping the verdicts of every blind check as regression tests, to be run again whenever the configuration changes; Miles, 2026-12-16, the editor
18:0x).

  build: reads the BRIEF and RETURN of each sample folder (tools/dirtool-accuracy.py), and writes one row per line judged:
         the locator, the person as the line names him, the group (periodical, society, organisation) the line gave, the
         verdict, and the group the text gives (the line's own where ĜUSTA; the first «…» of the reason where ERARA on the
         group or the office; blank where the reader could not tell).
  check: compares a run's TSV (the list tool's «gazetoj-TAG.tsv» and its kin: year, pdf, line, …, group, name) against the
         fixtures, and prints each fixture whose group the run does not give.

  dirtool-fixtures.py build --tool uea-gazetoj-c32 --samples DIR [DIR …] --out FIXTURES.tsv
  dirtool-fixtures.py check --fixtures FIXTURES.tsv --run RUN.tsv [--show-right]
"""
import argparse, csv, difflib, os, re, sys, unicodedata

LINE = re.compile(r"^- E(\d+)\.(\d+): .*?\{ofico: [^,}]+, (?P<group>[^}]+)\} · (?P<who>[^·]+?) estas .*? · (?P<item>[\w-]+), PDF (?P<pdf>\d+), l\. (?P<line>\d+) ·")
VERD = re.compile(r"^E(\d+)\.(\d+) · (ĜUSTA|ERARA|NEKONTROLEBLA)(?: · (\w+) · (.*))?$")


def norm(t):
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[’'`]", "", t)
    t = re.sub(r"\((?:la|l)\)|^\W*(?:la|le|the|il|el|de|het)\s+", " ", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def same(a, b):
    a, b = norm(a), norm(b)
    if not a or not b: return False
    if a == b or a in b or b in a: return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def build(a):
    rows = []
    for d in a.samples:
        brief = os.path.join(d, f"BRIEF-{a.tool}.md"); ret = os.path.join(d, f"RETURN-{a.tool}.md")
        if not (os.path.exists(brief) and os.path.exists(ret)): sys.exit(f"no BRIEF or RETURN in {d}")
        lines = {}
        for l in open(brief, encoding="utf-8"):
            m = LINE.match(l)
            if m: lines[(m.group(1), m.group(2))] = m
        for l in open(ret, encoding="utf-8"):
            v = VERD.match(l.strip())
            if not v or (v.group(1), v.group(2)) not in lines: continue
            m = lines[(v.group(1), v.group(2))]
            y = re.search(r"(\d{4})", m.group("item")).group(1)
            verdict, part, why = v.group(3), v.group(4) or "", v.group(5) or ""
            if verdict == "ĜUSTA": exp = m.group("group").strip()
            elif verdict == "ERARA" and part in ("grupo", "ofico"):
                q = re.search(r"«([^»]+)»", why); exp = q.group(1) if q else ""
                if not re.search(r"faras lin|gazeto estas|grupo estas|societo estas", why): exp = m.group("group").strip()   # the role wrong, not the group (E29: «… estas administranto («Adm.») de …»)
            else: exp = ""
            rows.append([os.path.basename(d.rstrip("/")), f"E{v.group(1)}.{v.group(2)}", y, m.group("pdf"), m.group("line"),
                         m.group("who").strip(), m.group("group").strip(), verdict, part, exp, why])
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["sample", "entry", "year", "pdf", "line", "person", "group given", "verdict", "part", "group expected", "the reader's reason"])
        w.writerows(rows)
    print(f"{len(rows)} fixtures, {sum(1 for r in rows if r[9])} with a group expected → {a.out}")


def check(a):
    run = {}
    for r in csv.DictReader(open(a.run, encoding="utf-8"), delimiter="\t"):
        run.setdefault((r["year"], r["pdf"], r["line"]), []).append(r.get("group") or "")
    ok = bad = miss = 0
    for f in csv.DictReader(open(a.fixtures, encoding="utf-8"), delimiter="\t"):
        if not f["group expected"]: continue
        got = run.get((f["year"], f["pdf"], f["line"]))
        if not got:
            miss += 1; print(f"  MISSING  {f['sample']} {f['entry']} {f['year']}/{f['pdf']}/{f['line']} {f['person']} · expected «{f['group expected']}»"); continue
        if any(same(g, f["group expected"]) for g in got):
            ok += 1
            if a.show_right: print(f"  right    {f['sample']} {f['entry']} «{got[0]}»")
        else:
            bad += 1; print(f"  WRONG    {f['sample']} {f['entry']} {f['year']}/{f['pdf']}/{f['line']} {f['person']} · run «{' | '.join(sorted(set(got)))}» · expected «{f['group expected']}»")
    print(f"right {ok}, wrong {bad}, line not in the run {miss}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("--tool", required=True); b.add_argument("--samples", nargs="+", required=True); b.add_argument("--out", required=True)
    c = sp.add_parser("check"); c.add_argument("--fixtures", required=True); c.add_argument("--run", required=True); c.add_argument("--show-right", action="store_true")
    a = ap.parse_args()
    (build if a.cmd == "build" else check)(a)


if __name__ == "__main__":
    main()
