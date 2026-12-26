#!/usr/bin/env python3
"""The *Oficiala Jarlibro* of U. E. A. read by tool (runbook D4c; the directory survey's group 5, 2026-10-29; the editor,
2026-10-29 13:4x: the yearbook parsers a priority, the Oficiala the first, the trial for the Tutmonda).

    tools/oficiala-jarlibro-extract.py --hits HITS.tsv --tag TAG [--years 1911,1912] [--show PDF] [--write]

The address book of the delegates («ADRESARO DE LA DELEGITOJ, VICDELEGITOJ, SUBDELEGITOJ KAJ ESPERANTO-OFICEJOJ»), town
by town: a town line «Abbeville (Francujo, Somme).» (from 1912 with the population, «Aachen (Germanujo, Rheinland),
160,000.»), then one line a person, «D : D^ro Claude NEUILLIÈS, kuracisto, 8, rue des Cordeliers.», wrapped lines joined;
the consul letters («K. J. V. [21]»), the guide-sheet mark («g.») and the offices («E.-O : Librejo …») make no line.
A person becomes lines only as in directory-extract.py: an exact strong hit (HITS, the name search over the directories)
on the printed surname, borne out by the profile (the town, the initials or the forename); else held, into the review.
Lines: {ofico: delegito / vicdelegito / subdelegito de U. E. A., ‹town›}; {loĝado: ‹town›} with the printed address;
{profesio: …} for an Esperanto occupation. Dated by the list's own date («Ordigita ĝis la 15ª novembro 1910» in 1911).

1913 and 1914 ran the two printed columns into one line (1913 PDF 55–95, 1914 PDF 59–102) until Miles's re-cut at the
gutter (2026-10-29 14:3x); they are read from it. Writes, with --write, refusing to overwrite:
  dowse/oficiala-jarlibro/facts-return-TAG-delegitoj.md   (the lines, for the assembler)
  dowse/oficiala-jarlibro/delegitoj-TAG.tsv               (every person line parsed, with its verdict)
  dowse/oficiala-jarlibro/DELEGITOJ-REVIEW-TAG.md         (the counts, the held, the lines the parse did not know)
Without --write it prints the counts. Ezri, 2026-10-29."""
import unicodedata, argparse, collections, csv, glob, importlib.util, os, re, sys
OTHER = {}   # the tool's and the hand «alia» and «ne en la listo» on held joins (held_rulings): the verdict only, no line
RULED = {}   # the legiloj's «sama» rulings on held joins (held_rulings), read in main
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse", "oficiala-jarlibro")
spec = importlib.util.spec_from_file_location("dx", os.path.join(ROOT, "tools", "directory-extract.py"))
DX = importlib.util.module_from_spec(spec); spec.loader.exec_module(DX)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gazetteer as GZ  # noqa: E402
csv.field_size_limit(sys.maxsize)

# THE DELEGATES' PAGES (2026-10-29, from the key «MALLONGIGOJ» to the last town) and the date each list gives itself
VOLS = {1911: ("OficialaJarlibro.1911", 60, 120, "1910-11-15", "Ordigita ĝis la 15ª novembro 1910"),
        1912: ("OficialaJarlibro_1912_kul43114", 79, 146, "1911-11-15", "Ordigita ĝis la 15ª novembro 1911"),
        # re-cut at the gutter (Miles, 2026-10-29 14:3x, chain cupel19b-4, notices RN-2026-10-29-53 and -54)
        1913: ("OficialaJarlibro.1913", 55, 95, "1913-01-01", "Ordigita ĝis la 1ª januaro 1913"),
        1914: ("OficialaJarlibro.1914", 59, 102, "1913-12-15", "Ordigita ĝis la 15 decembro 1913")}
# the items' keys, as every locator names them (OCR-ITEM-KEYS.tsv: «oficialajarlibro-1912-kul43114»)
KEYS = {r["item"]: r["key"] for r in csv.DictReader((l for l in open(os.path.join(G, "OCR-ITEM-KEYS.tsv"), encoding="utf-8")
                                                      if not l.startswith("#")), delimiter="\t")}
RECUT = {}   # the volumes whose columns still run together: none since the re-cut of 2026-10-29
# CUPEL 32, THE UEA AND IEL YEARBOOKS 1920–1946 (`--set c32`; 2026-12-15, Ezri; the editor's C10 ruling of 2026-12-14: the
# lists by tool under D4c, the prose by legiloj; 15:0x ruled by the editor): the same delegates' address
# book, town by town, «Troyes (Francio, Aube).» (from 1922 the population after it, from 1923 a bracketed note on the town,
# «[Ĉefurbo de Venezuelo. …]», left out), then «D: / VD: / ĈD: / SD: / FD (Komerco):» lines, and «EG:» lines for the town's
# group (kept apart, for the societies' pass), Paris's «D: (5a kvartalaro):», «(Vakas)» for a vacant post. The pages:
# from the note «Tiu ĉi Adresaro estas ordigita ĝis …» to the last page before ten without a role line (scratchpad
# c32_bounds, 2026-12-15); dated by that note. 1926 prints «fino de januaro 1925» (dated 1926-01, the note quoted);
# 1929's note reads «19 de Januaro 1920» in the OCR (1929-01-15, as 1927–1931); 1932, 1934, 1936 print none (the year).
# From 1937 the yearbooks are the Internacia Esperanto-Ligo's, its delegates «de I. E. L.»
C32 = {1920: ("UEA-Jarlibro-1920", 111, 171, "1920-06-30", "Tiu ĉi Adresaro estas ordigita ĝis fino de junio 1920"),
       1921: ("UEA-Jarlibro-1921", 74, 144, "1921-03-31", "Tiu ĉi Adresaro estas ordigita ĝis fino de marto 1921"),
       1922: ("UEA-Jarlibro-1922", 114, 202, "1922-02-28", "Tiu ĉi Adresaro estas ordigita ĝis fino de februaro 1922"),
       1923: ("UEA-Jarlibro-1923", 121, 250, "1923-02-28", "Tiu ĉi Adresaro estas ordigita ĝis fino de februaro 1923"),
       1924: ("UEA-Jarlibro-1924", 193, 345, "1924-01-31", "Tiu ĉi Adresaro estas ordigita ĝis fino de januaro 1924"),
       1925: ("UEA-Jarlibro-1925", 251, 420, "1925-01-31", "Tiu ĉi Adresaro estas ordigita ĝis fino de januaro 1925"),
       1926: ("UEA-Jarlibro-1926", 172, 380, "1926-01", "Tiu ĉi Adresaro estas ordigita ĝis fino de januaro 1925 [sic, en la Jarlibro 1926]"),
       1927: ("UEA-Jarlibro-1927", 207, 453, "1927-01-15", "Tiu ĉi Adresaro estas ordigita ĝis 15 de januaro 1927"),
       1928: ("UEA-Jarlibro-1928", 227, 602, "1928-01-15", "Tiu ĉi Adresaro estas ordigita ĝis 15 de Januaro 1928"),
       1929: ("UEA-Jarlibro-1929", 37, 458, "1929-01-15", "Tiu ĉi Adresaro estas ordigita ĝis 15 de Januaro 1929 [la OSR: «19 de Januaro 1920»]"),
       1930: ("UEA-Jarlibro-1930", 105, 408, "1930-01-15", "Tiu ĉi Adresaro estas ordigita ĝis 15a de Januaro 1930"),
       1931: ("UEA-Jarlibro-1931", 102, 397, "1931-01-15", "Tiu ĉi Adresaro estas ordigita ĝis 15a de Januaro 1931"),
       1932: ("UEA-Jarlibro-1932", 84, 317, "1932", "la delegita adresaro de la Jarlibro 1932, sen dato de ordigo"),
       1933: ("UEA-Jarlibro-1933", 116, 352, "1933-01-15", "Tiu ĉi Adresaro estas ordigita ĝis 15a de Januaro 1933"),
       1934: ("UEA-Jarlibro-1934", 104, 340, "1934", "la delegita adresaro de la Jarlibro 1934, sen dato de ordigo"),
       1935: ("UEA-Jarlibro-1935", 18, 64, "1935-10-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 Oktobro 1935"),
       1936: ("UEA-Jarlibro-1936", 93, 190, "1936", "la delegita adresaro de la Jarlibro 1936, sen dato de ordigo"),
       1937: ("iel-jarlibro-1937", 148, 256, "1937-02-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15a de Februaro 1937"),
       1939: ("iel-jarlibro-1939", 171, 291, "1939-03-14", "Tiu ĉi Adresaro estas ordigita ĝis la 14a de Marto 1939"),
       1945: ("iel-jarlibro-1945", 65, 124, "1945-03-31", "Tiu ĉi Adresaro estas ordigita ĝis la 31a de Marto 1945"),
       1946: ("iel-jarlibro-1946-i", 58, 161, "1946-02-28", "Tiu ĉi Adresaro estas ordigita ĝis la 28a de Februaro 1946")}
# CUPEL 33a, UEA'S YEARBOOKS 1947–1964, PART I (`--set c33a`; 2026-12-20, Garak, on Ezri's hand-over; the plan is Miles's
# intake, dowse/uea-jarlibro-1947-1964/INTAKE-2026-12-19.md): the delegates' address book again, in a layout of its own, so
# read by a parser of its own (parse33), the Oficiala's and cupel 32's paths untouched. A country's heading in capitals
# («ARGENTINO», also the page's running head), then its towns in alphabetical order, «Comodoro Rivadavia (Chubut). 10,000.»,
# about one in ten with no bracket («Cordoba. 350,000.»), a few with no population («Valls (Tarragona).») or neither
# («Milano.»), the German ones with a postal number («Köln (22c) (Nordrhein-Westfalen).», «3210 Elze / Han. (…)»); then
# «D: / VD: / FD (field): / JD: / EO: / EG:» lines, the names in small letters, wrapped lines, and «La D.», «La VD.» for a
# person already printed in the town. Full-page and half-page advertisements stand between. The pages are the first and the
# last with role lines; each volume is dated by its own note «Tiu ĉi Adresaro estas ordigita ĝis …», read on the page
C33A = {1947: ("UEA-Jarlibro-1947-I", 69, 219, "1947-03-31", "Tiu ĉi Adresaro estas ordigita ĝis la 31a de Marto 1947"),
        1948: ("UEA-Jarlibro-1948-I", 65, 216, "1948-02-28", "Tiu ĉi Adresaro estas ordigita ĝis la 28a de Februaro 1948"),
        1949: ("UEA-Jarlibro-1949-I", 74, 212, "1949-01-31", "Tiu ĉi Adresaro estas ordigita ĝis la 31a de Januaro 1949"),
        1950: ("UEA-Jarlibro-1950-I", 93, 217, "1950-01-31", "Tiu ĉi Adresaro estas ordigita ĝis la 31a de Januaro 1950"),
        1951: ("UEA-Jarlibro-1951-I", 97, 229, "1950-11-30", "Tiu ĉi Adresaro estas ordigita ĝis la 30a de Novembro, 1950"),
        1952: ("UEA-Jarlibro-1952-I", 101, 232, "1951-11-30", "Tiu ĉi Adresaro estas ordigita ĝis la 30a de Novembro, 1951"),
        1953: ("UEA-Jarlibro-1953", 100, 239, "1952-11-30", "Tiu ĉi Adresaro estas ordigita ĝis la 30a de Novembro, 1952"),
        1954: ("UEA-Jarlibro-1954-I", 103, 257, "1953-11-30", "Tiu ĉi Adresaro estas ordigita ĝis la 30a de Novembro, 1953"),
        1955: ("UEA-Jarlibro-1955-I", 112, 277, "1954-11-30", "Tiu ĉi Adresaro estas ordigita ĝis la 30a de Novembro, 1954"),
        1956: ("UEA-Jarlibro-1956-I", 88, 274, "1956-02-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 Februaro 1956"),
        1957: ("UEA-Jarlibro-1957-I", 100, 292, "1956-11-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 Novembro 1956"),
        1958: ("UEA-Jarlibro-1958-I", 132, 340, "1957-12-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 decembro 1957"),
        1959: ("UEA-Jarlibro-1959-I", 201, 455, "1958-12-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 decembro 1958"),
        1960: ("UEA-Jarlibro-1960-I", 138, 380, "1959-12-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 decembro 1959"),
        1961: ("UEA-Jarlibro-1961-I", 154, 413, "1961-03-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 marto 1961"),
        1962: ("UEA-Jarlibro-1962-I", 164, 416, "1962-03-15", "Tiu ĉi Adresaro estas ordigita ĝis la 15 marto 1962"),
        1963: ("UEA-Jarlibro-1963-I", 171, 425, "1963-03-07", "Tiu ĉi Adresaro estas ordigita ĝis la 7 marto 1963"),
        1964: ("UEA-Jarlibro-1964-I", 184, 452, "1964-03-26", "Tiu ĉi Adresaro estas ordigita ĝis la 26 mar 64")}
# the countries the volumes print as headings (the survey of their lines in capitals, 2026-12-20), as printed
COUNTRIES33 = """Acoro;Acoroj;Alĝerio;Andoro;Angolo;Argentino;Aŭstralio;Aŭstrujo;Belga Kongo;Belgujo;Birmo;Bolivio;Borneo;Brazilo;Britujo;Bulgarujo;
Cejlono;Ĉeĥoslovakujo;Ĉilio;Ĉinujo;Danlando;Danujo;Egiptujo;Ekvadoro;Etiopio;Filipinoj;Finnlando;Formozo;Franca Ekvatora Afriko;Francujo;Gabon;Gabono;Gano;
Germanujo;Germana Federacia Respubliko;Germana Demokrata Respubliko;Gibraltaro;Grekujo;Gvatemalo;Havajo;Hindujo;Hispanujo;Hongkongo;Hungarujo;
Indonezio;Irako;Irano;Irlando;Islando;Israelo;Italujo;Izraelo;Jamaiko;Japanujo;Jugoslavio;Jugoslavujo;Kameruno;Kanado;Kanariaj Insuloj;Kenjo;Kipro;
Kolombio;Kongo;Kongo Belga;Koreo;Koreujo;Kosta Riko;Kubo;Kuvajto;Libano;Libio;Liĥtenŝtejno;Lihtensteno;Luksemburgo;Madagaskaro;Madejro;Malajo;Malto;
Maroko;Meksikio;Meksiko;Monako;Mozambiko;Nederlando;Nepalo;Nigerio;Norvegujo;Nova Kaledonio;Nov-Zelando;Orienta Germanujo;Pakistano;Palestino;Peruo;Pollando;
Polinezio Franca;Polujo;Portugala Orienta Afriko;Portugalujo;Rodezio;Rumanujo;Saarlando;Sarlando;Siamo;Sieraleono;Singapuro;Sirio;Soveta Unio;Sovet-Unio;Sud-Afriko;Surinamo;Svedujo;
Svislando;Svisujo;Tajlando;Thailand;Tanganjiko;Trinidado;Tunizio;Turkujo;Ugando;Un. Araba Respubliko;Urugvajo;Usono;Venezuelo;Vjetnamo""".replace("\n", "").split(";")
# CUPEL 33b, THE SAME ADDRESS BOOK 1965–1974 (`--set c33b`; 2026-12-22, Garak; the intake, dowse/uea-jarlibro-1946-1974/INTAKE-33B-2026-12-22.md): 33a's
# parser, its 18 volumes read beside these ten for the towns and countries. New here: a postal prefix before the town, from 1966 («D-6140 Bensheim
# (Hessen). 25.000.», «F-16-Aigre», «DK 7000 Fredericia», «S-732 00 Arboga»; the Italian «I-» often read «1-»); the population spaced and with no stop, from
# 1970 («Teresina (Piaui) 145 000»); a country's heading in small letters, from 1971 («Brazilo»). 1965 IS A THIRD LOST in the library's own PDF (Miles,
# 2026-12-22 21:30): neither a country nor a town is carried over an empty frame or a jump in the printed numbers
C33B = {1965: ("UEA-Jarlibro-1965-I", 182, 453, "1964-12-18", "Tiu ĉi Adresaro estas ordigita ĝis la 18 dec. 64"),
        1966: ("UEA-Jarlibro-1966-I", 172, 471, "1966-02-18", "Tiu ĉi Adresaro estas ordigita ĝis la 18 feb. 1966"),
        1967: ("UEA-Jarlibro-1967-I", 138, 418, "1966-10-21", "Tiu ĉi Adresaro estas ordigita ĝis la 21 okt. 1966"),
        1968: ("UEA-Jarlibro-1968-I", 120, 399, "1967-10-27", "Tiu ĉi Adresaro estas ordigita ĝis la 27 okt. 1967"),
        1969: ("UEA-Jarlibro-1969-I", 108, 416, "1968-11-27", "Tiu ĉi Listo estas ordigita ĝis la 27 nov. 1968"),
        1970: ("UEA-Jarlibro-1970-I", 89, 371, "1969-10-31", "Tiu ĉi Listo estas ordigita ĝis la 31 okt. 1969"),
        1971: ("UEA-Jarlibro-1971-I", 29, 313, "1970-10-01", "Korektita ĝis la 1-a de oktobro 1970"),
        1972: ("UEA-Jarlibro-1972-I", 28, 311, "1971-10-30", "Korektita ĝis la 30-a de oktobro 1971"),
        1973: ("UEA-Jarlibro-1973-I", 27, 345, "1973", "la listo de la delegitoj de la Jarlibro 1973, sen dato de ordigo"),
        1974: ("UEA-Jarlibro-1974-I", 27, 329, "1974", "la listo de la delegitoj de la Jarlibro 1974, sen dato de ordigo")}
# THE SUPPLEMENTS TO PART I (1946–1949, part II: «Aldonoj kaj ŝanĝoj post apero de la unua parto»): 33a's form, the town and its role often on one line
# («Tucuman. D: vakas.»), and news among the persons («vakas», «mortis», «translokiĝis», «nova adreso: …»), kept apart in NEWS33: no person of its own
_SUPQ = "Aldonoj kaj ŝanĝoj post apero de la unua parto de la Jarlibro "
C33B.update({1946: ("UEA-Jarlibro-1946-II", 11, 44, "1946", _SUPQ + "1946"), 1947: ("UEA-Jarlibro-1947-II", 13, 34, "1947", _SUPQ + "1947"),
             1948: ("UEA-Jarlibro-1948-II", 11, 25, "1948", _SUPQ + "1948"), 1949: ("UEA-Jarlibro-1949-II", 10, 22, "1949", _SUPQ + "1949")})
C33B = dict(sorted(C33B.items())); NEWS33 = {}
_R = r"(?:\.?D|[VFJZEKHI]\s?\.?\s?D)"
SUPSPLIT = re.compile(r"^(?P<t>\W{0,4}(?:[^\s(]{1,2}\s)?[A-ZÀ-ŽĈĜĤĴŜŬ][^:;]{1,60}?)(?:(?<=[.)])\W{0,3}\s+\W{0,2}|\s+:)(?=" + _R + r"\W{0,3}\s?(?:kaj\b|\(|[,:;(]|c:|translo))")
SUPKAJ = re.compile(r"^(\W{0,3})(D|VD)\W{0,3}\s?kaj\s+((?:FD|VD)\s*(?:\([^)]*\)?)?)\s*[.:]?\s*(.*)$")
NEWSRX = re.compile(r"(?i)^\W*(?:⟦(?P<also>[^⟧]*)⟧)?\W*(?P<w>v\s?akas|translo\w+|nova\W{0,3}(?:adreso|tel\w*(?:-numero)?)|adreso(?=\s*:)|tel(?=\W))|(?P<m>\bmortis\b|\bne plu estas\b)")
def sup33(seq):
    out = []
    for p, n, s in seq:
        s = re.sub(r"^(\W?\s?)\$(?=[a-z])", r"\1Ŝ", s); s = re.sub(r"^(\W*(?:[^\s(]{1,2}\s)?[A-ZÀ-ŽŜ][^,:;\d]{1,45}[a-zà-ž)])\.(?:[^\w(]|\s[A-Za-z]{1,2}(?=\W|$))*$", r"\1.", s)                       # «$ibenik», «Sŝo Paulo. i», «Halden. :»
        s = re.sub(r"^(\W*[A-ZÀ-Ž][^():]{2,40}\([^():\d]{2,40}?)\.\s*(\d[\d,. ]*)\W*$", r"\1). \2.", s)                                         # «Felixdorf/Südbahn (Wr. Neustadt. 2,500.»
        s = re.sub(r"^(\W*[A-ZÀ-Ž][^():]{2,40}\([^()]{2,40}\)\.\s*\d[\d,.]*\d\.)\s[^:]*$", r"\1", s)                                       # «Jabbeke (West-Vlaanderen). 3,500. Lic la La»
        h = re.match(r"^(\S.{1,30}?)\s+([A-ZĈĜĤĴŜŬ]{5,}(?:-[A-ZĈĜĤĴŜŬ]{4,})?)\W*$", s)
        if h and not h[1].isupper() and country33(h[2]):                                                                                                # «Barcelona. HISPANUJO», «Ben FRANCUJO»
            out.append((p, n, h[2]))
            if not h[1].endswith("."): out.append((p, n, "§?")); continue                                                                             # a town misread: its people are held
            s = "§" + h[1]
        s = re.sub(r"^(\W{0,3}V?D)(?:-\s|°)(?=[A-ZÀ-ŽĴ])", r"\1: ", s)                                                                        # «D- Ĵeko Kirilov», «VD°C.Y.Chow»
        if out and re.search(r"^[^:]*[).]\s*(?:[\d,. ]+)?\W*$", out[-1][2]) and len(out[-1][2]) < 60 and "," not in re.sub(r"\d,\d", "", out[-1][2]) and town33(out[-1][2]) and re.match(r"^\W{0,3}(?:[SF]-ino\s|D-ro\s)?(?:[A-ZÀ-Ž]\.\s?|[A-ZÀ-Ž][a-zà-ž]+\s){1,3}[A-ZÀ-Ž][\w-]+,\s[a-zĉĝĥĵŝŭ]+(?:isto|istino|ero|oro|anto|o),", s): s = "D: " + re.sub(r"^\W+", "", s)   # the role letter lost after a town line
        m = SUPSPLIT.match(s) if not s.startswith("§") else None; parts = ["§" + m.group("t").rstrip(" :") + ("" if m.group("t").rstrip().endswith((".", ")")) else "."), s[m.end():]] if m else [s]
        x = parts[-1]
        x = re.sub(r"^(\W{0,3}(?:V|F)?D)\W{0,2}c?\s*[:;]{1,2}\s*(?=vakas|nova|translo)", r"\1: ", x)            # «D(: vakas», «Dc: vakas», «D:: vakas»
        x = re.sub(r"^(\W{0,3}[A-Z]D\s?)[(,]\s?([^():]{3,60}?)\)?\s*[:;]\s*(?=vakas|nova|translo)", r"\1(\2): ", x)   # «HD, Historio): vakas», «FD (Junularo: vakas»
        x = re.sub(r"^(\W{0,3}(?:V|F)?D)\.?\s+(?=translo)", r"\1: ", x)
        k = SUPKAJ.match(x)
        if k and NEWSRX.match(k[4]): x = f"{k[1]}{k[2]}: ⟦{k[3].strip()}⟧ {k[4]}"
        x = re.sub(r"^:\s+(?=(?:[SF]-ino |D-ro )?[A-ZÀ-Ž](?:\.|[a-zà-ž]+ ))", "D: ", x)                                   # «: B. Ostropolski, …», the letter lost
        parts[-1] = x; out += [(p, n, y) for y in parts]
    return out
DEATHS33 = {(1946, 13, 431): ("byatt", "H. Byatt", "VD: H. Byatt mortis.")}   # the supplements' one death, ruled a line (Ezri, 2026-12-22 22:05); no line of «vakas», a new address, a move or a telephone
PART1_33 = {}
def part1_33(year):
    """{(town, code): [(name, rest, joined?)]} of the same year's part I, from the landed run (cupel 32's for 1946, 33a's for 1947–1949)."""
    if year not in PART1_33:
        g = PART1_33[year] = collections.defaultdict(list); f = ("uea-jarlibro-1920-1946", "delegitoj-2026-12-22c32t.tsv") if year == 1946 else ("uea-jarlibro-1947-1964", "delegitoj-2026-12-22c33aj.tsv"); csv.field_size_limit(10**9)
        for r in csv.DictReader(open(os.path.join(G, "dowse", *f), encoding="utf-8"), delimiter="\t"):
            if int(r["year"]) == year: g[(fold33(r["town"]), r["code"])].append((r["name as printed"], r["the rest"], r["verdict"], r["pdf"], r["line"]))
    return PART1_33[year]
def late_name33(t, key, code):
    """An entry of 1965–1974: a field left before the name («(fotografio): la D.»), titles in small letters («d-ro», «s-ino», from 1972), the degrees
    («MUDr.», «Mgr.», «Lic.»), the comma before the trade read as a stop or not at all, the telephone («; tel. …», in small letters)."""
    m = re.match(r"^\W*\(([^()]{3,80})\)\s*[:;]\s*(?=\S)", t)
    if m and code == "FD": FIELD[key] = (FIELD.get(key, "") + "; " + m[1]).strip("; "); t = t[m.end():]
    t = re.sub(r"[\s.,;:(]*\b[tT]e[lI1]\b\s?[.:;,]?\s*(?=[(\d]).*$|[\s.,;:(]*\btel\b\s?[.:;].*$", ".", t).strip()
    t = re.sub(r"^((?:[^\W\d_]{2,5}\.\s?)*)([sfdSFD])-?((?:r)?ino|ro)\b(?=\s)", lambda k: k[1] + k[2].upper() + "-" + ("rino" if k[2] in "dD" and k[3] == "ino" else k[3]), t)
    t = re.sub(r"^((?:[SF]-ino\s+|S-ro\s+)?)([dD])-?(rino|ro)\b(?=\s)", lambda k: k[1] + "D-" + k[3], t)
    t = re.sub(r"^((?:[SF]-ino\s+|S-ro\s+)?(?:D-r(?:in)?o\s+)?)(?:(?:MUDr|JUDr|PhDr|RNDr|PhMr|Mgr|Mag|Lic|Dipl|Kav|rer|pol|phil|nat|med|jur|theol|[Ii]ng|[Ii]nĝ|[Pp]rof)\b\s?[.,]\s*|Dr\.\s+(?=(?:rer|phil|med|jur|theol|nat)\b))+", r"\1", t)
    t = re.sub(r"^([dD]-?ro)\s", "D-ro ", t)
    c = t.find(","); head, tail = (t[:c], t[c:]) if c > 0 else (t, "")
    m = re.match(r"^((?:\S+\s+)+[A-ZÀ-ŽĈĜĤĴŜŬ][\wà-ž'’$£&-]{3,})\.\s+(?=[A-Za-zĉĝĥĵŝŭ]\w{3,})", head)                      # «Jacky Dumas. kuracisto»
    if m: head = m[1] + ", " + head[m.end():]
    else:
        m = re.match(r"^((?:\S+\s+)+?[^\s,]*[\wà-ž.)])\s+(?=(?:[a-zĉĝĥĵŝŭ-]{3,}\s)?(?:[a-zĉĝĥĵŝŭ]+-)?[a-zĉĝĥĵŝŭ]*(?:istin?o|estrin?o|profesorin?o|emeritin?o|studentin?o|inĝenierin?o|direktorin?o|sekretariin?o|advokat(?:in)?o|docentin?o|oficiro|pastro|redaktorin?o)\b)", head)
        if m and re.search(r"[A-ZÀ-Ž]", m[1]) and not m[1].split()[-1][:1].islower(): head = m[1] + ", " + head[m.end():]
    return (head + tail).strip()
SAMEDOOR33 = set()
def series33(years):
    """THE TOWN AGAINST THE PERSON'S OTHER YEARS (Ezri, 2026-12-22 21:41: hold them at the run): the same surname at the same street and number in two other years
    or more, 1960–1974, most of which print another town: the row stands under a town line misread or missed. Held «la urbo dubas»."""
    import difflib
    f = lambda s: re.sub(r"[^a-z0-9 ]", "", ("".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))).lower().replace("ø", "o").replace("ł", "l").replace("ß", "ss"))
    K = collections.defaultdict(list); memo = {}
    def sim(a, b):
        if (a, b) not in memo: x, y = f(a), f(b); memo[(a, b)] = x.replace(" ", "")[:4] == y.replace(" ", "")[:4] or x in y or y in x or difflib.SequenceMatcher(None, x, y).ratio() > 0.7
        return memo[(a, b)]
    for y, v in [(y, parse33(*C33A[y][:3])[0]) for y in C33A if y >= 1960] + [(y, PARSED[y][0]) for y in years if y >= 1965]:
        for r in v:
            if not r[2] or r[4] in ("ĈD", "VĈD"): continue
            q = re.split(r",\s*", r[5]); nm = f(q[0]).split(); ad = next((f(x) for x in q[1:] if re.search(r"\d", x) and re.search(r"[a-zA-Z]{4}", x)), "")
            m = re.search(r"([a-z]{5})[a-z]* ?.*?(\d{1,4})", ad) or re.search(r"(\d{1,4}).*?([a-z]{5})", ad)
            if nm and m: K[(nm[-1][:5], tuple(sorted(m.groups())))].append((y, r[0], r[1], r[2]))
    for v in K.values():
        if len({x[0] for x in v}) < 3: continue
        for x in v:
            o = [z for z in v if z[0] != x[0]]
            if x[0] >= 1965 and len({z[0] for z in o}) >= 2 and sum(not sim(z[3], x[3]) for z in o) >= 0.7 * len(o): DOUBT33.setdefault((VOLS[x[0]][0], x[1], x[2]), x[3]); SAMEDOOR33.add((x[0], x[1], x[2]))
    CNT33["rows held: the town against the person's other years"] = len(SAMEDOOR33)
JUMP33 = set()   # the jumps in the printed numbers within 1965’s address book all fall at an empty frame (folios read, PDF 182–463)
_PRE = re.compile(r"^(\W{0,4})(?:\w{1,2}[\s,.]+(?=\S{1,3}[-–—\s]\s?\d))?(?:[A-Z]{1,3}|[1l])\s?[-–—. ]\s?\d{1,6}(?:\s\d{2}(?=\s))?\s?[-–—. ]\s?(?=(?:[ld]['’])?[A-ZÀ-ŽĈĜĤĴŜŬ])")
_POPB = re.compile(r"(?<=[\w)’\]])[\s.,:;]*[\s.](\d{1,4}(?:[ .,]\s?\d{3}){1,2}|\d{2,7})(?:(?<=000)[1-9](?!\d))?(?=P?(?:\W|\b[A-Z\d]\b){0,6}$)")
def pop33(x): n = re.sub(r"\D", "", x); return f"{int(n):,}".replace(",", ".") if n else x   # «2500 000», «1300000», «450 000» → the points of the years before
def late33(s, year):
    """A town line of 1965–1974 in the form of the years before: the postal prefix off, a stop before the population."""
    if year < 1965 or "(" not in s and not re.search(r"\d\W{0,4}(?:P|\b\w\b)?\W{0,3}$", s) or ROLE33.match(s) and ROLE33.match(s)["col"]: return s
    r = (_PRE.sub(r"\1", s, 1) if year >= 1966 else s); r = re.sub(r"(?<=[\s)])[Il|?!]{1,2}(?=\s\d{3}\s\d{3}\b)", "1", r); r = re.sub(r"\s*\((?:ink|kun|sen)\w*\.?\s[^()]*\)", "", r); r = re.sub(r"(?<=\d)\s\((?=\d{3}\b)", " ", r); r = re.sub(r"^(\W{0,4})\d{4}\s(?=[A-ZÀ-Ž][\w -]+\s\d[\d., ]+\W*$)", r"\1", r); pre = r != s; r = re.sub(r"\(([^()\d]{3,}?)[ .,]+\d{4,6}\s?\)", r"(\1)", r)   # «Orlando (Florida 32811). 100.000.»
    if not re.search(r"(?i)\b(?:tel|str|rue|via|box|p\.?\s?k)\b", r):
        m = _POPB.search(r)
        if m and "(" not in r and not pre and re.fullmatch(r"\d{2,4}", m[1]): return s   # «Topolova 2916,», «Velazco 1577.», an address
        if m and (pre or "(" in r or re.fullmatch(r"\W*(?:[a-zà-ž]{1,2}\s)?[A-ZÀ-ŽĈĜĤĴŜŬ][^\d:;,]{1,40}", r[:m.start()])): r = r[:m.start()].rstrip(" .,:;") + ". " + pop33(m[1]) + "."
    return r
