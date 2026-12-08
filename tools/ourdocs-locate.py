#!/usr/bin/env python3
"""The our-documents pass, its first step by tool: find the primary source and page behind every line of our own
documents, so that the reader who rewrites them rereads a page it is given instead of searching for it (the editor,
2026-10-20; the test on Beauchemin's 24 lines cost
461,875 tokens, most of it the reader's 53 reads finding the sources; the dowse runbook, D6, point 1).

    tools/ourdocs-locate.py                         every line of our documents: profiles/build/OURDOCS-LOCATED-LATEST.tsv
    tools/ourdocs-locate.py --also FILE.md ...      add files to «our documents» (analyses not named …-fold-…)
    tools/ourdocs-locate.py --person NAME --pages OUT.md
                                                    that person's lines with the page text of each located source, for a
                                                    reader's brief (create-only)

Our documents: the files of profiles/by-source/ named «-fold-» or «adjudications», with any named by --also. For each fact
line, in this order:
  item    a locator already in the item form («‹item key›, PDF N», «¶ N», «l. N»);
  old     a text file and line or page whose stem is an item of OCR-ITEM-TABLE.tsv («progreso10.txt ll. 890», «oge.1
          p123», «lalumo.1902.arb/page-0024») (fact-labels.py's failsafe, `old_locator`);
  alias   a work named in prose: the *Ora Libro* with «PDF N»; the EdE; eo.wikipedia «Title» (the saved wikitext);
          a Belga Sonorilo issue «nNNN (mon YYYY) pN»; Waringhien's *Leteroj* by the letter's number;
  same    «same»: the source of the line before it in the file;
  ruling  no source, and the line is a ruling or a judgement of ours (an adjudications file, «RULED», «⇒ juĝo»): it
          needs no page, only its rewriting as a `juĝo` line;
  none    nothing found: the reader looks, or the line keeps its locator.
The TSV: file, line, name, how, item key, page, text path, the locator as written, the issue's date, the line cited.

THE READERS' REPORTS, BUILT (build debt r19, 2026-12-08; the dress runbook's «Not built yet» of the pass of 2026-10-20):
  - the text of an item is the one the harvest reads (sources/ocr-preferred/, else born-digital-text/), never whichever
    file of that name the walk met last: fact-labels' search had handed the readers OGE from a snapshot taken before its
    vision pages, so they reported the vision pages «not offered» (5,668 of the 5,671 preferred texts have a namesake
    elsewhere under sources/); a ¶-cited item reads its numbered copy;
  - each located page's issue date, by harvest-facts' mastheads and issue register («1908-10», «1908-08-25»);
  - Waringhien's *Leteroj* cited by the letter's number («*Leteroj*, no. 9», «Leteroj 428»), and the Tekstaro's saved
    HTML outside sources/ (tekstaro_de_esperanto_html_sen_streketoj/), read as its text under sources/ where there is one;
  - the page text cut at the cited line, else where the anchor's words stand, else at the name's first mention, never the
    page's head by default; the heading or marker above it given first (passage_heading.py, as the accuracy check's).
Ezri, 2026-10-20; r19 2026-12-08."""
import csv, importlib.util, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factline as FLN   # a line's own fields, the source's words left out (2026-10-28); FL is another module here
import passage_heading as PH
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
BS = os.path.join(G, "profiles", "by-source")
TEKSTARO = os.path.join(os.path.dirname(ROOT), "tekstaro_de_esperanto_html_sen_streketoj", "tekstoj")
LETEROJ = os.path.join(G, "sources", "ocr-work", "letters", "tekstaro-leteroj-de-zamenhof.numbered.txt")
_spec = importlib.util.spec_from_file_location("fact_labels", os.path.join(ROOT, "tools", "fact-labels.py"))
FL = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FL)

def text_of(stem, para=False):
    """The text the harvest reads for an item (r19): its preferred OCR, else its born-digital text, else fact-labels' find
    (never a snapshot); PARA, a ¶-cited item: its numbered copy first, whose «=== ¶ N ===» the locator counts."""
    if not stem: return ""
    ds = [("ocr-work", stem + ".numbered.txt"), ("ocr-work/letters", stem + ".numbered.txt")] if para else []
    for d, f in ds + [("ocr-preferred", stem + ".txt"), ("born-digital-text", stem + ".txt")]:
        p = os.path.join(G, "sources", d, f)
        if os.path.exists(p): return p
    p = FL._txt(stem) or ""
    return "" if "snapshot" in p else p

