# ----------------------------------------------------------------------------
# Entrées
# ----------------------------------------------------------------------------
class Touche : 

    def input(key):
        if G.state == 'menu':
            return
        if G.state == 'pause':
            if key == 'escape':
                resume()
            return
        if G.state == 'options':
            if key == 'escape':
                close_options()
            return
        if G.state == 'intro':
            if key in ('space', 'enter', 'left mouse down'):
                next_intro()
            return
        if G.state in ('dead', 'end'):
            if key == 'r':
                restart()
            if key == 'escape':
                application.quit()
            return
        if G.state == 'choice':
            if key in ('1', '2', '3'):
                ending(int(key))
            return
        if key == 'escape':
            pause_game()
        elif key == 'right mouse down':
            P.aiming = True
        elif key == 'right mouse up':
            if P.aiming:
                do_blink()
            P.aiming = False
            marker.enabled = False
        elif key == 'left mouse down':
            melee()
        elif key == 'e':
            choke()
        elif key == 'f':
            if G.door_open and math.hypot(P.x - bx, P.z - bz) < 3.6:
                G.state = 'choice'
                mouse.locked = False
                ov.show("LE BARON DU NOUVEAU MONDE",
                        "Il se retourne lentement. Il ne te reconnaît pas.\n"
                        "Le dernier sage et celui qui l'a dépossédé de tout.\n\n"
                        "1  -  VENGEANCE : lui ôter la vie\n"
                        "2  -  REVANCHE : le destituer devant la ville\n"
                        "3  -  OUBLIER : tourner le dos et laisser la mémoire fuir",
                        "Quelle fin choisir ?")
