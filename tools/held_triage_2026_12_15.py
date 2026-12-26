#!/usr/bin/env python3
"""Cupel 32's surname-alone holds triaged by tool (Ezri, 2026-12-15; ruled by the editor 16:3x to 17:1x).

    python3 held_triage_2026_12_15.py [--write]

Reads delegitoj-2026-12-15c32.tsv, its «held: nur la familia nomo» rows. Each printed name is cut into words, titles and particles left out:
  - an exact roster hit is placed on the word it matches; a hit on the first word of a name of two or more words is a forename hit;
  - a near hit (class A, no exact hit on the surname) is placed on the word it is nearest to, kept only on the last word, and scored by
    name-ungarble.py's score_one with the editor's weights as a misreading of the roster form; the cut is -1, not the editor's +1, since the score
    reads the printed form as the misreading, so a true variant (Rizzo ~ rizo, Boettcher ~ bottcher) falls to -0.5 or -1;
  - the forename test: the printed first given name's initial, and its first three letters, against those the candidate's profile prints
    before the surname, an initial counted one across languages (K/C/Q, W/V, I/J/Y/G/H, Ph/F).
Classes: E1 forename agrees; E2 initial agrees with an initial on one side; E3 initial agrees, forenames differ; F initial differs;
C no given name printed; D a candidate profile prints none; A near spellings only; B the only exact hit a forename.
THE JOINS (the editor 17:1x): E1 and E2 not on a card person's profile, and A's E1 (score -1 or better), where exactly one candidate
agrees; a card person's profile (a stem frozen under smelt/*/PROFILE-FROZEN-2026-12-14s.md) is never joined by tool, but listed for Ezri's
hand reading. --write: held-tool-rulings-2026-12-15c32.tsv (year, pdf, printed name, stem, ruling, why), read by
tools/oficiala-jarlibro-extract.py's held_rulings beside the legiloj's returns; and HELD-TRIAGE-2026-12-15c32.tsv, every hold with its class.
"""
import csv, glob, os, re, sys, io, contextlib, collections, importlib.util, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.dirname(os.path.dirname(HERE)) + "/"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(G.rstrip("/")))) + "/"
TAG = "2026-12-15c32"
CARD = {os.path.basename(os.path.dirname(p)) for p in glob.glob(G + "smelt/*/PROFILE-FROZEN-2026-12-14s.md")}
def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
TITLE = re.compile(r"^(?:F-?[iı]no|S-?[iı]no|S-?[iı]noj|D-?r[iı]no|S-?ro|D-?ro|Dro|Fino|Sino|Sro|Prof|Pastro|Abato|Mr|Mrs|Miss|Mme|Mlle|M|Inĝ|Ing|Dr|Fr|Frl|Hr|Fru|Pan|Pani|Sr|Sra|Srta|Sig|Sinjoro|Fraŭlino|Sinjorino|Profesoro|Profesoron|Doktoro|Doktoron|Kapitano|Generalo|Leŭtenanto|Inĝeniero|Advokato|Konsulo|Barono|Grafo|Grafino|Princo|Princino|Frato|Fratoj|Patro|Kolonelo|Majoro|Direktoro|Redaktoro|Kamarado|Sankta|Sankt|Saint|Pastoro|Episkopo|Instruisto|Sinjoron|Fraŭlinon|Sinjorinon|Fratino|Senatano|Deputito|Ministro|Kavaliro|Reĝo|Graf|Herr|Frau|Fräulein|Professor|Doctor|Captain|Monsieur|Madame|Mademoiselle|Señor|Don|Doña|Dom)\.?$", re.I)
PART = {"da", "de", "do", "dos", "das", "del", "della", "van", "von", "der", "den", "ten", "la", "le", "y", "e", "di", "du"}
EQ = {"k": "c", "q": "c", "w": "v", "j": "i", "y": "i", "g": "i", "h": "i"}
def stem3(w):
    f = fold(w)
    if f.startswith("ph"): f = "f" + f[2:]
    return EQ.get(f[0], f[0]) + f[1:3]
def ini_of(w):
    f = fold(w)
    if f.startswith("ph"): return "f"
    return EQ.get(f[0], f[0])
PROF = {}
_NF = None
def NF():
    """tools/name-fold-candidates.py, for its line_given: the project's reader of the given names a line sets before a surname
    (titles, «S-ro», ordinary and stray words such as Herrn, Lehrer, Oberlehrer left out)."""
    global _NF
    if _NF is None:
        saved, sys.argv = sys.argv, ["x"]
        with contextlib.redirect_stdout(io.StringIO()):
            s_ = importlib.util.spec_from_file_location("nf", ROOT + "tools/name-fold-candidates.py"); m = importlib.util.module_from_spec(s_); s_.loader.exec_module(m)
        sys.argv = saved; _NF = m
    return _NF
