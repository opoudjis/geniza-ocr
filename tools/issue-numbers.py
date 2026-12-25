#!/usr/bin/env python3
"""The printed issue number of every page of a journal filed in pieces that are not its issues (the build debt m14; the
smelt runbook, batch 6's S5 (a) and batch 9's S5 (b); the editor 2026-10-27, on the labels' ANNO file numbers and 50-page
pieces). Miles, 2026-12-08.

    tools/issue-numbers.py          writes profiles/ISSUE-NUMBERS.tsv and prints what it could not read
    tools/issue-numbers.py --dry    prints only

A label that takes the file's number names the piece, not the issue: «LInt 1903.7» is BitArkivo's seventh piece of 1903,
twenty pages of the December issue, cited in print «L. I. 1903, n-ro 12» (fruictier-B43, -B62); «PolEsp 1909#4» is ANNO's
file 0004, nine issues from Nr. 4 to Nr. 12 (de-saussure-F41, -B119). This tool reads the number off each issue's
masthead, in the first lines of a page («VIII-a jaro. N-ro 12 (96)», «Jaro II (IV). Nr. 4.»), and gives every page the
number of the last masthead on or before it, across the pieces of one year: a piece that begins inside an issue continues
the piece before it («daŭrigo»). A piece whose first masthead goes back (the year's gathered covers, «Lingvo Internacia
1903.11», January to December again) is not the next piece: it starts afresh. The register is read by tools/sigla.py's
issue_number() for a place rule written «{number}|…» (profiles/SIGLA-PLACES.tsv), so that the label reads «LInt
1903.12», «PolEsp 1909.12»; the file's number stays the fallback where no row covers the page.

THE NUMBER. Three readings of each masthead, where they read: the number after «N-ro» (the OCR's «N9 5», «N? 6», «Ne 12»,
«Nr. 4»); Lingvo Internacia's whole number in brackets less the year's offset («N-ro 6 (114)», 108 in 1905; the offset the
one most of the year's mastheads give where both read); the month, in a year where the number is the month (Lingvo
Internacia but 1899, 1905 and 1906; Pola Esperantisto). Where they agree, or one reads: that one («kapo-OSR», «tuta
numero», «monato»). Where they disagree: the one that falls between the numbers before and after it in the year, the
printed number first (an OCR digit: «No 3 (67)» in July 1901 is 7; «N-ro 30 (118)» in 1905 is 10); none falling between,
the printed number, listed. None reading: between two numbers one apart, the one between («inter»); else «?», listed, and
the file's number stays for its pages. A number that goes back within one piece is listed and not written. Rows by hand
(basis «mane») in profiles/ISSUE-NUMBERS-HAND.tsv: one at a masthead's page takes its place, and the issues after go on
from it.

Columns: the item (its file's name), the issue's first PDF page, the year, the number («12», a double number «7-8»), the
basis, the source (the masthead's words). Imports harvest-facts.py read-only for masthead_parse() (the month)."""
import collections, csv, importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
OUT = os.path.join(G, "profiles", "ISSUE-NUMBERS.tsv")
HAND = os.path.join(G, "profiles", "ISSUE-NUMBERS-HAND.tsv")

