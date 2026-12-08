#!/usr/bin/env python3
"""The *Ruslanda Adresaro*, volumo unua (Moskvo: Librejo «Esperanto», 1912; ÖNB, item ruslanda.adresaro, key
ruslanda-adresaro) read by tool, not legiloj (dowse runbook D4c; the editor 2026-11-13; taken out
of dowse/unuopaj-tekstoj-d-1912-2000's readers 42–50 by Miles, 2026-11-14). Ezri, 2026-11-14.

    tools/ruslanda-adresaro-extract.py --hits HITS.tsv --tag TAG [--show PDF] [--write]

THE BOOK (inspected 2026-11-14): about 3,000 addresses of Esperantists of the Russian Empire, Poland left out (to the
«Pola Adresaro», its foreword says), gathered by the students' group at Moscow University. Printed in Latin letters in
the Esperanto spelling of Russian names («Ĉerkass, Boris», «Paĉikovski, Konstant.»), so no transliteration is needed:
the roster's own spellings are matched as printed. Its order: the decimal headings of region, government and uezd
(«(47.21) Arĥangelskij uezd.»), then each town in capitals («ARĤANGELSK, urbo.», «SCELKOVO, st. ĵel. dor.»), then its
people run together, alphabetically, «Surname, Forename [initials], occupation. Address.», a woman «s-ino». No signs or
codes besides the decimal numbers (the foreword: «ciferoj en krampoj antaŭ nomoj de regionoj … montras ilian lokon en
tiel nomata decimala klasifiko»). The entries are PDF 13 to about 121; the index of uezds after them makes no entries.

AN ENTRY begins where «Surname, Forename» (a capitalised word, a comma, a forename, an abbreviation or an initial)
follows a full stop, a comma or the town's heading; it runs to the next. An entry becomes lines only as runbook D4c's
join says (directory-extract.py: a strong hit of the name search on the printed surname on that page, borne out by the
profile, by the town, the initials or the forename; else held, into the review). One initial alone: ❓. The town is
asked as printed and in its Esperanto form (TOWN_EO, the big towns; the gazetteer smelt/LOKNOMOJ.tsv where it has it).
Lines: {aperoj: Ruslanda Adresaro 1912}; {loĝado: ‹town›}, with the address where printed; {profesio: …} where an
occupation in Esperanto is printed. Dated by the book's year, 1912 (⟦la jaro de la adresaro⟧).

Writes, with --write, refusing to overwrite, into dowse/unuopaj-tekstoj-d-1912-2000/: facts-return-TAG-adresaro.md,
adresaro-TAG.tsv (every entry parsed, with its verdict), ADRESARO-REVIEW-TAG.md. Without --write: the counts."""
import argparse, collections, csv, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("dx", os.path.join(ROOT, "tools", "directory-extract.py"))
DX = importlib.util.module_from_spec(spec); spec.loader.exec_module(DX)
spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(spec); spec.loader.exec_module(OJ)
G = DX.G
D = os.path.join(G, "dowse", "unuopaj-tekstoj-d-1912-2000")
ITEM, KEY, YEAR, FIRST, LAST = "ruslanda.adresaro", "ruslanda-adresaro", "1912", 13, 121
DX.SELF_KEY = KEY
UP = "A-ZĈĜĤĴŜŬ"
LOW = "a-zĉĝĥĵŝŭäöüéèë"
# a town's heading: capitals at a line's start («ARĤANGELSK, urbo.», «S.--PETERBURG, urbo.», «MINKOVO.», «STARAJA RUSSA, urbo.»)
TOWN = re.compile(rf"^\W{{0,3}}(?P<t>[{UP}][{UP}.\-]+(?:\s+[{UP}][{UP}.\-]+){{0,3}})\s*(?P<p>[,.])")
MIDTOWN = re.compile(rf"(?<=\s)[{UP}][{UP}.\-]{{2,}}(?:\s+[{UP}][{UP}.\-]+){{0,3}},\s*urbo\b")
# the decimal headings (region, government, uezd), never a town
DEC = re.compile(r"^\W{0,3}\(\s*\d{2,3}[\d.\s]*\)")
# an entry's start: «Surname, Forename» (the forename an initial, an abbreviation, a name; one to three of them)
FORE = rf"(?:[{UP}][{LOW}]{{0,12}}\.?)"
ENTRY = re.compile(rf"(?P<sur>[{UP}][{LOW}'’]+(?:-[{UP}][{LOW}]+)?),\s*(?P<fore>{FORE}(?:\s*,?\s*{FORE}){{0,2}})(?=[\s.,])")
NOTSUR = {"Sama", "Poste", "Fabriko", "Fabrika", "Domo", "Propra", "Stacio", "Bolŝaja", "Bols", "Malaja", "Nova", "Staraja",
          "Ruslando", "Rusujo", "Peterburgskaja", "Moskovskaja", "Nikolskaja", "Zareka", "Universitato", "Gimnazio", "Banko"}
