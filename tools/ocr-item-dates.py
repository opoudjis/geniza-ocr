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
    # 2026-12-24, cupel35 (Miles; the kind left to the date rule and the signed lines): books with no year in the name, or a wrong one
    'ludovikito-la-franca-periodo': (1988, None, 'La franca periodo de Esperanto kaj Louis de Beaufront: the title page'),
    'ludovikito-leteroj-de-sebert': (1990, None, 'Leteroj de Sebert al Ludoviko: detala raporto pri la Delegacia afero: the title page'),
    'ludovikito-kial-ludoviko-abdikis': (1990, None, 'Kial Ludoviko abdikis? Leteroj de Sebert al Ludoviko: the title page'),
    'ludovikito-postrikolto-de-ludovikajhoj': (1985, None, 'Postrikolto de ludovikaĵoj: the title page'),
    'ludovikito-preparado-de-la-bulonja-kongreso': (2011, None, "La preparado de la bulonja kongreso: laŭ korespondaĵoj ĉirkaŭ Michaux: the disc's year; the work prints none"),
    'ludovikito-carlo-bourlet-kaj-la-revuo': (1992, None, 'Carlo Bourlet kaj la revuo: the title page'),
    'ludovikito-1917-forpasis-nia-majstro': (1991, None, '1917, forpasis nia majstro: the second part of Eĉ jarcento ne sufiĉis, 1991'),
    'ludovikito-dummilitaj-esperoj': (1991, None, 'Dummilitaj esperoj: the supplement to PVZ, kajero 10-bis, 1991'),
    'banet-fornalowa-antoni-grabowski': (2002, None, 'Antoni Grabowski: eminenta Esperanto-aganto: the imprint, the 2nd edition'),
    'hoen-emile-peltier': (1963, None, "Emile Peltier, apostolo de katolika esperantismo: the imprint; the booklet itself, IKUE's edition of 2024 being hoen-1963-emile-peltier"),
    'emanuelsson-valdemar-langlet-1999': (2002, None, "Valdemar Langlet – en glömd hjälte?: the 3rd, revised edition of 2002; «1999» in the name is the first edition's"),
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
    "item-1328": (1904, None, "L'Esperantista (Itala Societo), Jaro 2, no. 8, August 1904 (the Bitoteko record, sources/web-2026-11-11-bitoteko/MANIFEST.tsv; found by Quark 2026-12-22; the tool's own guess was 1921)"),
    "item-1365": (1919, None, "Itala Esperantisto, Jaro V, no. 2, April–July 1919 (the masthead «APRILO JULIO 19[1]9»; its page 1 prints a letter of 25 June 1919); CORRECTED 2026-12-22 (Quark, Miles) from 1915, reckoned from Jaro IV = 1914: the journal paused in the war"),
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
# CUPEL 29'S BORN-DIGITAL HALF (Ezri, 2026-12-10 02:4x; the editor 02:3x; the items of
# ocr/lines/BORN-DIGITAL-LINES-2026-12-09-SIGNED-c29bd-*.txt, batch 104). The tool's own guesses read years out of the
# running text (a Wikipedia page took its subject's birth year, and Zamenhof's pages «1908» as PRIMARY), so each item's
# year is the one its text dates itself by, read by Ezri: every page of Wikipedia the snapshot of 2026-12-09; each issue
# of Esperantologio / Esperanto Studies by its own head, its covers with it; GIL's Beiheft 17 by its imprint (2010).
# All SECONDARY, written after 1914. With no date of its own (the lingviko.net articles, the Ahtna pages): no year, the
# kind SECONDARY by WEB, as the Temerov lists. Wickersham's diaries (1900–1941) are left out of this rule: their kind is
# each page's own date, to be ruled.
def _c29_items(group, rev=""):
    p = os.path.join(G, "ocr", "method", f"born-digital-spec-c29bd-{group}-2026-12-09{rev}.tsv")
    return [l.split("\t")[0] for l in open(p, encoding="utf-8").read().splitlines()[1:] if l.strip()] if os.path.exists(p) else []
_C29_WHY = "Ezri's reading of the text's own date, 2026-12-10 (the editor)"
RULED.update({it: (2026, "SECONDARY", f"a Wikipedia page of the snapshot of 2026-12-09 (cupel 29); {_C29_WHY}")
              for it in _c29_items("wikipedia", "-r2")})
_C29_EES = {"ees1": 1999, "ees2": 2001, "ees3": 2005, "ees4": 2009, "ees5": 2011, "ees6": 2013, "ees7": 2015, "ees8": 2018}
RULED.update({it: (_C29_EES[it.split("-")[1][:4]], "SECONDARY", f"Esperantologio / Esperanto Studies, nova serio "
              f"{it.split('-')[1][3]}, the issue's head ({_C29_EES[it.split('-')[1][:4]]}); {_C29_WHY}")
              for it in _c29_items("ees")})
RULED.update({it: (2010, "SECONDARY", f"Interlinguistische Informationen, Beiheft 17 (GIL, Berlin 2010); {_C29_WHY}")
              for it in _c29_items("gil17")})
# BATCH 102'S LORENZ AND POSTNIKOV PAGES (Miles 2026-12-10 02:5x, on Ezri's note 02:4x: the tool's guesses ruled where wrong;
# the right ones left to it: denik 2018, the article's own timestamp; rodina 2026, its address's date)
_B102_WHY = "Miles's reading of the page, 2026-12-10, on Ezri's note (Ezri’s note asked that any wrong dates be corrected by a ruling in ocr-item-dates.py)"
RULED.update({
    "esperantaretradio-2017-08-francisko-valdomiro-lorenz": (2017, "SECONDARY", f"the post of August 2017 (its address, /2017/08/); the «2021» heading the tool took is another post of the blog's feed; {_B102_WHY}"),
    "openlist-postnikov-aleksandr-alekseevich-1880": (None, "SECONDARY", f"no year of the page found; the «1880» of its address is A. A. Postnikov's birth year, not the page's; {_B102_WHY}"),
    "pt-wikipedia-francisco-lorenz": (2023, "SECONDARY", f"the page's «7 de junho de 2023» (its last edit), fetched 2026-12-01; {_B102_WHY}"),
})
# RULED WITH NO YEAR (Ezri 2026-12-10 09:3x, a dry run: «RULED with year None falls through to the name step … so the
# dates file still says 1880, labelled «ruled»»; a None year elsewhere means a kind-only ruling, so it cannot change):
# these items have NO year, and no later step (the name, the text header, the reader, the pages) may give them one
NO_YEAR = {"openlist-postnikov-aleksandr-alekseevich-1880"}
# cupel 31's two clippings with no catalogue date (Miles, 2026-12-13 00:2x): the page step read the agency slip's printed
# «Fondé en 1889» as 131866F5-0079's year, so both were RULED undated (NO_YEAR) until the editor ruled; he accepted
# Ezri's readings at 00:2x, both 1913 (the kind by the rule: PRIMARY)
RULED.update({
    "onb-hachette-13192704-0028": (1913, None, "no date in the ÖNB catalogue; Bourlet's obituary, Jornal do Commercio (Rio), his death «12 de Agosto do corrente anno», so 1913 (Ezri's reading; the editor accepted it 2026-12-13 00:2x)"),
    "onb-hachette-131866F5-0079": (1913, None, "no date in the ÖNB catalogue (the agency slip's «Fondé en 1889» is not its year); after 1908 by its text, 1913 by its folder's neighbours, Mappe 36, all 1913 (Ezri's reading; the editor accepted it 2026-12-13 00:2x)"),
})
RULED.update({
    "orcasonian-dave-richardson-book-on-orcas-pioneer": (2009, "SECONDARY", f"the post's byline, «July 6th, 2009»; {_C29_WHY}"),
    "orcasonian-jim-geoghegan-exhibit": (2013, "SECONDARY", f"the post's byline, «June 25th, 2013»; {_C29_WHY}"),
    "alaska-state-library-finding-aid-598": (2019, "SECONDARY", f"the finding aid's date, «2019 June»; {_C29_WHY}"),
    "archives-west-geoghegan-papers-0718": (2014, "SECONDARY", f"the finding aid's «2014 (Last modified: 4/29/2020)»; not the papers' 1936; {_C29_WHY}"),
    "wickersham-2009-old-yukon-pp257-262": (1938, "SECONDARY", f"Wickersham's Old Yukon, written for its first edition of 1938, read in Cole's of 2009; {_C29_WHY}"),
    "salinas-monteagudo-kritikoj-de-kabe": (2026, "SECONDARY", f"the post's date, «30 Aŭgusto 2026»; {_C29_WHY}"),
    "morgan-1998-good-time-girls": (1998, "SECONDARY", f"the e-book's first edition, 1998; {_C29_WHY}"),
    "richardson-2010-usona-esperantisto-geoghegan": (2010, "SECONDARY", f"Usona Esperantisto 2010:3; {_C29_WHY}"),
    "balliol-library-2020-load-of-old-babel-aleut": (2020, "SECONDARY", f"the blog post of 2020-05-08; {_C29_WHY}"),
    "alaskan-history-2020-sept-oct-pp36-39": (2020, "SECONDARY", f"Alaskan History, Sept-Oct 2020; {_C29_WHY}"),
    "schonemann-behrens-2021-alfred-hermann-fried": (2021, "SECONDARY", f"Brill, 2021; {_C29_WHY}"),
    "pola-esperantisto-2007-n003-kabe": (2007, "SECONDARY", f"Pola Esperantisto 2007, n-ro 3; {_C29_WHY}"),
})
_C29_UNDATED = {"lingviko-wacha-antau-sosurumo": "lingviko.net's article, undated (its latest citation 1997)",
                "lingviko-ratkai": "lingviko.net's article on Ido in Hungary, undated",
                "ahtna-dictionary-p10-p471": "the Ahtna dictionary's pp. 10 and 471, the editor's paste; the dictionary's year not read"}
TEXT_READ.update({it: (None, f"{why}: its years are its subject's, not its writing") for it, why in _C29_UNDATED.items()})
WEB.update({it: (None, "SECONDARY", f"{why}; written after 1914, so SECONDARY; {_C29_WHY}") for it, why in _C29_UNDATED.items()})
# Wickersham's diaries RULED 2026-12-10 02:4x (the editor): the item takes the diaries' first
# year, so PRIMARY by the rule; each page's own year is in ocr/runs/OCR-PAGE-DATES-2026-12-10.tsv (tools/ocr-page-dates.py
# wickersham_diaries(), the page's heading «Diary N, YYYY»), so the pages from 1915 on are SECONDARY page by page
RULED["wickersham-diaries-1900-1941"] = (1900, None, "Wickersham's diaries, written day by day 1900–1941: the item the first "
    "year; every page dated by its own heading in OCR-PAGE-DATES-2026-12-10 (the editor 2026-12-10)")
