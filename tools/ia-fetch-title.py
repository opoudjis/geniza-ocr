#!/usr/bin/env python3
"""ia-fetch-title — fetch a periodical run from archive.org by title, text layers first.

    tools/ia-fetch-title.py "germana esperantisto" --out <dir> [--until 1914] [--pdfs] [--limit N]

WHY TEXT FIRST. The venture's own Brief 18 pattern (14 Sep): text layers, then PDFs only where
wanted. A `_djvu.txt` is tens of kilobytes and answers the roster question immediately; the PDF
is tens of megabytes and answers it no better. Fetching 232 issues of PDFs at nine at night to
learn whether Grabowski is in them is the wrong order of work.

⚠ EXACT-TITLE FILTER. archive.org searches title WORDS, so «germana esperantisto» returns
`dlibra.kul.pl.48799`, which is *La Esperantisto*. Items whose title does not contain the phrase
are dropped and reported, not silently kept — an unexplained corpus three weeks later is worse
than a missing one today.

⚠ A15. Every fetched file is registered in `_INDEX.md` in the output directory, in the same run.
"""
import sys, json, time, urllib.parse, urllib.request, pathlib, re, html

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                    "(KHTML, like Gecko) Version/17.0 Safari/605.1.15"}


def get(url, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def search(title, rows=500):
    q = urllib.parse.quote(f'title:("{title}")')
    u = (f"https://archive.org/advancedsearch.php?q={q}"
         f"&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=year&fl%5B%5D=date"
         f"&rows={rows}&page=1&output=json")
    return json.loads(get(u)).get("response", {}).get("docs", [])


def files_of(ident):
    try:
        return json.loads(get(f"https://archive.org/metadata/{ident}")).get("files", [])
    except Exception:
        return []


def main():
    a = sys.argv[1:]
    title = a[0]
    out = pathlib.Path(a[a.index("--out") + 1]) if "--out" in a else pathlib.Path("./ia-" + re.sub(r"\W+", "-", title))
    until = int(a[a.index("--until") + 1]) if "--until" in a else 9999
    want_pdf = "--pdfs" in a
    limit = int(a[a.index("--limit") + 1]) if "--limit" in a else 10**6
    out.mkdir(parents=True, exist_ok=True)

    docs = search(title)
    keep, dropped = [], []
    for d in docs:
        t = str(d.get("title", "")).lower()
        y = str(d.get("year") or d.get("date") or "")[:4]
        if title.lower() not in t:
            dropped.append((d.get("identifier"), d.get("title"), y)); continue
        if y.isdigit() and int(y) > until:
            dropped.append((d.get("identifier"), f"[after {until}] " + str(d.get("title"))[:40], y)); continue
        keep.append((d.get("identifier"), y))
    print(f"  «{title}»: {len(docs)} hits · keeping {len(keep)} · dropped {len(dropped)}", file=sys.stderr)
    for i, t, y in dropped[:6]:
        print(f"    dropped {i} ({y}) — {str(t)[:60]}", file=sys.stderr)

    idx = [f"# archive.org fetch — «{title}»\n",
           f"**{len(keep)} items kept of {len(docs)} hits** (exact-title filter; year cutoff {until}). "
           f"Fetched by `tools/ia-fetch-title.py`, text layers first.\n",
           "| identifier | year | file | bytes |", "|---|---|---|---:|"]
    n = 0
    for ident, y in keep[:limit]:
        fl = files_of(ident)
        picks = [f for f in fl if f.get("name", "").endswith("_djvu.txt")]
        if want_pdf:
            picks += [f for f in fl if f.get("name", "").endswith(".pdf")][:1]
        for f in picks:
            name = f["name"]
            dest = out / f"{ident}__{name}"
            if dest.exists():
                continue
            try:
                b = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(name)}", timeout=300)
            except Exception as e:
                print(f"    FAIL {ident}/{name}: {e}", file=sys.stderr); continue
            dest.write_bytes(b)
            idx.append(f"| `{ident}` | {y} | `{name}` | {len(b):,} |")
            n += 1
            print(f"    {n:4} {ident} {y} {name} {len(b):,}", file=sys.stderr)
            time.sleep(0.4)
    (out / "_INDEX.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
    print(f"  fetched {n} files -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
