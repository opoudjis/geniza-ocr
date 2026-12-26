#!/usr/bin/env python3
"""The boards of the organisations in the UEA and IEL yearbooks 1920–1946 (cupel 32), read by tool (runbook D4c; Miles,
2026-12-16; the editor 11:0x; the inspection: dowse/uea-jarlibro-1920-1946/
LIST-LAYOUTS-2026-12-15-miles.md, list (2)).

The pages are those LIST-KINDS-2026-12-15-miles.tsv classes «organizoj kaj estraroj». 1920–1931 print each organisation
as one run-on paragraph:

    Bulgara Esperantista Societo. — Fondo: 1911. — Organizo: … — Estraro: Prez.: G. AKTARĜIEV; Vicprez.: Z. ZAHARIEV,
    Sekr. Kas.: PANAJOT KOLEV; Bibliotekistino: As. GRIGOROV; Membrokonsilantoj: K. KIRKOV, KR. MLAĜOV. — Adreso: …

An entry opens with the organisation's name before «— Fondo:» (or before «— Organizo:», «— Estraro:» where there is no
founding year), under a country's heading in capitals («BULGARIO.», «HISPANIO.»). Its board is read from «Estraro:» to
«— Adreso:» (or the entry's end); without «Estraro:» from its first officer's mark. Each officer's mark («Prez.:»,
«Vicprez.:», «Sekr.:», «Hon. Gen. Sekr.:», «Kas.:», «Red.:», «Komitatanoj:» …) gives the role of the names after it, up
to the next mark; a name followed by an address («NORMAN BOOTH, Netherton Huddersfield») keeps it as its address.

1932–1934 print the boards as a table whose organisations' names stand in another column (often the facing page): not
read by this tool (counted in the review).

The persons are joined as the society tool joins them (Ezri's join, tools/oficiala-jarlibro-extract.py loaded with «--set
c32» and not changed); the lines take Ezri's Entreprenoj form, «{ofico: ROLE, ORGANISATION}».

  uea-jarlibro-estraroj-extract.py --show YEAR PDF          the reading of one page, nothing written
  uea-jarlibro-estraroj-extract.py --hits H --tag T [--write] [--years …]
"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
# THE SET (cupel 33a, 2026-12-21, Garak; the editor 19:5x): «--set c33a» reads UEA's yearbooks 1947–1964,
# part I; without it, cupel 32 exactly as before
SET = _argv[_argv.index("--set") + 1] if "--set" in _argv else "c32"
assert SET in ("c32", "c33a", "c33b"), "--set c32, c33a or c33b"
LATE = SET in ("c33a", "c33b")   # cupel 33b (2026-12-23, Garak): 33a's form and rules
if "--set" in _argv: i_ = _argv.index("--set"); _argv = _argv[:i_] + _argv[i_ + 2:]
# 33b's READING FOR 33a (Ezri, 2026-12-23 10:08: ruled by the editor): «--reading 33b» gives 33a 33b's headings, marks, names and
# addresses; its volumes and pages stay its own, and without the switch 32 and 33a are read as before
RD = SET == "c33b"
if "--reading" in _argv:
    i_ = _argv.index("--reading"); assert SET == "c33a" and _argv[i_ + 1] == "33b", "--reading 33b is for --set c33a"; RD = True; _argv = _argv[:i_] + _argv[i_ + 2:]
sys.argv = [_argv[0], "--set", SET]
_spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(OJ)
_spec = importlib.util.spec_from_file_location("gx", os.path.join(ROOT, "tools", "uea-jarlibro-grupoj-extract.py"))
GX = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(GX)
sys.argv = _argv
DX, D = OJ.DX, OJ.D
assert OJ.SET == SET and D.endswith({"c32": "uea-jarlibro-1920-1946", "c33a": "uea-jarlibro-1947-1964", "c33b": "uea-jarlibro-1946-1974"}[SET]), f"the {SET} settings did not take"
KINDS = os.path.join(D, {"c32": "LIST-KINDS-2026-12-15-miles.tsv", "c33a": "PAGE-KINDS-2026-12-19.tsv", "c33b": "PAGE-KINDS-33B-2026-12-22.tsv"}[SET])
TABLE_YEARS = {1932, 1933, 1934, 1935, 1936, 1937, 1938, 1939, 1945, 1946} if SET == "c32" else set()
SPAN = {"c32": ("1920–1931", "the UEA and IEL yearbooks 1920–1931 (cupel 32)"), "c33a": ("1947–1964", "UEA's yearbooks 1947–1964, part I (cupel 33a)"),
        "c33b": ("1965–1974", "UEA's yearbooks 1965–1974 (cupel 33b)")}[SET]

# THE OFFICERS' MARKS, as the OCR leaves them (first match wins, so the compounds before their parts): «Vieprez.» for
# Vicprez., «Sekt,» and «Se kr.» for Sekr., «(ien.-Sekr.» for Ĝen.-Sekr., «Frez.» for Prez.
ROLES = [("vicprezidanto", r"V[il][ce]-?\s?[pP]rez(?:identoj|idanto|identino)?"),
         ("sekretario kaj kasisto", r"Sekr(?:etario)?\.?\s*(?:kaj\s+|-\s*|k\.?\s*)?Kas(?:isto)?"),
         ("ĝenerala sekretario", r"(?:Ĝen|Gen|\(ien|\(en|Cen)(?:eralaj?)?\.?\s*-?\s*[Ss]ekr(?:etarioj?)?"),
         ("vicsekretario", r"Vic-?\s?sekr(?:etario)?"),
         ("dua prezidanto", r"(?:2a|II\.?|Dua)\s*[PFp]rez(?:idanto)?"),
         ("tria prezidanto", r"(?:3a|III\.?|Tria)\s*[PFp]rez(?:idanto)?"),
         ("prezidanto", r"(?:(?:1a|I\.|Unua)\s*)?[PFp]rez(?:idanto|identino)?"),
         ("vicprezidanto", r"V\.?\s?P"),
         ("prokuristo", r"[Pp]rokur(?:o|isto)"),
         ("sekretario", r"Se\s?[kt]r(?:etarioj?|etariino)?|Sekt"),
         ("kasisto", r"Kas(?:isto|istino)?"),
         ("redaktoro", r"Red(?:aktoro)?"),
         ("bibliotekisto", r"Bibl(?:iotekist(?:o|ino))?"),
         ("asesoro", r"Asesoroj?"),
         ("fakestro", r"Fakestroj?"),
         ("administranto", r"Administranto"),
         ("direktoro", r"Direkt(?:oro|anto|antino)|Geschäftsführer"),
         ("kontaktpersono", r"Oni\s+sin\s+turnu\s+al"),
         ("notario", r"Notario"),
         ("patrono", r"Patron(?:o|oj|ino)"),
         ("revizoro", r"Revizoroj?"),
         ("trezoristo", r"Trezoristo"),
         ("anstataŭanto", r"Anstataŭantoj?"),
         ("honora membro", r"Honoraj\s+membroj"),
         ("kontrolisto", r"Kontrol(?:istoj?|\.)"),
         ("konsilanto", r"Konsilantoj?"),
         ("komitatano", r"[Kk]omi[tf]{1,2}a[tf]anoj|Membro-?konsilantoj|Estraranoj|Pliaj\s+komita(?:ta)?noj")]
_ALT = "|".join(f"(?P<r{i}>{p})" for i, (_r, p) in enumerate(ROLES))
# «Honora Vicprez.:», «Hon. Sekr.:»: the office honorary; a mark with its period and no colon before a name in capitals
# («Prez. JOHN MERCHANT,», 1926 PDF 82), the four short marks only
HON = r"(?P<hon>Hon(?:ora)?\.?\s*-?\s*)?"
MARK = re.compile(r"(?:(?<=[\s;.,:—])|^)" + HON + r"(?:(?:" + _ALT + r")\s*[.,]?\s*[:;]|(?P<dot>[PFp]rez|[Vv][il][ce]-?\s?prez|[Ss]ekr|Kas)\.\s+(?=[A-ZÀ-Ž])|(?P<kom>[Kk]omitatanoj)\s+(?=[A-ZÀ-Ž]\.)"
                  r"|(?P<gen>(?:(?:Unua|Dua|1a|2a)\s)?[A-Za-zÀ-ž][a-zà-ž]{2,}\.?(?:\s+[a-zà-ž]{1,12}\.?){0,4})\s*:(?!\s*\d))")
DOTROLE = {"prez": "prezidanto", "vicprez": "vicprezidanto", "sekr": "sekretario", "kas": "kasisto"}
# DO5: a generic mark's letters (small letters, accents and the OCR's ü kept, the rest dropped) → the office; «!» an entry's
# field that is no office (its «holder» an address or a periodical: «Ejo» 14, «Poŝta adreso», «Gazeto», «Ĉefgrupo»)
GENMAP = {**{k: "prezidanto" for k in ("drez", "piez", "brez")}, **{k: "ĝenerala prezidanto" for k in ("genprez", "ĝenprez")},
          **{k: "honora prezidanto" for k in ("orajprez", "honoraprezidanto")}, **{k: "honora membro" for k in ("orajmembroj",)},
          **{k: "vicprezidanto" for k in ("viceprez", "vieprez", "viepr")}, **{k: "vicsekretario" for k in ("viesekr",)},
          **{k: "vickasisto" for k in ("vickas",)}, **{k: "helpsekretario" for k in ("helpsekr", "helbsekr", "helpasekr")},
          **{k: "ĉefsekretario" for k in ("cefsekr", "ĉefsekretario")}, **{k: "ĉefsekretario kaj kasisto" for k in ("cefsekkajkasisfo",)},
          **{k: "ĝenerala sekretario" for k in ("ĝensekr", "gensekr")}, "aferasekr": "afera sekretario", "sexr": "sekretario",
          **{k: "direktoro" for k in ("dir", "direkt")}, **{k: "administranto" for k in ("admin", "adm")}, "administraoficisto": "administra oficisto",
          **{k: "patrono" for k in ("pafronaro", "patronaro")}, **{k: "protokolanto" for k in ("protokolanto",)}, "protektoro": "protektoro",
          **{k: "komitatano" for k in ("estrarano", "gvidantaro", "gvidantaroprovizora")}, "afergvidanto": "afergvidanto",
          **{k: "gvidanto" for k in ("gvidanto", "gvid")}, "kontrolantoj": "kontrolisto", **{k: "bibliotekisto" for k in ("bibl",)},
          "anstat": "anstataŭanto", "del": "delegito",
          **{k: "!ne ofico" for k in ("ejo", "poŝtaadreso", "gazeto", "qazefo", "üefgrupo", "ŭefgrupo", "ĝefgrupo", "ĉefgrupo", "ligo",
                                      "oroanizo", "organizo", "arhivo", "korespondajojnurallasekretario", "porĉiugrupanoj", "provizore")}}
# an adjective that names no nation, for the national members' test
NOTNATION = {"honora", "provizora", "ĉefa", "afera", "helpa", "administra", "loka", "nacia", "centra", "internacia", "poŝta", "unua", "dua", "tria", "supera", "estrara"}


# THE TOWN BEFORE A COUNTRY (2026-12-18, the blind 40 2026-12-18ef on e24, 4 of its 9 faults; the editor 11:0x):
# the national members' lines (DO5) print the address with its country, and the town was read from its last part:
# «Mendelssohnstr. 9, Berlin NO 43, Germ.» → «Germ», «Erzsebet korui 10, Budapest, Hungar.» → «Hungar», «Peschstrasse 29,
# Kreuzau b. Düren, Rheinland» → «Rheinland»; and the next entry's opening, «… Sfockho!m- Wa. Svisa.» → «Svisa». Before the
# town is read: a last part that is a country's abbreviation (COUNTRY_ABBR: «Roma.» is a town, so no pattern), an
# Esperanto country's name (-ujo, -lando, -io after 4 letters or more: «Belgio», not «Sofio») or a German region, is dropped while
# another part stays; a national adjective after a full stop at the end of the last part («Wa. Svisa») is cut off; and a
# postal district with its number («Berlin NO 43») and a «b. Düren» (bei) after the town are left off.
COUNTRY_ABBR = {"germ.", "hungar.", "hung.", "jugosl.", "angl.", "franc.", "ital.", "hisp.", "belg.", "nederl.", "holl.", "aŭstr.", "austr.",
                "svis.", "sved.", "norv.", "dan.", "finnl.", "pol.", "ĉeĥosl.", "ĉeĥoslov.", "bulg.", "rum.", "rus.", "est.", "latv.",
                "litov.", "portug.", "jap.", "ĉin.", "brazil.", "argent.", "usono", "u.s.a.", "skotl.", "irl.", "kanad.", "aŭstral."}
REGION_DE = {"rheinland", "westfalen", "sachsen", "bayern", "württemberg", "schlesien", "böhmen", "mähren", "tirol", "steiermark",
             "pommern", "thüringen", "hessen", "holstein", "ostpreussen", "ostpreußen", "galizien", "posen", "elsass", "lothringen"}


def town_from(pieces):
    ch = [p.strip() for p in ", ".join(pieces).split(",") if p.strip(" .;:")]
    def countryish(c):
        w = c.strip(" ;:")
        return bool(w.lower() in COUNTRY_ABBR
                    or re.fullmatch(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+(?:ujo|lando)\.?", w)
                    or re.fullmatch(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{3,}io\.?", w)
                    or w.strip(".").lower() in REGION_DE)
    while len(ch) > 1 and countryish(ch[-1]): ch.pop()
    if ch:
        # a postal district with its number («Berlin NO 43») and «b. Düren» («bei»: the town is the first) left off
        ch[-1] = re.sub(r"\s+(?:[NSOWE]{1,2}\.?\s*)\d+\.?$", "", ch[-1].strip())
        ch[-1] = re.sub(r"\s+(?:b\.|bei)\s+\S.*$", "", ch[-1])
        m = re.search(r"\.\s+([A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{2,}a)\.?\s*$", ch[-1])
        if m and m.group(1).lower() not in NOTNATION: ch[-1] = ch[-1][:m.start() + 1]
    return DX.town_of(", ".join(ch)) if ch else ""


COUNTRY33 = {k: v for v in ("Usono", "Urugvajo", "Kanado", "Argentino", "Maroko", "Aŭstralio", "Irlando", "Israelo", "Izraelo", "Aŭstrujo",
                            "Islando", "Gvatemalo", "Kuvajto", "Eire", "Aŭstrio", "Brazilo", "Meksiko", "Kubo", "Ĉilio", "Peruo", "Kolombio",
                            "Venezuelo", "Japanio", "Japanujo", "Ĉinio", "Ĉinujo", "Hindio", "Hindujo", "Egiptio", "Egiptujo", "Turkio", "Turkujo",
                            "Grekio", "Grekujo", "Nov-Zelando", "Sud-Afriko", "Alĝerio", "Tunizio", "Irano", "Koreio", "Koreujo", "Vjetnamio",
                            "Indonezio", "Madagaskaro", "Kongo", "Kamerunio", "Ekvadoro", "Bolivio", "Paragvajo", "Kostariko", "Haitio", "Jamajko")
             for k in [re.sub(r"[^a-zĉĝĥĵŝŭ]", "", v.lower())]}
COUNTRY33["arcentino"] = "Argentino"
MAP33 = {"sek": "sekretario", "dusek": "dua sekretario", "vicsek": "vicsekretario", "ases": "asesoro", "afergvestro": "afergvidanto",
         "estro": "estro", "afergvidantavieprez": "afergvidanta vicprezidanto", "afergvidantavicprez": "afergvidanta vicprezidanto",
         "afergviepr": "afergvidanta vicprezidanto", "afergvicpr": "afergvidanta vicprezidanto", "helpsekretariino": "helpsekretario",
         "viesekretariino": "vicsekretario", "vieprezidantino": "vicprezidanto", "administrantino": "administranto",
         "ĝenerala sekretario".replace(" ", ""): "ĝenerala sekretario", "ĝeneralaseketario": "ĝenerala sekretario",
         "konsilantajmembroj": "konsilanto", "konsiluntajmembroj": "konsilanto", "konsilantoj": "konsilanto", "eldonanto": "eldonanto",
         "helpredaktanto": "helpredaktoro", "pres": "prezidanto", "sckretario": "sekretario"}


def role_of(mk):
    if mk.group("kom"): return ("honora " if mk.group("hon") else "") + "komitatano"   # «Komitatanoj K. G. THOMSON», no colon (E28)
    if mk.group("gen"):
        g = re.sub(r"\s+", " ", mk.group("gen")).strip()
        # CUPEL 33a ONLY (the dry run of 2026-12-21 20:3x: 444 offices unknown; the editor 20:3x): the countries a specialist
        # body's national representatives are printed under that the rule below misses («Usono:», «Kanado:», «Irlando:»), and the
        # offices' short and feminine forms of these volumes; cupel 32 reads as before
        if LATE:
            k33 = re.sub(r"[^a-zĉĝĥĵŝŭü]", "", g.lower()).replace("ü", "ŭ")
            if RD:   # the address's last word before the mark («Oslo, Norv. Ĝen. sekr. kaj red.:»)
                g = re.sub(r"^(?:[\w-]+\.\s+)+(?=(?:[ĜG]en|Ĉef|Vic|Prez|Sekr?|Kas|Red|Afergvid|Dir)\w*\b)", "", g); k33 = re.sub(r"[^a-zĉĝĥĵŝŭü]", "", g.lower()).replace("ü", "ŭ")
                if A33 and re.match(r"Eldonant", g): return "eldonanto"
                if A33 and re.fullmatch(r"A[nm]oj", g): return "estrarano"
                if A33 and k33 == "redsekr": return "redakta sekretario"
                if A33 and k33 == "helpsekretario": return "helpsekretario"
                if re.match(r"(?i)(?:mem)?(?:Adr|Kot|Gaz|Orga|Orgs|Membr|Anoj|Stato|Servoj|Cel|Sidejo|Oficejo|Fondo|Voĉdon|Tel|Bibliotek|Kunven|Jarkunven|Eldon|Konklud|Avanta|Sekcioj|Informoj|Ceteraj inform|Bulteno|domadr)", g): return "!ne ofico"
                if re.match(r"Gvidanto de ", g): return g.lower().strip(" .:")
                if re.search(r"(?i)(?:^|\s)(?:sekcio|komisio|radio|studio|premio|akademio|konsilio|kolegio|biblioteko)$", g.strip(" .")): return "?" + g
                if k33 in MAP33B: return MAP33B[k33]
            if k33 in MAP33: return MAP33[k33]
            if k33 in COUNTRY33: return "reprezentanto por " + COUNTRY33[k33]
        for k, r in (("vicprez", "vicprezidanto"), ("prez", "prezidanto"), ("vicsekr", "vicsekretario"), ("sekr", "sekretario"), ("kas", "kasisto"), ("red", "redaktoro")):
            m = re.match(rf"(?i)(?:unua |dua |1a |2a )?{k}\w*\.?\s*(.*)$", g)
            if m: return ((g.split()[0].lower() + " ") if g.split()[0].lower() in ("unua", "dua", "1a", "2a") else "") + r + ((" " + m.group(1).strip(" .")) if m.group(1).strip(" .") else "")
        # DO5 (the build-debt review of 2026-12-17; Miles, the editor 22:1x): of run e22's 657 offices unknown, the marks the
        # OCR or a small letter hid, and the fields that are no office, by their letters alone
        k = re.sub(r"[^a-zĉĝĥĵŝŭü]", "", g.lower())
        if k in GENMAP: return GENMAP[k]
        # an international body's national members, «Hispana: NAME» (375 of e22's 657): the print's own adjective, «hispana
        # reprezentanto» (the editor 22:1x);
        # a country's name for heading («Aŭstralio: NAME»), «reprezentanto por Aŭstralio»
        w = g.strip(" .")
        if re.fullmatch(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{2,}a", w) and w.lower() not in NOTNATION: return w.lower() + " reprezentanto"
        if re.fullmatch(r"[a-zĉĝĥĵŝŭ]{3,}a", w) and w in ("estona", "rusa", "sveda", "germana", "angla", "franca", "pola", "dana"): return w + " reprezentanto"
        if re.fullmatch(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{2,}(?:io|ujo|lando|ono|uso|iko|ilo)", w) or w in ("Danzig",): return "reprezentanto por " + w
        return "?" + g
    if mk.group("dot"):
        k = re.sub(r"[^a-z]", "", mk.group("dot").lower()).replace("frez", "prez").replace("vlcprez", "vicprez").replace("vieprez", "vicprez")
        r = DOTROLE.get(k, "prezidanto")
    else:
        r = ROLES[int(next(g for g, v in mk.groupdict().items() if v is not None and g.startswith("r"))[1:])][0]
    return ("honora " + r) if mk.group("hon") else r


ESTRARO = re.compile(r"[E£]\s?s\s?[tf]\s?r\s?a\s?r\s?o\s*[.,]?\s*[:;]")
# the entry's next field, which ends the board («— Adreso:», «— Adr.:», «Korespondaĵoj al:»)
FIELD_END = re.compile(r"(?:(?<=[.;,])\s*A\s?d\s?r(?:\s?e\s?s\s?o)?\.?\s*[:;]|(?<=[.;])\s*Adr\.\s+(?=\d))|[—–]+\s*(?:A\s?d\s?r(?:\s?e\s?s\s?o)?|Korespond\w*|Oficejo|Sidejo|Gazeto|Organo|Servoj|Stato|Kot)\.?\s*(?:al\s*)?[:;]|\bKorespond\w*\s+al\s*:")
# an entry's opening: the organisation's name, then «— Fondo:» or, with no founding year given, «— Organizo:» / «— Estraro:»
# … or before any field of an entry (the first blind 40, 2026-12-16ea, E19, E26, E35, E39: «Esperanto-Asocio de Nord-Ameriko»,
# «Brazila Ligo Esperantista» open with «— Celo:», «— Gazeto:» …, and their boards had gone to the body before)
FIELDS = r"(?:F\s?[oa0]\s?n\s?d[oa0]|Organizo|[E£]s[tf]raro|Ce\s?/?\s?lo|K[o0]t(?:izo)?|K[o0]f|Gaze[tf]oj?|Organo|Servoj|S[tf]a[tf]o)"
OPEN = re.compile(r"^(?P<name>\W{0,3}[„“\"«]?[A-ZÀ-ŽĈĜĤĴŜŬ][^—]{2,140}?)\s*[.,)]?\s*[—–-]+\s*" + FIELDS + r"\s*\.?\s*[:;.,]")
FONDO_FIRST = re.compile(r"^\W{0,3}[—–-]*\s*" + FIELDS + r"\s*\.?\s*[:;]")
# a country's heading: a short line in capitals («HISPANIO.», «Bulgarija. BULGARIO. Carstvo Bulgarska.»)
COUNTRY = re.compile(r"\b([A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ-]{3,}(?:UJO|IO|ANDO|ONO|ADO|LANDO|UNIO|ARIO|ILO))\b")
NAMELIKE = lambda c: re.search(r"[A-ZÀ-Ž]{3}|[A-ZÀ-Ž][a-zà-ž]+\s+[A-ZÀ-Ž]", c) and not re.search(r"\d", c) and not DX.STREET.search(c) and len(c.split()) <= 5


FILLED = []


def board_pages(fill=False):
    """The «organizoj kaj estraroj» pages of LIST-KINDS; with FILL (B only, 1920–1931), the pages LIST-KINDS leaves out (the
    editor 22:3x; found 22:39: 119 pages, e.g. 1921 PDF 25, 27, 30, 31 of PDF 25–35): a hole of up to
    three pages inside a run of board pages, where the page is absent from LIST-KINDS or classed «urbolisto», or classed
    «alia» and carries an entry's field; and up to three pages before the first and after the last that carry one. Never a
    page classed «gazetoj» or «nomlistoj» (their own tools)."""
    if SET == "c33b": return {y: sorted({p for a, b in v for p in range(a, b + 1)}) for y, v in PAGES33B.items()}
    if LATE: return board_pages33()
    pp, kind = collections.defaultdict(list), {}
    for r in csv.DictReader(open(KINDS, encoding="utf-8"), delimiter="\t"):
        kind[(int(r["year"]), int(r["pdf"]))] = r["kind"]
        if r["kind"] == "organizoj kaj estraroj": pp[int(r["year"])].append(int(r["pdf"]))
    del FILLED[:]
    if fill:
        for y, ps in pp.items():
            if y in TABLE_YEARS or y not in OJ.VOLS: continue
            ps.sort(); pl = DX.page_lines(OJ.VOLS[y][0])
            fielded = lambda q: bool(B_FONDO.search(" ".join(OJ.clean(x) for _n, x in pl.get(q, []))) or B_EST.search(" ".join(OJ.clean(x) for _n, x in pl.get(q, [])))
                                     or re.search(r"[—–]\s*A\s?d\s?r(?:\s?e\s?s\s?o)?\s*\.?\s*[:;]", " ".join(OJ.clean(x) for _n, x in pl.get(q, []))))
            def ok(q, inside):
                k = kind.get((y, q), "")
                if k.startswith(("gazetoj", "nomlistoj", "organizoj")) or not pl.get(q): return False
                if inside and (not k or k.startswith("urbolisto")): return True
                return (not k or k.startswith(("urbolisto", "alia"))) and fielded(q)
            add = []
            for a, b in zip(ps, ps[1:]):
                if 1 < b - a <= 4: add += [q for q in range(a + 1, b) if ok(q, True)]
            for step, edge in ((-1, ps[0]), (1, ps[-1])):
                q = edge + step
                while abs(q - edge) <= 3 and ok(q, False): add.append(q); q += step
            ps += add; FILLED.extend((y, q) for q in add)
    return {y: sorted(set(v)) for y, v in pp.items()}


# CUPEL 33a (UEA 1947–1964, part I; 2026-12-21, Garak): the national associations («Landaj Asocioj») and the specialist ones
# («Fakaj Asocioj»), before the delegates' address book. Each association opens with its name in capitals, then «Fondita …»,
# «Organo: …» and one officer a line («Prezidanto: Raimund Cech, Lindengasse 8-II/11, Wien VII.»). Only the first section's
# running head is printed in every volume, so a section's pages are: a page carrying the section's heading, before the delegates'
# range, and the pages after it while Miles's page survey (PAGE-KINDS-2026-12-19.tsv) counts two board marks or more on them,
# one page without allowed inside.
# THE PAGES BY HAND (the editor 20:0x: the sections' pages fixed per volume, as cupel 32's settings fix theirs; Garak's look of
# 2026-12-21, scratchpad c33a/faka33.py, fakarange33.py, fakaend33.py). The specialist section runs from «Kunlaborantaj Fakaj
# Asocioj» through «Neneŭtralaj organizoj kunlaborantaj» and S.A.T., to the next section (the Akademio, «Specialaj kulturaj
# aktivecoj», the congresses, the periodicals); its own running head is printed in 1963–1964 only. The national section of
# 1947–1949 prints no officers' marks the survey counts, so its pages are given too.
FAKA33 = {1947: (53, 56), 1948: (42, 49), 1949: (49, 57), 1950: (57, 69), 1951: (57, 72), 1952: (55, 74), 1953: (61, 79), 1954: (65, 79),
          1955: (73, 87), 1956: (44, 61), 1957: (55, 72), 1958: (67, 85), 1959: (81, 103), 1960: (68, 91), 1961: (68, 95), 1962: (71, 97),
          1963: (69, 102), 1964: (80, 113)}
LANDA33 = {1947: (47, 48), 1948: (40, 41), 1949: (46, 48), 1957: (24, 29)}   # 1957: its PDF 6 names the section in a list of contents
# CUPEL 33b: the sections «Landaj Asocioj», «Fakaj Asocioj» (from 1970 «Fakaj Organizaĵoj») and «Neneŭtralaj Organizoj», by the running
# head printed on every page; between them, left out, the list of the living pioneers, TEJO, the information offices. From 1971 the sections
# stand in part II.
PAGES33B = {1965: [(29, 38), (100, 104), (106, 111)], 1966: [(24, 34), (87, 111), (113, 120)], 1967: [(21, 31), (85, 98), (100, 102)],
            1968: [(21, 31), (67, 81), (83, 85)], 1969: [(23, 33), (71, 89)], 1970: [(38, 49), (51, 65)], 1971: [(77, 89), (91, 105)],
            1972: [(79, 108), (110, 126)], 1973: [(99, 130), (132, 147)], 1974: [(87, 99), (101, 116)]}
if SET == "c33b":
    BVOLS = {y: OJ.VOLS[y] if y < 1971 else (f"UEA-Jarlibro-{y}-II", 0, 0, str(y), f"la dua parto de la Jarlibro {y}") for y in PAGES33B}
else: BVOLS = OJ.VOLS
def _fold33(t):
    import unicodedata
    return re.sub(r"[^a-z]", "", "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower())
def board_pages33():
    """The national section (1950 on: from the page whose first three lines name «Landaj Asocioj», on while the survey counts two board
    marks or more, one page without allowed inside; 1947–1949 by LANDA33) and the specialist section (FAKA33)."""
    marks = collections.defaultdict(dict)
    for r in csv.DictReader(open(KINDS, encoding="utf-8"), delimiter="\t"):
        marks[r["item"]][int(r["pdf"])] = int(r["board_marks"] or 0)
    pp = {}
    for y, (item, pa, _pb, _d, _pr) in OJ.VOLS.items():
        pl, mk, got = DX.page_lines(item), marks.get(item, {}), set()
        if y in LANDA33: got.update(range(LANDA33[y][0], LANDA33[y][1] + 1))
        else:
            h = next((p for p in sorted(pl) if p < pa and "landajasocio" in _fold33(" ".join(t for _n, t in [x for x in pl[p] if x[1].strip()][:3]))), None)
            if h is not None:
                got.add(h); q = h + 1
                while q < pa and (mk.get(q, 0) >= 2 or (mk.get(q + 1, 0) >= 2 and q + 1 < pa)):
                    got.add(q); q += 1
        if y in FAKA33: got.update(range(FAKA33[y][0], FAKA33[y][1] + 1))
        pp[y] = sorted(got)
    return pp
# an association's opening: its name in capitals at the line's start («AUSTRIA ESPERANTISTA FEDERACIO, Fünfhausgasse …»,
# «KVAKERA ESPERANTISTA SOCIETO»), eight capitals or more and no small letter, never a running head or a heading
OPEN33 = re.compile(r"^\W{0,3}(?P<name>[A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ][A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ0-9 .'’&()/-]*?[A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ)])(?=\s*[,.;]|\s*$|\s+[A-ZÀ-Ž]?[a-zà-ž\d])")
# 33b's own mends (the reading of 2026-12-23 01:24, 750 associations): a name in capitals broken over lines («… ASOCIO DE JURIS-» /
# «TOJ-ESPERANTISTOJ (IEAJ)», «KATOLIKA UNUIĜ» / «O ESPERANTISTA»); the advertisements and section headings in capitals, and «Landaj
# Informaj Fakoj», which end an entry and open none; the marks in small letters («ĝen, sekr.:», «vicprezidantoj:»); the report printed
# after a board; the titles («prof-o d-ro», «Ark.»), by the delegates' own late_name33
_C33 = "A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ"
_L33 = "a-zß-öø-ÿĉĝĥĵŝŭšžčř"
OPEN33B = re.compile(rf"^\W{{0,3}}(?P<name>[{_C33}][{_C33}0-9 .'’&()/-]*?[{_C33})])(?=\s*[,.;:](?![A-Z]\.)|\s*$|\s+[A-ZÀ-Ž]?[{_L33}\d])")
NAMECONT33B = re.compile(rf"^\W{{0,4}}(?P<n>[{_C33}][{_C33} .'’&()-]*?[{_C33})-]|[{_C33}])(?=\s*[,.;:|]|\s*$|\s+[A-ZÀ-Ž]?[" + _L33 + r"\d])")
NOT33B = re.compile(r"(?i)KUNLABORANTAJ\s+KUN|ALI[GĜ]INTAJ\s+AL|LANDAJ\s+ASOCIOJ|INFORMAJ\s+FAK|LIGITA\s+KUN")   # a section's end
SKIP33B = re.compile(r"FAKAJ\s+KAJ\b|SPECIALI[GĜ]ITAJ|ORGANIZA[JĴ]OJ\s*!|RE[GĜ]O\s+LEAR|MEMORLIBRO|INTERNACIA\s+MONO\b|INDIVIDUA\s+KORESPOND|KAUKAZAJ|TUTPA[GĜ]AJ|VERDA\s+FILM|ANONCOJN|REVUO\s+EN\s+LA")   # an advertisement inside an entry: the line passed over
SMALL33B = re.compile(r"(?<![\w-])(?:vicprezidant(?:oj|o|ino)|prezidant(?:o|ino)|[ĝg]enerala\s+sekretari(?:o|ino)|[ĝg]en[.,]\s?sekr(?:etario)?|sekretari(?:o|ino)|sekr|kasist(?:o|ino)|kas|(?:ĉef)?redaktoro|gvidanto|vicprez|prez)(?=\.?\s*(?:-\s*kas(?:isto)?\.?\s*)?:)")
SCRAP33B = re.compile(rf"^(?:[^\w]*(?:[a-zà-ž0-9]{{1,3}}|[A-Z][a-z]|[A-Z]{{2}}\))[.,)]*\s+){{1,3}}(?=(?:[{_C33}][{_C33}-]{{3,}}\s+(?:kaj\s+)?){{0,3}}[{_C33}-]*(?:ESPERANT|SCIENCA|TURIS|INTERNACIA|UNIVERSALA|LIGO|ASOCIO))")
TAIL33B = re.compile(rf"(?<=[{_C33}-])\s+['’\]|l.;*]{{1,3}}\s*$")
NAMEFIX33B = [(r"^(?:TISTA \(IKUE\)|O ESPERANTISTA)$", "INTERNACIA KATOLIKA UNUIĜO ESPERANTISTA (IKUE)"), (r"^I\s?UKSEMBURGA", "LUKSEMBURGA"), (r"ESP[EI] ?R ?A ?N ?T(?= ?O\b| ?IST)|E SPERANT", "ESPERANT"), (r"ESPERANT (?=O\b|IST)", "ESPERANT"),
              (r"ESPERANTIS-? ?T ?A\b|ESPERANTIST A\b", "ESPERANTISTA"), (r"ESPERANTIS-TOJ", "ESPERANTISTOJ"), (r"^POLA ESPER$", "POLA ESPERANTO-ASOCIO"), (r"(NORDA AMERIKO)\b.*$", r"\1 (E.L.N.A.)"), (r"JURISFOJ", "JURISTOJ"), (r"UNUIGO\b", "UNUIĜO"),
              (r"UNUIĜ(?= \(IKUE)", "UNUIĜO ESPERANTISTA"), (r"ESPERANT-? ?LINGVA|ESPERANTLING-VA", "ESPERANTLINGVA"), (r"- (?=[A-Z])", "-"), (r"(?<=[A-Z] )([A-ZĴ]{3,6})\)$", r"(\1)"), (r"ASOCIO DE ESPERANTISTOT", "ASOCIO DE ESPERANTISTOJ")]
if SET == "c33a" and RD:
    NAMEFIX33B += [(r"MARKOKO KOLEKT", "MARKKOLEKT"), (r"POSTMARK", "POŜTMARK"), (r"C(?:EA|E)?[HR]O?SLOVAK|CEAROSLOVAK|CEHOSLOVAK", "ĈEĤOSLOVAK"), (r"RES-PUBLIKO", "RESPUBLIKO"), (r" HAJ ", " KAJ "), (r"^K-(?=PORTUGALA)|^LOS |^LA-(?=UNIVERSALA)", ""), (r"\s+E\.A$|(?<=ESPERANTISTA) A$", ""),
                   (r"(TUTMONDA ESPERANTISTA [JĴ]URNALISTA)$", r"\1 ASOCIO"), (r"(?<=ESPERANTISTA) JURNAL", " ĴURNAL"), (r"\(S\.A\.T\W*$", "(S.A.T.)"), (r"\(T\.J\.O\W*$", "(T.J.O.)"), (r"(KRISTANA ESPERANTISTA LIGO)(?: INTERNACIA)?(?:\W+K\W?E.*)?$", r"\1 INTERNACIA"),
                   (r"^(?:A|ISTA|[ĴJ]|L|I|LA|KUN ?LABORANTAJ|ORGANIZOJ KUN ?LABORANTAJ) (?=UNIVERSALA|TUTMONDA|INTERNACIA|HISPANA)", ""), (r"ESBERANTO", "ESPERANTO"), (r"^ESPERANTISTA \(ISAE\)$", "INTERNACIA SCIENCA ASOCIO ESPERANTISTA (ISAE)"), (r"^(?:ONTO |LA )?ESTAS NIA$|^ONTO ESTAS NIA$", "NEDERLANDA ESPERANTO-ASOCIO"), (r"'-ORGANIZO", "-ORGANIZO"), (r"^(?:VEOJ|Z|L\.) (?=TUTMONDA|HINDA|VETERANA)", ""),
                   (r"^SPERANTISTA", "ESPERANTISTA"), (r"NÖORD", "NORD"), (r"ESPERANTISTOT", "ESPERANTISTOJ"), (r"ESPERAN\W+O-ASOCIO", "ESPERANTO-ASOCIO"), (r"HERCEGOVINAESPERANTO", "HERCEGOVINA ESPERANTO"), (r"^CENOSLOVAKA", "ĈEĤOSLOVAKA"), (r"^CINA ", "ĈINA "), (r"(NEDERLANDA ESPERANTO-ASOCIO) P\W*C?\W*$", r"\1"), (r"(JUGOSLAVIA ESPERANTO) LIGO", r"\1-LIGO"), (r"\bSAK-", "ŜAK-"), (r"\bREGA BELGA", "REĜA BELGA"), (r"^INTERNACIA DE BLINDAJ", "LIGO INTERNACIA DE BLINDAJ")]
# rows printed where they do not belong: the page itself repeats the Finnish board under the Danish league (1963-I PDF 26, l. 934, 936; the league's own stand above)
DROP33A = {(1963, 26, 934), (1963, 26, 936)}
# THE HOLDS (Garak, 2026-12-23, every new and every weakly joined person of the dry run n3 read against the profile): stem -> (the name's pattern, why). The third
# group by Ezri's rule of 00:40: a common surname, the forename in the profile only by lines over 25 years off
HOLD33A = {"zamenhof": ("", "L. Zamenhof de Varsovio, 1947–1949: ne la aŭtoro (†1917)"), "martin": ("^Jacques", "la Jacques Martin de la profilo falis en 1915"), "castro": ("", "José Albuquerque e Castro; la profilo havas la hispanan idiston José Castro"),
           "wells": ("^J", "la profilo havas J. C. Wells nur en 1907"), "lewis": ("^P", "la profilo havas nur S-inon P. Lewis (1907)"), "kolev": ("", "D. Kolev de Sofia; la profilo havas Dojĉo Kolev de Ruse kaj aliajn"), "mudrak": ("", "por Kanado; la profilo havas Walter Mudrak de Wien (1924–1936)"),
           "stahl": ("^Hans", "ofta nomo; la profilo havas Hans Stahl nur en 1910–1911"), "clark": ("^Mary", "ofta nomo; la profilo havas Mary Clark de Foxboro (1909)"), "silva": ("", "ofta nomo; nur la antaŭnomo, 50 jarojn for"),
           "todorov": ("^Todor", "ofta nomo; la profilo ne havas la antaŭnomon Todor"), "bourgeois": ("^Maurice", "la profilo havas Maurice Bourgeois de Parizo (1910)"), "pereira": ("Maria", "ofta nomo; la profilo havas Maria nur en aliaj nomoj (1907–1913)")}
def at33a(t):
    """A town of 33a without its district's number, the printer's scrap or a half word."""
    t = re.sub(r"^\(\d+ ?\w?\)\s*|(?<=[a-z])\s+\d{1,2}$|^(?:A|Mem|E|INTER)\s+(?=[A-ZÀ-Ž][a-z])", "", t.strip())
    t = re.sub(r"^.*\b(?:Road|Street|Avenue)\s+(?=[A-Z][a-z]+$)", "", t)
    return "" if t in ("Cetera", "Welling", "Winter", "Nowa", "Sekr-Kasisto") or re.search(r"\w- |\d", t) else t
_CTY33A = r"(?:[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+(?:ujo|ujJo|lando)|Usono|Kanado|Brazilo|Argentino|Israelo|Jugoslavio|Italio|Ĉeĥoslovakio|A[ŭüu]stralio|Nov-Zelando|Pollando)"
NOTOWN33A = re.compile(r"(?i)^\W*(?:Zch|Adm|Sek|Pre|Orga.*|Est|Beds|Clacks|Lanes|Hon|Honorofica.*|Chief|Gvidanto.*|Medicina Fak.*|Transvaal|Oregon|Louisiana|(?:Okcidenta )?A[ŭüu]stralio|A\.? ?C\.? ?T|Kasisto.*|Centra .*|Landaj .*|INTER|INTERNACIA.*|SE|ZE|LI|LUI|Mi|p\.? ?k\..*|[\d ]*Frs|.*(?:str|strasse|straße|gasse|gatan)\.?\s*\d*)\W*$")
def rest33a(rest):
    """The holder's pieces of 33a: an address ends at its country; what follows (the next office, its holder, the text) is no part of it."""
    out = []
    rest = [y for x in rest for y in re.split(r"(?<=\d)\.\s+(?=[A-ZÀ-Ž][a-zà-ž]{3,}$)", x.strip())]
    for i, r in enumerate(rest):
        if i and re.fullmatch(r"\s*\d{1,2}\s*", r) and out and re.search(r"[a-z]$", out[-1]): out[-1] += " " + r.strip(); continue
        r = re.sub(r"^[.\s/]+(?=[A-ZÀ-Ž])", "", r); r = re.sub(rf"\s+Vr\.\s+({_CTY33A})$", " Vr", r)
        m = re.match(rf"^\W*({_CTY33A})(?:\s*\((okc|or)\w*\.?\))?(?=$|\W)", r)
        if m and i: out.append(m[1].replace("ujJo", "ujo")); break
        if i and re.search(r":|^(?:kaj )?s-(?:ro|ino)\b|^Ni havas|^Centra |^Sekretariejo", r):
            h = re.split(r"\.\s+(?=[A-ZĈĜĤĴŜŬ])", r)[0]
            if h != r and ":" not in h: out.append(h)
            break
        out.append(re.sub(r"\.\s+(?:[a-zĉ]{1,8}(?:\s+[a-z]{1,6})?|SE|ZE|LI|LUI|Mi|E|Sekretario?\b.*)\.?\s*$", "", r))
    while len(out) > 1 and NOTOWN33A.match(out[-1]) and not re.search(r"\d", out[-1]): out.pop()
    return out
