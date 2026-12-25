#!/usr/bin/env python3
r"""ocr-item-table — which title, volume, year, issue and date each corpus file is (the item table).

    tools/ocr-item-table.py --pdfs <full PDF list> --out <geniza>/OCR-ITEM-TABLE-<date>.tsv

WHY (a proposal on citable hits, «The item table»: an internal record, 2026-10-08, not published; approved by the
editor 2026-10-08 10:5x). A dowse hit names only the file and the PDF page; a citation needs title, volume, year, issue
and printed page. This is the first half (the file → issue); the page map is the second. The table is also to be
shared with Kapis of BitArkivo as a finding tool, keyed by the BPEAPE number (the editor ruled that the finding tool
needs the BPEAPE id).

WHAT IT TAKES FROM A FILE'S NAME, and only what the name makes certain:
  A  the structured names (BitArkivo / archive.org style): Title_YYYY[_YYYY][_vNN|_jNN][_nNNN[-NNN…]][_mon[-mon][DD]]
     → year, volume (v = volume, j = jaro), issue, month(s), day.            e.g. AmerikaEsperantisto_1910_v08_n03_okt
  D  a date in the name: Title_YYYYMMDD                                       e.g. MezhdunarodnyjJazyk_19260315
  B  the dotted names: Title.YYYY[.label]: the year; the label is kept AS FILED, because in some titles it is the
     month (LEsperantiste.1907.5 = May 1907) and in others the issue number (KatalunaEsperantisto.1916.69-70), and
     the name alone does not say which. A title's meaning is entered in DOTTED only once checked; until then the
     row says «label as filed».
  N  ANNO's names: ANNO_<code>_<year><4 digits>: the year, the digits as filed, the title code.
  Y  a four-digit year anywhere (books and one-offs); the rest of the name after it kept as filed.
  Second copies («.N»): the COPIES list, or flagged for checking.
  -  nothing.
Titles are grouped by `ocr-page-sequence.py`'s own `title_of()`, so the table and the page map agree on what a
title is. Display titles, BPEAPE numbers and origins come from checked lists and fetch records; pagination and the first page
of text from the page map (ocr/runs/OCR-PAGE-MAP.tsv); a column is left empty, never guessed, where none says.

WRITE-SET: --out only: the fixed name geniza/OCR-ITEM-TABLE.tsv, replaced only when the current version is committed
(tools/ocr_replace_guard.py; approved by the editor, 2026-10-08), after a difference report, losses first.
--assign-keys writes ONLY geniza/OCR-ITEM-KEYS.tsv, by appending rows (never rewriting one); --keys-preview writes nothing.

KEYS AND CITATIONS (2026-10-16, an assistant's request, approved by the editor): the columns «key» and «citation», at the end.
    tools/ocr-item-table.py --pdfs <list> --out x --keys-preview 30    # what the unkeyed items would get
    tools/ocr-item-table.py --pdfs <list> --out x --assign-keys        # pin them
    tools/ocr-item-table.py --pdfs <list> --out <geniza>/OCR-ITEM-TABLE.tsv   # refuses while an item has no key
"""
import os, re, sys, glob, argparse, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("pageseq", os.path.join(HERE, "ocr-page-sequence.py"))
_ps = importlib.util.module_from_spec(_s); _argv = sys.argv; sys.argv = [_argv[0]]; _s.loader.exec_module(_ps); sys.argv = _argv

MON = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "maj": 5, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9,
       "okt": 10, "oct": 10, "nov": 11, "dec": 12}
A = re.compile(r"_(1[89]\d\d|20\d\d)(?:_(1[89]\d\d|20\d\d))?(?:_([vj])(\d+))?(?:_n(\d+(?:-\d+)*))?"
               r"(?:_([a-z]{3})(?:-([a-z]{3}))?(\d{1,2})?)?(?:_(.+))?$", re.I)
D = re.compile(r"_((?:1[89]|20)\d\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])$")
B = re.compile(r"[._ ](1[89]\d\d|20\d\d)(?:\.(.+))?$")
Y = re.compile(r"(?<!\d)(1[89]\d\d|20[0-2]\d)(?!\d)")

# Second copies of an issue, named with a «.N» ending (the editor's convention, 2026-10-07): the copy marker is not
# part of the issue's label. Named here, not guessed, because in a dotted name «.1» can also be a label
# («Lingvo Internacia 1909.0.1»). Each entry: (the item it is a copy of, where the copy is from).
COPIES = {
    "LEsperantiste.1907.5.1": ("LEsperantiste.1907.5", "Gallica, ark bpt6k6356494m (cupel4)"),
    "Esperanto-UEA_1912_n136_dec20.1": ("Esperanto-UEA_1912_n136_dec20", "ÖNB / ANNO e0f (cupel5)"),
}
# ANNO's own file names: ANNO_<title code>_<year><four digits> (the four digits kept as filed: not yet checked
# whether they are an issue number or ANNO's sequence).
ANNO = re.compile(r"^ANNO_([a-z0-9]{3})_(1[89]\d\d|20\d\d)(\d{4})$", re.I)

