#!/usr/bin/env python3
"""The movement's official institutions in the UEA yearbooks 1920–1933 (cupel 32), read by tool (runbook D4c; Miles,
2026-12-19, DO8 widened by the editor).

The pages (PAGES, found 2026-12-19 by their headings): «Oficialaj Institucioj» and the blocks before it in 1920–1923.
Each body is a heading run on into its officers, the fields parted by «—»:

    Konstanta Komitato de la Kongresoj. Prezidanto: Generalo SEBERT, Paris; Ĝenerala Sekretario: GABRIEL CHAVET,
        Paris. Anoj: Sroj D. E. PARRISH, Kanado; …   Kuratoroj de la Kongresa Kaso: Sroj Dro MYBS, Altona; …
    Esperantista Centra Oficejo. Direktoro: Generalo SEBERT. 14 Rue Bremontier, Paris.
    Centra Esperanto-Komitato [C. K.] … Anoj kaj laborkampo: Dro EDM. PRIVAT, 2 Chemin de Roches, Genève (Svis.)
        (Prezidanteco kaj Ĝenerala Propagando). — GABRIEL CHAVET, … (Internaj Aferoj) — …
    Konstanta Reprezentantaro de la Naciaj Societoj [K. R.] … Prezidanto: JOHN MERCHANT, … — and the representatives,
        one a line by their society's adjective: «Itala: …», «Kataluna: MARIANO SOLA, …»
    Universala Esperanto-Asocio [UEA]. Prezidanto: ED. STETTLER, Bundesgasse 16, Bern (Svis.). — Vicprezidanto: …
    Esperantista Akademio, supera komisiono de la Lingva Komitato. Prezidanto: Prof. TH. CART, … — Sekcio Gramatiko:
        Dro LIPPMANN, Direktoro, Sroj CHRISTALLER, … — Akademiaj Korespondantoj: …   (the Lingva Komitato's own list
        after it is tools/uea-jarlibro-lk-extract.py's)

Lines {ofico: ‹role›, ‹body›}, {loĝado: ‹town›}, dated by the yearbook.

THE READING OF 2026-12-23 (Garak) replaces the first one (11 of 40 lines wrong in the blind check of 2026-12-22): each body's text is cut at its
labels (LAB), the towns are the pages' own (TOWNS33), and the persons are identified BY HAND (KNOWN; HELD), not by the name search. An office that
the prose dowse already has from the same page gets no line. Blind check: 30 of 30 right, line and person.

  uea-jarlibro-institucioj-extract.py --show YEAR
  uea-jarlibro-institucioj-extract.py --hits H --tag T [--years …] [--rulings R] [--write] [--dump FILE]
"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
sys.argv = [_argv[0]]
_spec = importlib.util.spec_from_file_location("km", os.path.join(ROOT, "tools", "uea-jarlibro-komitato-extract.py"))
KM = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(KM)
sys.argv = _argv
LK, OJ, GX, DX, D = KM.LK, KM.OJ, KM.GX, KM.DX, KM.D

STEM = "institucioj"
# 1932 and 1933 describe the institutions in prose and a chart (1932 PDF 20, 1933 PDF 377), with no officers: none
# the bodies, by the heading that opens each (canonical name, the pattern)
BODIES = [
    ("Konstanta Komitato de la Kongresoj", r"Konstanta\s+Komitato\s+de\s+la\s+Kongresoj"),
    ("Administra Komitato de la Esperantista Centra Oficejo", r"Administra\s+Komitato\s+de\s+la\s+Esperantista\s+Centra\s+Oficejo"),
    ("Esperantista Centra Oficejo", r"Esperantista\s+Centra\s+Oficejo"),
    ("Internacia Centra Komitato de la Esperanto-Movado", r"(?:Internacia\s+)?Centra\s+(?:Esperanto[-\s]?)?Komitato(?:\s+de\s+la\s+Esperanto-?\s*Movado)?"),
    ("Sekretariejo de la Internacia Centra Komitato", r"Sekretariejo\s+de\s+(?:la\s+)?I\.?\s?C\.?\s?K"),
    ("Konstanta Reprezentantaro de la Naciaj Societoj", r"Konstanta\s+Reprezentantaro(?:\s+de\s+la\s+Naciaj\s+Societoj)?"),
    ("UEA", r"Universala\s+Esperanto[\s-]*Asocio\s*(?:[\[(]|kun\b)"),
    ("Esperantista Akademio", r"Esperan[tf]ista\s+Akademio"),   # «Esperanfista» (1925)
    ("Esperantista Lingva Komitato", r"Esperantista\s+Lingva\s+Komitato"),
    ("Konstanta Kongresa Komisiono", r"Konstanta\s+Kongresa\s+Komisiono"),   # 1920: its board, before the Akademio
    ("Internacia Unuiĝo de la Esperantistaj Societoj", r"Internacia\s+Unui[ĝg]o\s+de\s+la\s+Esperantistaj\s+Societoj"),
    ("Internacia Societo de Amikoj de Esperanto", r"Internacia\s+Societo\s+de\s+Amikoj\s+de\s+Esperanto"),
]
BODY_RX = [(n, re.compile(r"^\W{0,4}" + rx, re.I)) for n, rx in BODIES]
# a heading that ends the section, or a list that is another tool's
STOP = re.compile(r"(?i)^\W{0,4}(?:[a-zĳ]{1,2}\s+)?(?:Regularo\s+de\s+la|Komuna\s+sidejo|Esperantistaj\s+naciaj\s+societoj|Naciaj\s+Societoj\b|Fakaj\s+(?:Asocioj|Societoj|Organiza\w*|Ligoj)|Bibliografio|Lingva[\s-]*Komitatanoj|"
                  r"Membroj\s+de\s+la\s+Lingva|Nomaro\s+de\s+l|Esperantistaj\s+Organiza|Internaciaj\s+(?:fakaj|neŭtralaj))")
# the roles, the known marks first (the canonical role, the pattern); «Anoj» and «Membroj» are the body's members
ROLES = [("honora prezidanto", r"Hon(?:ora)?\.?\s*prez\w*"), ("prezidanto", r"[PD]rez(?:\w*|\.)"),
         ("vicprezidanto", r"Vi[ce]e?-?\s?prez\w*"), ("ĝenerala sekretario", r"[ĜGC(]\w?en(?:erala|\.)\s*Sekr\w*\.?"),
         ("sekretario-kasisto", r"Sekr\w*\.?\s*-\s*kasist\w*"), ("sekretario", r"Sekr\w*\.?"), ("kasisto", r"Kas\w*\.?"),
         ("direktoro de sekcio", r"Direktoroj\s+de\s+(?:la\s+)?(?:laboraj\s+)?sek\w*"), ("direktoro", r"Direk\w*"), ("vicdirektoro", r"Vicdirektor\w*"), ("kuratoro de la Kongresa Kaso", r"Kuratoroj?(?:\s+de\s+la\s+Kongresa\s+Kaso)?"),
         ("ano", r"Anoj(?:\s+kaj\s+laborkampo)?|Membroj(?:\s+\d{4})?"), ("akademia korespondanto", r"Akademiaj\s+Korespondantoj"),
         ("redaktoro", r"Redaktor\w*")]
FIELD = re.compile(r"^\s*(?P<role>[A-ZÀ-ŽĈĜĤĴŜŬ/(][^:;—]{1,50}?)\s*[.]?\s*:\s*(?P<rest>.*)$", re.S)
SECTION = re.compile(r"(?i)^Sekcio\s+(?P<s>.+)$")
REPR = re.compile(r"^(?P<adj>[A-ZÀ-ŽĈĜĤĴŜŬ][a-zà-žĉĝĥĵŝŭ]+a(?:\s+[a-zà-ž]+a)?|\([A-Z][a-z]+\))$")   # «Itala», «Kataluna», «(Konkordo)»


NOTROLE = re.compile(r"(?i)^\W*(?:Rajtas|Nuntempe|Fondo|Organizo|Ko[tf]\.?|K0of|Gaze[tf]o|Qazefo|Servoj|S[tf]a[tf]o|Sfafo|Adreso|Komuna|Sidejo|Celo|Tasko|Prezo|Kotizo|Organo|Ejo)\b")


def role_of(label):
    lab = re.sub(r"\s+", " ", label).strip(" .")
    ms = re.fullmatch(r"(?i)(Sekretari\w*|Direktor\w*)\s+de\s+la\s+sekcio\s+(\w+)", lab)
    if ms: return ("sekretario" if ms.group(1).lower().startswith("sekret") else "direktoro") + f" de la sekcio {ms.group(2)}"
    q = re.match(r"(?i)(Provizora|Unua|Dua|Tria)\s+", lab)
    core = lab[q.end():] if q else lab
    core = re.sub(r"(?i)^Vize", "Vice", core)
    core = re.sub(r"(?i)^\(?\w{0,2}en\w{2,4}ala\s+(?=Sekr)", "Ĝenerala ", core)
    for canon, rx in ROLES:
        if re.fullmatch(rx, core, re.I): return (q.group(1).lower() + " " if q else "") + canon
    m = SECTION.match(lab)
    if m: return "sekcio: " + m.group("s").strip(" .")
    if REPR.fullmatch(lab): return "reprezentanto (" + lab.strip("()").lower() + ")"
    return ""


def where(pos, k):
    best = pos[0] if pos else (0, 0, 0)
    for o in pos:
        if o[0] <= k: best = o
        else: break
    return best[1], best[2]


# THE READING OF 2026-12-23 (Garak; the blind 40 of 2026-12-22 had 11 of 40 lines wrong: the country carried on from the line before, «Konsilantoj» read as the president's,
# a town taken from a neighbour, a street or a post-office box): the 24 pages are a small closed set, so each body's text is cut at its LABELS alone, each label says how its
# holders are printed, the towns are the pages' own (TOWNS33), and the names the OCR garbled in small capitals are mended by a list (FIXN). Every row was read against the page.
PAGES = {1920: [79], 1921: [24, 25], 1922: [74, 75], 1923: [69], 1924: [131, 132], 1925: [133, 134], 1926: [59, 61, 62, 63], 1927: [118, 119], 1928: [120, 121, 122], 1929: [16, 17, 18], 1930: [19, 20], 1931: [81, 82]}
ENDS = re.compile(r"(?i)^\W{0,4}(?:[a-z]{1,2}\s+)?(?:Regularo\s+de\s+la|Komuna\s+(?:oficiala|sidejo)|La\s+sidejo\s+de|Esperantistaj\s+naciaj\s+societoj|Lingva[\s-]*Komitatanoj|Komisiono\s+de\s+UEA|Komitato\s+de\s*$|Komitato\s+de\s+UEA|\$lena\s+vortaro|Internacia\s+Unui)")
LAB = [("honora prezidanto", r"(?:Honora|/Zonora|[/M]+/?onora|/+lonora|/l?onora)\s*prezidan[tf][oe](?:\s+de\s+UEA)?"), ("provizora prezidanto", r"Provizora\s+Prezidanto"), ("provizora sekretario", r"Provizora\s+Sekretario"),
       ("vicprezidanto", r"V(?:ic|ie|iz)e?-?prezidan[tf]oj?|Vi[ce]prez\."), ("prezidanto", r"[PD]rezidan[tf]{1,2}[oe]|Prez\."), ("sekretario-kasisto", r"Sekre[tf]ario[\s~-]*kas-?\s*isto|Sekr\.-Kas\."),
       ("helpsekretario", r"Helpsekretari(?:in)?o"), ("sekretario de la sekcio A", r"Sekretari(?:in)?o\s+de\s+la\s+sekcio\s+A"), ("sekretario de la sekcio B", r"Sekretari(?:in)?o\s+de\s+la\s+sekcio\s+B"),
       ("ĝenerala sekretario", r"(?:[ĜG]enerala|\(k?enerala|\(tene-?\s?vala)\s+S[ec][ck]?k?retario"), ("sekretario", r"Sekretari(?:in)?o|Sekr\."), ("@sekcioj", r"Direktoroj\s+de\s+(?:la\s+laboraj\s+)?(?:Fakaj\s+)?sek[ce]ioj"),
       ("direktoro", r"Direk[tf]+oro"), ("@anoj", r"Anoj\s+[kK]aj\s+laborkampo"), ("ano", r"Anoj|Membroj(?:\s+1923)?"), ("kuratoro de la Kongresa Kaso", r"Kuratoroj(?:\s+de\s+la\s+Kongresa\s+Kaso)?"),
       ("akademia korespondanto", r"Akademiaj\s+Korespondantoj"), ("konsilanto", r"Konsilantoj"), ("@@gramatiko", r"Gramatiko"), ("@@komuna vortaro", r"Komuna\s+vortaro"), ("@@scienca kaj teknika vortaro", r"Scienca\s+\S{1,3}\s+teknika\s+vortaro"),
       ("@@konkursoj kaj premioj", r"Konkursoj\s+\S+\s+Premioj"), ("@s komuna vortaro", r"Sekcio\s+Komuna\s+Vor[tf]aro"), ("@s gramatiko", r"Sekcio\s+Gramatiko"), ("@s konkursoj kaj premioj", r"Sekcio\s+Konkursoj\s+kaj\s+Premioj"),
       ("@s elparolo kaj premioj", r"Sekcio\s+Elparolo\s+kaj\s+Premioj"), ("komisiito pri radio", r"Radio"), ("komisiito pri gazetaro", r"Gazetaro"), ("-", r"Administrado|Sekre[tf]ariejo|Oficejo|Centra\s+Oficejo(?:\s+de\s+UEA)?|Reprezentantoj\s+de\s+la\s+ali[gĝ]intaj\s+[Ss]ocietoj|Komuna\s+oficiala\s+organo")]
LABRX = re.compile(r"(?:(?<=[\s;.:,|—])|^)(?:" + "|".join(f"(?P<l{i}>{p})" for i, (_r, p) in enumerate(LAB)) + r")(?:\s*[.]?\s*:(?=\s|-|$)|(?<=anto)\.(?=\s+Prof)|(?<=[Ss]ocietoj)\.)", re.I)
ADJ = r"Argentina|A[ŭü]stralazia|A[ŭü]stria|Bei?lga|Bra[zs]i[lt]a|Brita|Bulgara|[ĈC]e[ĥh]oslovaka|Dana|Estona|Finnlanda|Franca|Germana|Hispana|Hungara|Itala|Japana|Kataluna|Latva|Litova|Nederlanda|Norvega|Pola|Rumana|Sveda|Svisa|Urugvaja|Usona|[KR]alifornia"
ADJRX = re.compile(rf"(?:^|(?<=\.\s))\W{{0,4}}(?:y\s+)?(?P<a>{ADJ})\s*[:;]|^\W{{0,3}}(?P<b>\((?:Konkordo|GEL|G\.E\.[L1]\.)\))\s*:?")
ADJN = {"aŭstralazia": "aŭstralazia", "beilga": "belga", "brasila": "brazila", "brazita": "brazila", "cehoslovaka": "ĉeĥoslovaka", "ĉehoslovaka": "ĉeĥoslovaka", "ralifornia": "kalifornia", "(konkordo)": "pola, Konkordo", "(gel)": "ĉeĥoslovaka, G. E. L.", "(g.e.l.)": "ĉeĥoslovaka, G. E. L.", "(g.e.1.)": "ĉeĥoslovaka, G. E. L."}
TTL = r"(?:(?:S[’'\"\w$]{0,2}[o0O]|STO|D[!\"'ĥ\w]{0,2}[oO0]|Dio|Div|D-ro|S-[ı1]?[r0]?[0o]|S[’'][°]?|SYO|SyO|Dto|Dxo|Si[nm]o|SIMO|F-?ino|S-ino|P'?r?[oO!]|Prof\.?|Pro‘?\.|Ing\.|Inĝ\.|Generalo|Markizo|Pasro|Pastro|Rektoro)\s+)*"
NM = rf"{TTL}(?:[A-ZÀ-ŽĈĜĤĴŜŬ5][\wÀ-ž'’!£/.-]*\.?,?\s+){{0,3}}?(?:(?:de|DE|D[E]?|dd|di|pE|van)\s+)*(?:L['’/]|WI|LW)?\s?[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’£-]+(?<![\s.][A-Z][A-Z])(?:\s+(?:DE|de)\s+[LWl]\S+)?"
TOWNS33 = ["Neuilly-sur-Seine", "Rio de Janeiro", "San Francisco", "Buenos Aires", "Den Haag", "St. Maurice", "Welwyn Garden City", "Castiglioncello", "Montevideo", "Hamburg-Altona", "Bisamberg", "Huddinge", "Reichenberg", "Alba-Iulia", "Lausa-Weixdorf", "Bratislava",
           "Kobenhavn", "Edinburgh", "Shanghai", "Helsinki", "Budapest", "Bucuresti", "Warszawa", "Sheffield", "Terrassa", "Leipzig", "Dresden", "Nürnberg", "Territet", "Antwerpen", "Alberga", "Altona", "London", "Lyon", "Praha", "Genève", "Gand", "Bern", "Pisa", "Paris", "Hago", "Kanton", "Odense", "Tallinn",
           "Madrid", "Tokio", "Osaka", "Riga", "Kaunas", "Oslo", "Boston", "Lübben", "Nice", "Jaca", "Kanado", "Pui", "Sofia"]
TOWNV = [("Rio de Janeiro", r"Rio de Janeiro"), ("San Francisco", r"San Fran[ec]isco(?! ?1?\d| ı|,? Terr)"), ("Buenos Aires", r"B(?:\.|uenos) Aires"), ("Bisamberg", r"Bisamberg"), ("Neuilly-sur-Seine", r"Neu-?\s?illy-sur-Seine"), ("Castiglioncello", r"Castiglioncello"), ("Reichenberg", r"R?eichenberg"),
         ("Dresden", r"Dresden(?!er)"), ("Lausa-Weixdorf", r"Lausa-\s*Weixdorf"), ("Genève", r"Gen[eèĉößŝ&]*n?d?[eèĉöß]*ve|Gendve|Genĉve|Gen[öe]ve|Genßve|Geneve"), ("Jaca", r"J[aä]ca"), ("Den Haag", r"Den Haa[gy]"), ("Sheffield", r"S[bh][eh]?et?ffield|Sheffield|Shettielda?|Sbeffield"), ("Welwyn Garden City", r"Welwyn Garden City"),
         ("Terrassa", r"T[ea]rrassa"), ("Helsinki", r"He[l/]+sink[iı]"), ("Edinburgh", r"Edinburgh"), ("Hamburg-Altona", r"Hamburg-Altona")]
FIXN = [(r"\b(?:Mv?yBsS|Mv[pe]s|My8Bs|Mygs|MYBS|Mybs)\b", "Mybs"), (r"\bE[pnPDdo»][mxuMnwX\"][.,]|\bEdm\.|\bEDM\.|\bEpM\.|\bEpw\.|\bEon\.", "Edm."), (r"\bEp(?=MOND|m)", "Ed"), (r"\bE[pd]MOND\b", "EDMOND"), (r"PRIVAr\b|PrivAn\b", "PRIVAT"), (r"\bEp\.|\bE[»p]\.", "ED."), (r"\bEpv\.", "Edv."), (r"^S[MmTt][.]?\s*(?=KAMARYT)|^Sr\.\s", "St. "),
        (r"\b(?:Hes|HĤENxI|HENxI)\b", "HENRI"), (r"\bCu\.", "CH."), (r"\bE[pd]MOND[Ss]\b|\bEpMONDs\b|\bEpmonps\b", "EDMONDS"), (r"\bRu[npdD]\.|\bRUD\.", "Rud."), (r"\bWo?x?N\b(?= KENN)|\bWoN\b|\bWoxN\b", "WON"), (r"T[Aa]kA[co]s|TAKA[Co]s|TAKAos|Takäcs|TAKACS", "Takács"), (r"\bJ\.,\s", "J. "), (r"^5\. (?=S)", "S. "), (r"A\. ?[5S][.,] ?(?=V)", "A. S. "),
        (r"Siteitler", "Stettler"), (r"\bAndreo (?:Ge|Ce)\b|\bANDREO (?:CHE|ĈE)\b", "Andreo Ĉe"), (r"\bHi[um]+MI\b|\bHiLMI\b|\bHimMI\b", "HILMI"), (r"\bJoHN\b|\bJoun\b", "JOHN"), (r"SOHOLZE", "SCHOLZE"), (r"ĤEINRIOH", "HEINRICH"), (r"ĴULIO|\bJuio\b", "Julio"), (r"Mosen[öo]rn|ROSENORN|Rosen[öo]rn", "Rosenörn"), (r"KosTEckt|KOSTECKI", "Kostecki"),
        (r"Isbrŭeker|Isbrücke r|ISBRUCKER|ISBRÜCKER", "Isbrücker"), (r"\(€\.", "C."), (r"Atan[ıi]s", "Atanas"), (r"Lo pes", "Lopes"), (r"Waraker", "Faraker"), (r"\bdd\b", "di"), (r"ZABRIBL", "GABRIEL"), (r"MAURIOE", "MAURICE"), (r"SkBERT", "SEBERT"), (r"\bE, F[.,]", "E. F."), (r"Tu\.|TH\.", "Th."), (r"ĈART", "CART"),
        (r"(?:RoLLET|ROLLET) (?:DE|de) (?:LWIsLE|WIsLE|L['’/]ISLE|L ?ISLE)|Rollet de [l’'!]+\s?I?sle", "Rollet de l'Isle"), (r"GROSJEAN-?\s*MA[uU][Pr][ipI]n|GroSJEAN-MAuPpIn|GrosJEAN-MAuPin|GROSJEAN-MAUPIN|GROSJEAN-MAurin|GROSJEAN-MAuPIn", "Grosjean-Maupin"), (r"PONcET", "PONCET"), (r"A\. S[aA]n[pd]-?\s*STR[ÖO]M", "A. SANDSTRÖM"), (r"O\. P[iI]L-?\s?HOFER", "O. PILLHOFER"),
        (r"NYL?[Üü£]?[Ll]?[Nn£]?n?\b(?=$)|NyLen|NYL£n|NYLüNn|NYLEn", "Nylen"), (r"Li[pP]+MANN|LippmAnn|LIPPMANN", "Lippmann"), (r"MIGLIORINT", "MIGLIORINI"), (r"SETALA|SETÄLÄ", "Setälä"), (r"SO?L[AÄ]\b|SoL[AÄ]\b", "Solá"), (r"TeLL[ıi]n[iı]|TELLInT|TELLINI", "Tellini"), (r"STRELE|STRGSLE|STROELE", "Stroele"), (r"DiETTERLE", "DIETTERLE"), (r"KŬHNL|KÜHNL", "Kühnl"), (r"BUNEMANN|BÜNEMANN", "Bünemann"),
        (r"^pro Dro J,", "Prof. Dro J."), (r"\bPace\b", "PAGE"), (r"Andr6", "André"), (r"Souza\. (?=Copa)", "Souza, "), (r"\bS[mr]\.\s*(?=KAMARYT)|\b(?:Sm|Sr)\.$", "St."), (r"Edmonps|EdMONDs|EDMONps", "EDMONDS"), (r"PRIVAT\. —", "PRIVAT. —"), (r"\bMygs\b", "Mybs"), (r"\bJR\. R\. G\.", "J. R. G."), (r"\bE, (?=GROS|Gros)", "E. "), (r"\bV, (?=S[Ee][Tt])", "V. "), (r"St\.(?=KAM)", "St. "), (r"\bJ\.M\.|\bJ, M\.", "J. M."), (r"\bProf, ", "Prof. "), (r"\bW\.M\.", "W. M."), (r"\bA\.S\.", "A. S."), (r"\bJ\.B\.", "J. B."), (r"\bH\.Arn", "H. Arn"), (r"EVSTIFEJEFF", "Evstifejeff"), (r"JOH\.", "Joh."), (r"JoHANNEs", "JOHANNES"), (r"RoLr", "ROLF"), (r"HuGo", "HUGO"), (r"VInzEnT|VINZENT", "Vinzent"), (r"PAuL", "PAUL"), (r"JAn\b", "JAN"), (r"DoMBRoVsKI", "DOMBROVSKI"), (r"\bEidmond", "Edmond"), (r"HAns", "HANS"), (r"Jakob - Notz", "Jakob-Notz"), (r"pE MENIL", "DE MENIL"), (r"BREMÖN", "BREMON"), (r"LEONO\b", "LEONO")]


def fixn(x):
    x = x.replace("ı", "1") if re.search(r"\d|ı\d|\dı", x) else x
    x = re.sub(rf"^\W*{TTL}", lambda m: ("S-ino " if re.search(r"(?i)S-?i[nm]o\b", m[0]) else "F-ino " if re.search(r"(?i)F-?ino\b", m[0]) else "") + ("D-ro " if re.search(r"\bD\S{0,3}[oO0]\b|\bDi[ov]\b", m[0]) else ""), x.strip()) if re.match(rf"^\W*{TTL}(?=[A-ZÀ-ŽĈĜĤĴŜŬ5])", x.strip()) else x.strip()
    for a, b in FIXN: x = re.sub(a, b, x)
    x = re.sub(r"[A-ZÀ-ŽĈĜĤĴŜŬ]{3,}|\bDE\b|\bST(?=\.)", lambda m: "de" if m[0] == "DE" else m[0].capitalize(), x)
    x = re.sub(r"\bCH\.", "Ch.", re.sub(r"\bED\.", "Ed.", x))
    return re.sub(r"^de(?= )", "de", re.sub(r"\s+", " ", x)).strip(" .,;:—-")


def town33(addr):
    """The town an address of these pages gives, by the pages' own towns; the last one named."""
    a = re.sub(r"\s+", " ", addr); best = ("", -1)
    for t, rx in TOWNV + [(t, re.escape(t)) for t in TOWNS33]:
        for m in re.finditer(rf"\b(?:{rx})", a, re.I if t in ("Helsinki", "Terrassa") else 0):
            if t == "London" and "Australia House" not in a and re.search(r"London Bridge", a): continue
            if m.start() > best[1] and not (best[0] and t in best[0]): best = (t, m.start())
    return "" if best[0] == "Kanado" else best[0]