STREETY = re.compile(r"^(?:str|per|pr|ul|dom|d|kv|lg|lĝ|N|No|Nr)\.?$", re.I)
TOWN_EO = {"MOSKVO": "Moskvo", "S.-PETERBURG": "Peterburgo", "RIGA": "Rigo", "VILNO": "Vilno", "KIEV": "Kievo",
           "ODESSA": "Odeso", "KAZAN": "Kazano", "TIFLIS": "Tifliso", "ĤARKOV": "Ĥarkovo", "HARKOV": "Ĥarkovo",
           "SARATOV": "Saratovo", "SAMARA": "Samaro", "VARŜAVO": "Varsovio", "HELSINGFORS": "Helsinko", "REVAL": "Talino",
           "EKATERINOSLAV": "Jekaterinoslavo", "ROSTOV": "Rostovo", "NIJNIJ-NOVGOROD": "Niĵnij Novgorod", "TOMSK": "Tomsko",
           "IRKUTSK": "Irkutsko", "VLADIVOSTOK": "Vladivostoko", "ARĤANGELSK": "Arĥangelsko", "BAKU": "Bakuo"}

def gazetteer():
    g = {}
    p = os.path.join(G, "smelt", "LOKNOMOJ.tsv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t"):
            if r.get("written") and r.get("esperanto"): g[r["written"].upper()] = r["esperanto"]
    return g

def blocks(pages):
    """[(town as printed, [(char, pdf, line)…] its clean text)]: the towns and their text, hyphens at line ends joined."""
    out, town, buf = [], None, []
    prev = ""
    for p in range(FIRST, LAST + 1):
        segs = []
        for n, l in pages.get(p, []):
            # a town's heading inside a line («Fuks, J. S. vi PROSKUROV, urbo. …»): the line split there
            s0 = l.strip(); k = 0
            for mm in MIDTOWN.finditer(s0):
                if mm.start() > 0: segs.append((n, s0[k:mm.start()])); k = mm.start()
            segs.append((n, s0[k:]))
        for n, s in segs:
            s = s.strip()
            if not s or DEC.match(s): continue
            m = TOWN.match(s)
            if m and (len(re.sub(r"[.\-\s]", "", m.group("t"))) >= 4 or m.group("t").startswith("S.")) and \
               (m.group("p") == "," or len(re.sub(r"[.\-\s]", "", m.group("t"))) >= 4):
                if town: out.append((town, buf))
                town = re.sub(r"-{2,}", "-", m.group("t")).strip(" .-")
                buf, prev = [], ""
                s = s[m.end():]
                s = re.sub(r"^\s*(?:urbo|vilaĝo|st\.[^.]*|stacio[^.]*|posad|selo)\.?\s*", "", s)
            if town is None: continue
            if buf:
                if prev.endswith("-") and s[:1].islower(): buf.pop()          # the hyphen at the line's end
                else: buf.append((" ", p, n))
            buf.extend((c, p, n) for c in s)
            prev = s
    if town: out.append((town, buf))
    return out

