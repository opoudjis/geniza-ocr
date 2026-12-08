#!/usr/bin/env python3
"""The S5 gate: no new smelt and no prosopography release while an earlier smelt's S5 is open (2026-11-13; the editor,
on finding the S5 of tag 2026-11-09s never done; Ezri's proposal, approved).

S5 (the smelt runbook, «S5 · QA, and the register») is the step after every smelt round: the faults gathered
(`smelt-faults.py TAG` → smelt/FAULTS-TAG.md), triaged (smelt/FAULTS-TRIAGE-TAG.tsv), the tool and line fixes, the
biographies' register proposals as «proposed» rows of the names register, the rebuild. A smelt tag is any TAG of a
smelt/<stem>/S4-RETURN-TAG….md file. It stays OPEN until smelt/S5-LEDGER.tsv gives it one of:
  closed      its S5 done (`close TAG --register "…"`: refused without FAULTS-TRIAGE-TAG.tsv);
  superseded  a later smelt took its people over, on the editor's word, quoted (`supersede TAG --words "…"`);
  before-s5   a smelt made before S5 was defined (2026-10-17 16:5x).
A gated tool calls gate("its name") before anything else; with an open S5 it stops and names each open tag and what it
lacks. It runs past the gate only with --s5-deferred "the editor's words, quoted", which is logged in the ledger as a
«deferred-run» row and leaves the tag open: a deferral is per run, never silent, never standing.

    python3 tools/smelt_s5_gate.py status
    python3 tools/smelt_s5_gate.py close TAG --register "what went into the names register"
    python3 tools/smelt_s5_gate.py close TAG --stems a,b,c --label b3 --register "…"   (a later batch under a closed tag)
    python3 tools/smelt_s5_gate.py supersede TAG [--stems a,b] --words "the editor's words"   (--stems: only those people)
    python3 tools/smelt_s5_gate.py batch TAG1,TAG2 --stems a,b,c --label b2   (a batch whose people sit under several tags)

A BATCH UNDER SEVERAL TAGS (2026-11-21; the editor, on smelt batch 2's gists stopped by the batch's own second tag): `batch` writes a «batch» row, «TAG1+TAG2:stems», naming
the batch's tags and people; a gated run whose own tag is one of them leaves out the open stems of the batch's people under
any of its tags, so the batch's biographies under one tag never stop its own runs under another. Other people open under
those tags still stop it. The row closes nothing: each tag's part is closed as usual (`close TAG --stems … --label …`).

A closed tag reopens for the stems smelted under it after the close (2026-11-17; «open_stems» below).

Gated (2026-11-13): smelt-s2-prep.py (a smelt's start), prosopography-release.py, prosopography-pdf.py. The open tags
are also listed at the head of dowse/chains/STATUS.md (harvest-chain.py status). Ezri."""
import csv, datetime, glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SM = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "smelt")
LEDGER = os.path.join(SM, "S5-LEDGER.tsv")
COLS = ["tag", "state", "date", "by", "words or note"]
DONE = {"closed", "superseded", "before-s5"}

def smelt_tags():
    tags = set()
    for p in glob.glob(os.path.join(SM, "*", "S4-RETURN-*.md")):
        m = re.match(r"S4-RETURN-(\d{4}-\d\d-\d\d[a-z0-9]*?)(?=-|\.md)", os.path.basename(p))
        if m: tags.add(m.group(1))
    return sorted(tags)

def ledger():
    if not os.path.exists(LEDGER): return []
    return [r for r in csv.DictReader((l for l in open(LEDGER, encoding="utf-8") if not l.startswith("#")), delimiter="\t")]

def append(tag, state, by, words):
    new = not os.path.exists(LEDGER)
    with open(LEDGER, "a", encoding="utf-8") as f:
        if new:
            f.write("# The S5 ledger: one row a smelt tag's S5 state (tools/smelt_s5_gate.py; the editor, 2026-11-13). A tag with no closed, superseded or before-s5 row is open; deferred-run rows are the runs let past it.\n")
            f.write("\t".join(COLS) + "\n")
        f.write("\t".join([tag, state, f"{datetime.datetime.now():%Y-%m-%d %H:%M}", by, words.replace("\t", " ").replace("\n", " ")]) + "\n")