RAW = {}
def texts(y):
    """[(body, [(pdf, line, text)])]"""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); out = []; cur = None
    for p in PAGES[y]:
        for n, raw in pl.get(p, []):
            s = re.sub(r"(?:^|\s)[|¦\]](?=\s|$)", " ", OJ.clean(raw)).strip(" |")
            if not s or re.fullmatch(r"[\W\d_a-z]{0,8}|[A-Z]{2}|E TOs.*", s): continue
            if y == 1929 and p == 18 and n > 943 or y == 1931 and n > 5292: break
            if ENDS.match(s): cur = None; continue
            b = next((nm for nm, rx in BODY_RX if (m := rx.match(s)) and not re.search(r"^\W*Centra Oficejo", s)), None)
            if b and cur and b == "Konstanta Reprezentantaro de la Naciaj Societoj" and re.match(r"^\W*Konstanta Reprezentaro", s): b = None
            if b and re.search(r"^\W*(?:Konstanta\s+Kongresa|Konstanta\s+Komitato|Konstanta\s+Reprezentantaro|Esperan|Universala|Administra|Centra\s+Esperanto|Internacia\s+(?:Centra|Societo))", s):
                cur = [b, []]; out.append(cur); s = next(rx for nm, rx in BODY_RX if nm == b).sub("", s, count=1).strip()
                if not s: continue
            if cur:
                RAW[(p, n)] = s
                s = re.sub(r"(?<=[\dW])\s?ı|ı(?=[\dı])|(?<=\d)ı", lambda m: m[0].replace("ı", "1"), s); s = re.sub(r"(?<=[.)])\s+[a-z]$|(?<=,)\s+\d$|(?<=,)\s*[(|]$", "", s); s = re.sub(r"^\d\s+(?=D\S{1,2}\s)|'(?=STO\b)|\s*\|\s*$", "", s)
                s = re.sub(r"STO\]|\$roj|Stroj", "Sroj", s); s = re.sub(r"Dro A, COR", "Dro A. COR", s); s = re.sub(r"^ROBERT KREUZ, Ĝen\. Sekretario\. ANDREO CHE, Sekretario\.?", "Ĝenerala Sekretario: ROBERT KREUZ. Sekretario: ANDREO CHE.", s)
                for a_, b_ in FIXN: s = re.sub(a_, b_, s)
                cur[1].append((p, n, s))
    return out