SMALL33 = {}
def small33(s, year):
    """A country's heading in small letters (1971–1974): the whole line one of the countries' names."""
    if year < 1971: return ""
    if not SMALL33: SMALL33.update({fold33(c): c for c in COUNTRIES33})
    x = re.sub(r"^(?:\W|\b\w\b)+|(?:\W|\b\w\b)+$", "", s)
    return SMALL33.get(fold33(x), "") if re.fullmatch(r"[A-ZĈĜĤĴŜŬ][\wĉĝĥĵŝŭ.-]+(?: [\wĈĉĝĥĵŝŭ.-]+){0,3}", x) else ""
SET = next((x for x in ("c32", "c33a", "c33b") if "--set" in sys.argv and sys.argv[sys.argv.index("--set") + 1:][:1] == [x]), "oficiala")
if SET == "c32":
    VOLS, D = C32, os.path.join(G, "dowse", "uea-jarlibro-1920-1946")
    PROSERX = re.compile(r"\b(?:uea|iel)-jarlibro-19(?:[2-3]\d|45|46)\b")
if SET == "c33a":
    VOLS, D = C33A, os.path.join(G, "dowse", "uea-jarlibro-1947-1964")
    PROSERX = re.compile(r"\buea-jarlibro-19(?:4[7-9]|5\d|6[0-4])\b")
if SET == "c33b":
    VOLS, D = C33B, os.path.join(G, "dowse", "uea-jarlibro-1946-1974")
    PROSERX = re.compile(r"\b(?:uea-jarlibro-19(?:6[5-9]|7[0-4])|(?:uea|iel)-jarlibro-194[6-9]-ii)\b")
LATE = SET in ("c33a", "c33b"); BOTH33 = {**C33A, **{y if y >= 1965 else y + 0.5: v for y, v in C33B.items()}} if SET == "c33b" else C33A   # 33b's towns are held to 33a's too
# ITS OWN LINES NEVER BEAR OUT ITS JOINS, THE READERS' DO (Ezri, 2026-12-20: ruled on 2026-12-20 that they are to count as evidence, and that only the lines written by the directory tools themselves are to be hidden):
# from 2026-12-15 every line citing one of these volumes was hidden, the prose readers' too (Johann Tichawski, Plebiscytowa 25, Katowice). A tool's
# line carries «⟦identigo: …, laŭ … en la profilo⟧», a reader's never. DH reads the profiles as before, so that a join only a prose line bears out is known
class ToolLines:
    def __init__(self, rx): self.rx = rx
    def search(self, l): return "en la profilo⟧" in l and self.rx.search(l)
DH = None
if SET != "oficiala":
    DX.SELF = ToolLines(PROSERX)
    _sh = importlib.util.spec_from_file_location("dxh", os.path.join(ROOT, "tools", "directory-extract.py")); DH = importlib.util.module_from_spec(_sh); _sh.loader.exec_module(DH); DH.SELF = PROSERX
def org(year):
    return "I. E. L." if SET == "c32" and year >= 1937 or SET == "c33b" and year == 1946 else "U. E. A."
# c32's own lines: a note on the town in square brackets (from 1923, perhaps over two lines), a note in round brackets
# («(Ĉefdelegito de la Teritorio Sudorienta Francio.)»), the group's «EG:» line, a field delegate «FD (Komerco):», a
# district before the name («D: (5a kvartalaro): …»)
GLOSS = re.compile(r"^\W{0,2}\[")
PNOTE = re.compile(r"^\W{0,2}\((?![\d]+a\s+kvartal)[^)]*\)?\.?\s*$")
EGRX = re.compile(r"^\W{0,3}E\s?[GC6]\s*[.:;]")
FDRX = re.compile(r"^\W{0,3}F\s?D\s*(?:\((?P<field>[^)]{2,40})\))?\s*[.'’)\"»-]{0,3}\s*[:;]{1,2}\s*(?P<rest>.{3,})$")
CDRX = re.compile(r"^\W{0,3}[ĈC]\s?D\s*[.'’)\"»-]{0,3}\s*[:;]{1,2}\s*(?P<rest>.{3,})$")
DISTRICT = re.compile(r"^\(\s*(\d+)\s*a\s+kvartalaro\s*\)\s*[:;]?\s*")
# the district between the code and its colon («D (2a kvartalaro): …», «D (Wood Green): …»), and the vice-chief
# delegate «VĈD:» (read «VCD»): the sample of the parse's unknown lines, 2026-12-15 16:0x
DROLE = re.compile(r"^\W{0,3}(?P<code>V\s?[ĈC]\s?D|[ĈC]\s?D|VD|SD|D)\s*\((?P<district>[^)]{1,40})\)\s*[.'’)\"»-]{0,3}\s*[:;]{1,2}\s*(?P<rest>.{3,})$")
VCDRX = re.compile(r"^\W{0,3}V\s?[ĈC]\s?D\s*[.'’)\"»-]{0,3}\s*[:;]{1,2}\s*(?P<rest>.{3,})$")
# the same with its colon lost («D (Turismo kaj hoteloj) Marcel Denry, inĝeniero», 1929 PDF 207): read as a town «D»
# before the town mend of 2026-12-15, and every Paris delegate after it filed under «D»
DROLE2 = re.compile(r"^\W{0,3}(?P<code>V\s?[ĈC]\s?D|[ĈC]\s?D|VD|SD|FD|D)\s*\((?P<district>[^)]{1,40})\)\s+(?P<rest>(?:[FS]-?ino\s+|S-?ro\s+|D-?ro\s+|Dro\s+|Prof\.?\s+)?[A-ZÀ-Ž].{3,})$")
# THE TOWN MEND (2026-12-15, the editor): from 1928 the note on a town is prose run under it, and a note
# line with a bracket in it, or an address run on with one, read as a town line, and the persons after it went under
# that «town» («La metropolo Wien konsistas el 21 distriktoj», «Muzeoj. Galerio. Industrio», «Ne venigu Delegiton tiel
# frumatene», «Carneiro 351», «Distrikto 1», «D»: 509 such towns, 1,366 person lines in the run c32c). Such a line is no
# town, and the town is cleared, as for a town line not read: the town before is no safer (tried first: Wien's persons
# went to Wels, Paris's to «El», Praha's to Prachatice, the big cities' own town lines being lost in their notes). A
# person under a cleared town takes a town only from their own address (town_from_address, after the parse)
EOFUNC = set("kaj estas estis el kiu kiuj tiu tiuj ne pri oni sed tiel ĉiu ĉiuj nia sia ankaŭ jam nur ĉe post".split())
LOWOK = set("apud bei pres près sous sotto upon near nad pod unter ober über poŝto posto poŝta pošta".split())
def not_a_town(town):
    w = re.sub(r"\W", "", town)
    if len(w) < 3 or re.match(r"(?i)distrikto\b", town): return True
    if re.search(r"[a-zà-ž]{5,}\.\s+[A-ZÀ-Ž]", town): return True                     # a sentence ends inside it (not «Slav. Brod»)
    ws = town.split()
    # (DO2, 2026-12-17 20:5x, Ezri: a note's line read as a town, «Kongreso de Esperanto 1913» (Bern 1932-1934),
    # «Esperanto-Fako de la Leipzig-a Foiro» (1924-1926): a «town» of several words naming Esperanto is none; c32 only)
    if SET == "c32" and len(ws) >= 2 and re.search(r"(?i)esperant", town): return True
    # a house number with a comma, a street or several words: an address («Stamatiadis, Str. Rodou 21», «IV., Wiedner
    # Hauptstrasse 24»); a figure after one or two plain words is a stray («Trzebinia 2», «Toronto 4»), stripped by the caller
    if re.search(r"(?<![A-Za-zÀ-ž])\d+(?![A-Za-zÀ-ž])", town) and ("," in town or len(ws) >= 4
            or re.search(r"(?i)\b(?:str|strasse|rue|road|street|via|calle|ul|utca|gasse|weg|platz|no)\b", town)): return True
    if re.search(r"(?<![A-Za-zÀ-ž])\d+\s*a\b", town): return True                       # «2a etago», a floor
    if re.match(r"^(?:Dr\.?\s|Dro\s|S-r|F-in|Rua\s|Str\.)", town): return True           # a title or a street opens it
    if re.match(r"^[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]{3,}(?:as|is|os|us)\s+(?:la|ke|pri|al)\s", town): return True   # a verb opens it (not «Cuevas de Vera»)
    low = [x for x in ws if x.islower() and len(x) >= 4 and x not in LOWOK]
    return len(low) + sum(x.lower() in EOFUNC for x in ws) >= 2
FIELD = {}   # (item, pdf, line) → an FD's field, as printed
# THE PAGES THE RE-CUT LEFT RUN TOGETHER (the accuracy check of 2026-11-01, lines 3, 4 and 24: Smiley's address took the
# next town line «Arĥangelsk (Rusujo …)», Stanyan's the delegate of Münster): the cut at the gutter kept 39 of 1913's
# pages and 38 of 1914's (RN-2026-10-29-53, -54), and the others still read across both columns. A delegates' column runs
# about 40 characters a line; a page with more than 12% of its lines over 75 characters is held whole (1913 PDF 60, 64;
# 1914 PDF 61, 62, 75, 82, 85 score 0.16–0.54, every other page 0.09 or less), and its last town is not carried on
MIXED = 0.12

def mixed(lines):
    ls = [l for _n, l in lines if len(l.strip()) >= 20]
    return bool(ls) and sum(len(l) > 75 for l in ls) / len(ls) > MIXED

def mixed_pages(item, a, b):
    pages = DX.page_lines(item)
    return {p for p in range(a, b + 1) if mixed(pages.get(p, []))}

# the town line, its brackets as the OCR leaves them (the first run, 2026-10-29: «Bath (Anglujo, Wilts..», «Bendzin
# (Rusujo, Polujo".», «Biel (Bienne! (Svisujo).», «Funchal [Madeira] ; (Portugalujo).»), and a person's line run on to it
# («Annonay (Francujo, Ardeche).D : G. Grimaud, …»)
TOWN = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-Ž][^():;]{1,45}?)\s*[(\[]\s*(?P<where>[^:;]{2,70}?)\s*[)\].!\"”'’,]*\s*[.,]?\s*(?:[\d.,]{4,}\.?)?\s*(?:\[\d+\])?\W{0,3}(?P<run>(?:VD|SD|D)\s*\.?\s*[:;].*)?$")
# the re-cut 1913–1914 (2026-10-29): the opening bracket misread («Châtellerault |l'rancujo, Vienne).», «Hildesheim
# “Germanujo, Hannover), 55,000.»), the country word kept
TOWN3 = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-Ž][\wÀ-ž'’. -]{1,40}?)\s*[|{(\[“\"„]\s*l?'?(?P<where>[^:;\d()]*?(?:ujo|io|ono|ando|Ameriko)\b[^:;\d()]{0,50}?)\s*[)\]]\.?$")
# a population after the bracket («…, Hannover), 55,000.», «…, Piotr. gub.), 296,00.»), left out before the town is read
POPTAIL = re.compile(r"(?<=[)\]])\s*[,.]?\s*\d[\d.,]{2,}\.?\s*$")
# any line with a country word and a closing bracket that no town pattern read: the town is cleared
COUNTRYISH = re.compile(r"[A-Za-zÀ-ž](?:ujo|lando|Usono)\b[^:]{0,40}[)\]]\.?\s*$")
# a line that should be a town line and is not read as one: the town is cleared, and the persons after it held, not
# filed under the town before (the first run: Bath's and Biel's persons would have gone to Barcelona's and Bielefeld's)
TOWNISH = re.compile(r"^\W{0,3}[A-ZÀ-Ž][\wÀ-ž'’ .-]{2,40}[(\[]\s*[A-ZÀ-Ž]")
# a town line whose opening bracket the OCR lost («Hamburg Germanujo).», «Lodz Kusujo, Piotr. gub.).», «Rilsk “Rusujo,
# Kurska gub.).»): the town is what stands before the country, a word in -ujo, -io, -ando, -ono
TOWN2 = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-Ž][\wÀ-ž'’. -]{1,40}?)\s+[\"“'’]?(?P<where>[A-ZÀ-Ža-z][a-zà-ž]+(?:ujo|io|ando|ono)\b[^:;\d]{0,50})$")
# the population in brackets after it («(Granda Berlino : 3,703,000).», «[Seine : 3,849,000].») and a page number run on
# before it («— 97 Potsdam (…)»), left out before the town is read
# (not a bracket that opens with its country, «Le Havre (Francio, Seine Inf6rieure).», «La Rochelle (Francio, Charente-
# Inf6rieure).», «Mikkeli (Finnlando, Mikkelin 1.).»: an OCR digit there took the bracket, the town line was lost, and its
# persons went to the town before, Gasse under Legnago 1920, Meyer under L'Arbresle 1921, Lippa under Miesbach: the town
# mend, 2026-12-15. Tried first, a figure of three or more alone: then «(M 20)», «(Tel. 25)» ended an address that read as
# a town line, «Streel, 2a etago», «Grootemarkt»)
POP = re.compile(r"\s*[(\[](?!\s*[A-ZÀ-Ž][a-zà-ž]+(?:io|ujo|lando|ono|ko|ia)\s*[,)])[^()\[\]]*\d[^()\[\]]*[)\]]\.?\s*$")
PAGENO = re.compile(r"^[—=\-.\s]*\d{1,3}\s*[—=\-.]*\s+(?=[A-ZÀ-Ž][^:]*[(\[])")
# the role code before its colon, the OCR's marks between («D ':», «D) :», «D::», «D ;», «D-:»), and its misreadings
# («I) :», «/);», «Do:», «/J :», «P :» for D, «VI) :», «VO):», «VU:» for VD, «SO):», «SI):», «S D :», «Sp :» for SD);
# «». =» in 1911's key is the plain Delegito. A code is at most four marks, all of them from the misreadings seen
ROLE = re.compile(r"^\W{0,3}(?P<code>VD|SD|D|S\s?D|S\s?p|[DVSIJTPZ/7\[\])il1o'’.-]{1,4})\s*[.'’)\"»-]{0,3}\s*[:;]{1,2}\s*(?P<rest>[^:]{3,}.*)$")
ROLE2 = re.compile(r"^\W{0,3}(?P<code>VD|SD|Do)\s+(?P<rest>[A-ZÀ-Ž].+)$")
# «D : J. BLANC» read as «D.J. BLANC», «DA. ANDREEVSKI», «D . J. GULINSKI»: the code and the initial run together
ROLE3 = re.compile(r"^\W{0,3}D\s?\.?\s?(?P<ini>[A-Z])\.\s*(?P<rest>[A-ZÀ-Ž][\wÀ-ž'’-]{2,}.*)$")
OFFICE = re.compile(r"^\W{0,3}[EKHB1]\s*[.\-~]{0,3}\s*[O0]\b|^\W{0,3}[\"“”'’*]+\s*\d?\s*[:;]")
CONSULTAIL = re.compile(r"(?:(?<=[\s.])(?:[TKVJSLMG]|Ug|g)\s*\.(?=\s|$|[A-Z]))+\s*(?:\[\d+\])?\s*$|\s*\[\d+\]\s*$")
# an office in a society, printed where the occupation stands («sekretario N. S. E.»: the check of 2026-10-29, line 10)
SOCOFFICE = re.compile(r"^(?:prezidanto|vicprezidanto|sekretario|kasisto|direktoro|redaktoro)\b.*\b[A-Z]\.\s*[A-Z]\.")
BOX = re.compile(r"\b(?:P\.?\s?O\.?\s*Box|Box|G\.\s?P\.\s?O|Poŝtkesto|Caixa|Casilla|Apartado)\b", re.I)
ROLES = {"D": "delegito de U. E. A.", "DV": "delegito de U. E. A.", "VD": "vicdelegito de U. E. A.", "SD": "subdelegito de U. E. A."}

def code_of(c):
    c = re.sub(r"\s", "", c)
    return "VD" if c.startswith("V") else "SD" if c[:1] in "SZ" else "D"

def junk(s):
    """The consul letters («K. J. V. [21]», «K. VA J. M.g.»), the guide-sheet mark («g.»), the page numbers («— 54 —»,
    «= 44 =») and stray marks: no word of three letters or more."""
    return all(len(w) <= 2 for w in re.findall(r"[A-Za-zÀ-ž]+", s))

def clean(s):
    """The 1912 text's superscripts («D^ro», «S^ino», «C^o») and 1911's «®» as plain letters and a space."""
    return re.sub(r"\s+", " ", s.replace("^", "").replace("®", " ")).strip()

def occupation(r):
    """An occupation in Esperanto, as the lists print it after the name: in lower case, no figure or street word, its noun
    in -o in the first two words («kuracisto», «kolegia profesoro», «direktoro de lernejo en …»), a workplace in -ejo not
    («telegrafa oficejo»), a word in another language not («kammerkontoret»)."""
    r = r.strip(" .;:")
    ws = r.split()
    if not ws or not r[:1].islower() or re.search(r"\d", r) or DX.STREET.search(r) or len(ws) > 7: return False
    # (a postal direction is none, «poŝto restanta», poste restante: the repair round 2, 2026-11-19, the sample r3t)
    if re.match(r"(?i)po[ŝs]to\s+restant|poste\s+restante", r): return False
    return any(w.endswith("o") and not w.endswith("ejo") and len(w) >= 4 for w in ws[:2])

REF33, PRINT33, KNOWN33, CNT33 = {}, {}, None, collections.Counter()

def fold33(s): return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s.lower().replace("ß", "ss").replace("ł", "l").replace("ø", "o")).encode("ascii", "ignore").decode())
CFOLD33 = {}
for _c in COUNTRIES33: CFOLD33.setdefault(fold33(_c), _c)

def country33(s):
    """The country a line in capitals names, the first of several («NEDERLANDO. NORVEGUJO», a running head), or ''; the OCR's
    misreadings within one letter in seven («CEROSLOVAKUJO», «AGSTRUJO»)."""
    t = re.sub(r"(?<=[A-ZĈĜĤĴŜŬ]{4})\s*\([^()]{3,20}\).{0,4}$", "", s)     # «FINNLANDO (Suomio)», «GABONO (Ekv. Afr.)»
    t = re.sub(r"^\W+|\W+$", "", t)
    t = re.sub(r"^(?:\S{1,2}\s+)+(?=[A-ZĈĜĤĴŜŬ]{4})|(?<=[A-ZĈĜĤĴŜŬ]{3})(?:\s+\S{1,2})+$", "", t)
    if not re.fullmatch(r"[A-ZĈĜĤĴŜŬÄÖÜ][A-ZĈĜĤĴŜŬÄÖÜ ().,–—-]{3,60}", t): return ""
    for one in (t, re.split(r"[.,]\s+|\s+[–—]\s+|\s*\(", t)[0]):
        k = fold33(one)
        if k in CFOLD33: return CFOLD33[k]
    if len(k) >= 6:
        import difflib
        near = difflib.get_close_matches(k, CFOLD33, n=1, cutoff=0.86)
        if near: return CFOLD33[near[0]]
    return ""

# the role line: at most two scraps of margin before the code; the code with the OCR's letters on it («1D», «IFD», «ED
# (Filatelo)», «YD (…)»); the field in brackets, its bracket perhaps misread; the colon or semicolon
ROLE33 = re.compile(r"^\W{0,4}(?:[^\s(:;]{1,3}\s+){0,2}?[^\w\s]{0,3}(?P<code>[0-9A-ZĈĜĤĴŜŬ\]]{0,3}D|E\s?[O0G])(?![A-Za-zÀ-ž])\s?[.,'’“”\"»-]{0,2}\s?(?:[“\"']?\((?P<field>[^()]{1,90})\))?\s*[^\w\s:;(]{0,2}\s*(?P<col>[:;]{1,2})?\s*(?P<rest>\S.*)?$")
MIDROLE33 = re.compile(r"(?<=[^\s(]{3}\s)(?=(?:[VJ]?D\s?:|F\s?D\s?\([^()]{3,80}[)}]\s?:)\s*[A-ZÀ-Ž])")
ROLEDOT33 = re.compile(r"^\W{0,3}(?P<code>VD|D)[.,]\s*(?P<rest>(?:(?:[FS]-?ino|S-?ro|D-?ro|D-?rino|Prof\.|In[gĝ]\.)\s+|[A-ZÀ-Ž]\.\s*)+[A-ZÀ-Ž][\wà-ž'’-]+,.*)$")
CHIEF33 = re.compile(r"^\W{0,4}(?:\S{1,3}\s+)?(?P<vic>V[il1]c\W?)?[ĈC©GĜĉc]?[eé][fjĵ1l]\s?-?\s?[dD][eé][lI1]e[gq]i[tl]o\w?\b\s*[:;.]*\s*(?P<rest>.*)$")
OPENFIELD33 = re.compile(r"^\W{0,4}(?:\S{1,3}\s+)?[0-9A-ZĈĴŜŬ]{0,2}D\s?\.?\W{0,2}\([^()]{2,60}$")
REFRX33 = re.compile(r"^(?:La|LA|Sama|la|Ea|l[,.]a|[l1I](?=\s?V?D\b))\s?(?P<c>[ĈC]D|V\s?\.?\s?D|FD|JD|D)\b\W{0,2}(?:\(?(?P<more>[^)]*)\)?)?")
# a town line: the town, up to three brackets (a postal number, the region), the population; at most two scraps after it
_POP = r"\d[\d.,'’ ]{0,11}\d|\d{2,3}"
_TAIL = r"[\s.,;:|*\"“”'’„»=—–-]*(?:(?:[^\s(]{1,2}|[|\]\[)(]+)[\s.,|]*){0,3}$"
TOWNA33 = re.compile(r"^(?:(?P<post>\d{4})\s+)?(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ’'][^():;]{1,44}?)\s*[:.,]?\s*(?P<br>(?:[(\[{][^()]{1,60}[)\]}]?[\s.,:]*){1,3})(?P<pop>" + _POP + r")?" + _TAIL)
TOWNB33 = re.compile(r"^(?:(?P<post>\d{4})\s+)?(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ’'][^():;\d]{1,40}?)\s*[.,]\s*(?P<pop>" + _POP + r")" + _TAIL)
TOWNF33 = re.compile(r"^(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’/-]+(?:[ -][\wÀ-ž'’./-]+){0,3})\s*[.,]?[\s|]*$")
NOTTOWN33 = re.compile(r"(?i)\bT[eé][lI1]\b(?!\W{0,3}A[vw]iv)|telefono|\bBox\b|\bP\.?\s?[KO]\.|Postfach|\bP[ĉc]k|\b(?:str|strasse|straße|rue|road|street|via|calle|rua|avenue|avenid[ae]|av|boul|bd|platz|plein|laan|gatan|vej|ul|u|utca|corso|viale|piazza|casilla|caixa|apartado|no|n-ro)\b\.?|\b(?:kaj|estas|por|aŭ)\b")

# «Tel Aviv. 200,000.» is a town, not a telephone (Garak, 2026-12-22: its delegates stood under the town before in every volume of 1947–1964)
TELBOX33 = re.compile(r"(?i)\bT[eé][lI1]\b(?!\W{0,3}A[vw]iv)|telefono|\bBox\b|Postfach|\bP[ĉc]k|\b(?:str|strasse|straße)\b")

def lead33(s):
    """The margin's scraps before a town line left off: marks, and small letters or figures of three at most («oj Cordoba.»,
    «39 FD»), never a capital word («La Louviĉre», «De Bilt») nor a postal number of four figures."""
    s = re.sub(r"^[^\w’'(]+", "", s)
    while True:
        t = re.sub(r"^(?:[a-zà-žĉĝĥĵŝŭ]{1,3}|\d{1,3}|[^\w\s’']+)[.,;:)\]]*\s+(?=\S)", "", s)
        if t == s: return s
        s = t

def town33(s):
    """(town, region, population or '', form) of a town line, or None: form A with its bracket, B the population alone."""
    s = re.sub(r"\s*\bVidu\b.*$", "", lead33(s))
    s = re.sub(r"(?<=[A-Za-zÀ-žĉĝĥĵŝŭ])([0456])(?=[a-zà-ž ,.(]|$)", lambda k: {"4": "a", "0": "o", "5": "o", "6": "o"}[k.group(1)], s[:40]) + s[40:]   # «Gij6n», «Ub4», «Malm5»
    m = TOWNA33.match(s)
    if m:
        town, region, pop = m.group("town").strip(" .,:-"), "", (m.group("pop") or "").strip()
        for x in re.findall(r"[(\[{]([^()\[\]{}]*)", m.group("br")):
            x = x.strip(" .,")
            if re.fullmatch(r"[\d.,\s]{4,}", x) and not pop: pop = x                              # «Lobito (5.000)»
            elif re.fullmatch(r"\d{1,4}\s?-?\s?[a-zA-Z]?", x): continue                           # «(22c)», «(13-a)», «(6702)»
            elif not region: region = x
            elif len(x) > len(region): region = x                                                 # «(Donau) (13b) (Bayern)»
        if len(re.sub(r"\D", "", pop)) < 3: pop = ""
        town = re.sub(r"\s+\d{1,2}$|\.?\s+[C0]$", "", town)                                                   # «Richmond 8 (California)»
        if re.search(r"\d", town) or len(fold33(town)) < 2 or fold33(town) in ("fd", "vd", "jd", "eg", "eo") or (TELBOX33 if pop else NOTTOWN33).search(town) or (region and re.search(r"\d{3}", region)): return None
        return town, region, pop, "A"
    m = TOWNB33.match(s)
    if m and len(re.sub(r"\D", "", m.group("pop"))) >= 3 and not NOTTOWN33.search(m.group("town")) and len(fold33(m.group("town"))) >= 2:
        return m.group("town").strip(" .,"), "", m.group("pop").strip(), "B"
    return None

def known33():
    """The towns the 18 volumes print with a bracket and a population, folded: the same towns stand there year after year,
    so a doubtful town line («Milano.») is checked against them."""
    global KNOWN33
    if KNOWN33 is None:
        c = collections.Counter()
        for y, (it, a, b, _d, _q) in BOTH33.items():
            pl = DX.page_lines(it)
            for p in range(a, b + 1):
                for _n, l in pl.get(p, []):
                    l = late33(clean(l), y)
                    t = town33(clean(l)) if "(" in l and not ROLE33.match(clean(l)) else None
                    if t and t[2]: c[fold33(t[0])] += 1
                    elif y >= 1965 and "(" not in l and not ROLE33.match(l) and (t := town33(l)) and t[3] == "B" and re.fullmatch(r"\d{1,3}(?:\.\d{3})+", t[2]): c[fold33(t[0])] += 1   # «Oslo 450 000», never with a bracket
        KNOWN33 = c
    return KNOWN33

SAMEC33 = {"danlando": "danujo", "polujo": "pollando", "jugoslavio": "jugoslavujo", "israelo": "izraelo", "meksiko": "meksikio", "svisujo": "svislando",
           "koreujo": "koreo", "germanafederaciarespubliko": "germanujo", "orientagermanujo": "germanujo", "germanademokratarespubliko": "germanujo",
           "saarlando": "germanujo", "sarlando": "germanujo", "acoroj": "portugalujo", "madejro": "portugalujo", "kanariajinsuloj": "hispanujo", "sovetaunio": "sovetunio",
           "belgakongo": "kongobelga", "kongo": "kongobelga", "siamo": "tajlando", "thailand": "tajlando", "acoro": "portugalujo", "lihtensteno": "lihtenstejno", "gabon": "gabono", "francaekvatoraafriko": "gabono", "portugalaorientaafriko": "mozambiko"}
def samec33(c): return SAMEC33.get(fold33(c), fold33(c))

# THE SECOND PASS, TOWNS AND COUNTRIES (2026-12-20). The towns stand in alphabetical order under their country, and the same
# towns come year after year, with the same region, population and people; so what one page garbles the others settle.
# raw33 leaves, for each volume, its town lines in order (TOWNS33), each {t, r, pop, form, p, n, c (country), brk (a heading, a
# chief delegate's or a Peranto's line before it), rows}. VOTE33: the town (and the town with its region) → the countries of the
# volumes that print it; NAMES33: (country, town) → the persons its volumes name there.
RAW33, TOWNS33, VOTE33, VOTER33, NAMES33, SHOWN33, DOUBT33 = {}, {}, {}, {}, {}, {}, {}

def let33(t): return fold33(t)[:1]
def fits33(a, x, b): return (not a or let33(a) <= let33(x)) and (not b or let33(x) <= let33(b))
def like33(a, b, cut):
    import difflib
    return difflib.SequenceMatcher(None, fold33(a), fold33(b)).ratio() >= cut
def vols33(t, c): return VOTE33.get(fold33(t), {}).get(samec33(c), 0)

def tally33():
    VOTE33.clear(); VOTER33.clear(); NAMES33.clear(); SHOWN33.clear()
    for it, ts in TOWNS33.items():
        seen = set()
        for x in ts:
            if not x["c"] or x["form"] == "F" or not x["pop"] and not x["r"]: continue
            f, c = fold33(x["t"]), samec33(x["c"])
            SHOWN33.setdefault((c, f), collections.Counter())[x["t"]] += 1
            NAMES33.setdefault((c, f), []).append((it, fold33(x["r"]), re.sub(r"\D", "", x["pop"]), {fold33(DX.split_name(name33(r[5]))[0]) for r in x["rows"] if r[4] in ("D", "VD")} - {""}))
            if (f, c) in seen: continue
            seen.add((f, c)); VOTE33.setdefault(f, collections.Counter())[c] += 1
            if x["r"]: VOTER33.setdefault((f, fold33(x["r"])[:8]), collections.Counter())[c] += 1

def vote33(x):
    """The country the volumes put the town under, its region weighed first («Hamilton (Ontario)», «Hamilton (Auckland)»)."""
    for c in ([VOTER33.get((fold33(x["t"]), fold33(x["r"])[:8]), {})] if x["r"] else []) + [VOTE33.get(fold33(x["t"]), {})]:
        if c:
            k, v = max(c.items(), key=lambda z: z[1])
            if v >= 3 and v >= 0.75 * sum(c.values()): return k
    return ""

