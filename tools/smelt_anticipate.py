"""THE ANTICIPATION in the period writers' briefs (build debt m9, 2026-12-08; the smelt runbook's «Not built yet: the
anticipation, in the smelt's generation», points 2 to 5; the editor, 2026-11-11: the next smelt to anticipate as much of
the repair pass as it can). Called by smelt-periods.py --s4 for each part's brief:

  spine(lines, subject)            2. the person's whole life, by tool from the frozen profile: birth and death,
                                      professions, residences, offices and marriages with their spans, each with an L;
  bpeape(texts, span)              3. NOT USED (2026-12-08: BPEAPE's titles do not key the periodicals: «Germana
                                      Esperantisto» found the Bystřice supplement of 1902-1903, not the journal of
                                      1905-1914; it waits on a table from periodical to entry). The gazetteer's
                                      forms are not given: GAZETTEER-2026-10-29b.tsv is a raw table of printed forms,
                                      no tool reads it yet, and its rows would put unchecked forms before the writers);
  owners(part_lines, lines, subj)  4. the single-owner register: each person or body named in capitals in a kind field
                                      goes to the earliest part naming it, which describes it at first mention; later
                                      parts are told it is described there;
  elsewhere(k, eps, ls, text, by_id) 5. the episodes other parts own that touch this part's lines or that it names:
                                      «told in part N: refer to it, do not retell it».

Each returns Esperanto text for the brief, or «» when it has nothing. Ezri, 2026-12-08."""
import collections, csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
YEAR = re.compile(r"\b(1[6-9]\d\d|20\d\d)\b")
CAPS = re.compile(r"\b[A-ZĈĜĤĴŜŬÀ-ÞŒ][A-ZĈĜĤĴŜŬÀ-ÞŒ'’-]{2,}(?:\s+(?:DE|DA|VON|VAN|DER|LA|LE|DU)?\s*[A-ZĈĜĤĴŜŬÀ-ÞŒ][A-ZĈĜĤĴŜŬÀ-ÞŒ'’-]{1,})*\b")
SPINE_KINDS = ("naskiĝo", "morto", "profesio", "loĝado", "ofico", "edziĝo")
SPINE_MAX, OWN_MAX, EPS_MAX, BP_MAX = 40, 80, 60, 25


def fields(line):
    """(head NAME, date, kind, fact) of a frozen profile line."""
    m = re.match(r"- \$\$\$ (.+?) \$\$\$(?: \([^)]*\))? \*\*(.*?)\*\* · (.*)$", line)
    if not m: return "", "", "", ""
    ps = m.group(3).split(" · ")
    kind = ps[0][1:-1] if ps and ps[0].startswith("{") and ps[0].endswith("}") else ""
    fact = (ps[1] if kind else ps[0]) if ps else ""
    return m.group(1), m.group(2), kind, fact


def spine(lines, subject=""):
    """2. The spine: the profile's lines of the life's kinds, by kind and object, each object's span of years and its
    first L; birth and death first, then by the first year. -> text."""
    groups = collections.OrderedDict()
    for n in sorted(lines):
        _h, date, kind, _f = fields(lines[n])
        for seg in re.split(r";\s*\+?", kind):
            head, _, obj = seg.partition(":")
            head = head.strip()
            if head not in SPINE_KINDS: continue
            ys = [int(y) for y in YEAR.findall(date)]
            if not ys and head not in ("naskiĝo", "morto"): continue
            # an office with its body («prezidanto, UEA»), else the object's first part; no subscription addresses (the
            # first test, Mudie: «adreso», «abonadreso», «ricevanto de la abonoj» … as offices)
            segs = [s.strip() for s in obj.split(",") if s.strip()]
            o = ", ".join(segs[:2]) if head == "ofico" else (segs[0] if segs else "")
            if head == "ofico" and re.search(r"adres|abon", o, re.I): continue
            key = (head, o.lower())
            g = groups.setdefault(key, {"head": head, "obj": o, "ys": [], "ls": [], "dates": collections.Counter()})
            g["ys"] += ys; g["ls"].append(n); g["dates"][date.replace("☞", "").strip()] += 1
    if not groups: return ""
    rows = list(groups.values())
    vital = [r for r in rows if r["head"] in ("naskiĝo", "morto")]
    rest = sorted([r for r in rows if r["head"] not in ("naskiĝo", "morto")], key=lambda r: -len(r["ls"]))[:SPINE_MAX - len(vital)]
    rest.sort(key=lambda r: min(r["ys"]) if r["ys"] else 9999)
    def show(r):
        if r["head"] in ("naskiĝo", "morto"):
            # the most attested dates, not a span (Mudie's birth «1880–1916» from reports and guesses)
            top = ", ".join(f"{dt} ×{c}" for dt, c in r["dates"].most_common(2))
            return f"- {r['head']}{': ' + r['obj'] if r['obj'] else ''} ({top}; L{r['ls'][0]}, {len(r['ls'])} linioj)"
        span = (f"{min(r['ys'])}" if min(r["ys"]) == max(r["ys"]) else f"{min(r['ys'])}–{max(r['ys'])}") if r["ys"] else "sen dato"
        more = f", {len(r['ls'])} linioj" if len(r["ls"]) > 1 else ""
        return f"- {r['head']}: {r['obj'] or '—'} ({span}; L{r['ls'][0]}{more})"
    left = len(rows) - len(vital) - len(rest)
    return ("**La spino de la tuta vivo** (la anticipo, m9; de ilo, el la tuta frosta profilo, por ĉiuj partoj samaj): naskiĝo kaj "
            "morto, profesioj, loĝejoj, oficoj kaj edziĝoj kun siaj jaroj, ĉiu kun la unua linio, kiu diras ĝin. Ĝi ne estas "
            "via materialo por rakonti: ĝi diras, kie la persono staris en via periodo. **Truon (⚫️) skribu nur por tio, kion "
            "nek la spino nek la linioj de via parto donas.** Linion de la spino, kiu ne estas en via eltiraĵo, vi povas citi "
            "kiel cirkonstancon.\n\n" + "\n".join(show(r) for r in vital + rest)
            + (f"\n- (kaj {left} pliaj objektoj kun malpli da linioj)" if left > 0 else ""))