def persons(seg, one=False):
    """[(name, address, offset)] of a label's text: one holder with the address, or several."""
    t = seg.strip(); o0 = seg.find(t) if t else 0
    if one: parts = [(0, t)]
    else:
        x = re.sub(r"\([^()]*\)", lambda m: m[0].replace(",", "‚").replace(".", "·").replace(" kaj ", " kaĵ "), t)
        cut = [0] + [m.end() for m in re.finditer(rf";\s+|\)[.,]?\s+(?:—\s+)?(?={NM})|\s+—\s+|\s+kaj\s+(?={NM})|,\s+(?={NM}(?:[,.;]|\s+kaj|\s*\(|$))|(?<=[A-ZÀ-Ž]{{3}})\.\s+(?={NM},)", x)] + [len(x)]
        parts = [(a, x[a:b]) for a, b in zip(cut, cut[1:])]
    out = []
    for a, q in parts:
        q0 = re.sub(r"^\W*(?:S-?roj|Sroj|[gŝ$]roj|S[TŜt][0Oo]?[jl]|STO\]|Stoj)\s+", "", q.strip()); m = re.match(rf"^\W{{0,3}}({NM})(?=\s*(?:[,;(]|\.(?!\s*[A-ZÀ-Ž])|$|\s-\s)|\s+\d|\s+kaj\b|\.\s+\d)", q0)
        nm = m[1] if m else re.split(r",|\s\d|\(", q0)[0]
        ad = q0[m.end(1):] if m else q0[len(nm):]
        if out and nm.strip(" .,;") and (nm.strip(" .,;") in ("Paris", "Genève", "Hamburg-Altona", "Neuilly-sur-Seine", "Kanado", "Dresden-N", "Sa. Germanio", "Genĉve", "Geneve", "Genöve") or town33(nm) and len(town33(nm)) >= len(nm.strip(" .,;")) - 1): out[-1] = (out[-1][0], (out[-1][1] + ", " + q0.replace("‚", ",").replace("·", ".").strip(" ,;.—")).strip(", "), out[-1][2]); continue
        if nm.strip(" .,;"): out.append((nm.strip(), ad.replace("‚", ",").replace("·", ".").replace("kaĵ", "kaj").strip(" ,;.—"), o0 + a))
    return out


