#!/usr/bin/env python3
"""Four earlier marks of eminence for each person on the bingo card, ✓ or ✗, for the prosopography's information box (the
editor, 2026-11-17 11:4x):

  1. an article of his own in the Esperanto Wikipedia: read from the dump of 2026-10-01
     (bingo-card/EOWIKI-BIRTHS-DEATHS-2026-11-08b.tsv, Miles's, from that dump); a list article («Ĝermolisto …») is no
     man's article. The dump is fixed, so the witness stays independent of the prosopography (the editor: the column holds
); never refreshed from a later dump without his word;
  2. an entry of his own in the Enciklopedio de Esperanto (1933): an entry head in the text
     (sources/ocr-preferred/ENCIKLOPEDIO_DE_ESPERANTO_1933_.txt), a line opening with his surname, then his forenames and,
     before the first full stop, a nationality («Hageler Alf (antaŭa nomo: Johnsen), norvego.»); a mention elsewhere is not
     an entry;
  3. a biography in Nia diligenta kolegaro (Aleksander Korĵenkov and Halina Gorecka, 2018), the 200 names of its roster
     (sezonoj.ru, «La nomlisto», sources/born-digital-text/korzhenkov-sezonoj-2018-02-ndk-4.txt);
  4. a year in Javier Alcalde's «La esperantisto de la jaro (1887–1997)» (2017), the year list as the Esperanto Wikipedia
     gives it (esperantisto-de-la-jaro-cross-ref-2026-08-31.md, section (a)).

A name matches by its surname (folded: no accents, lower case; a particle «de», «van», «von», «da» kept and dropped both) and
then its first forename's initial. A surname that matches with another forename (Alcalde's Aleksandr Postnikov for Feodor;
Jozefo Wasniewski), or more than one entry, is «?» and goes to the review list for the editor; so is an EdE head found by
the surname alone. The other names the card gives in brackets («Kabe», «Leopold Blumental», «naskita Cederblad») are tried
too.

    tools/eminenteco.py TAG        writes bingo-card/EMINENTECO-TAG.tsv and bingo-card/EMINENTECO-REVIEW-TAG.md

Read-only on everything else. Ezri, 2026-11-17."""
import csv, glob, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(HERE), "published", "heterophony-resources", "geniza")
CARD = os.path.join(G, "bingo-card")
EDE = os.path.join(G, "sources", "ocr-preferred", "ENCIKLOPEDIO_DE_ESPERANTO_1933_.txt")
NDK = os.path.join(G, "sources", "born-digital-text", "korzhenkov-sezonoj-2018-02-ndk-4.txt")
ALC = os.path.join(G, "esperantisto-de-la-jaro-cross-ref-2026-08-31.md")
WIKI = os.path.join(CARD, "EOWIKI-BIRTHS-DEATHS-2026-11-08b.tsv")
# 5. THE HUNDRED OF LITERATURA FOIRO 2002 (2026-12-07, Miles; the editor 21:1x
#): «Pretas jam la listo», LF 195, pp. 11-14, names only (bingo-card/LF2002-CENT-EMINENTULOJ-2026-12-07.tsv). ✓ one
# of the hundred; ◦ only among the names of the margin, «estos menciitaj kadre de alies biogramoj»; ✗ neither
LF2002 = os.path.join(CARD, "LF2002-CENT-EMINENTULOJ-2026-12-07.tsv")
PART = {"de", "van", "von", "da", "e", "d", "der", "la", "le", "di"}


def fold(s):
    s = unicodedata.normalize("NFD", s.replace("ø", "o").replace("Ø", "O").replace("þ", "th").replace("Þ", "Th").replace("ł", "l"))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z ]+", " ", s.replace("'", "").replace("’", "")).split()


def card_people():
    vs = sorted({re.search(r"bingo-card-v(\d+(?:\.\d+)*)\.csv$", f).group(1) for f in glob.glob(os.path.join(CARD, "bingo-card-v*.csv"))
                 if re.search(r"bingo-card-v[\d.]+\.csv$", f)}, key=lambda v: [int(x) for x in v.split(".")])
    v = vs[-1]
    out = []
    # every part of the card (2026-12-07, Miles): the three first, then any part added since (NDK's eminentuloj, -ndk.csv, from
    # v1.0.7, were left out until now, so Hankel, Lorenz, Postnikov and the rest had no row and no box line)
    extra = sorted({re.search(rf"bingo-card-v{re.escape(v)}(-[a-z0-9]+)\.csv$", f).group(1) for f in glob.glob(os.path.join(CARD, f"bingo-card-v{v}-*.csv"))
                    if re.search(rf"bingo-card-v{re.escape(v)}(-[a-z0-9]+)\.csv$", f)} - {"-supplement", "-lk1905"})
    for part in ["", "-supplement", "-lk1905"] + extra:
        for r in csv.DictReader(open(os.path.join(CARD, f"bingo-card-v{v}{part}.csv"), encoding="utf-8")):
            out.append(r)
    return v, out


