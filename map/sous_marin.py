# ----------------------------------------------------------------------------
# Niveaux de Novus Orbis + palette Art déco + géométrie / vision / pathfinding
# Base de la pile d'imports : ne dépend d'AUCUN autre module du projet.
# Rien n'est créé à l'import : Marin.load(i) construit un niveau (après Ursina()).
#
# LÉGENDE DES CARTES
#   #  mur          .  sol          S  départ      m  souvenir     X  sortie
#   1..5  sol surélevé (0.8 m par cran : marches, gradins, balcons)
#   C  caisse (1.1 m)   H  pile de caisses (2.2 m)   Y  étagère haute (3.0 m)
#      -> tous GRIMPABLES (ESPACE devant le rebord, portée 2.3 m)
#   L  casier  /  A  alcôve à rideau   -> CACHETTES (touche F)
#   P  pilier   W  baie vitrée   D  porte du Baron   B  le Baron
# ----------------------------------------------------------------------------
from ursina import *
import math, random
from collections import deque
try:
    from panda3d.core import (TransparencyAttrib, PTA_LVecBase4f, LVecBase4f, LVecBase3f,
                              ColorBlendAttrib, OmniBoundingVolume)
except Exception:
    TransparencyAttrib = PTA_LVecBase4f = LVecBase4f = LVecBase3f = None
    ColorBlendAttrib = OmniBoundingVolume = None

try:
    from ursina.color import Color
except Exception:
    Color = Vec4


def C(r, g, b, a=255):
    return Color(r / 255, g / 255, b / 255, a / 255)


TEAL_D = C(8, 24, 28)
GOLD   = C(205, 165, 78)
GOLD_D = C(118, 90, 42)
AMBER  = C(255, 200, 110)
CREAM  = C(222, 208, 176)
BLOOD  = C(125, 12, 16)
INK    = C(10, 12, 14)

rnd = random.Random(7)

CS = 2.0            # taille d'une cellule (m)
STEP = 0.85         # hauteur franchissable à pied (marche)
EYE = 1.7
BIG = 999.0
FLOORH = {'1': 0.8, '2': 1.6, '3': 2.4, '4': 3.2, '5': 4.0}
OBJH = {'C': 1.1, 'H': 2.2, 'Y': 3.0, 'L': 2.0, 'A': 2.2, 'B': 1.0}
CLIMB = set('12345CHY')   # surfaces sur lesquelles on peut se hisser
REACH = 2.3               # hauteur de saisie au-dessus de ses pieds
HIDECH = 'LA'
LAMP_SCALE = 1.6    # les rayons des niveaux sont multipliés par ce facteur (~1/3 du sol reste noir)
SEE_R = 16.0        # portée de vision max d'un garde (lumière 1.0, debout)


# ----------------------------------------------------------------------------
# Outils de construction de cartes
# ----------------------------------------------------------------------------
def _grid(w, h):
    return [['#'] * w for _ in range(h)]


def _fill(g, c0, r0, c1, r1, ch='.'):
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            g[r][c] = ch


def _set(g, ch, *cells):
    for (c, r) in cells:
        g[r][c] = ch


def _rows(g):
    return [''.join(r) for r in g]


def _corr(g, pts, ch='.'):
    """Couloirs de 2 cases de large reliant des points (segments horizontaux/verticaux)."""
    for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
        if r0 == r1:
            _fill(g, min(c0, c1), r0, max(c0, c1) + 1, r0 + 1, ch)
        else:
            _fill(g, c0, min(r0, r1), c0 + 1, max(r0, r1) + 1, ch)


# ----------------------------------------------------------------------------
# NIVEAU 1 : LES ÉCOUTILLES  (docks : cales, pyramide de grues, gantries)
# ----------------------------------------------------------------------------
def _level1():
    g = _grid(48, 42)
    _fill(g, 1, 26, 7, 32)                                       # vestibule (départ)
    _corr(g, [(4, 18), (4, 25)])                                 # couloir vestibule -> cale A
    _fill(g, 1, 6, 14, 17)                                       # cale A
    for r in range(7, 17):                                       # gantry ouest : 3 marches
        _set(g, '3', (1, r)); _set(g, '2', (2, r)); _set(g, '1', (3, r))
    _corr(g, [(6, 22), (10, 22), (10, 28)])                      # branche vers l'entrepôt D
    _fill(g, 12, 27, 19, 32)                                     # entrepôt D
    _corr(g, [(15, 12), (19, 12), (19, 6), (22, 6)])             # couloir A -> B (coudé)
    _fill(g, 23, 2, 37, 13)                                      # cale B
    _fill(g, 27, 5, 33, 11, '1'); _fill(g, 28, 6, 32, 10, '2')   # pyramide des grues
    _fill(g, 29, 7, 31, 9, '3'); _set(g, '4', (30, 8))
    _corr(g, [(38, 11), (42, 11), (42, 20)])                     # couloir B -> C (coudé)
    _fill(g, 37, 21, 46, 32)                                     # cale C
    for r in range(23, 31):                                      # gantry est de C
        _set(g, '1', (44, r)); _set(g, '2', (45, r)); _set(g, '3', (46, r))
    _corr(g, [(41, 33), (41, 35)])                               # couloir C -> sortie
    _fill(g, 28, 36, 46, 40)                                     # salle de l'écoutille
    _set(g, 'S', (2, 31)); _set(g, 'X', (45, 39))
    _set(g, 'C', (6, 9), (7, 9), (8, 14), (12, 10), (5, 29), (6, 29), (15, 29), (16, 29),
         (25, 4), (26, 4), (35, 12), (38, 26), (41, 26), (40, 27), (34, 38), (40, 37))
    _set(g, 'H', (6, 12), (7, 12), (24, 3), (25, 3), (36, 3), (36, 4), (39, 22))
    _set(g, 'Y', (13, 7), (13, 16), (24, 10), (35, 5))
    _set(g, 'L', (14, 9), (1, 17), (14, 15), (1, 32), (19, 28), (37, 6), (24, 8), (37, 32), (46, 21), (46, 37))
    _set(g, 'A', (8, 6), (12, 32), (35, 3), (29, 40))
    return dict(
        mems=[(1, 10), (24, 12), (18, 29)],
        name="Niveau I : Les Écoutilles", wall_h=7.0, theme='docks', rows=_rows(g), yaw=0,
        intro=[("LES ÉCOUTILLES",
                "Novus Orbis. Un monde sans règle, sans justice,\n"
                "bâti sur l'océan de ceux qu'on a oubliés.\n\n"
                "Les docks : quatre cales, des gantries, une pyramide de grues.\n"
                "Trois souvenirs du dernier sage y dorment. Récupère-les,\n"
                "puis rejoins l'écoutille. Un garde par zone, jamais deux.",
                "[ESPACE] continuer")],
        mem_text=["Souvenir I : un phare, une enfant qui rit. Puis l'eau.",
                  "Souvenir II : le Baron promettait un monde sans dette.",
                  "Souvenir III : on a scellé les écoutilles de la Haute Cité."],
        lamps=[(4, 21, 5), (8, 11, 6), (12, 15, 5), (11, 29, 5), (16, 30, 5), (27, 4, 6), (34, 9, 6),
               (30, 12, 5), (41, 25, 6), (43, 30, 5), (38, 38, 6), (44, 39, 5)],
        guards=[dict(type='patrol', route=[(10, 9), (10, 15)]),
                dict(type='sentry', at=(18, 30), yaw=270, sweep=40),
                dict(type='sentry', at=(30, 8), yaw=90, sweep=80),
                dict(type='patrol', route=[(39, 24), (43, 24), (43, 30), (39, 30)]),
                dict(type='sentry', at=(30, 38), yaw=90, sweep=35)])


