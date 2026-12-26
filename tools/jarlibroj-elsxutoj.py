#!/usr/bin/env python3
"""The yearbooks' tables for the site (Miles, 2026-12-25; the editor, by Garak, 18:59 and 19:02: the data on the site as the
prosopography's is, on a page of its own; nothing left out, the yearbooks being public and the tables a resource for others).

    python3 tools/jarlibroj-elsxutoj.py DATE [--write] [--folder NAME]

--folder: the local folder's name under jarlibroj-eldono/, where it is not DATE: a build made again before it was ever published
gets a new folder, the earlier one left alone, and the public address keeps DATE (2026-12-25, the yearbook of 1916 come in late).

From the full exports of tools/uea-jarlibro-export.py and tools/jarlibroj-fruaj-export.py (SETS below: the folder of each set's
last export): every table as CSV (UTF-8), row for row and column for column, and the set's README.md as NOTOJ.md without the
line naming our tools and runs' author, into geniza/jarlibroj-eldono/DATE/<set>/. Then the rows of published/genizo/DOWNLOADS.tsv
under jarlibroj/DATE/, and the list on published/genizo/pages/jarlibroj-iloj.md between its marks «ELSXUTOJ JARLIBROJ».
Checked before anything is written: each CSV read back holds the same cells as its table. Without --write: the counts only.
WRITE-SET: geniza/jarlibroj-eldono/DATE/ (new, refused if it exists); DOWNLOADS.tsv (the rows of jarlibroj/DATE/ only); the page,
between the marks only."""
import csv, io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
GZ = os.path.join(ROOT, "published", "genizo")
SETS = [   # (the public folder, the export, the set's name)
    ("tutmonda-1904-1913", "tutmonda-jarlibro-esperantista/EXPORT-2026-12-26tm", "la Tutmonda Jarlibro Esperantista, 1904–1910, 1912 kaj 1913"),
    ("oficiala-1911-1916", "oficiala-jarlibro/EXPORT-2026-12-26om", "la Oficiala Jarlibro de UEA, 1911–1914 kaj 1916"),
    ("uea-iel-1920-1946", "uea-jarlibro-1920-1946/EXPORT-2026-12-26c32x", "la jarlibroj de UEA 1920–1936 kaj de IEL 1937–1946"),
    ("uea-1947-1964", "uea-jarlibro-1947-1964/EXPORT-2026-12-26c33h", "la jarlibroj de UEA 1947–1964"),
    ("uea-1965-1974", "uea-jarlibro-1946-1974/EXPORT-2026-12-26c33e", "la jarlibroj de UEA 1965–1974, kun la suplementoj de 1946–1949"),
]
NAME = {"delegitoj": "la delegitoj", "estraroj": "la estraroj", "gazetoj": "la gazetoj", "grupoj": "la grupoj", "institucioj": "la institucioj",
        "komitato": "la Komitato de UEA", "korespondantoj": "la korespondantoj", "lingvakomitato": "la Lingva Komitato",
        "membroj": "la membroj", "patronoj": "la patronoj", "listoj": "la aliaj listoj", "delegitoj-1912-1913": "la delegitoj de UEA, 1912 kaj 1913",
        "grupanoj-1907": "la membroj sub ĉiu grupo, 1907", "grupoj-1912-1913": "la oficistoj de la grupoj, 1912 kaj 1913",
        "korespondado": "la «Internacia Korespondado», 1908–1910", "societoj": "la oficistoj de la grupoj kaj societoj, 1904–1910",
        "sxangxitaj-adresoj": "la ŝanĝitaj kaj ripetitaj adresoj, 1904 kaj 1906", "entreprenoj": "la oficistoj de la Asocioj kaj Entreprenoj"}
num = lambda n: f"{n:,}".replace(",", " ") if n >= 1000 else str(n)
size = lambda b: (f"{b / 1e6:.1f}".replace(".", ",") + " MB") if b >= 1e6 else f"{round(b / 1e3)} KB"
OURS = re.compile(r" \((?:Ezri|Garak|Miles|Quark|Picard), \d{4}-\d\d-\d\d[^)]*\)")   # our signature on a verdict given by hand
csv.field_size_limit(sys.maxsize)