# «N-ro», «N:o», «No», «Nr.», «Nro», «Nero», and the OCR's «N9», «N?», «N?9», «N'», «Ne», «N.» for «N°»
# (and the supplement's «Kromfolio de « LINGVO INTERNACIA », n-ro 6 (Junio) 1912», «n-roj 8-12»)
# (1) A MASTHEAD OF THREE NUMBERS (built 2026-12-17, Miles, the editor to the debt review's step 2: «N-ro 8-9-10 (224-226)»,
# 1912.6 PDF 31, had been read 8-9): the first and the LAST taken, the middle one optional
NUMBER = r"(?:\bN(?:-?ro|ero|r|o|:o|[9?'’\"“”°ºe.:]{1,2})|\bn-roj?)\.?\s*(\d{1,2})\??\.?(?:\s*[-—–]\s*\d{1,2}(?=\s*[-—–]\s*\d))?(?:\s*[-—–]\s*(\d{1,2})\b)?"
# (Lingvo Internacia's «.0» files, the year's front matter and covers, are labelled by the year alone, SIGLA-PLACES's first
# rule: not read; Pola Esperantisto's first volume, Lwów 1906-1907, not numbered by the month: «Februaro 1907 … No. 4»)
JOURNALS = [
    dict(siglum="LInt", configs=["lingvo-internacia", "lingvo-internacia-1906-1914"], stem=r"^Lingvo Internacia (1[89]\d\d)\.([1-9]\d*)$",
         masthead=None,   # the config's «dating» pattern
         whole=r"\((\d{2,3})(?:\s*-\s*\d{1,3}(?=\s*-\s*\d))?(?:\s*-\s*(\d{1,3}))?\)", not_monthly={1899, 1905, 1906}, max_number=24,
         runhead=r"(?i)^\W*\d{1,4}\W+Lingvo\s+Internacia\W{0,3}N\W?r?o\.?\s*(\d{1,2})\b"),
    dict(siglum="PolEsp", configs=["pola-esperantisto-1906-1914", "pola-esperantisto-1908-anno-2"], stem=r"^ANNO_e1c_(19\d\d)(\d{4})$",
         masthead=r"(?i)\bJaro\b[^\n]{0,14}?\bN\W{0,2}[ro]?[o.]?\s*\d|WARSZAWA\W{1,4}VARSOVIO",
         whole=None, not_monthly={1906, 1907}, max_number=24, runhead=None),
]
WINDOW = 12
YEAR = re.compile(r"\b(18[89]\d|19[0-2]\d)\b")
HEAD = "item\tfrom_pdf\tyear\tnumber\tbasis\tsource"


