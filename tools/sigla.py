"""The sigla: the register (profiles/SIGLA.tsv) and the place rules (profiles/SIGLA-PLACES.tsv), read for
tools/fact-labels.py and tools/sigla-propose.py (2026-10-24; the editor).

    head(key) -> (the label's head, «AmEsp 1910.3»; the work's entry; why there is none); key may be «KEY@pdf:N»"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
SIGLA, PLACES = os.path.join(G, "profiles", "SIGLA.tsv"), os.path.join(G, "profiles", "SIGLA-PLACES.tsv")
ORD = {w: i for i, w in enumerate(["unua", "dua", "tria", "kvara", "kvina", "sesa", "sepa", "oka", "naŭa", "deka"], 1)}

def rows(path):
    lines = [l.rstrip("\n") for l in open(path, encoding="utf-8") if not l.startswith("#")]
    head = lines[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in lines[1:] if l.strip()]

# A PLACE BY PDF RANGE (Miles, 2026-11-23; the editor 13:2x: the NY label is about where the copy came from, but the pages must definitely go by printed page number, and he told them to build it): one item that binds several parts, each with its own
# paging (the NYPL volume of the Esperantista Dokumentaro, Kajeroj 18 to 31), gets its place from the PDF page as well as
# the key. A rule's pattern may end in « @pdf A-B»: it applies only to a line whose PDF page lies in A-B. The label
# still cites the printed page; the range only picks the part. A key qualified «KEY@pdf:N» (tools/fact-labels.py, for a
# work with such rules) carries the page here; a rule with no range is the fallback.
PDFRANGE = re.compile(r"^(.*?)\s+@pdf\s+(\d+)-(\d+)\s*$")
QUAL = re.compile(r"^(.*)@pdf:(\d+)$")

def rule_of(r):
    """A place row as (pattern, template, (A, B) or None)."""
    m = PDFRANGE.match(r["pattern"])
    if m: return re.compile(m.group(1)), r["template"], (int(m.group(2)), int(m.group(3)))
    return re.compile(r["pattern"]), r["template"], None

def split_key(key):
    """(the item key, its PDF page or None) of a key that may be qualified «KEY@pdf:N»."""
    m = QUAL.match(key)
    return (m.group(1), int(m.group(2))) if m else (key, None)

_S = None
def load():
    """[(match, row, [(pattern, template, range)])], every row of the register with its place rules, signed or not."""
    global _S
    if _S is None:
        pl = {}
        for r in rows(PLACES): pl.setdefault(r["siglum"], []).append(rule_of(r))
        _S = [(re.compile(r["match"]), r, pl.get(r["siglum"], [])) for r in rows(SIGLA)]
    return _S

def paged(key):
    """True where the work that takes the key has a place rule by PDF range for it."""
    for rx, _r, rules in load():
        if rx.search(key): return any((rng or t.startswith(ISSUE) or t.startswith("{number}|")) and p.search(key) for p, t, rng in rules)
    return False

def helpers(s):
    s = re.sub(r"\{int:0*(\d+)\}", r"\1", s)
    s = re.sub(r"\{ord:([^}]*)\}", lambda m: str(ORD.get(m.group(1), m.group(1))), s)
    s = re.sub(r"\{up:([^}]*)\}", lambda m: m.group(1).upper(), s)
    return re.sub(r"\{cap:([^}]*)\}", lambda m: "-".join(w.capitalize() for w in m.group(1).split("-")), s)

# THE ISSUE BY ITS MASTHEAD (2026-11-28; the editor 2026-10-27 on the labels' ANNO file numbers and 50-page pieces: he asked for confirmation that these were being ranked below the actual issues, asked whether the same preference for actual issues applied here too; 2026-11-28: approved going ahead with Rondiranto): a template
# written «{issue}|FALLBACK» gives the issue's year and month as the harvest dates the line's page by its masthead
# (harvest-facts.py issue_date(), ISSUE-DATES.tsv where the pattern fails): «1903.8», a double number «1903.8-9»; the
# FALLBACK (the file's number, the piece) only where no month is read. Such a key is qualified «KEY@pdf:N» (paged()).
ISSUE = "{issue}|"
_HF = None
def issue_label(key, pdf):
    global _HF
    if pdf is None: return None
    if _HF is None:
        import importlib.util
        s = importlib.util.spec_from_file_location("harvest_facts", os.path.join(ROOT, "tools", "harvest-facts.py"))
        _HF = importlib.util.module_from_spec(s); s.loader.exec_module(_HF)
    item = (table().get(key) or {}).get("item") or key     # the harvest dates by the item's file name (ANNO_e1v_19030058), not its key
    d = _HF.issue_date(f"- $$$ X $$$ **x** · {{x}} · {item}, PDF {pdf} · [G] · 📣 (x)")
    if not d or not d[1]: return None
    y, a, b = d
    return f"{y}.{a}" + (f"-{b}" if b and b != a else "")

# THE ISSUE BY ITS NUMBER (2026-12-03, Ezri, smelt batch 5's S5; the editor): a
# template written «{number}|…» gives a bound volume's page the number of the issue it belongs to, as the single-issue
# copies of the same journal are cited («BelgSon 1908.87» from either copy, not «1908.6», which in 1907-1909 covers two
# issues and in 1903 met the copies' «1903.5», n005 of January). The number is read off the issue-date register
# (profiles/ISSUE-DATES.tsv), whose row in force for the page names the copy it matches («the same issue as
# LaBelgaSonorilo_1908_n087_jun»); a row that names none (a dateline read by OCR) takes the one copy of its month, where
# the month has one; else the rest of the template («{issue}|…», the month).
# … AND FIRST BY THE MASTHEAD'S OWN NUMBER (2026-12-08, Miles; the build debt m14, the smelt runbook's batch 6 (a) and
# batch 9 (b)): a journal filed in pieces that are not its issues (Lingvo Internacia's 50-page pieces, Pola Esperantisto's
# ANNO files of several issues) has the printed number of each page's issue in profiles/ISSUE-NUMBERS.tsv
# (tools/issue-numbers.py, from the mastheads): «LInt 1903.12», not the piece's «1903.7». A row «?» (a number missed)
# gives none, and the template's fallback stands.
NUMBER = "{number}|"
CNAME = re.compile(r"^([A-Za-z]+)_(\d{4})_n(\d+)(?:-(\d+))?_([a-z]+)")
MON = dict(jan=1, feb=2, mar=3, apr=4, maj=5, jun=6, jul=7, aug=8, sep=9, okt=10, nov=11, dec=12)
_REG = None
_NUMS = None
def masthead_number(item, pdf):
    """«1903.12» for a page of ITEM by profiles/ISSUE-NUMBERS.tsv; «?» where its row is «?»; None where no row covers it."""
    global _NUMS
    if _NUMS is None:
        _NUMS = {}
        p = os.path.join(G, "profiles", "ISSUE-NUMBERS.tsv")
        if os.path.exists(p):
            for l in open(p, encoding="utf-8"):
                r = l.rstrip("\n").split("\t")
                if l.startswith("#") or len(r) < 4 or not r[1].isdigit(): continue
                _NUMS.setdefault(r[0], []).append((int(r[1]), r[2], r[3]))
    rs = [r for r in _NUMS.get(item, []) if r[0] <= pdf]
    if not rs: return None
    _p, y, n = max(rs, key=lambda r: r[0])
    return "?" if n == "?" else f"{y}.{n}"

def issue_number(key, pdf):
    global _REG
    if pdf is None: return None
    mn = masthead_number((table().get(key) or {}).get("item") or key, pdf)
    if mn: return None if mn == "?" else mn
    if _REG is None:
        reg, months = {}, {}
        for l in open(os.path.join(G, "profiles", "ISSUE-DATES.tsv"), encoding="utf-8"):
            r = l.rstrip("\n").split("\t")
            if l.startswith("#") or len(r) < 3 or not r[1].strip().isdigit(): continue
            reg.setdefault(r[0], []).append((int(r[1]), r[2], r[4] if len(r) > 4 else ""))
        for it in (table_items() or []):
            m = CNAME.match(it)
            if m: months.setdefault((m.group(1), int(m.group(2)), MON.get(m.group(5)[:3])), set()).add((m.group(2), m.group(3), m.group(4)))
        _REG = (reg, months)
    reg, months = _REG
    item = (table().get(key) or {}).get("item") or key
    rs = [r for r in reg.get(item, []) if r[0] <= pdf]
    if not rs: return None
    p0, date, note = max(rs, key=lambda r: r[0])
    def lab(y, n, n2): return f"{y}.{int(n)}" + (f"-{int(n2)}" if n2 else "")
    m = re.search(r"same issue as ([A-Za-z]+)_(\d{4})_n(\d+)(?:-(\d+))?_", note)
    if m: return lab(m.group(2), m.group(3), m.group(4))
    # a dateline row: (a) the next row, if it starts within three pages and is of the same month, names the issue (the
    # text check placed the issue's start a page or two after its dateline: «3 Februaro 1907» on PDF 135, n055 from 137);
    # (b) else the one copy of the month, a number filed under two months not counted (n139 «jan» and «feb», 1911)
    nx = sorted((r for r in reg.get(item, []) if p0 < r[0] <= p0 + 3), key=lambda r: r[0])
    if nx and nx[0][1].strip() == date.strip() and (m := re.search(r"same issue as ([A-Za-z]+)_(\d{4})_n(\d+)(?:-(\d+))?_", nx[0][2])):
        return lab(m.group(2), m.group(3), m.group(4))
    prefs = {mm.group(1) for _p, _d, nt in reg.get(item, []) for mm in [re.search(r"same issue as ([A-Za-z]+)_\d{4}_n", nt)] if mm}
    dm = re.match(r"(\d{4})-(\d\d)$", date.strip())
    if len(prefs) == 1 and dm:
        pf = prefs.pop()
        c = months.get((pf, int(dm.group(1)), int(dm.group(2))), set())
        twice = {x for (p_, y_, mo_), s in months.items() if p_ == pf and mo_ != int(dm.group(2)) for x in s}
        c = {x for x in c if x not in twice}
        if len(c) == 1: return lab(*next(iter(c)))
    return None

def table_items():
    """Every item of the item table (OCR-ITEM-TABLE.tsv), for the issue copies' numbers."""
    p = os.path.join(G, "OCR-ITEM-TABLE.tsv")
    if not os.path.exists(p): return []
    return [l.split("\t", 1)[0] for l in open(p, encoding="utf-8") if not l.startswith("#") and not l.startswith("item\t")]

