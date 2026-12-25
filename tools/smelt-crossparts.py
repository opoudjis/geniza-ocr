#!/usr/bin/env python3
"""smelt-crossparts.py — the persons a biography written in parts meets in more than one part, and whether a later part's
writer knew the person was already in the biography (2026-12-09; the editor). By tool, no tokens; reads only.

    tools/smelt-crossparts.py TAG [STEM ...] [--write] [--brief [--split N]]
    tools/smelt-crossparts.py TAG [STEM ...] --apply           (the readers' repairs, below «THE REPAIR BY READERS»)

For every biography of smelt TAG written in parts (S4-RETURN-TAG-p<k>.md), or the stems named: the persons its frozen profile's
kind fields name (in capitals, or by forename and surname in small letters: smelt_anticipate.names_in), less the subject; each
found by surname in part (1) of S4-RETURN-TAG.md, section by section, each section given the part whose return holds its title.
A person in two or more parts is listed with the sentence of their first mention in each part, and each later part's sentence
marked:
  ANEW   it describes the person again (an apposition after the name: «X, la …», «X, tiam 21-jara», «X, kiu …»; or an age,
         birth or «la posta …» beside the name), with no word that refers back;
  BARE   it names the person with no description and no word referring back (the writer may not have known: Beauchemin's
         «la simultana ludo de Frank Marshall» of 1919);
  BACK   it refers back («jam», «denove», «la sama», «ankaŭ», «kiel en», «iama», «antaŭe», a year before the part's own);
  (a later part's own mention after its first is not judged.)
The later-part marks are candidates for a reader or the editor, not faults: a bare name can be right where the earlier part made
the person known. Biographies written by one writer are left out (one writer saw the whole life). With --write:
smelt/CROSSPARTS-TAG.md (by biography, ANEW first) and CROSSPARTS-TAG.tsv. Ezri, 2026-12-09."""
import collections, glob, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import smelt_anticipate as A

