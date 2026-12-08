#!/usr/bin/env python3
"""The *Ĉenero Esperantista*, 1-a serio (under E. Radvan-Ripinski, D. P. Wejsbrut's press, St Petersburg 1906; item
100468F5_iiif, ÖNB, key cenero-esperantista-1906-onb-100468f5), the Russian Esperantists by town, read by tool (runbook
D4c, the directory survey's family 1, the numbered address book town first; the editor 2026-11-18 22:5x).

    tools/cenero-1906-extract.py --hits HITS.tsv --tag TAG [--show PDF] [--write]

The text runs on: «Aleksandrovsk, Primorskoj obl. — 1. Kohanov S. P., Dekastri, poĉt. telegr. ĉinovnik. Ardatov,
Simbirskoj gub. - 2. Sahiarov A. A., podatnoj inspektor.», a town, its province, then the numbered entries (the surname,
the initials, the address and occupation in transliterated Russian), several to a line and across lines. So a page is
read as one stream: cut at each town («Town, province. —» before a number) and at each number before a surname. Lines,
for a roster person borne out by the profile (tools/oficiala-jarlibro-extract.py's join; else held): {aperoj: Ĉenero
Esperantista 1906}, ĉe ‹town›; {loĝado: ‹town›} with the address as printed. The occupations are Russian, not
Esperanto: no {profesio} line (runbook D4c: an occupation in Esperanto). Dated 1906 (⟦la jaro de la listo⟧). Writes,
with --write, refusing to overwrite: dowse/nuva-adresaro-dokumentizita-1906-1914/facts-return-TAG-cenero-1906.md,
cenero-1906-TAG.tsv, CENERO-1906-REVIEW-TAG.md. Ezri, 2026-11-18. NOT YET RUN: the first run and its accuracy sample."""
import argparse, collections, csv, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
s_ = importlib.util.spec_from_file_location("oj", os.path.join(ROOT, "tools", "oficiala-jarlibro-extract.py"))
OJ = importlib.util.module_from_spec(s_); s_.loader.exec_module(OJ)
DX = OJ.DX
ITEM, DATE, BOOK = "100468F5_iiif", "1906", "Ĉenero Esperantista"
D = os.path.join(G, "dowse", "nuva-adresaro-dokumentizita-1906-1914")
# a town before its first number: «Arensburg, Liflandskoj gub.—3.», «Cita.—45.», «Saumur (Maine et Loire). —531.», «Lebjajja st.
# Sibirskoj jel. dorogi. — 142.» (THE REPAIR OF 2026-11-19, the accuracy sample 2026-11-19ac: 7 of 40 wrong, 19 partly):
# a heading ends in a dash before its number, or opens a block after a blank line («Hörde, bei Dormund, Vestfalen. 551.»);
# an address's end before a number has neither («d. Iznoskova. 110.», «E. 1. Berman. 277.», «rue St. / Louis en L’Ile. 512.»),
# and none follows «d.», «ul.», «kv.», «rue» (a house, a street)
NEXTNO = r"(?=\d{1,4}\s?[.:]\s?[-–]?\s?[’'\"“”„]?\s?[A-ZÀ-Ž])"   # (a stop or a colon after the number: «452. Kuhnl, I—1719, Lazarska» is no heading)
TOWND = re.compile(r"(?:(?<=[.;])[ \n]+|(?<=\n)|^)(?P<head>[A-ZÀ-Ž][^—–\d\n]{1,80}?)\s*(?:[—–]|--?)\s*" + NEXTNO)
# (a heading closed by its bracket with no stop, «Komärom (Polgäri Iskola) 572. Muller»: round 3, 2026-11-19, the sample r4c)
TOWNB = re.compile(r"(?:(?<=\n\n)|^)(?P<head>[A-ZÀ-Ž][^—–\d\n]{1,80}?)(?:\.\s*|(?<=\))\s+)" + NEXTNO)
# (a heading of one to three capitalised words opening a line after a line closed by a full stop, «…Mary-street.\nDover.
# 438. Sellens»: round 3, 2026-11-19; Sellens fell under Bridgvater; the line before must not end on «d.», «ul.» …)
TOWNL = re.compile(r"(?<=\.\n)(?P<head>[A-ZÀ-Ž][\wÀ-ž'’-]+(?:[ -][A-ZÀ-Ža-zà-ž][\wÀ-ž'’-]+){0,2})\.\s*" + NEXTNO)
NOTOWN = re.compile(r"\b(?:d|ul|pr|per|kv|str|rue|av|pl|sloboda)\.?\s*$")   # (lowercase only: «Leontjev D.» is an initial)
INDEX = re.compile(r"Alfabeta ordo de nomoj")
class _M:
    """A heading found: its start, and the town (the part before a comma or a bracket, its stop struck)."""
    def __init__(self, m): self.s = m.start("head"); h = m.group("head"); self.t = re.split(r",|\s\(", h)[0].strip(" .")
    def start(self, _=None): return self.s
    def group(self, _): return self.t
