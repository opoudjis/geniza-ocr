#!/usr/bin/env python3
r"""bio_layout.py — what a biography's reading copy looks like, set at print time (prosopography-pdf.py bio), never in the text.

    python3 tools/bio_layout.py check TAG [STEM ...]            the sections' numbering, the contents, the pointers left in words
    python3 tools/bio_layout.py links TAG [STEM ...]            the issues without an address of their own, to be found
    python3 tools/bio_layout.py renumber TAG [STEM ...] [--write]   the numbering and the contents mended in S4-VIEW and S4-LABELLED

WHY (Odo's fresh eyes on Beauchemin, brought by the editor, 2026-12-24; what he ruled, in paraphrase):
  1. THE SECTIONS run 1, 2, 3 … with no gap (77 of 163 skipped a number: smelt_parts.py moved a writer's numbered «Nomoj» to the end
     matter and left the hole). renumber() gives every numbered section its place in the row and makes the contents from the headings;
     smelt_parts.structure() does so from now on, and the PDF tool refuses a gap (gap()).
  2. A POINTER IS A SECTION («vd. § 1»), not our working word «rakontita en la periodo 1859–1906»: pointers().
  3. GLOSSES IN DOUBLE QUOTES, the sources alone in square brackets and one size smaller: glosses(), mark_sources(). The writers go on
     writing «… » [gloso]: the marks are changed here, so that every tool that reads the texts reads them as before. In the
     bibliography a title's translation keeps its square brackets, the form of the style.
  4. LONG ITALICS (the abstract, a section's summary) broken into paragraphs: italics().
  5. THE SOURCES' LINKS: a periodical's issues in one run; the common part of the addresses once, green, «…Esperantisto_<...>», no link itself; then
     «16.2 (its own part)»; an issue whose own address we lack is said to have the general link only, and is listed for mending
     (`links TAG`, smelt/LINKS-GENERAL-TAG.tsv): fold_places().
  6. THE ENTRIES OF THE SOURCES from the table in good Esperanto (SIGLA-EO.tsv), not the first drafts of SIGLA.tsv, and without our
     housekeeping («ĉi tie la kajeroj 2, 3 …», «la loko estas la jaro», «la algluaĵo de la redaktoro»): entries().
  7. A FACT'S LETTER THAT IS LOST SHOWS AS «?», a gap to mend, not hidden: lost_letters(). The key says all this: LEGEND.
Ezri, 2026-12-24."""
import collections, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
BR = re.compile(r"\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\](?!\()")
NUM = re.compile(r"(?m)^(####) (\d+)\. (.+)$")
SIGN_KEY = "= kalkulite · ∴ konkludite · ◊? konjektite · ⚫️ truo en la legitaj fontoj"


def slug(h):
    return re.sub(r" ", "-", re.sub(r"[^\w\- ]", "", h.strip().lower()))


def part1(t):
    """the span of the biography itself, «## 1.» up to «## Referencoj» or «## 2.»"""
    a = re.search(r"(?m)^## 1\. ", t)
    if not a: return 0, 0
    b = re.compile(r"(?m)^## (?:Referencoj|2\. )").search(t, a.end())
    return a.start(), b.start() if b else len(t)


# ---------------------------------------------------------------- 1. the numbering

def renumber(t):
    """-> (the text with its sections numbered 1, 2, 3 … and the contents made from the headings, {old number: new})"""
    a, b = part1(t); body = t[a:b]; new, n = {}, 0
    def one(m):
        nonlocal n
        n += 1; new.setdefault(int(m[2]), n); return f"{m[1]} {n}. {m[3]}"
    body = NUM.sub(one, body)
    toc = re.search(r"(?m)^### Enhavo\n+((?:[ ]*- \[.*\n?)+)", body)
    if toc:
        seen, out = collections.Counter(), []
        def item(level, title):
            s = slug(title); k = seen[s]; seen[s] += 1
            out.append(("  " if level == 4 else "") + f"- [{title}](#{s + (f'-{k}' if k else '')})")
        for m in re.finditer(r"(?m)^(###|####) (.+)$", body[toc.end():]):
            if m[2].strip() not in ("Resumo", "Enhavo"): item(len(m[1]), m[2].strip())
        body = body[:toc.start(1)] + "\n".join(out) + "\n" + body[toc.end(1):]
    return t[:a] + body + t[b:], new


def gap(t):
    """what is wrong with the numbering, or None"""
    a, b = part1(t); body = t[a:b]; nums = [int(m[2]) for m in NUM.finditer(body)]
    if nums != list(range(1, len(nums) + 1)):
        k = next((i for i, x in enumerate(nums, 1) if x != i), 0); return f"the sections skip a number: {nums[max(0, k - 2):k + 1]}"
    heads = [f"{m[2]}. {m[3]}" for m in NUM.finditer(body)]; toc = re.findall(r"(?m)^\s*- \[(\d+\. .+)\]\(#", body)
    if toc and toc != heads: return "the contents differ from the headings: " + str([x for x in heads if x not in toc][:1])
    return None


# ---------------------------------------------------------------- 2. the pointers

