#!/usr/bin/env python3
"""The *Adresaro de l' kongresanoj* of the Fourth Universal Congress, Dresden 1908, its first list (item 10035102_iiif,
ÖNB; «La dua listo (daŭrigo) de tiu ĉi adresaro sekvos baldaŭ») read by tool (runbook D4c, the directory survey's family
6, a flat alphabetical list; the editor 2026-11-18 22:5x).

    tools/dresdeno-1908-extract.py --hits HITS.tsv --tag TAG [--show PDF] [--write]

One entry a line or two: «1020 Berger, Alfred, komercisto, Frankfurt a. M. Christianstr. 25.»: the congress number (on
the even pages the OCR read the numbers as a column apart, so an entry opens on «Surname,» with or without it), the
surname, the forename or a title («sinjorino», «fraŭlino»), the occupation, the home town and country, then after a full
stop the lodging in Dresden (a street, «Hotelo …», «Pensio …», «Villa …»). Lines, for a roster person borne out by the
profile (tools/oficiala-jarlibro-extract.py's join; else held): {kongreso: Kvara Universala Kongreso de Esperanto,
Dresdeno}, from ‹home town›; {loĝado: ‹home town›}; {profesio: …}. The lodging in Dresden is no residence and makes no
line. Dated 1908-08 (the congress, 16-22 August 1908; ⟦la kongreso⟧). Writes, with --write, refusing to overwrite:
dowse/nuva-adresaro-dokumentizita-1906-1914/facts-return-TAG-dresdeno-1908.md, dresdeno-1908-TAG.tsv,
DRESDENO-1908-REVIEW-TAG.md. Ezri, 2026-11-18. NOT YET RUN: the first run and its accuracy sample (runbook D4c)."""
import argparse, collections, csv, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
s_ = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(s_); s_.loader.exec_module(OJ)
DX = OJ.DX
_js = importlib.util.spec_from_file_location("jm", os.path.join(ROOT, "tools", "jarlibro-members.py"))   # the gazetteer (round 4)
JM = importlib.util.module_from_spec(_js); _sv = sys.argv; sys.argv = ["x"]
try: _js.loader.exec_module(JM)
finally: sys.argv = _sv
ITEM, DATE = "10035102_iiif", "1908-08"
D = os.path.join(G, "dowse", "nuva-adresaro-dokumentizita-1906-1914")
KONGRESO = "Kvara Universala Kongreso de Esperanto, Dresdeno"
START = re.compile(r"^\W{0,3}(?:\d{1,4}\s+)?(?P<sur>[A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s(?:de|von|van|la|le|di)\s[A-ZÀ-Ž][\wÀ-ž'’-]+)?),\s*(?P<rest>\S.*)$")
# the lodging in Dresden after the home part: a street, a square, a hotel or pension, a villa
LODGE = re.compile(r"\.\s+(?=[A-ZÄÖÜÀ-Ž„\"][\wäöüßÀ-ž„\"-]*(?:str\b|str\.|straße|strasse|platz|placo|allee|gasse|weg|ring|ufer|Hotel|Hotelo|Pensio|Villa|Residenz|Grand|Haus|Kurländer|Kurlander|Nürnberger|Nirnberger|Gellert)|(?:Hotelo|Hotel|Pensio|Villa|Residenz)\b)")
# (round 3, 2026-11-19, the sample r4d: a country's abbreviation, «Dresdeno, Germ», and a region not in -io or -ujo,
# «Innsbruck, Tirolo», are no town: Schönherr's Dresdeno and Sirk's Innsbruck were lost to them)
COUNTRY = re.compile(r"^(?:[A-ZÀ-Ž][a-zà-ž-]*(?:ujo|io|lando|Usono)\b|(?:France|England|Schweiz|Suisse|Deutschland|Italia|Belgique|Österreich|Russland|Russie|España|Espana|America)$|U\.?\s?S\.?\s?A\.?$"
                     r"|(?:Germ|Aŭstr|Austr|Angl|Hisp|Ital|Fr|Franc|Rus|Belg|Svisl|Hung|Bohem|Holl?|Nederl|Pol)\.?$"
                     r"|(?:Tirolo|Tirol|Badeno|Baden|Krajno|Bayern|Sachsen|Hessen|Elsass|Westfalen|Schlesien|Böhmen|Mähren)$)")
