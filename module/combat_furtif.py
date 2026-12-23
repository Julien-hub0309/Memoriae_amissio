# ----------------------------------------------------------------------------
# Combat : épée (clic gauche), parade (G), étranglement furtif (E)
#
#   garde qui ne t'a pas repéré  -> coup d'épée = mise à mort silencieuse
#   garde en alerte              -> duel : 4 coups pour l'abattre (il frappe 14 PV, 1 coup sur 7 te tue)
#   PARADE PARFAITE (G au bon moment, < 0,3 s avant son coup) -> il est étourdi 1,5 s ;
#   un coup sur un garde étourdi est une riposte mortelle.
#   Tout combat est BRUYANT : la jauge de bruit grimpe et attire les autres gardes.
# ----------------------------------------------------------------------------
import math
from ursina import Entity, destroy

from map.sous_marin import Marin, AMBER
from module.personnage import P, G
from module.garde import guards

SWING_TIME = 0.45
HIT_TIME = 0.16         # instant de l'impact dans l'animation du coup
REACH = 2.2


class Combat:

    @staticmethod
    def attack():
        """Clic gauche : lance un coup d'épée."""
        if P.cd > 0 or P.hidden or P.block or P.mantle is not None or P.swing_t > 0:
            return
        P.cd = 0.6
        P.swing_t = 0.001
        P.swing_hit = False
        P.make_noise(0.55)

    @staticmethod
    def update(dt):
        if P.swing_t > 0:
            P.swing_t += dt
            if not P.swing_hit and P.swing_t >= HIT_TIME:
                P.swing_hit = True
                Combat._resolve()
            if P.swing_t >= SWING_TIME:
                P.swing_t = 0.0

    @staticmethod
    def spark(x, y, z, col=AMBER):
        e = Entity(parent=Marin.root, model='sphere', scale=0.2, position=(x, y, z), color=col)
        destroy(e, delay=0.12)

    @staticmethod
    def _resolve():
        ry = math.radians(P.yaw)
        fx, fz = math.sin(ry), math.cos(ry)
        best, bd = None, REACH
        for g in guards:
            if g.state in ('down', 'dead') or abs(g.y - P.y) > 1.6:
                continue
            dx, dz = g.x - P.x, g.z - P.z
            d = math.hypot(dx, dz)
            if d < bd and (dx * fx + dz * fz) / max(d, 0.01) > 0.3:
                best, bd = g, d
        if best is None:
            return
        Combat.spark(best.x, best.y + 1.2, best.z)
        if best.state != 'chase' and best.stun <= 0:      # il ne t'a pas vu : exécution silencieuse
            best.fell(True)
            P.kills += 1
            return
        riposte = best.stun > 0
        P.make_noise(1.0)                                 # le fracas de l'acier s'entend de loin
        if best.hit(1, P.x, P.z):
            P.kills += 1
            G.say('Riposte mortelle.' if riposte else 'Garde abattu.', 1.2)


class Steath:

    @staticmethod
    def melee():
        Combat.attack()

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
        best.fell(False)
        P.spared += 1
        G.say('Garde endormi.', 1.2)