def entries(text):
    """The entries of a town's text: [(start, end, surname, forenames)]."""
    t = "".join(c for c, _p, _n in text)
    starts = []
    # every possible start, overlapping («Polanskij, Serg. F. Sergeev, Mihail J.»: Sergeev's entry inside the forenames of
    # the one before), then each entry's forenames cut at the next start
    for i in range(len(t)):
        if not t[i].isupper() or (i and (t[i - 1].isalpha() or t[i - 1] in "-'’")): continue
        m = ENTRY.match(t, i)
        if not m: continue
        before = t[:i].rstrip()
        if i and before and not (before[-1] in ".,;:»" or before[-1].isdigit()): continue
        if m.group("sur") in NOTSUR: continue
        first = re.split(r"[\s.,]", m.group("fore").strip())[0]
        if STREETY.match(first): continue
        starts.append(m)
    out = []
    for k, m in enumerate(starts):
        e = starts[k + 1].start() if k + 1 < len(starts) else len(t)
        fore = t[m.start("fore"):min(m.end("fore"), e)].strip(" ,.")
        fore = re.sub(rf"\s+(?:Poste|Sama|Domo|Propra|Fabriko)\b.*$", "", fore)
        out.append((m.start(), e, m.group("sur"), fore))
    return t, out

OCCW = re.compile(r"(?:isto|istino|ano|anino|anto|antino|ero|oro|ulo|estro|ario|ino|iko)\b|^stud\b|^gimnaz|^kurac|^instru|^pastro|^inĝ")