# (the repair of 2026-11-19, the sample 2026-11-19ad: an entry that opens on its congress number with no comma after the
# surname, «1399 Czerwinski Meczystaw, studento», «768 Ĉejka Theodor», ran into the one before, Cyrot taking both occupations)
START2 = re.compile(r"^\W{0,3}\d{2,4}\s+(?P<sur>[A-ZÀ-Ž][\wÀ-ž'’-]+)[ ,]\s*(?P<rest>[A-ZÀ-Ža-zà-ž].*)$")
CIVILW = re.compile(r"(?i)^(?:fra[uüŭ]lino|sinjorin[oa]|sinjoro)$")
# THE ACCURACY CHECK OF 2026-12-08da (a legilo reading 40 entries against the text, 87% right; the editor, through Miles
# 20:04): a title taken for the town («Deshays, Renĉ, Profesoro, Francujo-Sens (Yonne)», «Soriano, Josefo Mario, Dro,
# Sevilla»), a country or an occupation for the forename («Chaussegros, Francujo, Parizo», «Duchochois, Tip-ekipisto»),
# the Dresden lodging for the town («Pirna a. E., Schloßberg 2», «Dresden, KI. Plauenschestr. 6», «San Francisco, U. S. A.
# Schadewell, Lindenaupl. 4»)
TITLEW = re.compile(r"(?i)^(?:profesor[oi]n?o|doktoro|d-?ro|dr|prof|pastro|abato|kapitano|leŭtenanto|generalo|kolonelo|majoro|inĝeniero)\.?$")
USA = re.compile(r"^U\.?\s?S\.?\s?A\.?\s+(?=\S)")

