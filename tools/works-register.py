#!/usr/bin/env python3
r"""works-register.py — seed and extend the works register from the facts files' bibliography lines.

The Fable review's finding 6 (geniza/dowse/fable-review-2026-10-12/RETURN.md), the editor 2026-10-12. One work cited by five different label forms across sources cannot be matched
mechanically; a register of works (key, author, year, title, aliases) lets the build match derived-source labels to one
work, and lets the check say «the register has this work's year» where a label writes «s.d.».

    python3 tools/works-register.py            # list what would be added; writes nothing
    python3 tools/works-register.py --write    # append the new works to geniza/profiles/WORKS-REGISTER.tsv

Reads every «(bibliografio)» line in geniza/profiles/by-source/*.md: the NAME is the author, the date field the year, the
first title in *…* or «…» in the fact the title; an author-year key in the anchor («Couturat, Louis (1909c)») becomes an
alias («Couturat 1909c»). Write-set: WORKS-REGISTER.tsv only, created if missing, otherwise APPEND-ONLY: a key already
there is never touched, so hand corrections (status «confirmed», merged aliases) survive every rerun.

THE WORKS ABOUT A PERSON (2026-12-09; the editor): four
more columns, about (the register heads the work is about, «; »-separated), seen («vidimus»: La Genizo holds and has read its
text; «non vidimus»: known only from a citation or a catalogue), held_at (the archive or library, for a manuscript or a piece
never printed), recorded_in (the file and line, or the catalogue and its record, where the work was found); and kind
(added the same morning; the editor, of CDELI's boxes of a person's papers): «literaturo», a work about the person, for «Literaturo pri ‹nomo›»; «fonto», a holding of his papers,
letters or pictures in an archive, for «Kie troviĝas la fontoj»; «memoro», a work that carries his memory or posthumous
influence without being about him (a novel with him as its hero), for the biography's existing section «La memoro», never a section of its own (the editor 10:0x; earlier,
of Bronŝtejn's novel on Aleksandr Postnikov).

    python3 tools/works-register.py --widen                      (once: the four columns added to every row; nothing else changed)
    python3 tools/works-register.py --widen-kind                 (once: the column kind, «literaturo» where a row is about a person)
    python3 tools/works-register.py add --about HEAD --author A --year Y --title T --seen vidimus|non\ vidimus
                                        [--held-at PLACE] --recorded-in WHERE [--key K]      (one row, append-only)
    python3 tools/works-register.py about HEAD                   (the rows about HEAD, as «Literaturo pri ‹nomo›» will list them)
    python3 tools/works-register.py seen KEY ITEM NOTE        (a work we hold: vidimus, the item and its siglum from SIGLA.tsv)
    python3 tools/works-register.py eowiki [--write]             (the 0.2 people's eo.wikipedia articles, from the local dump: the
                                        article itself, vidimus, and its «Literaturo», «Bibliografio», «Fontoj», «Pri li» lists,
                                        non vidimus until a row's work is found in the item table)
Write-set: WORKS-REGISTER.tsv only (append-only after --widen).
"""
import collections, csv, glob, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
REG = os.path.join(G, "profiles", "WORKS-REGISTER.tsv")
COLS = ["key", "author", "year", "title", "aliases", "seeded_from", "status", "about", "seen", "held_at", "recorded_in", "kind"]
HEAD = ("# WORKS REGISTER (the Fable review's finding 6; approved by the editor, "
        "2026-10-12). Seeded by tools/works-register.py from the «(bibliografio)» lines, append-only; status «proposed» until "
        "checked, «confirmed» after. aliases: other forms of citation, «; »-separated.\n")


def slug(s, n=4):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return "-".join(re.findall(r"[a-z0-9]+", s)[:n])


