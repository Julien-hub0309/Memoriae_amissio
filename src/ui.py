# ----------------------------------------------------------------------------
# Boucle principale
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# Interface : menu principal / pause / options d'affichage
# ----------------------------------------------------------------------------
class Opt:
    fov = 90
    sens = 45


class UI : 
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


    def show_menu(m, state):
        for x in (main_m, opt_m, pause_m):
            x.enabled = False
        m.enabled = True
        G.state = state
        mouse.locked = False


    def start_game():
        main_m.enabled = False
        G.state = 'intro'
        G.page = 0
        ov.show(*INTRO[0])


    def pause_game():
        set_vision(False)
        P.aiming = False
        marker.enabled = False
        show_menu(pause_m, 'pause')


    def resume():
        pause_m.enabled = False
        G.state = 'play'
        mouse.locked = True


    _opt_from = ['menu']


    def open_options():
        _opt_from[0] = G.state
        refresh_opts()
        show_menu(opt_m, 'options')


    def close_options():
        if _opt_from[0] == 'pause':
            show_menu(pause_m, 'pause')
        else:
            show_menu(main_m, 'menu')


    def toggle_full():
        window.fullscreen = not window.fullscreen
        refresh_opts()


    def cycle_fov():
        Opt.fov = 70 if Opt.fov >= 110 else Opt.fov + 10
        refresh_opts()


    def cycle_sens():
        Opt.sens = 20 if Opt.sens >= 80 else Opt.sens + 10
        refresh_opts()


    def toggle_fps():
        window.fps_counter.enabled = not window.fps_counter.enabled
        refresh_opts()


    def refresh_opts():
        opt_b[0].text = 'Plein écran : ' + ('OUI' if window.fullscreen else 'NON')
        opt_b[1].text = f'Champ de vision : {Opt.fov}'
        opt_b[2].text = f'Sensibilité souris : {Opt.sens}'
        opt_b[3].text = 'Compteur FPS : ' + ('OUI' if window.fps_counter.enabled else 'NON')


    main_m, _ = make_menu('MEMORIAE AMISSIO',
                        [('Jouer', start_game), ('Options', open_options),
                        ('Quitter', application.quit)],
                        'Chapitre III  -  Le dernier sage')
    pause_m, _ = make_menu('PAUSE',
                        [('Reprendre', resume), ('Options', open_options),
                            ('Recommencer le chapitre', restart), ('Quitter', application.quit)])
    opt_m, opt_b = make_menu('OPTIONS D\'AFFICHAGE',
                            [('', toggle_full), ('', cycle_fov), ('', cycle_sens),
                            ('', toggle_fps), ('Retour', close_options)])
    refresh_opts()
    show_menu(main_m, 'menu')

    _last = {}


    def set_txt(ent, key, val):
        if _last.get(key) != val:
            _last[key] = val
            ent.text = val


    def player_update(dt):
        global hurt_a, blink_a
        # regard
        mv = mouse.velocity
        P.yaw += clamp(mv[0], -0.3, 0.3) * Opt.sens
        P.pitch = clamp(P.pitch - clamp(mv[1], -0.3, 0.3) * Opt.sens, -85, 85)
        # déplacement
        fwd = held_keys['w'] + held_keys['z'] - held_keys['s']
        side = held_keys['d'] - held_keys['a'] - held_keys['q']
        P.crouch = bool(held_keys['left control'] or held_keys['c'])
        P.sprint = bool(held_keys['left shift']) and not P.crouch and fwd > 0
        speed = 2.0 if P.crouch else (6.4 if P.sprint else 4.2)
        ry = math.radians(P.yaw)
        dx = math.sin(ry) * fwd + math.cos(ry) * side
        dz = math.cos(ry) * fwd - math.sin(ry) * side
        n = math.hypot(dx, dz)
        P.moving = n > 0
        if n:
            dx, dz = dx / n * speed * dt, dz / n * speed * dt
            if not blocked(P.x + dx, P.z, P.y):
                P.x += dx
            if not blocked(P.x, P.z + dz, P.y):
                P.z += dz
        # verticalité
        g = ground_at(P.x, P.z, P.y)
        if P.grounded and held_keys['space'] and not P.crouch:
            P.vy = 7.6
        P.vy -= 22 * dt
        P.y += P.vy * dt
        if P.y <= g and P.vy <= 0:
            P.y, P.vy, P.grounded = g, 0.0, True
        else:
            P.grounded = False
        P.eye += ((1.0 if P.crouch else 1.7) - P.eye) * min(1, 10 * dt)
        # visibilité (lumière x posture)
        stance = 0.55 if P.crouch else (1.25 if P.sprint else (1.0 if P.moving else 0.8))
        P.vis = clamp(light_at(P.x, P.z) * stance, 0.12, 1.25)
        # essence
        want_v = held_keys['v'] and P.mana > 1
        set_vision(bool(want_v))
        if P.vision:
            P.mana = max(0, P.mana - 14 * dt)
        else:
            P.mana = min(100, P.mana + 7 * dt)
        P.cd = max(0, P.cd - dt)
        # clignement : aperçu
        if P.aiming:
            tg = blink_target()
            marker.enabled = tg is not None
            if tg is not None:
                marker.position = (tg.x, tg.y + 0.3, tg.z)
        # caméra
        cam_pivot.position = (P.x, P.y + P.eye, P.z)
        cam_pivot.rotation_y = P.yaw
        camera.rotation_x = P.pitch
        P.fov_kick *= math.exp(-8 * dt)
        camera.fov = Opt.fov + P.fov_kick + (6 if P.sprint else 0)
        # souvenirs
        for e in mems[:]:
            e.y = 1.2 + 0.15 * math.sin(G.t * 2 + e.x)
            e.rotation_y += 80 * dt
            if math.hypot(e.x - P.x, e.z - P.z) < 1.4:
                mems.remove(e)
                destroy(e)
                say(MEM_TEXT[min(P.mem, 2)], 6)
                P.mem += 1
                if P.mem >= 3 and not G.door_open:
                    G.door_open = True
                    door.animate_y(WALL_H * 1.6, duration=1.5)
                    invoke(open_door_cell, delay=1.2)
        # mort
        if P.hp <= 0:
            die()
        # HUD
        bar_hp.scale_x = 0.3 * clamp(P.hp / 100, 0, 1)
        bar_mana.scale_x = 0.3 * clamp(P.mana / 100, 0, 1)
        bar_vis.scale_x = 0.3 * clamp(P.vis / 1.25, 0.02, 1)
        hurt_a = max(0, hurt_a - dt * 0.8)
        hurt_ov.color = Color(0.7, 0, 0, hurt_a)
        blink_a = max(0, blink_a - dt * 1.5)
        blink_ov.color = Color(0.4, 0.8, 1, blink_a)
        obj = (f"Souvenirs : {P.mem}/3" if not G.door_open
            else "La porte est ouverte : rejoins le Baron.")
        set_txt(txt_obj, 'obj', obj)
        G.msg_t -= dt
        if G.msg_t <= 0:
            set_txt(txt_msg, 'msg', '')
        # invites contextuelles
        prompt = ''
        for gd in guards:
            if gd.state not in ('down', 'dead') and math.hypot(gd.x - P.x, gd.z - P.z) < 2.1:
                prompt = '[E] Étrangler (dans le dos)     [Clic gauche] Tuer'
                break
        if G.door_open and math.hypot(P.x - bx, P.z - bz) < 3.6:
            prompt = '[F] Affronter le Baron'
        set_txt(txt_prompt, 'prompt', prompt)


    def update():
        dt = min(time.dt, 0.05)
        G.t += dt
        for f in fish:
            f.z += f.spd * dt
            if f.z > 21:
                f.z = 1
            elif f.z < 1:
                f.z = 21
        leviathan.z = (G.t * 0.8) % 40 - 10
        for i, s in enumerate(flick):
            k = 0.32 * (1 + 0.06 * math.sin(G.t * 7 + i))
            s.scale = (k, k, k)
        if G.state != 'play':
            return
        player_update(dt)
        for gd in guards:
            gd.update(dt)