# ----------------------------------------------------------------------------
# Entrées clavier / souris (routées selon l'état de la partie)
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import Marin
from module.personnage import P, G
from module.combat_furtif import Steath, Combat
from pouvoir.blink import Blink
from src.hud import HUD
from src.ui import UI


class Touche:

    @staticmethod
    def input(key):
        if G.state == 'menu':
            return
        if G.state == 'levels':
            if key == 'escape':
                UI.back_main()
            return
        if G.state == 'pause':
            if key == 'escape':
                UI.resume()
            return
        if G.state == 'options':
            if key == 'escape':
                UI.close_options()
            return
        if G.state == 'intro':
            if key in ('space', 'enter', 'left mouse down'):
                UI.next_intro()
            return
        if G.state == 'levelend':
            if key in ('space', 'enter'):
                UI.next_level()
            return
        if G.state in ('dead', 'end'):
            if key == 'r':
                UI.retry_level() if G.state == 'dead' else UI.restart()
            if key == 'escape':
                application.quit()
            return
        if G.state == 'choice':
            if key in ('1', '2', '3'):
                UI.ending(int(key))
            return
        # --- en jeu ---
        if key == 'escape':
            UI.pause_game()
        elif key == 'right mouse down':
            Blink.start_aim()
        elif key == 'right mouse up':
            Blink.release_aim()
        elif key == 'left mouse down':
            Combat.attack()
        elif key == 'g':
            if not P.hidden and P.mantle is None:
                P.block = True
                P.block_t = 0.0
        elif key == 'g up':
            P.block = False
        elif key == 'e':
            Steath.choke()
        elif key == 'f':
            if Marin.baron_pos and G.door_open and not P.hidden and \
                    math.hypot(P.x - Marin.baron_pos[0], P.z - Marin.baron_pos[1]) < 3.6:
                G.state = 'choice'
                mouse.locked = False
                HUD.ov.show("LE BARON DU NOUVEAU MONDE",
                            "Il se retourne lentement. Il ne te reconnaît pas.\n"
                            "Le dernier sage et celui qui l'a dépossédé de tout.\n\n"
                            "1  -  VENGEANCE : lui ôter la vie\n"
                            "2  -  REVANCHE : le destituer devant la ville\n"
                            "3  -  OUBLIER : tourner le dos et laisser la mémoire fuir",
                            "Quelle fin choisir ?")
            else:
                UI.toggle_hide()
