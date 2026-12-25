#!/usr/bin/env python3
r"""works-own.py — the works that are themselves in our sources: which «verko» lines of a person stand on the work itself,
and which only mention it (the editor's ruling of 2026-12-24, smelt/WORKS-THEMSELVES-BRIEF-FOR-GARAK-2026-12-24.md).

    python3 tools/works-own.py STEM … | all [--tag 2026-12-14s] [--out DIR] [--answers DIR …]

For each «verko» line of smelt/STEM/PROFILE-FROZEN-TAG.md the quotation is found in the source's text; then
  W   the work itself: its title stands there as a heading, the person's name stands under it or at its end as a signature,
      and there is a text between or after;
  W2  the work itself: the person signs at this very place, but the title was not found as a heading;
  P   a part of a W or W2 (a proposal made in the article), or its line in the same issue's list of contents;
  A   signed by a woman of the same surname: perhaps not this person;
  D   doubtful, for a reader;
  M   a mention.
Lists of contents, book lists, advertisements and running text never count as a signature. The lines of one signature are one
work; the same title in several issues is one work in parts. Writes OWN-LINES-STEM.tsv (every line and why) and
OWN-WORKS-STEM.tsv (one row a work; its lines keyed by locator and quotation). No tokens. Garak, 2026-12-24."""
import argparse, collections, csv, difflib, glob, importlib.util, multiprocessing, os, re, sys
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
sp = importlib.util.spec_from_file_location('ja', T + '/journal-authors.py'); JA = importlib.util.module_from_spec(sp); sp.loader.exec_module(JA)
import smelt_works as SW
G, fold, U, l_, quick = JA.G, JA.fold, JA.U, JA.l_, JA.quick
# smelt/WORKS-OWN-PEOPLE.tsv: how each person is cited and signs (heading, surnames, forenames, initials, death, sex, compound surname, pen names, near surnames of others)
WHO = {r['stem']: r for r in JA.rows(G + 'smelt/WORKS-OWN-PEOPLE.tsv')}
NAMES = {s: (r['surnames'].split(), [r['signs_with']] if r['signs_with'] else []) for s, r in WHO.items()}
CUR = dict(pen=set(), others=set(), fore='edgar|henri|kazimierz|k', woman=False)     # the person in hand, set by run()
def near(tok,names):
    t=re.sub(r'[^a-z]','',fold(tok))
    if t in names or t in CUR['pen']: return True
    if len(t)<4 or t in CUR['others']: return False
    return any(t==n or (len(n)>4 and abs(len(t)-len(n))<=2 and difflib.SequenceMatcher(None,t,n).ratio()>=.8) for n in names)
def locate(item,n,quo):
    L=JA.text(item)
    if not L: return None,'no text'
    if item not in JA._Q: JA._Q[item]=[quick(x) for x in L]
    Q=JA._Q[item]; a=max((quick(x) for x in re.split(r'…|\.\.\.|\[[^\]]*\]',quo)),key=len,default='')
    if len(a)<8: return (n if 0<n<=len(L) else None),'short'
    def at(k):                       # the anchor may run over several lines
        j=''.join(Q[k:k+6]); return a[:60] in j and (a[:60] not in ''.join(Q[k+1:k+7]))
    order=sorted(range(len(L)),key=lambda k:abs(k+1-n))
    for k in order[:4000]:
        if Q[k] and at(k): return k+1,'found'
    for k in order[:4000]:
        if len(a)>=24 and Q[k] and a[:20] in ''.join(Q[k:k+4]): return k+1,'part'
    return (n if 0<n<=len(L) else None),'lost'
def parse(l):
    q=l.rstrip('\n').split(' · '); i=next((i for i,x in enumerate(q) if re.match(r'[A-Za-z0-9][\w.-]+, (?:PDF|¶) ?\d+',x.strip())),None)
    if i is None or i<3: return None
    m=re.match(r'([\w.-]+), (PDF|¶) ?(\d+)(?: \(prese ([^)]*)\))?(?:, l\. (\d+))?',q[i].strip())
    d=re.search(r'\$\$\$ (.+?) \$\$\$(.*?)\*\*(.*?)\*\*',l)
    return dict(who=d and d[1],date=d and d[3],kind=q[1],fact=q[i-2],quo=q[i-1],item=m[1],pdf=m[3],pr=m[4] or '',l=int(m[5] or 0),tail=' · '.join(q[i+1:]),src=(re.search(r'⟵ `([^`]+)`',l) or [0,''])[1])
FEM=re.compile(r'(?i)\b(?:s-?r?-?ino|f-?r?-?ino|sinjorino|fra[uŭ]lino|mme|mlle|mrs|miss|madame|sino|fino)\b\.?\s*(?:[A-Za-z]\.\s*){0,3}$')
PRE=r"(?:\W*\(?(?:esperanta traduko|traduk(?:is|ita|o|inta|into)|trad|esperantig(?:is|ita|o)|(?:originale )?verk(?:is|ita|o|inta)|ressumis kaj tradukis|res[sŝ]*umis kaj tradukis|skribis|kompilis|kolektis|el \w+|la[uŭ] \w+|originale|dialogo|versa[jĵ]o|par|by|von|far|de|per|da|del|d apres)\b[\W_]*(?:de |el |far |kaj |da )*)*"
TRAIL=r"(?:[\W_]|\d(?!\d)|da[uŭ]rigot[ao]|da[uŭ]rigo|da[uŭ]ro|fino|fin|sekvos|\b[ivx]{1,4}\b)*"
BIB=re.compile(r"(?i)\b(?:fr|sm|sd|kop|ŝil|frank\w*|pf|spesmil\w*|pence|hachette|pres[ae]jo|prezo|broŝ\w*|formato|\d+ ?p|pa[gĝ]\w*|x \d\d|rubl\w*|centim\w*|eldon\w+ de|havebla|mendebla|represa\w*)\b")
TOCW=re.compile(r"(?i)\b(?:enhavo|enhavtabelo|contenete|contene|contenito|tabelo de|table des|inhalt|contents|sommaire|enhavas|resumo de la enhavo)\b")
TI=r"(?:(?:prof|dr|d ?ro|s ?r?o|f ?ino|s ?ino|sro|dro|mr|m|ing|l|la|kaj|d|di|x|sinjoro|doktoro|doktor)\W+)*"
def segs(s): return [x for x in re.split(r"\s*[|¦]\s*|\s{4,}",s) if x.strip()] or [s]
def occ(L,k,names,ini):
    """'' no name; sig: a signature or byline; bib: a list of books, an advertisement; text: in running words"""
    s=L[k]; best=''
    for g in segs(s):
        w=[m for m in re.finditer(r"[^\W\d_]+",g) if near(m[0],names)]
        own=None
        if w: own=w[-1]
        else:
            for x in ini:
                m=re.search(r'(?:^|[.!?»)—–-]\s*|\s)('+x+r')\W*$',g.strip())
                if m: own=re.match('.*','');
            if own is None: continue
            best=best or 'ini'; continue
        fem=not CUR['woman'] and FEM.search(fold(g[:own.start()]).rstrip(' ')+' ')
        a,b=g[:own.start()],g[own.end():]
        fa=fold(re.sub(r"[''’´`]",' ',a)); fb=fold(b)
        fa=re.sub(r"(?:\b(?:[a-z]{1,2})[\W]+){0,4}$",'',fa) if re.search(r"(?:\b[A-Za-zĈŜ]{1,2}\W+)+$",a) else fa   # initials, D-ro, de, v.
        fa=re.sub(r"(?:\b(?:prof|dro|sro|ing|doktoro|doktor|sinjoro|sino|sinjorino|"+CUR['fore']+r")\b\W*)+$",'',fa)
        fa=re.sub(r"(?:\b(?:de|von|v|d|ro|s|r|dr|do)\b\W*)+$",'',fa)
        trail=re.fullmatch(TRAIL+r"(?:\W*\(?(?:[a-z -]{3,30})\)?\W*)?",fb) if len(b)<45 else None
        if b.strip() and re.search(r'\d',b) and not re.fullmatch(r"\W*(?:\(\d\)|\d)?\W*",b): trail=None
        t='text'
        fa=re.sub(r'^\W*(?:\w{1,3}\W+){1,2}$','',fa) if len(a)<16 else fa
        if trail is not None and (re.fullmatch(r"(?:"+PRE+r")?[\W\d_]*",fa) or re.search(r"(?:[.!?»)—–…]|\btrad\w*|\besperantig\w*|\bverk\w*)[\W_]*"+PRE+r"$",a if re.search(r"[.!?»)—–…]\W*$",a) else fa)): t='sig'
        if BIB.search(g) and t!='sig': t='bib'
        if fem: t='alia:'+t
        order=['sig','alia:sig','ini','text','bib','alia:text','alia:bib','']
        if order.index(t)<order.index(best) : best=t
    return best
