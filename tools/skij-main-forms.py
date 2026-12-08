#!/usr/bin/env python3
"""The -SKIJ / -SKI main forms nominated into the names register, before any fold (the editor, 2026-12-08 10:0x; on Ezri's design, 10:1x: her calls under his
rule of 2026-11-06 are confirmed when written, he strikes any he disagrees with).

The rule (the editor, 2026-11-06; the dress runbook): a heading in the Enciklopedio comes
first, whatever its ending; a Russian takes -SKIJ; a non-Russian (Pole, Bulgarian) keeps -SKI; told by the lines' given names
and places and the look of the surname: a patronymic or a Russian town points to a Russian, a Polish given name, surname or
place to a Pole, even inside the Russian Empire and even where a Russian list prints -skij. A default: a ruling or better
evidence on one person overrides it through that person's row. The first 35 families: dowse/SKIJ-MAIN-FORMS-2026-11-06.md.

  survey   every group of profile heads (profiles/*.md, as the last harvest made them) that differ only in the ending -ski /
           -skij / -sky / -skii / -skiy (also -cki ...; a w ~ v in the stem levelled, the feminine -skaja / -ska left out),
           with no register row already joining them; for each, the lines per head, the given names and places in the lines,
           the printed forms, the Enciklopedio's heading or mentions, and a suggested call. Writes
           dowse/SKIJ-MAIN-FORMS-<DATE>.md (the review) and dowse/SKIJ-MAIN-FORMS-<DATE>.tsv (one row per group: the call
           column «main» is what `write` reads; «?» is undecided, «-» no row).
  write    appends to profiles/NAMES-REGISTER.tsv one «fact key» row per head that is not the main form, for every group of
           the TSV whose «main» is filled (not «?» or «-»), as the rows of 2026-11-06; refuses a name already in the register.
           --dry prints the rows only.

    tools/skij-main-forms.py survey [--date 2026-12-08]
    tools/skij-main-forms.py write  [--date 2026-12-08] --why "the editor 2026-12-08 10:1x" [--dry]

Read-only on everything but the files named. Ezri, 2026-12-08."""
import argparse, collections, csv, glob, importlib.util, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
PROFILES = os.path.join(G, "profiles")
REGISTER = os.path.join(PROFILES, "NAMES-REGISTER.tsv")


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


NU = _load("nu", "name-ungarble.py")
EM = _load("em", "eminenteco.py")
fold, compact = NU.fold, NU.compact

END = re.compile(r"([sc]k)(ij|iy|ii|y|i)$")       # the ending, on a compact key


def base_of(head):
    return re.sub(r"\s*\(.*", "", head).strip()


def key_of(head):
    """(stem, ending) of a head: the compact surname with w → v, split before the ending; None if no -ski/-skij ending."""
    c = compact(base_of(head)).replace("w", "v")
    m = END.search(c)
    if not m or len(c) < 6: return None
    return c[:m.start(2)], m.group(2)


def eclass(e): return "-SKI" if e == "i" else "-SKIJ"


# --- the evidence -------------------------------------------------------------------------------------------------
TITLES = {"s-ro", "s-roj", "s-ino", "f-ino", "sinjoro", "sinjorino", "d-ro", "doktoro", "prof", "profesoro", "pastro", "kolonelo",
          "kapitano", "inĝeniero", "leŭtenanto", "generalo", "majoro", "mr", "mrs", "m", "mme", "herr", "frau", "pan", "pani",
          "gospodin", "la", "de", "kaj", "al", "por", "el", "kun", "ĉe", "sro", "sino"}
POLISH_GIVEN = {"jozef", "jozefo", "josef", "stanislaw", "stanislav", "stanislavo", "wladyslaw", "wladislav", "boleslaw",
                "boleslav", "boleslavo", "waclaw", "vaclav", "vaclavo", "tadeusz", "tadeo", "zygmunt", "zigmund", "zigmundo",
                "edward", "edvard", "edvardo", "eduardo", "karol", "karolo", "ryszard", "richard", "ricardo", "riĉardo",
                "antoni", "witold", "vitold", "vitoldo", "bronislaw", "bronislav", "bronislavo", "mieczyslaw", "miecislav",
                "mieĉislavo", "czeslaw", "ceslav", "ĉeslavo", "ignacy", "wincenty", "vincento", "franciszek", "ludwik",
                "henryk", "zdzislaw", "jerzy", "wojciech", "kazimierz", "kazimiro", "leszek", "jadwiga", "wanda", "janina",
                "jan", "jano", "stefania", "zofia", "marian", "julian", "feliks", "felikso", "leon", "leono", "romuald",
                "aleksander", "wiktor", "wawrzyniec", "lucjan", "seweryn", "teofil", "teodor", "walenty", "kajetan"}
