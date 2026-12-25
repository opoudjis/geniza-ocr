#!/usr/bin/env python3
r"""smelt-throughlines.py — the people a biography's subject lived with or against across the years, with their own
lives beside his, so that the writer sees the relation whole (2026-10-22; the editor, on De Beaufront's last 27 years
in the households of Jehan Guérard and Henriette Trioux née Guérard, scattered over four sections and lost in the
abstract and the gist
).

    tools/smelt-throughlines.py <stem> <tag>            the list and the legilo's brief
    tools/smelt-throughlines.py <stem> <tag> --insert   its section into the joined biography
    tools/smelt-throughlines.py <stem> <tag> --check    the loss check: every throughline in the abstract and the gist
    tools/smelt-throughlines.py <stem> <tag> --abstract         one writer's biography: the second abstract's brief (-pa)
    tools/smelt-throughlines.py <stem> <tag> --abstract-apply   its return in place of the abstract (2026-12-09)

A throughline is a person (grouped by surname: a family) named in the kind field of the subject's lines (the NOMO in
capitals the dowse writes there) who has a profile of their own, with at least 3 lines, falling in at least 3 of the
smelt's periods or spanning at least 10 years; the 15 with the longest span. For each: the subject's lines about them
(L-numbers, the frozen profile's line numbers, so the biography cites them as it cites every line), at most 30, spread
over the years; and up to 25 lines of their own profile within the subject's lifetime that do not name the subject (their
births, marriages, work, homes), cited by their locator.

Writes (create-only): smelt/<stem>/THROUGHLINES-<tag>.md (the list) and S4-BRIEF-<tag>-pt.md (one legilo; its return
S4-RETURN-<tag>-pt.md: (1) one section «Rilatoj tra la jaroj» for «La persono», (2) one sentence a throughline, for the
abstract and the gist, which `smelt-periods.py --s4-summary` and `--s4-gist` then require). --insert puts the section in
S4-RETURN-<tag>.md as the last numbered section (the return before it kept as S4-RETURN-<tag>-before-pt.md). --check
lists each throughline's surname found or missing in the abstract and in S4-GIST-<tag>*.md, the newest. Ezri, 2026-10-22."""
import collections, glob, os, re, sys, unicodedata
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
spec = importlib.util.spec_from_file_location("sp", os.path.join(ROOT, "tools", "smelt-periods.py"))
SP = importlib.util.module_from_spec(spec); spec.loader.exec_module(SP)

def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def caps(field):
    """The NOMO runs of a kind field: words in capitals, joined («DE BEAUFRONT», «SAINT-MARTIN»), with a qualifier."""
    out, run = [], []
    # a hyphen or an apostrophe inside a name keeps it whole («SAINT-MARTIN», not «SAINT» and «MARTIN», 2026-10-22)
    toks = re.findall(r"[^\W\d_](?:[^\W\d_]|['’\-](?=[^\W\d_]))*|\([^)]*\)|\S", field)
    for i, t in enumerate(toks + [""]):
        if len(t) > 1 and t.replace("-", "").replace("'", "").isupper() and t[0].isalpha():
            run.append(t); continue
        if run:
            q = t[1:-1] if t.startswith("(") and t.endswith(")") else ""
            out.append((" ".join(run), q)); run = []
    return out

def year(l):
    m = re.search(r"\*\*[^*]*?\b(1[5-9]\d\d|20\d\d)\b", l)
    return int(m.group(1)) if m else None

def kind_field(l):
    m = re.search(r" · (\{[^}]*\})", l)
    return m.group(1) if m else ""

def profile(d, tag):
    p = os.path.join(d, f"PROFILE-FROZEN-{tag}.md")
    return open(p, encoding="utf-8").read().split("\n")

