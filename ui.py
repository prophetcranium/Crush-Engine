import pygame
import settings as S


class UI:
    def __init__(self, screen, input_handler):
        self.screen = screen
        self.inp = input_handler
        self.font = pygame.font.SysFont("monospace", 14)
        self.font_small = pygame.font.SysFont("monospace", 11)
        self.font_big = pygame.font.SysFont("monospace", 26, bold=True)

    def draw(self, game_map, player, has_door, hint_text,
             hint_timer, hint_color, level_done, level_done_timer, fps):
        self._draw_joystick()
        self._draw_fire_btn()
        self._draw_use_btn(has_door, game_map, player)
        self._draw_weapon_btn()
        self._draw_hud(game_map, player, fps)
        self._draw_hints(has_door, game_map, player, hint_text, hint_timer, hint_color)
        if level_done and not player.dead:
            self._draw_level_done()

    def _draw_joystick(self):
        st = self.inp.state
        c = self.inp.joy_center
        pygame.draw.circle(self.screen, (35, 35, 35), c, S.JOY_RADIUS)
        pygame.draw.circle(self.screen, (100, 100, 100), c, S.JOY_RADIUS, 2)
        kx = c[0] + int(st.joy_dx * S.JOY_RADIUS * 0.75)
        ky = c[1] + int(st.joy_dy * S.JOY_RADIUS * 0.75)
        color = (90, 180, 255) if st.joy_active else (140, 140, 140)
        pygame.draw.circle(self.screen, color, (kx, ky), S.JOY_KNOB)
        pygame.draw.circle(self.screen, (255, 255, 255), (kx, ky), S.JOY_KNOB, 1)

    def _draw_fire_btn(self):
        pressed = self.inp.state.fire_pressed
        base = (200, 50, 50) if pressed else (140, 40, 40)
        edge = (255, 200, 200)
        c = self.inp.fire_center
        pygame.draw.circle(self.screen, base, c, self.inp.fire_radius)
        pygame.draw.circle(self.screen, edge, c, self.inp.fire_radius, 2)
        label = self.font.render("A", True, (255, 255, 255))
        self.screen.blit(label, (c[0] - label.get_width() // 2,
                                 c[1] - label.get_height() // 2))

    def _draw_use_btn(self, has_door, game_map, player):
        if has_door:
            dtype = game_map.door_type[has_door]
            need = game_map.door_requires_key.get(has_door)
            if need and need not in player.keys:
                base = (90, 80, 40)
            elif dtype == 'gold':
                base = (200, 170, 20)
            elif dtype == 'silver':
                base = (170, 180, 200)
            else:
                base = (60, 140, 60)
        else:
            base = (50, 50, 50)
        if self.inp.state.use_pressed:
            base = tuple(min(255, c + 40) for c in base)
        r = self.inp.use_btn
        pygame.draw.circle(self.screen, base, r.center, r.width // 2)
        pygame.draw.circle(self.screen, (220, 220, 220), r.center, r.width // 2, 2)
        label = self.font.render("U", True, (255, 255, 255))
        self.screen.blit(label, (r.centerx - label.get_width() // 2,
                                 r.centery - label.get_height() // 2))

    def _draw_weapon_btn(self):
        r = self.inp.weapon_btn
        pygame.draw.rect(self.screen, (60, 60, 90), r, border_radius=6)
        pygame.draw.rect(self.screen, (150, 150, 200), r, 2, border_radius=6)
        label = self.font_small.render("Q", True, (255, 255, 255))
        self.screen.blit(label, (r.centerx - label.get_width() // 2,
                                 r.centery - label.get_height() // 2))

    def _draw_bar(self, x, y, w, h, value, max_value, color):
        pygame.draw.rect(self.screen, (40, 40, 40), (x, y, w, h), border_radius=2)
        if max_value > 0:
            fill_w = int(w * (value / max_value))
            if fill_w > 0:
                pygame.draw.rect(self.screen, color, (x, y, fill_w, h),
                                 border_radius=2)
        pygame.draw.rect(self.screen, (100, 100, 100), (x, y, w, h), 1,
                         border_radius=2)

    def _draw_hud(self, game_map, player, fps):
        hp_col = (255, 80, 80) if player.hp < 30 else (100, 255, 100)
        self.screen.blit(
            self.font_small.render(f"HP {player.hp}", True, hp_col), (6, 6))
        self._draw_bar(6, 20, 80, 8, player.hp, player.max_hp, hp_col)
        self.screen.blit(
            self.font_small.render(f"ARMOR {player.armor}", True, (120, 200, 255)),
            (6, 30))
        self._draw_bar(6, 44, 80, 8, player.armor, player.max_armor,
                       (120, 200, 255))

        info_x = 110
        info_y = 6
        self.screen.blit(
            self.font_small.render(f"SCORE: {game_map.score}",
                                   True, (255, 230, 80)), (info_x, info_y))
        info_y += 14
        keys_str = ",".join(sorted(player.keys)) if player.keys else "—"
        self.screen.blit(
            self.font_small.render(f"KEYS: {keys_str}",
                                   True, (200, 220, 255)), (info_x, info_y))
        info_y += 14
        w = player.current_weapon_def()
        if w:
            ammo_txt = ""
            if w['type'] == 'ranged':
                ammo_txt = f" [{player.ammo.get(w['ammo'], 0)}]"
            self.screen.blit(
                self.font_small.render(f"WEAPON: {w['name']}{ammo_txt}",
                                       True, (255, 220, 160)), (info_x, info_y))
        else:
            self.screen.blit(
                self.font_small.render("WEAPON: —", True, (160, 160, 160)),
                (info_x, info_y))

        self.screen.blit(self.font_small.render(f"FPS:{int(fps)}", True,
                                                (180, 180, 180)),
                         (S.RENDER_W - 60, 6))

    def _draw_hints(self, has_door, game_map, player, hint_text, hint_timer, hint_color):
        if has_door:
            dtype = game_map.door_type[has_door]
            need = game_map.door_requires_key.get(has_door)
            if dtype == 'exit':
                return
            if need and need not in player.keys:
                txt, col = "[U] Нужен ключ", (255, 200, 100)
            else:
                txt, col = "[U] Открыть/закрыть", (200, 255, 200)
            h = self.font_small.render(txt, True, col)
            self.screen.blit(h, (S.RENDER_W // 2 - h.get_width() // 2,
                                 S.RENDER_H // 2 + 25))
        elif hint_timer > 0:
            h = self.font_small.render(hint_text, True, hint_color)
            self.screen.blit(h, (S.RENDER_W // 2 - h.get_width() // 2,
                                 S.RENDER_H // 2 + 25))

    def _draw_level_done(self):
        overlay = pygame.Surface((S.RENDER_W, S.RENDER_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        t1 = self.font_big.render("УРОВЕНЬ ПРОЙДЕН!", True, (255, 240, 120))
        self.screen.blit(t1, (S.RENDER_W // 2 - t1.get_width() // 2,
                              S.RENDER_H // 2 - 30))
        t2 = self.font.render("Нажми [U] для продолжения", True, (255, 255, 255))
        self.screen.blit(t2, (S.RENDER_W // 2 - t2.get_width() // 2,
                              S.RENDER_H // 2 + 20))