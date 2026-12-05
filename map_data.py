import math
import settings as S
import level_loader


FALLBACK_MAP = [
    "1111111111111111",
    "1..............1",
    "1..3.......3...1",
    "1..3.......3...1",
    "1..3...33..3...1",
    "1......33......1",
    "1..............1",
    "1....3..2.3....1",
    "1....3....3....1",
    "1....3....3....1",
    "1..............1",
    "1..3333223333..1",
    "1..............1",
    "1......2...K...1",
    "1..............1",
    "11111111E1111111",
]


def parse_wpn_char(ch):
    return S.WEAPON_CELL_CHARS.get(ch)


def _new_enemy_state(eid, x, y):
    edef = next(e for e in S.ENEMIES if e['id'] == eid)
    return {
        'type': eid,
        'hp': edef['hp'],
        'x': x + 0.5,
        'y': y + 0.5,
        'alive': True,
        'cd': 0.0,
        'state': 'walk',
        'frame': 0,
        'frame_timer': 0.0,
        'attack_timer': 0.0,
        'death_timer': 0.0,
        'gone': False,
    }


class GameMap:
    def __init__(self, level_data=None):
        if level_data is None:
            self.source = [list(r) for r in FALLBACK_MAP]
            self.start_x = 2.5
            self.start_y = 2.5
            self.start_angle = 0.0
        else:
            self.source = [list(r) for r in level_data.rows]
            self.start_x = level_data.start_x
            self.start_y = level_data.start_y
            self.start_angle = level_data.start_angle

        self.w = len(self.source[0])
        self.h = len(self.source)
        self.doors = {}
        self.door_target = {}
        self.door_type = {}
        self.door_autoclose_timer = {}
        self.door_requires_key = {}
        self.keys_on_map = {}
        self.ammo_on_map = {}
        self.health_on_map = {}
        self.armor_on_map = {}
        self.weapons_on_map = {}
        self.enemies = {}
        self.treasures = {}
        self.keys_taken = set()
        self.score = 0
        self.level_done = False
        self._parse()

    def _parse(self):
        self.doors.clear()
        self.door_target.clear()
        self.door_type.clear()
        self.door_autoclose_timer.clear()
        self.door_requires_key.clear()
        self.keys_on_map.clear()
        self.ammo_on_map.clear()
        self.health_on_map.clear()
        self.armor_on_map.clear()
        self.weapons_on_map.clear()
        self.enemies.clear()
        self.treasures.clear()
        self.keys_taken = set()
        self.score = 0
        self.level_done = False

        for y, row in enumerate(self.source):
            for x, ch in enumerate(row):
                if ch in S.DOOR_CHARS:
                    dtype = S.DOOR_CHARS[ch]
                    self.doors[(x, y)] = 0.0
                    self.door_target[(x, y)] = 0.0
                    self.door_type[(x, y)] = dtype
                    self.door_autoclose_timer[(x, y)] = 0.0
                    # normal — без ключа; gold/silver — нужен свой ключ
                    if dtype == 'gold':
                        self.door_requires_key[(x, y)] = 'key_gold'
                    elif dtype == 'silver':
                        self.door_requires_key[(x, y)] = 'key_silver'
                    else:
                        self.door_requires_key[(x, y)] = None
                elif ch in S.KEY_CHARS:
                    self.keys_on_map[(x, y)] = S.KEY_CHARS[ch]
                elif ch in S.AMMO_CHARS:
                    self.ammo_on_map[(x, y)] = S.AMMO_CHARS[ch]
                elif ch == S.HEALTH_CHAR:
                    self.health_on_map[(x, y)] = S.HEALTH_PICKUP['heal']
                elif ch == S.ARMOR_CHAR:
                    self.armor_on_map[(x, y)] = S.ARMOR_PICKUP['armor']
                elif ch in S.ENEMY_CHARS:
                    eid = S.ENEMY_CHARS[ch]
                    self.enemies[(x, y)] = _new_enemy_state(eid, x, y)
                elif ch in S.TREASURE_CHARS:
                    self.treasures[(x, y)] = {
                        'type': S.TREASURE_CHARS[ch], 'taken': False,
                    }
                else:
                    wid = parse_wpn_char(ch)
                    if wid is not None:
                        self.weapons_on_map[(x, y)] = wid

    def reset(self):
        self._parse()

    def get_tile(self, x, y):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return 1
        ch = self.source[int(y)][int(x)]
        if ch == '.':
            return 0
        if ch in S.KEY_CHARS or ch in S.AMMO_CHARS or \
           ch == S.HEALTH_CHAR or ch == S.ARMOR_CHAR or \
           ch in S.ENEMY_CHARS or ch in S.TREASURE_CHARS or \
           ch in S.WEAPON_CELL_CHARS:
            return 0
        if ch in S.DOOR_CHARS:
            cell = (int(x), int(y))
            # exit — невидимый триггер, всегда проходим
            if self.door_type.get(cell) == 'exit':
                return 0
            return 2 if self.doors.get(cell, 0.0) < 0.5 else 0
        wi = S.wall_index_from_char(ch)
        if wi >= 0:
            return 1
        return int(ch) if ch.isdigit() else 1

    def is_door_cell(self, x, y):
        return (0 <= x < self.w and 0 <= y < self.h
                and self.source[y][x] in S.DOOR_CHARS)

    def update_doors(self, dt, speed, autoclose_time):
        for cell in self.doors:
            if self.door_type[cell] == 'exit':
                continue
            cur = self.doors[cell]
            tgt = self.door_target[cell]
            if cur < tgt:
                self.doors[cell] = min(tgt, cur + speed * dt)
            elif cur > tgt:
                self.doors[cell] = max(tgt, cur - speed * dt)

            if self.door_type[cell] == 'normal':
                if self.doors[cell] >= 0.99 and self.door_target[cell] == 1.0:
                    self.door_autoclose_timer[cell] += dt
                    if self.door_autoclose_timer[cell] >= autoclose_time:
                        self.door_target[cell] = 0.0
                        self.door_autoclose_timer[cell] = 0.0
                else:
                    self.door_autoclose_timer[cell] = 0.0

    def find_door_in_front(self, px, py, angle, reach):
        for step in (0.5, 1.0, 1.5):
            cx = int(px + math.cos(angle) * step)
            cy = int(py + math.sin(angle) * step)
            if self.is_door_cell(cx, cy):
                # exit — невидимый триггер, не ищем его как дверь
                if self.door_type.get((cx, cy)) == 'exit':
                    continue
                dx = cx + 0.5 - px
                dy = cy + 0.5 - py
                if math.hypot(dx, dy) <= reach:
                    return (cx, cy)
        return None

    def toggle_door(self, cell):
        if self.door_type.get(cell) == 'exit':
            return
        self.door_target[cell] = 0.0 if self.door_target[cell] > 0.5 else 1.0
        self.door_autoclose_timer[cell] = 0.0

    def try_pickup(self, px, py):
        events = []
        for cell in list(self.keys_on_map.keys()):
            if math.hypot(px - (cell[0] + 0.5), py - (cell[1] + 0.5)) < 0.5:
                kid = self.keys_on_map.pop(cell)
                self.keys_taken.add(kid)
                events.append(('key', kid))
        for cell in list(self.ammo_on_map.keys()):
            if math.hypot(px - (cell[0] + 0.5), py - (cell[1] + 0.5)) < 0.5:
                aid = self.ammo_on_map.pop(cell)
                events.append(('ammo', aid))
        for cell in list(self.health_on_map.keys()):
            if math.hypot(px - (cell[0] + 0.5), py - (cell[1] + 0.5)) < 0.5:
                amt = self.health_on_map.pop(cell)
                events.append(('health', amt))
        for cell in list(self.armor_on_map.keys()):
            if math.hypot(px - (cell[0] + 0.5), py - (cell[1] + 0.5)) < 0.5:
                amt = self.armor_on_map.pop(cell)
                events.append(('armor', amt))
        for cell in list(self.weapons_on_map.keys()):
            if math.hypot(px - (cell[0] + 0.5), py - (cell[1] + 0.5)) < 0.5:
                wid = self.weapons_on_map.pop(cell)
                events.append(('weapon', wid))
        for cell, t in list(self.treasures.items()):
            if not t['taken'] and \
               math.hypot(px - (cell[0] + 0.5), py - (cell[1] + 0.5)) < 0.6:
                t['taken'] = True
                tdef = next(x for x in S.TREASURES if x['id'] == t['type'])
                self.score += tdef['points']
                events.append(('treasure', t['type'], tdef['points']))
        return events

    def check_level_exit(self, px, py):
        if self.level_done:
            return False
        cx, cy = int(px), int(py)
        if (cx, cy) in self.door_type and self.door_type[(cx, cy)] == 'exit':
            self.level_done = True
            return True
        return False

    def update_enemies(self, dt, player):
        for cell, e in list(self.enemies.items()):
            if e.get('gone'):
                continue
            if e['state'] == 'death':
                e['death_timer'] += dt
                e['frame_timer'] += dt
                step = 1.0 / S.ENEMY_DEATH_FPS
                while e['frame_timer'] >= step:
                    e['frame_timer'] -= step
                    if e['frame'] < 7:
                        e['frame'] += 1
                if e['death_timer'] >= S.ENEMY_CORPSE_DUR:
                    e['gone'] = True
                    e['alive'] = False
                continue
            if not e['alive']:
                continue

            edef = next(x for x in S.ENEMIES if x['id'] == e['type'])
            dx = player.x - e['x']
            dy = player.y - e['y']
            dist = math.hypot(dx, dy)
            if dist < 0.001:
                continue

            if e['cd'] > 0:
                e['cd'] -= dt

            if e['state'] == 'attack':
                e['attack_timer'] += dt
                e['frame_timer'] += dt
                step = 1.0 / S.ENEMY_ATTACK_FPS
                while e['frame_timer'] >= step:
                    e['frame_timer'] -= step
                    if e['frame'] == 2:
                        e['frame'] = 3
                    else:
                        e['frame'] = 2
                if e['attack_timer'] >= S.ENEMY_ATTACK_DUR:
                    e['state'] = 'walk'
                    e['frame'] = 0
                    e['frame_timer'] = 0.0
                    e['attack_timer'] = 0.0
                continue

            e['frame_timer'] += dt
            step = 1.0 / S.ENEMY_WALK_FPS
            while e['frame_timer'] >= step:
                e['frame_timer'] -= step
                e['frame'] = 1 - e['frame']

            if dist > edef['range']:
                step_len = edef['speed'] * dt
                nx = e['x'] + dx / dist * step_len
                ny = e['y'] + dy / dist * step_len
                if self.get_tile(nx, e['y']) == 0:
                    e['x'] = nx
                if self.get_tile(e['x'], ny) == 0:
                    e['y'] = ny
            else:
                if e['cd'] <= 0:
                    e['cd'] = edef['cd']
                    e['state'] = 'attack'
                    e['frame'] = 2
                    e['frame_timer'] = 0.0
                    e['attack_timer'] = 0.0
                    player.take_damage(edef['dmg'])

    def hit_enemy_at(self, px, py, angle, range_, dmg):
        best = None
        best_dist = range_
        for cell, e in self.enemies.items():
            if not e['alive'] or e['state'] == 'death':
                continue
            dx = e['x'] - px
            dy = e['y'] - py
            dist = math.hypot(dx, dy)
            if dist > range_:
                continue
            ang = math.atan2(dy, dx)
            diff = abs((ang - angle + math.pi) % (2 * math.pi) - math.pi)
            if diff < math.atan2(0.5, max(0.5, dist)):
                if dist < best_dist:
                    best_dist = dist
                    best = e
        if best is not None:
            best['hp'] -= dmg
            if best['hp'] <= 0:
                best['state'] = 'death'
                best['frame'] = 4
                best['frame_timer'] = 0.0
                best['death_timer'] = 0.0
                best['alive'] = False
                return best['type']
            return 'hit'
        return None