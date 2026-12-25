"""forename_evidence.py: may the TOWN alone join a printed name to a person? One test for every tool that joins by a town.

Used by tools/town-joins-check.py (the count over the published lines) and directory-extract.py's borne_out() (the join, shared
by every directory and bibliography extractor), so the two cannot disagree. THE RULING (Ezri, 2026-12-20 03:05; the dress
runbook, «The town alone never overrides an initial»; found on G. Lundgren of Hedemora, joined to J. Lundgren):
  a different initial        no join: another person, until a text joins them                                     → off
  a possible spelling        the join stays between two known forms of one forename (Karl, Carl), or between a printed
                             initial and a form written out in the profile; two single letters are not enough     → keep / off
                             an initial the profile has, but for a bearer elsewhere, none of its bearers in that town having
                             it: held «?» (a surname's profile may hold several people: G. Lundgren of Hedemora, where the
                             profile knows J., «agreed» with a Lundgren of another town, 2026-12-20 09:5x)          → hold
  no initial printed         stays where the profile has one bearer in that town; with two or more, held «?»      → keep / hold
  no forename in the profile stays (the editor); where entries with different
                             initials join one such profile, none of them does                                    → keep / off
  two forenames written out   agree only as forms of one name, as a shortening, or one letter apart (Ezri, 2026-12-20 10:2x:
                             Rose passed for René, Jules for Jean, by the first letter); else held «?»; a bare initial in
                             the profile, «M.» included, agrees by its letter                                     → hold
  «M.» alone                 monsieur in the 1905 congress list (74% of its lone initials) and before a title («M. le
                             chanoine»): no initial. Elsewhere (4.5–6.4%) an initial: it joins the bearer in that town whose
                             forename begins with M, the profile's main bearer too; with none, held «?», never off
                             («Sro M. Kübler», Zürich, had joined a J.) (the same)                                → keep / hold
  THE FIVE OF 2026-12-20 13:3x (Ezri, on cupel 32's changed lines and Garak's finds; mended by Miles 13:4x):
  a title with its hyphen    «F-ino», «S-ino», «S-ro», «D-ro» give no F, S or D (they were cut at the hyphen)
  a particle before          «Otto de Beus», «J. van Dam»: the profile's lines are read past it (they had read as no forename)
  a particle as the surname  «Johannes van den Hout» is no DEN; a person so named takes only a name that ends in it  → off
  a double surname           takes a printed name only where its last word is printed: «H. J. Howard» is no Howard
                             Hulme                                                                                 → off
  the same full forename     in an independent line of the profile (no directory tool's) that gives the town too: the join
                             stays, printed once or often                                                          → keep
  initials                   in such a line join too, printed once or often, where every initial printed on both sides agrees
                             (V. C. Nixon, Bournville); a single one (G. Mainardi, Milano) only where no other bearer of the
                             surname in that town has a forename of the same letter, else held «?» (Ezri, 2026-12-20 14:2x) → keep / hold
  a first word that is a forename is never the surname («Joseph Pirnay-Demez» is not a JOSEPH)                     → off
A look's ruling on one printed name and one person (dowse/TOWN-INITIALS-RULINGS.tsv, «sama» or «alia») goes before them all.
Evidence: the forenames the profile's OWN lines print beside the surname; lines a town joined (they may carry the same mistake)
and lines of «alia persono» are left out. Reads only. Miles."""
import collections, csv, os, re, unicodedata

G = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "published", "heterophony-resources", "geniza")
RULINGS = os.path.join(G, "dowse", "TOWN-INITIALS-RULINGS.tsv")
CONFLICTS = os.path.join(G, "dowse", "TOWN-SILENT-CONFLICTS.tsv")   # written by town-joins-check.py --write-conflicts
HON = set("""sro so sino fino finoj sinoj sroj droj dro dr mr mrs mm miss ms mme mlle herr frau fraulein fraulino sinjoro sinjorino
sinjoroj profesoro profo prof pastro abato rev reverend kolonelo generalo ingeniero ingenieroj doktoro markizo markizino grafo grafino
barono baronino kapitano kuracisto notario advokato juna patrino patro kaj de la van von der den du le en al el por pri che elektis
reelektis estas prezidanto sekretario kasisto delegito konsulo klubo stelo esp esperanto me vid vidu lau post danke ankau nia nova don
dona madame monsieur senor sr sra sir lady major majoro leutenanto frato fratino edzino vidvino sron sinon finon dron gesroj ges prro
et und and inghe ing inz dipl hon lt col kol cap kapt mag lic cand stud pres sek direktoro redaktoro poeto kamarado samideano
referendaro bankhaus kommerzienrat kommerzienral kommerzialrat gebr gebruder geheimer geheimen geheimrat editerio editore editorial eldonejo
idofestskribo festskribo junulino junulo respektinda medicinisto prokuratoro prokuroro pastoro pastor pfarrer oberlehrer lehrer rektor direktor
gesinjoroj trad red eld presita kun dum sub chef saint san vickonsulino vickonsulo instruisto pagho studento librejo""".split())
PART = {"de", "la", "le", "van", "von", "der", "den", "du", "des", "das", "dos", "da", "di", "del", "ten", "ter", "af", "zu", "vom", "zum", "zur", "della"}
HEAD = re.compile(r"^- \$\$\$ (.+?) \$\$\$\s*(\([^)]*\))?")
# THE FORMS OF ONE FORENAME, a group a line, accents off (Esperanto, the national forms, the usual short forms)
FORMS = [g.split() for g in """karl carl karlo karolo carlo carlos charles karol karel carolus charly chas karoly karlis kaarlo chs carles
joseph josef joza jozka josa jozefo josefo jose giuseppe josep jozef jozsef iosif jos josip osip pepa jef jusepe yosef
johann joannes jvan johano johannes jan jean john ivan giovanni juan joao hans janos johan jon jens ian joh janis jovan ioan hannes jaan juhan yohan jno johanno jack joan
wilhelm vilhelmo vilhelm william guillaume guillermo guglielmo willem willy wilh wm vilem vilmos viljo will vilho
louis lovis ludwig ludoviko luis luigi lodewijk lajos ludvik ludvig ludovic ludovicus ludwik luiz lluis lewis
henri henriko heinrich henry enrico enrique hendrik henrik jindrich genrih henryk hinrich hindrik heinr enric henrique henricus harry hy
franz francisko francois francesco francisco frank frans frantisek ferenc franciszek francis frant franjo franc
friedrich frederiko frederic frederick federico fritz frits friedr fredrik frederik fryderyk bedrich fridrik fred frigyes fridrih frid fridr
georg georgo george georges giorgio jorge jerzy jiri gyorgy georgi jurij juri jorgen georgij egor jordi joris jurgen geo yrjo goran
wincenty vincento vincent vicente vincenc vicent vincenz vincenzo vikentij vince
viktor wiktor victor vittorio viktoro viktoras
vladimir vladimiro wladimir woldemar voldemar valdemar waldemar volodymyr wlodzimierz voldemaro
walter walther valter gualterio waltero
theodor teodoro theodore teodor fjodor feodor fedor teodors teodoras tivadar fedoro
anton antono antonio antoine antonin antoni anthony antonij antal antoon antonius
kasimir kazimierz casimir kazimiro kazimir casimiro
jakob jakobo jacques james giacomo jacob jacobo jaime jaume jakub jacobus jakov iakov jas jaques jako
stephan stefan stefano stephen etienne esteban istvan stepan stjepan szczepan stevan stephane steven
stanislav stanislaw stanislao stanislas stan estanislao stanislavo
michael mihaelo mikaelo michel mihail miguel michele mihaly michal mikael mikhail mihael mihailo mikelo miquel
nikolaus nikolas nikolao nikolaj nicolas nicola nikola nicolaas niels nils mikolaj miklos nikolai nicolaus klaus nicolo
paul paulo pavel pablo paolo pawel pal pavlo pau
peter petro pierre pietro pedro piotr petr petrus petar per peder pere pieter petras pjotr
alexander aleksandro alexandre alessandro alejandro aleksandr aleksander sandor alex aleks aleksandar alexandr alexandro alejo
andreas andreo andre andrea andrew andrej andres andrzej andras anders andrei andries ondrej
eugen eugeno eugene eugenio evgenij eugeniusz jeno evgeni evzen evgen
eduard eduardo edvardo edward edouard edoardo edvard eduards edw
emil emilo emile emilio emiel
ernst ernesto ernest arnost erno
adolf adolfo adolphe adolphus
albert alberto
albrecht
adalbert adalberto vojtech wojciech
alfred alfredo alfr
arthur arturo artur
august augusto auguste augustus
gustav gustavo gustave gustaf gusztav gust gustaw
hermann hermano herman ermanno german germano herm
hugo ugo hugh hugues
isidor isidoro izidoro izidor isidore izydor izoro
isaak isaac izaako isaako izaak izak
israel izrael izraelo
innokentij inocento innocent innocente innocenzo innokentii
ignaz ignacy ignaco ignacio ignace ignac hynek
julius julio jules giulio juliusz gyula
julian juliano juljan julien giuliano julijan
konrad conrad konrado corrado kurt curt
konstantin constantin konstanteno constantino costantino konstantinos constant
christian kristiano kristian chr cristian
christoph krzysztof christophe kristoforo cristoforo christopher cristobal
klemens clemens clement clemente klemento kliment
klara clara claire klaro
kamilla camilla kamila camille kamilo camillo kamil camil camilo
katharina katarina catherine caterina katarino ekaterina katerina catharina
karolina caroline karoline carolina karolino
lorenz laurent lorenzo laurentius lovro lars laurenz laurence lawrence lorinc vavrinec
leo leon leono leone lev lew
leopold leopoldo lipot
leonhard leonardo leonard
marie maria mary marija marya marja
margarete margareta marguerite margareto margaret margit
matthias mateo mathias matias matyas mathieu matteo mateusz matej matthew maciej
moritz maurice maurico mauricio maurizio maurits moric maurycy mauro
max maksimo maxim maksim maximilian maxime massimo maks maximiliano
martin marteno martino marton marcin martinus
otto otono otton othon ottone oto
oskar oscar oskaro
philipp filipo philippe filippo felipe filip
raimund raimundo raymond ramon raimondo rajmund ramono raymund
richard ricardo riccardo rikardo rich ryszard
robert roberto robertus robt rob
rudolf rudolfo rodolphe rodolfo rezso rudolph
samuel samuelo
sigmund zygmunt zikmund zsigmond sigismund sigismond segismundo
simon simono simeon szymon semen
sophie sofia zofia sofio zofja
thomas tomaso tommaso tomas tomasz tamas thos tom
ulrich ulriko oldrich
valentin valentino walenty valentine
wenzel vaclav venceslao wenceslas waclaw venceslas
xaver ksaver xavier javier
helene heleno helena elena jelena helen
hedwig hedvigo jadwiga hedviga
elisabeth elizabeto elisabetta elzbieta isabel erzsebet jelizaveta elizabeth
johanna johanino jeanne joanna giovanna juana jana
josefine josefino josephine jozefa giuseppina josefa
bernhard bernardo bernard bernat bernh
benedikt benedikto benoit benito benedetto benedict
bartholomaus bartolomeo barthelemy bartlomiej
cyrill kirill cirilo cyrille cyril kiril
daniel danielo daniele danilo
dominik dominiko dominique domingo domenico
dmitrij dimitri dmitri dimitr demetrio demetrius dimitar
elias elie ilja ilia ilya elija ilija iliya ilija
emanuel emmanuel manuel manel emanuele manuelo emanuelo manoel emmanuelo
erich erik eric eriko eryk
felix felikso feliks felice
ferdinand ferdinando fernando fernand nandor
gabriel gabrielo gabriele gavriil
gregor gregorio gregoire grigorij grzegorz grigori
gottfried godefroy gotfrido goffredo godfrey
gerhard gerardo gerard
hieronymus jerome hieronimo jeronimo girolamo hieronim jeronymo geronimo geronymo
hippolyt hippolyte ippolito hipolito
joachim joaquin joakimo joaquim gioacchino joachimo
sergej sergio serge sergius sergeo
vasilij vasilo basile basilio vasil wassili basil wasyl vassilij
vera wiera vjera wera
krodegango crodegango
arno arnold arnoldo arnaud
bruno
edgar edgard
edmund edmond edmundo edmondo
edwin edvino
erwin ervino
gaston gastono
gilbert gilberto
hannah hanna anna anno anne ana
ida
luise louisa louise luiza luiso luisa
marcel marcelo marcello
oswald osvaldo oswaldo
rene renato renatus
roger rogero
siegfried sigfrido zygfryd
victoria viktorio
wolfgang volfgango
alfons alphonse alfonso alphonso alonso alfonse
alexis aleksej alexej aleksjej alexius aleksei
raphael rafael rafaelo raffaele
ladislaus wladyslaw ladislav laszlo ladislao vladislav wladislaw
alois aloys alojzo aloisio
lucien lucian luciano lucjan
bertha berta berthe
gertrude gertrud gertrudo
martha marta marthe
charlotte karlotte carlotta karloto
emilie emily emilia emilja
therese teresa theresa terezo tereso
susanne suzanne susanna zuzana
agnes agneso
rosa rose rozo rozsi rozsa roza rozalia
lucie lucia lucy lucja
mathilde matilda matildo
alice alico alicja
david davido
herbert herberto heriberto
hubert huberto
harald harold
hector hektor hektoro
tadeusz thaddeus tadeo
eva evo ewa eve
olga olgo
boris boriso
axel aksel akselo
claude klaudo claudio klaudio claudius
raoul raul raulo
marius mariano marian
theophile teofilo theophil teofil
jaroslav jaroslaw jaroslavo
bohumil bohumilo
roman romano romain
reinhold
werner vernero
norman
sidney sydney
angel angelo angelino
armand armando
achille achilles akilo
horace horaco horacio
sarah sara
florence florenco
florentine florentin
frida frieda friedel
ellen
emma emmo
laura lauro
ruth
blanche blanka
bela
geza
zoltan
sven
olof olaf olav ole oluf
knut
einar ejnar
arne
erland
gosta
sigurd
soren
otakar otokar
bohdan
zenon
mieczyslaw
boleslaw boleslav
bronislaw
zdenko zdenek
miroslav
milan
adam adamo
noel
urbain urban
germain germaine
yves yvon yvonne
aime
abel
cesar cezaro cesare
cecil cecile cecilia
celestin celestino
clarence
cornelis kornelis cornelius
dirk
egon
elmer
evald ewald
ezequiel
fergus
fidel
gerrit
gino
guido gvido
hjalmar
honore honorio
irene ireno
isabella isabelle
jesus
julia julie julio
kate
leonie
leonce
lothar lothaire
lucas lukas luc
lydia
marc mark marcus marko
nestor
nina
norbert norberto
patrick
pascal
percy percival
prosper
ralph
roland rolando
romeo
rupert
sally
sebastian sebastiano sebastien
silvio silvia
stella
tilly
tobias
valerie valeria
valery valerij
virgil virgilio virgile
wallace
mabel
ethel
edith
grace
jane
ella
lillian lilian
howard
minnie
nellie
annie
fanny
hilda
lina
henriette henrietta
madeleine magdalena magdaleno
marion
albin albino
salvador salvatore
santiago
gunnar
holger
ingeborg
torsten thorsteinn
nathan
moses mozes moise
abraham abram abrahamo
salomon solomon
aron
bernardino
camil
daphne
eleonore eleonora
ernestine
eveline
federigo
gaetano
gennaro
helmut
horst
inez ines
jonas
jonko
kalman
karla
lambert lamberto
leopoldine
maud
melanie
nadejda nadja
natalie natalia
pauline paulina paulino
petronella
rachel
regina
rosalie
rosina
selma
severin
stella
theresia
ursula
wanda
zofie
florencio
florian
fulgencio
hilario hilaire
jacinto jacint
lazare lazaro lazar
mauricia
modesto
narciso
olinto
osmany
ponciano
rodrigo
saturnino
serafin
severo
tito
venancio
adele adelaide adela
alan allan
aldo
alma
alvaro
amedee amadeo amadeus
amelia amelie
amy
anatolo anatole
anita
antoinette antonia antonie antonietta antonina antonino
archibald
augustin agustin agostino augusteno augustin
baptiste bautista batista
beatrice
benjamin benjameno beniamino
berthold bertoldo
betty
birger
brigitte birgit birgitta brigitta brita britta
carmen
clyde
constance
cora
czeslaw ceslao
daisy
denis dionizo dionys
dino
dolors dolores
donald
dora dorothy dorothea doroteo doris
douglas
edna
eino
elin
elsa elsbeth elsie else ilse
emmy
erna
esther ester
eugenia eugenie
flora
franziska francisca francisko
gabrielle gabriella gabriela
genevieve genoveva
georgette georgina
gladys
gordon
gottlieb teofilo
graham
grete greta
guy
harriet
heinz
helmi
hristo
irma
ivy
janet
jennie jenny
jessie
jordan
jost
juliette
justin justino justus
kathe katharine kate kathleen
kenneth
kosta
lee
lena
leonid leonido
leslie
lily lilly lili
lionel
lucienne
mae may
magnus
maude
mina minna
nancy
nora
olive olivia
paula
pino giuseppino
ramona
reginald
renee
rolf
russell
stanley
wilfred wilfrid wilfried
winifred
warren
vasilj vasile""".split("\n")]
ORTH = {frozenset(x) for x in "ck vw ij iy jy kx cq kq sz".split()}   # one sound, two letters: Karl/Carl, Viktor/Wiktor, Ivan/Jvan
_BY = collections.defaultdict(set)
for _i, _g in enumerate(FORMS):
    for _f in _g: _BY[_f].add(_i)


