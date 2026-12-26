#!/usr/bin/env python3
"""jarlibroj-fruaj-export.py: every entry the tools read in the Tutmonda Jarlibro Esperantista (1904–1910, 1912–1913) and the Oficiala Jarlibro of
UEA (1911–1914 and 1916), in the columns of tools/uea-jarlibro-export.py (Garak, 2026-12-25; Miles 18:39, the editor's wish).

    python3 tools/jarlibroj-fruaj-export.py tutmonda|oficiala ‹out tag› [--write]

One TSV a list, from the final runs' own tables (LISTS). «profile» is the profile the run's own return wrote the line under. Two lists of the Tutmonda need more
than their table: the societies of the pages read again on 2026-12-24 (jl) come from that run, the rest from 2026-12-20sx, as the settings take them; and the
towns proved on 2026-12-24 and 25 (towns-2026-12-24/) are written in, matched by page and entry, the text's lines having moved since the run.
Writes dowse/‹source›/EXPORT-‹out tag›/ with a README in Esperanto; refuses to overwrite. No name search; profiles are only looked up by name."""
import collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DW = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "dowse")
TJ, T12, OJ = "tutmonda-jarlibro-esperantista", "tutmonda-jarlibro-1912-1913", "oficiala-jarlibro"
# list: (folder, table, return, the lists' years)
LISTS = {"tutmonda": [("membroj", TJ, "members-2026-12-19to.tsv", "facts-return-2026-12-19to-members.md"),
                      ("grupanoj-1907", TJ, "members-2026-11-15tfg.tsv", "facts-return-2026-11-15tfg-members.md"),
                      ("korespondado", TJ, "members-2026-12-26tfk.tsv", "facts-return-2026-11-15tfk-members.md"),
                      ("societoj", TJ, "societies-2026-12-24jl.tsv", "facts-return-2026-12-24jl-pages-societies.md"),
                      ("sxangxitaj-adresoj", TJ, "adresoj-2026-11-20ad2.tsv", "facts-return-2026-11-20ad2-adresoj.md"),
                      ("delegitoj-1912-1913", T12, "delegitoj-2026-12-19te.tsv", "facts-return-2026-12-19te-delegitoj.md"),
                      ("grupoj-1912-1913", T12, "grupoj-2026-12-19te.tsv", "facts-return-2026-12-19te-grupoj.md")],
         "oficiala": [("delegitoj", OJ, "delegitoj-2026-12-19oa.tsv", "facts-return-2026-12-19oa-delegitoj.md"),
                      ("entreprenoj", OJ, "entreprenoj-2026-12-19oa.tsv", "facts-return-2026-12-19oa-entreprenoj.md")]}
# 1916, read for these tables only (tools/oficiala-jarlibro-1916-extract.py): no return, the profile's heading stands in the table itself
O16, KEY16 = "delegitoj-1916-2026-12-25o16e.tsv", "oficiala-jarlibro-uea-1916-anno-0005"
SX = ("societies-2026-12-20sx.tsv", "facts-return-2026-12-20sx-without-24jl-pages-societies.md")
TITLE = {"tutmonda": ("La Tutmonda Jarlibro Esperantista 1904–1910, 1912 kaj 1913", "la sep volumoj de 1904 ĝis 1910, kaj tiuj de 1912 kaj 1913 kun ĝia Aldono"),
         "oficiala": ("La Oficiala Jarlibro de UEA 1911–1914 kaj 1916", "kvin volumoj; en 1915 kaj 1917–1919 neniu aperis")}
WHAT = {"membroj": "la membroj laŭ urboj, 1904–1907", "grupanoj-1907": "la membroj sub ĉiu grupo, 1907", "korespondado": "la «Internacia Korespondado», 1908–1910",
        "societoj": "la oficistoj de la grupoj kaj societoj, 1904–1910", "sxangxitaj-adresoj": "la ŝanĝitaj kaj ripetitaj adresoj, 1904 kaj 1906",
        "delegitoj-1912-1913": "la delegitoj de UEA", "grupoj-1912-1913": "la oficistoj de la grupoj", "delegitoj": "la delegitoj de UEA, 1911–1914 kaj 1916",
        "entreprenoj": "la oficistoj de la Esperantiaj Asocioj kaj Entreprenoj, 1911–1914"}
