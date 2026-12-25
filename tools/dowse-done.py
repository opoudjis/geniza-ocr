#!/usr/bin/env python3
"""What has been dowsed to date (2026-10-24; the editor; to the proposal).

Every source with a facts file (profiles/by-source/<source>-dowse.md): its siglum (profiles/SIGLA.tsv), its items (the
texts of dowse/<source>/brief-config.json, else facts-config.json's «item»), their years (OCR-ITEM-TABLE.tsv), tokens
(every whitespace token of the texts, the triage's count), the facts file's lines, the batch's steps done (by the logs
and files in dowse/<source>/: readers, dedupe, undated, page look, accuracy, review document; the last tag of each) and
whether the facts file is committed. Writes, rewritten at every run (derived, never hand-edited):

  dowse/DOWSED-LATEST.md          one row a source, for the editor
  dowse/DOWSED-ITEMS-LATEST.tsv   item, key, source, siglum, last readers' tag, committed: for a redowse list (Miles's
                                  recupel notices name items) and for tools/dowse-triage.py's tier 0

Run by dowse-facts-assemble.py after each harvest (--after-readers step 9b2, --after-dedupe d6b), or by hand:

  python3 tools/dowse-done.py
"""
import collections, csv, glob, os, re, subprocess, sys
import sigla
import page_date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse")

def tags(d, pat):
    """The tags of the files in d matching pat («after-readers-(.+?)(?:-from-.*)?\\.log»), latest last."""
    out = sorted({m.group(1) for f in os.listdir(d) for m in [re.fullmatch(pat, f)] if m})
    return out

def git_state(path):
    rel = os.path.relpath(path, ROOT)
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", rel], capture_output=True).returncode == 0
    if not tracked: return "not committed"
    changed = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", rel], capture_output=True, text=True).stdout.strip()
    return "committed, changed since" if changed else "committed"