def fold(s):
    s = unicodedata.normalize("NFD", s.replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("Ø", "O").replace("ß", "ss").replace("ı", "i"))
    return re.sub(r"[\u0300-\u036f]", "", s)


def lev1(a, b):
    """a and b one letter apart at most"""
    if a == b: return True
    if abs(len(a) - len(b)) > 1: return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]


TITLEH = re.compile(r"(?<![A-Za-z])(?:Ge-?[sS]?|[SFDG]|Prof|s|f|d)\.?-(?:d?r?in(?:oj?n?)|roj?n?|rinoj?n?|anoj?n?|aninoj?n?|oj?n?|[mn]oj?n?|RO|INO|RINO|Ro|Ino)(?![A-Za-z])\.?")
SMALL = ("van", "von", "der", "den", "ten", "ter", "du", "des", "dos", "di", "del", "af", "zu", "vom", "zum", "zur", "della")   # read past before any surname;
# «de», «la», «le», «da» only before a surname that has its own particle: «artikolo de Privat» names no forename


def toks(s):
    """the words of a name, double ones apart; «F-ino», «S-ro», «D-ro» stay one word, a title"""
    return [t for t in re.split(r"[\s-]+", TITLEH.sub(" Sro ", fold(s))) if t]


def bare(t):
    return re.sub(r"[^A-Za-z]", "", t)


def ocr(b):
    """the OCR's «Il», «ll», «II» for H, «Q» for C, «VW» for W at a forename's head («Ilenri», «II. Favre», «QAMILLA»)"""
    if b.lower() in _BY: return b
    b = re.sub(r"^(?:Il|II|ll|lI|IL)(?=[eaouiEAOUI]|$)", "H", b)
    b = re.sub(r"^Q(?![uU])", "C", b)
    b = re.sub(r"^VW", "W", b)
    if len(b) >= 4 and "c" in b[1:].lower():   # the Esperanto model's «ĉ» for «é»: «Josĉ», «Renĉ», «Andrĉ»
        for x in {b[0] + b[1:].replace("c", "e").replace("C", "E"), *(b[:i] + ("e" if b[i] == "c" else "E") + b[i + 1:] for i in range(1, len(b)) if b[i] in "cC")}:
            if x.lower() in _BY: return x
    return b


def is_title(t):
    """a title or a small word; never a lone capital: «E.», «I.», «Y.» are initials (read as «e», «i», «y» in the first count,
    2026-12-20 02:5x, they were dropped). «D"», «S"», «F"» are D-ro, S-ro, F-ino as the OCR prints them."""
    b = bare(t)
    if len(b) == 1: return not b.isupper() or bool(re.match(r"[DSF]['\"»”°’]", t))
    return b.lower() in HON or b.lower() in PART


def groups(b):
    """the forename groups a written-out form, or an abbreviation of three letters or more, belongs to"""
    b = b.lower()
    if b in _BY: return _BY[b]
    if len(b) < 3: return set()
    return {i for f, g in _BY.items() if f.startswith(b) for i in g}


NOT_NAMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "forename-not-names.txt")   # words seen beside many surnames that name nobody
with open(NOT_NAMES, encoding="utf-8") as _fh: _BAD = {w for l in _fh if not l.startswith("#") for w in l.split()}
TWO = set("ch th fr st ed ph cl em al jo iv ad fe hj ge kr gu gm wm".split())   # two letters that shorten a forename; the rest is the OCR's
TRADE = re.compile(r"(?:anwalt|advokato|isto|istino|estro|anto|ejo|ujo|ujsro|ilo|aro|ado|ajxo|eco|meister|mann|teur|seur|rnik|ovic|evic|iceto?)(?:j?n?)$")