def ours(also):
    fs = sorted(f for f in os.listdir(BS) if f.endswith(".md") and ("-fold-" in f or "adjudication" in f))
    return fs + [os.path.basename(a) for a in also if os.path.basename(a) not in fs]

def name(l):
    m = re.match(r"^- \$\$\$ (.+?) \$\$\$", l)
    return m.group(1) if m else ""

def item_path(key, para=False):
    items = FL._items()
    inv = {v: k for k, v in items.items()}
    return text_of(inv.get(key, key), para) or text_of(key, para)

_HF = []
def issue_of(key, page):
    """The issue date of PDF page PAGE of item KEY, in the vocabulary («1908-10», «inter 1916-02 kaj 1916-03»), by
    harvest-facts' issue_date (the masthead, the register, the item's name), or ""."""
    if not key or not re.fullmatch(r"\d+", str(page or "")): return ""
    if not _HF:
        s = importlib.util.spec_from_file_location("hf", os.path.join(ROOT, "tools", "harvest-facts.py"))
        m = importlib.util.module_from_spec(s); saved, sys.argv = sys.argv, ["x"]
        try: s.loader.exec_module(m)
        finally: sys.argv = saved
        _HF.append(m)
    hf = _HF[0]
    try: iss = hf.issue_date(f"- $$$ X $$$ **x** · x · x · {key}, PDF {page} · [x] · x", day=True)
    except Exception: return ""
    return hf.issue_field(iss) if iss else ""

def leteroj(n):
    """Letter N of Waringhien's *Leteroj* in the readers' numbered copy: (key, «¶ P» of its marker, path) or None."""
    if not os.path.exists(LETEROJ): return None
    para = ""
    for x in open(LETEROJ, encoding="utf-8", errors="replace"):
        m = re.match(r"=== ¶ (\d+) ===", x)
        if m: para = m.group(1)
        elif x.startswith(f"[DOKUMENTO {n} ·"): return "tekstaro-leteroj-de-zamenhof", f"¶ {para}", LETEROJ
    return None

def alias(l):
    """(item key, page, path[, line]) for a work named in prose, or None."""
    items = FL._items()
    pdf = re.search(r"\bPDF (\d+)", l)
    # the work named in our words, not one the anchor or a quotation names (the trigger audit, 40)
    if re.search(r"Ora Libro", FLN.ours(l)) and pdf:
        return items.get("oralibro", "oralibro"), pdf.group(1), text_of("oralibro")
    if re.search(r"\bEdE\b|Enciklopedio de Esperanto", FLN.ours(l)) and pdf:
        k = "ENCIKLOPEDIO_DE_ESPERANTO_1933_"
        return items.get(k, k), pdf.group(1), text_of(k)
    m = re.search(r"eo\.wikipedia «([^»]+)»", l)
    if m:
        f = os.path.join(G, "sources", "wikipedia-eo-io", "eo-" + m.group(1).replace(" ", "_") + ".wikitext")
        if os.path.exists(f): return "eo-" + m.group(1).replace(" ", "_"), "", f
    m = re.search(r"\bn(\d{3}) \((\w{3})\w* (\d{4})\) p\.? ?(\d+)", l)
    if m:
        it = f"LaBelgaSonorilo_{m.group(3)}_n{m.group(1)}_{m.group(2).lower()}"
        if it in items: return items[it], m.group(4), text_of(it)
    # WARINGHIEN'S LETEROJ BY THE LETTER'S NUMBER (r19: «Waringhien, *Leteroj*, no. 9 (30.VII.1901)», «Waringhien Leteroj
    # 428», «narration at no. 472»: none located; a volume and page, «*Leteroj* vol. 1 p. 19», is not a number)
    m = (re.search(r"Leteroj\*?,?\s+(?:narration\s+)?(?:at\s+)?(?:nos?\.|n-ro|Nr\.)\s*(\d{1,3})\b", l)
         or re.search(r"Waringhien,?\s+\*?Leteroj\*?,?\s+(\d{1,3})\b", l))
    if m: return leteroj(m.group(1))
    return None

def _line_page(path, n):
    """The page of line n of a text file by its «=== page N ===» markers, or ""."""
    if not path or not path.endswith(".txt") or not os.path.exists(path): return ""
    pg = ""
    for k, x in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        if k > n: break
        m = re.match(r"=== page (\d+) ===", x)
        if m: pg = m.group(1)
    return pg

