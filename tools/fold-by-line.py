#!/usr/bin/env python3
"""fold-by-line.py: write approved folds of one head into another, line by line, as DECISIONS «name» rows in each line's
source (the class D folds of 2026-11-07 and the class A review's Part 2 of 2026-11-08 were written so by Ezri's scratch
scripts write_folds.py and a_part2_write.py; made a tool 2026-11-08 on the editor's ruling).

    python3 tools/fold-by-line.py PAIRS.tsv --note NOTE --ruling TEXT [--third | --all-lines] [--write]

PAIRS.tsv: a header «fold<TAB>keep», then one approved pair a row: the garbled or pen-name head, the head it goes into.
An optional third column «given» folds only the lines whose given name can be that person's (a head that holds several
people: VIGNES's Jules, not his Paul; build debt r27, 2026-12-08), the others left where they are, a line naming no given
name reported; with --all-lines it splits a head by given name. An optional column «match» (a Python regular expression, searched in the
whole line) folds only the lines it finds, with --all-lines: a head that holds several people whose lines name no given name
(MACKENZIE: Daniel Rial McKenzie's Lingva Komitato lines of 1905-1909 among Agnes Brown Mackenzie's, Arthur Mackenzie's and
others'; 2026-12-15, the editor).
Only the lines that pair the two heads in today's `profiles/build/SAME-ACT-PAIRS-LATEST.tsv` (written by
`tools/same_act.py --write` after each harvest) are folded, never the folded head's other lines: each is found in its
by-source facts file by its head and its exact fact text, and gets a row (locator: item and page; phrase: the fact's first
words; kind «name»; value: the kept head as its profile's title gives it; the ruling; the note). A pair with no line
today, a line found more or fewer than once, or a source without a dowse/<source>/DECISIONS.tsv is reported, not
written. Rows already present are not written twice.

--third (2026-12-08, Miles; the sinter runbook's step 5): the folded head's lines that today's pairs file pairs with some
OTHER head (a third), not the kept one. --all-lines: every line of the folded head in every by-source facts file, paired
or not (a head folded whole). In both, a line is written only where its locator and phrase find it alone in its source;
otherwise it is reported. These replace the scratch scripts that wrote such lines by hand.

Without --write it prints the plan and writes nothing. With --write it appends to existing DECISIONS.tsv files only.
Then: `tools/reassemble-sources.py --sinter-tag NOTE`, one harvest alone, and each folded line checked under its head."""
import argparse, collections, csv, importlib.util, os, re, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
csv.field_size_limit(10**8)

