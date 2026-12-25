#!/usr/bin/env python3
"""smelt-notes-check.py — the notes of every section of a biography: an empty or placeholder note, a gap in their numbers, a
mark in the section's text with no note, a note with no mark (2026-12-09; the editor, on Twombly's 1905 section, whose notes
read «1. ~~~ / 2. ~~~ / 3. Laŭ Progreso …» with the mark «³» in the text). By tool, no tokens; reads only.

    tools/smelt-notes-check.py TAG [STEM ...]

Reads part (1) of smelt/<stem>/S4-RETURN-<TAG>.md, every stem of the tag or those named. A section's notes are the numbered
items after its «**Notoj.**» line; its marks the superscript digits of its text (¹ ² ³ …). Prints one line a fault; exits 1
if any. Run in S5, and before the PDFs (the publishing runbook, step 6). Ezri, 2026-12-09."""
import glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SM = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "smelt")
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
PLACEHOLDER = re.compile(r"^\s*(?:~+|—+|-+|…|\.\.\.|\?+|TODO|xxx|\(?la numero \d+ ne estas uzita[^)]*\)?\.?)?\s*$", re.I)   # Süssmuth's «(La numero 1 ne estas uzita en ĉi tiu sekcio.)»

def check(stem, tag):
    p = os.path.join(SM, stem, f"S4-RETURN-{tag}.md")
    if not os.path.exists(p): return []
    t = open(p, encoding="utf-8").read()
    m = re.search(r"(?ms)^## 1\.[^\n]*\n(.*?)(?=^## 2\.|\Z)", t)
    out = []
    for sec in re.split(r"(?m)^### ", m.group(1) if m else "")[1:]:
        title = sec.split("\n", 1)[0].strip()
        body, _, notes = sec.partition("**Notoj.**")
        items = re.findall(r"(?m)^\s*(\d+)\.\s?(.*)$", notes) if notes else []
        have = {int(n) for n, _ in items}
        # a run of marks («²³» after one citation) is several notes where the run as one number is none and each digit is one
        marks = set()
        for x in re.findall(r"(?<!\bm)(?<!\bkm)(?<!\bcm)[⁰¹²³⁴⁵⁶⁷⁸⁹]+", body):   # «400 m³», «17 m²» are units (2026-12-23)
            n = int(x.translate(SUP)); ds = [int(c) for c in x.translate(SUP)]
            marks |= set(ds) if (n not in have and len(ds) > 1 and all(d in have for d in ds)) else {n}
        marks = sorted(marks)
        nums = [int(n) for n, _ in items]
        for n, txt in items:
            if PLACEHOLDER.match(txt): out.append(f"{stem}: «{title}»: note {n} empty or a placeholder («{txt.strip()}»)")
        if nums and nums != list(range(1, len(nums) + 1)): out.append(f"{stem}: «{title}»: notes numbered {nums}")
        full = {int(n) for n, txt in items if not PLACEHOLDER.match(txt)}
        for k in marks:
            if k not in full: out.append(f"{stem}: «{title}»: the mark {k} in the text has no note")
        for k in sorted(full):
            if k not in marks: out.append(f"{stem}: «{title}»: note {k} has no mark in the text")
        if marks and not notes: out.append(f"{stem}: «{title}»: marks {marks} but no «Notoj.»")
    return out

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a: sys.exit(__doc__)
    tag, stems = a[0], a[1:] or sorted({p.split(os.sep)[-2] for p in glob.glob(os.path.join(SM, "*", f"S4-RETURN-{a[0]}.md"))})
    faults = [f for s in stems for f in check(s, tag)]
    for f in faults: print(f)
    print(f"{tag}: {len(stems)} biographies, {len(faults)} note faults")
    sys.exit(1 if faults else 0)

if __name__ == "__main__":
    main()
