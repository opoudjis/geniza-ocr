#!/usr/bin/env python3
"""oficiala-jarlibro-1916-extract.py: the delegates' address book of the Oficiala Jarlibro of UEA for 1916 (ANNO_e4c_19160005, PDF 31–109; Garak,
2026-12-25, asked by Miles 19:31), for the tables of the yearbooks only.

    python3 tools/oficiala-jarlibro-1916-extract.py --hits HITS.tsv --tag TAG [--write]
    python3 tools/oficiala-jarlibro-1916-extract.py --show PDF

It writes the table, no facts: readers have read this volume for the prosopography already. The layout is that of 1914, cleanly read: a town's heading,
«Bochum (Germanujo, Vestfalio), 149,000.», then one entry a person, «D (mob.) : Rudolf Stracke, pentristo, Dorstenerstr., 55.», wrapped lines joined, over
the page's end too. The volume's own key: «Anst. = Anstataŭanto dum la milito», «D (mob.) = Delegito mobilizita», D, VD, SD. The office keeps what is printed
with it: «D (mob.) (2a kvartalaro)», «D (kluba por Battersea)». A reference («Abo (vidu Turku).», «Oni sin turnu al la Delegito de …») is no entry and ends
the town before; a vacant post («Vakas») is counted, not listed.

THE CHECK OF THE HEADINGS runs every time: every line of the pages is a heading, an entry, a reference, or the end of the entry before it; the headings run in
the book's alphabet; and each is looked for in the book's own list of places by country (PDF 110–117). The people are joined by the join of
tools/oficiala-jarlibro-extract.py, unchanged, as those of 1911–1914 were.

Writes, refusing to overwrite, in dowse/oficiala-jarlibro/: delegitoj-1916-TAG.tsv, DELEGITOJ-1916-REVIEW-TAG.md."""
import argparse, collections, csv, difflib, importlib.util, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv, sys.argv = sys.argv, [sys.argv[0]]
_sp = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py")); OJ = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(OJ)
sys.argv = _argv
ITEM, YEAR, FIRST, LAST = "ANNO_e4c_19160005", 1916, 32, 109

UP = "A-ZÀ-ŽĈĜĤĴŜŬ"
ROLE = re.compile(r"^\W{0,2}(Anst|V ?D|SD|D)\b\.?\s*((?:\([^()]*\)\W{0,2}?\s*){0,3})[:;,]\s*(.*)$")
BARE = re.compile(r"^(D|V)\s*[.:]?\s+()([A-Z].*)$")   # «D . E.-M. Rumsey», «D  Sino Ethel Verrill», «V : Dro …»: only straight after a town's heading
# a heading names a country, or, where the book leaves the country out, its region («Smethwick (Staffs.)», «Stanica Staropavlovskaja (Kaŭkazo, …)»)
LAND = re.compile(r"Francujo|France\b|Germanujo|Anglujo|Staffs|Usono|Svisujo|Hispanujo|It+alujo|A[ŭu]stri|Aŭs?tralio|Bohemujo|Saksujo|Hungario|Hungarujo|Rusujo|Kaŭkazo|Siberio|Belgujo|"
                  r"Nederlando|Danujo|Svedujo|Norvegujo|Fin+lando|Skotlando|Irlando|Bulgarujo|Rumanujo|Serbujo|Grekujo|Turkujo|Portugalujo|Egiptujo|Alĝerio|Tunizio|Maroko|Afriko|"
                  r"Brazilujo|Argentino|Ĉilio|Kanado|Cuba|Kubo|Urugvajo|Venezuel|Bolivio|Nov-Zelando|Hindujo|Ĥinujo|Japanujo|Persujo|Azia|Azio|Ameriko|Montenegro|Islando|Bermuda|Dominikana|"
                  r"Malezio|Celebes|Koŝinĥinujo|Insulo", re.I)