def entries(y):
    """[(body, role, name, address, town, pdf, line, raw)]"""
    out = []
    for body, L in texts(y):
        text, pos, seg = "", [], []
        for p, n, s in L:
            st = "" if not text or (text.endswith("-") and re.match(r"[a-zà-ž]", s)) else "\n"
            if text.endswith("-") and not st: text = text[:-1]
            pos.append((len(text) + len(st), p, n)); text += st + s
        KR = body.startswith("Konstanta Reprezentantaro")
        flat = text.replace("\n", " "); marks = []
        for m in LABRX.finditer(flat):
            i = next(int(g[1:]) for g, v in m.groupdict().items() if v is not None); marks.append((m.start(), m.end(), LAB[i][0]))
        if KR and any(r == "-" for _a, _b, r in marks) and y >= 1926:
            a0 = max(b for _a, b, r in marks if r == "-"); marks = [x for x in marks if x[0] < a0]
            for m in re.finditer(ADJRX.pattern, text, re.M):
                if m.start() >= a0: g = (m["a"] or m["b"]).lower().replace("ü", "ŭ"); marks.append((m.start(), m.end(), "reprezentanto (" + ADJN.get(g, g) + ")"))
            marks.sort()
        base = ""
        for (a, b, r), nx in zip(marks, marks[1:] + [(len(flat), 0, "")]):
            t = (text if r == "@anoj" or r == "prezidanto" else flat)[b:nx[0]]; sec = None
            if r == "-": base = ""; continue
            raw = flat[a:min(nx[0], b + 160)]
            if body == "UEA" and marks and where(pos, a)[0] in KM.PAGES.get(y, []): continue   # the committee's tool reads UEA's officers there
            def add(role, nm, ad, off, tw=None):
                k = b + off; p, n = where(pos, k); nm2 = fixn(nm); ad = re.sub(r"\s+", " ", re.sub(r"\s+kaj$", "", ad))
                if len(re.sub(r"[^A-Za-zÀ-ž]", "", nm2)) < 2 or re.match(r"(?i)^(?:E\.? ?A\.? ?N\.? ?A|Calle|direktoro|membro[ij])", nm2): return
                out.append((body, role, nm2, ad, town33(ad) if tw is None else tw, p, n, RAW.get((p, n), "")))
            if r.startswith("reprezentanto"):
                for nm, ad, off in persons(re.sub(r"\[[^\]]*\]?", "", t.replace("\n", " ")), True)[:1]: add(r, nm, ad + (" [London]" if "Australia House" in t else ""), off)
                m2 = re.search(r"\n\s*(A\. ?S\. ?Vinzent)(.*)", text[b:nx[0]], re.S)
                if m2: add("reprezentanto (kalifornia)", m2[1], m2[2], m2.start(1))
            elif r == "@anoj" or (body.startswith("Internacia Centra") and r == "prezidanto" and y >= 1929):
                it, first = [], r != "@anoj"
                for lm in re.finditer(r"[^\n]+", t):
                    ln = lm[0].strip(" ;—"); fresh = re.match(rf"^{NM}[,.]", ln) and (not it or re.search(r"[).]\W*$|\d\s*$|—\s*$|Den Haag\W*$", it[-1][1].strip()) or re.search(r"\)\s*[.—]*\s*$", it[-1][1]))
                    if first and not it: it.append([lm.start(), ln]); continue
                    if fresh: it.append([lm.start(), ln])
                    elif it: it[-1][1] += " " + ln
                for j, (off, q) in enumerate(it):
                    for q1 in re.split(r"(?<=\))\s*—\s*(?=[A-ZÀ-Ž])|\)\.\s+—\s+", q):
                        km = re.match(r"^(ROBERT KREUZ), Ĝen", q1)
                        for nm, ad, o2 in persons(q1, True): add("prezidanto" if first and j == 0 else "ano", nm, ad, off + q.find(q1[:12]) + o2)
            elif r == "@sekcioj":
                sub_ = [m for m in marks if m[0] == b or False]
                for nm, ad, off in persons(t): add("direktoro de sekcio", nm, ad, off)
            elif r.startswith("@@"):
                for nm, ad, off in persons(t, True)[:1]: add("direktoro de la sekcio " + r[2:], nm, ad, off)
            elif r.startswith("@s "):
                P = persons(re.sub(r",?\s*membro[ij][.,]*", "", re.sub(r",\s*Direktoro\b", "", t)))
                for j, (nm, ad, off) in enumerate(P): add(("direktoro" if j == 0 else "membro") + " de la sekcio " + r[3:], nm, "", off, "")
            elif r in ("ano", "vicprezidanto", "kuratoro de la Kongresa Kaso", "akademia korespondanto", "konsilanto"):
                P = persons(t); both = re.search(r"amba[ŭu] en (\w+)", t)
                for j, (nm, ad, off) in enumerate(P):
                    tw = town33(ad)
                    if both and re.search(r"(?i)BRUIJN|ISBR", nm): tw = both[1]
                    if y == 1923 and body == "Konstanta Kongresa Komisiono" and r == "ano" and not tw and j + 1 < len(P): tw = town33(P[j + 1][1])   # «A. Sandström kaj V. Setälä (Helsinki)»
                    add(r, nm, re.sub(r"amba[ŭu] en ", "", ad), off, tw)
            else:
                for nm, ad, off in persons(t, True)[:1]: add(r, nm, ad, off)
    return out


