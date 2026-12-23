# ----------------------------------------------------------------------------
# Interface : menus (principal / niveaux / pause / options), niveaux, fins, boucle
# ----------------------------------------------------------------------------
from ursina import *
import math, os, sys

from map.sous_marin import Color, C, GOLD, GOLD_D, CREAM, Marin, LEVELS, floor_h, Rendu, DYN, light_at
from module.personnage import P, G
from module.garde import guards, Guard
from pouvoir.blink import Blink
from module.personnage import Bras
from module.combat_furtif import Combat
from src.hud import HUD


class Opt:
    fov = 90
    sens = 45


class UI:
    main_m = pause_m = opt_m = lvl_m = None
    opt_b = []
    pages = []
    _opt_from = ['menu']

    COMMANDS = ("COMMANDES",
                "ZQSD / WASD : bouger      Souris : regarder      Ctrl ou C : s'accroupir\n"
                "Maj : courir (très bruyant)      ESPACE : sauter, ou SE HISSER sur un rebord\n"
                "Clic droit (main gauche, tatouage) : CLIGNEMENT (maintenir, relâcher)\n"
                "V (maintenir) : VISION SOMBRE      F : se cacher / sortir de cachette\n"
                "Clic gauche (main droite, épée) : frapper, tuer en silence un garde non alerté\n"
                "G (maintenir) : PARER. Pile avant son coup = parade parfaite, puis riposte\n"
                "E : étrangler un garde dans le dos (non létal)\n\n"
                "Surveille la jauge BRUIT : courir, grimper, combattre s'entendent de loin.\n"
                "Dans l'ombre noire tu es invisible. Aucun garde ne couvre l'angle d'un autre.",
                "[ESPACE] commencer")

    # ------------------------------------------------------------------ menus
    @staticmethod
    def make_menu(title, items, sub='', dim=0.30):
        m = Entity(parent=camera.ui, enabled=False, z=-3)
        Entity(parent=m, model='quad', color=Color(0.0, 0.02, 0.03, dim), scale=(2.4, 1.3))
        ph = 0.30 + len(items) * 0.09                       # hauteur du panneau selon le nombre de boutons
        py = 0.42 - ph / 2
        Entity(parent=m, model='quad', color=Color(0.80, 0.65, 0.30, 0.90), scale=(0.86, ph + 0.02), y=py, z=-0.01)
        Entity(parent=m, model='quad', color=Color(0.01, 0.07, 0.09, 0.93), scale=(0.84, ph), y=py, z=-0.02)
        Entity(parent=m, model='quad', color=Color(0.80, 0.65, 0.30, 0.55), scale=(0.76, 0.004), y=0.295, z=-0.04)
        Entity(parent=m, model='quad', color=Color(0.80, 0.65, 0.30, 0.55), scale=(0.76, 0.004), y=0.215, z=-0.04)
        Entity(parent=m, model='quad', color=Color(0.80, 0.65, 0.30, 0.9), scale=0.016, rotation_z=45, y=0.255, x=-0.40, z=-0.05)
        Entity(parent=m, model='quad', color=Color(0.80, 0.65, 0.30, 0.9), scale=0.016, rotation_z=45, y=0.255, x=0.40, z=-0.05)
        Text(title, parent=m, position=(0, 0.345, -0.05), origin=(0, 0), scale=1.55, color=GOLD)
        if sub:
            Text(sub, parent=m, position=(0, 0.255, -0.05), origin=(0, 0), scale=0.85, color=CREAM)
        btns = []
        for i, (label, fn) in enumerate(items):
            b = Button(parent=m, text=label, scale=(0.62, 0.065), position=(0, 0.13 - i * 0.09, -0.05),
                       color=C(30, 78, 84), highlight_color=C(205, 165, 78),
                       pressed_color=GOLD_D, text_color=CREAM)
            b.on_click = fn
            btns.append(b)
        return m, btns

    @staticmethod
    def show_menu(m, state):
        for x in (UI.main_m, UI.opt_m, UI.pause_m, UI.lvl_m):
            x.enabled = False
        m.enabled = True
        G.state = state
        mouse.locked = False

    @staticmethod
    def hide_menus():
        for x in (UI.main_m, UI.opt_m, UI.pause_m, UI.lvl_m):
            x.enabled = False

    @staticmethod
    def show_levels():
        UI.show_menu(UI.lvl_m, 'levels')

    @staticmethod
    def back_main():
        UI.show_menu(UI.main_m, 'menu')

    @staticmethod
    def pause_game():
        Blink.set_vision(False)
        Blink.cancel_aim()
        P.block = False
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
        """Relance tout le jeu (retour au menu principal)."""
        os.execv(sys.executable, [sys.executable] + sys.argv)

    @staticmethod
    def retry_level():
        UI.load_level(G.level, retry=True)

    @staticmethod
    def build():
        """Crée les menus et affiche le menu principal (après HUD.build)."""
        UI.main_m, _ = UI.make_menu('MEMORIAE AMISSIO',
                                    [('Jouer (niveau I)', UI.start_game), ('Choisir un niveau', UI.show_levels),
                                     ('Options', UI.open_options), ('Quitter', application.quit)],
                                    'Le dernier sage', dim=0.18)
        UI.lvl_m, _ = UI.make_menu('NIVEAUX',
                                   [(lv['name'], (lambda i=i: UI.start_game(i))) for i, lv in enumerate(LEVELS)]
                                   + [('Retour', UI.back_main)], dim=0.18)
        UI.pause_m, _ = UI.make_menu('PAUSE',
                                     [('Reprendre', UI.resume), ('Options', UI.open_options),
                                      ('Recommencer le niveau', UI.retry_level),
                                      ('Quitter', application.quit)], dim=0.55)
        UI.opt_m, UI.opt_b = UI.make_menu("OPTIONS D'AFFICHAGE",
                                          [('', UI.toggle_full), ('', UI.cycle_fov),
                                           ('', UI.cycle_sens), ('', UI.toggle_fps),
                                           ('Retour', UI.close_options)], dim=0.35)
        UI.refresh_opts()
        UI.load_menu_scene()
        UI.show_menu(UI.main_m, 'menu')

    # ------------------------------------------------------------ scène de fond des menus
    @staticmethod
    def load_menu_scene():
        """Le niveau I (sans gardes) sert de décor vivant derrière les menus."""
        guards.clear()
        Marin.load(0)
        UI.menu_loaded = True

    @staticmethod
    def menu_bg():
        return G.state in ('menu', 'levels') or (G.state == 'options' and UI._opt_from[0] == 'menu')

    @staticmethod
    def menu_camera(t):
        """Travelling lent autour de la pyramide de grues."""
        cx, cz = 60.0, 16.0
        a = t * 0.11
        rad = 9.5 + 1.2 * math.sin(t * 0.07)
        x, z = cx + math.cos(a) * rad, cz + math.sin(a) * rad
        y = 4.6 + 0.5 * math.sin(t * 0.13)
        yaw = math.degrees(math.atan2(cx - x, cz - z))
        pitch = math.degrees(math.atan2(y - 2.4, rad))
        P.cam_pivot.position = (x, y, z)
        P.cam_pivot.rotation_y = yaw
        camera.rotation_x = pitch
        camera.fov = 78

    # ------------------------------------------------------------ niveaux
    @staticmethod
    def start_game(level=0):
        UI.hide_menus()
        HUD.ov.show("CHARGEMENT", "Novus Orbis émerge des profondeurs...", "")
        G.state = 'loading'
        try:
            application.base.graphicsEngine.renderFrame()      # affiche l'écran avant la construction
        except Exception:
            pass
        UI.load_level(level)

    @staticmethod
    def load_level(i, retry=False):
        """Détruit le niveau courant, construit le suivant, replace le joueur et les gardes."""
        guards.clear()
        P.vision = False
        P.aiming = False
        Blink.cancel_aim()
        G.level = i
        G.door_open = False
        G.hurt = G.blink_flash = 0.0
        G.msg_t = 0.0
        Marin.load(i)
        Guard.spawn_all()
        P.reset_level(retry)
        UI.hide_menus()
        if Bras.R is not None:
            Bras.R.enabled = Bras.L.enabled = True
        if retry:
            HUD.ov.hide()
            G.state = 'play'
            mouse.locked = True
            return
        UI.pages = list(Marin.level['intro'])
        if i == 0:
            UI.pages.append(UI.COMMANDS)
        G.page = 0
        G.state = 'intro'
        HUD.ov.show(*UI.pages[0])

    @staticmethod
    def next_intro():
        G.page += 1
        if G.page >= len(UI.pages):
            HUD.ov.hide()
            G.state = 'play'
            mouse.locked = True
        else:
            HUD.ov.show(*UI.pages[G.page])

    @staticmethod
    def level_complete():
        G.state = 'levelend'
        mouse.locked = False
        Blink.set_vision(False)
        Blink.cancel_aim()
        k0, s0, a0 = P.snap
        HUD.ov.show("NIVEAU TERMINÉ",
                    f"{Marin.level['name']}\n\n"
                    f"Gardes tués : {P.kills - k0}    épargnés : {P.spared - s0}    "
                    f"alertes : {P.alerts - a0}",
                    "[ESPACE] niveau suivant")

    @staticmethod
    def next_level():
        UI.load_level(G.level + 1)

    # ------------------------------------------------------------ cachettes
    @staticmethod
    def toggle_hide():
        if P.hidden:
            P.hidden = False
            P.x, P.z = P.hide_from
            P.y = floor_h(P.x, P.z)
            return
        spot = Marin.nearest_hide(P.x, P.z)
        if spot is None:
            return
        if any(g.state == 'chase' or g.sees for g in guards if g.state not in ('down', 'dead')):
            G.say("Impossible : on te voit !", 1.6)
            return
        P.hidden = True
        P.hide_from = (P.x, P.z)
        P.x, P.z = spot
        P.y = 0.0
        P.vy = 0.0
        P.aiming = False
        Blink.cancel_aim()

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
        HUD.ov.show(title, body, "[R] retour au menu      [Echap] quitter")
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
                    "Ton nom se perd dans l'océan.", "[R] recommencer le niveau      [Echap] quitter")

    # ------------------------------------------------------------ boucle de jeu
    @staticmethod
    def player_update(dt):
        P.update(dt, Opt.sens, Opt.fov)
        Combat.update(dt)
        Blink.update(dt)
        Bras.update(dt)
        texts = Marin.level['mem_text']
        for _ in range(Marin.update_memories(P.x, P.z, G.t, dt)):
            G.say(texts[min(P.mem, len(texts) - 1)], 6)
            P.mem += 1
        if P.mem >= Marin.mem_total and not G.door_open:
            G.door_open = True
            if Marin.door is not None:
                Marin.open_door()
            if Marin.exit_pos is not None:
                Marin.activate_exit()
                G.say("Les trois souvenirs sont à toi : l'écoutille s'ouvre.", 5)
        if Marin.exit_active and math.hypot(P.x - Marin.exit_pos[0], P.z - Marin.exit_pos[1]) < 1.8:
            UI.level_complete()
            return
        if P.hp <= 0:
            UI.die()
            return
        HUD.update(dt)

    @staticmethod
    def update():
        dt = min(time.dt, 0.05)
        G.t += dt
        Marin.animate(dt, G.t)
        bg = UI.menu_bg()
        if HUD.root.enabled != (G.state == 'play'):
            HUD.root.enabled = (G.state == 'play')
        if bg:
            if Bras.R.enabled:
                Bras.R.enabled = Bras.L.enabled = False
            UI.menu_camera(G.t)
        Rendu.update(G.t, vm_light=(0.7 if bg else min(1.0, 0.18 + light_at(P.x, P.z) * 0.9)), hurt=G.hurt,
                     vis_lights=Marin.vis_lights(),
                     guard_lights=[(l[0], 1.4, l[1], l[2], (1.0, 0.72, 0.38), 1.25) for l in DYN])
        if G.state != 'play':
            return
        UI.player_update(dt)
        for gd in guards:
            gd.update(dt)
