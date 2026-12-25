#!/usr/bin/env python3
"""Smelt: the pictures at the head of a biography and of its gist (the editor, 2026-11-10; on the album's faces: the photograph
alone).

    tools/smelt-portraits.py faces                      the album's portraits of the card's people, bare (no marks), cut to
                                                        smelt/portretoj/<card stem>.jpg (generated, overwriting, like a render)
    tools/smelt-portraits.py table                      smelt/PORTRETOJ.tsv: a row added for every smelt folder's card picture
                                                        not yet in it (the album face, or bingo-card/visual/rest/<stem>.jpg);
                                                        rows already there are never changed; more photos and the caricatures
                                                        are added by hand
    tools/smelt-portraits.py sharper [--write]          the album faces already in smelt/PORTRETOJ.tsv swapped for the ÖNB's
                                                        sharper copy of the same photograph (smelt/PORTRETOJ-PLIAKRAJ.tsv, from
                                                        onb-portrait-look.py «sharper»), credited to both; only rows as committed
                                                        (another sibling's uncommitted rows are left); «table» does the same for a
                                                        new folder. The card keeps the album's faces, the
                                                        biographies take the sharper ones (the editor 2026-12-09)
    tools/smelt-portraits.py gist STEM TAG [--replace]  smelt/STEM/S4-GIST-VIEW-TAG.md: the pictures, then the gist (create-only;
                                                        the gist is the writer's return and is not changed)
    /opt/homebrew/bin/python3.14 tools/smelt-portraits.py crop
                                                        each caricature of the table cut to its drawing (the blank paper round it
                                                        off, a 3% margin kept) into smelt/portretoj/karikaturoj/<file>.png
                                                        (generated, overwriting); heading() shows the cut copy where there is one,
                                                        so a drawing stands as tall as the photos beside it (the editor
                                                        2026-12-10); the drawings themselves are not touched (Pillow)

    tools/smelt-portraits.py repicture TAG [--people a,b] [--write]   the pictures and captions of finished texts (S4-VIEW,
                                                        S4-LABELLED, S4-GIST-VIEW) made anew from the table as it stands: new
                                                        pictures put in, captions renewed; nothing else touched

As a module: heading(stem, d) -> the pictures' block for a file in folder d, or "" (tools/smelt-s4-view.py puts it under the
biography's title).
PORTRETOJ.tsv: stem (the smelt folder), order, kind («foto» or «karikaturo»), file (relative to geniza/; «../caricatures/…»
for the drawings), caption (Esperanto), credit (a siglum and place where there is one), how. The photos in order, at most eleven (five until 2026-12-09),
then the caricature beside them, all one height.
Reads: bingo-card/bingo-card-v<CARD>.csv and -supplement.csv, bingo-card/visual/PORTRAITS.tsv, the album's pages (through
tools/bingo-visual.py's own finders, so a face is cut where the card's plates find it). Ezri, 2026-11-10."""
import csv, importlib.util, os, re, sys, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
CARD = "0.5.3"
TABLE = os.path.join(G, "smelt", "PORTRETOJ.tsv")
FACES = os.path.join(G, "smelt", "portretoj")
COLS = ["stem", "order", "kind", "file", "caption", "credit", "how"]
HEIGHT = 260
MAXPHOTOS = 11   # the editor 2026-12-09 20:3x (was 5, 2026-11-10)


