#!/usr/bin/env python3
"""The correspondents of the UEA yearbooks 1920–1922 («Interrilata Adresaro», cupel 32) read by tool: each entry's town,
person, occupation, address and wish to correspond, joined to the roster under the dowse runbook's D4c. Miles, 2026-12-16
(Ezri's hand-over 2026-12-15 23:1x; the editor 01:1x; the kind ruled 01:1x: the wish goes under {distro: …}, the disclaimer in the runbook's D4c
and the kinds' table, ocr/method/EVENT-KINDS-EO.tsv).

    tools/uea-jarlibro-korespondantoj-extract.py --hits HITS --tag TAG [--rulings R] [--years 1921] [--show PDF] [--write]

The list (1921 PDF 159, its key «Mallongigoj»): «Rimarkoj … Ili estas dividitaj jene: A. Korespondado per leteroj,
poŝtkartoj ktp. B. Korespondado pri specialaj temoj. C. Interŝanĝo de poŝtmarkoj kaj diversaj objektoj», country headings
in capitals («AŬSTRIO.»), one entry a person: «Innsbruck. — Sro Dro LUDURG CZACZKES, Südbahnstrasse 6/III. L PI kun
ekstereŭropanoj.», wrapped lines joined. The codes by the key: L letero, PK poŝtkarto, PI poŝtkarto ilustrita, PM
poŝtmarko, bfl poŝtmarko sur bildflanko, G gazeto, k. ĉ. l. kun ĉiuj landoj. The pages: from the heading to the last page
with entries (1920 PDF 193–218, 1921 PDF 159–206, 1922 PDF 235–276), LESS the pages with a prose share of 0.25 or more
(PAGE-KINDS-2026-12-15.tsv), which are the legiloj's (c32prozo): no entry is read twice. 1923–1936 print no such list.

Loaded as the groups' tool loads it: tools/oficiala-jarlibro-extract.py by importlib with «--set c32» in sys.argv (its
volumes, its folder, DX.SELF: the source's own lines never bear out its joins), its join and occupation test; not changed.
Lines, dated by the yearbook's year (the list is of that year's members, «pagintaj la kotizon por 1921»):
  {distro: korespondado per leteroj kaj ilustritaj poŝtkartoj, kun ĉiuj landoj; kun ekstereŭropanoj}
  {loĝado: ‹town›} with the printed address;  {profesio: …} for an Esperanto occupation
Writes, with --write, refusing to overwrite: facts-return-TAG-korespondantoj.md, korespondantoj-TAG.tsv,
KORESPONDANTOJ-REVIEW-TAG.md in dowse/uea-jarlibro-1920-1946/."""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
sys.argv = [_argv[0], "--set", "c32"]
_spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OJ)
sys.argv = _argv
DX, D = OJ.DX, OJ.D
assert OJ.SET == "c32" and D.endswith("uea-jarlibro-1920-1946"), "the c32 settings did not take"

