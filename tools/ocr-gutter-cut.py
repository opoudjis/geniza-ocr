#!/usr/bin/env python3
r"""ocr-gutter-cut — C7c.2b (procedure: geniza/ocr/method/CUPEL-BATCH-RUNBOOK-2026-12-11.md and CUPEL-RERUN-RUNBOOK-2026-12-11.md;
the run sheet of 2026-10-11, where this step was first written, is archived): pages printed in columns cut at their gutters, band by band, each column read
top to bottom (2026-10-27).

    python3 tools/ocr-gutter-cut.py <root> --pdfs <full list> --list <item⇥page tsv> --lang <tesseract langs>
            --journal <run dir>/GUTTER.journal.jsonl --progress <run dir>/PROGRESS.txt [--jobs 7] [--dry] [--look <dir>]

WHY. Ezri, 2026-10-27, on the *Tutmonda Jarlibro Esperantista*: its members' lists in two or three columns are read
across the columns line by line, «so neither a tool nor a reader can tell whose entry a line is» (the editor);
the editor 11:3x: the cut a standard C7c step once its blind look passes; then cupel18c's G5 failed on
*Internacia Scienca Revuo* 1904 (8 of 40 contradicted, every LOST page that volume's: two columns under a heading, a
full-width heading, two columns again, the upper columns read in alternating blocks), and the editor. C7c.2's `page_gutters()` (tools/ocr-reocr-best.py) finds no gutter on these scans: it counts
the grey ground and the scan border as ink.

HOW, per page:
  0. THE IMAGE: the one the conversion read (tools/ocr_page_images.py), not a new rendering.
  1. THE PAPER: the columns and rows whose median grey is light (the black scan border dropped).
  2. THE GUTTERS (`sources/ocr-work/jarlibro-gutters-2026-10-27/NOTES.md`, try 8: ten of ten trial pages): ink is print
     darker than 0.85 × Otsu's threshold (Otsu itself on faint pages, median ink under 0.04); a column profile over the
     text rows, smoothed; columns over half ink in the outer 15% (the scan border) trimmed; the text block from 2% to
     98% of the ink; for 4, 3, then 2 columns, the deepest valley within 8% of the block's width of each even split, kept
     only if under half the median ink; the largest count that passes. Where none passes, the page turned by −1.5° …
     +1.5° and tried again (a 12% window), the turn whose cuts are deepest kept.
  3. THE BANDS: each slice of the page (about 1% of its height) CROSSES unless, near each cut, it has a clear gap (± max(6, width/300) px of a
     cut): a heading, a title, a line set across the page. Lines that cross make full-width bands; the rest column bands
     (a column band of one line counts as full width). Bands split half-way between their lines.
  4. THE READING: a full-width band read whole (psm 6), a column band column by column, left first (psm 4); the bands in
     page order. Written as `page-NNNN.gutter.txt` only where the page has 2+ columns and the reading is no worse than
     the page's current one (5+-letter share not lower by more than 0.02, 5+-letter words at least 0.8 of it), or holds
     half as many 5+-letter words again with half of them known (a garbled current reading), as the
     other C7c re-reads. The rebuild prefers it to `.cols`/`.blocks` (tools/ocr-rebuild-combined.py).
Rule 0: each page's file written whole (temp, then rename) as it finishes, then its record journaled; the same command
again skips the journaled pages; PROGRESS.txt every minute. --dry writes no page file (the journal still records the cuts).
--look <dir>: for every page cut, a small image with the cuts (red) and the full-width bands (blue), for a look.
LISTS (2026-11-15, Ezri, the 22 Tutmonda Jarlibro members' pages; the editor): `--lists` keeps a cut by the list's
structure, not the known-word share (names are in no lexicon): its lines over 62 characters under 15% and fewer than
before, its 5+-letter words at least 0.8 of before. `--max-columns N` tries at most N columns. `--look-all` draws the
look for refused pages too (`…-refused.png`).
INTERLEAVED (2026-11-15 23:5x, Ezri on Tutmonda Jarlibro 1904 PDF 230-232; the editor): `--keep-listed`, with
`--lists` and a `--list` only, keeps a page whose columns a reader has seen read interleaved (no long lines before or
after, so the long-line test cannot pass) on its 5+-letter words alone (at least 0.8 of before); the record says
«kept_by». A page already holding a `.gutter.txt` needs it moved aside first (the tool never overwrites).
WRITE-SET: `<root>/<item>/page-NNNN.gutter.txt` (not --dry); --journal; --progress and its .log; --look's PNGs.
"""
import io, os, re, sys, argparse, subprocess, tempfile, shutil, importlib.util, unicodedata, statistics
import concurrent.futures as fut
# NUMPY (build debt 2026-12-14, Miles, cupel 32's UEA 1935 re-cut; built 2026-12-17, the editor to the debt review's
# step 2, CU1): the shell's python3 has no numpy, and run through cupel-detach.py (python3 or bash only) this tool died at
# its import. Run by a python without numpy, it runs itself again under PY_NUMPY, once (the environment marks it), as
# ocr-reocr-best.py's `local` does; tools/shims is put first on PATH if it is not there (the core dial, as the drivers).
PY_NUMPY = "/opt/homebrew/bin/python3.14"
try:
    import numpy  # noqa: F401
except ImportError:
    if __name__ == "__main__" and os.path.exists(PY_NUMPY) and os.environ.get("OCR_GUTTER_REEXEC") != "1":
        print(f"ocr-gutter-cut.py: {sys.executable} has no numpy; running again under {PY_NUMPY}", file=sys.stderr, flush=True)
        os.environ["OCR_GUTTER_REEXEC"] = "1"
        shims = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shims")
        if shims not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = shims + os.pathsep + os.environ.get("PATH", "")
        os.execv(PY_NUMPY, [PY_NUMPY] + sys.argv)
    raise
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cupel_progress as CP
import ocr_page_images as PI
_s = importlib.util.spec_from_file_location("reocr", os.path.join(HERE, "ocr-reocr-best.py"))
RB = importlib.util.module_from_spec(_s); _argv = sys.argv; sys.argv = [_argv[0]]; _s.loader.exec_module(RB); sys.argv = _argv
Image.MAX_IMAGE_PIXELS = None
DEEP = 0.5