def bv():
    spec = importlib.util.spec_from_file_location("bingo_visual", os.path.join(ROOT, "tools", "bingo-visual.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def card_rows():
    rows = list(csv.DictReader(open(os.path.join(G, "bingo-card", f"bingo-card-v{CARD}.csv"), encoding="utf-8")))
    sup = list(csv.DictReader(open(os.path.join(G, "bingo-card", f"bingo-card-v{CARD}-supplement.csv"), encoding="utf-8")))
    return rows, sup


def faces():
    """each album plate's portraits found as bingo-visual.py's plates() finds them, and cut bare"""
    from PIL import Image
    v = bv()
    os.makedirs(FACES, exist_ok=True)
    by = {}
    for r in card_rows()[0]:
        p = re.match(r"(\d+) \(PDF (\d+)\)", r["plate"])
        if p: by.setdefault((int(p.group(2)), p.group(1)), []).append(r)
    failed, n = [], 0
    for (pdf, printed), rows in sorted(by.items()):
        raw = Image.open(os.path.join(v.ALBUM, f"10019B14-{pdf - 1:04d}.jpg")).convert("RGB")
        page = v.straightened(raw)
        boxes = v.portraits(page)
        if len(boxes) < len(rows): page, boxes = raw, v.portraits(raw)
        if len(rows) == 1 and boxes: boxes = [tuple(boxes[0][:3]) + (boxes[0][3] - .011,)]
        if len(boxes) != len(rows): failed.append(f"PDF {pdf}: {len(boxes)} found, {len(rows)} on the card"); continue
        slots = {"C": boxes[0]} if len(rows) == 1 else {v.letters(b): b for b in boxes}
        if set(slots) != {r["pos"] for r in rows}:
            failed.append(f"PDF {pdf}: positions {sorted(slots)} against the card's {sorted(r['pos'] for r in rows)}"); continue
        W, H = page.size
        for r in rows:
            b = slots[r["pos"]]
            c = page.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H)))
            c.save(os.path.join(FACES, r["stem"] + ".jpg"), quality=90)
            n += 1
    print(f"{n} faces cut to {os.path.relpath(FACES, ROOT)}/")
    if failed: print("not cut:\n  " + "\n  ".join(failed))


def read_table():
    if not os.path.exists(TABLE): return []
    return list(csv.DictReader(open(TABLE, encoding="utf-8"), delimiter="\t"))


# A biography folder takes a card person's picture only under the same stem, or by a row here, checked by hand. Until
# 2026-12-07 any card stem the folder's name ended with was taken («-lemaire», «-atanasov»): Charles Lemaire got René
# Lemaire's album plate from a card row since mended (the editor, 23:5x). The rows
# below checked against the card's full_name, 2026-12-08: «atanasov» is Georgi, plate 49's «St.» a misprint (the card's
# review of 2026-11-06, item 15: the album's own prose and the ÖNB name Georgi as the Plovdiv editor of Rondiranto)
SAME_PERSON = {"fjodor-a-postnikov": "postnikov", "charles-lemaire": "lemaire", "georgi-atanasov": "atanasov",
               "anselmo-morin": "morin", "ivan-markovic-lojko": "lojko",
               # 2026-12-19 (the editor): five 0.3 folders named by the full name
               # got no album face; each checked against the card's full_name and the biography's title, the same person
               "w-h-trompeter": "trompeter", "ludwig-emil-meier": "meier", "sepulveda-cuadra": "sepulveda",
               "charles-lambert": "lambert", "otto-simon": "simon",
               # 2026-12-22 (Ezri): four of the 51 giants, checked the same way: the card's full names Adolf Schmidt (Potsdam),
               # Eduard Kühnl († 1966), Leo Belmont (Leopold Blumental), and PORTRAITS.tsv's Edgar von Wahl
               "adolf-schmidt": "schmidt", "eduard-kuhnl": "kuhnl", "belmont": "blumenthal", "wahl": "de-wahl"}

SHARP = os.path.join(G, "smelt", "PORTRETOJ-PLIAKRAJ.tsv")


def sharp():
    if not os.path.exists(SHARP): return {}
    return {r["stem"]: r for r in csv.DictReader(open(SHARP, encoding="utf-8"), delimiter="\t")}