def toc(L,k):
    if L and any('=== section' in x for x in L[:6]):          # typed Cosmoglotta: the «Contenete» section
        for j in range(k,-1,-1):
            if L[j].startswith('=== section'): return bool(re.search(r'(?i)contenet|contenite',L[j]))
        return False
    a=[x for x in L[max(0,k-14):k+15] if x.strip()]
    num=sum(bool(re.search(r"[^\d][\s.…:,=-]\d{1,3}\W*$",x)) for x in a)
    if num>=max(5,len(a)*.33): return True
    for j in range(k,max(-1,k-45),-1):
        if L[j].startswith('=== page'): break
        if (TOCW.search(L[j]) or re.sub(r'[^a-z]','',fold(L[j])) in ('enhavo','enhavtabelo','contenete','contenito')) and len(L[j].strip())<60: return True
    return False
def words(t): return [w for w in re.findall(r"[a-z]+",fold(t)) if len(w)>=3 and w not in ('kaj','pri','per','del','les','des','the','and')]
_W={}
def like(x,vocab,key):
    """the item's words that can be the title's word x"""
    if (key,x) not in _W:
        r=set()
        for y in vocab:
            if x==y or (len(x)>4 and (x in y or (abs(len(x)-len(y))<=2 and len(set(x)&set(y))>=.6*len(set(x)) and difflib.SequenceMatcher(None,x,y).ratio()>=.78))): r.add(y)
        _W[(key,x)]=r
    return _W[(key,x)]
def heading(L,F,t,key,IDX):
    """lines (0-based) where the title stands: its words in at most 4 lines"""
    w=words(t)
    if not w or sum(map(len,w))<4: return []
    pos=[set().union(*[IDX[y] for y in like(x,IDX,key)]) if like(x,IDX,key) else set() for x in w]
    cand=set().union(*pos[:3]); out=[]
    for k in sorted(cand):
        hit=sum(any(j in q for j in range(k,k+4)) for q in pos)
        if hit/len(w)<.75: continue
        extra=len(F[k].split())-len(w); al=max(1,sum(c.isalpha() for c in L[k])); cap=sum(c.isupper() for c in L[k])>.5*al
        out.append((k,extra<=4 or cap,cap))
    return out
tkey = lambda t: ' '.join(words(t)) or ' '.join(re.findall(r'[a-z]+', fold(t)))
JOUR = {}; BOOKS = set()          # BOOKS: sigla of books and collections, not of journals
for r in JA.rows(G + 'profiles/SIGLA-EO.tsv'):
    m = re.match(r'\*([^*]+)\*(.*)', r['verko'] or ''); JOUR[r['siglum']] = (m[1], m[2]) if m else (r['verko'], ''); BOOKS.add(r['siglum']) if not m else None
# The reference has no siglum (the editor, 24 December 2026): it must say by itself where the piece stands. HOST: items whose siglum said
# more than the journal's name (a supplement with its own pages, a double number). PAGES: pages set by hand after a look at the text. NOTOWN: a line about the piece, not the piece.
HOST = {'kosmoglott-1926-anno-0020': ('*Supplement al Kosmoglott*',), 'lingvo-internacia-literatura-aldono-3': ('*Lingvo Internacia*, Literatura Aldono',)}
PAGES = {('lingvo-internacia-literatura-aldono-3', 'por kontrau esperanto'): '259–289'}
UNIVKONG = {'1': '1905', '2': '1906', '3': '1907', '4': '1908', '5': '1909', '6': '1910'}
UEADOK = {'1': '1910', '2': '1911', '3': '1912', '4': '1913', '5': '1914', '6': '1920', '7': '1921'}
def host_of(it, siglum):
    m = re.match(r'UEADok(\d)(?:\.(\d))?$', siglum)
    u = re.match(r'UnivKong(\d)(ald)?$', siglum)
    if u: return f"*{u[1]}-a Universala Kongreso de Esperanto*{', aldono' if u[2] else ''}"
    return HOST[it][0] if it in HOST else f"*Oficiala dokumentaro de la {m[1]}a kongreso de Universala Esperanto-Asocio*{', parto ' + m[2] if m[2] else ''}" if m else siglum
_SUP = {}
def supplement(it, page):
    """L'Espérantiste, 1899 and 1900: the Supplément that closes each issue has its own page numbers"""
    if not re.match(r'lesperantiste-1(?:899|900)-', it): return False
    if it not in _SUP:
        L = JA.text(it); P = pages_of(L); h = [P[k] for k, x in enumerate(L) if len(x) < 80 and re.search(r"(?i)suppl[ée]ment (?:suppl[ée]ment )?de\b", x) and P[k] > .55 * max(P)]; _SUP[it] = min(h) if h else 10**6
    return page >= _SUP[it]
NOTOWN = {('helvetia-1930-anno-0053', '141'): 'a correction to a letter printed in the issue before'}
PLANNED = re.compile(r'(?i)\b(?:planit|promesit|aperont|eldonot|verkot|preparat)\w*\b')
BOOKISH = re.compile(r'(?i)^(?:la )?(?:\w+ )?(?:vort(?:ar|libr)|libr|verk|list|anta[uŭ]parol|lernolibr|kurs|katalog|gramatik|bro[sŝ]ur|reliefpresit|kolekt)')
SUPPL = re.compile(r"(?i)\bsupplement(?:o|al)? a+l\b|\bliteratura aldono\b|\bsupplément (?:à|de|du)\b|\bbeilage zu")
UNTITLED = re.compile(r'(?i)^(?:\w+ )?(?:artikol|respond|leter|recenz|kritik|propon|raport|poem|versa|not[oa]|rakont|dialog|prezent|parolad|traduk|studo|komunik|diskut|revizi|klarig|formoj|ideo|teori|skrib|kontribu|kunlabor)')

