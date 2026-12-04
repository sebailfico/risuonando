"""Costruisce data/collaterals.json: i percorsi dei 15 luò (vasi di collegamento), dentro il corpo.

Uso:  python -I tools/build_collaterals.py

Fonte del percorso: Língshū (靈樞), cap. 10 «Jīngmài» (經脈), testo di pubblico dominio
(zh.wikisource, 黃帝內經/靈樞第三卷). Il testo dice dove vanno i luò, non a che profondità:
la geometria qui sotto è un'interpretazione, disegnata qualche millimetro sotto la pelle
(o fino agli organi, quando il testo li nomina). Va verificata da chi conosce la materia.

- Luò longitudinale: il percorso descritto nel testo, a partire dal punto luò.
- Luò trasversale: dal punto luò al punto yuán del canale accoppiato (convenzione diffusa;
  il Língshū dice solo «別走 …», «va verso …»).

Dati usati (tutti in data/, CC BY-SA 4.0): pelle (skin.glb), punti (points.json), linee dei canali
(meridians.json). Le posizioni degli organi sono i centri dei rispettivi modelli nel livello
"organ" di Acu361 1.0.1 (Z-Anatomy, CC BY-SA 4.0), misurati una volta e riportati qui sotto.
Solo libreria standard di Python.
"""
import json
import math
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')

SOURCE = {
    'title': '黃帝內經/靈樞第三卷 (經脈第十)',
    'url': 'https://zh.wikisource.org/wiki/%E9%BB%83%E5%B8%9D%E5%85%A7%E7%B6%93/%E9%9D%88%E6%A8%9E%E7%AC%AC%E4%B8%89%E5%8D%B7',
    'revid': 2520099,
}

# Testo del percorso di ogni luò (Língshū, cap. 10), senza la parte sui sintomi.
TEXT = {
    'LU': '手太陰之別，名曰列缺，起於腕上分間，並太陰之經，直入掌中，散入於魚際。……別走陽明也。',
    'HT': '手少陰之別，名曰通里，去腕一寸半，別而上行，循經入於心中，繫舌本，屬目系。……別走太陽也。',
    'PC': '手心主之別，名曰內關，去腕二寸，出於兩筋之間，循經以上，繫於心包絡心系。',
    'SI': '手太陽之別，名曰支正，上腕五寸，內注少陰。其別者，上走肘，絡肩髃。',
    'LI': '手陽明之別，名曰偏歷，去腕三寸，別入太陰。其別者，上循臂，乘肩髃，上曲頰偏齒，其別者，入耳合於宗脈。',
    'TE': '手少陽之別，名曰外關，去腕二寸，外繞臂，注胸中，合心主。',
    'BL': '足太陽之別，名曰飛揚，去踝七寸，別走少陰。',
    'GB': '足少陽之別，名曰光明，去踝五寸，別走厥陰，下絡足跗。',
    'ST': '足陽明之別，名曰豐隆，去踝八寸，別走太陰。其別者，循脛骨外廉，上絡頭項，合諸經之氣，下絡喉嗌。',
    'SP': '足太陰之別，名曰公孫，去本節之後一寸，別走陽明。其別者，入絡腸胃。'
          '……脾之大絡，名曰大包，出淵液下三寸，布胸脇。',
    'KI': '足少陰之別，名曰大鍾，當踝後繞跟，別走太陽。其別者，並經上走於心包，下外貫腰脊。',
    'LR': '足厥陰之別，名曰蠡溝，去內踝五寸，別走少陽。其別者，經脛上睪，結於莖。',
    'CV': '任脈之別，名曰尾翳，下鳩尾，散於腹。',
    'GV': '督脈之別，名曰長強，挾膂上項，散頭上，下當肩胛左右，別走太陽，入貫膂。',
}

