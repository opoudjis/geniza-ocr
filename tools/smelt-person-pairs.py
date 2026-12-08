#!/usr/bin/env python3
"""The fold and same-act pairs that touch a person's heads, before the smelt's groups (build debt m3; the smelt runbook's
step 2: «Not built yet: a tool that lists those pairs for a person, or for the whole smelt list at once; by hand until then»).

    tools/smelt-person-pairs.py STEM [STEM=SURNAME ...] [--all] [--min-lines N] [--far] [--write FILE]

A person's heads: the head of profiles/<stem>.md («# HEAD — rikoltita profilo»; STEM=SURNAME gives the head when the profile
is split from a shared surname), and every NAME the names register files under that head (a fact key, confirmed). --all: every
person with a smelt folder (smelt/<stem>/).

Read, never written:
  profiles/build/FOLD-CANDIDATES-LATEST.tsv   tools/name-fold-candidates.py --write: two spellings, one person? (class A, B, C)
  profiles/build/SAME-ACT-PAIRS-LATEST.tsv    tools/same_act.py --write: one act under two heads; «near» (the names
                                              confusable: a fold's evidence), «far» (a candidate dispute)
  profiles/FOLD-RULINGS.tsv                   a pair ruled «same» or «two» is left out, so a ruling is asked once
  profiles/NAMES-REGISTER.tsv                 a pair the register already joins is left out («keep apart» rows too)

Each person: the fold candidates on his heads (the other head, its lines, the class, the given names' verdict, the spelling
score), then the same-act pairs grouped by the other head (near first; far only with --far, since most far pairs are shared
acts, classes S and J), each with its acts. The pair files are only as fresh as their last --write: a warning is printed
where they are older than profiles/build/FACTS-LIST.tsv, the last harvest's. It proposes; it folds and rules nothing. A
ruling goes to FOLD-RULINGS.tsv and a «same» into the register (the sinter runbook's step 5). Ezri, 2026-12-08."""
import argparse, collections, csv, glob, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names_register

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
B = os.path.join(G, "profiles", "build")
FOLDS, SAME, FACTS = (os.path.join(B, f) for f in ("FOLD-CANDIDATES-LATEST.tsv", "SAME-ACT-PAIRS-LATEST.tsv", "FACTS-LIST.tsv"))


