#!/usr/bin/env python3
"""The two lists of the first Universala Kongreso (Boulogne-sur-Mer, 1905) read by tool, not legiloj (dowse runbook D4c; the
editor 2026-11-13 through Miles; both lists taken
out of dowse/unuopaj-tekstoj-a-1868-1906's readers, Miles 2026-11-14). Ezri, 2026-11-14.

    tools/congress-1905-extract.py --hits HITS.tsv --tag TAG [--gazetteer BUILD] [--write] [--show N]

--gazetteer BUILD (DO11, Miles 2026-12-17): the {loĝado} lines take the town from the gazetteer's build (its forms of source
K05, this list's towns under the headings in Esperanto, COUNTRY_EO), as tools/adresaro-extract.py does; without, as printed.

THE NOMARO, sources/ocr-preferred/Nomaro de la kongresanoj 1905.txt: the printed list of the congress-goers by country
(17 headings, FRANCE … SUISSE), one entry a line, town, name and address in tab-separated columns:
    «Arras.	M. Mote Jules,	26, rue Jeanne-d'Arc.»      «»	Sro Gilles.» (» = the town above)
It is the «presita listo de kongresanoj 1905, 29 p., … 713 personoj laŭ 17 landoj» that the UK-anoj index names; the
other Boulogne file (Adresaro de la kongresanoj en Boulogne-sur-Mer 1905.txt) is the alphabetical broŝuro of 348.
THE UK-ANOJ INDEX, sources/ocr-preferred/Adresaro de UK-anoj 1905.txt: a later typescript index of the same list, two
entries a line, «running number, NAME, the number in the printed list, country code»: «4 3 Achard-Milhet 408 F 4 Beau L
50 F». Its list numbers are the entries' order in the Nomaro (Authebon 1, the Nomaro's first entry), so the index is the
cross-check: an index entry found within a few places of its number in the Nomaro gives that entry its printed number and
its surname (the index puts the surname first; the Nomaro mixes «Mote Jules» and «Emile Legoffre»).

THE JOIN (D4c, as directory-extract.py and oficiala-jarlibro-extract.py): a strong exact hit on the printed surname, borne
out by the profile (the town, the initials or the forename), never by this list's own tool lines (SELF_KEY). Held: a
woman («Mme», «Mlle», «Sino», «Fino») borne out only by the town, or printed by a man's forename («Sino Henri Magnier»: a
wife under her husband's name); two persons; near forms; an ambiguous profile. An index entry with no Nomaro entry (the
pages our scan lacks) is joined on its own only by initials or forename.

Lines (dated 1905-08, ⟦la dato de la kongreso⟧):
    {kongreso: Unua Universala Kongreso de Esperanto, Bulonjo-ĉe-Maro, 1905}   attended (the kinds list: «kongreso»)
    {loĝado: TOWN}                                                         the town of the Nomaro, the street where printed
Writes, with --write, create-only, in dowse/unuopaj-tekstoj-a-1868-1906/: facts-return-TAG-congress1905.md,
congress1905-TAG.tsv, CONGRESS1905-REVIEW-TAG.md."""
import argparse, collections, csv, difflib, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse", "unuopaj-tekstoj-a-1868-1906")
spec = importlib.util.spec_from_file_location("dx", os.path.join(ROOT, "tools", "directory-extract.py"))
DX = importlib.util.module_from_spec(spec); spec.loader.exec_module(DX)
spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(spec); spec.loader.exec_module(OJ)
csv.field_size_limit(sys.maxsize)

NOM, NKEY = "Nomaro de la kongresanoj 1905", "nomaro-de-la-kongresanoj-1905"
UK, UKEY = "Adresaro de UK-anoj 1905", "adresaro-de-uk-anoj-1905"
DATE, DNOTE = "1905-08", "⟦la dato de la kongreso⟧"
KONG = "Unua Universala Kongreso de Esperanto, Bulonjo-ĉe-Maro, 1905"
COUNTRIES = ["FRANCE", "ALLEMAGNE", "AUTRICHE", "BULGARIE", "BELGIQUE", "ESPAGNE", "POLOGNE", "HOLLANDE", "PÉROU", "MEXIQUE",
             "SUÈDE", "TURQUIE", "FINLANDE", "GRANDA BRITUJO", "ITALIE", "RUSSIE", "SUISSE"]