def names(b):
    """may this word beside a surname be a forename or its initial? (the profile's side, where titles, trades, towns and the
    OCR's scraps stand beside the surname as often)"""
    if not b.isalpha(): return False   # «M. (?)», counted apart
    if len(b) == 1: return b.isupper()
    if len(b) == 2: return b.lower() in TWO or (b.isupper() and b not in ("MM", "SS", "ST", "EO", "OJ"))
    l = b.lower()
    if re.search(r"[A-Z]{2,}[a-z]|[a-z][A-Z]", b) or l.startswith("esperant"): return False   # two words the OCR ran together
    if l in _BY: return True
    if l in _BAD or l in HON or l in PART: return False
    return bool(groups(l)) or not TRADE.search(l)


def is_forename(b):
    return b.lower() in _BY and len(b) >= 4


def head_tokens(head):
    """the surname's words, its particles left out; a surname that is itself a particle (DEN) stands whole"""
    ws = [bare(t).lower() for t in toks(head) if len(bare(t)) > 1]
    return [w for w in ws if w not in PART] or ws


def is_particle(head):
    ws = [bare(t).lower() for t in toks(head) if bare(t)]
    return bool(ws) and all(w in PART for w in ws)


def surname_fits(head, shown):
    """("", or why the printed name cannot be this person's by its surname): a particle is never the surname of «van den Hout»;
    a double surname wants its last word printed"""
    ws = [bare(t).lower() for t in toks(re.sub(r"\s*\(.*", "", head)) if len(bare(t)) > 1]   # the qualifier in its bracket is no surname
    first = shown.split(",")[0] if "," in shown else shown
    pr = [bare(t).lower() for t in toks(re.sub(r"\([^)]*\)?|[«»“]|,?\s+el\s+.*$", " ", shown)) if bare(t)]
    if is_particle(head):
        last = [bare(t).lower() for t in toks(first) if bare(t)]
        return "" if last and last[-1] == ws[-1] else "PARTICLE"
    ws = [w for w in ws if w not in PART and w not in ("y", "e", "jr", "sr")]
    if len(ws) < 2 or not pr: return ""
    w = ws[-1]
    ok = any(x == w or x.endswith(w) and len(w) > 3 or (len(w) >= 4 and len(x) >= 4 and (lev1(x, w) or slip(x, w))) for x in pr)
    return "" if ok else "DOUBLE SURNAME"


def in_head(t, hs):
    b = bare(t).lower()
    return any(b == h or (len(h) >= 4 and len(b) >= 4 and lev1(b, h)) for h in hs)


DEGREE = re.compile(r"[,\s]\s*(?:L\.?\s*L\.?\s*[DB]|Ph\.?\s*D|[BM]\.?\s*Sc|F\.?\s*B\.?\s*E\.?\s*A|F\.?\s*R\.?\s*G\.?\s*S|M\.?\s*R\.?\s*C\.?\s*S)\.?(?=[\s,.;)]|$)")   # «Pollen, L. L. D.»: a degree, no initials


def forenames(shown, hs, kn=()):
    """the forenames or initials printed with a surname, in any of its printed orders («J. Lundgren», «Lundgren, J.», «Chavet
    (Gabriel)», «Masson Paul»), the surname's own words and titles left out. None: the name is the head whole («Parker Stephen»
    for STEPHEN PARKER). «FORENAME»: the head is the printed forename, the surname another word («Joseph Pirnay-Demez»)"""
    shown = re.sub(r"(?<![A-Za-z])([A-Z])['’]\.", r"\1.", DEGREE.sub(" ", shown))   # «F'. M. Sexton»: the OCR's apostrophe
    shown = re.sub(r"(?<![A-Za-z])[IFSDP][”\"“]\s+(?=[A-Z]\.)", " ", shown)   # «I” E. M. Eklund»: F-ino
    br = [ocr(bare(t)) for x in re.findall(r"\(([^)]*)\)?", shown) for t in toks(x) if bare(t) and not is_title(t)]
    kl = {k.lower() for k in kn}
    br = [b for b in br if b[0].isupper() and (len(b) <= 2 or groups(b) or b.lower() in kl)]
    s = re.sub(r"\([^)]*\)?|[«»“]|,?\s+el\s+.*$", " ", shown)   # «Fichot, el Auxerre»: the town is no forename
    turned = False
    if "," in s:
        a, b = s.split(",", 1)
        if any(in_head(t, hs) for t in toks(a)): s, turned = b.split(",")[0] + " " + a, True
    ts = [t for t in toks(s) if bare(t)]
    at = [i for i, t in enumerate(ts) if in_head(t, hs)]
    if len(at) > 1 and len(at) == len(ts): return None
    cut = at[0] if at else max(len(ts) - 1, 0)
    out = [ocr(bare(t)) for t in ts[:cut] if not is_title(t)]
    out = [b for b in out if b[0].isupper() and not (len(b) > 2 and b.lower() in _BAD and b.lower() not in _BY)]
    if out or br: return (out + br)[:3]
    if at:
        after = [t for t in ts[at[-1] + 1:] if not is_title(t)]
        word = next((bare(t) for t in after if len(bare(t)) >= 3 and bare(t)[0].isupper()), "")
        if len(hs) == 1 and is_forename(hs[0]) and word and not turned and word.lower() not in _BY: return "FORENAME"
        for t in after[:3]:
            b = ocr(bare(t))
            if b[0].isupper() and (len(b) <= 2 or b.lower() in _BY): out.append(b)
            else: break
    return out[:3]


def own_lines(lines):
    """a profile's fact lines less those a town joined (they may carry the same mistake) and those of «alia persono»"""
    return (l for l in lines if l.startswith("- $$$") and "laŭ la urbo" not in l and "alia persono" not in l and "la legilo de la grupoj" not in l)


STYPE = r"(?:rue|r|avenue|av|aven|boulevard|bd|boul|quai|place|pl|chemin|route|cours|allee|faubourg|faub|passage|impasse|via|viale|corso|calle|rua|plaza|ulica|ul|str|strato|strada|avenuo|placo|bulvardo)"
SAFTER = r"(?:street|st|road|rd|terrace|avenue|av|ave|square|sq|lane|crescent|place|grove|gardens|drive|str|strasse|gasse|platz|straat|laan|gade|gatan|gata|vej|utca|ut|allee)"
SSUF = re.compile(r"(?:str|strasse|straat|gasse|platz|gade|gatan|gata|vej|laan|utca|weg|allee|kade|gracht)$")
NOSTREET = set("""pagho page prese linio numero nro membroj jaro januaro februaro marto aprilo majo junio julio augusto auguste septembro oktobro novembro
decembro januara februara marta aprila maja junia julia augusta septembra oktobra novembra decembra kongreso serio volumo universala esperanto apart apartado telefono
janvier fevrier mars avril juin juillet aout septembre octobre novembre decembre""".split())


