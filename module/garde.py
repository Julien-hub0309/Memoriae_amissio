# ----------------------------------------------------------------------------
# Personnage : Garde du Baron (IA : patrouille, enquête, poursuite)
# Dépend de map.sous_marin et module.personnage.
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import (Color, C, GOLD, AMBER, INK, CS, GUARD_SPAWNS, rnd,
                            los, bfs_cells, bfs_next, cell_of, turn)
from module.personnage import P, G

guards = []     # liste partagée (importée par combat_furtif, blink, hud, ui)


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

    @staticmethod
    def spawn_all():
        guards.clear()
        for (c, r) in GUARD_SPAWNS:
            guards.append(Guard(c, r))

    # --- états ---
    def begin_chase(s):
        if not any(g.state == 'chase' for g in guards):
            P.alerts += 1
            G.say("ALERTE !  Ils t'ont vu.", 2.5)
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
            if s.state == 'patrol':                      # corps découverts
                for b in guards:
                    if b.state in ('down', 'dead') and not b.noticed:
                        bx_, bz_ = b.x - s.x, b.z - s.z
                        bd = math.hypot(bx_, bz_)
                        if bd < 11 and (bx_ * fx + bz_ * fz) / max(bd, 0.01) > 0.5 \
                                and los(s.x, 1.7, s.z, b.x, 0.3, b.z):
                            b.noticed = True
                            s.state = 'investigate'; s.target = (b.x, b.z)
                            s.aware = max(s.aware, 0.5); s.wait = 0
                            G.say('Un garde a découvert un corps...', 2.5)
        elif s.lost > 6:
            s.state = 'investigate'; s.target = s.last; s.aware = 0.5; s.wait = 0

        if s.state == 'chase':
            if dist < 1.5:
                s.yaw = turn(s.yaw, math.degrees(math.atan2(dx, dz)), 600 * dt)
                s.atk -= dt
                if s.atk <= 0:
                    P.hp -= 14
                    s.atk = 1.0
                    G.hurt = 0.45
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
        if s.aware > 0.05 or s.state == 'chase':         # icône de détection
            s.icon.enabled = True
            a = 1.0 if s.state == 'chase' else s.aware
            s.icon.color = Color(1, max(0.0, 1 - a), 0, 1)
            s.icon.scale = 0.25 + 0.3 * a
        else:
            s.icon.enabled = False