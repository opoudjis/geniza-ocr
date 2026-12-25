#!/usr/bin/env python3
"""The lower-confidence mark of a PRESENCE ONLY item's lines (Ezri, 2026-11-16; agreed by the editor that day, with Miles's
three points: the reading mark only where the ledger's reason is the OCR; the mark keyed to each line's own item; the
Revuo 1904 waits for its sample check).

    tools/presence_only.py census        the dowse sources whose facts files hold lines of PRESENCE ONLY items, and
                                          how many lines each mark reaches (writes nothing)
    tools/presence_only.py frozen TAG    a smelt frozen before the stamp: each frozen profile's lines of such items
                                          by L number, for the step-1b brief (writes nothing)

A module first: tools/dowse-facts-assemble.py stamps the mark at every assembly (stamp()); same_act.py,
name-fold-candidates.py, name-ungarble.py and register-evidence.py read it back (marked()).

THE LEDGER: the newest ocr/runs/OCR-ABSENCE-LEDGER-*.tsv by name (OCR-STATUS.md's pointer is not kept current). An item
of class PRESENCE ONLY:
  - held back for its OSR, by the ledger's reason column: G4 failed (also as a ruling's «[gate: fails G4 …]» note: the
    text is not sound whatever the ruling), or a G5 re-sample's contradictions (the bi-script issues), or too short or
    unscoreable: «❓ (malpli fidinda legado)», the doubt mark in the voice and the words first in its bracket;
  - Posta Mundi (by its item name, key or reason), whatever its reason: «duaranga, moderna» in the bracket, with any
    reading mark as well;
  - held for another reason (a ruling on a sound text, a language check pending): no mark.
A recupel that moves the item out of PRESENCE ONLY lifts the mark at the next reassembly: nothing is stored.

THE LINE'S ITEM: each locator's item key (the part before the first comma, «kaukazaesperantisto-1910-1, PDF 1 …»; several
locators split at «;»), back to its item by OCR-ITEM-TABLE.tsv's «key»; a line whose locators reach several items is
marked when any one of them is a marked item (the reading may rest on it), and counted as mixed.

THE READ-BACK: marked(line) is true for a line carrying either label. Such a line is no evidence for the names register
(register-evidence.py), no fold candidate's line (name-fold-candidates.py), no target of the name ungarbler
(name-ungarble.py); in same_act.py a pair of one marked and one unmarked line is class M, never a dispute.
"""
import csv, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
READING = "malpli fidinda legado"
SECONDARY = "duaranga, moderna"
MARKED = re.compile(re.escape(READING) + "|" + re.escape(SECONDARY))
OSR_REASON = re.compile(r"fails G4|G5 re-sample found|too short to score|unscoreable")
POSTA_MUNDI = re.compile(r"posta[-_ ]?mundi|postamundi", re.I)


def marked(line):
    return bool(MARKED.search(line))


