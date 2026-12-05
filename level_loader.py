import os
import settings as S


MAX_LEVELS = 32
MAX_W = 64
MAX_H = 64

VALID_CHARS = set('.')
VALID_CHARS.update(S.WALL_CHARS)
VALID_CHARS.update(S.DOOR_CHARS.keys())
VALID_CHARS.update(S.KEY_CHARS.keys())
VALID_CHARS.update(S.AMMO_CHARS.keys())
VALID_CHARS.update(S.ENEMY_CHARS.keys())
VALID_CHARS.update(S.TREASURE_CHARS.keys())
VALID_CHARS.update(S.WEAPON_CELL_CHARS.keys())
VALID_CHARS.add('P')
VALID_CHARS.add(S.HEALTH_CHAR)
VALID_CHARS.add(S.ARMOR_CHAR)


def levels_dir():
    p = os.path.join(S.BASE_DIR, "levels")
    if not os.path.exists(p):
        os.makedirs(p)
    return p


def level_path(index):
    return os.path.join(levels_dir(), f"level{index}.txt")


def find_level_count():
    count = 0
    for i in range(1, MAX_LEVELS + 1):
        if os.path.exists(level_path(i)):
            count += 1
        else:
            break
    return count


class LevelData:
    def __init__(self, rows, start_x, start_y, start_angle=0.0, source_index=1):
        self.rows = rows
        self.w = len(rows[0])
        self.h = len(rows)
        self.start_x = start_x
        self.start_y = start_y
        self.start_angle = start_angle
        self.source_index = source_index


def parse_level(text, index=1):
    lines = [ln.rstrip("\n\r") for ln in text.splitlines()]
    lines = [ln for ln in lines if ln.strip() != ""]
    if not lines:
        raise ValueError("Пустой уровень")

    if len(lines) > MAX_H:
        raise ValueError(f"Уровень слишком высокий: {len(lines)} > {MAX_H}")

    w = max(len(ln) for ln in lines)
    if w > MAX_W:
        raise ValueError(f"Уровень слишком широкий: {w} > {MAX_W}")

    rows = [ln.ljust(w, '.') for ln in lines]

    sx = sy = None
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in VALID_CHARS:
                rows[y] = rows[y][:x] + '.' + rows[y][x + 1:]
            if ch == 'P':
                sx, sy = x + 0.5, y + 0.5
                rows[y] = rows[y][:x] + '.' + rows[y][x + 1:]

    if sx is None:
        placed = False
        for y in range(len(rows)):
            for x in range(len(rows[0])):
                if rows[y][x] == '.':
                    sx, sy = x + 0.5, y + 0.5
                    placed = True
                    break
            if placed:
                break
        if not placed:
            sx, sy = 1.5, 1.5

    return LevelData(rows, sx, sy, 0.0, index)


def load_level(index):
    path = level_path(index)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return parse_level(f.read(), index)


def save_level(index, rows):
    path = level_path(index)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(rows))
    return path


def make_default_level(index=1):
    base = [
        "1111111111",
        "1........1",
        "1..3.....1",
        "1..3.....1",
        "1........1",
        "1....2...1",
        "1........1",
        "1......K.1",
        "1........1",
        "1111E11111",
    ]
    rows = []
    for r_i, row in enumerate(base):
        if r_i == 1:
            row = "1P.......1"
        rows.append(row)
    path = level_path(index)
    if not os.path.exists(path):
        save_level(index, rows)