# given names that are Polish only (the rest above, Jan, Leon, Julian, Marian ..., are told by their spelling in the print)
POLISH_ONLY = {"jozef", "stanislaw", "wladyslaw", "boleslaw", "waclaw", "tadeusz", "zygmunt", "edward", "karol", "ryszard",
               "witold", "bronislaw", "mieczyslaw", "czeslaw", "ignacy", "wincenty", "franciszek", "ludwik", "henryk",
               "zdzislaw", "jerzy", "wojciech", "kazimierz", "leszek", "jadwiga", "wanda", "janina", "zofia", "wiktor",
               "wawrzyniec", "lucjan", "seweryn", "walenty", "kajetan", "antoni", "stanislavo", "boleslavo", "vaclavo", "tadeo",
               "zigmundo", "edvardo", "karolo", "ricardo", "riĉardo", "vitoldo", "bronislavo", "mieĉislavo", "ĉeslavo",
               "vincento", "kazimiro", "felikso", "jozefo", "josef"}
RUSSIAN_GIVEN = {"ivan", "ivano", "nikolaj", "nikolai", "vladimir", "vladimiro", "sergej", "sergei", "sergio", "aleksej",
                 "aleksei", "dmitrij", "dmitri", "mihail", "miĥail", "mikhail", "pjotr", "petr", "pavel", "fjodor", "feodor",
                 "fedor", "grigorij", "konstantin", "vasilij", "vasili", "boris", "andrej", "jakov", "ilja", "lev", "nikita",
                 "vjaĉeslav", "vjaceslav", "anatolij", "jevgenij", "evgenij", "arkadij", "innokentij", "leonid", "semjon",
                 "timofej", "matvej", "afanasij", "porfirij", "valerian", "jurij", "oleg", "igor", "olga", "tatjana", "natalja",
                 "jelena", "marija", "anna", "jekaterina", "nadeĵda", "nadezhda", "ljudmila", "sofja", "varvara"}
RUSSIAN_TOWNS = {"moskvo", "moskva", "moscou", "moskau", "moscow", "peterburgo", "petersburg", "peterburg", "petrograd",
                 "petrogrado", "pétersbourg", "kiev", "kievo", "kijev", "odeso", "odessa", "odesso", "harkov", "ĥarkov",
                 "charkov", "kharkov", "kazan", "kazano", "samara", "saratov", "tomsk", "irkutsk", "rostov", "nikolajev",
                 "jaroslavl", "kursk", "orel", "tula", "simbirsk", "ufa", "perm", "jekaterinburg", "jekaterinoslav",
                 "ekaterinoslav", "taŝkento", "taskent", "taŝkent", "kostroma", "voroneĵ", "voronez", "rybinsk", "ribinsk",
                 "tver", "vologda", "arĥangelsk", "astraĥan", "astrahan", "vladivostok", "omsk", "krasnojarsk", "barnaul",
                 "novoĉerkask", "sevastopol", "sebastopol", "simferopol", "jalta", "jalto", "kerĉ", "ĥerson", "herson",
                 "poltava", "ĉernigov", "cernigov", "ĵitomir", "zitomir", "smolensk", "kaluga", "penza", "tambov", "rjazan",
                 "vjatka", "orenburg", "nijni", "niĵni", "nizhni", "novgorod", "pskov", "jenisejsk", "enisejsk", "tobolsk",
                 "blagoveŝĉensk", "ĥabarovsk", "ĉita", "tiflis", "tifliso", "baku", "bakuo", "batumi", "batum", "kislovodsk",
                 "pjatigorsk", "stavropol", "jekaterinodar", "taganrog", "mariupol", "elisavetgrad", "jelisavetgrad",
                 "kremenĉug", "berdjansk", "melitopol", "aleksandrovsk", "kamenskoje", "kamenskoe", "zaporoĵje", "ĉeljabinsk",
                 "zlatoust", "sizran", "caricin", "caricino", "carskoje", "kronŝtadt", "kronstadt", "vilmanstrand", "tsaritsyn"}