ROOT = os.path.dirname(HERE)
SM = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "smelt")
fold = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
BACK = re.compile(r"\b(jam|denove|la sama|ankaŭ|ankau|kiel en|iama|antaŭe|antaue|ree|refoje|alian fojon|plian fojon|kiun li [^.]{0,40}\b1[89]\d\d)\b", re.I)
ANEW_AFTER = re.compile(r"^\s*(?:\([^)]*\))?\s*,\s*(?:la |kiu |kiun |tiam |naskiĝ|\d+-jar|iama |posta |postan |profesoro|doktoro|inĝeniero|pastro|redaktoro|prezidanto|ĉampion|ŝakist|verkist|esperantist)", re.I)
ANEW_NEAR = re.compile(r"(\d+-jara|\d+-jaran|naskiĝinta|naskita en|la postan? |ĉampion)", re.I)

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?»])\s+(?=[A-ZĈĜĤĴŜŬÀ-Þ*«(\[])", text) if s.strip()]

def part_of_titles(d, tag):
    """{folded section title: part key} from each S4-RETURN-TAG-p<k>.md"""
    out = {}
    for p in sorted(glob.glob(os.path.join(d, f"S4-RETURN-{tag}-p*.md"))):
        m = re.search(rf"S4-RETURN-{re.escape(tag)}-p(\d+|g)\.md$", p)
        if not m: continue
        for t in re.findall(r"(?m)^### (?:\d+\.\s*)?(.+?)\s*$", open(p, encoding="utf-8").read()):
            out.setdefault(fold(t), m.group(1))
    return out

def keys_of(name):
    """the surname words to look for: «DE BEAUFRONT» -> «beaufront»; «LEMAIRE (Charles)» -> «lemaire»"""
    base = re.sub(r"\s*\(.*", "", name)
    ws = [w for w in re.split(r"[\s-]+", base) if w and w.lower() not in ("de", "da", "von", "van", "der", "la", "le", "du")]
    return fold(ws[-1]) if ws else ""

def check(stem, tag):
    d = os.path.join(SM, stem)
    rp = os.path.join(d, f"S4-RETURN-{tag}.md")
    titles = part_of_titles(d, tag)
    if not titles or not os.path.exists(rp): return None
    prof = open(os.path.join(d, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read().split("\n")
    head = next((re.match(r"- \$\$\$ (.+?) \$\$\$", l).group(1) for l in prof if l.startswith("- $$$")), stem.upper())
    lines = {i: l for i, l in enumerate(prof, 1) if l.startswith("- $$$")}
    names = A.names_in(lines, list(lines), head)
    t = open(rp, encoding="utf-8").read()
    m = re.search(r"(?ms)^## 1\.[^\n]*\n(.*?)(?=^## 2\.|\Z)", t)
    body = m.group(1) if m else ""
    secs, cur = [], None
    for l in body.split("\n"):
        h = re.match(r"^### (?:\d+\.\s*)?(.+?)\s*$", l)
        if h: cur = (h.group(1), titles.get(fold(h.group(1)))); secs.append([cur, []]); continue
        if cur: secs[-1][1].append(l)
    subj = keys_of(head)
    found = collections.defaultdict(list)   # key -> [(part, section, sentence)]
    for (title, part), ls in secs:
        if part is None or "rilatoj tra la jaroj" in fold(title): continue
        for s in sentences(" ".join(ls)):
            fs = fold(s)
            for nm in names:
                k = keys_of(nm)
                if not k or k == subj or len(k) < 3: continue
                if re.search(rf"\b{re.escape(k)}\b", fs): found[(k, nm)].append((part, title, s))
    rows = []
    for (k, nm), hits in found.items():
        first = {}
        for part, title, s in hits:
            first.setdefault(part, (title, s))
        if len(first) < 2: continue
        order = list(first)
        for i, part in enumerate(order):
            title, s = first[part]
            if i == 0: mark = "FIRST"
            else:
                fs = fold(s); pos = fs.find(k)
                after = s[pos + len(k):pos + len(k) + 60] if pos >= 0 else ""
                near = s[max(0, pos - 40):pos + len(k) + 40] if pos >= 0 else s
                mark = "BACK" if BACK.search(s) else "ANEW" if (ANEW_AFTER.search(after) or ANEW_NEAR.search(near)) else "BARE"
            rows.append((stem, nm, part, title, mark, s))
    return rows

# THE REPAIR BY READERS (2026-12-09 03:2x; the editor): --brief writes, for each
# biography, the narrow set of pairs (a later part's ANEW outside part g, and its BARE of a person met in no more than two parts),
# each with the person's FIRST sentence, as smelt/<stem>/CROSSPARTS-BRIEF-TAG[-k].md (pieces of at most --split pairs) and
# CROSSPARTS-PAIRS-TAG.tsv (id, person, the later sentence); a legilo answers «bone» or «ripari» with MALNOVE/NOVE, filed as
# CROSSPARTS-RETURN-TAG[-k].md. --apply reads the returns: each MALNOVE must lie in its pair's later sentence and once in part 1
# of S4-RETURN-TAG.md, NOVE keep the same [L…] labels; the S4-RETURN is kept first as S4-RETURN-TAG-before-cp.md (create-only),
# and every edit and refusal logged in smelt/CROSSPARTS-APPLIED-TAG.tsv. Write-set: those files only.
BRIEF = """# Personoj trans la partoj: {name} (smelt {tag}){piece}

## La briefo

La biografio de {name} estis verkita en partoj, de malsamaj verkistoj. Persono, kiun frua parto jam prezentis, povas reaperi
en posta parto, kies verkisto ne sciis tion: tiam la posta parto prezentas lin kiel novan, aŭ nomas lin sen la rilato, kiun la
leganto jam konas. Ekzemple: la unua parto rakontas, ke la subjekto venkis la ŝakiston Frank Marshall en 1898; posta parto
skribas «tri fojojn li venkis Frank Marshall», kvazaŭ la leganto ne konus lin.

Sube staras {n} paroj. Ĉiu paro donas la unuan frazon pri la persono (UNUE) kaj la unuan frazon pri li en posta parto (POSTE).
Por ĉiu paro decidu:

- **bone**: la posta frazo estas en ordo: la leganto rekonas la personon; aŭ la persono estas tiel konata (Zamenhof), ke nenio
  mankas; aŭ la du frazoj ne temas pri la sama persono (tiam skribu «bone · alia persono»).
- **ripari**: la posta frazo prezentas la personon denove kiel novan (ripetas lian priskribon), aŭ silentas pri la pli frua
  rilato, kiun la leganto bezonas por kompreni ĝin.

Por **ripari**, donu la plej malgrandan ŝanĝon de la posta frazo:

- MALNOVE: ĉeno kopiita litero post litero el la frazo POSTE, sufiĉe longa por esti unika en la biografio;
- NOVE: ĝia anstataŭo.

Permesitaj ŝanĝoj: aldoni mallongan referencon al la pli frua mencio («la saman Frank Marshall, kiun li venkis jam en 1898»),
aŭ forigi ripetitan priskribon. Ne aldonu faktojn, kiujn la frazo UNUE ne donas. Ne ŝanĝu, ne movu kaj ne forigu la etikedojn
[L…]: ĉiu etikedo de MALNOVE staru same en NOVE. Ne tuŝu la ceteron de la frazo. Skribu en la stilo de la biografio.

Vi nur legas ĉi tiun briefon; legu nenion alian. Via fina mesaĝo estas la respondo, en ĉi tiu formo, unu bloko por paro, en la
ordo de la paroj:

    C1 · bone
    C2 · ripari
    MALNOVE: «…»
    NOVE: «…»
    C3 · bone · alia persono

kaj ĝi finiĝas per la linio «Fino: {n} paroj.»

## La paroj

"""

def narrow(rows):
    parts = collections.Counter((r[0], r[1]) for r in rows)
    return [r for r in rows if r[2] != "g" and (r[4] == "ANEW" or (r[4] == "BARE" and parts[(r[0], r[1])] <= 2))]

def write_briefs(tag, per, split):
    total = 0
    for st, rows in per.items():
        sel = narrow(rows)
        if not sel: continue
        first = {(r[1]): r for r in rows if r[4] == "FIRST"}
        d = os.path.join(SM, st)
        prof = open(os.path.join(d, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read()
        g = os.path.join(d, f"S4-GIST-{tag}.md")
        name = (re.search(r"(?m)^# La skiza biografio de (.+?)\s*$", open(g, encoding="utf-8").read()) or [None, st])[1] if os.path.exists(g) else st
        pairs = [(f"C{i}", r, first[r[1]]) for i, r in enumerate(sel, 1)]
        with open(os.path.join(d, f"CROSSPARTS-PAIRS-{tag}.tsv"), "w", encoding="utf-8") as fh:
            fh.write("id\tperson\tpart\tmark\tsentence\n")
            for cid, r, _ in pairs: fh.write(f"{cid}\t{r[1]}\t{r[2]}\t{r[4]}\t{r[5].replace(chr(9), ' ')}\n")
        chunks = [pairs[i:i + split] for i in range(0, len(pairs), split)]
        for k, ch in enumerate(chunks, 1):
            suf = f"-{k}" if len(chunks) > 1 else ""
            body = BRIEF.format(name=name, tag=tag, n=len(ch), piece=f", peco {k} el {len(chunks)}" if suf else "")
            for cid, r, f in ch:
                body += (f"### {cid} · {r[1]}\n\n- UNUE (parto {f[2]}, «{f[3]}»): {f[5]}\n"
                         f"- POSTE (parto {r[2]}, «{r[3]}»): {r[5]}\n\n")
            open(os.path.join(d, f"CROSSPARTS-BRIEF-{tag}{suf}.md"), "w", encoding="utf-8").write(body)
            print(f"  {st}: CROSSPARTS-BRIEF-{tag}{suf}.md, {len(ch)} pairs")
        total += len(pairs)
    print(f"{total} pairs in all")

LBL = re.compile(r"\[L\d[^\]]*\]")   # a line label «[L12]», «[L12, L13]»; not a translation «[La pola fenikso]»

def apply_returns(tag, stems):
    log = []
    for st in stems:
        d = os.path.join(SM, st)
        pp = os.path.join(d, f"CROSSPARTS-PAIRS-{tag}.tsv")
        rets = sorted(glob.glob(os.path.join(d, f"CROSSPARTS-RETURN-{tag}*.md")))
        if not (os.path.exists(pp) and rets): continue
        later = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(pp, encoding="utf-8").read().split("\n")[1:] if l}
        rp = os.path.join(d, f"S4-RETURN-{tag}.md")
        t = open(rp, encoding="utf-8").read()
        m = re.search(r"(?ms)^## 1\.[^\n]*\n.*?(?=^## 2\.|\Z)", t)
        edits = []
        for r in rets:
            for cid, old, new in re.findall(r"(?m)^\s*(C\d+) · ripari\s*\n\s*MALNOVE: «(.*)»\s*\n\s*NOVE: «(.*)»\s*$", open(r, encoding="utf-8").read()):
                edits.append((cid, old, new))
        for cid, old, new in edits:
            why = ""
            if cid not in later: why = "no such pair"
            elif old not in later[cid][4]: why = "MALNOVE not in the pair's later sentence"
            elif sorted(LBL.findall(old)) != sorted(LBL.findall(new)): why = "the [L…] labels differ"
            else:
                part1 = t[m.start():m.end()]
                if part1.count(old) != 1: why = f"MALNOVE found {part1.count(old)} times in part 1"
            if why:
                log.append((st, cid, later.get(cid, ["", ""])[1], "REFUSED: " + why, old, new)); continue
            t = t[:m.start()] + t[m.start():m.end()].replace(old, new) + t[m.end():]
            m = re.search(r"(?ms)^## 1\.[^\n]*\n.*?(?=^## 2\.|\Z)", t)
            log.append((st, cid, later[cid][1], "applied", old, new))
        if any(x[0] == st and x[3] == "applied" for x in log):
            bk = os.path.join(d, f"S4-RETURN-{tag}-before-cp.md")
            if not os.path.exists(bk):
                with open(bk, "x", encoding="utf-8") as fh: fh.write(open(rp, encoding="utf-8").read())
            open(rp, "w", encoding="utf-8").write(t)
        n = collections.Counter(x[3].split(":")[0] for x in log if x[0] == st)
        print(f"  {st}: {len(edits)} repairs asked; applied {n['applied']}, refused {n['REFUSED']}")
    out = os.path.join(SM, f"CROSSPARTS-APPLIED-{tag}.tsv")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("stem\tid\tperson\tresult\tMALNOVE\tNOVE\n")
        for x in log: fh.write("\t".join(v.replace("\t", " ") for v in x) + "\n")
    print(f"→ {os.path.relpath(out, SM)}: {sum(x[3] == 'applied' for x in log)} applied, {sum(x[3] != 'applied' for x in log)} refused")

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--") and not re.fullmatch(r"\d+", x)]
    if not a: sys.exit(__doc__)
    tag, stems = a[0], a[1:]
    if not stems:
        stems = sorted({p.split(os.sep)[-2] for p in glob.glob(os.path.join(SM, "*", f"S4-RETURN-{tag}-p1.md"))})
    if "--apply" in sys.argv:
        return apply_returns(tag, stems)
    allrows, per = [], {}
    for st in stems:
        r = check(st, tag)
        if r is None: continue
        per[st] = r; allrows += r
    c = collections.Counter(r[4] for r in allrows)
    persons = len({(r[0], r[1]) for r in allrows})
    print(f"{tag}: {len(per)} biographies in parts; {persons} persons met in two or more parts; later parts' first mentions: "
          f"ANEW {c['ANEW']}, BARE {c['BARE']}, BACK {c['BACK']}")
    for st, r in per.items():
        cc = collections.Counter(x[4] for x in r)
        if cc["ANEW"] or cc["BARE"]: print(f"  {st}: ANEW {cc['ANEW']}, BARE {cc['BARE']}, BACK {cc['BACK']}")
    if "--write" in sys.argv:
        md = [f"# Persons met in more than one part of a biography, smelt {tag}", "",
              f"`[tools/smelt-crossparts.py {tag}: by tool, the marks candidates for a reader, not faults; ANEW = described again with "
              f"no word referring back; BARE = named with neither; BACK = refers back.]`", ""]
        for st, r in per.items():
            md += [f"## {st}", ""]
            byp = collections.defaultdict(list)
            for x in r: byp[x[1]].append(x)
            for nm, xs in sorted(byp.items(), key=lambda kv: (-sum(x[4] == "ANEW" for x in kv[1]), -sum(x[4] == "BARE" for x in kv[1]), kv[0])):
                md.append(f"- **{nm}**")
                for _, _, part, title, mark, s in xs:
                    md.append(f"  - part {part}, «{title}», {mark}: {s[:400]}")
            md.append("")
        out = os.path.join(SM, f"CROSSPARTS-{tag}")
        open(out + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
        with open(out + ".tsv", "w", encoding="utf-8") as fh:
            fh.write("stem\tperson\tpart\tsection\tmark\tsentence\n")
            for x in allrows: fh.write("\t".join(str(v).replace("\t", " ") for v in x) + "\n")
        print(f"→ {os.path.relpath(out, SM)}.md and .tsv")
    if "--brief" in sys.argv:
        i = sys.argv.index("--split") if "--split" in sys.argv else -1
        write_briefs(tag, per, int(sys.argv[i + 1]) if i > 0 else 60)

if __name__ == "__main__":
    main()
