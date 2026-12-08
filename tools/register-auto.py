#!/usr/bin/env python3
"""NAMES-REGISTER PROPOSALS BY TOOL (build debt m25, 2026-12-08; the smelt runbook's «Not built yet» of the first design of
the cleanup, 2026-10-15, F5: «names-register proposals by tool, entered as «auto» with the rule that admitted them,
reversible …, and identities settled by the Enciklopedio de Esperanto or a Wikipedia entry for the same person or body,
the entry cited in the row; only what neither settles goes to the editor»).

    tools/register-auto.py                 survey: profiles/build/REGISTER-AUTO-LATEST.md and .tsv; the register untouched
    tools/register-auto.py --write         also apply (a) and (c) to profiles/NAMES-REGISTER.tsv, every change logged in
                                           profiles/build/REGISTER-AUTO-APPLIED-‹date›.tsv (create-only)
    tools/register-auto.py --reverse LOG   undo a logged apply: the statuses put back, the rows it added taken out

THE RULES
  (a) ACRONYMS, a new row «short form», status «auto (acronym: …)»: a name in capitals in a kind field («UEA», «S.F.P.E.»)
      whose letters are, initial for initial, the initials of a longer name in the kind fields of the same person's or
      body's lines («Universala Esperanto-Asocio»; a function word, «de», «la», «pour», may give its initial or not), the
      only such long form in that profile and over all profiles; a pair the register already holds is left out. An acronym
      two long forms claim is listed for the editor, not written.
  (b) PREFIX SHORT FORMS, listed only (the design: «sampled»): a name of two words or more that begins a longer name of
      the same profile's kind fields («Brita Esperanto-Asocio» ~ «Brita Esperanto-Asocio de Londono»), for a sample before
      any is admitted.
  (c) IDENTITIES SETTLED BY AN ENTRY, an open row («proposed»; not «keep apart») set to «auto (‹the entry›)», its old
      status kept in the note: one of the row's forms and its «same as» tied by
        - the Esperanto Wikipedia (the dump of 2026-10-01 on disk, the witness eminenteco.py reads, fixed so that it stays
          independent of the prosopography): a redirect from the one to the other's article, or both to one article; or
          the one named in the lead of the other's article (before its first heading);
        - the Enciklopedio de Esperanto (1933): an entry whose head (its first 160 characters, eminenteco.py's ede_heads)
          opens with the one and names the other («(ps. …)», «nask. …»).
      Dates are not compared: the entry ties the two names itself. A row neither settles stays with the editor.
«auto» rows do not move the harvest: it reads only «fact key» rows of status «confirmed», and (c) touches no fact key row
that is not already confirmed. Ezri, 2026-12-08."""
import bz2, collections, csv, datetime, glob, importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import names_register as NR
ROOT = os.path.dirname(HERE)
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
REG = os.path.join(G, "profiles", "NAMES-REGISTER.tsv")
DUMP = os.path.join(G, "sources", "web-2026-10-14-scope-register", "eowiki-20261001-pages-articles.xml.bz2")
OUT = os.path.join(G, "profiles", "build", "REGISTER-AUTO-LATEST")
# not «scoped name» (the second sample: «Akademio» in an Ido-side source is the row's point, its scope, which no entry settles)
IDENTITY = {"pseudonym", "other name", "name form", "same person", "same body", "same body (?)", "short form", "spelling",
            "other language", "transcription", "renamed", "same work (?)", "same work"}
FUNC = {"de", "la", "l", "le", "les", "des", "du", "d", "por", "pour", "kaj", "et", "and", "of", "the", "en", "für", "fur",
        "der", "die", "das", "und", "y", "e", "i", "el", "al", "a", "di", "del", "della", "per", "pri", "van", "von", "voor"}
HEAD = re.compile(r"^- \$\$\$ (.+?) \$\$\$")
F = NR._fold


def fold(s):
    """A form for comparing: upper case, accents off, brackets and punctuation out, spaces single."""
    s = re.sub(r"\([^)]*\)", " ", s or "")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", F(s)).split())


def forms_of(cell):
    """A register cell's forms: split at «;», each without its brackets and a trailing description after a comma."""
    out = []
    for p in (cell or "").split(";"):
        p = re.sub(r"\([^)]*\)", " ", p).strip(" .")
        if not p: continue
        out.append(p.split(",")[0].strip() if re.search(r",\s+[a-zĉĝĥĵŝŭ]", p) else p)
    return [x for x in out if fold(x)]


def read_register():
    head, rows = [], []
    with open(REG, encoding="utf-8") as fh:
        for l in fh:
            if l.startswith("#"): head.append(l); continue
            rows.append(l.rstrip("\n").split("\t"))
    return head, rows


