# -*- coding: utf-8 -*-
"""
MEMORIAE AMISSIO - Chapitre III : "Le dernier sage"
Infiltration façon Dishonored, direction artistique façon BioShock (Art déco sous-marin).

Installation :  pip install ursina
Lancement    :  python memoriae_amissio.py

Optimisations : décor fusionné en un seul mesh (combine), aucun collider Ursina
(collisions sur grille), vision par lancer de rayons sur grille, pathfinding BFS
mis en cache par cellule.
"""
from ursina import *
import math, os, sys, random
from collections import deque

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


# ----------------------------------------------------------------------------
# Décor (un seul mesh fusionné + éléments animés)
# ----------------------------------------------------------------------------
LAMPS = []      # (x, z, rayon) -> lumière pour la furtivité
flick = []


def make_lamp(x, z, rad, y=2.7):
    LAMPS.append((x, z, rad))
    s = Entity(model='sphere', position=(x, y, z), scale=0.32, color=AMBER)
    Entity(model='circle', position=(x, 0.03, z), rotation_x=90, scale=rad * 1.6,
           color=Color(1, 0.78, 0.4, 0.10), double_sided=True)
    flick.append(s)


def near_floor(c, r):
    for dc in (-1, 0, 1):
        for dr in (-1, 0, 1):
            cc, rr = c + dc, r + dr
            if 0 <= cc < MW and 0 <= rr < MH and GRID[rr][cc] not in '#W':
                return True
    return False


def build_world():
    st = Entity()

    def box(x, y, z, sx, sy, sz, col):
        Entity(parent=st, model='cube', position=(x, y, z), scale=(sx, sy, sz), color=col)

    for r in range(MH):
        for c in range(MW):
            ch = GRID[r][c]
            x, z = c * CS, r * CS
            if ch == '#' and near_floor(c, r):
                t = rnd.uniform(-5, 5)
                box(x, WALL_H / 2, z, CS, WALL_H, CS, C(20 + t, 62 + t, 66 + t))
                box(x, 0.16, z, CS + 0.1, 0.32, CS + 0.1, GOLD_D)
                box(x, 2.5, z, CS + 0.06, 0.14, CS + 0.06, GOLD)
                box(x, WALL_H - 0.2, z, CS + 0.12, 0.4, CS + 0.12, GOLD_D)
            elif ch == 'P':
                box(x, WALL_H / 2, z, 1.3, WALL_H, 1.3, C(26, 72, 76))
                box(x, 0.25, z, 1.7, 0.5, 1.7, GOLD)
                box(x, 2.2, z, 1.45, 0.1, 1.45, GOLD)
                box(x, WALL_H - 0.3, z, 1.8, 0.6, 1.8, GOLD)
                make_lamp(x + 0.8, z, 5.0, 2.8)
            elif ch == 'C':
                box(x, 0.55, z, 1.7, 1.1, 1.7, C(78, 58, 40))
                box(x, 1.1, z, 1.8, 0.08, 1.8, GOLD_D)
    cx, cz = (MW - 1) * CS / 2, (MH - 1) * CS / 2
    for c in range(0, MW, 3):                       # poutres Art déco du plafond
        box(c * CS, WALL_H - 0.1, cz, 0.35, 0.2, MH * CS, GOLD_D)
    st.combine()

    # sol damier + liserés dorés
    tex = None
    try:
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (32, 32))
        d = ImageDraw.Draw(img)
        for i in range(2):
            for j in range(2):
                col = (14, 26, 28) if (i + j) % 2 == 0 else (150, 138, 112)
                d.rectangle([i * 16, j * 16, i * 16 + 15, j * 16 + 15], fill=col)
        d.rectangle([0, 0, 31, 31], outline=(190, 150, 70))
        tex = Texture(img)
        try:
            tex.filtering = None
        except Exception:
            pass
    except Exception:
        tex = None
    Entity(model='plane', position=(cx, 0, cz), scale=(MW * CS, 1, MH * CS),
           texture=tex, texture_scale=(MW, MH), color=color.white if tex else C(40, 50, 50))
    Entity(model='plane', position=(cx, WALL_H, cz), scale=(MW * CS, 1, MH * CS),
           rotation_x=180, color=TEAL_D, double_sided=True)


