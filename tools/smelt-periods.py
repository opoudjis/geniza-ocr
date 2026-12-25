#!/usr/bin/env python3
"""Smelt S3 in periods, for a profile too large for one episode reader (the smelt runbook, S3, «A reader's limit», the
second lever; the editor, 2026-10-17 12:3x).

    tools/smelt-periods.py <stem> <tag> [--target 150] [--dry-run]   the period inputs and briefs
    tools/smelt-periods.py <stem> <tag> --general                   the last part's brief, after the period returns
    tools/smelt-periods.py <stem> <tag> --join                      the parts' returns joined as S3-RETURN-<tag>.md

Run after `smelt-s2-prep.py <tag> <stem>=<NAME> --episodes --kinded-only`, on its S3-INPUT, S3-SINGLES and S3-BRIEF.
The design agreed 2026-10-16 (the runbook, S3): the tool's groups are formed over the whole profile first and never cut;
each item (G, U, K, N) goes to the period of its earliest dated line (a guess counts: «divene ≥ 1920»); a line in no
group, to the period of its own date; periods are cut between years, at about --target lines each. Each period's reader
also sees, read-only, the lines of other periods dated within a year of its edges or inside it (a span that began
before): it cites them as circumstances, never groups them, never opens an episode with them. Items with no usable date
(«[ĝenerala]», «[sen dato]» without a guess) go to a general part, read last, with the period readers' episode titles
(--general). Numbers: part k numbers its episodes from E(100k+1) and its new groups from G(1000k+1); the general part
from E8001 and G80001 (2026-12-03: E901 and G9001 are a ninth part's too); the tool's G and U keep theirs. Writes S3-INPUT-<tag>-p<k>.md, S3-BRIEF-<tag>-p<k>.md (k = 1…,
and «g»); refuses a part whose return is filed. --join writes S3-RETURN-<tag>.md, create-only, each of the five
sections the parts' in order, so that smelt-view.py and the S4 brief read it as one return. Ezri, 2026-10-17."""
import argparse, collections, os, re, sys
import smelt_parts    # the three parts, for --s4-gist (2026-10-22)
import smelt_pieces   # the S4 writers write their parts in pieces (2026-10-30)
ROOT =os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
YEAR = re.compile(r"\b(1[6-9]\d\d|20\d\d)\b")
ITEM = re.compile(r"^- \*\*([GUKN])(\d+)\*\*")
REF = re.compile(r"\bL(\d+)\b")

_SRC = {}
def source_year(l):
    """The year of the line's source, from the harvest's own source_info (cached)."""
    if not _SRC:
        import importlib.util
        spec = importlib.util.spec_from_file_location("hf", os.path.join(ROOT, "tools", "harvest-facts.py"))
        m = importlib.util.module_from_spec(spec); saved, sys.argv = sys.argv, ["x"]
        try: spec.loader.exec_module(m)
        finally: sys.argv = saved
        _SRC["hf"] = m
    ps = l.split(" · ")
    loc = next((p for p in ps if re.search(r", (?:PDF|¶|p\.) ?\d", p)), "")
    try: return _SRC["hf"].source_info(loc)[1] if loc else None
    except Exception: return None

