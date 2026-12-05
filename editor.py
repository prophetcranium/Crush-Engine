import os
import sys
import traceback
from collections import deque

try:
    import pygame
except ImportError:
    print("[!] pygame не установлен. В Pydroid: Pip -> install pygame")
    sys.exit(1)

try:
    import level_loader
    MAX_W = getattr(level_loader, "MAX_W", 64)
    MAX_H = getattr(level_loader, "MAX_H", 64)
    MAX_LEVELS = getattr(level_loader, "MAX_LEVELS", 32)
    _has_loader = True
except Exception as ex:
    print("[!] level_loader не загрузился:", ex)
    traceback.print_exc()
    _has_loader = False
    MAX_W = MAX_H = 64
    MAX_LEVELS = 32

import settings as S
from atlas import Atlas, Textures
from map_data import parse_wpn_char

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVELS_DIR = os.path.join(BASE_DIR, "levels")
if not os.path.exists(LEVELS_DIR):
    try:
        os.makedirs(LEVELS_DIR)
    except Exception:
        pass

DEFAULT_MAP_W = 64
DEFAULT_MAP_H = 64
CELL_MIN = 10
CELL_MAX = 64

HAND_TOOL = "__HAND__"
ERASER_TOOL = "__ERASE__"

UNDO_LIMIT = 15


def build_categories():
    cats = []

    # Базовое: старт, рука, ластик, невидимый триггер выхода
    cats.append({
        'name': 'Базовое',
        'short': 'Баз',
        'tools': [
            ('P', (60, 200, 100), "Старт"),
            (HAND_TOOL, (80, 110, 160), "Рука"),
            (ERASER_TOOL, (60, 60, 60), "Ластик"),
            ('E', (30, 30, 60), "Выход (триггер)"),
        ]
    })

    wall_tools = []
    for i in range(S.WALL_VARIANTS):
        ch = S.wall_char_from_index(i)
        shade = (60 + (i * 15) % 160, 60 + (i * 25) % 160, 60 + (i * 35) % 160)
        wall_tools.append((ch, shade, f"W{i}"))
    cats.append({'name': 'Стены', 'short': 'Стн', 'tools': wall_tools})

    door_tools = []
    for ch, dtype in S.DOOR_CHARS.items():
        if dtype == 'normal':
            col = (140, 90, 45)
        elif dtype == 'gold':
            col = (200, 170, 20)
        elif dtype == 'silver':
            col = (170, 180, 200)
        else:
            col = (220, 180, 40)
        door_tools.append((ch, col, dtype))
    cats.append({'name': 'Двери', 'short': 'Двр', 'tools': door_tools})

    pickup_tools = []
    for ch, kid in S.KEY_CHARS.items():
        if kid == 'key_normal':
            col = (255, 220, 60)
        elif kid == 'key_exit':
            col = (255, 200, 100)
        elif kid == 'key_gold':
            col = (255, 240, 120)
        else:
            col = (200, 220, 240)
        pickup_tools.append((ch, col, kid))
    pickup_tools.append((S.HEALTH_CHAR, (100, 255, 120), "Аптечка"))
    pickup_tools.append((S.ARMOR_CHAR, (120, 200, 255), "Броня"))
    for ch, aid in S.AMMO_CHARS.items():
        pickup_tools.append((ch, (230, 200, 60), aid))
    for w in S.WEAPONS:
        col = (180, 180, 200) if w['type'] == 'melee' else (200, 160, 100)
        ch = S.WEAPON_BY_CHAR[w['id']]
        pickup_tools.append((ch, col, w['name']))
    for ch, tid in S.TREASURE_CHARS.items():
        pickup_tools.append((ch, (255, 220, 60), tid))
    cats.append({'name': 'Пикапы', 'short': 'Пкп', 'tools': pickup_tools})

    enemy_tools = []
    for ch, eid in S.ENEMY_CHARS.items():
        enemy_tools.append((ch, (200, 60, 60), eid))
    cats.append({'name': 'Враги', 'short': 'Врг', 'tools': enemy_tools})

    return cats


CATEGORIES = build_categories()


def init_pygame():
    print("[i] init_pygame: старт")
    os.environ['SDL_HINT_ORIENTATIONS'] = 'LandscapeLeft LandscapeRight'
    os.environ['SDL_ORIENTATIONS'] = 'LandscapeLeft LandscapeRight'
    try:
        pygame.init()
    except Exception as ex:
        print("[!] pygame.init упал:", ex)
        traceback.print_exc()
        sys.exit(1)

    try:
        info = pygame.display.Info()
        sw, sh = info.current_w, info.current_h
        print(f"[i] Реальный экран: {sw}x{sh}")
    except Exception as ex:
        print("[!] display.Info упал:", ex)
        sw, sh = 800, 480

    if sh > sw:
        sw, sh = sh, sw
        print(f"[i] Альбомная ориентация: {sw}x{sh}")

    attempts = [
        ("FULLSCREEN | SCALED | DOUBLEBUF",
         pygame.FULLSCREEN | pygame.SCALED | pygame.DOUBLEBUF),
        ("FULLSCREEN | SCALED",
         pygame.FULLSCREEN | pygame.SCALED),
        ("FULLSCREEN", pygame.FULLSCREEN),
        ("окно", 0),
    ]
    screen = None
    for label, flags in attempts:
        try:
            screen = pygame.display.set_mode((sw, sh), flags)
            print(f"[+] set_mode ок: {label} ({sw}x{sh})")
            break
        except Exception as ex:
            print(f"[!] set_mode упал ({label}): {ex}")

    if screen is None:
        print("[!] Не удалось создать окно")
        sys.exit(1)

    pygame.display.set_caption("Level Editor")
    return screen, sw, sh


