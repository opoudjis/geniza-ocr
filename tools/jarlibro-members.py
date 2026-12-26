#!/usr/bin/env python3
"""The members' lists of the *Tutmonda Jarlibro Esperantista* 1904–1910, part B (runbook D4c; 2026-10-29, the editor,
after Miles's re-cut at the gutters, `tools/ocr-gutter-cut.py`, so each column reads top to bottom): the entries read by
tool, country by country and town by town, «Dubois H., lernanto en la supra lernejo de komerco, 73, av. de la République.»

    tools/jarlibro-members.py inspect [--years 1906,1907]
    tools/jarlibro-members.py extract --hits HITS.tsv --tag TAG [--years 1904,1905] [--show PDF] [--write]

inspect: each volume's pages outside the societies' part (tools/directory-extract.py PARTS), with the number of lines that
open an entry, the runs of member pages, and the headings found on them (countries in capitals, towns). Writes nothing.

extract (parser b, 2026-10-30; the editor, the order of 19:3x): the members by town of 1904–1907
(RUNS, the main runs inspect finds), country by country («BULGARUJO») and town by town («Dellys (Alger).», «Guyotville.»),
one entry a paragraph, the surname first: «Ganĉef Petko, metalfandisto.», «Ganĉeva (Fi» R.), ul. Cerkoviŝtna, 1408.». A
town heading: a line of its own, «Town (Region).» or one word; of two to five words only where the gazetteer finds it in
the printed country (an entry with no comma, «Kovacef Georgi.», is no town); a bracket with a title and forename
(«Meyer (F0 Clémence).») is a person. An entry becomes lines only as in directory-extract.py: a strong hit (HITS, the name
search over these pages) on the printed surname, borne out by the profile (the heading's town, the initials or the
forename); else held, into the review. Lines: {aperoj: Tutmonda Jarlibro Esperantista YEAR}; {loĝado: ‹town›}, the address
where printed; {profesio: …} for an occupation in Esperanto. Dated by the yearbook's year. Writes, with --write, refusing to
overwrite: dowse/tutmonda-jarlibro-esperantista/facts-return-TAG-members.md, members-TAG.tsv, MEMBERS-REVIEW-TAG.md. Ezri."""
import argparse, collections, csv, glob, importlib.util, os, re, sys, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("dx", os.path.join(ROOT, "tools", "directory-extract.py"))
DX = importlib.util.module_from_spec(spec); spec.loader.exec_module(DX)
spec = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(spec); spec.loader.exec_module(OJ)
GZ = OJ.GZ
csv.field_size_limit(sys.maxsize)

