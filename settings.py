import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ATLAS_WALLS_FILE   = "atlas_walls.png"
ATLAS_DOORS_FILE   = "atlas_doors.png"
ATLAS_PICKUPS_FILE = "atlas_pickups.png"
ATLAS_ENEMIES_FILE = "atlas_enemies.png"
ATLAS_DECOR_FILE   = "atlas_decor.png"

ATLAS_WALLS_CANDIDATES   = [os.path.join(BASE_DIR, ATLAS_WALLS_FILE),
                             os.path.join(BASE_DIR, "textures", ATLAS_WALLS_FILE)]
ATLAS_DOORS_CANDIDATES   = [os.path.join(BASE_DIR, ATLAS_DOORS_FILE),
                             os.path.join(BASE_DIR, "textures", ATLAS_DOORS_FILE)]
ATLAS_PICKUPS_CANDIDATES = [os.path.join(BASE_DIR, ATLAS_PICKUPS_FILE),
                             os.path.join(BASE_DIR, "textures", ATLAS_PICKUPS_FILE)]
ATLAS_ENEMIES_CANDIDATES = [os.path.join(BASE_DIR, ATLAS_ENEMIES_FILE),
                             os.path.join(BASE_DIR, "textures", ATLAS_ENEMIES_FILE)]
ATLAS_DECOR_CANDIDATES   = [os.path.join(BASE_DIR, ATLAS_DECOR_FILE),
                             os.path.join(BASE_DIR, "textures", ATLAS_DECOR_FILE)]

ATLAS_COLS = 8
ATLAS_ROWS = 8
ATLAS_PADDING = 2
ATLAS_SPACING = 2
TEX_SIZE = 64
PICKUP_SIZE = 64
ENEMY_FRAME_SIZE = 64
DECOR_SIZE = 64
DEBUG_ATLAS = True

# Индексы ячеек
IDX_DOOR_NORMAL = (0, 0)
IDX_DOOR_GOLD   = (1, 0)
IDX_DOOR_SILVER = (2, 0)
IDX_DOOR_BRONZE = (3, 0)

IDX_KEY_GOLD    = (0, 0)
IDX_KEY_SILVER  = (1, 0)
IDX_KEY_BRONZE  = (2, 0)
IDX_HEALTH      = (3, 0)
IDX_ARMOR       = (4, 0)

IDX_AMMO = {
    'pistol':  (0, 1),
    'shotgun': (1, 1),
    'rifle':   (2, 1),
    'smg':     (3, 1),
    'arrow':   (4, 1),
}
IDX_WEAPON = {
    'fist':    (0, 2),
    'knife':   (1, 2),
    'axe':     (2, 2),
    'pistol':  (3, 2),
    'shotgun': (4, 2),
    'rifle':   (5, 2),
    'smg':     (6, 2),
    'bow':     (7, 2),
}
IDX_TREASURE = {
    'coin':     (0, 3),
    'gem':      (1, 3),
    'ring':     (2, 3),
    'cup':      (3, 3),
    'crown':    (4, 3),
    'chest':    (5, 3),
    'statue':   (6, 3),
    'artifact': (7, 3),
}

# Экран
RENDER_W, RENDER_H = 480, 320
FPS = 60
NUM_RAYS = 120

# Игрок
PLAYER_START_X = 2.5
PLAYER_START_Y = 2.5
PLAYER_START_ANGLE = 0.0
FOV = 3.141592653589793 / 3
MOVE_SPEED = 2.5
ROT_SPEED = 2.2

BOB_FREQ = 9.0
BOB_AMP  = 3.0

DOOR_SPEED = 1.6
DOOR_REACH = 1.6
DOOR_AUTOCLOSE_TIME = 5.0

SHOT_COOLDOWN = 0.35
SHOT_RECOIL = 6

# UI
JOY_RADIUS = 65
JOY_KNOB = 24
FIRE_BTN_RADIUS = 34

# Уровни
MAX_LEVELS = 32
MAX_LEVEL_W = 64
MAX_LEVEL_H = 64

# Градиенты
DEFAULT_GRADIENT = {
    'ceiling_top':    (18, 18, 40),
    'ceiling_bottom': (60, 60, 90),
    'floor_top':      (70, 60, 50),
    'floor_bottom':   (25, 20, 15),
}
LEVEL_GRADIENTS = {
    1: DEFAULT_GRADIENT,
    2: {'ceiling_top': (20, 10, 40), 'ceiling_bottom': (80, 30, 120),
        'floor_top': (40, 20, 60), 'floor_bottom': (15, 5, 25)},
    3: {'ceiling_top': (10, 30, 20), 'ceiling_bottom': (50, 120, 70),
        'floor_top': (30, 50, 30), 'floor_bottom': (10, 20, 10)},
}