# ----------------------------------------------------------------------------
# NIVEAU 2 : L'OPÉRA DES SIRÈNES  (gradins, scène, passerelle à 3,2 m, loges)
# ----------------------------------------------------------------------------
def _level2():
    g = _grid(58, 46)
    _fill(g, 1, 36, 10, 44)                                      # foyer (départ)
    _corr(g, [(11, 40), (15, 40), (15, 33)])                     # foyer -> salle (coudé)
    _fill(g, 17, 12, 41, 34)                                     # grande salle
    _fill(g, 17, 11, 41, 11, '4')                                # passerelle au-dessus de la scène
    for r in range(12, 30):                                      # balcon ouest : 4 marches
        _set(g, '4', (17, r)); _set(g, '3', (18, r)); _set(g, '2', (19, r)); _set(g, '1', (20, r))
    for r in range(12, 32):                                      # balcon est
        _set(g, '4', (41, r)); _set(g, '3', (40, r)); _set(g, '2', (39, r)); _set(g, '1', (38, r))
    for c in range(22, 37):                                      # scène à 3 niveaux
        _set(g, '1', (c, 14)); _set(g, '2', (c, 13)); _set(g, '3', (c, 12))
    _fill(g, 18, 31, 19, 32, '3')                                # loge suspendue (escalade seule)
    _fill(g, 17, 2, 41, 8)                                       # coulisses
    _corr(g, [(42, 32), (46, 32), (46, 6), (42, 6)])             # long couloir est
    _corr(g, [(16, 4), (12, 4), (12, 10)])                       # couloir vers la sortie
    _fill(g, 2, 12, 13, 21)                                      # salle de l'écoutille
    _set(g, 'S', (2, 43)); _set(g, 'X', (3, 13))
    for r in (18, 26):
        for c in range(24, 36):
            if (c + r) % 3:
                _set(g, 'C', (c, r))
    _set(g, 'C', (20, 31), (20, 32), (4, 39), (5, 39), (5, 18), (6, 18), (30, 7), (31, 7))
    _set(g, 'P', (23, 17), (35, 17), (23, 29), (35, 29))
    _set(g, 'H', (24, 31), (25, 31), (33, 31), (22, 21), (37, 21), (26, 3), (27, 3))
    _set(g, 'Y', (31, 33), (21, 33), (40, 3), (6, 19))
    _set(g, 'L', (21, 32), (37, 32), (45, 18), (45, 24), (19, 8), (39, 8), (1, 36), (10, 44), (2, 21), (13, 13))
    _set(g, 'A', (20, 2), (24, 2), (28, 2), (32, 2), (36, 2), (5, 36), (21, 14), (37, 14))
    return dict(
        mems=[(17, 20), (39, 3), (18, 31)],
        name="Niveau II : L'Opéra des Sirènes", wall_h=9.0, theme='opera', rows=_rows(g), yaw=0,
        intro=[("L'OPÉRA DES SIRÈNES",
                "Ici, le Baron achetait les applaudissements.\n"
                "Gradins, scène, passerelle à 3 mètres : le bâtiment se joue en hauteur.\n\n"
                "Les rebords se grimpent (ESPACE devant un obstacle).\n"
                "Une loge suspendue cache un souvenir : il faut grimper pour l'atteindre.\n"
                "Dans l'ombre noire, tu n'existes plus pour les gardes.",
                "[ESPACE] continuer")],
        mem_text=["Souvenir I : la première représentation. Le public riait.",
                  "Souvenir II : les Sages, enchaînés dans la fosse d'orchestre.",
                  "Souvenir III : un rideau se ferme. Plus personne n'applaudit."],
        lamps=[(5, 40, 6), (13, 40, 4), (24, 22, 7, 2.8), (34, 22, 7, 2.8), (24, 16, 5, 3.4),
               (34, 16, 5, 3.4), (29, 6, 7), (20, 5, 5), (38, 5, 5), (46, 20, 5), (46, 10, 4), (8, 16, 6),
               (30, 31, 6)],
        guards=[dict(type='patrol', route=[(8, 38), (8, 43)]),
                dict(type='patrol', route=[(24, 22), (34, 22)]),
                dict(type='patrol', route=[(46, 14), (46, 26)]),
                dict(type='patrol', route=[(21, 5), (37, 5)]),
                dict(type='sentry', at=(3, 20), yaw=45, sweep=45)])


# ----------------------------------------------------------------------------
# NIVEAU 3 : LE PALAIS DU BARON  (bibliothèque, bal à galerie, serre, trône)
# ----------------------------------------------------------------------------
def _level3():
    g = _grid(62, 48)
    _fill(g, 1, 38, 10, 46)                                      # cour (départ)
    _corr(g, [(5, 29), (5, 37)])                                 # cour -> bibliothèque
    _fill(g, 1, 12, 16, 28)                                      # bibliothèque
    for c in range(2, 16):                                       # mezzanine nord
        _set(g, '1', (c, 15)); _set(g, '2', (c, 14)); _set(g, '3', (c, 13))
    _corr(g, [(17, 16), (22, 16), (22, 8), (25, 8)])             # bibliothèque -> bal (coudé)
    _fill(g, 26, 4, 46, 26)                                      # salle de bal
    for c in range(26, 47):                                      # galerie haute au nord
        _set(g, '1', (c, 7)); _set(g, '2', (c, 6)); _set(g, '3', (c, 5)); _set(g, '4', (c, 4))
    _corr(g, [(47, 14), (51, 14), (51, 19)])                     # bal -> couloir du trône
    for r in range(16, 21):
        _set(g, '#', (52, r))
    _fill(g, 48, 21, 60, 40)                                     # salle du trône
    for r in range(24, 39):
        _set(g, 'W', (61, r))
    for c in range(50, 59):                                      # galerie sud du trône
        _set(g, '1', (c, 38)); _set(g, '2', (c, 39)); _set(g, '3', (c, 40))
    _corr(g, [(45, 27), (45, 31), (41, 31), (41, 33)])           # bal -> serre (coudé)
    _fill(g, 28, 35, 42, 45)                                     # serre
    _set(g, 'S', (2, 45)); _set(g, 'D', (51, 18)); _set(g, 'B', (58, 31))
    _set(g, 'C', (33, 15), (34, 15), (38, 15), (39, 15), (30, 23), (31, 23), (40, 23), (41, 23),
         (32, 40), (33, 40), (38, 42), (5, 42), (6, 42), (9, 20), (53, 28), (53, 29), (56, 24))
    _set(g, 'P', (31, 12), (41, 12), (31, 18), (41, 18), (51, 26), (51, 34), (56, 34), (56, 26))
    _set(g, 'H', (27, 12), (27, 13), (45, 12), (30, 36), (30, 37), (40, 44), (49, 22))
    _set(g, 'Y', (27, 24), (45, 24), (7, 19), (7, 20), (7, 21), (11, 19), (11, 20), (11, 21), (29, 44), (49, 39))
    _set(g, 'L', (26, 15), (46, 15), (26, 25), (46, 25), (1, 28), (16, 20), (1, 46), (10, 38), (60, 22), (60, 36))
    _set(g, 'A', (46, 9), (26, 20), (16, 13), (3, 41), (42, 40), (36, 36), (49, 33))
    return dict(
        mems=[(2, 13), (44, 4), (29, 45)],
        name="Niveau III : Le Palais du Baron", wall_h=9.0, theme='palais', rows=_rows(g), yaw=0, final=True,
        intro=[("LE PALAIS DU BARON",
                "Destituer et oublier, faire vengeance ou revanche,\n"
                "dans un monde sans règle et sans justice.\n\n"
                "Bibliothèque, salle de bal à galerie, serre : trois souvenirs\n"
                "ouvrent la porte du trône. Face à l'océan, le Baron attend.\n"
                "Quelle fin choisir ?",
                "[ESPACE] continuer")],
        mem_text=["Souvenir I : un phare, une enfant qui rit. Puis l'eau.",
                  "Souvenir II : les Sages juraient de ne jamais oublier.\nLe Baron a bu leur mémoire.",
                  "Souvenir III : tu es le dernier. Ces souvenirs pèsent plus\nque la ville entière. La porte s'ouvre."],
        lamps=[(4, 41, 5), (6, 33, 4), (8, 17, 6), (4, 21, 5), (12, 24, 5), (30, 14, 7), (42, 14, 7),
               (36, 23, 7), (36, 8, 6, 4.4), (55, 28, 7), (50, 36, 5), (54, 24, 5), (35, 41, 7), (31, 38, 5)],
        guards=[dict(type='patrol', route=[(8, 40), (8, 45)]),
                dict(type='sentry', at=(13, 24), yaw=225, sweep=45),
                dict(type='patrol', route=[(29, 23), (43, 23)]),
                dict(type='sentry', at=(36, 4), yaw=0, sweep=45),
                dict(type='sentry', at=(50, 24), yaw=90, sweep=55),
                dict(type='patrol', route=[(31, 38), (40, 38), (40, 43), (31, 43)])])


LEVELS = [_level1(), _level2(), _level3()]
THEMES = {
    'docks':  dict(wall=(36, 92, 108), tier=(48, 84, 96), floor=((14, 26, 30), (120, 126, 112)),
                   fog=(7, 30, 38), density=0.026, amb=(92, 138, 152), caust=1.0, lamp=(1.0, 0.78, 0.50)),
    'opera':  dict(wall=(118, 42, 58), tier=(104, 54, 60), floor=((24, 16, 18), (160, 130, 96)),
                   fog=(34, 12, 20), density=0.024, amb=(130, 84, 92), caust=0.45, lamp=(1.0, 0.62, 0.38)),
    'palais': dict(wall=(34, 96, 100), tier=(44, 88, 94), floor=((14, 26, 28), (150, 138, 112)),
                   fog=(6, 32, 40), density=0.024, amb=(90, 140, 154), caust=0.9, lamp=(1.0, 0.76, 0.46)),
}

# ----------------------------------------------------------------------------
# État du niveau chargé (lu par les fonctions ci-dessous : variables de module)
# ----------------------------------------------------------------------------
GRID, HT, FH, PASS = [], [], [], []
MW = MH = 0
WALL_H = 4.2
_ROOT = None


def parse(level, open_door=False):
    """Analyse une carte : hauteurs, cellules praticables, points d'intérêt."""
    global GRID, HT, FH, PASS, MW, MH, WALL_H
    rows = level['rows']
    MH = len(rows)
    MW = max(len(r) for r in rows)
    WALL_H = level['wall_h']
    GRID = [list(r.ljust(MW, '#')) for r in rows]
    info = dict(start=(1, 1), mems=list(level.get('mems', [])), baron=None, door=None, exit=None, hides=[])
    for r in range(MH):
        for c in range(MW):
            ch = GRID[r][c]
            if ch == 'S':
                info['start'] = (c, r); GRID[r][c] = '.'
            elif ch == 'm':
                info['mems'].append((c, r)); GRID[r][c] = '.'
            elif ch == 'X':
                info['exit'] = (c, r)
            elif ch == 'B':
                info['baron'] = (c, r)
            elif ch == 'D':
                info['door'] = (c, r)
                if open_door:
                    GRID[r][c] = '.'
            elif ch in HIDECH:
                info['hides'].append((c, r))
    HT = [[0.0] * MW for _ in range(MH)]
    FH = [[0.0] * MW for _ in range(MH)]
    PASS = [[False] * MW for _ in range(MH)]
    for r in range(MH):
        for c in range(MW):
            ch = GRID[r][c]
            if ch in FLOORH:
                HT[r][c] = FH[r][c] = FLOORH[ch]; PASS[r][c] = True
            elif ch in '.X':
                PASS[r][c] = True
            elif ch in OBJH:
                HT[r][c] = OBJH[ch]
            else:
                HT[r][c] = BIG                      # # P W D
    return info


