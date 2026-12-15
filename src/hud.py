# ----------------------------------------------------------------------------
# HUD
# ----------------------------------------------------------------------------
class HUD : 

    def hud_bar(y, col, label):
        Text(label, position=(-0.86, y + 0.012), scale=0.7, color=CREAM)
        Entity(parent=camera.ui, model='quad', color=GOLD, scale=(0.306, 0.02),
            position=(-0.863, y - 0.01, 0.02), origin=(-0.5, 0))
        Entity(parent=camera.ui, model='quad', color=Color(0, 0, 0, 0.75), scale=(0.3, 0.014),
            position=(-0.86, y - 0.01, 0.01), origin=(-0.5, 0))
        return Entity(parent=camera.ui, model='quad', color=col, scale=(0.3, 0.014),
                    position=(-0.86, y - 0.01, 0), origin=(-0.5, 0))


    bar_hp = hud_bar(0.46, C(190, 40, 40), 'VIE')
    bar_mana = hud_bar(0.40, C(70, 150, 230), 'ESSENCE')
    bar_vis = hud_bar(0.34, C(230, 190, 90), 'VISIBILITE')
    Text('CHAPITRE III  -  LE DERNIER SAGE', position=(0.45, 0.47), scale=0.7, color=GOLD)
    Text('Échap : menu', position=(0.45, -0.46), scale=0.7, color=GOLD_D)
    txt_obj = Text('', position=(-0.86, 0.27), scale=0.85, color=AMBER)
    txt_msg = Text('', position=(0, -0.28), origin=(0, 0), scale=1.15, color=CREAM)
    txt_prompt = Text('', position=(0, -0.18), origin=(0, 0), scale=1.0, color=AMBER)
    Entity(parent=camera.ui, model='circle', scale=0.007, color=Color(1, 1, 1, 0.6))
    vision_ov = Entity(parent=camera.ui, model='quad', color=Color(0.1, 0.35, 0.6, 0.20),
                    scale=(2.2, 1.2), z=0.5, enabled=False)
    hurt_ov = Entity(parent=camera.ui, model='quad', color=Color(0.7, 0, 0, 0),
                    scale=(2.2, 1.2), z=0.4)
    blink_ov = Entity(parent=camera.ui, model='quad', color=Color(0.4, 0.8, 1, 0),
                    scale=(2.2, 1.2), z=0.4)
    hurt_a = 0.0
    blink_a = 0.0
    marker = Entity(model='sphere', scale=0.35, color=Color(0.4, 0.8, 1, 0.6), enabled=False)


    def say(text, dur=3.5):
        txt_msg.text = text
        G.msg_t = dur


    class Overlay:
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


    ov = Overlay()