# ---- (a) and (b): the kind fields of every profile ----

def kind_names():
    """{head slug: Counter(name in a kind field)} over the dowse facts files."""
    by = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(G, "profiles", "by-source", "*-dowse.md")):
        for l in open(f, encoding="utf-8", errors="replace"):
            m = HEAD.match(l)
            if not m: continue
            ps = l.split(" · ")
            if len(ps) < 2 or not ps[1].startswith("{"): continue
            who = fold(m.group(1))
            for seg in re.split(r"[;{}]", ps[1]):
                obj = seg.partition(":")[2] if ":" in seg else ""
                for x in re.split(r",|\bkaj\b|\+", obj):
                    x = x.strip(" .«»\"'")
                    if len(x) >= 2 and x[:1].isupper(): by[who][x] += 1
    return by


ACR = re.compile(r"(?:[A-ZĈĜĤĴŜŬ]\.?\s?){2,7}")


def acronym_letters(x):
    x = x.strip()
    return F(re.sub(r"[.\s]", "", x)) if ACR.fullmatch(x) and len(re.sub(r"[.\s]", "", x)) >= 2 else ""


def initials(long):
    """[(initial, optional?)] of a long form's words, hyphens splitting («Esperanto-Asocio» → E, A)."""
    ws = [w for w in re.split(r"[\s\-–]+", re.sub(r"[’'](?=\w)", " ", long)) if w]
    return [(F(w[0]), w.lower() in FUNC) for w in ws if re.match(r"\w", w)]


def matches(letters, ins):
    """letters spell the initials, each content word giving its initial, each function word its initial or nothing."""
    def go(i, j):
        if j == len(ins): return i == len(letters)
        c, opt = ins[j]
        if i < len(letters) and letters[i] == c and go(i + 1, j + 1): return True
        return opt and go(i, j + 1)
    return len(ins) >= 2 and sum(1 for _, o in ins if not o) >= 2 and go(0, 0)


PERSON_LAST = set()   # the last words of the heads of persons' lines (filled by acronyms()): «Alfred Edward Wackrill» is a man


def body_like(long):
    """A body's name, not a person's, a phrase or a title (the second sample: «A. E. W = Alfred Edward Wackrill», «ABC = A…
    B… C…», «ELTE = Esperanto: la tezo de Esperanto»)."""
    if ":" in long: return False
    ws = [w for w in re.split(r"[\s\-–]+", re.sub(r"\([^)]*\)", " ", long)) if w]
    if any(re.fullmatch(r"\w\.?", w) for w in ws): return False
    if ws and fold(ws[-1]) in PERSON_LAST: return False
    content = [w for w in ws if w.lower().strip(".,") not in FUNC]
    if any(len(re.sub(r"\W", "", w)) < 3 for w in content): return False
    return len(content) >= 2 and 3 * sum(1 for w in content if w[:1].isupper()) >= 2 * len(content)


def acronyms(by, known):
    # the persons' surnames: one-word heads, less those that end as an Esperanto noun or adjective does (ESPERANTO, PROGRESO),
    # so that a body's last word is not taken for a man's; a few surnames so ending are lost, which costs only an acronym row
    PERSON_LAST.update(h for h in by if len(h.split()) == 1 and not re.search(r"(?:O|A|OJ|AJ|ON|AN)$", h))
    pairs = collections.defaultdict(set)     # (acronym, long) -> profiles
    for who, c in by.items():
        acs = {x for x in c if acronym_letters(x)}
        longs = [x for x in c if len(x.split()) + x.count("-") >= 2 and not acronym_letters(x)]
        for a in acs:
            # (the first sample: «H. B = Helene Boucon», «B. K = B. Kotzin», «D. C = D. C. (sekvo)», «HALL = HODLER al la
            # listo») three letters or more; no initial in the long form (a person's, the initials pass's); two thirds of
            # its content words capitalised (a body's name, not a phrase)
            # (the third sample: «LL. D», the degree) no «LL»
            if len(acronym_letters(a)) < 3 or "LL" in acronym_letters(a): continue
            hit = [L for L in longs if matches(acronym_letters(a), initials(L)) and body_like(L)]
            if len({fold(L) for L in hit}) == 1: pairs[(a, hit[0])].add(who)
    by_acr = collections.defaultdict(set)
    for (a, L) in pairs: by_acr[acronym_letters(a)].add(fold(L))
    # one row per acronym and long form, its spellings joined («C.D.E.L; C. D. E. L»), the most cited long form's spelling
    grp = collections.OrderedDict()
    for (a, L), whos in sorted(pairs.items(), key=lambda x: -len(x[1])):
        if (fold(a), fold(L)) in known or (fold(L), fold(a)) in known: continue
        g = grp.setdefault((acronym_letters(a), fold(L)), {"a": [], "L": L, "w": set()})
        if a not in g["a"]: g["a"].append(a)
        g["w"] |= whos
    ok, two = [], []
    for (letters, _), g in grp.items():
        (ok if len(by_acr[letters]) == 1 else two).append(("; ".join(g["a"]), g["L"], sorted(g["w"])))
    return ok, two


