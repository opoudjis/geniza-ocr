#!/usr/bin/env python3
"""uea-jarlibro-export.py: the scope-free export of cupel 32's name lists (the dowse runbook, D4c; Ezri, 2026-12-17, at
the cupel's close; the format fixed 2026-12-16 11:3x, the editor 11:0x).

    tools/uea-jarlibro-export.py ‹out tag› [--write]

Every entry each list tool read, joined or not, one TSV per list, from the final run's own table of entries
(dowse/uea-jarlibro-1920-1946/‹stem›-‹run›.tsv, RUNS below), in the fixed columns: list · year · item · pdf · line ·
country · town · office · organisation · name as printed · address · occupation · profile · verdict. «profile» is the
roster key the tool bore out (the candidate whose reason is not «—»), for a row it joined; empty otherwise. «occupation»
is empty: no list tool parses it apart (it stays in «address», as printed). Writes
dowse/uea-jarlibro-1920-1946/EXPORT-‹out tag›/‹list›.tsv and a README; refuses to overwrite."""
import csv, importlib.util, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# THE SET (cupel 33a, step 6; 2026-12-22, Garak; the editor 02:1x): «--set c33a» exports UEA's yearbooks
# 1947–1964, part I, from their final runs (RUNS33; no rulings: the 33a held triage closed with nothing filed, the editor
# 2026-12-21 17:53); without it, cupel 32 exactly as before
SET = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "c32"
if "--set" in sys.argv: _i = sys.argv.index("--set"); sys.argv = sys.argv[:_i] + sys.argv[_i + 2:]
D = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "dowse", {"c32": "uea-jarlibro-1920-1946", "c33a": "uea-jarlibro-1947-1964", "c33b": "uea-jarlibro-1946-1974"}[SET])
# the runs of cupel 32's facts-config.json as Ezri switched it (2026-12-22 21:18; those of 2026-12-16, exported 2026-12-17, stand in git); since 2026-12-24
# (Garak, on Ezri's word of 2026-12-23 22:23) the groups c32gb and the institutions i6
RUNS = [("delegitoj", "2026-12-22c32t"), ("grupoj", "2026-12-23c32gb"), ("institucioj", "2026-12-23i6"), ("korespondantoj", "2026-12-21k13"),
        ("estraroj", "2026-12-21e28"), ("gazetoj", "2026-12-21g13"), ("lingvakomitato", "2026-12-21l10"),
        ("membroj", "2026-12-21m9"), ("komitato", "2026-12-21km8"), ("patronoj", "2026-12-21pt4")]
# the card persons' gate (Ezri, 2026-12-22; the editor 13:3x): the delegates c33ae (the VĈD mend and the
# gate), lk l33d, komitato k33c, membroj m33b; c33ac, c33ad, l33c, k33b and m33a kept, not exported; then Ezri's stands
# (13:40) written through as c33af and l33e
# and the second sign for a join on one initial (Ezri 14:55): c33ag, e33f, l33f, k33d, m33c
# and the yearbook circle, the full forename and the town rule (2026-12-22, the evening): the delegates c33aj
# and the boards read again with 33b's reading (Ezri, 2026-12-23 10:08): e33g
RUNS33 = [("delegitoj", "2026-12-22c33aj"), ("estraroj", "2026-12-23e33g"), ("lingvakomitato", "2026-12-22l33f"),
          ("komitato", "2026-12-22k33d"), ("patronoj", "2026-12-22p33a"), ("membroj", "2026-12-22m33c")]
