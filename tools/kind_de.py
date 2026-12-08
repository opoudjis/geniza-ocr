#!/usr/bin/env python3
"""«de NOMO» in a kind field: of him, by him, or of a body? The rule by tool (build debt m8, second half; the smelt
runbook l. 245: «a rule for the ambiguous «de» patterns of ocr/method/KIND-DE-CENSUS-2026-10-30.md (Ezri's tracker, sorted
by tool; only what a tool cannot settle goes to the editor)»; the editor, 2026-10-30).

    sense(obj, name)  -> "of" | "by" | "body" | "rel" | None      the «de NOMO» of one kind's object, None where the tool cannot tell
    tools/kind_de.py --measure                            the census's population sorted by the rule (read-only)

The rule, in order, on the word before «de» (the census's DE pattern, quotations set aside by factline.unquoted):
  1. a body or an office («membrolisto», «delegito», «kongreso»): body;
  2. a title before «de» (the quotation set aside leaves «… de de NOMO»; or a capitalised word not at the object's start,
     «Wörterbuch Esperanto-Deutsch de JÜRGENSEN», «Fundamento de Esperanto de ZAMENHOF»): by, the title's author;
  3. a work or image about him, or an act done to him («nekrologo», «portreto», «elekto», «nomumo»): of;
  4. a work, a saying or an act of his («letero», «propono», «parolado», «vizito», «decido»), or a passive participle
     («citita de», «tradukita de», «elektita de»): by;
  4a. a relation of kin or office («anstataŭanto», «posteulo», «frato»): rel;
  5. else None: the reader, or the editor, decides by context.
Ezri, 2026-12-08."""
import glob, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factline as FL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "published", "heterophony-resources", "geniza")
_UP = "A-ZÀ-ÖØ-Þ" + "".join(chr(c) for c in range(0x100, 0x250) if chr(c).isupper())
DE = re.compile(rf"(\w+)\s+de\s+(?:la\s+)?([{_UP}]{{2,}}(?:[ '-][{_UP}]{{2,}})*)")
# the census's three lists (tools/kind-de-census.py, 2026-10-30), with the acts added 2026-12-08
BODY = {"membrolisto", "kongreso", "komitato", "kunsido", "divizio", "reprezentanto", "delegito", "asocio", "grupo", "klubo",
        "societo", "sekcio", "estraro", "prezidanto", "vicprezidanto", "sekretario", "kasisto", "membro", "membroj", "filio",
        "ligo", "federacio", "konsulo", "fako", "fakoj", "kongresanoj", "kongresano", "listo", "jarlibro", "organo", "oficejo",
        "konsilantaro", "akademio", "lingva", "komitatano", "kunveno", "jarkunveno", "festo", "ekspozicio", "biblioteko",
        "kurso", "kursoj", "lernejo", "universitato", "fondaĵo", "kaso", "redakcio", "redaktoro", "eldonejo", "gazeto"}
ABOUT = {"nekrologo", "nekrologio", "biografio", "portreto", "foto", "fotografaĵo", "bildo", "busto", "tombo", "monumento",
         "memoro", "jubileo", "morto", "naskiĝtago", "omaĝo", "laŭdo", "karikaturo", "medalo", "statuo",
         # acts done to him (2026-12-08)
         "elekto", "reelekto", "nomumo", "nomumado", "honorigo", "forpaso", "funebro", "enterigo", "entombigo", "eksigo",
         "eksigado", "eksskribo", "aresto", "malliberigo", "ekzilo", "persekuto", "memorfesto", "datreveno", "vizaĝo",
         "fotografio", "portretoj", "bildoj", "nekrologoj", "biografioj", "kondolenco", "gratulo", "gratuloj", "geedziĝo", "ekzameno", "nomo", "nomoj"}