# ----------------------------------------------------------------------------
# Géométrie / collisions / vision / pathfinding (sur grille)
# ----------------------------------------------------------------------------
def cell_of(x, z):
    return int(math.floor(x / CS + 0.5)), int(math.floor(z / CS + 0.5))


def ht_at(x, z):
    c, r = cell_of(x, z)
    if 0 <= c < MW and 0 <= r < MH:
        return HT[r][c]
    return BIG


def floor_h(x, z):
    c, r = cell_of(x, z)
    if 0 <= c < MW and 0 <= r < MH:
        return FH[r][c]
    return 0.0


def blocked(x, z, y, rad=0.3, step=STEP):
    for dx in (-rad, rad):
        for dz in (-rad, rad):
            if ht_at(x + dx, z + dz) > y + step:
                return True
    return False


def ground_at(x, z, y, rad=0.3, step=STEP):
    g = 0.0
    for dx in (-rad, rad):
        for dz in (-rad, rad):
            h = ht_at(x + dx, z + dz)
            if h <= y + step and h > g:
                g = h
    return g


def los(ax, ay, az, bx, by, bz):
    """Ligne de vue sur grille : murs, gradins, caisses et cachettes bloquent selon la hauteur."""
    dx, dz = bx - ax, bz - az
    n = max(1, int(math.hypot(dx, dz) / 0.6))
    for i in range(1, n):
        t = i / n
        if ht_at(ax + dx * t, az + dz * t) > ay + (by - ay) * t:
            return False
    return True


NB = ((1, 0), (-1, 0), (0, 1), (0, -1))


def passable(c, r):
    return 0 <= c < MW and 0 <= r < MH and PASS[r][c]


def _edge_ok(a, n):
    return passable(*n) and abs(FH[n[1]][n[0]] - FH[a[1]][a[0]]) <= STEP


def bfs_path(a, b):
    if a == b:
        return [a]
    prev = {a: None}
    dq = deque([a])
    while dq:
        cur = dq.popleft()
        if cur == b:
            break
        for dc, dr in NB:
            n = (cur[0] + dc, cur[1] + dr)
            if n not in prev and _edge_ok(cur, n):
                prev[n] = cur
                dq.append(n)
    if b not in prev:
        return []
    path = [b]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    return path[::-1]


def bfs_next(a, b):
    p = bfs_path(a, b)
    return p[1] if len(p) > 1 else None


def bfs_cells(a, maxd):
    dist = {a: 0}
    dq = deque([a])
    while dq:
        cur = dq.popleft()
        if dist[cur] >= maxd:
            continue
        for dc, dr in NB:
            n = (cur[0] + dc, cur[1] + dr)
            if n not in dist and _edge_ok(cur, n):
                dist[n] = dist[cur] + 1
                dq.append(n)
    return dist


def turn(cur, target, step):
    d = (target - cur + 180) % 360 - 180
    return cur + max(-step, min(step, d))


def open_door_cell(info_door):
    c, r = info_door
    GRID[r][c] = '.'
    HT[r][c] = 0.0
    FH[r][c] = 0.0
    PASS[r][c] = True


# ----------------------------------------------------------------------------
# Lumières (furtivité)
# ----------------------------------------------------------------------------
LAMPS = []      # lampes fixes (x, z, rayon)
DYN = []        # lumières mobiles [x, z, rayon] : lanternes des gardes
flick = []


def static_light(x, z):
    l = 0.0
    for (lx, lz, rad) in LAMPS:
        d = math.hypot(x - lx, z - lz)
        if d < rad:
            l += (1 - d / rad)
    return l


def light_at(x, z):
    """Lumière en un point : 0 = ombre noire (invisible à plus de ~1,6 m)."""
    l = static_light(x, z)
    for (lx, lz, rad) in DYN:
        if rad > 0:
            d = math.hypot(x - lx, z - lz)
            if d < rad:
                l += (1 - d / rad)
    return min(1.0, l)


def ledge_ahead(x, z, y, fx, fz):
    """Rebord grimpable devant le joueur : (cx, cz, hauteur du dessus) ou None."""
    for dist in (0.7, 1.1):
        c, r = cell_of(x + fx * dist, z + fz * dist)
        if not (0 <= c < MW and 0 <= r < MH) or GRID[r][c] not in CLIMB:
            continue
        h = HT[r][c]
        if y + STEP < h <= y + REACH:
            return (c * CS, r * CS, h)
    return None



# ----------------------------------------------------------------------------
# RENDU : éclairage par lampes (les MÊMES rayons que la furtivité), brouillard sous-marin,
# matériaux procéduraux Art déco, caustiques, particules, post-traitement.
# Tout est calculé par shaders : aucune texture externe, très peu d'entités.
# NB : Ursina utilise un repère Y vertical (y-up) : dans les shaders, y = HAUTEUR, x/z = plan du sol.
# ----------------------------------------------------------------------------
MAT = dict(wall=0, gold=1, wood=2, marble=3, velvet=4, steel=5, cloth=6, brass=8, column=9,
           floor=10, ceil=11, stone=12, books=14)
N_LAMP = 48          # 0..35 fixes | 36..41 souvenirs/sortie | 42..47 lanternes des gardes
SLOT_VIS, SLOT_GUARD = 36, 42

WORLD_VERT = """#version 130
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec4 p3d_Color;
out vec3 wpos;
out vec4 vcol;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    wpos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    vcol = p3d_Color;
}
"""