def countries33(ts):
    """A country's heading the OCR lost («MAROKO» 1947 PDF 170): its towns stood under the country before. Over a volume's town lines
    the country is the best path: a town against its country in the other volumes costs 1, one under another heading than the last
    read a little; a change of country costs nothing at a heading, little after a chief delegate's line or where the alphabet falls
    back, and much elsewhere, so a town alone against its neighbours stays (Boston in Lincolnshire)."""
    if not ts: return 0
    name = {}
    for it in TOWNS33.values():
        for x in it: name.setdefault(samec33(x["c"]), collections.Counter())[x["c"]] += 1
    votes = [vote33(x) for x in ts]; best, back = {}, []; every = {v for v in votes if v}
    for i, x in enumerate(ts):
        h = samec33(x["c"]); v = votes[i]; head = i == 0 or samec33(ts[i - 1]["c"]) != h
        step = 0.45 if x["brk"] else 0.5 if let33(x["t"]) < let33(ts[i - 1]["t"]) else 1.6
        low = min(best, key=best.get) if best else None; now, frm = {}, {}
        for k in sorted({h, *every, *best} - {""}):
            go = (best[low] + (0.0 if head and k == h else step)) if best else 0.0
            stay = best.get(k, 1e9); now[k], frm[k] = (stay, k) if stay <= go else (go, low)
            now[k] += (1.0 if v and v != k else 0.0) + (0.0 if k == h else 0.06)
        m = min(now.values()); best = now; back.append(frm)
    k, n = min(best, key=best.get), 0
    for i in range(len(ts) - 1, -1, -1):
        x = ts[i]
        if k != samec33(x["c"]): x["c"] = name[k].most_common(1)[0][0] if k in name else x["c"]; n += len(x["rows"])
        k = back[i][k] or k
    return n

ART33 = {"la", "le", "el", "os", "as", "il", "al", "de", "st", "s", "da", "do", "les", "los", "san", "las", "den", "het", "sao", "ste", "bad"}
def scrap33(x, prev):
    """The margin's scraps before a town's name left off: what stands before a bar or, in a full town line, before a comma; a single
    letter, marks, or two or three capitals («ON Gouda», «J li Zutphen», «KO] Maribor»), where the rest is a town the volumes know."""
    t = re.sub(r"^.*\|\s*", "", x["t"]).strip(" .,»|"); t = t if re.match(r"['’][st]\b", t) else t.strip("'’ ")
    if "," in t and x["r"] and x["pop"] and (not re.match(r"[A-ZÀ-Ž][a-zà-ž]", t) or prev and let33(t) < let33(prev)): t = t.split(",")[-1].strip(" .,'’»|")
    if len(fold33(t)) < 2: return
    toks = t.split(); own = vols33(t, x["c"])
    for k in range(1, min(len(toks), 4)):
        w = toks[k - 1]; a = " ".join(toks[k:]).strip(" .,'’»|")
        if not (len(re.sub(r"\W", "", w)) <= 2 or re.fullmatch(r"[A-ZÀ-Ž]{3}", w) or re.search(r"[^\w'’.-]", w)) or fold33(w) in ART33: break
        if re.match(r"[A-ZÀ-Ž]", a) and vols33(a, x["c"]) >= max(1, 3 * own): t = a; CNT33["towns freed of a scrap before them"] += 1; break
    x["t"] = t

def towns33(it, ts):
    """Each town held to the alphabet and to the other volumes: scraps of the margin or of the next column before its name left
    off («ON Gouda», «Marseille Nyons»), a garbled name read by the others, an address's end taken for a town undone («Molukkenstr»,
    its rows the town's before it), and what stays out of order and unknown marked as in doubt."""
    import difflib
    cnt = collections.Counter(); keep = []
    for i, x in enumerate(ts): scrap33(x, ts[i - 1]["t"] if i and ts[i - 1]["c"] == x["c"] and not x["brk"] else "")
    for i, x in enumerate(ts):
        c = x["c"]; prev = keep[-1]["t"] if keep and keep[-1]["c"] == c and not x["brk"] else ""
        nx = next((y for y in ts[i + 1:i + 3] if y["c"] == c and not y["brk"] and (vols33(y["t"], c) >= 2)), None); nxt = nx["t"] if nx else ""
        t, own = x["t"], vols33(x["t"], c)
        # an address's end taken for a town: no region with a population, out of the alphabet between two towns that stand in it
        weak = x["form"] == "F" or not x["pop"] or not x["r"] and (not re.fullmatch(r"\d{1,3}(?:\s?[.,'’ ]\s?\d{3})+", x["pop"]) or re.search(r",\s*\w|\bstr\b", t))
        if weak and prev and nxt and let33(prev) <= let33(nxt) and not fits33(prev, t, nxt):
            cnt["false towns undone"] += 1; keep[-1]["rows"] += x["rows"]; continue
        if own <= 1:
            toks = t.split()
            alts = [" ".join(toks[k:]) for k in range(1, len(toks))]
            for k, a in enumerate(alts, 1):
                if vols33(a, c) < 3 or not re.match(r"\W{0,2}[A-ZÀ-Ž]", a): continue
                short = all(len(re.sub(r"\W", "", w)) <= 2 and fold33(w) not in ART33 for w in toks[:k])
                if fits33(prev, a, nxt) and (short or not fits33(prev, t, nxt)): x["t"] = a.strip(" .,'’"); cnt["towns freed of a scrap before them"] += 1; break
            else:
                pop, rg = re.sub(r"\D", "", x["pop"]), fold33(x["r"])
                who = {fold33(DX.split_name(name33(r[5]))[0]) for r in x["rows"] if r[4] in ("D", "VD")} - {""}
                best = set()
                for (cc, f), obs in NAMES33.items():
                    if cc != samec33(c) or f == fold33(t) or VOTE33[f][cc] < 3 or not (not prev or let33(prev) <= f[:1]) or not (not nxt or f[:1] <= let33(nxt)): continue
                    near = abs(len(f) - len(fold33(t))) <= 2 and f[:1] == let33(t) and len(f) >= 5 and difflib.SequenceMatcher(None, f, fold33(t)).ratio() >= 0.83
                    if near and any((not rg or not r or like33(rg, r, 0.6)) and (who & w or pop and pop == q or like33(rg, r, 0.6) and rg) for _i, r, q, w in obs): best.add(f)
                    elif any(len(y) >= 7 for w in obs for y in who & w[3]) and any(pop and pop == q and rg and like33(rg, r, 0.8) and any(len(y) >= 7 for y in who & w) for _i, r, q, w in obs): best.add(f)
                if len(best) == 1: x["t"] = SHOWN33[(samec33(c), best.pop())].most_common(1)[0][0]; cnt["garbled towns read by the other volumes"] += 1
                elif not fits33(prev, t, nxt) and (prev or nxt):
                    if weak and keep and keep[-1]["c"] == c:
                        cnt["false towns undone"] += 1; keep[-1]["rows"] += x["rows"]; continue
                    if vols33(t, c) <= 1: x["doubt"] = True; cnt["towns in doubt"] += 1
        keep.append(x)
    return keep, cnt

def form33(c, t):
    """ONE FORM A TOWN (the town is what bears a join out): of the forms that differ in accents alone the commonest accented one,
    where it is one in five or more («Malmö» over «Malmo»: one of the two readers drops the accents); the Esperanto letters the
    other reader puts for é and è («Asniĉres», «Angoulĉme») only where no other form stands."""
    v = SHOWN33.get((samec33(c), fold33(t)))
    if not v: return t
    ok = {x: q for x, q in v.items() if not re.search(r"[ĉĝĥĵŝŭĈĜĤĴŜŬ]|[a-zà-ž][A-Z]", x)} or dict(v)
    acc = [(x, q) for x, q in sorted(ok.items(), key=lambda z: -z[1]) if re.search(r"[^\x00-\x7f]", x) and q >= 0.2 * sum(v.values())]
    return acc[0][0] if acc else max(ok.items(), key=lambda z: z[1])[0]

def settle33():
    """All 18 volumes read once (raw33), then the countries in two rounds (the second with the first's mended votes), then the towns."""
    for it, a, b, _d, _q in BOTH33.values(): RAW33[it] = raw33(it, a, b)
    for _round in (1, 2):
        tally33(); n = sum(countries33(ts) for ts in TOWNS33.values()); CNT33["rows given their country by the other volumes"] += n
    tally33()
    done = {it: towns33(it, ts) for it, ts in TOWNS33.items()}
    for it, (ts, cnt) in done.items(): TOWNS33[it] = ts; CNT33.update(cnt)
    tally33()
    for it, ts in TOWNS33.items():
        for i, x in enumerate(ts):
            for r in x["rows"]:
                r[2], r[3] = form33(x["c"], x["t"]), ", ".join(z for z in (x["c"], x["r"]) if z)
                if x.get("doubt"): DOUBT33[(it, r[0], r[1])] = x["t"]
            for r in x["chiefs"]: r[3] = x["c"]

def code33(c, field, year):
    c = re.sub(r"[\s\]]", "", c)
    if field and len(field.strip()) <= 2: field = ""                  # «D (F): …», the language of a Brussels delegate
    if re.fullmatch(r"E[O0]", c): return "E.-O"
    if c == "EG": return "EG"
    if "Ĉ" in c or c == "CD": return "ĈD"
    if "V" in c: return "VD"
    if "F" in c: return "FD"
    # the youth delegates stand from the 1957 volume on («JD = Junular-delegito»); before it «ĴD» is a misread «D»
    if c[-2:] in ("JD", "ĴD") and year >= 1957: return "JD"
    if field and not re.fullmatch(r"[0-9IL]?D", c): return "FD"     # «ED (Filatelo)», «YD (…)», «PD (…)»
    return "D"

def unfinished33(t): return not re.search(r"[.!)]\W{0,2}$", t) or bool(re.search(r"(?:[,-]|(?i:\b(?:str|av|bd|boul|st|dr|no|nr|r|rue|via|p|c|de|la)\.?))\W{0,2}$", t))

def name33(t):
    """The entry's text mended before its name is split off: an initial's period read as a comma («F, Kreutzberg, industria …»),
    a scrap in brackets before the name («(F): P. H. Mooij»), the telephone left out (no address)."""
    t = re.sub(r"^\W*\(\s*\w{1,2}\s*\)\s*[:;]?\s*", "", t).lstrip(" :;.,|'‘’")
    t = re.sub(r"^(?:(?:[NSEW8]\s?[.,]\s?){1,2}[CWE]?\s?[.,]?\s?[\dlI]{1,2}\s?[.,]?\s*(?:kaj\s+)?)+(?=[A-ZÀ-Ž])", "", t)     # «S.W.2. F-ino A. L. Borel», London's districts
    t = re.sub(r"^\d{2,3},\s+(?=[A-ZÀ-Ž]\.)", "", t)
    head = t[:45]
    head = re.sub(r"^((?:[FS]-?ino\s+|S-?ro\s+|D-?r(?:in)?o\s+|Prof\.\s+)?)[8$][.,]\s?(?=[A-ZÀ-Ž])", r"\1S. ", head)                     # «8, Zeilhofer»
    head = re.sub(r"\]J|J\]|\]\.(?=\s?[A-Z])", "J", head); head = re.sub(r"\bOÖ\b", "Ö", head)
    head = re.sub(r"(?<=[A-Za-zÀ-ž])6(?=[a-zà-ž])", "o", head); head = re.sub(r"(?<=[A-Za-zÀ-ž])4(?=[a-zà-ž])", "a", head)         # «T6th», «S4rk6zy»
    head = re.sub(r"\b([A-ZÀ-Ž])(?:,\.|\.,)(?=\s?[A-ZÀ-Ža-z])", r"\1.", head)                                                     # «W,. Reinhold», «P., Nissilä»
    while True:
        h2 = re.sub(r"^((?:(?:[FS]-?ino|S-?ro|D-?ro|D-?rino|Prof|Ing|Inĝ)\.?\s+)?(?:[A-ZÀ-Ž]\.\s?-?|[A-ZÀ-Ž][a-zà-ž]{2,}\s)*[A-ZÀ-Ž]),(?=\s*(?:[A-ZÀ-Ž][.,]|[A-ZÀ-Ž][a-zà-ž]{2,}|O['’]|(?:van|von|de|den|der|da|do|dos|di|du|la|le|ten|ter|v\.)\s))", r"\1.", head)
        if h2 == head: break
        head = h2
    t = head + t[45:]
    return re.sub(r"[\s.,;(]*[\"'“”‘’]{0,2}\bT['’]?[eé][lI1]\b\s?[.:;].*$", ".", t).strip()

# town lines the parser passes over, ruled by hand from the print (Ezri, 2026-12-20: instructed on 2026-12-20 that the fault in the town lines be mended first in cupel 33a and after that in the Oficiala Jarlibro):
# year, PDF page, the line's first words → the town and its bracket
LINETOWN = {(1959, 344, "s- Bari"): ("Bari", "Puglia"), (1951, 180, "Haifa"): ("Haifa", ""), (1951, 180, "Tel Aviv"): ("Tel Aviv", ""), (1952, 113, "I Rio de Janeizo"): ("Rio de Janeiro", ""), (1951, 133, "Whitland"): ("Whitland", "Carmarthenshire, Kimrujo"), (1951, 133, "isto, 3 Whiley Bay"): ("Whitley Bay", "Northumberland"), (1952, 136, "Whitland"): ("Whitland", "Carmarthenshire, Kimrujo"), (1953, 139, "Whitland"): ("Whitland", "Carmarthenshire, Kimrujo"),
            (1959, 413, "Nowa S61"): ("Nowa Söl", "Silezio-Slask"), (1960, 343, "Tel. Tallinn"): ("Tallinn", "Estonio"), (1913, 93, "Weimar"): ("Weimar", "Germanujo, S.W.E."),
            # people under the town before theirs, the pages read (Ezri, 2026-12-22 20:15; Garak)
            (1950, 136, "Alexandria"): ("Alexandria", ""), (1963, 203, "Newcastle-Upon-Tyne"): ("Newcastle-upon-Tyne", ""), (1958, 173, "rneja, Bratislava"): ("Bratislava", "Slovensko"), (1950, 149, "ulin.” Paris"): ("Paris", "Seine")}
LINETOWNHIT = collections.Counter()
def line_town(year, p, s):
    k = next((k for k in LINETOWN if k[:2] == (year, p) and s.lstrip(" |").startswith(k[2])), None)
    if k: LINETOWNHIT[k] += 1
    return LINETOWN.get(k)
def parse33(item, a, b):
    """parse()'s return for cupel 33a: [[pdf, line, town, «country, region», code, text]] and the lines not known."""
    if not RAW33: settle33()
    out, unknown = RAW33[item]
    return finish33(item, [list(r) for r in out]), unknown

def raw33(item, a, b):
    """The lines read, page by page: towns, role lines and their wrapped lines, before the references are followed."""
    pages, year = DX.page_lines(item), int(re.search(r"19\d\d", item).group())
    known = known33()
    # a role line run on after another's end («… La D. FD (Instruado): Kazimir …», «rulstino, D: P. R. Geerinck») cut off it
    seq = [(p, n, x.strip()) for p in range(a, b + 1) for n, l in pages.get(p, []) if l.strip()
           for x in MIDROLE33.split(clean(l)) if x.strip() and not junk(x)]
    sup = item.endswith("-II")
    if sup: seq = sup33(seq)
    if year >= 1965: seq = [(p, n, late33(x, year)) for p, n, x in seq]
    elif SET == "c33b" and year >= 1960: seq = [(p, n, re.sub(r"^(\W{0,4}[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž-]{2,}(?: [\wÀ-ž-]{2,}){0,2}) (?=\d{1,3}(?:\.\d{3})+\W*$)", r"\1. ", x)) for p, n, x in seq]   # «Praha 1.000.000.», 1960–1964 (Ezri, 21:53): 33a's reading as 33b compares with it
    lost = {p for p in range(a + 1, b + 1) if (item, p) in JUMP33 or not any(l.strip() for _n, l in pages.get(p - 1, []))} if year == 1965 else set()   # nothing is carried over what is lost
    out, unknown = [], []
    country, town, region, cur, last, lines = "", "", "", None, (0, 0), 0   # cur: the entry open to wrapped lines
    ts = TOWNS33[item] = []; chiefs = []; brk = True   # the town lines in order; the chief delegates since the last; a break before the next
    def where(): return ", ".join(x for x in (country, region) if x)
    def newtown(t, r):
        nonlocal town, region, cur
        town, region, cur = t, r, None
    def townline(t, r, pop, form):
        nonlocal chiefs, brk
        newtown(t, r); ts.append({"t": t, "r": r, "pop": pop, "form": form, "p": p, "n": n, "c": country, "brk": brk, "rows": [], "chiefs": chiefs}); chiefs, brk = [], False
    def row(r):
        if ts and town: ts[-1]["rows"].append(r)
        out.append(r)
    i = 0
    while i < len(seq):
        p, n, s = seq[i]; i += 1
        if p in lost: lost = {q for q in lost if q > p}; country = ""; newtown("", ""); brk = True; CNT33["frames lost: country and town let go"] += 1
        top = sum(1 for q in seq[max(0, i - 4):i] if q[0] == p) <= 3
        lt = line_town(year, p, s)
        if lt: townline(lt[0], lt[1], "", "R"); continue
        c = country33(s) or small33(s, year)
        if c:
            if fold33(c) != fold33(country): country = c; newtown("", ""); brk = True
            elif not top: cur = None
            continue
        # a field wrapped over two lines («FD (Akcidentoj,» / «malebligo de): …»)
        if OPENFIELD33.match(s) and i < len(seq) and seq[i][0] == p and ")" in seq[i][2][:60]:
            s = (s[:-1] if s.endswith("-") else s + " ") + seq[i][2]; last = seq[i][:2]; i += 1
        m = CHIEF33.match(s)
        if m:
            cur = [p, n, "", country, "VĈD" if m.group("vic") else "ĈD", m.group("rest").strip()]; out.append(cur); chiefs.append(cur); brk = True; last, lines = (p, n), 1; continue
        if re.match(r"^\W{0,4}(?:\S{1,3}\s+)?Peranto\w?\b", s): cur = None; brk = True; unknown.append((p, n, s)); continue
        if re.match(r"^\W{0,4}(?:\S{1,2}\s+)?Vidu\b", s): cur = None; unknown.append((p, n, s)); continue   # «Vidu ankaŭ Stretford.»
        m = ROLE33.match(s)
        if m and (m.group("col") or (m.group("field") and len(m.group("field")) > 2 and m.group("rest"))):
            code = code33(m.group("code"), m.group("field"), year)
            cur = [p, n, town, where(), code, (m.group("rest") or "").strip()]; row(cur); last, lines = (p, n), 1
            if code == "FD": FIELD[(item, p, n)] = re.sub(r"-\s+(?=[a-zĉĝĥĵŝŭ])", "", (m.group("field") or "")).strip(" .,")
            continue
        m = ROLEDOT33.match(s)
        if m and not (cur and cur[5].endswith(("-", ","))):
            cur = [p, n, town, where(), m.group("code"), m.group("rest").strip()]; row(cur); last, lines = (p, n), 1; continue
        if sup and not town33(s) and re.fullmatch(r"\W*[A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ\]\[ .-]{5,40}\W*", s): country = ""; brk = True; cur = None; unknown.append((p, n, s)); continue   # a heading not known: its country is not the one before
        nxt = next((x[2] for x in seq[i:i + 2] if x[0] == p), "")
        nextrole = any((r := ROLE33.match(x[2])) and (r.group("col") or r.group("field")) for x in seq[i:i + 2] if x[0] == p)
        def alpha(t): return not town or fold33(t)[:1] >= fold33(town)[:1]
        openend = bool(cur and cur[0] == p and n - last[1] <= 2 and re.search(r"[,-]\W{0,2}$", cur[5]))
        if sup:   # short lists: the alphabet breaks at every country, and headings are often lost
            q = s.startswith("§"); u = lead33(s.lstrip("§")); tf = TOWNF33.match(u); t = town33(u)
            closed = cur is None or not unfinished33(cur[5]) or bool(re.search(r"\bTe[lI1]\W*$", cur[5]))   # a telephone number alone on its line is passed over as noise
            if not t and tf and not NOTTOWN33.search(tf.group("town")) and (q or nextrole and closed and u.rstrip(" |").endswith(".") and len(fold33(tf.group("town"))) >= 3): t = (tf.group("town").strip(" .,"), "", "", "F")
            if t and (q or t[2] and closed or closed and u.rstrip(" |").endswith(".") and known.get(fold33(t[0]), 0) or nextrole and (closed or known.get(fold33(t[0]), 0) and not openend)):
                if not alpha(t[0]): country = ""; brk = True; CNT33["supplements: a new country, its heading lost"] += 1
                CNT33["supplements: town lines"] += 1; townline(*t); continue
            if q or nextrole and closed and re.match(r"^[A-ZÀ-Ž$][^:,]{2,45}[.)]\W*(?:[\d,.]+)?\W*$", u): newtown("", ""); brk = True; unknown.append((p, n, s)); continue   # a town line not read: its people are held, never the town before's
        t = town33(s)
        if t:
            tt, rr, pop, form = t
            kn = known.get(fold33(tt), 0)
            if form == "A": ok = bool(pop) or (nextrole and (kn or (not openend and alpha(tt))))
            else:
                thousands = bool(re.fullmatch(r"\d{1,3}(?:\s?[.,'’ ]\s?\d{3})+", pop))
                ok = (thousands and (not openend or kn) and (nextrole or kn or alpha(tt))) or (nextrole and not openend and (kn or alpha(tt)))
            if ok: CNT33["town lines " + form + ("" if pop else " (no population)")] += 1; townline(tt, rr, pop, form); continue
        m = TOWNF33.match(lead33(s))
        if m and nextrole and not openend and not NOTTOWN33.search(m.group("town")) and not s.isupper():
            tt = m.group("town").strip(" .,")
            if not re.search(r"\d", tt) and alpha(tt) and (known.get(fold33(tt), 0) or (cur is None or not unfinished33(cur[5])) and s.rstrip(" |").endswith(".") and len(fold33(tt)) >= 4):
                CNT33["town lines, the name alone"] += 1; townline(tt, "", "", "F"); continue
        # a wrapped line of the open entry: it ends unfinished, or the line goes on as an address does
        if cur is not None and lines < 5 and ((p == last[0] and n - last[1] <= 3) or (p == last[0] + 1 and top and re.search(r"[,-]\W{0,2}$", cur[5]))):
            if unfinished33(cur[5]) or re.match(r"^[\"'“‘]?\s?(?:T[eé][lI1]\b|[a-zà-žĉĝĥĵŝŭ(\d])", s):
                cur[5] = (cur[5][:-1] if cur[5].endswith("-") else cur[5] + " ") + s; last = (p, n); lines += 1; continue
        cur = None; unknown.append((p, n, s))
    return out, unknown

def finish33(item, out):
    """The references followed, the names mended, the chief delegates' own towns."""
    known = known33(); year = int(re.search(r"19\d\d", item).group()); sup = item.endswith("-II")
    if sup:   # the news of the supplement, apart from its persons
        NEWS33[item] = [(*r[:5], FIELD.get((item, r[0], r[1]), ""), r[5]) for r in out if NEWSRX.search(r[5])]; out = [r for r in out if not NEWSRX.search(r[5])]
        CNT33["supplements: news apart from the persons"] += len(NEWS33[item])
    # WHO «LA D.» IS (2026-12-20): a field delegate printed by his other office in the town («FD (Komerco): La D.», over 5,000
    # lines) is the person of that code under the same town, where the town has one; of several, the one named after it
    # («La VD Pakila») or whose field stands there («La FD (Fotografado)»); else the line is held, its person not known
    key, done = None, collections.defaultdict(list)
    for r in out:
        k = (r[2], r[3])
        if k != key: key, done = k, collections.defaultdict(list)
        PRINT33[(item, r[0], r[1])] = r[5]
        if year >= 1965: r[5] = late_name33(r[5], (item, r[0], r[1]), r[4])
        if year >= 1965 and re.match(r"\W*[Vv]idu\b", r[5]): r[5] = "[" + r[5] + "]"; REF33[(item, r[0], r[1])] = ""; done[r[4]].append(r); continue
        m = REFRX33.match(r[5].lstrip(" .,|\"'“"))
        if m and r[4] not in ("E.-O", "EG"):
            code, more = re.sub(r"[\s.]", "", m.group("c")).replace("CD", "ĈD"), (m.group("more") or "").strip(" .,")
            pool = done[code] if code != "ĈD" else [x for x in out if x[4] == "ĈD" and x[3].split(",")[0] == r[3].split(",")[0]][:1]
            if len(pool) > 1 and len(fold33(more)) >= 3:
                w = fold33(more)[:6]
                pool = [x for x in pool if w in fold33(x[5][:60]) or w in fold33(FIELD.get((item, x[0], x[1]), ""))]
            if sup and not pool and (p1 := part1_33(year).get((fold33(r[2]), code))) and len({x[0] for x in p1}) == 1:   # he stands in part I of the same year
                REF33[(item, r[0], r[1])] = code; r[5] = p1[0][0]; CNT33["supplements: «La D.» found in part I"] += 1
            elif len({DX.split_name(name33(x[5]))[0] for x in pool}) == 1:
                REF33[(item, r[0], r[1])] = code; r[5] = DX.split_name(name33(pool[0][5]))[0]; CNT33["references resolved"] += 1
            else: r[5] = "[" + r[5] + "]"; REF33[(item, r[0], r[1])] = ""; CNT33["references not resolved"] += 1
        else: r[5] = name33(r[5])
        done[r[4]].append(r)
    # the chief delegate's own town: his address's, where the volumes print it as a town
    names = {}
    for r in out:
        if r[2]: names.setdefault(fold33(r[2]), r[2])
    for r in out:
        if r[4] not in ("ĈD", "VĈD") or r[2]: continue
        for w in reversed(re.split(r"[,.]\s*", r[5])[1:]):
            w = re.sub(r"\s+(?:\d\S*|[IVXL]+|[A-Z])\W*$", "", w.strip(" .,|")); w = re.sub(r"^\d{4}\s+|^\(\w+\)\s*", "", w)
            if len(fold33(w)) >= 4 and (fold33(w) in names or known.get(fold33(w), 0)): r[2] = names.get(fold33(w), w); break
    return [r for r in out if r[5].strip(" .,")]

