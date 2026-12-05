"""
Генератор пустых атласов.
Создаёт: atlas_walls.png, atlas_doors.png, atlas_pickups.png,
         atlas_enemies.png, atlas_ui.png.
"""

import os
import sys
import traceback

try:
    import pygame
except ImportError:
    print("[!] pygame не установлен. В Pydroid: Pip -> install pygame")
    sys.exit(1)

import settings as S


GEN_CELL = 64
GEN_PADDING = S.ATLAS_PADDING
GEN_SPACING = S.ATLAS_SPACING
COLS = S.ATLAS_COLS
ROWS = S.ATLAS_ROWS

ATLAS_W = 2 * GEN_PADDING + COLS * GEN_CELL + (COLS - 1) * GEN_SPACING
ATLAS_H = 2 * GEN_PADDING + ROWS * GEN_CELL + (ROWS - 1) * GEN_SPACING

BG_COLOR = (0, 0, 0, 0)
GRID_COLOR = (80, 80, 90, 255)
LABEL_COLOR = (120, 120, 140, 255)
GUIDE_COLOR = (0, 200, 100)


def cell_rect(col, row):
    x = GEN_PADDING + col * (GEN_CELL + GEN_SPACING)
    y = GEN_PADDING + row * (GEN_CELL + GEN_SPACING)
    return pygame.Rect(x, y, GEN_CELL, GEN_CELL)


def draw_base(font_small):
    surf = pygame.Surface((ATLAS_W, ATLAS_H), pygame.SRCALPHA)
    surf.fill(BG_COLOR)
    for r in range(ROWS):
        for c in range(COLS):
            rect = cell_rect(c, r)
            dark = (25, 25, 30, 255) if (c + r) % 2 == 0 else (35, 35, 42, 255)
            pygame.draw.rect(surf, dark, rect)
            pygame.draw.rect(surf, GRID_COLOR, rect, 1)
            lbl = font_small.render(f"{c},{r}", True, LABEL_COLOR)
            surf.blit(lbl, (rect.x + 2, rect.y + 2))
    return surf


def draw_guides(surf, font, guides):
    for (c, r), text in guides.items():
        rect = cell_rect(c, r)
        pygame.draw.rect(surf, GUIDE_COLOR, rect, 2)
        lbl = font.render(text, True, GUIDE_COLOR)
        surf.blit(lbl, (rect.x + 2, rect.bottom - lbl.get_height() - 2))


def save(surf, filename):
    path = os.path.join(S.BASE_DIR, filename)
    try:
        pygame.image.save(surf, path)
        print(f"[+] {filename}: {ATLAS_W}×{ATLAS_H} -> {path}")
    except Exception as ex:
        print(f"[!] Не удалось сохранить {filename}: {ex}")


def generate_walls(font, font_small):
    surf = draw_base(font_small)
    guides = {}
    for i in range(S.WALL_VARIANTS):
        c = i % COLS
        r = i // COLS
        guides[(c, r)] = f"W{i}"
    draw_guides(surf, font, guides)
    save(surf, S.ATLAS_WALLS_FILE)


def generate_doors(font, font_small):
    surf = draw_base(font_small)
    guides = {
        S.IDX_DOOR_NORMAL: "door normal",
        S.IDX_DOOR_EXIT:   "door exit",
        S.IDX_DOOR_GOLD:   "door gold",
        S.IDX_DOOR_SILVER: "door silver",
    }
    draw_guides(surf, font, guides)
    save(surf, S.ATLAS_DOORS_FILE)


def generate_pickups(font, font_small):
    surf = draw_base(font_small)
    guides = {}
    guides[S.IDX_KEY_NORMAL] = "key normal"
    guides[S.IDX_KEY_EXIT] = "key exit"
    guides[S.IDX_KEY_GOLD] = "key gold"
    guides[S.IDX_KEY_SILVER] = "key silver"
    guides[S.IDX_HEALTH] = "medkit"
    guides[S.IDX_ARMOR] = "armor"
    for aid, cell in S.IDX_AMMO.items():
        guides[cell] = f"ammo {aid}"
    for wid, cell in S.IDX_WEAPON.items():
        guides[cell] = f"weap {wid}"
    for tid, cell in S.IDX_TREASURE.items():
        guides[cell] = f"treas {tid}"
    draw_guides(surf, font, guides)
    save(surf, S.ATLAS_PICKUPS_FILE)


def generate_enemies(font, font_small):
    surf = draw_base(font_small)
    guides = {}
    for eid in S.ENEMY_IDS:
        for fi, fname in enumerate(S.ENEMY_FRAME_NAMES):
            cell = S.enemy_frame_cell(eid, fi)
            if cell is not None:
                guides[cell] = f"{eid[:4]} {fname}"
    draw_guides(surf, font, guides)
    save(surf, S.ATLAS_ENEMIES_FILE)


def generate_ui(font, font_small):
    surf = draw_base(font_small)
    save(surf, S.ATLAS_UI_FILE)


def main():
    print("[i] Генератор атласов запущен")
    try:
        pygame.init()
    except Exception as ex:
        print("[!] pygame.init упал:", ex)
        traceback.print_exc()
        return

    try:
        pygame.display.set_mode((64, 64))
        pygame.display.set_caption("Atlas Generator")
    except Exception as ex:
        print("[!] Не удалось создать display:", ex)
        traceback.print_exc()
        pygame.quit()
        return

    try:
        font = pygame.font.SysFont("monospace", 11)
        font_small = pygame.font.SysFont("monospace", 9)
    except Exception:
        font = pygame.font.Font(None, 14)
        font_small = pygame.font.Font(None, 12)

    print(f"[i] Размер атласа: {ATLAS_W}×{ATLAS_H}, ячейка {GEN_CELL}")

    try:
        generate_walls(font, font_small)
        generate_doors(font, font_small)
        generate_pickups(font, font_small)
        generate_enemies(font, font_small)
        generate_ui(font, font_small)
    except Exception as ex:
        print("[!] Ошибка при генерации:", ex)
        traceback.print_exc()
        pygame.quit()
        return

    print("[i] Готово. Открывай PNG в редакторе и рисуй поверх сетки.")
    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print("[!] Критическая ошибка:")
        traceback.print_exc()
        try:
            pygame.quit()
        except Exception:
            pass
        sys.exit(1)