# THE MEMBERS' RUNS (2026-10-30, `inspect`: the runs of 8 entries a page or more, the main one of each volume; the short
# runs before them, «ADRESARO DE LA ESPERANTISTOJ» with full forenames, are another list, not read here)
RUNS = {1904: (57, 235), 1905: (69, 289), 1906: (95, 379), 1907: (69, 107)}
RUNHEAD = re.compile(r"TUTMONDA|JARLIBRO|ADRESARO|ESPERANTIST")
# a town heading: the town, a region in brackets, a period, the margin's junk; no comma outside the bracket, no figure
TOWNH = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-Ž][\wÀ-ž'’.-]*(?:[ -][\wÀ-ž'’.-]+){0,4}?)\s*(?:\((?P<reg>[^()]{1,40})\))?\s*\.?[\s;:|\]\[.'’]{0,4}$")
# a bracket naming a person, not a region: a title or initials first («(Fi» R.)», «(F0 Clémence)», «(Fin Alice)», «(D' X)»)
PERSONB = re.compile(r"^\W{0,2}(?:F\W{0,3}[a-z0-9]{0,3}\W{0,3}(?:\s|$)|Fi|Fino|Fin|Sino|S-ro|S-ino|D['’r]|Dro|Mme|Mlle|Mrs|Miss|Mr|[A-ZÀ-Ž]\.\s"
                     # … or a clergyman's title in Esperanto or French («Requin (abato).»: the re-check of 2026-11-01c, line 21)
                     r"|(?i:abato|pastro|patro|frato|kanoniko|vikario|abbé|curé|chanoine|père|frère)\b"
                     # … or a misread F-ino / S-ino before a forename («Lebrun (Ki Jeanne)», «(Sie Olga)», «(So Ramona)»: 1904
                     # PDF 100, Langres's members after it filed under «Lebrun»), or a noble title («(Cte Jean)»); not any
                     # short word («(gub Lomzynska)», «(bij Brugge)» are regions)
                     # («(King County)» a region: two letters at most after the F, S or K, the OCR's marks apart)
                     r"|[FSK][a-z]{0,2}[0-9!\"'’»°*]{0,3}\s+[A-ZÀ-Ž][a-zà-ž]{2,}\W{0,2}$|(?:Cte|Ctesse|Vte|Vtesse|Mis|Bon|Bonne)\.?\s+[A-ZÀ-Ž]"
                     # … or «S-ino» read «Siro», or the title written out («Kobilina (Siro Raisa).», 1904 PDF 221: Warsaw's
                     # members after her filed under «Kobilina», once the house-number fix of 2026-11-15 closed the entry before)
                     r"|(?:Siro|Sinjorino|Sinjoro|Fraŭlino|Fraulino)\s+[A-ZÀ-Ž])")
# … or an initial in it («Bedouet (S!»e Ch.).», 1905 PDF 72); a region is a name («(Alger.)», «(Constantine)»)
PERSONI = re.compile(r"(?:^|\s)[A-ZÀ-Ž][a-zà-ž]{0,2}\.(?:\s|$)")
# Sinjorino in the bracket, as the OCR reads it («(S° René)», «(Si"o)», «(Siw)», «(S!no)», «(Sino)», «(S-ino)», «(Mme)»)
WIFE = re.compile(r"\(\s*(?:S(?:-?ino\b|i[a-z]?(?=[\W\d])|[!°»\"”'’])|Mme\b|Mrs\b|Madame\b|Señora\b|Sra\b)")
# … but a province's initials are a region («Saint-Hugues (P. Q.).», «Saint-Hyacinthe (P.Q. "e», 1905 PDF 213: both
# taken for a person's, so Beauparlant stayed in Québec; the accuracy check of 2026-11-01)
# (the Q read as a zero, «Saint-Hyacinthe (P. 0.).»: the re-check of 2026-11-01c, line 36, Beauparlant under Saint-Hugues)
# (… and the Distrito Federal's, «Mexico (D. F.).», 1906 PDF 293)
REGABBR = re.compile(r"\s*(?:P\.?\s?[Q0]|N\.?\s?[BSÉ]|N\.?-[BÉ]|B\.?\s?C|S\.?-et-[OM]|S\.?\s?et\s?[OM]|D\.\s?F)\.?\s*")
# (the margin's junk after it only, a letter or two in small at most: «Veitzler (NS! A.», 1905 PDF 226, is a person's)
# (… or a Mexican state's, «Paso del Maĉo (Ver. Gub...», 1906 PDF 293)
UNCLOSED = re.compile(r"^(?P<head>[^()]+\()(?P<reg>(?:P\.?\s?[Q0]|N\.?\s?[BSÉ]|N\.?-[BÉ]|B\.?\s?C|S\.?-et-[OM]|[A-ZÀ-Ž][\wÀ-ž]*\.?\s[GC]ub)\.?)[^()A-Za-z]{0,4}[a-z]{0,2}[^()A-Za-z]{0,2}$")
# an entry ending on a street's abbreviation has its street on the next line
STREETEND = re.compile(r"(?:^|[\s,])(?:r|av|bd|boul|str|pl|ul|ch|rte|route|rue|via|calle|dom)\.?$", re.I)
# … unless the street's name stands before it, English-wise («Woodzell W. H., komercisto, 36, Beatrice av.», 1904 PDF 149:
# the next entry, «Woolland (Fi C.), Mount Drake», taken into his address; the accuracy check of 2026-11-01)
def street_open(s):
    m = STREETEND.search(s)
    return bool(m) and not re.search(r"[A-ZÀ-Ž][a-zà-ž]{2,}", s[:m.start()].rsplit(",", 1)[-1])
# … or on a street's preposition («Berger, …, 110, r. de» / «Preize.», 1905 PDF 175: the street taken for a town)
PREPEND = re.compile(r"(?:^|\s)(?:de|du|des|de la|de l['’]|d['’]|à|au|aux)$")
# THE RUN-ON SPLITTER (Ezri 2026-11-16 08:4x, the editor): an entry with another run into it, the first
# man given the second's address or trade («Gustafsson F. W.» / … / «Niklander Arne, teknikisto, Brunnsgatan», 1904 PDF 85;
# «Gillain M., studento, 27, r. ra Lhonneux H., studento, 23, r. Billy», PDF 70: two columns read as one line; about 400
# passed entries so in run 2026-11-16ud). A NEW ENTRY'S STRONG SHAPE: a surname, then initials with their periods, a bracket,
# or a forename followed after the comma by a small-letter word (a trade: «teknikisto», «studento»); never «Lilla
# Robertsgatan, 7», a street. JM_NO_SPLIT switches both rules off, for a baseline
STRONGENTRY = re.compile(r"^\W{0,3}[A-ZÀ-Ž][a-zà-žĉĝĥĵŝŭ'’-]{2,}(?:[ -][A-ZÀ-Ž][a-zà-ž'’-]{2,})?\s+"
                         r"(?:\([^)]{1,30}\)\s*,|(?:[A-ZÀ-Ž][a-zà-ž]{0,2}\.\s*){1,3},|[A-ZÀ-Ž][a-zà-žĉĝĥĵŝŭ]{2,},\s*[a-zà-žĉĝĥĵŝŭ]{3,})")
# … within one line: a second entry with initials or a bracket after an address (a figure, a street's word or a period before
# it), never after «ĉe», «chez», «c/o», «p. adr.» (a care-of name)
INLINE_SPLIT = re.compile(r"(?<=[\d.,)a-zà-ž])\s+(?:(?!(?:Van|Von|Ten|Ter|Del|Den|Der|De|Le|La|Du|Da|Di|Mac|Mc)\s)\W{0,2}[a-zA-Z]{0,3}\s+)?"
                          r"(?=(?:(?:Van|Von|Ten|Ter|Del|Den|Der|De|Le|La|Du|Da|Di|Mac|Mc)\s+)?[A-ZÀ-Ž][a-zà-žĉĝĥĵŝŭ'’-]{2,}\s+(?:\([A-ZÀ-Ž0-9][^)]{0,29}\)|(?:[A-ZÀ-Ž]\.\s?){1,3}),(?:\s|$))")
# (the particles never the margin's junk: «Van Steenkiste C.» split before «Steenkiste»; a bracket opens with a capital or a
# figure, a title, «(F-ino …)», «(Dr)», «(9)»: «Cou (fotôgrafisto)» was split off as an entry; the test of 2026-11-16 08:4x)
CAREOF = re.compile(r"(?i)(?:ĉe|chez|c/o|p\.\s*adr\.?|bei|presso|en casa de)\s*$")
def split_runon(l):
    """A line's parts, split where a second entry with initials or a bracket begins after an address (see INLINE_SPLIT)."""
    if os.environ.get("JM_NO_SPLIT"): return [l]
    parts, rest = [], l
    while True:
        m = next((m for m in INLINE_SPLIT.finditer(rest) if m.start() > 0 and rest[:m.start()].count(",") >= 1
                  and not CAREOF.search(rest[:m.start()])), None)
        if not m: break
        parts.append(rest[:m.start()].rstrip()); rest = rest[m.end():]
    return parts + [rest]
# the margin's junk after an entry's closing mark, of either case («… r. de la Pierre. XU», «… Sophie). LED», 1905 PDF 175)
MARGIN = re.compile(r"(?<=[.,)!?:])(?:\s+[^\s.,]{1,3}){1,3}$")
# the gutter's letters before an entry (see entries): one to three capitals, a capital and a small letter not a particle, a
# capital and a spaced period, a figure and a letter, or a small letter alone; with marks about them (Ezri 2026-11-15)
MJCAP = re.compile(r"^[^\s\w]{0,2}(?:[A-Z]{1,3}|(?!(?:Le|La|De|Di|Da|Du|Mc|St|El|Al|Ek|Li|Wu|Bo|Ho|Ma|Mo|Do|Re|Ri)\b)[A-Z][a-z]|[A-Z] \.|\d[a-zà-ž]|[a-zà-žı])[^\s\w]{0,2}\s+")
NAMEAFTER = re.compile(r"[A-ZÀ-Ž][a-zà-žĵ'’-]+(?:[ -][A-ZÀ-Ž][a-zà-ž'’-]+)?(?:\s*,|\s+(?:\(|(?:[A-ZÀ-Ž][a-zà-ž]{0,2}\.\s*){1,3}|[A-ZÀ-Ž][a-zà-ž]+[.,]))")
# … and after a heading's period, figures among it («Troyes. ; 1 |», «Troussencourt (Oise). 14»)
HEADJUNK = re.compile(r"\.[\s;:|\]\[.'’\d]{1,6}$")
# a street the entries name («24, r. Gustave-Courbet»): a heading of that name in the same town, where the gazetteer finds
# no town of it, is the address run on («Kalb, …» / «Gustave-Courbet.», 1905 PDF 158; «Chanzy. s kig», 1906 PDF 157)
STREETNAME = re.compile(r"(?:^|[\s,])(?:r|rue|bd|boul|av|pl|quai|cours|allée|chemin|impasse|place|route|str|ul|road|street)\.?\s+"
                        r"(?:de\s+la\s+|de\s+l['’]|du\s+|des\s+|de\s+|d['’])?([A-ZÀ-Ž][\wÀ-ž'’-]+(?:[ -][A-ZÀ-Ž][\wÀ-ž'’-]+){0,2})")
# … and a heading ending on a street's word is no town («Mistersamuelsgatan», run p's sample)
STREETLINE = re.compile(r"^\W{0,3}(?:\d{1,4}(?:\s*(?:bis|ter))?[a-z]?\s*,\s*\S|(?:r|av|bd|boul|pl|faub|ch|rte)\.\s*\S|(?:rue|via|calle|bd)\s+\S)")
NAMEAFTERNUM = re.compile(r"^\W{0,3}\d{1,4}[a-z]?\s*,\W{0,3}\d?[A-ZÀ-Ž][a-zà-žĉĝĥĵŝŭ'’-]{2,}(?:\s+(?:[A-ZÀ-Ž][a-zà-ž]{0,3}\.|\()|\s+[A-ZÀ-Ž][a-zà-žĉĝĥĵŝŭ]{2,}\s*,|\s*,\s*\d)")
STREETWORD = re.compile(r"(?:gatan|gata|gade|gasse|straße|strasse|str|vej|vägen|ulica|road|street|lane|rue)\.?$", re.I)
COUNTRYW = re.compile(r"(?:UJO|IO|ANDO|ONO|IKO|ALO|ILO|AĴO|LANDO|RESPUBLIKO|INSULOJ|AMERIKO|AFRIKO|AZIO|EŬROPO|OCEANIO|USONO|KANADO)\b")
DEST = os.path.join(DX.G, "dowse", "tutmonda-jarlibro-esperantista")
_TOWN = {}
RAW = {}   # (year, line) → a town heading's line as read, for --towns

# THE COUNTRY HEADINGS (2026-10-30, `--countries`: of 334 headings in capitals, a third misread, cut short or the page's
# running head): a heading is a country by the gazetteer's own mending (`pcountry`: as printed, or one letter off), else
# by a known country's key it begins or ends («Ancujo» Francujo, «MAROKUJ» Maroko, «JAPA» Japanujo), the country in
# force first; a heading that names none is the margin's or the running head's, and the country in force stands
KNOWN = sorted(set(GZ.CKEYS) | set(GZ.EMPIRE))
NAMED = {"austr": "Aŭstrio", "rus": "Rusio", "german": "Germanio", "hungar": "Hungario", "turk": "Turkio", "brit": "Britio",
         "pol": "Pollando", "austrohungar": "Aŭstrio-Hungario"}
# the period's names the keys do not meet, and the headings read only by the towns under them (each checked by the first
# towns `--countries` prints after it)
PERIOD = {"granda britanujo": "Britio", "granda britujo": "Britio", "britanujo": "Britio", "britujo": "Britio",   # «BRITUJO» alone, 1905 PDF 184 after the re-cut of 2026-11-15: the gazetteer's «Unuiĝinta Reĝlando» otherwise
          "hinujo": "Ĉinio", "hindo hinujo": "Vjetnamio",
          "hindo hinuio": "Vjetnamio", "luxembourg": "Luksemburgio", "nova zelando": "Nov-Zelando", "nova kaledonio": "Francio",
          "transvaalo": "Sud-Afriko", "kanariaj insuloj": "Hispanio", "anariaj insuloj": "Hispanio", "islas canarias": "Hispanio", "porto ricco": "Porto-Riko",
          "philippines": "Filipinoj", "filipinaj insuloj": "Filipinoj", "holandujo": "Nederlando", "holanda": "Nederlando",
          "svisujo": "Svislando", "persujo": "Irano", "bohemujo": "Ĉeĥio", "belga kongo": "",
          # cut short («MAROKUJ(», 1905 PDF 215; «MAROKUJ», 1904 PDF 164: Ceuta's members kept Malta)
          "marokuj": "Maroko"}
# (year, line) → the country: misread past mending, named by the towns that follow
# (KEYED BY LINE, so a recupel that renumbers a volume moves them: the re-cut of 2026-11-15, cupel24a-d, renumbered 1904 and
# 1905; every key there was mapped from the superseded text to the new by its page and words, scratch jm_rekey.py, one by
# eye on a re-cut page, 1904 «PHILIPPINES (ILES)» 26102 → 27431. Not built yet: the keys by page and words, as TOWN_AT is)
BYLINE_LINES_OLD = {
          # the re-cut of 2026-11-15 split 1904 PDF 163's running head («MADAGASKARO — N» atop the left column: Canada's
          # last towns filed under Madagascar) and left its headings garbled («ASKARN», «p MALAKA'O», «MALLIA (MALLU-ILALUI»);
          # the Malacca heading was never read in any year («MALAKAU (MALACCA)» 1905, «MALAK #0» 1906: J. Emeric of Kuala
          # Lipis filed under Madagascar, and under Luxembourg at Ifanadiana) (Ezri 2026-11-15 14:0x)
          # (the mended cut of 2026-11-15, cupel24a-e, reads the page in strips: Canada, Madagascar, Malacca, Malta, Canada again
          # under the running head «IALAKA’S — MALTA 143.», Madagascar again, Malta again; with COUNTRY_AT (1904, 26719))
          (1904, 26646): False, (1904, 26673): "Madagaskaro", (1904, 26683): "Malajzio", (1904, 26687): "Malto", (1904, 26745): "Madagaskaro",
          (1904, 26755): "Malto",
          # 1904 PDF 166 in strips too: «PEI» (PERUO) over Peru's towns, «PHILIPPIN» and Manila, «ERUO» and Lima again (with
          # COUNTRY_AT and TOWN_AT), «NES (ILES)» and Manila again
          (1904, 27125): "Peruo", (1904, 27308): "Filipinoj",
          (1905, 36257): "Malajzio", (1906, 47951): "Malajzio",
          # 1906 PDF 291, its column blocks interleaved: Canada's last towns after «LUXEMBOURG (GR», then «(COLOMBIA)», «ANDA
          # DUKLANDO)» and «MA D A À S KA RU» (with COUNTRY_AT (1906, 47910))
          (1906, 47931): "Kolombio", (1906, 47936): "Luksemburgio", (1906, 47944): "Madagaskaro",
          (1904, 7220): "Aŭstralio", (1904, 8448): "Brazilo", (1904, 24588): "Hispanio", (1904, 25256): "Hungario",
          (1904, 27202): "Filipinoj", (1905, 9736): "Aŭstralio", (1905, 13166): "Bulgario", (1905, 14985): "Francio",
          (1905, 33354): "Hispanio", (1905, 48810): "Svislando", (1905, 49133): "Sud-Afriko", (1906, 17426): "Filipinoj",
          (1906, 26056): "Francio", (1906, 43046): "Hindio", (1906, 47041): "Japanio", (1906, 62677): "",
          (1907, 17239): "Hispanio", (1907, 17459): "Nederlando", (1907, 17603): "Rumanio", (1907, 18160): "Turkio",
          (1907, 18245): "Nov-Zelando", (1905, 30062): "Germanio", (1905, 37345): "Rusio", (1907, 16942): "Germanio",
          (1904, 28268): False, (1907, 17072): False,
          # cut to three letters, below the rule's floor
          (1904, 11670): "Danio", (1904, 38790): "Svislando", (1906, 61555): "Svedio", (1907, 13814): "Danio", (1907, 17571): "Rumanio",
          # mended to the wrong country by the rule («TRAN» Irano, the towns Johannesburg, Pretoria; «CIAN» Ĉinio, the towns
          # Saigon, Mytho; «BELGA» of Belga Kongo); False: no heading at all, the country in force stands
          (1905, 49119): "Sud-Afriko", (1906, 42969): "Vjetnamio", (1905, 33250): "Vjetnamio", (1904, 8378): "",
          (1904, 34563): False, (1907, 14429): False, (1904, 32656): False, (1905, 16074): False,
          # the margin's small letters after it, or past reading («I MEKSIKUJO pe |», «MEKSIKUJO i |», «a MARNKIIN
          # /MAaRAC,;: i»): Mexico's members kept Morocco or Malta (the fourth re-check of 2026-11-01); read though not
          # in capitals
          (1905, 36459): "Meksiko", (1906, 48137): "Maroko", (1906, 48148): "Meksiko",
          # «AŬSTRIO j»: Austria's 723 members kept Australia; «AŬST» over Jamaica and San Salvador, the columns run
          # together, no country; 1906's run opens in Austria-Hungary's one list under the running head only
          # («AUSTRIO-HUNGARUJO 51 1», PDF 95: 490 entries without a country), named as its PDF 101 on
          (1905, 9759): "Aŭstrio", (1905, 9724): "", (1906, 10922): "Aŭstrio",
          # THE COUNTRY SURVEY OF 2026-11-01 (the editor): the bold headings past reading, found
          # where a run's towns are another country's by eo.wikipedia («BELUUJU», «HOLANNITNO», «DULLUUJU», «LI DANUJO I»,
          # «FINLANUUJU H», «GFKMANUJU», «HISPANUTIO», «EGE PERDO», «FUNIU», «QWIGITTN», «j TINTIZIN», «UNU1ULLAJ DIALUJ
          # AMEHKIHKAJ», «KIMNMNANUUJU», «| SVENTIN», «| NOVA Z»), each checked by the towns after it
          (1904, 8555): "Belgio", (1904, 11756): "Finnlando", (1904, 24972): "Nederlando", (1904, 25711): "Kanado",
          (1904, 39237): "Usono", (1905, 14766): "Finnlando", (1905, 34811): "Hungario", (1905, 35024): "Italio",
          (1905, 37176): "Porto-Riko", (1905, 37196): "Portugalio", (1905, 47542): "Svedio", (1906, 13411): "Belgio",
          (1906, 15515): "Bulgario", (1906, 17143): "Danio", (1906, 17435): "Finnlando", (1906, 37426): "Germanio",
          (1906, 43350): "Hispanio", (1906, 48671): "Peruo", (1906, 48899): "Portugalio", (1906, 61976): "Svislando",
          (1906, 62738): "Tunizio", (1906, 62852): "Usono", (1907, 12180): "Argentino", (1907, 12569): "Meksiko",
          (1907, 12582): "Usono", (1907, 13508): "Belgio", (1907, 13861): "Francio", (1907, 17828): "Svedio",
          (1907, 18221): "Nov-Zelando",
          # … and the running heads over the last towns of the country before («LUXEMBOURG — BULGARUJO 55» over Belgium's
          # Virton and Ypres, «HUNGARUJO 135» over Holland's Rotterdam, «HOLANDUJO 99» over Spain's Elche), the stray
          # «p HOLA» over Spain's Valgañon: no heading
          (1904, 38883): False,   # «ISUJO», SVISUJO's second half (1904 PDF 231): Islando over Switzerland's Geneva … (DO10)
          (1904, 10044): False, (1904, 25139): False, (1907, 17321): False, (1905, 34558): False, (1906, 15515): False}
# (year, line) → the country from that line on, the line itself read as ever: where the columns ran together and the
# country begins at a town, its heading elsewhere (1906 PDF 121: «… BULGARUJO» among Brazil's last towns, Bulgaria from
# Boĵuriŝte; PDF 282: Holland's last towns after the Canaries, from Rhenen)
COUNTRY_AT_LINES_OLD = {(1906, 15580): "Bulgario", (1906, 46420): "Nederlando", (1906, 47910): "Kanado", (1904, 26719): "Kanado", (1904, 27209): "Peruo",
              # DO10 of the build-debt review of 2026-12-17 (Miles, the editor 22:2x): the blocks under a wrong country
              # found by testing each town against its country by the gazetteer, each page looked at line by line (scratch
              # do10_heads.py on run 2026-11-23tj). 1904 PDF 85: Finland's last towns under «FRANC.», Konakry between
              (1904, 11840): "Gvineo", (1904, 11843): "Finnlando",
              # 1905 PDF 103, in strips: Finland under «FRANCA GUINEO», Konakry, France (Agde), Finland again (Uleaborg …),
              # Guinea's Karoussa, then «CUJO»: France (Guinea's entries without a town read, 14949–14980, left as they were)
              (1905, 14834): "Finnlando", (1905, 14862): "Gvineo", (1905, 14902): "Francio", (1905, 14926): "Finnlando",
              (1905, 14982): "Gvineo", (1905, 14985): "Francio",
              # 1905 PDF 288 on: the United States' towns (Benzonia, Birmingham, Cleveland … Oakland) under Sud-Afriko, their
              # heading only in the running head («… UNUIGITAJ ŜTATOJ AMERIKAJ 261», read as Tunizio)
              (1905, 49209): "Usono",
              # 1906 PDF 286 in strips: Italy's last towns (Torino; Vercelli, Vicenza), Japan, Canada («KA» … «NADO»)
              (1906, 47044): "Italio", (1906, 47059): "Japanio", (1906, 47092): "Kanado", (1906, 47117): "Italio",
              (1906, 47130): "Japanio", (1906, 47164): "Kanado",
              # 1906 PDF 359: Russia's last towns (Zamostje … Zysmory) under «SENEGALO —»; Senegal from «SENEGALO VA»
              (1906, 59908): "Rusio", (1906, 60014): "Senegalo",
              # 1906 PDF 360: Tombouctou under «SUDANO FRANCA (AFRIKO)», unread; Sweden's towns from Aborrtrask, its heading lost
              # («UUJU»), all under Serbio
              (1906, 60043): "Franca Sudano", (1906, 60050): "Svedio",
              # 1907 PDF 69: Algeria's last towns under «MADAGASKAI», Funchal (Madeira), Pretoria under Senegalo
              (1907, 12134): "Alĝerio", (1907, 12148): "Portugalio", (1907, 12157): "Sud-Afriko", (1907, 12163): "Senegalo"}
# (year, PDF page) → (the heading's line as read, a pattern; town; region): a town heading past every rule, broken over two
# lines with the margin's junk before it and its bracket misread («LV” Warszava Varsovio, Warschau]» / «(Polujo).», 1904 PDF
# 220; «Waarszava Varsovio, Warschau]» / «(Polujo).», 1906 PDF 356; the same in 1905 PDF 273 once Miles's re-cut of
# 2026-11-15 read its columns apart). Warsaw's members were filed under the town before, Walk (Valka): «L. Zamenhof loĝas en
# Valka (Walk), Zelazna ul., 75» (Ezri 2026-11-15 09:4x, the editor). Matched by the page and the line's words, not
# its number, which a recupel moves (the re-cut of 2026-11-15 moved 1904's from l. 35561 to l. 37371); the bracket line
# after it, «(Polujo).», is left off
TOWN_AT = {(1904, 220): (r"W\w?arsz?a[wv]a\s+Varsovio,\s*Warschau", "Warszawa", "Polujo"),
           (1905, 273): (r"W\w?arsz?a[wv]a\s+Varsovio,\s*Warschau", "Warszawa", "Polujo"),
           (1906, 356): (r"W\w?arsz?a[wv]a\s+Varsovio,\s*Warschau", "Warszawa", "Polujo"),
           (1904, 166): (r"^\W*ERUO\W*$", "Lima", "")}   # Peru's second strip after the Philippines' (BYLINE), Lima's members
TOWN_AT_REG = re.compile(r"^\W*\(\s*Polujo\s*\)\W*$")
# (year, PDF page) → [(pattern, town, region)]: more such headings, several a page. SWITZERLAND 1905 PDF 284 AND 1906 PDF
# 372: «11 Genève (Genf, Ginevra.» (its bracket never closed, so its comma stands outside it), «Fribourg Freiburg.» (two
# names), «Dardagny, près Genève.» (a comma), «4! Gams (Rheinthal).» (the margin's figure): Geneva's members, Edmond
# Privat's «10, r. de Florissant» among them, were filed under Frauenfeld, 79 entries in 1905 and 87 in 1906 (Ezri
# 2026-11-15 22:3x, the editor). Geneva as 1907 has it, «Geneve». (1904's Swiss page 231 has its columns
# interleaved, a cut's matter, not these headings')
TOWN_AT_MORE = {(y, p): [(r"^\W*Dardagny,\s*pr[eè]s\s+Gen[eè]ve\.?\s*$", "Dardagny", ""),
                         (r"^\W*Fribourg\s*\(?\s*Freiburg\)?\.?\s*$", "Fribourg", ""),
                         (r"^\W*\d*\W*\s*Gams\s*\(\s*Rheinthal\s*\)", "Gams", ""),
                         (r"^\W*\d*\W*\s*Gen[eè]v[eé]\s*\(\s*Genf,\s*Ginevra", "Geneve", "")]
                for y, p in ((1904, 231), (1905, 284), (1906, 372))}   # (1904 PDF 231 after Miles's re-cut of 2026-11-16, RN-2026-11-16-1)
# (year, PDF page) → [pattern]: lines with a heading's shape that are entries, a member printed by the surname alone, never
# a town (the doubtful-town rule kept their members' lines but put them under the name: «Canette.» took Fribourg's 17
# members of 1904, «A Campiche.» Rolle's, «Fierabend.», «Peterson.» in Sweden; «Nicole.» under Gilly-sur-Rolle 1905;
# «Martin (F°-Marie).» 1906; «Jaton.», «Nicole.», «Sovet.», each the one member under its town, 1904; Ezri 2026-11-16 00:3x,
# from Miles's notice RN-2026-11-16-1 and the run 2026-11-16ua; «Vale.» after Upsala left a doubtful town: a town's or a name's)
NOT_TOWN_AT = {(1904, 230): [r"^\W*Peterson\.\W*$"], (1904, 231): [r"^\W*Canette\.\W*$", r"^\W*Jaton\.\W*$", r"^\W*Nicole\.\W*$"],
               (1904, 232): [r"^\W*(?:A\s+)?Campiche\.\W*$", r"^\W*Fierabend\.\W*$", r"^\W*Sovet\.\W*$"],
               (1905, 284): [r"^\W*Nicole\.\W*$"], (1906, 372): [r"^\W*Martin\s*\(F"],
               # «La Condamine» at the end of a Monaco address, wrapped to a line of its own: Monaco's members from
               # Chauvet on filed under a town «Condamine» (Ezri 2026-11-21, the seven pages' mend)
               (1905, 217): [r"^\W*(?:p\s+)?Condamine\.\W*$"], (1906, 294): [r"^\W*(?:p\s+)?Condamine\.\W*$"],
               # LYON'S ADDRESSES WRAPPED after a blank line, read as towns (DO10 of the build-debt review of 2026-12-17;
               # Miles, the editor 22:2x): «Croix-» / «toucle.» (Croix-Rousse) 1904 PDF 113, the town «Croix» over 306
               # of Lyon's members to PDF 115; «Montchat.» (… 133, chemins des Pins, Montchat) 1906 PDF 181, over 518 to
               # PDF 185; «Hugo.» (r. Victor- / Hugo) 1906 PDF 185, over about 30
               (1904, 113): [r"^\W*Croix-\W*$", r"^\W*toucle\.\W*$"], (1906, 181): [r"^\W*Montchat\.\W*$"], (1906, 185): [r"^\W*Hugo\.\W*$"],
               # 1904 PDF 179: two of Jalta's members, «Berlin (So Elisaveta Mihajlovna).», «Gladkova (Siv Varvara …)», read as
               # towns over 23 of Jalta's members, and «Umerova.» (an address's «dom Umerova») over 40 more (DO10)
               (1904, 179): [r"^\W*Berlin\s*\(S", r"^\W*Gladkova\s*\(S", r"^\W*Umerova\.\W*$"]}
# (year, PDF page) → [(pattern, country, town, region, heading)]: THE PAGES PRINTED IN BANDS. A country's heading runs across
# the page and its towns fill both columns beneath it, so the cut, reading each column top to bottom, interleaves the bands:
# 1904 PDF 155 Holland's top, Hungary's top, Holland's foot, Hungary's foot (Winterswijk, Zwolle, Zwijndrecht under Hungary,
# Budapest's Miletz and Seper under «Zwijndrecht»); 1905 PDF 204 Spain's last towns under the Dutch Indies; 1905 PDF 217 and
# 1906 PDF 294 Mexico's last towns under Monaco and Monaco's under Mexico's; 1906 PDF 291 Tananarive and Malta; 1906 PDF 295
# Norway under New Caledonia and New Zealand; 1907 PDF 80 Bulgaria under Belgium and Denmark. At the first line of each band
# (matched by the page and its words, as TOWN_AT, not by number): the country (None: the one in force stands) and the town
# (None: as read; "": none) from it on; heading True: the line is a heading's or the margin's and read no further, else it is
# read as ever (an entry, or a town heading). The bands from the look images of Miles's re-cut,
# sources/ocr-work/gutter-2026-11-20-jarlibro/look/ (Ezri 2026-11-21, the editor 2026-11-20)
SWITCH_AT = {
    # DO10 (2026-12-18, Miles): 1904 PDF 167 read anew by ocr-gutter-cut.py --lists --reorder, its heading «RUMANUJO» read «ANUJO»
    (1904, 167): [(r"^\W*(?:RUM)?ANUJO\W*$", "Rumanio", "", "", True)],
    (1904, 155): [(r"^\W*Buda\s*Pest\.?\W*$", None, "Budapest", "", True),
                  (r"^\W*Begemann\b", "Nederlando", "Utrecht", "", False),
                  (r"^\W*Waatergraafsmeer\b", None, "Watergraafsmeer", "", True), (r"^\W*dam\.\W*$", None, "Watergraafsmeer", "", True),
                  (r"^\W*IRUJO\W*$", "Hungario", "Budapest", "", True),
                  (r"Csicso\s+Keresztur", None, "Csicsókeresztúr", "", True), (r"Diosgyar\s+Gyartelep", None, "Diósgyőr-Gyártelep", "", True)],
    (1905, 204): [(r"^\W*Vidal\s+Puchals\b", "Hispanio", "Valencia", "", False),
                  (r"^\W*HINDUJO\b", "Nederlando", "", "", True), (r"^\W*NnTIn\b", "Nederlando", "", "", True),
                  (r"moni\s+ms\s+vow", "Nederlando", "", "", True)],
    (1905, 217): [(r"^\W*Takubo\b", "Meksiko", None, None, False), (r"^\W*NORVEGUJO\s+191\b", "Meksiko", "", "", True)],
    (1906, 291): [(r"^\W*Trappe\s*\(la", "Kanado", "La Trappe", "", True), (r"^\W*Madeleine\s*\(la\)", None, "La Madeleine", "", True),
                  (r"^\W*Tananarive\.?\W*$", "Madagaskaro", "Tananarive", "", True), (r"^\W*LTO-MAT", "Malto", "", "", True)],
    (1906, 294): [(r"^\W*Tenosiko\b", "Meksiko", None, None, False), (r"^\W*tINCLANDO\)", "Monako", "Monaco", "", True)],
    (1906, 295): [(r"^\W*Kyvik\b", "Norvegio", "Haugesund", "", False), (r"ZELANDO\W+PARAGVAJO", "Norvegio", "", "", True),
                  (r"UVELLE\s+CALEDONIE", "Francio", "Noumea", "", True), (r"^\W*Prony\s*\(Baie", None, "Prony", "", True),
                  (r"^\W*\(NEW\s+ZEELAND\)", "Nov-Zelando", "Invercargill", "", True)],
    (1907, 80): [(r"^\W*Vaux-sur-Chevremont\b", None, "Vaux-sous-Chèvremont", "", True), (r"^\W*DrrTTr\b", None, "", "", True),
                 (r"^\W*BDULUAKUJU\b", "Bulgario", "", "", True), (r"^\W*TDAN\W*$", "Bulgario", "", "", True),
                 (r"^\W*UJO\W*$", "Danio", "Kopenhaguen", "", True),
                 (r"^\W*Gr[oö]nfeld\s+per\s+R[oö]nde", None, "Grönfeld per Rönde", "", True),
                 (r"^\W*Aigremont,\s*par\s+Villefranche", None, "Aigremont", "Aveyron", True),
                 (r"^\W*Rouerge\s*\(Aveyron\)", None, "Aigremont", "Aveyron", True),
                 (r"^\W*Amiens\s*\(Somme\)", None, "Amiens", "Somme", True)]}
CONTINENT = re.compile(r"^(?:afriko|ameriko|azio|azia|eŭropo|europo|oceanio|sud ameriko|suda ameriko|okcidenta afriko)$")
# THE RUNNING HEAD, the page's countries and its number («BULGARUJO 81», «MALTA — MAROKUJO — MEKSIKUJO 189», «GEKMANUJO ;
# 191 l»), in the plain type the OCR reads where it garbles the bold headings («DULLUUJU», «FINLANUUJU H»)
RUNNING = re.compile(r"^\W{0,4}(?:\d{2,3}\s+)?(?P<names>[A-ZÀ-ŽĈĜĤĴŜŬ][A-ZÀ-ŽĈĜĤĴŜŬ() —–-]{3,60}?)[\s;:,.|]*\d{2,3}\b.{0,12}$")
# the empire's head names its lands' countries too
WITHIN = {"Aŭstrio-Hungario": {"Aŭstrio", "Hungario"}}

def running_countries(t):
    """The countries a running head names, in order; a name mended only where its first two letters are the country's
    («MANUJO», GERMANUJO cut, is not Danio), or a period name («GRANDA BRITUJO»)."""
    m = RUNNING.match(t)
    if not m: return []
    out = []
    for x in re.split(r"\s+[—–-]\s+", m.group("names")):
        # (the margin's letters before it left off: «F SVEDUJO 347», 1906 PDF 361)
        h = re.sub(r"^(?:[A-ZÀ-ŽĈĜĤĴŜŬ]{1,2}\s+)+(?=[A-ZÀ-ŽĈĜĤĴŜŬ]{4})", "", re.sub(r"[^A-ZÀ-ŽĈĜĤĴŜŬ -]", "", x).strip())
        c = country_of(h, "") if len(h.replace(" ", "")) >= 4 else None
        if c and (GZ.fold(h) in PERIOD or GZ.fold(h)[:2] == GZ.fold(c)[:2]): out.append(c)
    return out

def country_of(h, current):
    """The country a heading names, or None (not a country's heading: the one in force stands)."""
    words = GZ.fold(h).split()
    for n in (3, 2, 1):
        w = " ".join(words[:n])
        if len(words) < n or not w: continue
        if w in PERIOD: return PERIOD[w]
        if CONTINENT.match(w): return ""
        # a key of three letters is mended to too many («HIS» Islando, «KAJ» Tajlando, «HILO» Ĉilio in France), unless the
        # word printed is whole («RUSUJO», «DANUJO»: their keys «rus», «dan»; run s missed them all)
        if len(GZ.ckey(w).replace(" ", "")) < 4 and len(w.replace(" ", "")) < 5: continue
        c = GZ.pcountry(w)
        if c: return GZ.CKEYS.get(GZ.ckey(c)) or NAMED.get(GZ.ckey(c), c)
    k = GZ.ckey(words[0]) if words else ""
    if len(k) < 4: return None
    cur = GZ.ckey(current)
    hit = [x for x in KNOWN if len(x) >= 3 and (x.startswith(k) or x.endswith(k))]
    if cur in hit: return current
    if len(hit) == 1: return GZ.CKEYS.get(hit[0]) or NAMED.get(hit[0], "")
    return None

def is_town(t, reg, country):
    """Whether a heading-shaped line names a town (see the docstring); cached."""
    # (a bracket ending on a particle is a person's: «Migno (Eugene de).», 1907 PDF 213, taken for a town)
    # (… but one ending on «Gub.», the OCR's «Cub.», is a Mexican state's, though «Gub.» and «Ver.» look like initials:
    # «Puebla (Puebla Gub.).», «Orizaba (Ver. Gub.).», 1906 PDF 293, all refused, their members kept Jalapa; the fourth
    # re-check of 2026-11-01)
    if reg is not None and re.search(r"(?:^|[\s.])[GC]ub\.?\s*$", reg): return True
    if reg is not None: return bool(REGABBR.fullmatch(reg)) or (not PERSONB.match(reg) and not PERSONI.search(reg)
                                                                and not re.search(r"(?:^|\s)(?:de|d['’]|du|von|van|la|le)\s*$", reg))
    # three letters only where the gazetteer knows the town (Ham, Ath, Hjo; run r's sample: «Jul.» taken for one)
    if len(t.split()) == 1: return len(re.sub(r"\W", "", t)) >= 4 or (len(re.sub(r"\W", "", t)) == 3 and gz_known(t, country))
    return gz_known(t, country)

def gz_known(t, country):
    """Whether the gazetteer finds a place of that form in that country; cached."""
    k = (t, country)
    if k not in _TOWN: _TOWN[k] = bool(GZ.resolve(t, country)[0])
    return _TOWN[k]

# THE TWO TABLES ABOVE, RE-KEYED BY THE LINE'S OWN TEXT (DO10, Miles, 2026-12-19; the editor):
# BYLINE_LINES_OLD and COUNTRY_AT_LINES_OLD were keyed by the line's number in the text of 2026-11-15 to 2026-12-17; chain
# 2026-12-18-cu27c re-cut the volumes and moved the lines (by -37 to +177 a page), so in run 2026-12-18tk most rows fell on
# other lines: a person's line read as a heading (its town ended, the members after it «held: sen urbo»), the heading left
# unread, and a «False» row dropping a person's line. Each row is now (year, page, the line's text) -> value, resolved on
# the text at each run (line_rows); a row whose text no line of its page holds, or more than one, is printed and not applied.
# The old tables are kept for their notes. The new line of each found by the page's offset between runs 23tj and tk
# (entries matched by name and address), each looked at (scratch rekey.py, gen_rows.py)
BYLINE_AT = {
    (1904, 59, '^\\s*5\\ AUDINALIU\\ \\|\\s*$'): 'Aŭstralio',   # was l. 7220
    (1904, 66, '^\\s*BELGA\\s*$'): '',   # was l. 8378
    (1904, 66, '^\\s*ITITINO\\s*$'): 'Brazilo',   # was l. 8448
    (1904, 67, '^\\s*BELUUJU\\ \\|\\s*$'): 'Belgio',   # was l. 8555
    (1904, 75, '^\\s*LUXEMBOURG\\ —\\ BULGARUJO\\ 55\\ \\|\\s*$'): False,   # was l. 10044
    (1904, 84, '^\\s*DAY\\s*$'): 'Danio',   # was l. 11670
    (1904, 84, '^\\s*N\\ FINLANDUJO\\ 1\\s*$'): 'Finnlando',   # was l. 11756
    (1904, 151, '^\\s*INUJO\\s*$'): 'Hispanio',   # was l. 24588
    (1904, 154, '^\\s*\\|\\ HOLANNITNO\\s*$'): 'Nederlando',   # was l. 24972
    (1904, 155, '^\\s*HUNGARUJO\\ 135\\ \\|\\s*$'): False,   # was l. 25139
    (1904, 155, '^\\s*IRUJO\\s*$'): 'Hungario',   # was l. 25256
    (1904, 158, '^\\s*TADO\\s*$'): 'Kanado',   # was l. 25711
    (1904, 163, '^\\s*:\\ MADAGASKARO\\ —\\ MA\\)\\s*$'): False,   # was l. 26646
    (1904, 163, '^\\s*MADAGAS\\s*$'): 'Madagaskaro',   # was l. 26673
    (1904, 163, "^\\s*MALAKA'O\\ \\(N\\s*$"): 'Malajzio',   # was l. 26683
    (1904, 163, '^\\s*MALTA\\ \\(MAL\\s*$'): 'Malto',   # was l. 26687
    (1904, 163, '^\\s*ASKARO\\s*$'): 'Madagaskaro',   # was l. 26745
    (1904, 163, '^\\s*LTO\\-MALTE\\)\\s*$'): 'Malto',   # was l. 26755
    (1904, 166, '^\\s*PEI\\s*$'): 'Peruo',   # was l. 27125
    (1904, 166, '^\\s*PHILIPPIN\\s*$'): 'Filipinoj',   # was l. 27202
    (1904, 166, '^\\s*NES\\ \\(ILES\\)\\s*$'): 'Filipinoj',   # was l. 27308
    (1904, 173, '^\\s*ISUJO\\s*$'): False,   # was l. 28268
    (1904, 196, '^\\s*PERS\\s*$'): False,   # was l. 32656
    (1904, 206, '^\\s*TIRANO\\.\\ PSDENRANTISMTA\\s*$'): False,   # was l. 34563
    (1904, 231, '^\\s*SVIS\\s*$'): 'Svislando',   # was l. 38790
    (1904, 231, '^\\s*ISUJO\\ \\|\\s*$'): False,   # was l. 38883
    (1904, 234, '^\\s*UNUIGITAJ\\ ŜT\\s*$'): 'Usono',   # was l. 39237
    (1905, 74, '^\\s*AŬST\\s*$'): '',   # was l. 9724
    (1905, 74, '^\\s*RATIN\\s*$'): 'Aŭstralio',   # was l. 9736
    (1905, 75, '^\\s*AŬSTRIO\\ j\\s*$'): 'Aŭstrio',   # was l. 9759
    (1905, 93, '^\\s*IRTIO\\s*$'): 'Bulgario',   # was l. 13166
    (1905, 102, '^\\s*\\|\\ II\\ NLANUUJU\\ y\\s*$'): 'Finnlando',   # was l. 14766
    (1905, 103, '^\\s*CUJO\\s*$'): 'Francio',   # was l. 14985
    (1905, 108, '^\\s*TKAJ\\s*$'): False,   # was l. 16074
    (1905, 178, '^\\s*\\&\\ ULRMANUJU\\s*$'): 'Germanio',   # was l. 30062
    (1905, 197, '^\\s*HINDUJO\\ —\\ ĤINU\\s*$'): 'Vjetnamio',   # was l. 33250
    (1905, 197, '^\\s*NUJO!\\s*$'): 'Hispanio',   # was l. 33354
    (1905, 204, '^\\s*p\\ HOLA\\s*$'): False,   # was l. 34558
    (1905, 206, '^\\s*\\[7\\ AHUNMUANUJU\\s*$'): 'Hungario',   # was l. 34811
    (1905, 207, '^\\s*ITALUJO\\s*$'): 'Italio',   # was l. 35024
    (1905, 214, '^\\s*MALAKAU\\ \\(MALACCA\\)\\s*$'): 'Malajzio',   # was l. 36257
    (1905, 215, '^\\s*I\\ MEKSIKUJO\\ pe\\ \\|\\s*$'): 'Meksiko',   # was l. 36459
    (1905, 219, '^\\s*PORTO\\ RICCO\\ \\(via\\s*$'): 'Porto-Riko',   # was l. 37176
    (1905, 220, '^\\s*PAORTIGATNMIN\\s*$'): 'Portugalio',   # was l. 37196
    (1905, 221, '^\\s*ISUJO\\s*$'): False,   # was l. 37345; 'Rusio' till DO10 (2) (Garak, 2026-12-19): «RI» / «ISUJO» / «195», the running head (… RUMANUJO — RUSUJO 195), over Romania's last members (Ornstein in Galatz, as 1906 prints him; Ripiceni); Russia's heading is «RMIKSMIN Li» below (SWITCH_AT)
    (1905, 275, '^\\s*!\\ SVEDUJO\\ 4\\s*$'): 'Svedio',   # was l. 47542
    (1905, 285, '^\\s*SVI\\s*$'): 'Svislando',   # was l. 48810
    (1905, 286, '^\\s*TRAN:\\s*$'): 'Sud-Afriko',   # was l. 49119
    (1905, 286, '^\\s*SVAALO\\s*$'): 'Sud-Afriko',   # was l. 49133
    (1906, 95, '^\\s*AUSTRIO\\-HUNGARUJO\\ 51\\ 1\\s*$'): 'Aŭstrio',   # was l. 10922
    (1906, 108, '^\\s*—\\ DULLUUJU\\s*$'): 'Belgio',   # was l. 13411
    (1906, 121, '^\\s*T\\ da\\ Vo»\\ BULGARUJO,\\ nu\\s*$'): False,   # was l. 15515
    (1906, 130, '^\\s*LI\\ DANUJO\\ I\\s*$'): 'Danio',   # was l. 17143
    (1906, 132, '^\\s*YSULOJ\\ \\(AZIO\\)\\s*$'): 'Filipinoj',   # was l. 17426
    (1906, 132, '^\\s*\\|\\ FINLANUUJU\\ H\\s*$'): 'Finnlando',   # was l. 17435
    (1906, 175, '^\\s*ANCUJO\\s*$'): 'Francio',   # was l. 26056
    (1906, 234, '^\\s*\\|\\ GFKMANUJU\\ 1\\s*$'): 'Germanio',   # was l. 37426
    (1906, 264, '^\\s*CIAN\\s*$'): False,   # was l. 42969; 'Vjetnamio' till DO10 (1) (Garak, 2026-12-19): a band's fragment between Athens's members, Skandalis and Vlavianos (r. Zinonos; Athenes in 1905), never Vietnam's heading, which is «HINUU-HINUJU» below (SWITCH_AT)
    (1906, 264, '^\\s*MI\\ MLTA\\ TILJ\\ LIO\\)\\s*$'): 'Hindio',   # was l. 43046
    (1906, 266, '^\\s*HISPANUTIO\\s*$'): 'Hispanio',   # was l. 43350
    (1906, 286, '^\\s*ER\\ PP\\ RENTE\\ VENTE\\ TIO\\ IIEIETRTFEDTETITOTINTTO\\ =\\s*$'): 'Japanio',   # was l. 47041
    (1906, 291, '^\\s*\\(COLOMBIA\\)\\s*$'): 'Kolombio',   # was l. 47931
    (1906, 291, '^\\s*ANDA\\ DUKLANDO\\)\\s*$'): 'Luksemburgio',   # was l. 47936
    (1906, 291, '^\\s*MA\\ D\\ A\\ À\\ S\\ KA\\ RU\\ \\|\\s*$'): 'Madagaskaro',   # was l. 47944
    (1906, 291, '^\\s*MALAK\\ \\#0\\s*$'): 'Malajzio',   # was l. 47951
    (1906, 292, '^\\s*a\\ MARNKIIN\\ /MAaRAC,;:\\ i\\s*$'): 'Maroko',   # was l. 48137
    (1906, 292, '^\\s*MEKSIKUJO\\ i\\ \\|\\s*$'): 'Meksiko',   # was l. 48148
    (1906, 296, '^\\s*EGE\\ PERDO\\s*$'): 'Peruo',   # was l. 48671
    (1906, 297, '^\\s*FUNIU\\s*$'): 'Portugalio',   # was l. 48899
    (1906, 369, '^\\s*SVE\\s*$'): 'Svedio',   # was l. 61555
    (1906, 371, '^\\s*QWIGITTN\\ \\|\\s*$'): 'Svislando',   # was l. 61976
    (1906, 375, '^\\s*JCEANIO\\)\\s*$'): '',   # was l. 62677
    (1906, 376, '^\\s*j\\ TINTIZIN\\s*$'): 'Tunizio',   # was l. 62738
    (1906, 376, '^\\s*UNU1ULLAJ\\ DIALUJ\\ AMEHKIHKAJ\\ 1\\s*$'): 'Usono',   # was l. 62852
    (1907, 69, '^\\s*L\\ ARGENTINA\\s*$'): 'Argentino',   # was l. 12180
    (1907, 72, '^\\s*\\|\\ MEKSIKUJ\\s*$'): 'Meksiko',   # was l. 12569
    (1907, 72, '^\\s*UNUIGIT,\\s*$'): 'Usono',   # was l. 12582
    (1907, 78, '^\\s*BELGUJU\\s*$'): 'Belgio',   # was l. 13508
    (1907, 80, '^\\s*DAN\\s*$'): 'Danio',   # was l. 13814
    (1907, 80, '^\\s*\\|\\ KIMNMNANUUJU\\s*$'): 'Francio',   # was l. 13861
    (1907, 84, '^\\s*ERAN\\s*$'): False,   # was l. 14429
    (1907, 98, '^\\s*ANITTA\\s*$'): 'Germanio',   # was l. 16942
    (1907, 99, '^\\s*BRITUJO\\.\\ 97\\s*$'): False,   # was l. 17072
    (1907, 100, '^\\s*INUJO\\s*$'): 'Hispanio',   # was l. 17239
    (1907, 101, '^\\s*HOLANDUJO\\ 99\\ \\|\\s*$'): False,   # was l. 17321
    (1907, 101, '^\\s*\\(DUJO\\s*$'): 'Nederlando',   # was l. 17459
    (1907, 103, '^\\s*e\\ RUM/\\s*$'): 'Rumanio',   # was l. 17571
    (1907, 103, '^\\s*ANUJO\\s*$'): 'Rumanio',   # was l. 17603
    (1907, 104, '^\\s*\\|\\ SVENTIN\\ :\\s*$'): 'Svedio',   # was l. 17828
    (1907, 106, '^\\s*\\|\\ TNRKIOIO\\s*$'): 'Turkio',   # was l. 18160
    (1907, 107, '^\\s*\\|\\ NOVA\\ Z\\s*$'): 'Nov-Zelando',   # was l. 18221
    (1907, 107, '^\\s*ELANDO\\s*$'): 'Nov-Zelando',   # was l. 18245
    # DO10 (1) (Garak, 2026-12-19): lines read as entries that are no member's: a running head, a cross-reference, a
    # continent's bracket in the middle of Brazil (its towns from Campinas on, 1906 PDF 119-120, under no country)
    (1904, 163, '^\\W*IALAKA.S\\s+—\\s+MALTA\\s+143\\W*$'): False,
    (1907, 77, 'YiWidu\\s+Rusujon\\s+en\\s+E'): False,
    (1906, 119, '^\\W*\\(SUD-AMERIKO\\)\\W*$'): False,
}
COUNTRY_AT_AT = {
    (1904, 85, '^\\s*Konakry\\.\\s*$'): 'Gvineo',   # was l. 11840
    (1904, 85, '^\\s*Marienhamm\\.\\s*$'): 'Finnlando',   # was l. 11843
    (1904, 163, '^\\s*\\#\\ Toronto\\ \\(Ontario\\)\\.\\s*$'): 'Kanado',   # was l. 26719
    (1904, 166, '^\\s*ERUO\\s*$'): 'Peruo',   # was l. 27209
    (1905, 103, '^\\s*Laishia\\.\\s*$'): 'Finnlando',   # was l. 14834
    (1905, 103, '^\\s*Konakry\\.\\s*$'): 'Gvineo',   # was l. 14862
    (1905, 103, '^\\s*Agde\\ \\(Hérault\\)\\.\\s*$'): 'Francio',   # was l. 14902
    (1905, 103, '^\\s*Reinius\\ \\(Fi\\?\\ Edith\\),\\ telegrafistino\\.\\s*$'): 'Finnlando',   # was l. 14926
    (1905, 103, '^\\s*Karoussa\\.\\s*$'): 'Gvineo',   # was l. 14982
    (1905, 103, '^\\s*CUJO\\s*$'): 'Francio',   # was l. 14985
    (1905, 288, '^\\s*Benzonia\\ \\(Mich\\.\\)\\.\\s*$'): 'Usono',   # was l. 49209
    (1906, 121, '^\\s*Boĵuriŝte\\ \\(Sofigsko\\)\\.\\s*$'): 'Bulgario',   # was l. 15580
    (1906, 282, '^\\s*Rhenen\\ \\(Utrecht\\)\\.\\s*$'): 'Nederlando',   # was l. 46420
    (1906, 286, '^\\s*Torino\\.\\s*$'): 'Italio',   # was l. 47044
    (1906, 286, '^\\s*Awaji\\.\\ :\\s*$'): 'Japanio',   # was l. 47059
    (1906, 286, '^\\s*Assa\\.\\s*$'): 'Kanado',   # was l. 47092
    (1906, 286, '^\\s*Vercelli\\.\\s*$'): 'Italio',   # was l. 47117
    (1906, 286, '^\\s*Osaka\\.\\s*$'): 'Japanio',   # was l. 47130
    (1906, 286, '^\\s*Beebe\\-Plain\\ \\(Quebec\\)\\.\\s*$'): 'Kanado',   # was l. 47164
    (1906, 291, '^\\s*Trappe\\ \\(la\\.\\s*$'): 'Kanado',   # was l. 47910
    (1906, 359, '^\\s*Zamostje\\ \\(Lublin\\ gub\\.\\)\\.\\s*$'): 'Rusio',   # was l. 59908
    (1906, 359, '^\\s*SENEGALO\\ VA\\s*$'): 'Senegalo',   # was l. 60014
    (1906, 360, '^\\s*Tombouctou\\.\\s*$'): 'Franca Sudano',   # was l. 60043
    (1906, 360, '^\\s*Aborrtrask\\.\\s*$'): 'Svedio',   # was l. 60050
    (1907, 69, '^\\s*Philippeville\\ \\(Constantine\\)\\.\\s*$'): 'Alĝerio',   # was l. 12134
    (1907, 69, '^\\s*\\|\\ Funcnal\\.\\s*$'): 'Portugalio',   # was l. 12148
    (1907, 69, '^\\s*TRANSV\\s*$'): 'Sud-Afriko',   # was l. 12157
    (1907, 69, '^\\s*Kayes\\ \\(Sénégal\\)\\.\\s*$'): 'Senegalo',   # was l. 12163
}


# THE BLOCKS STILL HELD FOR NO TOWN after the re-keying (DO10 (4), Miles, 2026-12-19; the editor):
# each block of run 2026-12-18tk's «held: sen urbo» looked at on its page (scratch do10_blocks_ctx.py, do10_heads.py): a
# heading the parse did not take (its junk, an unclosed or wrapped bracket, a line too short for the first-town rule), or a
# town carried over a running head's fragment («INGUJO . 89», «ĈILIO (CHILI) 85», «GRANDA 1»); the town by the page's
# own heading, or by the streets of the town before (Le Havre's rue de Séry and rue Jules-Lecesne; Aberdeen's Union Street
# and Holburn Street; Manchester's Chorlton-on-Medlock, Openshaw, Crumpsall; Budapest's Attila-körút; Varna's continued
# alphabet; Lima's Bodegones). A sixth item: the heading run into the first entry, cut off up to the end of that pattern
for _k, _v in {
        (1904, 59): [(r"Bechyni\s+u\s+Tabora", "Aŭstrio", "Bechyně", "Bohemujo", True)],
        (1904, 109): [(r"^\W*Sauvage,\s*41,\s*r\.\s*de\s*Sery", None, "Le Havre", "", False)],
        (1904, 189): [(r"Malo\s+Ar[ĥh]angelsk\s*\(gub\.\s*Orel", "Rusio", "Malo-Arĥangelsk", "Orel gub.", True),
                      (r"SOSDOVSKOJE\s+SEIO", None, "Malo-Sosnovskoje", "Perm gub.", True),
                      (r"Lovi[ĉc]\s+Lovitch", None, "Łowicz", "Varsovia gub.", True),   # wrapped: «Loviĉ Lovitch| (gub.» … «Warszava).»
                      (r"^\W*\d?\s*Lublin\s*\[Lubelsk", None, "Lublin", "Lublin gub.", True)],
        (1904, 207): [(r"Rahni-Lesov", "Rusio", "Rahni-Lesovyje", "Podolsk gub.", False, r"\(Podolskaia\s+ab\.\)\s*")],
        (1905, 92): [(r"Batataes\s*\(S", "Brazilo", "Batataes", "São Paulo", True)],
        (1905, 93): [(r"^\W*Ajtos\.\W*$", "Bulgario", "Ajtos", "", True)],
        (1905, 102): [(r"^\W*(?:kiu\s+)?Abo\.\W*$", "Finnlando", "Abo", "", True)],
        (1905, 184): [(r"^\W*Grand\s*\(Fi", "Britio", "Aberdeen", "", False)],
        (1905, 185): [(r"^\W*l?\s*Smith\s+John,\s*241", "Britio", "Aberdeen", "", False)],
        (1905, 219): [(r"^\W*Bazurko", "Peruo", "Lima", "", False)],
        (1906, 95): [(r"^\W*Ber[ée]nyi\s+Bela", None, "Budapest", "", False)],
        (1906, 129): [(r"^\W*Kova[ĉc]ef\s+M\.\s*S", "Bulgario", "Varna", "", False)],
        (1906, 132): [(r"^\W*Abo\.\W*$", "Finnlando", "Abo", "", True)],
        (1906, 159): [(r"Chalon-sur-Sa[ôo]ne\s*\(Sa", None, "Chalon-sur-Saône", "Saône-et-Loire", True),
                      (r"^\W*Loire\)\.\W*$", None, "Chalon-sur-Saône", "Saône-et-Loire", True)],   # the bracket's wrapped end
        (1906, 257): [(r"Thomason\s+T\.\s*B", "Britio", "Manchester", "", False)],
        (1906, 292): [(r"\[Acultcingo\]", "Meksiko", "Acultzingo", "Verakruco", True),
                      (r"^\W*Altotonga,\s*Jalacingo", None, "Altotonga", "Verakruco", True)],
        (1906, 298): [(r"Abakanski\s+Zavod", "Rusio", "Abakanskij Zavod", "Jenisejsk gub.", True),
                      (r"Abatskoje\s+Selo", None, "Abatskoje", "Tobolsk gub.", True)]}.items():
    SWITCH_AT.setdefault(_k, []).extend(_v)
# THE 54 STILL HELD FOR NO TOWN IN RUN 2026-12-19tl (DO10 (1), Garak, 2026-12-19; handed over by Miles 15:06): each looked at on its
# page and against the same member in the other volumes (scratch do10_held_ctx.py). A heading the parse did not take («‘Anderlecht,
# près Bruxelles.», «East Maitland (N. S. W.).», «Melbourne Victoria).», «Campinas Sao Paolo).», «Gunĉjulin st. (Kitajskoj …»), or
# lost, its town from the other volumes (Rasponi and Rocchi at Riolunato, 1904; Vendorf and Veremecko at Minsk, 1904 and 1906,
# before Minusinsk; Yamada at Okayama, 1905) or the entry's own address (Emeric, Kuala Lipis); and 1906 PDF 264, where «CIAN»
# had put Greece's last members, Guadeloupe, French Guiana and British India's first towns under Vietnam
for _k, _v in {
        (1904, 67): [(r"Anderlecht,\s*pr[eè]s\s+Bruxelles", None, "Anderlecht", "", True)],
        (1904, 75): [(r"^\W*LUXEMBOURG\s*\(GRANDA\s+DUKLANDO\)", "Luksemburgio", "Luxembourg", "", True)],
        (1904, 163): [(r"Emeric\s+J\.,\s*Kuala\s+Lepis", None, "Kuala Lipis", "Pahang", False)],
        (1905, 74): [(r"^\W*East\s+Maitland\s*\(N\.\s*S\.\s*W\.\)", None, "East Maitland", "N. S. W.", True)],
        (1905, 209): [(r"Rasponi\s+Pellegrino", None, "Riolunato", "", False)],
        (1905, 243): [(r"Vendorf\s+Oskar", None, "Minsk", "", False)],
        (1906, 119): [(r"^\W*Campinas\s+Sao\s+Paolo\)", "Brazilo", "Campinas", "São Paulo", True)],
        # (Brazil's country kept to its end, two more headings: «Sao Paolo.», a heading only while no country stood, and
        # Bulgaria's, «DUMUZTLIVLUYU», whose first towns, Ajtos to Berkovitca, had no country before)
        (1906, 121): [(r"^\W*Sao\s+Paolo\.\W*$", None, "São Paulo", "", True),
                      (r"^\W*DUMUZTLIVLUYU", "Bulgario", "", "", True)],
        (1906, 264): [(r"^\W*E\s+UUAUYLLUU", "Gvadelupo", "", "", True),
                      (r"^\W*Saintes\s*\(Terre\s+de\s+Haut\)", None, "Saintes", "Terre de Haut", True),
                      (r"^\W*GUYANE\s+FRAN", "Franca Gvajano", "", "", True),
                      (r"^\W*Placer\s+de\s+VElys", None, "Placer de l'Élysée", "Mana", True),
                      (r"HINUU-HINUJU", "Vjetnamio", "", "", True),
                      (r"^\W*Giadinh\s+pr[eè]s\s+Saigon", None, "Giadinh", "", True),
                      (r"UTNNIITOA", "Hindio", "", "", True), (r"^\W*ALAIN\s+MM\s+VUU", None, None, None, True),
                      (r"^\W*Alatur\s*\(South\s+Malabar\)", None, "Alatur", "South Malabar", True),
                      (r"^\W*Allahabad,", None, "Allahabad", "", True)],
        (1906, 266): [(r"^\W*Gun[ĉc]julin\s+st\.", None, "Gunĉjulin", "Kitajskaja Vostoĉnaja jel. dor.", True),
                      (r"^\W*jel\.?\s+dor\)\.\W*$", None, None, None, True)],
        (1906, 286): [(r"^\W*NUJO\W*$", "Japanio", "Okayama", "", True)],
        (1907, 107): [(r"^\W*Melbourne\s+Victoria\)", None, "Melbourne", "Victoria", True)]}.items():
    SWITCH_AT.setdefault(_k, []).extend(_v)
# OTHER BLOCKS UNDER A WRONG COUNTRY (DO10 (2), Garak, 2026-12-19, on the editor's ruling): a gazetteer test
# on this tool's entries (scratch do10_country2.py: runs of two or more towns the gazetteer does not hold in the country in force
# but in one other, and single towns of six entries or more; the noise of the period's borders, Bohemia under Austria, left),
# each block looked at on its page (do10_blockctx.py): a country's heading misread or a band of another country read in.
# Alsace-Lorraine 1904 as Germany, as 1905 and 1906 file Strasbourg and Metz
for _k, _v in {
        (1904, 58): [(r"ALSACO-TNOTART", "Germanio", "", "", True)],
        # British India: Baroda, Bombay, Calcutta, Colombo under Vietnam; two of Saigon's (Rignot, r. Nationale; Zamora,
        # Khan-Hoi: alphabetical after Paz, Khan-Hoï) read in under Colombo from the column before; «NDIA-INDES)», the
        # heading's other half, and Colombo's list again (Wackrill, Wylie, Barnes Place as Barnard's)
        (1904, 151): [(r"HINDUJO\s*\(I1", "Hindio", "", "", True),
                      (r"^\W*Rignot\s+A\.", "Vjetnamio", "Saigon", "", False),
                      (r"^\W*NDIA-INDES\)\W*$", "Hindio", "Colombo", "Ceylon", True)],
        # Austria's last Moravian and Bohemian towns read into Antwerp's list, «UJO (x)» Belgium again
        (1905, 84): [(r"^\W*Zidenice\s+u\s+Brna", "Aŭstrio", "Zidenice u Brna", "Moravio", True),
                     (r"^\W*UJO\s*\(x\)\W*$", "Belgio", "Anvers", "", True)],
        # Greece «CREUMIN», Guadeloupe and French Guiana under Britain (as 1906 PDF 264)
        (1905, 196): [(r"^\W*CREUMIN\W*$", "Grekio", "", "", True), (r"^\W*GUADELOUPE\W*$", "Gvadelupo", "", "", True),
                      (r"^\W*GUYANE\s+FI\W*$", "Franca Gvajano", "", "", True)],
        # Germany's tail after Britain's first heading: Wiesbaden's last two (Erbacher Straße, Körnerstraße), Wolfenbüttel to
        # Zulz; then «BRITUJO» and Aberdeen's list again (Union, Holburn, Bonnymuir)
        (1906, 241): [(r"^\W*Henrich\s+Karl\b", "Germanio", "Wiesbaden", "", False),
                      (r"^\W*BRITUJO\W*$", "Britio", "Aberdeen", "", True)],
        # two columns under headings set across both, cut by the column split: «KANAD|O (Canada)» … «UNUIGIT|AJ ŜTATOJ»; the
        # left column (Canada to the United States' Brooklyn) is read first, then the right, whose half-headings fell under
        # Brooklyn. Each half-heading puts its country back; Colombia's right column goes on with Barranquilla's list
        # (Bonilla, Dufeau | Fernandez … Pernett, then «Bogota.»), Cuba's with Havana's (Benejan, Depasse | Medina … Ortiz);
        # Canada (Winnipeg), Costa Rica (San Jose), Mexico (Nogales) and the United States (Brookline) open on a town
        (1907, 72): [(r"^\W*\S{0,2}\s*\(Canada\)", "Kanado", "", "", True),
                     (r"^\W*\S{0,2}\s*\(Colombia\)", "Kolombio", "Barranquilla", "", True),
                     (r"^\W*\S{0,2}\s*\(Costa-Rica\)", "Kostariko", "", "", True),
                     (r"^\W*\S{0,2}\s*\(Cuba\)", "Kubo", "Habana", "", True),
                     (r"^\W*\S{0,2}\s*\(Mexique\)", "Meksiko", "", "", True),
                     (r"^\W*AJ\s+ŜTATOJ\W*$", "Usono", "", "", True),
                     (r"^\W*San\s+Jose\.\W*$", None, "San Jose", "", True)],   # Costa Rica's one town, not taken for one
        # Cochinchina under Japan; Turkey in Asia (Aidin, Alep) under none; «HUNGARUJO», the running head over the rest of
        # Austria-Hungary's one list (Kral. Vinohrady, Praha, Plzen), read as Hungary
        (1907, 77): [(r"^\W*KO[ŜS]IN[ĤH]INUJO\s*\(Cochinchine", "Vjetnamio", "", "", True),
                     (r"^\W*i?\s*Aidin\.\W*$", "Turkio", "Aidin", "", True),
                     (r"^\W*HUNGARUJO\W*$", "Aŭstrio", "", "", True),
                     # Cochinchina's first town run into its member's line
                     (r"^\W*Cap\s+St-Jacques\.", None, "Cap St-Jacques", "", False, r"^\W*Cap\s+St-Jacques\.\s*")],
        # under Austria the gazetteer does not hold Zombor (Hungary's), so the heading after Nantes d'Avignonet's open
        # address was taken into it with Jovanovitz's entry
        (1907, 78): [(r"^\W*Zombor\s*\(Hung\.\)", None, "Zombor", "Hung.", True)],
        # Holland «HOLAT» (Amsterdam, Den Haag) inside Spain's list; Spain again at Puerto de Cabras; «(DUJO» Holland again,
        # Den Haag's list going on (Eggleton's Colombusstraat, Van der Ende's Obrechtstraat: Den Haag's streets; alphabetical
        # after Bruijn)
        (1907, 101): [(r"^\W*HOLAT\W*$", "Nederlando", "", "", True),
                      (r"^\W*Puerto\s+de\s+Cabras", "Hispanio", "Puerto de Cabras", "Canarias", True),
                      (r"^\W*ventura,\s*Canarias\)\.?\W*$", None, None, None, True),
                      (r"^\W*\(DUJO\W*$", "Nederlando", "Den Haag", "", True)]}.items():
    SWITCH_AT.setdefault(_k, []).extend(_v)
# … AND THE BLOCKS UNDER ONE WRONG TOWN (DO10 (2), Garak, 2026-12-19 19:3x): a heading lost, so a whole country's list stood
# under the town before, or a member's line or an address's end read as a town over the members after it
for _k, _v in {
        # Romania's last (Galatz: Ornstein, as 1906 prints him; Ripiceni, Deligne of Botosani) under the running head's
        # «ISUJO» (… RUMANUJO — RUSUJO 195), then «Sukerfabrikejo», Deligne's address, read as a town; «RMIKSMIN Li» Russia's
        (1905, 221): [(r"^\W*Sukerfabrikejo\W*$", None, None, None, True), (r"^\W*RMIKSMIN\b", "Rusio", "", "", True),
                      (r"^\W*Abatskoje\s+Selo", None, "Abatskoje", "Tobolsk gub.", True),   # as 1906 PDF 298
                      (r"^\W*\(gub\.\s*Tobolsk\)\.\W*$", None, None, None, True)],
        # Chile's heading garbled («ULILIU (UHILI)»): Copiapo and Santiago under Bulgaria
        (1906, 129): [(r"^\W*ULILIU\s*\(UHILI\)", "Ĉilio", "", "", True)],
        # Guinea's heading cut, «FRANCA» | «GUINEO» (the running head «FRANCA GUINEO — FRANCUJO 89»), Konakry's list
        # interleaved with Finland's last towns (Wasa, Wiborg, Willähti) from the column before, all under France (as 1905
        # PDF 103); «Delage.», «Thibaut.», «Toutain.» Konakry's members read as towns (below); «FRANCGUJU» France's heading
        (1906, 133): [(r"^\W*FRANCA\W*$", "Gvineo", "", "", True), (r"^\W*Wasa\.\W*$", "Finnlando", "Wasa", "", True),
                      (r"^\W*GUINEO\W*$", "Gvineo", "Konakry", "", True), (r"^\W*FRANCGUJU\b", "Francio", "", "", True)],
        # the Canaries' Santa Cruz de Tenerife after Iceland's heading, which the column order put above it; Iceland's list
        # opens at «Bôggvisladir pr. Akuveyri» (near Akureyri)
        (1906, 283): [(r"^\W*Santa\s+Cruz\s+de\s+Tenerife\.", "Hispanio", "Santa Cruz de Tenerife", "Canarias", True),
                      (r"^\W*B\Sggvisladir\s+pr\.\s+Akuveyri", "Islando", "Bôggvisladir pr. Akuveyri", "", True)],
        # Lisbon's list going on (rua dos Remedios, da Junqueira, da Madalena) after «'UALUJU», under Samana, the Dominican
        # Republic's one town, read in from the column before (its heading cut, «REPUBLICA» | «DOMINICANA»: the country is
        # not in the gazetteer, so Maldonado is left under Portugal for a ruling); the Azores' «Sao Jorge (Isla de)», a town
        # not taken, so the 27 members after it, Romania's among them, stood under «Pinto (D Jose Joaquin)», Rezende's member
        (1906, 297): [(r"^\W*REPUBLICA\W*$", "Dominika Respubliko", "", "", True),   # Samana's Maldonado (below)
                      (r"^\W*'?UALUJU\W*$", "Portugalio", "Lisboa", "", True),
                      (r"^\W*Sao\s+Jorge\s+\(Isla\s+de\)", None, "Sao Jorge", "Acores", True)],
        # Romania's heading under Portugal; Turnu Magurele read as a member
        (1906, 298): [(r"^\W*\S{0,2}\s*RUMANUJO\W*$", "Rumanio", "", "", True),
                      (r"^\W*Turni\s+Magurele\.\W*$", None, "Turnu Magurele", "", True)],
        # «URUGVAJO —», the running head's first half (… VENEZUELA'O 349), over the United States' last towns; «NRIGVATN»
        # Uruguay's own heading, then Montevideo; Margarita Island, Venezuela's, read before Venezuela's heading
        (1906, 379): [(r"^\W*URUGVAJO\s*—\W*$", None, None, None, True),
                      (r"^\W*Vermillion\s+\(S\.\s*Dakota\)", None, "Vermillion", "S. Dakota", True),
                      (r"^\W*NRIGVATN\b", "Urugvajo", "Montevideo", "", True),
                      (r"^\W*Vas\s+uv\W*$", None, None, None, True),
                      (r"^\W*Margarita\s+Isla\.\W*$", "Venezuelo", "Margarita Isla", "", True)],
        # two columns under headings cut by the column split, as PDF 72: Chile's «ĈI|» (Santiago: Biault, De Robert), then
        # Brazil's right column («NATTANT»: Rio de Janeiro's going on, Umbuzeiro, Vieira, after Souza Barros) and its towns
        # not taken (Rio Grande de Sul, San Luiz de Maranhão, Santa Thereza, Santos, São Paulo); Chile's «LIO» (Santiago:
        # Orellana, Sepulveda), Guadeloupe («1TATDT», Basse Terre, Moule, St-Barthelemy) and Guatemala («UUATEMALA»,
        # Antigua), all under Santiago and Brazil's last towns
        (1907, 71): [(r"^\W*ĈI\W*$", "Ĉilio", "", "", True), (r"^\W*NATTANT\W*$", "Brazilo", "Rio de Janeiro", "", True),
                     (r"^\W*Rio\s+Grande\s+de\s+Sul\.\W*$", None, "Rio Grande de Sul", "", True),
                     (r"^\W*San\s+Luiz\s+de\s+Maranh\S+\.\W*$", None, "San Luiz de Maranhão", "", True),
                     (r"^\W*Santa\s+Thereza\.\W*$", None, "Santa Thereza", "", True),
                     (r"^\W*Santos\s+\(S\.\s*Paulo\)\.\W*$", None, "Santos", "S. Paulo", True),
                     (r"^\W*S\S+o\s+Paulo\.\W*$", None, "São Paulo", "", True),
                     (r"^\W*LIO\W*$", "Ĉilio", "Santiago", "", True),
                     (r"^\W*1TATDT\W*$", "Gvadelupo", "", "", True), (r"^\W*\$?\s*UUAULLUUTLO\W*$", None, None, None, True),
                     (r"^\W*Basse\s+Terre\.\W*$", None, "Basse Terre", "", True),
                     (r"^\W*UUATEMALA\W*$", "Gvatemalo", "", "", True)],
        # «A Paris,» read as a member's line: Paris's whole list (Alexandre … Mohr, about 160) under Parc-Saint-Maur; «Burq.»,
        # the end of Mohr Maurice's «5, r.» (rue Burq), read as a town over the rest
        (1907, 91): [(r"^\W*(?:\S{1,2}\s+)?Paris,\W*$", None, "Paris", "", True)],
        (1907, 92): [(r"^\W*Burq\.\W*$", None, None, None, True)],
        # «Magenta.», an address's end read as a town, «…, 92, ru» / «Magenta.» (Villeurbanne's 31 after it) and «…,
        # étrangères,» / «Magenta.» (Paris's 7): read as nothing (as a member's line it took in the next member's); in 1906
        # «Villeurbanne, pres Lyon (Rhone).» read as a member, so its list stood under Villers-Cotterets, and «de la
        # Renaissance.» (Charton's address) and «Dalbert.» (a member) read as towns
        (1906, 232): [(r"^\W*Magenta\.\W*$", None, None, None, True),
                      (r"^\W*Villeurbanne,\s+pres\s+Lyon", None, "Villeurbanne", "Rhône", True),
                      (r"^\W*(?:de\s+)?(?:la\s+)?Renaissance\.\W*$", None, None, None, True)],
        (1907, 93): [(r"^\W*Magenta\.\W*$", None, None, None, True)],
        # THE DOMINICAN REPUBLIC AND DOMINICA (Miles 20:2x, forwarded by the editor, PIV's name;
        # British Dominica «Dominiko», a country of its own, as Malto and Porto-Riko). Dr B. Maldonado of Samana: the 1905
        # numbered list «10819. SAMANA, Republica Dominicana» (1905 PDF 54), the indexes «Maldonado B. Samanä (Rep.»
        # (1905 PDF 379), «Maldonado (Dre) Samara (Dom» (1906 PDF 490). Under Portugal on 1905 PDF 220 and 1906 PDF 297
        # (the heading cut, «REPUBLICA» | «DOMINICANA»), under Denmark on 1906 PDF 131 with Dominica's Brooks and Penn
        # (agriculture school), the right column then Denmark's again after the running head «…RESPUBLIKO — EGIPTUJO 87»
        # (Nykøbing, Odense …); on 1905 PDF 220 Lisbon's list goes on after him (Bonito, Almada; rua dos Remedios)
        (1905, 220): [(r"^\W*REPUBLICA\W*$", "Dominika Respubliko", "", "", True),
                      (r"^\W*Bonito\s+Jos", "Portugalio", "Lisboa", "", False)],
        (1906, 131): [(r"^\W*DOMINICA\s*\(W\W*$", "Dominiko", "", "", True),
                      (r"^\W*DOMINICANA\s+RESPUB", "Dominika Respubliko", "", "", True),
                      (r"^\W*XESPUBLICO\s*—\s*EGIPTOJO", "Danio", "", "", True)]}.items():
    SWITCH_AT.setdefault(_k, []).extend(_v)
# a member's line read as a town: «Landes.» among Algiers's L-names (r. de Mogador, 85 members after it); «“Bouillon.»,
# a second Bouillon after the first's entry (Saint-Servan's 24); «Pinto (D Jose Joaquin).», Rezende's member; Konakry's
# «Delage.», «Thibaut.», «Toutain.»
for _k, _v in {(1905, 70): [r"^\W*Landes\.\W*$"], (1906, 220): [r"^\W*Bouillon\.\W*$"],
               (1906, 133): [r"^\W*Delage\.\W*$", r"^\W*Thibaut\.", r"^\W*Toutain\."], (1906, 232): [r"^\W*Dalbert\.\W*$"],
               (1906, 297): [r"^\W*Pinto\s+\(D\s+Jose\s+Joaquin\)"]}.items():
    NOT_TOWN_AT.setdefault(_k, []).extend(_v)
# AN ADDRESS'S LAST LINE AFTER A BLANK LINE, READ AS A TOWN (DO10 (3), Garak, 2026-12-19 22:2x; the editor chose corrections by
# row, made one page at a time): the entry before left on a house number and comma, a hyphen or a street's word, the blank line after it, then the
# street's name alone, which the town test takes («…, 104,» / «Courcelles.», bd de Courcelles: 283 of Paris's 1904 members
# under it). A general rule (the members after going on with the alphabet of those before) sorts most but misses Courcelles,
# the OCR's order there being Delineau before Delcamp, and «a number and comma also end German entries before a real
# heading» (the runbook): so a row each, read on the page (scratchpad m3b.py, ctx3.py). The line read as nothing, the town
# in force kept. And Frankfurt's heading «Frankfurt a Mein.», which the gazetteer does not know, read as a member: its list
# stood under Flensborg in 1905 and 1906, and in 1906 from Fulda on under «Oberrad.» (Fries's Wasserhofstrasse, 23, Oberrad)
for _k, _v in {
        (1904, 124): [(r"^\W*Courcelles\.\W*$", None, None, None, True)],                 # «…, 104,» / bd de Courcelles (Paris)
        (1906, 205): [(r"^\W*Germain\.\W*$", None, None, None, True)],                    # «…, 157, bd St-» / «Germain.» (Paris)
        (1904, 166): [(r"^\W*Escuela\.\W*$", None, None, None, True)],                    # «Malambito, 156,» / «Escuela.» (Lima)
        (1905, 219): [(r"^\W*Escuela\.\W*$", None, None, None, True)],
        (1906, 268): [(r"^\W*Mayor\s+\(Gracia\)\.\W*$", None, None, None, True)],         # «…, 81,» / calle Mayor (Gracia), Barcelona
        (1905, 177): [(r"^\W*(?:de\s+)?Vergennes\.\W*$", None, None, None, True)],             # «…, 12, =» / «de Vergennes.» (Versailles)
        (1905, 216): [(r"^\W*Miguel\.\W*\w?\W*$", None, None, None, True)],               # «…, 1° San 4» / «Miguel.» (Orizaba)
        (1905, 129): [(r"^\W*Berlier\.\W*$", None, None, None, True)],                    # «…, 38, r. .» / «Berlier.» (Dijon)
        (1906, 186): [(r"^\W*Levant\.\W*$", None, None, None, True)],                     # «…, 28, rue du» / «Levant.» (rue du Levant)
        (1905, 180): [(r"^\W*Frankfurt\s+a\s+Mein\.\W*$", None, "Frankfurt am Main", "", True)],
        (1906, 236): [(r"^\W*Frankfurt\s+a\s+Mein\.\W*$", None, "Frankfurt am Main", "", True),
                      (r"^\W*Oberrad\.\W*$", None, None, None, True)]}.items():
    SWITCH_AT.setdefault(_k, []).extend(_v)

def line_rows(y, pages):
    """BYLINE_AT and COUNTRY_AT_AT resolved on this text: ({(y, n): value}, {(y, n): value})"""
    res = []
    for table in (BYLINE_AT, COUNTRY_AT_AT):
        got = {}
        for (yy, p, pat), v in table.items():
            if yy != y: continue
            hit = [n for n, t in pages.get(p, []) if re.search(pat, t)]
            if len(hit) == 1: got[(y, hit[0])] = v
            else: print(f"  a line row not applied: {y} PDF {p} {pat!r}: {len(hit)} lines", file=sys.stderr)
        res.append(got)
    return res

def entries(item, a, b):
    """[{pdf, line, country, town, region, text}] of the members' run, wrapped lines joined; and the headings read."""
    pages = DX.page_lines(item)
    y = int(re.search(r"_(\d{4})0005$", item).group(1))
    BYLINE, COUNTRY_AT = line_rows(y, pages)   # re-keyed by the line's text (DO10, 2026-12-19)
    out, heads, country, town, region, cur, gap, town_at, doubt, pend = [], [], "", "", "", None, True, 0, False, None
    after_country = False   # the line before was a country's heading (DO10, 2026-12-18: below, at the town)
    for p in range(a, b + 1):
        for ix, (n, l) in enumerate([(n0, x) for n0, l0 in join_regions(pages.get(p, [])) for x in split_runon(l0)]):
            s = l.strip()
            if not s: gap = True; continue
            ac, after_country = after_country, False
            t = DX.lead(s)
            # the margin's letters and figure before an entry («Vi 4 Zawadski M., Kanonia ul., 28.», 1904 PDF 222), left
            # off where what follows has the entry's shape (2026-11-15)
            # (or a mark or letter alone: «î Bollé A., …», «J Johnston J., …»)
            mj = re.match(r"^(?:(?:[^\s\w]{0,2}[A-Za-z]{1,2}[^\s\w]{0,2}\s+)?[\d|'\"“”„*]{1,2}|[^\s\d]|[a-zà-ž])\s+", t)
            if mj and not ENTRY.match(t) and ENTRY.match(t[mj.end():]): t = t[mj.end():]
            # THE GUTTER'S CAPITALS BEFORE AN ENTRY, though the line with them has an entry's shape («JIE Leroy J., en la
            # liceo.» read as JIE with a second surname; «‚IE Legoffre T., …», «“IF Petrov S. V.», «Pr Spektor (F!"» B, A.).»,
            # «D . Tatkin S. B.», «2l Ignatov Vasilij, …», «ı Tregubov Ivan.»: the mended re-cut of 1904, PDF 109, 169, 208,
            # 215; run 2026-11-15ug lost 44 lines of run ue so; Ezri 2026-11-15 22:1x, the editor): left off
            # where a name follows with its initials, forename, bracket or comma (the particles «Le», «De» … never junk)
            else:
                mk = MJCAP.match(t)
                if mk and NAMEAFTER.match(t[mk.end():]): t = t[mk.end():]
            was_gap, gap = gap, False
            # a running head at the page's top naming countries, none of them the one in force, puts its first in force:
            # the bold heading was past reading, its members kept the country before (1906 «BULGARUJO 81» over Bulgaria's
            # members filed under Brazil, «SERBUJO — SIRIO 315» over Sweden's under Serbia; the country survey of 2026-11-01)
            # (not at once: a head names the countries that begin on its page, so the page may open with the last towns
            # of the country before, «HUNGARUJO 135» over Rotterdam; the head's country waits for the first town on the
            # page the gazetteer holds in it and not in the country in force; the town in force is kept either way.
            # Measured against the extraction before, 2026-11-01: 640 entries put right, 3 wrong; a town unknown to
            # both, «Valgañon», no longer switches)
            if pend and pend[1] != p: pend = None
            if (y, n) in COUNTRY_AT: country, pend = COUNTRY_AT[(y, n)], None
            ta = TOWN_AT.get((y, p))
            if ta and town == ta[1] and town_at == len(out) and TOWN_AT_REG.match(t): continue   # the bracket's line
            if ta and re.search(ta[0], t):
                town, region = ta[1], ta[2]
                cur, town_at, doubt = None, len(out), False
                RAW[(y, n)] = t
                heads.append((p, n, "town", f"{town} ({region}) ← «{t}» (TOWN_AT)")); continue
            tm = next((x for x in TOWN_AT_MORE.get((y, p), ()) if re.search(x[0], t)), None)
            if tm:
                town, region = tm[1], tm[2]
                cur, town_at, doubt = None, len(out), False
                RAW[(y, n)] = t
                heads.append((p, n, "town", f"{town} ({region}) ← «{t}» (TOWN_AT_MORE)")); continue
            sw = next((x for x in SWITCH_AT.get((y, p), ()) if re.search(x[0], t)), None)
            if sw:   # a band's first line (SWITCH_AT): the entry before it ends here
                if sw[1] is not None: country, pend = sw[1], None
                if sw[2] is not None: town, region, town_at, doubt = sw[2], sw[3], len(out), False
                cur = None
                heads.append((p, n, "town" if sw[2] else "country", f"{country} / {town or '—'} ← «{t}» (SWITCH_AT{', a heading' if sw[4] else ''})"))
                if sw[4]: RAW[(y, n)] = t; continue
                if len(sw) > 5 and re.search(sw[5], t): t = t[re.search(sw[5], t).end():]   # the heading run into the entry, cut off
            if ix <= 4 and (y, n) not in BYLINE:
                rc = running_countries(t)
                if rc:
                    if country not in rc and not any(country in WITHIN.get(x, ()) for x in rc):
                        pend = (rc[0], p)
                        heads.append((p, n, "country", f"{rc[0]} ← «{t}» (the running head)"))
                    continue
            # MALTA'S ADDRESSES WRAPPED (DO10 (1), Garak, 2026-12-19): Malta prints no town headings, so a short line that
            # completes the open entry's address with its town is that entry's («Couv. St. Francesco, '» / «Rabato.», «Min.» /
            # «Oss., Rabato.», «Flo» / «riana.»), never a heading: in 1904 «Rabato.» after Cauchi's entry took the 23 members
            # after it, from Birkirkara, Vittoriosa, Hamrum, Valetta
            if country == "Malto" and cur is not None and len(t.split()) <= 3 and not malta_find(cur["text"]) \
                    and malta_find(cur["text"] + " " + t):
                cur["text"] = cur["text"] + " " + t; continue
            if (RUNHEAD.search(t) or OJ.junk(t)) and (y, n) not in BYLINE: continue   # (a heading named in BYLINE is read though it looks like junk: «MA D A À S KA RU |», 1906 PDF 291)
            c = re.sub(r"[^A-ZÀ-ŽĈĜĤĴŜŬ -]", "", t).strip()
            # a country's heading has a country's word (run n: the margin's «Cr Rts As Ets» taken for one), or is a line in
            # capitals that names a country (see country_of); the margin's junk and the page's number after it left off
            # («\ BRITUJO. 241 À», the running head, 1906 PDF 255)
            tc = HEADJUNK.sub(".", MARGIN.sub("", t))
            if (y, n) in BYLINE or tc.upper() == tc and len(c.replace(" ", "")) >= 3 and not re.search(r"\d", tc):
                cw = COUNTRYW.search(c) and len(c.replace(" ", "")) >= 4
                new = BYLINE[(y, n)] if (y, n) in BYLINE else country_of(c, country)
                # a line in capitals naming no country is the margin's or the running head's, never a town (the sample of
                # run p: «VIN», «BRITUJO» taken for towns)
                # … but one with a country's word ends the town in force, the country named or not («(ANARIAJ INSULOJ)»,
                # 1906 PDF 282: Rodriguez of the Canaries kept Zwijndrecht's town; the accuracy check of 2026-11-01)
                # (a strong word only: «IO» and the like in the margin's junk ended Lyon's town on 1904 PDF 113)
                if new is None and re.search(r"(?:UJO|LANDO|INSULOJ)\b", c): town, region, town_at, doubt, after_country = "", "", len(out), False, True
                if new is False or new is None: cur = None; continue
                if new is not None:
                    cur = None
                    # (a heading in brackets ends the town though it names the country in force: «(ANARIAJ INSULOJ)»
                    # under «ISLAS CANARIAS», which the re-cut column order put above the Dutch towns, 1906 PDF 282)
                    if new == country and tc.lstrip(" \\|").startswith("("): town, region, town_at, doubt = "", "", len(out), False
                    if new == country: after_country = True; continue
                    country, town, region, town_at, doubt, pend = new, "", "", len(out), False, None; heads.append((p, n, "country", f"{new or '(kontinento)'} ← «{c}»")); after_country = True; continue
            # A LINE AFTER AN ENTRY NOT ENDED is its address run on, never a heading (the first look, 1905 PDF 72: «Hinglais,
            # …, 28, route» / «de Sétif.», «Kopf, …, 6, r.» / «Caraman.» taken for towns): the entry's text without its
            # closing mark at all, or ending on a hyphen or a street's abbreviation; a final comma is often the OCR's period
            # («Sie, kapitano-kasisto 3° zouaves,» / «Serriĉre Komiso, …»), so a comma leaves it to the next line's shape
            # the margin's junk after the period left off first («…, r. des Carmes. i |», 1905 PDF 173, the sample of run
            # m: Legrand's entry took in Lamaignère's and Lavigne's)
            raw = cur["text"].rstrip(" ;|]'’\"”") if cur is not None else ""
            unmargined = MARGIN.sub("", raw)
            tail = re.sub(r"(?:\s+[^\w\s]*[a-z0-9]{0,2}[^\w\s]*)+$", "", unmargined) if cur is not None else ""
            # A HOUSE NUMBER AND ITS PERIOD END THE ENTRY (Ezri 2026-11-15; the editor): the junk-trimming
            # took «ul., 75.» off as the margin's, leaving «…, Zelazna» open, so «Zamenhof (Dre L.), Zelazna ul., 75.»
            # took in «Zawadski M., Kanonia ul., 28.» and «Zmidzinski D., Ogrodowa, 62.» (1904 PDF 222); 112 such lines
            # passed in run 2026-11-15tf
            # (the letter after the number only joined to it, «12a.»: «13,7 p.» / «St-Gérôme.», 1904 PDF 96, is «13, r.» misread, the
            # street on the next line)
            # (after a comma, or a word: «…, 7, m. 10.», «Granatos 8.», «sobst. dom 69.»; the second test of 2026-11-15)
            if cur is not None and re.search(r"(?:,|\b[\wÀ-ž]+\.?)\s*\d{1,4}[a-z]?\s*\.$", unmargined): tail = unmargined
            # the street's abbreviation read on the line as it stands, before the junk is left off (run n: «r.» left off
            # as junk, so «Larrey.», the end of an address, became a town; «…, 39, r. AJ» / «Sĉpastopol.», 1905 PDF 175)
            # (a street's abbreviation after its name ends the entry, though the junk-trimming takes it off the tail:
            # «…, 36, Beatrice av.», Woodzell)
            shut = cur is not None and bool(STREETEND.search(raw)) and not street_open(raw)
            open_ = cur is not None and not shut and (not re.search(r"[.,)!?:]$", tail) or tail.endswith("-") or street_open(raw)
                                         or street_open(unmargined) or street_open(tail) or bool(PREPEND.search(raw)))
            # (… but a line with a new entry's strong shape ends the entry before, once that has its comma: see STRONGENTRY)
            if open_ and not os.environ.get("JM_NO_SPLIT") and "," in raw and STRONGENTRY.match(t) and not tail.endswith("-") \
                    and not street_open(raw) and not PREPEND.search(raw) and not CAREOF.search(raw): open_ = False
            # a heading with the margin's letters after it too («Trélon (Nord). ki», «Trignac (Loire-Inférieure). Vi»)
            th = HEADJUNK.sub(".", MARGIN.sub("", t))
            uc = UNCLOSED.match(th)
            if uc: th = f"{uc.group('head')}{uc.group('reg')})."
            # A HEADING «Town (Region).» AFTER AN ENTRY NOT ENDED, the town the gazetteer's in the country in force, ends it
            # («Brodeur (F0 Georgina), C/o Bagot» / «Saint-Hyacinthe (P.Q. "e», 1905 PDF 213: the heading taken into her
            # address, so Beauparlant stayed at Saint-Hugues); never after a hyphen, a street's word or preposition
            if open_ and not tail.endswith("-") and not street_open(raw) and not PREPEND.search(raw):
                mo = TOWNH.match(th)
                if mo and mo.group("reg") is not None and is_town(mo.group("town").strip(" ."), mo.group("reg"), country) \
                        and (gz_known(mo.group("town").strip(" ."), country) or REGABBR.fullmatch(mo.group("reg"))):
                    open_ = False
            m = TOWNH.match(th) if not open_ and not any(re.search(x, t) for x in NOT_TOWN_AT.get((y, p), ())) else None
            # THE LINE STRAIGHT AFTER A COUNTRY'S HEADING IS ITS FIRST TOWN (DO10, 2026-12-18; Miles, the editor asked for the other
            # 46 blocks to be examined in the meantime): of the 432 members held for no town (run 23tj, Malta's left out), most stood under a first town
            # refused: the gazetteer's gaps («Buenos Aires» not in Argentina, «Santa Fe» and «Abo» too short, «Santa Cruz de
            # Tenerife» not in Spain), the margin's junk before it («7” Auckland.», «„ Bâle [Basel].», «: Alger.,»), a state read
            # as initials («Areias (S. Paulo).»). There the print always sets a town: a heading-shaped line, its junk before and
            # its comma after left off, square brackets read as round, is taken (no entry is open after a country's heading)
            mac = None
            if ac and cur is None and not any(re.search(x, t) for x in NOT_TOWN_AT.get((y, p), ())):
                th2 = re.sub(r"[,;:]+\s*$", ".", re.sub(r"^[^\wÀ-ž]{0,4}(?:\d[^\wÀ-ž]{0,3})?\s*", "", th)).replace("[", "(").replace("]", ")")
                mac = TOWNH.match(th2)
                if mac and ("," in (th2[:mac.start("reg")] if mac.group("reg") is not None else th2) or re.search(r"\d", th2)): mac = None
                if mac: m, th = mac, th2
            if country == "Malto": m = None   # no town headings in Malta (DO10 (1), above): each entry's town from its address
            cand = m.group("town").strip(" .") if m else ""
            if m and m.group("reg") is None and (STREETWORD.search(cand) or (
                    GZ.fold(cand) in {GZ.fold(s) for e in out[town_at:] for s in STREETNAME.findall(e["text"])}
                    and not gz_known(cand, country))):
                if cur is not None: cur["text"] += " " + t
                continue
            # A HEADING WITHOUT A BRACKET STRAIGHT AFTER AN ENTRY, no blank line between, is that entry's address run on:
            # headings stand after a blank line («| Pantin (Seine).», «| Paris.»), and «…, 54, r. La-Fontaine, gr» /
            # «Auteuil. x», «…, 19, r. des Fossĉ:» / «St-Jacques.» took Paris's members to «Auteuil» and «St-Jacques» (the
            # second re-check of 2026-11-01, 14 «ne» of 25 for the towns; the editor)
            # (only after an entry left on a comma, a colon or a hyphen, the word alone: entries printed without blank lines
            # between, «Saltikov S. K.» / «Tupikin E. K.», are the next entry's)
            # (… or on a street's word or a preposition with its name to come: «10-12, pl.» / «St-Martin.», «104, bd de» /
            # «Courcelles.», «clos» / «St-Martin.»: the third re-check of 2026-11-01, Paris under «Courcelles-le-Roi»)
            # (… and on a saint's word, a blank line between or not: «…, 1° San 4» / ⟨blank⟩ / «Miguel. “I», 1905 PDF 216,
            # Puebla's members put under «Miguel»; the fourth re-check of 2026-11-01)
            if (m and m.group("reg") is None and cur is not None and len(cand.split()) == 1
                    and (not was_gap and (re.search(r"[,:\-]\s*$", re.sub(r"(?:\s+[^\w\s]*[a-z]{0,2}[^\w\s]*)+$", "", MARGIN.sub("", cur["text"].rstrip(" ;|]'’\"”"))))
                         or re.search(r"\b(?:pl|bd|r|av|rue|clos|faub|quai|chemin|cours|place|de|du|des|la|le|aux?)\.?\s*(?:[A-Z]\.|\W{0,3}[a-z]{0,2}\.?)?\s*$",
                                      MARGIN.sub("", cur["text"].rstrip(" ;|]'’\"”"))))
                         # (the word whole, never «St»: «…, 56, High St.», «…, Snargate Str.» end their streets, and
                         # «Benassi Sante.» is a forename; each took the next heading in, Derby, Droylsden, Firenze)
                         or re.search(r"\b(?:San|Santa|Santo|Saint|Sainte)\b(?:\s+\W{0,3}[a-z0-9]{0,2}\.?)?\s*$",
                                      MARGIN.sub("", cur["text"].rstrip(" ;|]'’\"”"))))):
                cur["text"] += " " + t
                continue
            cand = m.group("town").strip(" .") if m else ""
            if m and "," not in (th[:m.start("reg")] if m.group("reg") is not None else th) and not re.search(r"\d", th) \
                    and (mac is not None or is_town(cand, m.group("reg"), country)):
                # the margin's dash or bar after the town left off («Alger -», 1904 PDF 57)
                # the margin's capitals before the town left off («KI Beckenham», «LD Mulhouse», «Ê Biskra»; run p's
                # sample: Howard «borne out» by the town «KI»)
                # A WORD ALONE OF WHICH THE GAZETTEER HOLDS NO TOWN, in the country in force or in any, is a doubtful town:
                # the address's last word on its own line («…, Majstvi, 18,» / «Polk.», «…, dom» / «Smidta.»), a member
                # printed by the surname only (Cloez … / «Dalbert.» / Decote …), or a real town eo.wikipedia lacks
                # (Kettering, Hudiksvall). Its members keep their lines, without the town: dropping such headings took
                # hundreds of real towns with them, their members then given the town before (2026-10-30, three rules tried)
                if pend and not gz_known(cand, country) and gz_known(cand, pend[0]):
                    country, pend = pend[0], None
                    heads.append((p, n, "country", f"{country} ← the running head, at «{cand}»"))
                doubt = m.group("reg") is None and len(cand.split()) == 1 and not gz_known(cand, country) and not town_anywhere(cand)
                town = re.sub(r"^[A-ZÀ-Ž]{1,2}\s+(?=[A-ZÀ-Ž][a-zà-ž])", "", m.group("town").strip(" .-—|"))
                region, cur, town_at = (m.group("reg") or "").strip(), None, len(out)
                RAW[(y, n)] = th
                heads.append((p, n, "town", town + (f" ({region})" if region else ""))); continue
            # an entry begins after a blank line, or where the one before has ended («Bautheac P., notairia skribisto,»
            # runs on only when it ends in a comma or hyphen), or with the surname-and-comma shape
            starts = (was_gap or cur is None or ENTRY.match(t) or not cur["text"].rstrip().endswith((",", "-"))) and not open_
            # A STREET'S LINE NEVER BEGINS AN ENTRY (DO10 (3), Garak, 2026-12-19; the editor): a line that
            # opens on a house number and comma («2, r. Arago.», «42, r. de Varennes.», «12, Eldon Place, …») or on a
            # street's abbreviation in small letters («r. de Pons.», «via Urbana, 33.») is the address of the entry before,
            # a blank line between or not, the entry before ended with its period or not (Cartier E., …, «eksjuĝisto de la
            # komerca juĝejo.» / «2, r. Arago.», 1905 PDF 69): set up as an entry of its own it was a member with no name
            # (… but never a member with the margin's number before him: «11, Baranger, 13, quai Fossé.», «4, Kyhler Nath., …»,
            # «7, “Martin Paul, …»: a name with its initials, forename, bracket, or comma and house number after the figure)
            if cur is not None and STREETLINE.match(t) and not NAMEAFTERNUM.match(t) and not os.environ.get("JM_NO_STREETLINE"): starts = False
            if cur is not None and not starts or (cur is not None and t[:1].islower()):
                cur["text"] = (cur["text"][:-1] + t) if cur["text"].endswith("-") and t[:1].islower() else cur["text"] + " " + t
                continue
            cur = {"pdf": p, "line": n, "country": country, "town": town, "region": region, "text": t, "doubt": doubt}
            out.append(cur)
    return out, heads

def join_regions(rows):
    """A page's (line, text) with a heading's region broken over two lines joined: «Laguna del Carmen (Kampeĉa» / «Gub.).»
    → one line (1906 PDF 293: each half read as an entry, the members kept the town before; the fourth re-check of 2026-11-01)."""
    out, skip = [], False
    for i, (n, l) in enumerate(rows):
        if skip: skip = False; continue
        if i + 1 < len(rows) and l.count("(") > l.count(")") \
                and re.fullmatch(r"\W{0,2}[GC]ub\.{0,3}\s*\)?\s*\.?(?:\s+\S{1,3})?\s*", rows[i + 1][1].strip()):
            out.append((n, l.rstrip() + " " + rows[i + 1][1].strip())); skip = True
        else: out.append((n, l))
    return out

def town_anywhere(t):
    """Whether the gazetteer holds a town of this printed form in any country, by the form alone (no stem: «Polk», «Skopina»
    met towns by their stems); cached. The country is not asked: where a country's heading is misread the one in force is
    wrong (1906: Thun looked for in Sweden), and a test by it would take real towns for junk."""
    k = ("*", t)
    if k not in _TOWN:
        if GZ._IX is None: GZ.resolve(t, "")
        ix, f = GZ._IX, GZ.norm(t)
        _TOWN[k] = any(ix.places[x].get("town") for x in {**ix.by.get(f, {}), **ix.by.get(GZ.loose(f), {})})
    return _TOWN[k]

def parse(text):
    """(surname, the rest of the name, the chunks after it) of an entry: «Ganĉeva (Fi» R.), ul. …» → (Ganĉeva, (Fi» R.), [ul. …])."""
    t = re.sub(r"^[\W\d]{0,3}\s*", "", text).rstrip(" .;")
    # an initial's period doubled, the comma after it read as a period («Charpentier H.. profesoro de la kolegio»)
    t = re.sub(r"(?<=\b[A-ZÀ-Ž])\.\.\s", "., ", t, count=1)
    # … and a semicolon for the comma after the name («Reeve C. w. T0; Effingham road Leo.», run r's sample)
    head, _, rest = re.sub(r";", ",", t, count=1).partition(",") if ";" in t.split(",")[0] else t.partition(",")
    # A SURNAME OPENING ON ITS PARTICLE («Van Lede A.», «Van Steenkiste C.», «De Beaufront L.», «Le Goupil G.», «Ten Kate»,
    # «Mac Donald»): the particle and the name are the surname, not the particle alone (Ezri 2026-11-16 09:5x, the editor:
    # the usual surname prefixes are well known, so this needs to be fixed); a second particle after it too («Van de Putte»,
    # «Van der Biest», «De la Grasserie»)
    m = re.match(r"((?:(?:Van|Von|Vander|Ver|Ten|Ter|Te|De|Del|Della|Delle|Dei|Des|Den|Der|Le|La|Les|Du|Da|Di|Do|Dos|Das|Mac|Mc|O|St|Ste|Saint|Sainte)"
                 r"(?:\s+|['’])(?:(?:de|der|den|la|le|van|von|du|des)\s+)?)?"
                 r"[A-ZÀ-Ž][\wÀ-ž'’-]+(?:[ -](?:de|van|von|la|le|du|da|di|del)\s+[A-ZÀ-Ž][\wÀ-ž'’-]+)?)\s*(.*)$", head.strip())
    if not m: return "", head.strip(), [c.strip() for c in rest.split(",") if c.strip()]
    return m.group(1), m.group(2).strip(), [c.strip() for c in rest.split(",") if c.strip()]

def bare(s):
    """A name's letters only, folded: «garcia-oltra», «Garcia Oltra» → «garciaoltra»."""
    return re.sub(r"[\W_]", "", DX.norm(s))

# a name's letters with their accents set aside, and the letters NFD does not take apart read as their base (ł as l: else
# «Głuchowski» meets the stray profile g-uchowski, «Łopatina» opatina)
AFOLD = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "ð": "d", "þ": "th", "æ": "ae", "œ": "oe", "ß": "ss", "ı": "i"})
def afold(s):
    s = unicodedata.normalize("NFD", s.lower().translate(AFOLD))
    return re.sub(r"[\W\d_]", "", "".join(c for c in s if not unicodedata.combining(c)))

