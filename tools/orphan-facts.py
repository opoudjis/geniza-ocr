#!/usr/bin/env python3
"""orphan-facts — the failsafe: no «$$$» fact line may sit anywhere in the venture without reaching the profiles.

The editor, 2026-12-18 13:2x.

The harvest (tools/harvest-facts.py) reads ONLY geniza/profiles/by-source/*.md. A fact line («- $$$ NAME $$$ …») written
anywhere else (a hand dowse in a notes file, a web-search return, a scout read, a scratch file) never reaches a profile
unless it is copied into a by-source file. This tool walks the whole carney tree (not sources/, not .git), finds every
fact line, and checks whether its person and fact text stand in some by-source file. Each file with lines not found is
classed:

  HARVESTED  profiles/by-source/*.md: these ARE the harvest's input.
  DERIVED    views the tools write from the harvest (profiles/*.md, smelt/*/PROFILE-*, S3/S4 inputs and returns,
             prosopography PDFs' sources, labels): their lines come from by-source; a mismatch there is a stale view.
  PENDING    returns that a tool folds into by-source (dowse facts-return-*, accuracy/fix returns, smelt FIX-RETURN-*,
             ourdocs returns): their lines are waiting for an --apply or a reassembly.
  UNROUTED   everything else. THESE ARE THE ALARM: a fact line no tool will ever carry into a profile.

An UNROUTED file is cleared only by (a) copying its lines into a by-source file (a «-hand-lines-‹date›.md» file, as the
2026-11 hand-line files were), or (b) a row in geniza/ORPHAN-FACTS-ACK.tsv («path TAB the editor's ruling, dated»).

  tools/orphan-facts.py                      report to stdout; exit 1 if any UNROUTED file has orphan lines
  tools/orphan-facts.py --write REPORT.md    also write the report
  tools/orphan-facts.py --quiet              only the exit status and one summary line (for harvest-facts.py --check)
"""
import os, re, sys, unicodedata, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # no local path: the tool goes public
GEN = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
BYSRC = os.path.join(GEN, "profiles", "by-source")
ACK = os.path.join(GEN, "ORPHAN-FACTS-ACK.tsv")
FACT = re.compile(r"^\s*-\s*\$\$\$ (.+?) \$\$\$\s*(.*)$")
# a brief's format line («- $$$ … $$$ …») is no fact (2026-12-18 rerun: 131 redowse briefs)
PLACEHOLDER = {"…", "...", "NOMO", "NAME", "SURNAME", "NOMO DE LA PERSONO"}
SKIP_DIRS = {".git", "node_modules", "sources", "__pycache__", ".claude"}

DERIVED = [r"/profiles/[^/]+\.md$", r"/smelt/[^/]+/(PROFILE|S3|S4|LABELS|GIST|SINGLES)", r"/smelt/[^/]+/.*-VIEW-",
           r"/prosopografio", r"/labels/", r"/smelt/ourdocs/.*INPUT", r"/dowse/[^/]+/record", r"/dowse/[^/]+/context-input",
           r"/dowse/[^/]+/accuracy-sample", r"/dowse/[^/]+/.*-brief", r"/smelt/FIX-BRIEF-", r"/smelt/[^/]+/S5-",
           r"/dowse/[^/]+/dedupe-", r"/dowse/[^/]+/undated-", r"/dowse/[^/]+/kind-", r"/bingo-card/.*PEOPLE-LINES",
           # a blind 40's brief quotes profile lines for its judge (2026-12-22, Ezri: Garak's INITIALS-BLIND and HELD-BLIND):
           r"/dowse/[^/]+/[^/]*BLIND[^/]*/BRIEF\.md$",
           # and a hand reading's brief in parts, the same quoting (2026-12-22, Ezri: Garak's YEARBOOK-CIRCLE-READING):
           r"/dowse/[^/]+/[^/]*READING[^/]*/BRIEF-p\d+\.md$",
           r"/smelt/[^/]+/.*BRIEF", r"/dowse/[^/]+/MEMBERS-REVIEW", r"/dowse/[^/]+/facts-input",
           # the tools' working inputs and views, written from the by-source files or from returns (2026-12-18 census):
           r"/dowse/[^/]+/align-input", r"/dowse/[^/]+/held-input", r"/dowse/[^/]+/accuracy-changed", r"/profiles/samples/",
           r"/dowse/event-kinds-round", r"/smelt/[^/]+/THROUGHLINES-", r"/smelt/[^/]+/SAMNOMULOJ-", r"/smelt/_t1-trial/",
           r"/smelt/[^/]+/[A-Z-]+-20\d\d-\d\d-\d\d",
           # format examples in briefs and on the site's key page (2026-12-18 rerun):
           r"/SCOUT-BRIEF-TEMPLATE", r"/smelt/OURDOCS-BRIEF-", r"/genizo/pages/sxlosilo\.md$",
           # tools/death-dates.py's proposals, applied to the by-source lines 2026-11-09 (redated, so their keys differ):
           r"/profiles/build/DEATH-DATES-"]