BY = {"letero", "leteroj", "artikolo", "artikoloj", "verko", "verkoj", "libro", "propono", "parolado", "poemo", "poemoj",
      "traduko", "recenzo", "raporto", "prelego", "broŝuro", "vortaro", "gramatiko", "lernolibro", "antaŭparolo",
      "romano", "dramo", "komedio", "novelo", "rakonto", "versaĵo", "kanto", "himno", "alvoko", "cirkulero", "manifesto",
      "deklaracio", "projekto", "sistemo", "metodo", "respondo", "telegramo", "mesaĝo", "diskurso", "teatraĵo",
      # a saying or an act of his (2026-12-08)
      "vizito", "alparolo", "prezento", "opinio", "aserto", "asertoj", "demando", "peto", "decido", "invito", "oferto",
      "donaco", "subskribo", "desegnaĵo", "muziko", "komponaĵo", "deklaro", "protesto", "plendo", "rezolucio", "programo",
      "sugesto", "sugestoj", "ideo", "ideoj", "teorio", "skemo", "plano", "eksperimento", "kalkulo", "statistiko", "noto",
      "notoj", "kartoj", "poŝtkarto", "salutoj", "saluto", "vortoj", "frazo", "citaĵo", "admono", "averto", "kritikoj",
      "propagando", "laboro", "laboroj", "eltrovo", "invento", "lingvo", "lingvoprojekto", "reformo", "reformoj",
      "parolo", "paroladoj", "prelegoj", "tradukoj", "rakontoj", "versaĵoj", "kantoj", "libroj", "broŝuroj", "recenzoj",
      "proponoj", "poezio", "poezioj", "teksto", "tekstoj", "tezo", "tezoj", "vojaĝo", "vojaĝoj", "agado", "danko", "dankoj"}
# a person's relation to him, kin or office («anstataŭanto de», «posteulo de», «frato de»): neither of nor by
ROLE = {"anstataŭanto", "posteulo", "antaŭulo", "agento", "frato", "fratino", "filo", "filino", "edzo", "edzino", "patro",
        "patrino", "nevo", "nevino", "kuzo", "kuzino", "bofrato", "bopatro", "amiko", "amikino", "disĉiplo", "lernanto",
        "helpanto", "kunlaboranto", "kunlaborantoj", "heredanto", "heredantoj", "vidvino", "parenco", "parencoj"}


def sense(obj, name=None):
    """The «de NOMO» of one kind's object (its first, or the one naming NAME): "of", "by", "body", or None."""
    o = FL.unquoted(obj)
    for m in DE.finditer(o):
        if name and m.group(2) != name.upper(): continue
        w = m.group(1)
        lw = w.lower()
        if lw in BODY: return "body"
        if lw == "de": return "by"                               # «recenzo de «…» de LESEVIČ»: the title's author
        if w[:1].isupper() and m.start(1) > 0 and lw not in ABOUT | BY: return "by"   # a title's last word
        if lw in ABOUT: return "of"
        if lw in BY or re.search(r"(?:it|at|ot)aj?$", lw): return "by"   # «citita de X»: by X
        if lw in ROLE: return "rel"
        return None
    return None


def measure():
    c, rest = Counter(), Counter()
    for p in sorted(glob.glob(os.path.join(G, "profiles", "by-source", "*-dowse.md"))):
        for l in open(p, encoding="utf-8"):
            if not l.startswith("- $$$") or "⟦kopio el" in l: continue
            f = FL.fields(l)
            if not f or not f.get("kind"): continue
            for head in f["kind"].strip("{}").split(";"):
                k, _, obj = head.strip().lstrip("+").partition(":")
                if not obj or k.strip() in ("kun", "far", "sugestas"): continue
                for m in DE.finditer(FL.unquoted(obj)):
                    s = sense(obj, m.group(2))
                    c[s] += 1
                    if s is None: rest[m.group(1).lower()] += 1
    n = sum(c.values())
    print(f"{n:,} «de NOMO»: " + ", ".join(f"{k or 'undecided'} {v:,} ({v / n:.0%})" for k, v in c.most_common()))
    print("the undecided, by the word before «de» (the 30 commonest): " + ", ".join(f"{w} {v}" for w, v in rest.most_common(30)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--measure"]: measure()
    else: sys.exit(__doc__)
