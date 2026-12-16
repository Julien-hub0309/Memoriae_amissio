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
    from panda3d.core import TransparencyAttrib
except Exception:
    TransparencyAttrib = None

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
    'docks':  dict(wall=(22, 58, 72), tier=(30, 52, 60), floor=((14, 26, 30), (120, 126, 112))),
    'opera':  dict(wall=(84, 26, 40), tier=(70, 34, 40), floor=((24, 16, 18), (160, 130, 96))),
    'palais': dict(wall=(20, 62, 66), tier=(26, 56, 60), floor=((14, 26, 28), (150, 138, 112))),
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


def make_lamp(x, z, rad, y=2.7, fy=0.0):
    LAMPS.append((x, z, rad))
    s = Entity(parent=_ROOT, model='sphere', position=(x, y, z), scale=0.32, color=AMBER)
    Entity(parent=_ROOT, model='circle', position=(x, fy + 0.03, z), rotation_x=90, scale=rad * 1.6,
           color=Color(1, 0.78, 0.4, 0.10), double_sided=True)
    flick.append(s)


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
# Construction visuelle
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

    def box(x, y, z, sx, sy, sz, col):
        Entity(parent=st, model='cube', position=(x, y, z), scale=(sx, sy, sz), color=col)

    for r in range(MH):
        for c in range(MW):
            ch = GRID[r][c]
            x, z = c * CS, r * CS
            if ch == '#' and near_floor(c, r):
                t = rnd.uniform(-5, 5)
                box(x, WALL_H / 2, z, CS, WALL_H, CS, C(wr + t, wg + t, wb + t))
                box(x, 0.16, z, CS + 0.1, 0.32, CS + 0.1, GOLD_D)
                box(x, 2.5, z, CS + 0.06, 0.14, CS + 0.06, GOLD)
                if WALL_H > 5:
                    box(x, 5.4, z, CS + 0.06, 0.14, CS + 0.06, GOLD)
                box(x, WALL_H - 0.2, z, CS + 0.12, 0.4, CS + 0.12, GOLD_D)
            elif ch == 'P':
                box(x, WALL_H / 2, z, 1.3, WALL_H, 1.3, C(wr + 6, wg + 10, wb + 10))
                box(x, 0.25, z, 1.7, 0.5, 1.7, GOLD)
                box(x, 2.2, z, 1.45, 0.1, 1.45, GOLD)
                box(x, WALL_H - 0.3, z, 1.8, 0.6, 1.8, GOLD)
                make_lamp(x + 0.8, z, 6.0, 2.8)
            elif ch in FLOORH:
                h = FLOORH[ch]
                t = rnd.uniform(-4, 4)
                box(x, h / 2, z, CS, h, CS, C(tr_ + t, tg_ + t, tb_ + t))
                box(x, h, z, CS + 0.04, 0.07, CS + 0.04, GOLD_D)
            elif ch == 'C':
                box(x, 0.55, z, 1.7, 1.1, 1.7, C(78, 58, 40))
                box(x, 1.1, z, 1.8, 0.08, 1.8, GOLD_D)
            elif ch == 'H':
                box(x, 0.55, z, 1.7, 1.1, 1.7, C(78, 58, 40))
                box(x, 1.65, z, 1.55, 1.1, 1.55, C(96, 70, 46))
                box(x, 1.1, z, 1.78, 0.08, 1.78, GOLD_D)
                box(x, 2.2, z, 1.65, 0.08, 1.65, GOLD_D)
            elif ch == 'Y':
                box(x, 1.5, z, 1.7, 3.0, 1.7, C(64, 42, 30))
                for yy in (0.9, 1.9):
                    box(x, yy, z, 1.76, 0.07, 1.76, GOLD_D)
                box(x, 3.0, z, 1.85, 0.1, 1.85, GOLD)
            elif ch == 'L':
                box(x, 1.0, z, 1.2, 2.0, 1.2, C(42, 70, 62))
                box(x, 1.0, z, 1.26, 0.08, 1.26, GOLD)
                box(x, 2.0, z, 1.3, 0.1, 1.3, GOLD_D)
            elif ch == 'A':
                box(x, 1.1, z, 1.7, 2.2, 1.7, C(110, 24, 52))
                box(x, 2.2, z, 1.85, 0.14, 1.85, GOLD)
                box(x, 0.06, z, 1.85, 0.12, 1.85, GOLD_D)
    cx, cz = (MW - 1) * CS / 2, (MH - 1) * CS / 2
    for c in range(0, MW, 3):                       # poutres Art déco du plafond
        box(c * CS, WALL_H - 0.1, cz, 0.35, 0.2, MH * CS, GOLD_D)
    st.combine()

    tex = None                                      # sol damier + liserés dorés
    try:
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (32, 32))
        d = ImageDraw.Draw(img)
        a, b = theme['floor']
        for i in range(2):
            for j in range(2):
                d.rectangle([i * 16, j * 16, i * 16 + 15, j * 16 + 15], fill=a if (i + j) % 2 == 0 else b)
        d.rectangle([0, 0, 31, 31], outline=(190, 150, 70))
        tex = Texture(img)
        try:
            tex.filtering = None
        except Exception:
            pass
    except Exception:
        tex = None
    Entity(parent=_ROOT, model='plane', position=(cx, 0, cz), scale=(MW * CS, 1, MH * CS),
           texture=tex, texture_scale=(MW, MH), color=color.white if tex else C(40, 50, 50))
    Entity(parent=_ROOT, model='plane', position=(cx, WALL_H, cz), scale=(MW * CS, 1, MH * CS),
           rotation_x=180, color=TEAL_D, double_sided=True)


