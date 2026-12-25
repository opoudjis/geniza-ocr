#!/usr/bin/env python3
"""The name guard (2026-12-18): no biography goes out whose own name is not the card's person.

Georgo Davidov's biography was smelted under the card's «davidov», whose man is Jonko of Silistra (QUEUE, 2026-12-17); the
release check now refuses a biography whose forenames (the writer's title, the gist view's title, smelt/TITOLOJ.tsv) share
none with the card's full_name. Forenames agree when one is a prefix of the other, an initial included («Ch.» Charles), or
their first three letters are the same after folding (Nikolai, Nikolaj; Aleksandro, Aleksander; Þorsteinn, Thorsteinn).
Other spellings of one person (Hindrik and Hendrik Bulthuis) are signed one by one in smelt/NOMOJ-KONTROLITAJ.tsv
(stem, card name, biography name, who and why), as the namesakes' gate's SAMNOMULOJ-KONTROLITAJ.tsv.

As a script: smelt_name_guard.py TAG [STEM ...] prints every biography of TAG and its verdict.
"""
import csv, glob, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.normpath(os.path.join(HERE, "..", "published", "heterophony-resources", "geniza"))
SMELT = os.path.join(G, "smelt")
CHECKED = os.path.join(SMELT, "NOMOJ-KONTROLITAJ.tsv")
PARTICLES = {"de", "d", "van", "der", "den", "von", "y", "la", "le", "di", "da", "naskita", "post", "smelt", "s4", "jr", "sr"}


def fold_words(s):
    """lower-case words without accents (þ as th), for comparing names"""
    s = s.replace("Þ", "Th").replace("þ", "th").replace("ŭ", "u").replace("Ŭ", "U")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()
    return re.findall(r"[a-z]+", s)


def forenames(name, surname_words):
    """the forename words of a name: without the surname's words, particles, figures and bracketed notes"""
    name = re.sub(r"\((?:[^()]*\d[^()]*|smelt[^()]*)\)", " ", name)   # «(1870–1939)», «(smelt S4, …)»
    name = re.sub(r"[«»“”\"]\w+[«»“”\"]", " ", name)                  # a nickname in quotes («Nino»)
    return [w for w in fold_words(name) if w not in surname_words and w not in PARTICLES]


def agree(a, b):
    return a.startswith(b) or b.startswith(a) or (len(a) >= 3 and len(b) >= 3 and a[:3] == b[:3])


def checked():
    if not os.path.exists(CHECKED): return set()
    return {(r[0], r[2]) for r in (l.split("\t") for l in open(CHECKED, encoding="utf-8").read().split("\n")[1:] if l.strip())}


def bio_names(stem, tag):
    """the names the biography gives its subject: the writer's title, the gist view's, the ruled title"""
    out = []
    p = os.path.join(SMELT, stem, f"S4-LABELLED-{tag}.md")
    if os.path.exists(p):
        t = open(p, encoding="utf-8").read()
        m = re.search(r"(?m)^# La biografio de (.+)$", t) or re.search(r"(?m)^# (?!Raporto)(.+)$", t)
        if m: out.append(("the writer's title", re.sub(r"\s*\((?:smelt )?S4, [^)]*\).*$", "", m.group(1)).strip()))
    gv = os.path.join(SMELT, stem, f"S4-GIST-VIEW-{tag}.md")
    if os.path.exists(gv):
        m = re.search(r"(?m)^# La skiza biografio de (.+)$", open(gv, encoding="utf-8").read())
        if m: out.append(("the gist view's title", m.group(1).strip()))
    tp = os.path.join(SMELT, "TITOLOJ.tsv")
    if os.path.exists(tp):
        for r in (l.split("\t") for l in open(tp, encoding="utf-8").read().split("\n")[1:] if l.strip()):
            if r[0] == stem: out.append(("smelt/TITOLOJ.tsv", r[1]))
    return out


def refuse_reason(stem, tag, card):
    """None when the biography's names agree with the card's person, else why not"""
    if not card: return f"{stem}: no card row"
    full = card.get("full_name", "")
    sur = set(fold_words(full.split(",")[0].split()[-1] if full.split() else "")) | set(fold_words(stem.split("-")[-1]))
    sur |= set(w for w in fold_words(full) if w in fold_words(stem))   # Skeel-Giörling, Radvan-Rypinskij
    cf = forenames(re.sub(r",.*$", "", full), sur) + forenames(re.sub(r"^[^(]*", "", full), sur)   # «Jean Allum (Fernand Jean Mathias)»
    ok = checked()
    bad = []
    for where, name in bio_names(stem, tag):
        bf = forenames(name, sur | set(fold_words(name.split("(")[0].split()[-1] if name.split() else "")))
        if not bf or not cf: continue   # a bare surname («ALLUM») says nothing either way
        if any(agree(a, b) for a in bf for b in cf): continue
        if (stem, name) in ok: continue
        bad.append(f"{where} «{name}»")
    if bad: return f"{stem}: the card's person is «{full}», but " + "; ".join(bad)
    return None


if __name__ == "__main__":
    import importlib.util
    tag, stems = sys.argv[1], sys.argv[2:]
    sys.argv = sys.argv[:1]
    sp = importlib.util.spec_from_file_location("pp", os.path.join(HERE, "prosopography-pdf.py"))
    pp = importlib.util.module_from_spec(sp)
    import smelt_s5_gate; smelt_s5_gate.gate = lambda *a, **k: None   # read only: no S5 gate, no ledger row
    sp.loader.exec_module(pp)
    stems = stems or sorted(f.split(os.sep)[-2] for f in glob.glob(os.path.join(SMELT, "*", f"S4-LABELLED-{tag}.md")))
    n = 0
    for s in stems:
        r = refuse_reason(s, tag, pp.card_row(s))
        if r: print("REFUSED  " + r); n += 1
    print(f"{n} of {len(stems)} refused")