def main():
    if len(sys.argv) < 2 or not re.fullmatch(r"\d{4}-\d\d-\d\d", sys.argv[1]): sys.exit(__doc__)
    date, write = sys.argv[1], "--write" in sys.argv
    local = sys.argv[sys.argv.index("--folder") + 1] if "--folder" in sys.argv else date
    if not re.fullmatch(r"\d{4}-\d\d-\d\d\w*", local): sys.exit(f"--folder: a date with or without a letter, not «{local}»")
    out = os.path.join(G, "jarlibroj-eldono", local)
    files, rows, L, total = [], [], [], 0
    for folder, exp, name in SETS:
        d = os.path.join(G, "dowse", exp); ts = sorted(f for f in os.listdir(d) if f.endswith(".tsv")); links, n_set = [], 0
        for f in ts:
            stem = f[:-4]
            if stem not in NAME: sys.exit(f"no Esperanto name for the list «{stem}» ({exp})")
            t = [l.split("\t") for l in open(os.path.join(d, f), encoding="utf-8").read().rstrip("\n").split("\n")]
            t = [[OURS.sub("", c) for c in r[:-1]] + [OURS.sub("", r[-1])] if OURS.search("\t".join(r)) else r for r in t]
            bad = [i for i, r in enumerate(t, 1) if len(r) != len(t[0])]
            if bad: sys.exit(f"{exp}/{f}: {len(bad)} rows without {len(t[0])} cells, the first at line {bad[0]}")
            b = io.StringIO(newline=""); csv.writer(b, lineterminator="\n").writerows(t); s = b.getvalue()
            if list(csv.reader(io.StringIO(s, newline=""))) != t: sys.exit(f"{exp}/{f}: the CSV does not read back the same")
            files.append((os.path.join(folder, stem + ".csv"), s)); n = len(t) - 1; n_set += n
            p = f"jarlibroj/{date}/{folder}/{stem}.csv"
            rows.append((p, f"{name[0].upper() + name[1:]}: {NAME[stem]}, {num(n)} eroj (CSV, UTF-8)."))
            links.append(f"[{NAME[stem]}](/elsxutoj/{p}) ({num(n)} eroj, {size(len(s.encode()))})")
        r = open(os.path.join(d, "README.md"), encoding="utf-8").read()
        r = re.sub(r"(?m)^`\[tools/[^\n]*\]`\n\n?", "", r).replace(".tsv", ".csv"); r = re.sub(r"(?m)^(# .*?) \(\d{4}-\d\d-\d\d\w*\)$", r"\1", r)
        if re.search(r"Garak|Ezri|Miles|Quark|Picard", r): sys.exit(f"{exp}/README.md: one of our names is left in it")
        files.append((os.path.join(folder, "NOTOJ.md"), r))
        rows.append((f"jarlibroj/{date}/{folder}/NOTOJ.md", f"{name[0].upper() + name[1:]}: la notoj pri la tabeloj kaj iliaj kolumnoj."))
        L.append(f"* **{name[0].upper() + name[1:]}** ({num(n_set)} eroj): " + ", ".join(links) + f"; [la notoj](/elsxutoj/jarlibroj/{date}/{folder}/NOTOJ.md);")
        total += n_set; print(f"{folder}: {len(ts)} tables, {n_set:,} rows")
    print(f"all: {total:,} rows, {len(files)} files, {sum(len(s.encode()) for _, s in files) / 1e6:.1f} MB")
    page = os.path.join(GZ, "pages", "jarlibroj-iloj.md"); pt = open(page, encoding="utf-8").read()
    m = re.search(r"<!-- ELSXUTOJ JARLIBROJ[^\n]*-->\n(.*?)<!-- /ELSXUTOJ JARLIBROJ -->", pt, re.S)
    if not m: sys.exit("no marks «ELSXUTOJ JARLIBROJ» on the page")
    if not write: print("(nothing written; --write)"); return
    if os.path.exists(out): sys.exit(f"exists: {out}")
    for f, s in files:
        os.makedirs(os.path.dirname(os.path.join(out, f)), exist_ok=True)
        with open(os.path.join(out, f), "x", encoding="utf-8", newline="") as fh: fh.write(s)
    tsv = os.path.join(GZ, "DOWNLOADS.tsv"); lines = open(tsv, encoding="utf-8").read().rstrip("\n").split("\n")
    old = {l.split("\t")[0]: l.split("\t") for l in lines if l.startswith(f"jarlibroj/{date}/")}
    lines = [l for l in lines if not l.startswith(f"jarlibroj/{date}/")]
    for p, desc in rows:
        o = old.get(p, []) + [""] * 5
        lines.append("\t".join([p, f"../heterophony-resources/geniza/jarlibroj-eldono/{local}/{p.split('/', 2)[2]}", desc, o[3], o[4]]))
    open(tsv, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    block = ("<!-- ELSXUTOJ JARLIBROJ: generated by tools/jarlibroj-elsxutoj.py; do not edit between these marks -->\n"
             f"Eldono de {date}, {num(total)} eroj (CSV, UTF-8):\n\n" + "\n".join(L) +
             f"\n* ĉiuj dosieroj: [elsxutoj/jarlibroj/{date}/](/elsxutoj/jarlibroj/{date}/).\n<!-- /ELSXUTOJ JARLIBROJ -->")
    open(page, "w", encoding="utf-8").write(pt[:m.start()] + block + pt[m.end():])
    print("written:", os.path.relpath(out, ROOT), "·", len(rows), "rows of DOWNLOADS.tsv · the page's list")


if __name__ == "__main__":
    main()
