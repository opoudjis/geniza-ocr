#!/usr/bin/env python3
"""The surname-alone holds of the groups' tool (tools/uea-jarlibro-grupoj-extract.py) triaged by Ezri's rules (Miles, 2026-12-15;
the editor 23:5x). Ezri's held_triage_2026_12_15.py is loaded, not copied or changed: its classify (E1 forename agrees, E2
initial agrees, E3/F differ, A near forms scored by name-ungarble), its guards on «alia» (alia_guard) and its card list (CARD: a card
person's profile is never joined by tool) all hold as they stand. Only the rows read and the files written differ:

    python3 grupoj_held_triage_2026_12_15.py --tag 2026-12-15c32h [--stem korespondantoj] [--write]

Reads grupoj-TAG.tsv, its «held: nur la familia nomo» rows. Writes, with --write, refusing to overwrite:
  grupoj-held-rulings-TAG.tsv     (year, pdf, printed name, stem, ruling, why): read by the groups' tool's --rulings, not by
                                  oficiala-jarlibro-extract.py, whose glob is «held-tool-rulings-*.tsv»
  GRUPOJ-HELD-TRIAGE-TAG.tsv      (every hold with its class)
  GRUPOJ-HELD-CARD-TAG.md         (the holds that agree with a card person's profile, for a hand reading)
Single process (Ezri's pool needs that module importable by name; 933 rows)."""
import collections, contextlib, csv, importlib.util, io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv
sys.argv = ["x"]
_s = importlib.util.spec_from_file_location("ht", os.path.join(HERE, "held_triage_2026_12_15.py"))
HT = importlib.util.module_from_spec(_s); _s.loader.exec_module(HT)
sys.argv = _argv
JOIN = ("E1", "E1f", "E2", "AE1", "AE1f")
WHY = {"E1": "la antaŭnomo kongruas kun la profilo", "E1f": "la antaŭnomo, mislegita, kongruas laŭ name-ungarble",
       "E2": "la inicialo kongruas kun la profilo"}


def main():
    tag = sys.argv[sys.argv.index("--tag") + 1]
    # --stem korespondantoj: the correspondents' tool's holds (2026-12-16), files named by that stem
    stem = sys.argv[sys.argv.index("--stem") + 1] if "--stem" in sys.argv else "grupoj"
    src = os.path.join(HERE, f"{stem}-{tag}.tsv")
    rows = [r for r in csv.DictReader(open(src, encoding="utf-8"), delimiter="\t") if r["verdict"] == "held: nur la familia nomo"]
    cnt, rul, card, out = collections.Counter(), [], [], []
    with contextlib.redirect_stdout(io.StringIO()):
        res = [HT.classify(r) for r in rows]
    for r, (k, st, sc, cand) in zip(rows, res):
        out.append((r, (k, st, sc, cand)))
        cnt[k] += 1
        if k in JOIN and st:
            if st in HT.CARD: card.append((r, k, st)); cnt["card: by hand"] += 1; continue
            why = WHY.get(k) or (f"la antaŭnomo, mislegita, kongruas laŭ name-ungarble; la familia nomo laŭ name-ungarble {sc}" if k == "AE1f"
                                 else f"la antaŭnomo kongruas; la familia nomo laŭ name-ungarble {sc}")
            rul.append((r["year"], r["pdf"], r["name as printed"], st, "sama", why)); cnt["joined by tool"] += 1
        elif k in JOIN: cnt["agrees with two candidates: held"] += 1
        elif k in ("E3", "F"):
            g = HT.alia_guard(r, k, cand)
            if g: cnt[f"{k} held: {g}"] += 1; continue
            rul.append((r["year"], r["pdf"], r["name as printed"], cand.split(";")[0], "alia",
                        "la antaŭnomo malsamas ol ĉiu, kiun la profilo donas" if k == "E3" else "la inicialo malsamas ol ĉiu, kiun la profilo donas")); cnt["alia by tool"] += 1
        elif k in ("A-", "A0"):
            rul.append((r["year"], r["pdf"], r["name as printed"], cand, "ne en la listo",
                        f"nur proksimaj formoj, sub la sojlo de name-ungarble ({sc})" if k == "A-" else "nur proksimaj formoj, neniu ĉe la familia nomo")); cnt["ne en la listo by tool"] += 1
    print(f"{len(rows)} holds read from {os.path.basename(src)}")
    for k in sorted(cnt): print(f"{cnt[k]:6}  {k}")
    if "--write" not in sys.argv: return
    paths = [os.path.join(HERE, f) for f in (f"{stem}-held-rulings-{tag}.tsv", f"{stem.upper()}-HELD-TRIAGE-{tag}.tsv", f"{stem.upper()}-HELD-CARD-{tag}.md")]
    if any(os.path.exists(p) for p in paths): sys.exit("refusing to overwrite: " + ", ".join(p for p in paths if os.path.exists(p)))
    with open(paths[0], "x", encoding="utf-8", newline="") as fh:
        fh.write(f"# grupoj_held_triage_2026_12_15.py --tag {tag} --write: Ezri's triage rules on the groups' surname-alone holds (approved by the editor 23:5x); only «sama» adds a line\n")
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(["year", "pdf", "name as printed", "stem", "ruling", "why"]); w.writerows(rul)
    with open(paths[1], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(["year", "pdf", "line", "town", "role", "name as printed", "class", "stem joined", "score", "candidates", "card"])
        for r, (k, st, sc, cand) in out: w.writerow([r["year"], r["pdf"], r["line"], r["town"], r["role"], r["name as printed"], k, st or "", sc, cand, "card" if st in HT.CARD else ""])
    with open(paths[2], "x", encoding="utf-8") as fh:
        fh.write(f"# The groups' holds that agree with a card person's profile, for a hand reading ({len(card)}; {tag})\n\n")
        for r, k, st in card: fh.write(f"- {r['year']}, PDF {r['pdf']}, l. {r['line']} · {r['town']} · {r['role']} of «{r['group']}»: «{r['name as printed']}» · {r['the rest'][:120]} · {k} → `{st}`\n")
    for p in paths: print("wrote", os.path.basename(p))


if __name__ == "__main__":
    main()
