#!/usr/bin/env python3
"""ocr-page-dates.py — the date of the ISSUE each PDF page belongs to, for files that hold several issues across years.

    python3 tools/ocr-page-dates.py --out geniza/ocr/runs/OCR-PAGE-DATES-<date>.tsv

WHY (2026-10-10, 22:05, on the editor's stress tests: the editor agreed that tests 1 and 2 are the priority, the case
of test 1 having occurred often, and then approved this). The dowse and the harvester date a fact by its item (the item table's one year). A file holding several
years puts every fact under one year, and where those years straddle a cutoff (1914/15; 1930/31 for Ido and Occidental)
facts land on the wrong side. A screen of the multi-year items (an internal record, 2026-10-10, not published) found one genuine crossing,
oge.7; the bound volumes of La Belga Sonorilo and The Esperantist's two volumes in one scan need the same.

WHAT. One row per (item, PDF page) that a page-to-issue source dates, from:
- La Belga Sonorilo: the ÖNB bound volumes' pages matched to the per-issue run (tools/ocr-copy-align.py, the newest
  OCR-COPY-ALIGN-*-belga-sonorilo.tsv, rows held in BOTH copies): the issue file's year, number and month; a match outside
  the binding's year − 1 to + 2 is dropped (recurring matter matched to the wrong issue). The run ends Jul 1914: no page
  of it crosses a cutoff, so these dates change the year cited, not the kind.
- The Esperantist: the 26 issue stretches of the scan in the dowse's COPIES table (the page maps): vol. 1 n-roj 1–2 are
  Nov–Dec 1903, n-roj 3–14 1904 (Jan–Dec); vol. 2 n-roj 1–12 are 1905.
- oge.7: the issue starts read in an internal record of 2026-09-15 (not published): n-ro 7-8 (73-74), 25 Dec 1917 – 25 Dec 1918, from PDF
  page 157 (its wrapper); n-ro 9 (75), 25 Oct 1919, from 177; n-ro 10 (76), 25 Jan 1920, from 193 to the end. Pages before
  157 are left to the item's own year (1914).
- Progreso 1931–1954 (2026-12-24, Miles): six files of two to ten years each, by the first page of every issue (PROGRESO).
A page no source dates gets no row: the item's year stands. WRITE-SET: --out only (refuses an existing file).
"""
import argparse, csv, glob, importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza")
MON = {m: i for i, m in enumerate("jan feb mar apr maj jun jul aug sep okt nov dec".split(), 1)}


