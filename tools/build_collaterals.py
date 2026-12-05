"""Costruisce data/collaterals.json: i canali collaterali (luò, jīng bié, jīng jīn).

Uso:  python -I tools/build_collaterals.py

Fonte del percorso: Língshū (靈樞), cap. 10 «Jīngmài» (經脈), testo di pubblico dominio
(zh.wikisource, 黃帝內經/靈樞第三卷). Il testo dice dove vanno i luò, non a che profondità:
la geometria qui sotto è un'interpretazione, disegnata qualche millimetro sotto la pelle
(o fino agli organi, quando il testo li nomina). Va verificata da chi conosce la materia.

Grande luò dello Stomaco (虛里): Sùwèn (素問) cap. 18 «Píngrén qìxiàng lùn» (平人氣象論), zh.wikisource,
黃帝內經/素問第五卷. Non è tra i luò del Língshū: si aggiunge al luò longitudinale dello Stomaco, solo a sinistra.

Jīng bié (divergenti): Língshū cap. 11 «Jīngbié» (經別), stessa pagina di Wikisource. Corrono in profondità
fino agli organi e riemergono al collo o al viso, dove si uniscono al canale yang della coppia.
Jīng jīn (tendino-muscolari): Língshū cap. 13 «Jīngjīn» (經筋, 黃帝內經/靈樞第四卷). Sono superficiali:
fasce sulla pelle con i "nodi" (結) alle articolazioni. Le parti che il testo porta dentro il corpo
(«結於胸中», «循脊內») sono disegnate sulla superficie sopra di esse.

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
    'title': '黃帝內經/靈樞第三卷 (經脈第十, 經別第十一)',
    'url': 'https://zh.wikisource.org/wiki/%E9%BB%83%E5%B8%9D%E5%85%A7%E7%B6%93/%E9%9D%88%E6%A8%9E%E7%AC%AC%E4%B8%89%E5%8D%B7',
    'revid': 2520099,
}
SOURCE_JIN = {
    'title': '黃帝內經/靈樞第四卷 (經筋第十三)',
    'url': 'https://zh.wikisource.org/wiki/%E9%BB%83%E5%B8%9D%E5%85%A7%E7%B6%93/%E9%9D%88%E6%A8%9E%E7%AC%AC%E5%9B%9B%E5%8D%B7',
    'revid': 1529472,
}
SOURCE_SUWEN = {
    'title': '黃帝內經/素問第五卷 (平人氣象論十八)',
    'url': 'https://zh.wikisource.org/wiki/%E9%BB%83%E5%B8%9D%E5%85%A7%E7%B6%93/%E7%B4%A0%E5%95%8F%E7%AC%AC%E4%BA%94%E5%8D%B7',
    'revid': 2083675,
}
# Grande luò dello Stomaco (Sùwèn, cap. 18)
TEXT_XULI = '胃之大絡，名曰虛里，貫鬲絡肺，出於左乳下，其動應衣，脈宗氣也。'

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

# Jīng bié (Língshū cap. 11), solo il percorso.
TEXT_BIE = {
    'BL': '足太陽之正，別入於膕中，其一道下尻五寸，別入於肛，屬於膀胱，散之腎，循膂，當心入散。直者，從膂上出於項，復屬於太陽，此為一經也。',
    'KI': '足少陰之正，至膕中，別走太陽而合，上至腎，當十四椎，出屬帶脈。直者，繫舌本，復出於項，合於太陽，此為一合。',
    'GB': '足少陽之正，繞髀，入毛際，合於厥陰。別者，入季脇之間，循胸裏，屬膽，散之，上肝，貫心以上挾咽，出頤頷中，散於面，繫目系，合少陽於外眥也。',
    'LR': '足厥陰之正，別跗上，上至毛際，合於少陽，與別俱行，此為二合也。',
    'ST': '足陽明之正，上至髀，入於腹裏，屬胃，散之脾，上通於心，上循咽，出於口，上頞䪼，還繫目系，合於陽明也。',
    'SP': '足太陰之正，上至髀，合於陽明，與別俱行，上結於咽，貫舌中，此為三合也。',
    'SI': '手太陽之正，指地，別於肩解，入腋走心，繫小腸也。',
    'HT': '手少陰之正，別入於淵液兩筋之間，屬於心，上走喉嚨，出於面，合目內眥，此為四合也。',
    'TE': '手少陽之正，指天，別於巔，入缺盆，下走三焦，散於胸中也。',
    'PC': '手心主之正，別下淵液三寸，入胸中，別屬三焦，出循喉嚨，出耳後，合少陽完骨之下，此為五合也。',
    'LI': '手陽明之正，從手循膺乳，別於肩髃，入柱骨，下走大腸，屬於肺，上循喉嚨，出缺盆，合於陽明也。',
    'LU': '手太陰之正，別入淵液少陰之前，入走肺，散之太陽，上出缺盆，循喉嚨，復合陽明，此六合也。',
}
# Jīng jīn (Língshū cap. 13), solo il percorso. Varianti grafiche della pagina normalizzate
# (襖→髃, 協/恢→脇, 噛→眇; «入下，腋上出缺盆» → «入腋下，上出缺盆»).
TEXT_JIN = {
    'BL': '足太陽之筋，起於足小指，上結於踝，邪上結於膝，其下循足外側，結於踵，上循跟，結於膕。其別者，結於踹外，上膕中內廉，與膕中并上結於臀，上挾脊上項。其支者，別入結於舌本。其直者，結於枕骨上頭，下顏，結於鼻。其支者，為目上綱，下結於頄。其支者，從腋後外廉，結於肩髃。其支者，入腋下，上出缺盆，上結於完骨。其支者，出缺盆，邪上出於頄。',
    'GB': '足少陽之筋，起於小指次指，上結外踝，上循脛外廉，結於膝外廉。其支者，別起外輔骨，上走髀，前者結於伏兔之上，後者結於尻。其直者，上乘眇季脇，上走腋前廉，繫於膺乳，結於缺盆。直者，上出腋，貫缺盆，出太陽之前，循耳後，上額角，交巔上，下走頷，上結於頄。支者，結於目眥為外維。',
    'ST': '足陽明之筋，起於中三指，結於跗上，邪外上加於輔骨，上結於膝外廉，直上結於髀樞，上循脇，屬脊。其直者，上循骭，結於膝。其支者，結於外輔骨，合少陽。其直者，上循伏兔，上結於髀，聚於陰器，上腹而布，至缺盆而結，上頸，上挾口，合於頄，下結於鼻，上合於太陽，太陽為目上網，陽明為目下網。其支者，從頰結於耳前。',
    'SP': '足太陰之筋，起於大指之端內側，上結於內踝，其直者絡於膝內輔骨，上循陰股，結於髀，聚於陰器，上腹，結於齊，循腹裏，結於肋，散於胸中。其內者，著於脊。',
    'KI': '足少陰之筋，起於小指之下，並足太陰之筋，邪走內踝之下，結於踵，與太陽之筋合，而上結於內輔之下，並太陰之筋而上，循陰股，結於陰器，循脊內，挾膂，上至項，結於枕骨，與足太陽之筋合。',
    'LR': '足厥陰之筋，起於大指之上，上結於內踝之前，上循脛，上結內輔之下，上循陰股，結於陰器，絡諸筋。',
    'SI': '手太陽之筋，起於小指之上，結於腕，上循臂內廉，結於肘內銳骨之後，彈之應小指之上，入結於腋下。其支者，後走腋後廉，上繞肩胛，循頸，出走太陽之前，結於耳後完骨。其支者，入耳中。直者，出耳上，下結於頷，上屬目外眥。',
    'TE': '手少陽之筋，起於小指次指之端，結於腕，上循臂，結於肘，上繞臑外廉，上肩，走頸，合手太陽。其支者，當曲頰入繫舌本。其支者，上曲牙，循耳前，屬目外眥，上乘頷，結於角。',
    'LI': '手陽明之筋，起於大指次指之端，結於腕，上循臂，上結於肘外，上臑，結於髃。其支者，繞肩胛，挾脊。直者，從肩髃上頸。其支者，上頰，結於頄。直者，上出手太陽之前，上左角，絡頭，下右頷。',
    'LU': '手太陰之筋，起於大指之上，循指上行，結於魚後，行寸口外側，上循臂，結肘中，上臑內廉，入腋下，出缺盆，結肩前髃，上結缺盆，下結胸裏，散貫賁，合賁下，抵季脇。',
    'PC': '手心主之筋，起於中指，與太陰之筋並行，結於肘內廉，上臂陰，結腋下，下散前後挾脇。其支者，入腋，散胸中，結於臂。',
    'HT': '手少陰之筋，起於小指之內側，結於銳骨，上結肘內廉，上入腋，交太陰，挾乳裏，結於胸中，循臂，下繫於齊。',
}

# Jīng bié: punto dove si stacca (from), punto dove si unisce al canale yang della coppia (to, se lo raggiunge)
# e punti di altri canali toccati dal percorso.
BIE = {
    'BL': ('BL40', 'BL10', []),
    'KI': ('KI10', 'BL10', ['BL40', 'GV4', 'GB26']),            # 至膕中，別走太陽而合；當十四椎，出屬帶脈
    'GB': ('GB30', 'GB1', ['ST30', 'LR13', 'ST5']),             # 入毛際；入季脇之間；出頤頷中
    'LR': ('LR3', 'GB1', ['ST30', 'LR13', 'ST5']),              # 上至毛際，合於少陽，與別俱行
    'ST': ('ST31', 'ST1', []),
    'SP': ('SP11', None, ['ST31']),                             # 上至髀，合於陽明
    'SI': ('SI10', None, ['HT1']),                              # 別於肩解，入腋
    'HT': ('HT1', 'BL1', ['GB22', 'ST3']),                      # 別入於淵液；出於面，合目內眥
    'TE': ('GV20', None, ['ST12']),                             # 別於巔，入缺盆
    'PC': ('PC1', 'TE16', ['GB22', 'TE17']),                    # 別下淵液；出耳後，合少陽完骨之下
    'LI': ('LI15', 'LI18', ['ST15', 'ST17', 'ST12']),           # 循膺乳；出缺盆
    'LU': ('LU1', 'LI18', ['GB22', 'ST12']),                    # 別入淵液；上出缺盆；復合陽明
}
JIN_FROM = {'BL': 'BL67', 'GB': 'GB44', 'ST': 'ST45', 'SP': 'SP1', 'KI': 'KI1', 'LR': 'LR1',
            'SI': 'SI1', 'TE': 'TE1', 'LI': 'LI1', 'LU': 'LU11', 'PC': 'PC9', 'HT': 'HT9'}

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
    'diaphragm': (52.0, 1222.0, 36.0),        # cupola del diaframma, tra lo stomaco e il polmone (鬲)
    'lung_low': (78.0, 1268.0, 22.0),         # parte bassa del polmone, di lato al cuore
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
    # per i jīng bié
    'lung': (69.4, 1299.0, 9.4),
    'kidney': (60.0, 1105.0, -14.0),
    'large_intestine': (70.0, 1012.0, 5.0),   # colon discendente / ascendente
    'larynx': (8.0, 1496.0, 23.0),            # 喉嚨
    'pharynx': (12.0, 1525.0, 35.0),          # 咽
    'beside_throat': (16.0, 1488.0, 26.0),
    'mouth': (10.0, 1530.0, 78.0),            # 口
    'tongue_mid': (5.0, 1518.0, 48.0),        # 舌中
    'nose_root': (6.0, 1588.0, 74.0),         # 頞
    'face_in': (18.0, 1560.0, 66.0),
    'trachea': (6.0, 1420.0, 2.0),
    'cervical': (10.0, 1440.0, -60.0),        # 柱骨: colonna cervicale
    'chest_in': (40.0, 1290.0, 60.0),         # 胸中
    'upper_jiao': (18.0, 1300.0, 52.0),       # 三焦: tre livelli del tronco
    'middle_jiao': (15.0, 1150.0, 62.0),
    'lower_jiao': (15.0, 955.0, 48.0),
    'abdomen_in': (40.0, 960.0, 45.0),        # 腹裏
}
ORGANS = {  # al centro, uguali per i due lati
    'liver': (-55.0, 1178.0, 25.0), 'gallbladder': (-45.4, 1137.0, 56.3), 'spleen': (85.0, 1161.6, -4.5),
    'bladder': (0.4, 855.0, 5.0), 'anus': (0.0, 800.0, -78.0),
}

LIFT = 1.2      # le linee di meridians.json stanno 1,2 mm sopra la pelle
DEPTH = 8.0     # profondità dei luò sotto la pelle (mm)
SHALLOW = 5.0   # su mani e piedi
DEEP = 14.0     # profondità dei jīng bié lungo gli arti
JIN_LIFT = 1.0  # le fasce dei jīng jīn stanno 1 mm sopra la pelle
JIN_STEP = 6.0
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


def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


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

    def surf(self, a, b, depth=DEPTH, step=3.0, narrow=False):
        """Da a a b (posizioni sulla pelle o vicine) seguendo la superficie, 'depth' mm sotto.
        La pelle si cerca 20 mm fuori dal tratto. Con narrow (sotto l'ascella, dove il braccio è a pochi
        millimetri dal torace) quella sonda può finire nel braccio: si prova anche più vicino e si tiene
        la pelle più vicina al tratto."""
        na, nb = self.skin.frame(a)[1], self.skin.frame(b)[1]
        n = max(2, int(math.ceil(dist(a, b) / step)))
        out = []
        for i in range(n + 1):
            t = i / n
            nd = unit(lerp(na, nb, t))
            q = lerp(a, b, t)
            if not narrow:
                out.append(self.skin.under(add(q, mul(nd, 20)), depth, ndir=nd))
                continue
            best = None
            for off in (20, 8, 3):
                on, nn = self.skin.under(add(q, mul(nd, off)), 0, ndir=nd)
                d = dist(on, q)
                if best is None or d < best[0] - 4.0:
                    best = (d, on, nn)
            _, on, nn = best
            out.append((sub(on, mul(nn, depth)), nn))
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
        out = [self.finish(main)]
        if self.side == 'L':
            out.append(self.great_ST())
        return out

    def great_ST(self):
        # grande luò dello Stomaco (虛里, Sùwèn cap. 18), solo a sinistra: dallo stomaco attraverso il diaframma
        # (貫鬲) al polmone (絡肺), poi esce sotto la mammella sinistra (出於左乳下), dove batte la punta del cuore
        # (其動應衣): qui all'altezza di ST18 (乳根)
        return self.finish([self.deep([STOMACH, self.sided('diaphragm'), self.sided('lung_low'), self.at('ST18')])])

    def long_SP(self):
        # su lungo il canale fino all'addome, poi dentro: intestino e stomaco
        a = self.finish([self.mer('SP', ['SP4', 'SP15']),
                         self.deep([self.at('SP15', 10), self.sided('small_intestine'), self.sided('colon'), STOMACH])])
        # grande luò della milza (大包): da SP21 si sparge sul torace e sui fianchi
        c = self.skin.under(self.pos('SP21'), DEPTH)
        fan = ['SP20', 'ST18', 'LR14', 'LR13', 'GB25', 'GB22']
        return [a] + [self.finish([[c], self.surf(self.pos('SP21'), self.pos(f), narrow=True)]) for f in fan]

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

    # ---------------------------------------------------------------------
    # Jīng bié (divergenti): linee profonde. Ogni funzione restituisce le polilinee di un lato.
    # ---------------------------------------------------------------------
    def org(self, name):
        return ORGANS[name]

    def xin(self, x, code, depth):
        """Punto sotto la pelle accanto alla linea mediana (x mm dal centro, verso il lato del percorso)."""
        return self.skin.under(self.x_at(x, code), depth)[0]

    def para(self, codes, depth=38):
        """Lungo i muscoli ai lati della colonna (膂): sotto la linea interna della Vescica."""
        return [self.at(c, depth) for c in codes]

    def bie_BL(self):
        # dal cavo popliteo sale alla natica, entra nell'ano, vescica, rene; risale lungo la colonna,
        # all'altezza del cuore vi entra; il ramo diritto esce alla nuca (V10)
        para = self.para(['BL21', 'BL18', 'BL15', 'BL13', 'BL11'])
        main = self.finish([self.mer('BL', ['BL40', 'BL36'], DEEP),
                            self.deep([self.at('BL36', 25), self.org('anus'), self.org('bladder'), self.sided('kidney')]
                                      + para + [self.at('BL10', 15)])])
        heart = self.finish([self.deep([para[2], HEART])])  # 當心入散
        return [main, heart]

    def bie_KI(self):
        # dal cavo popliteo si unisce al divergente della Vescica, sale al rene, alla seconda lombare (十四椎)
        # ed esce verso il vaso cintura (帶脈); il ramo diritto va alla radice della lingua e alla nuca
        spine = self.xin(15, 'GV4', 30)
        main = self.finish([self.chord(self.at('KI10', DEEP), self.at('BL40', DEEP)), self.mer('BL', ['BL40', 'BL36'], DEEP),
                            self.deep([self.at('BL36', 25), self.sided('kidney'), spine])])
        belt = self.finish([[(spine, False)], self.surf_path([self.x_at(15, 'GV4'), self.pos('BL52'), self.pos('GB25'),
                                                               self.pos('GB26')], DEPTH)])
        straight = self.finish([self.deep([self.sided('kidney'), (self.sided('kidney')[0] * 0.4, 1300.0, -30.0),
                                           self.sided('neck_mid'), self.sided('tongue_root'), self.at('BL10', 15)])])
        return [main, belt, straight]

    def _gb_inner(self):
        # 入季脇之間，循胸裏，屬膽，散之，上肝，貫心以上挾咽，出頤頷中 … 繫目系，合少陽於外眥
        return [self.at('ST30', DEEP), self.at('LR13', 15), self.org('gallbladder'), self.org('liver'), HEART,
                self.sided('beside_throat'), self.at('ST5', 10), self.sided('face_in'), self.sided('eye_system'),
                self.at('GB1', 6)]

    def bie_GB(self):
        hip = self.finish([self.mer('GB', ['GB31', 'GB30'], DEEP),
                           self.surf_path([self.pos('GB30'), self.pos('GB29'), self.pos('ST31'), self.pos('ST30')], DEEP)])
        main = self.finish([self.deep(self._gb_inner())])
        face = [self.finish([[self.skin.under(self.pos('ST5'), 10)], self.surf(self.pos('ST5'), self.pos(f), 6)])
                for f in ('ST3', 'SI18')]  # 散於面
        return [hip, main] + face

    def bie_LR(self):
        # dal dorso del piede sale al pube e prosegue insieme al divergente della Vescicola Biliare
        return [self.finish([self.mer('LR', ['LR3', 'LR12'], DEEP), self.surf(self.pos('LR12'), self.pos('ST30'), DEEP),
                             self.deep(self._gb_inner())])]

    def _st_inner(self):
        return [self.at('ST31', DEEP), self.sided('abdomen_in'), STOMACH, HEART, self.sided('pharynx')]

    def bie_ST(self):
        main = self.finish([self.mer('ST', ['ST32', 'ST31'], DEEP),
                            self.deep(self._st_inner() + [self.sided('mouth'), self.sided('nose_root'), self.at('ST2', 8),
                                                          self.sided('eye_system'), self.at('ST1', 6)])])
        spleen = self.finish([self.deep([STOMACH, self.org('spleen')])])  # 散之脾
        return [main, spleen]

    def bie_SP(self):
        # sale alla coscia, si unisce al divergente dello Stomaco, si annoda alla faringe, attraversa la lingua
        return [self.finish([self.mer('SP', ['SP10', 'SP11'], DEEP), self.chord(self.at('SP11', DEEP), self.at('ST31', DEEP)),
                             self.deep(self._st_inner() + [self.sided('tongue_mid')])])]

    def bie_SI(self):
        # «punta verso terra»: dall'articolazione della spalla entra nell'ascella, va al cuore, scende all'intestino tenue
        return [self.finish([self.deep([self.at('SI10', DEEP), self.at('HT1', 20), self.sided('axilla_in'), HEART,
                                        self.sided('middle_jiao'), self.sided('small_intestine')])])]

    def bie_HT(self):
        return [self.finish([self.deep([self.at('HT1', 12), self.at('GB22', DEEP), HEART, self.sided('larynx'),
                                        self.at('ST3', 8), self.at('BL1', 6)])])]

    def bie_TE(self):
        # «punta verso il cielo»: si stacca al vertice, scende al cavo sopraclavicolare, poi giù per i tre livelli del tronco
        # dietro la testa e il collo, lontano dal padiglione dell'orecchio
        head = self.surf_path([self.x_at(10, 'GV20'), self.pos('GB19'), self.pos('GB20'), self.pos('TE16'), self.pos('ST12')], 8)
        main = self.finish([head, self.deep([self.at('ST12', 12), self.sided('upper_jiao'), self.sided('middle_jiao'),
                                             self.sided('lower_jiao')])])
        chest = [self.finish([self.deep([self.sided('upper_jiao'), self.sided(t)])]) for t in ('lung', 'chest_in')]
        return [main] + chest

    def bie_PC(self):
        main = self.finish([self.deep([self.at('PC1', 12), self.at('GB22', DEEP), self.sided('chest_in'), self.sided('larynx'),
                                       self.sided('beside_cervical'), self.at('TE17', 10), self.at('TE16', 8)])])
        jiao = self.finish([self.deep([self.sided('chest_in'), self.sided('upper_jiao'), self.sided('middle_jiao'),
                                       self.sided('lower_jiao')])])
        return [main, jiao]

    def bie_LI(self):
        main = self.finish([self.mer('LI', ['LI4', 'LI15'], 12),
                            self.deep([self.at('LI15', DEEP), self.sided('cervical'), self.sided('lung'),
                                       self.sided('large_intestine')])])
        breast = self.finish([self.surf_path([self.pos('LI15'), self.pos('ST15'), self.pos('ST17')], 12)])  # 循膺乳
        throat = self.finish([self.deep([self.sided('lung'), self.sided('trachea'), self.at('ST12', 22), self.at('LI18', 12)])])
        return [main, breast, throat]

    def bie_LU(self):
        main = self.finish([self.deep([self.at('LU1', 12), self.at('GB22', DEEP), self.sided('lung'), self.at('ST12', 22),
                                       self.sided('larynx'), self.at('LI18', 12)])])
        colon = self.finish([self.deep([self.sided('lung'), self.sided('large_intestine')])])  # 散之大腸 (testo: 太陽)
        return [main, colon]

    # ---------------------------------------------------------------------
    # Jīng jīn (tendino-muscolari): fasce sulla pelle con i nodi (結).
    # Un percorso è una lista di elementi: codice di un punto, ('mer', canale, [codici]) lungo la linea
    # del canale, ('x', mm, codice) accanto alla linea mediana, ('xo', codice) il punto dell'altro lato,
    # ('mid', a, b, t) un punto tra due punti. Ogni funzione restituisce ([(percorso, larghezza)], [nodi]).
    # ---------------------------------------------------------------------
    def item_pos(self, it):
        if isinstance(it, str):
            return self.pos(it)
        if it[0] == 'x':
            return self.x_at(it[1], it[2])
        if it[0] == 'xo':
            return self.P[f"{it[1]}_{'R' if self.side == 'L' else 'L'}"]
        if it[0] == 'mid':
            return lerp(self.pos(it[1]), self.pos(it[2]), it[3])
        raise ValueError(it)

    def band_center(self, items):
        out, prev = [], None
        for it in items:
            if isinstance(it, tuple) and it[0] == 'mer':
                codes = it[2]
                if prev is not None:
                    out += self.surf(prev, self.pos(codes[0]), -JIN_LIFT)[1:]
                out += self.mer(it[1], codes, -JIN_LIFT - LIFT)[1 if out else 0:]
                prev = self.pos(codes[-1])
            else:
                p = self.item_pos(it)
                out += self.surf(prev, p, -JIN_LIFT)[1:] if prev is not None else [self.skin.under(p, -JIN_LIFT)]
                prev = p
        return out

    def band(self, items, width):
        """Fascia: per ogni campione, bordo sinistro, centro e bordo destro sulla pelle (9 numeri, mm)."""
        P, N = [], []
        for p, n in self.band_center(items):
            if P and dist(P[-1], p) < 0.5:
                continue
            P.append(p)
            N.append(n)
        for _ in range(4):
            P = [P[0]] + [lerp(P[i], lerp(P[i - 1], P[i + 1], 0.5), 0.5) for i in range(1, len(P) - 1)] + [P[-1]]
        # ricampionamento, con la normale del campione originale più vicino
        R, RN, acc = [P[0]], [N[0]], 0.0
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            d = dist(a, b)
            while acc + d >= JIN_STEP:
                a = lerp(a, b, (JIN_STEP - acc) / d)
                R.append(a)
                RN.append(N[i])
                d = dist(a, b)
                acc = 0.0
            acc += d
        if dist(R[-1], P[-1]) > 2:
            R.append(P[-1])
            RN.append(N[-1])
        C = [self.skin.under(add(p, mul(n, 15)), -JIN_LIFT, ndir=n) for p, n in zip(R, RN)]
        total = sum(dist(C[i][0], C[i + 1][0]) for i in range(len(C) - 1)) or 1.0
        out, run = [], 0.0
        for i, (c, n) in enumerate(C):
            if i:
                run += dist(C[i - 1][0], c)
            t = unit(sub(C[min(i + 1, len(C) - 1)][0], C[max(i - 1, 0)][0]))
            side = unit(cross(t, n))
            taper = 0.4 + 0.6 * min(1.0, run / (1.5 * width), (total - run) / (1.5 * width))
            hw = width / 2 * taper
            edges = [self.skin.under(add(add(c, mul(side, k * hw)), mul(n, 15)), -JIN_LIFT, ndir=n)[0] for k in (-1, 1)]
            out.append([round(v) for v in (*edges[0], *c, *edges[1])])
        return out

    def knot(self, it):
        return [round(v, 1) for v in self.skin.under(self.item_pos(it), -JIN_LIFT - 0.5)[0]]

    def jin_BL(self):
        return ([([('mer', 'BL', ['BL67', 'BL60', 'BL40'])], 20),                       # piede, malleolo, cavo popliteo
                 ([('mer', 'BL', ['BL40', 'BL36']), 'BL54', ('mer', 'BL', ['BL30', 'BL10'])], 26),  # natica, ai lati della colonna, nuca
                 ([('mer', 'BL', ['BL10', 'BL1'])], 14),                                 # occipite, sopra la testa, fronte, naso
                 (['BL2', 'TE23', 'SI18'], 10),                                          # rete sopra l'occhio, zigomo (頄)
                 (['BL41', 'SI9', 'LI15'], 18),                                          # dietro l'ascella, spalla (肩髃)
                 (['HT1', 'ST12', 'GB12'], 16),                                          # ascella, cavo sopraclavicolare, mastoide (完骨)
                 (['ST12', 'ST6', 'SI18'], 12)],                                         # dal cavo sopraclavicolare allo zigomo
                ['BL60', 'BL39', 'BL61', 'BL40', 'BL58', 'BL54', 'BL9', 'BL1', 'SI18', 'LI15', 'GB12'])

    def jin_GB(self):
        return ([([('mer', 'GB', ['GB44', 'GB40', 'GB34'])], 20),
                 ([('mer', 'GB', ['GB34', 'GB31']), 'ST31'], 20),                        # davanti: sopra 伏兔
                 (['GB31', 'GB30', 'BL32'], 20),                                         # dietro: sacro (尻)
                 ([('mer', 'GB', ['GB30', 'GB22']), 'ST17', 'ST12'], 24),               # fianco, ascella, petto, 缺盆
                 (['ST12', 'GB12', 'GB8', 'ST8', ('x', -8, 'GV20')], 14),                # dietro l'orecchio, angolo della fronte, vertice
                 (['ST8', 'ST7', 'ST6', 'SI18'], 12),                                    # giù alla mandibola, su allo zigomo
                 (['SI18', 'GB1'], 10)],                                                 # angolo esterno dell'occhio
                ['GB40', 'GB34', 'ST31', 'BL32', 'ST12', 'SI18', 'GB1'])

    def jin_ST(self):
        return ([([('mer', 'ST', ['ST45', 'ST42', 'ST36', 'ST35'])], 20),                # dita, dorso del piede, tibia, ginocchio
                 (['ST42', 'GB39', 'GB34', 'GB31', 'GB30', 'GB25', 'BL21'], 18),         # perone, anca (髀樞), fianco, colonna
                 ([('mer', 'ST', ['ST35', 'ST31'])], 22),                                # 伏兔, coscia
                 (['ST31', 'CV2'], 16),                                                  # genitali (陰器)
                 (['CV2', ('mer', 'ST', ['ST30', 'ST12'])], 34),                         # si allarga sull'addome fino a 缺盆
                 ([('mer', 'ST', ['ST12', 'ST9', 'ST5']), 'ST4', 'ST3', 'LI20', 'ST1', 'BL1'], 14),  # collo, bocca, naso, rete sotto l'occhio
                 (['ST3', 'ST7'], 12)],                                                  # davanti all'orecchio
                ['ST42', 'GB34', 'GB30', 'ST35', 'ST31', 'CV2', 'ST12', 'LI20', 'ST7'])

    def jin_SP(self):
        return ([([('mer', 'SP', ['SP1', 'SP5', 'SP9', 'SP12'])], 20),
                 (['SP12', 'CV2', ('x', 14, 'CV5'), 'CV8'], 22),                         # genitali, addome, ombelico
                 (['CV8', 'LR14', 'CV17'], 26)],                                         # costole, petto
                ['SP5', 'SP9', 'SP12', 'CV2', 'CV8', 'LR14'])

    def jin_KI(self):
        spine = ['GV1'] + [('x', 12, f'GV{i}') for i in (2, 4, 6, 9, 12, 14, 16)] + ['BL9']
        return ([([('mer', 'KI', ['KI1', 'KI6', 'KI10'])], 18),                          # pianta, sotto il malleolo, tallone, ginocchio
                 ([('mer', 'KI', ['KI10', 'KI11']), 'CV2'], 18),                         # coscia interna, genitali
                 (spine, 16)],                                                           # dentro la colonna (disegnato sopra), occipite
                ['KI5', 'KI10', 'CV2', 'BL9'])

    def jin_LR(self):
        return ([([('mer', 'LR', ['LR1', 'LR4', 'LR12']), 'CV2'], 18)],
                ['LR4', 'LR7', 'CV2'])

    def jin_SI(self):
        return ([([('mer', 'SI', ['SI1', 'SI5', 'SI8']), 'HT1'], 16),                    # polso, gomito, ascella
                 ([('mer', 'SI', ['SI9', 'SI15']), 'SI16', 'GB12'], 18),                 # attorno alla scapola, collo, mastoide
                 (['GB12', 'TE20', 'ST7', 'ST6', 'SI18', 'GB1'], 12)],                   # sopra l'orecchio, mandibola, occhio
                ['SI5', 'SI8', 'HT1', 'GB12', 'ST6'])

    def jin_TE(self):
        return ([([('mer', 'TE', ['TE1', 'TE4', 'TE10', 'TE14']), ('mer', 'TE', ['TE14', 'TE16'])], 16),
                 (['TE16', 'ST6', 'TE21', 'GB1', 'ST8'], 12)],                           # mandibola, davanti all'orecchio, occhio, angolo della fronte
                ['TE4', 'TE10', 'ST8'])

    def jin_LI(self):
        return ([([('mer', 'LI', ['LI1', 'LI5', 'LI11', 'LI15'])], 16),
                 (['LI15', 'SI12', 'SI14', ('x', 14, 'GV12')], 18),                      # attorno alla scapola, ai lati della colonna
                 ([('mer', 'LI', ['LI15', 'LI18'])], 14),                                # collo
                 (['LI18', 'ST6', 'SI18'], 12),                                          # guancia, zigomo
                 (['LI18', 'ST7', 'ST8', ('x', 0, 'GV21'), ('xo', 'ST8'), ('xo', 'ST7'), ('xo', 'ST6')], 12)],  # angolo, testa, mandibola opposta
                ['LI5', 'LI11', 'LI15', 'SI18'])

    def jin_LU(self):
        return ([([('mer', 'LU', ['LU11', 'LU10', 'LU9', 'LU5', 'LU3'])], 16),
                 (['LU3', 'HT1', 'ST12'], 16),                                           # ascella, cavo sopraclavicolare
                 (['ST12', ('mid', 'LI15', 'LU2', 0.5)], 14),                            # davanti alla spalla
                 (['ST12', 'LU1', 'ST19', 'LR13'], 22)],                                 # petto, diaframma, coste fluttuanti
                ['LU10', 'LU5', 'ST12', ('mid', 'LI15', 'LU2', 0.5), 'LU1'])

    def jin_PC(self):
        return ([([('mer', 'PC', ['PC9', 'PC3', 'PC2']), 'HT1'], 16),
                 (['HT1', 'GB22', 'LR14'], 22),                                          # davanti lungo il fianco
                 (['GB22', 'GB25'], 22),                                                 # dietro lungo il fianco
                 (['PC1', 'CV17', 'CV15'], 20)],                                         # nel petto, al diaframma (臂 = 賁)
                ['PC3', 'HT1', 'CV15'])

    def jin_HT(self):
        return ([([('mer', 'HT', ['HT9', 'HT7', 'HT3', 'HT1'])], 16),
                 (['HT1', ('mid', 'ST17', 'KI23', 0.5), 'CV17'], 20),                    # accanto al seno, centro del petto
                 (['CV17', ('x', 14, 'CV14'), 'CV8'], 18)],                              # lungo il diaframma (臂 = 賁), ombelico
                ['HT7', 'HT3', 'CV17'])



def build():
    b = Builder()
    out = {
        'dataset': 'Canali collaterali (luò, jīng bié, jīng jīn) per l\'atlante 3D — derivato da Acu361 1.0.1',
        'license': 'CC-BY-SA-4.0',
        'description': 'Percorsi dei canali collaterali secondo il Língshū (cap. 10 luò, cap. 11 jīng bié, cap. 13 jīng jīn). '
                       'Interpretazione geometrica: luò e jīng bié corrono sotto la pelle o fino agli organi nominati dal testo, '
                       'i jīng jīn sono fasce sulla pelle. Luò trasversale: dal punto luò al punto yuán del canale accoppiato.',
        'source': SOURCE,
        'source_jing_jin': SOURCE_JIN,
        'source_suwen': SOURCE_SUWEN,
        'frame': 'come data/points.json (mm, +x sinistra del corpo, +y in alto, +z davanti)',
        'fields': {
            'luo_long': 'luò longitudinale: from = punti di partenza, text_zh = testo del percorso, lines = polilinee per lato (L, R; M per le linee mediane); '
                        'extra = altri passi (label e cite sono chiavi dei file di lingua): il grande luò dello Stomaco (虛里, Sùwèn cap. 18), solo a sinistra',
            'luo_trans': 'luò trasversale: from = punto luò, to = punto yuán del canale accoppiato',
            'contacts': 'punti di altri canali toccati dal percorso',
            'jing_bie': 'divergente (Língshū cap. 11): from = dove si stacca, to = dove si unisce al canale yang della coppia',
            'jing_jin': 'tendino-muscolare (Língshū cap. 13): bands = fasce per lato, ogni campione [sx x,y,z, centro x,y,z, dx x,y,z] in mm; knots = nodi (結)',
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
            if m == 'ST':  # 虛里: da un altro testo, con il suo titolo
                entry['luo_long']['extra'] = [{'label': 'great_luo_ST', 'cite': 'suwen_18', 'text_zh': TEXT_XULI}]
        if yuan:
            lines = {}
            for side in ('L', 'R'):
                b.side = side
                fn = getattr(b, f'trans_{m}', None)
                lines[side] = fn() if fn else b.trans(luo, yuan)
            entry['luo_trans'] = {'from': luo, 'to': yuan, 'contacts': CONTACTS_TRANS.get(m, []) + [yuan],
                                  'text_zh': TEXT[m], 'lines': lines}
        if m in BIE:
            frm, to, contacts = BIE[m]
            lines = {}
            for side in ('L', 'R'):
                b.side = side
                lines[side] = getattr(b, f'bie_{m}')()
            entry['jing_bie'] = {'from': frm, **({'to': to} if to else {}), 'contacts': contacts,
                                 'text_zh': TEXT_BIE[m], 'lines': lines}
        if m in JIN_FROM:
            bands, knots, contacts = {}, {}, []
            for side in ('L', 'R'):
                b.side = side
                spec, kn = getattr(b, f'jin_{m}')()
                bands[side] = [b.band(items, w) for items, w in spec]
                knots[side] = [b.knot(k) for k in kn]
                if side == 'L':  # punti di altri canali dove la fascia si annoda o che il testo nomina
                    contacts = [k for k in kn if isinstance(k, str) and not k.startswith(m)]
            entry['jing_jin'] = {'from': JIN_FROM[m], 'contacts': contacts, 'text_zh': TEXT_JIN[m],
                                 'bands': bands, 'knots': knots}
        out['meridians'][m] = entry
        n = sum(len(pl) for e in entry.values() for side in e.get('lines', e.get('bands', {})).values() for pl in side)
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