# THE HEADINGS IN ESPERANTO, for the gazetteer (DO11 of the build-debt review of 2026-12-17; Miles, the editor 21:3x):
# tools/gazetteer.py reads a country by its Esperanto key, so «RUSSIE», «ITALIE», «SUISSE» printed no country it knew, and
# «Rome», «Berne», «Varna» stood ambiguous; the period's names, as the other directories print them
COUNTRY_EO = {"FRANCE": "Francujo", "ALLEMAGNE": "Germanujo", "AUTRICHE": "Aŭstrujo", "BULGARIE": "Bulgarujo", "BELGIQUE": "Belgujo",
              "ESPAGNE": "Hispanujo", "POLOGNE": "Pollando", "HOLLANDE": "Nederlando", "PÉROU": "Peruo", "MEXIQUE": "Meksikujo",
              "SUÈDE": "Svedujo", "TURQUIE": "Turkujo", "FINLANDE": "Finnlando", "GRANDA BRITUJO": "Granda Britujo", "ITALIE": "Italujo",
              "RUSSIE": "Rusujo", "SUISSE": "Svisujo"}
def country_eo(c):
    return COUNTRY_EO.get(c, c)
# the titles before a name (the Nomaro's French and its Esperanto second part; the OCR's «MIle», «M[me?]»)
TITLE = re.compile(r"^(?:(?:M\.|MM\.|Mme|Mlle|MIle|M\[me\?\]|Mme\.|Mlle\.|Sro|Srino|Sino|Fino|Pino|Simo|S-ro|S-ino|S-rino|F-ino|le|Le|Dr|Dre|Dro|D-ro|Prof\.?|Abbé|l'abbé|Rev\.?|Pastro|Miss|Mrs|Mr\.?|Lieutt|Lino|kaj)\s+)+")
WOMAN = re.compile(r"^(?:Mme|Mlle|MIle|M\[me\?\]|Sino|Srino|Fino|Pino|Simo|S-ino|S-rino|F-ino|Miss|Mrs|Lino)\b")
FORENAMES = set("""jules albert fernand emile émile claude gaston jeanne marthe george georges paul henri rené edouard édouard
constant charles louis marie jean joseph pierre jacques jaques léon leon alfred auguste eugène victor lucien maurice andré andre
marcel gabriel gabriele ernest félix felix alice hélène helene thérèse therese kazimierz alexander horace josephine joséphine
otto arthur william john thomas james richard robert frederick francis frank harry walter ernst karl carl wilhelm friedrich
hans heinrich franz anna emma clarence alex édmond edmond raoul théophile theophile hippolyte gustave adolphe camille""".split())
STREETISH = re.compile(r"\d|\b(?:rue|avenue|av\.|boulevard|bd|place|chemin|route|quai|impasse|cours|square|villa|hôtel|hotel|"
                       r"str\.?|strasse|straße|gasse|road|street|lane|ulica|ul\.)\b", re.I)

def nomaro():
    """[{n, page, line, town, country, title, name, rest, text}] in printed order, numbered from 1."""
    out, town, country = [], "", ""
    for p, ls in sorted(DX.page_lines(NOM).items()):
        for ln, l in ls:
            s = l.strip()
            if s in COUNTRIES: country = s; continue
            if s == "VREBA": continue
            f = [x.strip() for x in l.split("\t")]
            if len(f) < 2 or not f[1]: continue
            t = f[0].rstrip(".").strip()
            if t in ("»", '"', "„", "«") or not t: t = town
            else: town = t
            namef = f[1].rstrip(",.").strip()
            m = TITLE.match(namef)
            title = m.group(0).strip() if m else ""
            name = namef[m.end():].strip() if m else namef
            rest = " ".join(x for x in f[2:] if x and x != "»").strip(" ,.")
            out.append({"n": len(out) + 1, "page": p, "line": ln, "town": town, "country": country, "title": title,
                        "name": name, "rest": rest, "text": re.sub(r"\s*\t\s*", " ", s)})
    return out

