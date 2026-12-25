#!/usr/bin/env python3
r"""rebuild-bios.py — the finished biographies of a release renewed in one go, in the one right order, each step checked.

    python3 tools/rebuild-bios.py TAG --archive DIR [--people a,b] [--jobs N]                    steps 1 to 6
    python3 tools/rebuild-bios.py TAG --pdfs VERSION --archive DIR [--people a,b] [--jobs N]     step 7
    [--links-deferred "WORDS"]   with --pdfs: a reference without a link is printed with these words, not refused

WHY. The labels tool writes the text anew from the reading copy, so whatever was put in after it is lost unless it is put in again,
in order. On 2026-12-24 the steps were run by hand from six scratch scripts; the editor. What each step is for: the smelt runbook.

THE STEPS, for every person with smelt/<stem>/S4-LABELLED-<TAG>.md:
  1. the archive: views, labelled copies, label tables, labelled profiles, gists into DIR/before-<TAG>-<time>.tgz (create-only);
  2. biblio-graft.py --anew: the works list made again from the frozen profile and grafted with today's joins; those of the printed indexes too (works-indexes.py --write first, where a new judgement came in);
  3. fact-labels.py --keep-labels: references, links and source lists anew; the letters of the release stay;
  4. THE PROOF: outside the citations and the list of works no word may differ from the archive; a person who differs is shown. The
     run stops there, unless --proof-read says that the differences were looked at (then: --from 5);
  5. authors-in-sentences.py --write, then again dry: it must find nothing to change;
  6. wikip-heads.py --write; then no link may hold an unfilled pattern («{year}», «%7B», «%3C»);
  7. (--pdfs) prosopography-pdf.py, the old PDFs of the version kept in DIR first; the longest biographies start first.
Several people side by side, half the cores by default (--jobs). Beside a name search it may run (other files); never beside a harvest.
Needs python3.14 for the PDFs (pypdf). Ezri, 2026-12-24."""
import argparse, concurrent.futures as cf, glob, importlib.util, os, re, subprocess, sys, tarfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
TOOLS = os.path.join(ROOT, "tools")
KEPT = r"(S4-VIEW|S4-LABELLED|LABELS|LABELS-UNRESOLVED|PROFILE-LABELLED|S4-GIST|S4-GIST-VIEW)"
CITE = re.compile(r"\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\]")


