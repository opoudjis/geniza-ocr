#!/usr/bin/env python3
r"""ocr-rebuild-combined — rebuild each corpus's combined text from the ADJUDICATED per-page winner.

    tools/ocr-rebuild-combined.py <root> --verdicts OCR-PSM-VERDICTS.json

Takes the per-page verdicts from `ocr-psm-adjudicate.py` and assembles each corpus's `<stem>.txt`
from whichever reading won that page — a mosaic, not a wholesale swap. Writes a `CANONICAL.md`
beside it recording which recipe won where and why.

WHY REPLACING THE COMBINED FILE IS SAFE HERE, AND WHERE IT WOULD NOT BE.
The rule this project nearly broke itself on is that **a converted text which has been CITED is an
artefact of record and is never replaced in place**. That rule is about `sources/ocr/`, where
22,257 fact-line locators point. It does not bind `sources/ocr-rendersearch/`, which no finding
cites, which has been handed to nobody, and whose combined file is a DERIVED artefact: every
page survives on disk as `page-NNNN.txt` and `page-NNNN.psm4.txt`, so any previous combination is
reconstructible exactly. **Nothing here is lost; only the assembly changes.**

If this tool is ever pointed at a root that findings cite, that reasoning no longer holds and
the output belongs beside the original under a new name.

THE MOSAIC IS THE POINT. `--psm 4` won 3,852 pages and lost 4,073 — so neither recipe is right
for a corpus, and «convert the whole title at psm 4» would have been wrong about half the time.
The unit of the decision is the page, and this file is where that decision is written down.
"""
import os, re, sys, json, glob, argparse, collections, importlib.util
_s = importlib.util.spec_from_file_location("sm", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr-second-model.py"))
SM = importlib.util.module_from_spec(_s); _s.loader.exec_module(SM)   # best_merge(): one rule, two tools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocr_russian_reading as RR   # the old-letter rule: `orus` or `rus` per page
import onb_footer as OF            # the ÖNB viewer's footer out of both texts (2026-11-03)
import apostrophe_supersign as AS  # an apostrophe for a supersign, in named titles, in both texts (2026-11-06)


def write_whole(path, text):
    """Each file whole: to a temporary name beside it, then renamed over it, so no reader (a dowse, the gate) ever opens
    a half-written file (2026-10-26 00:4x, after the chain of 2026-10-25 23:38 ran under Ezri's redowse search; Ezri:
    «writing to a temporary name and then renaming covers every other reader of the texts»)."""
    tmp = f"{path}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root")
    ap.add_argument("--verdicts", required=True)
    ap.add_argument("--dry-run", action="store_true")
    # write ONLY `ocr-preferred/<corpus>.txt` and `PREFERRED.tsv`, leaving the search text and CANONICAL.md untouched
    ap.add_argument("--preferred-only", action="store_true")
    # THE MEASURE OF THE WOULD-BE TEXT (2026-12-17, CU24; the cupel runbook's rule 20a «Not built yet»: before a chain or a
    # corpus-wide re-read changes a dowsed item's preferred text, its pages are measured and the redowse priced, and the
    # editor rules first). --measure TSV writes nothing else (it implies --dry-run): for each item the pages whose preferred
    # text (`ocr-preferred/<item>.txt`) or search text (`<root>/<item>.txt`) would change, against what is on disk, the
    # text compared with its runs of white space folded. --items FILE: only these items (one a line).
    ap.add_argument("--measure", metavar="TSV", help="write the would-be changes, page by page, and nothing else (CU24)")
    ap.add_argument("--items", metavar="FILE", help="only the items listed (one a line)")
    a = ap.parse_args()
    if a.measure:
        if os.path.exists(a.measure): sys.exit(f"exists: {a.measure}")
        a.dry_run = True
    only = {l.strip() for l in open(a.items, encoding="utf-8") if l.strip()} if a.items else None
    MEAS = []   # (item, pages, preferred pages changed, search pages changed, preferred file new)

    def page_blocks(path):
        """page number → its text, folded, from a combined file of «=== page N ===» blocks"""
        if not os.path.exists(path): return None
        out, cur = {}, None
        for l in open(path, encoding="utf-8", errors="ignore").read().split("\n=== page ")[1:]:
            m = re.match(r"(\d+) ===\n?", l)
            if m: out[int(m.group(1))] = re.sub(r"\s+", " ", l[m.end():]).strip()
        return out

    v = json.load(open(a.verdicts, encoding="utf-8"))
    # page -> winner, keyed by (corpus, page number)
    win = {}
    for x in v:
        corpus, base = x["page"].split("/", 1)
        m = re.search(r"page-(\d+)", base)
        if m:
            win[(corpus, int(m.group(1)))] = x

    # THE TEXT LAYER'S KIND, PER PAGE (approved by the editor 2026-09-30, items 1 and 2; an internal record, 2026-09-30, not published).
    # A page whose largest image covers < 50% of it carries BORN-DIGITAL text: its layer is the printed text (better or
    # as good as our OCR on 96% of sampled pages), so it joins the SEARCH text. On a SCAN (image ≥ 50%) the layer is a
    # library's OCR (ours better on 54%, theirs on 21%): it is NOT added to the search text, triangulation included.
    # Where adjudication CHOSE a scan's layer as the page's reading (26 Sep rule, «just another image»), that choice stands.
    # the NEWEST table (2026-11-03: `tools/ocr-tl-kind.py` extends it to the items added since 2026-09-30, into a new
    # `ocr-text-layer-<date>/` folder; `ocr-dowse.py born_digital()` reads the newest so too)
    tlks = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(a.root)), "ocr-text-layer-*", "tl-kind.tsv")))
    tlk = tlks[-1] if tlks else ""
    born = set()
    if os.path.exists(tlk):
        for l in open(tlk, encoding="utf-8"):
            x = l.rstrip("\n").split("\t")
            if len(x) >= 4 and float(x[3]) < 0.5:
                born.add((x[0], int(x[1])))
    # A SCAN'S LAYER PREFERRED AS A BORN-DIGITAL PAGE'S IS (the editor, 2026-11-07 10:3x,, an exception to the above,
    # this item only; failure map R112): Dulichenko 1990 prints Latin and Cyrillic on one line; its ABBYY layer reads both, and our
    # one-model readings turn one into garbage of the other. The 90% guard below still applies, and our readings stay in the search.
    LAYER_PREFERRED = {"dulichenko-1990-mezhdunarodnye-vspomogatelnye-yazyki"}
    # A RUSSIAN BOOK KEEPS ITS RUSSIAN READING AS THE PREFERRED TEXT (the editor, 2026-12-04 11:1x,, an exception to
    # the editor had ruled that Latin-script readings take precedence, since these are Esperanto publications below, these two items only): cupel 26b's two Russian books,
    # declared Russian first at C5 (2026-12-03 13:2x); their Latin reading is the Esperanto model's misread of the Cyrillic.
    # The stems on disk are their UTF-8 names read as Latin-1, so they are written here in Cyrillic and encoded so.
    RUSSIAN_PREFERRED = {s.encode("utf-8").decode("latin-1")
                         for s in ("Международная_миссия_волапюка_1891", "Бик_Отзывы_реферат")}
    # A LISTED PAGE KEEPS THE PLAIN READING (the same word; tools/ocr-entry-pages.py): a numbered list whose column readings
    # part the numbers from their entries; those readings join the search text only
    plain_list = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(a.root))), "ocr", "method", "PLAIN-OVER-COLUMNS.tsv")
    PLAIN = set()
    if os.path.exists(plain_list):
        for l in open(plain_list, encoding="utf-8"):
            x = l.split("\t")
            if len(x) > 1 and x[1].isdigit():
                PLAIN.add((x[0], int(x[1])))

    # real words (3+ letters, in any lexicon) — the guard on the born-digital preferred reading (below)
    LEXW = set()
    for f_ in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lexicons", "*.txt")):
        LEXW |= {x.strip().lower() for x in open(f_, encoding="utf-8", errors="ignore") if x.strip()}
    RW = re.compile(r"[^\W\d_]{3,}", re.UNICODE)

    def realwords(t):
        return sum(1 for x in RW.findall(t) if x.lower() in LEXW)

    # A COLUMN RE-READ DISPLACES A SECOND-MODEL MERGE ONLY WHERE IT READS THE ITEM'S LANGUAGES NO WORSE (2026-12-01, cupel26a,
    # failure map R159; the editor 09:0x). The column passes read
    # with `deu` (rounds 1-2, blocks) or the batch's LANGS (gutter) and were kept against the conversion's reading, never
    # against the merge: *O jazyce mezinárodním*'s Czech merge (0.90 on Czech ∪ Esperanto) lost to a `deu` column reading
    # (0.44) on 31 pages; about 2,520 merged pages corpus-wide so. Now a `.cols`, `.blocks` or `.gutter` re-read replaces a
    # merge only where its share of 3+-letter words in Esperanto ∪ the item's declared languages ∪ the merge's language is no
    # lower than the merge's; otherwise the merge stands and the re-read is APPENDED to the SEARCH text («+cols-held» …).
    # Either reading under 30 such words: the re-read stands, as before.
    import ocr_text_languages as TL
    LEXDIR_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lexicons")
    CODE2NAME = {"fra": "french", "deu": "german", "ces": "czech", "pol": "polish", "cat": "catalan", "nld": "dutch",
                 "spa": "spanish", "swe": "swedish", "ita": "italian", "dan": "danish", "est": "estonian", "eng": "english",
                 "slk": "slovak", "por": "portuguese", "hun": "hungarian", "fil": "tagalog"}
    _LX = {}

    def lexset(name):
        if name not in _LX:
            p = os.path.join(LEXDIR_, name + ".txt")
            _LX[name] = ({x.strip().lower() for x in open(p, encoding="utf-8", errors="ignore") if x.strip()}
                         if os.path.exists(p) else set())
        return _LX[name]

    def lang_share(path, names):
        ws = [x.lower() for x in RW.findall(open(path, encoding="utf-8", errors="ignore").read())]
        if len(ws) < 30:
            return None
        return sum(1 for x in ws if any(x in lexset(nm) for nm in names)) / len(ws)

    ARBLANG = re.compile(r"\.([a-z]{3}(?:\+[a-z]{3})*)\.arb(?:\.[^.]+)?\.txt$")

    corpora = sorted({c for c, _ in win} if only is None else {c for c, _ in win} & only)
    changed = tally = 0
    for corpus in corpora:
        d = os.path.join(a.root, corpus)
        pages = {}
        for f in sorted(glob.glob(os.path.join(d, "page-*.txt"))):
            # BASE pages only: the glob also matches the .psm4 / .hr readings of each page
            m = re.fullmatch(r"page-(\d+)\.txt", os.path.basename(f))
            if m:
                pages[int(m.group(1))] = f
        if not pages:
            continue
        if corpus in LAYER_PREFERRED:
            born |= {(corpus, n) for n in pages}
        rows, body, body_pref, prefrows = [], [], [], []
        rj = os.path.join(d, "RUSSIAN.json")
        russian = ({p["page"] for p in json.load(open(rj, encoding="utf-8"))["pages"]
                    if p["verdict"] == "accept"
                    and os.path.exists(os.path.join(d, f"page-{p['page']:04d}.rus.txt"))}
                   if os.path.exists(rj) else set())
        # RUSSIAN_PREFERRED's mixed pages (the editor 2026-12-04 11:2x,: the 1891 grammar's pages, Volapük in Latin beside
        # Russian): the PREFERRED text takes the Russian reading there too; the SEARCH text is unchanged («never swapped»)
        mixed_rus = ({p["page"] for p in json.load(open(rj, encoding="utf-8"))["pages"]
                      if str(p["verdict"]).startswith("mixed")
                      and os.path.exists(os.path.join(d, f"page-{p['page']:04d}.rus.txt"))}
                     if corpus in RUSSIAN_PREFERRED and os.path.exists(rj) else set())
        for n in sorted(pages):
            plain = (corpus, n) in PLAIN
            w = None if plain else win.get((corpus, n))
            src = pages[n]
            recipe = "psm6"
            # winner ∈ psm6 · psm4 · hr6 · hr4 (hr = re-read at the text MASK's resolution)
            suf = {"psm4": ".psm4.txt", "hr6": ".hr.txt", "hr4": ".hr.psm4.txt", "tl": ".tl.txt"}
            emended_tl = False
            if w and w["winner"] in suf:
                alt = src[:-len(".txt")] + suf[w["winner"]]
                # an EMENDED born-digital layer (tools/ocr-tl-emend.py, editor 2026-09-30) stands in for the raw one
                if w["winner"] == "tl" and os.path.exists(src[:-len(".txt")] + ".tl-emended.txt"):
                    alt, emended_tl = src[:-len(".txt")] + ".tl-emended.txt", True
                if os.path.exists(alt):
                    src, recipe = alt, w["winner"]
                    tally += 1
            # A SECOND-MODEL MERGE (tools/ocr-second-model.py) for THIS page's chosen reading
            #   replaces it — never a merge made with a reading that is no longer chosen.
            arb, chain = SM.best_merge(pages[n][:-len(".txt")], recipe)
            merge_src, merge_names, held = None, None, []    # R159: the merge a column re-read must read no worse than
            if arb:
                src, recipe = arb, recipe + "+" + "+".join(chain)
                merge_src = arb
            elif emended_tl:
                recipe += "+emended"

            # A PAGE A COMMITTED LINE QUOTES KEEPS THE RE-READ ITS READERS READ (2026-12-01, failure map R162; the editor 13:4x,
            # the editor approved going ahead with the repair): R159 put the merge back over the column re-read on pages whose dowse lines quote the re-read
            # (4,570 lines on 1,379 pages); `page-NNNN.cited-reread`, written by tools/ocr-cited-reread.py, restores the rule
            # before R159 on that page alone (the re-read displaces the merge), and the merge goes to the SEARCH text («+merge-kept»)
            cited_reread = os.path.exists(pages[n][:-len(".txt")] + ".cited-reread")

            def displaces(reread):
                """R159: may this column re-read replace the merge? (always, where no merge was chosen, or the page is cited)"""
                nonlocal merge_names
                if not merge_src or cited_reread:
                    return True
                if merge_names is None:
                    m_ = ARBLANG.search(os.path.basename(merge_src))
                    merge_names = {"esperanto"} | set(TL.languages(corpus) or ()) | (
                        {CODE2NAME[c] for c in m_.group(1).split("+") if c in CODE2NAME} if m_ else set())
                a_, b_ = lang_share(merge_src, merge_names), lang_share(reread, merge_names)
                return a_ is None or b_ is None or b_ >= a_
            # A RUSSIAN page (`tools/ocr-russian-pages.py`: Cyrillic that the Esperanto model misread
            # as Latin letters, re-read with the Russian model and ACCEPTED page by page in
            # `RUSSIAN.json`) takes the Russian reading whole. Blind look 2026-09-26: of 30 accepted
            # pages, 27 better, 3 the same, 0 worse (an internal record, 2026-09-26, not published).
            latin_src, latin_recipe = src, recipe      # kept for the PREFERRED text: Latin given primacy (below)
            if n in russian:
                # which Russian reading: `orus` (pre-reform model) or `rus`, by the OLD-LETTER RULE
                # (the editor's old-letter rule of 2026-09-28; tools/ocr_russian_reading.py)
                src = RR.russian_reading_path(pages[n])
                recipe = "orus" if src.endswith(".orus.txt") else "rus"
            # A RE-OCR (`page-NNNN.reocr.txt`, tools/ocr-reocr-best.py, re-OCR approved by the editor 2026-09-27):
            # written ONLY where it scored better than the page as it stood; it outranks the OCR readings
            # and merges, but never an accepted Russian page, a ruled re-read or the editor's hand.
            reocr = pages[n][:-len(".txt")] + ".reocr.txt"
            if os.path.exists(reocr) and n not in russian:
                src, recipe = reocr, "reocr"
            # A COLUMN RE-READ (`page-NNNN.cols.txt`, tools/ocr-reocr-best.py columns, 2026-10-18, on the editor's decision to
            # measure psm 3 first): psm 3, written only where it reads the columns apart and is no worse; outranks the re-OCR it replaces.
            cols = pages[n][:-len(".txt")] + ".cols.txt"
            if os.path.exists(cols) and n not in russian and not plain:
                if src == merge_src and not displaces(cols):
                    held.append(("cols", cols))
                else:
                    src, recipe = cols, "cols"
            # THE LAYOUT CUT BY TESSERACT'S BLOCKS (`page-NNNN.blocks.txt`, tools/ocr-reocr-best.py blocks, 2026-10-18): where
            # psm 3 was refused, its blocks read one by one; written only where no worse, so it stands where `.cols` does not
            blocks = pages[n][:-len(".txt")] + ".blocks.txt"
            if os.path.exists(blocks) and n not in russian and not plain:
                if src == merge_src and not displaces(blocks):
                    held.append(("blocks", blocks))
                else:
                    src, recipe = blocks, "blocks"
            # THE GUTTER CUT (`page-NNNN.gutter.txt`, tools/ocr-gutter-cut.py, C7c.2b, 2026-10-27, built on
            # the editor's decision): a page in columns cut at its gutters band by band, each column read top to bottom; written only
            # where no worse; outranks the column and block re-reads it was made to replace (the Revuo's blocks read alternately)
            gutter = pages[n][:-len(".txt")] + ".gutter.txt"
            gutter_prev = None
            if os.path.exists(gutter) and n not in russian and not plain:
                if src == merge_src and not displaces(gutter):
                    held.append(("gutter", gutter))
                else:
                    gutter_prev = src                        # the reading it replaces: appended to the SEARCH text (below)
                    src, recipe = gutter, "gutter"
            # A FRAKTUR RE-READ (`page-NNNN.frk.txt`, tools/ocr-reocr-best.py fraktur, 2026-10-18, the editor «if they are open,
            # then surely they need to be rsolved»): a German page in Fraktur read with frk+deu; outranks the column re-read.
            frk = pages[n][:-len(".txt")] + ".frk.txt"
            if os.path.exists(frk) and n not in russian:
                src, recipe = frk, "frk"
            # (the Fraktur model writes the long s as «ſ»: the SEARCH text folds it to «s», so «Wirſching» is found as
            # «Wirsching» — G5c, 1904 file 62 PDF 31; the `.frk.txt` keeps the letter as printed; folded below, after reading)
            # A VISION TRANSCRIPTION (`page-NNNN.vision.txt`, 2026-09-27, the editor's choice of options 1 and 3): a LOST page no OCR
            # variant recovered, transcribed from the image by an AI vision checker. Recipe «vision» — never
            # confused with the editor's hand. Outranks the OCR readings and accepted Russian; below ruled/hand.
            vision = pages[n][:-len(".txt")] + ".vision.txt"
            if os.path.exists(vision):
                src, recipe = vision, "vision"
            # A RULED re-read (`page-NNNN.ruled.txt`, tools/ocr-ruled-reread.py: the page read again as
            # the editor's G1 ruling directed — rotated, cropped, or at another layout mode) outranks
            # every OCR reading and merge; only the editor's own hand-keyed text outranks it.
            ruled = pages[n][:-len(".txt")] + ".ruled.txt"
            if os.path.exists(ruled):
                src, recipe = ruled, "ruled"
            # A HAND-KEYED reading (`page-NNNN.hand.txt`, the editor's transcription — G1 review,
            #   2026-09-26) outranks every OCR reading and every merge.
            hand = pages[n][:-len(".txt")] + ".hand.txt"
            if os.path.exists(hand):
                src, recipe = hand, "hand"
            text = open(src, encoding="utf-8", errors="ignore").read()
            if recipe == "frk":
                text = text.replace("ſ", "s")
            # THE PREFERRED READING (the editor ruled on 2026-09-30 that when OCRs are handed over for inclusion in PDFs there
            # must still be a preferred reading to inject into the PDF, and which reading is preferred must be recoverable
            # from the files). The SEARCH text may hold two readings of the same print; the PREFERRED text holds one:
            # the chosen reading, plus the SUPPLEMENTS (hand-add, vision-add: lines the reading lost, not a second
            # reading). A boosted second reading replaces it as preferred only where it was CLEARLY better, marked on
            # disk by `page-NNNN.boost-preferred` (≥ 20 known long words and ≥ twice the base's); otherwise it serves
            # search only. Written per corpus: `ocr-preferred/<corpus>.txt` (a tree beside the search tree) and `<corpus>/PREFERRED.tsv`.
            pref_base, pref_recipe, supp = text, recipe, []
            pref_src = src
            # OTHER SCRIPTS (the editor ruled on 2026-09-30 that Latin has primacy, these being Esperanto publications, while the
            # ideal is still a single file with both scripts): where an accepted Russian reading took the page in the SEARCH text, the
            # PREFERRED text keeps the Latin reading, and PREFERRED.tsv names the Russian file as the second script.
            # A single text with both scripts in place is the ideal, not yet built.
            second_script = ""
            if recipe in ("rus", "orus") and corpus in RUSSIAN_PREFERRED:
                pref_recipe = recipe + " (Russian primary)"   # RUSSIAN_PREFERRED (above): the Russian reading stays
            elif n in mixed_rus and recipe not in ("vision", "ruled", "hand"):
                rsrc = RR.russian_reading_path(pages[n])
                pref_base = open(rsrc, encoding="utf-8", errors="ignore").read()
                pref_recipe = ("orus" if rsrc.endswith(".orus.txt") else "rus") + " (Russian primary, mixed page)"
                pref_src, second_script = rsrc, os.path.basename(src)
            elif recipe in ("rus", "orus"):
                pref_base = open(latin_src, encoding="utf-8", errors="ignore").read()
                pref_recipe, pref_src, second_script = latin_recipe + " (Latin primary)", latin_src, os.path.basename(src)
            # A HAND-KEYED ADDITION (`page-NNNN.hand-add.txt`): the editor typed only the part of
            # the page the OCR lost (a framed paragraph, speech balloons). It is APPENDED to the
            # chosen reading, so what the OCR did read is kept.
            add = pages[n][:-len(".txt")] + ".hand-add.txt"
            if os.path.exists(add):
                text = text.rstrip("\n") + "\n" + open(add, encoding="utf-8", errors="ignore").read()
                recipe += "+hand-add"
                supp.append(("hand-add", add))
            # A VISION ADDITION (`page-NNNN.vision-add.txt`, 2026-09-27, the editor approved proceeding with mastheads):
            # the lines an image sort judged MINOR-missing (masthead, title, caption, stamp), transcribed
            # from the image by an AI vision checker and APPENDED like a hand-add. Never over the editor's
            # hand: skipped where the page is hand-keyed or already has a hand-add.
            vadd = pages[n][:-len(".txt")] + ".vision-add.txt"
            if os.path.exists(vadd) and recipe.split("+")[0] != "hand" and "+hand-add" not in recipe:
                text = text.rstrip("\n") + "\n" + open(vadd, encoding="utf-8", errors="ignore").read()
                recipe += "+vision-add"
                supp.append(("vision-add", vadd))
            # THE C4 READING BESIDE A RE-READ THAT LOST WORDS (2026-10-18, cupel15 G5c; the editor ruled at 11:5x that both readings
            # be kept on those pages): where the chosen reading is a re-read (`.cols`, `.reocr`) holding under 80% of the 2+-letter words of the
            # conversion's own reading (`page-NNNN.txt`), that reading is APPENDED to the SEARCH text, as a boosted reading is
            # (below): the re-read (column-aware) first, then the words it lost (1889 file 59 PDF 1: 617 against 1,302 words, two
            # names lost; Le Volapük 1889.07 PDF 9: 512 against 658). The PREFERRED text keeps the re-read alone.
            if recipe.split("+")[0] in ("cols", "reocr", "frk", "blocks", "gutter"):
                base_t = open(pages[n], encoding="utf-8", errors="ignore").read()
                nb, nr = len(re.findall(r"[^\W\d_]{2,}", base_t)), len(re.findall(r"[^\W\d_]{2,}", text))
                if nb >= 40 and nr < 0.8 * nb:
                    text = text.rstrip("\n") + "\n" + base_t
                    recipe += "+c4-add"
            # SECOND READINGS (2026-10-18, on the editor's ruling to keep both readings; tools/ocr-reocr-best.py adds): a refused Fraktur re-read
            # (`.frk-add.txt`, «ſ» folded) and a refused psm 3 re-read (`.cols-add.txt`) are APPENDED to the SEARCH text only.
            # THE READING THE GUTTER CUT REPLACED (2026-10-27): appended to the SEARCH text, as the editor's has
            # it for the column re-reads: the blind comparison on 20 Jarlibro pages found the cut better on order 20 of 20 but
            # on coverage 12, the held reading 5 (names and headings split at the cut); the PREFERRED text keeps the cut alone
            if recipe.split("+")[0] == "gutter" and gutter_prev and os.path.exists(gutter_prev):
                text = text.rstrip("\n") + "\n" + open(gutter_prev, encoding="utf-8", errors="ignore").read()
                recipe += "+gutter-prev"
            # R162: on a cited page whose re-read displaced the merge, the merge kept in the SEARCH text (the gutter's own
            # «gutter-prev» already carries it where the gutter replaced the merge itself)
            if (cited_reread and merge_src and src != merge_src and os.path.exists(merge_src)
                    and not (recipe.split("+")[0] == "gutter" and gutter_prev == merge_src)):
                text = text.rstrip("\n") + "\n" + open(merge_src, encoding="utf-8", errors="ignore").read()
                recipe += "+merge-kept"
            # «local» (2026-11-16, tools/ocr-reocr-best.py local): a page read again under a local threshold, small print on
            # tinted paper that Tesseract's own binarisation loses (the Revuo 1904's wrappers), appended like the others
            # R159: the column re-reads a merge held off (they read the item's languages worse), APPENDED to the SEARCH text
            # only, where the page's reading is still that merge (not where a later rank, Fraktur, vision, ruled or hand, took it)
            if src == merge_src:
                for kind, hp in held:
                    text = text.rstrip("\n") + "\n" + open(hp, encoding="utf-8", errors="ignore").read()
                    recipe += f"+{kind}-held"
            for kind in ("frk", "cols", "local"):
                ap_ = pages[n][:-len(".txt")] + f".{kind}-add.txt"
                # not the frk-add where the page's own reading is now Fraktur (2026-11-16: a page refused once and kept on
                # the second pass, the long s folded, would else carry the same Fraktur reading twice)
                if os.path.exists(ap_) and recipe.split("+")[0] not in ("hand", "ruled") and not (kind == "frk" and recipe.split("+")[0] == "frk"):
                    t_ = open(ap_, encoding="utf-8", errors="ignore").read()
                    text = text.rstrip("\n") + "\n" + (t_.replace("ſ", "s") if kind == "frk" else t_)
                    recipe += f"+{kind}-add"
            # A BOOSTED SECOND READING (`page-NNNN.boost-add.txt`, 2026-09-30, approved by the editor; tools/ocr-lost-reread.py,
            # docs/FAILURE-MAP.md row 4): the page read again from a contrast-boosted, sharpened image, filed
            # only where it held clearly more real words than the text a search reads. APPENDED, not substituted:
            # the chosen reading (often column-aware) keeps what it has, and a search finds a name in either.
            # Never over the editor's hand, a ruled re-read or a vision transcription (those are complete readings).
            badd = pages[n][:-len(".txt")] + ".boost-add.txt"
            if os.path.exists(badd) and recipe.split("+")[0] not in ("hand", "ruled", "vision"):
                text = text.rstrip("\n") + "\n" + open(badd, encoding="utf-8", errors="ignore").read()
                recipe += "+boost-add"
                if os.path.exists(pages[n][:-len(".txt")] + ".boost-preferred"):
                    pref_base, pref_recipe = open(badd, encoding="utf-8", errors="ignore").read(), "boost"
            # TRIANGULATION, on the PARTLY-READ pages only (those with a boosted addition; approved by the editor 2026-09-30,
            # with the instruction to get this right in isolation): the SEARCH text also carries EVERY OTHER stored reading of the page
            # — psm6/psm4, the high-resolution re-reads, the PDF's own text layer, the layout reading, the merges, the
            # boosted reading where a vision transcription took the page — because a blind check found text missing
            # from the search text that sat only in `tl` or `layout` (docs/FAILURE-MAP.md row 4). Search only:
            # the PREFERRED reading is unchanged.
            if os.path.exists(badd):
                stem = pages[n][:-len(".txt")]
                used = {os.path.abspath(src), os.path.abspath(badd) if "+boost-add" in recipe else ""} | \
                       {os.path.abspath(f) for _, f in supp}
                skip = (".eo-gate.txt", ".eo-clean.txt", ".ru-clean.txt", ".rus.txt", ".orus.txt", ".vision.txt",
                        ".hand.txt", ".hand-add.txt", ".ruled.txt", ".vision-add.txt")
                others = [f for f in sorted(glob.glob(stem + ".*.txt")) + [pages[n]]
                          if os.path.abspath(f) not in used and not f.endswith(skip)
                          and not (f.endswith(".tl.txt") and ((corpus, n) not in born   # no scan OCR layer (above);
                                   or os.path.exists(f[:-len(".tl.txt")] + ".tl-emended.txt")))   # the emended one stands in
                          and not (f.endswith(".tl-emended.txt") and (corpus, n) not in born)]
                seen = set()
                for f in others:
                    t_ = open(f, encoding="utf-8", errors="ignore").read()
                    if t_.strip() and t_ not in seen:
                        seen.add(t_); text = text.rstrip("\n") + "\n" + t_
                if seen:
                    recipe += f"+{len(seen)}-other-readings"
            # A BORN-DIGITAL page's own text layer joins its SEARCH text (see `born`, above); never twice, never
            # when it is already the chosen reading. The EMENDED layer (`page-NNNN.tl-emended.txt`) stands in for the raw one.
            tlf = pages[n][:-len(".txt")] + ".tl-emended.txt"
            if not os.path.exists(tlf):
                tlf = pages[n][:-len(".txt")] + ".tl.txt"
            if (corpus, n) in born and os.path.exists(tlf) and os.path.abspath(tlf) != os.path.abspath(src):
                t_ = open(tlf, encoding="utf-8", errors="ignore").read()
                if t_.strip() and t_ not in text:
                    text = text.rstrip("\n") + "\n" + t_
                    recipe += "+tl-born"
            # ANY OTHER PAGE'S LAYER WHERE IT IS THE ONLY TEXT (the editor 2026-10-25 12:3x: the C1 rule on the born-digital text layer
            # stands, except where there is no other text layer; built 2026-11-03, the build queue's item 10): a
            # page not born-digital (a scan, or a page tl-kind.tsv does not list) joins its layer to the SEARCH text where no
            # reading of ours holds 5 real words and the layer holds 10. Measured when built: 14 such pages in 10 items (Bohema
            # Esperantisto 1904 pp. 1, 2, 27, 28 among them, our readings noise and the layer its Czech text), every one of
            # them already reading the layer as adjudication's choice; so no page changed, and this is the backstop for a
            # page where adjudication does not choose it.
            elif os.path.exists(tlf) and os.path.abspath(tlf) != os.path.abspath(src) and realwords(text) < 5:
                ours = [f for f in glob.glob(pages[n][:-len(".txt")] + ".*.txt") + [pages[n]]
                        if not f.endswith((".tl.txt", ".tl-emended.txt"))]
                if all(realwords(open(f, encoding="utf-8", errors="ignore").read()) < 5 for f in ours):
                    t_ = open(tlf, encoding="utf-8", errors="ignore").read()
                    if realwords(t_) >= 10 and t_ not in text:
                        text = text.rstrip("\n") + "\n" + t_
                        recipe += "+tl-only"
            # THE COLUMN-BY-COLUMN LAYOUT READING (`page-NNNN.layout.txt`, tools/ocr-layout-mixed.py, 27–28 Sep) and the
            # SMALL-CAPS RE-READ (`page-NNNN.sc3x.txt`, 3× Tesseract, 2026-09-30) join the SEARCH text of EVERY page that has
            # one — search only; the PREFERRED reading is unchanged. FIXED 2026-09-30 23:0x: the layout reading had joined
            # search only on the partly-read pages (triangulation, above), so on the 2,913 pages that have one, 16,232 real
            # Esperanto words it holds were in no searched text (editor).
            # (2026-10-24: and the NAME SNIPPETS read by vision, `page-NNNN.names.txt`, tools/ocr-name-crops.py: search only too)
            # (2026-11-07: and a spread's layer cut to the page, `.tl-add.txt`, tools/ocr-layer-split.py; and a PLAIN page's column readings)
            for kind in ("layout", "sc3x", "names", "tl-add") + (("cols", "blocks", "gutter") if plain else ()):
                xf = pages[n][:-len(".txt")] + f".{kind}.txt"
                if os.path.exists(xf) and os.path.abspath(xf) != os.path.abspath(src):
                    t_ = open(xf, encoding="utf-8", errors="ignore").read()
                    if t_.strip() and t_ not in text:
                        text = text.rstrip("\n") + "\n" + t_
                        recipe += f"+{kind}-search"
            # WHERE THE PREFERRED READING IS THE PDF'S OWN TEXT LAYER, OUR OWN OCR JOINS SEARCH TOO (2026-10-02, the G5
            # final: britaesperantisto 1911 n080 p.7 — the ANNO text layer held 3 of the 6 names the judge saw, our own
            # psm6 reading all 6, and only the layer was searched). 3,612 pages in 801 absence-class items prefer the layer;
            # on 2,435 our reading holds >30% word forms the layer lacks. Search only — the layer stays the preferred,
            # citation text. The same gap as the layout readings above (the editor ruled on 2026-09-30 that the gap be closed).
            if os.path.basename(src).endswith(".tl.txt"):
                for xf in (pages[n], pages[n][:-len(".txt")] + ".psm4.txt"):
                    if os.path.exists(xf) and os.path.abspath(xf) != os.path.abspath(src):
                        t_ = open(xf, encoding="utf-8", errors="ignore").read()
                        if t_.strip() and t_ not in text:
                            text = text.rstrip("\n") + "\n" + t_
                            recipe += "+own-ocr-search"
            # ON A BORN-DIGITAL PAGE THE (EMENDED) LAYER IS THE PREFERRED READING (the editor ruled on 2026-09-30 that the
            # born-digital layer, once emended, is clearly more authoritative; sample: better than our OCR on 38% of pages, worse on 4%).
            # Not over the editor's hand, a ruled re-read or a vision transcription; a blank marker (below) still wins.
            # It carries every script as printed, so no second script is named.
            # GUARD (2026-09-30 16:1x): only where the layer holds at least 90% of the chosen reading's real words.
            # Ledger 30i showed a layer can hold a fragment of the print: *Diskuto pri 'garsono'* p.1 held 7 real
            # words against our OCR's 175, and taking it as preferred threw the text away. 626 of 26,105 born-digital
            # pages (2.4%) fail the guard and keep our reading as preferred; their layer still joins the search text.
            if (corpus, n) in born and os.path.exists(tlf) and recipe.split("+")[0] not in ("hand", "ruled", "vision"):
                t_ = open(tlf, encoding="utf-8", errors="ignore").read()
                ours = realwords(pref_base)
                if t_.strip() and not (ours >= 20 and realwords(t_) < 0.9 * ours):
                    pref_base, pref_src, second_script = t_, tlf, ""
                    pref_recipe = "tl-born" + ("+emended" if tlf.endswith(".tl-emended.txt") else "")
            pref_files = [os.path.basename(badd) if pref_recipe == "boost" else os.path.basename(pref_src)]
            pref = pref_base
            for kind, f in supp:
                pref = pref.rstrip("\n") + "\n" + open(f, encoding="utf-8", errors="ignore").read()
                pref_recipe += "+" + kind; pref_files.append(os.path.basename(f))
            # A PAGE JUDGED BLANK (`page-NNNN.blank`; editor 2026-09-30: a page judged blank stays blank,
            # never garbage characters asserted as its content): the PREFERRED reading is empty, so no
            # show-through or OCR noise is handed over as the page's text. CHANGED 2026-10-28 (the editor 13:1x: a blank page's
            # search text emptied too, as a set-off's): until then the SEARCH text kept every reading, a guard against a page
            # wrongly judged blank; but each of the nine `.blank` pages was judged twice on the whole image and ruled, and
            # their garbage (two are show-through in mirror) stood where the fuzzy name matching reads.
            if os.path.exists(pages[n][:-len(".txt")] + ".blank"):
                pref, pref_recipe, pref_files = "", "blank", [os.path.basename(pages[n][:-len(".txt")] + ".blank")]
                text, recipe = "", "blank"
            # A SET-OFF PAGE (`page-NNNN.setoff`, tools/ocr-setoff-check.py; the editor, 2026-10-28 12:1x: the garbage OCR of
            # such pages kept out of the search text): the page carries only the facing page's ink in mirror (the blank inside
            # of a wrapper, *Dia Regno* 1912 PDF 2 and 11), so every reading of it is garbage, and in the SEARCH text the fuzzy
            # matching of garbled names could take that garbage for a name. BOTH texts are empty; the readings stay on disk.
            # As `.blank` (above) since 2026-10-28.
            so = pages[n][:-len(".txt")] + ".setoff"
            if os.path.exists(so):
                pref, pref_recipe, pref_files = "", "setoff", [os.path.basename(so)]
                text, recipe = "", "setoff"
            # THE ÖNB FOOTER («…data.onb.ac.at/rep/… Seite N von M»; the editor 2026-11-03: out, it is the library's
            # metadata) leaves both texts; the readings on disk keep it (tools/onb_footer.py)
            pref, text = OF.strip(pref), OF.strip(text)
            # THE APOSTROPHE FOR A SUPERSIGN, in the titles named there (the editor 2026-11-06: normalised, for the texts'
            # use by others; the readings on disk keep the print as read; tools/apostrophe_supersign.py)
            if AS.applies(corpus):
                pref, text = AS.normalise(pref), AS.normalise(text)
            body_pref.append(f"\n=== page {n} ===\n" + pref)
            prefrows.append((n, pref_recipe, " + ".join(pref_files), second_script, recipe))
            body.append(f"\n=== page {n} ===\n" + text)
            if w:
                rows.append((n, recipe, w["why"], w["entries_psm6"],
                             w.get("entries_" + recipe.split("+")[0], w["entries_psm4"])))
        out = os.path.join(a.root, corpus + ".txt")
        if a.measure:
            proot_ = os.path.join(os.path.dirname(os.path.abspath(a.root).rstrip("/")), "ocr-preferred")
            old_p, old_s = page_blocks(os.path.join(proot_, corpus + ".txt")), page_blocks(out)
            def split_(parts):
                d_ = {}
                for x in parts:
                    m = re.match(r"\n=== page (\d+) ===\n", x)
                    if m: d_[int(m.group(1))] = re.sub(r"\s+", " ", x[m.end():]).strip()
                return d_
            np_, ns_ = split_(body_pref), split_(body)
            cp = sorted(n for n in np_ if old_p is None or old_p.get(n) != np_[n])
            cs = sorted(n for n in ns_ if old_s is None or old_s.get(n) != ns_[n])
            MEAS.append((corpus, len(np_), cp, cs, old_p is None))
        if not a.dry_run:
            # in a tree of its OWN, beside the search tree, so no search over `<root>/*.txt` meets a page twice
            proot = os.path.join(os.path.dirname(os.path.abspath(a.root).rstrip("/")), "ocr-preferred")
            os.makedirs(proot, exist_ok=True)
            write_whole(os.path.join(proot, corpus + ".txt"), "".join(body_pref))
            write_whole(os.path.join(d, "PREFERRED.tsv"), "page\tpreferred\tfiles\tsecond_script\tsearch_text_recipe\n"
                        + "".join(f"{n}\t{pr}\t{fs}\t{ss}\t{sr}\n" for n, pr, fs, ss, sr in prefrows))
        if a.preferred_only:
            changed += 1
            continue
        if not a.dry_run:
            write_whole(out, "".join(body))
            c = [f"# CANONICAL — which reading is in the combined text, per page\n",
                 "**GENERATED by `tools/ocr-rebuild-combined.py`. Do not hand-edit — re-run it.**\n",
                 f"`{corpus}` · {len(pages)} pages · "
                 f"{sum(1 for r in rows if r[1]=='psm4')} read at `--psm 4` · "
                 f"{sum(1 for r in rows if r[1] in ('hr6','hr4'))} re-read at the text mask's resolution.\n",
                 "⚠ **This corpus's combined text is a MOSAIC.** `--psm 4` is right for a list page "
                 "and wrong for a prose one, and across the corpus it won barely half the pages, so "
                 "neither recipe was applied wholesale. Each page carries the reading that measured "
                 "better ON THAT PAGE: more complete entry-form lines first, then more RECOGNISED "
                 "WORDS by a clear margin, and the `--psm 6` incumbent held where they tied.\n",
                 "⊕ Every reading remains on disk — `page-NNNN.txt` (psm6), `.psm4.txt`, and where "
                 "the page has a sharp text mask `.hr.txt` / `.hr.psm4.txt` (hr6 / hr4). "
                 "Nothing was discarded; only the assembly changed.\n",
                 "| page | reading | decided by | entries psm6 | entries chosen |",
                 "|---:|---|---|---:|---:|"]
            for n, recipe, why, e6, e4 in rows:
                mark = f"**{recipe}**" if recipe != "psm6" else "psm6"
                c.append(f"| {n} | {mark} | {why} | {e6} | {e4} |")
            write_whole(os.path.join(d, "CANONICAL.md"), "\n".join(c) + "\n")
        changed += 1
    if a.measure:
        rng = lambda ps: ",".join(f"{x}" for x in ps)
        with open(a.measure, "x", encoding="utf-8") as fh:
            fh.write("# GENERATED by tools/ocr-rebuild-combined.py --measure (CU24): the pages whose text a rebuild would change, "
                     "against the texts on disk; nothing written. Columns: item, pages, preferred pages changed (count), search "
                     "pages changed (count), the preferred pages, the search pages; «new» where the item has no preferred text yet.\n")
            fh.write("item\tpages\tpreferred_changed\tsearch_changed\tpreferred_pages\tsearch_pages\n")
            for c_, n_, cp, cs, new in MEAS:
                if cp or cs:
                    fh.write(f"{c_}\t{n_}\t{'new' if new else len(cp)}\t{len(cs)}\t{'' if new else rng(cp)}\t{rng(cs)}\n")
        print(f"measure: {sum(1 for x in MEAS if x[2] or x[3])} of {len(MEAS)} items would change; "
              f"{sum(len(x[2]) for x in MEAS if not x[4])} preferred pages, {sum(len(x[3]) for x in MEAS)} search pages → {a.measure}")
    print(f"{changed} corpora rebuilt · {tally:,} pages took a reading other than psm 6"
          + (" (DRY RUN — nothing written)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
