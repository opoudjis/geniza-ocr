#!/usr/bin/env python3
r"""journal-authors.py — who signed the piece: the author of each judgement in a periodical (the dress runbook, step 10g).

    python3 tools/journal-authors.py pack    SOURCE … --tag TAG [--again] [--items REGEX] [--far N] [--jobs N] [--write]
    python3 tools/journal-authors.py collect FOLDER [--write]
    python3 tools/journal-authors.py check   FOLDER [--seed N] [--certain 10 --news 10 --other 5 --likely 15] [--from A --to B]
    python3 tools/journal-authors.py forms   TABLE [--hand FILE] [--show] [--write]

WHY. The editor, 2026-12-23, proofing Cart: a judgement put on a journal instead of its author is wrong.

pack     (steps 2 and 3) From profiles/by-source/<SOURCE>-dowse.md the lines «juĝo», «karaktero», «interpreto», «historiografio» about the people
         with a smelt folder (in a line's «kun:» too), but for those that name their voice. A stale «l. K» is mended for the
         package by the assembler's own repin_line(). Places asked before (every KEY.tsv in smelt/authors-signed*/) are left out,
         unless --again. Near places make one block: the text whole from 12 lines above a mark to 30 below, then only possible
         headings and signatures to 320 lines on. Prints the price. With --write: smelt/authors-signed-<TAG>/ (PLACES, BRIEF,
         KEY.tsv) and smelt/AUTHORS-SIGNED-LAUNCHES-<TAG>.md, each launch under 2 million tokens. IT LAUNCHES NOTHING: the
         price goes to the editor first. The brief: ocr/method/AUTHORS-SIGNED-BRIEF-2026-12-24.md.
collect  (step 4) The readers' ANSWERS into smelt/authors/SIGNED-<name>-<date>.tsv; each name looked for within two lines of its line
         (missing: «certain» becomes «likely»). The column «use»: name, quoted, or journal (one signature under a rubric
         other than news by country or town, which the brief has the reader call «news rubric»; a translator; a name not found; «evident»). Beside the answers, by hand: CORRECTIONS.tsv (mark, kind, name, line, title,
         certain_or_likely, reason, by) and NOTSHOWN.tsv (mark, why): marks whose signature a check could not confirm.
check    (step 4) A seeded sample by sort, printed for the eye: the mark, the signature, what stands out between them.
forms    (step 5) The names of a SIGNED table in their right forms, smelt/authors/RIGHT-FORMS-<name>-<date>.tsv: first the forms settled
         before (every RIGHT-FORMS-*.tsv) and --hand; then names that scanned cleanly; then close matches to a name known in the
         same journal (0.92 certain, 0.84 probable). The rest stays blank (the journal keeps the piece) and is listed by --show.

Not here: step 1, the table of articles (each journal's index is its own; smelt/authors/au1.py to au3.py did Literatura Foiro's).
Dry without --write; every file create-only. Reads the facts, writes only the files named. Garak, 2026-12-24, out of the working
scripts of 2026-12-23 (smelt/authors/au*.py, cut2.py, big1.py to big3.py, collect.py), which stay as the record of that run."""
import argparse, collections, csv, datetime, difflib, glob, importlib.util, json, multiprocessing, os, random, re, sys, textwrap, unicodedata

T = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(T); sys.path.insert(0, T)
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza") + "/"; S = G + "smelt/"; A = S + "authors/"
BRIEF = G + "ocr/method/AUTHORS-SIGNED-BRIEF-2026-12-24.md"
csv.field_size_limit(10 ** 9)
FAR_ = [320]; UP, DOWN, FAR, FARUP, GAP, MOST = 12, 30, 320, 120, 120, 10     # a block: lines round a mark; how far for signatures and headings; places joined; marks at most
BLOCK, PART, READER, LAUNCH = 30000, 33000, 180000, 1960000      # characters a block, a part, a reader (half its last part over); tokens a launch
RATE = .59                                                       # tokens a character of scanned text (two blocks of 2026-12-23)
fold = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))
bare = lambda s: re.sub(r"[^a-z0-9]", "", fold(s)); letters = lambda s: re.sub(r"[^a-z]", "", fold(s)); flat = lambda s: re.sub(r"[\W_]", "", s.lower())

def rows(p): return list(csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))
def table(p, head, body):
    with open(p, "x", encoding="utf-8", newline="") as fh: w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(head); w.writerows(body)
    print("written", os.path.relpath(p, ROOT), len(body), "rows")

_K, _T = {}, {}
def text(key):
    """An item's text, by lines (the item key of a locator)."""
    if not _K: _K.update({r["key"]: r["item"] for r in rows(G + "OCR-ITEM-TABLE.tsv") if r.get("key")})
    if key not in _T:
        i = _K.get(key, key); p = next((q for q in ([f"{G}sources/ocr-work/{key}.txt"] if key.endswith(".numbered") else []) + [f"{G}sources/ocr-preferred/{i}.txt", f"{G}sources/ocr-work/letters/{i}.numbered.txt", f"{G}sources/ocr-work/{i}.numbered.txt", f"{G}sources/born-digital-text/{i}.txt"] if os.path.exists(q)), None)
        if len(_T) > 300: _T.pop(next(iter(_T)))
        _T[key] = open(p, encoding="utf-8", errors="replace").read().split("\n") if p else []
    return _T[key]