POLISH_TOWNS = {"varsovio", "warszawa", "warschau", "varsovie", "varsovia", "warsaw", "varŝavo", "krakovo", "krakow", "krakau",
                "cracovie", "lodzo", "lodz", "lvovo", "lwow", "lemberg", "lvov", "poznano", "poznan", "posen", "lublin",
                "lublino", "radom", "kielce", "czestochowa", "ĉenstoĥovo", "plock", "kalisz", "kaliŝo", "sosnowiec",
                "tarnow", "tarnovo-pl", "przemysl", "siedlce", "lomza", "suwalki", "piotrkow", "ĉenstoĥovo", "bydgoszcz",
                "torun", "tarnopol", "stanislawow", "rzeszow", "zakopane", "wloclawek", "plotsk", "zawiercie", "sosnowice",
                "dabrowa", "bedzin", "kutno", "zgierz", "pabianice", "tomaszow", "ostrowiec", "chelm", "zamosc", "jaroslaw"}
BULGARIAN_TOWNS = {"sofio", "sofia", "sofija", "plovdiv", "varna", "ruse", "rusĉuk", "burgas", "tarnovo", "trnovo", "ŝumen",
                   "sumen", "zagora", "pleven", "vidin", "ĥaskovo", "haskovo", "gabrovo", "kazanlak", "lom", "sliven"}
CZECH_TOWNS = {"prago", "praha", "prag", "prague", "brno", "brunn", "plzen", "pilsen", "olomouc", "ostrava", "budejovice"}
NATIONALITY = r"(?:rus|pol|german|bulgar|ĉeĥ|ukrainan|litov|latv|belorus|franc|hungar|aŭstr|sved|finn|belg|svis|angl|ital|hispan|jud|estonian|ruman|serb|kroat|sloven|slovak|amerikan|holand|dan|norveg)(?:in)?o"
EDE_NAT = {"ruso": "-SKIJ", "rusa": "-SKIJ", "polo": "-SKI", "pola": "-SKI", "bulgaro": "-SKI", "ĉeĥo": "?", "ukrainano": "?",
           "litovo": "?", "belorusino": "?", "latvo": "?"}

PATRONYMIC = re.compile(r"^[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+(ovi[cĉč]h?|evi[cĉč]h?|ovna|evna|ovitch|evitch|ovich|evich)$")
INITIAL = re.compile(r"^[A-ZĈĜĤĴŜŬ][a-z]?\.$")
WORD = re.compile(r"[\w\-’'.]+")


def towns_in(text):
    out = collections.Counter()
    for w in re.findall(r"[A-ZĈĜĤĴŜŬ][\wĉĝĥĵŝŭ\-]+", text):
        f = w.lower()
        for kind, s in (("ru", RUSSIAN_TOWNS), ("pl", POLISH_TOWNS), ("bg", BULGARIAN_TOWNS), ("cz", CZECH_TOWNS)):
            if f in s or fold(w) in s: out[(kind, w)] += 1
    return out


