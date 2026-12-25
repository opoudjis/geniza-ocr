#!/usr/bin/env python3
r"""ocr-text-languages-table — THE LANGUAGE TABLE: every language each text prints, every script, with its evidence.

    tools/ocr-text-languages-table.py <evidence.tsv> <look-evidence.tsv> --out <tsv>
    e.g. (from geniza/) ../../../tools/ocr-text-languages-table.py OCR-TEXT-LANGUAGES-EVIDENCE-2026-10-03.tsv \
         OCR-TEXT-LANGUAGES-LOOK-EVIDENCE-2026-10-03.tsv --out OCR-TEXT-LANGUAGES-2026-10-03.tsv

WHY. On 2026-10-03 (18:1x–18:2x) the editor asked for a table mapping texts to the languages they contain, which should
have acted as a filter, with Russian, Greek, Georgian and Armenian entries; it must track ALL languages, and the
other-script languages (Ukrainian, Georgian, Armenian, Greek) were to be done at once. The gate's `all_seconds` held Latin-script languages only, so the
28 Sep Cyrillic chain (keyed on script detection alone) read Greek, Ido and Latin headings as Russian.
SCRIPT and LANGUAGE are separate fields (the editor queried the Hebrew at 18:16: *Posta Mundi* 20 prints Ido in Hebrew letters).

SOURCES, per language, in the `evidence` column:
  gate      the gate's primary language and `all_seconds` (Latin script; detected or declared)
  look:N    N pages where a blind look (26 Sep – 1 Oct) saw it (OCR-TEXT-LANGUAGES-LOOK-EVIDENCE; report beside it)
  auth:N    N pages whose authoritative readings (hand, vision, text layer) print its script / its marker letters
  lex:N     N pages whose Russian-model reading has >= 15 Russian-list words (Russian only)
  mask      the item's MASK-KATHYE.json (Georgian/Armenian masking, 27 Sep)
  ruling    an editor's ruling (ocr-absence-ledger.py PRESENCE_ONLY_NAMED: Greek)
RULES (non-Latin): russian ⇐ look, or lex >= 5, or lex >= 1 with Cyrillic in an authoritative reading, or pre-reform /
ы э letters in one; ukrainian ⇐ look, or є ї ґ; belarusian ⇐ look, or ў; greek ⇐ look, auth, or ruling; georgian,
armenian ⇐ look, auth, or mask. A language on weaker evidence is listed with `?` and the row is flagged DOUBT.
FLAGS: RUS-READ-NO-RUSSIAN = the item has Russian-model readings on disk but the table gives it no Cyrillic language:
those readings are junk and must not reach the Russian companion, the ledger's bi-script label, or any rule.
READS ONLY. WRITE-SET: the --out TSV alone, refused if it exists.
"""
import os, re, sys, csv, argparse, importlib.util, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ocr_second_scripts as SS   # the Japanese, Georgian and Armenian blocks of a page (CU20, 2026-12-17)
R_ROOT = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza", "sources", "ocr-rendersearch")
SCRIPT_OF = {"russian": "cyrillic", "ukrainian": "cyrillic", "belarusian": "cyrillic", "serbian-or-macedonian": "cyrillic",
             "bulgarian": "cyrillic", "russian-cited": "cyrillic", "cyrillic-cited": "cyrillic", "serbian-cited": "cyrillic",
             "cyrillic": "cyrillic", "cyrillic-unspecified": "cyrillic", "greek": "greek", "greek-polytonic": "greek",
             "georgian": "georgian", "armenian": "armenian", "hebrew": "hebrew", "japanese": "japanese",
             "arabic-script": "arabic", "chinese-script": "han", "korean": "hangul", "other-script": "other"}
# «-cited» = a few names, titles or quoted words in another language (< CITED distinct Cyrillic words of 4+ letters in the
# authoritative readings). The script is printed, the text is not in that language: a cited language NEVER licenses a
# model run, a search file of its own or a bi-script label.
CITED = 30
CITED_SHARE = 0.05   # a non-Cyrillic script on fewer than 5% of an item's pages is cited (BK 2015: Greek on 4 of 392)
# DECLARED languages (a new item, e.g. a cupel batch, before any reading of it can show its scripts): item-name prefix →
# (languages, provenance). Added to the item's row with «declared» as evidence. The Russian reader refuses an item not in
# the table, so a batch's languages are declared here at intake and the table rebuilt before its Russian passes.
DECLARED = {"korzhenkov-historio-2005": (("esperanto", "russian-cited"),
                                        "cupel3, C1 look 2026-10-06 (Esperanto running text throughout; Russian only in the "
                                        "imprint of the contents page and a title on p. 10); decided by the editor, 2026-10-06"),
            "LEsperantiste.1907.5.1": (("esperanto", "french"),
                                       "cupel4, C1 look 2026-10-07 (the Gallica copy of L'Espérantiste May 1907: French and "
                                       "Esperanto running text, Latin script only, as the ÖNB copy LEsperantiste.1907.5); "
                                       "decided by the editor, 2026-10-07"),
            "Esperanto-UEA_1912_n136_dec20.1": (("esperanto",),
                                                "cupel5, C1 look 2026-10-07 (the ÖNB copy of Esperanto (UEA) 20 Dec 1912: "
                                                "Esperanto running text, Latin script only; other languages only in names and "
                                                "addresses, as the archive.org copy Esperanto-UEA_1912_n136_dec20); "
                                                "decided by the editor, 2026-10-07"),
            "reu-bofron-esenco-1906": (("russian", "esperanto-cited"),
                                       "cupel7, C1 look 2026-10-10 (Esenco kaj estonteco in Russian, 1906: Russian running text "
                                       "in the pre-reform spelling; Esperanto only in cited words and endings); editor 2026-10-10 "
                                       "17:5x «the rest stand as is»"),
            "reu-pola-adresaro-1909": (("esperanto", "polish-cited"),
                                       "cupel7, C1 look 2026-10-10 (Pola adresaro 1909: Esperanto running text; Polish in names and "
                                       "addresses); decided by the editor, 2026-10-10"),
            "reu-esperanto-lernolibro-1893": (("russian", "esperanto"),
                                       "cupel7, C1 look 2026-10-10 (Esperanto lernolibro 1893: Russian explanations and Esperanto "
                                       "texts and word lists, both running text); decided by the editor, 2026-10-10"),
            "katalogo_1912": (("esperanto", "russian"),
                              "cupel7, C1 look 2026-10-10 (the 1912 catalogue: Esperanto book titles; Russian in the price "
                              "heading and Russian titles); editor ruled on 2026-10-10 that in 1912 the presence of Russian will not "
                              "just be incidental, so it is both languages"),
            "privat-historio-1927-vol2": (("esperanto",),
                                          "cupel6, C1 look 2026-10-08 (Privat, Historio de la lingvo Esperanto, vol. 2, "
                                          "1927: Esperanto running text, Latin script only; other languages only in names "
                                          "and titles); decided by the editor, 2026-10-09")}
# The editor's rulings on a look's unnamed Cyrillic etc.: item-name prefix → (from, to, provenance)
#   (to None = the entry is dropped: the ruling says the language is not there)
# cupel8, La Belga Sonorilo, the per-issue run (archive.org, 1902–1914): declared by year, as the ÖNB bound volumes' rows
# have them. 1911 and 1912 by issue: a year prefix would also catch the three gated «.bitarkivo» copies of 1911 n-roj
# 139, 143 and 1912 n-ro 155 (byte-identical files, outside the batch). «…_1912_n158_nov» covers its «_suplemento».
_BS_WHY = ("cupel8, C1 look 2026-10-10 (La Belga Sonorilo: Esperanto and French running text throughout, e.g. Lemaire "
           "in French, 1914; Dutch in 1902–1905; Ido running text from 1908, e.g. «Idala transskribo», 1914; as the "
           "ÖNB volumes' rows); decided by the editor, 2026-10-10")
DECLARED.update({f"LaBelgaSonorilo_{y}": (("esperanto", "french", "dutch"), _BS_WHY) for y in range(1902, 1906)})
DECLARED.update({f"LaBelgaSonorilo_{y}": (("esperanto", "french"), _BS_WHY) for y in (1906, 1907)})
DECLARED.update({f"LaBelgaSonorilo_{y}": (("esperanto", "french", "ido"), _BS_WHY) for y in (1908, 1909, 1910, 1913, 1914)})
DECLARED.update({f"LaBelgaSonorilo_{s}": (("esperanto", "french", "ido"), _BS_WHY) for s in (
    "1911_n138_jan", "1911_n139_jan", "1911_n140_mar", "1911_n141_apr", "1911_n142_maj", "1911_n144_jul-aug",
    "1911_n145_sep", "1911_n146_okt", "1911_n147_nov", "1911_n148_dec", "1912_n149_jan", "1912_n150_feb",
    "1912_n151_mar", "1912_n152_apr", "1912_n153_maj", "1912_n154_jun", "1912_n156_aug", "1912_n157_sep",
    "1912_n158_nov")})
_C9_OK = "decided by the editor, 2026-10-12 (the four declarations spelled out)"
DECLARED.update({
    "zakrzewski-historja-1906": (("polish", "esperanto"),
                                 "cupel9, C1 look 2026-10-12 (Polish prose with Esperanto quoted, frame 45; the grammar "
                                 "section, DjVu pp. 15–27, sets out Esperanto: profiles/by-source/zakrzewski-three-works-2026-09-05.md); " + _C9_OK),
    "Esperanto-UEA_1913_n152_aug24": (("esperanto",),
                                      "cupel9, C1 look 2026-10-12 (PDF pages 1, 13, 26: Esperanto throughout, with Kongresa "
                                      "Gazeto n-ro 4 of 27 Aug 1913); " + _C9_OK),
    "hvorostin_cara_cenzuro_1972": (("esperanto",),
                                    "cupel9, C1 look 2026-10-12 (PDF pages 1, 10, 20: Esperanto typescript; the Russian archive "
                                    "references are in Latin letters, no Cyrillic); " + _C9_OK),
    "gasparikova-pollak-1987-interhelpo": (("slovak",),
                                           "cupel9, C1 look 2026-10-12 (PDF page 12, printed 627: Slovak prose); the word list "
                                           "tools/lexicons/slovak.txt built the same day (on the editor's request); " + _C9_OK),
})
# cupel10 (the Sidorov scans): the 26 declarations spelled out in an internal record (2026-10-13, not published)
_C10_OK = "decided by the editor, 2026-10-13 (the 26 declarations spelled out)"
_C10 = lambda seen: f"cupel10, C1 look 2026-10-13 ({seen}); " + _C10_OK
_C10_KRON = _C10("Esperantista Movado, Kronstadt: Esperanto and post-1918 Russian running text; the Esperanto typed with "
                 "apostrophes for the hats")
_C10_BITNER = _C10("Esperanto headwords, old-spelling Russian glosses")
DECLARED.update({
    "devjatnin_verkaro_libro_1_1906": (("esperanto",), _C10("Esperanto verse and drama throughout")),
    "devjatnin_plena_verkaro_libro_3_1908": (("esperanto", "russian-cited"),
                                             _C10("Esperanto throughout; Russian only in the printer's imprint and the "
                                                  "publisher's list")),
    "devjatnin_artista_biblioteko_internacia_n_1_1910": (("esperanto",), _C10("Esperanto drama throughout")),
    "krilov_fabloj_1910": (("esperanto", "russian-cited"), _C10("Esperanto verse; Russian only in the imprint and a stamp")),
    "durer_albumo_1911": (("esperanto", "german-cited"),
                          _C10("front matter only, the editor's ruling: the Esperanto «Antaŭparolo»; German in the imprint")),
    "tiflisano_poemaro_1911": (("esperanto",), _C10("Esperanto verse")),
    "drezen_pri_terminaro_1935": (("esperanto",), _C10("Esperanto prose, tables, footnotes")),
    "laborista_esperanta_movado_anta_la_mondmilito": (("esperanto",), _C10("De Bruin 1936: Esperanto prose and documents")),
    "ora_jarlibro_de_uea_1937": (("esperanto",), _C10("Esperanto lists and tables")),
    "maimon_la_kashita_vivo_de_zamenhof_1978": (("esperanto",),
                                                _C10("Esperanto prose and name index; Cyrillic only in handwritten pencil notes")),
    "ludovikito_senlegenda_biografio_de_zamenhof_1982": (("esperanto",), _C10("Esperanto typescript, all lower case")),
    "jankowski_esperanto_mono_2000": (("esperanto",), _C10("Esperanto prose")),
    "haupenthal_pri_la_start_kondichoj_2013": (("esperanto", "german-cited"),
                                               _C10("Esperanto prose; German titles cited in the references")),
    **{s: (("esperanto", "russian"), _C10_KRON) for s in (
        "esperantista_movado_1920_n_1", "esperantista_movado_1920_n_2", "esperantista_movado_1920_n_3",
        "esperantista_movado_1921_n_1_2", "esperantista_movado_1921_n_3")},
    "rugha_esperantisto_1921_1": (("esperanto", "russian"),
                                  _C10("Ruĝa Esperantisto 1921: Esperanto in the h-system, Russian running text")),
    "informilo_c_k_seu__1926_27__nn9_12": (("russian", "esperanto"), _C10("Russian main text, Esperanto sections")),
    "poemo_pri_la_militiro_de_igor_1908": (("esperanto", "russian"),
                                           _C10("parallel columns, Esperanto and old-spelling Russian")),
    "eo_ru_vortaro_1908": (("esperanto", "russian"), _C10_BITNER),
    "plena_eo_ru_vortaro_1908": (("esperanto", "russian"), _C10_BITNER),
    "belousov_eroshenko_amiko_de_lusin_1975": (("russian",), _C10("Russian running text")),
    "belousov_eroshenko_pioniro_1985": (("russian",), _C10("Russian running text")),
    "vivis_vojaghis_verkis_2015": (("esperanto", "japanese-cited"),
                                   _C10("the Esperanto part, printed pp. 2–47; the Japanese part, printed pp. 53–99, out of "
                                        "scope by the editor's ruling (option a)")),
})
# cupel11 (Brazila Esperantisto 1907–1918, ANNO's 55 issues and BitArkivo's July 1907): one declaration for the run
_C11 = ("cupel11, C1 look 2026-10-14 (168 pages, the first, middle and last of each of the 56 issues, four readers: "
        "Esperanto and Portuguese running text throughout, Portuguese in parallel columns («Frazaro»), verse, prose, notices "
        "and advertisements; French and English in short passages only, under the 5% bar); editor 2026-10-14 01:1x "
        "«make portuguese happen» (the declaration spelled out: esperanto main, portuguese second; the Esperanto word list "
        "scores it; Portuguese credited through tools/lexicons/portuguese.txt, built the same night; no Russian pass)")
DECLARED.update({
    "ANNO_e3g_": (("esperanto", "portuguese"), _C11),
    "brazilaesperantisto_1907_j01_n4_jul_600ppp": (("esperanto", "portuguese"), _C11),
})
# cupel13 (the 18 with no other copy known: Lublin's PDFs, rendered whole, and Esperanta Rubriko from archive.org)
_C13_OK = ("decided by the editor, 2026-10-14 (the declarations spelled out per item: languages in order, the main first; the "
           "evidence; the effect: which word list scores it, which second-language passes it licenses)")
_C13 = lambda seen: f"cupel13, C1 look 2026-10-14 ({seen}); " + _C13_OK
DECLARED.update({
    "VIjfJaarEsperantoInNederland_1909_kul46590": (("dutch", "esperanto"), _C13("Dutch prose; Dutch 40% of its words, not counting words also Esperanto")),
    "Krytyka_1912_R14Cz2_": (("polish", "esperanto-cited"), _C13("Polish prose; Polish 43% (the congress pieces Lublin's catalogue names are not in these issues, board 2026-10-14)")),
    "LEsperanto_1914_kul": (("esperanto", "italian"), _C13("Esperanto and Italian glossaries, notes and an Italian article; Italian 7–27%; Portuguese and Latin cited on one page each")),
    "LaEsperantisto_1910_n12_kul44805": (("esperanto", "german"), _C13("Fritz Stephan's monthly: Esperanto, German advertisements; German 9%")),
    "FotoRevuoInternacia_1906_n01_kul47247": (("esperanto", "french"), _C13("Esperanto and French in parallel columns; French 13%")),
    "esperantarubriko_1910-1911_n01-30": (("esperanto", "spanish", "catalan"), _C13("the Esperanto column of La Publicidad (Barcelona), Spanish and Catalan running text")),
    "LaJubileaKongresoDeEsperanto_1912_kul46721": (("esperanto",), _C13("Esperanto, 91%")),
    "JubileaUniversalaKongresoEsperanti_1912_kul47031": (("esperanto",), _C13("an album, Esperanto captions and lists")),
    "OraLibroDeLaEsperantoMovado_1887_kul46892": (("esperanto",), _C13("Esperanto, 93%")),
    "OficialaJarlibro_1912_kul43114": (("esperanto",), _C13("Esperanto, delegate lists")),
    "AntauenKunKredoLiteraturaJarlibroD_1911_kul46752.part": (("esperanto",), _C13("the cut: front matter and Dobrzański's two pieces, Esperanto")),
})
_C12_OK = ("decided by the editor, 2026-10-15 (the declarations spelled out per journal: languages in order, the main first; the "
           "measure; the effect: the Esperanto list scores both, Dutch licenses the Dutch second-model pass, not --main)")
_C12 = lambda seen: f"cupel12, C1 look 2026-10-15 ({seen}); " + _C12_OK
DECLARED.update({
    "ANNO_e1t_": (("esperanto", "dutch"), _C12("Nederlanda Katoliko 1910–1915, ÖNB: Dutch running text in every issue looked at "
                                              "(mastheads, articles, the official part, parallel columns, advertisements); Dutch "
                                              "7.8–37.4% of the words, median 20.2%, not counting words also Esperanto")),
    "ANNO_e4a_": (("esperanto",), _C12("Espero Katolika 1903–1914, ÖNB: Esperanto running text; Latin, French, German, Italian, "
                                      "Hungarian, English, Dutch cited only, none above 1.3%")),
    "EsperoKatolika_1907_n49_kul44785": (("esperanto",), _C12("Espero Katolika 1907/08 n-ro 49, Lublin's, the issue Vienna lacks")),
    "EsperoKatolika_1909_n56_kul45291.part": (("esperanto",), _C12("Espero Katolika 1909, printed pp. 212-213, Lublin's PDF pp. 32-33: the leaf Vienna's ANNO_e4a_19090157 lacks (LACUNAE.tsv; decided by the editor, 2026-10-16)")),
})
_C14_OK = ("decided by the editor, 2026-10-17 (the declarations spelled out per run: languages in order, the main first; the "
           "evidence, the C1 look of 2026-10-16, three pages an item; the effect, the list that scores it and the passes licensed)")
_C14 = lambda seen: f"cupel14, C1 look 2026-10-16 ({seen}); " + _C14_OK
DECLARED.update({
    # Latino sine flexione, its own name and list since 2026-10-17 05:1x (the editor chose option b and approved it: tools/lexicons/latino-sine-
    # flexione.txt by tools/build-lsf-lexicon.py; an internal record, 2026-10-17, not published). Before that, «occidental»
    # by the editor's ruling of 2026-10-12 as a naturalistic proxy (option (a) at C5.2), which could not tell it from Esperanto
    "ScholaEtVita_": (("latino-sine-flexione",), _C14("Schola et Vita 1926–1934, Lublin: Latino sine flexione, Peano's Interlingua; "
                                                     "Latin, Italian, French, English cited only") + "; the language's own list, decided by the editor, 2026-10-17"),
    "ANNO_e0g_": (("occidental",), _C14("Kosmoglott 1922–1926, ÖNB, and the c. 1972 plan of the run: Occidental; one 1926 article "
                                       "«Skribat in Medial», about 20 lines, cited only")),
    # Kosmoglott 1922 (the volume, joined): Russian too, found by G5 2026-10-17, not by the C1 look. The judge of PDF 48
    # (g5/b01/010) saw Russian MUCH and the names Карлейль, Чешихин В. Е., Кофман А., Юшманов Н.; no reading of ours had
    # any Cyrillic (ÖNB's text layer neither). The longer key wins at the main-language step, so Occidental stays main.
    "ANNO_e0g_19220005": (("occidental", "russian"), "cupel14, G5 2026-10-17 (b01/010, PDF 48: Russian MUCH, Cyrillic "
                          "names); the editor ruled on 2026-10-17 that this must be recognised, given the names; "
                          "Russian added to Kosmoglott 1922"),
    "PorEKontre_1938": (("ido", "french-cited"), _C14("Por e Kontre 1938 n-ro 1, Lublin: Ido, typewritten")),
    "io-cited-progreso-326-2002": (("ido", "french-cited"), _C14("Progreso 326, 2002: Ido; French, Spanish, English titles cited")),
    "BultenoLiberaPenso.": (("esperanto",), _C14("Bulteno de Libera Penso 1908–1913, BitArkivo's images: Esperanto")),
    "EsperoKatolika_1912_kul44787": (("esperanto",), _C14("Espero Katolika January 1912 (n-ro 81), Lublin, the issue ANNO lacks")),
    "EsperoKatolika_1912_kul44792": (("esperanto",), _C14("Espero Katolika June 1912 (n-ro 86), Lublin, the issue ANNO lacks")),
    "LaSpritulo_1909": (("esperanto",), _C14("La Spritulo 1909 n-ro 7, Lublin: Esperanto")),
    "aymonier-ferter.pri.esperanto": (("esperanto", "french-cited", "ido-cited"), _C14("Aymonier, Pri Esperanto (tr. Ferter), the editor's scan: Esperanto; Ido and French words cited")),
    "wilson.third.esperanto.congress": (("english", "esperanto-cited"), _C14("Wilson, the Third Esperanto Congress, the editor's scan: English running text; Esperanto cited")),
    "samuel.interhelpo": (("russian",), _C14("Samuel, «Интергельпо» (Moscow 1935): Russian, Cyrillic; no international language")),
})
_C15_OK = ("decided by the editor, 2026-10-17 (the declarations spelled out per item: languages in order, the main first; the "
           "evidence, the C1 look of 2026-10-17, 37 pages by three readers, cupel-batch-15/c1-look-reader{1,2,3}.txt; the effect, the "
           "list that scores it and the passes licensed)")