# --- the lean cut: which lines can hold a signature or byline (S), a heading or an ending (H); about 97 in 100 of the known signatures are kept
U = "A-ZĈĜĤĴŜŬÉÈÀÖÜÄÓÍÑŁČŠŽ"; l_ = "a-zĉĝĥĵŝŭéèàöüäóíñłčšž"
TI = r"(?:(?:Prof|Dr|D-?ro|S-?r?o|F-?ino|S-?ino|Sro|Dro|Fino|Sino|Prof-?o|Kom|Com|Kap|Gen|Rev|Mr|Mrs|Miss|M|Mme|Mlle|Abbé|Pastro|Grafo|Barono|L|La)[.,'’”\"]*[a-z\"”]{0,3}[ .,]+)*"
INI = rf"(?:[{U}]{{1,2}}[{l_}]{{0,2}}[.,][ -]?){{1,4}}"
NAME = rf"(?:[{U}][{l_}'’.-]+|[{U}][{U}{l_}'’.-]+)"
END = r"[\W\d_]{0,8}$"
PAT = [
 ("S", re.compile(rf"^[\W\d_]{{0,8}}{TI}(?:{INI} ?)?(?:{NAME}[ ,.]*){{0,4}}{END}")),                       # a name alone on its line or column
 ("S", re.compile(rf"[—–=~»«.!?)\]:] ?[—–=~-]+ ?\(?{TI}(?:{INI}|(?:{INI} ?)?{NAME}(?: {NAME}){{0,2}}\.?)(?=\W|$)")),  # «. — C. B.», «. — ĈARLO BOURLET.» anywhere in the line
 ("S", re.compile(rf"[{l_}»!?.)] ?[—–-] ?(?:[{U}]\. ?){{1,4}}{END}")),
 ("S", re.compile(rf"\b{TI}(?:[{U}]\. ?){{1,3}}{NAME}[.,]?{END}")),                                         # line ends with «P. Christaller.»
 ("S", re.compile(rf"\b(?:[{U}]{{3,}}[ .,'-]*){{1,4}}{END}")),                                              # line ends in capitals
 ("S", re.compile(rf"(?:^|[|]|\s{{2,}})\W*(?:De|de|Verkis|Verkita de|Originale verkita|Tradukis|Trad\.|Esperantigis|Par|By|by|Von|von|Por|Far|Kompilis|Kolektis|Raportis|Kaporto verkita de|Raporto verkita de)\b.{{0,14}}[{U}]")),
 ("S", re.compile(rf"(?i)\b(?:Tiel|Jen|Ainsi|Thus|So) (?:konklud|skrib|dir|parol|fin|opini|écri|parl|writ|schreib)\w+")),
 ("S", re.compile(r"(?i)\b(?:la|le|the|die) (?:redakci|redakto|rédact|editor|komitato|sekretario|secrétaire|prezidanto)\w*\W*$|^\W*(?:red|n\. ?d\. ?l\. ?r|noto de la red)\w*\W")),
 ("S", re.compile(rf"(?:^|[.!?»”\")—–:-]) ?\W{{0,4}}{TI}(?:{INI} ?)?(?:(?:de|von|van|di|of|le|la|du) )*{NAME}(?:[ -]{NAME}){{0,2}}[.,]? ?\([{U}][^()]{{2,40}}\)?{END}")),   # «R. de Ladewe (Hamburgo).»
 ("S", re.compile(rf"(?:^|[.!?»”\")—–:]) ?\W{{0,4}}{TI}(?:[{U}][{l_}]{{0,2}}[.,:] ?){{1,3}}(?:(?:de|von|van|di|le|la|du) )*{NAME}(?:[ -]{NAME}){{0,1}}[.,]?(?:$|[ ]?\W*$| [{U}{l_}])(?<![{l_}] )")),   # «F. de Ménil.» after a stop
 ("S", re.compile(rf"^\W{{0,6}}(?:{INI} ?)?(?:de |De |DE )?[{U}]{{4,}}(?:[ -][{U}]{{3,}}){{0,2}}[.,] ")),   # capitals at the head of the left column
 ("S", re.compile(rf"[.!?»] ?[—–-] ?[{l_}]{{2,4}}\.?{END}")),
 ("S", re.compile(rf"[.!?»…)] [\W\d]{{0,6}}{TI}{NAME}[.,]?{END}")),   # «… esperas. Traut.»
 ("S", re.compile(rf"(?i:trad(?:ukis|\.)?|esperantigis|verkis)\b.{{0,8}}(?:[{U}][{l_}.,]* ?){{1,3}}{NAME}?{END}")),
 ("H", re.compile(r"^=== (?!¶)")),
 ("H", re.compile(rf"^[^{l_}]{{4,70}}$")),
 ("H", re.compile(r"[*_=—–-]{3,}\W*$|^\W*[x*][ x*]*\W*$|(?i:\bfino\b|\bsekvo\b|daŭrigota|à suivre|la suite)")),
]
def which(line):
    if not line.strip() or line.startswith("=== ¶"): return ""
    segs = [line] + [x for x in re.split(r"\s*[|¦]\s*|\s{3,}", line) if x.strip() and x != line]
    for k, p in PAT:
        for s in segs:
            if len(s) > 400: s = s[:60] + " " + s[-120:]
            if p.search(s): return k
    return ""