# BPEAPE (the editor ruled on 2026-10-08 that the finding tool needs the BPEAPE id, and confirmed that BitArkivo uses
# its numbers). By NAME PATTERN, not by title key (a key can mix files: «esperanto» holds La Esperantisto 1889–93 and Esperanto2017).
# Each matched on 2026-10-08 against the BPEAPE entries list: the entry's place and years against the files' years
# (search worksheets: an internal record, 2026-10-08, not published).
# (pattern, n-ro, display title, what was checked)
BPEAPE = [
    (r"^Esperanto-UEA_", 3376, "Esperanto (UEA)", "Céret, then Genève; the UEA organ; files 1905–1916"),
    (r"^Lingvo Internacia ", 9003, "Lingvo Internacia", "Upsala from Dec 1895, later Paris; files 1895–1914"),
    (r"^LEsperantiste\.", 3286, "L’Espérantiste", "SPPE monthly (de Beaufront); its Aldono is n-ro 3287; files 1898–1914"),
    (r"^larevuo\.", 11631, "La Revuo", "international literary monthly (Bourlet); files 1906–1913"),
    (r"^britaesperantisto_", 1184, "The British Esperantist", "BEA organ, London; supplements are n-roj 296, 9105, 12629; files 1905–1916"),
    (r"^AmerikaEsperantisto_", 381, "Amerika Esperantisto", "AENA, from Oct 1906 (Oct–Dec 1906 also as n-ro 382); files 1906–1916"),
    # cupel26a (2026-12-01, Miles, against bpeape-entries.tsv): Esperanto-USA's scans, named <title>_<year>_<month>_<n>
    (r"^AE_", 381, "Amerika Esperantisto", "AENA, from Oct 1906; Esperanto-USA's scans, files 1907–1909 and 1917–1918 (the Bitarkivo run, ^AmerikaEsperantisto_, is the same title)"),
    (r"^AEJ_", 377, "The American Esperanto Journal", "Amerika Esperantista Revuo, the American Association of Esperanto's monthly, Boston; files Jan 1907–Mar 1908"),
    (r"^EB_", 3563, "Esperanto Bulletin", "the American Esperanto Company's monthly, Chicago, Sept 1908–March 1909 «almenaŭ 3 n-roj» (the files' own masthead: American Esperantist Co., Chicago, vol. 1, Oct 1908); files Oct 1908–Aug 1909, past the entry's last month"),
    (r"^(juna\.esperantisto\.|JunaEsperantisto\.)", 7352, "Juna Esperantisto", "Genève 1903–05, Paris Oct 1905–Jul 1914; files 1904–1914"),
    (r"^ondodeesperanto\.", 10574, "La Ondo de Esperanto", "Saĥarov's Russian organ; files 1909–1917"),
    (r"^belgaesperantisto", 852, "Belga Esperantisto", "Antwerpen, first period Nov 1908–1914; files 1908–1914"),
    (r"^KatalunaEsperantisto\.", 7758, "Kataluna Esperantisto", "KEF organ, first epoch Sabadell; files 1910–1916"),
    (r"^KovnoEsperanto[._]", 8397, "Kovno-Esperanto", "Kovno, Nov 1911–Jun 1914; the 1911 nos. 1–4 may be its forerunner, n-ro 1637 (check)"),
    (r"^InternaciaSciencaRevuo_", 6775, "Internacia Scienca Revuo", "organ of the Internacia Scienca Oficejo, Paris; files 1904 (the year's volume, ÖNB, cupel18c), 1906–1911"),
    (r"^BohemaRevuoEsperantista_", 2389, "Ĉasopis Českých Esperantistů (Bohema Revuo Esperantista)", "B.U.E. monthly, Praha (Kühnl); files 1907–1914"),
    (r"^bohemaesperantisto[._]", 1036, "Bohema Esperantisto", "Praha; the entry names a second epoch Oct 1908–1914; files from 1903 (first epoch: check)"),
    (r"^EsperantoTriumfonta\.", 4199, "Esperanto Triumfonta", "weekly, first series; files 1921–1922"),
    (r"^MezhdunarodnyjJazyk_", 9401, "Meĵdunarodnij Jazik", "the S.E.U. Central Committee's organ; files 1925–1936"),
    (r"^TraLaMondo\.", 12966, "Tra la Mondo", "Capé's illustrated monthly, Meudon/Orléans; files 1905–1908"),
    (r"^lamarto\.", 9272, "La Marto", "first series Nov 1910–1914; files 1910–1914"),
    (r"^LaEsperoSvenska\.", 4295, "La Espero (Svenska Esperanto-Tidningen)", "Gävle, founded 1913; files 1913–1916"),
    (r"^Esperanto[. ]18\d\d", 3319, "La Esperantisto", "Nürnberg (Schalke from 1892), Sep 1889–Jun 1895; files Esperanto.1889–1893"),
    (r"^LaSunoHispana\.", 12569, "La Suno Hispana", "Valencia/Murcia groups' organ; files 1903–1910"),
    (r"^VochoDeKuracistoj\.", 13957, "Voĉo de l’ Kuracistoj", "TEKA organ, Lwów, Jan 1909–1912 (page 1 of 1909.1 agrees); files 1909–1911"),
    (r"^RuslandaEsperantisto", 11829, "Ruslanda Esperantisto", "«Espero», St Petersburg, first series from Apr 1905; files 1905–1910"),
    (r"^BultenoTEKS", 1832, "Bulteno de T.E.K.S.", "All-Russian Esperanto medical society, Moskva Jun 1911–1914 (a duplicate entry, n-ro 1822); files 1911–1914"),
    (r"^InternaciaSociaRevuo\.", 6786, "Internacia Socia Revuo", "«Paco-Libereco», Genève/Paris; files 1907–1913"),
    (r"^belgasonorilo", 865, "La Belga Sonorilo", "Bruxelles/Brugge Sep 1902–Aug 1908, then in Ido under the same title to Jul 1914; files 1902–1912"),
    (r"^JEN\.", 7255, "Jen", "humorous paper, Barcelona, Jul 1909–May 1910; files 1909–1910"),
    (r"^KaukazaEsperantisto\.", 7793, "Kaŭkaza Esperantisto", "Tiflis, Mar 1910–1912; files 1910"),
    (r"^GentoEsperanto\.", 5061, "Gento-Esperanto", "Gent, Jan 1913–1914; files 1913–1914"),
    (r"^BelgaKatoliko\.", 860, "Belga Katoliko", "B.K.L.E., Arendonk, May 1911–1914; files 1911–1913"),
    (r"^oge\.\d", 10482, "Oficiala Gazeto Esperantista", "organ of the Centra Oficejo and the Lingva Komitato; files oge.1–8"),
    (r"^tutmonda\.espero\.", 13120, "Tutmonda Espero", "Catalan bilingual monthly (subtitled Kataluna Esperantisto to Apr 1910); files 1908–1914"),
    (r"^RigaStelo_", 11692, "Riga Stelo", "Russian–Esperanto monthly, Riga; files 1910–1911"),
    (r"^EstlandaEsperantisto\.", 4336, "Estlanda Esperantisto", "Revel group's monthly; files 1908"),
    (r"^jbc\.bj\.uj\.edu\.pl\.NDIGCZAS0(43693|43884)_", 10933, "Pola Esperantisto",
     "the Jagiellonian Library's two runs: 043693 = the Lvov society's bimonthly from Oct 1906 (page 1; the early issues also as «Esperantysta Polski», n-ro 4271), 043884 = from Nov 1908 (page 1); every file names the title"),
    (r"^dlibra\.kul\.pl\.", 5074, "Germana Esperantisto (Der Deutsche Esperantist)",
     "Berlin, Jan 1905–1935; the Lublin library's files (the archive.org fetch of the title); every file names the title"),
    (r"^EsperoKleriga\.", 4288, "Espero (St Petersburg)",
     "monthly of the kleriga ligo and «Vestnik Znanja» (V. V. Bitner), Feb–Dec 1908; page 1 of 1908.1 agrees"),
    (r"^(IpI|IPI)[-_ ]", 6240, "Informilo por Interlingvistoj",
     "ACI, Warszawa, later with the CED (page 1 of IpI_125: «Informilo por Interlingvistoj … Eldonas … (CED)»); in Esperanto"),
    # The congress books and gazettes (2026-10-08 16:0x, approved by the editor): one entry per congress,
    # each searched by place and year. `kongresa.libro.NN` = the book of the NNth Universal Congress (the sources
    # inventory, an internal record, not published, lists congresses 1, 3, 4, 6, 7, 8, 9, 14). n-ro None: the title is given, the number was searched for and not found.
    (r"^kongresa\.libro\.01$", 8145, "Kongresa Libro (1st UK, Boulogne-sur-Mer 1905)", "«Kongresa Libro (I-a Kongreso de Esperanto). Boulogne-sur-Mer (FR), 1905»"),
    (r"^kongresa\.libro\.03$", None, "Kongresa Libro (3rd UK, Cambridge 1907)", "no entry found (searched: Kongresa Libro/Gazeto/Kuriero/Bulteno with Cambridge and 1907)"),
    (r"^kongresa\.libro\.04$", None, "Kongresa Libro (4th UK, Dresden 1908)", "no book entry found (the gazette is n-ro 8126)"),
    (r"^kongresa\.libro\.06$", None, "Kongresa Libro (6th UK, Washington 1910)", "no entry found (searched by place and year)"),
    (r"^kongresa\.libro\.07$", None, "Kongresa Libro (7th UK, Antwerp 1911)", "no book entry found (the gazette is n-ro 8121)"),
    (r"^kongresa\.libro\.08$", 8156, "Kongresa Libro (8th UK, Kraków 1912)", "«Kongresa Libro. [8-a Universala Kongreso de Esperanto]. Kraków (AT/PL), 11-18 de aŭg. 1912, 88 p.»"),
    (r"^kongresa\.libro\.09$", None, "Kongresa Libro (9th UK, Bern 1913)", "no book entry found (the gazette is n-ro 10523)"),
    (r"^kongresa\.libro\.14$", None, "Kongresa Libro (14th UK, Genève 1922)", "no entry found (searched by place and year)"),
    (r"^KK_1908_", 8126, "Kongresa Gazeto (4th UK, Dresden 1908)", "«Dresden (DE), 16-22 aŭg. 1908 … Entute 6 kajeroj»; the file holds nos. 1–6"),
    (r"^KK_1911_", 8121, "Kongresa Gazeto (7th UK, Antwerp 1911)", "«Antwerpen (BE), aŭg. 1911 … 6 n-roj»; the file holds nos. 1–6; also entered as n-ro 5011 (5 n-roj)"),
    (r"^KK_1913_", 10523, "Oficiala Kongresa Gazeto (9th UK, Bern 1913)", "«Bern (CH), 1913-aŭg. 25-31 … Entute 7 kajeroj (laŭ Stojan nur 6)»; the file holds nos. 1–6"),
    (r"^KK_1914_", 5008, "Gazeto de la Deka Kongreso (10th UK, Paris 1914, not held)", "«Paris (FR), jan.-aŭg. 1914, 8 p. … 8 kajeroj»; the file holds nos. 1–8"),
    (r"^oficiala_aldono_", None, "Oficiala Aldono al Universala Vortaro (the Lingva Komitato / Akademio)", "a book series of official word-list supplements, not a periodical: outside BPEAPE's scope (page 1 of 5a: «KVINA OFICIALA ALDONO AL UNIVERSALA VORTARO»)"),
    # The small BitArkivo journals (2026-10-08 16:3x, for the share with Kapis of BitArkivo, journals only): each against place and years
    (r"^FinnaEsperantisto\.", 4667, "Finna Esperantisto", "Helsinki, from 1907 (Ilarejo Esperantista); files 1907"),
    (r"^ParisEsperanto\.", 10753, "Paris-Esperanto", "the Paris group's monthly bulletin; files 1908–1910"),
    (r"^NordaGazeto\.", 10143, "Norda Gazeto", "the Nord-franca federation's bulletin, Saint-Omer; files 1912–1914"),
    (r"^LaBelaMondo\.", 840, "La Bela Mondo", "illustrated monthly, Dresden, Jul 1908–Jul 1909; files v1 1908, v2 1909"),
    (r"^GazetoHispana\.", 5017, "Gazeto Hispana", "the Hispana Societo's monthly, San Fernando (Cádiz); files 1911"),
    (r"^EsperantoRuslando\.", 3464, "Esperanto (Russia)", "«la unua rusa-Esperanta gazeto eldonita en Rusujo», permitted 1904; files 1905"),
    (r"^EsperantisteCatholique\.", 3292, "L’Espérantiste Catholique", "the French Catholic monthly (an Illustré variant is n-ro 3291); files 1910"),
    (r"^UniversalaJhurnalo_", 13231, "Universala Ĵurnalo", "Ruslanda Esperantista Ligo, St Petersburg, 1910–Apr 1911; file n01, Apr 1911"),
    (r"^TheEsperantist\.", 3189, "The Esperantist", "«la unua Brituja esperantista gazeto», London; the file named «1903-1904.v1» holds vols. 1 AND 2: vol. 1 Nov 1903–Dec 1904, PDF pages 11–268; vol. 2, the whole of 1905, «VOL. II» title page at PDF page 269, issues to PDF page 500 (Ezri, 2026-10-10 22:00)"),
    # cupel21 (2026-11-04, Miles, against bpeape-entries.tsv): the ÖNB issue files of the same two titles
    (r"^ANNO_e2a_", 3189, "The Esperantist", "ÖNB / ANNO e2a, the issues one file each, Nov 1903–Dec 1905 (entry: London, nov. 1903–dec. 1905, 26 n-roj); the ÖNB copy of TheEsperantist.1903-1904.v1's run (cupel21)"),
    (r"^ANNO_e1c_", 10933, "Pola Esperantisto",
     "ÖNB / ANNO e1c, a volume a year 1906–1914 with its wrappers (0001), contents (0002), text (0004) and inserts (0008) (entry: Lwów, first series Jul 1906–Dec 1907, then the monthly of the Polish Esperantists); the ÖNB copy of the Jagiellonian runs above (cupel21)"),
    (r"^BulletinSectionPropagandeLigueBelge\.", 1282, "Bulletin de la Section de Propagande de la Ligue Belge", "Brugge, 1914; file 1914.1"),
    (r"^EsperantoEtCroixRouge\.", 3672, "Esperanto et Croix-Rouge", "bulletin of the Société Française Esperanto-Croix-Rouge; file 1910.1"),
    (r"^InternaciaMedicino\.", 6714, "Internacia Medicino", "TEKA's monthly, Dresden, Jan–Feb 1911, 2 n-roj; file 1911.1"),
    (r"^LaDekSepa\.", 2549, "La Dek-Sepa", "the bulletin of the Paris group's 17th-arrondissement section; file 1914, April"),
    (r"^KK_1912_", 8088, "Kongresa Bulteno (8th UK, Kraków 1912)", "daily during the congress, 11–17 Aug 1912, 5 issues; the file holds nos. 1–5"),
    # cupel17 (signed 2026-10-23; Ezri's request through the editor, 14:3x: titles before any is dowsed), matched by Miles
    # against bpeape-entries.tsv: the entry's place and years against the files' years
    (r"^ANNO_e7a_", 541, "Antaŭen Esperantistoj", "Lima, Perua Esperanto Societo (Villaréal); first epoch Jul 1903–Jun 1910, second Jul 1913–1916; files 1903–1914"),
    (r"^ANNO_e1a_190[789]000[78]$", 8803, "Liberaj Horoj", "Berlin, the literary supplement of Germana Esperantisto, Jan 1907–Dec 1909; ANNO files it inside e1a's volumes (1907 0008, 1908 and 1909 0007); Miles 2026-11-01, cupel20a"),
    (r"^ANNO_e1a_", 5074, "Germana Esperantisto (Der Deutsche Esperantist)", "Berlin, Jan 1905–1935; the ÖNB's ANNO run (e1a), files 1905–1910 in cupel20a; the same entry as Lublin's files; Miles 2026-11-01"),
    (r"^ANNO_e0d_", 2465, "Ĉirkaŭ la Mondo / Rund um die Welt", "Prague-Weinberge, Wolfenbüttel, Dresden (Schramm, Lederer), Sep 1909–1914; files 1909–1914"),
    (r"^ANNO_e1w_", 11946, "Scienca Gazeto", "Paris, the ISAE organ (Verax), Jan 1912–Jul/Aug 1914; files 1912–1914"),
    (r"^ANNO_e1v_", 11745, "Rondiranto", "Plovdiv, Klubo «Stelo» (Oreŝkov), Feb 1902–1904/05, bilingual; the same paper is also BPEAPE 11740; files 1902–1904"),
    (r"^ANNO_e0h_", 2549, "La Dek-Sepa", "the bulletin of the Paris group's 17th-arrondissement section, Dec 1910–Jul 1914; files 1910–1914"),
    (r"^ANNO_e5e_", 11027, "Portugala Revuo", "Porto, Esperantista Grupo de Porto; first series Mar–Jul 1909, second Jan 1913–Jul 1914; files 1909, 1913–1914"),
    (r"^ANNO_e6g_", 8972, "Lingua Internationale", "Bruxelles (Meysmans), monthly 1911–1912, 12 n-roj; files 1911–1912"),
    (r"^ONB_e1n_", 13819, "Vespera Horo / Abendstunde", "Huttwil, Bern, weekly organ for German Switzerland, Apr–Sep 1910; files 1910"),
    # cupel18a (signed 2026-10-24), matched by Miles against bpeape-entries.tsv: the entry's place and years against the
    # files' years
    (r"^ANNO_e5a_", 12675, "Svisa Espero", "Genève, the Svisa Esperanto-Societo's organ, first series Jan 1903–1920; files 1904–1916"),
    (r"^ANNO_e3s_", 4818, "Franca Esperantisto", "Paris (de Ménil, Grosjean-Maupin), first series Dec 1908–Dec 1912; files 1908–1912"),
    (r"^ANNO_e4h_", 1231, "Bulgara Esperantisto", "Sofia, printed in Pleven, Jan–Jul 1907, 3 n-roj, mostly in Bulgarian (not the 1919– organ, 1232); files 1907"),
    (r"^esperanta\.stelo$", 3153, "Esperanta Stelo", "Buenos Aires, the organ of the Esperanto group «Casal Català», Jan 1912–1914, cyclostyled by hand; the 1912 file, our transcription by vision (born-digital)"),
    # cupel18c (signed 2026-10-27), matched by Miles against bpeape-entries.tsv, the entry's place and years against the files'
    (r"^ANNO_e7p_", 2512, "Danubo", "Bucureşti, the Romanian and Bulgarian Esperantists' monthly (Robin), Oct 1910–Jul 1912, 19 numbers; files 1910–1912"),
    (r"^ANNO_e7s_", 7031, "Itala Esperantisto", "the Federazione Esperantista Italiana's bilingual monthly, Palermo, Genova, Milano, Jul–Aug 1910–Aug 1914; files 1911–1914"),
    (r"^ANNO_e1k_", 5787, "Informaj Raportoj", "Wien, the organ of the Verband der deutschsprachigen Esperanto-Gruppen in Österreich, Mar 1908–Dec 1910; files 1908–1910"),
    (r"^ANNO_e7i_", 7186, "Jarlibro de Tutmonda Esperantista Kuracista Asocio (T.E.K.A.)", "Kötzschenbroda 1909, Dresden 1910 (Thalwitzer), the doctors' association's yearbook; files 1909–1910"),
    (r"^117C5F54_pdf_1-76$", 10472, "Oficiala Bulteno de TEKA", "Paris, Aug 1911–Jul 1914, 8 numbers (Dor); the ÖNB file 1911–1912 (117C5F54)"),
    (r"^ANNO_e7r_", 11713, "Roma Esperantisto", "Roma, the Società Esperantista Romana's bilingual monthly (Giambene), from Jan 1907; files 1908"),
    (r"^ANNO_e6w_", 12441, "Stelo Kataluna", "Barcelona and Igualada, Jan–Jun 1908, 6 numbers; files 1908"),
    (r"^ONB_e3k_", 3488, "Esperanto, L'", "S. Vito al Tagliamento (Paolet), the Cattedra Italiana di Esperanto's fortnightly, first period Jan 1913–Dec 1922 (ÖNB files it as «Itala Esperanto-revuo»); files 1913–1914"),
    (r"^ANNO_e4c_(19100001|19100002|19100005|19110012|19110020|19120012|19130012|19130020|19140012)$", 10478, "Oficiala Dokumentaro de la kongresoj de UEA", "ANNO files the congress documents under e4c with the yearbook (cupel22, by their title pages)"),
    (r"^ANNO_e4c_(1908|1909|1910)", 10502, "Oficiala Jarlibro de Universala Esperanto-Asocio", "1908, then the editions of 1909-1910 (cupel22)"),
    (r"^ANNO_e4c_", 10500, "Oficiala Jarlibro", "Universala Esperanto-Asocio, Geneve, first series 1911-1914, with 1916 (cupel22)"),
    (r"^ANNO_e4d_", 13128, "Tutmonda Jarlibro Esperantista", "Paris (Hachette), with Zamenhof's address lists, first series 1904–1910 (the Aldono of 1913–14 is n-ro 288); files 1904–1910"),
    # cupel19a (signed 2026-10-28 17:04), matched by Miles against bpeape-entries.tsv, the entry's place and years against
    # the files' (a Read-only reader's lookup, 2026-10-28 17:1x)
    # 1908 first: its issues' mastheads read «Esperanto en la servo de la Dia regno. Monataj raportoj pri la disvastigo de
    # Esperanto inter Kristanaj Unuigoj de Junaj Viroj», «Eldonata per: P. Hübner, Mülheim a. Rhein» (page 1 of files 52
    # and 54, read by Miles 2026-10-28 17:2x): BPEAPE 3643, not 2613
    (r"^ANNO_e1q_1908", 3643, "Esperanto en la servo de la Dia Regno", "Mülheim am Rhein, Köln (Hübner), «Monataj raportoj pri la disvastigo de Esperanto inter Kristanaj Unuiĝoj de Junaj Viroj (K.U.J.V.)», Feb–Dec 1908, 11 n-roj, «Poste: Dia Regno»; the 1908 mastheads agree; files 1908"),
    (r"^ANNO_e1q_", 2613, "Dia Regno", "Mülheim bei Köln, Dellbrück (Hübner), the K.U.J.V.'s monthly, first period Jan 1908–Aug 1914 (its 1908 issues are n-ro 3643, above); files 1909–1912"),
    (r"^ANNO_e0y_1910", 5070, "Germana-Aŭstria Esperantisto (1910)", "Wien, the free German-language supplement («Gratisblatt») of «Informaj Raportoj», 1910, 12 n-roj; files 1910 Nr. 1–12 (the same paper is also n-ro 5099, «German-Aŭstria Esperantisto», first series May–Dec 1910)"),
    (r"^GermanAustriaEsperantisto_19", 2600, "Deutsch-Österreichischer Esperantist (German-Aŭstria Esperantisto)", "Wien (Ahlgrimm, Sós), Jan 1911–May? 1914, the only entry with the 1911 start; also n-ro 5099 (second series 1912–Dec 1914); the ÖNB volumes 1911–1913 and 1914"),
    (r"^ANNO_e0l_", 6483, "Internacia Bulteno", "Berlin, Dresden (Ellersiek), «Germana bulteno pri la milito», Nov 1914–Jan 1919, 60 + 1 kajeroj in 4 volumes (the files' own subtitle «Germana informilo pri la milito», Deutscher Esperanto-Dienst); files 1914–1918"),
    # cupel19b (signed 2026-10-29). ANNO's February 1913 issue is the American edition: its cover «AMERICAN EDITION»
    # (OCR «AMERICAN BOTH»), «Annual Subscription, 50c … Single Copy, 5c», the United States Esperanto Association's
    # notices (Schaller, Iowa) inside; the other 1913 covers read «BRITISH EDITION» (Miles 2026-10-29 15:2x, from the texts)
    (r"^ANNO_e0x_19130052$", 4004, "The Esperanto Monthly (American edition)", "Schaller, Iowa, the United States Esperanto Association's edition, Jan 1913 –?; ANNO's February 1913 issue, its cover «AMERICAN EDITION»"),
    (r"^ANNO_e0x_", 4003, "The Esperanto Monthly", "London, the British Esperanto Association, Jan 1913–Dec 1919, 84 n-roj, 7 volumes (ed. W. W. Mann to 1914, then W. M. Page); the 1913 covers «BRITISH EDITION» (February 1913 is n-ro 4004, above); files 1913–1919"),
    # cupel19c (signed 2026-10-31), matched by Miles against bpeape-entries.tsv, the entry's place and years against the
    # files' (2026-10-31 12:0x)
    (r"^ANNO_e5i_", 3553, "Esperanto-Bladet: Helpa Lingvo", "Köbenhavn, «Societo de Esperantistoj» (Wiehe), the first Danish Esperanto paper, Jan 1907–1908, 12 n-roj; «Poste: Dana Esperantisto»; files 1907"),
    (r"^ANNO_e5g_", 2486, "Dana Esperantisto", "Köbenhavn, the Centra Dana Esperantista Ligo's organ (Skeel-Giörling, Nissen), Jan 1908–Mar 1912; «Antaŭe: Esperanto Bladet», «Poste: Danlando»; files 1908–1912"),
    (r"^ANNO_e5k_", 2496, "Danlando", "Köbenhavn (Nissen), «por anstataŭigi la ĉesintan revuon Dana Esperantisto», Jul 1912–Nov? 1913, 7 n-roj; «Poste: Esperanto-Raporto»; files 1912–1913"),
    (r"^ANNO_e5j_", 4112, "Esperanto-Raporto (Centra Dana Esperantista Ligo)", "Köbenhavn, the league's organ (Hindrichsen, Heilskov), Dec 1913–Dec 1918, second series 1919–1920; files 1913–1919 bear out Takács («ĝi aperis dum la milito»); not entry 4111, Wien 1923"),
    (r"^ANNO_e3b_", 5480, "Hungara Esperantisto", "Budapest, the Hungara Esperantista Societo's monthly (Schatz, Miletz, Medgyesi), first series Mar 1909–1911; files 1909–1910"),
    (r"^ONB_e6e_", 8441, "Kroata Esperantisto", "Zagreb, the «Društvo Hrvatskih Esperantista»'s organ (Ŝpicer, Bedekoviĉ), first series Apr 1909–Aug 1911, 31 n-roj, IEMW 700.084-C; files 1909–1911"),
    (r"^ANNO_e1x_", 12433, "La Stelo de l' Feliĉo", "Dellbrück, Quedlinburg (Hübner), the literary supplement of «Dia Regno», Jan 1912–1913; files 1912"),
    (r"^13162CBF_iiif$", 13089, "Tutmonda Adresaro de katolikaj esperantistoj kaj de honestaj malkaraj hoteloj", "S. Vito al Tagliamento (Paolet), 1914–1915, «Aperis en 1913», 127 p., IEMW 706.189-A = ÖNB 706189-A"),
    (r"^100468F5_iiif$", 2417, "Ĉenero Esperantista", "Peterburg, Societo «Espero», first series 1906, 14 p. (Radvan-Ripinski), IEMW 704.819-B = ÖNB 704819-B"),
    (r"^10035102_iiif$", 126, "Adresaro de l' kongresanoj (4th UK, Dresden 1908)", "«I-a listo … Dresden (DE). LKK de IV.1908, 18 p.»"),
    (r"^131D09F0_iiif$", None, "Tutmonda Amikaro de Publikoficistoj: Raporto de la Komitato (1912)", "no entry for the report (searched by the society's name); its own text puts off «la publikigo de speciala bulteno», so it is before the society's paper «La Publikoficisto» (entry 11323, Paris, Dec 1912–1914)"),
    (r"^ANNO_e4g_", 13335, "Universo","«Internacia Revuo por la Belo», founded by Albert Schramm, Dresden / Wolfenbüttel (Heckners Verlag), Sept 1909–1912, supplement to «Germana Esperanto-Gazeto» (ed. Siegfried Lederer to Sept 1911, then Schramm); files 1909–1912 (not n-ro 13336, the München collectors' club organ of 1919–1921)"),
    # cupel23 (signed 2026-11-07; Miles, against bpeape-entries.tsv, the first pages' text and sources/_INVENTORY.md)
    (r"^ANNO_e7d_", 4608, "Fervoja Esperantisto", "organ of the Internacia Asocio de la Esperantistaj Fervojistoj, Parennes, Colombes, Villeneuve, Dec 1910–Jul 1914 (the masthead of March 1912 agrees); files 1910–1914. The 17 Bitarkivo PDFs in FervojaEsperantisto/ never went through a cupel"),
    (r"^ANNO_e5c_", 6731, "Internacia Pedagogia Revuo", "organ of the Internacia Asocio de Instruistoj, first series Nov 1908 on (the mastheads of 1913 and 1914 agree); files 1908–1914. The 13 Lublin PDFs in InternaciaPedagogiaRevuo/ never went through a cupel"),
    (r"^ANNO_e3j_", 13187, "Ukraina Stelo", "Kolomea and Stanislaviv, first series Jan 1913–May 1914 (ed. Orest Kuzma, as the masthead); files 1913–1914; not n-ro 13188, Kiev 1991"),
    (r"^HispanaEsperantisto_", 5387, "Hispana Esperantisto", "Madrid (Mangada), Jan 1917–1923 (the masthead «MADRIDO»); file no. 25, Jan 1919; not n-ro 5386, Murcia 1905–1906"),
    (r"^ANNO_e6q_", 11090, "La Praktiko", "Internacia Cseh-Instituto, Den Haag, first series 1932–1941; file 1940; not n-ro 11091, the sound tape of 1961–1963"),
    (r"^ONB_e2j_", 5347, "Heroldo de Esperanto", "Teo Jung's weekly, Horrem to autumn 1928, then Köln (the masthead's Köln address, «Sendependa organo de la Esperanto-movado»); file 31 Jan 1930"),
    (r"^Espero\.de\.Katalunjo$", 4308, "Espero de Katalunujo", "Céret, Jan–Apr 1905, 3 numbers (Berthelot, Julia, as ÖNB's cover sheet)"),
    (r"^Kataluna\.nacio\.", 7764, "Kataluna Nacio", "Barcelona, Apr 1909, the only number"),
    (r"^klubaj\.raportoj\.vieno$", 7884, "Klubaj Raportoj", "the Esperanta Klubo Wien's quarterly; IEMW 700.130-C, ÖNB's own signature; the entry gives 2 numbers of 1907–1908, bound with «Informaj Raportoj» and «Deutsch-Österreichischer Esperantist», and ÖNB's cover sheet the whole volume, 1907–1914; not n-ro 7883, of 1967"),
    (r"^Filipina_Esperantisto$", 4661, "Filipina Esperantisto", "Manila, Aug 1907–Jun 1909; the item also binds four other journals' numbers (ORIGIN_STATED)"),
    (r"^esperanto-triumfonta-", 4199, "Esperanto Triumfonta", "weekly, first series Apr 1920–Dec 1924; file no. 156, 1923, fetched alone for one obituary; the run above stops at 1922"),
    (r"^ruslanda\.adresaro$", 11826, "Ruslanda Adresaro", "Moskva, the Librejo «Esperanto», 1912, vol. 1; not n-ro 11827, of 1973"),
    (r"^EsperantoKajLaBlinduloj$", 3837, "Esperanto kaj la blinduloj", "the yearbook for 1910 of Esperanta Ligilo, Paris"),
    (r"^internacia\.revuo\.medicina$", 6765, "Internacia Revuo Medicina", "Paris (Verax, Vallienne), Jan–Apr 1906; IEMW 703.382-C, ÖNB's own signature"),
    (r"^couturat-leau-1908-", None, "Les nouvelles langues internationales (Couturat and Leau)", "a book, not a periodical: outside BPEAPE's scope"),
    (r"^dulichenko-1990-", None, "Meždunarodnye vspomogatel'nye jazyki (Dulichenko)", "a book, not a periodical: outside BPEAPE's scope"),
    (r"^stojan-bibliografio-1929$", None, "Bibliografio de Internacia Lingvo (Stojan)", "a book, not a periodical: outside BPEAPE's scope"),
    # cupel24a (signed 2026-11-15 16:4x; Miles 2026-11-15 20:5x, against bpeape-entries.tsv: the entry's place and years
    # against the files', the mastheads read from the first page of the search text where the title was in doubt)
    (r"^ANNO_e6y_|^LaSunoHispana\.", 12569, "La Suno Hispana", "Valencia and Murcia, the organ of the Esperanto groups there and of the Hispana Societo por Propagando de Esperanto (Jiménez Loira, Inglada); the entry, after the Enciklopedio, has it irregular from 1910 and ending in 1911, but ANNO holds issues to 1914; files 1903–1914 (BitArkivo 1903–1906, ANNO 1906–1914)"),
    (r"^AlgxeriaStelo_", 310, "La Alĝeria Stelo", "Alger, Feb or Mar 1905–Sept 1906, French and Esperanto (B. Bals), 32 numbers; files 1905–1906 (Gallica)"),
    (r"^AlgxeriaInformilo_", 309, "La Alĝeria Informilo", "Alger, Jan 1908, French and Esperanto (J. Pouzens); the entry knows one number, Gallica holds two files of 1908"),
    (r"^ParisEsperanto[._]", 10753, "Paris-Espéranto", "the Groupe Espérantiste de Paris's monthly (Sébert, Bourlet), first series 1906–Dec 1910; files 1908–1910 (Gallica and BitArkivo)"),
    (r"^SartaStelo_", 11904, "Sarta Stelo", "the Groupe Espérantiste de la Sarthe, Le Mans, Mar 1908–Jul 1914 (Lebatteux); files 1908, 1912–1913 (Kapis's issue files of Gallica's images)"),
    (r"^\d{4}_BarcelonaStelo\d", 1516, "Bulteno de Barcelona Stelo", "Barcelona, Jun 1912–Apr 1914, the supplement of Kataluna Esperantisto (entry 7758: «17 n-roj»); files 1912–1914"),
    (r"^\d{4}_Gazeto_?Andaluzia_", 5002, "Gazeto Andaluzia", "Cádiz and San Fernando, the HSPE's monthly, Jan–Dec 1910, 12 numbers (Ruiz Garzón); files 1910 nos. 1–10; not n-ro 5003, Málaga"),
    (r"^\d{4}_Tutmonda_Espero_", 13120, "Tutmonda Espero", "Barcelona, Societo «Espero Kataluna», Jan 1908–1914, subtitled «Kataluna Esperantisto» until Apr 1910; files 1909"),
    (r"^\d{4}_Nova_sento_", 10326, "Nova Sento", "Bilbao, «Esperanta Gazeto de Bilbao», Jul 1909–1913, 31 numbers; files 1910 nos. 9 and 17"),
    (r"^1996_Moderna_Humoro_", 9591, "Moderna Humoro", "Leipzig, Fritz Stephan's monthly, a single number; the entry dates it «15. apr. 1991», but its masthead reads «Leipzig … 1a Jaro Aprilo 1911 … No. 1»: 1991 is a misprint for 1911"),
    (r"^1207_BelgaSonorilo_", 865, "La Belga Sonorilo", "Bruxelles and Brugge, Sept 1902–Aug 1908 (Lemaire, Jamin); the contents of 1902–1905"),
    (r"^6247_KE71_", 7758, "Kataluna Esperantisto", "KEF organ, first epoch Sabadell, Jan–Apr 1910 to Jan–Apr 1917, 71 numbers: the file is no. 71"),
    (r"^72\d\d_Esperanto_1902_", 3451, "Esperanto (Santander)", "«Revista mensual Ibero-Americana», Santander, Mar–Oct 1902 (Bravo del Barrio, as the masthead), 8 or 10 numbers; files nos. 3–4; n-ro 3419 (Madrid 1902, the same director, «Datenoj kontrolendaj») is likely the same paper"),
    (r"^77\d\d_HispanaEsperantisto_", 5387, "Hispana Esperantisto", "Madrid, Jan 1917–1923; files 1917–1918 nos. 1–24 (BitArkivo); not n-ro 5386, Murcia 1905–1906"),
    (r"^Biblia Tradukisto \(", 944, "La Biblia Tradukisto", "Lüsslingen, 1908, a single number (Rust, Schneeberger)"),
    (r"^Dana Esperantisto \(", 2486, "Dana Esperantisto", "Köbenhavn, the Centra Dana Esperantista Ligo's organ, Jan 1908–Mar 1912; file Jan 1909"),
    (r"^Esperanta Abelo \(", 2988, "Esperanta Abelo", "Udine and Bologna (Tellini), 1907–1912, 16 numbers; file 1909"),
    (r"^Informilo Calais ", 6028, "L'Informilo (Calais)", "the Calais group's quarterly, Jul 1908–1913; file 1 Sept 1908"),
    (r"^InternaciaBulteno_", 6483, "Internacia Bulteno", "Berlin, Dresden, «Germana bulteno pri la milito», Nov 1914–Jan 1919; files 1918 nos. 49 and 54"),
    (r"^Juneco_1909_", 7402, "Juneco", "Paris, the Franca Federacio de Junaj Esperantistoj (Pichon), Sept 1909–Aug 1911, 20 numbers; file 1909 (Gallica)"),
    (r"^Komerca Bulteno \(", 7955, "Komerca Bulteno", "the UEA's commercial section, Dijon, Genève, Hamburg, Apr–Dec 1911, three numbers; file 1911 nos. 1–3"),
    (r"^LaEspero_Svenska-", 4295, "La Espero", "the Svenska Esperanto-Tidningen, Gävle then Stockholm, from Feb 1913; file 1931 no. 6"),
    (r"^LaLangueInternationaleEsperanto_", 8665, "La Langue Internationale Esperanto", "Louhans, Aug 1911–1914, monthly (Pelletier); files 1911–1914 (Gallica)"),
    (r"^LaProgreso_CS-", 11233, "La Progreso", "Plzeň from Feb 1917, Praha from 1923, to 1935, the Czechoslovak organ; file Dec 1930 nos. 7–8 (its masthead «oficiala organo de Ĉeĥoslovaka Asocio Esperantista»)"),
    (r"^libera_penso_1912", 8810, "Libera Penso", "the Internacia Societo Esperantista de Liberpensuloj's monthly, Mar 1912–Dec 1913; file 1912 nos. 1–2 (the Flemish wiki's scan)"),
    (r"^Lingvo Libro LM ", 9011, "Lingvo-Libro", "Budapest, the AELA's quarterly, a free supplement to Literatura Mondo, Jan 1934–1938; file 1934"),
    (r"^Norvega-Esperantisto-1969-", 10187, "Norvega Esperantisto", "Kristiania/Oslo, the Norvega Esperantista Ligo's organ, first series 1910–1914, later series from 1923; files 1969 (a later series)"),
    # cupel36 (signed 2026-12-25 14:00; Miles, against bpeape-entries.tsv: the entry's place and years against the files')
    (r"^ANNO_e2w_", 8547, "Kuracisto", "Warszawa, the T.E.K.A.'s monthly, Oct 1912–June 1914, ed. Ludwik Chybczyński; files 1912–1914 (ANNO)"),
    (r"^ANNO_e3x_", 10326, "Nova Sento", "Bilbao, the monthly of the Basque Esperantists, from July 1909, 31 numbers; files 1909–1912 (ANNO); not the other journals of the name (n-roj 10327–10333)"),
    (r"^ANNO_e3y_", 11637, "Revuo de Esperanta Psikistaro", "Antwerpen and Waltwilder par Bilsen, ed. A. Stas, 1913, 2 numbers; both on file (ANNO)"),
    (r"^ANNO_e2y_", 12434, "La Stelo de l’ Oriento", "Calcutta, the Esperanto Society of India, June 1907–May 1908, five numbers; files 1907 and 1908 (ANNO)"),
    (r"^NormandaStelo_", 10179, "Normanda Stelo", "Rouen, the Federation Esperantiste Normande's bilingual monthly, Nov 1908–1914; files 1912–1914 (BitArkivo); not n-ro 10180, the circular of 1973–1977"),
    # cupel34a (signed 2026-12-24 04:15; Miles, against bpeape-entries.tsv)
    (r"^norvega-esperantisto-", 10187, "Norvega Esperantisto", "Kristiania/Oslo: the first series, 1910–1914, whole, and pages cut from issues of 1924–2025, the National Library of Norway's scans (nb.no)"),
    (r"^FrancaEsperantisto_19(08|10)_bpt6k\w+\.part$", 4818, "Franca Esperantisto", "Paris, first series Dec 1908–Dec 1912: the green covers of 1908 and 1910, cut from Gallica's volumes"),
    (r"^Por Francujo, per Esperanto$", 11003, "Por Francujo, per Esperanto", "somewhere in France, from 1915, a leaflet, about 10 numbers; not n-ro 2867, the committee's reports"),
    (r"^Sago \(La\) \(Rusa\)", 11851, "La Sago", "Saratov, G. K. Davidov's Russian-language propaganda review, 1913–1914, 6 numbers; file 1914 nos. 2–3"),
    (r"^TutmondaJarlibro_", 13128, "Tutmonda Jarlibro Esperantista", "Paris (Hachette), first series 1904–1910, the entry naming the later volumes (1913–1914 «Esperantista Dokumentaro»); files 1912 and 1913 (Gallica)"),
    (r"^item-13(44|4[89]|5\d|6[0-5])$", 7031, "Itala Esperantisto", "the Itala Esperanto-Asocio's bilingual monthly (Federazione Esperantista Italiana), Palermo, Genova, Milano; the Bitoteko's issues anno 2–5"),
    (r"^item-1345$", 13674, "La Verda Standardo", "Budapest (Marich), the Internacia esperantista asocio's organ; file Oct 1911, no. 10 (Bitoteko)"),
    (r"^item-132[1-8]$", 3193, "L'Esperantista", "Torino, Napoli, Oct 1902–Aug 1904, Italian and Esperanto (Gallois, Bagnulo); files Jaro 2, nos. 1–8, Oct 1903–Aug 1904 (Bitoteko)"),
    (r"^item-137[4-6]$", 10208, "Notizie Esperantiste", "Palermo, the Junula Amikaro Esperantista, Dec 1908–Nov 1909, 6 numbers; files nos. 1, 3, 4 (Bitoteko)"),
    (r"^item-1(389|390)$", 5283, "Harmonio", "New York, the bulletin of the Tutmonda Interkoresponda Klubo, Jan 1915; the entry knows one number, the Bitoteko holds nos. 1 and 3 of 1915"),
    (r"^LaTribune1912_", None, "La Tribune (Monaco)", "not found: no entry for a «Tribune» of Monaco or of 1912 (searched the titles «Tribune» and the bodies naming Monaco); files Jan–Jun 1912 (Gallica)"),
    (r"^abeshus J.{1,3}den Teheran$", None, "Die Juden in Teheran (Abeshus)", "an article in the Mitteilungen zur jüdischen Volkskunde (1906), not a periodical of or about Esperanto: outside BPEAPE's scope"),
    # cupel24b (signed 2026-11-21 11:49; Miles 2026-11-21 11:5x, against bpeape-entries.tsv: the entry's place and years
    # against the files')
    (r"^ANNO_e7q_", 7079, "Japana Esperantisto", "Tokyo, the Japana Esperantista Asocio's organ: first series Aug–Dec 1906, second from Mar 1907 to Oct 1911 (37 numbers), none in 1912–1913, third from Jan 1914 to 1919; files 1906–1916 (ANNO)"),
    # cupel27a (signed 2026-11-22 16:1x; Miles 2026-11-22 16:3x, against bpeape-entries.tsv: each entry's title, place,
    # year and Kajero number against the files' title pages, as read at C6.4.1's looks, sources/cupel-batch-27a/BATCH.md)
    (r"^Bibliografio de Esperanto, Volumo unua 1887-1903 \(Esperantista Dokumentaro Kajero 17, 1912\)", 951, "Bibliografio de Esperanto", "Esperantista Dokumentaro, Kajero dek-sepa, Volumo unua, Paris, Septembro 1912, 106 p.; file the Gallica copy bpt6k996178d"),
    (r"^Fundamentaj dokumentoj pri la Konstanta Komitato de la Kongresoj 1909$", 4877, "Fundamentaj dokumentoj pri la Konstanta Komitato de la Kongresoj", "Esperantista Centra Oficejo, Paris 1909, 11 p., Esperantista Dokumentaro 10; file Kajero deka, Februaro 1909 (Google, the Groupe espérantiste de Lyon copy)"),
    (r"^Manuel du repertoire bibliographique universel, extraits pour la bibliographie de l'esperanto \(1908\)", 9249, "Manuel du répertoire bibliographique universel", "Institut International de Bibliographie, Bruxelles 1908, the Esperanto extracts; file its Publication no. 91 (Gallica bpt6k934867v)"),
    (r"^Oficiala_protokolo_de_Universala_kongreso 1912$", 3201, "Esperantista Dokumentaro", "Esperantista Centra Oficejo, Paris, 1906–1928, the series; file the NYPL volume (Google YKVVAAAAYAAJ) of Kajeroj 18, 21, 26, 28, the Tenth Congress reports, 29 and 31 bound together"),
    (r"^Sekcio A - Kongresoj 8\. Sepa Universala kongreso de esperanto", 12106, "Sepa Universala Kongreso de Esperanto", "Esperantista Centra Oficejo, Paris 1912, the official report of Antwerp 1911, Esperantista Dokumentaro kajero dek-oka; file Sekcio A 8"),
    (r"^Sekcio C - Oficiala Gazeto 1\. Fundamentaj dokumentoj pri la oficiala gazeto", 4878, "Fundamentaj dokumentoj pri la Oficiala Gazeto Esperantista kaj la Esperantista Centra Oficejo", "Esperantista Centra Oficejo, Paris 1909, 12–14 p.; file Sekcio C 1"),
    (r"^Sekcio D - Generalajoj [12]\.? Fundamentaj dokumentoj pri la [Oo]ficialaj [Ii]nstitucioj de esperanto 191[34]$", 4879, "Fundamentaj dokumentoj pri la oficialaj institucioj de Esperanto", "Esperantista Centra Oficejo, Paris 1913–1914, Kajeroj 22 (45 p.) and 24 (48 p.); files Sekcio D 1 (Aŭgusto 1913) and D 2 (1914)"),
    (r"^Statistika parto \(a\) Esperantista Societaro", 3269, "Esperantista Societaro (Konsulejoj, societoj kaj gazetoj)", "Esperantista Dokumentaro, statistika parto, Paris 1906–1908, four editions; files the 1st (to 30 June 1906, Kajero dua) and the 3rd (to 30 June 1907, Kajero kvina)"),
    # cupel30 (signed 2026-12-12 10:06; Miles 2026-12-12 11:4x, against bpeape-entries.tsv: entry 9057, «Literatura Foiro.
    # Kultura revuo en esperanto. Organo de la esperanta PEN-Centro», Milano, July 1970–2007 by the entry; the covers read
    # at the C9 sort and G5 carry the same masthead and the PEN-centro line to 2024)
    # cupel29 (signed 2026-12-10, re-signed 2026-12-12; Miles 2026-12-12 12:2x, the editor asked for work on the
    # periodicals of cupel 29 to continue, against bpeape-entries.tsv and each file's first page)
    (r"^LiteraturaMondo_(192[2-6]|193[1-8]|194[7-9])_n\d", 9065, "Literatura Mondo", "Budapest; the first series Oct 1922–Apr 1926, the second Jan 1931–1938, the third 1947–1949; files 1923, 1931, 1932"),
    (r"^LaGazeto_(198[5-9]|199\d|200\d)_n\d", 4999, "La Gazeto", "Metz, MFKA, 1985–2009, Eugène de Zilah editor; file 1987 n-ro 11, its contents page names de Zilah"),
    (r"^ANNO_e4f_19(2[3-9]|3\d)0005$|^1303708A_1-30$", 7168, "Jarlibro de la Lingva Komitato kaj de ĝia Akademio", "Paris; the first series 1923–1926 (Cart), the second 1928–1939, 1927 as «Jarlibro 1927 de la Lingva Komitato»; files 1923 (ÖNB 1303708-A) and 1926–1938 (ANNO e4f)"),
    (r"^litova-stelo-2008-\d$", 9083, "Litova Stelo", "the Lithuanian Esperanto Association's organ, Kaunas; the entry's last series 1991–2007, the files of 2008 its continuation (masthead «Litova Stelo / Lietuvos Žvaigždė» on PDF 1)"),
    (r"^LF_(19[789]\d|20[0-2]\d)_n\d", 9057, "Literatura Foiro", "Milano, from July 1970, the PEN-centro's organ (the entry to 2007; the files' covers keep the masthead and the organ line to 2024); files 1971–2025"),
    # cupel 32 (signed 2026-12-14 22:52; Miles 23:0x, against bpeape-entries.tsv and each file's first pages, the files
    # from the Catholic University of Lublin)
    (r"^UEA-Jarlibro-1920$", 7121, "Jarlibro (UEA)", "Genève, the 1920 volume alone (sent to the members in September 1920); file 1920"),
    # cupel 33a (signed 2026-12-17 10:03; Miles 10:2x, against bpeape-entries.tsv 7131 and the covers read at C9 and
    # C11, «Esperanto / JARLIBRO / 1958 / UNUA PARTO / Universala Esperanto-Asocio»; Lublin's copies)
    # cupel 33b (signed 2026-12-21; Miles 2026-12-22, each volume's title page read): part II of 1947–1964 and both parts of
    # 1965–1974, the same series (BPEAPE's second begins in 1976); 1946 part II is the IEL's (TITLE_BY_ITEM, OUTSIDE)
    (r"^UEA-Jarlibro-(194[7-9]|19[56]\d|197[0-4])(-II?)?$", 7131, "Jarlibro (UEA)", "the first series from 1947 (BPEAPE: «Unua serio: 1947* -?», red. C.C. Goldsmith, «Dua serio: 1976-2009»); in two parts a year («Unua parto», «Dua parto»), 1953 in one; files 1947–1974"),
    (r"^UEA-Jarlibro-1938$", 7168, "Jarlibro de la Lingva Komitato kaj de ĝia Akademio", "Lublin's copy of 1938, filed by Lublin as «UEA-Jarlibro-1938»: its title page and contents are the Lingva Komitato's; a second copy of ANNO_e4f_19380005 (ocr/runs/OCR-COPY-ALIGN-2026-12-14-lk-jarlibro-1938.md)"),
]

