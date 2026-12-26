#!/usr/bin/env python3
"""Run-on directory lists: one segmenter, one configuration per list (Miles, 2026-12-16; the editor 18:0x;
the design is the Fable analysis's, dowse/uea-jarlibro-1920-1946/FABLE-ANALYSIS-GAZETOJ-LAYOUTS-2026-12-16.md §3 and §5).

A run-on list prints each entry as a short paragraph: a head (a title, a town, an organisation), then fields in a fixed order
(«F. 1921 … Red.: … Adr.: … Ab.: …»). Titles have no stable shape; the fields do. So the segmenter anchors on the fields, not
the head:

1. One stream of lines per run of pages (a page gap breaks the run); a section's heading closes the entry before it.
2. Each line's field markers are tagged by shape (each field's pattern is the configuration's, OCR-tolerant).
3. A field automaton finds where a new entry must begin: an ANCHOR field (the founding, the editor) seen when the entry in hand
   already had its terminal field (the subscription) or already had that anchor (two foundings, two editors), or an earlier
   anchor out of order (a founding after an editor).
4. The opening is placed in the gap between the entry before's last field line and the anchor: the earliest line there that
   opens like a head (a capital or an opening quote after margin debris; after a full stop, a heading, the top of a page, or
   the terminal field's line; not a tail sentence, not a continued hyphen break, not a «Label:» line). Failing one, the
   anchor's own line, flagged.
5. The head is the text from the opening to the first field; the title is its first sentence (configuration's cutter).

The result has the shape the list tools already use: (title, [(pdf, line, text)], joined text, [(offset, pdf, line)], flags).
The person readers stay in each list tool.

  segment(page_lines, pages, cfg) → [entry]
"""
import re

# ---------------------------------------------------------------------------------------------------------------- helpers

CAP = "A-ZĈĜĤĴŜŬÀ-ÖØ-Þ"
DEBRIS = re.compile(r"^(?:[^\w„“\"«‚(]+|[A-Za-zĵŝĴŜ](?=\s+[^\w\s„“\"«‚(]*[A-ZĈĜĤĴŜŬ„“\"«])|[a-zĵŝ\d]{1,2}(?=\s+[^\w\s„“\"«‚(]*[A-ZĈĜĤĴŜŬ„“\"«]))*\s*")   # margin debris: signs, a letter or two, a stray digit («1 *Aüstralazia …»)


def strip_debris(s):
    return DEBRIS.sub("", s, count=1)


def tidy_end(s):
    """A line's end without the margin's debris («POLLANDO. xu», «Stenografia. »», «… Hungario, l»)."""
    return re.sub(r"(?:\s+(?:[A-Za-zĵŝ]{1,2}|[|»«=\]\['’]+))+\s*$", "", s)


def ends_sentence(s):
    s = tidy_end(s)
    return bool(re.search(r"[.!?»”\"“)]\s*[|\]\[=A-Za-zĵŝ]?\s*$", s))           # a margin letter after the stop («ekzempleroj. L»)


class Cfg:
    """fields: [(name, compiled pattern, role)] with role «anchor» (at most one an entry; a repeat begins a new entry),
    «body», «terminal» (the entry's last field; after it, the next anchor begins a new entry); order: the anchors' order
    (an earlier one after a later one begins a new entry); heading(core) → bool; tail: compiled pattern of a line that never
    opens; label: compiled pattern of a «Label:» line that never opens; cut(head) → title; noise(s) → bool; reach: where no
    line in the gap opens strictly, at most this many lines before the anchor's line may hold the relaxed opening (None: the
    whole gap; the boards, 2026-12-16, where the gap's earliest line can be the middle of the entry before's list)."""

    def __init__(self, fields, order, heading, tail, cut, label=None, noise=None, clean=None, bad_title=None, reach=None, short_ok=None):
        self.fields, self.order, self.heading, self.tail, self.cut = fields, order, heading, tail, cut
        self.reach = reach
        self.short_ok = short_ok or (lambda core: False)   # a line of one or two words that may open all the same («Norvega Esperantista»)
        self.bad_title = bad_title or (lambda t: False)
        self.label = label or re.compile(r"^\W*[\wĉĝĥĵŝŭĈĜĤĴŜŬ'-]{2,20}\s*:")
        self.noise = noise or (lambda s: False)
        self.clean = clean or (lambda s: s)


def marks(s, cfg):
    out = []
    for name, rx, role in cfg.fields:
        for m in rx.finditer(s):
            out.append((m.start(), name, role))
    out.sort()
    # one field at one place: the first pattern listed wins
    dedup = []
    for m in out:
        if dedup and abs(dedup[-1][0] - m[0]) <= 1 and dedup[-1][1] != m[1]: continue
        dedup.append(m)
    return dedup


