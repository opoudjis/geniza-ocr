#!/usr/bin/env python3
"""The names-register proposals of a smelt tag, drawn out of smelt/FAULTS-TAG.md into one review document for the
editor's signature (S5 step 5's input; Ezri, 2026-11-13; the editor).

    smelt-register-proposals.py TAG [--write]

Reads smelt/FAULTS-TAG.md (tools/smelt-faults.py: the S3 readers' and S4 writers' notes, each with its id) and
profiles/NAMES-REGISTER.tsv. A proposal is a note of the writers' shape «**X; Y** → MAIN: kind (L…)» (or «X» = MAIN),
each of the bundles «Proponoj por la registro: - … - …» split into its parts (id.1, id.2 …), or a note that names the
register («registr») with a proposal in it («propono»); a note that names the register with no proposal is listed last,
for Ezri's triage, not the editor's ruling. Each proposal is sorted:

    A  name forms (spelling, OCR, transcription, misprint, short form, name forms) onto a main form, no doubt marked:
       signed as one block, the editor naming any he refuses;
    B  identities (same body, same person, a pseudonym, a later name) or a form with a doubt marked («?», «◊?»,
       «proposed», «ĉu»): one by one;
    C  keep apart (two people or bodies of one name): one by one;
    D  the register named, no proposal: Ezri's.

Each variant is looked up in the register (its «name», «same_as» and «main_form», whole and before « (»): one already
there is marked, and a proposal whose variants are all there is listed under «already in the register», not to sign.

With --write: smelt/REGISTER-PROPOSALS-TAG.md (the review document) and .tsv (one row a proposal, a «verdict» column
for the signature; the rows then become «proposed» rows of the register, and tools/register-evidence.py attests them).
Both create-only: the tool refuses if either exists. Without --write, the counts only.

    smelt-register-proposals.py TAG --triage-state "to the register" --suffix r2 [--write]

(2026-11-14; the editor, to the S5 of 2026-11-09s's last piles.) Only the notes whose row in
smelt/FAULTS-TRIAGE-TAG.tsv has a state beginning with the text given: the 153 «register-missed» of 2026-11-09s, which
the first list left out because their writers put a colon where the classifier wanted an arrow («**X; Y**: nomformoj de
MAIN …»), or a variant list longer than it allowed. For these a looser reading: the bold forms, then «→», «=» or «:»,
the main form the first name in capitals after it (else none), and a note matching nothing goes to D, never dropped.
Files: smelt/REGISTER-PROPOSALS-TAG-SUFFIX.md and .tsv, create-only.

    smelt-register-proposals.py TAG --plus-triage "to the register" [--label …] [--write]

(2026-12-17, Ezri, S5 of round 3's batches 1 and 2.) One complete list: every note the arrow-shaped reading takes, and
each note routed «to the register» in FAULTS-TRIAGE that it misses or sends to D, read the looser way. The first list
of b2 had taken 59 of the 73 notes routed there (a bold «**Propono**:» or italic forms, «*Gustave Busutil* → …», read
as no proposal); the --suffix pass alone would list the arrow-shaped ones twice.

    smelt-register-proposals.py TAG --label b3 [--triage-state … --suffix …] [--write]

(2026-11-17 22:3x.) A later batch under a closed tag: reads smelt/FAULTS-TAG-LABEL.md and FAULTS-TRIAGE-TAG-LABEL.tsv
(tools/smelt-faults.py --stems … --label …), writes REGISTER-PROPOSALS-TAG-LABEL[-SUFFIX].md and .tsv.
"""
import csv, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "published", "heterophony-resources", "geniza")

ARROW = re.compile(r"(?:\*\*|«)\s*([^*»]{1,160}?)\s*(?:\*\*|»)\s*(\([^)]{0,120}\)\s*)?(?:→|=)\s*(.*)$")
FORM_KIND = re.compile(r"(?i)spelling|OCR|transcription|transskrib|literum|misprint|mispres|preserar|short (?:form|title)|"
                       r"mallong|name forms?|nomform|key form|fact key|formoj de la nomo|skribmaniero|title forms?|"
                       r"titolformo|other language|alia lingvo|translation|traduk")
