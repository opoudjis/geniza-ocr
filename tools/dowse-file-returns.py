#!/usr/bin/env python3
"""File a batch of readers' returns with tools/file-return.py (made a tool 2026-10-14, from the stage-1 helper
file_done.sh: a stage runs on approved tools).

    tools/dowse-file-returns.py <agents.tsv> [--note TEXT] [--quiet]

--quiet: only the parts joined, filed or refused, then «N already filed» (Miles, 2026-11-10).

agents.tsv: one reader a line, tab-separated: <agent id> <destination under geniza/> [<note>]. A line starting «#» is
skipped; a destination that exists is skipped (already filed). Prints one line a reader: filed, already there, or why
file-return.py refused (a reader still running, or unfinished: resume it, then file by hand, joined). Ezri, 2026-10-14.

A RETURN WRITTEN IN PIECES (2026-10-20; the editor, after PROBE-2026-10-20rstu.md): a reader briefed by
`dowse-brief-fill.py --write-returns` writes each part's return itself, as pieces facts-return-<tag>-<N>-p1.md,
-p2.md …; where the destination is missing and its piece 1 exists, the pieces are joined into it (in order, a provenance
line at the head) instead of filing from the transcript. Refused: a gap in the pieces' numbers. Write-set: the
destinations only, create-only; the pieces are kept."""
import argparse, glob, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")

def join_pieces(path, note):
    """-> the line to print, or None when there are no pieces."""
    stem = path[:-3]
    ps = sorted(glob.glob(glob.escape(stem) + "-p*.md"), key=lambda p: int(re.search(r"-p(\d+)\.md$", p).group(1)))
    ps = [p for p in ps if re.search(r"-p\d+\.md$", p)]
    if not ps: return None
    nums = [int(re.search(r"-p(\d+)\.md$", p).group(1)) for p in ps]
    if nums != list(range(1, len(ps) + 1)): return f"refused: the pieces are {nums}, not 1–{len(ps)}"
    texts = [open(p, encoding="utf-8").read().strip("\n") for p in ps]
    lines = sum(1 for t in texts for l in t.split("\n") if l.startswith("- $$$"))
    head = (f"# Return: {os.path.basename(path)}\n\n`[{note.replace('`', '«')}; joined by tools/dowse-file-returns.py from the "
            f"reader's {len(ps)} piece(s), written by it with Write: {', '.join(os.path.basename(p) for p in ps)}]`\n\n")
    with open(path, "x", encoding="utf-8") as fh:
        fh.write(head + "\n\n".join(texts) + "\n")
    return f"joined {len(ps)} piece(s), {lines} lines"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("agents"); ap.add_argument("--note", default="Filed by Ezri")
    # --quiet (2026-11-10, Miles: a table rebuilt from many runs printed a line for every part, and a redirect to a log
    # raises an approval box): the «already filed» lines left out, their count printed at the end; every part joined,
    # filed or refused still printed
    ap.add_argument("--quiet", action="store_true", help="print only the parts joined, filed or refused, and a count of those already filed")
    a = ap.parse_args()
    already = 0
    for l in open(a.agents, encoding="utf-8"):
        if not l.strip() or l.startswith("#"): continue
        parts = l.rstrip("\n").split("\t")
        aid, dest = parts[0], parts[1]; note = parts[2] if len(parts) > 2 else a.note
        path = os.path.join(G, dest.removeprefix("geniza/"))
        if os.path.exists(path):
            already += 1
            if not a.quiet: print(f"{dest}: already filed")
            continue
        j = join_pieces(path, f"{a.note}; {parts[2]}" if len(parts) > 2 else a.note)
        if j is not None:
            print(f"{dest}: {j}"); continue
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "file-return.py"), "--note", note, f"agent:{aid}={dest}"], capture_output=True, text=True)
        out = (r.stdout + r.stderr).strip().split("\n")
        print(f"{dest}: {out[-1][:200] if out else '(no output)'}")
    if a.quiet: print(f"{already} already filed")
    register_pending(a.agents)

# FILING OPENS THE DRESS (2026-11-30; the editor, on three readers' runs found filed and never dressed: he asked how to make sure this does not happen again, given how big the dresses are, then he said yes to both points): a readers' run filed here is written to
# dowse/chains/PENDING-DRESS.tsv, which tools/harvest-chain.py status shows and tools/dress-gaps.py (in every QUEUE tidy)
# reports until a harvest chain names the source at that tag (harvest-chain.py start takes the row out). Only a dowse
# folder's agents-<TAG>.tsv with a date tag and facts returns counts; a row already there, or a chain already naming the
# run, is left as it is.
def register_pending(agents):
    import datetime, json
    ap_ = os.path.abspath(agents)
    src, fn = os.path.basename(os.path.dirname(ap_)), os.path.basename(ap_)
    m = re.match(r"agents-(2026-\d\d-\d\d[a-z0-9]*)\.tsv$", fn)
    if not m or os.path.dirname(os.path.dirname(ap_)) != os.path.join(G, "dowse"): return
    tag = m.group(1)
    if re.search(r"probe|dedupe|undated|accuracy|page|recall|check", tag, re.I): return
    # a recall sample's second reading (`dowse-recall.py parts`, its tag the stage's plus «r»: 2026-11-25fr) is no run to
    # dress: its own recall-<TAG>.md marks it (2026-12-01, chain b85-89's twelve samples were written here as pending)
    if os.path.exists(os.path.join(os.path.dirname(ap_), f"recall-{tag}.md")): return
    if not any(f"facts-return-{tag}-" in l for l in open(ap_, encoding="utf-8") if not l.startswith("#")): return
    ch = os.path.join(G, "dowse", "chains")
    for f in glob.glob(os.path.join(ch, "*.json")):
        try: c = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        if isinstance(c, dict) and src in [s.split("@")[0] for s in c.get("sources", [])] and (c.get("tags") or {}).get(src, c.get("tag")) == tag:
            print(f"dress: the chain {c.get('name')} names {src} @{tag} already"); return
    p = os.path.join(ch, "PENDING-DRESS.tsv")
    have = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    if f"\n{src}\t{tag}\t" in "\n" + have:
        print(f"dress: {src} @{tag} pending already in dowse/chains/PENDING-DRESS.tsv"); return
    os.makedirs(ch, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        if not have:
            fh.write("# PENDING DRESS: readers' runs filed and no harvest chain yet (tools/dowse-file-returns.py writes a row at each "
                     "filing; tools/harvest-chain.py start takes it out; tools/dress-gaps.py reports what stands). Ezri, 2026-11-30.\n"
                     "source\ttag\tfiled\tagents\n")
        fh.write(f"{src}\t{tag}\t{datetime.datetime.now():%Y-%m-%d %H:%M}\t{os.path.relpath(ap_, ROOT)}\n")
    print(f"dress: {src} @{tag} PENDING: start its harvest chain (dowse/chains/PENDING-DRESS.tsv)")

if __name__ == "__main__":
    main()