build_world()

# lumières : chaque pilier + candélabres
for (c, r, rad) in [(2, 8, 5), (2, 15, 5), (14, 6, 5.5), (14, 17, 5.5),
                    (22, 5, 6), (22, 12, 6), (25, 8, 5)]:
    make_lamp(c * CS, r * CS, rad, 2.4)


def light_at(x, z):
    l = 0.22
    for (lx, lz, rad) in LAMPS:
        d = math.hypot(x - lx, z - lz)
        if d < rad:
            l += (1 - d / rad)
    return min(1.0, l)


# baie vitrée sur l'océan
wx = (MW - 1) * CS + 1.05
Entity(model='quad', position=(wx, WALL_H / 2, 11), rotation_y=90, scale=(16, WALL_H),
       color=Color(0.1, 0.38, 0.5, 0.28), double_sided=True)
Entity(model='quad', position=(wx + 14, 3, 11), rotation_y=90, scale=(40, 14),
       color=C(2, 22, 34), double_sided=True)
for zz in range(3, 21, 4):
    Entity(model='cube', position=(wx, WALL_H / 2, zz), scale=(0.25, WALL_H, 0.3), color=GOLD)
fish = []
for i in range(9):
    f = Entity(model='sphere', scale=(0.28, 0.32, 0.9),
               position=(wx + rnd.uniform(1.5, 5), rnd.uniform(0.8, 3.6), rnd.uniform(2, 20)),
               color=Color(0.55, 0.75, 0.8, 0.9))
    f.spd = rnd.uniform(0.6, 1.8) * rnd.choice((-1, 1))
    fish.append(f)
leviathan = Entity(model='sphere', position=(wx + 12, 2.6, 0), scale=(3, 1.6, 10), color=C(3, 12, 20))

# porte du Baron
dx0, dz0 = DOOR_CELL[0] * CS, DOOR_CELL[1] * CS
door = Entity(model='cube', position=(dx0, WALL_H / 2, dz0), scale=(0.6, WALL_H, CS), color=GOLD_D)
Entity(parent=door, model='sphere', scale=(1.3, 0.35, 0.35), y=0.1, color=AMBER)

# le Baron
bx, bz = BARON_CELL[0] * CS, BARON_CELL[1] * CS
baron = Entity(position=(bx, 0, bz), rotation_y=-90)
Entity(parent=baron, model='cube', scale=(2.8, 0.25, 2.8), y=0.12, color=GOLD_D)
Entity(parent=baron, model='cube', scale=(0.9, 1.3, 0.6), y=1.0, color=C(70, 26, 70))
Entity(parent=baron, model='sphere', scale=0.45, y=1.95, color=C(230, 200, 170))
Entity(parent=baron, model='cube', scale=(0.5, 0.5, 0.5), y=2.35, color=GOLD)
Entity(parent=baron, model='cube', scale=(1.8, 3.2, 0.25), position=(0, 1.6, -1.1), color=GOLD)
make_lamp(bx, bz, 7, 3.0)

# ----------------------------------------------------------------------------
# Joueur
# ----------------------------------------------------------------------------
class P:
    x = y = z = 0.0
    vy = 0.0; yaw = 0.0; pitch = 0.0; eye = 1.7
    hp = 100.0; mana = 100.0
    grounded = True; crouch = False; sprint = False; moving = False
    vis = 0.3
    kills = 0; spared = 0; alerts = 0; mem = 0
    cd = 0.0; aiming = False; vision = False; fov_kick = 0.0


class G:
    state = 'menu'
    door_open = False
    page = 0
    msg_t = 0.0
    t = 0.0


P.x, P.z = START[0] * CS, START[1] * CS
cam_pivot = Entity()
camera.parent = cam_pivot
camera.position = Vec3(0, 0, 0)
camera.rotation = Vec3(0, 0, 0)

guards = []

