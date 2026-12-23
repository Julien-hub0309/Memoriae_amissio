# ----------------------------------------------------------------------------
# HUD : barres, messages, invites, voiles d'écran, écran de texte (Overlay)
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import Color, C, GOLD, GOLD_D, CREAM, AMBER, Marin
from module.personnage import P, G
from module.garde import guards


class Overlay:
    """Écran plein texte (intro, choix du Baron, fins, mort, fin de niveau)."""
    def __init__(s):
        s.bg = Entity(parent=camera.ui, model='quad', color=Color(0.02, 0.05, 0.06, 0.95),
                      scale=(2.4, 1.3), z=-1, enabled=False)
        s.title = Text('', position=(0, 0.33, -2), origin=(0, 0), scale=2.4, color=GOLD, enabled=False)
        s.body = Text('', position=(0, 0.02, -2), origin=(0, 0), scale=1.05, color=CREAM, enabled=False)
        s.foot = Text('', position=(0, -0.38, -2), origin=(0, 0), scale=1.0, color=AMBER, enabled=False)

    def show(s, title, body, foot=''):
        s.title.text, s.body.text, s.foot.text = title, body, foot
        for e in (s.bg, s.title, s.body, s.foot):
            e.enabled = True

    def hide(s):
        for e in (s.bg, s.title, s.body, s.foot):
            e.enabled = False


