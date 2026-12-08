#!/usr/bin/env python3
"""The sentences of a biography that rest on opinion lines alone and stand in its text, not in a note (build debt m26, the
smelt runbook l. 124: «the check by tool that every sentence citing only opinion lines is in a note or named by the writer as
kept»; the rule, the editor 2026-10-17,: a sentence resting only on opinion lines that the section's facts do
not need goes to a numbered note at its section's end, a judgement the episode turns on stays in the text, which is the
writer's call).

    tools/smelt_opinions.py STEM TAG [--all]      list them (read-only); --all: every person smelted under TAG

A sentence of part 1's text (not under «**Notoj.**», not the abstract) whose every cited line, «[L12, L40]», is of an
opinion kind in PROFILE-FROZEN-<tag>.md (juĝo, interpreto, historiografio; a characterisation or an anecdote belongs in the text). The writer may keep one in the text
(an episode turns on it); a tool cannot tell which, so the list is for the S5 reader or the editor, never a refusal.
smelt-s4-view.py prints the count. Ezri, 2026-12-08."""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
OPINION = {"juĝo", "interpreto", "historiografio"}   # not «karaktero»: anecdotes and characterisations are allowed in, provided they are attributed (the S4 rules)


def kinds(d, tag):
    out = {}
    for n, l in enumerate(open(os.path.join(d, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read().split("\n"), 1):
        m = re.search(r" · \{([^:;}]+)", l) if l.startswith("- $$$") else None
        if m: out[n] = m.group(1).strip()
    return out


def opinion_only(d, tag, text=None):
    """[(section heading, sentence)] for one biography; text: the return's text (default S4-RETURN-<tag>.md)."""
    if text is None:
        p = os.path.join(d, f"S4-RETURN-{tag}.md")
        if not os.path.exists(p): return []
        text = open(p, encoding="utf-8").read()
    K = kinds(d, tag)
    body = re.split(r"^## 2\.", text, maxsplit=1, flags=re.M)[0]
    out, head, in_notes, in_abstract = [], "", False, False
    for par in re.split(r"\n\s*\n", body):
        s = par.strip()
        if not s: continue
        if s.startswith("#"):
            head = s.lstrip("#").strip(); in_notes = False; in_abstract = head.lower().startswith("resumo"); continue
        if s.startswith("**Notoj"): in_notes = True; continue
        if in_notes or in_abstract: continue
        for sent in re.split(r"(?<=[.!?»])\s+(?=[A-ZĈĜĤĴŜŬÀ-Þ«(])", s):
            ls = [int(x) for x in re.findall(r"\bL(\d+)\b", " ".join(re.findall(r"\[([^\]]*L\d[^\]]*)\]", sent)))]
            if ls and all(K.get(n) in OPINION for n in ls):
                out.append((head, sent.strip()))
    return out


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2 and "--all" not in sys.argv: sys.exit(__doc__)
    tag = a[-1]
    stems = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(G, "smelt", "*", f"S4-RETURN-{tag}.md"))) \
        if "--all" in sys.argv else [a[0]]
    tot = 0
    for st in stems:
        d = os.path.join(G, "smelt", st)
        if not os.path.exists(os.path.join(d, f"PROFILE-FROZEN-{tag}.md")): continue
        xs = opinion_only(d, tag)
        tot += len(xs)
        if "--all" in sys.argv: print(f"{st}: {len(xs)}")
        else:
            for h, s in xs: print(f"- [{h}] {s[:300]}")
    print(f"{tot} sentences on opinion lines alone in the text, {len(stems)} biographies")


if __name__ == "__main__":
    main()