# Punto luò e punto yuán del canale accoppiato (luò trasversale).
LUO = {
    'LU': ('LU7', 'LI4'), 'LI': ('LI6', 'LU9'), 'ST': ('ST40', 'SP3'), 'SP': ('SP4', 'ST42'),
    'HT': ('HT5', 'SI4'), 'SI': ('SI7', 'HT7'), 'BL': ('BL58', 'KI3'), 'KI': ('KI4', 'BL64'),
    'PC': ('PC6', 'TE4'), 'TE': ('TE5', 'PC7'), 'GB': ('GB37', 'LR3'), 'LR': ('LR5', 'GB40'),
    'CV': ('CV15', None), 'GV': ('GV1', None),
}

# Punti di altri canali toccati dai percorsi (oltre al punto yuán del luò trasversale): quelli su cui
# il percorso è ancorato. Nell'atlante restano visibili e selezionabili anche quando si guarda un solo canale.
CONTACTS_LONG = {
    'LU': ['PC8'],                                   # 直入掌中: centro del palmo
    'LI': ['ST6'],                                   # 曲頰: angolo della mandibola
    'ST': ['BL7', 'BL10'],                           # 上絡頭項: testa e nuca
    'SP': ['ST18', 'LR14', 'LR13', 'GB25', 'GB22'],  # 布胸脇: il grande luò sul torace e sui fianchi
    'SI': ['LI15'],                                  # 絡肩髃
    'KI': ['BL23'],                                  # 外貫腰脊: colonna lombare
    'TE': ['LU2', 'CV17'],                           # 注胸中: davanti alla spalla, centro del petto
    'CV': ['ST27', 'SP15'],                          # 散於腹
    'GV': ['BL44', 'BL7', 'GB17'],                   # 別走太陽 (scapole), 散頭上
}
CONTACTS_TRANS = {'KI': ['BL61']}                    # 繞跟: il trasversale gira dietro il calcagno

# Reperi interni (mm, sistema di Acu361: +x verso la sinistra del corpo, +y in alto, +z davanti).
# Centri dei modelli degli organi (livello "organ" di Acu361); quelli "di lato" sono del lato sinistro
# e si specchiano per il destro.
HEART = (22.8, 1290.8, 24.6)
STOMACH = (38.3, 1166.4, 40.0)
HEART_SYSTEM = (8.0, 1352.0, 22.0)          # grandi vasi sopra il cuore (心系)
SIDED = {
    'below_heart': (18.0, 1240.0, 42.0),      # sotto il cuore, sopra il diaframma
    'pericardium': (62.0, 1292.0, 44.0),      # superficie del cuore verso il lato
    'pericardium_front': (14.0, 1290.0, 72.0),
    'small_intestine': (32.0, 1000.0, 55.0),  # digiuno
    'colon': (22.0, 1098.0, 58.0),            # colon trasverso
    'tongue_root': (6.0, 1508.0, 30.0),       # radice della lingua (舌本)
    'neck_mid': (8.0, 1400.0, 8.0),
    'eye_system': (18.0, 1586.0, 42.0),       # dietro l'occhio (目系)
    'eye': (33.0, 1590.0, 64.0),              # centro del bulbo oculare
    'teeth': (36.0, 1536.0, 58.0),            # arcata dentaria, di lato
    'ear_canal': (62.0, 1568.0, 10.0),
    'inner_ear': (46.0, 1572.0, 6.0),
    'throat': (8.0, 1484.0, 18.0),            # laringofaringe (喉嗌)
    'beside_cervical': (24.0, 1508.0, -22.0),
    'testis': (20.7, 741.4, 56.2),
    'penis': (4.0, 770.0, 76.0),
    'lumbar_front': (30.0, 1036.0, 12.0),
    'lumbar_body': (18.0, 1045.0, -45.0),     # corpo vertebrale lombare, di lato
    'axilla_in': (100.0, 1285.0, 14.0),
}

LIFT = 1.2      # le linee di meridians.json stanno 1,2 mm sopra la pelle
DEPTH = 8.0     # profondità dei luò sotto la pelle (mm)
SHALLOW = 5.0   # su mani e piedi
STEP = 5.0      # passo dei campioni nel file finale (mm)


