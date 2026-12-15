# ----------------------------------------------------------------------------
# Combat furtif : tuer (clic gauche) / étrangler (E)
# ----------------------------------------------------------------------------
import math

from module.personnage import P, G
from module.garde import guards


class Steath:

    @staticmethod
    def melee():
        if P.cd > 0 or P.hidden:
            return
        P.cd = 0.55
        ry = math.radians(P.yaw)
        fx, fz = math.sin(ry), math.cos(ry)
        best, bd = None, 2.1
        for g in guards:
            if g.state in ('down', 'dead') or abs(g.y - P.y) > 1.6:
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

    @staticmethod
    def choke():
        if P.hidden:
            return
        best, bd = None, 1.9
        for g in guards:
            if g.state in ('down', 'dead', 'chase') or abs(g.y - P.y) > 1.6:
                continue
            d = math.hypot(g.x - P.x, g.z - P.z)
            if d < bd:
                best, bd = g, d
        if not best:
            return
        gy = math.radians(best.yaw)
        gx_, gz_ = best.x - P.x, best.z - P.z
        n = max(math.hypot(gx_, gz_), 0.01)
        # produit scalaire (regard du garde) . (joueur -> garde) : > 0 = le joueur est dans son dos
        if (math.sin(gy) * gx_ + math.cos(gy) * gz_) / n < 0.1:
            G.say('Trop visible : approche-toi par derrière.', 1.5)
            return
        best.fell(False); P.spared += 1
        G.say('Garde endormi.', 1.2)