def show(L, i, marks, words):
    s = re.sub(r"\s{4,}", "   ", L[i - 1].rstrip()); g = (">>" if i in marks else "") + str(i) + " "
    if len(s) <= 420: return g + s
    if i in marks:                                   # a whole page on one line: the part round the words, and what follows
        q = re.findall(r"\w{5,}", words.get(i, "")); p = next((s.find(x) for x in q if s.find(x) >= 0), 0); s = ("… " if p > 500 else "") + s[max(0, p - 500):p + 1800]
        return "\n".join(g + x if k == 0 else "   " + x for k, x in enumerate(textwrap.wrap(s, 160)))
    return g + s[:200] + " … " + s[-200:]

def blocks_of(job):
    """One item's places -> its blocks [(marks, body, {mark: its facts})], and how many places found no text."""
    it, places = job; L = text(it); q, bad = {}, 0
    for n in sorted(places):
        if n > len(L): bad += 1; continue
        m = n if L[n - 1].strip() else min((i for i in range(max(1, n - 12), min(len(L), n + 12) + 1) if L[i - 1].strip()), key=lambda i: abs(i - n), default=n)
        q.setdefault(m, []).extend(places[n])
    cl, w, out = [], {}, []
    for n in sorted(q):
        if cl and n - cl[-1][-1] <= GAP and len(cl[-1]) < MOST: cl[-1].append(n)
        else: cl.append([n])
    def W(i):
        if i not in w: w[i] = which(L[i - 1])
        return w[i]
    todo = [(c, FAR_[0]) for c in cl][::-1]
    while todo:
        c, far = todo.pop(); r = set()
        for n in c:
            a, b = max(1, n - UP), min(len(L), n + DOWN); r |= {i for i in range(a, b + 1) if L[i - 1].strip() and not L[i - 1].startswith("=== ¶")}
            r |= {i for i in range(b + 1, min(len(L), n + far) + 1) if W(i)}
            r |= {i for i in range(max(1, n - FARUP), a) if W(i) == "H" or (W(i) and PAT[5][1].search(L[i - 1]))}
        words = {n: q[n][0]["quotation"] for n in c}; o = ["    mark %s = line %d: %s | its words: «%s»" % (chr(97 + x), n, q[n][0]["statement"][:180], q[n][0]["quotation"][:80]) for x, n in enumerate(c)]; last = None
        for i in sorted(r):
            if last and i > last + 1 and any(L[j - 1].strip() for j in range(last + 1, i)): o.append("…")
            s = show(L, i, set(c), words); o.append(s.replace(">>", ">>" + chr(97 + c.index(i)) + " ", 1) if i in c else s); last = i
        if sum(map(len, o)) + len(o) > BLOCK and (len(c) > 1 or far > 120):
            if len(c) > 1: h = len(c) // 2; todo += [(c[h:], far), (c[:h], far)]
            else: todo.append((c, far - 60))
            continue
        out.append(dict(item=it, marks=c, body="\n".join(o), facts={n: q[n] for n in c}))
    return out, bad

def people():
    """{the slug of a person's head: smelt folder}, and each folder's labelled profile, the newest."""
    import names_register as NR
    sl = lambda s: re.sub(r"[^a-z0-9]+", "-", NR._fold(s).lower()).strip("-"); H, P = {}, {}
    for d in sorted(glob.glob(S + "*/")):
        p = sorted((x for x in glob.glob(d + "PROFILE-LABELLED-*.md") if "-before-" not in x), key=lambda x: (re.search(r"LABELLED-([\dA-Za-z-]+)", x)[1], os.path.getmtime(x)))
        if not p:                                         # Couturat's folder is older: frozen profiles, no labels
            z = sorted(glob.glob(d + "PROFILE-FROZEN-*.md")); n = collections.Counter(re.findall(r"^- \$\$\$ (.+?) \$\$\$", open(z[-1], encoding="utf-8").read(), re.M)) if z else None
            if n: H[sl(n.most_common(1)[0][0])] = os.path.basename(d[:-1])
            continue
        n = collections.Counter(re.findall(r" : \$\$\$ (.+?) \$\$\$", open(p[-1], encoding="utf-8").read())); who = os.path.basename(d[:-1])
        if n: H[sl(n.most_common(1)[0][0])] = who; P[who] = p[-1]
    return H, P, sl

def labels(who, P):
    """The citation labels in the profiles of WHO: by item, page and statement; by item, page and quotation."""
    L1, L2 = {}, {}
    for f in {P[w] for w in who if w in P}:
        for l in open(f, encoding="utf-8"):
            m = re.match(r"(.+?) : L\d+ : (?:- ?)?\$\$\$", l)
            if not m: continue
            q = l.split(" · "); i = next((i for i, x in enumerate(q) if re.match(r"[A-Za-z0-9][\w.-]+, (?:PDF|¶) \d+", x.strip())), None)
            if i is None or i < 3: continue
            it, pdf = re.match(r"([\w.-]+), (?:PDF|¶) (\d+)", q[i].strip()).groups()
            L1.setdefault((flat(it), pdf, flat(q[i - 2])[:60]), m[1].strip()); L2.setdefault((flat(it), pdf, flat(q[i - 1])[:40]), m[1].strip())
    return L1, L2