def fields(rest):
    """(occupation, address) from what follows the name: the occupation the lower-case clause before the first full stop
    that opens a capitalised word; «s-ino» and «f-ino» left out."""
    rest = rest.strip(" ,.")
    m = re.search(rf"\.\s+(?=[{UP}0-9„«\"‚])", rest)
    head, addr = (rest[:m.start()], rest[m.end():]) if m else (rest, "")
    parts = [x.strip() for x in head.split(",")]
    occ = [x for x in parts if x and x[:1].islower() and not re.fullmatch(r"[sf]-?ino|s-ro|f-ino", x.lower())]
    occ_s = ", ".join(occ)
    if occ_s and (re.search(r"\d", occ_s) or len(occ_s) > 70 or not OCCW.search(occ_s.split()[0])):
        addr = (occ_s + (". " + addr if addr else "")) if not addr else addr
        occ_s = ""
    other = [x for x in parts if x and not x[:1].islower()]
    if other: addr = (", ".join(other) + (". " + addr if addr else "")).strip()
    return occ_s.strip(" ."), addr.strip(" .")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hits", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--show", type=int, default=0); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    hits = OJ.load_hits(a.hits, [ITEM])
    gz = gazetteer()
    pages = DX.page_lines(ITEM)
    rows, lines, held, joined = [], [], collections.Counter(), []
    for town, text in blocks(pages):
        t, es = entries(text)
        teo = TOWN_EO.get(town) or gz.get(town) or ""
        tprint = town.title() if town.isupper() else town
        for s, e, sur, fore in es:
            seg = t[s:e].strip()
            p, n = text[s][1], text[s][2]
            name = f"{sur}, {fore}"
            rest = seg[len(sur):].lstrip(" ,")
            rest = rest[len(fore):] if rest.startswith(fore) else rest.split(",", 1)[-1]
            occ, addr = fields(rest)
            label, verdict, how, cands = OJ.join(hits, ITEM, p, name, tprint)
            if not label and teo and verdict == "held: nur la familia nomo":
                label, verdict, how, cands = OJ.join(hits, ITEM, p, name, teo)
            rows.append([YEAR, p, n, town, sur, fore, occ, addr[:120], cands, verdict])
            if a.show and p == a.show: print(p, n, "|", town, "|", name, "|", occ, "|", addr[:60], "|", verdict, cands)
            if verdict != "line": held[verdict.split(":")[0] if verdict == "ne en la nomaro" else verdict] += 1; continue
            anc = " ".join(t[s:].split()[:max(6, min(len(seg.split()) + 2, 12))])   # six words at least, on into the next entry
            joined.append((label, how, town, teo, tprint, sur, fore, occ, addr, anc, p, n, rows[-1]))
    # NAMESAKES (runbook D4c): entries of different forenames joined to one profile in this volume are held, unless exactly
    # one of the forenames stands in the profile's heading (three Ivanovas of Kostroma, borne out by the town alone)
    by = collections.defaultdict(list)
    for j in joined: by[j[0]].append(j)
    keep = []
    for label, js in by.items():
        firsts = {re.split(r"[\s.,]", j[6].strip())[0].lower()[:3] for j in js}
        if len(firsts) > 1:
            headw = DX.profile(label)[0].lower()
            inh = [j for j in js if re.split(r"[\s.,]", j[6].strip())[0].lower()[:3] in headw and len(re.split(r"[\s.,]", j[6].strip())[0]) > 2]
            if len({re.split(r"[\s.,]", j[6].strip())[0].lower() for j in inh}) == 1: keep += inh; js = [j for j in js if j not in inh]
            for j in js: j[-1][-1] = "held: samnomuloj de malsamaj antaŭnomoj en unu profilo"; held[j[-1][-1]] += 1
        else: keep += js
    for label, how, town, teo, tprint, sur, fore, occ, addr, anc, p, n, _r in sorted(keep, key=lambda j: (j[10], j[11])):
            pr = DX.profile(label)
            head = pr[2]
            q = " ❓" if re.fullmatch(rf"[{UP}]\.?", fore.strip()) else ""
            where = teo or tprint
            wtxt = f"{teo} ({tprint})" if teo and teo != tprint else tprint
            loc = f"{KEY}, PDF {p}, l. {n}"
            note = (f"(sen fontindiko; ⟦la jaro de la adresaro⟧; ⟦identigo: {head.split(' $$$')[0]}, laŭ {how} en la profilo⟧"
                    + (f"; ⟦la urbo: «{tprint}» = {teo}⟧" if teo and teo != tprint else "") + ")")
            disp = sur
            lines.append(f"- $$$ {head} **{YEAR}** · {{aperoj: Ruslanda Adresaro {YEAR}}} · {disp} aperas en la *Ruslanda Adresaro* de {YEAR}, ĉe {wtxt}. · {anc} · {loc} · [G] · 📣{q} {note}")
            lines.append(f"- $$$ {head} **{YEAR}** · {{loĝado: {where}}} · {disp} loĝas en {wtxt}" + (f", {addr}" if addr else "") + f". · {anc} · {loc} · [?] · 📣{q} {note}")
            if occ:
                lines.append(f"- $$$ {head} **{YEAR}** · {{profesio: {occ}}} · {disp} estas {occ}. · {anc} · {loc} · [?] · 📣{q} {note}")
    nline = sum(1 for r in rows if r[-1] == "line")
    persons = len({re.match(r"- \$\$\$ (.+?) \$\$\$", l).group(1) for l in lines})
    print(f"entries {len(rows)}; joined {nline} ({persons} persons), {len(lines)} lines; held/none: {dict(held)}")
    if not a.write: return
    fr = os.path.join(D, f"facts-return-{a.tag}-adresaro.md"); tv = os.path.join(D, f"adresaro-{a.tag}.tsv")
    rv = os.path.join(D, f"ADRESARO-REVIEW-{a.tag}.md")
    for x in (fr, tv, rv):
        if os.path.exists(x): sys.exit(f"refusing: {os.path.relpath(x, ROOT)} exists")
    with open(fr, "w", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-adresaro.md\n\n`[Written by tools/ruslanda-adresaro-extract.py, {a.tag}, from the name search "
                 f"{os.path.basename(a.hits)}: the people of the Ruslanda Adresaro, volumo unua (Moskvo, 1912), roster persons only, each "
                 f"borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n" + "\n".join(lines) + "\n")
    with open(tv, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["year", "pdf", "line", "town", "surname", "the rest of the name", "occupation", "address", "roster hits (borne out by)", "verdict"])
        w.writerows(rows)
    hv = [r for r in rows if r[-1].startswith("held")]
    with open(rv, "w", encoding="utf-8") as fh:
        fh.write(f"# The Ruslanda Adresaro (1912) by tool, {a.tag}: the review\n\n`[tools/ruslanda-adresaro-extract.py --tag {a.tag} --write; "
                 f"the hits {os.path.basename(a.hits)}]`\n\n- entries parsed: {len(rows)}\n- joined (lines written): {nline} entries, {persons} persons, {len(lines)} lines\n"
                 + "".join(f"- {k}: {v}\n" for k, v in held.most_common()) + "\n## Held, every one\n\n"
                 + "".join(f"- PDF {r[1]}, l. {r[2]} · {r[3]} · {r[4]}, {r[5]} · {r[9]} · {r[8]}\n" for r in hv)
                 + "\n## Joined, a sample of 25\n\n" + "".join(f"- {l[:300]}\n" for l in lines[::max(1, len(lines) // 25)][:25]))
    print("wrote", *(os.path.relpath(x, ROOT) for x in (fr, tv, rv)))

if __name__ == "__main__":
    main()
