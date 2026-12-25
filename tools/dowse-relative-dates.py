#!/usr/bin/env python3
"""dowse-relative-dates.py — the undated pass's relative dates settled by arithmetic, before the readers (Ezri, 2026-12-13; the
editor, on Hachette's 1,592 «words» lines, 1,579 of them a reporter's «hieraŭ», «la pasintan ĵaŭdon» …).

    tools/dowse-relative-dates.py SOURCE TAG [--write]

Reads every `dowse/SOURCE/undated-input-TAG*.tsv` (the prep's parts), keeps the lines of class «words» whose date field is a
relative date the rules below settle, and dates each from its item's own date: the date in its locator key
(`hachette-1915-06-10-…`, from the ÖNB catalogue's clipping slip, «Date : …»). Lines whose key has no full date are left.

THE RULES (a clipping's date D may be an evening paper's, dated the day after it appeared, so a past weekday's result holds
under both readings, D and D−1 as the day of printing; «hodiaŭ», «hieraŭ», «antaŭhieraŭ» take one day, the allowance
dropped: sinter 10, the editor 2026-12-14; built 2026-12-19, Garak, build debt DR4):
  «hodiaŭ …»                → D, the reason «kalkulite: «hodiaŭ» de la tranĉaĵo datita D = D, ‹day›»
  «hieraŭ …»                → D−1, the reason «kalkulite: … = D−1, ‹day›»
  «antaŭhieraŭ …»           → D−2, the reason «kalkulite: … = D−2, ‹day›»
  «ĵus»                     → dum aŭ antaŭ D
  «la pasintan W-on», «W-on pasintan», «pasintan W-on», «la lastan W-on» (W a weekday)
                            → the last W before the day of printing, given only where both readings give the same day;
                              else left
  each may be followed only by a time of day (vespere, matene, posttagmeze, antaŭtagmeze, tagmeze, nokte); anything else
  in the field (a bare weekday, a date in brackets, «baldaŭ») is left for the readers.

Writes (with --write, create-only), in the reader's return format so that `dowse-undated.py apply --input … --return …`
keys and writes the DECISIONS rows as for a reader:
  dowse/SOURCE/undated-input-TAG-tool.tsv    the lines settled (the prep's columns)
  dowse/SOURCE/undated-return-TAG-tool.md    one item a line: «N. file:line | DATO | value |  | why»
Without --write: the counts by rule and the first lines of each, nothing written. Write-set: those two files only."""
import argparse, csv, datetime as dt, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import date_vocab      # every value checked against the vocabulary before it is written
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
WD = {"lundo": 0, "mardo": 1, "merkredo": 2, "ĵaŭdo": 3, "vendredo": 4, "sabato": 5, "dimanĉo": 6}
W = r"(lund|mard|merkred|ĵaŭd|vendred|sabat|dimanĉ)(?:on|e)"
TOD = r"(?:\s+(?:vespere|matene|posttagmeze|antaŭtagmeze|tagmeze|nokte))?"
MONTHS = {"januaro": 1, "februaro": 2, "marto": 3, "aprilo": 4, "majo": 5, "junio": 6, "julio": 7, "aŭgusto": 8,
          "septembro": 9, "oktobro": 10, "novembro": 11, "decembro": 12}
# an explicit day: «[W-on|W-e|W-o][ vespere][,] [la] 11[-]an [de] januaro» or «… de la kuranta/nuna monato»
EXPLICIT = re.compile(r"^(?:" + r"(lund|mard|merkred|ĵaŭd|vendred|sabat|dimanĉ)(?:on|e|o)" + TOD + r",?\s+)?(?:la\s+)?(\d{1,2})(?:-?an)?\s+"
                      r"(?:de\s+)?(?:la\s+)?(" + "|".join(MONTHS) + r"|kuranta monato|nuna monato)(?:\s+venonta)?$")
RECENT = re.compile(r"^(lastatempe|antaŭ kelkaj tagoj|antaŭ nelonge)$")
RULES = [
    ("hodiaŭ", re.compile(r"^hodiaŭ" + TOD + r"$")),
    ("hieraŭ", re.compile(r"^hieraŭ" + TOD + r"$")),
    ("antaŭhieraŭ", re.compile(r"^antaŭhieraŭ" + TOD + r"$")),
    ("ĵus", re.compile(r"^ĵus$")),
    ("pasinta W", re.compile(r"^(?:la\s+)?(?:pasintan|lastan)\s+" + W + TOD + r"$")),
    ("W pasinta", re.compile(r"^" + W + r"\s+pasintan" + TOD + r"$")),
]
DATE_FIELD = re.compile(r"^- \$\$\$ .+? \$\$\$(?: *\([^)]{1,60}\))? \*\*([^*]+)\*\*")
KEY_DATE = re.compile(r"\b[a-z]+-(\d{4})-(\d\d)-(\d\d)-[a-z0-9-]+, PDF \d")

def last_before(day, wd):
    """-> the last date before `day` (not on it) that falls on weekday wd."""
    back = (day.weekday() - wd) % 7 or 7
    return day - dt.timedelta(days=back)