# ---------------------------------------------------------------------------------------------------------------- segment

def stream(page_lines, pages, cfg):
    """[[{p, n, s, top}]]: runs of consecutive pages; noise and empty lines out; «top» marks a page's first kept line."""
    runs, run, last = [], [], None
    for p in pages:
        if last is not None and p != last + 1 and run:
            runs.append(run); run = []
        last = p
        top = True
        for n, raw in page_lines.get(p, []):
            s = cfg.clean(raw)
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", s).strip()
            if not s or cfg.noise(s): continue
            run.append({"p": p, "n": n, "s": s, "top": top}); top = False
    if run: runs.append(run)
    return runs


def is_heading(s, cfg):
    core = re.sub(r"[\s.,|\]\[»«'’\"]+$", "", tidy_end(strip_debris(s))).lstrip("„“\"«‚'’ ")   # «\"AUSTRALIO. '»      # margin debris after it («FINNLANDO. l»)
    return bool(core) and cfg.heading(core)


def opens(L, j, start, cfg, relaxed=False):
    """Does line j (in the gap that starts at index «start») open like a head? (relaxed: whatever the line before)"""
    s = L[j]["s"]
    core = strip_debris(s)
    if not core or not (core[0].isupper() or core[0] in "„“\"«‚"): return False
    if cfg.tail.search(core) or cfg.label.match(core): return False                    # (on the line without its margin: «1 Esperantista Laboristo»)
    if len(core.split()) <= 2 and not re.search(r"[.!?]\s*$", tidy_end(core)) and not cfg.short_ok(core): return False   # a page's debris («= TIGI ka»)
    if re.match(r"[A-ZĈĜĤĴŜŬ]\s+[a-zĉĝĥĵŝŭ]", core): return False                    # a margin letter before a lower-case word
    t = cfg.cut(core)
    if not re.search(r"[^\W\d_]{4}", t) or cfg.bad_title(t): return False             # no word of four letters («Lo IL»); a kind or a subtitle («Monata», «Oficiala organo de …»)
    if relaxed or j == 0 or L[j]["top"]: return True
    k = j - 1
    while k > 0 and not L[k]["top"] and not L[k]["heading"] and not re.search(r"[^\W\d_]{4}", L[k]["s"]): k -= 1   # debris lines («Lo IL. mno») are passed over
    prev = L[k]
    if re.search(r"\w-\s*$", tidy_end(prev["s"])): return False                                  # a hyphen break continued
    if prev.get("heading") or ends_sentence(prev["s"]): return True
    if prev.get("terminal") and not re.search(r"[,;:\-]\s*$", tidy_end(prev["s"])): return True    # the subscription's line, its stop lost (not where it runs on, «… Hungario,»)
    return False


def segment(page_lines, pages, cfg):
    out = []
    for L in stream(page_lines, pages, cfg):
        for x in L:
            x["heading"] = is_heading(x["s"], cfg)
            x["marks"] = [] if x["heading"] else marks(x["s"], cfg)
            x["terminal"] = any(r == "terminal" for _p, _n, r in x["marks"])
        # pass 1: the anchors that begin a new entry, and each entry's last field line
        begins = []                 # (line index, char position, gap start index)
        seen, last_field, gap_start, started = set(), None, 0, False
        for i, x in enumerate(L):
            if x["heading"]:
                seen, last_field, gap_start, started = set(), None, i + 1, False
                begins.append(("H", i)); continue
            for pos, name, role in x["marks"]:
                if role == "anchor":
                    later = any(cfg.order.index(a) > cfg.order.index(name) for a in seen if a in cfg.order)
                    if not started or "#terminal" in seen or name in seen or later:
                        g = gap_start if not started else (last_field + 1 if last_field is not None else gap_start)
                        begins.append(("A", i, pos, min(g, i)))
                        seen, started = {name}, True
                    else:
                        seen.add(name)
                else:
                    if not started:
                        # a field before any anchor: an entry with no founding and no editor 
                        begins.append(("A", i, pos, min(gap_start, i))); seen, started = set(), True
                    elif role == "body" and "#terminal" in seen:
                        # a body field after the terminal: the next entry's, its anchor lost or printed out of order (1921 «Adr.:» before «Red.:»)
                        begins.append(("A", i, pos, min(last_field + 1 if last_field is not None else gap_start, i)))
                        seen = set()
                    seen.add(name)
                    if role == "terminal": seen.add("#terminal")
                last_field = i
        # pass 2: place each opening in its gap
        cuts = []                   # (line index of the opening, flags) in order; None marks a heading's break
        for b in begins:
            if b[0] == "H": cuts.append(("H", b[1])); continue
            _a, i, pos, g = b
            prev_cut = next((c[1] for c in reversed(cuts) if c[0] != "H"), -1)
            g = max(g, prev_cut + 1)
            cand = [j for j in range(g, i + 1) if opens(L, j, g, cfg) and (j < i or pos > 0 or j == g)]
            prev_o = next((c for c in reversed(cuts) if c[0] != "H"), None)
            if cand and prev_o and cand[0] <= prev_o[1]: continue                          # two anchors in one entry's first line
            if not cand and prev_o and i <= prev_o[1]: continue
            if cand: cuts.append(("O", cand[0], set())); continue
            if cfg.reach is not None: g = max(g, i - cfg.reach)                            # the relaxed opening only near the anchor
            cand = [j for j in range(g, i + 1) if opens(L, j, g, cfg, relaxed=True) and (j < i or pos > 0 or j == g)]
            cuts.append(("O", cand[0] if cand else i, {"weak"}))
        # pass 3: the entries
        for k, c in enumerate(cuts):
            if c[0] == "H": continue
            j = c[1]
            end = len(L)
            for c2 in cuts[k + 1:]:
                end = c2[1]; break
            seg = [x for x in L[j:end] if not x["heading"]]
            if not seg: continue
            text, offs, segs = "", [], []
            for x in seg:
                t = text
                if t.endswith("-") and re.match(r"[A-Za-zÀ-ž]", x["s"]): t = t[:-1]
                elif t: t += " "
                offs.append((len(t), x["p"], x["n"])); text = t + x["s"]; segs.append((x["p"], x["n"], x["s"]))
            # the head: up to the first field
            fm = [m[0] for m in marks(text, cfg)]
            head = text[:min(fm)] if fm else text
            title = cfg.cut(strip_debris(head))
            flags = set(c[2])
            if not title: flags.add("no title")
            if re.search(r"\d", title or ""): flags.add("digit in the title")
            out.append((title, segs, text, offs, flags))
    return out