# ----------------------------------------------------------------------------
# HUD
# ----------------------------------------------------------------------------
def hud_bar(y, col, label):
    Text(label, position=(-0.86, y + 0.012), scale=0.7, color=CREAM)
    Entity(parent=camera.ui, model='quad', color=GOLD, scale=(0.306, 0.02),
           position=(-0.863, y - 0.01, 0.02), origin=(-0.5, 0))
    Entity(parent=camera.ui, model='quad', color=Color(0, 0, 0, 0.75), scale=(0.3, 0.014),
           position=(-0.86, y - 0.01, 0.01), origin=(-0.5, 0))
    return Entity(parent=camera.ui, model='quad', color=col, scale=(0.3, 0.014),
                  position=(-0.86, y - 0.01, 0), origin=(-0.5, 0))


bar_hp = hud_bar(0.46, C(190, 40, 40), 'VIE')
bar_mana = hud_bar(0.40, C(70, 150, 230), 'ESSENCE')
bar_vis = hud_bar(0.34, C(230, 190, 90), 'VISIBILITE')
Text('CHAPITRE III  -  LE DERNIER SAGE', position=(0.45, 0.47), scale=0.7, color=GOLD)
Text('Échap : menu', position=(0.45, -0.46), scale=0.7, color=GOLD_D)
txt_obj = Text('', position=(-0.86, 0.27), scale=0.85, color=AMBER)
txt_msg = Text('', position=(0, -0.28), origin=(0, 0), scale=1.15, color=CREAM)
txt_prompt = Text('', position=(0, -0.18), origin=(0, 0), scale=1.0, color=AMBER)
Entity(parent=camera.ui, model='circle', scale=0.007, color=Color(1, 1, 1, 0.6))
vision_ov = Entity(parent=camera.ui, model='quad', color=Color(0.1, 0.35, 0.6, 0.20),
                   scale=(2.2, 1.2), z=0.5, enabled=False)
hurt_ov = Entity(parent=camera.ui, model='quad', color=Color(0.7, 0, 0, 0),
                 scale=(2.2, 1.2), z=0.4)
blink_ov = Entity(parent=camera.ui, model='quad', color=Color(0.4, 0.8, 1, 0),
                  scale=(2.2, 1.2), z=0.4)
hurt_a = 0.0
blink_a = 0.0
marker = Entity(model='sphere', scale=0.35, color=Color(0.4, 0.8, 1, 0.6), enabled=False)


def say(text, dur=3.5):
    txt_msg.text = text
    G.msg_t = dur


class Overlay:
    def __init__(s):
        s.bg = Entity(parent=camera.ui, model='quad', color=Color(0.02, 0.05, 0.06, 0.95),
                      scale=(2.4, 1.3), z=-1, enabled=False)
        s.title = Text('', position=(0, 0.33, -2), origin=(0, 0), scale=2.4, color=GOLD, enabled=False)
        s.body = Text('', position=(0, 0.02, -2), origin=(0, 0), scale=1.05, color=CREAM, enabled=False)
        s.foot = Text('', position=(0, -0.38, -2), origin=(0, 0), scale=1.0, color=AMBER, enabled=False)

    def show(s, title, body, foot=''):
        s.title.text, s.body.text, s.foot.text = title, body, foot
        for e in (s.bg, s.title, s.body, s.foot):
            e.enabled = True

    def hide(s):
        for e in (s.bg, s.title, s.body, s.foot):
            e.enabled = False


ov = Overlay()