def marks33b(x):
    """The marks in small letters given their capital, the plural its singular; the text's length kept (the offsets)."""
    x = re.sub(r"([Vv]icprezidant)oj\s+S-roj(?=\s)", lambda m: (m[1] + "o:").ljust(len(m[0])), x)
    x = re.sub(r"\b((?:Vic)?[Pp]rezidant(?:in)?o|Sekretari(?:in)?o(?:-\s?[Kk]asisto)?|Kasist(?:in)?o|Redaktoro)(\s+)[-–—](?=\s+[A-ZÀ-Ž])", lambda m: m[1] + ":" + m[2], x)
    x = re.sub(r"\bGvidanto de (?:la )?[A-ZĈĜĤĴŜŬ]?[a-zĉĝĥĵŝŭ]* ?[Ss]ekcio(?=[^:]{0,3}:)", lambda m: m[0][:1] + m[0][1:].lower(), x)
    x = re.sub(r"([VvĈĉ][il]?[ce]-?\s?[Pp]rezidant)oj(\s*[:;])", r"\1o \2", x)
    if A33:
        x = re.sub(r"\bHelp-?sek\w+(?=\s*:)", lambda m: "Helpsekretario"[:len(m[0])].ljust(len(m[0])) if len(m[0]) >= 14 else m[0], x)
        x = re.sub(r"\bRed\.\s+sekr\.?(?=\s*:)", lambda m: "Redsekr".ljust(len(m[0])), x)
        x = re.sub(r"\bSekreta[vr][il]o-kasisto", "Sekretario-kasisto", x); x = x.replace("San Ste Tel. 4.15.56. fano 23", "San Stefano 23".ljust(29)).replace("Mugo Salokannel", "Hugo Salokannel")
        x = re.sub(rf"(,\s+{_CTY33A}):(?=\s+[A-Z][.,]\s?[A-Z][.,])", r"\1;", x)   # «Rio de Janeiro, Brazilo: A, R. Campbell»
    x0_ = x
    x = SMALL33B.sub(lambda m: m[0] if A33 and re.search(r"\bkaj\s+$", x0_[:m.start()]) else m[0][:1].upper() + re.sub(r"^(.en),", r"\1.", m[0])[1:], x)
    x = re.sub(r"(?<![\w,] )\b([A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭü]{1,}(?:ujo|io|lando|ono|ado|ilo|aelo|eksiko|ino|iko))\s?;(?=\s+(?:D-r|S-|F-ino|Prof|In[gĝ]|[A-ZÀ-Ž]\.|[A-ZÀ-Ž][\w'’-]+\s+[A-ZÀ-Ž]))", lambda m: m[0] if A33 and re.search(r";\s+[^;:\d]{4,60}$", m.string[:m.start()]) else (m[1] + ":").ljust(len(m[0])), x)
    x = re.sub(r"\bNov-Zelando(?=\s*:)", "Novzelando ", x); x = re.sub(r"\bSud-Afriko(?=\s*:)", "Sudafriko ", x)
    x = re.sub(r"\bSek\.-(?=\s?[Kk]as)", "Sekr-", x); x = re.sub(r"\bV-estro(?=\s*:)", "Vestro ", x)
    return re.sub(r"(Sekr(?:etario)?\.?\s*-\s*)k(?=as)", r"\1K", x)