PENDING = [r"/dowse/[^/]+/facts-return", r"/dowse/[^/]+/accuracy-return", r"/dowse/[^/]+/.*-return", r"/smelt/FIX-RETURN-",
           r"/smelt/ourdocs/OURDOCS-RETURN", r"/smelt/[^/]+/.*RETURN", r"/dowse/[^/]+/.*RETURN"]


def fold(s):
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").lower()).strip()


def key(name, rest):
    """(NAME, the fact) — the fact is the field after the date and the {kind}, whatever the format's age."""
    f = [x.strip() for x in rest.split(" · ")]
    f = [x for x in f if x and not x.startswith("**") and not x.startswith("{")]
    fact = f[0] if f else rest
    fact = re.sub(r"^\*\*\([^)]*\)\*\*\s*", "", fact)
    return fold(name.split("(")[0]), fold(fact)[:120]


def classify(path):
    if path.startswith(BYSRC + "/"):
        return "HARVESTED"
    p = path.replace(ROOT, "")
    if any(re.search(r, p) for r in PENDING):
        return "PENDING"
    if any(re.search(r, p) for r in DERIVED):
        return "DERIVED"
    return "UNROUTED"


def walk():
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith("web-20")]
        for f in files:
            if f.endswith((".md", ".txt", ".tsv")):
                yield os.path.join(d, f)


def main():
    quiet = "--quiet" in sys.argv
    write = sys.argv[sys.argv.index("--write") + 1] if "--write" in sys.argv else None
    known = set(); per = {}
    for path in walk():
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                lines = [m for m in (FACT.match(l) for l in fh) if m and m.group(1).strip() not in PLACEHOLDER]
        except OSError:
            continue
        if not lines:
            continue
        cls = classify(path)
        keys = [key(m.group(1), m.group(2)) for m in lines]
        if cls == "HARVESTED":
            known.update(keys)
        per[path] = (cls, keys)
    ack = {}
    if os.path.exists(ACK):
        for l in open(ACK, encoding="utf-8"):
            if l.strip() and not l.startswith("#"):
                p, _, why = l.rstrip("\n").partition("\t")
                ack[os.path.join(ROOT, p) if not p.startswith("/") else p] = why
    rows = []; tally = collections.Counter(); alarm = 0
    for path, (cls, keys) in sorted(per.items()):
        if cls == "HARVESTED":
            continue
        orphan = sum(1 for k in keys if k not in known)
        if not orphan:
            continue
        status = cls
        if cls == "UNROUTED" and path in ack:
            status = "UNROUTED-ACK"
        tally[status] += 1
        if status == "UNROUTED":
            alarm += 1
        rows.append((status, orphan, len(keys), path.replace(ROOT + "/", "")))
    summary = (f"orphan-facts: {alarm} UNROUTED file(s) hold fact lines found in no by-source file"
               f" ({tally['UNROUTED-ACK']} acknowledged; {tally['PENDING']} pending returns; {tally['DERIVED']} derived views with stale lines)")
    out = ["# Fact lines that reach no profile (tools/orphan-facts.py)", "", summary, "",
           "| Class | Lines not in by-source | Fact lines | File |", "|---|---|---|---|"]
    order = {"UNROUTED": 0, "UNROUTED-ACK": 1, "PENDING": 2, "DERIVED": 3}
    for st, o, n, p in sorted(rows, key=lambda r: (order[r[0]], -r[1])):
        out.append(f"| {st} | {o} | {n} | `{p}` |")
    if write:
        open(write, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(summary if quiet else "\n".join(out))
    sys.exit(1 if alarm else 0)


if __name__ == "__main__":
    main()