def build(stem, tag):
    d = os.path.join(G, "smelt", stem)
    lines = profile(d, tag)
    # A NAMESAKE'S LINES ARE NOT HIS RELATIONS (2026-12-22, Ezri): the freeze of 2026-12-14 is older than the namesakes' split, so
    # the lines smelt_namesakes.py gives to another bearer are blanked here, their numbers kept
    sys.path.insert(0, os.path.join(ROOT, "tools")); import smelt_namesakes
    for n in smelt_namesakes.others({i + 1: l for i, l in enumerate(lines) if l.startswith("- $$$")}): lines[n - 1] = ""
    head = next(re.match(r"- \$\$\$ (.+?) \$\$\$", l).group(1) for l in lines if l.startswith("- $$$"))
    spans = [(k, SP.span(d, tag, k)) for k in SP.part_keys(d, tag) if k != "g"]
    spans = [(k, (int(a), int(b))) for k, s in spans if s for a, b in [s]]
    life = [year(l) for l in lines if re.search(r"\{(?:naskiĝo|morto)\b", kind_field(l)) and year(l)]
    # his life by the commonest year of each (2026-12-22, Ezri): the least and the greatest read other people's births and later
    # books' dates as his (Hodler 1853-2020, de Wahl 1867-2026), and ranked the historians' years first
    born, died = ([year(l) for l in lines if kind_field(l).startswith("{" + w) and year(l)] for w in ("naskiĝo", "morto"))
    top = lambda ys: collections.Counter(ys).most_common(1)[0][0] if ys else None
    lo, hi = top(born) or (min(life) if life else None), top(died) or (max(life) if life else None)
    if lo and hi and hi <= lo: lo, hi = min(life), max(life)
    ents = collections.defaultdict(list)
    # THE SUBJECT UNDER ANOTHER FORM IS NO THROUGHLINE (2026-12-09, Ezri, at the throughlines' launch of the editor's:
    # Mudie's list had BOLINGBROKE MUDIE, his own fact key, whose stray profile still stands): every form the names register
    # gives for the subject's head, but «keep apart»
    own = {head}
    import csv
    for r in csv.DictReader((x for x in open(os.path.join(G, "profiles", "NAMES-REGISTER.tsv"), encoding="utf-8") if not x.startswith("#")), delimiter="\t"):
        if (r.get("main_form") or "").strip() == head and (r.get("relation") or "").strip() != "keep apart":
            own |= {x.strip() for x in (r.get("name") or "").split(";")}
    for n, l in enumerate(lines, 1):
        if not l.startswith("- $$$"): continue
        for name, q in caps(kind_field(l)):
            if name in own or not os.path.exists(os.path.join(G, "profiles", f"{slug(name)}.md")): continue
            ents[name].append((n, year(l), q, l))
    rows = []
    for name, ls in ents.items():
        # the years of his life only: a historian's line of 1998 is not a year of the relation (the first run ranked
        # Waringhien 1855–1998 first and left the Guérards, 1911–1935, out of the 15)
        ys = sorted({y for _, y, _, _ in ls if y and (not lo or lo <= y <= hi)})
        if len([1 for _, y, _, _ in ls if y in ys]) < 3 or not ys: continue
        per = {k for y in ys for k, (a, b) in spans if a <= y <= b}
        if len(per) >= 3 or ys[-1] - ys[0] >= 10: rows.append((ys[-1] - ys[0], len(per), name, ls, ys))
    rows.sort(key=lambda r: (-r[0], -r[1], r[2]))
    return d, head, lines, (lo, hi), rows[:20], len(rows)

def pending(stem, tag):
    """The throughlines a biography still lacks (build debt m4, 2026-12-08: the compressed route's biographies of batches 5
    to 10 went to the abstract and the gist without them, said they had been omitted in error): the number this tool would list, where
    S4-RETURN-<tag>-pt.md is not filed and the biography's section «Rilatoj tra la jaroj» is not in S4-RETURN-<tag>.md;
    0 otherwise. Read by smelt-periods.py --s4-summary and --s4-gist, and smelt-s2-prep.py --gist, which refuse while it
    is not 0, unless --without-throughlines."""
    d = os.path.join(G, "smelt", stem)
    if os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-pt.md")): return 0
    rp = os.path.join(d, f"S4-RETURN-{tag}.md")
    if os.path.exists(rp) and "Rilatoj tra la jaroj" in open(rp, encoding="utf-8").read(): return 0
    if not os.path.exists(os.path.join(d, f"PROFILE-FROZEN-{tag}.md")): return 0
    return len(build(stem, tag)[4])

