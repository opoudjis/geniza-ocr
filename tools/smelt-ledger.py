#!/usr/bin/env python3
"""smelt-ledger.py — the resmelt ledger: what a smelt read and wrote, left on disk by key, so that the next resmelt can keep by
tool the episodes and sentences whose lines have not changed (Fable's mechanism 2, geniza/ocr/method/RESMELT-EFFICIENCY-FABLE-
2026-11-16.md, keep more of the intermediate results stored on disk; the editor 2026-11-16 12:3x; promised for batch 1
and not built; the editor 2026-11-17 17:3x).

    python3 tools/smelt-ledger.py TAG [STEM …] [--check]

For each smelted person of TAG (a folder smelt/<stem>/ with S4-RETURN-<TAG>.md; all of them when no STEM is named), it reads
PROFILE-FROZEN-<TAG>.md (the lines the smelt read; «L» = the line's number there), S3-COMPRESSED-<TAG>.md (the tool's items G,
S, R, U, N and the reader's →), the joined S3-RETURN-<TAG>.md (the episodes E…) and S4-RETURN-<TAG>.md (the biography as the
writers wrote it, its claims cited [L…]), and writes, beside them, create-only (it refuses if any exists):
  LINE-KEYS-<TAG>.tsv   L · key · place_key · place · items · the line. «key» is a hash of the line with its locator's line
                        number («, l. N») and its notes after «⟵» set aside, the match resmelt-count.py calls unchanged;
                        «place_key» a hash of its head, date, kind and object and its last «item, PDF n» or «item, ¶ n», so a
                        line reworded at the same place can be paired with its old self. Both survive a harvest; L does not.
  EPISODES-<TAG>.tsv    episode · title · date · items · L · keys · groups · sentences · last_read · brief. Its lines through
                        the items it cites (a span through its members); «sentences» the biography's sentences citing any of its
                        lines; «last_read» the tag that read it (here TAG, «new»); «brief» the S3 brief's file and hash.
  SENTENCES-<TAG>.tsv   section · paragraph · sentence · L · keys · episodes · repaired · text. The biography AS PUBLISHED,
                        sentence by sentence, in order: the writers' return with the repair pass's S4-REPAIR-<TAG>.tsv applied
                        as smelt-s4-view.py applies it (each old sentence found once in part 1); the sentences of a paragraph
                        joined by one space give the paragraph back (checked); «repaired» marks a sentence from a repair.
A small profile smelted without an S3 reader (S3-SINGLES only) gets a ledger with no episodes. --again rewrites the six files.
  PARTS-<TAG>.tsv       stage · heading · years · lines: the S3 chronology's periods and the S4 sections, as cut.
  INPUTS-<TAG>.tsv      file · bytes · sha256: every file of the folder for TAG (briefs, inputs, the works and namesakes
                        readers' inputs and returns), so that identical inputs are seen by tool.
  RULINGS-<TAG>.tsv     list · no · id · verdict · L · keys · episodes · the row: the register proposals of TAG
                        (smelt/REGISTER-PROPOSALS-<TAG>*.tsv) for this person, with the episodes of the lines they cite.
--check reads only and prints what it would write. Ezri, 2026-11-17."""
import argparse, glob, hashlib, importlib.util, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
_spec = importlib.util.spec_from_file_location("resmelt_count", os.path.join(ROOT, "tools", "resmelt-count.py"))
RC = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(RC)
AGAIN = False

def h(s): return hashlib.sha1(s.encode("utf-8")).hexdigest()[:12]

def keys_of(l):
    RC.BY_PLACE = False; k = RC.loose(l)
    RC.BY_PLACE = True; p = RC.loose(l); RC.BY_PLACE = False
    place = p.split(" @ ", 1)[1] if " @ " in p else ""
    return h(k), (h(p) if place else ""), place

def ls_text(ls): return ", ".join(f"L{n}" for n in sorted(ls))

