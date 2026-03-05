"""
Geez Calendar Digital Picture Frame
=====================================
Runs on Raspberry Pi with any HDMI display.
- Converts today's Gregorian date to Ethiopian (Geez) calendar
- Shows 1 image per day (changes at midnight)
- No WiFi, no touch screen needed
- Images stored in /images/ folder named by month/day

Requirements:
    pip install pygame pillow schedule

Folder structure:
    /images/
        month_01_day_01.jpg   (Meskerem 1)
        month_01_day_02.jpg
        ...
        month_13_day_05.jpg   (Pagume 5)
    geez_frame.py

Run on boot (add to /etc/rc.local or crontab):
    @reboot python3 /home/pi/geez_frame.py &
"""

import pygame
import sys
import os
import time
import math
from datetime import datetime
from PIL import Image


# ─── CONFIGURATION ────────────────────────────────────────────────────────────

IMAGE_FOLDER = os.path.join(os.path.dirname(__file__), "images")
FALLBACK_COLOR = (30, 20, 10)          # Background if image is missing
OVERLAY_ALPHA = 160                    # Date overlay transparency (0-255)
FONT_SIZE_DATE = 48
FONT_SIZE_LABEL = 24
DISPLAY_FULLSCREEN = True              # Set False for windowed testing

# Ethiopian month names in Geez/Amharic
ETH_MONTHS = [
    "", "መስከረም", "ጥቅምት", "ኅዳር", "ታኅሣሥ",
    "ጥር",     "የካቲት", "መጋቢት","ሚያዝያ","ግንቦት",
    "ሰኔ",     "ሐምሌ",  "ነሐሴ",  "ጳጉሜ"
]
ETH_MONTHS_EN = [
    "", "Meskerem","Tikimit","Hidar","Tahsas",
    "Tir","Yekatit","Megabit","Miyazya","Ginbot",
    "Sene","Hamle","Nehase","Pagume"
]


# ─── ETHIOPIAN CALENDAR CONVERTER ─────────────────────────────────────────────

def gregorian_to_jdn(y, m, d):
    """Convert Gregorian date to Julian Day Number."""
    a = math.floor((14 - m) / 12)
    y2 = y + 4800 - a
    m2 = m + 12 * a - 3
    return (d + math.floor((153 * m2 + 2) / 5) + 365 * y2
            + math.floor(y2 / 4) - math.floor(y2 / 100)
            + math.floor(y2 / 400) - 32045)


def jdn_to_ethiopian(jdn):
    """Convert Julian Day Number to Ethiopian calendar (year, month, day)."""
    # Ethiopian epoch offset from JDN
    r = (jdn - 1723856) % 1461
    n = (r % 365) + 365 * (r // 1460)
    year = 4 * ((jdn - 1723856) // 1461) + (r // 365) - (r // 1460)
    month = n // 30 + 1
    day = n % 30 + 1
    return int(year), int(month), int(day)


def today_ethiopian():
    """Return today's Ethiopian (Geez) calendar date."""
    now = datetime.now()
    jdn = gregorian_to_jdn(now.year, now.month, now.day)
    eth_year, eth_month, eth_day = jdn_to_ethiopian(jdn)
    return eth_year, eth_month, eth_day


# ─── IMAGE LOADER ──────────────────────────────────────────────────────────────

def image_path_for_day(eth_month, eth_day):
    """
    Returns the path to the image for a given Ethiopian month/day.
    Naming: month_01_day_01.jpg  (zero-padded)
    Falls back to a solid color if not found.
    """
    filename = f"month_{eth_month:02d}_day_{eth_day:02d}.jpg"
    path = os.path.join(IMAGE_FOLDER, filename)
    if os.path.exists(path):
        return path
    # Try PNG
    path_png = path.replace(".jpg", ".png")
    if os.path.exists(path_png):
        return path_png
    return None


def load_and_scale_image(path, screen_w, screen_h):
    """Load image with PIL, scale to fill screen, return pygame surface."""
    try:
        pil_img = Image.open(path).convert("RGB")
        # Scale to fill (cover), preserving aspect ratio
        iw, ih = pil_img.size
        scale = max(screen_w / iw, screen_h / ih)
        new_w, new_h = int(iw * scale), int(ih * scale)
        pil_img = pil_img.resize((new_w, new_h), Image.LANCZOS)
        # Center crop
        left = (new_w - screen_w) // 2
        top  = (new_h - screen_h) // 2
        pil_img = pil_img.crop((left, top, left + screen_w, top + screen_h))
        # Convert to pygame
        raw = pil_img.tobytes()
        return pygame.image.fromstring(raw, (screen_w, screen_h), "RGB")
    except Exception as e:
        print(f"[ERROR] Could not load image {path}: {e}")
        return None


def make_placeholder(screen_w, screen_h, eth_month, eth_day):
    """Create a styled placeholder surface when no image is found."""
    surf = pygame.Surface((screen_w, screen_h))
    # Gradient-like background using Ethiopian colors
    colors = [(155, 40, 40), (20, 100, 40), (240, 190, 30)]  # Red, Green, Gold
    color = colors[(eth_month - 1) % 3]
    surf.fill(color)
    # Draw simple pattern
    for i in range(0, screen_w, 60):
        pygame.draw.line(surf, (255, 255, 255, 30), (i, 0), (i, screen_h), 1)
    for i in range(0, screen_h, 60):
        pygame.draw.line(surf, (255, 255, 255, 30), (0, i), (screen_w, i), 1)
    return surf


# ─── DATE OVERLAY ──────────────────────────────────────────────────────────────

def draw_date_overlay(screen, font_big, font_small, eth_year, eth_month, eth_day):
    """Draw a semi-transparent date badge in the bottom-left corner."""
    sw, sh = screen.get_size()

    month_name_am = ETH_MONTHS[eth_month]
    month_name_en = ETH_MONTHS_EN[eth_month]
    date_str_am   = f"{month_name_am} {eth_day}"
    date_str_en   = f"{month_name_en} {eth_day}, {eth_year} E.C."

    # Render text surfaces
    txt_am = font_big.render(date_str_am,   True, (255, 248, 220))
    txt_en = font_small.render(date_str_en, True, (200, 190, 160))

    pad = 20
    box_w = max(txt_am.get_width(), txt_en.get_width()) + pad * 2
    box_h = txt_am.get_height() + txt_en.get_height() + pad * 2 + 8
    box_x = pad
    box_y = sh - box_h - pad

    # Semi-transparent background pill
    overlay = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, OVERLAY_ALPHA))
    pygame.draw.rect(overlay, (180, 140, 60, 100), (0, 0, box_w, box_h), 2, border_radius=12)
    screen.blit(overlay, (box_x, box_y))

    # Draw text
    screen.blit(txt_am, (box_x + pad, box_y + pad))
    screen.blit(txt_en, (box_x + pad, box_y + pad + txt_am.get_height() + 8))


