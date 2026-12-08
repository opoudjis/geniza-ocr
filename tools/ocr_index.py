#!/usr/bin/env python3
"""ocr_index — an index of a text's word forms, so that a name (or a whole roster) is matched against each distinct
form ONCE, and its hits looked up, instead of the text being scanned once per name (on the editor's decision of
2026-10-06 that the dowse must be able to run on just one item at a time (one journal run), with all the roster's
names against one item, which makes the lexicon more critical).

    (import) idx = build(text)            # text marked «=== page N ===»
             hits = match(name, idx)      # [(page, how, as read)]

THE RULE IS THE NAME SEARCH'S, NOT A NEW ONE. match() gives exactly what tools/ocr-name-search.py find() gives page by
page — the same spellings and allowances (name_targets), the same comparison (close), the same joins (a word; else the
first matching part of a hyphenated word; two adjacent words joined; a line-end fragment with one of the next WINDOW
words), and the same rule that a name's second form is tried only on pages its first form did not hit. Checked by
tools/ocr-index-check.py against find() before use. Forms are pre-filtered by length and alphabet within bounds wide
enough for every rule (Russian endings, a name glued to a short word, transliteration); the check is what proves them.
"""
import collections, importlib.util, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("ns", os.path.join(HERE, "ocr-name-search.py"))
NS = importlib.util.module_from_spec(_s); _s.loader.exec_module(NS)
PAGE = re.compile(r"^=== page (\d+) ===\s*$", re.M)
_CYR = NS._CYRRE