WORLD_FRAG = """#version 130
uniform mat4 p3d_ViewMatrixInverse;
uniform vec4 p3d_ColorScale;
uniform vec4 lamp_pos[48];
uniform vec4 lamp_col[48];
uniform float time;
uniform vec4 amb_col;
uniform vec4 fog_col;
uniform float caust_amt;
uniform float wall_h;
uniform float matid;
uniform vec3 floor_a;
uniform vec3 floor_b;
in vec3 wpos;
in vec4 vcol;
out vec4 fragColor;

float hash21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
               mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 4; i++) { v += a * vnoise(p); p = p * 2.03 + vec2(17.1, 9.7); a *= 0.5; }
    return v;
}
float caustic(vec2 p, float t) {
    vec2 q = p;
    float c = 0.0;
    for (int i = 0; i < 3; i++) {
        q += vec2(sin(q.y * 1.3 + t * 0.7 + float(i)), cos(q.x * 1.1 - t * 0.55 + float(i) * 1.7)) * 0.65;
        c += abs(sin(q.x * 2.7) + sin(q.y * 3.1));
    }
    return pow(clamp(1.0 - c / 4.2, 0.0, 1.0), 2.5);
}

void main() {
    vec3 cam = p3d_ViewMatrixInverse[3].xyz;
    vec3 N = normalize(cross(dFdx(wpos), dFdy(wpos)));
    vec3 V = cam - wpos;
    float dist = length(V);
    V /= max(dist, 1e-4);
    if (dot(N, V) < 0.0) N = -N;

    ivec3 c8 = ivec3(floor(vcol.rgb * 255.0 + 0.5));
    int mat = (matid >= 0.0) ? int(matid + 0.5) : ((c8.g & 3) | ((c8.b & 3) << 2));
    vec3 albedo = vcol.rgb * p3d_ColorScale.rgb;

    bool vert = abs(N.y) < 0.5;
    float u = (abs(N.x) > abs(N.z)) ? wpos.z : wpos.x;     // coordonnée le long d'un mur
    float h = wpos.y;
    float spec = 0.12, shin = 14.0, ao = 1.0, sheen = 0.0, rimk = 0.0;
    vec3 emis = vec3(0.0);

    if (mat == 0) {                                         // MUR : panneaux, cannelures, salpêtre
        if (vert) {
            float flute = 0.93 + 0.07 * sin(u * 15.0);
            float pu = fract(u * 0.5);
            float pan = smoothstep(0.05, 0.09, pu) * (1.0 - smoothstep(0.91, 0.95, pu));
            pan *= smoothstep(1.75, 1.85, h) * (1.0 - smoothstep(wall_h - 1.15, wall_h - 1.05, h));
            albedo *= mix(0.78, 1.04, pan) * flute;
            float dado = 1.0 - smoothstep(1.2, 1.3, h);
            albedo = mix(albedo, albedo * vec3(0.55, 0.62, 0.62), dado);
            float damp = (1.0 - smoothstep(0.0, 2.4, h)) * fbm(vec2(u * 1.3, h * 0.9));
            albedo = mix(albedo, albedo * vec3(0.45, 0.72, 0.6), damp * 0.9);
            ao = mix(0.5, 1.0, smoothstep(0.0, 1.5, h)) * mix(0.6, 1.0, 1.0 - smoothstep(wall_h - 1.3, wall_h, h));
        } else {
            albedo *= 0.82 + 0.25 * fbm(wpos.xz * 1.7);
        }
        spec = 0.10; shin = 10.0;
    } else if (mat == 1) {                                  // OR : métal brillant
        albedo *= 0.95 + 0.18 * vnoise(wpos.xz * 9.0 + wpos.yy * 6.0);
        spec = 0.8; shin = 42.0; rimk = 0.18;
    } else if (mat == 2) {                                  // BOIS (caisses)
        float board = fract(h * 2.6);
        float grain = vnoise(vec2(u * 3.0 + floor(h * 2.6) * 7.3, h * 26.0));
        albedo *= 0.78 + 0.32 * grain;
        albedo *= mix(0.55, 1.0, smoothstep(0.0, 0.07, board) * (1.0 - smoothstep(0.93, 1.0, board)));
        if (!vert) albedo *= 0.8 + 0.3 * vnoise(wpos.xz * 14.0);
        spec = 0.12; shin = 12.0;
    } else if (mat == 3) {                                  // MARBRE (gradins)
        float vein = abs(sin((wpos.x * 0.9 + wpos.z * 0.5 + fbm(wpos.xz * 0.9) * 5.0) * 2.4));
        albedo *= 0.8 + 0.3 * fbm(wpos.xz * 1.4);
        albedo = mix(albedo, albedo * 1.5 + 0.06, (1.0 - smoothstep(0.0, 0.12, vein)) * 0.6);
        spec = 0.9; shin = 55.0;
    } else if (mat == 4) {                                  // VELOURS (rideaux)
        float fold = 0.78 + 0.22 * sin(u * 22.0 + sin(h * 3.0) * 0.6);
        albedo *= fold;
        sheen = 0.9; spec = 0.05; shin = 6.0;
    } else if (mat == 5) {                                  // ACIER brossé (casiers)
        float brush = vnoise(vec2(u * 60.0, h * 2.5));
        albedo *= 0.8 + 0.3 * brush;
        float vents = step(0.5, fract(h * 9.0)) * step(1.25, h) * step(h, 1.8) * float(vert);
        albedo *= 1.0 - vents * 0.5;
        spec = 1.0; shin = 30.0; rimk = 0.15;
    } else if (mat == 6) {                                  // TISSU (manteaux)
        albedo *= 0.85 + 0.3 * vnoise(wpos.xz * 30.0 + wpos.yy * 20.0);
        spec = 0.08; shin = 8.0; sheen = 0.25;
    } else if (mat == 8) {                                  // LAITON poli (casques)
        albedo *= 1.0;
        spec = 0.9; shin = 60.0; rimk = 0.25;
    } else if (mat == 9) {                                  // COLONNE cannelée
        float fl = 0.78 + 0.22 * sin((wpos.x + wpos.z) * 17.0 + wpos.x * 3.0);
        albedo *= fl * (0.9 + 0.15 * fbm(wpos.xz * 2.0 + h * 0.5));
        spec = 0.7; shin = 40.0;
    } else if (mat == 10) {                                 // SOL : marbre damier + filets d'or
        vec2 p = wpos.xz;
        vec2 q = floor(p + 1.0);
        float chk = mod(q.x + q.y, 2.0);
        vec2 tl = fract((p + 1.0) * 0.5);
        float edge = min(min(tl.x, 1.0 - tl.x), min(tl.y, 1.0 - tl.y));
        float line = 1.0 - smoothstep(0.0, 0.03, edge);
        float vein = abs(sin((p.x * 0.8 + p.y * 0.45 + fbm(p * 0.8) * 5.0) * 2.2));
        vec3 base = mix(floor_a, floor_b, chk);
        base *= 0.8 + 0.4 * fbm(p * 1.1);
        base = mix(base, base * 1.45 + 0.05, (1.0 - smoothstep(0.0, 0.1, vein)) * 0.5);
        albedo = mix(base, vec3(0.8, 0.62, 0.28), line);
        spec = mix(0.5, 1.2, line); shin = 64.0;
    } else if (mat == 11) {                                 // PLAFOND à caissons
        vec2 c = fract(wpos.xz * 0.25);
        float coffer = smoothstep(0.08, 0.14, c.x) * (1.0 - smoothstep(0.86, 0.92, c.x)) *
                       smoothstep(0.08, 0.14, c.y) * (1.0 - smoothstep(0.86, 0.92, c.y));
        albedo *= mix(0.55, 1.0, coffer);
        spec = 0.05; shin = 8.0;
    } else if (mat == 12) {                                 // PIERRE sombre (plinthes)
        albedo *= 0.8 + 0.4 * fbm(wpos.xz * 3.0 + h);
        spec = 0.3; shin = 20.0;
    } else if (mat == 14) {                                 // BIBLIOTHÈQUE : rayonnages et reliures
        if (vert) {
            float row = floor(h * 3.2);
            float uo = u * 7.0 + hash21(vec2(row, 3.7)) * 9.0;
            float col_id = floor(uo);
            float ink = hash21(vec2(col_id, row));
            vec3 book = vec3(0.30) + 0.5 * vec3(hash21(vec2(ink, row)), hash21(vec2(row, ink * 3.1)), hash21(vec2(ink * 5.3, 1.7)));
            book = mix(book, vec3(0.5, 0.18, 0.14), step(0.82, ink)) * vec3(1.0, 0.82, 0.66);
            float top = fract(h * 3.2);
            float bh = 0.78 + 0.2 * hash21(vec2(col_id, row + 9.0));
            float shelf = step(top, bh) * smoothstep(0.0, 0.07, top);
            float spine = smoothstep(0.0, 0.10, fract(uo)) * (1.0 - smoothstep(0.90, 1.0, fract(uo)));
            float gilt = step(0.46, top) * step(top, 0.52) * step(0.5, hash21(vec2(col_id, row)));
            albedo = mix(albedo * 0.55, book, shelf * spine);
            albedo = mix(albedo, vec3(0.9, 0.7, 0.3), gilt * shelf * spine * 0.8);
            ao = mix(0.5, 1.0, shelf * spine);
        }
        spec = 0.12; shin = 10.0;
    }

    // ---------------------------------------------------------------- éclairage
    vec3 lit = amb_col.rgb * (0.60 + 0.40 * N.y) * amb_col.a;
    vec3 specc = vec3(0.0);
    float lumsum = 0.0;
    for (int i = 0; i < 48; i++) {
        vec4 lp = lamp_pos[i];
        if (lp.w <= 0.0) continue;
        vec3 L = lp.xyz - wpos;
        float dh = length(L.xz);
        if (dh >= lp.w) continue;
        float att = pow(1.0 - dh / lp.w, 1.4);
        vec3 Ln = normalize(L);
        float ndl = max(dot(N, Ln), 0.0);
        float wrap = 0.30 + 0.70 * ndl;
        vec3 lc = lamp_col[i].rgb * lamp_col[i].a;
        lit += lc * att * wrap;
        lumsum += att * lamp_col[i].a;
        vec3 H = normalize(Ln + V);
        specc += lc * pow(max(dot(N, H), 0.0), shin) * att * spec;
    }
    float fres = pow(1.0 - max(dot(N, V), 0.0), 3.0);
    lit = 2.0 * (1.0 - exp(-lit * 0.7));                      // plafonne les zones sur-éclairées
    vec3 col = albedo * ao * lit + specc * 0.8;
    col += vec3(0.30, 0.42, 0.40) * fres * (spec * 0.35 + rimk) * (0.25 + min(lumsum, 1.2) * 0.6);   // reflet d'ambiance
    col += sheen * fres * vec3(0.9, 0.35, 0.45) * (0.2 + min(lumsum, 1.0));                          // éclat velours

    // caustiques : lumière ondulante de l'eau, surtout là où il y a de la lumière
    float cm = smoothstep(0.1, 0.9, N.y) * 0.8 + (vert ? 0.25 : 0.0);
    vec2 cp = vert ? vec2(u, h) * 0.6 : wpos.xz * 0.5;
    col += vec3(0.20, 0.55, 0.62) * caustic(cp, time) * cm * caust_amt * (0.12 + min(lumsum, 1.0) * 0.9);

    col += emis;
    // brouillard sous-marin (exponentiel au carré)
    float f = 1.0 - exp(-pow(dist * fog_col.a, 2.0));
    col = mix(col, fog_col.rgb, clamp(f, 0.0, 1.0));
    // courbe filmique
    col = 1.0 - exp(-col * 1.35);
    fragColor = vec4(col, 1.0);
}
"""

ARM_FRAG = """#version 130
uniform vec4 p3d_ColorScale;
uniform float vm_light;
uniform float vm_glow;
uniform vec3 vm_tint;
in vec3 wpos;
in vec4 vcol;
out vec4 fragColor;
void main() {
    vec3 N = normalize(cross(dFdx(wpos), dFdy(wpos)));
    vec3 V = normalize(vec3(0.0) - wpos);
    if (dot(N, V) < 0.0) N = -N;
    vec3 base = vcol.rgb * p3d_ColorScale.rgb;
    vec3 Ld = normalize(vec3(-0.45, 0.8, -0.45));
    float d = max(dot(N, Ld), 0.0);
    float rim = pow(1.0 - max(dot(N, V), 0.0), 2.5);
    vec3 col = base * (0.55 + 0.95 * d) * (0.55 + vm_light * 0.75) + vm_tint * rim * 0.45 * (0.4 + vm_light);
    col += base * vm_glow;
    fragColor = vec4(1.0 - exp(-col * 1.05), 1.0);
}
"""

ARM_VERT = """#version 130
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
in vec4 p3d_Vertex;
in vec4 p3d_Color;
out vec3 wpos;
out vec4 vcol;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    wpos = (p3d_ModelViewMatrix * p3d_Vertex).xyz;     // espace caméra
    vcol = p3d_Color;
}
"""

