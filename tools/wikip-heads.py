#!/usr/bin/env python3
r"""wikip-heads.py — the Wikipedia references of a release's biographies written headword first, the person's own article «~».

    python3 tools/wikip-heads.py TAG [--people a,b] [--write --backup ARCHIVE]   the S4-LABELLED files rewritten (dry without --write)
    python3 tools/wikip-heads.py TAG --check                                     list every distorted headword still printed (exit 1)

WHY. The editor, 2026-12-21 10:3x, of Thorsteinsson's «[Wikip en orsteinn-orsteinsson:¶8c, eo orsteinn-orsteinsson:¶3c, eo
Þorsteinn_Þorsteinsson:l.13a, ha orsteinn-orsteinsson:¶16c]»
; to Ezri's: the editor thought the proposal risky and suggested a tilde as a substitute; the editor ruled that article titles must never be printed in a distorted form; of the ¶ text and the l. wikitext of one fetch: the editor chose to
keep the text with numbered paragraphs. The smelt runbook, «The Wikipedia references, headword first».

WHAT, in a citation run's Wikip part (each «LANG KEY:PLACE», a bare place continuing the one before):
  - KEY becomes the article's true title (profiles/WIKIP-TITLES.tsv, tools/wikip-titles.py), its spaces as hyphens;
  - the person's own article is «~» (its title one of the person's names: the register's forms of the profile, the ruled title,
    the gist's; or the fetch made for this card, «(the card's STEM)»);
  - where the ¶ text and the l. wikitext of the same article and language are both cited, the l. places are dropped;
  - grouped: «Wikip ~ en:¶8c, ¶8d, eo:¶3c, ha:¶16c, Kazimierz-Bein eo:¶2a» (heads in order of first citation, then languages);
  - a Wikip part with any key not in the table is left exactly as it stands (and --check lists it).
And the references' «Wikip» entry: its nested places replaced by the heads still cited, «~» with each language's title.
A released biography changes by graft, never by a rebuild (the smelt runbook): only the S4-LABELLED file, and only these places.
Ezri, 2026-12-21."""
import csv, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
TITLES = os.path.join(G, "profiles", "WIKIP-TITLES.tsv")
LANG = r"[a-z]{2,3}(?:-[a-z]+)?"
BRACKET = re.compile(r"\[((?:[^\[\]\n]|\[[^\[\]\n]*\])+)\]")
SUB = re.compile(r"<sub>[^<]*</sub>")


def load_titles():
    out = {}
    with open(TITLES, encoding="utf-8") as fh:
        for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"):
            if r["title"]: out[(r["lang"], r["key"])] = r["title"]; INFO[(r["lang"], r["key"])] = (r.get("qid") or "", r.get("head") or "")
    return out


INFO = {}   # (lang, key) -> (Wikidata item, the headword's title by the hierarchy: eo first, then en, fr, de …)


def url(lang, title):
    import urllib.parse
    return f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe="(),'!*:-._~")


T = None


def titles():
    global T
    if T is None: T = load_titles()
    return T


def norm(s):
    return re.sub(r"\s+", " ", s.replace("_", " ")).strip().lower()