def prefixes(by, known):
    out = collections.defaultdict(set)
    for who, c in by.items():
        ns = [x for x in c if len(x.split()) >= 2 and not acronym_letters(x)]
        fs = {x: fold(x) for x in ns}
        for s in ns:
            for L in ns:
                if L != s and fs[L].startswith(fs[s] + " ") and (fs[s], fs[L]) not in known \
                        and len(fs[L].split()) - len(fs[s].split()) <= 3: out[(s, L)].add(who)
    # (the first run: 54,919 pairs in all) only those met in three profiles or more
    return sorted(((s, L, sorted(w)) for (s, L), w in out.items() if len(w) >= 3), key=lambda x: -len(x[2]))


# ---- (c): the entries ----

def wiki(needed):
    """From the dump, for the needed titles (folded): {title: (folded target, target)} of the redirects and {title:
    (title, lead)} of the articles, the lead the text before the first heading. One pass over the compressed dump."""
    red, lead = {}, {}
    want, buf, ft, title = False, None, "", ""
    def finish():
        if ft not in red and ft not in lead:
            t = "".join(buf).split("</text>")[0]
            lead[ft] = (title, re.split(r"\n==[^=]", t)[0][:6000])
    with bz2.open(DUMP, "rt", encoding="utf-8", errors="replace") as fh:
        for l in fh:
            if "<title>" in l:
                if want and buf: finish()
                title = re.sub(r"</?title>", "", l).strip().replace("&amp;", "&"); ft = fold(title)
                want, buf = ft in needed, None
                continue
            if not want: continue
            if "<redirect title=" in l:
                tg = re.search(r'<redirect title="([^"]*)"', l).group(1).replace("&amp;", "&")
                red[ft] = (fold(tg), tg); continue
            if buf is None and "<text" in l:
                buf = [l.split(">", 1)[-1]]
                if "</text>" in l: finish(); want = False
                continue
            if buf is not None:
                buf.append(l)
                if "</text>" in l or len(buf) > 150: finish(); want = False
    return red, lead


def ede():
    s = importlib.util.spec_from_file_location("emi", os.path.join(HERE, "eminenteco.py"))
    m = importlib.util.module_from_spec(s); saved, sys.argv = sys.argv, ["x"]
    try: s.loader.exec_module(m)
    finally: sys.argv = saved
    out = []
    for lab, h in m.ede_heads():
        name = re.split(r",", re.sub(r"\([^)]*\)", lambda k: k.group(0).replace(",", ";"), h))[0]
        name = fold(re.sub(r"\([^)]*\)", " ", name))                                   # the head's name, before its first comma
        others = [fold(x) for x in re.findall(r"\(([^)]*)\)", h)]                       # its brackets
        others += [fold(x) for x in re.findall(r"\b(?:ps|pseŭdonimo|plumnomo|nask|naskiĝinta|edzino de)\.?:?\s+([^,;()]{3,60})", h, re.I)]
        out.append((lab, name, [x for x in others if x]))
    return out


def variants(s):
    """A name as written and, for a name of two or three words, with its last word first, as the EdE heads it
    («Paul Berthelot» → «BERTHELOT PAUL»)."""
    w = s.split()
    return [s] + ([" ".join([w[-1]] + w[:-1])] if 2 <= len(w) <= 3 else [])


QUAL_SKIP = {"TRAD", "THE", "JOURNAL", "PERIODICAL", "FOR", "AND"}


def qualifier(r):
    """The words of the brackets of a row's «same as» and main form («Verda Stelo (Meksiko, 1907–)» → MEKSIKO): a
    qualifier that tells namesakes apart, which the entry's article must name too."""
    q = set()
    for c in (r[1], r[2]):
        for b in re.findall(r"\(([^)]*)\)", c or ""):
            q |= {w for w in fold(b).split() if len(w) >= 4 and not w.isdigit() and w not in QUAL_SKIP}
    return q