# CUPEL 32'S TOWN LINES WITHOUT A BRACKET (2026-12-20, Garak, on Ezri's word; found while building cupel 33a, checked on the page:
# IEL 1946 PDF 62, 1936 PDF 94, 1929 PDF 176, 1930 PDF 353, 1931 PDF 305, 1932 PDF 294, 1933 PDF 263, 1934 PDF 322): «Cordoba.
# 350,000.», «Lucca. 9000.», «Madrid. 1 000 000. — Ĉe rivero Manzanares; …», «Krughütte.» were no town to the parser, so their
# people stood under the town before. Read as cupel 33a's are: the town, its population or its bare name, a role line after it
# (a note between, where one opens on the line), held to the alphabet and to the towns the volumes print with a bracket
_N32 = r"\d(?:[\d oO]|[.,'’](?=\s?\d)){1,11}[\doO]"
BARE32 = re.compile(r"^\W{0,4}(?:[^\w\s]{1,2}\s+)?(?P<t>[A-ZÀ-Ž][^():;\d„“”\"]{1,38}?)\s*[.,]\s*(?P<n>" + _N32 + r")\s*[.,]{0,2}\s*(?P<rest>[—–~-]+.*)?\W{0,3}\w?\W{0,2}$")
LOST32 = re.compile(r"^\W{0,3}[a-zà-ž]{0,3}\s*\([A-ZÀ-Ž][^():]{2,40}\)[.,]\s*\d{1,3}[., ]\d{3}\W*$")   # a town line whose name is lost
NAME32 = re.compile(r"^\W{0,3}(?P<t>[A-ZÀ-Ž][\wÀ-ž'’-]{2,}(?:[ -][\wÀ-ž'’.-]+){0,4})\s*(?:\.\s*[—–-]*|\.?\s*[—–]+(?P<rest>\s.*)?)\W{0,2}$")
NOT32 = re.compile(r"(?i)\bT[eé]l\b|telefon|\bBox\b|poŝt|\bP\.?\s?[KO]\.|\b(?:str|strasse|straße|strato|rue|road|street|via|calle|rua|avenue|avenid[ae]|av|boul|bd|platz|plein|laan|gatan?|vej|ul|ulica|utca|corso|viale|piazza|casilla|caixa|apartado|no|n-ro|jaro|kongreso|fondo|fondita|gazeto|grupo|societo|klubo|ejo|adr|del|hotel|hotelo|muzeo|universitato|fondaĵoj?|pedagogo|banloko|salfontoj|komponisto)\b\.?|\b(?:kaj|estas|por|aŭ|de la|en|ĉe)\b")
ROLE32 = re.compile(r"^\W{0,4}(?:\S{1,3}\s+)?[ĈCVFSE]?[DG]\b\s*(?:\([^)]{1,60}\)?|kaj\s+[ĈCV]D)?\s*[.'’)»-]{0,3}\s*[:;]")
KN32, OFF32, WHY32 = None, [], {}
# a town printed with no figure («Fez.», «Suva.», «Dodoma»): alone on its line, the person before it closed, and a plain «D:» next
# (an address's end, «Marcelino.», «Bridge Road.», is followed by «VD», «FD», «EG» or «D (Flatbush):»)
ALONE32 = re.compile(r"^\W{0,3}(?P<t>[A-ZÀ-Ž][\wÀ-ž'’-]{2,}(?:[ -][\wÀ-ž'’.-]+){0,3}?)\s*\.?\W{0,3}$")
PLAIND32 = re.compile(r"^\W{0,4}(?:[ŜS]{1,2}\s)?D\s*[.'’-]{0,2}\s*[:;]")
# its figure garbled («Auckland. i1Srooo. — Piede …», «Milano. 95/000. — …»), the note's dash after it
GARB32 = re.compile(r"^\W{0,4}(?P<t>[A-ZÀ-Ž][^():;\d.]{2,38}?)\s*(?P<w>\([^()]{2,40}\))?\.\s*(?P<g>[^—–]{2,14}?)\s*[—–-]{1,3}\s+(?P<rest>\S.*)$")
MARGIN32 = re.compile(r"(?<=[\d)][.,])\s+(?:[A-ZĈĜĤĴŜŬ]?[a-zĉĝĥĵŝŭ]{3,12})\W{0,2}$")   # «Orense. 21,100. Hispana»
# read one by one against the print (Ezri's list C32I-URBOJ-SEN-NOMBRO, Garak, 2026-12-20): (item, PDF, the line's own text) → the
# town, '' where the line is no town's and the town before must not stand, None where the line is no town line at all
RULED32 = {(1929, 53, "Lienz im Jirol"): "Lienz in Tirol", (1929, 96, "lford"): "Ilford", (1929, 96, "London"): None, (1931, 334, "Gracht"): None, (1929, 411, "Sankt Ingb"): None, (1929, 411, "ert. 21000"): "Sankt Ingbert", (1930, 310, "Alatkapuszta"): "Ujpest",
           (1932, 266, "Fianarantsoa"): "Fianarantsoa", (1932, 266, "Sao Jorge"): "Sao Jorge", (1932, 282, "TRMIG"): "", (1932, 299, "Linköping Ös"): "Linköping",
           (1933, 271, "OKULA Js"): None, (1930, 338, "Xauen"): "Xauen", (1931, 327, "Xauen"): "Xauen", (1931, 320, "Leopoldville"): "Leopoldville", (1930, 385, "Vinersborg"): "Vänersborg", (1931, 376, "Vänersborg"): "Vänersborg", (1932, 301, "Vĉnersborg"): "Vänersborg", (1933, 323, "Vänersborg"): "Vänersborg", (1932, 154, "Stare Mösto"): "Stare Mesto", (1933, 186, "Stare Mösto"): "Stare Mesto", (1934, 171, "Stare Mesto — Uh"): "Stare Mesto", (1936, 122, "Gross— Sch"): "Gross-Schönau",
           (1933, 273, "Hanoi"): "Hanoi", (1933, 273, "Basrah"): "Basrah", (1934, 264, "Basrah"): "Basrah", (1934, 264, "irlanda Hanoi"): "Hanoi", (1933, 274, "Hafnarijo"): "Hafnarfjordur", (1933, 304, "Jolujo"): "",
           (1933, 330, "Dodoma"): "Dodoma", (1933, 331, "Gogo"): "Lome", (1934, 182, "Finnlando"): "", (1934, 264, "Hafnarij"): "Hafnarfjordur",
           (1934, 302, "Samarai"): "Samarai", (1936, 158, "Mytho ("): "Mytho", (1936, 183, "Svedujo  Slo"): "Slöinge", (1937, 238, "Port Moresby"): "Port Moresby",
           (1937, 246, "Jittendal"): "Jittendal", (1937, 249, "Sandarne"): "Sandarne", (1937, 250, "Stringnis"): "Strängnäs", (1939, 256, "ananarive"): "Tananarive",
           (1946, 64, "Kalbar eg"): "Kalbar", (1946, 120, "Taranto"): "Taranto", (1946, 154, "Lausanne (Vaud"): "Lausanne",
           (1929, 339, "Kokura-ŝi"): "Kokura-si", (1929, 342, "Batu-Pahat"): "Batu-Pahat", (1929, 411, "Krughütte"): "Krughütte", (1929, 412, "Borgo Maggiore"): "Borgo Maggiore", (1930, 214, "Tikkurila"): "Tikkurila", (1930, 237, "Quincey par Nuits"): "Quincey par Nuits", (1930, 336, "Kazlu-Ruda"): "Kazlu-Ruda", (1930, 375, "Krughütte"): "Krughütte", (1930, 376, "Borgo Maggiore"): "Borgo Maggiore", (1931, 112, "Liesing bei Wien"): "Liesing bei Wien", (1931, 112, "Linz an der Donau"): "Linz an der Donau", (1931, 152, "Osman-Pazar"): "Osman-Pazar", (1931, 184, "Pfibyslav"): "Pribyslav", (1931, 304, "Genova-Sampierdarena"): "Genova-Sampierdarena", (1932, 165, "Stŭksjarvi"): "Sääksjärvi", (1932, 245, "Hafnarfijordur"): "Hafnarfjordur", (1932, 294, "Krughüite"): "Krughütte", (1933, 187, "Tépeïe p"): "Tepere p. Zelezny Brod", (1933, 187, "Tfebovice v Cech"): "Trebovice v Cechach", (1933, 187, "Trenĉianske Teplice"): "Trencianske Teplice", (1933, 198, "Sääksjärvi"): "Sääksjärvi", (1933, 281, "Tenerife"): "Tenerife", (1933, 286, "Fianarantsoa"): "Fianarantsoa", (1933, 286, "Sao Jorge"): "Sao Jorge", (1933, 316, "Krughütte"): "Krughütte", (1934, 180, "Port Said"): "Port Said", (1934, 180, "Suez"): "Suez", (1934, 244, "Straubing"): "Straubing", (1934, 258, "Tegucigalpa"): "Tegucigalpa", (1934, 280, "Tazacorte"): "Tazacorte", (1934, 280, "Tenerife"): "Tenerife", (1934, 282, "ŝtajna Madona"): "Madona", (1934, 284, "Fianarantsoa"): "Fianarantsoa", (1934, 315, "Krughütte"): "Krughütte", (1934, 316, "Atbara"): "Atbara", (1934, 331, "Lome"): "Lome", (1934, 331, "Tunapuna"): "Tunapuna", (1935, 23, "Bruges."): "Bruges", (1935, 31, "Arnau."): "Arnau", (1935, 48, "Szentes"): "Szentes", (1935, 48, "Peiping"): "Peiping", (1935, 50, "Kioto"): "Kioto", (1935, 54, "Tanger"): "Tanger", (1935, 56, "Zwolle"): "Zwolle", (1935, 57, "Auckland"): "Auckland", (1935, 58, "Warszawa"): "Warszawa", (1935, 62, "Genöve"): "Genève", (1935, 57, "Lillehamer"): "Lillehammer", (1936, 128, "Vierzighuben"): "Vierzighuben II. post Zwittau", (1936, 130, "Viskinde pr"): "Viskinde pr. Svebölle", (1936, 174, "Samarai."): "Samarai", (1936, 186, "Tunapuna"): "Tunapuna", (1937, 244, "Sveda Gävle"): "Gävle", (1939, 244, "Hungara Obuda"): "Obuda", (1939, 273, "Agueda"): "Agueda", (1945, 110, "Beer-Tuvia"): "Beer-Tuvia", (1945, 111, "Ramat Hasharon"): "Ramat Hasharon", (1945, 119, "Rheineck"): "Rheineck", (1946, 100, "DANUJO"): "", (1946, 124, "Fez."): "Fez", (1946, 136, "Wanganui"): "Wanganui", (1946, 137, "Beer-Tuvia"): "Beer-Tuvia",
           # a line of the town's note read as a town, or a town's line misread (Garak, 2026-12-20): the town printed over it
           (1926, 332, "En mondfama"): "Sárospatak", (1929, 58, "Komerco kun Italujo"): "Villach", (1929, 94, "Haveno. cefloko"): "Gloucester", (1929, 237, "Mulde. Kemia"): "Dessau", (1929, 282, "Apud la limo"): "Zweibrücken",
           (1929, 301, "Banloko. Akademio"): "San Feliu de Guixols", (1929, 382, "Eksporto de viando"): "Wellington", (1929, 388, "Komerco kaj industrio. Ŝtata"): "Czortków", (1929, 389, "Centro de regiono"): "Kartuzy",
           (1929, 452, "Sidejo de granda"): "Montpelier", (1930, 355, "Tel-Aviv"): "Tel-Aviv", (1932, 111, "a San (Skotlando)"): "Edinburgh",
           # THE WIPED TOWNS (the editor, 2026-12-20; Ezri's corrections among them): the town printed there, or the same person's in the years beside where its name is lost
           (1931, 116, 'La metropo'): 'Wien', (1933, 127, 'La metropo'): 'Wien', (1934, 113, 'La metropo'): 'Wien', (1932, 94, 'La metropo'): 'Wien', (1932, 101, 'Bruxelles-'): 'Bruxelles-Brussel',
           (1929, 205, 'Ne venigu'): 'Paris', (1930, 230, 'Ne venigu'): 'Paris', (1939, 279, 'E. Adamsso'): 'Göteborg', (1921, 97, "'s-Gravenh"): 'Den Haag', (1922, 143, '’s-Gravenh'): 'Den Haag',
           (1923, 162, "'s-Gravenh"): 'Den Haag', (1925, 307, '’s.Gravenh'): 'Den Haag', (1926, 237, "'s-Gravenh"): 'Den Haag', (1927, 283, '’s.Gravenh'): 'Den Haag', (1928, 345, "s'-Gravenh"): 'Den Haag',
           (1923, 177, '| Kasteloj'): 'Kobenhavn', (1924, 261, 'Kasteloj.'): 'Kobenhavn', (1926, 262, 'Kasteloj.'): 'Kobenhavn', (1934, 177, 'Muzeoj. Re'): 'Aarhus', (1921, 75, 'ĉiuj Aarhu'): 'Aarhus',
           (1945, 117, 'BR (Skäne). 1'): 'Malmö', (1929, 71, 'Dyck, Jord'): 'Antwerpen-Anvers', (1929, 190, '(E (39 FEO 63'): 'Bordeaux', (1929, 228, 'Distrikto 19'): 'Berlin', (1929, 292, 'Athĉenes.'): 'Athènes',
           (1930, 363, 'Stanislaw6'): 'Stanislawów', (1931, 331, 'Apeldoorn'): 'Apeldoorn', (1933, 197, "Wulff, P.' Es"): 'Helsinki', (1934, 223, '- Breslau (N'): 'Breslau', (1934, 230, 'German. Gö'): 'Görlitz',
           (1946, 68, '—n (Santa Ca'): 'Florianopolis', (1924, 269, 'Esperanto-F'): 'Leipzig', (1924, 268, 'Leipzig (G'): 'Leipzig', (1925, 325, 'Karlovo (B'): 'Karlovo', (1927, 298, 'Hokice v P'): 'Horice v Podkrkonoŝi',
           (1927, 302, 'l | Innerge'): 'Innergefild bei Aussergefild', (1927, 302, 'ka“ Innsbr'): 'Innsbruck', (1927, 302, '| lowa City'): 'Iowa City', (1927, 302, '! Ipswich (A'): 'Ipswich', (1929, 97, 'Leeds (Yor'): 'Leeds',
           (1929, 240, 'Erzgebirge'): 'Eibenstock', (1929, 248, '914. Anlik'): 'Haiger', (1929, 336, 'Vicenza (V'): 'Vicenza', (1929, 345, 'Maribor (S'): 'Maribor', (1929, 394, 'Stryj (Sla'): 'Stryj',
           (1930, 125, 'Antwerpen-Ä'): 'Antwerpen-Anvers', (1930, 279, 'ER (Schles'): 'Sandberg', (1930, 334, 'Meluzi, 2 (R'): 'Meluzi', (1929, 355, 'Meluzi, 2 (R'): 'Meluzi', (1931, 361, 'Cimislia ('): 'Cimislia',
           (1932, 211, 'oe (Nieder'): 'Homberg', (1932, 257, 'Nacia, uni'): 'Beograd', (1933, 233, 'Eberswalde'): 'Eberswalde', (1933, 271, ':7 000. — Ce st'): 'Debreczen', (1934, 228, 'German. Es'): 'Esslingen am Neckar',
           (1934, 242, 'German. Re'): 'Reichenbach', (1945, 88, '= (Bedfords'): 'Luton', (1946, 98, 'RE (Själla'): 'Nykobing', (1921, 130, 'Somerville'): 'Somerville', (1922, 154, 'Kostelec n'): 'Kostelec nad Ĉernymi Lesy',
           (1923, 179, '| Kostelec'): 'Kostelec nad Ĉernymi Lesy', (1924, 263, 'Kostelec n'): 'Kostelec nad Ĉernymi Lesy', (1924, 226, 'Degersheim'): 'Degersheim', (1926, 247, "“'s Hertoge"): 'Hertogenbosch', (1928, 363, "'s Hertoge"): 'Hertogenbosch',
           (1926, 331, 'Salisbury'): 'Salisbury', (1927, 356, 'JI Nagoya'): 'Nagoya', (1927, 411, 'Sviadhov u'): 'Sviadnov u Mistku', (1928, 266, 'Bisamberg'): 'Bisamberg', (1928, 579, 'ira. Walds'): 'Waldstatt',
           (1929, 236, 'Coswig (Sa'): 'Coswig', (1929, 244, 'Frössnitz-'): 'Frössnitz-Wallwitz', (1929, 390, 'Lomza (Bia'): 'Lomza', (1930, 252, 'Germanujo'): 'Berlin', (1930, 319, 'Pietra, 2 (C'): 'Perugia',
           (1930, 392, 'Leysin (Va'): 'Leysin', (1931, 168, 'Doubi u Li'): 'Doubi u Liberce', (1932, 135, 'Doubi u Li'): 'Doubi u Liberce', (1931, 186, 'Rozvadze,'): 'Rozvadze', (1932, 152, 'Rozvadze,'): 'Rozvadze',
           (1934, 170, 'Sedliönä d'): 'Sedliĉna', (1931, 189, 'Stfelice 3'): 'Strelice apud Brno', (1931, 193, 'Zboj, post'): 'Zboj', (1932, 120, 'DR (Lancas'): 'Southport', (1932, 157, 'Vysok& Stu'): 'Vysoke Studnice',
           (1932, 201, 'Hans Schmi'): 'Delitzsch', (1933, 170, '| Horni Bfi'): 'Horni Briza', (1933, 199, 'Andon (Alp'): 'Andon', (1934, 193, 'Andon (Alp'): 'Andon', (1933, 234, 'Eisenach ('): 'Eisenach',
           (1933, 304, 'wez Bedzin'): 'Bedzin', (1934, 107, 'Argent. Tu'): 'Tucuman', (1934, 166, 'Universala'): 'Praha', (1934, 236, 'Liegnitz ('): 'Liegnitz', (1934, 238, 'German. Ma'): 'Marmagen',
           (1934, 240, 'Herman. Oe'): 'Oederan', (1934, 244, 'German. St'): 'Stenn bei Zwickau', (1934, 246, 'German. Wa'): 'Wartha', (1935, 51, 'ED: (Komerc'): 'Osaka', (1935, 52, 'PD: (Juro ka'): 'Tokio',
           (1935, 60, 'Boras.'): 'Boras', (1936, 125, 'Puletschne'): 'Puletschnei bei Gablonz', (1936, 181, 'Kiruna. C. (L'): 'Kiruna', (1937, 178, 'Peebles se'): 'Peebles', (1937, 236, 'E (Midden-J'): 'Malang',
           (1945, 101, 'ar (Doubs). 1'): 'Pontarlier', (1945, 111, 'en (Algarv'): 'Albufeira', (1946, 153, 'an (Bern). 40'): 'Biel', (1929, 148, 'kvartaloj.'): 'Praha', (1930, 149, 'Britujo'): 'London',
           (1921, 130, 'Soerabaia'): 'Soerabaia', (1926, 347, 'imier, Sai'): 'Saint-Imier', (1927, 288, 'E : Haddonf'): 'Haddonfield', (1927, 296, 'ato Hobart'): 'Hobart', (1924, 255, 'lowa City'): 'Iowa City',
           (1926, 253, 'lowa City'): 'Iowa City', (1928, 373, '; lowa City'): 'Iowa City', (1921, 75, 'estas Accr'): 'Accrington', (1934, 224, 'German. Bü'): 'Bünde'}
# a line refused as a town that wiped the town standing over it (an address run on, a line of the note): year, PDF page, the line's first letters → the town that stands after it
KEEP32 = {(1928, 416, 'E13Lewis'): 'London', (1939, 232, 'VIIIVizi'): 'Paris', (1939, 232, 'V15Okt14'): 'Paris', (1920, 144, 'StreetWC'): 'London', (1929, 237, 'IWeisser'): 'Dresden',
           (1939, 273, 'FDFolklo'): 'Warszawa', (1928, 590, 'ViTel228'): 'Wiesbaden', (1933, 351, 'ĝenieroV'): 'Torino', (1939, 269, 'FDSkolti'): 'Wellington', (1946, 64, 'BedfontM'): 'Perth',
           (1925, 312, 'Germawerke'): 'Hamburg', (1925, 336, 'EsperantoF'): 'Leipzig', (1926, 191, 'EsperantoGra'): 'Berlin', (1926, 271, 'EsperantoF'): 'Leipzig', (1928, 285, 'E14agrup'): 'Budapest',
           (1928, 454, 'WitehRest'): 'New York City', (1928, 478, 'VDKomerc'): 'Philadelphia', (1929, 180, 'DKomerco'): 'Helsinki — Helsingfors', (1931, 204, 'DKomerco'): 'Helsinki — Helsingfors', (1939, 260, 'SOVKanti'): 'Eindhoven',
           (1924, 212, 'Ĉefervoj'): 'Bremen', (1926, 299, 'Maryland1'): 'New York City', (1926, 372, 'Lerchenfel'): 'Wien', (1927, 361, 'WitchRest'): 'New York City', (1927, 378, 'VDKomerc'): 'Philadelphia',
           (1928, 236, 'VDMerxem'): 'Antwerpen', (1928, 260, 'EsperantoGrupod'): 'Berlin', (1931, 123, 'VDWilryc'): 'Antwerpen—Anvers', (1934, 226, 'EgiptaSv'): 'Dresden', (1935, 51, 'WDMedici'): 'Nagoja',
           (1939, 288, 'Prospectk'): 'Cleveland', (1945, 72, 'FDKooper'): 'Florianopolis', (1926, 179, 'DEKETELAE'): 'Antwerpen', (1927, 214, 'GVERMAND'): 'Antwerpen', (1927, 214, 'DEKETELAE'): 'Antwerpen',
           (1928, 240, 'DEKETELAE'): 'Antwerpen', (1928, 240, 'CecilVan'): 'Antwerpen', (1929, 71, 'VDWilrye'): 'Antwerpen-Anvers', (1930, 125, 'VDHoboke'): 'Antwerpen-Anvers', (1929, 244, 'Idiliaarb'): 'Frössnitz-Wallwitz',
           (1930, 252, 'Universita'): 'Berlin', (1946, 68, 'FDKooper'): 'Florianopolis', (1934, 223, 'VDvakas'): 'Breslau', (1930, 270, 'tutoLeip'): 'Leipzig', (1945, 113, 'Azilados'): 'Lisboa',
           (1945, 113, 'FDElektr'): 'Lisboa', (1945, 113, 'FDHospit'): 'Lisboa', (1945, 113, 'FDKurzaj'): 'Lisboa', (1945, 113, 'FDLingva'): 'Lisboa', (1945, 113, 'FDMarist'): 'Lisboa',
           (1929, 330, 'Multajdiv'): 'Napoli', (1927, 214, 'CecilVan'): 'Antwerpen', (1930, 125, 'VDWilryc'): 'Antwerpen-Anvers'}
KEEPHIT32 = collections.Counter()
# the towns of people recovered by stray32 whose town line carries a mark of its own (Garak, 2026-12-20): the print, and the same person's town in the years beside
RULED32.update({(1927, 208, '2] Aarh'): 'Aarhus',
                (1928, 334, '«Bay I [Ĉ'): 'Funchal',
                (1928, 457, '| Novy B'): 'Novy Bydzov',
                (1928, 469, 'WX/ Sum'): 'Palermo',
                (1929, 255, 'kasio'): 'Koblenz',
                (1929, 268, '— Rekta'): 'Oppeln',
                (1929, 367, ", )' x loko"): 'Den Haag',
                (1929, 419, 'j Kris'): 'Kristianstad',
                (1930, 318, '; Lecco'): 'Lecco',
                (1930, 360, '; L6dZ. G'): 'Lodz',
                (1930, 364, 'ŝ Wiln'): 'Wilno',
                (1930, 372, '3 Focs'): 'Focsani',
                (1930, 380, 'ix Fag'): 'Fagersta',
                (1930, 380, 'j Gote'): 'Göteborg',
                (1930, 392, '1 Luze'): 'Luzern',
                (1930, 392, 'j Neuc'): 'Neuchatel',
                (1932, 314, 'Brookl'): 'New York City',
                (1933, 304, 'ima Au'): 'Augustow',
                (1933, 304, '52» Bar'): 'Baranowicze',
                (1934, 253, '| lrŭn (G'): 'Irun',
                (1935, 21, 'Aalst.'): 'Aalst',
                (1935, 40, 'Berlin S'): 'Berlin',
                (1935, 40, 'Berlin W'): 'Berlin',
                (1935, 49, 'Bordig'): 'Bordighera',
                (1935, 56, 'Ne RHe'): 'Hengelo',
                (1935, 61, 'Hirnos'): 'Härnösand',
                (1936, 157, 'Hungar'): 'Nagykallo',
                (1936, 173, 'Norveg'): 'Nötterö'})
KEEP32.update({(1935, 32, 'DDomi'): 'Kolin nad Labem', (1928, 372, 'FotoPostiagWien'): 'Innsbruck'})
# THE SPOILED TOWN LINES (the editor, 2026-12-20; Garak, 2026-12-20 evening): people who stood under the town before, each line read against the print and the
# same person's town at the same address in the years beside
# a town misread or a line of its note taken for one, the pages read (Ezri, 2026-12-22 20:15; Garak): «BERN (Thurgau). 10,000.», the notes of Thun and of Dublin
RULED32.update({(1945, 119, 'BERN (Th'): 'Frauenfeld', (1929, 437, 'Armea centro'): 'Thun', (1931, 299, 'Universitatoj, kolegioj'): 'Dublin'})
RULED32.update({**{(y, p, 'Tel Aviv'): 'Tel Aviv' for y, p in ((1933, 303), (1934, 301), (1937, 238), (1945, 111), (1946, 138))}, (1932, 161, 'Ey (S'): 'Valby', (1933, 193, 'Ye (S'): 'Valby',   # «Urboparto de Köbenhavn», Lendorff's (Garak, 2026-12-22)
                (1922, 147, 'l. Held'): 'Helder',
                (1923, 149, '"o Deal'): 'Deal',
                (1923, 235, '| Tirno'): 'Tirnovo',
                (1924, 199, 'Aussig'): 'Aussig',
                (1924, 286, 'Nagoya'): 'Nagoya',
                (1926, 205, '„qurri'): 'Burriana',
                (1926, 221, 'wvur K'): 'Dvur Kralove nad Labem',
                (1926, 233, 'Gentof'): 'Gentofte',
                (1926, 253, 'llford'): 'Ilford',
                (1926, 253, 'limajo'): 'Ilmajoki',
                (1927, 209, '7" Aisp'): 'Aispute',
                (1928, 303, 'l- Cerv'): 'Ĉerveny Kostelec',
                (1928, 353, "i ' Halb"): 'Halberstadt',
                (1928, 372, 'liford'): 'Ilford',
                (1928, 372, 'lImajo'): 'Ilmajoki',
                (1928, 373, 'vancic'): 'Ivanĉice',
                (1928, 400, 'Lappee'): 'Lappeenranta',
                (1928, 533, 'Sviadh'): 'Sviadnov u Mistku',
                (1928, 552, 'rrorna'): "Tornal'a",
                (1929, 407, '_ Pui (T'): 'Pui',
                (1930, 172, 'koj Bz'): 'Bzenec na Morave',
                (1930, 176, 'l. Fyr z'): 'Fyr',
                (1930, 177, 'Horni Bf'): 'Horni Briza',
                (1931, 171, '| Horni Bi'): 'Horni Briza',
                (1932, 137, '| Horni Bf'): 'Horni Briza',
                (1930, 178, 'llava'): 'Ilava',
                (1930, 213, 'llmajo'): 'Ilmajoki',
                (1930, 277, 'as (Han'): 'Osnabrück',
                (1931, 283, 'Cerver'): 'Cervera del Maestre',
                (1932, 140, 'slovak'): 'Klein Borowitz',
                (1932, 317, '“4 alaĵ'): 'Terry',
                (1933, 239, 'park (N'): 'Homberg',
                (1933, 279, '|i Celj'): 'Celje',
                (1933, 334, 'aD (Ill'): 'Chicago',
                (1934, 177, 'oj (Che'): 'Shaohing',
                (1936, 127, 'Slavko'): 'Slavkov u Brna',
                (1936, 142, 'ssy-le'): 'Issy-les-Moulineaux',
                (1936, 169, '’s Hert'): 'Hertogenbosch',
                (1937, 230, 'Buinen'): 'Buinen',
                (1937, 232, '2a Exl'): 'Exloermond',
                (1939, 260, '2e Exl'): 'Exloermond',
                (1946, 128, '2e Exloör'): 'Exloermond',
                (1939, 255, '[ Radvi'): 'Radviliŝkis',
                (1939, 274, '£vora (A'): 'Evora',
                (1945, 76, 'sanaj'): 'Ashford',
                (1945, 94, 'utton'): 'Sutton',
                (1945, 94, '8windo'): 'Swindon',
                (1945, 99, 'an. Lil'): 'Les Lilas',
                (1945, 111, 'rue (Es'): 'Barreiro',
                (1945, 115, 'kar Re'): 'Vila Real',
                (1946, 144, 'ke: Rea'): 'Vila Real',
                (1946, 80, 'Islewo'): 'Isleworth',
                (1946, 84, 'kim i (B'): 'Luton',
                (1946, 87, 'c- Pont'): 'Pontypridd',
                (1946, 94, 'sis ik'): 'Aarhus',
                (1946, 104, 'Kyrö (T'): 'Kyrö',
                (1946, 116, 'Mount'): 'Mount Melleray Abbey',
                (1946, 148, 'Bann (S'): 'Malmö',
                (1946, 151, 'wenn (S'): 'Vetlanda',
                (1929, 226, 'Apolda'): 'Apolda',
                (1929, 74, ': Fera i'): 'Cambron-St. Vincent',
                (1921, 93, 'r | Ensc'): 'Enschede',
                (1920, 131, "| 's-Grav"): 'Den Haag',
                (1920, 147, 'Merseb'): 'Merseburg',
                (1922, 194, 'Triest'): 'Trieste',
                (1921, 142, 'Wilna.'): 'Wilna',
                (1932, 311, 'Da (Ill'): 'Chicago',
                (1924, 243, 's-Grav'): 'Den Haag',
                (1932, 271, 's”-Grav'): 'Den Haag',
                (1929, 415, 'Johann'): 'Johannesburg',
                (1931, 111, 'I eUbe'): 'Klosterneuburg',
                (1931, 111, 'Korneu'): 'Korneuburg',
                (1933, 307, 'L6dZ. 6'): 'Lodz',
                (1930, 221, 'ERINDI'): 'Compiègne',
                (1930, 221, 'Crei! (O'): 'Creil',
                (1933, 204, 'Pasap'): 'Compiègne',
                (1929, 243, '| kolba'): 'Frankfurt am Main',
                (1930, 272, 'Mainz'): 'Mainz',
                (1931, 269, 'Rosioc'): 'Rostock',
                (1931, 269, 'eg (Sch'): 'Sandberg',
                (1929, 444, 'o (New Y'): 'Buffalo',
                (1929, 298, 'ro (Ovi'): 'Gijon',
                (1929, 298, 'kotono'): 'Gijon',
                (1934, 254, 'Fegpcy'): 'Requena',
                (1933, 165, 'slovak'): 'Bürgstein',
                (1929, 369, 'cigaro'): 'Hertogenbosch',
                (1930, 345, '’s Hert'): 'Hertogenbosch',
                (1926, 268, "K'| Las P"): 'Las Palmas',
                (1929, 98, 'l ondo'): 'London',
                (1929, 98, '(Anglo'): 'London',
                (1929, 267, 'Kongre'): 'Nürnberg',
                (1930, 334, 'Radio-'): 'Riga',
                (1946, 120, 'Roma. M'): 'Roma',
                (1929, 41, 'ejoj. F'): 'Rosario de Santa Fe',
                (1930, 210, 'j Tart'): 'Tartu',
                (1930, 202, '| Znaim'): 'Znaim',
                (1929, 233, 'Centro'): 'Bitterfeld',
                (1929, 49, 'Montar'): 'Eisenerz',
                (1932, 113, 'a (York'): 'Harrogate',
                (1929, 330, 'Ŝafa v'): 'Neresine',
                (1930, 319, 'Neresi'): 'Neresine',
                (1929, 383, '| Haven'): 'Tel-Aviv',
                (1931, 354, 'Torun'): 'Torun',
                (1928, 228, 'Marbor'): 'Aarhus',
                (1933, 192, '| fervo'): 'Aarhus',
                (1929, 443, 'studen'): 'Austin',
                (1930, 399, 'Boston'): 'Boston',
                (1929, 325, 'moro, m'): 'Como',
                (1929, 325, 'Maro. S'): 'Cattolica',
                (1928, 328, 'Itala'): 'Firenze',
                (1945, 99, 'IEEHRA'): 'Grenoble',
                (1945, 99, 'Deaper'): 'Drancy',
                (1934, 304, '(glaci'): 'Katowice',
                (1931, 176, 'Lom u M'): 'Lom u Mostu',
                (1932, 164, 'aĵoj, t'): 'Manila',
                (1929, 55, 'NN Klo'): 'Mödling',
                (1931, 386, 'Terito'): 'Montevideo',
                (1931, 374, 'er (Ges'): 'Sandviken',
                (1931, 115, '_ Vösl'): 'Vöslau',
                (1931, 221, '| Atent'): 'Paris',
                (1932, 179, 'Atentu'): 'Paris',
                (1931, 246, 'Castro'): 'Castrop-Rauxel',
                (1930, 278, 'nadebe'): 'Radeberg',
                (1929, 303, 'nombra'): 'Utiel',
                (1929, 356, 'LA o da'): 'Valdemarpils',
                (1932, 286, '| kozdz'): 'Rozdzien-Szopienice',
                (1930, 372, '1 : Giur'): 'Giurgiu',
                (1934, 321, 'stacio'): 'Malmö',
                (1936, 125, 'ĉefsta'): 'Praha',
                (1933, 219, 'Franca'): 'Sartrouville',
                (1930, 361, 'Lw6w. 2'): 'Lwow',
                (1934, 324, 'lenebo'): 'Stockholm',
                (1932, 160, 'A l a L. (S'): 'Emdrup-Kobenhavn',
                (1934, 178, 'pl Sar'): 'Emdrup-Kobenhavn',
                (1932, 163, '1 Tart'): 'Tartu',
                (1933, 258, 'observ'): 'Athènes',
                (1932, 244, 'RO 850'): 'Szombathely',
                (1931, 326, 'Taurag'): 'Taurage',
                (1932, 85, 'dromo;'): 'Buenos Aires',
                (1933, 206, 'lvry-s'): 'Ivry-sur-Seine',
                (1932, 175, 'Prahis'): 'Macon',
                (1933, 210, 'Prahis'): 'Macon',
                (1934, 204, 'Prahis'): 'Macon',
                (1933, 263, 'Logron'): 'Logroño',
                (1934, 306, 'Lw6w. ŝ'): 'Lwow',
                (1939, 197, 'LI] Rou'): 'London',
                (1945, 98, 'ATIGAV'): 'Aulnay-sous-Bois',
                (1945, 89, 'Norwich B'): 'Norwich',
                (1945, 89, 'ie (Not'): 'Nottingham',
                (1924, 207, 'Brando'): 'Béziers',
                (1925, 269, 'Brando'): 'Béziers',
                (1926, 193, 'Brando'): 'Béziers',
                (1926, 274, 'Biblio'): 'Lisboa',
                (1923, 203, 'Moj” Nu'): 'Nusle',
                (1928, 517, '| kurac'): 'Sofia',
                (1929, 52, 'Somera resl'): 'Jenbach',
                (1929, 316, '„Tokaj'): 'Sárospatak',
                (1929, 349, 'Gren-e'): 'Victoria',
                (1929, 411, 'Proksi'): 'Böckweiler',
                (1927, 261, 'A ofic'): 'Dresden',
                (1933, 214, 'Parizo'): 'Paris',
                (1929, 348, 'cesta.'): 'Zagreb',
                (1929, 180, 'Terito'): 'Oulunkylä',
                (1930, 212, '| Terit'): 'Oulunkylä',
                (1931, 204, 'Terito'): 'Oulunkylä',
                (1931, 397, 'ee (Mas'): ''})