def sharp_row(k, row, s, write):
    """row (an album face's) turned to the ÖNB copy s: the image copied to smelt/portretoj/<k>-<object>.jpg (at most 1200 px
    high), the credit both the album's and the picture archive's"""
    rel = f"smelt/portretoj/{k}-{s['object']}.jpg"
    if write and not os.path.exists(os.path.join(G, rel)):
        from PIL import Image
        im = Image.open(os.path.join(G, s["jpg"])).convert("RGB")
        if im.height > 1200: im = im.resize((round(im.width * 1200 / im.height), 1200))
        im.save(os.path.join(G, rel), quality=88)
    return dict(row, file=rel, credit=f"{row['credit']}; Aŭstra Nacia Biblioteko, Bildarkivo, {s['object']} ({s['link']})",
                how=row["how"] + f"; the picture the ÖNB's sharper copy of the same photograph, {s['size']} px (smelt/PORTRETOJ-PLIAKRAJ.tsv)")


def sharper(write):
    import subprocess
    head = subprocess.run(["git", "show", "HEAD:" + os.path.relpath(TABLE, ROOT)], cwd=ROOT, capture_output=True, text=True).stdout
    committed = set(head.split("\n"))
    sp = sharp()
    lines = open(TABLE, encoding="utf-8").read().split("\n")
    n, left = 0, []
    for i, l in enumerate(lines[1:], 1):
        c = l.split("\t")
        if len(c) != len(COLS): continue
        r = dict(zip(COLS, c))
        m = re.fullmatch(r"smelt/portretoj/([^/]+)\.jpg", r["file"])
        if not (m and m.group(1) in sp and r["credit"].startswith("SchuckAlb:")): continue
        if l not in committed: left.append(r["stem"]); continue
        lines[i] = "\t".join(sharp_row(m.group(1), r, sp[m.group(1)], write)[k] for k in COLS); n += 1
    if write: open(TABLE, "w", encoding="utf-8").write("\n".join(lines))
    print(f"{n} album faces {'swapped' if write else 'to swap (run with --write)'} for the ÖNB copy" + (f"; left, not committed: {', '.join(left)}" if left else ""))


def card_stem(stem, stems):
    return stem if stem in stems else (SAME_PERSON[stem] if SAME_PERSON.get(stem) in stems else None)