def join(hits, item, p, surname, given, town):
    """(label, verdict, how, candidates): a strong hit on the surname, borne out by the profile."""
    ph = hits.get((item, p), {})
    cands = {pp: tier for pp, tier in ph.get(DX.norm(surname), {}).items()} if len(DX.norm(surname)) >= 3 else {}
    # a surname with its particle («Van Zon», «De Beaufront»: parse, 2026-11-16) has no hit of its own, the search keying single
    # words: its words' hits, the roster name that is the whole surname only
    if not cands and " " in surname.strip():
        for w in surname.split():
            for pp, tier in ph.get(DX.norm(w), {}).items():
                if bare(pp) == bare(surname): cands[pp] = "exact"
    # the search's «exact» is a roster name with the surname as one of its parts: the whole name only (the sample of run
    # p: «Martin A.» of Thiers went to SAINT-MARTIN, «Salvador Pérez» to SALVADOR FERRER)
    cands = {pp: ("parto" if t == "exact" and DX.norm(pp) != DX.norm(surname) and bare(pp) != bare(surname)
                  and (os.environ.get("JM_NO_AFOLD") or afold(pp) != afold(surname)) else t) for pp, t in cands.items()}
    # AN ACCENTED SURNAME'S OWN NAME IS EXACT (DO10, Garak, 2026-12-19 23:2x; the editor): the search keys
    # its words without accents and calls kepinski «exact» for «Kępiński», but the test above, accents kept, took it for a
    # part form («parto»), and where the search said «near» the join kept it so; «one exact name over its near forms»
    # (exact_over_forms) never chose it: 205 entries held «du personoj» in runs tn and pa (Kępiński beside kaminski, Müller
    # beside miller, Lefèvre beside lefebvre, Dobrzański beside dobrzanska; scratchpad m6.py), and a lone one held «near
    # formo». The roster name that is the printed surname, accents aside, counts as exact. Measured on pola-1909 (the
    # 11-18da hits): joined 256 → 340, «parto formo» 88 → 0, no join lost; a legilo on 40 of the new joins, the bearing
    # facts shown: 36 yes, 2 no (both by the town route: Anna Türk to Julio's profile, Mańkowski of Kraków), 2 undecided
    # (the editor 23:5x)
    if not os.environ.get("JM_NO_AFOLD"):
        cands = {pp: ("exact" if t == "near" and afold(pp) == afold(surname) else t) for pp, t in cands.items()}
    # … unless the surname and the next word make the roster name whole: a double surname («Garcia Oltra Santiago» is
    # GARCIA-OLTRA, not GARCIA borne out by «Santiago», run u's check)
    nxt = re.match(r"[A-ZÀ-Ž][\wÀ-ž'’-]+", given.strip("( "))
    whole = [pp for pp in cands if nxt and bare(pp) == bare(surname + nxt.group(0))]
    # (THE PLAIN SURNAME KEPT BESIDE IT, 2026-11-19, the editor: since the smelt, stray profiles of a
    # forename or a double surname stand beside the main one, mudie-bolingbroke (2 facts) beside MUDIE, jamin-leopold (1)
    # beside JAMIN; «Mudie Bolingbroke» went to the stray, which bore nothing out, and was held. The whole name is preferred
    # only where it is borne out; else the plain surname's profile, as before the strays)
    prefer = whole[0] if whole else ""
    if whole: cands = {whole[0]: "exact", **{pp: t for pp, t in cands.items() if t == "exact" and bare(pp) == bare(surname)}}
    name = f"{surname}, {given}" if given else surname
    DX.WHY.clear(); DX.CTX = DX.entry_text(item, p, surname)   # the address beside the name (Ezri, 2026-12-20)
    borne = {pp: DX.borne_out(pp, name, surname, town) for pp in cands}
    # a name that is the town's own bears out nothing by the town («Flavigny (Abbaye de)» at Flavigny, run q's sample)
    if DX.norm(surname) == DX.norm(town): borne = {pp: ("" if b.startswith("la urbo") else b) for pp, b in borne.items()}
    # an entry printed with a full forename is not borne out by its initials alone («Miss Linda M. Bicknell» by «M.»,
    # which a French profile prints for «Monsieur»: the Annuaire's run e)
    full = bool(re.search(r"(?:^|\s)[A-ZÀ-Ž][a-zà-ž]{2,}", given))
    if full: borne = {pp: ("" if b.startswith("la inicialoj") else b) for pp, b in borne.items()}
    ok = [pp for pp, b in borne.items() if b]
    # several borne out by the town alone (a capital's namesakes: the Annuaire's Paris, run d): the one the forename or
    # initials bear out, where only one does (the initials not for a full forename here either)
    if len(ok) > 1:
        alt = {pp: DX.borne_out(pp, name, surname, "") for pp in ok}
        if full: alt = {pp: ("" if b.startswith("la inicialoj") else b) for pp, b in alt.items()}
        # (never a single initial: «M. Carpente» of Calais, «M.» a French profile's «Monsieur»; the Tutmonda's run v)
        alt = {pp: ("" if re.fullmatch(r"la inicialoj \S+", b) else b) for pp, b in alt.items()}
        strong = [pp for pp, b in alt.items() if b]
        if len(strong) == 1: ok, borne[strong[0]] = strong, alt[strong[0]]
    # one exact name over its near forms (directory-extract.py exact_over_forms; «parto» is already set apart above)
    ok = DX.headings(DX.exact_over_forms(ok, cands), cands, surname)   # (the headings: Ezri, 2026-12-20)
    # (the whole name borne out over the plain surname; then ONE EXACT SURNAME OVER ITS PARTS, 2026-11-19: CODORNIU and the
    # stray CODORNIU-Y-STARICO both borne out by «Ricardo» were held as two people)
    if len(ok) > 1 and prefer in ok: ok = [prefer]
    if len(ok) > 1:
        ex = [pp for pp in ok if cands[pp] == "exact"]
        if len(ex) == 1: ok = ex
    label = ok[0] if len(ok) == 1 else ""
    pr = DX.profile(label) if label else None
    verdict = ("ne en la nomaro" if not cands else "held: du personoj" if len(ok) > 1 else "held: nur la familia nomo" if not ok
               else "held: profilo ambigua" if not pr or "ambigu" in pr[1].split("\n", 1)[0].lower() or label.endswith("ambiguous")
               else f"held: {cands[label]} formo" if cands[label] != "exact" else "line")
    return (label if verdict == "line" else ""), verdict, borne.get(label, ""), "; ".join(f"{pp} ({cands[pp]}; {borne[pp] or '—'})" for pp in cands)