def names_of(full, stem=""):
    """the card's name and the other names it gives: [(forename tokens, surname tokens)]; the stem's words too where they
    stand inside the name (a double surname: «Vicente Inglada Ors» under inglada, «Luis Enrique Sepúlveda Cuadra» under
    sepulveda)"""
    full = full.strip()
    alts = re.findall(r"\(([^)]*)\)", full) + re.findall(r",\s*naskita\s+(.+)$", full)
    main = re.sub(r"\([^)]*\)|,\s*naskita.*$", "", full).strip()
    res = []
    for n in [main] + alts:
        t = fold(n)
        if not t: continue
        i = len(t) - 1
        while i > 0 and t[i - 1] in PART: i -= 1
        res.append((t[:i], t[i:]))
        if len(t[i:]) > 1 and t[i] in PART: res.append((t[:i], t[i + 1:]))   # «de beaufront» and «beaufront»
    st, mt = fold(stem.replace("-", " ")), fold(main)
    for k in range(len(mt) - len(st) + 1):
        if st and k > 0 and mt[k:k + len(st)] == st and (mt[:k], st) not in res: res.append((mt[:k], st))
    # a single-word other name (Kabe, a surname) also stands alone, and «naskita Cederblad» with the main forenames
    if alts:
        f0 = res[0][0]
        res += [(f0, s) for f, s in res[1:] if not f]
    return res


RANK = {"ok": 0, "near": 1, "surname": 2, "forename": 3}


def fn_cmp(fn, efn):
    """our forenames against the entry's: 'ok' (the same, or an initial that agrees), 'near' (the same initial, the names
    differ: Theodor and Teodor, Fjodor and Feodor, or two people), 'forename' (another initial), 'surname' (no forename
    on one side)"""
    if not fn or not efn: return "ok" if not fn and not efn else "surname"
    a, b = fn[0], efn[0]
    if a[0] != b[0]: return "forename"
    return "ok" if len(a) == 1 or len(b) == 1 or a[:3] == b[:3] else "near"


def match(entries, people_names):
    """entries [(label, folded tokens)]: those whose last tokens are a surname of ours: [(label, how)]"""
    hits = []
    for lab, t in entries:
        hows = [fn_cmp(fn, [x for x in t[:-len(sn)] if x not in PART]) for fn, sn in people_names if len(t) >= len(sn) and t[-len(sn):] == sn]
        if hows: hits.append((lab, min(hows, key=RANK.get)))
    return hits


def ndk_entries():
    out = []
    for l in open(NDK, encoding="utf-8").read().split("\n"):
        if l.startswith("===") or len(l) > 400 or not l.strip(): continue
        for n in l.split(","):
            n = re.sub(r"^[A-ZČŠŽĈĜĤĴŜŬŻ] (?=\S)", "", n.strip())   # a section's letter run into its first name («U Dreves Uitterdijk»)
            if n and n not in ("Halina Gorecka", "Aleksander Korĵenkov"): out.append((n, fold(n)))
    return out


def alcalde_entries():
    s = open(ALC, encoding="utf-8").read()
    a = s.index("## (a)"); b = s.index("```", s.index("```", a) + 3)
    out = []
    for l in s[s.index("```", a) + 3:b].split("\n"):
        m = re.match(r"(\d{4}) — (.+)", l.strip())
        if m:
            for n in re.split(r",\s*", m.group(2)):
                out.append((f"{m.group(1)}: {n.strip()}", fold(n)))
    return out


def lf2002_entries():
    """the hundred and the margin's names: two lists [(label, folded tokens)]"""
    lst, mar = [], []
    for l in open(LF2002, encoding="utf-8"):
        if l.startswith(("#", "n\t")) or not l.strip(): continue
        n, kind, page, printed, m = l.rstrip("\n").split("\t")
        (lst if kind == "listo" else mar).append((f"{printed} (p. {page})" if kind == "listo" else f"{m} (marĝeno, p. {page})", fold(m)))
    return lst, mar


