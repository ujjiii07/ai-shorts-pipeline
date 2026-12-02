"""Generate native 1080x1920 warm parchment sketch for Sunk Cost Fallacy whiteboard episode."""
import math
import random
from PIL import Image, ImageDraw

WIDTH = 1080
HEIGHT = 1920
BG_COLOR = (245, 235, 215)      # #F5EBD7 warm parchment
INK_COLOR = (26, 22, 34)        # #1A1622 dark charcoal
INK_LIGHT = (50, 44, 60)
CRIMSON = (217, 83, 79)         # #D9534F accent
ORANGE = (255, 138, 61)         # #FF8A3D accent
SKY_BLUE = (79, 195, 247)       # #4FC3F7 accent
GOLD = (245, 180, 50)

random.seed(42)

img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
draw = ImageDraw.Draw(img)

def draw_wobbly_line(p1, p2, color=INK_COLOR, width=4, wobble=2.0, passes=2):
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    steps = max(3, int(dist / 15))
    for _ in range(passes):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            bx = x1 + dx * t
            by = y1 + dy * t
            # Perpendicular jitter
            perp_x = -dy / dist
            perp_y = dx / dist
            j = random.uniform(-wobble, wobble) if (0 < i < steps) else 0
            pts.append((bx + perp_x * j, by + perp_y * j))
        for i in range(len(pts) - 1):
            draw.line([pts[i], pts[i+1]], fill=color, width=width)

def draw_wobbly_poly(points, outline=INK_COLOR, fill=None, width=4, wobble=2.0):
    if fill:
        draw.polygon(points, fill=fill)
    for i in range(len(points)):
        p1 = points[i]
        p2 = points[(i + 1) % len(points)]
        draw_wobbly_line(p1, p2, color=outline, width=width, wobble=wobble)

def draw_wobbly_circle(cx, cy, r, color=INK_COLOR, width=4, fill=None):
    if fill:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    pts = []
    steps = 32
    for i in range(steps + 1):
        ang = (i / steps) * 2 * math.pi
        dr = random.uniform(-1.5, 1.5)
        pts.append((cx + (r + dr) * math.cos(ang), cy + (r + dr) * math.sin(ang)))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i+1]], fill=color, width=width)

# =========================================================================
# PANEL 1: Water Pitcher Pouring into Cracked Leaking Bucket (y: 60..480)
# =========================================================================
# Pitcher (Left, tilted)
pitcher_pts = [
    (240, 150), (320, 140), (340, 190), (320, 290), (220, 280), (200, 210)
]
draw_wobbly_poly(pitcher_pts, outline=INK_COLOR, fill=(240, 230, 210), width=5)
# Pitcher handle
draw_wobbly_line((200, 180), (160, 220), width=6)
draw_wobbly_line((160, 220), (190, 260), width=6)
# Pitcher spout
draw_wobbly_line((320, 140), (380, 160), width=5)
draw_wobbly_line((380, 160), (340, 190), width=5)

# Water stream pouring from spout to bucket
for offset in range(-6, 8, 3):
    stream_pts = [
        (375 + offset, 165),
        (430 + offset + random.uniform(-2, 2), 220),
        (480 + offset + random.uniform(-2, 2), 280),
        (520 + offset + random.uniform(-2, 2), 340)
    ]
    for i in range(len(stream_pts) - 1):
        draw.line([stream_pts[i], stream_pts[i+1]], fill=SKY_BLUE, width=3)

# Wooden Bucket (Right, y: 260..460)
bucket_pts = [
    (480, 290), (740, 290), (700, 450), (520, 450)
]
draw_wobbly_poly(bucket_pts, outline=INK_COLOR, fill=(235, 220, 200), width=6)
# Bucket metal hoops
draw_wobbly_line((495, 330), (725, 330), color=INK_COLOR, width=4)
draw_wobbly_line((510, 410), (710, 410), color=INK_COLOR, width=4)
# Bucket wooden slats vertical lines
for x_top, x_bot in [(540, 560), (610, 610), (680, 660)]:
    draw_wobbly_line((x_top, 290), (x_bot, 450), color=INK_LIGHT, width=2, passes=1)

