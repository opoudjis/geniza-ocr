#!/usr/bin/env python3
r"""smelt_voices.py — who wrote the piece, and whose research it reports, beside each line a smelt reader gets.

WHY. The editor, 2026-12-23, proofing Cart: a judgement put on a journal instead of its author; 2026-12-24, on the
notes on later research. The dress runbook, 10g, build debt (b).

    note(line)      → «aŭtoro de la peco: Th. Cart», «aŭtoro de la peco: verŝajne …», «la gazeto citas: …», «la esploro: …»,
                      joined by «; », or "" ; called by tools/smelt_inputs.py short(), through which every S3 and S4 line goes
    writer(line)    → (form, certain?, quoted?) or None; for tools/authors-in-sentences.py
    python3 tools/smelt_voices.py ‹tag› [stem …]     # the count on the frozen profiles of a tag, or on today's with tag «nun»

FROM smelt/authors/: SIGNED-*, RIGHT-FORMS-*, PLACES-LF-*, RESEARCH-READ-*, RESEARCH-BOOKS-*, RESEARCH-VOLUMES-*.

HOW A LINE IS FOUND. The tables are keyed on item, page and line of the text; a page read anew has new line numbers, so the number
alone could name the author of another piece. So: (1) by item, page and the fact's own words, wherever the line now stands;
(2) else by item, page and line, but not on a page where a known fact has moved; (3) Literatura Foiro, whose table holds no
words: the page's one author, or, where a page has several, the line, with the same guard. A line not found gets no note, and
the voice stays the journal's.   Ezri, 2026-12-24."""
import collections, csv, glob, importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(HERE), "published", "heterophony-resources", "geniza")
A = os.path.join(G, "smelt", "authors")
LOC = re.compile(r" · ([^\s·,]+), (?:PDF|¶) ?(\d+)[^·]*?, l\. ?(\d+)")
NO_NAME = re.compile(r"nelegebl|^redakci", re.I)
_T = None


def rd(p):
    rows = [l for l in open(p, encoding="utf-8").read().split("\n") if l and not l.startswith("#")]
    return list(csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE))


def tables(pat): return sorted(p for p in glob.glob(os.path.join(A, pat)) if "NOT-YET-CHECKED" not in p)


def words(s):
    """A fact by its letters alone: our ⟦notes⟧ and the namesake's qualifier before it left out."""
    s = re.sub(r"⟦[^⟧]*⟧", "", s or "")
    return re.sub(r"\W+", "", re.sub(r"^\s*(?:\*\*\([^)]*\)\*\*|\([^)]*\))\s*", "", s)).lower()[:90]


def fact_of(line):
    ps = line.split(" · ")
    return (ps[2] if len(ps) > 2 and ps[1].lstrip().startswith("{") else ps[1] if len(ps) > 1 else "")


def load():
    global _T
    if _T is not None: return _T
    forms, W, R = {}, {}, {}             # W: the writer, R: the researcher; key → (form, sure, quoted)
    WS, RS, at = {}, {}, collections.defaultdict(set)
    clash = collections.Counter()
    page = lambda r: re.sub(r"\D", "", r["pdf"] or "")          # a title of two lines breaks its row: the rest has no page

    def put(D, S, r, v):
        k = (r["item"], page(r), r["line"]); D[k] = v
        w = words(r.get("statement"))
        if len(w) < 12: return
        s = (r["item"], page(r), w); at[s].add(r["line"])
        if S.get(s, v) != v: clash[s] += 1; S[s] = None          # the same words in two pieces of one page: by the line only
        else: S[s] = v

    for p in tables("RIGHT-FORMS-*.tsv"):
        for r in rd(p): forms[r["as_scanned"]] = (r["right_form"] or "").strip().rstrip(",")
    for p in tables("SIGNED-*.tsv"):
        for r in rd(p):
            f = forms.get(r["name_as_signed"], "")
            if r["use"] in ("name", "quoted") and f and not NO_NAME.search(f):
                put(W, WS, r, (f, r["certain_or_likely"] == "certain", r["use"] == "quoted"))
            else: at[(r["item"], page(r), words(r["statement"]))].add(r["line"])          # known, though nameless: for the guard
    for p in tables("RESEARCH-READ-*.tsv"):
        for r in rd(p):
            for x, D, S in (("w", W, WS), ("r", R, RS)):
                raw = (r[x + "_form"] or "").strip(); f = raw.rstrip("?").strip()
                if r[x + "_use"] in ("name", "quoted") and f and not NO_NAME.search(f):
                    if D is W and (r["item"], page(r), r["line"]) in W: continue          # the reading of the signatures goes first
                    put(D, S, r, (f, r[x + "_certain_or_likely"] == "certain" and "?" not in raw, r[x + "_use"] == "quoted"))
    for pat in ("RESEARCH-BOOKS-*.tsv", "RESEARCH-VOLUMES-*.tsv"):
        for p in tables(pat):
            for r in rd(p):
                f = (r["author"] or "").strip()
                if f and not NO_NAME.search(f): put(W, WS, r, (f, True, False))
    LF, LP = {}, collections.defaultdict(set)
    for p in tables("PLACES-LF-*.tsv"):
        for r in rd(p):
            pg = (r["item"], page(r)); who = None
            if r["verdict"] == "one" and r["author"] and not NO_NAME.search(r["author"]):
                name = {"Hilari S. Chapmsn": "Hilari S. Chapman"}.get(r["author"].strip(), r["author"].strip())          # a misprint of its index
                who = (re.sub(r", (?=[^,]+$)", " kaj ", name), r["how"] != "offset near", False)
            LF[pg + (r["line"],)] = who          # a later table (the pages read by eye) over an earlier
    for (i, pg, _), who in LF.items(): LP[(i, pg)].add(who)
    _T = dict(W=W, R=R, WS=WS, RS=RS, at=at, LF=LF, LP=LP, clash=clash, moved=None)
    return _T