PART_VERT = """#version 130
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ViewMatrixInverse;
uniform float time;
uniform vec4 lamp_pos[48];
uniform vec4 lamp_col[48];
in vec4 p3d_Vertex;
in vec4 p3d_Color;
in vec2 p3d_MultiTexCoord0;
out vec2 corner;
out float vis;
out float kind;
void main() {
    vec3 cam = p3d_ViewMatrixInverse[3].xyz;
    vec3 right = p3d_ViewMatrixInverse[0].xyz;
    vec3 up = p3d_ViewMatrixInverse[1].xyz;
    float B = 26.0;
    vec3 seed = p3d_Vertex.xyz;
    float spd = 0.10 + 0.35 * p3d_Color.r;
    kind = p3d_Color.b;
    vec3 drift = vec3(sin(time * 0.21 + seed.x * 3.1) * 0.5, spd * time * (kind > 0.5 ? 2.2 : 1.0), cos(time * 0.17 + seed.z * 2.3) * 0.5);
    vec3 p = seed + drift;
    vec3 rel = mod(p - cam + B * 0.5, B) - B * 0.5;
    vec3 center = cam + rel;
    float size = (kind > 0.5 ? 0.05 : 0.028) + 0.05 * p3d_Color.g * (kind > 0.5 ? 1.0 : 0.6);
    corner = p3d_MultiTexCoord0 * 2.0 - 1.0;
    vec3 pos = center + (right * corner.x + up * corner.y) * size;
    gl_Position = p3d_ModelViewProjectionMatrix * vec4(pos, 1.0);
    float l = 0.0;
    for (int i = 0; i < 48; i++) {
        vec4 lp = lamp_pos[i];
        if (lp.w <= 0.0) continue;
        float dh = length(lp.xz - center.xz);
        if (dh < lp.w) l += pow(1.0 - dh / lp.w, 1.4) * lamp_col[i].a;
    }
    float edge = 1.0 - smoothstep(B * 0.28, B * 0.5, length(rel));
    float tw = 0.65 + 0.35 * sin(time * 1.7 + seed.x * 11.0 + seed.z * 7.0);
    vis = edge * tw * (0.06 + min(l, 1.3));
}
"""

PART_FRAG = """#version 130
in vec2 corner;
in float vis;
in float kind;
out vec4 fragColor;
void main() {
    float d = length(corner);
    if (d > 1.0) discard;
    float a = (1.0 - d * d);
    a *= a;
    vec3 c = kind > 0.5 ? vec3(0.65, 0.9, 1.0) : vec3(0.75, 0.88, 0.8);
    float ring = kind > 0.5 ? (0.45 + 0.55 * smoothstep(0.55, 0.9, d)) : 1.0;     // bulles : bord brillant
    fragColor = vec4(c * a * ring * vis * 0.9, a * vis);
}
"""

POST_FRAG = """#version 140
uniform sampler2D tex;
uniform float time;
uniform float hurt;
uniform float calm;
in vec2 uv;
out vec4 out_color;

float hash(vec2 p) { p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }

vec3 fxaa(vec2 px) {
    vec3 rM = texture(tex, uv).rgb;
    vec3 rNW = texture(tex, uv + vec2(-1.0, -1.0) * px).rgb;
    vec3 rNE = texture(tex, uv + vec2(1.0, -1.0) * px).rgb;
    vec3 rSW = texture(tex, uv + vec2(-1.0, 1.0) * px).rgb;
    vec3 rSE = texture(tex, uv + vec2(1.0, 1.0) * px).rgb;
    vec3 lw = vec3(0.299, 0.587, 0.114);
    float lM = dot(rM, lw), lNW = dot(rNW, lw), lNE = dot(rNE, lw), lSW = dot(rSW, lw), lSE = dot(rSE, lw);
    float lMin = min(lM, min(min(lNW, lNE), min(lSW, lSE)));
    float lMax = max(lM, max(max(lNW, lNE), max(lSW, lSE)));
    vec2 dir = vec2(-((lNW + lNE) - (lSW + lSE)), (lNW + lSW) - (lNE + lSE));
    float red = max((lNW + lNE + lSW + lSE) * 0.03125, 0.0078125);
    float rcp = 1.0 / (min(abs(dir.x), abs(dir.y)) + red);
    dir = clamp(dir * rcp, vec2(-6.0), vec2(6.0)) * px;
    vec3 A = 0.5 * (texture(tex, uv + dir * (1.0 / 3.0 - 0.5)).rgb + texture(tex, uv + dir * (2.0 / 3.0 - 0.5)).rgb);
    vec3 Bc = A * 0.5 + 0.25 * (texture(tex, uv + dir * -0.5).rgb + texture(tex, uv + dir * 0.5).rgb);
    float lB = dot(Bc, lw);
    return (lB < lMin || lB > lMax) ? A : Bc;
}

void main() {
    vec2 px = 1.0 / vec2(textureSize(tex, 0));
    vec2 c = uv - 0.5;
    float r2 = dot(c, c);
    vec3 col = fxaa(px);
    // aberration chromatique légère sur les bords
    vec2 off = c * r2 * 0.010;
    col.r = mix(col.r, texture(tex, uv - off).r, 0.8);
    col.b = mix(col.b, texture(tex, uv + off).b, 0.8);
    // bloom : halo des zones lumineuses
    vec3 bl = vec3(0.0);
    for (int i = 0; i < 12; i++) {
        float a = float(i) * 0.5236;
        for (int k = 1; k <= 2; k++) {
            vec2 d = vec2(cos(a), sin(a)) * px * (6.0 * float(k));
            vec3 s = texture(tex, uv + d).rgb;
            bl += max(s - vec3(0.70), vec3(0.0)) * (k == 1 ? 1.0 : 0.7);
        }
    }
    col += bl / 24.0 * 1.4;
    col *= 1.12;
    // étalonnage : ombres sarcelle, hautes lumières ambrées, contraste doux
    float lum = dot(col, vec3(0.299, 0.587, 0.114));
    col = pow(max(col, vec3(0.0)), vec3(0.88));
    col = mix(col, col * vec3(0.86, 1.0, 1.08), 1.0 - smoothstep(0.0, 0.45, lum));
    col = mix(col, col * vec3(1.10, 1.0, 0.88), smoothstep(0.45, 1.0, lum));
    col = mix(vec3(dot(col, vec3(0.299, 0.587, 0.114))), col, 1.12 - hurt * 0.5);
    col = mix(vec3(0.5), col, 1.06);
    // vignette
    float vig = smoothstep(0.92, 0.22, length(c * vec2(1.0, 0.85)));
    col *= mix(0.45, 1.0, vig);
    col = mix(col, col * vec3(1.35, 0.55, 0.55), hurt * 0.6 * (1.0 - vig * 0.5));
    // grain de pellicule
    col += (hash(uv * vec2(1280.0, 720.0) + fract(time) * 91.0) - 0.5) * 0.028;
    out_color = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""


class Rendu:
    world = arm = part = post = None
    pos = col = None
    glow_tex = None
    ready = False

    @staticmethod
    def init():
        """À appeler une fois, juste après Ursina() et avant tout chargement de niveau."""
        if Rendu.ready:
            return
        Rendu.world = Shader(name='deco_world', language=Shader.GLSL, vertex=WORLD_VERT, fragment=WORLD_FRAG,
                             default_input={'matid': -1.0, 'floor_a': Vec3(0.1, 0.1, 0.1),
                                            'floor_b': Vec3(0.5, 0.5, 0.5)})
        Rendu.arm = Shader(name='deco_arm', language=Shader.GLSL, vertex=ARM_VERT, fragment=ARM_FRAG,
                           default_input={})
        Rendu.part = Shader(name='deco_particles', language=Shader.GLSL, vertex=PART_VERT, fragment=PART_FRAG)
        Rendu.post = Shader(name='deco_post', language=Shader.GLSL, fragment=POST_FRAG,
                            default_input={'time': 0.0, 'hurt': 0.0, 'calm': 0.0})
        Rendu.pos = PTA_LVecBase4f.empty_array(N_LAMP)
        Rendu.col = PTA_LVecBase4f.empty_array(N_LAMP)
        for i in range(N_LAMP):
            Rendu.pos.set_element(i, LVecBase4f(0, 0, 0, 0))
            Rendu.col.set_element(i, LVecBase4f(0, 0, 0, 0))
        scene.set_shader_input('lamp_pos', Rendu.pos)
        scene.set_shader_input('lamp_col', Rendu.col)
        scene.set_shader_input('time', 0.0)
        scene.set_shader_input('wall_h', 7.0)
        scene.set_shader_input('vm_light', 0.5)
        scene.set_shader_input('vm_glow', 0.0)
        scene.set_shader_input('vm_tint', LVecBase3f(0.4, 0.8, 0.9))
        scene.set_shader_input('caust_amt', 1.0)
        scene.set_shader_input('amb_col', LVecBase4f(0.07, 0.11, 0.13, 1.0))
        scene.set_shader_input('fog_col', LVecBase4f(0.02, 0.06, 0.08, 0.030))
        Rendu.glow_tex = Rendu._make_glow()
        Rendu._make_particles()
        camera.shader = Rendu.post
        Rendu.ready = True

    @staticmethod
    def theme(name):
        t = THEMES[name]
        r, g, b = t['fog']
        scene.set_shader_input('fog_col', LVecBase4f(r / 255, g / 255, b / 255, t['density']))
        r, g, b = t['amb']
        scene.set_shader_input('amb_col', LVecBase4f(r / 255, g / 255, b / 255, 1.0))
        scene.set_shader_input('caust_amt', t['caust'])
        scene.set_shader_input('wall_h', float(WALL_H))
        window.color = C(*t['fog'])

    @staticmethod
    def lit(e, mat=None, **inputs):
        """Applique le shader du monde (éclairé, brumeux, procédural) à une entité."""
        e.shader = Rendu.world
        if mat is not None:
            e.set_shader_input('matid', float(mat))
        for k, v in inputs.items():
            e.set_shader_input(k, v)

    @staticmethod
    def arm_lit(e):
        e.shader = Rendu.arm

    @staticmethod
    def upload_lights(static):
        """static : [(x, y_haut, z, rayon, (r, g, b), intensité)] -> tableau GPU (hors dynamiques)."""
        n = 0
        for (x, y, z, rad, rgb, k) in static[:SLOT_VIS]:
            Rendu.pos.set_element(n, LVecBase4f(x, y, z, rad))          # repère Ursina : y = hauteur
            Rendu.col.set_element(n, LVecBase4f(rgb[0], rgb[1], rgb[2], k))
            n += 1
        for i in range(n, SLOT_VIS):
            Rendu.pos.set_element(i, LVecBase4f(0, 0, 0, 0))
        for i in range(SLOT_VIS, N_LAMP):
            Rendu.pos.set_element(i, LVecBase4f(0, 0, 0, 0))

    @staticmethod
    def update(t, vm_light=0.5, hurt=0.0, vis_lights=(), guard_lights=()):
        scene.set_shader_input('time', float(t))
        scene.set_shader_input('vm_light', float(vm_light))
        camera.set_shader_input('time', float(t))
        camera.set_shader_input('hurt', float(hurt))
        for i in range(6):
            if i < len(vis_lights):
                x, y, z, rad, rgb, k = vis_lights[i]
                Rendu.pos.set_element(SLOT_VIS + i, LVecBase4f(x, y, z, rad))
                Rendu.col.set_element(SLOT_VIS + i, LVecBase4f(rgb[0], rgb[1], rgb[2], k))
            else:
                Rendu.pos.set_element(SLOT_VIS + i, LVecBase4f(0, 0, 0, 0))
            if i < len(guard_lights) and guard_lights[i][3] > 0:
                x, y, z, rad, rgb, k = guard_lights[i]
                Rendu.pos.set_element(SLOT_GUARD + i, LVecBase4f(x, y, z, rad))
                Rendu.col.set_element(SLOT_GUARD + i, LVecBase4f(rgb[0], rgb[1], rgb[2], k))
            else:
                Rendu.pos.set_element(SLOT_GUARD + i, LVecBase4f(0, 0, 0, 0))

    @staticmethod
    def _make_glow():
        try:
            from PIL import Image
            n = 64
            img = Image.new('RGBA', (n, n))
            px = img.load()
            for j in range(n):
                for i in range(n):
                    d = math.hypot((i - n / 2 + 0.5) / (n / 2), (j - n / 2 + 0.5) / (n / 2))
                    a = max(0.0, 1.0 - d)
                    a = a ** 2.4
                    px[i, j] = (255, 255, 255, int(255 * a))
            return Texture(img)
        except Exception:
            return None

    @staticmethod
    def additive(e):
        """Mélange additif (lueurs, faisceaux) : pas d'écriture de profondeur."""
        if ColorBlendAttrib is not None:
            e.setAttrib(ColorBlendAttrib.make(ColorBlendAttrib.M_add, ColorBlendAttrib.O_incoming_alpha,
                                              ColorBlendAttrib.O_one))
        e.setDepthWrite(False)
        e.setLightOff()

    @staticmethod
    def glow(parent, x, y, z, size, rgb, alpha=0.55):
        """Sprite de lueur (billboard additif)."""
        e = Entity(parent=parent, model='quad', texture=Rendu.glow_tex, position=(x, y, z), scale=size,
                   color=Color(rgb[0], rgb[1], rgb[2], alpha), billboard=True)
        e.shader = unlit_shader_fx()
        Rendu.additive(e)
        return e

    @staticmethod
    def _make_particles():
        """Neige marine + bulles : un seul mesh, animé et rebouclé autour de la caméra par le shader."""
        rr = random.Random(11)
        verts, tris, uvs, cols = [], [], [], []
        n = 360
        for i in range(n):
            sx, sy, sz = rr.uniform(0, 26), rr.uniform(0, 26), rr.uniform(0, 26)
            kind = 1.0 if i % 9 == 0 else 0.0
            c = (rr.random(), rr.random(), kind, 1.0)
            for (u, v) in ((0, 0), (1, 0), (1, 1), (0, 1)):
                verts.append(Vec3(sx, sy, sz))
                uvs.append(Vec2(u, v))
                cols.append(Color(*c))
            b = i * 4
            tris.append((b, b + 1, b + 2, b + 3))
        e = Entity(model=Mesh(vertices=verts, triangles=tris, uvs=uvs, colors=cols, mode='triangle', static=True))
        e.shader = Rendu.part
        e.double_sided = True
        Rendu.additive(e)
        e.node().set_bounds(OmniBoundingVolume())
        e.node().set_final(True)
        Rendu.particles = e


