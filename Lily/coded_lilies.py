import random
import math
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
import pygame
import imageio.v2 as imageio

# --- Configuration ---
IMAGE_PATH = "lily.jpg"          # Uses the high-detail procedural lily scene if lily.jpg is absent
OUTPUT_VIDEO = "coded_lilies.mp4"
WIDTH, HEIGHT = 720, 1080
FPS = 60
LINES_PER_FRAME = 750            # Fast, smooth progressive build-up
TOTAL_STROKES = 110000           # High stroke density for rich petal texture & speckles
HOLD_SECONDS = 2.5               # Hold on completed flower at the end
BG_COLOR = (4, 4, 7)


def draw_detailed_lily(surf, cx, cy, scale, base_angle, is_bud=False):
    """Render a high-detail botanical Stargazer lily with speckled petals and stamens."""
    if is_bud:
        # Closed green-pink bud at top right
        length = int(155 * scale)
        for step in range(length):
            t = step / length
            px = int(cx + math.cos(base_angle) * step)
            py = int(cy + math.sin(base_angle) * step)
            rad = int(math.sin(t * math.pi) * 26 * scale)
            r = int(115 + 65 * math.sin(t * math.pi))
            g = int(165 - 30 * t)
            b = int(45 + 30 * t)
            if rad > 0:
                pygame.draw.circle(surf, (r, g, b), (px, py), rad)
        return

    # Green stems radiating slightly from center
    stem_ang = math.radians(95)
    for s in range(int(260 * scale)):
        sx = int(cx + math.cos(stem_ang) * s + math.sin(s * 0.02) * 8)
        sy = int(cy + math.sin(stem_ang) * s)
        pygame.draw.circle(surf, (25, 85, 32), (sx, sy), max(2, int(6 * scale)))

    # 6 curved, tapered petals (3 outer, 3 inner)
    petal_offsets = [0, 62, 125, 185, 245, 305]
    for idx, deg in enumerate(petal_offsets):
        ang = math.radians(deg) + base_angle
        p_len = int((175 if idx % 2 == 0 else 155) * scale)
        curve = 0.22 if idx % 2 == 0 else -0.18

        for step in range(p_len):
            t = step / p_len
            cur_ang = ang + curve * (t ** 1.4)
            px = int(cx + math.cos(cur_ang) * step)
            py = int(cy + math.sin(cur_ang) * step)

            # Tapered lily petal width profile
            width = int(math.sin(t ** 0.75 * math.pi) * 44 * scale)
            if width <= 0:
                continue

            # Color gradient: lime-yellow throat -> rich crimson-magenta -> soft pink tip
            if t < 0.28:
                local_t = t / 0.28
                r = int(140 + 85 * local_t)
                g = int(195 - 165 * local_t)
                b = int(45 + 45 * local_t)
            else:
                local_t = (t - 0.28) / 0.72
                r = int(225 - 25 * local_t)
                g = int(30 + 25 * local_t)
                b = int(90 + 35 * local_t)

            # Pale pink outer rim for natural petal edge glow
            rim_col = (min(255, r + 30), min(255, g + 75), min(255, b + 75))
            pygame.draw.circle(surf, rim_col, (px, py), width)
            if width > 3:
                pygame.draw.circle(surf, (r, g, b), (px, py), width - 3)

            # Central darker midrib vein
            if 0.15 < t < 0.85:
                pygame.draw.circle(surf, (max(0, r - 45), max(0, g - 15), max(0, b - 20)), (px, py), max(1, int(2 * scale)))

            # Characteristic dark burgundy lily spots in the mid-petal zone
            if 0.22 < t < 0.72 and random.random() < 0.35:
                perp_ang = cur_ang + math.pi / 2
                offset_dist = random.uniform(-width * 0.65, width * 0.65)
                sx = int(px + math.cos(perp_ang) * offset_dist)
                sy = int(py + math.sin(perp_ang) * offset_dist)
                pygame.draw.circle(surf, (75, 8, 32), (sx, sy), max(1, int(2.5 * scale)))

    # 6 protruding stamens with orange-amber pollen anthers
    for s_idx in range(6):
        s_ang = base_angle + math.radians(s_idx * 58 + 20)
        s_len = int(95 * scale)
        for step in range(s_len):
            t = step / s_len
            cur_ang = s_ang + 0.35 * (t ** 1.6)
            sx = int(cx + math.cos(cur_ang) * step)
            sy = int(cy + math.sin(cur_ang) * step)
            pygame.draw.circle(surf, (150, 195, 55), (sx, sy), max(1, int(2 * scale)))

        # Orange anther tip
        ax = int(cx + math.cos(s_ang + 0.35) * s_len)
        ay = int(cy + math.sin(s_ang + 0.35) * s_len)
        anther_ang = s_ang + 1.1
        for a_step in range(-int(10 * scale), int(11 * scale)):
            px = int(ax + math.cos(anther_ang) * a_step)
            py = int(ay + math.sin(anther_ang) * a_step)
            pygame.draw.circle(surf, (235, 135, 20), (px, py), max(2, int(4 * scale)))