# cupel 29's scan half (Miles, 2026-12-10 14:2x, read from each text, for its dowse): years the name or a page misgave
RULED.update({
    "waringhien-1887-kaj-la-sekvo": (1990, "SECONDARY", "Waringhien, «1887 kaj la sekvo…», 2-a eldono (Antverpeno: Flandra Esperanto-Ligo, 1990; its title page, PDF 3; the first edition 1979 under another title): the «1887» of the title, not its year; CORRECTED 2026-12-10 16:3x (Miles) from 1980, a misreading, when the siglum was filled"),
    "kolker-vojagxo-en-esperantolando": (2026, "SECONDARY", "Kolker, Vojaĝo en Esperanto-lando, 4-a eldono (Pizo: Edistudio, «© 2026», PDF 5; earlier editions 1992, 2002, 2005); CORRECTED 2026-12-10 16:3x (Miles) from 2005, the third edition's year, when the siglum was filled"),
    "Albert Saint-Martin _ militant d'avant-garde (1865-1947) _ -- Larivière, Claude , 1948- -- Collection Luttes ouvrières, Laval, Québec, tirage de -- isbn13 9782890350069 -- 103add48bf38fb9783171df34582675b -- Anna’s Archive":
        (1979, "SECONDARY", "Larivière, Albert Saint-Martin, militant d'avant-garde: «Dépôt légal : Bibliothèque nationale du Québec, 4e trimestre 1979»; the name's 1865 is his birth"),
    "Marvels _ the life of Clarence Bicknell _ botanist, -- Lester, Valerie Browne, 1939- author -- Kibworth Beauchamp, 2018 -- Kibworth Beauchamp _ -- isbn13 9781789014945 -- 21f28c3726d18b653721c8d8cfabc416 -- Anna’s Archive":
        (2018, "SECONDARY", "Lester, Marvels (Kibworth Beauchamp: Matador, 2018); the name's 1939 is the author's birth"),
    "Reign of terror _ the Budapest memoirs of Valdemar Langlet -- Langlet, Valdemar, 1872-1960; Translation of_ Langlet, -- Open Road Integrated Media, -- isbn13 9781620878095 -- 2110962e1a254eda1f54ffaeb69f224c -- Anna’s Archive":
        (2012, "PRIMARY", "Langlet, Reign of Terror, the English translation «Copyright © Valdemar Langlet, 2012» of memoirs of 1944-1945 (Verk och dagar i Budapest, Stockholm 1946); the name's 1872 is his birth; PRIMARY ruled as a first-person memoir (the editor 2026-12-10 15:3x, cupel 29 C10, then approved for Deligny and Langlet)"),
    "Deligny_-_Mia_esperantista_vivo,_1943": (1943, "PRIMARY", "Deligny, Mia esperantista vivo (1943); PRIMARY ruled as a first-person memoir (the editor 2026-12-10 15:3x, cupel 29 C10, as Langlet)"),
    "privat-rolland-bon-voisinage-1977": (1977, "PRIMARY", "Privat and Rolland, Bon voisinage (1977), their letters from 1910; PRIMARY ruled (the editor 2026-12-10 15:3x, cupel 29 C10)"),
    "fragmentsofautob00mosciala": (1899, None, "Felix Moscheles, Fragments of an Autobiography (London: Nisbet, 1899), siglum Mosch1899"),
    "inbohemiawithdum00moscrich": (1896, None, "Felix Moscheles, In Bohemia with Du Maurier (London: Fisher Unwin, 1896), siglum Mosch1896"),
    "370128062-Laboro16": (1913, None, "Laboro (Madrid), the Ido paper, its masthead «Madrid, Julio-Oktobro 1913 N.» 16-17"),
    "370129393-Laboro19": (1914, None, "Laboro (Madrid), the Ido paper, its masthead «Madrid, Januaro-Februaro 1914 N.» 19"),
})