def place(key, rules, pdf=None):
    """The place a work's rules give a key (and, for a rule by PDF range, its PDF page): (text, joined), or None where
    the work has rules and none matches. A rule is (pattern, template) or (pattern, template, range)."""
    if not rules: return ("", False)
    for rule in rules:
        rx, t = rule[0], rule[1]
        rng = rule[2] if len(rule) > 2 else None
        if rng and (pdf is None or not rng[0] <= pdf <= rng[1]): continue
        m = rx.search(key)
        if m and t.startswith(NUMBER):
            il = issue_number(key, pdf)
            if il: return (il, False)
            t = t[len(NUMBER):]
        if m and t.startswith(ISSUE):
            il = issue_label(key, pdf)
            if il: return (il, False)
            t = t[len(ISSUE):]
        if m:
            p = helpers(m.expand(t))
            return (p[1:], True) if p.startswith("~") else (p, False)
    return None

def head(key):
    key, pdf = split_key(key)
    for rx, r, rules in load():
        if not rx.search(key): continue
        if r.get("status") != "signed": return None, r.get("entry", ""), f"siglum {r['siglum']} not signed"
        p = place(key, rules, pdf)
        if p is None: return None, r.get("entry", ""), f"no place rule of {r['siglum']} matches"
        txt, joined = p
        sig, entry = r["siglum"], r.get("entry", "")
        # A SIGLUM BY PDF RANGE (2026-12-08, Miles; the editor 19:2x, the build-debt review's sigla (a): our second
        # copy of Privat's Historio, «338579940-…», binds vol. 1 (1923) and from PDF 41 vol. 2 (1927), and all its lines took
        # Priv1923): a place template «=OTHER» or «=OTHER place» gives the lines of its range another signed siglum, with
        # that siglum's entry; a rule with no range is still the fallback for the rest of the item
        if txt.startswith("="):
            sig, _, txt = txt[1:].partition(" "); joined = False
            o = next((r2 for _rx, r2, _ru in load() if r2["siglum"] == sig), None)
            if not o or o.get("status") != "signed": return None, entry, f"siglum {sig} (by PDF range) not signed"
            entry = o.get("entry", "")
        return sig + (txt if joined else (" " + txt if txt else "")), entry, ""
    return None, "", "no siglum"