def belga_sonorilo():
    fs = sorted(glob.glob(os.path.join(G, "ocr", "runs", "OCR-COPY-ALIGN-*-belga-sonorilo.tsv")))
    out = {}
    if not fs:
        return out
    for r in csv.DictReader((l for l in open(fs[-1], encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        if r["verdict"] != "BOTH" or not r["a_item"]:
            continue
        m = re.match(r"LaBelgaSonorilo_(\d{4})_n(\d+(?:-\d+)?)_([a-z]+)", r["b_item"])
        by = re.match(r"belga[sS]onorilo\.(\d{4})", r["a_item"])
        # a binding holds its own year's volume and the next two at most (two-year bindings, a volume running Sep–Aug):
        # a match outside one year before to two after is recurring matter matched to the wrong issue, and is dropped
        if m and by and not (int(by.group(1)) - 1 <= int(m.group(1)) <= int(by.group(1)) + 2):
            continue
        if m:
            out[(r["a_item"], int(r["a_pdf_page"]))] = (m.group(1), m.group(2), m.group(3),
                                                       f"matched to {r['b_item']} PDF {r['b_pdf_page']} ({os.path.basename(fs[-1])})")
    return out


def the_esperantist():
    spec = importlib.util.spec_from_file_location("d", os.path.join(HERE, "ocr-dowse.py"))
    sys.argv = [sys.argv[0]]; m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    out = {}
    for w in m.COPIES:
        for it, rng, _ in w["copies"]:
            if it == "TheEsperantist.1903-1904.v1" and rng:
                k = re.search(r"pg-\d{4}-(v\d)n(\d+)", w["whole_in"])
                vol, no = k.group(1), int(k.group(2))
                yr = "1905" if vol == "v2" else ("1903" if no <= 2 else "1904")
                for p in range(rng[0], rng[1] + 1):
                    out[(it, p)] = (yr, str(no), "", f"vol. {vol[1]} n-ro {no}: {w['whole_in']}'s stretch in COPIES")
    return out


def oge7():
    starts = [(157, "1917", "7-8", "N-ro 7-8 (73-74), 25 Dec 1917 – 25 Dec 1918"), (177, "1919", "9", "N-ro 9 (75), 25 Oct 1919"),
              (193, "1920", "10", "N-ro 10 (76), 25 Jan 1920")]
    f = os.path.join(G, "sources", "ocr-rendersearch", "oge.7.txt")
    last = max([int(x) for x in re.findall(r"^=== page (\d+) ===", open(f, encoding="utf-8", errors="ignore").read(), re.M)] or [247]) if os.path.exists(f) else 247
    out = {}
    for i, (s, y, n, ev) in enumerate(starts):
        e = starts[i + 1][0] - 1 if i + 1 < len(starts) else last
        for p in range(s, e + 1):
            out[("oge.7", p)] = (y, n, "", f"{ev} (zzz-oge7-1917-1919-2026-09-15.md, from PDF {s})")
    return out


def wickersham_diaries():
    """WICKERSHAM'S DIARIES 1900–1941 (Ezri, 2026-12-10 02:5x; the editor). The Library's
    transcription heads each page «Diary N, YYYY month day» (the born-digital text, sources/born-digital-text/
    wickersham-diaries-1900-1941.txt): a page takes the year of its first such heading; a page with none (a cover, a
    clipping) the year of the page before, said so in the source column. The diaries run in order, so no page is
    dated back."""
    f = os.path.join(G, "sources", "born-digital-text", "wickersham-diaries-1900-1941.txt")
    if not os.path.exists(f): return {}
    parts = re.split(r"(?m)^=== page (\d+) ===\s*$", open(f, encoding="utf-8").read())
    out, last = {}, None
    for i in range(1, len(parts) - 1, 2):
        p, body = int(parts[i]), parts[i + 1]
        m = re.search(r"Diary (\d+),\s*(19[0-4]\d)", body)
        if m:
            last = m.group(2)
            out[("wickersham-diaries-1900-1941", p)] = (last, m.group(1), "", f"the page's heading «Diary {m.group(1)}, {last}»")
        elif last:
            out[("wickersham-diaries-1900-1941", p)] = (last, "", "", "no heading on the page: the year of the page before")
    return out


# PROGRESO, 1931–1954 (2026-12-24, Miles): the item table gives each file its FIRST year only, and the harvest dated the
# undated sayings of its later years «≤» that year (24 of 31 wrong: Jespersen, dead in 1943, praised in 1945, «≤ 1939»).
# (first PDF page, year, whole number, months) of every issue, read off the mastheads of the preferred text, 24 December;
# whole numbers 81 to 175, none missing. In progreso16 no. 138 (January–June 1944) is bound at the end. The Ido cutoff
# (1931) is crossed by none.
PROGRESO = {
    "progreso8": [(7, 1931, "81", "jan"), (75, 1931, "82", "mar"), (131, 1931, "83", "maj"), (183, 1931, "84", "jul"),
                  (235, 1931, "85", "sep"), (287, 1931, "86", "nov"), (355, 1932, "87", "jan"), (407, 1932, "88", "apr"),
                  (459, 1932, "89", "jun"), (511, 1932, "90", "aug"), (563, 1932, "91-92", "okt-dec")],
    "progreso10": [(7, 1933, "93", "feb"), (59, 1933, "94", "apr"), (111, 1933, "95", "jun"), (147, 1933, "96", "aug"),
                   (183, 1933, "97", "okt"), (235, 1933, "98", "dec"), (287, 1934, "99-100", "feb-apr"),
                   (341, 1934, "101-102", "jun-aug"), (393, 1934, "103-104", "sep-dec")],
    "progreso12": [(7, 1935, "105-106", "jan-jun"), (49, 1935, "107", "jul"), (93, 1935, "108", "okt"),
                   (129, 1936, "109", "jan-feb"), (157, 1936, "110", "mar-apr"), (185, 1936, "111", "maj-jun"),
                   (213, 1936, "112", "jul-aug"), (241, 1936, "113", "sep-okt"), (269, 1936, "114", "nov-dec")],
    "progreso14": [(7, 1937, "115", "jan-mar"), (35, 1937, "116", "apr-jun"), (63, 1937, "117", "jul-sep"),
                   (91, 1937, "118", "okt-dec"), (127, 1938, "119", "jan-mar"), (155, 1938, "120", "apr-jun"),
                   (183, 1938, "121", "jul-sep"), (199, 1938, "122", "okt-dec")],
    "progreso16": [(7, 1939, "123", "jan-mar"), (29, 1939, "124", "apr-jun"), (49, 1939, "125", "jul-sep"),
                   (69, 1939, "126", "okt-dec"), (85, 1940, "127", "jan-mar"), (97, 1940, "128", "apr-jun"),
                   (105, 1940, "129", "jul-sep"), (113, 1940, "130", "okt-dec"), (121, 1941, "131", "jan-jun"),
                   (133, 1941, "132", "jul-dec"), (141, 1942, "133", "jan-apr"), (149, 1942, "134", "maj-aug"),
                   (157, 1942, "135", "sep-dec"), (165, 1943, "136", "jan-jun"), (175, 1943, "137", "jul-dec"),
                   (189, 1944, "139", "jul-dec"), (197, 1945, "140", "jan-jun"), (209, 1945, "141", "jul-dec"),
                   (221, 1946, "142", "jan-mar"), (241, 1946, "143", "apr-jun"), (263, 1946, "144", "jul-sep"),
                   (283, 1946, "145", "okt-dec"), (299, 1947, "146", "jan-mar"), (317, 1947, "147", "apr-jun"),
                   (329, 1947, "148", "jul-sep"), (345, 1947, "149", "okt-dec"), (361, 1948, "150", "jan-apr"),
                   (379, 1948, "151", "maj-aug"), (395, 1948, "152", "sep-dec"), (417, 1944, "138", "jan-jun")],
    "progreso25": [(7, 1949, "153", "jan-mar"), (25, 1949, "154", "apr-jun"), (41, 1949, "155", "jul-sep"),
                   (57, 1949, "156", "okt-dec"), (73, 1950, "157", "jan-mar"), (99, 1950, "158", "apr-jun"),
                   (123, 1950, "159", "jul-sep"), (139, 1950, "160", "okt-dec"), (163, 1951, "161", "jan-mar"),
                   (189, 1951, "162", "apr-jun"), (205, 1951, "163", "jul-sep"), (229, 1951, "164", "okt-dec"),
                   (245, 1952, "165", "jan-mar"), (263, 1952, "166", "apr-jun"), (279, 1952, "167", "jul-sep"),
                   (295, 1952, "168", "okt-dec"), (311, 1953, "169", "jan-apr"), (337, 1953, "170", "maj-aug"),
                   (361, 1953, "171", "sep-dec"), (385, 1954, "172", "jan-mar"), (411, 1954, "173", "apr-jun"),
                   (435, 1954, "174", "jul-sep"), (459, 1954, "175", "okt-dec")],
}


def progreso():
    out = {}
    for it, st in PROGRESO.items():
        s = open(os.path.join(G, "sources", "ocr-preferred", it + ".txt"), encoding="utf-8", errors="ignore").read()
        last = max(int(x) for x in re.findall(r"^=== page (\d+) ===", s, re.M))
        for i, (p0, y, n, mo) in enumerate(st):
            for p in range(p0, (st[i + 1][0] - 1 if i + 1 < len(st) else last) + 1):
                out[(it, p)] = (str(y), n, mo, f"the issue's masthead, PDF {p0}")
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    # --base FILE --add wickersham (Ezri, 2026-12-10): the rows of an earlier page-dates file kept as they are, and only the
    # named source's rows added, so the new file differs from it by the rows meant. A plain run rebuilds every source,
    # and on 2026-12-10 La Belga Sonorilo's rows came out otherwise (the newer OCR-COPY-ALIGN-2026-10-11 file, 1,319 rows
    # for 10-10b's 1,181): BUILD DEBT, a ruling on which alignment stands before a plain run is made again. RULED 2026-12-19
    # (the editor, DO24): the newer alignment, 10-11, stands; the plain run made OCR-PAGE-DATES-2026-12-19 (Miles)
    ap.add_argument("--base"); ap.add_argument("--add", choices=("wickersham", "progreso")); a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing: {a.out} exists")
    if bool(a.base) != bool(a.add): sys.exit("--base and --add go together")
    rows = {}
    if a.base:
        for l in open(a.base, encoding="utf-8"):
            if l.startswith("#") or l.startswith("item\t") or not l.strip(): continue
            it, p, y, n, mo, ev = l.rstrip("\n").split("\t")
            rows[(it, int(p))] = (y, n, mo, ev)
        add = {"wickersham": wickersham_diaries, "progreso": progreso}[a.add]()
        clash = [k for k in add if k in rows]
        if clash: sys.exit(f"refusing: {len(clash)} pages already dated in the base, e.g. {clash[0]}")
        rows.update(add)
    for src in (() if a.base else (belga_sonorilo(), the_esperantist(), oge7(), wickersham_diaries(), progreso())):
        rows.update(src)
    with open(a.out, "x", encoding="utf-8") as f:
        f.write("# GENERATED by tools/ocr-page-dates.py: the date of the issue a PDF page belongs to, where a page-to-issue source "
                "gives it; the dowse carries it on each hit (page_year, page_issue). A page with no row keeps its item's year.\n")
        f.write("item\tpdf_page\tyear\tissue\tmonth\tsource\n")
        for (it, p), (y, n, mo, ev) in sorted(rows.items()):
            f.write(f"{it}\t{p}\t{y}\t{n}\t{mo}\t{ev}\n")
    import collections
    c = collections.Counter(it for it, _ in rows)
    print(f"{len(rows)} pages dated in {len(c)} items → {a.out}; " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))


if __name__ == "__main__":
    main()