KEEP32.update({(1930, 276, 'ı166d'): 'Oppeln O.-S',
               (1922, 122, 'EspKo'): 'Berlin',
               (1923, 132, 'EspKo'): 'Berlin',
               (1924, 206, 'EspKo'): 'Berlin',
               (1928, 280, 'Laines'): 'Bruxelles',
               (1929, 73, 'Michie'): 'Bruxelles-Brussel',
               (1930, 127, 'Michie'): 'Bruxelles-Brussel',
               (1931, 125, 'Michie'): 'Bruxelles-Brussel',
               (1932, 96, 'AŭstriaD'): 'Wien',
               (1932, 116, 'Brita'): 'London',
               (1934, 324, 'Kyrkog'): 'Stockholm',
               (1933, 306, 'StaBa'): 'Krakow',
               (1928, 345, 'LaPac'): 'Den Haag',
               (1933, 293, 'EjoCa'): 'Den Haag',
               (1930, 148, 'Prise'): 'London',
               (1924, 298, 'llĉiu'): 'Paris',
               (1920, 155, 'Wilso'): 'Praha',
               (1923, 215, 'Wilso'): 'Praha',
               (1946, 91, 'dWest'): 'Weston-super-Mare',
               (1924, 339, 'Himmel'): 'Wien',
               (1922, 178, 'Wilso'): 'Praha',
               (1924, 304, 'Wilso'): 'Praha',
               (1923, 245, 'Himmel'): 'Wien',
               (1928, 280, 'BelAi'): 'Bruxelles'})
# THE SPELLING (Ezri, 2026-12-20): a town's misread form → as it is printed; the whole name, never a part
SPELL32 = {"Santa F6": "Santa Fe", "Nieuwpoort Unna": "Nieuwpoort", "Torun KON bbooo": "Torun", "Noerum": "Naerum", "Korneuburg bei. Wien": "Korneuburg bei Wien", "Castell6m -": "Castellón", "BERgSSSDENEER": "Bruges-Brugge", "Hiŭrmila": "Härmälä", "Vaik": "Valk", "Aŭgra do Heroismo": "Angra do Heroismo", "Buenos Ĥires": "Buenos Aires", "Diisseldorf": "Düsseldorf", "Gen&ve": "Genève", "Genĉve": "Genève", "Geneve": "Genève",
           "Athĉnes": "Athènes", "GodolloO": "Gödöllö", "GŭodollOo": "Gödöllö", "Godollo": "Gödöllö", "GyoOr": "Györ", "Gyor": "Györ", "Krughŭtte": "Krughütte", "Logroĝo": "Logroño",
           "Logrofio": "Logroño", "Logrono": "Logroño", "Läzn& Pod&brady": "Lázne Podebrady", "PaliC kod Subotice": "Palic kod Subotice", "Pfelouĉ": "Prelouc", "Plzeŭ": "Plzen", "Plzeä": "Plzen",
           "Poznaŭ": "Poznan", "Rĉtsag": "Rétsag", "Simbillaŭen": "Simbillawen", "Swieciany-Wileŭskie": "Swieciany-Wilenskie", "Swigciany-Wilemskie": "Swieciany-Wilenskie",
           "Tatar Pazar$ik": "Tatar Pazarĝik", "Tatar Pazargik": "Tatar Pazarĝik", "Ŭvaly apud Praha": "Uvaly apud Praha", "Berm": "Bern", "Caleutta": "Calcutta", "Castellon": "Castellón",
           "Castellön": "Castellón", "Hainarfjordur": "Hafnarfjordur", "Herrsiein an der Nahe": "Herrstein an der Nahe", "Hilgersdori apud Schluckenau": "Hilgersdorf apud Schluckenau",
           "Katomyja": "Kolomyja", "Lourencgo Marques": "Lourenço Marques", "Lourenco Marquez": "Lourenço Marques", "Petah-Tikvn": "Petah-Tikva", "Qwito": "Quito", "Ralisz": "Kalisz",
           "Rénitra": "Kénitra", "Siemianowice-Sigskie": "Siemianowice-Slaskie", "Vixjo": "Växjö", "Vichy-sur-Ällier": "Vichy-sur-Allier", "Sudana Singapore": "Singapore", "Fiarbin": "Harbin",
           "Kafr- Zayat": "Kafr-Zayat", "Sääksjärvi, as": "Sääksjärvi", "Strangnis": "Strängnäs"}
RULEHIT32 = collections.Counter()   # each ruling's line must stand once on its page
ADDR32 = re.compile(r"\b(?:Avenue|Road|Streets?|Gardens|Terrace)\b,|^Tel$|, (?:S\.|N\.|W\.|E\.)\s?[EWC1l]*\b")   # «Avenue, W.ll», «Park Road, Wood Green, N»
STREET32 = re.compile(r"(?i)(?:str|strasse|straße|gasse|straat|gatan|utca)\.?$")
COUNTRY32 = re.compile(r"(?i)(?:ujo|lando|insulo|insularo|teritorio|respubliko)\W*$|^(?:Kanada|Maroka|Persa|Papua|Togo|Hejmo)\W*$")
BADFIG32 = re.compile(r"^\W{0,4}(?P<t>[A-ZÀ-Ž][^():;\d]{2,38}?)\.\s*(?P<g>[\doObvcĥŝŭi/][\doObvcĥŝŭi/ .,]{2,9})\W{0,3}\w?\W{0,2}$")
def var32(f, t):
    """A name by the reader's usual misreadings («Genĉve» Genève, «Ziirich» Zürich, «Gen&ve»): the reading most volumes print."""
    kn, best = known32(), (known32().get(f, 0), f)
    for a, b in (("ii", "u"), ("ĉ", "e"), ("&", "e"), ("€", "e"), ("£", "e"), ("ŝ", "a"), ("ŝ", "o"), ("ŭ", "o"), ("$", "s"), ("6", "o"), ("4", "a")):
        if a in t: best = max(best, (kn.get(f32(t.replace(a, b)), 0), f32(t.replace(a, b))), key=lambda z: z[0])
    return best[1]
HEAD32 = re.compile(r"^(?:Argentina|Aŭstria|Aŭstralia|Belga|Brazila|Brita|Bulgara|Ĉeĥoslovaka|Dana|Estona|Finna|Franca|Germana|Greka|Hispana|Hungara|Itala|Japana|Jugoslava|Latva|Litova|Nederlanda|Norvega|Pola|Portugala|Rumana|Sveda|Svisa|Usona)\s+(?=[A-ZÀ-Ž])")
POP32 = re.compile(r"\d{1,3}(?:[ .,'’]{0,2}\d{3})+|\d{3,7}")
def f32(s): return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s.lower().replace("ß", "ss").replace("ł", "l").replace("ø", "o").replace("$", "s")).encode("ascii", "ignore").decode())
def brk32(s):
    """The town a bracketed town line names, or ''."""
    if ROLE32.match(s) or ":" in s: return ""
    m = TOWN.match(POPTAIL.sub("", POP.sub("", re.sub(r"\s*[—–].*$", "", s))))
    return m.group("town").strip(" ,.") if m and not NOT32.search(m.group("town")) else ""

# A BRACKETED TOWN LINE AFTER AN UNFINISHED ADDRESS (Garak, 2026-12-20, found on Paul Benoit, 1926 PDF 304: «Qostduinkerke sur Mer (Belgio, Westvlaanderen).
# 2850.» joined to «…, 3136 No,», and its hotelier put under Omaha): a line that names a town known to the volumes, or opens its bracket with a country, is a town line
CTRY32 = re.compile(r"(?:^|[,.;]\s*)\W{0,2}(?:[A-ZÀ-Ž][\wÀ-ž-]*(?:io|ujo|ando|lando|lande|ono|nado|nada|tino|Java)|Java|Angl\.?|Usono?|Nov-Zelando|Brazilo|Kubo|Urugvajo|Paragvajo|Panamo|Panama|Peruo|Ĉilo|Cilo|Ĝavo|Gavo|Meksiko|Venezuelo|Maroko|Algero|Alĝero|Tuniso|Egipto|Egipt|Palestino|Siamo|Koreo|Danzig|Dancigo|Luksemburgo|Estono|Haitio|Hajtio|Sumatra|Filipinoj|Havajo)\b")
VIDU32 = re.compile(r"[(\[]\s*\W?[vV]idu\b")
def inplace32(s, town):
    """a town the volumes know, standing after this one in the alphabet under the same letter: no line of its note («Montevideo» after Montbéliard)"""
    m = TOWN.match(POPTAIL.sub("", s)) or TOWN2.match(s) or TOWN3.match(s)
    if not m: return False
    a, b = f32(town), f32(m.group("town"))
    return known32().get(b, 0) >= 2 and a[:1] == b[:1] and a <= b
def country32(s):
    """a town line whose bracket names its country"""
    g = re.search(r"[(\[]([^()\[\]]*)", s)
    return bool(g and CTRY32.search(g.group(1))) and townline32(s)
def townline32(s):
    if VIDU32.search(s) or re.match(r"\W{0,4}(?:[ĈC]e|Ue|Inter|Apud|Proksime|Vidu|Ĉefurbo|Rue|Ave|Avenue|Strato|Boulevard|Calle|Via)\b", s): return False   # «Malines (vidu Mechelen).»: a cross-reference
    b = brk32(s)
    if not b and ":" not in s and not ROLE32.match(s):   # a town NOT32 refuses, but whose bracket opens with a country («Jerez de la Frontera (Hispanio, Cadiz).»)
        m = TOWN.match(POPTAIL.sub("", re.sub(r"\s*[—–].*$", "", s))); g = re.search(r"[(\[]([^()\[\]]*)", s)
        b = m.group("town").strip(" ,.") if m and g and CTRY32.match(g.group(1)) and "vidu" not in s else ""
        return bool(b) and not not_a_town(b) and not ADDR32.search(b) and not re.search(r"(?<!\w)\d|\d{2}", b)
    if not b or not_a_town(b) or ADDR32.search(b) or re.search(r"(?<!\w)\d|\d{2}", b): return False
    w = re.search(r"[(\[]([^()\[\]]*)", s)
    return known32().get(f32(b), 0) >= 2 or bool(w and CTRY32.search(w.group(1)))
SOC32 = re.compile(r"\b(?:Adr|Ejo)\b\W{0,3}[:;.]")
def tidy32(s):
    """a town line freed of the marks round it («| “ Seminole (Usono, Oklahoma).», «Graslitz (Cehoslovakio, Bohemio): 13000.», «Ormskirk (Anglio, Lancashire). 7400. : |»,
    a figure read inside a word of its bracket, «S6dermanland», «Buenos-Aire5»); any other line as it stands"""
    if not re.search(r"[(\[]", s) or ROLE32.match(s): return s
    if SOC32.search(s): return s   # a society's line, not a town's: «„Ika“ (,Internacio Katolika“), loka grupo. Adr.:» keeps its colon (Hinsenkamp of Essen, 1929 and 1930; Ezri, 2026-12-22)
    t = re.sub(r"^[\s|:;.,“„\"'’]+|^\W{0,4}(?:\d|(?!(?:de|en|la|ĉe|ce|al|el|da)\b)[a-zĉĝĥĵŝŭ]{1,2})\s+(?=[A-ZÀ-Ž])", "", s); t = re.sub(r"[)\]]\s*[:;.,]*\s*[:;]\s*(?=\d|$)", "). ", t); t = re.sub(r"[\s|:;]+$", "", t)
    t = re.sub(r"[(][^()]*[)]", lambda m: re.sub(r"(?<=[A-Za-zÀ-ž])\d(?=[A-Za-zÀ-ž,)])", "o", m.group(0)), t, count=1)
    v = re.sub(r"^\W+", "", t)
    if v != t and country32(v): return v
    if t != s and townline32(t) and (country32(t) or re.search(r"[)\]]\W*\d[\d .,]{2,}", t) or re.search(r"[(\[]\W?[A-ZÀ-Ž][a-zà-ž]{2,}", t) or t in s and not re.match(r"\W{0,4}(?:\d|[a-zĉĝĥĵŝŭ]{1,2})\s", s)): return t
    u = re.sub(r"^\W+", "", t)   # «[ Camden (Usono, New Jersey). 116000. |»
    return u if u != t and country32(u) else s
# A STRAY LETTER OR FIGURE BEFORE A ROLE (Ezri, 2026-12-20: the entries of de Beus 1923, Soeters 1927 and Kenngott 1934 had the following entry’s text left in them)
STRAY32 = re.compile(r"^\W{0,3}(?:(?!(?:la|al|de|ĉe|ce|aŭ|au|kaj|el|en|por|kun|aux?|s-?r?o)\b)[^\s:;()]{1,4}\W{0,2}\s+){1,2}(?=(?:V[ĈC]D|[ĈC]D|VD|SD|FD|D|EG|EO)\s*(?:\([^)]{1,40}\)\s*)?[:;]\s*\W{0,2}[A-ZÀ-Ž(\d])")
def stray32(s):
    """the line without the mark, only where no role is read in it as it stands: an entry read today keeps its role"""
    if any(r.match(s) for r in (ROLE, FDRX, CDRX, EGRX, VCDRX, DROLE, DROLE2, OFFICE)): return s
    if re.search(r",\s*(?:VD|D)\s*;|^[^:;]*;[^:]*;", s) and re.search(r"\b(?:VD|D)\s*;", s): return s   # 1935: «Gmünden, Graz, VD ; Güssing, …», places with no delegate any more
    m = STRAY32.match(s)
    if not m: return s
    u = re.sub(r"^([^:;]{1,48}[:;]\s*)0(?=\.)", r"\1O", s[m.end():])   # «VD: 0.-H.-W. Cork»
    if not any(r.match(u) for r in (ROLE, FDRX, CDRX, EGRX, VCDRX, DROLE, DROLE2, OFFICE)): return s
    STRAYHIT32.append((m.group(0), s)); return u
STRAYHIT32 = []
NEWROLE32 = re.compile(r"^\W{0,3}(?:V[ĈC]D|[ĈC]D|VD|SD|FD|D)\s*(?:\([^)]{1,60}\)\s*)?:\s*\W{0,2}[A-ZÀ-Ž(]")
def runs_on32(s, last, town, where):
    """may this line be the rest of the last entry's address? Not a town line, not past one, not the next role line"""
    return SET != "c32" or not townline32(s) and not VIDU32.search(s) and not NEWROLE32.match(s) and (last[2], last[3]) == (town, where)
def known32():
    """Town, folded → in how many of cupel 32's volumes it has a town line, with a bracket or with a population of thousands."""
    global KN32
    if KN32 is None:
        KN32 = collections.Counter()
        for it, a, b, *_x in C32.values():
            seen, pl = set(), DX.page_lines(it)
            for p in range(a, b + 1):
                for _n, l in pl.get(p, []):
                    s = clean(l); t = brk32(s)
                    if not t:
                        m = BARE32.match(s)
                        if m and not NOT32.search(m.group("t")) and len(re.sub(r"\D", "", re.sub("[oO]", "0", m.group("n")))) >= 4: t = m.group("t")
                    if t and len(f32(t)) >= 3: seen.add(f32(t)); SHOW32.setdefault(f32(t), collections.Counter())[t.strip(" ,.")] += 1
            KN32.update(seen)
    return KN32

def town32(t, prev, nxt, mend=True):
    """The town's name cleared: a page's running head or a scrap before it («Sveda Stockholm», «Belga Brugge-Bruges»), marks and figures
    after it; a form no other volume prints («Berm», «Gŭteborg») takes the one known town it misreads, where the alphabet allows it."""
    import difflib
    kn = known32(); t = re.sub(r"\s+\S*\].*$|\s*[|}\]].*$|\s+\d[\d .]*$", "", t).strip(" ,.'’"); f = f32(t)
    g = var32(f, t)
    if g != f: f = g; t = SHOW32[f].most_common(1)[0][0]
    if ". " in t and kn.get(f32(t.split(". ")[0]), 0) >= 2: t = t.split(". ")[0]; f = f32(t)      # «Badajoz. Extremadura»
    if HEAD32.match(t) and (kn.get(f, 0) <= 1 or kn.get(f32(HEAD32.sub("", t)), 0) >= 3): t = HEAD32.sub("", t); f = f32(t)
    w = t.split(" ", 1)
    if len(w) == 2 and kn.get(f, 0) <= 1 and re.fullmatch(r"[A-ZĈĜĤĴŜŬ][a-zĉĝĥĵŝŭ]+a|\W*\w{1,2}\W*", w[0]) and kn.get(f32(w[1]), 0) >= 3: t = w[1]; f = f32(t)
    if mend and kn.get(f, 0) <= 1 and len(f) >= 4 and f not in NOMEND32:
        near = [x for x in difflib.get_close_matches(f, [k for k, q in kn.items() if q >= 4 and not re.search(r"[ĉĝĥĵŝŭ$&€£]", SHOW32[k].most_common(1)[0][0]) and k[:1] == f[:1] and abs(len(k) - len(f)) <= 1], n=3, cutoff=0.8 if len(f) < 7 else 0.84)]
        if len(near) == 1 or len(near) > 1 and difflib.SequenceMatcher(None, f, near[0]).ratio() - difflib.SequenceMatcher(None, f, near[1]).ratio() > 0.08: t = SHOW32[near[0]].most_common(1)[0][0]
    # of the forms that differ in accents alone, one without the reader's odd letters («Genĉve», «Pe$tera»)
    v = {x: q for x, q in SHOW32.get(f32(t), {}).items() if not re.search(r"[ĉĝĥĵŝŭĈĜĤĴŜŬ$&€£]|[a-zà-ž][A-Z]", x)}
    if re.search(r"[ĉĝĥĵŝŭ$&€£]|[a-zà-ž][A-Z]", t) and v: t = max(v.items(), key=lambda z: z[1])[0]
    return t

NOMEND32 = {"pirnu", "bata", "leiria", "moura", "nesser", "neser"}   # Pärnu, no Pirna; Bata, no Batak
SHOW32 = {}
def bare32(item, a, b):
    """{(pdf, line): (town, whether its note opens on the line)} for the bracketless town lines of a volume."""
    kn, pl = known32(), DX.page_lines(item)
    seq = [(p, n, clean(l)) for p in range(a, b + 1) for n, l in pl.get(p, [])]
    seq = [x for x in seq if x[2] and not junk(x[2])]
    brk = [brk32(s) for _p, _n, s in seq]; out, prev = {}, ""
    def ahead(i, far):
        """How many lines on the first role line stands, before any bracketed town line; 99 if none within far lines."""
        for k in range(i + 1, min(i + 1 + far, len(seq))):
            if ROLE32.match(seq[k][2]): return k - i
            if brk[k]: return 99
        return 99
    year = int(re.search(r"19\d\d", item).group()); seen = False; rule = {k[1:]: v for k, v in RULED32.items() if k[0] == year}
    for i, (p, n, s) in enumerate(seq):
        if i and (seq[i - 1][:2] in out or brk[i - 1]): seen = False
        hit = next((k for k in rule if k[0] == p and re.sub(r"\W", "", s).startswith(re.sub(r"\W", "", k[1]))), None)
        if hit:
            RULEHIT32[(year, *hit)] += 1
            if rule[hit] is not None: prev = rule[hit] or prev; out[(p, n)] = (rule[hit], False); WHY32[(item, p, n)] = "regita"
            continue
        if brk[i]: prev = brk[i]; continue
        if ROLE32.match(s):
            seen = True
        if LOST32.match(s) and ahead(i, 2) < 99: out[(p, n)] = ("", False); continue
        s1 = MARGIN32.sub("", s) if year >= 1929 else s
        if s1 != s:
            t = brk32(s1)
            if t and ahead(i, 3) < 99 and not re.search(r"\d", (re.search(r"\(([^()]*)\)", s1) or [""])[0]):
                w = re.search(r"\(([^()]*)\)", s1); out[(p, n)] = (t, False, w.group(1) if w else ""); prev = t; WHY32[(item, p, n)] = "marĝena vorto"; continue
            s = s1
        m = GARB32.match(s)
        if m and not BARE32.match(s) and re.search(r"\d|[oO0]{2}", m.group("g")) and not re.search(r"[a-zà-ž]{4}", re.sub(r"[obvcĥŝ]", "", m.group("g"))) and not NOT32.search(m.group("t")):
            t = m.group("t").strip(" ,.'’"); k = max(kn.get(f32(t), 0), kn.get(f32(HEAD32.sub("", t)), 0))
            if k >= 2 and ahead(i, 60) < 99: t = town32(t, prev, ""); out[(p, n)] = (t, True, (m.group("w") or "").strip("()")); prev = t; WHY32[(item, p, n)] = "misa nombro"; continue
        m = BADFIG32.match(s)
        if m and year >= 1929 and not BARE32.match(s) and re.search(r"[\doO]{2}", m.group("g")) and kn.get(f32(m.group("t")), 0) >= 1 and not NOT32.search(m.group("t")) and not STREET32.search(m.group("t")) and ahead(i, 2) < 99:
            t = town32(m.group("t"), prev, "", False); out[(p, n)] = (t, False); prev = t; WHY32[(item, p, n)] = "misa nombro"; continue
        m = ALONE32.match(s) if year >= 1929 and seen and not re.search(r"\d", s) else None
        if m and not STREET32.search(m.group("t")) and not COUNTRY32.search(m.group("t")) and not HEAD32.match(m.group("t") + " X") and ". " not in re.sub(r"\b(?:St|S)\. ", "", m.group("t")) and i + 1 < len(seq) and PLAIND32.match(seq[i + 1][2]) and not COUNTRYISH.search(s):
            t = m.group("t").strip(" ,.'’"); pre = seq[i - 1][2] if i else ""; k = max(kn.get(f32(t), 0), kn.get(f32(HEAD32.sub("", t)), 0))
            closed = not pre or bool(re.search(r"[.)”“»\]]\W{0,3}$", pre)) or pre.isupper() or not re.search(r"[a-zà-ž]{2}", pre) or bool(re.match(r"^\W{0,3}[A-ZÀ-Ž][\w-]+(?:\W+[A-ZÀ-Ž][\w-]+)?$", pre))
            if len(f32(t)) >= 3 and not NOT32.search(t) and not not_a_town(t) and not (t.isupper() and len(t) > 4) and (closed or k >= 4) and (k or not prev or f32(prev)[:1] <= f32(t)[:1] or closed and pre.isupper()):
                t = town32(t, prev, "", False); out[(p, n)] = (t, False); prev = t; WHY32[(item, p, n)] = "sen nombro"; continue
        s = re.sub(r"(?<=\d)([.,]?)\s*\([^()]*\)\W*$", ".", s)
        g = re.match(r"^(\W{0,4}[A-ZÀ-Ž][^():;\d]{2,38}?\.\s*)([rlIı\doO][rlIı\doO .,]{3,10}[\doO])(\.?\s*[—–].*)$", s)
        if g and kn.get(f32(HEAD32.sub("", g.group(1).strip())), 0) >= 4 and re.search(r"\d|oo", g.group(2)): s = g.group(1) + re.sub("[rlIı]", "1", g.group(2)) + g.group(3)
        if ROLE32.match(s) and not re.match(r"^\W{0,3}[A-ZÀ-Ž][\wÀ-ž-]{3,}\.\s*[—–]", s): continue
        before = seq[i - 1][2] if i and seq[i - 1][0] == p else ""
        if re.search(r"(?:[-,„(]|\b(?:de|la|en|ĉe|kaj|al|el|str|rue|via|calle))\W{0,1}$", before.rstrip(" |")) and not re.search(r"[.)]\W{0,2}$", before): opened = True
        else: opened = False
        nxt = next((x for x in brk[i + 1:i + 40] if x), "")
        m = BARE32.match(s)
        if m:
            t = m.group("t").strip(" ,.'’"); pop = re.sub(r"\D", "", re.sub("[oO]", "0", m.group("n")))
            if len(f32(t)) < 3 or len(t.split()) > 6 or NOT32.search(t) or STREET32.search(t) or len(pop) < 3: continue
            k = max(kn.get(f32(t), 0), kn.get(f32(HEAD32.sub("", t)), 0)); far = ahead(i, (60 if k >= 4 else 14) if m.group("rest") else 3)
            shape = bool(POP32.fullmatch(re.sub("[oO]", "0", m.group("n")).strip(" .,"))); dot = s[m.end("t"):m.start("n")].strip()[:1] == "."
            if not shape and not (k >= 4 and m.group("rest")): OFF32.append((item, p, n, t, k, far, "popolo", opened, s[:80])); continue
            fit = (not prev or f32(prev)[:1] <= f32(t)[:1]) and (not nxt or f32(t)[:1] <= f32(nxt)[:1])
            if re.match(r"1[4-9]\d\d\s*[-—–]+\s*\d\d", s[m.start("n"):]) or s.rstrip(" |.").endswith(")"): continue      # a person's years, a note's end
            first = dot and not opened and len(pop) >= 4 and (re.search(r"\d[ .,'’]+\d{3}\b|[0oO]{2}\W*$", m.group("n")) is not None) and far <= (4 if m.group("rest") else 1)   # a country's first town, the alphabet falling back
            big = k >= 3 and dot and shape and len(pop) >= 4 and not opened   # «Paris. 2 900 000. — Antikve: Lutetia …», its note of a page or more
            if big or far < 99 and (k >= 2 or first or fit and not opened and (len(pop) >= 4 or far == 1)): t = town32(t, prev, nxt); out[(p, n)] = (t, bool(m.group("rest"))); prev = t
            elif len(pop) >= 4: OFF32.append((item, p, n, t, k, far, fit, opened, s[:80]))
            continue
        m = NAME32.match(s)
        if m and ahead(i, 2 if not m.group("rest") else 6) < 99 and not opened:
            t = m.group("t").strip(" ,.'’"); k = kn.get(f32(t), 0)
            if len(f32(t)) < 4 or NOT32.search(t) or not_a_town(t): continue
            if int(re.search(r"19\d\d", item).group()) < 1929 and not before.rstrip(" |").endswith((".", ")", "]")): continue   # an address's end
            if k < 2 and m.group("rest") and year >= 1929 and ahead(i, 4) < 99:
                if re.match(re.escape(m.group(0)[:m.end("t") - m.start()]) + r"\s*\.\s*[—–]", m.group(0)) and not re.match(r"(?:Haveno|Weisse Elster|Djumatata|Pensiono|Masehinen|McNeill)", t):
                    t = re.sub(r"[ .]+(?:[a-zA-Z]{1,3} )?[\w.]*\d[\w ]*$", "", t) if re.search(r"\d", t) else t
                    t = town32(t, prev, nxt, False); out[(p, n)] = (t, True); prev = t; WHY32[(item, p, n)] = "noto sen nombro"; continue
                OFF32.append((item, p, n, t, k, "noto", prev, opened, s[:70]))
            if k >= 2 and (not prev or f32(prev)[:1] <= f32(t)[:1]) and (not nxt or f32(t)[:1] <= f32(nxt)[:1]): t = town32(t, prev, nxt); out[(p, n)] = (t, bool(m.group("rest"))); prev = t
    return {k: (SPELL32.get(v[0], v[0]), *v[1:]) for k, v in out.items()}