VOICE = re.compile(r"↤|; (?:de|far|voĉo):? [A-ZĈĜĤĴŜŬ]{3}|; juĝas [A-ZĈĜĤĴŜŬ]"); JUDGE = re.compile(r"\{(juĝo|karaktero|interpreto|historiografio)\b")
_N = type("_N", (dict,), {"__missing__": lambda s, k: s.setdefault(k, "".join(c for c in unicodedata.normalize("NFKD", chr(k)) if c.isalnum()))})()
def quick(s): return s.lower().translate(_N)              # the assembler's _rp_norm(), letter for letter the same, a table instead of a loop
_Q = {}
def by_quotation(item, n, quotation):
    """A text numbered by paragraphs («=== ¶ P ===», a paragraph a line): the line that holds the quotation, if only one does; else the line cited."""
    if item not in _Q: _Q[item] = [quick(x) for x in text(item)]
    L = _Q[item]; a = max((quick(x) for x in re.split(r"…|\.\.\.|\[[^\]]*\]", quotation)), key=len, default="")
    if len(a) < 12 or (0 < n <= len(L) and a in L[n - 1]): return n
    at = [i for i, x in enumerate(L, 1) if a in x]; return at[0] if len(at) == 1 else n
def pack(a):
    FAR_[0] = getattr(a, "far", FAR); H, P, sl = people(); sp = importlib.util.spec_from_file_location("dfa", T + "/dowse-facts-assemble.py"); DFA = importlib.util.module_from_spec(sp); sp.loader.exec_module(DFA); DFA._rp_norm = quick
    gone = [s for s in a.sources if not os.path.exists(G + f"profiles/by-source/{s}-dowse.md")]
    if gone: sys.exit("no facts file under profiles/by-source/ for: " + ", ".join(gone))
    done, top = set(), 0
    for p in glob.glob(S + "authors-signed*/KEY.tsv"):
        for r in rows(p): done |= {(r["item"], int(r["line_cited"])), (r["item"], int(r["line_used"]))}; top = max(top, int(re.search(r"\d+", r["mark"])[0]))
    c = collections.Counter(); by = collections.defaultdict(dict)
    for s in a.sources:
        f = G + f"profiles/by-source/{s}-dowse.md"
        for l in open(f, encoding="utf-8"):
            if not l.startswith("- $$$") or not JUDGE.search(l): continue
            h = sl(l[6:l.find(" $$$", 6)]); who = [H[h]] if h in H else []; k = re.search(r"\{[^{}]*?; kun: ([^{}]*)\}", l)
            who += [H[x] for x in (sl(re.sub(r"\(.*?\)", "", y)) for y in re.split(r" kaj |, ", k[1])) if x in H] if k else []
            if not who: c["judgements about no one with a smelt folder"] += 1; continue
            if VOICE.search(l): c["name their voice already"] += 1; continue
            m = re.search(r" · ([A-Za-z0-9][\w.-]+), (?:PDF|¶) (\d+)(?: \(prese ([^)]*)\))?, l\. (\d+)", l); q = l.rstrip("\n").split(" · "); i = next((i for i, x in enumerate(q) if re.match(r"[A-Za-z0-9][\w.-]+, (?:PDF|¶) \d+", x.strip())), None)
            if not m or i is None or i < 3: c["without a line number"] += 1; continue
            if a.items and not re.search(a.items, m[1]): c["other items"] += 1; continue
            n0 = int(m[4])
            if not a.again and (m[1], n0) in done: c["asked before"] += 1; continue
            if ", ¶ " in q[i]: n = by_quotation(m[1], n0, q[i - 1])
            else: new, how = DFA.repin_line(l.rstrip("\n")); n = int(re.search(r", PDF \d+(?: \(prese [^)]*\))?, l\. (\d+)", new)[1]); c["line number mended for the package"] += n != n0
            if not a.again and ((m[1], n0) in done or (m[1], n) in done): c["asked before"] += 1; continue
            c["to ask"] += 1; by[m[1]].setdefault(n, []).append(dict(source=s, item=m[1], pdf=m[2], cited=n0, how="as cited" if n == n0 else "re-pinned", person="; ".join(who), kind=q[1], statement=q[i - 2], quotation=q[i - 1]))
    print("; ".join(f"{k}: {v}" for k, v in c.items()) or "no judgement lines")
    if not by: return 0
    jobs = sorted(by.items())
    if a.jobs > 1:
        with multiprocessing.get_context("fork").Pool(min(a.jobs, 6)) as pool: R = pool.map(blocks_of, jobs, chunksize=4)
    else: R = [blocks_of(j) for j in jobs]
    B = [b for r, _ in R for b in r]; lost = sum(x for _, x in R); L1, L2 = labels({w for v in by.values() for x in v.values() for f in x for w in f["person"].split("; ")}, P); pre = collections.defaultdict(collections.Counter)
    for b in B:
        for v in b["facts"].values():
            for f in v:
                k = (flat(f["item"]), f["pdf"]); f["label"] = L1.get(k + (flat(f["statement"])[:60],)) or L2.get(k + (flat(f["quotation"])[:40],)) or ""
                if ":" in f["label"]: pre[f["item"]][f["label"].rsplit(":", 1)[0]] += 1
    n = max(top, 9999)
    for b in B:
        n += 1; f = b["facts"][b["marks"][0]][0]; b["id"] = "B%05d" % n; b["siglum"] = pre[b["item"]].most_common(1)[0][0] if pre.get(b["item"]) else f["source"]
        for v in b["facts"].values():
            for x in v: x["label"] = x["label"] or (b["siglum"] + ":?" if pre.get(b["item"]) else "")
        b["txt"] = "=== %s | %s | %s, PDF %s\n%s" % (b["id"], b["siglum"], b["item"], f["pdf"], b["body"])
    size = lambda p: sum(len(b["txt"]) + 2 for b in p); est = lambda r: int(sum(map(size, r)) * RATE + 20000 + sum(len(p) for p in r) * 260 + sum(len(b["marks"]) for p in r for b in p) * 130)
    parts, readers, L = [[]], [[]], [[]]
    for b in B:
        if parts[-1] and size(parts[-1]) + len(b["txt"]) > PART: parts.append([])
        parts[-1].append(b)
    for p in parts:
        if readers[-1] and sum(map(size, readers[-1])) + size(p) / 2 > READER: readers.append([])
        readers[-1].append(p)
    for r in readers:
        if L[-1] and sum(map(est, L[-1])) + est(r) > LAUNCH: L.append([])
        L[-1].append(r)
    marks = sum(len(b["marks"]) for b in B); tot = sum(map(est, readers))
    print(f"{len(by)} issues, {len(B)} blocks, {marks} places, {lost} past the end of their text or with none; {len(readers)} readers in {len(L)} launches; PRICE about {tot:,} tokens ({tot // max(1, marks):,} a place)")
    for i, rs in enumerate(L, 1): print(f"  launch {i}: {len(rs)} readers, {sum(len(b['marks']) for r in rs for p in r for b in p)} places, {sum(map(est, rs)):,} tokens")
    if not a.write: print("(dry: --write makes the packages and the launch file; nothing is ever launched from here)"); return 0
    O = S + f"authors-signed-{a.tag}/"; F = S + f"AUTHORS-SIGNED-LAUNCHES-{a.tag}.md"
    for p in (O, F):
        if os.path.exists(p): sys.exit(f"refusing: {os.path.relpath(p, ROOT)} exists (another --tag)")
    BR = open(BRIEF, encoding="utf-8").read(); os.makedirs(O); key, doc = [], [f"# Who signed the piece: {', '.join(a.sources)} ({datetime.date.today()})", "", f"NOT TO BE PASTED BEFORE THE EDITOR'S YES to its price: about {tot:,} tokens, {len(readers)} readers, {marks} places. One launch a message. Each reader saves its answers part by part. When back: tools/journal-authors.py collect authors-signed-{a.tag}", ""]
    for li, rs in enumerate(L, 1):
        ent = []
        for ri, r in enumerate(rs, 1):
            nm = "N%02d-%02d" % (li, ri); pl = []
            for pi, p in enumerate(r, 1):
                f, an = f"PLACES-{nm}-p{pi}.txt", f"ANSWERS-{nm}-p{pi}.md"; open(O + f, "x", encoding="utf-8").write("\n\n".join(b["txt"] for b in p) + "\n")
                pl.append(f"{pi}. Read `{O}{f}` ({len(p)} blocks, {sum(len(b['marks']) for b in p)} marks, {p[0]['id']} to {p[-1]['id']}); write `{O}{an}`")
                key += [[b["id"] + chr(97 + x), f"{nm}-p{pi}", b["siglum"], y["label"], y["source"], b["item"], y["pdf"], y["cited"], m, y["how"], y["person"], y["kind"], y["statement"], y["quotation"]] for b in p for x, m in enumerate(b["marks"]) for y in b["facts"][m]]
            open(O + f"BRIEF-{nm}.md", "x", encoding="utf-8").write(BR.replace("{R}", nm).replace("{TAG}", a.tag).replace("{PARTS}", "\n".join(pl))); ent.append(f"authors-signed-{a.tag}/BRIEF-{nm}.md>ANSWERS-{nm}-p{len(r)}.md>w")
        doc += [f"## Launch {li}: {len(rs)} readers, about {sum(map(est, rs)):,} tokens", "```", "Workflow tools/workflows/carney-readers.js, args: " + json.dumps({"smelt": ent}, ensure_ascii=False), "```", ""]
    table(O + "KEY.tsv", "mark part siglum label source item pdf line_cited line_used how person kind statement quotation".split(), key); open(F, "x", encoding="utf-8").write("\n".join(doc))
    got, names = collections.Counter(), set()          # every file named is there; every mark in the parts is in the key, once, and stands at its line
    for f in glob.glob(O + "BRIEF-*.md"): s = open(f, encoding="utf-8").read(); assert "{" not in s, f; names |= {os.path.basename(x) for x in re.findall(r"Read `([^`]+)`", s)}
    for f in glob.glob(O + "PLACES-*.txt"):
        for b in open(f, encoding="utf-8").read().split("\n=== "):
            i = re.match(r"(?:=== )?(B\d{5}) \|", b); d = re.findall(r"^    mark ([a-j]) = line", b, re.M); got.update(i[1] + x for x in d); assert sorted(set(re.findall(r"^>>([a-j]) ", b, re.M))) == sorted(d), (f, i[1])
    assert names == {os.path.basename(f) for f in glob.glob(O + "PLACES-*.txt")} and set(got) == {k[0] for k in key} and max(got.values()) == 1
    print("written", os.path.relpath(F, ROOT), "| checked: every file named is there, every mark once"); return 0

