#!/usr/bin/env python3
"""The works that carry a person's memory, for the S4 writer (the smelt runbook, «The bibliography about the person», THE MEMORO
LINES; the editor, 2026-12-09 15:5x: for release 0.2 a list by tool, and: the S4 writer gets the person's memoro rows from the works register in its brief and writes them into the
legacy section's prose, no separate pass and no separate list). Build debt of the same day, paid 2026-12-15 (the editor:
; Ezri).

    write(stem, d, tag)  → MEMORO-‹tag›.md in the person's smelt folder (the register's memoro rows as bibliography entries,
                           tools/works-bibliography.py parts()), or None where the register has none; rewritten each time
    para(path, name)     → the brief's paragraph naming that file, in Esperanto
    had(d, tag)          → True where an S4 brief of the tag names MEMORO-‹tag›.md: the writer had them, so
                           smelt-s4-view.py leaves out its own list

Called by smelt-s2-prep.py --biography (one writer) and smelt-periods.py --s4 (the last period's part, where the life ends and
the afterlife is told)."""
import glob, os, sys
from importlib import util as ilu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _wb():
    spec = ilu.spec_from_file_location("works_bibliography", os.path.join(ROOT, "tools", "works-bibliography.py"))
    wb = ilu.module_from_spec(spec); spec.loader.exec_module(wb)
    return wb


def write(stem, d, tag):
    wb = _wb()
    head = wb.head_of(stem)
    mem = wb.parts(head).get("memoro")
    p = os.path.join(d, f"MEMORO-{tag}.md")
    if not mem:
        if os.path.exists(p): os.remove(p)   # a row since taken out of the register: no stale file for the brief or the view
        return None
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# La verkoj, kiuj portas la memoron de {head} ({tag})\n\n"
                f"`[tools/smelt_memoro.py el profiles/WORKS-REGISTER.tsv (la speco «memoro»), per tools/works-bibliography.py: "
                f"{len(mem)} verkoj, laŭ la jaro. Ĉe verko, kiun La Genizo tenas, ĝia siglo; ĉe la aliaj, «ne vidita».]`\n\n"
                + "\n".join(f"- {e}" for e in mem) + "\n")
    return p


def para(path, name):
    import smelt_inputs as SI
    return (f"\n\n**La memoro** (la redaktoro, 2026-12-09: la verkoj, kiuj portas la memoron aŭ la postmortan influon de persono sen esti "
            f"pri li, iras en la prozon de la sekcio pri lia memoro, ne en apartan liston): legu `{SI.paths(SI.for_reader(path))}`, la "
            f"verkojn el la registro de verkoj, kiuj portas la memoron de {name} (romano, filmo, memorlibreto, strato, premio …). "
            f"Enverku ĉiun en la prozon de la sekcio pri lia memoro kaj postmorta influo (en la parto «Post la morto»), per sia aŭtoro, "
            f"titolo kaj jaro, kaj kio ĝi estas; ne citu L-numeron por ĝi, ĉar ĝi ne estas linio de la profilo, kaj ne faru liston. "
            f"Se la profilo havas neniun alian linion pri lia memoro, la sekcio povas konsisti el ĉi tiuj verkoj.")


def had(d, tag):
    name = f"MEMORO-{tag}.md"
    for bp in glob.glob(os.path.join(d, f"S4-BRIEF-{tag}*.md")):
        try:
            if name in open(bp, encoding="utf-8").read(): return True
        except OSError:
            pass
    return False


if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit("usage: smelt_memoro.py ‹stem› ‹tag›   (writes MEMORO-‹tag›.md and prints its path, a check)")
    stem, tag = sys.argv[1:]
    d = os.path.join(ROOT, "published", "heterophony-resources", "geniza", "smelt", stem)
    print(write(stem, d, tag) or f"{stem}: no memoro rows in the register")
