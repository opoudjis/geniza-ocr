#!/usr/bin/env python3
r"""wikip-titles.py — the true title of every Wikipedia article a release's biographies cite, so that no headword is distorted.

    python3 tools/wikip-titles.py TAG            writes profiles/WIKIP-TITLES.tsv and reports the distorted keys and the unknown ones

WHY. The editor, 2026-12-21 10:3x, of «[Wikip en orsteinn-orsteinsson:¶8c, …, eo Þorsteinn_Þorsteinsson:l.13a, …]»
. The Wikipedia texts were saved under keys made by an ASCII slug, which drops
every letter outside a-z that has no plain base (Þ, ð, æ, ø, ł, ß, all Cyrillic and Greek) and lowers the case
(«wikipedia-en-orsteinn-orsteinsson», born-digital text); the older wikitext copies keep the letters but write the spaces as
«_» («en-Þorsteinn_Þorsteinsson.wikitext»). An item's key is never changed (OCR-ITEM-KEYS.tsv), so the printed headword comes
from the article's own title, found here once for all:
  1. a wikitext copy (sources/wikipedia-eo-io/): the title of its row in _INDEX.md, else of its .json (the API's «title»);
  2. a born-digital text (sources/born-digital-text/wikipedia-‹lang›-‹slug›[-‹date›].txt): the title its item-table row names
     («hawiki «Þorsteinn Þorsteinsson»»), else the words at the head of the text whose letters, folded, are the slug's
     (Þorsteinn Þorsteinsson → «orsteinnorsteinsson»), else a wikitext copy's title of the same language and fold;
  3. a prose key («eowiki-Per Ahlberg»): the words as written.
--verify asks each wiki for its titles (one host a language); --verify-wikidata (2026-12-23, the 51 giants) asks Wikidata alone, whose
sitelinks give the article's title, its item and the headword at once; a title it does not know stands only where the fetch's own record
names it (the item table, a wikitext copy), marked «not found on Wikidata». With it the rows of the table on disk are kept, the keys of
the biographies already rewritten among them.
Every title is checked against its key: folded, the two must agree, or the title is refused. A key whose title is not found is
listed as unknown, and tools/wikip-heads.py refuses to print it. Ezri, 2026-12-21."""
import csv, glob, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
OUT = os.path.join(G, "profiles", "WIKIP-TITLES.tsv")
CODE = re.compile(r"Wikip ([a-z]{2,3}(?:-[a-z]+)?) ([^:\]\[;,]+?)(?=:|\]|;|, )")


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower().encode("ascii", "ignore").decode())


def slug(s):
    """the saving tool's own slug: every character outside a-z0-9 a hyphen, the hyphens run together and trimmed
    («Albin Sandström» → «albin-sandstr-m», «Þorsteinn Þorsteinsson» → «orsteinn-orsteinsson»)"""
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]", "-", s.lower())).strip("-")


def agrees(title, key):
    """a title and a key are the same article: the key is the title's slug, or the two fold alike"""
    k = re.sub(r"-(?:live-)?20\d\d-\d\d(?:-\d\d)?$", "", key)
    return slug(title) == k or fold(title) == fold(k) or fold(title) == fold(key)


def index_titles():
    """file name -> title, from sources/wikipedia-eo-io/_INDEX.md and the .json files beside the wikitext"""
    d = os.path.join(G, "sources", "wikipedia-eo-io")
    out = {}
    ip = os.path.join(d, "_INDEX.md")
    if os.path.exists(ip):
        for l in open(ip, encoding="utf-8"):
            m = re.match(r"\|[^|]*\| *([a-z]{2,3}) *\| *«([^»]+)» *\|.*`([^`]+\.wikitext)`", l)
            if m: out[m.group(3)] = m.group(2)
    for jp in glob.glob(os.path.join(d, "*.json")):
        try: j = json.load(open(jp, encoding="utf-8"))
        except Exception: continue
        q = j.get("query", {})
        lang = os.path.basename(jp).split("-", 1)[0]
        for p in q.get("pages", {}).values():
            t = p.get("title")
            if not t: continue
            froms = [n.get("from", "") for n in q.get("normalized", [])] + [t.replace(" ", "_")]
            for f in froms:
                out.setdefault(f"{lang}-{f.replace(' ', '_')}.wikitext", t)
    # every other wikitext copy by its file's name (the fetch named each file by the title it resolved)
    for wp in glob.glob(os.path.join(d, "*.wikitext")):
        b = os.path.basename(wp)
        if re.match(r"[a-z]{2,3}-", b): out.setdefault(b, b.split("-", 1)[1][:-9].replace("_", " "))
    return out


