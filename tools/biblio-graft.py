#!/usr/bin/env python3
r"""biblio-graft.py — the two lists, and «Nomoj» without its damaged forms, grafted onto a release's existing biographies.

    python3 tools/biblio-graft.py TAG [--people a,b] [--anew] [--write]     (--anew: works_anew(), for joins filed since the first graft)

WHY. The editor, 2026-12-19 12:5x; 12:1x: ruled by the editor. The smelt
runbook (the bibliography about the person, CORRECTED 2026-12-09 18:5x): ruled by the editor (a full rebuild with today's tools drifts in «Referencoj», the prose and the labels). So each biography's own files
are changed in two places only, and nothing else:
  - «Verkoj laŭ la fontoj»: replaced by tools/biblio-trial.py graft() (the catalogue works first, cited in full, our sources'
    mentions under them; then the works only our sources mention), where the person has catalogue works; its references stay as
    they stand (labels in S4-LABELLED, «[Ln]» in S4-VIEW);
  - «Nomoj»: the damaged forms left out (tools/smelt-s4-view.py drop_damaged_forms());
  - the pictures, where the biography has none yet (smelt-portraits.py heading(), as the view places them).
Files: smelt/<stem>/S4-VIEW-TAG.md and S4-LABELLED-TAG.md. Without --write it reports what would change. With --write each file is
refused unless --backup names an archive of the files made first. Ezri, 2026-12-19."""
import glob, importlib.util, os, re, shutil, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "tools")
sys.path.insert(0, T)


def load(name, file):
    s = importlib.util.spec_from_file_location(name, os.path.join(T, file)); m = importlib.util.module_from_spec(s)
    sv, sys.argv = sys.argv, ["x"]; s.loader.exec_module(m); sys.argv = sv
    return m


BT = load("biblio_trial", "biblio-trial.py")
VW = load("s4view", "smelt-s4-view.py")
SP = load("smelt_portraits", "smelt-portraits.py")
G = BT.G
SEC = re.compile(r"^(#+) Verkoj laŭ la fontoj\s*$", re.M)


ORIG = {}   # --regraft ARCHIVE: the files as they were before the first graft, by path under geniza/

def original_section(stem, kind, tag):
    """the pre-graft «Verkoj laŭ la fontoj» of a file, from the --regraft archive, or None"""
    import tarfile
    if not REGRAFT: return None
    if not ORIG:
        with tarfile.open(REGRAFT[0]) as tf:
            for mb in tf.getmembers():
                if mb.isfile() and not os.path.basename(mb.name).startswith("._"):   # macOS tar's resource forks left out
                    ORIG[mb.name] = tf.extractfile(mb).read().decode("utf-8")
    o = ORIG.get(f"smelt/{stem}/{kind}-{tag}.md")
    m = SEC.search(o) if o else None
    if not m: return None
    nxt = re.compile(r"^#", re.M).search(o, m.end())
    return o[m.start():nxt.start() if nxt else len(o)]


