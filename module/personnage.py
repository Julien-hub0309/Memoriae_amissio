# ----------------------------------------------------------------------------
# Personnage : état du joueur (P), état global (G) et bras en vue subjective (Bras)
#   - main droite : l'épée (attaque, parade)
#   - main gauche : le tatouage du sage (clignement, vision sombre)
# Dépend uniquement de map.sous_marin.
# ----------------------------------------------------------------------------
from ursina import *
import math, random

from map.sous_marin import (Marin, CS, C, Color, GOLD, Rendu, blocked, ground_at,
                            light_at, floor_h, ledge_ahead)


class G:
    """État global partagé (menus, messages, effets d'écran)."""
    state = 'menu'          # menu|levels|options|pause|intro|play|choice|levelend|end|dead
    level = 0
    door_open = False       # objectif atteint (porte ouverte / sortie active)
    page = 0
    t = 0.0
    msg_text = ''
    msg_t = 0.0
    hurt = 0.0              # flash rouge (dégâts)
    blink_flash = 0.0       # flash bleu (clignement)

    @staticmethod
    def say(text, dur=3.5):
        G.msg_text = text
        G.msg_t = dur


def _ease(a):
    a = max(0.0, min(1.0, a))
    return a * a * (3 - 2 * a)


class P:
    x = y = z = 0.0
    vy = 0.0; yaw = 0.0; pitch = 0.0; eye = 1.7
    hp = 100.0; mana = 100.0
    grounded = True; crouch = False; sprint = False; moving = False
    vis = 0.0
    kills = 0; spared = 0; alerts = 0; mem = 0
    snap = (0, 0, 0)        # (tués, épargnés, alertes) au début du niveau
    cd = 0.0; aiming = False; vision = False; fov_kick = 0.0
    hidden = False; hide_from = (0.0, 0.0)
    cam_y = 0.0
    cam_pivot = None
    # --- bruit produit par le personnage (0..1) ---
    noise = 0.0; noise_base = 0.0; spike = 0.0
    # --- escalade ---
    mantle = None; climb_cd = 0.0
    # --- combat ---
    swing_t = 0.0; swing_hit = False; block = False; block_t = 0.0
    shake = 0.0

    @staticmethod
    def build():
        P.cam_pivot = Entity()
        camera.parent = P.cam_pivot
        camera.position = Vec3(0, 0, 0)
        camera.rotation = Vec3(0, 0, 0)

    @staticmethod
    def reset_level(retry=False):
        """Replace le joueur au départ du niveau chargé (stats cumulées conservées)."""
        if retry:
            P.kills, P.spared, P.alerts = P.snap
        else:
            P.snap = (P.kills, P.spared, P.alerts)
        P.hp = 100.0; P.mana = 100.0; P.mem = 0
        P.vy = 0.0; P.hidden = False; P.eye = 1.7; P.cd = 0.0
        P.aiming = False; P.vision = False; P.fov_kick = 0.0
        P.mantle = None; P.swing_t = 0.0; P.block = False; P.block_t = 0.0
        P.noise = P.noise_base = P.spike = 0.0; P.shake = 0.0; P.climb_cd = 0.0
        sc, sr = Marin.start
        P.x, P.z = sc * CS, sr * CS
        P.y = floor_h(P.x, P.z)
        P.cam_y = P.y
        P.yaw = float(Marin.level.get('yaw', 0)); P.pitch = 0.0
        P.grounded = True

    # ------------------------------------------------------------ bruit / dégâts
    @staticmethod
    def make_noise(v):
        P.spike = max(P.spike, min(1.0, v))

    @staticmethod
    def take_hit(dmg, ax, az, attacker=None):
        """Coup reçu de (ax, az). Retourne 'parried', 'blocked' ou 'hit'."""
        ry = math.radians(P.yaw)
        dx, dz = ax - P.x, az - P.z
        d = max(math.hypot(dx, dz), 0.01)
        facing = (dx * math.sin(ry) + dz * math.cos(ry)) / d > 0.1
        if P.block and facing and not P.hidden:
            if P.block_t < 0.30:                           # parade parfaite : le garde est étourdi
                if attacker is not None:
                    attacker.stun = 1.5
                    attacker.phase = 0
                    attacker.pt = 0.0
                P.make_noise(1.0); P.shake = 0.5
                G.say('PARADE !  Riposte !', 1.0)
                return 'parried'
            P.hp -= dmg * 0.15
            P.make_noise(0.9); P.shake = 0.25
            G.say('Paré', 0.5)
            return 'blocked'
        P.hp -= dmg
        G.hurt = 0.45; P.shake = 0.7
        P.make_noise(0.6)
        return 'hit'

    # ------------------------------------------------------------ mise à jour
    @staticmethod
    def _start_mantle(led):
        cx, cz, h = led
        P.mantle = dict(t=0.0, dur=0.42 + 0.12 * max(0.0, h - P.y), x0=P.x, z0=P.z, y0=P.y,
                        x1=cx, z1=cz, y1=h)
        P.vy = 0.0
        P.climb_cd = 0.5
        P.make_noise(0.5)

    @staticmethod
    def update(dt, sens, fov):
        # regard
        mv = mouse.velocity
        P.yaw += clamp(mv[0], -0.3, 0.3) * sens
        P.pitch = clamp(P.pitch - clamp(mv[1], -0.3, 0.3) * sens, -85, 85)
        P.climb_cd = max(0.0, P.climb_cd - dt)
        P.block_t = P.block_t + dt if P.block else 0.0
        landed_noise = 0.0

        if P.mantle is not None:                           # --- escalade en cours ---
            m = P.mantle
            m['t'] += dt
            k = min(1.0, m['t'] / m['dur'])
            P.y = m['y0'] + (m['y1'] - m['y0']) * _ease(k * 1.7)
            kx = _ease((k - 0.35) / 0.65)
            P.x = m['x0'] + (m['x1'] - m['x0']) * kx
            P.z = m['z0'] + (m['z1'] - m['z0']) * kx
            P.moving = P.sprint = False
            if k >= 1.0:
                P.x, P.y, P.z = m['x1'], m['y1'], m['z1']
                P.mantle = None
                P.grounded = True
                P.vy = 0.0
        elif P.hidden:                                     # caché : on observe, on ne bouge pas
            P.moving = P.sprint = P.crouch = False
            P.eye += (1.5 - P.eye) * min(1, 10 * dt)
            P.vis = 0.0
        else:
            fwd = held_keys['w'] + held_keys['z'] - held_keys['s']     # ZQSD et WASD
            side = held_keys['d'] - held_keys['a'] - held_keys['q']
            P.crouch = bool(held_keys['left control'] or held_keys['c'])
            P.sprint = bool(held_keys['left shift']) and not P.crouch and fwd > 0 and not P.block
            speed = 2.0 if P.crouch else (6.4 if P.sprint else 4.2)
            if P.block:
                speed *= 0.55
            elif P.swing_t > 0:
                speed *= 0.8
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
            # --- ESPACE : se hisser sur un rebord (caisses, piles, étagères, gradins) ou sauter ---
            if held_keys['space'] and not P.crouch and P.climb_cd <= 0:
                led = ledge_ahead(P.x, P.z, P.y, math.sin(ry), math.cos(ry))
                if led:
                    P._start_mantle(led)
                elif P.grounded:
                    P.vy = 7.6
                    P.grounded = False
            if P.mantle is None:
                g = ground_at(P.x, P.z, P.y)
                vy_before = P.vy
                P.vy -= 22 * dt
                P.y += P.vy * dt
                if P.y <= g and P.vy <= 0:
                    if not P.grounded and vy_before < -6:
                        landed_noise = min(1.0, -vy_before / 13)
                        if vy_before < -16:
                            P.hp -= (-vy_before - 16) * 6
                    P.y, P.vy, P.grounded = g, 0.0, True
                else:
                    P.grounded = False
            P.eye += ((1.0 if P.crouch else 1.7) - P.eye) * min(1, 10 * dt)
            # visibilité = lumière x posture (0 dans l'ombre noire)
            stance = 0.55 if P.crouch else (1.25 if P.sprint else (1.0 if P.moving else 0.8))
            P.vis = clamp(light_at(P.x, P.z) * stance, 0.0, 1.25)
        P.cd = max(0, P.cd - dt)

        # --- bruit produit par le personnage ---
        if landed_noise:
            P.make_noise(landed_noise)
        if P.hidden:
            tgt = 0.0
        elif P.mantle is not None:
            tgt = 0.5
        elif P.moving:
            tgt = 1.0 if P.sprint else (0.18 if P.crouch else 0.42)
        else:
            tgt = 0.02 if P.crouch else 0.06
        P.noise_base += (tgt - P.noise_base) * min(1, (9 if tgt > P.noise_base else 3) * dt)
        P.spike = max(0.0, P.spike - 2.0 * dt)
        P.noise = max(P.noise_base, P.spike)

        # --- caméra (lissage vertical, secousse des coups) ---
        d = P.y - P.cam_y
        P.cam_y = P.y if abs(d) > 1.2 else P.cam_y + d * min(1, 16 * dt)
        sh = P.shake * 0.05
        P.shake = max(0.0, P.shake - 4 * dt)
        P.cam_pivot.position = (P.x + random.uniform(-sh, sh), P.cam_y + P.eye + random.uniform(-sh, sh), P.z)
        P.cam_pivot.rotation_y = P.yaw
        camera.rotation_x = P.pitch
        P.fov_kick *= math.exp(-8 * dt)
        camera.fov = fov + P.fov_kick + (6 if P.sprint else 0)