# Outside BPEAPE: the editor ruled on 2026-10-08 11:5x that Helvetia is Occidental, and that Ido, Novial and Occidental
# will not be represented in BPEAPE. Named titles first, each with its evidence; then, for any other unmatched item, the language table's primary
# language (its first) if Ido, Occidental or Novial. Not the language table alone: it reads Mondo (Stockholm, Ido) as
# Esperanto. The column then says «none: <why>», so a search for «none:» finds them all.
OUTSIDE = [
    # the general press and other journals cited in hand lines (Miles, 2026-12-24)
    (r"^reports-of-patent-cases-", "law reports (Reports of Patent, Design, and Trade Mark Cases, the Patent Office, London; running heads)"),
    (r"^review-of-reviews-1906-", "the general press (The Review of Reviews, London, W. T. Stead's monthly; running heads and the page itself)"),
    (r"^wakuuttaja-1910-", "a trade journal (Wakuuttaja, Helsinki, of the insurance business; running head)"),
    (r"^finsk-tidskrift-1888-", "a general review (Finsk Tidskrift, Helsinki, 1888; the signature line on p. 385)"),
    # cupel34a (signed 2026-12-24 04:15): pages cut from journals that are not the movement's, each for one person or one article
    (r"^annales-societe-academique-nantes-", "a learned society's annals (Annales de la Société Académique de Nantes et du Département de la Loire-Inférieure, 1905–1906; title page)"),
    (r"^revista-de-ciencias-lima-", "a scientific journal (Revista de Ciencias, Lima, 1903–1904: Villarreal's course of Esperanto among it)"),
    (r"^revista-instituto-estudios-alicantinos-", "a regional studies journal (Revista del Instituto de Estudios Alicantinos, no. 32, 1981; title page)"),
    (r"^teosoficheskoe-obozrenie-", "a theosophical journal (Теософическое обозрение, St Petersburg, 1907–1908; title page)"),
    (r"^genealogysk-jierboek-", "a genealogical yearbook (Genealogysk Jierboek, 1957, of the Fryske Akademy's Genealogysk Wurkforbân)"),
    (r"^tolnamegyei-kozlony-", "the general press (Tolnamegyei Közlöny, a Hungarian county weekly, 19 Feb 1903, by its running head)"),
    (r"^wallon-esperanto-stenographie-1928$", "a shorthand journal (Deutsche Stenographen-Zeitung 43, 1928, by de.wikisource's file names)"),
    (r"^ANNO_e1e_", "Occidental (Helvetia: masthead «HELVETIA», 1932; the editor 2026-10-08)"),
    (r"^mondo\d{4}$", "Ido (Mondo, Stockholm: page 1 of mondo1912, «revuo por la linguo internaciona Ido»)"),
    (r"^ido\.\d{4}", "Ido (the title)"),
    (r"^Ido_Saluto_", "Ido (the title)"),
    (r"^posta[-_]mundi[-_]", "an inter-IAL newsletter (page 1 of posta_mundi_32: «Jurnal inter IAL», 2020)"),
    # cupel19c (signed 2026-10-31)
    (r"^13(0388DF|0387FE|038337|037E5E|16679C)_iiif_1-14$", "Ido (Nuva adresaro dokumentizita, Verdun-sur-Meuse 1909–1910: a list of Idists; its title page stamped «Ido Societo Progreso»)"),
    (r"^progres$", "Idiom Neutral (Progres, St Petersburg 1906–1908, «organ de Grup Neutralparlant»; BPEAPE's «Progres», entry 11222, is a Warsaw paper of 1931, not this)"),
    # cupel23 (signed 2026-11-07), the general press: each for one obituary, presence only
    (r"^ONB_kra_", "the general press (Dziennik Krakowski, a Polish daily, by its masthead, 24 Feb 1897)"),
    (r"^przeglad-tygodniowy-", "the general press (Przegląd Tygodniowy, a Warsaw weekly, by its masthead, R. 32, 1897, no. 9)"),
    # cupel24a (signed 2026-11-15)
    (r"^kosmopolan_|^volapukan belganik_", "Volapük (Kosmopolan, Sydney 1891–1897; Volapükan belgänik 1894–1896)"),
    (r"^bolak\.part$", "La Langue Bleue (Bolak's list of adherents, 1901, cut from the copy bound with his grammar)"),
    (r"^(The_Japan_Daily_Mail|The_Gospel_in_All_Lands|Japan_Times_Weekly_Edition)\.part$", "the general press (McKenzie's three snippets: The Japan Daily Mail 1893, The Gospel in All Lands 1890, The Japan Times 1913)"),
    (r"^japanchristian30unknuoft$", "a missionary yearbook in English (The Japan Christian Year-Book, 30th volume, 1932; its Esperanto matter a few pages)"),
    # cupel27a (signed 2026-11-22 16:1x)
    # cupel26b (signed 2026-12-04 01:12), Morozov's Volapük files: the periodicals, by their mastheads in the C1 look
    # (sources/cupel-batch-26b/c1-look/COLLATED.tsv) and the scope's names (C10-PROPOSAL.md); the books keep no title or
    # BPEAPE entry, as cupel26a's books
    (r"^(Vpagased_Obhlidal_|Vpagased_jvabaqnik_|Correspondenz_1889$|Gased_bevuqnetik_|Vpel_nedaqnik_|Vp_nolik_e_nepaletik_|Nunal_1889_|Vp_Rivista_Milano_|Vp_Nogan_Pakamakluba_zenodik|Nuqns_1896$|Haastert_Vpabled$|Zuqlags_1893$)",
     "Volapük (cupel26b's periodicals, 1884–1896: Volapükagased, Wien; Volapükagased jvabänik; Internationale Correspondenz, Bielefeld; Gased Bevünetik, St. Louis; Vpel nedänik; Volapükan nolik e nepaletik; Nunal and Volapük, Milan; the Pakamaklub's Nogan, Milan; Nüns, Graz; Haastert's Volapükabled, 1884; the Academy's Zülags, 1893–1895)"),
    # cupel26a's Jespersen card (the editor 2026-12-04 01:3x): the language table of 2026-12-03 on
    # lists the gate's «esperanto, danish», read off the handwriting's OCR, before the declared «ido», and lost it its
    # «none: Ido»; the card is Ido by cupel26a's C1 look (2026-11-30) and the vision reading vr68
    (r"^karte-von-otto-jespersen-an-karl-janotta-1914-onb11339e48$", "Ido (Jespersen's handwritten card to Janotta, 3 Oct. 1914: cupel26a's C1 look of 2026-11-30 and the vision reading vr68)"),
    (r"^Internacia_oficejo_por_tradukoj_en_esper numero [123]$", "Ido (the bulletins of Harold Tarry's Internacia Oficejo por Tradukoj en Esperanto kaj Ida Lingvo, «Esperanto reformita», Paris 1907, in French and Ido: n-o 1 the «Unesma Bulteno», Nov. 1907, with the «Comparaison de Gramatiko da IDO et ESPERANTO»; n-o 3 the «Triesma Bulteno»; C6.4.1's looks, sources/cupel-batch-27a/BATCH.md, and n-o 3's wrapper)"),
    # cupel 31 (signed 2026-12-13 00:06), the general press as cut for Hachette (Ezri 00:12: Ezri described these
    # items as cuttings from newspapers and not as runs of a single periodical; as cupel23's obituaries): each cutting from a different paper, French, Belgian, Swiss,
    # German and others, the paper named on the agency's slip, not in the catalogue
    (r"^onb-hachette-[0-9A-F]{8}-\d{4}$", "the general press (press clippings, 1898–1915, cut by the agencies for Hachette: the ÖNB's Hachette collection, sources/onb-hachette-1898-1915/CLIPPINGS.tsv)"),
    # cupel 32 (signed 2026-12-14 22:52): the yearbooks BPEAPE does not name (Miles 23:0x, against bpeape-entries.tsv)
    (r"^UEA-Jarlibro-19(2[1-9]|3[0-6])$", "the UEA yearbook 1921–1936, not named in BPEAPE («Jarlibro», from 1924 «Jarlibro de la Esperanto-Movado»): BPEAPE's entry 7121 is the 1920 volume alone, and no entry names the later volumes, cited only as sources («Jarlibro de UEA, 1926»)"),
    (r"^iel-jarlibro-|^UEA-Jarlibro-1946-II$", "the IEL yearbook, not named in BPEAPE («Jarlibro de la Internacia Esperanto-Ligo»): BPEAPE's entry 7123 is the 1938 volume alone (Heronsgate), and no entry names 1937, 1939, 1945 or 1946"),
]
LANG_OUTSIDE = {"ido": "Ido", "occidental": "Occidental", "novial": "Novial", "latino-sine-flexione": "Latino sine flexione"}
# A TITLE FOR A RUN BPEAPE DOES NOT NAME (2026-10-24, the editor 22:2x on La Genizo's OSR page, its list of the signed
# periodicals built from this table's titles: the item table has no titles for some runs, which needs fixing, and he
# asked whether 74 checked periodicals were all). By the title_key; only where no BPEAPE row gave a title, and no
# BPEAPE number is set or implied. The Volapük and Ido runs (outside BPEAPE) and runs BPEAPE has but no row matches yet.
TITLE_BY_KEY = {
    "anno_e2s": "Volapükabled", "levolapuk": "Le Volapük", "kosmopolan": "Kosmopolan", "el_volapuk": "El Volapük",
    "cogabled": "Cogabled", "mulapenad_nebolitik": "Mulapenad nebolitik", "nuns_blefik": "Nuns blefik",
    "nunel_valemik": "Nunel valemik", "volapukisten": "Volapükisten", "vp_monthly_boston": "The Volapük Monthly",
    "vpaflen_jveizik": "Volapükaflen jveizik", "vpaklubs": "Vpaklubs", "sionsharfe": "Sionsharfe",
    "labelgasonorilo": "La Belga Sonorilo", "anno_e4a": "Espero Katolika", "esperokatolika": "Espero Katolika",
    "anno_e1t": "Nederlanda Katoliko", "anno_e3g": "Brazila Esperantisto", "bultenoliberapenso": "Bulteno de Libera Penso",
    "liberapenso": "Libera Penso", "scholaetvita": "Schola et Vita", "anno_e1e": "Helvetia", "anno_e0g": "Kosmoglott",
    "mondo": "Mondo", "ido_saluto": "Ido-Saluto", "ido-saluto": "Ido-Saluto", "suisian.idisto": "Suisian Idisto",
    "romanal": "Romanal", "esperantista_movado": "Esperantista Movado", "espero.pacifista": "Espero Pacifista",
    "oficialajarlibro": "Oficiala Jarlibro", "lingvo.internacia.literatura.aldono": "Lingvo Internacia: Literatura Aldono",
    "esperantouea": "Esperanto (UEA)", "lalumo": "La Lumo", "lesperanto": "L’Esperanto",
    "the australian esperantist": "The Australian Esperantist",
    # the editor 22:4x (signed 2026-10-02)
    "novialiste": "Novialiste",
}
TITLE_BY_ITEM = [   # (2026-10-24 23:0x) the Volapük runs of cupel15–16 filed by volume, named as the source register names them
    (r"^nogan_vpik_yelod", "Nogan volapükik"), (r"^volaspodel", "Volaspodel"), (r"^vpan_nolik_", "Volapükan nolik"),
    (r"^nunal[._]nulik", "Nunal nulik"), (r"^jveizapot", "Jveizapot"), (r"^volapükan\.melopik|^volapukan\.melopik", "Volapükan Melopik"),
    (r"^rund_um_die_welt_y\d", "Rund um die Welt (Volapük)"), (r"^mittheilungen_", "Mittheilungen der Weltsprache-Vereine"),
    (r"^vom_guten_das_beste", "Vom Guten das Beste"), (r"^vpagased_lostanik", "Volapükagased lostanik"),
    (r"^vpabled_talik|^Volapukabled_talik", "Volapükabled tälik"), (r"^volapuk_journal_london", "Volapük Journal"),
    (r"^kosmopolan_contents", "Kosmopolan"), (r"^vpaflen_jveizik", "Volapükaflen jveizik"),
    # cupel19c (signed 2026-10-31), outside BPEAPE: the Ido address list and the Idiom Neutral paper
    (r"^13(0388DF|0387FE|038337|037E5E|16679C)_iiif_1-14$", "Nuva adresaro dokumentizita"), (r"^progres$", "Progres"),
    # cupel23 (signed 2026-11-07), the general press, outside BPEAPE
    (r"^ONB_kra_", "Dziennik Krakowski"), (r"^przeglad-tygodniowy-", "Przegląd Tygodniowy"),
    # cupel24a (signed 2026-11-15), outside BPEAPE
    (r"^volapukan belganik_", "Volapükan belgänik"), (r"^bolak\.part$", "Bolak's list of adherents (La Langue Bleue)"),
    (r"^The_Japan_Daily_Mail\.part$", "The Japan Daily Mail"), (r"^The_Gospel_in_All_Lands\.part$", "The Gospel in All Lands"),
    (r"^Japan_Times_Weekly_Edition\.part$", "The Japan Times (weekly edition)"),
    (r"^japanchristian30unknuoft$", "The Japan Christian Year-Book"),
    # Quark's delivery report, the parser gap (Miles, 2026-11-20 17:0x; the editor): two Volapük items untitled,
    # their titles from sources/_INVENTORY.md (`volapuk.journals/`, the 's-Gravenhage Volapükabled of 1884–1885, not
    # Schleyer's ANNO run) and geniza/volapuk-iespa-vs-temerov-2026-11-11.md (temerov's 1889 issue)
    (r"^volapükabled$|^volapukabled$", "Volapükabled, in en over de wereldtaal"),
    (r"^timapenad_dan_novegan", "Timapenäd Volapükik plo Dän e Norgän"),
    # cupel27a (signed 2026-11-22 16:1x), outside BPEAPE: the masthead of each wrapper («Internacia Oficejo por Tradukoj
    # en Esperanto kaj Ida Lingvo», «… BULTENO (N …)»)
    (r"^Internacia_oficejo_por_tradukoj_en_esper numero [123]$", "Bulteno de la Internacia Oficejo por Tradukoj en Esperanto kaj Ida Lingvo"),
    # cupel26b (signed 2026-12-04 01:12), outside BPEAPE: the Volapük periodicals by their mastheads (C1 look) or, unread
    # there, the scope's names (C10-PROPOSAL.md)
    (r"^Vpagased_Obhlidal_", "Volapükagased (Wien)"), (r"^Vpagased_jvabaqnik_", "Volapükagased jvabänik"),
    (r"^Correspondenz_1889$", "Internationale Correspondenz (Bielefeld)"), (r"^Gased_bevuqnetik_", "Gased Bevünetik (St. Louis)"),
    (r"^Vpel_nedaqnik_", "Vpel nedänik"), (r"^Vp_nolik_e_nepaletik_", "Volapükan nolik e nepaletik"),
    (r"^Nunal_1889_", "Nunal (Milano)"), (r"^Vp_Rivista_Milano_", "Volapük (Milano)"),
    (r"^Vp_Nogan_Pakamakluba_zenodik", "Nogan Pakamakluba zenodik Volapüka plo Täl (Milano)"), (r"^Nuqns_1896$", "Nüns (Graz)"),
    # cupel 32 (signed 2026-12-14 22:52), outside BPEAPE: the titles off each file's title page or cover
    (r"^UEA-Jarlibro-192[1-3]$", "Jarlibro (UEA)"), (r"^UEA-Jarlibro-1935$", "Jarlibro de la Esperanto-Movado (Suplemento al la eldono 1934)"),
    (r"^UEA-Jarlibro-(192[4-9]|193[0-46])$", "Jarlibro de la Esperanto-Movado"), (r"^iel-jarlibro-|^UEA-Jarlibro-1946-II$", "Jarlibro de la Internacia Esperanto-Ligo"),
]
# THE BOOKS' TITLES (the editor 2026-12-04 01:4x, of cupel26a's and cupel26b's
# books, untitled until then). By the exact item name. Square brackets mark a title supplied, not read whole off the
# title page: from the file's name, the source's record or Morozov's site where page 1 is illegible or cut.
_TITLES_EXACT = {
    # cupel26a: the ÖNB's catalogue titles (ocr/runs/CUPEL26-ONB-COUTURAT-REVIEW-2026-11-30.md, by the ÖNB id each
    # name ends in), cut where that file cuts them; the Dresden album from sources/_INVENTORY.md
    "a-plea-for-an-international-language-1905-onb1003c768": "A plea for an international language",
    "al-la-membroj-de-la-lingva-komitato-1908-onb101f7337": "Al la membroj de la Lingva Komitato",
    "bidrag-til-belysning-af-sprgsmaalet-om-et-internationalt-spr-1905-onb100198f3": "Bidrag til belysning af spørgsmaalet om et internationalt sprog",
    "brief-von-louis-couturat-an-karl-janotta-1914-onb11339d92": "Brief von Louis Couturat an Karl Janotta",
    "comment-les-esperantistes-ecrivent-l-histoire-1910-onb101dea1f": "Comment les espérantistes écrivent l'histoire",
    "compte-rendu-des-travaux-du-comite-15-24-octobre-1907-1910-onb101f64c9": "Compte rendu des travaux du Comité (15-24 octobre 1907)",
    "cu-unu-lingvo-internacia-au-tri-respondo-al-sro-prof-diels-1907-onb1002606f": "Ĉu unu lingvo internacia aŭ tri? Respondo al sro prof. Diels",
    "dekunua-universala-kongreso-de-esperanto-esperantista-dokume-1917-onb1001b2cf": "Dekunua Universala Kongreso de Esperanto (Esperantista dokumentaro I, Oficiala parto, Sekcio A, Kongresoj, 12 …)",
    "die-internationale-hilfssprache-1902-onb1000e31c": "Die internationale Hilfssprache",
    "die-internationale-hilfssprache-1903-onb10002506": "Die internationale Hilfssprache",
    "die-internationale-hilfssprache-1905-onb1003c78a": "Die internationale Hilfssprache",
    "die-internationale-sprache-1902-onb1003c6a8": "Die internationale Sprache",
    "eine-weltsprache-oder-drei-antwort-an-herrn-professor-diels-1907-onb10007e14": "Eine Weltsprache oder drei? Antwort an Herrn Professor Diels",
    "esperantistaj-portretoj-dresden-1908": "Esperantistaj portretoj: memoraĵo de la Kvara Kongreso de Esperanto, Dresden, 22 de aŭgusto 1908",
    "etude-sur-la-derivation-dans-la-langue-internationale-1910-onb10262e2c": "Étude sur la dérivation dans la langue internationale",
    "extraits-de-l-histoire-de-la-langue-universelle-1904-onb10020ab8": "Extraits de l'histoire de la langue universelle",
    "karte-von-otto-jespersen-an-karl-janotta-1914-onb11339e48": "Karte von Otto Jespersen an Karl Janotta",
    "l-abbe-peltier-et-l-ido-aux-esperantistes-catholiques-1910-onb101deb09": "L'abbé Peltier et l'Ido aux espérantistes catholiques",
    "l-esperanto-commercialise-ou-les-aveux-de-m-bourlet-1912-onb101f72a2": "L'Esperanto commercialisé ou les aveux de M. Bourlet",
    "l-ido-devant-la-science-1912-onb101f6fcf": "L'Ido devant la science",
    "la-verite-sur-l-ido-extrait-de-la-revue-ancienne-revue-des-r-1912-onb101f6f6a": "La vérité sur l'Ido (extrait de La Revue, ancienne Revue des Revues, 1er avril 1912)",
    "le-bluff-esperantiste-1914-onb101f72dd": "Le bluff espérantiste",
    "les-vrais-principes-de-la-langue-auxiliaire-etude-pratique-d-1908-onb10b83b3b": "Les vrais principes de la langue auxiliaire: étude pratique dédiée à tous, mais surtout …",
    "lingvaj-respondoj-esperantista-dokumentaro-i-oficiala-parto-1913-onb10023321": "Lingvaj respondoj (Esperantista dokumentaro I, Oficiala parto, Sekcio B, Lingva Komitato, 8, nova serio)",
    "logikala-principi-di-la-derivado-respondo-ad-antido-1910-onb101f6f8c": "Logikala principi di la derivado (respondo ad Antido)",
    "o-jazyce-mezinarodnim-1906-onb131bf3f4": "O jazyce mezinárodním",
    "per-la-lingua-internazionale-1906-onb10029d4c": "Per la lingua internazionale",
    "rapport-sur-le-mouvement-tendant-a-la-creation-d-une-langue-1904-onb100037bf": "Rapport sur le mouvement tendant à la création d'une langue auxiliaire internationale …",
    "rapport-sur-les-progres-de-l-idee-de-la-langue-international-1904-onb10012251": "Rapport sur les progrès de l'idée de la langue internationale",
    "specimeni-1908-onb101f6f73": "Specimeni",
    "sur-la-langue-internationale-1902-onb1000248b": "Sur la langue internationale",
    # cupel26b: page 1 of each (the chosen OCR reading), else Morozov's site (dowse/CUPEL29-MOROZOV-TRIAGE-2026-11-30.md)
    # or the C1 look (sources/cupel-batch-26b/c1-look/COLLATED.tsv); the two periodicals Haastert's and the Zülags
    "077-X65o_1iezyGosB": "[A list of Volapükists, ed. Wilh. Hansen, Volapük teacher, Köbenhavn 1887]",
    "159-5pVq_NtkWdDK7r": "Volapük progressing? (reprinted from the Banbury Guardian, 5 Dec. 1889)",
    "1879_gids_1899_Ned": "1879 – Gids 1899 – voor de Internationale Jubileums-Tentoonstelling ter gelegenheid van het 20-jarig bestaan [van Volapük]",
    "304-6qYq_v9UExr3wJ": "[Reports of the Committee appointed to examine the scientific value of Volapük], American Philosophical Society, 1887–1888",
    "Album mit Volapuqkisten-Portraits": "[Album mit Volapükisten-Portraits]",
    "AmericanPhilosophicalSociety": "[Nature, 9 August 1888, on the American Philosophical Society's reports on Volapük]",
    "Balif_mekom": "Statuds volapükakluba valemik nedänik «Balif mekom validi»",
    "Colling_Vortrag_BSB": "[Volapük], sein Wesen und seine Bedeutung für Jedermann, besonders in Handel und Gewerbe, Kunst und Wissenschaft (Vortrag, A. Colling, 1899)",
    "Ein_Wort_zur_Aufklaqrung": "Ein Wort zur Aufklärung",
    "Erste Weltspracheversammlung_1884": "Die erste Weltsprachversammlung zu Friedrichshafen am Bodensee (aus der Nürnberger Presse, Nr. 262, 18. September 1884)",
    "Fed_Vpaklubas_Bayaqnik_1887-89": "Bericht des Landesverbandes Bayerischer Weltsprachevereine über seine Thätigkeit vom 30. März 1887 bis zum 1. Februar 1889",
    "Finasek_vpakluba_Graz": "Finasek zilaga vpakluba zenodik plo Stirän in Graz",
    "Francisco-Valdomiro-Lorenz": "Francisco Valdomiro Lorenz",
    "Haastert_Vpabled": "Volapükabled, in en over de wereldtaal",
    "Hoja_Certificada_Iparraguirre": "Hoja certificada de los méritos y servicios del catedrático D. Francisco Fernández Iparraguirre",
    "II_Congresse_Bericht_1887": "[Bericht] über den II. internationalen Congress der Volapükisten, abgehalten in München am 7. bis 9. August 1887",
    "Ils_Referat_Friedrichshafen_1884": "[Referat über die allgemeine Versammlung der Volapükisten zu Friedrichshafen, 1884], Jacob Ils",
    "Intern_Weltsprache-Mission": "[Internationale Weltsprache-Mission]: Gratis-Beilage zu den Kolonisten-Karten (E. Herbst, 1889)",
    "Iparraguirre_Lasam_in_Muqnchen": "Lasam volapükelas in München (Uenod volapükik Spana, dokel Fernández Iparraguirre)",
    "Kaled vpelas plo yel 1888": "Kaled vpelas plo yel 1888 (fa Gross Karl, München 1888)",
    "Kerckhoffs_Yelabuk_2": "[Yelabuk] pedipedelas, yelod telid (Kerckhoffs, 1888–1889)",
    "Kerckhoffs_Yelabuk_pedipedelas": "[Yelabuk pedipedelas] (Plofed Kerckhoffs, 1887)",
    "Kniele_Yebalsuqp_1id_vpa": "Yebalsüp balid volapüka. Das erste Jahrzehnt: Entstehung und Entwicklung von Volapük (Rupert Kniele, 1889)",
    "Kobikam_in_Stuttgart_1887": "[Nunod dö kobikam valemik lulid vpakluba Vürtänik, Stuttgart 1887]: Berichte aus württembergischen Blättern",
    "Leipziger_Vpaklub_B": "[Bericht] über die vom Leipziger Volapükaklub [veranstaltete Ausstellung der Volapük-Literatur] (1888)",
    "Lesedam_bevuqnetik_vpa_1889": "[Lesedam bevünetik vpa] (Internationale Weltsprache-Mission, 1889)",
    "Moqjligheren af ett universalspraok": "Om möjligheten af ett universalspråk (F. Gustafsson, 1902)",
    "NAAPV_Report_of_the_Proceedings": "[Report of the Proceedings], North American Association for the Propagation of Volapük (1890)",
    "Nunod_kluba_plo_Stiraqn_1893": "Nunod dö dunof vpkakluba zenodik plo Stirän in klubayel balid (1891–1892), Graz 1893",
    "Nunod_vpakluba_Muqnchen_86-87": "Bericht des Weltsprachevereins München, Centralvereins für Bayern, über seine Thätigkeit vom 23. März 1886 bis 29. März 1887",
    "Nurnberge_Presse_1884": "Auszug aus der Nürnberger Presse, Nr. 334 vom 29. November 1884: Die Verbreitung des Volapük über die ganze Erde",
    "Pasilingua_Vp_Lingva_internacia": "Drei Weltsprach-Systeme: Pasilingua – Volapük – La lingvo internacia (P. Steiner, 1889)",
    "Satzungen_Vpaklub_Muqnchen": "Satzungen für den Volapükaklub «München», klub zenodik Bayäna",
    "Schleyer_Statuten": "Statuten für den Zentral-Weltsprachverein für Deutschland (Volapükaklub lezenodik Deutäna)",
    "Spielmann_Almanach-89": "[Kaled volapüka fa Spielmann, yelod telid] (1889)",
    "Spielmann_Vp-Almanach_1888": "Lekaled volapüka plo yel balmil jöltum jölsejöl (Spielmann Sigmund, 1888)",
    "Statuds_Leipzig_1887": "Statuten des Weltsprachevereins Leipzig, gegründet 1887",
    "Statuds_Urach": "[Statuds volapükakluba in Urach] (1889)",
    "Statuds_ela_Concordia": "Statuten des internationalen Ansichtskartensammlerverbandes für Volapükisten «Concordia»",
    "Statuds_kluba_in_Leitmeritz": "Statuds volapükakluba in Leitmeritz",
    "Statuten des Vpaklub zenodik Loqstaqna_1888": "Statuten des Österreichischen Centralvereines für Volapük (Volapükaklub zenodik Löstäna), Wien",
    "Statuten-Mannheim": "Statuten des Weltsprache-Vereins (Volapükaklub) Mannheim",
    "Statuten_Graz": "Statuten des Weltsprache-Centralvereines für Steiermark in Graz",
    "Statuten_Muqnchen": "Statuten des Weltsprache-Vereins (Volapükaklub) München (1886)",
    "Statuten_des_wissenschaftlichen": "Statuten des wissenschaftlichen Weltsprachevereines «Volapük» in Wien",
    "Statuto del pakamaklub in Napoli_1890": "Statuto del Pakamaklub Volapüka, Associazione per la propaganda del Volapük, Napoli (1890)",
    "Stempfl_Ueber_Weltsprache_und_Vp": "Ueber Weltsprache und Volapük (Stempfl)",
    "Tapuqk_1896": "Tapük ta kadem bevünetik sonemik e ta ployeg vipüka nulik / Protest gegen die sogenannte internationale Volapük-Akademie und gegen deren neues Weltspracheprojekt (1896)",
    "Ugarte_Proceso_de_la_Lengua_Universal": "[Proceso] de la [lengua universal] (Nicolás de Ugarte, 1888)",
    "Volapuqktour": "Eine Volapüktour, von Cz. (1898)",
    "Vpakaled_1886": "[Volapükakaled 1886]",
    "Vpaklub_Hannover_1890": "[Statuds] volapükakluba «Hannover» (1888, revised 1890)",
    "Vpaklub_kademik_Muqnchen_1888": "[Bericht des Akademischen Weltsprache-Vereins München] (1888)",
    "Vpaklub_kademik_Muqnchen_1889": "Bericht des Akademischen Weltsprache-Vereins München (1889)",
    "Wolter_Statuten_1885": "Allgemeiner Weltsprache-Verein: Statuten der Sektion Nord-Deutschland (1885)",
    "Yelabuk_kluba_beljaqnik_I": "Yelabuk volapükakluba beljänik, yelüp balid (1889)",
    "Yelabuk_vpakluba_nedaqnik_1890": "Yelabuk volapükakluba valemik nedänik «Balif mekom validi» (1890)",
    "Zuqlags_1893": "Zülags, Kadem bevünetik volapüka (1893–1895)",
    "Бик_Отзывы_реферат".encode("utf-8").decode("latin-1"): "Отзывы печати о международном языке «Volapük»: реферат, читанный в Московской городской думе 18 октября 1887 года (Е. Бик)",
    "Международная_миссия_волапюка_1891".encode("utf-8").decode("latin-1"): "[Международная миссия всемирного языка] (1891)",
}
TITLE_BY_ITEM += [("^" + re.escape(k) + "$", v) for k, v in _TITLES_EXACT.items()]
# cupel34a (signed 2026-12-24 04:15; Miles): each read off its title page, running head or the source's record
TITLE_BY_ITEM += [("^" + re.escape(k) + "$", v) for k, v in (
    ('englert-hodler-pacisma-sinteno-2020', 'Hector Hodler: Une posture pacifiste / Pacisma sinteno (Marine Englert, 2020)'),
    ('richardson-shamrocks-on-the-tanana-2009', "Shamrocks on the Tanana: Richard Geoghegan's Alaska (David Richardson, 2009)"),
    ('stevenson-steele-galerio-de-esperantistoj-en-australio-2022', 'Galerio de esperantistoj en Aŭstralio (Charles Stevenson kaj Katarina Steele, 2022)'),
    ('ross-esperanto-en-australio-1985', 'Esperanto en Aŭstralio (1905–1985): historio de AEA (Ray Ross, 1985)'),
    ('hoen-1939-dertig-jaren-katholieke-esperanto-beweging-nederland', 'Dertig jaren: historie van de Katholieke Esperanto-beweging in Nederland (Nico Hoen jr., 1939)'),
    ('lloyd-esperanto-language-practically-considered-1904', 'The Esperanto Language, Practically Considered and Described (R. J. Lloyd, 1904)'),
    ('talmey-auxiliary-language-question-1938', 'The Auxiliary Language Question (Max Talmey; reprinted from The Modern Language Journal XXIII, no. 3, December 1938)'),
    ('wallon-esperanto-stenographie-1928', 'Zur Geschichte der Esperanto-Stenographie (K. Wallon; Deutsche Stenographen-Zeitung 43, 1928, pp. 196–200, 230–231)'),
    ('personalidad-obra-federico-villarreal.part', 'La personalidad y la obra de Federico Villarreal'),
    ('annales-societe-academique-nantes-1905-1906.part', 'Annales de la Société Académique de Nantes et du Département de la Loire-Inférieure (1905–1906)'),
    ('revista-de-ciencias-lima-1903-1904.part', 'Revista de Ciencias (Lima, 1903–1904)'),
    ('revista-instituto-estudios-alicantinos-32-1981.part', 'Revista del Instituto de Estudios Alicantinos 32 (1981): Fernando Rodríguez de la Torre, «Vida y obra de Vicente Inglada Ors (1879-1949)»'),
    ('teosoficheskoe-obozrenie-1907-1908.part', 'Теософическое обозрение (1907–1908)'),
    ('genealogysk-jierboek-1957.part', 'Genealogysk Jierboek (1957)'),
    ('tolnamegyei-kozlony-1903-02-19-p3', 'Tolnamegyei Közlöny (1903-02-19)'),
)]
# cupel35 (signed 2026-12-24 17:59; Miles): each as the editor signed its siglum (SIGLA-REVIEW-2026-12-24-ezri-cupel35.md), read off the scans
TITLE_BY_ITEM += [("^" + re.escape(k) + "$", v) for k, v in (
    ('ludovikito-la-franca-periodo', 'La franca periodo de Esperanto kaj Louis de Beaufront (PVZ, kajero 6-bis; Ludovikito, 1988)'),
    ('ludovikito-leteroj-de-sebert', 'Leteroj de Sebert al Ludoviko: detala raporto pri la Delegacia afero (PVZ, kromkajero 6; Ludovikito, 1990)'),
    ('ludovikito-kial-ludoviko-abdikis', 'Kial Ludoviko abdikis? Leteroj de Sebert al Ludoviko (2) (PVZ, kromkajero 7; Ludovikito, 1990)'),
    ('ludovikito-postrikolto-de-ludovikajhoj', 'Postrikolto de ludovikaĵoj (PVZ, kajero 10; Ludovikito, 1985)'),
    ('ludovikito-preparado-de-la-bulonja-kongreso', 'La preparado de la bulonja kongreso: laŭ korespondaĵoj ĉirkaŭ Michaux (Ludovikito; the disc Nove elfositaj 4 dokumentoj, 1, 2011)'),
    ('ludovikito-carlo-bourlet-kaj-la-revuo', 'Carlo Bourlet kaj la revuo (Ludovikito, 1992; the disc Nove elfositaj 4 dokumentoj, 2)'),
    ('ludovikito-1917-forpasis-nia-majstro', '1917, forpasis nia majstro (Ludovikito, 1991; the disc Nove elfositaj 4 dokumentoj, 3)'),
    ('ludovikito-dummilitaj-esperoj', 'Dummilitaj esperoj (Ludovikito, 1991; the disc Nove elfositaj 4 dokumentoj, 4)'),
    ('novobilsky-francisko-valdomiro-lorenz-2017', 'Francisko Valdomiro Lorenz: Atesto pri la vivo kaj verko de eksterordinara homo (Vlastimil Novobilský, 2017)'),
    ('banet-fornalowa-antoni-grabowski', 'Antoni Grabowski: eminenta Esperanto-aganto (Zofia Banet-Fornalowa, 2nd edition, 2002)'),
    ('chippindale-pado-al-paradizo-2018', 'Pado al Paradizo: Clarence Bicknell kaj la Valo de la Mirindaĵoj (Christopher Chippindale, 2018)'),
    ('hoen-emile-peltier', 'Emile Peltier, apostolo de katolika esperantismo (N. G. Hoen, 1963)'),
    ('glueck-el-la-klasika-periodo-1937', 'El la klasika periodo de Esperanto (Grabowski kaj Kabe) (Julius Glück, 1937)'),
    ('antoine-theophile-cart-1998', 'Antoine Théophile Cart, 1855–1931 (Daniel Pradeau and others, 1998)'),
    ('emanuelsson-valdemar-langlet-1999', 'Valdemar Langlet – en glömd hjälte? (Agneta Emanuelsson, 3rd edition, 2002)'),
    ('szilagyi-paulo-lengyel-1988.part', 'Paŭlo Lengyel: esperantista presisto, ĵurnalisto, akademiano (Mihály Szilágyi, 1988; the Esperanto part)'),
)]
# pages read by eye for hand lines (Miles, 2026-12-24): the editor's photographs, and what a correspondent sent
TITLE_BY_ITEM += [("^" + re.escape(k) + "$", v) for k, v in (
    ('review-of-reviews-1906-03', 'The Review of Reviews (London), March 1906'),
    ('review-of-reviews-1906-04', 'The Review of Reviews (London), April 1906'),
    ('review-of-reviews-1906-05', 'The Review of Reviews (London), May 1906'),
    ('wakuuttaja-1910-n5-6', 'Wakuuttaja (Helsinki), 1910, nos. 5–6'),
    ('wakuuttaja-1910-n11-12', 'Wakuuttaja (Helsinki), 1910, nos. 11–12'),
    ('finsk-tidskrift-1888-1', 'Finsk Tidskrift (Helsinki), 1888, first half'),
    ('geni-gustafsson-fredrik-wilhelm', 'Geni: Fredrik Wilhelm Gustafsson (1860–1910)'),
    ('geni-gustafsson-per-wilhelm', 'Geni: Per Wilhelm Gustafsson (1897–1918)'),
    ('reports-of-patent-cases-1894-v11', 'Reports of Patent, Design, and Trade Mark Cases 11 (London, 1894)'),
    ('reports-of-patent-cases-1898-v15', 'Reports of Patent, Design, and Trade Mark Cases 15 (London, 1898)'),
    ('reports-of-patent-cases-1900-v17', 'Reports of Patent, Design, and Trade Mark Cases 17 (London, 1900)'),
    ('mitcham-tandem-hoveler', "Mitcham History Notes: Fry's Metal Foundries, Ltd."),
)]

