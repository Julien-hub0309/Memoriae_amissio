# ----------------------------------------------------------------------------
# Palette Art déco sous-marine
# ----------------------------------------------------------------------------
class Marin : 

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