def seed():
    out = {}
    for f in sorted(glob.glob(os.path.join(G, "profiles", "by-source", "*.md"))):
        for n, l in enumerate(open(f, encoding="utf-8"), 1):
            if not l.startswith("- $$$") or "(bibliografio)" not in l: continue
            m = re.match(r"- \$\$\$ (.+?) \$\$\$(?: \(([^)]*)\))? \*\*(.+?)\*\* · (.*)", l)
            if not m: continue
            name, qual, date, rest = m.groups()
            # the year from the date field, else from the fact and anchor only: never from the locator («manders-1950»)
            y = re.search(r"\b(1[5-9]\d\d|20[0-3]\d)\b", date) or re.search(r"\b(1[5-9]\d\d|20[0-3]\d)\b", " · ".join(rest.split(" · ")[:2]))
            fact = rest.split(" · ")[0].replace("(bibliografio)", "").strip()
            # the first title in the fact, italic or in «…»: an article's «title» comes before its journal's *name*
            ts = [m for m in (re.search(r"\*([^*]{3,}?)\*", fact), re.search(r"«([^»]{3,}?)»", fact)) if m]
            t = min(ts, key=lambda m: m.start()) if ts else None
            if not (y and t): continue
            author = f"{name.title()}" + (f" ({qual})" if qual else "")
            title = t.group(1).strip()
            a = re.search(r"([A-ZÀ-Ž][\w'’-]+), [^()·]*\((\d{4}[a-z]?)\)", rest)
            # the key carries the source's own letter («1909c»), so two works of one author and year stay two
            yk = a.group(2) if a and a.group(2)[:4] == y.group(1) else y.group(1)
            key = f"{slug(name, 2)}-{yk}-{slug(title)}"
            alias = f"{a.group(1)} {a.group(2)}" if a else ""
            if key not in out:
                out[key] = {"key": key, "author": author, "year": y.group(1), "title": title, "aliases": alias,
                            "seeded_from": f"{os.path.basename(f)}:{n}", "status": "proposed"}
    return out


def rows():
    return [r for r in csv.DictReader((l for l in open(REG, encoding="utf-8") if not l.startswith("#")), delimiter="\t")]


def append(new):
    have = {r["key"] for r in rows()}
    new = [r for r in new if r["key"] not in have]
    with open(REG, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, delimiter="\t", lineterminator="\n", restval="")
        w.writerows(new)
    return len(new)


def widen_kind():
    L = open(REG, encoding="utf-8").read().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith("key\t"))
    assert L[i] == "\t".join(COLS[:11]), "the header is not the eleven-column one"
    L[i] = "\t".join(COLS); n = 0
    for k in range(i + 1, len(L)):
        if L[k] and not L[k].startswith("#"):
            f = L[k].split("\t"); assert len(f) == 11, (k, len(f))
            f.append("literaturo" if f[7] else ""); L[k] = "\t".join(f); n += 1
    L.insert(i, "# kind added 2026-12-09 (the editor): "
                "«literaturo» for «Literaturo pri ‹nomo›», «fonto» (an archive's holding of the person's papers) for «Kie troviĝas la fontoj».")
    open(REG, "w", encoding="utf-8").write("\n".join(L)); print("kind added:", n, "rows")


def widen():
    L = open(REG, encoding="utf-8").read().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith("key\t"))
    assert L[i] == "\t".join(COLS[:7]), "the header is not the seven-column one: widened already?"
    L[i] = "\t".join(COLS)
    for k in range(i + 1, len(L)):
        if L[k] and not L[k].startswith("#"):
            assert L[k].count("\t") == 6, (k, L[k][:80]); L[k] += "\t" * 4
    L.insert(i, "# Widened 2026-12-09 (Ezri; the editor): about, seen («vidimus» / "
                "«non vidimus»), held_at, recorded_in, for the works about a person (the smelt's «Literaturo pri ‹nomo›»).")
    open(REG, "w", encoding="utf-8").write("\n".join(L)); print("widened:", sum(1 for l in L[i + 2:] if l and not l.startswith("#")), "rows")


EOWIKI = os.path.join(G, "sources", "web-2026-10-14-scope-register", "eowiki-20261001-pages-articles.xml.bz2")
LIT_HEAD = re.compile(r"^==+\s*(Literaturo|Bibliografio|Fontoj|Pri (?:li|ŝi)|Plia legado|Kromaj legaĵoj|Literaturo pri [^=]+)\s*==+\s*$", re.I)