# ─── MAIN LOOP ────────────────────────────────────────────────────────────────

def main():
    pygame.init()
    pygame.mouse.set_visible(False)  # Hide cursor on frame

    info = pygame.display.Info()
    screen_w = info.current_w if DISPLAY_FULLSCREEN else 1280
    screen_h = info.current_h if DISPLAY_FULLSCREEN else 800

    flags = pygame.FULLSCREEN | pygame.NOFRAME if DISPLAY_FULLSCREEN else 0
    screen = pygame.display.set_mode((screen_w, screen_h), flags)
    pygame.display.set_caption("Geez Calendar Frame")

    # Fonts — use a system font that supports Ethiopic Unicode
    # On Raspberry Pi: sudo apt-get install fonts-noto-extra
    try:
        font_big   = pygame.font.SysFont("Noto Sans Ethiopic", FONT_SIZE_DATE,   bold=True)
        font_small = pygame.font.SysFont("Noto Sans Ethiopic", FONT_SIZE_LABEL)
    except Exception:
        font_big   = pygame.font.SysFont(None, FONT_SIZE_DATE,   bold=True)
        font_small = pygame.font.SysFont(None, FONT_SIZE_LABEL)

    current_day    = None
    current_surface = None
    clock          = pygame.time.Clock()

    print("[Geez Frame] Starting...")

    while True:
        # ── Event handling ──
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()

        # ── Check if day changed (midnight) ──
        eth_year, eth_month, eth_day = today_ethiopian()
        today_key = (eth_year, eth_month, eth_day)

        if today_key != current_day:
            print(f"[Geez Frame] New day: {ETH_MONTHS_EN[eth_month]} {eth_day}, {eth_year} E.C.")
            current_day = today_key
            img_path = image_path_for_day(eth_month, eth_day)

            if img_path:
                current_surface = load_and_scale_image(img_path, screen_w, screen_h)
            else:
                print(f"[Geez Frame] No image found for {eth_month}/{eth_day}, using placeholder")
                current_surface = make_placeholder(screen_w, screen_h, eth_month, eth_day)

        # ── Draw ──
        if current_surface:
            screen.blit(current_surface, (0, 0))
        else:
            screen.fill(FALLBACK_COLOR)

        draw_date_overlay(screen, font_big, font_small, eth_year, eth_month, eth_day)
        pygame.display.flip()

        # Check for midnight change every 30 seconds
        clock.tick(1)          # 1 FPS is enough — image frame, not video
        time.sleep(30)


if __name__ == "__main__":
    main()