MAP33B = {"novzelando": "reprezentanto por Nov-Zelando", "sudafriko": "reprezentanto por Sud-Afriko", **{a + "endir": "ĝenerala direktoro" for a in "ĝg"}, **{a + "en" + s + "kajred": "ĝenerala sekretario kaj redaktoro" for a in "ĝg" for s in ("sekr", "sek")},
          **{a + "ensek": "ĝenerala sekretario" for a in "ĝg"}, "ĉefredaktoro": "ĉefredaktoro", "ĉefred": "ĉefredaktoro", "ĉefkasisto": "ĉefkasisto", "vicestro": "vicestro", "vestro": "vicestro", "ceterajkomitatanoj": "komitatano", "ĉefsekr": "ĉefsekretario", "cefsekr": "ĉefsekretario", "cefkasisto": "ĉefkasisto", "turnirgvidanto": "turnirgvidanto", "klasisto": "kasisto",
          "afergvidestro": "afergvidanta estro", "afergvidantaestro": "afergvidanta estro", "aliajestraranoj": "estrarano", "estraranoj": "estrarano", "estrarano": "estrarano",
          "anstataŭantodelagvidanto": "anstataŭanto de la gvidanto", "reprezentantoj": "reprezentanto", "landajdelegitoj": "landa delegito"}