def wiki_cached(needed):
    """wiki(), cached in sources/ocr-work/ (untracked) for the needed titles it was read for."""
    import pickle
    cp = os.path.join(G, "sources", "ocr-work", "register-auto-eowiki-cache.pkl")
    try:
        k, red, lead = pickle.load(open(cp, "rb"))
        if needed <= k and os.path.getmtime(cp) > os.path.getmtime(DUMP): return red, lead
    except (OSError, ValueError, EOFError, pickle.UnpicklingError): pass
    red, lead = wiki(needed)
    try: pickle.dump((frozenset(needed), red, lead), open(cp, "wb"))
    except OSError: pass
    return red, lead


def settle(rows, idx):
    """[(row index, how, evidence)] for the open identity rows an entry settles."""
    cands = []
    for i, r in enumerate(rows):
        if len(r) < 8 or i == 0 or r[7].strip() != "proposed" or r[3].strip() not in IDENTITY: continue
        a = forms_of(r[0]); b = forms_of(r[1]) + forms_of(r[2])
        if a and b: cands.append((i, a, b, qualifier(r)))
    needed = {fold(x) for _, a, b, _ in cands for x in a + b}
    red, lead = wiki_cached(needed)
    heads = ede()
    def names_q(q, title, text):
        return not q or bool(q & set(fold(title + " " + text).split()))
    out = []
    for i, a, b, q in cands:
        got = None
        for x in a:
            fx = fold(x)
            for y in b:
                fy = fold(y)
                if fx == fy: continue
                tx, ty = red.get(fx, (fx, x))[0], red.get(fy, (fy, y))[0]
                if (fx in red or fy in red) and tx == ty:
                    tgt = red[fx][1] if fx in red else red[fy][1]
                    # (the second sample: «La Verda Stelo» of Antwerp for the row's Verda Stelo of Mexico) the qualifier
                    if names_q(q, tgt, (lead.get(tx) or ("", ""))[1]):
                        got = ("eo.wikipedia", f"redirect «{x}» → «{tgt}»" if fx in red else f"redirect «{y}» → «{tgt}»"); break
                for src, dst in ((fx, fy), (fy, fx)):
                    # (the second sample: «ZAMENHOF» in a lead, which every Zamenhof's has) a one-word form of the «same as»
                    # side is no evidence; a one-word other name of the row's own side is (a pseudonym, «Verema»)
                    if dst == fy and len(fy.split()) == 1: continue
                    via = red[src][1] if src in red else ""
                    art = lead.get(red[src][0] if src in red else src)
                    # (the first sample: «la Vortaro» in a dictionary's lead) only where the lead gives its other names, in
                    # bold or in brackets
                    named = [fold(z) for z in re.findall(r"\'\'\'(.+?)\'\'\'", art[1])] + [fold(z) for z in re.findall(r"\(([^()]{2,200})\)", art[1])] if art else []
                    if art and (len(dst.split()) >= 2 or len(dst) >= 4) and any(f" {dst} " in f" {n} " for n in named) and names_q(q, art[0], art[1]):
                        s_, d_ = (x, y) if src == fx else (y, x)
                        got = ("eo.wikipedia", f"«{d_}» in the lead of «{art[0]}»" + (f" (reached by the redirect from «{s_}»)" if via else "")); break
                if got: break
                # THE EdE (the first sample: Felikso Zamenhof's head gave «Amiko = Zamenhof»): the head's name is the one form
                # whole, two words or more, and the other stands in its brackets or after «ps.», «nask.», «plumnomo»
                for lab, name, others in heads:
                    for src, dst in ((fx, fy), (fy, fx)):
                        if len(src.split()) >= 2 and any(name == s or name.startswith(s + " ") for s in variants(src)) \
                                and any(f" {dst} " in f" {o} " for o in others) and names_q(q, name, " ".join(others)):
                            got = ("EdE", f"entry {lab}"); break
                    if got: break
                if got: break
            if got: break
        if got: out.append((i, got[0], got[1]))
    return out, len(cands)


def known_pairs(rows):
    k = set()
    for r in rows[1:]:
        if len(r) < 3: continue
        fa = [fold(x) for x in forms_of(r[0])]; fb = [fold(x) for x in forms_of(r[1]) + forms_of(r[2])]
        k |= {(x, y) for x in fa for y in fb}
    return k