# --- the answers
KINDS = {"signed", "initials", "pen name", "redaction", "quoted", "evident", "unsigned", "unclear"}
TRANS = re.compile(r"(?i)^\W*(trad|tradukis|esperantigis|el la .* trad)\b"); TRANS2 = re.compile(r"(?i)translator of|translator.s (?:initials|name|sign)|is the translator|signed by (?:the )?translator|translated by|«trad")   # a translator is not the author (block 2)
def folder(x):
    O = x if os.path.isabs(x) else S + x
    if not os.path.exists(O + "/KEY.tsv"): sys.exit(f"no KEY.tsv in {O}")
    return O.rstrip("/") + "/"
def answers(O):
    """-> (the key by mark, {mark: [kind, name, line, title, sure, reason]}, lines not understood, marks given twice)."""
    KEY, X, bad, twice = collections.OrderedDict(), {}, [], []
    for r in rows(O + "KEY.tsv"): KEY.setdefault(r["mark"], []).append(r)
    for f in sorted(glob.glob(O + "ANSWERS-*.md")):
        part = os.path.basename(f)[8:-3]
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if not l or l.startswith("Fino"): continue
            p = [x.strip() for x in l.strip("`").split(" | ")]; m = re.fullmatch(r"(B\d{4,5})([a-j]+)", p[0].replace(" ", "").replace(",", ""))
            if not m or len(p) < 7 or p[1].lower() not in KINDS or p[5].lower() not in ("certain", "likely"): bad.append((part, l[:160])); continue
            for x in m[2]:
                k = m[1] + x
                if k not in KEY or KEY[k][0]["part"] != part: bad.append((part, "a mark not of this part: " + k)); continue
                if k in X: twice.append(k); continue
                X[k] = [p[1].lower(), p[2], p[3], p[4], p[5].lower(), " | ".join(p[6:])]
    if os.path.exists(O + "CORRECTIONS.tsv"):          # after a check, a row a mark; the readers' files stay as they are
        for r in rows(O + "CORRECTIONS.tsv"): X[r["mark"]] = [r["kind"], r["name"], r["line"], r["title"], r["certain_or_likely"], r["reason"] + " [mended, " + r["by"] + "]"]
    return KEY, X, bad, twice