def settle(field, d):
    """-> (rule, value, why) or None."""
    s = settle_core(field, d)
    if not s: return None
    plan = "☞" in field or re.search(r"\bvenonta\b", field)
    if plan and s[0] not in ("eksplicita", "hodiaŭ"): return None      # a plan dated by a past word: for the readers
    v = s[1] + ("☞" if plan else "")
    try: date_vocab.parse(v)
    except ValueError: return None
    return s[0], v, s[2] + ("; plano (☞), ne atestita kiel farita" if plan else "")

def settle_core(field, d):
    f = re.sub(r"\s+", " ", field.replace("☞", "")).strip().lower()
    if RECENT.match(f):
        return "lastatempe", f"dum aŭ antaŭ {d}", f"«{f}» en la tranĉaĵo datita D"
    m = EXPLICIT.match(f)
    if m:
        day = int(m.group(2))
        mon = d.month if m.group(3) in ("kuranta monato", "nuna monato") else MONTHS[m.group(3)]
        cands = []
        for y in (d.year - 1, d.year, d.year + 1):
            try: cands.append(dt.date(y, mon, day))
            except ValueError: pass
        if not cands: return None
        c = min(cands, key=lambda x: abs((x - d).days))
        if m.group(1) and c.weekday() != WD[m.group(1) + "o"]: return None     # the weekday given must agree
        why = "la tago kaj monato de la linio, la jaro la plej proksima al la tranĉaĵo" + (", la semajntago konsentas" if m.group(1) else "")
        return "eksplicita", str(c), why
    for name, rx in RULES:
        m = rx.match(f)
        if not m: continue
        if name in ("hodiaŭ", "hieraŭ", "antaŭhieraŭ"):    # one day, «kalkulite» (sinter 10, the editor 2026-12-14; build debt DR4)
            back = {"hodiaŭ": 0, "hieraŭ": 1, "antaŭhieraŭ": 2}[name]
            day = d - dt.timedelta(back)
            return name, str(day), f"kalkulite: «{name}» de la tranĉaĵo datita D = {'D' if not back else f'D−{back}'}, {day}"
        if name == "ĵus":
            return name, f"dum aŭ antaŭ {d}", "«ĵus» en la tranĉaĵo datita D"
        wd = WD[m.group(1) + "o"]
        a, b = last_before(d, wd), last_before(d - dt.timedelta(1), wd)
        if a != b: return None
        return name, str(a), "la lasta tago de tiu nomo antaŭ la presado, sama ĉu la tranĉaĵo estas matena (D) aŭ vespera (D−1)"
    return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("source"); ap.add_argument("tag"); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    D = os.path.join(G, "dowse", a.source)
    parts = sorted(p for p in glob.glob(os.path.join(D, f"undated-input-{a.tag}*.tsv")) if not p.endswith("-tool.tsv"))
    if not parts: sys.exit(f"refusing: no dowse/{a.source}/undated-input-{a.tag}*.tsv")
    head, rows, seen = None, [], set()
    for p in parts:
        rr = list(csv.reader(open(p, encoding="utf-8"), delimiter="\t"))
        head = head or rr[0]
        for r in rr[1:]:
            if r and (r[0], r[1]) not in seen: seen.add((r[0], r[1])); rows.append(r)
    done, counts, left_words = [], {}, 0
    for r in rows:
        if "words" not in r[2].split(","): continue
        m, k = DATE_FIELD.match(r[3]), KEY_DATE.search(r[3])
        if not m or not k: left_words += 1; continue
        try: d = dt.date(int(k.group(1)), int(k.group(2)), int(k.group(3)))
        except ValueError: left_words += 1; continue
        s = settle(m.group(1), d)
        if not s: left_words += 1; continue
        counts[s[0]] = counts.get(s[0], 0) + 1
        done.append((r, s, m.group(1), d))
    print(f"{len(rows)} lines in {len(parts)} parts; settled {len(done)}: {counts}; «words» lines left for the readers {left_words}")
    shown = set()
    for r, (name, v, why), f, d in done:
        if name in shown: continue
        shown.add(name); print(f"  {name}: «{f}», clipping {d} ({d.strftime('%a')}) → {v}")
    if not a.write: print("(dry run: nothing written; --write to write)"); return
    ip, rp = os.path.join(D, f"undated-input-{a.tag}-tool.tsv"), os.path.join(D, f"undated-return-{a.tag}-tool.md")
    with open(ip, "x", encoding="utf-8") as fh:
        fh.write("\t".join(head) + "\n" + "".join("\t".join(r) + "\n" for r, *_ in done))
    with open(rp, "x", encoding="utf-8") as fh:
        fh.write(f"`[tools/dowse-relative-dates.py {a.source} {a.tag}: the relative dates settled by arithmetic from each clipping's date, "
                 f"not by a legilo (the editor 2026-12-13: agreed to a trial of the second option)]`\n\n")
        for i, (r, (name, v, why), f, d) in enumerate(done, 1):
            fh.write(f"{i}. {r[0]}:{r[1]} | DATO | {v} |  | {why} (la vortoj «{f}», la tranĉaĵo {d}; per ilo)\n")
    print(f"wrote {os.path.relpath(ip, ROOT)} and {os.path.relpath(rp, ROOT)}")

if __name__ == "__main__": main()
