#!/usr/bin/env python3
"""THE LINKS OF A BIOGRAPHY'S REFERENCES (2026-12-17 22:5x; the editor, of Evstifejev's «AntaŭEsp … ÖNB / ANNO (titolkodo e7a)»
with its issues «– 1904#51 …» bare: asked why there was no address on ANNO, wanted this repaired, and asked for
general checks of the biographies to prevent missing links of this kind; the editor was surprised at how many links were missing).

The cause then: tools/fact-labels.py asked sigla.online for a key qualified by its PDF page («…-1904-anno-0051@pdf:10»), which
no register holds, so every item of a work placed by PDF range went unlinked (mended in sigla.online). What is left unlinked
has no online location recorded at all (La Revuo's issues, «per-issue URLs» in the item table but none given; the born-digital
Wikipedia pages without a source address; the blogs).

missing(text): the place lines («  - **1904#51**») under a work in «## Referencoj» that carry no <http…> link, as
(siglum, place). As a script: SMELT_TAG [STEM ...]: the count by bio and by siglum, and the lines into
smelt/LINKS-MISSING-<tag>.tsv. The release (prosopography-pdf.py bio) refuses a bio with any, unless --links-deferred."""
import collections, glob, os, re, sys

G = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "published", "heterophony-resources", "geniza")


def references(t):
    i = t.find("\n## Referencoj")
    if i < 0: return ""
    j = t.find("\n## ", i + 5)
    return t[i:j if j > 0 else len(t)]


def linked(l):
    """a place line with its link: an autolink, or (2026-12-21, the Wikipedia variants) a markdown link to the web"""
    return "<http" in l or "](http" in l


def group_line(ls, i):
    """a nested line with deeper lines under it (2026-12-21: the Wikipedia entry's «~» and each person, their variants under
    them): a heading of its children, linked through them"""
    ind = len(ls[i]) - len(ls[i].lstrip())
    return i + 1 < len(ls) and re.match(r"\s+- ", ls[i + 1]) and len(ls[i + 1]) - len(ls[i + 1].lstrip()) > ind


def missing(t):
    out, cur = [], None
    ls = references(t).split("\n")
    for i, l in enumerate(ls):
        m = re.match(r"- \*\*([^*]+)\*\*", l)
        if m: cur = m.group(1); continue
        m = re.match(r"\s+- \*\*([^*]+)\*\*", l)
        if m and cur and not linked(l) and not group_line(ls, i): out.append((cur, m.group(1)))
    return out


DEFERRED = "[ligilo provizota]"   # the editor's words, 2026-12-17 22:5x, for a link still to be given


def mark_deferred(t):
    """Every place line of «## Referencoj» without a link given «[ligilo provizota]» where its link goes (the bio's markdown,
    whose references are headed «# Referencoj» once prosopography-pdf.py has lowered the headings: both forms read)."""
    out, inref, cur = [], False, None
    ls = t.split("\n")
    for i, l in enumerate(ls):
        if re.match(r"#{1,2} Referencoj\s*$", l): inref = True
        elif re.match(r"#{1,2} ", l): inref = False
        if inref and re.match(r"- \*\*", l): cur = l
        if inref and cur and re.match(r"\s+- \*\*[^*]+\*\*", l) and not linked(l) and not group_line(ls, i) and DEFERRED not in l:
            l = l.rstrip() + " " + DEFERRED
        out.append(l)
    return "\n".join(out)


# ENGLISH METALANGUAGE IN THE BIBLIOGRAPHY (2026-12-17 23:0x; the editor, of Gustafsson's and Holub's
# «… retejo (Wayback copy 2015)»: objected that the describer’s own words in the reference were in English, pointed out a further case of a describer’s English wording left in the biography; the smelt runbook's ruling «An untitled work's
# title is a bracketed description in Esperanto»): the words of a describer, not of a title, outside «…» and outside *…*
EN_META = re.compile(r"\b(website|web ?site|webpage|homepage|copy|archived|catalogue|catalog|slides|obituary|notice|book|article|"
                     r"edition|edited|translated|translation|reprint(?:ed)?|accessed|retrieved|issue|volume|pages?|untitled|"
                     r"caricature|portrait|photo(?:graph)?|letter|manuscript|unpublished|undated|"
                     r"January|February|March|April|May|June|July|August|September|October|November|December)\b")