# A CLOSED TAG REOPENS FOR LATER WORK (2026-11-17 22:1x; the editor, after batch 3's four biographies were written
# under tag 2026-11-16s, closed for batch 1 at 18:15, and the gate reported «none open»; batches 2-10 were frozen under the
# same tag). A «closed» row covers the stems whose S4 returns under the tag are older than the row; a stem with an S4 return
# newer than every close covering it is open under the tag. A batch is closed by its own row, «TAG:stem,stem,…»
# (`close TAG --stems … --label …`), with its faults in FAULTS-TAG-LABEL.md and its triage in FAULTS-TRIAGE-TAG-LABEL.tsv
# (tools/smelt-faults.py --stems … --label …). «superseded» and «before-s5» rows close the tag whatever is newer.
def _when(r):
    try: return datetime.datetime.strptime(r["date"].strip(), "%Y-%m-%d %H:%M").timestamp()
    except (ValueError, KeyError): return 0.0

def stem_times(tag):
    """stem -> the newest mtime of its S4 returns under the tag (S4-RETURN-TAG.md, -p1.md, …)."""
    out = {}
    for p in glob.glob(os.path.join(SM, "*", f"S4-RETURN-{tag}*.md")):
        m = re.match(r"S4-RETURN-(\d{4}-\d\d-\d\d[a-z0-9]*?)(?=-|\.md)", os.path.basename(p))
        if not m or m.group(1) != tag: continue
        s = os.path.basename(os.path.dirname(p)); out[s] = max(out.get(s, 0.0), os.path.getmtime(p))
    return out

def open_stems(tag, rows=None):
    """The stems open under a tag: [] where the tag is superseded or before-s5, or every stem's S4 returns are older than a
    close that covers it (a whole-tag «closed» row, or a «TAG:stems» row naming it)."""
    rows = ledger() if rows is None else rows
    if any(r["tag"] == tag and r["state"] in ("superseded", "before-s5") for r in rows): return []
    closes = []   # (time, stems or None for the whole tag)
    for r in rows:
        # a «TAG:stems» superseded row (2026-11-30, the editor) covers
        # those stems as a close does; a whole-tag superseded row is handled above
        if r["state"] not in ("closed", "superseded"): continue
        t, _, st = r["tag"].partition(":")
        if r["state"] == "superseded" and not st: continue
        if t == tag: closes.append((_when(r), set(st.split(",")) if st else None))
    return sorted(s for s, mt in stem_times(tag).items()
                  if not any(when >= mt - 60 and (cov is None or s in cov) for when, cov in closes))   # a minute's grace: the row's stamp has no seconds

def open_tags():
    """[(tag, what it lacks)] for every smelt tag with a stem open (open_stems)."""
    rows = ledger(); out = []
    closed_whole = {r["tag"] for r in rows if r["state"] == "closed"}
    for t in smelt_tags():
        st = open_stems(t, rows)
        if not st: continue
        if t in closed_whole or any(r["tag"].startswith(t + ":") for r in rows):
            out.append((t, f"closed earlier, but {len(st)} stem(s) smelted since under the tag, their S5 not closed: {', '.join(st)} "
                           f"(smelt-faults.py {t} --stems … --label …, then close {t} --stems … --label …)"))
            continue
        f = os.path.exists(os.path.join(SM, f"FAULTS-{t}.md")); tr = os.path.exists(os.path.join(SM, f"FAULTS-TRIAGE-{t}.tsv"))
        lack = ("no faults gathered (smelt-faults.py)" if not f else "faults gathered, not triaged" if not tr
                else "triaged; the fixes, the register rows and the rebuild not recorded as done")
        out.append((t, lack))
    return out

def status_lines():
    o = open_tags()
    if not o: return ["**S5: none open.**"]
    return [f"**S5 OPEN for {len(o)} smelt tag(s): no new smelt and no release until each is closed or superseded (tools/smelt_s5_gate.py):** "
            + "; ".join(f"{t} ({w})" for t, w in o) + "."]

def batch_own(own, rows=None):
    """(tags, stems) of every «batch» row whose tags include own: the run's own batch (2026-11-21)."""
    rows = ledger() if rows is None else rows
    tags, stems = set(), set()
    for r in rows:
        if r["state"] != "batch": continue
        t, _, st = r["tag"].partition(":")
        ts = set(t.split("+"))
        if own in ts:
            tags |= ts; stems |= {s for s in st.split(",") if s}
    return tags, stems

