#!/usr/bin/env python3
"""Smelt S5, step 4: the fix reader for the line faults (the smelt runbook, S5; the editor, 2026-10-17 16:5x).

    tools/smelt-fix.py --prep <tag>     the pieces, pooled across sources: smelt/FIX-BRIEF-<tag>--p01.md … (the pages cut
                                        in) and --l01.md … (the line alone; 2026-11-13), and FIX-KEYS-<tag>.tsv
    tools/smelt-fix.py --apply <tag>    the filed returns, smelt/FIX-RETURN-<tag>--p01.md …, into each source's settings,
                                        once every piece's return is filed

--prep: every fault of smelt/FAULTS-TRIAGE-<tag>.tsv routed «line» and still «to do»; for each, the lines it cites
(L‹n› of smelt/<stem>/PROFILE-FROZEN-<tag>.md), traced to the reader's own line in the source's returns (a copy,
«⟦kopio el X⟧», to the line it was copied from), keyed by a piece of its fact that only that line holds; grouped by the
source, each brief with the fault, the fix wanted and the lines in full, and the source text to reread the page in (a
fault is fixed from the page, never from the line alone). A line that cannot be keyed is listed in the brief's head and
left out. --apply: each return's verdicts, line by line: ANSTATAŬIGU (the first new line replaces the old,
«replace_lines» [key, line, return]; any further line, a split, goes to «extra_lines»), FORIGU (the line is the sum of
others or no fact: «drop_keys»), SAMA (no change); a new line in the act form of a plan pair goes in as the plan's facts line (plan_form, 2026-11-21).
Writes dowse/<source>/facts-config.json (the settings, tracked by
git) and prints what it wrote; then reassemble the source and harvest. Create-only for the briefs; --apply refuses a
return already applied (the settings record «s5_applied»). Ezri, 2026-10-17.

--round N (N ≥ 2; 2026-11-14, the editor, to the S5 of 2026-11-09s's last piles): a further round over faults no
fix reader has read yet, never a fault read before (the runbook: one round per smelt, never looped). It takes the «line»
faults still «to do» and also the «tool» faults the triage sent «to the line reader» (a pair a tool cannot judge, a date,
issue or page fault behind a label), each told the fix wanted for its pattern (ROUND_FIX). Its files carry «-rN»:
FIX-KEYS-<tag>-rN.tsv, FIX-BRIEF-<tag>-rN--p01.md …, FIX-RETURN-<tag>-rN--p01.md …, «s5_applied» «<tag>-rN»; --apply
--round N marks both kinds of row done. A line of a hand file or one of our own documents (no settings) is left out and
listed, as in the first round: a hand file's faults are fixed by hand against its pages, our documents' go to the
our-documents pass (the runbook, S5, «A mixed profile»).

--label L (2026-11-17): a later batch under a closed tag, its triage smelt/FAULTS-TRIAGE-<tag>-L.tsv
(tools/smelt-faults.py --stems … --label L); every file of this tool and the «s5_applied» mark carry «<tag>-L».

--apply <tag> --round N --hand --held (2026-12-06): the hand lines an earlier --hand apply refused because their file had
uncommitted changes, applied once git status shows the file clean; their rows of FIX-HAND-APPLIED rewritten in place."""
import bisect, csv, functools, importlib.util, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
S = os.path.join(G, "smelt")
REF = re.compile(r"\bL(\d+)\b")
ROUND = int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 1
HAND = "--hand" in sys.argv
# --label L (2026-11-17 22:3x; the editor): a later batch under a closed tag (tools/smelt-faults.py --stems …
# --label L). Its triage is FAULTS-TRIAGE-<tag>-L.tsv, its stems that triage's people; its briefs, keys, returns and the
# settings' «s5_applied» mark carry «<tag>-L» (so a source an earlier batch applied under <tag> is not refused); the
# frozen profiles stay smelt/<stem>/PROFILE-FROZEN-<tag>.md.
LABEL = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else None
def lt(tag):
    """The tag with the batch's label: «<tag>-L», or «<tag>» with no --label."""
    return f"{tag}-{LABEL}" if LABEL else tag
def ft(tag):
    """The tag as this round's files carry it: «<tag>» in the first round, «<tag>-rN» after, «<tag>-rNh» for the hand
    files of round N (--hand); each with the batch's label first (--label)."""
    return lt(tag) if ROUND < 2 else f"{lt(tag)}-r{ROUND}" + ("h" if HAND else "")
# the fix wanted, for a «tool» fault the triage sent to the line reader (round 2 on; its own fix column names a tool)
ROUND_FIX = {
    "duplicate": "Judge the pair against the page. If the lines say one fact, FORIGU the poorer (a copy, an unreadable date, the "
                 "shorter) and name the line kept; if they say two facts, SAMA for each, or ANSTATAŬIGU so that each stands "
                 "alone and the two differ.",
    "siglum-place": "Check the line's date, issue and page against the page and correct them (ANSTATAŬIGU); the siglum itself "
                    "is the tool's and stays. SAMA if the page bears them out.",
    # 2026-11-17, the S5 of batch 1 (2026-11-16s): the patterns the triage sent to the line reader for the first time
    "grouping": "Judge the lines against the page. If they tell one fact under different kinds or objects, ANSTATAŬIGU the "
                "poorer so that its kind and object agree with the better line; if they tell two facts, SAMA for each.",
    "unreadable-date": "Write the line's date in the dates' form (YYYY, YYYY-MM, YYYY-MM-DD; a plan «post …☞» or «dum aŭ post …☞»), "
                       "the source's own words for it moved into the labels (ANSTATAŬIGU). SAMA if the date already stands so.",
    "unconfirmed-field": "Where no search stands behind the field «stato: ne konfirmita», or a later line shows the plan done, "
                         "ANSTATAŬIGU the line without the field (the later line named in the labels).",
    "note-lref": "The note cites «L‹n›», another reader's numbering: ANSTATAŬIGU the note so that it names the line it means "
                 "by its anchor and locator, or drops the reference.",
}
def to_reader(r):
    """A triage row this round's reader takes: «line» and «to do»; from round 2 also «tool» and «to the line reader»."""
    return len(r) == 6 and ((r[2] == "line" and r[5].startswith("to do"))
                            or (ROUND >= 2 and r[2] == "tool" and r[5].startswith("to the line reader")))