def ede_heads():
    """[(«PDF p, l. n: opening words», head)] for every line that looks like an entry head: a capital at the start, and within
    its first 160 characters (the line and the next: a head may wrap, and a forename's initial «B.» or «Ors.» may come before
    the comma) a comma and then a word in -o, the nationality («, svedo», «, franca kanadano», «, (ps. Z. Adam), polo»)"""
    L = open(EDE, encoding="utf-8").read().split("\n")
    out, page = [], "?"
    for i, l in enumerate(L, 1):
        m = re.match(r"=== page (\d+) ===", l)
        if m: page = m.group(1); continue
        if not l[:1].isupper(): continue
        w = (l + " " + (L[i] if i < len(L) else ""))[:160]
        # the nationality after the first comma, or after one or two short segments («, ps. de adv. Leopold Blumental, polo»;
        # «, (ps.: Luensecua; Luiso Vidinte), ĉiliano»)
        wb = re.sub(r"\([^)]*\)", "()", w)   # a colon or comma inside brackets («(antaŭa nomo: Johnsen)») is no break
        if not re.match(r"[^,:]{1,90},(?:[^,]{0,60},){0,2}\s*(?:\(\),?\s*)?(?:[a-zĉĝĥĵŝŭ-]+[ao]\s+)?[a-zĉĝĥĵŝŭ-]+o[jn]?\b", wb): continue
        out.append((f"PDF {page}, l. {i}: {l[:70].strip()}", w))
    return out


# HEADS READ BY HAND (2026-11-17, Ezri, grep of the text): entries whose head the rule above cannot see
EDE_EXTRA = {"zamenhof": 38241,         # «Zamenhof Ludoviko Lazaro: Vivo.»: a head with a colon, no nationality
             "cederblad": 33382,        # «Thisell, nask. Cederblad Hilda, svedino.»: her married name first
             "van-melckebeke": 21779,   # «Melckebeke van, belgo, d-ro.»: the particle after the surname
             "zabilon-d-her": 38152,    # «Zabilon D’her Ranfaing (zabilong-der) Jeanne (ps. Evidino), francino»
             "hoveler": 13305,          # «Hovefer Flerbert F. (plumnomo: E. Ĉefeĉ …»: OCR, two letters off
             "junck": 16050,            # «Junek (naskiĝinta Bílek) Rosa»: OCR
             "peltier": 26126}          # «Pehier (peltje) Emile franco, katolika pastro»: OCR, the pronunciation confirms


def ede_label(n):
    """«PDF p, l. n: opening words» for line n of the text"""
    L = open(EDE, encoding="utf-8").read().split("\n")
    page = next((m.group(1) for l in reversed(L[:n]) for m in [re.match(r"=== page (\d+) ===", l)] if m), "?")
    return f"PDF {page}, l. {n}: {L[n - 1][:70].strip()}"


def lev1(a, b):
    """a and b differ by at most one letter (an OCR slip in a long surname: «Skeel-Giorlin»)"""
    if abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) <= 1
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:k] + t[k + 1:] == s for k in range(len(t)))


def ede_match(heads, people_names):
    """an entry head opening with a surname of ours, then forenames before the first comma (the other words of our name
    left aside: «Inglada Ors. Vicente»); a head with no forename counts only where its brackets give another name of ours
    («Kabe (d-ro Kazimierz Bein), polo»); a surname one letter off (OCR) only with the forename agreeing, as «near»"""
    ours = {x for fn, sn in people_names for x in sn}
    hits = []
    for lab, head in heads:
        first = head.split(",")[0]
        brk = fold(" ".join(re.findall(r"\(([^)]*)\)", first)))
        t = fold(re.sub(r"\([^)]*\)", " ", first))
        hows = []
        for fn, sn in people_names:
            if not t: break
            exact = t[:len(sn)] == sn
            near = not exact and len("".join(sn)) >= 6 and len(t) >= len(sn) and lev1("".join(t[:len(sn)]), "".join(sn))
            if not (exact or near): continue
            rest = [x for x in t[len(sn):] if x not in PART and x not in ours]
            if not rest:
                if any(s[-1] in brk for f, s in people_names if s != sn) or not fn: hows.append("ok")
                continue
            how = fn_cmp(fn, rest)
            if near and how != "ok": continue
            hows.append("near" if near else how)
        if hows: hits.append((lab, min(hows, key=RANK.get)))
    return hits


