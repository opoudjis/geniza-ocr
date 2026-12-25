"""uea33_second_sign.py: THE SECOND SIGN of cupel 33a (Garak, 2026-12-22; the editor 14:4x, 14:5x approved to the rule without undated lines;
Ezri 14:55 accepts it).

A 33a join that rests on ONE initial alone («laŭ la inicialoj X.») stands only where a line of the profile whose given names fit ALL the printed
ones (and the sex) agrees in a second thing: a trade; a common trade with the country; or the country within 25 years, no surname
the profile shows with five or more forenames. Else the row is held «nur unu inicialo, sen dua signo». Rows Ezri read or stood keep their join.
Lines a tool itself joined on an initial are no evidence. Measured by blind 40s: one initial alone 14 right, 11 wrong, 10 undecided of 35
(dowse/uea-jarlibro-1947-1964/INITIALS-BLIND-2026-12-22c33af); with this rule 28, 0, 4 of 32 (INITIALS-BLIND-2026-12-22-SIGN).
Read by the five list tools in their 33a branch only; cupel 32 never loads it."""
import collections, csv, glob, importlib.util, os, re, sys, unicodedata
csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "tools") + "/"
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza") + "/"
FORENAMES = next(f for f in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "SECOND-SIGN-FORENAMES-2026-12-22.txt"), G + "dowse/uea-jarlibro-1947-1964/SECOND-SIGN-FORENAMES-2026-12-22.txt") if os.path.exists(f))
_a = sys.argv; sys.argv = ["x"]; sys.path.insert(0, T)
import gazetteer as GZ
sys.argv = _a
def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().replace("ł", "l").replace("ø", "o").replace("ß", "ss").replace("æ", "ae")
FEM = r"F-?\s?[ie]*ino|S-?\s?ino|D-?r-?ino|Fraŭlino|Sinjorino|Mrs|Miss|Mme|Mlle|Frau|Fräulein|Frl|Fru|Frk|Mevr|Mej|Sra|Srta|Pani"
MAS = r"S-?ro|Sinjoro|Mr|Herr|Hr|Monsieur|Sr|Pan"
TIT = re.compile(rf"^(?:{FEM}|{MAS}|D-?ro|Doktoro|Dr|Prof|Profesoro|Inĝ|Ing|Pastro|Pastoro|Abato|Rev|Kapitano|Kolonelo|Majoro|Ĝeneralo|Direktoro|Barono|Grafo|Frato|Patro|Sac|Mag|Lic|Dipl)$", re.I)
FEMRX = re.compile(rf"(?:^|\s)(?:{FEM})\b", re.I)
PART = {"de", "da", "do", "dos", "das", "di", "du", "del", "della", "van", "von", "der", "den", "ten", "ter", "la", "le", "y", "e", "af", "av", "zu", "te", "vd"}
def toks(s):
    """The words of a name, titles out: [(word, is it an initial or abbreviation)]."""
    out = []
    for w in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*\.?", s):
        b = w.rstrip(".")
        if TIT.match(b) and not (len(b) <= 2 and w.endswith(".")): continue
        out.append((b, len(b) <= 1 or w.endswith(".") or (len(b) <= 2 and fold(b) not in PART)))
    return out
def split_printed(name, stem):
    """(given words, extra surname words, particles) of the printed name, by the stem's words."""
    t = toks(re.sub(r"\([^)]*\)?", " ", name)); sw = stem.split("-")
    i = next((k for k in range(len(t) - 1, -1, -1) if fold(t[k][0]) == sw[-1] or fold(t[k][0]).split("-")[-1] == sw[-1] or fold(t[k][0]).split("-")[0] == sw[0]), len(t) - 1)
    before = t[:i]; k = 0
    giv, extra, part = [], [], []
    seen_ini = False
    for w, ab in before:
        f = fold(w)
        if f in PART and not (ab and len(f) == 1): part.append(f); continue   # «E.» is an initial
        if f in sw: continue
        if ab: giv.append((w, True)); seen_ini = True
        elif seen_ini or "-" in w and giv: extra.append(f) if not giv or giv[0][1] else giv.append((w, False))
        else: giv.append((w, False))
    whole = fold(t[i][0]) if t else ""
    if "-" in whole and whole != "-".join(sw): extra += [p for p in whole.split("-") if p not in sw]
    return giv, extra, part