def nat(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def texts(j):
    out = {}
    for c in j["configs"]:
        p = os.path.join(G, "dowse", c, "brief-config.json")
        if not os.path.exists(p): continue
        cf = json.load(open(p, encoding="utf-8"))
        if j["masthead"] is None and (cf.get("dating") or {}).get("masthead"): j["masthead"] = cf["dating"]["masthead"]
        for tp in cf.get("texts", []):
            stem = os.path.splitext(os.path.basename(tp))[0]
            if re.match(j["stem"], stem) and os.path.isfile(os.path.join(G, tp)): out[stem] = os.path.join(G, tp)
    return [(s, out[s]) for s in sorted(out, key=nat)]


def hf():
    sp = importlib.util.spec_from_file_location("harvest_facts", os.path.join(ROOT, "tools", "harvest-facts.py"))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def fmt(a, b):
    return f"{a}-{b}" if b and b != a else str(a)


def read_journal(j, parse, hand):
    """Rows [item, pdf, year, number, basis, words] and the problems, for one journal."""
    files = texts(j)   # (first: it takes Lingvo Internacia's masthead from its config)
    mrx, nrx = re.compile(j["masthead"]), re.compile(NUMBER)
    rhx = re.compile(j["runhead"]) if j.get("runhead") else None
    runheads = {}   # (stem, pdf) → (year, number, the line): the running head «‹page› Lingvo Internacia N-ro ‹n›» (3)
    wrx = re.compile(j["whole"]) if j["whole"] else None
    heads = []   # every masthead in order: dict(stem, pdf, year, n, w, m, words)
    npages, base, run = {}, {}, 0   # each piece's pages, and where it starts in the run of all the pieces (for the issues' lengths)
    for stem, path in files:
        fy = int(re.match(j["stem"], stem).group(1))
        pieces = re.split(r"^=== page (\d+) ===[ \t]*$", open(path, encoding="utf-8").read(), flags=re.M)
        npages[stem] = max([int(pieces[i]) for i in range(1, len(pieces) - 1, 2)] or [0]); base[stem] = run; run += npages[stem]
        for i in range(1, len(pieces) - 1, 2):
            ls = pieces[i + 1].split("\n")[:WINDOW]
            if rhx:
                for l in [x for x in ls if x.strip()][:2]:
                    mh = rhx.search(l)
                    if mh: runheads[(stem, int(pieces[i]))] = (fy, int(mh.group(1)), l.strip()[:60]); break
            for k, l in enumerate(ls):
                hit = mrx.search(l)
                if not hit: continue
                w = " ".join(x.strip() for x in ls[k:k + 2])
                my = YEAR.search(w)
                y = int(my.group(1)) if my and abs(int(my.group(1)) - fy) <= 1 else fy
                mx = 12 if y not in j["not_monthly"] else j["max_number"]   # (a monthly year has no number 18: «Nero 18 01058», Decembro 1904)
                mn = nrx.search(w)
                n = (int(mn.group(1)), int(mn.group(2)) if mn.group(2) else None) if mn else None
                if n and not (1 <= n[0] <= mx and (n[1] is None or n[0] < n[1] <= mx)): n = (n[0], None) if 1 <= n[0] <= mx else None
                mw = wrx.search(w) if wrx else None
                md = parse(w.replace("Ĵ", "J"))
                # (a year the OCR misread, «(Novembro 1942)», «4942», «19144» in 1912 and 1914: the month with the file's year)
                if not md or md[0] != y: md = parse(re.sub(r"\b[14]9[0-4]\d{1,2}\b", str(y), w.replace("Ĵ", "J")))
                # (2) A YEAR GARBLED INTO LETTERS (built 2026-12-17: «N-ro 5 193 Marto 1gu8», 1908.2 PDF 47, was N-ro 3; the
                # month did not read, so the misread number stood alone and was taken): a four-character word that begins
                # with 1 and mixes digits with the letters the OCR puts for them, after a month's name, read as the file's year
                if not md or md[0] != y:
                    md = parse(re.sub(r"\b1[0-9gqoOuUlIiszSZ]{3}\b", lambda t: str(y) if re.search(r"[A-Za-z]", t[0]) else t[0], w.replace("Ĵ", "J")))
                m = (md[1], md[2]) if md and md[0] == y and y not in j["not_monthly"] else None
                # a line the pattern takes that reads nothing, below a page's first four lines, or with a year far from
                # the file's, is not a masthead («Vjaro 1780. Schiller tiam eliris…»; «Uppsala. La abonoj estas enskribataj…»)
                far = any(abs(int(x) - fy) > 1 for x in re.findall(r"\b1[0-9]\d\d\b", w))
                if not (n or mw or m) and (k > 3 or far): continue
                heads.append(dict(stem=stem, pdf=int(pieces[i]), year=y, n=n, whole=(int(mw.group(1)), int(mw.group(2)) if mw.group(2) else None) if mw else None, m=m, words=w[:90]))
                break
    probs = []
    # the whole number's offset, a year at a time: the one most mastheads give where both read (at least two)
    off = {}
    by = collections.defaultdict(collections.Counter)
    for h in heads:
        if h["n"] and h["whole"]: by[h["year"]][h["whole"][0] - h["n"][0]] += 1
    for y, c in by.items():
        (o, k), = c.most_common(1)
        if k >= 2: off[y] = o
    for h in heads:
        h["w"] = None
        if h["whole"] and h["year"] in off:
            a = h["whole"][0] - off[h["year"]]
            w1 = h["whole"][1]
            if w1 and w1 < h["whole"][0]:   # «(237-9)»: the last part's missing digits are the first's (2026-12-17)
                k = len(str(w1)); w1 = int(str(h["whole"][0])[:-k] + str(w1))
            b = w1 - off[h["year"]] if w1 and w1 > h["whole"][0] else None
            if 1 <= a <= j["max_number"]: h["w"] = (a, b if b and a < b <= j["max_number"] else None)
    # the readings resolved, in order: the candidates that read; agreeing, or one: that one; disagreeing: the one between
    # the number before (resolved) and the next masthead's first reading in the year
    def first(h): return h["n"] or h["w"] or h["m"]
    prev = None
    for i, h in enumerate(heads):
        cands = [(c, b) for c, b in ((h["n"], "kapo-OSR"), (h["w"], "tuta numero"), (h["m"], "monato")) if c]
        h["num"], h["basis"] = None, None
        if (h["stem"], h["pdf"]) in hand:   # a row by hand at a masthead: it, and the issues after go on from it
            r = hand[(h["stem"], h["pdf"])]
            h["num"], h["basis"], h["year"], h["words"] = tuple(int(x) for x in r["number"].split("-")[:2]), "mane", int(r["year"]), r["source"]
            prev = h; continue
        if prev and prev["year"] != h["year"]: prev = None
        if prev and prev["stem"] != h["stem"] and prev["num"] and cands and cands[0][0][0] < prev["num"][-1]: prev = None   # a piece that starts afresh
        def span(c): return set(range(c[0], (c[1] or c[0]) + 1))
        agree = [c for c in cands if any(span(c[0]) & span(d[0]) for d in cands if d is not c)]
        if not cands: pass
        elif len(cands) == 1 or len(agree) == len(cands): h["num"], h["basis"] = cands[0]
        elif agree: h["num"], h["basis"] = agree[0]   # two of three: the printed number's form where it is one of them
        else:
            nx = next((first(x) for x in heads[i + 1:i + 3] if x["year"] == h["year"] and x["stem"] == h["stem"] and first(x)), None)
            lo = prev["num"][-1] if prev and prev["num"] else 0
            hi = nx[0] if nx else 99
            # between the neighbours: the month first (the OCR misreads digits more than words: «N-ro 5 (183, Marto 1909»
            # for no. 3, Ezri's note in the config), the whole number, the printed number
            fit = [c for c in sorted(cands, key=lambda c: ["monato", "tuta numero", "kapo-OSR"].index(c[1])) if lo <= c[0][0] <= hi]
            h["num"], h["basis"] = fit[0] if fit else cands[0]
            probs.append(f"{h['stem']}, PDF {h['pdf']}: readings " + ", ".join(f"{b} {fmt(*c)}" for c, b in cands)
                         + f"; {h['basis']} {fmt(*h['num'])} taken" + ("" if fit else " (none between its neighbours)") + f": «{h['words']}»")
        if h["num"]: h["num"] = tuple(x for x in h["num"] if x); prev = h
    # none reading: a run of k such mastheads between two numbers of one year k+1 apart, the numbers between in turn
    i = 0
    while i < len(heads):
        if heads[i]["num"]: i += 1; continue
        e = i
        while e < len(heads) and not heads[e]["num"]: e += 1
        a = heads[i - 1] if i else None
        c = heads[e] if e < len(heads) else None
        if a and c and a["num"] and c["num"] and all(x["year"] == a["year"] for x in heads[i:e + 1]) and c["num"][0] - a["num"][-1] == e - i + 1:
            for q in range(i, e): heads[q]["num"], heads[q]["basis"] = (a["num"][-1] + 1 + q - i,), "inter"
        i = e
    # the rows
    rows, cur, last = [], None, None   # cur: (year, number, the masthead's place in the run, its reach in pages)
    by_stem = collections.defaultdict(list)
    for h in heads: by_stem[h["stem"]].append(h)
    order = {s: k for k, (s, _p) in enumerate(files)}
    def next_num(stem):
        """The first number read in a later piece of the year, for a piece that goes on."""
        return next((h for h in heads if order[h["stem"]] >= order[stem] and h["num"]), None)
    # THE LONGEST ISSUE OF THE YEAR (the reach of a number): the pages from one masthead to the next number's (both read,
    # in one piece or two running on), the longest of the year, of the journal where the year gives fewer than two; an
    # issue of k numbers («N-roj 8-12») k times as long; four pages' slack. A number goes on no further, and past it the
    # pages are «?», the file's number staying (1906: N-ro 12 on PDF 37 of the piece .7, then 91 pages with no masthead
    # read, advertisements and the address list among them; 1903.8, fifty pages after December's twenty-eight)
    def pos(h): return base[h["stem"]] + h["pdf"]
    lens = collections.defaultdict(list)
    for a, b in zip(heads, heads[1:]):
        if a["num"] and b["num"] and a["year"] == b["year"] and b["num"][0] == a["num"][-1] + 1 and 0 <= order[b["stem"]] - order[a["stem"]] <= 1:
            lens[a["year"]].append((pos(b) - pos(a)) / (a["num"][-1] - a["num"][0] + 1))
    allm = max((x for v in lens.values() for x in v), default=60)
    def reach(h): return int((max(lens[h["year"]]) if len(lens[h["year"]]) >= 2 else allm) * (h["num"][-1] - h["num"][0] + 1)) + 4
    def capped(stem, upto):
        """A «?» row where the number in force runs past its reach, at a page of STEM up to UPTO."""
        nonlocal cur
        if not (cur and cur[1] != "?" and cur[3] is not None): return False
        at = max(1, cur[2] + cur[3] + 1 - base[stem])
        if at > upto: return False
        rows.append([stem, at, cur[0], "?", "?", f"N-ro {cur[1]} would run on past {cur[3]} pages, longer than any issue of the year read: a masthead not read"])
        probs.append(f"{stem}, PDF {at}: N-ro {cur[1]} runs past its reach ({cur[3]} pages), «?»")
        cur = (cur[0], "?", None, None)
        return True
    for stem, _p in files:
        hs = by_stem.get(stem, [])
        fy = int(re.match(j["stem"], stem).group(1))
        if cur and cur[0] != fy: cur = None
        h0 = next((h for h in hs if h["num"]), None)
        if cur and cur[1] != "?" and h0 and h0["year"] == cur[0] and h0["num"][0] < int(cur[1].split("-")[-1]): cur = None   # starts afresh
        if cur and (not hs or hs[0]["pdf"] > 1) and not capped(stem, 1):
            # A NUMBER MISSED (1903: N-ro 6 on PDF 17 of the piece .3, N-ro 8 on PDF 19 of .4, no masthead of no. 7 read): a
            # piece that goes on before the next number read, more than one on, may begin in the issue between: «?»
            nx = next_num(stem)
            if cur[1] != "?" and nx and nx["year"] == cur[0] and nx["num"][0] > int(cur[1].split("-")[-1]) + 1:
                rows.append([stem, 1, cur[0], "?", "?", f"after N-ro {cur[1]} ({last}) and before N-ro {fmt(*nx['num']) if len(nx['num']) > 1 else nx['num'][0]} ({nx['stem']}, PDF {nx['pdf']}): a number between not read"])
                probs.append(f"{stem}: goes on after N-ro {cur[1]}, the next read N-ro {nx['num'][0]}: a number missed, «?»")
                cur = (cur[0], "?", None, None)
            elif cur[1] != "?":
                rows.append([stem, 1, cur[0], cur[1], "daŭrigo", f"the issue goes on from {last}"])
            else:
                rows.append([stem, 1, cur[0], "?", "?", f"after a number not read ({last})"])
        if not hs and not cur:
            probs.append(f"{stem}: no masthead read and no issue goes on into it from the piece before")
        for h in hs:
            capped(stem, h["pdf"] - 1)
            if not h["num"]:
                probs.append(f"{stem}, PDF {h['pdf']}: a masthead whose number does not read, «{h['words']}»")
                rows.append([stem, h["pdf"], h["year"], "?", "?", f"the masthead, PDF {h['pdf']}: «{h['words']}»"])
                cur = (h["year"], "?", None, None)
                continue
            num = fmt(*h["num"]) if len(h["num"]) > 1 else str(h["num"][0])
            if cur and cur[1] == num and cur[0] == h["year"]: continue
            if cur and cur[1] != "?" and cur[0] == h["year"] and h["num"][0] < int(cur[1].split("-")[-1]):
                probs.append(f"{stem}, PDF {h['pdf']}: N-ro {num} after N-ro {cur[1]} in one piece, not written: «{h['words']}»")
                continue
            src = h["words"] if h["basis"] == "mane" else f"the masthead, PDF {h['pdf']}: «{h['words']}»"
            rows.append([stem, h["pdf"], h["year"], num, h["basis"], src])
            cur = (h["year"], num, pos(h), reach(h))
        capped(stem, npages[stem])
        last = stem
    return rows, probs, len(files), len(heads), runheads, [s for s, _p in files]


def runhead_rows(rows, runheads, stems):
    """(3) A MASTHEAD NOT READ BEFORE A PAGE THE REGISTER KEEPS (built 2026-12-17, Miles, the editor to the debt
    review's step 2; 1903.3's N-ro 7 and 1903.5's N-ro 10 had labelled their pages with the number before, unflagged): the
    running heads checked against the number in force at their page. A running head one past that number, in the same
    year, is the next issue: a row «kurantkapo» at its first such page, or at the page before where that page carries no
    running head of the old number (the masthead's page, whose top the OCR missed). Any other disagreement is listed only.
    Rows (any basis, by hand too) and runheads are of one journal; returns (new rows, problems)."""
    new, probs = [], []
    by = collections.defaultdict(list)
    for r in rows: by[r[0]].append(r)
    for stem in stems:
        rs = sorted(by.get(stem, []), key=lambda r: int(r[1]))
        heads = sorted((p, v) for (st, p), v in runheads.items() if st == stem)
        seen = set()
        for p, (fy, n, line) in heads:
            cur = None
            for r in rs + new:
                if r[0] == stem and int(r[1]) <= p and (cur is None or int(r[1]) >= int(cur[1])): cur = r
            if cur is None or cur[3] == "?": continue
            lo, hi = int(cur[3].split("-")[0]), int(cur[3].split("-")[-1])
            if lo <= n <= hi or (stem, n) in seen: continue
            seen.add((stem, n))
            if n == hi + 1 and int(cur[2]) == fy:
                prev = runheads.get((stem, p - 1))
                at = p if (prev and prev[1] == hi) or p - 1 <= int(cur[1]) else p - 1
                new.append([stem, at, fy, str(n), "kurantkapo", f"the running head, PDF {p}: «{line}» (the masthead not read)"])
                probs.append(f"{stem}, PDF {p}: the running head reads N-ro {n} under N-ro {cur[3]}: a row at PDF {at}")
            else:
                probs.append(f"{stem}, PDF {p}: the running head reads N-ro {n} under N-ro {cur[3]} ({cur[4]}), not written: «{line}»")
    return new, probs


def main():
    dry = "--dry" in sys.argv
    # ROWS BY HAND in their own file (profiles/ISSUE-NUMBERS-HAND.tsv, the register's columns, basis «mane»), never in the
    # register this tool writes: a row at a masthead's page takes the masthead's place, the issues after going on from it;
    # a row at a page with no masthead read is added as it stands
    hand = {}
    if os.path.exists(HAND):
        for r in csv.DictReader((l for l in open(HAND, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            if r.get("item") and r.get("from_pdf", "").isdigit(): hand[(r["item"], int(r["from_pdf"]))] = r
    parse = hf().masthead_parse
    allrows = []
    for j in JOURNALS:
        rows, probs, nf, nh, runheads, stems = read_journal(j, parse, hand)
        # the hand rows of this journal's files count as rows in force for the running heads (3)
        hrows = [[k[0], k[1], r["year"], r["number"], "mane", r["source"]] for k, r in hand.items() if k[0] in set(stems)]
        have = {(r[0], int(r[1])) for r in rows}
        rh, rprobs = runhead_rows(rows + [h for h in hrows if (h[0], int(h[1])) not in have], runheads, stems)
        rows += [r for r in rh if (r[0], r[1]) not in hand]; probs += rprobs
        allrows += rows
        cnt = collections.Counter(r[4] for r in rows)
        print(f"{j['siglum']}: {nf} files, {nh} mastheads, {len(rows)} rows ({', '.join(f'{k} {v}' for k, v in cnt.most_common())}); {len(probs)} to look at:")
        for p in probs: print("   ", p)
    done = {(r[0], r[1]) for r in allrows if r[4] == "mane"}
    extra = [[k[0], k[1], r["year"], r["number"], "mane", r["source"]] for k, r in hand.items() if k not in done]
    allrows = [r for r in allrows if (r[0], r[1]) not in {(e[0], e[1]) for e in extra}] + extra
    allrows.sort(key=lambda r: (nat(r[0]), int(r[1])))
    if dry:
        print(f"--dry: {len(allrows)} rows, {len(hand)} by hand, not written"); return
    tmp = OUT + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("# ISSUE-NUMBER REGISTER (2026-12-08, Miles; the build debt m14). GENERATED by tools/issue-numbers.py: do not edit;"
                " a row by hand goes into profiles/ISSUE-NUMBERS-HAND.tsv (the same columns), where a masthead does not read. The printed"
                " number of the issue a page of a journal's piece belongs to, read for a place rule «{number}|…» (tools/sigla.py"
                " issue_number()). Columns: the item (its file's name), the issue's first PDF page, the year, the number, the basis"
                " («kapo-OSR»: the masthead's number as the OCR reads it; «tuta numero»: the whole number less the year's offset;"
                " «monato»: the month, in a year whose number is its month; «inter»: between two numbers one apart; «daŭrigo»: the"
                " issue goes on from the piece before; «kurantkapo»: the running head of a page whose issue's masthead did not read; «mane»: by hand; «?»: not read, the file's number stays), the source.\n")
        f.write(HEAD + "\n")
        for r in allrows: f.write("\t".join(str(x) for x in r) + "\n")
    os.replace(tmp, OUT)
    print(f"written {os.path.relpath(OUT, ROOT)}: {len(allrows)} rows, {len(hand)} by hand")


if __name__ == "__main__":
    main()
