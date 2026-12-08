"""ocr_second_scripts — which pages carry blocks of a second script read on their own (import, not run).

    import ocr_second_scripts as SS
    SS.pages(item_dir)            # {page: {"kat", "hye", "jpn"}}: the blocks found by ocr-kat-hye.py and ocr-jpn.py
    SS.jpn_share(item_dir, page)  # the Japanese blocks' share of the page's text-block area (0.0 if none or not read)
    SS.presence_only(item_dir)    # the pages the Esperanto-side samplers leave out: every page with Georgian or
                                  # Armenian blocks (as before), and a page whose Japanese blocks cover JPN_SHARE or more
                                  # of its text-block area

WHY (the editor 2026-11-20 10:1x, build the Japanese route before cupel24b; the measurement and the route:
`geniza/ocr/method/JAPANESE-ROUTE-MEASUREMENT-2026-11-20.md`). The Georgian and Armenian pages were found by reading
`page-NNNN.kathye.json` in each tool that needed them (the G5 sample, the ledger, the garbage filter); the Japanese pages
of *Japana Esperantisto* (`page-NNNN.jpn.json`, `tools/ocr-jpn.py`) join them here, so the tools ask one place.
JPN_SHARE: on the measured issues three pages in four carry some Japanese, most of them mixed; a page with a little
Japanese keeps its Esperanto in the samplers, a page a quarter or more Japanese does not (its Latin reading of the
Japanese sets off the small-capital signs and fills the G5 judges' extracts with junk).
"""
import glob, json, os, re

JPN_SHARE = 0.25
_PAGE = re.compile(r"page-(\d+)\.(kathye|jpn)\.json$")


def _load(f):
    try:
        return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def pages(item_dir):
    out = {}
    for f in glob.glob(os.path.join(item_dir, "page-*.kathye.json")) + glob.glob(os.path.join(item_dir, "page-*.jpn.json")):
        m = _PAGE.search(os.path.basename(f))
        if not m:
            continue
        j = _load(f); n = int(m.group(1))
        if m.group(2) == "kathye":
            s = {k for k in ("kat", "hye") if j.get(k + "_blocks")}
        else:
            s = {"jpn"} if j.get("jpn_blocks") else set()
        if s:
            out.setdefault(n, set()).update(s)
    return out


def jpn_share(item_dir, page):
    j = _load(os.path.join(item_dir, f"page-{page:04d}.jpn.json"))
    return float(j.get("jpn_area", 0.0) or 0.0)


def presence_only(item_dir):
    out = set()
    for n, s in pages(item_dir).items():
        if s & {"kat", "hye"} or ("jpn" in s and jpn_share(item_dir, n) >= JPN_SHARE):
            out.add(n)
    return out
