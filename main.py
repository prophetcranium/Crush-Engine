import os
import pygame

import settings as S
import level_loader
from atlas import Atlas, Textures
from map_data import GameMap
from player import Player
from raycaster import Raycaster
from renderer import Renderer
from input_handler import InputHandler
from ui import UI


def init_pygame():
    os.environ['SDL_VIDEO_FULLSCREEN_HEADLESS'] = '1'
    os.environ['SDL_HINT_ORIENTATIONS'] = 'LandscapeLeft LandscapeRight'
    os.environ['SDL_ORIENTATIONS'] = 'LandscapeLeft LandscapeRight'
    pygame.init()
    screen = pygame.display.set_mode(
        (S.RENDER_W, S.RENDER_H),
        pygame.FULLSCREEN | pygame.SCALED | pygame.DOUBLEBUF
    )
    pygame.display.set_caption("Raycaster Modular")
    return screen


class Game:
    def __init__(self):
        self.screen = init_pygame()
        self.clock = pygame.time.Clock()

        atlases = {
            'walls':   Atlas(S.ATLAS_WALLS_CANDIDATES,   "atlas_walls"),
            'doors':   Atlas(S.ATLAS_DOORS_CANDIDATES,   "atlas_doors"),
            'pickups': Atlas(S.ATLAS_PICKUPS_CANDIDATES, "atlas_pickups"),
            'enemies': Atlas(S.ATLAS_ENEMIES_CANDIDATES, "atlas_enemies"),
            'ui':      Atlas(S.ATLAS_UI_CANDIDATES,      "atlas_ui"),
        }
        if S.DEBUG_ATLAS:
            for key, at in atlases.items():
                if at.ok:
                    at.save_debug(os.path.join(
                        S.BASE_DIR, f"_atlas_{key}_debug.png"))
        self.atlases = atlases
        self.textures = Textures(atlases)

        self.level_index = 1
        self.level_data = None
        self.game_map = None
        self.player = Player()
        self.raycaster = None
        self.renderer = Renderer(self.screen, self.textures,
                                 GameMap(), Raycaster(GameMap()))
        self.input = InputHandler()
        self.ui = UI(self.screen, self.input)

        self.hint_text = ""
        self.hint_timer = 0.0
        self.hint_color = (255, 255, 255)
        self.level_done_timer = 0.0
        self.shot_cooldown = 0.0

        self.all_done = False
        self.running = True

        self._give_start_weapon()
        self.load_level(1)

    def _give_start_weapon(self):
        self.player.give_weapon('fist')

    def load_level(self, index):
        data = level_loader.load_level(index)
        if data is None:
            self.all_done = True
            self.set_hint(f"Уровень {index} не найден — игра пройдена!",
                          (255, 240, 120), 3.0)
            return False

        self.level_index = index
        self.level_data = data
        self.game_map = GameMap(data)
        self.player.set_start(data.start_x, data.start_y, data.start_angle)
        self.player.hp = self.player.max_hp
        self.player.armor = 0
        self.player.dead = False
        self.player.death_timer = 0.0
        if not self.player.weapons:
            self.player.give_weapon('fist')
        self.raycaster = Raycaster(self.game_map)
        self.renderer.map = self.game_map
        self.renderer.rc = self.raycaster
        self.renderer.set_level(index)
        self.level_done_timer = 0.0
        self.shot_cooldown = 0.0
        self.renderer.recoil = 0.0
        self.renderer.muzzle_flash = 0.0
        self.set_hint(f"Уровень {index}", (200, 255, 200), 1.5)
        return True

    def next_level(self):
        self.load_level(self.level_index + 1)

    def restart_current_level(self):
        if self.level_data is not None:
            self.load_level(self.level_index)
        else:
            self.load_level(1)

    def restart(self):
        self.all_done = False
        self.player.reset()
        self._give_start_weapon()
        self.load_level(1)

    def set_hint(self, text, color=(255, 255, 255), duration=1.5):
        self.hint_text = text
        self.hint_color = color
        self.hint_timer = duration

    def handle_use(self):
        if self.player.dead:
            if self.player.death_timer > 1.0:
                self.restart_current_level()
            return
        if self.all_done:
            if self.level_done_timer > 0.5:
                self.restart()
            return
        if self.game_map.level_done and self.level_done_timer > 0.5:
            self.next_level()
            return
        cell = self.game_map.find_door_in_front(
            self.player.x, self.player.y, self.player.angle, S.DOOR_REACH)
        if cell is None:
            self.set_hint("Рядом нет двери", (255, 200, 200), 1.2)
            return
        need = self.game_map.door_requires_key.get(cell)
        if need and need not in self.player.keys:
            self.set_hint("Нужен ключ!", (255, 120, 120), 1.5)
            return
        self.game_map.toggle_door(cell)

    def handle_fire(self):
        if self.player.dead:
            return
        if self.all_done or self.game_map.level_done:
            return
        if self.shot_cooldown > 0:
            return
        w = self.player.current_weapon_def()
        if w is None:
            return
        if not self.player.can_shoot():
            self.set_hint("Нет патронов!", (255, 120, 120), 1.0)
            return
        self.shot_cooldown = w['cd']
        self.renderer.trigger_shot_effect()
        result = self.game_map.hit_enemy_at(
            self.player.x, self.player.y, self.player.angle,
            w['range'], w['dmg'])
        if result == 'hit':
            self.set_hint("Попадание!", (255, 200, 100), 0.6)
        elif result:
            self.set_hint(f"Убит: {result}", (100, 255, 120), 1.2)
        self.player.consume_ammo()

    def update(self, dt):
        if self.game_map is None:
            return

        self.game_map.update_doors(dt, S.DOOR_SPEED, S.DOOR_AUTOCLOSE_TIME)
        self.renderer.update_effects(dt)
        if self.hint_timer > 0:
            self.hint_timer -= dt
        if self.shot_cooldown > 0:
            self.shot_cooldown -= dt
        if (self.game_map.level_done or self.all_done):
            self.level_done_timer += dt

        if self.player.dead:
            self.player.death_timer += dt

        st = self.input.state

        if st.exit_requested:
            self.running = False
            return
        if st.use_requested:
            self.handle_use()
            st.use_requested = False
        if st.fire_requested:
            self.handle_fire()
            st.fire_requested = False
        if st.weapon_switch:
            if not self.player.dead:
                self.player.switch_weapon(st.weapon_switch)
            st.weapon_switch = 0

        is_moving = False
        if not self.all_done and not self.game_map.level_done \
           and not self.player.dead:
            if st.joy_active and (abs(st.joy_dx) > 0.15 or abs(st.joy_dy) > 0.15):
                fwd = -st.joy_dy
                strafe = st.joy_dx
                if abs(fwd) > 0.15:
                    if self.player.move_forward(fwd * S.MOVE_SPEED * dt, self.game_map):
                        is_moving = True
                if abs(strafe) > 0.15:
                    if self.player.move_strafe(strafe * S.MOVE_SPEED * dt, self.game_map):
                        is_moving = True

            if st.turn_delta:
                self.player.rotate(st.turn_delta)

            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.player.rotate(-S.ROT_SPEED * dt)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.player.rotate(S.ROT_SPEED * dt)
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                if self.player.move_forward(S.MOVE_SPEED * dt, self.game_map):
                    is_moving = True
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                if self.player.move_forward(-S.MOVE_SPEED * dt, self.game_map):
                    is_moving = True

            events = self.game_map.try_pickup(self.player.x, self.player.y)
            for ev in events:
                if ev[0] == 'key':
                    self.player.give_key(ev[1])
                    self.set_hint(f"Ключ: {ev[1]}", (255, 230, 80), 1.5)
                elif ev[0] == 'ammo':
                    self.player.give_ammo(ev[1], 15)
                    self.set_hint(f"Патроны: {ev[1]} +15",
                                  (255, 230, 80), 1.5)
                elif ev[0] == 'health':
                    got = self.player.heal(ev[1])
                    if got > 0:
                        self.set_hint(f"+{got} HP", (100, 255, 120), 1.5)
                    else:
                        self.set_hint("HP полное", (200, 200, 200), 1.0)
                elif ev[0] == 'armor':
                    got = self.player.give_armor(ev[1])
                    if got > 0:
                        self.set_hint(f"+{got} брони", (120, 200, 255), 1.5)
                    else:
                        self.set_hint("Броня полная", (200, 200, 200), 1.0)
                elif ev[0] == 'weapon':
                    wid = ev[1]
                    wdef = next((w for w in S.WEAPONS if w['id'] == wid), None)
                    name = wdef['name'] if wdef else wid
                    was_new = wid not in self.player.weapons
                    self.player.give_weapon(wid)
                    if was_new:
                        self.set_hint(f"Оружие: {name}", (200, 220, 255), 1.5)
                    else:
                        if wdef and wdef['type'] == 'ranged' and wdef['ammo']:
                            self.player.give_ammo(wdef['ammo'], 10)
                            self.set_hint(f"Патроны к {name} +10",
                                          (200, 220, 255), 1.2)
                        else:
                            self.set_hint(f"{name} уже есть",
                                          (200, 200, 200), 1.0)
                elif ev[0] == 'treasure':
                    self.set_hint(f"Сокровище +{ev[2]} очков",
                                  (255, 240, 120), 1.5)
                    self.player.score = self.game_map.score

            self.game_map.update_enemies(dt, self.player)
            if self.player.dead:
                self.set_hint("Вы погибли! [U] перезапуск",
                              (255, 120, 120), 3.0)

            if not self.player.dead:
                self.game_map.check_level_exit(self.player.x, self.player.y)

            if keys[pygame.K_n]:
                self.next_level()
            elif keys[pygame.K_b]:
                self.restart_current_level()

        self.player.update_bob(dt, is_moving and not self.game_map.level_done
                               and not self.player.dead)

    def render(self):
        if self.game_map is None:
            return
        bob = self.player.get_bob_offset()
        self.renderer.draw_background(bob)
        self.renderer.draw_walls(self.player.x, self.player.y, self.player.angle, bob)
        self.renderer.draw_entities(self.player.x, self.player.y,
                                    self.player.angle, bob)
        self.renderer.draw_crosshair(bob)
        self.renderer.draw_muzzle_flash(bob)

        has_door = self.game_map.find_door_in_front(
            self.player.x, self.player.y, self.player.angle, S.DOOR_REACH)

        self.ui.draw(
            game_map=self.game_map,
            player=self.player,
            has_door=has_door,
            hint_text=self.hint_text,
            hint_timer=self.hint_timer,
            hint_color=self.hint_color,
            level_done=self.game_map.level_done or self.all_done,
            level_done_timer=self.level_done_timer,
            fps=self.clock.get_fps(),
        )

        if self.player.dead:
            overlay = pygame.Surface((S.RENDER_W, S.RENDER_H), pygame.SRCALPHA)
            overlay.fill((80, 0, 0, 200))
            self.screen.blit(overlay, (0, 0))
            big = pygame.font.SysFont("monospace", 26, bold=True)
            t1 = big.render("ВЫ ПОГИБЛИ", True, (255, 80, 80))
            self.screen.blit(t1, (S.RENDER_W // 2 - t1.get_width() // 2,
                                  S.RENDER_H // 2 - 50))
            mid = pygame.font.SysFont("monospace", 14)
            t2 = mid.render(f"Очки: {self.game_map.score}", True, (255, 255, 255))
            self.screen.blit(t2, (S.RENDER_W // 2 - t2.get_width() // 2,
                                  S.RENDER_H // 2 - 10))
            if self.player.death_timer > 1.0:
                t3 = mid.render("Нажми [U] для перезапуска уровня",
                                True, (200, 200, 200))
                self.screen.blit(t3, (S.RENDER_W // 2 - t3.get_width() // 2,
                                      S.RENDER_H // 2 + 20))
            return

        if self.all_done:
            overlay = pygame.Surface((S.RENDER_W, S.RENDER_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            self.screen.blit(overlay, (0, 0))
            big = pygame.font.SysFont("monospace", 24, bold=True)
            t1 = big.render("ВСЕ УРОВНИ ПРОЙДЕНЫ!", True, (255, 240, 120))
            self.screen.blit(t1, (S.RENDER_W // 2 - t1.get_width() // 2,
                                  S.RENDER_H // 2 - 30))
            mid = pygame.font.SysFont("monospace", 14)
            t2 = mid.render("Нажми [U] для перезапуска", True, (255, 255, 255))
            self.screen.blit(t2, (S.RENDER_W // 2 - t2.get_width() // 2,
                                  S.RENDER_H // 2 + 10))

    def run(self):
        while self.running:
            dt = self.clock.tick(S.FPS) / 1000.0
            events = pygame.event.get()
            self.input.process_events(events)
            self.update(dt)
            self.render()
            pygame.display.flip()
            self.input.clear_frame_flags()

        pygame.quit()


if __name__ == "__main__":
    Game().run()