# ORIGIN (as the proposal on citable hits asks, an internal record, 2026-10-08, not published: the source's own names,
# not only ours): where a file came from, only as a record states it.
# The archive.org fetches keep a per-folder `_INDEX.md` (file · archive.org identifier · date …); a corpus PDF is named by
# its identifier, so a stem found there is an archive.org item. The index's own header says when the uploads are
# Bitarkivo.org's. ANNO files carry ANNO's title code; the second copies name their source (COPIES).
SOURCES = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza", "sources")


# Origins stated once for a whole run, where no per-file record exists; quoted from the record that states them.
ORIGIN_STATED = [
    # cupel23 (signed 2026-11-07), each as sources/_INVENTORY.md and sources/_WEB-DOWNLOADS.tsv record it
    (r"^HispanaEsperantisto_1919_n025_jan$", "archive.org, https://archive.org/details/HispanaEsperantisto_1919_n025_jan"),
    (r"^ONB_e2j_19300131$", "ÖNB / ANNO, title code e2j, https://anno.onb.ac.at/cgi-content/anno?aid=e2j&datum=19300131, downloaded by the editor"),
    (r"^ONB_kra_18970224$", "ÖNB / ANNO, title code kra, https://anno.onb.ac.at/cgi-content/anno?aid=kra&datum=18970224, downloaded by the editor"),
    (r"^przeglad-tygodniowy-1897-no09$", "the University of Warsaw's digital library, downloaded by the editor (the URL not recorded)"),
    (r"^couturat-leau-1908-", "Wikimedia Commons, by https://fr.wikisource.org/wiki/Livre:Couturat,_Leau_-_Les_nouvelles_langues_internationales,_1908.pdf"),
    (r"^esperanto-triumfonta-1923-no-156$", "Bitarkivo, https://tempa.bitarkivo.org/gazetoj/EsperantoTriumfonta/esperanto-triumfonta-jurnalo-internacia-universale-sendependa-1923-no-156.pdf"),
    (r"^Espero\.de\.Katalunjo$", "ÖNB, https://data.onb.ac.at/rep/1003C272, downloaded by the editor"),
    (r"^Kataluna\.nacio\.1909\.apr$", "ÖNB / ANNO, title code e6b, downloaded and named by the editor"),
    (r"^klubaj\.raportoj\.vieno$", "ÖNB, https://data.onb.ac.at/rep/1001CE20, downloaded by the editor"),
    (r"^ruslanda\.adresaro$", "ÖNB, https://data.onb.ac.at/rep/131C9E4F, downloaded by the editor"),
    (r"^EsperantoKajLaBlinduloj$", "ÖNB, https://data.onb.ac.at/rep/13162CB9, downloaded by the editor"),
    (r"^internacia\.revuo\.medicina$", "ÖNB, https://data.onb.ac.at/rep/117C81DF, downloaded by the editor"),
    (r"^(stojan-bibliografio-1929|dulichenko-1990-)", "placed by the editor 2026-11-05 (sources/_INVENTORY.md)"),
    (r"^Esperanto-UEA_(1918_n219|1921_n245|1929_n342|1936_n425|1937_n442|1938_n462|1940_n486|1942_n491|1946_n0497|1960_n0653|1970_n0775|1980_n0892)", "archive.org or Bitarkivo, this file's own URL in sources/_WEB-DOWNLOADS.tsv (web-2026-11-06-obit-issues/)"),
    (r"^Filipina_Esperantisto$", "a Google Books PDF of the University of Michigan's bound volume (sources/_INVENTORY.md), one item as bound (the editor, 2026-11-06, cupel23): Filipina Esperantisto to PDF 440; Esperantisten (Sala), September 1908, no. 9, from PDF 441; The British Esperantist no. 47, November 1908, from PDF 461; Antaŭen Esperantistoj, November 1908, from PDF 487; Pola Esperantisto, 1908, from PDF 506"),
    (r"^RuslandaEsperantisto1905\.2$", "archive.org / Bitarkivo (sources/_INVENTORY.md, Ruslanda Esperantisto: «1905.2 from archive.org/bitarkivo»)"),
    (r"^RuslandaEsperantisto1910\.(1|2-3)$", "Bitarkivo, tempa.bitarkivo.org JPEG spreads, assembled 2026-09-12 (sources/_INVENTORY.md; the downloads kept as sources/ruslanda_esperantisto_1910_n_*_pbf.zip)"),
    (r"^(Lingvo Internacia |LEsperantiste\.|larevuo\.|juna\.esperantisto\.|ondodeesperanto\.|lamarto\.|RuslandaEsperantisto)",
     "ÖNB, downloaded issue by issue by the editor (2026-10-08: all of them from ÖNB, each downloaded by the editor); per-issue URLs not recorded"),
    (r"^EsperantoTriumfonta\.", "Bitarkivo, tempa.bitarkivo.org (sources/_INVENTORY.md: «from `tempa.bitarkivo.org`, named `EsperantoTriumfonta.<yyyy>.<nnn>.pdf`»; Bitarkivo's own file names not recorded)"),
    (r"^MezhdunarodnyjJazyk_", "BitArkivo / ÖNB, fetched by the editor 2026-10-03 (geniza-source-register-2026-08-31.md, «the Soviet Esperanto press»)"),
]


