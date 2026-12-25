#!/usr/bin/env python3
r"""smelt_witness.py — T1, the witness fold in a part's S4-LINES (smelt/GIANTS-PLAN-2026-12-15.md (ii), T1; the editor
2026-12-17; Ezri).

An agreeing tool group (a «G» statement of S3-COMPRESSED-‹tag›.md: the tool's grouping of lines telling the same fact, with
no «(ankaŭ: …)», so no other date) whose members stand two or more in one writer's lines keeps in full: its best line (a
source of the fact's own time, then the first), every line marked independent («✅ (sendependa»), and the earliest source;
the other witnesses become one stub line under the kept one, «L15, L18 (aliaj atestantoj de L12, faldite de ilo: …)» with
their sigla, so the writer sees that and where the fact is attested again without reading each line. The guard (the plan's
risk 3, «the fold never hides a disagreement»): a group is folded only where all its members have the same date field and
none is refuted, a judgement, an interpretation, a relational kind or «alia», none carries ❓ or ⚠, and the members' facts
are of one kind. The writer cites the lines it read; `fold_map` is written beside the lines (S4-WITNESS-‹tag›-p‹k›.tsv),
and `widen()` adds each kept line's folded witnesses to every citation of it at the join (smelt-periods.py --s4-join), so
the rule «an uncontested fact plainly, with all its lines» is kept by the tool.

    fold(ls, line_of, groups) -> (lines kept, {kept L: [folded L]})
    groups_of(path) -> [[L, …]] from S3-COMPRESSED-‹tag›.md
    stub(kept, folded, label) -> the stub line
    widen(text, fmap) -> the text with every «[… Lk …]» citation widened by the folded lines of Lk"""
import re
import factline as FL

NO_FOLD_KINDS = {"juĝo", "interpreto", "historiografio", "aserto", "alia", "samnomo", "konflikto", "renkonto", "rilato",
                 "influo", "deliberado"}


def groups_of(path, precision_ok=True):
    """The agreeing G statements of S3-COMPRESSED-‹tag›.md: [[L, …]], those with «(ankaŭ: …)» (another date) left out, unless
    precision_ok (the dates may then differ in precision only, checked member by member in fold())."""
    out = []
    for l in open(path, encoding="utf-8"):
        l = l.strip()
        if not l.startswith("- **G") or ("(ankaŭ:" in l and not precision_ok): continue
        m = re.search(r" — \d+ linioj, \d+ lokoj: (L\d+(?:, L\d+)*)\s*$", l)
        if m: out.append([int(x[1:]) for x in m.group(1).split(", ")])
    return out


def _main_kind(f):
    return (f.get("kind") or "").strip("{}").split(";")[0].partition(":")[0].strip().lstrip("+")


def _src_year(line):
    m = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", (FL.fields(line) or {}).get("locator", "") or "")
    return int(m.group(1)) if m else 9999


def _plain(d):
    """A plain date «1905», «1905-03», «1905-03-12», else None (a range, a guess, a plan is never «plain»)."""
    d = (d or "").strip()
    return d if re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", d) else None


def _span(d):
    """A date field as date_vocab's Date, or None where it gives no bounds (undated, general, a guess outside the vocabulary)."""
    import date_vocab
    f = (d or "").strip().strip("*")
    if not f or "sen dato" in f or "ĝenerala" in f: return None
    try: x = date_vocab.parse(f)
    except ValueError: return None
    return None if x.kind in ("none", "general") else x


def _width(d):
    """How wide a date field's range is, in days (an open or unbounded one very wide): the most precise line is kept."""
    from datetime import date
    x = _span(d)
    if x is None or not x.lo or not x.hi: return 10 ** 6
    return (date.fromisoformat(x.hi) - date.fromisoformat(x.lo)).days


def _dates_agree(ds, precision_ok):
    # RULED 2026-12-17 12:5x (the editor, of witnesses whose dates differ only in precision, 1905 against 1905-03),
    # then 13:0x: ruled that a less precise date is folded into a more precise one, and that dates stay apart only
    # when their ranges cannot be reconciled, such as 20 January 1901 and August 1901; before 1901, 1899 and October
    # 1899 are compatible and should fold: every pair of the members' dates compatible (date_vocab.compatible: the
    # ranges overlap; an undated line or a guess decides nothing); a plan («☞») is another fact, never folded with its event
    ds = [(d or "").strip() for d in ds]
    if len(set(ds)) == 1: return True
    if not precision_ok: return False
    import date_vocab
    xs = [_span(d) for d in ds]
    # plans fold with plans (the editor 13:0x), never a plan with its event
    planned = [d.endswith("☞") or (x is not None and x.planned) for d, x in zip(ds, xs)]
    if any(planned) and not all(planned): return False
    xs = [x for x in xs if x is not None]
    return all(date_vocab.compatible(a, b) for i, a in enumerate(xs) for b in xs[i + 1:])


