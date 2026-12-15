# ----------------------------------------------------------------------------
# Pouvoirs : Clignement (clic droit) / Vision sombre (V)
# ----------------------------------------------------------------------------
BLINK_RANGE = 13.0
BLINK_COST = 30.0

class Blink :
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