def own_names(stem, tag):
    """the person's names, normalised: the register's forms of the profile, the ruled title, the gist's title"""
    d = os.path.join(G, "smelt", stem)
    names, label = set(), None
    pf = os.path.join(d, f"PROFILE-FROZEN-{tag}.md")
    if os.path.exists(pf):
        m = re.match(r"# (.+?) — ", open(pf, encoding="utf-8").readline())
        if m: label = m.group(1).strip()
    if label:
        with open(os.path.join(G, "profiles", "NAMES-REGISTER.tsv"), encoding="utf-8") as fh:
            for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"):
                if r.get("main_form") == label and r.get("relation") in ("name form", "same person", "main form", "pseudonym"):
                    names.add(norm(r["name"]))
                    if r.get("same_as"): names.add(norm(r["same_as"]))
    tp = os.path.join(G, "smelt", "TITOLOJ.tsv")
    for l in open(tp, encoding="utf-8").read().split("\n")[1:]:
        f = l.split("\t")
        if len(f) > 1 and f[0] == stem: names.add(norm(f[1]))
    gv = os.path.join(d, f"S4-GIST-VIEW-{tag}.md")
    if os.path.exists(gv):
        m = re.search(r"(?m)^# La skiza biografio de (.+)$", open(gv, encoding="utf-8").read())
        if m: names.add(norm(m.group(1)))
    # the articles fetched for this person (sources/wikipedia-eo-io/_INDEX.md, whose roster key is the profile's label:
    # ALLUM «J. Allum», BEAUCHEMIN «Pierre Beauchemin»)
    ip = os.path.join(G, "sources", "wikipedia-eo-io", "_INDEX.md")
    if label and os.path.exists(ip):
        for l in open(ip, encoding="utf-8"):
            m = re.match(r"\| *([^|]+?) *\| *[a-z]{2,3} *\| *«([^»]+)»", l)
            if m and m.group(1) == label.split(" (")[0]: names.add(norm(m.group(2)))
    names |= {norm(t) for t in OWN.get(stem, [])}
    return names, label


# the person's own articles that neither the register nor the fetches name, read by Ezri 2026-12-21 (each the article about the
# biography's own person, not a namesake or a relative: Tsune Gauntlett and Antonina Borovko-Ĉajkovskaja are left out)
OWN = {"charles-lemaire": ["Charles Lemaire"],   # 2026-12-23: the gist names him Charles François Alexandre
       "charles-lambert": ["Charles Lambert"], "codorniu": ["Ricardo Codorniu"], "georgo-davidov": ["Georgo K. Davidov"],
    "mann": ["William W. Mann"], "marignoni": ["Daniele Marignoni"], "meazzini": ["Meazzini"], "meray": ["Charles Méray"],
    "motteau": ["Achille Motteau"], "o-connor": ["J. C. O'Connor"], "thisell": ["Hilda Thisell"],
    "uitterdijk": ["Dreves Uitterdijk"], "wallon": ["Karp Wallon"], "beauchemin": ["Pierre Beauchemin"], "allum": ["J. Allum"],
    "aleksandr-a-postnikov": ["Aleksandr Postnikov"], "fjodor-a-postnikov": ["Fjodor Postnikov"],
}   # (Dragoumis's biography is Emmanuel's; «Στέφανος Δραγούμης» stays a headword)


OWNQ = set()   # (per biography) the Wikidata items of the person's own articles, set by rewrite()


def card_items(stem):
    """(lang, key) of the born-digital texts fetched for this card («(the card's STEM)» in the item table)"""
    out = set()
    p = os.path.join(G, "OCR-ITEM-TABLE.tsv")
    with open(p, encoding="utf-8") as fh:
        for l in fh:
            if l.startswith("wikipedia-") and f"(the card's {stem})" in l:
                item = l.split("\t", 1)[0]
                m = re.match(r"wikipedia-([a-z]{2,3})-(.+)$", item)
                if m: out.add((m.group(1), re.sub(r"-20\d\d-\d\d$", "", m.group(2))))
    return out


def items_of(seg):
    """[(lang, key, place)] of a Wikip part; a bare place continues the item before it; (None, None, piece) if unparsed"""
    out, cur = [], None
    for piece in re.split(r", (?=(?:" + LANG + r" [^,:]+:)|[¶l{\[≈\dIVXivx])", seg):
        m = re.match(r"(" + LANG + r") (.+?):(.*)$", piece)
        n = re.match(r"(" + LANG + r") ([^:]+)$", piece)   # a prose locator with no place («eo Aleksandr Postnikov»)
        if m: cur = (m.group(1), m.group(2)); out.append((cur[0], cur[1], m.group(3)))
        elif n and (n.group(1), n.group(2)) in titles(): cur = (n.group(1), n.group(2)); out.append((cur[0], cur[1], ""))
        elif cur: out.append((cur[0], cur[1], piece))
        else: out.append((None, None, piece))
    return out