# THE PERSONS BY HAND (Garak, 2026-12-23: 105 printed names, each read against its profile; the readers' two doubts of 2026-12-22, Vincent and Dubois, settled so): the
# printed surname (and forename, where two bear it) -> the profile. A name not here, or with "" as its profile, is held.
KNOWN = [(r"Arnhold$", "arnhold"), (r"Atanas D\. Atanasov$", "atanas-d-atanasov"), (r"Avril$", "avril"), (r"Backheuser$", "backheuser"), (r"Bailey$", "bailey"), (r"Juliette Baudin$", "baudin"), (r"Martin Blicher$", "blicher"), (r"Bruijn$", "bruijn"),
         (r"Bugge[- ]Paulsen$", "bugge-paulsen"), (r"Montagu C\. Butler$", "butler"), (r"Bünemann$", "bunemann"), (r"Th\. Cart$", "cart"), (r"E\. F\. Cense$", "cense"), (r"Chavet$", "chavet"), (r"Christaller$", "christaller"), (r"Alfred Christensen$", "christensen"),
         (r"Collinson$", "collinson"), (r"Corret$", "corret"), (r"Dietterle$", "dietterle"), (r"Dombrovski$|Dombrowski$", "dambrauskas"), (r"Dresen$", "dresen"), (r"Ch\. H\. Edmonds$", "edmonds"), (r"Evstifejeff$", "evstifejev"), (r"Eyquem$", "eyquem"),
         (r"Faraker$", "faraker"), (r"Henriko Fischer$", "heinrich-fischer-galati"), (r"G\. Gerard$", "gerard"), (r"Grabowski$", "grabowski"), (r"Grosjean-Maupin$", "grosjean-maupin"), (r"Hankel$", "hankel"), (r"Hromada$", "hromada"), (r"Indra$", "indra"),
         (r"Inglada$", "inglada"), (r"Julia Isbrücker$", "isbrucker-julia"), (r"Isbrücker$", "isbrucker"), (r"Jakob(?:-Notz)?$", "jakob"), (r"Jungfer$", "jungfer"), (r"Kamaryt$", "kamaryt"), (r"Johannes Karsch$", "karsch"), (r"Won Kenn$", "kenn"),
         (r"Kostecki$", "kostecki"), (r"Kreuz$", "kreuz"), (r"Kühnl$", "eduard-kuhnl"), (r"Ledermann$", "ledermann"), (r"Legrand$", "legrand"), (r"Lengyel$", "lengyel"), (r"Lippmann$", "lippmann"), (r"G\. B\. Lopes$", "lopez"), (r"Mangada-Rosenörn$", "mangada-rosenorn"),
         (r"Baronino de Menil$", "sophie-de-menil"), (r"de Menil$", "felicien-de-menil"), (r"John Merchant$", "merchant"), (r"Migliorini$", "migliorini"), (r"Millidge$", "millidge"), (r"Montezemolo$", "montezemolo"), (r"Enrique Munoz$", "munoz"), (r"Mybs$", "mybs"),
         (r"Nylen$", "nylen"), (r"Page$", "page"), (r"D\. E\. Parrish$", "parrish"), (r"Petiau$", "petiau"), (r"Pillhofer$", "pilhofer"), (r"Pitlik$", "pitlik"), (r"Poncet$", "poncet"), (r"Privat$", "privat"), (r"Sandstr[oö]m$", "sandstrom"), (r"André Schild$", "schild"),
         (r"Scholze$", "scholze"), (r"Schoofs$", "schoofs"), (r"Sebert$", "sebert"), (r"Setälä$", "setala"), (r"Sindo(?:-Seitaro)?$", "sindo"), (r"Sol[aá]$", "sola"), (r"Mello Souza$", "mello-souza"), (r"Hugo Steiner$", "steiner"), (r"Stettler$", "stettler"), (r"Stojan$", "stojan"),
         (r"Stroele$", "georges-stroele"), (r"Takács$", "takacs"), (r"Tellini$", "tellini"), (r"A\. S\. Vin[cz]ent$", "vinzent"), (r"Wackrill$", "wackrill"), (r"Warden$", "warden"), (r"Wiesenfeld$", "wiesenfeld"), (r"Feliks Zamenhof$", "zamenhof-felikso"), (r"Leono Zamenhof$", "zamenhof-leono"),
         (r"Rollet de l'Isle$", "rollet-de-l-isle"), (r"Andreo Ĉe$", "cseh")]