_C15 = lambda seen: f"cupel15, C1 look 2026-10-17 ({seen}); " + _C15_OK
DECLARED.update({
    # Volapük (Schleyer's): scored on tools/lexicons/volapuk.txt with the compound analyser (tools/volapuk_analyser.py)
    "ANNO_e2s_": (("volapuk", "german"), _C15("Volapükabled zenodik/lezenodik 1881–1906, ÖNB: Volapük, and German in parallel columns (Fraktur in 1881, Schleyer's reformed spelling from 1883); French, Italian, English, Spanish, Latin, Greek, Cyrillic cited")),
    "jveizapot": (("volapuk", "german"), _C15("Jveizapot (Swiss), ÖNB: Volapük and German in parallel columns")),
    "kosmopolan": (("volapuk", "english"), _C15("Kosmopolan, ÖNB: Volapük and English in parallel columns")),
    "volaspodelamont00unkngoog": (("volapuk", "english"), _C15("Volaspodel (US), archive.org: Volapük; English running text (Sprague's lessons)")),
    "volapükan.melopik": (("volapuk", "english-cited", "german-cited"), _C15("Volapükan Melopik (US), ÖNB: Volapük; English and German titles cited")),
    "nunal.nulik": (("volapuk", "italian"), _C15("Nunal nulik (Milan 1890–91), ÖNB: Volapük and Italian")),
    "Volapukabled_talik_1889_n19": (("volapuk", "italian"), _C15("Volapükabled tälik 1889 n-ro 19, BSB: Volapük and Italian")),
    "volapükabled": (("volapuk", "dutch"), _C15("Volapükabled, in en over de wereldtaal 1884–85, ÖNB: Volapük and Dutch in parallel columns")),
    "levolapuk.": (("volapuk", "french"), _C15("Le Volapük (Paris 1886–89), Gallica: Volapük and French")),
    "einstein-weltsprachliche-zeit-und-streitfragen-1889": (("german", "volapuk-cited", "esperanto-cited"), _C15("Einstein, Weltsprachliche Zeit- und Streitfragen (1889), Google/archive.org: German; Volapük and Esperanto cited")),
})
_C16_OK = ("decided by the editor, 2026-10-18 (the declarations spelled out per title in geniza/ocr/runs/CUPEL16-C5-DECLARATIONS-PROPOSAL-2026-10-18.md: languages in order, the main first; the evidence, the C1 look of 2026-10-18, 73 pages by six readers, cupel-batch-16/c1-look/RETURN-reader1–6.md; the effect, the list that scores it and the passes licensed)")
_C16 = lambda seen: f"cupel16, C1 look 2026-10-18 ({seen}); " + _C16_OK
DECLARED.update({
    # cupel16: temerov's Volapük scans (periodicals 1886–99, pamphlets and books 1884–1931, Sionsharfe 1878–80 in part)
    "bukalised_literata_1889": (("german", "volapuk-cited"), _C16("Bukalised literata volapükik (1889), a bibliography: C1 reader 1: German book list, Volapük titles cited; handwritten additions")),
    "cogabled_": (("volapuk",), _C16("Cogabled (Munich, 1886–90), the comic paper: C1 reader 1: Volapük; Fraktur in headings only")),
    "couturat_leau_histoire_": (("french", "volapuk-cited", "esperanto-cited"), _C16("Couturat and Leau, Histoire de la langue universelle (1903; 1907, four parts): C1 reader 1: French; Volapük cited; small capitals")),
    "drezen_historio_mondolingvo_1931": (("esperanto", "german-cited"), _C16("Drezen, Historio de la mondolingvo (1931): C1 reader 1: Esperanto; German titles cited")),
    "drezen_za_vseobshchim_yazykom_1928": (("russian", "esperanto-cited", "volapuk-cited"), _C16("Drezen, Za vseobshchim yazykom (1928): C1 reader 1: Russian (Cyrillic); Latin-script titles cited")),
    "einstein_examen_critique_1889": (("french", "esperanto-cited", "volapuk-cited"), _C16("Einstein, Examen critique du volapük … L'Internacia du Dr Espéranto (1889): C1 reader 1: French; Esperanto cited")),
    "el_volapuk_": (("spanish", "volapuk"), _C16("El Volapük (Barcelona/Madrid, 1886–91): C1 reader 1: Spanish; Volapük headings; a teaching journal")),
    "feyerabend_weltspracheschwindel_1888": (("german",), _C16("Feyerabend, Der Weltsprache-Schwindel (1888): C1 reader 1: German in Fraktur throughout")),
    "gross_dokums_lecif_deut_1888": (("volapuk",), _C16("Dokums lecif (1888): C1 reader 1: Volapük")),
    "gutensohn_abwehr_1888": (("german", "volapuk-cited"), _C16("Gutensohn, Abwehr (1888): C1 reader 1: German (Antiqua); Volapük cited")),
    "hain_is_vp_progressing_1889": (("english",), _C16("Hain, Is Volapük progressing? (1889): C1 reader 2: English")),
    "kausch_lised_vpanas_1901": (("volapuk",), _C16("Kausch, Lised Volapükanas (1901), a list of Volapükists: C1 reader 2: Volapük list of names; faint print")),
    "Kerkhoffs_Dictionaire_1887.front": (("french", "volapuk-cited"), _C16("Kerkhoffs's dictionary (1887), front matter: C1 reader 1: French; Volapük cited")),
    "kniele_einstein_linguo_internacia_1890": (("german", "esperanto-cited", "volapuk-cited"), _C16("Kniele on Einstein's «La linguo internacia» (1890): C1 reader 2: German; Esperanto cited")),
    "kosmopolan_": (("volapuk", "english"), _C16("Kosmopolan (1891–98, issues and the 1898 contents): C1 reader 2: English and Volapük in parallel columns (as cupel15's ÖNB kosmopolan)")),
    # English, French, Italian added by the PRESENCE ONLY review (2026-11-16 22:4x, the look of PDF 25 and 28, geniza/sources/ocr-work/
    # po-review-2026-11-16/look-rest/: a five-column word list, German in Fraktur, English, French, Italian and Lott's own words in
    # Antiqua; measured: the gate's G4 60.8 → 74.0 with the three credited, 19 of 31 scored pages; the editor 22:4x)
    "lott_ist_volapuk_die_beste_1888": (("german", "english", "french", "italian"), _C16("Lott, Ist Volapük die beste … (1888): C1 reader 2: German, part in Fraktur; a five-language word table") + "; English, French, Italian: the PRESENCE ONLY review, look 2026-11-16 (PDF 25, 28), the editor 2026-11-16 22:4x"),
    "low_reflexionen_berlin_1888": (("german", "volapuk-cited"), _C16("Löw, Reflexionen (Berlin 1888): C1 reader 2: German (Antiqua)")),
    "mittheilungen_": (("german",), _C16("Mittheilungen of the Vienna and other Weltsprache societies (1887–88): C1 reader 2: German")),
    "mln_v2_1887_schele_de_vere": (("english",), _C16("Schele de Vere in Modern Language Notes (1887): C1 reader 2: English")),
    "mulapenad_nebolitik_": (("volapuk",), _C16("Mulapenad nebolitik (1886–90): C1 reader 2: Volapük; German and Latin cited")),
    "muller_phantom_1888": (("german",), _C16("Müller, Das Phantom … (1888): C1 reader 3: German in Fraktur throughout")),
    "nar_v146_1888_bell": (("english",), _C16("Bell in the North American Review (1888): C1 reader 3: English")),
    "nature_v38_1888_scientific_value": (("english",), _C16("Nature 38 (1888), on Volapük's scientific value: C1 reader 3: English")),
    "nogan_vpik_": (("volapuk", "dutch"), _C16("Nogan volapükik plo Beljän e Nedän (1887–92): C1 reader 3: Volapük; Dutch, German and French running text in advertisements")),
    "nov_": (("russian", "volapuk-cited"), _C16("Russian press items on Volapük (Novosti and others): C1 reader 3: Russian, pre-reform spelling (Cyrillic)")),
    "nunal_nulik_": (("volapuk", "italian"), _C16("Nunal nulik (Milan 1890–92), temerov's copies: C1 reader 3: Italian with Volapük (as cupel15's ÖNB nunal.nulik)")),
    "nunel_valemik_": (("english", "volapuk"), _C16("Nunel valemik (1888–89): C1 reader 3: English with Volapük running text")),
    "nuns_blefik_": (("volapuk", "dutch"), _C16("Nuns blefik (1893–95): C1 reader 3: Volapük; Dutch notices")),
    "nurnberger_presse_": (("german",), _C16("Nürnberger Presse, 1884 (the first Volapük meeting): C1 reader 3: German (Antiqua)")),
    "pietzker_zur_kritik_1889": (("german",), _C16("Pietzker, Zur Kritik des Volapük (1889): C1 reader 4: German (Antiqua)")),
    "romer_vp_und_professoren_1888_bsb": (("german",), _C16("Romer, Volapük und die Professoren (1888): C1 reader 4: German in Fraktur throughout")),
    "rund_um_die_welt_haupenthal_nachwort": (("german",), _C16("Haupenthal's afterword to the Rund um die Welt reprint (modern): C1 reader 4: German")),
    "rund_um_die_welt_y": (("german", "volapuk"), _C16("Rund um die Welt (1888–92): C1 reader 4: German with Volapük running text")),
    "scheyrer_concurrenten_1888_onb": (("german",), _C16("Scheyrer, Die Concurrenten des Volapük (1888): C1 reader 4: German (Antiqua)")),
    "schuchardt_auf_anlass_1888": (("german",), _C16("Schuchardt, Auf Anlass des Volapüks (1888): C1 reader 4: German, italic")),
    "science_v11_1888_bell": (("english",), _C16("Bell in Science 11 (1888): C1 reader 4: English")),
    "siegismund_verzeichniss_1888": (("german", "volapuk-cited"), _C16("Siegismund's catalogue of Volapük books (1888): C1 reader 4: German")),
    "sionsharfe_": (("german", "volapuk"), _C16("Sionsharfe 1878–80, the Volapük and world-alphabet pages: the 1879–80 German reading; the editor's two rulings")),
    "spodel_vpik_hamburg": (("volapuk", "german"), _C16("Spodel volapükik (Hamburg): C1 reader 4: Volapük and German as running text")),
    "steiner_drei_weltsprach-systeme_1889": (("german", "esperanto-cited"), _C16("Steiner, Die drei Weltsprach-Systeme (1889): C1 reader 4: German in Fraktur; Esperanto cited")),
    # French added by the PRESENCE ONLY review (2026-11-16 22:4x, the look of PDF 9 and 10, geniza/sources/ocr-work/po-review-2026-11-16/
    # look-rest/: French running text, a «Protestation» against Rosenberger's project; measured: the gate's G4 72.9 → 79.7 with French
    # credited, 5 of 10 scored pages; the editor 22:4x)
    "tapuk_1896": (("german", "french"), _C16("Tapuk (1896): C1 reader 4: German") + "; French: the PRESENCE ONLY review, look 2026-11-16 (PDF 9, 10), the editor 2026-11-16 22:4x"),
    "timapenad_dan_novegan_1889": (("danish", "volapuk"), _C16("Timapenad volapükik plo Dän e Norgän (1889): C1 reader 5: Danish; Volapük cited on that page (a Volapük journal)")),
    "volapuk_journal_london_1888": (("english", "volapuk"), _C16("The Volapük Journal (London 1888): C1 reader 5: English; Volapük cited")),
    "volapukisten_": (("swedish", "volapuk"), _C16("Volapükisten (Stockholm 1888–89): C1 reader 5: Swedish and Volapük running text")),
    "volaspodel_": (("volapuk", "english"), _C16("Volaspodel (1888–94), temerov's copies: C1 reader 5: English with Volapük running text (as cupel15's archive.org copy)")),
    "volkswohl_weltsprachliches_": (("german",), _C16("Das Volkswohl, its Weltsprache section (1898–99): C1 reader 5: German in Fraktur throughout")),
    "vom_guten_das_beste_1897-99": (("german", "volapuk-cited"), _C16("Vom Guten das Beste (1897–99): C1 reader 5: German")),
    "vp_monthly_boston_": (("english", "volapuk"), _C16("The Volapük Monthly (Boston): C1 reader 5: English and Volapük running text")),
    "vpabled_nedanik_haastert_1884-85": (("volapuk", "dutch"), _C16("The Dutch Volapükabled 1884–85, temerov's copy: C1 reader 5: Dutch and Volapük in parallel (as cupel15's volapükabled)")),
    "vpabled_talik_1888": (("volapuk", "italian"), _C16("Volapükabled tälik 1888: C1 reader 5: Italian and Volapük running text")),
    "vpaflen_jveizik_": (("volapuk", "german", "french"), _C16("Volapükaflen jveizik (= Jveizapot), temerov's copies: C1 reader 5: German, French and Volapük running text (as cupel15's jveizapot: Volapük, German)")),
    "vpagased_lostanik_1891": (("volapuk",), _C16("Volapükagased lostänik (1891): C1 reader 5: Volapük")),
    "vpaklubs_": (("volapuk",), _C16("Volapükaklubs (1888–89): C1 reader 5: Volapük")),
    "vpan_nolik_": (("volapuk", "german"), _C16("Volapükan nolik (1888–90): C1 reader 5: Volapük; German advertisements")),
    "wesen_zweck_ziel_vortrag": (("german",), _C16("Wesen, Zweck und Ziel (a lecture): C1 reader 6: German")),
    "zamponi_einfuhrung_1904": (("german",), _C16("Zamponi, Zur Frage der Einführung … (1904): C1 reader 6: German")),
    # cupel16b, confirmed by the editor 2026-10-19 11:0x (by analogy with the confirmed rows: the 1907 Couturat–Leau; Drezen's Esperanto works)
    "histoiredelalang00coutuoft": (("french", "volapuk-cited", "esperanto-cited"), "cupel16b, Couturat and Leau, Histoire de la langue universelle, 1st ed. 1903, archive.org (Toronto): French; Volapük and Esperanto cited, as the 2nd ed. 1907 (cupel16, C1 reader 1); decided by the editor, 2026-10-19"),
    "drezen-zamenhof-1929": (("esperanto",), "cupel16b, Drezen, Zamenhof (1929), archive.org's mirror of Lublin's copy: Esperanto (the title page; SAT's bioideologia studo); decided by the editor, 2026-10-19"),
})
_C17_OK = ("decided by the editor, 2026-10-21 (the declarations spelled out per run in geniza/ocr/runs/CUPEL17-C5-DECLARATIONS-PROPOSAL-2026-10-21.md: languages in order, the main first; the evidence, the C1 look of 2026-10-20, nine pages, cupel-batch-17/c1-look/, and the function words of each run's new reading; the effect, the list that scores it and the passes licensed)")
_C17 = lambda seen: f"cupel17, C1 look 2026-10-20 ({seen}); " + _C17_OK
DECLARED.update({
    # cupel17: the first third of the ÖNB slice (ANNO), eight runs
    "ANNO_e7a_": (("esperanto", "spanish"), _C17("Antaŭen Esperantistoj (Lima, 1903–14): Esperanto; Spanish running text throughout")),
    "ANNO_e1w_": (("esperanto",), _C17("Scienca Gazeto (1912–14): Esperanto, two columns")),
    "ANNO_e0d_": (("german", "esperanto"), _C17("Rund um die Welt (the Esperanto paper, 1909–14): German beside Esperanto in parallel columns, Antiqua")),
    "ANNO_e0h_": (("esperanto", "french"), _C17("La Deksepa (Paris, 1910–14): Esperanto; French mastheads and notices")),
    "ANNO_e5e_": (("esperanto", "portuguese"), _C17("Portugala Revuo (1909–14): Esperanto and Portuguese")),
    "ANNO_e1v_": (("esperanto", "bulgarian"), _C17("Rondiranto (1902–04): Esperanto beside Bulgarian in pre-reform Cyrillic; the Bulgarian-only route of 2026-10-17 (orus, scored against the Bulgarian list through the old spelling)")),
    # Lingua Internationale RE-DECLARED 2026-10-23 (the editor: it looked half French and half
    # Latino sine flexione, to be found out; approved): scored against the word lists, 71 of 84 pages in four
    # 1911 issues read best as Latino sine flexione, 12 as French; the cupel17 C1 look (1911 PDF 10) had seen a French page.
    "ANNO_e6g_": (("latino-sine-flexione", "french"), _C17("Lingua Internationale (1911–12): mostly Latino sine flexione (Peano's Interlingua), with French articles; Latin quoted; re-declared 2026-10-23 from the word-list scores (71 of 84 pages Latino sine flexione)")),
    "ONB_e1n_": (("esperanto", "german"), _C17("Vespera Horo / Abendstunde (1910): Esperanto and German in parallel columns")),
})
_C18A_OK = ("editor 2026-10-23 16:2x (the declarations spelled out per title in geniza/ocr/runs/CUPEL18A-C5-DECLARATIONS-PROPOSAL-2026-10-23.md: languages in order, the main first; the evidence, the C1 look of 2026-10-23, ten pages, cupel-batch-18a/c1-look/, and the page check ocr/runs/OCR-PAGE-LANGUAGES-2026-10-23-cupel18a.md; the effect, the list that scores it and the passes licensed)")
_C18A = lambda seen: f"cupel18a, C1 look 2026-10-23 ({seen}); " + _C18A_OK
DECLARED.update({
    # cupel18a: Svisa Espero, Franca Esperantisto, Bulgara Esperantisto (ÖNB/ANNO) and three Ido-era books (archive.org)
    "ANNO_e5a_": (("esperanto", "german", "french"), _C18A("Svisa Espero (1903–16): Esperanto, with German and French running text in the group reports; pages won 1,394 / 134 / 42 of 1,573")),
    "ANNO_e3s_": (("esperanto", "french"), _C18A("Franca Esperantisto (1908–12): two columns, French notices beside Esperanto; pages won 692 / 331 of 1,023")),
    "ANNO_e4h_": (("esperanto", "bulgarian"), _C18A("Bulgara Esperantisto (1907): Esperanto beside Bulgarian in pre-reform Cyrillic; the Bulgarian-only route (orus), as for Rondiranto")),
    "couturat_pour_la_langue_internationale_1906": (("french",), _C18A("Couturat, Pour la langue internationale, 4th ed. 1906: French throughout, 30 of 30 pages")),
    "talmey_filologiala_temi_1923": (("ido", "english-cited"), _C18A("Talmey, Filologiala temi (1923): Ido, 40 of 45 pages; English only in the trilingual grammatical key, PDF pp. 4–5")),
    "schrey_federn_koresteno.part": (("ido",), _C18A("Schrey and Federn, Koresteno (1932), the title and pp. 13, 15, 16: Ido")),
})
_C18B_OK = ("editor 2026-10-26 11:3x (the declarations spelled out per volume in geniza/ocr/runs/CUPEL18B-C5-DECLARATIONS-PROPOSAL-2026-10-26.md: "
            "the languages in order, the main first; the evidence, the C1 look of 2026-10-26 and the page languages; the effect)")
_C18B = lambda seen: f"cupel18b, C1 look 2026-10-26 ({seen}); " + _C18B_OK
DECLARED.update({
    # cupel18b: Tutmonda Jarlibro Esperantista 1904–1910 (ÖNB/ANNO), directories of societies and Esperantists
    "ANNO_e4d_19040005": (("esperanto", "french"), _C18B("Tutmonda Jarlibro 1904: Esperanto entries, French in their descriptions; pages won 217 / 16 of 242")),
    "ANNO_e4d_19050005": (("esperanto", "french"), _C18B("Tutmonda Jarlibro 1905: pages won Esperanto 375, French 22 of 414")),
    "ANNO_e4d_19060005": (("esperanto", "french"), _C18B("Tutmonda Jarlibro 1906: pages won Esperanto 482, French 34, Spanish 15 of 543")),
    "ANNO_e4d_19070005": (("esperanto", "french"), _C18B("Tutmonda Jarlibro 1907: pages won Esperanto 386, French 41 of 454")),
    "ANNO_e4d_19080005": (("esperanto",), _C18B("Tutmonda Jarlibro 1908: pages won Esperanto 207 of 215, French 2")),
    "ANNO_e4d_19090005": (("esperanto",), _C18B("Tutmonda Jarlibro 1909: pages won Esperanto 237 of 248, French 4")),
    "ANNO_e4d_19100005": (("esperanto",), _C18B("Tutmonda Jarlibro 1910: pages won Esperanto 222 of 237, French 6")),
})
_C18C_OK = ("editor 2026-10-26 22:2x (the declarations spelled out per title in geniza/ocr/runs/CUPEL18C-C5-DECLARATIONS-PROPOSAL-2026-10-26.md: "
            "the languages in order, the main first; the evidence, the C1 look of 2026-10-26 and the page languages; the effect)")
_C18C = lambda seen: f"cupel18c, C1 look 2026-10-26 ({seen}); " + _C18C_OK
DECLARED.update({
    # cupel18c: the rest of the cupel18 slice (ÖNB/ANNO) and de Beaufront's Louis Couturat (1914)
    "ANNO_e7p_": (("esperanto",), _C18C("Danubo 1910–12: pages won Esperanto 642 of 642; Romanian, Bulgarian only in names")),
    "InternaciaSciencaRevuo_1904": (("esperanto",), _C18C("Internacia Scienca Revuo 1904: pages won Esperanto 431 of 440; French, German, English cited")),
    "ONB_e3k_": (("italian", "esperanto"), _C18C("Itala Esperanto-Revuo 1913–14: pages won Italian 210, Esperanto 138 of 354; Italian the main in 34 of 37 issues, three tied")),
    "ANNO_e7s_": (("italian", "esperanto"), _C18C("Itala Esperantisto 1911–14: pages won Italian 244, Esperanto 99 of 344; Italian the main in every issue")),
    "ANNO_e1k_": (("esperanto", "german"), _C18C("Informaj Raportoj 1908–10: pages won Esperanto 201, German 27 of 228")),
    "ANNO_e7i_": (("esperanto",), _C18C("the TEKA Jarlibro 1909–10: pages won Esperanto 178 of 178")),
    "117C5F54_pdf_1-76": (("esperanto",), _C18C("the Oficiala Bulteno de T.E.K.A. 1911–12: pages won Esperanto 73 of 73; French cited")),
    "ANNO_e7r_": (("esperanto", "italian"), _C18C("Roma Esperantisto 1908: parallel columns; pages won Esperanto 118, Italian 47 of 165")),
    "ANNO_e6w_": (("esperanto", "spanish"), _C18C("Stelo Kataluna 1908: parallel columns; pages won Esperanto 89, Spanish 11 of 100; Catalan cited")),
    "beaufront.couturat.1914": (("ido", "french"), _C18C("de Beaufront, Louis Couturat (Paris 1914): Ido and French on facing pages; pages won Ido 6, French 5 of 11")),
    # outside the batch, put with it: the Coulommiers memorial volume (signed 2026-10-02), «esperanto, french» from the gate before
    "Louis Couturat_1868-1914": (("french", "ido"), "the text French with Ido passages (no «estas», «kaj» in 28,220 words; «esas», «qua»); page languages 2026-10-26 22:2x: French 64, Ido 3 of 67; " + _C18C_OK),
})
_C19A_OK = ("confirmed by the editor 2026-10-27 19:5x (the declarations spelled out per title in "
            "geniza/ocr/runs/CUPEL19A-C5-DECLARATIONS-2026-10-27.md: the languages in order, the main first; the evidence, "
            "the C1 look of 2026-10-27 and the page languages; the effect)")
_C19A = lambda seen: f"cupel19a, C1 look 2026-10-27 ({seen}); " + _C19A_OK
DECLARED.update({
    # cupel19a: Internacia Bulteno 1914–18, German-Aŭstria Esperantisto 1910–14, Dia Regno 1908–12 (ÖNB/ANNO)
    "ANNO_e0l_": (("esperanto",), _C19A("Internacia Bulteno 1914–18: pages won Esperanto 1,411 of 1,425; German 6")),
    "ANNO_e0y_1910": (("german", "esperanto"), _C19A("German-Aŭstria Esperantisto 1910, the German supplement of Informaj Raportoj: pages won German 30, Esperanto 14 of 44 in files 51–60")),
    "ANNO_e0y_19100061": (("esperanto", "german"), _C19A("German-Aŭstria Esperantisto 1910 file 61: pages won Esperanto 3, German 1")),
    "ANNO_e0y_19100062": (("esperanto", "german"), _C19A("German-Aŭstria Esperantisto 1910 file 62: pages won Esperanto 7, German 1")),
    "GermanAustriaEsperantisto_": (("esperanto", "german"), _C19A("German-Aŭstria Esperantisto 1911–14, ÖNB whole works: pages won Esperanto 256, German 149 of 405")),
    "ANNO_e1q_": (("esperanto",), _C19A("Dia Regno 1908–12: pages won Esperanto 404 of 422; German 12, 11 of them in file 1909/57")),
    "ANNO_e1q_19090057": (("german", "esperanto"), _C19A("Dia Regno 1909 file 57: pages won German 11, Esperanto 5 of 16")),
})
_C19B = lambda seen: (f"cupel19b, C1 look 2026-10-28 ({seen}); confirmed by the editor 2026-10-29 00:3x (the declarations "
                      "spelled out per title: the languages in order, the main first; the evidence, the C1 look and the page "
                      "languages, ocr/runs/OCR-PAGE-LANGUAGES-2026-10-29-cupel19b.md; the effect)")