IDENT_KIND = re.compile(r"(?i)same (?:body|person|office|play|work|text)|sama (?:korpo|persono|teatraĵo|verko|teksto|organizo|klubo)|"
                        r"pseŭdonim|pseudonym|kaŝnom|alinom|renamed|earlier name|later name|other name|posta nomo|"
                        r"nomŝanĝ|unu (?:teksto|korpo|periodaĵo|persono)|edzin|fraŭlin")
APART = re.compile(r"(?i)keep apart|apartig|alia persono|du personoj|malsamaj personoj|ne la sama|ne estas la sama")
DOUBT = re.compile(r"\(\?\)|◊\?|(?i:\bĉu\b|\beble\b|verŝajne|\?\s*»|\?\s*$)")


def split_main(rest):
    """The main form (its own brackets kept: «SFPE (SPPE)») and the kind after its colon."""
    depth, i = 0, 0
    for i, ch in enumerate(rest):
        if ch in "([": depth += 1
        elif ch in ")]": depth -= 1
        elif depth == 0 and ch in ":;": break
    else: i = len(rest)
    main = re.sub(r"\s*[\[(]L\d[^\])]*[\])]\s*$", "", rest[:i]).strip(" *.,")
    kind = re.split(r"[(\[;.]", rest[i + 1:])[0].strip(" «»:,") if i < len(rest) else ""
    # (the kind after a comma, no colon: «→ **BOURLET**, rolo, proposed»; «→ BARTHEL, proposed (◊?)»)
    mc = re.search(r",\s*«?(?=(?:spelling|OCR|transcription|short|other|alia|rolo|proposed|proponita|same|sama|"
                   r"mispres|misprint|name form|nomform|literum)\b)", main) if not kind else None
    if mc: main, kind = main[:mc.start()].strip(" *"), re.split(r"[(\[;.]", main[mc.end():])[0].strip(" «»,")
    return main, kind


def norm(s):
    s = unicodedata.normalize("NFC", s).casefold()
    return re.sub(r"[\s.,'’\-–«»\"*_]+", "", s)


def register_forms():
    p = os.path.join(GEN, "profiles", "NAMES-REGISTER.tsv")
    forms = set()
    with open(p, encoding="utf-8") as f:
        for r in csv.reader(f, delimiter="\t"):
            if len(r) < 3 or r[0].startswith("#") or r[0] == "name": continue
            for v in r[:3]:
                for x in re.split(r"\s*;\s*", v):
                    if x: forms.add(norm(x)); forms.add(norm(x.split(" (")[0]))
    forms.discard("")
    return forms


def faults(tag):
    p = os.path.join(GEN, "smelt", f"FAULTS-{tag}.md")
    words, cur = {}, None
    for l in open(p, encoding="utf-8"):
        m = re.match(r"^### (\S+)", l)
        if m: cur = m.group(1); continue
        if cur and cur not in words and "The reader's words" in l:
            m = re.match(r".*?\(([^)]*RETURN[^)]*)\):\s*(.*)$", l.strip())
            words[cur] = (m.group(1), m.group(2)) if m else ("", l.strip())
    return words