RUNS = {1920: (193, 218), 1921: (159, 206), 1922: (235, 276)}
PROSE_CUT = 0.25
# the pages below the cut that the legiloj read in full all the same (c32prozo, as context of their neighbours; their lines in
# profiles/by-source/uea-jarlibro-1920-1946-prozo-dowse.md, 24 and 28 lines): theirs, not read again (2026-12-16 01:4x)
LEGILO_PAGES = {1922: {257, 265}}
TITLE = r"(?:S[!|][o0O]|S[rtfRTF]{0,2}[’'\"]?[o0O9]{1,2}|\$[rt][o0]|S\"[o0]|S-?ro|F-?ino|Fino|FSino|S-?ino|Sino|Dro|D-?ro|D\^?ro|Prof\.?|Pastro|Abato|Inĝ\.?)"
ENTRY = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-Ž][^—–]{1,60}?)\s*(?:[.,]?\s*[—–]+-?|\.(?=\s+" + TITLE + r"\s))\s*(?P<rest>(?:" + TITLE + r"\b.*|[A-ZÀ-Ž]{2,}.*|[A-ZÀ-Ž]\.\s*[A-ZÀ-Ž].*))$")
COUNTRY = re.compile(r"^\W{0,3}(?:[A-Za-zà-ž]{1,2}\s+)?([A-ZĈĜĤĴŜŬÀ-Ž][A-ZĈĜĤĴŜŬÀ-Ž -]{2,30}(?:IO|UJO|LANDO|ANDO|ONO|IKO|USONO)|[A-ZĈĜĤĴŜŬÀ-Ž]{4,})\s*[.;:,|]*\W{0,3}(?:[A-Za-z]\W{0,2})?$")
SECTION = re.compile(r"^\W{0,3}(?P<s>[ABC])\.\s*(?:Korespondado|Interŝanĝo|Intersanĝo|Interŝanĝ)")
PAGEHEAD = re.compile(r"^\W*(?:[—=-]\s*)?\d{1,4}\s*(?:[—=-]\W*)?$|^\W{0,4}$")
# a code, but never an initial («Rue P. L. Courrier», the second blind 40, E40); an initial is a LONE capital after a space, not the end of
# a surname or a floor («110/I. L») («CLERICO. PI k.(Ĝ. l.», E3, lost in k7); «LK.» is «L k.» («Rosenstrasse dc. LK. $ l.», E19)
CODE = re.compile(r"(?<![\wÀ-ž])(?<!(?<!\S)[A-ZÀ-Ž]\.\s)(?:LK(?=\.)|L(?!\.\s*[A-ZÀ-Ž][a-zà-ž])|PK|PI|Pi|PM|bfl)(?![\wÀ-ž])")
KCL = re.compile(r"k[.'’]?\s*\(?\s*[ĉcĈĜĝ6&$]+[.'’]?\s*[lL1|I]\b\.?|k\.\s*[ĉc&$]\.\s*[lL1|I]")
MEDIA = {"L": "leteroj", "PK": "poŝtkartoj", "PI": "ilustritaj poŝtkartoj", "PM": "poŝtmarkoj", "bfl": "poŝtmarko sur la bildflanko", "G": "gazetoj"}
BFL = {"bfl", "btl", "bil", "bfi", "bf1"}   # the key's «bfl» as the OCR reads it (the blind 40, E24; «bil» is no «bildoj»)
# the list's abbreviations (its key «Mallongigoj»), written out in the wish
ABBR = [(r"\binter[ŝs$]\.", "interŝanĝas"), (r"\bkol\.", "kolektas"), (r"\bdez\.", "deziras"), (r"\bkor\.", "korespondi"), (r"\bdiv\.", "diversajn"), (r"\bfot-aĵo", "fotografaĵo")]
SHOWNTITLE = re.compile(r"^(?:S[!|][o0O]|S[rtfRTF][o0O9]|\$[rt][o0]|S-?ro|[SFP]-?ino|FSino|[SF]ino|Sino|Fino)\s+")
TOWNPART = set("am an der de la le les sur upon on del di bei im ob nad pod sous sotto près pres en y i a d da do dos das van von ter ten via".split())


def pages_of(year):
    a, b = RUNS[year]
    pk = {}
    for r in csv.DictReader(open(os.path.join(D, "PAGE-KINDS-2026-12-15.tsv"), encoding="utf-8"), delimiter="\t"):
        if r["item"] == OJ.VOLS[year][0]: pk[int(r["pdf"])] = float(r["prose_share"] or 0)
    lp = LEGILO_PAGES.get(year, set())
    keep = [p for p in range(a, b + 1) if pk.get(p, 0) < PROSE_CUT and p not in lp]
    return keep, [p for p in range(a, b + 1) if pk.get(p, 0) >= PROSE_CUT or p in lp]