# Cracks in bucket (Red accent)
draw_wobbly_line((660, 340), (690, 390), color=CRIMSON, width=5)
draw_wobbly_line((690, 390), (670, 430), color=CRIMSON, width=4)
draw_wobbly_line((550, 360), (530, 410), color=CRIMSON, width=4)
draw_wobbly_line((530, 410), (540, 450), color=CRIMSON, width=4)

# Water leaking and cascading out through cracks onto ground
for leak_origin in [(680, 400), (535, 430), (600, 450)]:
    lx, ly = leak_origin
    for dy in range(10, 50, 10):
        draw_wobbly_circle(lx + random.uniform(-12, 12), ly + dy, random.randint(3, 7), color=SKY_BLUE, fill=SKY_BLUE, width=2)
# Ground puddle below bucket
draw_wobbly_poly([(460, 465), (760, 465), (740, 480), (480, 480)], outline=SKY_BLUE, fill=(210, 235, 245), width=3)

# Subtle panel separator dash line
draw_wobbly_line((120, 500), (960, 500), color=(200, 190, 175), width=2, wobble=1.0, passes=1)


# =========================================================================
# PANEL 2: Battered Ship on Stormy Sea with Jammed Anchor (y: 520..960)
# =========================================================================
# Stormy Ocean Surface Waves (y: 650..700)
for wx in range(80, 1000, 80):
    draw.arc([wx - 40, 650, wx + 60, 710], start=180, end=360, fill=INK_COLOR, width=4)
    draw.arc([wx - 20, 670, wx + 80, 730], start=180, end=360, fill=SKY_BLUE, width=3)

# Wooden Sailing Ship (Hull centered at 440, 630)
ship_hull = [
    (260, 620), (580, 610), (640, 600), (560, 670), (320, 670)
]
draw_wobbly_poly(ship_hull, outline=INK_COLOR, fill=(210, 180, 150), width=6)
# Ship Cabin & Masts
draw_wobbly_poly([(320, 620), (400, 620), (390, 570), (330, 570)], outline=INK_COLOR, fill=(225, 200, 170), width=4)
# Three Masts
draw_wobbly_line((360, 570), (360, 470), width=5)
draw_wobbly_line((460, 610), (460, 450), width=6)
draw_wobbly_line((560, 610), (560, 480), width=5)
# Furled Sails on Masts
for my, h in [(510, 360), (490, 460), (520, 560)]:
    draw_wobbly_line((h - 50, my), (h + 50, my), width=4)
    draw_wobbly_poly([(h - 45, my), (h + 45, my), (h + 35, my + 25), (h - 35, my + 25)], outline=INK_COLOR, fill=(245, 240, 230), width=3)

# Taut Anchor Rope pulling downward from bow (x: 630, y: 610) down to (x: 680, y: 880)
draw_wobbly_line((630, 610), (680, 880), color=INK_COLOR, width=6, wobble=1.0)
# Orange tension stress lines on the rope
draw_wobbly_line((615, 690), (645, 680), color=ORANGE, width=3)
draw_wobbly_line((625, 750), (655, 740), color=ORANGE, width=3)
draw_wobbly_line((645, 810), (675, 800), color=ORANGE, width=3)

# Undersea Jagged Rocks (y: 840..960)
rocks_pts = [
    (140, 960), (220, 870), (340, 920), (480, 850), (600, 940), (680, 860), (780, 840), (880, 910), (960, 870), (1000, 960)
]
draw_wobbly_poly(rocks_pts, outline=INK_COLOR, fill=(180, 170, 160), width=6)
# Cross hatching on rocks
for rx in range(240, 920, 40):
    draw_wobbly_line((rx, 900), (rx + 30, 950), color=INK_LIGHT, width=2, passes=1)