def refuse_without(stem, tag, flag):
    """The route's guard (build debt m4): exit while throughlines are pending, unless the caller's --without-throughlines."""
    n = pending(stem, tag)
    if n and not flag:
        sys.exit(f"refusing: {stem} has {n} throughlines and no S4-RETURN-{tag}-pt.md: first tools/smelt-throughlines.py "
                 f"{stem} {tag} (one legilo), then --insert; or --without-throughlines to go on without them")
    if n: print(f"(going on without {n} throughlines: --without-throughlines)")

def spread(ls, k):
    if len(ls) <= k: return ls
    step = len(ls) / k
    return [ls[int(i * step)] for i in range(k)]

def theirs(name, head, lo, hi, family):
    """Their own lines; where the subject's lines name members of the family («GUÉRARD (Jehan)»), only the lines that
    carry a member's name, «**(Henriette)**», since a surname's profile can hold a homonym (GUÉRARD: the Grivesnes family
    and A. L. Guérard of Stanford, 2026-10-22)."""
    out = []
    for l in open(os.path.join(G, "profiles", f"{slug(name)}.md"), encoding="utf-8"):
        l = l.rstrip("\n")
        if not l.startswith("- $$$") or head in l: continue
        # the yearbook delegates of 1920-1964, many joined on weak grounds (Garak's blind 40, 2026-12-22): not used here
        if re.search(r"`uea-jarlibro-19(?:20-1946|47-1964)-dowse\.md`", l): continue
        if family and not re.search(r"\*\*\([^)]+\)\*\*", l): continue
        y = year(l)
        if y and lo and hi and not (lo - 30 <= y <= hi): continue
        out.append(l)
    pri = lambda l: (0 if re.search(r"\{(?:naskiĝo|morto|familio|profesio|loĝado|ofico)\b", kind_field(l)) else 1, year(l) or 9999)
    return sorted(out, key=pri)[:15]

def cut(l, n=450):
    return l if len(l) <= n else l[:n] + " …"

