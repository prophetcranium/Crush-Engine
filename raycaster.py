import math
import pygame
from collections import OrderedDict
import settings as S


class Raycaster:
    def __init__(self, game_map, tex_size=S.TEX_SIZE):
        self.map = game_map
        self.tex_size = tex_size
        self.z_buffer = [0.0] * S.NUM_RAYS
        self.col_w = max(1, S.RENDER_W // S.NUM_RAYS)
        self._column_cache = OrderedDict()
        self._column_cache_max = 8000

    def cast_ray(self, ox, oy, ra):
        dx = math.cos(ra)
        dy = math.sin(ra)
        map_x = int(ox)
        map_y = int(oy)
        delta_x = abs(1.0 / dx) if dx != 0 else 1e30
        delta_y = abs(1.0 / dy) if dy != 0 else 1e30

        if dx < 0:
            step_x = -1
            side_dist_x = (ox - map_x) * delta_x
        else:
            step_x = 1
            side_dist_x = (map_x + 1.0 - ox) * delta_x
        if dy < 0:
            step_y = -1
            side_dist_y = (oy - map_y) * delta_y
        else:
            step_y = 1
            side_dist_y = (map_y + 1.0 - oy) * delta_y

        side = 0
        tile = 0
        wall_char = '1'
        hit_door = None
        src = self.map.source
        mw = self.map.w
        mh = self.map.h
        doors = self.map.doors
        for _ in range(96):
            if side_dist_x < side_dist_y:
                side_dist_x += delta_x
                map_x += step_x
                side = 0
            else:
                side_dist_y += delta_y
                map_y += step_y
                side = 1
            if 0 <= map_x < mw and 0 <= map_y < mh:
                ch = src[map_y][map_x]
                if ch == '.':
                    continue
                if ch in S.DOOR_CHARS:
                    cell = (map_x, map_y)
                    dtype = self.map.door_type.get(cell, 'normal')
                    if dtype == 'exit':
                        continue
                    if doors.get(cell, 0.0) >= 0.5:
                        continue
                    hit_door = cell
                    tile = 2
                    wall_char = ch
                    break
                if ch in S.KEY_CHARS or ch in S.AMMO_CHARS or \
                   ch in S.ENEMY_CHARS or ch in S.TREASURE_CHARS or \
                   ch in S.WEAPON_CELL_CHARS or \
                   ch == S.HEALTH_CHAR or ch == S.ARMOR_CHAR:
                    continue
                wi = S.wall_index_from_char(ch)
                if wi >= 0:
                    tile = 1
                    wall_char = ch
                else:
                    # неизвестный символ — не стена, пропускаем
                    continue
                break
            else:
                tile = 1
                wall_char = '1'
                break

        if side == 0:
            dist = (map_x - ox + (1 - step_x) * 0.5) / dx
            wall_x = oy + dist * dy
        else:
            dist = (map_y - oy + (1 - step_y) * 0.5) / dy
            wall_x = ox + dist * dx
        wall_x -= math.floor(wall_x)
        if dist < 0.0001:
            dist = 0.0001
        return dist, tile, side, wall_x, hit_door, wall_char

    def get_column(self, tex, tex_x, height, side_shade, fog_q):
        shade_q = 1 if side_shade > 0.85 else 0
        key = (id(tex), tex_x, height, shade_q, fog_q)
        surf = self._column_cache.get(key)
        if surf is not None:
            self._column_cache.move_to_end(key)
            return surf
        column = tex.subsurface((tex_x, 0, 1, self.tex_size))
        surf = pygame.transform.scale(column, (self.col_w + 1, height))
        if shade_q == 0:
            surf.fill((180, 180, 180), special_flags=pygame.BLEND_RGB_MULT)
        if fog_q > 0:
            f = 1.0 - fog_q * 0.09
            v = int(255 * f)
            surf.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
        surf = surf.convert()
        self._column_cache[key] = surf
        if len(self._column_cache) > self._column_cache_max:
            self._column_cache.popitem(last=False)
        return surf