def use(kind, name, sure, why, chk):
    """What the checks of 2026-12-23 and 24 allow: «name», «quoted», or «journal»."""
    if kind == "quoted" and sure == "certain" and chk == "name at its line": return "quoted"
    if kind not in ("signed", "initials", "pen name") or chk != "name at its line": return "journal"
    if sure == "certain" or not re.search(r"(?i)rubric|closes the (column|news|series|chronicle|notices)", why): return "name"
    return "name" if re.search(r"(?i)news rubric|by (country|town|city|place)|countries|towns|town news", why) and not re.search(r"(?i)press|review|book|bibliograph|chronicle|notices? of", why) else "journal"
def collect(a):
    O = folder(a.folder); KEY, X, bad, twice = answers(O); NOT = {r["mark"] for r in rows(O + "NOTSHOWN.tsv")} if os.path.exists(O + "NOTSHOWN.tsv") else set(); NOT |= set(a.not_shown.split(",")) - {""}; out, c, off = [], collections.Counter(), []
    for k, (kind, name, line, title, sure, why) in X.items():
        chk = ""
        if name not in ("", "-"):
            n = re.search(r"\d+", line); L = text(KEY[k][0]["item"]); w = [x for x in re.split(r"[\s.,;:()«»]+", name) if x]; q = bare(max(w, key=len)) if w else ""; z = bare("".join(L[max(0, int(n[0]) - 3):int(n[0]) + 2])) if n else ""
            chk = "name at its line" if q and z and (q in z or bare(name) in z) else "NAME NOT AT ITS LINE"
            if chk.startswith("NAME"): off.append((k, name, line)); sure = "likely"
        u = "journal" if k in NOT or TRANS.search(name) or TRANS2.search(why) else use(kind, name, sure, why, chk); c[(kind, sure if name not in ("", "-") else "")] += 1; c[("USE", u)] += 1
        out += [[r["label"], kind, name, sure, line, u, title, why, chk, r["person"], r["source"], r["item"], r["pdf"], r["line_used"], r["kind"], r["statement"], k] for r in KEY[k]]
    miss = [k for k in KEY if k not in X]; print(f"marks answered {len(X)} of {len(KEY)}; missing {len(miss)}, in the parts {sorted({KEY[k][0]['part'] for k in miss})[:40]}; twice {len(twice)}; lines not understood {len(bad)}")
    [print("  NOT UNDERSTOOD", *b) for b in bad[:20]]; print("name not at its line:", len(off), off[:12]); [print("  %5d  %s %s" % (n, *k)) for k, n in sorted(c.items(), key=lambda x: -x[1])]
    if a.write:
        nm = re.sub(r"^authors-signed-?", "", os.path.basename(O[:-1])) or "1"
        table(A + f"SIGNED-{nm}-{datetime.date.today()}.tsv", "place kind name_as_signed certain_or_likely line_of_signature use title reason check person source item pdf line fact_kind statement mark".split(), out)
    return 0