_T = None
ALL = set()   # every item of the ledger, any class (for the census's misses)
def table():
    """-> (ledger file name, {item: (osr, posta_mundi, reason)} for the PRESENCE ONLY items, {key: item})"""
    global _T
    if _T is None:
        leds = sorted(glob.glob(os.path.join(G, "ocr", "runs", "OCR-ABSENCE-LEDGER-*.tsv")), key=lambda f: os.path.basename(f)[:-4])   # without «.tsv»: «…-cupel36» before «…-cupel36-2b» (2026-12-25, Ezri: the unfinished first ledger was taken, and a whole signed journal marked)
        if not leds: sys.exit("presence_only: no ocr/runs/OCR-ABSENCE-LEDGER-*.tsv")
        k2i, i2k = {}, {}
        with open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") as fh:
            for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"):
                k = (r.get("key") or "").strip()
                if k: k2i[k] = r["item"]; i2k[r["item"]] = k
        po = {}
        ALL.clear()
        for l in open(leds[-1], encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if not l.startswith("#") and len(f) >= 4 and f[0] != "corpus": ALL.add(f[0])
            if l.startswith("#") or len(f) < 5 or f[3] != "PRESENCE ONLY": continue
            pm = bool(POSTA_MUNDI.search(f[0] + " " + i2k.get(f[0], "")) or "Posta Mundi" in f[4])
            po[f[0]] = (bool(OSR_REASON.search(f[4])), pm, f[4])
        _T = (os.path.basename(leds[-1]), po, k2i)
    return _T


def items_of(loc):
    """The items a locator field names (each «;»-separated locator's part before its first comma, key or file name)."""
    _, _, k2i = table()
    out = []
    for part in re.split(r"\s*;\s*", loc):
        it = part.split(",")[0].strip()
        if it: out.append(k2i.get(it, it))
    return out


def labels(loc):
    """-> (reading mark?, secondary?, the PRESENCE ONLY items reached, all items reached)"""
    _, po, _ = table()
    its = items_of(loc)
    hit = [i for i in its if i in po]
    return any(po[i][0] for i in hit), any(po[i][1] for i in hit), hit, its


def stamp_voice(conf, osr, pm):
    """The voice field with the labels added (once: a label already there is not repeated). None if the field opens with
    no voice mark (left as it is, reported by the caller)."""
    adds = [x for x, on in ((READING, osr), (SECONDARY, pm)) if on and x not in conf]
    if not adds: return conf
    m = re.match(r"^(?P<v>[✅📄📣])(?P<d>(?:\s*[⚠❓])*)\s*(?P<rest>.*)$", conf.strip(), re.S)
    if not m: return None
    d = re.findall(r"[⚠❓]", m.group("d"))
    if osr and "❓" not in d: d.append("❓")
    rest = m.group("rest").strip()
    if rest.startswith("(") and rest != "()":       # «📣 (sen fontindiko; …)», the common form: first in the bracket
        rest = "(" + "; ".join(adds) + "; " + rest[1:]
    elif rest in ("", "()"):                        # «»
        rest = "(" + "; ".join(adds) + ")"
    elif "(" not in rest:                           # a bare label, «📣 sen fontindiko», «📣 sendependa»: into one bracket
        rest = "(" + "; ".join(adds) + "; " + rest + ")"
    else:                                           # a label with its own bracket, «📣 derivita ↤ X (…)», «laŭ … LEMAIRE
        rest = "(" + "; ".join(adds) + ") " + rest  # (René)»: the label and its bracket left whole, after ours
    return m.group("v") + "".join(" " + x for x in d) + " " + rest


def stamp(row):
    """One assembled line (« · »-separated, the locator third from the end, the voice last) -> (line, labels or None, why
    not stamped or "")."""
    ps = row.split(" · ")
    if len(ps) < 4: return row, None, ""
    osr, pm, hit, its = labels(ps[-3])
    if not hit: return row, None, ""
    v = stamp_voice(ps[-1], osr, pm)
    if v is None: return row, None, f"no voice mark to stamp: {ps[-1][:60]}"
    ps[-1] = v
    return " · ".join(ps), (osr, pm, len(hit) < len(its)), ""


def census():
    """The dowse sources whose facts files hold lines of PRESENCE ONLY items."""
    led, po, _ = table()
    print(f"ledger {led}: {len(po)} PRESENCE ONLY items, {sum(1 for v in po.values() if v[0])} with the reading mark, "
          f"{sum(1 for v in po.values() if v[1])} Posta Mundi")
    tot = 0
    for f in sorted(glob.glob(os.path.join(G, "profiles", "by-source", "*-dowse.md"))):
        n = r = s = mixed = done = 0
        miss = {}
        for l in open(f, encoding="utf-8", errors="replace"):
            if not l.startswith("- $$$"): continue
            ps = l.rstrip("\n").split(" · ")
            if len(ps) < 4: continue
            osr, pm, hit, its = labels(ps[-3])
            for i in its:
                if i not in ALL: miss[i] = miss.get(i, 0) + 1
            if not hit: continue
            n += 1; r += osr; s += pm; mixed += len(hit) < len(its); done += marked(l)
        if n:
            tot += n
            print(f"  {os.path.basename(f)[:-9]}: {n} lines (reading mark {r}, Posta Mundi {s}, mixed locators {mixed}; "
                  f"already marked {done}); locator items not on the ledger: "
                  + (", ".join(f"{k} ({v})" for k, v in sorted(miss.items())[:8]) or "none"))
    print(f"{tot} lines in all")


def frozen(tag):
    """For a smelt frozen before the stamp (2026-11-16s and -t; the editor 2026-11-16 16:0x): each frozen profile's
    lines of PRESENCE ONLY items by their L number (the line number in PROFILE-FROZEN-TAG.md), with the label each takes,
    for the step-1b brief. -> {stem: [(L, osr, pm)]}"""
    out = {}
    for f in sorted(glob.glob(os.path.join(G, "smelt", "*", f"PROFILE-FROZEN-{tag}.md"))):
        hits = []
        for i, l in enumerate(open(f, encoding="utf-8", errors="replace")):
            if not l.startswith("- $$$") or marked(l): continue
            osr = pm = False
            for m in re.finditer(r"([\w.\-]+), (?:PDF \d+|¶ ?\d+)", l):
                o, p, hit, _ = labels(m.group(0))
                osr, pm = osr or o, pm or p
            if osr or pm: hits.append((i + 1, osr, pm))
        if hits: out[f.split(os.sep)[-2]] = hits
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["census"]: census()
    elif len(sys.argv) == 3 and sys.argv[1] == "frozen":
        for stem, hits in frozen(sys.argv[2]).items():
            print(f"{stem}: " + ", ".join(f"L{n}" + (" ❓" if o else "") + (" duaranga" if p else "") for n, o, p in hits))
    else: sys.exit(__doc__)
