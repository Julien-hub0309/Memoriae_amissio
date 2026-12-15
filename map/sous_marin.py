# ----------------------------------------------------------------------------
# Niveaux de Novus Orbis + palette Art déco + géométrie / vision / pathfinding
# Base de la pile d'imports : ne dépend d'AUCUN autre module du projet.
# Rien n'est créé à l'import : Marin.load(i) construit un niveau (après Ursina()).
#
# LÉGENDE DES CARTES
#   #  mur          .  sol          S  départ      m  souvenir     X  sortie
#   1..5  sol surélevé (0.8 m par cran : marches, gradins, balcons)
#   C  caisse (couvert, 1.1 m : saut nécessaire)
#   L  casier  /  A  alcôve à rideau   -> CACHETTES (touche F)
#   P  pilier   W  baie vitrée   D  porte du Baron   B  le Baron
# ----------------------------------------------------------------------------
from ursina import *
import math, random
from collections import deque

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
OBJH = {'C': 1.1, 'L': 2.0, 'A': 2.2, 'B': 1.0}
HIDECH = 'LA'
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


def _stairs_row(g, r, c0, c1, ch):
    _fill(g, c0, r, c1, r, ch)


# ----------------------------------------------------------------------------
# NIVEAU 1 : LES ÉCOUTILLES  (apprentissage : 3 gardes, 3 compartiments)
# ----------------------------------------------------------------------------
def _level1():
    g = _grid(36, 26)
    _fill(g, 1, 20, 6, 24)                                 # vestibule
    _fill(g, 3, 14, 4, 19)                                 # couloir 1
    _fill(g, 1, 6, 12, 13)                                 # cale A
    _fill(g, 13, 9, 16, 9); _fill(g, 16, 4, 16, 8); _fill(g, 17, 4, 17, 4)     # couloir 2 (coudé)
    _fill(g, 18, 2, 30, 9)                                 # cale B
    _fill(g, 19, 10, 19, 12); _fill(g, 20, 12, 22, 12); _fill(g, 22, 13, 22, 14)  # couloir 3 (coudé)
    _fill(g, 20, 15, 33, 23)                               # cale C
    _set(g, 'S', (2, 23))
    _set(g, 'X', (32, 22))
    _set(g, 'C', (5, 8), (6, 8), (9, 11), (4, 12), (24, 7), (25, 7), (26, 18), (27, 21))
    _set(g, 'L', (1, 11), (12, 7), (30, 3), (19, 8), (33, 17))
    _set(g, 'A', (28, 9))
    _set(g, 'P', (24, 4), (24, 5), (27, 19), (28, 19))
    return dict(
        mems=[(2, 7), (29, 8), (21, 22)],
        name="Niveau I : Les Écoutilles", wall_h=4.2, theme='docks', rows=_rows(g), yaw=0,
        intro=[("LES ÉCOUTILLES",
                "Novus Orbis. Un monde sans règle, sans justice,\n"
                "bâti sur l'océan de ceux qu'on a oubliés.\n\n"
                "Les docks du Nouveau Monde. Trois souvenirs du dernier sage\n"
                "dorment dans ces cales : récupère-les, puis rejoins l'écoutille.\n"
                "Un garde par cale. Aucun ne couvre l'angle mort d'un autre.",
                "[ESPACE] continuer")],
        mem_text=["Souvenir I : un phare, une enfant qui rit. Puis l'eau.",
                  "Souvenir II : le Baron promettait un monde sans dette.",
                  "Souvenir III : on a scellé les écoutilles de la Haute Cité."],
        lamps=[(3, 17, 4.5), (6, 8, 5), (10, 12, 4.5), (22, 5, 5), (28, 7, 5), (26, 20, 5), (31, 19, 4.5)],
        guards=[dict(type='patrol', route=[(10, 7), (10, 12)]),
                dict(type='patrol', route=[(20, 3), (28, 3)]),
                dict(type='sentry', at=(31, 17), yaw=270, sweep=50)])