# Jammed Iron Anchor wedged tightly in rocks at (680, 870)
draw_wobbly_circle(675, 840, 16, color=INK_COLOR, width=5)
draw_wobbly_line((675, 856), (685, 930), width=7)
# Curved anchor arms with barbed hooks
draw.arc([630, 890, 740, 960], start=0, end=180, fill=INK_COLOR, width=7)
draw_wobbly_line((630, 900), (620, 880), width=5)
draw_wobbly_line((740, 900), (750, 880), width=5)

# Panel separator
draw_wobbly_line((120, 970), (960, 970), color=(200, 190, 175), width=2, wobble=1.0, passes=1)


# =========================================================================
# PANEL 3: Mechanical Balance Scale (Sunk Weight vs Future Value) (y: 990..1430)
# =========================================================================
# Central Pillar & Triangular Base (centered at 540)
draw_wobbly_poly([(480, 1380), (600, 1380), (540, 1140)], outline=INK_COLOR, fill=(220, 210, 195), width=6)
draw_wobbly_circle(540, 1140, 18, color=INK_COLOR, width=5, fill=INK_COLOR)

# Tilted Crossbeam (Left lower at y=1180, Right higher at y=1070)
draw_wobbly_line((240, 1180), (840, 1070), color=INK_COLOR, width=8, wobble=1.0)
draw_wobbly_circle(240, 1180, 10, color=INK_COLOR, width=4)
draw_wobbly_circle(840, 1070, 10, color=INK_COLOR, width=4)

# Left Pan Suspension Chains (carrying heavy sunk weight)
draw_wobbly_line((240, 1180), (160, 1270), width=3)
draw_wobbly_line((240, 1180), (320, 1270), width=3)
draw_wobbly_poly([(140, 1270), (340, 1270), (310, 1310), (170, 1310)], outline=INK_COLOR, fill=(210, 200, 185), width=5)

# Rough Sunk Stone Blocks on Left Pan (Heavy dark hatching, crimson outline accent)
draw_wobbly_poly([(170, 1265), (250, 1265), (245, 1205), (175, 1205)], outline=CRIMSON, fill=(160, 150, 140), width=5)
draw_wobbly_poly([(240, 1265), (315, 1265), (310, 1215), (245, 1215)], outline=CRIMSON, fill=(170, 160, 150), width=5)
draw_wobbly_poly([(195, 1205), (285, 1205), (280, 1155), (200, 1155)], outline=CRIMSON, fill=(150, 140, 130), width=5)
# Hatching on stones
for sx in range(180, 310, 15):
    draw_wobbly_line((sx, 1260), (sx + 15, 1210), color=INK_LIGHT, width=2, passes=1)

# Right Pan Suspension Chains (carrying future value gold)
draw_wobbly_line((840, 1070), (760, 1160), width=3)
draw_wobbly_line((840, 1070), (920, 1160), width=3)
draw_wobbly_poly([(740, 1160), (940, 1160), (910, 1200), (770, 1200)], outline=INK_COLOR, fill=(210, 200, 185), width=5)

# Glowing Golden Spheres on Right Pan
for gx, gy, gr in [(800, 1140, 24), (875, 1140, 22), (840, 1105, 20)]:
    draw_wobbly_circle(gx, gy, gr, color=INK_COLOR, width=4, fill=GOLD)
    # Highlight reflection inside spheres
    draw.arc([gx - gr + 5, gy - gr + 5, gx + gr - 5, gy + gr - 5], start=210, end=300, fill=(255, 255, 220), width=3)

# Radiating light rays from gold spheres
for ang in [0, 45, 90, 135, 180, 225, 270, 315]:
    rad = math.radians(ang)
    lx1 = 840 + 45 * math.cos(rad)
    ly1 = 1125 + 45 * math.sin(rad)
    lx2 = 840 + 65 * math.cos(rad)
    ly2 = 1125 + 65 * math.sin(rad)
    draw_wobbly_line((lx1, ly1), (lx2, ly2), color=ORANGE, width=3, passes=1)

# Panel separator
draw_wobbly_line((120, 1440), (960, 1440), color=(200, 190, 175), width=2, wobble=1.0, passes=1)