def entries(item, pages):
    """[(pdf, line, section, country, town, text)], wrapped lines joined; and the lines not known."""
    pl = DX.page_lines(item)
    out, unknown, sec, country, closed = [], [], "A", "", False
    prev_page = None
    for p in pages:
        prev_page = p   # a page left to the legiloj between: no run-on across it (the run-on below wants the page before)
        for n, l in pl.get(p, []):
            s = re.sub(r"\s*[|\]\[]\s*$", "", l.replace("^", "")).strip()
            s = re.sub(r"-\s+\S{1,2}$", "-", s)   # «kun bank- Ĵ»: a hyphen break with the OCR's junk after it
            if not s or PAGEHEAD.match(s) or (OJ.junk(s) and not CODE.search(s) and not KCL.search(s)): continue   # a codes-only line («L PI k.ĉ.l.») is no junk (the second blind 40, E21, E35)   # «l r», «I D S B»: the OCR's junk (the blind 40, E21, E12)
            m = SECTION.match(s)
            if m: sec = m.group("s"); continue
            m = COUNTRY.match(s)
            if m and not ENTRY.match(s): country = m.group(1).strip(); closed = True; continue
            m = ENTRY.match(s)
            # a town the OCR garbled at its first letter («(erveny-Kostelee. — St0 JIŘÍ ADAMEK», Ĉerveny-Kostelec; the blind
            # 40, E4): a line holding «— ‹title›» is still an entry
            m2 = None if m else re.match(r"^\W{0,3}(?P<town>[^—–]{2,60}?)\s*[.,]?\s*[—–]+-?\s*(?P<rest>" + TITLE + r"\b.*)$", s)
            if m or m2:
                mm = m or m2
                out.append([p, n, sec, country, mm.group("town").strip(" .,(|"), mm.group("rest").strip()]); closed = False; continue
            # a country heading closes the entry before it (the blind 40, E4, E6, E12, E21)
            if out and out[-1][0] in (p, p - 1) and not closed:
                t = out[-1][5]
                out[-1][5] = (t[:-1] if t.endswith("-") else t + " ") + s
                continue
            unknown.append((p, n, s))
    return [tuple(x) for x in out], unknown


def wish(sec, codes_text):
    """The {distro} object from the codes and what follows them."""
    t = codes_text.strip(" .;:|")
    # the OCR's forms of the codes (the second blind 40): quotes between them, «Pi», «LK.» for «L k.», letters glued before a code
    t = re.sub(r"[\"'’]", " ", t); t = re.sub(r"(?<![\wÀ-ž])P[il](?![\wÀ-ž.])", "PI", t); t = re.sub(r"(?<![\wÀ-ž])LK\.", "L k.", t)
    t = re.sub(r"(?<![\wÀ-ž])[A-Z]{1,3}(PI|PK|PM)(?![\wÀ-ž])", r"\1", t)
    t = re.sub(r"(?<![\wÀ-ž])(PI|PK|PM)(?=L|PI|PK|PM|k\.)", r"\1 ", t)   # glued codes, «PILk.&.1» (the blind 40, E16)
    t = re.sub(r"(?<![\wÀ-ž])L(?=PI|PK|PM)", "L ", t)
    kcl = bool(KCL.search(t))
    t2 = KCL.sub(" ", t)
    # the codes are a run at the start; the rest («kun bankoficistoj», «(portretoj)», «pri …») kept as printed
    toks, i = [], 0
    for m in re.finditer(r"\S+", t2):
        w = m.group(0).strip(".,;:|")
        if w in BFL: w = "bfl"
        if w in MEDIA or w in ("fot", "G"):
            toks.append(w.rstrip(".")); i = m.end(); continue
        break
    extra = re.sub(r"\s+", " ", t2[i:]).strip(" .;:,|")
    # codes after the subject («L PI pri kio ajn. PM», the blind 40, E22) join the media
    for m in re.finditer(r"(?<![\wÀ-ž])(L|PK|PI|PM|bfl|btl|bil)(?![\wÀ-ž])\.?", extra):
        toks.append("bfl" if m.group(1) in BFL else m.group(1))
    extra = re.sub(r"(?<![\wÀ-ž])(?:L|PK|PI|PM|bfl|btl|bil)(?![\wÀ-ž])\.?", " ", extra)
    extra = re.sub(r"\s+", " ", extra).strip(" .;:,|")
    for a_, b_ in ABBR: extra = re.sub(a_, b_, extra)
    # the OCR's noise is no subject: trailing marks and stray short tokens off; nothing kept without a word in small letters
    extra = re.sub(r"(?:\s*[|—–=]+\s*(?:\S{1,4}\s*){0,3})+$", "", extra).strip(" .;:,|")
    if not re.search(r"[a-zà-ž]{4,}", extra): extra = ""
    extra = re.sub(r"^(?:EG|lG|EPI)\b\s*", "", extra).strip(" .;:,|")   # the OCR's misreadings of a code at the run's end
    media = []
    for w in toks:
        x = MEDIA.get(w) or {"fot": "fotografaĵoj"}.get(w)
        if x and x not in media: media.append(x)
    verb = "interŝanĝo de" if sec == "C" else "korespondado per"
    obj = (f"{verb} {' kaj '.join([', '.join(media[:-1]), media[-1]] if len(media) > 1 else media)}" if media else "korespondado")
    if kcl: obj += ", kun ĉiuj landoj"
    if extra: obj += f"; {extra[:120]}"
    return obj.replace("{", "(").replace("}", ")")