def get_level_gradient(level_index):
    return LEVEL_GRADIENTS.get(level_index, DEFAULT_GRADIENT)

# Символы карты
DOOR_CHARS = {'2': 'normal', 'G': 'gold', 'S': 'silver', 'B': 'bronze'}
KEY_CHARS  = {'M': 'key_gold', 'N': 'key_silver', 'O': 'key_bronze'}
EXIT_TRIGGER_CHAR = 'E'

WEAPONS = [
    {'id': 'fist',    'name': 'Кулак',    'type': 'melee',  'dmg': 5,  'range': 1.2, 'cd': 0.4, 'ammo': None},
    {'id': 'knife',   'name': 'Нож',      'type': 'melee',  'dmg': 15, 'range': 1.4, 'cd': 0.5, 'ammo': None},
    {'id': 'axe',     'name': 'Топор',    'type': 'melee',  'dmg': 25, 'range': 1.6, 'cd': 0.8, 'ammo': None},
    {'id': 'pistol',  'name': 'Пистолет', 'type': 'ranged', 'dmg': 12, 'range': 12.0, 'cd': 0.35, 'ammo': 'pistol'},
    {'id': 'shotgun', 'name': 'Дробовик', 'type': 'ranged', 'dmg': 30, 'range': 8.0,  'cd': 0.9,  'ammo': 'shotgun'},
    {'id': 'rifle',   'name': 'Винтовка', 'type': 'ranged', 'dmg': 20, 'range': 20.0, 'cd': 0.6,  'ammo': 'rifle'},
    {'id': 'smg',     'name': 'ПП',       'type': 'ranged', 'dmg': 8,  'range': 10.0, 'cd': 0.12, 'ammo': 'smg'},
    {'id': 'bow',     'name': 'Лук',      'type': 'ranged', 'dmg': 18, 'range': 15.0, 'cd': 0.7,  'ammo': 'arrow'},
]
WEAPON_IDS = [w['id'] for w in WEAPONS]
WEAPON_CELL_CHARS = {'!': 'fist', '$': 'knife', '%': 'axe', '&': 'pistol',
                     '(': 'shotgun', ')': 'rifle', '[': 'smg', ']': 'bow'}
WEAPON_BY_CHAR = {v: k for k, v in WEAPON_CELL_CHARS.items()}

AMMO_IDS = ['pistol', 'shotgun', 'rifle', 'smg', 'arrow']
AMMO_CHARS = {'p': 'pistol', 'g': 'shotgun', 'r': 'rifle', 's': 'smg', 'o': 'arrow'}
AMMO_MAX = 999

ENEMIES = [
    {'id': 'rat',     'name': 'Крыса',   'hp': 10,  'dmg': 3,  'speed': 1.4, 'range': 0.8, 'cd': 0.8, 'detect': 5.0, 'lose': 8.0},
    {'id': 'slime',   'name': 'Слизь',   'hp': 20,  'dmg': 5,  'speed': 0.8, 'range': 0.9, 'cd': 1.0, 'detect': 4.0, 'lose': 6.0},
    {'id': 'skeleton','name': 'Скелет',  'hp': 30,  'dmg': 8,  'speed': 1.2, 'range': 1.0, 'cd': 1.1, 'detect': 6.0, 'lose': 9.0},
    {'id': 'zombie',  'name': 'Зомби',   'hp': 50,  'dmg': 10, 'speed': 0.6, 'range': 1.0, 'cd': 1.3, 'detect': 4.0, 'lose': 6.0},
    {'id': 'ghost',   'name': 'Призрак', 'hp': 25,  'dmg': 12, 'speed': 1.6, 'range': 1.2, 'cd': 1.2, 'detect': 7.0, 'lose': 10.0},
    {'id': 'orc',     'name': 'Орк',     'hp': 70,  'dmg': 18, 'speed': 0.9, 'range': 1.1, 'cd': 1.4, 'detect': 6.0, 'lose': 9.0},
    {'id': 'demon',   'name': 'Демон',   'hp': 90,  'dmg': 22, 'speed': 1.1, 'range': 1.4, 'cd': 1.5, 'detect': 8.0, 'lose': 12.0},
    {'id': 'boss',    'name': 'Босс',    'hp': 200, 'dmg': 35, 'speed': 0.7, 'range': 1.6, 'cd': 1.8, 'detect': 10.0,'lose': 15.0},
]
ENEMY_IDS = [e['id'] for e in ENEMIES]
ENEMY_CHARS = {'q': 'rat', 'w': 'slime', 'e': 'skeleton', 'y': 'zombie',
               'u': 'ghost', 'i': 'orc', 't': 'demon', 'a': 'boss'}