CUT33B = re.compile(r"(?<=[.”\"])\s+(?=[„“”\"]*T[.,]?\s?[.,]?C\b|(?:La|En|Ĝi|Ili|Dum|Nia|Ni|Oni|Ĉi|Tiu|Por|Al|Laŭ|Post|Krom|Pro|Se|Kun|Kaj|Jam|Tre|Estis|Estas|Okazis|LEA|LEEN)\s|Sekr\./|(?:Kotizoj?|Celoj?|Organo|Oficiala|Sekcioj?|Literaturo?a?|Membroj?|Membreco|Oficejo|Adreso|Bulteno|Biblioteko|Agado|Informoj|Landaj|Reprezentantoj|Eldonaĵoj|Kunvenoj|Kongresoj|Sidejo|Honorofica|Neneŭtralaj|Kunlaborantaj|Aliĝintaj|V-estro|Vestro)\b)")
TWO33B = re.compile(r"^(?:[SFD]-r?\w{1,3}o?\s+)?(?:[A-ZÀ-Ž][a-zà-ž]{1,2}\.\s?)+(?:[A-ZÀ-Ž]\.\s?)*[A-ZÀ-Ž][\wà-ž-]{2,}$")
NAME33B = re.compile(r"^(?:[SFD]-r?(?:in)?o\s+)*[A-ZÀ-Ž][\w'’-]*\.?(?:\s+(?:[dD]e|[dD]a|do|dos|[vV]an|[vV]on|der|den|[lL]a|[lL]e|[eE]l|y|e|di|du|ten|ter|[A-ZÀ-Ž][\w'’-]*\.?)){0,5}\s+[A-ZÀ-Ž][\w'’-]{2,}$")
NONAME33B = re.compile(r"(?i)revuo|internacia|esperant|komitat|bulteno|kongres|membro|fondita|asocio|ligo|instituto|kotizo|fervojist|sekcio|gramatik|okazis|universitat|oficejo|adreso|TEJO|servo\b")
# THE TOWN (the dry run e33ba: «Italujo», «Lancs», «Germanujo. '», «Sidejo», «ĉe C.L.E» stood for towns): the countries, their short forms, the counties
# and states, an address «ĉe …» and the next heading's scrap are no town
NOTOWN33B = re.compile(r"(?i)^(?:(?:F\.?\s?R\.?\s*)?[a-zĉĝĥĵŝŭ-]+(?:ujo|lando|unio)(?:\s*\(?ok\w*\.?\)?)?(?:\s+\w{1,5})?|(?:Brit|Ital|Japan|Belg|Dan|Hispan|German|Norveg|Sved|Svis|Franc|Pol|Hungar|Jugoslav|Ĉeĥoslovak|Bulgar|Rumani?)(?:\.|io|i)|Usono|Kanado|Brazilo|Argentino|Israelo|Aŭstralio"
    r"|(?:Germ|Franc|Ital|Belg|Ned|Norv|Dan|Jug|Pol|Hung|Bulg|Rum|Brit|Usono?|Svis|Sved|Finn|Hisp|Aŭstr|Uzbekistan SSR|SSR|Soveta Unio)\.?|Lancs|Yorks(?:hire)?|Essex|Kent|Surrey|Berks|Cheshire|Durham|Middlesex|Middx|Sussex|Herts|Hants|Devon|Ont|Que|B\.?C|Calif(?:ornia)?|Illinois|Ill|Mich|Mass|Pa|Ore|Wash|N\.?Y|N\.?J|Vic|N\.?S\.?W|Qld"
    r"|D\.?\s?C|Tel|Str|Imm|Sidejo|Literatur\w*|isto|(?:ĉe|ce|te)\s.*|(?:sama\s)?adreso.*|.*(?:Organiz|Kunlaborant|Aliĝint|-adreso|Asocioj|Ĝen\b).*)\W*$")
def rest33b(rest):
    """The holder's pieces without what stands after the town."""
    r = [re.sub(r"^['\"”|\].\s]+|[\s'\"”|\]]+$|\.\s+[a-zĉ]{1,5}$", "", x) for x in rest]; r = [x for x in r if x]
    while r and NOTOWN33B.match(r[-1].strip(" .;:")): r.pop()
    if r: r[-1] = re.sub(r"\.\s+(?:" + "Tel|Jugoslavia|Nov-|Neneŭtr|Kunlabor|Aliĝ|Honorofica" + r").*$", "", r[-1])
    return r
# THE FORENAME'S OWN EVIDENCE (the dry run e33bb, 2026-12-23): «Marc Rohrbach» had joined ROHRBACH by a legilo's note «ne Marc Rohrbach», «Hugo Kraus» KRAUS by
# «nek Hugo nek Lavoslav Kraus», «Jean Guillaume» GUILLAUME by «… Guillaume, Jean Borel …»: the forename must stand beside the surname, the negations left out, in a
# line that is not itself a yearbook's join by the forename. A full forename the profile does not know, joined by the town, is held where the profile has five or more
HOLD33B = {*([] if SET == "c33a" else [("farkas", "e")]), ("jensen", "thea"), ("marton", "lajos"), ("giuglea", "ion"), ("kostiainen", "v")}   # S-ino E. Farkas: held in the delegates (Ezri, 2026-12-23 00:40); S-ino Thea Jensen at A. Jensen’s address: undecided; the last three undecided in the blind 40 of the boards (2026-12-23)
_T33B = {}
def _f33b(s):
    for a, b in (("ł", "l"), ("Ł", "L"), ("ø", "o"), ("Ø", "O"), ("ß", "ss"), ("đ", "d")): s = s.replace(a, b)
    return "".join(c for c in _nfc33("NFD", s) if not 0x300 <= ord(c) <= 0x36F).lower()
def forename33b(label, name, how):
    """"" where the join stands, else the verdict it is held under."""
    if label not in _T33B: _T33B[label] = [re.sub(r"(?<=[a-z])-(?=[a-z])", " ", _f33b(x)) for x in _prof33(label).split("\n") if x.startswith("- $$$") and "la persona nomo" not in x]
    L = _T33B[label]; w = [_f33b(x) for x in re.findall(r"[^\W\d_][\w'’-]*\.?", re.sub(r"(?<=\w)-(?=\w)", " ", re.sub(r"^(?:[SFD]-r?(?:in)?o\s+)+", "", name)))]
    if len(w) < 2: return ""
    s, g = re.escape(w[-1].strip(".")), w[:-1]; full = [re.escape(x) for x in g if len(x) >= 3 and not x.endswith(".")]
    if (label.lower(), g[0].strip(".")) in HOLD33B: return "held: mane, necerta"
    if not full: return ""
    F = "(?:" + "|".join(full) + ")"; neg = re.compile(rf"\b(?:ne|nek|malsama\w*|alia\w*)\b (?:(?:la|de|d-ro|s-ro|s-ino|prof\.?) )*(?:[\w'’.-]+,? \(?)?{F}\b")
    side = re.compile(rf"\b{F}(?:\.? [\w'’-]+\.?){{0,2}} {s}\b|\b{s},? \(?{F}\s*(?=[),;·*]|$)")
    if any(side.search(neg.sub(" ", x)) for x in L): return ""
    if how.startswith("la persona nomo"): return "held: la antaŭnomo ne ĉe la familia nomo en la profilo"
    if any(re.search(rf"\b{full[0][:1]}\.? ?(?:[a-z]\. ?)?{s}\b", x) for x in L): return ""
    fore = {m[1] for x in L for m in re.finditer(rf"\b([a-z]{{3,}}) (?:[a-z]\. )?{s}\b", x)} - {"kaj", "sro", "ino", "prof", "estas", "far", "dro", "fraulino", "sinjoro", "doktoro", "the", "van", "von", "de"}
    return "held: la antaŭnomo ne en la profilo" if len(fore) >= 5 else ""
def person33b(name): return bool(TWO33B.match(name) or NAME33B.match(name)) and not NONAME33B.search(name)
def holder33b(h):
    if not A33: return _holder33b(h)
    h = re.sub(r"^\W*(?=[A-ZÀ-Ža-z])", "", h.replace("F-ıno", "F-ino")); h = re.sub(r"^[€£]", "", h)
    h = re.sub(r"^((?:Ĉef)?[Rr]edaktoro)\s+\W*([^,]+)", lambda m: m[2] + ", redaktoro", h)
    h = re.sub(r"^(?:Akad\.|Pastoro|Dott\.)\s+(?=(?:Prof\. )?[A-ZÀ-Ž])", "", h); h = re.sub(r"^([A-ZÀ-Ž][^,()\d]{3,40}?)\s*\(([A-ZÀ-Ž][a-zà-ž]{3,})\)\W*$", r"\1, \2", h)
    t = re.match(r"^(?:[SFD]-r?(?:in)?o|[sfd]-r?(?:in)?o)\s+(?=[A-ZÀ-Ž][\w'’-]+\s*(?:,|$))", h); r = _holder33b(h)
    return "S-ro " + r if t and t[0].lower().startswith("s-ro") and " " not in r.split(",")[0].strip() else r