def head_of(title, own):
    return "~" if norm(title) in own else title.replace(" ", "-")


def rewrite_part(seg, own, ownkeys, used):
    """a run's Wikip part (without «Wikip ») -> the new part, or None to leave it as it stands"""
    its = items_of(seg)
    tt = titles()
    if not its or any(lang is None or (lang, SUB.sub("", key)) not in tt for lang, key, _ in its): return None
    rows, ownq = [], set()
    for lang, key, place in its:   # the person's own articles first, and their Wikidata items
        k = SUB.sub("", key)
        if (lang, k) in ownkeys or norm(tt[(lang, k)]) in own:
            q = INFO.get((lang, k), ("", ""))[0]
            if q: ownq.add(q)
    for lang, key, place in its:
        k = SUB.sub("", key)
        title = tt[(lang, k)]
        q, hd = INFO.get((lang, k), ("", ""))
        if (lang, k) in ownkeys or norm(title) in own or (q and q in ownq) or (q and q in OWNQ): h = "~"
        else: h = (hd or title).replace(" ", "-")   # ONE PERSON, ONE HEADWORD: the item's eo title if any, else by the hierarchy
        rows.append((h, lang, title, place))
    # the ¶ text over the l. wikitext of the same article and language
    para = {(h, lang) for h, lang, _t, p in rows if p and not p.startswith("l.")}
    placed = {(h, lang) for h, lang, _t, p in rows if p}
    # the ¶ text over the l. wikitext; and a place-less mention dropped where the same article and language has a place
    rows = [r for r in rows if not (r[3].startswith("l.") and (r[0], r[1]) in para) and not (not r[3] and (r[0], r[1]) in placed)]
    heads, out = [], []
    for h, lang, title, place in rows:
        if h not in heads: heads.append(h)
    for h in heads:
        langs = []
        for _h, lang, _t, _p in rows:
            if _h == h and lang not in langs: langs.append(lang)
        bits = []
        for lang in langs:
            places = []
            for _h, _l, _t, p in rows:
                if _h == h and _l == lang and p and p not in places: places.append(p)
            bits.append(f"{lang}:" + ", ".join(places) if places else lang)   # an article cited without a place: its language alone
            used.setdefault(h, {}).setdefault(lang, set()).add(next(t for _h, _l, t, _p in rows if _h == h and _l == lang))
        out.append(f"{h} " + ", ".join(bits))
    return ", ".join(out)


