#!/usr/bin/env python3
"""The offices of the *Jarlibro de Tutmonda Esperantista Kuracista Asocio* (T.E.K.A.) 1909–1910, read by tool (runbook
D4c; 2026-11-14, the editor through Miles).

    tools/teka-roles-extract.py --hits HITS.tsv --tag TAG [--years 1909,1910] [--write]

The members' list of both volumes was read by tools/jarlibro-members.py (family 6, dowse/teka-jarlibro, 2026-10-31 to
11-01, accuracy-checked); what it left are the offices printed before the list, in four blocks a volume:
  - the Central Committee, a role and its holder, the town after a dash: «Prezidanto: Prof. D-ro Henri Dor-Lyon.»;
  - the honorary members, «Prof. D-ro Bouchard - Paris.»;
  - the consuls, country by country, a second holder after «b)»: «Rusujo: a) D-ro K. Sidlovskij, Arbat, … Moskvo,»;
  - the representatives, town by town: 1909 with the address, «Aachen: D-ro E. Rothschuh, Bankuracisto, Aachen
    (Germanujo).»; 1910 with the country's code only, «Aachen, G.: D-ro E. Rothschuh.» (the key on PDF 19).
A holder becomes a line only as the members did (jarlibro-members.py's join): an exact strong hit (HITS) on the printed
surname whole, borne out by the profile (the town, the initials or the forename), the volume's own tool lines bearing nothing out (SELF_KEY); several
forenames joined to one profile in one volume are held but for the profile's own subject (jarlibro-members.py's rule).
Lines: {ofico: ‹role›, Tutmonda Esperantista Kuracista Asocio}; {honoro: honora membro, …}; {ofico: konsulo de T.E.K.A.,
‹country›}; {ofico: reprezentanto de T.E.K.A., ‹town›}; dated by the yearbook's year. Writes, with --write, refusing to
overwrite: dowse/teka-jarlibro/facts-return-TAG-roles.md, roles-TAG.tsv, ROLES-REVIEW-TAG.md. Without --write, the
counts. Ezri, 2026-11-14."""
import argparse, collections, csv, difflib, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse", "teka-jarlibro")
def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", file))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
DX = _load("dx", "directory-extract.py")
OJ = _load("oj", "oficiala-jarlibro-extract.py")
JM = _load("jm", "jarlibro-members.py")
GZ = OJ.GZ
csv.field_size_limit(sys.maxsize)

# the offices' pages of each volume (2026-11-14, read in the text): the Committee to the last representative; the members'
# list («T. E. K. A.-Anoj», «(Nomo, Specialeco, …)») ends the reading
VOLS = {1909: ("ANNO_e7i_19090005", 15, 19), 1910: ("ANNO_e7i_19100005", 10, 18)}
KEYS = {r["item"]: r["key"] for r in csv.DictReader((l for l in open(os.path.join(G, "OCR-ITEM-KEYS.tsv"), encoding="utf-8")
                                                      if not l.startswith("#")), delimiter="\t")}
TEKA = "Tutmonda Esperantista Kuracista Asocio"
SECT = [(re.compile(r"Centra\s+Komitato"), "komitato"), (re.compile(r"Honoraj\s+membroj"), "honoraj"),
        (re.compile(r"Konsuloj\s+de\s+la"), "konsuloj"), (re.compile(r"^\W{0,4}Reprezentantoj"), "reprezentantoj"),
        (re.compile(r"Specialeco|K\.\s?A\.?\s?-\s?Ano[ji]"), "stop")]
ROLES = [(re.compile(r"Honora\s+Prezidanto", re.I), "honora prezidanto"), (re.compile(r"Honora\s+Konsulo", re.I), "honora konsulo"),
         (re.compile(r"Vicprezidanto", re.I), "vicprezidanto"), (re.compile(r"Prezidanto", re.I), "prezidanto"),
         (re.compile(r"Kasisto", re.I), "kasisto"), (re.compile(r"Sekretario", re.I), "sekretario")]
COUNTRIES = ["Alĝerujo", "Anglujo", "Aŭstrujo", "Aŭstrujo, Bohemujo", "Aŭstrujo, Galicio", "Moravujo", "Azia Turkujo", "Belgujo",
             "Brazilujo", "Bulgarujo", "Ĉilujo", "Danujo", "Francujo", "Germanujo", "Hispanujo", "Holandujo", "Hungarujo",
             "Irlandujo", "Italujo", "Japanujo", "Kanado", "Meksiko", "Monako", "Norvegujo", "Rumanujo", "Rusujo", "Rusa Polujo",
             "Svedujo", "Svisujo", "Usono"]
