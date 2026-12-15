from ursina import *
import math, os, sys, random
from collections import deque
from map.sous_marin import Marin
from module.combat_furtif import Steath
from module.garde import Guard
from module.garde import G
from module.personnage import P
from pouvoir.blink import Blink
from src.hub import HUD
from src.touche import Touche
from src.ui import Opt
from src.ui import UI


try:
    from ursina.color import Color
except Exception:
    Color = Vec4

# ----------------------------------------------------------------------------
# Palette Art déco sous-marine
# ----------------------------------------------------------------------------
def C(r, g, b, a=255):
    return Color(r / 255, g / 255, b / 255, a / 255)

TEAL_D = C(8, 24, 28)
GOLD   = C(205, 165, 78)
GOLD_D = C(118, 90, 42)
AMBER  = C(255, 200, 110)
CREAM  = C(222, 208, 176)
BLOOD  = C(125, 12, 16)
INK    = C(10, 12, 14)

app = Ursina(title='Memoriae Amissio - Chapitre III', borderless=False, development_mode=False)
window.color = C(4, 16, 20)
window.exit_button.visible = False
window.fps_counter.enabled = True
try:
    scene.fog_color = C(4, 16, 20)
    scene.fog_density = (10, 55)
except Exception:
    pass
camera.fov = 90
camera.clip_plane_far = 70

rnd = random.Random(7)

# ----------------------------------------------------------------------------
# Niveau : salle de bal de Novus Orbis -> salle du trône du Baron
#  #mur  .sol  S départ  G garde  m souvenir  C caisse  P pilier  D porte  B Baron
# ----------------------------------------------------------------------------
RAW = [
    "##############################",
    "#S...#...........#...........#",
    "#....#..G........#...........#",
    "#....#...PP...C..#.....B.....#",
    "#..m.#...PP......#...........#",
    "#.........G......#...........#",
    "#....#...........#...........#",
    "#....#..C........D...........#",
    "#....#...........#...........#",
    "#....#....G......#.....P.....#",
    "#.......m........#.....G.....#",
    "#....#...........#...........#",
    "#....#.....PP....#...........#",
    "#....#.....PP....#...........#",
    "#.....G..........#...........#",
    "#....#...C.......#...........#",
    "#....#.......m...#...........#",
    "#.C..#..G........#...........#",
    "#....#...........#...........#",
    "##############################",
]
CS = 2.0
WALL_H = 4.2
MW = 30
MH = len(RAW)
GRID = [list(r.ljust(MW, '#')[:MW]) for r in RAW]
for r in range(2, 10):
    GRID[r][MW - 1] = 'W'          # baie vitrée sur l'océan (salle du trône)

START = (1, 1)
GUARD_SPAWNS, MEM_SPAWNS = [], []
BARON_CELL = DOOR_CELL = None
for r in range(MH):
    for c in range(MW):
        ch = GRID[r][c]
        if ch == 'S':
            START = (c, r); GRID[r][c] = '.'
        elif ch == 'G':
            GUARD_SPAWNS.append((c, r)); GRID[r][c] = '.'
        elif ch == 'm':
            MEM_SPAWNS.append((c, r)); GRID[r][c] = '.'
        elif ch == 'B':
            BARON_CELL = (c, r)
        elif ch == 'D':
            DOOR_CELL = (c, r)

_H = {'#': WALL_H, 'P': WALL_H, 'W': WALL_H, 'D': WALL_H, 'C': 1.1, 'B': 1.0}
HT = [[_H.get(ch, 0.0) for ch in row] for row in GRID]


def cell_of(x, z):
    return int(math.floor(x / CS + 0.5)), int(math.floor(z / CS + 0.5))


def ht_at(x, z):
    c, r = cell_of(x, z)
    if 0 <= c < MW and 0 <= r < MH:
        return HT[r][c]
    return 99.0


def blocked(x, z, y, rad=0.3, step=0.45):
    for dx in (-rad, rad):
        for dz in (-rad, rad):
            if ht_at(x + dx, z + dz) > y + step:
                return True
    return False


def ground_at(x, z, y, rad=0.3, step=0.45):
    g = 0.0
    for dx in (-rad, rad):
        for dz in (-rad, rad):
            h = ht_at(x + dx, z + dz)
            if h <= y + step and h > g:
                g = h
    return g


def los(ax, ay, az, bx, by, bz):
    """Ligne de vue sur grille (les caisses cachent un joueur accroupi)."""
    dx, dz = bx - ax, bz - az
    n = max(1, int(math.hypot(dx, dz) / 0.6))
    for i in range(1, n):
        t = i / n
        if ht_at(ax + dx * t, az + dz * t) > ay + (by - ay) * t:
            return False
    return True


NB = ((1, 0), (-1, 0), (0, 1), (0, -1))


def passable(c, r):
    return 0 <= c < MW and 0 <= r < MH and HT[r][c] < 1.0


def bfs_next(a, b):
    if a == b:
        return None
    prev = {a: None}
    dq = deque([a])
    while dq:
        cur = dq.popleft()
        if cur == b:
            break
        for dc, dr in NB:
            n = (cur[0] + dc, cur[1] + dr)
            if n not in prev and passable(*n):
                prev[n] = cur
                dq.append(n)
    if b not in prev:
        return None
    n = b
    while prev[n] != a:
        n = prev[n]
    return n


def bfs_cells(a, maxd):
    dist = {a: 0}
    dq = deque([a])
    while dq:
        cur = dq.popleft()
        if dist[cur] >= maxd:
            continue
        for dc, dr in NB:
            n = (cur[0] + dc, cur[1] + dr)
            if n not in dist and passable(*n):
                dist[n] = dist[cur] + 1
                dq.append(n)
    return dist


