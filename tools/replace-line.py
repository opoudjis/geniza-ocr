#!/usr/bin/env python3
"""replace-line — a «replace_lines» entry written from a return's line and the edit (the dress runbook, step 7: «A
«replace_lines» key is the line as the assembler sees it»; built 2026-12-08 by Miles, the editor).

    python3 tools/replace-line.py SOURCE RETURN (--line N | --match TEXT) (--sub OLD NEW ... | --new-raw LINE)
                                  --note TEXT [--write]

RETURN: the return's file name in dowse/SOURCE/ (facts-return-<tag>-<N>.md). The line: its number in the file (--line), or
the one fact line holding TEXT (--match; refused unless exactly one). The edit, made on the reader's line as written:
--sub OLD NEW, any number, each OLD found exactly once; or --new-raw, the whole corrected line in the reader's form.

WHY. A key copied from the reader's return matches nothing and is pruned at 7c (F2): the assembler matches «replace_lines»
keys against the line after expand_lean, form_repair and cited_line (the full locator «item, PDF N (prese M), l. K», the
themes field). This tool takes both the key and the new line through those three, as the assembler does.

THE KEY: the assembled line's head, date, kind and fact («- $$$ HEAD $$$ **date** · {kind} · fact»), where that is found in
one assembled line of the return alone; else the whole assembled line; refused if neither is unique.
WRITES, only with --write: the entry [key, new line, RETURN] appended to «replace_lines» of dowse/SOURCE/facts-config.json,
with a «_replace_note» line, and only where the settings re-dump byte for byte as they stand (json indent 1; else refused, to
be placed by hand); an entry with the same key and return is not written twice. Without --write: the key and the new line.
Then the source's assembly (the dress runbook, step 7), whose check shows the entry applied.
"""
import importlib.util, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")


def load_asm():
    spec = importlib.util.spec_from_file_location("asm", os.path.join(ROOT, "tools", "dowse-facts-assemble.py"))
    m = importlib.util.module_from_spec(spec); saved, sys.argv = sys.argv, ["x"]
    try: spec.loader.exec_module(m)
    finally: sys.argv = saved
    return m


def opt(a, name, n=1):
    if name not in a: return None
    i = a.index(name)
    return a[i + 1:i + 1 + n] if n > 1 else a[i + 1]


def main():
    a = sys.argv[1:]
    if len(a) < 2 or "--note" not in a or not ("--line" in a or "--match" in a) or not ("--sub" in a or "--new-raw" in a): sys.exit(__doc__)
    s, ret = a[0], a[1]
    D = os.path.join(G, "dowse", s); rp = os.path.join(D, ret); cp = os.path.join(D, "facts-config.json")
    if not os.path.exists(rp): sys.exit(f"refusing: no dowse/{s}/{ret}")
    if not os.path.exists(cp): sys.exit(f"refusing: no dowse/{s}/facts-config.json (a first dowse: dowse-facts-assemble.py --first-config)")
    L = open(rp, encoding="utf-8").read().split("\n")
    if "--line" in a:
        n = int(opt(a, "--line"))
        if not 1 <= n <= len(L) or not L[n - 1].startswith("- $$$"): sys.exit(f"refusing: line {n} of {ret} is no fact line")
        raw = L[n - 1]
    else:
        t = opt(a, "--match"); hits = [l for l in L if l.startswith("- $$$") and t in l]
        if len(hits) != 1: sys.exit(f"refusing: «{t}» is in {len(hits)} fact lines of {ret}")
        raw = hits[0]
    if "--new-raw" in a:
        newraw = opt(a, "--new-raw")
    else:
        newraw = raw
        for i, x in enumerate(a):
            if x == "--sub":
                old, new = a[i + 1], a[i + 2]
                if newraw.count(old) != 1: sys.exit(f"refusing: «{old}» is in the line {newraw.count(old)} times")
                newraw = newraw.replace(old, new)
    if not newraw.startswith("- $$$"): sys.exit("refusing: the new line is not a fact line («- $$$ …»)")
    A = load_asm()
    asm = lambda l: A.cited_line(D, ret, A.form_repair(A.expand_lean(D, ret, l)))
    allx = [asm(l) for l in L if l.startswith("- $$$")]
    old, new = asm(raw), asm(newraw)
    if old == new: sys.exit("refusing: the edit changes nothing in the assembled line")
    m = re.match(r"^(- \$\$\$ .+? \$\$\$(?: \([^)]*\))?[^·]*· [^·]*· [^·]*)", old)
    key = m.group(1) if m and sum(m.group(1) in x for x in allx) == 1 else old
    if sum(key in x for x in allx) != 1: sys.exit(f"refusing: no key unique in {ret}: {key[:100]}")
    print(f"KEY  {key}\nNEW  {new}\nRET  {ret}")
    if "--write" not in a: print("(dry run: --write appends it to «replace_lines»)"); return
    text = open(cp, encoding="utf-8").read(); cfg = json.loads(text)
    if json.dumps(cfg, ensure_ascii=False, indent=1) != text.rstrip("\n"):
        sys.exit(f"refusing: dowse/{s}/facts-config.json does not re-dump byte for byte; place the entry by hand")
    if any(e[0] == key and (e[2] if len(e) > 2 else "") == ret for e in cfg.get("replace_lines", [])):
        sys.exit("already there: an entry with this key for this return")
    cfg.setdefault("replace_lines", []).append([key, new, ret])
    cfg.setdefault("_replace_note", []).append(f"{datetime.date.today()}, tools/replace-line.py: {ret}: {opt(a, '--note')}")
    out = json.dumps(cfg, ensure_ascii=False, indent=1) + ("\n" if text.endswith("\n") else "")
    open(cp, "w", encoding="utf-8").write(out)
    print(f"written: dowse/{s}/facts-config.json, «replace_lines» {len(cfg['replace_lines'])} entries")


if __name__ == "__main__":
    main()