# THE INDEX: «[running] NAME LISTNUM CODE», twice a line; the running number shrinks to one or two digits, the OCR
# adds margin noise before it and reads «T2» for 72; only a whole-digit list number is taken
UKE = re.compile(r"(?:^|\s)(?:\d{1,3}\.?\s+)?(?P<name>[A-ZÀ-Ž“\"][\wÀ-ž'’,.\- ]{1,45}?)\s+(?P<num>\d{1,3})\s+(?P<code>[A-ZŬ][a-zŭŜ]?|[A-Z]{2})(?=\s|$|[ .])")

def index():
    """[{num, surname, name, code, page, line}]"""
    out = []
    for p, ls in sorted(DX.page_lines(UK).items()):
        for ln, l in ls:
            if "Orda nomo" in l or "Mallongigoj" in l: continue
            for m in UKE.finditer(l):
                nm = m.group("name").strip(" “\"'.,")
                nm = re.sub(r"^\W+", "", nm)
                if not nm or not re.match(r"[A-ZÀ-Ž]", nm): continue
                num = int(m.group("num"))
                if not 1 <= num <= 713: continue
                sur = re.split(r"[ ,]", nm)[0].strip(".")
                if len(sur) < 3: continue
                out.append({"num": num, "surname": sur, "name": nm, "code": m.group("code"), "page": p, "line": ln})
    return out

def fold(s):
    s = s.lower()
    for a, b in (("é", "e"), ("è", "e"), ("ê", "e"), ("ë", "e"), ("à", "a"), ("â", "a"), ("ç", "c"), ("ô", "o"), ("ö", "o"),
                 ("ü", "u"), ("û", "u"), ("ï", "i"), ("î", "i"), ("ĉ", "e")):   # the Nomaro's OCR reads é as ĉ
        s = s.replace(a, b)
    return re.sub(r"[^a-z]", "", s)

def offsets(nom, idx):
    """The drift of our Nomaro against the printed numbers: our scan lacks some printed pages, so our count falls behind
    in steps (0 to list number ~30, then -29, -59 … -79 by the end). -> sorted [(list number, offset)] from the index
    surnames that stand exactly once in the Nomaro."""
    words = collections.defaultdict(list)
    for e in nom:
        for w in re.findall(r"[\wÀ-ž'’-]{3,}", e["name"]): words[fold(w)].append(e["n"])
    return sorted((x["num"], words[fold(x["surname"])][0] - x["num"]) for x in idx if len(words.get(fold(x["surname"]), [])) == 1)

def align(nom, idx, window=4):
    """Each index entry matched to the Nomaro entry within WINDOW places of where its number falls in our count (its
    number plus the offset of the nearest exact matches before and after it, OFFSETS) whose name holds its surname
    (difflib ratio ≥ 0.8 on a word); -> {nomaro n: index entry}, and the index entries unmatched."""
    by_n = {e["n"]: e for e in nom}
    offs = offsets(nom, idx)
    got, loose = {}, []
    for x in idx:
        fs = fold(x["surname"]); best, bn = 0, None
        before = [o for n, o in offs if n <= x["num"]][-3:]; after = [o for n, o in offs if n >= x["num"]][:3]
        cands = sorted({x["num"] + o + d for o in set(before + after) for d in range(-window, window + 1)})
        for k in cands:
            e = by_n.get(k)
            if not e or e["n"] in got: continue
            for w in re.findall(r"[\wÀ-ž'’-]{3,}", e["name"]):
                r = difflib.SequenceMatcher(None, fs, fold(w)).ratio()
                if r > best: best, bn = r, e["n"]
        if best >= 0.8: got[bn] = dict(x, ratio=round(best, 2))
        else: loose.append(x)
    return got, loose