def town_key(town, country, region):
    """(the key's town, the sentence's town, the note) by the gazetteer, else as printed."""
    if len(DX.norm(town)) < 4: return town, town, ""
    if GZ._IX is None: GZ.resolve(town, country)   # builds the index once
    # the region printed in the bracket confirms the town; a form read by OCR may be mended by one confusion
    t, _w = GZ._IX.resolve(town, country, region, ocr=True)
    if not t: return town, town, ""
    eo = GZ._IX.places[t]["esperanto"]
    shown = f"{eo} ({town})" if GZ.fold(town) != GZ.fold(eo) else eo
    return eo, shown, f"; ⟦la urbo: «{town}» = {eo}, eo.wikipedia «{t}»⟧"

# THE POLISH ADDRESS BOOK (2026-10-30, the editor, parser (b)'s first dialect): *Adresaro de Polaj Esperantistoj por
# 1909* (Brzostowski, Varsovio; dowse/DIRECTORY-SURVEY-2026-10-29-analysis.md). Town headings in capitals, over one or two
# lines, the region and the country in the bracket: «KALISZ (Pollando—Rusujo).», «JEKATERINOSŁAW (Rus-» / «lando).»,
# «JÓZWIN per Kleczew, gub» / «Kaliska (Pollando—Rusujo).»; a society's heading («FILIO DE POLA ESPERANTISTA SOCIETO.»)
# and its committee in one paragraph, the forename first («Prezidanto: D-ro … Aleksander Danziger …»), not read (runbook
# D4c, «Not built yet»); «MEMBROJ ORDINARAJ.» and the members after it; an entry the surname first, ended by its period,
# wrapped with hyphens («Beatus Adolf, dentisto, str. War-» / «szawska 14.»), «(str. ? № ?)» where the address is unknown.
# a society's heading anywhere in the line («KRAKOVA SOCIETO „ESPERANTO"», «POLA STUDENTA SOCIETO „OGNIWO"»: run a took
# them for towns, Loth «borne out» by «Studenta»)
POLSOC = re.compile(r"\b(?:FILIO|SOCIETO|GRUPO|KLUBO|KOMITATO|RONDETO|UNUIĜO)\b")
# a title after the forename ends it («Wrzosek Adam D-ro med. Priv Docento …», «Dybowski Benedykt Prof. D-ro, …»)
POLTITLE = re.compile(r"\s+(?:D-ro|Dro|Prof\.|Prof-o|Prof|Inĝ\.|Mag\.|Kand\.|Pastro|Abato|Kapitano)\b.*$")
NOADDR = re.compile(r"\s*\(str\.\s*\?\s*№\s*\?\)\.?")

# THE COMMITTEES (2026-10-31; the editor: the yearbooks' items left to do, to be
# done): a committee's officers, the forename first, as entries of their own, the text put in the book's
# entry shape so the join is the members' («Mieczysław Kaus Towarowa 7.» → «Kaus Mieczysław, Towarowa 7.»); one line,
# {ofico: ‹office›, ‹body›}, as directory-extract.py writes the Tutmonda's officers
OFFICES = [("prezidanto", r"Prezidanto"), ("vicprezidanto", r"Vic-?prezidanto"), ("sekretario", r"Sekretario"),
           ("vicsekretario", r"Vic-?sekretario"), ("kasisto", r"Kasisto"), ("bibliotekisto", r"Bibliotekisto"),
           ("komitatano", r"Komitatanoj?"), ("revizoro", r"Revizoroj?"), ("ano de la instruista komisio", r"La Instruista Komisio"),
           # (2026-10-31, item 7: offices not known ran on into the officer before them, Kraków's «Vickasisto», «Mastrinoj»)
           ("vickasisto", r"Vic-?kasisto"), ("mastro", r"Mastro"), ("mastrino", r"Mastrinoj?"),
           ("konsul-agento", r"Konsulo?-?Agento")   # (and «Konsulo-Agento», Majkowski's Jan Sas Dobrzański: DO10 (5), 2026-12-19)
          , ("anstataŭanto", r"Anstataŭantoj?"),
           ("ano de la revizia komisio", r"Komisio Revizia,?|Revizia Komisio")]
OFFICE_RE = re.compile(r"(?:^|(?<=[\s.;]))(" + "|".join(p for _, p in OFFICES) + r")\s*[:.]")
PTITLES = re.compile(r"^(?:(?:D-ro|Dro|Prof\.|Prof-o|Inĝ\.|Mag\.|Pastro|S-ro|S-ino|F-ino|de|Filoz\.|med\.|Excmo,?|Sr\.|S-ro\.|D[.,]|»|v|\d)\s*)+")

def office_of(label):
    return next(o for o, p in OFFICES if re.fullmatch(p, label))

# A COMMITTEE OFFICER'S NAME OF THREE WORDS (DO10 (5), Garak, 2026-12-19; the editor): officers_pola takes the
# first two words for forename and surname, so «Marja Kelles Krauz» became «Kelles Marja, Krauz.»; the three in the book's
# 61 officers (scratchpad m5.py), and Majkowski's «Konsulo-Agento: Jan Sas Dobrzański», a row each, keyed by the PDF page and
# the text officers_pola gives (a rule would also take an address for a name: «Fraenkel Natalja, Dystylarnia, Tyniec»)
POLA_NAMES = {
    (28, 'Kelles Marja, Krauz, str. Swoboda, dom „Oset".'): 'Kelles-Krauz Marja, str. Swoboda, dom „Oset".',
    (25, "Andrzej Stefan, Dobrzański, juristo, Rynek 4."): "Dobrzański Stefan Andrzej, juristo, Rynek 4.",
    (45, "Stanisław S-r, Szwede, (Lubelska 70)."): "Szwede Stanisław, S-ro, (Lubelska 70).",
    (26, "Sas Jan, Dobrzański."): "Dobrzański Jan Sas."}

def officers_pola(para, body):
    """[(office, the entry's text)] of a Polish committee paragraph («Prezidanto: D-ro … Aleksander Danziger …»)."""
    marks = list(OFFICE_RE.finditer(para))
    out = []
    for i, m in enumerate(marks):
        seg = para[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(para)].strip(" .;,")
        # the persons apart by semicolons, or by a comma after an address's number and before «Forename Surname,» (2026-10-31,
        # item 7: Kalisz's Instruista Komisio, «Mieczysław Kaus, Direktanto, Towarowa 7, Włodzimierz Dobrowolski, Nowa 6,
        # Helena Kaus, Towarowa 7; …»; not after a street's name, «Aleja Józefiny, dom p. Rudzkiego»)
        # (and by «kaj» before a name: «Hilary Ostrowski kaj D-ro Józef Szawelski», Siedlce)
        for person in re.split(r"\s*;\s*|(?<=\d),\s*(?=[A-ZÀ-Ž][a-zà-ž]+\s+[A-ZÀ-Ž][\wÀ-ž'’-]+,)"
                               r"|\s+kaj\s+(?=(?:D-ro\s+|Prof\.\s+)?[A-ZÀ-Ž][a-zà-ž]+\s+[A-ZÀ-Ž])", seg):
            person = PTITLES.sub("", person.strip())
            # the occupation before the name («teknika bierfarejestro, Izydor Sercarz, Nadrzeczna 1», Będzin): after it
            o = re.match(r"([a-zĉĝĥĵŝŭà-ž][^,]*),\s*(?=[A-ZÀ-Ž])(.+)$", person)
            if o: person = PTITLES.sub("", o.group(2)) + ", " + o.group(1)
            # a forename's initial («S. Guttmann», «Iz. Jawitz»)
            w = re.match(r"([A-ZÀ-Ž][\wÀ-ž'’-]+|[A-ZÀ-Ž][a-zà-ž]{0,2}\.)\s*([A-ZÀ-Ž][\wÀ-ž'’-]+)(.*)$", person)
            if not w: continue
            office, rest = office_of(m.group(1)), (w.group(3) or "").strip(" ,")
            # the committee's own office after the name («Mieczysław Kaus, Direktanto, …»)
            d = re.match(r"(Direktanto|Vicdirektanto|Sekretario|Kasisto)\b[,.]?\s*", rest)
            if d and office.startswith("ano de la "): office, rest = d.group(1).lower() + office[3:], rest[d.end():]
            out.append((office, f"{w.group(2)} {w.group(1)}, {rest}".rstrip(" ,") + "."))
    return out