def parts(fid, w):
    """A note split into its proposals: a bundle «Proponoj por la registro: - … - …» into its parts, else whole."""
    m = re.search(r"(?i)proponoj por la registro\**\s*(?:\([^)]{0,60}\)\s*)?:\**\s*(.*)$", w)
    if m:
        bits = [b.strip(" ;") for b in re.split(r"(?:^|\s)-\s+(?=«|\*\*|[A-ZÀ-ÝĈĜĤĴŜŬ])", m.group(1)) if b.strip(" ;")]
        if len(bits) > 1: return [(f"{fid}.{i}", b) for i, b in enumerate(bits, 1)]
    # SEVERAL PAIRS IN ONE NOTE (2026-12-08, the smelt runbook's batch 7 (f), build debt m22): «**Allendi** (L2136) → ALLENDE;
    # **Braise** (L2232) → BLAISE» had been read as one proposal, its first variant paired with its last main form («Allendi →
    # BLAISE»): a note with more than one arrow is split before each bold form that has an arrow of its own after it
    if w.count("→") > 1:
        bits = [b.strip(" ;,") for b in re.split(r"[;,]\s*(?=\*\*[^*]+\*\*[^→]*→)", w) if b.strip(" ;,")]
        if len(bits) > 1 and all("→" in b for b in bits): return [(f"{fid}.{i}", b) for i, b in enumerate(bits, 1)]
    return [(fid, w)]


# a proposal with no bold: «Rondeto de Montreal (*L'Espérantiste*, 1901) → the club …, «same body (?)» (L45)»
PLAIN = re.compile(r"([^→]{3,400}?)\s*()→\s*(.*)$")
LOOSE = re.compile(r"\*\*\s*([^*]{1,700}?)\s*\*\*\s*(\([^)]{0,160}\)\s*)?(?:→|=|:)\s*(.*)$")
CAPS = re.compile(r"\b([A-ZÀ-ÝĈĜĤĴŜŬŠŽČŘ][A-ZÀ-ÝĈĜĤĴŜŬŠŽČŘ'’\-]{2,}(?:\s+(?:DE|LA|VON|VAN|[A-ZÀ-ÝĈĜĤĴŜŬŠŽČŘ][A-ZÀ-ÝĈĜĤĴŜŬŠŽČŘ'’\-]+))*"
                  r"(?:\s+\([^)]{1,40}\))?)")


def classify_loose(text, forms):
    """The «register-missed» notes (2026-11-14): bold forms, then «→», «=» or «:»; else D with the words."""
    m = ARROW.match(text.strip()) or LOOSE.search(text.strip()) or PLAIN.match(text.strip())
    if not m or re.match(r"\s*L\d", m.group(1)):     # a bold list of line numbers is no variant list
        return dict(cls="D", variants="", main="", kind="", lines=", ".join(re.findall(r"\bL\d+(?:[–-]L?\d+)?", text)), known="")
    vs = [v.strip() for v in re.split(r"\s*;\s*", m.group(1)) if v.strip()]
    rest = (m.group(2) or "") + " " + m.group(3)
    if "→" in m.group(3):     # «**X**: spelling → MAIN (L46)»: the kind before the arrow, the main form after it
        k0, after = m.group(3).split("→", 1)
        main, kind = split_main(after.strip()); kind = kind or k0.strip(" :,«»")
    elif "→" in text or re.search(r"\*\*\s*(?:\([^)]*\)\s*)?=", text):
        main, kind = split_main(m.group(3))
    else:
        cm = CAPS.search(m.group(3)); main = cm.group(1) if cm else ""
        kind = m.group(3)
    main = re.sub(r"\s*\(L\d[^)]*\)\s*\.?$", "", main).strip(" *.,")
    bolds = [b for b in re.findall(r"\*\*\s*«?([^*]+?)»?\s*\*\*", text.split("→")[0]) if not re.match(r"L\d", b)]
    if len(bolds) > 1 and "→" in text: vs = [x.strip() for b in bolds for x in b.split(";") if x.strip()]
    lines = ", ".join(re.findall(r"\bL\d+(?:[–-]L?\d+)?", text))
    known = [v for v in vs if norm(v) in forms or norm(v.split(" (")[0]) in forms]
    if APART.search(rest): cls = "C"
    elif IDENT_KIND.search(rest) or DOUBT.search(rest) or not FORM_KIND.search(rest) or not main: cls = "B"
    else: cls = "A"
    if vs and len(known) == len(vs) and cls in "AB": cls = "K"
    return dict(cls=cls, variants="; ".join(vs), main=unmark(main), kind=kind[:80], lines=lines, known="; ".join(known))