def item_notes():
    """item -> its notes column of OCR-ITEM-TABLE.tsv (where a fetch named the article)"""
    p = os.path.join(G, "OCR-ITEM-TABLE.tsv")
    out = {}
    with open(p, encoding="utf-8") as fh:
        rows = csv.reader((l for l in fh if not l.startswith("#")), delimiter="\t")
        head = next(rows)
        ni = head.index("notes") if "notes" in head else None
        for r in rows:
            if r and r[0].startswith("wikipedia-"): out[r[0]] = " ".join(r[1:])
    return out


def from_text(path, slug):
    """the words at the head of a saved text whose fold is the slug's; the commonest form if several"""
    try: t = open(path, encoding="utf-8").read()[:8000]
    except OSError: return None
    toks = [re.sub(r"^[\W_]+|[\W_]+$", "", w) for w in t.split()]
    want, found = fold(slug), {}
    for i in range(len(toks)):
        for n in range(1, 11):
            seg = [w for w in toks[i:i + n] if w]
            if not seg: continue
            s = " ".join(seg)
            f = fold(s)
            if agrees(s, slug): found[s] = found.get(s, 0) + 1
            if len(f) >= len(want) + 4: break
    # every word must give the key some of its letters: a word of another script beside the name (the lead's «BOROVKO
    # Николай Африканович Боровко») slugs to nothing and would ride along
    found = {s: c for s, c in found.items() if all(re.search(r"[a-z0-9]", w.lower()) for w in s.split())}
    if not found: return None
    # the Esperanto Wikipedia's leads set the surname in capitals («Horace HUET»), its titles never: a word of four letters
    # or more all in capitals given its title case, part by part («BOROVKO-ĈAJKOVSKAJA» → «Borovko-Ĉajkovskaja»)
    def tc(s):
        return " ".join("-".join(p.capitalize() if len(p) >= 4 and p.isupper() else p for p in w.split("-")) for w in s.split())
    found2 = {}
    for s, c in found.items(): found2[tc(s)] = found2.get(tc(s), 0) + c
    # the form with the most letters outside a-z first (the true spelling over a transcription), then the shortest, then the commonest
    return max(found2, key=lambda s: (sum(1 for c in s if ord(c) > 127), -len(s.split()), found2[s]))


def title_of(lang, place, idx, notes, by_fold):
    """-> (title, how) or (None, why)"""
    d = os.path.join(G, "sources", "wikipedia-eo-io")
    if place in HAND.get(lang, {}): return HAND[lang][place], "by hand (read in the text)"
    wt = f"{lang}-{place}.wikitext"
    if os.path.exists(os.path.join(d, wt)) or wt in idx:
        return (idx.get(wt) or place.replace("_", " ")), ("wikitext: " + ("_INDEX/json" if wt in idx else "its file name"))
    bd = sorted(glob.glob(os.path.join(G, "sources", "born-digital-text", f"wikipedia-{lang}-{place}.txt"))
                + glob.glob(os.path.join(G, "sources", "born-digital-text", f"wikipedia-{lang}-{place}-20*.txt")))
    if bd:
        item = os.path.basename(bd[0])[:-4]
        # the fetch's own record of the article («elwiki «Ανακρέων Σταματιάδης» (the card's stamatiadis)»): authoritative, even
        # where the key was made from the card's stem rather than the title
        m = re.search(r"\b" + re.escape(lang) + r"wiki «([^»]+)»", notes.get(item, ""))
        if m: return m.group(1), "item table"
        if place in HAND.get(lang, {}): return HAND[lang][place], "by hand (read in the text)"
        # a wikitext copy's title (the fetch's resolved title) before the text's head, whose lead may spell the name otherwise
        # («J Allum», «JUlius HAnaŭer», «Albert-Saint-Martin», 2026-12-21's verification)
        t = by_fold.get((lang, fold(place)))
        if t: return t, "a wikitext copy's title"
        t = from_text(bd[0], place)
        if t: return t, "the text's head"
        return None, f"no title found for the born-digital text {item}"
    if "_" in place or re.search(r"[A-ZÀ-ÿĀ-ž]", place) or any(ord(c) > 127 for c in place):
        return place.replace("_", " "), "the key as written"
    t = by_fold.get((lang, fold(place)))
    if t: return t, "a wikitext copy's title"
    return None, "no saved copy and a slug key"