# (an office's, a shop's or a street's word opens no heading: «Kontora Gubkina i Kuznecova. 189.», the address of 188 run
# over the page break after a blank line; round 3, 2026-11-19, the count against the committed tool: 11 entries under it)
NOHEAD = re.compile(r"^(?:Kontora|Kancel\w*|Redak\w*|Magazin|Sklad|Mebl|Kv|Ulica|Pereulok|Bulvar|Dom|Rue|Avenue|Place|Gimnaz\w*|U[cč]ili\w*)\b", re.I)
_js = importlib.util.spec_from_file_location("jm", os.path.join(ROOT, "tools", "jarlibro-members.py"))
JM = importlib.util.module_from_spec(_js); _sv = sys.argv; sys.argv = ["x"]
try: _js.loader.exec_module(JM)
finally: sys.argv = _sv
def towns(text):
    out = {}
    for rx in (TOWND, TOWNB, TOWNL):
        for m in rx.finditer(text):
            # (the house or street abbreviation on the same line only: «… Lazarska ul.» ending a line, «Smichov apud Praha. —453.» opening the next)
            ctx = text[max(0, m.start("head") - 8):m.start("head")]
            if "\n" not in ctx and NOTOWN.search(ctx): continue
            if rx is not TOWND and NOHEAD.match(m.group("head")): continue
            # (the line-start heading only where the gazetteer knows the town: «Dover» yes; «Tverskoj bulvar», «Louis en
            # L’Ile», a street wrapped to the next line, no: 16 entries of the count against the committed tool)
            if rx is TOWNL and (NOTOWN.search(ctx.rstrip("\n")) or not JM.town_anywhere(m.group("head"))): continue
            out.setdefault(m.start("head"), _M(m))
    return list(out.values())
ENTRYM = re.compile(r"(?<![\w.])(?P<no>\d{1,4})\s?[.:]\s?[-–]?\s?[’'\"“”„]?\s?(?=[A-ZÀ-Ž][a-zà-ž])")
# (a quote mark between the number and the name, «Kazan.—107.’Ban…», read past; and A COUNTRY'S HEADING alone on its line,
# «Perujo (Perou).», «Germanujo (Allemagne).», ends the entry before it: the repair round 2, 2026-11-19, the sample r3c)
# (and A CONTINENT'S, in capitals, «AZIO (AZIE).», «EUROPO (EUROPE).»: round 3, the sample r4c, Hodgson's and Mistler's
# entries ran on into them; at a page's end too)
COUNTRYM = re.compile(r"(?<=\n)(?:[A-ZÀ-Ž][a-zà-ž]+(?:ujo|io|lando|ia|o)|[A-ZÀ-Ž]{3,}(?: [A-ZÀ-Ž]{2,})?)\s*\([^()\n]{2,30}\)\.?(?=\s*(?:\n|$))")
# (the accuracy check of 2026-12-08da, 93% right; the editor, through Miles 20:04: ruled by the editor, «Majnov (de)V. V.»,
# «Harwey, Edm. K.» lost the particle, the initials or the forename to the address) a particle after the surname, «de Hujd»,
# «(de)», kept with the name; a forename abbreviated, «Edm.», among the initials where a comma or an initial follows (not
# «Komp. Zinger», «Jog.-Stardij»); a last initial with no stop before a comma
NAME = re.compile(r"^(?P<sur>[A-ZÀ-Ž][a-zà-žA-Z'’-]+(?:\s?-\s?[A-ZÀ-Ž][a-zà-ž]+)?)(?P<part>\s(?:de|von|van|da|di|du)(?:\s[A-ZÀ-Ž][a-zà-ž]+)?(?=\s[A-ZÀ-Ž]\b)|\s?\((?:de|von|van)\))?,?\s*"
                  r"(?P<ini>(?:[A-ZÀ-Ž][a-z]?\s?\.\s?|[A-ZÀ-Ž][a-z]{2,3}\.(?=\s*(?:,|$|[A-ZÀ-Ž][a-z]?\.|[A-ZÀ-Ž]\s*,))\s?){1,3}(?:[A-ZÀ-Ž](?=\s*,))?|(?:[A-ZÀ-Ž][a-z]?\s?\.\s?){0,2}[A-ZÀ-Ž](?=\s*,))?[,.]?\s*(?P<rest>.*)$")