def table():
    rows, sup = card_rows()
    album = {r["stem"]: r for r in rows if re.match(r"\d+ \(PDF \d+\)", r["plate"])}
    por = {r["stem"]: r for r in csv.DictReader(open(os.path.join(G, "bingo-card", "visual", "PORTRAITS.tsv"), encoding="utf-8"), delimiter="\t")}
    rest = {f[:-4] for f in os.listdir(os.path.join(G, "bingo-card", "visual", "rest")) if f.endswith(".jpg")}
    stems = {r["stem"] for r in rows} | {r["stem"] for r in sup}
    have = read_table()
    held = {r["stem"] for r in have}
    new = []
    for stem in sorted(os.listdir(os.path.join(G, "smelt"))):
        if not os.path.isdir(os.path.join(G, "smelt", stem)) or stem in held or stem == "portretoj": continue
        k = card_stem(stem, stems | rest)   # rest/ holds pictures of people neither on the card nor in its supplement (Asada, Benoît, Gauntlett, Guillaume)
        if not k: continue
        if k in album:
            r = album[k]; pg = re.match(r"(\d+)", r["plate"]).group(1)
            if not os.path.exists(os.path.join(FACES, k + ".jpg")): print(f"{stem}: no face cut yet (run «faces»)"); continue
            cap = " / ".join(s.strip() for s in r["caption"].split("/"))
            row = {"stem": stem, "order": "1", "kind": "foto", "file": f"smelt/portretoj/{k}.jpg", "caption": f"la albumo de Schuck: «{cap}»",
                   "credit": f"SchuckAlb:{pg}", "how": f"the card's album face (smelt-portraits.py faces), plate {r['plate']}, {r['pos']}"}
            new.append(sharp_row(k, row, sharp()[k], True) if k in sharp() else row)
        elif k in rest:
            p = por.get(k, {})
            new.append({"stem": stem, "order": "1", "kind": "foto", "file": f"bingo-card/visual/rest/{k}.jpg", "caption": p.get("caption", ""),
                        "credit": p.get("credit", ""), "how": "the card's picture outside the album (bingo-visual.py --cut, PORTRAITS.tsv)"})
    exists = os.path.exists(TABLE)
    with open(TABLE, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, COLS, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\n")
        if not exists: w.writeheader()
        for r in new: w.writerow(r)
    print(f"{os.path.relpath(TABLE, ROOT)}: {len(new)} rows added, {len(have)} kept: " + ", ".join(r["stem"] for r in new))


def cut_path(file):
    """where crop() puts a caricature's copy cut to its drawing"""
    return os.path.join(FACES, "karikaturoj", os.path.splitext(os.path.basename(file))[0] + ".png")


def crop():
    from PIL import Image
    os.makedirs(os.path.join(FACES, "karikaturoj"), exist_ok=True)
    for r in read_table():
        if r["kind"] != "karikaturo": continue
        im = Image.open(os.path.join(G, r["file"]))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA"); bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.getchannel("A")); im = bg
        im = im.convert("RGB")
        # the drawing's box: the rows and columns with at least two pixels darker than 200 (a generated drawing's paper is a
        # light grey down to 203, which a plain bounding box takes as drawing)
        g = im.convert("L"); px = g.load()
        cols = [x for x in range(g.width) if sum(1 for y in range(0, g.height, 2) if px[x, y] < 200) >= 2]
        rows = [y for y in range(g.height) if sum(1 for x in range(0, g.width, 2) if px[x, y] < 200) >= 2]
        if not cols or not rows: print(f"{r['stem']}: {r['file']}: blank, left"); continue
        box = (cols[0], rows[0], cols[-1] + 1, rows[-1] + 1)
        m = round(0.03 * max(box[2] - box[0], box[3] - box[1]))
        box = (max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m))
        out = cut_path(r["file"])
        im.crop(box).save(out)
        print(f"{r['stem']}: {im.size[0]}×{im.size[1]} → {box[2] - box[0]}×{box[3] - box[1]}  {os.path.relpath(out, G)}")


# A smelt run in a folder whose pictures are another person's (2026-12-21, the editor): Georgo Davidov's
# smelt 2026-12-14s sits in smelt/davidov/, whose PORTRETOJ rows are Jonko Davidov's album face; his views showed Jonko's
# photo under Georgo's name. A run named here gets no pictures from its folder's rows (none on file for Georgo).
# 2026-12-24: Georgo has a folder of his own, smelt/georgo-davidov/ (the editor: Jonko is the card's man), so no run needs it now
NOT_THE_FOLDERS_PERSON = {}


