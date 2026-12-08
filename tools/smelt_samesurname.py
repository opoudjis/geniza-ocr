"""The other profiles of a biography's surname: the namesakes the namesake step must show the writer, and the check that no
biography says «Neniuj samnomuloj» while they exist (the editor, 2026-12-08 00:1x, of Georgi Atanasov's «Neniuj samnomuloj en
la fakt-eltirado.»). Until then smelt-s2-prep.py's namesake step read only the subject's own frozen profile and never
saw the harvest's other profiles of the surname (its PERSONS splits, the index of a shared surname, the ambiguous file).

    same_surname(stem) -> [(profile, n_lines, n_others, kind)]

The surname is the profile's head, the commonest «$$$ HEAD $$$» of smelt/<stem>/PROFILE-FROZEN-*.md (else of profiles/<stem>.md):
ATANASOV → atanasov. A profile of profiles/ is the surname's when one of its name's parts is a part of the head of 4 letters or
more (zabilon-d-her → zabilon, ranfaing-zabilon; radvan-ripinski → ripinski, radvan-ripinskij), or the head run together is
one of its parts (mac-kenzie → mackenzie, dumbreck-mackenzie); never a longer word ending in it (blanc: not cherblanc, leblanc). kind: «index» (the harvest's list of a shared
surname, no lines of its own), «ambiguous» (the lines PERSONS could not give one person; n_others its «(others)» and «(alia
persono)» lines), «profile». A profile so found may be another man or the subject under another spelling: the writer or the
checker tells which; only another man is a namesake.

The checked exceptions, smelt/SAMNOMULOJ-KONTROLITAJ.tsv (stem, profiles, ruling): a biography whose «Neniuj samnomuloj» was
checked against the profiles found and is right (an OCR form of the subject's own name, say). Ezri, 2026-12-08."""
import collections, glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
P = os.path.join(G, "profiles")
NONE_LINE = "Neniuj samnomuloj en la fakt-eltirado."