def otsu(g):
    h = np.bincount(g.ravel(), minlength=256).astype(float); p = h / h.sum()
    w = np.cumsum(p); mu = np.cumsum(p * np.arange(256)); mt = mu[-1]
    s = (mt * w - mu) ** 2 / (w * (1 - w) + 1e-12); return int(np.nanargmax(s))


def page_box(g):
    col = np.median(g, axis=0); row = np.median(g, axis=1)
    thr = (np.percentile(g, 95) + np.percentile(g, 5)) / 2
    xs = np.where(col > thr)[0]; ys = np.where(row > thr)[0]
    if not len(xs) or not len(ys): return 0, g.shape[1] - 1, 0, g.shape[0] - 1
    return xs.min(), xs.max(), ys.min(), ys.max()


def profile(p, mult):
    # Otsu on the middle 80% of the paper only (2026-10-27, Internacia Scienca Revuo 1904: on the whole frame the black
    # border drew the threshold to 211, and the orange paper came out as ink, 28% of every row); the column profile is the
    # median of eight horizontal slices, so that a heading set across the gutter in one slice does not fill it
    # and then not Otsu at all: the Revuo's pure-white patches drew Otsu's split between paper and white (217, the paper's
    # median 185); ink is what is darker than the paper's median by more than half the way to its darkest 1% (40% of the
    # way for faint print, the second try)
    H, W = p.shape; c = p[int(.1 * H):int(.9 * H), int(.1 * W):int(.9 * W)]
    med, dark = np.median(c), np.percentile(c, 1)
    ink = p < med - (0.5 if mult < 1 else 0.4) * (med - dark); rows = ink.mean(axis=1) > 0.02; a = ink[rows]
    k = max(9, W // 150)
    if len(a) < 16: return ink, np.zeros(W)
    sl = [np.convolve(ink[r].mean(axis=0), np.ones(k) / k, "same") for r in np.array_split(np.where(rows)[0], 8)]
    return ink, np.median(np.array(sl), axis=0)


KS = (4, 3, 2)          # the column counts tried, most first; --max-columns caps them
LISTS = False           # --lists: the keep test by long lines, for name lists (see main)
LOOK_ALL = False        # --look-all: a look image for every page cut, kept or not
KEEP_LISTED = False     # --keep-listed: with --lists and --list, keep a cut without the long-line test (seen interleaved)
RECUT = False           # --recut: the running-band test on each column band (CU27b, below)
CONV = {}               # --recut: (item, page) → the conversion reading (page-NNNN.txt), the split words' «before»


SPLIT_MAX = 1   # more split words than this and the cut is refused (2026-12-14)


def split_words(before, after):
    """THE SPLIT-WORD VETO (2026-12-14 23:2x, Ezri on cupel 32's UEA 1935 PDF 58, 39, 63; the editor): on single-column pages of long lines (the yearbooks' delegate lists) the cut found a false gutter and read
    each line in two, «D : Salomono Guterman, Sze» and, eleven lines later, «roka 47.»; the share and word-count tests
    passed it. A SPLIT WORD is a word of 6+ letters of the page's reading before that the cut's reading lacks whole but
    holds as the last token of one line and the first token of another (both parts 2+ letters). Measured over cupel 32's
    628 gutter pages: 0 on 429, 1 on 82, 2 or more on 117 (sources/cupel-batch-32/GUTTER-SPLIT-WORDS-2026-12-14.tsv);
    a true column cut splits none, a chance match makes at most one."""
    tok = re.compile(r"[^\W\d_]+", re.UNICODE)
    ends, starts = set(), set()
    for l in after.splitlines():
        w = tok.findall(l)
        if w:
            ends.add(w[-1].lower()); starts.add(w[0].lower())
    six = lambda s: set(x.lower() for x in re.findall(r"[^\W\d_]{6,}", s))
    out = []
    for w in six(before) - six(after):
        if any(w[:i] in ends and w[i:] in starts for i in range(2, len(w) - 1)):
            out.append(w)
    return sorted(out)


def long_share(t):
    """the share of a reading's lines over 62 characters: a two-column list read across holds most of them (Ezri's
    measure, dowse/tutmonda-jarlibro-esperantista/UNCUT-PAGES-2026-11-15.tsv, «over 30% of the lines over 62 characters»)"""
    ls = [l for l in t.splitlines() if l.strip()]
    return (sum(1 for l in ls if len(l.strip()) > 62) / len(ls)) if ls else 0.0


def find(g, ks=None, tolf=0.08):
    ks = KS if ks is None else tuple(k for k in ks if k in KS)
    """(k, cuts in page x, ink matrix of the paper, paper box) for a grey page array"""
    x0, x1, y0, y1 = page_box(g); p = g[y0:y1, x0:x1]
    if min(p.shape) < 50: return 1, [], None, (x0, x1, y0, y1)   # a degenerate paper box (cupel19b 2026-10-29, failure map R80)
    ink, sm = profile(p, 0.85); W = len(sm)
    if W < 50: return 1, [], None, (x0, x1, y0, y1)
    if np.median(sm[int(.15 * W):int(.85 * W)]) < 0.04:
        ink, sm = profile(p, 1.0)
    edge = np.where(sm > 0.5)[0]; sm = sm.copy()
    le = edge[edge < 0.15 * W]; re_ = edge[edge > 0.85 * W]
    if len(le): sm[:le.max() + 1] = 0
    if len(re_): sm[re_.min():] = 0
    if sm.sum() <= 0: return 1, [], ink, (x0, x1, y0, y1)
    mass = np.cumsum(sm) / sm.sum(); lo = int(np.searchsorted(mass, 0.02)); hi = int(np.searchsorted(mass, 0.98))
    med = np.median(sm[lo:hi]) if hi > lo else 0; B = hi - lo; tol = int(tolf * B)
    if med <= 0 or B < 100: return 1, [], ink, (x0, x1, y0, y1)
    for k in ks:
        cuts = []
        for s in range(1, k):
            e = lo + s * B // k; a_, b_ = max(lo, e - tol), min(hi, e + tol)
            c = int(np.argmin(sm[a_:b_])) + a_
            if sm[c] >= DEEP * med: break
            cuts.append((c, round(float(sm[c] / med), 3)))
        else:
            return k, cuts, ink, (x0, x1, y0, y1)
    return 1, [], ink, (x0, x1, y0, y1)


def find_turned(img):
    """the page as found, or turned by up to 1.5° where no gutter is found unturned"""
    g = np.asarray(img).astype(np.uint8); k, cuts, ink, box = find(g)
    if k > 1: return 0.0, img, k, cuts, ink, box
    best = None
    for ang in (-1.5, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0, 1.5):
        im2 = img.rotate(ang, fillcolor=255, resample=Image.BILINEAR)
        k2, c2, ink2, box2 = find(np.asarray(im2).astype(np.uint8), ks=(3, 2), tolf=0.12)
        if k2 > 1 and (best is None or max(v for _, v in c2) < best[0]):
            best = (max(v for _, v in c2), ang, im2, k2, c2, ink2, box2)
    return (best[1], best[2], best[3], best[4], best[5], best[6]) if best else (0.0, img, 1, [], ink, box)


def rule_columns(ink, cuts, W, s):
    """COLUMN RULES (2026-11-16, the PRESENCE ONLY review, Przegląd Tygodniowy 1897 no. 9; the editor):
    columns divided by a printed vertical rule have ink at every cut, so every slice «crossed» and a page of four plain
    columns (PDF 8) was read as one full-width band. The rules there are faint (ink in about 0.28 of the rows of print,
    the text columns beside them 0.20), so a share threshold cannot find them; their shape does: in a slice of print, near
    the cut, a run of ink at most RULE_W px wide with RULE_FLANK px or more of clear paper on both sides (PDF 8: «......##......»).
    The rule drifts by a few px down a slightly skewed page, so it is not sought at one x: a cut HAS a rule where that
    pattern is found, anywhere within ±s, in at least half the slices of print. At such a cut the gap test reads the
    narrow run as paper (`clear_run`). A heading set across the gutter makes the pattern in a slice or two, never in half.
    Returns the set of the cuts (their x) that have a rule."""
    rows = ink.mean(axis=1) > 0.02; H = len(rows); wh = max(6, H // 100)
    sl = [(i, min(H, i + wh)) for i in range(0, H, wh) if rows[i:i + wh].any()]
    out = set()
    if len(sl) < 8: return out
    for c, _ in cuts:
        lo, hi = max(0, c - s), min(ink.shape[1], c + s)
        hits = sum(1 for a, b in sl if has_rule(ink[a:b, lo:hi].any(axis=0)))
        if hits >= 0.5 * len(sl): out.add(c)
    return out


RULE_W, RULE_FLANK = 3, 3


def _runs(col):
    """[(value, start, end)] of a boolean row"""
    out = []; x = 0; L = len(col)
    while x < L:
        y = x
        while y < L and col[y] == col[x]: y += 1
        out.append((bool(col[x]), x, y)); x = y
    return out


def has_rule(col):
    r = _runs(col)
    return any(v and e - s_ <= RULE_W and 0 < i < len(r) - 1 and r[i - 1][2] - r[i - 1][1] >= RULE_FLANK
               and r[i + 1][2] - r[i + 1][1] >= RULE_FLANK for i, (v, s_, e) in enumerate(r))


def clear_run(col, rule):
    """the longest run of paper in a slice's columns; where the cut has a rule, a rule-shaped run of ink counts as paper"""
    if rule:
        r = _runs(col); col = col.copy()
        for i, (v, s_, e) in enumerate(r):
            if v and e - s_ <= RULE_W and 0 < i < len(r) - 1 and r[i - 1][2] - r[i - 1][1] >= RULE_FLANK \
                    and r[i + 1][2] - r[i + 1][1] >= RULE_FLANK:
                col[s_:e] = False
    return max((e - s_ for v, s_, e in _runs(col) if not v), default=0)


def bands(ink, cuts, W):
    """[(y0, y1, «F» or «C»)] in paper rows: lines of print, crossing the gutter or not"""
    rows = ink.mean(axis=1) > 0.02                         # a row of print, not the speckle of a grey ground
    H = len(rows)
    # SLICES, not lines (2026-10-27, Revuo PDF 84, 356, 404 read across: at 125 ppi the space between lines is 2–3 rows,
    # so «lines» ran together into blocks, and one heading in a block crossing the gutter made the whole block full-width):
    # the page in slices of about 1% of its height; a slice with no print takes its neighbours' kind (below)
    wh = max(6, H // 100)
    lines = [(i, min(H, i + wh)) for i in range(0, H, wh) if rows[i:i + wh].any()]
    # a line is in columns where, within 3% of the width of each cut, it has a clear vertical gap at least W/120 wide
    # (2026-10-27, Revuo PDF 264: a lower section's gutter a few pixels off the page's cut, and its left lines running
    # near it, had made every line «crossing» against a fixed ± band around the cut)
    s, g = max(4, W * 3 // 100), max(4, W // 120); out = []
    ruled = rule_columns(ink, cuts, W, s)
    def gap_near(a, b, c):
        return clear_run(ink[a:b, max(0, c - s):c + s].any(axis=0), c in ruled) >= g
    for a, b in lines:
        cross = not all(gap_near(a, b, c) for c, _ in cuts)
        out.append([a, b, "F" if cross else "C"])
    # a column band of one line is read whole
    for n in range(len(out)):
        if out[n][2] == "C" and (n == 0 or out[n - 1][2] == "F") and (n + 1 == len(out) or out[n + 1][2] == "F"):
            out[n][2] = "F"
    merged = []
    for a, b, t in out:
        if merged and merged[-1][2] == t: merged[-1][1] = b
        else: merged.append([a, b, t])
    for n in range(1, len(merged)):                       # split half-way between bands
        mid = (merged[n - 1][1] + merged[n][0]) // 2; merged[n - 1][1] = mid; merged[n][0] = mid
    if merged: merged[0][0] = 0; merged[-1][1] = H
    return merged


def band_cuts(ink, cuts, a, b, W):
    """each cut moved to the clearest column of this band's own ink within 3% of the width (its own gutter)"""
    s = max(4, W * 3 // 100); prof = ink[a:b].sum(axis=0); out = []
    for c, _ in cuts:
        lo, hi = max(1, c - s), min(W - 1, c + s); seg = prof[lo:hi]
        z = np.where(seg == seg.min())[0]                          # the middle of the clearest run
        out.append(int(lo + (z[0] + z[-1]) // 2) if len(z) else c)
    return out


# THE RUNNING-BAND TEST AND THE RE-CUT (CU27b of the build-debt review of 2026-12-17; Miles, the editor 23:1x ordered the pages to
# be cut again, since the aim is to repair faults and a mostly correct result is not a complete one). The look at 134 of the corpus's gutter readings that the split-word test
# flagged (ocr/runs/GUTTER-LOOK-2026-12-17-cu27b.tsv): 45 one-column pages cut through, 21 pages in columns cut inside a
# column (two cuts for one gutter, a cut along a picture's edge running on inside the column above and below it), 58 mixed
# (columns cut right, a masthead, a title, a last stanza or a notice across the page cut through), 10 false flags. The
# test, on the page as the conversion read it (Tesseract's psm 3 words, its own lines): a COLUMN BAND RUNS where a word
# lies across its cut on 3 lines in 10, or its lines cross the cut with a gap under 1.5 of their own word gaps (on the 20
# judged pages and then on the 134: of 72 flagged at a high share, 68 wrong). --recut: a band that runs is searched for its
# own gutters (find() on the band alone) and cut there if the band then runs no more; else read whole, as a full-width band
def page_lines(img, lang):
    """[[(x0, x1, y_centre)] of a line's words, left to right] of the whole page, in the image's pixels"""
    up = 2 if img.width < 1500 else 1
    im = img.resize((img.width * up, img.height * up), Image.LANCZOS) if up > 1 else img
    b = io.BytesIO(); im.save(b, format="PNG")
    out = subprocess.run(["tesseract", "stdin", "-", "-l", lang, "--psm", "3", "tsv"], input=b.getvalue(),
                         capture_output=True).stdout.decode("utf-8", "replace")
    lines = {}
    for r in out.splitlines()[1:]:
        f = r.split("\t")
        if len(f) < 12 or f[0] != "5" or not f[11].strip() or float(f[10]) < 0: continue
        l, t, w, h = (int(x) / up for x in f[6:10])
        lines.setdefault((f[2], f[3], f[4]), []).append((l, l + w, t + h / 2))
    return [sorted(v) for v in lines.values() if len(v) >= 2]


def band_runs(lines, xs):
    """True where the band's lines run across the cuts XS (page x), False where not, None with under 3 lines of 2+ words"""
    if len(lines) < 3: return None
    st = small = 0; ratios = []
    for l in lines:
        for c in xs:
            if any(a < c < b for a, b, _ in l): st += 1; break
            left = [w for w in l if w[1] <= c]; right = [w for w in l if w[0] >= c]
            if left and right:
                g = right[0][0] - left[-1][1]; gaps = [l[i + 1][0] - l[i][1] for i in range(len(l) - 1)]
                others = [x for x in gaps if x != g] or [g]; r = g / max(1.0, statistics.median(others))
                ratios.append(r); small += r < 3; break
    n = len(lines); med = statistics.median(ratios) if ratios else None
    return st / n >= 0.3 or ((st + small) / n >= 0.5 and (med is None or med < 1.5))


# THE RE-FIND (CU27c, 2026-12-18; Miles, the editor 00:5x, 10:1x told Miles on 2026-12-18, about 10:1x, to take the work up again): --recut
# does not mend a page cut in the wrong place (the run of 2026-12-17: on all 20 pages judged WRONG CUT no band got cuts of its
# own, the old cuts still under 22-95% of each page). On a list's page the ink profile is low wherever the shorter entries end
# (a ragged right edge inside each column), so find() took four columns where there are two (Tutmonda Jarlibro 1904 PDF 113:
# cuts at 320, 390 and 708 of 886, the gutter at about 400). --refind finds the gutters from the page's words instead: a
# gutter is a run of x, inside the text, that the words of at most REFIND_MAX of the lines lie across, with words on both
# sides (0.15 of the words' mass or more each side, so that four columns pass); the old cuts are discarded, and the page is
# cut there (bands and the running-band test as before).
REFIND = False
REFIND_MAX = 0.08


def word_gutters(L, x0, W):
    """[(c, share)] in paper x: the centres of the runs of x that at most REFIND_MAX of the lines' words lie across, with
    0.15 of the words' mass or more on each side; [] where there are none (one column) or under 8 lines"""
    if len(L) < 8: return []
    cov = np.zeros(W); mass = np.zeros(W)
    for l in L:
        m = np.zeros(W, bool)
        for a, b, _ in l:
            a, b = int(max(0, a - x0)), int(min(W, b - x0))
            if b > a: m[a:b] = True; mass[a:b] += 1
        cov += m
    share = cov / len(L); cm = np.cumsum(mass) / max(1.0, mass.sum())
    lo, hi = int(.1 * W), int(.9 * W); low = share <= REFIND_MAX
    out = []; x = lo; minw = max(4, W // 150)
    while x < hi:
        if not low[x]: x += 1; continue
        y = x
        while y < hi and low[y]: y += 1
        c = (x + y) // 2
        if y - x >= minw and cm[c] >= 0.15 and 1 - cm[c] >= 0.15:
            out.append((c, round(float(share[x:y].min()), 3)))
        x = y
    # two runs closer than a tenth of the width are one gutter (a narrow heading across it splits the run)
    merged = []
    for c, s in out:
        if merged and c - merged[-1][0] < W // 10: merged[-1] = ((merged[-1][0] + c) // 2, min(s, merged[-1][1]))
        else: merged.append((c, s))
    return merged[:3]


# THE RE-ORDER (DO10, 2026-12-18 11:2x; Miles, the editor): nine of the Tutmonda Jarlibro's
# members' pages (1904 PDF 143, 167, 223, 233; 1905 PDF 101, 207; 1906 PDF 119; 1907 PDF 74, 102) have no gutter reading, the
# conversion read them across both columns («Belgrad. Ŝabac.», «Johannesburg. Whiteside A. F., …»), and 138 of their members
# were held for no town. Cut with --lists the country headings set across the page came out in halves («SERB» … «BUJO»);
# cut in bands they came out garbled (a bold heading read alone, «TLAMNMUV»). --reorder (with --lists): the gutter from the
# words of the whole page (Tesseract psm 3, word_gutters); a line with a word across the gutter is a heading across the page,
# its text kept as the whole page read it; between two headings, the left column's crop, then the right column's (psm 4,
# --lists' pad), as --lists reads a page.
REORDER = False


def reorder_bands(img, lang, x0, W):
    """([(top, bottom, text)] of the lines across the gutter, the gutter in page x) from the psm 3 words of the whole page;
    (None, None) without one gutter. The headings' text is kept from here (whole, as the page read them); the columns between
    them are read from their crops (the first try, 11:2x, put the psm 3 words themselves in order: the margin's ticks
    garbled the names at the columns' edges, 1905 PDF 101 «K re 4 niniariäno», 220 → 142 words, refused)"""
    up = 2 if img.width < 1500 else 1
    im = img.resize((img.width * up, img.height * up), Image.LANCZOS) if up > 1 else img
    b = io.BytesIO(); im.save(b, format="PNG")
    out = subprocess.run(["tesseract", "stdin", "-", "-l", lang, "--psm", "3", "tsv"], input=b.getvalue(),
                         capture_output=True).stdout.decode("utf-8", "replace")
    L = {}
    for r in out.splitlines()[1:]:
        f = r.split("\t")
        if len(f) < 12 or f[0] != "5" or not f[11].strip() or float(f[10]) < 0: continue
        l, t, w, h = (int(x) / up for x in f[6:10])
        L.setdefault((int(f[2]), int(f[3]), int(f[4])), []).append((l, l + w, t, t + h, f[11]))
    lines = [sorted(v) for v in L.values()]
    wg = word_gutters([[(a, b_, (t + bt) / 2) for a, b_, t, bt, _ in l] for l in lines if len(l) >= 2], x0, W)
    if len(wg) != 1: return None, None
    c = x0 + wg[0][0]
    # a heading: a line with a word across the gutter; and every line on the page's top row of print, the running head
    # («ĈILIO — DANUJO 75», its gap at the gutter, read by Tesseract as two lines: in halves its «DANUJO 75» stood over
    # Bulgaria's last members, 1905 PDF 101). (Not a narrow gap at the gutter: an entry running up to the gutter has one,
    # «… Esperantista libro Vubel (Plevenski …», the try of 11:4x)
    if not lines: return None, None
    first = min(lines, key=lambda l: min(w[2] for w in l)); ft, fb = min(w[2] for w in first), max(w[3] for w in first)
    def across(l):
        if any(a < c < b_ for a, b_, _, _, _ in l): return True
        mid = (min(w[2] for w in l) + max(w[3] for w in l)) / 2
        return ft <= mid <= fb
    heads = sorted((min(w[2] for w in l), max(w[3] for w in l), " ".join(w[4] for w in l)) for l in lines if across(l))
    # two lines of one row (the running head in two) are one heading, left to right
    merged = []
    for h in heads:
        if merged and h[0] < merged[-1][1] and merged[-1][0] == ft:
            merged[-1] = (merged[-1][0], max(merged[-1][1], h[1]), merged[-1][2] + " " + h[2])
        else: merged.append(h)
    heads = merged
    return heads, c


def recut_bands(img, ink, cuts, bs, x0, y0, W, lang):
    """the bands with each running column band re-cut at its own gutters or made full-width; and a note per change"""
    L = page_lines(img, lang); g = np.asarray(img).astype(np.uint8); out, notes = [], []
    for band in bs:
        a, b, t = band[:3]
        if t != "C": out.append(band); continue
        Lb = [l for l in L if y0 + a <= sorted(w[2] for w in l)[len(l) // 2] < y0 + b]
        own = band_cuts(ink, cuts, a, b, W); xs = [x0 + c for c in own]
        r = band_runs(Lb, xs)
        # a band of one or two lines (a heading, a line of a page otherwise read whole) runs where a word lies across its cut
        # (the dry run of 23:1x: two lines of Brüggemann's one-column page 97 left cut between the bands read whole)
        if r is None: r = any(any(w0 < c < w1 for w0, w1, _ in l) for l in Lb for c in xs)
        if not r: out.append(band); continue
        # its own gutters only for a band of 5 lines or more: a masthead's band was cut between its words («Internacia |
        # Bulteno», the dry run of 23:1x)
        k2, c2, _i, (bx0, _bx1, _by0, _by1) = find(g[y0 + a:y0 + b, x0:x0 + W]) if len(Lb) >= 5 else (1, [], None, (0, 0, 0, 0))
        cand = [bx0 + c for c, _ in c2] if k2 > 1 else []
        if cand and band_runs(Lb, [x0 + c for c in cand]) is False:
            out.append((a, b, "C", cand)); notes.append(f"{int(a)}-{int(b)}: {k2} columns at their own gutters")
        else:
            out.append((a, b, "F")); notes.append(f"{int(a)}-{int(b)}: read whole")
    return out, notes


# THE KEEP TEST'S LANGUAGE (2026-11-16, the PRESENCE ONLY review, Przegląd Tygodniowy 1897 no. 9; the editor asked for the tools
# to be repaired): score5 knows German, English, Italian, French, Dutch and Esperanto only, so a Polish page scored 0.13 before and
# after its cut and could not be judged. Where --lang leads with another language that ocr-second-model.py has a word test
# for, a page is scored by the share of its 5+-letter words known to that language or to Esperanto (the test relang uses:
# ocr-second-model's lexicons, Hunspell-judged where the language is agglutinative); otherwise score5, as before.
SCORE5_LANGS = {"deu", "eng", "ita", "fra", "nld", "epo", "frk"}
_LEAD = {}


def lead_code(lang):
    return next((c for c in lang.split("+") if c not in ("epo", "osd", "equ")), "epo")


def lead_score(lang):
    code = lead_code(lang)
    if code in SCORE5_LANGS: return RB.score5
    if code not in _LEAD:
        _s2 = importlib.util.spec_from_file_location("sm", os.path.join(HERE, "ocr-second-model.py"))
        SM = importlib.util.module_from_spec(_s2); _a = sys.argv; sys.argv = [_a[0]]; _s2.loader.exec_module(SM); sys.argv = _a
        if code not in SM.TESS:
            _LEAD[code] = None
        else:
            is_eo, is_2 = SM.lexicons("esperanto", code)
            def sc(t, is_eo=is_eo, is_2=is_2):
                ws = [w for w in re.findall(r"[^\W\d_]{5,}", t)]
                return ((sum(1 for w in ws if is_2(w) or is_eo(w)) / len(ws)) if ws else None), len(ws)
            _LEAD[code] = sc
    return _LEAD[code] or RB.score5


def tess(img, psm, lang, work, name, up=1):
    # the crop on tesseract's standard input (inside the sandbox its image library cannot open a file in the temp folder);
    # enlarged where the scan is small, and framed in its own paper's grey: tesseract drops letters at a crop's edge, and a
    # WHITE frame round a grey paper made it read the paper as print («Empty page!!», 2026-10-27, Revuo 1904 PDF 107)
    import io
    from PIL import ImageOps
    # an empty crop (no width or height) is read as no text (2026-12-11, R172: degenkamp-esperanto-60-jara-1947 PDF 5, 4 of its
    # 21 crops empty; the median of nothing is NaN, and the run ended on it; the editor)
    if img.width < 2 or img.height < 2: return ""
    if up > 1: img = img.resize((img.width * up, img.height * up), Image.LANCZOS)
    img = ImageOps.expand(img, border=20 * up, fill=int(np.median(np.asarray(img))))
    b = io.BytesIO(); img.save(b, format="PNG")
    return subprocess.run(["tesseract", "stdin", "-", "-l", lang, "--psm", str(psm)], input=b.getvalue(),
                          capture_output=True).stdout.decode("utf-8", "replace")


def cut_page(job):
    root, item, pdf, n, cur, lang, look = job
    work = tempfile.mkdtemp(prefix="gutter-")
    try:
        # the image the CONVERSION read (tools/ocr_page_images.py: one stored image extracted byte for byte, else the page
        # rendered at the document's native ppi): Internacia Scienca Revuo 1904's stored scans are 125 ppi, and the same
        # page rendered at 400 dpi read 5 words with tesseract (2026-10-27)
        im_path = PI.page_images(pdf, work, jobs=1, pages=[n]).get(n)
        if not im_path or not os.path.exists(im_path):
            return item, n, "", {"page": n, "k": 0, "kept": False, "why": "no image"}
        img = Image.open(im_path).convert("L")
        ang, img, k, cuts, ink, (x0, x1, y0, y1) = find_turned(img)
        rec = {"page": n, "k": k, "turn": ang, "cuts": [int(x0 + c) for c, _ in cuts], "depth": [v for _, v in cuts]}
        if k < 2 and not (REFIND and ink is not None):
            rec["kept"] = False; rec["why"] = "one column"; return item, n, "", rec
        W = x1 - x0
        if REORDER:
            heads, c = reorder_bands(img, lang, x0, W)
            if heads is None:
                rec["kept"] = False; rec["why"] = "re-order: not one gutter in the words"; return item, n, "", rec
            k = 2; cuts = [(int(c - x0), 0.0)]; rec.update({"k": 2, "cuts": [int(c)], "depth": [], "reorder": len(heads)})
            parts, bs, top = [], [], y0; up = 2 if img.width < 1500 else 1; pad = int(0.012 * W)
            for i, (ht, hb, htxt) in enumerate(heads + [(y1, y1, None)]):
                if ht - top > 8:          # the columns between two headings, each read from its crop
                    bs.append((int(top - y0), int(ht - y0), "C"))
                    for j, (ca, cb) in enumerate(((x0, c + pad), (c - pad, x1))):
                        parts.append(tess(img.crop((int(ca), int(top), int(cb), int(ht))), 4, lang, work, f"r{i}c{j}", up))
                if htxt: parts.append(htxt); bs.append((int(ht - y0), int(hb - y0), "F"))
                top = max(top, hb)
            rec["bands"] = bs
            t = "\n".join(s_.strip("\n") for s_ in parts if s_.strip()) + "\n"
        else:
            if REFIND:
                wg = word_gutters(page_lines(img, lang), x0, W)
                rec["refind"] = {"old": rec["cuts"], "new": [int(x0 + c) for c, _ in wg], "share": [s for _, s in wg]}
                if not wg:
                    rec["kept"] = False; rec["why"] = "re-find: no gutter in the words"; return item, n, "", rec
                cuts = wg; k = len(wg) + 1; rec["k"] = k; rec["cuts"] = rec["refind"]["new"]; rec["depth"] = rec["refind"]["share"]
            bs = bands(ink, cuts, W)
            if LISTS and bs:
                # a list read as ONE column band, top to bottom, each column whole (2026-11-15, Ezri's RECUT-LOSSES: on the
                # members' pages an entry running up to the gutter made its slice «cross», so full-width bands were read across
                # both columns, and the half-way splits between bands cut the lines at their edges: «Beauchemin A. P.,
                # stenografo» lost on 1905 PDF 211, 1904 PDF 92 and 98 short); at the cost of a heading set across the page
                # being read in two halves
                bs = [(bs[0][0], bs[-1][1], "C")]
            if RECUT:
                bs, notes = recut_bands(img, ink, cuts, bs, x0, y0, W, lang)
                rec["recut"] = notes
                if all(band[2] == "F" for band in bs): rec["recut_whole"] = True
            rec["bands"] = [(int(band[0]), int(band[1]), band[2]) for band in bs]
            parts = []; up = 2 if img.width < 1500 else 1             # a small scan (the Revuo 1904: 812 px) read at twice its size
            for i, band in enumerate(bs):
                a, b, t = band[:3]; own = band[3] if len(band) > 3 else None
                ya, yb = y0 + a, y0 + b
                if t == "F":
                    parts.append(tess(img.crop((x0, ya, x1, yb)), 6, lang, work, f"b{i}", up))
                else:
                    xs = [0] + (own or band_cuts(ink, cuts, a, b, W)) + [W]
                    # --lists: each column cropped a little past its cut on both sides (1.2% of the block's width), so an entry
                    # running into the gutter keeps its last letters (2026-11-15, the second re-cut of Ezri's pages: «Perrody»
                    # → «Perrod», «Cambro» → «Camb» at the left column's edge); a stray letter of the next column may come in
                    pad = int(0.012 * W) if LISTS else 0
                    for j in range(len(xs) - 1):
                        parts.append(tess(img.crop((x0 + max(0, xs[j] - pad), ya, x0 + min(W, xs[j + 1] + pad), yb)), 4, lang, work, f"b{i}c{j}", up))
            t = "\n".join(s.strip("\n") for s in parts if s.strip()) + "\n"
        sc = lead_score(lang)
        (s0, w0), (s1, w1) = sc(cur), sc(t)
        rec.update({"share5_old": s0, "share5_new": s1, "words5_old": w0, "words5_new": w1})
        if sc is not RB.score5: rec["scored_by"] = lead_code(lang)
        # kept where no worse, as the other C7c re-reads; and where it holds half as many 5+-letter words again and half of
        # them known (2026-10-27, Revuo 1904 PDF 424 and 429, 146 → 392 and 33 → 372 such words, refused on the first rule:
        # the share of a reading that short says nothing)
        rec["kept"] = bool(s1 is not None and ((s0 is None or s1 >= s0 - 0.02) and w1 >= 0.8 * w0
                                                or w1 >= 1.5 * w0 and s1 >= 0.5))
        if LISTS:
            # --lists (2026-11-15, Ezri's 22 Tutmonda Jarlibro members' pages, the editor): a list of names and towns
            # scores no better on the known-word share when its columns are separated (the names are in no lexicon), so
            # 20 of the 22 were refused; here the test is the structure: the long lines gone (under 15% and fewer than
            # before), and the 5+-letter words held (at least 0.8 of before)
            lo_, ln_ = long_share(cur), long_share(t)
            rec.update({"long_old": round(lo_, 3), "long_new": round(ln_, 3)})
            rec["kept"] = bool(ln_ < 0.15 and ln_ < lo_ and w0 and w1 >= 0.8 * w0)
            # --keep-listed (2026-11-15 23:5x, Ezri 22:50 on Tutmonda Jarlibro 1904 PDF 230-232, the editor): a page a
            # reader has SEEN read interleaved (the columns alternating, line by line or block by block) has no long lines
            # before or after, so «fewer than before» cannot pass; listed by hand, it is kept on the words alone
            if KEEP_LISTED and not rec["kept"] and ln_ < 0.15 and w0 and w1 >= 0.8 * w0:
                rec["kept"], rec["kept_by"] = True, "listed (seen interleaved)"
        # --recut: CUR is the page's old gutter reading, which the re-cut replaces (main); the split words are counted against
        # the conversion reading, and the re-cut kept where it splits none past the floor or fewer than the old (CU27b)
        conv = CONV.get((item, n))
        sw = split_words(conv if conv is not None else cur, t)
        if conv is not None:
            osw = split_words(conv, cur); rec["split_words_old"] = len(osw)
        if sw:
            rec["split_words"] = sw[:12]
        if conv is not None:
            # the re-cut's keep test: fewer split words than the old gutter reading (or none past the floor), and its
            # 5+-letter words at least 0.9 of the old; the known-word share not asked (the third dry run of 23:2x: Pola
            # Esperantisto 1908 PDF 162, its last stanza now read whole, split words 2 → 0, words 87 → 92, refused on the
            # share; the masthead read whole lowers it on most pages)
            # a tie is kept: no more split words than the old reading or none past the floor, and 0.9 of its words.
            # --refind (CU27c): the old cuts judged wrong by eye and the new ones the words' own gutter (the dry run of
            # 2026-12-18 10:2x: all 18 cuts in the gutter on the look, 6 refused on ties such as «split words 0 → 0, words5
            # 231 → 231»). Plain --recut too since 2026-12-18 13:4x (the build debt of CU27b, the editor):
            # the pages it takes are judged wrong by eye, and 17 of its run were refused on ties («split words 2 → 2»);
            # before, a tie was kept only under SPLIT_MAX on both sides and with more words
            rec["kept"] = bool(w0 and w1 >= 0.9 * w0 and (len(sw) <= len(osw) or len(sw) <= SPLIT_MAX))
            if not rec["kept"]: rec["why"] = f"re-cut no better: split words {len(osw)} → {len(sw)}, words5 {w0} → {w1}"
        elif rec["kept"] and len(sw) > SPLIT_MAX:
            rec["kept"] = False; rec["why"] = f"cuts running lines: {len(sw)} split words"
        if look and (rec["kept"] or LOOK_ALL):
            im = img.convert("RGB"); dr = ImageDraw.Draw(im)
            for band in bs:
                if band[2] == "F": dr.rectangle([x0, y0 + band[0], x1, y0 + band[1]], outline="blue", width=8)
            for band in bs:
                if band[2] != "C": continue
                for c in (band[3] if len(band) > 3 else [c for c, _ in cuts]):
                    dr.line([(x0 + c, y0 + band[0]), (x0 + c, y0 + band[1])], fill="red", width=10)
            im.thumbnail((900, 1300)); im.save(os.path.join(look, f"{item}-p{n:04d}{'' if rec['kept'] else '-refused'}.png"))
        return item, n, t, rec
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root"); ap.add_argument("--pdfs", required=True); ap.add_argument("--list")
    # --items (2026-10-28, cupel19a's G5 failure on Germana-Aŭstria Esperantisto, two German columns read across): every
    # base page of the named items, instead of a --list of item⇥page rows; only pages found in columns are written
    ap.add_argument("--items", action="append", default=[], help="an item whose every page is tried (repeatable)")
    ap.add_argument("--items-file", help="a JSON list of items (a batch's columns-items.json), each item's every page tried")
    ap.add_argument("--lang", required=True); ap.add_argument("--journal", required=True); ap.add_argument("--progress", required=True)
    ap.add_argument("--jobs", type=int, default=7); ap.add_argument("--chunk", type=int, default=50)
    ap.add_argument("--dry", action="store_true"); ap.add_argument("--look")
    # 2026-11-15 (Ezri's 22 members' pages, the editor): --lists, the keep test by long lines (above, cut_page);
    # --max-columns N, at most N columns tried (a two-column list cut in four splits name from address); --look-all
    ap.add_argument("--lists", action="store_true"); ap.add_argument("--max-columns", type=int, choices=(2, 3, 4))
    ap.add_argument("--look-all", action="store_true")
    ap.add_argument("--keep-listed", action="store_true")
    ap.add_argument("--recut-old", help="with --recut: the folder the old gutter readings were moved to (DIR/<item>/page-NNNN.gutter.txt)")
    ap.add_argument("--recut", action="store_true", help="the running-band test on each column band; a band that runs is cut at its own gutters or read whole (CU27b)")
    ap.add_argument("--reorder", action="store_true", help="with --lists: the page's own psm 3 words put in column order at the word gutter, headings across the page kept whole; no crop read again (DO10)")
    ap.add_argument("--refind", action="store_true", help="with --recut: the old cuts discarded, the gutters found from the page's words (CU27c), for pages judged cut in the wrong place; with --lists, a list's pages that no cut has read (DO10)")
    a = ap.parse_args()
    global KS, LISTS, LOOK_ALL, KEEP_LISTED, RECUT, REFIND, REORDER
    LISTS, LOOK_ALL, KEEP_LISTED, RECUT, REFIND, REORDER = a.lists, a.look_all, a.keep_listed, a.recut, a.refind, a.reorder
    if REORDER and not LISTS: sys.exit("--reorder only with --lists")
    if REFIND and not (RECUT or LISTS): sys.exit("--refind only with --recut, or with --lists for a list's pages never cut (DO10, 2026-12-18)")
    if KEEP_LISTED and not (a.lists and a.list and not a.items and not a.items_file):
        sys.exit("--keep-listed only with --lists and a --list of pages seen interleaved (not --items)")
    if a.max_columns: KS = tuple(k for k in (4, 3, 2) if k <= a.max_columns)
    if a.look: os.makedirs(a.look, exist_ok=True)
    pdfn = {unicodedata.normalize("NFC", os.path.splitext(os.path.basename(l.strip()))[0]): l.strip() for l in open(a.pdfs) if l.strip()}
    jobs = []
    if a.items_file:
        import json
        a.items += [unicodedata.normalize("NFC", x) for x in json.load(open(a.items_file, encoding="utf-8"))]
    if not a.list and not a.items: sys.exit("give --list, --items or --items-file")
    rows = [l.rstrip("\n").split("\t")[:2] for l in open(a.list, encoding="utf-8") if l.strip() and not l.startswith("#")] if a.list else []
    for it in a.items:
        for f in sorted(os.listdir(os.path.join(a.root, it))):
            m = re.fullmatch(r"page-(\d+)\.txt", f)
            if m: rows.append([it, m.group(1)])
    for it, pg in rows:
        it = unicodedata.normalize("NFC", it); n = int(pg)
        base = os.path.join(a.root, it, f"page-{n:04d}")
        src = next((base + x for x in (".blocks.txt", ".cols.txt", ".reocr.txt", ".txt") if os.path.exists(base + x)), None)
        if RECUT:
            # the re-cut replaces the page's gutter reading: its keep test is against that reading (CU27b, the second dry run
            # of 23:2x: against the .cols/.txt reading, 26 mixed pages were refused and would have fallen back to a reading
            # across the columns); a page with no gutter reading is no page for --recut
            # (the tool never overwrites: the old reading is moved aside first, --recut-old DIR its folder, DIR/<item>/page-NNNN.gutter.txt)
            old = os.path.join(a.recut_old, it, f"page-{n:04d}.gutter.txt") if a.recut_old else base + ".gutter.txt"
            if not os.path.exists(old): continue
            CONV[(it, n)] = open(base + ".txt", encoding="utf-8", errors="ignore").read() if os.path.exists(base + ".txt") else ""
            src = old
        if it in pdfn and src:
            jobs.append((a.root, it, pdfn[it], n, open(src, encoding="utf-8", errors="ignore").read(), a.lang, a.look))
    J = CP.Journal(a.journal)
    todo = [j for j in jobs if (j[1], j[3]) not in J.done]
    P = CP.Progress(a.progress, "C7c.2b gutter cut", len(jobs), len(jobs) - len(todo), a.chunk)
    with fut.ThreadPoolExecutor(max_workers=a.jobs) as ex:      # threads, as ocr-reocr-best.py: the work is tesseract's
        futs = {ex.submit(cut_page, j): j for j in todo}
        for f in fut.as_completed(futs):
            # a page's exception is that page's refusal, journaled with its error, not the run's end (2026-12-11, R172)
            try:
                item, n, t, rec = f.result()
            except Exception as e:
                item, n = futs[f][1], futs[f][3]
                t, rec = "", {"page": n, "k": 0, "kept": False, "why": f"error: {type(e).__name__}: {e}"[:300]}
                print(f"page refused on an error: {item} p{n}: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            if rec.get("kept") and not a.dry:
                CP.write_new(os.path.join(a.root, item, f"page-{n:04d}.gutter.txt"), t, J.resuming)
            J.add((item, n), dict(rec, item=item)); P.tick()
    rr = J.recs
    kept = [r for r in rr if r.get("kept")]
    ks = {k: sum(1 for r in rr if r.get("k") == k) for k in (1, 2, 3, 4)}
    md = lambda key: round(statistics.median(r[key] for r in kept if r.get(key) is not None), 3) if kept else None
    line = (f"gutter{' (dry)' if a.dry else ''}: {len(rr)} pages · columns found {{1: {ks[1]}, 2: {ks[2]}, 3: {ks[3]}, 4: {ks[4]}}} · "
            f"turned {sum(1 for r in rr if r.get('turn'))} · kept {len(kept)} · median share5 {md('share5_old')} → {md('share5_new')} · "
            f"words5 {md('words5_old')} → {md('words5_new')}")
    P.finish(line); print(line)


if __name__ == "__main__":
    main()