# ----------------------------------------------------------------------------
# Gardes du Baron
# ----------------------------------------------------------------------------
class Guard:
    def __init__(s, c, r):
        s.x, s.z = c * CS, r * CS
        s.yaw = rnd.uniform(0, 360); s.base = s.yaw
        s.state = 'patrol'; s.aware = 0.0
        s.last = (s.x, s.z); s.target = (s.x, s.z)
        s.lost = 0.0; s.wait = 0.0; s.hp = 2; s.atk = 0.5
        s.key = None; s.nxt = None; s.noticed = False
        s.spin = rnd.choice((-1, 1)); s.t = rnd.uniform(0, 6)
        cand = [k for k, v in bfs_cells((c, r), 9).items() if 5 <= v <= 9]
        s.wps = [(s.x, s.z)]
        if cand:
            k = rnd.choice(cand)
            s.wps.append((k[0] * CS, k[1] * CS))
        s.wi = 1 if len(s.wps) > 1 else 0
        # visuel : garde masqué laiton, lanterne ambrée
        s.root = Entity(position=(s.x, 0, s.z), rotation_y=s.yaw)
        Entity(parent=s.root, model='cube', color=C(24, 28, 34), scale=(0.6, 0.8, 0.34), y=0.4)
        Entity(parent=s.root, model='cube', color=C(36, 46, 60), scale=(0.78, 0.95, 0.42), y=1.2)
        Entity(parent=s.root, model='sphere', color=GOLD, scale=0.42, y=1.85)
        Entity(parent=s.root, model='cube', color=INK, scale=(0.3, 0.07, 0.05), position=(0, 1.88, 0.2))
        Entity(parent=s.root, model='sphere', color=AMBER, scale=0.15, position=(0.3, 1.1, 0.28))
        s.icon = Entity(parent=s.root, model='circle', y=2.5, scale=0.3, billboard=True, enabled=False)
        s.halo = Entity(parent=s.root, model='sphere', y=1.0, scale=1.5,
                        color=Color(1, 0.3, 0.2, 0.30), enabled=False)
        s.halo.setBin('fixed', 40)
        s.halo.setDepthTest(False)
        s.halo.setDepthWrite(False)

    # --- états ---
    def begin_chase(s):
        if not any(g.state == 'chase' for g in guards):
            P.alerts += 1
            say('ALERTE !  Ils t\'ont vu.', 2.5)
        s.state = 'chase'; s.aware = 1.0
        for g in guards:
            if g is not s and g.state in ('patrol', 'investigate') and \
                    math.hypot(g.x - s.x, g.z - s.z) < 14:
                g.aware = max(g.aware, 0.7)
                g.state = 'investigate'; g.target = (P.x, P.z); g.wait = 0

    def fell(s, lethal):
        s.state = 'dead' if lethal else 'down'
        s.root.rotation_x = 90
        s.root.y = 0.3
        s.icon.enabled = False
        s.halo.color = Color(0.9, 0.8, 0.2, 0.3) if not lethal else Color(1, 0.2, 0.2, 0.3)
        if lethal:
            Entity(model='circle', position=(s.x, 0.03, s.z), rotation_x=90, scale=1.7,
                   color=Color(0.5, 0.05, 0.07, 0.85), double_sided=True)

    # --- déplacement ---
    def go(s, tx, tz, speed, dt):
        c, r = cell_of(s.x, s.z)
        tc, tr = cell_of(tx, tz)
        gx, gz = tx, tz
        direct = math.hypot(tx - s.x, tz - s.z) < 7 and los(s.x, 1.0, s.z, tx, 1.0, tz)
        if not direct and (c, r) != (tc, tr):
            key = ((c, r), (tc, tr))
            if key != s.key:
                s.key = key
                s.nxt = bfs_next((c, r), (tc, tr))
            if s.nxt:
                gx, gz = s.nxt[0] * CS, s.nxt[1] * CS
        dx, dz = gx - s.x, gz - s.z
        d = math.hypot(dx, dz)
        if d > 0.01:
            st = min(d, speed * dt)
            s.x += dx / d * st
            s.z += dz / d * st
            s.yaw = turn(s.yaw, math.degrees(math.atan2(dx, dz)), 420 * dt)

    def update(s, dt):
        if s.state in ('down', 'dead'):
            return
        s.t += dt
        dx, dz = P.x - s.x, P.z - s.z
        dist = math.hypot(dx, dz)
        ry = math.radians(s.yaw)
        fx, fz = math.sin(ry), math.cos(ry)
        rng = 3 + 13 * P.vis
        seen = False
        if dist < rng:
            in_cone = (dx * fx + dz * fz) / max(dist, 0.01) > 0.5 or dist < 1.2
            if in_cone and los(s.x, 1.7, s.z, P.x, P.y + P.eye, P.z):
                seen = True
        heard = P.sprint and dist < 7
        if seen:
            s.aware = min(1.0, s.aware + dt * (0.5 + 2.2 * (1 - dist / rng)))
            s.last = (P.x, P.z); s.lost = 0
        elif heard:
            s.aware = min(0.99, s.aware + dt * 0.9)
            s.last = (P.x, P.z)
        else:
            s.lost += dt
            if s.state != 'chase':
                s.aware = max(0.0, s.aware - dt * 0.2)

        if s.state != 'chase':
            if s.aware >= 1.0:
                s.begin_chase()
            elif s.aware >= 0.45 and s.state == 'patrol':
                s.state = 'investigate'; s.target = s.last; s.wait = 0
            # corps découverts
            if s.state == 'patrol':
                for b in guards:
                    if b.state in ('down', 'dead') and not b.noticed:
                        bx_, bz_ = b.x - s.x, b.z - s.z
                        bd = math.hypot(bx_, bz_)
                        if bd < 11 and (bx_ * fx + bz_ * fz) / max(bd, 0.01) > 0.5 \
                                and los(s.x, 1.7, s.z, b.x, 0.3, b.z):
                            b.noticed = True
                            s.state = 'investigate'; s.target = (b.x, b.z)
                            s.aware = max(s.aware, 0.5); s.wait = 0
                            say('Un garde a découvert un corps...', 2.5)
        elif s.lost > 6:
            s.state = 'investigate'; s.target = s.last; s.aware = 0.5; s.wait = 0

        if s.state == 'chase':
            if dist < 1.5:
                s.yaw = turn(s.yaw, math.degrees(math.atan2(dx, dz)), 600 * dt)
                s.atk -= dt
                if s.atk <= 0:
                    P.hp -= 14
                    s.atk = 1.0
                    global hurt_a
                    hurt_a = 0.45
            elif dist > 0.9:
                s.go(P.x, P.z, 5.2, dt)
        elif s.state == 'investigate':
            tx, tz = s.target
            if math.hypot(tx - s.x, tz - s.z) < 1.0:
                s.wait += dt
                s.yaw += 55 * dt * math.sin(s.t * 1.5)
                if s.wait > 3.0:
                    s.state = 'patrol'; s.aware = min(s.aware, 0.2)
            else:
                s.go(tx, tz, 3.4, dt)
        else:
            if len(s.wps) < 2:
                s.yaw = s.base + 50 * math.sin(s.t * 0.6)
            else:
                tx, tz = s.wps[s.wi]
                if math.hypot(tx - s.x, tz - s.z) < 0.8:
                    s.wait += dt
                    s.yaw += s.spin * 30 * dt
                    if s.wait > 2.2:
                        s.wi = (s.wi + 1) % len(s.wps); s.wait = 0
                        s.spin = -s.spin
                else:
                    s.go(tx, tz, 2.0, dt)

        s.root.x, s.root.z, s.root.rotation_y = s.x, s.z, s.yaw
        # icône de détection
        if s.aware > 0.05 or s.state == 'chase':
            s.icon.enabled = True
            a = 1.0 if s.state == 'chase' else s.aware
            s.icon.color = Color(1, max(0.0, 1 - a), 0, 1)
            s.icon.scale = 0.25 + 0.3 * a
        else:
            s.icon.enabled = False


