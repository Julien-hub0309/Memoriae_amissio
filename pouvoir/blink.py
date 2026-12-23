# ----------------------------------------------------------------------------
# Pouvoirs : Clignement (clic droit) / Vision sombre (V)
# ----------------------------------------------------------------------------
from ursina import *

from map.sous_marin import Color, ht_at, ground_at, blocked
from module.personnage import P, G
from module.garde import guards

BLINK_RANGE = 13.0
BLINK_COST = 30.0


class Blink:
    marker = None

    @staticmethod
    def build():
        Blink.marker = Entity(model='sphere', scale=0.35, color=Color(0.4, 0.8, 1, 0.6), enabled=False)

    @staticmethod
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

    @staticmethod
    def do_blink():
        if P.hidden:
            return
        tg = Blink.blink_target()
        if tg is None or P.mana < BLINK_COST:
            G.say("Pas assez d'essence." if P.mana < BLINK_COST else 'Cible invalide.', 1.2)
            return
        P.mana -= BLINK_COST
        P.x, P.y, P.z = tg.x, tg.y, tg.z
        P.vy = 0
        P.cam_y = P.y
        P.fov_kick = 22
        G.blink_flash = 0.35

    @staticmethod
    def start_aim():
        P.aiming = not P.hidden

    @staticmethod
    def release_aim():
        if P.aiming:
            Blink.do_blink()
        Blink.cancel_aim()

    @staticmethod
    def cancel_aim():
        P.aiming = False
        if Blink.marker is not None:
            Blink.marker.enabled = False

    @staticmethod
    def set_vision(on):
        if P.vision == on:
            return
        P.vision = on                       # le voile bleu est géré par HUD.update
        for g in guards:
            g.halo.enabled = on

    @staticmethod
    def update(dt):
        """Vision sombre (maintien de V), régénération d'essence, aperçu du clignement."""
        Blink.set_vision(bool(held_keys['v'] and P.mana > 1))
        if P.vision:
            P.mana = max(0, P.mana - 14 * dt)
        else:
            P.mana = min(100, P.mana + 7 * dt)
        if P.aiming:
            tg = Blink.blink_target()
            Blink.marker.enabled = tg is not None
            if tg is not None:
                Blink.marker.position = (tg.x, tg.y + 0.3, tg.z)
