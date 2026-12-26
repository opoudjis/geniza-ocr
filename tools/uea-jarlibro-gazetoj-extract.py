#!/usr/bin/env python3
"""The editors of the periodicals in the UEA and IEL yearbooks 1920–1931 (cupel 32), read by tool (runbook D4c; Miles,
2026-12-16; the editor 16:3x, after the ruling of 16:2x that the yearbook lists are carried on to make the data
usable downstream; the inspection: dowse/uea-jarlibro-1920-1946/LIST-LAYOUTS-2026-12-15-miles.md, list (4a)).

The pages are those LIST-KINDS-2026-12-15-miles.tsv classes «gazetoj». 1920–1931 print each periodical as a short run-on
paragraph:

    Espero Teozofia. Organo de Teozofia Esperanta Ligo Dumonata. F. 1921, 8 p., 24X15 em. Red.: V. CiMa. Adr.: Krakovska
    ulica 17, Praha lI (Cehoslovakio). Ab.: 5 Fr. francaj …

An entry opens with the title at a line's start, then a period, on a line (or the next) that names the kind of
periodical (Organo, Monata, Dumonata, Semajna, revuo, bulteno …) or its founding («F. 1921»). The editors are read from
«Red.:» (the OCR's «/ed.:», «ed.:», «Ked.:») to «Adr.» or «Ab.»; several at «kaj» or a comma. 1932–1937 print a table
(«Nomo | Subtitolo | Apero …»): not read by this tool (counted in the review).

The persons are joined as the other list tools join them (Ezri's join, tools/oficiala-jarlibro-extract.py loaded with
«--set c32» and not changed); the surname-alone holds go through Ezri's triage (grupoj_held_triage_2026_12_15.py --stem
gazetoj), then this tool's «--rulings».

  uea-jarlibro-gazetoj-extract.py --show YEAR PDF
  uea-jarlibro-gazetoj-extract.py --hits H --tag T [--rulings R] [--write] [--dump FILE]
"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
sys.argv = [_argv[0], "--set", "c32"]
_spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OJ)
_spec = importlib.util.spec_from_file_location("gx", os.path.join(ROOT, "tools", "uea-jarlibro-grupoj-extract.py"))
GX = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(GX)
sys.argv = _argv
DX, D = OJ.DX, OJ.D
assert OJ.SET == "c32" and D.endswith("uea-jarlibro-1920-1946"), "the c32 settings did not take"
KINDS = os.path.join(D, "LIST-KINDS-2026-12-15-miles.tsv")
LAST_RUNON = 1931

# (the Fable analysis FABLE-ANALYSIS-GAZETOJ-LAYOUTS-2026-12-16.md, its mechanism (f): «Ĉiusemajna», «Kvaronjara», «organ», «Orgaan»,
# the OCR's «gazelo», «Monala»; the founding as «F.: 1923» and garbled «P.:», «/.:», «$'.:», «l'.:», «W.:», FMARK)
KINDWORD = re.compile(r"(?i)\b(?:[ĉc]iu)?(?:monata|monala|dumonata|duonmonata|trimonata|kvaronjar[ae]|semajna|dusemajna|"
                      r"neregule|revuo|bulteno|gazeto|gazelo|ĵurnalo|aperas|eldonata|organ[oe]?|orgaan)\b")
FMARK = re.compile(r"(?:^|[\s(,;—])(?:[FP]F|[FPW]'?|l'|/|\$')\s?[.,]\s?:?\s*(?:1[89gr][\dglo]{2}\b|—)")
# a title ends at a full stop (not after a lone capital, «La Interligilo de P. T. T.», E33; not «Esp.»), or at the line's end: mechanism (a), a title alone on its line) or at a comma before a lower-case
# word («Esperanto-Junularo, gazeto de …», mechanism (b))
START = re.compile(r"^\W{0,3}(?:[a-z]{1,2}\s+|[A-ZĴŜ]\s+(?=[A-Z„“\"«]))?[„“\"«‚]?(?P<title>(?:La\s+|The\s+|Le\s+|Die\s+|Der\s+|Het\s+|El\s+|Il\s+)?[A-ZÀ-ŽĈĜĤĴŜŬ](?:[^.:;]|(?<=[\s'’.][A-Z])\.|(?<=Esp)\.){1,70}?)[”\"»“]?(?:(?:(?<![\s'’.][A-Z])|(?!\.\s?[A-Z]\.))(?<!Esp)\.(?:\s+(?P<rest>.*))?|,(?=\s+[a-zĉĝĥĵŝŭ])\s*(?P<crest>.*))$")
# a section's heading: one capitalised adjective or plural («Blindula», «Pedagogia», «Militrezistantoj», «Gazetoj»), or two joined by
# «kaj» («Posta kaj Telegrafa», E33), with the margin's debris and a full stop or comma around it; it closes the entry before
HEADING = re.compile(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{2,}(?:a|aj|oj)(?:\s+kaj\s+[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{2,}(?:a|aj|oj))?"
                     r"|[A-ZĈĜĤĴŜŬ]{2,}(?:IO|UJO|ANDO|IKO|ILO|ALO|ANIO)(?:\s+[A-ZĈĜĤĴŜŬ]+)?")   # a country («BELGIO», «AFRIKO», «NOVA ZELANDO»)
# a subscription's tail sentence never opens an entry (mechanism (e): «Speciala aranĝo por ĉiuj landoj.», «Minimume 4 Orfrankoj.»)
TAIL = re.compile(r"^\W*(?:Nur|Po[ŝs]\w*|Speciala|Specimen\w*|Senpag\w*|Abonebla|Aldon\w*|Favoraj|Minimume|Ricevebla|Vidu|Po[ŝs]t\w*|Por|Kun|Prezo|Unuopa\w*|Ekzempler\w*)\b|^[^.]*(?<![^\W\d_])\d+(?![^\W\d_])|\((?:[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+(?:io|ujo|lando|ando|iko|ilo)|Svis|Angl)\w*\.?\)")   # an address's tail («VICARAGE, Huddersfield (Anglolando).»)
# «Red.:», «/ed.:», «ed.:», «Ked.:», «Red,:», «Redaktoro:», «Red.-Adm.:»; never «Redakcio» (the office)
RED = re.compile(r"(?:(?<=[\s.;,|])|^)(?:[A-Z]?[RKPM/I]\s?)?e\s?d(?:aktor(?:o|oj|ino))?\s*[.,]?\s*(?:-\s*Adm\.?\s*|kaj\.?\s*A\s?d\s?[rm]\.?\s*)?[:;]")   # «Ped.:», «Red. kaj Adr.:»
ABM = re.compile(r"(?:^|[\s.;])[XĤ]?A\s?[bdDĤ]{1,2}\s?[.,]\s*[:;]?|\bAbon\w*|\bJarabono|\bAD\.")
DESCR = re.compile(r"(?i)(?:oficiala|organo|speciala|internacia\s+revuo|monata|dumonata|semajna|revuo\s+de|bulteno\s+de|informilo)\b")
RED_END = re.compile(r"[.;]?\s*(?:A\s?d\s?r|A\s?[bdD]\s?\.|Abon|Adm(?:inistr)?\w*\s*[.:]|Eldon\w*\s*[.:])")
NAMELIKE = lambda c: re.search(r"[A-ZÀ-Ž]{3}|[A-ZÀ-Ž]\.\s*[A-ZÀ-Ž]", c) and not re.search(r"\d", c) and not DX.STREET.search(c) and len(c.split()) <= 6
TITLES = r"(?i:Ĉefpastro|Cefpastro|Pastro|Pro|Dro|D-ro|Dr\.?|Prof\.?|Sro|S-ro|Sino|S-ino|Fino|F-ino|Inĝ\.?|Mag\.?)"


FILLED = []


def kind_pages():
    """The «gazetoj» pages of LIST-KINDS, and (1920–1931) the pages of a hole of up to three pages inside a run of them that
    carry a periodical's fields: LIST-KINDS leaves out 1923 PDF 86, 87, 89, 1924 PDF 162 and 1928 PDF 139, and classes 1931
    PDF 99 «organizoj kaj estraroj» (found 17:1x after the Fable analysis); the tool cut an entry at each hole."""
    pp = collections.defaultdict(list)
    for r in csv.DictReader(open(KINDS, encoding="utf-8"), delimiter="\t"):
        if r["kind"] == "gazetoj": pp[int(r["year"])].append(int(r["pdf"]))
    del FILLED[:]
    for y, ps in pp.items():
        if y > LAST_RUNON or y not in OJ.VOLS: continue
        ps.sort(); pl = None
        for a, b in zip(ps[:], ps[1:]):
            if not 1 < b - a <= 4: continue
            pl = pl or DX.page_lines(OJ.VOLS[y][0])
            for q in range(a + 1, b):
                txt = " ".join(OJ.clean(x) for _n, x in pl.get(q, []))
                if RED.search(txt) or FMARK.search(txt) or ABM.search(txt): ps.append(q); FILLED.append((y, q))
    return {y: sorted(v) for y, v in pp.items()}


def entries(item, pages):
    """[(title, [(pdf, line, raw)], text, offsets)]."""
    pl = DX.page_lines(item)
    out, cur, last, prevs, prevpn = [], None, None, "", (0, 0)
    # open_ok: after an entry's subscription («Ab.:», which may run several lines: mechanism (c)) or a section's heading, until
    # the next field, a line opening with a capitalised title opens the next entry with or without a word for the kind
    # (the first blind 40, 2026-12-16ga2); prov: the entry in hand was opened so, and has no field yet
    st = {"open_ok": False, "prov": False}
    def close():
        if cur and cur[1]: out.append(cur)
    def fielded(t):
        return bool(RED.search(t) or FMARK.search(t) or ABM.search(t) or re.search(r"(?:^|[\s.;—])A\s?d\s?[rm]\s?\.", t))
    for p in pages:
        if last is not None and p != last + 1:
            close(); cur = None; st["open_ok"] = False
        last = p
        lines = [(n, OJ.clean(raw)) for n, raw in pl.get(p, [])]
        for k, (n, s) in enumerate(lines):
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", s).strip()
            if not s or OJ.junk(s): continue
            core = re.sub(r"[\s.,|\]\[]+$", "", re.sub(r"^(?:[^\w„“\"«]+|[A-Za-zĵŝ]\s+(?=[A-ZĈĜĤĴŜŬ]))+", "", s))
            if HEADING.fullmatch(core) and not KINDWORD.fullmatch(core) and not DESCR.match(core):
                close(); cur = None; st["open_ok"] = True; st["prov"] = False; st["orphan"] = None
                prevs, prevpn = s, (p, n); continue
            m = START.match(s)
            if m and not m.group("title")[:1].isupper(): m = None          # «ı0 Fr. sv. jare.»: «ı» is not a capital
            if m and TAIL.search(s): m = None
            # the second blind 40 (2026-12-16gb2): a line continuing a hyphen break («por per-» / «Ĵ fektigo en la lingvo.», E25),
            # a lone letter before a lower-case word, a title with an unmatched closing bracket («SOĈNE)», E22) never open
            if m and (re.search(r"\w-$", prevs) or re.match(r"[A-ZĈĜĤĴŜŬ]\s+[a-zĉĝĥĵŝŭ]", m.group("title"))
                      or m.group("title").count(")") > m.group("title").count("(")): m = None
            rest = (m.group("rest") or m.group("crest") or "") if m else ""
            if m and re.match(r"\W*(?:A\s?[bdD]{1,2}\s?\.|Adr|Adm|Abon)", rest): m = None   # a field straight after: an address's tail
            nxt = next((x for _n, x in lines[k + 1:k + 3] if x.strip()), "")
            # a subtitle run on from the line before («Organo de Vegetara Ligo … kaj de Movado por» / «Casta Vivo. Kvaronjare.»);
            # not after a subscription or a heading (mechanism (d): «Lo IL. mno», an «Ab.:» line that lost its full stop)
            if m and cur is not None and not st["open_ok"] and prevs and re.search(r"[a-zà-ž,]$", prevs) and not re.search(r"[.!?”\"»]$", prevs) and len(prevs.split()) >= 3: m = None
            # a line after an entry's title alone, with no field and no word for the kind, is its subtitle
            haskind = bool(KINDWORD.search(rest) or FMARK.search(rest) or (not rest.strip() and (KINDWORD.search(nxt) or FMARK.search(nxt))))
            if m and cur is not None and len(cur[1]) == 1 and not fielded(cur[2]) and not haskind and not st["prov"]: m = None
            # a title that is only the kind of periodical («Monata.»): the title stood on the line before
            if m and KINDWORD.fullmatch(m.group("title").strip()):
                pm = START.match(prevs) if prevs else None
                if pm and cur is not None and cur[1] and cur[1][-1][2] == prevs:
                    cur[1].pop(); cur[3].pop(); cur[2] = cur[2][:max(0, len(cur[2]) - len(prevs) - 1)]
                    close(); cur = [re.sub(r"\s+", " ", pm.group("title")).strip(" .,;"), [], "", []]
                    cur[3].append((0,) + prevpn); cur[2] = prevs; cur[1].append(prevpn + (prevs,))
                m = None
            ok = lambda m: m and not RED.search(s[:m.end("title")]) and (st["open_ok"] or haskind) \
                and len(m.group("title").split()) <= 8 and not re.match(r"(?i)(?:Adr|Ab|Red|Ed|F)\b", m.group("title"))
            if ok(m):
                # a subtitle on the title's line taken for the title («Oficiala Organo de …», «Speciala informanto …», E11, E23):
                # the title is the line before, where that line is one
                if DESCR.match(m.group("title")) and cur is not None and cur[1] and cur[1][-1][2] == prevs and START.match(prevs) and not ABM.search(prevs):
                    pm = START.match(prevs)
                    cur[1].pop(); cur[3].pop(); cur[2] = cur[2][:max(0, len(cur[2]) - len(prevs) - 1)]
                    close(); cur = [re.sub(r"\s+", " ", pm.group("title")).strip(" .,;"), [], "", []]
                    cur[3].append((0,) + prevpn); cur[2] = prevs; cur[1].append(prevpn + (prevs,))
                    m = None
            if ok(m):
                # an opening made only because a subscription or heading came before, which reached no field, was a tail: drop it
                if not (cur is not None and st["prov"] and not fielded(cur[2])): close()
                cur = [re.sub(r"\s+", " ", m.group("title")).strip(" .,;"), [], "", []]
                st["prov"] = st["open_ok"] and not haskind
                if not st["prov"]: st["open_ok"] = False
                # … and a subtitle so opened after a line that no entry took («Gazetoj.» / «Germana Esperantisto kun instruaj …:
                # “Esper-» / «Oficiala Organo de …», 1925, E11): the title is that line's head
                orph = st.get("orphan") or []
                if DESCR.match(cur[0]) and orph and orph[-1][1] == prevpn and orph[0][0][:1].isupper():
                    hm = re.match(r"\W*(.{2,70}?)(?:\s+kun\s|[.:;,]|$)", orph[0][0])
                    if hm:
                        cur[0] = re.sub(r"\s+", " ", hm.group(1)).strip(" .,;„“”\"")
                        for os_, opn in orph:
                            t = cur[2]
                            if t.endswith("-") and re.match(r"[A-Za-zÀ-ž]", os_): t = t[:-1]
                            elif t: t += " "
                            cur[3].append((len(t),) + opn); cur[2] = t + os_; cur[1].append(opn + (os_,))
            prevs, prevpn = s, (p, n)
            st["orphan"] = ((st.get("orphan") or []) + [(s, (p, n))])[-3:] if cur is None else None
            if cur is None: continue
            t = cur[2]
            if t.endswith("-") and re.match(r"[A-Za-zÀ-ž]", s): t = t[:-1]
            elif t: t += " "
            cur[3].append((len(t), p, n)); cur[2] = t + s; cur[1].append((p, n, s))
            # the state after this line: a subscription (its last field) opens the way; any other field closes it
            fm = [x.start() for x in (RED.search(s), FMARK.search(s), re.search(r"(?:^|[\s.;—])A\s?d\s?[rm]\s?\.", s)) if x]
            am = [x.start() for x in ABM.finditer(s)]
            if am and (not fm or max(am) > max(fm)): st["open_ok"] = True; st["prov"] = False
            elif fm: st["open_ok"] = False; st["prov"] = False
    close()
    return out


def cur_n(s, lines):
    return next((n for n, x in lines if x.strip() == s), 0)


def cur_p(s, lines, p):
    return p


def where(offs, k):
    best = offs[0]
    for o in offs:
        if o[0] <= k: best = o
        else: break
    return best[1], best[2]


def editors(text):
    """[(holder text, start offset)] after «Red.:»."""
    out = []
    for m in RED.finditer(text):
        e = RED_END.search(text, m.end())
        body = text[m.end():e.start() if e else min(len(text), m.end() + 120)]
        body = re.sub(r"\b([A-ZÀ-Ž]),\s*(?=[A-ZÀ-ŽĈĜĤĴŜŬ]{3}|[A-ZÀ-Ž]\.)", r"\1. ", body)
        ch = [c.strip(" .,;'") for c in re.split(r",|\s+kaj\s+|;", body) if c.strip(" .,;'")]
        nm = [c for c in ch if NAMELIKE(c)]
        if len(nm) >= 2:
            hold = []
            for c in ch:
                if c in nm or not hold: hold.append([c])
                else: hold[-1].append(c)
            for hc in hold: out.append((", ".join(hc), m.end() + max(0, body.find(hc[0]))))
        elif ch:
            out.append((body.strip(" .,;"), m.end()))
    return out


# ------------------------------------------------------------------------- B: the field-anchored segmenter (tools/runon_lists.py)
_spec = importlib.util.spec_from_file_location("rl", os.path.join(ROOT, "tools", "runon_lists.py"))
RL = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(RL)
GVID = re.compile(r"(?:(?<=[\s.;,|—])|^)(?:Gvid|Direktoro|Direkcio)\w*\s*[.:]")
ADMF = re.compile(r"(?:(?<=[\s.;,|—])|^)Adm\w*\s*[.:]")
ADRF = re.compile(r"(?:(?<=[\s.;,|—])|^)A\s?d\s?r(?:eso)?\s?[.:]")


def _heading(core):
    if HEADING.fullmatch(core) and not KINDWORD.fullmatch(core) and not DESCR.match(core): return True
    if re.match(r"Gazetoj\b", core) or re.fullmatch(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+a\s+enhavo", core): return True   # «Ĝenerala enhavo», 1931                                   # the list's own head («Gazetoj Esperantistaj …»)
    return bool(re.fullmatch(r"(?:[IVX]{1,4}|Il|ll|[A-D])\s?[.,]\s+[A-ZĈĜĤĴŜŬ][\wĉĝĥĵŝŭ]+[.;\s]*", core))   # «II. Internaciaj», «B. Naciaj»


def _cut(head):
    # a section's heading or a country in capitals on the title's own line («Medicina. Internacia Medicina Revuo.», «FINNLANDO.
    # Esperanta Finnlando.», «Posta kaj Telegrafa La Interligilo …»), passed over
    for _ in range(2):
        h = re.match(r"\W*([A-ZĈĜĤĴŜŬ]{4,}|[A-ZĈĜĤĴŜŬ][^\s.,;:]+(?:\s+kaj\s+[A-ZĈĜĤĴŜŬ][^\s.,;:]+)?)([.,;:|\s]*)\s(?=[„“\"«]?[A-ZĈĜĤĴŜŬ])", head)
        if h and (h.group(1).isupper() or " kaj " in h.group(1) or (_heading(h.group(1)) and re.search(r"[.,;:]", h.group(2)))): head = head[h.end():]
        else: break
    head = re.split(r"\s+kun\s+|,\s*\(", head, maxsplit=1)[0]          # «Germana Esperantisto kun instruaj …», «Heroldo de Esperanto, (Antaŭe …»
    m = re.match(r"[„“\"«‚]?((?:[^.:;]|(?<=[\s'’.][A-Z])\.|(?<=Esp)\.){1,140}?)[”\"»“]?(?:(?:(?<![\s'’.][A-Z])|(?!\.\s?[A-Z]\.))(?<!Esp)\.|,(?=\s+[a-zĉĝĥĵŝŭ])|[:;]|$)", head)
    return re.sub(r"\s+", " ", m.group(1)).strip(" .,;„“”\"") if m else ""


CFG = RL.Cfg(fields=[("F", FMARK, "anchor"), ("F", re.compile(r"(?:^|[\s(,;—])(?<!Adr\. )F\s?[.,]:?\s*$"), "anchor"), ("RED", RED, "anchor"), ("RED", GVID, "anchor"), ("ADM", ADMF, "body"),
                     ("ADR", ADRF, "body"), ("AB", ABM, "terminal")],
             order=["F", "RED"], heading=_heading, tail=TAIL, cut=_cut, noise=OJ.junk, clean=OJ.clean,
             bad_title=lambda t: bool(KINDWORD.fullmatch(t) or DESCR.match(t)))
SEGMENTER = "own"


def entries_b(item, pages):
    """The same shape as entries(), from the field-anchored segmenter."""
    out = []
    for title, segs, text, offs, flags in RL.segment(DX.page_lines(item), pages, CFG):
        if DESCR.match(title or "") or KINDWORD.fullmatch(title or ""): flags.add("a subtitle for the title")
        out.append([title, segs, text, offs])
        FLAGS.append((item, segs[0][0], segs[0][1], title, sorted(flags)))
    return out


FLAGS = []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years"); ap.add_argument("--show", nargs=2, type=int, metavar=("YEAR", "PDF"))
    ap.add_argument("--rulings", help="gazetoj-held-rulings-TAG.tsv (grupoj_held_triage_2026_12_15.py --stem gazetoj): a «sama» lands as a line")
    ap.add_argument("--dump", help="a dry run's rows to this file (outside the dowse folder), for a look")
    ap.add_argument("--pairs", nargs="+", help="the legiloj's pairings of the tables of 1932 on (dowse/uea-jarlibro-1920-1946/TABELOJ-2026-12-16/RETURN-4..5.md): their editors are read too")
    ap.add_argument("--segmenter", choices=("own", "fields"), default="fields", help="«fields» (the default since 2026-12-16 21:5x: the blind comparison gc2, 22 to 3): B, tools/runon_lists.py, the Fable analysis's field-anchored opening; «own»: the tool's own opening rule (runs g1–g7)")
    a = ap.parse_args()
    kp = kind_pages()
    global entries
    if a.segmenter == "fields": entries = entries_b
    if a.show:
        y, pg = a.show
        for title, segs, text, offs in entries(OJ.VOLS[y][0], kp.get(y, [])):
            if not any(p == pg for p, _n, _s in segs): continue
            print(f"{y} PDF {segs[0][0]} l. {segs[0][1]} · «{title}» · {text[:220]}")
            for h, st in editors(text):
                name, rest = DX.split_name(re.sub(r"[{}·]", "", h)); print(f"     redaktoro: «{name}» · {' | '.join(rest)}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR PDF)")
    pairs = RL.read_pairs(a.pairs) if a.pairs else {}
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(set(kp) | set(pairs))
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-gazetoj.md"), ("tsv", f"gazetoj-{a.tag}.tsv"), ("rev", f"GAZETOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, noed, cnt = [], [], [], collections.Counter()
    cnt["pages added to LIST-KINDS's «gazetoj» (" + ", ".join(f"{y} PDF {q}" for y, q in FILLED) + ")"] = len(FILLED)
    for y in years:
        if y not in OJ.VOLS: continue
        if y > LAST_RUNON and y not in pairs:
            cnt["pages not read (the periodicals as a table, 1932 on)"] += len(kp.get(y, [])); continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        unc, teds = set(), {}
        if y > LAST_RUNON:
            # a table's row: «Redaktoro — Administra adreso», the editors before the dash, read as after «Red.:»
            src = []
            for nm, sg, tx, of, u in RL.pair_entries(DX.page_lines(item), pairs[y], OJ.clean):
                ed = re.split(r"\s+[—–]|[—–]\s+", tx, maxsplit=1)[0]
                # several editors in mixed case («Teo Jung, J. Berger», «Dro Kalocsay, Julio Baghy»): each its own holder
                ch = [c.strip(" .,;") for c in re.split(r",|;|\s+kaj\s+", ed) if c.strip(" .,;")]
                if not (len(ch) > 1 and all(re.search(r"[A-ZĈĜĤĴŜŬÀ-Ž][a-zà-žĉĝĥĵŝŭ]{2,}$", c) for c in ch)): ch = [ed.strip(" .,;")]
                teds[(sg[0][0], sg[0][1])] = [(c, 6 + max(0, ed.find(c))) for c in ch if c]
                src.append([re.sub(r"\s+", " ", nm).strip(" .,;„“”\""), sg, "Red.: " + ed, [(0, sg[0][0], sg[0][1])] + [(o + 6, q, n) for o, q, n in of[1:]]])
                if u: unc.add((sg[0][0], sg[0][1]))
            cnt["rows paired by the legiloj (tables, 1932 on)"] += len(src)
        else: src = entries(item, kp.get(y, []))
        for title, segs, text, offs in src:
            cnt["periodicals"] += 1
            eds = teds.get((segs[0][0], segs[0][1])) or editors(text)
            if not eds: noed.append((y, segs[0][0], segs[0][1], title)); cnt["periodicals with no editor read"] += 1; continue
            # THE GUARD (the Fable analysis, its §3): an entry with two foundings or two «Red.:» holds a missed opening; every
            # editor after the second of either is held
            two = [ms[1].start() for ms in (list(RED.finditer(text)), list(FMARK.finditer(text))) if len(ms) >= 2] if (segs[0][0], segs[0][1]) not in teds else []
            cut = min(two) if two else None
            if cut is not None: cnt["entries with two foundings or two «Red.:»"] += 1
            for h, st in eds:
                p, n = where(offs, st)
                name, rest = DX.split_name(re.sub(r"[{}·]", "", h))
                name = OJ.ETITLE.sub("", name.strip(" »«\"“")).strip()
                name = re.sub(r"^" + TITLES + r"\s+", "", name)
                name = re.sub(r"(?<!\S)[^\w\s]+(?!\S)", " ", re.sub(r"\s+", " ", name)).strip(" .,;„“”\"")
                rest = [r for r in rest if r.strip(" .")]
                cnt["editors"] += 1
                town = ""
                if not GX.looks_like_person(name, h, rest): label, verdict, how, cands = "", "ne persono", "", ""
                elif " kaj " in name or len(name.split()) > 6: label, verdict, how, cands = "", "held: la nomo ne legebla", "", ""
                elif cut is not None and st > cut: label, verdict, how, cands = "", "held: du komencoj en unu ero", "", ""
                elif (segs[0][0], segs[0][1]) in unc: label, verdict, how, cands = "", "held: la paro de la tabelo necerta", "", ""
                else: label, verdict, how, cands = OJ.join(hits, item, p, name, town)
                if verdict == "held: nur la familia nomo" and (y, p, name) in ruled:
                    st_, ru, why = ruled[(y, p, name)]
                    if ru == "sama" and DX.profile(st_): label, verdict, how = st_, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                    elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
                rows.append([y, p, n, town, "redaktoro", title, name, " | ".join(rest), cands, verdict])
                cnt[verdict] += 1
                if not label: continue
                head, _t, hp = DX.profile(label)
                loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
                raw = next((s for pp_, nn, s in segs if (pp_, nn) == (p, n)), "")
                anc = " ".join(raw.split()[:12])
                thin = how.startswith("la inicialoj") and len(how.split()) == 3
                dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
                conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
                shown = DX.clean_name(name) or name
                lines.append(f"- $$$ {hp} **{date}** · {{ofico: redaktoro, {title}}} · {shown} estas redaktoro de «{title}». · {anc} · {loc} · [ELD] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
            for r in noed: fh.write("NOEDITOR\t" + "\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-gazetoj.md\n\n`[Written by tools/uea-jarlibro-gazetoj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the editors of the periodicals in the UEA and IEL yearbooks 1920–1931 (cupel 32), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The editors of the periodicals, UEA yearbooks 1920–1931, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-gazetoj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every editor read: `gazetoj-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-gazetoj.md`.\n\n")
        fh.write(f"## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · «{r[5]}» · «{r[6]}» · {r[8] or '—'} · {r[9]}\n" for r in held))
        fh.write(f"\n## Periodicals with no editor read: {len(noed)}\n\n" + "".join(f"- {y}, PDF {p}, l. {n} · «{t}»\n" for y, p, n, t in noed))


if __name__ == "__main__":
    main()
