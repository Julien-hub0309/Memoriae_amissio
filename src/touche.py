# ----------------------------------------------------------------------------
# Entrées clavier / souris (routées selon l'état de la partie)
# ----------------------------------------------------------------------------
from ursina import *
import math

from map.sous_marin import BARON_POS
from module.personnage import P, G
from module.combat_furtif import Steath
from pouvoir.blink import Blink
from src.hud import HUD
from src.ui import UI


class Touche:

    @staticmethod
    def input(key):
        if G.state == 'menu':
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
        if G.state in ('dead', 'end'):
            if key == 'r':
                UI.restart()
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
            Steath.melee()
        elif key == 'e':
            Steath.choke()
        elif key == 'f':
            if G.door_open and math.hypot(P.x - BARON_POS[0], P.z - BARON_POS[1]) < 3.6:
                G.state = 'choice'
                mouse.locked = False
                HUD.ov.show("LE BARON DU NOUVEAU MONDE",
                            "Il se retourne lentement. Il ne te reconnaît pas.\n"
                            "Le dernier sage et celui qui l'a dépossédé de tout.\n\n"
                            "1  -  VENGEANCE : lui ôter la vie\n"
                            "2  -  REVANCHE : le destituer devant la ville\n"
                            "3  -  OUBLIER : tourner le dos et laisser la mémoire fuir",
                            "Quelle fin choisir ?")