def add_printed(stem, t):
    """THE WORKS FROM PRINTED INDEXES (2026-12-24; profiles/WORKS-INDEXES.tsv) added to a list grafted before them: each set in by its
    year, the entry of our sources that is joined to it moved under it, the head's words made to fit; nothing else touched, and no
    archive needed. A second run adds nothing. -> (new text, works added, mentions moved)"""
    m = SEC.search(t)
    if not m: return t, 0, 0
    if not BT._WORKS: BT._WORKS.extend(BT.load_works())
    nxt = re.compile(r"^#", re.M).search(t, m.end()); end = nxt.start() if nxt else len(t)
    ws = [w for w in BT._WORKS if w["stem"] == stem and w.get("cito") and w["cito"] not in t[m.start():end]]
    L = t[m.start():end].split("\n")
    h = next((i for i, l in enumerate(L) if l.startswith("**En bibliotekaj katalogoj")), None)
    if h is None or not ws: return t, 0, 0
    joined = {}
    for r in BT_rows():
        if r["stem"] == stem and r["tipo"] == "kunigo" and r["k_key"].startswith("zz-indekso:") and r["certeco"] == "certa": joined.setdefault(r["k_key"], []).append(r["e_title"])
    moved = 0
    for w in sorted(ws, key=lambda w: BT.year(w["year"]) or 9999):
        block, y = [], BT.year(w["year"]) or 9999
        for title in joined.get(BT.kkey(w), []):
            only = next((i for i, l in enumerate(L) if l.startswith("**Nur laŭ la fontoj")), len(L))
            k = next((i for i in range(only, len(L)) if L[i].startswith("- **") and BT.fold(L[i][4:].split("**")[0]) == BT.fold(title)), None)
            if k is None: continue
            n = k + 1
            while n < len(L) and L[n].startswith("  "): n += 1
            e = BT.parse_entries(L[k:n])
            if not e: continue
            block.append(f"  - laŭ la fontoj: **{BT.bal(e[0]['title'])}**, {BT.when(e[0])} {e[0]['refs']}"); del L[k:n]; moved += 1
        block.insert(0, "- " + BT.formal(w) + ("" if block else " (nur en katalogoj)"))
        stop = next((i for i in range(h + 1, len(L)) if L[i].startswith("**")), len(L)); at = None
        for i in range(h + 1, stop):
            if L[i].startswith("- "):
                c = re.search(r"\. \[?(1[6-9]\d\d|20\d\d|s\.d|sen jaro)", L[i]); ry = int(c[1]) if c and c[1].isdigit() else 9999
                if ry > y: at = i; break
        if at is None:
            at = stop
            while at > h + 1 and not L[at - 1].strip(): at -= 1
        L[at:at] = block
    head = "\n".join(L[:h + 1]).replace("**En bibliotekaj katalogoj**", "**En bibliotekaj katalogoj kaj presitaj bibliografioj**") \
        .replace("trovitaj en bibliotekaj katalogoj, plene cititaj, la bibliotekoj inter", "trovitaj en bibliotekaj katalogoj kaj presitaj bibliografioj, plene cititaj, la fontoj inter") \
        .replace("nur la pruvitaj.*", "nur la pruvitaj; la presitaj bibliografioj: 2026-12-23.*")
    named = {BT.SERVER.get(s, s) for w in ws for s in w["servers"].split(",")}
    more = "; ".join(f"{n}, {BT.CATALOGUE_EO[n]}" for n in BT.SERVER.values() if n in named and n in BT.CATALOGUE_EO and f"{n}, {BT.CATALOGUE_EO[n]}" not in head)
    if more: head = re.sub(r"^(\*La katalogoj: .*?)\.\*$", lambda c: f"{c[1]}; {more}.*", head, count=1, flags=re.M)
    return t[:m.start()] + head + "\n" + "\n".join(L[h + 1:]) + t[end:], len(ws), moved


def BT_rows():
    import csv
    with open(os.path.join(BT.G, "profiles", "WORKS-JOINS.tsv"), encoding="utf-8") as fh:
        return list(csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE))


ANEW = []   # --anew: the list made again from the frozen profile, then grafted with the joins as they stand today

def works_anew(stem, t, tag):
    """THE WORKS LIST MADE ANEW (2026-12-25, Ezri; the editor, 24 December). A list once grafted is left as it
    stands, so the joins filed after the first graft (run b3, 4,163 rows, 84 people) and the form «(trad.)» stayed out without a word;
    --regraft needs the texts as they were before, and for 43 of the 163 no such copy exists. So the list is made from the frozen
    profile, as smelt-s4-view.py makes it (tested on the 111 people of the archive of 19 December: the same entries, but the
    namesakes' works that smelt_namesakes.py now leaves out), grafted, and its long citations folded. S4-VIEW only: fact-labels.py
    writes S4-LABELLED from it. Refused where an entry of the profile's list is in neither of the two lists.
    -> (new text, catalogue works before, after)"""
    m = SEC.search(t)
    if not m: return t, 0, 0
    nxt = re.compile(r"^#", re.M).search(t, m.end()); end = nxt.start() if nxt else len(t)
    d = os.path.join(G, "smelt", stem); pf = os.path.join(d, f"PROFILE-FROZEN-{tag}.md")
    if not os.path.exists(pf): return t, 0, 0
    import smelt_works as SW, smelt_namesakes as SN
    who = name_of(stem, tag) or stem
    sure, unsure, _bad, splits = SW.merges(d, tag)
    base = SW.section(SN.own(open(pf, encoding="utf-8").read().split("\n")), who, sure, splits, unsure)
    if not base: return t, 0, 0
    flat = "\n".join(BT.graft(stem, list(base), who)).split("\n")
    joined = "\n".join(flat)
    lost = [e.group(1) for e in (BT.ENTRY.match(l) for l in base) if e and not any(f"**{x}**" in joined for x in (e.group(1), BT.bal(e.group(1))))]
    if lost: sys.exit(f"refusing: {stem}: entries lost by the graft: {lost[:5]}")
    lines = VW.fold(joined).rstrip("\n").split("\n")
    k = next((i for i, l in enumerate(lines) if l.strip() == "**Fontoj.**"), len(lines))
    lines, tail = lines[:k], lines[k:]
    lines, tail, _n = split_notes(lines, tail)
    lines[0] = m.group(1) + " Verkoj laŭ la fontoj"
    new = "\n".join(lines).rstrip("\n") + ("\n\n" + "\n".join(tail).rstrip("\n") if tail else "") + "\n\n"
    count = lambda s: sum(1 for l in s.split("\n") if re.match(r"\s*- ", l) and "⟨" in l)
    old = t[m.start():end]
    return t[:m.start()] + new + t[end:], count(old), count(new)