CUT = re.compile(r"(?i)\s*(?:,\s*(?:traduk\w*|trad\.?|esperantig\w*|artikolo|felietono|originala?|verko|noto|poemo|poemeto|versaĵo|serio de artikoloj|humoraĵo|subskribita|letero al .*|rakonto|novelo|romano|dialogo|komedieto|da[uŭ]rigo|fino|la komenco|represo|unua libro|libro [ivx]+|kantoj? .*|el la .*|en [A-ZĈĜĤĴŜŬ].*|cosmoglotta|kosmoglott|progreso|helvetia|mondo|lingu\w+ intern\w+|internacia .*|lingvo internacia|franca esperantisto|n-ro .*)\b.*|\s*\((?:traduk|felietono|linguistic responses|cosmoglotta|el |poemo|artikolo|respondo|da[uŭ]rig)[^)]*\))$")
TITLED = re.compile(r"^(?:traduko(?: de |, )(?=[«A-ZĈĜĤĴŜŬ])|fino de |da[uŭ]rigo de |komenco de )")
def title_of(obj, fact, names):
    """(title, whether a title was quoted or plainly given), '' for a description"""
    m = re.search(r'«([^»]{3,})»', obj); q = bool(m); t = m[1] if m else TITLED.sub('', obj)
    if not m:
        if UNTITLED.match(fold(t)):
            m = re.search(r'«([^»]{4,})»', fact); q = bool(m); t = m[1] if m else ''
            if m and re.search(r'(?i)subskrib\w*[^«]{0,12}«' + re.escape(m[1]), fact): t = ''
        else:
            for _ in range(3): t = CUT.sub('', t)
    if not q and t[:1].islower(): t = ''
    if any(near(w, names) for w in re.findall(r"[^\W\d_]+", t)) and len(t.split()) <= 4: t = ''
    if fold(t) in JN: t = ''
    t = re.sub(r'\s*\([A-ZĈĜĤĴŜŬ][\w.\' -]+\)$', '', t).strip(' ,;«»')
    return t, q

JN = {fold(j) for j, _ in JOUR.values()}
def strict(L, k, names, ini, typed, inits='', death=9999):
    t = occ(L, k, names, ini)
    if t not in ('sig', 'ini', 'alia:sig'): return t
    s = L[k].strip(); g = next((x for x in segs(s) if any(near(w, names) for w in re.findall(r"[^\W\d_]+", x))), s)
    if t == 'sig' or t == 'alia:sig':
        w = [m for m in re.finditer(r"[^\W\d_]+", g) if near(m[0], names)]
        if w:
            b = g[w[-1].end():]; a = g[:w[-1].start()].strip()
            if not CUR['woman'] and re.search(r'(?i)\bM["”“\'’*]{1,2}\s*(?:[A-Z]\.\s*)*$', a): return 'alia:sig'
            i0 = re.search(r"((?:\b[A-ZĈĜĤĴŜŬ]\. ?)+)(?:de |von |v\. ?)?$", a)
            if i0 and inits and not any(c in inits + 'DSMP' for c in re.findall(r'[A-Z]', i0[1])): return 'alia:sig'
            if re.search(r'(?i)\b(?:tradu\w*|trad|esperantig\w*)\W+(?:\w{1,8}\W+){0,2}$', a + ' ') and re.fullmatch(r"\W*(?:\w{1,3}\W*){0,2}", b): return 'sig'
            if not re.fullmatch(r"(?:[\W_]|\d(?!\d\d)|da[uŭ]rig\w*|da[uŭ]ro|fino|sekvos|vi|ai)*(?:\([^)]{2,40}\)?[\W_]*|,\s*[A-ZĈĜĤĴŜŬ][\w'-]+[\W_]*)?", b, re.I): return 'text'
            verb = re.search(r"(?i)\b(?:tradu\w*|trad|esperantig\w*|verk(?:is|ita)|kompil\w*)\b", a)
            nx = next((x.strip() for x in L[k + 1:k + 4] if x.strip()), '')
            pv = next((x.strip() for x in L[max(0, k - 3):k][::-1] if x.strip()), '')
            if ' | ' not in s and not typed and re.match(rf"[{l_}(]", nx) and not verb and not re.search(r"[.!?»:)*]\W*$", pv): return 'text'
            if not typed and ' | ' not in s and re.search(r'(?i)(?:\b(?:de|da|far|kaj|la|by|von|S-?ro|D-?ro)|,)\W*$', pv) and not pv.endswith(':') and len(re.findall(r'\w+', a)) < 7: return 'text'
            if re.search(r'[”"»“]\W*$', pv) and a.startswith('('): return 'text'
            if len(re.findall(r"\w+", a)) > 7 and re.search(r"\b(?:de|da|far|kaj|S-?ro|D-?ro|Dr)\.?\s*(?:[A-Z]\.\s*)*$", a) and not verb and not re.search(r"[.!?»)]\s*[—–-]?\s*(?:de |De )?(?:[A-Z]\w{0,2}\. ?|D-?ro ?|S-?ro ?|Dr\.? ?|Doktoro ?|Edgar ?|Prof\.? ?)*(?:de|von|v\.)?$", a): return 'text'
            if BIB.search(b) or (BIB.search(nx[:60]) and len(re.findall(r"\w+", a)) > 4): return 'bib'
    return t

def table_like(L, k, typed, page):
    if typed:
        j = k
        while j >= 0 and not L[j].startswith('=== section'): j -= 1
        if j >= 0 and re.search(r'(?i)contenet|contenid', L[j]): return True
        p = [x for x in L[j + 1:j + 60] if x.strip() and not x.startswith('===')]         # an untitled list at the head of the issue
        return j <= 3 and len(L[k]) < 200 and sum(len(x) < 170 for x in p[:12]) >= 9 and k < 90
    return toc(L, k)

def body(L, a, b, typed):
    """lines of running text between two lines"""
    return sum(1 for x in L[a:b] if x.strip() and not x.startswith('===') and len(x.strip()) >= (120 if typed else 25))

def books(st, tag):
    """titles of the person's books in the catalogues (a journal cannot hold them, except in parts), and articles there"""
    B, A = set(), set()
    for l in open(G + f'smelt/{st}/S4-LABELLED-{tag}.md', encoding='utf-8'):
        if not re.match(r'- \S.* (?:\[?\d{4}\]?|s\.d)\. ', l) or '⟨' not in l: continue
        m = re.search(r'(?:\d{4}\]?|s\.d)\. «(.+?)»\. \*', l)
        if m: A.add(tkey(m[1]));  continue
        m = re.search(r'(?:\d{4}\]?|s\.d)\. \*(.+?)\*', l)
        if m: B.add(tkey(m[1].split(':')[0]))
    return B, A

IDATE = collections.defaultdict(list)
for r in JA.rows(G + 'profiles/ISSUE-DATES.tsv'): IDATE[re.sub(r'[^a-z0-9]', '', r['item'].lower())].append((int(r['from_pdf'] or 1), r['date']))
MON = 'januaro februaro marto aprilo majo junio julio aŭgusto septembro oktobro novembro decembro'.split()
def said(d):
    """a date in words: 1924-05 -> majo 1924"""
    x = re.findall(r'(\d{4})(?:-(\d\d))?(?:-(\d\d))?', d or '')
    if not x: return d or ''
    one = lambda y, m, dd, yr=True: ((f'{int(dd)}-a de ' if dd else '') + (MON[int(m) - 1] + (' ' + y if yr else '') if m else y))
    if len(x) == 1 or not x[1][1]: return one(*x[0])
    (y1, m1, _), (y2, m2, _) = x[:2]
    if y1 == y2: return y1 if (m1, m2) == ('01', '12') else f'{MON[int(m1)-1]}–{one(y2, m2, "")}' if m1 else y1
    return f'{one(y1, m1, "")} – {one(y2, m2, "")}'
def issue_date(item, pdf, line_date):
    v = IDATE.get(re.sub(r'[^a-z0-9]', '', JA._K.get(item, item).lower())) or IDATE.get(re.sub(r'[^a-z0-9]', '', item.lower())) or []
    v = [d for f, d in sorted(v) if f <= max(1, pdf)]; return v[-1] if v else line_date