for (c, r) in GUARD_SPAWNS:
    guards.append(Guard(c, r))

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
# Pouvoirs : Clignement (clic droit) / Vision sombre (V)
# ----------------------------------------------------------------------------
BLINK_RANGE = 13.0
BLINK_COST = 30.0


def blink_target():
    o = camera.world_position
    d = camera.forward
    last = None
    t = 0.6
    while t <= BLINK_RANGE:
        q = o + d * t
        if q.y < 0.1 or q.y < ht_at(q.x, q.z):
            break
        last = q
        t += 0.3
    if last is None:
        return None
    y = max(ground_at(last.x, last.z, last.y, 0.3, 0.2), last.y - 1.5)
    x, z = last.x, last.z
    for _ in range(8):
        if not blocked(x, z, y, 0.32, 0.2):
            return Vec3(x, y, z)
        x -= d.x * 0.3
        z -= d.z * 0.3
    return None


def do_blink():
    global blink_a
    tg = blink_target()
    if tg is None or P.mana < BLINK_COST:
        say('Pas assez d\'essence.' if P.mana < BLINK_COST else 'Cible invalide.', 1.2)
        return
    P.mana -= BLINK_COST
    P.x, P.y, P.z = tg.x, tg.y, tg.z
    P.vy = 0
    P.fov_kick = 22
    blink_a = 0.35