def unlit_shader_fx():
    from ursina.shaders import unlit_shader
    return unlit_shader


def MC(col, mid):
    """Encode l'identifiant de matériau dans les 2 bits de poids faible de V et B."""
    r, g, b = int(round(col[0] * 255)), int(round(col[1] * 255)), int(round(col[2] * 255))
    g = (g & ~3) | (mid & 3)
    b = (b & ~3) | ((mid >> 2) & 3)
    return Color(r / 255, g / 255, b / 255, 1)


LAMP_VIS = []        # lumières visuelles fixes : (x, y, z, rayon, rgb, intensité)
_FIX = None          # accessoires dorés des luminaires, fusionnés en un seul mesh
_lamp_rgb = (1.0, 0.78, 0.5)
glows = []


def make_lamp(x, z, rad, y=2.7, fy=0.0, k=2.0):
    """Lustre suspendu : ossature dorée fusionnée, verre incandescent, lueur additive.
    La zone éclairée (rad) est EXACTEMENT celle utilisée par la furtivité."""
    LAMPS.append((x, z, rad))
    LAMP_VIS.append((x, y, z, rad, _lamp_rgb, k))
    hang = max(0.0, WALL_H - y - 0.3)
    core = Entity(parent=_ROOT, model='sphere', position=(x, y, z), scale=0.28,
                  color=Color(1.0, 0.88, 0.58, 1))
    flick.append(core)
    for (dx, dy, dz, sx, sy, sz, c) in ((0, 0.20, 0, 0.30, 0.06, 0.30, GOLD), (0, -0.19, 0, 0.14, 0.12, 0.14, GOLD_D),
                                         (0, 0.30 + hang / 2, 0, 0.03, hang + 0.1, 0.03, GOLD_D),
                                         (0.16, 0, 0, 0.03, 0.34, 0.03, GOLD), (-0.16, 0, 0, 0.03, 0.34, 0.03, GOLD),
                                         (0, 0, 0.16, 0.03, 0.34, 0.03, GOLD), (0, 0, -0.16, 0.03, 0.34, 0.03, GOLD)):
        Entity(parent=_FIX, model='cube', position=(x + dx, y + dy, z + dz), scale=(sx, sy, sz), color=MC(c, 1))
    g = Rendu.glow(_ROOT, x, y, z, 1.2 + rad * 0.14, _lamp_rgb, 0.30)
    glows.append(g)


# ----------------------------------------------------------------------------
# VALIDATEUR DE PLACEMENT DES GARDES
#   Règle : le champ de vision d'un garde (cône 60 deg, 16 m, toutes ses positions et
#   balayages) ne doit recouper celui d'AUCUN autre garde. Ainsi, aucun garde ne
#   peut compenser l'angle mort d'un autre : chaque zone a un seul regard.
# ----------------------------------------------------------------------------
def _heading(c, r, c2, r2):
    return math.degrees(math.atan2(c2 - c, r2 - r))


def guard_samples(spec):
    out = []
    if spec['type'] == 'sentry':
        c, r = spec['at']
        sw = spec.get('sweep', 45)
        for k in (-1, 0, 1):
            out.append((c * CS, r * CS, FH[r][c], spec.get('yaw', 0) + k * sw))
        return out
    route = spec['route']
    for i in range(len(route)):
        path = bfs_path(route[i], route[(i + 1) % len(route)])
        hd = 0.0
        for j in range(len(path) - 1):
            (c, r), (c2, r2) = path[j], path[j + 1]
            hd = _heading(c, r, c2, r2)
            out.append((c * CS, r * CS, FH[r][c], hd))
        c, r = path[-1]
        for k in (-1, 1):
            out.append((c * CS, r * CS, FH[r][c], hd + k * 45))
    return out


def guard_coverage(spec, targets):
    seen = set()
    for (sx, sz, sy, yaw) in guard_samples(spec):
        fx, fz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        for (tc, tr) in targets:
            if (tc, tr) in seen:
                continue
            dx, dz = tc * CS - sx, tr * CS - sz
            d = math.hypot(dx, dz)
            if d > SEE_R:
                continue
            if d > 1.2 and (dx * fx + dz * fz) / d < 0.5:
                continue
            if los(sx, sy + EYE, sz, tc * CS, FH[tr][tc] + EYE, tr * CS):
                seen.add((tc, tr))
    return seen


def validate(index, show=True):
    """Retourne la liste des cellules vues par plus d'un garde (doit être vide)."""
    level = LEVELS[index]
    parse(level, open_door=True)
    targets = [(c, r) for r in range(MH) for c in range(MW) if PASS[r][c]]
    cov = [guard_coverage(sp, targets) for sp in level['guards']]
    bad = set()
    for i in range(len(cov)):
        for j in range(i + 1, len(cov)):
            bad |= (cov[i] & cov[j])
    if show:
        print(f"\n=== {level['name']}  ({len(cov)} gardes) ===")
        for r in range(MH):
            line = ''
            for c in range(MW):
                owners = [i for i in range(len(cov)) if (c, r) in cov[i]]
                ch = GRID[r][c]
                if len(owners) > 1:
                    line += '!'
                elif owners:
                    line += str(owners[0])
                else:
                    line += ch if ch != '.' else ' '
            print(line)
        print("Recouvrements :", len(bad), sorted(bad)[:12])
    return sorted(bad)


# ----------------------------------------------------------------------------
# Construction visuelle (matériaux encodés dans la couleur des sommets, voir MC / MAT)
# ----------------------------------------------------------------------------
def near_floor(c, r):
    for dc in (-1, 0, 1):
        for dr in (-1, 0, 1):
            cc, rr = c + dc, r + dr
            if 0 <= cc < MW and 0 <= rr < MH and GRID[rr][cc] not in '#W':
                return True
    return False


