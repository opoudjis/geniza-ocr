#!/usr/bin/env python3
"""financo-review.py: the readers' own lines reviewed for the new kind «financo» (the editor, 2026-12-05 19:3x; to the review of about 600 lines: approved).

    tools/financo-review.py brief    smelt/financo-review/BRIEF--p01.md … (about 150 lines a piece) and LIST.tsv,
                                     create-only; prints the launch line (file-reader; the returns filed by
                                     tools/dowse-file-returns.py as RETURN--p01.md …)
    tools/financo-review.py apply    every piece's RETURN checked (each kind on the list, an object) and its changed
                                     kinds added to profiles/build/KIND-RECLASS-OWN.tsv; prints the refused

A candidate: a line of a format-4 by-source file (profiles/by-source/*-dowse.md), read as the harvest reads it
(harvest-facts.py's take_kind and parse), the reader's own line (not a copy), whose kind's first head is profesio, alia,
karaktero, interpreto, deveno or familio, or interkonsento with no other party in its object (no capitalised word), and
whose kind or fact holds a word of one's own means (malriĉ-, riĉ-, ruin-, bankrot-, ŝuldoj, heredaĵ-, havaĵ-, mizer-,
bieno, monmanko …; the census of 2026-12-05 found about 600 such lines in the current profiles, 3,475 in all kinds, the
rest the word in passing). The harvest reads KIND-RECLASS-OWN.tsv where it takes an own line's kind (person, file,
locator, the kind as written -> the new kind), a table of its own so that no copy's row in KIND-RECLASS.tsv can touch an
own line. Ezri, 2026-12-05."""
import glob, importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
D = os.path.join(G, "smelt", "financo-review")
TABLE = os.path.join(G, "profiles", "build", "KIND-RECLASS-OWN.tsv")
KINDS_DOC = os.path.join(G, "ocr", "method", "EVENT-KINDS-PROPOSAL-2026-10-13.md")
COLS = "person\tfile\tlocator\told_kind\tnew_kind\tfrom\n"
PIECE = 150
HEADS = {"profesio", "alia", "karaktero", "interpreto", "deveno", "familio"}
MEANS = re.compile(r"financ[a-z]* (?:stat|situaci|katastrof|ruin)|malriĉ|\briĉ(?:a|aj|ec|eco|ulo|iĝ)\b|riĉaĵ|\bŝuldoj|bankrot|"
                   r"ruiniĝ|ruinig|heredaĵ|\bkapitalo|perdis (?:sian )?(?:monon|riĉ|havaĵ|fortun)|fortuno|mizer|havaĵ|bienoj?\b|"
                   r"monmank|senmon", re.I)
RET = re.compile(r"^\s*[-*]?\s*(\d+)\s*·\s*(.+?)\s*·\s*(.*?)\s*$", re.M)

def hf():
    spec = importlib.util.spec_from_file_location("hf", os.path.join(HERE, "harvest-facts.py"))
    m = importlib.util.module_from_spec(spec); saved, sys.argv = sys.argv, ["x"]
    try: spec.loader.exec_module(m)
    finally: sys.argv = saved
    return m

def kinds_table():
    t = open(KINDS_DOC, encoding="utf-8").read()
    i = t.find("## The list in force"); j = t.find("\n## ", i + 5)
    rows = [l for l in t[i:j].splitlines() if l.startswith("|")]
    return rows, set(re.findall(r"^\| \*\*([^*]+)\*\* \|", "\n".join(rows), re.M))

def table():
    if not os.path.exists(TABLE): return set()
    return {tuple(l.split("\t")[:4]) for l in open(TABLE, encoding="utf-8").read().splitlines()[1:]}

