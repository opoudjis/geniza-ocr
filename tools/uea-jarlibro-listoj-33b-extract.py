#!/usr/bin/env python3
"""UEA'S OWN LISTS IN CUPEL 33b, the UEA yearbooks 1965–1974 (2026-12-23, Garak, the editor's 02:06): the Akademio, the Komitato and its observers,
the Estraro and UEA's officers, the Honora Patrona Komitato, the honorary presidents in office, the honorary members, the life members, supporters and patrons.

Cupel 33a reads them with four tools (komitato, lk, membroj, patronoj), each a layer over cupel 32's reading; the ten volumes of 33b print them all in one
form, «name, address, country», so they have this one tool, and 32's and 33a's are not touched. The join, the gates and the wording of the lines are the
others': OJ.join (tools/oficiala-jarlibro-extract.py), the card persons' gate (gate46, tools/uea-jarlibro-lk-extract.py), the forename's own evidence
(forename33b) and the second sign of one initial (second33; both tools/uea-jarlibro-estraroj-extract.py), only persons already on the roster (runbook D4c).

  python3 uea-jarlibro-listoj-33b-extract.py --show 1968-I          the entries read, no join
  python3 uea-jarlibro-listoj-33b-extract.py --hits F --tag T [--write] [--vols A,B] [--out FOLDER]
"""
import argparse, collections, csv, importlib.util, os, re, sys
from unicodedata import normalize
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
_argv = sys.argv


def _load(name, file, argv):
    sys.argv = argv
    s = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, file)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); sys.argv = _argv
    return m


E = _load("estraroj33b", "uea-jarlibro-estraroj-extract.py", ["x", "--set", "c33b"])
LK = _load("lk33a", "uea-jarlibro-lk-extract.py", ["x", "--set", "c33a"])   # its gate46 alone (the card persons), which reads no yearbook
OJ, DX, GX = E.OJ, E.DX, E.GX
D = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "dowse", "uea-jarlibro-1946-1974")
STEM = "listoj"

# The pages (PDF) by the running heads and the headings, all ten volumes looked at (2026-12-23 02:52). The volumes of 1971–1974 print the Akademio, the
# life supporters and patrons in part II, and the Komitato (from 1973 the Estraro too) in both parts, part II with the changes of the summer.
PAGES = {"1965-I": [(12, 15), (21, 21), (45, 61), (78, 80)], "1966-I": [(10, 15), (35, 51), (68, 70)], "1967-I": [(9, 14), (33, 51), (66, 68)],
         "1968-I": [(9, 14), (33, 34), (36, 38), (50, 52)], "1969-I": [(9, 15), (36, 37), (51, 53)], "1970-I": [(9, 15), (26, 26), (67, 69)],
         "1971-I": [(8, 14)], "1971-II": [(7, 11), (19, 19), (107, 109)], "1972-I": [(6, 12)], "1972-II": [(7, 11), (21, 21), (128, 130)],
         "1973-I": [(6, 12)], "1973-II": [(8, 13), (21, 21), (148, 150)], "1974-I": [(6, 12)], "1974-II": [(10, 14), (24, 24), (117, 119)]}
VOLS = {}
for _k in PAGES:
    _y = int(_k[:4]); VOLS[_k] = OJ.VOLS[_y] if _k.endswith("-I") else (f"UEA-Jarlibro-{_k}", 0, 0, str(_y), f"la dua parto de la Jarlibro {_y}")

C = "A-ZÀ-ÖØ-ÞĈĜĤĴŜŬŠŽČŘŁŐŰ"; L = "a-zß-öø-ÿĉĝĥĵŝŭšžčřłőűıćńśźżęąěůňťď"   # «à-ž» would hold Ŝ and Ŭ
J = r"^(?:[^\w]*[a-zß-ÿ\d]{0,3}[^\w]+)?"   # the margin's scrap before a heading
HEADS = [("komitato", J + r"(?:KOMITATO\W{0,3}|Komitato\s+de\s+UEA\W{0,4})$"), ("observanto", J + r"Observantoj\W{0,3}$"),
         ("estraro", J + r"Estraro\s+de(?:\s+U\W?\s?E\W?\s?A\W{0,4})?$"), ("patrona", J + r"Honora\s+Patrona\s+Komitato\W{0,3}$"),
         ("honora prezidanto", J + r"Honoraj\s+Prezidanto\S{0,2}\W{0,3}$"), ("honora", r"^.{0,8}\bHonora\s+Membraro\W{0,3}$"),
         ("membro-subtenanto", J + r"Dumviva\s+Membro-Subtenanto\W{0,4}$"), ("dumviva patrono", J + r"Dumviva(?:j\s+Patronoj|\s+Patrono)\W{0,3}$"),
         ("dumviva", J + r"(?:Dumviva\s+Membraro|Novaj\s+Dumvivaj\s+Membroj)\W{0,4}$"), ("patrono", J + r"Patrono(?:j)?\s+19\d\d\W{0,3}$"),
         ("akademio", J + r"AKADEMIO\s+DE\s+ESPERANTO\W{0,3}$"),
         (None, r"ESPERANTA\s*FLAGO|^LA\s+ESPERANTA$|LIBRO-?SERVO|Internacia\s+Diplomo|^Internaci:|DIPLOMITO|Hereda[ĵj]o|^\W?Por\s+fari[ĝg]i|^\W?Pagante|Dumvivaj\s+membroj\s+entute|"
                r"INTERNACIA\s+(?:ESPERANTO-INSTITUTO|KOMISIONO)|Instancoj\s+de\s+UEA|Revizoroj|Serva\s+Centro|ESPERANTAJ\s+BIBLIOTEKOJ|plej\s+vaste\s+uzeblaj|^\W{0,3}Centra\s+Oficejo\s+de|AL\s+TEL\s+AVIV|^(?:Landaj|Kotizoj|VI\s+NE)\b")]
HEADS = [(k, re.compile(x)) for k, x in HEADS]
# the offices printed as a line of their own (Akademio, Estraro), or before one holder on the same line («Redaktoro de ”Esperanto”: D-ro V. Sadler, ĉe UEA.»)
ROLES = [("prezidanto", r"Prezidant\w?"), ("vicprezidanto", r"V[il1][ceo]-?\s?pre[zv]i\w{2,8}\S?"), ("ĝenerala sekretario", r"\S{0,2}enerala\s+[Ss]ekretario"),
         ("sekretario-kasisto", r"Sekretario-[Kk]asisto"), ("direktoro", r"Direktoroj\s+de\s+Se\w+"), ("membro", r"Membroj(?:\s+de\s+la\s+Akademio)?"),
         ("reprezentanto de TEJO ĉe la Estraro", r"Reprezentanto\s+de\s+TEJO\b.*"), ("korespondanto", r"Akademia\s+Korespondanto\b.*")]
ROLES = [(k, re.compile(J + r"(?i:" + x + r")\s*[:;!}]?\s*[|]?\s*$")) for k, x in ROLES]
STAFF = re.compile(r"^\W{0,2}(?P<r>Direktorin\S{0,2}\s+(?:de|\S?e)\s+la\s+Centra\s+Oficejo|Konstanta\s+Kongresa\s+Sekretario|Redaktor(?:in)?o\s+\S{2,3}\s*[”\"“„»«]+(?P<j>[^”\"“„»«:]+)[”\"“„»«]*)\s*:\s*(?P<h>\S.*)$")
SECTION = re.compile(rf"^\W{{0,2}}(?P<s>Bibliografio|Gramatiko|Literaturo|Pronon\S?ado|Teknikaj\s+vortaro\S{{1,2}}|Vorttrezoro|\S{{0,2}}enerala\s+vortaro)\s*:\s*(?P<h>\S.*)?$")
SECNAME = {"p": "prononcado", "t": "teknikaj vortaroj"}