def slug(h):
    """A head's profile slug, as smelt-s2-prep.py's _slug: the qualifier dropped, accents folded."""
    h = re.sub(r"\s*\(.*", "", h)
    h = "".join(c for c in unicodedata.normalize("NFD", h.upper()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")


def head_of(stem):
    p = os.path.join(G, "profiles", stem + ".md")
    if not os.path.exists(p): return None
    m = re.match(r"# (.+?) — rikoltita profilo", open(p, encoding="utf-8").readline())
    return m.group(1).strip() if m else None


def rows(path):
    csv.field_size_limit(sys.maxsize)
    with open(path, encoding="utf-8") as fh:
        return list(csv.reader((l for l in fh if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stems", nargs="*", help="profile slugs; STEM=SURNAME where the profile is split from a shared surname")
    ap.add_argument("--all", action="store_true", help="every person with a smelt folder")
    ap.add_argument("--min-lines", type=int, default=1, help="leave out a fold candidate whose other head has fewer lines")
    ap.add_argument("--far", action="store_true", help="also the far same-act pairs (candidate disputes)")
    ap.add_argument("--write", help="write the report to this file as well as printing it")
    a = ap.parse_args()
    stems = list(a.stems)
    if a.all:
        stems += sorted(s for s in (os.path.basename(os.path.dirname(d)) for d in glob.glob(os.path.join(G, "smelt", "*", "")))
                        if head_of(s))   # smelt/'s other folders (portretoj, ourdocs) are no persons
    if not stems: ap.error("name a stem, or --all")

    out = []
    say = out.append
    facts_t = os.path.getmtime(FACTS) if os.path.exists(FACTS) else 0
    for f in (FOLDS, SAME):
        if os.path.getmtime(f) < facts_t:
            say(f"⚠ {os.path.basename(f)} is older than the last harvest's FACTS-LIST.tsv: rerun its tool's --write for current pairs.")

    reg = names_register.aliases()
    by_main = collections.defaultdict(set)
    for n, m in reg.items(): by_main[m.upper()].add(n)
    joined = {frozenset((slug(n), slug(m))) for n, m in reg.items()}
    for r in rows(names_register.REGISTER):   # «keep apart» rows: ruled two
        if len(r) > 3 and r[3] == "keep apart" and r[0] != "name":
            joined |= {frozenset((slug(r[0]), slug(x))) for x in (r[1], r[2]) if x.strip()}
    ruled = {frozenset(r[:2]): r[2] for r in rows(os.path.join(G, "profiles", "FOLD-RULINGS.tsv")) if len(r) > 2}

    folds = rows(FOLDS)
    fh, folds = folds[0], folds[1:]
    same = rows(SAME)
    sh, same = same[0], same[1:]
    si = {k: i for i, k in enumerate(sh)}

    total = 0
    for st in stems:
        stem, _, sur = st.partition("=")
        head = sur.strip() or head_of(stem)
        if not head:
            say(f"\n## {stem}: no profile head (profiles/{stem}.md missing or headless)"); continue
        heads = {head.upper()} | by_main.get(head.upper(), set())
        hs = {slug(h) for h in heads}
        done = lambda o: frozenset((slug(head), slug(o))) in ruled or frozenset((slug(head), slug(o))) in joined

        fc = []
        for r in folds:
            if len(r) < 13: continue
            name, target = r[2], r[5]
            if slug(name) in hs and slug(target) not in hs: other, ol = target, r[6]
            elif slug(target) in hs and slug(name) not in hs: other, ol = name, r[3]
            else: continue
            if done(other) or int(ol or 0) < a.min_lines: continue
            fc.append((r[0], other, ol, r[10], r[8], r[11][:160]))
        acts = collections.defaultdict(list)
        for r in same:
            ha, hb = r[si["head_a"]], r[si["head_b"]]
            if slug(ha) in hs and slug(hb) not in hs: other = hb
            elif slug(hb) in hs and slug(ha) not in hs: other = ha
            else: continue
            if r[si["near_or_far"]] == "far" and not a.far: continue
            if done(other): continue
            acts[(r[si["near_or_far"]], other)].append(r)

        say(f"\n## {stem} — {head}" + (f" (also filed: {', '.join(sorted(heads - {head.upper()}))})" if len(heads) > 1 else ""))
        if not fc and not acts:
            say("Nothing open."); continue
        if fc:
            say(f"\n**Fold candidates ({len(fc)}):** class · other head · its lines · given names · spelling · names")
            for c in sorted(fc, key=lambda c: (c[0], -int(c[2] or 0))):
                say(f"- {c[0]} · {c[1]} · {c[2]} · {c[3]} · {c[4]} · {c[5]}")
        for kind in ("near", "far"):
            ks = sorted((k for k in acts if k[0] == kind), key=lambda k: -len(acts[k]))
            if not ks: continue
            say(f"\n**Same-act pairs, {kind} ({sum(len(acts[k]) for k in ks)} acts, {len(ks)} other heads):**")
            for k in ks:
                cl = collections.Counter(r[si["class"]] for r in acts[k])
                say(f"- {k[1]}: {len(acts[k])} ({', '.join(f'{c} {n}' for c, n in cl.most_common())})")
                for r in acts[k][:3]:
                    say(f"  - {r[si['kind']]}: {r[si['object']]}, {r[si['year']]} — {r[si['source_a']]} ~ {r[si['source_b']]}"
                        + (" ❓" if r[si["marked"]] else ""))
                if len(acts[k]) > 3: say(f"  - … {len(acts[k]) - 3} more")
        total += len(fc) + sum(len(v) for v in acts.values())
    say(f"\n{len(stems)} people, {total} open items (fold candidates and acts).")
    text = "\n".join(out)
    print(text)
    if a.write:
        open(a.write, "w", encoding="utf-8").write(text + "\n")


if __name__ == "__main__":
    main()
