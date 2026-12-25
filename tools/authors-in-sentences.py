#!/usr/bin/env python3
r"""authors-in-sentences.py — the author of a journal's piece named in the biographies' sentences, not the journal alone.

    python3 tools/authors-in-sentences.py TAG [--people a,b] [--show] [--write] [--jobs N]     dry without --write

WHY. The editor, 2026-12-23, proofing Cart: a judgement attributed to a journal instead of its author.

FROM: smelt/authors/SIGNED-*.tsv (who signed the piece at each place; its column «use»), RIGHT-FORMS-*.tsv (the name's right
form; blank: the journal stays), RESEARCH-READ-*.tsv (notes on later research: the writer), PLACES-LF-*.tsv (Literatura Foiro, by its own index), TARGETS-*.tsv (the places where a
biography makes the journal the speaker). A place is found again by item, PDF page and line in LINE-KEYS-<tag>.tsv, and its
label by LABELS-<tag>.tsv, so a renamed siglum does no harm.

INTO smelt/<stem>/S4-LABELLED-<tag>.md, AFTER tools/fact-labels.py, which writes that file anew:
  - all the journal's places under one speaker by one author, certain:  «Jos. Jamin en *La Belga Sonorilo* nomas …»
    likely: «*La Belga Sonorilo* (verŝajne Jos. Jamin) nomas …»: the doubt falls on the author, not on what was said;
  - places by different hands, or a wording the rule cannot turn: the name beside its own place, «[LInt 1904.7:210c (de M.)]»;
  - the author named in the sentence already: nothing;
  - for the hand (smelt/authors/IN-SENTENCES-HAND-<tag>.tsv): voices the journal only quotes, the person's own pieces, a
    sentence whose speaker is the editors.
Every place is accounted for in smelt/authors/IN-SENTENCES-<tag>.tsv (written by a run on everyone).
A second run changes nothing. Ezri, 2026-12-24."""
import collections, csv, glob, multiprocessing, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smelt_voices as VO          # the author of a fact line: by the fact's words first, then by the line's number (2026-12-24)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "smelt")
A = os.path.join(S, "authors")
OWN_ACT = re.compile(r"(?:re)?(?:presis|presas|aperigis|aperigas|publikigis|publikigas|eldonis|citis|citas|tradukis)$")
ADV = r"(?:(?:ne|ankaŭ|tamen|jam|nur|eĉ|ja|poste|tre|plu|mem|\w+e) )*"
CITE = re.compile(r"\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\]")
SUP = "¹²³⁴⁵⁶⁷⁸⁹⁰"
END = re.compile(rf"\][{SUP}]*[.!?][{SUP}]*(?=\s|$)")
NO_NAME = re.compile(r"nelegebl|^redakci", re.I)          # «Nelegebla subskribo» is no name: the journal stays
MISPRINT = {"Hilari S. Chapmsn": "Hilari S. Chapman"}          # in Literatura Foiro's own index
OWN = {("beauchemin", "Lumo 1902:≈50h"): "li mem"}          # read by hand (Ezri, 2026-12-24): the praise of the four speakers is by one of them
NOTE = re.compile(r" \((?:verŝajne )?de [^()]*\)$")


TARGETS_OF = {"georgo-davidov": "davidov"}          # the target table was made while both Davidovs shared one folder (2026-12-24)


def rd(path):
    rows = [l for l in open(path, encoding="utf-8").read().split("\n") if l and not l.startswith("#")]
    return list(csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE))


def newest(pat):
    """The tables of this name, but never one whose file name says it is not yet checked (Garak, 2026-12-24)."""
    return sorted(p for p in glob.glob(os.path.join(A, pat)) if "NOT-YET-CHECKED" not in p)


