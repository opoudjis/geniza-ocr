#!/usr/bin/env python3
"""The *Tutmonda Adresaro de katolikaj esperantistoj* (Annuarium universale catholicis esperantistis), «Jaroj 1914-1915»,
Internacia Katolika Unuiĝo Esperantista (item 13162CBF_iiif, ÖNB) read by tool (runbook D4c; the editor 2026-11-18 22:0x). Its list runs by country and town: a town heading, then one entry a line,
«S.ro Pastorelli, 3 r. de l'Isle», «Rev. Abato Giaume, Vikario ĉe la katedralo», «D.ro Aleksandro Dombrowski - konf.»;
the surname first or last; «Hoteloj» sections of recommended hotels between. The OCR often read the titles' column apart
from the names' (PDF 59: the «S.ro» and «F.ino» in a run, the names after), so a title is taken where it stands and a
line of titles alone is passed over. The key (PDF 25, «Mallongigoj»): konf. = konfesanto (esperante), d. i. = donas
informojn, gv. = gvidisto, h. = helpas, Ep. = parolas Esperanton; each a line of its own: {ofico: konfesanto en
Esperanto, ‹town›}, {ofico: gvidisto, ‹town›}, {propagando: donas informojn, ‹town›}, {propagando: helpas, ‹town›}.
Every joined entry: {aperoj: Tutmonda Adresaro de katolikaj esperantistoj 1914-1915}, ĉe ‹town›; {loĝado} with an
address; {profesio} for an Esperanto occupation. The join is tools/oficiala-jarlibro-extract.py's (every word of the
name tried as the surname, an exact strong hit borne out by the profile; else held). Dated 1914 (⟦la jaroj de la
adresaro, 1914-1915⟧).

    tools/katolika-adresaro-extract.py --hits HITS.tsv --tag TAG [--show PDF] [--write]

Writes, with --write, refusing to overwrite: dowse/nuva-adresaro-dokumentizita-1906-1914/facts-return-TAG-katolikaj.md,
katolikaj-TAG.tsv, KATOLIKAJ-REVIEW-TAG.md. Ezri, 2026-11-18."""
import argparse, collections, csv, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
def load(n, f):
    s = importlib.util.spec_from_file_location(n, os.path.join(ROOT, "tools", f)); m = importlib.util.module_from_spec(s)
    sv = sys.argv; sys.argv = ["x"]
    try: s.loader.exec_module(m)
    finally: sys.argv = sv
    return m
OJ = load("oj", "oficiala-jarlibro-extract.py"); JM = load("jm", "jarlibro-members.py")
# THE SURNAME FIRST OR LAST (the accuracy check of 2026-12-08da, 88% right; the editor, through Miles 20:04): the join tried
# every word as the surname, and a forename with a profile of its own won, «Givenchy Robert» → ROBERT, «Verax Charles» →
# CHARLES, «Le Brigot Louis» → LOUIS, «Kühnel: Franz» → FRANZ. A word of congress-1905-extract.py's FORENAMES, where another
# word of the name is none, goes to the join as its initial («Givenchy R.»), which the join reads as the forename's
_c5 = importlib.util.spec_from_file_location("c5", os.path.join(ROOT, "tools", "congress-1905-extract.py"))
_src = open(os.path.join(ROOT, "tools", "congress-1905-extract.py"), encoding="utf-8").read()
FORENAMES = set(re.search(r'FORENAMES = set\("""(.*?)"""\.split\(\)\)', _src, re.S).group(1).split())
def for_join(name):
    ws = re.findall(r"[^\W\d_][\w'’-]*\.?", TITLE.sub("", name))
    fn = [w for w in ws if w.lower().strip(".:") in FORENAMES]
    if not fn or len(fn) == len(ws): return name
    out = name
    for w in fn: out = re.sub(rf"(?<![\w]){re.escape(w)}(?![\w])", w[0] + ".", out, count=1)
    return out
