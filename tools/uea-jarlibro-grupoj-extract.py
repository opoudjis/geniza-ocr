#!/usr/bin/env python3
"""The groups («EG:» lines) of the UEA and IEL yearbooks 1920–1946 (cupel 32) read by tool: the persons each group's line
names, as its address («Adr.: NAME, address») or as its officers («Prez.: / Vicprez.: / Sekr.: / Kas.:»), joined to the
roster under the dowse runbook's D4c (the town mend of 2026-12-15 included). Miles, 2026-12-15 (Ezri's hand-over 23:1x;
the editor 23:3x).

    tools/uea-jarlibro-grupoj-extract.py --hits HITS --tag TAG [--years 1920,1921] [--show PDF] [--write]

A separate tool by Ezri's word (tools/oficiala-jarlibro-extract.py is not to be changed): it
loads that tool by importlib with «--set c32» in sys.argv, so its c32 settings hold (the volumes, the folder, DX.SELF: the
source's own lines never bear out its joins), and takes from its parse() the rows coded «EG», each with the town after
the town mend and its wrapped lines joined. A group row whose town was cleared stays without one (town_from_address passes
over «EG»): its persons are held «sen urbo».

What a group's line holds (LIST-LAYOUTS-2026-12-15-miles.md): «EG: „Group“. Adr.: NAME, address. Ejo: meeting place
(day hour).»; from about 1937 «EG: Group; Fondo: …; Stato: …; Prez.: NAME, address; Sekr.: NAME …». The line is cut at
its field marks; the group's name is what stands before the first. A person is read from the «Adr.» field and from each
officer's field; «Adr.: Ĉe la Del.» (the delegate's address), a street or a post box alone, and a body's name
(«Arbetare föreningen») name no person and make no line. Lines, dated by the address book's own date:
  {ofico: kontaktpersono de la grupo «…», ‹town›}   (the person at the group's address)
  {ofico: prezidanto / vicprezidanto / sekretario / kasisto de la grupo «…», ‹town›}
  {loĝado: ‹town›} with the printed address, where one follows the name
A group with no name before its marks is «la Esperanto-grupo». Writes, with --write, refusing to overwrite:
  dowse/uea-jarlibro-1920-1946/facts-return-TAG-grupoj.md   (the lines, for the assembler)
  dowse/uea-jarlibro-1920-1946/grupoj-TAG.tsv               (every person read, with its verdict)
  dowse/uea-jarlibro-1920-1946/GRUPOJ-REVIEW-TAG.md         (the counts, the held, the group lines no person was read from)"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
sys.argv = [_argv[0], "--set", "c32"]
_spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OJ)
sys.argv = _argv
DX, D = OJ.DX, OJ.D
assert OJ.SET == "c32" and D.endswith("uea-jarlibro-1920-1946"), "the c32 settings did not take"

# the field marks of a group's line, as the OCR leaves them («Adr,:», «Adar.:», «Zjo:», «jo:», «Eĵo:», «Adr. kaj Ejo:»; «Zjo:» alone,
# UEA 1923's München, read only from 2026-12-16 c32x: Jacob's group had stayed in Eiglmaier's «Ejo»);
# the officers' marks first among the person fields
OFFICERS = [("vicprezidanto", r"Vic-?\s?prez(?:idanto)?"), ("dua prezidanto", r"2\s?a\.?\s+Prez(?:idanto)?"),
            ("prezidanto", r"(?:[1ıl]\s?a\.?\s+)?Prez(?:idanto)?"), ("sekretario", r"(?:Honora-?\s?|Ĝen\.?\s?)?Sekr(?:etario)?"),
            ("kasisto", r"Kas(?:isto)?")]
OTHERS = (r"A[da]r(?:eso)?\.?\s*kaj\s+[E£][jĵ]o|A[da]?[ad]?r(?:eso)?|Z?[E£F]/?[jĵ/i][o0]|Z[jĵ][o0]|(?<=\s)jo|Sidejo|Kunvenoj|Fondo|Fondita|Stato|Kot(?:izo)?|"
          r"Organo|Honoraj\s+membroj|Pliaj\s+komitatanoj|Komitato|Estraro")
_ALT = "|".join(f"(?P<o{i}>{p})" for i, (_r, p) in enumerate(OFFICERS)) + f"|(?P<other>{OTHERS})"
MARK = re.compile(r"(?:(?<=[\s;.,|—„“”\"»])|^)(?:(?:" + _ALT + r")\s*[.,]?\s*[:;]|(?P<adrdot>A[da]?[ad]?r)\.\s+(?=[A-ZÀ-ŽĈĉ(]))")   # «Adr. Ĉe la Del», no colon (the blind 40, E8, E34)
EGHEAD = re.compile(r"^\W{0,3}E\s?[GC6]\s*[.:;]+\s*")
# no person: the delegate's (or an officer's) address, a street, a post box, a body
DELADR = re.compile(r"^\W{0,3}(?:[CĈUGÜOéc]e|ĉe)\s*la\b", re.I)
BOX = re.compile(r"^\W{0,3}(?:P\.?\s?O\.?\b|Box\b|Po[ŝs]t|Casilla|Caixa|Casella|Apartado|Postfach|Postbox|Boîte|Skrytka|Poste\s+restante)", re.I)
BODY = re.compile(r"(?i)\b(?:librer[ií]a|livraria|librairie|buchhandlung|bookshop|boekhandel|bokhandel|kirjakauppa|papeterie|firm[aoe]|caf[eé]|kafejo|restaurant|societ|asocio|grupo|klubo|rondo|unuiĝo|ligo|federacio|föreningen|forening|verein|verband|club|"
                  r"society|union|klub|kolo|sekcio|esperantejo|oficejo|biblioteko|librejo|lernejo|school|schule|hotel|restoracio)")
# a person's name: a title, initials, or a word in capitals, and no figure
TITLED = re.compile(r"(?i)^(?:[SFP]-?ino|FSino|[SF]ino|S-?ro|Sro|D-?r[oO0]|Dro|Dr\.?|Prof\.?|Pastro|Inĝ\.?|Ing\.?|Mag\.?|Rev\.?|Miss|Mrs\.?|Mr\.?)(?=[\s.])")
INITS = re.compile(r"\b[A-ZÀ-Ž]\.\s*(?:[A-ZÀ-Ž]\.\s*){0,2}(?:(?:de|van|von|der|den|ter|ten|le|la|du|di|da|del)\s+)*[A-ZÀ-Ž][\wÀ-ž'’-]{2,}")
CAPS = re.compile(r"\b[A-ZÀ-Ž]{3,}\b")
TWOWORDS = re.compile(r"^[A-ZÀ-Ž][a-zà-ž'’-]+(?:\s+[A-ZÀ-Ž][a-zà-ž'’-]+){1,3}$")


# a street first («Adr.: Rua „A. Jose Vieira 3», 1927 PDF 275)
STREETSTART = re.compile(r"(?i)^\W{0,2}(?:Rua|Rue|Via|Viale|Calle|Avenida|Av\.|Avenue|Str\.|Strada|Ul\.|ulica|Utca|Praça|Plaza|Place|Rambla|Paseo|Largo|Corso)\b")
# the OCR's forms of S-ro, S-ino, F-ino left in a name by split_name («Sto Orro BECK», «F-ino Wolfson»)
SHOWNTITLE = re.compile(r"^(?:S[rtf][o0O9]|S-?ro|[SFP]-?ino|FSino|[SF]ino|Sino|Fino)\s+")
# a group's name: in quotation marks, or with a word for a body («Laborista grupo», «Neŭtrala Esperantistaro 1906»)
GROUPWORD = re.compile(r"[„“”\"«»]|(?i:\b(?:grupo|societo|asocio|klubo|esperantistaro|rondo|rondeto|unuiĝo|ligo|sekcio|filio|federacio|verein|club|society|union)\b)")
# a town that is a sentence of the note («Gardenurbo kun pentrista», the blind 40, E36): a word in lower case that is no particle
TOWNPART = set("am an der de la le les sur upon on del di bei im ob nad pod sous sotto près pres en y i a d da do dos das van von ter ten".split())
OFFICEWORD = re.compile(r"(?i)^(vicprezidant|prezidant|sekretari|kasist)(?:in)?o$")
OFFICENORM = {"vicprezidant": "vicprezidanto", "prezidant": "prezidanto", "sekretari": "sekretario", "kasist": "kasisto"}


def looks_like_person(name, part="", rest=()):
    """A person's name, not a place, a street or a body. PART is the field's text before split_name took the title off
    («S-ro Bateman», «Dro Guyot», «Dir. Karl Wolf»: a title makes one surname enough); two or more capitalised words
    alone («Jan JAcoBs») only with an address after them. The join guards the rest (an exact roster hit borne out)."""
    # a body's name is no person, its figures before the OCR cleaning («Neütrala Esperantistaro 1906», the second 40, E24)
    if re.search(r"(?i)esperant|\b(?:grupo|societo|asocio|klubo|rondo|unuiĝo|ligo|sekcio|filio|federacio|verein|club|society|union)\b", name): return False
    n = (DX.clean_name(name) or "").strip(" .;:")   # the OCR's junk tokens out first («S"9 A. CLAVENNA»)
    if not n or re.search(r"[\d()\[\]]", n) or DX.STREET.search(n) or BODY.search(n): return False
    if len(n.split()) > 6 or len(re.sub(r"[^A-Za-zÀ-ž]", "", n)) < 3: return False
    if TITLED.match(part.strip(" .;:|“\"„«")) or re.match(r"^Dir\.\s", part.strip()): return True
    if INITS.search(n) or CAPS.search(n) or TWOWORDS.match(n): return True
    return bool(rest) and bool(re.fullmatch(r"[A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s+[A-ZÀ-Ž][\wÀ-ž'’-]+){1,3}", n))


def group_name(head):
    """The group's name, or a district in brackets marked «(…)» («(Wood-Green)», «(Charing Cross)»: London's districts)."""
    g = re.sub(r"[„“”\"»«‚]", "", head).strip(" .,;:—–-|")
    m = re.fullmatch(r"\(([^()]{2,40})\)", g)
    if m: return "(" + m.group(1).strip() + ")"
    g = re.sub(r"\s+", " ", g)
    g = re.sub(r"[.,;]?\s*Fond(?:o|ita)\b.*$", "", g).strip(" .,;:")   # «Sydney Esperanto Society. Fondo 1909» (the third blind 40, E28)
    if g[:1].islower(): return ""   # «fondita en 1906»: no name
    if len(re.sub(r"[^A-Za-zÀ-ž]", "", g)) < 4: return ""
    return g[:80].rstrip(" ,;:")


def tail_group(text):
    """(text without the group, group's name) where TEXT ends in a group's name after a sentence's end, a comma or «?»; a
    quoted name kept whole across the abbreviations inside it («“Soc. de Esp. Laboristoj”»); else (text, "")."""
    # also a quoted name closing the field after a word, its bracket or sentence left open by the OCR («Ejo: Hotel Weisser
    # Schwan, Markt (1a kaj 3a “Laborista Grupo”. Adr.: A. Friebel», UEA 1928 Pirna; «Zweigertstrasse 389 “Laborista
    # grupo”, Adr.: FRIEDRICH SULT», UEA 1925 Essen; Ezri's final parse, 2026-12-16)
    # and (2026-12-17, the debt review's DO3; the second blind 40's build debt) a group named by a body word and a quoted
    # name, run on to the address before it with no full stop («… Friedrichstrasse Katolika grupo „Antaŭen kun kredo”.
    # Prez.: …»): cut before its capitalised words
    pieces = re.split(r"(?<=[.!?|”“\"»])\s+(?=[„“\"«A-ZÀ-Ž])|(?<=[,?])\s+(?=[„“\"«])|(?<=[\wÀ-ž])\s+(?=[„“«][A-ZÀ-Ž][^”»„“«]{2,60}[”»][.,]?\s*$)"
                      r"|(?<=[\wÀ-ž])\s+(?=(?:[A-ZÀ-Ž][\wÀ-ž.-]*\s+){0,3}(?i:grupo|societo|klubo|rondo|asocio|unuiĝo|ligo|sekcio|verein|club|society)\s+[„“«\"][^”»„“«]{2,60}[”»\"][.,]?\s*$)", text.strip())
    # never cut inside an open bracket («“Loka grupo de Ilepo” (Internacia Ligo Esp. PoStofieistoj).», UEA 1923 München:
    # «Esp.» then a capital had cut the name's bracket in two, and Jacob stayed under the group before, c32w)
    merged = []
    for pc in pieces:
        if merged and merged[-1].count("(") > merged[-1].count(")"): merged[-1] += " " + pc
        else: merged.append(pc)
    pieces = merged
    k = len(pieces) - 1
    while k > 0 and re.search(r"[”\"»]", pieces[k]) and not re.search(r"[„“«]", " ".join(pieces[k:]).split("”")[0] if "”" in pieces[k] else pieces[k]):
        k -= 1
    last = " ".join(pieces[k:])
    if k > 0 and GROUPWORD.search(last) and not re.search(r"\d", last):
        return " ".join(pieces[:k]), group_name(last)
    return text, ""


def fields(text):
    """[(role, segment text from its mark, segment content, group name)]: the line cut at its marks, each field with the group
    it belongs to."""
    s = EGHEAD.sub("", text).strip(" |")
    ms = list(MARK.finditer(s))
    head = s[:ms[0].start()] if ms else s
    segs = []
    # a person printed straight after «EG:», with no «Adr.» (1939 PDF 191, «EG: F. A. Fuller, 79 Briar Road, Amthorpe.
    # Ejo: …»): the group's address person, the group unnamed; only with an address after the name, so that a group's
    # name in capitals is not taken for one
    hg = ""
    hn, hrest = DX.split_name(re.sub(r"[{}·„“”\"»«‚]", "", head))
    if hrest and looks_like_person(hn, head, hrest) and any(re.search(r"\d", r) or DX.ADDR.search(r) or DX.STREET.search(r) for r in hrest):
        hc, hg = head.strip(), ""
        if ms:   # a group named at the end of the head, before the first mark (the second 40, E27: «…, “Soc. de Esp. Laboristoj”. Adr.: …»)
            hc, hg = tail_group(hc)
        segs.append(("kontaktpersono", head.strip(), hc.strip(" .;,|—"), ""))
        head = ""
    group = group_name(head) if head else (hg if segs else "")
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(s)
        role = next((OFFICERS[k][0] for k in range(len(OFFICERS)) if m.group(f"o{k}")), None)
        mk = m.group("other") or ("Adr" if m.group("adrdot") else "")
        if role is None:
            if re.match(r"A[da]?[ad]?r", mk): role = "kontaktpersono"   # «Adr.», «Adar.», «Aar.» (1920 PDF 117)
            elif re.match(r"Honoraj\s+membroj", mk): role = "honora membro"   # (2026-12-17, DO3: not read before; as the boards' tool)
            else: role = "—"   # a field that names no person (Ejo, Fondo, Stato…)
        content = s[m.end():end]
        # A SECOND GROUP named at the end of this field, before the next mark (the parse runs a town's next group line on
        # to the first: «Adr.: Ĉe la Del. “Laborista Grupo”. Adr.: Sro W. STEIN», the blind 40 of 2026-12-16, E1, E8, E24,
        # E26, E34): the fields after it are that group's, and its name is cut from this field
        newg = ""
        if i + 1 < len(ms):
            content, newg = tail_group(content)
        segs.append((role, s[m.start():end].strip(), content.strip(" .;,|—"), group))
        if newg: group = newg
    # AN EMPTY «Adr.:» STRAIGHT BEFORE AN «Ejo:» THAT OPENS WITH A PERSON (Ezri's final parse, 2026-12-16: «Adr.: Ejo: Dro W.
    # HINSENKAMP, advokato kaj notario, Zweigertstrasse 39 …», UEA 1925 and 1926, Essen; «Adr.: Ejo: PAUL MERTENS, …»): the
    # OCR moved the meeting place, and the person is the group's contact, as in c32m; a venue is no person (looks_like_person)
    for i in range(len(segs) - 1):
        r0, r1 = segs[i], segs[i + 1]
        if r0[0] == "kontaktpersono" and not r0[2] and r1[0] == "—" and re.match(r"E[jĵ]o", r1[1]) and r1[2]:
            first = re.split(r",?\s+ankaŭ\s+|;\s*", r1[2])[0].strip(" .;,|")
            n, rest = DX.split_name(re.sub(r"[{}·„“”\"»«‚]", "", first))
            # a hall or a town is no person («Adr. Ejo: Milton Hall, Deansgate», «Dennett Hall», «Salle Foulloy», «Osaka»; the
            # c32q check): no venue word, and a one-word name only in capitals
            if re.search(r"(?i)\b(?:hall|halls|house|rooms?|saal|salle|hotel|h[oô]tel|caf[eé]|kafejo|restaura\w*|restoracio|gast\w*|lernejo|school|schule|institut\w*|klubo?|club|kirche|church|preĝejo|lokalo|ĉambro)\b", n + " " + first.split(",")[0]) \
                    or (len(n.split()) < 2 and not re.fullmatch(r"[A-ZÀ-Ž'’-]{3,}", n.strip(" .")) ):
                continue
            if rest and looks_like_person(n, first, rest) and any(re.search(r"\d", x) or DX.ADDR.search(x) or DX.STREET.search(x) for x in rest):
                segs[i] = (r0[0], r0[1] + " " + r1[1], r1[2], r0[3]); segs[i + 1] = ("—", r1[1], "", r1[3])
    return segs


def persons(segs):
    """[(role, anchor text, name, rest chunks, why-not)] for the person fields; why-not is set when no person is read."""
    out = []
    for role, raw, c, grp in segs:
        if role == "—": continue
        if not c: continue   # «Adr.: Sekr.: NAME»: the officer's own field follows
        # a bracket in a name is the OCR's («[DA HORNUNG», «Fino [DA»: the line then began with «[», read by the assembler
        # as the theme field, and 14 lines of Hornung and Dziedzic were held back, 2026-12-16 03:2x; built 2026-12-17)
        c = re.sub(r"(?<![\w])\[(?=[A-ZÀ-Ž])", "I", c) if re.search(r"\[[A-ZÀ-Ž]{1,3}\b", c) else c
        if role == "honora membro":   # the honorary members: names only, run on with commas or «kaj» (DO3)
            for part in re.split(r",|;|\s+kaj\s+", c):
                part = part.strip(" .;,|")
                name, rest = DX.split_name(re.sub(r"[{}·]", "", part)) if part else ("", [])
                if part and looks_like_person(name, part, []) and not rest:
                    out.append((role, raw, name, [], "", grp))
                elif part:
                    out.append((role, raw, "", [], "ne persono: «" + part[:40] + "»", grp))
            continue
        for part in re.split(r",?\s+ankaŭ\s+|;\s*", c):
            part = part.strip(" .;,|")
            if not part: continue
            if DELADR.match(part): out.append((role, raw, "", [], "ĉe la delegito (aŭ alia)", grp)); continue
            if BOX.match(part): out.append((role, raw, "", [], "poŝtkesto", grp)); continue
            if re.match(r"^\W{0,2}\d", part) or STREETSTART.match(part): out.append((role, raw, "", [], "nur adreso", grp)); continue
            name, rest = DX.split_name(re.sub(r"[{}·]", "", part))
            if not looks_like_person(name, part, rest):
                out.append((role, raw, "", [], "ne persono: «" + name[:40] + "»", grp)); continue
            # the group's office printed where an occupation stands («Adr.: F-ino M. Avanzini, sekretariino, 4, …»): the
            # office is the role, not an occupation
            if rest and role == "kontaktpersono":
                m = OFFICEWORD.match(rest[0].strip(" .;:"))
                if m: role, rest = OFFICENORM[m.group(1).lower()], rest[1:]
            out.append((role, raw, name, rest, "", grp))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--rulings", help="grupoj-held-rulings-TAG.tsv (dowse/uea-jarlibro-1920-1946/grupoj_held_triage_2026_12_15.py, Ezri's triage rules): a «sama» lands as a line, its reason marked as the tool's; «alia» and «ne en la listo» are recorded as the verdict, no line")
    ap.add_argument("--years"); ap.add_argument("--show", type=int, help="print the reading of this PDF page's group lines, and stop")
    a = ap.parse_args()
    years = [int(y) for y in (a.years or ",".join(str(y) for y in OJ.VOLS)).split(",")]
    for y in years:
        if y not in OJ.VOLS: sys.exit(f"{y}: no such volume")
    if a.show:
        for y in years:
            out, _u = OJ.parse(OJ.VOLS[y][0], a.show, a.show)
            for p, n, town, where, code, t in out:
                if code != "EG": continue
                segs = fields(t)
                # the block whole: a cut at 160 characters hid a block the parse had cut short (Hinsenkamp, 2026-12-16)
                print(f"{y} PDF {p} l. {n} · {town or '?'} · {t}")
                for role, raw, name, rest, why, g in persons(segs):
                    print(f"     {role} de «{g or 'la Esperanto-grupo'}»: «{name}» · {' | '.join(rest)}" if name else f"     {role}: — {why}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-grupoj.md"), ("tsv", f"grupoj-{a.tag}.tsv"), ("rev", f"GRUPOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, nobody, cnt = [], [], [], collections.Counter()
    for y in years:
        item, pa, pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]   # this volume's own lines bear nothing out
        out, _u = OJ.parse(item, pa, pb)
        held_pages = OJ.mixed_pages(item, pa, pb)
        # the towns this volume prints, and the big towns, for the town guard below
        known = {r[2] for r in out if r[2] and len(r[2]) >= 4 and OJ.not_a_town(r[2]) is False} | OJ.BIGTOWNS
        for p, n, town, where, code, t in out:
            if code != "EG": continue
            cnt["group lines"] += 1
            segs = fields(t)
            ps = persons(segs)
            if not any(x[2] for x in ps):
                cnt["group lines naming no person"] += 1
                nobody.append((y, p, n, town, t, "; ".join(x[4] for x in ps) or "neniu adreso aŭ oficisto"))
            for role, raw, name, rest, why, g in ps:
                if not name: cnt[f"no person: {why.split(':')[0]}"] += 1; continue
                cnt["persons read"] += 1
                gshown = f"«{g}»" if g else ""
                if p in held_pages:
                    cnt["held: kolumnoj kunfluintaj"] += 1; rows.append([y, p, n, town, role, g, name, " | ".join(rest), "", "held: kolumnoj kunfluintaj"]); continue
                if not town:
                    cnt["held: sen urbo"] += 1; rows.append([y, p, n, "", role, g, name, " | ".join(rest), "", "held: sen urbo"]); continue
                # THE TOWN GUARD (the blind 40 of 2026-12-16, E15, E36; the wrong town is the parse's, Ezri's fix to come): a
                # town with a word in lower case that is no particle is a sentence of the note («Gardenurbo kun pentrista»); an
                # address that ends in another town the volume prints («…, Wien XIII» under «Waidhofen a. Thaya») contradicts it
                # also a quote mark or a street's or a venue's word in it («Josty“, Potsdamer Platz, Berlin W g», «Road, Wood Green,
                # N», «Dijk, Geheelonthouders Koffiehuis, Lijnmarkt»: the third blind 40, E15; not «Eberstadt an der Bergstrasse»)
                if any(w not in TOWNPART for w in re.findall(r"\b[a-zà-ž]{2,}\b", town)) or re.search(r"[„“”\"»«]|(?i:\b(?:platz|stra(?:ss|ß)e|street|road|lane|square|school|hall|koffiehuis|kafejo|caf[eé])\b)", town):
                    cnt["held: urbo dubinda"] += 1; rows.append([y, p, n, town, role, g, name, " | ".join(rest), "", "held: urbo dubinda (noto)"]); continue
                atown = next((m.group(1) for r_ in reversed(rest) for m in [re.match(r"^\s*([A-ZÀ-Ž][\wÀ-ž'’]+)(?:[ -](?:[IVXL]+|\d{1,2}|[A-Z]{1,2}\s?\d{0,2}))?\.?\s*$", r_)] if m and m.group(1) in known), "")
                if atown and atown != town and atown not in town:
                    cnt["held: urbo dubinda"] += 1; rows.append([y, p, n, town, role, g, name, " | ".join(rest), "", f"held: urbo dubinda (la adreso: {atown})"]); continue
                label, verdict, how, cands = OJ.join(hits, item, p, name, town)
                # A JOIN ON A FORENAME IN CAPITALS (the blind 40, E11: «Sro FRIEDRICH DEITERS» joined to FRIEDRICH): the profile's
                # name must be the printed name's last word, where two or more are printed
                ws = [w for w in re.findall(r"[A-Za-zÀ-ž'’-]{2,}", SHOWNTITLE.sub("", DX.clean_name(name) or name)) if w.lower() not in TOWNPART]
                if label and len(ws) >= 2:
                    lw = {x for x in re.split(r"[-_ ]", DX.norm(label)) if x}
                    if DX.norm(ws[-1]).replace("-", "") not in {x.replace("-", "") for x in lw} and not any(DX.norm(x) in lw for x in ws[-1].split("-")):
                        label, verdict = "", "held: ne la familia nomo"
                # THE TRIAGE'S RULING on a surname-alone hold (Ezri's rules, the editor 23:5x)
                if verdict.startswith("held") and (y, p, name) in ruled:
                    st, ru, why = ruled[(y, p, name)]
                    if ru == "sama" and DX.profile(st): label, verdict, how = st, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                    elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
                cnt[verdict] += 1
                rows.append([y, p, n, town, role, g, name, " | ".join(rest), cands, verdict])
                if not label: continue
                head, _t, hp = DX.profile(label)
                office = (f"{role} de la Esperanto-grupo {g}" if g.startswith("(") else f"{role} de la grupo {gshown}" if g else f"{role} de la Esperanto-grupo")
                loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
                anc = " ".join(raw.split()[:12])
                thin = how.startswith("la inicialoj") and len(how.split()) == 3
                conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «{proof}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
                shown = SHOWNTITLE.sub("", DX.clean_name(name) or name).strip() or name
                lines.append(f"- $$$ {hp} **{date}** · {{ofico: {office}, {town}}} · {shown} estas {office} en {town}. · {anc} · {loc} · [G] · {conf}")
                # a workplace is no occupation («apoteko», the third blind 40, E12; the correspondents' tool's rule)
                isocc = lambda r: OJ.occupation(r) and not re.match(r"(?i)(?:apoteko|banko|firmo|magazeno|fabriko|vendejo|kafejo)\b", r.strip())
                occ = [r.strip(" .;:") for r in rest if isocc(r)]
                addr = [r for r in rest if not isocc(r) and not DX.DEGREE.match(r.strip()) and not re.fullmatch(r"\s*(?:[a-zà-ž]{1,6}\.\s*){1,4}", r)
                        and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))]
                if not any(re.search(r"\d", r) or DX.ADDR.search(r) for r in addr): addr = []
                if addr:
                    where_ = ", ".join(addr).strip(" .;:|[")
                    said = f"havas la poŝtan adreson {where_}" if OJ.BOX.search(where_) else f"loĝas ĉe {where_}"
                    lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {town}}} · {shown} {said} ({town}). · {anc} · {loc} · [?] · {conf}")
                for o in occ:
                    lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-grupoj.md\n\n`[Written by tools/uea-jarlibro-grupoj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the groups («EG») of the UEA and IEL yearbooks’ delegates’ address books (cupel 32), their address persons and officers, {', '.join(map(str, years))}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The groups of the UEA and IEL yearbooks 1920–1946, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-grupoj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every person read: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3] or '?'} · {r[4]}: «{r[6]}» · {r[8]} · {r[9]}\n")
        fh.write(f"\n## Group lines naming no person: {len(nobody)}\n\n")
        for y, p, n, town, t, why in nobody: fh.write(f"- {y}, PDF {p}, l. {n} · {town or '?'}: «{t[:160]}» · {why}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    main()
