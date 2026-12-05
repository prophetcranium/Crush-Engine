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
        self._load(candidates)

    def _load(self, candidates):
        path = None
        for p in candidates:
            if os.path.exists(p):
                path = p
                break
        if path is None:
            print(f"[!] {self.name} не найден — заглушки")
            return
        try:
            self.image = pygame.image.load(path).convert_alpha()
        except Exception as ex:
            print(f"[!] Ошибка загрузки {self.name}:", ex)
            return
        aw, ah = self.image.get_size()
        pw = 2 * S.ATLAS_PADDING + (S.ATLAS_COLS - 1) * S.ATLAS_SPACING
        ph = 2 * S.ATLAS_PADDING + (S.ATLAS_ROWS - 1) * S.ATLAS_SPACING
        self.cell_w = (aw - pw) // S.ATLAS_COLS
        self.cell_h = (ah - ph) // S.ATLAS_ROWS
        if self.cell_w <= 0 or self.cell_h <= 0:
            print(f"[!] {self.name}: некорректный размер ячейки")
            return
        self.ok = True
        print(f"[+] {self.name}: {path} ({aw}×{ah}, ячейка {self.cell_w}×{self.cell_h})")

    def cell_rect(self, col, row):
        if not self.ok or not (0 <= col < S.ATLAS_COLS and 0 <= row < S.ATLAS_ROWS):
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
        font = pygame.font.SysFont("monospace", 11)
        for r in range(rows):
            for c in range(cols):
                rect = self.cell_rect(c, r)
                if rect:
                    pygame.draw.rect(dbg, (0, 255, 0), rect, 1)
                tx = c * (ts + 4) + 4
                ty = self.image.get_height() + 10 + r * (ts + 4)
                dbg.blit(self.slice_tile(c, r, ts), (tx, ty))
                pygame.draw.rect(dbg, (0, 255, 0), (tx, ty, ts, ts), 1)
                dbg.blit(font.render(f"{c},{r}", True, (255, 255, 0)), (tx + 2, ty + 2))
        pygame.image.save(dbg, path)


class Textures:
    def __init__(self, atlases):
        walls = atlases['walls']
        doors = atlases['doors']
        pickups = atlases['pickups']
        enemies = atlases['enemies']
        decor = atlases['decor']

        self.walls = {i: walls.slice_tile(i % S.ATLAS_COLS, i // S.ATLAS_COLS, S.TEX_SIZE)
                      for i in range(S.WALL_VARIANTS)}

        self.doors = {
            'normal': doors.slice_tile(*S.IDX_DOOR_NORMAL, S.TEX_SIZE),
            'gold':   doors.slice_tile(*S.IDX_DOOR_GOLD,   S.TEX_SIZE),
            'silver': doors.slice_tile(*S.IDX_DOOR_SILVER, S.TEX_SIZE),
            'bronze': doors.slice_tile(*S.IDX_DOOR_BRONZE, S.TEX_SIZE),
        }

        self.keys = {kid: pickups.slice_tile(*cell, S.PICKUP_SIZE)
                     for kid, cell in (('key_gold', S.IDX_KEY_GOLD),
                                       ('key_silver', S.IDX_KEY_SILVER),
                                       ('key_bronze', S.IDX_KEY_BRONZE))}

        self.health = pickups.slice_tile(*S.IDX_HEALTH, S.PICKUP_SIZE)
        self.armor  = pickups.slice_tile(*S.IDX_ARMOR,  S.PICKUP_SIZE)
        self.ammo     = {aid: pickups.slice_tile(*c, S.PICKUP_SIZE) for aid, c in S.IDX_AMMO.items()}
        self.weapons  = {wid: pickups.slice_tile(*c, S.PICKUP_SIZE) for wid, c in S.IDX_WEAPON.items()}
        self.treasures= {tid: pickups.slice_tile(*c, S.PICKUP_SIZE) for tid, c in S.IDX_TREASURE.items()}

        self.enemies = {}
        for eid in S.ENEMY_IDS:
            frames = []
            for fi in range(len(S.ENEMY_FRAME_NAMES)):
                cell = S.enemy_frame_cell(eid, fi)
                frames.append(enemies.slice_tile(*cell, S.ENEMY_FRAME_SIZE)
                              if cell else Atlas._placeholder((255, 0, 255), S.ENEMY_FRAME_SIZE))
            self.enemies[eid] = frames

        self.decor = {did: decor.slice_tile(i % S.ATLAS_COLS, i // S.ATLAS_COLS, S.DECOR_SIZE)
                      for i, did in enumerate(S.DECOR_IDS)}