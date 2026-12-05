import math
import settings as S


class Player:
    def __init__(self):
        self.x = S.PLAYER_START_X
        self.y = S.PLAYER_START_Y
        self.angle = S.PLAYER_START_ANGLE
        self.bob_phase = 0.0
        self.bob_amount = 0.0
        self.hp = 100
        self.max_hp = 100
        self.armor = 0
        self.max_armor = 100
        self.score = 0
        self.weapons = set()
        self.current_weapon = None
        self.ammo = {aid: 0 for aid in S.AMMO_IDS}
        self.keys = set()
        # экран смерти
        self.dead = False
        self.death_timer = 0.0

    def set_start(self, x, y, angle=0.0):
        self.x = x
        self.y = y
        self.angle = angle
        self.bob_phase = 0.0
        self.bob_amount = 0.0
        self.dead = False
        self.death_timer = 0.0

    def reset(self):
        self.set_start(S.PLAYER_START_X, S.PLAYER_START_Y, S.PLAYER_START_ANGLE)
        self.hp = self.max_hp
        self.armor = 0
        self.score = 0
        self.weapons = set()
        self.current_weapon = None
        self.ammo = {aid: 0 for aid in S.AMMO_IDS}
        self.keys = set()
        self.dead = False
        self.death_timer = 0.0

    def try_move(self, nx, ny, game_map):
        moved = False
        if game_map.get_tile(nx, self.y) == 0:
            self.x = nx
            moved = True
        if game_map.get_tile(self.x, ny) == 0:
            self.y = ny
            moved = True
        return moved

    def move_forward(self, amount, game_map):
        if self.dead:
            return False
        return self.try_move(
            self.x + math.cos(self.angle) * amount,
            self.y + math.sin(self.angle) * amount,
            game_map,
        )

    def move_strafe(self, amount, game_map):
        if self.dead:
            return False
        return self.try_move(
            self.x - math.sin(self.angle) * amount,
            self.y + math.cos(self.angle) * amount,
            game_map,
        )

    def rotate(self, amount):
        if self.dead:
            return
        self.angle += amount

    def update_bob(self, dt, is_moving):
        if self.dead:
            self.bob_amount = 0.0
            return
        target = 1.0 if is_moving else 0.0
        self.bob_amount += (target - self.bob_amount) * min(1.0, dt * 8.0)
        if self.bob_amount > 0.01:
            self.bob_phase += dt * S.BOB_FREQ

    def get_bob_offset(self):
        if self.bob_amount < 0.01:
            return 0
        return int(math.sin(self.bob_phase) * S.BOB_AMP * self.bob_amount)

    # ==== Инвентарь ====
    def give_weapon(self, wid):
        self.weapons.add(wid)
        if self.current_weapon is None:
            self.current_weapon = wid

    def give_ammo(self, aid, amount):
        self.ammo[aid] = min(S.AMMO_MAX, self.ammo.get(aid, 0) + amount)

    def give_key(self, kid):
        self.keys.add(kid)

    def heal(self, amount):
        if self.dead:
            return 0
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def give_armor(self, amount):
        if self.dead:
            return 0
        before = self.armor
        self.armor = min(self.max_armor, self.armor + amount)
        return self.armor - before

    def take_damage(self, amount):
        """Урон сначала съедает броню (50%), потом HP."""
        if self.dead:
            return
        absorbed = min(self.armor, amount // 2)
        self.armor -= absorbed
        rest = amount - absorbed
        self.hp -= rest
        if self.hp < 0:
            self.hp = 0
        if self.hp <= 0 and not self.dead:
            self.dead = True
            self.death_timer = 0.0

    def switch_weapon(self, direction):
        if not self.weapons:
            return
        order = [w for w in S.WEAPON_IDS if w in self.weapons]
        if not order:
            return
        try:
            idx = order.index(self.current_weapon)
        except ValueError:
            idx = 0
        idx = (idx + direction) % len(order)
        self.current_weapon = order[idx]

    def current_weapon_def(self):
        if self.current_weapon is None:
            return None
        return next((w for w in S.WEAPONS if w['id'] == self.current_weapon), None)

    def can_shoot(self):
        if self.dead:
            return False
        w = self.current_weapon_def()
        if w is None:
            return False
        if w['type'] == 'melee':
            return True
        ammo_id = w['ammo']
        return self.ammo.get(ammo_id, 0) > 0

    def consume_ammo(self):
        w = self.current_weapon_def()
        if w is None or w['type'] == 'melee':
            return
        aid = w['ammo']
        if self.ammo.get(aid, 0) > 0:
            self.ammo[aid] -= 1