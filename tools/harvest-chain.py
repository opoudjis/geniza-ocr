#!/usr/bin/env python3
"""The harvest chain: everything after a dowse's readers, for one or more sources at once, as one chained command with a
record of where it stands (2026-10-28; the editor: the harvest chained and sequenced as the dowse is, up to the
assembly, over more than one dowse pass, so that nothing is left half done for the editor to remember).

    tools/harvest-chain.py start NAME TAG SOURCE… [--at STAGE] [--picard]
    tools/harvest-chain.py next NAME [--run RUN_ID] [--picard]
    tools/harvest-chain.py status

ONE HARVEST A CHAIN (2026-12-01; the editor):
only the last stage harvests; each «the harvest» below before it is a check of each source's facts file alone
(`harvest-facts.py --check --quiet --only-source SRC`, nothing written), the harvest's followers left to the last.
`start --stage-harvests` keeps a harvest at every stage's end.

The stages, each for every source of the chain, the harvest once at a stage's end (never once a source):
  assemble       each source `dowse-facts-assemble.py SRC --after-readers TAG --until 8b`; the fold (the names
                 ungarbled, the dress runbook's 10e: scored over every facts file, the folds at +1 into the chain's
                 sources, those reassembled; `start --no-fold` without); the harvest (one harvest a
                 chain: the check, then every source's 9c); each source's
                 dedupe brief. → WAIT go: the dedupe, one workflow for all (dowse/chains/NAME-dedupe.json).
  dedupe         after its run (`next --run`): each `--after-dedupe TAG RUN --no-harvest` (the rows, reassembly, the
                 undated list and brief, the accuracy sample and brief); the harvest. → WAIT go: the undated pass and the
                 accuracy check, one workflow (NAME-undated.json).
  undated        after its run: each `--after-undated TAG RUN` (filed, the dates dry-run), `dowse-undated-check.py`.
                 → WAIT Ezri: the checks and the accuracy returns read; the dates written (`dowse-undated.py apply
                 … --write`), step 12's rows in DECISIONS.tsv; then `next`.
  written        each `--after-undated-written TAG --no-harvest` (the page look's brief); the harvest. → WAIT go: the
                 page look, one workflow (NAME-page.json); if no source has a page look, straight on to «done».
  page           after its run: each `--after-undated TAGp RUN`, the check. → WAIT Ezri: the page look's dates written.
  page-written   each `--after-undated-written TAGp --no-harvest`; the vision requests the passes named
                 (`vision-requests-collect.py`); the harvest. → done.
A source given as SOURCE@TAG keeps its own tag (its readers' run of an earlier day, agents-TAG.tsv) in every stage; the
others take the chain's. A source already assembled to 8b at its tag (its after-readers-TAG.log) is reassembled (7e)
instead, on today's tools (2026-11-01; the editor, after the books' chain stopped on the prose books' and the
Poŝkalendaro's own tags).
--at STAGE starts a chain at a later stage, for sources already part-way (their earlier steps done by hand). --picard: the
run has its journal in the second settings folder. The record: dowse/chains/NAME.json and NAME.log;
`status` writes dowse/chains/STATUS.md, every chain's stage and what it waits on, which the QUEUE's «STARTED, NOT
FINISHED» list points to. Nothing is launched by this tool: a legilo stage stops for the editor's ruling. Ezri."""
import glob, argparse, datetime, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
T = os.path.join(ROOT, "tools")
CH = os.path.join(G, "dowse", "chains")
ASM = os.path.join(T, "dowse-facts-assemble.py")
STAGES = ["assemble", "dedupe", "undated", "written", "page", "page-written", "done"]
WAITS = {"assemble": "go: the dedupe (one workflow, {name}-dedupe.json)",
         "dedupe": "go: the undated pass and the accuracy check (one workflow, {name}-undated.json)",
         "undated": "Ezri: the undated checks and accuracy returns read, the dates written, step 12; then next",
         "written": "go: the page look (one workflow, {name}-page.json)",
         "page": "Ezri: the page look's checks read, its dates written (dowse-undated.py apply SOURCE TAGp[-N] --write); then next",
         "page-written": "", "done": ""}

DRY = False   # --dry-run: each command printed, nothing run, nothing written
def path(name, ext): return os.path.join(CH, f"{name}.{ext}")
def load(name): return json.load(open(path(name, "json"), encoding="utf-8"))
def save(c):
    if DRY: return
    tmp = path(c["name"], "json") + ".tmp"
    json.dump(c, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, path(c["name"], "json"))

def log(c, msg):
    if not DRY:
        with open(path(c["name"], "log"), "a", encoding="utf-8") as fh: fh.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    print(msg)

def run(c, label, args, picard=False, ok_codes=(0,)):
    if DRY:
        print(f"would run  {label}: {'CLAUDE_CONFIG_DIR=~/.claude-second ' if picard else ''}{' '.join(os.path.relpath(x, ROOT) if x.startswith(ROOT) else x for x in args)}")
        return ""
    env = dict(os.environ)
    if picard: env["CLAUDE_CONFIG_DIR"] = os.path.expanduser("~/.claude-second")
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True, env=env)
    out = p.stdout + p.stderr
    with open(path(c["name"], "log"), "a", encoding="utf-8") as fh: fh.write(f"\n## {label}\n$ {' '.join(args)}\n{out}\n")
    last = (out.strip().split("\n") or [""])[-1][:180]
    if p.returncode not in ok_codes:
        log(c, f"STOP {label}: {last}"); c["waits"] = f"Ezri: {label} failed, see {os.path.relpath(path(c['name'], 'log'), ROOT)}"
        save(c); sys.exit(1)
    log(c, f"ok  {label}: {last}")
    return out

