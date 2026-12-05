import math
import pygame
import settings as S


_FOG_LEVELS = 8
_FOG_MAX_DIST = 16.0


def _fog_q(dist):
    if dist >= _FOG_MAX_DIST:
        return _FOG_LEVELS - 1
    q = int(dist / _FOG_MAX_DIST * _FOG_LEVELS)
    if q < 0:
        return 0
    if q >= _FOG_LEVELS:
        return _FOG_LEVELS - 1
    return q


class Renderer:
    def __init__(self, screen, textures, game_map, raycaster):
        self.screen = screen
        self.tex = textures
        self.map = game_map
        self.rc = raycaster
        self.level_index = 1
        self._gradient = S.get_level_gradient(self.level_index)
        self._build_gradient_background()
        self.recoil = 0.0
        self.muzzle_flash = 0.0
        self._sprite_cache = {}
        self._sprite_cache_max = 96

    def set_level(self, index):
        self.level_index = index
        new_grad = S.get_level_gradient(index)
        if new_grad != self._gradient:
            self._gradient = new_grad
            self._build_gradient_background()

    def _build_gradient_background(self):
        g = self._gradient
        ceiling_top    = g['ceiling_top']
        ceiling_bottom = g['ceiling_bottom']
        floor_top      = g['floor_top']
        floor_bottom   = g['floor_bottom']

        surf = pygame.Surface((S.RENDER_W, S.RENDER_H)).convert()
        half = S.RENDER_H // 2
        for y in range(half):
            t = y / max(1, half - 1)
            r = int(ceiling_top[0] + (ceiling_bottom[0] - ceiling_top[0]) * t)
            g_ = int(ceiling_top[1] + (ceiling_bottom[1] - ceiling_top[1]) * t)
            b = int(ceiling_top[2] + (ceiling_bottom[2] - ceiling_top[2]) * t)
            pygame.draw.line(surf, (r, g_, b), (0, y), (S.RENDER_W, y))
        for y in range(half, S.RENDER_H):
            t = (y - half) / max(1, S.RENDER_H - half - 1)
            r = int(floor_top[0] + (floor_bottom[0] - floor_top[0]) * t)
            g_ = int(floor_top[1] + (floor_bottom[1] - floor_top[1]) * t)
            b = int(floor_top[2] + (floor_bottom[2] - floor_top[2]) * t)
            pygame.draw.line(surf, (r, g_, b), (0, y), (S.RENDER_W, y))
        pygame.draw.line(surf, (10, 10, 15),
                         (0, half - 1), (S.RENDER_W, half - 1), 2)
        self._bg_surface = surf

    def trigger_shot_effect(self):
        self.recoil = S.SHOT_RECOIL
        self.muzzle_flash = S.MUZZLE_FLASH_TIME

    def update_effects(self, dt):
        if self.recoil > 0:
            self.recoil = max(0.0, self.recoil - dt * 60.0)
        if self.muzzle_flash > 0:
            self.muzzle_flash = max(0.0, self.muzzle_flash - dt)

    def draw_background(self, bob_offset=0):
        offset = bob_offset - int(self.recoil)
        if offset == 0:
            self.screen.blit(self._bg_surface, (0, 0))
        else:
            self.screen.blit(self._bg_surface, (0, offset))

    def draw_walls(self, px, py, angle, bob_offset=0):
        col_w = self.rc.col_w
        screen = self.screen
        rc = self.rc
        z_buf = rc.z_buffer
        y_center = S.RENDER_H // 2 + bob_offset - int(self.recoil)
        fov_half = S.FOV / 2
        step_angle = S.FOV / S.NUM_RAYS
        max_h = S.RENDER_H * 3
        cast = rc.cast_ray
        get_col = rc.get_column
        walls_dict = self.tex.walls
        doors_dict = self.tex.doors
        door_type = self.map.door_type
        door_open = self.map.doors
        tex_size = S.TEX_SIZE
        wall_idx = S.wall_index_from_char
        screen_h = S.RENDER_H

        for i in range(S.NUM_RAYS):
            ray_angle = angle - fov_half + i * step_angle
            dist, tile, side, wall_x, door_cell, wall_char = \
                cast(px, py, ray_angle)
            cos_corr = math.cos(ray_angle - angle)
            if cos_corr < 0.01:
                cos_corr = 0.01
            corrected = dist * cos_corr
            line_h = int(screen_h / corrected)
            if line_h > max_h:
                line_h = max_h
            y0 = y_center - line_h // 2

            if y0 >= screen_h or y0 + line_h <= 0:
                z_buf[i] = corrected
                continue

            fogq = _fog_q(dist)

            if tile == 2 and door_cell is not None:
                dtype = door_type[door_cell]
                if dtype == 'exit':
                    # невидимый триггер — не рисуем
                    z_buf[i] = 1e30
                    continue
                tex = doors_dict.get(dtype, doors_dict['normal'])
                open_amt = door_open[door_cell]
                visible_h = int(line_h * (1.0 - open_amt))
                if visible_h <= 0:
                    z_buf[i] = 1e30
                    continue
                tex_x = int(wall_x * tex_size)
                flip = ((side == 0 and math.cos(ray_angle) > 0) or
                        (side == 1 and math.sin(ray_angle) < 0))
                if flip:
                    tex_x = tex_size - 1 - tex_x
                if tex_x < 0:
                    tex_x = 0
                elif tex_x >= tex_size:
                    tex_x = tex_size - 1
                shade = 1.0 if side == 0 else 0.7
                col_surf = get_col(tex, tex_x, visible_h, shade, fogq)
                screen.blit(col_surf, (i * col_w, y0))
                z_buf[i] = corrected
            else:
                wi = wall_idx(wall_char)
                if wi < 0:
                    wi = 0
                tex = walls_dict.get(wi, walls_dict[0])
                tex_x = int(wall_x * tex_size)
                flip = ((side == 0 and math.cos(ray_angle) > 0) or
                        (side == 1 and math.sin(ray_angle) < 0))
                if flip:
                    tex_x = tex_size - 1 - tex_x
                if tex_x < 0:
                    tex_x = 0
                elif tex_x >= tex_size:
                    tex_x = tex_size - 1
                shade = 1.0 if side == 0 else 0.7
                col_surf = get_col(tex, tex_x, line_h, shade, fogq)
                screen.blit(col_surf, (i * col_w, y0))
                z_buf[i] = corrected

    def _sprite_scaled(self, tex, size):
        q = max(8, (size + 7) // 8 * 8)
        key = (id(tex), q)
        s = self._sprite_cache.get(key)
        if s is None:
            s = pygame.transform.smoothscale(tex, (q, q))
            self._sprite_cache[key] = s
            if len(self._sprite_cache) > self._sprite_cache_max:
                self._sprite_cache.pop(next(iter(self._sprite_cache)))
        return s, q

    def _draw_sprite(self, px, py, angle, bob_offset, sx, sy, tex,
                     size_scale=0.5):
        dx = sx - px
        dy = sy - py
        dist_sq = dx * dx + dy * dy
        if dist_sq < 0.01:
            return
        dist = math.sqrt(dist_sq)
        ang = math.atan2(dy, dx)
        diff = (ang - angle + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) > S.FOV / 2 + 0.4:
            return
        screen_x = S.RENDER_W // 2 + int(diff / (S.FOV / 2) * (S.RENDER_W // 2))
        size = int(S.RENDER_H / dist * size_scale)
        if size < 8:
            size = 8
        elif size > 200:
            size = 200
        screen_y = (S.RENDER_H // 2 + int(size * 0.35)
                    + bob_offset - int(self.recoil))
        scaled, qsize = self._sprite_scaled(tex, size)
        left = screen_x - qsize // 2
        top = screen_y - qsize // 2
        if left >= S.RENDER_W or left + qsize <= 0:
            return
        if top >= S.RENDER_H or top + qsize <= 0:
            return

        strip = 8
        col_w = self.rc.col_w
        z_buf = self.rc.z_buffer
        for sxp in range(0, qsize, strip):
            px_x = left + sxp
            if px_x < 0 or px_x >= S.RENDER_W:
                continue
            idx = int(px_x / col_w)
            if idx < 0:
                idx = 0
            elif idx >= S.NUM_RAYS:
                idx = S.NUM_RAYS - 1
            if dist > z_buf[idx]:
                continue
            w = min(strip, qsize - sxp)
            self.screen.blit(scaled, (px_x, top), (sxp, 0, w, qsize))

    def _enemy_frame_tex(self, e):
        frames = self.tex.enemies.get(e['type'])
        if not frames:
            return None
        idx = e.get('frame', 0)
        if idx < 0 or idx >= len(frames):
            idx = 0
        return frames[idx]

    def draw_entities(self, px, py, angle, bob_offset=0):
        items = []
        for cell, kid in self.map.keys_on_map.items():
            tex = self.tex.keys.get(kid, self.tex.keys['key_normal'])
            items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.5))
        for cell, aid in self.map.ammo_on_map.items():
            tex = self.tex.ammo.get(aid)
            if tex:
                items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.35))
        if hasattr(self.map, 'health_on_map'):
            tex = getattr(self.tex, 'health', None)
            if tex:
                for cell in self.map.health_on_map:
                    items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.4))
        if hasattr(self.map, 'armor_on_map'):
            tex = getattr(self.tex, 'armor', None)
            if tex:
                for cell in self.map.armor_on_map:
                    items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.4))
        if hasattr(self.map, 'weapons_on_map'):
            for cell, wid in self.map.weapons_on_map.items():
                tex = getattr(self.tex, 'weapons', {}).get(wid)
                if tex:
                    items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.4))
        for cell, t in self.map.treasures.items():
            if t['taken']:
                continue
            tex = self.tex.treasures.get(t['type'])
            if tex:
                items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.5))

        for cell, e in self.map.enemies.items():
            if e.get('gone'):
                continue
            if not e.get('alive') and e.get('state') != 'death':
                continue
            tex = self._enemy_frame_tex(e)
            if tex:
                items.append((e['x'], e['y'], tex, 0.7))

        items.sort(key=lambda it: (it[0] - px) ** 2 + (it[1] - py) ** 2,
                   reverse=True)
        for sx, sy, tex, sc in items:
            self._draw_sprite(px, py, angle, bob_offset, sx, sy, tex, sc)

    def draw_crosshair(self, bob_offset=0):
        cx = S.RENDER_W // 2
        cy = S.RENDER_H // 2 + bob_offset - int(self.recoil)
        pygame.draw.line(self.screen, (255, 255, 255),
                         (cx - 6, cy), (cx + 6, cy), 1)
        pygame.draw.line(self.screen, (255, 255, 255),
                         (cx, cy - 6), (cx, cy + 6), 1)

    def draw_muzzle_flash(self, bob_offset=0):
        # Жёлтая сфера при выстреле убрана.
        return