def turn(cur, target, step):
    d = (target - cur + 180) % 360 - 180
    return cur + max(-step, min(step, d))

# souvenirs (fragments de mémoire du dernier sage)
MEM_TEXT = [
    "Souvenir I : un phare, une enfant qui rit. Puis l'eau.\nLe Baron a scellé les écoutilles de la Haute Cité.",
    "Souvenir II : les Sages juraient de ne jamais oublier.\nLe Baron a bu leur mémoire pour bâtir un monde sans loi.",
    "Souvenir III : tu es le dernier. Ces souvenirs pèsent plus\nque la ville entière. La porte du Baron s'ouvre.",
]
mems = []
for (c, r) in MEM_SPAWNS:
    e = Entity(model='sphere', position=(c * CS, 1.2, r * CS), scale=0.35, color=GOLD)
    Entity(parent=e, model='sphere', scale=1.8, color=Color(1, 0.85, 0.4, 0.18))
    mems.append(e)


def open_door_cell():
    HT[DOOR_CELL[1]][DOOR_CELL[0]] = 0.0


# ----------------------------------------------------------------------------
# Narration & fins
# ----------------------------------------------------------------------------
INTRO = [
    ("MEMORIAE AMISSIO",
     "CHAPITRE III  -  LE DERNIER SAGE\n\n"
     "Novus Orbis. Un monde sans règle, sans justice,\n"
     "bâti sur l'océan de ceux qu'on a oubliés.\n"
     "Le Baron du Nouveau Monde règne depuis sa salle du trône.\n\n"
     "Trois souvenirs te séparent de sa porte.\n"
     "Sois une ombre. Ou sois une tempête.",
     "[ESPACE] continuer"),
    ("COMMANDES",
     "ZQSD / WASD : bouger      Souris : regarder\n"
     "Maj : courir (bruyant)      Ctrl ou C : s'accroupir      Espace : sauter\n"
     "Clic droit (maintenir puis relâcher) : CLIGNEMENT\n"
     "V (maintenir) : VISION SOMBRE, voit les gardes à travers les murs\n"
     "E : étrangler par derrière (non létal)      Clic gauche : tuer\n"
     "F : affronter le Baron\n\n"
     "Reste dans l'ombre et accroupi : les lampes te trahissent.\n"
     "Les caisses te cachent. Les corps découverts donnent l'alerte.",
     "[ESPACE] commencer"),
]


def next_intro():
    G.page += 1
    if G.page >= len(INTRO):
        ov.hide()
        G.state = 'play'
        mouse.locked = True
    else:
        t, b, f = INTRO[G.page]
        ov.show(t, b, f)


def restart():
    os.execv(sys.executable, [sys.executable] + sys.argv)


def rank():
    if P.kills == 0 and P.alerts == 0:
        return 'FANTÔME'
    if P.kills == 0:
        return 'OMBRE'
    return 'LAME DISCRÈTE' if P.kills <= 3 else 'TEMPÊTE'


def ending(choice):
    bloody = P.kills >= 4
    if choice == 1:
        title = "VENGEANCE"
        if P.kills == 0:
            body = ("Ta lame trouve le Baron. Seul son sang a coulé.\n"
                    "La ville se tait, personne n'applaudit.\n"
                    "Tu as vengé tes morts avec une seule vie :\nc'est à la fois peu... et trop.")
        elif not bloody:
            body = ("Le Baron tombe. Quelques corps jalonnent ton chemin.\n"
                    "Ta main, elle, ne sait plus se reposer.\n"
                    "Le sage est mort ce soir. Reste la lame.")
        else:
            body = ("Derrière toi, un océan de cadavres et de sang.\n"
                    "Le Baron tombe, mais son monde sans règle demeure,\n"
                    "et la ville a déjà un nouveau maître : toi.")
    elif choice == 2:
        title = "REVANCHE"
        if P.kills == 0:
            body = ("Tu arraches sa couronne et exposes ses crimes\ndevant Novus Orbis entière.\n"
                    "Une pluie d'applaudissements s'abat sur la salle.\n"
                    "Un nouveau monde commence, sans une goutte de sang\nsur tes mains.")
        elif not bloody:
            body = ("Le Baron est destitué sous les acclamations.\n"
                    "Mais certains applaudissements sonnent faux :\n"
                    "ils savent ce que cachent tes manches.")
        else:
            body = ("La foule applaudit le Baron déchu... et son bourreau.\n"
                    "Les bravos couvrent mal le silence des gardes\nque tu as laissés derrière toi.\n"
                    "Un nouveau monde, bâti sur les mêmes cadavres.")
    else:
        title = "MEMORIAE AMISSIO"
        body = ("Tu tournes le dos au Baron.\n"
                "Un à un, les souvenirs te quittent : le phare, l'enfant,\nle serment des Sages.\n"
                "Le Baron règne encore, mais ni lui ni toi\nne savez plus pourquoi.\n"
                "Tu as oublié. Et peut-être, enfin, tu respires.")
    body += (f"\n\nRang : {rank()}\n"
             f"Gardes tués : {P.kills}    épargnés : {P.spared}    alertes : {P.alerts}")
    ov.show(title, body, "[R] rejouer le chapitre      [Echap] quitter")
    G.state = 'end'
    mouse.locked = False
    set_vision(False)


def die():
    G.state = 'dead'
    mouse.locked = False
    ov.show("OUBLIÉ", "Le Baron n'aura même pas eu besoin de t'effacer.\n"
            "Ton nom se perd dans l'océan.", "[R] recommencer      [Echap] quitter")



app.run()