def unmark(s):
    """the writers' markup out of a form (batch 7 (f): «Tra Mez-Afriko* (Lemaire, 1906)», an italic's closing star kept)"""
    return re.sub(r"\s{2,}", " ", re.sub(r"(?<!\w)_|_(?!\w)|\*+", "", s or "")).strip()


def classify(text, forms):
    m = ARROW.match(text.strip())
    if not m:
        if re.search(r"(?i)registr", text):
            return dict(cls="B" if re.search(r"(?i)propon", text) else "D", variants="", main="", kind="", lines="",
                        known="")
        return None
    vs = [v.strip() for v in re.split(r"\s*;\s*", m.group(1)) if v.strip()]
    main, kind = split_main(m.group(3))
    rest = (m.group(2) or "") + " " + m.group(3)
    lines = ", ".join(re.findall(r"\bL\d+(?:[–-]L?\d+)?", text))
    known = [v for v in vs if norm(v) in forms or norm(v.split(" (")[0]) in forms]
    if APART.search(rest): cls = "C"
    elif IDENT_KIND.search(rest) or DOUBT.search(rest) or not FORM_KIND.search(rest): cls = "B"
    else: cls = "A"
    if vs and len(known) == len(vs) and cls in "AB": cls = "K"
    return dict(cls=cls, variants="; ".join(vs), main=unmark(main), kind=kind[:80], lines=lines, known="; ".join(known))


TITLES = {"A": "A. Name forms onto a main form, no doubt marked: one signature for the block",
          "B": "B. Identities, and forms with a doubt marked: Ezri's first, by the Enciklopedio or Wikipedia (the smelt "
               "runbook, S5); what neither settles comes to the editor one by one",
          "C": "C. Keep apart: one by one",
          "K": "Already in the register (every variant there): nothing to sign",
          "D": "D. The register named, no proposal: Ezri's triage, not the editor's"}


