#!/usr/bin/env python3
"""dirtool-accuracy — the accuracy sample for the directory tools (the dowse runbook l. 187: «the accuracy sample of 40 lines for
each of the five tools (one legilo each, priced for the editor's go)»; the editor 2026-12-08 19:5x, about 0.3 points).

    tools/dirtool-accuracy.py brief --tag 2026-12-08da [--n 40] [--seed 1]    the briefs, create-only
    tools/dirtool-accuracy.py tally --tag 2026-12-08da                        the returns counted

For each tool's newest facts return (below), N entries drawn at random (an entry = one printed line, «item, PDF p, l. n»; all the
tool's lines for that entry go together), each with the item's text lines n-4 … n+4, the cited line marked «▶». One brief a tool,
for one file-reader-writer legilo, which writes RETURN-<tool>.md beside it: a verdict a line, ĜUSTA, ERARA (the field and what
the text has) or NEKONTROLEBLA (the text unreadable there). The Tutmonda Jarlibro's tool has two parts, the delegates and the
groups: half the sample from each. Written to dowse/DIRTOOLS-ACCURACY-<tag>/. Miles, 2026-12-08."""
import argparse, collections, csv, glob, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "dowse")
TOOLS = {   # tool → [(part, glob of its facts returns, share)]
    "cenero-1906": [("", "nuva-adresaro-dokumentizita-1906-1914/facts-return-*-cenero-1906.md", 1.0)],
    "dresdeno-1908": [("", "nuva-adresaro-dokumentizita-1906-1914/facts-return-*-dresdeno-1908.md", 1.0)],
    "ido-adresaro": [("", "nuva-adresaro-dokumentizita-1906-1914/facts-return-*-ido-adresaro.md", 1.0)],
    "katolikaj": [("", "nuva-adresaro-dokumentizita-1906-1914/facts-return-*-katolikaj.md", 1.0)],
    "tutmonda-1912": [("delegitoj", "tutmonda-jarlibro-1912-1913/facts-return-*-delegitoj.md", 0.5),
                      ("grupoj", "tutmonda-jarlibro-1912-1913/facts-return-*-grupoj.md", 0.5)],
    # cupel 32's groups («EG») by tools/uea-jarlibro-grupoj-extract.py (Miles, 2026-12-16; the editor 00:1x)
    "uea-grupoj-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-grupoj.md", 1.0)],
    # the correspondents of cupel 32 (UEA 1920–1922) by tools/uea-jarlibro-korespondantoj-extract.py (Miles, 2026-12-16; the editor)
    "uea-korespondantoj-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-korespondantoj.md", 1.0)],
    # the boards of cupel 32's organisations (UEA 1920–1931) by tools/uea-jarlibro-estraroj-extract.py (Miles, 2026-12-16; the editor)
    "uea-estraroj-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-estraroj.md", 1.0)],
    # the editors of cupel 32's periodicals (UEA 1920–1931) by tools/uea-jarlibro-gazetoj-extract.py (Miles, 2026-12-16)
    "uea-gazetoj-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-gazetoj.md", 1.0)],
    # the Lingva Komitato's members (UEA and IEL 1924–1939) by tools/uea-jarlibro-lk-extract.py (Ezri, 2026-12-16, on Miles's hand-over)
    "uea-lk-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-lingvakomitato.md", 1.0)],
    # UEA's honorary members, life members and guarantors (UEA 1920–1936) by tools/uea-jarlibro-membroj-extract.py (Ezri, 2026-12-16)
    "uea-membroj-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-membroj.md", 1.0)],
    # UEA's officers, Komisiono, Komitato and the Central Office's staff (UEA 1920–1936) by tools/uea-jarlibro-komitato-extract.py (Ezri, 2026-12-16)
    "uea-komitato-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-komitato.md", 1.0)],
    # UEA's and IEL's patrons and IEL's supporting members (the books of 1936–1946) by tools/uea-jarlibro-patronoj-extract.py (Ezri, 2026-12-16)
    "uea-patronoj-c32": [("", "uea-jarlibro-1920-1946/facts-return-*-patronoj.md", 1.0)],
    # the boards of the national and specialist associations of cupel 33a (UEA 1947–1964, part I) by tools/uea-jarlibro-estraroj-extract.py
    # --set c33a (Garak, 2026-12-21; the editor 20:4x)
    "uea-estraroj-c33a": [("", "uea-jarlibro-1947-1964/facts-return-*-estraroj.md", 1.0)],
    # the Akademio (to 1949 the Lingva Komitato) of cupel 33a by tools/uea-jarlibro-lk-extract.py --set c33a (Garak, 2026-12-22;
    # the editor 00:2x)
    "uea-lk-c33a": [("", "uea-jarlibro-1947-1964/facts-return-*-lingvakomitato.md", 1.0)],
    # UEA's officers, Komitato and board of cupel 33a by tools/uea-jarlibro-komitato-extract.py --set c33a (Garak, 2026-12-22;
    # the editor 02:1x)
    "uea-komitato-c33a": [("", "uea-jarlibro-1947-1964/facts-return-*-komitato.md", 1.0)],
    # UEA's honorary, life and supporting members and patrons, and its Honorary Patrons' Committee, of cupel 33a by
    # tools/uea-jarlibro-membroj-extract.py and uea-jarlibro-patronoj-extract.py --set c33a (Garak, 2026-12-22; the editor's overnight autopilot 02:1x)
    "uea-membroj-c33a": [("", "uea-jarlibro-1947-1964/facts-return-*-membroj.md", 1.0)],
    "uea-patronoj-c33a": [("", "uea-jarlibro-1947-1964/facts-return-*-patronoj.md", 1.0)],
}
LOC = re.compile(r" · ([\w.-]+), PDF (\d+)(?: \([^)]*\))?, l\. (\d+) · ")