def candidates(H):
    done, out = table(), []
    for f in sorted(glob.glob(os.path.join(H.SRC, "*.md"))):
        content = open(f, encoding="utf-8", errors="replace").read().split("\n")
        if not (any(H.KINDS4.match(l) for l in content[:15]) or any(H.FORMAT4.match(l) for l in content[:15])): continue
        fmt3 = True
        for line in content:
            if not line.startswith("- $$$") or "⟦kopio el" in line: continue
            l2, kind = H.take_kind(line)
            if not kind: continue
            rec, err = H.parse(H.to2(l2) if fmt3 else l2)
            if err: continue
            head = kind.split(";")[0].strip().lstrip("+")
            k0, _, obj = head.partition(":")
            k0 = k0.strip()
            if k0 == "interkonsento":
                if re.search(r"(?<![\w])[A-ZĈĜĤĴŜŬÀ-Þ][\w'’-]", obj): continue
            elif k0 not in HEADS: continue
            if not MEANS.search(kind + " " + rec[2]): continue
            who = H.canon(rec[0]); fn = os.path.basename(f)
            if (who, fn, rec[3].strip(), kind.strip()) in done: continue
            out.append((who, fn, rec[3].strip(), kind.strip(), rec[2], rec[4]))
    return out

BRIEF = """# La revizio por la nova speco «financo», peco p{k:02d} el {pn}

`[Ezri, per tools/financo-review.py brief: {n} linioj de {total}, el la propraj linioj de la legiloj, kies speco eble estas «financo» (la redaktoro, 2026-12-05).]`

## La briefo

Vi revizias faktoliniojn de esplora projekto pri la historio de la internaciaj helplingvoj. Uzu nur la ilon Read. Rulu neniujn ŝelajn komandojn, faru neniujn retajn serĉojn, skribu neniujn dosierojn. Via fina mesaĝo estas via raporto. Skribu ĝin en Esperanto.

La redaktoro enkondukis novan specon, **financo**: la propra mona stato de persono, sola, ne rilata: riĉeco, rimedoj, ruiniĝo, bankroto, malriĉeco, propraj perdoj. **Interkonsento** restas por la interkonsentoj kun alia flanko (rilata): kontraktoj, pagoj, donacoj, garantioj, mona aranĝo kun aliaj, ŝuldo al kreditoro. Liaj vortoj: an agreement (interkonsento) is a relation between parties and a financial fact (financo) is not, so a debt owed to someone counts as an agreement. La listo de la specoj estas sube.

Sube staras linioj kun ilia nuna speco, la persono, kaj la fakto kun la ankro (la vortoj de la fonto) inter «». Por ĉiu linio decidu:
- **financo**, se la fakto estas la propra mona stato aŭ okazo de la persono: skribu la novan specan kampon, ekz. `financo: malriĉeco`, `financo: ruiniĝo, antaŭ ol li fariĝis instruisto`. Se la linio diras ankaŭ alian predikaton, kiu restas, metu ĝin post «+»: `profesio: privata instruisto; +financo: ruiniĝo`.
- **=**, se la nuna speco restas ĝusta: la mono estas nur vorto en la fakto (prezo de servo, donaco al fonduso, salajro de ofico, «riĉa ekspozicio»), aŭ la afero estas rilata (interkonsento).
- Alia speco el la listo nur, se la nuna estas klare malĝusta kaj la ĝusta ne estas financo.

Vi ne ŝanĝas faktojn, ankrojn nek nomojn; la objekto sen dato, kiel en la listo; «pri» por tiu, pri kiu temas, «de» nur por aŭtoro aŭ posedanto.

## La listo de specoj

{kinds}

## La raporto

Unu linio por ĉiu linio sube, laŭ ĝia numero, ĉiu numero unufoje:

`- 12 · financo: malriĉeco · kial, per kelkaj vortoj`

aŭ `- 12 · = · kial`. Fine: `Fino: <N> linioj, <M> financo.`

## La linioj

{items}
"""

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("brief", "apply"): sys.exit(__doc__)
    rows, kinds = kinds_table()
    if "financo" not in kinds: sys.exit("refusing: «financo» is not in «The list in force»")
    lp = os.path.join(D, "LIST.tsv")
    if sys.argv[1] == "brief":
        if os.path.exists(lp): sys.exit(f"{os.path.relpath(lp, G)} exists: not overwritten")
        H = hf(); cs = candidates(H)
        if not cs: print("no candidates left"); return
        os.makedirs(D, exist_ok=True)
        with open(lp, "x", encoding="utf-8") as fh:
            fh.write("n\tperson\tfile\tlocator\tkind\n" + "".join(f"{i}\t{c[0]}\t{c[1]}\t{c[2]}\t{c[3]}\n" for i, c in enumerate(cs, 1)))
        pieces = [list(range(i, min(i + PIECE, len(cs)))) for i in range(0, len(cs), PIECE)]
        for k, idx in enumerate(pieces, 1):
            items = "\n".join(f"{i + 1}. `{{{cs[i][3]}}}` · {cs[i][0]} · {cs[i][4]}" for i in idx)   # the fact holds its anchor «…» (to2)
            bp = os.path.join(D, f"BRIEF--p{k:02d}.md")
            with open(bp, "x", encoding="utf-8") as fh:
                fh.write(BRIEF.format(k=k, pn=len(pieces), n=len(idx), total=len(cs), kinds="\n".join(rows), items=items))
            print(f"{os.path.relpath(bp, G)}: lines {idx[0] + 1}-{idx[-1] + 1}, {os.path.getsize(bp):,} bytes")
        print(f"{len(cs)} candidates in {len(pieces)} pieces; launch (file-reader): Read the brief <abs path> and carry out "
              f"the task it gives, section «La briefo». Your final message is the report it asks for.")
        return
    L = {int(r[0]): r for r in (l.split("\t") for l in open(lp, encoding="utf-8").read().splitlines()[1:])}
    rps = sorted(glob.glob(os.path.join(D, "RETURN--p*.md")))
    nb = len(glob.glob(os.path.join(D, "BRIEF--p*.md")))
    if len(rps) != nb: sys.exit(f"refusing: {len(rps)} returns filed of {nb} pieces")
    new, bad, same, seen = [], [], 0, set()
    for rp in rps:
        for m in RET.finditer(open(rp, encoding="utf-8").read()):
            n, k = int(m.group(1)), m.group(2).strip().strip("`{}")
            if n not in L: bad.append(f"{n}: not in the list"); continue
            if n in seen: bad.append(f"{n}: answered twice"); continue
            seen.add(n); r = L[n]
            if k == "=" or k == r[4]: same += 1; continue
            heads = [h.strip().lstrip("+").partition(":") for h in k.split(";") if not h.strip().startswith(("kun:", "far:", "pri:"))]
            wrong = [h[0].strip() for h in heads if h[0].strip() not in kinds]
            if wrong: bad.append(f"{n}: kind not on the list «{wrong[0]}»"); continue
            if any(not h[2].strip() for h in heads if h[0].strip() not in ("naskiĝo", "morto")): bad.append(f"{n}: no object in «{k}»"); continue
            new.append(f"{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{k}\t{os.path.relpath(rp, G)}\n")
    if not os.path.exists(TABLE): open(TABLE, "x", encoding="utf-8").write(COLS)
    have = table()
    add = [x for x in new if tuple(x.split("\t")[:4]) not in have]
    with open(TABLE, "a", encoding="utf-8") as fh: fh.writelines(add)
    fin = sum(1 for x in add if "financo:" in x.split("\t")[4])
    print(f"{len(seen)} of {len(L)} lines answered: {same} «=», {len(new)} changed ({fin} of the rows added with financo), "
          f"{len(add)} rows added to {os.path.relpath(TABLE, G)}; {len(bad)} refused")
    for b in bad: print(f"  refused: {b}")
    if len(seen) < len(L): print(f"  not answered: {', '.join(str(n) for n in sorted(set(L) - seen)[:40])}")

if __name__ == "__main__":
    main()