def write_list(stem, tag):
    d, head, lines, (lo, hi), rows, n_all = build(stem, tag)
    out, items = [f"# The throughlines of {head} (smelt, {tag})", "",
                  f"`[tools/smelt-throughlines.py: the people named in the kind field of the subject's lines, with a profile of their own, "
                  f"at least 3 lines, in at least 3 periods or over at least 10 years; {len(rows)} of {n_all} shown, by span. Life {lo}–{hi}.]`", ""], []
    for span_, per, name, ls, ys in rows:
        quals = sorted({q for _, _, q, _ in ls if q})
        out += [f"## {name}" + (f" ({', '.join(quals)})" if quals else "") + f": {len(ls)} lines, {ys[0]}–{ys[-1]}, {per} periods", ""]
        his = spread(ls, 20)
        out += [f"- L{n}: {cut(l[2:])}" for n, _, _, l in his]
        # his lines about the places of the relation, which need not name the family (2026-10-22: Jossinet's «27 jaroj
        # en la bieno La Folie», L9, names the farm, not the Guérards, and the first run missed it)
        places = {p.strip() for _, _, _, l in ls for p in re.findall(r"loĝado: ([^,;}]+)", kind_field(l))}
        places = {p for p in places if len(p) > 3}
        seen = {n for n, _, _, _ in ls}
        at = [(n, l) for n, l in enumerate(lines, 1) if l.startswith("- $$$") and n not in seen
              and any(p in l for p in places)][:10]
        if at:
            out += ["", f"His other lines at the same places ({', '.join(sorted(places))}):", ""] + [f"- L{n}: {cut(l[2:])}" for n, l in at]
        th = theirs(name, head, lo, hi, bool(quals))
        if th:
            out += ["", f"Their own lines ({len(th)}):", ""] + [f"- {cut(l[2:])}" for l in th]
        out.append("")
        items.append(name)
    mode = "w" if "--replace" in sys.argv else "x"    # --replace: remake this tool's own two files
    open(os.path.join(d, f"THROUGHLINES-{tag}.md"), mode, encoding="utf-8").write("\n".join(out) + "\n")
    # NO THROUGHLINE, NO READER (2026-12-15, round 3's first batch: seven of the fourteen had none, and their empty briefs
    # would each have cost a legilo): the list is written, the brief not, and --insert has nothing to wait for
    if not rows:
        print(f"THROUGHLINES-{tag}.md: 0 of {n_all} throughlines: no S4-BRIEF-{tag}-pt.md"); return
    # the name from the joined return, else from a part's S4 brief: on the periods route the list now comes before the
    # abstract, so before --s4-join (build debt m4, 2026-12-08); else the head
    name = None
    for f in [f"S4-RETURN-{tag}.md"] + sorted(x for x in os.listdir(d) if re.fullmatch(rf"S4-BRIEF-{re.escape(tag)}-p\d+\.md", x)):
        if os.path.exists(os.path.join(d, f)):
            name = re.match(r"# La biografio de (.*) \(smelt S4", open(os.path.join(d, f), encoding="utf-8").readline())
            if name: break
    name = name.group(1) if name else head
    brief = [f"# La rilatoj tra la jaroj de {name} (smelt S4, {tag}, la parto t)", "",
             f"`[tools/smelt-throughlines.py: THROUGHLINES-{tag}.md, {len(rows)} throughlines.]`", "", "## La briefo", "",
             f"Vi estas legilo de esplora projekto pri la historio de la internaciaj helplingvoj. Legu nur ĉi tiun briefon kaj la "
             f"dosieron sube; ne rulu ŝelajn komandojn, ne faru retajn serĉojn, ne skribu dosierojn. Via fina mesaĝo estas via raporto. "
             f"Skribu en Esperanto.", "",
             f"La biografio de {name} estas verkita laŭ periodoj, kaj tial rilato, kiu daŭris tra multaj jaroj, estas disŝirita "
             f"inter multaj sekcioj; en la resumoj ĝi perdiĝas. La dosiero `{os.path.join(d, f'THROUGHLINES-{tag}.md')}` donas por "
             f"ĉiu el {len(rows)} personoj aŭ familioj, kiujn {name} renkontis tra la jaroj, liajn liniojn pri ili (kun ilia numero "
             f"L…) kaj iliajn proprajn liniojn el ilia propra profilo (iliaj naskiĝoj, edziĝoj, laboroj, loĝejoj), kun ilia lokindiko.", "",
             f"**Via tasko:** legu la tutan dosieron. Por ĉiu rilato, kiu diras ion pri la vivo de {name}, kion neniu periodo sola "
             f"montras (longa kunvivado, protekto, amikeco aŭ malamikeco tra jardekoj, la homoj, ĉe kiuj li vivis aŭ laboris), "
             f"verku mallongan alineon: la rilato kiel unu ĉeno laŭ la tempo, kun la datoj. Kunigu, kion la linioj de la du flankoj "
             f"montras kune (ekzemple la naskiĝojn de la infanoj de familio kaj la jarojn, kiam li loĝis kaj instruis ĉe ĝi). "
             f"Preterlasu la rilatojn, kiujn ĉiu periodo jam rakontas tute (ekzemple Zamenhof, se ĝi estas nur la fono de ĉio). "
             f"Ĉiu frazo citas siajn liniojn: [L…] por liaj linioj, [NOMO: lokindiko] por iliaj, ekzemple [GUÉRARD: "
             f"acte-de-naissance-fr-grivesnes-guerard, ¶ 2]. Nenio, kio ne estas en la linioj. Konkludon marku per ∴, konjekton "
             f"per ◊? (ekzemple, ke du homoj de la sama nomo kaj vilaĝo estas gefratoj, aŭ ke la infanoj de la domo estis liaj "
             f"lernantoj, kiam neniu linio diras tion), truon per «⚫️: …». Tekston en alia lingvo sekvu ĝia traduko inter rektaj "
             f"krampoj; titolojn de libroj kaj gazetoj kursive.", "",
             f"**La raporto, en du partoj:**", "",
             f"`## 1. La sekcio`: la titolo `### Rilatoj tra la jaroj`, kursiva resumo de du aŭ tri frazoj, poste la alineoj, po unu "
             f"por rilato, kun titolo `**NOMO.**` en ĝia komenco.", "",
             f"`## 2. La fadenoj por la resumo`: por ĉiu rilato, kiun vi skribis, unu frazo sen citaĵoj, kiu diras ĝian kernon "
             f"(«Liajn lastajn 27 jarojn li vivis ĉe la familio Guérard …»), kiel listero `- NOMO: …`.", "",
             f"Poste la linio «Fino.»"]
    open(os.path.join(d, f"S4-BRIEF-{tag}-pt.md"), mode, encoding="utf-8").write("\n".join(brief) + "\n")
    print(f"THROUGHLINES-{tag}.md and S4-BRIEF-{tag}-pt.md: {len(rows)} of {n_all} throughlines: " + ", ".join(
        f"{r[2]} {r[4][0]}–{r[4][-1]}" for r in rows))