T1 = (r"(?:Sro|Ind\.|D-rO|S-T[oO0]|[Pp]ro[ft](?:-(?:in)?o|esoro)?[.,]?|[DdF]-r(?:in)?o|Dr\.|[SF]-(?:in)?[rn]?o|S-r[0oO]|[sf]-(?:in)?r?o|[Ii]n[gĝ]?[$&ß]?[.,]?(?=\s)|[Ii]n[$&]\.|[Ii]ng\.|[Ii]r\.|[Dd]ipl\.|[Mm]ag\.|[Dd]rs\.|Kap\.|"
      r"[Ll]ekt(?:\.|oro)|[Pp]ast?tro|[Pp]astro|patro|Fino|[Ss]ac[.,]{1,2}|le[uüŭ]t\.|Mr\.|Intendanto-Generalo|Gen\.|Akad\.|Abato|Mons-ro)")
TITLES = re.compile(rf"^(?:\(?{T1}\s*)+")
INI = rf"(?:[{C}$][{L}]?\s?[.,]\s?){{1,4}}"; PART = r"(?:v\.\s?d\.|van\s+de[rn]?|v\.|van|von|de\s+la|del|de|da|do|dos|d['’]|den|der|ten|te|di|la|le|ide)"
CTRY = (r"(?:[A-ZĈĜĤĴŜŬ][\wÀ-ž-]*?(?:u[jJ)i]{1,2}[o0]|(?<!Or)land[oi]|vakio|vak\s?ulo|slavio|anistano)|Nov-\s?Zelando|(?:Aŭstra|Austra|Aüstra|Ita)lio|Koreujo|Usono|Izraelo|Israelo|Brazilo|Kanado|Aŭstralio|A[uüŭ]{1,2}stralio|Argentino|Meksiko|Kubo|Peruo|[CĈ]ilio|Urugvajo|Hindujo|Irano|Irako|Zairo|"
        r"Kongo|Monako|Maroko|Madagaskaro|Libano|Ganao|Gano|Nigerio|Kenjo|Tunizio|Armenio|Estonio|Litovio|Sovet-?\s?[Uu]nio|Sud-?[Aa]friko|Kan(?:ariaj|\.)\s+Insuloj|Hon[gk]-?\s?[Kk]ongo|via\s+Hong\b.*|U\.A\.R|Islando|Irlando|"
        r"(?:Fr|Bulg|Brit|Hung|It|Ital|Norv|Germ|Jug|Jugosl|Poll?|Ned|Belg|Svis|Sved|Dan|[CĈ]e[hĥ]oslov?|Hisp|Port|Sud-Af[rı]?|Aŭstr|U\.\s?S\.\s?A)\.?)")
CTRYFULL = CTRY.replace(CTRY[CTRY.index("(?:Fr|Bulg"):], "U\\.\\s?S\\.\\s?A\\.?)")   # without the short forms: «Pol», «Dan» are forenames too
CTRYEND = re.compile(rf"(?:^|[\s,.)])(?:F\.?\s?R\.?\s*)?{CTRY}(?:\s*[.,;:!]|\s*\(|\s+[Tt]e|\s*$)")
TAIL = re.compile(r"[\s,.;:]*(?<![^\W\d])(?:\(?[Tt]e[l\]](?:\b|\.?O).*|T'el\b.*|P[ĉcC]{0,2}k\.?\s?[\d.].*|\([ABC][.,)]*\W*|[(]?[ABC]\)\W*|mel\..*|somere\b.*|oficejo\b.*|[\d\s.,;()-]{6,})$")


def nfc(s):
    s = re.sub(r"(?:^|\s)[|¦{}](?=\s|$)", " ", normalize("NFC", OJ.clean(s))).strip(" |¦{}")
    s = re.sub(rf"(?<![\w])\$S?(?=\.)", "S", s); s = re.sub(rf"\b([{C}]):(?=\s[{C}])", r"\1.", s); s = re.sub(rf"\b([{C}]),\.(?=\s)", r"\1.", s); s = re.sub(rf"\b([{C}])\.\.(?=\s)", r"\1.,", s)
    s = re.sub(rf"^(?:[a-zß-ÿĉĝĥĵŝŭ\d]|[^\w\s(”“\"]|[IJNĴ])\s+(?=(?:D-r|S-r|Prof|{INI}[{C}][{L}]))", "", s) if re.match(r"^\S\s", s) and not re.match(rf"^[{C}]\.\s", s) else s   # the margin's scrap («1 D-ro Wong Kenn», «j K. Soderberg»)
    s = re.sub(rf"^((?:{T1}\s*)*(?:{INI})?(?:{PART}\s+)?[{C}][\w'’-]{{3,}})\.\s+(?=(?:\d|[{C}]\.\s?[,\w]|{T1}\s*[{C}]))", r"\1, ", s) if not re.match(rf"^(?:{T1})", s) or re.match(rf"^{T1}\s*{INI}", s) else s   # «Auld. W., 20 …», «R. Bernard. 4 Av. …»
    s = re.sub(rf"^(?:[IJN]\s+(?=[{C}][{L}]{{3}})|ĝi\s+(?=\())", "", s).replace("Rio de d Jan", "Rio de Jan")
    return re.sub(rf"^([{C}][\w'’-]+)\s+(?=[SF]-(?:in)?r?o\s)", r"\1, ", s)   # «Cseh S-ro A.»


def closed(t): return bool(CTRYEND.search(TAIL.sub("", t)[-34:])) and not t.rstrip().endswith("-")


def seq(key):
    """[(pdf, line, text, after a gap)] of the lists' pages."""
    pl = DX.page_lines(VOLS[key][0]); out = []
    for a, b in PAGES[key]:
        for p in range(a, b + 1):
            gap = True
            for i, (n, raw) in enumerate(pl.get(p, [])):
                s = nfc(raw)
                if (key, p) == ("1966-I", 12): s = re.sub(r"\s+(?:Ranc|Mad|Sat|Zeb:|ru|m|Lad|UERA|migı|Loni|Late|krib)$|^(?:Ranc|krib)$", "", s)
                if i > 14 and re.fullmatch(r"\W*\d{1,3}\W?", OJ.clean(raw).strip()) and not re.search(r"[-,]\s*$|[Tt]el", next((x for x in reversed(out) if x[2]), (0, 0, "-"))[2]): break
                if not s or OJ.junk(s) and not re.search(r"\([ABC]\)|[Tt]el", s): gap = True; continue
                out.append((p, n, s, gap)); gap = False
            out.append((p, 10 ** 6, "", True))
    return out


