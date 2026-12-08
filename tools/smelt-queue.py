#!/usr/bin/env python3
"""smelt-queue — who is still to be smelted, in the order the smelt takes them (m1 of the build-debt review; the smelt runbook's
«Not built yet: a smelt queue read from the card (the card's stems, less those smelted, in an order to be ruled)»).

    tools/smelt-queue.py                 the card in force (the newest version with all its lists), as a table
    tools/smelt-queue.py --card 1.0.12   another version
    tools/smelt-queue.py --tsv           tab-separated, for a script

THE ORDER (the editor, 2026-12-08 19:2x): the smallest profile first, by its
count of facts (the profile's head, «**N faktoj**»), so the written count rises fastest; a person with no profile yet comes
last, marked. Anyone may still be taken first on the editor's word.

WHO (the smelt runbook S0, the editor 2026-10-20): the people of the card in force, every list of
it (Schuck's album, the supplement, the Lingva Komitato before 1909, Nia Diligenta Kolegaro, the press count), less Zamenhof
(«ne fandota», smeltee-list.py's NOT_SMELTED) and less those whose biography is written (an S4 file in smelt/<stem>/, as
smeltee-list.py's smelt_state reads it); «komencita» (a smelt folder, no S4) is still queued, so marked. The Idists of the
three-part rule are listed on the biografatoj page (smeltee-list.py), not here. Read-only. Miles, 2026-12-08."""
import argparse, glob, importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("smeltee", os.path.join(HERE, "smeltee-list.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
CARD_DIR = os.path.join(S.G, "bingo-card")
PARTS = ("", "-supplement", "-lk1905", "-ndk", "-gazetaro")

def card_in_force():
    """The newest version whose main table exists, by its numbers («1.0.13» after «1.0.9»)."""
    vs = [re.match(r"bingo-card-v(\d+(?:\.\d+)*)\.csv$", os.path.basename(p)) for p in glob.glob(os.path.join(CARD_DIR, "bingo-card-v*.csv"))]
    vs = [m.group(1) for m in vs if m]
    return max(vs, key=lambda v: tuple(int(x) for x in v.split(".")))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--card"); ap.add_argument("--tsv", action="store_true"); a = ap.parse_args()
    v = a.card or card_in_force()
    # THE PROFILE BY THE CARD'S PEOPLE-LINES (2026-12-08, the first run: the card's stem column is stale wherever a surname was
    # split by bearer since, «schmidt» now the shared-surname index and Adolf's profile adolf-schmidt.md; and the smelt renamed
    # three, morin, atanasov, cederblad): bingo-people-lines.py's PEOPLE-LINES-v<version>.tsv gives each card person's profile
    # file(s) and its count of lines (profile_lines), which is the size taken; a person is written if the card's stem or the
    # profile's has an S4. Without that table, the card's CSVs and the profile heads, as before
    pl = os.path.join(CARD_DIR, f"PEOPLE-LINES-v{v}.tsv")
    people = []
    if os.path.exists(pl):
        for r in S.rows(pl):
            prof = [re.sub(r"\.md$", "", x.strip()) for x in re.split(r"[|,;]\s*", r.get("profiles") or "") if x.strip()]
            n = int(r["profile_lines"]) if (r.get("profile_lines") or "").strip().isdigit() else None
            people.append((r["stem"].strip(), prof[0] if prof else "", n, (r.get("full_name") or r.get("name") or "").strip(), r.get("list", "")))
    else:
        for part in PARTS:
            p = os.path.join(CARD_DIR, f"bingo-card-v{v}{part}.csv")
            if not os.path.exists(p): continue
            for r in S.rows(p):
                st = (r.get("stem") or "").strip(); pr = S.profile(st)
                people.append((st, st if pr else "", pr[1] if pr else None, (r.get("full_name") or "").strip(), part.lstrip("-") or "albumo"))
    seen, q, done, skipped = set(), [], 0, 0
    for st, prof, n, name, part in people:
        # keyed by the profile: two people share a card stem («lemaire», Charles and his namesake), never a profile
        if not st or (prof or st) in seen: continue
        seen.add(prof or st)
        if st in S.NOT_SMELTED: skipped += 1; continue
        states = {S.smelt_state(x) for x in {st, prof} if x}
        if any(s.startswith("**") for s in states): done += 1; continue
        state = "komencita" if "komencita" in states else "atendas"
        # a profile the ungarbler marks a suspected misreading: shown, never left out (ruling 6, the editor 2026-12-08)
        try:
            if prof and "**Suspektita misa legaĵo**" in open(os.path.join(S.G, "profiles", prof + ".md"), encoding="utf-8").read(3000):
                state = "komencita; ⚠ suspektita misa legaĵo" if state == "komencita" else "⚠ suspektita misa legaĵo"
        except OSError:
            pass
        q.append((not prof or n is None, n or 0, prof or st, name or st, state, part))
    q.sort(key=lambda x: (x[0], x[1], S.fold(x[3])))
    if a.tsv:
        print("rank\tstem\tname\tfacts\tstate\tlist")
        for i, (nop, n, st, name, state, part) in enumerate(q, 1):
            print(f"{i}\t{st}\t{name}\t{'' if nop else n}\t{state}\t{part}")
    else:
        for i, (nop, n, st, name, state, part) in enumerate(q, 1):
            print(f"{i:4}  {('(no profile)' if nop else f'{n:,}'):>12}  {name}  [{st}; {part}{'' if state == 'atendas' else '; ' + state}]")
    print(f"card v{v}: {len(seen)} people, {done} written, {skipped} not to be smelted, {len(q)} queued", file=sys.stderr)

if __name__ == "__main__":
    main()