def by_file(l):
    """A source named by its path or its file stem though it is no item of the table (Belga Sonorilo's year bundles,
    saved web pages, captions): (how, key, page, path[, line]) or None; the key is the file's stem, marked «file»/«web»."""
    m = re.search(r"(sources/[^`\s:;,()]+\.(txt|wikitext|html|md))", l)
    if m and os.path.exists(os.path.join(G, m.group(1))):
        path = os.path.join(G, m.group(1)); stem = os.path.basename(m.group(1)).rsplit(".", 1)[0]
        ln = re.search(re.escape(m.group(1)) + r"`?\s*(?::|l\.\s?|ll\.\s?)(\d+)", l)
        if m.group(2) == "txt":
            pm = re.search(r"\bp\.?\s?(\d+)", l[m.end():])
            return ("file", stem, pm.group(1) if pm else (_line_page(path, int(ln.group(1))) if ln else ""), path)
        return ("web", stem, f"l. {ln.group(1)}" if ln else "", path)
    # THE TEKSTARO'S SAVED HTML, OUTSIDE sources/ (r19; the readers' report: «saved HTML outside sources/ (Waringhien's
    # Leteroj) not located»): its text under sources/ («tekstaro-‹name›», born-digital), else the HTML itself
    m = re.search(r"tekstaro_de_esperanto_html_sen_streketoj/tekstoj/([\w.-]+?)\.html", l)
    if m:
        p = text_of("tekstaro-" + m.group(1))
        if p: return ("file", "tekstaro-" + m.group(1), "", p)
        h = os.path.join(TEKSTARO, m.group(1) + ".html")
        if os.path.exists(h): return ("web", m.group(1), "", h)
    m = re.search(r"\bBS(\d\d):(\d+)", l) or re.search(r"\b(?:belgaSonorilo|BelgaSonorilo)\.19(\d\d)\.txt`?\s*(?::|l\.\s?)(\d+)", l)
    if m:
        stem = f"belgaSonorilo.19{m.group(1)}"; path = text_of(stem)
        if path: return ("file", stem, _line_page(path, int(m.group(2))), path)
    m = re.search(r"Enciklopedio de Esperanto\*? \(1933\),? (?:s\.v\.|art\.) [«\"]*([A-ZĈĜĤĴŜŬ][\wĉĝĥĵŝŭ-]+)", l) or re.search(r"\bEdE[^·]*?s\.v\. «?([A-ZĈĜĤĴŜŬ][\wĉĝĥĵŝŭ-]+)", l)
    if m:
        k = "ENCIKLOPEDIO_DE_ESPERANTO_1933_"; path = text_of(k)
        if path:
            pg, at = "", 0
            for n, x in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
                mm = re.match(r"=== page (\d+) ===", x)
                if mm: pg, at = mm.group(1), n
                elif x.startswith(m.group(1)): return ("alias", FL._items().get(k, k), pg, path, n - at)   # its line on the page
    # the work alone, its page unknown («`belgaSonorilo.1906.txt`», «`oge.5`»): the reader looks within that one text
    items = FL._items()
    for c in re.findall(r"`([A-Za-z][\w.\- ]*?)(?:\.txt)?`", l):
        if c in items or text_of(c):
            path = text_of(c) or ""
            return ("work", items.get(c, c), "", path)
    return None