SEE = re.compile(r"^(.+?)\s*(?:\(\s*vidu\b|, vidu\b|\s: vidu\b|\.?\s*\(oni sin turnu\b)", re.I)
NOTE = re.compile(r"^\(?\W*(?:\[Ont\?\]|Oni) sin turnu|^\(?\s*[Vv]idu\b|^La nomojn komencantajn|^St\.$|^Sankt, Saint, San\b")
FOLIO = re.compile(rf"[—–-]\s*\d+\s*[—–-]\W*|[{UP}]\.?")
HEAD = re.compile(r"^([^():;]{2,60}?(?:\s\([A-Z][a-z]+(?: [A-Z][a-z]+)*(?: de)?\))?)\s*\(\s*([^()]+?)\s*\)\W*?((?:\[?\d[\d.,\s?]*\]?)?)\W*$")
HEAD2 = re.compile(r"^([^():;]{2,60}?)\s*\(\s*([^()]+?)[\s.,]*()$")   # the bracket not closed


def pages():
    return {p: [(n, l.strip()) for n, l in L if l.strip()] for p, L in OJ.DX.page_lines(ITEM).items()}


def parse(P):
    """([pdf, line, town, where, office, text], headings, references, vacant posts, lines not known)"""
    rows, heads, notes, vac, unk = [], [], [], [], []; town = where = ""; last = None
    L = [(p, n, s) for p in range(FIRST, LAST + 1) for n, s in P[p] if not FOLIO.fullmatch(s)]; i = 0
    while i < len(L):
        p, n, s = L[i]; i += 1
        m = ROLE.match(s) or (BARE.match(s) if last is None and town else None)
        if m:
            code = " ".join((m[1].replace(" ", "") + ("." if m[1] == "Anst" else "") + " " + re.sub(r"\(\s*mob\W*\)", "(mob.)", m[2]).strip(" .")).split()); text = m[3].strip()
            while (k := re.match(r"^\((mob\.|[^()]*Delegito)\W*\)\s*[:;]?\s*(.*)$", text)):   # «D (mob.) : (Ĉef-Delegito) Jacques Camescasse», «D : (mob.) : Alberto Hoffmeister»
                code, text = f"{code} ({k[1]})", k[2]
            last = [p, n, town, where, code, text]; rows.append(last); continue
        if NOTE.match(s): notes.append((p, n, town, s)); last = None; continue
        t = re.sub(r"\s*\[Granda[^\]]*\]?\.?\]?$", "", s)                            # «London (Anglujo), 5,000,000 [Granda Londono : 7,500,000.]»
        t = re.sub(r"\s*\((?:kun antaŭurboj|Granda)\b[^)]*\)\.?$", "", t)
        t = re.sub(r"^(\w+) \(San-\]", r"\1 [San-]", t).replace("[San-] Usono", "[San-] (Usono")   # «Jose (San-] (Usono, Cal.)», «Francisco [San-] Usono, Cal.)»
        if t.count("(") > t.count(")") and i < len(L) and ")" in L[i][2] and not ROLE.match(L[i][2]) and LAND.search(t + L[i][2]) and re.match(r"^[^,(]{2,45}\(", t):
            t = (t[:-1] if t.endswith("-") else t + " ") + L[i][2]; i += 1            # a heading over two lines
        if SEE.match(t): notes.append((p, n, SEE.match(t)[1], s)); town = where = ""; last = None; continue
        m = HEAD.match(t) or HEAD2.match(t)
        if m and LAND.search(m[2]) and not re.search(r"\d", m[1]):
            town, where = m[1].strip(" ,."), m[2].strip(" ,."); heads.append((p, n, town, where)); last = None; continue
        if last is not None: last[5] = (last[5][:-1] if last[5].endswith("-") else last[5] + " ") + s; continue
        unk.append((p, n, s))
    vac = [r for r in rows if re.fullmatch(r"\W*vakas\W*", r[5], re.I)]
    return [r for r in rows if r not in vac], heads, notes, vac, unk