def split_sentences(par):
    """Sentences of a paragraph: after . ! ? (and a closing bracket or quote) and one space, before a capital, a digit, «, *,
    ( or [. The parts joined by one space give the paragraph back."""
    parts, a = [], 0
    for m in re.finditer(r"[.!?][\]»)*]* (?=[A-ZĈĜĤĴŜŬÀ-Þ0-9«*(\[])", par):
        # not after an initial or a short abbreviation («J. Holub», «Alf. Johnsen», «Fr. Ŝidlo», «S-ro», «n-ro», «ekz.»)
        w = re.search(r"([\w-]+)[.]$", par[a:m.start() + 1])
        if par[m.start()] == "." and w and (re.fullmatch(r"[A-ZĈĜĤĴŜŬÀ-Þ][a-zĉĝĥĵŝŭà-ÿ]{0,3}", w.group(1))
                                            or re.fullmatch(r"(?:S-r[oi]n?|S-in[oj]|F-in[oj]|D-r[oj]|n-r[oj]|ekz|k|t|vd|ĉ|p|pp|kp|ktp|resp|ed|vol)", w.group(1), re.I)):
            continue
        parts.append(par[a:m.end() - 1]); a = m.end()
    parts.append(par[a:])
    return [p for p in parts if p != ""]

def ledger(tag, stem, check):
    d = os.path.join(G, "smelt", stem)
    need = {k: os.path.join(d, f"{k}-{tag}.md") for k in ("PROFILE-FROZEN", "S3-COMPRESSED", "S3-RETURN", "S4-RETURN")}
    # a small profile smelted without an S3 reader (S3-SINGLES only) has no episodes: its ledger has lines and sentences only,
    # and its resmelt is a fresh one (Fable: proposed that the 33 small profiles be smelted afresh)
    no_s3 = not os.path.exists(need["S3-RETURN"]) and os.path.exists(os.path.join(d, f"S3-SINGLES-{tag}.md"))
    miss = [k for k, p in need.items() if not os.path.exists(p) and not (k == "S3-RETURN" and no_s3)]
    if miss: return f"{stem}: missing {', '.join(miss)}"
    outs = {k: os.path.join(d, f"{k}-{tag}.tsv") for k in ("LINE-KEYS", "EPISODES", "SENTENCES", "PARTS", "INPUTS", "RULINGS")}
    there = [p for p in outs.values() if os.path.exists(p)]
    if there and not check and not AGAIN: return f"{stem}: refusing, exists: {', '.join(os.path.basename(p) for p in there)}"
    flines = open(need["PROFILE-FROZEN"], encoding="utf-8").read().split("\n")
    frozen = {i + 1: l for i, l in enumerate(flines) if l.startswith("- $$$")}
    K = {n: keys_of(l) for n, l in frozen.items()}
    # the tool's items
    items, members = {}, {}
    comp_heads = []
    for l in open(need["S3-COMPRESSED"], encoding="utf-8"):
        hm = re.match(r"## (.+?) \((\d+) linioj\)", l)
        if hm: comp_heads.append(hm.groups())
        m = re.match(r"- (?:→ )?\*\*([GSRUN]\d+)\*\*", l)
        if not m: continue
        i = m.group(1); ids, ls = RC.ids_and_ls(l[m.end():])
        items[i] = ls; members[i] = ids - {i}
        # a second single of one kind on the same line, merged into the first's entry by smelt-compress.py (build debt m13,
        # 2026-12-08): «(ankaŭ **U2332**: …)» is that item too, with the same lines
        for x in re.findall(r"\(ankaŭ \*\*(U\d+)\*\*", l):
            items.setdefault(x, ls); members[i].discard(x)
    def resolve(i, seen=()):
        if i in seen: return set()
        out = set(items.get(i, set()))
        for j in members.get(i, ()): out |= resolve(j, seen + (i,))
        return out
    # THE READER'S OWN GROUPS (2026-11-17, found by Beauchemin's trial: an episode citing a group the S3 reader made, «G1001»,
    # not one of the tool's, was read as citing only its other lines, so it could be counted kept while a line of its group had
    # changed, and its lines never reached the resmelt's writers): section 2 of the S3 return, «G‹n›: … — L8, L6 … · nova: U2
    # (L20) kunigita kun U6 (L18)», each group with its lines and the items it took in
    if not no_s3:
        sec2 = re.search(r"(?ms)^## 2\..*?(?=^## 3\.|\Z)", open(need["S3-RETURN"], encoding="utf-8").read())
        for l in (sec2.group(0).split("\n") if sec2 else []):
            m = re.match(r"\s*(?:- )?\**(G\d+)\**:\s*", l)
            if not m or m.group(1) in items: continue
            ids, ls = RC.ids_and_ls(l[m.end():])
            items[m.group(1)] = ls; members[m.group(1)] = ids - {m.group(1)}
    line_items = {}
    for i in items:
        for n in resolve(i): line_items.setdefault(n, set()).add(i)
    # the episodes
    eps, keptfrom = [], {}
    for l in ([] if no_s3 else open(need["S3-RETURN"], encoding="utf-8")):
        m = re.match(r"\s*(?:- )?\**(E\d+)\**:\s*", l)
        if not m or any(e[0] == m.group(1) for e in eps): continue
        rest = l[m.end():].rstrip("\n")
        f = [x.strip() for x in rest.split(" · ")]
        ids, ls = RC.ids_and_ls(rest)
        for i in ids: ls |= resolve(i)
        ls = {n for n in ls if n in frozen}
        eps.append((m.group(1), f[0] if f else "", f[1] if len(f) > 1 else "", sorted(ids, key=lambda x: (x[0], int(x[1:]))), ls))
        kf = re.search(r"konservita el (\S+) (E\d+)\s*$", rest)   # an episode a resmelt kept (tools/resmelt.py s3-join)
        if kf: keptfrom[m.group(1)] = f"{kf.group(1)} (kept {rest.count('konservita el')}×, as {kf.group(2)}, carried to {tag})"
    if not eps and not no_s3: return f"{stem}: no episodes in S3-RETURN-{tag}.md"
    line_eps = {}
    for e, _, _, _, ls in eps:
        for n in ls: line_eps.setdefault(n, []).append(e)
    # the biography, sentence by sentence
    rep = os.path.join(d, f"S4-REPAIR-{tag}.tsv")
    # the biography AS PUBLISHED: the repair pass's replacements applied as smelt-s4-view.py applies them (each old sentence found
    # exactly once in part 1, before «## 2. »), so a kept sentence is the repaired one; the new texts remembered to mark them
    text = open(need["S4-RETURN"], encoding="utf-8").read()
    news = []
    if os.path.exists(rep):
        cut = text.find("\n## 2. "); body, tail = (text[:cut], text[cut:]) if cut > 0 else (text, "")
        for r in open(rep, encoding="utf-8").read().split("\n")[1:]:
            f = r.split("\t")
            if len(f) < 2 or not f[0].strip(): continue
            old_, new_ = f[0].replace("\\n", "\n"), f[1].replace("\\n", "\n")
            if body.count(old_) == 1: body = body.replace(old_, new_); news.append(new_)
        text = body + tail
    sents, s4_heads, sent_part, part = [], [], [], ""
    section, para = "", 0
    for l in text.split("\n"):
        l = l.rstrip("\n")
        if l.startswith("#"):
            section = l.lstrip("#").strip(); para = 0
            if re.match(r"## [^#]", l): part = section   # the return's part, «1. La resumo kaj la biografio», «2. Epizodoj …»
            if l.startswith(("### ", "#### ")): s4_heads.append(section)   # 2026-11-09s put the periods under «#### »
            continue
        if not l.strip() or l.startswith("`[") or l.startswith("= kalkulite"): continue
        para += 1
        ss = split_sentences(l)
        assert " ".join(ss) == l, (stem, l[:80])
        for k, s in enumerate(ss, 1):
            ls = {n for n in RC.ids_and_ls(s)[1] if n in frozen}
            ep = sorted({e for n in ls for e in line_eps.get(n, [])}, key=lambda x: int(x[1:]))
            rp = "yes" if any(s in n_ or n_ in s or (len(s) > 40 and s[:40] in n_) or (len(s) > 40 and s[-40:] in n_) for n_ in news) else ""
            sents.append((section, para, k, ls, ep, rp, s)); sent_part.append(part)
    ep_sents = {}
    for idx, (section, para, k, ls, ep, rp, s) in enumerate(sents):
        for e in ep: ep_sents.setdefault(e, []).append(f"{para}.{k}" if not section else f"{section} {para}.{k}")
    brief = os.path.join(d, f"S3-BRIEF-{tag}.md")
    bh = f"S3-BRIEF-{tag}.md {hashlib.sha256(open(brief, 'rb').read()).hexdigest()[:16]}" if os.path.exists(brief) else ""
    # the register proposals of the tag for this person
    rul = []
    for pf in sorted(glob.glob(os.path.join(G, "smelt", f"REGISTER-PROPOSALS-{tag}*.tsv"))):
        if pf.endswith("-ROWS.tsv"): continue
        raw = open(pf, encoding="utf-8").read().rstrip("\n").split("\n")
        hd = raw[0].split("\t")
        if not {"no", "id", "lines", "verdict"} <= set(hd): continue
        for r in raw[1:]:
            c = dict(zip(hd, r.split("\t")))
            if re.sub(r"-[A-Z]+[\d.]+$", "", c.get("id", "")) != stem: continue
            ls = {n for n in RC.ids_and_ls(c.get("lines", ""))[1] if n in frozen}
            ep = sorted({e for n in ls for e in line_eps.get(n, [])}, key=lambda x: int(x[1:]))
            rul.append((os.path.basename(pf), c.get("no", ""), c["id"], c.get("verdict", ""), ls, ep, r.replace("\t", " ¦ ")))
    files = sorted(f for f in glob.glob(os.path.join(d, f"*{tag}*")) if os.path.isfile(f) and f not in outs.values())
    def tsv(path, header, rows):
        body = "\t".join(header) + "\n" + "".join("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in r) + "\n" for r in rows)
        if not check:
            with open(path, "w" if AGAIN else "x", encoding="utf-8") as fh: fh.write(body)
        return len(rows)
    n = {}
    n["LINE-KEYS"] = tsv(outs["LINE-KEYS"], ["L", "key", "place_key", "place", "items", "line"],
                         [(L, *K[L], ", ".join(sorted(line_items.get(L, ()), key=lambda x: (x[0], int(x[1:])))), frozen[L]) for L in sorted(frozen)])
    n["EPISODES"] = tsv(outs["EPISODES"], ["episode", "title", "date", "items", "L", "keys", "groups", "sentences", "last_read", "brief"],
                        [(e, t, dt, ", ".join(ids), ls_text(ls), ", ".join(K[x][0] for x in sorted(ls)),
                          ", ".join(i for i in ids if i[0] in "GS"), "; ".join(ep_sents.get(e, [])), keptfrom.get(e, f"{tag} (new)"), bh) for e, t, dt, ids, ls in eps])
    n["SENTENCES"] = tsv(outs["SENTENCES"], ["section", "paragraph", "sentence", "L", "keys", "episodes", "repaired", "text", "part"],
                         [(sec, p, k, ls_text(ls), ", ".join(K[x][0] for x in sorted(ls)), ", ".join(ep), rp, s, sp) for (sec, p, k, ls, ep, rp, s), sp in zip(sents, sent_part)])
    n["PARTS"] = tsv(outs["PARTS"], ["stage", "heading", "years", "lines"],
                     [("S3", hd, (re.search(r"\d{4}\s*[–-]\s*\d{4}|\d{4}", hd) or [""])[0], ln) for hd, ln in comp_heads]
                     + [("S4", s, (re.search(r"\((\d{4}\s*[–-]\s*\d{4}|\d{4})\)", s) or ["", ""])[1], "") for s in s4_heads])
    n["INPUTS"] = tsv(outs["INPUTS"], ["file", "bytes", "sha256"],
                      [(os.path.basename(f), os.path.getsize(f), hashlib.sha256(open(f, "rb").read()).hexdigest()) for f in files])
    n["RULINGS"] = tsv(outs["RULINGS"], ["list", "no", "id", "verdict", "L", "keys", "episodes", "row"],
                       [(lst, no, i, v, ls_text(ls), ", ".join(K[x][0] for x in sorted(ls)), ", ".join(ep), row) for lst, no, i, v, ls, ep, row in rul])
    cited = {x for s in sents for x in s[3]}
    in_eps = {x for e in eps for x in e[4]}
    return (f"{stem}: {len(frozen)} lines, {len(eps)} episodes ({len(in_eps)} lines in them), {len(sents)} sentences "
            f"({len(cited)} lines cited, {len(cited - in_eps)} of them in no episode), {n['RULINGS']} rulings, {n['INPUTS']} input files"
            + (" [check: nothing written]" if check else ""))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("stems", nargs="*"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--again", action="store_true", help="rewrite this tool's own six files of the tag (after a fix to the tool)")
    a = ap.parse_args()
    global AGAIN; AGAIN = a.again
    stems = a.stems or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(G, "smelt", "*", f"S4-RETURN-{a.tag}.md")))
    if not stems: sys.exit(f"no smelted person for {a.tag}")
    bad = 0
    for s in stems:
        r = ledger(a.tag, s, a.check)
        print(r); bad += ("missing" in r or "refusing" in r or "no episodes" in r)
    print(f"{len(stems) - bad} of {len(stems)} people" + (" checked" if a.check else " written"))

if __name__ == "__main__":
    main()