def say(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def tool(name, *args, py="python3"):
    r = subprocess.run([py, os.path.join(TOOLS, name), *args], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def must(name, *args):
    say(name, *[a for a in args if len(a) < 60])
    rc, out = tool(name, *args)
    print("\n".join("    " + l[:200] for l in out.split("\n")[-9:]), flush=True)
    if rc: sys.exit(f"STOPPED: {name} ended with {rc}; nothing after it was run")
    return out


def side_by_side(fn, people, jobs):
    bad = []
    with cf.ThreadPoolExecutor(jobs) as ex:
        for i, f in enumerate(cf.as_completed([ex.submit(fn, s) for s in people]), 1):
            st, rc, out = f.result()
            if rc: bad.append((st, out[-300:]))
            if i % 25 == 0: say(i, "of", len(people))
    for b in bad: print("    FAILED", *b)
    if bad: sys.exit(f"STOPPED: {len(bad)} people failed")


def prose(t):
    """a labelled biography without its citations, its list of works and its source list: what a rebuild may not change"""
    t = re.sub(r"</?sub>", "", t.split("\n## Referencoj")[0])
    m = re.search(r"^#+ Verkoj laŭ la fontoj.*$", t, re.M)
    if m:
        n = re.compile(r"^#", re.M).search(t, m.end()); t = t[:m.start()] + (t[n.start():] if n else "")
    return [re.sub(r"\s+", " ", CITE.sub("", l)).strip() for l in t.split("\n")]


def without_names(lines, names):
    """the same lines without the authors' names that authors-in-sentences.py puts in: an archive may hold them already"""
    t = "\n".join(lines); here = sorted((n for n in names if n in t), key=len, reverse=True)
    if not here: return lines
    alt = "|".join(map(re.escape, here))
    t = re.sub(rf"(?:{alt}) en (?=\*)", "", t); t = re.sub(rf" \((?:verŝajne )?(?:{alt})\)", "", t)
    return re.sub(rf", verŝajne (?:{alt})(?=\))", "", t).split("\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tag"); ap.add_argument("--archive", required=True); ap.add_argument("--people"); ap.add_argument("--pdfs")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2)); ap.add_argument("--links-deferred")
    ap.add_argument("--proof-read", action="store_true"); ap.add_argument("--from", dest="start", type=int, default=1, choices=range(1, 7))
    a = ap.parse_args(); T = a.tag; os.makedirs(a.archive, exist_ok=True); arc_dir = os.path.abspath(a.archive); os.chdir(G)
    P = sorted(p.split(os.sep)[-2] for p in glob.glob(f"smelt/*/S4-LABELLED-{T}.md"))
    if a.people:
        want = a.people.split(","); gone = set(want) - set(P)
        if gone: sys.exit(f"no labelled biography: {', '.join(sorted(gone))}")
        P = want
    who = ["--people", ",".join(P)] if a.people else []
    if a.pdfs:
        old = [p for s in P for p in glob.glob(f"prosopografio-pdf/prosopografio-v{a.pdfs}-biografio-{s}.pdf")]
        if old:
            arc = os.path.join(arc_dir, f"pdfs-{a.pdfs}-{time.strftime('%Y-%m-%d-%H%M%S')}.tar")
            with tarfile.open(arc, "x") as tf: [tf.add(p) for p in old]
            say(len(old), "old PDFs kept in", arc)
        more = ["--links-deferred", a.links_deferred] if a.links_deferred else []
        P.sort(key=lambda s: -os.path.getsize(f"smelt/{s}/S4-LABELLED-{T}.md"))
        side_by_side(lambda s: (s, *tool("prosopography-pdf.py", "bio", T, s, "--version", a.pdfs, "--replace", *more, py="python3.14")), P, a.jobs)
        say(len(P), "PDFs made"); return
    if a.start == 1:
        arc = os.path.join(arc_dir, f"before-{T}-{time.strftime('%Y-%m-%d-%H%M%S')}.tgz")
        with tarfile.open(arc, "x:gz") as tf:
            for s in P:
                for f in sorted(glob.glob(f"smelt/{s}/*-{T}*")):
                    if re.fullmatch(KEPT + "-" + re.escape(T) + r"\.(md|tsv)", os.path.basename(f)): tf.add(f)
        say("archive", arc)
    else:
        arcs = sorted(glob.glob(os.path.join(arc_dir, f"before-{T}-*.tgz")))
        if not arcs: sys.exit("no archive of an earlier step 1 in --archive")
        arc = arcs[-1]; say("archive of the run being continued", arc)
    if a.start <= 2: must("biblio-graft.py", T, *who, "--anew", "--write", "--backup", arc)   # --anew (2026-12-25): a list grafted once is else left as it stands
    if a.start <= 3:
        say("fact-labels.py --keep-labels,", len(P), "people,", a.jobs, "side by side")
        side_by_side(lambda s: (s, *tool("fact-labels.py", s, T, "--keep-labels")), P, a.jobs)
    if a.start <= 4:
        diff = 0; sp = importlib.util.spec_from_file_location("ais", os.path.join(TOOLS, "authors-in-sentences.py"))
        ais = importlib.util.module_from_spec(sp); sp.loader.exec_module(ais); names = {v[0] for v in ais.authors()[0].values()}
        with tarfile.open(arc) as tf:
            for mb in tf.getmembers():
                if os.path.basename(mb.name) != f"S4-LABELLED-{T}.md" or mb.name.split("/")[1] not in P: continue
                # the names an earlier rebuild put in come back only at step 5: they are taken out of both before comparing
                x, y = (without_names(prose(t), names) for t in (tf.extractfile(mb).read().decode("utf-8"), open(mb.name, encoding="utf-8").read()))
                if x != y:
                    diff += 1; d = [(u[:140], v[:140]) for u, v in zip(x, y) if u != v][:2]
                    print("    PROSE DIFFERS", mb.name.split("/")[1], f"{len(x)} → {len(y)} lines", d)
        say("the proof:", len(P) - diff, "people with every word as it was,", diff, "to look at")
        if diff and not a.proof_read:
            sys.exit("STOPPED for the differences to be read: where they are harmless, --from 5, or put the archive back")
    if a.start <= 5:
        must("authors-in-sentences.py", T, *who, "--write"); out = must("authors-in-sentences.py", T, *who)
        if not re.search(r"\b0 changes", out): sys.exit("STOPPED: a second run of the names would change something")
    must("wikip-heads.py", T, *who, "--write", "--backup", arc)
    holes = [(s, u) for s in P for u in re.findall(r"<(https?://[^>\s]*(?:%7B|%7D|%3C|%3E|\{|\})[^>\s]*)>", open(f"smelt/{s}/S4-LABELLED-{T}.md", encoding="utf-8").read())]
    say("links with an unfilled pattern:", len(holes), sorted({u for _, u in holes})[:5])
    if holes: sys.exit(1)
    say("done; read a sample, then --pdfs VERSION")


if __name__ == "__main__": main()