def par(c, jobs, picard=False):
    """THE SOURCES SIDE BY SIDE (2026-11-11; the editor): JOBS, a
    list of (label, args), run at once on half the cores (the venture's shared-cores default), each a per-source step that
    writes only its own source's folder (the after-readers steps to 8b, the dedupe brief, the after-dedupe and
    after-undated steps with --no-harvest); the harvest is never one of them. Each output goes to the chain's log whole,
    in the jobs' order; any failure stops the chain after all have ended, naming the first."""
    if DRY or len(jobs) < 2:
        return [run(c, l, a, picard) for l, a in jobs]
    import concurrent.futures
    env = dict(os.environ)
    if picard: env["CLAUDE_CONFIG_DIR"] = os.path.expanduser("~/.claude-second")
    def one(j):
        p_ = subprocess.run([sys.executable] + j[1], capture_output=True, text=True, env=env)
        return p_.returncode, p_.stdout + p_.stderr
    # a quarter of the cores, not half (2026-11-11 15:2x: the session crashed with nine assemblers at once, each loading
    # the whole corpus; four at a time on 18 cores)
    n = max(1, (os.cpu_count() or 4) // 4)
    with concurrent.futures.ThreadPoolExecutor(n) as ex:
        res = list(ex.map(one, jobs))
    bad, outs = None, []
    for (label, args), (code, out) in zip(jobs, res):
        with open(path(c["name"], "log"), "a", encoding="utf-8") as fh: fh.write(f"\n## {label}\n$ {' '.join(args)}\n{out}\n")
        last = (out.strip().split("\n") or [""])[-1][:180]
        if code != 0:
            log(c, f"STOP {label}: {last}"); bad = bad or label
        else: log(c, f"ok  {label}: {last}")
        outs.append(out)
    if bad:
        c["waits"] = f"Ezri: {bad} failed (and any other STOP above), see {os.path.relpath(path(c['name'], 'log'), ROOT)}"
        save(c); sys.exit(1)
    return outs

GO = ""        # next --harvest-go "WORDS": the editor's words for the real harvest
NOHV = False   # next --no-harvest: the stage's harvest left to another chain's, one harvest for both (2026-10-28)
# ONE HARVEST A CHAIN (2026-12-01; the editor, harvests are expensive and keep the other tools from running, to Ezri's question «The chain's design», then he told Ezri to go ahead and build it): a batch's chain harvested
# four times (assemble, dedupe, written, finish), about 13 minutes each with every other tool held off. The legiloj between
# read the sources' facts files and pages, never the profiles, and the dedupe, undated and page-look briefs are built from
# the facts files; so only the last stage harvests, and its missing-facts report still compares with the profiles before
# the batch. A stage before it checks each source's facts file instead (`harvest-facts.py --check --quiet --only-source`:
# the format scan, nothing written), and the harvest's followers wait for the one harvest. A chain started with
# --stage-harvests keeps the old way.
def one_harvest(c): return not c.get("stage_harvests")

def check(c):
    """A stage's check in place of its harvest: each source's facts file scanned alone, side by side; nothing written."""
    jobs = [(f"{s}: the check (no harvest: one harvest a chain, at its end)",
             [os.path.join(T, "harvest-facts.py"), "--check", "--quiet", "--only-source", s])
            for s in c["sources"] if has(os.path.join(G, "profiles", "by-source", f"{s}-dowse.md"))]
    par(c, jobs)
    log(c, f"the harvest: left to the chain's last stage (one harvest a chain); {len(jobs)} sources checked")
    c.setdefault("harvests", []).append(f"{datetime.datetime.now():%Y-%m-%d %H:%M} {c['stage']}: no harvest (one a chain), {len(jobs)} sources checked")

def harvest(c, final=False):
    """The stage's one harvest, and what follows every harvest (the dowsed list, the items' online locations, the sigla
    page), as the after-modes run them. Under one harvest a chain, only the last stage's (final) harvests; the others check."""
    if one_harvest(c) and not final:
        return check(c)
    if NOHV:
        log(c, "the harvest: left to another chain's (next --no-harvest)")
        c.setdefault("harvests", []).append(f"{datetime.datetime.now():%Y-%m-%d %H:%M} {c['stage']}: left to another chain's harvest"); return
    # NO HARVEST WITHOUT THE EDITOR'S WORD (2026-12-24, 18:43: `next` after the page look went on into the real harvest by itself; it was
    # stopped before a profile was written): the last stage stops here until it is given his words
    if not GO and not DRY:
        c["waits"] = "THE EDITOR'S WORD for the harvest: next NAME --harvest-go \"his words\"; or next NAME --no-harvest, the harvest left to another run"
        save(c); sys.exit(f"stopped before the harvest: {c['waits']}")
    log(c, f"the harvest, on the editor's word: {GO}")
    # no separate check first (2026-11-06; the editor): the harvest scans as --check does and
    # refuses to write on a format error
    out = run(c, "the harvest", [os.path.join(T, "harvest-facts.py"), "--quiet"])
    # THE MISSING-FACTS REPORT KEPT (2026-11-27, Miles; the editor): each
    # harvest's report compares with the profiles just before it, so the next harvest's overwrote the list; a dated copy
    # of every one, create-only, beside it
    mf = os.path.join(G, "profiles", "build", "MISSING-FACTS-LATEST.md")
    if not DRY and os.path.exists(mf):
        import shutil
        keep = os.path.join(G, "profiles", "build", f"MISSING-FACTS-{datetime.datetime.now():%Y-%m-%d-%H%M}-{c['name']}.md")
        if not os.path.exists(keep): shutil.copy2(mf, keep); log(c, f"the missing-facts report kept: {os.path.relpath(keep, ROOT)}")
    run(c, "the dowsed list", [os.path.join(T, "dowse-done.py")])
    run(c, "the fold candidates", [os.path.join(T, "name-fold-candidates.py"), "--write"])
    run(c, "the same acts: the candidate disputes", [os.path.join(T, "same_act.py"), "--write"])
    run(c, "the parts by place, the recall in both directions", [os.path.join(T, "dowse-place-check.py"), "--write"])
    run(c, "the items' online locations", [os.path.join(T, "online-locations.py"), "--again"], ok_codes=(0, 1))
    run(c, "the sigla page", [os.path.join(T, "sigla-propose.py"), "--page", os.path.join(ROOT, "published", "genizo", "pages", "siglaro.md")], ok_codes=(0, 1))
    miss = next((l for l in out.split("\n") if l.startswith("missing-facts report")), "")
    c.setdefault("harvests", []).append(f"{datetime.datetime.now():%Y-%m-%d %H:%M} {c['stage']}: {miss[:120]}")

def pool(c, kind, files, extra=()):
    """One workflow's arguments for every source's readers of a kind: dowse/chains/NAME-KIND.json; -> its path or None.
    EXTRA: readers already made (the pooled parts of `pool_lines()`), put first."""
    readers = list(extra)
    for f in files:
        if os.path.exists(f): readers += json.load(open(f, encoding="utf-8")).get("readers", [])
    p = path(f"{c['name']}-{kind}", "json")
    if DRY:
        print(f"would pool the {kind} legiloj of {', '.join(os.path.relpath(f, G) for f in files)} → {os.path.relpath(p, ROOT)}"); return p
    if not readers: return None
    if os.path.exists(p): sys.exit(f"refusing: {os.path.relpath(p, ROOT)} exists")
    json.dump({"readers": readers}, open(p, "x", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(c, f"pooled {len(readers)} legiloj → {os.path.relpath(p, ROOT)}")
    return p

def D(src): return os.path.join(G, "dowse", src)


def stale_stage_log(c, s, logname):
    """A STAGE LOG OLDER THAN THE RETURNS IT SHOULD COVER (the dowse runbook's build debt of 2026-12-09 20:4x, Miles: a
    first batch's stage logs under the same tag made the chain take dedupe, the undated pass and the page look as done for
    the second batch, whose returns then passed to the harvest unchecked; built 2026-12-17, Miles, the editor to the
    debt review's step 3, DO17): where the source's facts returns of the tag include one newer than the log, the log is the
    earlier batch's, and the chain STOPS (state saved), naming the log, instead of keeping it. The runbook's hand step
    (move the first batch's logs, dedupe, undated, workflow and review files aside) then lets it run. Returns nothing."""
    lp = os.path.join(D(s), logname)
    if DRY or not os.path.exists(lp): return
    # the returns by the time each was MADE (st_birthtime, macOS), not last changed: a return mended in place after its
    # stage (dowse-6b-mend.py) is no new batch
    made = lambda f: getattr(os.stat(f), "st_birthtime", os.path.getmtime(f))
    newer = [f for f in glob.glob(os.path.join(D(s), f"facts-return-{tg(c, s)}-*.md")) if made(f) > os.path.getmtime(lp)]
    if newer:
        log(c, f"STOP {s}: {logname} is older than {len(newer)} of the tag's returns (e.g. {os.path.basename(sorted(newer)[0])}): "
               f"an earlier batch's stage, not this one's; move that batch's stage files aside (the dowse runbook, «And the chain's "
               f"later stages are skipped») and run `next` again")
        save(c); sys.exit(1)
def has(p): return DRY or os.path.exists(p)   # a dry run shows every source's every step
def tg(c, s): return c.get("tags", {}).get(s, c["tag"])   # a SOURCE@TAG's own tag, else the chain's

# THE UNDATED PASS AND THE PAGE LOOK POOLED ACROSS THE CHAIN'S SOURCES (2026-12-20, Ezri, build debt DR1 (d); the dress
# runbook's «Not built yet»: the chain's undated and page stages used each source's own parts, so a chain of many small
# sources paid a legilo's fixed cost, about 100k tokens, once a source; the editor, asked for item (d) to be built at
# once). OPT-IN, `start --pool-undated`: the lines each source's own prep wrote (undated-input-TAG[-k].tsv, and TAGp for
# the page look) are pooled by `dowse-undated.py pool TAG --out TAG-pool --sources …` into parts of at most POOL_MAX lines,
# whatever their source (dowse/_pooled/), one reader a part; the accuracy readers stay one a source. After the run, the
# pooled returns are filed and each source's lines are applied as a dry run part by part (`apply SOURCE TAG-pool-N --input
# … --return …`) into the source's own after-undated-TAG.log, the form the assembler's --after-undated writes, so the
# undated check, the «written» stage and --after-undated-written run as before. The dates are written by Ezri at the wait,
# `dowse-undated.py apply-pooled TAG-pool --write`, or part by part with --skip/--keep/--set.
DU = os.path.join(T, "dowse-undated.py")
POOLED = os.path.join(G, "dowse", "_pooled")
POOL_MAX = 60
def _n(p): return int(re.search(r"-(\d+)\.(?:md|tsv)$", p).group(1))

def pool_lines(c, sfx):
    """The pooled parts' readers for the undated pass (SFX «») or the page look (SFX «p»); records c["pools"][SFX or «-»]
    = {OUT: [sources]}. Parts already written for OUT (a chain run again after a stop) are reused, not pooled twice."""
    groups = {}
    for s in c["sources"]:
        t = tg(c, s) + sfx
        if DRY or glob.glob(os.path.join(D(s), f"undated-input-{glob.escape(t)}.tsv")) or \
           glob.glob(os.path.join(D(s), f"undated-input-{glob.escape(t)}-[0-9]*.tsv")):
            groups.setdefault(t, []).append(s)
    readers, pools = [], {}
    what = "the page look" if sfx else "the undated pass"
    for t, ss in groups.items():
        out = f"{t}-pool"; pools[out] = ss
        pat = os.path.join(POOLED, f"undated-brief-{glob.escape(out)}-[0-9]*.md")
        if glob.glob(pat): log(c, f"{what}: the pooled parts of {out} already written, reused")
        else:
            run(c, f"{what}: the lines of {len(ss)} source(s) pooled ({t} → {out}, at most {POOL_MAX} a legilo)",
                [DU, "pool", t, "--out", out, "--max", str(POOL_MAX), "--sources", ",".join(ss)] + (["--page"] if sfx else []))
        if DRY: continue
        readers += [{"label": f"geniza/dowse/_pooled/undated-return-{out}-{_n(bp)}.md",
                     "prompt": f"Legu la briefon ĉe {bp} kaj sekvu ĝin ĝis la fino."} for bp in sorted(glob.glob(pat), key=_n)]
    c.setdefault("pools", {})[sfx or "-"] = pools
    return readers

def pooled_after(c, rids, sfx, n_check):
    """After a pooled run: the pooled returns filed; each source's lines applied as a dry run, part by part, into its own
    after-undated-TAG[p].log (create-only; one there already is kept); the check of each. A part with no return stops."""
    pools = c.get("pools", {}).get(sfx or "-", {})
    if DRY:
        for out, ss in pools.items():
            print(f"would file dowse/_pooled/agents-RUN.tsv, then dry-run each of {', '.join(ss)} over the parts of {out} into its "
                  f"after-undated-‹tag›{sfx}.log, then the check (--n {n_check})")
        return
    for r_ in rids:
        ap_ = os.path.join(POOLED, f"agents-{r_}.tsv")
        if os.path.exists(ap_): run(c, f"the pooled returns filed ({r_})", [os.path.join(T, "dowse-file-returns.py"), ap_])
    import csv as _csv
    checks = []
    for out, ss in pools.items():
        per = {s: [] for s in ss}
        for ip in sorted(glob.glob(os.path.join(POOLED, f"undated-input-{glob.escape(out)}-[0-9]*.tsv")), key=_n):
            rp = os.path.join(POOLED, f"undated-return-{out}-{_n(ip)}.md")
            if not os.path.exists(rp):
                log(c, f"STOP: no return for the pooled part {out}-{_n(ip)} ({os.path.relpath(rp, ROOT)})")
                c["waits"] = f"Ezri: the pooled part {out}-{_n(ip)} has no return"; save(c); sys.exit(1)
            with open(ip, encoding="utf-8") as fh:
                inside = {r[0][:-len("-dowse.md")] for r in list(_csv.reader(fh, delimiter="\t"))[1:] if r}
            for s in ss:
                if s not in inside: continue
                part = f"{out}-{_n(ip)}"
                args = [DU, "apply", s, part, "--input", ip, "--return", rp]
                per[s].append((part, args, run(c, f"{s}: apply, a dry run ({part})", args)))
        for s, parts in per.items():
            lp = os.path.join(D(s), f"after-undated-{tg(c, s)}{sfx}.log")
            if os.path.exists(lp): log(c, f"--  {s}: {os.path.basename(lp)} exists, kept"); continue
            with open(lp, "x", encoding="utf-8") as fh:
                fh.write(f"## u0, the pooled {'page look' if sfx else 'undated pass'} (harvest-chain.py, chain {c['name']}, "
                         f"{datetime.datetime.now():%Y-%m-%d %H:%M}): this source's lines read in the parts of {out}; "
                         f"the dates are written by `dowse-undated.py apply-pooled {out} --write`, or part by part with "
                         f"`apply {s} PART --input … --return … --write`\n\n")
                for part, args, o in parts:
                    fh.write(f"## u3, apply, a dry run ({part})\n\n$ {' '.join(args)}\n\n{o}\n\n")
            checks.append(s)
    par(c, [(f"{s}: the {'page look' if sfx else 'undated'} check", [os.path.join(T, "dowse-undated-check.py"), s,
             f"{tg(c, s)}{sfx}", "--n", str(n_check)]) for s in checks])

def pooled_waits(c, sfx):
    outs = list(c.get("pools", {}).get(sfx or "-", {}))
    return (f"; POOLED: the dates written by `dowse-undated.py apply-pooled OUT --write` for {', '.join(outs)} (or part by "
            f"part, `apply SOURCE OUT-N --input dowse/_pooled/undated-input-OUT-N.tsv --return …-return-OUT-N.md --write "
            f"--skip/--keep/--set`)") if outs else ""

def page_pool(c):
    """The page look's workflow: the pooled parts under --pool-undated, else each source's own."""
    if c.get("pool_undated"): return pool(c, "page", [], extra=pool_lines(c, "p"))
    return pool(c, "page", [os.path.join(D(s), f"workflow-undated-{tg(c, s)}p.json") for s in c["sources"]])

# THE FOLD, A STEP OF THE CHAIN (2026-12-08, Miles; build debt r26, the dress runbook's 10e «Not built yet»: «the fold as a
# step of the assembler itself in every dress (now run by hand after assembly) and as a stage of the chain»): after the
# assembly, before the check and the dedupe briefs, so that the briefs and the harvest see the folded heads. The heads and
# the list names scored over every facts file (a fold's targets are every file's heads), the folds at +1 or more written as
# «legita» rename rows into the chain's own sources' configs only (`apply-scored --sources`; the editor's bar, 2026-10-29
# and -30, written without review; another source's folds left to the next pass over every file), and the sources that
# took rows reassembled. Its files tagged ‹chain›-fold; one already written is not written again (a chain run again after a
# stop, whose assemble stage reassembles every source anyway). `start --no-fold` leaves it out.
def fold(c):
    if c.get("no_fold"): log(c, "the fold: left out (start --no-fold)"); return
    t = f"{c['name']}-fold"
    UG = os.path.join(T, "name-ungarble.py")
    facts = sorted(glob.glob(os.path.join(G, "profiles", "by-source", "*-dowse.md")))
    def sc(kind): return os.path.join(G, "dowse", f"NAME-UNGARBLE-SCORES-{kind}-{t}.tsv")
    def fresh(p): return DRY or not os.path.exists(p)
    if fresh(sc("HEADS")): run(c, f"the fold: the heads scored over every facts file ({len(facts)})", [UG, "score", *facts, "--tag", t])
    if fresh(sc("LISTS")): run(c, "the fold: the list names scored", [UG, "score", *facts, "--lists", "--tag", t])
    def renames():
        n = {}
        for s in c["sources"]:
            p = os.path.join(D(s), "facts-config.json")
            n[s] = len(json.load(open(p, encoding="utf-8")).get("rename", [])) if os.path.exists(p) else 0
        return n
    before = {} if DRY else renames()
    if fresh(os.path.join(G, "dowse", f"NAME-UNGARBLE-APPLY-SCORED-{t}.md")):
        run(c, "the fold: the folds at +1 written, the chain's sources only", [UG, "apply-scored", sc("HEADS"), sc("LISTS"), "--min", "1",
                                                                                 "--tag", t, "--sources", ",".join(c["sources"]), "--write"])
    if DRY: return
    after = renames()
    took = [s for s in c["sources"] if after[s] > before.get(s, 0)]
    if took: par(c, [(f"{s}: reassembled with its folds", [ASM, s, "--replace"]) for s in took])
    log(c, f"the fold: {sum(after[s] - before.get(s, 0) for s in took)} «legita» rename rows in {len(took)} of the chain's sources"
           + (", reassembled" if took else "") + f" (dowse/NAME-UNGARBLE-APPLY-SCORED-{t}.md)")

def stage_assemble(c):
    """The assembler's own batch form (2026-10-23): each source to 8b, one `--from 9a` (the harvest and what follows it,
    and that source's dedupe brief), `--from 9c` for the others (their dedupe briefs and workflow files)."""
    first, rest = c["sources"][0], c["sources"][1:]
    again = set()   # reassembled at their own tag: their dedupe brief at that tag already written, and asked
    jobs = []
    for s in c["sources"]:
        # its after-readers logs at its tag, the plain one and any «-from-STEP» one of a run resumed by hand (2026-11-11:
        # a source stopped at 6b, fixed and taken on by hand `--from 6b --until 8b`)
        lps = glob.glob(os.path.join(D(s), f"after-readers-{tg(c, s)}.log")) + glob.glob(os.path.join(D(s), f"after-readers-{tg(c, s)}-from-*.log"))
        if any("\n## 7e, assemble" in "\n" + open(lp, encoding="utf-8").read() for lp in lps):   # to 8b already, at its own tag
            jobs.append((f"{s}: reassembled (7e; to 8b already at {tg(c, s)})", [ASM, s, "--replace"]))
            # its dedupe brief skipped only if it was written at that tag (2026-11-11: one resumed by hand had none)
            if os.path.exists(os.path.join(D(s), f"dedupe-brief-{tg(c, s)}.md")): again.add(s)
        else:
            jobs.append((f"{s}: assembled to 8b", [ASM, s, "--after-readers", tg(c, s), "--until", "8b"]))
    par(c, jobs)
    fold(c)
    if one_harvest(c):
        # no harvest here (one harvest a chain): every source checked, then every source's dedupe brief (9c), the first too
        check(c); rest = c["sources"]
    else:
        out = run(c, f"{first}: the harvest, for all (9a)", [ASM, first, "--after-readers", tg(c, first), "--from", "9a"])
        miss = next((l for l in out.split("\n") if "9b, the harvest" in l), "")
        c.setdefault("harvests", []).append(f"{datetime.datetime.now():%Y-%m-%d %H:%M} assemble: {miss[:120]}")
    jobs = []
    for s in rest:
        # (2026-11-01, books-2026-11-01r: the prose books' 9c at their own tag refused, its log there since the chain before)
        if s in again: log(c, f"{s}: the dedupe brief (9c) already written at {tg(c, s)}, its dedupe asked: skipped"); continue
        jobs.append((f"{s}: the dedupe brief (9c)", [ASM, s, "--after-readers", tg(c, s), "--from", "9c"]))
    par(c, jobs)
    # a redowse writes no dedupe brief here: the alignment (D6c step 10) comes first, by hand. A source whose 9c found no
    # pair («no pair left to ask») has no dedupe workflow either, and is not a redowse (2026-11-12, chain harvest-2026-11-12t:
    # ten first dowses with no pairs listed for the alignment)
    def no_pairs(s):
        return any("no pair left to ask" in open(lp, encoding="utf-8").read()
                   for lp in glob.glob(os.path.join(D(s), f"after-readers-{tg(c, s)}*.log")))
    c["align"] = [s for s in c["sources"] if s not in again and not has(os.path.join(D(s), f"workflow-dedupe-{tg(c, s)}.json"))
                  and not no_pairs(s)]
    if c["align"]: log(c, f"no dedupe workflow (a redowse: the alignment, D6c step 10, first): {', '.join(c['align'])}")
    p = pool(c, "dedupe", [dedupe_workflow(c, s) for s in c["sources"] if s not in again])
    c["stage"] = "dedupe" if p else "dedupe-none"

# A DEDUPE BRIEF TOO LONG FOR ONE LEGILO, SPLIT INSIDE THE CHAIN (2026-12-20, Ezri, build debt DR1 (a); the dress runbook's
# «Not built yet», batch 104 of 2026-12-10: the chain pooled each source's whole brief as one reader, Wikipedia's 348,559
# characters among them; the editor): a source whose dedupe brief is over SPLIT_AT characters is cut
# by `dedupe-brief-split.py SOURCE TAG --write` (pieces of at most 90,000 characters of pairs, each head naming only the
# texts its pairs cite), and the chain pools the pieces' readers (workflow-dedupe-TAG-pieces.json) instead of the whole
# brief's. After the run, `pieces_join_line()` adds to the source's agents-RUN.tsv the one line whose destination is
# dedupe-return-TAG.md, which dowse-file-returns.py (the assembler's d2) joins from the pieces once they are filed.
SPLIT_AT = 100000
def dedupe_workflow(c, s):
    wf = os.path.join(D(s), f"workflow-dedupe-{tg(c, s)}.json")
    pw = os.path.join(D(s), f"workflow-dedupe-{tg(c, s)}-pieces.json")
    bp = os.path.join(D(s), f"dedupe-brief-{tg(c, s)}.md")
    if DRY or not os.path.exists(wf) or not os.path.exists(bp): return wf
    if os.path.exists(pw):   # split already (by hand, or a chain run again after a stop)
        if s not in c.setdefault("split", []): c["split"].append(s)
        log(c, f"{s}: the dedupe brief's pieces already written, pooled in its place"); return pw
    size = len(open(bp, encoding="utf-8").read())
    if size <= SPLIT_AT: return wf
    run(c, f"{s}: the dedupe brief split ({size:,} characters, over {SPLIT_AT:,})",
        [os.path.join(T, "dedupe-brief-split.py"), s, tg(c, s), "--write"])
    c.setdefault("split", []).append(s)
    return pw

def pieces_join_line(c, s, rid):
    """The line that joins a split source's pieces into its dedupe return, added to agents-RID.tsv once (create-only
    otherwise: the line is added only if the table names no dedupe-return-TAG.md yet)."""
    ap_ = os.path.join(D(s), f"agents-{rid}.tsv"); dest = f"geniza/dowse/{s}/dedupe-return-{tg(c, s)}.md"
    if DRY: print(f"would add to {os.path.relpath(ap_, ROOT)}: the line joining the pieces into {dest}"); return
    if not os.path.exists(ap_):
        log(c, f"STOP {s}: its dedupe brief was split, but the run {rid} wrote no agents-{rid}.tsv for it")
        c["waits"] = f"Ezri: {s}'s dedupe pieces not in run {rid}"; save(c); sys.exit(1)
    t = open(ap_, encoding="utf-8").read()
    if f"\t{dest}\t" in t or t.rstrip("\n").endswith(f"\t{dest}"): return
    pieces = t.count(f"geniza/dowse/{s}/dedupe-return-{tg(c, s)}-p")
    with open(ap_, "a", encoding="utf-8") as fh:
        fh.write(("" if t.endswith("\n") or not t else "\n") +
                 f"pieces\t{dest}\tjoined from its {pieces} pieces by dowse-file-returns.py (chain {c['name']}, the dedupe brief split)\n")
    log(c, f"{s}: the line joining its {pieces} dedupe pieces added to agents-{rid}.tsv")

DSTEPS = ["d1", "d2", "d3", "d4", "d5", "d6", "d6b", "d7", "d8", "d9", "d10"]
def resume_after_dedupe(s, tag):
    """None if the source has no after-dedupe log at TAG; «done» if one reached d10 with output; else the step after the
    last one with output in its logs (a step whose header has no output after it is run again). d6 and d6b, the harvest,
    are --no-harvest's to skip, so a source cut after d5 resumes at d7."""
    lps = glob.glob(os.path.join(D(s), f"after-dedupe-{tag}.log")) + glob.glob(os.path.join(D(s), f"after-dedupe-{tag}-from-*.log"))
    if not lps: return None
    done = set()
    for lp in lps:
        secs = re.split(r"^## ", open(lp, encoding="utf-8").read(), flags=re.M)[1:]
        for sec in secs:
            name = sec.split(",")[0].split()[0]
            body = sec.split("\n", 1)[1] if "\n" in sec else ""
            if name in DSTEPS and body.strip(): done.add(name)
    last = max((DSTEPS.index(x) for x in done), default=-1)
    if last == len(DSTEPS) - 1: return "done"
    nxt = DSTEPS[last + 1]
    return "d7" if nxt in ("d6", "d6b") else nxt

def stage_dedupe(c, rid, picard):
    # the run's agents files, every source's at once, before the sources go side by side (each d1 then finds its own)
    run(c, "the run's agents files", [os.path.join(T, "workflow-agents.py"), rid, "--write"], picard, ok_codes=(0, 1))
    for s in c.get("split", []): pieces_join_line(c, s, rid)   # DR1 (a): the pieces joined at d2
    jobs = []
    for s in c["sources"]:
        # a source with no pair to ask had no dedupe reader: its steps from d7 on (the undated list and brief, the
        # accuracy sample) still run (2026-10-29, the 1905 report: d1 found no agents file of its own and stopped)
        own = has(os.path.join(D(s), f"workflow-dedupe-{tg(c, s)}.json"))
        frm = [] if own else ["--from", "d7"]
        # A RUN CUT OFF (2026-11-11 15:2x: the session crashed with eight sources part-way, their logs left at d5): a
        # source whose after-dedupe log exists resumes after its last step with output, and one past d10 is skipped
        nxt = resume_after_dedupe(s, tg(c, s))
        if nxt == "done":
            stale_stage_log(c, s, f"after-dedupe-{tg(c, s)}.log")   # DO17: an earlier batch's log stops the chain
            log(c, f"{s}: after the dedupe already done (its log to d10): skipped"); continue
        # a source with no dedupe reader never resumes before d7 (2026-11-11: Clark's empty «-from-d7» log sent it to d1,
        # which has no agents file of its own to find)
        if nxt and not own and DSTEPS.index(nxt) < DSTEPS.index("d7"): nxt = "d7"
        if nxt: frm = ["--from", nxt]
        jobs.append((f"{s}: after the dedupe" + (f" (resumed {nxt})" if nxt else ""), [ASM, s, "--after-dedupe", tg(c, s), rid, "--no-harvest"] + frm))
    par(c, jobs, picard)
    harvest(c)
    c["accuracy_date"] = datetime.date.today().isoformat()
    if c.get("pool_undated"):   # DR1 (d): the undated lines pooled across the sources, the accuracy readers one a source
        p = pool(c, "undated", [os.path.join(D(s), f"workflow-accuracy-{tg(c, s)}.json") for s in c["sources"]],
                 extra=pool_lines(c, ""))
        c["stage"] = "undated" if p else "written"; return
    files = [os.path.join(D(s), f"workflow-{k}-{tg(c, s)}.json") for s in c["sources"] for k in ("undated", "accuracy")]
    p = pool(c, "undated", files)
    c["stage"] = "undated" if p else "written"

def stage_undated(c, rid, picard):
    # SEVERAL RUNS (2026-11-11: the chain harvest-2026-11-11b's 173 undated and accuracy readers in four launches at once,
    # each source's readers in one of them): RID may be several run ids joined by «,»; each run's agents files are written,
    # and each source takes the run that holds its agents file
    rids = [x for x in rid.split(",") if x]
    for r_ in rids:
        # the run's agents files, every source's at once (the per-source modes accept the refusal that follows)
        run(c, f"the run's agents files ({r_})", [os.path.join(T, "workflow-agents.py"), r_, "--write"], picard, ok_codes=(0, 1))
    def rid_of(s):
        # a source whose readers were dealt over several launches (2026-11-12, harvest-2026-11-12t: 181 readers in four
        # launches round-robin) takes every run holding its agents file, joined by «,» (the assembler files each)
        mine = [r_ for r_ in rids if has(os.path.join(D(s), f"agents-{r_}.tsv"))]
        return ",".join(mine) if mine else rids[0]
    if c.get("pool_undated"):
        # DR1 (d): each source's accuracy return filed from its own agents table(s); the pooled parts filed and dry-run
        # into each source's after-undated-TAG.log, then checked
        for s in c["sources"]:
            if not has(os.path.join(D(s), f"workflow-accuracy-{tg(c, s)}.json")): continue
            for r_ in rid_of(s).split(","):
                if has(os.path.join(D(s), f"agents-{r_}.tsv")):
                    run(c, f"{s}: the accuracy return filed ({r_})", [os.path.join(T, "dowse-file-returns.py"), os.path.join(D(s), f"agents-{r_}.tsv")])
        pooled_after(c, rids, "", 40)
        c["stage"] = "undated-read"; return
    for s in c["sources"]:
        if has(os.path.join(D(s), f"workflow-accuracy-{tg(c, s)}.json")) and \
           not has(os.path.join(D(s), f"workflow-undated-{tg(c, s)}.json")):   # the accuracy return alone
            run(c, f"{s}: the accuracy return filed", [os.path.join(T, "dowse-file-returns.py"), os.path.join(D(s), f"agents-{rid_of(s)}.tsv")])
    us = [s for s in c["sources"] if has(os.path.join(D(s), f"workflow-undated-{tg(c, s)}.json"))]
    # a source whose readers span several runs takes them all (2026-11-11: The British Esperantist in six launches)
    rids_of = lambda s: ",".join(r_ for r_ in rids if has(os.path.join(D(s), f"agents-{r_}.tsv"))) or rids[0]
    for s in us: stale_stage_log(c, s, f"after-undated-{tg(c, s)}.log")   # DO17
    par(c, [(f"{s}: after the undated pass", [ASM, s, "--after-undated", tg(c, s), rids_of(s)]) for s in us
            if not has(os.path.join(D(s), f"after-undated-{tg(c, s)}.log"))], picard)
    par(c, [(f"{s}: the undated check", [os.path.join(T, "dowse-undated-check.py"), s, tg(c, s), "--n", "40"]) for s in us])
    c["stage"] = "undated-read"

def prep_page(c, s, kept_tag):
    """An owed page look prepared as --after-undated-written's w4 would: the source's undated list from the build, the
    page brief (split at a reader's cap), its workflow file by the assembler's own undated_workflow()."""
    import importlib.util
    ul = os.path.join(G, "profiles", "build", f"UNDATED-{tg(c, s)}-{s}.tsv")
    if not os.path.exists(ul):
        run(c, f"{s}: the undated list", [os.path.join(T, "harvest-facts.py"), "--check", "--quiet", "--undated", ul, "--only-source", s])   # its own file only (2026-11-24)
    # the kept rows re-keyed to the lines' current locators first (2026-10-28: Progreso's keys had gone stale with the
    # reassemblies since its undated pass, 49 of 468 found, so the first chain prepared 40 of the 486 owed page looks)
    run(c, f"{s}: the kept rows re-keyed", [os.path.join(T, "dowse-undated.py"), "rekey", s, "--write"])
    out = run(c, f"{s}: the owed page look's brief", [os.path.join(T, "dowse-undated.py"), "prep", s, f"{tg(c, s)}p", "--page",
                                                    "--kept-tag", kept_tag, "--list", ul, "--split", "80"])
    if DRY: return
    spec = importlib.util.spec_from_file_location("asm", ASM); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    log(c, f"{s}: {m.undated_workflow(s, tg(c, s) + 'p', out, page=True)}")

def stage_written(c, sfx=""):
    # the dates must be written first (`dowse-undated.py apply … --write`): on 2026-10-29 03:5x the page look's stage ran
    # before them, reassembled nothing and harvested for nothing; a source applied has rows of the tag in DECISIONS.tsv
    # or UNDATED-KEPT.tsv
    # (a dry run takes the dates as written: its files do not exist yet, 2026-10-31)
    # (a pooled source's rows carry the pooled part's tag, TAG-pool-N: that is looked for, DR1 (d), 2026-12-20)
    pooled = {s for ss in c.get("pools", {}).get(sfx or "-", {}).values() for s in ss}
    mark = lambda s: f"{tg(c, s)}{sfx}-pool-" if s in pooled else f"{tg(c, s)}{sfx}"
    unwritten = [] if DRY else [s for s in c["sources"] if has(os.path.join(D(s), f"after-undated-{tg(c, s)}{sfx}.log")) and not any(
        has(p) and mark(s) in open(p, encoding="utf-8").read() for p in (os.path.join(D(s), "DECISIONS.tsv"), os.path.join(D(s), "UNDATED-KEPT.tsv")))]
    if unwritten:
        sys.exit("stopped: the dates are not written for " + ", ".join(f"{s} ({tg(c, s)}{sfx})" for s in unwritten) + "; first: tools/dowse-undated.py apply SOURCE TAG[-N] --write, each part"
                 + (", or for the pooled ones apply-pooled TAG-pool --write" if pooled else ""))
    ran = 0   # the sources reassembled here (2026-11-27: finish() harvests only if any)
    for s in c["sources"]:
        tag = f"{tg(c, s)}{sfx}"
        if has(os.path.join(D(s), f"after-undated-{tag}.log")):
            # a source this stage has already run (its log written, create-only) is not run again (2026-11-11: the stage
            # stopped at Espero's Russian side's page brief, and its rerun refused at the first source done); a source
            # stopped inside the step is finished by hand first (the log names the step)
            if has(os.path.join(D(s), f"after-undated-written-{tag}.log")):
                log(c, f"ok  {s}: after the dates written ({tag}): already run, its log kept"); continue
            run(c, f"{s}: after the dates written ({tag})", [ASM, s, "--after-undated-written", tag, "--no-harvest"]); ran += 1
    return ran

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a1 = sp.add_parser("start"); a1.add_argument("name"); a1.add_argument("tag"); a1.add_argument("sources", nargs="+")
    a1.add_argument("--at", choices=STAGES[:-1], default="assemble"); a1.add_argument("--picard", action="store_true")
    a1.add_argument("--stage-harvests", action="store_true", help="the old way: a harvest at every stage's end, not one at the chain's")
    a1.add_argument("--no-fold", action="store_true", help="the assemble stage without the fold (the names ungarbled, 10e)")
    a1.add_argument("--pool-undated", action="store_true", help="the undated pass and the page look pooled across the sources, "
                    f"at most {POOL_MAX} lines a legilo (DR1 (d), 2026-12-20); the accuracy readers stay one a source")
    a1.add_argument("--kept-tag", help="with --at page: the page looks still owed from the pass of this tag (UNDATED-KEPT's "
                    "tag column, e.g. 2026-10-27q), prepared under the chain's tag + «p»")
    a2 = sp.add_parser("next"); a2.add_argument("name"); a2.add_argument("--run"); a2.add_argument("--picard", action="store_true")
    a2.add_argument("--no-harvest", action="store_true", help="the stage's harvest left to another chain's, so two chains harvest once")
    a2.add_argument("--harvest-go", default="", metavar="WORDS", help="the editor's words for the real harvest; without them the last stage stops before it")
    sp.add_parser("status")
    a3 = sp.add_parser("drop", help="a chain given up, its files left as written (a stale input found after the start)")
    a3.add_argument("name"); a3.add_argument("--why", required=True)
    for p_ in (a1, a2): p_.add_argument("--dry-run", action="store_true", help="print each command; run and write nothing")
    a = ap.parse_args()
    os.makedirs(CH, exist_ok=True)
    if a.cmd == "status": return status()
    if a.cmd == "drop":
        c = load(a.name); c["stage"] = "dropped"; c["waits"] = f"nothing: dropped, {a.why}"
        save(c); log(c, f"chain {a.name} dropped: {a.why}"); return status()
    global DRY, NOHV, GO; GO = getattr(a, "harvest_go", ""); DRY = a.dry_run; NOHV = getattr(a, "no_harvest", False)
    if a.cmd == "start":
        if os.path.exists(path(a.name, "json")): sys.exit(f"refusing: chain {a.name} exists")
        c = {"name": a.name, "tag": a.tag, "sources": [s.split("@")[0] for s in a.sources], "stage": a.at, "started": f"{datetime.datetime.now():%Y-%m-%d %H:%M}"}
        own = {s.split("@")[0]: s.split("@", 1)[1] for s in a.sources if "@" in s}
        if own: c["tags"] = own
        if a.stage_harvests: c["stage_harvests"] = True
        if a.no_fold: c["no_fold"] = True
        if a.pool_undated: c["pool_undated"] = True
        if DRY:
            if a.at == "page" and a.kept_tag:
                for s in c["sources"]: prep_page(c, s, a.kept_tag)
            return walk(c)
        save(c); log(c, f"chain {a.name} started at «{a.at}»: tag {a.tag}, {', '.join(a.sources)}")
        pending_take(c)
        # the recall comparison comes before the dress (2026-11-05; the editor), so a thin reading costs no dress: said, not refused
        for s in c["sources"]:
            if a.at == "assemble" and not glob.glob(os.path.join(D(s), "recall-compare-*.md")):
                log(c, f"⚠ {s}: no recall comparison yet: the dowse runbook, step 5, has it before the dress")
        if a.at == "assemble": stage_assemble(c)
        else:   # sources part-way: a legilo stage pools the workflow files their after-modes already wrote
            if a.at == "page" and a.kept_tag:   # the page looks owed (UNDATED-KEPT's PAĜO of an earlier pass), prepared here
                for s in c["sources"]: prep_page(c, s, a.kept_tag)
            kinds = {"dedupe": ["dedupe-{t}"], "undated": ["undated-{t}", "accuracy-{t}"], "page": ["undated-{t}p"]}.get(a.at)
            files = ([dedupe_workflow(c, s) for s in c["sources"]] if a.at == "dedupe"   # DR1 (a): a long brief's pieces
                     else [os.path.join(D(s), "workflow-" + k.format(t=tg(c, s)) + ".json") for s in c["sources"] for k in (kinds or [])])
            extra = []
            if c.get("pool_undated") and a.at in ("undated", "page"):   # DR1 (d): the lines pooled, the accuracy readers kept
                extra = pool_lines(c, "p" if a.at == "page" else "")
                files = [f for f in files if "/workflow-accuracy-" in f]
            if kinds and not pool(c, a.at, files, extra=extra):
                sys.exit(f"refusing: no source has workflow-{' or workflow-'.join(kinds)}.json")
            c["stage"] = {"undated": "undated", "dedupe": "dedupe", "page": "page"}.get(a.at, a.at)
    else:
        c = load(a.name); st = c["stage"]
        # NO STAGE PAST AN OPEN MISSING FACT (2026-11-27, Miles; the editor: a reharvest must not be able to wipe out lines a harvest has only just produced, the editor asked for a safeguard on writing): while the harvest's open ledger holds a row, no chain
        # goes on to its next harvest; each row is found again by a harvest or closed by a ruling first
        op = os.path.join(G, "profiles", "build", "MISSING-FACTS-OPEN.tsv")
        if not DRY and os.path.exists(op):
            n_open = sum(1 for l in open(op, encoding="utf-8").read().split("\n")[1:] if l.endswith("\topen"))
            if n_open:
                sys.exit(f"refusing: {n_open} open row(s) in {os.path.relpath(op, ROOT)}, the facts a harvest found missing; "
                         "read them (profiles/build/MISSING-FACTS-LATEST.md, «Open in the ledger»), then a harvest finds them "
                         "again or `tools/harvest-facts.py --missing-rule ROW WHY` closes each")
        if st in ("dedupe", "undated", "page") and not a.run: sys.exit(f"the stage «{st}» needs its workflow's run id: next {a.name} --run RUN")
        # a chain stopped in its assemble stage (2026-11-11, harvest-2026-11-11a at its first source's 6b): `next` runs the
        # stage again once the stop is mended; the sources already at 7e are reassembled (--replace), not run again
        if st == "assemble": stage_assemble(c)
        elif st == "dedupe": stage_dedupe(c, a.run, a.picard)
        elif st == "dedupe-none": c["stage"] = "written"
        elif st == "undated": stage_undated(c, a.run, a.picard)
        elif st in ("undated-read", "written"):
            stage_written(c); harvest(c)
            p = page_pool(c)   # DR1 (d): pooled under --pool-undated
            c["stage"] = "page" if p else "page-written"
            if not p:   # no page look anywhere: the last stage at once (under one harvest a chain, it harvests)
                finish(c, just_harvested=not one_harvest(c))
        elif st == "page":
            # several runs, as in the undated stage (2026-11-11: the page look of harvest-2026-11-11b in three launches):
            # each run's agents files written once, each source given the run that holds its agents file
            rids = [x for x in a.run.split(",") if x]
            if c.get("pool_undated"):   # DR1 (d): the pooled page look filed and dry-run into each source's TAGp log
                for r_ in rids:
                    run(c, f"the run's agents files ({r_})", [os.path.join(T, "workflow-agents.py"), r_, "--write"], a.picard, ok_codes=(0, 1))
                pooled_after(c, rids, "p", 20)
                c["stage"] = "page-read"; rids = []
            if len(rids) > 1:
                for r_ in rids:
                    run(c, f"the run's agents files ({r_})", [os.path.join(T, "workflow-agents.py"), r_, "--write"], a.picard, ok_codes=(0, 1))
            rid_of = lambda s: ",".join(r_ for r_ in rids if has(os.path.join(D(s), f"agents-{r_}.tsv"))) or rids[0]
            for s in c["sources"]:
                if has(os.path.join(D(s), f"workflow-undated-{tg(c, s)}p.json")) or has(os.path.join(D(s), f"undated-brief-{tg(c, s)}p.md")):
                    stale_stage_log(c, s, f"after-undated-{tg(c, s)}p.log")   # DO17
                    if has(os.path.join(D(s), f"after-undated-{tg(c, s)}p.log")):   # its log create-only: run, or stopped
                        log(c, f"--  {s}: after the page look: its log exists (run before, or stopped: finished by hand), kept"); continue
                    run(c, f"{s}: after the page look", [ASM, s, "--after-undated", f"{tg(c, s)}p", rid_of(s)], a.picard)
                    run(c, f"{s}: the page look's check", [os.path.join(T, "dowse-undated-check.py"), s, f"{tg(c, s)}p", "--n", "20"])
            c["stage"] = "page-read"
        elif st == "page-read": finish(c)
        elif st == "done": print(f"chain {a.name} is done"); return status()
    st = c["stage"]
    c["waits"] = {"dedupe": WAITS["assemble"], "undated": WAITS["dedupe"], "undated-read": WAITS["undated"],
                  "page": WAITS["written"], "page-read": WAITS["page"], "done": ""}.get(st, "next").format(name=c["name"])
    if c.get("align") and st in ("dedupe", "dedupe-none"):
        c["waits"] += f"; and Ezri: the alignment (D6c step 10) of {', '.join(c['align'])}"
    if st in ("undated-read", "page-read"): c["waits"] += pooled_waits(c, "p" if st == "page-read" else "")   # DR1 (d)
    if DRY: return
    save(c); log(c, f"stage «{st}»; waits: {c['waits'] or 'nothing'}")
    status()

def walk(c):
    """--dry-run with start: every stage's commands in order, the workflows' run ids as RUN."""
    print(f"chain {c['name']} (dry run): tag {c['tag']}, {', '.join(s + ('@' + tg(c, s) if tg(c, s) != c['tag'] else '') for s in c['sources'])}, from «{c['stage']}»")
    def written(): stage_written(c); harvest(c); page_pool(c)
    def page():
        if c.get("pool_undated"): return pooled_after(c, ["RUN"], "p", 20)
        for s in c["sources"]: run(c, f"{s}: after the page look", [ASM, s, "--after-undated", f"{tg(c, s)}p", "RUN"])
    steps = [("assemble", "# assemble", lambda: stage_assemble(c)),
             ("dedupe", "# WAIT go: the dedupe workflow\n\n# next --run RUN (the dedupe)", lambda: stage_dedupe(c, "RUN", False)),
             ("undated", "# WAIT go: the undated and accuracy workflow\n\n# next --run RUN (the undated pass)", lambda: stage_undated(c, "RUN", False)),
             ("written", "# WAIT Ezri: the checks read, dates written, step 12\n\n# next (written)", written),
             ("page", "# WAIT go: the page look\n\n# next --run RUN (the page look)", page),
             ("page-written", "# WAIT Ezri: the page look's dates written\n\n# next (finish)", lambda: finish(c))]
    on = False
    for st, head, fn in steps:
        on = on or st == c["stage"]
        if on: print("\n" + head); fn()

def set_undated_by_issue(c):
    """«undated_by_issue» written by the chain (2026-12-08, Miles, Ezri's yes Ezri agreed, but only if all three conditions are met; the dress
    runbook's «Not built yet»: it was set by hand, source by source). For each source, only when (1) it is a periodical (its
    brief-config.json has a «journal» setting, or most of its texts are issues of a run: an item's title_key held by two or
    more items of the item table, as harvest-facts.py's issue_year reads it), (2) its undated pass is done (after-undated-TAG.log), and (3) its page look
    is done (after-undated-TAGp.log): `"undated_by_issue": true` in its facts-config.json, before the page-written stage
    reassembles it, and only where the settings re-dump byte for byte (else logged, for a hand edit). Never unset."""
    import collections, csv as _csv
    tk = {}
    with open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") as fh:
        for r in _csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"): tk[r["item"]] = (r.get("title_key") or "").strip()
    n = collections.Counter(v for v in tk.values() if v)
    for s in c["sources"]:
        t = tg(c, s); cp = os.path.join(D(s), "facts-config.json"); bc = os.path.join(D(s), "brief-config.json")
        if not os.path.exists(cp): continue
        text = open(cp, encoding="utf-8").read(); cfg = json.loads(text)
        if cfg.get("undated_by_issue"): continue
        b = json.load(open(bc, encoding="utf-8")) if os.path.exists(bc) else {}
        texts = b.get("texts", [])
        issues = sum(1 for x in texts if n.get(tk.get(os.path.basename(x)[:-4], ""), 0) > 1)
        periodical = bool(b.get("journal")) or (texts and issues * 2 > len(texts))   # a «journal» setting, or most texts issues
        why = [w for w, ok in (("not a periodical", periodical),
                               ("its undated pass not done", os.path.exists(os.path.join(D(s), f"after-undated-{t}.log"))),
                               ("its page look not done", os.path.exists(os.path.join(D(s), f"after-undated-{t}p.log")))) if not ok]
        if why: log(c, f"{s}: undated_by_issue not set ({'; '.join(why)})"); continue
        if json.dumps(cfg, ensure_ascii=False, indent=1) != text.rstrip("\n"):
            log(c, f"{s}: undated_by_issue NOT SET: its facts-config.json does not re-dump byte for byte; set it by hand"); continue
        cfg["undated_by_issue"] = True
        if not DRY:
            open(cp, "w", encoding="utf-8").write(json.dumps(cfg, ensure_ascii=False, indent=1) + ("\n" if text.endswith("\n") else ""))
        log(c, f"{s}: undated_by_issue set (a periodical; its undated pass and page look done)" + (" [dry run]" if DRY else ""))

def finish(c, just_harvested=False):
    set_undated_by_issue(c)
    ran = stage_written(c, "p")
    run(c, "the vision requests", [os.path.join(T, "vision-requests-collect.py")] + [x for t in sorted({tg(c, s) for s in c["sources"]}) for x in ("--kept-tag", t)] + ["--write"]
        + (["--accuracy", c["accuracy_date"]] if c.get("accuracy_date") else []), ok_codes=(0, 1))
    # NO SECOND HARVEST OVER UNCHANGED FILES (2026-11-27, Miles; the editor: the time a harvest takes gets badly in the way of other work, the editor asked for this to be tested): straight after the written stage's harvest, with no page look, nothing is
    # reassembled here and the vision requests change no facts file (no harvest tool reads VISION-REQUESTS.tsv). Tested on
    # b77-78-2026-11-22p: the second harvest wrote 0 of 49,386 profiles, FACTS-LIST.tsv the same 628,971,685 bytes, about
    # 17 minutes; and its «0 missing» overwrote the first's «11 missing» report
    if just_harvested and not ran:
        log(c, "the harvest: not run again (nothing reassembled since the written stage's harvest)")
        c.setdefault("harvests", []).append(f"{datetime.datetime.now():%Y-%m-%d %H:%M} page-written: not run again, nothing reassembled")
    else:
        harvest(c, final=True)
    c["stage"] = "done"
    if not DRY: stamp_batches(c)

PENDING = os.path.join(CH, "PENDING-DRESS.tsv")
def pending_take(c):
    """The chain's (source, tag) pairs out of dowse/chains/PENDING-DRESS.tsv (2026-11-30; dowse-file-returns.py writes a row
    at each filing, so a filed run stands there until a chain names it)."""
    if not os.path.exists(PENDING): return
    keep, gone = [], []
    for l in open(PENDING, encoding="utf-8"):
        f = l.rstrip("\n").split("\t")
        if not l.startswith(("#", "source\t")) and len(f) > 1 and f[0] in c["sources"] and f[1] == tg(c, f[0]): gone.append(f"{f[0]}@{f[1]}"); continue
        keep.append(l)
    if gone:
        open(PENDING, "w", encoding="utf-8").write("".join(keep)); log(c, f"out of PENDING-DRESS.tsv: {', '.join(gone)}")

def stamp_batches(c):
    """THE BATCH HEAD CARRIES THE DRESS (2026-11-30; the editor, to the third guard): when a chain ends, each
    «## Batch N» section of dowse/PICARD-2026-11-11-BATCHES.md whose launch lines name one of its sources at its tag gets
    «· DRESSED <date> (chain NAME)» at the end of its head, once; the rest of the section untouched."""
    p = os.path.join(G, "dowse", "PICARD-2026-11-11-BATCHES.md")
    if not os.path.exists(p): return
    t = open(p, encoding="utf-8").read()
    # every «## » section, not only «## Batch N»: split at batch heads alone, a section titled otherwise («## Tiers 2 and
    # 2b …») fell inside the batch before it, and chain t2pair-2026-11-30 stamped batch 97 for the 17t2 runs (2026-11-30)
    parts = re.split(r"(?m)^(?=## )", t)
    pairs = {(s, tg(c, s)) for s in c["sources"]}
    # a joined tag stands for the runs it joins (Kovno's 2026-11-30j for batch 67's 2026-11-18ul): the tags its agents table cites
    for s in c["sources"]:
        ap_ = os.path.join(D(s), f"agents-{tg(c, s)}.tsv")
        if os.path.exists(ap_):
            pairs |= {(s, m) for m in re.findall(r"facts-return-(2026-\d\d-\d\d[a-z0-9]*)-\d+", open(ap_, encoding="utf-8").read())}
    stamp = f" · DRESSED {datetime.datetime.now():%Y-%m-%d} (chain {c['name']})"
    hit = []
    for i, sec in enumerate(parts):
        if not sec.startswith("## "): continue
        named = set(re.findall(r'"dir": "[^"]*/dowse/([^"]+)", "tag": "([^"]+)"', sec))
        if not named & pairs: continue
        head, _, rest = sec.partition("\n")
        if f"(chain {c['name']})" in head: continue
        parts[i] = head + stamp + "\n" + rest; hit.append(head.split(" · ")[0][3:])
    if hit:
        open(p, "w", encoding="utf-8").write("".join(parts)); log(c, f"the batch heads stamped DRESSED: {', '.join(hit)}")

def status():
    rows = []
    for f in sorted(os.listdir(CH)):
        if not f.endswith(".json") or f.endswith(("-dedupe.json", "-undated.json", "-page.json")): continue   # the pooled args
        try: c = json.load(open(os.path.join(CH, f), encoding="utf-8"))
        except Exception: continue
        if "stage" not in c: continue
        rows.append(f"| {c['name']} | {c['tag']} | {', '.join(s + ('@' + c['tags'][s] if s in c.get('tags', {}) else '') for s in c['sources'])} | {c['stage']} | {c.get('waits') or '—'} | {(c.get('harvests') or ['—'])[-1]} |")
    # the open S5 of any smelt at the head (2026-11-13; the editor)
    sys.path.insert(0, T); import smelt_s5_gate
    s5 = smelt_s5_gate.status_lines()
    # the runs filed and in no chain yet (2026-11-30: PENDING-DRESS.tsv, written at each filing)
    pend = [l.rstrip("\n").split("\t") for l in open(PENDING, encoding="utf-8") if l.strip() and not l.startswith(("#", "source\t"))] if os.path.exists(PENDING) else []
    pl = (["", f"**Filed, no chain yet: {len(pend)}** (dowse/chains/PENDING-DRESS.tsv; start a chain for each):", ""]
          + [f"- {f[0]} @{f[1]} (filed {f[2] if len(f) > 2 else '?'})" for f in pend]) if pend else []
    doc = ["# The harvest chains", "", "`[GENERATED by tools/harvest-chain.py status. Do not hand-edit.]`", "", *s5, *pl, "",
           "| chain | tag | sources | stage | waits on | last harvest |", "|---|---|---|---|---|---|"] + (rows or ["| (none) | | | | | |"])
    open(os.path.join(CH, "STATUS.md"), "w", encoding="utf-8").write("\n".join(doc) + "\n")
    print("\n".join(doc[4:]))

if __name__ == "__main__":
    # the dowse side's corpus lock for the chain's whole command (2026-12-20, build debt DR1 (b)): its stages between
    # legiloj read and write the facts files and pages an OCR chain's rebuild rewrites; not for status or a dry run
    if len(sys.argv) > 1 and sys.argv[1] in ("start", "next") and "--dry-run" not in sys.argv:
        sys.path.insert(0, T); import corpus_locks; corpus_locks.dowse_side()
    main()