def newest(pattern):
    fs = [f for f in glob.glob(os.path.join(D, pattern)) if "-bad-" not in f]
    # the tag's suffix in its natural order («e10» after «e9», 2026-12-16: by plain strings e9 had passed for the newest)
    def key(f):
        d, s = re.search(r"facts-return-(\d{4}-\d\d-\d\d)([a-z0-9]*)-", f).groups()
        return (d,) + tuple(int(x) if x.isdigit() else x for x in re.findall(r"\d+|\D+", s))
    return max(fs, key=key)

def item_text():
    """item key → its text file (the item table's key and item columns)."""
    m = {}
    with open(os.path.join(G, "OCR-ITEM-TABLE.tsv"), encoding="utf-8") as fh:
        for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t"):
            if r.get("key"): m[r["key"]] = r["item"]
    return m

BRIEF = """# Kontrolo de la ĝusteco: la ilo «{tool}» ({n} enskriboj)

Vi kontrolas, ĉu ilo legis ĝuste adresaron aŭ jarlibron. Uzu NUR la ilojn Read kaj Write. Ne rulu komandojn.

Por ĉiu enskribo sube vi vidas: la tekston de la paĝo ĉirkaŭ la presita linio (la linio mem markita per «▶»), kiel la OSR legis
ĝin, kaj la liniojn, kiujn la ilo skribis el ĝi. Ĉiu linio de la ilo havas la formon «PERSONO · dato · {{speco: objekto}} · frazo ·
la presita teksto · loko». Por ĉiu linio de la ilo, juĝu laŭ la teksto:

- **la persono**: ĉu la familia nomo kaj la inicialoj aŭ la antaŭnomo estas tiuj de la presita linio (ne de la najbara)?
- **la urbo**: ĉu la urbo estas tiu, sub kiu la teksto metas la personon?
- **la ofico aŭ la grupo**, kie la linio havas ilin: ĉu la teksto donas ĝuste tiun oficon de tiu grupo?
- la dato venas el la jaro de la libro: ne juĝu ĝin.

Skribu la dosieron `{ret}` per la ilo Write, unu linion por ĉiu linio de la ilo, en ĉi tiu formo:

    E3.2 · ĜUSTA
    E3.3 · ERARA · urbo · la teksto metas lin sub «Kazan», ne «Astrahan»
    E7.1 · NEKONTROLEBLA · la OSR nelegebla ĉe la nomo

(«E3.2»: la enskribo 3, ĝia dua linio). ERARA nomas la kampon (persono, urbo, ofico, grupo) kaj diras mallonge, kion la teksto
havas. NEKONTROLEBLA nur kie la teksto vere ne permesas juĝi. Fine, unu linio: «SUME: N ĜUSTA, N ERARA, N NEKONTROLEBLA».

{entries}
"""