def heading(stem, d, part="all", tag=None):
    """the pictures of smelt/<stem>/ as a row of images, one height, and a line of captions under them; "" if none, or if
    the run (tag) is another person's than the folder's pictures (NOT_THE_FOLDERS_PERSON).
    part «all» (the gists: every picture at the top), «top» (the full biography's head: the first photo and the caricature),
    «end» (the full biography's other photos, after its text) (the editor, 2026-12-07 21:3x)"""
    if (stem, tag) in NOT_THE_FOLDERS_PERSON: return ""
    rows = [r for r in read_table() if r["stem"] == stem]
    photos = sorted((r for r in rows if r["kind"] == "foto"), key=lambda r: int(r["order"]))[:MAXPHOTOS]
    cars = sorted((r for r in rows if r["kind"] == "karikaturo"), key=lambda r: int(r["order"]))[:1]
    first = 1
    if part == "top": pics = photos[:1] + cars
    elif part == "end": pics, first = photos[1:], len(photos[:1] + cars) + 1
    else: pics = photos + cars
    if not pics: return ""
    imgs, caps = [], []
    # no caption with English or our working notes leaves the table (2026-12-24; smelt_links_check.english_caption)
    sys.path.insert(0, os.path.join(ROOT, "tools")); import smelt_links_check as LC
    for i, r in enumerate(pics, first):
        en = LC.english_caption(f"{r['caption']} ({r['credit']})")
        if en: sys.exit(f"refusing, English in a caption of {os.path.relpath(TABLE, G)}: {stem} {r['kind']} {r['order']}: {', '.join(en)}")
        f = os.path.normpath(os.path.join(G, r["file"]))
        if r["kind"] == "karikaturo" and os.path.exists(cut_path(r["file"])): f = cut_path(r["file"])
        src = urllib.parse.quote(os.path.relpath(f, d))
        alt = r["caption"].replace('"', "'")
        imgs.append(f'<img src="{src}" alt="{alt}" height="{HEIGHT}">')
        what = "karikaturo" if r["kind"] == "karikaturo" else "foto"
        caps.append((i, f"{what}: {r['caption']}" + (f" ({r['credit']})" if r["credit"] else "")))
    # several captions as a numbered list, one a line, numbered on from the head's pictures (2026-12-10, the editor: ruled that in the
    # smelt the captions of the additional pictures are set as a numbered list and not as a continuous paragraph, then the editor then
    # asked for the gists to be set as a list too, for legibility); a lone caption stays one line
    lead = "**Pliaj portretoj**\n\n" if part == "end" else ""
    if len(caps) > 1:
        return lead + "<p>" + " ".join(imgs) + "</p>\n\n" + "\n".join(f"{i}. *{c}*" for i, c in caps) + "\n"
    return lead + "<p>" + " ".join(imgs) + "</p>\n\n*" + "; ".join(f"{i}. {c}" for i, c in caps) + ".*\n"


def gist(stem, tag):
    d = os.path.join(G, "smelt", stem)
    src = open(os.path.join(d, f"S4-GIST-{tag}.md"), encoding="utf-8").read()
    h = heading(stem, d, tag=tag)
    m = re.search(r"^# La (?:mallonga|skiza) biografio de (.+)$", src, re.M)
    # smelt/TITOLOJ.tsv wins over the writer's own title (2026-12-07, the editor: in biographies, titles included, people are named by their full name)
    tp0 = os.path.join(G, "smelt", "TITOLOJ.tsv")
    ruled = next((r[1] for r in (l.split("\t") for l in open(tp0, encoding="utf-8").read().split("\n")[1:] if l.strip())
                  if r[0] == stem), None) if os.path.exists(tp0) else None
    if m: first, rest_ = f"# La skiza biografio de {ruled or m.group(1).strip()}", src[m.end():]
    else:
        # a gist of the periods route is filed under «# Return: …» with no title of its own: the title from smelt/TITOLOJ.tsv
        tp = os.path.join(G, "smelt", "TITOLOJ.tsv")
        name = next((r[1] for r in (l.split("\t") for l in open(tp, encoding="utf-8").read().split("\n")[1:] if l.strip())
                     if r[0] == stem), None) if os.path.exists(tp) else None
        if not name: sys.exit(f"{stem}: the gist has no title and smelt/TITOLOJ.tsv no row; no gist view made")
        first = f"# La skiza biografio de {name}"
        rest_ = "\n" + re.sub(r"\A# Return: [^\n]*\n+(`\[[^\n]*\]`\n+)?", "", src)
    # A «Post la morto» part that tells the death itself was the parts tool's fault, fixed 2026-11-10 (smelt_parts: «Post 1914»
    # read as after the death; Krumpholc and Georgi Atanasov, whose gists were briefed with it): its heading dropped in the
    # reading copy, so the last years stay in «La vivo»; the gist itself is not changed
    pm = re.search(r"^## Post la morto\s*\n(.*?)(?=^## |\Z)", rest_, re.M | re.S)
    if pm and re.search(r"\bmortis\b", pm.group(1)) and not re.search(r"\bpost (?:lia|ŝia) morto\b", pm.group(1)):
        rest_ = rest_[:pm.start()] + pm.group(1) + rest_[pm.end():]
    out = (f"`[tools/smelt-portraits.py el S4-GIST-{tag}.md: la titolo «La skiza biografio de …» (la redaktoro, 2026-11-10), kaj la bildoj de "
           f"{os.path.relpath(TABLE, G)} sub ĝi, kie ili estas; la teksto mem senŝanĝa.]`\n\n" + first + "\n\n" + h + rest_)
    p = os.path.join(d, f"S4-GIST-VIEW-{tag}.md")
    with open(p, "w" if "--replace" in sys.argv else "x", encoding="utf-8") as fh: fh.write(out)
    print(f"{os.path.relpath(p, ROOT)}: «{first[2:]}», {h.count('<img ')} pictures")


