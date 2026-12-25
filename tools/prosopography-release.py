#!/usr/bin/env python3
"""The prosopography's machine tables (the publishing runbook, step 2; the editor, 2026-11-10).

    prosopography-release.py tables TAG VERSION [--out DIR] [--skip STEM ...] [--replace]
    prosopography-release.py check TAG [TAG ...] [--skip STEM ...]

check (the publishing runbook, step 1; Miles, 2026-12-08, the editor): reads only. For every person of
smelt TAG, the release's inputs: PROFILE-FROZEN, LABELS (.tsv), S3-INPUT, S3-RETURN, S4-RETURN, S4-LABELLED, S4-GIST-VIEW, and,
for a person whose frozen profile has a work (smelt_works.entries), WORKS-LIST (.tsv) with its reader's WORKS-RETURN (the works
check). S4-LABELLED and S4-GIST-VIEW must be no older than the S4 return they are made from (by file time), nor the gist view
than S4-GIST. A person written under a later tag (a frozen profile and a whole S4 return there) is superseded: listed, not
checked (the editor, 2026-12-08). Several tags are checked one after another. Prints each person superseded or lacking
something, and the «--skip» list for steps 2 and 5; exits 1 if anyone lacks anything.

Writes, for every person of smelt TAG (smelt/<stem>/PROFILE-FROZEN-<TAG>.md), three CSV files (UTF-8, a header row):
  facts.csv     one row a fact line of the frozen profile: id «<stem>:<TAG>:L<n>», person, date, kind, fact, anchor, label,
                siglum, locator, voice, status (a copy «⟦kopio el …⟧», an absence, a refutation, else blank)
  groups.csv    one row a member of a group: group «<stem>:<TAG>:<G|U|S|R><n>», made_by (tool, reader), kind, object,
                statement, status, fact (the member's fact id); the tool's groups and single lines (S3-INPUT), its spans and
                recurrences (S3-COMPRESSED), the readers' groups (S3-RETURN part 2)
  episodes.csv  one row an episode (S3-RETURN part 1): episode «<stem>:<TAG>:E<n>», title, date, groups, facts,
                circumstances, see_also
and sources.csv: each siglum the facts cite, its entry as the sigla page prints it (SIGLA-EO.tsv), and «in_copyright». The anchor of a fact is left empty unless its
line comes out «no» (the runbook, step 4; the editor's ruling, 2026-11-11: a work published up to 1930 is out of
copyright, a later one «ask», a periodical issue by issue). A siglum profiles/COPYRIGHT.tsv (siglum, in_copyright, basis)
lists takes its value there; otherwise the line's year decides (the label's head, else the item table's year of the line's
item, else the siglum's entry): «no» up to 1930, else «ask», its anchor withheld. sources.csv gives a siglum whose lines
fall on both sides «partly (no to 1930, ask after)». (The ruling of 2026-11-10, by the authors' deaths, superseded.) Default output: geniza/prosopografio-eldono/<VERSION>/. Create-only
unless --replace. Ezri, 2026-11-11."""
import csv, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factline as FL
import smelt_s5_gate; smelt_s5_gate.gate("prosopography-release.py")   # no release while a smelt's S5 is open (2026-11-13)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
SM = os.path.join(G, "smelt")
ITEM = re.compile(r"^- \*\*([GUSRKN]\d+)\*\* · (.*)$")


def copyright_table():
    p = os.path.join(G, "profiles", "COPYRIGHT.tsv")
    out = {}
    if os.path.exists(p):
        for r in csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
            out[r["siglum"]] = r["in_copyright"].strip()
    return out


def labels(stem, tag):
    out = {}
    p = os.path.join(SM, stem, f"LABELS-{tag}.tsv")
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if len(f) > 1 and re.match(r"L\d+$", f[0]): out[int(f[0][1:])] = f[1]
    return out


def siglum_of(label):
    m = re.match(r"([^\s:]+)", label or "")
    s = m.group(1).rstrip(",") if m else ""   # «BelgSon, 1910–1911», five sweep lines without a locator: not a siglum «BelgSon,» (2026-12-25)
    return "" if s in ("?", "siglo") else s


