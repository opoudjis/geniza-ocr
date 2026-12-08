#!/usr/bin/env python3
"""resmelt-count.py — for a smelted person, how much of the last smelt's episodes a resmelt could keep (the editor, 2026-11-16 12:1x:
; Fable's answer,
geniza/ocr/method/RESMELT-EFFICIENCY-FABLE-2026-11-16.md, step 1; approved).

    python3 tools/resmelt-count.py TAG STEM[=FOLDER] [STEM …] [--out FILE.tsv]

Reads, for each person, smelt/<folder>/PROFILE-FROZEN-<TAG>.md (the lines the smelt read; «L» = a line's number in that file),
S3-COMPRESSED-<TAG>.md (the tool's items G, S, R, U and the reader's items →, each with its L numbers; a span S names its members),
the episodes E… of every S3-RETURN-<TAG>*.md (each citing items and L numbers), and the profile now, profiles/<stem>.md. Then:
  - a frozen line is UNCHANGED if the profile now holds it word for word, or but for a locator's line number («, l. N») and the
    notes after «⟵»; otherwise CHANGED OR GONE;
  - a line now is NEW if it matches no frozen line so;
  - an episode is KEPT if every line it cites is unchanged and no new line has the kind and object of one of its lines at a
    compatible year (the same year, a year either side, or either undated); else TOUCHED. This approximates tools/fact-groups.py's
    rule (same kind, same object, compatible dates); its entity match is not used, so a new line can be missed where the object is
    spelt otherwise (the reader's flag on kept episodes is Fable's guard);
  - a new line that touches no episode is NEW, IN NO OLD EPISODE.
Prints one row a person: episodes, kept, touched; the lines now in kept episodes, in touched ones, unchanged but in no episode,
new joining an episode, new in none; and the kept share (lines now in kept episodes over the lines now). Read-only; --out
writes a new file only. Ezri, 2026-11-16."""
import argparse, glob, os, re, sys
CITED_ONLY = False
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")

BY_PLACE = False

def loose(l):
    if BY_PLACE:   # a reworded line at the same place: head, date, kind and object, and the locator's item and page
        m = re.match(r"(- \$\$\$ .+? \$\$\$(?: \([^)]*\))? \*\*[^*]*\*\* · \{[^}]*\})", l)
        loc = re.search(r" · ([a-z0-9][\w.-]*(?:, (?:PDF|¶|p\.) ?[\w–-]+)?)", l[m.end():]) if m else None
        locs = re.findall(r"[a-z0-9][\w.-]*-\d{4}[\w.-]*, (?:PDF|¶) ?\d+", l)
        if m and locs: return m.group(1) + " @ " + locs[-1]
    l = re.sub(r", l\. \d+(?:[-–]\d+)?", "", l)
    l = re.sub(r"\s*⟵.*$", "", l)
    return re.sub(r"\s+", " ", l).strip()

def kind_obj_year(l):
    m = re.match(r"- \$\$\$ .+? \$\$\$(?: \([^)]*\))? \*\*([^*]*)\*\* · \{([^}]*)\}", l)
    if not m: return None
    date, ko = m.groups()
    y = re.search(r"\b(1[6-9]\d\d|20\d\d)\b", date)
    first = ko.split(";")[0]
    k, _, o = first.partition(":")
    o = re.sub(r"\s+", " ", o.strip().lower())
    return (k.strip().lower(), o, int(y.group(1)) if y else None)

def compatible(a, b):
    return a is None or b is None or abs(a - b) <= 1

def ids_and_ls(text):
    ids = set(re.findall(r"\b([GSRUN]\d+)\b", text))
    ls = set()
    for a, b in re.findall(r"\bL(\d+)(?:\s*[–-]\s*L?(\d+))?", text):
        a = int(a); b = int(b) if b else a
        if b >= a and b - a < 500: ls.update(range(a, b + 1))
        else: ls.add(a)
    return ids, ls