SURFIRST = re.compile(rf"^(?P<sur>(?:{PART}\s+)?[dDO]?['’]?[{C}(][\w'’`£$&@#/-]*(?:[\s-]+(?:in|den|{PART}|[{C}][\w'’£$&@#-]*)){{0,3}}?)\s*[,.‚;]{{1,2}}\s*\(?(?P<t>(?:{T1}\s*)*)(?P<tc>[.,]*)\s*(?P<rest>.*)$")
FOREFIRST = re.compile(rf"^(?:{T1}\s*)*(?:{INI}|[{C}][{L}]+\s+(?:[{C}]\.\s?)?)(?:{PART}\s+)?[{C}][\w'’£$&@#€-]+")
STRICTF = re.compile(rf"^(?:{T1}\s*)+[{C}]|^{INI}(?:{PART}\s+)?[{C}][{L}]")
STRICTS = re.compile(rf"^[{C}][\w'’£$&@#-]+(?:[\s-]+(?:{PART}|[{C}][\w'’£$&@#-]*)){{0,3}}\s*[,.]\s*(?:(?:{T1}\s*)+|(?:[{C}$]\.\s?){{1,4}}(?:{PART}\s*)?,|[{C}][{L}]+(?:\s+[{C}]\.)?\s*,)")
FORM = {"komitato": "S", "observanto": "S", "estraro": "F", "patrona": "P", "honora prezidanto": "Y", "honora": "1", "dumviva": "1", "membro-subtenanto": "1", "dumviva patrono": "1", "patrono": "1"}