def graft_text(stem, t, kind="", tag=""):
    """-> (new text, what changed)"""
    notes = []
    if ANEW and kind == "S4-VIEW":
        t0, a0, b0 = works_anew(stem, t, tag)
        if t0 != t: notes.append(f"the works list made anew: {a0} → {b0} catalogue works"); t = t0
    if not REGRAFT:
        t, added, moved = add_printed(stem, t)
        if added: notes.append(f"{added} works from printed indexes added, {moved} mention(s) of our sources set under them")
    m = SEC.search(t)
    # A REGRAFT (new joins filed since the first graft): the grafted section put back as it was before, from the archive, and
    # grafted again from the ledger as it now stands
    if m and REGRAFT and "**En bibliotekaj katalogoj" in t[m.end():m.end() + 3000]:
        o = original_section(stem, kind, tag)
        if o:
            nxt = re.compile(r"^#", re.M).search(t, m.end())
            t = t[:m.start()] + o + t[nxt.start() if nxt else len(t):]
            m = SEC.search(t); notes.append("regrafted")
    if m:
        nxt = re.compile(r"^#", re.M).search(t, m.end())
        end = nxt.start() if nxt else len(t)
        lines = t[m.start():end].rstrip("\n").split("\n")
        # the folded citations («[vd. fontoj N]») stand after the list under «**Fontoj.**»: kept as they are, after the two lists
        k = next((i for i, l in enumerate(lines) if l.strip() == "**Fontoj.**"), len(lines))
        lines, tail = lines[:k], lines[k:]
        if any(l.startswith("**En bibliotekaj katalogoj") for l in lines): lines = []   # grafted already: never again (its joined mentions are sub-lines)
        nm = re.search(r"subskribitajn de (.+?), laŭ la dato", "\n".join(lines[:4]))
        # the person's name, never the folder's (2026-12-21, the editor):
        # the ruled title first, then the gist's, then the section's own line
        who = name_of(stem, tag) or (nm.group(1) if nm and nm.group(1) != stem else stem)
        new = BT.graft(stem, ["## Verkoj laŭ la fontoj"] + lines[1:], who) if lines else None
        if new and new[0] == "## Verkoj laŭ la fontoj" and new != ["## Verkoj laŭ la fontoj"] + lines[1:]:
            flat = "\n".join(new).split("\n")   # a catalogue row holds its mentions on lines of its own
            n_old = sum(1 for l in lines if BT.ENTRY.match(l)); n_src = sum(1 for l in flat if BT.ENTRY.match(l))
            n_sub = sum(1 for l in flat if l.lstrip().startswith("- laŭ la fontoj"))
            if n_src + n_sub < n_old: sys.exit(f"refusing: {stem}: {n_old} entries before, {n_src} + {n_sub} after")
            joined_txt = "\n".join(flat)
            lost = [e.group(1) for e in (BT.ENTRY.match(l) for l in lines) if e and f"**{BT.bal(e.group(1))}**" not in joined_txt]
            if lost: sys.exit(f"refusing: {stem}: entries lost by the graft: {lost[:5]}")
            new[0] = lines[0]
            new, tail, moved = split_notes(new, tail)
            if moved: notes.append(f"{moved} folded note(s) under the catalogues' list")
            t = t[:m.start()] + "\n".join(new).rstrip("\n") + ("\n\n" + "\n".join(tail).rstrip("\n") if tail else "") + "\n\n" + t[end:]
            notes.append(f"two lists: {sum(1 for l in new if l.startswith('- ') and '⟨' in l)} catalogue works")
    # «LITERATURO PRI» UNDER THE PERSON'S NAME (2026-12-21, the editor
    #): a heading that gives the folder's name, and its line in the contents, given the person's name
    who_t = name_of(stem, tag)
    if who_t:
        h = re.search(r"(?m)^(#+) Literaturo pri " + re.escape(stem) + r"\s*$", t)
        if h:
            t = t[:h.start()] + f"{h.group(1)} Literaturo pri {who_t}" + t[h.end():]
            t = t.replace(f"[Literaturo pri {stem}](#literaturo-pri-{stem})", f"[Literaturo pri {who_t}](#{anchor('Literaturo pri ' + who_t)})")
            notes.append(f"«Literaturo pri {who_t}»")
    # THE PICTURES (the editor, 2026-12-19 13:0x; again 2026-12-21
    #): the head picture wherever its file is not yet in the biography (the old test,
    # let a biography with its later photos keep no head one: Thorsteinsson, Chettiar, Hageler, Thisell,
    # Chajkovskaja, Fjodor A. Postnikov); under the title, and where the writer gave no title line a title made first («# La
    # biografio de …»), since the head picture goes only under a title; the later ones before «## 2.», only where none stands
    d = os.path.join(G, "smelt", stem)
    top, end = SP.heading(stem, d, "top", tag), SP.heading(stem, d, "end", tag)
    first = re.search(r'<img src="([^"]+)"', top or "")
    part1 = t.split("\n## 2. ")[0]
    p1 = re.search(r"(?m)^## 1\. ", t)
    head_img = "<img " in (t[:p1.start()] if p1 else "")   # a picture already under the title (Fjodor A. Postnikov's card one)
    if top and first and not head_img and os.path.basename(urllib.parse.unquote(first.group(1))) not in urllib.parse.unquote(part1):
        t1 = re.search(r"^# La biografio de .*$", t, re.M)
        if not t1 and p1:
            t1 = next((x for x in re.finditer(r"(?m)^# (?!Raporto)(.+)$", t) if x.start() < p1.start()), None)
        if not t1 and p1 and who_t:
            t = t[:p1.start()] + f"# La biografio de {who_t} (smelt S4, {tag})\n\n" + t[p1.start():]
            notes.append("a title line made"); t1 = re.search(r"^# La biografio de .*$", t, re.M)
        if t1:
            t = t[:t1.end()] + "\n\n" + top + t[t1.end():]; notes.append(f"{top.count('<img ')} pictures under the title")
    # the later ones only where the biography had no picture at all before this graft (as the rule of 2026-12-19)
    if end and "<img " not in part1:
        c2 = t.find("\n## 2. ")
        if c2 > 0:
            t = t[:c2].rstrip("\n") + "\n\n" + end + t[c2:]; notes.append(f"{end.count('<img ')} more at the end")
    t2, n = VW.drop_damaged_forms(t)
    if n: notes.append(f"«Nomoj»: {n} damaged blocks or items out"); t = t2
    return t, notes


