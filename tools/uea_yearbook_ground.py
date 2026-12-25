"""uea_yearbook_ground.py: NO YEARBOOK VOUCHES FOR ANOTHER (Garak, 2026-12-22; the editor 18:3x). For the delegates of cupels 32 and 33a.

The join lets a town, a forename or initials bear a person out by any line of the profile but the same volume's own: so a wrong join of 1945,
once harvested, bears out 1946 «laŭ la urbo», and so on for twenty years (J. Pion of Sartrouville, joined in 1946 on «J.» alone). Read one by one
(dowse/uea-jarlibro-1920-1946/YEARBOOK-CIRCLE-READING-2026-12-22: 198 people), such joins were 117 right, 55 wrong, 26 undecided.
Here a profile's EVIDENCE is every line but those the yearbook tools joined themselves (UEA and IEL, 1920–1964), save where a hand or a reader stood them. A join by the town, a forename or two or more initials is GROUNDED where that evidence bears the same thing out. One that is not
stands only with a second sign (uea33_second_sign.py's rule, on the evidence alone) or on a reading by hand; else it is held.
A join on ONE initial is not judged here (uea33_second_sign.py, uea32_second_sign.py), nor the triage's joins by a forename."""
import csv, glob, importlib.util, os, re
_s = importlib.util.spec_from_file_location("uea33_second_sign_ground", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uea33_second_sign.py")); S2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(S2)   # a copy of its own: its profiles are read as evidence
TOOL = re.compile(r"⟦identigo: .+?, laŭ (.+?) en la profilo⟧"); YB = re.compile(r"· (?:uea|iel)-jarlibro-19(?:[2-6]\d|7[0-4])[\w-]*, PDF")
HANDY = ("mana legado", "la legilo"); HELD = "held: nur aliaj jaroj de la jarlibro, sen dua signo"
ADDRESS = re.compile(r"\d|(?i:po[sŝ]t\W?[cĉ]ek|\btel\b|\bstr)")
LINE = re.compile(r"-jarlibro-(19\d\d)[\w-]*, PDF (\d+)"); NAME = re.compile(r"^- \$\$\$ .+? \$\$\$ .*?\} · (.+?) (?:estas|loĝas|havas) ")
_RULED = None
def ruled():
    """{(stem, year, PDF): «sama» or not}: the persons read one by one (held-tool-rulings-*-legita.tsv of both cupels; OJ_LEGITA names a folder of staged ones)."""
    global _RULED
    if _RULED is None:
        _RULED = {}
        for d in (os.path.join(S2.G, "dowse", "uea-jarlibro-1920-1946"), os.path.join(S2.G, "dowse", "uea-jarlibro-1947-1964"), os.path.join(S2.G, "dowse", "uea-jarlibro-1946-1974"), os.environ.get("OJ_LEGITA", "")):
            for f in sorted(glob.glob(os.path.join(d, "held-tool-rulings-*-legita.tsv"))) if d else []:
                for r in csv.DictReader((l for l in open(f, encoding="utf-8") if not l.startswith("#")), delimiter="\t"): _RULED[(r["stem"], r["year"], r["pdf"])] = r["ruling"] == "sama" and not r["why"].endswith("❓")   # a doubted «sama» is no evidence
    return _RULED
_raw, _STRICT, _SOLID, _MEMO = S2.prof, {}, {}, {}
def info(x): m = TOOL.search(x[5]); return (m[1] if m and YB.search(x[5]) else None), LINE.search(x[5])
def strict(stem):
    """The profile, the lines that are no evidence marked weak: what a yearbook tool joined itself counts only where a hand or a reader stood it.
    A tool's own second sign makes no line evidence for another (counted 2026-12-22: 4 rows' difference)."""
    if stem not in _STRICT:
        out = []
        for x in _raw(stem):
            how, q = info(x); rl = ruled().get((stem, q[1], q[2])) if how is not None and q else None
            ok = rl is not False and (how is None or rl or how.startswith(HANDY) or "⟦dua signo: legita" in x[5] or "⟦dua signo: mana" in x[5])
            out.append((*x[:4], x[4] if ok and how is None else not ok, x[5]))
        _STRICT[stem] = out
    return _STRICT[stem]
def solid(stem):
    """The same for the second sign: a yearbook tool's line counts also where its own join is grounded, never one ruled off nor one on an initial."""
    if stem not in _SOLID:
        out = []
        for r, x in zip(_raw(stem), strict(stem)):
            if x[4] and not r[4]:
                how, q = info(x); nm = NAME.search(x[5]); off = q and ruled().get((stem, q[1], q[2])) is False
                if how is not None and nm and not off and grounded(stem, nm[1], how): x = (*x[:4], False, x[5])
            out.append(x)
        _SOLID[stem] = out
    return _SOLID[stem]
S2.prof = solid
def grounded(stem, name, how):
    k = (stem, how, name if how.startswith("la inicialoj") else "")
    if k not in _MEMO: _MEMO[k] = _grounded(stem, name, how)
    return _MEMO[k]
def _grounded(stem, name, how):
    if how.startswith(("la urbo ", "la adreso")):
        form = (re.search(r"skribas «([^»]+)»", how) or [0, how[8:].split(", k")[0].strip(" ,")])[1]; rx = re.compile(r"(?<!\w)" + re.escape(form) + r"(?!\w)", re.I)
        return any(rx.search(x[5]) for x in strict(stem) if not x[4])
    if how.startswith("la persona nomo"):
        w = re.compile(r"\b" + re.escape(how.split()[3].strip(",")) + r"\b", re.I); return any(w.search(x[1]) for x in strict(stem) if not x[4])
    if how.startswith("la inicialoj"):
        P = S2.split_printed(name, stem)[0]; return any(S2.compatible(P, g) and len(g) >= 2 for x in strict(stem) if not x[4] for g, _f in x[2])
    return True
def one_initial(how): return how.startswith("la inicialoj") and len(re.findall(r"[^\W\d_]+", how.replace("la inicialoj", ""))) == 1
# A JOIN ON A FULL FORENAME ALONE (cupels 32 and 33a; Garak, 2026-12-22; Ezri 20:54 with two additions, the editor's yes 20:55). The blind 40
# (dowse/uea-jarlibro-1920-1946/FORENAME-JOINS-BLIND-2026-12-22): 29 right, 3 wrong, 8 undecided; the wrong ones among common surnames
# and where a part of the surname had passed for the forename. So:
#   (1) where the profile shows three or more different forenames, the town, the address, a trade or a second sign must agree too;
#   (2) a part of the surname is no forename («J. Martins de Souza»): the join then rests on the initial and wants the same, whatever the profile
#       shows; a double surname that stands whole in the profile's own name («Fiol Paredes») is the surname, and stands;
#   (3) of a Spanish name the first surname decides («José Peris López» is no López), unless a line of the profile prints it too;
#   (4) teacher, merchant, clerk and the like are no sign by themselves (Wilhelm Ostwald, teacher of Naumburg, is not the chemist).
# A yearbook line a tool joined is no evidence here (strict): the same person's own series would vouch for itself.
FORE1 = "held: plena antaŭnomo, sen dua signo"; FORE2 = "held: parto de la familia nomo, sen dua signo"; FORE3 = "held: la unua familia nomo estas alia"
SURPART = set("gomes rodrigues martins garcia ferreira carvalho faria abreu alves regulo coelho souza teixeira correia marques azeredo conterno fiol moreno azorin serra costa porta acien".split())   # read one by one, 2026-12-22; Moy, Ilmari, Modesto, Valpy, Alberto are names
HISPANA = re.compile(r"(?i)hispan|argentin|meksik|[ĉc]ili[oe]?|kolombi|\bkub[oa]|urugvaj|\bperu|venezuel|bolivi|kostarik|gvatemal|ekvador|paragvaj|maroko")
HISPFORE = set("jose jos juan maria manuel luis antonio carlos francisco pedro miguel angel rafael ramon jaime jaume joaquin vicente enrique fernando alberto alfredo andres julio julian emilio eduardo ernesto felipe federico gabriel ignacio jesus jorge mariano pablo ricardo roberto salvador santiago tomas victor celio hugo domingo agustin alejandro alfonso arturo augusto benito bernardo cesar daniel david diego esteban eugenio felix german gonzalo guillermo gregorio isidro javier leon lorenzo marcelino marcos mario martin mateo narciso nicolas octavio oscar pascual raimundo rodolfo sebastian simon teodoro valentin".split())
def forename_only(how): return how.startswith("la persona nomo") or how.startswith("la ilo") and "antaŭnomo" in how
def forename_rule(stem, name, year, how, rest, country, town, field=""):
    """(the held verdict or '', the note) for a join that rests on a full forename."""
    giv, extra, _p = S2.split_printed(name, stem); sw = stem.split("-"); extra = [x for x in extra if x not in S2.PART]; L = strict(stem)
    m = re.match(r"la persona nomo ([^\s,]+)", how); x = S2.fold(m[1]) if m else ""
    whole = len([w for w in sw if w not in S2.PART]) >= 2 and all(w in {S2.fold(q) for q in re.findall(r"[^\W\d_]+", name)} for w in sw if w not in S2.PART)
    if HISPANA.search(country or "") and not whole:
        full = [S2.fold(w[0]) for w in giv if not w[1] and not S2.TIT.match(w[0])]; san = [i for i, w in enumerate(full) if w in ("san", "santa")]
        first = [w for i, w in enumerate(full) if (i or len(giv) > len(full)) and len(w) >= 4 and (w not in HISPFORE or i - 1 in san) and not w.startswith("jos")] + [w for w in extra if w in SURPART or w not in S2.FORE]
        if first and not any(re.search(r"\b" + re.escape(first[-1]) + r"\W+(?:y\W+|de\W+la\W+|de\W+)?" + re.escape(sw[-1]), S2.fold(ln[1])) for ln in L if not ln[4]): return FORE3, ""
        giv = [w for w in giv if S2.fold(w[0]) not in first] or giv
    part = x in SURPART and x not in sw
    n = len({S2.fold(g[0][0])[:3] for ln in L for g, _f in ln[2] if g and not g[0][1] and len(g[0][0]) >= 3 and S2.fold(g[0][0]) in S2.FORE})
    if whole or not part and n < 3: return "", ""
    trade = " | ".join(q for q in re.split(r"\s\|\s", rest) if not ADDRESS.search(q)); own = S2.jobs(trade + " | " + field, S2.JOBS); fem = bool(S2.FEMRX.search(name))
    C = [ln for ln in L if not ln[4] and any(S2.compatible(giv, g) and f <= fem for g, f in ln[2]) and all(e in S2.fold(ln[1]) for e in extra if e in SURPART)]
    tw = " ".join(re.findall(r"[a-z]+", S2.fold(re.sub(r"\(.*?\)", " ", town))))
    if len(tw) >= 4:
        for ln in C:
            if re.search(r"\b" + re.escape(tw) + r"\b", re.sub(r"[^a-z]+", " ", S2.fold(ln[1]))): return "", f"; ⟦dua signo: la urbo ({ln[0] or 'sen dato'})⟧"
    ws = {w for q in re.split(r"\s\|\s", rest) if re.search(r"\d", q) for w in re.findall(r"[a-z]{5,}", S2.fold(q))} - set(re.findall(r"[a-z]{5,}", S2.fold(town))) - STREETS
    for ln in C:
        body = S2.fold(ln[5].split(" · 📣")[0])
        for q in re.split(r"\s\|\s", rest):   # the street and its number together
            num = re.search(r"(?<!\d)\d{1,4}(?!\d)", q)
            if num and any(w in ws and re.search(r"\b" + w, body) for w in re.findall(r"[a-z]{5,}", S2.fold(q))) and re.search(r"(?<!\d)" + num[0] + r"(?!\d)", body): return "", f"; ⟦dua signo: la adreso ({ln[0] or 'sen dato'})⟧"
    for ln in C:
        k = own & S2.jobs(ln[1], S2.JOBS)
        if k and (not ln[0] or abs(ln[0] - int(year)) <= 45): return "", f"; ⟦dua signo: la metio ({S2.JOBNAME.get(sorted(k)[0], sorted(k)[0])}, {ln[0] or 'sen dato'})⟧"
    was, S2.prof = S2.prof, strict
    try: keep, why = S2.sign(stem, name, year, country, trade, field)
    finally: S2.prof = was
    if keep and re.match(r"la metio \((?:instruado|komerco|oficisto|studento|industrio|laboristo),", why) and n >= 5: keep = False   # a common trade and a big country tie nobody down among so many bearers
    return ("", f"; ⟦dua signo: {why}⟧") if keep else (FORE2 if part else FORE1, "")
STREETS = set("esperanto esperantostr esperantostrasse esperantolaan zamenhof zamenhofstr zamenhofstrasse zamenhofa strasse street avenue ulica platz straat calle boulevard gatan square place corso viale piazza saint sankt".split())
def judge(stem, name, year, how, rest, country, field="", hand="", town=""):
    """(the held verdict or '', the note for the line's brackets). HAND: the reason of a «sama» by hand on this row, which stands."""
    if hand.startswith("legita de legilo") and not how.startswith(HANDY): return "", f"; ⟦dua signo: {hand}⟧"   # the line says that a reader stood it
    if forename_only(how) and not hand:
        v, s = forename_rule(stem, name, year, how, rest, country, town, field)
        if v or s: return v, s
    if how.startswith(HANDY) or how.startswith("la ilo") or one_initial(how) or hand or grounded(stem, name, how): return "", ""
    trade = " | ".join(x for x in re.split(r"\s\|\s", rest) if not ADDRESS.search(x))   # never from an address, a telephone or a postal account
    keep, why = S2.sign(stem, name, year, country, trade, field)
    return ("", f"; ⟦dua signo: {why}⟧") if keep else (HELD, "")
