import os
import pygame
import settings as S


class Atlas:
    def __init__(self, candidates, name="atlas"):
        self.name = name
        self.image = None
        self.cell_w = S.TEX_SIZE
        self.cell_h = S.TEX_SIZE
        self.ok = False
        self._candidates = candidates
        self._load()

    def _find(self):
        for p in self._candidates:
            if os.path.exists(p):
                return p
        return None

    def _load(self):
        path = self._find()
        if path is None:
            print(f"[!] {self.name} не найден — заглушки")
            return
        try:
            # convert_alpha() сохраняет прозрачность
            self.image = pygame.image.load(path).convert_alpha()
        except Exception as ex:
            print(f"[!] Ошибка загрузки {self.name}:", ex)
            return

        aw, ah = self.image.get_size()
        total_pad_w = 2 * S.ATLAS_PADDING + max(0, S.ATLAS_COLS - 1) * S.ATLAS_SPACING
        total_pad_h = 2 * S.ATLAS_PADDING + max(0, S.ATLAS_ROWS - 1) * S.ATLAS_SPACING
        usable_w = aw - total_pad_w
        usable_h = ah - total_pad_h
        if usable_w <= 0 or usable_h <= 0:
            print(f"[!] {self.name} {aw}×{ah} слишком мал")
            return
        self.cell_w = usable_w // S.ATLAS_COLS
        self.cell_h = usable_h // S.ATLAS_ROWS
        if self.cell_w <= 0 or self.cell_h <= 0:
            print(f"[!] {self.name}: некорректный размер ячейки")
            return
        self.ok = True
        print(f"[+] {self.name}: {path} ({aw}×{ah}, ячейка {self.cell_w}×{self.cell_h})")

    def cell_rect(self, col, row):
        if not self.ok:
            return None
        if col < 0 or row < 0 or col >= S.ATLAS_COLS or row >= S.ATLAS_ROWS:
            return None
        x = S.ATLAS_PADDING + col * (self.cell_w + S.ATLAS_SPACING)
        y = S.ATLAS_PADDING + row * (self.cell_h + S.ATLAS_SPACING)
        return pygame.Rect(x, y, self.cell_w, self.cell_h)

    def slice_tile(self, col, row, size=None):
        if size is None:
            size = S.TEX_SIZE
        if not self.ok:
            return self._placeholder((255, 0, 255), size)
        rect = self.cell_rect(col, row)
        if rect is None:
            return self._placeholder((255, 0, 255), size)
        try:
            tile = self.image.subsurface(rect).copy()
        except ValueError:
            return self._placeholder((255, 0, 255), size)
        # Сохраняем прозрачность при масштабировании
        if tile.get_width() != size or tile.get_height() != size:
            tile = pygame.transform.smoothscale(tile, (size, size))
        if tile.get_alpha() is None:
            tile = tile.convert_alpha()
        return tile

    @staticmethod
    def _placeholder(color, size):
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        s.fill(color)
        return s

    def save_debug(self, path):
        if not self.ok:
            return
        cols, rows = S.ATLAS_COLS, S.ATLAS_ROWS
        ts = S.TEX_SIZE
        dbg_w = max(self.image.get_width(), cols * (ts + 4) + 4)
        dbg_h = self.image.get_height() + rows * (ts + 4) + 40
        dbg = pygame.Surface((dbg_w, dbg_h))
        dbg.fill((20, 20, 20))
        dbg.blit(self.image, (0, 0))
        for r in range(rows):
            for c in range(cols):
                rect = self.cell_rect(c, r)
                if rect:
                    pygame.draw.rect(dbg, (0, 255, 0), rect, 1)
        y_off = self.image.get_height() + 10
        font = pygame.font.SysFont("monospace", 11)
        for r in range(rows):
            for c in range(cols):
                tx = c * (ts + 4) + 4
                ty = y_off + r * (ts + 4)
                t = self.slice_tile(c, r, ts)
                dbg.blit(t, (tx, ty))
                pygame.draw.rect(dbg, (0, 255, 0), (tx, ty, ts, ts), 1)
                lbl = font.render(f"{c},{r}", True, (255, 255, 0))
                dbg.blit(lbl, (tx + 2, ty + 2))
        info = font.render(
            f"{self.name}: {self.image.get_width()}x{self.image.get_height()} "
            f"cell {self.cell_w}x{self.cell_h}",
            True, (200, 200, 200))
        dbg.blit(info, (4, self.image.get_height() + 2))
        pygame.image.save(dbg, path)
        print(f"[i] debug: {path}")


class Textures:
    def __init__(self, atlases):
        walls_atlas = atlases.get('walls')
        doors_atlas = atlases.get('doors')
        pickups_atlas = atlases.get('pickups')
        enemies_atlas = atlases.get('enemies')

        self.walls = {}
        for i in range(S.WALL_VARIANTS):
            col = i % S.ATLAS_COLS
            row = i // S.ATLAS_COLS
            self.walls[i] = walls_atlas.slice_tile(col, row, S.TEX_SIZE)

        self.doors = {
            'normal': doors_atlas.slice_tile(*S.IDX_DOOR_NORMAL, S.TEX_SIZE),
            'exit':   doors_atlas.slice_tile(*S.IDX_DOOR_EXIT,   S.TEX_SIZE),
            'gold':   doors_atlas.slice_tile(*S.IDX_DOOR_GOLD,   S.TEX_SIZE),
            'silver': doors_atlas.slice_tile(*S.IDX_DOOR_SILVER, S.TEX_SIZE),
        }
        self.door_normal = self.doors['normal']
        self.door_exit = self.doors['exit']

        self.keys = {
            'key_normal': pickups_atlas.slice_tile(*S.IDX_KEY_NORMAL, S.KEY_SIZE),
            'key_exit':   pickups_atlas.slice_tile(*S.IDX_KEY_EXIT,   S.KEY_SIZE),
            'key_gold':   pickups_atlas.slice_tile(*S.IDX_KEY_GOLD,   S.KEY_SIZE),
            'key_silver': pickups_atlas.slice_tile(*S.IDX_KEY_SILVER, S.KEY_SIZE),
        }
        self.key = self.keys['key_normal']

        self.health = pickups_atlas.slice_tile(*S.IDX_HEALTH, 40)
        self.armor  = pickups_atlas.slice_tile(*S.IDX_ARMOR,  40)

        self.ammo = {
            aid: pickups_atlas.slice_tile(*cell, 32)
            for aid, cell in S.IDX_AMMO.items()
        }
        self.weapons = {
            wid: pickups_atlas.slice_tile(*cell, 32)
            for wid, cell in S.IDX_WEAPON.items()
        }
        self.treasures = {
            tid: pickups_atlas.slice_tile(*cell, 48)
            for tid, cell in S.IDX_TREASURE.items()
        }

        self.enemies = {}
        for eid in S.ENEMY_IDS:
            frames = []
            for fi in range(len(S.ENEMY_FRAME_NAMES)):
                cell = S.enemy_frame_cell(eid, fi)
                if cell is None:
                    frames.append(Atlas._placeholder((255, 0, 255), 48))
                else:
                    frames.append(enemies_atlas.slice_tile(*cell, 48))
            self.enemies[eid] = frames

        self.enemy_static = {eid: frames[0]
                              for eid, frames in self.enemies.items()}