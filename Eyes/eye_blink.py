import pygame
import math
import random
import sys

# --- CONFIGURATION ---
IMAGE_PATH = "eye.jpg"         # Your photo inside C:\Users\HP\Eye_Noor
ENABLE_BLINK = False           # Set to False to completely remove blinking and keep the pure portrait
COLS = 185                     # High horizontal dot count for fine hair strands & eye detail
CELL_SIZE = 4                  # Tight dot spacing
ROTATE_DEGREES = 0             # Locked to 0
CONTRAST = 1.70                # Contrast boost for hair, lashes, and irises
SHARPEN_AMOUNT = 0.55          # Enhances fine hair strands and eyeliner edges
BG_COLOR = (10, 10, 12)        # Deep dark background
DOT_COLOR = (246, 243, 236)    # Warm crisp white dot color


def load_high_detail_grid(path, cols, rotate_deg, contrast, sharpen):
    """Loads full photo at rotate=0, sharpens hair/eye edges, and builds a high-res luminance grid."""
    try:
        raw_surf = pygame.image.load(path)
    except pygame.error:
        print(f"Error: Could not find '{path}'. Make sure it is inside C:\\Users\\HP\\Eye_Noor.")
        sys.exit()

    if rotate_deg != 0:
        raw_surf = pygame.transform.rotate(raw_surf, rotate_deg)

    w, h = raw_surf.get_size()
    rows = int(cols * (h / w))
    small_surf = pygame.transform.smoothscale(raw_surf, (cols, rows))

    raw_lum = []
    for y in range(rows):
        row_vals = []
        for x in range(cols):
            r, g, b, *_ = small_surf.get_at((x, y))
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            row_vals.append(lum)
        raw_lum.append(row_vals)

    grid = []
    for y in range(rows):
        row_vals = []
        for x in range(cols):
            center = raw_lum[y][x]
            up = raw_lum[max(0, y - 1)][x]
            down = raw_lum[min(rows - 1, y + 1)][x]
            left = raw_lum[y][max(0, x - 1)]
            right = raw_lum[y][min(cols - 1, x + 1)]
            blur = (up + down + left + right) * 0.25

            detail = center + (center - blur) * sharpen
            val = (detail - 0.5) * contrast + 0.53
            row_vals.append(max(0.0, min(1.0, val)))
        grid.append(row_vals)

    return grid, cols, rows


def human_blink_curve(phase_timer):
    """
    Models real human blink kinematics (60 FPS):
      - Frames 0..5:   Fast snap shut (ease-in)
      - Frames 6..7:   Brief natural closed hold
      - Frames 8..17:  Smooth, slightly slower eyelid opening (ease-out)
    Returns blink_amount in [0.0, 1.0], or None when blink finishes.
    """
    if phase_timer < 6:
        t = (phase_timer + 1) / 6.0
        return t * t  # Fast acceleration closing
    elif phase_timer < 8:
        return 1.0    # Momentary closed pause
    elif phase_timer < 18:
        t = (phase_timer - 8) / 10.0
        return 1.0 - (1.0 - (1.0 - t) ** 2.2)  # Smooth deceleration opening
    return None


def main():
    pygame.init()

    brightness_grid, cols, rows = load_high_detail_grid(
        IMAGE_PATH, COLS, ROTATE_DEGREES, CONTRAST, SHARPEN_AMOUNT
    )

    win_w = cols * CELL_SIZE
    win_h = rows * CELL_SIZE

    display_info = pygame.display.Info()
    max_h = int(display_info.current_h * 0.86)
    if win_h > max_h:
        scale_factor = max_h / win_h
        cell_size = max(3, int(CELL_SIZE * scale_factor))
        win_w = cols * cell_size
        win_h = rows * cell_size
    else:
        cell_size = CELL_SIZE

    screen = pygame.display.set_mode((win_w, win_h))
    pygame.display.set_caption("Dot Portrait of Eye")
    clock = pygame.time.Clock()

    # Exact almond eye bounds in the upright (rotate=0) sideways photo:
    # Since the face is sideways, the upper eyelid closes from higher nx (brow side) toward lower nx (cheek side)
    eyes = [
        {"cx": 0.455, "cy": 0.422, "rx": 0.056, "ry": 0.072, "skin_lum": 0.62},  # Upper eye in frame
        {"cx": 0.515, "cy": 0.668, "rx": 0.054, "ry": 0.070, "skin_lum": 0.60},  # Lower eye in frame
    ]

    enable_blink = ENABLE_BLINK
    blink_progress = 0.0
    is_blinking = False
    blink_frame = 0
    blink_timer = 0
    next_blink = random.randint(110, 210)

    running = True
    while running:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_b:
                    # Press B anytime to turn blinking ON or OFF
                    enable_blink = not enable_blink
                    is_blinking = False
                    blink_progress = 0.0
                elif event.key == pygame.K_SPACE and enable_blink:
                    if not is_blinking:
                        is_blinking = True
                        blink_frame = 0

        if enable_blink:
            if not is_blinking:
                blink_timer += 1
                if blink_timer >= next_blink:
                    is_blinking = True
                    blink_frame = 0
                    blink_timer = 0
                    # Occasional natural double-blink, otherwise normal 2.5 - 4.5s pause
                    next_blink = 18 if random.random() < 0.14 else random.randint(140, 260)

            if is_blinking:
                val = human_blink_curve(blink_frame)
                if val is None:
                    is_blinking = False
                    blink_progress = 0.0
                else:
                    blink_progress = val
                    blink_frame += 1

        screen.fill(BG_COLOR)
        max_radius = cell_size * 0.49

        for y in range(rows):
            ny = y / rows
            cy_px = int(y * cell_size + cell_size / 2)
            for x in range(cols):
                nx = x / cols
                brightness = brightness_grid[y][x]

                if enable_blink and blink_progress > 0.0:
                    for eye in eyes:
                        # dy is along the length of the eye opening (corner to corner)
                        dy = (ny - eye["cy"]) / eye["ry"]
                        if abs(dy) <= 1.0:
                            # Almond taper (pointed inner/outer corners)
                            almond_arch = math.sqrt(max(0.0, 1.0 - dy * dy))

                            # Upper lid starts on the brow side (+rx) and sweeps across to cheek side (-rx)
                            lid_open_x = eye["cx"] + eye["rx"] * almond_arch
                            lid_closed_x = eye["cx"] - eye["rx"] * 0.72 * almond_arch
                            current_lid_x = lid_open_x + (lid_closed_x - lid_open_x) * blink_progress

                            if lid_closed_x <= nx <= (lid_open_x + 0.012):
                                if nx >= current_lid_x:
                                    dist_from_edge = nx - current_lid_x
                                    if dist_from_edge < 0.011:
                                        # Dark kajal / upper eyelash rim sweeping across the eye
                                        brightness = 0.05
                                    else:
                                        # Smooth eyelid skin gradient matching surrounding skin
                                        lid_shade = eye["skin_lum"] - (0.08 * (1.0 - min(1.0, dist_from_edge / 0.06)))
                                        brightness = lid_shade

                radius = brightness * max_radius
                if radius > 0.45:
                    cx_px = int(x * cell_size + cell_size / 2)
                    pygame.draw.circle(screen, DOT_COLOR, (cx_px, cy_px), int(round(radius)))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()