if SET == "c33a": RUNS = RUNS33
# CUPEL 33b (2026-12-23, Garak): the delegates and the supplements of 1946–1949, the boards and UEA's own lists of 1965–1974
if SET == "c33b": RUNS = [("delegitoj", "2026-12-23c33bc"), ("estraroj", "2026-12-23e33b"), ("listoj", "2026-12-23u33b")]
COLUMNS_EO = """La kolumnoj:

- *list*, *year*, *item*, *pdf*, *line*: la listo, la jaro de la volumo, la volumo, la PDF-paĝo de la skanaĵo, la linio de la OSR-teksto je la dato de la rulado (postaj korektoj de la teksto povas ŝovi ĝin; la PDF-paĝo restas);
- *country*, *town*: la lando, kie la ilo legis ĝin, kaj la urbo;
- *office*, *organisation*: la ofico (D delegito, VD vicdelegito, SD subdelegito, ĈD ĉefdelegito, VĈD vicĉefdelegito, FD fakdelegito, JD junulara delegito, aŭ la vorto de la listo) kaj la organizo;
- *name as printed*: la nomo, kiel la OSR legis ĝin;
- *address*: la cetero de la ero, kun la profesio, kie ĝi estas presita; | dividas ĝiajn partojn;
- *occupation*: ĉiam malplena, ĉar neniu ilo apartigas la profesion de la adreso;
- *profile*: la persono de la prosopografio, se la ero estas kunigita;
- *verdict*: «line»: kunigita; «held: …»: nedecidita, kun la kialo; «ne en la nomaro», «ne en la listo», «alia»: ne persono de la prosopografio; «ne persono»: la ilo legis ion, kio ne estas persono.

"""
NOTES_EO = """Gravas scii:

- La nomoj kaj urboj estas tiuj de la OSR, kun ĝiaj mislegoj. Nur la kunigitaj eroj estis kontrolitaj kontraŭ profilo.
- La korektoj faritaj permane post la rulado staras en la faktoj de la prosopografio, ne ĉi tie.
- Kunigita ero sen *profile* apartenas al persono, kiu ne plu havas profilon, ĉar li aŭ ŝi estas ekster la amplekso de la prosopografio.

La iloj, iliaj mezuroj kaj iliaj limoj: la paĝo «La jarlibroj kaj la adresaroj» de la Genizo.
"""
COLS = ["list", "year", "item", "pdf", "line", "country", "town", "office", "organisation", "name as printed", "address",
        "occupation", "profile", "verdict"]
BORNE = re.compile(r"(?:^|; )([^;()]+?) \((?:exact|near|[^;)]*?); (?!—)([^)]+)\)")


def items():
    argv, sys.argv = sys.argv, [sys.argv[0], "--set", SET]
    sp = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
    OJ = importlib.util.module_from_spec(sp); sp.loader.exec_module(OJ)
    sys.argv = argv
    global KEYOF, READER; KEYOF, READER = OJ.KEYS, OJ
    return {y: OJ.KEYS.get(v[0], v[0]) for y, v in OJ.VOLS.items()}


KEYOF, READER = {}, None
# TWO PAGES OF 1934 READ AGAIN after the chain gutter3 (2026-12-24y34p; Garak, 2026-12-25): the run's table has their old, garbled reading, in the
# delegates and in the groups. Their rows are taken from the page as it reads now, their profiles from the return y34p
REREAD, Y34P = {("1934", "152"), ("1934", "199")}, "facts-return-2026-12-24y34p-delegitoj.md"


def reread(lst, IT, H):
    """The rows of REREAD: the delegates by the reader's own parse; of the groups the one officer the return names."""
    L = {}
    for l in open(os.path.join(D, Y34P), encoding="utf-8"):
        q = re.search(r"PDF (\d+), l\. (\d+)", l) if l.startswith("- $$$") else None
        if q:
            f = l.split(" · "); h = l.split("$$$")[1].strip(); o = re.match(r"\{ofico: (.+?) de (.+), ([^,}]+)\}", f[1])
            e = L.setdefault(q.groups(), {"stem": (H.get(h) or [""])[0], "sent": f[2]})
            if o: e.update(role=o[1], body=o[2], town=o[3])
            m = re.match(r"(.+?) loĝas ĉe (.+?) \(", f[2])
            if m: e["addr"] = m[2]
    row = lambda p, n, **k: {**dict.fromkeys(COLS, ""), "list": lst, "year": 1934, "item": IT[1934], "pdf": str(p), "line": str(n), **k}
    if lst == "grupoj":
        return [row(p, n, town=e["town"], office=e["role"], organisation=e["body"], address=e.get("addr", ""), profile=standing(e["stem"]), verdict="line",
                    **{"name as printed": re.sub(r" estas .*", "", e["sent"])}) for (p, n), e in L.items() if e.get("body") != "U. E. A."]
    out = []
    for _y, p in sorted(REREAD):
        for pdf, n, town, region, code, text in READER.parse(READER.VOLS[1934][0], int(p), int(p))[0]:
            if code == "EG": continue
            name, _c, rest = text.partition(","); e = L.get((str(pdf), str(n)), {})
            out.append(row(pdf, n, town=e.get("town", town), office=code, address=" | ".join(x.strip() for x in rest.split(",") if x.strip()), profile=standing(e.get("stem", "")),
                           verdict="line" if e else "held: paĝo relegita, ne serĉita", **{"name as printed": name.strip()}))
    return out