def build_shadows():
    """Les cases sans aucune lumière sont des OMBRES NOIRES : on les matérialise
    (sol sombre + volume translucide) et la visibilité du joueur y tombe à 0."""
    cells = set()
    for r in range(MH):
        for c in range(MW):
            if PASS[r][c] and static_light(c * CS, r * CS) <= 0.0:
                cells.add((c, r))
    used, rects = set(), []
    for r in range(MH):
        for c in range(MW):
            if (c, r) not in cells or (c, r) in used:
                continue
            h = FH[r][c]
            c1 = c
            while (c1 + 1, r) in cells and (c1 + 1, r) not in used and FH[r][c1 + 1] == h:
                c1 += 1
            r1, ok = r, True
            while ok:
                nr = r1 + 1
                for cc in range(c, c1 + 1):
                    if (cc, nr) not in cells or (cc, nr) in used or FH[nr][cc] != h:
                        ok = False
                        break
                if ok:
                    r1 = nr
            for rr in range(r, r1 + 1):
                for cc in range(c, c1 + 1):
                    used.add((cc, rr))
            rects.append((c, r, c1, r1, h))
    floor = Entity(parent=_ROOT)
    vol = Entity(parent=_ROOT)
    for (c0, r0, c1, r1, h) in rects:
        w, d = (c1 - c0 + 1) * CS, (r1 - r0 + 1) * CS
        cx, cz = (c0 + c1) / 2 * CS, (r0 + r1) / 2 * CS
        Entity(parent=floor, model='cube', position=(cx, h + 0.04, cz), scale=(w, 0.02, d),
               color=Color(0, 0, 0, 0.55))
        Entity(parent=vol, model='cube', position=(cx, h + 1.5, cz), scale=(w, 3.0, d),
               color=Color(0.0, 0.01, 0.03, 0.22))
    for e in (floor, vol):
        e.combine()
        e.double_sided = True
        if TransparencyAttrib is not None:
            e.setTransparency(TransparencyAttrib.M_alpha)
        e.setDepthWrite(False)
    return len(cells)