def rewrite(text, own, ownkeys):
    """-> (new text, parts rewritten, parts left)"""
    used, n, left = {}, [0], []
    # the Wikidata items of the person's own articles, from the whole biography, so that a run citing only another language's
    # article on him still finds it his («~»)
    OWNQ.clear()
    tt = titles()
    for m in BRACKET.finditer(text):
        for s_ in m.group(1).split("; "):
            if re.match(r"Wikip " + LANG + r" ", s_):
                for lang, key, _p in items_of(s_[6:]):
                    k = SUB.sub("", key or "")
                    if lang and (lang, k) in tt and ((lang, k) in ownkeys or norm(tt[(lang, k)]) in own):
                        q = INFO.get((lang, k), ("", ""))[0]
                        if q: OWNQ.add(q)
    def br(m):
        inner = m.group(1)
        segs = re.split(r"(; )", inner)
        for i in range(0, len(segs), 2):
            s = segs[i]
            if s.startswith("Wikip ") and re.match(r"Wikip " + LANG + r" ", s):
                new = rewrite_part(s[6:], own, ownkeys, used)
                if new is None: left.append(s[:80]); continue
                if new != s[6:]: segs[i] = "Wikip " + new; n[0] += 1
        return "[" + "".join(segs) + "]"
    new = BRACKET.sub(br, text)
    # the references' entry: «- **Wikip**: …» and its nested «  - **LANG KEY**» places, made the heads still cited
    def ref(m):
        head, nested = m.group(1), m.group(2)
        keep = [l for l in nested.split("\n") if l and not re.match(r"  - \*\*" + LANG + r" [^*]+\*\*", l)]
        tt = titles()
        unknown = [l for l in nested.split("\n") if (mm := re.match(r"  - \*\*(" + LANG + r") ([^*]+)\*\*", l)) and (mm.group(1), mm.group(2)) not in tt]
        if unknown: return m.group(0)   # a place not in the table: the entry as it stands
        lines = []
        # THE LAYOUT (the editor, 2026-12-21 12:4x): under the
        # siglum, «~» and each other person by the headword; under each, every title cited (the local variant), its languages
        # each linked to the article (12:3x, of «[ligilo provizota]» there: the editor asked for the link to be placed directly in that bibliography entry)
        def variants(h):
            by = {}
            for lang in used[h]:
                for t in used[h][lang]: by.setdefault(t, []).append(lang)
            return [f"    - **{t.replace(' ', '-')}**: " + ", ".join(f"[{lang}]({url(lang, t)})" for lang in langs)
                    for t, langs in sorted(by.items(), key=lambda x: (x[0].replace(" ", "-") != h, x[0].lower()))]
        for h in sorted(used, key=lambda x: (x != "~", x.lower())):
            lines.append("  - **~** (la artikolo pri la persono mem)" if h == "~" else f"  - **{h}**")
            lines.extend(variants(h))
        return ("- **Wikip**: Vikipedio, ĉiu lingvo (la artikolo, poste la lingvo kaj la loko: «Wikip Louis-Couturat fr:¶3a»; "
                "«~» la artikolo pri la persono mem)\n" + "\n".join(lines + keep) + ("\n" if nested.endswith("\n") else ""))
    if used:
        new = re.sub(r"(?m)^(- \*\*Wikip\*\*:[^\n]*)\n((?:  - [^\n]*\n?)*)", ref, new, count=1)
    return new, n[0], left


def check(text):
    """the distorted headwords a text still prints: every «Wikip LANG KEY:» form whose key the title table knows"""
    tt, bad = titles(), []
    for m in BRACKET.finditer(text):
        for s in m.group(1).split("; "):
            if re.match(r"Wikip " + LANG + r" ", s):
                for lang, key, _ in items_of(s[6:]):
                    if lang and (lang, SUB.sub("", key)) in tt: bad.append(f"{lang} {SUB.sub('', key)}")
    return bad


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    tag = a[0]
    only = set(a[a.index("--people") + 1].split(",")) if "--people" in a else None
    write = "--write" in a
    if write and "--backup" not in a: sys.exit("refusing: --write needs --backup ARCHIVE (an archive of the files, made first)")
    if write and not os.path.exists(a[a.index("--backup") + 1]): sys.exit("refusing: no backup at " + a[a.index("--backup") + 1])
    stems = sorted(p.split("/")[-2] for p in glob.glob(os.path.join(G, "smelt", "*", f"S4-LABELLED-{tag}.md")))
    tot, files, bad_all = 0, 0, 0
    for st in stems:
        if only and st not in only: continue
        p = os.path.join(G, "smelt", st, f"S4-LABELLED-{tag}.md")
        t = open(p, encoding="utf-8").read()
        if "--check" in a:
            b = check(t)
            if b: bad_all += len(b); print(f"{st}: {len(b)} distorted, e.g. {sorted(set(b))[:3]}")
            continue
        own, _label = own_names(st, tag)
        new, n, left = rewrite(t, own, card_items(st))
        if new == t and not left: continue
        tilde = new.count("Wikip ~ ") + new.count(", ~ ")
        print(f"{st}: {n} Wikip parts rewritten, {tilde} «~»" + (f"; {len(left)} left as they stand: {left[:2]}" if left else ""))
        if new != t:
            files += 1; tot += n
            if write: open(p, "w", encoding="utf-8").write(new)
    if "--check" in a:
        print(f"{bad_all} distorted headwords still printed")
        sys.exit(1 if bad_all else 0)
    print(f"{files} files, {tot} parts {'written' if write else 'would change'}")


if __name__ == "__main__":
    main()