def build_world(theme):
    st = Entity(parent=_ROOT)
    wr, wg, wb = theme['wall']
    tr_, tg_, tb_ = theme['tier']
    M0, MG, MW_, MM, MV, MS, MCOL, MST, MB = (MAT['wall'], MAT['gold'], MAT['wood'], MAT['marble'],
                                              MAT['velvet'], MAT['steel'], MAT['column'],
                                              MAT['stone'], MAT['books'])

    def box(x, y, z, sx, sy, sz, col, mat=0):
        Entity(parent=st, model='cube', position=(x, y, z), scale=(sx, sy, sz), color=MC(col, mat))

    for r in range(MH):
        for c in range(MW):
            ch = GRID[r][c]
            x, z = c * CS, r * CS
            if ch == '#' and near_floor(c, r):
                t = rnd.uniform(-5, 5)
                box(x, WALL_H / 2, z, CS, WALL_H, CS, C(wr + t, wg + t, wb + t), M0)
                box(x, 0.18, z, CS + 0.14, 0.36, CS + 0.14, C(26, 30, 30), MST)          # plinthe
                box(x, 0.42, z, CS + 0.08, 0.06, CS + 0.08, GOLD, MG)
                box(x, 2.5, z, CS + 0.06, 0.12, CS + 0.06, GOLD, MG)
                if WALL_H > 5:
                    box(x, 5.4, z, CS + 0.06, 0.12, CS + 0.06, GOLD, MG)
                box(x, WALL_H - 0.18, z, CS + 0.16, 0.36, CS + 0.16, GOLD_D, MG)           # corniche
                box(x, WALL_H - 0.5, z, CS + 0.10, 0.16, CS + 0.10, C(30, 34, 34), MST)
            elif ch == 'P':                                                                # colonne Art déco
                box(x, 0.12, z, 1.9, 0.24, 1.9, C(30, 34, 34), MST)
                box(x, 0.40, z, 1.6, 0.32, 1.6, GOLD, MG)
                box(x, WALL_H / 2, z, 1.2, WALL_H, 1.2, C(wr + 14, wg + 18, wb + 18), MCOL)
                box(x, 2.2, z, 1.4, 0.10, 1.4, GOLD, MG)
                box(x, WALL_H - 0.9, z, 1.5, 0.14, 1.5, GOLD, MG)
                box(x, WALL_H - 0.55, z, 1.8, 0.45, 1.8, GOLD_D, MG)
                box(x, WALL_H - 0.2, z, 2.0, 0.30, 2.0, GOLD, MG)
                make_lamp(x + 0.9, z, 6.0, 2.8)
            elif ch in FLOORH:                                                             # marches / gradins
                h = FLOORH[ch]
                t = rnd.uniform(-4, 4)
                box(x, h / 2, z, CS, h, CS, C(tr_ + t, tg_ + t, tb_ + t), MM)
                box(x, h, z, CS + 0.04, 0.07, CS + 0.04, GOLD_D, MG)
            elif ch == 'C':                                                                # caisse
                box(x, 0.55, z, 1.7, 1.1, 1.7, C(84, 60, 40), MW_)
                for ox in (-0.8, 0.8):
                    for oz in (-0.8, 0.8):
                        box(x + ox, 0.55, z + oz, 0.1, 1.12, 0.1, C(90, 96, 100), MS)
                box(x, 1.1, z, 1.8, 0.07, 1.8, GOLD_D, MG)
            elif ch == 'H':                                                                # pile de caisses
                box(x, 0.55, z, 1.7, 1.1, 1.7, C(84, 60, 40), MW_)
                box(x + 0.05, 1.65, z - 0.05, 1.55, 1.1, 1.55, C(100, 72, 46), MW_)
                for oy in (0.55, 1.65):
                    for ox in (-0.78, 0.78):
                        for oz in (-0.78, 0.78):
                            box(x + ox, oy, z + oz, 0.1, 1.12, 0.1, C(90, 96, 100), MS)
                box(x, 1.1, z, 1.78, 0.07, 1.78, GOLD_D, MG)
                box(x, 2.2, z, 1.65, 0.07, 1.65, GOLD_D, MG)
            elif ch == 'Y':                                                                # bibliothèque haute
                box(x, 1.5, z, 1.7, 3.0, 1.7, C(70, 46, 32), MB)
                box(x, 3.0, z, 1.86, 0.12, 1.86, GOLD, MG)
                box(x, 0.08, z, 1.8, 0.16, 1.8, GOLD_D, MG)
            elif ch == 'L':                                                                # casier d'acier
                box(x, 1.0, z, 1.2, 2.0, 1.2, C(44, 74, 66), MS)
                box(x, 1.0, z, 1.26, 0.07, 1.26, GOLD, MG)
                box(x, 2.0, z, 1.3, 0.10, 1.3, GOLD_D, MG)
            elif ch == 'A':                                                                # alcôve à rideau
                box(x, 1.1, z, 1.7, 2.2, 1.7, C(118, 26, 56), MV)
                box(x, 2.2, z, 1.85, 0.14, 1.85, GOLD, MG)
                box(x, 0.06, z, 1.85, 0.12, 1.85, GOLD_D, MG)
    cx, cz = (MW - 1) * CS / 2, (MH - 1) * CS / 2
    for c in range(0, MW, 3):                                                              # poutres Art déco
        box(c * CS, WALL_H - 0.12, cz, 0.34, 0.24, MH * CS, GOLD_D, MG)
    for r in range(0, MH, 4):
        box(cx, WALL_H - 0.10, r * CS, MW * CS, 0.20, 0.30, GOLD_D, MG)
    st.combine()
    Rendu.lit(st)

    a, b = theme['floor']
    floor = Entity(parent=_ROOT, model='plane', position=(cx, 0, cz), scale=(MW * CS, 1, MH * CS), color=color.white)
    Rendu.lit(floor, MAT['floor'], floor_a=Vec3(a[0] / 255, a[1] / 255, a[2] / 255),
              floor_b=Vec3(b[0] / 255, b[1] / 255, b[2] / 255))
    ceil = Entity(parent=_ROOT, model='plane', position=(cx, WALL_H, cz), scale=(MW * CS, 1, MH * CS),
                  rotation_x=180, color=C(70, 110, 120), double_sided=True)
    Rendu.lit(ceil, MAT['ceil'])


def shadow_cell_count():
    n = 0
    for r in range(MH):
        for c in range(MW):
            if PASS[r][c] and static_light(c * CS, r * CS) <= 0.0:
                n += 1
    return n