def _holder33b(h):
    h = re.sub(r"(?<=[a-zà-ž])&(?=[\s,a-z])", "é", h)   # «Andr& Bourdeaux»
    ttl = r"^(?:S-roj\s+|Vicprezidantoj\s+|Red\.\s+|helpanto\s+|(?:Komponist|Rektor|Pastor|Direktor)o\s+(?=[A-ZÀ-Ž])|(?:[Aa]rk|[Gg]eom|[Gg]eod|[Kk]and|[Ss]ac|[Mm]ag|[Pp]rof|[Ii]n[gĝ]|[Dd]ipl|[Dd]rs)\b\s?[.,]?\s*(?:-\s?(?:in)?o\s+)?|[Pp]rof(?:esoro|-(?:in)?o)\s+|[Ss]-ro\s+)+"
    h = re.sub(ttl, "", h.strip()); h = OJ.late_name33(h, None, ""); h = re.sub(ttl, "", h)
    h = re.sub(r"\s+[\]\[|]\s+", " ", h)
    h = re.sub(r"^(Vakas\W+)?(?:Help-?|Dua\s)[Ss]ekr?\.?(?:-[Kk]asisto)?:\s*", "", h)   # «Dua sek.-kasisto: D-ro Lajos Marton» (the office's «dua» put on by the caller)
    h = re.sub(r"^([^,()\d]{4,50}?)\s*\(([a-zĉĝĥĵŝŭ][^()]{3,40})\)", r"\1, \2", h)   # «Kazimierz Tymiński (arkitekto)»
    h = re.sub(r"^([^,()\d]{4,50}?)\s*\([A-ZÀ-Ž][^()]{2,30}\)(?=\s*,|\s*$|\s+[A-ZÀ-Ž][a-z]+,)", r"\1", h)   # «Omar Aĵouz (Mohieddin Aĵouz)», «S-ino Bumi (Rhie) Kim»
    h = re.sub(r"^([A-ZÀ-Ž][\w'’-]{2,})\s+([A-ZÀ-Ž]\.(?:\s?[A-ZÀ-Ž]\.)?)(?=\s*,|\s*$)", r"\2 \1", h)   # «Kuster J.»
    h = re.sub(r"^((?:[SFD]-r?(?:in)?o\s+)*)((?:[A-ZÀ-ŽĈĜĤĴŜŬ][.,]\s?)+)(?=[A-ZÀ-Ž])", lambda m: m[1] + "".join(c + ". " for c in re.findall(r"[A-ZÀ-ŽĈĜĤĴŜŬ]", m[2])), h)   # «R.G. Robertson», «R. W, Perrenoud»
    return re.sub(r"^((?:[SFD]-r?(?:in)?o\s+)*[A-ZÀ-Ž][\wà-ž-]+\s+[A-ZÀ-Ž]),\s+(?=[A-ZÀ-Ž][a-zà-ž]{2})", r"\1. ", h).strip()   # «Robert E, Bailey»
HEADWORD33B = re.compile(r"^\W{0,4}(?!INTERNACIA|UNIVERSALA|TUTMONDA)(?:[A-ZĈĜĤĴŜŬÜ][A-ZĈĜĤĴŜŬÜ-]{2,}A(?:\s*\([A-Z. ]{2,8}\)|\s+D\.\s?R\.)?)(?:\s+kaj\s+[A-ZĈĜĤĴŜŬÜ]{4,}A)?\s+(?=[A-ZĈĜĤĴŜŬÜ(])")
# 33a's OWN PRINT under «--reading 33b» (the 81 headings missed, HEADINGS-MISSED-33A-2026-12-23.tsv): the OCR's «]» for J («FEDERACIO DE ISLANDA] ESPERANTISTO]»),
# debris of the margin before a name («st- FEDERACIO …», «brol, JAPANA …»), the advertisements in capitals of 1953–1964, two associations' names on neighbouring lines
A33 = SET == "c33a" and RD
BODY33A = r"(?:ASOCIO|LIGO|SOCIETO|FEDERACIO|INSTITUTO|UNUI[GĜ]O|KOMITATO|ORGANIZO|GRUPO)"
AD33A = re.compile(r"FORTAN?\b.*U\.|SIGNIFAS\s+FORT|INICIATAS|INDIVIDUA(?:JN)?\s+MEMBRO|[ĈC]IU\s+ESPERANTISTO|NEMULTEKOSTAN|PROPAGANDILON|ZAMENHOF-JARO|NOVKONSTRUATA|ATENDAS\s+VIN|CELEBRU|(?:FARU\s+)?KON?TRAKTON|TRAKTON\s+KUN"
                   r"|SPECIALIGITA\s+ORGANIZA|NONI\s+KAJ\s+MANI|^\W*LA\s+ORGANIZA[JĴ]O\W*$|GRANDAN\s+PERSONECON|AGADOJN|MEMBROJN")
def line33a(t):
    """A line of 33a as it should have been read; "" for an advertisement's."""
    if re.match(r"^\W*AL ESPERANTISTOJ BONAN\W*$", t): return ""
    t = re.sub(r"^(\W*NEDERLANDA ESPERANTO-ASOCIO)\W+LA(?:\s+EST(?:ONTO)?)?\W*$", r"\1", t)
    m_ = re.match(r"^\W*(?:ı\.\s*)?(?:ONTO\s+)?ESTAS\s+NIA\W+", t)
    if m_: return t[m_.end():]
    if AD33A.search(t) and sum(c.islower() for c in t) < sum(c.isupper() for c in t): return ""
    t = re.sub(r"(?<=[AO])\](?:J\b|(?=[\s,.]|$))", "J", t) if re.search(r"[A-ZĈĜĤĴŜŬ]{5}", t) else t
    t = re.sub(r"\bnSPERANTO", "ESPERANTO", t); t = re.sub(r"(ESPERANTISTA)\s+S-ro\s*\|?\s*$", r"\1", t)
    t = re.sub(rf"(?<=[A-ZĜ])(?: ?- | -)(?={BODY33A}\b|AMERIKO\b|LIGO\b)", "-", t)
    m = re.match(r"^\W*(?:[^\W_]{1,4}[-.,;:)]*\s+){1,3}(?=[A-ZÀ-ÞĈĜĤĴŜŬ]{4})", t)
    if m and (any(c.islower() or c.isdigit() for c in m[0]) or re.match(r"\W*LOS ", m[0])) and re.match(rf"[A-ZÀ-ÞĈĜĤĴŜŬ '’-]*\b(?:{BODY33A}|ESPERANTIST[AO]J?)\b", t[m.end():]): t = t[m.end():]
    return t
HEAD33 = re.compile(r"^(?:esperantistaj)?(?:landajasocioj?|fakajasocioj?|alig?intajaluea|nealig?intajaluea|specialajservoj|instancojdeuea)$")
import glob as _glob33
from unicodedata import normalize as _nfc33
# the card persons (stems frozen for the smelt: PROFILE-FROZEN-2026-12-14s.md, -2026-12-21s.md), as cupel 32's held triage reads them
CARD33 = {os.path.basename(os.path.dirname(p)) for f in ("2026-12-14s", "2026-12-21s")
          for p in _glob33.glob(os.path.join(ROOT, "published", "heterophony-resources", "geniza", "smelt", "*", f"PROFILE-FROZEN-{f}.md"))}
_P33 = {}
def _prof33(label):
    """A profile's text, for the initials' test (cached)."""
    if label not in _P33:
        p = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "profiles", label + ".md")
        _P33[label] = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    return _P33[label]
OFFICE33 = re.compile(r"(?i)^(?:vic)?(?:prez|sekr|sek\b|kas|redakt|komitat|ases|konsil|estrar)")
# a French department after the town (the third round, eb33 E25, E28: «Fontenay S/Bois, Seine», «Arras, Pas de Calais»)
DEPT33 = re.compile(r"(?i)\(?(?:Seine(?:[- ]et[- ](?:Oise|Marne))?|Seine[- ](?:Inf[ée]rieure|Maritime)|Pas[- ]de[- ]Calais|Nord|Rh[ôo]ne|Gironde|Is[èe]re|Loire"
                    r"|Haute[- ]\w+|Bouches[- ]du[- ]Rh[ôo]ne|Alpes[- ]Maritimes|A\.\s?M\.|Var|H[ée]rault|Somme|Oise|Aisne|Marne|Moselle|Bas[- ]Rhin|Haut[- ]Rhin"
                    r"|Calvados|Manche|Finist[èe]re|Morbihan|Loire[- ]Atlantique|Loire[- ]Inf[ée]rieure|Maine[- ]et[- ]Loire|Indre(?:[- ]et[- ]Loire)?|Charente(?:[- ]Maritime)?"
                    r"|Dordogne|C[ôo]te[- ]d'Or|Doubs|Savoie|Puy[- ]de[- ]D[ôo]me|Allier|Cher|Vend[ée]e|Sarthe|Orne|Eure(?:[- ]et[- ]Loir)?|Yonne|Aube"
                    r"|Vosges|Meuse|Ardennes|Meurthe[- ]et[- ]Moselle|Lot(?:[- ]et[- ]Garonne)?|Tarn(?:[- ]et[- ]Garonne)?|Gard|Aude|Ain|Dr[ôo]me|Ard[èe]che)\)?\.?")
def tail33(rest):
    """The holder's pieces less a tail that is no part of the address (the second round, E9, E15, E33): the next column's scrap
    of two letters or fewer, or an office's short form («Montevideo, Sek»), the next holder's office («Ipswich, Kasisto»), the start of
    the next sentence or person in small letters («Ni havas naciajn», «kaj s-ro O»), «al Svedujo»'s «al»."""
    rest = list(rest)
    while len(rest) > 1:
        x = rest[-1].strip(" .;:|")
        if (len(re.sub(r"[^A-Za-zÀ-ž]", "", x)) <= 2 or OFFICE33.match(x) or DEPT33.fullmatch(x)   # two letters, not three: «Ulm», «Ede» are towns or re.match(r"(?:kaj|al|ni|la)\b", x, re.I)
                or (len(x.split()) >= 3 and x[:1].islower())): rest.pop(); continue
        break
    return [re.sub(r"^al\s+", "", r) for r in rest]


def entries33(item, pages):
    """[(country, organisation, segs, text, offsets)] as entries() gives them, for cupel 33a's layout: an entry from its name in
    capitals to the next; a name in capitals that fills its line and goes on in capitals on the next is joined («INICIATA
    KOMITATO POR ESPERANTO EN LA» / «RUMANA POPOLA RESPUBLIKO. Postkesto 205»)."""
    pl = DX.page_lines(item)
    out, cur, last, name_only = [], None, None, False
    def close():
        if cur and cur[2]:
            if RD:   # the name's loose ends: «… (S», «… KOMITA-», «… ASOCIO, P.O. Box»
                cur[1] = re.sub(r"[\s.,]+P\.?\s?O\.?$|\s*\([A-Z]?\.?$", "", cur[1]); cur[1] = re.sub(r"KOMITA-$", "KOMITATO", re.sub(r"DISVAS-$", "DISVASTIGO DE ESPERANTO", re.sub(r"\bDE G$", "DE G.D.R.", cur[1]))).rstrip("- ")
                for a_, b_ in NAMEFIX33B: cur[1] = re.sub(a_, b_, cur[1])
                if cur[1].count("(") > cur[1].count(")"): cur[1] += ")"
            out.append(cur)
    for p in pages:
        if last is not None and p != last + 1: close(); cur = None
        last = p
        for n, raw in pl.get(p, []):
            s = OJ.clean(raw)
            if RD: s = _nfc33("NFC", s)
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", s).strip()
            if not s or OJ.junk(s): continue
            # THE SECOND ROUND (the blind 40 2026-12-21ea33, 72%; the editor 20:5x): the plural «Vic-Prezidantoj:»
            # is the vice-presidents' mark (E3, E10: its names had gone to the president before it)
            s = re.sub(r"\bV[il][ce]-?\s?[Pp]rez(?:identoj|idantoj|idantinoj)\s*[:;]", "Vicprezidanto:", s)
            if HEAD33.match(_fold33(s)) or re.fullmatch(r"\W*\d+\W*", s): continue
            hyph = cont = False
            if A33:
                s = line33a(s)
                if not s: continue
            if RD:
                s = re.sub(r"(NEDERLANDA\s+ESPERANTO-ASOCIO)\s*\W*LA\b(?:\s+ESTONTO\s+ESTAS\s+NIA\W*(?:L\.?E\.?E\.?N\.?)?\W*)?", r"\1, ", s)
                s = re.sub(r"^\W*(?:LA\s+)?ESTONTO\s+ESTAS\s+NIA\W*(?:L\.?E\.?E\.?N\.?\W*)?", "", s)
                s = re.sub(r"^\W*[IJ1]\s+(?=[A-ZĈĜĤĴŜŬ]{4})", "", s); s = re.sub(r"^\W*ALI[GĜ]INTAJ\s+FAKAJ\s+ASOCIOJ\s+(?=[A-Z]{4})", "", s)
                if len(re.findall(rf"[{_C33}]", s)) >= 14: s = TAIL33B.sub("", SCRAP33B.sub("", s))
                if SKIP33B.search(s) or re.fullmatch(r"(?:kunlaborantaj|aligintaj)?fakaj(?:asocioj|organizajoj)\w?|neneutralaj?(?:organizoj|asocio)\w*", _fold33(s)): continue
                if NOT33B.search(s) and len(re.sub(r"[^a-zà-ž]", "", s)) <= 4 or _fold33(s) == "landajinformajfakoj": close(); cur = None; name_only = False; continue
                if cur is not None and name_only and (mc := NAMECONT33B.match(s)) and not (A33 and re.search(rf"\b{BODY33A}\W*$", cur[1]) and re.search(rf"[A-Z]A\s.*\b(?:ESPERANTO-)?{BODY33A}\b|^ESPERANTO-ASOCIO", mc["n"])):
                    a_, b_ = cur[1].rstrip(" |"), mc["n"].strip(" .,")
                    cur[1] = (a_ + b_ if re.search(r"(?:ESPERANTO|KINO|KINA|ARKITEKTOJ)-$", a_) else a_[:-1] + b_ if a_.endswith("-") else a_ + " " + b_).replace("UNUIĜ O", "UNUIĜO")[:140]
                    cont = True; name_only = b_.endswith("-") or not s[mc.end():].strip(" .,|")
                hyph = not cont and bool(re.search(r"-\s*[|\]]?\s*$", s))
            if SET == "c33b" and not cont and item[13:17] >= "1969" and not (item[13:17] == "1969" and p >= 71):
                mh = HEADWORD33B.match(s)
                if mh and len(re.sub(r"[^A-ZÀ-ÞĈĜĤĴŜŬ]", "", s[mh.end():].split(",")[0])) >= 8: s = s[mh.end():]
            m = (OPEN33B if RD else OPEN33).match(re.sub(r"-\s*[|\]]?\s*$", "", s) if hyph else s) if not cont else None
            nm = m.group("name").strip(" .,") if m else ""
            ok = m and len(re.sub(r"[^A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ]", "", nm)) >= 8 and (" " in nm or "-" in nm) and not HEAD33.match(_fold33(nm))
            # the name's second line: the line before was the name alone, and this one opens in capitals («INTERNACIA FEDERACIO
            # ESPERANTISTA» / «FERVOJISTA (fondita en 1948)», 1958 PDF 70), a word of four capitals or more
            # (the third round, 2026-12-21eb33 E2: «INTERNACIA LIGO DE» / «aj ESPERANTISTAJ INSTRUISTOJ»: margin debris of two small
            # letters before the second line)
            c2 = re.match(r"^(?:\W|\b[a-zà-ž]{1,2}\b){0,4}\s*((?:[A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ][A-ZÀ-ÞĈĜĤĴŜŬŠŽČŘ'’.-]{3,}\s*)+)(?![a-zà-ž])", s)
            # (the second round, E13: «» INTERNACIA SCIENCA ASOCIO» / «ESPERANTISTA (ISAE)»: the line before held the name alone,
            # though margin debris stood before it)
            if cont: ok = False
            elif c2 and cur is not None and len(cur[2]) == 1 and name_only and not re.search(r"[,.;]\s*$", cur[2][0][2]):
                cur[1] = (cur[1] + " " + c2.group(1).strip(" .,")).strip()[:100]; ok = False; name_only = False
            elif ok:
                close(); cur = ["", nm[:100], [], "", []]
                name_only = not s[m.end("name"):].strip(" .,|]-" if RD else " .,")
                if hyph and name_only: cur[1] = nm + "-"
                if RD and re.fullmatch(r"\W*en\W*", s[m.end("name"):]): cur[1] = nm + " EN"; name_only = True
            else: name_only = False
            if cur is None: continue
            t = cur[3]
            # a word broken at the line's end is mended; before a capital the hyphen is the name's own («Wilrijk-» / «Antwerpen»,
            # the third round, eb33 E30)
            if t.endswith("-") and re.match(r"[a-zà-ž]", s) and not re.search(r"\b(?:Vic|Hon|Gen|Ĝen)-$", t): t = t[:-1]
            elif t.endswith("-") and re.match(r"[A-ZÀ-Ž]", s): pass
            elif t: t += " "
            cur[4].append((len(t), p, n)); cur[3] = t + s; cur[2].append((p, n, s))
    close()
    return out