PAGE_MAP = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza", "ocr", "runs", "OCR-PAGE-MAP.tsv")


def from_page_map():
    """item → (first_text_page, pagination), from the page map (2026-10-08). first_text_page: the first PDF page that is
    neither front matter nor a digitiser's sheet (ruling 2: where the item would physically paginate from).
    pagination: «volume» when the item's first arabic printed number (read or extrapolated) is above 1 (it continues a
    numbering from earlier issues), «issue» when it is 1, empty when the map gives no arabic number."""
    out = {}
    if not os.path.exists(PAGE_MAP): return out
    by = {}
    for l in open(PAGE_MAP, encoding="utf-8"):
        if l.startswith("#") or l.startswith("item\t"): continue
        x = l.rstrip("\n").split("\t")
        if len(x) >= 4: by.setdefault(x[0], []).append((int(x[1]), x[2], x[3]))
    for c, rs in by.items():
        rs.sort()
        ftp = next((s for s, n, src in rs if src not in ("front", "skipped")), "")
        first = next((int(re.match(r"\d+", n).group()) for s, n, src in rs
                      if src in ("read", "iss", "vol", "count") and re.match(r"\d+", n or "")), None)
        pag = "" if first is None else ("volume" if first > 1 else "issue")
        out[c] = (str(ftp), pag)
    return out


def archive_ids():
    """stem → origin text, from the fetch records under sources/: (1) tempa.bitarkivo.org indexes (our file · Bitarkivo's
    own file name; the URL from the header's pattern); (2) archive.org indexes (our file · the item's identifier; the
    uploader Bitarkivo.org when the header says so); (3) identifier lists (IDENTIFIERS*.txt, one archive.org identifier
    a line; uploader not stated)."""
    import glob as _g
    out = {}
    for f in _g.glob(os.path.join(SOURCES, "**", "_INDEX*.md"), recursive=True):
        txt = open(f, encoding="utf-8", errors="ignore").read()
        rel = os.path.relpath(f, SOURCES); head = txt[:1500]
        tm = re.search(r"(https://tempa\.bitarkivo\.org/[^\s`<]*?)<original name>", head)
        if re.search(r"^\|\s*identifier\s*\|", txt, re.M | re.I):      # tools/ia-fetch-title.py's layout: identifier first
            for m in re.finditer(r"^\|\s*`([A-Za-z0-9._-]+)`\s*\|", txt, re.M):
                out.setdefault(m.group(1), f"archive.org: «{m.group(1)}», https://archive.org/details/{m.group(1)} (sources/{rel})")
            continue
        for m in re.finditer(r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|", txt, re.M):
            ours = re.sub(r"\.(pdf|txt)$", "", m.group(1)); theirs = m.group(2)
            if tm:
                out.setdefault(ours, f"Bitarkivo, tempa.bitarkivo.org: «{theirs}», {tm.group(1)}{theirs} (sources/{rel})")
            else:
                who = "Bitarkivo.org upload on archive.org" if re.search(r"bitarkivo", head, re.I) else "archive.org"
                o = f"{who}: «{theirs}», https://archive.org/details/{theirs} (sources/{rel})"
                out.setdefault(theirs, o); out.setdefault(ours, o)
    for f in _g.glob(os.path.join(SOURCES, "**", "IDENTIFIERS*.txt"), recursive=True):
        rel = os.path.relpath(f, SOURCES)
        for l in open(f, encoding="utf-8", errors="ignore"):
            x = l.strip().split()[0] if l.strip() else ""
            if re.fullmatch(r"[A-Za-z0-9._-]+", x):
                out.setdefault(x, f"archive.org: «{x}», https://archive.org/details/{x} (identifier list sources/{rel})")
    return out
LANG_TABLES = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza")


def primary_languages():
    import glob as _g
    tabs = sorted(_g.glob(os.path.join(LANG_TABLES, "OCR-TEXT-LANGUAGES-20*.tsv")))
    out = {}
    if not tabs: return out, None
    for l in open(tabs[-1], encoding="utf-8"):
        if l.startswith("#"): continue
        x = l.rstrip("\n").split("\t")
        if len(x) >= 2 and x[1]: out[x[0]] = x[1].split(",")[0]
    return out, os.path.basename(tabs[-1])

# A dotted title's label, once checked: "month" or "issue". Empty until each is checked against a cover or a
# catalogue; each entry to say how it was checked.
# A dotted label that names no issue, with the issue its masthead prints (stem → (issue, month, why)); the file keeps its
# name (renaming a source is the editor's ruling), the row says what it is.
LABEL_READ = {
    "EsperantoRuslando.1905.sennumera": ("1-2", "1", "the label «sennumera» (unnumbered) is the file's: its masthead reads N-ro 1–2, January 1905; "
                                         "a second copy of EsperantoRuslando.1905.1-2 (COPIES in tools/ocr-dowse.py; Ezri, 2026-10-24)"),
}
DOTTED = {   # "month", "month+issue" (numbered by month: «N-ro» = the month, seen), "issue" or "part" (a 50-page part of a volume, as the ÖNB split it); checked 2026-10-08 by Miles: page 1 of three files per title (geniza/sources/ocr-work/item-table-draft-2026-10-08/DOTTED-LABEL-CHECK-1.txt)
    "juna.esperantisto": "month+issue", # 1907.08, 1909.12, 1912.03: the cover's month (and its N-ro) = the label
    "ondodeesperanto": "month",         # 1911.01, 1912.11, 1914.05: the cover's month = the label
    "gentoesperanto": "month",          # 1913.3, .6, .11: the cover's month = the label
    "junaesperantisto": "month",        # 1911.3, .6, .10: the cover's month = the label
    "vochodekuracistoj": "month+issue", # 1909.8, 1910.4, 1911.1: «Nro» and the month both = the label (a monthly numbered by month)
    "esperanto": "month+issue",         # La Esperantisto 1891.1, 1891.10: «Nro» and the month = the label (only its dotted files are numeric)
    "esperantotriumfonta": "issue",     # labels 039–090 (a weekly): issue numbers
    "katalunaesperantisto": "issue",    # 1911.15 prints «N-ro 15»; labels run past 12
    "esperantoruslando": "issue",       # 1905.1-2 prints «N-ro 1–2», January 1905 (Miles 2026-10-24, Ezri's request; the run's two files)
    "kovnoesperanto": "issue",          # labels 13–36: issue numbers
    "lasunohispana": "issue",           # labels 1–78: issue numbers
    "kaukazaesperantisto": "issue",     # labels to 14 within 1910 (a semi-monthly): issue numbers
    # checked 2026-10-08 15:4x (approved by the editor), from each year's labels and the page map's printed ranges:
    "lesperantiste": "month+issue",     # 1–12 every year with a summer double (8-9 or 7-8) every year; May 1907 = «n° 5 (110)»
    "lamarto": "month",                 # 1910 holds only 11 and 12, and the paper began in Nov 1910 (BPEAPE n-ro 9272)
    "lingvo internacia": "part",        # the files are 50-page parts of the year's volume, printed ranges continuous
    "larevuo": "part",                  #   (1–50, 51–100 … 551–576): the ÖNB's split, not issues; «0», «0.1» and the
                                        #   high numbers are the volume's other matter, kept as filed
}

COLS = ["item", "title_key", "title", "bpeape", "volume", "year", "issue", "month", "day", "date",
        "label_as_filed", "parsed_by", "pagination", "first_text_page", "origin", "notes",
        # 2026-10-09 (the editor ruled that anything written before 1914 is primary, that this must be findable, and
        # that the year of authoring of the witness is crucial): the year of writing, what it rests on, and the kind by the rule. Books from
        # the newest geniza/ocr/runs/OCR-ITEM-DATES-*.tsv (tools/ocr-item-dates.py); periodical issues from their own year.
        "written", "written_from", "kind",
        # 2026-10-16 (an assistant's request, approved by the editor, who ruled that the keys list should include the
        # full citation rather than proliferate sources of truth): the item's KEY, a slug without spaces
        # that locators carry, pinned in OCR-ITEM-KEYS.tsv so it never changes on a re-run; and its CITATION, Chicago
        # author-date, from CITATIONS below. Added at the END so that readers of the table by column position are unchanged.
        "key", "citation"]

# THE KEYS (2026-10-16). geniza/OCR-ITEM-KEYS.tsv: item → key, one row an item, ONLY EVER ADDED TO (--assign-keys).
# A key once written is never recomputed: the slug rule may change, the key does not. The rule for a new item: the
# name folded to ASCII lower case, every run of other characters one «-», never shortened (a cut at 64 characters
# dropped the very part that told two issues apart: «… Esperantista Unio 1» and «… 2»); a key already taken gets
# «-2», «-3» … (by the items' sorted order). KEY_PINNED: a chosen key, used instead of the rule when the item is first
# keyed (for example «neves-parnaso-2018»); it does nothing to an item already keyed.
KEYS_TSV = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza", "OCR-ITEM-KEYS.tsv")
KEY_PINNED = {
    "Esperanto ed Ido_diferanta voyi adsur Parnaso": "neves-parnaso-ido-2018",
    "Esperanto kaj Ido_malsamaj vojoj sur Parnason": "neves-parnaso-eo-2019",
    # Neves's 35 comments on Trevor Steele's video lecture «La krizo de Ido» (2022), the Esperanto text and its Ido
    # translation (archive.org 35-komentoj-de-neves, 35-komenti-da-neves)
    "35_komentoj_de_Neves": "neves-steele-2022-35-komentoj-eo",
    "35_komenti_da_Neves": "neves-steele-2022-35-komenti-io",
    # cupel27b (the editor 2026-11-22 22:3x): Auld's 1984 Antologio as cut at C1, its file named by the download
    # (the rule's key would carry the hash and the library's name); matching the 1958 item's key
    "Esperanta Antologio, Poemoj 1887-1981 -- William Auld -- 1984 -- Universala Esperanto-Asocio -- b67575efb7d655f194ba516f16d447c6 -- Anna’s Archive.part": "auld-esperanta-antologio-1984",
}
# Parts named only by their number (2026-10-16: they would otherwise get keys that do not name their work): the work's name
# before the rule's slug. (pattern on the item, prefix)
KEY_PINNED_PREFIX = [
    # files 00–44 from www.plansprachen.ch: one book, Andreas Künzli, «Universalaj Lingvoj en
    # Svislando» (La Chaux-de-Fonds, 2006) (a folder map, an internal record, 2026-09-03, not published)
    # (05-07_ENCYCL_INTRO_div too: «the rest of Parto 1», five introductory essays, one from 1985 reprinted; 2026-10-16)
    (r"^\d\d(-\d\d)?_(COUVERTURE|ENCYC?L|ANTOL)", "kunzli-2006-"),
]

# cupel 29's scan half (Miles, 2026-12-10, for its dowse that night): the LK yearbooks by their year (ÖNB ANNO-Plus e4f;
# Cart's 1923 by its ÖNB number), the two Laboro issues by title, the downloaded books by author and title (the rule's
# key would carry the download's hash and library name)
KEY_PINNED.update({f"ANNO_e4f_{y}0005": f"lk-jarlibro-{y}-anno-e4f" for y in (1926, 1927, 1928, 1929, 1930, 1931, 1932, 1934, 1935, 1938)})
# cupel 32 (Miles 2026-12-14 23:0x): Lublin filed the Lingva Komitato's yearbook of 1938 as «UEA-Jarlibro-1938»; keyed by
# what it is, beside the ANNO copy (a second copy, ocr/runs/OCR-COPY-ALIGN-2026-12-14-lk-jarlibro-1938.md)
KEY_PINNED.update({"UEA-Jarlibro-1938": "lk-jarlibro-1938-kul"})
# cupel 33b (Miles 2026-12-22): Lublin filed the IEL's yearbook of 1946, part II («de la Internacia Esperanto-Ligo / 1946 /
# DUA PARTO», Heronsgate), as «UEA-Jarlibro-1946-II»; keyed by what it is, beside iel-jarlibro-1946-i
KEY_PINNED.update({"UEA-Jarlibro-1946-II": "iel-jarlibro-1946-ii"})
KEY_PINNED.update({
    "1303708A_1-30": "lk-jarlibro-1923-cart-onb-1303708a",
    "370128062-Laboro16": "laboro-madrid-16", "370129393-Laboro19": "laboro-madrid-19",
    "Albert Saint-Martin _ militant d'avant-garde (1865-1947) _ -- Larivière, Claude , 1948- -- Collection Luttes ouvrières, Laval, Québec, tirage de -- isbn13 9782890350069 -- 103add48bf38fb9783171df34582675b -- Anna’s Archive": "lariviere-albert-saint-martin",
    "Edmond Privat A Forgotten Friend Of India -- P_ C_ Roy Chaudhury -- 1976 -- Navajivan Publishing House -- 514d0b4a94bacd9d080f411f7ff967f6 -- Anna’s Archive": "roy-chaudhury-privat-forgotten-friend-of-india-1976",
    "Marvels _ the life of Clarence Bicknell _ botanist, -- Lester, Valerie Browne, 1939- author -- Kibworth Beauchamp, 2018 -- Kibworth Beauchamp _ -- isbn13 9781789014945 -- 21f28c3726d18b653721c8d8cfabc416 -- Anna’s Archive": "lester-marvels-bicknell-2018",
    "Reign of terror _ the Budapest memoirs of Valdemar Langlet -- Langlet, Valdemar, 1872-1960; Translation of_ Langlet, -- Open Road Integrated Media, -- isbn13 9781620878095 -- 2110962e1a254eda1f54ffaeb69f224c -- Anna’s Archive": "langlet-reign-of-terror",
    "The Clash of Loyalties -- Edmond Privat -- 1949 -- a3a755cef0ea7c822d0e172a30d5c0f5 -- Anna’s Archive": "privat-clash-of-loyalties-1949",
})
# cupel 30 (Miles, 2026-12-12, at its item table): Literatura Foiro's issues, named LF_<year>_n<number>_<months>; the
# rule's key would begin «lf-», which does not name the work (as «LM_1931-07c» → «literatura-mondo-1931-07c» above)
KEY_PINNED.update({s: "literatura-foiro-" + s[3:].lower().replace("_", "-") for s in (
    "LF_1971_n006_apr", "LF_1971_n007-008_jun-aug", "LF_1976_n036_apr", "LF_1976_n037-038_jun-aug",
    "LF_1976_n040_dec", "LF_1977_n041_feb", "LF_1977_n043-044_jun-aug", "LF_1977_n046_dec", "LF_1978_n047_feb",
    "LF_1979_n054_apr", "LF_1979_n058_dec", "LF_1980_n059_feb", "LF_1980_n060_apr", "LF_1980_n062_aug",
    "LF_1980_n064_dec", "LF_1982_n073_jun", "LF_1983_n077_feb", "LF_1986_n095_feb", "LF_1986_n097_jun",
    "LF_1988_n112_apr", "LF_1989_n121_okt", "LF_1990_n124_apr", "LF_1990_n125_jun", "LF_1993_n144_aug",
    "LF_1993_n146_dec", "LF_1994_n151_okt", "LF_1995_n153_feb", "LF_1996_n160_apr", "LF_1997_n166_apr",
    "LF_1998_n171_feb", "LF_1998_n175_okt", "LF_1999_n177_feb", "LF_1999_n179_jun", "LF_1999_n180_aug",
    "LF_2000_n183_feb", "LF_2001_n190_apr", "LF_2002_n195_feb", "LF_2003_n203_jun", "LF_2004_n208_apr",
    "LF_2004_n210_aug", "LF_2005_n213_feb", "LF_2005_n214_apr", "LF_2006_n223_okt", "LF_2007_n225_feb",
    "LF_2007_n226_apr", "LF_2007_n227_jun", "LF_2007_n228_aug", "LF_2007_n229_okt", "LF_2007_n230_dec",
    "LF_2008_n231_feb", "LF_2008_n233_jun", "LF_2009_n238_apr", "LF_2009_n239_jun", "LF_2009_n240_aug",
    "LF_2010_n245_jun", "LF_2010_n248_dec", "LF_2011_n251_jun", "LF_2011_n252_aug", "LF_2011_n254_dec",
    "LF_2012_n255_feb", "LF_2012_n257_jun", "LF_2012_n258_aug", "LF_2012_n260_dec", "LF_2013_n265_okt",
    "LF_2013_n266_dec", "LF_2014_n269_jun", "LF_2015_n273_feb", "LF_2015_n274_apr", "LF_2015_n276_aug",
    "LF_2015_n277_okt", "LF_2016_n279_feb", "LF_2016_n283_okt", "LF_2016_n284_dec", "LF_2017_n286_apr",
    "LF_2017_n287_jun", "LF_2017_n288_aug", "LF_2017_n290_dec", "LF_2018_n291_feb", "LF_2018_n292_apr",
    "LF_2018_n293_jun", "LF_2018_n294_aug", "LF_2019_n299_jun", "LF_2019_n300_aug", "LF_2020_n304_apr",
    "LF_2020_n306_aug", "LF_2021_n309_feb", "LF_2021_n311_jun", "LF_2021_n314_dec", "LF_2022_n318_aug",
    "LF_2024_n328_apr", "LF_2024_n331_okt", "LF_2025_n336_aug")})


def slug(stem):
    import unicodedata
    s = unicodedata.normalize("NFKD", stem).lower()     # lower case after NFKD: «№» decomposes to «No»
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    for a_, b_ in (("ß", "ss"), ("ø", "o"), ("æ", "ae"), ("œ", "oe"), ("ł", "l"), ("đ", "d")):
        s = s.replace(a_, b_)
    s = "".join(CYR.get(ch, ch) for ch in s)        # Cyrillic transliterated, not dropped («№ 1» alone was left of one name)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if not s or re.search(r"[^a-z0-9-]", s):
        import hashlib
        s = "item-" + hashlib.sha1(stem.encode("utf-8")).hexdigest()[:8]
    return s


# CUPEL 31, THE ÖNB HACHETTE PRESS CLIPPINGS (2026-12-13, Miles; Ezri 00:12: the editor wants cupel 31's item table done
# first). 471 newspaper cuttings, one image each, named onb-hachette-<ÖNB object>-<page>; the ÖNB catalogue's record of
# each is sources/onb-hachette-1898-1915/CLIPPINGS.tsv (object, page, AC, Mappe, date «dd.mm.yyyy», title, author,
# stems, viewer). From it: the KEY, «hachette-<yyyy-mm-dd>-<the catalogue title's first six words>-onb-<object>-<page>»
# (no date where the catalogue gives none: the two cuttings without one, 13192704-0028 and 131866F5-0079, are not
# dated here until the editor rules); the title, the catalogue's, in its own language; the year, month, day and date;
# the origin (AC number, folder, viewer). Not a periodical: OUTSIDE below, «none: press clippings».
HACHETTE = {}
_hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "published", "heterophony-resources", "geniza",
                   "sources", "onb-hachette-1898-1915", "CLIPPINGS.tsv")