def pt_parts(d, tag):
    t = open(os.path.join(d, f"S4-RETURN-{tag}-pt.md"), encoding="utf-8").read()
    sec = re.search(r"## 1\.[^\n]*\n(.*?)(?=\n## 2\.)", t, re.S)
    thr = re.search(r"## 2\.[^\n]*\n(.*?)(?=\nFino\.|\Z)", t, re.S)
    return (sec.group(1).strip() if sec else ""), [l.strip()[2:] for l in (thr.group(1) if thr else "").split("\n") if l.strip().startswith("- ")]

def insert(stem, tag):
    d = os.path.join(G, "smelt", stem)
    p = os.path.join(d, f"S4-RETURN-{tag}.md")
    t = open(p, encoding="utf-8").read()
    sec, _ = pt_parts(d, tag)
    if not sec.startswith("### "): sys.exit("refusing: the return's part 1 has no «### …» section")
    nums = [int(x) for x in re.findall(r"^### (\d+)\. ", t, re.M)]
    # a biography by one writer has its sections unnumbered (2026-12-09, Marignoni and Villanueva at the throughlines pass of
    # the editor's ruling): the section unnumbered too, before «Kie troviĝas la fontoj» as on the periods route
    if nums: sec = re.sub(r"^### ", f"### {max(nums) + 1}. ", sec, count=1)
    at = t.find("\n### Kie troviĝas la fontoj")
    if at < 0: sys.exit("refusing: no «### Kie troviĝas la fontoj» to insert before")
    open(os.path.join(d, f"S4-RETURN-{tag}-before-pt.md"), "x", encoding="utf-8").write(t)
    open(p, "w", encoding="utf-8").write(t[:at] + "\n\n" + sec + "\n" + t[at:])
    print(f"S4-RETURN-{tag}.md: section {max(nums) + 1 if nums else '(unnumbered)'} inserted, {len(re.findall(r'\[L', sec))} citations of his lines "
          f"(the return before it: S4-RETURN-{tag}-before-pt.md)")

