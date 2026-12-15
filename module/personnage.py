# ----------------------------------------------------------------------------
# Personnage : état du joueur (P) + état global de la partie (G)
# Dépend uniquement de map.sous_marin.
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import START, CS, blocked, ground_at, light_at


class G:
    """État global partagé (menus, messages, effets d'écran)."""
    state = 'menu'          # menu | options | pause | intro | play | choice | end | dead
    door_open = False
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


class P:
    x = y = z = 0.0
    vy = 0.0; yaw = 0.0; pitch = 0.0; eye = 1.7
    hp = 100.0; mana = 100.0
    grounded = True; crouch = False; sprint = False; moving = False
    vis = 0.3
    kills = 0; spared = 0; alerts = 0; mem = 0
    cd = 0.0; aiming = False; vision = False; fov_kick = 0.0
    cam_pivot = None

    @staticmethod
    def build():
        P.x, P.z = START[0] * CS, START[1] * CS
        P.cam_pivot = Entity()
        camera.parent = P.cam_pivot
        camera.position = Vec3(0, 0, 0)
        camera.rotation = Vec3(0, 0, 0)

    @staticmethod
    def update(dt, sens, fov):
        # regard
        mv = mouse.velocity
        P.yaw += clamp(mv[0], -0.3, 0.3) * sens
        P.pitch = clamp(P.pitch - clamp(mv[1], -0.3, 0.3) * sens, -85, 85)
        # déplacement (ZQSD et WASD)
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
        # visibilité = lumière x posture
        stance = 0.55 if P.crouch else (1.25 if P.sprint else (1.0 if P.moving else 0.8))
        P.vis = clamp(light_at(P.x, P.z) * stance, 0.12, 1.25)
        P.cd = max(0, P.cd - dt)
        # caméra
        P.cam_pivot.position = (P.x, P.y + P.eye, P.z)
        P.cam_pivot.rotation_y = P.yaw
        camera.rotation_x = P.pitch
        P.fov_kick *= math.exp(-8 * dt)
        camera.fov = fov + P.fov_kick + (6 if P.sprint else 0)