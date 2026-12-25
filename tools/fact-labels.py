#!/usr/bin/env python3
"""Fact labels that show the source, AUTH-DATE:PAGE/PARA (ocr/method/FACT-LABELS-PROPOSAL-2026-10-15.md; the editor,
2026-10-15; 2026-10-17 23:3x, on the biographies still citing L-numbers; to the plan, and
).

    tools/fact-labels.py <stem> <tag>

A display layer: the readers keep citing L-numbers, the numbers of the frozen profile they read; this tool shows each
line by its label. The label: the work's siglum (since 2026-10-24 the signed sigla, profiles/SIGLA.tsv, with the place
within the work by profiles/SIGLA-PLACES.tsv, «AmEsp 1910 v7.3», through tools/sigla.py, by the item key of the line's
locator; a work with no signed siglum gets no label, «?», and is listed with the rule's proposal for the editor's sign-off:
no code is coined here any more, the editor), the place
(the printed page, by the locator's «prese» and the page map, since 2026-10-25: see printed(); the ¶ or the line) and a letter, the line's order among all the lines of its dowse file at that
item and place, every person together (a, b, … z, aa, ab …). A copy («⟦kopio el X⟧») is found in the dowse file as its
original and so carries the original's label: one witness, visibly. The line is found in its dowse file by its anchor
and locator, else by the start of its fact; one found in neither (a line the dowse has since changed: the label is good
for one dowse, the editor, 2026-10-15) gets its place and «?».

Writes, in smelt/<stem>/: LABELS-<tag>.tsv (L, label, the dowse file); PROFILE-LABELLED-<tag>.md (the frozen profile,
each fact line headed «LABEL : L‹n› :»); and, where the biography exists, S4-LABELLED-<tag>.md (S4-VIEW-<tag>.md, or
the return, with every L-number written as its label, and «Referencoj» appended: each work code it cites with its full
entry, from OCR-ITEM-TABLE.tsv's citation). Derived copies, rewritten at each run. Ezri, 2026-10-17."""
import collections, csv, importlib.util, os, re, sys
import sigla
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
# THE PLACE OF PUBLICATION IN ESPERANTO (the editor, 2026-11-11, of «Progreso (Paris; la organo de Ido)»: «Parizo» expected: a place
# of publication in a citation is given in Esperanto unless it is part of a title, a general rule
# of the references, which the others follow): a reference entry's place, by smelt/LOKNOMOJ-REFERENCOJ.tsv (the
# gazetteer's forms), where it stands as a place («(Paris», «; Paris», «. Paris:»), never inside a title (*…*) or a link
_EO_PLACES = None


def eo_places(s):
    global _EO_PLACES
    if _EO_PLACES is None:
        p = os.path.join(G, "smelt", "LOKNOMOJ-REFERENCOJ.tsv")
        rows = [l.split("\t") for l in open(p, encoding="utf-8").read().split("\n")[1:] if l.strip()] if os.path.exists(p) else []
        _EO_PLACES = [(re.compile(rf"(?:(?<=\()|(?<=[.;,] )){re.escape(w)}(?=[;:,.)\s]|$)"), e) for w, e, *_ in sorted(rows, key=lambda r: -len(r[0]))]
    parts = re.split(r"(\*\*[^*\n]+\*\*|\*[^*\n]+\*|<[^>\n]+>|https?://\S+)", s or "")   # bold first, or its stars pair with an italic's
    for i in range(0, len(parts), 2):
        for rx, e in _EO_PLACES: parts[i] = rx.sub(e, parts[i])
    return "".join(parts)


LOC = re.compile(r"^\s*([\w.-]+), (?:PDF (\d+)(?: \(prese ([^)]*)\))?|¶ ?(\d+)|l\. ?(\d+)|p\. ?(\d+))")   # «p. N» (2026-11-10): a printed page with no scan, a web transcription of a printed journal (Cosmogl)   # «l. N»: a saved web page's line (2026-10-19)

# THE PRINTED PAGE, NEVER THE PDF PAGE (2026-10-25, the editor, on the sigla page
#). The place of a scanned page, in this order: the
# number the legilo read on the page («(prese 17)»); the page map (geniza/ocr/runs/OCR-PAGE-MAP.tsv, tools/ocr-page-
# sequence.py map): its number as read; «∴15», extrapolated (from the issue's or the volume's pagination, or by the legilo);
# «[15]», counted (an item that prints no numbers at all); the legilo's word for a page with no number («[kovrilo]», «[interna kovrilo]»); and only
# where none of these is to be had, «{14}» (was «[PDF 14]» to 2026-11-09). A paragraph of a typed text «¶12», a saved web page's line «l.40».
_MAP, _KEYITEM = None, None
MANKAS = "siglo mankas"   # a line whose source has no siglum yet (the editor, 2026-11-09)
NUM = re.compile(r"[0-9]+(?:[–-][0-9]+)?|[ivxlcdm]+|[IVXLCDM]+")

def _map():
    global _MAP, _KEYITEM
    if _MAP is None:
        import unicodedata
        _MAP = {}
        for r in csv.DictReader((x for x in open(os.path.join(G, "ocr", "runs", "OCR-PAGE-MAP.tsv"), encoding="utf-8") if not x.startswith("#")), delimiter="\t"):
            if r.get("pdf_page", "").isdigit(): _MAP[(unicodedata.normalize("NFC", r["item"]), int(r["pdf_page"]))] = r
        _KEYITEM = {k: unicodedata.normalize("NFC", r["item"]) for k, r in sigla.table().items()}
    return _MAP

def printed(key, pdf, prese=None):
    """The place a label gives a scanned page: the printed page, as above."""
    # THE TWO INFERRED FORMS (2026-10-25; Miles: the editor's forms of 8 Oct keep «n (extrap. from iss.)» and «n
    # (counted)» apart, «counted» for items that print no numbers at all; the editor: «[15] for counted pages, ∴15 for
    # extrapolated»): a page map's «count» is «[15]»; its «iss» and «vol», and a number the legilo inferred, «∴15»
    w = (prese or "").strip()
    if NUM.fullmatch(w): return w
    r = _map().get((_KEYITEM.get(key, key), pdf))
    if r and NUM.fullmatch((r.get("printed") or "").strip()):
        n, src = r["printed"].strip(), r.get("source")
        if src == "read" and not w: return n
        # «≈15», not «∴15» (2026-10-27; the editor): «∴» is the
        # biographies' mark for «concluded from the lines», one sign with two meanings in the key; the page keeps «≈»
        return f"[{n}]" if src == "count" else f"≈{n}"
    m = re.fullmatch(r"\[(\d+)\]", w) or re.match(r"(\d+)\s*(?:\?|, kalkulita)", w)
    if m: return f"≈{m.group(1)}"
    # A COVER WITH ITS SCAN PAGE (2026-12-17, the smelt's build debt (e), ebner-B4: every advertisement on the covers of
    # Germana Esperantisto 1905, one ANNO year file, labelled «GermEsp 1905#90:[interna kovrilo]ad», the issues not told
    # apart): a page the legilo names by its word, not its number, keeps the scan's page beside it, «[interna kovrilo]{10}»
    if re.search(r"kovrilo|titolpaĝo|aldono", w): return f"[{w}]{{{pdf}}}"
    return f"{{{pdf}}}"   # «{14}», the editor 2026-11-09

def work(key):
    """The label's head for an item key («AmEsp 1910 v7.3»), the work's entry, and why there is none."""
    return sigla.head(key)

def qual(key, pdf):
    """The key qualified «KEY@pdf:N» where its work's place rules go by PDF range (sigla.py, 2026-11-23: one item binding
    several parts with their own paging, the NYPL volume of the Esperantista Dokumentaro), so that the part is found
    from the PDF page; the place written is still the printed page. Any other key as it is."""
    return f"{key}@pdf:{pdf}" if sigla.paged(key) else key

def rule(key):
    """The rule's siglum for a work with none, a proposal for SIGLA.tsv (tools/sigla-propose.py's rule)."""
    sp = importlib.util.spec_from_file_location("sigla_propose", os.path.join(ROOT, "tools", "sigla-propose.py"))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m.rule(key)