# DO9 (the build-debt review of 2026-12-17; Miles, the editor 21:5x), on run k9:
# (2) the initials that open a name are never codes: «Sro L. ZILBERGLEJT, Orgodowa 46» gave the name «Sro» and the code L (22
#     entries), «C, L. POWELL» the name «C»; the codes are searched after the title and the initials that open the entry
# (5) a code after a floor or a house's letter («Parkstr. 22 I. PI», «Trappentreustr. 81 I. PI»: 23 codes left in the
#     address): CODE refuses a code after «X. », the initial before a name; after «‹digits› X. » the X is no initial; and «Pl»
#     (the OCR's PI, with no full stop after it: «Pl.» is a Platz or a place) is a code
LEADINIT = re.compile(r"^\W{0,3}(?:" + TITLE + r"\s+)*(?:[A-ZÀ-Ž]{1,2}[.,]\s*)+(?=[A-ZÀ-Ž][A-Za-zÀ-ž'’]|v\.|van\b|von\b|de\b|di\b|da\b)")
FLOORCODE = re.compile(r"(?<=\d\s[A-ZÀ-Ž]\.\s)(?:L|PK|PI|Pi|Pl|PM)(?![\wÀ-ž.])|(?<![\wÀ-ž])Pl(?![\wÀ-ž.])")

def first_code(rest):
    lead = LEADINIT.match(rest)
    pos = lead.end() if lead else 0
    ms = [m for m in (CODE.search(rest, pos), FLOORCODE.search(rest, pos)) if m]
    return min(ms, key=lambda m: m.start()) if ms else None

# (4) a wish left in the address before the codes («67 Lockwood Scar, dez. kor. por lernantoj 12-jaraj ‖ L PI», «…
#     inspektoro salutas siajn antaŭmilitajn korespondantojn»: 38): moved to the codes' text, after the name's chunk
WISHIN = re.compile(r"(?:[,;(]\s*|\s)(?=\(?(?:dez\.|deziras|kore\s+salutas|salutas|inter[ŝs$]\.|interŝanĝas|kolektas|kol\.|kor\.\s))")