def locate(lines):
    """[(line number, name, (how, key, page, path, line cited, issue date), locator as written, line)]"""
    out, prev = [], None
    for n, l in enumerate(lines, 1):
        if not l.startswith("- $$$"): continue
        ps = l.split(" · ")
        loc_field = next((p for p in ps[2:] if re.search(r"`|PDF|\bp\.? ?\d|same|txt|¶|l\. ?\d", p)), ps[-3] if len(ps) > 3 else "")
        r = None
        seg = next((p for p in ps if FL.LOC.match(p)), None)
        m = FL.LOC.match(seg) if seg else None
        if m:
            k = m.group(1)
            if os.path.exists(os.path.join(BS, k + ".md")):
                # a judgement line of ours, located at our document itself (the pass's own output): no page to read
                r = ("ruling", k, "", "")
            elif m.group(2):
                # «PDF N (prese M), l. K»: K the line of the page the anchor starts on (the reading brief's «lokindiko»)
                lk = re.search(r", l\. ?(\d+)", seg[m.end():])
                r = ("item", k, m.group(2), item_path(k), int(lk.group(1)) if lk else None)
            elif m.group(4):
                r = ("item", k, f"¶ {m.group(4)}", item_path(k, para=True))
            elif m.group(5):   # a saved web page's line («‹dosiernomo›, l. N»)
                r = ("item", k, f"l. {m.group(5)}", item_path(k), int(m.group(5)))
            else:
                r = ("item", k, m.group(6) or "", item_path(k))
        if not r:
            o = FL.old_locator(l)
            if o: r = ("old", o[0], o[1], item_path(o[0]))
        if not r:
            a = alias(l) or by_file(l)
            if a: r = a if a[0] in ("file", "web", "alias", "work") else ("alias",) + a
        if not r and re.search(r"(^|· )same\b", l) and prev:
            sl = re.search(r"same,?\s*`?:(\d+)", l)   # «same, `:723–726`»: the same file, another line
            r = ("same", prev[1], _line_page(prev[3], int(sl.group(1))) if sl and prev[3] else prev[2], prev[3])
        if not r and (re.search(r"RULED|⇒ juĝo|\{juĝo:", FLN.ours(l))):
            r = ("ruling", "", "", "")
        if not r: r = ("none", "", "", "")
        r = tuple(r) + (None,) * (5 - len(r))
        r = r[:5] + (issue_of(r[1], r[2]) if r[0] in ("item", "old", "alias", "same") else "",)
        if r[0] in ("item", "old", "alias", "same", "file", "web", "work"): prev = r
        out.append((n, name(l), r, loc_field.strip()[:160], l))
    return out