# 1910's key of the country codes (PDF 19)
CODES = {"A": "Anglujo", "Hu": "Hungarujo", "I": "Italujo", "Alĝ": "Alĝerujo", "Afr": "Afriko", "Ir": "Irlandujo", "AT": "Azia Turkujo",
         "K": "Kanadujo", "Aŭ": "Aŭstrujo", "Aü": "Aŭstrujo", "M": "Maltujo", "B": "Belgujo", "Me": "Meksiko", "Br": "Brazilujo",
         "Mo": "Monako", "Bu": "Bulgarujo", "N": "Norvegujo", "Ĉ": "Ĉilujo", "R": "Rusujo", "D": "Danujo", "Rp": "Rusa Polujo",
         "F": "Francujo", "S.-A": "Sud-Afriko", "G": "Germanujo", "Sve": "Svedujo", "Hi": "Hispanujo", "Svi": "Svisujo",
         "Hind": "Hindujo", "U. S": "Unuiĝintaj Ŝtatoj", "U.S": "Unuiĝintaj Ŝtatoj", "Ho": "Holandujo", "Ru": "Rumanujo"}
# (a title needs its hyphen or its own end: «Dolcet», «Dor» are names; «D-roFr. Thalwitzer» has no space)
TITLES = re.compile(r"^(?:(?:Prof|Prot|Pro)\.(?=\s|[A-ZÀ-Ž]|$)|Prof(?=\s)|D\W{1,3}\s*-?\s*ro\.?(?=[\sA-ZÀ-Ž,]|$)|Dero(?=\s)|Dro(?=\s)|Dr\.?(?=\s))\s*,?\s*")
# a holder with no key before him (the second vice-president, a consul's second with no «b)»; an honorary member):
# the margin's junk passed over («on. D-ro Whitaker», «nie Prot. D-ro Bergoniĉ»)
TITLE_START = re.compile(r"^(?:[^\w\s]+\s*|[a-zĉĝĥĵŝŭ]{1,4}\.?\s+|[A-ZĈ][a-zĉ]{0,2}\s+(?=(?:Prof|Prot|D)))*?(?P<rest>(?:Prof|Prot)\.?\s.*|D\W{1,3}\s*-?\s*ro\.?(?=[\sA-ZÀ-Ž,]).*)$")
# a holder's line: «Key: D-ro …», «Key, G.: D-ro …», «Key: a) D-ro …»; the holder after the colon begins with a title
KEYLINE = re.compile(r"^(?P<key>[A-ZÀ-ŽĈĜĤĴŜŬ(][^:;]{1,45}?)\s*[:;]\s*(?:(?P<alt>[ab])\)\s*)?(?P<rest>(?:Prof|Prot|D)\S*.*)$")
ALTLINE = re.compile(r"^(?P<alt>[ab])\)\s*(?P<rest>D\S*.*)$")

def clean_line(t):
    t = DX.lead(t.replace("|", " ")).strip()
    return re.sub(r"\s{2,}", " ", t)

def country_of(key):
    """A consul's country by the volume's own names, the OCR's spaces and junk passed over («Germanu j0o», «Italu)j o»)."""
    k = GZ.fold(re.sub(r"[^A-Za-zÀ-ž,]", "", key.replace("0", "o")))
    best = max(COUNTRIES, key=lambda c: difflib.SequenceMatcher(None, k, GZ.fold(re.sub(r"[^A-Za-zÀ-ž,]", "", c))).ratio())
    r = difflib.SequenceMatcher(None, k, GZ.fold(re.sub(r"[^A-Za-zÀ-ž,]", "", best))).ratio()
    return best if r >= 0.8 else ""

def strip_title(s):
    prev = None
    while prev != s:
        prev = s; s = TITLES.sub("", s.strip())
    return s.strip(" ,.;:")

def entries(item, a, b):
    """[{pdf, line, section, key, alt, text}] of the offices' pages: each holder from its line to the next holder's, wrapped
    lines joined while the text has not ended (a period ends it; at most three lines)."""
    pages = DX.page_lines(item)
    out, sec, cur, lastkey = [], None, None, ""
    for p in range(a, b + 1):
        for n, raw in pages.get(p, []):
            t = clean_line(raw)
            if not t: continue
            hit = next((s for rx, s in SECT if rx.search(t)), None)
            if hit == "stop": return out
            if hit: sec, cur, lastkey = hit, None, ""; continue
            if not sec: continue
            m = KEYLINE.match(t) if sec != "honoraj" else None
            ma = None if m else ALTLINE.match(t)
            mh = TITLE_START.match(t) if not (m or ma) else None
            if mh and sec != "honoraj" and not lastkey: mh = None
            if m or ma or mh:
                if m: lastkey = m.group("key").strip()
                rest = (m or ma or mh).group("rest")
                cur = {"pdf": p, "line": n, "section": sec, "key": "" if sec == "honoraj" else lastkey, "text": rest, "orig": t, "more": 0}
                out.append(cur); continue
            # a wrapped line, while the holder's text has not ended
            if cur and cur["more"] < 3 and not re.search(r"\.\s*\W{0,2}$", cur["text"]) and not re.fullmatch(r"\d{1,3}", t):
                cur["text"] = re.sub(r"-$", "", cur["text"]) + ("" if cur["text"].endswith("-") else " ") + t
                cur["more"] += 1
    return out