DX = OJ.DX
ITEM, PA, PB = "13162CBF_iiif", 27, 142
DATE, PROOF, BOOK = "1914", "Tutmonda Adresaro de katolikaj esperantistoj, Jaroj 1914-1915", "Tutmonda Adresaro de katolikaj esperantistoj"
D = os.path.join(G, "dowse", "nuva-adresaro-dokumentizita-1906-1914")
TITLE = re.compile(r"^(?:(?:Rev|S\.?\s?ro|S\.?\s?ino|S\.?d?no|F\.?\s?ino|Fino|Ges\.?\s?r|Gesro|D\.?\s?ro|Dr|Prof\.?\s?ino|Prof|P\.?\s?ro|Pastro|Abato|Patro|Frato|Fratino|Ksendzo|Mgr|Monsinjoro|M-rs|Mrs|Miss|Mr)\b\.?\s*)+")
TITLEONLY = re.compile(r"^(?:(?:Rev|S\.?\s?ro|S\.?\s?ino|S\.?d?no|F\.?\s?ino|Fino|Ges\.?\s?r|Gesro|D\.?\s?ro|Prof\.?\s?ino|Prof|P\.?\s?ro|Abato)\b\.?\s*)+$")
# («Prof.ino», a woman professor: «Prof.» alone left «ino Poreschi Perticone Teresa»; round 3, 2026-11-19)
HOTELS = re.compile(r"^(?:Hoteloj|Hotelo|Hotel[s]?|Fotelo\w*)\W*$")
ROLESX = [("konf", re.compile(r"\bkonf\b\.?"), "ofico", "konfesanto en Esperanto"), ("gv", re.compile(r"\bgv\b\.?"), "ofico", "gvidisto"),
          ("di", re.compile(r"\bd\s?\.\s?(?:[i71l]\b|£)\.?"), "propagando", "donas informojn"), ("h", re.compile(r"(?<![\wÀ-ž])h\.(?=\s|,|$)"), "propagando", "helpas")]
CAPS = re.compile(r"^[A-ZĈĜĤĴŜŬÀ-Ž][A-ZĈĜĤĴŜŬÀ-Ž .()'’-]{3,40}$")

def strip_margin(s):
    s = re.sub(r"\s+", " ", s.replace("ı", "i")).strip()
    s = re.sub(r"^(?:[\W\d_]{1,3}\s+|[a-zà-ž]{1,2}\s+(?=[A-ZÀ-Ž])|[a-zà-ž]{1,2}\s+(?=[\W\d_]{1,3}\s+[A-ZÀ-Ž])|[\W_]{1,2}[a-zà-ž]{1,2}\s+(?=[A-ZÀ-Ž])|[A-Z]\s+(?=(?:Rev|S\.|F\.|D\.|P\.|Abato|Pastro)))+", "", s)
    # (a short lowercase token before a margin figure and a capital, «lu 2 Amsterdam 1»: the repair round 2, 2026-11-19)
    # (a token of three characters at most before a title, «A S5.ro Pierre Janssen», «NN Rev. Jose Cervantes», «Kie S.ro
    # Prinzen», «a. Rev. D.ro Titus Brandsma»: the margin's junk; the repair round 3, 2026-11-19, the sample r4k)
    s = re.sub(r"^(?:\S{1,3}\s+)+(?=(?:Rev|S\S{0,2}\.\s?ro|S\.?\s?ino|F\.?\s?ino|D\.?\s?ro|P\.?\s?ro|Abato|Pastro|Prof)\b)", "", s)
    s = re.sub(r"(?:\s+[\W_]{1,3}|\s+[A-Za-z]{1,2}\W?)+$", "", s)
    return s.strip(" =|~„“\"")