def main():
    csv.field_size_limit(sys.maxsize)
    table = {}
    with open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") as fh:
        for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"): table[r["item"]] = r
    # A RULED YEAR WINS (the editor 2026-11-18 21:1x, on legitaj-fontoj): the item
    # table's «year» is parsed from the name, and the Bitoteko files' names begin with their handle («1880_Nova_sento_1910»,
    # «1996_Moderna_Humoro_1911»); where the editor ruled the year («written_from» «ruled», tools/ocr-item-dates.py RULED),
    # that year is the item's here (six rows on 2026-11-18, among them Lingvo Internacia 1914.7, published 1920)
    for r in table.values():
        if (r.get("written_from") or "").strip().startswith("ruled") and re.search(r"(1[5-9]\d\d|20\d\d)", r.get("written") or ""):
            r["year"] = r["written"]
    rows, items = [], []
    for fp in sorted(glob.glob(os.path.join(G, "profiles", "by-source", "*-dowse.md"))):
        src = os.path.basename(fp)[:-len("-dowse.md")]
        d = os.path.join(D, src)
        texts = []
        for cfg in ("brief-config.json", "facts-config.json"):
            p = os.path.join(d, cfg)
            if not os.path.exists(p): continue
            import json
            j = json.load(open(p, encoding="utf-8"))
            if cfg == "brief-config.json" and j.get("texts"): texts = j["texts"]; break
            if cfg == "facts-config.json" and j.get("item"): texts = [j["item"]]
        its = [os.path.basename(t)[:-4] if t.endswith(".txt") else os.path.basename(t) for t in texts]
        # and the items the facts file's own locators name («‹key›, PDF N»), for an older dowse with no config or a
        # config naming its texts otherwise: each key back to its item by the table
        bykey = {(r.get("key") or "").strip(): it for it, r in table.items()}
        for k in sorted({m.group(1) for l in open(fp, encoding="utf-8") if l.startswith("- $$$")
                         for m in re.finditer(r" · ([A-Za-z0-9._-]+), (?:PDF \d|¶ ?\d|l\. ?\d)", l)}):
            it = bykey.get(k)
            if it and it not in its: its.append(it); texts.append(os.path.join("sources", "ocr-preferred", it + ".txt"))
        # A PARSED SOURCE'S ITEMS (2026-11-10; Miles: seven Adresaro series parsed, read whole by the parse, missing here because
        # they gave no facts line): every item of the latest parse table, dowse/<source>/adresaro-<date><tag>.tsv
        if os.path.isdir(d):
            pt = sorted(f for f in os.listdir(d) if re.fullmatch(r"adresaro-\d{4}-\d\d-\d\d\w*\.tsv", f))
            if pt:
                seen = []
                for l in open(os.path.join(d, pt[-1]), encoding="utf-8"):
                    it = l.split("\t", 1)[0]
                    if it and it != "item" and it not in its and it not in seen: seen.append(it)
                for it in seen: its.append(it); texts.append(os.path.join("sources", "born-digital-text", it + ".txt"))
        ntok, ys, sig = 0, [], set()
        for t, it in zip(texts, its):
            p = os.path.join(G, t) if t.endswith(".txt") else next(iter(glob.glob(os.path.join(G, "sources", "*", it + ".txt"))), "")
            if p and os.path.exists(p): ntok += len(open(p, encoding="utf-8", errors="replace").read().split())
            r = table.get(it, {})
            y = re.search(r"(1[6-9]\d\d|20\d\d)", r.get("year") or "")
            if y: ys.append(int(y.group(1)))
            key = (r.get("key") or "").strip()
            h = sigla.head(key)[0] if key else None
            if h: sig.add(h.split(" ")[0])
            items.append((it, key, src, h.split(" ")[0] if h else ""))
        nlines = sum(1 for l in open(fp, encoding="utf-8") if l.startswith("- $$$"))
        steps = []
        if os.path.isdir(d):
            for name, pat in (("readers", r"after-readers-(.+?)(?:-from-.+)?\.log"), ("dedupe", r"after-dedupe-(.+?)(?:-from-.+)?\.log"),
                              ("undated", r"after-undated-(\d{4}-\d\d-\d\d[a-oq-z]?(?:-\d+)?)\.log"),
                              ("page look", r"after-undated-(\d{4}-\d\d-\d\d[a-z]?)p\.log"),
                              ("accuracy", r"accuracy-return-(.+?)\.md"), ("review", r"BATCH-REVIEW-(.+?)\.md")):
                ts = tags(d, pat)
                if ts: steps.append(f"{name} {ts[-1]}")
        last = next((s.split(" ", 1)[1] for s in steps if s.startswith("readers ")), "")
        rows.append((src, ", ".join(sorted(sig)) or "—", len(its), f"{min(ys)}–{max(ys)}" if ys else "—", ntok, nlines,
                     "; ".join(steps) or "(no batch files: an older dowse)", git_state(fp), last))
    with open(os.path.join(D, "DOWSED-ITEMS-LATEST.tsv"), "w", encoding="utf-8") as fh:
        fh.write("# GENERATED by tools/dowse-done.py at every harvest. Do not edit. One row an item dowsed: its source's facts file profiles/by-source/<source>-dowse.md.\n")
        fh.write("item\tkey\tsource\tsiglum\treaders_tag\tcommitted\n")
        st = {r[0]: (r[8], r[7]) for r in rows}
        for it, key, src, sg in items: fh.write(f"{it}\t{key}\t{src}\t{sg}\t{st[src][0]}\t{st[src][1]}\n")
    L = ["# What has been dowsed — the last build", "",
         "**GENERATED by `tools/dowse-done.py` at every harvest. Do not edit.** One row a source with a facts file "
         "(`profiles/by-source/‹source›-dowse.md`); its items, item by item, in `DOWSED-ITEMS-LATEST.tsv` (for a redowse list "
         "and the triage's tier 0). Tokens: every whitespace token of the texts, the triage's count. Steps: the last tag of each "
         "batch step whose files are in `dowse/‹source›/`.", "",
         f"**{len(rows)} sources, {sum(r[2] for r in rows):,} items, {sum(r[4] for r in rows):,} tokens, {sum(r[5] for r in rows):,} fact lines.**", "",
         "| source | siglum | items | years | tokens | lines | steps done | facts file |", "|---|---|---|---|---|---|---|---|"]
    for src, sg, n, yr, tok, nl, steps, gs, _l in rows:
        L.append(f"| {src} | {sg} | {n} | {yr} | {tok:,} | {nl:,} | {steps} | {gs} |")
    open(os.path.join(D, "DOWSED-LATEST.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    # THE PUBLISHED PAGE (2026-10-25; the editor, on prosopografio/README.md, asking that these
    # be synced into this folder as readable pages): published/genizo/pages/legitaj-fontoj.md (in geniza/prosopografio/ until 2026-10-30,
    # the editor: every site page's source in the one place), in Esperanto, each source by its siglum and its
    # work (profiles/SIGLA-EO.tsv), its years, items and fact lines; rewritten with the list
    sp = lambda x: f"{x:,}".replace(",", " ")   # 15 303, the Esperanto page's thousands
    eo = {}
    pe = os.path.join(G, "profiles", "SIGLA-EO.tsv")
    if os.path.exists(pe):
        for l in open(pe, encoding="utf-8"):
            if l.startswith("#") or l.startswith("siglum\t"): continue
            f = l.rstrip("\n").split("\t")
            if len(f) >= 2: eo[f[0]] = f[1]
    # BY SIGLUM, NEW-STYLE ONLY (2026-10-25; the editor, reviewing the page;
    #): one row a siglum (the register's own, not a label's head with its place, «UnivKong1»), its work's entry,
    # its items, years and fact lines summed over the sources that read it; a source counts when it was read by the
    # batch pipeline (a dedupe step, or readers from 2026-10-18 on) and is not in dowse/REDOWSE-SCHEDULED.tsv
    redo = {}
    rp = os.path.join(D, "REDOWSE-SCHEDULED.tsv")
    if os.path.exists(rp):
        for l in open(rp, encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if f and f[0] and not l.startswith(("#", "source\t")): redo[f[0]] = f[1] if len(f) > 1 else ""
    def new_style(steps):
        tg = re.search(r"readers (\d{4}-\d\d-\d\d)", steps)
        return "dedupe " in steps or bool(tg and tg.group(1) >= "2026-10-18")
    # (and a hand-entered source, its facts file written by hand: no readers' tag and no filed return in its dowse folder,
    # as tools/source-stages.py counts it at sinter; the editor 2026-11-18 20:4x, AmChessBull, BAnQ, BiogCanFr …)
    def hand_entered(src):
        d = os.path.join(D, src)
        return not (os.path.isdir(d) and any(re.match(r"facts-return-.+\.md$", n) for n in os.listdir(d)))
    # THE STAGES (the editor, 2026-11-11;
    # ruled that the page must also list the items with no stage yet and those at the cupel stage, but in tables of their own, the editor asked for the tables to be divided by the stage each item has now reached): from
    # dowse/ETAPOJ.tsv (tools/source-stages.py snapshot, one per release); without it, the page as before
    import importlib.util
    _sp = importlib.util.spec_from_file_location("source_stages", os.path.join(ROOT, "tools", "source-stages.py"))
    SS = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(SS)
    hist, hunit = SS.history()
    staged = bool(hist)
    # EVERYTHING READ AND MERGED IS COUNTED (Miles, 2026-12-25; the editor,
    # approved): the rule above left out 22 sources without a dedupe step or read before 18 October. They are the
    # yearbooks, address books and bibliographies read by a tool, and books and journals read whole with an accuracy check, 19 of
    # them in release 0.3. With the stages on file only what is in dowse/REDOWSE-SCHEDULED.tsv stays out
    keep = {r[0] for r in rows if (staged or new_style(r[6]) or (not r[8] and hand_entered(r[0]))) and r[0] not in redo}
    def siglum_of(key):
        for rx, row, _ in sigla.load():
            if rx.search(key): return row["siglum"] if row.get("status") == "signed" else None
        return None
    # A TEXT'S SIGLUM BY THE STAGES' OWN RULE (the same day): SS.unit_of tries the item's key, its name and the name without
    # «.numbered». By the key alone the page dropped, without a word, 2,501 ¶-numbered copies (their key stands on the plain
    # text) and every work whose match is written for the file's name (Lest2018, Priv1949): some 9M words
    _signed = {row["siglum"] for _, row, _ in sigla.load() if row.get("status") == "signed"}
    _tr = SS.table()
    def item_siglum(it):
        u = SS.unit_of(it, _tr)
        return u if u in _signed else None
    agg = {}
    for it, key, src, _h in items:
        if src not in keep: continue
        s = item_siglum(it)
        if not s: continue   # (a text without a siglum: the row «aliaj fontoj sen siglo», below)
        a = agg.setdefault(s, {"items": set(), "years": [], "lines": 0, "srcs": set(), "by_item": collections.Counter()})
        a["items"].add(it); a["srcs"].add(src)
        y = re.search(r"(1[6-9]\d\d|20\d\d)", table.get(it, {}).get("year") or "")
        if y: a["years"].append(int(y.group(1)))
    _bykey = {(r.get("key") or "").strip(): it for it, r in table.items() if (r.get("key") or "").strip()}
    _stage = {it: l[-1][1] for it, l in hist.items() if l}
    nosig = collections.Counter()   # the fact lines of the texts without a siglum, by text
    def line_item(k):
        """the text a locator's key names: a key «….numbered», or one whose ¶-numbered copy is the one read, the numbered text"""
        it = _bykey.get(k) or _bykey.get(k[:-len(".numbered")] if k.endswith(".numbered") else k)
        n_ = it + ".numbered" if it else None
        if n_ and n_ in _stage and SS.ORDER.index(_stage[n_]) >= SS.ORDER.index(_stage.get(it, "blank")): return n_
        return it
    for src in keep:   # the fact lines, each by its own locator's siglum (and its item, for the sinter count below)
        fp = os.path.join(G, "profiles", "by-source", f"{src}-dowse.md")
        for l in open(fp, encoding="utf-8"):
            if not l.startswith("- $$$"): continue
            m = re.search(r" · ([A-Za-z0-9._-]+), (?:PDF \d|¶ ?\d|l\. ?\d)", l)
            li = line_item(m.group(1)) if m else None
            s = (item_siglum(li) if li else siglum_of(m.group(1))) if m else None
            if s in agg: agg[s]["lines"] += 1; agg[s]["by_item"][li] += 1
            elif li and not s: nosig[li] += 1
    yrs = lambda ys: "—" if not ys else (str(min(ys)) if min(ys) == max(ys) else f"{min(ys)}–{max(ys)}")
    # A MONOGRAPH'S YEAR OF PUBLICATION (Miles, 2026-11-11; the editor: the «Jaroj» column of Legitaj fontoj never
    # empty for a monograph, since it gives the year of publication): where the item table gives no year, the year its signed
    # siglum carries («Clark1907», «Eins1889a», «Künz2006»), else that of its Esperanto entry («… 1907. *…*»)
    def sigyear(s):
        m = re.search(r"(1[6-9]\d\d|20\d\d)[a-z]?$", s or "")
        if m: return [int(m.group(1))]
        e = eo.get(s, "")
        if re.search(r"(1[6-9]\d\d|20\d\d)\s*[–-]", e): return []   # a run («1895–1914», «1904–»): not one year
        ys = set(re.findall(r"\b(1[6-9]\d\d|20\d\d)\b", e))
        return [int(ys.pop())] if len(ys) == 1 else []   # the entry's one year: «*Ora Libro …*. 1937.», «… aprilo 1914»
    out_n = len([r for r in rows if r[0] not in keep])
    # THE INTRO IS THE EDITOR'S (2026-10-25
    #): the tool writes only between the two marks, the counts and the table;
    # the title and the prose above are written once, the first time, and never again
    BEGIN, END = "<!-- LIST BEGIN: written by tools/dowse-done.py after every harvest; edit above or below, not here -->", "<!-- LIST END -->"
    INTRO = ["# Legitaj fontoj", "", "_Kiuj fontoj estas jam legitaj por la prosopografio._", "",
             "La legiloj legis ĉiun paĝon de la jenaj fontoj kaj skribis ĉiun fakton, kiun ili donas pri la personoj de la amplekso "
             "(la esperantistoj aliĝintaj ĝis 1908 inkluzive, la idistoj aliĝintaj antaŭ 1931; la biografioj traktas la idistojn "
             "aliĝintajn antaŭ 1919). Fonto ne en ĉi tiu listo ankoraŭ ne estas legita: kion ĝi diras, ankoraŭ mankas en la "
             "profiloj. La sigloj: `siglaro.md`.", ""]
    # THE SINTER TABLE HOLDS ONLY WHAT HAS REACHED SINTER (Miles, 2026-11-11; the editor: asked why Blan1999 was
    # listed among the sinter sources when it was still at the cupel stage, then approved): a facts file appears as soon as a harvest chain assembles a source,
    # before its harvest, so a source whose every item has a stage and none is at sinter goes to its own stage's table below,
    # not here; the word count follows
    if staged:
        _now = {it: l[-1][1] for it, l in hist.items() if l}
        # A RUN IN TWO TABLES (the editor 2026-11-18 13:0x, to:
        # showed annoyance and asked that such items be counted under both headings, marked as partial in both tables): a run whose items stand at more than one stage
        # now is listed, and counted, in each of its stages' tables, its Etapo marked «(parte)» in each
        # A SECOND COPY DOES NOT SPLIT A RUN (Miles, 2026-12-09; the editor: ruled that a source is marked as partial
        # only when its run is split between phases): an item whose COPIES «same_text» group (tools/ocr-dowse.py, read as a literal, not run) holds a
        # copy further on is the same text already read: it neither marks its run «(parte)» nor is listed below sinter
        import ast
        _src = open(os.path.join(ROOT, "tools", "ocr-dowse.py"), encoding="utf-8").read()
        _cop = next(ast.literal_eval(n.value) for n in ast.parse(_src).body
                    if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "COPIES" for t in n.targets))
        _O = SS.ORDER.index
        _second = {i for e in _cop for g in e.get("same_text", []) for i in g
                   if i in _now and any(_O(_now.get(j, "blank")) > _O(_now[i]) for j in g if j != i)}
        # A TEXT AND ITS ¶-NUMBERED COPY ARE ONE TEXT (Miles, 2026-12-09; the editor: questioned why Cosmogl was shown
        # as at the cupel stage only, when it had been dowsed): the readers read «‹item›.numbered» (sources/ocr-work/), so its plain text «‹item›» stayed at cupel and
        # the run showed in the cupel table as well (1,406 pairs: KorĵSez 390, Cosmogl 227, EoWikip 130 …); of a pair the
        # copy not further on is left out, the plain one where they stand level
        for i in list(_now):
            if i.endswith(".numbered") and i[:-len(".numbered")] in _now:
                b = i[:-len(".numbered")]
                _second.add(b if _O(_now[b]) <= _O(_now[i]) else i)
        # A TEXT THAT WAITS FOR NO READER IS NOT «ANKORAŬ NE LEGITA» (Miles, 2026-12-25; the editor: pointed out that
        # some texts had been left out deliberately and that those should not be counted): dowse/NOT-TO-READ.tsv's second copies, texts left out on purpose and texts
        # that are not corpus, while they still stand at cupel by the snapshots, are neither listed nor counted
        _second |= {i for i, v in SS.not_to_read().items() if v in SS.UNCOUNTED and _now.get(i) == "cupel"}
        _ustages = collections.defaultdict(set)
        for it, s_ in _now.items():
            if it not in _second: _ustages[SS.unit_of(it, _tr)].add(s_)
        part = lambda u: " (parte)" if len(_ustages.get(u, ())) > 1 else ""
        for s in [s for s, a in agg.items() if all(it in _now for it in a["items"]) and not any(_now[it] == "sinter" for it in a["items"])]:
            del agg[s]
        _live = {src for a in agg.values() for src in a["srcs"]}
        keep = {k for k in keep if k in _live}
        # THE SINTER TABLE COUNTS ITS SINTER ITEMS, EACH ONCE (Miles, 2026-12-09; the editor: had understood the
        # current bibliographies to rest on 58 million words at the sinter phase, asked why 77 million were now
        # reported, and suspected double counting, then approved): the heading summed each facts file's reading list, so a run's items still below sinter
        # (counted again in their own tables) and an item read by more than one source (the Enciklopedio three times) were
        # counted twice or more. Now a row's eroj and faktoj, and the heading's eroj, vortoj and faktoj, are those of its items
        # at sinter now (an item with no stage recorded counts), each item once; a fact line whose locator names no item counts
        # (a reading list's name that is neither in the item table nor a text file's exact name is the same text under another
        # name, «uea-jarlibro-1920» for UEA-Jarlibro-1920: not counted a second time; the disk itself ignores capitals)
        _files = {f[:-4] for sub in ("ocr-preferred", "born-digital-text", "ocr-work") for f in os.listdir(os.path.join(G, "sources", sub)) if f.endswith(".txt")}
        _at = lambda i: (_now[i] == "sinter" if i in _now else i in table or i in _files) and i not in _second
        # AND EVERY TEXT AT SINTER HAS A ROW (Miles, 2026-12-25): one that no source's reading list names (read by a tool or by
        # hand, dowse/NOT-TO-READ.tsv) joins its siglum's row; those without a siglum stand together in one row a kind,
        # «aliaj fontoj sen siglo», as in the tables below sinter
        smin = collections.defaultdict(list)
        _named = {i for a in agg.values() for i in a["items"]}
        for i in sorted(({i for i, _k, src, _h in items if src not in redo} |{i for i, s_ in _now.items() if s_ == "sinter"}) - _named):
            if not _at(i): continue
            s = item_siglum(i)
            if not s:   # (only one whose stage is on file: a new text not yet in a snapshot waits for the next one)
                if i in _now: smin[(table.get(i, {}).get("kind") or "").strip()].append(i)
                continue
            a = agg.setdefault(s, {"items": set(), "years": [], "lines": 0, "srcs": set(), "by_item": collections.Counter()})
            a["items"].add(i)
            y = re.search(r"(1[6-9]\d\d|20\d\d)", table.get(i, {}).get("year") or "")
            if y: a["years"].append(int(y.group(1)))
        for a in agg.values():
            a["sitems"] = {i for i in a["items"] if _at(i)}
            a["slines"] = sum(c for i, c in a["by_item"].items() if i is None or _at(i))
        _sw = {}
        _smin = [i for v in smin.values() for i in v]
        _nmin = len({SS.unit_of(i, _tr) for i in _smin})
        for i in {i for a in agg.values() for i in a["sitems"]} | set(_smin):
            p = next((x for x in (os.path.join(G, "sources", sub, i + ".txt") for sub in ("ocr-preferred", "born-digital-text", "ocr-work")) if os.path.exists(x)), "")
            _sw[i] = len(open(p, encoding="utf-8", errors="replace").read().split()) if p else 0
    P = [BEGIN, "",
         (("## Etapo sinter: legitaj kaj kunfanditaj en la profilojn\n\n") if staged else "")
         + (f"**{sp(len(agg) + _nmin)} fontoj, {sp(len(_sw))} eroj (numeroj, volumoj, libroj), "
            f"{sp(sum(_sw.values()))} vortoj, {sp(sum(a['slines'] for a in agg.values()) + sum(nosig[i] for i in _smin))} faktoj.**" if staged else
            f"**{len(agg)} fontoj, {sp(sum(len(a['items']) for a in agg.values()))} eroj (numeroj, volumoj, libroj), "
            f"{sp(sum(r[4] for r in rows if r[0] in keep))} vortoj, {sp(sum(a['lines'] for a in agg.values()))} faktoj.**")
         + ((f" Ankoraŭ ne listigitaj: {out_n} relegotaj fontoj." if staged else
             f" Ankoraŭ ne listigitaj: {out_n} fontoj legitaj per la pli frua metodo aŭ relegotaj.") if out_n else ""), "",
         ("| Siglo | Fonto | Speco | Jaroj | Eroj | Faktoj | Etapo |" if staged else "| Siglo | Fonto | Speco | Jaroj | Eroj | Faktoj |"),
         ("|---|---|---|---|---|---|---|" if staged else "|---|---|---|---|---|---|")]
    import unicodedata
    fold = lambda x: "".join(c for c in unicodedata.normalize("NFD", x.lower()) if unicodedata.category(c) != "Mn")
    # PRIMARA OR SEKUNDARA (2026-10-27; the editor: «primara» and «sekundara», defined in the conventions,
    # and a column of Legitaj fontoj): from the item table's «kind» of the source's items; both where they differ
    KIND = {"PRIMARY": "primara", "SECONDARY": "sekundara"}
    # THE BPEAPE NUMBER (the editor 2026-11-18 12:3x: he asked that, where a journal listed on the legitaj-fontoj site page has a BPEAPE number, it be added in brackets after the title): the commonest «bpeape» of the row's items in the item
    # table, after the work's first italic title (else at the end), linked to the bibliography's PDF page as osr-korpuso
    # links it (tools/genizo-osr-list.py; bpeape-entries.tsv)
    BP_PAGE = {}
    bpp = os.path.join(ROOT, "published", "heterophony-resources", "bpeape-proofreading", "sources", "derived", "bpeape-entries.tsv")
    if os.path.exists(bpp):
        for l in open(bpp, encoding="utf-8"):
            x = l.split("\t", 2)
            if len(x) > 1 and x[0].isdigit() and x[1].isdigit(): BP_PAGE[x[0]] = x[1]
    def with_bp(title, its):
        c = collections.Counter(b for b in ((table.get(i, {}).get("bpeape") or "").strip() for i in its) if b.isdigit())
        if not c: return title
        # a tie goes to the lower number: the items are a set, and most_common's order for a tie followed the set's, which
        # changes from run to run (KongGaz flipped between 8121 and 10523, 2026-12-09)
        b = min(c.items(), key=lambda kv: (-kv[1], int(kv[0])))[0]
        tag = " (BPEAPE " + (f"[{b}](https://bibliotekoj.org/bpeape.pdf#page={BP_PAGE[b]})" if b in BP_PAGE else b) + ")"
        m = re.search(r"\*[^*]+\*", title)
        return title[:m.end()] + tag + title[m.end():] if m else title + tag
    # THE CONLANG OF A NON-ESPERANTO SOURCE (the editor 2026-11-18: the legitaj-fontoj page should mark Volapük and Ido journals by their language, for example (en Volapuko), and do the same for every planned-language journal that is not in Esperanto): each item's
    # main language from the newest language table (as tools/genizo-osr-list.py), else the item table's «none: ‹language›»
    # in its bpeape cell, else the typed texts' prefix below; a row marked where at least half its items share one planned
    # language other than Esperanto, «(en ‹language›)» after the work's first italic title (else at the end)
    CONLANG = {"volapuk": "Volapuko", "ido": "Ido", "occidental": "Okcidentalo", "novial": "Novialo",
               "latino-sine-flexione": "Latino sine flexione", "interlingua": "Interlingvao", "idiom-neutral": "Idiom Neutral"}
    BYNAME = {"volapük": "volapuk", "volapuk": "volapuk", "ido": "ido", "occidental": "occidental", "novial": "novial",
              "latino sine flexione": "latino-sine-flexione", "interlingua": "interlingua", "idiom neutral": "idiom-neutral"}
    # (not «vpfb-»: the Facebook group's texts are about Volapük in German, Russian, Catalan and Esperanto as often as in it)
    PREFIX = (("cosmoglotta-", "occidental"), ("german-occidentalist-", "occidental"))
    lt = sorted(glob.glob(os.path.join(G, "OCR-TEXT-LANGUAGES-20*.tsv")))
    LMAIN = {}
    if lt:
        for l in open(lt[-1], encoding="utf-8"):
            x = l.rstrip("\n").split("\t")
            if l.startswith("#") or len(x) < 2 or x[0] == "item" or not x[1].strip(): continue
            LMAIN[x[0]] = x[1].split(",")[0].strip()
    def lang_of(it):
        if it in LMAIN: return LMAIN[it]
        m = re.match(r"none:\s*([^;(]+)", (table.get(it, {}).get("bpeape") or "").strip())
        if m and m.group(1).strip().lower() in BYNAME: return BYNAME[m.group(1).strip().lower()]
        return next((lg for p, lg in PREFIX if it.startswith(p)), "")
    def with_lang(title, its):
        if not its or "(en " in title: return title
        c = collections.Counter(lang_of(i) for i in its)
        lg, n = c.most_common(1)[0]
        if lg not in CONLANG or 2 * n < len(its): return title
        tag = f" (en {CONLANG[lg]})"
        m = re.search(r"\*[^*]+\*", title)
        return title[:m.end()] + tag + title[m.end():] if m else title + tag
    for s in sorted(agg, key=fold):
        a = agg[s]
        ks = sorted({KIND.get((table.get(it, {}).get("kind") or "").strip(), "") for it in a["items"]} - {""})
        kind = " kaj ".join(ks) if ks else "—"
        # an organ's issues after the 1914 cutoff count as secondary for the period (Amerika Esperantisto 1915–1916): said so
        if ks == ["primara", "sekundara"]:
            sy = [int(m.group(1)) for it in a["items"] if (table.get(it, {}).get("kind") or "").strip() == "SECONDARY"
                  for m in [re.search(r"(1[6-9]\d\d|20\d\d)", table.get(it, {}).get("year") or "")] if m]
            if sy and min(sy) > 1914: kind = "primara; sekundara post 1914"
        P.append(f"| {s} | {with_bp(with_lang(eo.get(s, s), a['items']), a['items'])} | {kind} | {yrs(a['years'] or sigyear(s))} | {len(a['sitems'] if staged else a['items'])} | {sp(a['slines'] if staged else a['lines'])} |"
                 # THE SINTER TABLE'S LABEL FROM ITS SINTER ITEMS (Miles, 2026-12-09; the editor: VpbZen, 110 of its 312 items at
                 # sinter, read «0.1 cupel 0.2 dowse (parte)» here, the stages of its other items): a split run's label in this table
                 # is worked out from its items at sinter now, as the tables below each take their own stage's items
                 + (f" {SS.etapo([i for i in a['items'] if _now.get(i) == 'sinter'] or a['items'], hist) or '—'}{part(s)} |" if staged else ""))
    if staged:
        for k in sorted(smin):   # (the texts at sinter without a siglum, a row a kind)
            its = smin[k]; nt = len({SS.unit_of(i, _tr) for i in its})
            ys = [int(m.group(1)) for i in its for m in [re.search(r"(1[6-9]\d\d|20\d\d)", table.get(i, {}).get("year") or "")] if m]
            P.append(f"| — | aliaj fontoj sen siglo: {sp(nt)} {'titolo' if nt == 1 else 'titoloj'} | {KIND.get(k, '—')} | {yrs(ys)} | "
                     f"{sp(len(its))} | {sp(sum(nosig[i] for i in its))} | {SS.etapo([i for i in its if i in _now], hist) or '—'} |")
        # the sources below sinter, one table a stage, each source by its siglum or title key, its items at that stage now
        now = {it: l[-1][1] for it, l in hist.items() if l}
        HEAD = {"dowse": "## Etapo dowse: legitaj, ankoraŭ ne kunfanditaj en la profilojn",
                "cupel": "## Etapo cupel: OSR-teksto preta, ankoraŭ ne legita",
                "blank": "## Etapo blank: tenataj, ankoraŭ sen OSR-teksto"}
        # a source with a signed siglum its own row, by the sigla as they stand now (not as at the snapshot: Miles folded 40
        # signed rows in after it, 2026-11-11); the rest, without a siglum, consolidated into one row a kind (the editor,
        # 2026-11-11: minor sources at one stage and with no siglum consolidated firmly,
        # though in the end everything with a siglum gets its own entry)
        signed = {row["siglum"] for _, row, _ in sigla.load() if row.get("status") == "signed"}
        trows = SS.table()
        # WORDS AND FACTS BELOW SINTER (the editor 2026-11-18 12:5x: the sinter table's heading gives fontoj, eroj, vortoj and
        # faktoj; the cupel table shows only sources and items and should also show words and facts, and words above all: read as the
        # dowse table, which has facts, and the cupel table, which has none): an item's words, every whitespace token of its
        # text (sources/ocr-preferred/ or born-digital-text/, the triage's count); a dowse item's facts, its lines in the
        # facts files by their locator's key where it is harvested (held at dowse by the smelt freeze), else the lines of the
        # filed whole returns whose page lists name it (before the harvest's dedupe)
        _wc = {}
        def words(it):
            if it not in _wc:
                # (a ¶-numbered copy, «‹item›.numbered», is kept in ocr-work/: 2026-12-09)
                p = next((x for x in (os.path.join(G, "sources", sub, it + ".txt") for sub in ("ocr-preferred", "born-digital-text", "ocr-work"))
                          if os.path.exists(x)), "")
                _wc[it] = len(open(p, encoding="utf-8", errors="replace").read().split()) if p else 0
            return _wc[it]
        bykey_all = {(r.get("key") or "").strip(): it for it, r in table.items() if (r.get("key") or "").strip()}
        tagged = {r[0] for r in rows if r[8]}
        harvested = {it for it, _k, src, _h in items if src in tagged}
        item_lines = collections.Counter()
        for r in rows:
            for l in open(os.path.join(G, "profiles", "by-source", f"{r[0]}-dowse.md"), encoding="utf-8"):
                if not l.startswith("- $$$"): continue
                m = re.search(r" · ([A-Za-z0-9._-]+), (?:PDF \d|¶ ?\d|l\. ?\d)", l)
                if m and m.group(1) in bykey_all: item_lines[bykey_all[m.group(1)]] += 1
        ret = []   # (the items a filed whole return's page list names, its lines)
        for d in glob.glob(os.path.join(D, "*")):
            if not os.path.isdir(d): continue
            names = set(os.listdir(d))
            for n in names:
                m = re.match(r"facts-pages-(.+?-\d+)\.txt$", n)
                if not m or f"facts-return-{m.group(1)}.md" not in names: continue
                seen = {t.group(1) for l in open(os.path.join(d, n), encoding="utf-8", errors="replace")
                        for t in [re.match(r"=== teksto: (.+?) ===\s*$", l)] if t}
                if not seen and "brief-config.json" in names:
                    import json
                    try: tx = json.load(open(os.path.join(d, "brief-config.json"), encoding="utf-8")).get("texts", [])
                    except ValueError: tx = []
                    if isinstance(tx, str): tx = re.findall(r"'([^']+)'", tx)
                    seen = {os.path.basename(x)[:-4] if x.endswith(".txt") else os.path.basename(x) for x in tx}
                k = sum(1 for l in open(os.path.join(d, f"facts-return-{m.group(1)}.md"), encoding="utf-8", errors="replace")
                        if l.startswith("- $$$"))
                ret.append((seen, k))
        for stage in ("dowse", "cupel", "blank"):
            groups, minor = collections.defaultdict(list), collections.defaultdict(list)
            for it, s in now.items():
                if s != stage or it in _second: continue   # a second copy of a text further on (above)
                u = SS.unit_of(it, trows)
                if u in signed: groups[u].append(it)
                else: minor[KIND.get((table.get(it, {}).get("kind") or "").strip(), "—")].append(it)
            if not groups and not minor: continue
            n_minor = len({SS.unit_of(i, trows) for v in minor.values() for i in v})
            its_all = [i for v in groups.values() for i in v] + [i for v in minor.values() for i in v]
            extra = ""
            if stage in ("dowse", "cupel"): extra += f", {sp(sum(words(i) for i in its_all))} vortoj"
            if stage == "dowse":
                unh = {i for i in its_all if i not in harvested}
                extra += f", {sp(sum(item_lines[i] for i in its_all if i in harvested) + sum(k for s_, k in ret if s_ & unh))} faktoj"
            P += ["", HEAD[stage], "", f"**{len(groups) + n_minor} fontoj, {sp(len(its_all))} eroj{extra}.**", "",
                  "| Siglo | Fonto | Speco | Jaroj | Eroj | Etapo |", "|---|---|---|---|---|---|"]
            def row(label, title, its, kind=None):
                ks = [kind] if kind else sorted({KIND.get((table.get(i, {}).get("kind") or "").strip(), "") for i in its} - {""})
                ys = [int(m.group(1)) for i in its for m in [re.search(r"(1[6-9]\d\d|20\d\d)", table.get(i, {}).get("year") or "")] if m]
                return f"| {label} | {title.replace('|', '/')} | {' kaj '.join(ks) or '—'} | {yrs(ys or sigyear(label))} | {sp(len(its))} | {SS.etapo(its, hist) or '—'}{part(label) if label != '—' else ''} |"
            for u in sorted(groups, key=fold):
                its = groups[u]
                title = eo.get(u) or next(((table.get(i, {}).get("title") or "").strip() for i in its if (table.get(i, {}).get("title") or "").strip()), u)
                P.append(row(u, with_bp(with_lang(title, its), its), its))
            for k in sorted(minor, key=fold):
                its = minor[k]
                nt = len({SS.unit_of(i, trows) for i in its})
                P.append(row("—", f"aliaj fontoj sen siglo: {sp(nt)} " + ("titolo" if nt == 1 else "titoloj"), its, None if k == "—" else k))
    P += ["", END]
    pp = os.path.join(ROOT, "published", "genizo", "pages", "legitaj-fontoj.md")
    if os.path.isdir(os.path.dirname(pp)):
        old = open(pp, encoding="utf-8").read() if os.path.exists(pp) else ""
        if BEGIN in old and END in old:
            new = old[:old.index(BEGIN)] + "\n".join(P) + old[old.index(END) + len(END):]
        else:   # the first time with the marks: the editor's prose kept, the old generated note and list replaced
            head = old.split("\n**", 1)[0] if old else "\n".join(INTRO)
            head = head.replace("<!-- GENERATED by tools/dowse-done.py after every harvest. Do not edit here. -->\n\n", "")
            head = re.sub(r" Ankoraŭ ne listigitaj: \d+ fontoj legitaj per la pli frua metodo aŭ relegotaj\.", "", head)
            new = head.rstrip("\n") + "\n\n" + "\n".join(P) + "\n"
        new = page_date.stamp(old, new)   # «_Aktualigita: …_», the day the list last changed (2026-10-31)
        open(pp, "w", encoding="utf-8").write(new)
        # (the page is on the site, page 125: a changed list is put to the editor for Miles's push, as the Siglaro's)
        print(("NOTE the read-sources page (published/genizo/pages/legitaj-fontoj.md) CHANGED: ask the editor whether to push it "
               "(Miles: genizo-push.py legitaj-fontoj)") if new != old else "the read-sources page unchanged: nothing to push")
    print(f"the dowsed list: {len(rows)} sources, {len(items)} items, {sum(r[4] for r in rows):,} tokens → "
          f"{os.path.relpath(os.path.join(D, 'DOWSED-LATEST.md'), ROOT)}, DOWSED-ITEMS-LATEST.tsv")
    return 0

if __name__ == "__main__":
    sys.exit(main())
