#!/usr/bin/env python3
"""A release's download list on the prosopography page, from published/genizo/DOWNLOADS.tsv (the publishing runbook, step 8.2,
«Not built yet: step 2's download list on the page»; Miles, 2026-12-08, the editor).

    python3 tools/prosopografio-elsxutoj.py VERSION --date YYYY-MM-DD [--dry-run]

Fills the block between «<!-- ELSXUTOJ VERSION: … -->» and «<!-- /ELSXUTOJ VERSION -->» of published/genizo/pages/prosopografio.md
(refused without the marks: put them by hand where the version's list goes, the newest first). The list, from the rows of
DOWNLOADS.tsv whose path is under prosopografio/VERSION/:
  the version's line, «Versio V (date): *the title*, la biografioj de N pioniraj esperantistoj de la bingo-karto:»;
  the gists' book (…-skizaj-biografioj.pdf); the bingo card (bingo-karto-v*.pdf, its pages from the row's «(N paĝoj)»);
  the full biographies (biografioj/…-biografio-<stem>.pdf), each named as its row's description names it («La plena
  biografio de NAME, kun ĝiaj referencoj.»), in the order of the surname (the stem without «de-»; SURNAME below);
  the machine tables (facts, groups, episodes, sources .csv, and any other .csv by its file name); the notes (NOTOJ.md);
  the version's directory. Sizes from each row's source file in the repo (the file uploaded is a copy of it), in the
  Esperanto form: «1,8 MB», «20 MB», «12 KB». A row of another kind is reported, not listed.
WRITE-SET: published/genizo/pages/prosopografio.md, between the version's marks only. --dry-run prints the block and writes nothing.
"""
import csv, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GZ = os.path.join(ROOT, "published", "genizo")
PAGE = os.path.join(GZ, "pages", "prosopografio.md")
TSV = os.path.join(GZ, "DOWNLOADS.tsv")
TITLE = "Prosopografio (personmenciaro) de pioniraj esperantistoj, de la projekto La Genizo de Esperanto"   # the editor, 2026-11-11
SURNAME = {"anselmo-morin": "morin", "georgi-atanasov": "atanasov",   # a stem whose first word is not the surname
           # release 0.3 (Miles, 2026-12-24)
           "adolf-schmidt": "schmidt-adolf", "aleksandr-a-postnikov": "postnikov-a", "charles-lambert": "lambert", "charles-lemaire": "lemaire-charles",
           "christian-schmidt": "schmidt-christian", "eduard-kuhnl": "kuhnl", "f-v-lorenz": "lorenz", "felicien-de-menil": "menil",
           "fjodor-a-postnikov": "postnikov-f", "ivan-markovic-lojko": "lojko", "lucien-blanjean": "blanjean", "ludwig-emil-meier": "meier",
           "otto-simon": "simon", "rene-lemaire": "lemaire-rene", "w-h-trompeter": "trompeter"}
TABLES = [("facts.csv", "la faktoj"), ("groups.csv", "la grupoj de faktoj"), ("episodes.csv", "la epizodoj"), ("sources.csv", "la cititaj fontoj"),
          # the registers of the publishing runbook's step 3 (Ezri's tools/prosopography-registers.py, from release 0.2; Miles, 2026-12-09)
          ("people.csv", "la personoj"), ("names.csv", "la nomoj"), ("offices.csv", "la oficoj"), ("relations.csv", "la rilatoj"), ("works.csv", "la verkoj")]


def size(path):
    n = os.path.getsize(path)
    if n >= 10 * 2 ** 20: return f"{round(n / 2 ** 20)} MB"
    if n >= 2 ** 20: return f"{n / 2 ** 20:.1f} MB".replace(".", ",")
    return f"{max(1, round(n / 2 ** 10))} KB"


