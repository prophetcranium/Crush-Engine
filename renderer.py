import math
import pygame
import settings as S


_FOG_LEVELS = 8
_FOG_MAX_DIST = 16.0


def _fog_q(dist):
    if dist >= _FOG_MAX_DIST:
        return _FOG_LEVELS - 1
    q = int(dist / _FOG_MAX_DIST * _FOG_LEVELS)
    return max(0, min(_FOG_LEVELS - 1, q))


def _is_visible(surf, threshold=8):
    if surf is None:
        return False
    try:
        return pygame.mask.from_surface(surf, threshold).count() > 0
    except Exception:
        return True


class Renderer:
    def __init__(self, screen, textures, game_map, raycaster):
        self.screen = screen
        self.tex = textures
        self.map = game_map
        self.rc = raycaster
        self.level_index = 1
        self._gradient = S.get_level_gradient(1)
        self._build_bg()
        self.recoil = 0.0
        self._sprite_cache = {}
        self._sprite_cache_max = 512
        self._decor_fallback = {}
        self._visible_cache = {}

    def set_level(self, index):
        self.level_index = index
        g = S.get_level_gradient(index)
        if g != self._gradient:
            self._gradient = g
            self._build_bg()

    def _build_bg(self):
        g = self._gradient
        ct, cb = g['ceiling_top'], g['ceiling_bottom']
        ft, fb = g['floor_top'], g['floor_bottom']
        surf = pygame.Surface((S.RENDER_W, S.RENDER_H)).convert()
        half = S.RENDER_H // 2
        for y in range(half):
            t = y / max(1, half - 1)
            surf.fill((int(ct[0] + (cb[0] - ct[0]) * t),
                       int(ct[1] + (cb[1] - ct[1]) * t),
                       int(ct[2] + (cb[2] - ct[2]) * t)),
                      (0, y, S.RENDER_W, 1))
        for y in range(half, S.RENDER_H):
            t = (y - half) / max(1, S.RENDER_H - half - 1)
            surf.fill((int(ft[0] + (fb[0] - ft[0]) * t),
                       int(ft[1] + (fb[1] - ft[1]) * t),
                       int(ft[2] + (fb[2] - ft[2]) * t)),
                      (0, y, S.RENDER_W, 1))
        pygame.draw.line(surf, (10, 10, 15), (0, half - 1), (S.RENDER_W, half - 1), 2)
        self._bg = surf

    def trigger_shot_effect(self):
        self.recoil = S.SHOT_RECOIL

    def update_effects(self, dt):
        if self.recoil > 0:
            self.recoil = max(0.0, self.recoil - dt * 60.0)

    def draw_background(self, bob_offset=0):
        self.screen.blit(self._bg, (0, bob_offset - int(self.recoil)))

    def draw_walls(self, px, py, angle, bob_offset=0):
        col_w = self.rc.col_w; rc = self.rc; z_buf = rc.z_buffer
        y_center = S.RENDER_H // 2 + bob_offset - int(self.recoil)
        fov_half = S.FOV / 2
        step_angle = S.FOV / S.NUM_RAYS
        max_h = S.RENDER_H * 3
        cast = rc.cast_ray; get_col = rc.get_column
        walls_dict = self.tex.walls; doors_dict = self.tex.doors
        door_type = self.map.door_type; door_open = self.map.doors
        tex_size = S.TEX_SIZE; screen_h = S.RENDER_H

        for i in range(S.NUM_RAYS):
            ray_angle = angle - fov_half + i * step_angle
            dist, tile, side, wall_x, door_cell, wall_char = cast(px, py, ray_angle)
            cos_corr = max(0.01, math.cos(ray_angle - angle))
            corrected = dist * cos_corr
            line_h = min(int(screen_h / corrected), max_h)
            y0 = y_center - line_h // 2
            if y0 >= screen_h or y0 + line_h <= 0:
                z_buf[i] = dist
                continue
            fogq = _fog_q(dist)
            if tile == 2 and door_cell is not None:
                dtype = door_type[door_cell]
                tex = doors_dict.get(dtype, doors_dict['normal'])
                visible_h = int(line_h * (1.0 - door_open[door_cell]))
                if visible_h <= 0:
                    z_buf[i] = 1e30
                    continue
                tex_x = int(wall_x * tex_size)
                if ((side == 0 and math.cos(ray_angle) > 0) or
                    (side == 1 and math.sin(ray_angle) < 0)):
                    tex_x = tex_size - 1 - tex_x
                tex_x = max(0, min(tex_size - 1, tex_x))
                col_surf = get_col(tex, tex_x, visible_h, 1.0 if side == 0 else 0.7, fogq)
                self.screen.blit(col_surf, (i * col_w, y0))
                z_buf[i] = dist
            else:
                wi = S.wall_index_from_char(wall_char)
                if wi < 0:
                    wi = 0
                tex = walls_dict.get(wi, walls_dict[0])
                tex_x = int(wall_x * tex_size)
                if ((side == 0 and math.cos(ray_angle) > 0) or
                    (side == 1 and math.sin(ray_angle) < 0)):
                    tex_x = tex_size - 1 - tex_x
                tex_x = max(0, min(tex_size - 1, tex_x))
                col_surf = get_col(tex, tex_x, line_h, 1.0 if side == 0 else 0.7, fogq)
                self.screen.blit(col_surf, (i * col_w, y0))
                z_buf[i] = dist

    def _scale(self, tex, size):
        key = (id(tex), size)
        s = self._sprite_cache.get(key)
        if s is None:
            w, h = tex.get_width(), tex.get_height()
            s = tex if size == w and size == h else pygame.transform.smoothscale(tex, (size, size))
            self._sprite_cache[key] = s
            if len(self._sprite_cache) > self._sprite_cache_max:
                self._sprite_cache.pop(next(iter(self._sprite_cache)))
        return s

    def _decor_fallback_sprite(self, did):
        if did in self._decor_fallback:
            return self._decor_fallback[did]
        ddef = S.decor_def(did)
        color = (100, 200, 100) if (ddef and ddef['passable']) else (200, 100, 80)
        surf = pygame.Surface((S.DECOR_SIZE, S.DECOR_SIZE), pygame.SRCALPHA)
        surf.fill(color)
        pygame.draw.rect(surf, (255, 255, 255), (0, 0, S.DECOR_SIZE, S.DECOR_SIZE), 2)
        self._decor_fallback[did] = surf
        return surf

    def _draw_sprite(self, px, py, angle, bob_offset, sx, sy, tex,
                     size_scale=1.0, voffset=0.0):
        dx = sx - px; dy = sy - py
        dist_sq = dx * dx + dy * dy
        if dist_sq < 0.01:
            return
        dist = math.sqrt(dist_sq)
        diff = (math.atan2(dy, dx) - angle + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) > S.FOV / 2 + 0.4:
            return
        screen_x = S.RENDER_W // 2 + int(diff / (S.FOV / 2) * (S.RENDER_W // 2))
        corrected = max(0.01, dist * math.cos(diff))
        line_h = min(int(S.RENDER_H / corrected), S.RENDER_H * 3)
        size = max(8, min(800, int(line_h * size_scale)))

        y_center = S.RENDER_H // 2 + bob_offset - int(self.recoil)
        wall_bottom = y_center + line_h // 2
        bottom_y = wall_bottom - int(line_h * voffset)
        top = bottom_y - size

        scaled = self._scale(tex, size)
        left = screen_x - size // 2
        if left >= S.RENDER_W or left + size <= 0 or top >= S.RENDER_H or top + size <= 0:
            return

        strip = 4; col_w = self.rc.col_w; z_buf = self.rc.z_buffer
        for sxp in range(0, size, strip):
            px_x = left + sxp
            if px_x < 0 or px_x >= S.RENDER_W:
                continue
            idx = min(S.NUM_RAYS - 1, max(0, int(px_x / col_w)))
            if dist > z_buf[idx]:
                continue
            self.screen.blit(scaled, (px_x, top),
                             (sxp, 0, min(strip, size - sxp), size))

    def _enemy_tex(self, e):
        frames = self.tex.enemies.get(e['type'])
        if not frames:
            return None
        idx = e.get('frame', 0)
        return frames[idx] if 0 <= idx < len(frames) else frames[0]

    def draw_entities(self, px, py, angle, bob_offset=0):
        items = []
        for cell, kid in self.map.keys_on_map.items():
            items.append((cell[0] + 0.5, cell[1] + 0.5,
                          self.tex.keys.get(kid, next(iter(self.tex.keys.values()))),
                          0.55, 0.0))
        for cell, aid in self.map.ammo_on_map.items():
            t = self.tex.ammo.get(aid)
            if t: items.append((cell[0] + 0.5, cell[1] + 0.5, t, 0.45, 0.0))
        for cell in self.map.health_on_map:
            items.append((cell[0] + 0.5, cell[1] + 0.5, self.tex.health, 0.5, 0.0))
        for cell in self.map.armor_on_map:
            items.append((cell[0] + 0.5, cell[1] + 0.5, self.tex.armor, 0.5, 0.0))
        for cell, wid in self.map.weapons_on_map.items():
            t = self.tex.weapons.get(wid)
            if t: items.append((cell[0] + 0.5, cell[1] + 0.5, t, 0.5, 0.0))
        for cell, t in self.map.treasures.items():
            if t['taken']: continue
            tex = self.tex.treasures.get(t['type'])
            if tex: items.append((cell[0] + 0.5, cell[1] + 0.5, tex, 0.6, 0.0))
        for cell, d in self.map.decor.items():
            if not d['alive']: continue
            tex = self.tex.decor.get(d['type'])
            if tex is None or not _is_visible(tex):
                tex = self._decor_fallback_sprite(d['type'])
            voff = 0.3 if d['type'] in ('lamp', 'web') else 0.0
            items.append((d['x'], d['y'], tex, 1.0, voff))
        for cell, e in self.map.enemies.items():
            if e.get('gone') or (not e['alive'] and e['state'] != 'death'):
                continue
            tex = self._enemy_tex(e)
            if tex: items.append((e['x'], e['y'], tex, 1.0, 0.0))

        items.sort(key=lambda it: (it[0] - px) ** 2 + (it[1] - py) ** 2, reverse=True)
        for sx, sy, tex, sc, voff in items:
            self._draw_sprite(px, py, angle, bob_offset, sx, sy, tex, sc, voff)

    def draw_crosshair(self, bob_offset=0):
        cx = S.RENDER_W // 2
        cy = S.RENDER_H // 2 + bob_offset - int(self.recoil)
        pygame.draw.line(self.screen, (255, 255, 255), (cx - 6, cy), (cx + 6, cy), 1)
        pygame.draw.line(self.screen, (255, 255, 255), (cx, cy - 6), (cx, cy + 6), 1)