# six pages whose lines the OCR ran in halves or lost, read from the scan (Garak, 2026-12-23 03:10): (the OCR's line, list, role, the print)
HAND = {
    ('1966-I', 43): [
        (2067, 'dumviva', None, 'Holness, F-ino A. B., Morecambe, Britujo.'),
        (2068, 'dumviva', None, 'Holt, S-ro E. R., Sandown, Britujo.'),
        (2069, 'dumviva', None, 'Hommer, S-ro Hermann, Bad Kreuznach, Germanujo.'),
        (2070, 'dumviva', None, 'Hoogendoorn, S-ro R. L., Soest, Nederlando.'),
        (2071, 'dumviva', None, 'Hoŝida, S-ro A., Tomakomai, Japanujo.'),
        (2072, 'dumviva', None, 'Houghton, S-ro C. M., London, Britujo.'),
        (2073, 'dumviva', None, 'Hrynkiewicz, S-ro A., Santos Lugares, Argentino.'),
        (2074, 'dumviva', None, 'Hunkeler, S-ro H., Aarau, Svislando.'),
        (2075, 'dumviva', None, 'Hurrell, S-ro H. G., Plymouth, Britujo.'),
        (2077, 'dumviva', None, 'Ingen, S-ro A. C. van, Amsterdam, Nederlando.'),
        (2098, 'dumviva', None, 'Isaac, S-ro Nassif, U.A.R.'),
        (2099, 'dumviva', None, 'Jackson, S-ro M., Glendale, Usono.'),
        (2100, 'dumviva', None, 'Jacobi, S-ino E. A., Johannesburg, Sudafriko.'),
        (2101, 'dumviva', None, 'Jager, F-ino A. J. M. de, Amsterdam, Nederlando.'),
        (2102, 'dumviva', None, 'Jagoda, S-ro M., Brooklyn, N.Y., Usono.'),
        (2103, 'dumviva', None, 'Jakob, S-ro H., Genève, Svislando.'),
        (2104, 'dumviva', None, 'Jakupović, S-ro M., Rijeka, Jugoslavio.'),
        (2105, 'dumviva', None, 'Jalowski, F-ino Ilse Erna, São Paulo, Brazilo.'),
        (2106, 'dumviva', None, 'James, F-ino O., Cardiff, Britujo.'),
        (2107, 'dumviva', None, 'Jarvis, S-ro A. F., Burwash Common, Britujo.'),
        (2108, 'dumviva', None, 'Jelenc, S-ro F., Châtellerault, Francujo.'),
        (2109, 'dumviva', None, 'Jequier-Béguin, S-ino D., Le Locle, Svislando.'),
        (2110, 'dumviva', None, 'Jervis, S-ro G. C., Redditch, Britujo.'),
        (2111, 'dumviva', None, 'Jørgensen, S-ro Gunnar, Skovstrade, Danlando.'),
        (2112, 'dumviva', None, 'Jovović, S-ro Petar, Sarajevo, Jugoslavio.'),
        (2136, 'dumviva', None, 'Jullien, S-ro Marcel, Aix en Provence, Francujo.'),
        (2137, 'dumviva', None, 'Juneby, S-ro E., Jönköping, Svedujo.'),
        (2145, 'dumviva', None, 'Kato, Prof. Seiiĉi, Macumoto, Japanujo.'),
        (2147, 'dumviva', None, 'Kersaudy, S-ro G., Wien, Aŭstrujo.'),
        (2148, 'dumviva', None, 'Keur, S-ro C. J., Den Haag, Nederlando.'),
        (2149, 'dumviva', None, 'King, S-ro W. H., Mt. Albert, Nov-Zelando.'),
        (2150, 'dumviva', None, 'Kinghorn, F-ino Ann, South Shields, Britujo.'),
        (2151, 'dumviva', None, 'Kirtz, F-ino G., Mulhouse, Francujo.'),
        (2152, 'dumviva', None, 'Knapstein, S-ro B., Köln, Germanujo.'),
        (2153, 'dumviva', None, 'Knol, D-ro G. T., Coevorden, Nederlando.'),
        (2167, 'dumviva', None, 'Koivu, F-ino S., Helsinki, Finnlando.'),
        (2168, 'dumviva', None, 'Koppel, S-ino F., Reservoir, Aŭstralio.'),
        (2169, 'dumviva', None, 'Krajzl, S-ro J., Sarajevo, Jugoslavio.'),],
    ('1972-I', 9): [
        (302, 'komitato', None, 'Egami, Prof. F., Nukui-Minamimati 3-533, Koganei-si, Tokio, 184 Japanujo'),
        (306, 'komitato', None, 'Figuerola-Auque, Prof. A., Victor de la Serna 19-7° Izq., Madrid 16, Hispanujo'),
        (309, 'komitato', None, 'Giladi, Jeraĥmiel, Ĉerniĥovski str. 2, Kfar-Saba, Israelo'),
        (310, 'komitato', None, 'Gorov, Ĥristo Marinov, San Stefano 23, Sofio, Bulgarujo'),
        (313, 'komitato', None, 'Grattapaglia, Giuseppe, Via Onorato Vigliani 15/10, I-10135 Torino, Italujo'),
        (315, 'komitato', None, 'Grattapaglia, s-ino Ursula, Via Onorato Vigliani 15/10, I-10135 Torino, Italujo'),
        (332, 'komitato', None, 'Greutert, Kurt, Via Monte Ceneri, CH-6512 Giubiasco (Ticino), Svislando'),
        (336, 'komitato', None, 'Helmuth, Francis E., 5526 Beaumont Ave., La Jolla, Calif. 92037, Usono'),
        (341, 'komitato', None, 'Holmes, Harry W., O.B.E., 38 Fillebrook Rd, London E.11, Britujo'),
        (348, 'komitato', None, 'Isiguro, Teruhiko, Minami Otuka 1-19-2, Tosima-ku, Tokio, 171 Japanujo'),
        (351, 'komitato', None, 'Koĉvara, D., Dolní 2287/1, Ostrava 4, Zábřeh, Ĉeĥoslovakujo'),
        (352, 'komitato', None, 'Kosieniak, Lech, ul. Piękna 16 b 9, Warszawa, Pollando'),
        (353, 'komitato', None, 'Kühlmann, G., Løvetandsvej 31, DK-2700 Brønshøj, Danlando'),
        (355, 'komitato', None, 'Lapenna, s-ino Emilija, Nova Ves 32, 41000-Zagreb, Jugoslavio'),
        (357, 'komitato', None, 'Lapenna, Prof. D-ro Ivo, 77 Grasmere Av., Wembley, Mddx., HA9 8TF, Britujo'),
        (359, 'komitato', None, 'Lehtivaara, O., Aleksis Kivenkatu 22 A, 16, Helsinki 50, Finnlando'),
        (370, 'komitato', None, 'Leonov, B., Car Asen 7, Karlovo, Bulgarujo'),
        (371, 'komitato', None, 'Unsang, prof-o d-ro Li, ĉe Gim Taekeng, 104-43 An Am-dong, Seoul, Koreujo'),
        (374, 'komitato', None, 'Linton, Kenneth G., 11 Poplar St., South Caulfield, Vic. 3162, Aŭstralio'),],
    ('1972-II', 8): [
        (251, 'komitato', None, 'Egami, Prof. F., Nukui-Minamimati 3-533, Koganei-si, Tokio, 184 Japanujo'),
        (254, 'komitato', None, 'Figuerola-Auque, Prof. A., Victor de la Serna 19-7° Izq., Madrid 16, Hispanujo'),
        (257, 'komitato', None, 'Giladi, Jeraĥmiel, Ĉerniĥovski str. 2, Kfar-Saba, Israelo'),
        (260, 'komitato', None, 'Gorov, Ĥristo Marinov, San Stefano 23, Sofio, Bulgarujo'),
        (264, 'komitato', None, 'Grattapaglia, Giuseppe, Via Onorato Vigliani 15/10, I-10135 Torino, Italujo'),
        (267, 'komitato', None, 'Grattapaglia, s-ino Ursula, Via Onorato Vigliani 15/10, I-10135 Torino, Italujo'),
        (270, 'komitato', None, 'Greutert, Kurt, Via Monte Ceneri, CH-6512 Giubiasco (Ticino), Svislando'),
        (273, 'komitato', None, 'Helmuth, Francis E., 5526 Beaumont Ave., La Jolla, Calif. 92037, Usono'),
        (276, 'komitato', None, 'Holmes, Harry W., O.B.E., 38 Fillebrook Rd, London E.11, Britujo'),
        (279, 'komitato', None, 'Isiguro, Teruhiko, Minami Otuka 1-19-2, Tosima-ku, Tokio, 171 Japanujo'),
        (282, 'komitato', None, 'Koĉvara, D., Dolní 2287/1, Ostrava 4, Zábřeh, Ĉeĥoslovakujo'),
        (283, 'komitato', None, 'Kosieniak, Lech, ul. Piękna 16 b 9, Warszawa, Pollando'),
        (284, 'komitato', None, 'Kühlmann, G., Løvetandsvej 31, DK-2700 Brønshøj, Danlando'),
        (289, 'komitato', None, 'Lapenna, s-ino Emilija, Nova Ves 32, 41000-Zagreb, Jugoslavio'),
        (291, 'komitato', None, 'Lapenna, Prof. D-ro Ivo, 77 Grasmere Av., Wembley, Mddx., HA9 8TF, Britujo'),
        (294, 'komitato', None, 'Lehtivaara, O., Aleksis Kivenkatu 22 A, 16, Helsinki 50, Finnlando'),
        (296, 'komitato', None, 'Leonov, B., Car Asen 7, Karlovo, Bulgarujo'),
        (298, 'komitato', None, 'Unsang, prof-o d-ro Li, ĉe Gim Taekeng, 104-43 An Am-dong, Seoul, Koreujo'),
        (300, 'komitato', None, 'Linton, Kenneth G., 11 Poplar St., South Caulfield, Vic. 3162, Aŭstralio'),],
    ('1970-I', 15): [
        (565, 'estraro', 'prezidanto', 'Prof. d-ro Ivo Lapenna, estrarano pri eksteraj rilatoj, landaj kaj fakaj asocioj, delegita reto kaj diskonigo de la agado de UEA, 77 Grasmere Ave., Wembley, Mddx, HA9 8TF, Britujo'),
        (574, 'estraro', 'vicprezidanto', 'E. L. M. Wensing, estrarano pri komercaj kaj industriaj rilatoj, Postbus 412, Eindhoven, Nederlando'),
        (578, 'estraro', 'vicprezidanto', 'E. Carlén, estrarano pri turismo kaj aŭtomobilismo, Yxhult, S-690 60 Hällabrottet, Svedujo'),
        (592, 'estraro', 'ĝenerala sekretario', 'G. Becker, estrarano pri informado kaj lernejoj, Alter Hangarten 2, D-6653 Blieskastel, Germanujo'),
        (598, 'estraro', 'membro', 'U. J. Moritz, estrarano pri TEJO kaj junularaj aferoj, Andreasstr. 57, D-5161 Merken, Germanujo'),
        (602, 'estraro', 'membro', 'J. Thierry, estrarano pri kongresoj kaj konferencoj, 5 rue Léon Cogniet, F-75-Paris (17e), Francujo'),
        (611, 'estraro', 'membro', 'J. Uŝpienski, estrarano pri kulturaj aferoj kaj eldonaĵoj, Str. KRN 1 m 41, Warszawa 1, Pollando'),
        (618, 'estraro', 'membro', 'E. J. Woessink, estrarano pri financoj kaj administrado, Vondellaan 47, Arnhem, Nederlando'),],
    ('1973-II', 10): [
        (322, 'komitato', None, 'Lehtivaara, O., Aleksis Kivenkatu 22 A, 16, Helsinki 50, Finnlando'),
        (325, 'komitato', None, 'Leonov, B., Car Asen 7, Karlovo, Bulgarujo'),
        (329, 'komitato', None, 'Unsang, prof-o d-ro Li, ĉe Gim Taekeng, 104-43 An Am-dong, Seoul, Koreujo'),
        (332, 'komitato', None, 'Linton, Kenneth G., 11 Poplar St., South Caulfield, Vic. 3162, Aŭstralio'),
        (335, 'komitato', None, 'Maertens, G., Pr. Leopoldstraat 51, B 8310 Brugge, Belgujo'),
        (338, 'komitato', None, 'Matte, Guy, 214 Gloucester Apt. 7, Ottawa 4, Ont., Kanado'),
        (339, 'komitato', None, 'Miggas, G., Derigny 53, Athinai 104, Grekujo'),
        (340, 'komitato', None, 'Minnaja, D-ro C., Via Palermo 26, I-35100 Padova, Italujo'),
        (343, 'komitato', None, 'Moritz, U. J., Blumenstr. 7, D-511 Alsdorf, F.R. Germanujo'),
        (355, 'komitato', None, 'Osibov, Ivo, Braĉe Santini 33, 58000-Split, Jugoslavio'),
        (356, 'komitato', None, 'Pallós, S-ino E., Petöfi út. 43, Pécs, Hungarujo'),
        (357, 'komitato', None, 'Pool, Jonathan, Department of Political Science, State University of New York at Stony Brook, Stony Brook, N. Y. 11790, Usono'),
        (361, 'komitato', None, 'Popović, Prof. B., Ognjena Price 80, YU-11000 Beograd, Jug.'),
        (362, 'komitato', None, 'Régulo Pérez, D-ro J., Apartado 25, La Laguna, Tenerife, Kan. Insuloj'),
        (364, 'komitato', None, 'Rentmeister, F. W., Kauergasse 1/I, St. 2 Stg. 15, A-1150 Wien, Aŭstrujo'),
        (379, 'komitato', None, 'Röll, D-ro Ludwig, Spitzweg 6, D-887 Günzburg, Germanujo'),
        (382, 'komitato', None, 'Rousseau, Jack, 64 Avenue Jean Moulin, F-75-Paris 14, Francujo'),
        (384, 'komitato', None, 'Schleicher, Ib, Ved Bellahøj 21/13, DK-2700 København-Brh., Danlando'),
        (387, 'komitato', None, 'Schulze, William, 410 Darrell Rd., Hillsborough, Calif. 94010, Usono'),],
    ('1974-II', 13): [
        (451, 'komitato', None, 'Szabo-Felső, d-rino Flóra, Várady A. út. 4, H-7621 Pécs, Hungarujo'),
        (456, 'komitato', None, 'Tonkin, d-ro Humphrey R., 35 Violet Lane, Lansdowne, PA 19050, Usono'),
        (458, 'komitato', None, 'Triolle, f-ino Renée, 2 Boulevard de Douai, F-59100 Roubaix, Francujo'),
        (461, 'komitato', None, 'Uśpieński, J., Poŝtokesto 100, Warszawa 12, Pollando'),
        (462, 'komitato', None, 'Vâlev, K., str. Ĉatalĝa 5, Sofia 27, Bulgarujo'),
        (463, 'komitato', None, 'Vítek, J., Ĉs. armády 26, Mělník, Ĉeĥoslovakujo'),
        (464, 'komitato', None, 'Wensing, E. L. M., Dennenstraat 9, B-3581 Achel, Belgujo'),
        (466, 'komitato', None, 'Woessink, E. J., Onder de Beumkes 29, Velp-6200, Nederlando'),
        (469, 'komitato', None, 'Zlatnar, d-ro Peter, Rimska c7/II, YU-61000 Ljubljana, Jugoslavio'),
        (474, 'observanto', None, 'Derks, J. J., Boulevard d’Italie 8, Monte Carlo, Monako'),
        (477, 'observanto', None, 'Dickson, S-ino M. E., 21 Durban Road, Mowbray, C.P., Sud-Afriko'),
        (480, 'observanto', None, 'Ngangu, Nduantoni-Bakidila, B.P. 13, Lukala (Nkandu), Bas-Zaire, Zairo'),
        (483, 'observanto', None, 'O’Reilly, Patrick J., “Monksilver”, Howth Summit, Irlando'),
        (499, 'observanto', None, 'Raveloson, Eugène, B.P. 1678, Tananarive, Madagaskaro'),
        (500, 'observanto', None, 'Zeballos Morales, D-ro Romulo, Fray Marcos (Florida), Urugvajo'),],
}


