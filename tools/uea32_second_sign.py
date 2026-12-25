"""uea32_second_sign.py: THE SECOND SIGN for cupel 32's delegates (Garak, 2026-12-22; the editor 17:09,
17:16 approved to the blind 40, 17:21 approved to the build).

A join of the UEA and IEL yearbooks 1920–1946 that rests on ONE initial («laŭ la inicialoj X.», or the triage's «la inicialo kongruas
kun la profilo») stands only where
  (1) uea33_second_sign.py's rule finds a second thing that agrees (a trade; a common trade with the country; the country within 25 years), or
  (2) THE SAME NAME IN THE SAME TOWN (the editor, 2026-12-21): another entry of cupels 32 or 33a, of the
      same printed name and town, or of the only full name there its initials fit, is joined to this one profile on better evidence.
Else the row is held «nur unu inicialo, sen dua signo». A reading by hand stands. Two things differ from 33a, whose own module is untouched:
the COUNTRY is not printed with the entry: it is read from the bracket of the town's own line (the country, or a region learnt from the
towns the gazetteer knows), else from the towns around it, else from the gazetteer; the TRADE is never read from an address, a telephone
or a postal account («Poŝtĉeko»).
Measured by a blind 40 (INITIALS-BLIND-2026-12-22-C32): 20 kept, 17 right, 0 wrong, 3 undecided; 20 held, 2 right, 10 wrong, 8 undecided."""
import bisect, collections, csv, difflib, importlib.util, os, re, unicodedata
csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("uea33_second_sign", os.path.join(HERE, "uea33_second_sign.py")); S2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(S2)
GZ = S2.GZ; HELD = S2.HELD
D33 = os.path.join(S2.G, "dowse", "uea-jarlibro-1947-1964"); TAG33 = "2026-12-22c33aj"   # 33a's delegates, for the series
UK = "Unuiĝinta Reĝlando"
OLD = {"franclando": "Francio", "francujo": "Francio", "usa": "Usono", "novzelando": "Nov-Zelando", "danmarko": "Danio", "ĉeĥoslovakio": "Ĉeĥio", "cehoslovakio": "Ĉeĥio", "bohemio": "Ĉeĥio", "moravio": "Ĉeĥio",
       **{w: UK for w in "angl anglujo anglolando anglio skotlando skotujo kimrujo kimrio kimrolando britujo britlando britio".split()}}


# THE COUNTRY
TOWNL = re.compile(r"^\W{0,4}([A-ZÀ-Ž][^()\[\]:;]{1,40}?)\s*(?:[(\[]\W?([A-ZÀ-Ž][\wÀ-ž.\- ]{2,24}?)\s*[,;.)\]].*|\.\s*\d[\d .,]{2,}.*)$")
def key(s): return re.sub(r"[^a-z]", "", S2.fold(s))
def bare(t): return re.sub(r"\s*\(.*", "", t)
def known(t): c = S2.TOWN.get(S2.fold(t).strip(), ()); return next(iter(c)) if len(c) == 1 else ""
def isc(w): return bool(w) and (bool(GZ.pcountry(w)) or GZ.ckey(w) in GZ.CKEYS)
class Countries:
    def __init__(self, volumes):
        """volumes: {year: [(pdf, line, text)]}, the address books' own pages."""
        self.TL, reg = {}, collections.defaultdict(collections.Counter)
        for y, L in volumes.items():
            self.TL[y] = []
            for p, n, t in L:
                m = TOWNL.match(t)
                if not m or re.search(r"\d", m[1]): continue
                w = (m[2] or "").strip(" ."); w = OLD.get(S2.fold(w), w); k = known(m[1])
                self.TL[y].append((p, n, m[1], w, w if isc(w) else k))
                if w and not isc(w) and k: reg[S2.fold(w)][k] += 1
        self.RC = {}
        for w, c in reg.items():
            k, n = c.most_common(1)[0]
            if n >= 3 and n >= 0.75 * sum(c.values()): self.RC[w] = k
        self.POS = {y: [(p, n) for p, n, *_ in L] for y, L in self.TL.items()}
    def vote(self, y, i):
        near = [self.RC.get(S2.fold(w), c) or c for _p, _n, _t, w, c in self.TL[y][max(0, i - 13):max(0, i - 1)] + self.TL[y][i:i + 12]]; near = [x for x in near if x]
        if len(near) < 8: return ""
        k, m = collections.Counter(GZ.ckey(x) for x in near).most_common(1)[0]
        return next(x for x in near if GZ.ckey(x) == k) if m >= 0.8 * len(near) else ""
    def of(self, y, p, n, town, rest):
        tw = key(bare(town)); i = bisect.bisect_right(self.POS[y], (p, n)); w = ""
        for k in range(i - 1, max(-1, i - 40), -1):
            x = key(self.TL[y][k][2])
            if tw and (x[:len(tw)] == tw or difflib.SequenceMatcher(None, x, tw).ratio() >= 0.8): w = self.TL[y][k][3]; break
        if isc(w): return w
        return self.RC.get(S2.fold(w), "") or self.vote(y, i) or S2.country_of(rest, bare(town))


