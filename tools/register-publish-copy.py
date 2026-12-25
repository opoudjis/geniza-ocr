#!/usr/bin/env python3
"""The authority registers' published copies (Miles, 2026-12-09; the editor: the registers published, the scrub).

The working registers keep, in their notes, the editor's rulings in his own words.
What the site publishes carries no one's private words, as the runbooks on GitHub do not: the
rulings themselves are in the runbooks, paraphrased. So each published copy is the working file with every quotation that
follows / «la redaktoro» taken out, to the end of its clause (its bracket, else its column), so his words
and what they answer go together, and the punctuation left dangling tidied («the editor, 2026-10-13: «A»)»
). The attribution and the date stay. Nothing else changes: the sources' own quotations (eo.wikipedia, the
Enciklopedio) stay, as the page «Registroj» describes them.

    python3 tools/register-publish-copy.py --out DIR [--check]
writes one copy a register into DIR (refused if DIR has any of them), and prints, for each, the quotations taken out and
what is left that still looks like the editor's words (expected 0). --check writes nothing.
"""
import argparse, os, re, sys

G = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "published", "heterophony-resources", "geniza")
REGISTERS = ["profiles/NAMES-REGISTER.tsv", "profiles/SCOPE-REGISTER.tsv", "dowse/IDO-NAMES-2026-10-27b.tsv",
             "dowse/ROSTER-FULL-CROSS-ARC-2026-12-02.txt", "dowse/ROSTER-WIKIDATA-2026-12-02.tsv",
             "profiles/gazetteer/GAZETTEER-2026-11-19g.tsv", "profiles/gazetteer/GAZETTEER-FORMS-2026-11-19g.tsv",
             "profiles/EVENT-CALENDAR.tsv", "profiles/SIGLA.tsv", "profiles/SIGLA-EO.tsv", "profiles/SIGLA-ONLINE.tsv",
             "OCR-ITEM-TABLE.tsv", "OCR-ITEM-KEYS.tsv", "profiles/WORKS-REGISTER.tsv"]
WHO = re.compile(r"(?i)\b(the editor|la redaktoro|the editor's|editor's)\b")
CHAIN = re.compile(r"\s*(?:[;,]|\band\b|\bkaj\b)?\s*(?=«)")
LEFT = re.compile(r"(?i)\b(the editor|la redaktoro)[^\t«»\n]{0,40}«")


def quote_end(t, i):
    """t[i] is «: the index after its balanced closing », or None if the line ends first."""
    depth = 0
    for j in range(i, len(t)):
        c = t[j]
        if c == "«": depth += 1
        elif c == "»":
            depth -= 1
            if depth == 0: return j + 1
        elif c in "\t\n": return None
    return None


def scope_end(t, i):
    """From i, the end of the attribution's clause: its bracket's closing «)», or the column's end (a tab), or the line's."""
    depth = 0
    for j in range(i, len(t)):
        c = t[j]
        if c == "(": depth += 1
        elif c == ")":
            if depth == 0: return j
            depth -= 1
        elif c in "\t\n": return j
    return len(t)


def strip(line):
    """Every quotation from «the editor» to the end of its clause (its bracket, else its column) taken out: his words and
    what they answer («to Miles's «…»: «…»», «the list: «…»», «first …, then: «…»»), the cautious side."""
    out, i, n = [], 0, 0
    for m in WHO.finditer(line):
        if m.start() < i: continue
        end = scope_end(line, m.end())
        j, pieces, took = m.end(), [], 0
        while True:
            k = line.find("«", j, end)
            if k < 0: break
            e = quote_end(line, k)
            if e is None or e > end: break
            pieces.append(line[j:k]); j = e; took += 1
        if not took: continue
        out.append(line[i:m.end()]); out.extend(pieces); n += took
        i = j
    out.append(line[i:])
    s = "".join(out)
    if n:   # the punctuation left dangling where the quotations were
        s = re.sub(r"[ ]*[:;,]([ ]*[:;,])+", lambda mm: mm.group(0).strip()[-1], s)
        s = re.sub(r"[ \t]*[:;,][ ]*(?=[)\];,.])", "", s)
        s = re.sub(r"[ ]*:[ ]*(?=\t|$)", "", s)
        s = re.sub(r"\(\s*\)", "", s)
        s = re.sub(r" {2,}", " ", s)
        s = re.sub(r" +([,;:)])", r"\1", s)
    return s, n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not a.check:
        clash = [os.path.basename(r) for r in REGISTERS if os.path.exists(os.path.join(a.out, os.path.basename(r)))]
        if clash: sys.exit(f"refused: {a.out} already has {clash}")
        os.makedirs(a.out, exist_ok=True)
    for r in REGISTERS:
        src = os.path.join(G, r)
        lines, taken = [], 0
        for l in open(src, encoding="utf-8"):
            s, n = strip(l); lines.append(s); taken += n
        text = "".join(lines)
        left = [x for x in text.split("\n") if strip(x)[1]]   # the strip run again finds nothing
        print(f"{r}: {taken} quotations taken out; left that still look like the editor's words: {len(left)}")
        if not a.check:
            with open(os.path.join(a.out, os.path.basename(r)), "x", encoding="utf-8") as f: f.write(text)


if __name__ == "__main__":
    main()