SPAN = r"(\d{4})(?:-\d\d(?:-\d\d)?)?(?:\s?[–-]\s?(\d{4})(?:-\d\d(?:-\d\d)?)?)?"
PTR = re.compile(r"(?P<prep>\b(?:en|pri|sub|ĉe) )?\bla (?P<n>periodo|sekcio)(?P<acc>n?) (?:(?:pri|de) (?:la jaroj )?)?" + SPAN + r"(?![\d-])")
PTRS = re.compile(r"(?P<prep>\b(?:en|pri|sub|ĉe) )?\bla (?P<n>periodoj|sekcioj)(?P<acc>n?) (?:(?:pri|de) )?" + SPAN + r"((?:, " + SPAN + r")*) kaj " + SPAN + r"(?![\d-])")


def cites(s):
    out = set()
    for c in BR.findall(s):
        for run in c[1:-1].split("; "):
            m = re.match(r"([^\s:]+)([ :].*)$", run)
            if m:
                last = ""
                for y in m[2].split(", "):
                    y = y.strip(" :"); last = y.rsplit(":", 1)[0] if ":" in y else last
                    out.add((m[1], re.sub(r"</?sub>|≈", "", y if ":" in y else f"{last}:{y}")))
    return out


def sections(body):
    """[(number, first year, last year, its citations)] of the dated numbered sections"""
    ms = list(NUM.finditer(body)); out = []
    for i, m in enumerate(ms):
        p = re.search(r"\(([^()]*\d{4}[^()]*)\)\W*$", m[3])
        if not p: continue
        ys = [int(y) for y in re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", p[1])]
        end = ms[i + 1].start() if i + 1 < len(ms) else len(body)
        cut = re.search(r"(?m)^### ", body[m.end():end])
        out.append((int(m[2]), min(ys), max(ys), cites(body[m.end():m.end() + cut.start() if cut else end])))
    return out


def resolve(y1, y2, near, secs, here):
    """the section numbers a span of years points to: the heading with these very years; else, of the sections inside the span,
    the one that cites what the sentence cites; else the one that holds the span; else all of them, if they stand in a row"""
    y2 = y2 or y1
    same = [s for s in secs if (s[1], s[2]) == (y1, y2) and s[0] != here]
    if len(same) == 1: return [same[0][0]]
    inside = [s for s in (same or secs) if s[1] >= y1 and s[2] <= y2 and s[0] != here]
    hit = sorted(((len(near & s[3]), -s[0]) for s in inside if near & s[3]), reverse=True)
    if hit and (len(hit) == 1 or hit[0][0] > hit[1][0]): return [-hit[0][1]]
    if len(inside) == 1: return [inside[0][0]]
    if not inside:
        hold = sorted((s for s in secs if s[1] <= y1 and s[2] >= y2 and s[0] != here), key=lambda s: s[2] - s[1])
        if hold and (len(hold) == 1 or hold[0][2] - hold[0][1] < hold[1][2] - hold[1][1]): return [hold[0][0]]
        return [s[0] for s in hold[:2]] if len(hold) == 2 else []
    if hit: return sorted(-h[1] for h in hit if h[0] == hit[0][0])[:3]
    ns = [s[0] for s in inside]
    return ns if ns == list(range(ns[0], ns[0] + len(ns))) else []


def para(ns):
    if len(ns) == 1: return f"§ {ns[0]}"
    if len(ns) > 2 and ns == list(range(ns[0], ns[0] + len(ns))): return f"§§ {ns[0]}–{ns[-1]}"
    return "§§ " + ", ".join(map(str, ns[:-1])) + f" kaj {ns[-1]}"


def pointers(body):
    """-> (the body with «la periodo 1859–1906» as «§ 1», pointers changed, pointers left as written)"""
    secs = sections(body); n = left = 0; out = []; here = 0
    if not secs: return body, 0, len(PTR.findall(body))
    for l in body.split("\n"):
        h = re.match(r"#### (\d+)\. ", l)
        if h: here = int(h[1])
        if l.startswith("#") or l.lstrip().startswith("- [") or "la " not in l: out.append(l); continue
        def near(m):
            a = max(l.rfind(". ", 0, m.start()), l.rfind("; ", 0, m.start())); b = l.find(". ", m.end())
            return cites(l[a + 1:b if b > 0 else len(l)])
        def one(m):
            nonlocal n, left
            ns = resolve(int(m[4]), int(m[5]) if m[5] else None, near(m), secs, here)
            if not ns: left += 1; return m[0]
            n += 1; return (m["prep"] or "") + para(ns)
        def many(m):
            nonlocal n, left
            g = re.findall(SPAN, m[0]); ns = []
            for y1, y2 in g:
                r = resolve(int(y1), int(y2) if y2 else None, near(m), secs, here)
                if not r: left += 1; return m[0]
                ns += [x for x in r if x not in ns]
            n += 1; return (m["prep"] or "") + para(sorted(ns))
        l = PTR.sub(one, PTRS.sub(many, l))
        l = re.sub(r"\bla (?:sekci|period)ojn? (?:de |pri )?(?=§§)", "", l)
        l = re.sub(r"\b([Vv])idu ((?:ankaŭ |ekzemple |aparte )?)(?=§)", lambda m: f"{m[1]}d. {m[2]}", l)
        l = re.sub(r"\((?:rakontit\w+|priskribit\w+|traktat\w+) en (§§? [\d–, kaj]*\d)", r"(vd. \1", l)
        l = re.sub(r",? (?:estas|estis) (?:pli detale )?(?:rakontit\w+|priskribit\w+|traktat\w+) en (§§? [\d–, kaj]*\d)", r": vd. \1", l)
        l = re.sub(r", (?:rakontit\w+|priskribit\w+|traktat\w+) en (§§? [\d–, kaj]*\d)", r" (vd. \1)", l)
        out.append(l)
    return "\n".join(out), n, left


# ---------------------------------------------------------------- 3. glosses and sources

def sigla_of(t):
    """the sigla the biography's own «Referencoj» lists"""
    m = re.search(r"(?m)^#+ Referencoj\s*$", t)
    return sorted(set(re.findall(r"(?m)^- \*\*([^*]+)\*\*", t[m.start():] if m else "")), key=len, reverse=True)


def is_source(b, sig):
    """a bracket that holds sources: a siglum of the list first; «[vd. fontoj 2]»; or another person's line by its place
    («[SAINT-MARTIN: houle-courcelles-2020, PDF 54]», the relations section)"""
    x = b[1:-1]
    return (x.startswith("vd. fontoj") or any(x.startswith(s) and x[len(s):len(s) + 1] in ("", " ", ":", ",", ";") for s in sig)
            or bool(re.match(r"[^\W\d_a-zĉĝĥĵŝŭ][^:\n]{2,60}: [\w.-]{6,}", x)) and bool(re.search(r", (?:PDF|¶|l\.)|\d{4}|\(la lokindiko", x)))


KEEP = re.compile(r"\[(?:sen dato|ĝenerala|sic|ligilo provizota|kovrilo|interna kovrilo|kompletigota|.{1,3}\]$)")


def glosses(l, sig):
    """«Flores de autune» [Floroj de aŭtuno] → «Flores de autune» “Floroj de aŭtuno”; after a quotation, a title in italics or a
    foreign name; a bracket inside a quotation (a letter supplied, «[…]») and a date's explanation stay"""
    def one(m):
        b = m[0]; pre = l[:m.start()]
        if KEEP.match(b) or is_source(b, sig) or not pre.endswith(" ") or not re.search(r"[^\W\d_]{2}", b): return b
        p = pre.rstrip(); quoted = pre.count("«") > pre.count("»")
        if p[-1:] in "»*_”)" or (p[-1:].isalpha() and not quoted): return "“" + b[1:-1].replace("“", "«").replace("”", "»") + "”"
        return b
    return BR.sub(one, l)


def mark_sources(x, sig):
    """the sources one size smaller; on the text as tex_md left it («\\~», «\\lsub{}»)"""
    return BR.sub(lambda m: "\\srcon{}" + m[0] + "\\srcoff{}" if is_source(re.sub(r"\\allowbreak\{\}|\\", "", m[0]), sig) else m[0], x)


# ---------------------------------------------------------------- 4. long italics

def apart(ls):
    """two italic paragraphs on lines one after the other (an abstract written in two) set apart by an empty line"""
    out = []
    for l in ls:
        if out and re.fullmatch(r"\*[^*\n].*\*", out[-1]) and re.fullmatch(r"\*[^*\n].*\*", l) and "foto: " not in l[:14]: out.append("")
        out.append(l)
    return out


def italics(l, limit=90):
    """a paragraph wholly in italics, over `limit` words, broken at the ends of sentences into paragraphs of about its half or less"""
    if not re.fullmatch(r"\*[^*\n].*[^*\n]\*", l) or re.match(r"\*(?:\d+\. )?(?:foto|karikaturo): ", l) or "*" in l[1:-1]: return l
    ws = len(l.split())
    if ws <= limit: return l
    sents = re.split(r"(?<=[.!?…»])\s+(?=[A-ZĈĜĤĴŜŬ«∴◊⚫])", l[1:-1]); k = max(2, round(ws / 70)); size = ws / k
    out, cur = [], []
    for s in sents:
        if cur and sum(len(x.split()) for x in cur) + len(s.split()) / 2 > size and len(out) < k - 1 and not re.search(r"(?:^|\s)(?:[A-ZĈĜĤĴŜŬ]|[Dd]-?ro|[Ss]-?ro|[Pp]rof|ĉ|n-ro|p|t\.e)\.$", cur[-1]):
            out.append(" ".join(cur)); cur = []
        cur.append(s)
    out.append(" ".join(cur))
    if any(p.count("_") % 2 for p in out): return l   # a title in «_…_» cut in two: left whole
    return "\n\n".join(f"*{p}*" for p in out)


# ---------------------------------------------------------------- 5. the links of the issues

def common(us):
    p = os.path.commonprefix(us); p = p[:max((p.rfind(c) for c in "/=_-?&"), default=-1) + 1]
    return p if len(p) >= 20 and p.count("/") >= 3 else ""


# an address that is a whole site's or collection's, not an issue's (the editor, 2026-12-24, of Cosmoglotta's «(ligilo)»: rejected that form of the entry)
GENERAL = re.compile(r"^https?://[^/]+/?$|cosmoglotta/$|/wiki/$|volapuk\.temerov\.org/.*(?:/|#rigik)$")


ESP = {"ĉ": "c~", "ĝ": "g~", "ĥ": "h~", "ĵ": "j~", "ŝ": "s~", "ŭ": "u~"}


def collate(s):
    """the order of an Esperanto list: ĉ after c, ĝ after g … as letters of their own; every other marked letter beside its plain one
    (Ö with O, É with E); capitals and marks only break a tie (the editor, 2026-12-24)"""
    import unicodedata
    x = "".join(ESP.get(c, c) for c in unicodedata.normalize("NFC", s).lower())
    x = x.replace("ł", "l").replace("ø", "o").replace("æ", "ae").replace("œ", "oe").replace("ß", "ss").replace("đ", "d").replace("þ", "th").replace("ð", "d")
    x = "".join(c for c in unicodedata.normalize("NFKD", x) if not unicodedata.combining(c))
    return [int(y) if y.isdigit() else y for y in re.split(r"(\d+)", re.sub(r"[^\w~]", "", x))], s


def in_order(t):
    """the entries of «Referencoj» in collate()'s order, each with its lines of places"""
    ls = t.split("\n"); a = next((i for i, l in enumerate(ls) if re.match(r"#{1,2} Referencoj\s*$", l)), None)
    if a is None: return t
    i = next((k for k in range(a, len(ls)) if ls[k].startswith("- **")), None)
    if i is None: return t
    z = i
    while z < len(ls) and (ls[z].startswith("- **") or ls[z].startswith("  ") or (not ls[z].strip() and z + 1 < len(ls) and (ls[z + 1].startswith(("- **", "  "))))): z += 1
    blocks = []
    for l in ls[i:z]:
        if l.startswith("- **"): blocks.append([l])
        else: blocks[-1].append(l)
    blocks.sort(key=lambda b: collate(re.match(r"- \*\*([^*]+)", b[0])[1]))
    return "\n".join(ls[:i] + [x for b in blocks for x in b] + ls[z:])


def clean(x): return re.sub(r"([*#\[\]])", "", x)


def fold_places(t):
    """«- **Siglo**: entry» and its lines «  - **1905.6** <address>» → the entry, then one run of places and no list: for each site the
    common part of its addresses once, «https://archive.org/details/britaesperantisto_…», each issue with its own part as its link;
    issues that share an address (ANNO's year) share the link; an issue without a link as it stands"""
    out, ls, i, inref = [], t.split("\n"), 0, False
    while i < len(ls):
        l = ls[i]
        if re.match(r"#{1,2} ", l): inref = bool(re.match(r"#{1,2} Referencoj\s*$", l))
        j = i + 1
        while inref and l.startswith("- **") and j < len(ls) and re.match(r"  - \*\*", ls[j]): j += 1
        if j - i < 2: out.append(l); i += 1; continue
        if l.startswith("- **Wikip**"):   # the person's own article: its languages, nested under «~», on one line
            k = j; lang = []
            while k < len(ls) and re.match(r"    - \*\*", ls[k]): lang += re.findall(r"\[[\w-]+\]\([^)]+\)", ls[k]); k += 1
            if lang and re.match(r"  - \*\*~\*\*", ls[i + 1]): ls[i + 1] = "  - **~** " + ", ".join(lang)
            head, rest = l, ls[i + 1:j]
            ls[j:j] = []; tail = []
            out += [head, ""] + ["    " + re.sub(r"^  - ", "", x) for x in rest for _ in (0,) if x.strip()][:1]
            more = [re.sub(r"^  - ", "", x) for x in rest[1:]] + [re.sub(r"^\s+- ", "", x) for x in ls[j:k] if not (lang and re.match(r"  - \*\*~", rest[0]))]
            z = k
            while z < len(ls) and re.match(r"\s+- \*\*", ls[z]): more.append(re.sub(r"^\s+- ", "", ls[z])); z += 1
            if more: out += ["", "    " + "; ".join(more)]
            out.append(""); i = z; continue
        rows = []
        for x in ls[i + 1:j]:
            m = re.match(r"  - \*\*(.+?)\*\*(.*?)(?: <(https?://[^>\s]+)>)?(?: \[ligilo provizota\])?\s*$", x) if "<http" in x else re.match(r"  - \*\*(.+?)\*\*(.*?)()\s*$", x); rows.append((m[1], m[2].strip(), m[3]) if m else (x.strip(" -"), "", None))
        if any(len(r[1]) > 40 for r in rows): out += ls[i:j]; i = j; continue   # places with an entry of their own (chapters, laws): a list
        sites = collections.OrderedDict()
        nolink = [r for r in rows if not r[2]]; general = collections.OrderedDict()
        for r in rows:
            if not r[2]: continue
            if GENERAL.search(r[2]): general.setdefault(r[2], []).append(r)
            else: sites.setdefault(re.sub(r"^(https?://[^/]+).*", r"\1", r[2]), []).append(r)
        sg = re.match(r"- \*\*([^*]+)", l)[1]
        def say(r):
            w = part_words().get((sg, r[0]), "")
            return f"**{r[0]}**" + (f", {w}" if w else "") + (f" {r[1].lstrip(': ')}" if r[1] else "")
        runs = []
        for site, rs in sites.items():
            us = list(dict.fromkeys(r[2] for r in rs)); pre = common(us) if len(us) > 1 else ""
            if pre and pre in us: pre = pre.rsplit("/", 2)[0] + "/"   # an issue whose address is the common part itself: one step higher
            groups = []
            for r in rs:
                if groups and groups[-1][1] == r[2]: groups[-1][0].append(say(r))
                else: groups.append(([say(r)], r[2]))
            parts = [", ".join(ps) + (f" <{u}>" if not pre else f" ([{re.sub(r'(?<=[/=&-])(?=.)', 'BRKHERE', clean(u[len(pre):]))}]({u}))") for ps, u in groups]
            runs.append((f"TPLON{clean(pre)}<...>TPLOFF: " if pre else "") + "; ".join(parts))   # «;» between links, «,» between the issues of one link (the editor, 2026-12-24)
        for u, rs in general.items(): runs.append(f"ĝenerala ligilo <{u}>: " + ", ".join(say(r) for r in rs))
        if nolink:
            lack = [re.sub(r" ?\[ligilo provizota\]", "", say(r)).strip() for r in nolink]
            runs.append(", ".join(lack) + (" [ligilo provizota]" if any("ligilo provizota" in r[1] for r in nolink) else ""))
        out += [(re.sub(r"\.$", "", l) if len(rows) == 1 else l) + ("; " if len(rows) == 1 else "\n\n    ") + ("\n\n    ".join(runs))] + ([] if len(rows) == 1 else [""])
        i = j
    return in_order("\n".join(out))


# ---------------------------------------------------------------- 6. the entries

INTERNAL = re.compile(r"redaktoro|konservita? retpaĝo|sources/|algluaĵ|algluita|eltiraĵ|ekrankopi|\bnia\b|\bniaj\b|[Ll]egita?j? (?:nur|en|20)|legit[aj]+ 20|ne skanit|kopiit|cupel|difektomapo|dosiernumer|\.numbered|dowse/|subskribita|legitaj ĉi tie|^la ero |PRIMARA|PRESENCE|^primara ero|titola? ?kodo|^denaske|PDF-dosiero|^ResourceSpace")
WIKIP = ("Vikipedio en diversaj lingvoj: la titolo de la artikolo, la lingvo kaj la paragrafo (ekz. «Louis-Couturat fr:¶3a», la franca artikolo pri Louis Couturat); "
         "«~» anstataŭas la titolon de la artikolo pri la persono mem")


def clean_entry(e):
    """an entry without what only the project needs: which issues we hold, how a place is written, whose copy was pasted"""
    e = re.sub(r"; ĉiu paĝo en la loko(?: \([^)]*\))?|\. La retejo konservita [^;]*$| \(la numero en la loko\)|, kiel legitaj ĉi tie| \(Sen la presitaj paĝoj [^)]*\)", "", e)
    e = re.sub(r"\[kontrolota: ([^,\]]+), [^\]]*redaktoro[^\]]*\]", r"[kontrolota: \1]", e); e = re.sub(r"[:,] du kopioj, tiu ", ": la kopio ", e).replace(" kaj tiu de la ", " kaj la kopio de la ")
    e = re.sub(r"; la teksto reproduktita rete, citata per alineoj", "; represita rete", e)
    e = re.sub(r"[;,]? (?:ambaŭ|du) kopioj(?:, unu siglo)?(?: \(«[^)]*\))?", "", e)
    e = re.sub(r": la numeroj kaj la jarkolektoj(?=$|[;.,])|; (?:ambaŭ kopioj, )?la numeroj kaj la volumoj", "", e)
    e = re.sub(r"[;,] la loko(?: estas|:) [^;.\[(<]*(?:\((?:«[^»]*»[^«»)]*)*\))?", "", e); e = re.sub(r" \(la loko: [^)]*\)", "", e)
    e = re.sub(r"[;,] (?:ĝia\w*|la) \w+ (?:nomita )?en la (?:loko|etikedo|siglo)(?: \([^)]*\))?", "", e)
    e = re.sub(r"[;,] [^;,.\[]*\ben la etikedo(?: [^;.\[]*)?", "", e)
    e = re.sub(r"; la (?:dato|jaro|numero|volumo)(?: de la (?:numero|artikolo|ludo|afiŝo))?(?=$|[;.\[])", "", e)
    # the issues we hold: the places cited say which are cited; an article named after «ĉi tie» is what is cited
    held = r"(?:la )?(?:artikoloj de la Tekstaro|kajeroj|n-roj?|vol\.|jaro|Anno|p\.|\d|\w+ \d{4}|\w+–\w+ \d{4})"
    e = re.sub(r"[;:,] ĉi tie:? " + held + r"[^\[<]*?(?= \[kompletigota| \[kontrolota| <|$)", "", e)
    e = re.sub(r" \(ĉi tie " + held + r"[^)]*\)", "", e); e = re.sub(r"[;:,] ĉi tie:? ", "; citata: ", e); e = re.sub(r"\(ĉi tie ", "(citata: ", e)
    def par(m):
        parts = [x for x in re.split(r"[;,] ", m[1])]; keep = [x for x in parts if not INTERNAL.search(x)]
        return m[0] if len(keep) == len(parts) else f" ({', '.join(keep)})" if keep else ""
    e = re.sub(r" \(([^()«»]*(?:«[^»]*»[^()«»]*)*)\)", par, e)
    e = re.sub(r", (?:konservita|elŝutita)[^;.,\[]*(?=$|[;.,\[ ])", "", e); e = re.sub(r"[,;] ĝiaj represoj kun sia propra siglo", "", e); e = re.sub(r", niaj transskrib\w+", "", e)
    e = re.sub(r"[;,] (?:laŭ la ŝlosilo|denaske cifereca(?: teksto)?)|(?: el| laŭ) la (?:ŝlosilo|difektita OCR|OCR)(?=[\];,])", "", e)   # inside a bracket too
    e = re.sub(r" ?\[laŭ la ŝlosilo; ", " [", e)
    e = re.sub(r"\](?:\.)?; \[", "] [", e)
    return re.sub(r"\s+([;,.])", r"\1", re.sub(r"\s{2,}", " ", e)).strip().rstrip(";,.").strip() + ("." if e.rstrip().endswith(".") else "")


_PARTS = {}
def part_words():
    """{(siglum, part): words} of the works of many volumes (profiles/SIGLA-PARTS.tsv)"""
    if not _PARTS:
        for l in open(os.path.join(G, "profiles", "SIGLA-PARTS.tsv"), encoding="utf-8"):
            r = l.rstrip("\n").split("\t")
            if not l.startswith("#") and len(r) == 3 and r[0] != "siglum": _PARTS[(r[0], r[1])] = r[2]
    return _PARTS


_EN = {}
def tables():
    """siglum → (the entry printed until now, SIGLA.tsv; the one in good Esperanto, SIGLA-EO.tsv)"""
    if not _EN:
        for f, c in (("SIGLA.tsv", 3), ("SIGLA-EO.tsv", 1)):
            for l in open(os.path.join(G, "profiles", f), encoding="utf-8"):
                r = l.rstrip("\n").split("\t")
                if not l.startswith("#") and len(r) > c and r[0] != "siglum": _EN.setdefault(r[0], {})[f] = r[c]
    return _EN


def entries(t):
    """every «- **Siglo**: entry <address>» of «Referencoj» given its entry from SIGLA-EO.tsv, cleaned; an item's own citation (not the
    work's entry) only cleaned"""
    out, inref = [], False
    for l in t.split("\n"):
        if re.match(r"#{1,2} ", l): inref = bool(re.match(r"#{1,2} Referencoj\s*$", l))
        m = re.match(r"(- \*\*([^*]+)\*\*: )(.*?)((?: <https?://[^>\s]+>)?(?: \[ligilo provizota\])?)\s*$", l) if inref else None
        if m:
            e, now = tables().get(m[2], {}).get("SIGLA-EO.tsv", ""), m[3]
            if m[2] == "Wikip": now = WIKIP
            elif (m[2], "") in part_words(): now = part_words()[(m[2], "")]   # the volumes' words beside the volumes cited
            else:
                # the signed entry always, never an item's own old citation (Jossinet 1998: «Reproduced at … archived 3 May 2006»)
                if e: now = e
                # one report or volume a siglum, its number in the siglum: «3-a Universala Kongreso», not «‹N›-a»
                k = re.match(r"([A-Za-zĉĝĥĵŝŭĈĜĤĴŜŬ]+?)(\d+)(.*)$", m[2])
                if (m[2], "") in part_words(): now = part_words()[(m[2], "")]
                elif k and "‹N›" in (tables().get(k[1], {}).get("SIGLA-EO.tsv", "") or now):
                    now = re.split(r"\*[;:]| \(\d{4}", (tables().get(k[1], {}).get("SIGLA-EO.tsv", "") or now).replace("‹N›-a", f"{k[2]}-a").replace("‹N›a", f"{k[2]}-a"))[0].rstrip("*") + "*"
                now = clean_entry(now)
            l = m[1] + now + m[4]
        out.append(l)
    return "\n".join(out)


# ---------------------------------------------------------------- 7. the lost letters, and the key

def lost_letters(l, sig):
    """«[Kama1983:{18}]» → «[Kama1983:{18}<sub>?</sub>]»: the line's letter is not found any more; whole works and others' lines stay"""
    def one(m):
        b = m[0]
        if b.startswith("[vd. fontoj") or not is_source(b, sig) or re.match(r"\[[^\W\d_a-z][^:\n]{2,60}: [\w.-]{6,}", b): return b
        def item(x):
            s = x[1]
            if s.endswith("</sub>") or not re.search(r"(?::|¶|^\W*\d|l\.)\S*\d\S*$|:\{?[IVXLC\d]+\}?$|:\[[^\]]+\]$", s): return x[0]
            return s + "<sub>?</sub>" + x[2]
        return "[" + re.sub(r"((?:[^;,\[\]]|\[[^\[\]]*\])+)(; |, |$)", item, b[1:-1]) + "]"
    return BR.sub(one, l)


LEGEND = ["Kiel legi la ŝlosilojn (la litero validas por unu fakt-eltirado; la siglo por ĉiam):",
 "**Korĵ2005:120<sub>a</sub>**: la verko Korĵ2005 (sube), ĝia presita paĝo 120, kaj la unua fakto eltirita el ĝi (a, b, c … laŭ ilia ordo, ĉiuj personoj kune).",
 "**Korĵ2005:120<sub>?</sub>**: la litero de la fakto ne estas trovita en la nuna fakt-eltirado: truo, ankoraŭ riparota.",
 "**AmEsp 1910 v7.3:14<sub>a</sub>**: ĉe gazeto la jaro, la volumo (kie ĝi necesas) kaj la numero post la siglo: *Amerika Esperantisto*, 1910, volumo 7, n-ro 3, presita paĝo 14, la unua fakto.",
 "**≈15**: paĝo, kies numero ne legeblas; la numero eltirita el la paĝigo de la numero aŭ de la volumo. **[15]**: paĝo de verko, kiu presas neniujn numerojn, nombrita. "
 "**{14}**: la 14-a paĝo de la skanaĵo, ne presita numero. **[kovrilo]{10}**: la kovrilo, la 10-a paĝo de la skanaĵo.",
 "**¶12**: alineo de tajpita teksto. **l.40**: linio de konservita retpaĝo.",
 "**TPLONhttps://archive.org/details/BelgaEsperantisto_<...>TPLOFF**, verde: ŝablono de la ligiloj, ne mem ligilo. Anstataŭ **<...>** staru tio, kio sekvas la numeron inter krampoj. Tiel "
 "**1912.43** (1912_n043_maj) signifas la adreson https://archive.org/details/BelgaEsperantisto_1912_n043_maj, kaj tio inter la krampoj estas mem la ligilo. Punktokomo disigas la ligilojn; numeroj disigitaj nur per komo havas unu komunan ligilon, ekzemple tiun de la jaro: **1905.3-4** (1905); **1906.6-7**, **1906.8**, **1906.9** (1906).",
 "**ĝenerala ligilo**: la adreso de la tuta kolekto, por la numeroj, kies propran adreson ni ankoraŭ ne trovis. **[ligilo provizota]**: ankoraŭ neniu ligilo."]


def legend(t):
    """the key at the head of «Referencoj», as the reading copy now prints it"""
    m = re.search(r"(?m)^Kiel legi la ŝlosilojn", t)
    if not m: return t
    e = re.compile(r"(?m)^- \*\*").search(t, m.start())
    # the mark that ends the key's small type stands between the key and the entries: kept (else all that follows is set small)
    ends = re.findall(r"PICTUREBLOCK\d+END", t[m.start():e.start() if e else len(t)])
    return t[:m.start()] + "\n\n".join(LEGEND + ends) + "\n\n" + t[e.start() if e else len(t):]


# ---------------------------------------------------------------- 8. no English of ours in print

EN_REF = re.compile(r"\b(?:[Rr]eproduced|[Aa]rchived|[Ss]aved|[Aa]ccessed|[Rr]etrieved|[Ww]eb ?(?:site|page)|[Hh]omepage|[Oo]bituary|[Ee]dited|[Tt]ranslated|[Tt]ranslation|[Rr]eprint(?:ed)?|[Uu]npublished|[Uu]ndated|"
                    r"[Uu]nknown|[Pp]hotograph\w*|[Ee]dition|[Ii]ssue|[Pp]ages?|see also|copy|editors?|publisher|author|the|and|with|from|by|of|which|January|February|March|April|May|June|July|August|September|October|November|December)\b")
EN_TEXT = re.compile(r"\b(?:the|and|with|from|by|was|were|which|that|his|her|this|not|see|only|about|before|after|unknown|editors?|photograph|page|found|same|person|line|lines|read)\b")
NAMES_EN = re.compile(r"\b(?:[A-Z][\w.'’&-]*,? )+(?:(?:of|the|and|for|by|with|from|in|&|de|la) )+(?:the )?[A-Z][\w'’-]*(?:(?:,? (?:(?:of|the|and|for) )*[A-Z][\w'’-]*))*")   # «University of Chicago», «Library of the Royal Society»


def bare(l):
    """a printed line without what may rightly be in another language: quotations, titles, glosses, links, sources, proper names"""
    for _ in range(3): l = re.sub(r"«[^«»]*»|“[^“”]*”|‹[^‹›]*›", " ", l)
    l = re.sub(r"<[^>]*>|\]\([^)]*\)|https?://\S+|(?:File|Dosiero):\S+(?: [^;,)]*\.(?:jpe?g|png))?", " ", l)
    l = re.sub(r"(?<!\w)\*{1,2}[^*\n]+\*{1,2}(?!\w)|(?<!\w)_[^_\n]+_(?!\w)", " ", l) if not re.fullmatch(r"\*[^*].*\*", l) else re.sub(r"_[^_\n]+_", " ", l)
    l = re.sub(r"(?:\b[A-Z][\w'’-]* ){1,6}(?=\[)", " ", l)   # a foreign proper name with its gloss after it
    l = re.sub(r"\bEdition Iltis\b", " ", l)   # Haupenthal's publishing house at Schliengen, a German name (2026-12-25)
    return re.sub(NAMES_EN, " ", BR.sub(" ", l))


def english(md):
    """[(line, words)]: English that is ours in a biography about to be printed. In «Referencoj» one such word is enough, but for two
    sorts that names carry («the», «of»: two of them); in the text three different ones in a line"""
    out, inref = [], False
    for l in md.split("\n"):
        if re.match(r"#{1,2} ", l): inref = bool(re.match(r"#{1,2} Referencoj\s*$", l))
        if not l.strip() or l.startswith(("```", "\\", "PICTUREBLOCK")): continue
        b = bare(l)
        if inref:
            w = EN_REF.findall(re.sub(r"^- \*\*[^*]+\*\*:", "", b)); weak = {"the", "and", "with", "from", "by", "of", "which", "May", "March"}
            if [x for x in w if x not in weak] or len({x for x in w if x in weak}) >= 2: out.append((l.strip(), sorted(set(w))))
        else:
            w = set(EN_TEXT.findall(b))
            if len(w) >= 3: out.append((l.strip(), sorted(w)))
    return out


NOWORKS = "*Mankas verkoj en bibliotekaj katalogoj.*"

def no_catalogue(t):
    """«Verkoj laŭ la fontoj» of a person whose works no library catalogue gave: said at its head (the editor, 2026-12-24)"""
    m = re.search(r"(?m)^#+ (?:\d+\. )?Verkoj laŭ la fontoj\s*$", t)
    if not m: return t
    n = re.compile(r"(?m)^#").search(t, m.end()); s = t[m.end():n.start() if n else len(t)]
    return t if "**En bibliotekaj katalogoj" in s else t[:m.end()] + "\n\n" + NOWORKS + "\n" + t[m.end():]


def tex_marks(x):
    """the marks of fold_places() after tex_md: the template green and breakable, the breaks inside a link's words"""
    def tpl(m): return "\\tplon{}" + re.sub(r"(?<=[/=&_])(?=[^/])", r"\\allowbreak{}", m[1].replace("\\_", "_")).replace("_", "\\_") + "\\tploff{}"
    return re.sub(r"TPLON(.*?)TPLOFF", tpl, x).replace("BRKHERE", "\\allowbreak{}")


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2 or a[0] not in ("check", "renumber", "links"): sys.exit(__doc__)
    tag = a[1]; stems = a[2:] or sorted(p.split(os.sep)[-2] for p in glob.glob(os.path.join(G, "smelt", "*", f"S4-LABELLED-{tag}.md")))
    if a[0] == "links":
        got = collections.Counter()
        for s in stems:
            t = open(os.path.join(G, "smelt", s, f"S4-LABELLED-{tag}.md"), encoding="utf-8").read(); r = re.search(r"(?m)^## Referencoj", t); cur = ""
            for l in t[r.start():t.find("\n## 2. ", r.start())].split("\n") if r else []:
                m = re.match(r"- \*\*([^*]+)\*\*", l); cur = m[1] if m else cur
                m = re.match(r"  - \*\*([^*]+)\*\*.*?(?:<(https?://[^>]+)>)?\s*$", l)
                if m and cur != "Wikip" and (not m[2] or GENERAL.search(m[2])): got[(cur, m[1], m[2] or "")] += 1
        p = os.path.join(G, "smelt", f"LINKS-GENERAL-{tag}.tsv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("siglum\tplace\tthe general address (empty: none)\tbiographies\n" + "".join("\t".join(k) + f"\t{n}\n" for k, n in sorted(got.items())))
        by = collections.Counter(); [by.update({k[0]: 1}) for k in got]
        print(f"{len(got)} issues or places of {len(by)} works without an address of their own ({sum(got.values())} places in the biographies): {by.most_common(15)}; {os.path.relpath(p, G)}"); return
    bad = n = left = files = 0
    for s in stems:
        for kind in ("S4-LABELLED", "S4-VIEW"):
            p = os.path.join(G, "smelt", s, f"{kind}-{tag}.md")
            if not os.path.exists(p): continue
            t = open(p, encoding="utf-8").read()
            if a[0] == "renumber":
                u, _ = renumber(t)
                if gap(u): sys.exit(f"{s}: {gap(u)} after the mending")
                if u != t:
                    files += 1
                    if "--write" in sys.argv: open(p, "w", encoding="utf-8").write(u)
            elif kind == "S4-LABELLED":
                g = gap(t)
                if g: bad += 1; print(f"{s}: {g}")
                x, y = part1(t); _, k, l = pointers(t[x:y]); n += k; left += l
    print(f"{files} files {'mended' if '--write' in sys.argv else 'to mend (--write)'}" if a[0] == "renumber"
          else f"{len(stems)} biographies: {bad} with a fault in the numbering; pointers in years: {n} print as sections, {left} stay in words")


if __name__ == "__main__": main()
