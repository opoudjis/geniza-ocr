#!/usr/bin/env python3
"""The *Tutmonda Jarlibro Esperantista*'s changed and repeated addresses (runbook D4c; the editor 2026-11-20 18:1x, 18:2x: ruled by the editor). The yearbooks of 1904, 1906 and 1908 reprint a series of
Zamenhof's *Adresaro* (1904 series XXIV, 1906 XXVI, 1908 XXVIII), which dowse/zamenhof-adresaro reads from its Wikisource
transcription; what they add is a part «B. — ŜANĜITAJ ADRESOJ» (a reader's new address under his old number) and, in
1904, «C. — RIPETITAJ ADRESOJ» (an address printed again). This reads those parts only, for the persons already on the
roster.

    tools/jarlibro-adresoj-extract.py --hits HITS.tsv[.gz] --tag TAG [--years 1904,1906,1908] [--show YEAR] [--write]

An entry: «NUM. TOWN, region, country[, address]. — Name[, occupation].», wrapped over lines. The town is its first field
(the print's capitals made a name's case: «SCARBOROUGH» → Scarborough); the address the place as printed. The join is
tools/oficiala-jarlibro-extract.py's (an exact strong hit on the printed surname on that page, borne out by the profile:
the town, the forename or the initials), this volume's own lines bearing nothing out. Lines: {loĝado: ‹town›} with the
address, dated by the yearbook's year, the old number in the confidence note; {profesio: …} for an occupation printed.
Writes, with --write, refusing to overwrite, in dowse/tutmonda-jarlibro-esperantista/:
  facts-return-TAG-adresoj.md   (the lines, for the assembler)
  adresoj-TAG.tsv               (every entry parsed, with its verdict)
  ADRESOJ-REVIEW-TAG.md         (the counts and the held)
Without --write it prints the counts. Ezri, 2026-11-20."""
import argparse, collections, csv, gzip, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(spec); _sv = sys.argv; sys.argv = ["x"]
try: spec.loader.exec_module(OJ)
finally: sys.argv = _sv
DX = OJ.DX
D = os.path.join(G, "dowse", "tutmonda-jarlibro-esperantista")
VOLS = {1904: "ANNO_e4d_19040005", 1906: "ANNO_e4d_19060005", 1908: "ANNO_e4d_19080005"}
KEY = "tutmonda-jarlibro-esperantista-{y}-anno-0005"
csv.field_size_limit(sys.maxsize)

# the parts' headings as the OCR prints them («B. — ŜANĜITAJ ADRESOJ», «: B. — SANGITAJ ADRESOJ», «C. — RIPETITAJ ADRESOJ»)
PART = re.compile(r"\b([BC])\.\s*[—–-]+\s*([SŜ]AN[GĜ]ITAJ|RIPETITAJ)\s+ADRESOJ")
# what ends them: the names' index, or another lettered part
STOP = re.compile(r"ALFABETA\s+REGISTRO|\b[D-Z]\.\s*[—–-]+\s*[A-ZĈĜŜ]{5,}")
# (an entry's number is followed by its town in capitals, «S. PETERBURG» too; a wrapped address's house number, «1515, Taylor
# str.», «248, av. Brugman», is not an entry: the first look, 2026-11-20 18:4x)
NUMH = re.compile(r"^\W{0,3}(\d{3,5}|\?)\s?[.,”'’]{1,3}\s*\.?\s*(?=(?:[A-Z]\.\s?)?[A-ZÀ-ŽĈĜĤĴŜŬ]{2})")
# the facing page's margin read into the column («Josef Miletz. »slas 40 centimojn», «… ostas 40 centimojn»)
MARGIN = re.compile(r"[»'.,\s]*\w{0,3}(?:k?ostas|slas) 40 centimojn\.?")
DASH = re.compile(r"\s*(?:-—|—-|[—–]+)\s*")
SKIP = re.compile(r"TUTMONDA\s+JARLIBRO|^\W*[SŜ]an[gĝ]o de adreso|^\W*Ripeto de adreso|^=== page")
NOTE = {"B": "ŝanĝo de adreso de la n-ro {n} de la Adresaro", "C": "ripeto de adreso, la n-ro {n} de la Adresaro"}

def load_hits(path, items):
    """oficiala-jarlibro-extract.py's load_one, these items only, a gzipped table read as it is."""
    h = collections.defaultdict(lambda: collections.defaultdict(dict))
    keys = tuple(f"\t{i}\t" for i in items)
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        rows = csv.reader((l for l in fh if l.startswith("person\titem\t") or any(k in l[:300] for k in keys)), delimiter="\t", quoting=csv.QUOTE_NONE)
        hd = next(rows); ix = {k: i for i, k in enumerate(hd)}
        for r in rows:
            if len(r) < len(hd) or r[ix["tier"]] not in ("exact", "near", "confusion") or not r[ix["page"]].isdigit(): continue
            d = h[(r[ix["item"]], int(r[ix["page"]]))][DX.norm(r[ix["as_read"]])]
            if d.get(r[ix["person"]]) != "exact": d[r[ix["person"]]] = r[ix["tier"]]
    return h