# ------------------------------------------------------------------------------------------- the tables of 1932 on
# (Miles, 2026-12-16 23:2x; the editor 23:2x). From 1932 the yearbooks print the boards and the periodicals
# as a table over two facing pages, the names on one and the boards or editors on the other; the OSR keeps each page's order but
# not the rows' heights, so the rows are paired by legiloj (dowse/uea-jarlibro-1920-1946/TABELOJ-2026-12-16/, a line a row:
# «jaro · nomo · linio de la nomo · unua linio · lasta linio · noto») and read here.

def read_pairs(paths):
    """{year: [(name, name line, first line, last line, note)]}; a row with no board or editor  is left out."""
    out = {}
    for path in paths:
        for l in open(path, encoding="utf-8"):
            f = [x.strip() for x in l.strip().strip("`").split("·")]
            if len(f) < 5 or not re.fullmatch(r"\d{4}", f[0]) or not re.fullmatch(r"\d+", f[2]) or not re.fullmatch(r"\d+", f[3]): continue
            a = int(f[3]); nb = re.findall(r"\d+", f[4]); b = int(nb[-1]) if nb else a      # «22003–22004»
            if b < a or b - a > 40: continue
            out.setdefault(int(f[0]), []).append((f[1], int(f[2]), a, b, " · ".join(f[5:]).strip()))
    return out


def pair_entries(page_lines, rows, clean=lambda s: s):
    """[(name, segs, text, offsets, uncertain)] for the paired rows: the board's or editor's lines a..b of the facing page."""
    at = {n: (p, raw) for p, L in page_lines.items() for n, raw in L}
    out = []
    for name, _nl, a, b, note in rows:
        want = range(a, b + 1)
        m = re.search(r"estraro\s*=\s*([^;]+)", note)                  # the OSR's interleaved lines, listed by the legilo (1934 PDF 53)
        if m:
            want = []
            for x in re.split(r"[,+]|\bkaj\b", re.sub(r"\([^)]*\)", "", m.group(1))):
                r = re.findall(r"\d+", x)
                if len(r) == 1: want.append(int(r[0]))
                elif len(r) == 2: want += list(range(int(r[0]), int(r[1]) + 1))
            if "(rubo)" in m.group(1): want = [n for n in want if not re.search(rf"{n}[^,;+]*\(rubo\)", m.group(1))]
        segs = [(at[n][0], n, clean(at[n][1]).strip()) for n in want if n in at and clean(at[n][1]).strip()]
        if not segs: continue
        text, offs = "", []
        for p, n, s in segs:
            t = text[:-1] if text.endswith("-") and re.match(r"[A-Za-zÀ-ž]", s) else (text + " " if text else "")
            offs.append((len(t), p, n)); text = t + s
        out.append((name, segs, text, offs, bool(re.search(r"(?i)necert", note))))
    return out