# headings whose lines the harvest writes into another profile (found by their yearbook places, 2026-12-23, Garak)
FOLDED = {"bosque-y-carbonell": "carbonell-y-bosque", "caetano-coutinho": "coutinho", "de-marich": "marich", "dreves-uitterdijk": "uitterdijk", "garzon": "garzon-ruiz", "mabon-warden": "warden", "marie-hankel": "hankel", "rossello": "rossello-ordines",
          "zabilon": "zabilon-d-her", "yui": "jui"}
def item_of(lst, r, y, IT):
    """The volume a row was read in. In 33b the boards of 1971–1974 stand in part II, and the lists' table names its volume."""
    if SET == "c33b" and lst == "listoj": return KEYOF[f"UEA-Jarlibro-{r['volume']}"]
    if SET == "c33b" and lst == "estraroj": return KEYOF[f"UEA-Jarlibro-{y}-{'I' if y < 1971 else 'II'}"]
    return IT.get(y, "")


def standing(stem):
    """The profile that stands for STEM: itself; else the one whose name has the same letters (rollet-de-lisle, rollet-de-l-isle; 2026-12-24); else none."""
    if not _ST: _ST.update({x.name[:-3]: x.name[:-3] for x in os.scandir(os.path.join(ROOT, "published", "heterophony-resources", "geniza", "profiles")) if x.name.endswith(".md")})
    same = [x for x in _ST if x.replace("-", "") == stem.replace("-", "")] if stem and stem not in _ST else []
    return stem if stem in _ST else same[0] if len(same) == 1 else ""
_ST = {}


def bare(s): return re.sub(r"[\W_]", "", s).lower()


def fold(s): return "".join(x for x in unicodedata.normalize("NFD", s) if not unicodedata.combining(x)).lower().replace("ł", "l").replace("ø", "o").replace("ß", "ss").replace("ı", "i")


def of_family(S, name):
    """Of several profiles under one heading (georges-stroele, the ambiguous file of a surname): the one person whose given names fit the printed ones,
    else the surname's own ambiguous file, else none."""
    w = re.findall(r"[a-z]+", fold(name)); common = set.intersection(*(set(s.split("-")) for s in S)); fit = []
    for s in S:
        if s.endswith("-ambiguous"): continue
        g = [x for x in s.split("-") if x not in common]
        if g and all(any(x == y or len(min(x, y, key=len)) == 1 and x[0] == y[0] for y in w if y not in common) for x in g): fit.append(s)
    return fit[0] if len(fit) == 1 else next((s for s in S if s.endswith("-ambiguous")), "")


def heads():
    """{a profile's heading: the stems that bear it}"""
    P, out = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "profiles"), {}
    for x in os.scandir(P):
        if x.name.endswith(".md"):
            with open(x.path, encoding="utf-8") as fh:
                l = next((l for l in fh if l.startswith("- $$$")), "")
            if l: out.setdefault(l.split("$$$")[1].strip(), []).append(x.name[:-3])
    return out


def landed(lst, run, H):
    """{(year, pdf, line): [(the stems of the heading a line landed under, its sentence)]}, from the run's own return (Garak, 2026-12-22: a ruling by hand may name
    another profile than the tool's first candidate, so the candidates do not tell which one the row joined)."""
    out = {}; ret = f"facts-return-{run}-{lst}.md"
    if SET == "c32":   # the return in force in the settings: the run's own, mended since (2026-12-23, «…q»: some lines of the delegates and of the Lingva Komitato stand under another head)
        ret = next((r for r in json.load(open(os.path.join(D, "facts-config.json"), encoding="utf-8"))["returns"] if r.endswith(f"-{lst}.md")), ret)
    for l in open(os.path.join(D, ret), encoding="utf-8"):
        q = re.search(r"-jarlibro-(19\d\d)[\w-]*, PDF (\d+)[^·]*?, l\. (\d+)", l) if l.startswith("- $$$") else None
        if q: h = l.split("$$$")[1].strip(); out.setdefault((re.search(r"[\w-]*-jarlibro-[\w-]*(?=, PDF)", l)[0], *q.groups()[1:]) if SET == "c33b" else q.groups(), []).append((H.get(h) or [re.sub(r"[^a-z]+", "-", fold(h))], bare(l.split(" · ")[2])))
    return out


# THE LINES ADDED AFTER THE RUNS (2026-12-26, Garak): the joins of 25 December, reached by the mended surname rule and accepted by Ezri, stand in a return of
# their own in each folder; their rows, held in the run's table, are joined here
NOVAJ = "facts-return-2026-12-25gl-novaj.md"