def _slug(h):
    import unicodedata
    h = re.sub(r"\s*\(.*", "", h)
    h = "".join(c for c in unicodedata.normalize("NFD", h.upper()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")


def head(stem):
    fz = sorted(glob.glob(os.path.join(G, "smelt", stem, "PROFILE-FROZEN-*.md")))
    src = fz[-1] if fz else os.path.join(P, f"{stem}.md")
    if not os.path.exists(src): return None
    c = collections.Counter(re.findall(r"^- (?:⏸ )?\$\$\$ (.+?) \$\$\$", open(src, encoding="utf-8").read(), re.M))
    return c.most_common(1)[0][0] if c else None


def same_surname(stem):
    h = head(stem)
    if not h: return []
    hs = _slug(h); parts = {t for t in hs.split("-") if len(t) >= 4}; run = hs.replace("-", "")
    out = []
    for f in sorted(glob.glob(os.path.join(P, "*.md"))):
        n = os.path.basename(f)[:-3]
        if n == stem: continue
        base = n[:-len("-ambiguous")] if n.endswith("-ambiguous") else n
        bp = set(base.split("-"))
        # the feminine of a Slavic or Greek surname (ATANASOVA beside ATANASOV, AVILOVA beside AVILOV) is the surname's too
        fem = {run + "a", run + "aja"} | ({run[:-2] + "aja"} if run.endswith("ij") else set()) | ({run[:-1] + "a"} if run.endswith("s") else set())
        if not (parts & bp or run in bp or base.replace("-", "") == run or fem & bp): continue
        t = open(f, encoding="utf-8", errors="replace").read()
        if "indekso de kunhavata familia nomo" in t[:400]: out.append((n, 0, 0, "index")); continue
        k = len(re.findall(r"^- (?:⏸ )?\$\$\$", t, re.M))
        oth = len(re.findall(r"\*\*\((?:others|alia persono)[^)]*\)\*\*", t))
        out.append((n, k, oth, "ambiguous" if n.endswith("-ambiguous") else "profile"))
    return out


def checked(stem):
    p = os.path.join(G, "smelt", "SAMNOMULOJ-KONTROLITAJ.tsv")
    if not os.path.exists(p): return None
    return next((r for r in (l.rstrip("\n").split("\t") for l in open(p, encoding="utf-8").read().split("\n")[1:] if l.strip()) if r[0] == stem), None)


def refuse_reason(stem, text):
    """why a biography may not go out: it says «Neniuj samnomuloj» and the surname has other profiles, or its «Samnomuloj» leaves
    out a person profile of the surname (missing_namesakes, 2026-12-08), unchecked; else None"""
    if checked(stem): return None
    if NONE_LINE not in text:
        miss, _owed = missing_namesakes(stem, text)
        if not miss: return None
        return (f"{stem}: its «Samnomuloj» does not name " + ", ".join(f"{n} ({k} lines)" for n, k in miss)
                + "; add them (an S4-REPAIR row), or record a check in smelt/SAMNOMULOJ-KONTROLITAJ.tsv")
    found = [x for x in same_surname(stem) if x[3] != "index"]
    if not found: return None
    return (f"{stem}: «{NONE_LINE}» but the surname has other profiles: " + ", ".join(f"{n} ({k} lines" + (f", {o} others" if o else "") + ")" for n, k, o, _ in found)
            + "; write its «Samnomuloj» (an S4-REPAIR row), or record a check in smelt/SAMNOMULOJ-KONTROLITAJ.tsv")


SECTION = re.compile(r"(?ms)^#+ Samnomuloj[ \t]*\n(.*?)(?=^#|\Z)")
ROLES = {"ino", "s", "f", "sro", "sino", "fino", "dro", "pastro", "ambiguous"}
PARTICLES = {"d", "da", "de", "di", "do", "dos", "das", "e", "y", "van", "von", "der", "den", "le", "la", "du", "del", "st", "ste", "saint", "sainte"}


def own_words(stem):
    """The subject's own name, as words of a slug (smelt/TITOLOJ.tsv's full name, else the stem)."""
    p = os.path.join(G, "smelt", "TITOLOJ.tsv")
    name = stem
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if c and c[0] == stem and len(c) > 1: name = c[1]
    return set(_slug(name).split("-")) | set(stem.split("-"))


def _reassign_slugs():
    """The heads the harvest's REASSIGN rows make (tools/harvest-facts.py, every «("HEAD", r"…")» pair), as slugs: people
    the harvest sorted out of a surname by their qualifier (ALFRED MUDIE, S-INO A. E. MUDIE)."""
    hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harvest-facts.py")
    return {_slug(h) for h in re.findall(r'\("([^"]+)", r"', open(hp, encoding="utf-8").read())} if os.path.exists(hp) else set()


def is_person(n, hs):
    """A profile that is a person, not another surname: a person the harvest's PERSONS table splits off (its title a label in
    mixed case, not a NAME in capitals),
    a head the harvest's REASSIGN makes, or a head whose words beside the surname are initials or a role (T. R. MUDIE,
    F-INO I. W. MUDIE); a compound surname (BENOIT-LEVY, COSTA PINTO, EBNER-ESCHENBACH) is another surname."""
    f = os.path.join(P, f"{n}.md")
    with open(f, encoding="utf-8", errors="replace") as fh: first = fh.readline()
    label = re.sub(r"^# |\s*— rikoltita profilo\s*$", "", first.strip())
    if re.search(r"[a-zĉĝĥĵŝŭ]", re.sub(r"\(.*", "", label)): return True   # a PERSONS label, «Vsevolod Ivanoviĉ Lojko (the son; …)»
    global REASSIGN_SLUGS
    if REASSIGN_SLUGS is None: REASSIGN_SLUGS = _reassign_slugs()
    if n in REASSIGN_SLUGS: return True
    rest = [w for w in n.split("-") if w not in hs]
    if rest and all(w in PARTICLES for w in rest): return True    # the surname itself with a particle: sorted below as a fold owed
    return bool(rest) and all((len(w) <= 2 and w not in PARTICLES) or w in ROLES for w in rest)


REASSIGN_SLUGS = None


def missing_namesakes(stem, text):
    """THE PARTIAL LIST (2026-12-08, build debt: the smelt runbook's batch 7 (l), «NOT YET GATED»: a biography that lists some
    namesakes but misses a profile): ([profiles of the surname its «Samnomuloj» section does not name], [profiles that are the
    subject's own name under another head: a fold owed, not a namesake]). A profile is named when its slug stands in the
    section's text slugified, or the first word of its slug of three letters or more that is not the surname (the forename) does; an
    «-ambiguous» profile (the surname's unsorted lines) is named by the section itself; an index profile is no person."""
    m = SECTION.search(text)
    if not m or NONE_LINE in m.group(1): return [], []
    import unicodedata   # the section's text slugged whole (_slug cuts a head at its first bracket: «A. Postnikov (Aleksandr)»)
    st = "".join(c for c in unicodedata.normalize("NFD", m.group(1).upper()) if unicodedata.category(c) != "Mn")
    sec = "-" + re.sub(r"[^a-z0-9]+", "-", st.lower()).strip("-") + "-"; toks = set(sec.split("-"))
    own = own_words(stem); hs = set(_slug(head(stem) or "").split("-"))
    miss, owed = [], []
    for n, k, o, kind in same_surname(stem):
        if kind in ("index", "ambiguous"): continue
        if not is_person(n, hs): continue
        words = [w for w in n.split("-") if len(w) >= 3 and w not in ROLES and w not in hs]
        if f"-{n}-" in sec: continue
        if words and words[0] in toks: continue   # the forename is enough («lia filo Vsevolod», no patronymic)
        if not words or all(w in own for w in words): owed.append((n, k)); continue   # his own name, or it with a particle
        miss.append((n, k))
    return miss, owed


if __name__ == "__main__":
    if sys.argv[1:2] == ["--partial"]:
        for f in sorted(glob.glob(os.path.join(G, "smelt", "*", "S4-LABELLED-2026-11-16s.md"))):
            s = os.path.basename(os.path.dirname(f))
            miss, owed = missing_namesakes(s, open(f, encoding="utf-8").read())
            if miss or owed:
                print(f"{s:22} {'checked ' if checked(s) else ''}missing: " + ", ".join(f"{n} ({k})" for n, k in miss)
                      + (f" | to look at, the surname itself under another head (a fold owed, or another bearer the section does not "
                         f"name): " + ", ".join(f"{n} ({k})" for n, k in owed) if owed else ""))
        sys.exit()
    import sys
    for s in sys.argv[1:] or sorted({os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(G, "smelt", "*", "S4-LABELLED-*.md"))}):
        print(f"{s:22} {head(s)!s:24} " + "; ".join(f"{n}({kind if kind == 'index' else k}{', others ' + str(o) if o else ''})" for n, k, o, kind in same_surname(s)))