def entries(item):
    """[{part, num, pdf, line, text}]: the B and C parts' entries, their wrapped lines joined."""
    pages = DX.page_lines(item)
    out, part, p0, cur = [], None, None, None
    for p in sorted(pages):
        for n, l in pages[p]:
            s = re.sub(r"\s+", " ", l).strip()
            m = PART.search(s)
            if m: part, p0, cur = m.group(1), p0 or p, None; continue
            if part is None: continue
            if STOP.search(s) or p > p0 + 1: return out
            if not s or SKIP.search(s): continue
            mn = NUMH.match(s)
            if mn:
                cur = {"part": part, "num": mn.group(1), "pdf": p, "line": n, "text": s[mn.end():]}; out.append(cur); continue
            if cur is None or not re.search(r"[A-Za-zÀ-ž]{2}", s): continue
            cur["text"] = (cur["text"][:-1] + s) if cur["text"].endswith("-") and s[:1].islower() else (cur["text"] + " " + s)
    return out

def title(t):
    """A town printed in capitals in a name's case, hyphened parts too; a short word or an initial kept («S. PETERBURG»)."""
    if not t.isupper(): return t
    return "-".join(" ".join(w if len(w) <= 2 and w.endswith(".") else w.capitalize() for w in part.split(" ")) for part in t.split("-"))

def parse(e):
    """(town, address, name, rest) of an entry, or None where no dash parts the place from the person."""
    parts = [x.strip(" .;|") for x in DASH.split(MARGIN.sub("", e["text"])) if x.strip(" .;|")]
    if len(parts) < 2: return None
    place, person = ", ".join(parts[:-1]), parts[-1]
    town = place.split(",")[0].strip(" .")
    town = re.sub(r"\s+(?:apud|pres|par|près)\s+.*$", "", town)
    shown_town = title(town)
    addr = place.replace(town, shown_town, 1)
    name, rest = DX.split_name(re.sub(r"[{}·]", "", person))
    name = OJ.ETITLE.sub("", name.strip(" »«\"“'")).strip()
    name = re.sub(r"(?<!\S)[^\w\s]+(?!\S)", " ", re.sub(r"\s+", " ", name)).strip(" .,;")
    return shown_town, addr, name, [r for r in rest if r.strip(" .")]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years", default=",".join(map(str, VOLS))); ap.add_argument("--show", type=int)
    a = ap.parse_args()
    if a.show:
        for e in entries(VOLS[a.show]):
            print(f"{e['part']} {e['num']} PDF {e['pdf']} l. {e['line']}: {parse(e)}  «{e['text'][:110]}»")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    years = [int(y) for y in a.years.split(",")]
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-adresoj.md"), ("tsv", f"adresoj-{a.tag}.tsv"), ("rev", f"ADRESOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = load_hits(a.hits, [VOLS[y] for y in years])
    rows, lines, cnt = [], [], collections.Counter()
    for y in years:
        item, key = VOLS[y], KEY.format(y=y)
        DX.SELF_KEY = key   # this volume's own tool lines bear nothing out
        es = entries(item)
        cnt[f"{y} entries"] = len(es)
        for e in es:
            pr = parse(e)
            if not pr: cnt["held: sen streko"] += 1; rows.append([y, e["part"], e["num"], e["pdf"], e["line"], "", "", "", "", "", "held: sen streko"]); continue
            town, addr, name, rest = pr
            # (two entries run together, the second's number lost: a town in capitals again inside the place, not after
            # «apud», «pres», «par», «bei» (the first look: Lewiston, Maine, swallowing «ST-PETERBURG … de Maynov»)
            after = addr.split(",", 1)[1] if "," in addr else ""
            if re.search(r"(?<!apud )(?<!pres )(?<!par )(?<!bei )(?<!près )\b[A-ZĈĜĤĴŜŬ]{2}[A-ZĈĜĤĴŜŬ\-]{3,}\b", after):
                cnt["held: du eniroj kunfanditaj"] += 1; rows.append([y, e["part"], e["num"], e["pdf"], e["line"], town, addr, name, " | ".join(rest), "", "held: du eniroj kunfanditaj"]); continue
            if len(name.split()) > 6 or not re.search(r"[A-Za-zÀ-ž]{3}", name): label, verdict, how, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how, cands = OJ.join(hits, item, e["pdf"], name, town)
            cnt[verdict] += 1
            rows.append([y, e["part"], e["num"], e["pdf"], e["line"], town, addr, name, " | ".join(rest), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{key}, PDF {e['pdf']}, l. {e['line']}"
            anc = " ".join(f"{e['num']}. {e['text']}".split()[:12])
            note = NOTE[e["part"]].format(n=e["num"])
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦la jaro de la jarlibro⟧; ⟦{note}⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
            shown = DX.clean_name(name) or name
            lines.append(f"- $$$ {hp} **{y}** · {{loĝado: {town}}} · {shown} loĝas ĉe {addr} ({town}). · {anc} · {loc} · [?] · {conf}")
            for o in [r.strip(" .;:") for r in rest if OJ.occupation(r)]:
                lines.append(f"- $$$ {hp} **{y}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "part", "number", "pdf", "line", "town", "address", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-adresoj.md\n\n`[Written by tools/jarlibro-adresoj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the Tutmonda Jarlibro's changed and repeated addresses, {', '.join(map(str, years))}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[10].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Tutmonda Jarlibro's changed and repeated addresses, read by tool ({a.tag})\n\n`[GENERATED by tools/jarlibro-adresoj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]} {r[1]}, n-ro {r[2]}, PDF {r[3]}, l. {r[4]} · {r[5] or '?'} · «{r[7]}» · {r[9]} · {r[10]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