def fold(s): return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s.replace("ß", "ss").replace("ł", "l").replace("ø", "o").replace("œ", "oe")).encode("ascii", "ignore").decode().lower())


def for_join(name):
    """The name as the join can read it; the table keeps the printed one. The text gives the book's small capitals in small letters, and the join then took the
    initials of «C.-H. Maxwell» for a surname in capitals, and «Hes» of «C. Hes» for an abbreviation (152 and 7 entries of the first run, 2026-12-25)."""
    n = re.sub(rf"(?<=\b[{UP}])\.-(?=[{UP}])", ". ", re.sub(r"[\[\]?]", "", name)); n = re.sub(rf"(?<=[a-zà-ž])-(?=[{UP}]{{1,2}}\.)", " ", n).strip()
    return re.sub(r"(?<=\s)(\S{3})$", lambda m: m[1].upper(), n.rstrip(" ."))


def titled(text, name):
    """the name with what is printed before it, which the join leaves out («Fino Elva-D. Kellog», «Dro Claude NEUILLIÈS»)"""
    raw = text.split(",")[0].strip(); i = raw.find(name)
    return re.sub(r"^[^\w\[(]+", "", raw[:i + len(name)]) if i > 0 else name


def cut(text):
    """(the name as printed, with its title; the name for the join; the rest)"""
    text = re.sub(r"^((?:(?:[SF]ino|Dro|Pro) )?(?!(?:[SF]ino|Dro|Pro) )(?:[\w.'’-]+ )+[\w'’-]*[a-zà-ž]{3,})\.\s+(?=[a-zĉĝĥĵŝŭ]|Plynlimmon)", r"\1, ", text)   # «A.-J. Adams. Plynlimmon Terrace.»: the full stop for a comma; not «Dro Friedr. Simbriger», «H. Skov. Nielsen»
    name, rest = OJ.name_rest(text); name_p = titled(text, name)
    if not re.search(rf"(?:^|[\s.-])[{UP}][a-zà-ž]{{0,2}}\.$", name_p): name_p = name_p.rstrip(" .")
    return name_p, name, " | ".join(rest)


def country(where):
    """the country as printed, the continent before it left out («Afriko, Alĝerio»)"""
    c = [x.strip() for x in re.split(r"[,.]", where) if x.strip()]
    return (c[1] if len(c) > 1 and c[0] in ("Afriko", "Ameriko", "Azio") else c[0]) if c else ""