def count(tag, stem, folder):
    d = os.path.join(G, "smelt", folder)
    fz = os.path.join(d, f"PROFILE-FROZEN-{tag}.md")
    cp = os.path.join(d, f"S3-COMPRESSED-{tag}.md")
    if not os.path.exists(fz) or not os.path.exists(cp): return None, f"{stem}: no frozen profile or compressed file for {tag}"
    flines = open(fz, encoding="utf-8").read().split("\n")
    frozen = {i + 1: l for i, l in enumerate(flines) if l.startswith("- $$$")}
    prof = os.path.join(G, "profiles", f"{stem}.md")
    now = [l for l in open(prof, encoding="utf-8").read().split("\n") if l.startswith("- $$$")]
    now_exact, now_loose = set(now), {loose(l) for l in now}
    unchanged = {n for n, l in frozen.items() if l in now_exact or loose(l) in now_loose}
    fr_exact, fr_loose = set(frozen.values()), {loose(l) for l in frozen.values()}
    new = [l for l in now if l not in fr_exact and loose(l) not in fr_loose]
    # the tool's items: id -> L numbers, a span's members resolved
    items, members = {}, {}
    for l in open(cp, encoding="utf-8"):
        m = re.match(r"- (?:→ )?\*\*([GSRUN]\d+)\*\*", l)
        if not m: continue
        i = m.group(1); ids, ls = ids_and_ls(l[m.end():])
        items[i] = ls; members[i] = ids - {i}
    # the S3 readers' own groups, section 2 of each return (2026-11-17, found by Beauchemin's resmelt trial: an episode citing
    # «G1001» was counted on its other lines only; smelt-ledger.py had the same fault)
    for f in sorted(glob.glob(os.path.join(d, f"S3-RETURN-{tag}*.md"))):
        if ".piece-" in os.path.basename(f) or "-read-" in os.path.basename(f): continue
        sec2 = re.search(r"(?ms)^## 2\..*?(?=^## 3\.|\Z)", open(f, encoding="utf-8").read())
        for l in (sec2.group(0).split("\n") if sec2 else []):
            m = re.match(r"\s*(?:- )?\**(G\d+)\**:\s*", l)
            if not m or m.group(1) in items: continue
            ids, ls = ids_and_ls(l[m.end():]); items[m.group(1)] = ls; members[m.group(1)] = ids - {m.group(1)}
    def resolve(i, seen=()):
        if i in seen: return set()
        out = set(items.get(i, set()))
        for j in members.get(i, ()): out |= resolve(j, seen + (i,))
        return out
    # the episodes, from every S3 return of the tag (the joined one and its parts: one entry an episode id)
    eps = {}
    for f in sorted(glob.glob(os.path.join(d, f"S3-RETURN-{tag}*.md"))):
        if ".piece-" in os.path.basename(f) or "-read-" in os.path.basename(f): continue
        for l in open(f, encoding="utf-8"):
            m = re.match(r"\s*(?:- )?\**(E\d+)\**:", l)
            if not m or m.group(1) in eps: continue
            ids, ls = ids_and_ls(l[m.end():])
            for i in ids: ls |= resolve(i)
            eps[m.group(1)] = {n for n in ls if n in frozen}
    if not eps: return None, f"{stem}: no episodes found in S3-RETURN-{tag}*.md"
    newkeys = [k for k in (kind_obj_year(l) for l in new) if k]
    kept, touched, joined_new = set(), set(), set()
    for e, ls in eps.items():
        hit = any(n not in unchanged for n in ls)
        keys = [k for k in (kind_obj_year(frozen[n]) for n in ls) if k]
        for nk_i, nk in enumerate(newkeys if not CITED_ONLY else []):
            if any(nk[0] == k[0] and nk[1] == k[1] and compatible(nk[2], k[2]) for k in keys):
                hit = True; joined_new.add(nk_i)
        (touched if hit else kept).add(e)
    in_kept = {n for e in kept for n in eps[e]}
    in_touched = {n for e in touched for n in eps[e]} - in_kept
    in_any = in_kept | in_touched
    row = dict(stem=stem, frozen_lines=len(frozen), now_lines=len(now), episodes=len(eps), kept=len(kept), touched=len(touched),
               lines_in_kept=len(in_kept & unchanged), lines_in_touched=len(in_touched & unchanged),
               unchanged_in_no_episode=len(unchanged - in_any), new_joining=len(joined_new), new_in_none=len(new) - len(joined_new),
               changed_or_gone=len(set(frozen) - unchanged))
    row["kept_share"] = round(row["lines_in_kept"] / max(1, len(now)), 3)
    return row, None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag"); ap.add_argument("stems", nargs="+"); ap.add_argument("--out")
    ap.add_argument("--cited-only", action="store_true", help="an upper bound: an episode is kept when the lines it cites are "
                    "unchanged, new lines not considered")
    ap.add_argument("--by-place", action="store_true", help="a line reworded at the same place (head, date, kind and object, item "
                    "and page) counts as unchanged")
    a = ap.parse_args()
    global CITED_ONLY, BY_PLACE
    CITED_ONLY, BY_PLACE = a.cited_only, a.by_place
    if a.out and os.path.exists(a.out): sys.exit(f"refusing, exists: {a.out}")
    rows = []
    for s in a.stems:
        stem, _, folder = s.partition("=")
        r, err = count(a.tag, stem, folder or stem)
        if err: print(err); continue
        rows.append(r)
        print("\t".join(f"{k}={v}" for k, v in r.items()))
    if a.out and rows:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write("\t".join(rows[0]) + "\n")
            for r in rows: fh.write("\t".join(str(v) for v in r.values()) + "\n")
        print("wrote", a.out)

if __name__ == "__main__":
    main()