def addresses(text):
    """{(street word, number or «»)}: a word beside a house number, or a street's name by its type without one"""
    s = re.sub(r"['’]", " ", fold(text)).lower(); out = set()
    ws = [w for w in re.findall(r"[a-z]+|\d+", s)]
    ok = lambda w: len(w) >= 4 and w.isalpha() and w not in NOSTREET and not re.fullmatch(STYPE + "|" + SAFTER, w) and w not in HON
    num = lambda w: w.isdigit() and 1 <= len(w) <= 3
    typ = lambda w: bool(re.fullmatch(STYPE + "|" + SAFTER, w)) or w in PART or w in ("saint", "sainte", "bis", "ter", "nro") or (w.isalpha() and len(w) <= 2)
    for i, w in enumerate(ws):
        if num(w):
            for step in (1, -1):   # past «rue de la» to the first real word
                j = i + step
                while 0 <= j < len(ws) and typ(ws[j]) and abs(j - i) <= 4: j += step
                if 0 <= j < len(ws) and abs(j - i) <= 5 and ok(ws[j]): out.add((ws[j], w))
        elif ok(w) and (SSUF.search(w) and len(w) > 6 or any(re.fullmatch(STYPE, x) for x in ws[max(0, i - 1):i]) or
                        (i >= 2 and ws[i - 1] in PART | {"l", "d"} and any(re.fullmatch(STYPE, x) for x in ws[max(0, i - 3):i - 1])) or
                        (i + 1 < len(ws) and re.fullmatch(SAFTER, ws[i + 1]) and ws[i + 1] not in ("st", "str"))): out.add((w, ""))
    return out


def same_address(entry, per, head="", town=""):
    """do an entry's addresses meet one the profile's independent lines give in the town? the forenames printed there, or None. The same
    street and number; or the same street where one of the two prints no number (Ezri, 2026-12-20 17:12)"""
    no = {bare(x).lower() for x in toks(head)} | {bare(x).lower() for y in town.split("|") for x in toks(y)}
    mine = {(w, n) for w, n in addresses(entry) if w not in no and w not in _BY and not any(len(x) >= 4 and lev1(w, x) for x in no)} if entry else set()
    if not mine: return None
    nums = collections.defaultdict(set)
    for w, n in mine: nums[w].add(n)
    theirs = collections.defaultdict(set)
    for k in per:
        if isinstance(k, tuple) and k[0] == "@": theirs[k[1]].add((k[2], k[3]))
    who = set(); hit = False
    for w, ns in nums.items():
        for v, xs in theirs.items():
            if not (v == w or min(len(v), len(w)) >= 6 and lev1(v, w)): continue
            mn, tn = ns - {""}, {n for n, _ in xs} - {""}
            for n, first in xs:
                if n and n in mn or (not mn or not tn) and (n == "" or not mn): hit = True; who.add(first)
    return who if hit else None


def scan(lines, head, towns=()):
    """({forename as printed: times} beside the surname in the profile's own lines; {town: {first forename: times}} on the own
    lines that name the town)"""
    c = collections.Counter(); per = {t: collections.Counter() for t in towns}; hs = head_tokens(head)
    homes = {bare(w).lower() for t in towns for x in t.split("|") for w in toks(x)}
    lone = is_particle(head); skip = set(SMALL) | (PART if any(bare(t).lower() in PART for t in toks(head)) else set())
    if not hs: return c, per
    rx = re.compile(r"(?<![A-Za-z])(?:" + "|".join(map(re.escape, hs)) + r")(?![A-Za-z])", re.I)
    trx = {t: re.compile(r"(?<![A-Za-z])(?:" + "|".join(r"[\s.'’-]+".join(map(re.escape, [w for w in re.split(r"[\s.'’-]+", fold(x)) if w])) or re.escape(fold(x)) for x in t.split("|")) + r")(?![A-Za-z])", re.I) for t in towns if t}
    for l in own_lines(lines):
        free = "en la profilo⟧" not in l   # an independent line: no directory tool's join
        fld = re.sub(r"⟦[^⟧]*⟧|⟵.*", "", HEAD.sub("", l)).split(" · "); said = " ; ".join(fld[2:4]) if len(fld) > 4 else ""   # the fact and its quotation, never the locator
        doc = re.search(r"· ([^·]+?), (?:PDF|¶|p\.|l\.|n-ro|§) ?\d", l); doc = doc.group(1).strip() if doc else ""
        for x in re.findall(r"loĝado: ([^};,]+)", l): homes.update(bare(w).lower() for w in toks(x))
        l = fold(re.sub(r"⟦[^⟧]*⟧|⟵.*", "", HEAD.sub("", l)))
        here = [t for t, r in trx.items() if r.search(l)]
        if free and here and said:
            fs = [bare(x) for x in re.findall(r"[A-Z][a-z]+", fold(said)) if written(bare(x))]
            near_ = [x for x in fs if re.search(r"(?<![A-Za-z])" + x + r"\.?\s+(?:[A-Z][a-z]*\.?\s+){0,2}(?:" + "|".join(map(re.escape, hs)) + r")(?![A-Za-z])|(?:" + "|".join(map(re.escape, hs)) + r"),?\s+" + x + r"(?![A-Za-z])", fold(said), re.I)]
            for w, n in addresses(said):
                for t in here: per[t][("@", w, n, near_[0] if near_ else "")] += 1
        n0 = sum(c.values())
        for m in rx.finditer(l):
            if lone and re.match(r"\s+[A-Z]", l[m.end():m.end() + 3]): continue   # «van den Hout» names no DEN
            back = l[max(0, m.start() - 60):m.start()].split()[-6:] if l[m.start() - 1:m.start()] == " " else []
            while back and bare(back[-1]).lower() in skip and not re.search(r"[.,;:)]$", back[-1]): back.pop()
            back = back[-3:]
            first, seen = "", []
            for i, t in reversed(list(enumerate(back))):
                b = ocr(bare(t))
                if t in ("da", "dos", "das") and seen and i and is_forename(bare(back[i - 1])) and back[i - 1][0].isupper(): continue
                if not b or not b[0].isupper() or re.search(r"[,;:)(/·»«!?]$", t): break
                if t.endswith(".") and len(b) > 4: break
                if is_title(t) or in_head(b, hs): break
                if b == "M" and t.endswith(".") and not (i and (re.fullmatch(r"[A-Z]\.", back[i - 1]) or re.fullmatch(r"(?:D-?ro|Dr|D[\"”“°]|(?:[SF]|D-?r|S-?r)-?ino|Miss|Mrs|Frau)\.?", back[i - 1]))):   # «Z. M. Den», «D-ro M. Kandt», «S-ino M. C. Pollock»: an initial
                    c["M. (?)"] += 1
                    if not first:
                        for x in here:
                            per[x]["M. (?)"] += 1
                            if free: per[x][("", "M. (?)")] += 1
                    break
                c[b] += 1; first = b; seen.append(b)
            a1 = a = re.match(r",?\s\(?((?:[A-Z][a-z]?\.[ -]?){1,3})", l[m.end():m.end() + 16])
            if a:
                got = [t for t in re.findall(r"[A-Z][a-z]?", a.group(1)) if not is_title(t)]
                for t in got: c[t] += 1
                first = first or (got[0] if got else "")
            a = re.match(r",?\s\(?([A-Z][a-z]{2,})(?:[),.;]|\s(?:de|van|von|d['’]))", l[m.end():m.end() + 26])
            if a and not first and is_forename(a.group(1)): c[a.group(1)] += 1; first = a.group(1)
            if first and free:
                for t in per:
                    for x in {first, *seen}: per[t][("~", x, "")] += 1   # on an independent line, whatever its town
            if first:
                for t in here:
                    per[t][first] += 1
                    if free:
                        for x in {first, *seen}:
                            per[t][("", x)] += 1   # on an independent line
                            if doc: per[t][("#", x, doc)] += 1   # and in which document
                        per[t][("§", " ".join(reversed(seen)) if seen else " ".join(got) if a1 else first)] += 1   # its forenames in their order
            for x in seen[:-1]:
                for t in per: per[t][(seen[-1], x)] += 1   # wherever printed: the pair tells one person, not the town
        if free and here and sum(c.values()) == n0 and len(fld) > 4 and re.search(r"\{(?:ofico|profesio|lo[a-z]+ado)\b|\+lo[a-z]+ado:", fold(fld[1])):
            for t in here:
                if trx[t].search(fold(fld[1] + " ; " + fld[2])): per[t][("°", "", "")] += 1
    other = toks(head)
    if len(other) == 2 and "-" not in head and other[0].lower() not in PART: c["(" + other[0].title() + ")"] += 1
    # A TOWN BEFORE THE SURNAME IS NO FORENAME («von Katowice Tichawski», Garak 2026-12-20 14:16): the towns the profile's lines live
    # in, and those asked about, unless the word is a forename too (Florence, Nancy)
    gone = {k for k in c if len(k) > 3 and k.lower() in homes and k.lower() not in _BY}
    for k in gone: del c[k]
    for t in per:
        for k in [k for k in per[t] if (set(" ".join(k).split()) & gone if isinstance(k, tuple) else k in gone)]: del per[t][k]
    return c, per