def authors():
    """(item, pdf, line) → (form, certain?, quoted?); a place whose form is blank is left out."""
    forms, out, clash = {}, {}, []
    for p in newest("RIGHT-FORMS-*.tsv"):
        for r in rd(p): forms[r["as_scanned"]] = (r["right_form"] or "").strip().rstrip(",")
    for p in newest("SIGNED-*.tsv"):
        for r in rd(p):
            f = forms.get(r["name_as_signed"], "")
            if r["use"] not in ("name", "quoted") or not f or NO_NAME.search(f): continue
            k, v = (r["item"], r["pdf"], r["line"]), (f, r["certain_or_likely"] == "certain", r["use"] == "quoted")
            if out.get(k, v) != v: clash.append((k, out[k], v))
            out[k] = v
    for p in newest("RESEARCH-READ-*.tsv"):          # the notes on later research (2026-12-24): the writer of the piece that reports it
        for r in rd(p):
            f = (r["w_form"] or "").strip().rstrip("?").strip()
            if r["w_use"] not in ("name", "quoted") or not f or NO_NAME.search(f): continue
            sure = r["w_certain_or_likely"] == "certain" and "?" not in r["w_form"]
            out.setdefault((r["item"], r["pdf"], r["line"]), (f, sure, r["w_use"] == "quoted"))
    for p in newest("PLACES-LF-*.tsv"):
        for r in rd(p):
            if r["verdict"] == "one" and r["author"] and not NO_NAME.search(r["author"]):
                out[(r["item"], r["pdf"], r["line"])] = (re.sub(r", (?=[^,]+$)", " kaj ", MISPRINT.get(r["author"].strip(), r["author"].strip())), r["how"] != "offset near", False)
    return out, clash


def places(cite, labels):
    """The labels of one citation bracket, each with where it ends: siglum and volume are carried on as printed."""
    out, prev, pos = [], "", 1
    for part in re.split(r"([;,] )", cite[1:-1]):
        if part in ("; ", ", "):
            pos += 2; continue
        t = NOTE.sub("", re.sub(r"</?sub>", "", part))
        tries = [t]
        if prev:
            tries += [prev.split(" ", 1)[0] + " " + t, prev.rsplit(":", 1)[0] + ":" + t]
        lb = next((x for x in tries if x in labels), None)
        if lb: prev = lb
        pos += len(part)
        out.append((lb or t, pos))
    return out


def named(form, text):
    """The author stands in the sentence already: the whole form, or the surname of a form that has one."""
    if re.search(rf"(?<!\w){re.escape(form)}", text): return True
    w = [x for x in re.findall(r"[^\W\d_][\w'’-]+", form) if x[0].isupper() and len(x) > 2 and x not in ("Prof", "D-ro", "S-ro")]
    return bool(w) and re.search(rf"(?<!\w){re.escape(w[-1])}(?!\w)", text, re.I) is not None


def fact_lines(d, tag):
    """(L-number, the fact line): from LINE-KEYS, or, in a folder made before that table (Jonko Davidov's), from PROFILE-LABELLED."""
    p = os.path.join(d, f"LINE-KEYS-{tag}.tsv")
    if os.path.exists(p): return [(r["L"], r["line"] or "") for r in rd(p)]
    return re.findall(r"^[^\n]+? : L(\d+) : (.*)$", open(os.path.join(d, f"PROFILE-LABELLED-{tag}.md"), encoding="utf-8").read(), re.M)