if os.path.exists(_hp):
    import csv as _csv
    for _r in _csv.DictReader(open(_hp, encoding="utf-8"), delimiter="\t"):
        HACHETTE[f"onb-hachette-{_r['object']}-{int(_r['page']):04d}"] = _r
# THE CATALOGUE'S DATE CORRECTED BY THE PAGE (2026-12-13, Miles, vr84; Ezri's CATALOGUE-DATES-DOUBTED-2026-12-13.md):
# dowse/onb-hachette-1898-1915/CATALOGUE-DATE-FIXES.tsv (item, the catalogue's date, the date taken, the ground). The
# table's year, month, day and date take the fix, the notes the catalogue's; the KEY keeps the catalogue's (never changed)
HACHETTE_FIX = {}
_hf = os.path.join(os.path.dirname(_hp), "..", "..", "dowse", "onb-hachette-1898-1915", "CATALOGUE-DATE-FIXES.tsv")
if os.path.exists(_hf):
    for _l in open(_hf, encoding="utf-8"):
        if _l.startswith("#") or _l.startswith("item\t") or not _l.strip(): continue
        _x = _l.rstrip("\n").split("\t")
        if _x[0] in HACHETTE and HACHETTE[_x[0]]["date"].strip() != _x[1]:
            sys.exit(f"refusing: CATALOGUE-DATE-FIXES.tsv gives {_x[0]} the catalogue date {_x[1]}, CLIPPINGS.tsv {HACHETTE[_x[0]]['date']}")
        HACHETTE_FIX[_x[0]] = (_x[1], _x[2], _x[3] if len(_x) > 3 else "")
def hachette_date(r):
    """the catalogue's full date «dd.mm.yyyy» (the key's; a month alone or a span gives the key no date: the keys were
    assigned so, 2026-12-13 00:15, and a key is never changed)."""
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", (r.get("date") or "").strip())
    return (m.group(3), int(m.group(2)), int(m.group(1))) if m else None
def hachette_ymd(r):
    """the table's year, month and day from the catalogue: «dd.mm.yyyy»; «??.mm.yyyy» (the month only: 6 of the 471);
    «dd.mm.yyyy-dd.mm.yyyy» (two days: the first, the span in the notes); none (13192704-0028, 131866F5-0079)."""
    s = (r.get("date") or "").strip()
    m = re.fullmatch(r"(\d{1,2}|\?\?)\.(\d{1,2})\.(\d{4})(?:-(\d{1,2})\.(\d{1,2})\.(\d{4}))?", s)
    if not m: return None
    return (m.group(3), int(m.group(2)), None if m.group(1) == "??" else int(m.group(1)), s if m.group(4) else "")
def hachette_key(r):
    d = hachette_date(r)
    words = "-".join(slug(r["title"]).split("-")[:6])
    return (f"hachette-{d[0]}-{d[1]:02d}-{d[2]:02d}-" if d else "hachette-") + f"{words}-onb-{r['object'].lower()}-{int(r['page']):04d}"
# the keys pinned at main()'s start (slug() needs CYR, defined further down)


def read_keys():
    """item → key, reading the rows in order. A RENAME row (third column: the old name; --rename) moves the old name's
    key to the new name, so a renamed file keeps its key and every locator that carries it (2026-10-16)."""
    out = {}
    if os.path.exists(KEYS_TSV):
        for l in open(KEYS_TSV, encoding="utf-8"):
            if l.startswith("#") or l.startswith("item\t") or not l.strip(): continue
            x = l.rstrip("\n").split("\t")
            it, k = x[0], x[1]
            if len(x) > 2 and x[2]:
                if out.get(x[2]) != k:
                    sys.exit(f"refusing: OCR-ITEM-KEYS.tsv renames {x[2]} to {it} with key {k}, but {x[2]} has key {out.get(x[2])}")
                del out[x[2]]
            out[it] = k
    return out


# NO OPAQUE KEYS (the editor ruled on 2026-10-16 23:1x, on «anno-e4a-19130193», that opaque keys are not accepted and
# that the journal's actual name must be found). A file named by a library's code or number gets its work's name first.
# ANNO's title codes, each as its run is named in our records and on its mastheads (the sources inventory, an internal record, not published):
ANNO_TITLES = {
    "e4a": "espero-katolika", "e1t": "nederlanda-katoliko", "e1e": "helvetia", "e0g": "kosmoglott",
    "e0f": "esperanto-uea", "e7d": "fervoja-esperantisto", "e5c": "internacia-pedagogia-revuo", "e2a": "the-esperantist",
    "e1c": "pola-esperantisto", "e1a": "germana-esperantisto", "e2s": "volapukabled", "e0a": "la-esperantisto",
    # ANNO files the run as one title; its 1907 mastheads read «BRAZILA REVUO ESPERANTISTA», later «BRAZILA ESPERANTISTO»
    "e3g": "brazila-esperantisto",
    # cupel17 (signed 2026-10-23), the codes as Ezri matched them by their mastheads (relayed 2026-10-23 14:3x); e0d is
    # the Esperanto paper «Ĉirkaŭ la mondo» (Schramm), German title «Rund um die Welt», not Schleyer's Volapük paper
    "e7a": "antauen-esperantistoj", "e0d": "cirkau-la-mondo", "e1w": "scienca-gazeto", "e1v": "rondiranto",
    "e0h": "la-deksepa", "e5e": "portugala-revuo", "e6g": "lingua-internationale",
    # cupel18a (signed 2026-10-24), by the mastheads seen at its C1
    "e5a": "svisa-espero", "e3s": "franca-esperantisto", "e4h": "bulgara-esperantisto",
    # cupel18b (signed 2026-10-26), by the title pages and running heads seen at its C1 and C6 looks
    "e4c": "oficiala-jarlibro-uea",
    "e4d": "tutmonda-jarlibro-esperantista",
    # cupel18c (signed 2026-10-27), by the mastheads and title pages seen at its C1 and C6 looks
    "e7p": "danubo", "e7s": "itala-esperantisto", "e1k": "informaj-raportoj", "e7i": "teka-jarlibro",
    "e7r": "roma-esperantisto", "e6w": "stelo-kataluna",
    # cupel19a (signed 2026-10-28), by the mastheads seen at its C1 and C6 looks (board 2026-10-27)
    "e1q": "dia-regno", "e0y": "german-austria-esperantisto", "e0l": "internacia-bulteno",
    # cupel19b (signed 2026-10-29), by the mastheads seen at its C1 look
    "e0x": "the-esperanto-monthly", "e4g": "universo",
    # cupel19c (signed 2026-10-31), by the mastheads seen at its C1 and C6 looks and sources/_INVENTORY.md
    "e5g": "dana-esperantisto", "e5k": "danlando", "e5i": "esperanto-bladet", "e5j": "esperanto-raporto",
    "e3b": "hungara-esperantisto", "e1x": "la-stelo-de-l-felico",
    # cupel23 (signed 2026-11-07), by _INVENTORY's masthead and the download record
    "e3j": "ukraina-stelo", "e6q": "la-praktiko",
    # cupel24b (signed 2026-11-21 11:49), by the mastheads read at its looks («Japana Esperantisto», the cover of 1908
    # n-o 1 by vision, 1916 n-o 5 at the G1 sort)
    "e7q": "japana-esperantisto",
    # cupel36 (signed 2026-12-25 14:00), by the covers and mastheads seen at its C1 and C6 looks
    "e2w": "kuracisto", "e3x": "nova-sento", "e3y": "revuo-de-esperanta-psikistaro", "e2y": "la-stelo-de-l-oriento",
}
# By the folder the PDF is in (relative to geniza/sources/): the work all its files belong to.
FOLDER_PREFIX = {
    "ipi": "informilo-por-interlingvistoj-",              # «Informilo por Interlingvistoj», by issue number
    "pola-esperantisto": "pola-esperantisto-",            # Lublin's 1957–1960 issues, by edition number
    "archive-org-ido/astro_idista_1": "astro-idista-",
    "archive-org-ido/ido_vivo_3_1988": "ido-vivo-",
    "archive-org-ido/posta-mundi-40": "posta-mundi-", "archive-org-ido/posta-mundi-41": "posta-mundi-",
    "archive-org-ido/originala-verkaro": "originala-verkaro-",
    "berlina-komentario": "berlina-komentario-",          # Pabst's «Berlina Komentario»: only its own parts (BK…, HV…), below
    "pioniroj-de-esperanto/2018-06-13-biografio-pri-kazimierz-bein": "pioniroj-bein-",
}
# By name, each read from the file's first page or its record (2026-10-16):
KEY_PINNED.update({
    "117C5F54_pdf_1-76": "oficiala-bulteno-de-teka-1911-1912-onb-117c5f54",          # _INVENTORY: the Oficiala Bulteno de T.E.K.A. 1911–1912 (ÖNB 117C5F54)
    "10B83C47_pdf_1-291": "cart-vocabulaire-francais-esperanto-1907-onb-10b83c47",   # _INVENTORY: Cart's dictionary, 5th ed. 1907 (ÖNB 10B83C47)
    "GermanAustriaEsperantisto_1911-1913": "german-austria-esperantisto-1911-1913-onb",  # cupel19a: the ÖNB volume (renamed 2026-10-17)
    "GermanAustriaEsperantisto_1914": "german-austria-esperantisto-1914-onb",            # cupel19a: the ÖNB volume (renamed 2026-10-17)
    "LM_1931-07c": "literatura-mondo-1931-07c",                                      # _INVENTORY: Literatura Mondo, the Kabe item
    "mat_0769-3206_1994_num_34_1_402776": "panteleiev-1994-materiaux-histoire-34",   # _INVENTORY: Panteleiev, Matériaux … 34 (1994), Persée
    "LLZ-Bio-En": "korzhenkov-2009-zamenhof-life-works-ideas-en",                    # p. 1: Korzhenkov, «Zamenhof: The Life, Works, and Ideas …», tr. Richmond, ESF 2009
    "agi": "kauling-agi-dil-apostoli",                                               # p. 1: «Agi dil Apostoli … tradukita da L. Kauling» (ido-vivo.info)
    "kgd": "beaufront-kompleta-gramatiko-detaloza-ido",                              # p. 1: «Kompleta gramatiko detaloza di la linguo internaciona Ido da L. de Beaufront»
    "t3": "ido-societo-hispana-rakonteti-e-fabli-1",                                 # p. 1: «rakonteti e fabli … unesma tomo», Ido-Societo Hispana
    # the name's «Ă–» is a mis-decoded «Ö»: a second copy of plansprachen-kunzli/Esperanto_Immaterielles_Kulturerbe_Österreich.pdf
    "Esperanto_Immaterielles_Kulturerbe_Ă–sterreich": "esperanto-immaterielles-kulturerbe-osterreich-plansprachen-ch-copy",
    # KongresaKuriero/KK_*: the congress papers, by their BPEAPE titles (BPEAPE above)
    "KK_1908_gazeto_n01-06": "kongresa-gazeto-1908-dresden-n01-06",
    "KK_1911_kongresagazeto_n01-06": "kongresa-gazeto-1911-antwerp-n01-06",
    "KK_1912_Krakovo_KongresaBulteno_n1-5": "kongresa-bulteno-1912-krakow-n1-5",
    "KK_1913_kongresagazeto_n01-06": "oficiala-kongresa-gazeto-1913-bern-n01-06",
    "KK_1914_Gazeto_n1-8": "gazeto-de-la-deka-kongreso-1914-paris-n1-8",
    "Lo-328demo": "la-ondo-de-esperanto-328-demo",        # sources/la-ondo-route-2026-09-21/: La Ondo de Esperanto, a demo issue
    "ANNO_e3x_19100117.part": "nova-sento-1910-anno-0117-part",   # cupel36: Nova Sento no. 17 (Nov 1910), pp. 259–262 alone (PDF 7–10 of the issue), missing in the copy held
    "UN_75jara": "kunzli-2020-un-75-jara",               # p. 1: «UN 75-jara … De Andreas Künzli»; the UN's 75th year, 2020
    # cupel19c (signed 2026-10-31): the ÖNB address lists fetched by IIIF, by their title pages (sources/_INVENTORY.md,
    # «Nuva adresaro dokumentizita» and «Four Esperanto address lists of the period»)
    "130388DF_iiif_1-14": "nuva-adresaro-dokumentizita-1-1909-11-onb-130388df",   # folyo 1, November 1909 (Ido)
    "130387FE_iiif_1-14": "nuva-adresaro-dokumentizita-2-1909-12-onb-130387fe",   # folyo 2, December 1909
    "13038337_iiif_1-14": "nuva-adresaro-dokumentizita-3-1909-12-onb-13038337",   # folyo 3, December 1909
    "13037E5E_iiif_1-14": "nuva-adresaro-dokumentizita-4-1910-01-onb-13037e5e",   # folyo 4, January 1910
    "1316679C_iiif_1-14": "nuva-adresaro-dokumentizita-5-1910-02-onb-1316679c",   # folyo 5, February 1910
    "13162CBF_iiif": "tutmonda-adresaro-katolikaj-esperantistoj-1914-1915-onb-13162cbf",  # the cover: «Jaroj 1914-1915»
    "131D09F0_iiif": "tutmonda-amikaro-publikoficistoj-raporto-1912-onb-131d09f0",       # PDF p. 6: «Raporto de la Komitato»
    "100468F5_iiif": "cenero-esperantista-1906-onb-100468f5",                         # «1-a serio», St Petersburg 1906
    "10035102_iiif": "adresaro-de-l-kongresanoj-dresden-1908-onb-10035102",           # «1a listo», the Fourth Congress
    # cupel26b (the editor 2026-12-04 01:2x): two Russian stems whose names are UTF-8 read as Latin-1 (the rule's key
    # would be noise; written here as the Cyrillic they should be, re-encoded to the names on disk), and three named by
    # download hashes; each from the C1 look and page 1 (sources/cupel-batch-26b/c1-look/COLLATED.tsv)
    "Бик_Отзывы_реферат".encode("utf-8").decode("latin-1"): "otzyvy-pechati-o-mezhdunarodnom-iazyke-volapiuk-1887",  # «Отзывы печати о международном языке Волапюк», censor Moscow 16 Oct 1887
    "Международная_миссия_волапюка_1891".encode("utf-8").decode("latin-1"): "mezhdunarodnaia-missiia-volapiuka-1891",
    "304-6qYq_v9UExr3wJ": "aps-volapuk-committee-reports-1887-1888",       # title page: the APS committee's reports, Nov. 1887, Jan. 1888
    "077-X65o_1iezyGosB": "hansen-volapukelas-kobenhavn-1887",             # p. 1: Wilh. Hansen, Köbenhavn; the preface dated 1887
    "159-5pVq_NtkWdDK7r": "volapuk-progressing-banbury-guardian-1889",     # p. 1: «Volapük progressing?», reprinted from the Banbury Guardian, Dec. 1889
})
CYR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
               ["a","b","v","g","d","e","e","zh","z","i","i","k","l","m","n","o","p","r","s","t","u","f","kh","ts","ch","sh",
                "shch","","y","","e","iu","ia","i","i","ie","g","u"]))