class Marin:
    """Niveau courant : chargement, décor vivant, porte, sortie, Baron, souvenirs."""
    root = None
    level = None
    info = None
    start = (1, 1)
    baron_pos = None
    exit_pos = None
    exit_fx = None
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
        global _ROOT
        if Marin.root is not None:
            destroy(Marin.root)
        LAMPS.clear()
        DYN.clear()
        flick.clear()
        lv = LEVELS[index]
        info = parse(lv)
        Marin.level, Marin.info = lv, info
        Marin.start = info['start']
        Marin.guard_specs = lv['guards']
        Marin.mem_total = len(info['mems'])
        Marin.root = _ROOT = Entity()
        build_world(THEMES[lv['theme']])
        Marin.hides = [(c * CS, r * CS) for (c, r) in info['hides']]
        for lamp in lv['lamps']:
            c, r, rad = lamp[0], lamp[1], lamp[2]
            y = lamp[3] if len(lamp) > 3 else 2.4
            make_lamp(c * CS, r * CS, rad * LAMP_SCALE, y, fy=max(0.0, FH[r][c]))

        # baie vitrée sur l'océan (bord est)
        wrows = [r for r in range(MH) if GRID[r][MW - 1] == 'W']
        Marin.fish = []
        Marin.leviathan = None
        if wrows:
            wx = (MW - 1) * CS + 1.05
            zc = (wrows[0] + wrows[-1]) / 2 * CS
            ln = (wrows[-1] - wrows[0] + 1) * CS
            Entity(parent=_ROOT, model='quad', position=(wx, WALL_H / 2, zc), rotation_y=90,
                   scale=(ln, WALL_H), color=Color(0.1, 0.38, 0.5, 0.28), double_sided=True)
            Entity(parent=_ROOT, model='quad', position=(wx + 14, 3, zc), rotation_y=90,
                   scale=(40, 14), color=C(2, 22, 34), double_sided=True)
            for zz in range(int(wrows[0] * CS), int(wrows[-1] * CS) + 2, 4):
                Entity(parent=_ROOT, model='cube', position=(wx, WALL_H / 2, zz),
                       scale=(0.25, WALL_H, 0.3), color=GOLD)
            for i in range(9):
                f = Entity(parent=_ROOT, model='sphere', scale=(0.28, 0.32, 0.9),
                           position=(wx + rnd.uniform(1.5, 5), rnd.uniform(0.8, 3.6),
                                     zc + rnd.uniform(-ln / 2, ln / 2)),
                           color=Color(0.55, 0.75, 0.8, 0.9))
                f.spd = rnd.uniform(0.6, 1.8) * rnd.choice((-1, 1))
                f.zmin, f.zmax = zc - ln / 2, zc + ln / 2
                Marin.fish.append(f)
            Marin.leviathan = Entity(parent=_ROOT, model='sphere', position=(wx + 12, 2.6, 0),
                                     scale=(3, 1.6, 10), color=C(3, 12, 20))

        # porte du Baron
        Marin.door = None
        Marin.door_cell = info['door']
        if info['door']:
            dc, dr = info['door']
            Marin.door = Entity(parent=_ROOT, model='cube', position=(dc * CS, WALL_H / 2, dr * CS),
                                scale=(0.6, WALL_H, CS), color=GOLD_D)
            Entity(parent=Marin.door, model='sphere', scale=(1.3, 0.2, 0.35), y=0.1, color=AMBER)

        # le Baron
        Marin.baron_pos = None
        if info['baron']:
            bx, bz = info['baron'][0] * CS, info['baron'][1] * CS
            Marin.baron_pos = (bx, bz)
            b = Entity(parent=_ROOT, position=(bx, 0, bz), rotation_y=-90)
            Entity(parent=b, model='cube', scale=(2.8, 0.25, 2.8), y=0.12, color=GOLD_D)
            Entity(parent=b, model='cube', scale=(0.9, 1.3, 0.6), y=1.0, color=C(70, 26, 70))
            Entity(parent=b, model='sphere', scale=0.45, y=1.95, color=C(230, 200, 170))
            Entity(parent=b, model='cube', scale=(0.5, 0.5, 0.5), y=2.35, color=GOLD)
            Entity(parent=b, model='cube', scale=(1.8, 3.2, 0.25), position=(0, 1.6, -1.1), color=GOLD)
            make_lamp(bx, bz, 7, 3.0)

        # sortie (écoutille)
        Marin.exit_pos = None
        Marin.exit_fx = None
        Marin.exit_active = False
        if info['exit']:
            ec, er = info['exit']
            Marin.exit_pos = (ec * CS, er * CS)
            Marin.exit_fx = Entity(parent=_ROOT, model='circle', position=(ec * CS, 0.05, er * CS),
                                   rotation_x=90, scale=2.6, color=Color(0.6, 0.1, 0.1, 0.55),
                                   double_sided=True)
            make_lamp(ec * CS, er * CS, 4, 2.6)

        # souvenirs
        Marin.mems = []
        for (c, r) in info['mems']:
            e = Entity(parent=_ROOT, model='sphere', position=(c * CS, FH[r][c] + 1.2, r * CS),
                       scale=0.35, color=GOLD)
            Entity(parent=e, model='sphere', scale=1.8, color=Color(1, 0.85, 0.4, 0.18))
            e.base = FH[r][c]
            Marin.mems.append(e)

        # ombres noires : après TOUTES les lampes (pilier, niveau, Baron, sortie)
        Marin.shadow_cells = build_shadows()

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
        if Marin.leviathan is not None:
            Marin.leviathan.z = (t * 0.8) % 40 - 10
        for i, s in enumerate(flick):
            k = 0.32 * (1 + 0.06 * math.sin(t * 7 + i))
            s.scale = (k, k, k)
        if Marin.exit_fx is not None and Marin.exit_active:
            a = 0.45 + 0.2 * math.sin(t * 4)
            Marin.exit_fx.color = Color(0.3, 0.9, 0.8, a)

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