def pages_of(L):
    P, p = [], 0
    for x in L:
        m = re.match(r'=== (?:page|¶) (\d+)', x); p = int(m[1]) if m else p; P.append(p)
    return P

def run(st, tag, shard=(0, 1)):
    names, ini = NAMES[st]; who = WHO[st]; death = int(who['death']); CUR.update(pen=set(who['pen'].split()), others=set(who['others'].split()), fore='|'.join([*who['forenames'].split(), *who['initials'].lower()]) or 'x', woman=who['sex'] == 'F'); comp = re.compile(who['compound']) if who['compound'] else None; B, CATART = books(st, tag)
    prof = open(G + f'smelt/{st}/PROFILE-FROZEN-{tag}.md', encoding='utf-8').read().split('\n')
    L1, L2 = JA.labels({st}, {st: G + f'smelt/{st}/PROFILE-LABELLED-{tag}.md'})
    FIRST = {}
    for l in prof:                                                        # the first year of each title, by the lines' own dates
        k = re.search(r'· \{[^}]*?verko:\s*([^;}]*)', l) if l.startswith('- $$$') else None
        if not k or 'far:' in l.split(' · ')[1]: continue
        y = re.search(r'\*\*[^*]*?(1[89]\d\d)', l); t0 = title_of(k[1].strip(), '', names)[0]
        if y and t0: FIRST[tkey(t0)] = min(FIRST.get(tkey(t0), 9999), int(y[1]))
    GEN = {tkey(e[0]) for e in SW.entries(prof) if len(e[4]) > 25 and len(tkey(e[0]).split()) < 2}
    by, rows = collections.defaultdict(list), []; NAMED = collections.defaultdict(set)
    for n, l in enumerate(prof, 1):
        if not l.startswith('- $$$') or not re.search(r'[{+ ]verko:', l): continue
        p = parse(l)
        if not p: rows.append(dict(cls='D', why='no locator', line=l, L=n)); continue
        if not re.search(r'verko:\s*[^;}]', p['kind']): continue                  # «verko:» in another field
        k = (JA.flat(p['item']), p['pdf']); p['label'] = L1.get(k + (JA.flat(p['fact'])[:60],)) or L2.get(k + (JA.flat(p['quo'])[:40],)) or ''
        p['L'] = n; by[p['item']].append((p, l)); NAMED[tkey(title_of(re.search(r'verko:\s*([^;}]*)', p['kind'])[1].strip(), p['fact'], names)[0])].add(re.split(r'[ :]', p['label'])[0] or p['src'])
    if shard[0]: rows = []
    for x in [x for i, x in enumerate(sorted(by, key=lambda x: (-len(by[x]), x))) if i % shard[1] != shard[0]]: del by[x]
    offs = collections.defaultdict(collections.Counter)
    for f in {p['src'] for ps in by.values() for p, _ in ps}:
        q = G + 'profiles/by-source/' + f
        if not os.path.exists(q): continue
        for m in re.finditer(r' · ([\w.-]+), PDF (\d+) \(prese (\d+)\)', open(q, encoding='utf-8').read()):
            if m[1] in by: offs[m[1]][int(m[3]) - int(m[2])] += 1
    for it, ps in by.items():
        L = JA.text(it)
        if not L: rows += [dict(p, cls='D', why='no text', line=l) for p, l in ps]; continue
        if comp: L = [comp.sub(names[0].capitalize(), x) for x in L]
        typed = any(x.startswith('=== section') for x in L[:8]); P = pages_of(L)
        sec = lambda x: re.sub(r'^=== section \d+:', '', x) if x.startswith('=== section') else ('' if x.startswith('===') else x)
        F = [' '.join(re.findall(r"[a-z]+", fold(sec(x)))) for x in L]; IDX = collections.defaultdict(set)
        for k, x in enumerate(F):
            for y in x.split(): IDX[y].add(k)
        NM = {y for y in IDX if near(y, names)}; cand = set().union(*[IDX[y] for y in NM]) if NM else set()
        if ini: cand |= {k for k in range(len(L)) if L[k].strip() and any(re.search(r'(?:^|[\s(])' + x + r'\W*(?:$|\||\s{4})', L[k][-60:]) for x in ini)}
        O = {k: strict(L, k, names, ini, typed, who['initials']) for k in sorted(cand) if L[k].strip() and not L[k].startswith('=== ¶') and not L[k].startswith('=== page')}
        zone = next((k for k, x in enumerate(L) if len(x) > 250), 0) if typed else 0
        TB = {k: table_like(L, k, typed, 0) or (k < zone and len([w for w in F[k].split() if len(w) > 2 and not near(w, names)]) >= 1) for k in O}
        S = [k for k in O if O[k] in ('sig', 'ini') and not TB[k]]
        lab = next((p['label'] for p, _ in ps if p['label']), ''); m = re.match(r"(.+?) (\d{4})[.:#\-]", lab)
        issue = bool(m) or bool(re.match(r'\S+ [\dA-Z.]+:', lab)) or typed or bool(re.match(r'(?: \([^)]*\))?, \d{4}–', JOUR.get(lab.split(':')[0].split(' ')[0], ('', ''))[1])); yr = int(m[2]) if m else None
        sig0 = lab.split(' ')[0].split(':')[0]; mine = fold(JOUR.get(sig0, ('', ''))[0]); issue = issue and sig0 not in BOOKS
        SGN = {}
        def signed_by_other(j):
            if j in SGN: return SGN[j]
            s = L[j].strip(); SGN[j] = bool(s and len(s) < 45 and re.search(rf"^\W*(?:(?:D-?ro|S-?ro|Prof|Dr|F-?ino|S-?ino)\W+)?(?:[{U}]\w?\. ?){{1,3}}(?:de |von )?[{U}][\w'’-]{{2,}}\W*$", s) and JA.which(s) == 'S'); return SGN[j]
        def other(a, b): return next((j for j in range(a, b) if j not in O and signed_by_other(j)), None)
        for p, l in ps:
            obj = re.search(r'verko:\s*([^;}]*)', p['kind'])[1].strip(); t = SW.clean(obj)[0]; tt, m = title_of(obj, p['fact'], names); n, how = locate(it, p['l'], p['quo'])
            r = dict(p, line=l, obj=obj, title=tt, quoted=bool(m), n=n, cls='', why='', sig='', head='', issue=issue, typed=typed); rows.append(r)
            r['lead'] = bool(re.match(r'(?i)(?:recenz|kritik|respond|koment|refut)\w* (?:de|pri|al|je|kontra[uŭ]|la)\b', obj)); r['serial'] = bool(re.search(r'(?i)felieton|da[uŭ]r', p['fact'] + obj))
            r['trad'] = bool(re.search(r'(?i)\b(?:traduk[ou]j?n?|traduk[ia]s|esperantig[ia]s)\b', re.sub(r'(?i)recenz\w*.*', '', obj + ' ' + re.sub(r'(?i)\b(?:traduko|tradukita|adaptita)\b.*', '', p['fact']))))
            if not n: r.update(cls='D', why='the quotation is not found'); continue
            if 'far:' in p['kind'] or ('⟦kopio el' in l and 'kun:' not in p['kind']): r.update(cls='M', why="another's work"); continue
            if PLANNED.search(obj): r.update(cls='M', why='a work planned or promised'); continue
            a = n - 1; own = [k for k in range(max(0, a - 2), min(len(L), a + 4)) if k in O]
            r['at'] = ','.join(f"{k-a:+d}{O[k]}{'T' if TB[k] else ''}" for k in own)
            if not CUR['woman'] and re.search(r'(?i)(?:^\*\*\(S-ino|\b(?:S-ino|Sinjorino|F-ino|Fra[uŭ]lino)\s+(?:[A-Z][\w.-]*\s+){0,3}(?:de |von )?(?:' + '|'.join(names) + r'))', p['fact']): r.update(cls='A', why='a woman of the same surname'); continue
            if any(O[k].startswith('alia') for k in own) and not any(O[k] in ('sig', 'ini') for k in own): r.update(cls='A', why='a woman of the same surname'); continue
            key = tkey(tt or t); book = bool(key) and any(key == b or (len(key) > 9 and len(b) > 9 and (b.startswith(key) or key.startswith(b))) for b in B)
            serial = bool(re.search(r'(?i)felieton|da[uŭ]rig|literatura aldono|presit\w* en|aper\w+ en', p['fact'] + obj)) or 'aldono' in p['fact'].lower()
            nn = re.search(r'\b(?:n-ro|numero|No\.?|Nr\.?) ?(\d+)', obj) or re.search(r'\b(?:skribis|publikigis|aperis|aperigis|recenzis|verkis)\b[^,;]{0,90}\ben (?:la )?(?:[A-Z]\w+ )*(?:n-ro|numero|No\.?|Nr\.?) ?(\d+)', p['fact']); mynum = re.match(r'\S+ \d{4}\.B?([\d-]+):', p['label'])
            abroad = ('another number' if nn and (not mynum or nn[1] not in mynum[1].split('-')) and not re.search(r' N \d', obj) else '') or next((j for s, (j, _) in JOUR.items() if len(j) > 6 and ' ' in j and j in obj + ' ' + p['fact'] and fold(j) not in mine and mine not in fold(j)), '') if mine else ''
            H = [(h, ok, cap) for h, ok, cap in heading(L, F, tt, it, IDX) if not table_like(L, h, typed, 0) and not (h < zone and not L[h].startswith('=== section'))] if tt and not (book and not serial) else []
            best = None
            for h, ok, cap in H:
                if not ok and not L[h].startswith('=== section'): continue
                if not L[h].startswith('=== section'):
                    f = F[h].split(); w0 = words(tt)[0]; i0 = next((i for i, y in enumerate(f) if y == w0 or (len(w0) > 3 and (w0 in y or difflib.SequenceMatcher(None, w0, y).ratio() >= .75))), 0)
                    if len([y for y in f[:i0] if len(y) > 2 and not near(y, names)]) > 1: continue
                tight = len(words(tt)) >= 2 and len(F[h].split()) - len(words(tt)) <= (4 if not L[h].startswith('=== section') else 25)
                for s in S:
                    d = s - h
                    if d < 0 or d > 1500 or typed and any(L[z].startswith('=== section') for z in range(h + 1, s + 1)): continue
                    if any(h + 3 < z < s for z in S) or other(h + 1, s) is not None: continue
                    after = d <= 4 and body(L, s + 1, s + 16, typed) >= (1 if typed else 7) and O[s] == 'sig'
                    if not (after or body(L, h + 1, s, typed) >= (1 if typed else 3)): continue
                    end = s + 3 if not after else s + 400
                    inside = h - 4 <= a <= end; near_ = min(abs(a - h), abs(a - s)) <= 4
                    if not (inside and (tight or near_)) and not (tight and issue): continue
                    if len(words(tt)) < 2 and (not near_ or tkey(tt) in GEN or len(F[h].split()) > len(words(tt)) + 1 and not cap): continue
                    c = (not near_, not inside, d, h, s, after)
                    if best is None or c < best: best = c
            if not best and typed and tt:                                # the issue's own list names the author, the piece stands under its title
                hs = [h for h, ok, cap in H if L[h].startswith('=== section')]; tl = [k for k in O if TB[k] and k < zone + 5 and sum(x in F[k].split() for x in words(tt)) >= max(1, .7 * len(words(tt)))]
                if hs and tl:
                    h = hs[0]; e = next((z for z in range(h + 1, len(L)) if L[z].startswith('=== section')), len(L)) - 1
                    if body(L, h + 1, e, typed) >= 1 and FIRST.get(tkey(tt), 9999) >= (yr or 0) - 1 and not abroad:
                        inside = h - 2 <= a <= e; r.update(cls='W' if inside or a < zone else 'P', why='the title stands in the issue, its list of contents names the author', head=h + 1, sig=e, pa=P[h], pz=P[e - 1]); continue
            if best:
                h, s = best[3], best[4]
                if FIRST.get(tkey(tt), 9999) < (yr or 0) - 1 and not r['serial']: r.update(cls='D', why='title and signature, but the title names an older work', sig=s + 1, head=h + 1); continue
                r.update(head=h + 1, sig=s + 1, after=best[5], pa=P[h], pz=P[s] if not best[5] else P[h])
                if abroad: r.update(cls='M', why='in another journal: ' + abroad); continue
                if not issue: r.update(cls='D', why='title and signature, in a book'); continue
                if yr and (yr > death + 5 or yr > death and not FIRST.get(tkey(tt), 9999) <= death): r.update(cls='D', why='title and signature, after the death'); continue
                r.update(cls='W' if not best[1] else 'P', why='title and signature' if not best[1] else ('the same issue\'s list of contents or another place in it')); continue
            k0 = [k for k in own if k in S]
            sl = set() if not k0 else set(F[k0[0]].split()) if typed else set((F[k0[0]] + ' ' + next((x for x in F[k0[0] + 1:k0[0] + 3] if x), '')).split()); tw = words(tt)
            if k0 and tw and sum(x in sl for x in tw) >= max(1, len(tw) * .5) and not serial: r.update(cls='M', why='title and name on one line: a list'); continue
            if k0 and not (book and not serial) and not (tt and tkey(tt) in GEN):
                if abroad: r.update(cls='M', why='in another journal: ' + abroad); continue
                if not issue: r.update(cls='D', why='signed here, in a book', sig=k0[0] + 1); continue
                s = k0[0]
                if tt and FIRST.get(tkey(tt), 9999) < (yr or 0) - 1: r.update(cls='D', why='signed here, but the title names an older work', sig=s + 1); continue
                if yr and yr > death and not FIRST.get(tkey(tt or '?'), 9999) <= death: r.update(cls='D', why='signed here, after the death', sig=s + 1); continue
                if body(L, max(0, s - 14), s, typed) + body(L, s + 1, s + 14, typed) < (1 if typed else 4): r.update(cls='D', why='a name alone, no text round it', sig=s + 1); continue
                if not tt and BOOKISH.match(obj): r.update(cls='D', why='signed here, but the line names a book', sig=s + 1); continue
                if tt and not r['trad'] and not r['serial'] and len(NAMED[tkey(tt)]) >= 3: r.update(cls='D', why='signed here, but the work is named in several journals', sig=s + 1); continue
                r.update(cls='W2', why='signed here; ' + ('title not found as a heading' if tt else 'no title given'), sig=s + 1, pa=P[a] if a < s else P[s], pz=P[s]); continue
            near2 = sorted((k for k in S if abs(k - a) <= 30 and P[k] == P[a] and other(min(k, a) + 1, max(k, a)) is None), key=lambda k: abs(k - a)) if issue and not typed else []
            signs = re.search(r'\bsubskrib', p['fact'] + p['tail']); wrote = re.search(r'\b(?:skribis|verkis|publikig[ia]s|aperigis|respondis|tradukis|esperantigis|skribas|verkas)\b', p['fact'])
            if near2 and not abroad and not book and ((signs and 0 <= near2[0] - a <= 12) or (not tt and wrote and re.match(r'(?i)(?:artikolo|letero|respondo|noto|poemo|recenzo)\b', obj) and not own)):
                r.update(cls='W2', why='signed near by on the page', sig=near2[0] + 1, pa=P[a], pz=P[near2[0]]); continue
            if (own and any(TB[k] for k in own)) or table_like(L, a, typed, 0): r.update(cls='M', why='a list of contents or an index'); continue
            nx = next((s for s in S if s >= a - 1), None); clear = nx is not None and other(a + 1, nx) is None
            r['next'] = nx + 1 if clear and nx - a <= 700 else ''
            if clear and '✅' in p['tail'] and nx - a <= 700: r.update(cls='D', why='in an article of theirs: perhaps another work is meant'); continue
            if clear and nx - a <= 60 and not own and issue: r.update(cls='D', why='the next signature is theirs'); continue
            if '✅' in p['tail'] or 'subskrib' in p['tail'] + p['fact']: r.update(cls='D', why='own voice or «signs», no signature found here'); continue
            r.update(cls='M', why='named in running text or a list of books' if own else 'no signature here')
        for r in rows:
            if r.get('item') == it and r.get('head') and r['cls'] in ('W', 'P') and not r.get('after') and any(q.get('item') == it and q.get('sig') == r['sig'] and q.get('head') and q['cls'] == 'W' and q['head'] > r['head'] + 3 and difflib.SequenceMatcher(None, tkey(q['title']), tkey(r['title'])).ratio() < .6 for q in rows): r['cls'] = 'x'
        for r in rows:
            if r['cls'] == 'x': r.update(cls='D', why='its own signature not found: another piece of theirs stands between')
        # a part of an article already found: untitled, on its page, the same signature next (or a page set in two columns)
        SG = {r['sig']: r for r in rows if r.get('item') == it and r['cls'] in ('W', 'W2')}
        for r in rows:
            if r.get('item') != it or r['cls'] != 'D' or 'quotation' in r['why'] or 'older' in r['why'] or 'between' in r['why'] or 'death' in r['why']: continue
            same = next((q for q in SG.values() if r['title'] and tkey(q['title']) == tkey(r['title'])), None)
            if same and P[r['n'] - 1] <= same['pz'] and same['pz'] - P[r['n'] - 1] <= 6: r.update(cls='P', why='a part of the article', sig=same['sig'], pa=P[r['n'] - 1], pz=same['pz']); continue
            s = next((x for x in SG if x == r.get('next') or (r['n'] and abs(x - r['n']) <= 30 and P[x - 1] == P[r['n'] - 1])), None)
            if s and not (r.get('quoted') and not UNTITLED.match(fold(r['obj']))) and re.search(r'\b(?:proponas|petas|skribis|skribas|verkis|subskrib\w+|respondas|kritikas|montras|klarigas|uzis|diras|opinias)\b', r['fact']): r.update(cls='P', why='a part of the article', sig=s)
        for r in rows:
            if r.get('item') == it: r['off'] = offs[it].most_common(1)[0][0] if offs[it] and offs[it].most_common(1)[0][1] >= 2 else None
    return rows, CATART, prof