def parse(e, y):
    """(name, town, object, role) of a holder."""
    s, sec, key = e["text"].strip(), e["section"], e["key"]
    if sec in ("komitato", "honoraj"):
        s = strip_title(s.rstrip(" .,;"))
        m = re.match(r"^(?P<n>.+?\S)\s*-\s*(?P<t>[A-ZÀ-Ž].*)$", s)
        name, town = (m.group("n"), m.group("t").strip(" .,")) if m else (s, "")
        if sec == "honoraj": return name, town, TEKA, "honora membro"
        role = next((r for rx, r in ROLES if rx.search(key)), "")
        return name, town, TEKA, role
    name, rest = DX.split_name(strip_title(s))
    name = strip_title(name.split(";")[0])
    addr = ", ".join(rest)
    if sec == "konsuloj":
        return name, DX.town_of(addr) if addr else "", country_of(key) or key, "konsulo de T.E.K.A."
    # the representatives: 1910's key «Town, Code.»; 1909's «Town» and the address
    km = re.match(r"^(?P<t>.+?),\s*(?P<c>[A-ZĈÀ-Ž@&][\w.\- ]{0,5}?)\.?$", key)
    town = (km.group("t") if km else key).strip(" .(")
    town = re.sub(r"^(?:3(?=[a-z]))", "B", town)   # «3eaune», «3radford»: the OCR's B
    at = DX.town_of(addr) if addr else ""
    return name, (at if at and y == 1909 and len(at) > 2 else town), town, "reprezentanto de T.E.K.A."

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--hits", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--years", default="1909,1910"); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    years = [int(x) for x in a.years.split(",")]
    hits = OJ.load_hits(a.hits, [VOLS[y][0] for y in years])
    # a name and its town printed as one word, «Bouchard-Paris», «Dor-Lyon» (1910): the hit's word is the whole; its
    # first part is the name's, so it is looked up by that part too
    for d in hits.values():
        for k in [k for k in d if "-" in k.strip("-")]:
            part = k.split("-")[0]
            if len(part) >= 3:
                for pp, tier in d[k].items():
                    if d.setdefault(part, {}).get(pp) != "exact": d[part][pp] = tier
    rows, cnt, judged = [], collections.Counter(), []
    for y in years:
        item, p0, p1 = VOLS[y]; key = KEYS[item]
        DX.SELF_KEY = key   # this volume's own tool lines (the members' list) bear nothing out
        for e in entries(item, p0, p1):
            name, town, obj, role = parse(e, y)
            # jarlibro-members.py's join, as the members' lines of these volumes were joined (the surname whole, a part of a
            # roster name held; a full forename not borne out by initials alone)
            name = re.sub(r"[^\wÀ-ž.)]+$", "", re.sub(r"\s+[^\w\s]+(?=\s|$)", "", name or "")).strip()
            toks = DX.surname_tokens(name) if name else []
            sur = toks[-1] if toks else ""
            given = re.sub(r"\s+", " ", name.replace(sur, " ", 1)).strip(" ,") if sur else ""
            label, verdict, how, cands = JM.join(hits, item, e["pdf"], sur, given, town) if sur and role else ("", "held: ne legebla", "", "")
            # A FORENAME THAT IS ANOTHER'S in a profile whose heading has none (2026-11-14: «Leon Zamenhof», the honorary
            # consul, borne out in ZAMENHOF, Ludwik's profile, by «la persona nomo Leon», his brother's name there): the join
            # stands only if the forename is the profile's own subject's (jarlibro-members.py subject_forenames)
            if label and how.startswith("la persona nomo") and len(GZ.fold(DX.profile(label)[0] or "").split()) == 1:
                f = GZ.fold(how.split()[-1])
                if not JM.subject_forenames(label, {f}): label, verdict = "", "held: alia persono de la profilo"
            judged.append([y, item, key, e, name, town, obj, role, label, verdict, how, cands])
    # SEVERAL FORENAMES, ONE PROFILE, ONE VOLUME (jarlibro-members.py's rule): Ludwik and Leon Zamenhof both on the
    # Committee; only the profile's own subject keeps the join
    byl = collections.defaultdict(list)
    for j in judged:
        f = re.match(r"([A-ZÀ-Ž][a-zà-ž]{2,})\s", j[4] + " ")
        if j[8] and f: byl[(j[0], j[8])].append((j, GZ.fold(f.group(1))))
    for (y, label), grp in byl.items():
        firsts = {f for _j, f in grp}
        if len(firsts) < 2: continue
        head = GZ.fold(DX.profile(label)[0] or "")
        own = {f for f in firsts if re.search(r"\b" + re.escape(f) + r"\b", head)}
        if not own and len(head.split()) == 1: own = {f for f in firsts if f[:3] in JM.subject_forenames(label, firsts)}
        for j, f in grp:
            if not (len(own) == 1 and f in own): j[8], j[9] = "", "held: samnomuloj en la volumo"
    lines = []
    for y, item, key, e, name, town, obj, role, label, verdict, how, cands in judged:
        cnt[verdict] += 1; cnt[f"{e['section']}: {verdict if verdict == 'line' else 'held/out'}"] += 1
        rows.append([y, e["pdf"], e["line"], e["section"], e["key"], name, town, role, obj, label, verdict, how, cands, e["text"]])
        if not label: continue
        head, _t, hp = DX.profile(label)
        shown = re.sub(r"[()\[\]\"“”»«°'’]", "", DX.clean_name(name)).strip() or name
        loc = f"{key}, PDF {e['pdf']}, l. {e['line']}"
        aw = e["orig"].split()[:12]
        anc = " ".join(aw + ["⟨fino⟩"] * max(0, 6 - len(aw)))
        thin = how.startswith("la inicialoj") and len(how.split()) == 3
        conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦la jaro de la jarlibro⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
        sec = e["section"]
        if sec == "honoraj":
            lines.append(f"- $$$ {hp} **{y}** · {{honoro: honora membro, {TEKA}}} · {shown} estas honora membro de la {TEKA} (T.E.K.A.){', ' + town if town else ''}. · {anc} · {loc} · [G] · {conf}")
        elif sec == "komitato":
            lines.append(f"- $$$ {hp} **{y}** · {{ofico: {role}, {TEKA}}} · {shown} estas {role} de la {TEKA} (T.E.K.A.){', ' + town if town else ''}. · {anc} · {loc} · [G] · {conf}")
        elif sec == "konsuloj":
            lines.append(f"- $$$ {hp} **{y}** · {{ofico: konsulo de T.E.K.A., {obj}}} · {shown} estas konsulo de la {TEKA} (T.E.K.A.) por {obj}{', ĉe ' + town if town else ''}. · {anc} · {loc} · [G] · {conf}")
        else:
            lines.append(f"- $$$ {hp} **{y}** · {{ofico: reprezentanto de T.E.K.A., {obj}}} · {shown} estas reprezentanto de la {TEKA} (T.E.K.A.) en {obj}. · {anc} · {loc} · [G] · {conf}")
    cnt["lines"] = len(lines)
    print(dict(sorted(cnt.items())))
    if not a.write: return
    paths = [os.path.join(D, f"facts-return-{a.tag}-roles.md"), os.path.join(D, f"roles-{a.tag}.tsv"), os.path.join(D, f"ROLES-REVIEW-{a.tag}.md")]
    for p in paths:
        if os.path.exists(p): sys.exit(f"refusing: {os.path.relpath(p, ROOT)} exists")
    with open(paths[0], "w", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-roles.md\n\n`[Written by tools/teka-roles-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: "
                 f"the offices of the Jarlibro de Tutmonda Esperantista Kuracista Asocio, {', '.join(map(str, years))} (the Central Committee, the honorary members, "
                 f"the consuls, the representatives), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n" + "\n".join(lines) + "\n")
    with open(paths[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t"); w.writerow(["year", "pdf", "line", "section", "key", "name", "town", "role", "object", "profile", "verdict", "how", "candidates", "text"]); w.writerows(rows)
    held = [r for r in rows if r[10] != "line"]
    with open(paths[2], "w", encoding="utf-8") as fh:
        fh.write(f"# The T.E.K.A. offices, {a.tag}: the review\n\n`[tools/teka-roles-extract.py --tag {a.tag}; hits {os.path.basename(a.hits)}]`\n\n")
        fh.write("## The counts\n\n" + "\n".join(f"- **{k}**: {v}" for k, v in sorted(cnt.items())) + "\n\n")
        fh.write(f"## Held or not on the roster ({len(held)})\n\n" + "\n".join(
            f"- {r[0]} PDF {r[1]} l. {r[2]} · {r[3]} · «{r[13][:90]}» → {r[5]} ({r[6] or '—'}) · {r[10]}{' · ' + r[12] if r[12] else ''}" for r in held) + "\n")
    print("wrote:", ", ".join(os.path.relpath(p, ROOT) for p in paths))

if __name__ == "__main__":
    main()