def entries():
    """[{pdf, line, town, country, raw}] and the headings read."""
    pages = DX.page_lines(ITEM)
    out, heads, country, town, inhotel, doubt = [], [], "", "", False, False
    for p in range(PA, PB + 1):
        for n, l in pages.get(p, []):
            s = strip_margin(l)
            if not s or len(re.sub(r"[^A-Za-zÀ-ž]", "", s)) < 3: continue
            if TITLEONLY.match(s): continue
            if HOTELS.match(s): inhotel = True; continue
            if CAPS.match(s) and not re.search(r"\d", s):
                country, town, inhotel, doubt = s.title(), "", False, False; heads.append((p, n, "country", s)); continue
            has_entry_mark = "," in s or re.search(r"\s[-–]\s|\bkonf\b|\bd\s?\.\s?i\b", s)
            # (a town, its bracket, a dash and a second bracket is a heading, «Oss (N. Br.) - (S. Hertogenbosch)»: round 2)
            if re.fullmatch(r"[A-ZÀ-Ž][\wÀ-ž'’.-]+(?: [\wÀ-ž'’.-]+)?\s*\([^()]{1,30}\)\s*[-–]\s*\([^()]{1,40}\)\.?", s): has_entry_mark = False
            bare = TITLE.sub("", s).strip()
            bare = re.sub(r"(\))\s*\S{1,4}$", r"\1", bare)   # the junk after a bracket's close («(Skotlando) l'i»)
            # (a wrapped address that opens on its house number, «55, Paris», «17 Cours d'Orleans»: the margin strip takes the
            # figure, and the rest passed for a heading; 2026-11-19, the sample 2026-11-19ak)
            if re.match(r"^\s*\d{1,4}\s*(?:,\s|\s(?:Cours|cours|rue|r\.|av\.?|avenue|pl\.?|place|str|via|Road|boulevard|bd|quai|chemin)\b)", l): has_entry_mark = True
            if not has_entry_mark and not TITLE.match(s):
                # a heading: a town (the gazetteer knows it, or its first word), else a name printed alone («Nikifor Zenin»)
                tw = re.sub(r"\s*\([^()]*\)\s*$", "", bare).strip(" .")
                if not tw.split(): continue
                # a heading begins with a capital, and a group's or an office's line is none («Nicea Esperanta Katolika
                # Grupo», «Sekretario», «e la psurmi»: Nice's page, PDF 57)
                # (the book prints its town headings with no full stop: «Paule.» is a street's end, St. Francois de Paule)
                if re.search(r"\.\s*$", bare) and "(" not in bare: continue
                if not tw[:1].isupper() or re.search(r"(?i)\b(?:grupo|societo|klubo|unuiĝo|sekretari|(?:vic)?prezidant|kasist|estraro|sperant|katolik|c[h]?[ae]?tholiq|chatoliq|catolic|cattolic|academia|organo|komitato|patrono|fondinto|anoj|sidejo|redaktor|administr|katedral|dentoj|place|[fh]?h[oô]tel)", tw): continue
                # a town and its region in brackets, well formed («Hampon (Wick Middlesex)», «Monthewell (Skotlando)»): a town
                # even where the gazetteer lacks the village
                if re.fullmatch(r"[A-ZÀ-Ž][a-zà-ž'’.-]{3,}(?:[ -][A-ZÀ-Ža-zà-ž'’.-]+){0,3}\s*\([A-ZÀ-Ža-zà-ž'’ .,-]{3,40}\)", bare):
                    town, inhotel, doubt = tw, False, False; heads.append((p, n, "town", s)); continue
                if (JM.town_anywhere(tw) and len(re.sub(r"[^A-Za-zÀ-ž]", "", tw)) >= 3) or (len(tw.split()[0]) >= 4 and JM.town_anywhere(tw.split()[0])):
                    town, inhotel, doubt = tw, False, False; heads.append((p, n, "town", s)); continue
                if len(bare.split()) in (2, 3) and all(w[:1].isupper() for w in bare.split()) and not inhotel:
                    out.append({"pdf": p, "line": n, "town": town, "country": country, "raw": bare, "doubt": doubt, "title": (TITLE.match(s).group(0).strip() if TITLE.match(s) else "")}); continue
                # A HEADING THE GAZETTEER DOES NOT KNOW (a village, or the margin's junk: «Inf», «Seminarisa»): its entries are
                # joined without the town, and their lines name no town; four letters at least and no figure, else passed over
                if len(re.sub(r"[^A-Za-zÀ-ž]", "", tw)) >= 4 and not re.search(r"\d", tw) and len(tw.split()) <= 4:
                    town, inhotel, doubt = tw, False, True; heads.append((p, n, "town?", s))
                continue
            if inhotel or re.match(r"^(?:H[oô]tel|Pension|Gasthof|Krankenhaus)\b", bare, re.I): continue
            out.append({"pdf": p, "line": n, "town": town, "country": country, "raw": bare, "doubt": doubt, "title": (TITLE.match(s).group(0).strip() if TITLE.match(s) else "")})
    return out, heads