def work_key(it, folder):
    """the key from the work's name, for a name that does not carry it; None when the rule's slug will do"""
    m = re.match(r"^ANNO_([a-z0-9]{3})_(1[89]\d\d|20\d\d)(\d{4})(?:[. ]\(?(\d+)\)?)?$", it)
    if m:
        t = ANNO_TITLES.get(m.group(1))
        if t: return f"{t}-{m.group(2)}-anno-{m.group(3)}" + (f"-{m.group(4)}" if m.group(4) else "")
    m = re.match(r"^ONB_e1n_(1[89]\d\d)(\d\d)(\d\d)$", it)  # cupel17: Vespera Horo / Abendstunde 1910, ÖNB, by date
    if m: return f"vespera-horo-{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^ONB_e3k_(1[89]\d\d)(\d\d)(\d\d)$", it)  # cupel18c: L'Esperanto (S. Vito al Tagliamento), ÖNB's «Itala Esperanto-revuo», by date
    if m: return f"l-esperanto-s-vito-{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^ONB_e6e_(1[89]\d\d)(\d\d)(\d\d)$", it)  # cupel19c: Kroata Esperantisto (Zagreb), ÖNB, by date
    if m: return f"kroata-esperantisto-{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^ONB_(e2j|kra)_(1[89]\d\d)(\d\d)(\d\d)$", it)  # cupel23: Heroldo de Esperanto; Dziennik Krakowski, ÖNB, by date
    if m: return f"{ {'e2j': 'heroldo-de-esperanto', 'kra': 'dziennik-krakowski'}[m.group(1)] }-{m.group(2)}-{m.group(3)}-{m.group(4)}"
    m = re.match(r"^jbc\.bj\.uj\.edu\.pl\.NDIGCZAS(\d+)_(.+)$", it)
    if m: return f"pola-esperantisto-jbc-{m.group(1)}-{slug(m.group(2))}"
    m = re.match(r"^dlibra\.kul\.pl\.(\d+)$", it)
    if m: return f"germana-esperantisto-kul-{m.group(1)}"
    if it in ISSUES_READ:                                   # Pola Esperantisto 1957–1960, read by hand
        y, iss, _, _ = ISSUES_READ[it]; return f"pola-esperantisto-{y}-n{slug(iss)}-{it}"
    m = re.match(r"^ipi-(\d+)$", it)
    if m: return f"informilo-por-interlingvistoj-{m.group(1)}"
    pre = FOLDER_PREFIX.get(folder)
    if folder == "berlina-komentario" and not re.match(r"^(BK|BKB|HV)[ _-]", it):
        pre = None                                          # the folder's other files (Oficiala Aldono, dictionaries) name themselves
    if pre and not slug(it).startswith(pre.rstrip("-")):
        sl = slug(it)
        if pre.startswith("informilo"): sl = re.sub(r"^ipi-?", "", sl)   # «IpI126» → informilo-por-interlingvistoj-126
        return pre + sl
    return None


def new_keys(items, have, folders=None):
    """keys for the items not yet keyed: the pinned key, else the work's name, else the rule; never a key already taken"""
    folders = folders or {}
    taken = set(have.values()); out = {}
    for it in items:
        if it in have or it in out: continue
        base = KEY_PINNED.get(it) or next((p + slug(it) for rx, p in KEY_PINNED_PREFIX if re.search(rx, it)), None) \
            or work_key(it, folders.get(it, "")) or slug(it); k = base; n = 2
        while k in taken:
            k = f"{base}-{n}"; n += 1
        taken.add(k); out[it] = k
    return out

# THE CITATIONS (2026-10-16): item → the reference, Chicago author-date, as a reference list gives it. Each from the
# item's own title page (the OCR of its first pages, said which) or, for a transcription, the record its header names;
# a field the source does not give is left out, never supplied from memory. A periodical's issues are not here yet.
CITATIONS = {
    # title page, PDF pp. 2–3 (OCR): «Aleksander Korĵenkov HISTORIO DE ESPERANTO Serio Scio Volumo 5»; the series list:
    # «5. Koĵenkov A. Historio de Esperanto Kaliningrado, 2005»; no publisher on these pages
    "korzhenkov-historio-2005": "Korĵenkov, Aleksander. 2005. *Historio de Esperanto*. Serio Scio 5. Kaliningrado.",
    # title page, PDF p. 2 (OCR): «GASTON WARINGHIEN LINGVO KAJ VIVO ESPERANTOLOGIAJ ESEOJ J. REGULO - ELDONISTO - LA LAGUNA MCMLIX»
    "waringhien-lingvo-kaj-vivo-1959": "Waringhien, Gaston. 1959. *Lingvo kaj vivo: Esperantologiaj eseoj*. La Laguna: J. Régulo.",
    # title page, PDF p. 2 (OCR): «Dro W. MANDERS INTERLINGVISTIKO KAJ ESPERANTOLOGIO J. MUUSSES ELDONISTO - PURMEREND MCML»
    "manders-1950": "Manders, W. 1950. *Interlingvistiko kaj esperantologio*. Purmerend: J. Muusses.",
    # title page and imprint, PDF pp. 1–3 (OCR): «Editerio Sudo Espinho, Portugal duesma edituro decembro 2018»;
    # «Unesma edituro: novembro di 2018 Duesma edituro: decembro di 2018»
    "Esperanto ed Ido_diferanta voyi adsur Parnaso": "Neves, Gonçalo. 2018. *Esperanto ed Ido: diferanta voyi adsur "
        "Parnaso; komparanta studiuro pri la developeso di Esperanto ed Ido kom poeziala lingui*. 2-a eld. Espinho: Editerio Sudo.",
    # title page, PDF pp. 1–2 (OCR): «Reviziita, pliampleksigita kaj ĝisdatigita eldono Eldonejo Drako Espinho, Portugalio junio 2019»
    "Esperanto kaj Ido_malsamaj vojoj sur Parnason": "Neves, Gonçalo. 2019. *Esperanto kaj Ido: malsamaj vojoj sur "
        "Parnason; kompara studo pri la disvolviĝo de Esperanto kaj Ido kiel poeziaj lingvoj*. Reviziita kaj pligrandigita eld. Espinho: Eldonejo Drako.",
    # the text's own head: «Artikolo reprodukita el "Franca Esperantisto" Junio 1998, n-ro 498, pp. 42-48»; what we hold
    # is the aleph.com.br reproduction in the Wayback Machine's capture of 3 May 2006, saved 2026-10-08
    # (sources/web-2026-10-08-neves-checks/README.md; the capture's URL there)
    "jossinet-1998-beaufront": "Jossinet, Roland. 1998. «La franca savinto de Esperanto: Louis de Beaufront». "
        "*Franca Esperantisto*, n-ro 498 (junio): 42–48. Reproduktita ĉe http://www.aleph.com.br/kce/historio-12-beaufront.htm; "
        "arkivita la 3-an de majo 2006, http://web.archive.org/web/20060503145938/http://www.aleph.com.br/kce/historio-12-beaufront.htm; "
        "konservita la 8-an de oktobro 2026.",
    # the transcription's header, from the book: «Krestomatio de Esperanta Literaturo: tekstoj, dataro, bibliografio,
    # vol. I (Budapest: Tankönyvkiadó, 1979)»
    "szerdahelyi-krestomatio-1979": "Szerdahelyi, István. 1979. *Krestomatio de Esperanta literaturo: tekstoj, dataro, "
        "bibliografio*. Vol. 1. Budapest: Tankönyvkiadó.",
    # NOT the title page: our scan is the editor's selection of chapters (printed pp. 287 ff.) and holds no title page;
    # editor, place and publisher are «to be added from the book» (the sources inventory, an internal record, 2026-10-03, not published). Title and year only.
    "li-kaj-ni-1985": "*Li kaj Ni*. 1985.",
    # The Somme records (archival: archive, register, commune, year of the register; 2026-10-16): each from its
    # transcription's header, with the archive's URL. The series (cote) is not in
    # our records, so it is left out
    "ad80-grivesnes-liste-electorale-1912": "Archives départementales de la Somme. Liste électorale, Grivesnes, 1912. https://archives.somme.fr/ark:/58483/rtxh1b9j0572/2a0c1d3b-0707-41c9-9d03-fd53399ffc29.",
    "ad80-grivesnes-liste-electorale-1919": "Archives départementales de la Somme. Liste électorale, Grivesnes, 1919. https://archives.somme.fr/ark:/58483/bxc8kfnl391m/849a043a-cd7d-497a-9aa3-07e7dfe9380e.",
    "ad80-grivesnes-liste-electorale-1920": "Archives départementales de la Somme. Liste électorale, Grivesnes, 1920. https://archives.somme.fr/ark:/58483/zm4kh5w8j6fq/a0824877-1da1-44d3-9603-5390a2cecb34.",
    "ad80-grivesnes-recensement-1911": "Archives départementales de la Somme. Recensement de population, Grivesnes, 1911. https://archives.somme.fr/ark:/58483/f60j2wx9qtg8/313b135c-7028-4fa1-8718-22b81a17494a.",
    "ad80-grivesnes-recensement-1921": "Archives départementales de la Somme. Recensement de population, Grivesnes, 1921. https://archives.somme.fr/ark:/58483/65n7w4qz8ts9/1aa75318-3246-4c1d-b4d9-fe8ba5b14cca.",
    "ad80-grivesnes-recensement-1926": "Archives départementales de la Somme. Recensement de population, Grivesnes, 1926. https://archives.somme.fr/ark:/58483/tx2m3vk6ndrc/d529dd2f-ec4c-4445-8b3a-59954530a94b.",
    "ad80-grivesnes-recensement-1931": "Archives départementales de la Somme. Recensement de population, Grivesnes, marto 1931. https://archives.somme.fr/ark:/58483/9bts160lmxw2/27653d14-699d-482f-b0af-a8abee35ef86.",
    "ad80-marestmontiers-recensement-1926": "Archives départementales de la Somme. Recensement de population, Marestmontiers, 1926. https://archives.somme.fr/ark:/58483/x0d1685ptgr7/b236e98e-c1ca-4742-99b6-582df14850b9.",
    "ad80-marestmontiers-recensement-1931": "Archives départementales de la Somme. Recensement de population, Marestmontiers, 1931. https://archives.somme.fr/ark:/58483/lsb1zrpdqn93/ba076f76-10be-4386-9c1d-7ae7f351bbe4.",
    "ad80-thezy-glimont-recensement-1926": "Archives départementales de la Somme. Recensement de population, Thézy-Glimont, 1926. https://archives.somme.fr/ark:/58483/8zdb7pk43mv5/ca9d59bf-dcdd-4ce8-805b-308900d668f0.",
    "ad80-thezy-glimont-recensement-1931": "Archives départementales de la Somme. Recensement de population, Thézy-Glimont, 1931. https://archives.somme.fr/ark:/58483/9rgsjqk4zv1l/764e1288-7c58-432a-8151-3d6d914fcf83.",
    # indexes of civil records, not the registers (the headers): the site and its page, as saved 2026-10-08
    # (no page title given in the headers: described, not titled)
    "acte-de-naissance-fr-grivesnes-guerard": "Acte-de-naissance.fr. Sen dato. Indekso de naskiĝoj, Grivesnes. Vidita la 8-an de oktobro 2026. https://www.acte-de-naissance.fr/acte-de-naissance-grivesnes.",
    "acte-deces-fr-famille-guerard": "Acte-deces.fr. Sen dato. Indekso de mortoj, familio Guérard. Vidita la 8-an de oktobro 2026. https://www.acte-deces.fr/recherche-deces-famille-guerard.",
    # the header: «the death record of Louis de Beaufront, Thézy-Glimont, January 1935, reproduced in SAT-Amikaro's 2014
    # dossier on de Beaufront (document 7 …)»; the page that posts the dossier, saved 2026-10-08
    # (web-2026-10-08-neves-checks/sat-amikaro-sep-dokumentoj-bofronto-2026-10-08.html): «Sep dokumentoj pri la identeco
    # de Bofronto», posted 27 April 2014 (the folder's README). A record reproduced, so the record first, then where.
    "sat-amikaro-2014-bofronto-mortakto": "Mortakto de Louis de Beaufront, Thézy-Glimont, januaro 1935. Reproduktita "
        "kiel dokumento 7 en SAT-Amikaro, «Sep dokumentoj pri la identeco de Bofronto», la 27-an de aprilo 2014, "
        "https://www.sat-amikaro.org/sep-dokumentoj-pri-la-identeco-de-bofronto.",
}


# Pola Esperantisto, the renewed series 1957–1960, filed by number only: year, issue and months READ from each issue's
# whole OCR (masthead «N-RO … — JARO … — 19..»), or placed in the run where the masthead is illegible (said so). The
# editor ruled on 2026-10-09 17:0x that the Pola Esperantisto dates are needed, since they are cited for the work on Kabe.
SPAN_READ = {   # stem → (years, volumes, what was read); the file's own name would give less
    "TheEsperantist.1903-1904.v1": ("1903–1905", "1–2", "holds vols. 1 AND 2: vol. 1 Nov 1903–Dec 1904, PDF pages 11–268; "
                                    "vol. 2, the whole of 1905, «VOL. II» title page at PDF page 269, issues to PDF page 500 "
                                    "(read 2026-10-10)"),
}
# A book or article whose file name carries a year that is not its own (life dates in a title), its year read from the
# text (2026-10-11 02:28: the life dates in its file name had apparently been read as its year; checked).
YEAR_READ = {   # stem → (year, what was read)
    "Contribution_of_A_Jakstas-Dambrauskas_1860-1938_to": ("2017", "PDF page 1: «Advances in Historical Studies, 2017, 6, "
        "1-17» · «Banionis, J. (2017)»; 1860-1938 are A. Jakštas-Dambrauskas's life dates (read by Miles 2026-10-11)"),
    # cupel19c (signed 2026-10-31): files named by ÖNB's ID, no year in the name; each year from its title page or text,
    # as sources/_INVENTORY.md records them
    "130388DF_iiif_1-14": ("1909", "folyo 1, November 1909 (title page; sources/_INVENTORY.md)"),
    "130387FE_iiif_1-14": ("1909", "folyo 2, December 1909 (sources/_INVENTORY.md)"),
    "13038337_iiif_1-14": ("1909", "folyo 3, December 1909 (sources/_INVENTORY.md)"),
    "13037E5E_iiif_1-14": ("1910", "folyo 4, January 1910 (sources/_INVENTORY.md)"),
    "1316679C_iiif_1-14": ("1910", "folyo 5, February 1910 (sources/_INVENTORY.md)"),
    "13162CBF_iiif": ("1914–1915", "the cover: «Jaroj 1914-1915»; begun in Rome in September 1913 (the «Declaratio», canvas 8; read by Miles 2026-10-27)"),
    "131D09F0_iiif": ("1912", "the committee's report, its accounts to «la 1-a de Oktobro 1912» (PDF p. 6); ÖNB's date 1912"),
    "100468F5_iiif": ("1906", "«1-a serio», St Petersburg 1906 (ÖNB's record; BPEAPE entry 2417)"),
    "10035102_iiif": ("1908", "«1a listo», Dresden 1908, the Fourth Congress (ÖNB's record; BPEAPE entry 126)"),
    "progres": ("1906–1908", "ÖNB's record: «Jahr 1906-1908», Signatur 705198-B.1906-1908 (sources/_INVENTORY.md)"),
    # cupel27a (signed 2026-11-22 16:1x; read by Miles 2026-11-22 16:3x): the Kajero's own year, not the span it lists;
    # the Ido bulletins, whose names carry none, from their wrappers
    "Bibliografio de Esperanto, Volumo unua 1887-1903 (Esperantista Dokumentaro Kajero 17, 1912) gallica bpt6k996178d": ("1912", "the wrapper's title page, PDF 1 (vision, ocr/runs/OCR-VISION-TRANSCRIPTIONS-2026-11-22-cupel27a-titles.md): «Kajero dek-sepa (Septembro 1912)» … «PARIS … 1912»; 1887-1903 is the span of the books it lists (BPEAPE 951)"),
    "Internacia_oficejo_por_tradukoj_en_esper numero 1": ("1907", "«Novembre 1907», «UNESMA BULTENO (N 1)», the wrapper's «1907» (its text)"),
    "Internacia_oficejo_por_tradukoj_en_esper numero 2": ("1907", "«Ire Année. 15 Décembre 1907. No 2.», «DUESMA BULTENO (N° 2)» (its text)"),
    "Internacia_oficejo_por_tradukoj_en_esper numero 3": ("1907", "the wrapper, PDF 2: «TRIESMA BULTENO (N 3)» … «1907» (its text)"),
}
ISSUES_READ = {
    "46027": ("1957", "1", "Sept–Oct", "masthead «N-RO 1 — JARO 32 [37] — 1957»; first issue of the renewed series; Zamenhof commemoration of 14 Apr 1957"),
    "46028": ("1957", "2", "Nov–Dec", "masthead «N-RO 2 — JARO 37 — 1957»"),
    "46029": ("1958", "1", "Jan–Feb", "masthead «N-RO 1 — JARO 38 — 1958»"),
    "46030": ("1958", "2", "Mar–Apr", "masthead year illegible («MARTO -APRILO»); reprints La Verda Vojo «(marto — aprilo 1958)»; placed in the run"),
    "46031": ("1958", "3", "May–Jun", "masthead year illegible; announces the 44th UK «next year in Poland» (Warsaw 1959); placed in the run"),
    "46033": ("1958", "4", "Jul–Aug", "masthead illegible («JULIO ~ AŬGUSTO»); prints the speech of 3.VIII.1958 at the Mainz UK; before n-ro 5/6 of 1958; placed in the run"),
    "46034": ("1958", "5/6", "Sept–Dec", "masthead «N-RO 5/6 – JARO 38 – 1958»"),
    "46083": ("1959", "1-2", "Jan–Apr", "masthead «N-RO 1-2 — JARO 39 — 1959»"),
    "46084": ("1959", "3-4", "May–Aug", "masthead «N-RO 3 — 4 JARO 39 — 1959»"),
    "46086": ("1959", "5", "Sept–Oct", "masthead «N-RO 5, JARO 39 — 1959»"),
    "46090": ("1959", "6", "Nov–Dec", "masthead «N-RO 6, JARO 39 — 1959»"),
    "46092": ("1960", "1", "", "masthead year not printed; «the past year … the 44th UK in Warsaw» (1959); placed in the run"),
}

PIECES = re.compile(r"Esperanto[ .](189[2-5])\.(\d)")   # La Esperantisto 1892–1895 (ÖNB), filed as 50-page pieces