# ---------------------------------------------------------------------------
# Vettori
# ---------------------------------------------------------------------------
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def dist(a, b): return math.sqrt(dot(sub(a, b), sub(a, b)))
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def unit(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


# ---------------------------------------------------------------------------
# Pelle: vertici, normali (mediate lungo le cuciture) e ricerca del vertice più vicino
# ---------------------------------------------------------------------------
def load_skin():
    buf = open(os.path.join(DATA, 'skin.glb'), 'rb').read()
    jlen = struct.unpack('<I', buf[12:16])[0]
    j = json.loads(buf[20:20 + jlen])
    bin0 = 20 + jlen + 8
    prim = j['meshes'][0]['primitives'][0]

    def read(i):
        a = j['accessors'][i]
        bv = j['bufferViews'][a['bufferView']]
        off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return struct.unpack_from('<%df' % (a['count'] * 3), buf, off), a['count']

    pos, n = read(prim['attributes']['POSITION'])
    nrm, _ = read(prim['attributes']['NORMAL'])
    V = [(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]) for i in range(n)]
    sums = {}
    for i in range(n):
        k = tuple(round(c * 20) for c in V[i])
        s = sums.setdefault(k, [0.0, 0.0, 0.0])
        s[0] += nrm[i * 3]; s[1] += nrm[i * 3 + 1]; s[2] += nrm[i * 3 + 2]
    N = [unit(sums[tuple(round(c * 20) for c in V[i])]) for i in range(n)]
    return V, N


class Skin:
    CELL = 12.0

    def __init__(self):
        self.V, self.N = load_skin()
        self.grid = {}
        for i, v in enumerate(self.V):
            self.grid.setdefault(self.key(v), []).append(i)

    def key(self, p):
        return (int(math.floor(p[0] / self.CELL)), int(math.floor(p[1] / self.CELL)), int(math.floor(p[2] / self.CELL)))

    def nearest(self, p, k=1, ndir=None):
        """Indici dei k vertici più vicini a p (con normale concorde a ndir, se data)."""
        cx, cy, cz = self.key(p)
        for r in range(1, 9):
            cand = []
            for x in range(cx - r, cx + r + 1):
                for y in range(cy - r, cy + r + 1):
                    for z in range(cz - r, cz + r + 1):
                        for i in self.grid.get((x, y, z), ()):
                            if ndir is None or dot(self.N[i], ndir) > 0.25:
                                cand.append((dist(self.V[i], p), i))
            if len(cand) >= k:
                cand.sort()
                if cand[k - 1][0] <= r * self.CELL:  # nessun vertice più vicino fuori dalle celle viste
                    return [i for _, i in cand[:k]]
        raise RuntimeError(f'nessun vertice vicino a {p}')

    def frame(self, p, ndir=None, k=5):
        """Punto medio e normale media della pelle vicino a p."""
        idx = self.nearest(p, k, ndir)
        w = [1.0 / (dist(self.V[i], p) + 0.5) for i in idx]
        ws = sum(w)
        c = (sum(self.V[i][0] * wi for i, wi in zip(idx, w)) / ws,
             sum(self.V[i][1] * wi for i, wi in zip(idx, w)) / ws,
             sum(self.V[i][2] * wi for i, wi in zip(idx, w)) / ws)
        n = unit((sum(self.N[i][0] * wi for i, wi in zip(idx, w)),
                  sum(self.N[i][1] * wi for i, wi in zip(idx, w)),
                  sum(self.N[i][2] * wi for i, wi in zip(idx, w))))
        return c, n

    def under(self, p, depth, ndir=None):
        """Proietta p sulla pelle e lo porta 'depth' mm sotto."""
        c, n = self.frame(p, ndir)
        on = sub(p, mul(n, dot(sub(p, c), n)))  # proiezione sul piano tangente
        return sub(on, mul(n, depth)), n

    def depth_of(self, p, ndir=None):
        """Distanza con segno dalla pelle (negativa = dentro). Con ndir conta solo la pelle rivolta
        da quella parte: sotto l'ascella, per esempio, il braccio non deve contare per un punto del torace."""
        i = self.nearest(p, 1, ndir)[0]
        return dot(sub(p, self.V[i]), self.N[i]), self.N[i]

    def keep_inside(self, p, margin, ndir=None):
        """Se p è fuori dalla pelle (o troppo vicino), lo spinge dentro di 'margin' mm."""
        d, n = self.depth_of(p, ndir)
        return sub(p, mul(n, d + margin)) if d > -margin else p