def verdict(hits, taken):
    """✓ one entry matched; ✗ none, or only entries under another forename or another card person's; ? to judge.
    taken: the entries another card person matched outright (Charles Lemaire's year is not René Lemaire's)."""
    hits = [h for h in hits if not (h[1] != "ok" and h[0] in taken)]
    ok = [h for h in hits if h[1] == "ok"]
    # one name under several years (Grabowski, 1889 and 1918): one ✓ with them all
    if len(ok) > 1 and len({re.sub(r"^\d{4}: ", "", l) for l, _ in ok}) == 1: ok = [("; ".join(l for l, _ in ok), "ok")]; hits = ok + [h for h in hits if h[1] != "ok"]
    others = [h for h in hits if h[1] in ("near", "surname")]
    if len(ok) == 1: return "✓", ok[0][0], ("others under the surname: " + "; ".join(f"{l} ({w})" for l, w in others)) if others else ""
    if not hits: return "✗", "", ""
    if all(w == "forename" for _, w in hits): return "✗", "", "under the surname, another forename: " + "; ".join(l for l, _ in hits)
    return "?", "; ".join(f"{l} ({w})" for l, w in hits), "to judge"


# JUDGED BY HAND (Ezri, 2026-11-17, each read in its list; the doubtful matches of the first runs): (stem, list) → (mark, what)
JUDGED = {
    ("zamenhof", "alcalde"): ("✗", "not named; the list's Zamenhofs are Lidja (1941) and Louis-Christophe Zaleski-Zamenhof (1987)"),
    ("moscheles", "ede"): ("✓", "PDF 649, l. 22451: Moscheles (moŝeliz) Fetix Stone, anglo, portretpentristo (OCR «Fetix»)"),
    ("simon", "ede"): ("✓", "PDF 854, l. 29404: Simon Otto, aŭstro-germano, prof. por matematiko kaj fiziko (l. 62 is the list of contributors)"),
    ("barthel", "ede"): ("✗", "not his: «Bartel Karl, aŭstriano … Nask. 5 febr. 1892 en Graz» (PDF 63, l. 2078); the card's Karl Barthel, Germany, * 1875"),
    ("costa-e-almeida", "ede"): ("✗", "not his: «Almeida Martins d' Bernardino» (PDF 24, l. 728) is another man"),
    ("blumenthal", "ede"): ("✓", "PDF 76, l. 2540: Belmont Leo, ps. de adv. Leopold Blumental, polo (l. 3199 «Blumental Leopold, v. Belmont» the cross-reference)"),
    ("kofman", "ede"): ("✓", "PDF 489, l. 17061: Koffman A., ruso, librotenisto en Odessa (the card's Abram Kofmann of Odessa)"),
    ("gernet", "ede"): ("✓", "PDF 326, l. 11618: Gerrnet Vladimir, ruso, kemiisto (OCR «Gerrnet»)"),
    ("skeel-giorling", "ede"): ("✓", "PDF 859, l. 29561: Skeel-Giorlin Frederik, dano, lingvisto (OCR «Giorlin»)"),
    # (Miles, 2026-12-07: the list prints his forenames the other way round; Lidja is the other Zamenhof of the hundred)
    ("zamenhof", "lf2002"): ("✓", "Lazaro Ludoviko Zamenhof (p. 14)"),
    # (Miles, 2026-12-07, the NDK part read for the first time: Lorenz's head prints «Fr. Vladimir», the author of the first
    # Czech textbook, he; Stamatiadis's PDF 3 is the list of contributors, his entry PDF 871)
    ("f-v-lorenz", "ede"): ("✓", "PDF 603, l. 20920: Lorenz Fr. Vladimir, ĉeĥo, laboristo. Aŭtoro de la unua ĉeĥa E-lernolibro"),
    ("stamatiadis", "ede"): ("✓", "PDF 871, l. 29944: Stamatiadis Anakreon, d-ro, greko, kuracisto-patologo"),
}