def set_vision(on):
    if P.vision == on:
        return
    P.vision = on
    vision_ov.enabled = on
    for g in guards:
        g.halo.enabled = on


# ----------------------------------------------------------------------------
# Combat furtif
# ----------------------------------------------------------------------------
def melee():
    if P.cd > 0:
        return
    P.cd = 0.55
    ry = math.radians(P.yaw)
    fx, fz = math.sin(ry), math.cos(ry)
    best, bd = None, 2.1
    for g in guards:
        if g.state in ('down', 'dead'):
            continue
        dx, dz = g.x - P.x, g.z - P.z
        d = math.hypot(dx, dz)
        if d < bd and (dx * fx + dz * fz) / max(d, 0.01) > 0.35:
            best, bd = g, d
    if not best:
        return
    if best.state != 'chase':
        best.fell(True); P.kills += 1
    else:
        best.hp -= 1
        dx, dz = best.x - P.x, best.z - P.z
        d = max(math.hypot(dx, dz), 0.01)
        best.x += dx / d * 0.8; best.z += dz / d * 0.8
        if best.hp <= 0:
            best.fell(True); P.kills += 1


def choke():
    best, bd = None, 1.9
    for g in guards:
        if g.state in ('down', 'dead', 'chase'):
            continue
        d = math.hypot(g.x - P.x, g.z - P.z)
        if d < bd:
            best, bd = g, d
    if not best:
        return
    gy = math.radians(best.yaw)
    gx_, gz_ = best.x - P.x, best.z - P.z
    n = max(math.hypot(gx_, gz_), 0.01)
    if (math.sin(gy) * gx_ + math.cos(gy) * gz_) / n > 0.15:     # il regarde le joueur
        say('Trop visible : approche-toi par derrière.', 1.5)
        return
    best.fell(False); P.spared += 1
    say('Garde endormi.', 1.2)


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


# ----------------------------------------------------------------------------
# Entrées
# ----------------------------------------------------------------------------
def input(key):
    if G.state == 'menu':
        return
    if G.state == 'pause':
        if key == 'escape':
            resume()
        return
    if G.state == 'options':
        if key == 'escape':
            close_options()
        return
    if G.state == 'intro':
        if key in ('space', 'enter', 'left mouse down'):
            next_intro()
        return
    if G.state in ('dead', 'end'):
        if key == 'r':
            restart()
        if key == 'escape':
            application.quit()
        return
    if G.state == 'choice':
        if key in ('1', '2', '3'):
            ending(int(key))
        return
    if key == 'escape':
        pause_game()
    elif key == 'right mouse down':
        P.aiming = True
    elif key == 'right mouse up':
        if P.aiming:
            do_blink()
        P.aiming = False
        marker.enabled = False
    elif key == 'left mouse down':
        melee()
    elif key == 'e':
        choke()
    elif key == 'f':
        if G.door_open and math.hypot(P.x - bx, P.z - bz) < 3.6:
            G.state = 'choice'
            mouse.locked = False
            ov.show("LE BARON DU NOUVEAU MONDE",
                    "Il se retourne lentement. Il ne te reconnaît pas.\n"
                    "Le dernier sage et celui qui l'a dépossédé de tout.\n\n"
                    "1  -  VENGEANCE : lui ôter la vie\n"
                    "2  -  REVANCHE : le destituer devant la ville\n"
                    "3  -  OUBLIER : tourner le dos et laisser la mémoire fuir",
                    "Quelle fin choisir ?")


# ----------------------------------------------------------------------------
# Boucle principale
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# Interface : menu principal / pause / options d'affichage
# ----------------------------------------------------------------------------
class Opt:
    fov = 90
    sens = 45


def make_menu(title, items, sub=''):
    m = Entity(parent=camera.ui, enabled=False, z=-3)
    Entity(parent=m, model='quad', color=Color(0.02, 0.05, 0.06, 0.97), scale=(2.4, 1.3))
    Entity(parent=m, model='quad', color=GOLD, scale=(0.84, 0.86), y=-0.02, z=-0.01)
    Entity(parent=m, model='quad', color=C(10, 34, 38), scale=(0.82, 0.84), y=-0.02, z=-0.02)
    Text(title, parent=m, position=(0, 0.33, -0.05), origin=(0, 0), scale=1.7, color=GOLD)
    if sub:
        Text(sub, parent=m, position=(0, 0.26, -0.05), origin=(0, 0), scale=0.9, color=CREAM)
    btns = []
    for i, (label, fn) in enumerate(items):
        b = Button(parent=m, text=label, scale=(0.52, 0.065), position=(0, 0.14 - i * 0.09, -0.05),
                   color=C(30, 72, 76), highlight_color=C(205, 165, 78),
                   pressed_color=GOLD_D, text_color=CREAM)
        b.on_click = fn
        btns.append(b)
    return m, btns


