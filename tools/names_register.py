"""The names register's spellings, for the tools that file a NAME under another: profiles/NAMES-REGISTER.tsv rows of
relation «fact key», status «confirmed», whose main form is a NAME alone (no qualifier in brackets): the NAME as
written -> the NAME it is filed under (BEAUFRONT -> DE BEAUFRONT). The rows with a qualifier are the harvest's
FACT_KEYS. These rows were the harvest's ALIASES table until 2026-10-31 (the editor, 2026-10-30: to be eliminated before the next harvest); read by tools/harvest-facts.py (ALIASES, canon), tools/dowse-facts-assemble.py and
tools/name-ungarble.py. Ezri, 2026-10-31."""
import csv, os, re
REGISTER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "published", "heterophony-resources",
                        "geniza", "profiles", "NAMES-REGISTER.tsv")

def _fold(s):
    """Upper case with the accents off (Ö → O, Ŝ → S, Ł → L): the key a fact key is also matched by."""
    import unicodedata
    s = s.translate(str.maketrans({"Ø": "O", "ø": "o", "Ł": "L", "ł": "l", "Đ": "D", "đ": "d", "ß": "SS"}))
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()


class Aliases(dict):
    """The rows, NAME as written → NAME filed under; a NAME found by its letters first, then with the accents folded, where
    the folded key leads to one main form only (build debt r23, the dress runbook l. 397: «the register's fact keys match the
    NAME letter for letter, so SKEEL-GJÖRLING escaped the row for SKEEL-GJORLING»; 2026-12-08). The explicit table stands:
    no fuzzy joining beyond the accents, and a folded key two rows send to two main forms is not used. items() and len()
    give the rows as written."""
    def _folded(self):
        if not hasattr(self, "_f"):
            f = {}
            for k, v in dict.items(self):
                f.setdefault(_fold(k), set()).add(v)
            self._f = {k: next(iter(v)) for k, v in f.items() if len(v) == 1}
        return self._f
    def get(self, k, default=None):
        if dict.__contains__(self, k): return dict.__getitem__(self, k)
        return self._folded().get(_fold(k), default)
    def __contains__(self, k):
        return dict.__contains__(self, k) or _fold(k) in self._folded()
    def __getitem__(self, k):
        v = self.get(k, KeyError)
        if v is KeyError: raise KeyError(k)
        return v


def aliases():
    """{NAME as written (upper case): NAME filed under}, matched with the accents folded too (Aliases); {} if the register is
    missing."""
    if not os.path.exists(REGISTER): return Aliases()
    out = Aliases()
    for r in csv.DictReader((l for l in open(REGISTER, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        if r.get("relation") == "fact key" and (r.get("status") or "").startswith("confirmed") and not re.search(r"\(", r["main_form"] or ""):
            out[r["name"].strip().upper()] = r["main_form"].strip()
    return out