def check(P, heads):
    """(headings out of the alphabet, headings not in the book's list by country, places of that list with no heading)"""
    order = [f"{x[2]} (PDF {x[0]}) > {y[2]}" for x, y in zip(heads, heads[1:]) if fold(y[2])[:2] < fold(x[2])[:2]]
    text = "\n".join(s for p in range(110, 118) for _n, s in P[p] if not FOLIO.fullmatch(s))
    text = re.sub(r"\([^)]*\)", "", re.sub(r"-\s*\n(?=[a-z])", "", text).replace("-\n", "-"))
    text = re.sub(r"(?m)^[^\n,:]{4,30} :|^[A-ZĈĜĤĴŜŬ-]{4,}\s*$|^(?:Eŭropo|Afriko|Ameriko|Azio)\.\s*$", ",", text)
    G = {fold(x): x.strip(" .[]?'") for x in re.split(r"[,.;]\s|\n", text) if len(fold(x)) > 2}
    name = lambda t: re.sub(r"^(.+?)\s*\[((?:Saint|Sankt|Santa|San|Sant|Bad)\b[^\]]*)\]", r"\2 \1", t)
    H, left, lost = {fold(name(x[2])): x for x in heads}, dict(G), []
    for k, x in H.items():
        k1 = fold(re.split(r" apud | bei | per | ap\. | a/| \(|\[|/", name(x[2]))[0])
        c = next((z for z in (k, k1) if z in left), None) or next(iter(difflib.get_close_matches(k, left, 1, 0.8)), None) or next((z for z in left if len(z) > 4 and (k.startswith(z) or z.startswith(k1))), None)
        if c: left.pop(c)
        else: lost.append(f"{x[2]} ({x[3]}; PDF {x[0]})")
    return order, lost, sorted(left.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--show", type=int); ap.add_argument("--write", action="store_true"); a = ap.parse_args()
    P = pages(); rows, heads, notes, vac, unk = parse(P)
    if a.show:
        for r in rows:
            if r[0] == a.show: print(f"l. {r[1]} · {r[2]} ({r[3]}) · {r[4]} · {cut(r[5])}")
        return
    order, lost, left = check(P, heads); bare = [r for r in rows if not r[2]]
    print(f"headings {len(heads)}, entries {len(rows)}, vacant {len(vac)}, references {len(notes)}, lines not known {len(unk)}, entries without a town {len(bare)}")
    if unk or bare: sys.exit(f"REFUSED: {unk[:5]} {bare[:5]}")
    if not (a.hits and a.tag): print("out of the alphabet:", order, "\nnot in the book's list:", lost, "\nin the list, no heading:", left); return
    out = [os.path.join(OJ.D, f) for f in (f"delegitoj-1916-{a.tag}.tsv", f"DELEGITOJ-1916-REVIEW-{a.tag}.md")]
    if a.write and any(map(os.path.exists, out)): sys.exit(f"refused, exists: {out}")
    entry_text, printed = OJ.DX.entry_text, [""]; OJ.DX.entry_text = lambda i, p, _n: entry_text(i, p, printed[0])   # the entry is found on the page by its printed name
    hits = OJ.load_hits(a.hits, [ITEM]); OJ.DX.SELF_KEY = OJ.KEYS[ITEM]; cnt, T = collections.Counter(), []
    for p, n, town, where, code, text in rows:
        name_p, name, rest = cut(text)
        printed[0] = name; label, verdict, how, cands = OJ.join(hits, ITEM, p, for_join(name), town, rest)
        label, verdict, how = OJ.settle(YEAR, p, name, label, verdict, how, cnt); cnt[re.sub(r":.*", "", verdict)] += 1
        head = OJ.DX.profile(label)[2] if label else ""
        T.append([YEAR, p, n, country(where), town, code, name_p, rest, cands, verdict, head.replace("$$$", "").strip(), how])
    print(dict(cnt))
    if not a.write: return
    with open(out[0], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "country", "town", "code", "name as printed", "the rest", "roster hits (borne out by)", "verdict", "heading", "how"]); w.writerows(T)
    with open(out[1], "x", encoding="utf-8") as fh:
        fh.write(f"# The Oficiala Jarlibro 1916: its delegates, read by tool ({a.tag})\n\n`[GENERATED by tools/oficiala-jarlibro-1916-extract.py from {os.path.basename(a.hits)}. For the yearbooks' tables only: no facts.]`\n\n"
                 f"{len(heads)} headings, {len(rows)} entries, {len(vac)} vacant posts, {len(notes)} references. " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + ".\n\n"
                 "## The headings checked\n\n" + f"- Out of the alphabet by our folding (the book sorts ö, ü as oe, ue): {'; '.join(order) or 'none'}\n- Not found in the book's own list by country: {'; '.join(lost) or 'none'}\n"
                 f"- In that list, no heading found: {'; '.join(left) or 'none'}\n\n## Vacant\n\n" + "".join(f"- PDF {r[0]}, l. {r[1]}: {r[2]}, {r[4]}\n" for r in vac) + "\n## References\n\n" + "".join(f"- PDF {x[0]}, l. {x[1]}: {x[3]}\n" for x in notes))
    print("written:", *(os.path.relpath(x, ROOT) for x in out))


if __name__ == "__main__":
    main()
