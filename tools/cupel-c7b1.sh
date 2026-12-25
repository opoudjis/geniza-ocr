#!/bin/bash
# PROCEDURE (2026-12-11): geniza/ocr/method/CUPEL-BATCH-RUNBOOK-2026-12-11.md or CUPEL-RERUN-RUNBOOK-2026-12-11.md; the run
# sheet named below is archived, never run from it.
# cupel-c7b1 — the run sheet's C7b.1 for one batch: the second-model passes on the batch's G2-pending items, language by
# language as the gate names them, and (--main) the items whose MAIN language the conversion did not read; as ONE repo tool
# so that no step asks (the editor 2026-10-24).
#
#   python3 tools/cupel-detach.py --log <batch-dir>/C7B1.out --pid <batch-dir>/C7B1.pid -- \
#       bash tools/cupel-c7b1.sh <batch-dir> <gate .md.json> <merged verdicts> <full PDF list> [<lang>=<stem>[,<stem>…] …]
#
# Names in a list are joined with «,» or, where a name holds a comma, with «|» (2026-11-14, cupel24a: «Por Francujo, per
# Esperanto»; the names are passed quoted, as several hold spaces). Each extra argument is a --main pass: <lang> the Tesseract model (fra, deu, ita, pol, …; «ita+lsf» for a Latino sine
# flexione item, read with ita and merged against its own list). «<lang>=@<file>» takes the stems from a file, one a line
# (an absolute path; 2026-12-12, cupel 31, R175: a long list belongs in a file, not on the command line). The pending languages come from the gate's g2_pending
# for the stems in <batch-dir>/ITEMS.txt, written to <batch-dir>/G2-<language>-<gate suffix>.stems (refused if it
# exists, so a rerun on the same gate keeps its list; a later chain's gate, C7b.3's new G2-pending items, gets its own:
# cupel18a, 2026-10-24, three items pending after the second chain). Rule 0: ocr-second-model.py skips pages already merged in the language and writes each file
# whole, so the same command again resumes; <batch-dir>/PROGRESS-<model>.txt per pass. Run detached.
# WRITE-SET: the pass's .<model>.txt, .arb.txt and SECOND-MODEL.json in sources/ocr-rendersearch/<stem>/; in <batch-dir>:
# G2-<language>-<gate suffix>.stems, G2-<model>.log, PROGRESS-<model>.txt/.log.
set -e
cd "$(dirname "$0")/.."
B=${1:?batch dir}; GATE=${2:?gate}; V=${3:?verdicts}; L=${4:?full list}; shift 4
export TMPDIR="$(cd "${TMPDIR:-/tmp}" && pwd -P)"   # the temp folder by its real path (2026-12-11; see tools/cupel-convert.sh)
G=published/heterophony-resources/geniza; R=$G/sources/ocr-rendersearch
TAG=$(basename "$GATE"); TAG=${TAG#OCR-GATE-}; TAG=${TAG%-segregated.md.json}
python3 -c '
import json, os, sys
B, gate, tag = sys.argv[1], sys.argv[2], sys.argv[3]
items = {l.strip() for l in open(os.path.join(B, "ITEMS.txt"), encoding="utf-8") if l.strip()}
pend = {}
for r in json.load(open(gate)):
    if r["corpus"] in items:
        for lang in r.get("g2_pending") or []:
            pend.setdefault(lang, []).append(r["corpus"])
for lang, st in sorted(pend.items()):
    p = os.path.join(B, f"G2-{lang}-{tag}.stems")
    if not os.path.exists(p):
        # «|» between the names (2026-11-14, cupel24a): a name may hold a comma («Por Francujo, per Esperanto»)
        open(p, "x").write("|".join(sorted(st)))
    print(lang, len(st))' "$B" "$GATE" "$TAG"
code() { case $1 in french) echo fra;; german) echo deu;; spanish) echo spa;; portuguese) echo por;; italian) echo ita;;
  english) echo eng;; catalan) echo cat;; polish) echo pol;; czech) echo ces;; dutch) echo nld;; swedish) echo swe;;
  danish) echo dan;; hungarian) echo hun;; croatian) echo hrv;; *) echo "";; esac; }
