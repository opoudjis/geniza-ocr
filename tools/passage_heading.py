"""THE HEADING ABOVE A PASSAGE (build debt r18 and r19, 2026-12-08; the dress runbook, «Not built yet» of 2026-11-04: «the
passage of a letter or of a part of a collected work cuts off its heading, so the date and the addressee go unjudged
(«pasaĝo nesufiĉa», most dates in OV and in Zamenhof's works; F2). The excerpt should carry the heading or marker above the
anchor: the «[DOKUMENTO …]» line, a letter's «Nr. N …», a section's title»). Used by dowse-accuracy-prep.py (the accuracy
check's passages) and ourdocs-locate.py (the our-documents pass's page text).

  heading_above(lines, i)      the nearest heading at or above line i: a marker of tools/letters-annotate.py
                               («[DOKUMENTO …]», «[REDAKTORO …]»), else a section's title («=== section N: T ===», a bare
                               number's title followed by its next line), else a letter's «Nr. N» / «N-ro N»; -> (j, text)
                               or None. Searched only within BACK lines.
  Copies(paths).find(words)    the line of the readers' copies where the normalised anchor stands, and its heading:
                               -> (path, line index, (j, text)) or None. Copies without any heading line are skipped, so
                               a periodical's texts cost nothing.
Ezri, 2026-12-08."""
import bisect, re

MARK = re.compile(r"^\[(?:DOKUMENTO|REDAKTORO)\b")
SECTION = re.compile(r"^=== section \d+: (.*?) ===\s*$")
LETTER = re.compile(r"^\s*(?:Nr\.|N-ro|No\.)\s*\d+\b")
SKIP = re.compile(r"^=== (?:¶|page) \d+ ===\s*$|^⟦PDF-paĝo \d+⟧\s*$")
BACK = 400


def heading_above(lines, i):
    for j in range(min(i, len(lines) - 1), max(-1, i - BACK), -1):
        x = lines[j].strip()
        if not x or SKIP.match(x): continue
        if MARK.match(x): return j, x
        m = SECTION.match(x)
        if m and m.group(1).strip():
            t = m.group(1).strip()
            # a bare number or the Tekstaro's end mark («1.», «OV V.56»): the title is the next text line
            if re.fullmatch(r"[\dIVXLC]+\.?|OV V\.\d+", t):
                nxt = next((y.strip() for y in lines[j + 1:j + 6] if y.strip() and not SKIP.match(y.strip()) and not MARK.match(y.strip())), "")
                if nxt: return j, f"{x} {nxt[:200]}"
            return j, x
        if LETTER.match(x): return j, x[:200]
    return None


class Copies:
    """The readers' copies of a source, read once; a copy with no heading line is left out."""

    def __init__(self, paths, norm):
        self.norm, self.copies = norm, []
        for p in paths:
            try: lines = open(p, encoding="utf-8", errors="replace").read().split("\n")
            except OSError: continue
            if not any(MARK.match(x) or SECTION.match(x) for x in lines): continue
            # one string, each line's words followed by one space, so that an anchor running across lines is found too
            starts, buf, pos = [], [" "], 1
            for x in lines:
                n = norm(x).strip(); starts.append(pos)
                if n: buf.append(n + " "); pos += len(n) + 1
            self.copies.append((p, lines, starts, "".join(buf)))

    def find(self, words):
        """words: the anchor's normalised words. Its first eight, else five, else a middle five, sought in each copy."""
        if not self.copies or not words: return None
        tries = [words[:8], words[:5], words[len(words) // 2: len(words) // 2 + 5]]
        for w in tries:
            if len(w) < 3: continue
            q = " " + " ".join(w) + " "
            for p, lines, starts, text in self.copies:
                k = text.find(q)
                if k >= 0:
                    i = bisect.bisect_right(starts, k + 1) - 1
                    return p, i, heading_above(lines, i)
        return None
