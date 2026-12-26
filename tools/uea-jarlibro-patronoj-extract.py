#!/usr/bin/env python3
"""UEA's and IEL's patrons and IEL's supporting members in the yearbooks 1936–1946 (cupel 32), read by tool (runbook D4c;
Ezri, 2026-12-16, the last part of the name lists' third kind, the editor 22:4x; it loads the LK tool for
its countries and the join, and the committee tool's titles).

The lists (LISTS, found 2026-12-16 by their headings), one entry a line, «Title Name, Town[, Country].»:

    PATRONARO 1935 (UEA)                        the 1936 book, PDF 23 (the countries in a column apart)
    I.E.L. PATRONARO 1938 / Membro-Subtenantoj  the 1939 book, PDF 18 / 19–20 (the supporters numbered)
    I.E.L. PATRONARO, 1944 / Membro-Subtenantoj the 1945 book, PDF 16 / 17–18
    I.E.L. PATRONARO, 1945 / Membro-Subtenantoj the 1946 book, PDF 18 / 20–21

A patron or supporter is a class of member, paying more than the plain member («Patr. (Patrono) ricevas membrokarton …»,
1945). Lines in the forms the profiles hold: {aliĝo: UEA, patrono}, {aliĝo: IEL, patrono}, {aliĝo: IEL, membro-subtenanto};
{loĝado: ‹town›}. The date is the list's year.

  uea-jarlibro-patronoj-extract.py --show YEAR
  uea-jarlibro-patronoj-extract.py --hits H --tag T [--years …] [--rulings R] [--write] [--dump FILE]
"""
import argparse, collections, csv, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
# THE SET (cupel 33a, step 4; 2026-12-22, Garak; the editor 02:1x): «--set c33a» passes through to the
# committee tool (and so to the LK tool and Ezri's join) and reads UEA's yearbooks 1947–1964, part I (main33 below); without it,
# cupel 32 exactly as before
SET = _argv[_argv.index("--set") + 1] if "--set" in _argv else "c32"
if "--set" in _argv: i_ = _argv.index("--set"); _argv = _argv[:i_] + _argv[i_ + 2:]
sys.argv = [_argv[0]] + (["--set", SET] if SET != "c32" else [])
_spec = importlib.util.spec_from_file_location("km", os.path.join(ROOT, "tools", "uea-jarlibro-komitato-extract.py"))
KM = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(KM)
sys.argv = _argv
assert getattr(KM, "SET", "c32") == SET, f"the {SET} settings did not take"
LK, OJ, GX, DX, D = KM.LK, KM.OJ, KM.GX, KM.DX, KM.D

STEM = "patronoj"
# year of the book: [(kind, org, the list's year, pages)]
LISTS = {1936: [("patrono", "UEA", 1935, [23])],
         1939: [("patrono", "IEL", 1938, [18]), ("membro-subtenanto", "IEL", 1938, [19, 20])],
         1945: [("patrono", "IEL", 1944, [16]), ("membro-subtenanto", "IEL", 1944, [17, 18])],
         1946: [("patrono", "IEL", 1945, [18]), ("membro-subtenanto", "IEL", 1945, [20, 21])]}
HEAD = re.compile(r"(?i)PATRONARO|Membro-Subtenantoj")
# a title as the OCR prints it: «S-ro», «S>-ro», «S-TO», «5-r0», «S5-ro», «S-ıno», «4-ino», «D-rino», «Prof.»
OCR_TITLE = r"(?:[S5][>5]?-?\s?[rR][oO0]|[S5][>5]?-[Tt][oO]|S-roO|[S54]-[iı]no|F-[iı]no|D-r?[iı]no|D-ro|D-r0|Prof\.?|Pastro|Ing\.|Gen\.|Kol\.)"
ENTRY = re.compile(r"^\W{0,3}(?:\d{1,3}\s?\.\s*)?\.?\s*(?:" + OCR_TITLE + r"(?:\s+|(?=[A-Z])))?(?P<nm>[^,]{2,45}?)\s*,\s*(?P<rest>.+)$")