def entries():
    pages = DX.page_lines(ITEM)
    out, town = [], ""
    for p in sorted(pages):
        # (the alphabetical index of names, PDF 20 on: «Alfabeta ordo de nomoj de l serio.», no entries, the reading stops)
        if any(INDEX.search(l) for _n, l in pages[p]): break
        lines = [(n, re.sub(r"\s+", " ", l).strip()) for n, l in pages[p]]
        text, offs, first = "", [], None
        for n, l in lines:
            # (a line break kept as «\n», a blank line as «\n\n», so that a town may open a block; a word broken at its end joined)
            # (a blank line after a line of text makes «\n\n»: until round 3, 2026-11-19, it made a single «\n», the next line
            # adding none, so «Szeged. 573. Baranyai» after a blank line never opened a block; the sample r4c)
            if not l:
                if text and not text.endswith("\n\n"): text += "\n" if text.endswith("\n") else "\n\n"
                continue
            if first is None: first = n
            if text.endswith("-") and l[:1].islower(): text = text[:-1]
            elif text and not text.endswith("\n"): text += "\n"
            offs.append((len(text), n)); text += l
        def line_at(i): return max((n for o, n in offs if o <= i), default=first or 0)
        marks = sorted([(m.start(), "town", m) for m in towns(text)] + [(m.start(), "entry", m) for m in ENTRYM.finditer(text)]
                       + [(m.start(), "country", m) for m in COUNTRYM.finditer(text)], key=lambda x: x[0])
        for i, (pos, kind, m) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
            if kind == "town":
                town = m.group("town").strip(" .,-"); continue
            if kind == "country": continue
            # (the final stop kept for the name, «8. Visockij V.», an initial; struck from the rest after)
            seg = re.sub(r"\s+", " ", text[m.end():end]).strip(" ;—-")
            nm = NAME.match(seg)
            if not nm: continue
            seg = seg.rstrip(" .")
            rest = nm.group("rest").strip(" .,;")
            # a full forename after the surname, before its comma («Comerre Henri, … rue St. Joseph», «Rafael»): in the name
            fn = re.match(r"([A-ZÀ-Ž][a-zà-ž]{2,})\s*,\s*", rest) if not nm.group("ini") else None
            if fn: rest = rest[fn.end():]
            out.append({"pdf": p, "line": line_at(pos), "town": town, "sur": nm.group("sur"), "part": (nm.group("part") or "").strip(),
                        "ini": (fn.group(1) if fn else (nm.group("ini") or "")).strip(), "rest": rest, "raw": seg})
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true"); ap.add_argument("--show", type=int)
    a = ap.parse_args()
    es = entries()
    if a.show:
        for e in es:
            if e["pdf"] == a.show: print(f"PDF {e['pdf']} l. {e['line']} · {e['town']} · {e['sur']} | {e['ini']} | «{e['rest'][:70]}»")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-cenero-1906.md"), ("tsv", f"cenero-1906-{a.tag}.tsv"), ("rev", f"CENERO-1906-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [ITEM])
    key = OJ.KEYS[ITEM]; DX.SELF_KEY = key
    rows, lines, cnt = [], [], collections.Counter()
    for e in es:
        cnt["entries"] += 1
        name = f"{e['ini']} {e['sur']}".strip()
        if not e["town"]: cnt["held: sen urbo"] += 1; rows.append([e["pdf"], e["line"], "", name, e["raw"], "", "held: sen urbo"]); continue
        label, verdict, how, cands = OJ.join(hits, ITEM, e["pdf"], name, e["town"])
        cnt[verdict] += 1
        rows.append([e["pdf"], e["line"], e["town"], name, e["raw"], cands, verdict])
        if not label: continue
        head, _t, hp = DX.profile(label)
        loc = f"{key}, PDF {e['pdf']}, l. {e['line']}"
        ws = f"{e['town']} — {e['raw']}".split(); anc = " ".join(ws[:12]) + " ⟨fino⟩" * max(0, 6 - len(ws))
        thin = how.startswith("la inicialoj") and len(how.split()) == 3
        conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦la jaro de la listo⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
        shown = DX.clean_name(name) or name; tw = e["town"]
        if e.get("part"): shown = f"{shown} {e['part']}"   # (2026-12-08da: «V. A. Vinnicki de Hujd», «V. V. Majnov (de)»)
        lines.append(f"- $$$ {hp} **{DATE}** · {{aperoj: {BOOK} 1906}} · {shown} aperas en la *{BOOK}* (1-a serio, 1906), ĉe {tw}. · {anc} · {loc} · [G] · {conf}")
        # (the entry's rest quoted as printed, not called an address: it holds the occupation, a rank or a title in Russian as
        # often as the street; the sample 2026-11-19ac judged «ĉe «uĉitel»» partly wrong)
        lines.append(f"- $$$ {hp} **{DATE}** · {{loĝado: {tw}}} · {shown} loĝas en {tw}" + (f"; la ero presas: «{e['rest']}»" if e["rest"] else "") + f". · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["pdf", "line", "town", "name", "entry as printed", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-cenero-1906.md\n\n`[Written by tools/cenero-1906-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the {BOOK} 1906, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[6].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The {BOOK} 1906, read by tool ({a.tag})\n\n`[GENERATED by tools/cenero-1906-extract.py. Do not hand-edit — re-run it.]`\n\n**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f"\n\n## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- PDF {r[0]}, l. {r[1]} · {r[2] or '?'}: «{r[4][:100]}» · {r[5]} · {r[6]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