# the headword's languages, in order (the editor, 2026-12-21)
HIER = ["eo", "en", "fr", "de", "it", "es", "pt", "nl", "ca", "sv", "da", "no", "nb", "fi", "is", "pl", "cs", "sk",
        "hu", "ro", "hr", "sl", "et", "lv", "lt", "el", "ru", "uk", "bg", "sr", "io", "ia"]

# lang -> {key: title} where neither the item table nor the text's head gives it: each confirmed 2026-12-21 by the wiki's own
# API (action=query&titles=…&redirects=1; Ezri), or by the saved page's own address (Kotzin's, ruwiki-…-rev155085588.html)
HAND = {
    # 2026-12-23, by the sitelinks of Q106258, Q13237 and Q11847 on Wikidata (Ezri)
    "de": {"adolf-schmidt-geophysiker": "Adolf Schmidt (Geophysiker)"},
    "be": {"x-old-de-saussure": "Рэнэ дэ Сасюр", "x-old-grabowski": "Антоні Грабоўскі"},
    "bg": {"georgi-oreshkov": "Георги Орешков", "Georgi_Oreshkov": "Георги Орешков"},
    "el": {"stefanos-dragoumis": "Στέφανος Δραγούμης"},
    "eo": {"goston-marich": "Ágoston Marich", "horace-huet": "Horace Huet", "j-c-o-connor": "J. C. O'Connor",
           "william-w-mann": "William W. Mann", "georgo-k-davidov": "Georgo K. Davidov",
           "ermolisto-de-rusaj-esperantistoj": "Ĝermolisto de rusaj esperantistoj",
           "Horace_Huet.wikitext": "Horace Huet"},   # a key written with its file's extension
    "it": {"pierre-ernest-matton": "Pierre Ernest Matton", "meazzini": "Meazzini"},   # the page fetched as «Meazzini» (it-Meazzini.wikitext)
    "ru": {"kocyn-boris-isidorovich-rev155085588": "Коцын, Борис Исидорович"},
}

WIKIP_SEG = re.compile(r"(?:(?<=\[)|(?<=; ))Wikip ([^;\]]+)")


def items_of(seg):
    """the «LANG KEY:PLACE» items of a run's Wikip segment, a bare place continuing the item before it: [(lang, key, place)]"""
    out, cur = [], None
    for piece in re.split(r", (?=(?:[a-z]{2,3}(?:-[a-z]+)? [^,:]+:)|[¶l{\[≈\dIVXivx])", seg):
        m = re.match(r"([a-z]{2,3}(?:-[a-z]+)?) (.+?):(.*)$", piece)
        if m: cur = (m.group(1), m.group(2)); out.append((cur[0], cur[1], m.group(3)))
        elif cur: out.append((cur[0], cur[1], piece))
        else: out.append((None, None, piece))
    return out


def ask_wikidata(params):
    """one request to Wikidata's API, tried again after a wait"""
    import time, urllib.error, urllib.parse, urllib.request
    q = urllib.parse.urlencode({**params, "format": "json"})
    req = urllib.request.Request(f"https://www.wikidata.org/w/api.php?{q}", headers={"User-Agent": "GenizoTitleCheck/1.0 (bibliographic research tool; title lookups only)"})
    for attempt in range(6):
        try: j = json.load(urllib.request.urlopen(req, timeout=30)); time.sleep(0.5); return j
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5: raise
            time.sleep(int(e.headers.get("Retry-After") or 5 * (attempt + 1)))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 5: raise
            time.sleep(5 * (attempt + 1))


