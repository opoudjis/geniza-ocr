#!/usr/bin/env python3
r"""works-indexes.py — the works found in printed bibliographies and indexes, judged, made ready for the biographies' bibliography.

    python3 tools/works-indexes.py [--write]          dry without --write

FROM dowse/biblio-indexes/VERDICTS-*.tsv (one work a row, each judged by a reader: «lia» his, «ne lia», «dubinda», «poste») the
rows «lia» go INTO profiles/WORKS-INDEXES.tsv, written whole at each run: tools/biblio-trial.py load_works() reads it beside the
library catalogues' TRIAGE.tsv, prints each work by its own full citation, and leaves out one a catalogue already gives.
A row whose key says «laŭ la fontoj: TITLE» is a work our sources mention: a join («kunigo», status «ezri») is appended to
profiles/WORKS-JOINS.tsv, once. A row keyed to a library record is held already and adds nothing. Nothing doubtful is taken.
The lasting key «zz-indekso:…» sorts after every library id, so no earlier join changes. Ezri, 2026-12-24."""
import csv, glob, hashlib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
OUT, JOINS = (os.path.join(G, "profiles", f) for f in ("WORKS-INDEXES.tsv", "WORKS-JOINS.tsv"))
COLS = ["stem", "year", "title", "heading", "servers", "ids", "where", "cito"]
# the index as biblio-trial.py's SERVER knows it, by how the verdicts name it
INDEX = (("Royal Society", "rs-csp"), ("International Catalogue", "icsl"), ("Dietrich", "dietrich"), ("Polybiblion", "polybiblion"),
         ("Readers' Guide", "rgpl"), ("Poole", "poole"))
CITE = re.compile(r"^(?P<au>.+?)\. (?P<y>\[?(?:\d{4}[^.\]]*|sen jaro)\]?)\. (?:«(?P<t>.+?)»|\*(?P<b>[^*]+)\*)(?P<rest>[.,].*)$")


def rd(p):
    return list(csv.DictReader([l for l in open(p, encoding="utf-8").read().split("\n") if l and not l.startswith("#")], delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    unknown = [a for a in sys.argv[1:] if a != "--write"]
    if unknown: sys.exit(__doc__)
    rows, joins, held, bad = [], [], 0, []
    old = {(r["stem"], r["e_title"], r["k_key"]) for r in rd(JOINS)}
    for p in sorted(glob.glob(os.path.join(G, "dowse", "biblio-indexes", "VERDICTS-*.tsv"))):
        day = re.search(r"\d{4}-\d\d-\d\d", os.path.basename(p)).group()
        for r in rd(p):
            if r["verdikto"] != "lia": continue
            key = r["ŝlosilo"].strip()
            if key and not key.startswith("laŭ la fontoj:"): held += 1; continue
            m = CITE.match(r["citaĵo"].strip()); sv = [s for w, s in INDEX if w in r["indekso kaj paĝo"]]
            if not m or not sv: bad.append(r["citaĵo"][:120]); continue
            i = "zz-indekso:" + hashlib.sha1(f"{r['stem']}|{r['citaĵo']}".encode()).hexdigest()[:12]
            y = m["y"].strip("[]"); y = "" if y == "sen jaro" else y
            rows.append(dict(zip(COLS, (r["stem"], y, m["t"] or m["b"], m["au"], ",".join(sv), i, r["indekso kaj paĝo"], r["citaĵo"].strip()))))
            if key:
                e = key.split(":", 1)[1].strip()
                if (r["stem"], e, i) not in old:
                    joins.append([r["stem"], "kunigo", "", e, i, m["t"] or m["b"], y, "certa", "Ezri: " + (r["kialo"] or "laŭ la verdikto"), "ezri-indeksoj", day, "ezri"])
    print(f"{len(rows)} works of {len({r['stem'] for r in rows})} people from the printed indexes; {held} held already in a library catalogue; "
          f"{len(joins)} new joins to entries our sources mention; {len(bad)} citations not understood")
    for b in bad: print("  ??", b)
    if "--write" not in sys.argv: print("DRY: nothing written"); return
    if bad: sys.exit("nothing written: mend the citations first")
    cl = lambda x: str(x).replace("\t", " ").replace("\n", " ")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("# WORKS-INDEXES: works from printed bibliographies and indexes, judged «lia» (tools/works-indexes.py; written whole at each run)\n" + "\t".join(COLS) + "\n")
        for r in rows: fh.write("\t".join(cl(r[c]) for c in COLS) + "\n")
    with open(JOINS, "a", encoding="utf-8") as fh:
        for j in joins: fh.write("\t".join(cl(x) for x in j) + "\n")
    print("written: profiles/WORKS-INDEXES.tsv" + (" and the joins in WORKS-JOINS.tsv" if joins else ""))


if __name__ == "__main__": main()