def public_entries():
    """The entry a reader sees in sources.csv: SIGLA-EO.tsv's, the sigla page's (2026-12-25, Miles; the editor).
    SIGLA.tsv's fourth field, printed till then (0.1, 0.2), is the working column: «kompletigota: la loko», «sources/…»."""
    out = {}
    for l in open(os.path.join(G, "profiles", "SIGLA-EO.tsv"), encoding="utf-8"):
        f = l.rstrip("\n").split("\t")
        if len(f) > 1 and not l.startswith("#") and f[0] != "siglum": out[f[0]] = f[1]
    return out


def public_entry(pub, s):
    """A siglum's entry; a family's member (GZ-LKM, UEADok4.1, UnivKong4ald) takes its head's (GZ, UEADok, UnivKong)."""
    if s in pub: return pub[s]
    return pub.get(re.sub(r"-[A-Z][\w.-]*$|\d[\w.]*$", "", s), "")


def status_of(f):
    t = " ".join((f.get("fact", ""), f.get("voice", ""), f.get("kind", "")))
    if "⟦kopio el" in t or "kopio el" in f.get("voice", ""): return "kopio"
    if re.search(r"\{(foresto|manko)", f.get("kind", "")): return "foresto"
    if "refut" in t or "malvera" in t: return "refuto"
    return ""


def kind_object(k):
    m = re.match(r"\{([^:}]+):?\s*([^}]*)\}", k or "")
    return (m.group(1).strip(), m.group(2).strip()) if m else ((k or "").strip("{} "), "")