# READ IN THE DUMP BY HAND: a person the Wikipedia table lacks (added to the card after it was made)
WIKI_EXTRA = {"zakrzewski": "Adam Zakrzewski"}   # 2026-11-17, the dump's page «Adam Zakrzewski», the scientist and Esperantist


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else sys.exit("tools/eminenteco.py TAG")
    tsv = os.path.join(CARD, f"EMINENTECO-{tag}.tsv"); md = os.path.join(CARD, f"EMINENTECO-REVIEW-{tag}.md")
    for p in (tsv, md):
        if os.path.exists(p): sys.exit(f"{p} exists: a new tag")
    v, people = card_people()
    wiki = {r["stem"]: r for r in csv.DictReader(open(WIKI, encoding="utf-8"), delimiter="\t")}
    nd, al, ed = ndk_entries(), alcalde_entries(), ede_heads()
    lf, lfm = lf2002_entries()
    rows, review = [], []
    found = {}   # by the row's place on the card: two people share the stem «lemaire»
    for i, r in enumerate(people):
        pn = names_of(r["full_name"], r["stem"])
        found[i] = {"ede": [(ede_label(EDE_EXTRA[r["stem"]]) + " (read by hand)", "ok")] if r["stem"] in EDE_EXTRA else ede_match(ed, pn),
                    "ndk": match(nd, pn), "alcalde": match(al, pn), "lf2002": match(lf, pn), "lf2002m": match(lfm, pn)}
    for i, r in enumerate(people):
        st, nm = r["stem"], r["full_name"]
        w = wiki.get(st)
        if w is None and st in WIKI_EXTRA: wv = ("✓", WIKI_EXTRA[st], "read in the dump by hand (WIKI_EXTRA)")
        elif w is None: wv = ("?", "", "not in the Wikipedia table")
        elif not w["article"] or re.match(r"(Ĝermolisto|Listo)\b", w["article"]): wv = ("✗", w["article"], "a list article" if w["article"] else "")
        else: wv = ("✓", w["article"], "")
        cols = {"eowiki": wv}
        for k in ("ede", "ndk", "alcalde", "lf2002", "lf2002m"):
            taken = {l for j, f in found.items() if j != i for l, how in f[k] if how == "ok"}
            cols[k] = verdict(found[i][k], taken)
            if (st, k) in JUDGED: cols[k] = JUDGED[(st, k)] + ("",)
        # the margin only where the hundred give no ✓ and nothing to judge: «◦»
        m = cols.pop("lf2002m")
        if cols["lf2002"][0] == "✗" and m[0] == "✓": cols["lf2002"] = ("◦", m[1], m[2])
        elif cols["lf2002"][0] == "✗" and m[0] == "?": cols["lf2002"] = ("?", m[1], "in the margin: " + (m[2] or "to judge"))
        rows.append([st, nm] + [x for k in ("eowiki", "ede", "ndk", "alcalde", "lf2002") for x in cols[k][:2]])
        for k in cols:
            if cols[k][0] == "?" or cols[k][2]: review.append((st, nm, k, cols[k]))
    hdr = (f"# The five earlier marks of eminence of the bingo card's people (card v{v}, every part), tools/eminenteco.py {tag}: the Esperanto "
           "Wikipedia (dump of 2026-10-01), the Enciklopedio de Esperanto (1933), Nia diligenta kolegaro (2018), Alcalde's «La "
           "esperantisto de la jaro (1887–1997)» (2017), the hundred of Literatura Foiro 195 (2002; ◦ = only in its margin). "
           "✓ found, ✗ not, ? to judge (bingo-card/EMINENTECO-REVIEW-"
           f"{tag}.md); each with what was found. The editor, 2026-11-17: a person’s not appearing in the sources also tells us something.\n")
    with open(tsv, "w", encoding="utf-8") as f:
        f.write(hdr + "\t".join(["stem", "card_name", "eowiki", "eowiki_article", "ede", "ede_head", "ndk", "ndk_name", "alcalde", "alcalde_year", "lf2002", "lf2002_name"]) + "\n")
        for x in rows: f.write("\t".join(x) + "\n")
    names = {"eowiki": "Esperanto Wikipedia", "ede": "Enciklopedio de Esperanto", "ndk": "Nia diligenta kolegaro", "alcalde": "Alcalde", "lf2002": "Literatura Foiro 2002"}
    with open(md, "w", encoding="utf-8") as f:
        f.write(f"# The marks of eminence to judge ({tag})\n\n`[tools/eminenteco.py {tag}; the table bingo-card/EMINENTECO-{tag}.tsv]`\n\n"
                "Each a match by surname that the forename does not settle, or a second entry under the surname. One a line: the "
                "person, the list, what was found.\n\n")
        for st, nm, k, (m, what, why) in review:
            f.write(f"- **{nm}** ({st}) · {names[k]} · {m} · {what}{' · ' + why if why else ''}\n")
    c = {k: {} for k in ("eowiki", "ede", "ndk", "alcalde", "lf2002")}
    for x in rows:
        for k, i in (("eowiki", 2), ("ede", 4), ("ndk", 6), ("alcalde", 8), ("lf2002", 10)): c[k][x[i]] = c[k].get(x[i], 0) + 1
    print(len(rows), "people;", "; ".join(f"{k} {c[k]}" for k in c), ";", len(review), "to review")


if __name__ == "__main__":
    main()