def safe_rect(x, y, w, h):
    return pygame.Rect(int(x), int(y), int(w), int(h))


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Level:
    def __init__(self, index=1):
        self.index = index
        self.rows = None
        self.w = 0
        self.h = 0
        self.cursor_x = 1
        self.cursor_y = 1
        self.load(index)

    def _path(self):
        return os.path.join(LEVELS_DIR, f"level{self.index}.txt")

    def _blank_map(self):
        rows = []
        for y in range(DEFAULT_MAP_H):
            if y == 0 or y == DEFAULT_MAP_H - 1:
                rows.append('1' * DEFAULT_MAP_W)
            else:
                rows.append('1' + '.' * (DEFAULT_MAP_W - 2) + '1')
        rows[2] = list(rows[2])
        rows[2][2] = 'P'
        rows[2] = ''.join(rows[2])
        return rows

    def _ensure_player(self, px=None, py=None):
        for r in self.rows:
            if 'P' in r:
                return
        cx, cy = None, None
        if px is not None and py is not None and \
           0 <= int(px) < self.w and 0 <= int(py) < self.h:
            if self.rows[int(py)][int(px)] == '.':
                cx, cy = int(px), int(py)
        if cx is None:
            for y in range(1, self.h - 1):
                for x in range(1, self.w - 1):
                    if self.rows[y][x] == '.':
                        cx, cy = x, y
                        break
                if cx is not None:
                    break
        if cx is None:
            cx, cy = 1, 1
        row = list(self.rows[cy])
        row[cx] = 'P'
        self.rows[cy] = "".join(row)

    def load(self, index):
        self.index = clamp(index, 1, MAX_LEVELS)
        data = None
        if _has_loader:
            try:
                data = level_loader.load_level(self.index)
            except Exception as ex:
                print("[!] level_loader.load_level упал:", ex)
                data = None

        if data is not None:
            self.rows = list(data.rows)
            self.w = data.w
            self.h = data.h
            self._ensure_player(data.start_x, data.start_y)
            print(f"[+] Загружен level{self.index}.txt  {self.w}x{self.h}")
        else:
            p = self._path()
            if os.path.exists(p):
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        lines = [ln.rstrip("\n\r") for ln in f]
                    lines = [ln for ln in lines if ln.strip() != ""]
                    if lines:
                        w = max(len(ln) for ln in lines)
                        self.rows = [ln.ljust(w, '.') for ln in lines]
                        self.w = w
                        self.h = len(self.rows)
                        self._ensure_player()
                        print(f"[+] Прочитан напрямую level{self.index}.txt "
                              f"{self.w}x{self.h}")
                        self._clamp_cursor()
                        return
                except Exception as ex:
                    print("[!] Прямое чтение упало:", ex)

            self.rows = self._blank_map()
            self.w = DEFAULT_MAP_W
            self.h = DEFAULT_MAP_H
            print(f"[i] level{self.index}.txt нет — создан пустой "
                  f"{self.w}x{self.h}")

        self._clamp_cursor()

    def _clamp_cursor(self):
        self.cursor_x = clamp(self.cursor_x, 0, max(0, self.w - 1))
        self.cursor_y = clamp(self.cursor_y, 0, max(0, self.h - 1))

    def get_cell(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return None
        row = self.rows[y]
        if x >= len(row):
            return '.'
        return row[x]

    def find_player(self):
        for y, row in enumerate(self.rows):
            x = row.find('P')
            if x >= 0:
                return x, y
        return None

    def set_cell_raw(self, x, y, ch):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        if not isinstance(ch, str) or len(ch) != 1:
            ch = '.'
        row = list(self.rows[y])
        if x < len(row):
            row[x] = ch
        self.rows[y] = "".join(row)

    def save(self):
        try:
            if _has_loader:
                path = level_loader.save_level(self.index, self.rows)
            else:
                path = self._path()
                with open(path, "w", encoding="utf-8") as f:
                    f.write("\n".join(self.rows))
            print(f"[+] Сохранено: {path}  ({self.w}x{self.h})")
            return True
        except Exception as ex:
            print("[!] save упал:", ex)
            traceback.print_exc()
            return False

    def resize(self, w, h):
        w = clamp(w, 8, MAX_W)
        h = clamp(h, 8, MAX_H)
        new_rows = []
        for y in range(h):
            if y < self.h:
                old = self.rows[y]
                line = old[:w] + '.' * max(0, w - len(old))
            else:
                line = '.' * w
            new_rows.append(line)
        self.rows = new_rows
        self.w = w
        self.h = h
        self._clamp_cursor()


class Editor:
    def __init__(self):
        self.screen, self.W, self.H = init_pygame()
        self.clock = pygame.time.Clock()

        self.panel_w = clamp(self.W // 4, 240, 360)
        scale = self.H / 480.0
        f_main = int(16 * scale)
        f_small = int(13 * scale)
        f_big = int(22 * scale)
        try:
            self.font = pygame.font.SysFont("monospace", f_main)
            self.font_small = pygame.font.SysFont("monospace", f_small)
            self.font_big = pygame.font.SysFont("monospace", f_big)
        except Exception:
            self.font = pygame.font.Font(None, f_main + 3)
            self.font_small = pygame.font.Font(None, f_small + 3)
            self.font_big = pygame.font.Font(None, f_big + 3)

        self.atlases = {
            'walls':   Atlas(S.ATLAS_WALLS_CANDIDATES,   "atlas_walls"),
            'doors':   Atlas(S.ATLAS_DOORS_CANDIDATES,   "atlas_doors"),
            'pickups': Atlas(S.ATLAS_PICKUPS_CANDIDATES, "atlas_pickups"),
            'enemies': Atlas(S.ATLAS_ENEMIES_CANDIDATES, "atlas_enemies"),
            'ui':      Atlas(S.ATLAS_UI_CANDIDATES,      "atlas_ui"),
        }
        self.textures = Textures(self.atlases)

        self._tile_icons = {}
        self._build_tile_icons()
        self._scaled_icons = {}

        self.cell_size = clamp(int(self.H / 16), CELL_MIN, CELL_MAX)
        self.level = Level(1)
        self.current_tool = '1'
        self.current_category = 0
        self.show_grid = True
        self.cam_x = 0
        self.cam_y = 0

        self.palette_scroll = 0
        self.palette_drag = False
        self.palette_drag_last_y = 0
        self.palette_drag_moved = 0

        self.undo_stack = deque(maxlen=UNDO_LIMIT)
        self.redo_stack = deque(maxlen=UNDO_LIMIT)
        self._stroke_active = False
        self._stroke_batch = None
        self._stroke_cell = None
        self._stroke_old = None

        self._fingers_supported = False
        self._active_fingers = {}

        self._build_ui()

        self.hint = "Тап — рисовать | 🖐 — двигать | 2 пальца — тоже двигать"
        self.hint_timer = 5.0
        self.running = True

    def _build_tile_icons(self):
        t = self.textures
        icons = {}
        for i in range(S.WALL_VARIANTS):
            ch = S.wall_char_from_index(i)
            tex = t.walls.get(i)
            if tex is not None:
                icons[ch] = tex
        for ch, dtype in S.DOOR_CHARS.items():
            tex = t.doors.get(dtype)
            if tex is not None:
                icons[ch] = tex
        for ch, kid in S.KEY_CHARS.items():
            tex = t.keys.get(kid)
            if tex is not None:
                icons[ch] = tex
        if t.health is not None:
            icons[S.HEALTH_CHAR] = t.health
        if t.armor is not None:
            icons[S.ARMOR_CHAR] = t.armor
        for ch, aid in S.AMMO_CHARS.items():
            tex = t.ammo.get(aid)
            if tex is not None:
                icons[ch] = tex
        for w in S.WEAPONS:
            tex = t.weapons.get(w['id'])
            ch = S.WEAPON_BY_CHAR.get(w['id'])
            if tex is not None and ch is not None:
                icons[ch] = tex
        for ch, tid in S.TREASURE_CHARS.items():
            tex = t.treasures.get(tid)
            if tex is not None:
                icons[ch] = tex
        for ch, eid in S.ENEMY_CHARS.items():
            frames = t.enemies.get(eid)
            if frames:
                icons[ch] = frames[0]
        self._tile_icons = icons

    def _get_scaled_icon(self, ch, size):
        icon = self._tile_icons.get(ch)
        if icon is None:
            return None
        key = (id(icon), size)
        s = self._scaled_icons.get(key)
        if s is None:
            try:
                s = pygame.transform.smoothscale(icon, (size, size))
            except Exception:
                return None
            self._scaled_icons[key] = s
            if len(self._scaled_icons) > 2000:
                self._scaled_icons.pop(next(iter(self._scaled_icons)))
        return s

    def push_batch(self, changes):
        if not changes:
            return
        changes = [c for c in changes if c[2] != c[3]]
        if not changes:
            return
        self.undo_stack.append(changes)
        self.redo_stack.clear()

    def do_undo(self):
        if not self.undo_stack:
            self.set_hint("Нечего отменять")
            return
        batch = self.undo_stack.pop()
        for x, y, old_ch, new_ch in reversed(batch):
            self.level.set_cell_raw(x, y, old_ch)
        self.redo_stack.append(batch)
        self.set_hint(f"Отменено ({len(self.undo_stack)}/{UNDO_LIMIT})")

    def do_redo(self):
        if not self.redo_stack:
            self.set_hint("Нечего повторять")
            return
        batch = self.redo_stack.pop()
        for x, y, old_ch, new_ch in batch:
            self.level.set_cell_raw(x, y, new_ch)
        self.undo_stack.append(batch)
        self.set_hint(f"Повторено ({len(self.undo_stack)}/{UNDO_LIMIT})")

    def _current_tools(self):
        return CATEGORIES[self.current_category]['tools']

    def _build_ui(self):
        px = self.W - self.panel_w + 6
        w = self.panel_w - 12

        cat_size = clamp(self.H // 10, 44, 64)
        cat_gap = 4
        cols_fit = max(1, (w + cat_gap) // (cat_size + cat_gap))
        cols_fit = min(cols_fit, 4)
        self.cat_rects = []
        self.cat_row_h = cat_size + cat_gap
        row = 0
        col_idx = 0
        cat_y0 = 4
        for i, cat in enumerate(CATEGORIES):
            rx = px + col_idx * (cat_size + cat_gap)
            ry = cat_y0 + row * self.cat_row_h
            rect = safe_rect(rx, ry, cat_size, cat_size)
            self.cat_rects.append((i, cat['name'], cat.get('short', cat['name'][:3]), rect))
            col_idx += 1
            if col_idx >= cols_fit:
                col_idx = 0
                row += 1
        rows_used = row + 1 if col_idx > 0 else row
        if col_idx == 0 and len(CATEGORIES) > 0:
            rows_used = row
        self.cat_bottom = cat_y0 + rows_used * self.cat_row_h + 4

        action_h = clamp(self.H // 16, 32, 42)
        action_step = action_h + 3
        actions = [
            ("level", "Level ◀ ▶"),
            ("save", "💾 Сохранить"),
            ("load", "📂 Загрузить"),
            ("clear", "🧹 Очистить"),
            ("resize", "📐 Размер"),
            ("exit", "❌ Выход"),
        ]
        actions_count = len(actions)
        actions_total_h = actions_count * action_step
        actions_y = self.H - 6 - actions_total_h

        scroll_btn_h = clamp(self.H // 14, 36, 52)
        scroll_btn_w = w
        self.scroll_up_btn = safe_rect(px, self.cat_bottom, scroll_btn_w, scroll_btn_h)
        self.scroll_down_btn = safe_rect(
            px, actions_y - scroll_btn_h - 2, scroll_btn_w, scroll_btn_h)

        self.palette_x0 = px
        self.palette_top = self.scroll_up_btn.bottom + 4
        self.palette_bottom = self.scroll_down_btn.top - 4
        self.palette_gap = 4
        self.palette_cols = 4
        tile_w = (w - (self.palette_cols - 1) * self.palette_gap) // self.palette_cols
        self.palette_size = clamp(tile_w, 30, 64)
        self.palette_rect = safe_rect(
            self.palette_x0 - 2, self.palette_top,
            w + 4, max(0, self.palette_bottom - self.palette_top))

        y = actions_y
        self.action_rects = []
        for key, label in actions:
            rect = safe_rect(px, y, w, action_h)
            self.action_rects.append((key, label, rect))
            y += action_step

        lvl_rect = self.action_rects[0][2]
        lvl_arrow_w = action_h
        self.level_prev_btn = safe_rect(lvl_rect.x, lvl_rect.y,
                                         lvl_arrow_w, lvl_rect.h)
        self.level_next_btn = safe_rect(lvl_rect.right - lvl_arrow_w,
                                         lvl_rect.y,
                                         lvl_arrow_w, lvl_rect.h)
        self.level_info_rect = safe_rect(
            lvl_rect.x + lvl_arrow_w + 2, lvl_rect.y,
            lvl_rect.w - 2 * lvl_arrow_w - 4, lvl_rect.h)

        btn = clamp(self.H // 12, 44, 64)
        margin = 8
        bx = (self.W - self.panel_w) - btn - margin
        by = self.H - btn - margin
        self.hand_btn = safe_rect(bx, by, btn, btn)
        self.zoom_out_btn = safe_rect(bx - btn - 8, by, btn, btn)
        self.zoom_in_btn = safe_rect(bx - 2 * (btn + 8), by, btn, btn)
        self.map_btn_size = btn

        lx = margin
        self.undo_btn = safe_rect(lx, by, btn, btn)
        self.redo_btn = safe_rect(lx + btn + 8, by, btn, btn)

    def _palette_rows(self):
        cols = self.palette_cols
        return (len(self._current_tools()) + cols - 1) // cols

    def _palette_content_h(self):
        ps = self.palette_size
        gap = self.palette_gap
        rows = self._palette_rows()
        if rows == 0:
            return 0
        return rows * ps + (rows - 1) * gap

    def _palette_max_scroll(self):
        view_h = max(0, self.palette_bottom - self.palette_top)
        return max(0, self._palette_content_h() - view_h)

    def _clamp_palette_scroll(self):
        self.palette_scroll = clamp(
            self.palette_scroll, 0, self._palette_max_scroll())

    def map_area(self):
        return pygame.Rect(0, 0, self.W - self.panel_w, self.H)

    def origin(self):
        return int(self.cam_x), int(self.cam_y)

    def screen_to_cell(self, mx, my):
        ox, oy = self.origin()
        cx = (mx - ox) // self.cell_size
        cy = (my - oy) // self.cell_size
        return int(cx), int(cy)

    def cell_to_screen(self, cx, cy):
        ox, oy = self.origin()
        return ox + cx * self.cell_size, oy + cy * self.cell_size

    def clamp_camera(self):
        area = self.map_area()
        tw = self.level.w * self.cell_size
        th = self.level.h * self.cell_size
        if tw <= area.w:
            cx = (area.w - tw) // 2
            min_x = max_x = cx
        else:
            min_x = area.w - tw - 40
            max_x = 40
        if th <= area.h:
            cy = (area.h - th) // 2
            min_y = max_y = cy
        else:
            min_y = area.h - th - 40
            max_y = 40
        self.cam_x = clamp(self.cam_x, min_x, max_x)
        self.cam_y = clamp(self.cam_y, min_y, max_y)

    def safe_finger_pos(self, e):
        fx = clamp(e.x, 0.0, 1.0) * self.W
        fy = clamp(e.y, 0.0, 1.0) * self.H
        return fx, fy

    def handle_events(self):
        try:
            events = pygame.event.get()
        except Exception as ex:
            print("[!] event.get упал:", ex)
            return

        for e in events:
            try:
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.FINGERDOWN:
                    self._fingers_supported = True
                    fx, fy = self.safe_finger_pos(e)
                    self.finger_down(e.finger_id, fx, fy)
                elif e.type == pygame.FINGERMOTION:
                    if not self._fingers_supported:
                        continue
                    fx, fy = self.safe_finger_pos(e)
                    self.finger_move(e.finger_id, fx, fy)
                elif e.type == pygame.FINGERUP:
                    if not self._fingers_supported:
                        continue
                    self.finger_up(e.finger_id)
                elif e.type == pygame.MOUSEBUTTONDOWN and not self._fingers_supported:
                    mx, my = e.pos
                    if e.button == 1:
                        self.finger_down("mouse", mx, my)
                    elif e.button == 3:
                        self.press_map(mx, my, force_erase=True)
                    elif e.button == 4:
                        if self._over_palette(mx, my):
                            self.palette_scroll -= self.palette_size // 2
                            self._clamp_palette_scroll()
                    elif e.button == 5:
                        if self._over_palette(mx, my):
                            self.palette_scroll += self.palette_size // 2
                            self._clamp_palette_scroll()
                elif e.type == pygame.MOUSEMOTION and not self._fingers_supported:
                    if "mouse" in self._active_fingers:
                        mx, my = e.pos
                        self.finger_move("mouse", mx, my)
                elif e.type == pygame.MOUSEBUTTONUP and not self._fingers_supported:
                    if e.button == 1:
                        self.finger_up("mouse")
                elif e.type == pygame.KEYDOWN:
                    self.on_key(e.key)
            except Exception as ex:
                print(f"[!] Ошибка события type={e.type}: {ex}")
                traceback.print_exc()

    def _over_palette(self, x, y):
        return self.palette_rect.collidepoint(x, y)

    def finger_down(self, fid, fx, fy):
        if self.undo_btn.collidepoint(fx, fy):
            self.do_undo()
            return
        if self.redo_btn.collidepoint(fx, fy):
            self.do_redo()
            return
        if self.hand_btn.collidepoint(fx, fy):
            self.current_tool = HAND_TOOL
            return
        if self.zoom_in_btn.collidepoint(fx, fy):
            self.cell_size = clamp(self.cell_size + 6, CELL_MIN, CELL_MAX)
            self.clamp_camera()
            return
        if self.zoom_out_btn.collidepoint(fx, fy):
            self.cell_size = clamp(self.cell_size - 6, CELL_MIN, CELL_MAX)
            self.clamp_camera()
            return
        if self.scroll_up_btn.collidepoint(fx, fy):
            self.palette_scroll -= max(self.palette_size, self.H // 8)
            self._clamp_palette_scroll()
            return
        if self.scroll_down_btn.collidepoint(fx, fy):
            self.palette_scroll += max(self.palette_size, self.H // 8)
            self._clamp_palette_scroll()
            return

        for i, name, short, rect in self.cat_rects:
            if rect.collidepoint(fx, fy):
                self.current_category = i
                self.palette_scroll = 0
                self.set_hint(f"Категория: {name}")
                return

        if self.palette_rect.collidepoint(fx, fy):
            idx = self._palette_index_at(fx, fy)
            tools = self._current_tools()
            if idx is not None and 0 <= idx < len(tools):
                ch, color, name = tools[idx]
                self.current_tool = ch
                self.set_hint(f"Инструмент: {name} [{ch!r}]", duration=2.0)
                return
            self.palette_drag = True
            self.palette_drag_last_y = fy
            self.palette_drag_moved = 0
            return

        if self.level_prev_btn.collidepoint(fx, fy):
            self.level.load(self.level.index - 1)
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.set_hint(f"Уровень {self.level.index}")
            return
        if self.level_next_btn.collidepoint(fx, fy):
            self.level.load(self.level.index + 1)
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.set_hint(f"Уровень {self.level.index}")
            return

        for key, label, rect in self.action_rects:
            if key == "level":
                continue
            if rect.collidepoint(fx, fy):
                self.on_toolbar(key)
                return

        self._active_fingers[fid] = {
            "last_x": fx, "last_y": fy,
            "tool": self.current_tool,
            "dragging": False,
            "moved": 0.0,
        }
        if self.current_tool == HAND_TOOL:
            self._active_fingers[fid]["dragging"] = True
            return

        self._stroke_active = True
        self._stroke_batch = []
        self._stroke_cell = None
        self._stroke_old = None
        self.press_map(fx, fy)
        if len(self._active_fingers) >= 2:
            for f in self._active_fingers.values():
                f["dragging"] = True
                f["tool"] = HAND_TOOL

    def finger_move(self, fid, fx, fy):
        if self.palette_drag:
            dy = fy - self.palette_drag_last_y
            self.palette_scroll -= dy
            self._clamp_palette_scroll()
            self.palette_drag_last_y = fy
            self.palette_drag_moved += abs(dy)
            return

        info = self._active_fingers.get(fid)
        if info is None:
            return
        dx = fx - info["last_x"]
        dy = fy - info["last_y"]
        info["last_x"] = fx
        info["last_y"] = fy
        info["moved"] += abs(dx) + abs(dy)

        if info["dragging"] or info["tool"] == HAND_TOOL:
            self.cam_x += dx
            self.cam_y += dy
            self.clamp_camera()
            return
        if info["moved"] > 10:
            self.press_map(fx, fy)

    def finger_up(self, fid):
        self.palette_drag = False
        if self._stroke_active and self._stroke_batch is not None:
            if self._stroke_cell is not None:
                cur = self.level.get_cell(*self._stroke_cell)
                if cur != self._stroke_old:
                    self._stroke_batch.append(
                        (self._stroke_cell[0], self._stroke_cell[1],
                         self._stroke_old, cur))
            self.push_batch(self._stroke_batch)
        self._stroke_active = False
        self._stroke_batch = None
        self._stroke_cell = None
        self._stroke_old = None
        self._active_fingers.pop(fid, None)

    def _palette_index_at(self, x, y):
        ps = self.palette_size
        gap = self.palette_gap
        cols = self.palette_cols
        rx = x - self.palette_x0
        ry = (y - self.palette_top) + self.palette_scroll
        col = int(rx // (ps + gap))
        row = int(ry // (ps + gap))
        if col < 0 or col >= cols or row < 0:
            return None
        local_x = rx - col * (ps + gap)
        local_y = ry - row * (ps + gap)
        if local_x < 0 or local_x > ps or local_y < 0 or local_y > ps:
            return None
        return row * cols + col

    def _commit_stroke_cell(self):
        if self._stroke_cell is None:
            return
        cur = self.level.get_cell(*self._stroke_cell)
        if cur != self._stroke_old:
            self._stroke_batch.append(
                (self._stroke_cell[0], self._stroke_cell[1],
                 self._stroke_old, cur))

    def press_map(self, mx, my, force_erase=False):
        cx, cy = self.screen_to_cell(mx, my)
        if not (0 <= cx < self.level.w and 0 <= cy < self.level.h):
            return
        if force_erase or self.current_tool == ERASER_TOOL:
            new_ch = '.'
        elif self.current_tool == HAND_TOOL:
            return
        else:
            new_ch = self.current_tool

        valid = (
            new_ch == '.' or new_ch == 'P' or
            new_ch in S.WALL_CHARS or
            new_ch in S.DOOR_CHARS or
            new_ch in S.KEY_CHARS or
            new_ch in S.AMMO_CHARS or
            new_ch in S.ENEMY_CHARS or
            new_ch in S.TREASURE_CHARS or
            new_ch in S.WEAPON_CELL_CHARS or
            new_ch == S.HEALTH_CHAR or
            new_ch == S.ARMOR_CHAR
        )
        if not valid:
            self.set_hint(f"Неизвестный инструмент: {new_ch!r}",
                          (255, 120, 120), 1.5)
            return

        old_ch = self.level.get_cell(cx, cy)
        if old_ch is None:
            return

        if new_ch == 'P':
            if self._stroke_active:
                self._commit_stroke_cell()
            old_pos = self.level.find_player()
            changes = []
            if old_pos is not None and old_pos != (cx, cy):
                ox, oy = old_pos
                changes.append((ox, oy, 'P', '.'))
                self.level.set_cell_raw(ox, oy, '.')
            changes.append((cx, cy, '.', 'P'))
            self.level.set_cell_raw(cx, cy, 'P')
            if self._stroke_active and self._stroke_batch is not None:
                self._stroke_batch.extend(changes)
            else:
                self.push_batch(changes)
            self.level.cursor_x = cx
            self.level.cursor_y = cy
            return

        if self._stroke_active and self._stroke_batch is not None:
            if self._stroke_cell is not None and self._stroke_cell != (cx, cy):
                self._commit_stroke_cell()
                self._stroke_cell = (cx, cy)
                self._stroke_old = old_ch
            elif self._stroke_cell is None:
                self._stroke_cell = (cx, cy)
                self._stroke_old = old_ch
        else:
            self.push_batch([(cx, cy, old_ch, new_ch)])

        self.level.set_cell_raw(cx, cy, new_ch)
        self.level.cursor_x = cx
        self.level.cursor_y = cy

    def on_key(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
        elif hasattr(pygame, "K_AC_BACK") and key == pygame.K_AC_BACK:
            self.running = False
        elif key == pygame.K_s:
            ok = self.level.save()
            self.set_hint("Сохранено" if ok else "Ошибка сохранения")
        elif key == pygame.K_l:
            self.level.load(self.level.index)
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.set_hint(f"Загружен level{self.level.index}")
        elif key == pygame.K_n:
            self.level.load(self.level.index + 1)
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.set_hint(f"Уровень {self.level.index}")
        elif key == pygame.K_b:
            self.level.load(self.level.index - 1)
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.set_hint(f"Уровень {self.level.index}")
        elif key == pygame.K_g:
            self.show_grid = not self.show_grid
        elif key == pygame.K_z and (pygame.key.get_mods() & pygame.KMOD_CTRL):
            self.do_undo()
        elif key == pygame.K_y and (pygame.key.get_mods() & pygame.KMOD_CTRL):
            self.do_redo()
        elif key == pygame.K_UP:
            self.palette_scroll -= max(self.palette_size, self.H // 8)
            self._clamp_palette_scroll()
        elif key == pygame.K_DOWN:
            self.palette_scroll += max(self.palette_size, self.H // 8)
            self._clamp_palette_scroll()

    def on_toolbar(self, key):
        if key == "save":
            ok = self.level.save()
            self.set_hint(f"Сохранено level{self.level.index}" if ok
                          else "Ошибка сохранения")
        elif key == "load":
            self.level.load(self.level.index)
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.set_hint(f"Загружен level{self.level.index}")
        elif key == "clear":
            batch = []
            for y in range(self.level.h):
                for x in range(self.level.w):
                    old = self.level.get_cell(x, y)
                    if old and old != '.':
                        batch.append((x, y, old, '.'))
            self.push_batch(batch)
            for y in range(self.level.h):
                self.level.rows[y] = '.' * self.level.w
            self.set_hint("Карта очищена")
        elif key == "resize":
            self.cycle_size()
        elif key == "exit":
            self.running = False

    def cycle_size(self):
        sizes = [(16, 16), (32, 32), (48, 48), (64, 64)]
        cur = (self.level.w, self.level.h)
        try:
            idx = sizes.index(cur)
            new = sizes[(idx + 1) % len(sizes)]
        except ValueError:
            new = (64, 64)
        self.level.resize(*new)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.clamp_camera()
        self.set_hint(f"Размер: {new[0]}x{new[1]}")

    def set_hint(self, text, duration=2.5):
        self.hint = text
        self.hint_timer = duration

    def update(self, dt):
        if self.hint_timer > 0:
            self.hint_timer -= dt

    def draw(self):
        self.screen.fill((20, 20, 25))
        area = self.map_area()
        ox, oy = self.origin()
        cs = self.cell_size

        for y in range(self.level.h):
            row = self.level.rows[y]
            sy = oy + y * cs
            if sy + cs < 0 or sy > area.h:
                continue
            for x in range(self.level.w):
                sx = ox + x * cs
                if sx + cs < 0 or sx > area.w:
                    continue
                ch = row[x] if x < len(row) else '.'
                rect = safe_rect(sx, sy, cs, cs)
                base_color = self._tile_color(ch)
                pygame.draw.rect(self.screen, base_color, rect)
                icon = self._get_scaled_icon(ch, cs)
                if icon is not None:
                    self.screen.blit(icon, (sx, sy))
                if self.show_grid and cs >= 12:
                    pygame.draw.rect(self.screen, (60, 60, 70), rect, 1)
                if ch == 'P':
                    pygame.draw.rect(self.screen, (60, 200, 100), rect, 2)

        if 0 <= self.level.cursor_x < self.level.w and \
           0 <= self.level.cursor_y < self.level.h:
            csx, csy = self.cell_to_screen(self.level.cursor_x,
                                            self.level.cursor_y)
            pygame.draw.rect(self.screen, (255, 255, 0),
                             safe_rect(csx, csy, cs, cs), 2)

        pygame.draw.rect(self.screen, (30, 30, 35),
                         safe_rect(self.W - self.panel_w, 0,
                                   self.panel_w, self.H))
        pygame.draw.line(self.screen, (80, 80, 90),
                         (self.W - self.panel_w, 0),
                         (self.W - self.panel_w, self.H), 2)

        for i, name, short, rect in self.cat_rects:
            active = (i == self.current_category)
            pygame.draw.rect(self.screen,
                             (70, 100, 160) if active else (50, 50, 60),
                             rect, border_radius=0)
            pygame.draw.rect(self.screen, (150, 150, 200), rect, 2,
                             border_radius=0)
            lab = self.font_small.render(short, True, (255, 255, 255))
            self.screen.blit(lab, (rect.centerx - lab.get_width() // 2,
                                    rect.centery - lab.get_height() // 2))

        clip_prev = self.screen.get_clip()
        self.screen.set_clip(self.palette_rect)
        tools = self._current_tools()
        ps = self.palette_size
        gap = self.palette_gap
        cols = self.palette_cols
        for idx, (ch, color, name) in enumerate(tools):
            row = idx // cols
            col = idx % cols
            rx = self.palette_x0 + col * (ps + gap)
            ry = self.palette_top + row * (ps + gap) - self.palette_scroll
            if ry + ps < self.palette_top or ry > self.palette_bottom:
                continue
            rect = safe_rect(rx, ry, ps, ps)
            pygame.draw.rect(self.screen, color, rect)
            icon = self._get_scaled_icon(ch, ps)
            if icon is not None:
                self.screen.blit(icon, (rx, ry))
            active = (ch == self.current_tool)
            pygame.draw.rect(self.screen,
                             (255, 255, 0) if active else (90, 90, 100),
                             rect, 2 if active else 1)
            label = name[:4]
            lab = self.font_small.render(label, True, (255, 255, 255))
            lab_bg = pygame.Surface((lab.get_width() + 2, lab.get_height()),
                                     pygame.SRCALPHA)
            lab_bg.fill((0, 0, 0, 140))
            lx = rect.centerx - lab.get_width() // 2
            ly = rect.bottom - lab.get_height() - 1
            self.screen.blit(lab_bg, (lx - 1, ly))
            self.screen.blit(lab, (lx, ly))
        self.screen.set_clip(clip_prev)

        need_scroll = self._palette_max_scroll() > 0
        if need_scroll:
            self._draw_big_scroll_btn(self.scroll_up_btn, "▲  ВВЕРХ")
            self._draw_big_scroll_btn(self.scroll_down_btn, "▼  ВНИЗ")
            view_h = max(1, self.palette_bottom - self.palette_top)
            content_h = self._palette_content_h()
            bar_h = max(10, int(view_h * view_h / max(1, content_h)))
            bar_y = self.palette_top + int(
                (view_h - bar_h) * (self.palette_scroll /
                                    max(1, self._palette_max_scroll())))
            bar_x = self.W - 8
            pygame.draw.rect(self.screen, (70, 70, 80),
                             safe_rect(bar_x, self.palette_top, 5, view_h))
            pygame.draw.rect(self.screen, (160, 160, 200),
                             safe_rect(bar_x, bar_y, 5, bar_h))
        else:
            self._draw_big_scroll_btn(self.scroll_up_btn, "▲", disabled=True)
            self._draw_big_scroll_btn(self.scroll_down_btn, "▼", disabled=True)

        for key, label, rect in self.action_rects:
            if key == "level":
                pygame.draw.rect(self.screen, (55, 70, 100),
                                 self.level_prev_btn)
                pygame.draw.rect(self.screen, (110, 130, 170),
                                 self.level_prev_btn, 1)
                arr = self.font_big.render("<", True, (255, 255, 255))
                self.screen.blit(arr,
                                 (self.level_prev_btn.centerx - arr.get_width() // 2,
                                  self.level_prev_btn.centery - arr.get_height() // 2))

                pygame.draw.rect(self.screen, (50, 50, 60),
                                 self.level_info_rect)
                pygame.draw.rect(self.screen, (90, 90, 100),
                                 self.level_info_rect, 1)
                lvl_txt = self.font.render(
                    f"Level {self.level.index}", True, (230, 230, 230))
                self.screen.blit(lvl_txt,
                                 (self.level_info_rect.centerx - lvl_txt.get_width() // 2,
                                  self.level_info_rect.centery - lvl_txt.get_height() // 2))

                pygame.draw.rect(self.screen, (55, 70, 100),
                                 self.level_next_btn)
                pygame.draw.rect(self.screen, (110, 130, 170),
                                 self.level_next_btn, 1)
                arr = self.font_big.render(">", True, (255, 255, 255))
                self.screen.blit(arr,
                                 (self.level_next_btn.centerx - arr.get_width() // 2,
                                  self.level_next_btn.centery - arr.get_height() // 2))
            else:
                pygame.draw.rect(self.screen, (60, 60, 70), rect)
                pygame.draw.rect(self.screen, (110, 110, 130), rect, 1)
                lab = self.font.render(label, True, (230, 230, 230))
                self.screen.blit(lab,
                                 (rect.centerx - lab.get_width() // 2,
                                  rect.centery - lab.get_height() // 2))

        self.draw_map_btn(self.zoom_out_btn, "−")
        self.draw_map_btn(self.zoom_in_btn, "+")
        self.draw_map_btn(self.hand_btn, "🖐")

        self._draw_undo_redo_btn(self.undo_btn, "↶",
                                 enabled=(len(self.undo_stack) > 0))
        self._draw_undo_redo_btn(self.redo_btn, "↷",
                                 enabled=(len(self.redo_stack) > 0))

        if self.hint_timer > 0:
            h = self.font.render(self.hint, True, (255, 240, 180))
            self.screen.blit(h, (8, self.H - h.get_height() - 6))

    def _draw_undo_redo_btn(self, rect, label, enabled=True):
        if enabled:
            bg = (55, 75, 115)
            fg = (255, 255, 255)
            border = (150, 160, 200)
        else:
            bg = (40, 40, 45)
            fg = (100, 100, 110)
            border = (90, 90, 100)
        pygame.draw.rect(self.screen, bg, rect, border_radius=6)
        pygame.draw.rect(self.screen, border, rect, 2, border_radius=6)
        try:
            s = self.font_big.render(label, True, fg)
        except Exception:
            s = self.font.render(label, True, fg)
        self.screen.blit(s, (rect.centerx - s.get_width() // 2,
                             rect.centery - s.get_height() // 2))

    def _draw_big_scroll_btn(self, rect, label, disabled=False):
        if disabled:
            bg = (40, 40, 45)
            fg = (100, 100, 110)
        else:
            bg = (55, 75, 115)
            fg = (255, 255, 255)
        pygame.draw.rect(self.screen, bg, rect, border_radius=4)
        pygame.draw.rect(self.screen, (150, 160, 200), rect, 2, border_radius=4)
        try:
            s = self.font.render(label, True, fg)
        except Exception:
            s = self.font_small.render(label, True, fg)
        self.screen.blit(s, (rect.centerx - s.get_width() // 2,
                             rect.centery - s.get_height() // 2))

    def _tile_color(self, ch):
        if ch == '.':
            return (40, 40, 50)
        if ch == 'P':
            return (60, 200, 100)
        if ch == S.HEALTH_CHAR:
            return (100, 255, 120)
        if ch == S.ARMOR_CHAR:
            return (120, 200, 255)
        if ch in S.WEAPON_CELL_CHARS:
            return (200, 160, 100)
        wi = S.wall_index_from_char(ch)
        if wi >= 0:
            return (60 + (wi * 15) % 160, 60 + (wi * 25) % 160,
                    60 + (wi * 35) % 160)
        if ch in S.DOOR_CHARS:
            dtype = S.DOOR_CHARS[ch]
            return {'normal': (140, 90, 45),
                    'exit': (30, 30, 60),
                    'gold': (200, 170, 20),
                    'silver': (170, 180, 200)}.get(dtype, (140, 90, 45))
        if ch in S.KEY_CHARS:
            return (255, 220, 60)
        if ch in S.AMMO_CHARS:
            return (230, 200, 60)
        if ch in S.ENEMY_CHARS:
            return (200, 60, 60)
        if ch in S.TREASURE_CHARS:
            return (255, 220, 60)
        return (40, 40, 50)

    def draw_map_btn(self, rect, label):
        pygame.draw.rect(self.screen, (50, 60, 80), rect, border_radius=6)
        pygame.draw.rect(self.screen, (110, 130, 170), rect, 2, border_radius=6)
        try:
            s = self.font_big.render(label, True, (255, 255, 255))
        except Exception:
            s = self.font.render(label, True, (255, 255, 255))
        self.screen.blit(s, (rect.centerx - s.get_width() // 2,
                             rect.centery - s.get_height() // 2))

    def run(self):
        print("[i] Запуск главного цикла редактора")
        frame_count = 0
        while self.running:
            try:
                dt = self.clock.tick(60) / 1000.0
                self.handle_events()
                self.update(dt)
                self.draw()
                pygame.display.flip()
                frame_count += 1
                if frame_count == 1:
                    print("[i] Первый кадр отрисован — ок.")
            except Exception as ex:
                print("[!] Ошибка в главном цикле:", ex)
                traceback.print_exc()
                self.running = False

        pygame.quit()
        print("[i] Редактор завершён.")


if __name__ == "__main__":
    try:
        Editor().run()
    except Exception as ex:
        print("[!] Критическая ошибка запуска:")
        traceback.print_exc()
        try:
            pygame.quit()
        except Exception:
            pass
        sys.exit(1)