def wiki_plain(x):
    x = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", x)
    x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)
    x = re.sub(r"\[https?://\S+\s+([^\]]*)\]", r"\1", x)
    x = re.sub(r"\{\{[^{}]*\}\}", "", x)
    return re.sub(r"\s+", " ", x).strip(" *#:;")


def eowiki(write):
    import bz2, html
    want = {}
    for r in csv.DictReader(open(os.path.join(G, "prosopografio-eldono", "0.2", "people.csv"), encoding="utf-8")):
        m = re.search(r"eo\.wikipedia «([^»]+)»", r.get("wikidata_source", ""))
        if m: want[m.group(1)] = r["person"]
    print(f"0.2 people with an eo.wikipedia article: {len(want)}")
    found, new = set(), []
    title, buf, inpage = None, [], False
    with bz2.open(EOWIKI, "rt", encoding="utf-8") as fh:
        for line in fh:
            if "<title>" in line:
                title = html.unescape(re.sub(r".*<title>(.*)</title>.*", r"\1", line.strip())); continue
            if title in want and "<text" in line: inpage, buf = True, [line.split(">", 1)[1]]
            elif inpage: buf.append(line)
            if inpage and "</text>" in line:
                inpage = False; found.add(title)
                text = html.unescape("".join(buf).split("</text>")[0]); head = want[title]
                new.append({"key": f"eowiki-{slug(title, 5)}", "author": "Vikipedio en Esperanto", "year": "2026",
                            "title": title, "aliases": "", "seeded_from": "", "status": "proposed", "about": head,
                            "seen": "vidimus", "held_at": "", "recorded_in": f"eowiki-20261001-pages-articles.xml.bz2 «{title}»"})
                sec = None
                for l in text.split("\n"):
                    h = re.match(r"^==+\s*(.*?)\s*==+\s*$", l)
                    if h: sec = h.group(1) if LIT_HEAD.match(l) else None; continue
                    if sec and l.lstrip().startswith(("*", "#")):
                        e = wiki_plain(l)
                        if len(e) < 12: continue
                        y = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", e)
                        t = re.search(r"''+([^']{3,}?)''+", l)
                        tt = wiki_plain(t.group(1)) if t else e[:120]
                        au = wiki_plain(l.split("''")[0]).rstrip(" ,:.") if t else ""
                        if len(re.findall(r"[^\W\d_]{3,}", tt)) < 2: continue   # a year or a stripped template, no title
                        new.append({"key": f"eowiki-{slug(title, 3)}-{slug(au, 1) or 'x'}-{y.group(1) if y else 'sd'}-{slug(tt, 4)}",
                                    "author": au, "year": y.group(1) if y else "", "title": tt, "aliases": "",
                                    "seeded_from": "", "status": "proposed", "about": head, "seen": "non vidimus",
                                    "held_at": "", "recorded_in": f"eowiki-20261001-pages-articles.xml.bz2 «{title}», «{sec}»: {e[:300]}"})
                if len(found) == len(want): break
    print(f"articles found {len(found)}; rows: {len(new)} ({sum(r['seen'] == 'non vidimus' for r in new)} from literature lists)")
    for r in new[:400]:
        if r["seen"] == "non vidimus": print(f"  {r['about']}: {r['author'][:30]} | {r['year']} | {r['title'][:70]}")
    if write: print("appended", append(new))


def people02():
    """[(head, full name, surname)] of release 0.2"""
    out = []
    for r in csv.DictReader(open(os.path.join(G, "prosopografio-eldono", "0.2", "people.csv"), encoding="utf-8")):
        base = re.sub(r"\s*\(.*", "", r["person"])
        ws = [w for w in re.split(r"\s+", base) if w.lower() not in ("de", "da", "von", "van", "der", "la", "le", "du", "d'her")]
        out.append((r["person"], r["full_name"], ws[-1] if ws else base))
    return out