def novaj(folder, res, H):
    """Join the rows of RES that the folder's NOVAJ return names: by volume, page, line and name, else the nearest unjoined row of the page that bears the name."""
    E, let, words = {}, lambda s: re.sub(r"[^a-z]", "", fold(s)), lambda s: set(re.findall(r"[a-z]+", fold(s)))
    for l in open(os.path.join(folder, NOVAJ), encoding="utf-8"):
        q = re.search(r"· ([\w-]+), PDF (\d+)[^·]*?, l\. (\d+)", l) if l.startswith("- $$$") else None
        if q:
            h = l.split("$$$")[1].strip(); y = "1913a" if re.search(r"9385535|aldono", q[1]) else re.search(r"19\d\d", q[1])[0]
            E.setdefault((y, q[2], q[3]), (h, let(l.split(" · ")[3]), words(l.split(" · ")[3]), words(l.split(" · ")[2])))
    P = {}
    for r in (r for rows in res.values() for r in rows): P.setdefault((str(r["year"]), str(r["pdf"])), []).append(r)
    done, left = 0, []
    for near in (False, True):
        for k, (h, anc, ws, sent) in list(E.items()):   # («J. P. Nix», printed «Nix, S-ro J. P.»; «V. L. Cao», printed «FD: La VD»)
            rows = [r for r in P.get(k[:2], []) if len(let(r["name as printed"])) >= 3 and (let(r["name as printed"]) in anc or words(r["name as printed"]) <= (ws if near else ws | sent)) and (near or str(r["line"]) == k[2])]
            free = [r for r in rows if not r["verdict"].startswith("line")]
            if not rows: continue
            del E[k]
            if not free: continue   # joined already
            r = min(free, key=lambda r: abs(int(r["line"]) - int(k[2]))); S = H.get(h) or [re.sub(r"[^a-z]+", "-", fold(h))]
            p = S[0] if len(S) == 1 else of_family(S, r["name as printed"]); r["verdict"], r["profile"] = "line", standing(FOLDED.get(p, p)); done += 1
    print(f"the lines added after the runs: {done} rows joined; not met: {[(*k, v[0]) for k, v in E.items()]}")


# THE TITLE BEFORE THE NAME («Fino Irma Gyulay», «Dro Jean Dardel»), which the runs left out, put back in the delegates of 1920–1946 from the same parse of the
# same pages; only the book's own words for a title, and only where the row is met again (34,618 of 34,641; 2026-12-26). No join is touched
TITLE = re.compile(r"^(?:[FS]-?ino|D-?ro|S-?ro|Prof|Rev|Kol)\.?(?: (?:D-?ro|med|jur|phil|fil|Prof)\.?)*$")