def locator(l):
    """(item key, place) of a fact line's first locator field, or None; an old roster or fold line's locator by text
    file (`old_locator`) when no field has the item form."""
    # A «p. N» FIELD WAITS FOR A BETTER ONE (2026-12-14, round 3's sigla: 8 false keys, «CEOLE», «OVP», «LZ2», «Bruijn»,
    # «Steier», «korty», «matik», «peranto», were the quote field's opening «X, p. N», read before the true locator
    # «gorecka-korjenkov-…, PDF 151» in the next field): the first «PDF / ¶ / l.» locator wins; a «p. N» only if none follows
    later = None
    for p in l.split(" · "):
        # AN ABSENCE OR A SWEEP (2026-11-10; the editor, on the Belga Sonorilo sweep: as with the absence sweeps
        # already ruled on, the source cited with no particular issue): «absence:SIGLA[,SIGLA] [extent]» or
        # «sweep:…», the sigla of the works searched and the extent searched (years), no page and no letter
        am = re.fullmatch(r"\s*(?:absence|sweep):([\w.,\-]+)(?:\s+(.+?))?\s*", p)
        if am: return "absence:" + am.group(1), (am.group(2) or "").strip()
        m = LOC.match(p)
        # «p. N» only after a key with a letter (2026-11-10: «1899, p. …» in a field of lesperantiste-dowse.md read as key «1899»)
        if m and m.group(6) and not re.search(r"[A-Za-z]", m.group(1)): m = None
        if m:
            if m.group(2): return qual(m.group(1), int(m.group(2))), printed(m.group(1), int(m.group(2)), m.group(3))
            if m.group(6):
                if later is None: later = (m.group(1), m.group(6))
                continue
            return m.group(1), f"¶{m.group(4)}" if m.group(4) else f"l.{m.group(5)}"
    if later: return later
    pl = path_locator(l)
    if pl: return pl
    o = old_locator(l)
    if o: return (qual(o[0], int(o[1])), printed(o[0], int(o[1])))
    b = bare_locator(l)
    if b: return b
    pr = prose_locator(l)
    if pr: return pr
    # A VOLUME WITH NO PAGE (2026-11-10; the editor to «BelgSon 1912v» for «belgasonorilo-1912», «la paĝo ne troviĝis»):
    # a field that is an item key alone, its work signed, labelled by the siglum and place only
    for p in l.split(" · ")[2:]:
        k = p.strip()
        if re.fullmatch(r"[A-Za-z][\w.\-]*", k) and len(k) > 6 and work(k)[0]: return "volume:" + k, ""
    return own_doc_locator(l)

# THE FILE-PATH LOCATORS (2026-11-09; the hand dowses' «sources/<dir>/…/<file> l.N (…)», which held 13 labelled copies; the
# editor): an item's file (its stem in the item table, less «.embedded», «_djvu», «_text»; or its key form, lower case
# with «-», taken by a siglum's match) at its printed page: the parenthesis's «prese p. N», else the PDF page by the file's
# «=== page N ===» markers or form feeds, through printed(); a saved page that is no item, its stem as key, «l.N»; an item's
# file with no page to be had gives no locator, never «l.N» for a printed work (2026-10-25: always the printed page
# number), and its line stays «siglo mankas»
PATHLOC = re.compile(r"sources/(.+?\.(?:txt|wikitext|md|html?))\s+l\.\s?(\d+)(?:\s*\(([^)]*)\))?")

BARELOC = re.compile(r"(?<![/\w.-])([\w.-]+\.txt)\s+l\.\s?(\d+)")

# THE PROSE LOCATORS (2026-12-14, the editor 22:1x, of round 3's 1,070 lines): a source named
# in words, as the old roster lines and the hand dowses wrote it, read as it stands into a key a signed siglum takes; the
# place where the words give one, else none, and the label is then the siglum and the article alone, never an invented
# page («Wikip eo Per Ahlberg»). Tried after every other form, so a line with a proper locator never comes here.
PROSE = [
    # «eo.wikipedia «Per Ahlberg» (rev. 2024-12-28)», «ru.wikipedia, «Лойко, …»»: the article, by Wikip's «‹lang›wiki-» keys
    (re.compile(r"\b([a-z]{2,3})\.wikipedia,? «([^»]+)»"), lambda m: (f"{m.group(1)}wiki-{m.group(2)}", "")),
    # «https://sezonoj.ru/2015/03/bourlet/»: Korĵenkov's column, by KorĵSez's keys (the year, the month, the slug)
    (re.compile(r"https?://sezonoj\.ru/(\d{4})/(\d\d)/([^/\s,»)]+)"), lambda m: (f"korzhenkov-sezonoj-{m.group(1)}-{m.group(2)}-{m.group(3)}", "")),
    # «Pioniroj blog, post 2019-11-25/1-a-parto-…»: the post, by PionBlog's keys (its date and slug)
    (re.compile(r"Pioniroj blog, post (\d{4}-\d\d-\d\d)/([^,\s]+)"), lambda m: (f"pioniroj-{m.group(1)}-{m.group(2)}", "")),
    # our own document cited by its path, «profiles/by-source/belga-esperantisto-people-2026-09-11» (GZ by name)
    (re.compile(r"^\s*(?:profiles/by-source/)?((?:[a-z0-9]+-)+20\d\d-\d\d-\d\d)(?:\.md)?\s*$"), lambda m: (m.group(1), "")),
    # the Jubilee Tolstoj by volume and page, «Полное собрание сочинений, vol. 66–67, 1953, pp. 221, 223»
    (re.compile(r"Полное собрание сочинений, vol\. (\d+)(?:–\d+)?, \d{4}, pp?\. (\d+)"), lambda m: (f"tolstoy-pss-{m.group(1)}", m.group(2))),
    # the Jubilee Tolstoj's diaries by their year and page, «Полное собрание сочинений, la taglibroj, 1952, p. 176»
    (re.compile(r"Полное собрание сочинений, la taglibroj, (\d{4}), p\. ?(\d+)"), lambda m: (f"tolstoy-pss-taglibroj-{m.group(1)}", m.group(2))),
    # Malov's Doukhobors from Google Books, «P. N. Malov, Духоборцы, …, 1948, p. 91»; Moulin's Déjà Vu, «(2018) ch. 2»
    (re.compile(r"P\. N\. Malov, Духоборцы[^·]*?(\d{4}), p\. ?(\d+)"), lambda m: (f"malov-duhobortsy-{m.group(1)}", m.group(2))),
    (re.compile(r"Moulin, The Cognitive Neuropsychology of Déjà Vu \((\d{4})\) ch\. ?(\d+)"), lambda m: (f"moulin-cognitive-neuropsychology-deja-vu-{m.group(1)}", "ĉap. " + m.group(2))),
    # a bitarkivo issue file of Bulgara Esperantisto, «bulgaraesperantisto_1922_j03_n08-09_apr-maj_djvu.txt l.3362»
    (re.compile(r"\bbulgaraesperantisto_(\d{4})_j\d+_n0*(\d+)(?:-0*(\d+))?_\S*?_djvu\.txt l\.\s?(\d+)"),
     lambda m: (f"bulgaraesperantisto-{m.group(1)}-n{m.group(2)}" + (f"-{m.group(3)}" if m.group(3) else ""), f"l.{m.group(4)}")),
    # «LI Aug 1896»: *Lingvo Internacia* by its year alone (the editor 2026-12-15 09:2x)
    (re.compile(r"^\s*LI (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* (\d{4})\s*$"), lambda m: (f"lingvo-internacia-{m.group(1)}", "")),
    # a post saved as «sources/pioniroj-de-esperanto/‹date›-‹slug›/post.txt»: the post, by its folder
    (re.compile(r"sources/pioniroj-de-esperanto/(\d{4}-\d\d-\d\d)-([^/\s]+)/"), lambda m: (f"pioniroj-{m.group(1)}-{m.group(2)}", "")),
    # «Saturday Observer 9 Nov 1907, No. 90 (Trove 289361370) l.8128»: the issue by its date, the place the issue (no page)
    (re.compile(r"Saturday Observer (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* (\d{4})"),
     lambda m: (f"saturday-observer-{m.group(3)}-{'JanFebMarAprMayJunJulAugSepOctNovDec'.index(m.group(2)) // 3 + 1:02d}-{int(m.group(1)):02d}", "")),
    # «Esperanto-UEA_1923_n279_nov_djvu.txt l.2809», «BelgaEsperantisto_1921_n079-080_sep-okt_djvu.txt l.741»: the bitarkivo
    # issue files by the periodicals' keys, the line in the file as the place (no page in these texts)
    (re.compile(r"\bEsperanto-UEA_(\d{4})_n(\d+)(?:-\d+)?_\S*?_djvu\.txt l\.\s?(\d+)"), lambda m: (f"esperanto-uea-{m.group(1)}-n{m.group(2)}", f"l.{m.group(3)}")),
    (re.compile(r"\bAmerikaEsperantisto_(\d{4})_v(\d+)_n(\d+)\S*?_djvu\.txt l\.\s?(\d+)"),
     lambda m: (f"amerikaesperantisto-{m.group(1)}-v{m.group(2)}-n{m.group(3)}", f"l.{m.group(4)}")),
    (re.compile(r"\bLiteraturaMondo_(\d{4})_n0*(\d+)\S*?_djvu\.txt l\.\s?(\d+)"), lambda m: (f"literatura-mondo-{m.group(1)}-{m.group(2)}", f"l.{m.group(3)}")),
    # the Originala Verkaro by its printed page or its own numbering («OV II.32», «OV V.69–70»; 2026-12-15, the 1888 warrant's lines)
    (re.compile(r"Originala Verkaro, presita eldono, p\. ?(\d+)"), lambda m: ("dietterle-1929-ov-leteroj-wikisource", m.group(1))),
    (re.compile(r"Originala Verkaro, OV ([IVX]+\.\d+(?:–\d+)?)"), lambda m: ("dietterle-1929-ov-leteroj-wikisource", m.group(1))),
    # Waringhien's Leteroj by the letters' numbers, «n-roj 79, 81, 85»
    (re.compile(r"Waringhien, Leteroj de Zamenhof, n-ro?j? ([\d, ]+\d)"), lambda m: ("leteroj-de-zamenhof-waringhien", "n-ro " + m.group(1))),
    # *Lingvo Internacia* by year and number, «*Lingvo Internacia* 1909 n-ro 1 (Jan), pp. 21–24»
    (re.compile(r"\*Lingvo Internacia\* (\d{4}) n-ro (\d+)\b[^,]*, pp?\. ?(\d+)"), lambda m: (f"lingvo-internacia-{m.group(1)}-{m.group(2)}", m.group(3))),
    # a web source by its address's own identifier, the place a page its words give (2026-12-15, the hand dowses' outside
    # works): Google Books «books/edition/_/ID», the Russian Academy's archive catalogues, the Geographical Society's
    # library, Trove's articles, vgd.ru's lists, KUL's dLibra, archive.org items, the ÖNB's Alma records, Rabis' pages
    (re.compile(r"books/edition/_/([\w-]+)[^·]*?(?:\bpp?\. ?(\d+))?"), lambda m: (f"googlebooks-{m.group(1)}", m.group(2) or "")),
    (re.compile(r"ras\.ru/(\w+?)archive/\d+_actview\.aspx\?id=(\d+)"), lambda m: (f"ras-{m.group(1)}-{m.group(2)}", "")),
    (re.compile(r"elib\.rgo\.ru/handle/\d+/(\d+)[^·]*?(?:\bp\. ?(\d+))?"), lambda m: (f"rgo-{m.group(1)}", m.group(2) or "")),
    (re.compile(r"Trove nla\.news-article(\d+)[^·]*?(?:\bp\. ?(\d+))?"), lambda m: (f"trove-{m.group(1)}", m.group(2) or "")),
    (re.compile(r"baza\.vgd\.ru/(\d+)/(\d+)/"), lambda m: (f"vgd-{m.group(1)}-{m.group(2)}", "")),
    (re.compile(r"dlibra\.kul\.pl/Content/(\d+)"), lambda m: (f"kul-dlibra-{m.group(1)}", "")),
    (re.compile(r"archive\.org (jbc\.bj\.uj\.edu\.pl\.[\w.]+)"), lambda m: (m.group(1).rstrip("."), "")),
    (re.compile(r"^\s*(ONB_alma\d+)\s*$"), lambda m: (m.group(1), "")),
    (re.compile(r"princeton-rabis/rabis-(\d{4})-(\d+)-p(\d+)\.jpg"), lambda m: (f"rabis-{m.group(1)}-{m.group(2)}", m.group(3))),
    (re.compile(r"\bBelgaEsperantisto_(\d{4})_n(\d+)(?:-(\d+))?_\S*?_djvu\.txt l\.\s?(\d+)"),
     lambda m: (f"belgaesperantisto-{m.group(1)}-{int(m.group(2))}" + (f"-{int(m.group(3))}" if m.group(3) else ""), f"l.{m.group(4)}")),
]