def person(stem, tag, auth, targets, journals, by_siglum):
    d = os.path.join(S, stem); path = os.path.join(d, f"S4-LABELLED-{tag}.md")
    text = open(path, encoding="utf-8").read()
    label = {r["L"][1:]: r["label"] for r in rd(os.path.join(d, f"LABELS-{tag}.tsv"))}
    labels, who, jour, key = set(label.values()), {}, {}, {}
    for L, fact in fact_lines(d, tag):
        if L not in label: continue
        a = VO.writer(fact)
        for m in re.finditer(r" · ([^\s·,]+), PDF (\d+)[^·]*?, l\. ?(\d+)", fact):
            k = m.groups()
            # a person the target table never looked at: the journal by the label's siglum
            j = targets.get(k) if targets else by_siglum.get(label[L].split(" ")[0]) if a else None
            if j:
                jour[label[L]] = j; key[label[L]] = k
                if a: who[label[L]] = a
    log, edits, start = [], {}, 0
    stop = text.find("\n## Referencoj"); stop = len(text) if stop < 0 else stop

    def note(kind, lb, sent, after=""):
        f, sure, _ = who[lb]
        log.append((stem, kind, lb, f, "certain" if sure else "likely", sent.strip(), after.strip()))

    for line in text[:stop].split("\n"):
        a, start = start, start + len(line) + 1
        cuts = [0] + [m.end() for m in END.finditer(line)] + [len(line)]
        for i, j in zip(cuts, cuts[1:]):
            sent, P = line[i:j], []
            for c in CITE.finditer(sent):
                P += [(lb, c.start(), c.start() + e) for lb, e in places(c.group(), labels)]
            if not any(lb in who for lb, _, _ in P): continue
            if len(re.sub(r"[\W\d_]", "", CITE.sub("", sent))) < 8: continue          # a list of sources, not a sentence
            ment = [(m.start(), m.end(), m[1]) for m in re.finditer(r"\*([^*\n]+)\*", sent) if m[1] in journals]
            groups = collections.OrderedDict()
            for lb, cs, e in P:
                if lb in who:
                    own = [m for m in ment if m[2] == jour[lb] and m[1] <= cs]
                    groups.setdefault(own[-1] if own else None, []).append((lb, cs, e))
            for g, mine in groups.items():
                rest = []
                for lb, cs, e in mine:
                    f, sure, quoted = who[lb]
                    if NOTE.search(sent[:e]): note("done before", lb, sent)
                    elif quoted: note("HAND: quoted voice", lb, sent)
                    elif (stem, lb) in OWN and g is not None: edits[a + i + e] = f" ({'' if sure else 'verŝajne '}de {OWN[(stem, lb)]})"; note("beside the place", lb, sent, sent)
                    elif re.search(rf"(?<!\w){re.escape(stem.split('-')[-1])}(?!\w)", f, re.I): note("HAND: the person's own piece", lb, sent)
                    elif named(f, CITE.sub("", sent)): note("named already", lb, sent)          # in the words, not beside another place
                    elif g is None: note("the journal is not the speaker there", lb, sent)
                    else: rest.append((lb, cs, e))
                if not rest: continue
                s, e0, jn = g
                tr = re.match(r" \[[^\[\]:]{3,80}\]", sent[e0:])          # the title's own translation, «*L'Espérantiste* [La Esperantisto] (1904)», stays beside it
                if tr: e0 += tr.end()
                before, aft = sent[:s], sent[e0:]
                if re.search(r"\b(?:redakcio|redaktoro|redaktejo|recenzanto|raportanto|korespondanto) de $", before):
                    # «la raportanto de *J*» made known; what the editors say as a body, or a name not of this sentence: beside the place
                    for lb, cs, e in rest:
                        f, sure, _ = who[lb]; w = "" if sure else "verŝajne "
                        if cs > e0 and not before.endswith("redakcio de "): edits[a + i + e0] = f" ({w}{f})"; note("in the sentence", lb, sent, sent[:e0] + f" ({w}{f})" + sent[e0:])
                        else: edits[a + i + e] = f" ({w}de {f})"; note("beside the place", lb, sent, sent[:e] + f" ({w}de {f})" + sent[e:])
                    continue
                # every place of the same journal that this mention speaks for, whether an author is known for it or not
                sig = rest[0][0].split(":")[0].split(" ")[0]
                last = min([m[0] for m in ment if m[0] > s and m[2] == jn], default=len(sent))
                other = min([m[0] for m in ment if m[0] > s], default=len(sent))
                under = [lb for lb, cs, _ in P if s < cs < last and lb.split(":")[0].split(" ")[0] == sig]
                one = len(under) == len(rest) and len({who[lb] for lb, _, _ in rest}) == 1 and all(cs < other for _, cs, _ in rest)
                y = re.match(r" \(([^()]*)\)", aft); tail = aft[y.end():] if y else aft
                laux = re.search(r"\b[Ll]aŭ $", before) and not re.match(r",? (?:kaj )?\*", tail)
                v = re.match(rf" {ADV}(\w+[iaou]s)\b", tail)
                subj = v and not OWN_ACT.match(v[1]) and not re.search(r"(?:\b(?:de|en|el|al|pri|ol|per|por|ĉe|kun|je|sur|laŭ)|\*,?(?: kaj)?) $", before)
                f, sure, _ = who[rest[0][0]]
                if one and (laux or subj):
                    if sure: q, t = s, f"{f} en "
                    elif y: q, t = e0 + y.end() - 1, f", verŝajne {f}"
                    else: q, t = e0, f" (verŝajne {f})"
                    edits[a + i + q] = t
                    for lb, _, _ in rest: note("in the sentence", lb, sent, sent[:q] + t + sent[q:])
                else:
                    for lb, cs, e in rest:
                        f, sure, _ = who[lb]; t = f" ({'' if sure else 'verŝajne '}de {f})"
                        edits[a + i + e] = t; note("beside the place", lb, sent, sent[:e] + t + sent[e:])
    for q in sorted(edits, reverse=True): text = text[:q] + edits[q] + text[q:]
    done = {r[2] for r in log if r[1] != "the journal is not the speaker there"}       # cited again where the journal is not the speaker
    log = [r for r in log if r[1] != "the journal is not the speaker there" or r[2] not in done]
    seen = {r[2] for r in log}
    seen_keys = {key[lb] for lb in seen}          # two facts on one line have two labels, and the text cites the one it needs
    for lb in who:
        if key[lb] not in seen_keys: note("HAND: the place is not cited in the text", lb, "")
    return path, text, log, len(edits)