TREASURES = [
    {'id': 'coin',    'name': 'Монета',   'points': 10},
    {'id': 'gem',     'name': 'Самоцвет', 'points': 50},
    {'id': 'ring',    'name': 'Кольцо',   'points': 100},
    {'id': 'cup',     'name': 'Кубок',    'points': 200},
    {'id': 'crown',   'name': 'Корона',   'points': 500},
    {'id': 'chest',   'name': 'Сундук',   'points': 1000},
    {'id': 'statue',  'name': 'Статуя',   'points': 2000},
    {'id': 'artifact','name': 'Артефакт', 'points': 5000},
]
TREASURE_IDS = [t['id'] for t in TREASURES]
TREASURE_CHARS = {'c': 'coin', 'v': 'gem', 'b': 'ring', 'n': 'cup',
                  'x': 'crown', 'z': 'chest', 'j': 'statue', 'h': 'artifact'}

HEALTH_PICKUP = {'id': 'medkit', 'heal': 30}
ARMOR_PICKUP  = {'id': 'armor',  'armor': 25}
HEALTH_CHAR = 'H'
ARMOR_CHAR  = 'R'

DECORATIONS = [
    {'id': 'barrel',  'name': 'Бочка',   'passable': False, 'destructible': True,  'hp': 20},
    {'id': 'crate',   'name': 'Ящик',    'passable': False, 'destructible': True,  'hp': 30},
    {'id': 'pillar',  'name': 'Колонна', 'passable': False, 'destructible': False, 'hp': 0},
    {'id': 'plant',   'name': 'Растение','passable': True,  'destructible': False, 'hp': 0},
    {'id': 'lamp',    'name': 'Лампа',   'passable': True,  'destructible': True,  'hp': 10},
    {'id': 'bones',   'name': 'Кости',   'passable': True,  'destructible': False, 'hp': 0},
    {'id': 'web',     'name': 'Паутина', 'passable': True,  'destructible': True,  'hp': 5},
    {'id': 'statue_d','name': 'Статуя',  'passable': False, 'destructible': False, 'hp': 0},
]
DECOR_IDS = [d['id'] for d in DECORATIONS]
DECOR_CHARS = {',': 'barrel', ';': 'crate', ':': 'pillar', '<': 'plant',
               '>': 'lamp', '{': 'bones', '}': 'web', '?': 'statue_d'}

ENEMY_FRAME_NAMES = ['walk_0', 'walk_1', 'attack_0', 'attack_1',
                     'death_0', 'death_1', 'death_2', 'death_3']
ENEMY_WALK_FPS   = 6.0
ENEMY_ATTACK_FPS = 10.0
ENEMY_DEATH_FPS  = 8.0
ENEMY_ATTACK_DUR = 0.4
ENEMY_CORPSE_DUR = 2.0


def enemy_frame_cell(enemy_id, frame_index):
    try:
        row = ENEMY_IDS.index(enemy_id)
    except ValueError:
        return None
    if not (0 <= frame_index < len(ENEMY_FRAME_NAMES)):
        return None
    return (frame_index, row)


# 32 стены — пул с запасом, чтобы после _RESERVED осталось ровно 32
_BASE_WALL_POOL = ("1234567890"
                   "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                   "abcdefghijklmnopqrstuvwxyz"
                   "-+=~_*/\\|")

_RESERVED = set()
_RESERVED.update(DOOR_CHARS.keys())
_RESERVED.update(KEY_CHARS.keys())
_RESERVED.update(AMMO_CHARS.keys())
_RESERVED.update(ENEMY_CHARS.keys())
_RESERVED.update(TREASURE_CHARS.keys())
_RESERVED.update(WEAPON_CELL_CHARS.keys())
_RESERVED.update(DECOR_CHARS.keys())
_RESERVED.update({'.', 'P', HEALTH_CHAR, ARMOR_CHAR, EXIT_TRIGGER_CHAR})

WALL_CHARS = [c for c in _BASE_WALL_POOL if c not in _RESERVED][:32]
WALL_VARIANTS = len(WALL_CHARS)

if WALL_VARIANTS < 32:
    print(f"[!] settings: {WALL_VARIANTS} стен из 32 — расширь _BASE_WALL_POOL")
else:
    print(f"[i] settings: WALL_CHARS ({WALL_VARIANTS} шт)")


def wall_index_from_char(ch):
    if ch in _RESERVED:
        return -1
    try:
        return WALL_CHARS.index(ch)
    except ValueError:
        return -1


def wall_char_from_index(idx):
    return WALL_CHARS[idx] if 0 <= idx < len(WALL_CHARS) else (WALL_CHARS[0] if WALL_CHARS else '1')


def decor_def(decor_id):
    for d in DECORATIONS:
        if d['id'] == decor_id:
            return d
    return None