# The web fetches' first two batches, eight typed studies (Miles, 2026-12-22; signed by the editor 18:23 and 18:25:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-22-SIGNED-web-histories-1.txt and -web-studies-2.txt): each year from its signed line
RULED.update({
    "hoen-1963-emile-peltier": (1963, "SECONDARY", "Hoen, Emile Peltier, apostolo de katolika esperantismo (Tilburg: Piet Smits, April 1963); the text is the IKUE's typed re-edition of 2024"),
    "halladay-2025-esperanto-india": (2025, "SECONDARY", "Halladay, The Historical Journal 68 (2025), 1159–1184"),
    "nygaard-socialismens-verdenssprog": (2020, "SECONDARY", "Nygaard, Arbejderhistorie; the PDF made in May 2020"),
    "gomes-2012-esperantismo-portugal": (2012, "SECONDARY", "Gomes, O Esperantismo em Portugal (master's thesis, ISCTE, Lisboa, 2012)"),
    "tark-2025-edgar-von-wahl": (2025, "SECONDARY", "Tark, Keel ja Kirjandus, 2025"),
    "gordin-2022-einsteinian-language": (2022, "SECONDARY", "Gordin, The British Journal for the History of Science 55 (2022), 145–165"),
    "imerlishvili-2025-beyond-words": (2025, "SECONDARY", "Imerlishvili, Beyond Words (Laidlaw Scholars, University of St Andrews, August 2025)"),
    "minnaja-2006-contributi-lombardi": (2006, "SECONDARY", "Minnaja, Contributi lombardi alla letteratura esperanto (talk, Milano, 11 November 2006)"),
})
# The web fetches' third batch, four texts (Miles, 2026-12-22; signed by the editor 21:59:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-22-SIGNED-web-histories-3.txt); two pages carry no date and get none
RULED.update({
    "esperanto-cz-osobnosti": (2026, "SECONDARY", "Český esperantský svaz, «Osobnosti», a living text, undated (people to 2021): the year it was saved, 2026-12-19 and -22"),
    "eitner-dresden-1918-1935": (None, "SECONDARY", "Eitner, «Esperantogeschichte im Raum Dresden»: a web page with no date; the name's 1918–1935 are its subject"),
    "wollenberg-berliner-esperanto-geschichte": (None, "SECONDARY", "Wollenberg, on the history of Esperanto in Berlin: no date; not before 1999, the latest year it names"),
    "gacond-1968-historio-volapuk": (1968, "SECONDARY", "Gacond, «Historio pri la internacia lingvo», radio talks 231–238, 13 March to 4 May 1968"),
})
NO_YEAR |= {"eitner-dresden-1918-1935", "wollenberg-berliner-esperanto-geschichte"}
# The web fetches' fourth batch, seven texts (Miles, 2026-12-23; signed by the editor 00:37:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-studies-4.txt); each year read in the text itself
RULED.update({
    "gomes-2016-esperanto-em-portugal": (2016, "SECONDARY", "Gomes, O Esperanto em Portugal (doctoral thesis, ISCTE-IUL, Lisboa, December 2016)"),
    "beckmann-2021-esperanto-kunstsprache": (2023, "SECONDARY", "Beckmann, Esperanto: Geschichte und Vision einer Kunstsprache (doctoral thesis, Humboldt-Universität zu Berlin, published 2023, lightly revised; defended 12 November 2021)"),
    "najera-2014-esperanto-comunicacion-humana": (2014, "SECONDARY", "Nájera Sepúlveda, Esperanto y comunicación humana, 2nd ed., 30 July 2014 (1st ed. 30 August 1991)"),
    "gil-beiheft-14-2007-esperanto-heute": (2007, "SECONDARY", "Interlinguistische Informationen, Beiheft 14 (Berlin: GIL, November 2007)"),
    "gil-beiheft-22-2015-blanke-stenografie": (2015, "SECONDARY", "Interlinguistische Informationen, Beiheft 22 (Berlin: GIL, November 2015)"),
    "struck-2022-iberian-patterns": (2022, "SECONDARY", "Pilar Requejo de Lamo, the blog Esperanto & Internationalism (B. Struck's project), 7 September 2022"),
    "struck-2023-iberian-esperantists": (2023, "SECONDARY", "Pilar Requejo de Lamo, the blog Esperanto & Internationalism (B. Struck's project), 28 June 2023"),
})
# The web fetches' fifth batch, 55 pages (Miles, 2026-12-23; signed by the editor 01:06:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-pages-5.txt): Javier Guerrero's posts by their day of publication, as the signed
# list gives it (years in a post's name are its subject); historio.ru's pages by the date the text itself carries, two have none
RULED.update({it: (int(d[:4]), "SECONDARY", f"Guerrero, the blog Esperantaj Bitoj, {d}") for it, d in (l.split() for l in """
esperantajbitoj-kataluna-esperantisto-1 2013-12-30
esperantajbitoj-kataluna-esperantisto-2 2014-01-31
esperantajbitoj-kataluna-esperantisto-3 2018-12-09
esperantajbitoj-kataluna-esperantisto-4 2020-12-11
esperantajbitoj-la-suno-hispana-1 2018-12-20
esperantajbitoj-pongamos-que-hablo-de-madrid 2022-10-26
esperantajbitoj-esperanto-la-malaguena-el-curioso-libro 2011-02-16
esperantajbitoj-el-congreso-que-nunca-fue 2012-07-14
esperantajbitoj-magdalena-venkas-en-la-parko-1909 2012-02-25
esperantajbitoj-barcelono-kusas-ankorau-apud-la 2012-01-24
esperantajbitoj-esperanto-lingvo-liberecana 2019-11-11
esperantajbitoj-vocoj-de-kuracistoj 2020-11-19
esperantajbitoj-verda-auroro 2013-02-21
esperantajbitoj-esperanto-en-kataluna-gazeto-joventut 2013-05-11
esperantajbitoj-cikloj-kiuj-ruladas-kun-la-nomo-de-nia 2012-05-23
esperantajbitoj-desas-leco-felo 2012-11-19
esperantajbitoj-bravo-del-barrio-la-reformemulo 2012-12-19
esperantajbitoj-un-esperantista-en-el-titanic 2019-11-12
esperantajbitoj-la-esperantisto-1889-1895 2010-02-13
esperantajbitoj-chautauqua-1909 2010-10-18
esperantajbitoj-esperantisto-el-malsana-urbo 2021-07-19
esperantajbitoj-papilia-efiko 2012-10-14
esperantajbitoj-la-faraono 2010-02-17
esperantajbitoj-maria-klara-marie-marta 2012-03-06
esperantajbitoj-gracia-parolas-esperanton 2013-06-13
esperantajbitoj-esperanto-ce-mnac 2014-02-15
esperantajbitoj-slosilaj-unuaj-tradukoj 2022-10-17
esperantajbitoj-jen-la-lauroj 2012-07-01
esperantajbitoj-la-biciklo-de-esperantisto 2020-02-04
esperantajbitoj-la-enigma-lingvo-de-doktoro-x 2012-03-16
esperantajbitoj-esperantistas-en-el-cafe-continental 2010-12-24
esperantajbitoj-petro 2010-03-06
esperantajbitoj-ec-guto-malgranda 2014-12-18
esperantajbitoj-pi-y-margall-federalista-y-esperantista 2012-11-20
esperantajbitoj-samitier-con-camiseta-esperantista 2022-05-12
esperantajbitoj-kiom-da-esperantistoj 2020-04-22
esperantajbitoj-sz-barcelono 2010-04-05
esperantajbitoj-sz_amsterdamo 2020-12-02
esperantajbitoj-sz_amiens 2019-05-16
esperantajbitoj-ni-neniam-toleros-ke-la-progreso 2020-02-02
esperantajbitoj-la-esperanta-gazetaro-dum-la-1 2013-03-06
esperantajbitoj-la-esperanta-gazetaro-dum-la-2 2013-03-08
esperantajbitoj-la-esperanta-gazetaro-dum-la-3 2013-03-10
esperantajbitoj-la-esperanta-gazetaro-dum-la-4 2013-03-17
esperantajbitoj-la-voco-de-zamenhof 2020-12-22
esperantajbitoj-esperanto-en-argentino 2014-06-09
esperantajbitoj-samloke-antau-103-jaroj 2011-11-26
""".strip().split("\n"))})
RULED.update({
    'historio-ru-klimovskij-as': (None, "SECONDARY", "A. Sidorov's note on Klimovskij: no date; not before 2002, the latest work it cites"),
    'historio-ru-desxkin-leteroj': (1924, "SECONDARY", "Deŝkin's letters to A. Deĥterev, the first of 25 May 1924 (edited by P. Lavrinec, 2002)"),
    'historio-ru-bajxenov': (1991, "SECONDARY", "I. L. Baĵenov's memoirs, signed Moscow, May 1991"),
    'historio-ru-nekra': (1917, "SECONDARY", "N. V. Nekrasov's petition and autobiography for the Moscow Institute «Esperanto», 1 and 10 September 1917"),
    'historio-ru-bakushin': (1918, "SECONDARY", "R. N. Bakuŝinskij's papers for the Moscow Institute «Esperanto», 7 April 1918"),
    'historio-ru-cxirkov': (1919, "SECONDARY", "S. F. Ĉirkov's application and autobiography for the Moscow Institute «Esperanto», the examination set for 11 May 1919 (the label's 1918 is wrong)"),
    'historio-ru-zelzvezdy': (2011, "SECONDARY", 'R. Mamedov, «Под знаком зелёной звезды», Эхо планеты, 2011'),
    'historio-ru-esperante': (None, "SECONDARY", 'N. Stepanov, «Esperanto-movado en Rusio»: no date; not before 1995, the letter it quotes'),
})
NO_YEAR |= {'historio-ru-klimovskij-as', 'historio-ru-esperante'}
# The web fetches' sixth batch, eleven texts (Miles, 2026-12-23; signed by the editor 02:09:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-6.txt); each looked at
RULED.update({
    "katsogiannou-2024-voithitikes-glosses": (2024, "SECONDARY", "Katsogiannou, Glossologia 31 (2024), 101–118"),
    "sikosek-2005-weltspracheverein-nurnberg": (2005, "SECONDARY", "Sikosek, Esperantologio / Esperanto Studies 3 (2005), 45–54; the documents he prints are of their own dates"),
    "weltspracheverein-nurnberg-hlb": (2021, "SECONDARY", "Krause, Historisches Lexikon Bayerns, published 1 March 2021"),
    "chapman-2019-pioneers-dover": (2019, "SECONDARY", "Chapman, esperanto.org.uk, 2 January 2019; the Dover papers it copies out carry their own dates, 1904 and 1905"),
    "santamaria-2018-sabadell-1906": (2018, "SECONDARY", "Santamaria, isabadell.cat, 11 March 2018"),
    "cheste-historia": (2026, "SECONDARY", "the site «Esperanto en Cheste», 2026"),
    "cheste-personas": (2026, "SECONDARY", "the site «Esperanto en Cheste», 2026"),
    "ruiz-monroy-esperanto-en-mexico": (2016, "SECONDARY", "Ruiz Monroy, Vuelo libre 2, 74–83, [2016] by the file; the text prints no year of its own, its latest work is of 2015"),
    "esperanto-cz-historie-v-datech": (2026, "SECONDARY", "Český esperantský svaz, a living chronicle to 2026: the year it was saved"),
    "struck-2023-plan-sprachen": (2023, "SECONDARY", "Struck, Vandenhoeck & Ruprecht, 2023"),
    "karesa-konciza-historio-kartvelio": (2001, "SECONDARY", "KarEsA's list of the Georgian movement, its last entry September 2001; the Wayback Machine's copy of 2002-10-12"),
})
# The web fetches' seventh batch, 22 texts (Miles, 2026-12-23; signed by the editor 03:23:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-7.txt); each looked at; five carry no date
RULED.update({
    "cejka-theodor-wikiknihy": (2025, "SECONDARY", "cs.wikibooks.org, last edited 10 February 2025"),
    "cejka-theodor-bscz-2008": (2008, "SECONDARY", "Biografický slovník českých zemí 10 (Praha 2008), 567–568"),
    "burghelea-2023-lorenz": (2023, "SECONDARY", "Burghelea, the blog Esperanto & Internationalism, 15 February 2023"),
    "salinas-monteagudo-2026-kabe-home": (2026, "SECONDARY", "Salinas Monteagudo, valencia.esperanto.es, 30 August 2026"),
    "drezen-en-batalo-por-seu": (1932, "SECONDARY", "Drezen's essay, first printed in Meždunarodnyj jazyk 1932, no. 4, by its own notes; reprinted in La Ondo de Esperanto in the 1990s, whose notes these are"),
    "siemion-lukjan-2014-grabowski": (2014, "SECONDARY", "Siemion and Lukjan, Wiadomości Chemiczne 68 (2014), 3–4"),
    "jegorovas-2020-dambrauskas": (2020, "SECONDARY", "Jegorovas, voruta.lt, 1 September 2020"),
    "museo-murcia-codorniu": (None, "SECONDARY", "a page of the Museo de la Ciudad de Murcia, no date"),
    "cremonasera-2021-marignoni": (2021, "SECONDARY", "cremonasera.it, 26 September 2021"),
    "van-oostendorp-2025-saidjah": (2025, "SECONDARY", "Van Oostendorp, neerlandistiek.nl, 28 November 2025"),
    "kunzli-hodler-milito-kaj-paco": (2013, "SECONDARY", "Künzli, planlingvoj.ch, 2013 by the file; its latest work is of 2013"),
    "forges-les-eaux-mudie": (None, "SECONDARY", "the site Les héros de Forges-les-Eaux, no date; not before 2017, the latest year it names"),
    "puig-moreno-2012-berthelot": (2012, "SECONDARY", "Puig Moreno's blog, 22 May 2012"),
    "shamina-vospominaniya-eroshenko": (None, "SECONDARY", "Ŝamina's memoirs of Eroŝenko, no date; not before 1952, the year of his death"),
    "esperanto-ie-early-pioneers": (2025, "SECONDARY", "the Esperanto Association of Ireland, esperanto.ie, 2025"),
    "chapman-2012-pioneers-keighley": (2012, "SECONDARY", "Chapman, the blog The Joy of Languages, 4 January 2012"),
    "bourg-en-bresse-uea-2016": (2016, "SECONDARY", "the blog of the group of Bourg-en-Bresse, 3 September 2016; the documents of 1908 it copies carry their own dates"),
    "bologna-bulteno-2011-4": (2011, "SECONDARY", "the bulletin of the Bologna group, year 61, no. 4, December 2011"),
    "kb-2022-universalspraket": (2022, "SECONDARY", "Kungliga biblioteket, Samlingsbloggen, 27 October 2022"),
    "zakrzewski-przasnysz": (2022, "SECONDARY", "przasnysz-bohaterom.pl, 26 June 2022"),
    "piekara-belmont-leo": (None, "SECONDARY", "Piekara, Słownik krytyki literackiej XIX wieku, no date; not before 2014, the latest work it cites"),
    "hoen-historio-de-ikue-1903-1983": (None, "SECONDARY", "Hoen, Historio de IKUE, no date; not before October 1983, its last entry; the name's years are its subject"),
})
NO_YEAR |= {"museo-murcia-codorniu", "forges-les-eaux-mudie", "shamina-vospominaniya-eroshenko", "piekara-belmont-leo", "hoen-historio-de-ikue-1903-1983"}
# The web fetches' eighth batch, 24 texts (Miles, 2026-12-23; signed by the editor 10:46:
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-8.txt); each looked at; five carry no date
RULED.update({
    "langlet-nina-memore-al-mia-patrino": (1980, "SECONDARY", "Nina Borovko-Langlet's manuscript, dated Valla 1980; put online by M. Strid, 19 May 2015"),
    "bozhuk-2026-borovko-odesa": (2026, "SECONDARY", "Boĵuk, uain.press, 15 August 2026"),
    "berkeley-postnikov-mshhig": (None, "SECONDARY", "mshhig.com's biographies, no date; not before 2006, the latest work it cites"),
    "shlepchenko-2019-futabatei": (2019, "SECONDARY", "Ŝlepĉenko, the site of OIAK, 28 April 2019"),
    "dumas-2014-nest-of-spies": (2014, "SECONDARY", "Dumas, the blog Impofthediverse, 8 September 2014"),
    "prodetlit-gernet": (None, "SECONDARY", "ProDetLit on Nina Gernet, no date"),
    "chapman-2017-pioneers-london": (2017, "SECONDARY", "Chapman, Metropolitan 3:2 (153), March 2017, 42–46; its list copies the Adresaro of 1902–1909"),
    "delves-ellis-keighley": (None, "SECONDARY", "nickdelves.co.uk on the Ellis family, no date; not before 2020, the latest year it names"),
    "winter-chess-and-esperanto": (2026, "SECONDARY", "Winter, Chess Notes, 2003 with additions, a living text: its latest update, 1 March 2026"),
    "great-war-london-2016-mudie": (2016, "SECONDARY", "the blog Great War London, 6 January 2016"),
    "bicknell-peter-1988-clarence": (1988, "SECONDARY", "Peter Bicknell on Clarence Bicknell, 1988"),
    "esperanto-ie-groups": (2025, "SECONDARY", "the Esperanto Association of Ireland, esperanto.ie, 2025"),
    "bourrelier-2008-moch": (2008, "SECONDARY", "Bourrelier, Annales des Mines, Réalités industrielles, August 2008"),
    "lebart-internationale-documentaire": (None, "SECONDARY", "Lebart, Transbordeur, 62–73: the text prints no year; not before 2013, the latest work it cites; «1900» is its subject"),
    "masson-2013-portraits-femmes": (2013, "SECONDARY", "Masson's blog at ipernity, 24 November 2013"),
    "masson-2013-bourlet": (2013, "SECONDARY", "Masson's blog at ipernity, 20 May 2013"),
    "e-ligo-filatelista-chefech": (2021, "SECONDARY", "E-Ligo Filatelista, 17 February 2021, changed 13 February 2023"),
    "masson-2011-concept-esperanto": (2011, "SECONDARY", "Masson's blog at ipernity, 28 October 2011"),
    "alcalde-the-other-saussure": (2016, "SECONDARY", "Alcalde, Babel: The Language Magazine, August 2016, 22–24"),
    "historylink-10997-geoghegan-family": (2014, "SECONDARY", "HistoryLink.org Essay 10997, 15 December 2014"),
    "casey-2021-geoghegan-irish-times": (2021, "SECONDARY", "Casey, The Irish Times, 23 September 2021"),
    "cole-2017-geoghegan-adn": (2017, "SECONDARY", "Cole, Anchorage Daily News, 18 August 2017"),
    "esperanto-ie-geoghegan": (2025, "SECONDARY", "the Esperanto Association of Ireland, esperanto.ie, 2025"),
    "lunney-dib-geoghegan": (None, "SECONDARY", "Lunney, Dictionary of Irish Biography: the copy prints no year; not before 2004, when its sources were downloaded"),
})
NO_YEAR |= {"berkeley-postnikov-mshhig", "prodetlit-gernet", "delves-ellis-keighley", "lebart-internationale-documentaire", "lunney-dib-geoghegan"}
# The web fetches' ninth batch, 34 texts (Miles, 2026-12-23; the editor's signed list
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-9.txt); each looked at
RULED.update({
    "nyest-2013-eszperanto-blitzkrieg": (2013, "SECONDARY", "nyest.hu, Eszperantó tankönyvek 3, 2013"),
    "nyest-2013-5-gramm-eszperanto": (2013, "SECONDARY", "nyest.hu, Eszperantó tankönyvek 6, December 2013"),
    "nyest-eszperanto-nyelvkonyv-trianon": (2014, "SECONDARY", "Horváth, nyest.hu, Eszperantó nyelvkönyvek 11, 31 October 2014"),
    "kosmos-2009-schroder-skeel-giorling": (2009, "SECONDARY", "Kosmos 2009, no. 2"),
    "esperantolehti-2003-jarcento-klubo": (2003, "SECONDARY", "Esperantolehti 2003, no. 2"),
    "dbclm-inglada-ors": (None, "SECONDARY", "Diccionario Biográfico de Castilla-La Mancha, no date; not before 2018, the latest work it cites"),
    "aller-2023-codorniu": (2023, "SECONDARY", "Aller Hernández, España en la historia, 5 May 2023"),
    "mef-historio": (None, "SECONDARY", "the chronology of the Mexican federation, no date; not before 2008, its last entry"),
    "unfv-villarreal": (None, "SECONDARY", "the Universidad Nacional Federico Villarreal's page, no date; not before 1998, the latest year it names"),
    "losada-2010-villarreal": (2012, "SECONDARY", "Losada Marrou, 2012; found by Quark, 2026-12-23; the name keeps the blog's 2010"),
    "bvfe-villarreal": (None, "SECONDARY", "Biblioteca Virtual de la Filología Española, no date; not before 2015, the latest work it cites"),
    "amlers-lorenz": (None, "SECONDARY", "Academia Maçônica de Letras do Rio Grande do Sul, no date"),
    "lorenz-de-azevedo-lorenz": (2023, "SECONDARY", "Lorenz de Azevedo, in Histórias e Memórias de Imigrantes Tchecos no Brasil; 2023 printed on the volume's p. 2 (PDF); found by Quark"),
    "dom-feliciano-lorenz": (None, "SECONDARY", "Blog do Juares, no date; not before 2021, the latest year it names"),
    "dresden-strassennamen-2-hankel": (2004, "SECONDARY", "Straßennamen in Dresden, Teil II; «November 2004» printed on PDF p. 2 (the file is of 2007); found by Quark"),
    "dresden-strassennamen-2-frenckell-nast": (2004, "SECONDARY", "Straßennamen in Dresden, Teil II; «November 2004» printed on PDF p. 2 (the file is of 2007); found by Quark"),
    "dresden-marie-hankel-strasse": (2005, "SECONDARY", "Straßennamen in Dresden, Teil I, on the naming of the street; «November 2005» printed on PDF p. 1; found by Quark"),
    "schnell-2011-hanauer": (2011, "SECONDARY", "Schnell, esperanto.berlin, 19 April 2011"),
    "wien-geschichte-wiki-fried": (2026, "SECONDARY", "Wien Geschichte Wiki, a living text: the year it was saved"),
    "grosjean-hodler-arkivoj": (2020, "SECONDARY", "Grosjean's blog, May 2019, with additions of 2020"),
    "reber-emma-levi-moch": (2021, "SECONDARY", "Reber, alemannia-judaica.de, December 2021"),
    "linthe-adolf-schmidt": (2005, "SECONDARY", "Linthe, GFZ Potsdam; no year printed: 2005 at the latest; found by Quark, 2026-12-23; the PDF's own date is 2013"),
    "homerstree-sussmuth": (None, "SECONDARY", "homerstree.com, no date; the Wayback Machine's copy is of 6 December 2017"),
    "russo-2023-libri-bicknell": (2023, "SECONDARY", "Russo, Vedi anche 33:1 (2023)"),
    "tuzza-marignoni-sussurrandom": (2026, "SECONDARY", "Tuzza, sussurrandom.it, 22 October 2026 by the page"),
    "aeh-2017-theodor-cejka": (2017, "SECONDARY", "Informilo of the AEH, 2017, no. 11"),
    "theosophy-wiki-esperanto": (2026, "SECONDARY", "Theosophy Wiki, a living text: the year it was saved; the pieces of The American Theosophist it quotes, 1912–1914, carry their own dates"),
    "dumas-2015-homer-twombley": (2015, "SECONDARY", "Dumas, the blog Impofthediverse, 9 April 2015; the letter of 1906 in it carries its own date"),
    "dumas-2014-zamenhofs-new-york": (2014, "SECONDARY", "Dumas, the blog Impofthediverse, 11 August 2014"),
    "dumas-2015-new-kind-of-volapuk": (2015, "SECONDARY", "Dumas, the blog Impofthediverse, 4 July 2015"),
    "epitaphs-great-war-mudie": (None, "SECONDARY", "Epitaphs of the Great War, no date"),
    "vikiflandrio-seynaeve": (2021, "SECONDARY", "Vikiflandrio, changed 31 March 2021"),
    "s-gravesande-1929-bulthuis": (1929, "SECONDARY", "'s-Gravesande, Den Gulden Winckel 28 (1929), 209 ff"),
    "van-oostendorp-2024-lernu-esperanton": (2024, "SECONDARY", "Van Oostendorp, the low countries, 15 October 2024"),
})
NO_YEAR |= {"dbclm-inglada-ors", "mef-historio", "unfv-villarreal", "bvfe-villarreal", "amlers-lorenz", "dom-feliciano-lorenz", "homerstree-sussmuth", "epitaphs-great-war-mudie"}
# The web fetches' tenth batch, 29 OCR texts without a PDF (Miles, 2026-12-23; the editor's signed list
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-10.txt): the year of the paper, the kind by the date rule
RULED.update({
    "boirac-figaro-1917": (1917, "SECONDARY", "Le Figaro, 22 September 1917"),
    "bourlet-debats-1913": (1913, "PRIMARY", "Journal des débats, 15 August 1913"),
    "bourlet-la-croix-1913": (1913, "PRIMARY", "La Croix, 15 August 1913"),
    "bourlet-jo-1905": (1905, "PRIMARY", "Journal officiel de la République française, 15 July 1905"),
    "bourlet-le-temps-1914": (1914, "PRIMARY", "Le Temps, 1 April 1914"),
    "menil-menestrel-1901": (1901, "PRIMARY", "Le Ménestrel, 25 August 1901"),
    "menil-monde-artiste-1911": (1911, "PRIMARY", "Le Monde artiste, 19 August 1911"),
    "vallienne-maine-1893-10": (1893, "PRIMARY", "La Revue littéraire du Maine, October 1893"),
    "vallienne-maine-1893-01": (1893, "PRIMARY", "La Revue littéraire du Maine, January 1893"),
    "saquet-nantes-1903": (1903, "PRIMARY", "Annales de la Société académique de Nantes, 1903"),
    "evrot-limoges-1910": (1910, "PRIMARY", "Limoges illustré, 1 January 1910"),
    "evrot-savoisienne-1887": (1887, "PRIMARY", "Mémoires et documents de la Société savoisienne d'histoire et d'archéologie, 1887"),
    "huet-aerophile-1905": (1905, "PRIMARY", "L'Aérophile 13 (1905)"),
    "dor-jubile-1912": (1912, "PRIMARY", "Jubilé du Professeur Henri Dor, Lyon, 24 March 1912"),
    "dor-verhandlungen-1913": (1913, "PRIMARY", "Verhandlungen der Schweizerischen Naturforschenden Gesellschaft 1913"),
    "evstifejev-dejateli": (1934, "SECONDARY", "Dejateli revoljucionnogo dviženija v Rossii, vol. 3, by the Internet Archive's record: 1934"),
    "devjatnin-esperanto-1938": (1938, "SECONDARY", "Esperanto (UEA) no. 466, 15 July 1938"),
    "o-connor-sunday-visitor-1928": (1929, "SECONDARY", "Our Sunday Visitor, Fort Wayne Diocesan Edition, 13 January 1929 (vol. 4, no. 2, by the saved page), not 1928 as in the item's name"),
    "o-connor-month-1910": (1910, "PRIMARY", "The Month 115, June 1910"),
    "nylen-spg-uppsala": (None, "PRIMARY", "Svenskt porträttgalleri XVI, no year on the page; between April 1908, the latest date it names, and 1913, the work's last year"),
    "krikortz-spg": (None, "PRIMARY", "Svenskt porträttgalleri XIII, no year on the page; between 1904, the latest it names, and 1913, the work's last year"),
    "verax-chronometrique": (1891, "PRIMARY", "Revue chronométrique, the prizes of the school year 1890–1891"),
    "otago-witness-1906": (1906, "PRIMARY", "Otago Witness, 5 September 1906"),
    "thorsteinsson-p20": (1979, "SECONDARY", "Morgunblaðið, 2 March 1979"),
    "thorsteinsson-p21": (1979, "SECONDARY", "Morgunblaðið, 2 March 1979"),
    "vargas-alzate-1907": (1907, "PRIMARY", "Memorias de la Sociedad Científica «Antonio Alzate» 24, read 1 February 1907"),
    "renobasion-1934-05-22": (1934, "SECONDARY", "Renobasión, 22 May 1934"),
    "renobasion-1936-08-13": (1936, "SECONDARY", "Renobasión, 13 August 1936"),
    "renobasion-1936-10-26": (1936, "SECONDARY", "Renobasión, 26 October 1936"),
})
NO_YEAR |= {"nylen-spg-uppsala", "krikortz-spg"}
# Pages read by eye for hand lines (Miles, 2026-12-24; the lists BORN-DIGITAL-LINES-2026-12-24-…-review-of-reviews.txt
# and …-kauppinen-gustafsson.txt): the year of the paper, the kind by the date rule
RULED.update({
    "review-of-reviews-1906-03": (1906, "PRIMARY", "The Review of Reviews, March 1906"),
    "review-of-reviews-1906-04": (1906, "PRIMARY", "The Review of Reviews, April 1906"),
    "review-of-reviews-1906-05": (1906, "PRIMARY", "The Review of Reviews, May 1906"),
    "wakuuttaja-1910-n5-6": (1910, "PRIMARY", "Wakuuttaja 1910, nos. 5-6"),
    "wakuuttaja-1910-n11-12": (1910, "PRIMARY", "Wakuuttaja 1910, nos. 11-12; the obituary written on 14 June 1910"),
    "finsk-tidskrift-1888-1": (1888, "PRIMARY", "Finsk Tidskrift 1888, first half"),
    "geni-gustafsson-fredrik-wilhelm": (2026, "SECONDARY", "Geni, a living text: the year it was saved; the baptism it copies is of 1860"),
    "geni-gustafsson-per-wilhelm": (2026, "SECONDARY", "Geni, a living text: the year it was saved"),
    "reports-of-patent-cases-1894-v11": (1894, "PRIMARY", "Reports of Patent Cases, vol. 11, no. 5, 14 February 1894"),
    "reports-of-patent-cases-1898-v15": (1898, "PRIMARY", "Reports of Patent Cases, vol. 15, nos. 10 and 29, 11 May and 23 November 1898"),
    "reports-of-patent-cases-1900-v17": (1900, "PRIMARY", "Reports of Patent Cases, vol. 17, no. 17, 15 August 1900"),
    "mitcham-tandem-hoveler": (None, "SECONDARY", "Mitcham History Notes, no date on the page; not before 2004, the latest year it names; saved 6 November 2026"),
})
NO_YEAR |= {"mitcham-tandem-hoveler"}
# The web fetches' eleventh batch, 43 texts (Miles, 2026-12-23; the editor's signed list
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-11.txt); each looked at for its years
RULED.update({
    "kalimniou-2019-samian-stamatiadis": (2019, "SECONDARY", "the blog Diatribe, 6 April 2019"),
    "uea-facila-2024-samos-lernejoj": (2024, "SECONDARY", "Corsetti, uea.facila, 8 January 2024"),
    "skillbox-2023-saharov-instituto": (2023, "SECONDARY", "skillbox.ru, 19 October 2023"),
    "dumas-2014-esperantos-savior": (2014, "SECONDARY", "Dumas, the blog Impofthediverse, August 2014"),
    "royalist-ido-2008-de-beaufront": (2008, "SECONDARY", "the blog Royalist-Ido, 30 December 2008"),
    "vicenza-historio": (2013, "SECONDARY", "Vicenza Esperanto-Centro, signed F. Zanoner, June 2013"),
    "oebl-schroeder-johann": (None, "SECONDARY", "Österreichisches Biographisches Lexikon, no date; not before 1979, the latest year it names"),
    "freimaurer-wiki-fried": (2026, "SECONDARY", "Freimaurer-Wiki, a living text: the year it was saved"),
    "langlet-valdemar-kaj-nina-hu": (2010, "SECONDARY", "Árpád Rátkai, eszperanto.hu, 3 February 2010"),
    "yaltinfo-borovko-tepe-kermen": (2013, "SECONDARY", "yaltinfo.com, 30 December 2013"),
    "miz-postnikov-polety": (2004, "SECONDARY", "Miz', Vladivostok (vladnews.ru), 2 June 2004; found by Quark, 2026-12-23"),
    "west-vlaanderen-2025-witteryck": (2025, "SECONDARY", "Het Nieuws van West-Vlaanderen, 5 June 2025"),
    "erfgoedbrugge-witteryck-1934": (None, "SECONDARY", "Erfgoed Brugge, no date; the funeral it shows was on 30 June 1934"),
    "panevezio-krastas-dambrauskas": (None, "SECONDARY", "Panevėžio kraštas, no date"),
    "mazylyte-2020-jakstas": (2020, "SECONDARY", "Mažylytė, Panevėžio kraštas, September 2020"),
    "holesov-krumpholc": (None, "SECONDARY", "Osobnosti Holešova, no date; not before 2017, the latest year it names"),
    "hrob-vojtech-kraus": (None, "SECONDARY", "Adopce významných hrobů, no date; not before 2023, the latest year it names"),
    "regmurcia-codorniu": (None, "SECONDARY", "Región de Murcia Digital, no date"),
    "maitron-berthelot": (2024, "SECONDARY", "Le Maitron, last changed 7 October 2024"),
    "vasco-1911-berthelot": (1911, "PRIMARY", "Neno Vasco, A Sementeira no. 35, July 1911"),
    "appl-cart": (None, "SECONDARY", "Amis et Passionnés du Père-Lachaise, no date; not before 2017, the latest year it names"),
    "cths-boirac": (None, "SECONDARY", "Comité des travaux historiques et scientifiques, no date; not before 1976, the latest year it names"),
    "craw-2015-pollen": (2015, "SECONDARY", "Craw's blog, 14 April 2015"),
    "bbom-lemaire": (1951, "SECONDARY", "Biographie Coloniale Belge II, 1951, col. 603–608"),
    "africamuseum-fonds-lemaire": (None, "SECONDARY", "Musée royal de l'Afrique centrale, the Fonds Lemaire, no date; not before 1962, the latest year it names"),
    "hydroretro-archdeacon": (None, "SECONDARY", "hydroretro.net, no date; not before 1989, the latest year it names"),
    "papiruszportal-lengyel": (None, "SECONDARY", "papiruszportal.hu, no date"),
    "encyclopedia-com-inglada": (None, "SECONDARY", "Complete Dictionary of Scientific Biography, no date; not before 2004, the latest year it names"),
    "alicantepedia-inglada": (2016, "SECONDARY", "Alicantepedia, 24 August 2016"),
    "histclo-moscheles": (None, "SECONDARY", "histclo.com, no date"),
    "treccani-marignoni": (None, "SECONDARY", "Treccani, no date"),
    "cejsh-bein": (None, "SECONDARY", "CEJSH, the abstract of an article, no date; not before 1959, the latest year it names"),
    "la-esperantisto-1895-gastamon": (1895, "PRIMARY", "La Esperantisto 6 (1895), 1, p. 13"),
    "tolstoj-1889-majnovu": (1889, "PRIMARY", "Tolstoj's letter 423, September 1889; the editors' note in it is of the edition (vol. 64)"),
    "kwansei-gauntlett-mackenzie": (2020, "SECONDARY", "Ikeda, KG TODAY no. 307, April 2020"),
    "literaturlandschaft-hankel": (None, "SECONDARY", "literaturlandschaft.eu, no date"),
    "stadtwiki-dresden-hankel": (2026, "SECONDARY", "Stadtwiki Dresden, a living text: the year it was saved"),
    "provenienz-wiki-fried": (2026, "SECONDARY", "ProvenienzWiki, a living text: the year it was saved"),
    "keighley-rhodes-plaque": (None, "SECONDARY", "Keighley and District Local History Society, no date; not before 2022, the latest year it names"),
    "hapke-hanauer-en": (2014, "SECONDARY", "Hapke, © 2014, the Board of Trustees, University of Illinois"),
    "harlow-nylen": (None, "SECONDARY", "Harlow, literaturo.org, no date"),
    "autodidact-privat-hindio": (1971, "SECONDARY", "Roy Chaudhury on Privat, The Modern Review, July 1971"),
    "bicknell-church": (2024, "SECONDARY", "clarencebicknell.com, 6 May 2021, changed 8 November 2024"),
})
NO_YEAR |= {"oebl-schroeder-johann", "erfgoedbrugge-witteryck-1934", "panevezio-krastas-dambrauskas", "holesov-krumpholc", "hrob-vojtech-kraus", "regmurcia-codorniu", "appl-cart", "cths-boirac", "africamuseum-fonds-lemaire", "hydroretro-archdeacon", "papiruszportal-lengyel", "encyclopedia-com-inglada", "histclo-moscheles", "treccani-marignoni", "cejsh-bein", "literaturlandschaft-hankel", "keighley-rhodes-plaque", "harlow-nylen"}
# Dietterle's footnotes to the Originala Verkaro (Miles, 2026-12-23, at Garak's and Ezri's request; the editor 20:28,
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-dietterle-ov-piednotoj.txt): his own words, not Zamenhof's
RULED.update({
    "dietterle-1929-ov-piednotoj-wikisource": (1929, "SECONDARY", "Dietterle's footnotes, Originala Verkaro, Leipzig 1929"),
})
# The Australian association's web page of the congress photographs' names (Miles, 2026-12-23; the editor 19:23,
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-aea-galerio.txt)
RULED.update({
    "aea-galerio-fotoj-1911-1920": (2022, "SECONDARY", "esperanto.org.au, posted 11 December 2022, changed 6 February 2023"),
})
# The web fetches' twelfth batch, 18 texts (Miles, 2026-12-23; the editor's signed list
# ocr/lines/BORN-DIGITAL-LINES-2026-12-23-SIGNED-web-texts-12.txt); each looked at for its years
RULED.update({
    "brno-1700-esperanto-v-praxi": (1902, "PRIMARY", "Brněnské noviny, 30 May 1902; found by Quark, 2026-12-23"),
    "brno-1698-esperanto": (1902, "PRIMARY", "a Moravian newspaper, 1902 by its words on the Czech papers «v r. 1902»; from the text alone"),
    "brno-1701-esperanto": (1903, "PRIMARY", "Brněnské noviny, 12 June 1903; found by Quark, 2026-12-23"),
    "merton-frys-metal-hoveler": (None, "SECONDARY", "Merton Historical Society, no date; not before 2020, the latest year it names"),
    "katrineholm-langlet": (None, "SECONDARY", "Katrineholms kommun, no date"),
    "kwansei-chronological-mckenzie": (2020, "SECONDARY", "Ikeda, Kwansei Gakuin Archives, April 2020"),
    "sarantakos-2012-samos": (2012, "SECONDARY", "sarantakos.wordpress.com, 11 September 2012"),
    "cautran-lambert": (2015, "SECONDARY", "Autran, family archives, 28 March 2015"),
    "reche-calvo-codorniu": (2023, "SECONDARY", "Reche and Calvo, elDiario.es, October 2023"),
    "adeprin-villarreal": (None, "SECONDARY", "adeprin.org, no date; not before 2024, the latest year it names"),
    "rosacruzes-lorenz": (2010, "SECONDARY", "the blog Rosacruzes, March 2010"),
    "hradcany-krumpholc": (None, "SECONDARY", "the village of Hradčany's page, no date"),
    "zahradkari-bystrice-cejka": (None, "SECONDARY", "the gardeners' union of Bystřice pod Hostýnem, no date"),
    "hc-207-inglada": (2022, "SECONDARY", "Revista Mapping 31, no. 207, first half of 2022"),
    "historia-sismologia-espana-inglada": (2024, "SECONDARY", "Agustín Udías Vallina, Historia de la sismología en España, IGN, 2024; found by Quark, 2026-12-23"),
    "hpf-2015-krumpholc": (2015, "SECONDARY", "HPF 2015:1"),
    "tunbridge-1918-pollen": (1918, "SECONDARY", "The Witness (Belfast), 21 June 1918, transcribed at eddiesextracts.com; found by Quark, 2026-12-23"),
    "archives-nationales-michaux": (None, "SECONDARY", "Archives nationales, an inventory's entry, no date; the affair it describes is of 1905"),
})
NO_YEAR |= {"merton-frys-metal-hoveler", "katrineholm-langlet", "adeprin-villarreal", "hradcany-krumpholc", "zahradkari-bystrice-cejka", "archives-nationales-michaux"}
# Texts the first line had misdated and no rule can date (Miles, 2026-12-23, each read; the editor 01:41)
RULED.update({
    "historio-ru-drezen": (1997, "SECONDARY", "historio.ru on Drezen: written for the 60 years since his death, 27 October 1997; «1892» is his birth"),
    "historio-ru-4axotin": (1998, "SECONDARY", "Deutsche Welle's radio archives of 1998–2000: the first year"),
    "klimenko-2016-kiev-1913": (2016, "SECONDARY", "Klimenko's article of 2016 on the congress of Kiev, 1913"),
    "interlanguages-esperanto-a-critique": (1997, "SECONDARY", "J. Chandler's critique, signed «1-Dec-97»; «1887» is Esperanto's year"),
    "riverego-052": (1998, "SECONDARY", "La Riverego no. 52: its accounts run to May 1998 (no. 55 is of summer 1999); «1902» is its subject"),
    "bhs-aymonier-propagando-1914-1918": (1922, "SECONDARY", "Camille Aymonier, 1922, by the text's own heading; 1914–1918 are its subject"),
    "vpfb-ein-beruehmter-katholischer-erfinder": (1914, None, "Sleumer's life of Schleyer, Klagenfurt 1914, by its imprint; «1912» is Schleyer's death"),
    "vpfb-632-koqls-vpik": (1900, None, "Volapükabled lezenodik, June 1900, no. 234, by the text's last line; the first line's year is another"),
    "vpfb-volapuk-north-america-1890": (1889, None, "an extract of Kniele, Das erste Jahrzehnt der Weltsprache Volapük, 1889"),
    "bucek-superkatalogo-1-1887-1920": (2026, "SECONDARY", "Buček's web catalogue, a living text (it lists works to 2025): the year it was saved; the name's years are its subject"),
    "bucek-superkatalogo-2-1921-1940": (2026, "SECONDARY", "Buček's web catalogue, a living text: the year it was saved; the name's years are its subject"),
    "bucek-superkatalogo-3-1941-1964": (2026, "SECONDARY", "Buček's web catalogue, a living text: the year it was saved; the name's years are its subject"),
    "bhs-vekigho-balkana-milito": (1912, "PRIMARY", "a typed reissue of the journals' own articles of 1912–1913: the first year"),
    "banq-search-snippets-beauchemin-kept-2026-10-19": (1901, "PRIMARY", "newspaper snippets of many years, each with its own date in the text; the first is of 1901; 2026 is the day they were kept"),
    "butler-william-thomas-stead-1849-1912": (None, "SECONDARY", "Biblioteko Butler's blog, no date; not before 2006, the latest year it names; 1849–1912 are Stead's"),
    "dijon-academie-boirac-deces": (None, "SECONDARY", "a modern page of the Dijon academy, no date; «1917» is Boirac's death"),
    "fqechecs-canbase-history": (None, "SECONDARY", "a modern web chronicle, no date; «1844» is its first event"),
    "vpfb-votukams-1880-1889": (None, "SECONDARY", "a modern typed study of Schleyer's changes, no date; 1880–1889 are its subject"),
    "hoveler-archiefhond-nna-gouda": (None, "SECONDARY", "modern extracts (J. Wilmes, J. Oudgenoeg) of the notaries' deeds of Gouda, 1843–1864, no date"),
})
NO_YEAR |= {"butler-william-thomas-stead-1849-1912", "dijon-academie-boirac-deces", "fqechecs-canbase-history", "vpfb-votukams-1880-1889",
            "hoveler-archiefhond-nna-gouda"}