def tables(tag, version, out, skip, replace):
    if os.path.exists(out) and os.listdir(out) and not replace: sys.exit(f"{out} exists (--replace)")
    os.makedirs(out, exist_ok=True)
    cr = copyright_table()
    stems = sorted(p.split(os.sep)[-2] for p in glob.glob(os.path.join(SM, "*", f"PROFILE-FROZEN-{tag}.md")) if p.split(os.sep)[-2] not in skip)
    F = csv.writer(open(os.path.join(out, "facts.csv"), "w", encoding="utf-8", newline=""))
    Gw = csv.writer(open(os.path.join(out, "groups.csv"), "w", encoding="utf-8", newline=""))
    E = csv.writer(open(os.path.join(out, "episodes.csv"), "w", encoding="utf-8", newline=""))
    F.writerow(["id", "person", "date", "kind", "fact", "anchor", "label", "siglum", "locator", "voice", "status"])
    Gw.writerow(["group", "made_by", "kind", "object", "statement", "status", "fact"])
    E.writerow(["episode", "title", "date", "groups", "facts", "circumstances", "see_also"])
    sig_used, n = {}, {"facts": 0, "withheld": 0, "groups": 0, "members": 0, "episodes": 0}
    entries = {}
    for l in open(os.path.join(G, "profiles", "SIGLA.tsv"), encoding="utf-8"):
        f = l.rstrip("\n").split("\t")
        if len(f) > 3 and not l.startswith("#"): entries[f[0]] = f[3]
    items = {}
    for r in csv.DictReader((l for l in open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        for k in {r.get("item", ""), (r.get("key") or "").strip()} - {""}: items[k] = r.get("year") or ""
    # A YEAR IS A WHOLE NUMBER, AND A DESCRIPTION'S LATEST (2026-12-09, Miles; the runbook's step 4 check failed on release 0.2):
    # the year was matched anywhere, so Find a Grave's memorial «261527620» gave 1527; and the siglum's entry gave its first year,
    # so the Ora Libro's «1887–1937» gave 1887 and Buček's Superkatalogo (a modern compilation) its «1887–1920». Now digits are
    # bounded, and the entry, the last resort, gives its latest year (the cautious side: a wrong «ask» withholds an anchor, a
    # wrong «no» publishes one), read up to its first «;» where that part has a year (a digitisation's note after it: «la
    # ciferecigo de Vikifontaro (2010–2014)»), with download paths and full dates taken out («sources/…-2026-09-18/», «la
    # redaktoro 2026-11-21»). A periodical goes issue by issue, so a volume the item table leaves undated gets its year in
    # ITEM_YEAR, measured from the volume's own text (its commonest years), never guessed
    ITEM_YEAR = {"progreso8": "1931", "progreso10": "1933", "progreso12": "1935", "progreso14": "1937", "progreso16": "1946",
                 "progreso.jan.1935": "1935", "progreso283-1988": "1988",
                 # the congress reports, undated in the item table's «year» but dated in its «written», by the catalogue or by
                 # reading (2026-12-25, Miles; Ezri 16:55): 4,446 lines withheld till then
                 "unua-universala-kongreso-de-esperanto": "1905", "dua-universala-kongreso-de-esperanto": "1906",
                 "tria-universala-kongreso-de-esperanto": "1907", "kvara-universala-kongreso-de-esperanto": "1909",
                 "kvara-universala-kongreso-de-esperanto-aldono": "1909", "kvina-universala-kongreso-de-esperanto": "1910",
                 "sesa-universala-kongreso-de-esperanto": "1910",
                 "oficiala-dokumentaro-de-la-5a-kongreso-de-universala-esperanto-asocio-part-1": "1914"}
    for k, v in ITEM_YEAR.items(): items.setdefault(k, ""); items[k] = items[k] or v
    Y = re.compile(r"(?<!\d)(1[5-9]\d\d|20[0-2]\d)(?!\d)")
    import collections; from_entry = collections.Counter()   # sigla whose lines took their year from the entry alone: printed, for the check
    def year_of(label, locator, entry, sg=""):
        head = (label or "").rsplit(":", 1)[0]
        for t in (head, items.get((locator or "").split(",")[0].strip(), "")):
            m = Y.search(t or "")
            if m: return int(m.group(1))
        e = re.sub(r"sources/\S+|\d{4}-\d{2}-\d{2}", "", entry or "")
        first = e.split(";")[0]
        ys = [int(y) for y in Y.findall(first)] or [int(y) for y in Y.findall(e)]
        from_entry[sg] += 1
        return max(ys) if ys else None
    for stem in stems:
        d = os.path.join(SM, stem)
        pid = lambda x: f"{stem}:{tag}:{x}"
        prof = open(os.path.join(d, f"PROFILE-FROZEN-{tag}.md"), encoding="utf-8").read().split("\n")
        lab = labels(stem, tag)
        for i, l in enumerate(prof, 1):
            f = FL.fields(l) if l.startswith("- $$$") else None
            if not f: continue
            lb = lab.get(i, ""); sg = siglum_of(lb)
            # the editor's rule (2026-11-11): published up to 1930, out of copyright; later, «ask»; COPYRIGHT.tsv's rows first
            # (Privat's three, in copyright to 2032). The year: the label's head («AmEsp 1910.3», «Zakr1913»), else the item
            # table's year of the line's item, else the siglum's entry
            if sg in cr: state = cr[sg]
            else:
                y = year_of(lb, f["locator"], entries.get(sg, ""), sg)
                state = "no" if y and y <= 1930 else "ask"
            free = state == "no"
            if sg: sig_used.setdefault(sg, set()).add(state)
            F.writerow([pid(f"L{i}"), f["head"] + (f" ({f['qual']})" if f["qual"] else ""), f["date"], f["kind"].strip("{}"), f["fact"],
                        f["anchor"] if free else "", lb, sg, f["locator"], re.sub(r"\s*⟵\s*`[^`]*`", "", f["voice"]).strip(), status_of(f)])   # our working file's name out
            n["facts"] += 1; n["withheld"] += 0 if free else 1
        # the tool's groups, single lines, spans and recurrences
        seen = set()   # (group, line): a membership once; the groups and single lines from S3-INPUT, the spans and recurrences from S3-COMPRESSED
        for p in sorted(glob.glob(os.path.join(d, f"S3-INPUT-{tag}*.md"))) + sorted(glob.glob(os.path.join(d, f"S3-COMPRESSED-{tag}*.md"))):
            if "-read-" in p or p.endswith("-reader.md"): continue
            comp = "S3-COMPRESSED" in p
            for l in open(p, encoding="utf-8"):
                m = ITEM.match(l.rstrip("\n"))
                if not m or m.group(1)[0] in "KN": continue
                gid, rest = m.group(1), m.group(2)
                if comp and gid[0] in "GU": continue
                head, _, mem = rest.rpartition(": ")
                kind, obj = (head.split(" / ", 1) + [""])[:2] if " / " in head else (head, "")
                kind = re.sub(r"^\d{4}(?:–\d{4})? · ", "", kind).strip()
                stmt = (re.search(r"(?:ekz\.|unue): (.*?) — \d+ linioj", rest) or [None, ""])[1]
                ls = [int(x) for x in re.findall(r"\bL(\d+)\b", mem)]
                if not ls: continue
                if comp:   # «· 1895–1896 · loĝado / Odeso (atestita: …) · unue: …»
                    hp = rest.split(" · ")
                    ko = hp[1] if len(hp) > 1 else ""
                    kind, obj = (ko.split(" / ", 1) + [""])[:2]
                    obj = re.sub(r"\s*\(atestita:.*", "", obj)
                n["groups"] += 1
                for x in ls:
                    if (gid, x) in seen: continue
                    seen.add((gid, x)); Gw.writerow([pid(gid), "tool", kind.strip(), obj.strip(" |"), stmt, "", pid(f"L{x}")]); n["members"] += 1
        rp = os.path.join(d, f"S3-RETURN-{tag}.md")
        if not os.path.exists(rp): continue
        t = open(rp, encoding="utf-8").read()
        p1 = re.search(r"(?ms)^## 1\. La epizodoj\s*$(.*?)(?=^## 2\.|\Z)", t)
        p2 = re.search(r"(?ms)^## 2\. La grupoj\s*$(.*?)(?=^## 3\.|\Z)", t)
        for m in re.finditer(r"(?m)^(G\d+): (.*)$", p2.group(1) if p2 else ""):
            ls = sorted({int(x) for x in re.findall(r"\bL(\d+)\b", m.group(2))})
            st = (re.search(r"\b(asertita|konfirmita|kontestita|refutita|probabla)\b", m.group(2)) or [None, ""])[1]
            n["groups"] += 1
            for x in ls: Gw.writerow([pid(m.group(1)), "reader", "", "", m.group(2), st, pid(f"L{x}")]); n["members"] += 1
        for m in re.finditer(r"(?m)^(E\d+): (.*)$", p1.group(1) if p1 else ""):
            ps = m.group(2).split(" · ")
            title = ps[0].strip(); date = ps[1].strip() if len(ps) > 1 else ""
            mem = ps[2] if len(ps) > 2 else ""
            circ = " · ".join(ps[3:])
            gids = [pid(x) for x in re.findall(r"\b([GUSR]\d+)\b", mem)]
            facts = [pid(f"L{x}") for x in sorted({int(x) for x in re.findall(r"\bL(\d+)\b", circ)})]
            see = [pid(x) for x in re.findall(r"\b(E\d+)\b", circ) if x != m.group(1)]
            E.writerow([pid(m.group(1)), title, date, " ".join(gids), " ".join(facts), circ, " ".join(dict.fromkeys(see))]); n["episodes"] += 1
    S = csv.writer(open(os.path.join(out, "sources.csv"), "w", encoding="utf-8", newline=""))
    S.writerow(["siglum", "entry", "in_copyright"])
    # a periodical running past 1930 is «no» for its issues to 1930 and «ask» after: «partly»
    pub = public_entries()   # the printed entry only; the year test above still reads SIGLA.tsv's
    for s in sorted(sig_used): S.writerow([s, public_entry(pub, s), next(iter(sig_used[s])) if len(sig_used[s]) == 1 else "partly (no to 1930, ask after)"])
    for what, bad in (("without an entry in SIGLA-EO.tsv", [s for s in sorted(sig_used) if not public_entry(pub, s)]),
                      ("whose entry holds a working note", [s for s in sorted(sig_used) if re.search(r"kompletigota:|kontrolota|sources/|\b\d\d:\dx", public_entry(pub, s))])):
        print(f"sources.csv, sigla {what}: {len(bad)}" + (": " + ", ".join(bad) if bad else ""))
    print("lines whose year came from their siglum's entry alone (a periodical among them wants its issues' years): "
          + ", ".join(f"{s} {n_}" for s, n_ in from_entry.most_common()))
    print(f"{os.path.relpath(out, G)}: {len(stems)} people; {n['facts']:,} facts ({n['withheld']:,} anchors withheld); "
          f"{n['groups']:,} groups, {n['members']:,} memberships; {n['episodes']:,} episodes; {len(sig_used)} sigla "
          f"({sum(1 for v in sig_used.values() if v == {'no'})} wholly out of copyright)")


def written_tags(stem):
    """The tags a person was written under: those with both a frozen profile and a whole S4 return (not its pieces)."""
    d = os.path.join(SM, stem)
    tags = {m.group(1) for f in os.listdir(d) for m in [re.match(r"S4-RETURN-(\d{4}-\d\d-\d\d[a-z]*)\.md$", f)] if m}
    return sorted(t for t in tags if os.path.exists(os.path.join(d, f"PROFILE-FROZEN-{t}.md")))


def check(tag, skip):
    """The inputs of every person of smelt TAG, as the module's docstring says; returns the stems held out. A person written
    under a later tag is superseded there and not checked here (the editor, 2026-12-08, to)."""
    import smelt_works
    stems = sorted(p.split(os.sep)[-2] for p in glob.glob(os.path.join(SM, "*", f"PROFILE-FROZEN-{tag}.md")) if p.split(os.sep)[-2] not in skip)
    if not stems: sys.exit(f"refusing: no smelt/<stem>/PROFILE-FROZEN-{tag}.md")
    later = {s: [t for t in written_tags(s) if t > tag] for s in stems}
    sup = {s: l[-1] for s, l in later.items() if l}
    stems = [s for s in stems if s not in sup]
    need = ["PROFILE-FROZEN-{t}.md", "LABELS-{t}.tsv", "S3-INPUT-{t}.md", "S3-RETURN-{t}.md", "S4-RETURN-{t}.md", "S4-LABELLED-{t}.md",
            "S4-GIST-VIEW-{t}.md"]
    held, nworks = {}, 0
    for stem in stems:
        d = os.path.join(SM, stem)
        p = lambda n: os.path.join(d, n.format(t=tag))
        lack = [n.format(t=tag) for n in need if not os.path.exists(p(n))]
        prof = open(p("PROFILE-FROZEN-{t}.md"), encoding="utf-8").read().split("\n")
        if smelt_works.entries(prof):
            nworks += 1
            for n in ("WORKS-LIST-{t}.tsv", "WORKS-RETURN-{t}.md"):
                if not os.path.exists(p(n)): lack.append(n.format(t=tag))
        rt = p("S4-RETURN-{t}.md")
        for n, base in (("S4-LABELLED-{t}.md", rt), ("S4-GIST-VIEW-{t}.md", rt), ("S4-GIST-VIEW-{t}.md", p("S4-GIST-{t}.md"))):
            if os.path.exists(p(n)) and os.path.exists(base) and os.path.getmtime(p(n)) < os.path.getmtime(base):
                lack.append(f"{n.format(t=tag)} older than {os.path.basename(base)}")
        if lack: held[stem] = lack
    print(f"smelt {tag}: {len(stems)} people ({len(skip)} skipped, {len(sup)} superseded), {nworks} with works;"
          f" {len(stems) - len(held)} complete, {len(held)} held out")
    for t in sorted(set(sup.values())): print(f"  superseded, written under {t}: {', '.join(s for s in sup if sup[s] == t)}")
    for s, l in held.items(): print(f"  held: {s}: {'; '.join(l)}")
    if held or sup: print(f"\n--skip {' '.join(list(sup) + list(held))}")
    return held


def main():
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "check":
        tags = a[1:a.index("--skip")] if "--skip" in a else a[1:]
        skip = [s for s in (a[a.index("--skip") + 1:] if "--skip" in a else []) if not s.startswith("--")]
        held = 0
        for i, t in enumerate(tags):
            if i: print()
            held += len(check(t, skip))
        if len(tags) > 1: print(f"\n{len(tags)} tags: {held} held out in all")
        sys.exit(1 if held else 0)
    if len(a) < 3 or a[0] != "tables": sys.exit(__doc__)
    tag, ver = a[1], a[2]
    out = a[a.index("--out") + 1] if "--out" in a else os.path.join(G, "prosopografio-eldono", ver)
    skip = a[a.index("--skip") + 1:] if "--skip" in a else []
    skip = [s for s in skip if not s.startswith("--")]
    tables(tag, ver, out, skip, "--replace" in a)


if __name__ == "__main__":
    main()