def officers_hisp(block):
    """[(office, the entry's text)] of a Spanish group's officers («Prezidanto. D. Antonio Mayo. Sekretario. » Ramón
    Gabernet.—Presbítero.»), the forename first, put in the book's shape: «Gabernet, Ramón.—Presbítero.»."""
    marks = list(OFFICE_RE.finditer(block))
    out = []
    for i, m in enumerate(marks):
        seg = block[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(block)].strip(" .;,")
        seg = PTITLES.sub("", re.sub(r"^(?:[»>v\d.,\s]|Excmo|Sr\.|S-ro\.?|D\s?[.,])+", "", seg)).strip()
        # the name ends at its dash, comma or period («Antonio Mayo. ie Sekretario.»: the margin's letters after it)
        name = re.split(r"\s*(?:\.?\s*—|,|\.\s)\s*", seg, maxsplit=1)[0]
        rest = seg[len(name):].strip(" .,—")
        # a forename's abbreviation is no surname («Juan Bta. Pelayo», Juan Bautista)
        ws = [w for i, w in enumerate(name.strip(" .").split()) if not (i and re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]{0,3}\.", w))]
        if len(ws) >= 2 and ws[0][:1].isupper():
            item = (office_of(m.group(1)), f"{' '.join(ws[1:])}, {ws[0]}.—{rest}".rstrip("—") + ".")
            # the OCR's line printed twice («Sekretario. » Ramón Gabernet» on two lines, Solsona)
            if not any(o == item[0] and t.split(",")[0] == item[1].split(",")[0] for o, t in out): out.append(item)
    return out

def pola_head(h):
    """(town, region, country, the heading as read) of a town heading: «KALISZ (Pollando—Rusujo).» → (Kalisz, Pollando,
    Rusio, …); the country the bracket's last part, as the gazetteer reads it."""
    m = re.match(r"^(.+?)(?:,|\s+per\s|\s*\(|\.$)", h)
    br = re.search(r"\(([^()]*)\)", h)
    parts = [x.strip() for x in re.split(r"\s*[—–]\s*", br.group(1))] if br else []
    # a second form after «=» left off («ŁÓDŹ=LODZ», «MIŁOSŁAW = MILOSLAV»)
    town = (m.group(1) if m else h).split("=")[0].strip(" .").title()
    c = GZ.pcountry(parts[-1]) if parts else ""
    country = (GZ.CKEYS.get(GZ.ckey(c)) or NAMED.get(GZ.ckey(c), c)) if c else (parts[-1] if parts else "")
    return town, (parts[0] if len(parts) > 1 else ""), country, (f"{town} ({', '.join(parts)})" if parts else town)

def entries_pola(item, a, b):
    """[{pdf, line, country, town, region, text, doubt}] of the Polish address book, PDF pages a–b; and the headings."""
    pages = DX.page_lines(item)
    # committee: 0 the members, 1 after a society's heading, 2 inside its committee paragraph
    out, heads, country, town, region, cur, head, committee = [], [], "", "", "", None, None, 0
    soc, para, used = "", None, set()
    def ended(t): return t.rstrip().endswith(".") or bool(re.search(r"\(str\.\s*\?\s*№\s*\?\)$", t.rstrip()))
    def joined(x, t): return (x[:-1] + t) if x.endswith("-") and t[:1].islower() else x + " " + t
    def flush():
        # the committee's officers as entries of their own (see OFFICES)
        for office, text in officers_pola(para["text"], soc):
            if (para["p"], text) in POLA_NAMES: used.add((para["p"], text)); text = POLA_NAMES[(para["p"], text)]
            out.append({"pdf": para["p"], "line": para["n"], "country": country, "town": town, "region": region, "text": text,
                        "doubt": False, "office": office, "body": f"{soc} en {town}" if town and town.lower() not in soc.lower() else soc})
    for p in range(a, b + 1):
        for n, l in pages.get(p, []):
            s = l.strip()
            # the committee is one paragraph, opening on an office and ended by a blank line; after a society's heading
            # any other line is a member (Pola Studenta Societo „Ogniwo": its members follow its heading, run b lost them)
            if not s:
                if committee == 2: committee = 0; flush(); para = None
                continue
            if re.fullmatch(r"\d{1,3}", s): continue
            if committee == 1:
                committee = 2 if re.match(r"(?:Prezidanto|Vicprezidanto|Sekretario|Kasisto|Komitatanoj|Estraro|Direktanto|Vicdirektanto)\b", s) else 0
                if committee == 2: para = {"text": s, "p": p, "n": n}; continue
            if committee == 2: para["text"] = joined(para["text"], s); continue
            # (the form before «=»: «BĘDZIN=Bendzin, gub. Piotrkowska …» was no heading, its members put in Berlin's)
            first = s.split()[0].split("=")[0].strip(",.(")
            # a heading opens in capitals after an entry ended; it runs on until a line ends in its period
            if head is None and (cur is None or ended(cur["text"])) and len(first) >= 3 and first.isupper():
                cur = None
                if s.startswith("MEMBROJ"): committee = 0; continue
                if POLSOC.search(s.upper()):
                    # the body's name in title case, its small words small («Filio de Pola Esperantista Societo»)
                    soc = " ".join(w.lower() if i and w.lower() in ("de", "la", "kaj", "en", "por", "al") else w.capitalize()
                                   for i, w in enumerate(s.strip(" .").split()))
                    committee = 1; continue
                committee, head = 0, {"text": s, "p": p, "n": n}
            elif head is not None:
                head["text"] = joined(head["text"], s)
            if head is not None:
                if not s.endswith("."): continue
                town, region, country, label = pola_head(head["text"])
                heads.append((head["p"], head["n"], "town", label)); head = None; continue
            if cur is not None and not ended(cur["text"]) and not (ENTRY.match(s) and not cur["text"].endswith("-")):
                cur["text"] = joined(cur["text"], s); continue
            cur = {"pdf": p, "line": n, "country": country, "town": town, "region": region, "text": s, "doubt": False}
            out.append(cur)
    if para is not None: flush()
    # (the rows of POLA_NAMES guarded: a row no officer's text meets stops the tool, the text having changed under it)
    if item == "reu-pola-adresaro-1909" and (a, b) == (1, 65) and set(POLA_NAMES) - used:
        sys.exit("jarlibro-members.py: POLA_NAMES rows met by no officer (re-key them): " + "; ".join(f"PDF {p} «{t}»" for p, t in sorted(set(POLA_NAMES) - used)))
    # «Piątkowska Helena—lia edzino» («his wife», after her husband's entry): the note out of the forename
    for e in out: e["text"] = re.sub(r"\s*[—–]\s*(?=(?:lia|ŝia|ilia)\b)", ", ", NOADDR.sub("", e["text"]).strip())
    return out, heads

# THE HISPANA JARLIBRO 1906 (2026-10-31, the editor, parser (b)'s second dialect; Jimeno, Valencia): the groups'
# officers first (PDF 33–34, «Prezidanto. … Sekretario. …», not read: runbook D4c, «Not built yet»), then «Hispana
# Esperantistaro», PDF 35–76: the provinces in normal case («Alicante»; an entry straight after it lives in its capital),
# the towns in capitals («VILLARROBLEDO»), an entry the surnames whole before the comma, then the forename, then occupation
# and street after dashes: «Martínez Jiménez, José.—Cura Párroco.», «Biaggi Alcázar, Luis.—Sargento.—Regimiento …». The
# OCR reads é as «ĉ» («Josĉ», «Mĉdico»: Spanish has no ĉ) and doubles dashes («—-Industrial»); the margin's letters open lines.
PROVINCES = {GZ.fold(p): p for p in (
    "Álava Albacete Alicante Almería Ávila Badajoz Baleares Barcelona Burgos Cáceres Cádiz Canarias Castellón Córdoba "
    "Coruña Cuenca Gerona Granada Guadalajara Guipúzcoa Huelva Huesca Jaén León Lérida Logroño Lugo Madrid Málaga Murcia "
    "Navarra Orense Oviedo Palencia Pontevedra Salamanca Santander Segovia Sevilla Soria Tarragona Teruel Toledo Valencia "
    "Valladolid Vizcaya Zamora Zaragoza").split() + ["Ciudad Real"]}
CAPITAL = {"Álava": "Vitoria", "Vizcaya": "Bilbao", "Guipúzcoa": "San Sebastián", "Navarra": "Pamplona", "Coruña": "La Coruña",
           "Baleares": "Palma", "Canarias": "Las Palmas"}
HTITLE = re.compile(r"^(?:R\.\s*P\.|D\s?\.|Dña\.|Sra\.|Srt\S?\.|Sr\.|Doña|Don)\s*")
# an entry's first line: the surnames, a comma, a forename, then the dash («Sierra, Ramón.—Comerciante.»); a street's
# run-on («Pedro, 5.») has no dash
HENTRY = re.compile(r"^[A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s+(?:de\s+|del\s+|y\s+|la\s+)?[A-ZÀ-Ž][\wÀ-ž'’-]+){0,3}\s*,\s*(?:[A-ZÀ-Ž][\wÀ-ž.]*\s*){1,4}[.,]?\s*—")
# a first word that is no surname of its own, for the fallback to the first surname («San Antonio Angel Molina, Juan»)
HPART = {"san", "santa", "de", "del", "la", "las", "los", "y"}

def hisp_clean(s):
    """A line of the Hispana: the margin's letters at its head left off, é for «ĉ», one dash for doubled ones."""
    s = re.sub(r"^(?:[^\wÀ-ž«(]+|[\wÀ-ž]\b[^\wÀ-ž«(]*|\|\w\b)\s+(?=\S)", "", s.strip())
    s = s.replace("ĉ", "é").replace("Ĉ", "É")
    return re.sub(r"\s*(?:—|--)[—-]*\s*", "—", s)

def entries_hisp(item, a, b):
    """[{pdf, line, country, town, region, text, doubt}] of the Hispana Jarlibro's persons, PDF pages a–b; the headings."""
    pages = DX.page_lines(item)
    out, heads, town, region, cur = [], [], "", "", None
    # the groups' officers before «Hispana Esperantistaro» (PDF 33–34): a group by its town and year, «Murcia (1902)»,
    # «Manresa (Barcelona) (1904)»; its officers' lines run on to the next group
    groups, block = a <= 34, None
    # (the margin's junk before it: «ŝ : Coruiia (1905)», run c's groups put Coruña's officers under Solsona)
    GROUPH = re.compile(r"([A-ZÀ-Ž][a-zà-ž][\wÀ-ž'’ -]*?)\s*(?:\(([^()\d]+)\))?\s*\((\d{4})\)")
    def flush():
        for office, text in officers_hisp(block["text"]):
            out.append({"pdf": block["p"], "line": block["n"], "country": "Hispanio", "town": block["town"], "region": block["region"],
                        "text": text, "doubt": False, "office": office, "body": f"esperantista grupo en {block['town']}"})
    def ended(t): return bool(re.search(r"\.$", MARGIN.sub("", t.rstrip(" >|X"))))
    for p in range(a, b + 1):
        pl = pages.get(p, [])
        for k_, (n, l) in enumerate(pl):
            s = hisp_clean(l)
            nxt = next((hisp_clean(x) for _m, x in pl[k_ + 1:] if hisp_clean(x)), "")
            if groups:
                if s.startswith("Hispana Esperantistaro"):
                    if block: flush()
                    groups, block = False, None; continue
                g = GROUPH.search(s)
                if g and g.start() > 8: g = None
                if g:
                    if block: flush()
                    # ñ read as «ii» («Coruiia»)
                    block = {"town": g.group(1).strip().replace("iia", "ña"), "region": (g.group(2) or "").strip(), "text": "", "p": p, "n": n}
                    heads.append((p, n, "town", f"{block['town']} (grupo, {g.group(3)})")); continue
                if block and s: block["text"] = (block["text"][:-1] + s) if block["text"].endswith("-") else (block["text"] + " " + s).strip()
                continue
            if not s or re.fullmatch(r"[\W\d]{1,4}|\w{1,2}", s) or s.startswith("Hispana Esperantistaro"): continue
            # a heading's margin junk and figures after it left off («Valencia . i», «PUEBLA DE ALMORADIEL 4»: run a took
            # the second for a town and missed the first, so Valencia's members went to Puebla)
            plain = re.sub(r"(?:[\s.]+(?:[^\s.]{1,2}|\d+))+$", "", s).strip(" .")
            # a heading stands even after an entry left open by a comma («Calvo, …, Comandante de Infanteria,» / «Gerona»)
            if "—" not in s and "," not in s and not re.search(r"\d", plain):
                if GZ.fold(plain) in PROVINCES:
                    region = PROVINCES[GZ.fold(plain)]; town = CAPITAL.get(region, region); cur = None
                    heads.append((p, n, "town", f"{town} ({region})")); continue
                letters = re.sub(r"[^A-Za-zÀ-ž]", "", plain)
                if len(letters) >= 3 and sum(c.isupper() for c in letters) >= 0.7 * len(letters):
                    town = " ".join(w.lower() if i and w.lower() in ("de", "del", "la", "las", "los", "y") else w.title()
                                    for i, w in enumerate(plain.split()))
                    cur = None; heads.append((p, n, "town", f"{town} ({region})")); continue
                # … or in small letters, as the pages read again by vision print them («Figueras», «Solsona»: 2026-11-01,
                # Dalí and Colell lost, «Solsona Colell» read as a surname), after an ended entry, a town the gazetteer
                # knows in Spain (not «San …», «Santa …»: «San Antonio» / «Angel Molina, Juan.», a name run over two
                # lines), or after a blank line with an entry at once after it («Solsona» / «Colell, Pedro.», «Sallent»:
                # towns the gazetteer lacks); never a line ending on a stop («Jiménez Luis.», «Ruiz Antonio.», persons
                # without the comma; «Santa Eulalia.», an address run on)
                blank = k_ == 0 or pl[k_ - 1][0] < n - 1 or not pl[k_ - 1][1].strip()
                gzk = gz_known(plain, "Hispanio")
                if (len(plain.split()) <= 3 and len(letters) >= 4 and "." not in plain and not s.rstrip().endswith(".")
                        and (cur is None or ended(cur["text"])) and all(w[:1].isupper() or w.lower() in HPART for w in plain.split())
                        and ((gzk and not re.match(r"(?:San|Santa|Santo)\b", plain))
                             or (blank and gzk)
                             # (no blank needed where an entry follows and the line is no «San …»: «Cardona», «Berga»; the
                             # re-check of 2026-11-01c, lines 3 and 4)
                             or (not re.match(r"(?:San|Santa|Santo)\b", plain)
                                 and re.match(r"^[A-ZÀ-Ž][\wÀ-ž'’ -]{1,40},\s*(?:[A-ZÀ-Ž]|R\.\s*P\.)", nxt)))):
                    town = " ".join(w.lower() if i and w.lower() in HPART else w.title() for i, w in enumerate(plain.split()))
                    cur = None; heads.append((p, n, "town", f"{town} ({region})")); continue
            # an entry's own shape opens a new one even after a comma («…, Hotel La Cartagenera,» / «Sierra, Ramón.—…»)
            if cur is not None and not ended(cur["text"]) and not (HENTRY.match(s) and not cur["text"].endswith("-")):
                cur["text"] = (cur["text"][:-1] + s) if cur["text"].endswith("-") and s[:1].islower() else cur["text"] + " " + s
                continue
            cur = {"pdf": p, "line": n, "country": "Hispanio", "town": town, "region": region, "text": s, "doubt": False}
            out.append(cur)
    return out, heads

def parse_hisp(text):
    """(the surnames, the forename, the chunks after them): «Martínez Jiménez, José.—Cura Párroco.» → (Martínez Jiménez,
    José, [Cura Párroco]); a period for the comma («Barcos Oses. Pablo —Industrial.»), or none («Ruiz Antonio.»)."""
    head, _, rest = text.partition("—")
    head = head.strip(" .;")
    if "," in head: sur, _, given = head.partition(",")
    elif re.search(r"\.\s+[A-ZÀ-Ž]", head): sur, _, given = head.partition(". ")
    # («Tobella y Casteltort.»: two surnames joined by «y», no forename)
    elif " y " in head: sur, given = head, ""
    else: ws = head.split(); sur, given = (" ".join(ws[:-1]), ws[-1]) if len(ws) > 1 else (head, "")
    # the forename ends at its period («Gimeno, R. P. Vicente. Pías. Pias.», the dash lost)
    given = HTITLE.sub("", given.strip(" .,")).split(". ")[0]
    return sur.strip(" .,"), given, [c.strip(" .,;") for c in rest.split("—") if c.strip(" .,;")]

# THE ANNUAIRE 1901 (2026-10-31, the jarlibroj to-dos): the *Annuaire* of the Société pour la propagation de l'Esperanto,
# French and Esperanto (dowse/DIRECTORY-SURVEY-2026-10-29-analysis.md), its members PDF 35–84: countries «AUTRICHE
# (AŬSTRUJO)», towns «Leoben (Styrie) :», an entry a category sign that carries over to the entries after it («pr.»
# propagandanto, «ad.» adepto, «ap.» aprobanto: the book's own key, l. 248–258), a title, the name forename first, then
# the address and the I.K.E. number: «ad. M. Rudolf Sperl, pens . K.-K. Beamter (I. K. E. 16).»; the margin's junk
# before the sign («Mead. M. Joseph Rhodes», «amad. Miss Linda M. Bicknell», «+ ad.»)
ACAT = {"pr": "propagandanto", "ad": "adepto", "ap": "aprobanto"}
ASIGN = re.compile(r"(?:^|[^a-z])(pr|ad|ap)\s*\.\s+(?=(?:M|Mme|Mlle|Mie|Miss|Mrs|Mr|Dr|D-ro|[A-ZÀ-Ž])\b)")
ATITLE = re.compile(r"(?:^|\s)(?:M|Mme|Mne|Mlle|Mie|Miss|Mrs|Mr|Dr|D-ro|Docteur|Abbé|Rév\.|R\.\s*P)\.?\s+(?=[A-ZÀ-Ž])")
ACOUNTRY = re.compile(r"^[A-ZÀ-Ž'’ .ÇÉ-]{3,}\s*\(\s*([A-ZÀ-ŽĈĜĤĴŜŬ'’ .-]{3,}?)\s*\)")
APERIOD = {"angluj": "Britio", "alsac": "Francio", "unuigitaj statoj": "Usono", "monark": "Monako", "silio": "Ĉilio", "hinuj": "Ĉinio",
           "holland": "Nederlando", "finland": "Finnlando", "taluj": "Italio"}

def entries_annu(item, a, b):
    """[{pdf, line, country, town, region, text, doubt, cat, ike}] of the Annuaire's members, PDF pages a–b; the headings."""
    pages = DX.page_lines(item)
    out, heads, country, town, region, cur, cat = [], [], "", "", "", None, ""
    def ended(t): return bool(re.search(r"\.\s*$", MARGIN.sub("", t.rstrip(" |"))))
    # a page read as one line (l. 2634, 2764: «— 31 — Ornans (Doubs) : ad. M. Midoz, … Pantin (Seine): : ad. M. … Paris :
    # …», run b put Paris's members under Orléans): cut at the entries' bars, before a heading, after its colon, and
    # before a sign or title after a period
    CUT = re.compile(r"\s+\|\s+|(?<=[.)])\s+(?=[A-ZÀ-Ž][\wÀ-ž'’ -]{1,40}(?:\s*\([^()]{2,30}\))?\s*:\s)|(?<=:)\s+(?=(?:pr|ad|ap)\s*\.)|(?<=\s:)\s+(?=[A-ZÀ-Ž])"
                     r"|(?<=\.)(?<!pr\.)(?<!ad\.)(?<!ap\.)\s+(?=(?:pr|ad|ap)\s*\.\s|(?:M|Mme|Mlle|Miss)\.?\s+[A-ZÀ-Ž])")
    # (every line, not only the long ones: «Crema : + pr. Docteur Daniele Marignoni», a heading and an entry in one)
    def lines_of(p):
        for n, l in pages.get(p, []):
            for part in CUT.split(re.sub(r"^\s*—\s*\d+\s*—\s*", "", l)): yield n, part
    for p in range(a, b + 1):
        for n, l in lines_of(p):
            s = l.strip()
            if not s or re.fullmatch(r"[\W\d]{1,4}|\w{1,2}", s): continue
            # (the margin's bar before a country: «| ITAUE (TALUJO)», ITALIE, Clarence Bicknell's)
            cm = ACOUNTRY.match(re.sub(r"^[\s'|.:+\-–—]+", "", s))
            if cm:
                k = GZ.fold(cm.group(1)).replace("ujo", "uj")
                c = next((v for kk, v in APERIOD.items() if k.startswith(kk)), None) or country_of(cm.group(1), country) or cm.group(1).title()
                country, town, region, cur, cat = c, "", "", None, ""
                heads.append((p, n, "country", f"{c} ← «{s}»")); continue
            # the list begins at its first country (run a: the committee's «Assesseurs» taken for a town, Bourlet borne
            # out by it)
            if not country: continue
            body = re.sub(r"^[\s'|.:+\-–—]+", "", s)
            # a line in capitals is a country misread or nothing, never a town («ITAUE», ITALIE, run a)
            if len(body) >= 4 and body.upper() == body and re.search(r"[A-Z]{4}", body):
                c = country_of(re.sub(r"[^A-ZÀ-ŽĈĜĤĴŜŬ -]", "", body), country)
                if c is not None and c != country: country, town, region, cur, cat = c, "", "", None, ""; heads.append((p, n, "country", f"{c} ← «{body}»"))
                elif c is None: town, cur = "", None
                continue
            # a town: «Town (Region) :», or «Town (Region)» with its colon on the next line; never a wrapped line ending
            # in a bracket («… Conseil héraldique de France . ).», run a)
            # (the margin's junk after the colon: «Bordighera : | «pr.»)
            # (and «Town, près Other :»: «Vaumarcus, près Neufchâtel :», PDF 84, refused for its comma, so Borel stayed
            # at Nyon; the accuracy check of 2026-11-01: the town the part before the comma)
            tm = re.match(r"^([A-ZÀ-Ž][^,:]{1,70}?)(?:,\s*(?:près|pres|par|bei|near|lez|lès)\s+[^,:]{2,40})?\s*:\s*[:|\-\s«»]*(?:\S{0,4})$", body) or (re.match(r"^([A-ZÀ-Ž][^,:().]{1,50}\([^()]{2,30}\))\s*$", body) if not ASIGN.search(body) and not ATITLE.search(body) else None)
            if tm and not ATITLE.search(tm.group(1)):
                h = tm.group(1).strip()
                rm = re.search(r"\(([^()]+)\)\s*$", h)
                town, region = (h[:rm.start()].strip(" ,"), rm.group(1)) if rm else (h, "")
                town = re.sub(r",\s*(?:gub|per|p\.).*$", "", town).strip()
                cur, cat = None, ""
                heads.append((p, n, "town", h)); continue
            sm = ASIGN.search(body)
            if sm and sm.start() > 10: sm = None
            ti = ATITLE.search(body)
            if ti and ti.start() > 10: ti = None
            if sm or ti:
                if sm: cat = ACAT[sm.group(1)]
                start = sm.end() if sm else ti.start()
                rest = body[start:].strip()
                cur = {"pdf": p, "line": n, "country": country, "town": town, "region": region, "raw": rest, "doubt": False, "cat": cat}
                out.append(cur); continue
            if cur is not None and not ended(cur["raw"]):
                cur["raw"] = (cur["raw"][:-1] + body) if cur["raw"].endswith("-") and body[:1].islower() else cur["raw"] + " " + body
    for e in out:
        raw = e["raw"]
        ik = re.search(r"\(\s*[IJ1l]\.?\s*[KΚ]\.?\s*[EΕ]\.?\s*(\d+)\s*\)", raw)
        e["ike"] = ik.group(1) if ik else ""
        raw = re.sub(r"\(\s*[IJ1l]\.?\s*[KΚ]\.?\s*[EΕ]\.?[^)]*\)", "", raw)
        raw = ATITLE.sub(" ", " " + raw, count=1).strip()
        # a title after «M.» («M. l'abbé Solis», «M. le docteur Joly», run a)
        raw = re.sub(r"^(?:l['’]\s*abbé|labbé|le\s+(?:docteur|Dr|professeur|comte|baron|capitaine|commandant|général|lieutenant|pasteur))\s+", "", raw)
        name, _, rest = raw.partition(",")
        ws = [w for w in name.strip(" .").split() if w not in ("fils", "père", "aîné", "jeune")]
        # (kept beside the name, which it tells from the father's: «Ferdinand Dumas fils», PDF 43; 2026-11-01)
        e["suffix"] = " ".join(w for w in name.strip(" .").split() if w in ("fils", "père", "aîné", "jeune"))
        # the surname the last word, with its particles («Paul de Lagarde»)
        i = len(ws) - 1
        while i > 0 and ws[i - 1].lower() in ("de", "du", "van", "von", "la", "le", "d'"): i -= 1
        sur, given = " ".join(ws[i:]), " ".join(ws[:i])
        e["text"] = f"{sur} {given}, {rest.strip()}".replace(" ,", ",").strip(" ,") if sur else raw
    return out, heads

# THE FLAT LISTS (2026-10-31, the jarlibroj to-dos; dowse/DIRECTORY-SURVEY-2026-10-29-analysis.md): no headings, the
# town and country inside the entry. T.E.K.A., the *Jarlibro de Tutmonda Esperantista Kuracista Asocio*: 1909 «D-ro
# Brinitzer, Eugen, dermatologo, Schulterblatt 139, Altona, Elbe (Germanujo). 585,», 1910 «Hertz, M., laringologo, str.
# Prozna 14, Varsovio. Rp.» (a country code, no key found), the margin's line numbers and letters at the head of a line
# («44 ka Heryng, …», «; 215 Heuls, …»). The Boulogne congress-goers 1905: «Brande Josĉphine, 63, rue Faidherbe.», a hotel
# or a home town («Barrell Alice, Spalding (England).»)
TCODE = {"r": "Rusio", "rp": "Rusio", "g": "Germanio", "f": "Francio", "hu": "Hungario", "svi": "Svislando", "u": "Usono",
         "u s": "Usono", "au": "Aŭstrio", "aŭ": "Aŭstrio", "hind": "Hindio", "hi": "Hispanio", "rum": "Rumanio", "it": "Italio",
         "bel": "Belgio", "b": "Belgio", "a": "Britio", "angl": "Britio", "hol": "Nederlando", "sv": "Svedio", "nor": "Norvegio",
         "dan": "Danio", "bul": "Bulgario", "serb": "Serbio", "tur": "Turkio", "gr": "Grekio", "port": "Portugalio", "mex": "Meksiko"}
NAMESTART = re.compile(r"(?:D-ro\s+|Prof\.\s+|Dr\.?\s+)?([A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s+(?:de|van|von|la|le)\s+[A-ZÀ-Ž][\wÀ-ž'’-]+)?)[,.]\s*(?=[A-ZÀ-Ž])")

# (Boulogne's: the surname, the forename or initials, then the comma: «Brande Joséphine, 63, …»)
BSTART = re.compile(r"(?:Mlle|Mme|Dr|M\.)?\s*[A-ZÀ-Ž][\wÀ-ž'’-]+\.?\s+(?:[A-ZÀ-Ž][\wÀ-ž.'’-]*\s*){1,3},")

# (T.E.K.A. 1910's: the surname and its comma, then a capital)
TSTART = re.compile(r"[A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s+(?:de|van|von|la|le)\s+[A-ZÀ-Ž][\wÀ-ž'’-]+)?,\s*(?=[A-ZÀ-Ž])")

def flat_start(s, pat=NAMESTART):
    """The index where an entry opens in a line after the margin's junk, or None."""
    m = pat.search(s)
    return m.start() if m and m.start() <= 12 else None

def tbare(c):
    """A town's chunk without its postal letters («London W», «London S. E.»), for the gazetteer's test; a town the OCR
    split closed up («Lon don W», 1910 PDF 27, Johnston's)."""
    c = re.sub(r"\s+(?:[A-Z]\.?\s*){1,3}$", "", c).strip()
    # (the junk after its period: «Dublin. dr. ĵ S-», Fleming's, 1910 PDF 24)
    if ". " in c and not town_anywhere(c) and town_anywhere(c.split(". ")[0]): c = c.split(". ")[0]
    if " " in c and not town_anywhere(c) and re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž]+(?: [a-zà-ž]+)+", c) and town_anywhere(c.replace(" ", "")): c = c.replace(" ", "")
    return c

def entries_teka(item, a, b, year):
    """[{pdf, line, country, town, region, text, doubt, aligo}] of a T.E.K.A. yearbook's members; no headings."""
    pages = DX.page_lines(item)
    out, cur = [], None
    def ended(t):
        t = t.rstrip(" ,;:|")
        return bool(re.search(r"\)\.?\s*\d*[.,]?$", t)) if year == 1909 else bool(re.search(r"[.]\s*[A-ZÀ-Ž][\w. ]{0,5}\.?\s*\d?$", t))
    for p in range(a, b + 1):
        for n, l in pages.get(p, []):
            s = l.strip()
            if not s or re.fullmatch(r"[\W\d]{1,6}|\w{1,2}", s): continue
            # 1910: an entry opens at every «Surname, Name» line unless the line before ends in a hyphen (its run-on lines
            # never take that shape: «Rp.», «SOViO. Rp.»; the junk after a code, «Wilno. hI» / «dd.», ran Leon Zamenhof's
            # entry into the one before); 1909's run-on lines begin with a town and a comma, so there an entry must end first
            i = flat_start(s, TSTART) if year == 1910 else flat_start(s)
            if i is not None and (cur is None or (not cur["raw"].rstrip().endswith("-") if year == 1910 else ended(cur["raw"]))):
                cur = {"pdf": p, "line": n, "raw": s[i:], "doubt": False, "aligo": "Tutmonda Esperantista Kuracista Asocio"}
                out.append(cur); continue
            if cur is not None and not ended(cur["raw"]):
                s = re.sub(r"^[|;:]+\s*", "", s)   # the margin's bar before a run-on («Var-» / «| SOViO»)
                cur["raw"] = (cur["raw"][:-1] + s) if cur["raw"].endswith("-") and s[:1].isalpha() else cur["raw"] + " " + s
    keep = []
    for e in out:
        raw = re.sub(r"^(?:D-ro|Dr\.?|Prof\.)\s+", "", e["raw"]).strip()
        # a brace for a bracket, the margin's junk at the end («Varsovio {Poluio). 6, :»: the country lost, so «Leon»,
        # Zamenhof's brother's forename, became the town and bore out Ludwik's profile; run a)
        raw = re.sub(r"[\s,:;|.]+$", "", raw.replace("{", "(").replace("}", ")")) + "."
        if year == 1909:
            cm = re.search(r"\(([^()]{2,25})\)\.?\s*\d*[.,]?\s*$", raw)
            country = (GZ.CKEYS.get(GZ.ckey(GZ.pcountry(cm.group(1)))) or GZ.pcountry(cm.group(1)) or "") if cm else ""
            if cm and not country and re.match(r"U\.?\s*S", cm.group(1)): country = "Usono"
            body = raw[:cm.start()] if cm else raw
        else:
            # (the margin's junk after the code: «Varsovio. ; Rp ĥi»)
            cm = re.search(r"[.]\s*[;:|]?\s*([A-ZÀ-Ž][\w. ]{0,5}?)\.?\s*(?:\d|[^\s.]{1,3})?\s*\.?$", raw)
            country = TCODE.get(GZ.fold(cm.group(1)).strip(), "") if cm else ""
            body = raw[:cm.start()] if cm else raw
        chunks = [c.strip(" .") for c in body.split(",") if c.strip(" .")]
        if len(chunks) < 2: continue
        # (more than seven chunks: entries run together, the town and address another's: «Vesoux, …, Paris, Beaune
        # (C0te d'Or.) F. Vignalon, …, Vasiljevskij Ostrov», 1910 PDF 41; 2026-11-01)
        if len(chunks) > 7: continue
        sur, given = chunks[0], ""
        # (a period inside the forename's chunk ends it: «Kerr, Eugene. Shenvood Hotel, Baltimore», 1909, the hotel
        # read as his name; the accuracy check of 2026-11-01)
        pm = re.match(r"^([A-ZÀ-Ž][a-zà-ž]{2,})\.\s+([A-ZÀ-Ž].*)$", chunks[1])
        if pm: chunks = [chunks[0], pm.group(1), pm.group(2)] + chunks[2:]
        # the forename: initials, or a word that is no town («Broeckaert, Maagziekten» a specialty, «Buchmann, Dirlewang» a town)
        g1 = chunks[1]
        # (refused as a town only where no later chunk is one: «Zamenhof, Leon, …, Varsovio», «Whitaker, Sydney, Liverpool»;
        # a town's postal letters left off for the test: «Johnston, George, …, London W», George taken for his town, 1909)
        later_town = any(town_anywhere(tbare(c)) for c in chunks[2:] if not re.search(r"\d", c))
        if re.fullmatch(r"(?:[A-ZÀ-Ž][\wÀ-ž'’.-]*\s*){1,3}", g1) and not re.search(r"\d", g1) \
                and (re.fullmatch(r"(?:[A-ZÀ-Ž]\.?\s*-?){1,4}", g1) or not town_anywhere(g1) or later_town) \
                and not re.search(r"(?:ziekten|logo|isto|ologie)$", g1): given = g1; rest = chunks[2:]
        else: rest = chunks[1:]
        # the town: the last chunk that is a town by its form (never a region: «Bayern», «Finistere»); else the last chunk,
        # if short, with no figure and no state's abbreviation («Pa», «Mich», «Md»; «Bismarckplaco 12», the imprint's)
        last = rest[-1] if rest else ""
        # (a region by its marker is no town: «Galit, Kostrom. gub.», Kostroma taken for Galič; the re-check of 2026-11-01c):
        # it is taken off its chunk, the town looked for in what is left («Sterlitamak. Ufim. gub» → Sterlitamak;
        # «Miedzyrzec, Siedl gub» → Miedzyrzec, the last chunk then), the chunk itself kept in the address
        # (a district too, «Mirgorods uj», «Aleksandrijsk. uj»: the ujezd's name no town)
        REGSUF = r"[\s.,]*(?:[A-ZÀ-Ž][\wÀ-ž]*[.)]?\s*)?\b(?:gub|gubernio|obl|prov|dep|distr|uj|ujezd|uezd)\.?\s*;?$"
        bare_ = {c: (re.sub(REGSUF, "", c, flags=re.I).strip(" .)") if re.search(REGSUF, c, re.I) else c) for c in rest}
        region = lambda c: not bare_.get(c, c)
        if any(bare_[c] != c for c in rest):
            keep_ = rest; rest = [bare_[c] for c in rest if bare_[c]]
            last = rest[-1] if rest else ""
        else: keep_ = None
        fallback = last if last and last[:1].isupper() and not re.search(r"\d", last) and len(last.split()) <= 3 and len(re.sub(r"\W", "", last)) > 4 and not region(last) else ""
        # (never a chunk opening in small letters, the next entry's: «Dublin ni Odessa», Fleming's, 1910 PDF 24)
        tchunk = next((c for c in reversed(rest) if c[:1].isupper() and not re.search(r"\d", c) and not region(c) and len(re.sub(r"\W", "", tbare(c))) > 3 and town_anywhere(tbare(c))), None)
        town = tbare(tchunk) if tchunk else fallback
        rest = [c for c in rest if c != (tchunk or fallback)]
        if keep_ is not None: rest = [c for c in keep_ if bare_[c] != (tchunk or fallback)]   # the regions back in the address
        # «Surname, Town, Region.» with no figure: the middle the town («Roblot, Charenton, Seine», 1909, Charenton taken
        # for his forename; the accuracy check of 2026-11-01)
        if len(chunks) == 3 and given and not re.search(r"\d", given + re.sub(r"[.\s]*\d+[.,]?\s*$", "", chunks[2])) and town_anywhere(tbare(given)) and re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž'’-]{3,}(?:-[\wÀ-ž'’-]+)*", given):
            town, rest, given = tbare(given), [chunks[2]], ""
        # (the margin's letter or two before a town: «Kn Moskvo», 1910)
        km = re.match(r"^[A-ZÀ-Ž][a-z]?\s+([A-ZÀ-Ž][\wÀ-ž'’-]{3,}.*)$", town)
        if km and town_anywhere(tbare(km.group(1))) and not town_anywhere(tbare(town)): town = km.group(1)
        # a town broken at its hyphen with the margin's bar between («Var- | SOViO»), and its capitals mixed
        town = re.sub(r"-\s*\|?\s*(?=[A-Za-zÀ-ž])", "", town) if re.search(r"[a-z]-\s*\|?\s*[A-Za-z]", town) else town
        town = town[:1] + town[1:].lower() if re.search(r"[a-z][A-Z]{2,}", town) else town
        town = re.sub(r"\s+(?:[A-Z]\.?\s*){1,3}$", "", town).strip()
        # (the margin's junk after the town's period: «Moskvo. k», «Varsovio. ) up», 1910; 2026-11-01)
        town = re.sub(r"\.\s+[^A-Za-zÀ-ž]*[a-z]{0,3}[^A-Za-zÀ-ž]*$", "", town).strip()
        # (initials alone are no town: «S. E», London's South-East)
        if re.fullmatch(r"(?:[A-Z]\.?\s*)+", town): town = ""
        e.update({"country": country, "town": town, "region": "", "text": f"{sur} {given}, {', '.join(c for c in rest if c != town)}".replace(" ,", ",").strip(" ,")})
        keep.append(e)
    return keep, []