# THE ABSTRACT AGAIN, FOR A BIOGRAPHY BY ONE WRITER (2026-12-09, Ezri; the editor's for the throughlines, extended the
# instruction to the rewriting of the gists and summary biographies): the periods route writes a second abstract from its sections' summaries (smelt-periods.py
# --s4-summary --again, --s4-abstract); a biography by one writer has no parts to summarise, so the legilo is given its abstract
# as it stands and the throughlines' sentences, and writes the abstract again carrying them (S4-BRIEF-<tag>-pa.md, one legilo,
# its return S4-RETURN-<tag>-pa.md); --abstract-apply puts it in place of the italic abstract of part (1), the return before it
# kept as S4-RETURN-<tag>-abstract<n>.md.
def _abstract_span(t):
    """(start, end) of the abstract in a one-writer return: the paragraphs after the marks' legend of «## 1.», before its first
    «### »"""
    s = t.find("\n## 1.")
    if s < 0: return None
    # a writer who headed the abstract «### Resumo» (Mac Kenzie, Postnikov): the abstract is under that heading
    r = t.find("\n### Resumo", s)
    first = t.find("\n### ", s)
    if r >= 0 and r == first:
        a = t.find("\n", r + 1) + 1
        nxt = t.find("\n### ", a)
        return (a, nxt) if nxt > a else None
    leg = t.find("⚫️: truo", s)
    a = t.find("\n", leg) + 1 if 0 <= leg < first else t.find("\n", s + 1) + 1
    if first > a and t[a:first].strip(): return (a, first)
    # nothing before the first heading: a writer who headed the abstract with the person's name (Postnikov: «### Fjodor
    # Aleksejeviĉ Postnikov (1872–1952)»), its block wholly italic
    if first >= 0:
        b = t.find("\n", first + 1) + 1
        nxt = t.find("\n### ", b)
        if nxt > b and t[b:nxt].strip().startswith("*"): return (b, nxt)
    return None

def abstract_brief(stem, tag):
    d = os.path.join(G, "smelt", stem)
    if any(re.fullmatch(rf"S4-RETURN-{re.escape(tag)}-p(?:\d+|g)\.md", f) for f in os.listdir(d)):
        sys.exit(f"refusing: {stem} was written in periods: smelt-periods.py {stem} {tag} --s4-summary --again")
    t = open(os.path.join(d, f"S4-RETURN-{tag}.md"), encoding="utf-8").read()
    sp = _abstract_span(t)
    if not sp: sys.exit("refusing: no abstract found in part (1)")
    ab = t[sp[0]:sp[1]].strip()
    _, thr = pt_parts(d, tag)
    if not thr: sys.exit(f"refusing: no throughlines' sentences in S4-RETURN-{tag}-pt.md")
    name = re.search(r"# La biografio de (.*?) \(smelt S4", t)
    # else the gist's heading, which gives the full name (Villanueva's return is headed «S4: la biografio de VILLANUEVA»)
    for g in [os.path.join(d, f"S4-GIST-{tag}-gist1.md"), os.path.join(d, f"S4-GIST-{tag}.md")]:
        if not name and os.path.exists(g):
            name = re.search(r"# La skiza biografio de (.+)", open(g, encoding="utf-8").read())
    name = name.group(1).strip() if name else stem
    out = os.path.join(d, f"S4-BRIEF-{tag}-pa.md")
    with open(out, "x", encoding="utf-8") as fh: fh.write(
        f"# La resumo de la biografio de {name}, denove (smelt S4, {tag}, kun la rilatoj tra la jaroj)\n\n`[tools/smelt-throughlines.py "
        f"--abstract: the abstract of S4-RETURN-{tag}.md and the sentences of S4-RETURN-{tag}-pt.md, part 2.]`\n\n## La briefo\n\n"
        f"Vi verkas la resumon de biografio por esplora projekto pri la historio de la internaciaj helplingvoj. Legu nur ĉi tiun "
        f"briefon: ne rulu ŝelajn komandojn, ne faru retajn serĉojn, ne skribu dosierojn. Via fina mesaĝo estas via raporto. Skribu "
        f"en Esperanto.\n\nSube estas la nuna resumo de la biografio de {name} kaj la rilatoj, kiuj daŭris tra multaj jaroj de lia "
        f"vivo; ili venas el nova sekcio «Rilatoj tra la jaroj» de la biografio, kie ĉiu fakto estas citita. **Verku la resumon "
        f"denove:** ĉio, kion la nuna resumo diras, restas, kaj **ĉiu el la rilatoj aperu**, mallonge, en sia loko laŭ la ordo de "
        f"la vivo; ĝis ĉ. 350 vortoj, en unu ĝis tri alineoj, ĉiu alineo tute kursiva, inter `*…*`, sen etikedo; sen citaĵoj de "
        f"linioj; nenio, kio ne estas sube. Niaj markoj (=, ∴, ◊?) kaj la dubindikoj restas, kie vi transprenas ilian aserton.\n\n"
        f"**La raporto:** nur la alineoj, poste la linio «Fino.»\n\n## La nuna resumo\n\n{ab}\n\n## La rilatoj tra la jaroj\n\n"
        + "\n".join(f"- {x}" for x in thr) + "\n")
    print(f"S4-BRIEF-{tag}-pa.md: the abstract ({len(ab.split())} words) and {len(thr)} throughlines")