# ----------------------------------------------------------------------------
# NIVEAU 2 : L'OPÉRA DES SIRÈNES  (gradins, scène, balcons, coulisses)
# ----------------------------------------------------------------------------
def _level2():
    g = _grid(40, 30)
    _fill(g, 1, 22, 8, 28)                                 # foyer
    _fill(g, 9, 25, 11, 25); _fill(g, 11, 22, 11, 24); _fill(g, 11, 21, 13, 21)   # couloir coudé
    _fill(g, 14, 10, 30, 24)                               # salle
    for r in range(12, 20):                                # balcon ouest : 3 gradins
        _set(g, '1', (16, r)); _set(g, '2', (15, r)); _set(g, '3', (14, r))
    for r in range(12, 23):                                # balcon est
        _set(g, '1', (28, r)); _set(g, '2', (29, r)); _set(g, '3', (30, r))
    _fill(g, 17, 11, 27, 11, '1'); _fill(g, 17, 10, 27, 10, '2')     # scène
    _fill(g, 14, 2, 30, 8)                                 # coulisses
    _fill(g, 31, 10, 33, 10); _fill(g, 33, 5, 33, 9); _fill(g, 31, 5, 32, 5)     # couloir coudé hall -> coulisses
    _fill(g, 13, 6, 13, 6); _fill(g, 10, 6, 12, 6); _fill(g, 10, 7, 10, 7)       # couloir vers la sortie
    _fill(g, 2, 3, 9, 9)                                   # salle de sortie
    _set(g, 'S', (2, 27))
    _set(g, 'X', (3, 4))
    _set(g, 'L', (28, 10))
    for r in (15, 17, 19):
        for c in range(19, 26):
            if (c + r) % 4:
                _set(g, 'C', (c, r))
    _set(g, 'P', (17, 14), (27, 14), (17, 22), (27, 22))
    _set(g, 'L', (18, 24), (26, 24), (14, 5), (30, 6), (5, 9), (9, 3), (3, 26), (8, 23))
    _set(g, 'A', (16, 2), (19, 2), (25, 2), (28, 3), (2, 8))
    _set(g, 'C', (6, 5), (7, 5), (22, 4), (23, 4), (5, 26), (6, 26))
    return dict(
        mems=[(14, 12), (30, 20), (28, 2)],
        name="Niveau II : L'Opéra des Sirènes", wall_h=7.0, theme='opera', rows=_rows(g), yaw=0,
        intro=[("L'OPÉRA DES SIRÈNES",
                "Ici, le Baron achetait les applaudissements.\n"
                "Gradins, balcons, coulisses : le bâtiment se parcourt en hauteur.\n\n"
                "Casiers et alcôves à rideau sont des cachettes (F).\n"
                "Un garde par zone. Les balcons échappent au regard de la salle :\n"
                "monte par les gradins, ou clignote.",
                "[ESPACE] continuer")],
        mem_text=["Souvenir I : la première représentation. Le public riait.",
                  "Souvenir II : les Sages, enchaînés dans la fosse d'orchestre.",
                  "Souvenir III : un rideau se ferme. Plus personne n'applaudit."],
        lamps=[(4, 25, 5), (22, 19, 6, 2.8), (22, 12, 5, 3.0), (15, 15, 4.5, 4.4), (29, 18, 4.5, 4.4),
               (20, 5, 5), (27, 5, 5), (6, 6, 5)],
        guards=[dict(type='patrol', route=[(7, 23), (7, 27)]),
                dict(type='sentry', at=(30, 14), yaw=270, sweep=45),
                dict(type='patrol', route=[(16, 5), (28, 5)]),
                dict(type='sentry', at=(8, 4), yaw=270, sweep=50)])


