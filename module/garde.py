# ----------------------------------------------------------------------------
# Personnage : Garde du Baron (IA : ronde / sentinelle, enquête, poursuite)
# Les gardes sont décrits par les niveaux (Marin.guard_specs) :
#   dict(type='patrol', route=[(c, r), ...])   ronde entre waypoints
#   dict(type='sentry', at=(c, r), yaw=, sweep=)   sentinelle qui balaie
# Aucune "vision partagée" : chaque garde ne réagit qu'à ce qu'il voit lui-même.
# Le BRUIT du joueur (jauge BRUIT) attire les gardes à portée : enquête, pas poursuite.
# COMBAT : un garde qui t'a repéré engage l'épée : préparation (0,55 s, annoncée par sa
# lanterne qui s'embrase), frappe, récupération. Une parade parfaite l'étourdit.
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import (Color, C, GOLD, GOLD_D, AMBER, INK, CS, Marin, rnd, DYN, Rendu, MAT, MC,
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
        s.lost = 0.0; s.wait = 0.0; s.hp = 4
        s.stun = 0.0; s.phase = 0; s.pt = 0.0; s.cool = 0.4     # combat : 0 repos, 1 préparation, 2 récupération
        s.key = None; s.nxt = None; s.noticed = False
        s.t = rnd.uniform(0, 6)
        # visuel : scaphandrier du Baron (casque de laiton, manteau, lanterne). Le corps est fusionné
        # en un seul mesh ; les matériaux sont encodés dans la couleur des sommets (voir MC).
        s.root = Entity(parent=Marin.root, position=(s.x, s.y, s.z), rotation_y=s.yaw)
        body = Entity(parent=s.root)
        CL, BR, GD, ST = MAT['cloth'], MAT['brass'], MAT['gold'], MAT['steel']

        def bp(model, x, y, z, sx, sy, sz, col, mat, **kw):
            Entity(parent=body, model=model, position=(x, y, z), scale=(sx, sy, sz), color=MC(col, mat), **kw)
        for sx_ in (-0.15, 0.15):
            bp('cube', sx_, 0.40, 0, 0.24, 0.80, 0.28, C(26, 30, 38), CL)                 # jambes
            bp('cube', sx_, 0.09, 0.05, 0.27, 0.18, 0.38, C(160, 118, 52), BR)            # bottes
            bp('cube', sx_ * 3.2, 1.18, 0, 0.17, 0.62, 0.20, C(40, 56, 72), CL)           # bras
            bp('sphere', sx_ * 3.3, 0.84, 0.06, 0.17, 0.17, 0.17, C(34, 26, 22), CL)      # gants
            bp('cube', sx_ * 3.2, 1.52, 0, 0.31, 0.15, 0.36, GOLD_D, GD)                  # épaulières
        bp('cube', 0, 0.80, 0, 0.80, 0.44, 0.52, C(38, 52, 68), CL)                       # pan du manteau
        bp('cube', 0, 1.22, 0, 0.74, 0.60, 0.42, C(46, 62, 80), CL)                       # torse
        bp('cube', 0, 1.0, 0, 0.82, 0.08, 0.48, GOLD, GD)                                 # ceinture
        bp('cube', 0, 1.30, 0.21, 0.52, 0.38, 0.06, C(192, 150, 70), BR)                  # plastron
        bp('cube', 0, 1.56, 0, 0.44, 0.10, 0.36, GOLD_D, GD)                              # col
        bp('sphere', 0, 1.86, 0, 0.52, 0.52, 0.52, C(190, 150, 70), BR)                   # casque
        bp('cube', 0, 1.88, 0.17, 0.54, 0.12, 0.16, C(30, 34, 38), ST)                    # visière
        bp('cube', 0, 2.14, 0, 0.12, 0.08, 0.12, GOLD, GD)
        bp('cube', 0, 1.28, -0.30, 0.34, 0.52, 0.20, C(170, 128, 58), BR)                 # bouteille dorsale
        bp('cube', 0.13, 1.66, -0.28, 0.05, 0.46, 0.05, C(26, 30, 34), ST, rotation_z=-12)  # tuyau
        body.combine()
        Rendu.lit(body)
        s.eyes = [Entity(parent=s.root, model='sphere', color=AMBER, scale=0.075,
                         position=(ex, 1.89, 0.265)) for ex in (-0.11, 0.11)]
        s.lantern = Entity(parent=s.root, model='sphere', color=AMBER, scale=0.15, position=(0.32, 1.0, 0.3))
        s.lglow = Rendu.glow(s.root, 0.32, 1.0, 0.3, 1.1, (1.0, 0.72, 0.38), 0.35)
        s.blade = Entity(parent=s.root, model='cube', color=C(190, 200, 212), scale=(0.05, 0.05, 0.8),
                         position=(-0.52, 1.05, 0.5))
        Rendu.lit(s.blade, MAT['steel'])
        s.lamp = [s.x, s.z, 3.2]            # lanterne : lumière mobile (te rend visible de près)
        DYN.append(s.lamp)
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
        s.lamp[2] = 0.0
        s.halo.color = Color(0.9, 0.8, 0.2, 0.3) if not lethal else Color(1, 0.2, 0.2, 0.3)
        if lethal:
            Entity(parent=Marin.root, model='circle', position=(s.x, s.y + 0.03, s.z), rotation_x=90,
                   scale=1.7, color=Color(0.5, 0.05, 0.07, 0.85), double_sided=True)

    def hit(s, dmg, from_x, from_z):
        """Coup d'épée du joueur sur un garde en alerte. Retourne True s'il meurt."""
        if s.stun > 0:                                   # riposte sur garde étourdi : mort
            s.hp = 0
        else:
            s.hp -= dmg
        dx, dz = s.x - from_x, s.z - from_z
        d = max(math.hypot(dx, dz), 0.01)
        s.x += dx / d * 0.7
        s.z += dz / d * 0.7
        if s.phase == 1 and s.pt > 0.45:                 # touché en début de préparation : frappe
            s.phase = 2                                  # interrompue. Plus tard, il frappera quand même :
            s.pt = 0.5                                   # il faut PARER ou s'écarter.
        if s.hp <= 0:
            s.fell(True)
            return True
        return False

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
        rng = 1.6 + 14 * P.vis                           # ombre noire (vis 0) : on te voit à 1,6 m
        seen = False
        if not P.hidden and dist < rng:
            in_cone = (dx * fx + dz * fz) / max(dist, 0.01) > 0.5 or dist < 1.2
            if in_cone and los(s.x, s.y + 1.7, s.z, P.x, P.y + P.eye, P.z):
                seen = True
        s.sees = seen
        heard = False
        radius = 14.0 * P.noise                          # jauge BRUIT : portée d'écoute en mètres
        if not seen and not P.hidden and radius > 1.0 and dist < radius:
            heard = dist < radius * (1.0 if los(s.x, s.y + 1.7, s.z, P.x, P.y + P.eye, P.z) else 0.5)
        if seen:
            s.aware = min(1.0, s.aware + dt * (0.5 + 2.2 * (1 - dist / rng)))
            s.last = (P.x, P.z); s.lost = 0
        elif heard:
            s.aware = min(0.99, s.aware + dt * (0.5 + 1.5 * P.noise))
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
            s.stun = max(0.0, s.stun - dt)
            s.cool -= dt
            near = dist < 1.75 and abs(P.y - s.y) < 1.4
            if P.hidden:                                 # le joueur a disparu : on fouille
                s.state = 'investigate'; s.target = s.last; s.wait = 0; s.phase = 0
            elif s.stun > 0:                             # étourdi par une parade : sans défense
                pass
            elif s.phase == 1:                           # préparation de la frappe (annoncée)
                s.yaw = turn(s.yaw, math.degrees(math.atan2(dx, dz)), 300 * dt)
                s.pt -= dt
                if s.pt <= 0:
                    if dist < 2.1 and abs(P.y - s.y) < 1.5:
                        P.take_hit(14, s.x, s.z, s)
                    s.phase = 2 if s.stun <= 0 else 0
                    s.pt = 0.55
                    if s.stun > 0:
                        s.cool = 0.5
            elif s.phase == 2:                           # récupération
                s.pt -= dt
                if s.pt <= 0:
                    s.phase = 0
                    s.cool = 0.35 + rnd.uniform(0, 0.4)
            elif near:
                s.yaw = turn(s.yaw, math.degrees(math.atan2(dx, dz)), 600 * dt)
                if s.cool <= 0:
                    s.phase = 1
                    s.pt = 0.55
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
        s.lamp[0], s.lamp[1] = s.x, s.z
        if s.stun > 0:
            s.lantern.color = Color(0.3, 0.8, 1, 1); s.lantern.scale = 0.15
        elif s.phase == 1:
            k = 0.25 + 0.15 * math.sin(s.t * 40)
            s.lantern.color = Color(1, 0.25, 0.1, 1); s.lantern.scale = k
            s.blade.rotation_x = -50
        else:
            s.lantern.color = AMBER; s.lantern.scale = 0.15
            s.blade.rotation_x = 0 if s.phase == 0 else 25
        for e in s.eyes:
            e.color = s.lantern.color
        c_ = s.lantern.color
        s.lglow.color = Color(c_[0], c_[1], c_[2], 0.35)
        if s.aware > 0.05 or s.state == 'chase':         # icône de détection
            s.icon.enabled = True
            a = 1.0 if s.state == 'chase' else s.aware
            s.icon.color = Color(1, max(0.0, 1 - a), 0, 1)
            s.icon.scale = 0.25 + 0.3 * a
        else:
            s.icon.enabled = False