def parse(stem):
    r = {k: "" for k in COLS}
    r["item"] = stem; r["title_key"] = _ps.title_of(stem)
    if stem in COPIES:
        of, where = COPIES[stem]
        q = parse(of); q["item"] = stem; q["notes"] = f"second copy of {of} ({where})"; return q
    if stem in ISSUES_READ:
        y, iss, months, ev = ISSUES_READ[stem]
        r.update(title="Pola Esperantisto", year=y, issue=iss, parsed_by="R",
                 notes=f"Pola Esperantisto {y}, n-ro {iss}" + (f", {months}" if months else "") + f": read 2026-10-09 ({ev})")
        return r
    if stem in SPAN_READ:   # a file whose name understates what it holds, read by hand
        y, vol, ev = SPAN_READ[stem]
        r.update(year=y, volume=vol, parsed_by="R", notes=ev)
        return r
    if stem in YEAR_READ:   # a file whose name carries someone's life dates, not its own year
        y, ev = YEAR_READ[stem]
        r.update(year=y, parsed_by="R", notes=ev)
        return r
    m = PIECES.fullmatch(stem)
    if m:   # a download piece of a year's volume, not an issue
        r.update(year=m.group(1), label_as_filed=f"piece {m.group(2)}", parsed_by="Y",
                 notes="a piece of the year's volume as downloaded from the ÖNB, not an issue: every piece is 50 PDF pages, "
                       "the year's last shorter (checked 2026-10-09; the single issues of 1889–1891 are 2–16 pages)")
        return r
    m = ANNO.match(stem)
    if m:
        r.update(year=m.group(2), label_as_filed=m.group(3), parsed_by="N", notes=f"ANNO title code {m.group(1)}")
        return r
    m = D.search(stem)
    if m:
        r.update(year=m.group(1), month=str(int(m.group(2))), day=str(int(m.group(3))),
                 date=f"{m.group(1)}-{m.group(2)}-{m.group(3)}", parsed_by="D"); return r
    mc = re.fullmatch(r"(.+_(?:1[89]|20)\d\d_.+?)\.(\d)", stem)
    if mc and A.search(mc.group(1)):
        q = parse(mc.group(1)); q["item"] = stem
        q["notes"] = "; ".join(x for x in (q["notes"], f"«.{mc.group(2)}»: a further copy of {mc.group(1)} (not in COPIES: check)") if x)
        return q
    m = A.search(stem)
    if m and (m.group(3) or m.group(5) or m.group(6) or (m.group(2) and m.group(9) and m.group(9).isdigit())):
        y1, y2, vk, vn, iss, m1, m2, day, rest = m.groups()
        r["year"] = y1 + (f"–{y2}" if y2 else "")
        if vn: r["volume"] = ("jaro " if vk.lower() == "j" else "") + str(int(vn))
        if iss: r["issue"] = "-".join(str(int(x)) for x in iss.split("-"))
        mm = [MON.get(x.lower()) for x in (m1, m2) if x]
        if mm and all(mm):
            r["month"] = "-".join(map(str, mm))
            if day and len(mm) == 1:
                r["day"] = str(int(day)); r["date"] = f"{y1}-{mm[0]:02d}-{int(day):02d}"
        elif m1:
            rest = "_".join(x for x in (m1 + (f"-{m2}" if m2 else "") + (day or ""), rest) if x)
        if rest: r["label_as_filed"] = rest
        r["parsed_by"] = "A"; return r
    m = B.search(stem)
    if m:
        r["year"] = m.group(1)
        lab = m.group(2) or ""
        meaning = DOTTED.get(r["title_key"])
        if lab and meaning in ("month", "month+issue") and re.fullmatch(r"\d{1,2}(-\d{1,2})*", lab):
            r["month"] = "-".join(str(int(x)) for x in lab.split("-"))
            if meaning == "month+issue":   # «N-ro» = the month, seen on the covers (2026-10-08, a redowse: Jamin's
                r["issue"] = r["month"]     # issue column was empty)
        elif lab and meaning == "part" and re.fullmatch(r"[1-9]\d*", lab):
            r["label_as_filed"] = f"part {lab}"
            r["notes"] = "; ".join(x for x in (r["notes"], "a 50-page part of the year's volume as the ÖNB delivered it, not an issue") if x)
        elif lab and meaning == "issue" and re.fullmatch(r"\d+(-\d+)*", lab):
            r["issue"] = "-".join(str(int(x)) for x in lab.split("-"))
        elif stem in LABEL_READ:               # a label that is not the issue, read from the masthead (2026-10-24)
            r["issue"], r["month"], why = LABEL_READ[stem]
            r["label_as_filed"] = lab
            r["notes"] = "; ".join(x for x in (r["notes"], why) if x)
        elif lab:
            r["label_as_filed"] = lab
        r["parsed_by"] = "B"; return r
    m = Y.search(stem)
    if m:
        r["year"] = m.group(1); r["parsed_by"] = "Y"
        rest = stem[m.end():].strip("._- ")
        if rest: r["label_as_filed"] = rest
        return r
    r["parsed_by"] = "-"; return r


BPEAPE_TSV = os.path.join(HERE, "..", "published", "heterophony-resources", "bpeape-proofreading", "sources", "derived",
                          "bpeape-entries.tsv")


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    for a_, b_ in (("cx", "c"), ("gx", "g"), ("hx", "h"), ("jx", "j"), ("sx", "s"), ("ux", "u")):
        s = s.replace(a_, b_)
    return re.sub(r"[^a-z]", "", s)


def candidates(rows, out, minimum=2, top=8):
    """For each title with >= `minimum` items: the `top` BPEAPE entries most like it, by title likeness, with a bonus
    when the entry's stated years cover the title's years. A worksheet for a checker, never a match."""
    import difflib, collections
    E = []
    for l in open(BPEAPE_TSV, encoding="utf-8"):
        x = l.rstrip("\n").split("\t")
        if len(x) >= 4 and x[0].isdigit():
            ti = x[2]
            forms = {_fold(ti)}
            m_ = re.match(r"(.+?),\s*(The|L[’']|La|Le|Les|El|Il|Der|Die|Das|De|Het)\s*$", ti)
            if m_: forms.add(_fold(m_.group(2) + m_.group(1)))
            for v in re.findall(r"Titolvarianto:\s*([^.;]+)", x[3]): forms.add(_fold(v))
            E.append((int(x[0]), ti, x[3], forms))
    by = collections.defaultdict(list)
    for r in rows: by[r["title_key"]].append(r)
    L = ["# BPEAPE candidates per title (worksheet; GENERATED by tools/ocr-item-table.py --bpeape-candidates). For a checker:",
         "# pick the entry that is the title, or none. Ranked by title likeness (also the article-first form and any Titolvarianto), + 0.5 when the entry's years cover ours, - 0.3 when they miss them.", ""]
    for key, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if len(rs) < minimum: continue
        ys = sorted({int(y) for r in rs for y in re.findall(r"1[89]\d\d|20\d\d", r["year"])})
        fk = _fold(key)
        sc = []
        for n, ti, body, ft in E:
            s = max(difflib.SequenceMatcher(None, fk, f_).ratio() for f_ in ft)
            if s < 0.45: continue
            ey = [int(y) for y in re.findall(r"(?<!\d)(1[89]\d\d|20\d\d)(?!\d)", body[:400])]
            if ys and ey and min(ey) <= ys[0] + 1 and (max(ey) >= ys[-1] - 1 or re.search(r"\d{4}\s*-\s*[.,;)]", body[:400])):
                s += 0.5
            elif ys and ey and (min(ey) > ys[-1] + 2 or max(ey) < ys[0] - 2):
                s -= 0.3
            sc.append((s, n, ti, body))
        sc.sort(reverse=True)
        L.append(f"## {key}  ({len(rs)} files; years {ys[0] if ys else '?'}–{ys[-1] if ys else '?'}; e.g. "
                 + " · ".join(r["item"] for r in rs[:3]) + ")")
        for s, n, ti, body in sc[:top]:
            L.append(f"- n-ro {n} · {s:.2f} · {ti} — {body[:240]}")
        if not sc: L.append("- (no entry with a title like this)")
        L.append("")
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print(f"candidates for {sum(1 for k, rs in by.items() if len(rs) >= minimum)} titles → {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--bpeape-candidates", action="store_true", help="write the BPEAPE worksheet to --out instead")
    ap.add_argument("--keys-preview", type=int, metavar="N", help="print the keys the unkeyed items would get (N samples "
                    "and every item whose key differs from its name); write nothing")
    ap.add_argument("--assign-keys", action="store_true", help="ADD the unkeyed items' keys to OCR-ITEM-KEYS.tsv; write nothing else")
    ap.add_argument("--rename", nargs=2, metavar=("OLD", "NEW"), help="a file renamed: ADD a row giving NEW the key of "
                    "OLD (run BEFORE --assign-keys, so the new name is not keyed afresh); write nothing else")
    a = ap.parse_args()
    KEY_PINNED.update({st: hachette_key(r) for st, r in HACHETTE.items()})   # cupel 31's clippings (HACHETTE above)
    if a.rename:
        old, new = a.rename; have = read_keys()
        if old not in have: sys.exit(f"refusing: {old} has no key")
        if new in have: sys.exit(f"refusing: {new} already has a key ({have[new]})")
        with open(KEYS_TSV, "a", encoding="utf-8") as f: f.write(f"{new}\t{have[old]}\t{old}\n")
        print(f"{old} → {new}: key {have[old]} kept"); return
    sys.path.insert(0, HERE)
    import ocr_replace_guard as RG   # the fixed name geniza/OCR-ITEM-TABLE.tsv, replaced only when committed
    why = None if (a.keys_preview is not None or a.assign_keys) else RG.may_replace(a.out)
    if why: sys.exit(why)
    stems = [os.path.splitext(os.path.basename(l.strip()))[0] for l in open(a.pdfs, encoding="utf-8") if l.strip()]
    rows = [parse(s) for s in sorted(set(stems), key=lambda s: (_ps.natural(s), s))]   # the name breaks ties: a fixed order
    for r in rows:   # the Hachette clippings (cupel 31): the ÖNB catalogue's title and date (HACHETTE above)
        h = HACHETTE.get(r["item"])
        if not h: continue
        fx = HACHETTE_FIX.get(r["item"])
        d = hachette_ymd(dict(h, date=fx[1]) if fx else h)
        r.update(title_key="onb-hachette", title=h["title"].strip(), parsed_by="C",
                 origin=f"ÖNB, the Hachette press clippings, {h['ac']}, {h['mappe']}: {h['viewer']} "
                        f"(sources/onb-hachette-1898-1915/CLIPPINGS.tsv)",
                 notes="; ".join(x for x in (f"author in the catalogue: {h['author'].strip()}" if h.get("author", "").strip() else "",
                                             "no date in the catalogue" if not d else
                                             f"the catalogue's date «{d[3]}», two days: the first taken" if d[3] else
                                             "the catalogue gives the month only" if d[2] is None else "",
                                             f"the catalogue's date «{fx[0]}» corrected by the page: {fx[2]} "
                                             f"(dowse/onb-hachette-1898-1915/CATALOGUE-DATE-FIXES.tsv)" if fx else "") if x))
        if d:
            r.update(year=d[0], month=str(d[1]), date=f"{d[0]}-{d[1]:02d}" + (f"-{d[2]:02d}" if d[2] else ""))
            if d[2]: r["day"] = str(d[2])
    # BORN-DIGITAL ITEMS (2026-10-10, agreed with Ezri: plans/relay-miles-to-ezri-born-digital-2026-10-09.md): a row each,
    # from the born-digital lists (proposed and signed), so that ocr-item-dates.py dates them and the kind has one source
    import born_digital_lines as BDL
    have = {r["item"] for r in rows}
    # A FINDER LIST HAS NO ROWS HERE (2026-12-22, Miles): the six journal indexes' 691 volumes (…-PROPOSED-biblio-indexes.txt, «a
    # finder, never to be signed»; the editor 2026-12-21) are searched, never cited as items, and a
    # key once given is never removed
    for it, b in sorted({k: v for k, v in BDL.lists("proposed").items() if "biblio-indexes" not in v["file"]}.items()):
        if it in have:
            sys.exit(f"born-digital item {it} clashes with a corpus PDF of the same name")
        r = {k: "" for k in COLS}
        r.update(item=it, title_key=it, parsed_by="BD", origin=f"born-digital: {b.get('path', '')} ({b['file']})",
                 notes=f"born-digital text ({b.get('label', '')}), searched as given: no OCR, no ledger")
        rows.append(r)
    prim, lang_table = primary_languages()
    ids = archive_ids()
    pm = from_page_map()
    # THE SIGNED KIND WINS (2026-10-24, the editor 20:4x, on the kind column contradicting signed lines: «that isn't going
    # to take long, surely»). The date rule above knows 1914 / 1931 only, not a batch's scope rulings (cupel15: the
    # Volapük press before 1887 SECONDARY; modern afterwords SECONDARY). Where an item's signed lines all carry one kind,
    # that kind is the column's; the date rule's, if different, is named in written_from. Lines of both kinds (scoped
    # stretches): the date rule's kind stays, and the note says so.
    _sd = importlib.util.spec_from_file_location("ocr_dowse", os.path.join(HERE, "ocr-dowse.py"))
    _D = importlib.util.module_from_spec(_sd); _sd.loader.exec_module(_D)
    signed_kind = {}
    for it, (sf, _, xs) in _D.signed_lines().items():
        ks = {"PRIMARY" if "; PRIMARY" in " | ".join(x) else "SECONDARY" if "SECONDARY LITERATURE" in " | ".join(x) else ""
              for x in xs}
        signed_kind[it] = (ks, sf)
    dt = {}
    dfs = sorted(glob.glob(os.path.join(os.path.dirname(PAGE_MAP), "OCR-ITEM-DATES-*.tsv")))
    for l in (open(dfs[-1], encoding="utf-8") if dfs else []):
        x = l.rstrip("\n").split("\t")
        if l.startswith("#") or x[0] == "item" or len(x) < 4: continue
        dt[x[0]] = x
    coll = {}   # the collections (ITEM-COLLECTIONS.tsv: item, first year, last year, what)
    _cp = os.path.join(os.path.dirname(PAGE_MAP), "ITEM-COLLECTIONS.tsv")
    for l in (open(_cp, encoding="utf-8") if os.path.exists(_cp) else []):
        x = l.rstrip("\n").split("\t")
        if not l.startswith("#") and x[0] != "item" and len(x) >= 3: coll[x[0]] = x
    for r in rows:
        if r["item"] in dt and r["parsed_by"] != "R":   # an issue read by hand (ISSUES_READ) keeps its own year
            x = dt[r["item"]]
            r["written"], r["kind"] = x[1], x[3]
            r["written_from"] = x[2] + (f" ({x[4]})" if len(x) > 4 and x[4] else "")
            # a born-digital row has no name parse, so no year of its own: where the dates file's year is RULED (read on the
            # item: a masthead, the minutes it prints), that year is its year (2026-10-29, Ezri: the handwritten Svisa Espero
            # 1903 and Juna Esperantisto 1903–1904 missing from the sources page's years). Not the other dating methods: a
            # book's year of writing is not its edition's year
            if r["parsed_by"] == "BD" and not r["year"] and x[2] == "ruled" and re.fullmatch(r"\d{4}", x[1] or ""):
                r["year"] = x[1]
            # A RULED YEAR OVER THE NAME'S (the editor 2026-11-18 21:1x; 21:2x he said this should be the next job): the Bitoteko files' names begin with their handle («1880_Nova_sento_1910_n.009», «1996_Moderna_Humoro_
            # 1911_n.01»), which the name parse took for the year; where the editor ruled the item's year, that year stands
            # (six rows on 2026-11-18, the others Lingvo Internacia 1914.7, published 1920, a Couturat item and the Kosmoglott plan)
            elif x[2] == "ruled" and re.fullmatch(r"\d{4}", x[1] or "") and r["year"] and not r["year"].startswith(x[1]):
                r["year"] = x[1]
        elif r["year"]:
            r["written"], r["written_from"] = r["year"], "the item's year"
            y0 = re.match(r"\d{4}", r["year"])   # a volume may span two years («1906–1907»): its first year
            cut = 1931 if prim.get(r["item"]) in ("ido", "occidental", "novial", "latino-sine-flexione") else 1915   # the Ido/Occidental/Novial cutoff, and Peano's Interlingua (approved by the editor, 2026-10-11 03:1x); Esperanto 1914 inclusive (2026-10-10 18:1x)
            r["kind"] = ("PRIMARY" if int(y0.group(0)) < cut else "SECONDARY") if y0 else ""
            if y0 and cut == 1931 and 1915 <= int(y0.group(0)) < 1931: r["written_from"] += " (Ido/Occidental/Novial cutoff 1931)"
        if r["item"] in signed_kind:
            ks, sf = signed_kind[r["item"]]
            if len(ks) == 1 and "" not in ks:
                k = next(iter(ks))
                if k != r["kind"]:
                    r["written_from"] = (r["written_from"] + "; " if r["written_from"] else "") + \
                        f"kind as signed ({sf})" + (f", the date rule gives {r['kind']}" if r["kind"] else "")
                    r["kind"] = k
            elif ks >= {"PRIMARY", "SECONDARY"}:
                r["written_from"] = (r["written_from"] + "; " if r["written_from"] else "") + \
                    f"signed in both kinds by scope ({sf})"
        # A COLLECTION (2026-12-08, Miles; the smelt runbook, batch 9's S5 (a)): documents of many years, the «written» year
        # only the first's; harvest-facts.py reads the note and gives an undated saying from it no «≤ written» guess
        if r["item"] in coll:
            c = coll[r["item"]]
            r["written_from"] = (r["written_from"] + "; " if r["written_from"] else "") + \
                f"collection ({c[1]}–{c[2]}): no upper bound for a date guess".replace("–)", ")")
        if r["item"] in pm:
            r["first_text_page"], r["pagination"] = pm[r["item"]]
        if r["parsed_by"] == "BD":
            pass   # its origin is the list's
        elif r["item"] in ids:
            r["origin"] = ids[r["item"]]
        elif r["parsed_by"] == "N":
            r["origin"] = "ÖNB / ANNO, title code " + r["notes"].replace("ANNO title code ", "")
        elif r["item"] in COPIES:
            r["origin"] = COPIES[r["item"]][1]
        else:
            for pat, o in ORIGIN_STATED:
                if re.search(pat, r["item"]): r["origin"] = o; break
        if not r["title"] and r.get("title_key") in TITLE_BY_KEY:   # overridden below where a BPEAPE row matches
            r["title"] = TITLE_BY_KEY[r["title_key"]]
        if not r["title"]:   # runs filed volume by volume, whose title_key differs per volume: by the item's name
            for pat, t in TITLE_BY_ITEM:
                if re.search(pat, r["item"], re.I): r["title"] = t; break
        for pat, n, title, why in BPEAPE:
            if re.search(pat, r["item"], re.I):
                r["title"] = title
                if n is not None: r["bpeape"] = str(n)
                else:
                    r["bpeape"] = "not a periodical" if "not a periodical" in why else "not found"
                    r["notes"] = "; ".join(x for x in (r["notes"], "BPEAPE: " + why) if x)
                break
        if r["bpeape"]: continue
        for pat, why in OUTSIDE:
            if re.search(pat, r["item"], re.I):
                r["bpeape"] = "none: " + why.split(" (")[0]
                r["notes"] = "; ".join(x for x in (r["notes"], "outside BPEAPE: " + why) if x); break
        if not r["bpeape"] and prim.get(r["item"]) in LANG_OUTSIDE:
            lg = LANG_OUTSIDE[prim[r["item"]]]
            r["bpeape"] = f"none: {lg}"
            r["notes"] = "; ".join(x for x in (r["notes"], f"outside BPEAPE: {lg} by the language table ({lang_table})") if x)
    have = read_keys()
    SRC = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza", "sources")
    folders = {}
    for l in open(a.pdfs, encoding="utf-8"):
        if l.strip():
            st = os.path.splitext(os.path.basename(l.strip()))[0]
            folders.setdefault(st, os.path.relpath(os.path.dirname(os.path.realpath(l.strip())), os.path.realpath(SRC)))
    fresh = new_keys([r["item"] for r in rows], have, folders)
    if a.keys_preview is not None:
        import random
        rnd = random.Random(0); fr = sorted(fresh.items())
        print(f"{len(have)} items keyed; {len(fresh)} would be keyed now")
        for it, k in rnd.sample(fr, min(a.keys_preview, len(fr))):
            print(f"  {it}  →  {k}")
        odd = [(it, k) for it, k in fr if k != it]
        print(f"{len(odd)} whose key differs from the name (spaces, capitals, other characters, length, pinned):")
        for it, k in odd: print(f"  {it}  →  {k}")
        return
    if a.assign_keys:
        new = not os.path.exists(KEYS_TSV)
        with open(KEYS_TSV, "a", encoding="utf-8") as f:
            if new:
                f.write("# OCR-ITEM-KEYS.tsv: every item's key (tools/ocr-item-table.py --assign-keys). ONLY EVER ADDED TO: a key "
                        "once written is never changed, so that locators keep working; a renamed file keeps its key by a row naming its "
                        "old name in renamed_from (--rename). Never hand-edit.\nitem\tkey\trenamed_from\n")
            for it, k in sorted(fresh.items()): f.write(f"{it}\t{k}\n")
        print(f"added {len(fresh)} keys → {KEYS_TSV} ({len(have) + len(fresh)} in all)"); return
    if fresh:
        sys.exit(f"refusing: {len(fresh)} items have no key (e.g. {sorted(fresh)[:3]}); run --assign-keys first")
    if len(set(have.values())) != len(have):
        sys.exit("refusing: OCR-ITEM-KEYS.tsv gives one key to two items")
    for r in rows:
        r["key"] = have[r["item"]]; r["citation"] = CITATIONS.get(r["item"], "")
    miss = sorted(set(CITATIONS) - {r["item"] for r in rows})
    if miss: sys.exit(f"refusing: CITATIONS names items not in the table: {miss}")
    if a.bpeape_candidates:
        candidates(rows, a.out); return
    final, a.out = a.out, a.out + ".new"
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(f"# GENERATED by tools/ocr-item-table.py from {os.path.basename(a.pdfs)}. Do not hand-edit — re-run it. "
                "Empty columns are not yet filled, never guessed; «label_as_filed» = a part of the name whose meaning "
                "is not yet checked.\n")
        f.write("\t".join(COLS) + "\n")
        for r in rows: f.write("\t".join(r[k] for k in COLS) + "\n")
    print("\n".join(RG.report(final, a.out, ("item",), [k for k in COLS if k != "item"])))
    os.replace(a.out, final); a.out = final
    from collections import Counter
    c = Counter(r["parsed_by"] for r in rows)
    print(f"{len(rows)} items → {a.out}; parsed by: {dict(sorted(c.items()))}; "
          f"with an issue: {sum(1 for r in rows if r['issue'])}; with a month: {sum(1 for r in rows if r['month'])}; "
          f"label as filed: {sum(1 for r in rows if r['label_as_filed'])}; titles: {len(set(r['title_key'] for r in rows))}; "
          f"with a BPEAPE number: {sum(1 for r in rows if r['bpeape'][:1].isdigit())}; "
          f"outside BPEAPE: {sum(1 for r in rows if r['bpeape'].startswith('none:'))}; "
          f"pagination volume/issue: {sum(1 for r in rows if r['pagination']=='volume')}/{sum(1 for r in rows if r['pagination']=='issue')}; "
          f"with an origin: {sum(1 for r in rows if r['origin'])} (archive.org {sum(1 for r in rows if 'archive.org/details' in r['origin'])}, tempa.bitarkivo.org {sum(1 for r in rows if 'tempa.bitarkivo' in r['origin'])})")


if __name__ == "__main__":
    main()