for f in $B/G2-*-$TAG.stems; do
  [ -e "$f" ] || continue
  lang=$(basename "$f" -$TAG.stems); lang=${lang#G2-}; m=$(code $lang)
  [ -n "$m" ] || { echo "=== $lang: no model named here, skipped (for the editor)"; continue; }
  echo "=== $lang ($m) $(date '+%F %T')"
  python3 tools/ocr-second-model.py --gate $GATE --verdicts $V --pdfs $L --root $R --lang $m --corpus "=$(cat "$f")" \
    --files 4 --jobs 3 --progress $B/PROGRESS-$m.txt >> $B/G2-$m.log 2>&1
  tail -1 $B/G2-$m.log
done
# THE --main PASSES FROM THE DECLARATIONS (CU16, 2026-12-17, Miles; the editor's to the build-debt review): with no
# <lang>=<stems> argument, the passes are derived: each batch item's main language (ocr_text_languages.main: the declared
# main, else the language table's first), grouped by Tesseract model; Esperanto, the Cyrillic and other non-Latin
# languages (their own passes, C6.2) and a language with no model here (Ido, Occidental, Volapük: read with epo) left out;
# Latino sine flexione as «ita+lsf». Each group's stems written to <batch-dir>/MAIN-<model>-<gate suffix>.stems (kept if it
# exists) and passed as «<model>=@<file>». Arguments given by hand still win: with any, nothing is derived.
if [ $# -eq 0 ]; then
  set -- $(python3 -c '
import os, sys
sys.path.insert(0, "tools")
import ocr_text_languages as TL
B, tag = sys.argv[1], sys.argv[2]
items = sorted({l.strip() for l in open(os.path.join(B, "ITEMS.txt"), encoding="utf-8") if l.strip()})
# the Fraktur items go through C7a instead (the runbook at C7b.1; cupel 31: its 15 Fraktur German clippings)
fk = os.path.join(B, "FRAKTUR-ITEMS.txt")
frk = {l.strip() for l in open(fk, encoding="utf-8") if l.strip()} if os.path.exists(fk) else set()
if not os.path.exists(fk):
    print("MAIN: no FRAKTUR-ITEMS.txt in the batch folder: no item left to C7a", file=sys.stderr)
groups = {}
for it in items:
    m = TL.main(it)
    if not m or m == "esperanto" or m in TL.NONLATIN:
        continue
    if it in frk:
        print(f"MAIN: {it}: {m}, Fraktur, C7a reads it", file=sys.stderr); continue
    c = "ita+lsf" if m == "latino-sine-flexione" else TL.code(m)
    if not c:
        print(f"MAIN: {it}: {m}, no model here, read with epo", file=sys.stderr); continue
    groups.setdefault(c, []).append(it)
for c, st in sorted(groups.items()):
    f = os.path.abspath(os.path.join(B, f"MAIN-{c}-{tag}.stems"))
    if not os.path.exists(f):
        open(f, "x", encoding="utf-8").write("".join(s + "\n" for s in st))
    print(f"MAIN: {c} {len(st)} items -> {f}", file=sys.stderr)
    print(f"{c}=@{f}")' "$B" "$TAG")
fi
for a in "$@"; do
  m=${a%%=*}; st=${a#*=}; P=""
  # «<lang>=@<file>» (2026-12-12, cupel 31, failure map R175; the editor chose a list from a file): the stems one a line
  # in <file> (an absolute path), joined with «|»; a long list inline made the call so long that it ran inside the sandbox
  case $st in @*) st=$(grep -v '^[[:space:]]*$' "${st#@}" | paste -sd'|' -);; esac
  case $m in ita+lsf) m=ita; P="--primary latino-sine-flexione";; esac
  echo "=== --main $m $(date '+%F %T'): $st"
  python3 tools/ocr-second-model.py --gate $GATE --verdicts $V --pdfs $L --root $R --main $P --lang $m --corpus "=$st" \
    --files 2 --progress $B/PROGRESS-main-$m.txt >> $B/G2-main-$m.log 2>&1
  tail -1 $B/G2-main-$m.log
done
echo "=== C7b.1 DONE $(date '+%F %T')"