def blocks(key):
    """[(list, role, text, pdf, line, raw)]: the entries of the volume's lists, one string each."""
    out, sec, role, cur = [], None, None, None
    def close():
        nonlocal cur
        if cur and re.search(r"[^\W\d_]{3}", cur[2]): out.append(tuple(cur))
        cur = None
    y = int(key[:4]); done = set()
    for p, n, s, gap in seq(key):
        if (key, p) in HAND:
            if p not in done: close(); done.add(p); out += [(sc, rl, tx, p, ln, tx) for ln, sc, rl, tx in HAND[(key, p)]]
            continue
        if not s: close(); continue
        h = next((k for k, rx in HEADS if rx.search(s)), "")
        if h != "":
            close()
            if h == "akademio" or h != sec or h == "estraro": role = None
            sec = h; continue
        if sec is None or re.fullmatch(r"\W*(?:Institucio\S?|UEA|\d{1,3}|kun\s+datoj\s+de\s+honora\s+prezidanteco)\W*", s): continue
        if sec in ("akademio", "estraro"):
            r = next((k for k, rx in ROLES if rx.match(s)), None)
            if r: close(); role = r; continue
            if sec == "estraro" and (m := STAFF.match(s)):
                close(); rr = "direktoro de la Centra Oficejo" if m["r"][:4] == "Dire" else "Konstanta Kongresa Sekretario" if m["r"][:4] == "Kons" else f"redaktoro de «{m['j'].strip()}»"
                cur = [sec, rr, m["h"], p, n, s]; continue
            if sec == "akademio" and role == "direktoro" and (m := SECTION.match(s)):
                close(); sn = m["s"].strip(); sn = {"P": "prononcado", "T": "teknikaj vortaroj"}.get(sn[0], "ĝenerala vortaro" if "enerala" in sn else sn.lower())
                if m["h"]: cur = [sec, f"direktoro de la sekcio {sn}", m["h"], p, n, s]
                continue
            if role is None and not (sec == "akademio"): continue
            if role is None: continue
        f = "S" if sec == "akademio" and role == "membro" and y >= 1970 else "F" if sec == "akademio" else FORM[sec]
        if f == "S":
            if re.match(r"^\W?(?:La\s+litero|de\s+elekto|elekto\b|reso\s+indikas|Konsisto|de\s+UBA)", s): continue
            loose = SURFIRST.match(s); new = cur is None and bool(loose) or cur is not None and bool(loose) and (closed(cur[2]) and not re.match(r"^\W*(?:[Tt]el|\()", s) or gap and bool(STRICTS.match(s)) and not re.search(rf"^[^,]+,\s*(?:F\.?\s?R\.?|D\.?\s?C\.?|{CTRY})(?:[\s.,]|$)", s) and bool(re.match(rf"^[^,]+[,.]\s*(?:{T1}\s|(?:[{C}$]\.\s?)+(?:{PART}\s*)?,)", s)))
        elif f == "F":
            new = bool(FOREFIRST.match(s)) and (cur is None or closed(cur[2]) or bool(STRICTF.match(s)) and (gap or re.search(r"\.\W{0,2}$", cur[2]))) and not re.match(r"^F\.?\s?R\.?\s", s)
        elif f == "P": new = bool(re.match(rf"^(?:Prof[.,]?|D-ro)\s+[{C}DS]|^[{C}][{L}]+\s+(?:[{C}]\.\s*)?[{C}][{L}]+,\s+(?:estinta|emerita|ambasadoro|C\.|honora)", s))
        else: new = "," in s or f == "Y"
        if f == "1" and not new: continue
        if new and cur is not None and re.match(rf"^\W?(?:{CTRY})(?:\W|$)", s) and not re.match(rf"^[{C}][\w-]+,\s*{T1}", s): new = False
        if f == "1" and re.match(r"^\W*(?:Membroj\s+Honoraj|titolo\b|kun\s+datoj)", s): continue
        if new:
            close(); cur = [sec, role, s, p, n, s]
        elif cur is not None and f not in ("1", "Y"):
            cur[2] = (cur[2][:-1] if s[:1].islower() else cur[2]) + s if cur[2].endswith("-") else cur[2] + " " + s
    close()
    return out