def abstract_apply(stem, tag):
    d = os.path.join(G, "smelt", stem)
    p, q = os.path.join(d, f"S4-RETURN-{tag}.md"), os.path.join(d, f"S4-RETURN-{tag}-pa.md")
    if not os.path.exists(q): sys.exit(f"refusing: S4-RETURN-{tag}-pa.md is not filed")
    t = open(p, encoding="utf-8").read()
    sp = _abstract_span(t)
    if not sp: sys.exit("refusing: no abstract found in part (1)")
    new = [l for l in open(q, encoding="utf-8").read().split("\nFino.")[0].split("\n") if l.strip() and not l.startswith(("#", "`["))]
    if not new: sys.exit("refusing: the return holds no abstract")
    keep = next(f"S4-RETURN-{tag}-abstract{n}.md" for n in range(1, 99) if not os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-abstract{n}.md")))
    with open(os.path.join(d, keep), "x", encoding="utf-8") as fh: fh.write(t)
    old = t[sp[0]:sp[1]]
    open(p, "w", encoding="utf-8").write(t[:sp[0]] + "\n" + "\n\n".join(new) + "\n" + t[sp[1]:])
    print(f"S4-RETURN-{tag}.md: the abstract {len(old.split())} → {sum(len(l.split()) for l in new)} words (the return before it: {keep})")

def check(stem, tag):
    d = os.path.join(G, "smelt", stem)
    t = open(os.path.join(d, f"S4-RETURN-{tag}.md"), encoding="utf-8").read()
    ab = re.search(r"### Resumo\n\n(.*?)\n\n### ", t, re.S)
    ab = ab.group(1) if ab else ""
    gs = sorted(glob.glob(os.path.join(d, f"S4-GIST-{tag}*.md")), key=os.path.getmtime)
    gist = open(gs[-1], encoding="utf-8").read() if gs else ""
    _, thr = pt_parts(d, tag)
    norm = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    miss = 0
    for x in thr:
        name = x.split(":", 1)[0].strip()
        key = norm(name.split()[-1])
        a, g = key in norm(ab), key in norm(gist)
        miss += (not a) + (not g)
        print(f"{name}: abstract {'yes' if a else 'MISSING'}, gist {'yes' if g else 'MISSING'}" + (f" ({os.path.basename(gs[-1])})" if gs else ""))
    print(f"{stem} {tag}: {len(thr)} throughlines, {miss} missing")

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 2: sys.exit(__doc__)
    if "--insert" in sys.argv: insert(*a)
    elif "--check" in sys.argv: check(*a)
    elif "--abstract" in sys.argv: abstract_brief(*a)
    elif "--abstract-apply" in sys.argv: abstract_apply(*a)
    else: write_list(*a)