def read_profile(fp, stem):
    """Facts, given names before or after the surname, printed forms, places, of one profile."""
    lines = [l for l in open(fp, encoding="utf-8") if l.startswith("- $$$ ")]
    given, prints, places, patr = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for l in lines:
        fields = l.split(" · ")
        body = " · ".join(fields[1:])
        quote = fields[3] if len(fields) > 4 else ""
        for m in re.finditer(r"\{([^}]*)\}", fields[1] if len(fields) > 1 else ""):
            for km in re.finditer(r"(?:^|;\s*)\+?loĝado:\s*([^;]+)", m.group(1)):
                places[("loĝado", km.group(1).strip()[:40])] += 1
        places.update(towns_in(body))
        for src, is_print in ((quote, True), (" · ".join(fields[1:3]), False)):
            toks = WORD.findall(src)
            for i, t in enumerate(toks):
                n = compact(t.rstrip(".")).replace("w", "v")
                if not n.startswith(stem) or len(n) - len(stem) > 4: continue
                if is_print: prints[t.rstrip(".,")] += 1
                # the run of initials and given names just before (titles skipped), and initials just after («VISOTSKIJ, V.»)
                run, j = [], i - 1
                while j >= 0 and len(run) < 3:
                    w = toks[j]
                    if fold(w).rstrip(".") in TITLES or w.lower().rstrip(".") in TITLES: j -= 1; continue
                    if INITIAL.match(w) or (w[:1].isupper() and len(w) > 2 and not w.endswith(".") and fold(w).lower() in POLISH_GIVEN | RUSSIAN_GIVEN) \
                            or PATRONYMIC.match(w):
                        run.insert(0, w); j -= 1; continue
                    break
                k = i + 1
                while not run and k < len(toks) and k <= i + 2 and INITIAL.match(toks[k]): run.append(toks[k]); k += 1
                if run:
                    given[" ".join(run)] += 1
                    for w in run:
                        if PATRONYMIC.match(w): patr[w] += 1
    return len(lines), given, prints, places, patr


def polish_print(p):
    """A printed form in Polish spelling: sz cz rz, or ł ń ś ź ż ć ę ą ó (a w alone is no proof: the German press writes a
    Russian «Bogoslawski»)."""
    return bool(re.search(r"sz|cz|rz|[łńśźżćęąó]", p.lower()))


def w_print(p): return "w" in p.lower()


def czech_print(p): return bool(re.search(r"[ýěřů]", p.lower()))


def ede_lookup(heads, text, stem):
    """The Enciklopedio's entry heads for the stem (any ending), and its other mentions."""
    hits = []
    for loc, w in heads:
        first = re.match(r"[\w\-’']+", w)
        if not first: continue
        n = compact(first.group(0)).replace("w", "v")
        if n.startswith(stem) and END.search(n) and len(n) - len(stem) <= 4:
            nat = re.search(r",(?:[^,]{0,60},){0,2}\s*(?:\([^)]*\),?\s*)?((?:[a-zĉĝĥĵŝŭ-]+[ao]\s+)?[a-zĉĝĥĵŝŭ-]+o)\b", re.sub(r"\([^)]*\)", "()", w))
            nw = (nat.group(1).split()[-1] if nat else "")
            if not re.fullmatch(NATIONALITY, nw): continue
            fn = re.match(r"[\w\-’']+,?\s+(?:\([^)]*\)\s*)?([A-ZĈĜĤĴŜŬ])", w)
            hits.append((loc, first.group(0), nw, fn.group(1) if fn else ""))
    ment = []
    for m in re.finditer(r"[\w\-’']+", text):
        t = m.group(0)
        if not t[:1].isupper(): continue
        n = compact(t).replace("w", "v")
        if n.startswith(stem) and END.search(n) and len(n) - len(stem) <= 4:
            ment.append(text[max(0, m.start() - 30):m.end() + 25].replace("\n", " "))
            if len(ment) >= 3: break
    return hits, ment