PICS = re.compile(r"(?:\*\*Pliaj portretoj\*\*\n\n)?<p>(?:<img [^>\n]*> ?)+</p>\n\n(?:(?:\d+\. \*[^\n]*\n)+|\*\d+\. [^\n]*\n)")


def repicture(tag, only, write):
    """2026-12-24: the captions of the finished biographies renewed from the table (the editor), and
    pictures added to it since put in: the head's block under the title, the others before «## 2.», as smelt-s4-view.py places them"""
    n, odd = 0, []
    for stem in sorted(os.listdir(os.path.join(G, "smelt"))):
        d = os.path.join(G, "smelt", stem)
        if (only and stem not in only) or not os.path.isdir(d): continue
        for kind in ("S4-VIEW", "S4-LABELLED", "S4-GIST-VIEW"):
            p = os.path.join(d, f"{kind}-{tag}.md")
            if not os.path.exists(p): continue
            t = open(p, encoding="utf-8").read(); gistv = kind == "S4-GIST-VIEW"
            top = heading(stem, d, "all" if gistv else "top", tag); end = "" if gistv else heading(stem, d, "end", tag)
            cut = len(t) if gistv else t.find("\n## 2. ")
            body, tail = (t, "") if gistv else (t[:cut], t[cut:])
            h = re.search(r"(?m)^## ", body); b = PICS.search(body)
            ti = re.search(r"(?m)^# La skiza biografio de .*\n", body) if gistv and top and not PICS.search(body) else None
            if ti:   # a gist made before its person had a picture in the table: under the title
                u = body[:ti.end()] + "\n" + top + "\n" + body[ti.end():].lstrip("\n"); n += 1; print(f"{stem} {kind}: 0 pictures, now {u.count('<img ')}")
                if write: open(p, "w", encoding="utf-8").write(u)
                continue
            if not top or cut < 0 or not b or not h or b.start() > h.start():
                if top or PICS.search(t): odd.append(f"{stem} {kind}")
                continue
            new = body[:b.start()] + top + body[b.end():]
            at = b.start() + len(top); new = new[:at] + PICS.sub("", new[at:])
            if end: new = new.rstrip("\n") + "\n\n" + end
            elif new != body: new = new if new.endswith("\n") or not body.endswith("\n") else new + "\n"
            u = new + tail
            strip = lambda x: re.sub(r"\s+", " ", PICS.sub("", x))
            if strip(u) != strip(t): sys.exit(f"refusing: {stem} {kind}: words outside the pictures would change")
            if u == t: continue
            n += 1; print(f"{stem} {kind}: {t.count('<img ')} pictures, now {u.count('<img ')}")
            if write: open(p, "w", encoding="utf-8").write(u)
    print(n, "files", "written" if write else "to write (--write)", "; not placed, look:", odd or "none")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if a == ["faces"]: faces()
    elif a == ["table"]: table()
    elif a == ["sharper"]: sharper("--write" in sys.argv)
    elif a == ["crop"]: crop()
    elif len(a) >= 2 and a[0] == "repicture":
        repicture(a[1], set(sys.argv[sys.argv.index("--people") + 1].split(",")) if "--people" in sys.argv else None, "--write" in sys.argv)
    elif len(a) == 3 and a[0] == "gist": gist(a[1], a[2])
    else: sys.exit(__doc__)
