# ----------------------------------------------------------------------------
# Personnage : Garde du Baron (IA : ronde / sentinelle, enquête, poursuite)
# Les gardes sont décrits par les niveaux (Marin.guard_specs) :
#   dict(type='patrol', route=[(c, r), ...])   ronde entre waypoints
#   dict(type='sentry', at=(c, r), yaw=, sweep=)   sentinelle qui balaie
# Aucune "vision partagée" : chaque garde ne réagit qu'à ce qu'il voit lui-même.
# Seul le BRUIT d'un combat attire (enquête) les gardes à moins de 8 m.
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import (Color, C, GOLD, AMBER, INK, CS, Marin, rnd,
                            los, bfs_next, cell_of, turn, floor_h)
from module.personnage import P, G

guards = []     # liste partagée (importée par combat_furtif, blink, hud, ui)


class Guard:
    def __init__(s, spec):
        s.kind = spec['type']
        if s.kind == 'sentry':
            c, r = spec['at']
            s.base = float(spec.get('yaw', 0)); s.sweep = float(spec.get('sweep', 45))
            s.wps = []; s.wi = 0
            s.yaw = s.base
        else:
            route = spec['route']
            c, r = route[0]
            s.wps = [(a * CS, b * CS) for a, b in route]
            s.wi = 1 if len(s.wps) > 1 else 0
            s.base = s.sweep = 0.0
            tx, tz = s.wps[s.wi]
            s.yaw = math.degrees(math.atan2(tx - c * CS, tz - r * CS))
        s.x, s.z = c * CS, r * CS
        s.y = floor_h(s.x, s.z)
        s.hdg = s.yaw; s.arrived = False
        s.state = 'patrol'; s.aware = 0.0; s.sees = False
        s.last = (s.x, s.z); s.target = (s.x, s.z)
        s.lost = 0.0; s.wait = 0.0; s.hp = 2; s.atk = 0.5
        s.key = None; s.nxt = None; s.noticed = False
        s.t = rnd.uniform(0, 6)
        # visuel : garde masqué laiton, lanterne ambrée
        s.root = Entity(parent=Marin.root, position=(s.x, s.y, s.z), rotation_y=s.yaw)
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
        for spec in Marin.guard_specs:
            guards.append(Guard(spec))

    # --- états ---
    def begin_chase(s):
        if not any(g.state == 'chase' for g in guards):
            P.alerts += 1
            G.say("ALERTE !  Ils t'ont vu.", 2.5)
        s.state = 'chase'; s.aware = 1.0
        for g in guards:        # le bruit attire, mais n'alerte pas : pas de vision partagée
            if g is not s and g.state == 'patrol' and math.hypot(g.x - s.x, g.z - s.z) < 8:
                g.aware = max(g.aware, 0.5)
                g.state = 'investigate'; g.target = (s.x, s.z); g.wait = 0

    def fell(s, lethal):
        s.state = 'dead' if lethal else 'down'
        s.root.rotation_x = 90
        s.root.y = s.y + 0.3
        s.icon.enabled = False
        s.halo.color = Color(0.9, 0.8, 0.2, 0.3) if not lethal else Color(1, 0.2, 0.2, 0.3)
        if lethal:
            Entity(parent=Marin.root, model='circle', position=(s.x, s.y + 0.03, s.z), rotation_x=90,
                   scale=1.7, color=Color(0.5, 0.05, 0.07, 0.85), double_sided=True)

    # --- déplacement (retourne True si le garde a avancé) ---
    def go(s, tx, tz, speed, dt):
        c, r = cell_of(s.x, s.z)
        tc, tr = cell_of(tx, tz)
        gx, gz = tx, tz
        direct = math.hypot(tx - s.x, tz - s.z) < 7 and los(s.x, s.y + 1.0, s.z, tx, s.y + 1.0, tz) \
            and abs(floor_h(tx, tz) - s.y) < 0.9
        if not direct and (c, r) != (tc, tr):
            key = ((c, r), (tc, tr))
            if key != s.key:
                s.key = key
                s.nxt = bfs_next((c, r), (tc, tr))
            if not s.nxt:
                return False                     # cible inaccessible : on n'avance pas
            gx, gz = s.nxt[0] * CS, s.nxt[1] * CS
        dx, dz = gx - s.x, gz - s.z
        d = math.hypot(dx, dz)
        if d > 0.01:
            st = min(d, speed * dt)
            s.x += dx / d * st
            s.z += dz / d * st
            s.yaw = turn(s.yaw, math.degrees(math.atan2(dx, dz)), 420 * dt)
            return True
        return False

    def update(s, dt):
        if s.state in ('down', 'dead'):
            return
        s.t += dt
        s.y = floor_h(s.x, s.z)
        dx, dz = P.x - s.x, P.z - s.z
        dist = math.hypot(dx, dz)
        ry = math.radians(s.yaw)
        fx, fz = math.sin(ry), math.cos(ry)
        rng = 3 + 13 * P.vis
        seen = False
        if not P.hidden and dist < rng:
            in_cone = (dx * fx + dz * fz) / max(dist, 0.01) > 0.5 or dist < 1.2
            if in_cone and los(s.x, s.y + 1.7, s.z, P.x, P.y + P.eye, P.z):
                seen = True
        s.sees = seen
        heard = P.sprint and dist < 7 and not P.hidden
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
            if s.state == 'patrol':                      # corps découverts (par SA propre vue)
                for b in guards:
                    if b.state in ('down', 'dead') and not b.noticed:
                        bx_, bz_ = b.x - s.x, b.z - s.z
                        bd = math.hypot(bx_, bz_)
                        if bd < 11 and (bx_ * fx + bz_ * fz) / max(bd, 0.01) > 0.5 \
                                and los(s.x, s.y + 1.7, s.z, b.x, b.y + 0.3, b.z):
                            b.noticed = True
                            s.state = 'investigate'; s.target = (b.x, b.z)
                            s.aware = max(s.aware, 0.5); s.wait = 0
                            G.say('Un garde a découvert un corps...', 2.5)
        elif s.lost > 6:
            s.state = 'investigate'; s.target = s.last; s.aware = 0.5; s.wait = 0

        if s.state == 'chase':
            if P.hidden:                                 # le joueur a disparu : on fouille
                s.state = 'investigate'; s.target = s.last; s.wait = 0
            elif dist < 1.5 and abs(P.y - s.y) < 1.4:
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
            if math.hypot(tx - s.x, tz - s.z) < 1.0 or not s.go(tx, tz, 3.4, dt):
                s.wait += dt
                s.yaw += 55 * dt * math.sin(s.t * 1.5)
                if s.wait > 3.0:
                    s.state = 'patrol'; s.aware = min(s.aware, 0.2); s.arrived = False
        elif s.kind == 'sentry':
            s.yaw = s.base + s.sweep * math.sin(s.t * 0.6)
        else:
            tx, tz = s.wps[s.wi]
            if math.hypot(tx - s.x, tz - s.z) < 0.8:
                if not s.arrived:
                    s.arrived = True; s.hdg = s.yaw; s.wait = 0.0
                s.wait += dt
                s.yaw = s.hdg + 45 * math.sin(s.wait * 2.6)
                if s.wait > 2.4:
                    s.wi = (s.wi + 1) % len(s.wps); s.arrived = False
            else:
                s.go(tx, tz, 2.0, dt)

        s.root.x, s.root.y, s.root.z, s.root.rotation_y = s.x, s.y, s.z, s.yaw
        if s.aware > 0.05 or s.state == 'chase':         # icône de détection
            s.icon.enabled = True
            a = 1.0 if s.state == 'chase' else s.aware
            s.icon.color = Color(1, max(0.0, 1 - a), 0, 1)
            s.icon.scale = 0.25 + 0.3 * a
        else:
            s.icon.enabled = False