def main():
    a = sys.argv[1:]
    head, rows = read_register()
    if "--reverse" in a:
        log = a[a.index("--reverse") + 1]
        lg = list(csv.DictReader(open(log, encoding="utf-8"), delimiter="\t"))
        drop = {r["row"] for r in lg if r["what"] == "added"}
        back = {r["name"] + "\t" + r["same_as"]: r["old_status"] for r in lg if r["what"] == "status"}
        new = []
        for r in rows:
            line = "\t".join(r)
            if line in drop: continue
            k = r[0] + "\t" + r[1] if len(r) > 1 else ""
            if k in back and len(r) > 7 and r[7].startswith("auto"):
                r[7] = back[k]; r[8] = re.sub(r"\s*\[auto: [^\]]*\]$", "", r[8]) if len(r) > 8 else ""
            new.append(r)
        open(REG, "w", encoding="utf-8").write("".join(head) + "\n".join("\t".join(r) for r in new) + "\n")
        print(f"reversed {log}: {len(rows) - len(new)} rows out, {len(back)} statuses back"); return
    known = known_pairs(rows)
    by = kind_names()
    ok, two = acronyms(by, known)
    pre = prefixes(by, known)
    settled, ncand = settle(rows, None)
    today = datetime.date.today().isoformat()
    # the review file
    md = [f"# Names-register proposals by tool ({today})", "",
          f"`[tools/register-auto.py (build debt m25): (a) {len(ok)} acronyms to enter as «auto», {len(two)} claimed by two long forms "
          f"(for the editor); (b) {len(pre)} prefix short forms, listed for a sample; (c) {len(settled)} of {ncand} open identity rows "
          f"settled by eo.wikipedia (dump of 2026-10-01) or the EdE (1933). The register is changed only by --write.]`", "",
          "## (c) Open rows settled by an entry", ""]
    for i, src, ev in settled:
        r = rows[i]; md.append(f"- {r[0]} = {r[1]} ({r[3]}): {src}, {ev}")
    md += ["", "## (a) Acronyms, initial for initial, in the same profile", ""]
    md += [f"- {x} = {L} ({len(w)} profiles: {', '.join(w[:4])}{' …' if len(w) > 4 else ''})" for x, L, w in ok]
    md += ["", "## (a) Acronyms two long forms claim (for the editor)", ""]
    md += [f"- {x} ~ {L} ({', '.join(w[:3])})" for x, L, w in two]
    md += ["", "## (b) Prefix short forms (a sample first; none admitted)", ""]
    md += [f"- {s} ~ {L} ({len(w)} profiles)" for s, L, w in pre[:300]] + ([f"- (and {len(pre) - 300} more)"] if len(pre) > 300 else [])
    open(OUT + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    with open(OUT + ".tsv", "w", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["rule", "name", "same_as", "relation", "evidence"])
        for i, src, ev in settled: w.writerow(["c", rows[i][0], rows[i][1], rows[i][3], f"{src}: {ev}"])
        for x, L, ws in ok: w.writerow(["a", x, L, "short form", "; ".join(ws)])
        for x, L, ws in two: w.writerow(["a?", x, L, "short form", "; ".join(ws)])
        for s, L, ws in pre: w.writerow(["b", s, L, "short form", "; ".join(ws)])
    print(f"(a) {len(ok)} acronyms, {len(two)} for the editor; (b) {len(pre)} prefixes listed; (c) {len(settled)} of {ncand} open "
          f"identity rows settled → {os.path.relpath(OUT, ROOT)}.md/.tsv")
    if "--write" not in a: return
    log = os.path.join(G, "profiles", "build", f"REGISTER-AUTO-APPLIED-{today}.tsv")
    if os.path.exists(log): sys.exit(f"refusing: {log} exists")
    L = [["what", "row", "name", "same_as", "old_status", "new_status"]]
    for i, src, ev in settled:
        r = rows[i]; r += [""] * (9 - len(r)); old = r[7]
        r[7] = f"auto ({src}: {ev})"; r[8] = (r[8] + " " if r[8] else "") + f"[auto: was «{old}»; tools/register-auto.py {today}]"
        L.append(["status", "", r[0], r[1], old, r[7]])
    for x, Lf, ws in ok:
        r = [x, Lf, Lf, "short form", "", "", f"the kind fields of {', '.join(ws[:4])}", f"auto (acronym: initial for initial, in the same profile)", f"tools/register-auto.py {today}"]
        rows.append(r); L.append(["added", "\t".join(r), x, Lf, "", r[7]])
    open(REG, "w", encoding="utf-8").write("".join(head) + "\n".join("\t".join(r) for r in rows) + "\n")
    with open(log, "x", encoding="utf-8") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows(L)
    print(f"written: {len(settled)} statuses, {len(ok)} rows; the log {os.path.relpath(log, ROOT)} (--reverse it to undo)")


if __name__ == "__main__":
    main()