def moved_pages(lines):
    """The pages where a fact of the tables now stands at another line: there the line number alone names nobody."""
    T, out = load(), set()
    for l in lines:
        for i, pg, n in LOC.findall(l):
            a = T["at"].get((i, pg, words(fact_of(l))))
            if a and n not in a: out.add((i, pg))
    return out


def set_moved(lines): load()["moved"] = moved_pages(lines)


def _moved(key):
    T = load()
    if T["moved"] is None:          # once a process: every profile of today and every frozen one is too much; the people smelted
        def every():
            for st in sorted(os.listdir(os.path.join(G, "smelt"))):
                p = os.path.join(G, "profiles", st + ".md")
                if os.path.exists(p): yield from (l for l in open(p, encoding="utf-8") if l.startswith("- $$$"))
        T["moved"] = moved_pages(every())
    return key in T["moved"]


def _find(line, D, S):
    w = words(fact_of(line))
    for i, pg, n in LOC.findall(line):
        v = S.get((i, pg, w))
        if v: return v, "words"
        v = D.get((i, pg, n))
        if v and not _moved((i, pg)): return v, "line"
    return None, ""


def writer(line, how=False):
    T = load(); v, h = _find(line, T["W"], T["WS"])
    if not v:
        for i, pg, n in LOC.findall(line):
            one = T["LP"].get((i, pg))
            if not one: continue
            if len(one) == 1: v, h = next(iter(one)), "page"
            else: v, h = T["LF"].get((i, pg, n)), "line"
            if v: break
    return (v, h if v else "") if how else v


def note(line):
    T = load(); out = []
    w = writer(line); r, _ = _find(line, T["R"], T["RS"])
    if w: out.append(("la gazeto citas: " if w[2] else "aŭtoro de la peco: ") + ("" if w[1] else "verŝajne ") + w[0])
    if r and not (w and r[0] == w[0]): out.append("la esploro: " + ("" if r[1] else "verŝajne ") + r[0])
    return "; ".join(out)


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    tag, stems = sys.argv[1], sys.argv[2:]
    S = os.path.join(G, "smelt")
    path = lambda st: os.path.join(G, "profiles", st + ".md") if tag == "nun" else os.path.join(S, st, f"PROFILE-FROZEN-{tag}.md")
    stems = stems or [st for st in sorted(os.listdir(S)) if os.path.isdir(os.path.join(S, st)) and os.path.exists(path(st))]
    ls = {st: [l for l in open(path(st), encoding="utf-8") if l.startswith("- $$$")] for st in stems}
    set_moved(l for v in ls.values() for l in v)
    T = load(); c, kinds, size = collections.Counter(), collections.Counter(), 0
    for st, v in ls.items():
        for l in v:
            w, h = writer(l, how=True); n = note(l); size += len(n) + 3 if n else 0
            if w: c["a writer, by " + h] += 1; c["certain" if w[1] else "likely"] += 1; c["quoted voices"] += w[2]
            if "la esploro: " in n: c["a researcher"] += 1
            if n: c["LINES WITH A NOTE"] += 1; k = re.search(r" · \{([^:}]*)", l); kinds[k[1] if k else "-"] += 1
    print(f"{len(stems)} people, {sum(map(len, ls.values())):,} lines; {len(T['moved'])} pages whose lines have moved; {len(T['clash'])} statements in two pieces of a page")
    for k, n in c.most_common(): print(f"  {n:7,} {k}")
    print("  kinds:", ", ".join(f"{k} {n}" for k, n in kinds.most_common(10))); print(f"  {size:,} characters of notes in all")


if __name__ == "__main__": main()