_BP = []
def _bpeape():
    if not _BP:
        p = os.path.join(G, "..", "bpeape-proofreading", "sources", "derived", "bpeape-entries.tsv")
        if os.path.exists(p):
            for r in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t"):
                t = (r.get("title") or "").strip()
                if t: _BP.append((t.casefold(), t, " ".join((r.get("body") or "").split())))
    return _BP


def bpeape(texts, span=None):
    """3. The BPEAPE entries of the periodicals named in «…» in the part's lines: exact titles whose entry's years overlap
    the part's span (the first test, Mudie: «Esperanto», «La Vojo», «Babilado» matched periodicals of 1960–1982). -> text."""
    names = {q.strip().casefold() for t in texts for q in re.findall(r"«([^«»]{3,80})»", t)}
    lo, hi = (int(span[0]), int(span[1])) if span else (1880, 1930)
    # a title BPEAPE gives more than one periodical is not taken (the second test, Mudie: «Esperanto» is the title of dozens)
    many = collections.Counter(cf for cf, _t, _b in _bpeape())
    by = {}
    for cf, t, body in _bpeape():
        if cf not in names or cf in by or many[cf] > 1: continue
        ys = [int(y) for y in YEAR.findall(body)]
        if not ys or min(ys) > hi or max(ys) < lo - 5: continue
        by[cf] = (t, body)
    if not by: return ""
    out = [f"- {t}: {body[:220]}{'…' if len(body) > 220 else ''}" for t, body in sorted(by.values())[:BP_MAX]]
    return ("**La periodaĵoj de via parto en BPEAPE** (la anticipo, m9; de ilo: la titoloj en «…» de viaj linioj, kiuj estas "
            "ĝuste titoloj de BPEAPE): por la priskribo ĉe la unua mencio (loko, eldonanto, jaroj); citu la linion, ne BPEAPE.\n\n"
            + "\n".join(out))


# A PERSON NAMED IN SMALL LETTERS (2026-12-09, the editor: explained that the aim was to keep the writers of a
# biography from missing that a person in one writer’s part is the same as in another’s; it arose from the Beauchemin
# biography, which introduced Marshall as a new person in 1921 although the two had already played chess in 1898; approved): Beauchemin's kind fields say «venko super Frank James Marshall»
# (1898) and «venko super Frank Marshall» (1919-1922), in small letters, so the register of capitals never saw him. A forename
# (congress-1905-extract.py's FORENAMES) followed by a capitalised surname whose profile exists is now that surname's person,
# keyed in capitals as the dowse writes it, so «Frank James Marshall» and «MARSHALL» are one entry.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FN = set(re.search(r'FORENAMES = set\("""(.*?)"""\.split\(\)\)', open(os.path.join(_ROOT, "tools", "congress-1905-extract.py"),
                    encoding="utf-8").read(), re.S).group(1).split())
_UPW = "A-ZĈĜĤĴŜŬÀ-ÞŒ"; _LOW = "a-zà-žĉĝĥĵŝŭœ'’-"
TITLED = re.compile(rf"\b([{_UPW}][{_LOW}]+)((?:\s+(?:[{_UPW}]\.|[{_UPW}][{_LOW}]+)){{0,2}})\s+((?:de |van |von |le |la |da )?[{_UPW}][{_LOW}]+)\b")
_PROF = os.path.join(_ROOT, "published", "heterophony-resources", "geniza", "profiles")