def brief(a):
    out = os.path.join(D, f"DIRTOOLS-ACCURACY-{a.tag}")
    os.makedirs(out)   # refuses an existing folder
    texts, rnd, index = item_text(), random.Random(a.seed), []
    for tool, parts in TOOLS.items():
        if a.tools and tool not in a.tools.split(","): continue
        entries = []
        for part, pat, share in parts:
            f = newest(pat)
            by = collections.OrderedDict()
            for l in open(f, encoding="utf-8"):
                m = LOC.search(l) if l.startswith("- $$$") else None
                if m: by.setdefault((m.group(1), int(m.group(2)), int(m.group(3))), []).append(l.rstrip("\n"))
            keys = list(by); rnd.shuffle(keys)
            take = round(a.n * share)
            for k in keys:
                if take == 0: break
                it = texts.get(k[0])
                p = os.path.join(G, "sources", "ocr-preferred", it + ".txt") if it else None
                if not p or not os.path.exists(p): continue
                tl = open(p, encoding="utf-8").read().split("\n")
                n = k[2]
                # THE CITED LINE BY ITS PRINTED TEXT (2026-12-08, the first sample: the Ido adresaro's texts were made again on
                # 2026-12-03, after the tool ran, so its «l. N» fell about ten lines off and the reader judged the wrong entry):
                # the line within 40 of N that holds the most of the line's printed field (its fifth), N where none holds any
                pr = by[k][0].split(" · ")[3] if len(by[k][0].split(" · ")) > 3 else ""   # the printed text (the fourth field; the fifth is the locator)
                words = [w for w in re.findall(r"\w{3,}", pr)][:6]
                if words:
                    best = max(range(max(1, n - 40), min(len(tl), n + 40) + 1),
                               key=lambda i: (sum(w in tl[i - 1] for w in words), -abs(i - n)))
                    if sum(w in tl[best - 1] for w in words) > sum(w in tl[n - 1] for w in words): n = best
                ctx = "\n".join(("▶ " if i == n else "  ") + tl[i - 1][:200] for i in range(max(1, n - 4), min(len(tl), n + 4) + 1))
                entries.append((part, os.path.basename(f), k, ctx, by[k])); take -= 1
        blocks = []
        for j, (part, fname, k, ctx, ls) in enumerate(entries, 1):
            blocks.append(f"## E{j} — {k[0]}, PDF {k[1]}, l. {k[2]}{' (' + part + ')' if part else ''}\n\nLa teksto:\n\n```\n{ctx}\n```\n\n"
                          "La linioj de la ilo:\n\n" + "\n".join(f"- E{j}.{i}: {x[2:]}" for i, x in enumerate(ls, 1)))
            index.append((tool, j, part, fname, f"{k[0]}, PDF {k[1]}, l. {k[2]}", len(ls)))
        ret = os.path.join(out, f"RETURN-{tool}.md")
        with open(os.path.join(out, f"BRIEF-{tool}.md"), "x", encoding="utf-8") as fh:
            fh.write(BRIEF.format(tool=tool, n=len(entries), ret=ret, entries="\n\n".join(blocks)))
        print(f"{tool}: {len(entries)} entries, {sum(len(e[4]) for e in entries)} lines")
    with open(os.path.join(out, "INDEX.tsv"), "x", encoding="utf-8") as fh:
        fh.write("tool\tentry\tpart\tfacts return\tlocator\tlines\n")
        for r in index: fh.write("\t".join(map(str, r)) + "\n")
    print(f"written to {os.path.relpath(out, ROOT)}/: BRIEF-<tool>.md, INDEX.tsv; the returns RETURN-<tool>.md")
    return 0

def tally(a):
    out = os.path.join(D, f"DIRTOOLS-ACCURACY-{a.tag}")
    for tool in TOOLS:
        p = os.path.join(out, f"RETURN-{tool}.md")
        if not os.path.exists(p): print(f"{tool}: no return"); continue
        c, fields = collections.Counter(), collections.Counter()
        for l in open(p, encoding="utf-8"):
            m = re.match(r"\s*E\d+\.\d+ · (ĜUSTA|ERARA|NEKONTROLEBLA)(?: · ([^·]+))?", l)
            if m:
                c[m.group(1)] += 1
                if m.group(1) == "ERARA" and m.group(2): fields[m.group(2).strip()] += 1
        judged = c["ĜUSTA"] + c["ERARA"]
        print(f"{tool}: {c['ĜUSTA']} ĝusta, {c['ERARA']} erara, {c['NEKONTROLEBLA']} nekontrolebla"
              + (f"; {100 * c['ĜUSTA'] / judged:.0f}% of the judged right" if judged else "") + (f"; wrong: {dict(fields)}" if fields else ""))
    return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("brief", "tally")); ap.add_argument("--tag", required=True)
    ap.add_argument("--n", type=int, default=40); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tools", default="", help="only these tools, commas (a second sample of one)")
    a = ap.parse_args()
    return brief(a) if a.cmd == "brief" else tally(a)

if __name__ == "__main__":
    sys.exit(main())