def parse(item, a, b):
    """[(pdf, line no., town, where, code, text)] for each person line, wrapped lines joined; and the lines not known."""
    if LATE: return parse33(item, a, b)
    pages = DX.page_lines(item)
    out, unknown, town, where = [], [], "", ""
    gloss, held32 = False, None
    eg_tail = None   # (pdf, line) of the last line joined into the society block in hand
    bare, note = (bare32(item, a, b) if SET == "c32" else {}), False   # the town lines without a bracket
    fullat, seen32, early = (0, 0), 0, bool(re.search(r"192[0-8]", item)); full = -1   # how many rows stood when the last full town line was read: no person under it yet
    for p in range(a, b + 1):
        if p > a and mixed(pages.get(p - 1, [])): town, where = "", ""
        for n, l in pages.get(p, []):
            s = clean(l)
            if not s or junk(s): continue
            if SET == "oficiala" and (lt := line_town(int(re.search(r"19\d\d", item).group()), p, s)): town, where = lt; continue
            if SET == "c32": s = stray32(s)
            seen32 += 1
            if SET == "c32":   # KEEP32: the town stands again after the line that wiped it
                if held32: town, where = held32, ""
                f, kk = re.sub(r"\W", "", s), [k for k in KEEP32 if k[1] == p and str(k[0]) in item]
                hk = next((k for k in kk if f.startswith(k[2])), None); held32 = KEEP32.get(hk)
                if hk: KEEPHIT32[hk] += 1
            if SET == "c32" and (p, n) not in bare: s = tidy32(s)
            istown = SET == "c32" and townline32(s)
            if (p, n) in bare:
                town, where, gloss, eg_tail, note = bare[(p, n)][0], (bare[(p, n)][2:] or ("",))[0], False, None, True
                m = re.search(r"[—–-]\s*((?:VD|SD|D)\s*[:;].*)$", s)   # «Engelfangen. — D: Ludwig Luckenbill, …»
                if not m: continue
                s = m.group(1)
            if note:   # the town's own note, over one line or more: no address runs on past a town line
                if ROLE32.match(s) or ROLE.match(s) or FDRX.match(s) or CDRX.match(s) or EGRX.match(s) or VCDRX.match(s) or DROLE.match(s) or DROLE2.match(s) or OFFICE.match(s) or brk32(s) and (known32().get(f32(brk32(s)), 0) >= 2 or re.search(r"[)\]]\.?\s*\d", s)): note = False
                else: unknown.append((p, n, s)); continue
            if SET == "c32":
                # the town's note in square brackets, over one line or more, and a note in round brackets: no person
                # (1928 PDF 300: the note's lines out of order and its «]» lost, so a role line or a town line ends it)
                if gloss and (ROLE.match(s) or FDRX.match(s) or CDRX.match(s) or EGRX.match(s) or TOWNISH.match(s) or DROLE2.match(s)):
                    gloss = False
                elif gloss or GLOSS.match(s):
                    gloss = "]" not in s; continue
                if PNOTE.match(s) and not ROLE.match(s): continue
                if EGRX.match(s): out.append([p, n, town, where, "EG", s]); eg_tail = (p, n); continue
                # a society line whose «EG:» was lost or printed on the next group (Gent 1926 PDF 233: «“Genta Grupo” (B. L.
                # E.) Adr.: A. MAERTENS, 9 rue» after a VD line, joined to her address, and the block's «… Boulevard du
                # Jardin» / «Zoologique (Mk 18½ h.).» read as the town «Zoologique»): a line opening with a quoted name and
                # then «Adr.» or «Ejo», outside a society block, opens one
                if (re.match(r"^\W{0,3}[“„\"«][^”\"»]{2,60}[”\"»]\s*\.?\s*(?:\([^)]{1,20}\)\s*)?\.?\s*(?:Adr|Ejo)\b", s)
                        and not (out and out[-1][4] == "EG" and eg_tail and eg_tail[0] == p and 0 < n - eg_tail[1] <= 2)):
                    out.append([p, n, town, where, "EG", "EG: " + s.lstrip("|- ")]); eg_tail = (p, n); continue
                # A TOWN'S SOCIETY BLOCK KEPT WHOLE (2026-12-16 02:1x, Ezri; Miles's blind 40 on the society lines): after «EG:»
                # a town's further groups follow one a line, each opening with its name in quotes («“Laborista Societo Esp.”
                # Adr.: G. A. SCHEP, J. v. Lennep-» / «straat 246. Ejo: …»), with «Ejo:» or «Adr.» lines and wrapped
                # lines between. The quoted line went to the unknown lines and only its wrapped end was joined, to the
                # address before it (WENSEL's «Fagelstraat 79. straat 246.», PRZYTULLA's «Kaiserstrasse. strasse 18.»,
                # Kristiania 1920's «HOLDT, Akersbakken 25e …» under the first group); and a line ending a group unfinished
                # was read as a town («Miladinovi (M kaj V 19—20 h.). “Estonto” grupo de lern-», Burgas 1928, lost).
                # Each such line is now joined to the block in order, the groups split later by the society tool.
                if (out and out[-1][4] == "EG" and eg_tail and eg_tail[0] == p and 0 < n - eg_tail[1] <= 2
                        and not (ROLE.match(s) or FDRX.match(s) or CDRX.match(s) or VCDRX.match(s) or DROLE.match(s) or DROLE2.match(s) or OFFICE.match(s))):
                    prev = out[-1][5].rstrip(" |")
                    unfinished = not prev.endswith((".", ")", ".)", ".]"))
                    # the next town's line is never taken (the first trial swallowed it after a block ending «… |» or
                    # unpunctuated, and its people kept the town before: 335 more held «nur la familia nomo»); a
                    # bracket of meeting hours («(M kaj V 19—20 h.)») is not a town's
                    tm = TOWN.match(POPTAIL.sub("", POP.sub("", s)))
                    townline = bool((tm and not re.search(r"\bh\b", tm.group("where")))
                                    or re.search(r"[)\]]\.?\s*\d[\d .,]{2,}\.?\s*\|?\s*$", s))
                    # a group's name in quotes before its bracket is no town heading (Miles 2026-12-16 10:3x: Essen 1929
                    # «„Ika“ (,Internacio Katolika“), loka grupo. Adr.: …», München 1923 «“Loka grupo de Ilepo” (Internacia
                    # Ligo Esp. PoStofieistoj).», Mannheim 1929 «„Laborista Grupo“ (G.L.E.A. — S.A.T.) Adr.:» cut their
                    # blocks and lost Hinsenkamp, Jacob and Albert): a line with «Adr»/«Ejo», or opening with a name in closed
                    # quotes, is a group; not a society's word alone (the trial 11:1x took 1928's «Drognens (Svislando, Fribourg).
                    # — [Instituto por edukado.)» for a group by «Instituto»), and not one stray quote («“Rovereto (Italio, …)»)
                    if townline and (re.search(r"\b(?:Adr|Ejo)\b", s) or re.match(r"^\W{0,3}[“„\"”«‚][^“„\"”«»]{1,80}[“”\"»]", s)):
                        townline = False
                    # a town line is never joined, whatever it opens with (the first harvest, 2026-12-16 03:4x: «ŝ Valencia (Hispanio
                    # Valencia).» by its lower-case OCR letter and «“Rovereto (Italio, …). 15700.» by its stray quote were
                    # joined to the block before, and Pino, Planells and Mondini went to the town before it, nine lines missing)
                    if not townline and (prev.endswith("-") or re.match(r"^\W{0,3}[“„\"”«]|^\W{0,3}(?:Ejo|Adr)\b|^[a-zà-ž]", s) or unfinished):
                        out[-1][5] = (prev[:-1] if prev.endswith("-") else prev + " ") + s.lstrip("|- ")
                        eg_tail = (p, n); continue
                m = FDRX.match(s)
                if m:
                    FIELD[(item, p, n)] = (m.group("field") or "").strip()
                    out.append([p, n, town, where, "FD", DISTRICT.sub("", m.group("rest").strip())]); continue
                m = VCDRX.match(s)
                if m: out.append([p, n, town, where, "VĈD", DISTRICT.sub("", m.group("rest").strip())]); continue
                m = CDRX.match(s)
                if m: out.append([p, n, town, where, "ĈD", DISTRICT.sub("", m.group("rest").strip())]); continue
                m = DROLE.match(s)
                if m:
                    c = re.sub(r"\s", "", m.group("code")).replace("C", "Ĉ")
                    out.append([p, n, town, where, c if c in ("VĈD", "ĈD", "VD", "SD") else "D", m.group("rest").strip()]); continue
                m = DROLE2.match(s)
                if m:
                    c = re.sub(r"\s", "", m.group("code")).replace("C", "Ĉ")
                    if c == "FD": FIELD[(item, p, n)] = m.group("district").strip()
                    out.append([p, n, town, where, c if c in ("VĈD", "ĈD", "VD", "SD", "FD") else "D", m.group("rest").strip()]); continue
                # an address run on to the next line that holds a bracket («…, Rue des» / «) Villas (Vernet).»), read as a
                # town line: the line before ends unfinished (a hyphen, a comma, a word that cannot end an address)
                if (out and out[-1][0] == p and n - out[-1][1] <= 2 and out[-1][4] != "EG" and runs_on32(s, out[-1], town, where)
                        and re.search(r"(?:-|,|(?i:\b(?:des|de|du|la|le|les|del|di|van|von|der|den|the|of|am|an|im|rue|via|calle|str|st)))\s*$", out[-1][5])):
                    out[-1][5] = (out[-1][5][:-1] if out[-1][5].endswith("-") else out[-1][5] + " ") + s.lstrip(") |"); continue
            t = s
            opens = False
            if SET == "c32" and re.search(r"[)\d.]\s*\[", s):
                # the town's note begun on the town line («Colombes (Franclando, Seine). 80000. [presejoj.»): cut, and its
                # following lines skipped as a note if it does not close there
                opens = "]" not in s.split("[", 1)[1]
                t = re.sub(r"(?<=[)\d.])\s*\[.*$", "", s)
            t = POPTAIL.sub("", POP.sub("", PAGENO.sub("", t)))
            # a colon before the town's bracket («Balaton: (Usono, Minnesota).»: the second accuracy check, 2026-10-29,
            # line 1, PETERSON filed under Balakovo, the town before)
            t = re.sub(r"^(\W{0,3}[A-ZÀ-Ž][^():;]{1,45}?)\s*:\s*(?=[(\[])", r"\1 ", t)
            m = TOWN.match(t)
            if m and SET == "c32" and ADDR32.search(m.group("town")): m = None   # an address's end, no town
            # A LINE OF THE TOWN'S NOTE IS NO NEW TOWN before the town's first person («Alessandria (Italio). 80000.» / «Borsalino (ĉapeloj) …»: BORSALINO had
            # taken Alessandria's delegates)
            weak = SET == "c32" and full == len(out) and town and (fullat[0] == p or early) and seen32 - fullat[1] <= 40 and not VIDU32.search(s) and not re.search(r"[)\]]\W*[\doO][\doOıl .,]{2,}", l) and not any(CTRY32.search(g) for g in re.findall(r"[(\[]([^()\[\]]*)", s)[:1]) and not ROLE.match(s) and not inplace32(s, town)
            if m and weak and not m.group("run"): unknown.append((p, n, s + "   [the town's note: the town kept]")); continue
            if istown and m and not ROLE.match(s) and country32(s): full, fullat = len(out), (p, seen32)
            # (DO10, Miles, 2026-12-19, the editor): a person's line whose address ends in a bracketed note was read as
            # a town line, «GILLET, 4, rue des Petits-Champs. (Mondumaj kunvenoj.)» (1912 Paris, PDF 123, the last of its
            # sub-delegates): a «town» holding a comma and a house number is an address, so the line goes on to the code
            # carried over. The Oficiala only: cupel 32's set (Ezri's c32i) is left as it is until measured
            if m and SET != "c32" and re.search(r",\s*\d", m.group("town")):
                m = None
            tw = None
            if SET == "c32" and m:
                # the population after a full stop inside the town («Bruxelles-Brussel. 215 000», «Danzig. 280000. —»)
                # and a stray figure after it («Trzebinia 2 (Polio, Krakow).», «Toronto 4»)
                tw = re.sub(r"\.\s*[»„\"“]?\s*\d[\d\s.,]*(?:[.—–-]\s*)*$", "", m.group("town").strip(" ,."))
                if not not_a_town(tw): tw = re.sub(r"\s+\d{1,4}$", "", tw).strip(" ,.")
                if not_a_town(tw):
                    unknown.append((p, n, s + "   [no town: the town cleared]"))
                    prev = out[-1][5].rstrip(" |") if out else ""
                    if (out and out[-1][0] == p and n - out[-1][1] <= 2 and out[-1][4] != "EG" and prev
                            and not prev.endswith((".", ")"))):
                        out[-1][5] += " " + s; continue   # an address run on («Rua Cap. Avelino» / «Carneiro 351 (Penha).»)
                    town, where = "", ""; continue
            if m and not ROLE.match(s):
                town, where = m.group("town").strip(" ,."), m.group("where").strip(" ,.)]")
                if tw: town = tw
                gloss = opens
                if not m.group("run"): continue
                s = m.group("run")
            if OFFICE.match(s): out.append([p, n, town, where, "E.-O", s]); continue
            m = ROLE.match(s) or ROLE2.match(s)
            if m:
                rest = m.group("rest").strip()
                if SET == "c32": rest = DISTRICT.sub("", rest)
                out.append([p, n, town, where, code_of(m.group("code")), rest]); continue
            m = ROLE3.match(s)
            if m:
                out.append([p, n, town, where, "D", f"{m.group('ini')}. {m.group('rest').strip()}"]); continue
            # THE CODE CARRIED OVER (the editor, 2026-10-29, of «E.-L. KEARNEY, 33, Oakhill Rd. Putney. S. W.»): in the big
            # towns the sub-delegates after the first are printed without «SD :» (1912 London PDF 113, Paris PDF 123,
            # Sydney PDF 137), one a line under the town: a line with a surname in capitals and a comma, after a person
            # of the same town, takes that person's code
            if (out and out[-1][2] == town and town and out[-1][4] != "E.-O" and n - out[-1][1] <= 3
                    and re.match(r"^\W{0,3}(?:[FS]\^?-?ino\s+|S\^?-?ro\s+|D\^?-?ro\s+)?(?:[A-ZÀ-Ž][\wà-ž.'’-]*\s+){0,3}[A-ZÀ-Ž]{3,}[A-ZÀ-Ž'’ -]*,", s)):
                out.append([p, n, town, where, out[-1][4], s]); continue
            if weak and not OFFICE.match(s) and (TOWN2.match(t) or TOWN3.match(t) or COUNTRYISH.search(t) or TOWNISH.match(t)): unknown.append((p, n, s + "   [the town's note: the town kept]")); continue
            m = TOWN2.match(t)
            if m and re.search(r"\)\.?$", t):
                town, where = m.group("town").strip(" ,.\"“'’"), m.group("where").strip(" ,.)]"); continue
            # a wrapped line: the person's address run on («… Hendrik Pontop-» / «pidansgade.»)
            if out and out[-1][0] == p and n - out[-1][1] <= 3 and not out[-1][5].endswith(".") and runs_on32(s, out[-1], town, where):
                out[-1][5] = (out[-1][5][:-1] if out[-1][5].endswith("-") else out[-1][5] + " ") + s; continue
            if out and out[-1][0] == p and n - out[-1][1] <= 3 and re.match(r"^[a-zà-ž\d]|^Str\b", s) and runs_on32(s, out[-1], town, where):
                out[-1][5] = out[-1][5] + " " + s; continue
            m = TOWN2.match(t) or TOWN3.match(t)
            if m and SET == "c32" and not_a_town(m.group("town").strip(" ,.\"“'’")):
                # (DO2, 2026-12-17: Bern's note line «Kongreso de Esperanto 1913. Radiostacio.», «Radiostacio» taken for a
                # country word: a TOWN2 or TOWN3 «town» not_a_town refuses is a line of a town's note; the town stays only
                # where no person has been read under it yet (the note follows its own town's line), else the note is a
                # lost town's and the town is cleared, as in the TOWN path (the comparison of 20:4x: ruled by the editor under
                # Wels, Helsinki's «Universitato. Teknika altlernejo» under Aggelby)
                if out and town and out[-1][2] == town:
                    town, where = "", ""; unknown.append((p, n, s + "   [a note's line, not a town: the town cleared]")); continue
                unknown.append((p, n, s + "   [a note's line, not a town: the town kept]")); continue
            m = TOWN2.match(t)
            if m:
                town, where = m.group("town").strip(" ,.\"“'’"), m.group("where").strip(" ,.)]"); continue
            m = TOWN3.match(t)
            if m:
                town, where = m.group("town").strip(" ,.\"“'’"), m.group("where").strip(" ,.)]'"); continue
            if COUNTRYISH.search(t) and ":" not in t:
                town, where = "", ""; unknown.append((p, n, s + "   [the town cleared]")); continue
            if TOWNISH.match(t) and ":" not in t and not re.search(r"\d", t):
                town, where = "", ""; unknown.append((p, n, s + "   [the town cleared]")); continue
            unknown.append((p, n, s))
    if SET == "c32": town_from_address(out)
    return out, unknown

# the capitals and big towns whose own town line is often lost in its long note (1927–1934: Berlin's districts, Wien's)
BIGTOWNS = set("Berlin Wien Paris Praha London Budapest Warszawa København Kobenhavn Stockholm Bruxelles Amsterdam Roma Madrid "
               "Barcelona Lisboa Tokio Moskva Riga Tallinn Helsinki Oslo Bern Genève Zürich Leipzig Dresden München Hamburg "
               "Beograd Zagreb Sofia Bratislava Brno Kraków Krakow Lwów Lwow Łódź Lodz Kaunas Antwerpen Rotterdam".split())

def town_from_address(out):
    """A person with no town (the town line not read, or cleared by the town mend) takes the town their own address ends
    with, where that is a town the volume prints as a town line: «Dlouha 53, Praha I.», «Jungmannova 61I, Praha-Smichov.»,
    «Paris XVII.», «Berlin-Köpenick.»; the town must open the address's last part, never a street's name («Rue de Paris
    6»). The address is the line itself: «where» stays empty."""
    known = {r[2] for r in out if r[2] and len(r[2]) >= 4 and not_a_town(r[2]) is False} | BIGTOWNS
    # (DO2, 2026-12-17: Stockholm 1927 PDF 408, Nylen's group line kept Steyr after the delegate above it was moved to
    # Stockholm, its own address ending in Huddinge) a row after an override, on the same page with the same parsed town
    # (no town line between), takes the same override
    carry = None
    for r in out:
        if carry and r[0] == carry[0] and r[2] == carry[1]:
            ADDRESS_TOWN.append((r[0], r[1], r[2], carry[2], r[4] + " (carried)")); r[2] = carry[2]; continue
        if carry and (r[0] != carry[0] or r[2] != carry[2]): carry = None
        if r[4] == "EG":
            # a society's address: the «Adr.» field to its next mark (2026-12-16, Wichert's Berlin-Mitte group, 1930-1931,
            # «Adr.: Ernst Wichert, Göhrenerstr. 14, Berlin N 58. Ejo: …», under «Potsdamer Platz» from Berlin's note)
            a_ = re.search(r"\bAdr\b\.?\s*:?\s*(.*?)(?:\.\s*(?:Ejo|Tel|Adr)\b|[;|]|\s[“„\"]|$)", r[5])
            if not a_: continue
            text = a_.group(1)
        else:
            text = r[5]
        last = re.split(r",\s*", text.strip(" .;|"))[-1].strip()
        m = re.match(r"^([A-ZÀ-Ž][\wÀ-ž'’]+(?:[ -][a-zà-ž]{1,3}[ -][A-ZÀ-Ž][\wÀ-ž'’]+)?)(?:-[\wÀ-ž]+)?(?:\s+(?:[A-Z]{1,2}\.?\s?\d{1,3}|[IVXL]+\.?|\d{1,2}))?\.?$", last)
        if not m or m.group(1) not in known: continue
        if not r[2]:
            if r[4] != "EG": r[2] = m.group(1)
        # THE ADDRESS'S BIG TOWN OVER THE TOWN BEFORE (2026-12-16, the build debt of 00:0x): where a capital's or big
        # town's own town line is lost in its long note, its people keep the town before; an address ending in one of
        # BIGTOWNS, other than the parsed town and not its district («Berlin-Köpenick» under Berlin), wins
        elif m.group(1) in BIGTOWNS and m.group(1) != r[2] and not r[2].startswith(m.group(1)) and m.group(1) not in r[2]:
            # only where the town before is the one the lost line follows (the list is alphabetical: «Prachatice» before
            # «Praha», «Waidhofen a. Thaya» before «Wien», «Dölzschen» before «Dresden»; first letter alike, the big
            # town after it), or no town at all («Potsdamer Platz», «Pantheon, Dôme des Invalides»): the first trial,
            # 113 overrides, also moved Volterra, Costermansville and Yetholme to capitals and Orléans to Paris
            fold = lambda s_: unicodedata.normalize("NFKD", s_).encode("ascii", "ignore").decode().lower()
            big, old = fold(m.group(1)), fold(r[2])
            after = big[:1] == old[:1] and big > old
            junk_ = not_a_town(r[2]) or bool(re.search(r",|\b(?:Platz|Grupo|Esp|Soc|Asocio|Komitato|Instruista|Sveda)\b", r[2]))
            if after or junk_:
                ADDRESS_TOWN.append((r[0], r[1], r[2], m.group(1), r[4]))
                carry = (r[0], r[2], m.group(1))
                r[2] = m.group(1)
            else:
                ADDRESS_TOWN_KEPT.append((r[0], r[1], r[2], m.group(1), r[4]))

ADDRESS_TOWN = []   # (pdf, line, the parsed town, the address's town, code): each override, for the review
ADDRESS_TOWN_KEPT = []   # the same, where the town before was kept (not before the big town, and a town)

def load_hits(path, items):
    """directory-extract.py's load_hits, these items only (the directories' search, 1.5 GB, holds every directory); PATH
    may name several hits files, comma-separated (1913–1914 searched again after the re-cut, 2026-10-29): a later file's
    items replace an earlier file's hits on them (the old run-together reading kept out)."""
    h = collections.defaultdict(lambda: collections.defaultdict(dict))
    keys = tuple(f"\t{i}\t" for i in items)
    for one in path.split(","):
        hh = load_one(one, keys, collections.defaultdict(lambda: collections.defaultdict(dict)))
        mine = {k[0] for k in hh}
        for k in [k for k in h if k[0] in mine]: del h[k]
        h.update(hh)
    return h