def plain(t): return "".join(c for c in unicodedata.normalize("NFD", t.upper()) if unicodedata.category(c) != "Mn")
def base(h): return plain(re.sub(r"\s*\(.*", "", h)).strip()
def slug(h): return re.sub(r"[^a-z0-9]+", "-", base(h).lower()).strip("-")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs"); ap.add_argument("--note", required=True); ap.add_argument("--ruling", required=True)
    ap.add_argument("--write", action="store_true")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--third", action="store_true", help="the folded head's lines paired today with a head other than the kept one")
    g.add_argument("--all-lines", action="store_true", help="every line of the folded head, in every by-source facts file")
    a = ap.parse_args()
    s = importlib.util.spec_from_file_location("same_act", os.path.join(ROOT, "tools", "same_act.py"))
    SA = importlib.util.module_from_spec(s); s.loader.exec_module(SA)
    PR = list(csv.DictReader(open(a.pairs, encoding="utf-8"), delimiter="\t"))
    PAIRS = [(r["fold"].strip(), r["keep"].strip()) for r in PR]
    # A HEAD SPLIT BY GIVEN NAME (2026-12-08, Miles; build debt r27, the dress runbook's «Not built yet (two spellings)»:
    # «folding a head line by line, by given name, for a head that holds several people; a rename now moves a whole head»;
    # the editor 14:5x): a third column «given» in PAIRS.tsv folds only the lines whose given name before the
    # surname, read as tools/name-fold-candidates.py reads it (line_given), can be that person (same_given: the name, its
    # first four letters, or its initial); a line naming another given name stays, a line naming none is reported
    GIVEN = {(r["fold"].strip(), r["keep"].strip()): (r.get("given") or "").strip() for r in PR}
    MATCH = {(r["fold"].strip(), r["keep"].strip()): re.compile(r["match"]) for r in PR if (r.get("match") or "").strip()}
    NFC = None
    if any(GIVEN.values()):
        import sys
        saved, sys.argv = sys.argv, ["x"]
        s_ = importlib.util.spec_from_file_location("name_fold_candidates", os.path.join(ROOT, "tools", "name-fold-candidates.py"))
        NFC = importlib.util.module_from_spec(s_); s_.loader.exec_module(NFC); sys.argv = saved
    stayed = collections.Counter()
    R = list(csv.DictReader(open(os.path.join(G, "profiles", "build", "SAME-ACT-PAIRS-LATEST.tsv"), encoding="utf-8"), delimiter="\t"))
    cache = {}
    def lines(src):
        if src not in cache:
            p = os.path.join(G, "profiles", "by-source", f"{src}-dowse.md")
            cache[src] = [l.rstrip("\n") for l in open(p, encoding="utf-8")] if os.path.exists(p) else []
        return cache[src]
    rows, plan, report = collections.defaultdict(list), [], []
    HEADRX = re.compile(r"^- \$\$\$ (.+?) \$\$\$")
    def add(f, k, title, src, line, head, check):
        if not os.path.exists(os.path.join(G, "dowse", src, "DECISIONS.tsv")): report.append((f, k, f"no dowse/{src}/DECISIONS.tsv")); return
        parts = line.split(" · ")
        loc = next((x for x in parts if re.search(r", (PDF \d+|¶ ?\d+)", x)), "").split("; ")[0]
        loc = re.sub(r", l\. \d+.*", "", re.sub(r"\s*\(prese[^)]*\)", "", loc)).strip()
        ff = re.sub(r"^\*\*\([^)]*\)\*\* ", "", parts[2] if len(parts) > 2 and parts[1].startswith("{") else parts[1] if len(parts) > 1 else "")
        phrase = re.sub(r"\s+\S*$", "", ff[:40]) if len(ff) > 40 else ff
        if not loc or not phrase: report.append((f, k, f"no locator or phrase: {src}: {line[:80]}")); return
        mx = MATCH.get((f, k))
        if mx and not mx.search(line): stayed[(f, k)] += 1; return
        gv = GIVEN.get((f, k))
        if gv:
            fq = " · ".join(parts[2:4] if len(parts) > 1 and parts[1].startswith("{") else parts[1:3])     # the fact and its quotation
            names = NFC.line_given(re.sub(r"\s*\(.*", "", head).strip(), fq)
            if not names: report.append((f, k, f"no given name on the line, left: {src}: {loc} | {phrase}")); return
            if not any(NFC.same_given(w, gv) for w in names): stayed[(f, k)] += 1; return
        # --third and --all-lines (the sinter runbook, step 5, «Not built yet» built 2026-12-08, Miles): a line found
        # otherwise than by today's pair of the two heads is written only where its locator and phrase find it alone
        if check:
            n = sum(1 for l in lines(src) if l.startswith("- $$$") and loc in l and phrase in l)
            # a phrase too common (a list's lines, «Membro de la provizora Lingva Komitato» 61 times on one page): lengthened a
            # word at a time, up to the whole fact, until it finds the line alone (2026-12-15)
            words = ff.split(" ")
            w = len(phrase.split(" "))
            while n > 1 and w < len(words):
                w += 1; phrase = " ".join(words[:w])
                n = sum(1 for l in lines(src) if l.startswith("- $$$") and loc in l and phrase in l)
            if n != 1: report.append((f, k, f"locator and phrase find {n} lines in {src}: {loc} | {phrase}")); return
        row = (loc, phrase, "name", title)
        if row not in rows[src]: rows[src].append(row); plan.append((title, head, src, loc, phrase))
    by_source = sorted(x[:-len("-dowse.md")] for x in os.listdir(os.path.join(G, "profiles", "by-source")) if x.endswith("-dowse.md")) if a.all_lines else []
    for f, k in PAIRS:
        pf = os.path.join(G, "profiles", f"{slug(k)}.md")
        if not os.path.exists(pf): report.append((f, k, "no profile for the kept head")); continue
        title = re.match(r"# (.+?) — ", open(pf, encoding="utf-8").readline()).group(1).replace(", ambigua", "")
        if a.all_lines:   # every line of the folded head, in every source
            found = 0
            for src in by_source:
                for l in lines(src):
                    m = HEADRX.match(l)
                    if m and base(m.group(1)) == plain(f): found += 1; add(f, k, title, src, l, m.group(1), True)
            if not found: report.append((f, k, "no line under the folded head"))
            continue
        if a.third: hits = [r for r in R if plain(f) in (base(r["head_a"]), base(r["head_b"])) and plain(k) not in (base(r["head_a"]), base(r["head_b"]))]
        else: hits = [r for r in R if {base(r["head_a"]), base(r["head_b"])} == {plain(f), plain(k)}]
        if not hits: report.append((f, k, "no pair today" + (" with a third head" if a.third else ""))); continue
        for r in hits:
            side = "a" if base(r["head_a"]) == plain(f) else "b"
            src, fa, head = r[f"source_{side}"], r[f"fact_{side}"], r[f"head_{side}"]
            m = [l for l in lines(src) if l.startswith(f"- $$$ {head} $$$") and SA.fact(l) == fa]
            if len(m) != 1: report.append((f, k, f"{len(m)} exact lines in {src}")); continue
            add(f, k, title, src, m[0], head, a.third)
    print(f"{len(PAIRS)} pairs: {len(plan)} lines to fold in {len(rows)} sources; {len(report)} reported"
          + (f"; {sum(stayed.values())} lines naming another given name stay ({', '.join(f'{f} {n}' for (f, _k), n in stayed.items())})" if stayed else ""))
    for p in plan: print(f"  {p[0]} ← {p[1]} | {p[2]} | {p[3]} | {p[4]}")
    for x in report: print("  NOT WRITTEN:", x)
    if not a.write: return
    n = 0
    for src, rr in rows.items():
        p = os.path.join(G, "dowse", src, "DECISIONS.tsv")
        old = open(p, encoding="utf-8").read(); assert old.endswith("\n"), p
        with open(p, "a", encoding="utf-8") as fh:
            for r in rr:
                if "\t".join(r[:3]) in old: print("  already present:", src, r[:2]); continue
                fh.write("\t".join(r) + f"\t{a.ruling}\t{a.note}\n"); n += 1
    print("rows written:", n)

if __name__ == "__main__":
    main()
