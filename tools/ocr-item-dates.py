#!/usr/bin/env python3
r"""ocr-item-dates — when each book was written or published, and so its kind (PRIMARY / SECONDARY), with the evidence.

    tools/ocr-item-dates.py --out geniza/ocr/runs/OCR-ITEM-DATES.tsv

WHY (2026-10-09: the editor ruled that anything written before 1914 is primary, that being the actual distinction; that
Zakrzewski is an exception, secondary by genre, and that this exception before 1914 be applied very explicitly; that
dating is crucial for the dowse; and that the date must therefore be findable). One row per item of the item table that is not a
periodical, and per periodical row with no year of its own (the rest are dated by their issues). `tools/ocr-item-table.py` reads this file into its `written` and
`kind` columns, so the date is found where every other fact about a file is.

HOW, strongest evidence first; the first that gives a year wins:
  ruled      a year or kind ruled by the editor (RULED below, quoted)
  table      the item table's own `year` (from the file name or a check)
  name       a year in the file name
  imprint    a year on the first 4 or the last PDF page on a line with an imprint word (©, Copyright, ISBN, eldonis,
             eldonejo, presejo, Verlag, Druck, Imprimerie …; not a city alone): the LATEST such year
  page       a year alone on a title page line (first 4 PDF pages): the latest. For both, a library's cover sheet
             withdrawn from the readings (2026-11-03) is read from the store, `ocr_withdrawn.library_texts()` (the
             editor 2026-11-04: the library pages stay out of the data, their metadata is retained)
  none       nothing found: for a look
A part of a work filed in pieces (ENCYCL_ / ANTOL_ / COUVERTURE parts) takes the year its parts agree on.
KIND: written before 1887 → SECONDARY (the floor, 2026-10-18; in this tool since 2026-11-03), 1887 to 1914 → PRIMARY,
1915 or later → SECONDARY, except where RULED names it (1914 INCLUSIVE, the
editor 2026-10-10 18:1x, geniza/QUEUE.md; it was the years before 1914). WRITTEN, not published,
decides (the editor 2026-10-09 14:1x; no separate ruling).
For Idists the cutoff is 1931, the relaunch of Progreso (the editor 14:1x): NOT YET
applied. A year found is a year of
PUBLICATION; a later edition of earlier writing (letters, documents, records) is flagged «documents?» for a ruling,
since the rule is the date of WRITING.
WRITE-SET: --out only, refused if it exists (choose a new name; the item table reads the newest).
"""
import os, re, sys, glob, argparse, importlib.util, collections, csv
import ocr_withdrawn as WD   # the withdrawn library pages' metadata (2026-11-04)

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
G = os.path.join(HERE, "..", "published", "heterophony-resources", "geniza")
def _mod(n, p):
    s = importlib.util.spec_from_file_location(n, os.path.join(HERE, p)); m = importlib.util.module_from_spec(s)
    a = sys.argv; sys.argv = [a[0]]; s.loader.exec_module(m); sys.argv = a; return m