def entries_boul(item, a, b):
    """[{…, kongreso}] of the Boulogne congress-goers 1905; a home town where printed, else the congress's town."""
    pages = DX.page_lines(item)
    out, cur, began = [], None, False
    for p in range(a, b + 1):
        for n, l in pages.get(p, []):
            s = l.strip().replace("ĉ", "é").replace("MIle", "Mlle").rstrip(" J|")
            if not s or re.fullmatch(r"[\W\d]{1,6}|\w{1,2}", s): continue
            # (the surname and its comma too: «Brande, Antoinette, 63, …», «Bastoul, Hotel Dervaux»)
            i = flat_start(s, BSTART)
            if i is None: i = flat_start(s)
            # one entry a line: an entry's shape opens a new one unless the line before ends in a hyphen («…, J», «…. k»
            # the margin's junk after an entry, which ran Brande, Brunet, Bastoul and Bonnet together)
            if i is not None and (cur is None or not cur["raw"].rstrip().endswith("-")):
                began = True
                cur = {"pdf": p, "line": n, "raw": s[i:], "doubt": False}
                out.append(cur); continue
            if began and cur is not None and not cur["raw"].rstrip().endswith("."):
                cur["raw"] = (cur["raw"][:-1] + s) if cur["raw"].endswith("-") and s[:1].islower() else cur["raw"] + " " + s
    for e in out:
        raw = e["raw"].replace("Huet. Horace", "Huet Horace")
        hm = re.search(r"([A-ZÀ-Ž][\wÀ-ž'’ -]{2,30}?)\s*\(([^()]{2,30})\)\.?\s*$", raw)
        home = hm.group(1).strip() if hm and not re.search(r"\d", hm.group(1)) and (gz_known(hm.group(1).strip(), hm.group(2)) or town_anywhere(hm.group(1).strip())) else ""
        # … or «de X» («Brunet Ch., de Bordeaux, Hotel Dervaux»)
        dm = re.search(r"(?:^|,\s*)de\s+([A-ZÀ-Ž][\wÀ-ž'’-]+)", raw)
        if not home and dm and town_anywhere(dm.group(1)): home, hm = dm.group(1), None
        # … or a place as the entry's last chunk («…, London.», «…, villa Aimée, Le Portel.», «…, Paris.»: the accuracy
        # check of 2026-11-01 found them all «ĉe Boulogne-sur-Mer»); never a hotel's or a street's chunk
        if not home:
            lc = raw.rstrip(" .").rsplit(",", 1)
            lt = lc[1].strip() if len(lc) == 2 else ""
            if lt and lt[:1].isupper() and not re.search(r"\d|[Hh][oô]tel|\b(?:rue|r\.|place|pl\.|bd|av|quai|villa|chez)\b", lt, re.I) \
                    and len(lt.split()) <= 3 and town_anywhere(lt) and GZ.fold(lt) not in ("boulogne", "boulogne-sur-mer", "boulogne sur mer"):
                home, hm = lt, None
        e.update({"country": (GZ.pcountry(hm.group(2)) or "") if home and hm else "", "town": home or "Boulogne-sur-Mer", "region": "", "text": raw,
                  "kongreso": "Boulogne-sur-Mer 1905", "nojointown": not home})
    return out, []

# KAUSCH'S WORLD LIST OF VOLAPÜKISTS (2026-11-17; the editor): O.
# Kausch, *Lised Volapükanas (e Jivolapükanas) Tala*, Dresden 1901, 2nd ed. (item kausch_lised_vpanas_1901, the vision
# text of Miles's vr49; its names signed ABSENCE-ADMISSIBLE, notice RN-2026-11-17-7). One entry a line, alphabetical:
# «Berstecher E. tidel. Heilbronn , Vürtän.», «Bianchi G. tidel. Triest Löstän.», «1 Aaken I. C. van tidal Ravestein Breda
# Ned.»: the surname, the initials, an occupation in Volapük, the town, the land in Volapük; a leading «1» or «2» the
# book's own key («1 : profesan — 2 : profesal», a Volapük teacher's titles); «- F.» or «„ F.» the surname above again;
# «vofül» («vofl») marks a woman; «üs» («us») is «there», the town above. A line not ending in a full stop and the next
# with no initials of its own run on («Bateman M. vofül Dom Vienas Albion» / «Park Nusüvalän Talop.»). The town: the first
# capitalised word or pair before the land that the gazetteer holds as a town anywhere; none found, the entry's town is
# doubtful (no residence). The occupations glossed only where the Volapük is sure (VPOCC); the rest left in the table.
VPLAND = {"deutän": "Germanio", "deut": "Germanio", "deutl": "Germanio", "bayän": "Germanio", "bay": "Germanio", "by": "Germanio",
          "badän": "Germanio", "vürtän": "Germanio", "vrütän": "Germanio", "vürt": "Germanio", "hanofän": "Germanio", "hanof": "Germanio",
          "han": "Germanio", "saxän": "Germanio", "sax": "Germanio", "holstän": "Germanio", "frisän": "Germanio", "pleus": "Germanio",
          "pleusän": "Germanio", "rinaby": "Germanio", "nahatän": "Germanio", "jlesvig": "Germanio", "löstän": "Aŭstrio", "löst": "Aŭstrio",
          "stirän": "Aŭstrio", "galizän": "Aŭstrio", "tirol": "Aŭstrio", "foralberg": "Aŭstrio", "täl": "Italio", "nedän": "Nederlando",
          "ned": "Nederlando", "dän": "Danio", "fransän": "Francio", "frans": "Francio", "belgän": "Belgio", "belg": "Belgio",
          "jveiz": "Svislando", "nugän": "Hungario", "rusän": "Rusio", "rumän": "Rumanio", "cinän": "Ĉinio", "nolüm": "Usono",
          "nolümelop": "Usono", "talop": "Aŭstralio", "nusüvalän": "Aŭstralio", "luxembugän": "Luksemburgio", "svedän": "Svedio", "spän": "Hispanio", "nelij": "Britio", "nelijän": "Britio", "portugän": "Portugalio", "grikän": "Grekio"}
VPOCC = {"tidel": "instruisto", "studel": "studento", "dokel": "kuracisto", "tedel": "komercisto", "redakel": "redaktoro"}
KSTART = re.compile(r"^(?P<vpa>[12]\s+)?(?P<sur>[A-ZÀ-Ž][\wÀ-ž'’-]+)(?=[\s.,;])")
KDITTO = re.compile(r"^(?P<vpa>[12]\s+)?[-–„\"]\s*(?=[A-ZÀ-Ž])")
KINIT = re.compile(r"\b[A-ZÀ-Ž]\.\s*")

def entries_kausch(item, a, b):
    pages = DX.page_lines(item)
    out, cur, lastsur, lasttown = [], None, "", ""
    for p in range(a, b + 1):
        for n, l in pages.get(p, []):
            s = l.strip()
            if not s or re.fullmatch(r"[—–-]?\s*\d+\s*[—–-]?|\d", s) or s.startswith("==="): continue
            dm = KDITTO.match(s)
            sm = None if dm else KSTART.match(s)
            # (a line with the book's key «1»/«2» before it always opens an entry: «1 Baron de Peczenizyn, Galizän.»)
            # (and so does a surname followed by a comma, an initial or a word in small letters: «Bunge, sekredan. Kassel» had
            # run into «Bulthuis H. J. Gouda, Turfmarkt H. 112», the line before it with no full stop; the first run, 2026-11-17k)
            opens = bool(re.match(r"^(?:[12]\s+)?[A-ZÀ-Ž][\wÀ-ž'’-]+(?:\s*,|\s+[A-ZÀ-Ž]\.|\s+[a-zäöü])", s))
            if cur is not None and not cur["text"].rstrip().endswith((".", ":")) and not KINIT.search(s) and not dm \
                    and not (sm and sm.group("vpa")) and not opens:
                cur["text"] += " " + s; continue
            if not (dm or sm): continue
            if dm:
                vpa, raw = (dm.group("vpa") or "").strip(), f"{lastsur} {s[dm.end():]}"
            else:
                vpa, raw = (sm.group("vpa") or "").strip(), s[sm.start("sur"):]
                lastsur = sm.group("sur")
            cur = {"pdf": p, "line": n, "text": raw, "vpa": {"1": "profesan", "2": "profesal"}.get(vpa, ""), "doubt": False}
            out.append(cur)
    for e in out:
        e["text"] = re.sub(r"\s+ü?us\.?\s*$", "", e["text"]) if re.search(r"\d\s+ü?us\.?\s*$", e["text"]) else e["text"]   # «… H. 112 üs»
        t = e["text"]
        e["woman"] = bool(re.search(r"\bvo(?:fü|f|mü)l\b", t))
        words = re.findall(r"[\wÀ-ž'’-]+", t)
        land = next((VPLAND[w.lower()] for w in reversed(words) if w.lower() in VPLAND), "")
        e["country"], e["region"] = land, ""
        # the town: the first capitalised word (or pair) after the name and its initials that the gazetteer holds
        body = re.sub(r"^\S+\s*(?:(?:[A-ZÀ-Ž]\.\s*){1,3})?(?:(?:van|de|der|von|v\s*d)\b\.?\s*){0,2}", "", t)
        cand = [w for w in re.findall(r"[A-ZÀ-Ž][\wÀ-ž'’-]{2,}", body) if w.lower() not in VPLAND]
        town = ""
        # (in the land where it is read, else anywhere: «Albion» was found somewhere for Albion Park, New South Wales)
        known = (lambda x: gz_known(x, land)) if land else town_anywhere
        for i, w in enumerate(cand):
            pair = f"{w} {cand[i + 1]}" if i + 1 < len(cand) else ""
            if pair and known(pair): town = pair; break
            if known(w): town = w; break
        if not town and re.search(r"\bü?us\b", body) and lasttown: town = lasttown
        if town: lasttown = town
        # no town the gazetteer holds: the first capitalised word kept as printed, as doubtful (joined by the name alone,
        # no residence written), so that the entry is not held for want of a town
        e["town"], e["doubt"] = (town, False) if town else ((cand[0] if cand else "?"), True)
    return out, []

def parse_kausch(text):
    """(surname, initials and particles, [occupations glossed, the rest]) of a Kausch entry."""
    t = text.strip().rstrip(" .;")
    m = re.match(r"(?P<sur>[A-ZÀ-Ž][\wÀ-ž'’-]+)[\s,.]*(?P<given>(?:(?:[A-ZÀ-Ž]\.\s*){1,3})?(?:(?:van der|van|de|der|von)\b\s*)?)", t)
    if not m: return "", "", []
    rest = t[m.end():]
    occ = [f"{VPOCC[w.lower()]} («{w}»)" for w in re.findall(r"\b[a-zäöü]+\b", rest) if w.lower() in VPOCC]
    others = [x.strip() for x in re.split(r"[,;]", rest) if re.search(r"\d", x)]
    return m.group("sur"), m.group("given").strip(), occ + others

# TEMEROV'S SIX LISTS OF VOLAPÜKISTS (2026-11-28; the editor: he doubted the Temerov lists needed readers, since they are plain lists checked only for overlap with the known Esperantists, and said they should be handled like the Volapük address book, then approved to this parser): the born-digital tables of volapuk.temerov.org (signed ABSENCE-ADMISSIBLE, items
# temerov-lised-julanas, -tidanas, -tidalas, -profasoranas, -xamanas, -klubas; sources/born-digital-text/). A section a
# year («=== section N: Yel 1887id ===»), a row a paragraph. The diplomas: «Nüm Nem Zif Län Dät Noet» (number, name, town,
# land in Volapük, month and year, note: the occupation, then the holder's other diplomas, which their own lists give);
# the teachers' list adds «Pöträt» (empty) and «Klub» (clubs, the role in brackets), its dates the month alone under the
# section's year. The clubs: «Nüm Nem Zif Län Dät füna Cifs Mödot gretikün limanas Limans votik sevädik Noet» (the club,
# its town and land, the founding, its heads, the most members it had, other known members with their role). No name
# search: the roster's labels are looked up by their keys (roster_hits), as for the Russian book, the text being typed;
# a join needs the profile to bear it out (town, forename or initials), as every directory here.
TLAND = {"Belgän": ["Belgio"], "Brasilän": ["Brazilo"], "Bulgarän": ["Bulgario"], "Cilän": ["Ĉilio"], "Danän": ["Danio"],
         "Deutän": ["Germanio", "Pollando", "Francio"], "Fransän": ["Francio"], "Grikän": ["Grekio"], "Hondurän Linglänik": [],
         "Jveizän": ["Svislando"], "Kanadän": ["Kanado"], "Kostarikän": ["Kostariko"], "Laljerän": ["Alĝerio"],
         "Largäntän": ["Argentino"], "Laustralän": ["Aŭstralio"], "Lindän Nedänik": ["Indonezio"], "Linglän": ["Britio"],
         "Litaliyän": ["Italio"], "Luruguyän": ["Urugvajo"], "Luxämburgän": ["Luksemburgio"], "Lägüptän": ["Egiptio"],
         "Lösterän-Macarän": ["Aŭstrio", "Hungario", "Ĉeĥio", "Pollando", "Ukrainio", "Slovakio", "Slovenio", "Kroatio", "Italio", "Rumanio"],
         "Mäxikän": ["Meksiko"], "Nedän": ["Nederlando"], "Norgän": ["Norvegio"], "Portorikän": ["Porto-Riko"],
         "Portugän": ["Portugalio"], "Pärsän": ["Irano"], "Rumän": ["Rumanio"], "Rusän": ["Rusio", "Pollando", "Finnlando", "Ukrainio", "Litovio", "Latvio", "Estonio"],
         "Skotän": ["Britio"], "Spanyän": ["Hispanio"], "Sulüdafrikän": ["Sud-Afriko"], "Suomiyän": ["Finnlando"],
         "Svedän": ["Svedio"], "Süriyän": ["Sirio", "Libano"], "Tansanän": [], "Tats-Pebalöl Meropa": ["Usono"],
         "Tsyinän": ["Ĉinio"], "reigän porta sublimik": ["Turkio"]}
ROSTER_NEWEST = os.path.basename(sorted(glob.glob(os.path.join(DX.G, "dowse", "ROSTER-FULL-CROSS-ARC-20*.txt")))[-1])
TMONTH = {m: i for i, m in enumerate("yanul febul mäzul prilul mayul yunul yulul gustul setul tobul novul dekul".split(), 1)}
TLISTS = {"julanas": ("julan", "lernanto"), "tidanas": ("tidan", "instruisto"), "tidalas": ("tidal", "supera instruisto"),
          "profasoranas": ("profäsoran", "profesoro"), "xamanas": ("xaman", "ekzamenanto"), "klubas": ("", "")}
# the occupations glossed only where the Volapük is sure, as VPOCC; the rest stays in the table
TOCC = {"sanan": "kuracisto", "stenografan": "stenografisto", "sekretan": "sekretario", "telegrafan": "telegrafisto",
        "redakan": "redaktoro", "studan": "studento", "tidan": "instruisto"}
_LANDRE = "|".join(sorted(map(re.escape, TLAND), key=len, reverse=True))
TROW = re.compile(rf"^(?P<n>\d+)\s+(?P<span>.+?)\s+(?P<land>{_LANDRE})(?=\s|$)(?:\s+(?P<day>\d{{1,2}})(?=\s+(?:{'|'.join(TMONTH)})))?"
                  rf"(?:\s+(?P<mon>{'|'.join(TMONTH)}))?(?:\s+(?P<yr>1[89]\d\d))?(?:\s+(?P<rest>.*))?$")
TPART = re.compile(r"^(?:von|van|de|der|den|du|da|di|del|la|le|zu|ten|ter)$", re.I)
TPRE = re.compile(r"^(?:San|Santa|Santo|São|St\.?|Ste\.?|Sankt|Saint|Sainte|Bad|New|Nieuw|Port|Puerto|Porto|Los|Las|El|Fort|Mount)$")

def t_known(t, land):
    """Whether a tail is a place: its words outside brackets (four at most) a place of the land; or one word and a bracket
    whose content is («Pfarrhaus (Immelstetten)»). Never the bracket alone after several words: «Wilhelm Steinmetz
    Oberhausen (Rheinland-Pfalz)» was taken whole by its region (the first try, 2026-11-28)."""
    core = re.sub(r"\s*\([^()]*\)", "", t).strip()
    inner = re.findall(r"\(([^()]+)\)", t)
    tests = [core] if core and len(core.split()) <= 4 else []
    if len(core.split()) == 1: tests += inner
    for f in tests:
        if len(GZ.norm(f).replace(" ", "")) < 4: continue
        if any(gz_known(f, c) for c in TLAND.get(land, [])): return True
    return False

def t_split(span, land):
    """(name tokens, town, doubt) of «Karl Lenze Eisleben»: the longest tail the gazetteer holds as a place in the land."""
    toks = span.split()
    for k in range(1, len(toks)):
        head = " ".join(toks[:k])
        if head.count("(") > head.count(")") or toks[k].startswith("("): continue   # never inside a bracket, nor at one
        if TPART.match(toks[k - 1]): continue
        town = " ".join(toks[k:])
        if t_known(town, land): return toks[:k], town, False
    # none held: the last word the town (with the word before a closing bracket: «Aurora (Illinois)»), doubtful (the name
    # joined by itself, no residence written)
    if toks and toks[-1].endswith(")"):
        j = max((i for i, x in enumerate(toks) if x.startswith("(")), default=-1)
        if j >= 2:
            s = j - 2 if j >= 3 and TPRE.match(toks[j - 2]) else j - 1
            return toks[:s], " ".join(toks[s:]), True
    if len(toks) > 2 and TPRE.match(toks[-2]): return toks[:-2], " ".join(toks[-2:]), True   # «San Juan», «St. Joseph»
    return (toks[:-1], toks[-1], True) if len(toks) > 1 else (toks, "?", True)

def t_name(toks):
    """(surname, the rest) of a name's words: the last word not in brackets, with a particle before it."""
    toks = [x for x in toks]
    i = max((j for j, x in enumerate(toks) if not re.search(r"[()]", x)), default=len(toks) - 1)
    s = i - 1 if i > 0 and TPART.match(toks[i - 1]) else i
    return " ".join(toks[s:i + 1]), " ".join(toks[:s] + toks[i + 1:])

def t_date(yr, mon, day):
    if not yr: return ""
    if not mon: return yr
    return f"{yr}-{TMONTH[mon]:02d}" + (f"-{int(day):02d}" if day else "")

def t_clubs(s):
    """[(club, role)] of the teachers' «Klub» column: «Volapükaklub di ‚Berlin‘ (kädan), Volapükaklub telid di ‚Wien‘ (cif)»."""
    out = []
    for part in re.split(r"\),\s*", s):
        m = re.match(r"(?P<club>.*?(?:klub|verein|club|‚).*?)\s*\((?P<role>[^()]+)\)?\s*$", part.strip(), re.I)
        if m: out.append((m.group("club").strip(" ,"), m.group("role").strip()))
    return out

def t_person(e, sur, given, date, extra):
    e["text"] = f"{sur}\t{given}\t"
    e["date"], e["extra"] = date, extra
    return e

def entries_temerov(item, path, which):
    """[{pdf, line, country, town, region, text, orig, doubt, date, extra, title, theme}] of one list; the year headings."""
    out, heads, year = [], [], ""
    title = {"julanas": "Lised julanas Volapüka", "tidanas": "Lised tidanas Volapüka", "tidalas": "Lised tidalas Volapüka",
             "profasoranas": "Lised profäsoranas Volapüka", "xamanas": "Lised xamanas Volapüka", "klubas": "Lised klubas Volapüka"}[which]
    vp, eo = TLISTS[which]
    with open(path, encoding="utf-8") as fh: L = [l.rstrip("\n") for l in fh]
    for n, l in enumerate(L, 1):
        s = l.strip()
        sm = re.match(r"=== section \d+: Yel (\d{4})id ===", s)
        if sm: year = sm.group(1); heads.append((1, n, "year", year)); continue
        m = TROW.match(s)
        if not m: continue
        yr = m.group("yr") or year
        date = t_date(yr, m.group("mon"), m.group("day"))
        land, rest = m.group("land"), (m.group("rest") or "").strip()
        base = {"pdf": 1, "line": n, "country": (TLAND[land] or [""])[0], "region": "", "orig": s, "title": title, "theme": "[C]"}
        if which == "klubas":
            span = m.group("span")
            if "‘" in span:
                club, town = span[:span.rindex("‘") + 1].strip(), span[span.rindex("‘") + 1:].strip()
            else:
                ctoks, town, _d = t_split(span, land); club = " ".join(ctoks)
            town = town or "?"
            cm = re.match(r"^(?P<cifs>.*?)(?:\s+(?P<cnt>\d+)(?=\s|$))?(?:\s+(?P<oth>\D.*))?$", rest)
            cifs, oth = (cm.group("cifs") or "").strip(), (cm.group("oth") or "").strip()
            founded = f"fondita {date}" if date else "sen dato de fondo"
            when = f"dum aŭ post {date}" if date else "[ĝenerala]"
            for who, role in [(c, "cif") for c in re.split(r",\s*|\s+e\s+", cifs) if c.strip()] + \
                             [((mm.group(1) or "").strip(), (mm.group(2) or "").strip()) for mm in
                              (re.match(r"(.*?)\s*(?:\(([^()]+)\))?\s*$", o) for o in re.split(r",\s*", oth)) if mm and (mm.group(1) or "").strip()]:
                toks = [t for t in who.split() if re.match(r"[A-ZÀ-ŽÄÖÜ(]", t)]
                if not toks: continue
                sur, given = t_name(toks)
                body = f"{club} ({town})"
                if role == "cif":
                    ex = [("ofico: ĉefo («cif»), " + body, f"estas ĉefo («cif») de la klubo {body}, {founded}, laŭ la *{title}* de Temerov.", "[C][G]")]
                else:
                    r = f" («{role}»)" if role else ""
                    ex = [(f"aliĝo: {body}" + (f"; rolo «{role}»" if role else ""), f"estas ano{r} de la klubo {body}, {founded}, laŭ la *{title}* de Temerov.", "[C][G]")]
                e = dict(base, town=town, doubt=True, nojointown=True)
                out.append(t_person(e, sur, given, when, ex))
            continue
        toks, town, doubt = t_split(m.group("span"), land)
        sur, given = t_name(toks)
        num = m.group("n")
        ex = [(f"studo: Volapuko, diplomo «{vp}» ({eo}), n-ro {num}", f"ricevis la diplomon «{vp}» ({eo}) de Volapuko, n-ro {num}, laŭ la *{title}* de Temerov.", "[C]")]
        note = rest
        if which == "tidanas":
            cl = re.search(r"(?:[^\s;]*(?:klub|verein|club)|‚).*$", rest, re.I)
            if cl:
                note = rest[:cl.start()].strip()
                for club, role in t_clubs(cl.group(0)):
                    # (the column is undated: «[ĝenerala]», never the diploma's date)
                    if role == "cif": ex.append((f"ofico: ĉefo («cif»), {club}", f"estas ĉefo («cif») de la klubo {club}, laŭ la *{title}* de Temerov.", "[C][G]", "[ĝenerala]"))
                    else: ex.append((f"aliĝo: {club}; rolo «{role}»", f"estas ano («{role}») de la klubo {club}, laŭ la *{title}* de Temerov.", "[C][G]", "[ĝenerala]"))
        occ = note.split(";")[0].strip()
        ow = occ.split()[0].lower() if occ else ""
        if ow in TOCC and not re.match(r"^(?:tidan|tidal|profäsoran|xaman|julan)\s+\d", occ):
            ex.append((f"profesio: {TOCC[ow]} («{occ}»)", f"estas {TOCC[ow]} («{occ}»), laŭ la *{title}* de Temerov.", "[BIO]"))
        e = dict(base, town=town, doubt=doubt)
        e["rest_vp"] = note
        out.append(t_person(e, sur, given, date or year, ex))
    return out, heads

def parse_temerov(text):
    sur, given, _r = (text.split("\t") + ["", "", ""])[:3]
    return sur, given, []

# THE RUSSIAN ADDRESS BOOK 1914 (2026-10-31, the jarlibroj to-dos; *Ruslanda Adresaro II.*, part 1, П. И. Колышко,
# Petersburg, April 1914; born-digital, sources/born-digital-text/reu-adresar_ru_1914.txt): a paragraph a town, «Молога
# Ярославской губ. Романов Дмитрий Иванович (гимназист), Набережная.», the persons of a town after «;» or on lines of
# their own; surname, forename, patronymic, the occupation in brackets, the address. The roster is in one alphabet
# (runbook D1), so the name search cannot read it: each surname is spelt as the movement spelt Russian names in
# Esperanto (the Tutmonda's «Ŝirjaev», «Evstifejev») and looked up among the roster's labels, accents folded
CYR = dict(zip("абвгдезиклмнопрстуфцыэ", "abvgdeziklmnoprstufcie"), ж="ĵ", й="j", х="ĥ", ч="ĉ", ш="ŝ", щ="ŝĉ", ъ="", ь="",
           ё="jo", ю="ju", я="ja", і="i", ѣ="e", ѳ="f")
def translit(s):
    out = []
    for i, ch in enumerate(s):
        lo = ch.lower()
        t = CYR.get(lo, ch)
        # «е» after a vowel or at a word's start stays «e» (Evstifejev: «Евстифеев»), as the Tutmonda prints it
        if lo == "е" and i and s[i - 1].lower() in "аеиоуыэюяё": t = "je"
        # the soft sign before «е», «и» is «j» («Васильевич» Vasiljeviĉ, «Никитьевна» Nikitjevna); before «ё», «ю», «я»
        # their own «j» stands
        if lo == "ь" and i + 1 < len(s) and s[i + 1].lower() in "еи": t = "j"
        out.append(t.capitalize() if ch.isupper() and t else t)
    return "".join(out)
# (the type may be left out where a governorate or oblast follows: «Владивосток Приморской обл.»; run a took the town
# and its oblast for a person)
RTOWN = re.compile(r"^(?P<town>[А-ЯЁ][\w-]*(?:[\s-][А-ЯЁ][\w-]*)??)\s+(?:(?P<typ>г\.|с\.|село|ст\.|станица|станция|пос\.|посад|п\.\s*отд\.|д\.|дер\.|деревня|м\.|местечко|рудник|завод)\s*,?\s*)?"
                   r"(?P<gub>(?:[А-ЯЁ][\w.-]*\s+(?:губ|обл|у|уезда)[.\w]*\s*,?\s*){0,3})")
RPERSON = re.compile(r"^\s*(?P<sur>[А-ЯЁ][а-яё]+(?:-[А-ЯЁ][а-яё]+)?)\s+(?P<fore>[А-ЯЁ][а-яё]+)(?:\s+(?P<pat>[А-ЯЁ][а-яё]+(?:вич|вна|ична|ич|на)))?\b")

def entries_rus(path):
    """[{pdf, line, country, town, region, text, orig, doubt}] of the Russian address book; the headings."""
    out, heads, town, region = [], [], "", ""
    with open(path, encoding="utf-8") as fh: lines = [l.rstrip("\n") for l in fh]
    for n, l in enumerate(lines, 1):
        s = l.strip()
        if not s: continue
        m = RTOWN.match(s)
        if m and (m.group("typ") or m.group("gub").strip()) and RPERSON.match(s[m.end():]):
            town, region = translit(m.group("town")), translit(m.group("gub").strip(" ,."))
            heads.append((1, n, "town", f"{town} ({region})" if region else town)); s = s[m.end():]
        elif not RPERSON.match(s): continue
        for part in re.split(r";\s*", s):
            pm = RPERSON.match(part)
            if not pm: continue
            sur, fore, pat = translit(pm.group("sur")), translit(pm.group("fore")), translit(pm.group("pat") or "")
            occ = re.search(r"\(([^()]+)\)", part)
            rest = part[pm.end():]
            addr = re.sub(r"\([^()]*\)", "", rest).strip(" ,.;")
            text = f"{sur} {fore}{' ' + pat if pat else ''}, {translit(addr)}".strip(" ,") + "."
            out.append({"pdf": 1, "line": n, "country": "Rusio", "town": town, "region": region, "text": text, "orig": part.strip(),
                        "doubt": False, "occ_ru": occ.group(1) if occ else ""})
    return out, heads

