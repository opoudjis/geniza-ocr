#!/bin/bash
# cupel-russian — cupel step C4 for a batch with Russian: the Russian passes, for the batch's NEW items only.
#
#   tools/cupel-russian.sh <new-pdf-list> <garbage-filter models dir> <rus-fullpage manifest dir (new)>
#
# WHY (2026-10-03, cupel batch 2: the Soviet Esperanto press). The order of the September replication
# (`docs/REPLICATION.md`: forced Russian readings → layout → garbage filter → Russian search), each step held to the
# batch: (1) `ocr-russian-pages.py` finds the Cyrillic pages, reads them with the Russian model, writes `RUSSIAN.json`;
# (2) `ocr-orus-pages.py` the pre-reform (`orus`) reading of every page that has a Russian one; (3) `ocr-layout-mixed.py`
# the per-page layout (`LAYOUT.json`: which pages are bi-script); (4) `ocr-rus-fullpage.py` the full-page 300 dpi re-read
# (`rusfull`, images kept in the cache); (5) `ocr-garbage-filter.py apply` — the clean Esperanto (`eo-gate`, `eo-clean`) and
# Russian (`ru-clean`) of the bi-script pages, run on a SCRATCH ROOT of links to the new items, because `apply` rewrites
# every bi-script page of the root it is given. The Russian search and the every-reading search are rebuilt by
# tools/ocr-chain.sh, which follows.
#
# SAVE AS YOU GO, RESUME (CU17, 2026-12-17, Miles; the cupel runbook's rule-0 list, «Not built yet: save-as-you-go and
# resume for C6.2's Russian passes (they restart with FROM=<n>)»; the editor's to the build-debt review): the run keeps
# `<rusfull dir>.STATE` (a line «start N <epoch>» when step N first starts, «done N <epoch>» when it ends well) and
# `<rusfull dir>.PROGRESS.txt` (the step running, rewritten at each step). THE SAME COMMAND AGAIN RESUMES: the steps marked
# done are skipped; steps 1 and 1b skip the items whose RUSSIAN.json was written since that step first started
# (`ocr-russian-pages.py --skip-since`); steps 2 and 3 skip the pages they have done (their own rule); step 4 writes only
# the pages with no rusfull reading, its manifest on a resume going to a new folder `<rusfull dir>.r<epoch>`; step 5 is
# whole and safe to repeat. FROM=<n> still starts at step n.
#
# WRITE-SET: the new items' folders under sources/ocr-rendersearch/; the rusfull manifest dir (new), and on a resume its
# `.r<epoch>` siblings; `<rusfull dir>.STATE` and `<rusfull dir>.PROGRESS.txt`. Run from the repo root.
set -euo pipefail
cd "$(dirname "$0")/.."   # to the repo root wherever it is called from (editor 2026-10-11 19:3x, sandbox model decision D)
NEW="${1:?new pdf list}"; MD="${2:?garbage-filter models dir}"; RF="${3:?rusfull manifest dir}"
# «every-page» AS A FOURTH ARGUMENT = FORCE_ALL=1 (Miles, 2026-12-25, cupel 37): the setting in front of the command is a
# command shape of its own, so the call left the approved form and could not use its process pool; Ionesov 2025 lost 185 of
# 775 pages at step 1, some 80 of them mostly Russian. The write-set is unchanged
[ "${4:-}" = every-page ] && FORCE_ALL=1
G=published/heterophony-resources/geniza; R=$G/sources/ocr-rendersearch
[ -f "$MD/ru.json" ] || { echo "no garbage-filter models in $MD (train them: ocr-garbage-filter.py train <root> <gate.json> $MD)"; exit 2; }
ST="$RF.STATE"; PG="$RF.PROGRESS.txt"
if [ -e "$RF" ] && [ ! -e "$ST" ]; then echo "exists: $RF (and no $ST to resume from)"; exit 1; fi
[ -e "$ST" ] && echo "RESUMING from $ST: $(grep -c '^done' "$ST" || true) step(s) done"
# FROM=<n> (env): start at step n — e.g. FROM=3 after a restart (cupel batch 2, 2026-10-03 04:2x: steps 1–2 done; the
# layout pass was stopped and redone once the post-1918 rule was in place). SKIP_ORUS=1: skip step 2 on a post-1918 batch — by GENRE, never by date: only texts that never quote old print, such as the
# Soviet press (docs/FAILURE-MAP.md, the standing requirement of 2026-10-03 that Russian orthography is decided per page).
FROM="${FROM:-1}"
# THE INTERPRETER (the cupel runbook's C6.2 «Not built yet: the driver choosing its interpreter»; built 2026-12-17, Miles,
# the editor to the debt review's step 2, CU1): the shell's python3 (3.15) has no numpy and step 3 dies without it,
# so the run needed a folder first on PATH linking python3 to 3.14. Now every step runs under the first of python3 and
# /opt/homebrew/bin/python3.14 that imports numpy, and says which.
PY=python3
python3 -c 'import numpy' 2>/dev/null || { [ -x /opt/homebrew/bin/python3.14 ] && PY=/opt/homebrew/bin/python3.14; }
echo "python: $PY"
done_() { [ -e "$ST" ] && grep -q "^done $1 " "$ST"; }
begin() {   # begin <step> <title>: the step's first start kept; the progress file rewritten
  grep -q "^start $1 " "$ST" 2>/dev/null || echo "start $1 $(date +%s)" >> "$ST"
  printf 'cupel-russian %s: step %s · %s · since %s\n' "$RF" "$1" "$2" "$(date '+%F %T')" > "$PG"
  echo "=== $1 · $2 $(date '+%T')"
}
since() { grep "^start $1 " "$ST" | head -1 | cut -d' ' -f3; }
finish() { echo "done $1 $(date +%s)" >> "$ST"; }
want() { [ "$FROM" -le "$2" ] && ! done_ "$1"; }   # want <step label> <step number>
if want 1 1; then begin 1 "RUSSIAN PAGES"
  "$PY" -W ignore tools/ocr-russian-pages.py "$R" --pdfs "$NEW" --jobs 10 --skip-since "$(since 1)" 2>&1 | tail -3; finish 1; fi