def surname_of(e, ix):
    """The surname: the index's, where the index matched this entry; else the word not a forename nor an initial, the last
    if the first is a forename, the first if the last is one."""
    ws = [w.strip(",.") for w in e["name"].split() if w.strip(",.")]
    full = [w for w in ws if not re.fullmatch(r"(?:[A-ZÀ-Ž][a-z]{0,2}\.)+|[A-ZÀ-Ž]\.?|[A-Z]{1,2}\.?[A-Z]?\.?", w)]
    if ix:
        fs = fold(ix["surname"])
        best = max(full or ws or [""], key=lambda w: difflib.SequenceMatcher(None, fs, fold(w)).ratio())
        if best and difflib.SequenceMatcher(None, fs, fold(best)).ratio() >= 0.8: return best
    if not full: return ""
    if len(full) == 1: return full[0]
    if full[0].lower() in FORENAMES: return full[-1]
    if full[-1].lower() in FORENAMES: return full[0]
    return ""   # two words, neither a known forename: not guessed

def exact_only(label, verdict, how, cands):
    """D4c: a line only on an exact hit. Where two candidates are borne out but only one of them by an exact hit (Recoura,
    exact, and «rebours», near, both «la urbo Grenoble»), the exact one stands; the near forms are borne out by a common
    town alone."""
    if verdict != "held: du personoj": return label, verdict, how, cands
    ok = [(m.group(1), m.group(2)) for m in re.finditer(r"(?:^|; )([^;()]+?) \(exact; ([^)]+)\)", cands) if m.group(2) != "—"]
    if len(ok) != 1: return label, verdict, how, cands
    lab, h = ok[0]; pr = DX.profile(lab)
    if not pr or "ambigu" in pr[1].split("\n", 1)[0].lower(): return "", "held: profilo ambigua", h, cands
    return lab, "line", h, cands

def join_name(hits, item, p, e_name, surname, town):
    others = " ".join(w for w in e_name.split() if w.strip(",.") != surname)
    return exact_only(*OJ.join(hits, item, p, f"{others} {surname.upper()}".strip(), town))

def join_one(hits, item, p, e_name, surname, town, title):
    """(label, verdict, how, candidates) with the women's rules. A name of two words whose surname is not known (no index
    match, neither word a known forename: «Antoni Grabowski», «Atanasov Siterio») is tried both ways: a line only if one
    way alone gives one."""
    e_name = re.sub(r"\([^()]*\)", " ", e_name).strip()
    if not surname:
        full = [w.strip(",.") for w in e_name.split() if not re.fullmatch(r"(?:[A-ZÀ-Ž][a-z]{0,2}\.)+|[A-ZÀ-Ž]\.?", w.strip(",."))]
        if len(full) != 2: return "", "held: la familia nomo ne certa", "", ""
        rs = [join_name(hits, item, p, e_name, s, town) for s in full]
        good = [r for r in rs if r[0]]
        if len(good) != 1: return "", "held: la familia nomo ne certa" if not good else "held: du personoj", "", "; ".join(r[3] for r in rs if r[3])
        label, verdict, how, cands = good[0]
    else:
        label, verdict, how, cands = join_name(hits, item, p, e_name, surname, town)
    if label and WOMAN.match(title):
        others = " ".join(w for w in e_name.split() if DX.norm(w) not in {DX.norm(x) for x in re.findall(r"[\wÀ-ž'’-]+", label.replace("-", " "))})
        fn = [w for w in re.findall(r"\b[A-ZÀ-Ž][a-zà-ž]{2,}\b", others)]
        if any(w.lower() in {"henri", "edouard", "édouard", "constant", "paul", "jules", "rené", "louis", "charles", "georges", "albert", "emile", "émile", "jean", "joseph", "pierre", "léon", "alfred", "auguste", "victor"} for w in fn):
            return "", "held: sinjorino (edzino), la nomo de la edzo", how, cands
        if how.startswith("la urbo"):
            return "", "held: virino, nur laŭ la urbo", how, cands
    return label, verdict, how, cands