# THE SAME NAME IN THE SAME TOWN (c33a/series88.py and series89.py of 2026-12-22)
PART = set("van den der de da di du dos das von vom zu ten ter la le el al y e o i bin ben".split())
def f8(s): return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().replace("ł", "l").replace("ø", "o").replace("ß", "ss")
def toks(n):
    n = re.sub(r"(?i)\b(?:S|D|F|Ge-?s)-?\s?(?:r|in)?oj?\b\.?", " ", f8(n))
    return [w for w in re.split(r"[^a-z]+", n) if w and w not in ("sro", "dro", "fino", "sino", "prof", "ing", "pastro", "rev", "mr", "mrs", "miss", "dr")]
def townkey(t): return " ".join(re.split(r"[^a-z]+", f8(re.sub(r"\(.*?\)", " ", t)))).strip()
def grade(t, how, joined):
    """SURE a full forename and the town borne out, HAND a reading, TOWN initials and the town, NAME a full forename, WEAK an initial."""
    if not joined: return ""
    if how.startswith(("mana legado", "la legilo")): return "HAND"
    if "inicialo" in how: return "WEAK"
    full = len(t) >= 2 and len(t[0]) >= 3 and t[0] not in PART
    return ("SURE" if full else "TOWN") if how.startswith("la urbo") else "NAME"
class Series:
    def __init__(self, entries):
        """entries: [(where, printed name, town, profile heading or '', the join's reason)]."""
        self.S, self.T = collections.defaultdict(list), collections.defaultdict(list)
        for where, name, town, hp, how in entries:
            t = toks(name); tw = townkey(town)
            if len(t) < 2 or not tw: continue
            e = (where, t, hp, grade(t, how, bool(hp))); self.S[(" ".join(t), tw)].append(e)
            if len(t[0]) >= 3 and t[0] not in PART: self.T[(t[-1], tw)].append(e)
    def confirms(self, where, name, town, hp):
        """Where the same person of that town is joined to this one profile on better evidence, or ''."""
        t = toks(name); tw = townkey(town)
        if len(t) < 2 or not tw: return ""
        xs = [e for e in self.S.get((" ".join(t), tw), []) if e[0] != where and e[3] in ("SURE", "HAND", "TOWN")]
        if not xs:
            i = 0
            while i < len(t) - 1 and len(t[i]) <= 2 and t[i] not in PART: i += 1
            ini, sur = t[:i], t[i:]; got = collections.defaultdict(list)
            for e in self.T.get((t[-1], tw), []) if ini else []:
                u = e[1]
                if u[-len(sur):] != sur: continue
                f = [w for w in u[:-len(sur)] if w not in PART]
                if f and all(a.startswith(b) for a, b in zip(f, ini)): got[f[0]].append(e)
            if len(got) != 1: return ""
            xs = [e for v in got.values() for e in v if e[3] in ("SURE", "HAND")]
        return str(min(xs, key=lambda e: abs(e[0][0] - where[0]))[0][0]) if xs and {e[2] for e in xs} == {hp} else ""
def entries33():
    """33a's delegates, joined entries with their reasons from the return."""
    ident = collections.defaultdict(list)
    for l in open(os.path.join(D33, f"facts-return-{TAG33}-delegitoj.md"), encoding="utf-8"):
        if not l.startswith("- $$$"): continue
        m = re.search(r"⟦identigo: (.+?), laŭ (.+?) en la profilo⟧", l); q = re.search(r"· ([^·]+), PDF (\d+), l\. (\d+)", l); y = re.search(r"(19\d\d)", q[1])[1]; x = (re.match(r"- \$\$\$ (.+?) \$\$\$", l)[1], m[2])
        if x not in ident[(y, q[2], q[3])]: ident[(y, q[2], q[3])].append(x)
    for r in csv.DictReader(open(os.path.join(D33, f"delegitoj-{TAG33}.tsv"), encoding="utf-8"), delimiter="\t"):
        c = ident.get((r["year"], r["pdf"], r["line"]), []) if r["verdict"] == "line" else []
        yield (int(r["year"]), int(r["pdf"]), int(r["line"]), "33a"), r["name as printed"], r["town"], c[0][0] if c else "", c[0][1] if c else ""


# THE RULE
ADDRESS = re.compile(r"\d|(?i:po[sŝ]t\W?[cĉ]ek|\btel\b|\bstr)")
def one_initial(how):
    if how.startswith("la ilo") and "inicialo" in how: return True
    return how.startswith("la inicialoj") and len(re.findall(r"[^\W\d_]+", how.replace("la inicialoj", ""))) == 1
class Rule:
    def __init__(self, volumes, entries): self.C = Countries(volumes); self.SER = Series(list(entries) + list(entries33()))
    def judge(self, y, p, n, name, town, rest, stem, hp, how):
        """(the held verdict or '', the note for the line's brackets): both empty where the join does not rest on one initial alone."""
        if not one_initial(how): return "", ""
        trade = " | ".join(x for x in re.split(r"\s\|\s", rest) if not ADDRESS.search(x))
        keep, why = S2.sign(stem, name, y, self.C.of(y, p, n, town, rest), trade, "")
        if keep: return "", f"; ⟦dua signo: {why}⟧"
        z = self.SER.confirms((y, p, n, "32"), name, town, hp)
        return ("", f"; ⟦dua signo: la sama nomo en la sama urbo ({z})⟧") if z else (HELD, "")