# ---------------------------------------------------------------------------
# Costruzione dei percorsi
# ---------------------------------------------------------------------------
class Builder:
    def __init__(self):
        self.skin = Skin()
        pts = json.load(open(os.path.join(DATA, 'points.json'), encoding='utf-8'))['points']
        self.P = {p['id']: tuple(p['pos']) for p in pts}
        self.M = json.load(open(os.path.join(DATA, 'meridians.json'), encoding='utf-8'))['meridians']
        self.side = 'L'
        self.check = []  # campioni da verificare (sotto la pelle)

    # --- reperi ---
    def pos(self, code):
        return self.P.get(f'{code}_{self.side}') or self.P[f'{code}_M']

    def normal(self, code):
        return self.skin.frame(self.pos(code))[1]

    def sided(self, name):
        x, y, z = SIDED[name]
        return (x, y, z) if self.side == 'L' else (-x, y, z)

    def at(self, code, depth=DEPTH):
        """Punto 'depth' mm sotto la pelle in corrispondenza di un punto."""
        return self.skin.under(self.pos(code), depth)[0]

    def x_at(self, x, code):
        """Il punto 'code' spostato in x (verso il lato del percorso), per percorsi paralleli alla linea mediana."""
        p = self.pos(code)
        return (x if self.side == 'L' else -x, p[1], p[2])

    # --- tratti (ognuno: lista di campioni (punto, da_tenere_sotto_pelle)) ---
    def mer(self, meridian, codes, depth=DEPTH):
        """Lungo la linea del canale (meridians.json), sotto la pelle."""
        out = []
        lines = self.M[meridian]['lines']
        segs = lines.get(self.side) or lines['M']
        for a, b in zip(codes, codes[1:]):
            seg = next((s for s in segs if a in s['codes'] and b in s['codes']), None)
            if seg is None:
                raise KeyError(f'{meridian}: nessun tratto con {a} e {b}')
            ia, ib = seg['knots'][seg['codes'].index(a)], seg['knots'][seg['codes'].index(b)]
            run = seg['points'][min(ia, ib):max(ia, ib) + 1]
            if ia > ib:
                run = run[::-1]
            for q in run[1 if out else 0:]:
                out.append(self.skin.under(tuple(q), depth + LIFT))
        return out

    def surf(self, a, b, depth=DEPTH, step=3.0):
        """Da a a b (posizioni sulla pelle o vicine) seguendo la superficie, 'depth' mm sotto."""
        na, nb = self.skin.frame(a)[1], self.skin.frame(b)[1]
        n = max(2, int(math.ceil(dist(a, b) / step)))
        out = []
        for i in range(n + 1):
            t = i / n
            nd = unit(lerp(na, nb, t))
            probe = add(lerp(a, b, t), mul(nd, 20))  # un po' fuori, per trovare la pelle sopra il tratto
            out.append(self.skin.under(probe, depth, ndir=nd))
        return out

    def surf_path(self, positions, depth=DEPTH):
        out = []
        for a, b in zip(positions, positions[1:]):
            out += self.surf(a, b, depth)[1 if out else 0:]
        return out

    def chord(self, a, b, step=3.0):
        """Retta tra due punti interni, tenuta sotto la pelle (luò trasversali)."""
        n = max(2, int(math.ceil(dist(a, b) / step)))
        return [(lerp(a, b, i / n), True) for i in range(n + 1)]

    def deep(self, ctrl, step=3.0):
        """Curva morbida (Catmull-Rom) tra reperi interni."""
        P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
        out = []
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            n = max(2, int(math.ceil(dist(p1, p2) / step)))
            for s in range(0 if not out else 1, n + 1):
                t = s / n
                t2, t3 = t * t, t * t * t
                out.append((tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                         + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in range(3)), False))
        return out

    # --- rifinitura ---
    # Ogni campione porta con sé un'indicazione: False = dentro il corpo (curva libera tra organi),
    # True = da tenere sotto la pelle, un vettore = da tenere sotto la pelle rivolta in quella direzione.
    def _keep(self, P, K, margin):
        return [p if k is False else self.skin.keep_inside(p, margin, None if k is True else k) for p, k in zip(P, K)]

    def finish(self, pieces, margin=3.0):
        """Unisce i tratti, liscia, tiene sotto la pelle e ricampiona."""
        P, K = [], []
        for piece in pieces:
            for p, k in piece:
                if P and dist(P[-1], p) < 0.5:
                    if k is False:
                        K[-1] = False
                    continue
                P.append(p)
                K.append(k)
        for _ in range(4):  # lisciatura (gli estremi restano fermi)
            P = [P[0]] + [lerp(P[i], lerp(P[i - 1], P[i + 1], 0.5), 0.5) for i in range(1, len(P) - 1)] + [P[-1]]
        P = self._keep(P, K, margin)
        # ricampionamento a passo costante; ogni nuovo campione eredita l'indicazione del tratto
        out, outK, acc = [P[0]], [K[0]], 0.0
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            k = K[i] if K[i + 1] is not False else False
            d = dist(a, b)
            while acc + d >= STEP:
                a = lerp(a, b, (STEP - acc) / d)
                out.append(a)
                outK.append(k)
                d = dist(a, b)
                acc = 0.0
            acc += d
        if dist(out[-1], P[-1]) > 0.5:
            out.append(P[-1])
            outK.append(K[-1])
        out = self._keep(out, outK, margin)  # le corde tra campioni possono uscire nelle concavità
        self.check += [(p, k) for p, k in zip(out, outK) if k is not False]
        return [[round(c, 1) for c in p] for p in out]

    # ---------------------------------------------------------------------
    # I 15 luò. Ogni funzione restituisce le polilinee di un lato.
    # ---------------------------------------------------------------------
    def trans(self, a, b, depth=SHALLOW):
        return [self.finish([self.chord(self.at(a, depth), self.at(b, depth))])]

    def long_LU(self):
        # lungo il canale fino al polso, dritto nel palmo, poi si sparge nell'eminenza tenar (魚際)
        palm = self.skin.under(self.pos('PC8'), SHALLOW)
        main = [self.mer('LU', ['LU7', 'LU9'], SHALLOW), self.surf(self.pos('LU9'), self.pos('PC8'), SHALLOW)]
        fan = [self.pos('LU10'), lerp(self.pos('LU10'), self.pos('LU9'), 0.5), lerp(self.pos('LU10'), self.pos('LU11'), 0.4)]
        return [self.finish(main)] + [self.finish([[palm], self.surf(self.pos('PC8'), f, SHALLOW)]) for f in fan]

    def long_LI(self):
        # su per il braccio fino a LI15, poi l'angolo della mandibola (曲頰) e i denti; un ramo entra nell'orecchio
        jaw = self.at('ST6', 10)
        main = self.finish([self.mer('LI', ['LI6', 'LI15', 'LI18']), self.surf(self.pos('LI18'), self.pos('ST6')),
                            self.deep([jaw, self.sided('teeth')])])
        ear = self.finish([self.deep([jaw, self.sided('ear_canal'), self.sided('inner_ear')])])
        return [main, ear]

    def long_ST(self):
        # lungo il margine esterno della tibia e il canale fino alla testa e alla nuca, poi giù fino alla gola
        main = [self.mer('ST', ['ST40', 'ST38', 'ST30']), self.mer('ST', ['ST30', 'ST12']),
                self.mer('ST', ['ST12', 'ST9', 'ST5']), self.mer('ST', ['ST5', 'ST8']),
                self.surf_path([self.pos('ST8'), self.pos('BL7'), self.pos('BL10')], 6),
                self.deep([self.at('BL10', 6), self.sided('beside_cervical'), self.sided('throat')])]
        return [self.finish(main)]

    def long_SP(self):
        # su lungo il canale fino all'addome, poi dentro: intestino e stomaco
        a = self.finish([self.mer('SP', ['SP4', 'SP15']),
                         self.deep([self.at('SP15', 10), self.sided('small_intestine'), self.sided('colon'), STOMACH])])
        # grande luò della milza (大包): da SP21 si sparge sul torace e sui fianchi
        c = self.skin.under(self.pos('SP21'), DEPTH)
        fan = ['SP20', 'ST18', 'LR14', 'LR13', 'GB25', 'GB22']
        return [a] + [self.finish([[c], self.surf(self.pos('SP21'), self.pos(f))]) for f in fan]

    def long_HT(self):
        # su lungo il canale, nel cuore, alla radice della lingua, al sistema dell'occhio
        return [self.finish([self.mer('HT', ['HT5', 'HT1']),
                             self.deep([self.at('HT1', 10), self.sided('axilla_in'), HEART, self.sided('neck_mid'),
                                        self.sided('tongue_root'), self.sided('eye_system'), self.sided('eye')])])]

    def long_PC(self):
        # su lungo il canale fino al pericardio, poi ai grandi vasi del cuore
        return [self.finish([self.mer('PC', ['PC6', 'PC1']),
                             self.deep([self.at('PC1', 10), self.sided('pericardium'), HEART_SYSTEM])])]

    def long_SI(self):
        # sale al gomito, poi dentro il braccio fino a LI15 (肩髃)
        return [self.finish([self.mer('SI', ['SI7', 'SI8']),
                             self.deep([self.at('SI8', 10), lerp(self.at('SI8', 25), self.at('LI15', 25), 0.5),
                                        self.at('LI15', 10)])])]

    def long_TE(self):
        # gira attorno al braccio, attraversa la spalla, entra nel petto e raggiunge il pericardio
        return [self.finish([self.mer('TE', ['TE5', 'TE14']),
                             self.deep([self.at('TE14', 10), self.at('LU2', 14), self.at('CV17', 25),
                                        self.sided('pericardium_front')])])]

    def long_GB(self):
        # scende al dorso del piede (足跗)
        c = self.skin.under(self.pos('GB40'), SHALLOW)
        main = self.finish([self.mer('GB', ['GB37', 'GB40'], SHALLOW)])
        fan = [self.pos('GB41'), lerp(self.pos('GB41'), self.pos('ST42'), 0.5)]
        return [main] + [self.finish([[c], self.surf(self.pos('GB40'), f, SHALLOW)]) for f in fan]

    def long_LR(self):
        # su per la gamba lungo il canale, ai testicoli, al pene (莖)
        return [self.finish([self.mer('LR', ['LR5', 'LR12']),
                             self.deep([self.at('LR12', 10), self.sided('testis'), self.sided('penis')])])]

    def long_KI(self):
        # su lungo il canale fino al pericardio; un ramo va indietro attraverso la colonna lombare
        main = self.finish([self.mer('KI', ['KI4', 'KI10']), self.mer('KI', ['KI10', 'KI11']), self.mer('KI', ['KI11', 'KI21']),
                            self.deep([self.at('KI21', 10), self.sided('below_heart')])])
        lumbar = self.finish([self.deep([self.at('KI16', 10), self.sided('lumbar_front'), self.sided('lumbar_body'),
                                         self.at('BL23', 14)])])
        return [main, lumbar]

    def trans_KI(self):
        # gira dietro il calcagno (繞跟) e raggiunge il canale della Vescica
        heel = self.skin.nearest(add(lerp(self.pos('KI4'), self.pos('BL61'), 0.5), (0, -8, -60)))[0]
        return [self.finish([self.surf_path([self.pos('KI4'), self.skin.V[heel], self.pos('BL61'), self.pos('BL64')], SHALLOW)])]

    def long_CV(self):
        # scende da CV15 e si sparge sull'addome
        trunk = self.surf(self.pos('CV15'), self.pos('CV13'))
        start = trunk[-1]
        ends = ['CV4', 'ST27', 'SP15']
        out = [self.finish([trunk])]
        for side in ('L', 'R'):
            self.side = side
            for e in ends if side == 'L' else ends[1:]:
                out.append(self.finish([[start], self.surf(self.pos('CV13'), self.pos(e))]))
        return out

    def long_GV(self):
        # risale ai lati della colonna (挾膂) fino alla nuca, si sparge sulla testa;
        # all'altezza delle scapole un ramo per lato va verso il canale della Vescica (別走太陽)
        para = [self.pos('GV1')] + [self.x_at(18, f'GV{i}') for i in range(2, 17)]
        main = self.finish([self.surf_path(para, 10)])
        nape = self.x_at(18, 'GV16')
        heads = [self.finish([self.surf(nape, f)]) for f in (self.x_at(6, 'GV20'), self.pos('BL7'), self.pos('GB17'))]
        y15 = self.pos('BL15')[1]
        root = min(main, key=lambda p: abs(p[1] - y15))
        scap = self.finish([[(tuple(root), True)], self.surf(self.skin.under(tuple(root), 0)[0], self.pos('BL44'), 10)])
        return [main] + heads + [scap]