def register_index():
    """Every name of the register (each «;»-part, the same_as and main form) → its main form, compact."""
    idx = {}
    rows = list(csv.DictReader((l for l in open(REGISTER, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))
    for r in rows:
        if (r.get("relation") or "").strip() == "keep apart": continue
        main = (r.get("main_form") or r.get("same_as") or "").strip()
        if not main: continue
        for f in re.split(r";\s*", r.get("name") or "") + [r.get("same_as") or "", main]:
            f = f.strip()
            if f: idx.setdefault(compact(base_of(f)), compact(base_of(main)))
    return idx, rows


def survey(a):
    heads = {}
    for fp in glob.glob(os.path.join(PROFILES, "*.md")):
        with open(fp, encoding="utf-8") as fh: first = fh.readline()
        m = re.match(r"# (.+?) — rikoltita profilo", first)
        if not m: continue
        k = key_of(m.group(1))
        if k: heads[m.group(1)] = (fp, k)
    groups = collections.defaultdict(list)
    for h, (fp, (stem, e)) in heads.items(): groups[stem].append((h, fp, e))
    reg, _ = register_index()
    ede_h = EM.ede_heads()
    ede_t = open(EM.EDE, encoding="utf-8").read()
    out = []
    for stem, mem in sorted(groups.items()):
        if len({eclass(e) for _, _, e in mem}) < 2: continue
        # joined already: two heads the register sends to one main form
        mains = {reg.get(compact(base_of(h))) for h, _, _ in mem}
        joined = len(mains) == 1 and None not in mains
        ev = []
        for h, fp, e in sorted(mem):
            ev.append((h, e) + read_profile(fp, stem))
        hits, ment = ede_lookup(ede_h, ede_t, stem)
        out.append(call(stem, ev, hits, ment, joined))
    out.sort(key=lambda g: g["stem"])
    write_survey(a, out)


def head_class(h, gv, pr, pl):
    """One head's people, from its own lines: «pl», «ru», «bg», «cz?», «both», or «none», and the marks it was told by."""
    P, R, RT, B, C = [], [], [], [], []
    W = []
    if polish_print(base_of(h)): P.append(f"head spelt {base_of(h)}")
    elif w_print(base_of(h)): W.append(f"head spelt {base_of(h)}")
    if czech_print(base_of(h)): C.append(f"head spelt {base_of(h)}")
    for g in gv:
        for w in g.split():
            f = fold(w).lower()
            if f in POLISH_ONLY or w.lower() in POLISH_ONLY: P.append(w)
            elif f in RUSSIAN_GIVEN or w.lower() in RUSSIAN_GIVEN: R.append(w)
            elif PATRONYMIC.match(w): R.append(f"patronymic {w}")
    for (kind, w) in pl:
        if kind == "pl": P.append(w)
        elif kind == "ru": RT.append(w)
        elif kind == "bg": B.append(w)
        elif kind == "cz": C.append(w)
    for x in pr:
        if polish_print(x): P.append(f"printed {x}")
        elif w_print(x): W.append(f"printed {x}")
        if czech_print(x): C.append(f"printed {x}")
    s = lambda L: ", ".join(sorted(set(L)))
    if C and not P: return "cz?", "Czech? " + s(C)
    if P and R: return "both", f"Polish {s(P)} / Russian {s(R)}"
    if P: return "pl", s(P) + (f" (Russian towns, the Empire: {s(RT)})" if RT else "")
    if B: return "bg", s(B)
    if W and R: return "ru", s(R + RT) + f" (a w in the print: {s(W)}, the German spelling)"
    if W and RT: return "both", f"a w in the print ({s(W)}), Russian towns ({s(RT)}): a Pole in Russia, or a Russian in the German press"
    if W: return "pl", s(W) + " (a w, nothing Russian)"
    if R or RT: return "ru", s(R + RT)
    two = [g for g in gv if re.fullmatch(r"[A-ZĈĜĤĴŜŬ]\. [A-ZĈĜĤĴŜŬ]\.", g)]
    return "none", ("two initials only: " + ", ".join(two)) if two else "nothing in its lines"


ETH_END = {"pl": "-SKI", "bg": "-SKI", "ru": "-SKIJ"}


def call(stem, ev, hits, ment, joined):
    rows = []   # per head: [head, lines, class, marks, main]
    for h, e, n, gv, pr, pl, pa in ev:
        c, why = head_class(h, gv, pr, pl)
        rows.append([h, n, c, why, ""])
    # the Enciklopedio: a heading with a nationality decides the form for the heads of that people whose initial fits
    edef = None
    if hits:
        edef = hits
        for loc, form, nat, ini in hits:
            eth = {"-SKIJ": "ru", "-SKI": "pl"}.get(EDE_NAT.get(nat, ""), "")
            if nat.startswith("bulgar"): eth = "bg"
            for r, (h, e, n, gv, *_ ) in zip(rows, ev):
                inits = {g.split()[0][0] for g in gv if g}
                fits = r[2] == eth or r[2] == "none" or (not eth and r[2] == "pl")   # a German or other: the heads not Russian
                if fits and (not ini or ini in inits):
                    r[4] = form.upper(); r[3] += f"; the Enciklopedio's heading «{form}», {nat} ({loc})"
    eths = {r[2] for r in rows if r[2] in ETH_END}
    undecided = {r[2] for r in rows} - set(ETH_END) - {"none"}
    for r, evr in zip(rows, ev):
        if r[4]: continue
        c = r[2]
        if c in ETH_END and len({ETH_END[x] for x in eths}) == 1: end = ETH_END[c]
        elif c in ETH_END: end = ETH_END[c]                      # two peoples: each head by its own
        elif c == "none" and len({ETH_END[x] for x in eths}) == 1 and not undecided: end = ETH_END[next(iter(eths))]; r[3] += " (goes with the group)"
        else: r[4] = "?"; continue
        same = [(x[1], x[0]) for x, y in zip(rows, ev) if (x[2] in ETH_END and ETH_END[x[2]] == end or x[2] == "none")
                and (y[1] == "i" if end == "-SKI" else y[1] == "ij")]
        if same: r[4] = base_of(max(same)[1])
        else:
            pool = [(x[1], x[0]) for x in rows if x[2] in ETH_END and ETH_END[x[2]] == end] or [(r[1], r[0])]
            b = base_of(max(pool)[1])
            r[4] = re.sub(r"(?i)(SK|CK)(IJ|IY|II|Y|I)$", lambda m: m.group(1) + ("I" if end == "-SKI" else "IJ"), b)
    mains = {r[4] for r in rows if r[4] not in ("", "?")}
    if joined: kind = "joined"
    elif any(r[4] == "?" for r in rows): kind = "?"
    elif len(mains) > 1: kind = "apart"
    else: kind = "one"
    return {"stem": stem, "kind": kind, "rows": rows, "ede": edef, "ment": ment}


def cell(s): return str(s).replace("|", "/").replace("\n", " ")


def calls_of(a):
    """Ezri's calls (dowse/SKIJ-MAIN-FORMS-<DATE>-CALLS.tsv): head → (main, why); main the head itself = kept, «?» = the editor's ruling."""
    p = os.path.join(G, "dowse", f"SKIJ-MAIN-FORMS-{a.date}-CALLS.tsv")
    if not os.path.exists(p): return {}
    return {r["head"]: (r["main"].strip(), r["why"].strip()) for r in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t")}


def write_survey(a, out):
    calls = calls_of(a)
    md = os.path.join(G, "dowse", f"SKIJ-MAIN-FORMS-{a.date}.md")
    tsv = os.path.join(G, "dowse", f"SKIJ-MAIN-FORMS-{a.date}.tsv")
    for p in (md, tsv):
        if os.path.exists(p) and not a.replace: sys.exit(f"exists: {p} (--replace)")
    cnt = collections.Counter(g["kind"] for g in out)
    KIND = {"one": "one people: the heads joined under one main form", "apart": "two peoples: each head to its own people's form, the two never joined",
            "?": "a head undecided: for the editor", "joined": "joined by the register already"}
    with open(md, "w", encoding="utf-8") as f:
        f.write(f"# The -SKIJ / -SKI main forms, {a.date}: the nomination pass, for the editor to strike\n\n")
        f.write("*The editor, 2026-12-08 10:0x: where the register has no form, run a pass to settle the canonical preferred form and write that one; said a pass was needed to nominate the -ski or -skij main forms into the register according to ethnicity, before any folding; "
                "on the design, gave a standing approval of the design (10:1x): Ezri's calls under his rule of 2026-11-06 are confirmed when written, "
                "he strikes any he disagrees with. **The rule** (2026-11-06, dowse/SKIJ-MAIN-FORMS-2026-11-06.md): the "
                "Enciklopedio's heading first; a Russian takes -SKIJ; a non-Russian (Pole, Bulgarian) keeps -SKI; a patronymic or "
                "a Russian town points to a Russian, a Polish given name, surname or place to a Pole, even in the Russian Empire. "
                "A default, overridden by a ruling or better evidence on one person. **Per head, not per surname** (Ezri, "
                "2026-12-08 10:5x): a surname's heads are often two peoples (a Polish Malinowski of Warsaw, a Russian Malinovskij "
                "of Moscow), so each head is sorted on its own lines, heads of one people are joined, heads of two peoples never. "
                "Made by `tools/skij-main-forms.py survey` from the profiles of the last harvest; the TSV beside this file, one "
                "row a head, is what `write` reads, after Ezri's reading of every row.*\n\n")
        f.write(f"{len(out)} groups: " + "; ".join(f"{KIND[k]}, {v}" for k, v in sorted(cnt.items())) + ".\n\n")
        for k in ("one", "apart", "?", "joined"):
            gs = [g for g in out if g["kind"] == k]
            if not gs: continue
            f.write(f"## {KIND[k][0].upper() + KIND[k][1:]} ({len(gs)})\n\n| stem | head (lines) | people | the tool's form | told by | Ezri's call |\n|---|---|---|---|---|---|\n")
            for g in gs:
                for i, r in enumerate(g["rows"]):
                    c = calls.get(r[0])
                    cc = "—" if not c else ("**? the editor's**: " + c[1] if c[0] == "?" else (("kept" if c[0] == base_of(r[0]) else f"**→ {c[0]}**") + f": {c[1]}"))
                    f.write(f"| {g['stem'] if i == 0 else ''} | {cell(r[0])} ({r[1]}) | {r[2]} | {cell(r[4])} | {cell(r[3])[:300]} | {cell(cc)} |\n")
                if not g["ede"] and g["ment"]: f.write(f"| | the Enciklopedio, mentions only | | | {cell(' / '.join(g['ment']))[:300]} |\n")
            f.write("\n")
    with open(tsv, "w", encoding="utf-8") as f:
        f.write("stem\tkind\thead\tlines\tpeople\tmain\ttold_by\n")
        for g in out:
            for r in g["rows"]:
                f.write("\t".join([g["stem"], g["kind"], r[0], str(r[1]), r[2], r[4], cell(r[3])]) + "\n")
    missing = [r[0] for g in out if g["kind"] != "joined" for r in g["rows"] if r[0] not in calls]
    if calls and missing: print("heads with no call:", "; ".join(missing))
    stray = set(calls) - {r[0] for g in out for r in g["rows"]}
    if stray: print("calls for no head of the survey:", "; ".join(sorted(stray)))
    print(f"{len(out)} groups:", dict(cnt)); print("wrote", md); print("wrote", tsv)


def write(a):
    """One «fact key» row per head whose call is another form (not kept, not «?»), from the calls file."""
    review = f"dowse/SKIJ-MAIN-FORMS-{a.date}.md (the calls: dowse/SKIJ-MAIN-FORMS-{a.date}-CALLS.tsv)"
    calls = calls_of(a)
    if not calls: sys.exit("no calls file")
    idx, rows = register_index()
    names = collections.defaultdict(set)   # a name → the main forms its rows give it («keep apart» rows are no joining)
    for r in rows:
        if (r.get("relation") or "").strip() == "keep apart": continue
        for f in re.split(r";\s*", r.get("name") or ""):
            if f.strip(): names[compact(base_of(f))].add(compact(base_of(r.get("main_form") or r.get("same_as") or "")))
    new, seen, already = [], set(), []
    for h, (main, why) in calls.items():
        b = base_of(h)
        if main in ("", "?") or main == b: continue
        if names.get(compact(b)) == {compact(main)}: already.append(b); continue
        if compact(b) in names or compact(b) in seen: sys.exit(f"refused: {b} is already a name in the register, to {names.get(compact(b))} (or twice in the calls)")
        seen.add(compact(b))
        new.append("\t".join([b, "", main, "fact key", "", "", f"the -SKIJ criterion, Ezri's sort from the lines: {why}", "confirmed",
                              f"{a.why}: {review}"]))
    if already: print("already so in the register:", "; ".join(already))
    if a.dry: print("\n".join(new)); print(len(new), "rows (dry)"); return
    t = open(REGISTER, encoding="utf-8").read()
    open(REGISTER, "w", encoding="utf-8").write(t + ("" if t.endswith("\n") else "\n") + "".join(r + "\n" for r in new))
    print(len(new), "rows appended to", REGISTER)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["survey", "write"])
    p.add_argument("--date", default="2026-12-08")
    p.add_argument("--replace", action="store_true")
    p.add_argument("--why", default="")
    p.add_argument("--dry", action="store_true")
    a = p.parse_args()
    if a.cmd == "write" and not a.why: sys.exit("write needs --why (the editor's words and time)")
    survey(a) if a.cmd == "survey" else write(a)


if __name__ == "__main__":
    main()