def line_year(l):
    """The year that places a profile line in a period: its date, or the lower end of its guess; None for «[ĝenerala]»,
    no year, an upper bound alone («≤ 1998»: it places nothing), or a page guess that is only the source's own year
    (2026-10-17, De Beaufront part 3: Jossinet's lines on 1890s acts guessed «≤ 1998», «ĉ. 1998 laŭ la paĝo» from his own
    judgements dated 1998 beside them, and so read in the period 1959–2022)."""
    m = re.match(r"^- \$\$\$ .*? \$\$\$(?: \([^)]*\))? (.*?) · ", l)
    if not m or "ĝenerala" in m.group(1): return None
    d = m.group(1)
    if "divene" in d:
        lo = [int(y) for y in re.findall(r"(?:≥|ĉ\.)\s*(\d{4})", d)]
        bare = re.search(r"divene (\d{4})\b", d)
        if bare: lo.append(int(bare.group(1)))
        if not lo: return None
        if "laŭ la paĝo" in d and set(int(y) for y in YEAR.findall(d)) == {source_year(l)}: return None
        return min(lo)
    ys = [int(y) for y in YEAR.findall(d)]
    return min(ys) if ys else None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("stem"); ap.add_argument("tag")
    ap.add_argument("--target", type=int, default=150); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--general", action="store_true"); ap.add_argument("--join", action="store_true")
    ap.add_argument("--bounds", help="the periods as «1855-1904,1905-1950,…», to keep an earlier split")
    ap.add_argument("--only", help="write only these parts («3,g»): the others stand as read")
    ap.add_argument("--s4", action="store_true", help="S4 in periods: a writer's brief for each part, after all the parts' S3 returns")
    ap.add_argument("--name", help="with --s4: the person as the biography names them («Louis de Beaufront»)")
    ap.add_argument("--witness-fold", action="store_true", help="with --s4: an agreeing group's further witnesses folded into one line (T1; read from sys.argv below; registered 2026-12-22)")
    ap.add_argument("--no-anticipation", action="store_true", help="with --s4: without the S4-ANTICIPO files (read from sys.argv below; registered 2026-12-22)")
    ap.add_argument("--s4-summary", action="store_true", help="the brief for the abstract, from the sections' summaries, after the parts' S4 returns")
    ap.add_argument("--s4-join", action="store_true", help="the parts' S4 returns and the abstract joined as S4-RETURN-<tag>.md")
    ap.add_argument("--again", action="store_true", help="with --s4-summary: a second abstract's brief, -ps2, where the first is filed")
    ap.add_argument("--s4-abstract", action="store_true", help="the second abstract (-ps2) in place of the first in S4-RETURN-<tag>.md")
    ap.add_argument("--s4-gist", action="store_true", help="the brief for the gist biography, from the sections' summaries in their parts")
    ap.add_argument("--s4-g-split", action="store_true", help="after --s4: part g cut by theme into three writers, g1 g2 g3 (2026-12-05)")
    ap.add_argument("--s4-g-merge", action="store_true", help="the filed S4 returns of g1 g2 g3 joined as part g's, for --s4-summary and --s4-join")
    # (2026-12-07, Ezri, smelt batch 7: the S5 gate inside smelt-s2-prep.py, imported below with the argv rebuilt, never saw
    # «--s5-deferred», so a batch of one tag whose first person's S4 was filed stopped its second; passed through here, the
    # gate logs the words as before)
    ap.add_argument("--s5-deferred", help="the editor's words, passed to the S5 gate of smelt-s2-prep.py and logged there")
    ap.add_argument("--without-throughlines", action="store_true", help="with --s4-summary or --s4-gist: go on though tools/smelt-throughlines.py finds throughlines and no -pt return is filed")
    a = ap.parse_args()
    d = os.path.join(G, "smelt", a.stem)
    # THE THROUGHLINES BEFORE THE ABSTRACT AND THE GIST (build debt m4, 2026-12-08; the smelt runbook l. 147: the compressed
    # route's biographies went without them, said they had been omitted in error): refused while they are pending
    if (a.s4_summary and not a.again) or a.s4_gist:
        import importlib.util
        spec_ = importlib.util.spec_from_file_location("st", os.path.join(ROOT, "tools", "smelt-throughlines.py"))
        ST = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(ST)
        ST.refuse_without(a.stem, a.tag, a.without_throughlines)
    if a.s4_g_split:
        if not a.name: sys.exit("refusing: --s4-g-split needs --name")
        return s4_g_split(d, a.stem, a.tag, a.name, a.dry_run)
    if a.s4_g_merge: return s4_g_merge(d, a.tag)
    if a.s4:
        if not a.name: sys.exit("refusing: --s4 needs --name")
        return s4(d, a.stem, a.tag, a.name)
    if a.s4_summary: return s4_summary(d, a.tag, a.again)
    if a.s4_abstract: return s4_abstract(d, a.tag)
    if a.s4_gist: return s4_gist(d, a.tag)
    if a.s4_join: return s4_join(d, a.tag)
    if a.join: return join(d, a.tag)
    if a.general: return general(d, a.tag)
    prof = open(os.path.join(d, f"PROFILE-FROZEN-{a.tag}.md"), encoding="utf-8").read().split("\n")
    year = {i + 1: line_year(l) for i, l in enumerate(prof) if l.startswith("- $$$")}
    inp = open(os.path.join(d, f"S3-INPUT-{a.tag}.md"), encoding="utf-8").read().split("\n")
    brief = open(os.path.join(d, f"S3-BRIEF-{a.tag}.md"), encoding="utf-8").read()
    items, loose, sec = [], [], ""
    for l in inp:
        if l.startswith("## "): sec = l
        m = ITEM.match(l)
        if m: items.append((sec, l, [int(x) for x in REF.findall(l)]))
        elif sec.startswith("## The lines in no group") and REF.search(l): loose += [int(x) for x in REF.findall(l)]
    # each item's year: its earliest dated line; a loose line, its own
    units = [(min((year[n] for n in ns if year.get(n)), default=None), sec, l, ns) for sec, l, ns in items]
    units += [(year.get(n), "## The lines in no group", f"L{n}", [n]) for n in loose]
    dated = sorted((u for u in units if u[0] is not None), key=lambda u: u[0])
    undated = [u for u in units if u[0] is None]
    # periods cut between years, at about --target lines
    years = sorted({u[0] for u in dated}); per_year = {y: set() for y in years}
    for u in dated: per_year[u[0]].update(u[3])
    periods, cur, n = [], [], 0
    for y in years:
        if cur and n + len(per_year[y]) > a.target: periods.append((cur[0], cur[-1])); cur, n = [], 0
        cur.append(y); n += len(per_year[y])
    if cur: periods.append((cur[0], cur[-1]))
    if a.bounds:   # the periods of an earlier split, kept (a part re-split while the others stand)
        periods = [tuple(int(x) for x in b.split("-")) for b in a.bounds.split(",")]
        lost = [u for u in dated if not any(lo <= u[0] <= hi for lo, hi in periods)]
        if lost: sys.exit(f"refusing: {len(lost)} items fall in no period of --bounds (first: {lost[0][2][:80]})")
    parts = [(str(k), lo, hi, [u for u in dated if lo <= u[0] <= hi]) for k, (lo, hi) in enumerate(periods, 1)]
    parts.append(("g", None, None, undated))
    total = len(year)
    only = set(a.only.split(",")) if a.only else None
    for k, lo, hi, us in parts:
        if only and k not in only:   # a part that stands: its items must be the same as when it was written
            p = os.path.join(d, f"S3-INPUT-{a.tag}-p{k}.md")
            had = {l for l in open(p, encoding="utf-8").read().split("\n") if l.startswith("- ")} if os.path.exists(p) else set()
            now_ = {u[2] if u[2].startswith("- ") else f"- {u[2]}" for u in us}
            if now_ - had: sys.exit(f"refusing: part {k} would gain {len(now_ - had)} items it was not given (first: {sorted(now_ - had)[0][:80]}); it cannot stand")
            print(f"part {k}: stands ({len(had - now_)} of its items now go elsewhere)"); continue
        if os.path.exists(os.path.join(d, f"S3-RETURN-{a.tag}-p{k}.md")): sys.exit(f"refusing: S3-RETURN-{a.tag}-p{k}.md is filed")
        own = sorted({x for u in us for x in u[3]})
        ro = [] if k == "g" else sorted(x for x, y in year.items() if y is not None and lo - 1 <= y <= hi + 1 and x not in own)
        out = [f"# S3, part {k} of {a.stem} ({a.tag}): " + (f"the period {lo}–{hi}" if lo else "the lines with no usable date"), "",
               f"`[tools/smelt-periods.py from S3-INPUT-{a.tag}.md: {len(us)} items, {len(own)} lines of {total}; "
               f"{len(ro)} lines of the neighbouring periods to read only. L = the line's number in PROFILE-FROZEN-{a.tag}.md.]`", ""]
        last = None
        for u in us:
            if u[1] != last: out += ["", u[1], ""]; last = u[1]
            out.append(u[2] if u[2].startswith("- ") else f"- {u[2]}")
        out += ["", "## The lines to read only (another period's; cite them as circumstances, never group them)", "",
                ", ".join(f"L{x}" for x in ro) or "(none)"]
        if k == "g":
            para = (f"\n\n**Via parto: la linioj sen uzebla dato** (la smelt-gvidlibro, S3, «A reader's limit», la dua levilo; la "
                    f"redaktoro, 2026-10-17: «build reading by periods»). La profilo estas tro granda por unu legilo, do ĝi estas "
                    f"legata en periodoj; vi legas laste nur la erojn sen uzebla dato («[ĝenerala]», «[sen dato]» sen diveno, diveno "
                    f"nur «≤ …», aŭ diveno laŭ la paĝo, kiu estas nur la jaro de la fonto mem). La daŭraj iras en temajn erojn, laŭ "
                    f"la regulo pri «[ĝenerala]». Ago, kies dato vi povas konkludi el aliaj linioj (∴), iras en la epizodon de "
                    f"sia periodo per «vidu E…» kaj la ∴-dato; se neniu epizodo taŭgas, skribu propran, kun la ∴-dato. La epizodoj de la periodoj, jam skribitaj de aliaj "
                    f"legiloj, estas listigitaj sube: kie via ero apartenas al unu el ili, skribu «vidu E…», ne reskribu ĝin. "
                    f"**Numerado:** viaj epizodoj de E8001, viaj novaj grupoj de G80001; la grupoj de la ilo (G…) kaj la unuopaj U "
                    f"tenas siajn numerojn.\n\n**La epizodoj de la periodoj:** (skribitaj de `--general`, post la revenoj de la periodoj)\n")
        else:
            ki = int(k)
            para = (f"\n\n**Via parto: la periodo {lo}–{hi}** (la smelt-gvidlibro, S3, «A reader's limit», la dua levilo; la "
                    f"redaktoro, 2026-10-17: «build reading by periods»). La profilo estas tro granda por unu legilo, do ĝi estas "
                    f"legata en periodoj. Via enigo donas nur la grupojn, kandidatojn, nomumojn kaj unuopajn U, kies plej frua "
                    f"datita linio falas en {lo}–{hi}, kaj la liniojn sen grupo de tiuj jaroj; la aliajn periodojn legas aliaj "
                    f"legiloj, kaj la erojn sen uzebla dato fina legilo. **Nur por legi:** la linioj sub «The lines to read only» "
                    f"de via enigo apartenas al alia periodo (ĝis unu jaro de viaj limoj): citu ilin kiel cirkonstancojn, sed ne "
                    f"metu ilin en grupon kaj ne komencu epizodon per ili. Daŭron, kiu komenciĝis en via periodo, rekonstruu ĝis "
                    f"ĝia fino, kiel la linioj permesas; daŭron, kiu komenciĝis antaŭe, ne. **Numerado:** viaj epizodoj de "
                    f"E{100 * ki + 1}, viaj novaj grupoj de G{1000 * ki + 1}; la grupoj de la ilo (G…) kaj la unuopaj U tenas siajn "
                    f"numerojn.\n")
        b = brief.replace(f"S3-INPUT-{a.tag}.md", f"S3-INPUT-{a.tag}-p{k}.md")
        if b == brief: sys.exit(f"refusing: S3-BRIEF-{a.tag}.md does not name S3-INPUT-{a.tag}.md")
        b = b.replace("\nFinu la mesaĝon per la linio", para + "\nFinu la mesaĝon per la linio", 1)
        # the period part's report in pieces, as every other S3 and S4 brief (2026-12-08, the smelt runbook's «Reports in pieces»,
        # build debt m7); the reader's pieces joined by smelt_pieces.py join S3-RETURN-<tag>-p<k>.md before --join
        b = smelt_pieces.add(b, os.path.join(d, f"S3-RETURN-{a.tag}-p{k}.md"))
        print(f"part {k}: " + (f"{lo}–{hi}" if lo else "no usable date") + f", {len(us)} items, {len(own)} lines, {len(ro)} to read only" + (" (dry run)" if a.dry_run else ""))
        if a.dry_run: continue
        open(os.path.join(d, f"S3-INPUT-{a.tag}-p{k}.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
        open(os.path.join(d, f"S3-BRIEF-{a.tag}-p{k}.md"), "w", encoding="utf-8").write(b)

def period_parts(d, tag):
    return sorted((f for f in os.listdir(d) if re.fullmatch(rf"S3-RETURN-{re.escape(tag)}-p\d+\.md", f)), key=lambda f: int(re.search(r"-p(\d+)\.md$", f).group(1)))

def general(d, tag):
    briefs = sorted(f for f in os.listdir(d) if re.fullmatch(rf"S3-BRIEF-{re.escape(tag)}-p\d+\.md", f))
    rets = period_parts(d, tag)
    if len(rets) != len(briefs): sys.exit(f"refusing: {len(rets)} period returns filed of {len(briefs)}")
    heads = [l.split(" · ")[0] + " · " + (l.split(" · ")[1] if " · " in l else "")
             for f in rets for l in open(os.path.join(d, f), encoding="utf-8") if re.match(r"^(?:- )?\**E\d+\**(?: \([^)]*\))?:", l)]  # 2026-10-19: «- E301:» (19c p3) was missed
    p = os.path.join(d, f"S3-BRIEF-{tag}-pg.md"); b = open(p, encoding="utf-8").read()
    mark = "(skribitaj de `--general`, post la revenoj de la periodoj)\n"
    if mark not in b: sys.exit("refusing: the general brief has its episode list already")
    open(p, "w", encoding="utf-8").write(b.replace(mark, "\n" + "\n".join(f"- {h.strip().removeprefix('- ')}" for h in heads) + "\n"))
    print(f"S3-BRIEF-{tag}-pg.md: {len(heads)} episode titles from {len(rets)} period returns")

def join(d, tag, files=None, by="smelt-periods.py --join"):
    """The parts' S3 returns joined as S3-RETURN-<tag>.md; `files` and `by` for smelt-compress.py --s3-join, whose parts
    are named S3-RETURN-<tag>-reader-p<k>.md."""
    out_p = os.path.join(d, f"S3-RETURN-{tag}.md")
    if os.path.exists(out_p): sys.exit(f"refusing: S3-RETURN-{tag}.md exists")
    files = files or period_parts(d, tag) + ([f"S3-RETURN-{tag}-pg.md"] if os.path.exists(os.path.join(d, f"S3-RETURN-{tag}-pg.md")) else [])
    if not files: sys.exit("refusing: no part returns filed")
    secs, pre, ne, ng = {k: [] for k in "12345"}, [], 0, 0
    for f in files:
        cur = None
        for l in open(os.path.join(d, f), encoding="utf-8").read().split("\n"):
            m = re.match(r"^## ([1-5])\.", l)
            if m: cur = m.group(1); continue
            if l.startswith("Fino:"):
                mm = re.search(r"(\d+) epizodoj, (\d+) grupoj", l)
                if mm: ne += int(mm.group(1)); ng += int(mm.group(2))
                continue
            if cur: secs[cur].append(l)
            elif l.strip() and not l.startswith("# "): pre.append(l)
    names = {"1": "La epizodoj", "2": "La grupoj", "3": "La kandidatoj kaj la nomumoj", "4": "La linioj en neniu grupo", "5": "La difektoj de la linioj"}
    body = [f"# S3, joined from {len(files)} parts ({', '.join(files)})", "", f"`[tools/{by}]`", ""] + pre
    for k in "12345":
        body += ["", f"## {k}. {names[k]}", ""] + [l for l in secs[k] if l.strip()]
    body += ["", f"Fino: {ne} epizodoj, {ng} grupoj."]
    with open(out_p, "x", encoding="utf-8") as fh: fh.write("\n".join(body) + "\n")
    print(f"S3-RETURN-{tag}.md: {len(files)} parts, {ne} episodes, {ng} groups")

# S4 in periods (the runbook, S3, «A reader's limit»: «S4 in periods too, one writer per period from the joined S3, then
# the summary from the period summaries»; the editor, 2026-10-17 22:2x).
# Each part's writer reads only its part's S3 return and an excerpt of the profile and of the single-line groups (the
# lines its S3 input and return cite), so that no writer reads the whole profile; the undated part writes the thematic
# sections and «Kie troviĝas la fontoj» from every part's «La arkivo»; a last reader writes the abstract from the sections'
# summaries; --s4-join puts them together in the form of one S4 return, for smelt-s4-view.py, smelt-view.py and S5.
FORM_TAIL = ("poste `### La malfermitaj konfliktoj` kaj `### Notoj pri malgravaj malkongruoj`, nur pri via parto, kun «—» se "
             "malplenaj; poste `## 2. Epizodoj kaj linioj ne uzitaj, kaj kial` (kun `### Juĝoj ne uzitaj`), `## 3. Devioj de la "
             "grupoj aŭ epizodoj, kun kaŭzoj`, `## 4. Malklaraĵoj kaj difektoj de la profilo; proponoj por la registro`; kaj la "
             "linio «Fino.».")
EXCERPT = ("**Via profilo estas eltiraĵo:** nur la linioj, kiujn via parto citas, ĉiu kun sia L-numero antaŭe, la numero en la "
           "tuta frosta profilo; citu per tiuj numeroj. Same la unuopaj grupoj: nur tiuj, kiujn via parto citas.")

def part_keys(d, tag):
    """The parts as S3 cut them: 1…n, then g. By their inputs, not their briefs (2026-10-30: the compressed route's
    parts are cut from one S3 return by tools/smelt-compress.py --split-s4, and have no S3 briefs)."""
    ks = [re.search(r"-p(\d+)\.md$", f).group(1) for f in os.listdir(d) if re.fullmatch(rf"S3-INPUT-{re.escape(tag)}-p\d+\.md", f)]
    return sorted(ks, key=int) + ["g"]

def span(d, tag, k):
    m = re.search(r"the period (\d+)–(\d+)", open(os.path.join(d, f"S3-INPUT-{tag}-p{k}.md"), encoding="utf-8").readline())
    return (m.group(1), m.group(2)) if m else None

def months(d, tag, k):
    """A one-year part cut between months (smelt-compress.py --s4-months, 2026-11-10): «monatoj 1–6 …», else «»."""
    m = re.search(r"the period \d+–\d+ \((monatoj [^)]*)\)", open(os.path.join(d, f"S3-INPUT-{tag}-p{k}.md"), encoding="utf-8").readline())
    return m.group(1) if m else ""

S4_LINES_CAP = 250_000   # bytes, the giants plan's cap on a part's S4-LINES (2026-12-17)

def s4(d, stem, tag, name):
    rd = lambda f: open(os.path.join(d, f), encoding="utf-8").read()
    ks = part_keys(d, tag)
    miss = [k for k in ks if not os.path.exists(os.path.join(d, f"S3-RETURN-{tag}-p{k}.md"))]
    if miss: sys.exit(f"refusing: the S3 returns of parts {', '.join(miss)} are not filed")
    frozen = os.path.join(d, f"PROFILE-FROZEN-{tag}.md")
    lines = {i + 1: l for i, l in enumerate(rd(f"PROFILE-FROZEN-{tag}.md").split("\n")) if l.startswith("- $$$")}
    # THE NAMESAKES' LINES OUT (2026-12-22, tools/smelt_namesakes.py; the editor, to the namesake lists feeding the
    # giants' S4): a freeze older than the split into namesakes; the lines the harvest would file under another bearer reach
    # no writer, and each brief names those its S3 return cites
    import smelt_namesakes as SN
    other = SN.others(lines)
    for n in other: del lines[n]
    if other: print(f"  {len(other)} lines of the frozen profile are namesakes': kept from the writers")
    singles = {int(m.group(1)): l for l in rd(f"S3-SINGLES-{tag}.md").split("\n") for m in [re.match(r"^U(\d+): ", l)] if m}
    arkivo = [(k, l.strip()) for k in ks for l in rd(f"S3-RETURN-{tag}-p{k}.md").split("\n") if re.match(r"^(?:- )?\**E\d+\**: La arkivo\b", l)]
    # the lines of every item and episode by its number, from the whole S3 input and all the parts' returns: a part that
    # names a tool group («G4») or another part's episode («vidu E228») gets its lines too (2026-10-17u, De Beaufront
    # B52, B53: G4 of «La arkivo» and E228, E216 came without their lines)
    by_id = {}
    for l in rd(f"S3-INPUT-{tag}.md").split("\n") + [x for k in ks for x in rd(f"S3-RETURN-{tag}-p{k}.md").split("\n")]:
        m = re.match(r"^(?:- )?\**([GUKNE]\d+)\**[:·\s]", l)
        if m: by_id.setdefault(m.group(1), set()).update(int(x) for x in REF.findall(l))
    import importlib.util
    spec = importlib.util.spec_from_file_location("s2", os.path.join(ROOT, "tools", "smelt-s2-prep.py"))
    s2 = importlib.util.module_from_spec(spec)
    # the run's own tag where smelt-s2-prep.py's S5 gate reads it, sys.argv[1], as at the gist's import below (2026-12-08, the
    # smelt runbook's step 7, build debt m6: here argv[1] was the stem, so the gate saw no own tag and a batch of one tag smelted
    # person by person, Mudie then Charles Lemaire, stopped its second person's S4 briefs on its first person's S4)
    deferred = sys.argv[sys.argv.index("--s5-deferred"):][:2] if "--s5-deferred" in sys.argv else []
    argv, sys.argv = sys.argv, [sys.argv[0], tag] + deferred
    try: spec.loader.exec_module(s2)
    finally: sys.argv = argv
    # FABLE'S PROPOSALS 1–5 (2026-10-30, tools/smelt_inputs.py; the editor: he approved proposal 1 together with the mitigation suggested, approved proposals 3 and 4 as obvious choices, approved drafting proposal 2 and building proposal 5): the lines in the short form, each single's U
    # on its line and no S4-SINGLES file, the sources line on the part's lines by siglum, the register cut to the part's
    # names, every file the brief names whole in one Read
    import smelt_inputs as SI
    label = SI.labels(d, tag)
    u_of = {int(m.group(1)): u for u, l in singles.items() for m in [re.search(r"— L(\d+)\s*$", l)] if m}
    def part_text(k):
        return rd(f"S3-RETURN-{tag}-p{k}.md") + "\n" + rd(f"S3-INPUT-{tag}-p{k}.md") + ("\n" + "\n".join(l for _, l in arkivo) if k == "g" else "")
    def lines_of(text):
        us_ = sorted({int(x) for x in re.findall(r"\bU(\d+)\b", text) if int(x) in singles})
        named_ = {n for i in re.findall(r"\b([GKNE]\d+)\b", text) for n in by_id.get(i, ())}
        return {int(x) for x in REF.findall(text + "\n" + "\n".join(singles[u] for u in us_)) if int(x) in lines} | (named_ & set(lines))
    # PART g WITHOUT THE WHOLE PROFILE'S VERDICTS AND DIFEKTOJ (2026-11-10; the editor, to leaving out the lines that
    # only sections 3 and 5 of part g's S3 return bring, Bourlet's part g 1,471 lines; with the mitigation): a line of those
    # sections that reaches no other part's lines stays, so every line reaches some writer; the sections' text stays
    others = set()
    for k in ks:
        if k != "g": others |= lines_of(part_text(k))
    # THE ANTICIPATION (build debt m9, 2026-12-08, tools/smelt_anticipate.py; the smelt runbook's points 2 to 5; the editor,
    # 2026-11-11: the next smelt to anticipate as much of the repair pass as it can): the spine of the whole life, the
    # periodicals' BPEAPE entries, the single-owner register of persons and bodies, the episodes other parts own;
    # --no-anticipation leaves them out
    import smelt_anticipate as SA
    antic = "--no-anticipation" not in sys.argv
    def part_name(pk):
        sp_ = span(d, tag, pk) if pk != "g" else None
        return f"parto {pk}, {sp_[0]}–{sp_[1]}" if sp_ else ("la tema parto" if pk == "g" else f"parto {pk}")
    if antic:
        spine_txt = SA.spine(lines, name)
        part_ls = [(pk, lines_of(part_text(pk))) for pk in ks]
        own = SA.owners(part_ls, lines, name)
        eps = {pk: SA.episodes(rd(f"S3-RETURN-{tag}-p{pk}.md")) for pk in ks}
    for k in ks:
        if os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-p{k}.md")): sys.exit(f"refusing: S4-RETURN-{tag}-p{k}.md is filed")
        ret = f"S3-RETURN-{tag}-p{k}.md"
        text = rd(ret) + "\n" + rd(f"S3-INPUT-{tag}-p{k}.md") + ("\n" + "\n".join(l for _, l in arkivo) if k == "g" else "")
        us = sorted({int(x) for x in re.findall(r"\bU(\d+)\b", text) if int(x) in singles})
        named = {n for i in re.findall(r"\b([GKNE]\d+)\b", text) for n in by_id.get(i, ())}
        ls = sorted({int(x) for x in REF.findall(text + "\n" + "\n".join(singles[u] for u in us)) if int(x) in lines} | (named & set(lines)))
        if k == "g":
            lean = re.sub(r"(?ms)^## 3\..*?(?=^## 4\.)", "", re.sub(r"(?ms)^## 5\..*?(?=^## 6\.)", "", text))
            red = lines_of(lean); back = (set(ls) - red) - others
            print(f"  part g: {len(ls)} lines; {len(set(ls) - red - back)} of sections 3 and 5 left out (each in another part's lines), "
                  f"{len(back)} kept (in no other part's lines)")
            ls = sorted(red | back)
        sp = span(d, tag, k) if k != "g" else None
        what = f"the period {sp[0]}–{sp[1]}" if sp else "the lines with no usable date, and every part's «La arkivo»"
        lp = os.path.join(d, f"S4-LINES-{tag}-p{k}.md")
        # THE SALE NOTICES FOLDED (2026-11-10, tools/smelt_fold.py; the editor: approved, as a general
        # optimisation): a work's notices of sale one line, every L kept to cite
        import smelt_fold
        # T1, THE WITNESS FOLD (2026-12-17; the editor to precision-only dates;
        # tools/smelt_witness.py): --witness-fold folds an agreeing tool group's further witnesses into one stub line under
        # the kept line, written to S4-WITNESS-‹tag›-p‹k›.tsv, and --s4-join widens every citation of the kept line
        wmap = {}
        if "--witness-fold" in sys.argv:
            import smelt_witness as SW
            ls, wmap = SW.fold(ls, lines.get, SW.groups_of(os.path.join(d, f"S3-COMPRESSED-{tag}.md")))
            with open(os.path.join(d, f"S4-WITNESS-{tag}-p{k}.tsv"), "w", encoding="utf-8") as fh:
                fh.write("# smelt-periods.py --s4 --witness-fold: kept L, then its folded witnesses (smelt_witness.py)\n")
                for kk, vv in sorted(wmap.items()): fh.write(f"{kk}\t{','.join(map(str, vv))}\n")
            print(f"  part {k}: witness fold, {sum(len(v) for v in wmap.values())} lines folded under {len(wmap)} kept")
        ents = smelt_fold.fold(ls, lines.get)
        if smelt_fold.DOUBLES: ents = smelt_fold.doubles(ents, lines.get, label)
        def one(e):
            if e[0] == "line": return SI.short(e[1], lines[e[1]], label.get(e[1]), u_of.get(e[1]) if u_of.get(e[1]) in us else None)
            if e[0] == "fold": return smelt_fold.folded_line(e[2], lines.get)
            n0 = e[1][0]; s = SI.short(n0, lines[n0], label.get(n0), u_of.get(n0) if u_of.get(n0) in us else None)
            return ", ".join(f"L{n}" for n in e[1]) + f" (faldite de ilo: la sama fakto el {len(e[1])} ekzempleroj de la verko){s[s.index(':'):]}"
        body = []
        for e in ents:
            body.append(one(e))
            if wmap and e[0] == "line" and e[1] in wmap: body.append(SW.stub(e[1], wmap[e[1]], label))
        nd = sum(len(e[1]) for e in ents if e[0] == "double")
        nf = sum(len(e[2]) for e in ents if e[0] == "fold"); gf = sum(1 for e in ents if e[0] == "fold")
        fnote = (f"; {nf} notices of sale folded into {gf} lines by tools/smelt_fold.py, each listing all its L, to cite" if nf else "")
        fnote += (f"; {nd} lines given twice by two copies of a work, one line each pair" if nd else "")
        open(lp, "w", encoding="utf-8").write(
            f"# S4, part {k} of {stem} ({tag}): the profile's lines for {what}\n\n`[tools/smelt-periods.py --s4: the {len(ls)} lines "
            f"of PROFILE-FROZEN-{tag}.md that S3-INPUT-{tag}-p{k}.md and {ret} cite, directly or by their single-line groups; "
            f"each headed by its L, its number in the whole frozen profile, and a single-line group's U; in the short form "
            f"(tools/smelt_inputs.py){fnote}.]`\n\n" + "\n".join(body) + "\n")
        # THE S4-LINES CAP (2026-12-17; the giants plan, smelt/GIANTS-PLAN-2026-12-15.md (d): «--split-s4: a cap of about 250 KB on
        # a part's S4-LINES … --s4-g-split by default above the cap»; the editor asked for Fable’s recommendations on
        # the very large smelts to be implemented): a part over the cap is said, with its remedy; nothing is cut here, since the cut
        # of part g needs --name and the editor's plan, and a period's needs --bounds
        _sz = os.path.getsize(lp)
        if _sz > S4_LINES_CAP:
            print(f"  OVER THE S4-LINES CAP: part {k}, {_sz:,} bytes against {S4_LINES_CAP:,}: "
                  + ("run --s4-g-split --name … (three writers, g1 g2 g3)" if k == "g" else "cut the period smaller (--bounds) or the month parts, and rerun --s4 --only"))
        rp, nk, na = SI.register("\n".join(body) + "\n" + rd(ret), os.path.join(d, f"NAMES-REGISTER-{tag}-p{k}.tsv"))
        b, _, _ = s2.s4_body(stem, name, frozen, SI.paths(SI.for_reader(lp)), SI.paths(SI.for_reader(os.path.join(d, ret))), None,
                             short=True, fontoj_block=SI.sources(ls, lines.get, label), registro=rp, on_lines=True)
        why = "(la smelt-gvidlibro, S4 en periodoj; la redaktoro, 2026-10-17)"
        if sp:
            mo = months(d, tag, k)
            mo_h = f", {mo}" if mo else ""
            mo_t = f" ({mo}; la aliajn monatojn de {sp[0]} verkas alia verkanto)" if mo else ""
            para = (f"\n\n**Via parto: la periodo {sp[0]}–{sp[1]}{mo_h}** {why}. La biografio estas tro granda por unu verkanto, do ĝi estas "
                    f"verkata en partoj: vi verkas nur la sekciojn de la periodo {sp[0]}–{sp[1]}{mo_t}, el la epizodoj kaj grupoj de via "
                    f"parto. Aliaj verkantoj verkas la aliajn periodojn kaj la temajn sekciojn (la eroj sen uzebla dato, kun «Kie "
                    f"troviĝas la fontoj»); la ĝenerala resumo estas verkata poste, el la resumoj de la sekcioj. {EXCERPT} Linio, kiun "
                    f"via epizoda legilo havis «nur por legi», estas cirkonstanco, ne fakto de via sekcio. **Ne verku** la ĝeneralan "
                    f"resumon, la linion de ŝlosilo, nek «Kie troviĝas la fontoj». **Ĉiu sekcio komenciĝas per sia resumo de la "
                    f"periodo** (la biografio estas longa). **La formo de via raporto, ĝuste ĉi tiu, ĉar ilo kunmetas la partojn:** "
                    f"`## 1. La biografio de la periodo`; por ĉiu sekcio `### Titolo (jaroj)`, sen numero, kun la kursiva resumo, la "
                    f"alineoj kaj la notoj; {FORM_TAIL}")
        else:
            para = (f"\n\n**Via parto: la temaj sekcioj** {why}. La biografio estas tro granda por unu verkanto, do ĝi estas verkata "
                    f"en partoj: aliaj verkantoj verkas la sekciojn de la periodoj; vi verkas (a) la temajn sekciojn, el la epizodoj kaj "
                    f"grupoj de via parto, la eroj sen uzebla dato (laŭ la regulo pri «[ĝenerala]»: portreto, deveno, verkoj kaj "
                    f"similaj), kaj (b) la sekcion «Kie troviĝas la fontoj», el ĉiuj eroj «La arkivo» de la partoj, listigitaj sube. "
                    f"Kie via epizodo diras «vidu E…» de alia periodo, la fakto apartenas al tiu periodo: ne reverku ĝin. La ĝenerala "
                    f"resumo estas verkata poste, el la resumoj de la sekcioj. {EXCERPT} **Ne verku** la ĝeneralan resumon nek la linion "
                    f"de ŝlosilo. **Ĉiu tema sekcio komenciĝas per sia kursiva resumo**, kiel la sekcioj de la periodoj. **La formo de "
                    f"via raporto, ĝuste ĉi tiu, ĉar ilo kunmetas la partojn:** `## 1. La temaj sekcioj`; por ĉiu sekcio `### Titolo`, "
                    f"sen numero, kun la kursiva resumo, la alineoj kaj la notoj; poste `### Kie troviĝas la fontoj`; {FORM_TAIL}"
                    f"\n\n**La eroj «La arkivo» de la partoj:**\n\n" + "\n".join(f"- (parto {pk}) {l}" for pk, l in arkivo))
        if "\n**La raporto:**" not in b: sys.exit("refusing: the S4 template has no «**La raporto:**»")
        gone = {n: other[n] for n in ({int(x) for x in REF.findall(text + "\n" + "\n".join(singles[u] for u in us))} | named) if n in other}
        if gone:
            para += SN.para(gone, name); print(f"  part {k}: {len(gone)} namesakes' lines named in the brief")
        if antic:
            # (not SA.bpeape: its titles do not key the periodicals, «Germana Esperantisto» took the Bystřice supplement of
            # 1902-1903 for the journal of 1905-1914; m9's point 3 waits on a table from periodical to BPEAPE entry)
            blocks = [x for x in (spine_txt, SA.owners_text(own.get(k, ({}, {})), part_name),
                                  SA.elsewhere(k, eps, set(ls), text, by_id, part_name)) if x]
            # in a file of their own, named in the brief (the first test: in the brief they put it past one Read, 30,000
            # characters, for 12 of Mudie's 13 parts; the brief's other files are read whole the same way)
            if blocks:
                ap = os.path.join(d, f"S4-ANTICIPO-{tag}-p{k}.md")
                open(ap, "w", encoding="utf-8").write(
                    f"# La anticipo por parto {k} de {stem} ({tag})\n\n`[tools/smelt-periods.py --s4, tools/smelt_anticipate.py (build debt "
                    f"m9): the spine of the whole life, the periodicals in BPEAPE, the persons and bodies by their first part, the "
                    f"episodes other parts own.]`\n\n" + "\n\n".join(blocks) + "\n")
                para += (f"\n\n**La anticipo** (la redaktoro, 2026-11-11: la smelt antaŭvidu kiom eble plej multe de la ripara pasxo): "
                         f"legu ankaŭ `{SI.paths(SI.for_reader(ap))}` — la spino de la tuta vivo, "
                         f"la personoj kaj korpoj laŭ la parto de ilia unua mencio, kaj la epizodoj, kiujn aliaj partoj rakontas — kaj "
                         f"obeu ĝiajn regulojn: truo nur por tio, kion nek la spino nek viaj linioj donas; priskribo nur ĉe la unua mencio; "
                         f"ne rerakontu epizodon de alia parto, referu al ĝi.").replace("pasxo", "paŝo")
            print(f"  part {k}: the anticipation, {sum(len(x) for x in blocks):,} characters in {len(blocks)} blocks → S4-ANTICIPO-{tag}-p{k}.md")
        if k == [x for x in ks if x != "g"][-1]:
            # THE MEMORO ROWS to the last period's part (not «g», the themes), where the life ends and the afterlife is told (2026-12-15, build debt
            # of 2026-12-09 paid, tools/smelt_memoro.py)
            import smelt_memoro
            mp = smelt_memoro.write(stem, d, tag)
            if mp:
                para += smelt_memoro.para(mp, name)
                print(f"  part {k}: the memoro rows → {os.path.basename(mp)}, named in the brief")
        b = b.replace("\n**La raporto:**", para + "\n\n**La raporto:**", 1)
        head = (f"# La biografio de {name} (smelt S4, {tag}, part {k})\n\n`[tools/smelt-periods.py --s4, from "
                f"ocr/method/BIOGRAPHY-BRIEF-TEMPLATE-EO-2026-10-14.md on {ret}, S4-LINES-{tag}-p{k}.md and NAMES-REGISTER-{tag}-p{k}.tsv.]`\n\n")
        # the writer writes its part in pieces (smelt_pieces.py; the pilot, 2026-10-30: three readers cut off at their output limit)
        b = smelt_pieces.add(b, os.path.join(d, f"S4-RETURN-{tag}-p{k}.md"))
        bp = os.path.join(d, f"S4-BRIEF-{tag}-p{k}.md")
        open(bp, "w", encoding="utf-8").write(head + b)
        big = [os.path.basename(p) for p in (bp, rp) if os.path.getsize(p) > SI.CUT * 1.1]
        print(f"part {k}: {what}; {len(ls)} lines" + (f" ({nf} notices of sale folded into {gf})" if nf else "") + f", {len(us)} single-line groups on their lines, register {nk} of {na} rows → "
              f"S4-BRIEF-{tag}-p{k}.md" + (f"; over one Read: {', '.join(big)}" if big else ""))

# PART g CUT BY THEME (2026-12-05, Ezri, smelt batch 10; the editor, a split of part g before its
# writer, before the tool was written he asked whether any thematic links could be used to split up the undated lines, then chose option 3). De Beaufront's part g was to read 1.17 MB (2,000 undated lines), four times any writer before it.
# After --s4, three writers on part g's own S4-LINES and S3 return, each its theme: g1 the person (name, origin, character,
# status, health, death …) and what was said of him (judgements, interpretations, claims, historiography), with «Kie
# troviĝas la fontoj»; g2 the undated acts and relations (meetings, conflicts, foundings, agreements, propaganda …); g3 the
# undated works. A line goes by its kind; an episode of part g's S3 by its title (the acts' words first, then the works',
# else the person's; «La arkivo» to g1); each writer also gets every line its episodes cite, and every row of the S3 return
# (group, candidate, difekto, chronology item) that cites one of its lines. --s4-g-merge joins the three returns as
# S4-RETURN-<tag>-pg.md, in part g's form, so --s4-summary and --s4-join read part g as before.
G_KINDS = {"1": {"nomo", "deveno", "karaktero", "profesio", "morto", "naskiĝo", "loĝado", "familio", "edziĝo", "religio",
                 "aspekto", "influo", "rilato", "edukado", "sano", "aperoj", "samnomo", "alia", "civito", "postmorto",
                 "registro", "studo", "honoro", "juĝo", "interpreto", "historiografio", "aserto", "financo"},
           "3": {"verko", "eldono", "traduko", "recenzo", "anonco"}}
G_THEMES = {"1": ("la persono kaj kion oni diris pri li", "la persono (nomo, deveno, familio, formado, karaktero, statuso, "
                  "profesio, loĝado, sano, morto) kaj la juĝoj, interpretoj, asertoj kaj historiografio pri li"),
            "2": ("liaj agoj kaj rilatoj sen dato", "liaj agoj kaj rilatoj sen uzebla dato: renkontoj, konfliktoj (ankaŭ kun "
                  "Bourlet), fondoj, interkonsentoj, propagando, aliĝoj kaj foriroj, oficoj, prelegoj, vojaĝoj, korespondado"),
            "3": ("liaj verkoj sen dato", "liaj verkoj sen uzebla dato (verkoj, eldonoj, tradukoj, recenzoj, anoncoj)")}

def g_plan(d, tag):
    """A PLAN OF CHAPTERS for a part g too large for three writers (2026-12-22, De Beaufront's, 2.7 MB to read, 88 episodes that already
    run in chapters): S4-G-PLAN-<tag>.tsv, a row a writer: its number, a short title, what it covers, its episodes («E8001-E8014,E8088»),
    the kinds of the lines no episode cites, and (optional) a pattern for the titles of the other parts' undated episodes, tried in the
    order of the rows, number 1 where none fits. A line goes with the episodes that cite it, and by its kind only where none does.
    Returns (themes, episode -> number, kind -> number), or None. «La arkivo» belongs to number 1, as with the three."""
    f = os.path.join(d, f"S4-G-PLAN-{tag}.tsv")
    if not os.path.exists(f): return None
    th, ep, kd, rx = {}, {}, {}, {}
    for l in open(f, encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) < 5 or l.startswith("#"): continue
        th[c[0]] = (c[1], c[2])
        for r in c[3].split(","):
            a, _, b = r.strip().partition("-")
            for n in range(int(a[1:]), int((b or a)[1:]) + 1): ep[f"E{n}"] = c[0]
        for k in c[4].split(","): kd[k.strip()] = c[0]
        if len(c) > 5 and c[5].strip(): rx[c[0]] = c[5].strip()
    if "".join(th) != "123456789"[:len(th)]: sys.exit(f"refusing: {os.path.basename(f)}: the numbers must run 1, 2, 3 …")
    return th, ep, kd, rx

def g_theme_of_title(t):
    if re.search(r"arkivo", t, re.I): return "1"
    if re.search(r"Bourlet|konflikt|malamik|rivalec|polemik|korespond|prelego|vojaĝ|\bEroj\b|agoj|renkont|fond", t, re.I): return "2"
    if re.search(r"verk|eldon|traduk", t, re.I): return "3"
    return "1"

def s4_g_split(d, stem, tag, name, dry=False):
    plan = g_plan(d, tag); G_THEMES = plan[0] if plan else globals()["G_THEMES"]; KS = "".join(G_THEMES)
    rd = lambda f: open(os.path.join(d, f), encoding="utf-8").read()
    for f in (f"S4-LINES-{tag}-pg.md", f"S3-RETURN-{tag}-pg.md", f"S4-BRIEF-{tag}-pg.md"):
        if not os.path.exists(os.path.join(d, f)): sys.exit(f"refusing: {f} is missing (run --s4 first)")
    if os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-pg.md")): sys.exit(f"refusing: S4-RETURN-{tag}-pg.md is filed")
    for k in KS:
        if os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-pg{k}.md")): sys.exit(f"refusing: S4-RETURN-{tag}-pg{k}.md is filed")
    frozen = os.path.join(d, f"PROFILE-FROZEN-{tag}.md")
    lines = {i + 1: l for i, l in enumerate(rd(f"PROFILE-FROZEN-{tag}.md").split("\n")) if l.startswith("- $$$")}
    singles = {int(m.group(1)): l for l in rd(f"S3-SINGLES-{tag}.md").split("\n") for m in [re.match(r"^U(\d+): ", l)] if m}
    ks = part_keys(d, tag)
    arkivo = [(k, l.strip()) for k in ks for l in rd(f"S3-RETURN-{tag}-p{k}.md").split("\n") if re.match(r"^(?:- )?\**E\d+\**: La arkivo\b", l)]
    # the S4-LINES of part g, entry by entry (a folded entry lists several L), each entry's theme by its kind
    head_l, ents = [], []
    for l in rd(f"S4-LINES-{tag}-pg.md").split("\n"):
        if re.match(r"^\s*(?:- )?\**L\d+", l):
            m = re.search(r"\{([a-zĉĝĥĵŝŭ]+)", l); kd = m.group(1) if m else ""
            ents.append((l, {int(x) for x in REF.findall(l.split(":")[0])}, (plan[2].get(kd, "1") if plan else next((t for t, s in G_KINDS.items() if kd in s), "2"))))
        elif not ents: head_l.append(l)
    g_all = {n for _, ns, _ in ents for n in ns}
    # the ids of part g's S3 return and of the whole S3 input, to their lines
    s3 = rd(f"S3-RETURN-{tag}-pg.md")
    by_id = {}
    for l in rd(f"S3-INPUT-{tag}.md").split("\n") + s3.split("\n"):
        m = re.match(r"^(?:- )?\**([GUKNE]\d+)\**[:·\s]", l)
        if m: by_id.setdefault(m.group(1), set()).update(int(x) for x in REF.findall(l))
    for u, l in singles.items(): by_id.setdefault(f"U{u}", set()).update(int(x) for x in REF.findall(l))
    cites = lambda l: ({int(x) for x in REF.findall(l)} | {n for i in re.findall(r"\b([GUKNE]\d+)\b", l) for n in by_id.get(i, ())}) & g_all
    # the S3 return by sections; section 1's episodes by title
    secs = re.split(r"(?m)^(## .*)$", s3)
    pre, parts = secs[0], [(secs[i], secs[i + 1]) for i in range(1, len(secs), 2)]
    ep_theme = {}
    for h, body in parts:
        if h.startswith("## 1."):
            for l in body.split("\n"):
                m = re.match(r"^(?:- )?\**(E\d+)\**: ([^·]*)", l)
                if m: ep_theme[m.group(1)] = (plan[1].get(m.group(1)) or next((k for k, r in plan[3].items() if re.search(r, m.group(2), re.I)), "1")) if plan else g_theme_of_title(m.group(2))
    if plan:   # a line goes with the episodes that cite it; by its kind only where none does
        cited = {n for h, body in parts if h.startswith("## 1.") for l in body.split("\n") if re.match(r"^(?:- )?\**(E\d+)\**:", l) for n in cites(l)}
        ents = [(l, ns, "" if ns & cited else t) for l, ns, t in ents]
    import importlib.util
    spec = importlib.util.spec_from_file_location("s2", os.path.join(ROOT, "tools", "smelt-s2-prep.py"))
    s2 = importlib.util.module_from_spec(spec)
    # smelt-s2-prep.py's S5 gate reads the run's own tag from sys.argv[1]; here that is the stem, so the batch's own S4
    # returns, filed by now, stopped it: the tag is put there for the import
    deferred = sys.argv[sys.argv.index("--s5-deferred"):][:2] if "--s5-deferred" in sys.argv else []
    argv, sys.argv = sys.argv, [sys.argv[0], tag] + deferred
    try: spec.loader.exec_module(s2)
    finally: sys.argv = argv
    import smelt_inputs as SI
    label = SI.labels(d, tag)
    for k in KS:
        own = {n for _, ns, t in ents if t == k for n in ns}
        for h, body in parts:
            if h.startswith("## 1."):
                for l in body.split("\n"):
                    m = re.match(r"^(?:- )?\**(E\d+)\**:", l)
                    if m and ep_theme.get(m.group(1)) == k: own |= cites(l)
        out_secs = []
        for h, body in parts:
            keep = []
            for l in body.split("\n"):
                m = re.match(r"^(?:- )?\**(E\d+)\**:", l)
                if h.startswith("## 1.") and m: ok = ep_theme.get(m.group(1)) == k
                elif REF.search(l) or re.search(r"\b[GUKNE]\d+\b", l): ok = bool(cites(l) & own)   # a row that cites lines
                else: ok = True   # headings, table heads, notes, blank lines
                if ok: keep.append(l)
            out_secs.append(h + "\n".join(keep))
        ret = f"S3-RETURN-{tag}-pg{k}.md"
        ret_text = pre.replace("part g of", f"part g{k} ({G_THEMES[k][0]}) of") + "".join("\n" + s if not s.startswith("\n") else s for s in out_secs)
        body = [l for l, ns, t in ents if ns & own]
        ls = sorted({n for l, ns, t in ents if ns & own for n in ns})
        lp = os.path.join(d, f"S4-LINES-{tag}-pg{k}.md")
        size = len("\n".join(body).encode()) + len(ret_text.encode())
        print(f"part g{k} ({G_THEMES[k][0]}): {len(body)} lines of part g's {len(ents)}, "
              f"{sum(1 for e in ep_theme.values() if e == k)} episodes, S4-LINES and S3 return {size:,} bytes" + (" (dry run)" if dry else ""))
        if dry: continue
        open(os.path.join(d, ret), "x", encoding="utf-8").write(ret_text)
        open(lp, "x", encoding="utf-8").write("\n".join(head_l).replace("part g of", f"part g{k} of") .rstrip() +
            f"\n\n`[tools/smelt-periods.py --s4-g-split: the lines of S4-LINES-{tag}-pg.md of the theme «{G_THEMES[k][0]}», and every line "
            f"its episodes cite.]`\n\n" + "\n".join(body) + "\n")
        rp, nk, na = SI.register("\n".join(body) + "\n" + ret_text, os.path.join(d, f"NAMES-REGISTER-{tag}-pg{k}.tsv"))
        b, _, _ = s2.s4_body(stem, name, frozen, SI.paths(SI.for_reader(lp)), SI.paths(SI.for_reader(os.path.join(d, ret))), None,
                             short=True, fontoj_block=SI.sources(ls, lines.get, label), registro=rp, on_lines=True)
        others = "; ".join(f"g{j}: {G_THEMES[j][1]}" for j in KS if j != k)
        para = (f"\n\n**Via parto: la temaj sekcioj, unu el {len(KS)} temoj — {G_THEMES[k][1]}** (la smelt-gvidlibro, S4 en periodoj; la "
                f"eroj sen uzebla dato estas tro multaj por unu verkanto, do ili estas dividitaj laŭ temo; la redaktoro, 2026-12-05). "
                f"Aliaj verkantoj verkas la sekciojn de la periodoj kaj la aliajn temojn ({others}). Vi verkas la temajn sekciojn de "
                f"via temo, el la epizodoj kaj grupoj de via parto (laŭ la regulo pri «[ĝenerala]»). Linio de alia temo, kiun via "
                f"epizodo citas, estas cirkonstanco de via sekcio, ne sekcio propra. Kie via epizodo diras «vidu E…» de alia periodo, "
                f"la fakto apartenas al tiu periodo: ne reverku ĝin. La ĝenerala resumo estas verkata poste, el la resumoj de la "
                f"sekcioj. {EXCERPT} **Ne verku** la ĝeneralan resumon nek la linion de ŝlosilo"
                + (", nek «Kie troviĝas la fontoj» (ĝin verkas g1)" if k != "1" else "") +
                f". **Ĉiu tema sekcio komenciĝas per sia kursiva resumo**, kiel la sekcioj de la periodoj. **La formo de via raporto, "
                f"ĝuste ĉi tiu, ĉar ilo kunmetas la partojn:** `## 1. La temaj sekcioj`; por ĉiu sekcio `### Titolo`, sen numero, kun "
                f"la kursiva resumo, la alineoj kaj la notoj; "
                + ("poste `### Kie troviĝas la fontoj`, el ĉiuj eroj «La arkivo» de la partoj, listigitaj sube; " if k == "1" else "")
                + FORM_TAIL
                + ("\n\n**La eroj «La arkivo» de la partoj:**\n\n" + "\n".join(f"- (parto {pk}) {l}" for pk, l in arkivo) if k == "1" else ""))
        if "\n**La raporto:**" not in b: sys.exit("refusing: the S4 template has no «**La raporto:**»")
        b = b.replace("\n**La raporto:**", para + "\n\n**La raporto:**", 1)
        hd = (f"# La biografio de {name} (smelt S4, {tag}, part g{k})\n\n`[tools/smelt-periods.py --s4-g-split, from "
              f"ocr/method/BIOGRAPHY-BRIEF-TEMPLATE-EO-2026-10-14.md on {ret}, S4-LINES-{tag}-pg{k}.md and NAMES-REGISTER-{tag}-pg{k}.tsv.]`\n\n")
        # the namesakes' note of part g's brief goes with each of the three (2026-12-22)
        sam = re.search(r"\n\n\*\*Linioj de samnomuloj, elprenitaj de ilo\*\*[^\n]*", rd(f"S4-BRIEF-{tag}-pg.md"))
        if sam: b = b.replace("\n**La raporto:**", sam.group(0) + "\n\n**La raporto:**", 1)
        b = smelt_pieces.add(b, os.path.join(d, f"S4-RETURN-{tag}-pg{k}.md"))
        bp = os.path.join(d, f"S4-BRIEF-{tag}-pg{k}.md")
        open(bp, "x", encoding="utf-8").write(hd + b)
        print(f"  → S4-BRIEF-{tag}-pg{k}.md; register {nk} of {na} rows")

def s4_g_merge(d, tag):
    """The three theme writers' returns (S4-RETURN-<tag>-pg1, -pg2, -pg3) joined as part g's, create-only."""
    out = os.path.join(d, f"S4-RETURN-{tag}-pg.md")
    if os.path.exists(out): sys.exit(f"refusing: S4-RETURN-{tag}-pg.md exists")
    plan = g_plan(d, tag)
    fs = [f"S4-RETURN-{tag}-pg{k}.md" for k in ("".join(plan[0]) if plan else "123")]
    miss = [f for f in fs if not os.path.exists(os.path.join(d, f))]
    if miss: sys.exit(f"refusing: not filed: {', '.join(miss)}")
    ps = [s4_parse(open(os.path.join(d, f), encoding="utf-8").read()) for f in fs]
    body = [f"`[tools/smelt-periods.py --s4-g-merge: {', '.join(fs)}]`", "", "## 1. La temaj sekcioj", ""]
    for p in ps:
        for t, ls in p["secs"]: body += [f"### {t}", ""] + trim(ls) + [""]
    for key, title in (("kie", "### Kie troviĝas la fontoj"), ("conf", "### La malfermitaj konfliktoj"), ("disc", "### Notoj pri malgravaj malkongruoj"),
                       ("r2", "## 2. Epizodoj kaj linioj ne uzitaj, kaj kial"), ("jug", "### Juĝoj ne uzitaj"),
                       ("r3", "## 3. Devioj de la grupoj aŭ epizodoj, kun kaŭzoj"), ("r4", "## 4. Malklaraĵoj kaj difektoj de la profilo; proponoj por la registro")):
        got = [trim(p[key]) for p in ps if trim(p[key])]
        body += [title, ""] + ([l for g in got for l in g + [""]] if got else ["—", ""])
    body += ["Fino."]
    with open(out, "x", encoding="utf-8") as fh: fh.write("\n".join(body) + "\n")
    print(f"S4-RETURN-{tag}-pg.md: {sum(len(p['secs']) for p in ps)} sections from {len(fs)} returns")

def s4_parse(text):
    """A part's S4 return in pieces: its sections [(title, lines)], and the blocks for the joined return."""
    out = {k: [] for k in ("secs", "kie", "conf", "disc", "r2", "jug", "r3", "r4", "stray")}
    top, cur = None, None
    for l in text.split("\n"):
        m = re.match(r"^## \(?([1-4])[.)]", l)   # «## 4.» or «## (4)»: the writers use both
        if m: top = m.group(1); cur = {"1": "stray", "2": "r2", "3": "r3", "4": "r4"}[top]; continue
        if top is None or l.strip() == "Fino.": continue
        h = re.match(r"^### (?:\d+\.\s*)?(.*?)\s*$", l)
        if h and top == "1":
            t = h.group(1)
            cur = {"Kie troviĝas la fontoj": "kie", "La malfermitaj konfliktoj": "conf", "Notoj pri malgravaj malkongruoj": "disc"}.get(t)
            if not cur: out["secs"].append((t, [])); cur = "sec"
            continue
        if h and top == "2" and h.group(1).startswith("Juĝoj ne uzitaj"): cur = "jug"; continue
        if cur == "sec": out["secs"][-1][1].append(l)
        else: out[cur].append(l)
    return out

def trim(ls):
    while ls and not ls[0].strip(): ls = ls[1:]
    while ls and not ls[-1].strip(): ls = ls[:-1]
    return [] if [l.strip() for l in ls] == ["—"] else ls

def section_summaries(d, tag):
    """(name, part keys, [(section title, its italic summary)]) in the biography's order."""
    ks = part_keys(d, tag)
    miss = [k for k in ks if not os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-p{k}.md"))]
    if miss: sys.exit(f"refusing: the S4 returns of parts {', '.join(miss)} are not filed")
    name = re.match(r"# La biografio de (.*) \(smelt S4", open(os.path.join(d, f"S4-BRIEF-{tag}-p{ks[0]}.md"), encoding="utf-8").readline()).group(1)
    secs = []
    for k in ks:
        for t, ls in s4_parse(open(os.path.join(d, f"S4-RETURN-{tag}-p{k}.md"), encoding="utf-8").read())["secs"]:
            # the section's first line where it is an italic summary, though it begins or ends on a title set upright
            # («… en* La Revuo.», «Espero Katolika *plu nomis …*»; 2026-12-22: 42 summaries of the 51 giants were passed
            # over); else, as before, the first line italic from end to end
            first = next((l.strip() for l in ls if l.strip()), "")
            it = first if (re.match(r"\*[^*]", first) or re.search(r"[^*]\*$", first)) and first.replace("**", "").count("*") >= 2 and not re.search(r"\[L\d", first) else None
            secs.append((t, it or next((l.strip() for l in ls if re.match(r"^\*[^*].*\*$", l.strip())), None)))
    return name, ks, secs

def threads(d, tag, what):
    """The throughlines' sentences (S4-RETURN-<tag>-pt.md, part 2, tools/smelt-throughlines.py), which the abstract and
    the gist must carry (2026-10-22, the editor); none before that return is filed."""
    p = os.path.join(d, f"S4-RETURN-{tag}-pt.md")
    if not os.path.exists(p): return []
    t = open(p, encoding="utf-8").read()
    m = re.search(r"## 2\.[^\n]*\n(.*?)(?=\nFino\.|\Z)", t, re.S)
    ls = [l.strip() for l in (m.group(1) if m else "").split("\n") if l.strip().startswith("- ")]
    return ["", f"## La fadenoj tra la jaroj, kiujn {what} nepre portu", "",
            f"Ĉi tiuj rilatoj daŭris tra multaj jaroj, kaj neniu sekcio sola montras ilin. **Ĉiu el ili aperu en {what}**, "
            f"mallonge, en sia loko. Ili venas el la sekcio «Rilatoj tra la jaroj» de la biografio, kie ĉiu fakto estas citita, "
            f"do iliaj faktoj validas kiel tiuj de la resumoj (2026-10-22: legilo, kiu tenis ilin ekster la resumoj, preterlasis "
            f"ilin):", ""] + ls

def s4_summary(d, tag, again=False):
    """The abstract's brief. Up to about 300 words since 2026-10-22 (the editor; it was about 100). --again: a second
    abstract, S4-BRIEF-<tag>-ps2.md, where the first is filed; --s4-abstract puts it into the joined return."""
    name, ks, secs = section_summaries(d, tag)
    items = [f"- **{t}:** {it or '(sen resumo)'}" for t, it in secs]
    sfx = next(f"ps{n}" for n in range(2, 99) if not os.path.exists(os.path.join(d, f"S4-BRIEF-{tag}-ps{n}.md"))) if again else "ps"
    out = os.path.join(d, f"S4-BRIEF-{tag}-{sfx}.md")
    if os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-{sfx}.md")): sys.exit(f"refusing: S4-RETURN-{tag}-{sfx}.md is filed")
    if again and not os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-ps.md")): sys.exit("refusing: --again, but no first abstract is filed")
    items += threads(d, tag, "la resumo")
    open(out, "x" if again else "w", encoding="utf-8").write(
        f"# La resumo de la biografio de {name} (smelt S4, {tag}, la fina parto)\n\n`[tools/smelt-periods.py --s4-summary: the "
        f"sections' summaries of S4-RETURN-{tag}-p{', -p'.join(ks)}.]`\n\n## La briefo\n\nVi verkas la resumon de biografio por esplora "
        f"projekto pri la historio de la internaciaj helplingvoj. Legu nur ĉi tiun briefon: ne rulu ŝelajn komandojn, ne faru "
        f"retajn serĉojn, ne skribu dosierojn. Via fina mesaĝo estas via raporto. Skribu en Esperanto.\n\nLa biografio de {name} "
        f"estas verkita en partoj, po unu sekcio por ĉiu periodo de la vivo kaj kelkaj temaj sekcioj; ĉiu sekcio komenciĝas per "
        f"resumo de du aŭ tri frazoj. Sube estas tiuj resumoj, laŭ la ordo de la biografio. **Verku el ili la resumon de la tuta "
        f"biografio:** ĝis ĉ. 300 vortoj, en unu ĝis tri alineoj: kiu la persono estis, la ĉefaj okazoj de la vivo laŭ ilia "
        f"ordo, kaj ĝia rolo en la temoj de la projekto; sen citaĵoj de linioj; nenio, kio ne estas sube, en la resumoj aŭ en «La fadenoj tra la jaroj» (ankaŭ tiuj frazoj estas via materialo, kaj ĉiu el ili estu en la resumo); ĉiu "
        f"alineo tute kursiva, inter `*…*`, sen etikedo. Niaj markoj (=, ∴, ◊?) kaj la dubindikoj de la resumoj restas, kie vi "
        f"transprenas ilian aserton.\n\n**La raporto:** nur la alineoj, poste la linio «Fino.»\n\n## La resumoj de la sekcioj\n\n"
        + "\n".join(items) + "\n")
    print(f"S4-BRIEF-{tag}-{sfx}.md: {len(items)} sections' summaries")

def s4_abstract(d, tag):
    """The second abstract (S4-RETURN-<tag>-ps2.md) in place of the first under «### Resumo» of the joined return, which
    is kept first as S4-RETURN-<tag>-abstract1.md; nothing else changes, so a polish already applied stands."""
    p = os.path.join(d, f"S4-RETURN-{tag}.md")
    ns = sorted(int(m.group(1)) for f in os.listdir(d) for m in [re.fullmatch(rf"S4-RETURN-{re.escape(tag)}-ps(\d+)\.md", f)] if m)
    if not ns: sys.exit(f"refusing: no S4-RETURN-{tag}-ps2.md (or later) is filed")
    q = os.path.join(d, f"S4-RETURN-{tag}-ps{ns[-1]}.md")    # the newest abstract
    t = open(p, encoding="utf-8").read()
    # only what stands before «Fino.»: a legilo's note after it is not the abstract (2026-10-22, Beauchemin's ps3)
    new = [l for l in open(q, encoding="utf-8").read().split("\nFino.")[0].split("\n") if l.strip() and not l.startswith(("#", "`["))]
    m = re.search(r"(### Resumo\n\n)(.*?)(\n\n### )", t, re.S)
    if not m: sys.exit("refusing: no «### Resumo» block followed by a section")
    keep = next(f"S4-RETURN-{tag}-abstract{n}.md" for n in range(1, 99) if not os.path.exists(os.path.join(d, f"S4-RETURN-{tag}-abstract{n}.md")))
    with open(os.path.join(d, keep), "x", encoding="utf-8") as fh: fh.write(t)
    open(p, "w", encoding="utf-8").write(t[:m.start(2)] + "\n\n".join(new) + t[m.end(2):])
    print(f"S4-RETURN-{tag}.md: the abstract {len(m.group(2).split())} → {sum(len(l.split()) for l in new)} words, "
          f"from {os.path.basename(q)} (the return before it: {keep})")

def s4_gist(d, tag):
    """The brief for the gist biography (2026-10-22; the editor): the sections' summaries in the three
    parts of tools/smelt_parts.py, for one legilo, its return filed as S4-GIST-<tag>.md beside the full biography."""
    name, ks, secs = section_summaries(d, tag)
    import smelt_inputs as SI
    dy = smelt_parts.death_year(d, tag)
    sfx = next(s for s in ["gist"] + [f"gist{n}" for n in range(2, 99)] if not os.path.exists(os.path.join(d, f"S4-BRIEF-{tag}-{s}.md")))
    out = os.path.join(d, f"S4-BRIEF-{tag}-{sfx}.md")
    groups, cur = [], None
    for t, it in secs:
        p = smelt_parts.part_of(t, dy)
        if p != cur: cur = p; groups.append(f"\n### {smelt_parts.TITLES[p]}\n")
        groups.append(f"- **{t}:** {it or '(sen resumo)'}")
    with open(out, "x", encoding="utf-8") as fh: fh.write(
        f"# La skiza biografio de {name} (smelt S4, {tag}, por ne-fakuloj)\n\n`[tools/smelt-periods.py --s4-gist: the "
        f"sections' summaries of S4-RETURN-{tag}-p{', -p'.join(ks)}, in the parts of tools/smelt_parts.py.]`\n\n## La briefo\n\n"
        f"Vi verkas skizan biografion por esplora projekto pri la historio de la internaciaj helplingvoj. Legu nur ĉi tiun "
        f"briefon: ne rulu ŝelajn komandojn, ne faru retajn serĉojn, ne skribu dosierojn. Via fina mesaĝo estas via raporto. "
        f"Skribu en Esperanto.\n\nLa plena biografio de {name} havas multajn sekciojn, ĉiu kun resumo de du aŭ tri frazoj. Sube "
        f"estas tiuj resumoj, laŭ la ordo de la biografio kaj en ĝiaj partoj. **Verku el ili unu fluan biografion por legantoj, "
        f"kiuj ne estas fakuloj:** prozo, ne listo; la tri partoj kiel titoloj `## …` (`## La vivo`, `## Post la morto`, `## La "
        f"persono`, nur tiuj, kiuj estas sube); alineoj laŭ la temo. Por la legebleco vi rajtas preterlasi detalojn de la resumoj "
        f"(nomojn de malgravaj personoj, titolojn de artikoloj, numerojn), sed ne aldonu ion, kio ne estas en ili, kaj ne ŝanĝu "
        f"ilian sencon. Kunigu, kio ripetiĝas. Sen citaĵoj de linioj kaj sen niaj markoj (=, ∴, ◊?, ⚫️): kie resumo dubas aŭ diras, "
        f"ke la fontoj malkonsentas, diru tion per vortoj («eble», «laŭ Jossinet», «la fontoj ne diras»). Titoloj de libroj kaj "
        f"gazetoj kursive. «OSR», neniam «OCR»; la biblioteko de Vieno «Aŭstra Nacia Biblioteko», sen la germana nomo (la "
        f"redaktoro, 2026-11-10). Proksimume duono de la longo de la resumoj sube.\n\n**La raporto:** la unua linio «# La skiza biografio de "
        f"‹lia plena nomo, kiel la resumoj ĝin donas›», malplena linio, tiam la biografio de la unua titolo `##`, poste la linio «Fino.»{SI.person_note(os.path.basename(d))}\n\n## La resumoj de la sekcioj\n" + "\n".join(groups + threads(d, tag, "la biografio")) + "\n")
    print(f"S4-BRIEF-{tag}-{sfx}.md: {len(secs)} sections' summaries, the death {dy or 'not in the profile'}"
          + (", with the throughlines" if threads(d, tag, "") else ""))

def s4_join(d, tag):
    ks = part_keys(d, tag)
    out_p = os.path.join(d, f"S4-RETURN-{tag}.md")
    if os.path.exists(out_p): sys.exit(f"refusing: S4-RETURN-{tag}.md exists")
    files = [f"S4-RETURN-{tag}-p{k}.md" for k in ks] + [f"S4-RETURN-{tag}-ps.md"]
    miss = [f for f in files if not os.path.exists(os.path.join(d, f))]
    if miss: sys.exit(f"refusing: not filed: {', '.join(miss)}")
    rd = lambda f: open(os.path.join(d, f), encoding="utf-8").read()
    name = re.match(r"# La biografio de (.*) \(smelt S4", rd(f"S4-BRIEF-{tag}-p{ks[0]}.md").split("\n")[0]).group(1)
    # T1: a part written from folded lines gets its citations widened by the folded witnesses (S4-WITNESS-‹tag›-p‹k›.tsv)
    def rd_part(k):
        t = rd(f"S4-RETURN-{tag}-p{k}.md"); wp = os.path.join(d, f"S4-WITNESS-{tag}-p{k}.tsv")
        if os.path.exists(wp):
            import smelt_witness as SW
            t2 = SW.widen(t, SW.read_map(wp))
            print(f"  part {k}: citations widened by its folded witnesses ({len(t2) - len(t):+,} characters)"); t = t2
        return t
    parts = [(k, s4_parse(rd_part(k))) for k in ks]
    label = lambda k: f"**Parto {k}" + (" ({}–{}".format(*span(d, tag, k)) + (f", {months(d, tag, k)}" if months(d, tag, k) else "") + ")"
                                        if k != "g" else " (la temaj sekcioj)") + ":**"
    summ = [l for l in rd(f"S4-RETURN-{tag}-ps.md").split("\nFino.")[0].split("\n") if l.strip() and not l.startswith(("#", "`["))]
    body = [f"# La biografio de {name} (smelt S4, {tag})", "", f"`[tools/smelt-periods.py --s4-join: {', '.join(files)}]`", "",
            "## 1. La resumo kaj la biografio", "", "= kalkulite · ∴ konkludite · ◊? konjektite · ⚫️: truo en la legitaj fontoj",
            "", "### Resumo", ""] + summ
    # A THEMATIC SECTION WITH A PERIOD SECTION'S TITLE, MERGED INTO IT BY YEAR (2026-11-10, De Beaufront: «La juĝo de la
    # historiistoj» twice, 117 by the last period's writer, 127 by part g's from one line, Forster 1985, whose date was a
    # wrong guess; the editor): part g's section goes into the dated one, its italic summary left out, each
    # paragraph before the first paragraph of a later year («**Notoj.**» and after stay last); any other title twice is
    # printed, not merged
    base = lambda t: re.sub(r"\s*\([^)]*\d{4}[^)]*\)\s*$", "", t).strip()
    def year_of(b, prev):
        m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", " ".join(b)[:200])
        return int(m.group(1)) if m else prev
    def blocks(ls):
        out, cur = [], []
        for l in ls:
            if l.strip(): cur.append(l)
            elif cur: out.append(cur); cur = []
        if cur: out.append(cur)
        return out
    secs = [[k, t, list(ls)] for k, p in parts for t, ls in p["secs"]]
    dated = {base(t): s for s in secs for k, t, _ in [s] if k != "g"}
    for s in [s for s in secs if s[0] == "g" and base(s[1]) in dated]:
        tgt = dated[base(s[1])]
        tb, sb = blocks(tgt[2]), blocks(s[2])
        if any(b[0].startswith("**Notoj") for b in sb): print(f"  the title twice, not merged (part g has notes): «{s[1]}»"); continue
        head = [tb.pop(0)] if tb and tb[0][0].startswith("*") and not tb[0][0].startswith("**") else []
        notes = []
        while tb and any(b[0].startswith("**Notoj") for b in tb): notes.insert(0, tb.pop())
        if sb and sb[0][0].startswith("*") and not sb[0][0].startswith("**"): sb.pop(0)
        keys, prev = [], 0
        for b in tb: prev = year_of(b, prev); keys.append(prev)
        prev = 0
        for b in sb:
            prev = year_of(b, prev)
            at = next((i for i, y in enumerate(keys) if y > prev), len(tb))
            tb.insert(at, b); keys.insert(at, prev)
            print(f"  merged: «{s[1]}» of part g into part {tgt[0]}'s «{tgt[1]}», its paragraph of {prev} at {at + 1} of {len(tb)}")
        tgt[2] = [l for b in head + tb + notes for l in b + [""]]
        secs.remove(s)
    seen = collections.Counter(base(t) for _, t, _ in secs)
    for t, c in seen.items():
        if c > 1: print(f"  the title twice, not merged: «{t}» ({c} sections)")
    n = 0
    for k, t, ls in secs:
        n += 1; body += ["", f"### {n}. {t}", ""] + trim(ls)
    for key, title in (("kie", "### Kie troviĝas la fontoj"), ("conf", "### La malfermitaj konfliktoj"), ("disc", "### Notoj pri malgravaj malkongruoj"),
                       ("r2", "## 2. Epizodoj kaj linioj ne uzitaj, kaj kial"), ("jug", "### Juĝoj ne uzitaj"),
                       ("r3", "## 3. Devioj de la grupoj aŭ epizodoj, kun kaŭzoj"), ("r4", "## 4. Malklaraĵoj kaj difektoj de la profilo; proponoj por la registro")):
        body += ["", title, ""]
        got = [(k, trim(p[key])) for k, p in parts if trim(p[key])]
        if not got: body.append("—")
        for k, ls in got:
            body += ([label(k), ""] if key not in ("kie",) else []) + ls + [""]
    stray = sum(len(trim(p["stray"])) for _, p in parts)
    body += ["", "Fino."]
    with open(out_p, "x", encoding="utf-8") as fh: fh.write("\n".join(body) + "\n")
    print(f"S4-RETURN-{tag}.md: {len(parts)} parts, {n} sections" + (f"; {stray} lines before a part's first section left out" if stray else ""))

if __name__ == "__main__":
    main()