def load_one(path, keys, h):
    # a hits file gzipped once dormant (cupel 32's 2.4 GB, 2026-12-15, the editor) is read as it lies
    import gzip
    with (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")) as fh:
        rows = csv.reader((l for l in fh if l.startswith("person\titem\t") or any(k in l[:300] for k in keys)), delimiter="\t", quoting=csv.QUOTE_NONE)   # 2026-11-10: the roster bug
        hd = next(rows); ix = {k: i for i, k in enumerate(hd)}
        for r in rows:
            if len(r) < len(hd) or r[ix["tier"]] not in ("exact", "near", "confusion") or not r[ix["page"]].isdigit(): continue
            d = h[(r[ix["item"]], int(r[ix["page"]]))][DX.norm(r[ix["as_read"]])]
            if d.get(r[ix["person"]]) != "exact": d[r[ix["person"]]] = r[ix["tier"]]
    return h

# A PARTICLE INSIDE A NAME IS NO SURNAME (Ezri, 2026-12-20, Ezri agreed to the proposed rule: «JOHANNES VAN DEN HOUT» of Ootmarsum had gone to DEN, a Mr Den of
# Shanghai): where another word follows it, it reaches no profile of one word; «Z. M. Den» still reaches DEN, «de Beus» its DE BEUS
PARTICLE = {"den", "der", "ten", "ter", "van", "von", "vom", "zum", "zur", "del", "dos", "das", "della"}
def particle(w, name): return DX.norm(w) in PARTICLE and bool(re.search(r"(?<!\w)" + re.escape(w) + r"[\s'’-]+[^\W\d_]{2,}", name, re.I))

STREET = {"strasse", "straat", "street", "strato", "avenue", "avenuo", "gatan", "platz", "place", "placo", "ulica", "calle", "square", "boulevard", "villa"}
def plain_caps(t):
    """accents off, a word in capitals as a name («GIOVANNI» → Giovanni)"""
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    return re.sub(r"\b(?!UEA\b|IEL\b|SAT\b)[A-Z][A-Za-z]*[A-Z][A-Za-z]*\b", lambda m: m.group(0).capitalize() if len(m.group(0)) >= 3 else m.group(0), t)
def given(text, sur):
    """the given names or initials set before this surname, in order («V. C. Nixon», «Violet C. Nixon», «Villa, J. M. de»), each run of them once"""
    import forename_evidence as FE
    t = plain_caps(text); one = r"(?:[A-Z][a-z]+|[A-Z])\b\.?"
    part = r"(?:(?i:van|von|der|den|de|del|da|do|dos|di|du|la|le|ten|ter)\s+)*"; out = []
    for m in re.finditer(r"(?<![\w-])((?:" + one + r"[\s-]*){1,4})" + part + r"(?i:" + re.escape(sur) + r")(?!\w)|(?<!\w)(?i:" + re.escape(sur) + r"),\s((?:[A-Z]\.[\s-]*){1,4})", t):
        g = [x for x in re.findall(r"[A-Z][a-z]*", re.sub(one + r"(?=-?(?:ro|ino)\b)", "", m.group(1) or m.group(2))) if not FE.is_title(x) and x.lower() not in FE.HON and DX.norm(x) not in PARTICLE]
        if g: out.append(g)
    return out
def by_initials(label, name, w, tw, head):
    """INITIALS ON A PROSE LINE THAT GIVES THE TOWN (Ezri, 2026-12-20): Ezri ruled that a name with two or more initials is joined when every initial matches, and one with a
    single initial only when nobody else of that surname in that town has a forename with the same letter (else it is held with «?»); Ezri ruled that initials alone are no ground for a join where the town is not given"""
    import forename_evidence as FE
    toks = re.findall(r"[^\W\d_]+", "".join(c for c in unicodedata.normalize("NFD", head) if unicodedata.category(c) != "Mn"))
    if not toks: return ""
    sur, before = toks[-1], name.split(w)[0] if w in name else ""
    if "," in name and not before.strip(): before = name.split(",", 1)[1]
    mine = [x for x, dot in re.findall(r"\b([A-Za-z]+)(\.?)", re.sub(r"(?i)\b[sfd]-?(?:ro|ino)\b\.?", " ", plain_caps(before))) if x[0].isupper() and not (dot and len(x) >= 4)
            and not FE.is_title(x) and x.lower() not in FE.HON and DX.norm(x) not in PARTICLE and x.lower() not in ("de", "da", "do", "di", "du", "la", "le")]
    if not mine: return ""
    W = lambda t: set(re.findall(r"[a-z]{4,}", DX.fold(t))); single = False
    for l in DX.profile(label)[1].split("\n"):
        if not l.startswith("- $$$") or "en la profilo⟧" in l or not PROSERX.search(l): continue
        body = re.split(r" · (?:uea|iel)-jarlibro-", l.split("$$$", 2)[2])[0]
        if not tw & W(body): continue
        for g in given(body, sur):
            g = [x for x in g if x.lower() not in tw]; n = min(len(g), len(mine))
            # a written-out forename on both sides must be one name; else the letters
            if not n or any((len(a) > 2 and len(b) > 2 and FE.match(a, b) not in ("same", "form")) or a[0] != b[0] for a, b in zip(mine, g)): continue
            if n >= 2: return "INICIALOJ " + " ".join(x[0] + "." for x in g[:n]) + ", la urbo"
            single = g[0][0]
    if not single: return ""
    # another bearer in that town with a forename of the same letter: over every line of the profile, the tools' too
    full = []
    for l in open(os.path.join(DX.PROFILES, label + ".md"), encoding="utf-8"):
        if l.startswith("- $$$") and tw & W(l): full += [g[0] for g in given(l.split("$$$", 2)[2], sur) if len(g[0]) > 2 and g[0][0] == single and g[0].lower() not in tw]
    if len(mine[0]) > 2: full.append(mine[0])
    groups = []
    for x in dict.fromkeys(full):
        for c in groups:
            if any(FE.match(x, y) in ("same", "form") or FE.slip(x, y) for y in c): c.append(x); break
        else: groups.append([x])
    return f"INICIALO {single}., la urbo" if len(groups) < 2 else f"?{single}.: alia portanto kun la sama litero ({', '.join(c[0] for c in groups)})"
def prose_meets(label, name, w, town, rest, how):
    """A PROSE LINE STILL MEETS THE RULE (Ezri, 2026-12-20): Ezri’s rule asks for an identical forename in full, together with a match of town, of address or of occupation, all on that one line.
    Returns what it meets beside the forename, or ''. The forenames by tools/forename_evidence.py, Jan and Johann one name."""
    import forename_evidence as FE
    import difflib
    head, text = DX.profile(label)[:2]; head = re.sub(r"\s*\(.*", "", head)
    fn = FE.forenames(name, FE.head_tokens(head)); full = [x for x in fn if len(x) > 2] if isinstance(fn, list) else []
    W = lambda t: re.findall(r"[a-z]{4,}", DX.fold(t))
    tw = {max(W(x), key=len) for x in [re.sub(r"\([^()]*\)", " ", town)] + re.findall(r"«([^»]+)»", how) if W(x)}
    tw = {x for x in tw if not re.search(r"(?:ujo|lando|usono)$", x)}; look = ""   # a country is no town («Rumanujo», Josef Halász, 1930 PDF 374)
    chunks = rest.split(" | "); trade = {w[:6] for r in chunks if occupation(r) for w in W(r) if len(w) >= 6}
    addr = {w for r in chunks if not occupation(r) for w in W(r) if len(w) >= 5} - STREET - tw
    for l in text.split("\n"):
        if not l.startswith("- $$$") or "en la profilo⟧" in l or not PROSERX.search(l): continue
        c, _per = FE.scan([l], head, ())
        if not any(isinstance(k, str) and len(k.strip("()")) > 2 and FE.match(p, k) in ("same", "form") for p in full for k in c): continue
        b = set(W(l.split("$$$", 2)[2].split(" · uea-jarlibro-")[0].split(" · iel-jarlibro-")[0]))
        if tw & b: return "PLENA ANTAŬNOMO, la urbo"
        if any(difflib.SequenceMatcher(None, x, y).ratio() >= 0.85 for x in addr for y in b): return "PLENA ANTAŬNOMO, la adreso"
        if trade & {w[:6] for w in b if len(w) >= 6}: look = "?PROFESIO: plena antaŭnomo kaj la profesio, por rigardo"   # (Ezri, 2026-12-20: Ezri explained that under the rule such cases are decided by a reader’s eye and not automatically)
    return by_initials(label, name, w, tw, head) or look
PROSEONLY = set()   # the candidates of the entry in hand that only a prose line bears out
def by_prose(item, p, label, name, w, town, rest, how):
    """a join the profile bears out only with its prose lines in sight: kept where one of them meets the rule, else held"""
    pr = DX.profile(label)
    if not how or DH is None or not any(l.startswith("- $$$") and "en la profilo⟧" not in l and PROSERX.search(l) for l in pr[1].split("\n")): return how
    lg, DH.SELF_KEY = os.environ.pop("DE_TOWNTEST_LOG", None), DX.SELF_KEY
    try: before = DH.borne_out(label, name, w, town)
    finally:
        if lg: os.environ["DE_TOWNTEST_LOG"] = lg
    if before: return how
    PROSEONLY.add(label)
    met = prose_meets(label, name, w, town, rest, how); ok = bool(met) and not met.startswith("?"); pl = os.environ.get("OJ_PROSELOG")
    if pl:
        with open(pl, "a", encoding="utf-8") as fh: fh.write("\t".join(("kept" if ok else "held", met or "-", item, str(p), label, name, town, how)) + "\n")
    return how if ok else ""

def stands32(ok, tiers, cands, name):
    """do these candidates give a join by themselves, by join()'s own steps?"""
    ok = DX.headings(DX.exact_over_forms(list(ok), tiers, cands), tiers, name) if ok else []
    if len(ok) > 1:
        eq = [pp for pp in ok if re.sub(r"[\W_]", "", DX.norm(pp)) == re.sub(r"[\W_]", "", DX.norm(cands[pp]))]
        if len(eq) == 1: ok = eq
    pr = DX.profile(ok[0]) if len(ok) == 1 else None
    return bool(pr) and tiers[ok[0]] == "exact" and "ambigu" not in pr[1].split("\n", 1)[0].lower() and not ok[0].endswith("ambiguous")

def join(hits, item, p, name, town, rest=""):
    """(label, verdict, how, candidates): as adresaro-extract.py's join."""
    ph = hits.get((item, p), {})
    cands, tiers = {}, {}
    for w in DX.surname_tokens(name):
        for person, tier in ph.get(DX.norm(w), {}).items():
            # A LABEL OF SEVERAL WORDS WANTS ITS OTHER WORDS IN THE ENTRY, or their initials (the repair of 2026-11-19, the
            # Catholic list's sample: «Michl Eduard» reached eduard-kuhnl by «Eduard», «Voge Rene» rene-lemaire by «Rene», each
            # borne out by the town alone; «Bolingbroke Mudie» still reaches mudie-bolingbroke, «Mencel R.» a ricardo-mencel).
            # A label of one word is not touched: the roster's variant spellings under it («Kaufmann» for KOFMAN) stand
            # (a first rule, «the word must be a word of the label», cost Ruslanda 28 joins and missed these two)
            lw = [re.sub(r"[\W_]", "", x) for x in re.split(r"[-_ ]", DX.norm(person)) if re.sub(r"[\W_]", "", x)]
            if particle(w, name) and (len(lw) < 2 or any(x not in PARTICLE and x not in {re.sub(r"[\W_]", "", DX.norm(y)) for y in re.split(r"[-\s]+", name)} for x in lw)): continue
            if len(lw) > 1:
                ew = {re.sub(r"[\W_]", "", DX.norm(x)) for x in re.split(r"[-\s]+", name) if x}   # «Altredo-Garcia» is two words (2026-12-08)
                ei = {x[0].lower() for x in re.findall(r"\b([A-ZÀ-Ž])\.", name)}
                wb = re.sub(r"[\W_]", "", DX.norm(w))
                if any(x != wb and x not in ew and x[:1] not in ei and x not in ("de", "del", "van", "von", "y", "la", "le", "da", "di") for x in lw): continue   # «del» (2026-12-08: «Adolfo pEt VALLE», del-valle)
            if len(DX.norm(w)) >= 3: cands.setdefault(person, w); tiers.setdefault(person, tier)
    PROSEONLY.clear()
    DX.WHY.clear(); DX.CTX = DX.entry_text(item, p, name)   # the address beside the name (Ezri, 2026-12-20)
    if DH is not None: DH.WHY.clear(); DH.CTX = DX.CTX   # the same address with the prose lines hidden, else a join by the address would pass for one by a prose line
    borne = {pp: by_prose(item, p, pp, name, w, town, rest, DX.borne_out(pp, name, w, town)) for pp, w in cands.items()}
    ok = [pp for pp, b in borne.items() if b]
    plain = [pp for pp in ok if pp not in PROSEONLY]   # (Ezri, 2026-12-20: Ezri clarified that the rule covers only joins newly made by way of a prose line): a join that stands without one is left as it is, a tie that is only held may be settled by one
    if len(plain) < len(ok) and stands32(plain, tiers, cands, name): ok = plain
    ok = DX.headings(DX.exact_over_forms(ok, tiers, cands), tiers, name)   # one exact name over its near forms (2026-11-15; 2026-12-20)
    # ONE PROFILE WHOSE LABEL IS THE WORD ITSELF over the strays that hold it (2026-11-19, the editor):
    # MUDIE over mudie-bolingbroke, CODORNIU over codorniu-y-starico, where both are borne out
    if len(ok) > 1:
        eq = [pp for pp in ok if re.sub(r"[\W_]", "", DX.norm(pp)) == re.sub(r"[\W_]", "", DX.norm(cands[pp]))]
        if len(eq) == 1: ok = eq
    label = ok[0] if len(ok) == 1 else ""
    pr = DX.profile(label) if label else None
    verdict = ("ne en la nomaro" if not cands else "held: du personoj" if len(ok) > 1 else "held: nur la familia nomo" if not ok
               else "held: profilo ambigua" if not pr or "ambigu" in pr[1].split("\n", 1)[0].lower() or label.endswith("ambiguous")
               else f"held: {tiers[label]} formo" if tiers[label] != "exact" else "line")
    return (label if verdict == "line" else ""), verdict, borne.get(label, ""), "; ".join(f"{pp} ({tiers[pp]}; {DX.shown_why(pp, name, borne[pp])})" for pp in cands)

# THE ESPERANTIAJ ENTREPRENOJ (parser a2; 2026-10-30, the editor: the yearbooks themselves prepared
# with the parsers, all four in the editor's order): the societies that joined U. E. A. as Entreprenoj, «Town. — Group. — P. : NAME ;
# S. : NAME ; K. : NAME. Adr. : …», their officers by the section's own key («P. = prezidanto. S. = sekretario. K. =
# kasisto. Dir. = Direktoro. Pos. = Posedanto.»), from the key to the heading «KOMERCAJ ENTREPRENOJ». 1911 prints its
# associations with no key nor section headings, after the delegates' index of towns (PDF 127, «Pri la Esperantiaj
# Asocioj vidu § 9, 14 de la Statuto.», the runbook's note at D4c), and no date of its own: dated by the yearbook's year.
# Else dated by the closing date the section gives itself
ENTR = {1911: (127, 134, "1911", None),
        1912: (154, 169, "1911-12-10", "kiuj aliĝis kiel Esperantiaj Entreprenoj antaŭ la 10 decembro 1911"),
        1913: (100, 112, "1913-01-01", "kiuj aliĝis kiel Esperantiaj Entreprenoj antaŭ la 1 januaro 1913"),
        1914: (107, 123, "1913-12-01", "kiuj aliĝis kiel Esperantiaj Entreprenoj antaŭ la 1 decembro 1913")}
# the volumes whose Entreprenoj still run two printed pages together (Miles's re-cut of 2026-10-29 took the delegates only)
# (1914 PDF 108–123 read two printed pages across one line, until Miles's re-cut at the gutter, chain
# 2026-10-30-cupel19c-2, RN-2026-10-31-2: every page's share of wide lines 0.00 after it, 0.24–0.57 before)
ENTR_RECUT = {}
STOPE = re.compile(r"KOMERCAJ\s+ENTREPRENOJ")
# a heading of kind «» pauses the reading until the next (1911's preface to the Entreprenoj, PDF 129)
KINDS = [(re.compile(r"Pri la Esperantiaj Asocioj"), "esperantia asocio"), (re.compile(r"Pri la Esperantiaj Entreprenoj"), ""),
         (re.compile(r"^\W{0,4}ESPERANTISTAJ\s+ORGANIZ"), "esperantista organizaĵo"), (re.compile(r"FAKAJ\s+SOCIETOJ"), "faka societo"), (re.compile(r"PROPAGANDAJ\s+ORGANIZ"), "propaganda organizaĵo"),
         (re.compile(r"^\W{0,4}GAZETOJ\b"), "gazeto"), (re.compile(r"NEESPERANTISTAJ\s+ORGANIZ"), "neesperantista organizaĵo")]
# a country's heading in capitals («5 AŬSTRIO-HUNGARUJO», «| a PELGUJO d»), no word in lower case of three letters
CHEAD = re.compile(r"\b([A-ZĈĜĤĴŜŬ][A-ZĈĜĤĴŜŬ-]{2,}(?:UJO|IO|ANDO|ONO|ADO))\b")
SUBHEAD = re.compile(r"^\W{0,4}(?:Lokaj\s+grupoj|Naciaj?\s+societoj?|Federacioj|Regionaj|Internaciaj)\b\W{0,8}\w{0,2}\W{0,4}$")
# a group's heading: «Lwow. — Societo Esperanto. P. : …», the town before the dash; or a society's name with no town,
# by its word for a body («Internacia Asocio de instruistoj. P. : Th. CART.»)
# the OCR's junk after the dash is passed over («Bourg-en-Bresse. — h Esperantista Grupo.», 1913 PDF 103); a town with a
# slash («Frankfurt a/M.»)
EHEAD = re.compile(r"^\W{0,4}(?P<town>[A-ZÀ-Ž][\wÀ-ž'’“”\" ./()-]{1,40}?)\s*[.,]?\s*[—–]+\s*(?:[a-z]{1,2}\s+|\W{1,3})?(?P<rest>[A-ZÀ-Ž«\"„].*)$")
# a group's heading the line-by-line read missed, inside an entry's text («… K. : X. Bourg. — Esperantista Grupo. P. : …»):
# the entry is split there
MIDHEAD = re.compile(r"(?<=[\s.;])(?P<town>[A-ZÀ-Ž][\wÀ-ž'’/-]{2,}(?:[ -](?:[A-ZÀ-Ž][\wÀ-ž'’/-]+|sur|en|am|on|upon|de|la|le|a/M)){0,3})\.\s*[—–]\s*\W{0,3}"
                     r"(?P<group>(?:[A-ZÀ-Ž][\wÀ-ž'’-]*\s+){0,3}(?:Esperant\w*|Grupo|Societo|Klubo|Unuiĝo|Asocio|Rondo|Rondeto|Ligo|Sekcio|Esperanto-\w+)\b[^—.]{0,60}?)(?=\.?\s*[—–]|\.\s)")
# the titles before a name, left out of it before the profile is asked (the first check, 2026-10-30: «Pro RICHARDSON» was
# borne out by «la persona nomo Pro», the priest's title misread, «Abato DELVAUX» by «Abato», «Kolonelo … ROBINSON»)
ETITLE = re.compile(r"^(?:(?:Pro|Pio|Pino|Pastro|Abato|Kolonelo|Kapitano|leŭtenanto|Leŭtenanto|Dv|Do|Dre|D['’]»?|Dr»?|Siuo|Sino|Fino|Fiw|Fiuo|"
                    r"S-ro|S»»|Sro|Fro|Prof\.?|Inĝ\.?|Rev\.?)\s+)+")
ORGW = re.compile(r"\b(?:Societo|Asocio|Ligo|Unuiĝo|Instituto|Klubo|Grupo|Federacio|Komitato|Rondeto|Rondo|Kolo|Esperantejo|Loĝio|"
                  r"Amikaro|Psikistaro|Propagandejo|Oficejo|Sekcio|Esperantistaro|Akademio|Union|Verein|Club|Society)\b", re.I)
TPART = {"de", "la", "le", "les", "sur", "am", "an", "on", "upon", "en", "di", "del", "der", "im", "i", "a"}
# the officers' marks, first match wins (so «V.-P.» before «P.», «S.-K.» before «S.»), each followed by its colon or the
# OCR's semicolon; the misreadings seen: «5.», «$.», «8.», «Ŝ.» for S.; «/).», «/..», «p.», «PP.», «DP.», «MP.» for P.;
# «D.» is no mark of the key (Direktoro is «Dir.»): read as P. misread or a director, the officer is held
EROLES = [("vicprezidanto", r"V\s?\.?\s?-?\s?P"), ("sekretario kaj kasisto", r"[SŜ5]\s?\.?\s?-?\s?K"),
          ("ĝenerala sekretario", r"Ĝen(?:erala|\.)\s*sekretario"), ("direktoro", r"Di[rv]"), ("posedanto", r"Pos"),
          ("redaktoro", r"Red"), ("komitatano", r"Komitatanoj"), ("jura konsilanto", r"Jura\s+konsilanto"),
          ("prezidanto", r"(?:[DM]?PP?|/\)|/\.|p)"), ("sekretario", r"[SŜ5$8]"), ("kasisto", r"[X']?K"), ("?", r"D")]
_ALT = "|".join(f"(?P<r{i}>{p})" for i, (_, p) in enumerate(EROLES))
OMARK = re.compile(r"(?:(?<=[\s;.,|—])|^)(?:" + _ALT + r")\s*[.,'’]{0,3}\s*[:;]\s*")
# a holder after «;» that begins with a mark whose colon the OCR lost («P.: DARNAUD ; 8. PONTE ;», 1913 PDF 104, Ponte
# the secretary): that mark's office; a holder after «;» with no mark at all is held, his office uncertain
PMARK = re.compile(r"^(?:" + _ALT + r")\s*[.,]\s*[»:]?\s*(?=\S)")
# what ends an officer's segment: the society's own fields («Adr. :», «Ejo :», «F. :», «M. :», «Kot. :», «Of. organo :»;
# the address's mark with no colon too, «K. : PILLAULT. Adr. 17, rue Lahire», 1913 PDF 104), a dash, or a sentence that
# is no name («. Societo por disvastigo …»)
TERM = re.compile(r"(?:(?<=[\s;.,|])|^)(?:[“\"„'’]?(?:Adr\b|Ad[»7y][.:]|tdr\b|fir\b)[.'!»”]{0,2}|(?:Ad\.-Ejo|Adv\.-ZEjo|E[jĵ]o|ĵo|F'?|7”|77|M|"
                  r"Kot\w*|Kol|Of|Oficiala\s+organo|Ollciala\s+organo|Organo|Celas|Programoj|Kursoj|Kluboj|Etato|Stato|Filio)\s*[.'!»”]{0,2}\s*[:;])|"
                  r"\s[—–]\s|\.\s+(?=[A-ZÀ-Ž][a-zà-ž]{1,}[,;]?\s+[a-zà-ž]{2,})")
# a group's name ends at its first sentence («Kolo Bosnia. Asocio de la Bosnia-Hercegovina …», «Centra Viena Esperantejo.
# Propagandejo kaj instruejo.»), not inside an abbreviation («(S. F. P. E.)»)
GSTOP = re.compile(r"\.\s+(?=[A-ZÀ-Ž][a-zà-ž])")

def ehead(s, kind=""):
    """(town, group, the offset of the group's end in S) for a group's heading line, else None. A journal's heading
    («Danubo. — Dir. : …») names the journal before the dash, not a town."""
    t = DX.lead(s)
    m = EHEAD.match(t)
    if m and kind == "gazeto" and not TERM.match(t):
        return "", m.group("town").strip(" .,"), m.start("rest"), t
    if m and not ORGW.search(m.group("town")) and all(w[:1].isupper() or w.lower() in TPART or w[:1] in "(" or "/" in w for w in m.group("town").split()):
        rest = m.group("rest")
        e = min([x.start() for x in (OMARK.search(rest), re.search(r"[\s.][—–]", rest), GSTOP.search(rest)) if x] or [len(rest)])
        # a quote mark the OCR set after the town («Paris XVII“. — Grupo Fundamentista …», 1913 PDF 104) left off
        return m.group("town").strip(" .,“”\"'’"), rest[:e].strip(" .,;|—"), len(t) - len(rest) + e, t
    if m and ORGW.search(m.group("town")):
        return "", GSTOP.split(m.group("town"))[0].strip(" .,"), m.end("town"), t
    mo = OMARK.search(t)
    name = t[:mo.start()] if mo else t
    if (t[:1].isupper() and ORGW.search(name) and not TERM.match(t) and len(name.split()) <= 14
            and (mo or name.rstrip().endswith((".", ":", ")")))):
        return "", GSTOP.split(name)[0].strip(" .,;:|"), len(name), t
    return None

def wide(lines):
    """The share of a page's text lines over 90 characters: a printed column holds about 70 (1913 PDF 104), two columns
    read across one line about twice that (1913 PDF 102–103, the first check, 2026-10-30: Bourges and Creusot on one line)."""
    ls = [l for _n, l in lines if len(l.strip()) >= 20]
    return sum(len(l) > 90 for l in ls) / len(ls) if ls else 0.0

# a page with more of its lines over 90 characters is two columns read across: not read. In 1912 and 1913 the gap is clean
# (every single-column page 0.00, every merged one 0.29 or more); 1914's spreads score 0.24 to 0.57, so 1914 is refused
# whole (ENTR_RECUT), not page by page
WIDE = 0.25

def entr_parse(item, a, b):
    """The Entreprenoj's officers: [(pdf, line, kind, country, group, town, head pdf, head line, role, segment, anchor)],
    each officer's group his entry's heading; the entries read, [(pdf, line, kind, country, group, town, officers)]; and
    the pages not read, their columns run together, {pdf: share of wide lines}."""
    pages = DX.page_lines(item)
    merged = {p: round(wide(pages.get(p, [])), 2) for p in range(a, b + 1) if wide(pages.get(p, [])) > WIDE}
    seq = [(p, n, clean(l)) for p in range(a, b + 1) for n, l in pages.get(p, [])]
    # from the range's start to the commercial firms; nothing is read before the first heading the tool knows (the key and
    # the section's preface before it; 1911 prints its key mid-way, PDF 129, between the Asocioj and the Entreprenoj)
    i1 = next((i for i, (p, n, s) in enumerate(seq) if STOPE.search(s)), len(seq))
    kind, country, ents, cur, gap = "", "", [], None, False
    for p, n, s in seq[:i1]:
        k = next((v for r, v in KINDS if r.search(s)), None)
        if k is not None: kind, country, cur = k, "", None; continue
        if p in merged: cur = None; continue
        if not s: gap = True; continue
        was_gap, gap = gap, False
        if not kind or junk(s): continue
        c = CHEAD.search(s)
        if c and not re.search(r"[a-zà-ž]{3,}", s): country, cur = c.group(1).title(), None; continue
        if SUBHEAD.match(s): cur = None; continue
        h = ehead(s, kind)
        # A JOURNAL'S HEADING with a comma or period after its title, no dash («Lingvo Internacia, monata organo …», 1912
        # PDF 167, the first check: Cart filed under the Germana Esperanto-Gazeto above): a title opening a line, its words
        # capitalised (particles apart), two of them or more, or one with «. —» after it («Esperanto. — Duonmonata …»);
        # never a field («Jarabono : 2 Sm.») nor a sentence («Semajna, tute esperanta gazeto»)
        mt = re.match(r"^\W{0,3}[\"„«]?(?P<t>[A-ZÀ-Ž][^.,—:;]{2,40}?)\s*(?P<p>[.,]\s*—|[.,—])", DX.lead(s)) if kind == "gazeto" and not h else None
        if mt and not TERM.match(DX.lead(s)):
            tw = mt.group("t").split()
            caps = all(w[:1].isupper() or w.lower() in TPART for w in tw) and sum(w[:1].isupper() for w in tw) >= (1 if "—" in mt.group("p") else 2)
            if caps: h = ("", mt.group("t").strip(), mt.end("t"), DX.lead(s))
        # A BODY'S NAME WITH NO WORD FOR A BODY, after a blank line, its fields on the line («Paix par le droit (Paco per la
        # Juro). Adr.: 13, faubourg Saint-», 1911 PDF 129, the check of 2026-10-30d: Ruyssen filed under the paragraph above)
        if not h and was_gap:
            t = DX.lead(s)
            f = min([x.start() for x in (TERM.search(t), OMARK.search(t)) if x] or [-1])
            if f > 0 and t[:1].isupper() and t[:f].rstrip().endswith((".", ").")) and 2 <= len(t[:f].split()) <= 14:
                h = ("", t[:f].strip(" .,;:|"), f, t)
        if h:
            town, group, off, t = h
            cur = {"pdf": p, "line": n, "kind": kind, "country": country, "group": group, "town": town, "text": t[off:], "where": [(0, p, n)]}
            ents.append(cur); continue
        if cur is None: continue
        cur["where"].append((len(cur["text"]) + 1, p, n))
        # a word broken at the line's end, a surname in capitals too («Sino RAS-» / «MUSSEN», 1912 PDF 157)
        broken = cur["text"].endswith("-") and (s[:1].islower() or (re.search(r"[A-ZĈĜĤĴŜŬ]{2}-$", cur["text"]) and s[:2].isupper()))
        cur["text"] = (cur["text"][:-1] + s) if broken else (cur["text"] + " " + s)
    # an entry with a missed heading inside it is split there (the first check, 2026-10-30: La Rochelle's officers under
    # Bourg-en-Bresse, 1913 PDF 103)
    split = []
    for e in ents:
        cuts = [m for m in MIDHEAD.finditer(e["text"]) if m.start() > 0]
        if not cuts: split.append(e); continue
        bounds = [0] + [m.start() for m in cuts] + [len(e["text"])]
        for k in range(len(bounds) - 1):
            a0, b0 = bounds[k], bounds[k + 1]
            if k == 0: town, group, t0 = e["town"], e["group"], 0
            else: m = cuts[k - 1]; town, group, t0 = m.group("town"), m.group("group").strip(" .,"), m.end() - a0
            w = [(x - a0, p, n) for x, p, n in e["where"] if a0 <= x < b0]
            w0 = [x for x in e["where"] if x[0] <= a0][-1]
            w = [(0, w0[1], w0[2])] + [x for x in w if x[0] > 0]
            split.append(dict(e, pdf=w[0][1], line=w[0][2], town=town, group=group, text=e["text"][a0:b0][t0:] if k else e["text"][a0:b0],
                              where=[(max(0, x - t0) if k else x, p, n) for x, p, n in w]))
    out, read = [], []
    for e in split:
        text, offs = e["text"], []
        ms = list(OMARK.finditer(text))
        for k, m in enumerate(ms):
            role = EROLES[int(next(g for g, v in m.groupdict().items() if v is not None)[1:])][0]
            stop = ms[k + 1].start() if k + 1 < len(ms) else len(text)
            tm = TERM.search(text, m.end(), stop)
            seg = text[m.end():tm.start() if tm else stop]
            # a colon left in the segment is the next mark's, the mark misread («S.: KLEINER : K. o SCnxwipro»); a period
            # and the margin's bar end the entry («E. ROBERT. | Kotizaĵoj : 4 Sm.»)
            seg = re.split(r"\s*:\s*|\.\s*\|\s", seg)[0].strip(" .,;:|")
            w = [x for x in e["where"] if x[0] <= m.start()]
            p, n = w[-1][1:] if w else (e["pdf"], e["line"])
            # several holders: at «;», and for the committee at «,» too («Komitatanoj : CHAIGNEAU, SCHRIEWER, J. DE NOGALES»)
            parts = [x.strip(" .,;:|") for x in seg.split(";")]
            if role == "komitatano": parts = [y.strip(" .") for x in parts for y in x.split(",")]
            for j, x in enumerate(parts):
                # the anchor from the holder's own words (the first check: Wolf's line quoted the committee's first names),
                # the mark's for the first holder
                a0 = m.start() if j == 0 else max(text.find(x, m.end()), m.start())
                anc = " ".join(text[a0:].split()[:max(6, min(len(x.split()) + 2, 12))])
                r = role
                if j and role != "komitatano":
                    pm = PMARK.match(x)
                    if pm: r = EROLES[int(next(g for g, v in pm.groupdict().items() if v is not None)[1:])][0]; x = x[pm.end():].strip(" .,;:|»")
                    else: r = "+" + role
                if len(re.sub(r"[^A-Za-zÀ-ž]", "", x)) >= 3:
                    out.append((p, n, e["kind"], e["country"], e["group"], e["town"], e["pdf"], e["line"], r, x, anc)); offs.append(r)
        read.append((e["pdf"], e["line"], e["kind"], e["country"], e["group"], e["town"], offs))
    return out, read, merged

_GZT = {}
def gz_town(gz, town, country):
    """The gazetteer's row for a society's town: as the delegates look it up (the printed form and its country), else the
    one joined article of that printed form, whatever its country (the Entreprenoj print the country as a heading, not
    beside the town, and in another form: «AŬSTRIO-HUNGARUJO»)."""
    g = gz.get(("OfJ", town, country, ""))
    if g and g["article"]: return g
    if not _GZT:
        for (src, f, c, q), r in gz.items():
            if src == "OfJ" and r["article"]: _GZT.setdefault(f, []).append(r)
    rs = _GZT.get(town, [])
    # not found as printed: with one measured OCR confusion undone, as the gazetteer's own resolve does («Orlĉans» →
    # «Orléans», 1912 PDF 160)
    if not rs:
        for f, *_ in GZ.emended(town):
            rs = _GZT.get(f, [])
            if rs: break
    return rs[0] if len({r["article"] for r in rs}) == 1 else None

def entreprenoj(a, gz, years):
    """--part entreprenoj: the officers of the Esperantiaj Entreprenoj as fact lines, the delegates' join and gazetteer."""
    if a.show:
        for y in years:
            pa, pb, _d, _q = ENTR[y]
            out, read, merged = entr_parse(VOLS[y][0], pa, pb)
            print(f"{y}: pages not read, two columns run together (share of lines over 90 characters): " + (", ".join(f"PDF {p} ({s})" for p, s in merged.items()) or "none"))
            pl = DX.page_lines(VOLS[y][0])
            print(f"{y}: every page's share: " + ", ".join(f"{p} {wide(pl.get(p, [])):.2f}" for p in range(pa, pb + 1)))
            for p, n, kind, country, group, town, offs in read:
                if p == a.show: print(f"{y} PDF {p} l. {n} · {kind} · {country} · «{group}» · town «{town}» · {', '.join(offs) or 'no officer read'}")
            for r in out:
                if r[0] == a.show: print(f"   {r[8]}: «{r[9]}» · {DX.split_name(r[9])} [{r[10]}]")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-entreprenoj.md"), ("tsv", f"entreprenoj-{a.tag}.tsv"), ("rev", f"ENTREPRENOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = load_hits(a.hits, [VOLS[y][0] for y in years]); held_rulings()   # fills HAND, for by_hand below
    rows, lines, noofficer, notread, cnt = [], [], [], [], collections.Counter()
    for y in years:
        item = VOLS[y][0]
        DX.SELF_KEY = KEYS[item]   # this volume's own tool lines bear nothing out (borne_out, 2026-11-01)
        pa, pb, date, proof = ENTR[y]
        out, read, merged = entr_parse(item, pa, pb)
        notread += [f"{y} PDF {p} ({s})" for p, s in merged.items()]
        cnt["pages not read (columns run together)"] += len(merged)
        cnt["entries"] += len(read)
        noofficer += [(y,) + r[:6] for r in read if not r[6]]
        for p, n, kind, country, group, town, hp_, hl_, role, seg, anc in out:
            cnt["officers"] += 1
            # one holder or several at «,» («S.: L. DEMARGY,. J. AIZIERE»): every chunk a name, none an address
            # an initial's period read as a comma («M.-M, KOVALEVSKIJ», «S,-A. VENGEROV», 1912 PDF 167)
            seg = re.sub(r"\b([A-ZÀ-Ž]),(?=-[A-ZÀ-Ž]\.)", r"\1.", seg)
            seg = re.sub(r"\b([A-ZÀ-Ž]\.-[A-ZÀ-Ž]|[A-ZÀ-Ž]),\s*(?=[A-ZÀ-ŽĈĜĤĴŜŬ]{3})", r"\1. ", seg)
            ch = [c.strip(" .") for c in seg.split(",") if c.strip(" .")]
            namelike = lambda c: re.search(r"[A-ZÀ-Ž]{3}", c) and not re.search(r"\d", c) and not DX.STREET.search(c) and len(c.split()) <= 5
            holders = ch if role != "komitatano" and len(ch) > 1 and all(namelike(c) for c in ch) else [seg]
            for hs in holders:
                name, rest = DX.split_name(re.sub(r"[{}·]", "", hs))
                # the titles off, and the margin's junk after the name («J. JACOBS. ki ]», «Lamb. ). J. M. POELL»)
                name = ETITLE.sub("", name.strip(" »«\"“")).strip()
                name = re.sub(r"(?<!\S)[^\w\s]+(?!\S)", " ", name)
                name = re.sub(r"(?:\s+[a-zà-ž]{1,2})+\s*$", "", re.sub(r"\s+", " ", name)).strip(" .,;")
                rest = [re.sub(r"[{}·]", "", r) for r in rest if r.strip(" .")]
                g = gz_town(gz, town, country) if town else None
                if g: tk, tshown, tnote = GZ.town_line(g, town); tnote = f"; {tnote}"
                else: tk = tshown = town; tnote = ""
                # the name ends at its first sentence's period after a word («Grupo Esperantista. 2. : M-J, EvRor», 1911
                # PDF 132, a mark misread), never inside an abbreviation («(S. F. P. E.)»)
                gname = re.split(r"(?<=[a-zà-ž]{3})\.\s", re.sub(r"\s+", " ", re.sub(r"[{}·|]", "", group)))[0].strip(" .,;—-\"“„")
                # a guillemet left open or closed alone («« Esperanta Sekcio» »», «« Vestnik»)
                if gname.count("«") != gname.count("»"): gname = re.sub(r"\s+", " ", gname.replace("«", " ").replace("»", " ")).strip()
                # the OCR's marks inside a name («Tutruslanda ~= Kuracista Societo», run g)
                gname = re.sub(r"\s[~=|^]+(?=\s)", "", gname)
                # «two persons» in one entry («V.-P. KOROLENKO kaj M.-A. STAĤOVIĜ»): the first, the second left to the review
                if " kaj " in name: name = name.split(" kaj ")[0].strip()
                obj = gname if not town or f" en {town}" in f" {gname}" else f"{gname} en {tk}"
                if not re.search(r"[A-Za-zÀ-ž]{3}", gname): verdict, label, how, cands = "held: grupo sen nomo", "", "", ""
                # a town for the group's name, the name not read («estas prezidanto de la Bradford», run g: Bradford,
                # Bourges, Paris)
                elif len(gname.split()) <= 2 and (gz_town(gz, gname, country) or GZ.resolve(gname, country)[0]): verdict, label, how, cands = "held: grupo sen nomo", "", "", ""
                elif role == "?": verdict, label, how, cands = "held: la ofico ne legebla («D.»)", "", "", ""
                elif role.startswith("+"): verdict, label, how, cands = "held: la ofico ne certa (post «;», sen marko)", "", "", ""
                # far below his group's heading (the text's lines, blank ones too): a heading the parse missed between
                elif n - hl_ > 12: verdict, label, how, cands = "held: malproksime de la grupo", "", "", ""
                elif len(name.split()) > 6: verdict, label, how, cands = "held: la nomo ne legebla", "", "", ""
                else: label, verdict, how, cands = join(hits, item, p, name, town); label, verdict, how = by_hand((y, p, name), label, verdict, how)   # the rulings by hand, here too (Garak, 2026-12-26, Ezri's yes 01:11: F. Rov of Montélimar is F. Roy)
                cnt[verdict.split(" («")[0]] += 1
                rows.append([y, p, n, kind, country, gname, town, role, name, " | ".join(rest), cands, verdict])
                if not label: continue
                head, _t, hp = DX.profile(label)
                loc = f"{KEYS[item]}, PDF {p}, l. {n}"
                thin = how.startswith("la inicialoj") and len(how.split()) == 3
                dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
                conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how} en la profilo⟧{tnote})"
                shown = DX.clean_name(name) or name
                # a title misread before the initials left off («Pmo Ĉ.-B. CLARK», «Div A. ŜESTAKOV», «Pre O. BUJWID»)
                shown = re.sub(r"^(?:[A-ZÀ-Ž][a-zà-ž]{0,3}|[A-Z]{2})\s+(?=[A-ZÀ-Ž]\.)", "", shown)
                de = obj if re.match(r"(?:La|The|Le|Die|Der|Het)\s", obj) else "la " + obj
                if tshown != tk: de = de.replace(f" en {tk}", f" en {tshown}")
                lines.append(f"- $$$ {hp} **{date}** · {{ofico: {role}, {obj}}} · {shown} estas {role} de {de}. · {anc} · {loc} · [G] · {conf}")
                addr = [r for r in rest if not occupation(r) and not DX.DEGREE.match(r.strip())
                        and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))]   # as the delegates'
                if not any(re.search(r"\d", r) or DX.ADDR.search(r) for r in addr): addr = []
                at = DX.town_of(", ".join(addr)) if addr else ""
                if addr and at:
                    lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {at}}} · {shown} loĝas ĉe {', '.join(addr).strip(' .;:|[')}. · {anc} · {loc} · [?] · {conf}")
                # (never a street: «Ch. BRUNET estas cours Victor-Hugo», run g)
                for o in [r.strip(" .;:") for r in rest if occupation(r) and not re.match(r"(?i)(?:cours|rue|r\.|bd|av|pl\.|place|quai|str|via|calle)\b", r.strip())]:
                    lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "kind", "country", "group", "town", "role", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-entreprenoj.md\n\n`[Written by tools/oficiala-jarlibro-extract.py --part entreprenoj, {a.tag}, from the name search {os.path.basename(a.hits)}: the officers of the Esperantiaj Entreprenoj (the societies that joined U. E. A.), {', '.join(map(str, years))}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[11].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The Oficiala Jarlibro's Esperantiaj Entreprenoj, read by tool ({a.tag})\n\n`[GENERATED by tools/oficiala-jarlibro-extract.py --part entreprenoj. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every officer parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`." + (" Not read yet, the columns run together: " + "; ".join(ENTR_RECUT.values()) + "." if ENTR_RECUT else "") + "\n\n")
        fh.write(f"## Pages not read, two columns read across one line: {len(notread)} (the share of lines over 90 characters; for the re-cut at the gutter)\n\n" + "".join(f"- {x}\n" for x in notread) + "\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[5]} ({r[6] or '?'}) · {r[7]}: «{r[8]}» · {r[10]} · {r[11]}\n")
        fh.write(f"\n## Entries with no officer read: {len(noofficer)}\n\n")
        for y, p, n, kind, country, group, town in noofficer: fh.write(f"- {y}, PDF {p}, l. {n} · {kind} · «{group[:120]}» ({town or '?'})\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

# THE HELD JOINS TO LEGILOJ (2026-12-08, Miles; the editor 20:0x, about 0.3 points; the dowse runbook l. 243: «a legilo pass
# over the held identifications (the surname alone), as the near forms' pass for the Tutmonda»): 761 held in 2026-11-15tg. Each
# goes to a reader with its page lines and each candidate's profile lines on its town; «sama» lands the join at the next run
# (held_rulings, keyed by year, page and the printed name, so a re-cut's line numbers cannot misplace it), its identification
# the reader's reason; «alia» and «necerta» stay held.
HELD_KINDS = ("held: nur la familia nomo", "held: near formo", "held: du personoj", "held: profilo ambigua")
HELD_BRIEF = """# La tenitaj identigoj de la Oficiala Jarlibro ({tag}), parto {k} el {n}: {m} enskriboj

Uzu NUR la ilojn Read kaj Write. Ne rulu komandojn.

Ĉiu enskribo sube estas delegito (aŭ vicdelegito) de U. E. A., presita en la *Oficiala Jarlibro* sub urbo. La ilo trovis por la
nomo unu aŭ plurajn profilojn (kandidatoj), sed ne povis certe diri, ĉu la presita persono estas la persono de la profilo. Por
ĉiu enskribo vi vidas la linion kaj ĝiajn najbarojn, kaj por ĉiu kandidato liajn liniojn el la profilo, kiuj nomas urbon.

Juĝu: ĉu la presita persono estas la persono de unu el la kandidatoj? Atentu la antaŭnomon aŭ la inicialojn, la urbon kaj la
landon, la jarojn. Sama urbo kaj kongrua antaŭnomo: sama. Alia antaŭnomo, aŭ alia lando sen kialo: alia. Nur la familia nomo
kaj neniu alia indico: necerta.

Skribu la dosieron `{ret}` per la ilo Write, unu linion por ĉiu enskribo:

    12 · sama · stem-de-la-profilo · la sama urbo (Lyon) kaj la inicialo J. de Jules
    13 · alia · — · la profilo estas pri Frederiko en Berlino, la presita estas H. en Bremen
    14 · necerta · — · nur la familia nomo, neniu urbo en la profiloj

La «stem» estas la vorto inter la krampoj post «profilo» ĉe la kandidato. Fine, unu linio: «SUME: N sama, N alia, N necerta».

{entries}
"""

def held_input(a):
    rows = [r for r in csv.reader(open(os.path.join(D, f"delegitoj-{a.tag}.tsv"), encoding="utf-8"), delimiter="\t")][1:]
    rows = [r for r in rows if r[8] in HELD_KINDS]
    outs = [os.path.join(D, f"held-input-{a.tag}-p{k:02d}.md") for k in range(1, a.pieces + 1)]
    if any(os.path.exists(p) for p in outs): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs if os.path.exists(p)))
    cache, ents = {}, []
    for j, r in enumerate(rows, 1):
        y, p, n = int(r[0]), int(r[1]), int(r[2])
        item = VOLS[y][0]
        if item not in cache: cache[item] = DX.page_lines(item)
        ctx = [t.strip() for m, t in cache[item].get(p, []) if n - 1 <= m <= n + 2 and t.strip()]
        cands = []
        for stem, how_ in re.findall(r"([\w-]+) \(([^)]*)\)", r[7])[:4]:   # «guillot (near; —); maille (near; la urbo Agen)»
            c = f"{stem} ({how_})"
            pr = DX.profile(stem)
            pl = []
            if pr:
                ls = [re.sub(r"\s+⟵.*", "", l)[2:202] for l in pr[1].split("\n") if l.startswith("- $$$")]
                town = (r[3] or "").split()[0] if r[3] else ""
                pl = [l for l in ls if "loĝado" in l or (town and town in l)][:2] or ls[:2]
            cands.append(f"- kandidato: **{pr[0] if pr else stem}** (profilo `{stem}`) — {c[len(stem):].strip()}\n" + "".join(f"  - {l}\n" for l in pl))
        ents.append(f"### {j}. {y}, PDF {p}, l. {n} · {r[3] or '?'} · {r[4]}: «{r[5]}» · {r[8]}\n\n- la resto: «{r[6]}»\n- la paĝo:\n"
                    + "".join(f"  > {c}\n" for c in ctx) + "".join(cands) + "\n")
    per = -(-len(ents) // a.pieces)
    for k, out in enumerate(outs, 1):
        part = ents[(k - 1) * per:k * per]
        ret = os.path.join(D, f"held-return-{a.tag}-p{k:02d}.md")
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(HELD_BRIEF.format(tag=a.tag, k=k, n=a.pieces, m=len(part), ret=ret, entries="".join(part)))
        print(f"{os.path.relpath(out, ROOT)}: {len(part)} entries, {os.path.getsize(out):,} bytes")
    return 0

HAND = {}   # (year, pdf, printed name) → (ruling, stem, why): the rulings by hand that stand over the tool's own join
def by_hand(k, label, verdict, how):
    """A RULING BY HAND STANDS OVER THE TOOL (Ezri, 2026-12-20: Ezri ruled that all rulings made by hand remain in force): until then it acted only on a join the tool held.
    «alia» takes a join off, «tenata kun ?» holds it, «sama» sets the profile where the tool holds the join or names another."""
    r, st, why = HAND.get(k, ("", "", ""))
    if r == "alia" and verdict == "line": return "", "alia (mane)", ""
    if r == "necerta" and verdict == "line": return "", "held: mane, necerta", ""
    if r == "tenata kun ?": return "", "held: mane, kun «?»", ""
    if r == "sama" and (verdict != "line" or label != st or why.endswith("❓")) and DX.profile(st): return st, "line", f"mana legado ({why[6:]})"
    return label, verdict, how

def held_rulings():
    """(year, pdf, printed name) → (stem, reason), every tag's «sama» rulings, a later tag's over an earlier's."""
    got = {}
    for ni in sorted(glob.glob(os.path.join(D, "held-input-*-p*.md"))):
        heads = {int(m.group(1)): (int(m.group(2)), int(m.group(3)), m.group(4))
                 for m in re.finditer(r"^### (\d+)\. (\d{4}), PDF (\d+), l\. \d+ · .*? · [^:]*: «(.*)» · held", open(ni, encoding="utf-8").read(), re.M)}
        rp = ni.replace("held-input-", "held-return-")
        if not os.path.exists(rp): continue
        for m in re.finditer(r"^(\d+) · sama · ([\w-]+) · (.*)$", open(rp, encoding="utf-8").read(), re.M):
            if int(m.group(1)) in heads: got[heads[int(m.group(1))]] = (m.group(2), re.sub(r"[·⟦⟧{}]", "", m.group(3)).strip())
        # Miles's checks of a return (2026-12-08, the legiloj's own doubts): held-overrides-TAG.tsv, «entry \t verdict \t why»;
        # a verdict other than «sama» takes the ruling away, so the join stays held
        ov = ni.replace("held-input-", "held-overrides-").rsplit("-p", 1)[0] + ".tsv"
        if os.path.exists(ov):
            for r in csv.reader((l for l in open(ov, encoding="utf-8") if l.strip() and not l.startswith("#")), delimiter="\t"):
                if r[0].strip().isdigit() and int(r[0]) in heads and r[1].strip() != "sama": got.pop(heads[int(r[0])], None)
    # THE TOOL'S RULINGS (cupel 32, 2026-12-15; the editor 17:1x): held-tool-rulings-TAG.tsv, written by
    # the folder's held triage script (the forename or initial against the candidate's profile, a near form by name-ungarble's score);
    # «year, pdf, printed name, stem, ruling, why»; a «sama» lands like a legilo's, its reason marked as the tool's; a legilo's
    # ruling on the same entry wins
    for tp in sorted(glob.glob(os.path.join(D, "held-tool-rulings-*.tsv"))):
        for r in csv.DictReader((l for l in open(tp, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            k = (int(r["year"]), int(r["pdf"]), r["name as printed"])
            if r["why"].startswith("mane: "): HAND[k] = (r["ruling"], r["stem"], r["why"])   # a later file over an earlier
            if r["ruling"] == "sama" and k not in got: got[k] = (r["stem"], r["why"] if r["why"].startswith("mane: ") else "ilo: " + r["why"])
            elif r["ruling"] in ("alia", "ne en la listo") and k not in got: OTHER[k] = r["ruling"] + (" (mane)" if r["why"].startswith("mane: ") else " (la ilo)")
    return got

# THE CARD PERSONS' GATE (cupel 33a only; Ezri 09:5x, 2026-12-22, the editor's yes). Ezri's
# reading of k33b and m33a: card persons joined on an initial or a town, at least 69 of 156 rows wrong (J. Guillaume to
# Charles-Édouard, H. Hodler, L. and Wanda Zamenhof, K. E. Gustafsson, A. Schäfer 1955, M. M. Villareal 1962 after the card
# person's death; Atanas Atanasov, J. Lloyd, L. Azeredo Coutinho other men). The boards' rule of e33d carried here, stricter:
# (1) no line dated after the card's †; (2) a card person stands only where the printed name gives one of the card's own
# forenames in full; (3) else the row is held «karta persono, por mana legado», except the rows Ezri stood as hand reader
# (STAND46; not L. Azeredo Coutinho). The card: the bingo card v1.1.3 (its stems, full names, †) and the smelt's frozen
# profiles (the boards tool's CARD33; a stem only there gives its forenames from its own words, and no †). Loaded on the
# first call, so cupel 32 never reads it. Carried into the delegates tool and lk (Ezri 12:0x, 2026-12-22: «J- Schmid» in l33c;
# the delegates' near forms, Grazzini → MEAZZINI); in the delegates a reading by hand or by a legilo takes the death gate only.
_C46 = {}
STAND46 = [("privat", r"(?:E\.|Edmond)\s*Privat"), ("coutinho", r"A\.\s*(?:C\.|Caetano)\s*Coutinho"),
           ("stamatiadis", r"A\.\s*Stamatiadis"), ("cejka", r"Th?\.?\s*[ČĈC]ejka"), ("nylen", r"Paul\s+Nyl[eé]n"),
           ("deligny", r"E\.\s*Deligny"),
           # Ezri 13:40, 2026-12-22, as hand reader: Gabriel Chavet and Paul Nylén in the Akademio; Emile Gasse, the insurer of
           # Le Havre, later of Hyères (the card's †1974 there); Carl Barthel of Frankfurt (†1960-02-10); Ágoston H. de Marich
           # (1883–1955). Left held: R. Lemaire of Lyon, A. Schmidt of Graz, Paul Blanc, every row after the †
           ("chavet", r"G\.\s*Ch[aä]vet"), ("nylen", r"P\.\s*Nyl[eé]n"), ("gasse", r"(?:E\.|Emil)\s*Gasse"),
           ("barthel", r"C\.\s*Barthel"), ("marich", r"A\.\s*H\.\s*de\s+Marich")]


def _fold46(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def _card46():
    if not _C46:
        import glob
        g = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
        card = {}
        for f in sorted(glob.glob(os.path.join(g, "bingo-card", "bingo-card-v1.1.3*.csv"))):
            for r in csv.DictReader(open(f, encoding="utf-8")): card.setdefault(r["stem"], r)
        smelt = {os.path.basename(os.path.dirname(p)) for f in ("2026-12-14s", "2026-12-21s")
                 for p in glob.glob(os.path.join(g, "smelt", "*", f"PROFILE-FROZEN-{f}.md"))}
        for s in set(card) | smelt:
            r = card.get(s)
            words = re.findall(r"[^\W\d_]+", r["full_name"]) if r else s.split("-")[:-1]
            sur = {_fold46(w) for w in s.split("-")}
            fore = {_fold46(w) for w in words if len(w) >= 3 and _fold46(w) not in sur}
            d = re.search(r"† (\d{4})", r["tags_in_sequence"]) if r else None
            _C46[s] = (fore, int(d.group(1)) if d else None)
    return _C46


def gate46(label, name, town, year, hand=False):
    """None where the join stands; else the held verdict."""
    c = _card46().get(label)
    if not c: return None
    fore, dy = c
    if dy and year > dy: return f"held: post la morto de la karta persono (†{dy})"
    if hand or any(_fold46(w.strip(".,")) in fore for w in name.split()): return None   # a reading by hand or by a legilo: the death gate only
    if any(s == label and re.search(r"(?:^|\s)" + rx + r"\W*$", name) for s, rx in STAND46): return None
    if label == "coutinho" and name.strip(" .,") == "Coutinho" and "Rio" in town: return None   # bare Coutinho of Rio (Ezri)
    return "held: karta persono, por mana legado"



_S2 = None
def second33(*a, **k):
    """tools/uea33_second_sign.py, loaded on the first call (cupel 33a only)."""
    global _S2
    if _S2 is None:
        s_ = importlib.util.spec_from_file_location("uea33_second_sign", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uea33_second_sign.py"))
        _S2 = importlib.util.module_from_spec(s_); s_.loader.exec_module(_S2); _S2.prof = ground().solid   # its second sign rests on solid lines alone
    return _S2.second(*a, **k)


_GROUND = None
def ground():
    """tools/uea_yearbook_ground.py, loaded on the first call (cupels 32 and 33a)."""
    global _GROUND
    if _GROUND is None:
        s_ = importlib.util.spec_from_file_location("uea_yearbook_ground", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uea_yearbook_ground.py"))
        _GROUND = importlib.util.module_from_spec(s_); s_.loader.exec_module(_GROUND)
    return _GROUND

def sama(y, p, name):
    """The reason of a «sama» by hand on this row, or ''."""
    h = HAND.get((y, p, name), ("", "", "")); return h[2][6:] if h[0] == "sama" else ""

def name_rest(t):
    """(the name, the rest) of an entry's text."""
    name, rest = DX.split_name(re.sub(r"[{}·]", "", t))
    # the consul letters and the members' count run on to the address («…, rue X. J. V.», «[19]»: the accuracy
    # check of 2026-10-29, lines 5 and 27), left out
    rest = [re.sub(r"[{}·]", "", r) for r in rest]
    if rest: rest[-1] = CONSULTAIL.sub("", rest[-1])
    return name, [r for r in rest if r.strip(" .")]

def settle(y, p, name, label, verdict, how, cnt):
    """The rulings on a join: by hand, a legilo's, the triage's."""
    label, verdict, how = by_hand((y, p, name), label, verdict, how)
    # a held join a legilo ruled «sama» (held_input, 2026-12-08): the line, its identification the reader's reason
    # and on a join a later run no longer holds (2026-12-08, the editor): a legilo's «sama» lands whatever the
    # tool now says, short of a line it joins itself (de Zsigmond and Le Duigou fell to «ne en la nomaro» after the
    # 2026-11-19 repair took their candidates away)
    if verdict != "line" and (y, p, name) in RULED and (y, p, name) not in HAND:
        st, why = RULED[(y, p, name)]
        if DX.profile(st) and why.startswith("ilo: "): label, verdict, how = st, "line", f"la ilo ({why[5:]})"; cnt["held, landed by the tool"] += 1
        elif DX.profile(st) and why.startswith("mane: "): label, verdict, how = st, "line", f"mana legado ({why[6:]})"; cnt["held, landed by hand"] += 1
        elif DX.profile(st): label, verdict, how = st, "line", f"la legilo ({why})"; cnt["held, landed by a legilo"] += 1
    if verdict.startswith("held") and (y, p, name) in OTHER: verdict = OTHER[(y, p, name)]
    return label, verdict, how

# CUPEL 32 IN TWO PASSES (Garak, 2026-12-22; the editor 17:21): a join on one initial wants a second sign, and one of the signs is
# the same name in the same town in another year: so every volume is read and joined first (volume32, side by side, --jobs), then judged
# (tools/uea32_second_sign.py). OJ_NOSIGN32=1 leaves the rule out, for a comparison with the tool before it.
GOT32, HITS32 = {}, None
PARSED = {}   # cupel 33a: its volumes are read together (settle33), so before the fork; the workers only join
def volume32(y):
    item, pa, pb, *_ = VOLS[y]; DX.SELF_KEY = KEYS[item]
    out, unknown, held = PARSED[y] if y in PARSED else (*parse(item, pa, pb), mixed_pages(item, pa, pb)); J = {}
    for p, n, town, where, code, t in out:
        if code in ("E.-O", "EG") or p in held or not town: continue
        name, rest = name_rest(t); J[(p, n, code, t)] = join(HITS32, item, p, name, town, " | ".join(rest))
    return y, out, unknown, held, {k: v for k, v in FIELD.items() if k[0] == item}, J

def read32(hits, years, jobs):
    """Fills GOT32: {year: (out, unknown, the held pages, the joins)}; the largest volumes first, each its own task."""
    global HITS32
    import gc, multiprocessing as mp
    HITS32 = hits
    if SET == "c32": known32()
    else:
        for y in years: PARSED[y] = (*parse(*VOLS[y][:3]), mixed_pages(*VOLS[y][:3]))
        if SET == "c33b": series33(years)
    for m in {id(m): m for m in (DX, DH) if m is not None}.values():
        if hasattr(m, "_gz"): m._gz()   # read once, for every worker
    gc.freeze()
    with mp.get_context("fork").Pool(max(1, min(jobs, len(years))), maxtasksperchild=1) as pool: res = pool.map(volume32, sorted(years, key=lambda y: VOLS[y][1] - VOLS[y][2]), chunksize=1)
    for y, out, unknown, held, field, J in res: FIELD.update(field); GOT32[y] = (out, unknown, held, J)

def rule32(years):
    """The rule over every entry of the volumes read."""
    if os.environ.get("OJ_NOSIGN32"): return None
    s_ = importlib.util.spec_from_file_location("uea32_second_sign", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uea32_second_sign.py")); m = importlib.util.module_from_spec(s_); s_.loader.exec_module(m); m.S2.prof = ground().solid   # its second sign rests on solid lines alone
    if set(years) != set(VOLS): print("NOTE: not every volume read: the same name in the same town is looked for in these alone")
    vols = {y: [(p, n, l) for p, L in sorted(DX.page_lines(VOLS[y][0]).items()) if VOLS[y][1] <= p <= VOLS[y][2] for n, l in L if l.strip()] for y in years}; ent = []
    for y in years:
        for p, n, town, where, code, t in GOT32[y][0]:
            if (p, n, code, t) not in GOT32[y][-1]: continue
            name, _rest = name_rest(t); label, verdict, how = settle(y, p, name, *GOT32[y][-1][(p, n, code, t)][:3], collections.Counter())
            if sama(y, p, name).endswith("❓"): label = ""   # a doubted ruling confirms nobody
            elif sama(y, p, name): how = "mana legado"
            elif label and not ground().grounded(label, name, how): label = ""   # what rests on other yearbooks confirms nobody
            ent.append(((y, p, n, "32"), name, town, DX.profile(label)[2] if label else "", how))
    return m.Rule(vols, ent)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--part", choices=["delegitoj", "entreprenoj"], default="delegitoj", help="the delegates' address book (the default), or the Esperantiaj Entreprenoj's officers")
    ap.add_argument("--years")
    ap.add_argument("--show", type=int, help="print the parse of this PDF page of each volume asked for, and stop")
    ap.add_argument("--gazetteer", help="the gazetteer build whose towns the lines take (profiles/gazetteer/GAZETTEER-FORMS-TAG.tsv)")
    ap.add_argument("--held-input", action="store_true", help="from delegitoj-TAG.tsv, write held-input-TAG-pNN.md: each held join (the surname alone, a near form, two persons, an ambiguous profile) with its page lines and its candidates, for file-reader-writer legiloj (2026-12-08, the editor)")
    ap.add_argument("--pieces", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=9, help="cupels 32 and 33a: how many volumes are read side by side")
    ap.add_argument("--set", choices=["oficiala", "c32", "c33a", "c33b"], default="oficiala", help="the Oficiala Jarlibro 1911–1914 (the default), cupel 32's UEA and IEL yearbooks 1920–1946 (dowse/uea-jarlibro-1920-1946), or cupel 33a's UEA yearbooks 1947–1964, part I (dowse/uea-jarlibro-1947-1964)")
    a = ap.parse_args()
    if a.held_input:
        return held_input(a)
    gz = GZ.forms(a.gazetteer) if a.gazetteer else {}
    if a.part == "entreprenoj":
        years = [int(y) for y in a.years.split(",")] if a.years else [y for y in ENTR if y not in ENTR_RECUT]
        for y in years:
            # --show still measures a refused volume's pages (which want the re-cut), and writes nothing
            if y in ENTR_RECUT and not a.show: sys.exit(f"{y}: not read, its columns run together ({ENTR_RECUT[y]}): waits for the re-cut at the gutter")
            if y not in ENTR: sys.exit(f"{y}: prints no Esperantiaj Entreprenoj")
        return entreprenoj(a, gz, years)
    years = [int(y) for y in (a.years or ",".join(str(y) for y in VOLS)).split(",")]
    for y in years:
        if y in RECUT: sys.exit(f"{y}: not read, its columns run together ({RECUT[y]}): waits for the re-cut at the gutter")
        if y not in VOLS: sys.exit(f"{y}: no such volume")
    if a.show:
        for y in years:
            item = VOLS[y][0]
            out, unknown = parse(item, a.show, a.show)
            for p, n, town, where, code, t in out:
                name, rest = DX.split_name(t)
                print(f"{y} PDF {p} l. {n} · {town} ({where}) · {code} · «{name}» · {rest}")
            for p, n, s in unknown: print(f"{y} PDF {p} l. {n} · ?? «{s}»")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-delegitoj.md"), ("tsv", f"delegitoj-{a.tag}.tsv"), ("rev", f"DELEGITOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = load_hits(a.hits, [VOLS[y][0] for y in years])
    global RULED
    RULED = held_rulings()
    if SET != "oficiala": read32(hits, years, a.jobs)
    sign32 = rule32(years) if SET == "c32" else None
    rows, lines, unknowns, cnt = [], [], [], collections.Counter()
    for y in years:
        item, pa, pb, date, proof = VOLS[y]
        DX.SELF_KEY = KEYS[item]   # this volume's own tool lines bear nothing out (borne_out, 2026-11-01)
        out, unknown, held_pages = GOT32[y][:3] if y in GOT32 else (*parse(item, pa, pb), mixed_pages(item, pa, pb))
        unknowns += [(y,) + u for u in unknown]
        cnt["unknown lines"] += len(unknown)
        for p, n, town, where, code, t in out:
            if code == "E.-O": cnt["offices"] += 1; continue
            if code == "EG": cnt["groups (EG, for the societies' pass)"] += 1; continue
            cnt["persons"] += 1
            name, rest = name_rest(t)
            if p in held_pages:
                cnt["held: kolumnoj kunfluintaj"] += 1; rows.append([y, p, n, town, code, name, " | ".join(rest), "", "held: kolumnoj kunfluintaj"]); continue
            if REF33.get((item, p, n)) == "": cnt["held: la referenco ne solvita"] += 1; rows.append([y, p, n, town, code, t, "", "", "held: la referenco ne solvita"]); continue
            if (item, p, n) in DOUBT33: cnt["held: la urbo dubas"] += 1; rows.append([y, p, n, town, code, t, "", "", "held: la urbo dubas"]); continue
            if not town: cnt["held: sen urbo"] += 1; rows.append([y, p, n, "", code, name, " | ".join(rest), "", "held: sen urbo"]); continue
            label, verdict, how, cands = GOT32[y][-1][(p, n, code, t)] if y in GOT32 else join(hits, item, p, name, town, " | ".join(rest))
            label, verdict, how = settle(y, p, name, label, verdict, how, cnt)
            if LATE and label and (g46 := gate46(label, name, town, int(str(date)[:4]), how.startswith(("mana legado", "la legilo")))): label, verdict, how = "", g46, ""   # the card persons' gate
            s2 = ""
            hs = sama(y, p, name)
            if LATE and label and not hs:   # one initial alone wants a second sign (Ezri 14:55, 2026-12-22); a reading by hand stands
                v2, s2 = second33(label, name, y, " | ".join(rest), how, country=where, town=town, field=FIELD.get((item, p, n)) or "")
                if v2: label, verdict, how = "", v2, ""
            if sign32 and label and not hs:   # the same of cupel 32, by its own module; a reading by hand stands
                v2, s2 = sign32.judge(y, p, n, name, town, " | ".join(rest), label, DX.profile(label)[2], how)
                if v2: label, verdict, how = "", v2, ""
            if (LATE or sign32) and label and not s2:   # no yearbook vouches for another (tools/uea_yearbook_ground.py)
                v2, s2 = ground().judge(label, name, y, how, " | ".join(rest), sign32.C.of(y, p, n, town, " | ".join(rest)) if sign32 else where, FIELD.get((item, p, n)) or "", hs, town)
                if v2 and v2 != ground().FORE3 and sign32 and (z := sign32.SER.confirms((y, p, n, "32"), name, town, DX.profile(label)[2])): v2, s2 = "", f"; ⟦dua signo: la sama nomo en la sama urbo ({z})⟧"
                if v2: label, verdict, how = "", v2, ""
            cnt[verdict] += 1
            rows.append([y, p, n, town, code, name, " | ".join(rest), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            role = ROLES[code] if SET == "oficiala" else {"D": "delegito", "DV": "delegito", "VD": "vicdelegito", "SD": "subdelegito",
                                                     "ĈD": "ĉefdelegito", "VĈD": "vicĉefdelegito", "FD": "fakdelegito", "JD": "junulara delegito"}[code] + f" de {org(y)}"
            if code == "FD" and FIELD.get((item, p, n)): role += f" ({FIELD[(item, p, n)]})"
            loc = f"{KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(f"{code} : {t}".split()[:12])
            if LATE:   # the line as printed: the field, and «La D.» where he is named so
                fl = FIELD.get((item, p, n))
                anc = " ".join(f"{code}{f' ({fl})' if fl else ''}: {re.sub(r'[{}·]', '', PRINT33.get((item, p, n), t))}".split()[:12])
            thin = how.startswith("la inicialoj") and len(how.split()) == 3 or how.endswith("❓)"); how = how.replace(" ❓)", ")")   # … or a hand's «sama» with a doubt (Ezri, 2026-12-22)
            # THE TOWN BY THE GAZETTEER (the editor, 2026-10-29): the
            # Esperanto name in the key, the national name beside it in the sentence; unjoined, as printed
            g = gz.get(("OfJ", town, where.split(",")[0].strip(), ""))
            if g and g["article"]: tk, tshown, tnote = GZ.town_line(g, town); tnote = f"; {tnote}"; cnt["towns by the gazetteer"] += 1
            else: tk = tshown = town; tnote = ""
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦pruvo: «{proof}»⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧{s2}{tnote})"
            shown = DX.clean_name(name) or name
            # a chief delegate's office is the country's, his town only his address's; a vice-chief's too (Garak, 2026-12-22, the VĈD mend)
            if code in ("ĈD", "VĈD") and LATE and where: lines.append(f"- $$$ {hp} **{date}** · {{ofico: {role}, {where}}} · {shown} estas {role} en {where}. · {anc} · {loc} · [G] · {conf}")
            else: lines.append(f"- $$$ {hp} **{date}** · {{ofico: {role}, {tk}}} · {shown} estas {role} en {tshown}. · {anc} · {loc} · [G] · {conf}")
            occ = [r.strip(" .;:") for r in rest if occupation(r)]
            # the address: every chunk after the name that is no occupation or degree, where any of them has a house number
            # or a street word (the first run cut «Van Ostadestraat, 94» to «94», the street word inside the word); a house
            # number of one figure kept («9, East Me. Millian str.», «Heros, 6, 4o»: the accuracy check of 2026-11-01, lines
            # 10 and 21)
            addr = [r for r in rest if not occupation(r) and not DX.DEGREE.match(r.strip())
                    and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))]
            if not any(re.search(r"\d", r) or DX.ADDR.search(r) for r in addr): addr = []
            if addr:
                where_ = ", ".join(addr).strip(" .;:|[")
                # a post-office box is an address, not a dwelling (the check, line 14: «PO. Box, 883»)
                said = f"havas la poŝtan adreson {where_}" if BOX.search(where_) else f"loĝas ĉe {where_}"
                # the town with its national name in brackets after a comma, not in brackets again («(Liono (Lyon))»)
                tw = f", en {tshown}" if "(" in tshown else f" ({tshown})"
                lines.append(f"- $$$ {hp} **{date}** · {{loĝado: {tk}}} · {shown} {said}{tw}. · {anc} · {loc} · [?] · {conf}")
            for o in occ:
                if SOCOFFICE.match(o):
                    lines.append(f"- $$$ {hp} **{date}** · {{ofico: {o}}} · {shown} estas {o}. · {anc} · {loc} · [G] · {conf}"); continue
                lines.append(f"- $$$ {hp} **{date}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    for (y, p, n), (stem, shown, anc) in (DEATHS33.items() if SET == "c33b" else ()):
        if y not in years: continue
        if not any(r[:2] == (p, n) and "mortis" in r[6] for r in NEWS33.get(VOLS[y][0], [])): sys.exit(f"DEATHS33: {y}, PDF {p}, l. {n} prints no «mortis»")
        hp = DX.profile(stem)[2]; cnt["deaths by the supplements"] += 1
        lines.append(f"- $$$ {hp} **{VOLS[y][3]}** · {{morto}} · {shown}, vicdelegito en Perth, mortis (sciigite en la suplemento de la jarlibro {y}). · {anc} · {KEYS[VOLS[y][0]]}, PDF {p}, l. {n} · [BIO] · 📣 (sen fontindiko; ⟦pruvo: «{VOLS[y][4]}»⟧; ⟦identigo: mana legado, la sama vicdelegito en Perth en la unua parto de 1946⟧)")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    os.makedirs(D, exist_ok=True)
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "code", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-delegitoj.md\n\n`[Written by tools/oficiala-jarlibro-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: {'the UEA yearbooks’ delegates, 1965–1974, and the supplements of 1946–1949 (cupel 33b)' if SET == 'c33b' else 'the UEA yearbooks’ delegates, 1947–1964 (cupel 33a)' if SET == 'c33a' else 'the UEA and IEL yearbooks’ delegates (cupel 32)' if SET == 'c32' else 'the Oficiala Jarlibro’s delegates, vice-delegates and sub-delegates'}, {', '.join(map(str, years))}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[8].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# {'The UEA yearbooks 1965–1974, part I, and the supplements of 1946–1949' if SET == 'c33b' else 'The UEA yearbooks 1947–1964, part I' if SET == 'c33a' else 'The UEA and IEL yearbooks 1920–1946' if SET == 'c32' else 'The Oficiala Jarlibro'}'s delegates, read by tool ({a.tag})\n\n`[GENERATED by tools/oficiala-jarlibro-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every person line parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`." + (" Not read yet, the columns run together: " + "; ".join(RECUT.values()) + "." if RECUT else "") + "\n\n")
        fh.write(f"## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[3] or '?'} · {r[4]}: «{r[5]}» · {r[7]} · {r[8]}\n")
        fh.write(f"\n## Lines the parse did not know: {len(unknowns)}\n\n")
        for y, p, n, s in unknowns: fh.write(f"- {y}, PDF {p}, l. {n}: «{s[:160]}»\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