def answers(dirs):
    """the readers' verdicts on the doubtful lines: {(stem, item, PDF, fact): [verdict, title, first line, last line, role, sure, reason]}; keyed by the
    source's page and the line's own words, so they hold when the profiles are made again. A folder: KEY.tsv and ANSWERS-*.md (smelt/works-own-readers-…)"""
    A = {}
    for d in dirs:
        K = {r['mark']: r for r in JA.rows(os.path.join(d, 'KEY.tsv'))}
        for p in sorted(glob.glob(os.path.join(d, 'ANSWERS-*.md'))) + [os.path.join(d, 'SETTLED.md')]:            # SETTLED.md: by hand, the last word, for a line of any class
            for l in open(p, encoding='utf-8') if os.path.exists(p) else []:
                x = [z.strip() for z in l.strip().strip('`').split(' | ')]
                if len(x) >= 8 and x[0] in K: k = K[x[0]]; A[(k['stem'], k['item'], k['pdf'], JA.flat(k['fact']))] = x[1:7] + [' | '.join(x[7:]), p.endswith('SETTLED.md')]
    return A

# Circulars, appeals, declarations, regulations, minutes, official letters and reports that several people sign are no work of each signer (the editor, 25 December
# 2026): a reader's role «with others». «co-author» and «co-translator» (by hand): two or three people wrote the piece together; it is a work of each.
PAPER = re.compile(r'(?i)cirkuler|alvok|deklar|regular|statut|protokol|komunik|invit')
SIGNERS = re.compile(r"\bkaj (?:la aliaj |(?:[a-zĉĝĥĵŝŭ]{1,9}-?[a-z]{0,4}\.? )?[A-ZĈĜĤĴŜŬ])[^;«]{0,110}?\bsubskrib[ia]s\b(?! la leteron)|\((?![^)]*\d)[^)]*, [^)]*\) subskrib[ia]s\b|\bpor la «?Kvaro\b")
def together(r):
    """a paper of a body whose line names several signers"""
    f = re.sub(r'\*\*\([^)]*\)\*\* ?', '', r.get('fact') or ''); m = re.search(r'\bsubskrib[ia]s\b', f)
    return bool(m and PAPER.search((r.get('obj') or '') + ' ' + (r.get('title') or '')) and SIGNERS.search(f) and len(re.findall(r'[A-ZĈĜĤĴŜŬ][\w-]{2,}|\b[A-Z]{3,}\b', f[:m.start()])) >= 2)

