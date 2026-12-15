# ----------------------------------------------------------------------------
# HUD : barres, messages, invites, voiles d'écran, écran de texte (Overlay)
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import Color, C, GOLD, GOLD_D, CREAM, AMBER, BARON_POS
from module.personnage import P, G
from module.garde import guards


class Overlay:
    """Écran plein texte (intro, choix du Baron, fins, mort)."""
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
    _last = {}

    @staticmethod
    def hud_bar(y, col, label):
        Text(label, position=(-0.86, y + 0.012), scale=0.7, color=CREAM)
        Entity(parent=camera.ui, model='quad', color=GOLD, scale=(0.306, 0.02),
               position=(-0.863, y - 0.01, 0.02), origin=(-0.5, 0))
        Entity(parent=camera.ui, model='quad', color=Color(0, 0, 0, 0.75), scale=(0.3, 0.014),
               position=(-0.86, y - 0.01, 0.01), origin=(-0.5, 0))
        return Entity(parent=camera.ui, model='quad', color=col, scale=(0.3, 0.014),
                      position=(-0.86, y - 0.01, 0), origin=(-0.5, 0))

    @staticmethod
    def build():
        HUD.bar_hp = HUD.hud_bar(0.46, C(190, 40, 40), 'VIE')
        HUD.bar_mana = HUD.hud_bar(0.40, C(70, 150, 230), 'ESSENCE')
        HUD.bar_vis = HUD.hud_bar(0.34, C(230, 190, 90), 'VISIBILITE')
        Text('CHAPITRE III  -  LE DERNIER SAGE', position=(0.45, 0.47), scale=0.7, color=GOLD)
        Text('Échap : menu', position=(0.45, -0.46), scale=0.7, color=GOLD_D)
        HUD.txt_obj = Text('', position=(-0.86, 0.27), scale=0.85, color=AMBER)
        HUD.txt_msg = Text('', position=(0, -0.28), origin=(0, 0), scale=1.15, color=CREAM)
        HUD.txt_prompt = Text('', position=(0, -0.18), origin=(0, 0), scale=1.0, color=AMBER)
        Entity(parent=camera.ui, model='circle', scale=0.007, color=Color(1, 1, 1, 0.6))
        HUD.vision_ov = Entity(parent=camera.ui, model='quad', color=Color(0.1, 0.35, 0.6, 0.20),
                               scale=(2.2, 1.2), z=0.5, enabled=False)
        HUD.hurt_ov = Entity(parent=camera.ui, model='quad', color=Color(0.7, 0, 0, 0),
                             scale=(2.2, 1.2), z=0.4)
        HUD.blink_ov = Entity(parent=camera.ui, model='quad', color=Color(0.4, 0.8, 1, 0),
                              scale=(2.2, 1.2), z=0.4)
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
        if HUD.vision_ov.enabled != P.vision:
            HUD.vision_ov.enabled = P.vision
        G.hurt = max(0, G.hurt - dt * 0.8)
        HUD.hurt_ov.color = Color(0.7, 0, 0, G.hurt)
        G.blink_flash = max(0, G.blink_flash - dt * 1.5)
        HUD.blink_ov.color = Color(0.4, 0.8, 1, G.blink_flash)
        obj = (f"Souvenirs : {P.mem}/3" if not G.door_open
               else "La porte est ouverte : rejoins le Baron.")
        HUD.set_txt(HUD.txt_obj, 'obj', obj)
        G.msg_t -= dt
        HUD.set_txt(HUD.txt_msg, 'msg', G.msg_text if G.msg_t > 0 else '')
        prompt = ''
        for gd in guards:
            if gd.state not in ('down', 'dead') and math.hypot(gd.x - P.x, gd.z - P.z) < 2.1:
                prompt = '[E] Étrangler (dans le dos)     [Clic gauche] Tuer'
                break
        if G.door_open and math.hypot(P.x - BARON_POS[0], P.z - BARON_POS[1]) < 3.6:
            prompt = '[F] Affronter le Baron'
        HUD.set_txt(HUD.txt_prompt, 'prompt', prompt)