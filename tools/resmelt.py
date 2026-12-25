#!/usr/bin/env python3
"""resmelt.py — a resmelt that keeps what has not changed (Fable's mechanism 1 and 3, geniza/ocr/method/RESMELT-EFFICIENCY-FABLE-
2026-11-16.md; the editor 2026-11-17 17:4x). It reads the ledger an earlier smelt left
(tools/smelt-ledger.py: LINE-KEYS, EPISODES, SENTENCES of OLD) against the profile as frozen for the new smelt.

    python3 tools/resmelt.py sort OLD NEW [STEM …]       the three-way sort, one file a person, and the kept share
    python3 tools/resmelt.py s3 OLD NEW STEM …           the kept episodes and the S3 brief -resmelt
    python3 tools/resmelt.py s3-join OLD NEW STEM …      the reader's delta return with the kept episodes: S3-RETURN-NEW.md
    python3 tools/resmelt.py s4 OLD NEW STEM …           the kept sentences, the writers' inputs cut, the S4 brief(s) -resmelt
    python3 tools/resmelt.py s4-splice OLD NEW STEM …    each writer's delta with its ⟦K-S‹n›⟧ marks set in, and the check
    python3 tools/resmelt.py side OLD NEW [STEM …]       the side readers whose input has not changed (mechanism 3)

s4 and s4-splice (rebuilt 2026-11-17 to Fable's design, after the first build had the writers read everything and copy the kept
sentences back, which saved nothing; the editor): the writer reads only what the changes touch (the kept
episodes no sentence to rewrite cites, and the lines only kept sentences cite, are cut from its inputs) and writes only the new
and rewritten sentences; where a kept sentence stands it writes its mark, ⟦K-S12⟧, and the tool sets the sentence in word for
word, so the identity holds by construction; the check lists every kept sentence placed, left out with the writer's reason
(«⟦K-S12⟧ forlasita — …»), or MISSING. Kept by the sentence: a whole-paragraph rule kept 5% of Beauchemin's text, this 38%.

sort: for each person with a ledger of OLD and smelt/<stem>/PROFILE-FROZEN-<NEW>.md, writes smelt/<stem>/RESMELT-SORT-<OLD>-<NEW>.tsv
(create-only), one row a thing:
  line      an OLD line: UNCHANGED (its key is a NEW line's), REWORDED (not, but a NEW line has its place key: the same head, date,
            kind and object at the same item and page) or GONE; with the NEW L it went to;
  newline   a NEW line: OLD (as above), REWORDING (of a GONE-or-REWORDED old line, by place) or NEW; and the OLD episodes it JOINS
            (a NEW or REWORDING line of an episode line's kind and object at a compatible year, tools/fact-groups.py's rule as
            resmelt-count.py approximates it: same kind, same object, the same year or one either side, or either undated);
  episode   an OLD episode: KEPT (every line it cites UNCHANGED and no new line joins it) or TOUCHED, with why;
  sentence  an OLD biography sentence: KEPT (every line it cites UNCHANGED, and every episode those lines sit in KEPT; a sentence
            a repair touched counts the lines the repair cites too, in the ledger's own L column) or TOUCHED, with why.
Then one summary row: the NEW lines in KEPT episodes over all NEW lines (the kept share), and the verdict: REUSE at a fifth or
more, else FRESH (Fable's threshold; the count of 2026-11-16 found all four big profiles under it).
side: for each person, the works reader's input (WORKS-LIST-<tag>.tsv) and the namesakes reader's (SAMNOMULOJ-<tag>.md), OLD
against NEW with the tag and the header line set aside: SAME (the old return may stand for the new, by `side --apply`) or CHANGED.
--apply copies, for each SAME, the OLD return to the NEW name with a first line saying so (create-only).
Ezri, 2026-11-17."""
import argparse, csv, glob, importlib.util, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
def _load(name, file):
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", file)); m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m); return m
RC = _load("resmelt_count", "resmelt-count.py")
LG = _load("smelt_ledger", "smelt-ledger.py")
sys.path.insert(0, os.path.join(ROOT, "tools")); import smelt_inputs as SI
csv.field_size_limit(10 ** 9)
AGAIN = False