def pages(text):
    parts = PAGE.split(text)
    return [(int(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)] or [(0, text)]


class Index:
    def __init__(self):
        self.words = collections.defaultdict(list)   # form -> [(page, as read)]
        self.parts = collections.defaultdict(list)   # part form -> [(page, occ, k, token form, as read)]
        self.pairs = collections.defaultdict(list)   # joined form -> [(page, as read)]
        self.splits = []                             # (page, fragment form, as read, [(form, as read)] of the next WINDOW)
        self.buckets = {}                            # (kind, cyrillic?, length) -> [forms]
        self.loose = None                            # CAPS PREFILTER: {kind: forms admitted to the loose comparison}, or None for all

    def bucket(self):
        for kind, d in (("w", self.words), ("p", self.parts), ("j", self.pairs)):
            for f in d:
                if self.loose is not None and f not in self.loose[kind]: continue   # not capitalised: exact look-up only (match())
                cy = NS.is_cyr(f)
                self.buckets.setdefault((kind, cy, len(f)), []).append(f)
                if cy:   # also by the length of its transliteration, whole and stemmed (_lengths, the other alphabet)
                    for n in {len(NS.translit(f)), len(NS.translit(NS.stem(f)))}:
                        self.buckets.setdefault((kind, "tl", n), []).append(f)
        return self


_ALPHA = re.compile(r"[^\W\d_]")


def capitalised(raw):
    """the token's first letter is a capital (Σ, Д, Z, an all-capitals heading too); punctuation and digits before it skipped.
    A CAPITAL I READ AS «l» (2026-11-27, the caps test: «lnterŝ» in Helena): a token beginning «l» and a consonant counts as
    capitalised, so «lvanov» keeps its near misses (no Esperanto word begins so)."""
    m = _ALPHA.search(raw)
    if not m: return False
    if m.group().isupper(): return True
    nxt = _ALPHA.search(raw, m.end())
    return m.group() == "l" and bool(nxt) and nxt.start() == m.end() and nxt.group().lower() not in "aeiouyàáâäåèéêëìíîïòóôöùúûüŭ"


# THE CAPS PREFILTER (2026-11-27; the editor, on a 40-minute search of four pages: he suggested that for a small enough text it would be better to extract the proper names and search the other way round, then the editor chose to carry out the first two of the options offered). The loose comparison
# (near, confusion, translit, the joins: the cdist and close() of every spelling of every roster name against the forms of
# its length) is the cost, and it grows with the text's vocabulary; a Greek text's words all sit in the Latin buckets. In a
# SMALL text (`caps_under` words or fewer) only the forms that occur capitalised at least once go into the loose comparison:
# a proper name is capitalised. Every other form is still found when it is a name's own spelling exactly (match()'s exact
# look-up over all words, parts and pairs), so no exact hit is lost; what can be lost is a near miss written in lower case.
# NOT for a writer who capitalises no one (Ludovikito, the editor: Ludovikito capitalises no names, and his output is large enough that prefiltering would not be wanted in any case): his texts are over the threshold, and --caps-under 0 turns it off for any search.
CAPS_UNDER = 20000


def build(text, words_only=False, caps_under=None):
    """words_only (2026-10-17, the readers' roster at scale; the editor): the single words only, no parts, pairs or column splits. Those give only the «join» tier, which the
    readers' roster does not take (tools/dowse-reader-roster.py: exact, near, confusion), and the word pairs are most of
    the forms to compare. The strong tiers are the same or more: a name's second form is then tried on pages its first
    form hit only by a join. Not a presence record: its silences say nothing.
    caps_under: the caps prefilter's threshold in words (None or 0: off; ocr-dowse.py passes its --caps-under)."""
    idx = Index(); occ = 0
    lim = caps_under or 0                            # off unless the caller asks (tools/ocr-dowse.py --caps-under, default CAPS_UNDER)
    caps = bool(lim) and len(text.split()) <= lim
    loose = {"w": set(), "p": set(), "j": set()}
    for p, ptxt in pages(text):
        raw = NS.normalise(ptxt).split()
        toks = [NS.fold(t) for t in raw]
        parts = [] if words_only else [[NS.fold(x) for x in NS.PARTS.split(r) if NS.fold(x)] for r in raw]   # the name search's own rule
        rparts = [] if words_only or not caps else [[x for x in NS.PARTS.split(r) if NS.fold(x)] for r in raw]   # the same parts as printed
        for i, t in enumerate(toks):
            occ += 1
            cap = caps and capitalised(raw[i])
            if t:
                idx.words[t].append((p, raw[i]))
                if cap: loose["w"].add(t)
            if words_only:
                continue
            if len(parts[i]) > 1:
                for k, x in enumerate(parts[i]):
                    idx.parts[x].append((p, occ, k, t, raw[i]))
                    if cap or (caps and capitalised(rparts[i][k])): loose["p"].add(x)
            if i + 1 < len(toks) and toks[i + 1]:
                idx.pairs[t + toks[i + 1]].append((p, raw[i] + " " + raw[i + 1]))
                if cap or (caps and capitalised(raw[i + 1])): loose["j"].add(t + toks[i + 1])
            if raw[i].endswith(("-", "¬")) and t:
                idx.splits.append((p, t, raw[i], [(toks[j], raw[j]) for j in range(i + 1, min(len(toks), i + 1 + NS.WINDOW))]))
    if caps: idx.loose = loose
    return idx.bucket()


def _lengths(targets):
    """The buckets a form may be in and still match one of the targets, by any rule of close(): (cyrillic?, length),
    and ("tl", length) for a Cyrillic form by the length of its transliteration.

    THE OTHER ALPHABET BY LENGTH (2026-10-17; judged worth testing and approved by the editor): close() matches a Cyrillic word and a Latin
    one only by (a) the plain distance, within the allowance c, or (b) the distance of the Cyrillic one transliterated,
    whole or stemmed, within c + 1; the distance is never below the difference in length. So only forms within those
    lengths can match, and the rest are not compared: before, every form of the other alphabet up to 4 × the name's
    length was (Ruslanda Esperantisto, a Latin name against nearly every Russian word of the issue)."""
    out = set()
    for tg, _, c in targets:
        L, cyr = len(tg), NS.is_cyr(tg)
        for n in range(max(1, L - c - 3), L + c + 5):       # same alphabet: allowance, Russian endings, a glued word
            out.add((cyr, n))
        for n in range(max(1, L - c), L + c + 1):          # the other alphabet, (a) the plain distance
            out.add((not cyr, n))
        if cyr:                                            # (b) Latin forms near the name transliterated
            for x in {NS.translit(tg), NS.translit(NS.stem(tg))}:
                for n in range(max(1, len(x) - c - 1), len(x) + c + 2):
                    out.add((False, n))
        else:                                              # (b) Cyrillic forms whose transliteration is near the name
            for n in range(max(0, L - c - 1), L + c + 2):
                out.add(("tl", n))
    return out


def _cands(idx, kind, lens):
    """each form once (a Cyrillic form is in two kinds of bucket), the same-alphabet buckets first."""
    keys = sorted(lens, key=lambda k: (k[0] == "tl", str(k[0]), k[1]))
    return dict.fromkeys(f for k in keys for f in idx.buckets.get((kind,) + k, ()))


# THE PRE-FILTER (2026-10-24; the editor, on La Ondo de Esperanto's strong search still running after an hour: the name
# search was too slow, and name indexing should have taken care of it; the fix approved). The
# index saves reading the text once per name, but every name's spellings (up to 64, the measured confusions) were still
# put through close() against every form of its length buckets, one Python call each: on a poor OCR with Russian in it
# that is most of the hours. Each rule of close() matches only where an edit distance on some form of the two words is
# within an allowance: the words (c), their Russian stems (c), a Cyrillic word transliterated, whole or stemmed, against
# the Latin one (c + 1), the small-capital folds (c), a word's part before a glued function word (c), the Polish stems
# (1). So a form none of those distances admits for any spelling cannot match, and the distances are taken for all the
# forms of a bucket at once (rapidfuzz's cdist, in C). What passes still goes through close(), the judge: the hits are
# the same by construction (checked: tools/ocr-index-check.py, and the strong search of a source against its record).
try:
    import numpy as _np
    from rapidfuzz import process as _RP
    from rapidfuzz.distance import Levenshtein as _LV
except ImportError:
    _RP = None


def _glue_prefixes(t):
    return [t[:k] for k in range(1, len(t)) if t[k:] in NS._GLUE]


def _forms_of(idx, key):
    """a bucket's forms and their transforms, computed once per index."""
    if not hasattr(idx, "_tf"): idx._tf = {}
    if key not in idx._tf:
        B = idx.buckets.get(key, [])
        gp, go = [], []
        for i, f in enumerate(B):
            for p in _glue_prefixes(f): gp.append(p); go.append(i)
        idx._tf[key] = {"w": B, "stem": [NS.stem(f) for f in B], "tl": [NS.translit(f) for f in B],
                        "tls": [NS.translit(NS.stem(f)) for f in B], "sc": [f.translate(NS._SC) for f in B],
                        "ls": [NS.lstem(f) for f in B], "gp": gp, "go": _np.array(go, dtype=_np.int64)}
    return idx._tf[key]


def _admit(queries, caps, choices, extra=0):
    """the choices within its allowance (+ extra) of at least one query: a boolean array over the choices."""
    if not choices or not queries: return _np.zeros(len(choices), dtype=bool)
    caps = _np.asarray(caps) + extra
    m = _RP.cdist(queries, choices, scorer=_LV.distance, score_cutoff=int(caps.max()), dtype=_np.int32)
    return (m <= caps[:, None]).any(axis=0)


def _prefilter(idx, kind, lens, targets):
    """the forms of the buckets that some rule of close() may admit for some target (a superset of the matches)."""
    if _RP is None: return None
    q = [tg for tg, _, c in targets]; cs = [c for tg, _, c in targets]
    qs = [NS.stem(tg) for tg in q]; qsc = [tg.translate(NS._SC) for tg in q]; ql = [NS.lstem(tg) for tg in q]
    qt = [NS.translit(tg) for tg in q] + [NS.translit(NS.stem(tg)) for tg in q]; ct = cs + cs
    keep = set()
    for k in lens:
        T = _forms_of(idx, (kind,) + k)
        B = T["w"]
        if not B: continue
        ok = _admit(q, cs, B)
        ok |= _admit(qs, cs, T["stem"])
        ok |= _admit(q, cs, T["tl"], 1) | _admit(q, cs, T["tls"], 1)
        ok |= _admit(qt, ct, B, 1)
        ok |= _admit(qsc, cs, T["sc"])
        ok |= _admit(ql, [1] * len(ql), T["ls"])
        if T["gp"]:
            g = _admit(q, cs, T["gp"])
            ok[T["go"][g]] = True
        keep.update(B[i] for i in _np.flatnonzero(ok))
    return keep


def match_words(f, idx):
    """{form: why}: the word forms of idx that one form of a name matches, the first step of match() below on its own, for
    the stored index (tools/ocr-index-store.py, 2026-11-07): the result depends only on the name's form and the word's, so
    it can be kept. The prefilter's forms need no walk through _cands, which is the same forms in another order."""
    targets = NS.name_targets(f)
    lens = _lengths(targets)
    keep = _prefilter(idx, "w", lens, targets)
    out = {}
    for form in (keep if keep is not None else _cands(idx, "w", lens)):
        w = next((why for tg, why, c in targets if NS.close(form, tg, c)), None)
        if w is not None: out[form] = w
    return out


def _exact(idx, kind, d, targets):
    """the caps prefilter's exact look-up: the forms of d that equal a target and were left out of the loose buckets
    (not capitalised); [] when the prefilter is off, so the search is then exactly as before."""
    if idx.loose is None: return []
    return [tg for tg in dict.fromkeys(tg for tg, _, _ in targets) if tg in d and tg not in idx.loose[kind]]


def match(name, idx):
    """[(page, how, as read)] — what find(name, page text) returns, over every page of the indexed text."""
    out, done = [], set()
    for f in NS.forms(name):
        targets = NS.name_targets(f)
        memo = {}

        def near(t):
            if t not in memo:
                memo[t] = next((why for tg, why, c in targets if NS.close(t, tg, c)), None)
            return memo[t]

        lens = _lengths(targets)
        hits = collections.defaultdict(list)
        keep = _prefilter(idx, "w", lens, targets)   # None: no rapidfuzz, every form to close() as before
        for form in _cands(idx, "w", lens):
            if keep is not None and form not in keep: continue
            w = near(form)
            if w is not None:
                for p, r in idx.words[form]:
                    hits[p].append(("word" + w, r))
        for form in _exact(idx, "w", idx.words, targets):        # the caps prefilter: a name's own spelling, any case
            w = near(form)
            if w is not None:
                for p, r in idx.words[form]:
                    hits[p].append(("word" + w, r))
        part_hit = {}
        keep = _prefilter(idx, "p", lens, targets) if idx.parts else set()
        for form in list(_cands(idx, "p", lens)) + _exact(idx, "p", idx.parts, targets):
            if keep is not None and form not in keep and (idx.loose is None or form in idx.loose["p"]): continue
            w = near(form)
            if w is None:
                continue
            for p, occ, k, t, r in idx.parts[form]:
                if near(t) is None and (occ not in part_hit or k < part_hit[occ][1]):
                    part_hit[occ] = (p, k, w, r)
        for p, k, w, r in part_hit.values():
            hits[p].append(("part of a hyphenated word" + w, r))
        keep = _prefilter(idx, "j", lens, targets) if idx.pairs else set()
        for form in list(_cands(idx, "j", lens)) + _exact(idx, "j", idx.pairs, targets):
            if keep is not None and form not in keep and (idx.loose is None or form in idx.loose["j"]): continue
            w = near(form)
            if w is not None:
                for p, r in idx.pairs[form]:
                    hits[p].append(("two words joined" + w, r))
        for p, t, r, nxt in idx.splits:
            if any(tg.startswith(t[:max(2, len(t) - 1)]) for tg, _, _ in targets):
                for fj, rj in nxt:
                    w = near(t + fj) if fj else None
                    if w is not None:
                        hits[p].append(("column split" + w, r + " … " + rj)); break
        for p, hs in hits.items():
            if p not in done:
                out += [(p, how, r) for how, r in hs]
        done |= set(hits)
    return out


# THE INVERSE SEARCH (2026-11-27, Ezri; the editor 11:0x: he suggested that for a small enough text it would be better to extract the proper names and search the other way round; 14:0x: ruled by the editor). MEASURED first (the caps test, scratch caps_test.py):
# a strong search of four pages took 360-450 s whatever the text, because match() works name by name, every spelling of every
# roster name (name_targets, then the prefilter's cdist over each length bucket) once per search. Here the roster's spellings
# are made ONCE A ROSTER (kept, by the hash of the forms and of the matcher, under sources/ocr-work/roster-targets.noindex/) and
# the comparison is turned round: the text's loose forms (the caps prefilter's, so a small text) against all the spellings at
# once, by the same prefilter's distances (each rule of close() within its allowance), and what passes judged by close(), as
# match_words() does; every other form of the text looked up exactly. THE SAME HITS: match_words(f) is {form: why} for the forms
# close() admits for some spelling of f (the length buckets and the prefilter are only supersets, proved by
# tools/ocr-index-check.py), and here the candidates are the same prefilter's, so the forms judged and the «why» (the first
# spelling in order that close() admits) are the same; inverse_hits() applies match()'s page rule. The WORDS ONLY: for the strong
# search (build(words_only=True)), whose parts, pairs and splits are empty. tools/ocr-dowse.py uses it when the index has a caps
# prefilter (--inverse, default on; --no-inverse the old way).
_TT = {"w": lambda s: s, "stem": lambda s: NS.stem(s), "tl": lambda s: NS.translit(s), "tls": lambda s: NS.translit(NS.stem(s)),
       "sc": lambda s: s.translate(NS._SC), "ls": lambda s: NS.lstem(s)}
# (the spelling's transform, the form's transform, the allowance: c + n, or a fixed n where «fix»), _prefilter's rules in order
_RULES = (("w", "w", 0, False), ("stem", "stem", 0, False), ("w", "tl", 1, False), ("w", "tls", 1, False), ("tl", "w", 1, False),
          ("tls", "w", 1, False), ("sc", "sc", 0, False), ("ls", "ls", 1, True), ("w", "gp", 0, False))
ROSTER_CACHE = os.path.join(os.path.dirname(HERE), "published", "heterophony-resources", "geniza", "sources", "ocr-work", "roster-targets.noindex")


class Roster:
    """the roster's spellings, for the inverse search: fs, the name forms in order; targets[i], name_targets(fs[i]); by[kind],
    {length: ([strings], {string: [(allowance c, i)]})} for each transform of the spellings."""

    def __init__(self, fs):
        self.fs = list(fs)
        self.targets = [NS.name_targets(f) for f in self.fs]
        self.by = {}
        for kind, T in _TT.items():
            d = collections.defaultdict(lambda: collections.defaultdict(list))
            for i, tl in enumerate(self.targets):
                for tg, _, c in tl:
                    s = T(tg)
                    if s: d[len(s)][s].append((c, i))
            self.by[kind] = {L: (list(m), dict(m)) for L, m in d.items()}
        self.exact = {s: [i for _, i in v] for _, (_, m) in self.by["w"].items() for s, v in m.items()}


def roster_for(fs, cache=ROSTER_CACHE):
    """a Roster for these forms, from the cache when it holds one for the same forms and the same matcher; else made and kept."""
    import hashlib, pickle
    with open(os.path.join(HERE, "ocr-name-search.py"), "rb") as fh: mv = hashlib.sha1(fh.read()).hexdigest()
    key = hashlib.sha1(("\n".join(fs) + "\0" + mv).encode("utf-8")).hexdigest()
    p = os.path.join(cache, key + ".pickle")
    if os.path.exists(p):                    # kept as plain data, so the module's name at load does not matter
        R = Roster.__new__(Roster)
        with open(p, "rb") as fh: R.fs, R.targets, R.by, R.exact = pickle.load(fh)
        return R
    R = Roster(fs)
    os.makedirs(cache, exist_ok=True)
    tmp = p + f".{os.getpid()}.tmp"
    with open(tmp, "wb") as fh: pickle.dump((R.fs, R.targets, R.by, R.exact), fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, p)                       # whole or not at all; a new name per roster, never onto another's
    return R


def inverse_words(R, idx, workers=1):
    """{f: {form: why}} over the words of idx: what match_words(f, idx) gives for every form f of the roster R, the loose forms
    (idx.loose["w"], or every form when idx.loose is None) compared, every other form looked up exactly."""
    if _RP is None: raise RuntimeError("the inverse search needs rapidfuzz and numpy")
    loose = list(idx.words) if idx.loose is None else [f for f in idx.words if f in idx.loose["w"]]
    cand = set()
    ftf = {k: [T(f) for f in loose] for k, T in _TT.items()}
    ftf["gp"] = [_glue_prefixes(f) for f in loose]
    for tk, fk, n, fix in _RULES:
        qby = collections.defaultdict(list)            # the forms' transform by length: [(string, the form's number)]
        for j, x in enumerate(ftf[fk]):
            for s in (x if fk == "gp" else [x]):
                if s: qby[len(s)].append((s, j))
        tby = R.by[tk]
        cmax = n if fix else n + 2                     # name_targets' allowance is at most 2
        for L, qs in qby.items():
            qall = list(dict.fromkeys(s for s, _ in qs))
            qj = collections.defaultdict(list)
            for s, j in qs: qj[s].append(j)
            for L2 in range(max(1, L - cmax), L + cmax + 1):
                if L2 not in tby: continue
                strs, m = tby[L2]
                for b in range(0, len(qall), 2000):          # blocks of 2,000 forms by 50,000 spellings: 400 MB at most
                    qstr = qall[b:b + 2000]
                    for a in range(0, len(strs), 50000):
                        block = strs[a:a + 50000]
                        D = _RP.cdist(qstr, block, scorer=_LV.distance, score_cutoff=cmax, dtype=_np.int32, workers=workers)
                        for qi, ti in zip(*_np.nonzero(D <= cmax)):
                            d = int(D[qi, ti])
                            for c, i in m[block[ti]]:
                                if d <= (n if fix else c + n):
                                    for j in qj[qstr[qi]]: cand.add((j, i))
    out = collections.defaultdict(dict)
    for j, i in cand:
        form = loose[j]
        w = next((why for tg, why, c in R.targets[i] if NS.close(form, tg, c)), None)
        if w is not None: out[R.fs[i]][form] = w
    if idx.loose is not None:                           # the caps prefilter's exact look-up, as _exact() in match()
        for form in idx.words:
            if form in idx.loose["w"]: continue
            for i in R.exact.get(form, ()):
                w = next((why for tg, why, c in R.targets[i] if NS.close(form, tg, c)), None)
                if w is not None: out[R.fs[i]][form] = w
    return out


def inverse_hits(name, idx, M):
    """[(page, how, as read)]: what match(name, idx) gives on a words-only index, from inverse_words()'s M; the page rule (a
    name's second form only on pages its first did not hit) as in match()."""
    out, done = [], set()
    for f in NS.forms(name):
        hits = collections.defaultdict(list)
        for form, why in M.get(f, {}).items():
            for p, r in idx.words[form]:
                hits[p].append(("word" + why, r))
        for p, hs in hits.items():
            if p not in done: out += [(p, how, r) for how, r in hs]
        done |= set(hits)
    return out