# a saved file named with its description and no line, or the line after the description: «sources/web-…/x.html (desc)»,
# «sources/web-…/digi-752184-p1.txt (Helsingin Sanomat …), l. 75»
PATHDESC = re.compile(r"sources/([^\s()`*]+?\.(?:txt|wikitext|md|html?|pdf))(?:\s*\(((?:[^()]|\([^()]*\))*)\))?(?:,?\s*l\.\s?(\d+))?")

def prose_locator(l):
    """(key, place) of a source named in words (PROSE), the first form found in the line's fields after the second; else a
    saved file named with a description (PATHDESC), keyed as path_locator keys it, the line or the printed page its words
    give as the place; or None (our own documents' lines: own_doc_locator, after the volume form)."""
    fs = l.split(" · ")
    # an item named by its file name with spaces (2026-12-15: «Vocabulaire français-Espéranto.1903, PDF 11 (prese …)»,
    # «Lingvo Internacia 1902.3.embedded.txt l.266–268 p.4»), which the item form's «[\w.-]+» does not take: the item table's key
    import unicodedata
    nfc = {unicodedata.normalize("NFC", k): v for k, v in _items().items()}   # «é» written either way
    for p in fs[2:]:
        m = re.match(r"\s*(.+?), PDF (\d+)(?: \(prese ([^)]*)\))?", p)
        if m and unicodedata.normalize("NFC", m.group(1)) in nfc:
            k = nfc[unicodedata.normalize("NFC", m.group(1))]; return qual(k, int(m.group(2))), printed(k, int(m.group(2)), m.group(3))
        m = re.match(r"\s*(.+?)(?:\.embedded)?\.txt l\.\s?\d+\S* p\.\s?(\d+)", p)
        if m and unicodedata.normalize("NFC", m.group(1)) in nfc: return nfc[unicodedata.normalize("NFC", m.group(1))], m.group(2)
    for p in fs[2:]:
        for rx, f in PROSE:
            m = rx.search(p)
            if m: return f(m)
    for p in fs[2:]:
        m = PATHDESC.search(p)
        if not m: continue
        path, desc, n = m.group(1), m.group(2) or "", m.group(3)
        stem = os.path.splitext(os.path.basename(path))[0]
        items = _items(); ss = (stem, re.sub(r"(?:\.embedded|_djvu|_text|\.layer)$", "", stem))
        key = next((items[s] for s in ss if s in items), None)
        if key is None:   # the file's name, else its folder's and its name together («korzhenkov-sezonoj/2015-07-trezoro-6.html»)
            d0 = re.sub(r"^web-\d{4}-\d\d-\d\d-", "", os.path.basename(os.path.dirname(path)))
            for s in ss + tuple(f"{d0}-{x}" for x in ss if d0):
                kf = re.sub(r"[_. ]+", "-", s.lower())
                if any(rx.search(kf) for rx, _r, _p in sigla.load()): key = kf; break
        key = key or stem
        pm = re.search(r"\bp\. ?(\d+)", desc)
        return key, (pm.group(1) if pm else f"l.{n}" if n else "")
    return None

def own_doc_locator(l):
    """A line of one of our own documents (the «⟵ `file`» its frozen copy ends with) that cites nothing the other forms read,
    nor a volume alone: the document itself, where a signed siglum takes its name (GZ), no place; or None."""
    fm = re.search(r"⟵ `([^`]+)`", l)
    if fm:
        stem = re.sub(r"(?:-fold-\d{4}-\d\d-\d\d)?\.md$", "", fm.group(1))
        if work(stem)[0]: return stem, ""
    return None

def bare_locator(l):
    """A bare file name and line, «EsperantoTriumfonta.1921.064.embedded.txt l.146» (the late-periodicals lookup, 2026-09-14):
    the first in the line, read as a path locator with the file found by its stem; tried last, after the old locators."""
    m = BARELOC.search(l)
    if not m: return None
    name, n = m.group(1), int(m.group(2))
    hp = _hand_pages().get((name, n))
    if hp: return hp
    stem = name[:-4]; ss = (stem, re.sub(r"(?:\.embedded|_djvu|_text)$", "", stem))
    items = _items(); key = next((items[s] for s in ss if s in items), None)
    if key is None:
        for s in ss:
            kf = re.sub(r"[_. ]+", "-", s.lower())
            if any(rx.search(kf) and rules and sigla.place(kf, rules) for rx, _r, rules in sigla.load()): key = kf; break
    if key is None: return None
    pg = _page_of_line(stem, n)
    return (qual(key, pg), printed(key, pg)) if pg else None