def entries(y):
    """[(kind, org, listyear, name, address, town, pdf, line, raw)] for the book of year y."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); out = []
    for kind, org, ly, pages in LISTS.get(y, []):
        started = False
        for p in pages:
            for n, raw in pl.get(p, []):
                s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")
                if not s: continue
                if HEAD.search(s) and len(s) < 60:
                    if started: break   # the next list's heading
                    if kind == "patrono" and re.search(r"(?i)PATRONARO", s) or kind != "patrono" and re.search(r"(?i)Subtenant", s): started = True
                    continue
                if not started and p == pages[0]: continue
                started = True
                m = ENTRY.match(s)
                if not m: continue
                nm = re.sub(r"^(?:" + KM.TITLES + r"\s+)+", "", m.group("nm")).strip(" .")
                nm = re.sub(r"^\d{1,2}\.\s+", "", nm)   # «S-To 35. P. B. Cocks»: the OCR's «E.» (1946)
                if not re.search(r"[A-ZÀ-Ž][a-zà-žA-ZÀ-Ž'’\-]{2,}", nm) or re.search(r"\d{2}", nm): continue
                rest = re.sub(r"\s*(?:\.\.+|[.,:;]+\s*\d?)\s*$", "", m.group("rest")).strip()
                ch = [c.strip(" .") for c in rest.split(",") if c.strip(" .")]
                tw = [c for c in ch if not (LK.COUNTRY.match(c) or LK.ISCOUNTRY.search(c))]   # the town comes first; «Oxon», «Mich.» after it
                town = tw[0] if tw else ""
                if re.search(r"\d", town) or DX.STREET.search(town) or len(town.split()) > 3: town = ""
                out.append((kind, org, ly, nm, rest, town, p, n, s))
    return out


# ===== CUPEL 33a (UEA 1947–1964, part I; step 4; 2026-12-22, Garak; the editor 02:1x) =====
# UEA's honorary patron, then its Honorary Patrons' Committee, printed beside the board (found 2026-12-22, scratchpad
# c33a/lists33.py, kom33.py): «HONORA PATRONO / Prof, D-ro W, E. Collinson, emerita profesoro de la Universitato de Liverpool, …»
# (1957–1958), «HONORA PATRONA KOMITATO» (1959 on), one member an entry, a title first, the name to the first comma, the
# honours after. Not read: the Zamenhof Year's «Internacia Patrona Komitato» (1959 PDF 10–12: heads of state, ministers and
# writers run on in prose; few roster persons and a high risk of a false join). No town is printed.
HEAD33 = re.compile(r"HONORA\s+PATRON(?:O|A\s+KOMITATO)|Honora\s+Patrona\s+Komitato")
STOP33 = re.compile(r"(?i)ESTRARO|Universala\s+Esperanto|^\W{0,3}Estraro")
MEMBER33 = re.compile(r"^(?:\S{1,6}\s+){0,1}\W{0,3}(?P<t>(?:(?:Pro[ft]|D-?ro|Dr|Sir|Akad)[.,]?\s+)+)(?P<nm>[A-ZÀ-Ž][^,]{2,40}?)\s*,")


def entries33(y):
    """[(kind, org, year, name, honours, town, pdf, line, raw)] for year y."""
    item = OJ.VOLS[y][0]; pl = DX.page_lines(item); out = []
    pages = range(KM.PAGES33[y][0], KM.PAGES33[y][-1] + 2)
    kind, cur = None, None
    for p in pages:
        for n, raw in pl.get(p, []):
            s = re.sub(r"(?:^|\s)[|¦](?=\s|$)", " ", OJ.clean(raw)).strip(" |")
            if not s: continue
            mh = HEAD33.search(s)
            if mh:
                if cur: out.append(cur); cur = None
                kind = "honora patrono" if re.search(r"(?i)PATRONO\b", mh.group(0)) else "membro de la Honora Patrona Komitato"
                continue
            if kind is None: continue
            if STOP33.search(s) and len(s) < 60:
                if cur: out.append(cur); cur = None
                kind = None; continue
            s = re.sub(r"\b([A-ZÀ-Ž]|Pro[ft]|D-?ro),(?=\s)", r"\1.", s)   # «Prof, D-ro W, E. Collinson», «Herbert L, Elvin»: a stop read as a comma
            m = MEMBER33.match(s)
            if m:
                if cur: out.append(cur)
                nm = m.group("nm").strip(" .")
                cur = (kind, "UEA", y, nm, s[m.end():].strip(), "", p, n, s)
            elif cur:
                cur = cur[:4] + (cur[4] + " " + s,) + cur[5:]
    if cur: out.append(cur)
    return out


def main33(a):
    """UEA's honorary patron and Honorary Patrons' Committee in cupel 33a: the join and the lines as the other lists'."""
    if a.rulings: sys.exit("--rulings is cupel 32's only")
    if a.show:
        es = entries33(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(e[0] for e in es).items()))
        for kind, org, ly, name, addr, town, p, n, raw in es: print(f"  PDF {p} l. {n} {kind[:16]:16} «{name}» · {addr[:60]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(KM.PAGES33)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"PATRONOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in KM.PAGES33: continue
        item, _pa, _pb, date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = entries33(y)
        years_seen.append((y, collections.Counter(e[0] for e in es)))
        for kind, org, ly, name, addr, town, p, n, raw in es:
            cnt[f"read: {kind}"] += 1
            if not name or not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 6: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            if label in getattr(LK, "SAME33", {}): label = LK.SAME33[label][0]
            rows.append([y, p, n, town, kind, org, name, addr[:200], cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(raw.split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦identigo: {head}, laŭ {how_} en la profilo⟧)"
            shown = DX.clean_name(name) or name
            what = "honora patrono de UEA" if kind == "honora patrono" else "membro de la Honora Patrona Komitato de UEA"
            lines.append(f"- $$$ {hp} **{date}** · {{ofico: {kind}, UEA}} · {shown} estas {what}. · {anc} · {loc} · [G] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, c in years_seen: print(f"  {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-patronoj-extract.py --set c33a, {a.tag}, from the name search {os.path.basename(a.hits)}: UEA's honorary patron and Honorary Patrons' Committee in UEA's yearbooks 1947–1964, part I (cupel 33a), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's honorary patron and Honorary Patrons' Committee, UEA yearbooks 1947–1964, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-patronoj-extract.py --set c33a. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + "\n" for y, c in years_seen))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4]} · «{r[6]}» · {r[8] or '—'} · {r[9]}\n" for r in held))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hits"); ap.add_argument("--tag"); ap.add_argument("--write", action="store_true")
    ap.add_argument("--years"); ap.add_argument("--show", type=int, metavar="YEAR")
    ap.add_argument("--rulings", help=f"{STEM}-held-rulings-TAG.tsv (grupoj_held_triage_2026_12_15.py --stem {STEM}): a «sama» lands as a line")
    ap.add_argument("--dump", help="a dry run's rows to this file (outside the dowse folder), for a look")
    a = ap.parse_args()
    if SET == "c33a": return main33(a)
    if a.show:
        es = entries(a.show)
        print(f"{a.show}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(f"{e[0]} {e[2]}" for e in es).items()))
        for kind, org, ly, name, addr, town, p, n, raw in es: print(f"  PDF {p} l. {n} {kind[:10]:10} «{name}» · town «{town}» · {raw[:60]}")
        return
    if not (a.hits and a.tag): sys.exit("--hits and --tag are needed (or --show YEAR)")
    years = [int(x) for x in a.years.split(",")] if a.years else sorted(LISTS)
    outs = {k: os.path.join(D, f) for k, f in (("ret", f"facts-return-{a.tag}-{STEM}.md"), ("tsv", f"{STEM}-{a.tag}.tsv"), ("rev", f"PATRONOJ-REVIEW-{a.tag}.md"))}
    if a.write and any(os.path.exists(p) for p in outs.values()): sys.exit("refusing to overwrite: " + ", ".join(p for p in outs.values() if os.path.exists(p)))
    hits = OJ.load_hits(a.hits, [OJ.VOLS[y][0] for y in years if y in OJ.VOLS])
    ruled = {}
    if a.rulings:
        for r in csv.DictReader((l for l in open(a.rulings, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            ruled[(int(r["year"]), int(r["pdf"]), r["name as printed"])] = (r["stem"], r["ruling"], r["why"])
    rows, lines, cnt, years_seen = [], [], collections.Counter(), []
    for y in years:
        if y not in OJ.VOLS or y not in LISTS: continue
        item, _pa, _pb, _date, proof = OJ.VOLS[y]
        DX.SELF_KEY = OJ.KEYS[item]
        es = entries(y)
        years_seen.append((y, collections.Counter(f"{e[0]} {e[2]}" for e in es)))
        for kind, org, ly, name, addr, town, p, n, raw in es:
            cnt[f"read: {kind}"] += 1
            if not name or not GX.looks_like_person(name, "S-ro " + name, [addr]): label, verdict, how_, cands = "", "ne persono", "", ""
            elif len(name.split()) > 6: label, verdict, how_, cands = "", "held: la nomo ne legebla", "", ""
            else: label, verdict, how_, cands = OJ.join(hits, item, p, name, town)
            if verdict == "held: nur la familia nomo" and (y, p, name) in ruled:
                st_, ru, why = ruled[(y, p, name)]
                if ru == "sama" and DX.profile(st_): label, verdict, how_ = st_, "line", f"la ilo ({why})"; cnt["held, landed by the tool"] += 1
                elif ru in ("alia", "ne en la listo"): verdict = f"{ru} (la ilo)"
            rows.append([y, p, n, town, kind, org, name, addr, cands, verdict])
            cnt[verdict] += 1
            if not label: continue
            head, _t, hp = DX.profile(label)
            loc = f"{OJ.KEYS[item]}, PDF {p}, l. {n}"
            anc = " ".join(raw.split()[:12])
            thin = how_.startswith("la inicialoj") and len(how_.split()) == 3
            dnote = f"⟦pruvo: «{proof}»⟧" if proof else "⟦la jaro de la jarlibro⟧"
            conf = f"📣{' ❓' if thin else ''} (sen fontindiko; {dnote}; ⟦la jaro de la listo: {ly}⟧; ⟦identigo: {head}, laŭ {how_} en la profilo⟧)"
            shown = DX.clean_name(name) or name
            lines.append(f"- $$$ {hp} **{ly}** · {{aliĝo: {org}, {kind}}} · {shown} estas {kind} de {org} en {ly}. · {anc} · {loc} · [G] · {conf}")
            if town:
                lines.append(f"- $$$ {hp} **{ly}** · {{loĝado: {town}}} · {shown} loĝas en {town}. · {anc} · {loc} · [?] · {conf}")
    cnt["lines"] = len(lines)
    print(", ".join(f"{k} {v}" for k, v in cnt.items()))
    for y, c in years_seen: print(f"  {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as fh:
            for r in rows: fh.write("\t".join(map(str, r)) + "\n")
    if not a.write: return
    with open(outs["tsv"], "x", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["year", "pdf", "line", "town", "role", "group", "name as printed", "the rest", "roster hits (borne out by)", "verdict"]); w.writerows(rows)
    with open(outs["ret"], "x", encoding="utf-8") as fh:
        fh.write(f"# Return: facts-return-{a.tag}-{STEM}.md\n\n`[Written by tools/uea-jarlibro-patronoj-extract.py, {a.tag}, from the name search {os.path.basename(a.hits)}: UEA's and IEL's patrons and IEL's supporting members in the yearbooks 1936–1946 (cupel 32), roster persons only, each borne out by the profile (runbook D4c). Not a legilo's return.]`\n\n")
        fh.write("\n".join(lines) + "\n")
    held = [r for r in rows if r[9].startswith("held")]
    with open(outs["rev"], "x", encoding="utf-8") as fh:
        fh.write(f"# UEA's and IEL's patrons and IEL's supporting members, yearbooks 1936–1946, read by tool ({a.tag})\n\n`[GENERATED by tools/uea-jarlibro-patronoj-extract.py. Do not hand-edit — re-run it.]`\n\n")
        fh.write("**Counts:** " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Every entry read: `{STEM}-{a.tag}.tsv`; the lines: `facts-return-{a.tag}-{STEM}.md`.\n\n")
        fh.write("## The years\n\n" + "".join(f"- {y}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + "\n" for y, c in years_seen))
        fh.write(f"\n## Held: {len(held)}\n\n" + "".join(f"- {r[0]}, PDF {r[1]}, l. {r[2]} · {r[4]} · «{r[6]}» · {r[3] or '—'} · {r[8] or '—'} · {r[9]}\n" for r in held))


if __name__ == "__main__":
    main()
