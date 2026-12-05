"""
Генератор пустых атласов:
atlas_walls.png, atlas_doors.png, atlas_pickups.png,
atlas_enemies.png, atlas_decor.png
"""
import os
import sys
import traceback

try:
    import pygame
except ImportError:
    print("[!] pygame не установлен.")
    sys.exit(1)

import settings as S


CELL = 64
PAD = S.ATLAS_PADDING
SP = S.ATLAS_SPACING
COLS = S.ATLAS_COLS
ROWS = S.ATLAS_ROWS
W = 2 * PAD + COLS * CELL + (COLS - 1) * SP
H = 2 * PAD + ROWS * CELL + (ROWS - 1) * SP

GUIDE = (0, 200, 100)


def cell_rect(c, r):
    return pygame.Rect(PAD + c * (CELL + SP), PAD + r * (CELL + SP), CELL, CELL)


def base(font):
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    for r in range(ROWS):
        for c in range(COLS):
            rect = cell_rect(c, r)
            color = (25, 25, 30, 255) if (c + r) % 2 == 0 else (35, 35, 42, 255)
            pygame.draw.rect(surf, color, rect)
            pygame.draw.rect(surf, (80, 80, 90), rect, 1)
            surf.blit(font.render(f"{c},{r}", True, (120, 120, 140)), (rect.x + 2, rect.y + 2))
    return surf


def guides(surf, font, g):
    for (c, r), text in g.items():
        rect = cell_rect(c, r)
        pygame.draw.rect(surf, GUIDE, rect, 2)
        surf.blit(font.render(text, True, GUIDE),
                  (rect.x + 2, rect.bottom - font.get_height() - 2))


def save(surf, name):
    path = os.path.join(S.BASE_DIR, name)
    pygame.image.save(surf, path)
    print(f"[+] {name}: {W}×{H}")


def gen_walls(font):
    surf = base(font)
    guides(surf, font, {(i % COLS, i // COLS): f"W{i}" for i in range(S.WALL_VARIANTS)})
    save(surf, S.ATLAS_WALLS_FILE)


def gen_doors(font):
    surf = base(font)
    guides(surf, font, {S.IDX_DOOR_NORMAL: "normal", S.IDX_DOOR_GOLD: "gold",
                        S.IDX_DOOR_SILVER: "silver", S.IDX_DOOR_BRONZE: "bronze"})
    save(surf, S.ATLAS_DOORS_FILE)


def gen_pickups(font):
    surf = base(font)
    g = {S.IDX_KEY_GOLD: "key gold", S.IDX_KEY_SILVER: "key silver",
         S.IDX_KEY_BRONZE: "key bronze", S.IDX_HEALTH: "medkit", S.IDX_ARMOR: "armor"}
    for aid, cell in S.IDX_AMMO.items(): g[cell] = f"ammo {aid}"
    for wid, cell in S.IDX_WEAPON.items(): g[cell] = f"weap {wid}"
    for tid, cell in S.IDX_TREASURE.items(): g[cell] = f"treas {tid}"
    guides(surf, font, g)
    save(surf, S.ATLAS_PICKUPS_FILE)


def gen_enemies(font):
    surf = base(font)
    g = {}
    for eid in S.ENEMY_IDS:
        for fi, fname in enumerate(S.ENEMY_FRAME_NAMES):
            cell = S.enemy_frame_cell(eid, fi)
            if cell: g[cell] = f"{eid[:4]} {fname}"
    guides(surf, font, g)
    save(surf, S.ATLAS_ENEMIES_FILE)


def gen_decor(font):
    surf = base(font)
    g = {}
    for i, did in enumerate(S.DECOR_IDS):
        d = S.decor_def(did)
        g[(i % COLS, i // COLS)] = f"{did[:5]} {'P' if d['passable'] else 'B'}"
    guides(surf, font, g)
    save(surf, S.ATLAS_DECOR_FILE)


def main():
    pygame.init()
    pygame.display.set_mode((64, 64))
    font = pygame.font.SysFont("monospace", 10)
    print(f"[i] Атлас {W}×{H}, ячейка {CELL}")
    gen_walls(font); gen_doors(font); gen_pickups(font)
    gen_enemies(font); gen_decor(font)
    print("[i] Готово.")
    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print("[!] Ошибка:", ex); traceback.print_exc()
        try: pygame.quit()
        except Exception: pass
        sys.exit(1)