# Three years found wanting or wrong (Miles, 2026-12-22)
RULED.update({
    "ANTOLOGIOLIEKI": (2016, "SECONDARY", "Martignon (red.), Antologio di Letro Internaciona e Kuriero Internaciona, 2016, 320 pp. (Bibliografio di Ido, 3rd ed., p. 145, naming the file; found by Quark); the «2003» was the last year of Letro Internaciona, in its preface"),
    "wellcome-b29275763": (1912, "PRIMARY", "the Retreat's patient file on Fergus Emeric, 1912–1914: the file's first year"),
    "lennonwylie-postcard-012b": (1926, "SECONDARY", "W. & G. Foyle's card, undated; 1926 with its two neighbours (the signed list of 2026-11-15)"),
})
# The web fetches' thirteenth batch, 135 blog posts (Miles, 2026-12-25; the signed list
# ocr/lines/BORN-DIGITAL-LINES-2026-12-25-SIGNED-web-blogs-13.txt): the year of publication each label gives
RULED.update({
    "blogo-anarquismoesperantista-anarquismo-y-esperanto": (2007, "SECONDARY", "a post of anarquismoesperantista.blogspot.com, 2007-08-28"),
    "blogo-cursdesperanto-lesperanto-i-la-creu-roja": (2016, "SECONDARY", "a post of cursdesperanto.wordpress.com, 2016-11-12"),
    "blogo-cursdesperanto-mes-enlla-de-la-linguistica-una-llengua-euroc": (2013, "SECONDARY", "a post of cursdesperanto.wordpress.com, 2013-06-25"),
    "blogo-cursdesperanto-aspectes-psicologics-de-la-construccio-europe": (2013, "SECONDARY", "a post of cursdesperanto.wordpress.com, 2013-01-30"),
    "blogo-cursdesperanto-lesperanto-i-la-pau-ii": (2012, "SECONDARY", "a post of cursdesperanto.wordpress.com, 2012-12-16"),
    "blogo-delbarrio-kontrau-la-historia-fikcio-la-blogo": (2021, "SECONDARY", "a post of delbarrio.eu_blo, 2021-02"),
    "blogo-esfconnected-the-book-of-guests-in-esperanto": (2022, "SECONDARY", "a post of esfconnected.org_category_history, 2022-08-01"),
    "blogo-esfconnected-archives-at-viennas-esperanto-museum": (2022, "SECONDARY", "a post of esfconnected.org_category_history, 2022-02-14"),
    "blogo-esfconnected-clarence-bicknell-esperanto-with-gusto": (2021, "SECONDARY", "a post of esfconnected.org_category_history, 2021-05-07"),
    "blogo-esfconnected-pioneers-of-internationalism": (2021, "SECONDARY", "a post of esfconnected.org_category_history, 2021-03-05"),
    "blogo-esfconnected-libraries-1-digital-media-from-the-department": (2021, "SECONDARY", "a post of esfconnected.org_category_history, 2021-01-11"),
    "blogo-esperantobourgenbresse-bourg-en-bresse-la-16an-de-septembro-2017-oma": (2017, "SECONDARY", "a post of esperantobourgenbresse.wordpress.com, 2017-09-21"),
    "blogo-esperantobourgenbresse-emission-radio-une-breve-histoire-de-lesperan": (2017, "SECONDARY", "a post of esperantobourgenbresse.wordpress.com, 2017-03-26"),
    "blogo-esperantobourgenbresse-australia-esperanto-kongreso-congres-australi": (2017, "SECONDARY", "a post of esperantobourgenbresse.wordpress.com, 2017-02-24"),
    "blogo-esperantobourgenbresse-ci-tie-hodler-kaj-rousseau-kunvenis-ripozis-k": (2016, "SECONDARY", "a post of esperantobourgenbresse.wordpress.com, 2016-09-18"),
    "blogo-esperantobourgenbresse-bourg-en-bresse-ville-natale-de-u-e-a-la-preu": (2016, "SECONDARY", "a post of esperantobourgenbresse.wordpress.com, 2016-09-03"),
    "blogo-esperantofriends-diplomats-and-politicians-who-have-spoken-esp": (2014, "SECONDARY", "a post of esperantofriends.blogspot.com, 2014-01-22"),
    "blogo-esperantofriends-women-activists-and-esperanto": (2012, "SECONDARY", "a post of esperantofriends.blogspot.com, 2012-11-28"),
    "blogo-esperantoturkiye-goz-doktoru-icat-etti-ana-dili-gibi-konusan-t": (2023, "SECONDARY", "a post of esperantoturkiye.wordpress.com, 2023-02-04"),
    "blogo-esperantoturkiye-iste-az-once-sorulan-sorunun-cevab": (2019, "SECONDARY", "a post of esperantoturkiye.wordpress.com, 2019-12-18"),
    "blogo-esperantoturkiye-baleybelenden-esperantoya": (2017, "SECONDARY", "a post of esperantoturkiye.wordpress.com, 2017-11-10"),
    "blogo-esperantoturkiye-turkiye-esperanto-hareketinin-ksa-hikayesi-ma": (2017, "SECONDARY", "a post of esperantoturkiye.wordpress.com, 2017-11-09"),
    "blogo-gajahaveno1-dom-feliciano-rs-brazilo-kulturdomo-de-la-enm": (2021, "SECONDARY", "a post of gajahaveno1.blogspot.com, 2021-04-25"),
    "blogo-gajahaveno1-ekde-1906-la-e-societoj-en-porto-alegre-brazi": (2021, "SECONDARY", "a post of gajahaveno1.blogspot.com, 2021-01-04"),
    "blogo-gajahaveno1-la-ido-skismo": (2019, "SECONDARY", "a post of gajahaveno1.blogspot.com, 2019-03-23"),
    "blogo-greatwarlondon-a-wartime-blow-to-world-esperanto-great-war-l": (2016, "SECONDARY", "a post of greatwarlondon.wordpress.com_2016_01_06_a-wartime-blow-to-world-esperanto, 2016-01-06"),
    "blogo-gxirafo-la-diplo-2018-2021": (2022, "SECONDARY", "a post of gxirafo.blogspot.com, 2022-01-06"),
    "blogo-gxirafo-renkonto-kun-bjornson-kaj-ibsen": (2021, "SECONDARY", "a post of gxirafo.blogspot.com, 2021-01-31"),
    "blogo-gxirafo-kapitano-postnikov-parolas": (2020, "SECONDARY", "a post of gxirafo.blogspot.com, 2020-09-04"),
    "blogo-gxirafo-filozofieske-bloge-esperante": (2019, "SECONDARY", "a post of gxirafo.blogspot.com, 2019-04-13"),
    "blogo-gxirafo-vir-virina-danco-lau-meier": (2018, "SECONDARY", "a post of gxirafo.blogspot.com, 2018-11-26"),
    "blogo-gxirafo-history-of-the-literary-cultures-of-east-cent": (2016, "SECONDARY", "a post of gxirafo.blogspot.com, 2016-01-19"),
    "blogo-gxirafo-clarence-bicknell-27-oktobro-1842-17-julio-19": (2015, "SECONDARY", "a post of gxirafo.blogspot.com, 2015-10-27"),
    "blogo-gxirafo-humphrey-tonkin-du-prelegoj-pri-esperanta-bel": (2014, "SECONDARY", "a post of gxirafo.blogspot.com, 2014-05-16"),
    "blogo-gxirafo-jorge-luis-borges-esperanto-kiel-kultura-peri": (2014, "SECONDARY", "a post of gxirafo.blogspot.com, 2014-04-16"),
    "blogo-gxirafo-hitler-s-surprising-obsession": (2013, "SECONDARY", "a post of gxirafo.blogspot.com, 2013-10-02"),
    "blogo-gxirafo-lajos-tarkony-4-in-english-2-en-la-angla": (2013, "SECONDARY", "a post of gxirafo.blogspot.com, 2013-09-29"),
    "blogo-gxirafo-clarence-bicknell-1842-1918": (2013, "SECONDARY", "a post of gxirafo.blogspot.com, 2013-09-29"),
    "blogo-gxirafo-trevor-steele-on-original-esperanto-novels": (2013, "SECONDARY", "a post of gxirafo.blogspot.com, 2013-09-24"),
    "blogo-gxirafo-sciencfikcio-fantasto-en-beletra-almanako-2": (2013, "SECONDARY", "a post of gxirafo.blogspot.com, 2013-07-04"),
    "blogo-gxirafo-edmond-privat-parolas-pri-d-ro-zamenhof": (2013, "SECONDARY", "a post of gxirafo.blogspot.com, 2013-06-14"),
    "blogo-gxirafo-zamenhof-mia-penso": (2012, "SECONDARY", "a post of gxirafo.blogspot.com, 2012-12-22"),
    "blogo-gxirafo-william-auld-pri-poezia-lingvo-tradukado-1": (2012, "SECONDARY", "a post of gxirafo.blogspot.com, 2012-07-23"),
    "blogo-gxirafo-la-verda-kakatuo-de-arthur-schnitzler": (2011, "SECONDARY", "a post of gxirafo.blogspot.com, 2011-02-21"),
    "blogo-gxirafo-esperanto-intelektuloj": (2007, "SECONDARY", "a post of gxirafo.blogspot.com, 2007-03-30"),
    "blogo-impofthediverse-mr-privat-goes-to-washington": (2016, "SECONDARY", "a post of impofthediverse.blogspot.com, 2016-02-26"),
    "blogo-impofthediverse-the-esperantists-hold-a-congress": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-08-26"),
    "blogo-impofthediverse-khayyam-and-esperanto": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-07-17"),
    "blogo-impofthediverse-esperanto-at-the-1904-worlds-fair": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-07-03"),
    "blogo-impofthediverse-a-british-esperantist-writes-the-sun": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-06-04"),
    "blogo-impofthediverse-esperanto-at-the-congress-of-academies": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-06-02"),
    "blogo-impofthediverse-esperanto-and-cycling": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-06-01"),
    "blogo-impofthediverse-a-virginia-esperantist-on-ido": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-05-30"),
    "blogo-impofthediverse-words-from-an-early-esperantist": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-05-10"),
    "blogo-impofthediverse-an-1888-critic-of-esperanto-the-first-america": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-05-06"),
    "blogo-impofthediverse-the-sun-casts-a-sunbeam-on-esperanto": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-05-04"),
    "blogo-impofthediverse-the-antichrist-speaks-esperanto": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-05-02"),
    "blogo-impofthediverse-the-work-of-the-american-esperanto-associatio": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-04-19"),
    "blogo-impofthediverse-homer-in-the-original-esperanto": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-04-09"),
    "blogo-impofthediverse-esperantist-professor-leaves-university-for-l": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-03-31"),
    "blogo-impofthediverse-after-esperanto-and-ido-esperanto": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-03-09"),
    "blogo-impofthediverse-russian-censors-study-esperanto": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-03-05"),
    "blogo-impofthediverse-an-esperantist-at-the-white-house": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-03-03"),
    "blogo-impofthediverse-esperanto-for-the-blind": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-02-26"),
    "blogo-impofthediverse-esperanto-and-the-bull-moose": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-02-23"),
    "blogo-impofthediverse-esperanto-in-boston": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-01-17"),
    "blogo-impofthediverse-esperanto-a-new-language-in-germany": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-01-12"),
    "blogo-impofthediverse-no-esperanto-peasant-talk": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-01-09"),
    "blogo-impofthediverse-zamenhof-a-naive-and-simple-soul": (2015, "SECONDARY", "a post of impofthediverse.blogspot.com, 2015-01-06"),
    "blogo-impofthediverse-esperanto-and-dr-talmey-s-other-languages": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-12-29"),
    "blogo-impofthediverse-esperantos-comeback-stunt": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-12-22"),
    "blogo-impofthediverse-an-early-birthday-for-esperanto": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-12-03"),
    "blogo-impofthediverse-a-professional-esperantist": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-11-26"),
    "blogo-impofthediverse-an-esperanto-cocktail-for-charles-fairbanks": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-11-14"),
    "blogo-impofthediverse-the-famous-professor-christen": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-11-09"),
    "blogo-impofthediverse-ido-and-the-socialists": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-10-29"),
    "blogo-impofthediverse-the-professor-and-the-tax-collector": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-10-21"),
    "blogo-impofthediverse-a-dictionary-for-esperanto": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-10-03"),
    "blogo-impofthediverse-young-professor-leads-the-esperanto-meeting": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-10-02"),
    "blogo-impofthediverse-professors-battle-over-esperanto-and-ido": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-09-26"),
    "blogo-impofthediverse-zamenhof-found": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-09-11"),
    "blogo-impofthediverse-the-unhappy-birth-of-ido": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-26"),
    "blogo-impofthediverse-the-us-esperanto-group-before-the-group-befor": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-19"),
    "blogo-impofthediverse-ido-and-esperanto-congress": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-14"),
    "blogo-impofthediverse-esperantists-arrive-in-washington": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-12"),
    "blogo-impofthediverse-the-zamenhofs-arrive-in-new-york": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-11"),
    "blogo-impofthediverse-waving-the-green-flag": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-08"),
    "blogo-impofthediverse-esperantos-savior": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-04"),
    "blogo-impofthediverse-esperanto-at-twenty-no-matter-what-the-sun-sa": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-08-02"),
    "blogo-impofthediverse-lessons-from-professor-privat": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-07-30"),
    "blogo-impofthediverse-linguist-masters-esperanto-after-brief-study": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-07-30"),
    "blogo-impofthediverse-for-and-against-esperanto-in-the-sun": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-07-26"),
    "blogo-impofthediverse-high-hopes-for-esperanto-at-beginning-of-firs": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-07-20"),
    "blogo-impofthediverse-welcome-to-usono": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-06-30"),
    "blogo-impofthediverse-diplomat-predicts-things-will-be-great-for-es": (2014, "SECONDARY", "a post of impofthediverse.blogspot.com, 2014-06-29"),
    "blogo-informabulteno-internacia-socia-revuo-la-unua-tutmonda-labor": (2024, "SECONDARY", "a post of informabulteno.wordpress.com, 2024-10-14"),
    "blogo-informabulteno-la-amiko-de-andreu-nin": (2024, "SECONDARY", "a post of informabulteno.wordpress.com, 2024-05-16"),
    "blogo-informabulteno-esperanto-encyclopedie-anarchiste-texte-etabl": (2020, "SECONDARY", "a post of informabulteno.wordpress.com, 2020-01-16"),
    "blogo-informabulteno-esperanto-kaj-anarkiismo": (2010, "SECONDARY", "a post of informabulteno.wordpress.com, 2010-05-23"),
    "blogo-informabulteno-berthelot-la-fondinto": (2010, "SECONDARY", "a post of informabulteno.wordpress.com, 2010-05-23"),
    "blogo-lingvatereno-car-la-ligo-de-nacioj-decidis": (2023, "SECONDARY", "a post of lingvatereno.blogspot.com, 2023-06-13"),
    "blogo-lingvatereno-rigardo-malantau-la-sanktulan-bildon": (2021, "SECONDARY", "a post of lingvatereno.blogspot.com, 2021-12-15"),
    "blogo-lingvatereno-sciencisto-diplomato-esperantisto-2-2": (2021, "SECONDARY", "a post of lingvatereno.blogspot.com, 2021-08-24"),
    "blogo-lingvatereno-esperantisto-kiu-komprenis-sanktan-cirilon": (2021, "SECONDARY", "a post of lingvatereno.blogspot.com, 2021-04-21"),
    "blogo-lingvovojo-ligo-internacia-de-blindaj-esperantistoj-hist": (2017, "SECONDARY", "a post of lingvovojo.wordpress.com, 2017-03-29"),
    "blogo-lingvovojo-kabe-estas-kazimierz-bein-esperanta-pioniro": (2016, "SECONDARY", "a post of lingvovojo.wordpress.com, 2016-10-26"),
    "blogo-lingvovojo-kazimierz-bein-pioniere-esperantista-ma": (2016, "SECONDARY", "a post of lingvovojo.wordpress.com, 2016-10-25"),
    "blogo-lingvovojo-la-personeco-de-abram-kofman-pioniro": (2016, "SECONDARY", "a post of lingvovojo.wordpress.com, 2016-08-05"),
    "blogo-lingvovojo-grafologiaj-konsideroj": (2016, "SECONDARY", "a post of lingvovojo.wordpress.com, 2016-07-29"),
    "blogo-lingvovojo-andreo-cseh": (2015, "SECONDARY", "a post of lingvovojo.wordpress.com, 2015-11-28"),
    "blogo-lingvovojo-idoj-per-foto-bildoj": (2015, "SECONDARY", "a post of lingvovojo.wordpress.com, 2015-08-06"),
    "blogo-lingvovojo-la-numero-100-a-kongresa-evento-tutmonda": (2015, "SECONDARY", "a post of lingvovojo.wordpress.com, 2015-07-24"),
    "blogo-lingvovojo-la-vivo-de-zamenhof-7": (2015, "SECONDARY", "a post of lingvovojo.wordpress.com, 2015-04-03"),
    "blogo-lingvovojo-lidja-zamenhof": (2015, "SECONDARY", "a post of lingvovojo.wordpress.com, 2015-01-27"),
    "blogo-lingvovojo-zamenhof-ankau-paco-filozofo-kaj-certe-progre": (2014, "SECONDARY", "a post of lingvovojo.wordpress.com, 2014-11-23"),
    "blogo-lingvovojo-la-vivo-de-zamenhof-6": (2014, "SECONDARY", "a post of lingvovojo.wordpress.com, 2014-10-13"),
    "blogo-lingvovojo-la-vivo-de-zamenhof-4-studentaj-jaroj": (2014, "SECONDARY", "a post of lingvovojo.wordpress.com, 2014-06-13"),
    "blogo-lingvovojo-edmond-privat-lia-skribmaniero": (2014, "SECONDARY", "a post of lingvovojo.wordpress.com, 2014-06-07"),
    "blogo-lingvovojo-2-la-vivo-de-zamenhof-infano-en-bjalistok": (2014, "SECONDARY", "a post of lingvovojo.wordpress.com, 2014-04-03"),
    "blogo-lingvovojo-la-vivo-de-zamenhof-1": (2014, "SECONDARY", "a post of lingvovojo.wordpress.com, 2014-02-04"),
    "blogo-lingvovojo-la-personeco-de-louis-de-beaufront": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-07-30"),
    "blogo-lingvovojo-atesto-pri-zamenhof": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-07-17"),
    "blogo-lingvovojo-pioniro-uitterdyk": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-07-17"),
    "blogo-lingvovojo-lingva-komitato-1907": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-05-19"),
    "blogo-lingvovojo-pra-historio": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-05-19"),
    "blogo-lingvovojo-clarence-bicknell": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-05-03"),
    "blogo-lingvovojo-muziko-kaj-esperanto": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-04-28"),
    "blogo-lingvovojo-ili-diris": (2013, "SECONDARY", "a post of lingvovojo.wordpress.com, 2013-04-15"),
    "blogo-peripateante-tra-ttt-sen-titolo": (2020, "SECONDARY", "a post of peripateante-tra-ttt.blogspot.com, 2020-01-11"),
    "blogo-portalesperanto-historio-de-esperanto-en-kolombio": (2019, "SECONDARY", "a post of portalesperanto.blogspot.com, 2019-04-10"),
    "blogo-portalesperanto-historio-de-esperanto-en-brazilo": (2019, "SECONDARY", "a post of portalesperanto.blogspot.com, 2019-04-08"),
    "blogo-thejoyoflanguages-pioneers-of-esperanto-in-keighley": (2012, "SECONDARY", "a post of thejoyoflanguages.blogspot.com, 2012-01-04"),
    "blogo-thejoyoflanguages-who-was-the-first-british-esperantist": (2011, "SECONDARY", "a post of thejoyoflanguages.blogspot.com, 2011-12-29"),
    "blogo-thesutrolibrary-esperantujo-sutro-library": (2021, "SECONDARY", "a post of thesutrolibrary.wordpress.com_2021_11_01_esperantujo, 2021-11-01"),
    "blogo-tolkieniano-tolkien-collection-the-educational-value-of-e": (2014, "SECONDARY", "a post of tolkieniano.blogspot.com_2014_03_the-educational-value-of-esperanto-word.html, 2014-03"),
})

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
    """items under the 1931 cutoff: primary language Ido, Occidental, Novial, Latino sine flexione or Idiom Neutral (the newest
    language table), and the named born-digital Occidental texts. IDIOM NEUTRAL (the editor 2026-10-31 02:4x; the rule by language 2026-12-17, the debt review's CU29):
    the gate has no Idiom Neutral model, so no table row names it yet; the one item so far, Progres, stays a RULED row"""
    tabs = sorted(glob.glob(os.path.join(G, "OCR-TEXT-LANGUAGES-20*.tsv")))
    out = set()
    for l in (open(tabs[-1], encoding="utf-8") if tabs else []):
        x = l.rstrip("\n").split("\t")
        if not l.startswith("#") and len(x) > 1 and x[1].split(",")[0] in ("ido", "occidental", "novial", "latino-sine-flexione", "idiom-neutral"): out.add(x[0])   # Peano's Interlingua: the editor 2026-10-11 03:1x, to the 1931 cutoff as for Ido, Occidental and Novial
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