def rows(p): return list(csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
def Ls(s): return [int(x) for x in re.findall(r"L(\d+)", s or "")]
def epnum(e): return int(e[1:]) if e[1:].isdigit() else 0

def sort_one(old, new, stem):
    d = os.path.join(G, "smelt", stem)
    lk, ep, se = (os.path.join(d, f"{k}-{old}.tsv") for k in ("LINE-KEYS", "EPISODES", "SENTENCES"))
    fz = os.path.join(d, f"PROFILE-FROZEN-{new}.md")
    if not all(map(os.path.exists, (lk, ep, se))): return None, f"{stem}: no ledger of {old} (tools/smelt-ledger.py {old} {stem})"
    if not os.path.exists(fz): return None, f"{stem}: no PROFILE-FROZEN-{new}.md"
    out = os.path.join(d, f"RESMELT-SORT-{old}-{new}.tsv")
    if os.path.exists(out) and not AGAIN: return None, f"{stem}: refusing, exists: {os.path.basename(out)}"
    oldL = {int(r["L"]): r for r in rows(lk)}
    nlines = {i + 1: l for i, l in enumerate(open(fz, encoding="utf-8").read().split("\n")) if l.startswith("- $$$")}
    nkey = {n: LG.keys_of(l) for n, l in nlines.items()}
    by_key, by_place = {}, {}
    for n, (k, p, _) in nkey.items():
        by_key.setdefault(k, []).append(n)
        if p: by_place.setdefault(p, []).append(n)
    ostat, oto = {}, {}
    for L, r in oldL.items():
        if r["key"] in by_key: ostat[L], oto[L] = "UNCHANGED", by_key[r["key"]]
        elif r["place_key"] and r["place_key"] in by_place: ostat[L], oto[L] = "REWORDED", by_place[r["place_key"]]
        else: ostat[L], oto[L] = "GONE", []
    old_keys = {r["key"] for r in oldL.values()}
    old_places = {r["place_key"] for L, r in oldL.items() if r["place_key"] and ostat[L] != "UNCHANGED"}
    nstat = {n: "OLD" if k in old_keys else "REWORDING" if p and p in old_places else "NEW" for n, (k, p, _) in nkey.items()}
    eps = rows(ep)
    ekeys = {e["episode"]: [k for k in (RC.kind_obj_year(oldL[L]["line"]) for L in Ls(e["L"]) if L in oldL) if k] for e in eps}
    joins = {}
    for n, s in nstat.items():
        if s == "OLD": continue
        nk = RC.kind_obj_year(nlines[n])
        if not nk: continue
        for e, ks in ekeys.items():
            if any(nk[0] == k[0] and nk[1] == k[1] and RC.compatible(nk[2], k[2]) for k in ks): joins.setdefault(n, []).append(e)
    joined_by = {}
    for n, es in joins.items():
        for e in es: joined_by.setdefault(e, []).append(n)
    estat = {}
    out_rows = []
    for L in sorted(oldL):
        out_rows.append(("line", f"L{L}", ostat[L], ", ".join(f"L{x}" for x in oto[L]), oldL[L]["key"]))
    for n in sorted(nlines):
        out_rows.append(("newline", f"L{n}", nstat[n], ", ".join(sorted(joins.get(n, []), key=epnum)), nkey[n][0]))
    for e in eps:
        ls = [L for L in Ls(e["L"]) if L in oldL]
        why = [f"L{L} {ostat[L].lower()}" for L in ls if ostat[L] != "UNCHANGED"]
        why += [f"joined by new L{n} ({nstat[n].lower()})" for n in joined_by.get(e["episode"], [])]
        kn = re.search(r"kept (\d+)×", e.get("last_read") or "")
        if kn and int(kn.group(1)) >= KEEP_LIMIT:
            why.append(f"kept {kn.group(1)}× already ({e['last_read']}): re-read (the editor 2026-11-17: two keepings)")
        estat[e["episode"]] = "TOUCHED" if why else "KEPT"
        out_rows.append(("episode", e["episode"], estat[e["episode"]], "; ".join(why), e["title"]))
    line_eps = {}
    for e in eps:
        for L in Ls(e["L"]): line_eps.setdefault(L, []).append(e["episode"])
    nk_sent = 0
    for s in rows(se):
        ls = [L for L in Ls(s["L"]) if L in oldL]
        why = [f"L{L} {ostat[L].lower()}" for L in ls if ostat[L] != "UNCHANGED"]
        why += sorted({f"{e} touched" for L in ls for e in line_eps.get(L, []) if estat.get(e) == "TOUCHED"})
        st = "TOUCHED" if why else "KEPT"; nk_sent += st == "KEPT"
        out_rows.append(("sentence", f"{s['section']} {s['paragraph']}.{s['sentence']}", st, "; ".join(why), s["text"][:200]))
    kept_lines = {x for e in eps if estat[e["episode"]] == "KEPT" for L in Ls(e["L"]) if L in oldL for x in oto[L]}
    share = len(kept_lines) / max(1, len(nlines))
    verdict = "REUSE" if share >= 0.2 else "FRESH"
    summ = dict(stem=stem, old_lines=len(oldL), new_lines=len(nlines), unchanged=sum(v == "UNCHANGED" for v in ostat.values()),
                reworded=sum(v == "REWORDED" for v in ostat.values()), gone=sum(v == "GONE" for v in ostat.values()),
                new=sum(v == "NEW" for v in nstat.values()), episodes=len(eps), kept=sum(v == "KEPT" for v in estat.values()),
                sentences_kept=nk_sent, kept_share=round(share, 3), verdict=verdict)
    out_rows.append(("summary", stem, verdict, " ".join(f"{k}={v}" for k, v in summ.items()), ""))
    with open(out, "w" if AGAIN else "x", encoding="utf-8") as fh:
        fh.write("what\tid\tstate\twhy_or_where\tkey_or_text\n")
        for r in out_rows: fh.write("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in r) + "\n")
    return summ, None

def side_one(old, new, stem, apply):
    d = os.path.join(G, "smelt", stem); res = []
    for inp, ret in (("WORKS-LIST-{t}.tsv", "WORKS-RETURN-{t}.md"), ("SAMNOMULOJ-{t}.md", "S4-SAMNOMULOJ-{t}.md")):
        a, b = os.path.join(d, inp.format(t=old)), os.path.join(d, inp.format(t=new))
        if not (os.path.exists(a) and os.path.exists(b)): res.append(f"{inp.format(t='‹tag›')}: missing"); continue
        norm = lambda p: [l for l in open(p, encoding="utf-8").read().replace(old, "‹tag›").replace(new, "‹tag›").split("\n")[1:]]
        same = norm(a) == norm(b)
        r_old, r_new = os.path.join(d, ret.format(t=old)), os.path.join(d, ret.format(t=new))
        note = "SAME" if same else "CHANGED"
        if same and apply:
            if not os.path.exists(r_old): note += f", no old return {os.path.basename(r_old)}"
            elif os.path.exists(r_new): note += f", refusing: {os.path.basename(r_new)} exists"
            else:
                body = open(r_old, encoding="utf-8").read()
                with open(r_new, "x", encoding="utf-8") as fh:
                    fh.write(f"`[tools/resmelt.py side --apply: the input of this reader is the same as at {old} (with the tag set aside), "
                             f"so the return of {old} stands for {new}, copied whole from {os.path.basename(r_old)}; no reader ran.]`\n\n" + body)
                note += f", copied to {os.path.basename(r_new)}"
        res.append(f"{inp.format(t='‹tag›')}: {note}")
    return f"{stem}: " + "; ".join(res)

KEEP_LIMIT = 2   # an episode may be kept through two resmelts, then is read fresh (the editor 2026-11-17 18:2x,
                 # the editor agreed on condition that a full resmelt from scratch is done before final publication)
KEPT_BASE = 7000   # a kept episode's new number: E7001 … (the readers' own run from E1, the parts' from E(100k+1), general E901, E8001 since 2026-12-03)

def sort_rows(old, new, stem):
    p = os.path.join(G, "smelt", stem, f"RESMELT-SORT-{old}-{new}.tsv")
    if not os.path.exists(p): sys.exit(f"{stem}: no {os.path.basename(p)}: run `resmelt.py sort {old} {new} {stem}` first")
    return rows(p)

def lmap(old, new, stem):
    """OLD L → NEW L, for the lines UNCHANGED (the first NEW line with the same key)."""
    return {int(r["id"][1:]): int(Ls(r["why_or_where"])[0]) for r in sort_rows(old, new, stem)
            if r["what"] == "line" and r["state"] == "UNCHANGED" and Ls(r["why_or_where"])}

def remap(text, m):
    """Every «L‹n›» of an old text to the new number; a line not UNCHANGED has none, so a text citing it is never kept."""
    return re.sub(r"\bL(\d+)\b", lambda x: f"L{m[int(x.group(1))]}" if int(x.group(1)) in m else x.group(0), text)

def remap_touched(text, m2, gone):
    """A sentence to rewrite: each «L‹n›» to its new number (unchanged or reworded), a line gone as «L‹n›: forigita»."""
    def f(x):
        n = int(x.group(1))
        return f"L{m2[n]}" if n in m2 else (f"⟨malnova L{n}: forigita⟩" if n in gone else x.group(0))
    return re.sub(r"\bL(\d+)\b", f, text)

def kept_episodes(old, new, stem):
    """[(new id, old id, the old episode line with its items out and its L in the new numbers, the new L set)]"""
    d = os.path.join(G, "smelt", stem); m = lmap(old, new, stem)
    kept = [r["id"] for r in sort_rows(old, new, stem) if r["what"] == "episode" and r["state"] == "KEPT"]
    src = {}
    for l in open(os.path.join(d, f"S3-RETURN-{old}.md"), encoding="utf-8"):
        mm = re.match(r"\s*(?:- )?\**(E\d+)\**:\s*", l)
        if mm and mm.group(1) not in src: src[mm.group(1)] = l[mm.end():].rstrip("\n")
    eprow = {r["episode"]: r for r in rows(os.path.join(d, f"EPISODES-{old}.tsv"))}
    out = []
    for k, e in enumerate(sorted(kept, key=epnum), 1):
        f = src[e].split(" · ")
        if len(f) > 2 and re.fullmatch(r"[\s,GSRUN\d]+", f[2]): f[2] = "konservita"
        body = " · ".join(f)
        body = re.sub(r"\(\s*(?:[GSRUN]\d+,\s*)+(L\d)", r"(\1", body)              # «(U9, L23)» → «(L23)»
        body = re.sub(r"\b[GSRUN]\d+\b(?:,\s*)?", "", body)
        nl = sorted({m[L] for L in Ls(eprow[e]["L"]) if L in m})
        out.append((f"E{KEPT_BASE + k}", e, remap(body, m) + f" · (L: {ls_join(nl)})", set(nl)))
    return out

def ls_join(ns): return ", ".join(f"L{n}" for n in sorted(ns))

def fileset(d, base):
    """The files a brief names for one input: its reader's parts «-read-‹i›» where they exist, else the file."""
    parts = sorted(glob.glob(os.path.join(d, base[:-3] + "-read-*.md")), key=lambda p: int(re.search(r"-read-(\d+)\.md$", p).group(1)))
    return parts or [os.path.join(d, base)]

S3_NOTE = """## Resmelto: la epizodoj konservitaj el {old}

`[tools/resmelt.py s3: ĉi tiu estas resmelto. La epizodoj de la dosiero {kept} venas el la smelto {old}: ĉiu linio, kiun ili citas, staras senŝanĝe en la nova profilo (kun la nova L-numero), kaj neniu nova linio aliĝas al iliaj grupoj (la regulo de fact-groups.py).]`

- **Ne reverku la konservitajn epizodojn** (E{first}–E{last}), kaj ne metu iliajn liniojn en novajn epizodojn. La eroj de la kronologio kaj de via enigo markitaj «[konservita: E…]» jam estas en ili.
- Citu ilin, kie ili estas cirkonstanco de nova epizodo, per ilia E-numero.
- **Se nova linio tamen ŝanĝas la sencon de konservita epizodo** (refuto sub alia speco, nova dato, alia persono), skribu ĝin de nove en sekcio 1 kun **la sama E-numero** (E70…), kaj en sekcio 5 «flago: E70… — kial». Via versio tiam anstataŭas la konservitan.
- Viaj propraj epizodoj komenciĝas ĉe E1, kiel kutime.
"""

def s3_one(old, new, stem):
    d = os.path.join(G, "smelt", stem)
    kept = kept_episodes(old, new, stem)
    if not kept: return f"{stem}: no kept episode: smelt fresh"
    kept_L = {}
    for nid, oid, _, nl in kept:
        for L in nl: kept_L[L] = nid
    kp = os.path.join(d, f"S3-KEPT-{new}.md")
    outs = [kp]
    # NOTHING CHANGED, NO S3 READER (2026-11-17, with the S4 rule): every old episode kept and no new or reworded line: the tool
    # writes the reader's delta itself, empty, and s3-join gives the return its kept episodes
    srt = sort_rows(old, new, stem)
    if all(r["state"] == "KEPT" for r in srt if r["what"] == "episode") and not any(
            r["what"] == "newline" and r["state"] in ("NEW", "REWORDING") for r in srt):
        dp = os.path.join(d, f"S3-RETURN-{new}-delta.md")
        for p in (kp, dp):
            if os.path.exists(p): return f"{stem}: refusing, exists: {os.path.basename(p)}"
        with open(kp, "x", encoding="utf-8") as fh:
            fh.write(f"# La konservitaj epizodoj de {stem} ({old} → {new})\n\n## 1. La epizodoj\n\n"
                     + "".join(f"{nid}: {body} · konservita el {old} {oid}\n\n" for nid, oid, body, _ in kept))
        with open(dp, "x", encoding="utf-8") as fh:
            fh.write(f"`[tools/resmelt.py s3: nothing changed since {old} (every episode kept, no new or reworded line), so no reader.]`\n\n"
                     "## 1. La epizodoj\n\n## 2. La grupoj\n\n(neniu ŝanĝo)\n\n## 3. La kandidatoj kaj la nomumoj\n\n(neniu ŝanĝo)\n\n"
                     "## 4. La linioj en neniu grupo\n\n(neniu ŝanĝo)\n\n## 5. La difektoj de la linioj\n\n(neniu ŝanĝo)\n\nFino: 0 epizodoj, 0 grupoj.\n")
        return f"{stem}: NO S3 READER (nothing changed; {len(kept)} episodes kept); then `resmelt.py s3-join {old} {new} {stem}`"
    briefs = sorted(glob.glob(os.path.join(d, f"S3-BRIEF-{new}-reader*.md")))
    briefs = [b for b in briefs if not b.endswith("-resmelt.md") and "-read-" not in b]
    if not briefs: return f"{stem}: no S3-BRIEF-{new}-reader*.md: run smelt-compress.py {stem} {new} --skip-unkinded --brief first"
    for p in outs + [b[:-3] + "-resmelt.md" for b in briefs]:
        if os.path.exists(p): return f"{stem}: refusing, exists: {os.path.basename(p)}"
    with open(kp, "x", encoding="utf-8") as fh:
        fh.write(f"# La konservitaj epizodoj de {stem} ({old} → {new})\n\n`[tools/resmelt.py s3: in short form (number, title, date, lines; the return gets them in full), {len(kept)} episodes of {old} that no "
                 f"change touches (RESMELT-SORT-{old}-{new}.tsv), their L in the numbers of PROFILE-FROZEN-{new}.md, the tool's items out "
                 f"(they are renumbered at each smelt). Read only.]`\n\n## 1. La epizodoj\n\n")
        # in short form for the reader (2026-11-17: what a reader reads the first time is what counts): number, title, date, lines;
        # s3-join adds each kept episode to the return in full
        for nid, oid, body, nl in kept:
            f_ = body.split(" · ")
            fh.write(f"{nid}: {f_[0]} · {f_[1] if len(f_) > 1 else ''} · (L: {ls_join(nl)}) · konservita el {old} {oid}\n\n")
    def mark(path):
        """Copy of an input with each item whose lines are all in kept episodes marked; returns the new file's name."""
        t = open(path, encoding="utf-8").read().split("\n"); n = 0
        for i, l in enumerate(t):
            mm = re.match(r"(- (?:→ )?\*\*[GSRUN]\d+\*\*)", l)
            if not mm: continue
            ls = RC.ids_and_ls(l[mm.end():])[1]
            if ls and ls <= set(kept_L):
                t[i] = "- [konservita: " + ", ".join(sorted({kept_L[L] for L in ls})) + "] " + l[2:]; n += 1
        q = path[:-3] + "-resmelt.md"
        with open(q, "x", encoding="utf-8") as fh: fh.write("\n".join(t))
        return q, n
    done = []
    for base in (f"S3-COMPRESSED-{new}.md", f"S3-INPUT-{new}-reader.md"):
        if not os.path.exists(os.path.join(d, base)): continue
        q = os.path.join(d, base[:-3] + "-resmelt.md")
        if os.path.exists(q): return f"{stem}: refusing, exists: {os.path.basename(q)}"
        q, n = mark(os.path.join(d, base)); done.append((base, q, n))
    for b in briefs:
        t = open(b, encoding="utf-8").read()
        for base, q, n in done:
            old_set = SI.paths(fileset(d, base))
            new_set = SI.paths(SI.for_reader(q))
            if old_set in t: t = t.replace(old_set, new_set)
            elif os.path.join(d, base) in t: t = t.replace(os.path.join(d, base), new_set)
        t = t.replace(f"S3-RETURN-{new}.piece-", f"S3-RETURN-{new}-delta.piece-").replace(f"S3-RETURN-{new}.md", f"S3-RETURN-{new}-delta.md")
        note = S3_NOTE.format(old=old, kept=os.path.join(d, f"S3-KEPT-{new}.md"), first=KEPT_BASE + 1, last=KEPT_BASE + len(kept))
        cut = t.find("\n## Kiel skribi la raporton")
        t = (t[:cut] + "\n\n" + note + t[cut:]) if cut > 0 else (t + "\n\n" + note)
        with open(b[:-3] + "-resmelt.md", "x", encoding="utf-8") as fh: fh.write(t)
    return (f"{stem}: {len(kept)} episodes kept (S3-KEPT-{new}.md, {len(kept_L)} lines); items marked: "
            + ", ".join(f"{os.path.basename(q)} {n}" for _, q, n in done) + f"; briefs: " + ", ".join(os.path.basename(b[:-3] + "-resmelt.md") for b in briefs)
            + f". Launch on the -resmelt brief; file the pieces with smelt_pieces.py join …/S3-RETURN-{new}-delta.md; then `resmelt.py s3-join {old} {new} {stem}`")

def s3_join(old, new, stem, delta=None):
    d = os.path.join(G, "smelt", stem)
    dp = delta or os.path.join(d, f"S3-RETURN-{new}-delta.md"); out = os.path.join(d, f"S3-RETURN-{new}.md")
    if not delta and not os.path.exists(dp) and os.path.exists(out) and "konservita el" not in open(out, encoding="utf-8").read():
        # the parts route: smelt-compress.py --s3-join has written the parts' return under the final name; it becomes the delta
        os.rename(out, dp); print(f"{stem}: {os.path.basename(out)} (the parts joined, no kept episode) renamed {os.path.basename(dp)}")
    if not os.path.exists(dp): return f"{stem}: no {os.path.basename(dp)}"
    if os.path.exists(out) and not delta: return f"{stem}: refusing, exists: {os.path.basename(out)}"
    t = open(dp, encoding="utf-8").read()
    have = set(re.findall(r"(?m)^\s*(?:- )?\**(E\d+)\**:", t))
    kept = kept_episodes(old, new, stem)
    flags = re.findall(r"flago:\s*(E7\d{3})", t)
    add = [(nid, oid, body) for nid, oid, body, _ in kept if nid not in have]
    cut = t.find("\n## 2. ")
    block = (f"\n`[tools/resmelt.py s3-join: {len(add)} episodes kept from {old} (S3-KEPT-{new}.md); "
             f"{len(kept) - len(add)} rewritten by the reader under their own number{(' (flagged: ' + ', '.join(sorted(set(flags))) + ')') if flags else ''}.]`\n\n"
             + "".join(f"{nid}: {body} · konservita el {old} {oid}\n\n" for nid, oid, body in add))
    t = (t[:cut] + "\n" + block + t[cut:]) if cut > 0 else (t + "\n" + block)
    if delta: out = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"{stem}-S3-RETURN-{new}-joined-test.md")
    with open(out, "w" if delta else "x", encoding="utf-8") as fh: fh.write(t)
    return f"{stem}: {out}: {len(add)} kept episodes joined, {len(kept) - len(add)} rewritten by the reader; flags: {', '.join(sorted(set(flags))) or 'none'}"

S4_NOTE = """## Resmelto: vi verkas nur la ŝanĝitan

`[tools/resmelt.py s4: ĉi tiu estas resmelto. La dosiero {kept} donas la biografion de la smelto {old}, kiel publikigita (post la ripara pasaĵo), frazon post frazo, numeritaj, en siaj malnovaj paragrafoj. Frazo ⟦K-S‹n›⟧ citas nur liniojn senŝanĝajn en la nova profilo (jam kun la novaj L-numeroj) kaj nur epizodojn konservitajn: ĝi staras. Frazo ⟦R-S‹n›⟧ estas reverkenda, kun la kialo. Viaj epizodoj kaj linioj estas nur tiuj, kiujn la ŝanĝoj tuŝas: la cetero estas en la frazoj ⟦K⟧.]`

- **Ĉe ĉiu frazo ⟦K⟧ vi vidas nur ĝian komencon kaj ĝiajn liniojn**: la ilo enmetas la tutan frazon ĉe ĝia marko; ne diru denove per viaj vortoj tion, kion ĝi diras.
- **Ne reskribu frazon ⟦K⟧.** Kie ĝi staru en via teksto, skribu nur ĝian markon, ekz. `⟦K-S12⟧`, en la paragrafo, kie ĝi apartenas, inter viaj propraj frazoj; ilo metas tie ĝian tekston vorte. Vi povas ŝanĝi ilian ordon kaj ilian paragrafon.
- **Reverku la frazojn ⟦R⟧** el la epizodoj kaj linioj, kiujn vi ricevis, kaj aldonu la novajn epizodojn, kie ili apartenas.
- Se frazo ⟦K⟧ ne plu povas stari (nova linio kontraŭdiras ĝin), ne metu ĝian markon, kaj diru en la parto (4) de via raporto: «⟦K-S‹n›⟧ forlasita — kial».
- La titoloj de la sekcioj, la resumo de la periodo kaj ĉiuj sekcioj post la biografio estas verkendaj kiel kutime.
"""

AFTER_BIO = {"Nomoj", "Samnomuloj", "Kie troviĝas la fontoj", "La malfermitaj konfliktoj", "Notoj pri malgravaj malkongruoj",
             "Juĝoj ne uzitaj", "Proponoj por la registro", "Verkoj laŭ la fontoj"}

def kept_sentences(old, new, stem):
    """[(section, paragraph, the sentence with its L in the new numbers, KEPT?, why)] for the old biography's own sections."""
    d = os.path.join(G, "smelt", stem); m = lmap(old, new, stem)
    sr = sort_rows(old, new, stem)
    m2 = {**m, **{int(r["id"][1:]): int(Ls(r["why_or_where"])[0]) for r in sr if r["what"] == "line" and r["state"] == "REWORDED" and Ls(r["why_or_where"])}}
    gone = {int(r["id"][1:]) for r in sr if r["what"] == "line" and r["state"] == "GONE"}
    st = {r["id"]: (r["state"], r["why_or_where"]) for r in sr if r["what"] == "sentence"}
    out = []
    for s in rows(os.path.join(d, f"SENTENCES-{old}.tsv")):
        # the biography's own sections only: in the return's part 1, not the abstract, not the sections after the biography
        # (whatever their heading level or numbering: «### 3. *La Lumo* …» on the periods route, «#### …» at 2026-11-09s)
        sec = re.sub(r"^\d+\.\s*", "", s["section"])
        if not (s.get("part") or "").startswith("1. ") or sec in ("Resumo", "La biografio", "La resumo kaj la biografio") or sec in AFTER_BIO:
            continue
        state, why = st.get(f"{s['section']} {s['paragraph']}.{s['sentence']}", ("TOUCHED", "not sorted"))
        if not Ls(s["L"]) and state == "KEPT": state, why = "TOUCHED", "cites no line"
        # A SENTENCE TO REWRITE IN THE NEW NUMBERS (S5 of 2026-12-14s b1, Emeric's and Mac Kenzie's writers: «the ⟦R⟧ sentences cite
        # partly the old L numbers»): a reworded line takes its new number too, and a line gone is marked so, never left as an old
        # number that names another line in the new profile
        out.append((s["section"], int(s["paragraph"]), remap(s["text"], m) if state == "KEPT" else remap_touched(s["text"], m2, gone), state == "KEPT", why))
    return out

def paragraphs(old, new, stem):
    """The old biography's sentences, numbered S1 … in order, each with its old paragraph for context: [(Sn, section, text,
    KEPT?, why, the L it cites, the paragraph's number)]. Kept by the sentence, not the paragraph: on Beauchemin's
    2026-11-09s text a whole-paragraph rule kept 6 of 102 paragraphs (5% of the text), the sentence rule 97 of 296 (38%)."""
    # A SENTENCE CITING NO LINE JOINS ITS NEIGHBOUR (S5 of 2026-12-14s b1, Emeric's writer: ⟦K-S23⟧, ⟦K-S35⟧ «missing in S4-KEPT»,
    # ⟦R-S24⟧ «given only as a fragment»): the ledger cut «… Voluntary Boarder no. | 303* …» at the abbreviation, and a bracketed
    # translation «[Mi timas …]» cites nothing; such a unit reached no writer, since a part takes sentences by their lines. Now a
    # unit with no line joins, within its paragraph, the one before it (a bracket or a lower-case start) or else the one after
    units = [list(u) for u in kept_sentences(old, new, stem)]
    i = 0
    while i < len(units):
        sec, par, text, k, why = units[i]
        if not Ls(text):
            prev_ok = i > 0 and units[i - 1][:2] == [sec, par]
            next_ok = i + 1 < len(units) and units[i + 1][:2] == [sec, par]
            back = prev_ok and (re.match(r"\s*[\[(a-zĉĝĥĵŝŭ0-9]", text) or not next_ok)
            if back:
                u = units[i - 1]; u[2] = u[2] + " " + text; u[3] = u[3] and k; units.pop(i); continue
            if next_ok:
                u = units[i + 1]; u[2] = text + " " + u[2]; u[3] = u[3] and k; units.pop(i); continue
        if i > 0 and units[i - 1][:2] == [sec, par] and re.match(r"\s*[a-zĉĝĥĵŝŭ0-9]", text) and not re.search(r"[.!?»)\]]\s*(?:\[L[^\]]*\])?\s*$", units[i - 1][2]):
            u = units[i - 1]; u[2] = u[2] + " " + text; u[3] = u[3] and k; units.pop(i); continue     # a cut mid-sentence (… no. | 303* …)
        i += 1
    res, last, pn = [], None, 0
    for i, (sec, par, text, k, why) in enumerate(units, 1):
        if (sec, par) != last: pn += 1; last = (sec, par)
        res.append((f"S{i}", sec, text, k, why, set(Ls(text)), pn))
    return res

def short(text, n=12):
    """A kept sentence in short form for the writer (2026-11-17, the editor: what a reader reads the first
    time is what the quota counts): its first words and the lines it cites; the tool sets the whole sentence in at its mark."""
    w = re.sub(r"\s*\[L[^\]]*\]", "", text).split()
    return " ".join(w[:n]) + (" …" if len(w) > n else "") + (f" [{ls_join(set(Ls(text)))}]" if Ls(text) else "")

def part_lines(path):
    return {int(x) for x in re.findall(r"(?m)^L(\d+):", open(path, encoding="utf-8").read())}

def s4_one(old, new, stem):
    """After the S4 prep (one writer, or `smelt-periods.py --s4`): for each writer's brief, the old paragraphs of its part
    (by the lines they cite), sentence by sentence, its episodes and lines without what only kept sentences need, and the brief -resmelt."""
    d = os.path.join(G, "smelt", stem)
    briefs = [b for b in sorted(glob.glob(os.path.join(d, f"S4-BRIEF-{new}*.md")))
              if re.search(rf"S4-BRIEF-{re.escape(new)}(-p(?:\d+|g))?\.md$", b)]
    if not briefs: return f"{stem}: no S4-BRIEF-{new}[-p‹k›].md: run the S4 prep first"
    paras = paragraphs(old, new, stem)
    if not any(p[3] for p in paras): return f"{stem}: no kept sentence: write fresh"
    kept_eps = {nid: nl for nid, _, _, nl in kept_episodes(old, new, stem)}
    res, assigned = [], set()
    changed_L = {int(r["id"][1:]) for r in sort_rows(old, new, stem) if r["what"] == "newline" and r["state"] in ("NEW", "REWORDING")}
    all_part_L = set()
    for b in briefs:
        s_ = re.search(rf"S4-BRIEF-{re.escape(new)}(-p(?:\d+|g))?\.md$", b).group(1) or ""
        q_ = os.path.join(d, f"S4-LINES-{new}{s_}.md")
        if os.path.exists(q_): all_part_L |= part_lines(q_)
    for b in briefs:
        suf = re.search(rf"S4-BRIEF-{re.escape(new)}(-p(?:\d+|g))?\.md$", b).group(1) or ""
        kp = os.path.join(d, f"S4-KEPT-{new}{suf}.md"); rb = b[:-3] + "-resmelt.md"
        lp = os.path.join(d, f"S4-LINES-{new}{suf}.md"); ep = os.path.join(d, f"S3-RETURN-{new}{suf}.md")
        lp2, ep2 = lp[:-3] + "-resmelt.md", ep[:-3] + "-resmelt.md"
        for p in (kp, rb, lp2, ep2):
            if os.path.exists(p): return f"{stem}: refusing, exists: {os.path.basename(p)}"
        mine = part_lines(lp) if os.path.exists(lp) else set()
        # a sentence goes to the part that holds most of its lines (each once: the first such part)
        # a kept sentence whose lines reach no writer (lines no new episode cites, as on the fresh route: Beauchemin's
        # «Li faris solidajn klasikajn studojn …» [L19]) goes by its old section's first year to the part whose period holds it
        sp = re.search(r"period (\d{4})[–-](\d{4})", open(ep, encoding="utf-8").read(2000)) if os.path.exists(ep) else None
        def by_year(p):
            y = re.search(r"\((\d{4})", p[1])
            return bool(sp and y and int(sp.group(1)) <= int(y.group(1)) <= int(sp.group(2)))
        sel = [p for p in paras if p[0] not in assigned and p[5] and
               ((by_year(p) if (sp and re.search(r"\((\d{4})", p[1])) else len(p[5] & mine) * 2 >= len(p[5]))
                or (not sp and len(p[5] & mine) * 2 >= len(p[5])))]   # a dated section by its year first (the trial: p1 got sentences of 1906–2026)
        # a unit citing no line still (a paragraph of one such sentence) goes with the sentence before it, or to the only writer
        ids = {p[0] for p in sel}
        for j, p in enumerate(paras):
            if not p[5] and p[0] not in assigned and p[0] not in ids and (len(briefs) == 1 or (j > 0 and paras[j - 1][0] in ids)):
                sel.append(p); ids.add(p[0])
        sel.sort(key=lambda p: int(p[0][1:]))
        assigned |= {p[0] for p in sel}
        touched_L = set().union(*[p[5] for p in sel if not p[3]]) if any(not p[3] for p in sel) else set()
        kept_L = set().union(*[p[5] for p in sel if p[3]]) if any(p[3] for p in sel) else set()
        # the episodes this writer no longer needs: kept ones none of whose lines a paragraph to rewrite cites
        drop_eps = {e for e, nl in kept_eps.items() if not (nl & touched_L) and nl & mine}
        drop_L = {L for e in drop_eps for L in kept_eps[e]} | (kept_L - touched_L)
        drop_L -= {L for e, nl in kept_eps.items() if e not in drop_eps for L in nl}
        # A PERIOD WITH NOTHING CHANGED NEEDS NO WRITER (2026-11-17, the editor): every old sentence of the part
        # kept, no line of the part new or reworded, and every episode of the part one kept from OLD: the tool writes the part's
        # return itself, its old sections in order (a kept sentence by its mark, a sentence citing no line, the section's summary,
        # word for word), and s4-splice sets the kept sentences in as for a writer's
        part_eps = set(re.findall(r"(?m)^\s*(?:- )?\**(E\d+)\**:", open(ep, encoding="utf-8").read())) if os.path.exists(ep) else set()
        if sel and all(p[3] for p in sel) and not (mine & changed_L) and part_eps and all(int(e[1:]) > KEPT_BASE for e in part_eps):
            secs = list(dict.fromkeys(p[1] for p in sel))
            units = [p for p in paras if p[1] in secs]
            assigned |= {p[0] for p in units}
            dp = os.path.join(d, f"S4-RETURN-{new}{suf}-delta.md")
            if os.path.exists(dp): return f"{stem}: refusing, exists: {os.path.basename(dp)}"
            body, sec, pn = [], None, None
            for p in units:
                if p[1] != sec: body.append(f"\n### {p[1]}\n"); sec = p[1]; pn = None
                if p[6] != pn: body.append("\n"); pn = p[6]
                body.append((f"⟦K-{p[0]}⟧ " if p[3] else p[2] + " "))
            with open(dp, "x", encoding="utf-8") as fh:
                fh.write(f"`[tools/resmelt.py s4: nothing in this part changed since {old} (every sentence kept, no new or reworded line, every "
                         f"episode kept), so no writer: the part's sections as published at {old}.]`\n\n## 1. La biografio de la periodo\n"
                         + "".join(body).replace(" \n", "\n") + "\n\n## 2. Epizodoj kaj linioj ne uzitaj, kaj kial\n\n(neniu ŝanĝo)\n\n"
                         "## 3. Devioj de la grupoj aŭ epizodoj, kun kaŭzoj\n\n(neniu ŝanĝo)\n\n"
                         "## 4. Malklaraĵoj kaj difektoj de la profilo; proponoj por la registro\n\n(neniu ŝanĝo)\n\nFino.\n")
            with open(kp, "x", encoding="utf-8") as fh:   # the record of what the part kept, as for a writer's part
                fh.write(f"# {stem}, {old} → {new}{suf}: no writer, every sentence kept\n\n" + "".join(f"- ⟦K-{p[0]}⟧ {short(p[2])}\n" for p in units if p[3]))
            res.append(f"part {suf[2:] or '1'}: NO WRITER (nothing changed; {len(units)} sentences, {os.path.basename(dp)} by tool)")
            continue
        with open(kp, "x", encoding="utf-8") as fh:
            fh.write(f"# La biografio de {stem} el {old}, por la resmelto {new}{(' (parto ' + suf[2:] + ')') if suf else ''}\n\n"
                     f"`[tools/resmelt.py s4: {sum(p[3] for p in sel)} sentences ⟦K⟧ that stand (their mark only, in your text), "
                     f"{sum(not p[3] for p in sel)} ⟦R⟧ to rewrite, in their old paragraphs; the L in the numbers of PROFILE-FROZEN-{new}.md.]`\n")
            sec = pn = None
            for p in sel:
                if p[1] != sec: fh.write(f"\n### {p[1]}\n"); sec = p[1]
                if p[6] != pn: fh.write("\n"); pn = p[6]
                fh.write(f"- ⟦K-{p[0]}⟧ {short(p[2])}\n" if p[3] else f"- ⟦R-{p[0]}⟧ {p[2]}  ⟵ {p[4]}\n")
        n_l = n_e = 0
        if os.path.exists(lp):
            t = open(lp, encoding="utf-8").read().split("\n")
            keep = [l for l in t if not (re.match(r"L(\d+):", l) and int(re.match(r"L(\d+):", l).group(1)) in drop_L)]
            n_l = len(t) - len(keep)
            with open(lp2, "x", encoding="utf-8") as fh: fh.write("\n".join(keep))
        if os.path.exists(ep):
            t = open(ep, encoding="utf-8").read().split("\n")
            keep = [l for l in t if not (re.match(r"\s*(?:- )?\**(E\d+)\**:", l) and re.match(r"\s*(?:- )?\**(E\d+)\**:", l).group(1) in drop_eps)]
            n_e = len(t) - len(keep)
            with open(ep2, "x", encoding="utf-8") as fh: fh.write("\n".join(keep))
        t = open(b, encoding="utf-8").read()
        for base, q in ((os.path.basename(lp), lp2), (os.path.basename(ep), ep2)):
            if not os.path.exists(q): continue
            old_set, new_set = SI.paths(fileset(d, base)), SI.paths(SI.for_reader(q))
            if old_set in t: t = t.replace(old_set, new_set)
            elif os.path.join(d, base) in t: t = t.replace(os.path.join(d, base), new_set)
        rn = f"S4-RETURN-{new}{suf}"
        t = t.replace(f"{rn}.piece-", f"{rn}-delta.piece-").replace(f"{rn}.md", f"{rn}-delta.md")
        note = S4_NOTE.format(old=old, kept=kp)
        cut = t.find("\n## Kiel skribi la raporton")
        t = (t[:cut] + "\n\n" + note + t[cut:]) if cut > 0 else (t + "\n\n" + note)
        with open(rb, "x", encoding="utf-8") as fh: fh.write(t)
        res.append(f"{os.path.basename(rb)} ({sum(p[3] for p in sel)} K, {sum(not p[3] for p in sel)} R; {n_e} episodes and {n_l} lines out of its input)")
    left = [p[0] for p in paras if p[0] not in assigned and p[3]]
    return (f"{stem}: " + "; ".join(res) + (f"; kept sentences in no part: {', '.join(left)}" if left else "")
            + f". Launch on the -resmelt brief(s); join each writer's pieces as …/S4-RETURN-{new}[-p‹k›]-delta.md; then `resmelt.py s4-splice {old} {new} {stem}`")

def s4_splice(old, new, stem, test=None):
    """Each writer's delta return with its ⟦K-S‹n›⟧ marks replaced by the kept sentences, word for word, as the return the
    rest of S4 reads (S4-RETURN-<new>[-p‹k›].md, create-only); and the check: every kept sentence placed, or left out with
    the writer's reason, or MISSING (S4-RESMELT-CHECK-<new>.md, for the batch's S5)."""
    d = os.path.join(G, "smelt", stem)
    paras = {p[0]: p for p in paragraphs(old, new, stem)}
    deltas = [test] if test else sorted(glob.glob(os.path.join(d, f"S4-RETURN-{new}*-delta.md")))
    if not deltas: return f"{stem}: no S4-RETURN-{new}[-p‹k›]-delta.md"
    placed, excused, unknown, outs, twice, mine, copied = set(), set(), [], [], [], set(), []
    for dp in deltas:
        t = open(dp, encoding="utf-8").read()
        excused |= set(re.findall(r"⟦K-(S\d+)⟧ forlasita", t))
        placed |= set()
        def put(m):
            p = paras.get(m.group(1))
            if not p or not p[3]: unknown.append(m.group(1)); return m.group(0)
            if p[0] in placed: twice.append(p[0])
            placed.add(p[0]); return p[2]
        # the marks set in only in the biography, part 1 (the trial: the writer's notes in parts 3 and 4 named marks, which were
        # set in as whole sentences there); a mark followed by the writer's own copy of the sentence is flagged, not set in twice
        cut = t.find("\n## 2. "); bio, rest = (t[:cut], t[cut:]) if cut > 0 else (t, "")
        def put2(m):
            p = paras.get(m.group(1)); after = bio[m.end():m.end() + 60].strip()
            if p and p[3] and len(after) > 20 and p[2].startswith(after[:25]): copied.append(p[0]); return ""
            return put(m)
        t2 = re.sub(r"`?⟦K-(S\d+)⟧`?", put2, bio) + re.sub(r"⟦K-(S\d+)⟧ forlasita", r"«\1» forlasita", rest)
        out = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"{stem}-spliced-test.md") if test else dp.replace("-delta.md", ".md")
        if os.path.exists(out) and not test: return f"{stem}: refusing, exists: {os.path.basename(out)}"
        with open(out, "w" if test else "x", encoding="utf-8") as fh:
            fh.write(f"`[tools/resmelt.py s4-splice: {os.path.basename(dp)} with its kept sentences of {old} set in.]`\n\n" + t2)
        outs.append(os.path.basename(out))
    # judged against the kept sentences of the parts whose delta is filed (S4-KEPT-<new>[-p‹k›].md), not the whole biography
    for dp in deltas:
        kf = os.path.join(d, os.path.basename(dp).replace('S4-RETURN-', 'S4-KEPT-').replace('-delta.md', '.md'))
        if os.path.exists(kf): mine |= set(re.findall(r"⟦K-(S\d+)⟧", open(kf, encoding='utf-8').read()))
    kept = [p for p in paras.values() if p[3] and (not mine or p[0] in mine)]
    missing = [p for p in kept if p[0] not in placed and p[0] not in excused]
    ck = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"{stem}-S4-RESMELT-CHECK-test.md") if test else os.path.join(d, f"S4-RESMELT-CHECK-{new}.md")
    with open(ck, "w" if test else "x", encoding="utf-8") as fh:
        fh.write(f"# The resmelt's identity check: {stem}, {old} → {new}\n\n`[tools/resmelt.py s4-splice: {len(kept)} sentences ⟦K⟧; "
                 f"{len(placed)} set in word for word by the tool; {len(excused & {p[0] for p in kept})} left out with the writer's reason; "
                 f"{len(missing)} MISSING (no mark, no reason); set in TWICE: {', '.join(sorted(set(twice))) or 'none'}; the writer COPIED as well as marked (its copy kept, the mark dropped): {', '.join(sorted(set(copied))) or 'none'}; marks the tool did not know: {', '.join(unknown) or 'none'}.]`\n\n"
                 + "".join(f"- MISSING {p[0]} ({p[1]}): {p[2][:300]}\n" for p in missing))
    return f"{stem}: {', '.join(outs)}; {len(placed & {p[0] for p in kept})} of {len(kept)} kept sentences set in, {len(missing)} missing, {len(set(twice))} set in twice → {ck}"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["sort", "side", "s3", "s3-join", "s4", "s4-splice"])
    ap.add_argument("old"); ap.add_argument("new")
    ap.add_argument("stems", nargs="*"); ap.add_argument("--apply", action="store_true")
    ap.add_argument("--again", action="store_true", help="sort: rewrite its own RESMELT-SORT file")
    ap.add_argument("--test-file", help="s3-join / s4-splice: a return to test on, the output to $TMPDIR")
    a = ap.parse_args()
    global AGAIN; AGAIN = a.again
    if a.cmd in ("s3", "s3-join", "s4", "s4-splice"):
        if not a.stems: sys.exit("name the people")
        for s in a.stems:
            print({"s3": lambda: s3_one(a.old, a.new, s), "s3-join": lambda: s3_join(a.old, a.new, s, a.test_file),
                   "s4": lambda: s4_one(a.old, a.new, s), "s4-splice": lambda: s4_splice(a.old, a.new, s, a.test_file)}[a.cmd]())
        return
    stems = a.stems or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(G, "smelt", "*", f"EPISODES-{a.old}.tsv"))
                              if os.path.exists(os.path.join(os.path.dirname(p), f"PROFILE-FROZEN-{a.new}.md")))
    for s in stems:
        if a.cmd == "side": print(side_one(a.old, a.new, s, a.apply)); continue
        r, err = sort_one(a.old, a.new, s)
        print(err or "\t".join(f"{k}={v}" for k, v in r.items()))

if __name__ == "__main__":
    main()