def tidy(s):
    s = re.sub(rf"(?<=[{C}])\.(?=[{C}])", ". ", s); s = re.sub(rf"(?<![\w.])\$(?=\.)", "S", s)   # «H.A. de Hoog», «$. Mijake»
    s = re.sub(rf"\b([{C}])\s(?=[{C}]\.)", r"\1. ", s); s = re.sub(rf"\b([{C}]),(?=\s+[{C}][.,\s])", r"\1.", s); s = re.sub(rf"\b([{C}]),\s+(?=[{C}][{L}]{{2}})", r"\1. ", s)
    return re.sub(r"\s+", " ", s).strip(" .,;‚")


def person(sec, form, text):
    """(name forename first, [the rest's pieces], the portfolio) of an entry."""
    text = re.sub(r"Kan,\s+Insuloj", "Kan. Insuloj", text); t = re.sub(r"^(?:Prof|Mag)[,]\s", lambda m: m[0][:-2] + ". ", TAIL.sub("", TAIL.sub("", text)).strip()); pf = ""
    if form == "S" or form == "1":
        if form == "1":   # the facing column's scrap before the surname (1971-I PDF 9: «lin- », «» kaj»)
            t = re.sub(rf"^[^,]{{1,8}}?\s+(?=(?:d['’”]|[{C}])[\w'’-]+[^,]{{0,20}}[,.]\s*{T1})", "", t) if re.match(rf"^[^{C}d]", t) or re.match(rf"^(?:Sci-|ndaj)\s", t) else t
            t = re.sub(r"\s*\((?:DM\b|C\. Bied|mortis)[^)]*\)", "", t)
        m = SURFIRST.match(t.replace("d”", "d’"))
        if not m or form == "1" and not m["t"] and "," not in m["rest"]: return "", [], ""   # no entry («Janeiro, Brazilo», a wrapped line)
        sur, rest = m["sur"].strip(), m["rest"]
        ms = re.match(rf"^([{C}][\w'’-]+)\s+([{C}])$", sur)
        if ms: return f"{ms[2]}. {ms[1]}", [x.strip(" .") for x in re.split(r"[,;]", m["t"] + rest) if x.strip(" .")], ""   # «Kolvara D., Hasicka 50»
        ch = [x.strip() for x in re.split(r"[,‚;]", rest)]
        while len(ch) > 1 and not ch[-1].strip(" ."): ch.pop()
        if len(ch) > 1 and re.fullmatch(rf"[{C}]", ch[0]): ch[0:2] = [ch[0] + ". " + ch[1]]
        g = ch[0] if ch else ""; fore = ""
        FW = rf"[{C}][{L}'’£&-]+(?:-[{C}][{L}]+)?"
        if form == "1" and len(ch) == 2 and (ms := re.match(rf"^((?:[{C}][{L}]{{0,2}}\.\s?)+|{FW}(?:\s+[{C}]\.)+|{FW}\s+{FW}\.)\s+((?:\d+\s+)?[{C}][{L}].*)$", g)): ch[0:1] = [ms[1], ms[2]]; g = ms[1]
        elif (ms := re.match(rf"^((?:[{C}]\.\s?)+)\s*(v\.\s|\d.*)$", g)) and form == "S": ch[0:1] = [ms[1], ms[2]]; g = ms[1]   # «E. v. Slingelandtstraat 22»
        if g and not (form == "1" and m["t"] and "," in m["tc"]) and (m["t"] or len(ch) > 1) and re.fullmatch(rf"(?:(?:[{C}][{L}]{{0,2}}\.[\s-]?|[{C}](?=\s|$)|{FW}|{PART})\s*)+", g) and not re.fullmatch(CTRYFULL + r"\W*", g) and not (form == "1" and not m["t"] and len(ch) <= 2 and False):
            if m["t"] and form == "1" and len(ch) >= 2 and re.fullmatch(CTRYFULL + r"\W*", ch[1]) and not re.match(rf"[{C}][{L}]{{0,2}}\.|{FW}$", g): pass
            else: fore = g.strip(); ch = ch[1:]
        pm = re.search(rf"(?:(?<=\.)|\s)\s*({PART})\.?$", fore) if fore else None
        if pm and re.fullmatch(PART, pm[1]): fore, sur = fore[:pm.start()].strip(), f"{pm[1]} {sur}"
        name = tidy(f"{fore} {sur}"); SURN[name] = tidy(sur)
    else:
        ch = [x.strip() for x in re.split(r"[,;]", re.sub(rf"^((?:{T1}\s*)*(?:[{C}][.,:]\s?)+)", lambda k: re.sub(rf"([{C}])[,:]", r"\1.", k[1]), t))]
        if form == "Y": ch = [x for x in ch if not re.fullmatch(r"[\d\s.-]+", x)]
        name = tidy(TITLES.sub("", ch[0])); ch = ch[1:]
        if ch and (mp := re.match(r"\W*[eES€]?\w*strarano\s+p\w+\s+(.*)$", ", ".join(ch))):
            q = next((i for i, x in enumerate(ch) if i and not re.match(rf"(?:kaj|pri)\b", x) and (re.search(r"\d", x) or re.match(rf"[{C}]", x))), len(ch)); pf = re.sub(r"\s+", " ", ", ".join(ch[:q])); ch = ch[q:]
            pf = re.sub(r"^\W*[eES€]?\w*strarano", "estrarano", pf)
    if form != "P": ch = [y for x in ch for y in re.split(rf"(?:(?<=[{L}]{{4}})|(?<=\d)|(?<=\d-[{C}])|(?<=[{L}]\))|(?<=\bAv)|(?<=-ku)|(?<=\bAve)|(?<=\d-[IV][IV]))\.\s+(?=(?:[A-Z]{{1,2}}-\d|[{C}][{L}]))", x)]
    return name, [x.strip(" .") for x in ch if x.strip(" .")], pf


def eacute(s):
    s = re.sub(rf"(?<=[{L}]i)[£&68](?=$|\s)|(?<=[{L}]i)6c\b", "ć", s); s = re.sub(rf"(?<=[{C}{L}])e?[£&@]{{1,2}}e?(?=[{L}])", "é", s)
    return s.replace("Genéve", "Genève").replace("Denoél", "Denoël").replace("Eugéne", "Eugène")


STREET = re.compile(r"(?i)stra(?:sse|ße|at)|\bstr\b|gat[ae]n?\b|\brue\b|str\.|\bav\b|\bave\b|avenue|street|road|lane\b|\bvia\b|\bbox\b|\bboks\b|postbus|po[sŝ]t|\bul\b|kesto|\bviale\b|\bcollege\b|institute\b|dept|department|university|"
                    r"\bblok[oi]?\b|laan\b|\brd\b|plein\b|vej\b|\bvei\b|plads|boulevard|beumkes|\b[uü]t\b|[uü]t\.|utca|naselje|cesta|\brua\b|\bst\.?$|terrace|\bpr\b|quai|\bapt|\bvh\b|\bizq|bis\b|allee|crescent|kivenkatu")
REGION = re.compile(r"(?i)^(?:(?:mddx|midd?x|middlesex|surrey|kent|essex|lancs|devon|somerset|clacks|westmorland|skotlando|sussex|herts|staffs|yorks|pa|mass|calif|cal|ca|ont|ontario|nsw|vic|tas|uni|n\.\s?j|ore|n\.?\s?y|sp|dc|d\.\s?c|c\.?\s?p|kp|tenerife|seine|isere|nord|goj\w+|"
                    r"o\. svitavy|estonio|armenio|bas-zaire|saitama-ken|bubene\S*|z[äa]b\w{2,3}h|f\.?\s?r\.?)\b\.?\s*(?:[A-Z]{0,2}\d.*|KIS.*)?|[A-Z]\.\s?\d|(?-i:[A-Z]{1,2}\d{1,2}[A-Z]?(?:\s?\w{1,3}){0,2})|\W*\d[\d\s]*|\W*)\W*$")