class Marin:
    """Niveau courant : chargement, décor vivant, porte, sortie, Baron, souvenirs."""
    root = None
    level = None
    info = None
    start = (1, 1)
    baron_pos = None
    exit_pos = None
    exit_fx = None
    exit_parts = []
    exit_active = False
    door = None
    door_cell = None
    fish = []
    leviathan = None
    mems = []
    mem_total = 0
    hides = []          # centres monde (x, z)
    guard_specs = []
    shadow_cells = 0

    @staticmethod
    def load(index):
        global _ROOT, _FIX, _lamp_rgb
        if Marin.root is not None:
            destroy(Marin.root)
        LAMPS.clear()
        DYN.clear()
        LAMP_VIS.clear()
        flick.clear()
        glows.clear()
        lv = LEVELS[index]
        info = parse(lv)
        Marin.level, Marin.info = lv, info
        Marin.start = info['start']
        Marin.guard_specs = lv['guards']
        Marin.mem_total = len(info['mems'])
        theme = THEMES[lv['theme']]
        _lamp_rgb = theme['lamp']
        Marin.root = _ROOT = Entity()
        _FIX = Entity(parent=_ROOT)
        Rendu.theme(lv['theme'])
        build_world(theme)
        Marin.hides = [(c * CS, r * CS) for (c, r) in info['hides']]
        for lamp in lv['lamps']:
            c, r, rad = lamp[0], lamp[1], lamp[2]
            y = lamp[3] if len(lamp) > 3 else 2.4
            make_lamp(c * CS, r * CS, rad * LAMP_SCALE, y, fy=max(0.0, FH[r][c]))

        # baie vitrée sur l'océan (bord est) : verre, meneaux dorés, poissons, léviathan
        wrows = [r for r in range(MH) if GRID[r][MW - 1] == 'W']
        Marin.fish = []
        Marin.leviathan = None
        if wrows:
            wx = (MW - 1) * CS + 1.05
            zc = (wrows[0] + wrows[-1]) / 2 * CS
            ln = (wrows[-1] - wrows[0] + 1) * CS
            Entity(parent=_ROOT, model='quad', position=(wx + 14, 3, zc), rotation_y=90,
                   scale=(60, 30), color=C(3, 34, 48), double_sided=True)
            Entity(parent=_ROOT, model='quad', position=(wx, WALL_H / 2, zc), rotation_y=90,
                   scale=(ln, WALL_H), color=Color(0.15, 0.5, 0.62, 0.22), double_sided=True)
            for zz in range(int(wrows[0] * CS), int(wrows[-1] * CS) + 2, 4):
                m = Entity(parent=_ROOT, model='cube', position=(wx, WALL_H / 2, zz),
                           scale=(0.3, WALL_H, 0.34), color=MC(GOLD, 1))
                Rendu.lit(m)
            for yy in (0.4, WALL_H - 0.3):
                m = Entity(parent=_ROOT, model='cube', position=(wx, yy, zc), scale=(0.32, 0.36, ln),
                           color=MC(GOLD_D, 1))
                Rendu.lit(m)
            for i in range(14):
                f = Entity(parent=_ROOT, model='sphere', scale=(0.26, 0.30, 0.85),
                           position=(wx + rnd.uniform(1.5, 8), rnd.uniform(0.8, WALL_H - 1.0),
                                     zc + rnd.uniform(-ln / 2, ln / 2)),
                           color=Color(0.16, 0.34, 0.40, 1.0))
                f.spd = rnd.uniform(0.6, 1.8) * rnd.choice((-1, 1))
                f.zmin, f.zmax = zc - ln / 2, zc + ln / 2
                Marin.fish.append(f)
            Marin.leviathan = Entity(parent=_ROOT, model='sphere', position=(wx + 20, 3.4, 0),
                                     scale=(4, 2.2, 14), color=C(2, 14, 22))
            # lumière froide de l'océan
            LAMP_VIS.append((wx - 3.0, 3.4, zc, 16.0, (0.30, 0.62, 0.78), 1.3))

        # porte du Baron : bois sombre, cadre d'or, soleil Art déco
        Marin.door = None
        Marin.door_cell = info['door']
        if info['door']:
            dc, dr = info['door']
            d = Entity(parent=_ROOT, model='cube', position=(dc * CS, WALL_H / 2, dr * CS),
                       scale=(0.6, WALL_H, CS), color=C(54, 34, 28))
            Rendu.lit(d, MAT['wood'])
            Marin.door = d
            for (oy, sy) in ((0.3, 0.5), (WALL_H - 0.3, 0.5), (2.2, 0.14), (WALL_H - 1.6, 0.14)):
                e = Entity(parent=d, model='cube', y=(oy - WALL_H / 2) / WALL_H, scale=(1.12, sy / WALL_H, 1.04),
                           color=MC(GOLD, 1))
                Rendu.lit(e)
            for sx_ in (-0.48, 0.48):
                e = Entity(parent=d, model='cube', z=sx_, scale=(1.12, 1.0, 0.07), color=MC(GOLD, 1))
                Rendu.lit(e)
            sun = Entity(parent=d, model='sphere', y=0.12, scale=(1.4, 0.1, 0.34), color=MC(GOLD, 1))
            Rendu.lit(sun)
            for ang in range(-60, 61, 30):
                ray = Entity(parent=d, model='cube', y=0.12, rotation_x=ang, scale=(1.3, 0.28, 0.05), color=MC(GOLD, 1))
                Rendu.lit(ray)

        # le Baron et son trône
        Marin.baron_pos = None
        if info['baron']:
            bx, bz = info['baron'][0] * CS, info['baron'][1] * CS
            Marin.baron_pos = (bx, bz)
            b = Entity(parent=_ROOT, position=(bx, 0, bz), rotation_y=-90)

            def part(model, mat, col, **kw):
                e = Entity(parent=b, model=model, color=col, **kw)
                Rendu.lit(e, mat)
                return e
            part('cube', MAT['marble'], C(60, 66, 70), scale=(3.4, 0.3, 3.0), y=0.15)
            part('cube', MAT['marble'], C(70, 76, 80), scale=(2.6, 0.3, 2.3), y=0.45)
            part('cube', MAT['gold'], C(205, 165, 78), scale=(2.8, 0.06, 2.5), y=0.62)
            part('cube', MAT['velvet'], C(110, 22, 50), scale=(1.1, 0.5, 1.0), y=0.95)                 # assise
            part('cube', MAT['gold'], C(205, 165, 78), scale=(2.0, 3.6, 0.22), position=(0, 2.4, -1.05))  # dossier
            for k in range(-3, 4):
                part('cube', MAT['gold'], C(180, 140, 62), scale=(0.18, 1.4 + (3 - abs(k)) * 0.3, 0.14),
                     position=(k * 0.26, 4.0 + (3 - abs(k)) * 0.15, -0.98), rotation_z=k * -8)
            part('cube', MAT['cloth'], C(60, 20, 62), scale=(0.95, 1.5, 0.62), y=1.55)                 # robe
            part('cube', MAT['gold'], C(205, 165, 78), scale=(1.0, 0.10, 0.66), y=1.35)
            part('cube', MAT['velvet'], C(110, 22, 50), scale=(1.15, 0.5, 0.74), y=2.2)                # épaules
            part('sphere', MAT['cloth'], C(228, 196, 164), scale=0.46, y=2.7)
            part('cube', MAT['gold'], C(205, 165, 78), scale=(0.52, 0.10, 0.52), y=2.98)
            for kx in (-0.2, -0.1, 0.0, 0.1, 0.2):                                                     # couronne
                part('cube', MAT['gold'], C(220, 180, 90), scale=(0.07, 0.30 - abs(kx), 0.07), position=(kx, 3.15, 0))
            part('cube', MAT['gold'], C(205, 165, 78), scale=(0.07, 2.1, 0.07), position=(0.7, 1.1, 0.4))   # canne
            part('sphere', MAT['gold'], C(230, 190, 100), scale=0.18, position=(0.7, 2.2, 0.4))
            make_lamp(bx, bz, 7 * LAMP_SCALE / 1.6, 3.4, k=0.9)

        # sortie : écoutille avec anneau lumineux
        Marin.exit_pos = None
        Marin.exit_fx = None
        Marin.exit_parts = []
        Marin.exit_active = False
        if info['exit']:
            ec, er = info['exit']
            Marin.exit_pos = (ec * CS, er * CS)
            hatch = Entity(parent=_ROOT, model='circle', position=(ec * CS, 0.04, er * CS), rotation_x=90,
                           scale=2.7, color=C(40, 48, 54), double_sided=True)
            Rendu.lit(hatch, MAT['steel'])
            ring = Entity(parent=_ROOT, model='circle', position=(ec * CS, 0.06, er * CS), rotation_x=90,
                          scale=2.9, color=Color(0.6, 0.1, 0.1, 0.5), double_sided=True)
            Rendu.additive(ring)
            Marin.exit_fx = ring
            col_ = Entity(parent=_ROOT, model='cube', position=(ec * CS, 1.6, er * CS), scale=(1.1, 3.2, 1.1),
                          color=Color(0.2, 0.8, 0.8, 0.0), double_sided=True)
            Rendu.additive(col_)
            Marin.exit_parts = [col_]
            make_lamp(ec * CS, er * CS, 4 * LAMP_SCALE / 1.6, 2.6, k=1.3)

        # souvenirs : orbes lumineux
        Marin.mems = []
        for (c, r) in info['mems']:
            e = Entity(parent=_ROOT, model='sphere', position=(c * CS, FH[r][c] + 1.2, r * CS),
                       scale=0.34, color=Color(1.0, 0.9, 0.55, 1))
            Rendu.glow(e, 0, 0, 0, 5.0, (1.0, 0.78, 0.4), 0.6)
            e.base = FH[r][c]
            Marin.mems.append(e)

        _FIX.combine()
        Rendu.lit(_FIX)
        Marin.shadow_cells = shadow_cell_count()
        Rendu.upload_lights(LAMP_VIS)

    @staticmethod
    def vis_lights():
        """Lumières visuelles mobiles : souvenirs restants et sortie active."""
        out = []
        for e in Marin.mems:
            out.append((e.x, e.y, e.z, 5.0, (1.0, 0.78, 0.4), 1.1))
        if Marin.exit_active and Marin.exit_pos:
            out.append((Marin.exit_pos[0], 1.6, Marin.exit_pos[1], 6.0, (0.3, 0.9, 0.85), 1.4))
        return out[:6]

    @staticmethod
    def animate(dt, t):
        if Marin.root is None:
            return
        for f in Marin.fish:
            f.z += f.spd * dt
            if f.z > f.zmax:
                f.z = f.zmin
            elif f.z < f.zmin:
                f.z = f.zmax
            f.y += math.sin(t * 1.3 + f.x) * 0.004
        if Marin.leviathan is not None:
            Marin.leviathan.z = (t * 0.8) % 60 - 20
        for i, s in enumerate(flick):
            k = 0.28 * (1 + 0.07 * math.sin(t * 7 + i * 1.7) + 0.03 * math.sin(t * 17 + i))
            s.scale = (k, k, k)
        for i, g in enumerate(glows):
            a = 0.28 + 0.05 * math.sin(t * 6 + i * 1.7)
            g.color = Color(_lamp_rgb[0], _lamp_rgb[1], _lamp_rgb[2], a)
        if Marin.exit_fx is not None:
            if Marin.exit_active:
                a = 0.55 + 0.2 * math.sin(t * 4)
                Marin.exit_fx.color = Color(0.3, 0.95, 0.85, a)
                for p_ in Marin.exit_parts:
                    p_.color = Color(0.15, 0.7, 0.7, 0.16 + 0.05 * math.sin(t * 3))
            else:
                Marin.exit_fx.color = Color(0.5, 0.08, 0.08, 0.45)

    @staticmethod
    def update_memories(x, z, t, dt):
        """Anime les souvenirs ; retourne le nombre ramassé cette frame."""
        got = 0
        for e in Marin.mems[:]:
            e.y = e.base + 1.2 + 0.15 * math.sin(t * 2 + e.x)
            e.rotation_y += 80 * dt
            if math.hypot(e.x - x, e.z - z) < 1.4:
                Marin.mems.remove(e)
                destroy(e)
                got += 1
        return got

    @staticmethod
    def open_door():
        if Marin.door is not None:
            Marin.door.animate_y(WALL_H * 1.6, duration=1.5)
            cell = Marin.door_cell
            invoke(open_door_cell, cell, delay=1.2)

    @staticmethod
    def activate_exit():
        Marin.exit_active = True

    @staticmethod
    def nearest_hide(x, z, maxd=2.7):
        """Centre (x, z) de la cachette la plus proche à portée, sinon None."""
        best, bd = None, maxd
        for (hx, hz) in Marin.hides:
            d = math.hypot(hx - x, hz - z)
            if d < bd:
                best, bd = (hx, hz), d
        return best

    @staticmethod
    def validate_all():
        total = 0
        for i in range(len(LEVELS)):
            total += len(validate(i))
        print("\nTOTAL recouvrements :", total)
        return total
