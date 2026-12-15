# ----------------------------------------------------------------------------
# MEMORIAE AMISSIO - Chapitre III : "Le dernier sage"
# Point d'entrée :  python main.py
#
# Pile d'imports (sans cycle) :
#   map.sous_marin  <-  module.personnage  <-  module.garde
#       <-  module.combat_furtif / pouvoir.blink  <-  src.hud  <-  src.ui  <-  src.touche
# ----------------------------------------------------------------------------
from ursina import *

# 1) L'application Ursina doit exister AVANT de créer la moindre Entity.
app = Ursina(title='Memoriae Amissio - Chapitre III', borderless=False, development_mode=False)

from map.sous_marin import C, Marin
from module.personnage import P
from module.garde import Guard
from pouvoir.blink import Blink
from src.hud import HUD
from src.ui import Opt, UI
from src.touche import Touche

# 2) Réglages de fenêtre / caméra
window.color = C(4, 16, 20)
window.exit_button.visible = False
window.fps_counter.enabled = True
try:
    scene.fog_color = C(4, 16, 20)
    scene.fog_density = (10, 55)
except Exception:
    pass
camera.fov = Opt.fov
camera.clip_plane_far = 70

# 3) Construction du monde (ordre : décor -> joueur -> pouvoirs -> gardes -> HUD -> menus)
Marin.build()
P.build()
Blink.build()
Guard.spawn_all()
HUD.build()
UI.build()


# 4) Ursina appelle input() et update() définies dans le module __main__
def input(key):
    Touche.input(key)


def update():
    UI.update()


app.run()