def mentions(stem, text):
    """[(given words, woman?)] each mention of the surname in the text, forename first or «Surname, Forename»."""
    sur = stem.split("-")[-1]; out = []
    ws = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[^\W\d_]+(?:[-’'][^\W\d_]+)*\.?", text)]
    for i, (w, a, b) in enumerate(ws):
        if fold(w.rstrip(".")) != sur: continue
        g, fem, j = [], False, i - 1
        while j >= 0 and i - j <= 6:
            v, va, vb = ws[j]; c = v.rstrip(".")
            if re.search(r"[,;:·()«»|]", text[vb:ws[j + 1][1]]) or not (c[:1].isupper() or fold(c) in PART): break
            if TIT.match(c) and not (len(c) <= 1): fem |= bool(re.fullmatch(FEM, c, re.I)); j -= 1; continue
            if fold(c) not in PART or (len(c) == 1 and c.isupper()): g.insert(0, (c, len(c) <= 1 or v.endswith(".")))
            j -= 1
        if not g and i + 1 < len(ws) and re.match(r"^\s*,\s*$", text[b:ws[i + 1][1]]):
            for v, va, vb in ws[i + 1:i + 5]:
                c = v.rstrip(".")
                if TIT.match(c) and len(c) > 1: fem |= bool(re.fullmatch(FEM, c, re.I)); continue
                if not c[:1].isupper(): break
                g.append((c, len(c) <= 1 or v.endswith(".")))
                if re.match(r"\s*[,;·]", text[vb:]): break
        out.append((g, fem))
    return out
def one(a, b):
    """Two given words compatible: the letter; the abbreviation as far as it goes; two whole names by their first three letters."""
    x, y = fold(a[0]), fold(b[0])
    if not x or not y or x[0] != y[0]: return False
    if a[1] and len(x) <= 1 or b[1] and len(y) <= 1: return True
    n = min(len(x), len(y), 3); return x[:n] == y[:n]
def compatible(P, L):
    if not P or not L: return False
    if not one(P[0], L[0]): return False
    return all(one(a, b) for a, b in zip(P[1:], L[1:]))
JOBS = [("kurac", r"kurac|medicin|dokt[oa]r[oa] de medicino"), ("dent", r"dentist"), ("jur", r"advokat|jurist|juĝist|notari|jura "), ("past", r"pastr|paroĥ|vikari|sacerdot|abat|misi|preĝej|katolik|teolog|kristan|K\.?E\.?L\.?I\b"),
        ("fervoj", r"fervoj"), ("poŝt", r"poŝt(?!karto|kest|ejo \d|a kest)|telegraf|telefonist"), ("bank", r"\bbank"), ("asekur", r"asekur"), ("tajlor", r"tajlor|kudrist|modist"), ("horloĝ", r"horloĝ|juvel|oraĵ"),
        ("inĝenier", r"inĝenier|tekniki?st"), ("arkitekt", r"arkitekt|konstruist"), ("kemi", r"kemi|apotek|farmaci"), ("polic", r"polic"), ("soldat", r"oficiro|kapitan|kolonel|maristo|militist"), ("libro", r"libr(?:ist|ej|otenist|oten)|bibliotek"),
        ("pres", r"presist|kompost|tipograf"), ("ĵurnal", r"ĵurnal|jurnalist|redakt"), ("verk", r"verkist|poet|aŭtor"), ("muzik", r"muzik|orgen|komponist|kantist"), ("pentr", r"pentr|artist|skulpt|desegn|gravur"), ("foto", r"fotograf"),
        ("bak", r"bakist|kukist"), ("ĉarp", r"ĉarpent|meblist|lignaĵ"), ("met", r"serur|forĝ|mekanik|metal|tornist"), ("elektr", r"elektr"), ("agrik", r"agrikultur|bien|terkult|ĝarden|agronom|bred"), ("tekst", r"tekst|teks|ŝpin"), ("blind", r"blind"),
        ("fram", r"framason"), ("templ", r"bontempl|kontraŭalkohol|abstin"), ("aer", r"aeronaŭt|aviad|aviat|flug"), ("filat", r"filatel"), ("ŝak", r"ŝak"), ("fil", r"filozof"), ("astr", r"astronom"), ("vet", r"veterin|bestkurac"), ("matem", r"matematik"), ("geol", r"geolog|minist")]
COMMON = [("instru", r"instru(?!a ĉambro)|lernej|pedagog|profesor|docent"), ("ofic", r"oficist|kontist|librotenist"), ("komerc", r"komerc|negoc|butik|merkat"), ("stud", r"\bstudent|\bstudant"), ("fabrik", r"fabrik|industri|direktor"), ("labor", r"laborist")]
ORG = {"german": "GEA|GEJ|Munken|Berlinan", "nederland": "LEEN|NEA", "franc": "UFE|SFPE|Pariza", "brit": "BEA|SES", "pol": "PEA|AEP", "ital": "IEF|FEI", "hispan": "HEF|HEA", "sved": "SEF|SEU", "dan": "CDEL|KDE", "norveg": "NEL",
       "finn": "EAF", "belg": "BLE|RBLE", "svis": "SES", "aŭstr": "AEA|AEF", "austr": "AEA|AEF", "japan": "JEI", "brazil": "BEL", "portugal": "PEA", "bulgar": "BEA|BES", "jugoslav": "JEL|JEF"}
AMBIG = {"SES", "PEA", "BEA", "AEA"}     # one abbreviation, two countries: no sign
def jobs(t, table): return {k for k, rx in table if re.search(rx, t, re.I)}
ADJ = {"pol": "pol[aeo]n?j?", "german": "german", "franc": "franc", "brit": "brit|angl|skot|kimr", "nederland": "nederland|holand", "ital": "ital", "hispan": "hispan|katalun", "sved": "sved", "dan": r"dan[aeo]n?j?\b", "norveg": "norveg",
       "finn": "finn", "hungar": "hungar", "belg": "belg|flandr|valon", "svis": "svis", "aŭstr": "aŭstr(?!al)", "austr": "aŭstr(?!al)", "japan": "japan", "brazil": "brazil", "portugal": "portugal", "bulgar": "bulgar", "ĉeĥoslovak": "ĉeĥ|bohem|slovak|morav", "cehoslovak": "ĉeĥ|bohem|slovak|morav",
       "jugoslav": "jugoslav|kroat|serb|sloven", "uson": "uson|amerika|EANA|ELNA", "rus": "rus[aeoi]|soveti", "austral": "aŭstral", "argentin": "argentin", "nov zeland": "novzeland|nov-zeland"}
TOWN = collections.defaultdict(set)
for r in csv.DictReader(open(G + "profiles/gazetteer/GAZETTEER-FORMS-2026-12-17l.tsv", encoding="utf-8"), delimiter="\t"):
    if not r["country"]: continue
    for f in (r["printed form"], r["esperanto"], r["national name"]):
        f = fold(f or "").strip()
        if len(f) >= 4: TOWN[f].add(r["country"])
NOTOWN = {"esperanto", "asocio", "instruisto", "delegito", "membro", "grupo", "klubo", "marto", "majo", "junio", "julio", "aprilo", "aŭgusto"}
def countries(l):
    """The modern countries of the towns a line names (after en, el, a comma or in its kind), unambiguous ones only."""
    got = set()
    for w in re.findall(r"(?:\ben|\bel|\bĉe|[,:(;·])\s+((?:[A-ZÀ-ŽĈĜĤĴŜŬ][^\W\d_]+[- ]?){1,3})", l):
        ps = fold(w.strip()).split()
        for n in range(len(ps), 0, -1):
            f = " ".join(ps[:n])
            if f in NOTOWN: break
            if len(TOWN.get(f, ())) == 1: got |= TOWN[f]; break
    return got
FORE = {l.strip() for l in open(FORENAMES, encoding="utf-8") if l.strip() and not l.startswith("#")}
PF = {}
WEAK = re.compile(r"laŭ la inicialoj \S+ en la profilo|la inicialo kongruas")
def prof(stem):
    if stem not in PF:
        L = []
        for l in open(G + f"profiles/{stem}.md", encoding="utf-8"):
            if not l.startswith("- $$$"): continue
            ps = l.split(" · "); y = re.search(r"\*\*[^*]*?\b(1[89]\d\d)\b", ps[0]); body = " · ".join(ps[1:4])
            L.append((int(y.group(1)) if y else 0, body, mentions(stem, body), countries(body), bool(WEAK.search(l)), l))
        PF[stem] = L
    return PF[stem]
def sign(stem, name, year, country, rest, field):
    P, extra, part = split_printed(name, stem); fem = bool(FEMRX.search(name)); y = int(year)
    L = prof(stem); ck = GZ.ckey(country.split(",")[0]); adj = ADJ.get(ck) or ADJ.get(fold(ck)) or (re.escape(ck) if len(ck) >= 4 else None); org = "|".join(o for o in (ORG.get(ck) or ORG.get(fold(ck)) or "").split("|") if o and o not in AMBIG); C = []; allg = set()
    for ln in L:
        for g, f in ln[2]:
            if g and not g[0][1] and fold(g[0][0]) in FORE: allg.add(fold(g[0][0])[:3])
        if ln[4]: continue
        fb = fold(ln[1])
        if extra and not all(e in fb for e in extra): continue
        if [p for p in part if p not in stem.split("-")] and not any(re.search(rf"\b{p}\s+{re.escape(stem.split('-')[-1])}", fb) for p in part): continue
        ok = [(g, f) for g, f in ln[2] if compatible(P, g)]
        if any(g and not compatible(P, g) for g, f in ln[2]) and not ok: continue
        if not ok: continue
        lf = any(f for _g, f in ok) or bool(re.search(r"\b(?:sinjorino|fraŭlino|\w+istino|delegitino|sekretariino)\b", ln[1], re.I))
        if lf != fem and (lf or ln[0]):
            if lf or not re.search(r"ino\b", ln[1]):
                if lf: continue
                if fem: continue
        C.append(ln)
    if not C: return False, "no line with these given names"
    whole = {fold(g[0][0])[:3] for ln in C for g, f in ln[2] if compatible(P, g) and not g[0][1] and len(g[0][0]) >= 3}
    common = len(allg) >= 5; amb = len(whole) >= 2 and P[0][1]
    txt = rest + " | " + field; sj, cj = jobs(txt, JOBS), jobs(txt, COMMON)
    def here(ln):
        if any(GZ.same_country(country.split(",")[0], c) for c in ln[3]): return True
        return bool(adj and re.search(rf"\b(?:{adj})", ln[1], re.I)) or bool(org and re.search(rf"\b(?:{org})", ln[1]))
    def away(ln): return bool(ln[3]) and not here(ln)
    near = lambda ln, n: ln[0] and abs(ln[0] - y) <= n
    for ln in C:
        k = sj & jobs(ln[1], JOBS)
        if k and near(ln, 45) and (here(ln) or not away(ln) or near(ln, 25)) and not (common and away(ln)): return True, f"la metio ({JOBNAME.get(sorted(k)[0], sorted(k)[0])}, {ln[0]})"
    # the trade on one compatible line, the country on another, where one man bears the initial
    if not amb:
        for ln in C:
            k = cj & jobs(ln[1], COMMON)
            if k and near(ln, 30) and any(here(x) and near(x, 30) for x in C): return True, f"la metio ({JOBNAME.get(sorted(k)[0], sorted(k)[0])}, {ln[0]}) kaj la lando ({country.split(',')[0]})"
    if not amb and not common:
        h = [ln for ln in C if here(ln) and near(ln, 25)]
        if h:
            b_ = min(h, key=lambda ln: abs(ln[0] - y)); return True, f"la lando ({country.split(',')[0]}, {b_[0]})"
    return False, "nothing beside the initial" + (" (common surname)" if common else "") + (" (two bearers)" if amb else "")


JOBNAME = {"kurac": "kuracisto", "dent": "dentisto", "jur": "juristo", "past": "pastro aŭ religia laboro", "fervoj": "fervojisto", "poŝt": "poŝto kaj telegrafo", "bank": "banko", "asekur": "asekuro",
           "tajlor": "tajloro", "horloĝ": "horloĝisto aŭ juvelisto", "inĝenier": "inĝeniero aŭ teknikisto", "arkitekt": "arkitekto", "kemi": "kemio kaj farmacio", "polic": "polico", "soldat": "oficiro aŭ maristo",
           "libro": "libroj", "pres": "presisto", "ĵurnal": "ĵurnalisto", "verk": "verkisto", "muzik": "muziko", "pentr": "artisto", "foto": "fotografo", "bak": "bakisto", "ĉarp": "ĉarpentisto", "met": "metalisto",
           "elektr": "elektro", "agrik": "agrikulturo", "tekst": "teksaĵoj", "blind": "blinduloj", "fram": "framasonismo", "templ": "bontemplanoj", "aer": "aeronaŭtiko", "filat": "filatelo", "ŝak": "ŝako", "fil": "filozofio",
           "astr": "astronomio", "vet": "veterinaro", "matem": "matematiko", "geol": "geologio", "instru": "instruado", "ofic": "oficisto", "komerc": "komerco", "stud": "studento", "fabrik": "industrio", "labor": "laboristo"}
# the rows Ezri stood as hand reader (2026-12-22, 09:5x and 13:40) and her Setili ruling: a reading by hand is their second sign
STOOD = [("privat", r"(?:E\.|Edmond)\s*Privat"), ("coutinho", r"A\.\s*(?:C\.|Caetano)\s*Coutinho"), ("stamatiadis", r"A\.\s*Stamatiadis"), ("cejka", r"Th?\.?\s*[ČĈC]ejka"),
         ("nylen", r"(?:Paul|P\.)\s*Nyl[eé]n"), ("deligny", r"E\.\s*Deligny"), ("chavet", r"G\.\s*Ch[aä]vet"), ("gasse", r"(?:E\.|Emil)\s*Gasse"), ("barthel", r"C\.\s*Barthel"),
         ("marich", r"A\.\s*H\.\s*de\s+Marich"), ("setala", r"V\.\s*Set\w+")]
HELD = "held: nur unu inicialo, sen dua signo"


def country_of(rest, town):
    """The country a list's entry prints after the town; else the town's own, where the gazetteer knows one alone."""
    m = [x for x in re.findall(r"[A-ZÀ-ŽĈĜĤĴŜŬ][^\W\d_]+(?:-[A-Z][^\W\d_]+)?", rest) if re.search(r"(?:ujo|io|lando|ono|ilo|ino)$", x) and GZ.pcountry(x) and GZ.ckey(x) in GZ.CKEYS]
    if m: return m[-1]
    c = TOWN.get(fold(town), ()); return next(iter(c)) if len(c) == 1 else ""


def second(label, name, year, rest, how, country=None, town="", field=""):
    """(the held verdict or '', the note for the line's brackets): both empty where the join does not rest on one initial alone."""
    if not (how.startswith("la inicialoj ") and len(how.split()) == 3): return "", ""
    if any(s == label and re.search(r"(?:^|\s)" + rx + r"\W*$", name) for s, rx in STOOD): return "", "; ⟦dua signo: mana legado (Ezri)⟧"
    keep, why = sign(label, name, year, country_of(rest, town) if country is None else country, rest, field)
    return ("", f"; ⟦dua signo: {why}⟧") if keep else (HELD, "")