def verify_wikidata(rows, unknown):
    """rows (lang, key, title, how, distorted) -> the same with (qid, head_lang, head), from Wikidata's sitelinks"""
    import datetime
    day = datetime.date.today().isoformat(); site = {"nb": "nowiki", "be-tarask": "be_x_oldwiki"}
    old = {}
    if os.path.exists(OUT):
        for r in csv.reader((l for l in open(OUT, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            if len(r) == 8 and r[2] and r[0] != "lang": old[(r[0], r[1])] = tuple(r)
    ask = {}
    for r in rows:
        if (r[0], r[1]) not in old: ask.setdefault(r[0], set()).add(r[2])
    got = {}
    for lang, ts in sorted(ask.items()):
        s, ts = site.get(lang, lang.replace("-", "_") + "wiki"), sorted(ts)
        for i in range(0, len(ts), 50):
            j = ask_wikidata({"action": "wbgetentities", "sites": s, "titles": "|".join(ts[i:i + 50]), "props": "sitelinks"})
            if "error" in j: print(f"  {lang}: {j['error'].get('info', '')[:160]}"); continue
            for qid, e in j.get("entities", {}).items():
                sl = e.get("sitelinks", {})
                if s not in sl: continue
                head = next(((l, sl[l + "wiki"]["title"]) for l in HIER if l + "wiki" in sl), ("", "")); got[(lang, sl[s]["title"])] = (qid,) + head
    out = list(old.values())
    for r in rows:
        if (r[0], r[1]) in old: continue
        g = got.get((r[0], r[2]))
        if g: out.append(r[:3] + (r[3] + f"; verified {day} (Wikidata)", r[4]) + g)
        elif r[3] in ("item table", "a wikitext copy's title"): out.append(r[:3] + (r[3] + f"; not found on Wikidata {day}", r[4], "", "", ""))
        else: unknown.append((r[0], r[1], f"«{r[2]}» not found on Wikidata"))
    return sorted(out)


def build(tag):
    codes = set()
    for p in glob.glob(os.path.join(G, "smelt", "*", f"S4-LABELLED-{tag}.md")):
        t = re.sub(r"<sub>[^<]*</sub>", "", open(p, encoding="utf-8").read())
        # every «Wikip LANG KEY» in a citation run (a bracket of labels), and the nested places of the references' Wikip entry
        for br in re.findall(r"\[((?:[^\[\]\n]|\[[^\[\]\n]*\])+)\]", t):
            for seg in WIKIP_SEG.findall("[" + br + "]"):
                for lang, key, _pl in items_of(seg):
                    if lang: codes.add((lang, key))
        wk = re.search(r"^- \*\*Wikip\*\*.*\n((?:  - .*\n)*)", t, re.M)
        if wk:
            for m in re.finditer(r"^  - \*\*([a-z]{2,3}(?:-[a-z]+)?) ([^*]+)\*\*", wk.group(1), re.M):
                codes.add((m.group(1), m.group(2)))
    idx, notes = index_titles(), item_notes()
    by_fold = {}
    for f, ti in idx.items():
        by_fold.setdefault((f.split("-", 1)[0], fold(ti)), ti)
    rows, unknown = [], []
    for lang, place in sorted(codes):
        ti, how = title_of(lang, place, idx, notes, by_fold)
        if ti and how not in ("item table", "by hand (read in the text)") and not agrees(ti, place):
            unknown.append((lang, place, f"refused: the title «{ti}» does not fold to the key")); continue
        if not ti: unknown.append((lang, place, how)); continue
        rows.append((lang, place, ti, how, "distorted" if ti.replace(" ", "-") != place else ""))
    if "--verify-wikidata" in sys.argv: rows = verify_wikidata(rows, unknown)
    # --verify: every title asked of its own wiki (action=query, redirects followed), fifty a request; a redirect gives the
    # article's title, a missing page makes the key unknown (never printed as a guess)
    if "--verify" in sys.argv:
        import urllib.request, urllib.parse, time
        bylang = {}
        for r in rows: bylang.setdefault(r[0], set()).add(r[2])
        final = {}
        for lang, ts in sorted(bylang.items()):
            ts = sorted(ts)
            for i in range(0, len(ts), 50):
                q = urllib.parse.urlencode({"action": "query", "titles": "|".join(ts[i:i + 50]), "redirects": "1", "format": "json",
                                            "prop": "pageprops", "ppprop": "wikibase_item"})
                req = urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?{q}",
                                             headers={"User-Agent": "GenizoTitleCheck/1.0 (bibliographic research tool; title lookups only)"})
                for attempt in range(6):   # a 429 waits as the server asks, else 5 s more each time
                    try: j = json.load(urllib.request.urlopen(req, timeout=30)).get("query", {}); break
                    except urllib.error.HTTPError as e:
                        if e.code != 429 or attempt == 5: raise
                        time.sleep(int(e.headers.get("Retry-After") or 5 * (attempt + 1)))
                    except (urllib.error.URLError, TimeoutError):   # a handshake that timed out: tried again
                        if attempt == 5: raise
                        time.sleep(5 * (attempt + 1))
                step = {n["from"]: n["to"] for n in j.get("normalized", [])}
                redir = {n["from"]: n["to"] for n in j.get("redirects", [])}
                pages = {p["title"]: ("missing" not in p and "invalid" not in p) for p in j.get("pages", {}).values()}
                qids = {p["title"]: p.get("pageprops", {}).get("wikibase_item", "") for p in j.get("pages", {}).values()}
                for t in ts[i:i + 50]:
                    t1 = step.get(t, t); t2 = redir.get(t1, t1)
                    final[(lang, t)] = (t2 if pages.get(t2) else None, t2 != t, qids.get(t2, ""))
                time.sleep(0.5)
        kept = []
        for r in rows:
            t2, moved, qid = final.get((r[0], r[2]), (None, False, ""))
            if not t2: unknown.append((r[0], r[1], f"«{r[2]}» not found on {r[0]}.wikipedia")); continue
            kept.append((r[0], r[1], t2, r[3] + ("; the wiki's redirect from «" + r[2] + "»" if moved else "") + "; verified 2026-12-21", r[4], qid))
        rows = kept
        # ONE PERSON, ONE HEADWORD (the editor, 2026-12-21 12:3x
        #): each Wikidata item's sitelinks asked of
        # Wikidata, and the headword the title of the first of HIER that has an article, whether we cite it or not
        heads = {}
        qs = sorted({r[5] for r in rows if r[5]})
        for i in range(0, len(qs), 50):
            q = urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(qs[i:i + 50]), "props": "sitelinks", "format": "json"})
            req = urllib.request.Request(f"https://www.wikidata.org/w/api.php?{q}",
                                         headers={"User-Agent": "GenizoTitleCheck/1.0 (bibliographic research tool; title lookups only)"})
            for attempt in range(6):
                try: ents = json.load(urllib.request.urlopen(req, timeout=30)).get("entities", {}); break
                except urllib.error.HTTPError as e:
                    if e.code != 429 or attempt == 5: raise
                    time.sleep(int(e.headers.get("Retry-After") or 5 * (attempt + 1)))
                except (urllib.error.URLError, TimeoutError):
                    if attempt == 5: raise
                    time.sleep(5 * (attempt + 1))
            for qid, e in ents.items():
                sl = e.get("sitelinks", {})
                for lang in HIER:
                    if f"{lang}wiki" in sl: heads[qid] = (lang, sl[f"{lang}wiki"]["title"]); break
            time.sleep(0.5)
        rows = [r + (heads.get(r[5], ("", ""))[0], heads.get(r[5], ("", ""))[1]) for r in rows]
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# GENERATED by tools/wikip-titles.py {tag}. Do not hand-edit — re-run it. Each Wikipedia key cited in the "
                 f"release's biographies, with its article's true title (the editor, 2026-12-21: a headword "
                 f"must never be printed distorted).\n")
        fh.write("lang\tkey\ttitle\thow\tdistorted\tqid\thead_lang\thead\n")
        for r in rows: fh.write("\t".join(tuple(r) + ("",) * (8 - len(r))) + "\n")
        for lang, place, why in unknown: fh.write(f"{lang}\t{place}\t\tUNKNOWN: {why}\t\t\t\t\n")
    print(f"{len(rows) + len(unknown)} keys: {len(rows)} with a title, {sum(1 for r in rows if r[4])} of them distorted "
          f"by the key; {len(unknown)} unknown -> {os.path.relpath(OUT, G)}")
    for lang, place, why in unknown: print(f"  UNKNOWN {lang} {place}: {why}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in ("--verify", "--verify-wikidata")): sys.exit(__doc__)
    build(sys.argv[1])