def name_of(stem, tag):
    """the person's printed name: smelt/TITOLOJ.tsv (the ruled title), else the gist view's title; None if neither"""
    tp = os.path.join(G, "smelt", "TITOLOJ.tsv")
    for l in open(tp, encoding="utf-8").read().split("\n")[1:]:
        f = l.split("\t")
        if len(f) > 1 and f[0] == stem and f[1].strip(): return f[1].strip()
    gv = os.path.join(G, "smelt", stem, f"S4-GIST-VIEW-{tag}.md")
    if os.path.exists(gv):
        m = re.search(r"(?m)^# La skiza biografio de (.+)$", open(gv, encoding="utf-8").read())
        if m: return m.group(1).strip()
    return None


def anchor(h):
    """pandoc's identifier of a heading: lower case, spaces as hyphens, punctuation but hyphens, underscores and dots out"""
    s = re.sub(r"[^\w\s.-]", "", h.lower(), flags=re.U)
    return re.sub(r"\s+", "-", s.strip())


def split_notes(new, tail):
    """THE FOLDED NOTES UNDER THEIR OWN LIST (the editor, 2026-12-21 10:2x): of the «**Fontoj.**» block after the two
    lists, the notes that a row of «En bibliotekaj katalogoj» calls («[vd. fontoj N]») set under that list, the rest under «Nur laŭ
    la fontoj»; all renumbered in the order they are called. -> (new lines, the tail left, notes moved)"""
    flat = "\n".join(new).split("\n")
    if not tail or "**Nur laŭ la fontoj**" not in flat: return new, tail, 0
    notes = {}
    for l in tail:
        m = re.match(r"(\d+)\. (.*)$", l)
        if m: notes[int(m.group(1))] = m.group(2)
    if not notes: return new, tail, 0
    k = flat.index("**Nur laŭ la fontoj**")
    cat, src = flat[:k], flat[k:]
    called = lambda ls: [int(n) for l in ls for n in re.findall(r"\[vd\. fontoj (\d+)\]", l)]
    c_cat, c_src = called(cat), called(src)
    if not c_cat: return new, tail, 0
    order = list(dict.fromkeys([n for n in c_cat + c_src if n in notes]))
    num = {old: i for i, old in enumerate(order, 1)}
    ren = lambda ls: [re.sub(r"\[vd\. fontoj (\d+)\]", lambda m: f"[vd. fontoj {num.get(int(m.group(1)), m.group(1))}]", l) for l in ls]
    cat, src = ren(cat), ren(src)
    block = lambda olds: ["", "**Fontoj.**", ""] + [f"{num[o]}. {notes[o]}" for o in olds] + [""]
    in_cat = list(dict.fromkeys(n for n in c_cat if n in notes))
    rest = [o for o in order if o not in in_cat] + [o for o in sorted(notes) if o not in order]
    for o in rest:
        if o not in num: num[o] = len(num) + 1
    while cat and not cat[-1].strip(): cat.pop()
    out = cat + block(in_cat) + src
    return out, (["**Fontoj.**", ""] + [f"{num[o]}. {notes[o]}" for o in rest] if rest else []), len(in_cat)


