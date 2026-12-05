import math
import pygame
import settings as S


class InputState:
    def __init__(self):
        self.joy_active = False
        self.joy_dx = 0.0
        self.joy_dy = 0.0
        self.turn_delta = 0.0
        self.use_pressed = False
        self.fire_pressed = False
        self.exit_requested = False
        self.use_requested = False
        self.fire_requested = False
        self.weapon_switch = 0

class InputHandler:
    def __init__(self):
        self.joy_center = (85, S.RENDER_H - 85)
        self.use_btn = pygame.Rect(S.RENDER_W - 85, S.RENDER_H - 85, 60, 60)
        self.fire_center = (S.RENDER_W - 130, S.RENDER_H - 70)
        self.fire_radius = S.FIRE_BTN_RADIUS
        self.fire_rect = pygame.Rect(
            self.fire_center[0] - self.fire_radius,
            self.fire_center[1] - self.fire_radius,
            self.fire_radius * 2,
            self.fire_radius * 2,
        )
        # кнопка смены оружия — под FPS, но выше прежней позиции
        # FPS рисуется в (RENDER_W-60, 6) шрифтом 11 → занимает ~14 px
        # ставим кнопку ниже, чтобы не перекрывалась, и с отступом
        self.weapon_btn = pygame.Rect(
            S.RENDER_W - 60, 24, 50, 30)

        self.fingers = {}
        self.joy_finger = None
        self.turn_finger = None
        self.turn_last_x = 0.0

        self.mouse_joy = False
        self.mouse_turn = False
        self.mouse_turn_x = 0

        self.state = InputState()

    def is_joy_zone(self, x, y):
        return x < S.RENDER_W // 2

    def is_turn_zone(self, x, y):
        return (x >= S.RENDER_W // 2
                and not self.use_btn.collidepoint(x, y)
                and not self.fire_rect.collidepoint(x, y)
                and not self.weapon_btn.collidepoint(x, y))

    def _joy_update(self, mx, my):
        dx = mx - self.joy_center[0]
        dy = my - self.joy_center[1]
        dist = math.hypot(dx, dy)
        if dist > 0:
            norm = min(1.0, dist / S.JOY_RADIUS)
            self.state.joy_dx = (dx / dist) * norm
            self.state.joy_dy = (dy / dist) * norm

    def process_events(self, events):
        self.state.turn_delta = 0.0

        for e in events:
            if e.type == pygame.QUIT:
                self.state.exit_requested = True

            elif e.type == pygame.FINGERDOWN:
                fx = e.x * S.RENDER_W
                fy = e.y * S.RENDER_H
                fid = e.finger_id
                if self.fire_rect.collidepoint(fx, fy):
                    self.fingers[fid] = 'fire'
                    self.state.fire_pressed = True
                    self.state.fire_requested = True
                elif self.use_btn.collidepoint(fx, fy):
                    self.fingers[fid] = 'btn'
                    self.state.use_pressed = True
                    self.state.use_requested = True
                elif self.weapon_btn.collidepoint(fx, fy):
                    self.fingers[fid] = 'weapon'
                    self.state.weapon_switch = 1
                elif self.is_joy_zone(fx, fy):
                    self.fingers[fid] = 'joy'
                    self.joy_finger = fid
                    self.state.joy_active = True
                    self._joy_update(fx, fy)
                elif self.is_turn_zone(fx, fy):
                    self.fingers[fid] = 'turn'
                    self.turn_finger = fid
                    self.turn_last_x = fx

            elif e.type == pygame.FINGERMOTION:
                fx = e.x * S.RENDER_W
                fy = e.y * S.RENDER_H
                zone = self.fingers.get(e.finger_id)
                if zone == 'joy':
                    self._joy_update(fx, fy)
                elif zone == 'turn':
                    dx = fx - self.turn_last_x
                    if abs(dx) > 2:
                        self.state.turn_delta += dx * 0.012
                        self.turn_last_x = fx

            elif e.type == pygame.FINGERUP:
                zone = self.fingers.pop(e.finger_id, None)
                if zone == 'joy':
                    self.joy_finger = None
                    self.state.joy_active = False
                    self.state.joy_dx = 0.0
                    self.state.joy_dy = 0.0
                elif zone == 'turn':
                    self.turn_finger = None
                elif zone == 'btn':
                    self.state.use_pressed = False
                elif zone == 'fire':
                    self.state.fire_pressed = False

            elif e.type == pygame.MOUSEBUTTONDOWN:
                mx, my = e.pos
                if e.button == 4:
                    self.state.weapon_switch = -1
                elif e.button == 5:
                    self.state.weapon_switch = 1
                elif e.button == 1:
                    if self.fire_rect.collidepoint(mx, my):
                        self.state.fire_pressed = True
                        self.state.fire_requested = True
                    elif self.use_btn.collidepoint(mx, my):
                        self.state.use_pressed = True
                        self.state.use_requested = True
                    elif self.weapon_btn.collidepoint(mx, my):
                        self.state.weapon_switch = 1
                    elif self.is_joy_zone(mx, my):
                        self.mouse_joy = True
                        self.joy_finger = -1
                        self.state.joy_active = True
                        self._joy_update(mx, my)
                    elif self.is_turn_zone(mx, my):
                        self.mouse_turn = True
                        self.mouse_turn_x = mx

            elif e.type == pygame.MOUSEMOTION:
                mx, my = e.pos
                if self.mouse_joy:
                    self._joy_update(mx, my)
                if self.mouse_turn:
                    dx = mx - self.mouse_turn_x
                    if abs(dx) > 2:
                        self.state.turn_delta += dx * 0.012
                        self.mouse_turn_x = mx

            elif e.type == pygame.MOUSEBUTTONUP:
                if self.mouse_joy:
                    self.mouse_joy = False
                    self.joy_finger = None
                    self.state.joy_active = False
                    self.state.joy_dx = 0.0
                    self.state.joy_dy = 0.0
                if self.mouse_turn:
                    self.mouse_turn = False
                self.state.use_pressed = False
                self.state.fire_pressed = False

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.state.exit_requested = True
                elif e.key == pygame.K_e:
                    self.state.use_requested = True
                elif e.key == pygame.K_SPACE or e.key == pygame.K_f:
                    self.state.fire_requested = True
                elif e.key == pygame.K_q:
                    self.state.weapon_switch = -1
                elif e.key == pygame.K_TAB:
                    self.state.weapon_switch = 1

        return self.state

    def clear_frame_flags(self):
        self.state.use_requested = False
        self.state.exit_requested = False
        self.state.fire_requested = False
        self.state.weapon_switch = 0