def _plain(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()

def readings(path):
    """The item's other readings of the same pages: sources/ocr/ (the OCR the old runs read), ocr-rendersearch-all/."""
    b = os.path.basename(path or "")
    if not b: return []
    return [p for p in (os.path.join(G, "sources", d, b) for d in ("ocr", "ocr-rendersearch-all"))
            if os.path.isfile(p) and os.path.abspath(p) != os.path.abspath(path)]

def page_text(path, page, who, width=12, line=None, anchor=""):
    """The text around the cited spot (r19), from the preferred text; where the ANCHOR is not on its page there but is on
    the same page of another reading (Belga Sonorilo's two-column preferred pages, whose French the older reading holds
    and which the old lines quoted), from that reading, named in the first line (the editor's rule: which reading?)."""
    txt, by_anchor = _page_text(path, page, who, width, line, anchor)
    if anchor and not line and not by_anchor and page and not str(page).startswith(("¶", "l.")):
        for alt in readings(path):
            t2, b2 = _page_text(alt, page, who, width, line, anchor)
            if b2: return f"(alia legado de la sama paĝo, kie la ankro staras: {os.path.relpath(alt, G)})\n" + t2
    return txt

def _page_text(path, page, who, width=12, line=None, anchor=""):
    """The text around the cited spot: PAGE («N», «¶ N», «l. N» or ""), LINE (within the page, or in the whole file when no
    page is given), else the ANCHOR's words, else WHO's first mention, else the page's head; the heading or marker above it
    first where the cut does not hold it (r19). Lines numbered as in the file. -> (text, found by the anchor)"""
    if not path or not os.path.exists(path): return "", False
    t = open(path, encoding="utf-8", errors="replace").read().split("\n")
    if path.endswith(".html"): t = [_plain(x) for x in t]
    page = str(page or "")
    if page.startswith("l."): line, page = line or int(page[2:].strip()), ""
    if page:
        mark = f"=== ¶ {page[1:].strip()} ===" if page.startswith("¶") else f"=== page {page} ==="
        i = next((j for j, x in enumerate(t) if x.strip() == mark), None)
        if i is None: return "", False
        if page.startswith("¶"):   # a paragraph: from its marker on, the next paragraphs for context
            block, base = t[i:i + 4 * width], i
        else:
            j = next((k for k in range(i + 1, len(t)) if t[k].startswith("=== page ")), len(t))
            block, base = t[i:j], i
    else:
        block, base = t, 0
    centre, strong = None, False
    if line and 0 < line <= len(block): centre = line if page else line - 1
    if centre is None and anchor:
        aw = {w for w in re.findall(r"\w{4,}", anchor.lower())}
        if len(aw) >= 2:
            # three lines at a time, since an anchor runs across line breaks (« / »): EdE p. 69's «presisto A J. Witteryck, /
            # Delplace; kunlaboris» matched an earlier line holding two of its words
            ws = [set(re.findall(r"\w{4,}", x.lower())) for x in block]
            sc = [(len(aw & (ws[k] | (ws[k + 1] if k + 1 < len(ws) else set()) | (ws[k + 2] if k + 2 < len(ws) else set()))), -k)
                  for k in range(len(ws))]
            best = max(sc) if sc else (0, 0)
            if best[0] >= max(2, len(aw) // 3): centre = -best[1] + 1
            strong = best[0] >= max(3, (3 * len(aw) + 4) // 5)   # three fifths of its words: the anchor is here
    if centre is None:
        stem = re.sub(r"[^A-Za-z]", "", who.split(" (")[0])[:5].lower()
        centre = next((k for k, x in enumerate(block) if stem and stem in re.sub(r"[^A-Za-z]", "", x).lower()), None)
    if centre is None:
        a, b = 0, min(len(block), 2 * width + 6)
    elif page.startswith("¶"):
        a, b = 0, min(len(block), max(centre + width + 1, 2 * width))
    else:
        a, b = max(0, centre - width), min(len(block), centre + width + 1)
    out = [f"{base + k + 1}: {block[k]}" for k in range(a, b)]
    # the heading above, unless the cut holds one before its centre (a letter's own marker just after its ¶ line: the
    # search from the cut's first line would find the letter before it)
    upto = b if centre is None else min(b, centre + 1)
    if not any(PH.MARK.match(block[k].strip()) or PH.SECTION.match(block[k].strip()) for k in range(a, upto)):
        h = PH.heading_above(t, base + a)
        if h and h[0] < base + a: out = [f"{h[0] + 1}: {h[1]}", "…"] + out
    return "\n".join(out), strong

def anchor_of(l):
    f = FLN.fields(l)
    return f["anchor"] if f else ""

def main():
    a = sys.argv[1:]
    also = a[a.index("--also") + 1:] if "--also" in a else []
    also = [x for x in also if not x.startswith("--")]
    person = a[a.index("--person") + 1] if "--person" in a else None
    files = ours(also)
    rows, counts = [], {}
    for f in files:
        p = os.path.join(BS, f)
        if not os.path.exists(p): continue
        for n, who, r, lf, l in locate(open(p, encoding="utf-8").read().split("\n")):
            rows.append((f, n, who, r, lf, l)); counts[r[0]] = counts.get(r[0], 0) + 1
    out = os.path.join(G, "profiles", "build", "OURDOCS-LOCATED-LATEST.tsv")
    with open(out, "w", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["file", "line", "name", "how", "item", "page", "text", "locator as written", "issue", "line cited"])
        for f, n, who, r, lf, l in rows:
            w.writerow([f, n, who, r[0], r[1], r[2], os.path.relpath(r[3], G) if r[3] else "", lf, r[5], r[4] or ""])
    dated = sum(1 for x in rows if x[3][5])
    print(f"{len(files)} files, {len(rows)} lines: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda x: -x[1]))
          + f"; {dated} with the issue's date → {os.path.relpath(out, ROOT)}")
    if person and "--pages" in a:
        dest = a[a.index("--pages") + 1]
        sel = [x for x in rows if x[2].split(" (")[0].strip().upper() == person.upper()]
        parts = [f"# The pages behind {person}'s lines in our documents\n",
                 f"`[tools/ourdocs-locate.py --person {person}: {len(sel)} lines; each with the page of its located source, cut at the cited spot. «ruling»: no page needed; «none»: not located.]`\n"]
        for f, n, who, r, lf, l in sel:
            parts += [f"## {f}, l. {n} ({r[0]}{': ' + r[1] + (', ' + label(r[2]) if r[2] else '') if r[1] else ''}{', la numero ' + r[5] if r[5] else ''})", "", f"`{l[2:]}`", ""]
            pt = page_text(r[3], r[2], who, line=r[4], anchor=anchor_of(l)) if r[0] in ("item", "old", "alias", "same", "file", "web") else ""
            if pt: parts += ["```", pt, "```", ""]
        with open(dest, "x", encoding="utf-8") as fh:
            fh.write("\n".join(parts) + "\n")
        print(f"{dest}: {len(sel)} lines")

def label(page):
    """A page as the briefs print it: «PDF N», «¶ N», «l. N»."""
    page = str(page or "")
    return page if page.startswith(("¶", "l.")) or not page else f"PDF {page}"

if __name__ == "__main__":
    main()