def english_left(t):
    """The lines of «Literaturo pri …» with English metalanguage outside quotations and italics, as (line, words)."""
    out, inlit = [], False
    for l in t.split("\n"):
        h = re.match(r"#+ (.*)", l)
        if h: inlit = h.group(1).startswith("Literaturo pri"); continue
        if not inlit or not l.strip(): continue
        bare = re.sub(r"«[^»]*»|\*[^*]+\*|<[^>]+>|\[[^\]]*\]", " ", l)
        w = EN_META.findall(bare)
        if w: out.append((l.strip(), sorted(set(w))))
    return out


# ENGLISH IN A PICTURE'S CAPTION (the editor, 2026-12-24, of Lorenz): the captions came
# from the card's table of working notes («young; the editor's link»; the ÖNB's own «um 1905»).
# One word of CAP_SURE, or two of CAP_MAYBE, outside quotations, italics, brackets and addresses, refuses the caption. Used by
# smelt-portraits.py heading(), before a caption reaches a text, and by prosopography-pdf.py, before a text reaches a PDF
CAP_SURE = re.compile(r"\b(?:editors?|photographers?|unknown|younger|young|public domain|shared legend|reproduced|uploaded|cropped|re-cropped|saved by|viewer|um \d{4}|about \d{4}|printed p|by the|as above|not stated|CARICATURE-BIBLE|Source photographs|ankoraŭ neniu)\b", re.I)
CAP_MAYBE = re.compile(r"\b(?:the|and|with|from|was|were|which|that|his|her|there|before|after|page|date|only|not|see|group|photograph)\b", re.I)
CAPTION = re.compile(r"(?m)^(?:\d+\. )?\*(?:\d+\. )?(?:foto|karikaturo): .*$")


def english_caption(c):
    """the English words (or our working notes) in one caption and credit, [] if none"""
    bare = c
    for _ in range(3): bare = re.sub(r"«[^«»]*»|“[^“”]*”|\[[^\[\]]*\]", " ", bare)
    bare = re.sub(r"https?://\S+|(?:File|Dosiero):\S+(?: [^;,)]*\.(?:jpe?g|png|tif)\b)?|(?<=: )\*[^*\n]+\*|(?<=[\s(;,])[*_][^*_\n]+[*_]", " ", bare)
    sure = CAP_SURE.findall(bare); maybe = CAP_MAYBE.findall(bare)
    return sorted(set(sure)) if sure else sorted(set(w.lower() for w in maybe)) if len(set(w.lower() for w in maybe)) >= 2 else []


def english_captions(t):
    """[(caption, words)] of a biography or gist"""
    return [(m, w) for m in CAPTION.findall(t) for w in [english_caption(m)] if w]


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    tag, stems = sys.argv[1], sys.argv[2:]
    files = ([os.path.join(G, "smelt", s, f"S4-LABELLED-{tag}.md") for s in stems] if stems
             else sorted(glob.glob(os.path.join(G, "smelt", "*", f"S4-LABELLED-{tag}.md"))))
    by_sig, by_bio, rows = collections.Counter(), collections.Counter(), []
    for f in files:
        if not os.path.exists(f): continue
        s = f.split(os.sep)[-2]
        for sig, place in missing(open(f, encoding="utf-8").read()):
            by_sig[sig] += 1; by_bio[s] += 1; rows.append((s, sig, place))
    out = os.path.join(G, "smelt", f"LINKS-MISSING-{tag}.tsv")
    if not stems:
        with open(out, "w", encoding="utf-8") as w:
            w.write(f"# The place lines of the biographies' references without a link (tools/smelt_links_check.py {tag})\n")
            w.write("stem\tsiglum\tplace\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in rows))
    print(f"{len(rows)} place lines without a link in {len(by_bio)} of {len(files)} biographies" + ("" if stems else f"; {os.path.relpath(out, G)}"))
    print("by siglum: " + ", ".join(f"{k} {v}" for k, v in by_sig.most_common(30)))
    print("by bio: " + ", ".join(f"{k} {v}" for k, v in by_bio.most_common(15)))


if __name__ == "__main__":
    main()