def check(a):
    O = folder(a.folder); KEY, X, _b, _t = answers(O); seen, Y = set(), []
    for k, v in sorted(X.items()):
        b = (k[:-1], v[1], v[2])
        if v[0] in ("signed", "initials", "pen name") and re.search(r"\d", v[2]) and v[1] != "-" and b not in seen: seen.add(b); Y.append((k, v))
    sort = lambda w: "other rubric" if re.search(r"(?i)rubric", w) and re.search(r"(?i)other rubric|press|review|book|bibliogr|chronicle", w) else "news rubric" if re.search(r"(?i)rubric|closes the (column|news|series)", w) else "likely, no rubric"
    g = collections.defaultdict(list); [g["certain" if v[4] == "certain" else sort(v[5])].append((k, v)) for k, v in Y]; print("signed answers:", {k: len(v) for k, v in g.items()}); random.seed(a.seed)
    Z = [(s, x) for s, n in (("certain", a.certain), ("news rubric", a.news), ("other rubric", a.other), ("likely, no rubric", a.likely)) for x in random.sample(g[s], min(n, len(g[s])))]
    for i, (s, (k, v)) in enumerate(Z, 1):
        if not a.first <= i <= a.last: continue
        r = KEY[k][0]; L = text(r["item"]); m, e = int(r["line_used"]), int(re.search(r"\d+", v[2])[0]); print(f"\n{i}. {s}: {k} {r['label'] or r['item']} | {v[1]}, l. {v[2]} | {v[3][:40]} | {v[5][:100]}\n    {r['statement'][:170]}")
        B = [x for x in range(m + 2, min(e - 1, len(L) + 1)) if L[x - 1].strip() and (PAT[0][1].search(L[x - 1]) or PAT[1][1].search(L[x - 1]) or re.search(r"^[^a-zĉĝĥĵŝŭ]{5,60}$", L[x - 1])) and not re.fullmatch(r"[\W\d_]*\w{0,2}[\W\d_]*", L[x - 1])]
        for x in sorted({m, m + 1, e - 1, e, e + 1, e + 2} | set(B if len(B) <= 7 else B[:3] + B[-4:])):
            if 0 < x <= len(L) and L[x - 1].strip(): print("  %s%d %s" % (">>" if x == m else "##" if x == e else "  ", x, L[x - 1].strip()[:150]))
    return 0

# --- the right forms
HON = r"(?:Prof(?:esor)?o?|Dr?|D-?ro|Dro|S-?ro|Sro|F-?ino|S-?ino|Mr|Mrs|Miss|Rev|Col|Com|Komandanto|Generalo|Abato|Pastro|Kapitano|Capitaine|General|Lt|Ing|Inĝ)"
def words(z): return re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", z)
def clean(z):
    """Scanned cleanly: no figures or stray signs in it, no capitals amid small letters."""
    if re.search(r"[\d$£€»«=|%&*;<>\"”“„()\[\]{}/\\]", z) or re.search(r"[A-Za-z][,:][A-Za-z]|\.\.", z): return False
    return all(len(q) <= 3 or q.isupper() or q[1:].islower() for w in words(z) for q in re.sub(r"^(Mac|Mc|O'|D'|L'|d'|l'|Mĉ)", "", w).split("-"))
def norm(n):
    z = re.sub(r"^\W+|[\s,:;“”\"']+$", "", n); L = words(z)
    if L and all(len(x) <= 2 for x in L): return re.sub(r"\.(?=[^\W\d_])", ". ", z).strip(), True
    z = re.sub(r"^(?:(D|S)-?ro|(D)r?[°'’]|(F|S)-?ino)(?=\s)", lambda m: (m[1] or m[2]) + "-ro" if m[1] or m[2] else m[3] + "-ino", z); W = re.sub(r"\.$", "", z).split()
    small = lambda i, w: i > 0 and w.lower() in ("de", "van", "der", "den", "von", "di", "del", "du", "la", "le", "y", "kaj", "et", "und") and w.isupper()      # a particle in capitals, not at the head
    return " ".join(w.lower() if small(i, w) else "Co." if w == "CO" else "-".join(x[:1] + x[1:].lower() if len(x) > 2 and x.isupper() else x for x in w.split("-")) for i, w in enumerate(W)), False