def split_entry(raw):
    """(name, roles, chunks): the name before the first comma or « - »; the key's roles; the other chunks."""
    roles = [r for r in ROLESX if r[1].search(raw)]
    t = raw
    for r in roles: t = r[1].sub("", t)
    t = re.sub(r"\s[-–]\s*(?=,|$)|\s[-–]\s", ", ", t)
    parts = [c.strip(" .;:-–") for c in t.split(",")]
    parts = [c for c in parts if c]
    # THE NAME ENDS BEFORE AN ADDRESS (the repair of 2026-11-19, the sample 2026-11-19ak: «Rebreget Eug. 30 av. de Paris»
    # joined to PARIS, «Michl Eduard, Höfrat Ungarg.»): at its first figure or street word, the rest a chunk of its own
    if parts:
        m = re.search(r"\s(?=\d|(?:av|rue|str|ul|pl|via|Road|Rd|St)\b\.?\s)", parts[0])
        if m and m.start() > 2: parts[0:1] = [parts[0][:m.start()].strip(" .;:"), parts[0][m.start():].strip()]
    return (parts[0] if parts else ""), roles, parts[1:]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true"); ap.add_argument("--show", type=int)
    a = ap.parse_args()
    es, heads = entries()
    if a.show:
        for h in heads:
            if h[0] == a.show: print(f"PDF {h[0]} l. {h[1]} · HEAD {h[2]}: {h[3]}")
        for e in es:
            if e["pdf"] == a.show:
                name, roles, rest = split_entry(e["raw"])
                print(f"PDF {e['pdf']} l. {e['line']} · {e['town'] or '?'} ({e['country']}) · «{name}» · {[r[0] for r in roles]} · {rest}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed")
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-katolikaj.md"), ("tsv", f"katolikaj-{a.tag}.tsv"), ("rev", f"KATOLIKAJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [ITEM])
    key = OJ.KEYS[ITEM]; DX.SELF_KEY = key
    rows, lines, cnt = [], [], collections.Counter()
    # A WIFE'S ENTRY (the repair of 2026-11-19: «S.ino Edwin Milsom» beside Edwin Milsom's own): an «S.ino» entry under a name
    # that another entry of the book carries without that title is the wife's, held, as the Dresden list's «sinjorino»
    WIFE = re.compile(r"^S\.?\s?-?ino\b")
    plain = {DX.norm(split_entry(e["raw"])[0]) for e in es if not WIFE.match(e.get("title", ""))}
    for e in es:
        name, roles, rest = split_entry(e["raw"])
        cnt["entries"] += 1
        if WIFE.match(e.get("title", "")) and DX.norm(name) in plain:
            cnt["held: sinjorino (edzino)"] += 1; rows.append([e["pdf"], e["line"], e["town"], name, e["raw"], "", "held: sinjorino (edzino)"]); continue
        # (junk after the town's name, «Cortemaggiore 1;»: struck)
        e["town"] = re.sub(r"\s+\S{1,2}[;:,.]?$", "", e["town"] or "").strip(" ;:,.")
        # (a wrapped address line read as an entry, «Road -;Streatham Hill, S. M. London.»: no name, 2026-11-19)
        if re.match(r"(?i)(?:road|rd|rue|av|str|via|pl|street|cours|quai|boulevard)\b", name) or re.search(r"(?i)sperant|katolik", name): name = ""
        if not name or len(re.sub(r"[^A-Za-zÀ-ž]", "", name)) < 3: cnt["held: la nomo ne legebla"] += 1; rows.append([e["pdf"], e["line"], e["town"], name, e["raw"], "", "held: la nomo ne legebla"]); continue
        if not e["town"]: cnt["held: sen urbo"] += 1; rows.append([e["pdf"], e["line"], "", name, e["raw"], "", "held: sen urbo"]); continue
        town_j = "" if e["doubt"] else e["town"]
        label, verdict, how, cands = OJ.join(hits, ITEM, e["pdf"], name, town_j)
        # (2026-12-08da) a join on a forename where the name holds a surname too: joined again with the forename as its
        # initial, to choose the surname; kept only if the full name as printed bears the new label out
        if label and DX.norm(label).replace("-", " ").split()[0] in FORENAMES and for_join(name) != name:
            l2, v2, h2, c2 = OJ.join(hits, ITEM, e["pdf"], for_join(name), town_j)
            sw = next((w for w in re.findall(r"[^\W\d_][\w'’-]+", TITLE.sub("", name)) if w.lower() not in FORENAMES and DX.norm(w) in DX.norm(l2 or "")), "")
            if l2 and sw and DX.borne_out(l2, name, sw, town_j): label, verdict, how, cands = l2, v2, DX.borne_out(l2, name, sw, town_j), c2
            else: label, verdict, how, cands = "", "held: la antaŭnomo, ne la familia nomo", "", c2
        cnt[verdict] += 1
        rows.append([e["pdf"], e["line"], e["town"], name, e["raw"], cands, verdict])
        if not label: continue
        head, _t, hp = DX.profile(label)
        loc = f"{key}, PDF {e['pdf']}, l. {e['line']}"
        ws = e["raw"].split(); anc = " ".join(ws[:12]) + " ⟨fino⟩" * max(0, 6 - len(ws))
        thin = how.startswith("la inicialoj") and len(how.split()) == 3
        conf = f"📣{' ❓' if thin else ''} (sen fontindiko; ⟦la jaroj de la adresaro, 1914-1915⟧; ⟦identigo: {head}, laŭ {how} en la profilo⟧)"
        shown = DX.clean_name(TITLE.sub("", name)) or name
        tw = "" if e["doubt"] else e["town"]
        at = f", ĉe {tw}" if tw else ""; en = f" en {tw}" if tw else ""
        lines.append(f"- $$$ {hp} **{DATE}** · {{aperoj: {BOOK} 1914-1915}} · {shown} aperas en la *{BOOK}* de 1914-1915{at}. · {anc} · {loc} · [G] · {conf}")
        for _k, _rx, kind, what in roles:
            kk = f"{what}, {tw}" if tw else what
            # THE TOPIC AS PRINTED (the repair round 3, 2026-11-19, the sample r4k: «pri Esperanto» was added to every «d. i.»,
            # where the key's «donas informojn» names none and Kozma's entry prints «pri ĉiuj [katolikaj aferoj]»): the words
            # after the mark from «pri» to the chunk's end, else no topic
            tm = re.match(r"\s*[-–]?\s*(pri\s+[^,;]+)", e["raw"][_rx.search(e["raw"]).end():])
            topic = (" " + tm.group(1).strip(" .;:-–")) if tm and kind == "propagando" else ""
            lines.append(f"- $$$ {hp} **{DATE}** · {{{kind}: {kk}}} · {shown} estas {what}{en}, laŭ la *{BOOK}*. · {anc} · {loc} · [G] · {conf}" if kind == "ofico"
                         else f"- $$$ {hp} **{DATE}** · {{{kind}: {kk}}} · {shown} {what}{topic}{en}, laŭ la *{BOOK}*. · {anc} · {loc} · [G] · {conf}")
        occ = [r for r in rest if OJ.occupation(r)]
        # (an address has a figure, or a street word in more than one word: «instr.» is the occupation, «str» inside it, 2026-11-19)
        # («1d. 1d.», the OCR of «id. id.», the address before it: no address of its own; round 2)
        addr = [r for r in rest if not OJ.occupation(r) and not re.fullmatch(r"(?i)[1il]d\.?\s*[1il]d\.?", r) and (re.search(r"\d", r) or (DX.ADDR.search(r) and len(r.split()) > 1))]
        if addr and tw: lines.append(f"- $$$ {hp} **{DATE}** · {{loĝado: {tw}}} · {shown} loĝas ĉe {', '.join(addr)} ({tw}). · {anc} · {loc} · [?] · {conf}")
        for o in occ: lines.append(f"- $$$ {hp} **{DATE}** · {{profesio: {o}}} · {shown} estas {o}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["pdf", "line", "town", "name", "entry as printed", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-katolikaj.md\n\n`[Written by tools/katolika-adresaro-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: the {BOOK} 1914-1915, roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[6].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# The {BOOK}, read by tool ({a.tag})\n\n`[GENERATED by tools/katolika-adresaro-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + "\n\n## Headings read\n\n")
        for h in heads: fh.write(f"- PDF {h[0]}, l. {h[1]} · {h[2]}: «{h[3][:80]}»\n")
        fh.write(f"\n## Held: {len(held)}\n\n")
        for r in held: fh.write(f"- PDF {r[0]}, l. {r[1]} · {r[2] or '?'}: «{r[4][:100]}» · {r[5]} · {r[6]}\n")
    for p in outs.values(): print("wrote", os.path.relpath(p, ROOT))

if __name__ == "__main__":
    main()