def build():
    b = Builder()
    out = {
        'dataset': 'Collaterali (luò) per l\'atlante 3D — derivato da Acu361 1.0.1',
        'license': 'CC-BY-SA-4.0',
        'description': 'Percorsi interni dei 15 luò secondo il Língshū, cap. 10. Interpretazione geometrica: '
                       'i percorsi corrono qualche millimetro sotto la pelle o fino agli organi nominati dal testo. '
                       'Luò trasversale: dal punto luò al punto yuán del canale accoppiato.',
        'source': SOURCE,
        'frame': 'come data/points.json (mm, +x sinistra del corpo, +y in alto, +z davanti)',
        'fields': {
            'luo_long': 'luò longitudinale: from = punti di partenza, text_zh = testo del percorso, lines = polilinee per lato (L, R; M per le linee mediane)',
            'luo_trans': 'luò trasversale: from = punto luò, to = punto yuán del canale accoppiato',
            'contacts': 'punti di altri canali toccati dal percorso',
        },
        'meridians': {},
    }
    for m, (luo, yuan) in LUO.items():
        entry = {}
        long_fn = getattr(b, f'long_{m}', None)
        if long_fn:
            lines = {}
            if m == 'CV':
                b.side = 'L'
                lines['M'] = long_fn()
            else:
                for side in ('L', 'R'):
                    b.side = side
                    lines[side] = long_fn()
            entry['luo_long'] = {'from': [luo] + (['SP21'] if m == 'SP' else []), 'contacts': CONTACTS_LONG.get(m, []),
                                 'text_zh': TEXT[m], 'lines': lines}
        if yuan:
            lines = {}
            for side in ('L', 'R'):
                b.side = side
                fn = getattr(b, f'trans_{m}', None)
                lines[side] = fn() if fn else b.trans(luo, yuan)
            entry['luo_trans'] = {'from': luo, 'to': yuan, 'contacts': CONTACTS_TRANS.get(m, []) + [yuan],
                                  'text_zh': TEXT[m], 'lines': lines}
        out['meridians'][m] = entry
        n = sum(len(pl) for e in entry.values() for side in e['lines'].values() for pl in side)
        print(f'{m}: {", ".join(entry)} — {n} campioni', flush=True)
    path = os.path.join(DATA, 'collaterals.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'scritto {path} ({os.path.getsize(path) // 1024} KB)')
    bad = 0
    for p, k in b.check:
        d, _ = b.skin.depth_of(p, None if k is True else k)
        bad += d > -1.0
    print(f'controllo: {bad} campioni su {len(b.check)} a meno di 1 mm dalla pelle')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