# 1b · FORCED RUSSIAN READINGS (2026-10-03, cupel batch 2's first G5 failed 5/40 and 8/40: step 1 reads only the pages
# its candidate rule picks, and passed over 1,126 bi-script pages, whose Cyrillic names were then never read). September's
# replication has the step (docs/REPLICATION.md, «FORCED RUSSIAN READINGS: --all-pages»); it was left out here.
# FORCE_ALL=1 reads EVERY page of the batch's items with the Russian model (the accept rule unchanged: a mixed page is never
# swapped whole). Default for a batch with Russian: set FORCE_ALL=1.
if [ -n "${FORCE_ALL:-}" ] && want 1b 1; then
  ITEMS="=$(while read -r pdf; do [ -n "$pdf" ] || continue; s="$(basename "$pdf")"; printf '%s,' "${s%.*}"; done < "$NEW" | sed 's/,$//')"
  begin 1b "FORCED RUSSIAN READINGS, every page"
  "$PY" -W ignore tools/ocr-russian-pages.py "$R" --pdfs "$NEW" --jobs 10 --all-pages "$ITEMS" --skip-since "$(since 1b)" 2>&1 | tail -3; finish 1b
fi
if [ -z "${SKIP_ORUS:-}" ] && want 2 2; then begin 2 "ORUS"
  "$PY" -W ignore tools/ocr-orus-pages.py "$R" --pdfs "$NEW" --jobs 10 2>&1 | tail -3; finish 2; fi
if want 3 3; then begin 3 "LAYOUT"
  "$PY" -W ignore tools/ocr-layout-mixed.py "$R" --pdfs "$NEW" --jobs 10 2>&1 | tail -3; finish 3; fi
if want 4 4; then begin 4 "RUSFULL"
  OUT="$RF"; [ -e "$RF" ] && OUT="$RF.r$(date +%s)"   # a resume: the tool writes only the pages still missing, its manifest anew
  OMP_THREAD_LIMIT=1 "$PY" -W ignore tools/ocr-rus-fullpage.py --root "$R" --pdfs "$NEW" --out "$OUT" --jobs 10 2>&1 | tail -2; finish 4; fi
if want 5 5; then begin 5 "GARBAGE FILTER on the new items alone"
  T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
  while read -r pdf; do [ -n "$pdf" ] || continue; s="$(basename "$pdf")"; s="${s%.*}"
    [ -d "$R/$s" ] && { ln -s "$PWD/$R/$s" "$T/$s"; [ -f "$R/$s.txt" ] && ln -s "$PWD/$R/$s.txt" "$T/$s.txt"; }; done < "$NEW"
  "$PY" -W ignore tools/ocr-garbage-filter.py apply "$T" "$MD" 2>&1 | tail -2; finish 5; fi
printf 'cupel-russian %s: DONE %s\n' "$RF" "$(date '+%F %T')" > "$PG"
echo "=== DONE $(date '+%T')"