# THE ONLINE LOCATION (2026-10-25, the editor
#): from the item table's «origin» (OCR-ITEM-TABLE.tsv): the URL it gives (archive.org, BitArkivo); an
# ANNO title code, as ANNO's page of that title and year; a born-digital text, its source page's address (born_digital_url). None
# where the origin records no location (the ÖNB issues the editor downloaded one by one).
_T = None
def table():
    """item key -> its row of the item table (keys NFC: the congress books' items are NFD)."""
    global _T
    if _T is None:
        import unicodedata
        _T = {}
        for r in rows(os.path.join(G, "OCR-ITEM-TABLE.tsv")):
            if r.get("key"): _T[unicodedata.normalize("NFC", r["key"].strip())] = r
    return _T

def href(u):
    """A URL as a link target: spaces, brackets and quotes percent-encoded, the rest kept (the editor, 2026-10-25, on
    Drezen 1931's temerov link; Markdown ends a link at a space or a bracket)."""
    from urllib.parse import quote
    return quote(u, safe=":/?&=%#~+@!$,;'*-._")

_WD = None
def web_downloads():
    """file stem (NFC), and its key form (lower case, «_» and «.» as «-»), -> the first URL of its note in
    sources/_WEB-DOWNLOADS.tsv (a bare «domain/path» given https://)."""
    global _WD
    if _WD is None:
        import unicodedata
        _WD = {}
        url = re.compile(r"(?:https?://|\b(?=[a-z0-9.-]+\.[a-z]{2,}/))[^\s»«,;)>\]`]+")
        for l in open(os.path.join(G, "sources", "_WEB-DOWNLOADS.tsv"), encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if len(f) < 4 or f[0] == "path": continue
            m = url.search(f[3])
            if not m: continue
            u = m.group(0).rstrip(".")
            if not u.startswith("http"): u = "https://" + u
            stem = unicodedata.normalize("NFC", os.path.splitext(os.path.basename(f[0]))[0])
            for s in (stem, re.sub(r"[_.]", "-", stem.lower())): _WD.setdefault(s, u)
    return _WD

_FILES = None
def saved_url(key):
    """The first URL in the first ten lines of a saved note named by the key under sources/web-*/ (the pasted BAnQ and
    FamilySearch notes give theirs on line 5 or 7), or None."""
    global _FILES
    if _FILES is None:
        _FILES = {}
        for d in os.listdir(os.path.join(G, "sources")):
            p = os.path.join(G, "sources", d)
            if d.startswith("web-") and os.path.isdir(p):
                for f in os.listdir(p):
                    if f.endswith((".md", ".txt")): _FILES.setdefault(os.path.splitext(f)[0], os.path.join(p, f))
    p = _FILES.get(key)
    if not p: return None
    for i, x in enumerate(open(p, encoding="utf-8", errors="replace")):
        m = re.search(r"https?://[^\s»«,;)>\]`]+", x)
        if m: return m.group(0).rstrip(".")
        if i >= 9: return None

_LOC, _WORKS = None, None
def registers():
    """(item key -> URL, from the generated profiles/ONLINE-LOCATIONS.tsv; siglum -> [(match, url, where)], from the hand
    profiles/SIGLA-ONLINE.tsv), each empty where its file is missing."""
    global _LOC, _WORKS
    if _LOC is None:
        import unicodedata
        p = os.path.join(G, "profiles", "ONLINE-LOCATIONS.tsv")
        _LOC = {unicodedata.normalize("NFC", r["key"]): r["url"] for r in rows(p)} if os.path.exists(p) else {}
        _WORKS = {}
        p = os.path.join(G, "profiles", "SIGLA-ONLINE.tsv")
        for r in (rows(p) if os.path.exists(p) else []):
            _WORKS.setdefault(r["siglum"], []).append((r.get("match", ""), r["url"], r.get("where", "")))
    return _LOC, _WORKS

def online(key, sig=None):
    """The item's own online location, or None: the generated register; a work row of SIGLA-ONLINE.tsv for the item
    (its pattern matching the key, or the whole work's row where it has a {year} to fill); the item table's origin.
    SIG, the item's siglum where the caller knows it."""
    import unicodedata
    loc, works = registers()
    k = unicodedata.normalize("NFC", key)
    if k in loc: return loc[k]
    r = table().get(k)
    if sig is None: sig = next((row["siglum"] for rx, row, _ in load() if rx.search(k)), None)
    own = [(m, u) for m, u, _w in works.get(sig, []) if u.startswith("http")]   # «vidu:X» is the page's cross-reference only
    for m, u in own:
        if m and re.search(m, k): return u
    for m, u in own:
        if not m and "{year}" in u and r and r.get("year"): return u.replace("{year}", r["year"])
    for m, u in own:
        if not m and "{year}" not in u: return u   # the whole work's one location (a book, a site)
    if not r: return web_downloads().get(k) or saved_url(k)   # a saved page with no item row (the Beauchemin web sources)
    o = r.get("origin", "")
    m = re.search(r"https?://[^\s»«,;)]+", o)
    if m: return m.group(0).rstrip(".")
    m = re.search(r"ANNO, title code (\w+)", o)
    if m: return f"https://anno.onb.ac.at/cgi-content/anno-plus?aid={m.group(1)}" + (f"&datum={r['year']}" if r.get("year") else "")
    # A BORN-DIGITAL TEXT (2026-10-25; the editor
    #): never the first URL inside the text, which is one of its references; its source page, from the
    # born-digital spec (ocr/method/born-digital-spec-*.tsv, the «source» column), and that page's own address: its
    # note in sources/_WEB-DOWNLOADS.tsv, else its <link rel="canonical"> or og:url
    if o.startswith("born-digital"): return born_digital_url(r["item"])
    return None

_SPEC = None
def born_digital_url(item):
    global _SPEC
    if _SPEC is None:
        import glob
        _SPEC = {}
        for sp in sorted(glob.glob(os.path.join(G, "ocr", "method", "born-digital-spec-*.tsv"))):
            for l in open(sp, encoding="utf-8"):
                f = l.rstrip("\n").split("\t")
                if len(f) > 1 and not l.startswith("#"): _SPEC[f[0]] = f[1].split("#")[0]   # the later spec holds
    src = _SPEC.get(item)
    if not src: return None
    p = os.path.join(ROOT, src) if src.startswith("published/") else os.path.join(G, src)
    stem = os.path.splitext(os.path.basename(p))[0]
    import unicodedata
    u = web_downloads().get(unicodedata.normalize("NFC", stem))
    if u: return u
    if os.path.isfile(p) and p.endswith(".txt"):   # our transcription of a record: its header line names the record
        first = open(p, encoding="utf-8", errors="replace").readline()
        if first.startswith("[Transcription"):
            m = re.search(r"https?://[^\s»«,;)>\]]+", first)
            if m: return m.group(0).rstrip(".")
        return None
    if os.path.isfile(p) and p.endswith((".html", ".htm")):
        t = open(p, encoding="utf-8", errors="replace").read(200000)
        m = (re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', t, re.I)
             or re.search(r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']canonical', t, re.I)
             or re.search(r'<meta[^>]+property=["\']og:url["\'][^>]+content=["\']([^"\']+)', t, re.I))
        if m and m.group(1).startswith("http"): return m.group(1)
    return None

def work_online(rx, siglum=None):
    """A work's online locations: the whole work's rows of SIGLA-ONLINE.tsv first (an ANNO title without its year), then
    from its items' (the keys its «match» takes), [(where, URL, items)]: one link a holder not already given, BitArkivo's
    folder, archive.org's search on the items' common name (the item's own page when one)."""
    from collections import defaultdict
    _, works = registers()
    out, hosts = [], set()
    for m, u, w in works.get(siglum, []):
        if m: continue
        if u.startswith("vidu:"):   # a cross-reference to another siglum's location (the editor)
            t = next((x for mm, x, _ in works.get(u[5:], []) if not mm and x.startswith("http")), "")
            out.append((w, t, 0)); continue
        u = re.sub(r"[&?]datum=\{year\}", "", u)
        out.append((w, u, 0)); hosts.add(re.sub(r"^https?://(?:www\.)?([^/]+).*", r"\1", u))
    by = defaultdict(list)
    for k in table():
        if rx.search(k):
            u = online(k, siglum or "")
            if u: by[re.sub(r"^https?://(?:www\.)?([^/]+).*", r"\1", u)].append(u)   # one site with or without «www.»
    for h in hosts: by.pop(h, None)
    for host, us in sorted(by.items()):
        if host == "data.onb.ac.at":
            out.append(("ÖNB", us[0], len(us)) if len(us) == 1 else ("ÖNB, ĉiu volumo aparte", us[0], len(us)))
        elif host == "anno.onb.ac.at":
            codes = sorted({re.search(r"aid=(\w+)", u).group(1) for u in us})
            out += [("ANNO (ÖNB)", f"https://anno.onb.ac.at/cgi-content/anno-plus?aid={c}", sum(1 for u in us if f"aid={c}" in u)) for c in codes]
        elif host == "archive.org" and len(us) > 1:
            ids = [u.rstrip("/").split("/")[-1] for u in us]
            pre = os.path.commonprefix(ids)
            pre = re.sub(r"[^A-Za-z]*$", "", pre) or pre
            out.append(("archive.org", f"https://archive.org/search?query=identifier%3A{pre}%2A", len(us)) if len(pre) >= 4
                       else ("archive.org", us[0], len(us)))
        elif len(us) > 1:
            out.append((host, os.path.commonprefix(us).rsplit("/", 1)[0] + "/", len(us)))
        else:
            out.append((host, us[0], 1))
    return out