def show_menu(m, state):
    for x in (main_m, opt_m, pause_m):
        x.enabled = False
    m.enabled = True
    G.state = state
    mouse.locked = False


def start_game():
    main_m.enabled = False
    G.state = 'intro'
    G.page = 0
    ov.show(*INTRO[0])


def pause_game():
    set_vision(False)
    P.aiming = False
    marker.enabled = False
    show_menu(pause_m, 'pause')


def resume():
    pause_m.enabled = False
    G.state = 'play'
    mouse.locked = True


_opt_from = ['menu']


def open_options():
    _opt_from[0] = G.state
    refresh_opts()
    show_menu(opt_m, 'options')


def close_options():
    if _opt_from[0] == 'pause':
        show_menu(pause_m, 'pause')
    else:
        show_menu(main_m, 'menu')


def toggle_full():
    window.fullscreen = not window.fullscreen
    refresh_opts()


def cycle_fov():
    Opt.fov = 70 if Opt.fov >= 110 else Opt.fov + 10
    refresh_opts()


def cycle_sens():
    Opt.sens = 20 if Opt.sens >= 80 else Opt.sens + 10
    refresh_opts()


def toggle_fps():
    window.fps_counter.enabled = not window.fps_counter.enabled
    refresh_opts()


def refresh_opts():
    opt_b[0].text = 'Plein écran : ' + ('OUI' if window.fullscreen else 'NON')
    opt_b[1].text = f'Champ de vision : {Opt.fov}'
    opt_b[2].text = f'Sensibilité souris : {Opt.sens}'
    opt_b[3].text = 'Compteur FPS : ' + ('OUI' if window.fps_counter.enabled else 'NON')


main_m, _ = make_menu('MEMORIAE AMISSIO',
                      [('Jouer', start_game), ('Options', open_options),
                       ('Quitter', application.quit)],
                      'Chapitre III  -  Le dernier sage')
pause_m, _ = make_menu('PAUSE',
                       [('Reprendre', resume), ('Options', open_options),
                        ('Recommencer le chapitre', restart), ('Quitter', application.quit)])
opt_m, opt_b = make_menu('OPTIONS D\'AFFICHAGE',
                         [('', toggle_full), ('', cycle_fov), ('', cycle_sens),
                          ('', toggle_fps), ('Retour', close_options)])
refresh_opts()
show_menu(main_m, 'menu')

_last = {}


def set_txt(ent, key, val):
    if _last.get(key) != val:
        _last[key] = val
        ent.text = val


