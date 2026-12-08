#!/usr/bin/env python3
"""Foreign accents read as Esperanto letters, in the profiles' heads (build debt r14; the dress runbook l. 69; the editor,
2026-10-29: an artefact of Esperanto text carrying French, German and Spanish names read with an Esperanto model): a head written with ĉ ĝ ŝ ŭ ĥ where another head holds the same name with the national
accent the OCR misreads so (ocr/method/OCR-CONFUSIONS-2026-10-29.md: ê é è ë ě õ read ĉ; ñ ń ö î read ŭ; â ò read ŝ; ñ
read ĥ; č read ĝ) is the OCR's, never the writer's Esperantisation, and is folded into that head for the identification.

    tools/accent-readings.py [--write]

Read-only by default: prints the pairs, the garbled head and its lines, the national head and its lines, and writes
profiles/build/ACCENT-READINGS-LATEST.md (the flag for the reading copy). --write appends each pair not yet in the names
register as a «fact key» row, confirmed by the rule (the harvest's canon() files by the explicit table only, names are never to be joined by fuzzy matching, under any circumstances), so the next harvest files the garbled head's lines under the national one. A pair the register keeps
apart, or a head the register already files elsewhere, is left out. Not built: a place in a line (no place has a head;
the gazetteer's forms are matched by tools/gazetteer.py's own folding, accents off). Ezri, 2026-12-08."""
import csv, glob, itertools, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names_register

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
# the Esperanto letter the OCR writes ← the national letters it stands for, by the measured confusions (share ≥ 5%)
SRC = {"Ĉ": "ÊÉÈËĚÕ", "Ŭ": "ÑŃÖÎ", "Ŝ": "ÂÒ", "Ĥ": "Ñ", "Ĝ": "Č"}
SLAVIC = re.compile(r"[IE]Ĉ(?:\b|$)|ĈOV|ĈUK|ĈENK|ĈIK(?:\b|$)|ĈEV")


def heads():
    out = {}
    for p in glob.glob(os.path.join(G, "profiles", "*.md")):
        with open(p, encoding="utf-8") as fh:
            m = re.match(r"# (.+?) — rikoltita profilo", fh.readline())
            if m: out[m.group(1).strip()] = sum(1 for l in fh if l.startswith("- $$$"))
    return out


def candidates(h):
    slots = [(i, SRC[c]) for i, c in enumerate(h) if c in SRC]
    if not slots or len(slots) > 4: return []
    out = []
    for combo in itertools.product(*[s for _, s in slots]):
        x = list(h)
        for (i, _), c in zip(slots, combo): x[i] = c
        out.append("".join(x))
    return out


def main():
    H = heads()
    reg = names_register.aliases()
    apart = set()
    with open(names_register.REGISTER, encoding="utf-8") as fh:
        for r in csv.reader((l for l in fh if not l.startswith("#")), delimiter="\t"):
            if len(r) > 3 and r[3] == "keep apart": apart |= {frozenset((r[0].upper(), x.upper())) for x in r[1:3] if x.strip()}
    pairs = []
    for h, n in sorted(H.items()):
        if dict.__contains__(reg, h.upper()): continue
        for c in candidates(h):
            # two guards (the first run, 2026-12-08: BENKOVIĈ → BENKOVIË, SIĈOV → SIÉOV, the Slavic č written ĉ, its
            # «national» twin itself a garble of -IĆ): no Slavic ending in ĉ, and the national head holds at least as many
            # lines as the OCR's form
            if SLAVIC.search(h) or H.get(c, 0) < n: continue
            if c in H and not any(x in c for x in SRC) and frozenset((h.upper(), c.upper())) not in apart:
                pairs.append((h, n, c, H[c])); break
    doc = ["# Foreign accents read as Esperanto letters: the heads (generated)", "",
           f"`[tools/accent-readings.py: {len(pairs)} heads written with an Esperanto letter where another head holds the national "
           "accent the OCR misreads so; each is the OCR's reading, to be filed under the national head (--write: a «fact key» row of "
           "the names register) and read in the copy with the accent.]`", ""]
    doc += [f"- {h} ({n} lines) → {c} ({m} lines)" for h, n, c, m in pairs]
    open(os.path.join(G, "profiles", "build", "ACCENT-READINGS-LATEST.md"), "w", encoding="utf-8").write("\n".join(doc) + "\n")
    print("\n".join(doc[2:]))
    if "--write" in sys.argv and pairs:
        with open(names_register.REGISTER, "a", encoding="utf-8") as fh:
            for h, n, c, m in pairs:
                fh.write("\t".join([h, "", c, "fact key", "", "", "the accent rule (build debt r14, tools/accent-readings.py): an Esperanto "
                                    "letter the OCR read for the national accent (ocr/method/OCR-CONFUSIONS-2026-10-29.md)", "confirmed",
                                    f"{n} lines under the OCR's form, {m} under the national (2026-12-08)"]) + "\n")
        print(f"{len(pairs)} rows appended to {os.path.relpath(names_register.REGISTER, ROOT)}")


if __name__ == "__main__":
    main()