# the «Internacia Korespondado» of 1908–1910 read again on 2026-12-26, its countries and towns mended (jarlibro-members.py, KOR_BANDS and kor_town). ITS JOINS ARE THE
# FACTS' OWN, carried to the new rows by page and name (this list), not the new run's: what that run would join besides is not ruled on yet
KOR_JOINS = "KORESPONDADO-JOINS-2026-12-26.tsv"
NOTE16 = """Pri 1916:

- La adresaro estas ordigita ĝis la 1-a de novembro 1915. La kolumno *office* tenas la militajn markojn de la libro: «Anst.» estas anstataŭanto dum la milito, «(mob.)» delegito mobilizita; ankaŭ la kvartalon aŭ la klubon, kie ĝi estas presita («D (mob.) (2a kvartalaro)»).
- La dek vakaj oficoj kaj la resendoj («Oni sin turnu al la Delegito de …») ne estas eroj de la tabelo.
- Listo de la Entreprenoj mankas en tiu volumo.
- Nomo en krampoj kun demandosigno («[Miller?]») estas necerte legita.

"""
rd = lambda f: list(csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"))
LOC = re.compile(r"· ([\w-]+), PDF (\d+)[^·]*?, l\. (\d+)")


def shared():
    """tools/uea-jarlibro-export.py: its columns, its README's words and its profile look-ups."""
    argv, sys.argv = sys.argv, [sys.argv[0]]
    sp = importlib.util.spec_from_file_location("ue", os.path.join(ROOT, "tools", "uea-jarlibro-export.py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    sys.argv = argv; return m


def landed(f, H, U):
    """{(year, pdf, line): the stems of the heading}, {year: item}, {the pages}, from a run's return."""
    out, items, pages = {}, collections.defaultdict(collections.Counter), set()
    for l in open(f, encoding="utf-8"):
        q = LOC.search(l) if l.startswith("- $$$") else None
        if not q: continue
        h = l.split("$$$")[1].strip(); it, p, n = q.groups(); y = re.search(r"19\d\d", it)[0]
        y = "1913a" if re.search(r"9385535|aldono", it) else y; items[y][it] += 1; pages.add((y, p))
        out.setdefault((y, p, n), []).append(H.get(h) or [re.sub(r"[^a-z]+", "-", U.fold(h))])
    return out, {y: c.most_common(1)[0][0] for y, c in items.items()}, pages


def proved():
    """{(year, pdf): [(the entry's letters, the town)]}, the later file last; an entry named twice with two towns is left out."""
    out = collections.defaultdict(dict)
    for f, c in (("TOWNS-PROVED-2026-12-24.tsv", "town"), ("MEMBER-TOWNS-2026-12-25jo.tsv", "town now")):
        for r in rd(os.path.join(DW, TJ, "towns-2026-12-24", f)):
            if r[c].strip(): out[(r["year"], r["PDF"])][letters(r["entry"])] = r[c].strip()
    return out


def back(R):
    """1911–1914: the title before the name («Fino», «Dro») and the country, which the run's table left out, put back from the same parse of the same pages;
    only where the row is met again, by its volume, page, line and name (all but one of 4,837, 2026-12-25). No join is touched."""
    argv, sys.argv = sys.argv, [sys.argv[0]]
    sp = importlib.util.spec_from_file_location("o16", os.path.join(ROOT, "tools", "oficiala-jarlibro-1916-extract.py")); X = importlib.util.module_from_spec(sp); sp.loader.exec_module(X); sys.argv = argv
    seen = {}
    for y, v in X.OJ.VOLS.items():
        for p, n, _town, where, _code, text in X.OJ.parse(*v[:3])[0]: seen[(str(y), str(p), str(n), X.OJ.name_rest(text)[0])] = (text, where)
    met = 0
    for r in R:
        t = seen.get((r["year"], r["pdf"], r["line"], r["name as printed"]))
        if t: r["name as printed"], r["country"] = X.titled(t[0], r["name as printed"]), X.country(t[1]); met += 1
    print(f"1911–1914: {met} of {len(R)} rows met again")


def letters(s): return re.sub(r"[\W_]", "", s).lower()


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    if len(a) != 2 or a[0] not in LISTS: sys.exit(__doc__)
    which, tag = a; write = "--write" in sys.argv; U = shared(); H = U.heads(); res = {}
    out = os.path.join(DW, TJ if which == "tutmonda" else OJ, f"EXPORT-{tag}")
    if write and os.path.exists(out): sys.exit(f"refused, exists: {out}")
    for lst, src, table, ret in LISTS[which]:
        R = rd(os.path.join(DW, src, table)); L, items, pages = landed(os.path.join(DW, src, ret), H, U)
        if lst == "societoj":   # the pages of jl's return from jl, all the others from sx
            L2, i2, p2 = landed(os.path.join(DW, TJ, SX[1]), H, U); S2 = rd(os.path.join(DW, TJ, SX[0]))
            if pages & p2: sys.exit(f"refused: society pages in both returns: {sorted(pages & p2)[:5]}")
            old = {(r["year"], r["pdf"]) for r in S2}
            R = [r for r in S2 if (r["year"], r["pdf"]) not in pages] + [r for r in R if (r["year"], r["pdf"]) in pages or (r["year"], r["pdf"]) not in old]
            R.sort(key=lambda r: (r["year"], int(r["pdf"]))); L.update(L2); items = {**i2, **items}
        if which == "oficiala" and lst == "delegitoj":
            back(R); R += rd(os.path.join(DW, OJ, O16)); items["1916"] = KEY16
        if lst == "korespondado":
            L, K = {}, {(r["year"], r["pdf"], r["line"]): r["heading"] for r in rd(os.path.join(DW, TJ, KOR_JOINS))}
            for r in R:
                k = (r["year"], r["pdf"], r["line"])
                if k in K: r["verdict"], r["heading"] = "line", K.pop(k)
                elif r["verdict"].startswith("line"): r["verdict"] = "held: nova kunigo, ankoraŭ ne kontrolita"
            if K: sys.exit(f"refused: joins on no row of the table: {sorted(K)[:5]}")
        P, done, rows, gone, nokey = proved() if lst == "membroj" else {}, collections.Counter(), [], set(), 0
        for r in R:
            y = r.get("year") or r.get("vol") or ""; v = r.get("verdict") or ""
            name = r.get("name as printed") or " ".join(x for x in (r.get("surname", ""), r.get("the rest of the name", "")) if x)
            town = r.get("town", "")
            if (y, r["pdf"]) in P:
                w = letters(name + r.get("the rest", "")); k = letters(name)
                t = {tw for e, tw in P[(y, r["pdf"])].items() if len(k) > 3 and e.startswith(k) and (e.startswith(w[:len(k) + 8]) or w.startswith(e))}
                if len(t) == 1:   # «Londono (London)»: the printed form in the brackets; the same town in another form is no change
                    tw = t.pop(); f = re.match(r"(.+?) \((.+)\)$", tw); forms = [f[2], f[1]] if f else [tw]
                    if town.split(" (")[0] and any(U.fold(x) == U.fold(town) for x in forms): done["the same town"] += 1
                    else: town = forms[0]; done["towns written in"] += 1
            prof = ""
            if v.startswith("line"):
                got = L.get((y, r["pdf"], r["line"]), []) or ([H.get(r["heading"]) or [re.sub(r"[^a-z]+", "-", U.fold(r["heading"]))]] if r.get("heading") else []); hits = r.get("roster hits (borne out by)", ""); m = [x[0].strip() for x in U.BORNE.findall(hits)]
                S = sorted({s for g in got for s in g}); S = [s for s in S if s in m] or S or sorted(set(m))
                prof = S[0] if len(S) == 1 else U.of_family(S, name) if S else ""; prof = U.FOLDED.get(prof, prof)
                if prof and not U.standing(prof): gone.add(prof)
                prof = U.standing(prof); nokey += not prof
            rows.append({**dict.fromkeys(U.COLS, ""), "list": lst, "year": y, "item": items.get(y, ""), "pdf": r["pdf"], "line": r["line"], "country": r.get("country", ""), "town": town,
                         "office": r.get("role") or r.get("code") or "", "organisation": r.get("group", ""), "name as printed": name,
                         "address": r.get("the rest", "") or r.get("address", ""), "profile": prof, "verdict": v})
        res[lst] = rows; j = sum(x["verdict"].startswith("line") for x in rows)
        print(f"{lst:20} {len(rows):6} entries, {j:6} joined ({nokey} without a profile that stands: {len(gone)} people) {dict(done)}; no item: {sum(not x['item'] for x in rows)}; items {items}")
    F = {}
    for lst, src, _t, _r in LISTS[which]: F.setdefault(src, {})[lst] = res[lst]
    for src, part in F.items(): U.novaj(os.path.join(DW, src), part, H)
    if not write: print("(dry run: --write to write)"); return
    os.makedirs(out); num = lambda n: f"{n:,}".replace(",", " ")
    for lst, rows in res.items():
        with open(os.path.join(out, f"{lst}.tsv"), "x", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, U.COLS, delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(rows)
    t, vols = TITLE[which]
    with open(os.path.join(out, "README.md"), "x", encoding="utf-8") as fh:
        fh.write(f"# {t}: ĉiuj legitaj eroj ({tag})\n\n`[tools/jarlibroj-fruaj-export.py {which}; Garak, 2026-12-26]`\n\n"
                 f"Ĉiu ero, kiun la iloj legis en la nomlistoj ({vols}), kunigita kun profilo aŭ ne, unu dosiero por ĉiu listo:\n\n| Dosiero | La listo | Rulado | Eroj | Kunigitaj |\n|---|---|---|---|---|\n"
                 + "".join(f"| {l}.tsv | {WHAT[l]} | {re.search(r'20[^.]+', tb)[0]}{' kaj 2026-12-20sx' if l == 'societoj' else ' kaj 2026-12-25o16e (1916)' if which == 'oficiala' and l == 'delegitoj' else ''} | {num(len(res[l]))} | {num(sum(x['verdict'].startswith('line') for x in res[l]))} |\n" for l, _s, tb, _r in LISTS[which])
                 + "\n" + U.COLUMNS_EO + ("La jaro «1913a» estas la Aldono de 1913–1914.\n\n" if which == "tutmonda" else NOTE16) + U.NOTES_EO)
    print(f"written: {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