# =========================================================================
# PANEL 4: Shears Cutting Anchor Line & Ship Sailing into Sunrise (y: 1460..1900)
# =========================================================================
# Large Steel Shears / Scissors on Left (cutting rope)
# Pivot bolt at (340, 1680)
draw_wobbly_circle(340, 1680, 14, color=INK_COLOR, width=5, fill=(200, 200, 200))
# Top Blade
top_blade = [(340, 1680), (460, 1610), (480, 1615), (360, 1690)]
draw_wobbly_poly(top_blade, outline=INK_COLOR, fill=(230, 235, 240), width=5)
# Bottom Blade
bot_blade = [(340, 1680), (460, 1750), (480, 1745), (360, 1670)]
draw_wobbly_poly(bot_blade, outline=INK_COLOR, fill=(230, 235, 240), width=5)
# Scissor Handles with finger loops
draw_wobbly_line((340, 1680), (220, 1630), width=7)
draw_wobbly_circle(190, 1620, 28, color=INK_COLOR, width=6)
draw_wobbly_line((340, 1680), (220, 1730), width=7)
draw_wobbly_circle(190, 1740, 28, color=INK_COLOR, width=6)

# Severed Anchor Rope
# Upper rope leading up
draw_wobbly_line((420, 1500), (420, 1630), color=INK_COLOR, width=7)
# Clean cut gap with fraying fibers
draw_wobbly_line((410, 1630), (405, 1620), color=ORANGE, width=3)
draw_wobbly_line((420, 1630), (425, 1618), color=ORANGE, width=3)
draw_wobbly_line((430, 1630), (435, 1622), color=ORANGE, width=3)
# Lower severed rope coiling down into deep abyss
draw_wobbly_line((420, 1730), (420, 1790), color=INK_COLOR, width=7)
draw.arc([380, 1770, 440, 1830], start=0, end=270, fill=INK_COLOR, width=6)
draw_wobbly_line((380, 1800), (360, 1860), color=INK_COLOR, width=5)

# Background: Ship Sailing Free on Calm Horizon (Right, x: 620..920)
# Horizon line with gentle waves
draw_wobbly_line((540, 1740), (980, 1740), color=SKY_BLUE, width=3, wobble=1.0)
# Rising Sun on horizon
draw.chord([720, 1660, 840, 1780], start=180, end=360, fill=ORANGE, outline=ORANGE, width=3)
# Sun rays
for s_ang in [200, 225, 250, 270, 290, 315, 340]:
    s_rad = math.radians(s_ang)
    sx1 = 780 + 70 * math.cos(s_rad)
    sy1 = 1720 + 70 * math.sin(s_rad)
    sx2 = 780 + 95 * math.cos(s_rad)
    sy2 = 1720 + 95 * math.sin(s_rad)
    draw_wobbly_line((sx1, sy1), (sx2, sy2), color=GOLD, width=3, passes=1)

# Billowing Full Sails of the Free Ship (sailing toward the sun)
free_ship_hull = [
    (600, 1750), (740, 1750), (760, 1735), (590, 1735)
]
draw_wobbly_poly(free_ship_hull, outline=INK_COLOR, fill=(190, 160, 130), width=4)
# Masts
draw_wobbly_line((640, 1735), (640, 1590), width=4)
draw_wobbly_line((700, 1735), (700, 1570), width=4)
# Full Billowing White Sails catching the wind
draw_wobbly_poly([(640, 1600), (680, 1620), (670, 1710), (640, 1700)], outline=INK_COLOR, fill=(255, 255, 250), width=4)
draw_wobbly_poly([(700, 1580), (745, 1600), (735, 1710), (700, 1700)], outline=INK_COLOR, fill=(255, 255, 250), width=4)

out_png = "whiteboard-projects/sunk-cost-fallacy/scene-01-sunk-cost-fallacy.png"
img.save(out_png, "PNG")
print(f"Generated {out_png} successfully! Size: {img.size}")