def slip(a, b):
    """two letters apart, five letters or more, the same first letter: one name the OCR read two ways («Felicien», «Fiicien»). Only
    for counting a town's bearers; a printed forename against the profile's goes by match()"""
    a, b = a.lower(), b.lower()
    if a[0] != b[0] or min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 2: return False
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q, d[0] = d[0], i
        for j, y in enumerate(b, 1): q, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, q + (x != y))
    return d[-1] <= 2


def match(p, k):
    """one printed forename against one of the profile's: «same» (the same name, or a bare initial's letter), «other» (two
    forenames written out that share only the first letter: Rose and René), «form» (known forms of one forename, or a
    printed initial and a form written out in the profile), «letters» (two single letters that may stand for each other), «»"""
    k = k.strip("()")
    if len(p) == 2 and p.isupper() and len(k) != 2 and k[:1].upper() == p[0]: p = p[0]   # «JA», «FA»: two initials run together, no abbreviation; across spellings they stay two («KR. Fiquet» is no Charles)
    if len(k) == 2 and k.isupper() and len(p) != 2 and p[:1].upper() == k[0]: k = k[0]
    p, k = p.lower(), k.lower()
    if not p or not k: return ""
    if p[0] == k[0]:
        a, b = sorted((p, k), key=len)
        # TWO LETTERS agree only with a forename they can shorten: «Wm.» William, never «Ap.» Adolf (Ezri, 2026-12-20 14:59)
        if len(a) == 2 and a != b and not shortens(a, b): return "other"
        if len(a) <= 2: return "same"
        if groups(p) & groups(k) or p.startswith(k) or k.startswith(p) or lev1(p, k): return "same"
        a, b = sorted((p, k), key=len)
        if not re.search(r"[aeiouy]", a[1:]):   # a shortening by its consonants: «Frz.» for Franz, «Hch.» for Heinrich
            it = iter(b)
            if all(x in it for x in a): return "same"
        return "other"
    if len(p) >= 5 and len(k) >= 5 and lev1(p, k): return "same"   # the OCR's first letter: «Uharles» for Charles
    pair = frozenset((p[0], k[0])) in ORTH   # a lone initial crosses spellings only, never languages: «G. Lundgren» is no John (Giovanni)
    if len(p) <= 2 and len(k) <= 2: return "letters" if pair else ""
    if len(p) <= 2: return "form" if pair and any(f.startswith(p) for i in groups(k) for f in FORMS[i]) else ""
    if len(k) <= 2: return "letters" if pair and any(f.startswith(k) for i in groups(p) for f in FORMS[i]) else ""
    return "form" if groups(p) & groups(k) else ""


def classify(fn, kn):
    """AGREES · SPELLING (known forms: the join stays) · LETTERS (only a letter could agree: no join) · DIFFERS · FORENAME ·
    NO-INITIAL · SILENT"""
    if fn is None: return "AGREES"
    if fn == "FORENAME": return "FORENAME"
    ks = [k for k in kn if k != "M. (?)" and names(k.strip("()"))]
    if not fn: return "NO-INITIAL"
    if "M. (?)" in kn and any(x[0] == "M" for x in fn): return "AGREES"
    if not ks: return "SILENT"
    got = {match(p, k) for p in fn for k in ks}
    return "AGREES" if "same" in got else "SPELLING" if "form" in got else "OTHER FORENAME, SAME LETTER" if "other" in got else "LETTERS" if "letters" in got else "DIFFERS"


def bearers(per, town=""):
    """how many persons of the surname the profile's own lines name in that town: the first forenames, forms of one joined; one
    in twenty or fewer, or printed once among ten or more, is taken for the OCR's"""
    raw = per
    tw = [bare(t).lower() for x in town.split("|") for t in toks(x)]
    link = [k for k, n in per.items() if isinstance(k, tuple) and len(k) == 2 and n >= 2 and names(k[0]) and names(k[1])]
    per = [(x, n) for x, n in per.most_common() if not isinstance(x, tuple) and names(x) and not (len(x) > 3 and any(t.startswith(x.lower()) or x.lower().startswith(t) for t in tw if len(t) > 3))]
    tot = sum(n for x, n in per); cl = []
    for x, n in per:
        for c in cl:
            if any(match(x, y) not in ("", "other") or match(y, x) not in ("", "other") or slip(x, y) for y in c[0]): c[0].append(x); c[1] += n; break
        else: cl.append([[x], n])
    for a, b in link:   # «Harold» and «Bolingbroke», written out, in two groups: one person
        if len(a) < 3 or len(b) < 3: continue
        i = next((c for c in cl if a in c[0]), None); j = next((c for c in cl if b in c[0]), None)
        if i and j and i is not j: i[0] += j[0]; i[1] += j[1]; cl.remove(j)
    # a lone S, D, F or M is as often the start of S-ro, D-ro, F-ino, M.: it needs a fifth of the mentions
    few = lambda c: set(x.lower() for x in c[0]) <= set("sdfm") and c[1] < tot / 5
    cl = sorted((c for c in cl if not few(c) and (tot < 10 or (c[1] >= 2 and c[1] >= tot / 20))), key=lambda c: -c[1])
    if len(cl) < 2: return [c[0] for c in cl]
    # WHO COUNTS AS A SECOND BEARER (Ezri, 2026-12-20 17:12; «Junulino», «Editerio», a lone «J.» had counted): a known forename written
    # out, on an independent line that names the town, no form or slip of the first's own names; or a lone initial that two independent
    # documents print there and that fits none of them
    real = [c for c in cl if any(written(x) for x in c[0])] or cl
    first = real[0]; base = {x for x in first[0] if len(x) > 2}; own = set(first[0])
    for k, n in raw.items():   # his further names, printed with a written-out one of his twice or more («Harold Bolingbroke Mudie»)
        if isinstance(k, tuple) and len(k) == 2 and n >= 2 and names(k[0]) and names(k[1]) and base & {k[0], k[1]}: own |= {k[0], k[1]}
    # initials run together are one person's: «DL. Guyot» (D-ro L.) beside L., «HW» beside W., «FG» beside G. (2026-12-20, the trial)
    run2 = lambda x, y: len(x) == 2 and x.isupper() and y[0].upper() in x
    fits = lambda x: any(match(x, y) not in ("", "other") or match(y, x) not in ("", "other") or slip(x, y) or near2(x, y) or run2(x, y) or len(x) == 1 and run2(y, x) for y in own)
    out = [first[0]]
    for c in cl:
        if c is first: continue
        full = [x for x in c[0] if written(x) and raw.get(("", x))]
        if full:
            if not any(fits(x) for x in full): out.append(c[0])
        elif not any(len(x) > 2 for x in c[0]):
            docs = {k[2] for k in raw if isinstance(k, tuple) and k[0] == "#" and k[1] in c[0]}
            if len(docs) >= 2 and not any(fits(x) for x in c[0]): out.append(c[0])
    return out