def town(form, ch):
    """The town printed: the last piece before the country that is no region, postcode or street; none where the entry shows no country."""
    if form in ("P", "Y") or any(re.search(r"(?i)\bUEA\b|\bU\. ?E\. ?A|dependen|komitato", x) for x in ch[:1]): return ""
    r = [eacute(re.sub(r"\s*\([^()]*\)?", "", x.replace("_", " "))).strip(" .:!)'‘’") for x in ch]
    k = next((i for i, x in enumerate(r) if re.fullmatch(rf"(?:-?\d+\s+)?(?:F\.?\s?R\.?\s*)?{CTRY}[.:]?(?:\s+(?:\S{{1,3}}|{CTRYFULL}))?", x)), None)
    if k is not None: r = r[:k]
    elif r and (m := re.search(rf"\s+(?:F\.?\s?R\.?\s*)?{CTRYFULL}\.?$", r[-1])): r[-1] = r[-1][:m.start()]
    elif form != "1": return ""
    r = [x for x in r if x]
    while r and REGION.match(r[-1]): r.pop()
    for x in reversed(r[-2:]):
        t = re.sub(r"[/@(].*$", "", x) if not re.match(r"^\d+/", x) else x
        for _ in range(2): t = re.sub(r"(?:\s+-?(?:\d[\d-]*[A-Za-z]?|[A-Z]{1,2}[\dOI\]].*|\dX\d.*|[IVXl]+|NB|BRH|Brh|WS|[CHNSKZ]|[EWNS]\.?\s?[EWNSl]{0,2}\.?\s?\d*|[A-Z]-?[IVX]+)|-(?:\d+|[A-Z]|Brh|Z-?[IVXl]*))\W*$", "", t).strip(" .,-")
        pc = re.search(rf"(?:^|\s)(?:(?:[A-Z]{{1,3}}|[1I])[\s-]*)?\d[\d -]*[\s-]+([{C}][^\d]{{2,}})$", t); t = pc[1].strip(" .-") if pc else t
        if len(t) >= 3 and re.fullmatch(rf"[{C}][\w\s.'’&-]*", t) and not STREET.search(t if pc else x) and len(t.split()) <= 4 and not re.search(r"\d", t): return t
    return ""


SURN = {}   # name -> the surname, where the list prints it first
# THE HOLDS (Garak, all 229 joined people read against their profiles, 2026-12-23 03:25), (stem, the name's pattern): the why. The first group by Ezri's rule of 00:40
# on weak joins (a common surname, the town alone or far lines), the second by the delegates' rulings of 33a and 33b, the third by the profile itself
HOLD = [("champy", "", "la profilo havas nur L. Champy (1903–1904)"), ("cruz", "", "ofta nomo; nur la antaŭnomo, 58 jarojn for"), ("grant", "", "ofta nomo, sen antaŭnomo"), ("nilsson", "", "ofta nomo; neniu A. Nilsson en Stockholm"), ("rousseau", "", "ofta nomo, sen antaŭnomo"),
        ("sola", "", "ofta nomo; la urbo nur per 1911"), ("smith", "", "ofta nomo; nur la jarlibroj mem"), ("simeonov", "", "Simeon Simeonov; la profilo havas nur Dimitre (1921) kaj Nikolja"), ("isobe", "", "68 jaroj inter la linioj"),
        ("da-silva", "", "ofta nomo (Ezri, 2026-12-23 00:40)"), ("perez", "", "ofta nomo (Ezri, 2026-12-23 00:40)"), ("hansen", "", "la Hansen de Kopenhago kun B. estas Ad. B. Hansen (la rego de 33a)"),
        ("wenger", "", "d-ro Alfred Wenger; la profilo estas Jean Wenger (1881–1960)"), ("buckley", "", "F. Buckley de Bristol: alia persono laŭ la legilo (33a)"), ("araujo", "", "neniu sendependa linio pri A. V. de Araujo"),
        ("black", "", "S-ino M. C. Black; la profilo havas nur Robert Black (1909–1911)"), ("do-couto", "", "la urbo nur per kongresa festo en 1907"), ("sancho", "", "F-ino M. P. Sancho; la profilo estas la studento Miguel Sancho (1909)"), ("mamarot", "", "la S-ino Mamarot de la profilo mortis en 1927"), ("hanks", "", "S-ro E. S. kaj S-ino I. P. Hanks; la profilo havas nur S-ino Hanks de Melbourne, la ceteraj linioj estas la jarlibroj mem"),
        # the blind check of 30 people (2026-12-23 10:43: the name, list and town right in 30 of 30; two joins wrong, Hanks and Heilberg) and the sweep of all 206 for the same faults (sweep.py: the title, the town's own bearer)
        ("heilberg", r"^A\.", "A. Heilberg; la urbo San Francisco en la profilo estas de Leif Heilberg"), ("woodruff", "", "S-ino E. W. Woodruff de Moree, Aŭstralio; la profilo estas Edward Woodruff de Johannesburg (S-ro, 1937–1963)"),
        ("parrish", "Poula", "S-ino Poula Parrish, naskita Grave, ne D. E. Parrish"),
        ("pic", r"^K", "Karel Píč, naskita en 1920: ekster la amplekso (Ezri, 2026-12-26)")]
# A NAME THE OCR MISREAD, whose exact form stands with the same address in the neighbouring volume, joined there: name read -> (stem, the name)
MISREAD = {"Stefano BäcskaiÄ": ("bacskai", "Stefano Bácskai"), "Radoslav Triökov": ("trickov", "Radoslav Triĉkov"), "Erik Carlön": ("carlen", "Erik Carlén"), "E. Carlĉn": ("carlen", "E. Carlén"), "M. Gĉenermont": ("genermont", "M. Génermont"), "C. Gracond": ("gacond", "C. Gacond"),
           "J. Uŝpieĥski": ("uspienski", "J. Uŝpienski"), "J. Uspiehski": ("uspienski", "J. Uspienski"), "E. L. M. W€8ŝing": ("wensing", "E. L. M. Wensing"), "V. Setali": ("setala", "V. Setälä"), "V. S. Setila": ("setala", "V. S. Setälä"), "V. Setŝli": ("setala", "V. Setälä"),
           "Pol Deno&l": ("denoel", "Pol Denoël"), "Pol Deno&@l": ("denoel", "Pol Denoël"), "Pol Deno£l": ("denoel", "Pol Denoël"), "G. Kiihlmann": ("kuhlmann", "G. Kühlmann"), "E. Radväanszky": ("radvanszky", "E. Radvánszky"), "J. Ma2Zys": ("mazys", "J. Mazys"),
           "I. Rotkvi&": ("rotkvic", "I. Rotkviĉ"), "I. Rotkvie": ("rotkvic", "I. Rotkviĉ"), "I. Rotkvi£": ("rotkvic", "I. Rotkviĉ")}