class Bras:
    """Bras en vue subjective : droite = épée ; gauche = main au tatouage lumineux."""
    R = S = L = None
    tat = []
    _v = {}

    @staticmethod
    def build():
        from ursina.shaders import unlit_shader
        SLEEVE, SKIN, STEEL = C(34, 58, 70), C(200, 156, 124), C(214, 222, 232)
        LEATHER, DARK = C(52, 36, 28), C(30, 22, 18)
        parts, fx = [], []

        def ent(lit=True, **kw):
            e = Entity(**kw)
            (parts if lit else fx).append(e)
            if lit:
                Rendu.arm_lit(e)
            else:
                e.shader = unlit_shader
            return e

        # --- bras droit + épée ---
        Bras.R = Entity(parent=camera, position=(0.30, -0.30, 0.55))
        ent(parent=Bras.R, model='cube', color=SLEEVE, scale=(0.115, 0.115, 0.42), position=(0.05, -0.07, -0.17))
        ent(parent=Bras.R, model='cube', color=C(24, 42, 52), scale=(0.12, 0.05, 0.40), position=(0.05, -0.115, -0.17))
        ent(parent=Bras.R, model='cube', color=GOLD, scale=(0.13, 0.13, 0.028), position=(0.04, -0.055, 0.045))
        ent(parent=Bras.R, model='cube', color=LEATHER, scale=(0.095, 0.08, 0.095), position=(0.02, -0.02, 0.10))
        for i in range(4):                                                         # doigts refermés sur la garde
            ent(parent=Bras.R, model='cube', color=DARK, scale=(0.020, 0.024, 0.065),
                position=(-0.012 + i * 0.022, 0.026, 0.115))
        ent(parent=Bras.R, model='cube', color=DARK, scale=(0.028, 0.026, 0.055), position=(-0.04, -0.015, 0.09))
        Bras.S = Entity(parent=Bras.R, position=(0.02, 0.0, 0.09), rotation_x=55)
        ent(parent=Bras.S, model='cube', color=LEATHER, scale=(0.034, 0.16, 0.034), y=-0.01)
        for yy in (-0.05, 0.0, 0.05):
            ent(parent=Bras.S, model='cube', color=GOLD, scale=(0.038, 0.008, 0.038), y=yy)
        ent(parent=Bras.S, model='sphere', color=GOLD, scale=0.05, y=-0.105)
        ent(parent=Bras.S, model='cube', color=GOLD, scale=(0.05, 0.03, 0.05), y=0.075)
        for sx_ in (-1, 1):                                                        # quillons recourbés
            ent(parent=Bras.S, model='cube', color=GOLD, scale=(0.085, 0.022, 0.028),
                position=(sx_ * 0.062, 0.082 + 0.01, 0), rotation_z=sx_ * -14)
        ent(parent=Bras.S, model='cube', color=STEEL, scale=(0.034, 0.64, 0.008), y=0.42)
        ent(parent=Bras.S, model='cube', color=C(128, 140, 152), scale=(0.010, 0.56, 0.010), y=0.40)
        ent(parent=Bras.S, model='cube', color=STEEL, scale=(0.024, 0.024, 0.008), y=0.745, rotation_z=45)
        # --- bras gauche + tatouage ---
        Bras.L = Entity(parent=camera, position=(-0.30, -0.30, 0.55))
        ent(parent=Bras.L, model='cube', color=SLEEVE, scale=(0.115, 0.115, 0.42), position=(-0.05, -0.07, -0.17))
        ent(parent=Bras.L, model='cube', color=C(24, 42, 52), scale=(0.12, 0.05, 0.40), position=(-0.05, -0.115, -0.17))
        ent(parent=Bras.L, model='cube', color=GOLD, scale=(0.13, 0.13, 0.028), position=(-0.04, -0.055, 0.045))
        ent(parent=Bras.L, model='cube', color=SKIN, scale=(0.10, 0.038, 0.115), position=(-0.02, 0.0, 0.10))
        for i in range(4):
            ent(parent=Bras.L, model='cube', color=SKIN, scale=(0.020, 0.020, 0.07),
                position=(-0.052 + i * 0.024, -0.004, 0.19))
        ent(parent=Bras.L, model='cube', color=SKIN, scale=(0.03, 0.026, 0.06), position=(0.036, -0.004, 0.11),
            rotation_y=25)
        Bras.tat = []
        c0 = (-0.02, 0.0215, 0.10)
        Bras.tat.append(ent(False, parent=Bras.L, model='circle', color=C(80, 220, 255), scale=0.082, rotation_x=90,
                            position=c0, double_sided=True))
        ent(False, parent=Bras.L, model='circle', color=SKIN, scale=0.062, rotation_x=90,
            position=(c0[0], 0.0225, c0[2]), double_sided=True)
        for ang in (0, 60, 120):                                                   # runes du sage
            Bras.tat.append(ent(False, parent=Bras.L, model='cube', color=C(80, 220, 255), scale=(0.006, 0.002, 0.056),
                                position=(c0[0], 0.0238, c0[2]), rotation_y=ang))
        Bras.tat.append(ent(False, parent=Bras.L, model='circle', color=C(80, 220, 255), scale=0.016,
                            rotation_x=90, position=(c0[0], 0.0246, c0[2]), double_sided=True))
        Bras.halo = Rendu.glow(Bras.L, c0[0], 0.04, c0[2], 0.30, (0.3, 0.85, 1.0), 0.0)
        fx.append(Bras.halo)
        for i, e in enumerate(parts + fx):                                         # toujours devant, dans l'ordre
            e.setBin('fixed', 60 + i)
            e.setDepthTest(False)
            e.setDepthWrite(False)
        Bras._v = {}

    @staticmethod
    def _ap(key, target, dt, rate=14.0):
        cur = Bras._v.get(key, target)
        cur += (target - cur) * min(1.0, rate * dt)
        Bras._v[key] = cur
        return cur

    @staticmethod
    def update(dt):
        show = not P.hidden
        if Bras.R.enabled != show:
            Bras.R.enabled = Bras.L.enabled = show
        if not show:
            return
        t = G.t
        walking = P.moving and P.grounded
        bx = math.sin(t * (11 if P.sprint else 7)) * 0.012 if walking else math.sin(t * 1.6) * 0.003
        by = abs(math.sin(t * (11 if P.sprint else 7))) * 0.014 if walking else math.sin(t * 1.3) * 0.003
        lift = 0.16 if P.mantle is not None else 0.0

        # ---------------- main droite : épée ----------------
        tx, ty, tz, rz, sx = 0.30, -0.30, 0.55, 0.0, 55.0
        if P.block:
            tx, ty, tz, rz, sx = 0.05, -0.15, 0.58, -10.0, 8.0
        if P.mantle is not None:
            sx = 30.0
        if P.swing_t > 0:
            u = P.swing_t / 0.45
            if u < 0.30:
                e = _ease(u / 0.30)
                tx, ty, rz, sx = lerp(0.30, 0.40, e), lerp(-0.30, -0.16, e), lerp(0, -35, e), lerp(55, 20, e)
            elif u < 0.65:
                e = _ease((u - 0.30) / 0.35)
                tx, ty, rz, sx = lerp(0.40, -0.06, e), lerp(-0.16, -0.36, e), lerp(-35, 70, e), lerp(20, 100, e)
            else:
                e = _ease((u - 0.65) / 0.35)
                tx, ty, rz, sx = lerp(-0.06, 0.30, e), lerp(-0.36, -0.30, e), lerp(70, 0, e), lerp(100, 55, e)
            px, py, pz, prz, psx = tx, ty, tz, rz, sx
        else:
            px = Bras._ap('rx', tx, dt); py = Bras._ap('ry', ty, dt); pz = Bras._ap('rz_', tz, dt)
            prz = Bras._ap('rrz', rz, dt); psx = Bras._ap('rsx', sx, dt)
        Bras.R.position = (px + bx, py + by + lift, pz)
        Bras.R.rotation_z = prz
        Bras.S.rotation_x = psx

        # ---------------- main gauche : tatouage ----------------
        lx, ly, lz, lrx = -0.30, -0.30, 0.55, 0.0
        if P.aiming:
            lx, ly, lz, lrx = -0.12, -0.12, 0.50, -30.0
        elif P.vision:
            lx, ly, lz, lrx = -0.20, -0.10, 0.48, -20.0
        px = Bras._ap('lx', lx, dt, 12); py = Bras._ap('ly', ly, dt, 12)
        pz = Bras._ap('lz', lz, dt, 12); prx = Bras._ap('lrx', lrx, dt, 12)
        Bras.L.position = (px - bx, py + by + lift, pz)
        Bras.L.rotation_x = prx

        glow = 0.25 + 0.25 * (P.mana / 100.0) + 0.1 * math.sin(t * 3)
        if P.aiming:
            glow = 1.0
        elif P.vision:
            glow = 0.9
        glow = min(1.0, glow + G.blink_flash * 1.5)
        if P.vision:
            col = Color(1.0 * glow, 0.72 * glow, 0.25 * glow, 1)      # ambre : vision sombre
        else:
            col = Color(0.25 * glow, 0.88 * glow, 1.0 * glow, 1)      # cyan : clignement
        for e in Bras.tat:
            e.color = col
        Bras.halo.color = Color(col[0], col[1], col[2], 0.10 + 0.45 * glow)
        scene.set_shader_input('vm_tint', Vec3(0.95, 0.7, 0.3) if P.vision else Vec3(0.3, 0.85, 1.0))