def fold(x):
    return unicodedata.normalize("NFD", x).encode("ascii", "ignore").decode().lower()


def superkatalogo(write):
    """Buček's Superkatalogo (sources/born-digital-text/bucek-superkatalogo-1..3): an entry «YEAR: Author: Title / by … - Place:
    Publisher, year. - pages» whose TITLE (before « / ») names a 0.2 person by surname and whose author is not that person: a book
    about him, non vidimus (the catalogue is read; the book is not). A surname of five letters or fewer must come with the
    person's forename too. Proposed: a reader or the editor sorts a book about him from one that only names him."""
    new = []
    ps = people02()
    for vol in sorted(glob.glob(os.path.join(G, "sources", "born-digital-text", "bucek-superkatalogo-*.txt"))):
        for n, l in enumerate(open(vol, encoding="utf-8"), 1):
            m = re.match(r"^(\d{4}): ([^:]+): (.+?)(?: / (.*?))?(?: - |$)", l.strip())
            if not m: continue
            year, author, title = m.group(1), m.group(2), m.group(3)
            ft, fa = fold(title), fold(author)
            for head, full, sur in ps:
                k = fold(sur)
                if len(k) < 3 or not re.search(rf"\b{re.escape(k)}\b", ft) or re.search(rf"\b{re.escape(k)}\b", fa): continue
                fn = fold(full.split()[0]) if full else ""
                if len(k) <= 5 and not (fn and re.search(rf"\b{re.escape(fn)}\b", ft)): continue
                new.append({"key": f"superkat-{slug(author, 1)}-{year}-{slug(title, 4)}", "author": author.strip(), "year": year,
                            "title": title.strip(), "aliases": "", "seeded_from": "", "status": "proposed", "about": head,
                            "seen": "non vidimus", "held_at": "",
                            "recorded_in": f"{os.path.basename(vol)}:{n}: {l.strip()[:300]}"})
    by = collections.Counter(r["about"] for r in new)
    print(f"Superkatalogo: {len(new)} entries naming a 0.2 person in the title; by person: {by.most_common()}")
    for r in new[:300]: print(f"  {r['about']}: {r['year']} {r['author'][:30]} | {r['title'][:100]}")
    if write: print("appended", append(new))


def siglum_of(item):
    """the SIGLA row whose match pattern takes this item, as «siglum (label)», or ''; tried also on a web download's file name
    without its folder («web-…/houle-courcelles-2020-….txt») and with underscores as hyphens (2026-12-09 17:4x)"""
    tries = list(dict.fromkeys([item, os.path.basename(item), item.replace("_", "-"), os.path.basename(item).replace("_", "-")]))
    for t in tries:
        sg = _siglum_of(t)
        if sg: return sg
    return ""