def country_of(s):
    """A country's heading line, or ""."""
    if len(s) > 70 or "—" in s or ":" in s or re.search(r"\d", s): return ""
    m = COUNTRY.findall(s)
    return m[-1].title() if m else ""


def entries(item, pages):
    """[(country, organisation, [(pdf, line, raw)], text, offsets)] for the board pages: the run-on paragraphs joined, a
    word broken at a line's end mended («SE-»/«TALA»), each character's line known by offsets [(start, pdf, line)]."""
    pl = DX.page_lines(item)
    out, cur, country, prev = [], None, "", ""
    def close():
        if cur and (cur[1] or re.search(r"[A-ZÀ-Ž]{3}", cur[3])): out.append(cur)   # a nameless entry kept, its officers held
    last = None
    for p in pages:
        # a page not next to the last read starts afresh: an entry does not run across a page that is not a board page
        if last is not None and p != last + 1:
            close(); cur, prev = None, ""
        last = p
        for n, raw in pl.get(p, []):
            s = OJ.clean(raw)
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", s).strip()   # a column's bar («Ĝen. | Sekr.», E3)
            if not s or OJ.junk(s): continue
            c = country_of(s)
            if c:
                close(); cur, country = None, c; prev = ""; continue
            m = OPEN.match(s)
            # a name over two lines whose second opens in lower case («PoSto kaj Telegrafo Internacia Ligo de Esperantistaj PoS$t-»
            # / «kaj Telegraf-oficistoj … — Fondo:», E19, E39): the line before and this one's part before the field
            if not m and prev and strict_name(prev):
                m2 = re.match(r"^(?P<name>\W{0,3}[a-zà-ž(][^—]{0,120}?)\s*[.,)]?\s*[—–-]+\s*" + FIELDS + r"\s*\.?\s*[:;.,]", s)
                if m2 and not strict_name((prev[:-1] if prev.endswith("-") else prev + " ") + m2.group("name").strip()): m2 = None
                if m2:
                    close()
                    if cur and cur[2] and cur[2][-1][2] == prev: cur[2].pop()
                    jn = prev[:-1] + m2.group("name").lstrip() if prev.endswith("-") else prev + " " + m2.group("name").strip()
                    cur = [country, org_name(jn), [], "", []]
                    cur[4].append((0, p, n)); cur[3] = s; cur[2].append((p, n, s)); prev = s; continue
            # a line inside an entry that only looks like an opening («Stato: 52 grupoj. — Esfraro:», «Gazefo: … — Esfraro:»,
            # «Nürnberg. — Organizo:»): no body named before the field, so the entry in hand goes on
            # the weaker fields («— Celo:», «— Kot.:», «— Gazeto:» …) open an entry only after a name that passes the strict test
            if m and not re.search(r"F\s?[oa0]\s?n\s?d[oa0]|Organizo|[E£]s[tf]raro", s[m.end("name"):m.end()]) and (
                    not strict_name(m.group("name")) or (cur is not None and not re.search(r"A\s?d\s?r(?:\s?e\s?s\s?o)?\.?\s*[:;]|Oni\s+sin\s+turnu", cur[3]))):
                m = None   # the weaker fields open an entry only once the entry in hand has given its address (E7, E16, E30)
            # the name's first half on the line before, left unfinished («Internacia Ligo de Esperantistaj PoS$t- kaj» /
            # «Telegrai-oficistaro (ILEPTO). — Fondo:», 1930 PDF 26, the blind 40's E19 and E39)
            jn2 = None
            if m and not org_name(m.group("name")) and prev and (re.search(r"(?:\bkaj|\bde|\bla|-)\s*$", prev) or strict_name(prev)):
                jn2 = (prev[:-1] if prev.endswith("-") else prev + " ") + m.group("name").strip()
                if not strict_name(jn2): jn2 = None   # never a fragment of the entry («… 1 Rondo: “Katolika Rondo de» / «Paris”. — Esfraro:», E6)
            if m and jn2 is None and cur is not None and not org_name(m.group("name")) and not re.match(r"^\W{0,3}\(", m.group("name")):
                m = None
                if not FONDO_FIRST.match(s): pass
            # a line opening with a field takes the line before as the name only where that line is a body's name (never the
            # entry's list of services, «Eldonejo, propagandiloj, gazeto, …» / «Estraro: Prez. …», 1920, the third blind 40, E16)
            if m or (FONDO_FIRST.match(s) and prev and not cur_has_fields(cur) and strict_name(prev)):
                close()
                name = jn2 if jn2 else m.group("name") if m else prev
                # the name broken over two lines («Mondjunularo Katolika» / «(MOKA). — Fondo:»)
                if m and (re.match(r"^\W{0,3}\(", name) or len(re.sub(r"[^A-Za-zÀ-ž]", "", name)) < 5) and prev: name = prev + " " + name
                if (not m or jn2) and cur and cur[2] and cur[2][-1][2] == prev: cur[2].pop()   # the name's line was taken into the last entry
                cur = [country, org_name(name), [], "", []]
            if cur is not None:
                t = cur[3]
                if t.endswith("-") and re.match(r"[a-zà-žA-ZÀ-Ž]", s) and not re.search(r"\b(?:Vic|Hon|Gen|Ĝen)-$", t):
                    t = t[:-1]
                elif t: t += " "
                cur[4].append((len(t), p, n)); cur[3] = t + s; cur[2].append((p, n, s))
            prev = s
    close()
    return out


def cur_has_fields(cur):
    return bool(cur and re.search(r"—\s*\w+\s*:", cur[3]))


BODYW = re.compile(r"(?i)\b(?:societ\w*|asocio|ligo|unuiĝo|unio|instituto|klubo|grupo|federacio|komitato|rondo|centro|"
                   r"esperantistaro|junularo|akademio|oficejo|sekcio|kolo|amikaro|union|verein|club|society|associa\w*|"
                   r"federa\w*|liga|bund|esperant\w*)\b")


def strict_name(s):
    """A body's name as a heading prints it: a capital first, a body's word, at most ten words, no verb of the entry's
    prose («Konsistas el grupoj …», «… kie ne ekzistas grupo»), no figure."""
    w = re.sub(r"[„“”\"»«]", "", s).split()
    # a periodical's title broken over two lines («„Aŭstria» / «Esperantisto“. — Servoj:», the second blind 40, E22, E23,
    # E34): one word, or a quotation closed that was never opened, is no body's name
    if len(w) < 2 or (re.search(r"[“”\"»]", s) and not re.search(r"[„«]", s) and s.count("“") + s.count("\"") < 2): return False
    # a list of the entry's services or members is no name («Eldonejo, propagandiloj, gazeto, …», «Individuaj membroj kaj landaj
    # grupoj federacie unuigitaj …», the third blind 40, E16, E30): two commas or more, a participle, an adverb
    if s.count(",") >= 2 or any(re.fullmatch(r"[a-zà-ž]+(?:[aio]taj?|[aio]ntaj?|[a-zà-ž]{3,}e)", x) for x in w): return False
    return (bool(w) and len(w) <= 10 and w[0][:1].isupper() and bool(BODYW.search(s)) and not re.search(r"\d", s)
            and not any(re.fullmatch(r"[a-zà-ž]+(?:as|is|os|us)", x) for x in w) and bool(org_name(s)))


def org_name(s, body=None):
    """The organisation's name, or "" where the opening is a field of the entry («Fondo: 1g10», «Gazefo: La Fervojisto…»)
    or names no body (the blind look of the first dry run, 2026-12-16); BODY: the body-word test (BODYW unless given)."""
    if re.match(r"(?i)\W*(?:f\s?[oa0]\s?ndo|gaze|organ|stato|sfato|kot|servoj|celo|adr|warszawa)", s) or not (body or BODYW).search(s): return ""
    g = re.sub(r"[„“”\"»«]", "", s).strip(" .,;:—–-|")
    g = re.sub(r"\s+", " ", g)
    g = re.sub(r"\s*\([^)]{25,}(?:\)|$).*$", "", g).strip(" .,;")
    g = re.split(r"\.?\s+[—–-]*\s*[A-ZÀ-Ž][a-zà-žı]{2,7}\s*:\s*", g)[0].strip(" .,;—–-")   # «(Societo de publika utileco, laü registara dekreto …)»
    return g[:100]


def where(offsets, k):
    """The (pdf, line) of character K of an entry's text."""
    best = offsets[0]
    for o in offsets:
        if o[0] <= k: best = o
        else: break
    return best[1], best[2]