_HP = None
def _hand_pages():
    """(file under sources/, line) -> (item key, place), from profiles/LOCATOR-PAGES.tsv: the printed pages found by hand
    for lines cited through a text file with no page markers."""
    global _HP
    if _HP is None:
        _HP, p = {}, os.path.join(G, "profiles", "LOCATOR-PAGES.tsv")
        for r in (csv.DictReader((x for x in open(p, encoding="utf-8") if not x.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE) if os.path.exists(p) else []):
            _HP[(r["file"], int(r["line"]))] = (r["key"], r["place"])
    return _HP

def path_locator(l):
    for (f, _n), v in _hand_pages().items():   # a line whose locator is prose, by its words (LOCATOR-PAGES «text:»)
        if f.startswith("text:") and f[5:] in l: return v
    for p in l.split(" · "):
        m = PATHLOC.search(p)
        if not m: continue
        path, n, par = m.group(1), int(m.group(2)), m.group(3) or ""
        hp = _hand_pages().get((path, n))
        if hp: return hp   # the page found by hand (profiles/LOCATOR-PAGES.tsv)
        stem = os.path.splitext(os.path.basename(path))[0]
        items, key = _items(), None
        ss = (stem, re.sub(r"(?:\.embedded|_djvu|_text)$", "", stem))
        key = next((items[s] for s in ss if s in items), None)
        if key is None:   # the file's name, else its folder's and its name together (2026-12-15: «ocr/LatrobeValleyEsperantist/1978-67.txt»)
            d0 = os.path.basename(os.path.dirname(path))
            for s in ss + tuple(f"{d0}-{x}" for x in ss if d0):
                kf = re.sub(r"[_. ]+", "-", s.lower())
                if any(rx.search(kf) and rules and sigla.place(kf, rules) for rx, _r, rules in sigla.load()): key = kf; break
        pm = re.search(r"prese (?:p\. ?)?([0-9]+|[ivxlcdm]+)\b", par)
        if key is None:
            return stem, pm.group(1) if pm else f"l.{n}"   # a saved page; a printed book saved as text at its page
        if pm: return key, pm.group(1)
        pg = _page_of_line(stem, n, os.path.join(G, "sources", path))
        if pg: return qual(key, pg), printed(key, pg)
        if (sigla.table().get(key) or {}).get("origin", "").startswith("born-digital"): return key, f"l.{n}"   # a saved page with an item row
        if not path.endswith(".txt"): return key, f"l.{n}"   # a saved page (wikitext, html, md) a siglum's match takes
        return None
    return None

# THE OLD LINES' LOCATORS (2026-10-20, the editor; 100 of Beauchemin's 275 lines had no label
# in 19c, the old roster and fold lines, whose locators name a text file and a line or page, not an item): the text file's
# stem is an item of OCR-ITEM-TABLE.tsv («LEsperantiste.1901.7-8», «Lingvo Internacia 1901.3», «progreso7», «oge.3»), its
# key the work code's; the place, the PDF page: from the line number in the text file by its «=== page N ===» markers,
# else the page the locator writes («p.13», «scan p.26», «p342», «page-0026»).
_ITEMS, _TXT = None, None

def _items():
    global _ITEMS
    if _ITEMS is None:
        _ITEMS = {}
        for r in csv.DictReader((x for x in open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") if not x.startswith("#")), delimiter="\t"):
            if r.get("item") and r.get("key"): _ITEMS[r["item"].strip()] = r["key"].strip()
    return _ITEMS

def _txt(item):
    global _TXT
    if _TXT is None:
        _TXT = {}
        for root, _, fs in os.walk(os.path.join(G, "sources")):
            for f in fs:
                if f.endswith(".txt") and (f[:-4] not in _TXT or os.sep + "ocr" + os.sep in os.path.join(root, f).replace(os.path.join(G, "sources"), "")[:5]):
                    _TXT[f[:-4]] = os.path.join(root, f)   # sources/ocr/ first: the OCR the old runs read
    return _TXT.get(item)

_PAGES = {}
def _page_of_line(item, n, path=None):
    p = path if path and os.path.exists(path) else _txt(item)   # the file the locator names, if it names one (oge.3 in ocr-oge/)
    if not p: return None
    if p not in _PAGES:
        xs = open(p, encoding="utf-8", errors="replace").read().split("\n")
        _PAGES[p] = [int(m.group(1)) if (m := re.match(r"=== page (\d+) ===", x)) else None for x in xs]
        if not any(_PAGES[p]) and any("\f" in x for x in xs):   # a text with form feeds, one a page (pdftotext)
            pg, marks = 1, []
            for x in xs:
                marks.append(pg); pg += x.count("\f")
            _PAGES[p] = marks
    marks = _PAGES[p]
    if not any(marks) or n < 1 or n > len(marks): return None
    return next((m for m in reversed(marks[:n]) if m), None)

def old_locator(l):
    items = _items()
    ps = l.split(" · ")
    for p in ps[2:]:
        m = re.search(r"([A-Za-z][\w.\-]*?)(?:\.arb)?/page-(\d+)", p)
        if m and m.group(1) in items: return items[m.group(1)], str(int(m.group(2)))
        cands = re.findall(r"([A-Za-z][\w .\-]*?)\.(?:arb\.)?txt", p) + re.findall(r"\b([A-Za-z][A-Za-z]*\.?\d+(?:[.\-]\d+)*)\b", p)
        for c in cands:
            c = c.strip().split("/")[-1]
            words = c.split(" ")
            item = next((" ".join(words[i:]) for i in range(len(words)) if " ".join(words[i:]) in items), None)
            if not item: continue
            after = p[p.find(c) + len(c):]
            # the page the locator writes first (the line numbers are those of the OCR the old run read, which a later
            # OCR renumbers: Lingvo Internacia 1901.2 l.1778 is p.16 in sources/ocr/, p.31 by another copy's markers)
            pm = re.search(r"(?:scan |PDF )?\bp\.?\s?(\d+)", after)
            page = int(pm.group(1)) if pm else None
            if page is None:
                ln = re.match(r"(?:\.(?:arb\.)?txt)?(?:`)?\s*(?::|ll?\.\s?|L)(\d+)", after)
                pth = re.search(r"(sources/[^`\s:]+?\.txt)", p)
                page = _page_of_line(item, int(ln.group(1)), os.path.join(G, pth.group(1)) if pth else None) if ln else None
            if page is not None: return items[item], str(page)
    return None

def anchor(l):
    ps = l.split(" · ")
    return ps[3].strip() if len(ps) > 4 else ""

def fact(l):
    ps = l.split(" · ")
    return re.sub(r"^\*\*\([^)]*\)\*\* ", "", ps[2]).strip() if len(ps) > 4 else ""

def letters(n):
    s = ""
    while True:
        s = chr(97 + n % 26) + s; n = n // 26 - 1
        if n < 0: return s

# A FILE NAME PRINTED AS A SOURCE (2026-12-24, Quark; found and asked by Ezri, 18:08): the relations over the years cite another
# person's line, which has no L-number in this profile, by its item: «[SAINT-MARTIN: houle-courcelles-2020-these-hal-tel-
# 03539635, PDF 54 (prese 42)]», some 3,000 places in 146 biographies. Each is written by the siglum of its work and its printed
# page, by work(), qual() and printed(), as a label without its letter: «[SAINT-MARTIN: HouleCourc2020:42]». A page's text line
# is dropped (the page is the place), and so is a place said twice after that; a further page of the same item follows it
# («EspGaz 1892.2:42, 43»); a run of one person and one siglum gives both once. A name with no signed siglum stays as it is,
# and the run lists it. Only in the biography, part 1.
FNAME = r"(?<![\w/.:-])((?=[\w.\-]*[A-Za-z])(?=[\w.\-]*[\d_-])[A-Za-z0-9][\w.\-]*[A-Za-z0-9])"   # a file name: a letter in it, and a digit, a hyphen or an underscore, never a word
_FL = r"(?:PDF \d+(?: \(prese [^)]*\))?(?:, l\. ?\d+(?:[–-]\d+)?)*|¶ ?\d+(?:, l\. ?\d+(?:[–-]\d+)?)*|l\. ?\d+(?:[–-]\d+)?|p\. ?\d+)"
FOREIGN = re.compile(FNAME + r", (" + _FL + r"(?:[;,] " + _FL + r")*)(?![\w<])")
_FONE = re.compile(r"PDF (\d+)(?: \(prese ([^)]*)\))?|¶ ?(\d+)|p\. ?(\d+)|l\. ?(\d+(?:[–-]\d+)?)")
NAMED = "\x01"   # around a person's name within a bracket, while the later passes read the bracket's labels (see unname())

def foreign(txt, keys, left):
    """TXT with each file name cited as a source written by its siglum. KEYS takes the head of each («LEsp 1901.6» -> its item
    key), for the references; LEFT counts the names with no signed siglum."""
    def places(key, locs):
        """[(head, place)] of one item's locators; None where it has no signed siglum"""
        out = []
        if key.endswith(".txt") and not work(key)[0]: key = key[:-4]
        paged = "PDF" in locs or "¶" in locs or "p." in locs
        for m in _FONE.finditer(locs):
            pdf, prese, par, pg, ln = m.groups()
            if ln and paged: continue
            k = qual(key, int(pdf)) if pdf else key
            code = work(k)[0]
            if not code: return None
            pl = printed(key, int(pdf), prese) if pdf else f"¶{par}" if par else pg if pg else f"l.{ln}"
            keys.setdefault(code, k)
            if (code, pl) not in out: out.append((code, pl))
        return out
    def one(m):
        ps = places(m.group(1), m.group(2))
        if not ps: left[m.group(1)] += 1; return m.group(0)
        return "; ".join(f"{c}:{p}" for c, p in ps)
    def bracket(m):
        new = FOREIGN.sub(one, m.group(1))
        if new == m.group(1): return m.group(0)
        runs, seen = [], set()   # [person, siglum head, [places]]
        who = None
        for x in new.split("; "):
            nm = re.match(r"([^\[\]:;\d<>¶]{2,80}): (?=\S)(.*)$", x)
            name, rest = (nm.group(1), nm.group(2)) if nm and " ".join(nm.group(1).split()[:1]).upper() == nm.group(1).split()[0] else (None, x)
            if name is None and who and runs and runs[-1][1] and rest.rpartition(":")[0].split(" ")[0] == runs[-1][1].split(" ")[0]: name = who   # a further place of the same work: the same person's
            who = name
            if (name, rest) in seen: continue
            seen.add((name, rest))
            head, colon, pl = rest.rpartition(":")
            if runs and colon and runs[-1][0] == name and runs[-1][1] == head: runs[-1][2].append(pl); continue
            s0 = head.split(" ")[0]
            if runs and colon and " " in head and not head.startswith("Wikip ") and runs[-1][0] == name and (runs[-1][1] or "").split(" ")[0] == s0:
                runs[-1][2].append(head[len(s0) + 1:] + ":" + pl); runs[-1][1] = head; continue
            runs.append([name, head if colon else None, [rest]])
        return "[" + "; ".join((f"{NAMED}{n}{NAMED}; " if n else "") + ", ".join(ps) for n, _h, ps in runs) + "]"
    txt = re.sub(r"\[((?:[^\[\]\n]|\[[^\[\]\n]*\])+)\]", bracket, txt)
    return FOREIGN.sub(one, txt)   # and in the running text, outside any bracket

def unname(txt):
    """The persons' names put back before their labels: «\\x01MICHAUX\\x01; EdE:627» -> «MICHAUX: EdE:627». While they stand as
    parts of their own, group() leaves such a bracket as it is, and wikip-heads.py finds its «Wikip …» part at a part's start."""
    return re.sub(NAMED + r"([^" + NAMED + r"]*)" + NAMED + r"; ", r"\1: ", txt)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2: sys.exit(__doc__)
    stem, tag = args
    d = os.path.join(G, "smelt", stem)
    prof = open(os.path.join(d, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read().split("\n")
    # THE SIGLA FIRST (2026-10-19, the editor
    # since
    # 2026-10-24 the signed sigla, never a code coined here): every item key the profile's lines name with no signed
    # siglum, or none its work's place rules match, is listed with the rule's siglum, for a row in SIGLA.tsv and the
    # editor's sign-off; its lines get «?» until then.
    if "--add-codes" in sys.argv:
        sys.exit("refused: --add-codes is retired (2026-10-24, the editor); "
                 "propose the work's row in profiles/SIGLA.tsv, check it with tools/sigla-propose.py, and have it signed")
    keys = sorted({locator(l)[0] for l in prof if l.startswith("- $$$") and locator(l)})
    missing = [(k, work(k)[2]) for k in keys if not k.startswith(("absence:", "volume:")) and not work(k)[0]]
    nolocs = [i for i, l in enumerate(prof, 1) if l.startswith("- $$$") and not locator(l)]
    # BOTH LISTS PRINTED AFTER THE LABELS (2026-12-03, Ezri, smelt batch 6): only the lines and keys the current dowse file
    # did not mend, so a line it labels is not sent to the editor for a siglum row it does not need
    def report_first(label):
        left = [i for i in nolocs if label.get(i, (MANKAS,))[0] == MANKAS]
        if left: print(f"{len(left)} lines with no locator the tool reads, «siglo mankas» (mend each in its dowse file): "
                       + ", ".join(f"L{i}" for i in left[:40]) + (" …" if len(left) > 40 else ""))   # an absence's sigla are checked line by line
        keyed = {}
        for i, l in enumerate(prof, 1):
            if l.startswith("- $$$") and locator(l): keyed.setdefault(locator(l)[0], []).append(i)
        still = [(k, why) for k, why in missing if any(label.get(i, (MANKAS,))[0] == MANKAS for i in keyed.get(k, []))]
        if still:
            print(f"{len(still)} item keys with no label (a row for SIGLA.tsv or SIGLA-PLACES.tsv, then the editor's sign-off): "
                  + "; ".join(f"{k} ({why}; the rule's siglum {rule(k)})" if why == "no siglum" else f"{k} ({why})" for k, why in still))
    files, label, miss, nocode = {}, {}, [], {}
    unres_i = set()   # the lines with «siglo mankas» or a place with no letter, for LABELS-UNRESOLVED
    disp = {}; base = {}   # each line's work and locator as worked out today (2026-12-09)         # L-number → the label as the biography's copy shows it, the letter as a subscript
    absent = {}       # L-number → the sigla of an absence line (2026-11-10)
    fallback = {}     # L-number → the locator taken from the current dowse file, the frozen line having none (2026-11-16)
    hand = {}         # file → [(locator, second field)], for a hand file's short lines (2026-12-01)
    def hand_index(f):
        out = []
        for x in open(os.path.join(G, "profiles", "by-source", f), encoding="utf-8"):
            if not x.startswith("- $$$"): continue
            lx = locator(x); ps = x.split(" · ")
            if lx and len(ps) > 1: out.append((lx, re.sub(r"^\*\*\([^)]*\)\*\* ", "", ps[1].strip())[:60]))
        return out
    SIGNED = {r["siglum"]: r for r in sigla.rows(sigla.SIGLA) if r.get("status") == "signed"}
    for i, l in enumerate(prof, 1):
        if not l.startswith("- $$$"): continue
        fm = re.search(r"⟵ `([^`]+)`", l); loc = locator(l)
        if not fm or (not loc and not os.path.exists(os.path.join(G, "profiles", "by-source", fm.group(1)))):
            label[i] = (MANKAS, fm.group(1) if fm else ""); unres_i.add(i); continue
        f = fm.group(1)
        if f not in files:   # the dowse file: each line's (item, place) and its letter there, in the file's order
            seen, idx = {}, []
            for x in open(os.path.join(G, "profiles", "by-source", f), encoding="utf-8"):
                if not x.startswith("- $$$"): continue
                lx = locator(x)
                if not lx: continue
                n = seen.get(lx, 0); seen[lx] = n + 1
                idx.append((lx, anchor(x), fact(x)[:40], letters(n)))
            files[f] = idx
        # A FROZEN LOCATOR THAT GIVES NO LABEL (2026-12-03, Ezri, smelt batch 6, Javal's L1888; the editor: his standing rule is that sweeps carry the journal’s sigil): the frozen line's key has no siglum or no place rule
        # (Javal's count line froze citing our own sweep document, «belga-sonorilo-pioneer-sweep-2026-09-10, l. 41», since
        # mended to «sweep:BelgSon 1910–1911»), so it is treated as a line with no locator: the current dowse line's
        # locator, by the same lookup, else «siglo mankas» as before
        if loc and not loc[0].startswith(("absence:", "volume:")) and not work(loc[0])[0]: loc = None
        if not loc:
            # THE LOCATOR FROM THE CURRENT DOWSE FILE (the editor, 2026-11-16 19:1x; batch 1, 14 biographies held): the
            # frozen line has no locator this tool reads, so a mend made in its dowse file after the freeze (Zakrzewski's 22
            # lines with the title for the item key) never reached the labels. The same line is found in the current dowse
            # file by its anchor, else its fact, as below, and labelled from that line's locator; only where every match
            # agrees on one locator, else it stays «siglo mankas». Counted in the run's report.
            a0, f0 = anchor(l), fact(l)[:40]
            # A HAND FILE'S SHORT LINE'S THEMES ARE NO ANCHOR (2026-12-04, Ezri, smelt batch 10): in «date · fact · locator ·
            # themes · voice», anchor() reads the themes and fact() the old locator, so De Beaufront's L2474, L6762, L8131 and
            # L8140 took the locator of another person's line that shared «[E5][BIO]», «[B][G]» or «[G]»; such a line goes
            # straight to the hand-file comparison below
            if re.fullmatch(r"(?:\[[^\]]*\])+", a0): a0 = f0 = ""
            # anchor and fact together first: one anchor is often shared by several persons' lines at neighbouring places
            # (Chettiar's L9, Zakrzewski's list of the best-known Esperantists, 2026-11-16)
            c = ([x for x in files[f] if a0 and f0 and x[1] == a0 and x[2] == f0] or [x for x in files[f] if a0 and x[1] == a0]
                 or [x for x in files[f] if f0 and x[2] == f0])
            # A HAND FILE'S SHORT LINE (2026-12-01, Ezri; smelt batch 4, Schneeberger's L3305 and L3629 from
            # wikipedias-eo-io-roster-2026-09-13.md): «date · fact · locator · themes · voice», so anchor() reads its themes and
            # fact() its old locator, and a locator mended after the freeze is never matched; then the line's own fact field
            # (the second) is compared, only where the matches above give no single locator
            if len({x[0] for x in c}) != 1:
                # (2026-12-07, Ezri, smelt batch 7: the frozen line carries its qualifier on the fact, «**(Charles)** io.wikipedia
                # gives …», the hand line in its head, «$$$ LEMAIRE $$$ (Charles)», so the two never matched; the qualifier off
                # both sides, as fact() does; Lemaire's L6, L76, L1880, L3352 and Mudie's L1729)
                h0 = re.sub(r"^\*\*\([^)]*\)\*\* ", "", l.split(" · ")[1].strip())[:60] if len(l.split(" · ")) > 1 else ""
                c2 = [x for x in hand.setdefault(f, hand_index(f)) if h0 and x[1] == h0]
                if len({x[0] for x in c2}) == 1: c = c2
            if len({x[0] for x in c}) != 1: label[i] = (MANKAS, f); unres_i.add(i); continue
            loc = c[0][0]; fallback[i] = loc
        if loc[0].startswith("volume:"):
            label[i] = (work(loc[0][7:])[0], f); unres_i.add(i); continue   # a difekto to remedy (the editor, 2026-11-10)
        if loc[0].startswith("absence:"):   # an absence: the sigla and the extent searched, no page, no letter (2026-11-10)
            # a retired siglum named in an absence takes its successor, the signed row whose «old» names it (2026-12-14:
            # the nine language Wikipedias folded into «Wikip», the language a word of the place: «EoWikip» -> «Wikip eo»)
            old = {o.strip(): r["siglum"] for _rx, r, _p in sigla.load() if r.get("status") == "signed"
                   for o in (r.get("old") or "").split(",") if o.strip()}
            sigs = [(f"{old[s]} {s[:-5].lower()}" if old[s] == "Wikip" and s.endswith("Wikip") else old[s])
                    if s not in SIGNED and s in old else s for s in loc[0][8:].split(",")]
            bad = [s for s in sigs if s not in SIGNED and s.split(" ")[0] not in SIGNED]
            if bad: nocode[loc[0]] = "siglum " + ", ".join(bad) + " not signed"; label[i] = (MANKAS, f); unres_i.add(i); continue
            label[i] = (", ".join(sigs) + (", " + loc[1] if loc[1] else ""), f); absent[i] = sigs; continue
        code, _, why = work(loc[0])
        if not code: nocode[loc[0]] = why; label[i] = (MANKAS, f); unres_i.add(i); continue
        if loc[1] == "":   # a prose locator with no place: the siglum and its article alone, no letter, no lookup (2026-12-14)
            label[i] = (code, f); base[i] = code; continue
        a, ft = anchor(l), fact(l)[:40]
        hit = next((x for x in files[f] if x[0] == loc and a and x[1] == a), None) \
              or next((x for x in files[f] if x[0] == loc and ft and x[2] == ft), None)
        if not hit: miss.append(i); unres_i.add(i)
        label[i] = (f"{code}:{loc[1]}{hit[3] if hit else ''}", f); base[i] = f"{code}:{loc[1]}"
        if hit and hit[3]: disp[i] = f"{code}:{loc[1]}<sub>{hit[3]}</sub>"   # the copy's form, the letter apart
    # --keep-labels (2026-12-09, Ezri, rebuilding the labelled copies of release 0.2's biographies after the throughlines round):
    # the labels of LABELS-<tag>.tsv as they stand, not worked out again, since a letter follows the dowse file of today (a
    # re-run moved 156 of Mudie's and 376 of Bourlet's) and the release's tables were cut with the old ones: one slice in time
    lp0 = os.path.join(d, f"LABELS-{tag}.tsv")
    if "--keep-labels" in sys.argv and os.path.exists(lp0):
        old = {int(f[0][1:]): (f[1], f[2] if len(f) > 2 else "") for f in (l.rstrip("\n").split("\t") for l in open(lp0, encoding="utf-8").read().split("\n")[1:]) if f and re.match(r"L\d+$", f[0])}
        for i, v in old.items():
            label[i] = v
            # the letter apart for the copy: after the locator worked out today where the old label begins with it (a roman page,
            # «BritEsp 1914.115:iid», or a braced one, «Holz1969:{125}a», kept their subscript only so: 2026-12-09 18:5x), else
            # after a digit, «}» or «]»
            rest = v[0][len(base[i]):] if i in base and v[0].startswith(base[i]) else None
            m = (base[i], rest) if rest and re.fullmatch(r"[a-z]+", rest) else (lambda g: g.groups() if g else None)(re.match(r"^(.*:[^:]*?[\d\]\}])([a-z]+)$", v[0]))
            if m: disp[i] = f"{m[0]}<sub>{m[1]}</sub>"
            else: disp.pop(i, None)
    report_first(label)
    with open(os.path.join(d, f"LABELS-{tag}.tsv"), "w", encoding="utf-8") as fh:
        fh.write("L\tlabel\tdowse file\n" + "".join(f"L{i}\t{lb}\t{f}\n" for i, (lb, f) in sorted(label.items())))
    out = [f"{label[i][0]} : L{i} : {l[2:]}" if i in label else l for i, l in enumerate(prof, 1)]
    head = (f"`[tools/fact-labels.py: PROFILE-FROZEN-{tag}.md, each fact line headed by its label and its L-number; the label "
            f"AUTH-DATE:PAGE/PARA and the line's letter on that page or paragraph of its dowse file, all persons together.]`")
    out.insert(1, "\n" + head)
    open(os.path.join(d, f"PROFILE-LABELLED-{tag}.md"), "w", encoding="utf-8").write("\n".join(out))
    print(f"{stem} {tag}: {len(label)} lines labelled; {len(miss)} found in no dowse line (place and «?»)"
          + (f"; no label for {', '.join(sorted(nocode))}" if nocode else "")
          + (f"; {len(fallback)} with the locator of the current dowse file, the frozen line having none: "
             + ", ".join(f"L{i}" for i in sorted(fallback)[:20]) + (" …" if len(fallback) > 20 else "") if fallback else ""))
    # THEN THE «?» LEFT, each with its reason, for resolving (2026-10-19): no locator the tool reads (an old roster or
    # fold line, a locator by file path); no work code; or the line not found in its dowse file by anchor or fact.
    unres = []
    for i, (lb, f) in sorted(label.items()):
        if i not in unres_i: continue
        l = prof[i - 1]; loc = fallback.get(i) or locator(l)
        why = ("no locator of the form ‹item›, PDF N / ¶ N / l. N" if not loc else
               "DIFEKTO por estonta riparo: volumo sen paĝo (la paĝo ne troviĝis); trovu la paĝon kaj skribu ĝin en la dowse" if loc[0].startswith("volume:") else
               f"no label: {nocode[loc[0]]}" if loc[0] in nocode else "not found in its dowse file by anchor or by fact")
        unres.append(f"- L{i} · {f} · {why} · `{l[2:160]}`")
    up = os.path.join(d, f"LABELS-UNRESOLVED-{tag}.md")
    open(up, "w", encoding="utf-8").write(
        f"# The «?» labels left, {stem} {tag}\n\n`[tools/fact-labels.py, after the codes: each line whose label ends in «?», "
        f"with the reason. {len(unres)} of {len(label)}.]`\n\n" + "\n".join(unres) + "\n")
    print(f"  {os.path.basename(up)}: {len(unres)} «?» left")
    bio = next((os.path.join(d, f) for f in (f"S4-VIEW-{tag}.md", f"S4-RETURN-{tag}.md") if os.path.exists(os.path.join(d, f))), None)
    if not bio: return
    txt = open(bio, encoding="utf-8").read()
    # NO LABELLED COPY WITH A SOURCE THAT HAS NO SIGNED SIGLUM (2026-11-09; the editor: a «?» for a reference with no siglum yet
    # must never happen: no siglum is used before it is signed, and no «?»
    # should have reached the biographies): where the biography cites a line labelled «siglo mankas», the
    # labelled copy is not written; in its place a notice in Esperanto naming each such line's source, for a siglum to be
    # proposed in profiles/SIGLA.tsv and signed; the run says so and exits non-zero
    # only the lines the biography itself cites, its part 1, not those its report names in parts 2-4, the lines not used
    # and the difektoj (2026-11-10, De Beaufront's L10137, our own remark in the Schuck roster, named in part 2 as not used
    # and in part 4 as a line with no siglum; the editor): the hold would be circular
    cited = re.split(r"(?m)^## 2\. ", txt, maxsplit=1)[0]
    held = sorted(i for i, (lb, _) in label.items() if lb == MANKAS and re.search(rf"\bL{i}\b", cited))
    if held:
        lp = os.path.join(d, f"S4-LABELLED-{tag}.md")
        srcs = collections.Counter(label[i][1] for i in held)
        open(lp, "w", encoding="utf-8").write(
            f"# Tenita: la etikedita kopio de {stem} ({tag})\n\n`[tools/fact-labels.py: ne skribita, ĉar la biografio citas "
            f"{len(held)} liniojn, kies fonto ankoraŭ ne havas subskribitan siglon; ili estas en LABELS-UNRESOLVED-{tag}.md. "
            f"Unue la sigloj proponitaj en profiles/SIGLA.tsv kaj subskribitaj, poste denove smelt-s4-view.py --replace.]`\n\n"
            + "\n".join(f"- `{f}`: {n} linioj (" + ", ".join(f"L{i}" for i in held if label[i][1] == f) + ")" for f, n in srcs.most_common()) + "\n")
        print(f"  HELD: S4-LABELLED-{tag}.md not written: {len(held)} cited lines whose source has no signed siglum: "
              + "; ".join(f"{f} {n}" for f, n in srcs.most_common()))
        sys.exit(3)
    txt = re.sub(r"\bL(\d+)\b", lambda m: disp.get(int(m.group(1))) or label.get(int(m.group(1)), (m.group(0),))[0], txt)
    # the works cited: the heads of the labels the biography now shows («AmEsp 1910 v7.3», «Joss1998»), each with its item key
    keys = {}
    for i, (lb, f) in label.items():
        loc = locator(prof[i - 1])
        if i in absent: continue
        if loc and lb != MANKAS and (disp.get(i) or lb) in txt: keys.setdefault(lb.rsplit(":", 1)[0], loc[0])
    fkeys, fleft = {}, collections.Counter()   # the file names printed as sources, in part 1 alone: see foreign()
    p1 = re.search(r"(?m)^## 2\. ", txt); cut = p1.start() if p1 else len(txt)
    txt = foreign(txt[:cut], fkeys, fleft) + txt[cut:]
    for c, k in fkeys.items(): keys.setdefault(c, k)
    if fkeys: print(f"  file names printed as sources, now sigla: {len(fkeys)} works and issues")
    if fleft: print("  FILE NAMES LEFT, with no signed siglum: " + ", ".join(f"{k} ({n})" for k, n in fleft.most_common()))
    cited = sorted(keys, key=lambda c: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", c)])   # 1906.2 before 1906.10
    rows = {}
    for r in csv.DictReader((x for x in open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") if not x.startswith("#")), delimiter="\t"):
        for k in {r.get("item", ""), (r.get("key") or "").strip()} - {""}: rows[k] = r
    # the key: one definition a paragraph, the term in bold, flush left, not a list, so that it stays apart from the references'
    # own list (the editor, 2026-10-25 11:4x, via Miles; 2026-11-11: the key to reading the references, and the references,
    # not one bulleted list; the key's entries flush left; the PDF sets it small)
    ref = ["", "## Referencoj", "",
           "Kiel legi la ŝlosilojn (la litero validas por unu fakt-eltirado; la siglo por ĉiam):", "",
           "**Korĵ2005:120<sub>a</sub>**: la verko Korĵ2005 (sube), ĝia presita paĝo 120, kaj la unua linio de la fakt-eltirado sur ĝi (a, b, c … "
           "laŭ ilia ordo, ĉiuj personoj kune).", "",
           "**AmEsp 1910 v7.3:14<sub>a</sub>**: ĉe gazeto la jaro, la volumo (kie ĝi necesas) kaj la numero post la siglo: *Amerika Esperantisto*, 1910, volumo 7, n-ro 3, "
           "presita paĝo 14, la unua linio.", "",
           "**≈15**: paĝo, kies numero ne legeblas; la numero eltirita el la paĝigo de la numero aŭ de la volumo.", "",
           "**[15]**: paĝo de verko, kiu presas neniujn numerojn, nombrita.", "",
           "**[kovrilo]{10}**: la kovrilo, la 10-a paĝo de la skanaĵo.", "",
           "**{14}**: la 14-a paĝo de la skanaĵo, ne presita numero.", "",
           "**¶12**: alineo de tajpita teksto.", "",
           "**l.40**: linio de konservita retpaĝo.", "",
           "**siglo mankas**: la fonto de la linio ankoraŭ ne havas siglon.", "",
           "**Korĵ2005:120** sen litero: la linio ne plu troviĝas en la fakt-eltirado en tiu formo.", "",
           "**‹ligilo›** post verko: la citita numero rete, kie ĝi estas rete.", ""]
    def one(c):
        k = keys[c]; r = rows.get(k, {})
        _, entry, _w = work(k)
        cit = (r.get("citation") or "").strip()
        if not cit:
            cit = render(entry, k, c, r) if entry else (f"*{r['title']}* {r.get('year', '')}" + (f", n-ro {r['label_as_filed']}" if r.get("label_as_filed") else "") + "." if r.get("title") else "")
        cit = eo_places(cit)
        u = sigla.online(k) or sigla.place_online(c)   # the item's online location (2026-10-25, the editor), else the place's own (PLACE-LINKS.tsv)
        return (cit or k) + (f" <{sigla.href(u)}>" if u else "")
    # ONE SIGLUM, ONE ENTRY (2026-11-09 23:5x, the editor: ruled that the references may list the links nested under
    # the journal, but that the journal itself has a single siglum): a siglum cited at places («AmEsp 1910 v7.3», «EoWikip Laurén») is
    # listed once with its entry, its places nested under it, each with its citation and link; a book with no place as before
    groups = {}
    for c in cited:
        sig, _, place = c.partition(" ")
        groups.setdefault(sig, []).append((place, c))
    for i, sigs in absent.items():   # an absence's sigla, each listed once with its entry
        if label[i][0] in txt:
            for s in sigs: groups.setdefault(s.split(" ")[0], [("", None)])   # «Wikip eo»: the siglum's entry
    for sig, ps in groups.items():
        if ps == [("", None)]:
            ref.append(f"- **{sig}**: {SIGNED[sig].get('entry', sig)}"); continue
        if len(ps) == 1 and not ps[0][0]:
            ref.append(f"- **{sig}**: {one(ps[0][1])}"); continue
        ref.append(f"- **{sig}**: {work(keys[ps[0][1]])[1] or sig}")
        for place, c in ps:
            k = keys[c]; own = (rows.get(k, {}).get("citation") or "").strip(); u = sigla.online(k) or sigla.place_online(c)
            ref.append(f"  - **{place or c}**" + (f": {own}" if own else "") + (f" <{sigla.href(u)}>" if u else ""))
    ref = [eo_places(l) for l in ref]   # every entry's place of publication in Esperanto, whatever path made the entry
    # OUR OWN DOCUMENTS BY TITLE (the editor, 2026-11-11: our own documents, several sigla in a row, need
    # their titles given, the sigla alone being opaque): each GZ-‹code› entry its document's title, smelt/GZ-TITOLOJ.tsv
    gz = os.path.join(G, "smelt", "GZ-TITOLOJ.tsv")
    if os.path.exists(gz):
        tt = {r[0]: r[1] for r in (l.split("\t") for l in open(gz, encoding="utf-8").read().split("\n")[1:] if l.strip())}
        ref = [re.sub(r"^(- \*\*(GZ-\w+)\*\*: )la laboraj dokumentoj de La Genizo \(GZ: niaj propraj, ne fonto\)",
                      lambda m: m.group(1) + (re.sub(r"^(.*?)(?:, (\d{4}-\d\d-\d\d))?$", lambda k: f"«{k.group(1)}»" + (f", {k.group(2)}" if k.group(2) else ""), tt[m.group(2)])
                                              + ", laboraĵo de La Genizo (nia propra dokumento, ne fonto)" if m.group(2) in tt else m.group(0)[len(m.group(1)):]), l)
               for l in ref]
    # A LIST'S LABELS GROUPED BY WORK (Fable's proposal 10; the editor, 2026-10-30), after «Referencoj» has
    # found its works: «[LEsp 1901.6:225a, LEsp 1902.2:19b, LInt 1902.1:40a]» → «[LEsp 1901.6:225a, 1902.2:19b; LInt
    # 1902.1:40a]», the siglum once for a run of its labels
    import smelt_inputs as SI
    # THE ORDER AND THE RUNS (the editor, 2026-11-11: citations by year, then within a year
    # by siglum; a semicolon parts the runs of sigla; within a siglum only volume and page, a repeated volume still printed;
    # so «X Y:Z;X Y:W; A B:C» becomes «X Y:Z, Y:W; A B:C», and «X:Y; X: Z; A: B» becomes «X: Y, Z; A; B»): the labels of one bracket, however the writer
    # separated them, sorted by the year of their item (the item table's, else a year in the siglum, else last), then by siglum,
    # then by their place in the work; a label twice once; each run of one siglum its first label whole, the rest without the
    # siglum («OGE 1:182o, 1:183d»; «UnivKong4:≈30m, 31j»), the runs joined by «; »
    def year_of(x):
        """the item table's year of the label's item; else a year in the label's head («Joss1998», «AmEsp 1908.3»); else one in
        the item's key («annuaire-1901»); else last"""
        head = re.sub(r"<[^>]+>", "", x).rsplit(":", 1)[0]
        k = keys.get(head, "")
        entry = (SI.siglum_of(x) or ("", ""))[1] or ""   # last, the siglum's entry («… Annuaire …, 1901»)
        # a volume with no year in the table («Progr 3»): the earliest year of the profile's lines it labels (a periodical's
        # lines dated by its issues), before the item's key and the siglum's entry («Progreso … 1908–» would date every volume 1908)
        for s in ((rows.get(k, {}).get("year") or "").strip(), head, str(head_year.get(head, "")), k, entry):
            m = re.search(r"(1[5-9]\d\d|20[0-2]\d)", s)
            if m: return int(m.group(1))
        return 9999
    # the place in the work, compared as numbers, the marks of a guessed or counted page («≈», «{}», «[]») set aside
    nat = lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", re.sub(r"<[^>]+>|[≈{}\[\]]", "", s))]
    head_year = {}
    for i, (lb, f) in label.items():
        dm = re.search(r"\*\*(?:[^*\d]*)(1[5-9]\d\d|20[0-2]\d)", prof[i - 1]) if 0 < i <= len(prof) else None
        if dm: h = lb.rsplit(":", 1)[0]; head_year[h] = min(head_year.get(h, 9999), int(dm.group(1)))
    def place_key(rest):
        """a label's place, its volume first, then a roman-numbered page (front matter, «3:IV») before the numbered ones (the
        editor, 2026-11-11, to)"""
        r = re.sub(r"<sub>[^<]*</sub>|<[^>]+>", "", rest)   # the line's letter off, so that «IV<sub>n</sub>» reads «IV»
        before, colon, page = r.rpartition(":")
        if not colon: return (nat(r), 1, [])
        rm = re.match(r"([IVXLCivxlc]+)(?![A-Za-z])", page)
        return (nat(before), 0 if rm else 1, nat(page))
    def unit(x, s):
        """what a run shares: the siglum where a space parts it from its place («OGE 1:182» → «OGE»: «1:183» repeats the
        volume); else all before the page («UnivKong4:≈30», «Adr:¶189»: the rest only the page)"""
        return s if x[len(s):].startswith(" ") else x.rsplit(":", 1)[0]
    def group(m):
        items = re.split(r"[;,] ", m.group(1))
        sig = [SI.siglum_of(x) for x in items]
        # only a list of labels, every item one; any other bracket as written
        if not all(sig): return m.group(0)
        seen, rows_ = set(), []
        for x, s in zip(items, sig):
            if x in seen: continue
            u = unit(x, s[0])
            # the line's letter last, so that ¶15a comes before ¶15b (2026-12-17 23:1x, Van Melckebeke's «¶15b, ¶15a, ¶15c»)
            seen.add(x); rows_.append((year_of(x), u, place_key(x[len(u):]), (re.findall(r"<sub>([^<]*)</sub>", x) or [""])[-1], x))
        rows_.sort(key=lambda t: t[:4])
        # A REPEATED ARTICLE ONCE (2026-12-17 23:1x; the editor, of Van Melckebeke's «[Wikip eo raymond-van-melckebeke:¶1c, eo
        # raymond-van-melckebeke:¶15b, …]»: the editor remarked that such repeated labels could be merged into one): within a run, a label whose place names the same
        # article or page as the one before it (a prefix with letters, «eo raymond-van-melckebeke», never a volume or an issue,
        # which the ruling of 2026-11-11 keeps: the editor ruled that a volume number is to be printed each time, even when it repeats) gives only what follows its colon
        out, last, lastpre = [], None, None
        for _, s, _, _, x in rows_:
            rest = x[len(s):]
            pre = rest.rsplit(":", 1)[0].strip() if ":" in rest else None
            if s == last:
                if pre and pre == lastpre and re.search(r"[A-Za-zĉĝĥĵŝŭ]{3}", pre):
                    out[-1] += ", " + rest.rsplit(":", 1)[1]; continue
                out[-1] += ", " + (rest[1:] if rest[:1] in (" ", ":") else rest); lastpre = pre; continue
            out.append(x); last = s; lastpre = pre
        return "[" + "; ".join(out) + "]"
    # a label may hold brackets of its own («LEsp 1912.1:[interna kovrilo]ah», «[15]»): the list's brackets matched around them,
    # else the whole list stayed ungrouped (the editor, 2026-11-11, of Beauchemin's 31-label list: citations side by side
    # usually drop the repeated siglum, and here they had not)
    txt = re.sub(r"\[((?:[^\[\]\n]|\[[^\[\]\n]*\])+)\]", group, txt)
    lp = os.path.join(d, f"S4-LABELLED-{tag}.md")
    # the references follow the biography (part (1)), before the report's parts (2)–(4) (the editor, 2026-10-20
    # they stood at the very end, after the report)
    m = re.search(r"^## 2\.", txt, re.M)
    body = (txt[:m.start()].rstrip() + "\n" + "\n".join(ref) + "\n\n" + txt[m.start():].rstrip()) if m else (txt.rstrip() + "\n" + "\n".join(ref))
    # THE WIKIPEDIA REFERENCES HEADWORD FIRST (the editor, 2026-12-21; the smelt runbook, «The Wikipedia references, headword
    # first»): the article's true title (profiles/WIKIP-TITLES.tsv: run tools/wikip-titles.py TAG --verify first for new keys),
    # «~» the person's own article, the ¶ text over the l. wikitext (tools/wikip-heads.py); a key not yet in the table is left as
    # it stands, and tools/prosopography-pdf.py refuses it
    _sw = importlib.util.spec_from_file_location("wikip_heads", os.path.join(ROOT, "tools", "wikip-heads.py"))
    WH = importlib.util.module_from_spec(_sw); _sw.loader.exec_module(WH)
    _own, _lab = WH.own_names(os.path.basename(d), tag)
    body, _n, _left = WH.rewrite(body, _own, WH.card_items(os.path.basename(d)))
    body = unname(body)
    if _left: print(f"  Wikipedia: {len(_left)} parts left under their keys (not in profiles/WIKIP-TITLES.tsv), e.g. {_left[0][:60]}")
    open(lp, "w", encoding="utf-8").write(
        # in Esperanto, as the copy is (the editor, 2026-11-09: the tool notes at the head of each copy, approved)
        f"`[tools/fact-labels.py: {os.path.basename(bio)}, ĉiu L-numero skribita kiel ĝia fakta etikedo (LABELS-{tag}.tsv); la "
        f"listo laŭ etikedo: PROFILE-LABELLED-{tag}.md.]`\n\n" + body + "\n")
    print(f"  {os.path.basename(lp)}: {len(cited)} works cited")

def render(entry, key, code, row):
    """A work code's entry in WORK-CODES.tsv written as a citation of this item: the notes on how the code is made («the date
    of the issue as the code», «the year and the issue as the code» …) replaced by the item's own date, year or number
    (2026-10-20: «*Amerika Esperantisto* 1907. West Newton), the year and the issue as the code.» in Beauchemin's references)."""
    date = re.search(r"(1[89]\d\d|20\d\d)-(\d\d)-(\d\d)", key)
    year = re.search(r"(1[89]\d\d|20\d\d)", key)
    num = (row.get("label_as_filed") or "").strip() or (re.search(r"(\d+)\D*$", code).group(1) if re.search(r"\d", code) else "")
    e = re.sub(r"\b1[89]xx, ", "", entry)
    e = re.sub(r",? ?the piece as the code", f", {num}", e)
    e = re.sub(r",? ?the year and the issue as the code", f", {year.group(1) if year else ''}, n-ro {num}", e)
    e = re.sub(r",? ?the date of the issue as the code", f", {date.group(0) if date else ''}", e)
    e = re.sub(r",? ?the year as the code", f", {year.group(1) if year else ''}", e)
    e = re.sub(r",? ?the (?:number|issue) as the code", f", n-ro {num}", e)
    e = re.sub(r",? ?the volume as the code", f", vol. {num}", e)
    e = re.sub(r" ?\(its number in the code\)", f" n-ro {num}", e)
    # the sigla's entries (2026-10-24): how the label writes the place, which the label itself now shows
    e = re.sub(r",? ?(?:the year and the (?:issue|number)|the issue's date(?: as the place)?|the (?:number|volume|year) as the place|"
               r"the year|the date of the issue)(?=[;.,]|$)", "", e)
    e = re.sub(r",? ?the (?:article|page|file page|memorial|game)[^;.,]* in the label", "", e)
    return re.sub(r",\s*,", ",", e).strip()

if __name__ == "__main__":
    main()