def written(x):
    """a known forename written out"""
    return len(x) >= 3 and x.lower() in _BY


def near2(a, b):
    """one name the OCR read two ways where the first letter is lost or doubled: «ltobert», «Hene» beside Robert, Rene"""
    a, b = a.lower(), b.lower()
    return min(len(a), len(b)) >= 4 and (lev1(a, b) or lev1(a[1:], b) or lev1(a, b[1:]))


def name_key(s):
    """a printed name without its order, dots or commas"""
    return " ".join(sorted(bare(t).lower() for t in toks(TITLEH.sub(" ", fold(s)).replace(",", " ").replace(".", " ")) if bare(t) and bare(t).lower() not in HON - PART))


_R = _C = None
def ruling(head, shown):
    """«sama» or «alia», where a look has ruled on this printed name and this person, else ''"""
    global _R
    if _R is None:
        _R = {}
        if os.path.exists(RULINGS):
            with open(RULINGS, encoding="utf-8") as fh:
                for r in csv.DictReader((l for l in fh if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE):
                    _R[(r["person"], name_key(r["printed name"]))] = r["ruling"]
    return _R.get((head, name_key(shown)), "")


def silent_conflict(head):
    """a profile with no forename of its own that entries with different initials join by a town: none of them does"""
    global _C
    if _C is None:
        _C = set()
        if os.path.exists(CONFLICTS):
            with open(CONFLICTS, encoding="utf-8") as fh: _C = {l.split("\t")[0] for l in fh if l.strip() and not l.startswith(("#", "person\t"))}
    return head in _C


def same_letter(p, per):
    """how many persons with a written-out forename of this initial's letter the profile's lines name in the town; a known
    forename counts though printed once (Gaetano beside Giovanni), an unknown word printed once among ten or more, or one mention
    in twenty, is the OCR's, as in bearers(); «Ed.» asks for an Ed-"""
    cl, tot = [], sum(n for k, n in per.items() if not isinstance(k, tuple) and names(k))
    for k, n in per.most_common():
        if isinstance(k, tuple) or len(k) < 3 or not names(k) or match(p, k) not in ("same", "form"): continue
        if len(p) == 2 and p[0].lower() == k[0].lower() and not k.lower().startswith(p.lower()) and not groups(k) & {i for f, g in _BY.items() if f.startswith(p.lower()) for i in g}: continue
        c = next((c for c in cl if any(match(k, y) in ("same", "form") or slip(k, y) for y in c[0])), None)
        if c is None: cl.append([[k], n])
        else: c[0].append(k); c[1] += n
    return sum(1 for c in cl if tot < 10 or any(is_forename(k) for k in c[0]) or (c[1] >= 2 and c[1] >= tot / 20))


TITLE2 = {"fr", "br", "sr", "ks"}   # Frato, Brother, Sister, ksiądz: where they fit no forename, they may be none


def shortens(a, b):
    """may the two letters a shorten the forename b? its letters in their order («Wm.» William, «Ed.» Edward), or a form of it"""
    a, b = a.lower(), b.lower(); it = iter(b)
    return a[0] == b[0] and all(x in it for x in a) or bool(groups(b) & {i for f, g in _BY.items() if f.startswith(a) for i in g})


def initials(fn, per):
    """do the printed initials meet an independent line of the profile that gives the town? «yes», «two» (a single initial, and two
    bearers there with that letter) or «»"""
    if not isinstance(fn, list) or not fn: return ""
    out = ""
    for k in per:
        if not (isinstance(k, tuple) and k[0] == "§"): continue
        ks = [x for x in k[1].split() if names(x) or len(x) == 2 and x[0].isupper() and x[1].islower() and x.lower() not in PART and x.lower() not in ("en", "la", "le", "el", "st", "dr", "sr")]   # «An. Iv. Edref», «Al. Torres»
        apart = lambda v: [y for x in v for y in (x if len(x) == 2 and x.isupper() else [x])]   # «A.-O.» stands as «AO»
        ks, fn = apart(ks), apart(fn)
        if len(fn) > 1 and len(fn) == len(ks) and all(len(x) == 1 for x in fn + ks) and sorted(fn) == sorted(ks): return "yes"   # «O. A.» and «A.-O. Ehlin»
        pairs = list(zip(fn, ks))
        if not pairs or all(len(a) > 2 and len(b) > 2 for a, b in pairs): continue   # forenames written out go by their own rule
        if any(match(a, b) not in ("same", "form") for a, b in pairs): continue
        # «Ap. Larsson» met by «A.», «Ad.» or «Adolf» Larsson, where the town's lines write out Adolf: «Ap.» shortens another (Garak, 14:50)
        a, b = pairs[0]
        if len(pairs) == 1 and len(a) == 2 and not (len(b) > 1 and shortens(a, b)) and any(
                not isinstance(x, tuple) and is_forename(x) and x[0].lower() == a[0].lower() and not shortens(a, x) for x in per): out = "two"; continue
        if len(pairs) > 1 or same_letter(fn[0], per) < 2: return "yes"
        out = "two"
    return out


def title_like(w):
    """a title the OCR damaged by a letter: «Nev.», «Paslro»"""
    return any(len(h) >= 3 and lev1(w.lower(), h) for h in HON)


def monsieur(shown, source=""):
    """is this name's lone «M.» monsieur? In the 1905 congress list, and before a title or «le, la» and a common noun"""
    if "nomaro-de-la-kongresanoj-1905" in (source or ""): return True
    m = re.search(r"(?<![A-Za-z])M\.?\s+(?:(?:le|la|l['’])\s*[a-z]|(?:l[ea]\s+)?([A-Za-z-]+\.?))", fold(shown))
    if not m: return False
    if not m.group(1): return True
    w = bare(m.group(1)).lower()
    return len(w) > 1 and w in HON and w not in PART and w not in ("kaj", "et", "und", "and", "en", "al", "el", "por", "pri")


def verdict(head, shown, kn, per, conflict=None, town="", source="", entry=""):
    """plain_verdict(), then THE ADDRESS (Ezri, 2026-12-20 17:12; the editor's yes too): an entry held between two bearers joins where its
    street and number stand in an independent line of the town, unless both are known there; where the printed forename or initial
    differs, the entry goes to a look and never joins by itself. entry: the entry's own text, its address in it"""
    do, why = plain_verdict(head, shown, kn, per, conflict, town, source)
    if do == "keep" or not entry or why in ("RULED ALIA", "RULED NECERTA", "PARTICLE", "DOUBLE SURNAME", "FORENAME"): return do, why
    who = same_address(entry, per, head, town)
    if who is None: return do, why
    if why in ("NO-INITIAL, TWO BEARERS", "ONE INITIAL, TWO OF THAT LETTER THERE"):
        at = [b for b in bearers(per, town) if any(match(x, y) in ("same", "form") for x in who if x for y in b)]
        return ("keep", "SAME ADDRESS") if len(at) < 2 else (do, why)
    return "hold", "SAME ADDRESS: TO A LOOK" if why in (INITIAL_BY_TOOLS, NOBODY_THERE, SURNAME_THERE) else "SAME ADDRESS, ANOTHER NAME: TO A LOOK"


INITIAL_BY_TOOLS = "INITIAL ONLY BY TOOL JOINS"   # no independent line of the profile prints it
SURNAME_THERE = "THERE WITHOUT A FORENAME"   # an independent line places the surname there, by office, trade or residence, and prints no forename
NOBODY_THERE = "NOT PLACED THERE"   # an independent line prints it, but none with this town


def plain_verdict(head, shown, kn, per, conflict=None, town="", source=""):
    """(«keep» | «off» | «hold», the class) for a join by the town alone. per: the town's {first forename: times}; conflict: the
    silent profile's entries disagree (None: from the conflicts file)"""
    r = ruling(head, shown)
    if r == "sama": return "keep", "RULED SAMA"
    if r == "alia": return "off", "RULED ALIA"
    if r == "necerta": return "hold", "RULED NECERTA"
    no = surname_fits(head, shown)
    if no: return "off", no
    fn = forenames(shown, head_tokens(head), kn)
    if fn == ["M"] and monsieur(shown, source): fn = []
    c = classify(fn, kn)
    there = [x for b in bearers(per, town) for x in b]
    here = isinstance(fn, list) and (any(match(p, k) in ("same", "form") for p in fn for k in there) or (per.get("M. (?)") and fn and len(fn[0]) > 2 and fn[0][0] == "M"))
    here = here or isinstance(fn, list) and any(isinstance(k, tuple) and k[0] == "" and len(k[1]) > 2 and names(k[1]) and len(p) > 2 and match(p, k[1]) in ("same", "form") for p in fn for k in per)
    # «Nev. R. C. Bindley», «Paslro J. Ashby»: a damaged title before the initials is no forename
    while isinstance(fn, list) and len(fn) > 1 and len(fn[0]) > 2 and not is_forename(fn[0]) and not any(names(k) and len(k) > 2 and match(fn[0], k) in ("same", "form") for k in kn) and not (fn[0][0] == "M" and "M. (?)" in kn and not re.search("[a-z]r$|ro$", fn[0])) and (title_like(fn[0]) or initials(fn, per) != "yes"): fn = fn[1:]
    met = "" if fn == ["M"] else initials(fn, per)
    here = here or met == "yes"
    # the profile's main bearer (half its own mentions or more) stays joined where the town's lines happen to name another
    # («Raymond Van Melckebeke», Anvers): the default is the join (the editor, 2026-12-20)
    ok = {k: n for k, n in kn.items() if names(k.strip("()"))}
    # AN INITIAL THE PROFILE HAS ONLY THROUGH TOOL JOINS IS NO INITIAL OF THE PROFILE (Ezri, 2026-12-20 17:37; H. Lehner of Bern, joined
    # to Walter Lehner of Basel): the initial and the town must both stand on one independent line, and silence is no evidence. The main
    # bearer too is counted on independent lines only
    ind = {k[1]: n for k, n in per.items() if isinstance(k, tuple) and k[0] == "~" and names(k[1])}
    main = isinstance(fn, list) and fn and sum(n for k, n in ind.items() if match(fn[0], k) in ("same", "form")) * 2 >= sum(ind.values()) > 0
    placed = isinstance(fn, list) and (met == "yes" or any(isinstance(k, tuple) and k[0] == "" and len(k[1]) > 2 and names(k[1]) and len(p) > 2 and match(p, k[1]) in ("same", "form") for p in fn for k in per)
                                       or bool(fn) and len(fn[0]) > 2 and fn[0][0] == "M" and bool(per.get(("", "M. (?)")))
                                       or fn == ["M"] and any(isinstance(k, tuple) and k[0] == "" and (k[1] == "M" or written(k[1])) and match("M", k[1]) in ("same", "form") for k in per))
    if fn == ["M"] and ok: return ("keep", "AGREES") if placed or main else ("hold", "M. ALONE, NO SUCH BEARER THERE")
    if met == "two" and len(fn) == 1 and len(fn[0]) <= 2 and not main and c in ("AGREES", "SPELLING"): return "hold", "ONE INITIAL, TWO OF THAT LETTER THERE"
    if c in ("AGREES", "SPELLING"):
        if not fn or placed or main: return "keep", c
        if there and not here: return "hold", "ANOTHER BEARER THERE"
        # no independent line prints any forename: the profile is silent, and its rule holds: the join stays, unless the entries disagree
        if not ind: return ("keep", c) if not (silent_conflict(head) if conflict is None else conflict) and all(any(match(p, k) in ("same", "form") for p in fn) for k in ok) else ("hold", INITIAL_BY_TOOLS)
        if per.get(("°", "", "")): return "hold", SURNAME_THERE
        return "hold", NOBODY_THERE if any(match(p, k) in ("same", "form") for p in fn for k in ind) else INITIAL_BY_TOOLS
    if c.startswith("OTHER"): return "hold", c
    if c in ("DIFFERS", "LETTERS") and fn and all(x.lower() in TITLE2 for x in fn): return "hold", "TWO LETTERS, PERHAPS A TITLE"   # (the same rule)
    if c in ("DIFFERS", "LETTERS", "FORENAME"): return "off", c
    if c == "NO-INITIAL": return ("hold", "NO-INITIAL, TWO BEARERS") if len(bearers(per, town)) > 1 else ("keep", "NO-INITIAL, ONE BEARER")
    if conflict is None: conflict = silent_conflict(head)
    if conflict and fn == ["M"]: return "hold", "M. ALONE, NO SUCH BEARER THERE"   # never off
    return ("off", "SILENT, INITIALS DISAGREE") if conflict else ("keep", "SILENT")