def board(text):
    """[(role, holder text, start offset)] from the entry's board."""
    if RD: text = marks33b(text)
    m = ESTRARO.search(text)
    a = m.end() if m else None
    if A33 and m and (m0 := re.search(r"(?:(?<=\s)|^)(?:Ĉef)?[Rr]edaktoro\s*:", text[:m.start()])): a = m0.start()   # «La organo … Redaktoro: S-ro Oskar Svantesson» before «Estraro:»
    if a is None:
        # with no «Estraro:», the board opens at the first officer's own mark (never at «Fondo:», «Organizo:», a mark of
        # the generic kind)
        mk = next((m for m in MARK.finditer(text) if not m.group("gen")), None)
        if not mk: return []
        a = mk.start()
    e = FIELD_END.search(text, a) if not RD else None
    b = e.start() if e else len(text)
    seg = text[a:b]
    # a field of the entry's own read as a mark ends the board («Adreso:», «Kotizoj:», «Gazeto:», «Membroj:»)
    fe = next((m for m in MARK.finditer(seg) if m.group("gen") and re.match(r"(?i)(?:Adr|Kot|Gaz|Organ|Membroj|Anoj|Stato|Sfato|Servoj|Celo|Cel/o|Sidejo|Oficejo|Fondo|Voĉdon)", m.group("gen"))), None)
    if fe and not RD: seg = seg[:fe.start()]
    ms = list(MARK.finditer(seg))
    out = []
    for i, mk in enumerate(ms):
        role = role_of(mk)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(seg)
        body = seg[mk.end():end]
        # the holder ends at a sentence of the entry's own («Pastro A. J. ASHLEY. Komitato el 27 membroj»)
        body = re.split(r"\.\s+(?=[A-ZÀ-Ž][a-zà-ž]{2,}\s+[a-zà-ž])", body)[0]
        if RD:
            body = re.sub(r"[.,]?\s+(?:Flandra|Valona|Resp\.?)\s*$", "", CUT33B.split(body)[0])
            fl = re.search(r"\b(Flandra|Valona|Resp)\.?\s*$", seg[:mk.start()])   # «Flandra Sekretario: Gregoire Maertens»
            if fl: role = {"Resp": "respondeca"}.get(fl[1], fl[1].lower()) + " " + role
            if re.search(r"vicprezidanto|komitatano|estrarano|reprezentanto|asesoro|konsilanto", role): body = re.sub(r"(,[^;]{3,}?),?\s+kaj\s+(?=(?:[SFDsfd]-r?(?:in)?o\s+)?[A-ZÀ-Ž][\w'’.]*,?\s+(?:[A-ZÀ-Ž]\.\s?)*[A-ZÀ-Ž][\w'’-]{2,},)", r"\1; ", body)
            if re.search(r"komitatano|estrarano|reprezentanto|asesoro|konsilanto|vicprezidanto", role): body = re.sub(r"\.\s+(?=(?:S-ro|S-ino|F-ino|D-ro|D-rino|Prof)\b)", "; ", body)
        body = re.sub(r"\b([A-ZÀ-Ž]),\s*(?=[A-ZÀ-ŽĈĜĤĴŜŬ]{3}|[A-ZÀ-Ž]\.)", r"\1. ", body)   # «M, LARROCHE» (Ezri's rule); «D, H. DAVIS» (E20)
        body = re.sub(r"\s+(?:Naciaj|Nacia|Internaciaj|Fakaj|Gazetoj|Konsuloj|Lokaj)\b.*$", "", body)   # the next heading (E18)
        body = re.sub(r"(?<=[,;:\s])\d+\s*(?=[A-ZÀ-Ž]\.)", "", body)   # «1G. TEJCHFELD» (E31)
        for part in re.split(r";", body):
            st = body.find(part) + mk.end() + a
            part = part.strip(" .,|")
            if not part: continue
            # several holders («K. KIRKOV, KR. MLAĜOV, ST. OROZOV», «… kaj G. L. RIDGE»): every chunk a name, none an address
            ch = [c.strip(" .'") for c in re.split(r",|\s+kaj\s+", part) if c.strip(" .'")]
            nm = [c for c in ch if NAMELIKE(c) and re.search(r"[A-ZÀ-Ž]{3}|\b[A-ZÀ-Ž]\.", c)]
            if len(ch) > 1 and (role.endswith(("komitatano", "patrono", "revizoro", "asesoro", "kontrolisto")) or len(nm) >= 2):
                hold = []
                for c in ch:
                    if c in nm or not hold: hold.append([c])
                    else: hold[-1].append(c)   # an address after its holder («NORMAN BOOTH, Netherton Huddersfield»)
                single = role in ("prezidanto", "sekretario", "kasisto", "ĝenerala sekretario", "patrono") and sum("(" in "".join(hc) for hc in hold) >= 2
                for j, hc in enumerate(hold): out.append((role if not (single and j) else "?listo sen ofico", ", ".join(hc), st + max(0, part.find(hc[0]))))
            else:
                out.append((role, part, st))
    if RD:
        help_ = lambda r_, h_: "helpanto de la " + r_ if re.match(r"helpanto\s", h_) else "helpsekretario" if re.match(r"(?:Vakas\W+)?Help-?[Ss]ekr", h_) else "dua " + r_ if re.match(r"Dua\s+sek", h_) else r_
        out = [(help_(r_, h_), holder33b(h_), s_) for r_, h_, s_ in out if holder33b(h_)]
    return out


def read(y, pages):
    item = BVOLS[y][0]
    res = []
    for country, org, segs, text, offs in entries(item, pages):
        if not segs: continue   # an entry whose only line was its successor's name, taken back
        bd = board(text)
        res.append((country, org, segs, text, offs, bd))
    return res


# ------------------------------------------------------------------------- B: the field-anchored segmenter (tools/runon_lists.py)
# (Miles, 2026-12-16; the editor 21:5x). The entry's fields: «— Fondo:» and «— Estraro:»
# the anchors (one of each an entry, in that order); «— Adreso:» (or «Korespondaĵoj al:», «Oni sin turnu al») the terminal;
# «— Organizo:», «— Kot.:», «— Gazeto:», «— Servoj:», «— Stato:», «— Celo:» the body. A list's own sections are headings:
# the countries, «Nacia Societo», «Fakaj Societoj», the topics («Katolikismo», «Blinduloj» …), and «Gazeto:», «UEA:», whose
# periodical and delegates are no board («Red. kaj Adr.:» is no address field, so they open no entry).
_spec = importlib.util.spec_from_file_location("rl", os.path.join(ROOT, "tools", "runon_lists.py"))
RL = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(RL)
_BD = r"(?:(?<=[\s.;,|—–-])|^)"
# «—Refondo: 1921 en Praha» (I.A.E.F., 1926); «fondo: 1919» (1928 PDF 143); «— Fon-» / «do: 1898» (1927 PDF 158)
B_FONDO = re.compile(_BD + r"(?:(?:Re-?\s?f|[Ff])\s?[oa0]\s?[nz]\s?d[oa0]\s*[.,]?\s*[:;.]|F[oa0]n-\s*$)")
# the body's word, compounds too («Mondjunularo Katolika (MOKA)», «Mondpacligo Kruco Blanka», «Germana Katoliko (Landligo de
# J. K.U.E.)»): the boards under B only
B_BODYW = re.compile(BODYW.pattern + r"|\b\w+(?:ligo|junularo|unuiĝo|asocio|societo|federacio|klubo|rondo)\b|\bkatolik\w*")
B_EST = re.compile(_BD + r"[E£]\s?s\s?[tf]\s?r\s?a\s?r\s?o\s*[.,]?\s*[:;]")
B_BODY = re.compile(_BD + r"(?:Or-?\s?ganizo\s*[.:;]|(?:Ce\s?/?\s?[l/]oj?|K[o0][tf](?:izoj?)?|Gaze[tf]oj?|Organo|Servoj|S[tf]a[tf]o)\s*\.?\s*[:;])")
B_ADR = re.compile(r"(?:(?<=[\s.;,|—–-])(?<!kaj )|^)(?:A\s?d\s?r(?:\s?e\s?s\s?o)?\s*\.?\s*[:;]|Adr,\s+(?=\d)|Korespond\w*\s+al\s*:|Oni\s+sin\s+turnu\s+al)")
B_HEADS = re.compile(r"(?:UEA|Gazet[oe]j?(?:\s+Esperantistaj\b.*)?|Naciaj?\s+So[a-z]{4,6}j?|Fakaj?\s+[Ss]ocietoj?|"
                     r"Faka\s+Organizado\s+Internacia|Laŭlanda\s+Organizo|Naciaj\s+konsuloj|Internaciaj?\s+Societoj?|Instituto|Fervojo|Juro|"
                     r"Scienco|Blinduloj|Junularo|Kuracistoj|Muziko|Profesiaj|[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+ismo)\s*[.:]?")


def _bheading(core):
    return bool(country_of(core)) or bool(B_HEADS.fullmatch(core))


_SMALL = r"(?:[\W\d_]*\b(?!(?:La|Le|El|Il|De|Al|Di)\b)\w{1,2}\b)?[\W\d_]*"


def _bcut(head):
    # the field's dash ends the name («Eklezia Esperantista Ligo. — [ondo:-1918», «Danziga Esperanto-Asocio. — Fondo 1907»);
    # a section's heading on the name's own line, and margin debris, before it («NN Nacia Societo. qi Bulgara …», «„7, Franclanda …»)
    h = re.split(r"\s*[—–]", head, maxsplit=1)[0]
    m = re.match(_SMALL + r"(?:" + B_HEADS.pattern + r")\s*[.:]" + _SMALL, h)
    if m and m.end() < len(h): h = h[m.end():]
    h = re.sub(r"^[\W\d_]+", "", h)
    h = re.sub(r"^[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+aj\s*:\s*(?:[\W\d_]*\b\w{1,3}\b)?[\W\d_]*", "", h)   # a topic under «Fakaj societoj.» («Literaturaj: Esperantista Literatura Asocio», 1920, 1922)
    return re.sub(r"\s+", " ", h).strip(" .,;:")[:160]