_LEX = None
def LEX():
    """The forenames the yearbooks themselves print: every word before the last of a person's printed name, three letters or more,
    not an initial, folded, met twice or more over the 33,802 persons (2026-12-15: line_given alone took «Leipzig Degen», «Esperanto
    Burkhardt» as forenames)."""
    global _LEX
    if _LEX is None:
        c = collections.Counter()
        for r in csv.DictReader(open(os.path.join(HERE, f"delegitoj-{TAG}.tsv"), encoding="utf-8"), delimiter="\t"):
            ws = words_of(re.sub(r"\([^)]*\)?", " ", r["name as printed"]))
            for w in ws[:-1]:
                if len(w) >= 3 and not w.endswith(".") and w.isalpha(): c[fold(w)] += 1
        nf = NF()
        _LEX = {w for w, n in c.items() if n >= 2 and w not in nf.TITLES and w not in nf.STOP and not w.startswith("esperant")}
    return _LEX
HEADRX = re.compile(r"^- \$\$\$ (.+?) \$\$\$")
def given(label):
    """(initials, forename stems) the profile's lines set before its surname, by line_given, line by line (2026-12-15 17:5x: the
    first reader here took the first word of any run of words before the surname, so «kaj Richard Hering» gave «kaj», dropped, and
    «Lehrer Degen» gave an L; found by the blind 40 and the editor's ruling)."""
    if label in PROF: return PROF[label]
    p = G + f"profiles/{label}.md"; s, full, words = set(), set(), set()
    if os.path.exists(p):
        nf = NF()
        for l in open(p, encoding="utf-8"):
            m = HEADRX.match(l)
            if not m: continue
            head = re.sub(r"\s*\(.*", "", m.group(1)).strip()
            for w in nf.line_given(head, l[m.end():]):
                if TITLE.match(w) or not w: continue
                if len(w) <= 2 or w.endswith("."): s.add(ini_of(w)); continue     # an initial
                if fold(w) not in LEX(): continue     # a capitalised word the yearbooks never print as a forename (Leipzig, Esperanto, April)
                s.add(ini_of(w)); full.add(stem3(w)); words.add(w)
    PROF[label] = (s, full, words); return PROF[label]
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]
_NG = None
def NG():
    global _NG
    if _NG is None:
        saved, sys.argv = sys.argv, ["x"]
        with contextlib.redirect_stdout(io.StringIO()):
            s = importlib.util.spec_from_file_location("ng", ROOT + "tools/name-ungarble.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
        sys.argv = saved
        _NG = (m, m.surnames() if m.SURNAMES else None)
    return _NG
NL = {}
def nlines(h):
    if h not in NL:
        p = G + f"profiles/{h}.md"
        NL[h] = sum(1 for l in open(p, encoding="utf-8") if l.startswith("- ")) if os.path.exists(p) else 0
    return NL[h]
def words_of(name):
    name = re.sub(r"\([^)]*\)?", " ", name)     # a bracketed prefix, «(Esp. Servo Korporacio) C. C. COIGNE» (the second blind 40)
    ws = [w.strip(",.;:()") for w in re.split(r"\s+", name) if w.strip(",.;:()")]
    return [w for w in ws if not TITLE.match(w)]
def forename_test(g0, cands):
    """The class by the first given name g0 against each candidate; and the one candidate it agrees with, if exactly one."""
    if not g0 or not g0[:1].isalpha(): return "C", None
    prof = {h: given(h) for h in cands}
    if any(not prof[h][0] for h in cands): return "D", None
    full = len(g0) > 2 and not g0.endswith(".")
    agree = [h for h in cands if ini_of(g0) in prof[h][0]]
    e1 = [h for h in agree if full and stem3(g0) in prof[h][1]]
    if e1: return "E1", (e1[0] if len(e1) == 1 else None)
    # A FORENAME MISREAD (the editor 17:5x, on the blind 40's THBODOR DEGEN, HĤANs SCHMIEDEBERG, EpUARD GAZDIK: the name folding
    # wanted here too): the printed forename scored by name-ungarble's score_one against each forename the profile prints; at the editor's bar
    # of +1 it agrees (E1f), from -1 to +1 it may (E3f, held), below -1 the test stands
    if full:
        ng, _a = NG(); best = None
        for h in cands:
            for f in prof[h][2]:
                try: sc = ng.score_one(g0.upper(), 1, f.upper(), 5, False, True, None, [], ng.WEIGHTS)[0]
                except Exception: continue
                if best is None or sc > best[0]: best = (sc, h)
        if best and best[0] >= 1:
            hs = {h for h in cands for f in prof[h][2] if ng.score_one(g0.upper(), 1, f.upper(), 5, False, True, None, [], ng.WEIGHTS)[0] >= 1}
            return "E1f", (best[1] if len(hs) == 1 else None)
        if best and best[0] >= -1: return "E3f", None
    if not agree: return "F", None
    if full and all(prof[h][1] for h in agree): return "E3", None
    return "E2", (agree[0] if len(agree) == 1 else None)
def classify(r):
    name = r["name as printed"]; ws = words_of(name); fw = [fold(w) for w in ws]
    hits = [x.split(" (")[0].strip() for x in r["roster hits (borne out by)"].split("; ")]
    kinds = {x.split(" (")[0].strip(): x for x in r["roster hits (borne out by)"].split("; ")}
    exact = [h for h in hits if "(exact" in kinds[h] and h not in PART]
    sur = []
    for h in exact:
        idx = [i for i, w in enumerate(fw) if w in h.split("-")]
        if idx and len(ws) >= 2 and max(idx) == 0: continue
        # a hit on a middle word that the yearbooks print as a forename is a second forename (GEORGE HENRY GIBSON → «henry»,
        # JUAN VICENTE MERLOTTI → «vicente»); an Iberian first surname is no forename (Jost Oros Jimeno), so it stays
        if idx and len(ws) >= 3 and max(idx) < len(ws) - 1 and all(fw[i] in LEX() for i in idx) and fw[-1] not in LEX(): continue     # not where the last word is a forename itself (NAGY LAJOS, Hungarian order)
        sur.append(h)
    if exact and not sur: return "B", None, "", ""
    if sur:
        first = min([i for h in sur for i, w in enumerate(fw) if w in h.split("-")] or [len(ws) - 1])
        gv = [w for w in ws[:first] if fold(w) not in PART]
        k, st = forename_test(gv[0] if gv else "", sur)
        return k, st, "", ";".join(sur)
    # class A: the near hits, scored
    ng, attest = NG(); best = None
    for h in hits:
        if "(near" not in kinds[h] or h in PART or not fw: continue
        hf = h.replace("-", " ")
        i = min(range(len(fw)), key=lambda k: lev(fw[k], hf))
        if i != len(fw) - 1: continue
        try: sc = ng.score_one(ws[i].upper(), 1, hf.upper(), nlines(h), False, True, attest, [], ng.WEIGHTS)[0]
        except Exception: continue
        if best is None or sc > best[0]: best = (sc, h, i)
    if best is None: return "A0", None, "", ""
    sc, h, i = best
    if sc < -1: return "A-", None, f"{sc:.1f}", h
    gv = [w for w in ws[:i] if fold(w) not in PART]
    k, st = forename_test(gv[0] if gv else "", [h])
    return "A" + k, st, f"{sc:.1f}", h
def work(rows): return [classify(r) for r in rows]
RAWP = {}
def alia_guard(r, k, cand):
    """THE GUARDS ON «ALIA» (the blind 40s of 2026-12-15 17:4x-17:5x): a bracket in the printed name; the printed town in a candidate's
    profile; E3 where the profile also names a man by that initial alone (W. Burkhardt beside Max and Fritz). The misread forename
    (THBODOR DEGEN) is caught before, by name-ungarble in forename_test (E1f, E3f)."""
    if "(" in r["name as printed"]: return "a bracket in the name"
    cands = cand.split(";") if cand else []
    for h in cands:
        if h not in RAWP:
            p = G + f"profiles/{h}.md"; RAWP[h] = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    tw = fold((r["town"] or "").split()[0]) if r["town"] else ""
    if len(tw) >= 4 and any(tw[:6] in fold(RAWP[h]) for h in cands): return "the town in the profile"
    if k == "E3":
        ws = words_of(r["name as printed"])
        if ws and any(re.search(r"\b" + re.escape(ws[0][0].upper()) + r"\.\s+(?:[A-Z]\.\s+)*(?i:" + re.escape(h.split("-")[-1]) + r")\b", RAWP[h]) for h in cands):
            return "the profile names a man by that initial alone"
    return ""
def main():
    rows = [r for r in csv.DictReader(open(os.path.join(HERE, f"delegitoj-{TAG}.tsv"), encoding="utf-8"), delimiter="\t") if r["verdict"] == "held: nur la familia nomo"]
    import multiprocessing as mp
    J = 7; parts = [rows[i::J] for i in range(J)]
    with mp.Pool(J) as pool: res = pool.map(work, parts)
    out = []
    for j, part in enumerate(parts):
        for r, c in zip(part, res[j]): out.append((r, c))
    cnt = collections.Counter(); rul, card = [], []
    for r, (k, st, sc, cand) in out:
        cnt[k] += 1
        if k in ("E1", "E1f", "E2", "AE1", "AE1f") and st:
            if st in CARD: card.append((r, k, st)); cnt["card: Ezri by hand"] += 1; continue
            why = {"E1": "la antaŭnomo kongruas kun la profilo", "E1f": "la antaŭnomo, mislegita, kongruas laŭ name-ungarble", "AE1f": f"la antaŭnomo, mislegita, kongruas laŭ name-ungarble; la familia nomo laŭ name-ungarble {sc}", "E2": "la inicialo kongruas kun la profilo",
                   "AE1": f"la antaŭnomo kongruas; la familia nomo laŭ name-ungarble {sc}"}[k]
            rul.append((r["year"], r["pdf"], r["name as printed"], st, "sama", why)); cnt["joined by tool"] += 1
        elif k in ("E1", "E1f", "E2", "AE1", "AE1f"): cnt["agrees with two candidates: held"] += 1
        elif k in ("E3", "F"):
            g = alia_guard(r, k, cand)
            if g: cnt[f"{k} held: {g}"] += 1; continue
            rul.append((r["year"], r["pdf"], r["name as printed"], cand.split(";")[0], "alia",
                        "la antaŭnomo malsamas ol ĉiu, kiun la profilo donas" if k == "E3" else "la inicialo malsamas ol ĉiu, kiun la profilo donas")); cnt["alia by tool"] += 1
        elif k in ("A-", "A0"):
            rul.append((r["year"], r["pdf"], r["name as printed"], cand, "ne en la listo",
                        f"nur proksimaj formoj, sub la sojlo de name-ungarble ({sc})" if k == "A-" else "nur proksimaj formoj, neniu ĉe la familia nomo")); cnt["ne en la listo by tool"] += 1
    for k in sorted(cnt): print(f"{cnt[k]:6}  {k}")
    if "--compare" in sys.argv:
        old = {(r["year"], r["pdf"], r["name as printed"]): r["stem"] for r in csv.DictReader((l for l in open(os.path.join(HERE, f"held-tool-rulings-{TAG}.tsv"), encoding="utf-8") if not l.startswith("#")), delimiter="\t")}
        new = {(y, p_, n): st for y, p_, n, st, _r, _w in rul}
        lost = [k for k in old if k not in new]; gained = [k for k in new if k not in old]; moved = [k for k in new if k in old and new[k] != old[k]]
        print(f"compare: old {len(old)}, new {len(new)}, lost {len(lost)}, gained {len(gained)}, moved {len(moved)}")
        with open(sys.argv[sys.argv.index("--compare") + 1], "w", encoding="utf-8") as fh:
            for k in lost: fh.write(f"LOST\t{k}\t{old[k]}\n")
            for k in gained: fh.write(f"GAINED\t{k}\t{new[k]}\n")
            for k in moved: fh.write(f"MOVED\t{k}\t{old[k]} -> {new[k]}\n")
        return
    if "--write" not in sys.argv: return
    rp = os.path.join(HERE, f"held-tool-rulings-{TAG}.tsv")
    if os.path.exists(rp): sys.exit("refusing to overwrite " + rp)
    with open(rp, "x", encoding="utf-8", newline="") as fh:
        fh.write(f"# held_triage_2026_12_15.py --write: the tool's rulings on cupel 32's surname-alone holds: «sama» (approved by the editor 17:1x), «alia» and «ne en la listo» after the blind 40s (approved by the editor 18:0x); only «sama» adds a line\n")
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(["year", "pdf", "name as printed", "stem", "ruling", "why"]); w.writerows(rul)
    with open(os.path.join(HERE, f"HELD-TRIAGE-{TAG}.tsv"), "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(["year", "pdf", "line", "town", "name as printed", "class", "stem joined", "score", "candidates", "card"])
        for r, (k, st, sc, cand) in out: w.writerow([r["year"], r["pdf"], r["line"], r["town"], r["name as printed"], k, st or "", sc, cand, "card" if st in CARD else ""])
    with open(os.path.join(HERE, f"HELD-CARD-{TAG}.md"), "x", encoding="utf-8") as fh:
        fh.write(f"# Cupel 32: the holds that agree with a card person's profile, for Ezri's hand reading ({len(card)})\n\n")
        for r, k, st in card: fh.write(f"- {r['year']}, PDF {r['pdf']}, l. {r['line']} · {r['town']} · {r['code']}: «{r['name as printed']}» · {r['the rest'][:120]} · {k} → `{st}`\n")
    print("wrote", rp)
if __name__ == "__main__": main()