def titles(rows):
    seen, by, met, put = {}, {}, 0, 0
    for y, v in READER.VOLS.items():
        for p, n, _town, _where, _code, text in READER.parse(*v[:3])[0]:
            m = READER.name_rest(text)[0]; seen[(str(y), str(p), str(n), m)] = text; by.setdefault((str(y), str(p), m), []).append(text)
    for r in rows:
        m = r["name as printed"]; k = (str(r["year"]), str(r["pdf"]), m); two = by.get(k, [])
        t = seen.get((*k[:2], str(r["line"]), m)) or (two[0] if len(two) == 1 else "")
        if not t: continue
        met += 1; raw = t.split(",")[0].strip(); i = raw.find(m); w = re.sub(r"^[^\w]+", "", raw[:max(i, 0)]).strip()
        if m and TITLE.match(w): r["name as printed"] = f"{w} {m}"; put += 1
    print(f"titles: {met} of {len(rows)} rows met again, {put} with a title")


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else sys.exit(__doc__)
    write = "--write" in sys.argv
    IT = items()
    out = os.path.join(D, f"EXPORT-{tag}")
    if write and os.path.exists(out): sys.exit(f"refused, exists: {out}")
    res, H = {}, heads()
    for lst, run in RUNS:
        rows, L, gone = [], landed(lst, run, H), set()
        for r in csv.DictReader(open(os.path.join(D, f"{lst}-{run}.tsv"), encoding="utf-8"), delimiter="\t"):
            if "volume" in r: r["year"] = r["volume"][:4]
            if r.get("year") in (None, "", "year") or SET == "c32" and lst in ("delegitoj", "grupoj") and (r["year"], r["pdf"]) in REREAD: continue
            y = int(r["year"]); it = item_of(lst, r, y, IT)
            v = r.get("verdict", "")
            prof = ""
            if v == "line":
                hits = r.get("roster hits (borne out by)", ""); m = [x[0].strip() for x in BORNE.findall(hits)]; c = set(re.findall(r"(?:^|; )([^;()]+?) \(", hits)); got = L.get((it if SET == "c33b" else r["year"], r["pdf"], r["line"]), [])
                if len({tuple(s) for s, _x in got}) > 1: got = [g for g in got if bare(r["name as printed"]) in g[1]] or [g for g in got if set(g[0]) & c] or got   # two people on one line of the page
                S = sorted({s for g, _x in got for s in g}); S = [s for s in S if s in c and s in m] or [s for s in S if s in c] or S
                prof = S[0] if len(S) == 1 else of_family(S, r["name as printed"]) if S else ""
                prof = FOLDED.get(prof, prof)
                if prof and not standing(prof): gone.add(prof)
                prof = standing(prof)   # none: out of scope since the harvest of 2026-12-23: no profile stands
            elif v.startswith("line, "):   # joined by hand, its line not written, the prose having the fact («jam en la prozo»): the ruling's own profile
                m = {x[0].strip() for x in BORNE.findall(r.get("roster hits (borne out by)", ""))} or set(re.findall(r"(?:^|; )([^;()]+?) \(hand", r.get("roster hits (borne out by)", "")))
                prof = FOLDED.get(*[next(iter(m))] * 2) if len(m) == 1 else ""
                if prof and not standing(prof): gone.add(prof)
                prof = standing(prof)
            rows.append({"list": r.get("list", lst) if lst == "listoj" else lst, "year": y, "item": it, "pdf": r["pdf"], "line": r["line"],
                         "country": r.get("country", ""), "town": r.get("town", ""), "office": re.sub(r"^\w+: (?:UEA, )?|, (?:UEA|Akademio)$", "", r["role"]) if lst == "listoj" else r.get("role") or r.get("code", ""),
                         "organisation": r.get("group", "") or ("UEA" if SET == "c33a" and lst in ("membroj", "patronoj") or lst == "listoj" and r.get("list") != "akademio" else "Akademio" if lst == "listoj" else ""),
                         "name as printed": r.get("name as printed", ""),
                         "address": r.get("the rest", "") or r.get("the line", ""), "occupation": "", "profile": prof, "verdict": v})
        if SET == "c32" and lst in ("delegitoj", "grupoj"): rows = sorted(rows + reread(lst, IT, H), key=lambda x: int(x["year"]))
        res[lst] = rows
        joined = sum(1 for x in rows if x["verdict"].startswith("line"))
        noprof = sum(1 for x in rows if x["verdict"].startswith("line") and not x["profile"])
        print(f"{lst:15} {run:16} {len(rows):6} entries, {joined:6} joined ({noprof} joined without a profile key: {len(gone)} people whose profile no longer stands)")
    novaj(D, res, H)   # (before the titles: the names are compared)
    if SET == "c32": titles(res["delegitoj"])
    if not write: print("(dry run: --write to write)"); return
    os.makedirs(out)
    for lst, rows in res.items():
        with open(os.path.join(out, f"{lst}.tsv"), "x", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, COLS, delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(rows)
    with open(os.path.join(out, "README.md"), "x", encoding="utf-8") as fh:
        title, what = {"c32": ("La jarlibroj de UEA 1920–1936 kaj de IEL 1937–1946", "21 volumoj"), "c33a": ("La jarlibroj de UEA 1947–1964, unua parto", "18 volumoj"),
                       "c33b": ("La jarlibroj de UEA 1965–1974 kaj la suplementoj de 1946–1949", "la suplementoj de 1946–1949 kaj la volumoj de 1965–1974")}[SET]
        num = lambda n: f"{n:,}".replace(",", " ")
        fh.write(f"# {title}: ĉiuj legitaj eroj ({tag})\n\n`[tools/uea-jarlibro-export.py{' --set ' + SET if SET != 'c32' else ''}; Garak, 2026-12-26]`\n\n"
                 f"Ĉiu ero, kiun la iloj legis en la nomlistoj ({what}), kunigita kun profilo aŭ ne, unu dosiero por ĉiu listo:\n\n"
                 "| Listo | Rulado | Eroj | Kunigitaj |\n|---|---|---|---|\n"
                 + "".join(f"| {l} | {r} | {num(len(res[l]))} | {num(sum(x['verdict'].startswith('line') for x in res[l]))} |\n" for l, r in RUNS) + "\n" + COLUMNS_EO + NOTES_EO)
    print(f"written: {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