B_CFG = RL.Cfg(fields=[("F", B_FONDO, "anchor"), ("EST", B_EST, "anchor"), ("BODY", B_BODY, "body"), ("ADR", B_ADR, "terminal")],
               order=["F", "EST"], heading=_bheading, tail=re.compile(r"^(?:Konsistas|Delegitoj|Individuaj|Postulu)\b"), cut=_bcut,
               noise=OJ.junk, clean=lambda s: OJ.clean(s), bad_title=lambda t: not B_BODYW.search(t), reach=3,
               short_ok=lambda c: bool(B_BODYW.search(c)) and bool(re.match(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+\s+[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+\W*$", c)))
# the sections that hold no boards: a country's periodical («Gazeto:») and its delegates («UEA:»); an entry there with no
# «Fondo:» and no «Estraro:» is a periodical's («Red. … Adr.:»), not an organisation's (the international bodies can follow
# with no heading of their own, 1925 PDF 141)
B_SKIP = re.compile(r"\W{0,3}(?:Gazet[oe]j?|UEA)\W*")
B_FLAGS = []


def entries_b(item, pages):
    """The same shape as entries(), from the field-anchored segmenter: [country, organisation, segs, text, offsets]; the
    country is the last country heading before the entry's first line. An entry under «Gazeto:» or «UEA:» is left out, and
    so is the end of an entry from a page before the first board page («Adreso: …» before any name)."""
    pl = DX.page_lines(item)
    heads, lastp = [], None
    for p in pages:
        if lastp is None or p != lastp + 1: heads += [((p, -1), "C", ""), ((p, -1), "S", False)]   # a page gap: the country and the section unknown
        lastp = p
        for n, raw in pl.get(p, []):
            s = OJ.clean(raw).strip()
            if not s or OJ.junk(s): continue
            c = country_of(s)
            if c: heads.append(((p, n), "C", c))
            elif RL.is_heading(s, B_CFG): heads.append(((p, n), "S", bool(B_SKIP.fullmatch(s))))
    out = []
    for title, segs, text, offs, flags in RL.segment(pl, pages, B_CFG):
        k = (segs[0][0], segs[0][1])
        country = next((v for at, t, v in reversed(heads) if at <= k and t == "C"), "")
        last = next(((t, v) for at, t, v in reversed(heads) if at <= k), None)
        if last and last[0] == "S" and last[1] and not any(r == "anchor" for _p, _n, r in RL.marks(text, B_CFG)): flags.add("under Gazeto/UEA: left out")
        elif B_ADR.match(text) and not title: flags.add("an entry's end before the first board page: left out")
        else: out.append([country, org_name(title, B_BODYW), segs, text, offs])
        B_FLAGS.append((item, segs[0][0], segs[0][1], title, sorted(flags)))
    return out


UNCERTAIN = []   # (year, first line) of a table's row the legilo paired with «necerta»



_S2 = None
def second33(*a, **k):
    """tools/uea33_second_sign.py, loaded on the first call (cupel 33a only)."""
    global _S2
    if _S2 is None:
        s_ = importlib.util.spec_from_file_location("uea33_second_sign", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uea33_second_sign.py"))
        _S2 = importlib.util.module_from_spec(s_); s_.loader.exec_module(_S2)
    return _S2.second(*a, **k)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years"); ap.add_argument("--show", nargs=2, type=int, metavar=("YEAR", "PDF"))
    ap.add_argument("--rulings", help="estraroj-held-rulings-TAG.tsv (grupoj_held_triage_2026_12_15.py --stem estraroj): a «sama» lands as a line")
    ap.add_argument("--dump", help="a dry run's rows and the organisations with no board, to this file (outside the dowse folder), for a look")
    ap.add_argument("--pairs", nargs="+", help="the legiloj's pairings of the tables of 1932 on (dowse/uea-jarlibro-1920-1946/TABELOJ-2026-12-16/RETURN-1..3.md): their boards are read too")
    ap.add_argument("--segmenter", choices=("own", "fields"), default="fields", help="«fields» (the default since 2026-12-16 22:5x: the blind comparison ee, 40 to 0): B, tools/runon_lists.py, the field-anchored segmenter, with the pages LIST-KINDS left out; «own»: the tool's own opening rule (runs e1–e18)")
    a = ap.parse_args()
    global entries
    if a.segmenter == "fields": entries = entries_b
    if LATE:
        entries = entries33
        # NO TRIAGE RULINGS FOR 33a (the editor 2026-12-21 17:53, runbook D4c: the surname-alone holds stay held), and no tables
        if a.rulings or a.pairs: sys.exit("--rulings and --pairs are cupel 32's only")
    bp = board_pages(fill=a.segmenter == "fields")
    if a.show:
        y, pg = a.show
        for country, org, segs, text, offs, bd in read(y, bp.get(y, [])):
            if not any(p == pg for p, _n, _s in segs): continue
            print(f"{y} PDF {segs[0][0]} l. {segs[0][1]} · {country or '?'} · «{org}» · {text[:300]}")
            for role, h, st in bd:
                name, rest = DX.split_name(re.sub(r"[{}·]", "", h))
                print(f"     {role}: «{name}» · {' | '.join(rest)}")
            if not bd: print("     (no board read)")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR PDF)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(bp)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-estraroj.md"), ("tsv", f"estraroj-{a.tag}.tsv"), ("rev", f"ESTRAROJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [BVOLS[y][0] for y in years if y in BVOLS])
    rows, lines, noboard, cnt = [], [], [], collections.Counter()
    ruled = {}
    pairs = RL.read_pairs(a.pairs) if a.pairs else {}
    if pairs: cnt["rows paired by the legiloj (tables, 1932 on)"] = sum(len(v) for v in pairs.values())
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    for y in years:
        if y not in BVOLS: continue
        if y in TABLE_YEARS and y not in pairs:
            cnt["pages not read (the boards as a table, 1932 on)"] += len(bp.get(y, [])); continue
        item, _pa, _pb, date, proof = BVOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        src = read(y, bp.get(y, [])) if y not in TABLE_YEARS else [
            ("", org_name(nm, B_BODYW) or nm, sg, tx, of, board(tx)) for nm, sg, tx, of, unc in RL.pair_entries(DX.page_lines(item), pairs[y], OJ.clean)
            if not (unc and UNCERTAIN.append((y, sg[0][1])))]
        for country, org, segs, text, offs, bd in src:
            cnt["organisations"] += 1
            if not bd: noboard.append((y, segs[0][0], segs[0][1], country, org)); cnt["organisations with no board read"] += 1; continue
            for role, h, st in bd:
                p, n = where(offs, st)
                bt = re.search(r"\s*\(([A-ZÀ-Ž][\wÀ-ž -]{2,30})\)\s*$", h)   # «YRIO OJANDER (Helsinki)»
                f0 = h.split(",")[0]
                if re.fullmatch(r"\s*(?:[A-ZÀ-Ž]{2,}\s+)+[A-ZÀ-Ž][A-Za-zÀ-ž]*[a-zà-ž][A-Za-zÀ-ž]*\s*", f0):   # «CHARLES RODEN BuxTon» (E10)
                    h = re.sub(r"(\S+)\s*$", lambda m: m.group(1).upper(), f0) + h[len(f0):]
                if bt: h = h[:bt.start()] + ", " + bt.group(1)
                name, rest = DX.split_name(re.sub(r"[{}·]", "", h))
                if A33 and re.match(r"(?:S-ro\s+)?D\.\s+" + re.escape(name), h): name = "D. " + name
                name = OJ.ETITLE.sub("", name.strip(" »«\"“")).strip()
                name = re.sub(r"^(?i:kapitan(?:ino|o)|generalo|kolonelo|majoro|leŭtenanto|profesoro|direktoro|inĝeniero|sroj\.?|sinjoroj)\s+", "", name)   # «Sroj HENRI …» (the fourth blind 40, E35)
                # an occupation in small letters before the name («doganoficisto HANs KLINGER», «provincialo FRANCISKO MESTAN»:
                # 43 names of e22 opening in small letters; DO5): to the rest, where the occupation's line takes it
                om = re.match(r"^((?:[a-zĉĝĥĵŝŭ]{4,}\s+){1,2})(?=[A-ZÀ-ŽĈĜĤĴŜŬ]{2})", name)
                if om and OJ.occupation(om.group(1).strip()): rest = [om.group(1).strip()] + rest; name = name[om.end():]
                name = re.sub(r"(?<!\S)[^\w\s]+(?!\S)", " ", name)
                name = re.sub(r"\s+", " ", name).strip(" .,;")
                if A33: name = re.sub(r"^same\.\s+(?:S-ro\s+)?|^Ind\.\s+|(?:\.\s+Hon)(?:\.?\s+[GĜ]en)?\.?$", "", re.sub(r"^(D-r(?:in)?o)(?=[A-Z]\.)", r"\1 ", name))
                rest = [r for r in rest if r.strip(" .")]
                if A33: rest = rest33a(rest)
                if LATE: rest = tail33(rest)
                cnt["officers"] += 1
                OCCW = r"(?i)profesor|instruist|direktor|kuracist|advokat|inĝenier|komercist|oficist|pastr|univ\."
                rt = rest33b(rest) if RD else rest
                if A33 and rt: rt = rt[:-1] + [re.sub(r"^\(\d+ ?\w?\)\s*|(?<=[a-z])\s+\d{1,2}$", "", rt[-1].strip())]
                town = town_from([r for r in rt if not re.search(OCCW, r)]) if rt else ""
                if A33: town = at33a(town)
                if RD and (NOTOWN33B.match(town) or A33 and NOTOWN33A.match(town)): town = ""   # «Univ. profesoro» no town (E23)
                # (cupel 33a, the third round, eb33 E9: «St. Ingbert» had lost its «St.»): a saint's prefix the address prints before the town
                if LATE and town:
                    for r_ in rest:
                        mst = re.search(r"\b(?:St|Ste|Sankt|Saint|Sainte|San|Santa|Santo|São|Sao)\.?\s*-?\s*" + re.escape(town) + r"\b", r_)
                        if mst: town = re.sub(r"\s+", " ", mst.group(0)); break
                # (Ezri's reading of e33c, 2026-12-21: a person's name in the town field proves nothing; John A. Gill's «Marie
                # Butts», M. C. Butler's «Crowley»): where the holder's pieces are the next holders of a list of names («M. C. Gillett |
                # F. W. Hipsley | Jean Inebnit | Marie Butts»), a piece of initials and a surname among them, there is no address and no town
                if LATE and town and any(re.fullmatch(r"\s*(?:[A-ZÀ-Ž][a-zà-ž]+\s+)?(?:[A-ZÀ-Ž]\.\s*){1,3}[A-ZÀ-Ž][a-zà-ž]{2,}\s*", r_) for r_ in rest): town = ""
                if not re.search(r"[A-Za-zÀ-ž]{3}", org): label, verdict, how, cands = "", "held: organizo sen nomo", "", ""
                elif (y, segs[0][1]) in UNCERTAIN: label, verdict, how, cands = "", "held: la paro de la tabelo necerta", "", ""
                elif role.startswith("!"): label, verdict, how, cands = "", "ne persono (ne ofico)", "", ""   # «Ejo: …» (DO5)
                elif "?" in role: label, verdict, how, cands = "", "held: la ofico nekonata", "", ""   # «honora ?Brita» too (E36)
                elif re.fullmatch(r"\(?\s*Vak\w*\s*\)?", h.strip(" .")): label, verdict, how, cands = "", "ne persono (vakas)", "", ""
                elif not (GX.looks_like_person(name, h, rest) or RD and person33b(name)): label, verdict, how, cands = "", "ne persono", "", ""
                elif " kaj " in name or len(name.split()) > 6: label, verdict, how, cands = "", "held: la nomo ne legebla", "", ""
                elif A33 and (y, p, n) in DROP33A: label, verdict, how, cands = "", "held: presita sub alia asocio", "", ""
                else:
                    label, verdict, how, cands = OJ.join(hits, item, p, name, town)
                # (the second round, E29: «E. Hurtado Alvarez» joined to ALVAREZ) initials and two surnames, joined on the second
                # alone: an Iberian name's first surname is the main one, so the join is held
                if LATE and label:
                    m2 = re.fullmatch(r"(?:[A-ZÀ-Ž]\.\s*)+([A-ZÀ-Ž][a-zà-ž]+)\s+([A-ZÀ-Ž][a-zà-ž]+)", name)
                    if m2 and _fold33(label) == _fold33(m2.group(2)) and not (A33 and how == "la persona nomo " + m2.group(1)): label, verdict, how = "", "held: du familiaj nomoj", ""
                # (Ezri's reading of e33c: card persons are never joined by tool, runbook D4c; «J. Guillaume» is not Charles-Édouard,
                # dead in 1938; «G. Chavet» to the hand list too; Privat and Stamatiadis stand, forename and town supporting them): a card
                # person's join stands only where the printed name gives a full forename; else it goes to a hand reading
                if LATE and label and label in CARD33 and not any(
                        len(w) >= 3 and w.isalpha() and not w.endswith(".") for w in name.split()[:-1]):
                    label, verdict, how = "", "held: karta persono, por mana legado", ""
                # (Ezri's acceptance of e33d: the identification is to name every initial that agrees; «John A. Gill» was
                # identified «laŭ la inicialoj A.», though J. and A. both agree): where the profile prints the printed name's initials in
                # full before the surname («J. A. Gill»), the identification names them all
                if LATE and label and how.startswith("la inicialoj "):
                    gw = [w for w in name.split()[:-1] if w[:1].isupper() and not re.match(r"(?i)D-?r|S-?r|F-?in|Prof|Inĝ", w)]
                    seq = " ".join(w[0] + "." for w in gw)
                    if len(gw) > len(how.split()) - 2 and seq and re.search(re.escape(seq).replace(r"\ ", r"\s*") + r"\s*" + re.escape(name.split()[-1]), _prof33(label), re.I):
                        how = "la inicialoj " + seq
                if A33 and label and (hd := HOLD33A.get(DX.norm(label).replace(" ", "-"))) and re.search(hd[0], re.sub(r"^(?:[SFD]-r?(?:in)?o\s+)+", "", name)): label, verdict, how = "", "held: mane, " + hd[1], ""
                if RD and label:
                    v3 = forename33b(label, name, how)
                    if v3: label, verdict, how = "", v3, ""
                s2 = ""
                if LATE and label:   # one initial alone wants a second sign (Ezri 14:55, 2026-12-22)
                    v2, s2 = second33(label, name, y, " | ".join(rest), how, town=town)
                    if v2: label, verdict, how = "", v2, ""
                # THE TRIAGE'S RULING on a surname-alone hold (Ezri's rules, by grupoj_held_triage_2026_12_15.py --stem estraroj)
                if verdict == "held: nur la familia nomo" and (y, p, name) in ruled:   # the triage's own holds only (E36: «?Brita» landed)
                    st_, ru, why = ruled[(y, p, name)]
                    if ru == "sama" and DX.profile(st_): label, verdict, how = st_, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                    elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
                rows.append([y, p, n, country, town, org, role, name, " | ".join(rest), cands, verdict])
                cnt[verdict] += 1
                if not label: continue
                head, _t, hp = DX.profile(label)
                loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
                raw = next((s for pp_, nn, s in segs if (pp_, nn) == (p, n)), "")
                anc = " ".join(raw.split()[:12])
                thin = how.startswith("la inicialoj") and len(how.split()) == 3
                dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
                conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how} en la profilo⟧{s2})"
                shown = DX.clean_name(name) or name
                obj = org   # the country heading only in the table: a two-column page can put the next country's heading first
                de = org if re.match(r"(?:La|The|Le|Die|Der|Het)\s", org) else "la " + org
                lines.append(f"- $$$ {hp} **{date}** · {{ofico: {role}, {obj}}} · {shown} estas {role} de {de}. · {anc} · {loc} · [G] · {conf}")
                addr = [r for r in rest if not OJ.occupation(r) and not DX.DEGREE.match(r.strip()) and len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 and not re.search(OCCW, r)]
                if not any(re.search(r"\d", r) or DX.ADDR.search(r) for r in addr) and not (A33 and len(addr) >= 2 and re.fullmatch(_CTY33A, addr[-1])): addr = []
                at = town_from(addr) if addr else ""
                if RD and addr:   # the town without its country or state («848 Weiden (Oberpf.), Germanujo (okc.)», «La Jolla, Calif.»), no scrap after the address
                    addr = [x for x in (re.sub(r"\.?\s+(?:Tel|isto|irch|e|I|l|W)\.?$|\s*['’\]—|.]+$", "", a_).strip() for a_ in addr) if x and not re.match(r"(?:sama )?adreso|okc\b", x)]
                    r_ = rest33b(addr); last = re.sub(r"\s*\((?:[^()]*)\)\s*$", "", r_[-1]) if r_ else ""; last = re.sub(r"^\(\d+ ?\w?\)\s*|(?<=[a-z])\s+\d{1,2}$", "", last.strip()) if A33 else last; pc = re.match(r"^(?:[A-Z]{1,3}\s?-\s?)?\d[\d ]{2,6}[\s-]+([A-ZÀ-ŽĈĜĤĴŜŬ][^\d,]{2,})$", last)
                    at = pc[1].strip(" .") if pc else town_from(r_[:-1] + [last]) if last else ""
                    at = re.sub(r"^.*(?:Avenue|Street|Road)\.\s+", "", at)
                    if A33: at = re.sub(r"^\(\d+ ?\w?\)\s*|^.*\d\.\s+(?=[A-ZÀ-Ž])|(?<=[a-z])\s+\d{1,2}$|^St\. George’s Terrace\. |^\d+ |\s+Vr$|\s+V\. liniaj$|\.\s+[a-z].*$", "", at)
                    if A33 and (NOTOWN33A.match(at) or re.search(r"\w- ", at)): at = ""
                    if A33:
                        at = at33a(at); sm = re.search(r"\bSt[.,]{1,2}\s+" + re.escape(at) + r"\b", ", ".join(addr)) if at else None
                        if sm: at = "St. " + at
                    if NOTOWN33B.match(at) or re.search(r"\d.*\d|(?i:stra(?:sse|ße|at)|\bstr\b|gat[ae]n?\b|\brue\b|str\.|preparas)", at) or len(at) < 3 or len(at.split()) > 4: at = ""
                if addr and at:
                    lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {at}}} · {shown} loĝas ĉe {', '.join(addr).strip(' .;:|[')}. · {anc} · {loc} · [?] · {conf}")
                # an office printed after the name («ĴOSEF LITAUER, sekretario», E18) is no occupation
                for o in [o_ for o_ in [(r.strip(" .;:") if not RD else (re.match(r"[a-zĉĝĥĵŝŭ-]+(?: [a-zĉĝĥĵŝŭ-]+)*", r.strip()) or [""])[0]) for r in rest if OJ.occupation(r) and not (RD and re.match(r"(?:sama )?adreso|[^a-zĉĝĥĵŝŭ]", r.strip())) and not re.match(r"(?i)(?:apoteko|banko|firmo|cours|rue|r\.|bd|av|pl\.|place|quai|str|via|calle|(?:vic|ĝenerala\s+)?(?:prezidant|sekretari|kasist|redaktor|bibliotekist|komitatan|patron)\w*)\b", r.strip())] if not A33 or len(o_) > 3]:
                    lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    if FILLED: cnt["pages LIST-KINDS left out, read (B)"] = len(FILLED)
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
            for r in noboard: fh.write("NOBOARD\t" + "\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "country", "town", "group", "role", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-estraroj.md\n\n`[Written by tools/uea-jarlibro-estraroj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the boards of the organisations in {SPAN[1]}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[10].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The boards of the organisations, {'UEA and IEL' if SET == 'c32' else 'UEA'} yearbooks {SPAN[0]}, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-estraroj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every officer read: `estraroj-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-estraroj.md`.\n\n")
        fh.write(f"## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3] or '?'} · {r[4] or '—'} · «{r[5]}» · {r[6]}: «{r[7]}» · {r[9] or '—'} · {r[10]}\n" for r in held))
        fh.write(f"\n## Organisations with no board read: {len(noboard)}\n\n" + "".join(f"- {y}, PDF {p}, l. {n} · {c or '?'} · «{o}»\n" for y, p, n, c, o in noboard))


if __name__ == "__main__":
    main()