def _ok(members, line_of, precision_ok=True):
    fs = [FL.fields(line_of(n)) for n in members]
    if any(f is None or not f.get("kind") for f in fs): return False
    if not _dates_agree([f.get("date") for f in fs], precision_ok): return False
    if len({_main_kind(f) for f in fs}) != 1 or _main_kind(fs[0]) in NO_FOLD_KINDS: return False
    # THE DOUBT MARKS (2026-12-17 13:0x, the editor
    # then approved to the split): a refuted claim never folds; (the source's own caution) and a ❓ on
    # the reading fold like any witness; a ❓ on the identification folds into the stub, marked, but never into the widened
    # citation (doubt_of() and widen())
    for n in members:
        if "refutita" in FL.ours(line_of(n)): return False
    return True


IDENTITY = re.compile(r"(?i)identig|samnomul|eble ne (?:ĉi tiu|la sama)|ne certe (?:la|ĉi tiu)|ne certas, ĉu|kvalifiko|∴ .*persono")


def doubt_of(line):
    """«id» for a ❓ on the identification (or a ❓ the tool cannot place: the cautious side), «read» for a ❓ on the reading
    alone («malpli fidinda legado»), None for no ❓."""
    ours = FL.ours(line)
    if "❓" not in ours: return None
    if "malpli fidinda legado" in ours and not IDENTITY.search(ours): return "read"
    return "id"


def fold(ls, line_of, groups, precision_ok=True):
    """-> (the lines kept, in order, {kept L: [folded L]}): each agreeing group with two or more members in ls folded."""
    have = set(ls); fmap = {}; drop = set()
    for g in groups:
        members = [n for n in g if n in have and n not in drop]
        if len(members) < 2 or not _ok(members, line_of, precision_ok): continue
        # the best line has the most precise date: a less precise witness folded behind it hides no other date
        members.sort(key=lambda n: _width((FL.fields(line_of(n)) or {}).get("date")))
        fy = (FL.fields(line_of(members[0])) or {}).get("date") or ""
        yr = re.search(r"\d{4}", fy); yr = int(yr.group(0)) if yr else None
        own = [n for n in members if yr and abs(_src_year(line_of(n)) - yr) <= 1]
        best = own[0] if own else members[0]
        keep = {best, min(members, key=lambda n: (_src_year(line_of(n)), n))}
        keep |= {n for n in members if "sendependa" in line_of(n)}
        # a kept line is never an identity-doubtful one where a clean line can stand instead
        if doubt_of(line_of(best)) == "id":
            clean = [n for n in members if doubt_of(line_of(n)) != "id"]
            if not clean: continue
            keep.discard(best); best = clean[0]; keep.add(best)
        folded = [n for n in members if n not in keep]
        if not folded: continue
        # an identity-doubtful witness is folded as -L: in the stub with its ❓, out of the widened citation
        fmap[best] = [(-n if doubt_of(line_of(n)) == "id" else n) for n in folded]; drop |= set(folded)
    return [n for n in ls if n not in drop], fmap


def stub(kept, folded, label):
    sig = "; ".join(f"L{abs(n)} {label.get(abs(n)) or '—'}" + (" ❓ (identigo dubinda: la ilo ne aldonas ĝin al via citaĵo; citu ĝin mem, se vi ĝin akceptas)" if n < 0 else "")
                    for n in folded)
    return (", ".join(f"L{abs(n)}" for n in folded) + f" (aliaj atestantoj de L{kept}, faldite de ilo: la sama fakto kaj kongrua dato en "
            f"{len(folded)} {'plia fonto' if len(folded) == 1 else 'pliaj fontoj'}: {sig}; citu L{kept}, la ilo aldonos la aliajn al via citaĵo)")


def widen(text, fmap):
    """Every bracketed citation naming a kept line gets that line's folded witnesses, once, after it."""
    if not fmap: return text
    def one(m):
        inner = m.group(1)
        have = set(int(x) for x in re.findall(r"\bL(\d+)\b", inner))
        add = []
        for n in re.findall(r"\bL(\d+)\b", inner):
            for w in fmap.get(int(n), []):
                if w > 0 and w not in have: add.append(w); have.add(w)
        return "[" + inner + "".join(f", L{w}" for w in add) + "]" if add else m.group(0)
    return re.sub(r"\[([^\[\]\n]*\bL\d+[^\[\]\n]*)\]", one, text)


def read_map(path):
    fmap = {}
    for l in open(path, encoding="utf-8"):
        if l.startswith("#") or not l.strip(): continue
        k, v = l.rstrip("\n").split("\t")
        fmap[int(k)] = [int(x) for x in v.split(",") if x]
    return fmap