def surname_first(label, name):
    """Does the join rest on the printed surname? «Der, Lajos» had joined LAJOS."""
    if name not in SURN: return True
    import difflib
    n = lambda s: re.sub(r"[^a-z]", "", DX.norm(s)); lab = [n(x) for x in re.split(r"[-_ ]", label) if len(n(x)) > 2] or [n(label)]; sur = [n(x) for x in re.split(r"[-\s]+", SURN[name]) if n(x)]
    fore = [n(x) for x in name[:len(name) - len(SURN[name])].split() if len(n(x)) > 2]; r = lambda W: max([difflib.SequenceMatcher(None, a, b).ratio() for a in lab for b in W] or [0])
    return r(sur) >= r(fore)


KIND = {"komitato": ("ofico: komitatano, UEA", "komitatano de UEA"), "observanto": ("ofico: observanto en la Komitato, UEA", "observanto en la Komitato de UEA"),
        "patrona": ("ofico: membro de la Honora Patrona Komitato, UEA", "membro de la Honora Patrona Komitato de UEA"), "honora prezidanto": ("ofico: honora prezidanto, UEA", "honora prezidanto de UEA"),
        "honora": ("honoro: honora membro, UEA", "honora membro de UEA"), "dumviva": ("aliĝo: UEA, dumviva membro", "dumviva membro de UEA"),
        "membro-subtenanto": ("aliĝo: UEA, dumviva membro-subtenanto", "dumviva membro-subtenanto de UEA"), "dumviva patrono": ("aliĝo: UEA, dumviva patrono", "dumviva patrono de UEA"), "patrono": ("aliĝo: UEA, patrono", "patrono de UEA")}


def kind(sec, role, pf):
    if sec in KIND: return KIND[sec]
    if sec == "akademio":
        r = "akademia korespondanto" if role == "korespondanto" else role
        return f"ofico: {r}, Akademio", f"{r} de la Akademio"
    r = "membro de la Estraro" if role == "membro" else role
    return f"ofico: {r}, UEA", f"{r} de UEA" + (f", {pf}" if pf else "")


def read(key):
    """[(list, role, name, town, the rest, portfolio, pdf, line, raw)] of a volume."""
    out, y = [], int(key[:4])
    for sec, role, text, p, n, raw in blocks(key):
        form = "S" if sec == "akademio" and role == "membro" and y >= 1970 else "F" if sec == "akademio" else FORM[sec]
        if form == "Y" and re.search(r"19\d\d\s*[-–]\s*19\d\d", text): continue   # a past honorary president, printed with his years
        name, ch, pf = person(sec, form, text)
        if form == "Y" and not re.search(r"19\d\d", text): continue
        out.append((sec, role, name, town(form, ch), ch, pf, p, n, raw))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true"); ap.add_argument("--show", metavar="YEAR-PART"); ap.add_argument("--out", default=D, help="the folder written to"); ap.add_argument("--vols", help="these volumes alone, by commas (a dry run in parts)")
    a = ap.parse_args()
    if a.show:
        for sec, role, name, tw, ch, pf, p, n, raw in read(a.show): print(f"{p}\t{n}\t{sec}\t{role or ''}\t«{name}»\t{tw or '—'}\t{' | '.join(ch)[:90]}\t{pf}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR-PART)")
    outs = {k: os.path.join(a.out, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"LISTOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(x) for x in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(x for x in outs.values() if os.path.exists(x)))
    vols = a.vols.split(",") if a.vols else list(PAGES)
    hits = OJ.load_hits(a.hits, [VOLS[v][0] for v in vols]); rows, lines, cnt = [], [], collections.Counter()
    for key in vols:
        item, _a, _b, date, proof = VOLS[key]; DX.SELF_KEY = OJ.KEYS[item]; y = int(key[:4])
        for sec, role, name, tw, ch, pf, p, n, raw in read(key):
            cnt["persons read"] += 1; rest = " | ".join(ch); how = cands = s2 = label = ""
            if not name: verdict = "held: la nomo ne legebla"
            elif not (GX.looks_like_person(name, "S-ro " + name, [rest]) or E.person33b(name)): verdict = "ne persono"
            elif len(name.split()) > 7: verdict = "held: la nomo ne legebla"
            else: label, verdict, how, cands = OJ.join(hits, item, p, name, tw)
            shown0 = name
            if verdict.startswith("held: near") or verdict == "held: du personoj":
                if name in MISREAD and (m := re.search(rf"(?:^|; ){MISREAD[name][0]} \(near; ([^)]+)\)", cands)) and m[1][:2] == "la": label, shown0 = MISREAD[name]; verdict, how = "line", m[1]
            if label and not surname_first(label, name): label, verdict, how = "", "held: nur laŭ la antaŭnomo", ""
            if label and (h := next((w for st, rx, w in HOLD if DX.norm(label) == DX.norm(st) and re.search(rx, name)), None)): label, verdict, how = "", "held: mane, " + h, ""
            if label in LK.SAME33: label = LK.SAME33[label][0]
            if label and (g := LK.gate46(label, name, tw, y)): label, verdict, how = "", g, ""
            if label and shown0 == name:   # an initials' identification names all that agree (Ezri, e33d)
                if how.startswith("la inicialoj "):
                    gw = [w for w in name.split()[:-1] if w[:1].isupper()]; sq = " ".join(w[0] + "." for w in gw)
                    if len(gw) > len(how.split()) - 2 and re.search(re.escape(sq).replace(r"\ ", r"\s*") + r"\s*" + re.escape(name.split()[-1]), E._prof33(label), re.I): how = "la inicialoj " + sq
                if v := E.forename33b(label, name, how): label, verdict, how = "", v, ""
            if label:
                v, s2 = E.second33(label, name, y, rest, how, town=tw)
                if v: label, verdict, how = "", v, ""
            of, say = kind(sec, role, pf)
            rows.append([key, p, n, tw, sec, of, name, rest, pf, cands, verdict]); cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label); loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"; anc = " ".join(raw.split()[:12])
            thin = how.startswith("la inicialoj") and len(how.split()) == 3; dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how} en la profilo⟧{s2})"; shown = eacute(DX.clean_name(shown0) or shown0)
            lines.append(f"- $$$ {hp} **{date}** · {{{of}}} · {shown} estas {say}. · {anc} · {loc} · [G] · {conf}")
            if tw: lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {tw}}} · {shown} loĝas {'en ' + tw if len(ch) <= 2 else 'ĉe ' + ', '.join(ch)}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines); print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(["volume", "pdf", "line", "town", "list", "role", "name as printed", "the rest", "portfolio", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: {os.path.basename(outs['ret'])}\n\n`[Written by tools/uea-jarlibro-listoj-33b-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the Akademio, the Komitato, the Estraro, the Honora Patrona Komitato, the honorary, life and supporting members of UEA in its yearbooks 1965–1974 (cupel 33b), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n" + "\n".join(lines) + "\n")
    held = [r for r in rows if r[10].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's own lists, UEA yearbooks 1965–1974, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-listoj-33b-extract.py. Do not hand-edit — re-run it.]`\n\n**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every person read: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        c2 = collections.Counter((r[0], r[4]) for r in rows); fh.write("## Read, by volume and list\n\n" + "".join(f"- {k}: " + ", ".join(f"{s} {v}" for (kk, s), v in c2.items() if kk == k) + "\n" for k in PAGES))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · «{r[6]}» · {r[5]} · {r[3] or '—'} · {r[9] or '—'} · {r[10]}\n" for r in held))


if __name__ == "__main__":
    main()
