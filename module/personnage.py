# ----------------------------------------------------------------------------
# Personnage : Joueur principaux
# ----------------------------------------------------------------------------
class P:
    x = y = z = 0.0
    vy = 0.0; yaw = 0.0; pitch = 0.0; eye = 1.7
    hp = 100.0; mana = 100.0
    grounded = True; crouch = False; sprint = False; moving = False
    vis = 0.3
    kills = 0; spared = 0; alerts = 0; mem = 0
    cd = 0.0; aiming = False; vision = False; fov_kick = 0.0