DECLARED.update({
    # cupel19b: The Esperanto Monthly 1913–1919, Universo 1909–1912 (ÖNB/ANNO)
    "ANNO_e0x_": (("esperanto", "english"), _C19B("The Esperanto Monthly, London, British Edition: English and Esperanto, in facing columns by 1917; pages won Esperanto most, English about a third, first on 13 of 85 files")),
    "ANNO_e4g_": (("esperanto",), _C19B("Universo, Internacia Revuo por la Belo: Esperanto; pages won Esperanto all but two French")),
})
DECLARED.update({
    # before cupel19b's C0 (2026-10-28): the Unua Oficiala Aldono's word list, read by vision (vr9, PDF 4–5), gives each
    # root in French, English, German, Russian and Polish; the Russian is quoted translations, not running text
    "oficiala_aldono_1a": (("esperanto", "russian-cited"),
                           "Unua Oficiala Aldono, vision reading 2026-10-28 (vr9, PDF 4–5: the roots translated into five "
                           "languages); the editor 2026-10-28 21:5x: Russian cited only, the main language Esperanto"),
})
_C19C = lambda seen: (f"cupel19c, C1 look 2026-10-29 ({seen}); the page languages "
                      "ocr/runs/OCR-PAGE-LANGUAGES-2026-10-29-cupel19c-b.md; the editor 2026-10-29 20:3x (the rulings, "
                      "OCR-BOARD 20:4x)")
DECLARED.update({
    # cupel19c: Progres, the Danish, Hungarian and Croatian organs, La Stelo de l' Feliĉo 1912, the Tutmonda Jarlibro's
    # title and index leaves (one key each: the volumes, already in, share ANNO_e4d_), five directories
    "progres": (("occidental",), _C19C("Progres, St Petersburg 1906–08, Idiom Neutral; the editor: Occidental is the default Latin-based auxlang, as Novial before it")),
    "ANNO_e5g_": (("esperanto", "danish"), _C19C("Dana Esperantisto 1908–12: pages won Esperanto 555, Danish 100")),
    "ANNO_e5k_": (("esperanto", "danish"), _C19C("Danlando 1912–13: pages won Esperanto 117, Danish 13")),
    "ANNO_e5i_": (("esperanto", "danish"), _C19C("Esperanto-Bladet 1907: pages won Esperanto 42, Danish 26")),
    "ANNO_e5j_": (("danish", "esperanto"), _C19C("Esperanto: Raporto de Centra Dana Esperantista Ligo 1913–19: pages won Danish 156, Esperanto 120; the editor: Danish the main language")),
    "ANNO_e3b_": (("esperanto", "hungarian"), _C19C("Hungara Esperantisto 1909–10: pages won Esperanto 70–95%, the rest Czech or Polish, there being no Hungarian list then")),
    "ONB_e6e_": (("esperanto", "croatian"), _C19C("Kroata Esperantisto 1909–11: pages won Esperanto 70–95%, the rest Czech or Polish, there being no Croatian list then")),
    "ANNO_e1x_": (("esperanto",), _C19C("La Stelo de l' Feliĉo 1912: Esperanto")),
    "13162CBF_iiif": (("esperanto", "italian-cited", "latin-cited"), _C19C("Tutmonda adresaro de katolikaj esperantistoj 1913: Esperanto; Italian won 15 pages on names, streets and hotels only (PDF 99, 106 read 2026-10-29 21:1x); Latin cited, the editor")),
    "131D09F0_iiif": (("esperanto",), _C19C("Tutmonda amikaro de publikoficistoj 1913: Esperanto")),
    "100468F5_iiif": (("esperanto",), _C19C("Cenero esperantista 1906: Esperanto")),
    "10035102_iiif": (("esperanto",), _C19C("the Dresden 1908 congress list: Esperanto")),
})
DECLARED.update({k: (("esperanto",), _C19C("the Tutmonda Jarlibro Esperantista's title and index leaves: Esperanto"))
                 for k in (f"ANNO_e4d_{y}000{n}" for y in range(1904, 1911) for n in (1, 2))
                 if k not in ("ANNO_e4d_19080002",)})
DECLARED.update({k: (("ido",), _C19C("Nuva adresaro dokumentizita 1909–10: Ido"))
                 for k in ("13037E5E_iiif_1-14", "13038337_iiif_1-14", "130387FE_iiif_1-14", "130388DF_iiif_1-14",
                           "1316679C_iiif_1-14")})
# cupel20a: Germana Esperantisto 1905–1910 (ÖNB, ANNO e1a), keyed by year so that cupel20b's 1911–1918 are declared from
# their own look: the volumes, the issues' wrappers, title leaves, indexes and Liberaj Horoj (1907–1909), Esperanto and
# German in parallel columns
DECLARED.update({f"ANNO_e1a_{y}": (("esperanto", "german"),
                 "cupel20a, C1 look 2026-10-31 (German and Esperanto in parallel columns, Antiqua); the page languages "
                 "ocr/runs/OCR-PAGE-LANGUAGES-2026-10-31-cupel20a.md: the volumes Esperanto 77–168 pages to German "
                 "39–104, Liberaj Horoj 1907 German 29 to Esperanto 19 on near-even pages; the editor 2026-10-31 16:5x: "
                 "Miles's default taken, Esperanto first throughout, to be tuned later if need be")
                 for y in range(1905, 1911)})
# cupel20b: Germana Esperantisto 1911–1918 (ÖNB, ANNO e1a), the A (Propaganda) and B (Literature) editions from 1912
DECLARED.update({f"ANNO_e1a_{y}": (("esperanto", "german"),
                 "cupel20b, C1 look 2026-11-02 (Esperanto with German running text in both editions: the 1911 review in "
                 "German, German verse in B; Antiqua); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-02-cupel20b.md: "
                 "Esperanto wins every volume but A 1915–1917 (German 79/62, 74/68, 89/47); the editor 2026-11-02 11:2x: "
                 "Esperanto first throughout, A 1915–1917 included, to be revisited")
                 for y in range(1911, 1919)})
# cupel21: The Esperantist (London, Nov. 1903 – Dec. 1905; ÖNB, ANNO e2a) and Pola Esperantisto 1906–1914 (ÖNB, ANNO
# e1c: the volumes' text …0004, the issues' wrappers …0001, the contents …0002, the inserts …0008); the six files where
# Polish wins most pages keyed by their own name (the longest key wins)
DECLARED.update({"ANNO_e2a_": (("esperanto", "english"),
                 "cupel21, C1 look 2026-11-03 (English running text, partly set beside the Esperanto; Antiqua); the page "
                 "languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-03-cupel21-b.md: English wins 46 of 495 pages, 0–5 an "
                 "issue; the editor 2026-11-03 17:4x: confirmed as proposed"),
                 "ANNO_e1c_": (("esperanto", "polish"),
                 "cupel21, C1 look 2026-11-03 (Polish articles, verse and advertisements as running text; Antiqua); the "
                 "page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-03-cupel21-b.md: Polish wins 1–94 pages of each "
                 "volume's text (1908 94 of 200); the editor 2026-11-03 17:4x: confirmed as proposed")})
DECLARED.update({k: (("polish", "esperanto"),
                 f"cupel21, C1 look 2026-11-03 (Polish advertisements, notices and, in 1911's inserts, a grammar of "
                 f"Esperanto in Polish); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-03-cupel21-b.md: Polish "
                 f"wins {n}; the editor 2026-11-03 17:4x: Polish first on the six files where it wins most pages, as proposed")
                 for k, n in (("ANNO_e1c_19090001", "25 of 37"), ("ANNO_e1c_19100001", "18 of 29"),
                              ("ANNO_e1c_19110001", "24 of 40"), ("ANNO_e1c_19080008", "26 of 42"),
                              ("ANNO_e1c_19090008", "13 of 16"), ("ANNO_e1c_19110008", "32 of 34"))})
# cupel22: UEA's Oficiala Jarlibro 1908–1916 and the congresses' Oficiala Dokumentaro 1910–1914 (ÖNB, ANNO e4c)
DECLARED.update({"ANNO_e4c_": (("esperanto",),
                 "cupel22, C1 look 2026-11-04 (Esperanto throughout, the delegates' lists with place and street names in "
                 "their own languages; Antiqua); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-04-cupel22.md: "
                 "Esperanto wins every item, any other language 1–4 pages, under 5%; the editor 2026-11-04 14:5x: "
                 "Esperanto confirmed as the language")})