def anchor(t):
    aw = t.split()[:12]
    return " ".join(aw + ["⟨fino⟩"] * max(0, 6 - len(aw)))

def lines_for(hp, ident, shown, loc, anc, town, street, numtxt, src, tshown=None, tnote=""):
    conf = f"📣 (sen fontindiko; {DNOTE}; ⟦identigo: {ident}⟧{numtxt})"
    out = [f"- $$$ {hp} **{DATE}** · {{kongreso: {KONG}}} · {shown} estas en la {src} de la Unua Universala Kongreso de Esperanto (Bulonjo-ĉe-Maro, 1905). · {anc} · {loc} · [?] · {conf}"]
    if town:
        # the town by the gazetteer where --gazetteer names a build (DO11): the Esperanto name in the key, the national
        # name beside it in the sentence, the article in the note, as tools/adresaro-extract.py; else as printed
        tshown = tshown or town
        where = f", {street}" if street else ""
        tc = conf[:-1] + f"; {tnote})" if tnote else conf
        out.append(f"- $$$ {hp} **{DATE}** · {{loĝado: {town}}} · {shown} loĝas en {tshown}{where}, laŭ la {src} de la Unua Universala Kongreso de Esperanto. · {anc} · {loc} · [?] · {tc}")
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--write", action="store_true")
    ap.add_argument("--show", type=int, help="print the Nomaro entry of this number and its index match, and stop")
    ap.add_argument("--gazetteer", help="the gazetteer build whose towns the lines take (profiles/gazetteer/GAZETTEER-FORMS-TAG.tsv, "
                                        "source K05); without it the towns stay as printed")
    a = ap.parse_args()
    GZ, gz = None, {}
    if a.gazetteer:
        s_ = importlib.util.spec_from_file_location("gazetteer", os.path.join(ROOT, "tools", "gazetteer.py"))
        GZ = importlib.util.module_from_spec(s_); s_.loader.exec_module(GZ); gz = GZ.forms(a.gazetteer)
    nom, idx = nomaro(), index()
    got, loose = align(nom, idx)
    if a.show:
        e = next(x for x in nom if x["n"] == a.show); print(e, "\n  index:", got.get(a.show)); return
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-congress1905.md"), ("tsv", f"congress1905-{a.tag}.tsv"),
                                                ("rev", f"CONGRESS1905-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [NOM, UK])
    rows, lines, cnt, persons, samples = [], [], collections.Counter(), collections.Counter(), collections.defaultdict(list)
    cnt["nomaro entries"] = len(nom); cnt["index entries read"] = len(idx); cnt["index entries matched to the Nomaro"] = len(got)
    joined = set()
    DX.SELF_KEY = NKEY
    J = {}
    for e in nom:
        J[e["n"]] = join_one(hits, NOM, e["page"], e["name"], surname_of(e, got.get(e["n"])), e["town"], e["title"])
    # NAMESAKES IN THE LIST (D4c: namesakes of different forenames joined to one profile by the town alone, in one volume,
    # are held): a profile that two or more entries join is held for all of them, unless every one is borne out by the
    # same initials or forename (the first run: Germaine A. and H., Libersat père and fils, «Zamenhof Alex» and «Zamenhof»,
    # MARTIN of Nice and of Saint-Quentin, each pair to one profile)
    byl = collections.defaultdict(list)
    for n, r in J.items():
        if r[0]: byl[r[0]].append(n)
    for lab, ns in byl.items():
        hows = {J[n][2] for n in ns}
        if len(ns) > 1 and (len(hows) > 1 or any(h.startswith("la urbo") for h in hows)):
            for n in ns: J[n] = ("", "held: samnomuloj en la listo, unu profilo", J[n][2], J[n][3])
    for e in nom:
        ix = got.get(e["n"])
        sur = surname_of(e, ix)
        label, verdict, how, cands = J[e["n"]]
        v = verdict.split(":")[0] if verdict.startswith("held") else verdict
        cnt[verdict if verdict.startswith("held") else v] += 1
        num = ix["num"] if ix else ""
        rows.append(["Nomaro", e["n"], num, e["page"], e["line"], e["country"], e["town"], e["title"], e["name"], sur, e["rest"], cands, verdict])
        if len(samples[verdict]) < 6: samples[verdict].append(f"n-ro {e['n']} (PDF {e['page']}, l. {e['line']}): «{e['text']}» → {label or '—'}; {cands or 'no roster hit'}")
        if not label: continue
        pr = DX.profile(label); joined.add(label); persons[label] += 1
        shown = (e["title"] + " " if e["title"] else "") + e["name"]
        street = e["rest"] if STREETISH.search(e["rest"] or "") else ""
        numtxt = f"; ⟦n-ro {num} de la presita listo, laŭ la indekso de UK-anoj⟧" if num else ""
        tk, tshown, tnote = e["town"], None, ""
        g = gz.get(("K05", e["town"], country_eo(e["country"]), "")) if e["town"] else None
        if g and g["article"]:
            tk, tshown, tnote = GZ.town_line(g, e["town"]); cnt["towns by the gazetteer"] += 1
        elif e["town"] and gz:
            cnt["towns as printed (the gazetteer joined none)"] += 1
        lines += lines_for(pr[2], f"{pr[0]}, laŭ {how} en la profilo", shown, f"{NKEY}, PDF {e['page']}, l. {e['line']}", anchor(e["text"]),
                           tk, street, numtxt, "nomaro de la kongresanoj", tshown, tnote)
    # the index entries with no Nomaro entry: joined on their own, by initials or forename only (no town is printed)
    DX.SELF_KEY = UKEY
    for x in loose:
        name = re.sub(r"\b(?:Sino|Fino|Simo|Pino|Dro|Sro)\b", "", x["name"]).strip(" ,")
        rest = name[len(x["surname"]):].strip(" ,")
        label, verdict, how, cands = OJ.join(hits, UK, x["page"], f"{rest} {x['surname'].upper()}".strip(), "")
        if label and label in joined: verdict, label = "already joined by the Nomaro", ""
        cnt["index alone: " + (verdict.split(":")[0] if not verdict.startswith("held") else verdict)] += 1
        rows.append(["UK-anoj", "", x["num"], x["page"], x["line"], x["code"], "", "", x["name"], x["surname"], "", cands, verdict])
        if not label: continue
        pr = DX.profile(label); joined.add(label); persons[label] += 1
        lines += lines_for(pr[2], f"{pr[0]}, laŭ {how} en la profilo", x["name"], f"{UKEY}, PDF {x['page']}, l. {x['line']}",
                           anchor(f"{x['name']} {x['num']} {x['code']}"), "", "", f"; ⟦n-ro {x['num']} de la presita listo⟧", "indekso de la kongresanoj")
    cnt["lines"] = len(lines); cnt["persons"] = len(persons)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["list", "nomaro n", "printed n (index)", "page", "line", "country", "town", "title", "name", "surname", "address", "roster hits (borne out by)", "verdict"])
        w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# The 1905 congress lists, read by tool ({a.tag})\n\n`[tools/congress-1905-extract.py --tag {a.tag}: the Nomaro de la kongresanoj 1905 "
                 f"and the UK-anoj index; {len(lines)} lines for {len(persons)} persons on the roster.]`\n\n" + "\n".join(lines) + "\n")
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The 1905 congress lists, review ({a.tag})\n\n`[tools/congress-1905-extract.py; the rows: congress1905-{a.tag}.tsv]`\n\n## Counts\n\n"
                 + "".join(f"- **{k}**: {v}\n" for k, v in cnt.items()) + "\n## Samples by verdict\n\n")
        for k, v in sorted(samples.items()):
            fh.write(f"### {k}\n\n" + "".join(f"- {s}\n" for s in v) + "\n")
    print("wrote", ", ".join(os.path.relpath(p, ROOT) for p in outs.values()))

if __name__ == "__main__":
    main()