def apply(st, rows, A):
    n = 0; gone = set()
    for r in rows:
        a = A.get((st, r.get('item'), str(r.get('pdf')), JA.flat(r.get('fact') or ''))) 
        if a and not (r['cls'] == 'D' or a[7]): a = None
        if not a:
            if r['cls'] in ('W', 'W2') and together(r): gone.add((r['item'], r['sig'])); r.update(cls='M', why='a paper signed by several: no work of each')
            continue
        v, title, first, last, role, sure, why, _ = a; n += 1
        if v in ('work', 'part') and role == 'with others':
            if r['cls'] in ('W', 'W2'): gone.add((r['item'], r['sig']))
            r.update(cls='M', why='a paper signed by several: no work of each: ' + why); continue
        if v in ('mention', 'other', 'unclear'): r.update(cls={'mention': 'M', 'other': 'A', 'unclear': 'D'}[v], why='a reader: ' + ('undecided: ' if v == 'unclear' else '') + why); continue
        L = JA.text(r['item']); P = pages_of(L); d = lambda z: int(re.search(r'\d+', z)[0]) if re.search(r'\d', z) else None; h, z, here = d(first), d(last), int(r['n'] or 1); ok = lambda q: q and 0 < q <= len(L)
        h = h if ok(h) else None; z = z if ok(z) and (not h or z >= h) else None; end = z or max(here, h or 0); beg = h or here
        t = title.strip('«»“”" '); b = title.startswith('['); r.update(cls='W2' if v == 'work' else 'P', why='a reader: ' + why, head=h or '', sig=end, pa=P[beg - 1], pz=P[end - 1], title='' if b or t == '-' else t, lead=False, trad=role in ('translator', 'co-translator'), read=sure, several=role.startswith('co-'), reprint='represo' in why.lower())
        if b: r['obj'] = t.strip('[] '); r['described'] = True
    TK = {tkey(r['title'] or r['obj']) for r in rows if r['why'].startswith('a paper signed by several') and r.get('obj') and PAPER.search(r['obj'] + ' ' + r['title'])} - {''}
    for r in rows:                                                       # the same paper under a line that names one signer
        if r['cls'] in ('W', 'W2') and not r.get('several') and PAPER.search((r.get('obj') or '') + ' ' + (r.get('title') or '')) and tkey(r['title'] or r['obj']) in TK and len(tkey(r['title'] or r['obj']).split()) > 2 and 'lingva' not in tkey(r['title'] or r['obj']): gone.add((r['item'], r['sig'])); r.update(cls='M', why='a paper signed by several: no work of each')
    for r in rows:                                                       # the parts go with their paper
        if r['cls'] == 'P' and r.get('sig') and any(i == r['item'] and abs(int(s) - int(r['sig'])) <= 6 for i, s in gone if s) and not any(q['cls'] in ('W', 'W2') and q.get('item') == r['item'] and q.get('sig') and abs(int(q['sig']) - int(r['sig'])) <= 6 for q in rows): r.update(cls='M', why='a paper signed by several: no work of each')
    return n