# THE TUTMONDA'S OTHER MEMBER LISTS (2026-10-31; Ezri's list, item 5, the editor): 1907's members printed under each
# group (PDF 111–348, «: Grupanoj :» and the towns in capitals, «ANTOING,» / «Bottger Charles, korespondisto.»), and
# 1908–1910's «Internacia Korespondado» (country by country, the town opening its first entry: «Arles (B.-du-R.). Gilles
# Noël, terkulturisto, 18, r. Lagoy.», the next entries of the town without it). The reprinted Adresaro runs before them
# («ADRESARO DE LA ESPERANTISTOJ», the forenames in full) are not read, as settled for 1904–1907.
GRUP_RUNS = {1907: (111, 348)}
# (1909's PDF 221 and 1910's 247–249 left out, Garak, 2026-12-26: another list begins there, «Esperantistaj komercistoj», by trade, its key of abbreviations read as people;
# two joined from it, Degon of Douai and Suire of La Rochelle, 1910 PDF 249, stand in the facts: a rerun keeps them by hand)
KOR_RUNS = {1908: (181, 192), 1909: (198, 220), 1910: (218, 246)}
# THE KORESPONDADO'S BANDS (Garak, 2026-12-26; the editor asked for the countries to be put right, 02:15). A country's heading stands in the middle of the page, over both
# columns, so each column has half of it («GERM» | «ANUJO»), and the text gives the left column down to its foot, then the right one from the top: a left
# half the reader missed left the country before standing (688 entries of 1909 under Danio, Paris and Lyon among them), and the right column went on
# with the page's last country. So the pages of more than one country are written down here, each read on its scan: (year, PDF page) → the countries in
# the printed order, and in the text's order (how a line begins, which of them begins or goes on there, True where the line is itself an entry, its
# heading lost). A band gone back to takes up the town its left half ended on. The pages not named are of one country, the one in force
KOR_BANDS = {
    (1908, 181): (['Brazilo', 'Ĉilio', 'Kanado', 'Kolombio', 'Kubo'],
        [('| BRAZIL', 0), ('CI', 1), ('KAN', 2), ('KOLO', 3), ('Bousquet', 0, True), ('LO', 1), ('ADO', 2), (')MBIO', 3), ('| KUBA', 4)]),
    (1908, 182): (['Meksiko', 'Peruo', 'Porto-Riko', 'Argentino', 'Novlando', 'Usono', 'Urugvajo', 'Venezuelo', 'Gvatemalo'],
        [('ITI LLIN', 0), ('PE', 1), ('PORTO RI', 2), ('RESPUBLI', 3), ('TERRE', 4), ('1 Mexico', 0, True), ('RUO', 1), ('CO (Puer', 2), ('O ARGENT', 3), ('| FMI IN', 4), ('UNUIGITA', 5), ('au Notar', 4), ('J ŜTATOJ', 5), ('E IDIICG', 6), ('( VENE', 7), ('OVAT', 8), ('UV NY', 6), ('ZUELAO', 7), ('"EMALAO', 8)]),
    (1908, 183): (['Vjetnamio', 'Hindio', 'Ĉinio', 'Japanio', 'Vjetnamio', 'Rusio', 'Turkio', 'Aŭstrio'],
        [('HINDO-ĤI', 0), ('HINI', 1), ('HIN', 2), ('JAPA', 3), ('TONI', 4), ('AZIAR', 5), ('AZLA-FL', 6), ('EUR', 7), ('JJO FRAN', 0), ('JUJO', 1), ('UJO', 2), ('NUJO', 3), ('XINO', 4), ('USUJO', 5), ('JRKUJO', 6), ('| AUDI', 7), ('KRIU', 7)]),
    (1908, 184): (['Aŭstrio', 'Belgio', 'Britio', 'Bulgario'],
        [('BELEC', 1), ('| BRIT', 2), ('ORESPOND', 0), ('UJO', 1), ('UJO', 2), ('DEFTTA', 3)]),
    (1908, 185): (['Danio', 'Francio'],
        [('DAN', 0), ('4 FRAN', 1), ('UJO', 0), ('CUJO', 1)]),
    (1908, 189): (['Francio', 'Germanio', 'Grekio', 'Hispanio', 'Nederlando'],
        [('k-. GERM', 1), ('b GRE', 2), ('HISP', 3), ('HOLA', 4), ('= HOLAND', 0), ('ANUJO', 1), ('KUJO', 2), ('ANUJO', 3), ('NDUJO', 4)]),
    (1908, 190): (['Hungario', 'Italio', 'Norvegio', 'Portugalio', 'Rumanio', 'Rusio', 'Serbio', 'Svedio'],
        [('Debreeze', 0, True), ('HUNGARUJ', 0), ('ITALUJO', 1), ('NORVEGUJ', 2), ('PORTUGAL', 3), ('RUMANUJO', 4), ('RUSUJO', 5), ('SERBUJO', 6), ('SVEDUJO', 7)]),
    (1908, 191): (['Svislando', 'Turkio', 'Aŭstralio', 'Aŭstralio', 'Nov-Zelando'],
        [('SVISTIIO', 0), ('AUTRE', 1), ('EROJ', 0), ('CUJO', 1), ('AUST', 2), ('TASN', 3), ('RALIO', 2), ('TANIA', 3), ('NOVA 2', 4), ('‘ELANDO', 4)]),
    (1908, 192): (['Brazilo', 'Ĉilio', 'Gvatemalo', 'Kubo', 'Meksiko', 'Argentino', 'Usono'],
        [('BRAZILO', 0), ('ĈILO ]', 1), ('h GVATEM', 2), (') KUBO (', 3), ('1 MEKSIK', 4), ('fi ; RES', 5), ('| UNUIGI', 6)]),
    (1909, 198): (['Portugalio', 'Maroko', 'Ganao', 'Senegalo', 'Sud-Afriko', 'Tunizio', 'Brazilo'],
        [('MAI', 0), ('MAR', 1), ('OKCIDENT', 2), ('DEIRA', 0), ('OKUJO', 1), ('li SENEG', 3), ('TRANS', 4), ('TUN', 5), ('VAALO ;', 4), ('«ISTO', 5), ('| BRAZIL', 6)]),
    (1909, 199): (['Brazilo', 'Ĉilio', 'Gvatemalo', 'Kanado', 'Kolombio', 'Indonezio'],
        [('9192 ad ', 1, True), ('GVAT', 2), ('KAN', 3), ('KOL(', 4), ('JA', 5), ('Rodrique', 0, True), ('ILO.', 1), ('EMALAO', 2), ('IADO', 3), ('2JMBIO', 4), ('VA', 5)]),
    (1909, 200): (['Kubo', 'Meksiko', 'Peruo', 'Porto-Riko', 'Argentino', 'Novlando', 'Usono'],
        [('KUBA', 0), ('MEKSI', 1), ('PER', 2), ('PORTO RI', 3), ('RESPUBLI', 4), ('TERRE-~I', 5), ('4 UNUIGI', 6), ('(Cuba).', 0), ('KUJO', 1), ('UO', 2), ('2 (Puert', 3), ('ARGENTIN', 4), ('NEUVE', 5), ('ESTFATOJ', 6)]),
    (1909, 201): (['Usono', 'Urugvajo', 'Venezuelo'],
        [('URUG', 1), ('VENEZ', 2), ('- VENEZU', 0), ('VAJO', 1), ('UELAO', 2)]),
    (1909, 202): (['Vjetnamio', 'Hindio', 'Ĉinio', 'Japanio', 'Irano', 'Vjetnamio', 'Rusio', 'Turkio'],
        [('LE HINDO', 0), ('HINDUJO', 1), ('o ĤINUJO', 2), ('Hi JAPAN', 3), ('L PERSUJ', 4), ('TONKINO', 5), ('MI AZIA ', 6), ('3 AZIA T', 7)]),
    (1909, 203): (['Aŭstrio', 'Belgio'],
        [('à AUSTRI', 0), ('BELG', 1), ('Pel: Boh', 0, True), ('UJO', 1)]),
    (1909, 204): (['Belgio', 'Britio'],
        [('BRI', 1), ('KORESPON', 0), ('TUJO', 1)]),
    (1909, 205): (['Britio', 'Bulgario', 'Danio', 'Francio'],
        [('LTÉE', 1), ('DANI', 2), ('FRANCUJO', 0), ('RUJO', 1), ('JJO', 2), (': FPANCI', 3), ('IVUY NL', 3)]),
    (1909, 214): (['Francio', 'Germanio'],
        [('GERM', 1), ('KORESPON', 0), ('ANUJO', 1)]),
    (1909, 215): (['Germanio', 'Grekio'],
        [('GREK', 1), ('GREKUJO ', 0), ('UJO', 1)]),
    (1909, 216): (['Grekio', 'Hispanio'],
        [('| HISPAN', 1)]),
    (1909, 217): (['Hispanio', 'Nederlando', 'Hungario', 'Italio'],
        [('HOLA', 1), ('HUNG', 2), ('ITAI', 3), ('— ITALUJ', 0), ('NDUJO |', 1), ('ARUJO', 2), ('16711)', 3)]),
    (1909, 218): (['Italio', 'Luksemburgio', 'Norvegio', 'Portugalio', 'Rumanio', 'Rusio'],
        [('LUXEM', 1), ('ORESPOND', 0), ('BOURG', 1), ('Schio (V', 0, True), ('vi „Luxe', 1, True), ('NORV', 2), ('PORTU', 3), ('RUMA', 4), (': RUS', 5), ('EGUJO', 2), ('GALUJO', 3), ('NUJO', 4), ('UJO', 5)]),
    (1909, 219): (['Rusio', 'Serbio', 'Svedio', 'Svislando'],
        [('= SVISUJ', 0), ('SERBUJO ', 1), ('SVE', 2), ('SVI', 3), ('DUJO', 2), ('SUJO', 3)]),
    (1909, 220): (['Svislando', 'Turkio', 'Aŭstralio', 'Aŭstralio', 'Nov-Zelando'],
        [('Saloniqu', 1, True), ('SPINON E', 0), ('KUJO', 1), ('AUST', 2), ('TASM', 3), ('RALIO', 2), ('ANIA', 3), ('# NOVA Z', 4)]),
    (1910, 218): (['Portugalio', 'Maroko', 'Ganao', 'Senegalo', 'Sud-Afriko', 'Tunizio', 'Brazilo'],
        [('MAD', 0), ('MARC', 1), ('OKCIDENT', 2), ('SENE', 3), ('(ORESPON', 0), (') KUJO', 1), ('GALO', 3), ('IMAIND', 4), ('TUN', 5), ('VAALU', 4), ('ISIO', 5), ('À BRAZIL', 6)]),
    (1910, 219): (['Brazilo', 'Ĉilio', 'Gvatemalo'],
        [('ĜI', 1), ('OVAT', 2), ('GVATEMAL', 0), ('LO', 1), ('EMALAO', 2)]),
    (1910, 220): (['Kanado', 'Kolombio', 'Indonezio', 'Kubo', 'Meksiko'],
        [('KA', 0), ('KORESPON', 0), ('AMDION', 1), ('JA', 2), ('KUBC', 3), ('- MEKS', 4), ('La Mesa.', 1, True), ('VA', 2), (') (Cuba)', 3), ('IKUJO', 4)]),
    (1910, 221): (['Meksiko', 'Peruo', 'Porto-Riko', 'Argentino', 'Novlando', 'Usono'],
        [('PER', 1), ('PORTO “R', 2), ('RESPUBLI', 3), ('| TERRE-', 4), ('UNUIGITA', 5), ('UIGITAJ ', 0), ('UO', 1), ('O (Puert', 2), ('ARĜENTIN', 3), ('NEUVE', 4), ('J ŜTATOJ', 5)]),
    (1910, 222): (['Usono', 'Urugvajo', 'Venezuelo', 'Kipro', 'Vjetnamio'],
        [('URUG', 1), ('VENEZ', 2), ('(ORESPON', 0), ('VAJO', 1), ('UELAO', 2), ('ĈIPRO (', 3), ('HINDO-ĤI', 4), ('JO FRANC', 4)]),
    (1910, 223): (['Hindio', 'Ĉinio', 'Filipinoj', 'Japanio', 'Irano', 'Vjetnamio', 'Rusio', 'Turkio'],
        [('HIN', 0), ('HIR', 1), ('FILIPINA', 2), ('JAPA', 3), ('PER', 4), ('TON', 5), ('DUJO', 0), ('xUJO', 1), ('J INSULO', 2), ('„NUJO', 3), ('SUJO', 4), ('KINO', 5), ('ASZPEA “', 6), ('AZIA T', 7), ('gorij Ti', 6, True), ('URKUJO', 7)]),
    (1910, 224): (['Aŭstrio'],
        [('| ATSTRI', 0)]),
    (1910, 225): (['Aŭstrio', 'Belgio'],
        [('BELO', 1), ('BELGUJO ', 0), ('UJO', 1)]),
    (1910, 226): (['Belgio', 'Britio'],
        [('BRIT', 1), ('KORESPON', 0), ('TUJO', 1)]),
    (1910, 227): (['Bulgario', 'Danio', 'Francio'],
        [('DIINO', 0), ('E DAN', 1), ('FRAN', 2), ('Pirdorf ', 0, True), ('UJO', 1), ('CUJO', 2)]),
    (1910, 239): (['Francio', 'Germanio'],
        [('CERM/Z', 1), ('GERMANUJ', 0), ('LINUJO', 1)]),
    (1910, 240): (['Germanio', 'Grekio', 'Hispanio'],
        [('GREK', 1), ('HISPA', 2), ('2JRESPON', 0), ('UJO j', 1), ('NUJO', 2)]),
    (1910, 242): (['Hispanio', 'Nederlando', 'Hungario', 'Italio'],
        [('HOLA', 1), ('HUNG', 2), ('ITAL', 3), ('KORESPON', 0), ('NDUJO 4', 1), ('ARUJO', 2), ('-UJO', 3)]),
    (1910, 243): (['Italio', 'Islando', 'Norvegio', 'Portugalio', 'Rumanio'],
        [('jn ISLAI', 1), ('l NORVE', 2), ('| ; PORT', 3), ('RUMA', 4), ('RUMANUJO', 0), ('NDO ĝ LA', 1), ('GUJO', 2), ('/ALUJO', 3), ('Piatra N', 4, True)]),
    (1910, 244): (['Rusio'],
        [('RU', 0), ('SUJO', 0)]),
    (1910, 245): (['Rusio', 'Serbio', 'Svedio', 'Svislando'],
        [('— SVISUJ', 0), ('SFRRUIO', 1), ('SVE', 2), ('SVI', 3), ('DUJO', 2), ('SU10', 3)]),
    (1910, 246): (['Svislando', 'Turkio', 'Aŭstralio', 'Aŭstralio', 'Nov-Zelando'],
        [('TURI', 1), (':ORESPON', 0), ('KUJO', 1), ('AUDI', 2), ('KALIO', 2), ('RUE LASM', 3), ('NOVA Z', 4), ('ELANDO', 4)]),
}
GRUPANOJ = re.compile(r"Grupanoj", re.I)
# a group's own heading and officers end its members («fondita en Februaro 1903. — S. s., …», «— Pr., …»)
GROUPEND = re.compile(r"\bfondita\b|—\s*(?:Pr|Sek|Kas|S\.\s*s|J\.\s*k)\b|\bPrezidanto\b|\bSekretario\b")
CAPTOWN = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][A-ZÀ-ŽĈĜĤĴŜŬ'’ -]{2,40}?)\s*(?:\((?P<reg>[^()]{1,40})\))?\s*[.,]?\W{0,3}$")
KORTOWN = re.compile(r"^\W{0,3}(?P<town>[A-ZÀ-Ž][\wÀ-ž'’-]*(?:[ -][\wÀ-ž'’-]+){0,4}?)\s*(?:\((?P<reg>[^()]{1,40})\))?\.\s+(?P<rest>[A-ZÀ-Ž].*)$")
KORHEAD = re.compile(r"INTERNACIA|KORESPONDADO")
# THE TOWNS OF THIS LIST (2026-12-26, Garak): some 380 headings were missed, the entries after them left under the town before: the full stop read as a comma or lost
# («Limoges (Hte-Vienne), Elie»), the line above without its own, or print from the back of the page before the name («TimoA Remiremont (Vosges).»). A name with
# a region in brackets is a heading whatever stands before it; one without needs the gazetteer and the alphabet. A person's name with a full stop
# («Lallier.», Paris) is no town (KOR_NOT_TOWN); the few headings the OCR broke are written down (KOR_TOWN_AT)
KORPAR = re.compile(r"^(?P<pre>(?:.{0,12}?[^\w'’-])??)(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’-]*(?:[ -]+[\wÀ-ž'’/-]+){0,5}?(?:, (?:par|apud) [A-Z][\wÀ-ž'’ -]+?)?)\s*[({\[]\s*(?P<reg>[^()\[\]{}]{1,30}?)\s*[)}\]](?:\s*\((?:Gal[a-z]*|[Pp]o[sŝ]to [^)]*)\))?(?P<rest>.*)$")
KORBARE = re.compile(r"^(?P<pre>(?:.{0,10}?[^\w'’-])??)(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’-]+(?:[ -][\wÀ-ž'’-]+){0,3}?)\.\s+(?P<rest>[A-ZÀ-ŽÆŒ/][^\s,.]+\.?,? +[(A-ZÀ-Ž].*)$")
KORPERSON = re.compile(r"^(?!(?:New|Nord|Sud|West|Kap|Bad|Kent|Kiev|Kure|Perm|Penn|Bern|Fife|Pisa|[NSW]\.\s?(?:Virginia|Dakota|Jersey|York|Carolina|Mexico))\b)(?:[FKSBWDP][^\s.-]{0,3}(?:[\s.]+[A-ZÀ-Ž].*)?$|[a-zà-ÿ]|.*\b(?:de|von|van|d['’]|du)$|\W|(?:Vidv|Hermano|Fino|Fire|Sino|Diamantoj|Mercado)|[A-ZÀ-Ž]\.(?:\s?[A-ZÀ-Ž][a-z]{2,})?$)")
KORSCRAP = {"Kiongikaj", "Hot", "Tia", "LAS", "Lao"}
KORLINK = {"de", "du", "des", "la", "le", "les", "sur", "sous", "en", "au", "aux", "y", "i", "u", "a", "par", "apud", "près", "pres", "bei", "nad", "upon", "on", "the", "am", "im", "lez", "near", "ob", "der"}
KORREG = re.compile(r"^(?:via\b|pr\.|prov|ĉe\b|poŝto|l[ow]*[ov]a$|lll|le[sz][ -])")
KOR_NOT_TOWN = {(1908, 186): ["Desombrie.", "Richard.", "Guyard."], (1909, 200): ["Herrera."], (1909, 218): ["Demelre"], (1910, 233): ["Paul."], (1910, 219): ["Linia."], (1910, 220): ["Agramonte. "], (1910, 222): ["Long. Av"], (1910, 229): ["Bassin."], (1910, 226): ["Harding."],
                (1910, 231): ["Lelarge.", "de Nolay (", "Nolay."], (1910, 234): ["Lallier."], (1910, 235): ["Pontoise."], (1908, 184): ["Venise (Ix"], (1909, 204): ["Venise (Ix"], (1910, 225): ["Venise (Ix", "Meyel."],
                (1908, 191): ["Maraichers"], (1909, 220): ["Maraichers"], (1910, 245): ["Maraîchers"], (1909, 198): ["FRIKO"]}
KOR_TOWN_AT = {(1908, 186): [("Mŝcon eg à ", "Mâcon"), ("Grenoble (Isère. ", "Grenoble")], (1909, 208): [("Grenoble (Isère. ", "Grenoble")], (1909, 205): [("Margate. ", "Margate")],
               (1908, 192): [("Santiago de C. ", "Santiago de C.")], (1909, 200): [("Santiago de C. ", "Santiago de C.")], (1910, 242): [("Budapest. ", "Budapest")], (1910, 232): [("Mâcon Seti ", "Mâcon")], (1910, 230): [("Grenoble (Isère. ", "Grenoble")], (1910, 226): [("London, ", "London")]}
KORLEAD = {"le", "la", "les", "los", "las", "el", "st", "ste", "san", "saint", "sainte", "santa", "bad", "new", "de", "rio", "den", "des", "ned", "port", "red"}

def kor_trim(t, country):
    """A town without the scraps read before it: first words that are no words («TimoA», «Hus2», «TE»), a short one only where the gazetteer knows the rest."""
    t = re.sub(r"(?:\s*-)+\s*", "-", re.sub(r"\s+", " ", t.strip(" .,-'’"))); w = t.split(" ")
    for i, x in enumerate(w[1:3], 1):
        if x in ("'", "À", "©", "|", "=") and len(w) > i + 1: w = w[i + 1:]; break
    while len(w) > 1 and (w[0].lower() not in KORLEAD or w[0] in KORSCRAP) and not gz_known(" ".join(w), country) and (len(w[0]) <= 2 or w[0] in KORSCRAP or re.search(r"\d|^.{1,4}[a-z][A-Z]$|^[A-Z]{2,4}$", w[0]) or w[0][0].islower() \
            or len(w[0]) == 3 and gz_known(" ".join(w[1:]), country)): w = w[1:]
    return " ".join(w)

def kor_town(y, p, t, s, cur, town, country, was_gap):
    """(town, region, the entry's text) of a heading in this list, or None."""
    if any(x in s[:24] for x in KOR_NOT_TOWN.get((y, p), ())): return None
    for x, name in KOR_TOWN_AT.get((y, p), ()):
        if x in s[:28] and s.index(x) < 5: return name, "", s[s.index(x) + len(x):]
    ended = cur is None or _ended(cur["text"]) or was_gap
    m = KORPAR.match(s)
    if m and not re.search(r"(?:^|\W)(?:r|av|bd|pl|str)\.\s*$", m["pre"]) and (KORREG.match(m["reg"]) or not KORPERSON.match(m["reg"]) and not re.match(r"\d", m["reg"])) \
            and "," not in m["pre"].strip()[1:]:
        name = kor_trim(m["town"], country)
        if len(re.sub(r"\W", "", name)) >= 3 and all(w[:1].isupper() or w.lower() in KORLINK or "'" in w or "/" in w for w in re.split(r"[ ,]+", name)) and name[0].isupper():
            return name, m["reg"].strip(), m["rest"].lstrip(" .,;:-|=»").rstrip()
    m = KORTOWN.match(t)
    if m and ended and is_town(m["town"].strip(), m["reg"], country) and not re.match(r"[SFKP][^\s.-]{0,3}(?:\s+[A-Z]|$)", m["reg"] or ""): return kor_trim(m["town"], country), (m["reg"] or "").strip(), m["rest"]
    m = KORBARE.match(s)   # (the alphabet: never back to an earlier letter)
    if m and "," not in m["pre"] and gz_known(m["town"], country) and len(m["town"]) >= 4 and (not town or GZ.fold(m["town"])[:1] >= GZ.fold(town)[:1]) \
            and not re.search(r"(?:^|\W)(?:r|av|b|bd|pl|str|de|la|du|des|St|Ste)\.?\s*$", m["pre"]) and not (cur and re.search(r"(?:\b(?:r|av|b|bd|pl|str|de|la|du|des|St|Ste)\.?|-)\s*$", cur["text"])): return m["town"], "", m["rest"]
    return None

def _ended(t):
    return bool(re.search(r"[.)!?]$", MARGIN.sub("", t.rstrip(" ;|]'’\"”"))))

def _add(out, cur, p, n, t, gap, base):
    """An entry begun, or the line run on into the one before: as entries() does, more simply."""
    if cur is not None and not gap and not (ENTRY.match(t) and _ended(cur["text"])):
        cur["text"] = (cur["text"][:-1] + t) if cur["text"].endswith("-") and t[:1].islower() else cur["text"] + " " + t
        return cur
    cur = dict(base, pdf=p, line=n, text=t, doubt=False)
    out.append(cur)
    return cur

def entries_grup(item, a, b):
    """[{pdf, line, country, town, region, text, section}] of 1907's «Grupanoj» sections; the headings read."""
    pages = DX.page_lines(item)
    # each section's group, the last above it as the societies parser reads them: its town the members' own until a
    # town heading says otherwise (half the members had none: those of the group's own town)
    groups = sorted((g["line"], g) for g in DX.entries(pages, [(a, b)], False))
    out, heads, country, town, region, cur, gap, on, sec, gtown = [], [], "", "", "", None, True, False, "inter la grupanoj", ""
    for p in range(a, b + 1):
        for n, l in pages.get(p, []):
            s = l.strip()
            if not s: gap = True; continue
            t = DX.lead(s); was_gap, gap = gap, False
            if RUNHEAD.search(t) or OJ.junk(t): continue
            if GRUPANOJ.search(t):
                g = next((g for ln, g in reversed(groups) if ln < n), None)
                on, region, cur = True, "", None
                town = (g or {}).get("town") or ""
                # only a town the gazetteer knows («Tie» for Warsaw's society, the sample of tag g: Zamenhof «ĉe Tie»)
                if town and not (gz_known(town, country) or town_anywhere(town)): town = ""
                gtown = town
                name = re.sub(r"\s+", " ", (g or {}).get("group") or "").strip(" ,;.|")
                sec = f"inter la grupanoj de {name}" if name else "inter la grupanoj"
                heads.append((p, n, "grupanoj", f"{name or '?'} / {town or '?'}")); continue
            c = re.sub(r"[^A-ZÀ-ŽĈĜĤĴŜŬ -]", "", t).strip()
            if t.upper() == t and len(c.replace(" ", "")) >= 3 and not re.search(r"\d", t):
                new = country_of(c, country)
                if new:
                    if new != country: country = new; heads.append((p, n, "country", new))
                    cur = None; continue
            if not on: continue
            if GROUPEND.search(t): on, cur = False, None; continue
            # a town in capitals, one letter or two misread small («ANvERS (Antverpen).», PDF 160)
            m = re.match(r"^\W{0,3}(?P<town>[A-ZÀ-ŽĈĜĤĴŜŬ][\wÀ-ž'’ -]{2,40}?)\s*(?:\((?P<reg>[^()]{1,40})\))?\s*[.,]?\W{0,3}$", t)
            lt = re.sub(r"[^A-Za-zÀ-ž]", "", m.group("town")) if m else ""
            if m and len(lt) >= 3 and sum(ch.isupper() for ch in lt) >= 0.75 * len(lt) and "," not in m.group("town"):
                town, region, cur = m.group("town").strip(" .,-").title(), (m.group("reg") or "").strip(), None
                # «TIE» («there»): back to the group's own town after a member from elsewhere (Warsaw's society, PDF 311:
                # «ABlumental …, Pinsk (Rusujo).» / «TIE» / «Blumental …, Marszalkowska, 77.»)
                if town.lower() == "tie": town = gtown
                heads.append((p, n, "town", town)); continue
            # … or in small letters with its region, after an entry ended, a town of the gazetteer's («Sèvres (Seine-et-
            # Oise).», PDF 222: Benoit's household kept SENLIS above it; the accuracy check of 2026-11-01)
            mt = TOWNH.match(HEADJUNK.sub(".", MARGIN.sub("", t)))
            if mt and mt.group("reg") is not None and (cur is None or _ended(cur["text"])) and "," not in mt.group("town") \
                    and not re.search(r"\d", t) and is_town(mt.group("town").strip(" ."), mt.group("reg"), country) \
                    and (gz_known(mt.group("town").strip(" ."), country) or REGABBR.fullmatch(mt.group("reg"))):
                town, region, cur = mt.group("town").strip(" .,-"), mt.group("reg").strip(), None
                heads.append((p, n, "town", town)); continue
            cur = _add(out, cur, p, n, t, was_gap, {"country": country, "town": town, "region": region, "section": sec})
    return out, heads

def entries_kor(item, a, b):
    """[{pdf, line, country, town, region, text, section}] of the «Internacia Korespondado» list; the headings read."""
    pages = DX.page_lines(item)
    out, heads, country, town, region, cur, gap, y = [], [], "", "", "", None, True, int(re.search(r"_(19\d\d)", item).group(1))
    for p in range(a, b + 1):
        lands, rows = KOR_BANDS.get((y, p), ([], [])); rows, band, ends = list(rows), 0, {}
        if lands and lands[0] != country: country, town, region, cur = lands[0], "", "", None; heads.append((p, 0, "country", country))
        for n, l in pages.get(p, []):
            s = l.strip()
            if not s: gap = True; continue
            t = DX.lead(s); was_gap, gap = gap, False
            if rows and s.startswith(rows[0][0]):   # a band begins, or its right half
                _w, to, *entry = rows.pop(0); ends[band] = (town, region); band, country, cur = to, lands[to], None; town, region = ends.get(to, ("", ""))
                heads.append((p, n, "country", country))
                if not entry: continue
            if RUNHEAD.search(t) or KORHEAD.search(t) or OJ.junk(t): continue
            c = re.sub(r"[^A-ZÀ-ŽĈĜĤĴŜŬ -]", "", t).strip()
            if t.upper() == t and len(c.replace(" ", "")) >= 3 and not re.search(r"\d", t):
                new = country_of(c, country) if not lands else None   # (the page's bands are written down)
                if new and new != country: country, town, region = new, "", ""; heads.append((p, n, "country", new))
                cur = None; continue
            k = kor_town(y, p, t, s, cur, town, country, was_gap)
            if k:
                town, region = k[:2]
                heads.append((p, n, "town", town + (f" ({region})" if region else "")))
                cur = None if not re.search(r"\w{2}", k[2]) else _add(out, None, p, n, k[2], True, {"country": country, "town": town, "region": region, "section": "en la Internacia Korespondado"})
                continue
            cur = _add(out, cur, p, n, t, was_gap, {"country": country, "town": town, "region": region, "section": "en la Internacia Korespondado"})
        for r in rows: print(f"  a band not found: {y} PDF {p} {r!r}", file=sys.stderr)
    return out, heads

def roster_hits(item, roster="ROSTER-FULL-CROSS-ARC-2026-10-29.txt"):
    """The name search's hits, for a book in another alphabet: every roster label by its search key, accents folded,
    on the book's one page («exact»)."""
    by = collections.defaultdict(dict)
    with open(os.path.join(DX.G, "dowse", roster), encoding="utf-8") as fh:
        for l in fh:
            if l.startswith("#") or not l.strip(): continue
            label, _, key = l.strip().partition(" | ")
            by[DX.norm(key or label)][label] = "exact"
    return {(item, 1): by}

# MALTA PRINTS NO TOWN HEADINGS (DO10 of the build-debt review of 2026-12-17; Miles, the editor 22:5x): its
# members stand in one list under the country, each address ending in the member's town («92, St. Gaetano, Hamrum», «Couv. St.
# Francesco, Rabato», «Banco di Malta, Valetta»), so 161 of run 2026-11-23tj's 595 entries held for no town were Malta's (1906
# PDF 292, 1905 PDF 215, 1904 PDF 163). The town: the last word of the address's last two chunks that is one of the islands'
# towns, as printed
MALTA = {GZ.fold(t) for t in """Valetta Valletta Sliema Hamrum Hamrun Rabato Rabat Misida Msida Zebbug Birkirkara Birchircara
Bircircara Floriana Cospicua Senglea Vittoriosa Qormi Curmi Zeitun Zejtun Mosta Naxxar Attard Lia Lija Balzan Pieta Gzira Tarxien
Paola Zabbar Marsa Dingli Siggiewi Mellieha Notabile Gozo Victoria Luqa Luka Birgu Bormla Isla Kalkara Zurrieq Gharghur Ghaxaq
Marsaxlokk Marsascala Mgarr Mqabba Qrendi Safi Kirkop Gudja Zebbug""".split()}

MALTA_FORM = {}
for _t in """Valetta Valletta Sliema Hamrum Hamrun Rabato Rabat Misida Msida Zebbug Birkirkara Birchircara Bircircara Floriana Cospicua
Senglea Vittoriosa Qormi Curmi Zeitun Zejtun Mosta Naxxar Naxaro Attard Lia Lija Balzan Pieta Gzira Tarxien Paola Zabbar Marsa Dingli
Siggiewi Mellieha Notabile Gozo Victoria Luqa Luka Birgu Bormla Isla Kalkara Zurrieq Gharghur Ghaxaq Marsaxlokk Marsascala Mgarr
Mqabba Qrendi Safi Kirkop Gudja""".split(): MALTA_FORM.setdefault(GZ.fold(_t), _t)
MALTA_FORM.update({GZ.fold("Julian"): "St-Julian", GZ.fold("Cospriena"): "Cospicua"})   # «St-Julian» as printed; the OCR's «Cospriena»
# a street whose town the volumes print beside it, for an address that names the street alone: «79, St Ursola, Valetta» (Bonici,
# 1904-1906) for Bonnici-Mallia's «79, str. St-Ursola»; «Str. Conte Ruggero, Rabato» (Cauchi, 1905-1906) for Bianchi's «conte
# Ruggero, 66». Strada Cristoforo and rue d'Argens are printed with no town: left
MALTA_STREET = {GZ.fold("Ursola"): "Valetta", GZ.fold("Ruggero"): "Rabato"}
MALTA |= set(MALTA_FORM)
# «DOCKYARD, MALTA» IS COSPICUA (DO10 (1); the editor 15:1x, the dockyard's town, though the address prints none):
# nine members, Dillon, Gati, Tortell, Vella, Zahrue, Padovani …; 1904's «Gate E ande Decker Malta» is the Gati Emanuel of
# 1906's «Dockyard Malta»
MALTA_DOCKYARD = True

def _one_off(a, b):
    """Whether a and b are one edit apart (a letter misread, lost or added)."""
    if a == b: return True
    if abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b): a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))

def malta_find(text):
    """The Maltese town an address names, its last (DO10 (1), Garak, 2026-12-19): a word wrapped with a hyphen joined («Ra- E» /
    «bato.», «Ra-» / «ato.»), two pieces read apart joined («Flo riana»), one letter misread («Miside», «Raato», «Voletta») for a
    town of six letters or more, the Italian «Naxaro»; the list's own form. '' if none."""
    t = re.sub(r"(\w)-\s+(?:[^\w\s]{0,2}[A-Z]?[^\w\s]{0,2}\s+)?(?=[a-z])", r"\1", text)
    ws = re.findall(r"[A-Za-zÀ-ž'’]+", t)
    for i in range(len(ws) - 1, -1, -1):
        for w in ((ws[i - 1] + ws[i]) if i else None, ws[i]):
            if not w or not w[:1].isupper(): continue
            f = GZ.fold(w)
            if f in MALTA_FORM: return MALTA_FORM[f]
            if len(f) >= 5:   # (a town of six letters or more: «Maria» of «Gesu Maria» is not Marsa)
                near = [k for k in MALTA_FORM if len(k) >= 6 and _one_off(f, k)]
                if len(near) == 1: return MALTA_FORM[near[0]]
    if MALTA_DOCKYARD and re.search(r"\b(?:Dockyard|Decker)\W+Malta\b", t): return "Cospicua"
    for w in reversed(ws):
        if GZ.fold(w) in MALTA_STREET: return MALTA_STREET[GZ.fold(w)]
    return ""

def malta_town(e, rest, given=""):
    """MALTA PRINTS NO TOWN HEADINGS: the town of the member's own address, then of the name's field where the parse put the
    address there («Calleja (F'"” G) via San Antonio. 3-4. Rabato.», «Tonna (Rev. … Notabile.»)."""
    w = malta_find(" ".join(x for x in rest if x.strip())) or malta_find(given)
    if w: e["town"] = w; return True
    return False

def judge(a, hits, item, e, bparse):
    """(surname, the rest of the name, the chunks, label, verdict, how, candidates) of one entry."""
    sur, given, rest = bparse(e["text"])
    tm = POLTITLE.search(given) if a.book == "pola-1909" else None
    if tm: given, rest = given[:tm.start()].strip(), [given[tm.start():].strip()] + rest
    label, how, cands = "", "", ""
    # a surname that is a particle is no name read («San Antonio», a line of «San Antonio Angel Molina, Juan» cut off)
    if not sur or (a.book == "hispana-1906" and sur.lower() in HPART): verdict = "held: la nomo ne legebla"
    # A WIFE PRINTED BY HER HUSBAND'S NAME («Benoit (S° René)», «Glénat (Sie)», «Caby (S!no)»: Sinjorino; 1907 PDF 222,
    # Mrs Benoit's address went to René BENOIT; the accuracy check of 2026-11-01): never joined to his profile
    elif WIFE.match(given.strip()): verdict = "held: sinjorino (edzino)"
    # a firm, its partners after «et» («Dupuis et Lussier, advokatoj», «Spineux et Cie»: the samples of p and q)
    elif re.match(r"^(?:et|&|kaj|and|und|y|e|u\.)\s", given): verdict = "held: firmao"
    elif not e["town"] and not (a.book == "tutmonda" and e.get("country") == "Malto" and malta_town(e, rest, given)): verdict = "held: sen urbo"
    # a doubtful town bears nothing out (Garcia «borne out» by «Vicente», run t's sample)
    else:
        # (nor the congress's town, which half the roster's profiles name: Boulogne)
        label, verdict, how, cands = join(hits, item, e["pdf"], sur, given, "" if e["doubt"] or e.get("nojointown") else e["town"])
        # two Spanish surnames not a roster name whole: the first, the father's, as the roster names a Spaniard (the
        # first surname alone is common, so only the town bears it out: a forename as common as José proved nothing for
        # GARCIA, the Hispana's run a; and never a particle: «San Antonio …» went to ŜAN)
        if a.book == "hispana-1906" and verdict == "ne en la nomaro" and len(sur.split()) > 1 and sur.split()[0].lower() not in HPART:
            label, verdict, how, cands = join(hits, item, e["pdf"], sur.split()[0], "", e["town"])
            if label and not how.startswith("la urbo"): label, verdict = "", "held: nur la familia nomo"
    return sur, given, rest, label, verdict, how, cands