def forms(a):
    P = a.table if os.path.exists(a.table) else A + a.table; H, HF, OLD, N, REF, out = collections.Counter(), {}, {}, {}, collections.defaultdict(collections.Counter), {}
    for f in glob.glob(G + "profiles/by-source/*-dowse.md"):
        for l in open(f, encoding="utf-8"):
            if l.startswith("- $$$"): H[l[6:l.find(" $$$", 6)]] += 1
    for h, _n in H.most_common(): HF.setdefault(letters(h), h)
    for p in sorted(glob.glob(A + "RIGHT-FORMS-*.tsv")) if not a.fresh else []:
        for r in rows(p): OLD[r["as_scanned"]] = r
    for r in rows(a.hand) if a.hand else []: OLD[r["as_scanned"]] = dict(r, journals="", places="0", how="by hand")
    for r in OLD.values():
        if r["right_form"]:
            for j in filter(None, r["journals"].split(", ")): REF[j.split(" ")[0]][(r["right_form"], r["head"])] += int(r["places"])
    for r in {r["mark"]: r for r in rows(P)}.values():
        if r["use"] in ("name", "quoted"): x = N.setdefault(r["name_as_signed"], [0, collections.Counter(), r["place"]]); x[0] += 1; x[1][r["place"].split(" ")[0] or r["source"]] += 1
    def head(rf):
        w = [x for x in words(rf) if len(x) > 2 and not re.fullmatch(HON, x)]
        return next((HF[letters(" ".join(t))] for t in (w[-3:], w[-2:], w[-1:]) if t and H[HF.get(letters(" ".join(t)), "")] >= 3), "")
    for n, (k, js, pl) in N.items():
        if n in OLD: r = OLD[n]; out[n] = [r["right_form"], r["head"], r["certain_or_probable"], r.get("how") if r.get("how") == "by hand" else "settled before"]; continue
        rf, ini = norm(n)
        if clean(n) and ini and re.fullmatch(r"(?:[^\W\d_]{1,2}\.? ?){1,4}", rf): out[n] = [rf if rf.endswith(".") else rf + ".", "", "certain", "initials"]; continue
        h = head(rf) if clean(n) and not ini else ""
        if h: out[n] = [rf, h, "certain", "clean"]; [REF[j].update({(rf, h): c}) for j, c in js.items()]
    for n, (k, js, pl) in N.items():
        if n in out: continue
        x = letters(re.sub(HON + r"\b\.?", "", n)); best = (0, None)
        for j in js:
            for rf, h in REF[j]:
                y = letters(re.sub(HON + r"\b\.?", "", rf)); q = difflib.SequenceMatcher(None, x, y).ratio() if len(x) > 5 and len(y) > 5 and abs(len(x) - len(y)) < 5 else 0
                if q > best[0]: best = (q, (rf, h))
        out[n] = [*best[1], "certain" if best[0] >= .92 else "probable", "like %.2f" % best[0]] if best[0] >= .84 else ["", "", "", "open"]
    c, p = collections.Counter(), collections.Counter()
    for n, o in out.items(): w = re.sub(r" \d.*", "", o[3]) if o[0] or o[3] == "open" else "blank, settled before"; c[w] += 1; p[w] += N[n][0]
    print("spellings (places):", ", ".join(f"{w} {c[w]} ({p[w]})" for w in c))
    if a.show: print("LIKE, to look over:", "; ".join(f"{n} → {o[0]}" for n, o in out.items() if o[3].startswith("like"))); print("OPEN, for the hand:", "; ".join(f"{n} [{N[n][1].most_common(1)[0][0]}]" for n, o in out.items() if o[3] == "open"))
    if a.write: table(A + os.path.basename(P).replace("SIGNED-", "RIGHT-FORMS-", 1), "as_scanned right_form head certain_or_probable journals places example how".split(), sorted(([n, *o[:3], ", ".join(sorted(N[n][1])), N[n][0], N[n][2], o[3]] for n, o in out.items()), key=lambda r: (r[4], letters(r[1] or r[0]))))
    return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("sources", nargs="+"); p.add_argument("--tag", required=True); p.add_argument("--again", action="store_true", help="places asked before too"); p.add_argument("--far", type=int, default=FAR, help="how many lines on a signature is looked for (a lexicon of short articles: 120)"); p.add_argument("--items", default="", help="only the items this pattern finds (a mixed collection)"); p.add_argument("--jobs", type=int, default=1, help="processes, at most 6"); p.add_argument("--write", action="store_true")
    p = sub.add_parser("collect"); p.add_argument("folder", help="a folder under smelt/"); p.add_argument("--not-shown", default="", help="marks, by commas, as in NOTSHOWN.tsv"); p.add_argument("--write", action="store_true")
    p = sub.add_parser("check"); p.add_argument("folder"); p.add_argument("--seed", type=int, default=1); [p.add_argument("--" + k, type=int, default=d) for k, d in (("certain", 10), ("news", 10), ("other", 5), ("likely", 15))]; p.add_argument("--from", dest="first", type=int, default=1); p.add_argument("--to", dest="last", type=int, default=999)
    p = sub.add_parser("forms"); p.add_argument("table", help="a SIGNED table (a name in smelt/authors/, or a path)"); p.add_argument("--hand", default="", help="a table by hand: as_scanned, right_form, head, certain_or_probable"); p.add_argument("--fresh", action="store_true", help="without the forms settled before (a test)"); p.add_argument("--show", action="store_true"); p.add_argument("--write", action="store_true")
    a = ap.parse_args(); return {"pack": pack, "collect": collect, "check": check, "forms": forms}[a.cmd](a)

if __name__ == "__main__": sys.exit(main())