def trim(t):
    """a title as printed: without the journal's name after its last comma"""
    if '«' in t or '»' in t: t = re.sub(r'«\s*', '„', re.sub(r'\s*»', '“', t)); t += '“' * (t.count('„') - t.count('“'))
    return t[:t.rindex(',')] if ',' in t and fold(re.sub(r'^(?:en )', '', t[t.rindex(',') + 1:].strip())) in JN else t

def desc(o):
    """a work without a title, described: the line's own words, less the journal's name"""
    o = re.sub(r"(?:,| en) (?:[A-ZĈĜĤĴŜŬ][\w']+ ?)+(?:n-ro [\d–-]+)?$", lambda m: '' if any(fold(j) in fold(m[0]) or fold(m[0])[1:].strip(' ,') in fold(j) for j, _ in JOUR.values() if len(j) > 4) else m[0], o); o = re.sub(r', traduko$', '', o)
    return o[0].upper() + o[1:]

def works(st, rows, CATART, prof):
    G1 = collections.OrderedDict()
    for r in sorted((r for r in rows if r['cls'] in ('W', 'W2', 'P') and r.get('sig')), key=lambda r: (r['item'], r['sig'], r['cls'] != 'W')): G1.setdefault((r['item'], r['sig']), []).append(r)
    last = None
    for k in list(G1):
        rs = G1[k]; lo = min([int(r['head']) for r in rs if r.get('head')] or [k[1]])
        if last and last[0][0] == k[0] and (k[1] - last[0][1] <= 6 and len({tkey(r['title']) for r in rs + G1[last[0]] if r['title']}) < 2 or lo <= last[0][1] and len({tkey(r['title']) for r in rs + G1[last[0]] if r['title']}) < 2): G1[last[0]] += G1.pop(k); continue
        last = (k, lo)
    for rs in G1.values():
        for r in rs:
            if r['title'][:1].islower() and not any(x.get('head') for x in rs): r['title'] = ''
    W = collections.OrderedDict()
    for (it, s), rs in G1.items():
        if any((it, str(r['l'])) in NOTOWN for r in rs): [r.update(cls='M', why=NOTOWN.get((it, str(r['l'])), 'about the piece')) for r in rs]; continue
        full = [r for r in rs if r['cls'] in ('W', 'W2')] or rs
        tit = collections.Counter(r['title'] for r in full if r['title'] and r['cls'] == 'W').most_common(1) or collections.Counter(r['title'] for r in full if r['title']).most_common(1)
        title = tit[0][0] if tit else ''; obj = full[0]['obj']
        key = tkey(title) or (it, s)
        lab = next((x['label'] for x in full if x['label']), rs[0]['src']); sg = lab.split(' ')[0].split(':')[0]; ym = re.search(r'(?:18|19|20)\d\d', lab); ym = ym or re.search(r'(?:18|19|20)\d\d', full[0]['date'] or ''); yy = int(ym[0]) if ym else 0
        if isinstance(key, str):
            num_ = lambda x: re.findall(r'\d+', x) if re.search(r'(?i)\bcirkuler|\braporto \d', x) else []; k2 = next((k for k in W if isinstance(k[0], str) and k[1] == sg and num_(W[k][0]['title']) == num_(title) and abs(k[2] - yy) <= 1 and k[3] in ('', it) and (k[0] == key and (len(key.split()) > 1 or any(x.get('serial') for x in full)) or len(key.split()) > 2 and set(k[0].split()) == set(key.split()) or len(min(k[0], key, key=len)) > 8 and (k[0].startswith(key) or key.startswith(k[0]) or difflib.SequenceMatcher(None, k[0], key).ratio() >= .87))), None)
            key = k2 or (key + ''.join('#' + x for x in num_(title)) if any(isinstance(k[0], str) and k[:3] == (key, sg, yy) for k in W) else key, sg, yy, it if len(key.split()) < 2 and not any(x.get('serial') for x in full) else '')
        else: key = (key, sg, yy, '')
        pg = (full[0].get('pa') or 0); twin = None                       # copies of one issue: the same page, the same work
        for k, qs in W.items():
            for q in qs:
                f = q['full'][0]
                if q['it'] != it and lab and f['label'].rsplit(':', 1)[0] == lab.rsplit(':', 1)[0] and abs((f.get('pa') or 0) + (f['off'] or 0) - pg - (full[0]['off'] or 0)) <= 1 and (not title or not q['title'] or difflib.SequenceMatcher(None, tkey(q['title']), tkey(title)).ratio() >= .75): twin = k
        if twin: key = twin
        W.setdefault(key, []).append(dict(it=it, s=s, rs=rs, full=full, title=title, obj=obj))
    ent = SW.entries(prof); byL = {L: e for e in ent for L in e[4]}
    out = []
    for key, parts in W.items():
        tv = [r['trad'] for q in parts for r in q['full']]; tr = sum(tv) * 2 > len(tv)
        refs, labs, lines = [], [], []
        for q in parts:
            r = q['full'][0]; lab = next((x['label'] for x in q['full'] if x['label']), ''); m = re.match(r'(\S+?)(?: ([^:]+))?:', lab); siglum, num = (m[1], m[2] or '') if m else (r['item'], '')
            ps = [x for f in q['full'] + [z for z in q['rs'] if z['why'] == 'a part of the article' and z['title'] and tkey(z['title']) == tkey(q['title'])] for x in (f.get('pa'), f.get('pz')) if x]; a, z = (min(ps), max(ps)) if ps else (int(r['pdf']),) * 2
            o = r['off']; pg = (lambda x: str(x + o) if x + o > 0 else '{%d}' % x) if o is not None else (lambda x: '{%d}' % x)
            if r['typed']: pages = '¶ ' + '–'.join(dict.fromkeys(str(x) for x in (a, z)))
            else: pages = '–'.join(dict.fromkeys((pg(a), pg(z))))
            m = re.match(r'(\d{4})\.(.+)$', num); y = re.search(r'\d{4}', r['date'] or ''); y2 = (m[1] if m else ((y if siglum in BOOKS else None) or re.search(r'\d{4}', num) or re.search(r'\d{4}', JOUR.get(siglum, ('', ''))[1] if '[sen dato' in (r['date'] or '') else '') or y or [''])[0])
            sup = supplement(q['it'], a)
            if sup:
                n1 = [x for f in q['full'] for x in re.findall(r':≈?(\{?\d+\}?)', f['label'] or '')]; pages = '–'.join(dict.fromkeys((min(n1, key=lambda x: int(x.strip('{}'))), max(n1, key=lambda x: int(x.strip('{}')))))) if n1 else pages
            pages = PAGES.get((q['it'], tkey(q['title'])), pages)
            u = re.match(r'(UEADok|UnivKong)(\d)', siglum); y2 = (y2 if u and u[1] == 'UnivKong' and y2 else (UEADOK if u[1] == 'UEADok' else UNIVKONG)[u[2]]) if u else y2; copy = siglum == 'TheEsp' and num.startswith('v') and any(re.match(r'TheEsp \d', x['label']) for z in parts for x in z['full'])     # two scans of one volume: the one with the issues' own pages
            if not copy: refs.append((y2 or 's.d.', "*L'Espérantiste*, Supplément" if sup else host_of(q['it'], siglum), (m[2] if m else ''), pages, y2 if u and u[1] == 'UEADok' or u and 'sen dato' in (r['date'] or 'sen dato') else (lambda d: said(d) if not y2 or y2 in d else y2)(issue_date(r['item'], a, r['date']) or ''), a)); labs.append(f"{siglum} {num}:{pages.replace('¶ ','¶')}".replace(' :', ':'))
            lines += [(x, 'the work' if x['cls'] in ('W', 'W2') else x['why']) for x in q['rs']]
        refs = list(dict.fromkeys(refs)); refs.sort(key=lambda x: (x[0], x[1], re.sub(r'\D', '', x[2]).zfill(4), min([i for i, z in enumerate(MON) if z in x[4]] or [0]), x[5]))
        one = collections.OrderedDict()
        for y, sg, num, pages, date, a in refs: one.setdefault((y, sg, num, '' if num else date), []).append((pages, a, date))
        def joined(v):
            z = []; pre = '¶ ' if all(p.startswith('¶') for p, *_ in v) else ''
            for p, *_ in v:
                n0 = [int(x) for x in re.findall(r'\d+', p)]; z.append((n0[0], n0[-1], p.replace('¶ ', '')) if n0 else (0, 0, p))
            z = sorted(set(z)); keep = [x for x in z if not any(q != x and ('{' in q[2]) == ('{' in x[2]) and q[0] <= x[0] and x[1] <= q[1] for q in z)]; return pre + ', '.join(x[2] for x in keep)
        refs = [(k[0], k[1], k[2], joined(v) if len(v) > 1 else v[0][0], v[0][2], v[0][1]) for k, v in one.items()]
        t = parts[0]['title']; tshow = f'«{trim(t)}»' if t and not all(r.get('lead') for q in parts for r in q['full']) else f"[{desc(parts[0]['obj'])}]"
        host, last = '', None
        for y, sg, num, pages, date, _ in refs:
            j = 'En: ' + JOUR[sg][0].rstrip('. ') if sg in BOOKS else sg if '*' in sg else f'*{JOUR.get(sg, (sg, None))[0]}*'; nn = f"n-ro {num.lstrip('0')}" if num and not num.startswith('#') else (date or '')
            host += (('; ' if host else '') + (f'{j}, ' if j != last else '') + (f'{y}, ' if last and y != ly and num else '') + (('' if pages.startswith('¶') else 'p. ') + pages if sg in BOOKS else f'{nn}: {pages}')); last, ly = j, y
        role = ' (trad.)' if tr else ''
        hd = WHO[st]['heading']; hd += '.' if role and re.search(r'\b[^\W\d_]$', hd) else ''; ref = f"{hd}{role}. {refs[0][0].rstrip('.')}. {tshow}. {host}."
        rd = [r for q in parts for r in q['full'] if r.get('read')]
        sure = ('leganto: ' + ('certa' if all(r['read'] == 'certain' for r in rd) else 'verŝajna')) if rd and len(rd) == sum(len(q['full']) for q in parts) else 'certa' if t and all(any(r.get('head') for r in q['full']) for q in parts) else 'verŝajna: la titolo ne trovita kiel titolo' if t else 'certa subskribo; sen titolo'
        es = []
        for x, _ in lines:
            e = byL.get(x['L'])
            if e and e not in es: es.append(e)
        keyt = tkey(t); inc = 'jes' if keyt and any(keyt == c or (len(keyt) > 12 and (c.startswith(keyt) or keyt.startswith(c))) for c in CATART) else ''
        out.append(dict(stem=st, year=refs[0][0], title=tshow, role='trad.' if tr else '', ref=ref, sigla=', '.join(dict.fromkeys(labs)), certainty=sure, several='jes' if any(r.get('several') for q in parts for r in q['full']) else '', reprint='jes' if any(r.get('reprint') for q in parts for r in q['full']) else '', in_catalogues=inc, lines=len(lines), mentions=sum(len(e[4]) for e in es), entries=' | '.join(e[0] for e in es), covers=' ‖ '.join(f"{x['item']}, PDF {x['pdf']}, l. {x['l']} «{x['quo'][:60]}» ({w})" for x, w in lines)))
    for it in sorted({q['it'] for ps in W.values() for q in ps} - set(HOST)):
        L = JA.text(it) or []; L = L if isinstance(L, list) else L.split('\n'); n = sum(bool(SUPPL.search(x)) and len(x) < 70 for x in L)
        if n >= 4 and n * 400 > len(L) and not it.startswith(('lesperantiste-', 'larevuo-', 'lingvo-internacia-190')): print('   LOOK: a supplement? the reference must say so:', it, n)
    for lab in sorted({y for ps in W.values() for q in ps if q['it'] not in HOST for y in [next((x['label'] for x in q['full'] if x['label']), '')] if y}):
        if not re.match(r'\S+(?: (?:\d{4}(?:[.#][\w/–-]+)?|\d{1,3}))?:', lab): print('   LOOK: the siglum said more than the reference:', lab)
    return sorted(out, key=lambda x: (x['year'], x['title']))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('stems', nargs='+'); ap.add_argument('--tag', default='2026-12-14s'); ap.add_argument('--out', default='.'); ap.add_argument('--answers', nargs='*', default=[], help="folders of the readers' answers"); ap.add_argument('--jobs', type=int, default=4); a = ap.parse_args()
    stems = [s for s in (list(WHO) if a.stems == ['all'] else a.stems) if not os.path.exists(os.path.join(a.out, f'OWN-WORKS-{s}.tsv')) or a.stems != ['all']]     # «all» goes on where it stopped
    ANS = answers(a.answers)
    for st in stems:
        try:
            with multiprocessing.get_context('fork').Pool(a.jobs) as pool: Z = pool.starmap(run, [(st, a.tag, (i, a.jobs)) for i in range(a.jobs)])
        except Exception as e:
            if len(stems) == 1: raise
            print('FAILED', st, repr(e)[:200], flush=True); continue
        rows, cat, prof = [r for z in Z for r in z[0]], Z[0][1], Z[0][2]; read = apply(st, rows, ANS); W = works(st, rows, cat, prof); c = 'cls why src item label pdf pr l n head sig next at date obj title fact quo tail'.split()
        for name, head, body_ in ((f'OWN-LINES-{st}.tsv', c, sorted(rows, key=lambda r: (r.get('src', ''), r.get('item', ''), r.get('n') or 0))), (f'OWN-WORKS-{st}.tsv', list(W[0]) if W else ['none'], W)):
            with open(os.path.join(a.out, name), 'w', encoding='utf-8', newline='') as fh:
                w = csv.writer(fh, delimiter='\t', lineterminator='\n'); w.writerow(head); w.writerows([[r.get(x, '') for x in head] for r in body_])
        print(st, len(rows), 'lines', dict(collections.Counter(r['cls'] for r in rows)), '|', len(W), 'works', sum(1 for w in W if w['in_catalogues']), 'in the catalogues', '| settled by readers', read); print('   doubtful:', dict(collections.Counter(r['why'] for r in rows if r['cls'] == 'D')))