BACKUP = []
REGRAFT = []

def main():
    a = sys.argv[1:]
    tag = a[0]
    only = set(a[a.index("--people") + 1].split(",")) if "--people" in a else None
    write = "--write" in a
    # --backup FILE: the archive of every file to be changed, made first by the caller (tar), so that the uncommitted state stands
    # recoverable; --write refuses without it (2026-12-19: 161 of the 0.3 files carried uncommitted changes)
    if write and "--backup" not in a: sys.exit("refusing: --write needs --backup ARCHIVE (an archive of the files, made first)")
    if "--backup" in a: BACKUP.append(a[a.index("--backup") + 1])
    if "--anew" in a: ANEW.append(1)
    if "--regraft" in a: REGRAFT.append(a[a.index("--regraft") + 1])
    stems = sorted(p.split("/")[-2] for p in glob.glob(os.path.join(G, "smelt", "*", f"S4-LABELLED-{tag}.md")))
    changed = 0
    for st in stems:
        if only and st not in only: continue
        for kind in ("S4-VIEW", "S4-LABELLED"):
            p = os.path.join(G, "smelt", st, f"{kind}-{tag}.md")
            if not os.path.exists(p): continue
            t = open(p, encoding="utf-8").read()
            t2, notes = graft_text(st, t, kind, tag)
            if t2 == t: continue
            changed += 1
            print(f"{st} {kind}: " + "; ".join(notes))
            if write:
                if BACKUP and not os.path.exists(BACKUP[0]): sys.exit(f"refusing: no backup at {BACKUP[0]}")
                open(p, "w", encoding="utf-8").write(t2)
    print(f"{changed} files {'written' if write else 'would change'}")


if __name__ == "__main__":
    main()