# ----------------------------------------------------------------------------
# NIVEAU 3 : LE PALAIS DU BARON  (bibliothèque, salle de bal à gradins, trône)
# ----------------------------------------------------------------------------
def _level3():
    g = _grid(42, 28)
    _fill(g, 1, 21, 8, 26)                                 # cour d'entrée
    _fill(g, 3, 12, 4, 20)                                 # couloir
    _fill(g, 1, 2, 10, 11)                                 # bibliothèque
    _fill(g, 11, 4, 14, 4); _fill(g, 14, 5, 14, 12); _fill(g, 15, 12, 15, 12)    # couloir coudé
    _fill(g, 16, 10, 28, 24)                               # salle de bal
    for c in range(18, 27):                                # gradins nord
        _set(g, '1', (c, 12)); _set(g, '2', (c, 11)); _set(g, '3', (c, 10))
    _fill(g, 9, 21, 9, 21); _fill(g, 10, 21, 12, 21); _fill(g, 12, 22, 12, 22)
    _fill(g, 13, 22, 15, 22)
    _fill(g, 30, 10, 40, 22)                               # salle du trône
    _set(g, 'D', (29, 17)); _fill(g, 29, 17, 29, 17, 'D')
    _set(g, 'S', (2, 25))
    _set(g, 'B', (38, 16))
    _set(g, 'P', (19, 16), (19, 20), (25, 16), (25, 20), (35, 12), (35, 20))
    _set(g, 'C', (5, 6), (6, 6), (8, 9), (21, 14), (23, 14), (6, 24), (4, 22))
    _set(g, 'L', (1, 9), (10, 3), (16, 24), (28, 11), (1, 24), (8, 21), (30, 21))
    _set(g, 'A', (10, 8), (17, 12), (28, 13), (40, 21))
    for r in range(13, 20):
        _set(g, 'W', (41, r))
    return dict(
        mems=[(2, 3), (22, 10), (27, 23)],
        name="Niveau III : Le Palais du Baron", wall_h=7.0, theme='palais', rows=_rows(g), yaw=0, final=True,
        intro=[("LE PALAIS DU BARON",
                "Destituer et oublier, faire vengeance ou revanche,\n"
                "dans un monde sans règle et sans justice.\n\n"
                "Trois souvenirs ouvrent la porte du trône.\n"
                "Là-bas, face à l'océan, le Baron attend.\n"
                "Quelle fin choisir ?",
                "[ESPACE] continuer")],
        mem_text=["Souvenir I : un phare, une enfant qui rit. Puis l'eau.",
                  "Souvenir II : les Sages juraient de ne jamais oublier.\nLe Baron a bu leur mémoire.",
                  "Souvenir III : tu es le dernier. Ces souvenirs pèsent plus\nque la ville entière. La porte s'ouvre."],
        lamps=[(3, 17, 5), (5, 6, 5), (22, 17, 6), (22, 12, 5, 3.4), (34, 14, 6), (36, 18, 5), (13, 5, 4)],
        guards=[dict(type='patrol', route=[(7, 22), (7, 25)]),
                dict(type='sentry', at=(9, 4), yaw=270, sweep=50),
                dict(type='patrol', route=[(17, 22), (22, 22)]),
                dict(type='sentry', at=(36, 11), yaw=0, sweep=70)])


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
LAMPS = []      # (x, z, rayon)
flick = []


def light_at(x, z):
    l = 0.22
    for (lx, lz, rad) in LAMPS:
        d = math.hypot(x - lx, z - lz)
        if d < rad:
            l += (1 - d / rad)
    return min(1.0, l)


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
                make_lamp(x + 0.8, z, 5.0, 2.8)
            elif ch in FLOORH:
                h = FLOORH[ch]
                t = rnd.uniform(-4, 4)
                box(x, h / 2, z, CS, h, CS, C(tr_ + t, tg_ + t, tb_ + t))
                box(x, h, z, CS + 0.04, 0.07, CS + 0.04, GOLD_D)
            elif ch == 'C':
                box(x, 0.55, z, 1.7, 1.1, 1.7, C(78, 58, 40))
                box(x, 1.1, z, 1.8, 0.08, 1.8, GOLD_D)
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

    @staticmethod
    def load(index):
        global _ROOT
        if Marin.root is not None:
            destroy(Marin.root)
        LAMPS.clear()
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
            make_lamp(c * CS, r * CS, rad, y, fy=max(0.0, FH[r][c]))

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