def player_update(dt):
    global hurt_a, blink_a
    # regard
    mv = mouse.velocity
    P.yaw += clamp(mv[0], -0.3, 0.3) * Opt.sens
    P.pitch = clamp(P.pitch - clamp(mv[1], -0.3, 0.3) * Opt.sens, -85, 85)
    # déplacement
    fwd = held_keys['w'] + held_keys['z'] - held_keys['s']
    side = held_keys['d'] - held_keys['a'] - held_keys['q']
    P.crouch = bool(held_keys['left control'] or held_keys['c'])
    P.sprint = bool(held_keys['left shift']) and not P.crouch and fwd > 0
    speed = 2.0 if P.crouch else (6.4 if P.sprint else 4.2)
    ry = math.radians(P.yaw)
    dx = math.sin(ry) * fwd + math.cos(ry) * side
    dz = math.cos(ry) * fwd - math.sin(ry) * side
    n = math.hypot(dx, dz)
    P.moving = n > 0
    if n:
        dx, dz = dx / n * speed * dt, dz / n * speed * dt
        if not blocked(P.x + dx, P.z, P.y):
            P.x += dx
        if not blocked(P.x, P.z + dz, P.y):
            P.z += dz
    # verticalité
    g = ground_at(P.x, P.z, P.y)
    if P.grounded and held_keys['space'] and not P.crouch:
        P.vy = 7.6
    P.vy -= 22 * dt
    P.y += P.vy * dt
    if P.y <= g and P.vy <= 0:
        P.y, P.vy, P.grounded = g, 0.0, True
    else:
        P.grounded = False
    P.eye += ((1.0 if P.crouch else 1.7) - P.eye) * min(1, 10 * dt)
    # visibilité (lumière x posture)
    stance = 0.55 if P.crouch else (1.25 if P.sprint else (1.0 if P.moving else 0.8))
    P.vis = clamp(light_at(P.x, P.z) * stance, 0.12, 1.25)
    # essence
    want_v = held_keys['v'] and P.mana > 1
    set_vision(bool(want_v))
    if P.vision:
        P.mana = max(0, P.mana - 14 * dt)
    else:
        P.mana = min(100, P.mana + 7 * dt)
    P.cd = max(0, P.cd - dt)
    # clignement : aperçu
    if P.aiming:
        tg = blink_target()
        marker.enabled = tg is not None
        if tg is not None:
            marker.position = (tg.x, tg.y + 0.3, tg.z)
    # caméra
    cam_pivot.position = (P.x, P.y + P.eye, P.z)
    cam_pivot.rotation_y = P.yaw
    camera.rotation_x = P.pitch
    P.fov_kick *= math.exp(-8 * dt)
    camera.fov = Opt.fov + P.fov_kick + (6 if P.sprint else 0)
    # souvenirs
    for e in mems[:]:
        e.y = 1.2 + 0.15 * math.sin(G.t * 2 + e.x)
        e.rotation_y += 80 * dt
        if math.hypot(e.x - P.x, e.z - P.z) < 1.4:
            mems.remove(e)
            destroy(e)
            say(MEM_TEXT[min(P.mem, 2)], 6)
            P.mem += 1
            if P.mem >= 3 and not G.door_open:
                G.door_open = True
                door.animate_y(WALL_H * 1.6, duration=1.5)
                invoke(open_door_cell, delay=1.2)
    # mort
    if P.hp <= 0:
        die()
    # HUD
    bar_hp.scale_x = 0.3 * clamp(P.hp / 100, 0, 1)
    bar_mana.scale_x = 0.3 * clamp(P.mana / 100, 0, 1)
    bar_vis.scale_x = 0.3 * clamp(P.vis / 1.25, 0.02, 1)
    hurt_a = max(0, hurt_a - dt * 0.8)
    hurt_ov.color = Color(0.7, 0, 0, hurt_a)
    blink_a = max(0, blink_a - dt * 1.5)
    blink_ov.color = Color(0.4, 0.8, 1, blink_a)
    obj = (f"Souvenirs : {P.mem}/3" if not G.door_open
           else "La porte est ouverte : rejoins le Baron.")
    set_txt(txt_obj, 'obj', obj)
    G.msg_t -= dt
    if G.msg_t <= 0:
        set_txt(txt_msg, 'msg', '')
    # invites contextuelles
    prompt = ''
    for gd in guards:
        if gd.state not in ('down', 'dead') and math.hypot(gd.x - P.x, gd.z - P.z) < 2.1:
            prompt = '[E] Étrangler (dans le dos)     [Clic gauche] Tuer'
            break
    if G.door_open and math.hypot(P.x - bx, P.z - bz) < 3.6:
        prompt = '[F] Affronter le Baron'
    set_txt(txt_prompt, 'prompt', prompt)


def update():
    dt = min(time.dt, 0.05)
    G.t += dt
    for f in fish:
        f.z += f.spd * dt
        if f.z > 21:
            f.z = 1
        elif f.z < 1:
            f.z = 21
    leviathan.z = (G.t * 0.8) % 40 - 10
    for i, s in enumerate(flick):
        k = 0.32 * (1 + 0.06 * math.sin(G.t * 7 + i))
        s.scale = (k, k, k)
    if G.state != 'play':
        return
    player_update(dt)
    for gd in guards:
        gd.update(dt)


app.run()