class HUD:
    ov = None
    root = None
    _last = {}

    @staticmethod
    def hud_bar(i, col, label):
        """Jauge n°i du bloc en haut à gauche : libellé puis barre filigranée d'or."""
        ytop = 0.455 - i * 0.058
        Text(label, parent=HUD.root, position=(-0.855, ytop), scale=0.62, color=C(190, 170, 120))
        Entity(parent=HUD.root, model='quad', color=GOLD_D, scale=(0.308, 0.019),
               position=(-0.864, ytop - 0.0345, 0.02), origin=(-0.5, 0))
        Entity(parent=HUD.root, model='quad', color=Color(0, 0.02, 0.03, 0.85), scale=(0.304, 0.015),
               position=(-0.862, ytop - 0.0345, 0.01), origin=(-0.5, 0))
        return Entity(parent=HUD.root, model='quad', color=col, scale=(0.30, 0.011),
                      position=(-0.860, ytop - 0.0345, 0), origin=(-0.5, 0))

    @staticmethod
    def build():
        HUD.root = Entity(parent=camera.ui)
        # plaque du bloc de jauges : cadre doré + fond sombre translucide
        Entity(parent=HUD.root, model='quad', color=Color(0.80, 0.65, 0.30, 0.55), scale=(0.372, 0.352),
               position=(-0.881, 0.497, 0.08), origin=(-0.5, 0.5))
        Entity(parent=HUD.root, model='quad', color=Color(0.0, 0.03, 0.04, 0.62), scale=(0.364, 0.344),
               position=(-0.877, 0.493, 0.07), origin=(-0.5, 0.5))
        HUD.bar_hp = HUD.hud_bar(0, C(200, 52, 48), 'VIE')
        HUD.bar_mana = HUD.hud_bar(1, C(84, 164, 236), 'ESSENCE')
        HUD.bar_vis = HUD.hud_bar(2, C(236, 196, 96), 'VISIBILITÉ')
        HUD.bar_noise = HUD.hud_bar(3, C(120, 200, 120), 'BRUIT')
        Text('MEMORIAE AMISSIO', parent=HUD.root, position=(0.40, 0.47), scale=0.75, color=GOLD)
        HUD.txt_lvl = Text('', parent=HUD.root, position=(0.40, 0.44), scale=0.65, color=CREAM)
        Text('Échap : menu', parent=HUD.root, position=(0.52, -0.465), scale=0.6, color=GOLD_D)
        HUD.txt_obj = Text('', parent=HUD.root, position=(-0.855, 0.205), scale=0.75, color=AMBER)
        HUD.txt_shadow = Text('', parent=HUD.root, position=(-0.855, 0.170), scale=0.7, color=C(120, 175, 225))
        HUD.txt_msg = Text('', parent=HUD.root, position=(0, -0.28), origin=(0, 0), scale=1.15, color=CREAM)
        HUD.txt_prompt = Text('', parent=HUD.root, position=(0, -0.18), origin=(0, 0), scale=1.0, color=AMBER)
        Entity(parent=HUD.root, model='circle', scale=0.006, color=Color(1, 1, 1, 0.55))
        HUD.vision_ov = Entity(parent=HUD.root, model='quad', color=Color(0.1, 0.35, 0.6, 0.20),
                               scale=(2.2, 1.2), z=0.5, enabled=False)
        HUD.hurt_ov = Entity(parent=HUD.root, model='quad', color=Color(0.7, 0, 0, 0),
                             scale=(2.2, 1.2), z=0.4)
        HUD.blink_ov = Entity(parent=HUD.root, model='quad', color=Color(0.4, 0.8, 1, 0),
                              scale=(2.2, 1.2), z=0.4)
        # cachette : on voit par une fente
        HUD.hid_top = Entity(parent=HUD.root, model='quad', color=Color(0, 0, 0, 0.92),
                             scale=(2.4, 0.42), y=0.3, z=0.3, enabled=False)
        HUD.hid_bot = Entity(parent=HUD.root, model='quad', color=Color(0, 0, 0, 0.92),
                             scale=(2.4, 0.42), y=-0.3, z=0.3, enabled=False)
        HUD.hid_tint = Entity(parent=HUD.root, model='quad', color=Color(0, 0, 0, 0.35),
                              scale=(2.4, 1.3), z=0.35, enabled=False)
        HUD.ov = Overlay()

    @staticmethod
    def set_txt(ent, key, val):
        if HUD._last.get(key) != val:
            HUD._last[key] = val
            ent.text = val

    @staticmethod
    def update(dt):
        HUD.bar_hp.scale_x = 0.3 * clamp(P.hp / 100, 0, 1)
        HUD.bar_mana.scale_x = 0.3 * clamp(P.mana / 100, 0, 1)
        HUD.bar_vis.scale_x = 0.3 * clamp(P.vis / 1.25, 0.02, 1)
        HUD.bar_noise.scale_x = 0.3 * clamp(P.noise, 0.01, 1)
        HUD.bar_noise.color = Color(0.35 + 0.65 * P.noise, 0.8 - 0.55 * P.noise, 0.3 - 0.2 * P.noise, 1)
        HUD.set_txt(HUD.txt_shadow, 'shadow',
                    "DANS L'OMBRE : invisible" if (P.vis < 0.05 and not P.hidden) else '')
        if HUD.vision_ov.enabled != P.vision:
            HUD.vision_ov.enabled = P.vision
        for e in (HUD.hid_top, HUD.hid_bot, HUD.hid_tint):
            if e.enabled != P.hidden:
                e.enabled = P.hidden
        G.hurt = max(0, G.hurt - dt * 0.8)
        HUD.hurt_ov.color = Color(0.7, 0, 0, G.hurt)
        G.blink_flash = max(0, G.blink_flash - dt * 1.5)
        HUD.blink_ov.color = Color(0.4, 0.8, 1, G.blink_flash)
        HUD.set_txt(HUD.txt_lvl, 'lvl', Marin.level['name'])
        total = Marin.mem_total
        if P.mem < total:
            obj = f"Souvenirs : {P.mem}/{total}"
        elif Marin.baron_pos:
            obj = "La porte est ouverte : rejoins le Baron."
        else:
            obj = "L'écoutille est ouverte : rejoins la sortie."
        HUD.set_txt(HUD.txt_obj, 'obj', obj)
        G.msg_t -= dt
        HUD.set_txt(HUD.txt_msg, 'msg', G.msg_text if G.msg_t > 0 else '')
        prompt = ''
        if P.hidden:
            prompt = 'CACHÉ  -  [F] sortir de la cachette'
        else:
            for gd in guards:
                if gd.state not in ('down', 'dead') and math.hypot(gd.x - P.x, gd.z - P.z) < 3.6 \
                        and abs(gd.y - P.y) < 1.6:
                    if gd.state == 'chase':
                        prompt = '[Clic] Frapper     [G] Parer : juste avant son coup = riposte mortelle'
                    elif math.hypot(gd.x - P.x, gd.z - P.z) < 2.1:
                        prompt = '[E] Étrangler (dans le dos)     [Clic] Tuer en silence'
                    break
            if not prompt and Marin.nearest_hide(P.x, P.z) is not None:
                prompt = '[F] Se cacher'
            if Marin.baron_pos and G.door_open and \
                    math.hypot(P.x - Marin.baron_pos[0], P.z - Marin.baron_pos[1]) < 3.6:
                prompt = '[F] Affronter le Baron'
        HUD.set_txt(HUD.txt_prompt, 'prompt', prompt)