def gate(tool, own=None):
    """Stop the calling tool while an S5 is open, unless --s5-deferred "words" (taken out of sys.argv, logged). own: the
    tag the run works on, which is not an earlier smelt and is left out (2026-11-16 21:0x: batch 1's own S4 returns
    stopped its --gist; the editor); and, since 2026-11-21, the open stems of own's batch («batch» rows)
    under the batch's other tags."""
    rows = ledger()
    btags, bstems = batch_own(own, rows) if own else (set(), set())
    o = [x for x in open_tags() if x[0] != own
         and not (x[0] in btags and set(open_stems(x[0], rows)) <= bstems)]
    words = None
    if "--s5-deferred" in sys.argv:
        i = sys.argv.index("--s5-deferred")
        if i + 1 >= len(sys.argv) or not sys.argv[i + 1].strip(): sys.exit("--s5-deferred needs the editor's words, quoted")
        words = sys.argv[i + 1]; del sys.argv[i:i + 2]
    if not o: return
    if words is None:
        sys.exit(f"STOPPED by the S5 gate ({tool}): the S5 of {len(o)} earlier smelt(s) is open:\n"
                 + "\n".join(f"  {t}: {w}" for t, w in o)
                 + "\nClose each (python3 tools/smelt_s5_gate.py close TAG --register \"…\") or have the editor supersede it, "
                   "or run with --s5-deferred \"the editor's words\" (logged; the S5 stays open).")
    for t, _ in o: append(t, "deferred-run", tool, words)
    print(f"S5 gate ({tool}): {len(o)} open S5 let past on the editor's words, logged in smelt/S5-LEDGER.tsv: «{words}»", file=sys.stderr)

def main():
    import argparse
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("status")
    c = sp.add_parser("close"); c.add_argument("tag"); c.add_argument("--register", required=True, help="what went into the names register")
    c.add_argument("--stems", help="a batch under the tag: its stems, comma-separated (with --label)")
    c.add_argument("--label", help="with --stems: the batch's label in its faults files («b3»: FAULTS-TRIAGE-TAG-b3.tsv)")
    s = sp.add_parser("supersede"); s.add_argument("tag"); s.add_argument("--words", required=True, help="the editor's words, quoted")
    s.add_argument("--stems", default="", help="only these stems of the tag (2026-11-30: one person's old smelt taken over by a later pass)")
    b = sp.add_parser("batch", help="a batch whose people sit under several tags: its tags and stems, for the gate (2026-11-21)")
    b.add_argument("tags", help="comma-separated"); b.add_argument("--stems", required=True); b.add_argument("--label", required=True)
    a = ap.parse_args()
    if a.cmd == "status":
        print("\n".join(status_lines())); return
    if a.cmd == "batch":
        ts = [t.strip() for t in a.tags.split(",") if t.strip()]
        st = [s.strip() for s in a.stems.split(",") if s.strip()]
        # one tag too (2026-12-08, build debt m6): a batch of one tag whose people are smelted one after another, its row then
        # naming the people the run's own tag already leaves out, for the record and for the tools that run without the tag
        if len(ts) < 1: sys.exit("refusing: a batch row names its tag or tags")
        bad = [s for s in st if not any(os.path.exists(os.path.join(SM, s, f"PROFILE-FROZEN-{t}.md")) for t in ts)]
        if bad: sys.exit(f"refusing: no frozen profile under {', '.join(ts)} for {', '.join(bad)}")
        if any(r["state"] == "batch" and r["words or note"].startswith(f"batch {a.label}:") for r in ledger()):
            sys.exit(f"refusing: a batch row labelled {a.label} exists")
        append(f"{'+'.join(ts)}:{','.join(st)}", "batch", "Ezri", f"batch {a.label}: its people under {', '.join(ts)}, one batch for the gate")
        print("\n".join(status_lines())); return
    if a.tag not in smelt_tags(): sys.exit(f"refusing: {a.tag} is not a smelt tag (no smelt/*/S4-RETURN-{a.tag}*.md)")
    if a.cmd == "close":
        if bool(a.stems) != bool(a.label): sys.exit("refusing: --stems and --label go together")
        tri = f"FAULTS-TRIAGE-{a.tag}" + (f"-{a.label}" if a.label else "") + ".tsv"
        if not os.path.exists(os.path.join(SM, tri)): sys.exit(f"refusing: smelt/{tri} is missing (S5 step 2)")
        if a.stems:
            st = [s.strip() for s in a.stems.split(",") if s.strip()]
            bad = [s for s in st if s not in stem_times(a.tag)]
            if bad: sys.exit(f"refusing: no S4 return under {a.tag} for {', '.join(bad)}")
            append(f"{a.tag}:{','.join(st)}", "closed", "Ezri", f"batch {a.label}: " + a.register)
        else:
            append(a.tag, "closed", "Ezri", a.register)
    else:
        st = [s.strip() for s in (a.stems or "").split(",") if s.strip()]
        bad = [s for s in st if s not in stem_times(a.tag)]
        if bad: sys.exit(f"refusing: no S4 return under {a.tag} for {', '.join(bad)}")
        append(f"{a.tag}:{','.join(st)}" if st else a.tag, "superseded", "the editor", a.words)
    print("\n".join(status_lines()))

if __name__ == "__main__":
    main()