def load_and_prepare_image(path, w, h):
    try:
        img = Image.open(path).convert("RGB")
        img.thumbnail((w, h), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (w, h), (0, 0, 0))
        offset = ((w - img.width) // 2, (h - img.height) // 2)
        canvas.paste(img, offset)
        canvas = ImageEnhance.Sharpness(canvas).enhance(1.0)
        canvas = ImageEnhance.Contrast(canvas).enhance(1.25)
        return canvas
    except FileNotFoundError:
        random.seed(42)  # Consistent, balanced flower arrangement
        surf = pygame.Surface((w, h))
        surf.fill((0, 0, 0))

        # Top-right closed bud
        draw_detailed_lily(surf, 465, 250, 0.85, math.radians(-82), is_bud=True)
        # Upper-left main blossom
        draw_detailed_lily(surf, 235, 365, 0.95, math.radians(12))
        # Center-right main blossom
        draw_detailed_lily(surf, 515, 515, 1.05, math.radians(-18))
        # Lower-left blossom
        draw_detailed_lily(surf, 275, 725, 0.92, math.radians(28))

        raw = pygame.image.tostring(surf, "RGB")
        return Image.frombytes("RGB", (w, h), raw)


def capture_frame(surface):
    frame = pygame.surfarray.array3d(surface)
    return np.transpose(frame, (1, 0, 2))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Generative String-Art Lilies (Recording MP4...)")
    clock = pygame.time.Clock()

    pil_img = load_and_prepare_image(IMAGE_PATH, WIDTH, HEIGHT)
    pixels = np.array(pil_img, dtype=np.uint8)

    # Compute gradients so strokes flow smoothly along petal contours
    gray_arr = np.array(pil_img.convert("L"), dtype=np.float32)
    gy, gx = np.gradient(gray_arr)
    tangent_angles = np.arctan2(gx, -gy)

    edge_pil = pil_img.convert("L").filter(ImageFilter.FIND_EDGES)
    edges = np.array(edge_pil, dtype=np.float32) / 255.0

    brightness = pixels.sum(axis=2)
    flower_ys, flower_xs = np.where(brightness > 30)
    edge_ys, edge_xs = np.where(edges > 0.20)

    art_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    art_surface.fill((*BG_COLOR, 255))

    writer = imageio.get_writer(
        OUTPUT_VIDEO,
        fps=FPS,
        codec="libx264",
        quality=8,
        pixelformat="yuv420p",
    )

    strokes_drawn = 0
    hold_frames_remaining = int(FPS * HOLD_SECONDS)
    running = True

    print(f"Rendering and encoding {OUTPUT_VIDEO}...")

    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            if strokes_drawn < TOTAL_STROKES and len(flower_xs) > 0:
                progress = strokes_drawn / TOTAL_STROKES

                for _ in range(LINES_PER_FRAME):
                    # 1. Directional, color-matched petal & stamen strokes
                    idx = random.randrange(len(flower_xs))
                    x1, y1 = int(flower_xs[idx]), int(flower_ys[idx])
                    r1, g1, b1 = int(pixels[y1, x1, 0]), int(pixels[y1, x1, 1]), int(pixels[y1, x1, 2])

                    # Blend contour-following angle with slight organic jitter
                    flow_ang = tangent_angles[y1, x1] + random.uniform(-0.45, 0.45)

                    if progress < 0.35:
                        length = random.randint(14, 26)
                        alpha = 48
                    elif progress < 0.70:
                        length = random.randint(6, 14)
                        alpha = 75
                    else:
                        length = random.randint(2, 7)
                        alpha = 110

                    x2 = max(0, min(WIDTH - 1, int(x1 + math.cos(flow_ang) * length)))
                    y2 = max(0, min(HEIGHT - 1, int(y1 + math.sin(flow_ang) * length)))

                    if brightness[y2, x2] > 20:
                        r2, g2, b2 = int(pixels[y2, x2, 0]), int(pixels[y2, x2, 1]), int(pixels[y2, x2, 2])
                        color_diff = abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2)
                        if color_diff < 80:
                            pygame.draw.line(
                                art_surface,
                                (r1, g1, b1, alpha),
                                (x1, y1),
                                (x2, y2),
                                1,
                            )

                    # 2. Silky white/pink edge filaments around outer petals
                    if len(edge_xs) > 0 and random.random() < 0.32:
                        e_idx = random.randrange(len(edge_xs))
                        ex1, ey1 = int(edge_xs[e_idx]), int(edge_ys[e_idx])
                        e_ang = random.uniform(0, 2 * math.pi)
                        e_len = random.randint(10, 26)
                        ex2 = int(ex1 + math.cos(e_ang) * e_len)
                        ey2 = int(ey1 + math.sin(e_ang) * e_len)
                        pygame.draw.line(
                            art_surface,
                            (255, 238, 246, 36),
                            (ex1, ey1),
                            (ex2, ey2),
                            1,
                        )

                    # 3. Horizontal background scanline threads
                    if random.random() < 0.045:
                        sx2 = max(0, min(WIDTH - 1, x1 + random.randint(-210, 210)))
                        pygame.draw.line(
                            art_surface,
                            (185, 185, 200, 15),
                            (x1, y1),
                            (sx2, y1),
                            1,
                        )

                strokes_drawn += LINES_PER_FRAME
                screen.blit(art_surface, (0, 0))
                writer.append_data(capture_frame(screen))

            elif hold_frames_remaining > 0:
                screen.blit(art_surface, (0, 0))
                writer.append_data(capture_frame(screen))
                hold_frames_remaining -= 1

            else:
                running = False

            pygame.display.flip()
            clock.tick(FPS)

    finally:
        writer.close()
        pygame.quit()
        print(f"Done! Video saved to C:\\Users\\HP\\Flowers\\{OUTPUT_VIDEO}")


if __name__ == "__main__":
    main()