def books(name, years):
    """[(year, item, key, entries(a, b), (a, b))] of a book, the title its lines name, its folder, its date note."""
    if name == "pola-1909":
        it = "reu-pola-adresaro-1909"
        return ([(1909, it, it, lambda a_, b_: entries_pola(it, a_, b_), (1, 65))], "Adresaro de Polaj Esperantistoj",
                os.path.join(DX.G, "dowse", "pola-adresaro-1909"), "la jaro de la adresaro", parse)
    if name == "ruslanda-1914":
        it = "reu-adresar_ru_1914"
        return ([(1914, it, "reu-adresar-ru-1914", lambda a_, b_: entries_rus(os.path.join(DX.G, "sources", "born-digital-text", it + ".txt")), (1, 1))],
                "Ruslanda Adresaro", os.path.join(DX.G, "dowse", "ruslanda-adresaro-1914"), "la jaro de la adresaro", parse)
    if name == "teka-1909-1910":
        return ([(1909, "ANNO_e7i_19090005", "teka-jarlibro-1909-anno-0005", lambda a_, b_: entries_teka("ANNO_e7i_19090005", a_, b_, 1909), (1, 97)),
                 (1910, "ANNO_e7i_19100005", "teka-jarlibro-1910-anno-0005", lambda a_, b_: entries_teka("ANNO_e7i_19100005", a_, b_, 1910), (1, 83))],
                "Jarlibro de Tutmonda Esperantista Kuracista Asocio", os.path.join(DX.G, "dowse", "teka-jarlibro"), "la jaro de la jarlibro", parse)
    if name == "boulogne-1905":
        it = "Adresaro de la kongresanoj en Boulogne-sur-Mer 1905"
        return ([(1905, it, "adresaro-de-la-kongresanoj-en-boulogne-sur-mer-1905", lambda a_, b_: entries_boul(it, a_, b_), (9, 29))],
                "Adresaro de la kongresanoj en Boulogne-sur-Mer", os.path.join(DX.G, "dowse", "boulogne-kongresanoj-1905"), "la jaro de la adresaro", parse)
    if name == "kausch-1901":
        it = "kausch_lised_vpanas_1901"
        return ([(1901, it, "kausch-lised-vpanas-1901", lambda a_, b_: entries_kausch(it, a_, b_), (2, 162))], "Lised Volapükanas Tala",
                os.path.join(DX.G, "dowse", "volapuk-pamphlets-1887-1901"), "la jaro de la listo", parse_kausch)
    if name == "temerov":
        first = {"julanas": 1891, "tidanas": 1881, "tidalas": 1887, "profasoranas": 1887, "xamanas": 1887, "klubas": 1882}
        return ([(first[w], f"temerov-lised-{w}", f"temerov-lised-{w}",
                  (lambda w_: lambda a_, b_: entries_temerov(f"temerov-lised-{w_}", os.path.join(DX.G, "sources", "born-digital-text", f"temerov-lised-{w_}.txt"), w_))(w), (1, 1))
                 for w in TLISTS], "Lised Volapükanas (Temerov)", os.path.join(DX.G, "dowse", "temerov-lised-volapuka"),
                "la dato de la diplomo aŭ de la fondo de la klubo laŭ la listo", parse_temerov)
    if name == "annuaire-1901":
        it = "Annuaire"
        return ([(1901, it, "annuaire", lambda a_, b_: entries_annu(it, a_, b_), (34, 85))], "Annuaire de la Société pour la propagation de l'Esperanto",
                os.path.join(DX.G, "dowse", "annuaire-1901"), "la jaro de la jarlibro", parse)
    if name == "hispana-1906":
        it = "HispanaJarlibro.1906"
        return ([(1906, it, "hispanajarlibro-1906", lambda a_, b_: entries_hisp(it, a_, b_), (33, 76))], "Hispana Jarlibro",
                os.path.join(DX.G, "dowse", "hispana-jarlibro-1906"), "la jaro de la jarlibro", parse_hisp)
    if name in ("tutmonda-grupanoj-1907", "tutmonda-korespondado"):
        runs, fn = (GRUP_RUNS, entries_grup) if name == "tutmonda-grupanoj-1907" else (KOR_RUNS, entries_kor)
        ys = [y for y in years if y in runs] or sorted(runs)
        return ([(y, DX.ITEM.format(y=y), DX.KEY.format(y=y), (lambda it: lambda a_, b_: fn(it, a_, b_))(DX.ITEM.format(y=y)), runs[y])
                 for y in ys], "Tutmonda Jarlibro Esperantista", DEST, "la jaro de la jarlibro", parse)
    return ([(y, DX.ITEM.format(y=y), DX.KEY.format(y=y), (lambda it: lambda a_, b_: entries(it, a_, b_))(DX.ITEM.format(y=y)), RUNS[y])
             for y in years], "Tutmonda Jarlibro Esperantista", DEST, "la jaro de la jarlibro", parse)

TITLECHUNK = re.compile(r"^(?:D-?r[oa]?|Dr|Dre|Prof|M-bro|Membro|stud)\b\.?")
STUDYRUN = re.compile(r"^(stud\.?(?:\s+(?:de|d['’])\s*[a-zà-žĉĝĥĵŝŭ]+)?)\s+([A-ZÀ-Ž]\S*.*\d.*)$")

MARKED = re.compile(r"\*\*\(([^)]{1,40})\)\*\*|^- \$\$\$ [^$]+\$\$\$ \(([^)]{1,60})\)")

def subject_forenames(label, firsts):
    """Of the forenames (folded) claiming a profile whose heading has none, the first three letters of the one the
    profile prints before its surname, in lines marking no other person, at least 3 times more than it marks it as
    another person's, where every other forename's score is at most a third of it (Leon ↔ Leono, Ludwik ↔ Ludoviko by
    their first three letters; RUIZ's Ramón 5 against Luis 2 stays held, a profile of two men)."""
    head, t, _hp = DX.profile(label)
    sur = GZ.fold(head)
    marks, plain = collections.Counter(), collections.Counter()
    for l in t.split("\n"):
        if not l.startswith("- $$$"): continue
        ms = [m.group(1) or m.group(2) for m in MARKED.finditer(l)]
        for s in ms:
            w = re.match(r"[A-Za-zÀ-ž]{3,}", s)
            if w: marks[GZ.fold(w.group(0))[:3]] += 1
        if ms: continue
        for m in re.finditer(r"\b([A-ZÀ-Ž][a-zà-ž]{2,})\s+(?:[A-Z]\.\s*)*([A-ZÀ-Ž][\wÀ-ž'’-]+)", l):
            if GZ.fold(m.group(2)) == sur: plain[GZ.fold(m.group(1))[:3]] += 1
    score = {f[:3]: plain[f[:3]] - marks[f[:3]] for f in firsts}
    best = max(score, key=score.get)
    if score[best] < 3 or any(s * 3 > score[best] for f, s in score.items() if f != best): return set()
    return {best}

def given_matches(given, pref):
    """Whether an entry's first forename or initial is the profile's own (pref: its first three letters, folded)."""
    w = re.match(r"\s*([A-ZÀ-Ž][a-zà-ž]*)(\.?)", given)
    if not w: return False
    f = GZ.fold(w.group(1))
    # an initial or abbreviation with its period («E.», «Fr.», «Alf.») by its own letters; a forename by its first three; a
    # letter or two without a period is a title misread («F'” Guillermina», «Fi», «Se»: a Miss, a Mrs), never a match
    if w.group(2): return pref.startswith(f[:3])
    return len(f) >= 3 and f[:3] == pref

_SUBJ_INIT = {}
def subject_initial(label):
    """The first three letters (folded) of the forename a profile prints before its surname, in lines marking no other
    person and not from the Tutmonda Jarlibro itself, at least 3 times and at least 3 times more than any other forename
    (Edmond, Edmondo, Edmund one: «edm»); '' if none (see the namesakes in one town, extract)."""
    if label in _SUBJ_INIT: return _SUBJ_INIT[label]
    head, t, _hp = DX.profile(label)
    sur = GZ.fold(head or "")
    n = collections.Counter()
    for l in t.split("\n"):
        if not l.startswith("- $$$") or "tutmonda-jarlibro-esperantista" in l or MARKED.search(l): continue
        for m in re.finditer(r"\b([A-ZÀ-Ž][a-zà-ž]{2,})\s+(?:[A-Z]\.\s*)*([A-ZÀ-Ž][\wÀ-ž'’-]+)", l):
            if GZ.fold(m.group(2)) == sur and GZ.fold(m.group(1)) not in ("sro", "sino", "fino", "doktoro", "profesoro", "kamarado"): n[GZ.fold(m.group(1))[:3]] += 1
    best = n.most_common(1)[0] if n else ("", 0)
    r = best[0] if best[1] >= 3 and all(c * 3 <= best[1] for k, c in n.items() if k != best[0]) else ""
    _SUBJ_INIT[label] = r
    return r

def extract(a):
    years =[int(y) for y in a.years.split(",")] if a.years else sorted(RUNS)
    vols, title, dest, datenote, bparse = books(a.book, years)
    if a.show:
        for y, item, key, ent, rng in vols:
            es, heads = ent(a.show, a.show)
            for p, n, k, h in heads: print(f"{y} PDF {p} l. {n} · {k}: {h}")
            for e in es:
                sur, given, rest = bparse(e["text"])
                print(f"{y} PDF {e['pdf']} l. {e['line']} · {e['country']} / {e['town']} · «{sur}» «{given}» · {rest} [{e['text'][:70]}]")
        return
    if a.countries:
        for y, item, key, ent, rng in vols:
            _es, heads = ent(*rng)
            for i, (p, n, k, h) in enumerate(heads):
                # a town heading in capitals is a country's misread
                if k != "country" and not (h.upper() == h and len(re.sub(r"\W", "", h)) >= 3): continue
                after = [x[3] for x in heads[i + 1:] if x[2] == "town"][:3]
                print(f"{y} PDF {p} l. {n} · {h} → " + " | ".join(after))
        return
    if a.towns:
        for y, item, key, ent, rng in vols:
            es, heads = ent(*rng)
            under = collections.Counter((e["line"] > 0) and (e["country"], e["town"]) for e in es)
            for p, n, k, h in heads:
                if k != "town" or len(h.split()) != 1: continue
                cs = [c for (c, t) in under if t == h] or [""]
                known = gz_known(h, cs[0])
                print(f"{y}\tPDF {p}\tl. {n}\t{'known' if known else 'unknown'}\t{'period' if RAW.get((y, n), '').rstrip().endswith('.') else 'no-period'}\t{h}\t{RAW.get((y, n), '')}")
        return
    if not ((a.hits or a.book in ("ruslanda-1914", "temerov")) and a.tag): sys.exit("--hits and --tag are needed")
    # (--outdir: the three files written there instead, a test of the tool itself; 2026-11-01)
    outs = {k: os.path.join(a.outdir or dest, f) for k, f in (("ret", f"facts-return-{a.tag}-members.md"), ("tsv", f"members-{a.tag}.tsv"), ("rev", f"MEMBERS-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    # (a book in another alphabet: the roster looked up directly, see roster_hits)
    hits = roster_hits(vols[0][1]) if a.book == "ruslanda-1914" else {} if a.book == "temerov" else OJ.load_hits(a.hits, [v[1] for v in vols])
    # (Temerov's typed lists: the newest roster's labels by their keys, for each list's one «page»)
    if a.book == "temerov":
        hits = {}
        for v in vols: hits.update(roster_hits(v[1], ROSTER_NEWEST))
    rows, lines, allheads, cnt = [], [], [], collections.Counter()
    read = []
    for y, item, key, ent, rng in vols:
        es, heads = ent(*rng)
        read.append((y, item, key, es))
        allheads += [(y,) + h for h in heads]
        cnt["towns"] += sum(1 for h in heads if h[2] == "town")
        DX.SELF_KEY = key   # this volume's own tool lines bear nothing out (directory-extract.py borne_out, 2026-11-01)
        for e in es: e["j"] = judge(a, hits, item, e, bparse)
    # NAMESAKES IN ONE TOWN: entries of different forenames joined to one profile in one town by the town alone are held,
    # all of them (2026-10-31, the Hispana: «Gimeno, R. P. Vicente», «Gimeno Puchades, Miguel», «Gimeno Ventura, Felipe»
    # all went to GIMENO by Valencia)
    # (in one volume: across volumes the same person's forename is printed «H.» one year and «Henri» the next)
    byk = collections.defaultdict(set)
    for y, _i, _k, es in read:
        for e in es:
            sur, given, rest, label, verdict, how, cands = e["j"]
            if label and how.startswith("la urbo"): byk[(y, label, e["town"])].add(bare(given) or "?")
    clash = {k for k, gs in byk.items() if len(gs) > 1}
    # … BUT THE ONE WHOSE INITIAL IS THE PROFILE'S OWN keeps the join (Ezri 2026-11-15 23:4x, the editor, to test
    # it): «Privat Alf.» and «Privat E.», 10, r. de Florissant, Geneva, 1905 and 1906, both held, though PRIVAT is Edmond's
    # profile. The profile's own forename read as the volume rule reads it (subject_initial: the forename printed before
    # the surname in its lines, the yearbook's own lines left out, so a run cannot bear itself out); only a plain initial
    # or forename can keep it, never one with a bracket («(Fi A.)», «Larsson Aa. Anna)», a Miss misread), an initial by its
    # letter, a forename by its first three letters (Anna is not LARSSON's Adolf), and only where exactly one entry of the
    # clash matches
    keep = set()
    for k in (() if os.environ.get("JM_NO_KEEP") else clash):   # (JM_NO_KEEP: the rule off, for a baseline)
        pref = subject_initial(k[1])
        if not pref: continue
        own = [e for y, _i, _k, es in read if y == k[0] for e in es
               if e["j"][3] == k[1] and e["town"] == k[2] and e["j"][5].startswith("la urbo")
               and not re.search(r"[()]", e["j"][1]) and given_matches(e["j"][1], pref)]
        if len(own) == 1: keep.add(id(own[0]))
    # ONE PROFILE, SEVERAL FORENAMES IN ONE VOLUME, by any evidence (T.E.K.A. 1909: Ludwik, Leon, Aleksander and Henryk
    # Zamenhof all joined to ZAMENHOF, Ludwik's profile naming his brothers): only the entry whose forename stands in the
    # profile's own heading keeps the join, where exactly one does; else all are held
    byl = collections.defaultdict(list)
    for y, _i, _k, es in read:
        for e in es:
            sur, given, rest, label, verdict, how, cands = e["j"]
            # (Kausch prints initials only: there two initials on one profile count as two forenames, A. Koller of Leitmeritz and
            # H. Koller, a woman, of Herisau both joined to KOLLER, 2026-11-17)
            if label and (re.match(r"[A-ZÀ-Ž][a-zà-ž]{2,}", given.strip("( ")) or (a.book == "kausch-1901" and re.match(r"[A-ZÀ-Ž]\.", given.strip()))):
                byl[(y, label)].append(e)
    for (y, label), group in byl.items():
        firsts = {GZ.fold(re.match(r"[\wÀ-ž'’-]+", e["j"][1].strip("( ")).group(0)) for e in group}
        if len(firsts) < 2: continue
        head = GZ.fold(DX.profile(label)[0] or "")
        own = [e for e in group if re.search(r"\b" + re.escape(GZ.fold(re.match(r"[\wÀ-ž'’-]+", e["j"][1].strip("( ")).group(0))) + r"\b", head)]
        # a heading with no forename (ZAMENHOF): the subject's forename is the one the profile prints before the surname
        # unmarked more often than it marks it as another person's («**(Leono)**»); 2026-10-31, item 7: Ludwik 98 against
        # 19, Leon 117 against 293, Aleksander 4 against 8, Henryk 0 (counting forenames alone gave Leon the join)
        if not own and len(head.split()) == 1:
            subj = subject_forenames(label, firsts)
            if len(subj) == 1: own = [e for e in group if GZ.fold(re.match(r"[\wÀ-ž'’-]+", e["j"][1].strip("( ")).group(0))[:3] in subj]
        for e in group:
            if not (len(own) == 1 and e is own[0]):
                j = list(e["j"]); j[3], j[4] = "", "held: samnomuloj en la volumo"; e["j"] = tuple(j)
    for y, item, key, es in read:
        for e in es:
            cnt["entries"] += 1
            sur, given, rest, label, verdict, how, cands = e["j"]
            if label and how.startswith("la urbo") and (y, label, e["town"]) in clash and id(e) not in keep: label, verdict = "", "held: samnomuloj en la urbo"
            cnt[verdict] += 1
            rows.append([y, e["pdf"], e["line"], e["country"], e["town"], sur, given, " | ".join(rest), cands, verdict])
            if not label: continue
            head, _t, hp = DX.profile(label)
            # a double surname joined whole: its second word is the surname's, not the forename's («Castillo Munoz»)
            nxt = re.match(r"[A-ZÀ-Ž][\wÀ-ž'’-]+", given.strip("( "))
            if nxt and bare(label) == bare(sur + nxt.group(0)) and bare(label) != bare(sur):
                sur, given = f"{sur} {nxt.group(0)}", given.replace(nxt.group(0), "", 1).strip()
            loc =f"{key}, PDF {e['pdf']}, l. {e['line']}"
            # (the anchor as printed: the Russian book's Cyrillic, not its transliteration)
            aw = e.get("orig", e["text"]).split()[:12]
            anc = " ".join(aw + ["⟨fino⟩"] * max(0, 6 - len(aw)))
            thin = how.startswith("la inicialoj") and len(how.split()) == 3
            tk, tshown, tnote = town_key(e["town"], e["country"], e["region"])
            # a doubtful town (see entries): no residence, no «ĉe», the doubt named
            if e["doubt"]: tnote = f"; ⟦la urbo ne certa: la kaplinio «{e['town']}», urbo nek de la loknomaro nek de eo.wikipedia⟧"; cnt["doubtful town"] += 1
            if e["doubt"] and a.book == "kausch-1901": tnote = "; ⟦la urbo ne legita: neniu vorto de la ero estas urbo de la loknomaro en ĝia lando⟧"
            if e["doubt"] and a.book == "temerov":
                tnote = ("; ⟦la loko estas tiu de la klubo, ne la loĝejo⟧" if e.get("nojointown")
                         else "; ⟦la urbo ne legita: neniu fino de la vico estas loko de la loknomaro en ĝia lando⟧")
            if e.get("woman"): tnote += "; ⟦«vofül» en la listo: virino⟧"
            conf =f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦{datenote}⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧{tnote})"
            shown = DX.clean_name(f"{sur}, {given}" if re.fullmatch(r"(?:[A-ZÀ-Ž][a-zà-ž]{0,2}\.\s*-?){1,3}", given) else f"{given} {sur}".strip()) or sur
            # (and the OCR's square brackets, «[ Dasqué P. Butel», «[Fo Renou»: a bracket after « · » opens the themes, so
            # the format check took four lines of 2026-10-31o for malformed; 2026-11-01)
            shown = re.sub(r"[()\[\]\"“”»«°'’]", "", shown).replace("  ", " ").strip()
            # a misread title before the forename left off («Fire M. Bernard», F^ino), and an initial's period restored
            # («L Dubost», «O. J Stenborg»: clean_name strips the last period)
            # (and in small letters: «fino Guérin», run p's sample; the title's own shapes only, so «Fred» stays)
            shown = re.sub(r"^(?:[Ff](?:ino|ine|ire|in|ie|i|e|o|0|uo|ue)?|Fi\S{0,2}|Siw|Sino|Simo|Siuo|S-ro|S-ino|So|Si|Sin|D|Dre|Dro|Pro|Pio|Mme|Mlle|Mrs|Miss)\s+(?=[A-ZÀ-Ž])", "", shown)
            # («Mlle», «Mme» inside the name, after the forename: «Germaine Mlle Dupont», Boulogne)
            shown = re.sub(r"\s+(?:Mlle|Mme|Mlles|Mmes)\b\.?", "", shown)
            shown = re.sub(r"\b([A-ZÀ-Ž])(?=\s+[A-ZÀ-Ž])", r"\1.", shown)
            if e.get("suffix"): shown += f" {e['suffix']}"
            # Temerov's lists: the entry's own lines, dated by its diploma or its club's founding; the residence at the
            # diploma's date where the town is read (never a club's town: a member's home is not printed)
            if a.book == "temerov":
                for kind, sent, th, *dt in e["extra"]:
                    lines.append(f"- $$$ {hp} **{dt[0] if dt else e['date']}** · {{{kind}}} · {shown} {sent} · {anc} · {loc} · {th} · {conf}")
                if not e["doubt"] and not e.get("nojointown"):
                    lines.append(f"- $$$ {hp} **{e['date']}** · {{loĝado: {tk}}} · {shown} loĝas en {tshown}, laŭ la *{e['title']}* de Temerov. · {anc} · {loc} · [BIO] · {conf}")
                continue
            # a committee's officer: the office alone, as directory-extract.py writes the Tutmonda's
            if e.get("office"):
                cnt["officers"] += 1
                lines.append(f"- $$$ {hp} **{y}** · {{ofico: {e['office']}, {e['body']}}} · {shown} estas {e['office']} de la {e['body']}. · {anc} · {loc} · [G] · {conf}")
                continue
            at = "" if e["doubt"] else f", ĉe {tshown}"
            sec = e.get("section", "")
            lines.append(f"- $$$ {hp} **{y}** · {{aperoj: {title} {y}{', ' + sec if sec else ''}}} · {shown} aperas en la *{title}* de {y}{' ' + sec if sec else ''}{at}. · {anc} · {loc} · {'[V]' if a.book == 'kausch-1901' else '[G]'} · {conf}")
            # the Annuaire's category, by the book's own key, and the I.K.E.'s number
            if e.get("cat"):
                lines.append(f"- $$$ {hp} **{y}** · {{aliĝo: Société pour la propagation de l'Esperanto, kiel {e['cat']}}} · {shown} estas {e['cat']} de la Société pour la propagation de l'Esperanto. · {anc} · {loc} · [G] · {conf}")
            if e.get("ike"):
                lines.append(f"- $$$ {hp} **{y}** · {{aliĝo: Internacia Korespondado Esperanta, n-ro {e['ike']}}} · {shown} estas ano de la Internacia Korespondado Esperanta (n-ro {e['ike']}). · {anc} · {loc} · [G] · {conf}")
            # T.E.K.A.'s membership; Boulogne's congress
            if e.get("aligo"):
                lines.append(f"- $$$ {hp} **{y}** · {{aliĝo: {e['aligo']}}} · {shown} estas ano de la {e['aligo']}. · {anc} · {loc} · [G] · {conf}")
            # Kausch 1901: the book's own key «1»/«2», a Volapük teacher's title
            if e.get("vpa"):
                lines.append(f"- $$$ {hp} **{y}** · {{studo: Volapuko, la titolo «{e['vpa']}»}} · {shown} havas la titolon «{e['vpa']}» de Volapuko laŭ la listo de Kausch (la ŝlosilo de la libro: «1 : profesan — 2 : profesal»). · {anc} · {loc} · [V] · {conf}")
            if e.get("kongreso"):
                lines.append(f"- $$$ {hp} **{y}** · {{kongreso: {e['kongreso']}}} · {shown} estis kongresano en {e['kongreso'].replace(' 1905', '')} en 1905. · {anc} · {loc} · [G] · {conf}")
            # A TITLE OR A STUDY BEFORE THE ADDRESS («D-ro, Grzybowska 15», «D-ro med. Priv Docento de Krakova Universitato,
            # str. Wielopole 8», «stud. de ĥemio Platterstr. 88», the Polish Adresaro; the accuracy check of 2026-11-01): a
            # title or a membership without a figure no part of the address; a study run into the street split from it
            rest = [x for r in rest for x in ((lambda m: [m.group(1), m.group(2)] if m else [r])(STUDYRUN.match(r.strip())))]
            occ = [r.strip(" .;:") for r in rest if OJ.occupation(r)]
            # (a house number of one figure kept, as in oficiala-jarlibro-extract.py: the check of 2026-11-01, its lines 10, 21)
            addr = [r for r in rest if not OJ.occupation(r) and not DX.DEGREE.match(r.strip())
                    and (len(re.sub(r"[^A-Za-zÀ-ž0-9]", "", r)) >= 2 or re.fullmatch(r"\s*\d\s*", r))
                    and not (TITLECHUNK.match(r.strip()) and not re.search(r"\d", r))]
            # … and an occupation in the book's own language before the address no part of it («Estudiante, calle …»,
            # «avocat, 12, r. …»: the Hispana's and the Annuaire's residence lines; the accuracy check of 2026-11-01): the
            # chunks before the first with a figure or a street's word, of three words at most or in small letters, left off;
            # a bare house number with no street after it follows its street («…, Ateneo de Madrid, Canillas, 4.»: Andreu,
            # the Annuaire), the street in capitals before it; not «architecte, 55, rue des Drapiers», «ingénieur, 12, quai …»
            first = next((i for i, r in enumerate(addr) if re.search(r"\d", r) or DX.ADDR.search(r)), None)
            if (first and re.fullmatch(r"\s*\d+\s*\.?\s*", addr[first]) and addr[first - 1].strip()[:1].isupper()
                    and not (first + 1 < len(addr) and (DX.ADDR.search(addr[first + 1]) or addr[first + 1].strip()[:1].islower())
                             and not re.match(r"\s*(?:pral|izq|der|dcha|bajo|entlo|piso)\b", addr[first + 1]))):   # «Bolsa, 6, pral.»
                first -= 1
            if first: addr = [r for i, r in enumerate(addr) if i >= first or (len(r.split()) > 3 and not r.strip()[:1].islower())]
            # (a figure alone no address: «Bousquet, helpanta profesoro ĉe la liceo, 2,», its street on a line not joined)
            # (the OCR's junk at the address's end and a stray letter before its number: «6, r. Caraman. ].», «i 132, Bd
            # Montparnasse. .y.»: the re-check of 2026-11-01c, lines 1 and 29)
            addr = [re.sub(r"^[a-z]\s+(?=\d)", "", r) for r in addr]
            if addr: addr[-1] = re.sub(r"(?:\s+(?:[\]\[|}{)(]+\.?|\.?[a-z]\.?|\.\w{1,2}\.))+\s*$", "", addr[-1])
            where = (f", {', '.join(addr).strip(' .;:|[')}" if addr and any(re.search(r"\d", r) or DX.ADDR.search(r) for r in addr)
                     and re.search(r"[A-Za-zÀ-ž]{3}|\bP\.\s?O\.\s?B\b", " ".join(addr)) else "")   # «Kamloops, P. O. B., 185»
            # (a congress-goer's hotel is no residence)
            if not e["doubt"] and not e.get("nojointown"):
                lines.append(f"- $$$ {hp} **{y}** · {{loĝado: {tk}}} · {shown} loĝas en {tshown}{where}. · {anc} · {loc} · [?] · {conf}")
            for o in occ:
                lines.append(f"- $$$ {hp} **{y}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    if a.outdir: os.makedirs(a.outdir, exist_ok=True)
    elif a.book == "temerov": os.makedirs(dest, exist_ok=True)
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "country", "town", "surname", "the rest of the name", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        src = f"the name search {os.path.basename(a.hits)}" if a.hits else "the roster's labels looked up directly (another alphabet: the surnames transliterated)"
        fh.write(f"# Return: facts-return-{a.tag}-members.md\n\n`[Written by tools/jarlibro-members.py extract, {a.tag}, from {src}: the members by town of the {title}, {', '.join(str(v[0]) for v in vols)}, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The members by town of the *{title}*, read by tool ({a.tag})\n\n`[GENERATED by tools/jarlibro-members.py extract. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry parsed: `{os.path.basename(outs['tsv'])}`; the lines: `{os.path.basename(outs['ret'])}`.\n\n")
        fh.write(f"## The headings read: {len(allheads)}\n\n" + "".join(f"- {y}, PDF {p}, l. {n} · {k}: {h}\n" for y, p, n, k, h in allheads))
        fh.write(f"\n## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4] or '?'} ({r[3]}) · «{r[5]} {r[6]}» · {r[8]} · {r[9]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

# an entry's first line: the OCR's mark (the «véra esperantisto» asterisk from 1906, read «*», «“», «”» …), a surname,
# then initials, a forename or a title in brackets, then a comma: «Dubois G., 21, r. Beaubourg.», «Dumas (Fi° Louise), 6, …»
ENTRY = re.compile(r"^[\W\d]{0,3}\s*[A-ZÀ-Ž][\wÀ-ž'’-]+(?:[ -](?:de |van |von |la |le |du |da |di |del )?[A-ZÀ-Ž][\wÀ-ž'’-]+)?"
                   r"\s*(?:\([^)]{1,40}\)|(?:[A-ZÀ-Ž][a-zà-ž]{0,2}\.\s*){1,3}|[A-ZÀ-Ž][a-zà-ž]+(?:[ -][A-ZÀ-Ž][a-zà-ž]+)?)?\s*,")

def inspect(years):
    for y in years:
        pages = DX.page_lines(DX.ITEM.format(y=y))
        soc = {p for a, b in DX.PARTS[y] for p in range(a, b + 1)}
        counts = {p: sum(1 for n, t in ls if ENTRY.match(t.strip())) for p, ls in pages.items() if p not in soc}
        runs, cur = [], None
        for p in sorted(counts):
            if counts[p] >= 8:
                if cur and p == cur[1] + 1: cur[1] = p; cur[2] += counts[p]
                else: cur = [p, p, counts[p]]; runs.append(cur)
        print(f"## {y}: {len(pages)} pages; member runs (8 entries a page or more): "
              + ", ".join(f"PDF {a}–{b} ({n})" for a, b, n in runs))
        for a, b, n in runs:
            heads = []
            for p in range(a, b + 1):
                for m, t in pages.get(p, []):
                    c = DX.lead(t.strip()).strip(" .,:;|—-")
                    if c and not ENTRY.match(t.strip()) and len(c.split()) <= 3 and len(re.sub(r"\W", "", c)) >= 3 \
                            and (c.isupper() or re.match(r"^[A-ZÀ-Ž][a-zà-ž'’-]+(?:[ -][A-ZÀ-Ž]?[a-zà-ž'’-]+){0,2}\.?$", c)) \
                            and not re.search(r"\d", c):
                        heads.append(f"{p}:{c}")
            print(f"   PDF {a}–{b}: {len(heads)} heading candidates; first 40: " + " | ".join(heads[:40]))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["inspect", "extract"]); ap.add_argument("--years")
    ap.add_argument("--book", default="tutmonda", choices=["tutmonda", "tutmonda-grupanoj-1907", "tutmonda-korespondado", "pola-1909", "hispana-1906", "annuaire-1901", "teka-1909-1910", "boulogne-1905", "ruslanda-1914", "kausch-1901", "temerov"], help="extract: the Tutmonda's members 1904–1907 (the default), the Polish address book 1909, or the Hispana Jarlibro 1906")
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--outdir", help="extract --write: write the three files here instead (a test of the tool itself)")
    ap.add_argument("--show", type=int, help="extract: print the headings and entries of this PDF page of each year, and stop")
    ap.add_argument("--towns", action="store_true", help="extract: print each one-word town heading, whether the gazetteer knows it and whether it ends in a period, and stop")
    ap.add_argument("--countries", action="store_true", help="extract: print each country heading with the first three towns after it, and stop")
    a = ap.parse_args()
    if a.mode == "inspect": inspect([int(y) for y in (a.years or ",".join(map(str, DX.PARTS))).split(",")])
    if a.mode == "extract":
        a.years = a.years or ",".join(map(str, RUNS))
        extract(a)

if __name__ == "__main__":
    main()
