#!/usr/bin/env python3
"""A release's rows of published/genizo/DOWNLOADS.tsv, made from the release's own files (the publishing runbook, step 7;
Miles, 2026-12-24, for release 0.3, whose 162 biographies are too many to write by hand as 0.1's and 0.2's rows were).

    python3 tools/release-downloads.py VERSION --card X.Y.Z --tag TAG [--tag TAG ...] [--write]

The rows, all under prosopografio/VERSION/: the notes, the tables of prosopografio-eldono/VERSION/ (each with its count, taken
from the file), the bingo card, the gists' volume (its pages by pdfinfo) and one row a biography of
prosopografio-pdf/prosopografio-vVERSION-biografio-<stem>.pdf, named by its gist view's title (smelt/<stem>/
S4-GIST-VIEW-<TAG>.md, the last --tag that has one).
A table over 20 MB goes up compressed: <name>.csv.zip, made here beside it (GitHub refuses a file over 100 MB, and 0.3's
facts.csv has 146). With --write only; the .csv itself is then NOT to be committed.
REFUSES (nothing written): a table, the notes, the card or the gists' volume lacking; a biography without a title; two tables
that count different people than the PDFs; a link to a shadow library in any PDF (SHADOW below; no release with one).
Without --write it prints the rows and every refusal. --write: the version's rows replace those of the same path, a sha1 and a
date of upload already there kept; the other rows untouched, byte for byte.
WRITE-SET: published/genizo/DOWNLOADS.tsv; prosopografio-eldono/VERSION/*.csv.zip."""
import argparse, csv, glob, os, re, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
TSV = os.path.join(ROOT, "published", "genizo", "DOWNLOADS.tsv")
REL = "../heterophony-resources/geniza"
BIG = 20 * 2 ** 20
SHADOW = re.compile(r"libgen|library\.lol|sci-hub|z-lib|zlibrary|b-ok\.|annas-archive|scribd|vdoc\.pub|dokumen\.pub|ebin\.pub|epdf\.|"
                    r"pdfcoffee|oceanofpdf|pdfdrive|esperanto-buecher", re.I)
csv.field_size_limit(sys.maxsize)


def num(n): return f"{n:,}".replace(",", " ") if n >= 1000 else str(n)   # «60 031», as 0.2's rows have it


def pages(p):
    m = re.search(r"(?m)^Pages:\s+(\d+)", subprocess.run(["/opt/homebrew/bin/pdfinfo", p], capture_output=True, text=True).stdout)
    return int(m.group(1)) if m else 0