def main():
    av = sys.argv[1:]
    pos = [x for i, x in enumerate(av) if not x.startswith("--") and (i == 0 or av[i - 1] not in ("--people", "--jobs"))]
    if len(pos) != 1: sys.exit(__doc__)
    tag = pos[0]; auth, clash = authors()
    T = [r for p in newest("TARGETS-*.tsv") for r in rd(p)]; journals = {r["journal"] for r in T}
    by = collections.defaultdict(dict)
    for r in T: by[r["person"]][(r["item"], r["pdf"], r["line"])] = r["journal"]
    count = collections.defaultdict(collections.Counter)
    for r in T: count[r["siglum"]][r["journal"]] += 1
    by_siglum = {s: c.most_common(1)[0][0] for s, c in count.items()}
    people = av[av.index("--people") + 1].split(",") if "--people" in av else sorted(by)
    if clash: print(f"{len(clash)} places with two answers in the tables, the later taken: {clash[:3]}")
    logs, n = [], 0
    for new, old in TARGETS_OF.items():
        if old in by: by[new] = by.pop(old); by[old] = {}          # Jonko: in the runs on everyone too, by the siglum
    if "--people" not in av: people = sorted(by)
    have = [st for st in people if os.path.exists(os.path.join(S, st, f"S4-LABELLED-{tag}.md"))]
    for st in sorted(set(people) - set(have)): print("no labelled biography:", st)
    jobs = int(av[av.index("--jobs") + 1]) if "--jobs" in av else max(1, (os.cpu_count() or 2) // 2)          # half the cores
    # the pages whose lines have moved since the tables were made: there a number alone names nobody
    VO.set_moved(f for st in have for _, f in fact_lines(os.path.join(S, st), tag))
    with multiprocessing.get_context("fork").Pool(min(jobs, len(have) or 1)) as pool:
        done = pool.starmap(person, [(st, tag, auth, by[st], journals, by_siglum) for st in have], chunksize=1)
    for path, text, log, k in done:          # written only when every person has been read without a fault
        logs += log; n += k
        if "--write" in av and k:
            with open(path, "w", encoding="utf-8") as fh: fh.write(text)
    print(f"{len(people)} people, {len(logs)} places, {n} changes{'' if '--write' in av else ' (DRY: nothing written)'}")
    for k, c in collections.Counter(r[1] for r in logs).most_common(): print(f"  {c:6} {k}")
    if "--show" in av:
        last = None
        for r in logs:
            if (r[5], r[6]) == last: continue
            last = (r[5], r[6]); print(f"\n{r[1]} | {r[2]} | {r[3]} ({r[4]})\n   {re.sub(r'</?sub>', '', r[6] or r[5])[:380]}")
    if "--people" not in av:          # a run on a few people never overwrites the list of all
        head = "person\twhat\tlabel\tauthor\tcertain_or_likely\tsentence\tafter\n"
        for name, sel in ((f"IN-SENTENCES-{tag}.tsv", logs), (f"IN-SENTENCES-HAND-{tag}.tsv", [r for r in logs if r[1].startswith("HAND")])):
            with open(os.path.join(A, name), "w", encoding="utf-8") as fh: fh.write(head + "".join("\t".join(r) + "\n" for r in sel))
        print(f"written: smelt/authors/IN-SENTENCES-{tag}.tsv and IN-SENTENCES-HAND-{tag}.tsv")


if __name__ == "__main__": main()