def main():
    opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv and sys.argv.index(k) + 1 < len(sys.argv) else None
    state, suffix, label, plus_state = opt("--triage-state"), opt("--suffix"), opt("--label"), opt("--plus-triage")
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and sys.argv[i - 1] not in ("--triage-state", "--suffix", "--label", "--plus-triage")]
    if len(a) != 1 or (state is None) != (suffix is None): sys.exit(__doc__)
    tag, write = a[0], "--write" in sys.argv
    ft = f"{tag}-{label}" if label else tag   # a later batch under a closed tag (smelt-faults.py --stems … --label …)
    keep = None
    if state is not None:
        keep = {r[0] for r in csv.reader(open(os.path.join(GEN, "smelt", f"FAULTS-TRIAGE-{ft}.tsv"), encoding="utf-8"), delimiter="\t")
                if len(r) == 6 and r[5].startswith(state)}
    plus = None
    if plus_state is not None:   # one complete list (2026-12-17): the arrow-shaped notes, and the triaged ones read loosely
        plus = {r[0] for r in csv.reader(open(os.path.join(GEN, "smelt", f"FAULTS-TRIAGE-{ft}.tsv"), encoding="utf-8"), delimiter="\t")
                if len(r) == 6 and r[5].startswith(plus_state)}
    forms, rows = register_forms(), []
    for fid, (ret, w) in faults(ft).items():
        if keep is not None and fid not in keep: continue
        for pid, t in parts(fid, w):
            c = classify_loose(t, forms) if keep is not None else classify(t, forms)
            if plus is not None and fid in plus and (c is None or c["cls"] == "D"):
                c = classify_loose(t, forms)
            if c: rows.append(dict(id=pid, person=fid.rsplit("-", 1)[0], ret=ret, words=t, **c))
    if keep is not None or plus is not None:
        missing = (keep if keep is not None else plus) - {r["id"].split(".")[0] for r in rows}
        if missing: print(f"{len(missing)} selected notes without words in FAULTS-{ft}.md:", ", ".join(sorted(missing)))
    tag_out = f"{ft}-{suffix}" if suffix else ft
    n = {k: sum(r["cls"] == k for r in rows) for k in TITLES}
    print(f"{len(rows)} proposals and mentions:", ", ".join(f"{k} {v}" for k, v in n.items()))
    if not write: return
    md = os.path.join(GEN, "smelt", f"REGISTER-PROPOSALS-{tag_out}.md"); tsv = md[:-3] + ".tsv"
    for p in (md, tsv):
        if os.path.exists(p): sys.exit(f"refused: {os.path.relpath(p, ROOT)} exists (create-only)")
    with open(tsv, "x", encoding="utf-8", newline="") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow(["no", "id", "person", "class", "variants", "main_form", "kind", "lines", "in_register", "words",
                     "verdict", "note"])
        k = 0
        for c in "ABCKD":
            for r in (r for r in rows if r["cls"] == c):
                k += 1; r["no"] = f"{c}{k}"
                wr.writerow([r["no"], r["id"], r["person"], c, r["variants"], r["main"], r["kind"], r["lines"],
                             r["known"], r["words"], "", ""])
    out = [f"# The names-register proposals of smelt {tag}" + (f", batch {label}" if label else "") + (f", the notes the first list left out ({suffix})" if suffix else "") + ", for the editor's signature",
           "",
           f"`[tools/smelt-register-proposals.py {tag}" + (f" --label {label}" if label else "") + (f" --triage-state «{state}» --suffix {suffix}" if suffix else "") + f", from smelt/FAULTS-{ft}.md (the biography readers' and writers' "
           "notes) against profiles/NAMES-REGISTER.tsv. Each proposal keeps its note's id (person-F for a reader's, "
           "person-B for a writer's; .1, .2 for the parts of a bundle) and its words as written.]`",
           "",
           f"**{len(rows)} items:** " + "; ".join(f"{TITLES[k].split(':')[0]} {n[k]}" for k in "ABCKD") + ".",
           "",
           "**How to sign.** Block A is signed whole: name any number you refuse. In C, name the numbers you accept, "
           "refuse or query; silence on C signs nothing. Block B is mine first: the Enciklopedio or a Wikipedia entry "
           "settles an identity, the entry cited in the row, and only what neither settles comes to you, in one later "
           "list. Block K is already in the register, and D is mine. What you sign becomes «proposed» rows of the "
           "register, which `register-evidence.py` then attests against the corpus.",
           ""]
    for c in "ABCKD":
        rs = [r for r in rows if r["cls"] == c]
        if not rs: continue
        out += [f"## {TITLES[c]} ({len(rs)})", ""]
        last = None
        for r in rs:
            if r["person"] != last:
                if last is not None: out.append("")
                out += [f"### {r['person']}", ""]; last = r["person"]
            if c in "AK" and r["variants"] and not suffix:   # the looser reading (--suffix) shows the words too
                kn = f" (in the register: {r['known']})" if r["known"] and c != "K" else ""
                out.append(f"- **{r['no']}** · {r['variants'].replace('*', '')} → **{r['main'].replace('*', '')}** · "
                           f"{r['kind'].replace('*', '').replace('«', '').replace('»', '')}"
                           f"{' · ' + r['lines'] if r['lines'] else ''}{kn} · `{r['id']}`")
            else:
                kn = f" (in the register: {r['known']})" if r["known"] else ""
                parsed = f" ⟦read as: {r['variants'].replace('*', '')} → {r['main'].replace('*', '')}⟧" if c in "AK" and r["variants"] else ""
                out.append(f"- **{r['no']}** · `{r['id']}`{kn}: {r['words']}{parsed}")
        out.append("")
    with open(md, "x", encoding="utf-8") as f: f.write("\n".join(out))
    print("wrote", os.path.relpath(md, ROOT), "and", os.path.relpath(tsv, ROOT))


if __name__ == "__main__":
    main()