def shadow(p):
    r = subprocess.run(["/opt/homebrew/bin/pdfinfo", "-url", p], capture_output=True, text=True)
    return p, r.returncode, sorted({u for u in re.findall(r"https?://\S+", r.stdout) if SHADOW.search(u)})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version"); ap.add_argument("--card", required=True); ap.add_argument("--tag", action="append", required=True)
    ap.add_argument("--write", action="store_true"); a = ap.parse_args()
    v, no, rows = a.version, [], []
    pre, eld, pdf = f"prosopografio/{v}/", os.path.join(G, "prosopografio-eldono", v), os.path.join(G, "prosopografio-pdf")
    bios = sorted(glob.glob(os.path.join(pdf, f"prosopografio-v{v}-biografio-*.pdf")))
    stems = [re.search(r"-biografio-(.+)\.pdf$", p).group(1) for p in bios]
    # the notes
    if os.path.exists(os.path.join(eld, "NOTOJ.md")):
        rows.append((pre + "NOTOJ.md", f"{REL}/prosopografio-eldono/{v}/NOTOJ.md", f"La notoj de la eldono {v}: kio estas en ĝi, la aŭtorrajto, kio ankoraŭ mankas."))
    else: no.append(f"no prosopografio-eldono/{v}/NOTOJ.md")
    # the tables, counted
    def table(name):
        p = os.path.join(eld, name + ".csv")
        if not os.path.exists(p): no.append(f"no prosopografio-eldono/{v}/{name}.csv"); return None
        return csv.DictReader(open(p, encoding="utf-8", newline=""))
    def row(name, text):
        p = os.path.join(eld, name + ".csv"); z = os.path.getsize(p) > BIG
        rows.append((pre + name + (".csv.zip" if z else ".csv"), f"{REL}/prosopografio-eldono/{v}/{name}.csv" + (".zip" if z else ""),
                     text + (" (CSV, UTF-8, kunpremita ZIP)." if z else " (CSV, UTF-8).")))
        if z and a.write: big.append(p)
    big = []
    t = table("facts")
    if t is not None:
        n, who = 0, set()
        for r in t: n += 1; who.add(r["id"].split(":")[0])
        row("facts", f"La faktoj: {num(n)}, unu vico por ĉiu linio de la profiloj")
        if who != set(stems): no.append(f"facts.csv and the PDFs differ: only facts {sorted(who - set(stems))}, only PDFs {sorted(set(stems) - who)}")
    t = table("groups")
    if t is not None:
        n, gs = 0, set()
        for r in t: n += 1; gs.add(r["group"])
        row("groups", f"La grupoj de faktoj: {num(len(gs))} grupoj, {num(n)} membrecoj")
    t = table("episodes")
    if t is not None:
        n, who = 0, set()
        for r in t: n += 1; who.add(r["episode"].split(":")[0])
        row("episodes", f"La epizodoj: {num(n)}, kun la grupoj kaj faktoj, sur kiuj ili ripozas")
        if set(stems) - who: no.append(f"no episode in episodes.csv: {sorted(set(stems) - who)}")
    for name, text in (("sources", "La {} fontoj cititaj, ĉiu kun sia plena eniro kaj ĝia stato pri aŭtorrajto"),
                       ("people", "La {} personoj: nomo, numero sur la bingo-karto, naskiĝo kaj morto, la PDF-oj, la identigilo en Vikidatumoj"),
                       ("names", "La formoj de la nomoj: {}, ĉiu kun sia fonto"), ("offices", "La oficoj: {}, kiu tenis kion, de kiam ĝis kiam"),
                       ("relations", "La rilatoj de persono al persono: {}, datitaj kaj kun sia fonto"), ("works", "La verkoj de la personoj: {}")):
        t = table(name)
        if t is None: continue
        n = sum(1 for _ in t); row(name, text.format(num(n)))
        if name == "people" and n != len(stems): no.append(f"people.csv has {n} people, the PDFs {len(stems)}")
    # the card and the gists' volume
    for path, src, text in ((f"bingo-karto-v{a.card}.pdf", f"bingo-card/bingo-karto-v{a.card}.pdf",
                             f"La bingo-karto de la eminentaj esperantistoj, versio {a.card}: la portretoj kun iliaj signoj, la nombroj, la nomaro de la Lingva Komitato 1905–1948 kaj la kreditoj ({{}} paĝoj)."),
                            (f"prosopografio-v{v}-skizaj-biografioj.pdf", f"prosopografio-pdf/prosopografio-v{v}-skizaj-biografioj.pdf",
                             f"La skizaj biografioj de la {len(stems)} pioniraj esperantistoj, en unu libro ({{}} paĝoj).")):
        p = os.path.join(G, src)
        if os.path.exists(p): rows.append((pre + path, f"{REL}/{src}", text.format(pages(p))))
        else: no.append(f"no {src}")
    # the biographies
    for s, p in zip(stems, bios):
        title = None
        for tag in a.tag:
            gv = os.path.join(G, "smelt", s, f"S4-GIST-VIEW-{tag}.md")
            m = os.path.exists(gv) and re.search(r"(?m)^# (?:La skiza biografio de )?(.+)$", open(gv, encoding="utf-8").read())
            title = m.group(1).strip() if m else title
        if not title: no.append(f"no title for {s} (its gist view under {', '.join(a.tag)})"); continue
        n = os.path.basename(p); rows.append((f"{pre}biografioj/{n}", f"{REL}/prosopografio-pdf/{n}", f"La plena biografio de {title}, kun ĝiaj referencoj."))
    with ThreadPoolExecutor(6) as ex:
        for p, rc, us in ex.map(shadow, bios + sorted(glob.glob(os.path.join(pdf, f"prosopografio-v{v}-skizaj*.pdf"))) + glob.glob(os.path.join(G, "bingo-card", f"bingo-karto-v{a.card}.pdf"))):
            if rc: no.append(f"pdfinfo failed: {os.path.basename(p)}")
            if us: no.append(f"A SHADOW LIBRARY'S LINK: {os.path.basename(p)}: {' '.join(us)}")
    print(f"release {v}: {len(stems)} biographies, {len(rows)} rows")
    if not a.write:
        for r in rows: print("  " + "\t".join(r))
    if no:
        print(f"REFUSED, {len(no)}:"); [print("  - " + x) for x in no]; sys.exit(1)
    if not a.write: return
    for p in big:
        with zipfile.ZipFile(p + ".zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f: f.write(p, os.path.basename(p))
        print(f"  {os.path.basename(p)}.zip: {os.path.getsize(p + '.zip') / 2 ** 20:.1f} MB")
    lines = open(TSV, encoding="utf-8").read().split("\n")
    old = {f[0]: f for f in (l.split("\t") for l in lines) if f[0].startswith(pre)}
    new = ["\t".join(r) + "\t" + "\t".join((old[r[0]] + ["", ""])[3:5] if r[0] in old else ["", ""]) for r in rows]
    gone = [k for k in old if k not in {r[0] for r in rows}]
    if gone: print(f"  rows of {v} kept though no file of this run is theirs: {', '.join(gone)}")
    out, done = [], False
    names = {r[0] for r in rows}
    first = next((i for i, l in enumerate(lines) if l.split("\t")[0] in names), None)
    for i, l in enumerate(lines):
        if i == first: out += new; done = True
        if l.split("\t")[0] not in names: out.append(l)
    if not done:   # after the last row of the prosopography's versions
        k = max(i for i, l in enumerate(out) if re.match(r"prosopografio/\d", l)); out[k + 1:k + 1] = new
    open(TSV, "w", encoding="utf-8").write("\n".join(out))
    print(f"  DOWNLOADS.tsv: {len(rows)} rows of {v} written; then tools/prosopografio-elsxutoj.py {v} --date …, and genizo-dl-push.py --dry")


if __name__ == "__main__":
    main()