RULED = {   # item → (year or None, kind or None, the ruling)
    # 2026-11-15, cupel24a C10, dates fixed (Miles; the kind left to the date rule): a number at the head of the file name
    # read as the year (1880, 1881, 1996), and items with no year parsed, each year read from its masthead or imprint
    # (scratch c10-years.py: the years printed on the first three pages)
    "1880_Nova_sento_1910_n.009": (1910, None, "Nova sento, Bilbao, no. 9, March 1910 (the masthead); «1880» the file's number"),
    "1881_Nova_sento_1910_n.017": (1910, None, "Nova sento, Bilbao, no. 17, 1910 (the masthead); «1881» the file's number"),
    "1996_Moderna_Humoro_1911_n.01": (1911, None, "Moderna Humoro no. 1, 1911 (the masthead); «1996» the file's number"),
    "6144_BarcelonaStelo01": (1912, None, "Bulteno de Barcelona Stelo, Jaro 1, no. 1, June 1912 (the masthead)"),
    "6145_BarcelonaStelo02": (1912, None, "Bulteno de Barcelona Stelo, Jaro 1, July 1912 (the masthead)"),
    "6147_BarcelonaStelo04": (1912, None, "Bulteno de Barcelona Stelo, October 1912, no. 4 (the masthead)"),
    "6148_BarcelonaStelo05": (1912, None, "Bulteno de Barcelona Stelo, November 1912, no. 5 (the masthead)"),
    "6149_BarcelonaStelo06": (1912, None, "Bulteno de Barcelona Stelo, December 1912, no. 6 (the masthead)"),
    "6150_BarcelonaStelo07": (1913, None, "Bulteno de Barcelona Stelo, Jaro II, January 1913, no. 7 (the masthead)"),
    "6151_BarcelonaStelo08": (1913, None, "Bulteno de Barcelona Stelo, Jaro II, February 1913, no. 8 (the masthead, its year not read: Jaro II = 1913)"),
    "6152_BarcelonaStelo09": (1913, None, "Bulteno de Barcelona Stelo, Jaro II, no. 9 (Jaro II = 1913)"),
    "6153_BarcelonaStelo10": (1913, None, "Bulteno de Barcelona Stelo, March 1913, no. 10 (the masthead)"),
    "6154_BarcelonaStelo11": (1913, None, "Bulteno de Barcelona Stelo, June–July 1913, no. 11 (the masthead)"),
    "6155_BarcelonaStelo12": (1913, None, "Bulteno de Barcelona Stelo, Jaro II, no. 12, 1913 (the masthead)"),
    "6156_BarcelonaStelo13": (1913, None, "Bulteno de Barcelona Stelo, Jaro II, no. 13, 1913 (the masthead)"),
    "6157_BarcelonaStelo14": (1913, None, "Bulteno de Barcelona Stelo, Jaro II, no. 14, 1913 (the masthead)"),
    "6166_BarcelonaStelo15": (1914, None, "Bulteno de Barcelona Stelo, Jaro III, no. 15 (Jaro III = 1914)"),
    "6167_BarcelonaStelo17": (1914, None, "Bulteno de Barcelona Stelo, Jaro III, no. 17, 1914 (the masthead)"),
    "item-1321": (1903, None, "L'Esperantista (Itala Societo), Jaro 2, October–November 1903, no. 1 (the masthead)"),
    "item-1323": (1904, None, "L'Esperantista (Itala Societo), 1904 (the masthead)"),
    "item-1325": (1904, None, "L'Esperantista (Itala Societo), 1904 (its pages)"),
    "item-1327": (1904, None, "L'Esperantista (Itala Societo), Jaro 2, June–July 1904 (the masthead)"),
    "item-1344": (1911, None, "Itala Esperantisto, Anno II, December («1811», misread) 1911, no. 8 (9) (the masthead)"),
    "item-1345": (1911, None, "the VI-a Jaro, October 1911, no. 10-a (60-a) (the masthead)"),
    "item-1354": (1913, None, "Itala Esperantisto, Anno III, January–February 1913, no. 1-2 (19-20) (the masthead)"),
    "item-1357": (1913, None, "Itala Esperantisto, August–November 1913, no. 8-9 (26-27) (the masthead, partly misread)"),
    "item-1360": (1914, None, "Itala Esperantisto, March 1914 (the masthead)"),
    "item-1361": (1914, None, "Itala Esperantisto, Jaro IV, April–May 1914, no. 4-5 (the masthead)"),
    "item-1363": (1914, None, "Itala Esperantisto, July 1914, no. 7 (36) (the masthead)"),
    "item-1375": (1909, None, "Notizie esperantiste, February 1909, no. 3 (the masthead)"),
    "item-1376": (1909, None, "Notizie esperantiste, April 1909, no. 4 (the masthead)"),
    # 2026-11-15, cupel24a C10: four Bitoteko items with no legible year, each inside a 1903–1914 run: PRIMARY ruled (the
    # editor 15:3x, on ocr/runs/CUPEL-BATCH-24a-SCOPE-PROPOSAL-2026-11-15.md § 5.1)
    # The four below: no legible year on the scan, PRIMARY ruled (the editor 2026-11-15 15:3x); the year
    # added 2026-11-15 20:5x from the Bitoteko item page saved with each PDF (sources/web-2026-11-11-bitoteko/<folder>/item-NNNN.html)
    "item-1322": (1903, "PRIMARY", "L'Esperantista (Itala Societo), Jaro 2, no. 2, December 1903 (the Bitoteko record); PRIMARY ruled (the editor 2026-11-15 15:3x)"),
    "item-1356": (1913, "PRIMARY", "Itala Esperantisto, anno 3, no. 4 (the Bitoteko record; anno 3 is 1913, as item-1354, anno 3 nos. 1–2, ruled 1913); PRIMARY ruled (the editor 2026-11-15 15:3x)"),
    "item-1364": (1914, "PRIMARY", "Itala Esperantisto, anno 4, no. 8 (the Bitoteko record; anno 4 is 1914, as items 1360, 1361, 1363, ruled 1914); PRIMARY ruled (the editor 2026-11-15 15:3x)"),
    "item-1374": (1908, "PRIMARY", "Notizie esperantiste, no. 1, December 1908 (the Bitoteko record; BPEAPE 10208: Dec 1908–Nov 1909); PRIMARY ruled (the editor 2026-11-15 15:3x)"),
    "item-1349": (1912, None, "Itala Esperantisto, Anno II, February–March («1977», misread) no. 5-6 (11-12): Anno II no. 8 is December 1911"),
    "item-1365": (1915, None, "Itala Esperantisto, Jaro V, April (the masthead; Jaro IV = 1914)"),
    "Por Francujo, per Esperanto": (1915, None, "Pour la France, par l'Espéranto / Por Francujo, per Esperanto, the war-time issue: 1915 on its pages"),
    "japanchristian30unknuoft": (1932, None, "The Japan Christian Year-Book, its 30th volume (1932)"),
    # 2026-11-15 23:3x, born-digital (signed by the editor 22:5x): Internet Archive's OCR text of the book
    "vocabularyofmala00gerrrich": (1905, None, "P. N. Gerrard, A Vocabulary of Malay Medical Terms, Singapore: Kelly & Walsh, 1905 (the title page and the colophon)"),
    "Japan_Times_Weekly_Edition.part": (1913, None, "The Japan Times, Saturday 1 February 1913 (the running head)"),
    "The_Gospel_in_All_Lands.part": (1890, None, "The Gospel in All Lands, 1890 (its pages)"),
    "bolak.part": (1901, None, "Léon Bollack, Méthode et vocabulaire de la langue bleue (Paris, 1901), the list of adherents bound in it: the imprint 1901 (PDF 377 of the Google Books copy yr-bTnHwOB8C); the ÖNB record https://search.onb.ac.at/primo-explore/fulldisplay?docid=ONB_alma21362792040003338&context=L&vid=ONB&lang=de_DE (the editor 2026-11-15 15:1x)"),
    # 2026-11-11, dates fixed (Miles): the text heading read a member's number as a year (1806, 1943); the bulletin's year
    # by the pages' own dates, as its signed siglum ICAEA records («∴ 1898»; the Frau Schäffer entry, «bis 1. December 1898»)
    "icaea-p185": (1898, None, "Icaea p. 185: the pages' dates (SIGLA.tsv ICAEA, «∴ 1898»)"),
    "icaea-p210": (1898, None, "Icaea p. 210: the pages' dates (SIGLA.tsv ICAEA, «∴ 1898»)"),
    # 2026-11-03, a date fixed, not a kind ruled (Miles, found when the floor of 1887 came in: the text's first line had
    # given 1870, which the floor would have made SECONDARY): the issue's own date, in its name; the kind follows the rule
    "daily-witness-1906-05-04": (1906, None, "the issue of 4 May 1906, its date in its name (the text's first line gave «1870»)"),
    "medikokontrevole": (1926, None, "Jules Gross's Ido translation of Molière, imprint Saint-Dié 1926 (PDF p. 1; «1622», Molière's birth, had been taken as the year written)"),
    # 2026-10-26 21:5x, born-digital items: Esperanta Stelo (signed 21:5x, ruled by the editor),
    # dated by its masthead («Nº 1ª · 31 JANUARO 1912»), PRIMARY by the rule (Esperanto, 1914 or before); de Beaufront's
    # Doktoro Louis Couturat, in Ido, 1923: PRIMARY by the Ido cutoff of 1931 (the editor 21:3x on the Coulommiers volume:
    # the Esperanto cutoff is not for Ido, so it stays primary), where the rule had read it as Esperanto after 1914
    "esperanta.stelo": (1912, None, "1912: the masthead of n-ro 1, «31 JANUARO 1912» (our transcription by vision, sources/born-digital-text/esperanta.stelo.txt); BPEAPE 3153: Buenos Aires, Jan 1912–1914"),
    # 2026-10-29 (Ezri's relay 00:2x: the handwritten issues, signed PRESENCE ONLY in
    # ocr/lines/BORN-DIGITAL-LINES-2026-10-26-SIGNED-handwritten.txt, had no year, so the sources page gave Svisa Espero
    # as 1904–1905): their years from our transcriptions (sources/born-digital-text/<item>.txt); PRIMARY by the rule
    **{f"ANNO_e5a_190301{n:02d}": (1903, None, "1903: the minutes it prints, «Séance du 8 Mars 1903 à Lausanne», «… du 10 Avril 1903» (our transcription by vision); ANNO's file label 1903") for n in range(1, 7)},
    **{f"juna.esperantisto.1903.{m}": (1903, None, "1903: its masthead, «Unua Jaro N° … 1903» (our transcription by vision)") for m in ("04", "06", "07", "09", "10", "11")},
    **{f"juna.esperantisto.1904.{m}": (1904, None, "1904: its masthead, «IIa jaro … 1904» (our transcription by vision)") for m in ("01", "03", "06", "09")},
    # 2026-10-29, cupel19b C13 (Miles; seen at C9's second sort, read again in the texts): ANNO files The Esperanto Monthly's
    # title page and index under the year after their volume's for 1917 and 1918 (1914 and 1915 hold their own year)
    **{f"ANNO_e0x_1917000{n}": (1916, None, "1916: Volume IV, «1916» on its title page and index (our text); ANNO's file label 1917") for n in (1, 2)},
    **{f"ANNO_e0x_1918000{n}": (1917, None, "1917: Volume V, «1917» on its title page and index (our text); ANNO's file label 1918") for n in (1, 2)},
    # 2026-10-31, cupel19c C10 (the editor 02:4x, to Miles's proposal: Idiom Neutral before 1931
    # PRIMARY, as Ido, Occidental, Novial and Peano's Interlingua): Progres, the Idiom Neutral journal (ed. Rosenberger,
    # St Petersburg 1906–1908)
    "progres": (1906, "PRIMARY", "1906–1908: Progres, reviu internasional pro omni interesi de Idiom Neutral (the ÖNB copy, 65 pp); Idiom Neutral before 1931: PRIMARY (the editor 2026-10-31 02:4x)"),
    "beaufront-1923-doktoro-louis-couturat": (1923, "PRIMARY", "1923, in Ido: PRIMARY by the Ido cutoff of 1931 (the editor 2026-10-26 21:3x,)"),
    # 2026-10-26 (the editor 21:2x; Ezri 10:2x: ruled by the editor): the tool read
    # 1868, Couturat's birth year in the file name, for the volume printed after his death
    "Louis Couturat_1868-1914": (1915, "PRIMARY", "1915: the memorial volume «Louis Couturat 1868–1914» (Coulommiers 1915), not 1868, the year of his birth in the file name; Ezri 2026-10-26 10:2x, the editor 21:2x. PRIMARY: French with Ido (no «estas», «kaj» in 28,220 words; «esas», «qua»), Ido before the 1931 cutoff; the editor 21:3x"),
    # 2026-10-24, cupel18a C10 (the editor 11:3x, on the date rule: Koresteno 1932, Ido after 1931, SECONDARY):
    # 2026-10-24 (the editor 20:4x): the tool read «1900» from a citation («Teubner 1900 ff.»)
    "rund_um_die_welt_haupenthal_nachwort": (2000, "SECONDARY", "2000: Haupenthal's «Nachwort zum Neudruck» to the reprint «Rund um die Welt. Eine Zeitschrift für Volapükisten und solche, die es werden wollen. 1.-4. Jahrgang April 1888 bis inclusive März 1892», Hildesheim, Zürich, New York: Georg Olms 2000, ISBN 3487101521 (the editor 2026-10-24 20:5x, from https://www.abebooks.com/Rund-Welt-Zeitschrift-Volap%C3%BCkisten-solche-wollen/30922580886/bd); no earlier printing of this afterword, which cites works of 2000 («HAUPENTHAL 2000», «Edition Iltis 2000»)"),
    "Internacia_oficejo_por_tradukoj_en_esper numero 3": (1907, "PRIMARY", "the wrapper's imprint (PDF 2: «TRIESMA BULTENO (N 3)» … «IMPRIMERIE CHAIX» … «1907»), not the «1997» the page rule read; Harold Tarry's Internacia Oficejo por Tradukoj en Esperanto kaj Ida Lingvo, Paris; PRIMARY as signed 2026-11-22 16:1x (cupel27a; Miles 2026-11-22 16:3x, a misread year mended from the item's own page)"),
    # 2026-11-22, cupel27b C13 (Miles): the table read «1887» from the title's span «Poemoj 1887-1981»
    "Esperanta Antologio, Poemoj 1887-1981 -- William Auld -- 1984 -- Universala Esperanto-Asocio -- b67575efb7d655f194ba516f16d447c6 -- Anna’s Archive.part": (1984, "SECONDARY", "1984: William Auld, Esperanta Antologio, Poemoj 1887-1981, Universala Esperanto-Asocio 1984, as cut at cupel27b's C1 (its poems left out), not the «1887» of the title's span; SECONDARY as signed 2026-11-22 22:2x (cupel27b; Miles 2026-11-22 22:3x, a misread year mended from the item's own title)"),
    "schrey_federn_koresteno.part": (1932, "SECONDARY", "Schrey's Koresteno, 1932 (the editor's four pages); Ido after the 1931 cutoff; cupel18a C10, the editor 2026-10-24 11:3x"),
    # 2026-10-17, cupel14 C10 (the editor 13:0x, to the three dates put to him):
    "ANNO_e0g_19220012": (1972, "SECONDARY", "not a 1922 issue but a typed plan of the run «Plan de aparition de Kosmoglott 1922–1926 e Cosmoglotta 1927–1972», c. 1972, signed F.L. (C1 look 2026-10-16); the editor 2026-10-16 21:5x, kept as its own item, SECONDARY by date; 2026-10-17 approved"),
    "wilson.third.esperanto.congress": (1907, "PRIMARY", "Wilson's pamphlet on the Third Esperanto Congress, Cambridge 1907, undated in the tool's reading; the editor 2026-10-17 13:0x"),
    "samuel.interhelpo": (1935, "SECONDARY", "the imprint (Moscow, «Дер Эмес», 1935; C1 look 2026-10-16), not the «1926» of a citation on PDF p. 4 that the tool read; the editor 2026-10-17 13:0x"),
    "devjatnin-malhimno-postcard": (1921, "SECONDARY", "the editor 2026-10-17 00:0x; c. 1921 by its "
                                    "postmark «14. 8. 2[.]» (Ezri's reading, 2026-10-16), not our transcription's 2026"),
    "Zakrzewski - Historio de Esperanto, 1913": (1913, "SECONDARY", "the editor 2026-10-09 13:5x: «zakriweski has to be an "
                                                "exception, it is secondary, bc of genre. but that exception before 1914 has "
                                                "to be applied very explicitly»"),
    "Nova dokumento pri la rilato de Zamenhof al Volapuk": (None, "PRIMARY", "the editor 2026-10-09 13:5x: «primary, even "
                                                            "if it yields nothing»"),
    "L_ido_et_l_espéranto_suite_à_l_histori": (1911, "PRIMARY", "the editor 2026-10-09 13:5x to «about 1911, so PRIMARY»"),
    "Esperanto_movado_kaj_homaj_rajtoj": (2016, "SECONDARY", "the editor 2026-10-09 13:5x to «about 2016, so SECONDARY»"),
    # the editor 2026-10-09 16:5x, on the pre-1914 histories and studies of ITEM-DATES-FOR-THE-EDITOR § 1:
    "Historio_kaj_teorio_de_Ido": (None, "PRIMARY", "the editor 2026-10-09 16:5x"),
    "logika bazo de vortfarado en Esperanto": (None, "SECONDARY", "the editor 2026-10-09 16:5x: «espearnto linguistics, "
                                                                  "secondary» (with Couturat's Studyo)"),
    "STUDYO_PRI_LA_DERIVADO": (None, "SECONDARY", "the editor 2026-10-09 16:5x (with "
                                                  "de Saussure's Logika bazo)"),
    # translators' prefaces, items of their own (2026-10-10 17:1x: the editor ruled the three period ones PRIMARY);
    # their texts hold only the preface, so no header dates them
    "tekstaro-la-batalo-de-l-vivo-antauparolo": (None, "PRIMARY", "decided by the editor, 2026-10-10: "
        "PRIMARY (Zamenhof's preface, written for a re-edition after 1891; year to be looked up)"),
    "tekstaro-elektitaj-fabeloj-antauparolo": (1906, "PRIMARY", "Kabe's preface, signed «Varsovio, junio 1906»; the "
        "editor ruled on 2026-10-10: PRIMARY"),
    # The Somme records on De Beaufront (an internal record, 2026-10-12, not published). A rule was proposed, and the editor
    # adopted it on 2026-10-12, 00:4x, as consistent: civil records are PRIMARY by the record's own year, whatever the year (the 1915 and 1931
    # cutoffs are for movement writing); modern web indexes of civil records are SECONDARY (compilations, not the registers).
    **{f"ad80-{k}": (int(k[-4:]), "PRIMARY", "a civil record, our transcription; PRIMARY by the record's year (the editor "
        "2026-10-12 00:4x, the Somme records ruling)") for k in (
        "grivesnes-liste-electorale-1912", "grivesnes-liste-electorale-1919", "grivesnes-liste-electorale-1920",
        "grivesnes-recensement-1911", "grivesnes-recensement-1921", "grivesnes-recensement-1926", "grivesnes-recensement-1931",
        "marestmontiers-recensement-1926", "marestmontiers-recensement-1931", "thezy-glimont-recensement-1926",
        "thezy-glimont-recensement-1931")},
    "sat-amikaro-2014-bofronto-mortakto": (1935, "PRIMARY", "De Beaufront's death record (1935), our transcription of the "
        "record as published by SAT-Amikaro in 2014; PRIMARY by the record's year (the editor 2026-10-12 00:4x)"),
    "acte-de-naissance-fr-grivesnes-guerard": (None, "SECONDARY", "a modern web index of a civil record, not the register: "
        "SECONDARY (the editor 2026-10-12 00:4x, the Somme records ruling)"),
    "acte-deces-fr-famille-guerard": (None, "SECONDARY", "a modern web index of civil records, not the registers: SECONDARY "
        "(the editor 2026-10-12 00:4x, the Somme records ruling)"),
    "tekstaro-pola-antologio-antauparolo": (1905, "PRIMARY", "Th. Cart's preface, signed «En Parizo, la vesperon de la 12a "
        "de Marto 1905» (not the header's «Proksimuma tradukojaro: 1906»); the editor ruled on 2026-10-10: PRIMARY"),
    "tekstaro-kastelo-de-prelongo-antauvorto": (1957, "SECONDARY", "the foreword: «En 1957, okaze de la 50-jara jubileo», so "
        "1957 or later (2026-10-10)"),
    # the HISTORICAL ACCOUNTS RULING (the editor, 2026-10-10 17:4x): the rule of language is overridden when the text is
    # an historical account, as this one is; Dyer is indeed primary, as a contemporary history would be in any language;
    # for contemporary history, as opposed to propaganda, the witness is the point, not the language
    "dyer-problem-ido-1923": (1922, "PRIMARY", "Dyer, The Problem of an International Auxiliary Language and its Solution "
        "in Ido (1923), preface signed November 1922; PRIMARY by the editor's historical-accounts ruling, 2026-10-10 17:4x"),
    "witteryck-waarheid-esperanto-ido": (1913, None, "Witteryck, De waarheid over Esperanto en Ido / La vérité sur l'Esperanto "
        "et l'Ido, signed in the text «Januari 1913» (2026-10-10); PRIMARY by the date rule"),
    "tekstaro-post-la-granda-milito": (None, "PRIMARY", "the editor ruled on 2026-10-10, on Zamenhof's «Post la granda milito», "
                                                        "written 1914, that Zamenhof is an exception"),
    "Weltsprache und Wissenschaft": (None, "PRIMARY", "the editor ruled on 2026-10-09: primary, contemporary polemic and "
                                                      "history"),
    "LaJubileaKongresoDeEsperanto_1912_kul46721": (1912, "PRIMARY", "La Jubilea Kongreso de Esperanto (the 1912 congress; "
        "imprint «Copyright 1937 by J. Muusses – Purmerend»): the editor 2026-10-14 15:2x: contemporary pieces, "
        "anthologised in 1937: primary, and no reason to think a page missing"),
    "onb-katalogo-2026-11-06": (2026, "SECONDARY", "the ÖNB catalogue's author forms, read 2026-11-06: a catalogue, not a work; asked for by Ezri, the editor carrying it"),
    "Filipina_Esperantisto": (1907, "PRIMARY", "Filipina Esperantisto, vol. 1, no. 1, August 1907 (PDF 7, 15), its text running to 1909; a bound volume of several journals, one item, cupel23"),
    "klubaj.raportoj.vieno": (1907, "PRIMARY", "ÖNB's cover sheet: Klubaj raportoj, Wien, «Jahr: 1907-1914»; a run bound as one item, cupel23"),
    "internacia.revuo.medicina": (1906, "PRIMARY", "ÖNB's catalogue: Internacia Revuo Medicina, Paris, 1906, cupel23"),
    "ruslanda.adresaro": (1912, "PRIMARY", "ÖNB's cover sheet: Ruslanda Adresaro, Moskvo, «Jahr: 1912-1912», cupel23"),
    "Espero.de.Katalunjo": (1905, "PRIMARY", "ÖNB's cover sheet: Espero de Katalunujo, Céret, «Jahr: 1905-1905», cupel23"),
    "EsperantoKajLaBlinduloj": (1910, "PRIMARY", "ÖNB's cover sheet: Esperanto kaj la blinduloj, Jarlibro por 1910, «Jahr: 1910-1910», cupel23"),
    "robertson-2002-kabe-cu-eterna-mistero": (2002, "SECONDARY", "Ed Robertson's article on Kabe, Esperanto en Skotlando, autumn 2002, on the Esperanto Association of Britain's site since 2017; "
        "the editor signed the item 2026-11-06"),
    "Lingvo Internacia 1914.7": (1920, None, "the editor 2026-11-07 21:2x: the ÖNB's part 7 of vol. XIX is all of "
        "the combined issue «N-roj 8-12 (248-252) Aŭg. 1914-Dec. 1920» (pp. 301-346; out after 10 Feb 1921, Noël's obituary, PDF 43), printed "
        "«por plenigi la abonjaron 1914»; its kind by the 1914 rule"),
    "gauntlett-2007-edward-gauntlett": (2007, "SECONDARY", "Saiko Gauntlett's chapter on Edward Gauntlett, Britain & Japan: Biographical Portraits VI, "
        "ed. Cortazzi, Brill, 2007, pp. 299-306; for Ezri's sinter, 2026-11-07"),
    "gorecka-korjenkov-2018-postparolo-kotzin": (2018, "SECONDARY", "Gorecka and Korĵenkov's afterword to the 2018 reissue of "
        "Orienta Almanako, pp. 76-77, Kotzin's life; the editor signed the item 2026-11-08 (the almanac's Kotzin pages only)"),
    "kotzin-1913-orienta-almanako-antauparolo": (1913, "PRIMARY", "Kotzin's preface to Orienta Almanako (Moskvo, 1913), in the "
        "corrected 2018 reissue, PDF 4-5: dated by the 1913 edition, as Dietterle's 1929 letters by 1888; the editor signed the item 2026-11-08 19:1x"),
    "kotzin-1913-orienta-almanako-enhavo": (1913, "PRIMARY", "the contents of Orienta Almanako (1913), the 2018 reissue's page, PDF 78: "
        "its authors and translators of 1913; the editor signed the item 2026-11-08 19:1x"),
    "tsankova-2023-tarnovo-ljulka-na-esperantizma": (2023, "SECONDARY", "Olga Cankova, «Търново - люлка на есперантизма в България», "
        "Staro Tarnovo (blog), July 2023: the Esperanto movement of Veliko Tarnovo; the editor signed the item 2026-11-09"),
    "mallia-1987-oar-49495": (1987, "SECONDARY", "Mallia's article on Busuttil, Civilization 30, 1987: the catalogue record only, the article restricted; "
        "the editor signed the item 2026-11-06"),
    "wikipedia-eo-gustavo-busuttil-live-2026-11-06": (2026, "SECONDARY", "the live Esperanto Wikipedia page on Busuttil, read 2026-11-06; the editor signed the item that day"),
    "dietterle-1929-ov-leteroj-wikisource": (1888, "PRIMARY", "Zamenhof's letters of 1888–1916 in Dietterle's Originala "
        "Verkaro (1929), part V, those the Tekstaro lacks (born-digital, eo.wikisource): dated by the first letter, as "
        "the Tekstaro's OV by its first work; the editor 2026-11-04 14:3x, on: "
        "the editor ruled that an anthology of primary material counts as primary, apart from its editorial content"),
    # 2026-11-13, the miresperanto.com items and Saĥarov's memoir (born-digital, Miles): the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md
    'miresperanto-artikoloj-antiesperanto': (None, 'SECONDARY', "a reader's letter to the site's keeper («Посетил Вашу страничку»): of the web era; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-eminentuloj-chahotin': (2001, 'SECONDARY', '«Вестник» N2(261), 16 January 2001, Aleksandr Kharkovskij; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-eminentuloj-diesel': (None, 'SECONDARY', "Vladimir Mendelev (Dortmund), «Слава и смерть Рудольфа Дизеля», under an epigraph of Diesel's words on Esperanto; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-eminentuloj-jules-verne-eo': (None, 'SECONDARY', '«Jules Verne kaj Esperanto» (esperanto-panorama.net): it names 1993; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-eminentuloj-komissar': (None, 'SECONDARY', "A. Sh. Sagajdak-Usmanova's memoir, «Комиссар»: it names 1935; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-eminentuloj-lebrun': (None, 'SECONDARY', 'Aleksandr Kharkovskij (New York), on Victor Lebrun: it names 1982; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-eminentuloj-piligrim': (None, 'SECONDARY', 'K. Ivanov, «Слепой пилигрим»: «уходящего столетия», so the late 1990s; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-eminentuloj-taneev': (None, 'SECONDARY', 'a biography, Taneev 1856-1915; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-eminentuloj-vallenberg': (None, 'SECONDARY', 'E. S. Zajdman, «В тени Валленберга» (the Lanle family): it names 1944; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-esperantologio-boduen': (1918, 'SECONDARY', "Baudouin de Courtenay's speech, Petrograd, 14 April 1918, from «Petrograda Biblioteko» 1918 no. 2, with a modern introduction and notes: after 1914; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-esperantologio-dulichenko-istorija': (None, 'SECONDARY', 'A. D. Duličenko, «Из истории интерлингвистической мысли в России (1900-1917)»; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-esperantologio-goninaz': (None, 'SECONDARY', 'Michel Duc Goninaz (Esperanto), «La socia statuso de Esperanto»: it names 1971; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-esperantologio-grigorjev': (None, 'SECONDARY', 'V. P. Grigorjev, «Искусственные вспомогательные международные языки как интерлингвистическая проблема»: it cites 1973; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-esperantologio-interlingv-mysl': (None, 'SECONDARY', 'A. D. Duličenko, «Интерлингвистика и лингвопроектирование в России»: it names 1970; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-esperantologio-zhelazny': (None, 'SECONDARY', 'Walter Żelazny (Esperanto), «Tezoj pri la esploraj postuloj»; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-1918': (None, 'SECONDARY', "pieces of 1918-1919 (Nekrasov's «Организационная работа юных эсперантистов»): after 1914; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-historio-chulkov-1898': (1898, 'PRIMARY', 'the speech at the opening of the Arkhangelsk branch of «Espero», 21 November 1898; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-delo-102': (1913, 'PRIMARY', "police file no. 102 (TsGAOR, fond 102), «О группе эсперантистов»: its documents, of the 1913 Kiev congress, published by G. A. Bugaeva with brief notes; PRIMARY as an edition of primary material, by the editor's ruling of 2026-11-04 (the editor ruled that an anthology of primary material counts as primary, apart from its editorial content); the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-historio-drezen-1928': (1928, 'SECONDARY', 'E. Drezen, in «Известия Ц. К. СЭСР» no. 1-2, 1928; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-grameniskij': (None, 'SECONDARY', "S. Gramenickij's memoir «Kiel mi esperantistiĝis» (Esperanto): it names 1959 and 1983; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-historio-innokentij-jhukov': (None, 'SECONDARY', '«Новое об Иннокентии Жукове»: it names 2002; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-kaketoby': (None, 'SECONDARY', '«Как это было?», on 1938: it names 1993; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-lisichnik': (1968, 'SECONDARY', '«Antaŭen», I. S. Lisichnik (comp.), Kutaisi 1968; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-nomoj-kaj-lokoj': (None, 'SECONDARY', '«La unua periodo de la historio de Esperanto-movado en Moskvo (1879-1917)» (Esperanto), a Soviet-era history; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-ostrovskij': (None, 'SECONDARY', 'a modern article on the site (Russian), no year of writing given (the first Russian centres); the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-pered-sudom-nauki': (1926, 'SECONDARY', 'A. Iodko, in E. K. Drezen (ed.), «На путях к международному языку», 1926; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-poltavskij-1918': (1918, 'SECONDARY', 'a 1918 propaganda text, «Международный язык Эсперанто»: after 1914; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-seryshev-1918': (1918, 'SECONDARY', '«Libera torento» no. 3, Saratov-Kamyshin 1918, Innokentij Seryshev: after 1914; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-spiridovich-1926': (1926, 'SECONDARY', 'E. Spiridovich and G. Demidjuk, in E. K. Drezen (ed.), «На путях к международному языку», 1926; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-tajna-romansov-ru': (2003, 'SECONDARY', 'after an article in «Rusia Esperanto-Gazeto» 2003/4 (in Russian); the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-tolstoj': (1987, 'SECONDARY', 'Anatolij Glazunov, «Лев Толстой, великое единение народов и международный язык», Leningrad 1987; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-historio-tri-brilaj-paroj': (None, 'SECONDARY', '«Tri brilaj paroj» (Esperanto): it names 2003; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-bitner': (None, 'SECONDARY', 'Anatolij Glazunov, «Феномен фон Битнера» (a fragment); the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-deshkin': (None, 'SECONDARY', 'a biography, Deŝkin 1891-1963(?); the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-devjatnin': (None, 'SECONDARY', 'a biography, Devjatnin 1862-1938 (life dates, not the year of writing); the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-drezen': (None, 'SECONDARY', 'a biography, Drezen 1892-1937: it cites 1997; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-ekspedicija': (None, 'SECONDARY', 'on V. A. Obruchev (1863-1956): it names 1964; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-grabowski': (None, 'SECONDARY', 'a biography, Grabowski 1857-1921: it names 1994; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-jeroshenko': (None, 'SECONDARY', 'Aleksandr Kharkovskij (New York), Jeroŝenko and Agnes Alexander in Tokyo; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-kabe': (None, 'SECONDARY', 'a biography, Kabe 1872-1959: it names 1995; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-kalocsay': (None, 'SECONDARY', 'a biography, Kalocsay 1891-1976; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-lanti': (None, 'SECONDARY', 'Igor Simonov (Esperanto), on Lanti: it names 1995; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-nekrasov': (None, 'SECONDARY', 'a biography, Nekrasov 1900-1938; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-nikolaj-borovko': (None, 'SECONDARY', 'E. S. Zajdman (Yalta), on Borovko and the «Russian» period 1887-1900: it cites 1979; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-postnikov': (1997, 'SECONDARY', '«к 125-летию со дня рождения» of F. A. Postnikov, born 1872: so 1997; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-privat': (None, 'SECONDARY', 'a biography, Privat 1889-1962; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-s-v-obruchev': (None, 'SECONDARY', 'a biography, S. V. Obruchev 1891-1965: it names 1997; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-seryshev': (2002, 'SECONDARY', 'nature.ru, «24.06.2002 21:37»; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-slepoj-skazochnik': (2004, 'SECONDARY', 'Jurij Solomonov, «Дата публикации 12 …» 2004; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-uvidevshij-mir': (1978, 'SECONDARY', 'A. S. Kharkovskij, «Человек, увидевший мир», Nauka: the latest year named, 1978; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-pri-esperantistoj-valienne': (None, 'SECONDARY', 'a biography, Vallienne 1854-1908: it names 1997; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    'miresperanto-saharov-centprocenta-ru': (None, 'SECONDARY', "Aleksandr Saĥarov's memoir, written after 1943 (its preface names «второй мировой 1941-43 гг.»), «Rememoroj de centprocenta esperantisto», Moscow: Impeto 1993; this an abridged Russian translation; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md"),
    'miresperanto-zamenhof-enigmoj': (None, 'SECONDARY', 'Boris Kolker, «Enigmoj de Ludoviko Zamenhof» parts 1-2: it names 1998 and 1999; the editor assented 2026-11-13 23:3x to ocr/method/MIRESPERANTO-ITEM-DATES-2026-11-13-PROPOSED.md'),
    # 2026-11-29 (Miles), the four SEU bulletins: the table had the ÖNB cover sheet's range («Jahr: 1922-1932») for two of
    # them; Ezri read the issues' heads (16:4x, ruled by the editor); a span: its first
    # year, as for REU's catalogue spans. All after 1914: SECONDARY, unchanged.
    'Bulteno de Sovetlanda Esperantista Unio': (1926, 'SECONDARY', "the issues' heads 1926–1928 (Ezri, 2026-11-29); the ÖNB cover sheet's «Jahr: 1926-1928» agrees; a span: its first year"),
    'Bulteno de Centra Komitato de Sovetrespublikara Esperantista Unio 1': (1929, 'SECONDARY', "the issues' heads January–September 1929 (Ezri, 2026-11-29); the ÖNB shelfmark ends «.1929»; not the cover sheet's series range «Jahr: 1922-1932»"),
    'Bulteno de Centra Komitato de Sovetrespublikara Esperantista Unio 2': (1929, 'SECONDARY', "the issues' heads November 1929–1930 (Ezri, 2026-11-29); the ÖNB shelfmark «700067-B.1929/1930» agrees; a span: its first year"),
    'Bulteno de Centra Komitato de Sovetrespublikara Esperantista Unio 3': (1931, 'SECONDARY', "the issues' heads 1931–1932 (Ezri, 2026-11-29); not the cover sheet's series range «Jahr: 1922-1932»; a span: its first year"),
    # Five Informilo por Interlingvistoj issues the dates reader called undated («none on masthead»): their mastheads print
    # «n-ro N (q/YYYY)» after all (Ezri 2026-11-29 12:4x read the years; Miles checked each masthead 2026-12-01 10:4x, the
    # editor 10:3x pasting the item as a go). Kind unchanged.
    'IpI_102-Final': (2017, 'SECONDARY', "the masthead «26-a jaro (tria serio) | n-ro 102 (3/2017)» (PDF 1; Ezri 2026-11-29)"),
    'IpI_103_final': (2018, 'SECONDARY', "the masthead «27-a jaro (tria serio) | n-ro 103 (1/2018)» (PDF 1; Ezri 2026-11-29)"),
    'IpI_106_Final': (2019, 'SECONDARY', "the masthead «28-a jaro (tria serio) | n-ro 106 (1/2019)» (PDF 1; Ezri 2026-11-29); its news of late 2018"),
    'IPI_107_Final': (2019, 'SECONDARY', "the masthead «28-a jaro (tria serio) | n-ro 107 (2/2019)» (PDF 1; Ezri 2026-11-29)"),
    'IpI_109_Final': (2019, 'SECONDARY', "the masthead «28-a jaro (tria serio) | n-ro 109 (4/2019)» (PDF 1; Ezri 2026-11-29)"),
    # cupel26b (signed 2026-12-04 01:12, Miles at C13): Morozov's Volapük files whose names carry no year: the year
    # Morozov's site gives (dowse/CUPEL29-MOROZOV-TRIAGE-2026-11-30.md), as C10 recorded it, and C10's rulings for the
    # undated; kind by the date rule (Volapük from 1887 PRIMARY), the signed lines' kind ruling the table where they differ
    '159-5pVq_NtkWdDK7r': (1889, 'PRIMARY', 'page 1: «[Reprinted from the BANBURY GUARDIAN of Dec. 5th, 1889.]»; the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)'),
    'Album mit Volapuqkisten-Portraits': (None, 'PRIMARY', 'the portrait album, undated; PRIMARY; the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)'),
    'Balif_mekom': (1892, 'PRIMARY', "Morozov's site: 1892 (a club's statutes (officers, founders); «Statuds Vpakluba valemik Nedänik (1892) Haastert, E. F. L.; Hartog, L. den 1892»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Colling_Vortrag_BSB': (1899, 'PRIMARY', "Morozov's site: 1899 (Colling's jubilee lecture 1899; «Spikäd fa ‚Colling’ pötü yubid teldegyelik Volapüka Colling, A. 1899»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Ein_Wort_zur_Aufklaqrung': (1888, 'PRIMARY', "Morozov's site: 1888 (the Munich academic club on the German movement 1888; «Plän stada in Volapükanef Deutänik de Vpaklub kadämik di ‚München’ (1888)»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Finasek_vpakluba_Graz': (None, 'PRIMARY', "the Graz club's circular, undated: the Styrian central club, founded 1892 by its own report of 1893; PRIMARY by subject; the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Haastert_Vpabled': (1884, 'SECONDARY', "Morozov's site: 1884 (Haastert's journal 1884; «Yelod balid ä lätik gaseda redakamü ‚Haastert’ Haastert»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Hoja_Certificada_Iparraguirre': (1889, 'PRIMARY', "Morozov's site: 1889 (a certificate for Iparraguirre 1889; «Doküm dö 'Iparraguirre' (1889) 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Intern_Weltsprache-Mission': (1889, 'PRIMARY', "Morozov's site: 1889 (the Internationale Weltsprache-Mission (Herbst), 1889-91: an organisation; «Pämod dö lesed bevünetik Volapüka Herbst, E. 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Iparraguirre_Lasam_in_Muqnchen': (1887, 'PRIMARY', "Iparraguirre's motions to the second congress, Munich 1887, from its text; the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Leipziger_Vpaklub_B': (1888, 'PRIMARY', "Morozov's site: 1888 (the Leipzig club's report on its exhibition 1888; «Nunod dö dajonäd Vpaliteratura fa Vpaklub di ‚Leipzig’ pejenüköl (1888)»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'NAAPV_Report_of_the_Proceedings': (1890, 'PRIMARY', "Morozov's site: 1890 (N.A.A.P.V. (North American) proceedings 1890; «Nunod dö kobikam yelik balid Volapükanas Nolüda-Meropik (1890) N.A.A.P.V. 1890»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Nunod_vpakluba_Muqnchen_86-87': (1887, 'PRIMARY', "the Munich club's report for 1886-87, written 1887, after the year it reports (the site's 1886 the year it began); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Pasilingua_Vp_Lingva_internacia': (1889, 'PRIMARY', "Morozov's site: 1889 (Pasilingua, Volapük and «La lingvo internacia» compared (1889): names Esperanto; «Volapükasits kil: 'Pasilingua', Volapük, 'La lingvo internacia' Steiner-Darmstadt, P. 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Satzungen_Vpaklub_Muqnchen': (1888, 'PRIMARY', "Morozov's site: 1888 (a club's statutes (officers, founders); «Statuds Volapükakluba di ‚München’: zänaklub Bayäna (1888, Deutänapüko)»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Schleyer_Statuten': (1900, 'PRIMARY', "Morozov's site: 1900 (a club's statutes (officers, founders); «Statuds Volapükakluba valemik Deutäna 1900 (in citation)»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Spielmann_Almanach-89': (1889, 'PRIMARY', "Morozov's site: 1889 (Spielmann's almanac 1889; «Yelod telid kaleda Volapükik fa 'Spielmann' Spielmann, Sigmund 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuds_Urach': (1889, 'PRIMARY', "Morozov's site: 1889 (a club's statutes (officers, founders); «Statuds Volapükakluba in 'Urach' (1889) 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuds_ela_Concordia': (None, 'PRIMARY', "Concordia's statutes, undated: a society of Volapük postcard collectors, after 1887 by its subject; PRIMARY by subject; the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuds_kluba_in_Leitmeritz': (1891, 'PRIMARY', "Morozov's site: 1891 (a club's statutes (officers, founders); «Statuds Vpakluba in ‚Leitmeritz’ (1891) 1891»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuten-Mannheim': (1886, 'SECONDARY', "Morozov's site: 1886 (a club's statutes (officers, founders); «Statuds Volapükakluba di ‚Mannheim’ 1886»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuten_Graz': (1891, 'PRIMARY', "Morozov's site: 1891 (a club's statutes (officers, founders); «Statuds Volapükakluba zänodik pro Stirän in ‚Graz’ 1891»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuten_Muqnchen': (1886, 'SECONDARY', "Morozov's site: 1886 (a club's statutes (officers, founders); «Statuds Volapükakluba di ‚München’ 1886»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Statuten_des_wissenschaftlichen': (1887, 'PRIMARY', "Morozov's site: 1887 (a club's statutes (officers, founders); «Statuds Volapükakluba nolavik in ‚Wien’ (1887)»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Volapuqktour': (1898, 'PRIMARY', "Morozov's site: 1898 (a Volapük tour 1898; «Volapükatäv (Deutänapüko, 1898) Cz. [Karl Zetter?] 1898»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Vp_Nogan_Pakamakluba_zenodik (Milano)_Anno_III_1-3': (1889, 'PRIMARY', "Morozov's site: 1889 (the Milan Pakamaklub's Nogan 1889, nos. 1-3; «Yelod kilid (1889). Nüms: 1 jü 3 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Vp_Rivista_Milano_Anno_II_35-49': (1888, 'PRIMARY', "Morozov's site: 1888 (the Milan «Volapük» rivista 1888: lists of collaborators (not Turin's Volapükabled tälik, which we hold); «Yelod telid (1888). Nüms: 35 jü 49 1888»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Vp_nolik_e_nepaletik_13-20': (1890, 'PRIMARY', "Morozov's site: 1890 (Volapükan nolik e nepaletik, year 2 (we hold year 1 only); «El „Volapükan nolik e nepaletik”, yelod telid, nüms: 13 jüesa 20»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Vpagased_Obhlidal_88': (1888, 'PRIMARY', "Morozov's site: 1888 (Obhlidal's Volapükagased (not in the corpus); «Yelod telid (yel: 1888) 1888»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Vpagased_Obhlidal_89': (1889, 'PRIMARY', "Morozov's site: 1889 (Obhlidal's Volapükagased (not in the corpus); «Yelod kilid (yel: 1889) 1889»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
    'Vpagased_Obhlidal_90-2': (1890, 'PRIMARY', "Morozov's site: 1890 (Obhlidal's Volapükagased (not in the corpus); «Vpagased fa el Obhlidal. Yelod folid (yel: 1890), nüm: 2 1890»); the editor ruled C10 2026-12-04 00:4x (the editor ruled that the portrait album remains a primary source and approved the rest; sources/cupel-batch-26b/C10-PROPOSAL.md)"),
}
# Years from archive.org's own item records (on the editor's decision of 2026-10-09, 17:0x, to try these items again
# there), fetched 2026-10-09; taken only where the record is the same work and its «date» is not
# merely the upload date. item → (year or None, kind or None, identifier, what it rests on)
ARCHIVE_ORG = {
    "Nia metodo_text": (1909, None, "Nia_metodo", "«Pri nia metodo», date 1909-12"),
    "Rapport au comite_text": (1907, None, "rapport_au_comite", "«Rapport au Comité sur l'état présent de la question de …», date 1907-09-12"),
    "Nova Horizonti_text": (1919, None, "NovaHorizonti", "«Nova Horizonti», date 1919-01-01"),
    "The Artificial Language Movement": (1985, None, "artificiallangua0000larg", "«The artificial language movement», date 1985"),
    "Postcards, Translators and Esperanto Pioneers": (2025, None, "802820ed-a809-40a1-b4f1-0d6728949709", "«Postcards, Translators and Esperanto Pioneers: An Alternative History …», date 2025-11-13"),
    "Recenzo_pri_Universalaj_Lingvoj_en_Svislando": (2009, None, "recenzo-pri-universalaj-lingvoj-en-svisl", "«Recenzo pri “Universalaj Lingvoj en Svislando”», date 2009"),
    "Zaloda_auxiliara linguo da nekonocato": (2018, None, "zaloda_auxiliara_linguo_da_nekonocato", "«Zaloda: auxiliara linguo da nekonocato», date 2018"),
    "dementulo": (2017, None, "LaDementulo", "«La Dementulo da Khalil Gibran», date 2017-04-24"),
    "PostaMundi_43": (2024, None, "posta-mundi-43", "«Posta Mundi 43», date 2024-03-01 (also its upload date; it fits the run: n-ro 37 = Mar 2022, n-ro 48 = Jan 2026)"),
    "Posta Mundi #45": (None, "SECONDARY", "posta-mundi-45", "«Posta Mundi 45», no date; between n-ro 37 (Mar 2022) and n-ro 48 (Jan 2026), so SECONDARY"),
    "Naskigho kaj mallonga historio de Ido": (None, "SECONDARY", "naskigho_kaj_mallonga_historio_de_ido", "date 2021-12 = the upload date, not taken; a modern history of Ido (Neves), so SECONDARY"),
}
# Years found on the web and in the bibliographies we hold (the editor decided on 2026-10-09, 17:1x, that the web be used
# for these too, with source URLs given), for the books no reader could date. item → (year or None, kind or None, basis).
# Saved (an internal record, 2026-10-09, not published): Wikipedia, the ido-vivo.info list, the BitArkivo IpI listing.
WEB = {
    'agi': (1925, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Agi dil Apostoli, trad. L. Kauling, Thaon-les-Vosges 1925 (BKI 6); source https://www.ido-vivo.info/agi.pdf'),
    'franciskus': (1927, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Ségur, Vivo di Santa Franciskus de Sales, trad. L. Poitresse, Thaon-les-Vosges 1927 (BKI 16); source https://www.ido-vivo.info/franciskus.pdf'),
    'ioanna': (1926, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Poitresse, Vivo di Santa Ioanna Franciska de Chantal, Thaon-les-Vosges 1926 (BKI 13); source https://www.ido-vivo.info/ioanna.pdf'),
    'milvorti': (1939, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Jacob, Mil vorti Ido, 1st ed. 1939 (24 p.), 2nd ed. London 1966 (16 p.); ours has 13 PDF pages, probably the 1966 edition of the 1939 text; source https://www.ido-vivo.info/milvorti.pdf'),
    'katekizala': (1928, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Houillon, Katekizala exempli, 2ma kayero, Thaon-les-Vosges 1928, 22 p. (the 1ma kayero 1926, 19 p.); ours has 22 PDF pages; source https://www.ido-vivo.info/katekizala.pdf'),
    'quaradekfabli': (1928, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Houillon, Quaradek fabli, Thaon-les-Vosges 1928; source https://www.ido-vivo.info/quaradekfabli.pdf'),
    'sundiala': (1926, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Sundiala evangelii, s.d., tr. L. de Beaufront, announced in BFI n-ro 98–99, Nov–Dec 1926; so 1926 or earlier; source https://www.ido-vivo.info/sundiala.pdf'),
    'Idomarcho': (1930, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Versalles, Ido-marcho, 9 music sheets, /1930/ (after MK 1930); source https://www.ido-vivo.info/Idomarcho.pdf'),
    'grekaidokurso': (1973, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Nova docado-metodo di la auxiliara linguo «Ido», Athína 1973; source https://www.ido-vivo.info/grekaidokurso.pdf'),
    'idohistorio': (1987, None, "ido-vivo.info's list: Henry Jacob, Kontributaji a la studio di la historio di nia linguo (reproduced by Editerio Progreso 1987); Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): /Marcinelle/ 1987; source https://www.ido-vivo.info/idohistorio.pdf"),
    'novahorizonti': (1913, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Barral, Nova horizonti, Leipzig 1913; source https://www.ido-vivo.info/novahorizonti.pdf'),
    'Nova Horizonti_text': (1913, None, "Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Barral, Nova horizonti, Leipzig 1913 (archive.org's record says 1919-01-01, not taken; https://archive.org/details/NovaHorizonti)"),
    'hung': (1932, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Csatkai & Horovitz, Az Ido világnyelv kézi szótára, Magyar-Ido rész, Szombathely 1932 (our copy names the Szombathely printer, Martineum); not at ido-vivo.info (404)'),
    'Jivago': (2016, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Pasternak, Doktor Jivago, tr. J. Viol, /2016/; source https://www.ido-vivo.info/Jivago.pdf'),
    'KANSONIKRISTNASKALA': (2017, None, "ido-vivo.info's list: Kansoni Kristnaskala, tr. Tiberio Madonna (2017); source https://www.ido-vivo.info/KANSONIKRISTNASKALA.pdf"),
    'LA_SAPONBULO': (2017, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Madonna, La saponbulo, 1st ed. 2017; source https://www.ido-vivo.info/LA_SAPONBULO.pdf'),
    'Anatole-Francetri-rakonti': (2011, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Tri rakonti da Anatole France, tr. D. Weston, /2011/; source https://www.ido-vivo.info/Anatole-Francetri-rakonti.pdf'),
    'dudunsanydramati': (2014, None, 'Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …): Dunsany, Du dramati, tr. B. E. Drake, 2014; source https://www.ido-vivo.info/dudunsanydramati.pdf'),
    'Markusevangelio': (None, 'SECONDARY', "ido-vivo.info's list: tr. J. Viol from Schlachter's version of 2000, so written after 2000; source https://www.ido-vivo.info/Markusevangelio.pdf"),
    'Francarevoluciono': (None, 'SECONDARY', "ido-vivo.info's list: tr. Robert Pontnau (his books 2006–2007 in Carlevaro et alii, Bibliografio di Ido, 3ma ed. 2020 (geniza/sources/carlevaro/text/B8 …)); source https://www.ido-vivo.info/ (Francarevoluciono.pdf redirects)"),
    '31': (1999, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/)"),
    '33': (2000, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/)"),
    '40-41': (2002, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/); the index of 1992–2001"),
    '53': (2005, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/)"),
    '54': (2005, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/)"),
    '55': (2005, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/); its text: «ĉi-jare en Bulonjo»"),
    '57': (2006, None, "IpI by the run, four issues a year: our n-ro 39 = 4/2001, 42 = 3/2002, 75 = 4/2010, 76 = 1/2011, and BitArkivo's 1998 n024/n026, 1999 n029 (https://tempa.bitarkivo.org/gazetoj/InformiloPorInterlingvistikojIPI/)"),
    'Esperanto_Lenin_Stalin': (2016, None, "the file's own PDF creation date, 30 Mar 2016 (an author-made file)"),
    'Ferdinand_Hodler_bio': (2021, None, "the file's own PDF creation date, 20 Mar 2021 (an author-made file)"),
    'Kronologia_biografio_de_Hector_Hodler': (2020, None, "the file's own PDF creation date, 8 Mar 2020 (an author-made file)"),
    'Zamenhof_identeco': (2016, None, "the file's own PDF creation date, 3 Jan 2016 (an author-made file)"),
    'Zamenhof_prisilentado_judeco': (2020, None, "the file's own PDF creation date, 1 Aug 2020 (an author-made file)"),
    'Zamenhof_Volapuek_Schleyer100': (2012, None, "Künzli's bibliography (BIBLIOGRAFIO_SCHRIFTEN_KUENZLI): La Ondo de Esperanto, julio–aŭgusto, for Schleyer's centenary (d. 1912); the PDF made Jan 2013"),
    'Jugoslawien_Sprachpolitik': (2012, None, "the file's own PDF creation date, 29 Jun 2012 (an author-made file)"),
    'Rezension_Nissl_SprachenfrageEU': (2011, None, "the file's own PDF creation date, 6 Nov 2011 (an author-made file)"),
    'svisa_gazetaro': (2006, None, "the file's own PDF creation date, 7 Jun 2006 (an author-made file)"),
    'Recenzo_WalterZelazny': (2009, None, "the file's own PDF creation date, 3 May 2009 (an author-made file)"),
    'BIBLIOGRAFIO_SCHRIFTEN_KUENZLI': (2014, None, "the file's own PDF creation date, 22 Aug 2014 (an author-made file); it covers 1981–2014"),
    'Sonntagszeitung_082009': (2009, None, 'the file name (08/2009) and its PDF creation date, 23 Aug 2009'),
    'lg144.gobbo': (2009, None, 'La Gazeto n-ro 144, «31okt09» on its pages (the reader)'),
    'Barandovska_Latinidaj_planlingvoj': (2009, None, "the file's own PDF creation date, 4 May 2009 (an author-made file) (the AIS course itself may be earlier)"),
    'dokumen.pub_esperanto-and-languages-of-internationalism-in-revolutionary-russia-2020055613-2020055614-9781350160651-9781350160668-9781350160675-1350160652': (2021, None, "O'Keeffe, Bloomsbury 2021 (https://newbooksnetwork.com/esperanto-and-languages-of-internationalism-in-revolutionary-russia)"),
    'dokumen.pub_esperanto-language-literature-and-community-0791412539-9780791412534': (1992, None, 'Janton, ed./tr. Tonkin, SUNY Press, Dec 1992 (https://sunypress.edu/Books/E/Esperanto)'),
    'Esperanto sen mitoj - Ziko Marcus Sikosek': (None, 'SECONDARY', "the 2nd revised edition; the first edition 1999 (https://www.goodreads.com/author/show/1018889.Ziko_Marcus_Sikosek); the 2nd edition's year not found"),
    'Pioneers_of_internationalism_Esperanto_a': (2021, None, 'Alcalde, in Walker & Declercq (eds.), Multilingual Environments in the Great War, Bloomsbury 2021, pp. 44–57 (https://bitoteko.esperanto.es/xmlui/handle/11013/6776)'),
    'Kuznecov': (2005, None, "S. Kuznecov, in Sériot (ed.), Un paradigme perdu: la linguistique marriste, Cahiers de l'ILSL 20, 2005, pp. 143–159 (https://lwc1.benjamins.com/catalog/sihols.123.16mor, references)"),
    'pankhurst-delphos-future-of-international-language': (1927, None, 'Pankhurst, Delphos, London: Kegan Paul 1927, To-day and To-morrow series (https://pressto.amu.edu.pl/index.php/jki/article/view/18628)'),
    'Jürgensen-EG1': (1906, None, 'Jürgensen, Wörterbuch Esperanto-Deutsch, Berlin: Möller & Borel 1906 (https://archive.org/details/woerterbuch-juergensen; https://ci.nii.ac.jp/ncid/BA00868988)'),
    '338579940-Historio-de-La-Lingvo-Esperanto-Edmond-Privat': (1923, None, "vol. 1's preface «Ĝenevo, januaro 1923» on its pages; vol. 2 «Genève, somero 1927»"),
    'Omagxe-5': (None, 'SECONDARY', 'it cites Esperanto 1962/65; the PDF made 31 Mar 2016'),
    'st-andrews-Aitken_OConnor_Chapter_AAM': (2020, None, "the file's own PDF creation date, 9 Mar 2020 (an author-made file) (an author's accepted manuscript)"),
    'csuohio-neural-correlates-dejavu-dissociation': (None, 'SECONDARY', 'a modern neuroscience paper on déjà vu; no date found'),
    'sokolova': (None, 'SECONDARY', 'publisher «Культурная революция», Moscow, a modern house; no date found'),
    'occidental-lang-Historie': (2020, None, "the file's own PDF creation date, 30 Jul 2020 (an author-made file)"),
    'li_defectes_inacceptabil_de_interlingua_gode.jpg': (None, 'SECONDARY', '«Interlingue-Servicie Winterthur Octobra 195[?]» on the sheet (the reader): the 1950s'),
    'IE-Munde11': (None, 'SECONDARY', 'an Occidental item, so written after 1922; no date found'),
    'oficiala_aldono_1a': (1909, None, "1OA 1909 (https://eo.wikipedia.org/wiki/Oficialaj_aldonoj); Kück's reproduction (PDF author Andreas Kueck, 2006)"),
    'oficiala_aldono_2a': (1919, None, '2OA 1919 (https://eo.wikipedia.org/wiki/Oficialaj_aldonoj)'),
    'oficiala_aldono_3a': (1921, None, '3OA 1921 (https://eo.wikipedia.org/wiki/Oficialaj_aldonoj)'),
    'oficiala_aldono_4a': (1929, None, '4OA 1929 (https://eo.wikipedia.org/wiki/Oficialaj_aldonoj)'),
    'oficiala_aldono_5a_6a': (1934, None, '5OA 1934, 6OA 1935 (https://eo.wikipedia.org/wiki/Oficialaj_aldonoj); the file holds both'),
    'oficiala_aldono_7a': (1958, None, '7OA 1958 (https://eo.wikipedia.org/wiki/Oficialaj_aldonoj)'),
}
import unicodedata as _ud
WEB = {_ud.normalize("NFC", k): v for k, v in WEB.items()}   # file names may be decomposed (macOS): look up in NFC
# Years read in a born-digital text where its first line misleads (2026-10-10 18:2x, from a reading of the Biblioteko Hippolyte
# Sebert reissues: a heading «Pri Camille Aymonier — 1866-1951» gives life dates, not the year of writing). item → (year, basis).
# Single articles cut from the Tekstaro's modern press (La Ondo, UEA's Esperanto 2002–2017, IKU, Monato), the
# press-selection list of 2026-10-10 (an internal record, not published): all written 1997–2018, so
# SECONDARY whatever the issue's year. NOT dated from the Tekstaro header, which gives the whole periodical's span.
PRESS = re.compile(r"^tekstaro-.+-s\d{4}$")
PRESS_EV = "an article of the Tekstaro's modern press, 1997–2018 (the press-selection list): SECONDARY; the header's span not taken"
# The Sidorov collection's typed texts (reu-<stem>, 2026-10-10 19:4x): REU's own catalogue entry gives the imprint, «…, 1913,
# 38 p.»; it is taken before the text's first line, which often names the period covered («Historio … (1887–1912)»).
# Read from the REU triage's ENTRIES.tsv (file stems → the entry); the year beside the page count, else the latest year
# that is not a print run («2000 экз.»).
def reu_years():
    p = os.path.join(G, "sources", "ocr-work", "reu-triage-2026-10-10", "ENTRIES.tsv")
    out = {}
    if not os.path.exists(p):
        return out
    Y = r"(?<!\d)(18[5-9]\d|19\d\d|20[0-2]\d)(?!\d)"
    for e in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t"):
        d = e["description"]
        imp = [int(y) for y in re.findall(Y + r"\s*(?:г\.|g\.)?\s*[,.]?\s*\d+\s*(?:p\b|p\.|с\.|с\b|стр|paĝ|pp)", d)]
        run = {int(y) for y in re.findall(Y + r"\s*(?:ekz|экз)", d)}
        alls = [int(y) for y in re.findall(Y, d) if int(y) not in run]
        y = max(imp) if imp else (max(alls) if alls else None)
        for st in re.split(r"[|;, ]+", e["stems"]):
            if st and y:
                out["reu-" + st] = (y, f"REU's catalogue entry {e['n']}: «{d[:90]}»")
    return out
# Taken before the first line; kind by the rule. Where a text holds pieces of several years, its first piece's year, as for a
# volume spanning two years.
TEXT_READ = {
    "bhs-pri-aymonier": (1952, "¶ 4 «El Franca Esperantisto N° 123 — Januaro-Februaro 1952»: an obituary; ¶ 1's 1866-1951 are life dates"),
    "bhs-pri-deligny": (1933, "the pieces: Enciklopedio de Esperanto 1933 (¶ 35), Nordfranca Esperantisto March 1937 (¶ 16), the "
                              "typed translation of about 1976 with its biography (¶ 3); ¶ 1's 1864-1950 are life dates"),
    "bhs-bulonjo-1905-dokumentoj": (2015, "the library's own essay: ¶ 27 «Hodiaŭ (Julio 2015) en Lille … okazas la 100-a Kongreso», "
                                          "signed «E.B.H.S.» (¶ 28), then its comment on the 12 postcards; no 1905 text in it"),
    "bhs-eco-membrokarto": (2010, "the library's description of an unused 1910 membership card of the Grupo Esperantista Pariza "
                                  "(¶ 4–16, «Post cent jaroj, ĉi-tiu aliĝila karto restas la sola en nia arĥivo»): written about 2010"),
    "bhs-zamenhof-vizito-centra-oficejo": (1913, "Zamenhof's entry in the ECO's Ora libro, 15 August 1913 (¶ 7–9), with "
                                                 "Ferter-Cense's article of May–June 1917 (¶ 5)"),
    "bhs-eco-raporto-unua-kongreso": (1905, "Kajero 1-a de Esperantista Dokumentaro, the ECO's report of the first congress, 1905 "
                                            "(the list's notes: «the ECO report 1905»)"),
    "bhs-internacia-muzeo": (1910, "¶ 3 «— 1910 —», the brochure of the Brussels exhibition of 1910"),
    "bhs-deligny-mia-esperantista-vivo": (1943, "¶ 2 «Mia Esperantista Vivo (1900-1943)»: written 1943 or later"),
}
# THE TYPED OCCIDENTAL ISSUES (Miles, 2026-11-18, the first dresses of the Occidental journals): German Occidentalist
# and Cosmoglotta-ru print their year where the first line does not read («№ 1. 1933.» then the Mitteilungsblatt
# line; «ORGAN OFICIAL DEL INTERLINGUE-UNION»); the year of each issue's heading, as profiles/ISSUE-DATES.tsv
# dates the issue (its rows of 2026-11-18, scratch typed-dates.py)
TEXT_READ.update({
    "german-occidentalist-01": (1933, "the typed heading «№ 1. 1933.»"),
    "german-occidentalist-02": (1933, "the typed heading «№ 2. 1933.»"),
    "german-occidentalist-03": (1933, "the typed heading «№ 3. 1933.»"),
    "german-occidentalist-05": (1933, "the typed heading «Mitteilungsblatt des Deutschen Occidental-Bundes, Berlin-Bernau. – Mai 1933.»"),
    "german-occidentalist-06": (1933, "the typed heading «Mitteilungsblatt des Deutschen Occidental-Bundes, Berlin-Bernau. – Juni 1933.»"),
    "german-occidentalist-07": (1933, "the typed heading «Mitteilungsblatt des Deutschen Occidental-Bundes in Berlin-Bernau. – Juli 1933.»"),
    "german-occidentalist-08": (1933, "the typed heading «№ 8. 1933.»"),
    "german-occidentalist-09": (1933, "the typed heading «№ 9. 1933.»"),
    "german-occidentalist-13": (1934, "the typed heading «2. Jahrgang № 1 (13). 15. Januar 1934.»"),
    "german-occidentalist-14": (1934, "the typed heading «2. Jahrgang № 2 (14). 15. März 1934.»"),
    "german-occidentalist-15": (1934, "the typed heading «2. Jahrgang № 3 (15). 15. Mai 1934.»"),
    "german-occidentalist-16": (1934, "the typed heading «2. Jahrgang № 4 (16). 15. Juni 1934.»"),
    "german-occidentalist-17": (1934, "the typed heading «2. Jahrgang № 5 (17). 1. Sept. 1934.»"),
    "german-occidentalist-18": (1934, "the typed heading «2. Jahrgang № 6 (18). 15. Sept. 1934.»"),
    "german-occidentalist-19": (1934, "the typed heading «2. Jahrgang No. 7 (19). 1. Oktober 1934»"),
    "german-occidentalist-20": (1934, "the typed heading «2. Jahrgang № 8 (20). 15. Okt. 1934.»"),
    "german-occidentalist-21": (1934, "the typed heading «2. Jahrgang № 9 (21) — 1. November 1934»"),
    "german-occidentalist-22": (1934, "the typed heading «2. Jahrgang № 10 (22) — 15. November 1934»"),
    "german-occidentalist-23": (1934, "the typed heading «2. Jahrgang № 11 (23) — 1. Dezember 1934»"),
    "german-occidentalist-24": (1934, "the typed heading «2. Jahrgang № 12 (24) — 15. Dezemb. 1934.»"),
    "german-occidentalist-25": (1935, "the typed heading «3. Jahr № 1 (25) — 1. Januar 1935.»"),
    "german-occidentalist-26": (1935, "the typed heading «3. Jahrgang — 15. Januar 1935 — № 2 (26)»"),
    "german-occidentalist-27": (1935, "the typed heading «3. Jahrgang — 1. Februar 1935 — Nr. 3 (27)»"),
    "german-occidentalist-28": (1935, "the typed heading «3. Jahrgang — 15. Februar 1935 — Nr. 4 (28)»"),
    "german-occidentalist-29": (1935, "the typed heading «3. Jahrgang — 1. März 1935 — Nr. 5 (29)»"),
    "german-occidentalist-30": (1935, "the typed heading «3. Jahrgang — 15. März 1935 — Nr. 6 (30)»"),
    "german-occidentalist-31": (1935, "the typed heading «3. Jahrgang — 1. April 1935 — Nr. 7 (31)»"),
    "german-occidentalist-32": (1935, "the typed heading «3. Jahrgang — Am 1. Mai 1935 — № 8 (32)»"),
    "german-occidentalist-33": (1935, "the typed heading «3. Jahrgang — Am 15. Mai 1935 — № 9 (33)»"),
    "german-occidentalist-34": (1935, "the typed heading «3. Jahrgang — Am 1. Juni 1935 — № 10 (34)»"),
    "german-occidentalist-35": (1935, "the typed heading «3. Jahrgang — Am 15. Juni 1935 — № 11 (35)»"),
    "german-occidentalist-36": (1935, "the typed heading «3. Jahrgang — Am 1. Juli 1935 — № 12 (36)»"),
    "cosmoglotta-ru-cg289-cg289": (2000, "the typed heading «Estive 2000»"),
    "cosmoglotta-ru-cg290-cg290": (2000, "the typed heading «Autun 2000»"),
    "cosmoglotta-ru-cg292-cg292": (2001, "the typed heading «April - Junio 2001»"),
    "cosmoglotta-ru-cg298-cg298": (2003, "the typed heading «Januar - marte2003»"),
    "cosmoglotta-ru-cg299-cg299": (2003, "the typed heading «April - junio 2003»"),
    "cosmoglotta-ru-cg300-cg300": (2003, "the typed heading «Juli - Decembre 2003»"),
    "cosmoglotta-ru-cg301-cg301": (2004, "the typed heading «Januar - April 2004»"),
    "cosmoglotta-ru-cg302-cg302": (2004, "the typed heading «May - August 2004»"),
    "cosmoglotta-ru-cg302a-cg302a": (2004, "the typed heading «May - August 2004»"),
})
# THE TEMEROV LISTS (Miles, 2026-11-28, the item-table input of Ezri's signed born-digital lines
# ocr/lines/BORN-DIGITAL-LINES-2026-11-28-SIGNED-temerov-lists.txt): the six lists of volapuk.temerov.org's «Volapükanef»
# (diplomas, examiners, clubs) open on a year heading of the list («Yel 1891id», «Yel 1882id»), not a year of writing; the
# site, a modern compilation, prints no date of its own (the spider's pages of 2026-11-24 searched). No year; the kind
# SECONDARY by WEB below
TEMEROV_LISTS = ("temerov-lised-julanas", "temerov-lised-tidanas", "temerov-lised-tidalas", "temerov-lised-profasoranas",
                 "temerov-lised-xamanas", "temerov-lised-klubas")
TEXT_READ.update({it: (None, "the first line «Yel NNNNid» is the list's year heading, not its writing; the site prints no date")
                  for it in TEMEROV_LISTS})
WEB.update({it: (None, "SECONDARY", "volapuk.temerov.org's «Volapükanef» list, a modern compilation of the diplomas, examiners "
                 "and clubs (1881–1931), saved by Miles's spider 2026-11-24; no date on the site, so SECONDARY")
            for it in TEMEROV_LISTS})
# Kongresa libro (ÖNB 701635-B): the file number is the Universal Congress's number (.03 prints «TRIA UNIVERSALA
# KONGRESO», .07 «Sepa Universala Kongreso», checked 2026-10-09 17:1x); the cover sheet's «Jahr: 1905» is the series'
# first year, not the book's. Congress years: 1–10 = 1905–1914, 11 = 1915, 12 = 1920, 13 = 1921, 14 = 1922.
KONGRESA = re.compile(r"kongresa\.libro\.(\d\d)")
UK_YEAR = {**{n: 1904 + n for n in range(1, 12)}, 12: 1920, 13: 1921, 14: 1922}
IMPRINT = re.compile(r"©|\(c\)\s*\d|copyright|isbn|eldonis|eldonejo|presejo|presis|verlag|druck(?:erei)?\b|imprimerie|imprimé|"
                     r"printed (?:by|in)|published by|tipografia|tipografio|nyomda|drukarnia", re.I)   # imprint words only (a city
                     # name alone caught running text: Neves's Parnaso «1906» from a bibliography, the run of 14:0x)
YEAR = re.compile(r"(?<![\d.,/])(18[5-9]\d|19\d\d|20[0-2]\d)(?![\d.,/])")
DOCS = re.compile(r"dokument|leter|korespond|protokol|raport|cirkuler|memora|oficiala|letters|briefe|correspondance", re.I)
PART = re.compile(r"^\d\d[A-Z]?(?:-\d\d)?_(?:ENCYCL|ANTOL|COUVERTURE)|^00_COUVERTURE")


# Rows a reader returned under a neighbour's number: (readers' folder, batch, row as returned) → the file it describes.
# Found 2026-10-09 by testing each row's year against its own excerpt file; each pair's quotes and year are in the other
# file and not in its own. The returns stay as filed; the fix is applied here.
ROW_FIXES = {("item-dates-2026-10-09", "b10", "369"): "370", ("item-dates-2026-10-09", "b10", "370"): "369",
             ("item-dates-2026-10-09-periodicals", "p02", "078"): "079", ("item-dates-2026-10-09-periodicals", "p02", "079"): "078",
             ("item-dates-2026-10-09-periodicals", "p04", "133"): "134", ("item-dates-2026-10-09-periodicals", "p04", "134"): "133",
             ("item-dates-2026-10-09-periodicals", "p04", "144"): "145", ("item-dates-2026-10-09-periodicals", "p04", "145"): "144"}


def reads(folder):
    """item → (published, written, work, title, evidence) from the readers' returns (KEY.tsv + b*.return.md, filed
    verbatim): Read-only readers of each item's first 4 and last PDF page (2026-10-09; the automatic imprint test was
    unsafe)."""
    if not folder or not os.path.isdir(folder): return {}
    key = {l.split("\t")[0]: l.rstrip("\n").split("\t")[2] for l in open(os.path.join(folder, "KEY.tsv"), encoding="utf-8")}
    out = {}
    fo = os.path.basename(os.path.normpath(folder))
    for f in sorted(glob.glob(os.path.join(folder, "*.return.md"))):
        batch = os.path.basename(f).split(".")[0]
        for l in open(f, encoding="utf-8"):
            m = re.match(r"\|\s*(\d{3})\s*\|(.*)", l)
            n = m and ROW_FIXES.get((fo, batch, m.group(1)), m.group(1))
            if m and n in key:
                c = [x.strip() for x in m.group(2).split("|")]
                out[key[n]] = (c + [""] * 5)[:5]
    return out


def first_year(s):
    m = re.search(r"(?<!\d)(1[5-9]\d\d|20[0-2]\d)(?!\d)", s or "")
    return int(m.group(1)) if m else None


# The Idists' cutoff (the editor ruled on 2026-10-09 that for Idists, as opposed to Esperantists, the cutoff is 1931, the
# relaunch of Progreso; at 17:0x, that a separate date cutoff be applied for Ido specifically, granting that there are
# problems (such items are primary for Idists, secondary for Esperantists before the schism) that cannot be adjudicated): an item whose primary language is Ido (the
# newest OCR-TEXT-LANGUAGES table) is PRIMARY if written before 1931; every other item in 1914 or before (cut 1915).
# THE OCCIDENTAL CUTOFF (the editor ruled on 2026-10-10, 17:3x, that the Idist rule, up to 1931, apply to Occidental as
# well): Occidental items too are PRIMARY if written before 1931.
# Born-digital Occidental texts are not in the language table, so they are named: Cosmoglotta and Kosmoglott.
# (German Occidentalist, 2026-11-18, Miles: an Occidental bulletin, typed texts)
OCC_BD = re.compile(r"^(cosmoglotta|kosmoglott|german-occidentalist)-")
# NOVIAL too (the editor 2026-10-10 17:5x, to): Novial items are PRIMARY
# if written before 1931. The language table records Novial for Mondo 1930–31, Mondo 1932 and Novialiste (its RULED,
# «occidental» → «novial», approved by the editor: the gate has no Novial model and reported Occidental).
NOVIAL = set()


def ido_items():
    """items under the 1931 cutoff: primary language Ido, Occidental, Novial or Latino sine flexione (the newest language table), and the named
    born-digital Occidental texts"""
    tabs = sorted(glob.glob(os.path.join(G, "OCR-TEXT-LANGUAGES-20*.tsv")))
    out = set()
    for l in (open(tabs[-1], encoding="utf-8") if tabs else []):
        x = l.rstrip("\n").split("\t")
        if not l.startswith("#") and len(x) > 1 and x[1].split(",")[0] in ("ido", "occidental", "novial", "latino-sine-flexione"): out.add(x[0])   # Peano's Interlingua: the 1931 cutoff as for Ido, Occidental and Novial (approved by the editor, 2026-10-11 03:1x)
    return (out - NOVIAL) | set(TOPIC)


# THE TOPIC RULING (the editor ruled on 2026-10-10, 18:2x, that a text ABOUT Ido, Occidental or Novial, in any language,
# takes the 1931 cutoff; at 18:3x the editor approved making the four below primary). Found by a title search of the items written
# 1915–1930; also three Ido texts whose language rows are empty (the gate gave no reading), so the language rule missed
# them. A magazine issue with an Ido polemic inside cannot be found by title.
TOPIC = {
    "Problem Of An International Auxiliary Language, The - Luther H. Dyer": "Dyer 1923, in English, about Ido",
    "extrakt": "Beaufront, Linguala studiuri (1927), in Ido",
    "lalibropriesther": "Kofman, La libro pri Esther (1925), in Ido",
    "Quar-Rakonti-da-Maupassant": "Maupassant, tr. Houillon (1926), in Ido",
    # THE 1931 RULE WIDENED (approved by the editor, 2026-10-11 11:18; the dowse runbook, an internal record, not
    # published): items written in Ido, Occidental, Novial or Latino sine flexione, or by
    # those movements about their language, before 1931, are PRIMARY; such items are named here by hand.
    "dyer-problem-ido-1923": "Dyer 1923, in English, about Ido (the born-digital copy of the scan above)",
    "jespersen-1928-an-international-language": "Jespersen, An International Language (1928), in English, about Novial",
}


ENCYCL = re.compile(r"ENCYCL|ENCYL_|^00_COUVERTURE")   # Künzli, Svisa Enciklopedio Planlingva, filed in pieces


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    ap.add_argument("--reads", action="append", default=[], help="a readers' folder (KEY.tsv, *.return.md); repeatable")
    # a new batch's items have no row in the committed table, so no dates: a first table written elsewhere is read instead
    # (2026-11-07, cupel23's C13: the table is replaced only when committed, so the first pass cannot go to its fixed name)
    ap.add_argument("--table", default=os.path.join(G, "OCR-ITEM-TABLE.tsv"), help="the item table to read (default: geniza's)")
    a = ap.parse_args()
    R = {}
    for fo in a.reads: R.update(reads(fo))
    if os.path.exists(a.out): sys.exit(f"--out {a.out} exists: choose a new name")
    PS = _mod("ps", "ocr-page-sequence.py"); K = _mod("ks", "kapis-share-tables.py")
    rows = K.rows(a.table)
    # born-digital items (2026-10-10): rows of their own even before the item table has them; dated from the text's header
    sys.path.insert(0, HERE); import born_digital_lines as BDL
    BD = BDL.lists("proposed"); have = {r["item"] for r in rows}
    rows += [{"item": it, "title_key": it, "year": ""} for it in sorted(BD) if it not in have]
    runs = collections.Counter(r.get("title_key", "") for r in rows)
    out, stats = [], collections.Counter()
    IDO = ido_items(); REU = reu_years(); cut = lambda it: 1931 if (it in IDO or OCC_BD.match(it)) else 1915
    # THE FLOOR (the editor 2026-10-18 03:2x, cupel15 C10;
    # 2026-10-25 12:3x, ruled by the editor, to carrying it here rather than in each scope file):
    # written before 1887 → SECONDARY, whatever the language (Volapük's first years, 1880–1886, above all).
    FLOOR = 1887
    kind_of = lambda it, y: "PRIMARY" if FLOOR <= y < cut(it) else "SECONDARY"
    for r in rows:
        it = r["item"]
        # a periodical issue dated by its own year; one with none is read too; and one RULED (2026-10-17: a «1922» file of
        # Kosmoglott that is a c. 1972 plan of the run was skipped as dated by its year, so its ruling never applied)
        if K.periodical(r, runs) and r.get("year") and it not in RULED: continue
        y, how, ev = None, "none", ""
        if it in RULED and RULED[it][0]:
            y, how, ev = RULED[it][0], "ruled", RULED[it][2]
        elif r.get("year"):
            y, how, ev = int(r["year"]), "table", "the item table's year"
        else:
            m = YEAR.findall(it)
            if m: y, how, ev = int(m[-1]), "name", f"«{m[-1]}» in the file name"
        wr = None
        if PRESS.match(it) and it in BD:
            how, ev = "list", PRESS_EV
        elif it in BD and not (it in RULED and RULED[it][0]):
            hw, hp, hev = BDL.header_years(BDL.text_path(BD[it]))
            if hw or hp:
                y, how = (hw or hp), ("text header" if hw else "text header (edition)")
                ev = "the text's own header: " + "; ".join(f"«{x}»" for x in hev)
                if hw and hp and hp > hw: ev += f" (written {hw}, this edition {hp})"
            else:   # no Tekstaro header: the year in the text's first line (Cosmoglotta: «Cosmoglotta A 38 (jan-feb 1927)»)
                first = BDL.blocks(open(BDL.text_path(BD[it]), encoding="utf-8").read())[:1]
                # not a line that credits OUR transcription: its year is the transcriber's, not the text's (found 2026-10-16:
                # devjatnin-malhimno-postcard was dated 2026 by its text heading, but 2026 is our transcription; the card is c. 1921)
                if first and re.search(r"(?i)transcri(bed|ption)", first[0][2]): first = []
                m = BDL.YEAR.search(first[0][2]) if first else None
                if m:
                    y, how, ev = int(m.group(1)), "text heading", f"the text's first line: «{first[0][2][:90]}»"
            if it in REU:   # written no later than published: the earlier of REU's imprint and the file name's year
                ny = [int(v) for v in YEAR.findall(it)]
                y = min([REU[it][0]] + ny); how = "REU catalogue"   # a span in the name («1887_1888»): its first year
                ev = REU[it][1] + (f"; the file name's {min(ny)} is earlier" if ny and min(ny) < REU[it][0] else "")
            if it in TEXT_READ:
                y, how, ev = TEXT_READ[it][0], "text read", TEXT_READ[it][1]
        if y is None and ENCYCL.search(it):
            y, how, ev = 2006, "ruled", ("Künzli, Svisa Enciklopedio Planlingva, 2006 by its title pages («La Chaux-de-Fonds 2006»; "
                                         "«Imprimerie Messeiller, Neuchâtel (Suisse) 2006»); the editor ruled on 2026-10-09 that the date "
                                         "is recoverable")
        mk = KONGRESA.fullmatch(it)
        if mk and int(mk.group(1)) in UK_YEAR:   # before the reader: its catalogue year is the series' first year
            y, how, ev = UK_YEAR[int(mk.group(1))], "congress-number", (f"Kongresa libro of the {int(mk.group(1))}th Universal "
                         f"Congress (the file number; .03 and .07 print the congress's ordinal); not the ÖNB «Jahr: 1905»")
        itn = _ud.normalize("NFC", it)
        if y is None and itn in WEB:
            wy, _, wev = WEB[itn]; ev = wev
            if wy: y, how = wy, "web"
            else: how = "web-kind"
        if y is None and it in ARCHIVE_ORG and how != "web-kind":
            ay, _, ident, aev = ARCHIVE_ORG[it]
            ev = f"archive.org record https://archive.org/details/{ident}: {aev}"
            if ay: y, how = ay, "archive.org"
            else: how = "archive.org-kind"
        if it in R and how not in ("archive.org", "archive.org-kind", "congress-number", "web", "web-kind"):
            pub, w_, work, title, evr = R[it]
            # a RULED year is final: the readers' «written» year does not override it (2026-11-03: «1622», Molière's birth,
            # had stood as the year written of Gross's 1926 translation)
            wr = first_year(w_) if w_ and w_.upper() != "SAME" and not (it in RULED and RULED[it][0]) else None
            unknown = pub.upper().startswith("UNKNOWN")
            sig = re.search(r"Signatur:[^»]*?\d{6}-[A-Z]\.(?:[A-Z]+\.)?(\d{4})", evr)   # an ÖNB shelfmark ends in the volume's year
            if y is None and unknown and sig:
                y, how, ev = int(sig.group(1)), "read-catalogue", (f"{work}; {title}; {evr} (the shelfmark's year; the reader "
                                                                    f"left it «{pub}»; a library catalogue record, not the item)")
            elif y is None and first_year(pub) and not unknown:
                weak = " (a library catalogue record, not the item)" if re.search(r"ONB|catalogue|cover sheet|Jahr:|Signatur", pub + evr, re.I) else ""
                inf = re.search(r"inferred|worked out|from its own text|contents point", pub, re.I)
                y, how, ev = first_year(pub), "read" + ("-catalogue" if weak else "-inferred" if inf else ""), f"{work}; {title}; {pub}; {evr}{weak}"
            elif y is None:
                how, ev = "read-none", f"{work}; {title}; the reader: «{pub}», {evr}"
            if wr and y and wr > y: wr = None   # a «written» later than published is a later revision, not earlier writing
        if y is None and it not in R:
            pg = PS.item_pages(it)
            for p_, t_ in WD.library_texts(it).items():   # a withdrawn library page's metadata, from the store (2026-11-04)
                if not pg.get(p_, "").strip(): pg[p_] = t_
            if pg:
                ks = sorted(pg); look = ks[:4] + ks[-1:]   # the title pages and the last page (colophon)
                imp, tit = [], []
                for p in look:
                    for l in pg[p].splitlines():
                        ys = [int(v) for v in YEAR.findall(l)]
                        if not ys: continue
                        if IMPRINT.search(l): imp.append((max(ys), p, l.strip()[:90]))
                        elif p in ks[:4] and len(l.strip()) <= 40: tit.append((max(ys), p, l.strip()[:90]))
                if imp:
                    y, p, l = max(imp); how, ev = "imprint", f"PDF p. {p}: «{l}»"
                elif tit:
                    y, p, l = max(tit); how, ev = "page", f"PDF p. {p}: «{l}»"
        yw = wr or y   # the editor
        kind = "SECONDARY" if (PRESS.match(it) and it in BD) else RULED[it][1] if it in RULED and RULED[it][1] else WEB[_ud.normalize("NFC", it)][1] if (_ud.normalize("NFC", it) in WEB and WEB[_ud.normalize("NFC", it)][1] and not yw) else ARCHIVE_ORG[it][1] if (it in ARCHIVE_ORG and ARCHIVE_ORG[it][1] and not yw) else (kind_of(it, yw) if yw else "")
        late = (it in IDO or OCC_BD.match(it)) and yw and 1915 <= yw < 1931 and not (it in RULED and RULED[it][1])
        if late: stats["ido-cutoff"] += 1
        flag = ("Ido/Occidental/Novial cutoff 1931" if late else "")
        flag = "; ".join(x for x in (flag, ("written earlier: %d" % wr) if wr else ("documents?" if (y and y >= 1915 and DOCS.search(it) and it not in RULED and it not in R) else "")) if x)
        if it in RULED and not RULED[it][0]: how, ev = "ruled", RULED[it][2] + (f"; {ev}" if ev else "")
        out.append([it, str(yw or ""), how, kind, flag, ev.replace("\t", " ").replace("\n", " ")]); stats[how] += 1
    # parts of one work: the year their parts agree on (most common), for parts with none
    parts = [o for o in out if PART.match(o[0])]
    agreed = collections.Counter(o[1] for o in parts if o[1])
    if agreed:
        yy = agreed.most_common(1)[0][0]
        for o in parts:
            if not o[1]:
                o[1], o[2], o[3] = yy, "part", kind_of(o[0], int(yy))
                o[5] = f"a part of a work filed in pieces; its parts give {yy}"; stats["part"] += 1; stats["none"] -= 1
    # an undated periodical issue: its kind from its run's dated issues, when the whole run falls on one side of 1914
    # (a run = title keys equal in their letters, so «posta-mundi-39» joins «posta_mundi»; a key of digits only, from
    # numbered file names, is no run). The reader's own clue years come first.
    byit = {r["item"]: r for r in rows}
    rk = lambda r: re.sub(r"[^a-z]", "", (r.get("title_key") or "").lower())
    runyears = collections.defaultdict(list)
    for r in rows:
        if K.periodical(r, runs) and rk(r) and first_year(r.get("year")): runyears[rk(r)].append(first_year(r["year"]))
    for o in out:
        if o[1] and rk(byit[o[0]]): runyears[rk(byit[o[0]])].append(int(o[1]))
    for o in out:
        r = byit[o[0]]
        if o[1] or o[3] or not K.periodical(r, runs): continue
        clue = [int(v) for v in re.findall(r"(?<!\d)(1[5-9]\d\d|20[0-2]\d)(?!\d)", R.get(o[0], [""] * 5)[0] + " " + R.get(o[0], [""] * 5)[4])]
        # the years agree when every one gives the same kind (the floor of 1887 and the cutoff both count)
        if clue and len({kind_of(o[0], v) for v in clue}) == 1:
            o[3] = kind_of(o[0], clue[0])
            o[4] = f"undated; kind from the reader's clue years, {min(clue)}–{max(clue)}"; stats["clue-kind"] += 1; continue
        ys = runyears.get(rk(r), [])
        if ys and len({kind_of(o[0], v) for v in ys}) == 1:
            o[3] = kind_of(o[0], ys[0])
            o[4] = f"undated; kind from its run's dated issues, {min(ys)}–{max(ys)}"; stats["run-kind"] += 1
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("# GENERATED by tools/ocr-item-dates.py. Do not hand-edit — re-run it (rulings go in its RULED table). "
                "written = a year of publication unless «ruled»; kind by the editor's rule: before 1887 SECONDARY, 1887 to 1914 PRIMARY (Ido/Occidental/Novial items: before 1931), later "
                "SECONDARY, exceptions only as ruled; «documents?» = a later edition of what may be earlier writing.\n")
        f.write("item\twritten\tevidence\tkind\tflag\twhat it rests on\n")
        for o in sorted(out): f.write("\t".join(o) + "\n")
    print(f"{len(out)} items (books, and periodical issues with no year of their own) → {a.out}; " + ", ".join(f"{k} {v}" for k, v in stats.most_common()))


if __name__ == "__main__":
    main()
