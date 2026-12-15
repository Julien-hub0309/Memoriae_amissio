# ----------------------------------------------------------------------------
# Interface : menus (principal / pause / options), narration, fins, boucle de jeu
# ----------------------------------------------------------------------------
from ursina import *
import os, sys

from map.sous_marin import Color, C, GOLD, GOLD_D, CREAM, Marin, MEM_TEXT
from module.personnage import P, G
from module.garde import guards
from pouvoir.blink import Blink
from src.hud import HUD


class Opt:
    fov = 90
    sens = 45


class UI:
    main_m = pause_m = opt_m = None
    opt_b = []
    _opt_from = ['menu']

    INTRO = [
        ("MEMORIAE AMISSIO",
         "CHAPITRE III  -  LE DERNIER SAGE\n\n"
         "Novus Orbis. Un monde sans règle, sans justice,\n"
         "bâti sur l'océan de ceux qu'on a oubliés.\n"
         "Le Baron du Nouveau Monde règne depuis sa salle du trône.\n\n"
         "Trois souvenirs te séparent de sa porte.\n"
         "Sois une ombre. Ou sois une tempête.",
         "[ESPACE] continuer"),
        ("COMMANDES",
         "ZQSD / WASD : bouger      Souris : regarder\n"
         "Maj : courir (bruyant)      Ctrl ou C : s'accroupir      Espace : sauter\n"
         "Clic droit (maintenir puis relâcher) : CLIGNEMENT\n"
         "V (maintenir) : VISION SOMBRE, voit les gardes à travers les murs\n"
         "E : étrangler par derrière (non létal)      Clic gauche : tuer\n"
         "F : affronter le Baron\n\n"
         "Reste dans l'ombre et accroupi : les lampes te trahissent.\n"
         "Les caisses te cachent. Les corps découverts donnent l'alerte.",
         "[ESPACE] commencer"),
    ]

    # ------------------------------------------------------------------ menus
    @staticmethod
    def make_menu(title, items, sub=''):
        m = Entity(parent=camera.ui, enabled=False, z=-3)
        Entity(parent=m, model='quad', color=Color(0.02, 0.05, 0.06, 0.97), scale=(2.4, 1.3))
        Entity(parent=m, model='quad', color=GOLD, scale=(0.84, 0.86), y=-0.02, z=-0.01)
        Entity(parent=m, model='quad', color=C(10, 34, 38), scale=(0.82, 0.84), y=-0.02, z=-0.02)
        Text(title, parent=m, position=(0, 0.33, -0.05), origin=(0, 0), scale=1.7, color=GOLD)
        if sub:
            Text(sub, parent=m, position=(0, 0.26, -0.05), origin=(0, 0), scale=0.9, color=CREAM)
        btns = []
        for i, (label, fn) in enumerate(items):
            b = Button(parent=m, text=label, scale=(0.52, 0.065), position=(0, 0.14 - i * 0.09, -0.05),
                       color=C(30, 72, 76), highlight_color=C(205, 165, 78),
                       pressed_color=GOLD_D, text_color=CREAM)
            b.on_click = fn
            btns.append(b)
        return m, btns

    @staticmethod
    def show_menu(m, state):
        for x in (UI.main_m, UI.opt_m, UI.pause_m):
            x.enabled = False
        m.enabled = True
        G.state = state
        mouse.locked = False

    @staticmethod
    def start_game():
        UI.main_m.enabled = False
        G.state = 'intro'
        G.page = 0
        HUD.ov.show(*UI.INTRO[0])

    @staticmethod
    def next_intro():
        G.page += 1
        if G.page >= len(UI.INTRO):
            HUD.ov.hide()
            G.state = 'play'
            mouse.locked = True
        else:
            HUD.ov.show(*UI.INTRO[G.page])

    @staticmethod
    def pause_game():
        Blink.set_vision(False)
        Blink.cancel_aim()
        UI.show_menu(UI.pause_m, 'pause')

    @staticmethod
    def resume():
        UI.pause_m.enabled = False
        G.state = 'play'
        mouse.locked = True

    @staticmethod
    def open_options():
        UI._opt_from[0] = G.state
        UI.refresh_opts()
        UI.show_menu(UI.opt_m, 'options')

    @staticmethod
    def close_options():
        if UI._opt_from[0] == 'pause':
            UI.show_menu(UI.pause_m, 'pause')
        else:
            UI.show_menu(UI.main_m, 'menu')

    @staticmethod
    def toggle_full():
        window.fullscreen = not window.fullscreen
        UI.refresh_opts()

    @staticmethod
    def cycle_fov():
        Opt.fov = 70 if Opt.fov >= 110 else Opt.fov + 10
        UI.refresh_opts()

    @staticmethod
    def cycle_sens():
        Opt.sens = 20 if Opt.sens >= 80 else Opt.sens + 10
        UI.refresh_opts()

    @staticmethod
    def toggle_fps():
        window.fps_counter.enabled = not window.fps_counter.enabled
        UI.refresh_opts()

    @staticmethod
    def refresh_opts():
        b = UI.opt_b
        b[0].text = 'Plein écran : ' + ('OUI' if window.fullscreen else 'NON')
        b[1].text = f'Champ de vision : {Opt.fov}'
        b[2].text = f'Sensibilité souris : {Opt.sens}'
        b[3].text = 'Compteur FPS : ' + ('OUI' if window.fps_counter.enabled else 'NON')

    @staticmethod
    def restart():
        os.execv(sys.executable, [sys.executable] + sys.argv)

    @staticmethod
    def build():
        """Crée les menus et affiche le menu principal (après HUD.build)."""
        UI.main_m, _ = UI.make_menu('MEMORIAE AMISSIO',
                                    [('Jouer', UI.start_game), ('Options', UI.open_options),
                                     ('Quitter', application.quit)],
                                    'Chapitre III  -  Le dernier sage')
        UI.pause_m, _ = UI.make_menu('PAUSE',
                                     [('Reprendre', UI.resume), ('Options', UI.open_options),
                                      ('Recommencer le chapitre', UI.restart),
                                      ('Quitter', application.quit)])
        UI.opt_m, UI.opt_b = UI.make_menu("OPTIONS D'AFFICHAGE",
                                          [('', UI.toggle_full), ('', UI.cycle_fov),
                                           ('', UI.cycle_sens), ('', UI.toggle_fps),
                                           ('Retour', UI.close_options)])
        UI.refresh_opts()
        UI.show_menu(UI.main_m, 'menu')

    # ------------------------------------------------------------ fins / mort
    @staticmethod
    def rank():
        if P.kills == 0 and P.alerts == 0:
            return 'FANTÔME'
        if P.kills == 0:
            return 'OMBRE'
        return 'LAME DISCRÈTE' if P.kills <= 3 else 'TEMPÊTE'

    @staticmethod
    def ending(choice):
        bloody = P.kills >= 4
        if choice == 1:
            title = "VENGEANCE"
            if P.kills == 0:
                body = ("Ta lame trouve le Baron. Seul son sang a coulé.\n"
                        "La ville se tait, personne n'applaudit.\n"
                        "Tu as vengé tes morts avec une seule vie :\nc'est à la fois peu... et trop.")
            elif not bloody:
                body = ("Le Baron tombe. Quelques corps jalonnent ton chemin.\n"
                        "Ta main, elle, ne sait plus se reposer.\n"
                        "Le sage est mort ce soir. Reste la lame.")
            else:
                body = ("Derrière toi, un océan de cadavres et de sang.\n"
                        "Le Baron tombe, mais son monde sans règle demeure,\n"
                        "et la ville a déjà un nouveau maître : toi.")
        elif choice == 2:
            title = "REVANCHE"
            if P.kills == 0:
                body = ("Tu arraches sa couronne et exposes ses crimes\ndevant Novus Orbis entière.\n"
                        "Une pluie d'applaudissements s'abat sur la salle.\n"
                        "Un nouveau monde commence, sans une goutte de sang\nsur tes mains.")
            elif not bloody:
                body = ("Le Baron est destitué sous les acclamations.\n"
                        "Mais certains applaudissements sonnent faux :\n"
                        "ils savent ce que cachent tes manches.")
            else:
                body = ("La foule applaudit le Baron déchu... et son bourreau.\n"
                        "Les bravos couvrent mal le silence des gardes\nque tu as laissés derrière toi.\n"
                        "Un nouveau monde, bâti sur les mêmes cadavres.")
        else:
            title = "MEMORIAE AMISSIO"
            body = ("Tu tournes le dos au Baron.\n"
                    "Un à un, les souvenirs te quittent : le phare, l'enfant,\nle serment des Sages.\n"
                    "Le Baron règne encore, mais ni lui ni toi\nne savez plus pourquoi.\n"
                    "Tu as oublié. Et peut-être, enfin, tu respires.")
        body += (f"\n\nRang : {UI.rank()}\n"
                 f"Gardes tués : {P.kills}    épargnés : {P.spared}    alertes : {P.alerts}")
        HUD.ov.show(title, body, "[R] rejouer le chapitre      [Echap] quitter")
        G.state = 'end'
        mouse.locked = False
        Blink.set_vision(False)
        Blink.cancel_aim()

    @staticmethod
    def die():
        G.state = 'dead'
        mouse.locked = False
        Blink.set_vision(False)
        Blink.cancel_aim()
        HUD.ov.show("OUBLIÉ", "Le Baron n'aura même pas eu besoin de t'effacer.\n"
                    "Ton nom se perd dans l'océan.", "[R] recommencer      [Echap] quitter")

    # ------------------------------------------------------------ boucle de jeu
    @staticmethod
    def player_update(dt):
        P.update(dt, Opt.sens, Opt.fov)
        Blink.update(dt)
        for _ in range(Marin.update_memories(P.x, P.z, G.t, dt)):
            G.say(MEM_TEXT[min(P.mem, 2)], 6)
            P.mem += 1
            if P.mem >= 3 and not G.door_open:
                G.door_open = True
                Marin.open_door()
        if P.hp <= 0:
            UI.die()
            return
        HUD.update(dt)

    @staticmethod
    def update():
        dt = min(time.dt, 0.05)
        G.t += dt
        Marin.animate(dt, G.t)
        if G.state != 'play':
            return
        UI.player_update(dt)
        for gd in guards:
            gd.update(dt)