def _slug(s):
    import unicodedata
    f = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", f).strip("-")

def titled_names(text):
    """«Frank James Marshall» -> «MARSHALL»: a forename, up to two more forenames or initials, a surname with a profile."""
    out = []
    for m in TITLED.finditer(text):
        if m.group(1).lower() not in _FN: continue
        sur = m.group(3)
        if os.path.exists(os.path.join(_PROF, _slug(sur) + ".md")): out.append(sur.upper())
    return out


def names_in(lines, ns, subject=""):
    """The persons and bodies a set of lines names in capitals in their kind fields, less the subject; and the persons named
    there in small letters by forename and surname (titled_names, 2026-12-09). -> Counter."""
    c = collections.Counter()
    subj = {subject.upper()} | set(subject.upper().split())
    for n in ns:
        _h, _d, kind, _f = fields(lines.get(n, ""))
        for nm in CAPS.findall(kind) + titled_names(kind):
            nm = " ".join(nm.split())
            if nm and nm not in subj and not re.fullmatch(r"[IVXLC]+-?", nm): c[nm] += 1   # not a Roman numeral («VII-»)
    return c


def owners(part_lines, lines, subject=""):
    """4. {part: (owned Counter, described-elsewhere {name: owner part})}, in the parts' order (1…n, then g)."""
    first, seen = {}, {}
    for k, ns in part_lines:
        c = names_in(lines, ns, subject)
        seen[k] = c
        for nm in c:
            first.setdefault(nm, k)
    return {k: (collections.Counter({n: v for n, v in c.items() if first[n] == k}),
                {n: first[n] for n in c if first[n] != k}) for k, c in seen.items()}


def owners_text(own, part_name):
    mine, elsewhere = own
    out = []
    if mine:
        top = [n for n, _ in mine.most_common(OWN_MAX)]
        out.append("**Personoj kaj korpoj, kies unua mencio en la biografio estas en via parto** (la anticipo, m9; de ilo, el la "
                   "kampoj de speco de viaj linioj): priskribu ilin ĉe la unua mencio laŭ la regulo «Ĉe la unua mencio», ĉar neniu "
                   "pli frua parto jam faris tion: " + ", ".join(top) + (f" (kaj {len(mine) - OWN_MAX} pliaj)" if len(mine) > OWN_MAX else "") + ".")
    if elsewhere:
        items = sorted(elsewhere.items(), key=lambda x: (part_name(x[1]), x[0]))[:OWN_MAX]
        out.append("**Personoj kaj korpoj jam priskribitaj en pli frua parto** (la anticipo, m9): la verkanto de tiu parto priskribas "
                   "ilin ĉe ilia unua mencio; vi nur nomu ilin, sen nova priskribo: "
                   + ", ".join(f"{n} ({part_name(k)})" for n, k in items)
                   + (f" (kaj {len(elsewhere) - OWN_MAX} pliaj)" if len(elsewhere) > OWN_MAX else "") + ".")
    return "\n\n".join(out)


EP = re.compile(r"^(?:- )?\**(E\d+)\**: ([^·\n]+?)(?: · ([^·\n]*))?(?: · |$)")


def episodes(text):
    """[(E id, title, date)] of an S3 return."""
    return [(m.group(1), m.group(2).strip(), (m.group(3) or "").strip()) for l in text.split("\n") for m in [EP.match(l)] if m]


def elsewhere(k, eps, ls, text, by_id, part_name):
    """5. The episodes of other parts that share a line with part k or that its text names. eps: {part: [(E, title,
    date)]}. -> text."""
    named = set(re.findall(r"\b(E\d+)\b", text))
    hits = []
    for pk, es in eps.items():
        if pk == k: continue
        for e, title, date in es:
            share = len(by_id.get(e, set()) & ls)
            if share or e in named: hits.append((-(share + (100 if e in named else 0)), pk, e, title, date))
    if not hits: return ""
    hits.sort()
    rows = [f"- {e} ({part_name(pk)}{', ' + date if date else ''}): {title}" for _, pk, e, title, date in hits[:EPS_MAX]]
    return ("**Epizodoj rakontitaj en aliaj partoj** (la anticipo, m9; de ilo: tiuj, kiuj havas liniojn komunajn kun via parto, "
            "aŭ kiujn via parto nomas): ĉiu apartenas al la parto de sia dato, kies verkanto rakontas ĝin. Kie via sekcio tuŝas "
            "unu el ili, **referu al ĝi per unu frazo kaj ne rerakontu ĝin**; la komuna linio estas por vi cirkonstanco.\n\n"
            + "\n".join(rows) + (f"\n- (kaj {len(hits) - EPS_MAX} pliaj kun malpli da komunaj linioj)" if len(hits) > EPS_MAX else ""))