WIKI = re.compile(r"^wikipedia-")   # typed pages of the Wikipedias, every one saved in 2026 (the signed lists)
ENCYCL = re.compile(r"ENCYCL|ENCYL_|^00_COUVERTURE")   # Künzli, Svisa Enciklopedio Planlingva, filed in pieces


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    ap.add_argument("--reads", action="append", default=[], help="a readers' folder (KEY.tsv, *.return.md); repeatable")
    # a new batch's items have no row in the committed table, so no dates: a first table written elsewhere is read instead
    # (2026-11-07, cupel23's C13: the table is replaced only when committed, so the first pass cannot go to its fixed name)
    ap.add_argument("--table", default=os.path.join(G, "OCR-ITEM-TABLE.tsv"), help="the item table to read (default: geniza's)")
    a = ap.parse_args()
    # THE READERS' FOLDERS BY DEFAULT (Miles 2026-12-10 16:1x): runs 10e and 10f were written without --reads and so
    # lost the 322 dates the 2026-10-09 readers gave (written_from «read»), unnoticed until a table rebuild showed 223
    # rows losing their year; with no --reads, the two folders every earlier run named are read
    if not a.reads:
        a.reads = [os.path.join(G, "sources", "ocr-work", f) for f in ("item-dates-2026-10-09", "item-dates-2026-10-09-periodicals")]
    R = {}
    for fo in a.reads: R.update(reads(fo))
    if sum(1 for v in R.values() if v) < 300:
        sys.exit(f"the readers' returns gave only {len(R)} items (expected over 300): check --reads")
    if os.path.exists(a.out): sys.exit(f"--out {a.out} exists: choose a new name")
    PS = _mod("ps", "ocr-page-sequence.py"); K = _mod("ks", "kapis-share-tables.py")
    rows = K.rows(a.table)
    # born-digital items (2026-10-10): rows of their own even before the item table has them; dated from the text's header
    sys.path.insert(0, HERE); import born_digital_lines as BDL
    # A FINDER LIST HAS NO ROWS HERE (2026-12-22, Miles): the six journal indexes' 691 volumes (…-PROPOSED-biblio-indexes.txt, «a
    # finder, never to be signed»; the editor 2026-12-21) are searched, never cited as items, and a
    # key once given is never removed
    BD = {k: v for k, v in BDL.lists("proposed").items() if "biblio-indexes" not in v["file"]}; have = {r["item"] for r in rows}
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
                # A YEAR IN THE FIRST LINE IS NOT ALWAYS THE TEXT'S OWN (Miles, 2026-12-23; the editor 01:41): some 220 rows
                # had taken a birth year, or the first year of their subject («Jubileo de Ernest Drezen (1892-1937)» → 1892,
                # PRIMARY). A Wikipedia page is of the year it was saved (WIKI below); a year in the item's own name wins over
                # another one in the first line; a span of years, or a birth, dates nothing
                ny, l1 = YEAR.findall(it), first[0][2] if first else ""
                if WIKI.match(it):
                    y, how, ev = 2026, "saved", "a Wikipedia page, a living text: the year it was saved (" + BD[it]["file"] + ")"
                elif m and ny and int(ny[0]) != int(m.group(1)):
                    y, how, ev = int(ny[0]), "name", f"«{ny[0]}» in the file name; the text's first line, «{l1[:90]}», gives a year of its subject"
                elif m and not ny and (re.search(m.group(1) + r"\)?\s*[—–-]\s*(1[5-9]|20)\d\d", l1) or re.search(r"(?i)(naskiĝ|\bnask\.|\bborn\b|родил|geboren|\* ?)[^.;]{0,30}" + m.group(1), l1)):
                    ev = f"no year: the text's first line, «{l1[:90]}», gives the years of its subject"
                elif m:
                    y, how, ev = int(m.group(1)), "text heading", f"the text's first line: «{l1[:90]}»"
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
        if it in NO_YEAR: y, wr, ev = None, None, ""   # ruled yearless: whatever the steps above found is dropped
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