def load_faults(tag):
    spec = importlib.util.spec_from_file_location("sf", os.path.join(ROOT, "tools", "smelt-faults.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    stems = None
    if LABEL:   # the batch's people: those of its triage
        stems = {r[0].rsplit("-", 1)[0] for r in csv.reader(open(os.path.join(S, f"FAULTS-TRIAGE-{lt(tag)}.tsv"), encoding="utf-8"), delimiter="\t")
                 if len(r) == 6 and not r[0].startswith("#") and r[0] != "id"}
    return {f["id"]: f for f in m.faults(tag, stems)}

def brief_config(source, items):
    """The source's name and texts for the brief: its brief-config.json; else (the sources read from their own lists, with no
    brief: the Annuaire of 1901, the Oficiala Jarlibro, the Tutmonda Jarlibro, Zamenhof's Adresaro; 2026-11-13, the prep of
    2026-11-09s stopped on the Tutmonda Jarlibro) the title from facts-config.json's header and, for texts, the files of
    the items the faults' lines cite, by the item table's keys (OCR-ITEM-KEYS.tsv)."""
    p = os.path.join(G, "dowse", source, "brief-config.json")
    if HAND:   # a hand file or one of our documents: its title from its own first heading
        hp = os.path.join(G, "profiles", "by-source", f"{source}.md")
        title = next((re.sub(r"^#\s*", "", l).strip() for l in open(hp, encoding="utf-8") if l.startswith("# ")), source)
    elif os.path.exists(p): return json.load(open(p, encoding="utf-8"))
    else:
        fc = json.load(open(os.path.join(G, "dowse", source, "facts-config.json"), encoding="utf-8"))
        title = re.sub(r"^#\s*", "", (fc.get("header") or source).split("\n")[0]).split(": faktoj")[0]
    keys = {}
    for l in open(os.path.join(G, "OCR-ITEM-KEYS.tsv"), encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if not l.startswith(("#", "item\t")) and len(c) > 1: keys[c[1]] = c[0]
    texts = []
    for _pat, _pr, _fx, _f, ls in items.values():
        for _n, _l, loc, _copy in ls:
            m = re.match(r"([A-Za-z0-9._-]+), (?:PDF|¶)", loc or "")
            if not m: continue
            for cand in (m.group(1), keys.get(m.group(1), "")):
                hit = next((f"sources/{d}/{cand}.txt" for d in ("ocr-preferred", "ocr-work", "born-digital-text")
                            if cand and os.path.exists(os.path.join(G, "sources", d, f"{cand}.txt"))), None)
                if hit:
                    if hit not in texts: texts.append(hit)
                    break
    return {"source": title, "texts": texts}

def fields(l):
    """A profile line -> (fact, anchor, locator, source file, copied-from or None)."""
    ps = l.split(" · ")
    src = (re.search(r"⟵ `([^`]+)`", l) or [None, ""])[1]
    copy = (re.search(r"⟦kopio el ([^⟧]+)⟧", l) or [None, None])[1]
    loc = next((p for p in ps if re.search(r", (?:PDF|¶) \d", p)), "")
    # the fact is the field after the kind, or after the date where a line has no kind field (2026-11-14: read as
    # ps[2] always, a kindless line gave its locator as the anchor, and a drop key «privat-historio-1927-vol2, PDF»)
    i = 2 if len(ps) > 1 and re.fullmatch(r"\{[^{}]*\}", ps[1].strip()) else 1
    fact = re.sub(r"^\*\*\([^)]*\)\*\* ", "", ps[i]) if len(ps) > i + 3 else ""
    anchor = ps[i + 1] if len(ps) > i + 3 else ""
    return fact, anchor, loc, src, copy

def raw_lines(source):
    D = os.path.join(G, "dowse", source)
    cfg = json.load(open(os.path.join(D, "facts-config.json"), encoding="utf-8"))
    out = []
    for r in cfg["returns"]:
        out += [(r, l.rstrip("\n")) for l in open(os.path.join(D, r), encoding="utf-8") if l.startswith("- $$$")]
    for part in ("extra_lines", "restore"):
        out += [(part, l) for l in cfg.get(part, []) if l.startswith("- $$$")]
    return out

_JOIN = {}

def lines_with(k, raws):
    """[(return, line)] of the raw lines holding k, at most two (one line alone, or more), or all where all=True is not
    needed: searched in the source's lines joined as one text (2026-12-22: the giants' 27,000 lines against each source,
    line by line, ran past ten minutes; the same answers in seconds)."""
    if id(raws) not in _JOIN:
        at, n = [], 0
        for _r, l in raws: at.append(n); n += len(l) + 1
        _JOIN[id(raws)] = ("\n".join(l for _r, l in raws) + "\n", at, raws)
    text, at, _keep = _JOIN[id(raws)]
    if "\n" in k: return []
    out, p = [], text.find(k)
    while p >= 0:
        i = bisect.bisect_right(at, p) - 1; out.append(raws[i])
        p = text.find(k, at[i] + len(raws[i][1]) + 1)
    return out

def key_for(fact, anchor, raws):
    """The shortest piece of the fact (or of the anchor) that one raw line alone holds: (key, return) or (None, None)."""
    for text in (fact, anchor.replace("‹", "«").replace("›", "»"), anchor):
        for n in (60, 45, 30):
            k = text[:n].strip()
            if len(k) < 20: continue
            if re.match(r"^`?[A-Za-z0-9._-]+`?, (?:PDF|¶)", k): continue   # a locator piece, never a key
            hits = lines_with(k, raws)
            if len(hits) == 1: return k, hits[0][0]
    return None, None

_ENTS = {}


def chained_key(fact, anchor, source, raws):
    """(key, return) of the replace_lines entry whose new line holds the profile line's fact (or anchor): the shortest piece,
    60, 45 or 30 characters, that one entry's line alone holds, and that no raw line holds but the one the entry replaces
    (a twin's raw line holding it too means the reader may have seen the twin, which key_for then keys); (None, None) if
    none (build debt m20, 2026-12-08)."""
    if source not in _ENTS:
        cfg = json.load(open(os.path.join(G, "dowse", source, "facts-config.json"), encoding="utf-8"))
        es = [e for e in cfg.get("replace_lines", []) if len(e) > 2 and isinstance(e[1], str)]
        _ENTS[source] = [(e, l) for e in es for l in [e[1].replace("\n", " ")]]
    for text in (fact, anchor.replace("‹", "«").replace("›", "»"), anchor):
        for n in (60, 45, 30):
            k = text[:n].strip()
            if len(k) < 20 or re.match(r"^`?[A-Za-z0-9._-]+`?, (?:PDF|¶)", k): continue
            hits = [e for e, _l in lines_with(k, _ENTS[source])]
            if len(hits) > 1: break    # several entries hold it: this text decides nothing
            if len(hits) == 1:
                e = hits[0]
                if all(e[0] in l for r, l in lines_with(k, raws)): return e[0], e[2]
                break
    return None, None


def chain_warnings(cfg, written_entries):
    """The check after --apply (build debt m20): a new entry whose key stands in another return's entry's line, so that the
    assembler may apply it to the line that entry wrote, or to its twin."""
    out = []
    for e in written_entries:
        for o in cfg.get("replace_lines", []):
            if o is not e and len(o) > 2 and o[2] != e[2] and isinstance(o[1], str) and e[0] in o[1]:
                out.append(f"  WARNING, a chain: the new key «{e[0][:50]}» ({e[2]}) stands in the line of an entry of {o[2]}: {o[1][:90]}")
    return out


# THE FAULTS ON THE SAME LINES, TOGETHER (2026-12-22, the giants' S5): a triage row «same-lines», route «none», its fix
# «‹fault›: ‹the words›», is a fault whose lines all stand in another's; its words go beneath that fault's in the brief,
# so one reader judges the line once and no two verdicts meet on it
GUESTS = {}

def prep(tag):
    faults = load_faults(tag)
    for r in csv.reader(open(os.path.join(S, f"FAULTS-TRIAGE-{lt(tag)}.tsv"), encoding="utf-8"), delimiter="\t"):
        if len(r) == 6 and r[1] == "same-lines" and (m := re.match(r"⇒ (\S+): (.*)$", r[4])): GUESTS.setdefault(m.group(1), []).append(m.group(2))
    tri = [r for r in csv.reader(open(os.path.join(S, f"FAULTS-TRIAGE-{lt(tag)}.tsv"), encoding="utf-8"), delimiter="\t")
           if r and not r[0].startswith("#") and to_reader(r)]
    by_src, keys, unkeyed, rawc = {}, [], [], {}
    for fid, pat, route, problem, fix, state in tri:
        f = faults.get(fid)
        if not f: continue
        if route == "tool": fix = ROUND_FIX.get(pat, state.split(": ", 1)[-1])
        for n in dict.fromkeys(int(x) for x in REF.findall(" ".join(f["text"]))):
            l = f["line"].get(n)
            if not l: continue
            fact, anchor, loc, srcfile, copy = fields(l)
            source = srcfile.replace("-dowse.md", "")
            if not os.path.exists(os.path.join(G, "dowse", source, "facts-config.json")):
                unkeyed.append((fid, n, f"no settings for {srcfile} (an older file, fixed by hand)")); continue
            if source not in rawc: rawc[source] = raw_lines(source)   # read once (2026-12-22: setdefault read it at every line)
            raws = rawc[source]
            # A LINE AN EARLIER ENTRY WROTE (build debt m20; batch 10's S5 (f), 2026-12-05: five fixes misfired, mended by
            # hand): where the line the reader saw is the output of a replace_lines entry, the key is that entry's own key
            # and return, so --apply rewrites that entry (its «an entry of this key and return written before» rule) in
            # place of adding one whose key, the corrected words, can fall on the twin's raw line
            k, ret = chained_key(fact, anchor, source, raws)
            if not k: k, ret = key_for(fact, anchor, raws)
            if not k: unkeyed.append((fid, n, "no piece of the fact found in one reader's line alone")); continue
            keys.append((fid, f["stem"], n, source, ret, k))
            by_src.setdefault(source, {}).setdefault(fid, (pat, problem, fix, f, []))[4].append((n, l, loc, copy))
    if not by_src:
        # round 2 on (2026-11-21, batch 2's S5): every line still «to do» left out (no settings, or no piece found), so
        # no pieces; the lines left out are still written, for --round N --hand
        if unkeyed: write_left(ft(tag), unkeyed, faults)
        sys.exit("nothing to prepare: no «line» fault still «to do» could be keyed")
    tag0, tag = tag, ft(tag)   # from here on, this round's files
    kp = os.path.join(S, f"FIX-KEYS-{tag}.tsv")
    # «--again» (the runbook's P5: no raw removal): this tool rewrites its own briefs and keys, only while git does not
    # track them and no return is filed for the tag
    again = "--again" in sys.argv
    import subprocess
    def blocked(p):
        if not os.path.exists(p): return None
        if not again: return "exists"
        if subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", os.path.relpath(p, ROOT)], capture_output=True).returncode == 0: return "is tracked"
        return None
    if any(f.startswith(f"FIX-RETURN-{tag}-") for f in os.listdir(S)): sys.exit("refusing: a return of this tag is filed")
    # «--» right after the tag (2026-11-17: «FIX-BRIEF-<tag>-» alone also took another batch's or round's briefs, «<tag>-b3--…»)
    old = [os.path.join(S, f) for f in os.listdir(S) if f.startswith(f"FIX-BRIEF-{tag}--")]
    for p in [kp] + old:
        why = blocked(p)
        if why: sys.exit(f"refusing: {os.path.relpath(p, ROOT)} {why}" + ("" if again else " (--again rewrites this tool's own files)"))
    with open(kp, "w", encoding="utf-8") as fh:
        fh.write("fault\tperson\tL\tsource\treturn\tkey\n" + "".join("\t".join(map(str, k)) + "\n" for k in keys))
    for p in old: os.remove(p)   # this tool's own pieces of the tag, untracked (blocked() checked), rewritten below
    write_pieces(tag, by_src, unkeyed)
    if unkeyed: print(f"not keyed, left out ({len(unkeyed)}): " + "; ".join(f"{a} L{b}" for a, b, c in unkeyed))
    # every round (2026-11-21, batch 2's S5: round 1 wrote none, so its --apply marked «done» 59 faults with 79 lines left
    # out, 43 of them in hand files the hand round then never saw); --apply marks such a fault «part done»
    if unkeyed: write_left(tag, unkeyed, faults)

def write_left(tag, unkeyed, faults):
    """The lines left out, for their own routes (a hand file by hand against its pages, our documents to the
    our-documents pass): smelt/FIX-LEFT-<tag>.tsv (round 1) or -rN.tsv, create-only (2026-11-14; round 1 too since
    2026-11-21). --round N --hand reads both."""
    lp = os.path.join(S, f"FIX-LEFT-{tag}.tsv")
    if os.path.exists(lp): print(f"not rewritten: {os.path.relpath(lp, ROOT)} exists"); return
    with open(lp, "w", encoding="utf-8") as fh:
        fh.write("fault\tL\twhy\tline\n")
        for a, b, c in unkeyed:
            fh.write(f"{a}\t{b}\t{c}\t{(faults[a]['line'].get(b) or '').strip()}\n")
    print(f"the lines left out: {os.path.relpath(lp, ROOT)}")

# THE PIECES (2026-11-13; the editor 20:1x, on smelt/S5-FIX-OPTIONS-2026-11-09s.md: the briefs of 2026-11-09s came to
# 11.2 MB, one a source, each reader told to find its pages in whole texts): the faults whose fix needs only the line (the
# wrong kind, the voice mark, «far», the object, a group reference, «[ĝenerala]», our note) go to line-only pieces with no
# page; the rest to page pieces, each page cut from the text by the tool and given once, with the lines on it beneath. A
# fault stays whole in one piece; a piece is about PIECE_LINES lines (LINE_PIECE_LINES for the line-only). Names:
# FIX-BRIEF-<tag>-<source>--p01.md (page), --l01.md (line); returns FIX-RETURN-<tag>-<source>--p01.md and so on.
LINE_ONLY = {"kind", "voice", "agent", "object", "group-ref", "general", "our-note"}
PIECE_LINES, LINE_PIECE_LINES, PAGE_CAP = 60, 150, 7000
_TEXTS, _MARKS = {}, {}

def item_text(item, cfg):
    """The text file of a locator's item: by the item table's keys, then the source's own texts; or None."""
    if not KEYS:
        for l in open(os.path.join(G, "OCR-ITEM-KEYS.tsv"), encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if not l.startswith(("#", "item\t")) and len(c) > 1: KEYS[c[1]] = c[0]
    for cand in (item, KEYS.get(item, "")):
        if not cand: continue
        for d in ("ocr-preferred", "ocr-work", "born-digital-text"):
            p = os.path.join(G, "sources", d, f"{cand}.txt")
            if os.path.exists(p): return p
        for x in cfg.get("texts", []):
            if os.path.basename(x)[:-4] == cand: return os.path.join(G, x)
        # the Tekstaro de Esperanto's HTML, in the ribose tree beside carney (2026-12-03: the Leteroj de Zamenhof, cited
        # «leteroj-de-zamenhof-waringhien.html, l. N» by the hand files of 2026-09)
        p = os.path.join(TEKSTARO, cand)
        if cand.endswith(".html") and os.path.exists(p): return p
    return None

TEKSTARO = os.path.join(os.path.dirname(ROOT), "tekstaro_de_esperanto_html_sen_streketoj", "tekstoj")

KEYS = {}
NOPLACE = []

def cut_page(path, kind, n):
    """The page (or the paragraph) N of a text: «=== page N ===» to the next mark; a paragraph of a typed text by its
    «=== ¶ N ===» mark, else the N-th block between blank lines. None if not found. Cut at PAGE_CAP characters."""
    if path not in _TEXTS: _TEXTS[path] = open(path, encoding="utf-8", errors="replace").read()
    t = _TEXTS[path]
    if kind == "l.":   # a text cited by its line: the line and five either side, numbered, an HTML's tags taken off
        ls = t.split("\n")
        if not 0 < n <= len(ls): return None
        strip = (lambda x: re.sub(r"<[^>]*>", "", x)) if path.endswith(".html") else (lambda x: x)
        s = "\n".join(f"l. {i + 1}: {strip(ls[i]).strip()}" for i in range(max(0, n - 6), min(len(ls), n + 5)) if strip(ls[i]).strip())
        return s if len(s) <= PAGE_CAP else s[:PAGE_CAP] + " …⟦tranĉita⟧"
    if path not in _MARKS:   # each text's page marks found once (2026-12-22)
        ms = list(re.finditer(r"=== (?:page|¶) (\d+) ===", t)); _MARKS[path] = {}
        for i, x in enumerate(ms): _MARKS[path].setdefault(x.group(1), (x.end(), ms[i + 1].start() if i + 1 < len(ms) else len(t)))
    m = _MARKS[path].get(str(n))
    if m: s = t[m[0]:m[1]].lstrip()
    elif kind == "¶":
        blocks = [b for b in re.split(r"\n\s*\n", t) if b.strip()]
        s = blocks[n - 1] if 0 < n <= len(blocks) else None
    else: s = None
    if s is None: return None
    s = s.strip()
    return s if len(s) <= PAGE_CAP else s[:PAGE_CAP] + " …⟦tranĉita⟧"

def write_pieces(tag, by_src, unkeyed):
    """The pieces, pooled across sources: the faults in source order (and, for the page pieces, by their first page), a
    piece filled to about PIECE_LINES lines (LINE_PIECE_LINES line-only), a fault never split; each fault names its source.
    Writes FIX-BRIEF-<tag>--p01.md … and --l01.md …"""
    tpl_line = "`- $$$ NOMO $$$ (kvalifiko) **dato** · {speco: objekto} · fakto · ankro · lokindiko · [?] · voĉo (etikedoj)`"
    kinds = os.path.join(G, "ocr", "method", "EVENT-KINDS-PROPOSAL-2026-10-13.md")
    tmpl = os.path.join(G, "ocr", "method", "DOWSE-TEMPLATE-FACTS-READING-BRIEF-EO-2026-10-13.md")
    fino = os.path.join(G, "dowse", "_FINO.txt")
    # («l. N» too, a born-digital text cited by its line, «leteroj-de-zamenhof-waringhien.html, l. 2490»: such a locator gave
    # no page and no «not found», and the reader of batch 5's round 2 went looking for the text; 2026-12-03)
    place = lambda s: (m.group(1), m.group(2), int(m.group(3))) if (m := re.search(r"([A-Za-z0-9._-]+), (PDF|¶|l\.) ?(\d+)", s or "")) else None
    cfgs = {s: brief_config(s, items) for s, items in by_src.items()}
    srcl = {}
    def src_lines(source):
        if source not in srcl:
            fp = os.path.join(G, "profiles", "by-source", f"{source}.md" if HAND else f"{source}-dowse.md")
            srcl[source] = [x.rstrip("\n") for x in open(fp, encoding="utf-8") if x.startswith("- $$$")] if os.path.exists(fp) else []
        return srcl[source]
    by_place = {}
    def on_page(source, item, kind, n):   # the source's lines by their place, once a source (2026-12-22)
        if source not in by_place:
            by_place[source] = {}
            for x in src_lines(source): by_place[source].setdefault(place(x), []).append(x)
        return by_place[source].get((item, kind, n), [])
    tot = {"p": [0, 0, 0, 0], "l": [0, 0, 0, 0]}
    for mode in ("p", "l"):
        mine = [(s, fid, v) for s in sorted(by_src) for fid, v in by_src[s].items() if (v[0] in LINE_ONLY) == (mode == "l")]
        if mode == "p": mine.sort(key=lambda x: (x[0], min((place(loc) or ("", "", 0)) for _n, _l, loc, _c in x[2][4])))
        cap = PIECE_LINES if mode == "p" else LINE_PIECE_LINES
        pieces, cur, cn = [], [], 0
        for x in mine:
            if cur and cn + len(x[2][4]) > cap: pieces.append(cur); cur, cn = [], 0
            cur.append(x); cn += len(x[2][4])
        if cur: pieces.append(cur)
        for k, piece in enumerate(pieces, 1):
            name = f"FIX-BRIEF-{tag}--{mode}{k:02d}.md"
            nl = sum(len(v[4]) for _s, _f, v in piece)
            srcs = list(dict.fromkeys(s for s, _f, _v in piece))
            tag0 = re.sub(r"-r\d+h?$", "", tag)   # the triage's name: the tag with the batch's label
            cmd0 = tag0[: -len(LABEL) - 1] if LABEL else tag0
            head = [f"# La ripara legado (smelt S5), {tag}, peco {mode}{k:02d} el {len(pieces)}", "",
                    f"`[tools/smelt-fix.py --prep {cmd0}{f' --label {LABEL}' if LABEL else ''}{f' --round {ROUND}' if ROUND >= 2 else ''}:{nl} linioj de {len(piece)} difektoj el {len(srcs)} fontoj, kiujn la legiloj de smelt trovis kaj Ezri juĝis riparendaj en la linioj (smelt/FAULTS-TRIAGE-{tag0}.tsv). La smelt-gvidlibro, S5, paŝo 4. " + ("La paĝoj estas en la briefo; ne legu la tekstojn." if mode == "p" else "Nur la linioj: neniu paĝo necesas.") + "]`", "",
                    "## La briefo", "",
                    "Vi riparas faktoliniojn de esplora projekto pri la historio de la internaciaj helplingvoj. Uzu nur la ilon Read. Rulu neniujn ŝelajn komandojn, faru neniujn retajn serĉojn, skribu neniujn dosierojn. Via fina mesaĝo estas via raporto. Skribu ĝin en Esperanto.", "",
                    "**La fontoj:** " + "; ".join(f"{s}: {cfgs[s]['source']}" for s in srcs) + ". Ĉiu difekto nomas sian fonton. "
                    + ("**La paĝoj** de la linioj estas sube, sub «La paĝoj», ĉiu unufoje, tranĉitaj el la teksto: riparu laŭ la paĝo, neniam nur laŭ la linio. Ne legu la tekstajn dosierojn; nur por linio, kies paĝo mankas sube, relegu la paĝon en la teksto, kiun la paĝo-noto nomas." if mode == "p"
                       else "Ĉi tiuj difektoj estas en la linio mem (la speco, la voĉo, «far», la objekto, referenco, «[ĝenerala]», nia noto): riparu laŭ la linio, la vortoj de la smelt-legilo kaj la listo de la specoj; neniu paĝo necesas, ne legu la tekstojn."),
                    f"**La specoj de fakto:** `{kinds}`, la sekcio «The list in force». **La formo de linio:** {tpl_line}, kiel en `{tmpl}`, «La linio»; la ankro ses aŭ pli da vortoj de la paĝo, laŭvorte (ŝanĝu ĝin nur, se la difekto estas ĝuste ĝi); la lokindiko kiel en la malnova linio.", "",
                    "**Por ĉiu difekto** sube: la problemo kaj la riparo, kiun la triado proponas (en la angla), kaj la linioj. Por ĉiu linio decidu unu el tri:",
                    "- **ANSTATAŬIGU:** skribu la ĝustan linion, aŭ, por linio, kiu diras du faktojn, la du (aŭ pli) liniojn, ĉiun plena kaj staranta sola. La kapon (NOMO) lasu, kiel en la malnova linio, krom se la difekto estas ĝuste ĝi.",
                    "- **FORIGU:** la linio estas la sumo de aliaj linioj aŭ ne estas fakto; diru, kiuj linioj jam diras ĝin.",
                    "- **SAMA:** " + ("la paĝo montras, ke la linio estas ĝusta; diru kial." if mode == "p" else "la linio estas ĝusta; diru kial."),
                    "Linio, kiu venas el kopio (⟦kopio el NOMO⟧), estas riparata en sia originalo: skribu la linion sub la originala kapo (NOMO de la kopio-marko).",
                    # the editor, 2026-11-14: a plan's two lines both stay (round 2 of 2026-11-09s had dropped 28 of them)
                    "**Plano en du linioj ne estas duoblaĵo** (la redaktoro, 2026-11-14: ambaŭ restas): la anonco kun sia dato («la anonco de plano» en la etikedoj) kaj la plano mem kun dato «post …☞» aŭ «dum aŭ post …☞» venas el unu linio de la legilo; por tia paro skribu SAMA por ambaŭ, neniam FORIGU."]
            if mode == "p":
                head.append("**La aliaj linioj de la sama paĝo** estas listigitaj sub ĉiu paĝo, ĉiuj personoj: antaŭ ol dividi aŭ reskribi linion, kontrolu, ke neniu el ili jam diras la fakton, eĉ sub alia persono; se jes, FORIGU (aŭ ne skribu la duan linion) kaj nomu ĝin.")
            head += ["", "**La formo de la raporto:**", "", "```", "### bourlet-F1", "- L8: ANSTATAŬIGU", "- $$$ BOURLET $$$ **…** · {…} · … · … · … · [?] · 📣 (…)", "- L9: FORIGU (= L12 kaj L13)", "- L10: SAMA (…)", "```", "",
                     f"Fine, en du paŝoj: (1) la tuta raporto kiel unu mesaĝo; (2) en la sama mesaĝo, post la raporto, legu `{fino}` kaj respondu nur per la linio, kiun ĝi petas.", ""]
            body, pages, own = ["## La difektoj", ""], [], set()
            for s, fid, (pat, problem, fix, f, ls) in piece:
                body += [f"### {fid} · {pat}", "", f"- **La fonto:** {s}", f"- **La problemo:** {problem}", f"- **La riparo proponita:** {fix}", f"- **La vortoj de la smelt-legilo:** {' '.join(f['text'])}"]
                body += [f"- **Ankaŭ pri la samaj linioj, alia noto (riparu ambaŭ en unu verdikto):** {g}" for g in GUESTS.get(fid, [])]
                for n, l, loc, copy in ls:
                    pl = place(loc); pk = (s,) + pl if pl else None
                    if mode == "p" and not pl: NOPLACE.append(f"{fid} L{n}: {(loc or '')[:70]}")   # no page given: said, not silent
                    if pk and pk not in pages: pages.append(pk)
                    tag_p = f" (paĝo {pages.index(pk) + 1})" if (mode == "p" and pk) else ""
                    body.append(f"- **L{n}**{f' (kopio el {copy})' if copy else ''}{tag_p}: `` {(l[2:] if l.startswith('- ') else l).split('  ⟵ ')[0]} ``")
                    own.add(fields(l)[0][:40])
                body.append("")
            pg = []
            if mode == "p":
                pg = ["## La paĝoj", ""]
                for q, (s, item, kind, n) in enumerate(pages, 1):
                    path = item_text(item, cfgs[s])
                    txt = cut_page(path, kind, n) if path else None
                    pg += [f"### Paĝo {q}: {item}, {kind} {n} ({s})", ""]
                    pg += ["```", txt, "```"] if txt else [f"⟦La paĝo ne troviĝis en la teksto{(': ' + chr(96) + path + chr(96)) if path else ''}; relegu ĝin tie, se vi povas, aŭ skribu SAMA kun noto.⟧"]
                    tot["p"][2] += 0 if txt else 1
                    others = [x for x in on_page(s, item, kind, n) if fields(x)[0][:40] not in own]
                    if others:
                        # the other lines by their person and fact only (2026-11-13: in full they were 45% of the pieces;
                        # what a reader checks against is the fact, not the anchor or the locator, which the page above gives)
                        pg.append(f"- **La aliaj linioj de ĉi tiu paĝo** ({len(others)}{', la unuaj 15' if len(others) > 15 else ''}; nur la persono kaj la fakto, nur por legi):")
                        pg += [f"  - {(re.match(r'- [$]{3} (.+?) [$]{3}', x) or [None, '?'])[1]}: {fields(x)[0] or x[2:200]}" for x in others[:15]]
                    pg.append("")
            text = "\n".join(head + pg + body) + "\n"
            with open(os.path.join(S, name), "w", encoding="utf-8") as fh: fh.write(text)
            tot[mode][0] += 1; tot[mode][1] += nl; tot[mode][3] += len(text)
            print(f"{name}: {len(piece)} faults, {nl} lines, {len(srcs)} sources" + (f", {len(pages)} pages" if mode == "p" else "") + f", {len(text)} chars")
    print(f"page pieces: {tot['p'][0]}, {tot['p'][1]} lines, {tot['p'][3]} chars, {tot['p'][2]} pages not found; line pieces: {tot['l'][0]}, {tot['l'][1]} lines, {tot['l'][3]} chars")
    if NOPLACE: print(f"lines in page pieces whose locator names no page ({len(NOPLACE)}), their readers given none: " + "; ".join(NOPLACE))

@functools.lru_cache(maxsize=None)   # --apply asks for every return's lines once a source (2026-12-22: 286 sources × 5 s)
def reader_form(l, keys=True):
    """A fix reader's line in the readers' form: the profile's date guess off («[sen dato; divene …]» → «[sen dato]»:
    the harvest makes the guess), the profile's own marks off (a trailing «⟦kontribuo: …⟧», which the harvest adds, and
    «⟵ `file`»). 2026-10-17: the fix readers copy the profile's line, guess and all."""
    l = re.sub(r"\*\*\[sen dato;[^\]]*\]\*\*", "**[sen dato]**", l)
    l = re.sub(r"\s*⟵ `[^`]+`\s*$", "", l)
    # the harvest's other additions, copied by the readers (2026-11-13: 29 lines of the 2026-11-09s fix held back by the
    # check, the confidence field no longer ending at its bracket): the plan's state «· stato: …» (harvest-facts.py's
    # STATUS), and after the confidence the copies' label «⟦du kopioj de unu teksto: …⟧» / «⟦du tekstoj de unu verko: …⟧»
    # and the hostile witness's «⟦malamika atestanto, komputita: …⟧», in any order, one or more
    l = re.sub(r" · stato: [^·]*$", "", l)
    while True:
        l2 = re.sub(r"\s*⟦(?:kontribuo|du kopioj de unu teksto|du tekstoj de unu verko|malamika atestanto, komputita): [^⟧]*⟧\s*$", "", l)
        if l2 == l: break
        l = l2
    # the qualifier as the profile shows it, «$$$ X $$$ **date** · {kind} · **(Q)** fact», back into the head, «$$$ X $$$
    # (Q) **date**», the only place harvest-facts.py's FACT reads it (2026-11-21, batch 2's S5: 23 hand-file lines of its
    # returns, and the Postnikov line of lingvo-internacia, would have lost their namesake's qualifier)
    l = re.sub(r"^(- \$\$\$ [^$(]+? \$\$\$) (\*\*[^*]*\*\*) · (\{[^}]*\}) · \*\*\(([^)]{1,40})\)\*\* ", r"\1 (\4) \2 · \3 · ", l)
    # the calendar's note on the date, which the harvest adds from the year («1907-08 [la kongreso: …, laŭ la kalendaro]»,
    # harvest-facts.py's resolved dates), off: the facts line keeps the year alone (2026-11-21, the same S5)
    l = re.sub(r"\*\*([^*]*?) \[[^\]]*laŭ la kalendaro\]\*\*", r"**\1**", l, count=1)
    if not keys: return l.rstrip()   # a hand file keeps its locators as written (--hand)
    # the locator's items as the readers write them, the file names (the profile shows the keys, «neves-parnaso-ido-2018,
    # PDF 33»; DECISIONS and the settings match the file names, and the assembler writes the keys last: 2026-10-17, two
    # dedupe rows missed the fix readers' Neves lines)
    if not KEY2ITEM:
        for r in csv.DictReader((x for x in open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") if not x.startswith("#")), delimiter="\t"):
            if (r.get("key") or "").strip() and r["key"].strip() != r["item"]: KEY2ITEM[r["key"].strip()] = r["item"]
        # one pattern for all the keys (2026-11-13: two regexes a key a line, about 7,000 keys, past re's cache, took
        # 73 minutes for 7 of 49 sources); the longest key first, so a key that begins another doesn't take its place
        alts = "|".join(re.escape(k) for k in sorted(KEY2ITEM, key=len, reverse=True))
        KEY_RE.append(re.compile(rf"(?<=[·;] )({alts})(?=, (?:PDF|¶) )"))
    if KEY_RE: l = KEY_RE[0].sub(lambda m: KEY2ITEM[m.group(1)], l)
    return l.rstrip()

KEY2ITEM, KEY_RE = {}, []

# A PLAN PAIR (2026-11-21 16:5x; the editor, to batch 2's S5, 2026-11-16s-b2): the harvest keeps one facts line
# for a plan and shows it twice, the act at its «⟦anoncita …⟧» date with the label «la anonco de plano, ☞ ‹plan date›»,
# and the plan at its «☞» date (harvest-facts.py, «A PLAN SHOWN TWICE»). A reader who rewrites the act's line copies the
# act's date and label; landed so, the facts line no longer ends its date in «☞» and the plan's line is lost. The act's
# form is turned back into the facts line's: the date from the label, the label off. 7 lines of earlier batches mended
# by the same rule (smelt/PLAN-FORM-MEND-2026-11-21.tsv).
PLAN_LABEL = re.compile(r"la (?:anonco|propono) de plano, ☞ ([^;·]*?☞)(?:;\s*|\s*(?=·|$))")
def plan_form(l):
    """A reader's line in the act form of a plan pair turned into the facts line's plan form; any other line unchanged."""
    m = PLAN_LABEL.search(l)
    if not m: return l
    l = l[:m.start()] + l[m.end():]
    l = re.sub(r"·\s*·", "·", re.sub(r"·\s*$", "", l.rstrip())).rstrip()
    return re.sub(r"\*\*[^*]*\*\*", lambda _x: f"**{m.group(1).strip()}**", l, count=1)

def reader_form_unkeyed(l):
    """A line compared without its locators' items, so a split line written with keys matches its file-name form."""
    return re.sub(r"· [^·;]+?, (PDF|¶) ", r"· \1 ", re.sub(r"; [^·;]+?, (PDF|¶) ", r"; \1 ", l))

_HF = None
def kin_qualifiers(lines):
    """THE KIN QUALIFIERS NO TABLE KNOWS (the smelt runbook's batch 7 (g), build debt m23, 2026-12-08): a fix reader's new
    qualifier for a subject's kin («MUDIE (S-ino)», «(Alfred)», «(T. R.)»: 67 lines in batch 7) is checked by nothing, for the
    harvest keeps one profile a surname and gives kin their own section only through harvest-facts.py's PERSONS table (or a
    REASSIGN row). Listed for a look: a qualifier the head's PERSONS row does not take, or, for a head with no PERSONS row, one
    its profile has never carried. Read only; returns the warnings."""
    global _HF
    if _HF is None:
        spec = importlib.util.spec_from_file_location("hf_kin", os.path.join(ROOT, "tools", "harvest-facts.py"))
        _HF = importlib.util.module_from_spec(spec); spec.loader.exec_module(_HF)
    out, seen = [], set()
    for l in lines:
        m = re.match(r"- (?:⏸ )?\$\$\$ (.+?) \$\$\$", l or ""); q = re.search(r"\*\*\(([^)]*)\)\*\*", l or "")
        if not (m and q): continue
        who, qual = _HF.canon(m.group(1)), q.group(1).strip()
        if (who, qual) in seen: continue
        seen.add((who, qual))
        if who in _HF.PERSONS:
            if _HF.person_of(who, f"**({qual})**").startswith("(unassigned"):
                out.append(f"  KIN QUALIFIER: «{who} ({qual})» is in no row of PERSONS[{who!r}]: the line will stay unassigned")
            continue
        pp = os.path.join(G, "profiles", f"{_HF.slug(who)}.md")
        if os.path.exists(pp) and f"**({qual})**" not in open(pp, encoding="utf-8").read():
            out.append(f"  KIN QUALIFIER: «{who} ({qual})» is new to profiles/{_HF.slug(who)}.md, which has no PERSONS row: "
                       f"if it names another person, a PERSONS or REASSIGN row in harvest-facts.py")
    return out

def apply(tag):
    tag0, tag = tag, ft(tag)   # this round's files; the triage stays the tag's own
    keys = {}
    # QUOTE_NONE (2026-12-22): --prep writes this table with no quoting, and a key can open with a quotation mark; read as
    # quoted, two such keys of 2026-12-14s-b5 took 1,313 rows with them. (The hand files' table is written quoted.)
    for r in csv.DictReader(open(os.path.join(S, f"FIX-KEYS-{tag}.tsv"), encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        keys[(r["fault"], int(r["L"]))] = r
    by_src, applied_ids = {}, set()
    for (fid, n), r in keys.items(): by_src.setdefault(r["source"], []).append((fid, n, r))
    # --skip a,b,… (2026-11-17 22:5x; the editor): sources held back, their settings carrying another sibling's
    # uncommitted changes; applied later by the same command without --skip (the others then «already applied»). A
    # fault is marked done only when every source its lines are in is applied.
    skip = set(sys.argv[sys.argv.index("--skip") + 1].split(",")) if "--skip" in sys.argv else set()
    bad = skip - set(by_src)
    if bad: sys.exit(f"refusing: --skip names sources with no keys: {', '.join(sorted(bad))}")
    applied_srcs = set()
    for source in sorted(by_src):
        if source in skip: print(f"{source}: held (--skip)"); continue
        # the pooled pieces (2026-11-13): every piece's return filed, or nothing is applied; a source's lines are those its
        # keys name, from any piece (a fault id is one person's, a line one source's)
        briefs = sorted(f for f in os.listdir(S) if f.startswith(f"FIX-BRIEF-{tag}--")
                         and not f.endswith(".untrimmed.md"))   # the page trim's kept originals, not pieces (2026-12-19)
        rps = [os.path.join(S, x.replace("FIX-BRIEF-", "FIX-RETURN-")) for x in briefs] or [os.path.join(S, f"FIX-RETURN-{tag}-{source}.md")]
        missing = [os.path.basename(p) for p in rps if not os.path.exists(p)]
        if missing: sys.exit(f"refusing: returns not filed: {', '.join(missing)}")
        cp = os.path.join(G, "dowse", source, "facts-config.json"); cfg = json.load(open(cp, encoding="utf-8"))
        # «--again»: a return applied before is read again, and only what the settings do not hold yet is added (a
        # verdict the parser missed the first time); nothing is added twice
        if tag in cfg.get("s5_applied", []) and "--again" not in sys.argv:
            print(f"{source}: already applied"); applied_srcs.add(source); continue
        fid, n, verdict, new, done = None, None, None, [], []
        replaced, forigu = set(), set()    # this pass's replaced (fault, L) and dropped keys, for the clash below
        written = []                       # this pass's new lines, for the kin qualifiers' check below
        new_entries = []                   # this pass's replace_lines entries, for the chain check below
        def flush():
            if fid is None or n is None: return
            k = keys.get((fid, n))
            if k and k["source"] != source: return          # another source's line, applied in its own pass
            if not k: done.append(f"  {fid} L{n}: NOT KEYED, skipped"); return
            if verdict == "ANSTATAŬIGU" and new: replaced.add((fid, n))
            if verdict == "FORIGU": forigu.add(k["key"])
            if verdict == "ANSTATAŬIGU" and new:
                entry = [k["key"], new[0], k["return"]]
                if entry in cfg.setdefault("replace_lines", []): return
                # an entry of this key and return written before (an earlier form of the same line) is replaced
                old = [e for e in cfg["replace_lines"] if e[0] == k["key"] and len(e) > 2 and e[2] == k["return"]]
                cfg["replace_lines"] = [e for e in cfg["replace_lines"] if e not in old] + [entry]
                new_entries.append(entry)
                if old and len(new) > 1:   # the split's second line in its earlier form goes too
                    olds = {reader_form_unkeyed(x) for x in new[1:]}
                    cfg["extra_lines"] = [x for x in cfg.get("extra_lines", []) if reader_form_unkeyed(reader_form(x)) not in olds]
                cfg.setdefault("extra_lines", []).extend(x for x in new[1:] if x not in cfg["extra_lines"])
                written.extend(new)
                done.append(f"  {fid} L{n}: replaced" + (f", +{len(new) - 1} split" if len(new) > 1 else ""))
            elif verdict == "FORIGU":
                if k["key"] in cfg.setdefault("drop_keys", []): return
                cfg["drop_keys"].append(k["key"]); done.append(f"  {fid} L{n}: dropped")
            elif verdict == "SAMA": done.append(f"  {fid} L{n}: same")
            else: done.append(f"  {fid} L{n}: no verdict read ({verdict}, {len(new)} lines)")
        for l in "\n".join(open(p, encoding="utf-8").read() for p in rps).split("\n"):
            m = re.match(r"^###\s+(\S+)", l)
            if m: flush(); fid, n, verdict, new = m.group(1), None, None, []; continue
            # «- L86 (kopio el BOIRAC, …): ANSTATAŬIGU» too (2026-10-17: two readers put a note before the colon)
            m = re.match(r"^- L(\d+)(?:\s*\([^)]*\))?:\s*(ANSTATAŬIGU|FORIGU|SAMA)", l)
            if m: flush(); n, verdict, new = int(m.group(1)), m.group(2), []; continue
            if l.startswith("- $$$") and verdict == "ANSTATAŬIGU": new.append(plan_form(reader_form(l)))   # a plan pair: the «☞» form
        flush()
        # a copy dropped and its original replaced (2026-11-13, 10 lines of 2026-11-09s): the key is the fact's opening, so
        # the two share it, and the drop would take the new line too; the replacement turns both lines of the return into
        # the new line and the assembler drops the exact repeat, so the drop goes
        rkeys = {k["key"] for (f_, n_), k in keys.items() if k["source"] == source and (f_, n_) in replaced}
        for dk in [d for d in cfg.get("drop_keys", []) if d in rkeys and d in forigu]:
            cfg["drop_keys"].remove(dk); done.append(f"  drop key «{dk[:50]}» removed: the same key is replaced")
        # a new line holding one of the source's drop keys (2026-12-04, the smelt runbook, «Not built yet», batch 9 (e)): the
        # assembler keeps it only while the key's twin, a reader's own line, still holds the key; listed for a look
        for e in cfg.get("replace_lines", []) + [[None, x] for x in cfg.get("extra_lines", [])]:
            if len(e) > 1 and isinstance(e[1], str):
                hit = [d for d in cfg.get("drop_keys", []) if d in e[1]]
                if hit: done.append(f"  WARNING: a new line holds the drop key «{hit[0][:50]}»: {e[1][:90]}")
        done.extend(kin_qualifiers(written))
        done.extend(chain_warnings(cfg, new_entries))
        if tag not in cfg.setdefault("s5_applied", []): cfg["s5_applied"].append(tag)
        json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{source}: {len(done)} verdicts into {os.path.relpath(cp, ROOT)}"); print("\n".join(done))
        applied_srcs.add(source)
    fsrc = {}
    for (fid, _n), r in keys.items(): fsrc.setdefault(fid, set()).add(r["source"])
    applied_ids = {f for f, ss in fsrc.items() if ss <= applied_srcs}
    if skip: print(f"held: {len(skip)} sources; {len(fsrc) - len(applied_ids)} faults wait for them")
    # the triage's state: a «line» fault whose lines were all read is done by the fix reader
    lp = os.path.join(S, f"FIX-LEFT-{tag}.tsv")   # a fault with lines left out is only part done (round 2 on)
    left = {l.split("\t")[0] for l in open(lp, encoding="utf-8")} if os.path.exists(lp) else set()
    tp = os.path.join(S, f"FAULTS-TRIAGE-{lt(tag0)}.tsv")
    rows = open(tp, encoding="utf-8").read().split("\n")
    stamp = __import__("datetime").datetime.now().strftime("%H:%M")[:-1] + "x"
    out = []
    for r in rows:
        c = r.split("\t")
        if len(c) == 6 and c[0] in applied_ids and to_reader(c):
            c[5] = (f"part done {stamp} (the S5 fix reader's lines, smelt/FIX-RETURN-{tag}--‹piece›.md; the rest in "
                    f"smelt/FIX-LEFT-{tag}.tsv, for their own route)") if c[0] in left else \
                   f"done {stamp} (the S5 fix reader, smelt/FIX-RETURN-{tag}--‹piece›.md)"
        out.append("\t".join(c))
    open(tp, "w", encoding="utf-8").write("\n".join(out))

# THE HAND FILES (--round N --hand; 2026-11-14, the editor, to the 251 lines of round 2 of 2026-11-09s left out
# for want of settings: the old-format ports, the hand lines, our own documents). The same pieces and the same reader;
# the key is the hand file's own line, found by its fact's opening and its place; --apply rewrites that line in the file
# (git keeps the old; a file with uncommitted changes is refused) and records each change in FIX-HAND-APPLIED-<tag>-rNh.tsv.
def hand_line(lines, fact, anchor, loc):
    """The one line of a hand file that the profile's line came from: by the fact's opening (60, 40, 25 characters) and
    the place, else by the anchor. -> the line or None."""
    pl = re.search(r"([A-Za-z0-9._-]+), (PDF|¶) ?(\d+)", loc or "")
    for text in (fact, anchor):
        for n in (60, 40, 25):
            k = text[:n].strip()
            if len(k) < 15: continue
            hits = [l for l in lines if k in l]
            if pl and len(hits) > 1: hits = [l for l in hits if pl.group(0) in l]
            if len(hits) == 1: return hits[0]
    return None

def prep_hand(tag):
    lp = os.path.join(S, f"FIX-LEFT-{lt(tag)}-r{ROUND}.tsv")
    if not os.path.exists(lp): sys.exit(f"nothing to prepare: no {os.path.relpath(lp, ROOT)}")
    # round 1's lines left out too (2026-11-21), each line once
    lps = [lp] + [p for p in [os.path.join(S, f"FIX-LEFT-{lt(tag)}.tsv")] if os.path.exists(p)]
    faults = load_faults(tag)
    tri = {r[0]: r for r in csv.reader(open(os.path.join(S, f"FAULTS-TRIAGE-{lt(tag)}.tsv"), encoding="utf-8"), delimiter="\t") if len(r) == 6}
    by_src, keys, unkeyed, files, seen = {}, [], [], {}, set()
    for r in (r for p in lps for r in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t")):
        if not r["why"].startswith("no settings for "): continue
        if (r["fault"], r["L"]) in seen: continue
        seen.add((r["fault"], r["L"]))
        fid, n = r["fault"], int(r["L"]); f = faults.get(fid); t = tri.get(fid)
        if not f or not t: continue
        l = f["line"].get(n)
        fact, anchor, loc, srcfile, copy = fields(l)
        fp = os.path.join(G, "profiles", "by-source", srcfile)
        if not os.path.exists(fp): unkeyed.append((fid, n, f"no file {srcfile}")); continue
        lines = files.setdefault(srcfile, [x.rstrip("\n") for x in open(fp, encoding="utf-8") if x.startswith("- $$$")])
        k = hand_line(lines, fact, anchor, loc)
        if not k: unkeyed.append((fid, n, f"the line not found once in {srcfile}")); continue
        source = srcfile[:-3]
        _i, pat, route, problem, fix, state = t
        if route == "tool": fix = ROUND_FIX.get(pat, state.split(": ", 1)[-1])
        keys.append((fid, f["stem"], n, srcfile, k))
        by_src.setdefault(source, {}).setdefault(fid, (pat, problem, fix, f, []))[4].append((n, l, loc, copy))
    if not by_src: sys.exit("nothing to prepare: no hand-file line could be found")
    tag = ft(tag)
    kp = os.path.join(S, f"FIX-KEYS-{tag}.tsv")
    if os.path.exists(kp): sys.exit(f"refusing: {os.path.relpath(kp, ROOT)} exists")
    if any(x.startswith(f"FIX-BRIEF-{tag}-") for x in os.listdir(S)): sys.exit(f"refusing: briefs of {tag} exist")
    with open(kp, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", quoting=csv.QUOTE_MINIMAL)
        w.writerow(["fault", "person", "L", "file", "key"]); w.writerows(keys)
    write_pieces(tag, by_src, unkeyed)
    if unkeyed:
        up = os.path.join(S, f"FIX-LEFT-{tag}.tsv")
        with open(up, "w", encoding="utf-8") as fh:
            fh.write("fault\tL\twhy\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in unkeyed))
        print(f"not found, left out ({len(unkeyed)}): {os.path.relpath(up, ROOT)}")

def apply_hand(tag):
    import subprocess
    tag0, tag = tag, ft(tag)
    keys = {(r["fault"], int(r["L"])): r for r in csv.DictReader(open(os.path.join(S, f"FIX-KEYS-{tag}.tsv"), encoding="utf-8"), delimiter="\t")}
    briefs = sorted(f for f in os.listdir(S) if f.startswith(f"FIX-BRIEF-{tag}--")
                    and not f.endswith(".untrimmed.md"))   # the page trim's kept originals, not pieces (2026-12-19)
    rps = [os.path.join(S, x.replace("FIX-BRIEF-", "FIX-RETURN-")) for x in briefs]
    missing = [os.path.basename(p) for p in rps if not os.path.exists(p)]
    if missing: sys.exit(f"refusing: returns not filed: {', '.join(missing)}")
    ap = os.path.join(S, f"FIX-HAND-APPLIED-{tag}.tsv")
    # --held (2026-12-06, Ezri; the editor, item 2 the close-out of batch 2's hand lines): only
    # the rows FIX-HAND-APPLIED records as «refused: the file has uncommitted changes», applied now and their records
    # rewritten in place, the rest of the file untouched. It does not check that the file is clean: it is run once
    # git status shows the held files clean, and a batch's two tags (16s, 16t) follow each other on the same file.
    HELD = "--held" in sys.argv
    prior, refused = [], set()
    if HELD:
        if not os.path.exists(ap): sys.exit(f"refusing: no {os.path.relpath(ap, ROOT)} to take the held rows from")
        prior = list(csv.reader(open(ap, encoding="utf-8"), delimiter="\t"))
        refused = {(r[0], r[4]) for r in prior[1:] if len(r) == 6 and r[3].startswith("refused")}
        if not refused: sys.exit("nothing held")
    elif os.path.exists(ap): sys.exit(f"refusing: {os.path.relpath(ap, ROOT)} exists (applied before)")
    verdicts = {}   # (file, key line) -> [(fault, L, verdict, new lines)]
    fid, n, verdict, new = None, None, None, []
    def flush():
        if fid and n is not None and (fid, n) in keys:
            k = keys[(fid, n)]; verdicts.setdefault((k["file"], k["key"]), []).append((fid, n, verdict, list(new)))
    for l in "\n".join(open(p, encoding="utf-8").read() for p in rps).split("\n"):
        m = re.match(r"^###\s+(\S+)", l)
        if m: flush(); fid, n, verdict, new = m.group(1), None, None, []; continue
        m = re.match(r"^- L(\d+)(?:\s*\([^)]*\))?:\s*(ANSTATAŬIGU|FORIGU|SAMA)", l)
        if m: flush(); n, verdict, new = int(m.group(1)), m.group(2), []; continue
        if l.startswith("- $$$") and verdict == "ANSTATAŬIGU": new.append(reader_form(l, keys=False))
    flush()
    if HELD: verdicts = {fk: vs for fk, vs in verdicts.items() if fk in refused}
    rec, done, held = [], set(), set()
    for file in sorted({f for f, _k in verdicts}):
        fp = os.path.join(G, "profiles", "by-source", file)
        if not HELD and subprocess.run(["git", "-C", G, "status", "--porcelain", "--", fp], capture_output=True, text=True).stdout.strip():
            for (f_, k), vs in verdicts.items():
                if f_ == file: rec += [(file, a, b, "refused: the file has uncommitted changes", k, "") for a, b, _v, _n in vs]; held.update(a for a, *_ in vs)
            continue
        L = open(fp, encoding="utf-8").read().split("\n"); changed = 0
        for (f_, k), vs in verdicts.items():
            if f_ != file: continue
            acts = {v for _a, _b, v, _n in vs if v != "SAMA"}
            idx = [i for i, x in enumerate(L) if x is not None and x.rstrip() == k.rstrip()]
            what, newl = "", []
            if len(idx) != 1: what = f"not applied: the line found {len(idx)} times"
            elif not acts: what = "same"
            elif len(acts) > 1 or ("FORIGU" in acts and any(v == "SAMA" for *_x, v, _n in [(a, b, v, nn) for a, b, v, nn in vs])):
                what = "not applied: the verdicts disagree (kept as it is)"   # e.g. a plan's two lines (the editor 2026-11-14: both stay)
            elif acts == {"FORIGU"}: L[idx[0]] = None; what = "dropped"; changed += 1
            else:
                newl = next(nn for _a, _b, v, nn in vs if v == "ANSTATAŬIGU" and nn)
                L[idx[0]] = "\n".join(newl); what = "replaced" + (f", +{len(newl) - 1} split" if len(newl) > 1 else ""); changed += 1
            for a, b, _v, _n in vs:
                rec.append((file, a, b, what, k, " ⏎ ".join(newl))); (held if what.startswith("not applied") else done).add(a)
        if changed: open(fp, "w", encoding="utf-8").write("\n".join(x for x in L if x is not None))
        print(f"{file}: {changed} lines changed")
    if HELD:   # each refused row's record replaced by its result now, in place; the other rows as they were
        stamp_h = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M")[:-1] + "x"
        new = {(r[0], r[1], str(r[2]), r[4]): r for r in rec}
        out_rows = [prior[0]]
        for r in prior[1:]:
            k = (r[0], r[1], r[2], r[4]) if len(r) == 6 else None
            if k in new and r[3].startswith("refused"):
                n_ = new[k]; out_rows.append([n_[0], n_[1], n_[2], f"{n_[3]} (held, applied {stamp_h} by --held)", n_[4], n_[5]])
            else: out_rows.append(r)
        rec = out_rows[1:]
        print(f"held rows: {len(refused)} keys; results: " + ", ".join(f"{w} {sum(1 for r in new.values() if r[3] == w)}" for w in sorted({r[3] for r in new.values()})))
    with open(ap, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t"); w.writerow(["file", "fault", "L", "what", "old line", "new lines"]); w.writerows(rec)
    print(f"recorded: {os.path.relpath(ap, ROOT)}")
    lp = os.path.join(S, f"FIX-LEFT-{tag}.tsv")
    left = held | ({l.split("\t")[0] for l in open(lp, encoding="utf-8")} if os.path.exists(lp) else set())
    tp = os.path.join(S, f"FAULTS-TRIAGE-{lt(tag0)}.tsv")
    stamp = __import__("datetime").datetime.now().strftime("%H:%M")[:-1] + "x"
    out = []
    for r in open(tp, encoding="utf-8").read().split("\n"):
        c = r.split("\t")
        if len(c) == 6 and c[0] in done | held and c[5].startswith(("to do", "to the line reader", "part done")):
            c[5] = (f"part done {stamp} (the S5 fix reader, hand files, smelt/FIX-HAND-APPLIED-{tag}.tsv; lines held there or in "
                    f"smelt/FIX-LEFT-{tag}.tsv)") if c[0] in left else f"done {stamp} (the S5 fix reader, hand files, smelt/FIX-HAND-APPLIED-{tag}.tsv)"
        out.append("\t".join(c))
    open(tp, "w", encoding="utf-8").write("\n".join(out))

if __name__ == "__main__":
    if "--prep" in sys.argv: (prep_hand if HAND else prep)(sys.argv[sys.argv.index("--prep") + 1])
    elif "--apply" in sys.argv: (apply_hand if HAND else apply)(sys.argv[sys.argv.index("--apply") + 1])
    else: sys.exit(__doc__)