DECLARED.update({
    'ANNO_e7d_': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto throughout); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins all but 2 of 177 pages; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ANNO_e5c_': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto throughout); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ANNO_e3j_': (('esperanto', 'ukrainian-cited'),
        'cupel23, C1 look 2026-11-06 (Esperanto, an apostrophe for each supersign, Cyrillic in headings; declared by hand, C5.1a reading the raw apostrophes); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 152 of 160; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1918_n219_nov': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1921_n245_jan': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1929_n342_feb': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1936_n425_jan': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1937_n442_maj25': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1938_n462_apr30': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1940_n486_aug-dec': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1942_n491_jan-mar': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1946_n0497': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1960_n0653': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1970_n0775': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Esperanto-UEA_1980_n0892': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'HispanaEsperantisto_1919_n025_jan': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ANNO_e1a_19300004': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ANNO_e6q_19400059': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ONB_e2j_19300131': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'esperanto-triumfonta-1923-no-156': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'EsperantoKajLaBlinduloj': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto wins nearly every page; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ONB_kra_18970224': (('polish',),
        'cupel23, C1 look 2026-11-06 (Polish daily, the Zamenhof-era item); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Polish wins all 8; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'przeglad-tygodniowy-1897-no09': (('polish',),
        'cupel23, C1 look 2026-11-06 (Polish weekly); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Polish wins all 12; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'couturat-leau-1908-nouvelles-langues-internationales': (('french', 'esperanto'),
        'cupel23, C1 look 2026-11-06 (French, specimens of the languages); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: French 107, Esperanto 9 of 118; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Espero.de.Katalunjo': (('catalan', 'esperanto'),
        'cupel23, C1 look 2026-11-06 (Catalan running text with Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Catalan 15, Esperanto 8 of 24; the editor 2026-11-06 16:4x: Catalan first, approved'),
    'Kataluna.nacio.1909.apr': (('esperanto', 'catalan'),
        'cupel23, C1 look 2026-11-06 (Catalan and Esperanto, three columns); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 5, Catalan 4 of 9; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'klubaj.raportoj.vieno': (('esperanto', 'german'),
        'cupel23, C1 look 2026-11-06 (Esperanto in roman, German in very small Fraktur); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 463, German 111 of 574; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'Filipina_Esperantisto': (('esperanto', 'english', 'spanish', 'tagalog'),
        "cupel23, C1 look 2026-11-06 (Esperanto, Spanish, English, Tagalog pages; Tagalog word list built 2026-11-06 from tl-wordlist, modern spelling); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 345, English 104, Tagalog 25, Spanish 23 of 513 (…-cupel23-filipina.md); the editor 2026-11-06 16:4x"),
    'dulichenko-1990-mezhdunarodnye-vspomogatelnye-yazyki': (('russian', 'esperanto-cited'),
        'cupel23, C1 look 2026-11-06 (Russian, Cyrillic, specimens of many languages); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: not measurable: the Latin-model reading of a Cyrillic book; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'stojan-bibliografio-1929': (('esperanto', 'german', 'french'),
        'cupel23, C1 look 2026-11-06 (Esperanto notes, titles in many languages, French front matter); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 459, German 40, French 25 of 563; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'ruslanda.adresaro': (('esperanto',),
        'cupel23, C1 look 2026-11-06 (Esperanto; place and personal names); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 100 of 112; Polish 7 are Slavic names; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
    'internacia.revuo.medicina': (('esperanto', 'french', 'german'),
        'cupel23, C1 look 2026-11-06 (parallel texts); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-06-cupel23.md: Esperanto 115, German 19, French 15 of 149; the editor 2026-11-06 16:4x: the list C5-PROPOSAL.md, approved with the proviso'),
})
# cupel24b, 2026-11-20 (the editor 23:3x; the proposal on ocr/OCR-BOARD.md, 2026-11-20 23:2x-23:3x): Japana Esperantisto,
# the 45 ANNO issues 1906-1916, one prefix key (no other item carries it); «japanese» licenses the Japanese route (run sheet C6.5)
DECLARED.update({
    'ANNO_e7q_': (('esperanto', 'japanese'),
        'cupel24b, C1 look 2026-11-20 (Japana Esperantisto 1906–16: Japanese running text in a parallel column beside the Esperanto on the 1906–1908 pages seen, Japanese headings and colophons later; sources/cupel-batch-24b/c1-look/); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-20-cupel24b.md: Esperanto 881 of 883 scored (French 1, Portuguese 1, not declared; Japanese not scored by the Latin lists); the editor 2026-11-20 23:3x: the proposal on the board, approved'),
})
# cupel24a, 2026-11-14 (the editor 12:0x; sources/cupel-batch-24a/C5-PROPOSAL.md): prefix keys, then the full-stem keys,
# which are also in DECLARED_EXACT (Bitoteko item-NNNN, numbered Spanish-library stems, ANNO_e1a_ and Esperanto-UEA_ shared prefixes)
DECLARED.update({
    'ANNO_e6y_': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (La Suno Hispana 1906–14: Spanish running text); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 898, Spanish 108 of 1,008; Catalan added wins no page; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'AlgxeriaStelo': (('esperanto', 'french'),
        'cupel24a, C1 look 2026-11-14 (La Alĝeria Stelo 1905–06: Esperanto and French); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 149, French 31 of 181; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'AlgxeriaInformilo': (('french', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (the Alĝeria Informilo 1908: French); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: French 11, Esperanto 5 of 16; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'ParisEsperanto_': (('french', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Paris-Espéranto 1908–10: French, small capitals in names); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: French 457, Esperanto 147 of 605, French ahead in every issue; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'SartaStelo': (('french', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Sarta Stelo: French); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: French 150, Esperanto 34 of 184; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'LaLangueInternationaleEsperanto': (('french', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (La Langue internationale 1911–14: French); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: French 151, Esperanto 134 of 285; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'LaTribune1912': (('french', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (La Tribune 1912: French); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: French 29, Esperanto 18 of 47; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Juneco_1909': (('esperanto', 'french'),
        'cupel24a, C1 look 2026-11-14 (Juneco 1909); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 238, French 70 of 323; German 12, under 5%, not declared; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'TutmondaJarlibro': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (the Tutmonda Jarlibro 1912, 1913); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all 567; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Norvega-Esperantisto-1969': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Norvega Esperantisto 1969); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 71 of 72; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'InternaciaBulteno_': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Internacia Bulteno 1918); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 54 of 55; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'volapukan belganik': (('volapuk', 'dutch'),
        'cupel24a, C1 look 2026-11-14 (Volapükan belgänik 1894–96: Volapük with Dutch; each year in two copies, _bild and _ocr, both read); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-b.md: Volapük 491, Dutch 31 of 528; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '5284_Tutmonda_Espero_1909_2_February': (('esperanto', 'catalan'),
        'cupel24a, C1 look 2026-11-14 (Tutmonda Espero 1909: Catalan running text (April p. 11 looked at)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 59, Catalan 17 of 77; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '5285_Tutmonda_Espero_1909_3_March': (('esperanto', 'catalan'),
        'cupel24a, C1 look 2026-11-14 (Tutmonda Espero 1909: Catalan running text (April p. 11 looked at)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 59, Catalan 17 of 77; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '5286_Tutmonda_Espero_1909_4_April': (('esperanto', 'catalan'),
        'cupel24a, C1 look 2026-11-14 (Tutmonda Espero 1909: Catalan running text (April p. 11 looked at)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 59, Catalan 17 of 77; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '5288_Tutmonda_Espero_1909_5_May': (('esperanto', 'catalan'),
        'cupel24a, C1 look 2026-11-14 (Tutmonda Espero 1909: Catalan running text (April p. 11 looked at)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 59, Catalan 17 of 77; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2858_Gazeto_Andaluzia_1910_n01': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2859_GazetoAndaluzia_1910_n.02': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2860_Gazeto_Andaluzia_1910_n03': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2861_Gazeto_Andaluzia_1910_n04': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2862_Gazeto_Andaluzia_1910_n05': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2863_Gazeto_Andaluzia_1910_n06': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2864_Gazeto_Andaluzia_1910_n07': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2865_Gazeto_Andaluzia_1910_n08': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2866_Gazeto_Andaluzia_1910_n09': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '2867_Gazeto_Andaluzia_1910_n10': (('esperanto', 'spanish'),
        'cupel24a, C1 look 2026-11-14 (Gazeto Andaluzia 1910); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 129, Spanish 8 of 138; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7703_HispanaEsperantisto_1917_n.1': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7704_HispanaEsperantisto_1917_n.2': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7705_HispanaEsperantisto_1917_n.3': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7706_HispanaEsperantisto_1917_n.4': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7707_HispanaEsperantisto_1917_n.5': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7708_HispanaEsperantisto_1917_n.6': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7709_HispanaEsperantisto_1917_n.7': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7710_HispanaEsperantisto_1917_n.8': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7711_HispanaEsperantisto_1917_n.9': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7712_HispanaEsperantisto_1917_n.10': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7713_HispanaEsperantisto_1917_n.11': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7714_HispanaEsperantisto_1917_n.12': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7715_HispanaEsperantisto_1918_n.13': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7716_HispanaEsperantisto_1918_n.14': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7717_HispanaEsperantisto_1918_n.15': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7718_HispanaEsperantisto_1918_n.16': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7719_HispanaEsperantisto_1918_n.17': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7720_HispanaEsperantisto_1918_n.18': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7721_HispanaEsperantisto_1918_n.19': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7722_HispanaEsperantisto_1918_n.20': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7723_HispanaEsperantisto_1918_n.21': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7724_HispanaEsperantisto_1918_n.22-23': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7725_HispanaEsperantisto_1918_n.24': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Hispana Esperantisto 1917–18); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 357 of 359; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6144_BarcelonaStelo01': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6145_BarcelonaStelo02': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6146_BarcelonaStelo03': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6147_BarcelonaStelo04': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6148_BarcelonaStelo05': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6149_BarcelonaStelo06': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6150_BarcelonaStelo07': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6151_BarcelonaStelo08': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6152_BarcelonaStelo09': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6153_BarcelonaStelo10': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6154_BarcelonaStelo11': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6155_BarcelonaStelo12': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6156_BarcelonaStelo13': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6157_BarcelonaStelo14': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6166_BarcelonaStelo15': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '6167_BarcelonaStelo17': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Barcelona Stelo); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto, all 36; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '1207_BelgaSonorilo_001_1902-1905_enhavo': (('esperanto',),
        "cupel24a, C1 look 2026-11-14 (Nova sento 1910, Moderna Humoro 1911, KE 71 1917, La Belga Sonorilo's contents leaf); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 64 of 66; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    '1880_Nova_sento_1910_n.009': (('esperanto',),
        "cupel24a, C1 look 2026-11-14 (Nova sento 1910, Moderna Humoro 1911, KE 71 1917, La Belga Sonorilo's contents leaf); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 64 of 66; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    '1881_Nova_sento_1910_n.017': (('esperanto',),
        "cupel24a, C1 look 2026-11-14 (Nova sento 1910, Moderna Humoro 1911, KE 71 1917, La Belga Sonorilo's contents leaf); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 64 of 66; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    '1996_Moderna_Humoro_1911_n.01': (('esperanto',),
        "cupel24a, C1 look 2026-11-14 (Nova sento 1910, Moderna Humoro 1911, KE 71 1917, La Belga Sonorilo's contents leaf); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 64 of 66; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    '6247_KE71_1917-0104': (('esperanto',),
        "cupel24a, C1 look 2026-11-14 (Nova sento 1910, Moderna Humoro 1911, KE 71 1917, La Belga Sonorilo's contents leaf); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Esperanto 64 of 66; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    '7285_Esperanto_1902_n.04': (('spanish', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Esperanto (Spain) 1902: Spanish); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Spanish 22, Esperanto 3 of 25; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    '7288_Esperanto_1902_n.03': (('spanish', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Esperanto (Spain) 1902: Spanish); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-c.md: Spanish 22, Esperanto 3 of 25; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Esperanto-UEA_1995_n1067_feb': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Esperanto 1995); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all 24; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'ANNO_e1a_19210004': (('esperanto', 'german'),
        'cupel24a, C1 look 2026-11-14 (Germana Esperantisto 1921, 1932: German seen); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 2, German 1 of 3 scored; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'ANNO_e1a_19320004': (('esperanto', 'german'),
        'cupel24a, C1 look 2026-11-14 (Germana Esperantisto 1921, 1932: German seen); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 2, German 1 of 3 scored; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'item-1389': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Bitoteko: Harmonio, La Verda Standardo 1911); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all 48; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'item-1390': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Bitoteko: Harmonio, La Verda Standardo 1911); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all 48; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'item-1345': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Bitoteko: Harmonio, La Verda Standardo 1911); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all 48; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'item-1344': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1348': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1349': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1350': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1351': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1353': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1354': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1355': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1356': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1358': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1359': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1360': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1361': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1362': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1363': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1364': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1365': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA): Italian); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 166, Esperanto 107 of 286 over the 19 issues; Italian ahead or level in this one; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1352': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead in this issue (1352: 13 to 9; 1357: 15 to 12); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1357': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista / Itala Esperantisto (IEA)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead in this issue (1352: 13 to 9; 1357: 15 to 12); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1321': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead or level in this issue (34 to 30 over the eight); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1323': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead or level in this issue (34 to 30 over the eight); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1324': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead or level in this issue (34 to 30 over the eight); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1326': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead or level in this issue (34 to 30 over the eight); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1327': (('esperanto', 'italian'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto ahead or level in this issue (34 to 30 over the eight); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1322': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 5, Esperanto 3 of 8 in this issue; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1325': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 5, Esperanto 3 of 8 in this issue; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1328': (('italian', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (Bitoteko: L'Esperantista Itala Societo 1903–04); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian 5, Esperanto 3 of 8 in this issue; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'item-1374': (('italian', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Bitoteko: Notizie esperantiste (Palermo) 1908–09: Esperanto in title and notices); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian, all 12; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'item-1375': (('italian', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Bitoteko: Notizie esperantiste (Palermo) 1908–09: Esperanto in title and notices); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian, all 12; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'item-1376': (('italian', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (Bitoteko: Notizie esperantiste (Palermo) 1908–09: Esperanto in title and notices); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Italian, all 12; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Japan_Times_Weekly_Edition.part': (('english',),
        "cupel24a, C1 look 2026-11-14 (McKenzie's papers: English); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: English, all 12; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'The_Gospel_in_All_Lands.part': (('english',),
        "cupel24a, C1 look 2026-11-14 (McKenzie's papers: English); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: English, all 12; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'The_Japan_Daily_Mail.part': (('english', 'esperanto'),
        "cupel24a, C1 look 2026-11-14 (McKenzie's papers: English); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: English 4, Esperanto 2 of 6; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
    'Por Francujo, per Esperanto': (('esperanto', 'french'),
        'cupel24a, C1 look 2026-11-14 (Por Francujo, per Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 34, French 5 of 39; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Esperanta Abelo (1909)': (('esperanto', 'italian'),
        'cupel24a, C1 look 2026-11-14 (Esperanta Abelo 1909); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto 6, Italian 2 of 8; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Dana Esperantisto (1909jan)': (('esperanto', 'danish'),
        'cupel24a, C1 look 2026-11-14 (Dana Esperantisto 1909: Danish); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-b.md: Esperanto 8, Danish 3 of 11; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'LaProgreso_CS-1930-07-08': (('esperanto', 'czech'),
        'cupel24a, C1 look 2026-11-14 (La Progreso 1930: Czech); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-b.md: Esperanto 15, Czech 5 of 20; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'japanchristian30unknuoft': (('english', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (The Japan Christian Year-Book: English); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: English 336, Esperanto 55 of 396; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Sago (La) (Rusa) 1914 2-3': (('russian', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (La Sago 1914: Cyrillic in the old spelling, Russian running text); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: not measurable: the Latin-model reading of Cyrillic; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved; RE-DECLARED Russian first after C6.2 (sources/cupel-batch-24a/RUSSIAN-2.log: 17 of 20 pages accepted as Russian, the garbage filter keeping 4,798 Russian words to 1,887 Esperanto): the editor 2026-11-14 12:4x'),
    'AlgxeriaStelo_1905-04-20_bpt6k9568845h': (('french', 'esperanto'),
        'cupel24a, C8 2026-11-15: the one La Alĝeria Stelo issue under G4 (74 of 75; chain 2026-11-15-cupel24a-c), read by Miles: the bilingual masthead (PDF 1), then French prose (PDF 2–5: «Nécessité d\'une langue internationale auxiliaire», «A nos Abonnés de l\'Étranger», the appeal to Algerian merchants); the title\'s other issues stay «esperanto, french» (the prefix key above); the editor 2026-11-15 11:0x, as La Sago\'s re-declaration'),
    'Biblia Tradukisto (1908-1 marto ocr)': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all their pages (20, 2, 8, 64); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Komerca Bulteno (1911_1-3)': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all their pages (20, 2, 8, 64); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'libera_penso_1912n1-2': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all their pages (20, 2, 8, 64); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Lingvo Libro LM 1934': (('esperanto',),
        'cupel24a, C1 look 2026-11-14 (Esperanto); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: Esperanto, all their pages (20, 2, 8, 64); the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'Informilo Calais 1sep1908': (('french',),
        'cupel24a, C1 look 2026-11-14 (the Calais Informilo 1908: French); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: French, all 4; Esperanto wins no page; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'LaEspero_Svenska-1931-6': (('swedish', 'esperanto'),
        'cupel24a, C1 look 2026-11-14 (La Espero 1931: Swedish); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-b.md: Swedish 11, Esperanto 9 of 20; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'abeshus Jüden Teheran': (('german',),
        'cupel24a, C1 look 2026-11-14 (abeshus, Juden in Teheran: German; Hebrew letters on the amulets, presence only (C6.5)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a.md: German 33 of 35; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved'),
    'bolak.part': (('french',),
        "cupel24a, C1 look 2026-11-14 (Bollack's Langue bleue: French with Bolak, which has no word list and is not declared (the Volapük analyser half-accepts it: «volapuk» 28)); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-14-cupel24a-b.md: French 12 of 48 against Bolak's pages; the editor 2026-11-14 12:0x: sources/cupel-batch-24a/C5-PROPOSAL.md, approved"),
})
# EXACT-NAME DECLARATIONS (cupel19c C5.2, 2026-10-29): a key here matches the item of that name only, not as a prefix.
# «progres» (Progres, Idiom Neutral, 1906–08) as a prefix would also catch progreso1 … progreso25 (Progreso, Ido).
DECLARED_EXACT = {"progres"}
DECLARED_EXACT |= {'5284_Tutmonda_Espero_1909_2_February', '5285_Tutmonda_Espero_1909_3_March', '5286_Tutmonda_Espero_1909_4_April', '5288_Tutmonda_Espero_1909_5_May', '2858_Gazeto_Andaluzia_1910_n01', '2859_GazetoAndaluzia_1910_n.02', '2860_Gazeto_Andaluzia_1910_n03', '2861_Gazeto_Andaluzia_1910_n04', '2862_Gazeto_Andaluzia_1910_n05', '2863_Gazeto_Andaluzia_1910_n06', '2864_Gazeto_Andaluzia_1910_n07', '2865_Gazeto_Andaluzia_1910_n08', '2866_Gazeto_Andaluzia_1910_n09', '2867_Gazeto_Andaluzia_1910_n10', '7703_HispanaEsperantisto_1917_n.1', '7704_HispanaEsperantisto_1917_n.2', '7705_HispanaEsperantisto_1917_n.3', '7706_HispanaEsperantisto_1917_n.4', '7707_HispanaEsperantisto_1917_n.5', '7708_HispanaEsperantisto_1917_n.6', '7709_HispanaEsperantisto_1917_n.7', '7710_HispanaEsperantisto_1917_n.8', '7711_HispanaEsperantisto_1917_n.9', '7712_HispanaEsperantisto_1917_n.10', '7713_HispanaEsperantisto_1917_n.11', '7714_HispanaEsperantisto_1917_n.12', '7715_HispanaEsperantisto_1918_n.13', '7716_HispanaEsperantisto_1918_n.14', '7717_HispanaEsperantisto_1918_n.15', '7718_HispanaEsperantisto_1918_n.16', '7719_HispanaEsperantisto_1918_n.17', '7720_HispanaEsperantisto_1918_n.18', '7721_HispanaEsperantisto_1918_n.19', '7722_HispanaEsperantisto_1918_n.20', '7723_HispanaEsperantisto_1918_n.21', '7724_HispanaEsperantisto_1918_n.22-23', '7725_HispanaEsperantisto_1918_n.24', '6144_BarcelonaStelo01', '6145_BarcelonaStelo02', '6146_BarcelonaStelo03', '6147_BarcelonaStelo04', '6148_BarcelonaStelo05', '6149_BarcelonaStelo06', '6150_BarcelonaStelo07', '6151_BarcelonaStelo08', '6152_BarcelonaStelo09', '6153_BarcelonaStelo10', '6154_BarcelonaStelo11', '6155_BarcelonaStelo12', '6156_BarcelonaStelo13', '6157_BarcelonaStelo14', '6166_BarcelonaStelo15', '6167_BarcelonaStelo17', '1207_BelgaSonorilo_001_1902-1905_enhavo', '1880_Nova_sento_1910_n.009', '1881_Nova_sento_1910_n.017', '1996_Moderna_Humoro_1911_n.01', '6247_KE71_1917-0104', '7285_Esperanto_1902_n.04', '7288_Esperanto_1902_n.03', 'Esperanto-UEA_1995_n1067_feb', 'ANNO_e1a_19210004', 'ANNO_e1a_19320004', 'item-1389', 'item-1390', 'item-1345', 'item-1344', 'item-1348', 'item-1349', 'item-1350', 'item-1351', 'item-1353', 'item-1354', 'item-1355', 'item-1356', 'item-1358', 'item-1359', 'item-1360', 'item-1361', 'item-1362', 'item-1363', 'item-1364', 'item-1365', 'item-1352', 'item-1357', 'item-1321', 'item-1323', 'item-1324', 'item-1326', 'item-1327', 'item-1322', 'item-1325', 'item-1328', 'item-1374', 'item-1375', 'item-1376', 'Japan_Times_Weekly_Edition.part', 'The_Gospel_in_All_Lands.part', 'The_Japan_Daily_Mail.part', 'Por Francujo, per Esperanto', 'Esperanta Abelo (1909)', 'Dana Esperantisto (1909jan)', 'LaProgreso_CS-1930-07-08', 'japanchristian30unknuoft', 'Sago (La) (Rusa) 1914 2-3', 'Biblia Tradukisto (1908-1 marto ocr)', 'Komerca Bulteno (1911_1-3)', 'libera_penso_1912n1-2', 'Lingvo Libro LM 1934', 'Informilo Calais 1sep1908', 'LaEspero_Svenska-1931-6', 'abeshus Jüden Teheran', 'bolak.part'}   # cupel24a, 2026-11-14
DECLARED_EXACT |= {'AlgxeriaStelo_1905-04-20_bpt6k9568845h'}   # cupel24a C8, 2026-11-15 (the editor 11:0x): French-led, beside the AlgxeriaStelo prefix
# cupel27a, 2026-11-22 (the editor 00:1x; sources/cupel-batch-27a/C5-PROPOSAL-2026-11-22.md): the Centra Oficejo's
# 13 PDFs, full-stem keys, all in DECLARED_EXACT (the three Ido-office bulletins declared by issue)
_C27A = "cupel27a, C1 look 2026-11-21 (sources/cupel-batch-27a/c1-look/RETURN-r1..r3.md: {}); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-21-cupel27a.md: {}; the editor 2026-11-22 00:1x: sources/cupel-batch-27a/C5-PROPOSAL-2026-11-22.md, approved"
_C27A_DECL = {
    'Bibliografio de Esperanto, Volumo unua 1887-1903 (Esperantista Dokumentaro Kajero 17, 1912) gallica bpt6k996178d': (('esperanto', 'french-cited'),
        _C27A.format("Esperanto titles and notes, French notes in brackets cited", "Esperanto 219, French 10 of 229 (PDF 11, 13-21)")),
    'Fundamentaj dokumentoj pri la Konstanta Komitato de la Kongresoj 1909': (('esperanto',),
        _C27A.format("Esperanto running text, French in addresses only", "Esperanto 17 of 17")),
    'Internacia_oficejo_por_tradukoj_en_esper numero 1': (('french', 'esperanto', 'ido-cited'),
        _C27A.format("French running text; Esperanto and Ido in titles and quoted phrases", "French 16, Esperanto 3 of 19")),
    'Internacia_oficejo_por_tradukoj_en_esper numero 2': (('french', 'esperanto', 'ido-cited'),
        _C27A.format("French running text; Esperanto and Ido in examples, two columns on p. 9", "French 14, Esperanto 2 of 16")),
    'Internacia_oficejo_por_tradukoj_en_esper numero 3': (('french', 'esperanto', 'ido-cited'),
        _C27A.format("French running text; letters in reformed Esperanto as running text", "Esperanto 8, French 6 of 14; French first as in its two sibling issues, its «Esperanto» pages the reformed-Esperanto letters")),
    "Manuel du repertoire bibliographique universel, extraits pour la bibliographie de l'esperanto (1908) gallica bpt6k934867v": (('french', 'esperanto'),
        _C27A.format("French running text, the decimal classification", "French 56, Esperanto 19, Portuguese 1 of 76")),
    'Oficiala_protokolo_de_Universala_kongreso 1912': (('esperanto',),
        _C27A.format("Esperanto running text; French in addresses and the printer's line", "Esperanto 976 of 992")),
    'Sekcio A - Kongresoj 8. Sepa Universala kongreso de esperanto (Anvers, 20-27 Augusto 1911)': (('esperanto',),
        _C27A.format("Esperanto running text; Dutch and French in addresses", "Esperanto 199 of 203")),
    'Sekcio C - Oficiala Gazeto 1. Fundamentaj dokumentoj pri la oficiala gazeto esperantista kaj la esperantista centra oficejo': (('esperanto',),
        _C27A.format("Esperanto", "Esperanto 15 of 15")),
    'Sekcio D - Generalajoj 1 Fundamentaj dokumentoj pri la Oficialaj Institucioj de esperanto 1913': (('esperanto',),
        _C27A.format("Esperanto", "Esperanto 49 of 49")),
    'Sekcio D - Generalajoj 2. Fundamentaj dokumentoj pri la oficialaj institucioj de esperanto 1914': (('esperanto',),
        _C27A.format("Esperanto", "Esperanto 56 of 56")),
    'Statistika parto (a) Esperantista Societaro (konsulejoj, societoj kaj gazetoj) (30 jun 1907)': (('esperanto', 'french-cited'),
        _C27A.format("the directory: Esperanto entries, French addresses and professions, cited", "Esperanto 131, French 4 of 141 (PDF 74, 84, 101, 137)")),
    'Statistika parto (a) Esperantista Societaro Korektita gis la 30a de junio 1906': (('esperanto', 'french-cited'),
        _C27A.format("the directory: French names, addresses and job titles, each glossed in Esperanto; not running text", "Esperanto 103, French 14 of 119 (PDF 42, 47, 49-50, 52-53, 60-65, 103, 108)")),
}
DECLARED.update(_C27A_DECL)
DECLARED_EXACT |= set(_C27A_DECL)
# cupel27b, 2026-11-22 (the editor 18:0x; sources/cupel-batch-27/C5-PROPOSAL.md): the books, seven items,
# full-stem keys, all in DECLARED_EXACT
_C27B = "cupel27b, C1 look 2026-11-22 (sources/cupel-batch-27/C1-SURVEY.tsv, c1-look/, c1-look-b/, c1-heads-auld84/: {}); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-22-cupel27b.md: {}; the editor 2026-11-22 18:0x: sources/cupel-batch-27/C5-PROPOSAL.md, approved"
_C27B_DECL = {
    'alcalde-esperantisto-de-la-jaro-2017': (('esperanto',),
        _C27B.format("Esperanto", "Esperanto 18 of 18")),
    'auld-esperanta-antologio-1958-enkonduko': (('esperanto',),
        _C27B.format("Esperanto, the 1958 Enkonduko", "Esperanto 18 of 18")),
    'gorecka-korjenkov-nia-diligenta-kolegaro-2018': (('esperanto',),
        _C27B.format("Esperanto; small capitals in the front matter", "Esperanto 319 of 319")),
    'ludovikito-ludovikologiaj-biografetoj-1987': (('esperanto',),
        _C27B.format("Esperanto", "Esperanto 285 of 285")),
    'sutton-concise-encyclopedia-original-literature-esperanto-2008': (('english', 'esperanto'),
        _C27B.format("English, with Esperanto titles and quotations throughout", "English 384, Esperanto 353 of 737")),
    'Esperanta Antologio, Poemoj 1887-1981 -- William Auld -- 1984 -- Universala Esperanto-Asocio -- b67575efb7d655f194ba516f16d447c6 -- Anna’s Archive.part': (('esperanto',),
        _C27B.format("Esperanto; the cut: front matter, Postparolo, Biografioj, Indekso", "Esperanto 58 of 58")),
    'pollak-1969-bohemia-10-summary-english': (('english',),
        _C27B.format("English, under a text layer", "English 2 of 2")),
}
DECLARED.update(_C27B_DECL)
DECLARED_EXACT |= set(_C27B_DECL)
# cupel28, 2026-11-28 (the editor 20:1x;
# sources/cupel-batch-28/C5-PROPOSAL.md): nineteen books, full-stem keys, all in DECLARED_EXACT
_C28 = "cupel28, C1 look 2026-11-28 (sources/cupel-batch-28/c1-look/, the title pages read 12:4x-12:5x: {}); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-28-cupel28.md: {}; the editor 2026-11-28 20:1x: sources/cupel-batch-28/C5-PROPOSAL.md, approved"
_C28_DECL = {
    'auld-enkonduko-literaturo-1979': (('esperanto',), _C28.format("Esperanto", "Esperanto 99 of 99")),
    'blanke-interlinguistics-pointers-2004': (('english', 'esperanto'), _C28.format(
        "Esperanto Documents 47A, UEA's English series; the Esperanto its titles of the literature (the editor)",
        "Esperanto 23, English 19 of 42")),
    'braga-esperanto-modelo-1987': (('portuguese', 'esperanto'), _C28.format("Portuguese, the FEB's 2nd ed.", "Portuguese 15, Esperanto 3 of 18")),
    'brueggemann-historio-de-esperanto-1923': (('esperanto',), _C28.format("Esperanto", "Esperanto 162 of 162")),
    'de-hoog-historio-keli-1964': (('esperanto',), _C28.format("Esperanto", "Esperanto 167 of 167")),
    'gvidlibro-supera-ekzameno-1979': (('esperanto',), _C28.format("Esperanto", "Esperanto 294 of 294")),
    'hodler-vivo-kaj-verko-1920': (('esperanto',), _C28.format("Esperanto", "Esperanto 159, Ido 1 of 160")),
    'kamaryt-historio-cxehxoslovakio-1983': (('esperanto',), _C28.format("Esperanto", "Esperanto 250, French 1 of 251")),
    'lastaj-tagoj-de-zamenhof-1921': (('esperanto',), _C28.format("Esperanto", "Esperanto 39, Portuguese 1 of 40")),
    'ludovikito-antauen-al-laboro-1974': (('esperanto',), _C28.format("Esperanto", "Esperanto 332 of 332")),
    'memorlibro-zamenhof-1960': (('esperanto',), _C28.format("Esperanto", "Esperanto 116 of 116")),
    'merchant-joseph-rhodes-eo-1925': (('esperanto',), _C28.format("Esperanto", "Esperanto 144 of 144")),
    'privat-aventuroj-de-pioniro-1963': (('esperanto',), _C28.format("Esperanto", "Esperanto 138 of 138")),
    'stojan-deveno-kaj-vivo-1953': (('esperanto',), _C28.format("Esperanto", "Esperanto 104 of 104")),
    'vortoj-de-cart-1927': (('esperanto',), _C28.format("Esperanto", "Esperanto 124 of 124")),
    # split 2026-11-29 00:0x (the editor 2026-11-28 23:5x): the ÖNB volume's three pieces; the counts
    # are C5's page languages of the whole volume, taken per piece (PDF 1-68, 69-148, 149-159)
    'kongresaj-projektoj-1905': (('esperanto',), _C28.format(
        "Esperanto (the volume's PDF 1-68)", "Esperanto 62 of 62")),
    'couturat-etude-derivation-esperanto-1907': (('french', 'esperanto'), _C28.format(
        "French, its examples Esperanto (the volume's PDF 69-148; PDF 130 read)", "French 71, Esperanto 6 of 77")),
    'knabina-kolegio-en-saumur-sd': (('esperanto',), _C28.format(
        "Esperanto (the volume's PDF 149-159)", "Esperanto 8 of 8")),
    'bericht-iv-kongreso-dresden-1908': (('german', 'esperanto'), _C28.format(
        "German in Antiqua, not Fraktur (PDF 5, 40)", "German 70, Esperanto 7 of 77")),
    'szerdahelyi-krestomatio-1979-i': (('esperanto',), _C28.format("Esperanto", "Esperanto 466 of 466")),
    'lejzerowicz-el-la-verda-biblio-1935': (('esperanto',), _C28.format("Esperanto", "Esperanto 80 of 80")),
}
DECLARED.update(_C28_DECL)
DECLARED_EXACT |= set(_C28_DECL)
# cupel26a, 2026-11-30 (the editor 22:4x; sources/cupel-batch-26a/C5-PROPOSAL.md): the ÖNB's Couturat
# holdings, the portraits album, Esperanto-USA's AE, AEJ and EB; full-stem keys, all in DECLARED_EXACT
_C26A = "cupel26a, C1 look 2026-11-30 (sources/cupel-batch-26a/c1-look/: {}); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-11-30-cupel26a.md (-b.md for Danish and Czech): {}; the editor 2026-11-30 22:4x: sources/cupel-batch-26a/C5-PROPOSAL.md, the editor approved the C5 proposal of cupel batch 26a and said to proceed"
_C26A_DECL = {
    'a-plea-for-an-international-language-1905-onb1003c768': (('english',), _C26A.format('English running text; German cited', 'english 33, esperanto 1 (of 34)')),
    'al-la-membroj-de-la-lingva-komitato-1908-onb101f7337': (('esperanto',), _C26A.format("the Delegation's Esperanto in a reformed spelling («lau», «hodiau»)", 'esperanto 5 (of 5)')),
    'bidrag-til-belysning-af-sprgsmaalet-om-et-internationalt-spr-1905-onb100198f3': (('danish',), _C26A.format('Danish, the old spelling; French cited (footnotes)', 'danish 37, german 1 (of 38)')),
    'brief-von-louis-couturat-an-karl-janotta-1914-onb11339d92': (('ido',), _C26A.format('Couturat to Janotta 30.1.1914, handwritten: Ido (vr68)', '(handwriting: OCR unreadable)')),
    'comment-les-esperantistes-ecrivent-l-histoire-1910-onb101dea1f': (('french',), _C26A.format('French; Esperanto and Ido cited', 'french 9 (of 9)')),
    'compte-rendu-des-travaux-du-comite-15-24-octobre-1907-1910-onb101f64c9': (('french', 'esperanto'), _C26A.format('French; German, Idiom Neutral cited', 'french 33, esperanto 5 (of 38)')),
    'cu-unu-lingvo-internacia-au-tri-respondo-al-sro-prof-diels-1907-onb1002606f': (('esperanto',), _C26A.format('as the page languages', 'esperanto 36, german 1 (of 37)')),
    'dekunua-universala-kongreso-de-esperanto-esperantista-dokume-1917-onb1001b2cf': (('esperanto',), _C26A.format('Esperanto (congress minutes)', 'esperanto 51 (of 51)')),
    'die-internationale-hilfssprache-1902-onb1000e31c': (('esperanto', 'german'), _C26A.format('as the page languages', 'esperanto 90, german 32 (of 122)')),
    'die-internationale-hilfssprache-1903-onb10002506': (('german', 'esperanto'), _C26A.format('as the page languages', 'german 32, esperanto 3 (of 35)')),
    'die-internationale-hilfssprache-1905-onb1003c78a': (('german',), _C26A.format('as the page languages', 'german 34 (of 34)')),
    'die-internationale-sprache-1902-onb1003c6a8': (('german',), _C26A.format('as the page languages', 'german 30 (of 30)')),
    'eine-weltsprache-oder-drei-antwort-an-herrn-professor-diels-1907-onb10007e14': (('german', 'esperanto'), _C26A.format('German in Fraktur; Esperanto words in spaced roman (C7a)', 'german 16, esperanto 3, latino-sine-flexione 1 (of 20)')),
    'etude-sur-la-derivation-dans-la-langue-internationale-1910-onb10262e2c': (('french', 'esperanto'), _C26A.format('French, Esperanto words in bold', 'french 93, esperanto 11 (of 104)')),
    'extraits-de-l-histoire-de-la-langue-universelle-1904-onb10020ab8': (('french', 'esperanto'), _C26A.format('French, Idiom Neutral cited', 'french 77, esperanto 12, latino-sine-flexione 1, portuguese 1 (of 91)')),
    'karte-von-otto-jespersen-an-karl-janotta-1914-onb11339e48': (('ido',), _C26A.format('Jespersen to Janotta 3.10.1914, handwritten: Ido (vr68)', '(handwriting: OCR unreadable)')),
    'l-abbe-peltier-et-l-ido-aux-esperantistes-catholiques-1910-onb101deb09': (('french',), _C26A.format('as the page languages', 'french 8, latino-sine-flexione 1 (of 9)')),
    'l-esperanto-commercialise-ou-les-aveux-de-m-bourlet-1912-onb101f72a2': (('french',), _C26A.format('as the page languages', 'french 14 (of 14)')),
    'l-ido-devant-la-science-1912-onb101f6fcf': (('french', 'esperanto'), _C26A.format('as the page languages', 'french 19, esperanto 3 (of 22)')),
    'la-verite-sur-l-ido-extrait-de-la-revue-ancienne-revue-des-r-1912-onb101f6f6a': (('french', 'esperanto'), _C26A.format('as the page languages', 'french 17, esperanto 5 (of 22)')),
    'le-bluff-esperantiste-1914-onb101f72dd': (('french', 'esperanto'), _C26A.format('as the page languages', 'french 17, esperanto 4, ido 1 (of 22)')),
    'les-vrais-principes-de-la-langue-auxiliaire-etude-pratique-d-1908-onb10b83b3b': (('french', 'esperanto'), _C26A.format('as the page languages', 'french 31, esperanto 3, ido 1 (of 35)')),
    'lingvaj-respondoj-esperantista-dokumentaro-i-oficiala-parto-1913-onb10023321': (('esperanto',), _C26A.format('as the page languages', 'esperanto 41 (of 41)')),
    'logikala-principi-di-la-derivado-respondo-ad-antido-1910-onb101f6f8c': (('ido',), _C26A.format('Ido running text', 'ido 6 (of 6)')),
    'o-jazyce-mezinarodnim-1906-onb131bf3f4': (('czech', 'esperanto'), _C26A.format('Czech', 'czech 34, esperanto 2, portuguese 1 (of 37)')),
    'per-la-lingua-internazionale-1906-onb10029d4c': (('italian',), _C26A.format('Italian; German cited', 'italian 32 (of 32)')),
    'rapport-sur-le-mouvement-tendant-a-la-creation-d-une-langue-1904-onb100037bf': (('french', 'esperanto'), _C26A.format('French; Greek cited', 'french 8, esperanto 2 (of 10)')),
    'rapport-sur-les-progres-de-l-idee-de-la-langue-international-1904-onb10012251': (('french', 'esperanto'), _C26A.format('as the page languages', 'french 11, esperanto 2 (of 13)')),
    'specimeni-1908-onb101f6f73': (('ido',), _C26A.format('Ido running text (with an Ido dedication in ink)', 'ido 18 (of 18)')),
    'sur-la-langue-internationale-1902-onb1000248b': (('french', 'esperanto'), _C26A.format('as the page languages', 'french 11, esperanto 1 (of 12)')),
    'esperantistaj-portretoj-dresden-1908': (('esperanto',), _C26A.format('Esperanto captions', 'esperanto 12, portuguese 1 (of 13)')),
    'AEJ_1907_apr_44': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 13, english 7 (of 20)')),
    'AEJ_1907_aŭg_48': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 16, english 4 (of 20)')),
    'AEJ_1907_dec_52': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 13, esperanto 7 (of 20)')),
    'AEJ_1907_jan_41': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 21, english 3 (of 24)')),
    'AEJ_1907_jul_47': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 10, english 9 (of 19)')),
    'AEJ_1907_jun_46': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 10, english 10 (of 20)')),
    'AEJ_1907_maj_45': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 11, english 8 (of 19)')),
    'AEJ_1907_mar_43': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 15, english 9 (of 24)')),
    'AEJ_1907_nov_51': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 14, english 6 (of 20)')),
    'AEJ_1907_okt_50': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 12, english 7, latino-sine-flexione 1 (of 20)')),
    'AEJ_1907_sep_49': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 12, english 7 (of 19)')),
    'AE_1907_dec_32': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 13, english 7 (of 20)')),
    'AE_1907_feb_22': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 7, english 1 (of 8)')),
    'AE_1907_jan_21': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 11, english 8, portuguese 1 (of 20)')),
    'AE_1907_nov_31': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 19, english 1 (of 20)')),
    'AE_1907_okt_30': (('esperanto',), _C26A.format('Esperanto and English', 'esperanto 24 (of 24)')),
    'AEJ_1908_feb_42': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 18, english 2 (of 20)')),
    'AEJ_1908_jan_41': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 16, english 3 (of 19)')),
    'AEJ_1908_mar_43': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 14, english 6 (of 20)')),
    'AE_1908_apr_24': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 43, esperanto 24 (of 67)')),
    'AE_1908_aŭg_28': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 21, english 13 (of 34)')),
    'AE_1908_dec_32': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 20, esperanto 18 (of 38)')),
    'AE_1908_feb_22': (('esperanto',), _C26A.format('Esperanto and English', 'esperanto 9 (of 9)')),
    'AE_1908_jan_21': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 17, english 14, latino-sine-flexione 1 (of 32)')),
    'AE_1908_jul_27': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 31, esperanto 26 (of 57)')),
    'AE_1908_maj_25': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 25, esperanto 22 (of 47)')),
    'AE_1908_mar_23': (('esperanto',), _C26A.format('Esperanto and English', 'esperanto 25, english 1 (of 26)')),
    'AE_1908_nov_31': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 14, esperanto 13 (of 27)')),
    'AE_1908_okt_30': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 18, english 12 (of 30)')),
    'AE_1908_sep_29': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 14, english 14 (of 28)')),
    'EB_1908_dec_12': (('english', 'esperanto'), _C26A.format('English; Esperanto cited', 'english 7, esperanto 1 (of 8)')),
    'EB_1908_nov_11': (('english', 'esperanto'), _C26A.format('English; Esperanto cited', 'english 3, esperanto 1 (of 4)')),
    'EB_1908_okt_10': (('english',), _C26A.format('English; Esperanto cited', 'english 4 (of 4)')),
    'AE_1909_apr_14': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 22, english 14 (of 36)')),
    'AE_1909_aŭg_18': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 19, english 16 (of 35)')),
    'AE_1909_dec_22': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 11, english 9 (of 20)')),
    'AE_1909_feb_12': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 19, esperanto 9 (of 28)')),
    'AE_1909_jan_11': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 31, esperanto 16 (of 47)')),
    'AE_1909_jul_17': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 21, english 13 (of 34)')),
    'AE_1909_jun_16': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 18, english 8 (of 26)')),
    'AE_1909_maj_15': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 14, english 11, portuguese 1 (of 26)')),
    'AE_1909_mar_13': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 21, esperanto 10 (of 31)')),
    'AE_1909_nov_21': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 35, english 8 (of 43)')),
    'AE_1909_okt_20': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 15, english 13 (of 28)')),
    'AE_1909_sep_19': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 23, english 12 (of 35)')),
    'EB_1909_apr_04': (('english',), _C26A.format('English; Esperanto cited', 'english 4 (of 4)')),
    'EB_1909_aŭg_08': (('english',), _C26A.format('English; Esperanto cited', 'english 4 (of 4)')),
    'EB_1909_feb_02': (('english', 'esperanto'), _C26A.format('English; Esperanto cited', 'english 3, esperanto 1 (of 4)')),
    'EB_1909_jan_01': (('english',), _C26A.format('English; Esperanto cited', 'english 4 (of 4)')),
    'EB_1909_jun_06': (('english',), _C26A.format('English; Esperanto cited', 'english 4 (of 4)')),
    'EB_1909_maj_05': (('english',), _C26A.format('English; Esperanto cited', 'english 4 (of 4)')),
    'EB_1909_mar_03': (('english',), _C26A.format('English; Esperanto cited', 'english 8 (of 8)')),
    'AE_1917_apr_14': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 9, english 7 (of 16)')),
    'AE_1917_aŭg_18': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 6, english 2 (of 8)')),
    'AE_1917_dec_22': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 9, english 5 (of 14)')),
    'AE_1917_feb_12': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 12, english 5 (of 17)')),
    'AE_1917_jan_11': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 8, english 6 (of 14)')),
    'AE_1917_jul_17': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 14, english 6 (of 20)')),
    'AE_1917_jun_16': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 10, english 2 (of 12)')),
    'AE_1917_maj_15': (('esperanto',), _C26A.format('Esperanto and English', 'esperanto 12 (of 12)')),
    'AE_1917_mar_13': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 8, english 6 (of 14)')),
    'AE_1917_nov_21': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 5, esperanto 4, latino-sine-flexione 1 (of 10)')),
    'AE_1917_okt_20': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 8, english 6 (of 14)')),
    'AE_1917_sep_19': (('esperanto', 'english', 'german'), _C26A.format('Esperanto and English', 'esperanto 8, english 6, german 1 (of 15)')),
    'AE_1918_apr_14': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 16, esperanto 6 (of 22)')),
    'AE_1918_dec_21': (('esperanto',), _C26A.format('Esperanto and English', 'esperanto 24, english 1 (of 25)')),
    'AE_1918_feb_12': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 6, english 4 (of 10)')),
    'AE_1918_jan_11': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 10, english 4 (of 14)')),
    'AE_1918_jul-aŭg_17': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 20, esperanto 10 (of 30)')),
    'AE_1918_jun_16': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 6, english 4 (of 10)')),
    'AE_1918_maj_15': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 7, english 5 (of 12)')),
    'AE_1918_mar_13': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 8, english 2 (of 10)')),
    'AE_1918_nov_20': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'english 10, esperanto 10 (of 20)')),
    'AE_1918_okt_19': (('english', 'esperanto'), _C26A.format('Esperanto and English', 'english 9, esperanto 8 (of 17)')),
    'AE_1918_sep_18': (('esperanto', 'english'), _C26A.format('Esperanto and English', 'esperanto 13, english 5 (of 18)')),
}
DECLARED.update(_C26A_DECL)
DECLARED_EXACT |= set(_C26A_DECL)
# cupel 26b, 2026-12-03 (the editor 13:2x, on sources/cupel-batch-26b/C5-PROPOSAL.md): Morozov's Volapük
# holdings and FEB's Lorenz page; the 12 Fraktur items German from C1 (the Volapük count there is the Fraktur misread);
# the two Russian items, whose stems are garbled (UTF-8 read as Latin-1), kept as they are on disk; full-stem keys, all in DECLARED_EXACT
_C26B = "cupel26b, C1 look 2026-12-03 (sources/cupel-batch-26b/c1-look/: {}); the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-03-cupel26b.md: {}; the editor 2026-12-03 13:2x: sources/cupel-batch-26b/C5-PROPOSAL.md, the editor confirmed the C5 proposal of cupel batch 26b"
_C26B_DECL = {
    'Ugarte_Proceso_de_la_Lengua_Universal': (('spanish', 'volapuk'), _C26B.format('Spanish; Volapük forms in the grammar chapters', 'spanish 201, volapuk 12, portuguese 1 (of 214)')),
    'Kerckhoffs_Yelabuk_2': (('volapuk',), _C26B.format('Volapük; French, German cited', 'volapuk 163, german 7, dutch 7, french 4, italian 2, esperanto 1 (of 184)')),
    'Stempfl_Ueber_Weltsprache_und_Vp': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German, Volapük cited', 'volapuk 128, german 6, esperanto 3 (of 137)')),
    'Kniele_Yebalsuqp_1id_vpa': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German', 'volapuk 117, german 6, esperanto 2 (of 125)')),
    'Vp_Rivista_Milano_Anno_II_1-24': (('italian', 'volapuk'), _C26B.format('Italian; Volapük titles and phrases', 'italian 95, volapuk 16, french 3 (of 114)')),
    'Vp_Rivista_Milano_Anno_II_35-49': (('italian', 'volapuk'), _C26B.format('Italian; Volapük titles', 'italian 79, volapuk 19, french 1, esperanto 1 (of 100)')),
    'Zuqlags_1893': (('volapuk',), _C26B.format('Volapük; PDF 47 a reform word list (cited)', 'volapuk 92, esperanto 1, portuguese 1 (of 94)')),
    'Vpakaled_1886': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German, the title too', 'volapuk 55, german 23, esperanto 2, english 1 (of 81)')),
    'Spielmann_Vp-Almanach_1888': (('german', 'volapuk'), _C26B.format('German; Volapük cited', 'german 54, volapuk 17, esperanto 2, czech 2, dutch 2 (of 77)')),
    'NAAPV_Report_of_the_Proceedings': (('english', 'volapuk'), _C26B.format('English; a Volapük poem with English beneath', 'english 52, volapuk 16, esperanto 2, portuguese 1 (of 71)')),
    'Spielmann_Almanach-89': (('volapuk',), _C26B.format('Volapük', 'volapuk 66, esperanto 2, dutch 1 (of 69)')),
    'Vpagased_Obhlidal_88': (('volapuk',), _C26B.format('Volapük; German, French cited', 'volapuk 70 (of 70)')),
    'Vpagased_Obhlidal_1887': (('volapuk',), _C26B.format('Volapük', 'volapuk 63, italian 1 (of 64)')),
    'Ein_Wort_zur_Aufklaqrung': (('german', 'volapuk'), _C26B.format('German; Volapük club names and titles', 'german 58, volapuk 4 (of 62)')),
    'Vp_nolik_e_nepaletik_13-20': (('volapuk',), _C26B.format('Volapük', 'volapuk 60 (of 60)')),
    'Vpagased_Obhlidal_89': (('volapuk',), _C26B.format('Volapük', 'volapuk 58 (of 58)')),
    'Haastert_Vpabled': (('volapuk', 'dutch'), _C26B.format('Dutch and Volapük in two columns', 'volapuk 42, dutch 12 (of 54)')),
    'Album mit Volapuqkisten-Portraits': (('volapuk',), _C26B.format('portraits, Volapük land names in the captions (the Esperanto pages are names)', 'esperanto 6, volapuk 3, swedish 2, czech 1 (of 12)')),
    'Kerckhoffs_Yelabuk_pedipedelas': (('volapuk',), _C26B.format('Volapük', 'volapuk 41, dutch 1, french 1 (of 43)')),
    'Fed_Vpaklubas_Bayaqnik_1887-89': (('volapuk', 'german'), _C26B.format('German and Volapük, parallel', 'volapuk 39, german 4, esperanto 1 (of 44)')),
    'Nunod_vpakluba_Muqnchen_86-87': (('volapuk', 'german'), _C26B.format('German and Volapük, parallel', 'volapuk 26, german 8, czech 2, dutch 1 (of 37)')),
    'Ð\x91Ð¸Ðº_Ð\x9eÑ\x82Ð·Ñ\x8bÐ²Ñ\x8b_Ñ\x80ÐµÑ\x84ÐµÑ\x80Ð°Ñ\x82': (('russian', 'volapuk-cited'), _C26B.format('Russian, pre-1918 spelling, Cyrillic; Volapük cited (the Latin-script count reads the Cyrillic misread)', 'volapuk 24, portuguese 10 (of 34)')),
    'Kaled vpelas plo yel 1888': (('volapuk',), _C26B.format('Volapük', 'volapuk 29, esperanto 2 (of 31)')),
    'Pasilingua_Vp_Lingva_internacia': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German; Volapük, Pasilingua, Esperanto cited', 'volapuk 24, german 5, dutch 1, english 1 (of 31)')),
    'Vp_Nogan_Pakamakluba_zenodik (Milano)_Anno_III_1-3': (('italian', 'volapuk'), _C26B.format('Italian and Volapük', 'italian 15, volapuk 13, esperanto 2 (of 30)')),
    'Yelabuk_vpakluba_nedaqnik_1890': (('dutch', 'volapuk'), _C26B.format('Dutch; Volapük phrases', 'dutch 17, volapuk 9 (of 26)')),
    'Vpaklub_kademik_Muqnchen_1889': (('german', 'volapuk'), _C26B.format('German; a Volapük motto', 'german 15, volapuk 8, czech 2 (of 25)')),
    'Ð\x9cÐµÐ¶Ð´Ñ\x83Ð½Ð°Ñ\x80Ð¾Ð´Ð½Ð°Ñ\x8f_Ð¼Ð¸Ñ\x81Ñ\x81Ð¸Ñ\x8f_Ð²Ð¾Ð»Ð°Ð¿Ñ\x8eÐºÐ°_1891': (('russian', 'volapuk-cited'), _C26B.format('Russian, pre-1918 spelling, Cyrillic; Volapük word forms cited', 'volapuk 19, esperanto 5, portuguese 2 (of 26)')),
    '304-6qYq_v9UExr3wJ': (('english',), _C26B.format('English', 'english 20, volapuk 1 (of 21)')),
    'Vpaklub_kademik_Muqnchen_1888': (('german', 'volapuk'), _C26B.format('German; Volapük names', 'german 20, volapuk 2 (of 22)')),
    'Kobikam_in_Stuttgart_1887': (('german',), _C26B.format('German', 'german 20 (of 20)')),
    '1879_gids_1899_Ned': (('volapuk', 'dutch'), _C26B.format('Dutch, and lists of Volapük titles (pages 4-15 Volapük, the rest Dutch: close)', 'volapuk 11, dutch 10 (of 21)')),
    'Intern_Weltsprache-Mission': (('german', 'volapuk'), _C26B.format('German; Volapük forms (the Esperanto pages are short words)', 'german 16, esperanto 3, volapuk 2 (of 21)')),
    'Correspondenz_1889': (('volapuk', 'german'), _C26B.format('Volapük and German', 'volapuk 16, german 2 (of 18)')),
    '077-X65o_1iezyGosB': (('volapuk',), _C26B.format('Volapük; Spanish, Danish names', 'volapuk 13, portuguese 2, french 2 (of 17)')),
    'Gased_bevuqnetik_1890_lulul': (('volapuk',), _C26B.format('Volapük; English on one page', 'volapuk 15 (of 15)')),
    'Satzungen_Vpaklub_Muqnchen': (('german',), _C26B.format('German', 'german 15, esperanto 1 (of 16)')),
    'Leipziger_Vpaklub_B': (('german', 'volapuk'), _C26B.format('German; Volapük phrases', 'german 12, volapuk 2, esperanto 1 (of 15)')),
    'Nunod_kluba_plo_Stiraqn_1893': (('volapuk',), _C26B.format('Volapük', 'volapuk 13, esperanto 1 (of 14)')),
    'Volapuqktour': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German', 'volapuk 9, german 5, esperanto 1 (of 15)')),
    'II_Congresse_Bericht_1887': (('german',), _C26B.format('German; Volapük examples', 'german 13, volapuk 1, esperanto 1 (of 15)')),
    'Yelabuk_kluba_beljaqnik_I': (('volapuk',), _C26B.format("Volapük (Dutch's 2 pages seen by no reader)", 'volapuk 12, dutch 2 (of 14)')),
    'Balif_mekom': (('dutch', 'volapuk'), _C26B.format('Volapük (pages 2-7); pages 8-14 Dutch: two halves, close', 'dutch 7, volapuk 6 (of 13)')),
    'Lesedam_bevuqnetik_vpa_1889': (('german', 'volapuk'), _C26B.format('German; a Volapük sentence', 'german 7, volapuk 5 (of 12)')),
    'Tapuqk_1896': (('volapuk', 'german', 'english', 'french'), _C26B.format('German; by page: Volapük 1-4, 11-12, German 5-6, English 7-8, French 9-10', 'volapuk 5, german 2, english 2, french 2 (of 11)')),
    'Vpaklub_Hannover_1890': (('german', 'volapuk'), _C26B.format('German (Fraktur) and Volapük (roman), parallel, each facing pair one printed number (C6.4.1 neighbour look; the editor 2026-12-03 17:3x: was «german», the Volapük count taken for a Fraktur misread)', 'volapuk 11, german 1 (of 12)')),
    'Moqjligheren af ett universalspraok': (('swedish',), _C26B.format('Swedish', 'swedish 10 (of 10)')),
    'Vpagased_jvabaqnik_1890_1': (('volapuk', 'german'), _C26B.format('German (Fraktur, left) and Volapük (right); C7a for the German', 'volapuk 8 (of 8)')),
    'Colling_Vortrag_BSB': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German; one Volapük and one English sentence', 'volapuk 7, german 1 (of 8)')),
    'Statuten des Vpaklub zenodik Loqstaqna_1888': (('german',), _C26B.format('German', 'german 8 (of 8)')),
    'Nurnberge_Presse_1884': (('german', 'volapuk'), _C26B.format('German', 'german 7, volapuk 1 (of 8)')),
    'Statuto del pakamaklub in Napoli_1890': (('italian', 'volapuk'), _C26B.format('Italian; Volapük names', 'italian 7, volapuk 1 (of 8)')),
    'Statuten_Graz': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German', 'german 5, volapuk 3 (of 8)')),
    'Statuten-Mannheim': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German', 'volapuk 3, german 3 (of 6)')),
    'Statuten_des_wissenschaftlichen': (('german',), _C26B.format('German', 'german 7 (of 7)')),
    'Iparraguirre_Lasam_in_Muqnchen': (('volapuk',), _C26B.format('Volapük; German glosses', 'volapuk 6 (of 6)')),
    'Statuten_Muqnchen': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German', 'german 5, volapuk 1 (of 6)')),
    'Ils_Referat_Friedrichshafen_1884': (('german', 'volapuk'), _C26B.format('German; Volapük cited', 'german 4, volapuk 3 (of 7)')),
    'Statuds_Urach': (('german',), _C26B.format('German', 'german 6, esperanto 1 (of 7)')),
    'Vpel_nedaqnik_1888_2': (('dutch',), _C26B.format('Dutch; Volapük cited', 'dutch 6 (of 6)')),
    'Statuds_Leipzig_1887': (('german',), _C26B.format('German', 'german 5 (of 5)')),
    'AmericanPhilosophicalSociety': (('english',), _C26B.format('English', 'english 5 (of 5)')),
    'Statuds_kluba_in_Leitmeritz': (('volapuk',), _C26B.format('Volapük', 'volapuk 5 (of 5)')),
    'Vpagased_Obhlidal_90-2': (('volapuk',), _C26B.format('Volapük', 'volapuk 4 (of 4)')),
    'Vpagased_Obhlidal_1886': (('volapuk',), _C26B.format('Volapük, the older spelling with the h-sign', 'volapuk 4 (of 4)')),
    'Hoja_Certificada_Iparraguirre': (('spanish',), _C26B.format('Spanish', 'spanish 4 (of 4)')),
    '159-5pVq_NtkWdDK7r': (('english',), _C26B.format('English', 'english 4 (of 4)')),
    'Finasek_vpakluba_Graz': (('volapuk',), _C26B.format('Volapük lists', 'volapuk 4 (of 4)')),
    'Erste Weltspracheversammlung_1884': (('german',), _C26B.format('German', 'german 4 (of 4)')),
    'Schleyer_Statuten': (('german',), _C26B.format('Fraktur: the Volapük count is the Fraktur misread (C7a); German', 'volapuk 4 (of 4)')),
    'Wolter_Statuten_1885': (('german', 'volapuk'), _C26B.format('German; «volapuk» cited', 'german 3, volapuk 1 (of 4)')),
    'Nuqns_1896': (('volapuk',), _C26B.format('Volapük', 'volapuk 2 (of 2)')),
    'Statuds_ela_Concordia': (('german', 'volapuk'), _C26B.format('German (a tie, 1 page each)', 'german 1, volapuk 1 (of 2)')),
    'Nunal_1889_N1': (('volapuk', 'italian'), _C26B.format('Volapük and Italian, parallel', 'volapuk 7, italian 1 (of 8)')),
    'Francisco-Valdomiro-Lorenz': (('portuguese',), _C26B.format("Portuguese (FEB's page, 1979)", 'portuguese 4 (of 4)')),
}
DECLARED.update(_C26B_DECL)
DECLARED_EXACT |= set(_C26B_DECL)
# cupel29, 2026-12-10 (the editor, on sources/cupel-batch-29/C5-PROPOSAL.md): 27 Esperanto (the eleven LK
# yearbooks among them), seven English, two French, *Laboro* Ido with Spanish; full-stem keys, all in DECLARED_EXACT
_C29 = "cupel29, C5.1a 2026-12-10 (the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-10-cupel29.md, -cupel29-b.md, -cupel29b.md: {}); {}; the editor 2026-12-10 10:4x: sources/cupel-batch-29/C5-PROPOSAL.md, approved"
_C29_DECL = {
    'waringhien-1887-kaj-la-sekvo': (('esperanto',), _C29.format('esperanto 299 (of 299)', 'as measured')),
    'kolker-vojagxo-en-esperantolando': (('esperanto',), _C29.format('esperanto 286, occidental 1 (of 287)', 'as measured')),
    'litova-stelo-2008-2': (('esperanto',), _C29.format('esperanto 34 (of 34)', 'as measured')),
    'litova-stelo-2008-3': (('esperanto',), _C29.format('esperanto 34 (of 34)', 'as measured')),
    'litova-stelo-2008-4': (('esperanto',), _C29.format('esperanto 35 (of 35)', 'as measured')),
    'degenkamp-esperanto-60-jara-1947': (('esperanto',), _C29.format('esperanto 46, catalan 1, english 1 (of 48)', 'as measured')),
    'geoghegan-aleut-language-1944': (('english',), _C29.format('english 166, esperanto 5 (of 171)', 'English; its Aleut forms have no word list and license nothing')),
    "Albert Saint-Martin _ militant d'avant-garde (1865-1947) _ -- Larivière, Claude , 1948- -- Collection Luttes ouvrières, Laval, Québec, tirage de -- isbn13 9782890350069 -- 103add48bf38fb9783171df34582675b -- Anna’s Archive": (('french',), _C29.format('french 273, esperanto 6, english 1 (of 280)', 'as measured')),
    'privat-rolland-bon-voisinage-1977': (('french',), _C29.format('french 216, esperanto 13, german 1, portuguese 1 (of 231)', 'French (stem renamed from «Bon voisinage _ [correspondance] _ …», RENAMES-2026-12-10.tsv); the Esperanto pages front matter and noise')),
    'Deligny_-_Mia_esperantista_vivo,_1943': (('esperanto',), _C29.format('esperanto 35 (of 35)', 'as measured')),
    'Edmond Privat A Forgotten Friend Of India -- P_ C_ Roy Chaudhury -- 1976 -- Navajivan Publishing House -- 514d0b4a94bacd9d080f411f7ff967f6 -- Anna’s Archive': (('english',), _C29.format('english 104, esperanto 4, portuguese 2, dutch 1 (of 111)', 'as measured')),
    'Esperanto-UEA_1917_n205-206_sep5-okt5': (('esperanto',), _C29.format('esperanto 20 (of 20)', 'as measured')),
    'Esperanto-UEA_1917_n207_nov5': (('esperanto',), _C29.format('esperanto 12 (of 12)', 'as measured')),
    'Esperanto-UEA_1918_n214_jun': (('esperanto',), _C29.format('esperanto 12 (of 12)', 'as measured')),
    'Esperanto-UEA_1918_n217-218_sep-okt': (('esperanto',), _C29.format('esperanto 20 (of 20)', 'as measured')),
    'Esperanto-UEA_1920_n236_apr': (('esperanto',), _C29.format('esperanto 20 (of 20)', 'as measured')),
    'LaGazeto_1987_n11_jun': (('esperanto',), _C29.format('esperanto 31 (of 31)', 'as measured')),
    'LiteraturaMondo_1923_n10_okt': (('esperanto',), _C29.format('esperanto 24 (of 24)', 'as measured')),
    'LiteraturaMondo_1931_n06_jun': (('esperanto',), _C29.format('esperanto 32 (of 32)', 'as measured')),
    'LiteraturaMondo_1932_n06_jun': (('esperanto',), _C29.format('esperanto 20 (of 20)', 'as measured')),
    'Marvels _ the life of Clarence Bicknell _ botanist, -- Lester, Valerie Browne, 1939- author -- Kibworth Beauchamp, 2018 -- Kibworth Beauchamp _ -- isbn13 9781789014945 -- 21f28c3726d18b653721c8d8cfabc416 -- Anna’s Archive': (('english',), _C29.format('english 222, esperanto 36 (of 258)', 'English; the Esperanto pages covers, plates, front matter and noise')),
    'Reign of terror _ the Budapest memoirs of Valdemar Langlet -- Langlet, Valdemar, 1872-1960; Translation of_ Langlet, -- Open Road Integrated Media, -- isbn13 9781620878095 -- 2110962e1a254eda1f54ffaeb69f224c -- Anna’s Archive': (('english',), _C29.format('english 207, esperanto 14 (of 221)', 'English; the Esperanto pages covers, plates, front matter and noise')),
    'The Clash of Loyalties -- Edmond Privat -- 1949 -- a3a755cef0ea7c822d0e172a30d5c0f5 -- Anna’s Archive': (('english',), _C29.format('english 91, esperanto 7, dutch 1 (of 99)', 'English; the Esperanto pages covers, plates, front matter and noise')),
    'fragmentsofautob00mosciala': (('english',), _C29.format('english 372, esperanto 11, italian 3 (of 386)', 'as measured')),
    'inbohemiawithdum00moscrich': (('english',), _C29.format('english 122, esperanto 22, french 2 (of 146)', 'English; the Esperanto pages covers, plates, front matter and noise')),
    '370128062-Laboro16': (('ido', 'spanish'), _C29.format('ido 14, spanish 5 (of 19)', 'Ido and Spanish in parallel columns: an Ido paper')),
    '370129393-Laboro19': (('ido', 'spanish'), _C29.format('ido 21, esperanto 3, spanish 2 (of 26)', 'Ido and Spanish in parallel columns: an Ido paper')),
    '1303708A_1-30': (('esperanto',), _C29.format('esperanto 20 (of 20)', 'as measured')),
    'ANNO_e4f_19260005': (('esperanto',), _C29.format('esperanto 30 (of 30)', 'as measured')),
    'ANNO_e4f_19270005': (('esperanto',), _C29.format('esperanto 31, portuguese 1 (of 32)', 'as measured')),
    'ANNO_e4f_19280005': (('esperanto',), _C29.format('esperanto 31, french 1 (of 32)', 'as measured')),
    'ANNO_e4f_19290005': (('esperanto',), _C29.format('esperanto 31 (of 31)', 'as measured')),
    'ANNO_e4f_19300005': (('esperanto',), _C29.format('esperanto 31 (of 31)', 'as measured')),
    'ANNO_e4f_19310005': (('esperanto',), _C29.format('esperanto 31 (of 31)', 'as measured')),
    'ANNO_e4f_19320005': (('esperanto',), _C29.format('esperanto 31 (of 31)', 'as measured')),
    'ANNO_e4f_19340005': (('esperanto',), _C29.format('esperanto 30 (of 30)', 'as measured')),
    'ANNO_e4f_19350005': (('esperanto',), _C29.format('esperanto 37, german 2, portuguese 1 (of 40)', 'as measured')),
    'ANNO_e4f_19380005': (('esperanto',), _C29.format('esperanto 43 (of 43)', 'as measured')),
}
DECLARED.update(_C29_DECL)
DECLARED_EXACT |= set(_C29_DECL)
# cupel30, 2026-12-10 (the editor, on sources/cupel-batch-30/C5-PROPOSAL.md): Literatura Foiro, 92 issues 1971-2025,
# all Esperanto; Russian cited in n-ro 251 (Żelazny's «голус», quoted titles); full-stem keys, all in DECLARED_EXACT
_C30 = "cupel30, C5.1a 2026-12-10 (the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-10-cupel30.md: {}); {}; the editor 2026-12-10 22:1x: sources/cupel-batch-30/C5-PROPOSAL.md, approved"
_C30_DECL = {
    'LF_1971_n006_apr': (('esperanto',), _C30.format('esperanto 19 (of 19)', 'as measured')),
    'LF_1971_n007-008_jun-aug': (('esperanto',), _C30.format('esperanto 30 (of 30)', 'as measured')),
    'LF_1976_n036_apr': (('esperanto',), _C30.format('esperanto 15 (of 15)', 'as measured')),
    'LF_1976_n037-038_jun-aug': (('esperanto',), _C30.format('esperanto 23 (of 23)', 'as measured')),
    'LF_1976_n040_dec': (('esperanto',), _C30.format('esperanto 15 (of 15)', 'as measured')),
    'LF_1977_n041_feb': (('esperanto',), _C30.format('esperanto 15 (of 15)', 'as measured')),
    'LF_1977_n043-044_jun-aug': (('esperanto',), _C30.format('esperanto 24 (of 24)', 'as measured')),
    'LF_1977_n046_dec': (('esperanto',), _C30.format('esperanto 19 (of 19)', 'as measured')),
    'LF_1978_n047_feb': (('esperanto',), _C30.format('esperanto 19 (of 19)', 'as measured')),
    'LF_1979_n054_apr': (('esperanto',), _C30.format('esperanto 27 (of 27)', 'as measured')),
    'LF_1979_n058_dec': (('esperanto',), _C30.format('esperanto 20 (of 20)', 'as measured')),
    'LF_1980_n059_feb': (('esperanto',), _C30.format('esperanto 27 (of 27)', 'as measured')),
    'LF_1980_n060_apr': (('esperanto',), _C30.format('esperanto 27 (of 27)', 'as measured')),
    'LF_1980_n062_aug': (('esperanto',), _C30.format('esperanto 25, italian 1 (of 26)', 'as measured')),
    'LF_1980_n064_dec': (('esperanto',), _C30.format('esperanto 27 (of 27)', 'as measured')),
    'LF_1982_n073_jun': (('esperanto',), _C30.format('esperanto 28 (of 28)', 'as measured')),
    'LF_1983_n077_feb': (('esperanto',), _C30.format('esperanto 27 (of 27)', 'as measured')),
    'LF_1986_n095_feb': (('esperanto',), _C30.format('esperanto 32 (of 32)', 'as measured')),
    'LF_1986_n097_jun': (('esperanto',), _C30.format('esperanto 32 (of 32)', 'as measured')),
    'LF_1988_n112_apr': (('esperanto',), _C30.format('esperanto 51 (of 51)', 'as measured')),
    'LF_1989_n121_okt': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_1990_n124_apr': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_1990_n125_jun': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_1993_n144_aug': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_1993_n146_dec': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_1994_n151_okt': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_1995_n153_feb': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_1996_n160_apr': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_1997_n166_apr': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_1998_n171_feb': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_1998_n175_okt': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_1999_n177_feb': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_1999_n179_jun': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_1999_n180_aug': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_2000_n183_feb': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2001_n190_apr': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_2002_n195_feb': (('esperanto',), _C30.format('esperanto 54, english 1 (of 55)', 'as measured')),
    'LF_2003_n203_jun': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2004_n208_apr': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_2004_n210_aug': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2005_n213_feb': (('esperanto',), _C30.format('esperanto 53 (of 53)', 'as measured')),
    'LF_2005_n214_apr': (('esperanto',), _C30.format('esperanto 54, portuguese 1 (of 55)', 'as measured')),
    'LF_2006_n223_okt': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2007_n225_feb': (('esperanto',), _C30.format('esperanto 54, french 1 (of 55)', 'as measured')),
    'LF_2007_n226_apr': (('esperanto',), _C30.format('esperanto 55, french 1 (of 56)', 'as measured')),
    'LF_2007_n227_jun': (('esperanto',), _C30.format('esperanto 55, french 1 (of 56)', 'as measured')),
    'LF_2007_n228_aug': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_2007_n229_okt': (('esperanto',), _C30.format('esperanto 55, french 1 (of 56)', 'as measured')),
    'LF_2007_n230_dec': (('esperanto',), _C30.format('esperanto 56 (of 56)', 'as measured')),
    'LF_2008_n231_feb': (('esperanto',), _C30.format('esperanto 55, ido 1 (of 56)', 'as measured')),
    'LF_2008_n233_jun': (('esperanto',), _C30.format('esperanto 54, spanish 1 (of 55)', 'as measured')),
    'LF_2009_n238_apr': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2009_n239_jun': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2009_n240_aug': (('esperanto',), _C30.format('esperanto 55, spanish 1 (of 56)', 'as measured')),
    'LF_2010_n245_jun': (('esperanto',), _C30.format('esperanto 55, latino-sine-flexione 1 (of 56)', 'as measured')),
    'LF_2010_n248_dec': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2011_n251_jun': (('esperanto', 'russian-cited'), _C30.format('esperanto 54 (of 54)', 'Russian quoted (titles and terms, p. 122), cited only')),
    'LF_2011_n252_aug': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2011_n254_dec': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2012_n255_feb': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2012_n257_jun': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2012_n258_aug': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2012_n260_dec': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2013_n265_okt': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2013_n266_dec': (('esperanto',), _C30.format('esperanto 53 (of 53)', 'as measured')),
    'LF_2014_n269_jun': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2015_n273_feb': (('esperanto',), _C30.format('esperanto 52, portuguese 2 (of 54)', 'as measured')),
    'LF_2015_n274_apr': (('esperanto',), _C30.format('esperanto 53, english 1 (of 54)', 'as measured')),
    'LF_2015_n276_aug': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2015_n277_okt': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2016_n279_feb': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2016_n283_okt': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2016_n284_dec': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2017_n286_apr': (('esperanto',), _C30.format('esperanto 53 (of 53)', 'as measured')),
    'LF_2017_n287_jun': (('esperanto',), _C30.format('esperanto 55 (of 55)', 'as measured')),
    'LF_2017_n288_aug': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2017_n290_dec': (('esperanto',), _C30.format('esperanto 54 (of 54)', 'as measured')),
    'LF_2018_n291_feb': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2018_n292_apr': (('esperanto',), _C30.format('esperanto 61 (of 61)', 'as measured')),
    'LF_2018_n293_jun': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2018_n294_aug': (('esperanto',), _C30.format('esperanto 61, ido 1 (of 62)', 'as measured')),
    'LF_2019_n299_jun': (('esperanto',), _C30.format('esperanto 63 (of 63)', 'as measured')),
    'LF_2019_n300_aug': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2020_n304_apr': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2020_n306_aug': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2021_n309_feb': (('esperanto',), _C30.format('esperanto 63 (of 63)', 'as measured')),
    'LF_2021_n311_jun': (('esperanto',), _C30.format('esperanto 62, portuguese 1 (of 63)', 'as measured')),
    'LF_2021_n314_dec': (('esperanto',), _C30.format('esperanto 63 (of 63)', 'as measured')),
    'LF_2022_n318_aug': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2024_n328_apr': (('esperanto',), _C30.format('esperanto 63 (of 63)', 'as measured')),
    'LF_2024_n331_okt': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
    'LF_2025_n336_aug': (('esperanto',), _C30.format('esperanto 62 (of 62)', 'as measured')),
}
DECLARED.update(_C30_DECL)
DECLARED_EXACT |= set(_C30_DECL)
# cupel31, 2026-12-12 (the editor 09:3x, on sources/cupel-batch-31/C5-PROPOSAL.md): the Hachette clippings of the
# ÖNB, 471 items, each JPG its own item (onb-hachette-<object>-<NNNN>). French by default, the exceptions below as read.
# C4 read every clipping with the Esperanto model, so the page count leaned towards Esperanto: the 26 Esperanto and Ido
# winners and the 13 Spanish and Portuguese winners were read by text readers (c5-look/RETURN-1.md, RETURN-2.md), and
# the one unreadable clipping (131AC8B2-0007, pasted aslant) by Ezri from its image. Full-stem keys, all in DECLARED_EXACT.
_C31 = ("cupel31, C5.1a 2026-12-12 (ocr/runs/OCR-PAGE-LANGUAGES-2026-12-12-cupel31.md) and the two text looks "
        "(sources/cupel-batch-31/c5-look/RETURN-1.md, RETURN-2.md): {}; the editor 2026-12-12 09:3x: "
        "sources/cupel-batch-31/C5-PROPOSAL.md, approved")
_C31_OBJECTS = {   # <object>: its clippings' numbers (sources/cupel-batch-31/ITEMS.txt)
    '117E3089': '0030 0032 0034 0035 0114', '117E30F7': '0145', '117E3881': '0027',
    '117E4174': '0016 0061 0094 0098 0099 0100 0109 0111 0112', '117E5942': '0148 0149', '11877BE3': '0055',
    '11877C4D': '0002 0033 0041 0048 0049 0051 0052 0053 0054 0059 0060 0061 0065 0067 0069 0070 0071 0072 0074 0078 '
                '0087 0097 0118 0145 0147 0148 0161 0186 0203 0216 0223',
    '11878210': '0109', '11878298': '0065 0066 0152',
    '11878625': '0005 0008 0009 0012 0019 0020 0025 0027 0029 0035 0056 0062 0066 0068 0127 0128 0183',
    '11878669': '0051', '11878E66': '0018 0083 0135 0154 0200', '11878F8B': '0090 0092',
    '118792BA': '0104 0118 0121 0124 0126 0128', '118793A4': '0029 0030',
    '13162BEF': '0011 0030 0032 0035 0037 0056 0097 0102 0107 0108 0109 0110 0112 0129 0130 0134 0141 0153 0161 0162 '
                '0194 0198 0201 0213 0217 0222',
    '13162D2D': '0045 0162', '131866F5': '0030 0032 0064 0079 0085 0088 0096', '13192704': '0028 0072 0076 0080',
    '131A4186': '0012 0049 0051 0130', '131A98CC': '0156 0189', '131A98EB': '0035 0188', '131AA535': '0042 0044',
    '131AA536': '0015 0032 0047 0049 0050 0053 0058 0061 0062 0066 0067 0072 0074 0078 0096 0115 0121 0147 0154 0155 '
                '0174 0177 0179 0181 0182 0188 0189 0191 0210 0215',
    '131AA537': '0013 0033 0058 0102 0166', '131ABBA7': '0004', '131ABBA9': '0060 0090',
    '131ABD0B': '0015 0032 0039 0044 0046 0047 0048 0050 0053 0054 0061 0062 0077 0087 0088 0096 0110 0111 0125 0138 '
                '0142 0144 0149 0162 0170 0176 0194 0202 0203',
    '131ABD84': '0054', '131ABE4A': '0003 0021 0049 0096',
    '131ABEB2': '0012 0058 0087 0105 0109 0111 0116 0124 0142 0144 0147 0149 0151 0166 0170 0179 0183 0184 0186 0187 '
                '0196 0221 0223 0240 0254 0258',
    '131AC87B': '0013 0132 0175 0180 0197', '131AC87C': '0018',
    '131AC87D': '0003 0005 0012 0020 0024 0035 0038 0051 0053 0055 0057 0069 0085 0099 0102 0105',
    '131AC8AF': '0035 0044 0054 0094 0158', '131AC8B0': '0100 0105 0145 0155 0156 0159 0252',
    '131AC8B1': '0017 0027 0038 0054 0103 0136 0175 0176 0180 0219 0225 0250 0254',
    '131AC8B2': '0007 0019 0022 0023 0029 0099 0100 0103 0128 0129 0131 0174 0182 0188 0206 0215 0230 0238 0246',
    '131ACA07': '0015 0050 0069 0084 0086 0093 0104 0140',
    '131ACACC': '0009 0012 0016 0039 0043 0044 0048 0056 0058 0070 0073 0078 0079 0087 0105 0107 0153 0161 0167',
    '131AD005': '0048 0100 0107 0200 0201 0202 0214 0215 0217 0224', '131AD45C': '0170',
    '131ADE8C': '0004 0013 0016 0119 0128 0142', '131ADE8D': '0003 0139 0147 0161 0162 0164 0176 0186 0199',
    '131ADE8E': '0097 0098 0103', '131ADE8F': '0110', '131ADE93': '0220', '131B0EAD': '0029',
    '131B169C': '0081 0089 0127', '131B16B6': '0131', '131B16B7': '0010', '131B1A2F': '0086',
    '131B2E99': '0022 0030 0037', '131B2EB6': '0020', '131B2EB7': '0004 0008', '131B2F41': '0079 0134',
    '131B2F4E': '0006 0008 0017 0055 0056',
    '131B300C': '0038 0039 0040 0046 0053 0067 0077 0080 0083 0085 0094 0096 0101 0107 0126 0161 0180 0189 0192',
    '131B300D': '0038', '131B3676': '0113 0117 0122 0125', '131B7F10': '0024', '131BA06A': '0095 0118',
    '131BAB0D': '0043 0083', '131BAB0E': '0018 0030 0037 0096 0101', '131BC749': '0002', '131BC943': '0094',
    '131BCBA3': '0043 0076 0105', '131BF3DC': '0004 0012 0024 0027 0030 0049 0052 0057 0082', '131BF48F': '0097',
    '131BF4B8': '0033 0037 0169 0170', '131C0457': '0038 0055 0058 0059 0092 0094 0153', '131C0459': '0073 0095',
    '131C4497': '0010', '131C544E': '0146', '131C544F': '0155', '131C6E70': '0004 0026', '131C6E71': '0045',
    '131C6E72': '0011 0016 0076', '131C90E0': '0144 0146 0174', '131C9E84': '0031 0120',
    '131CC8F4': '0018 0020 0022 0025 0038 0049 0059', '131CC8F6': '0141', '131CC8F8': '0028',
    '131CD1FE': '0114 0120 0122 0130', '131CD1FF': '0059', '131CD200': '0021', '131CD202': '0067 0129',
}
_C31_OTHER = [   # (languages, why, clippings <object>-<NNNN>): every clipping not here is French
    (('german',), 'German as read; Fraktur in the Swiss papers of 11877C4D (for C7a)',
     '117E3089-0114 11877C4D-0002 11877C4D-0041 11877C4D-0048 11877C4D-0049 11877C4D-0051 11877C4D-0052 11877C4D-0053 '
     '11877C4D-0054 11877C4D-0059 11877C4D-0060 11877C4D-0061 11877C4D-0065 11877C4D-0069 11877C4D-0071 11877C4D-0118 '
     '11878210-0109 11878625-0009 11878625-0025 131866F5-0030 131866F5-0032'),
    (('english',), 'English as read',
     '117E4174-0094 117E4174-0098 117E4174-0099 117E4174-0100 117E4174-0109 117E4174-0111 117E4174-0112 131866F5-0064 '
     '131ADE93-0220 131C544E-0146 131C90E0-0144 131C90E0-0146 131C90E0-0174 131CD1FE-0114 131CD1FE-0120 131CD1FE-0122'),
    (('english', 'esperanto'), "English, quoting Bourlet's letter on the Chinese Republic's language problem whole in "
     'Esperanto (28 February 1913)', '13162D2D-0162'),
    (('spanish',), 'Spanish as read',
     '118792BA-0104 118792BA-0118 118792BA-0121 118792BA-0124 118792BA-0126 118792BA-0128 131866F5-0085 131866F5-0096 '
     '11878298-0152'),
    (('portuguese',), 'Portuguese as read (also in PORTUGUESE_TITLES of ocr-accept.py)',
     '13162D2D-0045 13192704-0028 13192704-0072 13192704-0076'),
    (('portuguese', 'french'), 'Portuguese, with a long French quotation (also in PORTUGUESE_TITLES of ocr-accept.py)',
     '13192704-0080'),
    (('catalan',), 'Catalan as read (the Berne congress, 1913)', '131866F5-0088'),
    (('esperanto',), "Esperanto throughout (Bourlet's death, the Marseille group's outing, 1913)", '131C0459-0073'),
    (('esperanto', 'french'), "Méray's obituary and Boirac's speech in Esperanto, then a full French translation (1911)",
     '131B16B6-0131'),
]
_C31_DECL = {f'onb-hachette-{o}-{n}': (('french',), _C31.format('French, as the page winner or as read'))
             for o, ns in _C31_OBJECTS.items() for n in ns.split()}
for _langs, _why, _stems in _C31_OTHER:
    for _s in _stems.split():
        if f'onb-hachette-{_s}' not in _C31_DECL:
            raise SystemExit(f'cupel31 declaration: {_s} is not a clipping of the batch')
        _C31_DECL[f'onb-hachette-{_s}'] = (_langs, _C31.format(_why))
if len(_C31_DECL) != 471:
    raise SystemExit(f'cupel31 declaration: {len(_C31_DECL)} clippings, not 471')
DECLARED.update(_C31_DECL)
DECLARED_EXACT |= set(_C31_DECL)
# cupel32, 2026-12-14 (the editor 10:4x, on sources/cupel-batch-32/C5-PROPOSAL.md): the Jarlibroj of UEA 1920-1936
# and 1938 and of IEL 1937, 1939, 1945 and 1946-i (Lublin KUL copies); two prefixes, each matching the batch's items only.
_C32 = ("cupel32, C1 look 2026-12-13 (the UEA and IEL yearbooks); the page languages "
        "ocr/runs/OCR-PAGE-LANGUAGES-2026-12-14-cupel32.md: Esperanto, at least 95% of each item's pages ({}); "
        "the editor 2026-12-14 10:4x: sources/cupel-batch-32/C5-PROPOSAL.md, approved")
DECLARED.update({
    'UEA-Jarlibro-': (('esperanto',), _C32.format("18 items, UEA 1920-1936 and 1938")),
    'iel-jarlibro-': (('esperanto',), _C32.format("4 items, IEL 1937, 1939, 1945, 1946-i")),
})

# cupel33a, 2026-12-15 (the editor 13:3x, on sources/cupel-batch-33a/C5-PROPOSAL.md): UEA's Jarlibro part I,
# 1947-1952 and 1954-1964, and 1953 whole (Lublin KUL copies). Full-stem keys, also in DECLARED_EXACT, so that cupel 32's
# prefix `UEA-Jarlibro-` (and its provenance) does not declare them.
_C33A = ("cupel33a, C1 look 2026-12-15 (UEA's Jarlibro part I 1947-1964); the page languages "
         "ocr/runs/OCR-PAGE-LANGUAGES-2026-12-15-cupel33a.md: Esperanto, at least 95% of each item's pages; "
         "the editor 2026-12-15 13:3x: sources/cupel-batch-33a/C5-PROPOSAL.md, approved")
_C33A_STEMS = [f'UEA-Jarlibro-{y}-I' for y in (1947, 1948, 1949, 1950, 1951, 1952, 1954, 1955, 1956, 1957, 1958,
                                               1959, 1960, 1961, 1962, 1963, 1964)] + ['UEA-Jarlibro-1953']
DECLARED.update({s: (('esperanto',), _C33A) for s in _C33A_STEMS})
DECLARED_EXACT |= set(_C33A_STEMS)

# cupel33b, 2026-12-20 (the editor 14:38, on sources/cupel-batch-33b/C5-PROPOSAL.md): UEA's Jarlibro
# part II 1946-1964 and parts I and II 1965-1974 (Lublin KUL copies). Full-stem keys, also in DECLARED_EXACT, as for 33a.
_C33B = ("cupel33b, C1 look 2026-12-19 (UEA's Jarlibro, part II 1946-1964, parts I and II 1965-1974); the page languages "
         "ocr/runs/OCR-PAGE-LANGUAGES-2026-12-19-cupel33b.md: {}; "
         "the editor 2026-12-20 14:38: sources/cupel-batch-33b/C5-PROPOSAL.md, approved the C5 proposal of cupel batch 33b on 2026-12-20 and had its languages declared")
_C33B_STEMS = ([f'UEA-Jarlibro-{y}-II' for y in (1946, 1947, 1948, 1949, 1951, 1952, 1954, 1955, 1956, 1957, 1960, 1961,
                                                1962, 1964)]
               + [f'UEA-Jarlibro-{y}-{p}' for y in range(1965, 1975) for p in ('I', 'II')])
_C33B_DECL = {s: (('esperanto',), _C33B.format("Esperanto, no other language on 5% of the pages")) for s in _C33B_STEMS}
_C33B_DECL.update({
    'UEA-Jarlibro-1950-II': (('esperanto', 'english', 'french', 'german', 'spanish'),
                             _C33B.format("Esperanto; a nautical glossary in five languages, reading pages 30-38")),
    'UEA-Jarlibro-1958-II': (('esperanto', 'english', 'czech', 'french'),
                             _C33B.format("Esperanto; a cookery glossary in four languages, reading pages 107-164")),
    'UEA-Jarlibro-1959-II': (('esperanto', 'english', 'french', 'german'),
                             _C33B.format("Esperanto; a glossary of roads and bridges in four languages, reading pages 139-250")),
})
if len(_C33B_DECL) != 37:
    raise SystemExit(f'cupel33b declaration: {len(_C33B_DECL)} items, not 37')
DECLARED.update(_C33B_DECL)
DECLARED_EXACT |= set(_C33B_DECL)
# cupel34a, 2026-12-23 (the editor 18:26, on sources/cupel-batch-34/C5-PROPOSAL.md): the scans of 23 December,
# Norvega Esperantisto, the Franca Esperantisto covers and the web's parts. Full-stem keys, also in DECLARED_EXACT.
_C34A = ("cupel34a, C1 look 2026-12-23; the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-23-cupel34a.md; "
         "the editor 2026-12-23 18:26: sources/cupel-batch-34/C5-PROPOSAL.md, approved the languages in the C5 proposal of cupel batch 34 on 2026-12-23")
_C34A_DECL = {s: (('esperanto',), _C34A) for s in (
    'stevenson-steele-galerio-de-esperantistoj-en-australio-2022',
    'ross-esperanto-en-australio-1985',
    'norvega-esperantisto-1910-v2-n1',
    'norvega-esperantisto-1910-v2-n2',
    'norvega-esperantisto-1910-v2-n3',
    'norvega-esperantisto-1910-v2-n4',
    'norvega-esperantisto-1910-v2-n5',
    'norvega-esperantisto-1911-v3-n1',
    'norvega-esperantisto-1911-v3-n2',
    'norvega-esperantisto-1911-v3-n3-4',
    'norvega-esperantisto-1912-v4-n1',
    'norvega-esperantisto-1912-v4-n2',
    'norvega-esperantisto-1912-v4-n3',
    'norvega-esperantisto-1912-v4-n4',
    'norvega-esperantisto-1912-v4-n5',
    'norvega-esperantisto-1912-v4-n6',
    'norvega-esperantisto-1913-v5-n1',
    'norvega-esperantisto-1913-v5-n2',
    'norvega-esperantisto-1913-v5-n3',
    'norvega-esperantisto-1913-v5-n4',
    'norvega-esperantisto-1913-v5-n5-6',
    'norvega-esperantisto-1914-v6-n1',
    'norvega-esperantisto-1914-v6-n2',
    'norvega-esperantisto-1914-v6-n3',
    'norvega-esperantisto-1914-v6-n4',
    'norvega-esperantisto-1914-v6-n5-6',
    'norvega-esperantisto-1924-n1-2.part',
    'norvega-esperantisto-1933-n1.part',
    'norvega-esperantisto-1935-n10.part',
    'norvega-esperantisto-1936-n1.part',
    'norvega-esperantisto-1936-n10.part',
    'norvega-esperantisto-1936-n4.part',
    'norvega-esperantisto-1941-n1.part',
    'norvega-esperantisto-1941-n3.part',
    'norvega-esperantisto-1941-n6.part',
    'norvega-esperantisto-1942-n2.part',
    'norvega-esperantisto-1947-n3.part',
    'norvega-esperantisto-1951-n1.part',
    'norvega-esperantisto-1952-n10.part',
    'norvega-esperantisto-1952-n6.part',
    'norvega-esperantisto-1953-n6.part',
    'norvega-esperantisto-1953-n7.part',
    'norvega-esperantisto-1955-n7.part',
    'norvega-esperantisto-1955-n8.part',
    'norvega-esperantisto-1956-n7.part',
    'norvega-esperantisto-1958-n6.part',
    'norvega-esperantisto-1961-n1.part',
    'norvega-esperantisto-1961-n7.part',
    'norvega-esperantisto-1961-n8.part',
    'norvega-esperantisto-1961-n9-10.part',
    'norvega-esperantisto-1962-n5-6.part',
    'norvega-esperantisto-1962-n7.part',
    'norvega-esperantisto-1962-n8.part',
    'norvega-esperantisto-1963-n5-6.part',
    'norvega-esperantisto-1967-n7.part',
    'norvega-esperantisto-1968-n5-6.part',
    'norvega-esperantisto-1969-n1.part',
    'norvega-esperantisto-1969-n2.part',
    'norvega-esperantisto-1970-n3.part',
    'norvega-esperantisto-1981-n1.part',
    'norvega-esperantisto-1984-n4.part',
    'norvega-esperantisto-1991-n2.part',
    'norvega-esperantisto-1991-n3.part',
    'norvega-esperantisto-1996-n1.part',
    'norvega-esperantisto-1996-n2.part',
    'norvega-esperantisto-2008-n3.part',
    'norvega-esperantisto-2011-n1.part',
    'norvega-esperantisto-2014-n1.part',
    'norvega-esperantisto-2014-n2.part',
    'norvega-esperantisto-2014-n3.part',
    'norvega-esperantisto-2014-n4.part',
    'norvega-esperantisto-2015-n1.part',
    'norvega-esperantisto-2015-n4.part',
    'norvega-esperantisto-2015-n5.part',
    'norvega-esperantisto-2017-n3.part',
    'norvega-esperantisto-2023-n3.part',
    'norvega-esperantisto-2024-n1.part',
    'norvega-esperantisto-2025-n4.part',
)}
_C34A_DECL.update({
    'englert-hodler-pacisma-sinteno-2020': (('esperanto', 'french'), _C34A),
    'FrancaEsperantisto_1908_bpt6k1178873g.part': (('french', 'esperanto'), _C34A),
    'FrancaEsperantisto_1910_bpt6k1178874w.part': (('french', 'esperanto'), _C34A),
    'annales-societe-academique-nantes-1905-1906.part': (('french',), _C34A),
    'richardson-shamrocks-on-the-tanana-2009': (('english',), _C34A),
    'lloyd-esperanto-language-practically-considered-1904': (('english',), _C34A),
    'talmey-auxiliary-language-question-1938': (('english',), _C34A),
    'revista-de-ciencias-lima-1903-1904.part': (('spanish', 'esperanto'), _C34A),
    'revista-instituto-estudios-alicantinos-32-1981.part': (('spanish',), _C34A),
    'personalidad-obra-federico-villarreal.part': (('spanish',), _C34A),
    'wallon-esperanto-stenographie-1928': (('german',), _C34A),
    'hoen-1939-dertig-jaren-katholieke-esperanto-beweging-nederland': (('dutch',), _C34A),
    'genealogysk-jierboek-1957.part': (('dutch',), _C34A),
    'teosoficheskoe-obozrenie-1907-1908.part': (('russian', 'esperanto'), _C34A + '; Esperanto added on the word of the editor, to the question of 18:37: its Esperanto course (PDF 43-58, 68-82)'),
    'tolnamegyei-kozlony-1903-02-19-p3': (('hungarian',), _C34A),
})
if len(_C34A_DECL) != 93:
    raise SystemExit(f'cupel34a declaration: {len(_C34A_DECL)} items, not 93')
DECLARED.update(_C34A_DECL)
DECLARED_EXACT |= set(_C34A_DECL)
# two older texts let into cupel34a's gate (off OCR-NOT-CORPUS.tsv 2026-12-23; the dowse ruled in 2026-12-22)
_C34A2 = "cupel34a, 2026-12-23; the editor, to Miles's question of 18:36 ({})"
DECLARED.update({
    'hung': (('hungarian', 'ido'), _C34A2.format("the Hungarian-Ido dictionary of Csatkai and a co-author, 1932")),
    'Lo-328demo': (('esperanto',), _C34A2.format("La Ondo de Esperanto 328, a demo issue, 2026")),
})
DECLARED_EXACT |= {'hung', 'Lo-328demo'}
# cupel35, 2026-12-24: the twelve books of JEI and UEA scanned by the editor that day (the editor 14:32: the twelve in Esperanto, but
# Langlet in Swedish and Cart in French and Esperanto), and the four texts of JEI's CD (all Esperanto by the page languages).
_C35 = ("cupel35, C1 look 2026-12-24; the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-24-cupel35b.md; "
        "the editor 2026-12-24 14:32: ten in Esperanto, Langlet in Swedish, Cart in French and Esperanto")
_C35CD = "cupel35, C1 look 2026-12-24; the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-24-cupel35cd.md: 837 of 837 pages Esperanto"
_C35_DECL = {s: (('esperanto',), _C35) for s in (
    'ludovikito-la-franca-periodo',
    'ludovikito-leteroj-de-sebert',
    'ludovikito-kial-ludoviko-abdikis',
    'ludovikito-postrikolto-de-ludovikajhoj',
    'novobilsky-francisko-valdomiro-lorenz-2017',
    'banet-fornalowa-antoni-grabowski',
    'chippindale-pado-al-paradizo-2018',
    'hoen-emile-peltier',
    'glueck-el-la-klasika-periodo-1937',
    'szilagyi-paulo-lengyel-1988.part',
)}
_C35_DECL.update({
    'antoine-theophile-cart-1998': (('esperanto', 'french'), _C35),
    'emanuelsson-valdemar-langlet-1999': (('swedish',), _C35),
})
_C35_DECL.update({s: (('esperanto',), _C35CD) for s in (
    'ludovikito-1917-forpasis-nia-majstro',
    'ludovikito-carlo-bourlet-kaj-la-revuo',
    'ludovikito-dummilitaj-esperoj',
    'ludovikito-preparado-de-la-bulonja-kongreso',
)})
if len(_C35_DECL) != 16:
    raise SystemExit(f'cupel35 declaration: {len(_C35_DECL)} items, not 16')
DECLARED.update(_C35_DECL)
DECLARED_EXACT |= set(_C35_DECL)
# cupel36, 2026-12-25: five journals of 1907-1914 (the editor 2026-12-25 03:04: Miles settles the languages from the pages
# himself, all five Esperanto unless the pages say otherwise, telling him of anything odd). The pages say otherwise of two:
# La Stelo de l' Oriento 1908 prints English beside its Esperanto, Normanda Stelo is half in French. Prefix keys: whole runs.
_C36 = ("cupel36, C1 look 2026-12-25 and the page languages ocr/runs/OCR-PAGE-LANGUAGES-2026-12-25-cupel36.md ({}); "
        "the editor 2026-12-25 03:04: the languages settled from the pages by Miles")
DECLARED.update({
    "ANNO_e2w_": (("esperanto",), _C36.format("Kuracisto: Esperanto 389 of 389")),
    "ANNO_e3x_": (("esperanto",), _C36.format("Nova Sento: Esperanto on every page but one of 1912")),
    "ANNO_e3y_": (("esperanto",), _C36.format("Revuo de Esperanta Psikistaro: Esperanto 52 of 54")),
    "ANNO_e2y_": (("esperanto", "english"), _C36.format("La Stelo de l' Oriento: Esperanto 8 of 10, English 2; PDF 1-2 of 1908 in two columns, English and Esperanto")),
    "NormandaStelo_": (("esperanto", "french"), _C36.format("Normanda Stelo: Esperanto and French each on about half the pages, both as running text")),
})
# cupel37, 2026-12-25: Monnerot-Dumaine, Bortz, Forster, Gutiérrez Galván, Ionesov and four numbers of Cosmoglotta. Full-stem keys,
# also in DECLARED_EXACT.
_C37 = ("cupel37, C1 look 2026-12-25 ({}); the editor 2026-12-25 18:12: the languages confirmed as put to him, text by text")
_C37_DECL = {
    "monnerot-dumaine-precis-interlinguistique-1960": (("french",), _C37.format("French on 186 of 201 pages")),
    "bortz-revolution-within-the-revolution-2008": (("english",), _C37.format("English on 67 of 80 pages")),
    "content-hull_10060a": (("english",), _C37.format("Forster's thesis, a typescript in English")),
    "unam-tezo-TES01000027096": (("spanish",), _C37.format("Gutiérrez Galván's thesis, a typescript in Spanish")),
    "ionesov_esperanto_movado_centrazia_2025": (("russian", "esperanto"), _C37.format("Russian, with Esperanto names, titles and quotations")),
    **{f"cosmoglotta-ru-cg{n}-cg{n}": (("occidental",), _C37.format("Cosmoglotta, in Occidental")) for n in (291, 294, 295, 296)},
}
DECLARED.update(_C37_DECL)
DECLARED_EXACT |= set(_C37_DECL)



def declared_key(item):
    """The DECLARED key for an item: an exact-name key if the item is one, else the LONGEST matching prefix, or None."""
    if item in DECLARED_EXACT and item in DECLARED:
        return item
    return max((p for p in DECLARED if p not in DECLARED_EXACT and item.startswith(p)), key=len, default=None)


# THE DECLARED MAIN LANGUAGE LEADS BY RULING, over a gate that measured another (cupel19a C5.3, 2026-10-27): the gate, built
# after cupel18c's C5, read de Beaufront's Ido as Esperanto; scored against the Esperanto list its Ido would lose, with
# nothing gained for names.
MAIN_BY_RULING = {"beaufront.couturat.1914": "the editor 2026-10-27 20:0x: Ido and French on facing pages; the gate's «esperanto» is its Ido"}
# cupel26b C13 (2026-12-04): Jespersen's handwritten Ido card to Janotta, «esperanto, danish» from the gate on its OCR of
# the hand; declared «ido» from cupel26a's C1 look and the vision reading vr68. A ruling for this item, not a general flip
# (the 2026-10-14 rule stands: the eight Belga Sonorilo and Progreso items where the gate measured Ido keep its order).
MAIN_BY_RULING["karte-von-otto-jespersen-an-karl-janotta-1914-onb11339e48"] = (
    "the editor 2026-12-04 10:0x: a handwritten Ido card; the gate's «esperanto, danish» is its OCR of the hand")
RULED = {"StSl2017_XIV": (("arabic-script",), None,
                          "decided by the editor, 2026-10-04: the PDF text layer garbles a transliteration "
                          "font on 98 pages into shifted Latin and Arabic letters and digits — not Arabic"),
         "ondodeesperanto.": (("cyrillic-unspecified", "russian?", "cyrillic?", "cyrillic-cited"), "russian",
                              "decided by the editor, 2026-10-03"),
         "mondo": (("russian?", "cyrillic?", "cyrillic-unspecified"), None,
                   "decided by the editor, 2026-10-01"),
         "mondo1930-1931": (("occidental",), "novial", "the gate has no Novial model and reports Occidental (Novial «me/lo/vud/sal» against Occidental «yo/it/quel», 2026-10-10 17:4x); decided by the editor, 2026-10-10, confirmed that the language table say Novial for these three"),
         "mondo1932": (("occidental",), "novial", "the gate has no Novial model and reports Occidental (Novial «me/lo/vud/sal» against Occidental «yo/it/quel», 2026-10-10 17:4x); decided by the editor, 2026-10-10, confirmed that the language table say Novial for these three"),
         "reu-bofron-esenco-1906": (("esperanto",), None, "the declaration holds over the gate, whose «esperanto» is read on the Latin-script text alone of a Russian book (the cupel7-3 gate, 2026-10-10 22:2x); decided by the editor, 2026-10-10"),
         "reu-pola-adresaro-1909": (("polish",), None, "the declaration holds over the gate: Polish in names and addresses only (C1 look, 2026-10-10); decided by the editor, 2026-10-10"),
         "NOVIALISTE.": (("occidental",), "novial", "the gate has no Novial model and reports Occidental (Novial «me/lo/vud/sal» against Occidental «yo/it/quel», 2026-10-10 17:4x); decided by the editor, 2026-10-10, confirmed that the language table say Novial for these three")}
# cupel17 Before C0 (2026-10-20 21:5x): the rebuilt table added «esperanto» from the gate to four Russian cupel16 items; the editor kept them as confirmed
RULED.update({
    "beaufront.couturat.1914": (("esperanto",), None, "the editor 2026-10-27 20:0x: the gate's «esperanto» is the Ido of the facing pages (cupel19a C5.3)"),
})
RULED.update({
    "drezen_za_vseobshchim_yazykom_1928": (("esperanto",), None, "editor 2026-10-20 21:5x, on the language table rebuilt from the cupel16-6 gate: these four Russian items, signed 2026-10-20 13:35 on their Russian side, stay Russian only; the gate reads their few Latin-script titles as Esperanto"),
    "nov_bulgakov_vp": (("esperanto",), None, "editor 2026-10-20 21:5x, on the language table rebuilt from the cupel16-6 gate: these four Russian items, signed 2026-10-20 13:35 on their Russian side, stay Russian only; the gate reads their few Latin-script titles as Esperanto"),
    "nov_gruzintsev_vp": (("esperanto",), None, "editor 2026-10-20 21:5x, on the language table rebuilt from the cupel16-6 gate: these four Russian items, signed 2026-10-20 13:35 on their Russian side, stay Russian only; the gate reads their few Latin-script titles as Esperanto"),
    "nov_anonsy_knig_bika": (("esperanto", "estonian"), None, "editor 2026-10-20 21:5x, on the language table rebuilt from the cupel16-6 gate: these four Russian items, signed 2026-10-20 13:35 on their Russian side, stay Russian only; the gate reads their few Latin-script titles as Esperanto"),
    # cupel17 C7 (2026-10-23): the table rebuilt for the Lingua Internationale re-declaration added «russian» to Rondiranto
    "ANNO_e1v_": (("russian", "russian?"), None, "editor 2026-10-23, on the language table rebuilt after cupel17's chain: Rondiranto's pre-reform Bulgarian, read with the Russian model, gives Russian-list words on 8 of 12 pages (lex); it stays Esperanto and Bulgarian, the Bulgarian-only route"),
})
# cupel18c C5 (2026-10-26 22:2x): the Coulommiers volume's «esperanto» came from the gate and the look of 2026-09-26/10-03
# («French, with Esperanto examples»): the examples are Ido; the editor confirmed «french, ido» (on
# geniza/ocr/runs/CUPEL18C-C5-DECLARATIONS-PROPOSAL-2026-10-26.md)
RULED.update({
    "Louis Couturat_1868-1914": (("esperanto",), None, "editor 2026-10-26 22:2x («french, ido»): the look's «Esperanto examples» are Ido (no «estas», «kaj» in 28,220 words; «esas», «qua»)"),
})
# before cupel19b's C0 (2026-10-28): the Unua Oficiala Aldono's measured «russian» (10 words with Russian letters, from
# vr9's vision reading of its word list) is the declared cited Russian, not a language of running text
RULED.update({
    "oficiala_aldono_1a": (("russian",), "russian-cited", "the editor 2026-10-28 21:5x: Russian cited only (the roots' translations), the main language Esperanto"),
})
# before cupel20a's C0 (2026-10-31 13:2x): the table rebuilt from the cupel19c-9 gate changed the languages of 26 rows;
# the editor 13:2x (to Miles's proposal: Swedish
# kept for Dana Esperantisto 1909–10, the rest rejected; Estonian also fixed in the gate, tools/ocr-accept.py, failure map
# R88). The fifth folyo's «French» checked 13:2x: street names in the addresses only («Route du Chene», «Rue Beaurepaire»)
_WHY_ET = ("the editor 2026-10-31 13:2x, on the table rebuilt before cupel20a: «Estonian» from the gate's Hunspell judging "
           "(run sheet rule 25), not in the text; detection by the list only since (tools/ocr-accept.py, failure map R88)")
RULED.update({k: (("estonian",), None, _WHY_ET) for k in (
    "ANNO_e3b_19090061", "ANNO_e5a_19160107", "ANNO_e7a_19060001", "BultenoTEKS.1911.1", "BultenoTEKS.1912.4",
    "MezhdunarodnyjJazyk_19260615")})
RULED.update({
    "ONB_e6e_": (("czech", "estonian"), None, "the editor 2026-10-31 13:2x: Kroata Esperantisto is Esperanto and Croatian; "
                 "the gate's «Czech» is Croatian words in the Czech list, its «Estonian» the Hunspell judging (R88)"),
    "ANNO_e1x_19120062": (("danish", "czech"), None, "the editor 2026-10-31 13:2x: La Stelo de l' Feliĉo is Esperanto; the gate's Danish and Czech are noise"),
    "1316679C_iiif_1-14": (("french",), None, "the editor 2026-10-31 13:2x: French only in the addresses' street names (PDF 6: «Route du Chene», «Rue Beaurepaire»)"),
})
RULED.update({k: (("esperanto",), None, "the editor 2026-10-31 13:2x: Nuva adresaro dokumentizita is Ido; the gate's «Esperanto» is the entrants' «esperanto» among the languages they know, and Ido read as Esperanto")
              for k in ("13037E5E_iiif_1-14", "13038337_iiif_1-14", "130387FE_iiif_1-14", "130388DF_iiif_1-14")})
RULED["progres"] = (("esperanto",), None, "the editor 2026-10-31 13:2x: Progres is Idiom Neutral; the gate's «Esperanto» is the Idiom Neutral read as Esperanto")
RULED_EXACT = {"progres"}   # as DECLARED_EXACT: not progreso1 … progreso25
# cupel29 C5.3 (2026-12-10, the editor): the two Russian Volapük items of cupel 26b (stems garbled on disk, kept so)
RULED['Ð\x91Ð¸Ðº_Ð\x9eÑ\x82Ð·Ñ\x8bÐ²Ñ\x8b_Ñ\x80ÐµÑ\x84ÐµÑ\x80Ð°Ñ\x82'] = (("esperanto",), None, "the declaration holds over the gate, whose «esperanto» is read on the Latin-script OCR of a Russian text (the newer gate, OCR-GATE-2026-12-03-cupel26b-2, holding cupel 26b's items; their C1 note: «the Latin-script count reads the Cyrillic misread»); cupel29 C5.3, 2026-12-10: the editor 10:5x, to keeping Jespersen's order and striking the gate's Esperanto from these two")
RULED_EXACT.add('Ð\x91Ð¸Ðº_Ð\x9eÑ\x82Ð·Ñ\x8bÐ²Ñ\x8b_Ñ\x80ÐµÑ\x84ÐµÑ\x80Ð°Ñ\x82')
RULED['Ð\x9cÐµÐ¶Ð´Ñ\x83Ð½Ð°Ñ\x80Ð¾Ð´Ð½Ð°Ñ\x8f_Ð¼Ð¸Ñ\x81Ñ\x81Ð¸Ñ\x8f_Ð²Ð¾Ð»Ð°Ð¿Ñ\x8eÐºÐ°_1891'] = (("esperanto",), None, "the declaration holds over the gate, whose «esperanto» is read on the Latin-script OCR of a Russian text (the newer gate, OCR-GATE-2026-12-03-cupel26b-2, holding cupel 26b's items; their C1 note: «the Latin-script count reads the Cyrillic misread»); cupel29 C5.3, 2026-12-10: the editor 10:5x, to keeping Jespersen's order and striking the gate's Esperanto from these two")
RULED_EXACT.add('Ð\x9cÐµÐ¶Ð´Ñ\x83Ð½Ð°Ñ\x80Ð¾Ð´Ð½Ð°Ñ\x8f_Ð¼Ð¸Ñ\x81Ñ\x81Ð¸Ñ\x8f_Ð²Ð¾Ð»Ð°Ð¿Ñ\x8eÐºÐ°_1891')
NOT_A_LANGUAGE = re.compile(r"-(names|addresses|romanised|lacinka|show-through)$|^(not-stated|not-verifiable|latin-only|"
                            r"latin-unspecified|examples-several-languages|auxlang-.*|ipa|languages_seen)$")
ALIAS = {"occidental-interlingue": "occidental", "russian-name": None}


def norm(s):
    return re.sub(r"[^0-9a-zа-я]", "", s.lower())


def rows(path):
    return list(csv.DictReader((l for l in open(path, encoding="utf-8") if not l.startswith("#")), delimiter="\t"))


MAIN_CONFLICTS = []   # (item, the gate's first language, the declared main): Latin-script disagreements, for the editor


def compare(old, new, out):
    # --compare <old table> <new table> <report> (2026-10-28, run sheet «Before C0» and C5.3 (b): the draft table against
    # the live one, comment lines left out, as a box-free call in place of `diff <(grep -v '^#' …) <(…)`): every item
    # added, dropped or changed, with the columns that changed, before and after. Reads the two tables; writes <report>,
    # created new.
    if os.path.exists(out):
        sys.exit(f"exists: {out}")
    a, b = {r["item"]: r for r in rows(old)}, {r["item"]: r for r in rows(new)}
    lines = [f"# Language tables compared: {os.path.basename(old)} → {os.path.basename(new)}", ""]
    gone, added = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    changed = [k for k in sorted(set(a) & set(b)) if a[k] != b[k]]
    lines.append(f"{len(a)} → {len(b)} items; {len(added)} added, {len(gone)} dropped, {len(changed)} changed.")
    lines += ["", "## Added", ""] + [f"- {k}" for k in added]
    lines += ["", "## Dropped", ""] + [f"- {k}" for k in gone]
    lines += ["", "## Changed", ""]
    for k in changed:
        cols = [c for c in sorted(set(a[k]) | set(b[k])) if a[k].get(c) != b[k].get(c)]
        lines.append(f"- **{k}**: " + "; ".join(f"{c}: «{a[k].get(c, '')}» → «{b[k].get(c, '')}»" for c in cols))
    open(out, "x", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"{len(added)} added, {len(gone)} dropped, {len(changed)} changed → {out}")


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--compare":
        return compare(*sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("evidence"); ap.add_argument("looks", nargs="+", help="look-evidence TSVs (the harvest, then later looks)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"exists: {a.out}")
    ev = {r["item"]: r for r in rows(a.evidence)}
    byn = {norm(k): k for k in ev}
    s = importlib.util.spec_from_file_location("led", os.path.join(HERE, "ocr-absence-ledger.py"))
    led = importlib.util.module_from_spec(s); s.loader.exec_module(led)
    greek_ruled = {k for k, v in led.PRESENCE_ONLY_NAMED.items() if "Greek" in v}

    look = collections.defaultdict(lambda: collections.defaultdict(set))   # item → language → pages
    unmatched = collections.Counter()
    latin_only = collections.defaultdict(set)   # item → pages a look saw with NO non-Latin script (evidence of absence)
    for r in (x for f in a.looks for x in rows(f)):
        item = r["item"].strip()
        if item not in ev:
            item = byn.get(norm(item)) or next((k for n, k in byn.items() if norm(r["item"]) and n.startswith(norm(r["item"]))), None)
        if not item:
            unmatched[r["item"]] += 1; continue
        if "latin-only" in r["languages_seen"]:
            latin_only[item].add(r["pdf_page"])
        for lang in (x.strip() for x in r["languages_seen"].split(",")):
            lang = ALIAS.get(lang, lang)
            if lang and not NOT_A_LANGUAGE.search(lang):
                look[item][lang].add(r["pdf_page"])

    out = []
    MAIN_CONFLICTS.clear()
    n = lambda r, k: int(r.get(k) or 0)
    for item, r in sorted(ev.items()):
        L = collections.OrderedDict()   # language → [evidence]
        def add(lang, src):
            L.setdefault(lang, []).append(src)
        if r["primary"]:
            add(r["primary"], "gate")
        for x in filter(None, r["latin_seconds"].split(",")):
            add(x, "gate")
        for lang, pages in look[item].items():
            add(lang, f"look:{len(pages)}")
        # the LONGEST matching prefix only, as below (2026-10-27, cupel19a: «ANNO_e0y_1910» and «ANNO_e0y_19100061» both
        # matched file 61, and adding both in file order put the general key's German first)
        hit = declared_key(item)
        if hit:
            for x in DECLARED[hit][0]:
                add(x, f"declared:{DECLARED[hit][1]}")
        doubt, notes = [], []
        # A LATIN SECOND LANGUAGE FROM ANOTHER SCRIPT'S MISREADING (2026-12-17, CU20; the cupel runbook's «Before C0» step 3,
        # «Not built yet», the editor 2026-11-21: such a row refused at the stop until a guard is built). The gate scores
        # the item's Latin-script text, which on a page with Japanese, Georgian or Armenian blocks holds the Esperanto
        # model's reading of those blocks as Latin junk (Japana Esperantisto 1915.01: «polish», density 2.07). On an item
        # with such blocks (tools/ocr_second_scripts.py), a Latin-script second language whose only evidence is the gate
        # is not credited; a look, a declaration or a ruling still credits it. The main language is not touched.
        blk = sorted(set().union(*SS.pages(os.path.join(R_ROOT, item)).values())) if os.path.isdir(os.path.join(R_ROOT, item)) else []
        if blk:
            for lang in [x for x in L if x != r["primary"] and SCRIPT_OF.get(x.rstrip("?"), "latin") == "latin"
                         and all(e == "gate" for e in L[x])]:
                L.pop(lang)
                notes.append(f"«{lang}» from the gate alone not credited: the item has {', '.join(blk)} blocks, whose "
                             f"Latin misreading the gate scores (CU20)")
        cyr, lex = n(r, "auth_cyrillic"), n(r, "rus_lex_pages")
        cw, rw, bg, uk = (n(r, k) for k in ("auth_cyr_words", "auth_ru_letter_words", "auth_bg_words", "auth_uk_words"))
        cited = cw < CITED   # a few Cyrillic names or titles in an otherwise Latin text
        # WHICH Cyrillic language (step 3, 2026-10-03 19:0x), by letters in the authoritative readings: є ї ґ Ukrainian;
        # ъ inside a word and no ы э ё Bulgarian; ы э ё Russian. The word-list share does not separate them.
        if uk >= 5 or n(r, "ukr"):
            add("ukrainian", f"auth:{max(uk, n(r, 'ukr'))}")
            ukl_ = n(r, "auth_uk_list_permille")
            if ukl_ > n(r, "auth_ru_list_permille"):
                L["ukrainian"].append(f"list:{ukl_}‰")
        bgl, ukl, rul = (n(r, f"auth_{k}_list_permille") for k in ("bg", "uk", "ru"))
        if bg >= 2 and not rw:
            add("bulgarian", f"auth-words:{bg}")
            if bgl > rul:
                L["bulgarian"].append(f"list:{bgl}‰ (ru {rul}‰)")
            else:
                doubt.append(f"Bulgarian letters but the Bulgarian list does not confirm ({bgl}‰ vs ru {rul}‰)")
        if n(r, "bel"):
            add("belarusian", f"auth:{n(r, 'bel')}")
        other_cyr = any(k in L for k in ("ukrainian", "bulgarian", "belarusian"))
        # lex alone needs >= 5 pages: *Mondo* 1924 has 2 such pages and no Russian (editor 2026-10-01 00:44, «There IS no
        # Russian in Mondo, that was poor quality OCR»; ocr-absence-ledger.py FALSE_BISCRIPT)
        # Beside Bulgarian, Ukrainian or Belarusian, the Russian model's word counts are not evidence of Russian: their words
        # overlap the Russian list (*Rondiranto*, cupel17, 2026-10-23: pre-reform Bulgarian, Russian-list words on 8 of 12
        # pages). Russian there needs its own letters (rw); the editor 2026-10-23.
        if "russian" in L:
            pass                                          # a look saw it
        elif other_cyr and lex and not rw:
            notes.append(f"Russian-list words on {lex} page(s) of the Russian-model reading not counted: "
                         f"{', '.join(k for k in ('bulgarian', 'ukrainian', 'belarusian') if k in L)} shown, whose words overlap the Russian list")
        elif lex >= 5:
            add("russian", f"lex:{lex}")
        elif cyr and (rw or (lex and not other_cyr)):
            add("russian-cited" if cited else "russian", f"auth-words:{rw}" if rw else f"lex:{lex}")
        elif cyr and not other_cyr:
            if cited:
                add("cyrillic-cited", f"auth-words:{cw}")
            else:
                add("cyrillic?", f"auth-words:{cw}"); doubt.append("Cyrillic, language not shown by its letters")
        elif lex and not cyr:
            # the language look of 3 Oct (an internal record, 2026-10-03, not published): where a blind look saw the item's pages and
            # NO non-Latin script, Russian-list words on 1–4 pages are junk (Estonian Fraktur, Polish, Esperanto)
            if latin_only[item] and not any(SCRIPT_OF.get(x) == "cyrillic" for x in look[item]):
                notes.append(f"Russian-list words on {lex} page(s) are junk: a blind look saw pages "
                             f"{','.join(sorted(latin_only[item], key=int))} with no non-Latin script")
            else:
                add("russian?", f"lex:{lex}"); doubt.append("Russian-list words on 1–4 pages of a Russian-model reading only")
        if n(r, "srp_mkd"):
            if n(r, "srp_mkd") <= 2:       # the editor asked for details, 19:0x: Sokolova, *Studia Slavica* — Russian linguistics
                add("serbian-cited", f"auth:{n(r, 'srp_mkd')}")   # citing Serbian words, letters and a Belić title
            else:
                add("serbian-or-macedonian?", f"auth:{n(r, 'srp_mkd')}"); doubt.append("ђ ј љ њ ћ џ ѓ ќ ѕ on 3+ pages")
        for prefix, (frms, to, why) in RULED.items():
            if item.startswith(prefix) and (prefix not in RULED_EXACT or item == prefix):
                for frm in frms:
                    if frm in L:
                        if to and to not in L:   # a rename keeps the language's place (2026-10-10: Mondo 1932's
                            # «occidental» → «novial» had moved to the end, making English its first language)
                            L = collections.OrderedDict((to if k == frm else k, (v + [f"ruling:{why}"] if k == frm else v))
                                                        for k, v in L.items())
                            continue
                        ev_ = L.pop(frm)
                        if to:
                            L.setdefault(to, []).extend(ev_ + [f"ruling:{why}"])
                        else:
                            notes.append(f"{frm} dropped by ruling: {why}")
                if to in L or not to:
                    doubt[:] = [d for d in doubt if not d.startswith(("Russian-list", "Cyrillic"))]
        if n(r, "auth_greek"):
            add("greek", f"auth:{n(r, 'auth_greek')}")
        if n(r, "auth_greek_polytonic"):
            add("greek-polytonic", f"auth:{n(r, 'auth_greek_polytonic')}")
        if item in greek_ruled:
            add("greek", "ruling")
        for k in ("georgian", "armenian"):
            if n(r, f"auth_{k}"):
                add(k, f"auth:{n(r, f'auth_{k}')}")
            if r["kathye_mask"]:
                add(k, "mask")
        if n(r, "auth_hebrew"):
            # the editor judged on 2026-10-03 19:0x that Hebrew script is likely Hebrew, but was not sure
            add("hebrew", f"auth:{n(r, 'auth_hebrew')}"); add("hebrew", "ruling:likely")
            notes.append("Hebrew per decided by the editor; Posta Mundi 20 p. 7 reads as Ido in Hebrew letters, "
                         "HV-13032018 p. 34 also prints Yiddish")
        # OTHER SCRIPTS, BY NEGOTIATION (the editor ruled on 2026-10-04 03:0x that other scripts are settled by negotiation:
        # Japanese, Arabic, Chinese and Greek are all possible, other Asian scripts unlikely but not ruled out; RUNBOOK.md C6.5): the
        # table records them so they can be put to the editor; running text (not cited) is flagged DOUBT for that.
        for col, lang in (("auth_arabic", "arabic-script"), ("auth_kana", "japanese"), ("auth_han", "chinese-script"),
                          ("auth_hangul", "korean"), ("auth_other_script", "other-script")):
            if n(r, col) and not (lang == "chinese-script" and n(r, "auth_kana")):   # han beside kana is Japanese
                add(lang, f"auth:{n(r, col)}")
        # the rulings again, for the entries just added (a ruling that DROPS a script, e.g. Studia Slavica's fake Arabic)
        for prefix, (frms, to, why) in RULED.items():
            if item.startswith(prefix) and to is None and (prefix not in RULED_EXACT or item == prefix):
                for frm in frms:
                    if frm in L:
                        L.pop(frm); notes.append(f"{frm} dropped by ruling: {why}")
        # CITED, EVERY SCRIPT (approved by the editor 2026-10-03 19:5x, after the editor asked what BK-I-2015 is, why it has
        # Greek in it, and where the Japanese came from): Pabst's *Berlina Komentario* cites Greek etymons of the affixes
        # on 3–4 of 392 pages; *Ruslanda Esperantisto* 1910.1 prints one Japanese line in an advert. A script on < CITED_SHARE
        # of the item's pages, or seen by a look on one page with no reading of it, is CITED — unless a ruling, the mask
        # or a declaration stands behind it (the editor's judgement that Hebrew is likely names the language, not its extent).
        npg = max(n(r, "pages"), 1)
        for lang in list(L):
            base = lang.rstrip("?")
            scr = SCRIPT_OF.get(base)
            if scr in (None, "latin") or base.endswith("-cited") or base == "cyrillic-unspecified":
                continue
            ev_ = L[lang]
            if any(e.startswith(("mask", "declared")) or (e.startswith("ruling:") and "likely" not in e) for e in ev_):
                continue
            lp = max([int(e.split(":")[1]) for e in ev_ if re.fullmatch(r"look:\d+", e)] or [0])
            ap = (n(r, "auth_greek") + n(r, "auth_greek_polytonic") if scr == "greek" else
                  n(r, f"auth_{scr}") if scr in ("georgian", "armenian", "hebrew") else
                  max(n(r, "auth_kana"), n(r, "auth_han")) if scr == "japanese" else
                  n(r, {"arabic": "auth_arabic", "han": "auth_han", "hangul": "auth_hangul",
                        "other": "auth_other_script"}.get(scr, "")) if scr in ("arabic", "han", "hangul", "other") else 0)
            if scr == "cyrillic":          # Cyrillic keeps its own word rule above; here only the one-page look sighting
                if base == "russian":      # of a language with no reading behind it (*Ruslanda* 1906.8: one Ukrainian title)
                    continue
                # 21:2x: judged by PAGE SHARE like the other scripts (was: only a one-page look sighting, and Bulgarian was
                # looked up in the wrong column, srp_mkd, so it came out «cited» by accident). Pages that show the
                # language: its marker letters (ukr, bel), or for Bulgarian the pages with Cyrillic at all.
                ap = n(r, {"ukrainian": "ukr", "belarusian": "bel", "bulgarian": "auth_cyrillic"}.get(base, "srp_mkd"))
                cited_ = max(lp, ap) / npg < CITED_SHARE or (not ap and lp <= 1)
                label = f"share:{max(lp, ap)}/{npg}pp"
            elif ap:
                # the editor ruled on 2026-10-04 03:3x (Q1) that these are citations, the bar being the greater of 5% or 5 words: a script
                # with authoritative readings is CITED when its distinct words are fewer than the greater of 5% of the item's
                # distinct words, or 5 (short items cite a few names: IpI 130's Japanese, Posta Mundi 8's Chinese, 38's Telugu)
                col = {"greek": ("auth_greek_words",), "japanese": ("auth_kana_words", "auth_han_words"),
                       "han": ("auth_han_words",), "hangul": ("auth_hangul_words",), "other": ("auth_other_script_words",)
                       }.get(scr, (f"auth_{scr}_words",))
                words = sum(n(r, k) for k in col)
                cited_ = words < max(CITED_SHARE * n(r, "auth_all_words"), 5)
                label = f"words:{words}/{n(r, 'auth_all_words')}"
            else:   # seen by a look only: by page share, as before
                cited_ = lp / npg < CITED_SHARE or lp <= 1
                label = f"share:{lp}/{npg}pp"
            if cited_:
                L[f"{base}-cited"] = L.pop(lang) + [label]
                doubt[:] = [d for d in doubt if "Hebrew" not in d] if base == "hebrew" else doubt
                notes[:] = [x for x in notes if not x.startswith("Hebrew per")] if base == "hebrew" else notes
        for x in ("arabic-script", "japanese", "chinese-script", "korean", "other-script"):
            if x in L and not any(e.startswith(("ruling:", "declared:")) for e in L[x]):
                doubt.append(f"{x} as running text: by negotiation with the editor (cupel runbook C6.5)")
        if "cyrillic-unspecified" in L and not any(SCRIPT_OF.get(x.rstrip("?")) == "cyrillic" and x != "cyrillic-unspecified" for x in L):
            doubt.append("Cyrillic seen in a look, language not named")
        # THE DECLARED MAIN LANGUAGE, IN A NON-LATIN SCRIPT, LEADS (2026-10-14, the fix approved by the editor): the gate scores
        # Latin-script text only (mostly-Cyrillic pages skipped), so its «primary» for a Russian-main item comes from the
        # item's few Latin bits (Belousov 1975 and 1985, Informilo 1926–27: «esperanto» put ahead of the declared Russian).
        # Where the declared main is a Latin-script language and the gate disagrees (La Belga Sonorilo's Ido years:
        # declared esperanto, the gate ido), the gate MEASURED, so its order stands and the row is listed for the editor.
        decl = DECLARED[declared_key(item)][0] if declared_key(item) else None
        dmain = next((x for x in decl if not x.endswith("-cited")), None) if decl else None
        # Nor where the gate has no model for the declared main (Lingua Internationale, re-declared 2026-10-23 on the
        # editor's: Latino sine flexione, which the gate cannot report, so it said French).
        if dmain and dmain in L and next(iter(L)) != dmain:
            if SCRIPT_OF.get(dmain, "latin") != "latin":
                L.move_to_end(dmain, last=False)
                notes.append(f"the declared main language ({dmain}) leads: the gate cannot judge a {SCRIPT_OF[dmain]}-script item")
            elif dmain in ("latino-sine-flexione",):
                L.move_to_end(dmain, last=False)
                notes.append(f"the declared main language ({dmain}) leads: the gate has no model for it")
            elif any(item.startswith(p) for p in MAIN_BY_RULING):
                L.move_to_end(dmain, last=False)
                notes.append(f"the declared main language ({dmain}) leads by the editor's ruling: {MAIN_BY_RULING[next(p for p in MAIN_BY_RULING if item.startswith(p))]}")
            else:
                MAIN_CONFLICTS.append((item, next(iter(L)), dmain))
        langs = [x for x in L if x != "cyrillic-unspecified" or len([y for y in L if SCRIPT_OF.get(y.rstrip('?')) == 'cyrillic']) == 1]
        scripts = sorted({SCRIPT_OF.get(x.rstrip("?"), SCRIPT_OF.get(x.rstrip("?").removesuffix("-cited"), "latin"))
                          for x in langs})   # a cited script is still PRINTED: it stays in the scripts column
        flags = []
        licensed = [x for x in langs if SCRIPT_OF.get(x.rstrip("?")) == "cyrillic" and not x.endswith("-cited")]
        if n(r, "rus_read_pages") and not licensed:
            flags.append(f"RUS-READ-NO-RUSSIAN ({n(r, 'rus_read_pages')} pages read"
                         + (", Cyrillic cited only)" if "cyrillic" in scripts else ")"))
        if doubt:
            flags.append("DOUBT: " + "; ".join(doubt))
        if notes:
            flags.append("NOTE: " + "; ".join(notes))
        out.append([item, ",".join(langs), ",".join(scripts),
                    "; ".join(f"{k}[{','.join(v)}]" for k, v in L.items()), " | ".join(flags)])

    with open(a.out, "w", encoding="utf-8") as o:
        o.write(f"# GENERATED by tools/ocr-text-languages-table.py from {os.path.basename(a.evidence)} + "
                f"{' + '.join(os.path.basename(f) for f in a.looks)} + the editor's rulings. THE FILTER: no pass reads a text with a language's "
                f"model, writes its search file, or labels it bi-script in it, unless this table lists that language.\n")
        o.write("item\tlanguages\tscripts\tevidence\tflags\n")
        for x in out:
            o.write("\t".join(x) + "\n")
    c = collections.Counter(s for x in out for s in x[2].split(","))
    print(f"{len(out)} items → {a.out}; scripts: {dict(c)}")
    if MAIN_CONFLICTS:
        print(f"declared main overruled by the gate (Latin script; for the editor): {len(MAIN_CONFLICTS)}")
        for it, g, d in MAIN_CONFLICTS:
            print(f"  {it}: gate {g}, declared {d}")
    print(f"RUS-READ-NO-RUSSIAN {sum('RUS-READ-NO-RUSSIAN' in x[4] for x in out)}; DOUBT {sum('DOUBT' in x[4] for x in out)}")
    if unmatched:
        print(f"look rows not matched to an item ({sum(unmatched.values())}): {dict(unmatched)}")


if __name__ == "__main__":
    main()