def _siglum_of(item):
    for r in csv.reader((l for l in open(os.path.join(G, "profiles", "SIGLA.tsv"), encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        if len(r) < 3 or r[0] == "siglum": continue
        try:
            if re.search(r[1], item, re.I): return f"{r[0]} ({r[2]})" if r[2] and r[2] != r[0] else r[0]   # any case (2026-12-09: «kunzli-2009-edgar-von-Wahl…» missed)
        except re.error: continue
    return ""


def seen(key, item, note):
    """seen KEY ITEM NOTE: a work La Genizo holds: seen «vidimus», held_at gains «tenata: ITEM» and its siglum from SIGLA.tsv
    (or «siglo: ankoraŭ neniu»), recorded_in gains NOTE (the editor 2026-12-09 13:2x-13:4x, of works on the found list we hold)."""
    L = open(REG, encoding="utf-8").read().split("\n")
    hit = [i for i, l in enumerate(L) if l.split("\t")[0] == key]
    if len(hit) != 1: sys.exit(f"refusing: {len(hit)} rows keyed {key}")
    if re.search(r"[\t\n]", item + note): sys.exit("refusing: a tab or a line break in the item or the note")   # (2026-12-09: a two-line item split a row)
    c = L[hit[0]].split("\t")
    while len(c) < len(COLS): c.append("")
    sg = siglum_of(item)
    c[COLS.index("seen")] = "vidimus"
    held = f"tenata: {item}; siglo: {sg or 'ankoraŭ neniu'}"
    c[COLS.index("held_at")] = (c[COLS.index("held_at")] + "; " if c[COLS.index("held_at")] else "") + held
    c[COLS.index("recorded_in")] += f"; {note}"
    L[hit[0]] = "\t".join(c)
    open(REG, "w", encoding="utf-8").write("\n".join(L))
    print(f"{key}: vidimus; {held}")


def main():
    if "--widen-kind" in sys.argv: return widen_kind()
    if "--widen" in sys.argv: return widen()
    if sys.argv[1:2] == ["superkatalogo"]: return superkatalogo("--write" in sys.argv)
    if sys.argv[1:2] == ["about"]:
        hd = sys.argv[2]
        mine = [r for r in rows() if hd in [x.strip() for x in (r.get("about") or "").split(";")]]
        for kind, title in (("literaturo", "Literaturo pri"), ("fonto", "Kie troviĝas la fontoj (arkivoj)"), ("memoro", "for the biography's own section «La memoro» (no section of its own)")):
          sel = [r for r in mine if (r.get("kind") or "literaturo") == kind]
          if sel: print(f"## {title} {hd if kind == 'literaturo' else ''}".rstrip())
          for r in sel:
                print(f"{(r['author'] + ', ') if r['author'] else ''}*{r['title']}* ({r['year'] or 's.d.'}){', ' + r['held_at'] if r.get('held_at') else ''}"
                      f"{' — non vidimus' if r.get('seen') == 'non vidimus' else ''}  [{r['recorded_in']}]")
        return
    if sys.argv[1:2] == ["eowiki"]: return eowiki("--write" in sys.argv)
    if sys.argv[1:2] == ["seen"]: return seen(sys.argv[2], sys.argv[3], " ".join(sys.argv[4:]))
    if sys.argv[1:2] == ["add"]:
        import argparse
        ap = argparse.ArgumentParser(); ap.add_argument("cmd")
        for k in ("--about", "--author", "--year", "--title", "--seen", "--recorded-in"): ap.add_argument(k, required=True)
        ap.add_argument("--held-at", default=""); ap.add_argument("--key", default=""); ap.add_argument("--kind", default="literaturo", choices=["literaturo", "fonto", "memoro", "verko"])
        a = ap.parse_args()
        assert a.seen in ("vidimus", "non vidimus"), a.seen
        key = a.key or f"{slug(a.author, 2)}-{a.year or 'sd'}-{slug(a.title)}"
        n = append([{"key": key, "author": a.author, "year": a.year, "title": a.title, "aliases": "", "seeded_from": "",
                     "status": "proposed", "about": a.about, "seen": a.seen, "held_at": a.held_at, "recorded_in": a.recorded_in, "kind": a.kind}])
        print("appended" if n else "already there:", key); return
    found = seed()
    have = set()
    if os.path.exists(REG):
        have = {r["key"] for r in csv.DictReader((l for l in open(REG, encoding="utf-8") if not l.startswith("#")), delimiter="\t")}
    new = [r for k, r in found.items() if k not in have]
    print(f"bibliography lines give {len(found)} works; {len(have)} already in the register; {len(new)} new")
    for r in new[:200]: print(f"  {r['key']}\t{r['author']}\t{r['year']}\t{r['title'][:60]}\t{r['aliases']}")
    if "--write" not in sys.argv or not new: return
    exists = os.path.exists(REG)
    with open(REG, "a", encoding="utf-8", newline="") as fh:     # append-only: existing rows are never rewritten
        if not exists: fh.write(HEAD + "\t".join(COLS) + "\n")
        w = csv.DictWriter(fh, fieldnames=COLS, delimiter="\t", lineterminator="\n", restval="")
        w.writerows(new)
    print("appended", len(new), "rows to", os.path.relpath(REG, ROOT))


if __name__ == "__main__":
    main()
