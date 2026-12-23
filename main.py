# ----------------------------------------------------------------------------
# MEMORIAE AMISSIO - "Le dernier sage"
#   python main.py                  jeu complet (menu principal)
#   python main.py --niveau 2       lance directement le niveau 2 (1 à 3)
#   python main.py --check          vérifie le placement des gardes (aucun recouvrement
#                                   de vision entre deux gardes) puis quitte
#
# Pile d'imports (sans cycle) :
#   map.sous_marin  <-  module.personnage  <-  module.garde
#       <-  module.combat_furtif / pouvoir.blink  <-  src.hud  <-  src.ui  <-  src.touche
# ----------------------------------------------------------------------------
import sys
from ursina import *

if '--check' in sys.argv:                       # outil de level design : pas de fenêtre
    from map.sous_marin import Marin
    sys.exit(0 if Marin.validate_all() == 0 else 1)

# 1) L'application Ursina doit exister AVANT de créer la moindre Entity.
app = Ursina(title='Memoriae Amissio', borderless=False, development_mode=False)

from map.sous_marin import C, Rendu
from module.personnage import P, Bras
from pouvoir.blink import Blink
from src.hud import HUD
from src.ui import Opt, UI
from src.touche import Touche

# 2) Réglages de fenêtre / caméra
window.color = C(4, 16, 20)
window.exit_button.visible = False
window.fps_counter.enabled = True
Rendu.init()                      # shaders : éclairage, brouillard, matériaux, particules, post-traitement
camera.fov = Opt.fov
camera.clip_plane_far = 90

# 3) Construction de l'interface (les niveaux se chargent à la demande : UI.load_level)
P.build()
Bras.build()
Blink.build()
HUD.build()
UI.build()

if '--niveau' in sys.argv:
    try:
        UI.start_game(max(0, int(sys.argv[sys.argv.index('--niveau') + 1]) - 1))
    except (ValueError, IndexError):
        pass


# 4) Ursina appelle input() et update() définies dans le module __main__
def input(key):
    Touche.input(key)


def update():
    UI.update()


app.run()