def split_entry(rest):
    """(name, the chunks between, the codes' text)."""
    m = first_code(rest)
    head, codes = (rest[:m.start()], rest[m.start():]) if m else (rest, "")
    c1 = head.find(",")
    if c1 >= 0:
        w = WISHIN.search(head, c1 + 1)
        if w:
            st = w.start()
            # «kor.» is no verb: the wish begins at its chunk's start («…, sendas tutkoran saluton al siaj antaŭmilitaj kor.»,
            # «Leerschool (serĉas kor. por …»), where that chunk holds no figure (an address)
            if head[w.end():].startswith("kor.") or head[w.end():].startswith("(kor."):
                sep = max(head.rfind(",", 0, st), head.rfind(";", 0, st), head.rfind("(", 0, st))
                if sep > c1 and not re.search(r"\d", head[sep:st]): st = sep
            head, codes = head[:st], (head[st:].strip(" ,;") + " " + codes).strip()
    # an entry with no codes but a sentence («kore salutas siajn antaŭmilitajn korespondantojn …»)
    if not codes and re.search(r",?\s+G\.?$", head):   # gazettes alone («…, Dohany u. 14/16. G.», the second blind 40, E28)
        head, codes = re.sub(r",?\s+G\.?$", "", head), "G"
    if not codes:
        mm = re.search(r"[,.]\s+([a-zà-ž]{3,}\s+[a-zà-ž].*)$", head)
        pm = re.search(r"\.\s*(\([^()]{3,}\)?\.?)\s*$", head)
        if pm:   # a wish in brackets after the address («Herzogstrasse 36. (Esp. gazetojn, propagandilojn.)», the blind 40, E9, E27)
            head, codes = head[:pm.start()], pm.group(1)
        elif mm and re.search(r"\b[a-zà-ž]{3,}(?:as|is|os)\b", mm.group(1)) and not OJ.occupation(mm.group(1).split(",")[0]): head, codes = head[:mm.start()], mm.group(1)
        else:
            # what stands after the address, in small letters and no occupation («…, Agnesgatan 1, interŝ. akvarelaĵojn», «…,
            # Gubener Str. 28/II, fervojgaz.; fakvortojn …», the blind 40, E14, E36)
            ch = [c for c in re.split(r",\s*", head)]
            idx = max([k for k, c in enumerate(ch) if re.search(r"\d", c)] or [-1])
            if 0 <= idx < len(ch) - 1 and ch[idx + 1].strip()[:1].islower() and not OJ.occupation(ch[idx + 1]):
                head, codes = ", ".join(ch[:idx + 1]), ", ".join(ch[idx + 1:])
    h = re.sub(r"[{}·]", "", head.strip(" ."))
    h = re.sub(r"^(?:" + TITLE + r"\s+)+", "", h)   # «Sto», «St0», «S"0», «Sr0»: the OCR's titles, which split_name does not know
    # (1, DO9) an opening initial's full stop read as a comma cuts the name at it («J, COUCEIRO, c/o …», «S, HiLDA BOOCOCK, 84
    # Binnie Street», «F. H, RUPRECHT»: 88 entries of k9 named by the initial alone, 86 of them «ne en la nomaro», and 17 more)
    h = re.sub(r"^((?:[A-ZÀ-Ž]{1,2}\.?\s*[,.]\s*)+)(?=[A-ZÀ-Ž]|v\.|van\b|von\b|de\b|di\b|da\b)",
               lambda m: re.sub(r"\.?\s*[,.]\s*", ". ", m.group(1)), h)
    # a name in capitals ended by a full stop, the address after it with no comma («ANTON PISCHOVSKY. St. B. Direktion I/»)
    mm = re.match(r"^((?:[A-ZÀ-Ž][\wÀ-ž'’.-]*\s+){0,4}[A-ZÀ-Ž]{3,}[A-ZÀ-Ž'’-]*)\.\s+(\S.*)$", h)
    if mm and "," not in mm.group(1): h = mm.group(1) + ", " + mm.group(2)
    name, chunks = DX.split_name(h)
    return name, [c for c in chunks if c.strip(" .")], codes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--rulings", help="korespondantoj-held-rulings-TAG.tsv (the folder's triage, Ezri's rules): a «sama» lands as a line")
    ap.add_argument("--years"); ap.add_argument("--show", type=int)
    a = ap.parse_args()
    years = [int(y) for y in (a.years or "1920,1921,1922").split(",")]
    for y in years:
        if y not in RUNS: sys.exit(f"{y}: prints no Interrilata Adresaro read by this tool")
    if a.show:
        for y in years:
            item = OJ.VOLS[y][0]
            es, unk = entries(item, [a.show])
            for p, n, sec, country, town, t in es:
                name, chunks, codes = split_entry(t)
                print(f"{y} PDF {p} l. {n} · {sec} · {country} · {town} · «{name}» · {' | '.join(chunks)} · {{distro: {wish(sec, codes)}}}")
            for p, n, s in unk: print(f"{y} PDF {p} l. {n} · ?? «{s}»")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-korespondantoj.md"), ("tsv", f"korespondantoj-{a.tag}.tsv"), ("rev", f"KORESPONDANTOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, unknowns, left, cnt = [], [], [], [], collections.Counter()
    for y in years:
        item = OJ.VOLS[y][0]
        DX.SELF_KEY = OJ.KEYS[item]
        keep, legiloj = pages_of(y)
        left += [(y, p) for p in legiloj]
        es, unk = entries(item, keep)
        unknowns += [(y,) + u for u in unk]
        cnt["unknown lines"] += len(unk)
        date, proof = str(y), f"Interrilata Adresaro de la Jarlibro de UEA {y}"
        for p, n, sec, country, town, t in es:
            cnt["entries"] += 1
            name, chunks, codes = split_entry(t)
            if not name or not re.search(r"[A-ZÀ-Ž]", name): cnt["no name read"] += 1; rows.append([y, p, n, town, sec, country, name, t[:160], "", "held: nomo ne legita"]); continue
            tcore = re.sub(r"^(?:[a-zà-ž]{1,3}\s+)+", "", re.sub(r"\s*\(.*", "", town))   # the margin's noise before it («de Lyon», the second blind 40, E9)
            tcore = re.sub(r"\s+(?:[IVX]{1,5}|\d{1,3})\.?$", "", tcore).strip(" .,")   # a district (Wien XVIII), not «Forst i. L.» (the blind 40, E36)
            if any(w not in TOWNPART for w in re.findall(r"\b[a-zà-ž]{3,}\b", tcore)):
                cnt["held: urbo dubinda"] += 1; rows.append([y, p, n, town, sec, country, name, " | ".join(chunks), "", "held: urbo dubinda"]); continue
            label, verdict, how, cands = OJ.join(hits, item, p, name, tcore)
            ws = [w for w in re.findall(r"[A-Za-zÀ-ž'’-]{2,}", SHOWNTITLE.sub("", DX.clean_name(name) or name)) if w.lower() not in TOWNPART]
            if label and len(ws) >= 2:
                lw = {x for x in re.split(r"[-_ ]", DX.norm(label)) if x}
                if DX.norm(ws[-1]).replace("-", "") not in {x.replace("-", "") for x in lw} and not any(DX.norm(x) in lw for x in ws[-1].split("-")):
                    label, verdict = "", "held: ne la familia nomo"
            if verdict.startswith("held") and (y, p, name) in ruled:
                st, ru, why = ruled[(y, p, name)]
                if ru == "sama" and DX.profile(st): label, verdict, how = st, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
            cnt[verdict] += 1
            rows.append([y, p, n, town, sec, country, name, " | ".join(chunks) + (" ‖ " + codes if codes else ""), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(f"{town}. — {t}".split()[:12])
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «{proof}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
            shown = SHOWNTITLE.sub("", DX.clean_name(name) or name).strip() or name
            w = wish(sec, codes)
            lines.append(f"- $$$ {hp} **{date}** · {{distro: {w}}} · {shown} anoncis en la Interrilata Adresaro de UEA: {w}. · {anc} · {loc} · [?] · {conf}")
            occ = [r.strip(" .;:") for r in chunks if OJ.occupation(r) and not re.match(r"(?i)(?:apoteko|banko|firmo|magazeno|fabriko|vendejo|kafejo)\b", r.strip())]   # a workplace is no occupation (E37)
            addr = [r for r in chunks if not OJ.occupation(r) and not DX.DEGREE.match(r.strip()) and not re.fullmatch(r"\s*(?:[a-zà-ž]{1,6}\.\s*){1,4}", r)
                    and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))]
            if not any(re.search(r"\d", r) or DX.ADDR.search(r) for r in addr): addr = []
            if addr:
                where_ = ", ".join(addr).strip(" .;:|[")
                said = f"havas la poŝtan adreson {where_}" if OJ.BOX.search(where_) else f"loĝas ĉe {where_}"
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {tcore}}} · {shown} {said} ({tcore}). · {anc} · {loc} · [?] · {conf}")
            else:
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {tcore}}} · {shown} loĝas en {tcore}. · {anc} · {loc} · [?] · {conf}")
            for o in occ:
                lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()) + f"; pages left to the legiloj: {len(left)}")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-korespondantoj.md\n\n`[Written by tools/uea-jarlibro-korespondantoj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the «Interrilata Adresaro» of the UEA yearbooks {', '.join(map(str, years))} (cupel 32), the pages below a prose share of {PROSE_CUT}, roster persons only, each borne out by the profile (runbook D4c). The {{distro}} lines record what the person offered to correspond about or exchange, not a pastime (the editor 2026-12-16; runbook D4c, ocr/method/EVENT-KINDS-EO.tsv). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The correspondents of the UEA yearbooks 1920–1922, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-korespondantoj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"**The pages left to the legiloj** (prose share {PROSE_CUT} or more, c32prozo): " + ", ".join(f"{y} PDF {p}" for y, p in left) + "\n\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3] or '?'} · «{r[6]}» · {r[8]} · {r[9]}\n")
        fh.write(f"\n## Lines the parse did not know: {len(unknowns)}\n\n")
        for y, p, n, s in unknowns: fh.write(f"- {y}, PDF {p}, l. {n}: «{s[:160]}»\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    main()