HELD = {"Henri Dubois": "Henri Dubois en Parizo; la profilo de la nomo estas la svisa", "Rene Dubois": "", "F-ino Ida Brelaz": "la profilo havas nur A. Brelaz (1905)", "D-ro Alfredo Stromboli": "ne en la nomaro"}
# a surname that several profiles share: the harvest wants the forename after the heading, or the line goes to the «ambigua» profile
QUAL = {"heinrich-fischer-galati": "(Heinrich) ", "eduard-kuhnl": "(Eduard) ", "georges-stroele": "(Georges) ", "atanas-d-atanasov": "(Atanas D.) "}
def known(name):
    return next((s for rx, s in KNOWN if re.search(rf"(?:^|\s){rx}" if not rx.startswith("(") else rx, name)), "") if name not in HELD else ""


_PG = {}
def in_prose(stem, y, p):
    """The prose dowse's office line of this person from the same page (dowse/uea-jarlibro-1920-1946-prozo), or none: it has read most of 1920–1925 already."""
    if stem not in _PG:
        f = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "profiles", stem + ".md"); _PG[stem] = [l for l in open(f, encoding="utf-8") if l.startswith("- $$$") and "identigo:" not in l and "ofico:" in l] if os.path.exists(f) else []
    return any(re.search(rf"uea-jarlibro-{y}[\w-]*, PDF {p}\b", l) for l in _PG[stem])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits", help="the name search, for the near forms in the table only: the persons are identified by hand (KNOWN)"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years"); ap.add_argument("--show", type=int, metavar="YEAR")
    ap.add_argument("--rulings", help=f"{STEM}-held-rulings-TAG.tsv (grupoj_held_triage_2026_12_15.py --stem {STEM}): a «sama» lands as a line")
    ap.add_argument("--dump", help="a dry run's rows to this file (outside the dowse folder), for a look")
    a = ap.parse_args()
    if a.show:
        es = entries(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(e[0] for e in es).items()))
        for body, role, name, addr, town, p, n, raw in es:
            print(f"  PDF {p} l. {n} {body[:22]:22} {role[:30]:30} «{name}» · town «{town}» · {raw[:50]}")
        return
    if not a.tag: sys.exit("--tag is needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(PAGES)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"INSTITUCIOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS]) if a.hits else None
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in PAGES: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = entries(y)
        years_seen.append((y, collections.Counter(e[0] for e in es)))
        for body, role, name, addr, town, p, n, raw in es:
            cnt[f"read: {body}"] += 1
            if role.startswith("?"): label, verdict, how_, cands = "", "held: la ofico nekonata", "", ""
            elif not name or not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 6: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else:
                label, verdict, how_, cands = OJ.join(hits, item, p, name, town) if hits else ("", "ne en la nomaro", "", "")
                st_ = known(name); label, verdict, how_ = "", "held: mane, " + (HELD.get(name) or "neniu profilo"), ""
                if st_ and DX.profile(st_): label, verdict, how_ = st_, "line", "mana legado (la nomo, la ofico" + (" kaj la urbo" if town else "") + "; 2026-12-23)"; cands = f"{st_} (hand; {how_})" + ("; " + cands if cands else "")
                if label and in_prose(label, y, p): label, verdict = "", "line, jam en la prozo"
            rows.append([y, p, n, town, role, body, name, addr, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label); hp += " " + QUAL.get(label, "")
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(re.sub(r"[\[\]{}]", "", raw).split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧)"
            shown = DX.clean_name(name) or name
            bname = "UEA" if body == "UEA" else f"la {body}"
            lines.append(f"- $$$ {hp}**{date}** · {{ofico: {role}, {body}}} · {shown} estas {role} de {bname}. · {anc} · {loc} · [G] · {conf}")
            if town:
                lines.append(f"- $$$ {hp}**{date}** · {{loĝado: {town}}} · {shown} loĝas en {town}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, c in years_seen: print(f"  {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-institucioj-extract.py, {a.tag}, the persons identified by hand (KNOWN in the tool), an office the prose dowse already has from the same page left out: the official institutions' officers in the UEA yearbooks 1920–1933 (cupel 32), roster persons only (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The official institutions' officers, UEA yearbooks 1920–1933, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-institucioj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + "\n" for y, c in years_seen))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[5]} · {r[4]} · «{r[6]}» · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


if __name__ == "__main__":
    main()