def entries():
    pages = DX.page_lines(ITEM)
    out, cur = [], None
    for p in sorted(pages):
        for n, l in pages[p]:
            s = re.sub(r"\s+", " ", l).strip(" |;")
            s = re.sub(r"\s+(?:[|\]}]|\w{1,2}\W?)$", "", s)
            if not s or re.fullmatch(r"[\d\W]+", s): continue
            m = START.match(s) or START2.match(s)
            if m and len(m.group("sur")) >= 2 and not re.match(r"^(?:Hotelo|Pensio|Villa|Dresdeno)\b", m.group("sur")):
                cur = {"pdf": p, "line": n, "sur": m.group("sur"), "raw": m.group("rest")}; out.append(cur); continue
            if cur is not None and cur["pdf"] == p:
                cur["raw"] = (cur["raw"][:-1] + s) if cur["raw"].endswith("-") else cur["raw"] + " " + s
    for e in out:
        raw = e["raw"]
        lm = LODGE.search(raw)
        # (no lodging word: the first full stop that ends no abbreviation, «Dr. med.», «a. M.», «i. Els.»)
        fm = re.search(r"(?<!\bDr)(?<!\bmed)(?<!\bProf)(?<!\bSt)(?<![\s.][A-Za-z])(?<!\bEls)\.\s+(?=[A-ZÄÖÜ])", raw)
        home = raw[:lm.start()] if lm else (raw[:fm.start()] if fm else raw)
        e["lodge"] = raw[lm.end():] if lm else ""
        ch = [c.strip(" .") for c in home.split(",") if c.strip(" .")]
        given = ch[0] if ch else ""
        # (the forename ends at its first lowercase word of three letters or more, «Hans Th. eldonisto de Esperantaj verkoj»:
        # the occupation after it, no comma between; round 2, the sample r3d)
        # (a «forename» opening lowercase is none, «studento de naturscienco»: all of it to the occupation)
        if given[:1].islower() and not CIVILW.match(given): ch = [""] + ch; given = ""   # (a title stays: «sinjorino» holds a wife)
        else:
            gm = re.search(r"\s(?=[a-zà-ž]{3,})", given)
            if gm: ch = [given[:gm.start()].strip(), given[gm.start():].strip()] + ch[1:]; given = ch[0]
        # (a title is no forename, «Sirk, Dro phil»: round 3, 2026-11-19, the sample r4d, «laŭ la persona nomo Dro»)
        # (and anywhere in it, «L Dro» for L. Zamenhof, joined «laŭ la persona nomo Dro»: round 4, the free checks of 15:5x)
        given = re.sub(r"(?i)(?<![\wÀ-ž])(?:d-?ro|dr|prof|rev)\.?(?=\s|$)", "", given).strip()
        rest = ch[1:]
        # (2026-12-08da: «Francujo», «Tip-ekipisto» are no forename: to the rest, the forename empty)
        if given and not CIVILW.match(given) and ((COUNTRY.match(given) and not re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]+io", given)) or OJ.occupation(given) or re.search(r"(?:isto|iero|anto)$", given.lower()) or TITLEW.match(given)):
            rest = [given] + rest; given = ""
        # the home town: the last capitalised chunk that is no country, no street (a lodging after a comma, «Lüttichaustr.
        # 20», or a Dresden resident's own street, «Dresdeno, Sickingenstr. 3»), no title; its national name in brackets left off
        STREETW = re.compile(r"(?i)(?:str\b|str\.|straße|strasse|platz|placo|allee|gasse|weg|ufer|haus\b|hotel|pensio|\bvilla\b|pl\b|pl\.)|\d")   # «villa» whole (2026-12-08da: «Sevilla» was lost)
        # (a postal district's figure struck first, «Hamburg 22»; an occupation is no town, «Zollsekretär»: 2026-11-19)
        # (only after a one-word town, a postal letter allowed, «Berlin W. 30»; a street's number stays and bars it, «Gr. Barlinge 41»;
        # a street word ending the chunk struck, «Frankfurt a. M. Reichsstrato»; a chunk split at its dash, «Varsovio — Pollando»)
        rest = [x.strip() for c in rest for x in re.split(r"\s+[—–]\s+|(?<=ujo)-(?=[A-ZÀ-Ž])", c) if x.strip()]
        # (2026-12-08da) «U. S. A. Schadewell»: the country, its lodging after it dropped
        rest = [("U. S. A." if USA.match(c) else c) for c in rest]
        rest = [re.sub(r"\s+\d{1,3}$", "", c) if re.fullmatch(r"[A-ZÀ-Ž][\wÀ-ž-]+(?:\s[A-Z]{1,2}\.?)?\s+\d{1,3}", c) else c for c in rest]
        rest = [re.sub(r"\s+\S*(?:strato|straße|strasse|gass\w*|gäss\w*)$", "", c) for c in rest]
        # (ROUND 4, the free checks of 15:5x: a town in «-io» the gazetteer knows, «Varsovio», or «Krakovio», is a town, not a
        # country: 11 entries had no town; an occupation printed with a capital, «Kuracisto», «Dentkuracisto», «Fervoja
        # oficisto», is no town but the occupation: 5 entries, Camuzet «el Kuracisto»)
        IOTOWN = lambda c: bool(re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]+io", c)) and (JM.town_anywhere(c) or c in ("Krakovio", "Varsovio"))
        OCCCAP = lambda c: bool(re.search(r"(?:isto|iero|anto|ulo)$", c.lower())) and not JM.town_anywhere(c) and not re.search(r"[&$£€@#]", c)
        towns = [c for c in rest if c[:1].isupper() and (not COUNTRY.match(c) or IOTOWN(c)) and not STREETW.search(c) and not re.match(r"^(?:Dr|Prof|D-ro)\b", c) and not OJ.occupation(c) and not OCCCAP(c)
                 and not TITLEW.match(c) and len(re.sub(r"\W", "", c)) >= 3]   # (2026-12-08da: «Profesoro», «Dro», «KI» are no town)
        # (2026-12-08da) two candidates, the last unknown to the gazetteer and an earlier known («Pirna a. E., Schloßberg»,
        # the street's number lost at the line's end): the known one
        base = lambda c: re.sub(r"\s+[a-zA-Z]\.?$", "", re.sub(r"\s+(?:a|i|an|am|ob|bei)\.?\s*[A-ZÀ-Ž]\w{0,2}\.?$", "", c)).strip()
        known = lambda c: len(re.sub(r"\W", "", base(c))) >= 4 and JM.town_anywhere(base(c))   # (a fragment, «Dre», «Sine», is none)
        if len(towns) > 1 and not known(towns[-1]):
            # (only after the occupation, where the home town stands: «R., Sine, instruistino, Lyono», «Sine» the OCR's «Sino»)
            occ_at = max((i for i, c in enumerate(rest) if c[:1].islower()), default=-1)
            k = [c for c in towns[:-1] if known(c) and rest.index(c) > occ_at]
            if k: towns = towns[:towns.index(k[-1]) + 1]
        # (2026-12-08da) an unclosed bracket is the OCR's, «Saint Leonard apud ( Boulogne sur mer»: dropped, the rest kept
        town = (re.sub(r"\s*\(\s*", " ", towns[-1]) if "(" in towns[-1] and ")" not in towns[-1] and not re.search(r"\((?:\s*[A-ZÀ-Ž]\w*(?:ujo|io|lando)\b)", towns[-1])
                else re.sub(r"\s*\(.*$", "", towns[-1])).strip() if towns else ""
        country = next((re.sub(r"\s*\(.*$", "", c).strip(" ()") for c in rest if COUNTRY.match(c) and not IOTOWN(c)), "")
        occ = [c for c in rest if (c[:1].islower() or OCCCAP(c)) and not CIVILW.match(c)]
        occ = [c[:1].lower() + c[1:] if OCCCAP(c) else c for c in occ]
        e["civil"] = next((c for c in rest if re.match(r"(?i)^fra[uüŭ]lino$", c)), "")
        e.update({"given": given, "town": town, "country": country, "occ": occ, "home": home})
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true"); ap.add_argument("--show", type=int)
    a = ap.parse_args()
    es = entries()
    if a.show:
        for e in es:
            if e["pdf"] == a.show:
                print(f"PDF {e['pdf']} l. {e['line']} · {e['sur']} | {e['given']} | town «{e['town']}» | {e['country']} | occ {e['occ']} | lodge «{e['lodge'][:40]}»")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-dresdeno-1908.md"), ("tsv", f"dresdeno-1908-{a.tag}.tsv"), ("rev", f"DRESDENO-1908-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [ITEM])
    key = OJ.KEYS[ITEM]; DX.SELF_KEY = key
    rows, lines, cnt = [], [], collections.Counter()
    for e in es:
        cnt["entries"] += 1
        title = e["given"].lower() in ("sinjorino", "fraŭlino", "sinjoro", "s-ino", "f-ino")
        name = f"{'' if title else e['given']} {e['sur']}".strip()
        if title and e["given"].lower() == "sinjorino": cnt["held: sinjorino (edzino)"] += 1; rows.append([e["pdf"], e["line"], e["town"], name, e["raw"], "", "held: sinjorino (edzino)"]); continue
        label, verdict, how, cands = OJ.join(hits, ITEM, e["pdf"], name, e["town"])
        cnt[verdict] += 1
        rows.append([e["pdf"], e["line"], e["town"], name, e["raw"], cands, verdict])
        if not label: continue
        head, _t, hp = DX.profile(label)
        loc = f"{key}, PDF {e['pdf']}, l. {e['line']}"
        ws = f"{e['sur']}, {e['home']}".split(); anc = " ".join(ws[:12]) + " ⟨fino⟩" * max(0, 6 - len(ws))
        thin = how.startswith("la inicialoj") and len(how.split()) == 3
        conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦la kongreso, 16-22 aŭgusto 1908⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
        shown = DX.clean_name(name) or name; tw = e["town"]
        el = f", el {tw}" if tw else ""
        lines.append(f"- $$$ {hp} **{DATE}** · {{kongreso: {KONGRESO}}} · {shown}{el}, estas en la Adresaro de l' kongresanoj de la Kvara Universala Kongreso de Esperanto en Dresdeno. · {anc} · {loc} · [G] · {conf}")
        if tw: lines.append(f"- $$$ {hp} **{DATE}** · {{loĝado: {tw}}} · {shown} loĝas en {tw}. · {anc} · {loc} · [?] · {conf}")
        # (the civil state printed, «fraŭlino»: {familio}, the kind the editor settled 2026-11-18 22:5x; not an occupation)
        if e.get("civil"): lines.append(f"- $$$ {hp} **{DATE}** · {{familio: fraŭlino}} · {shown} estas fraŭlino (la Adresaro de l' kongresanoj, Dresdeno 1908). · {anc} · {loc} · [BIO] · {conf}")
        for o in e["occ"]:
            if OJ.occupation(o): lines.append(f"- $$$ {hp} **{DATE}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["pdf", "line", "town", "name", "entry as printed", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-dresdeno-1908.md\n\n`[Written by tools/dresdeno-1908-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the Adresaro de l' kongresanoj, Dresden 1908, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[6].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Dresden congress-goers 1908, read by tool ({a.tag})\n\n`[GENERATED by tools/dresdeno-1908-extract.py. Do not hand-edit — re-run it.]`\n\n**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f"\n\n## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- PDF {r[0]}, l. {r[1]} · {r[2] or '?'}: «{r[4][:100]}» · {r[5]} · {r[6]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