def block(version, date):
    rows = [r for r in csv.DictReader((l for l in open(TSV, encoding="utf-8") if not l.startswith("#")), delimiter="\t")
            if r["path"].startswith(f"prosopografio/{version}/")]
    if not rows: sys.exit(f"refusing: no row of {os.path.relpath(TSV, ROOT)} under prosopografio/{version}/")
    src = lambda r: os.path.normpath(os.path.join(GZ, r["source"]))
    url = lambda r: f"/elsxutoj/{r['path']}"
    missing = [r["source"] for r in rows if not os.path.exists(src(r))]
    if missing: sys.exit("refusing: sources not in the repo: " + "; ".join(missing))
    gist = [r for r in rows if r["path"].endswith("-skizaj-biografioj.pdf")]
    card = [r for r in rows if re.search(r"/bingo-karto-v[\d.]+\.pdf$", r["path"])]
    bios = [r for r in rows if re.search(r"/biografioj/[^/]*-biografio-[^/]+\.pdf$", r["path"])]
    csvs = [r for r in rows if re.search(r"\.csv(\.zip)?$", r["path"])]   # a table over 20 MB is compressed (tools/release-downloads.py)
    notes = [r for r in rows if r["path"].endswith("/NOTOJ.md")]
    other = [r for r in rows if r not in gist + card + bios + csvs + notes]
    def stem(r): return re.search(r"-biografio-([^/]+)\.pdf$", r["path"]).group(1)
    def key(r):
        s = stem(r); s = SURNAME.get(s, s)
        return re.sub(r"^de-", "", s)
    def name(r):
        m = re.match(r"La plena biografio de (.*), kun ĝiaj referencoj\.$", r["description"].strip())
        if not m: sys.exit(f"refusing: no name in the description of {r['path']}: «{r['description']}»")
        return re.sub(r"\s*\([^()]*\)$", "", m.group(1))   # the link's name without a bracketed full name (as the 0.1 list had it)
    n = len(bios)
    out = [f"* Versio {version} ({date}): *{TITLE}*, la biografioj de {n} pioniraj esperantistoj de la bingo-karto:"]
    for r in gist: out.append(f"  * [la skizaj biografioj de ĉiuj {n}, en unu libro]({url(r)}) (PDF, {size(src(r))});")
    for r in card:
        v = re.search(r"bingo-karto-v([\d.]+)\.pdf$", r["path"]).group(1)
        pg = re.search(r"\((\d+) paĝoj\)", r["description"])
        what = re.search(r"versio [\d.]+: (.*?) \(\d+ paĝoj\)", r["description"])   # what the row says the card holds (Miles, 2026-12-24)
        out.append(f"  * [la bingo-karto de la eminentaj esperantistoj, versio {v}]({url(r)}): "
                   f"{what.group(1) if what else 'la portretoj kun iliaj signoj, la nombroj kaj la kreditoj'}"
                   f" (PDF, {pg.group(1) + ' paĝoj, ' if pg else ''}{size(src(r))});")
    if bios:
        out.append("  * la plenaj biografioj, kun iliaj referencoj, unu PDF por ĉiu: "
                   + ", ".join(f"[{name(r)}]({url(r)})" for r in sorted(bios, key=key)) + ";")
    if csvs:
        by = {re.sub(r"\.zip$", "", os.path.basename(r["path"])): r for r in csvs}
        packed = lambda r: "ZIP, " if r["path"].endswith(".zip") else ""
        parts = [f"[{label}]({url(by[f])}) ({packed(by[f])}{size(src(by[f]))})" for f, label in TABLES if f in by]
        parts += [f"[{f}]({url(r)}) ({packed(r)}{size(src(r))})" for f, r in sorted(by.items()) if f not in dict(TABLES)]
        out.append("  * la maŝinaj tabeloj (CSV, UTF-8): " + ", ".join(parts) + ";")
    for r in notes: out.append(f"  * [la notoj de la eldono]({url(r)}): kio estas en ĝi, la aŭtorrajto, kio ankoraŭ mankas;")
    out.append(f"  * ĉiuj dosieroj de la eldono: [elsxutoj/prosopografio/{version}/](/elsxutoj/prosopografio/{version}/).")
    for r in other: print(f"not listed (a row of no known kind): {r['path']}", file=sys.stderr)
    return "\n".join(out) + "\n"


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-") or "--date" not in a: sys.exit(__doc__)
    version, date = a[0], a[a.index("--date") + 1]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", date): sys.exit(f"refusing: --date {date} is not YYYY-MM-DD")
    b = block(version, date)
    if "--dry-run" in a: print(b, end=""); return
    page = open(PAGE, encoding="utf-8").read()
    mark = re.compile(rf"(<!-- ELSXUTOJ {re.escape(version)}:[^>]*-->\n)(.*?)(<!-- /ELSXUTOJ {re.escape(version)} -->)", re.S)
    ms = mark.findall(page)
    if len(ms) != 1: sys.exit(f"refusing: {os.path.relpath(PAGE, ROOT)} has {len(ms)} pairs of «<!-- ELSXUTOJ {version}: … -->» marks, not one")
    new = mark.sub(lambda m: m.group(1) + b + m.group(3), page)
    if new == page: print(f"{os.path.relpath(PAGE, ROOT)}: version {version}'s list unchanged"); return
    open(PAGE, "w", encoding="utf-8").write(new)
    print(f"{os.path.relpath(PAGE, ROOT)}: version {version}'s list written, {b.count(chr(10))} lines")


if __name__ == "__main__":
    main()
