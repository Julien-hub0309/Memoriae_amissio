# ----------------------------------------------------------------------------
# Personnage : état du joueur (P) + état global de la partie (G)
# Dépend uniquement de map.sous_marin.
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import Marin, CS, blocked, ground_at, light_at, floor_h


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


class P:
    x = y = z = 0.0
    vy = 0.0; yaw = 0.0; pitch = 0.0; eye = 1.7
    hp = 100.0; mana = 100.0
    grounded = True; crouch = False; sprint = False; moving = False
    vis = 0.3
    kills = 0; spared = 0; alerts = 0; mem = 0
    snap = (0, 0, 0)        # (tués, épargnés, alertes) au début du niveau
    cd = 0.0; aiming = False; vision = False; fov_kick = 0.0
    hidden = False; hide_from = (0.0, 0.0)
    cam_y = 0.0
    cam_pivot = None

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
        sc, sr = Marin.start
        P.x, P.z = sc * CS, sr * CS
        P.y = floor_h(P.x, P.z)
        P.cam_y = P.y
        P.yaw = float(Marin.level.get('yaw', 0)); P.pitch = 0.0
        P.grounded = True

    @staticmethod
    def update(dt, sens, fov):
        # regard
        mv = mouse.velocity
        P.yaw += clamp(mv[0], -0.3, 0.3) * sens
        P.pitch = clamp(P.pitch - clamp(mv[1], -0.3, 0.3) * sens, -85, 85)
        if P.hidden:                                       # caché : on observe, on ne bouge pas
            P.moving = P.sprint = P.crouch = False
            P.eye += (1.5 - P.eye) * min(1, 10 * dt)
            P.vis = 0.0
        else:
            fwd = held_keys['w'] + held_keys['z'] - held_keys['s']     # ZQSD et WASD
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
            # verticalité (marches, gradins, caisses, balcons)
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
        # caméra (lissage vertical : une marche ne secoue pas la vue)
        d = P.y - P.cam_y
        P.cam_y = P.y if abs(d) > 1.2 else P.cam_y + d * min(1, 16 * dt)
        P.cam_pivot.position = (P.x, P.cam_y + P.eye, P.z)
        P.cam_pivot.rotation_y = P.yaw
        camera.rotation_x = P.pitch
        P.fov_kick *= math.exp(-8 * dt)
        camera.fov = fov + P.fov_kick + (6 if P.sprint else 0)