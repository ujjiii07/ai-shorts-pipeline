#!/usr/bin/env python3
"""Generate pixel-perfect 1080x1920 hand-drawn whiteboard sketch on parchment."""

import pathlib
import subprocess
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
OUT_DIR = PROJECT_ROOT / "whiteboard-projects" / "second-order-thinking"
OUT_DIR.mkdir(parents=True, exist_ok=True)
SVG_PATH = OUT_DIR / "scene-01-second-order-thinking.svg"
PNG_PATH = OUT_DIR / "scene-01-second-order-thinking.png"
HTML_PATH = OUT_DIR / "scene-01-second-order-thinking.html"

CHROME_SHELL = (
    PROJECT_ROOT
    / "what-if-animation"
    / "studio"
    / "node_modules"
    / ".remotion"
    / "chrome-headless-shell"
    / "win64"
    / "chrome-headless-shell-win64"
    / "chrome-headless-shell.exe"
)

svg_content = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920">
  <defs>
    <!-- Organic hand-drawn jitter filter -->
    <filter id="handDrawn" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="3" result="noise" />
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="2.5" xChannelSelector="R" yChannelSelector="G" />
    </filter>
    <filter id="paperTexture" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="4" result="noise" />
      <feColorMatrix type="matrix" values="1 0 0 0 0.96  0 1 0 0 0.92  0 0 1 0 0.84  0 0 0 0.04 0" />
      <feComposite in2="SourceGraphic" in="gl" operator="in" />
    </filter>
  </defs>

  <!-- Parchment Canvas Background #F5EBD7 -->
  <rect width="1080" height="1920" fill="#F5EBD7" />
  
  <!-- Subtle Parchment Border Margins -->
  <rect x="24" y="24" width="1032" height="1872" rx="16" fill="none" stroke="#E5D7BF" stroke-width="3" stroke-dasharray="16 12" />

  <!-- ==================== PANEL 1: REWARD CHEST & COBRA BASKET (y: 60..480) ==================== -->
  <g id="panel1" filter="url(#handDrawn)" stroke="#1A1622" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none">
    <!-- Panel divider line -->
    <line x1="80" y1="495" x2="1000" y2="495" stroke="#DFD0B8" stroke-width="4" stroke-dasharray="12 8" />

    <!-- Treasure Chest Base (x: 180..440, y: 220..380) -->
    <path d="M 180 240 L 440 240 L 420 380 L 200 380 Z" fill="#EAD9BD" />
    <path d="M 180 240 L 200 170 L 460 170 L 440 240 Z" fill="#DFCCA8" />
    <!-- Chest Lid Propped Open -->
    <path d="M 200 170 L 240 100 L 500 100 L 460 170 Z" fill="#D4BE94" />
    <!-- Iron Straps & Rivets -->
    <path d="M 230 240 L 245 380" stroke-width="6" />
    <path d="M 390 240 L 375 380" stroke-width="6" />
    <circle cx="237" cy="300" r="4" fill="#1A1622" />
    <circle cx="383" cy="300" r="4" fill="#1A1622" />
    <!-- Keyhole Clasp -->
    <rect x="295" y="245" width="30" height="42" rx="6" fill="#FF8A3D" stroke="#1A1622" stroke-width="4" />
    <circle cx="310" cy="260" r="4" fill="#1A1622" />

    <!-- Overflowing Gold Coins Spilling Out -->
    <g fill="#FF8A3D" stroke="#1A1622" stroke-width="3">
      <ellipse cx="280" cy="220" rx="18" ry="10" />
      <ellipse cx="320" cy="210" rx="16" ry="9" />
      <ellipse cx="360" cy="225" rx="18" ry="10" />
      <ellipse cx="300" cy="235" rx="17" ry="9" />
      <ellipse cx="340" cy="238" rx="16" ry="8" />
      <!-- Spilled on Ground -->
      <ellipse cx="160" cy="390" rx="18" ry="9" />
      <ellipse cx="195" cy="405" rx="16" ry="8" />
      <ellipse cx="230" cy="395" rx="17" ry="9" />
      <ellipse cx="265" cy="410" rx="19" ry="9" />
      <ellipse cx="430" cy="395" rx="17" ry="8" />
      <ellipse cx="460" cy="408" rx="18" ry="9" />
    </g>

    <!-- Woven Wicker Basket (x: 620..880, y: 220..420) -->
    <path d="M 640 240 Q 600 320 630 410 Q 750 435 870 410 Q 900 320 860 240 Z" fill="#E5D4B6" />
    <ellipse cx="750" cy="240" rx="110" ry="24" fill="#CBB590" />
    <!-- Basket Weave Crosshatch Lines -->
    <path d="M 625 280 Q 750 310 875 280" stroke="#8C7A5E" stroke-width="3" />
    <path d="M 620 325 Q 750 355 880 325" stroke="#8C7A5E" stroke-width="3" />
    <path d="M 625 370 Q 750 400 875 370" stroke="#8C7A5E" stroke-width="3" />
    <path d="M 670 245 L 700 420" stroke="#8C7A5E" stroke-width="3" />
    <path d="M 750 245 L 750 425" stroke="#8C7A5E" stroke-width="3" />
    <path d="M 830 245 L 800 420" stroke="#8C7A5E" stroke-width="3" />

    <!-- Basket Lid Leaning on Side -->
    <ellipse cx="910" cy="370" rx="65" ry="32" fill="#DFCCA8" transform="rotate(35 910 370)" />

    <!-- Rearing Cobra 1 (Center-Left) -->
    <path d="M 710 240 Q 690 170 705 120 Q 715 85 735 85 Q 755 85 740 130 Q 730 190 735 240" fill="#1A1622" />
    <!-- Flared Hood 1 -->
    <path d="M 685 110 Q 670 70 710 65 Q 745 65 765 85 Q 755 120 735 125 Z" fill="#1A1622" />
    <!-- Red Hood Markings -->
    <path d="M 700 90 Q 720 105 740 90" stroke="#D9534F" stroke-width="5" />
    <circle cx="705" cy="80" r="3" fill="#D9534F" />
    <circle cx="735" cy="80" r="3" fill="#D9534F" />
    <!-- Tongue -->
    <path d="M 725 65 L 725 45 M 725 45 L 715 35 M 725 45 L 735 35" stroke="#D9534F" stroke-width="3" />

    <!-- Rearing Cobra 2 (Right) -->
    <path d="M 780 240 Q 820 180 810 130 Q 805 100 785 100 Q 770 105 775 140 Q 780 195 770 240" fill="#1A1622" />
    <!-- Flared Hood 2 -->
    <path d="M 770 125 Q 755 85 790 75 Q 825 80 835 115 Q 820 135 795 135 Z" fill="#1A1622" />
    <!-- Red Hood Markings -->
    <path d="M 780 100 Q 795 112 815 100" stroke="#D9534F" stroke-width="5" />
    <!-- Tongue -->
    <path d="M 795 75 L 805 55 M 805 55 L 798 45 M 805 55 L 814 45" stroke="#D9534F" stroke-width="3" />
  </g>

  <!-- ==================== PANEL 2: FALLING DOMINO & WRECKING BALL (y: 520..960) ==================== -->
  <g id="panel2" filter="url(#handDrawn)" stroke="#1A1622" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none">
    <!-- Panel divider line -->
    <line x1="80" y1="965" x2="1000" y2="965" stroke="#DFD0B8" stroke-width="4" stroke-dasharray="12 8" />

    <!-- Floor Surface -->
    <line x1="120" y1="880" x2="960" y2="880" stroke="#1A1622" stroke-width="6" />

    <!-- Pushing Hand Finger Nudging Domino -->
    <g transform="translate(100, 780)" fill="#EAD9BD">
      <path d="M 0 30 Q 60 25 110 35 Q 130 38 145 50 Q 130 65 100 65 L 0 65 Z" />
      <path d="M 145 50 Q 155 55 160 62 Q 150 72 135 70 L 100 65" />
    </g>

    <!-- Falling Green Domino (x: 270..340, tilted 35 deg) -->
    <g transform="translate(300, 880) rotate(32)">
      <rect x="-24" y="-140" width="48" height="140" rx="8" fill="#4FC3F7" stroke="#1A1622" stroke-width="6" />
      <!-- Domino Center Line & Dots -->
      <line x1="-24" y1="-70" x2="24" y2="-70" stroke="#1A1622" stroke-width="4" />
      <circle cx="0" cy="-105" r="7" fill="#1A1622" />
      <circle cx="-10" cy="-35" r="6" fill="#1A1622" />
      <circle cx="10" cy="-35" r="6" fill="#1A1622" />
    </g>

    <!-- Wire Connected from Domino to Ceiling Pulley -->
    <path d="M 330 840 Q 420 830 480 720 Q 520 620 530 540" stroke="#D9534F" stroke-width="4" stroke-dasharray="8 6" />

    <!-- Overhead Pulley Rig -->
    <circle cx="530" cy="540" r="28" fill="#EAD9BD" stroke="#1A1622" stroke-width="5" />
    <circle cx="530" cy="540" r="10" fill="#1A1622" />
    <line x1="530" y1="512" x2="530" y2="495" stroke="#1A1622" stroke-width="6" />

    <!-- Heavy Chain from Ceiling to Wrecking Ball -->
    <path d="M 530 540 Q 660 560 760 640" stroke="#1A1622" stroke-width="6" stroke-dasharray="14 10" />

    <!-- Massive Swinging Spiked Iron Wrecking Ball (x: 780, y: 700) -->
    <g transform="translate(760, 680)">
      <!-- Motion Swing Arcs -->
      <path d="M -110 -60 Q -70 -120 20 -140" stroke="#D9534F" stroke-width="4" stroke-dasharray="10 8" />
      <path d="M -140 40 Q -120 -40 -30 -90" stroke="#D9534F" stroke-width="5" stroke-dasharray="12 8" />
      <path d="M -150 120 Q -140 20 -60 -40" stroke="#D9534F" stroke-width="4" stroke-dasharray="10 8" />

      <!-- Ball Sphere -->
      <circle cx="0" cy="0" r="95" fill="#1A1622" stroke="#1A1622" stroke-width="6" />
      <circle cx="-25" cy="-25" r="28" fill="#334155" opacity="0.6" />

      <!-- Lethal Iron Spikes -->
      <polygon points="0,-95 -16,-145 16,-145" fill="#1A1622" />
      <polygon points="67,-67 115,-105 95,-125" fill="#1A1622" />
      <polygon points="95,0 145,-16 145,16" fill="#1A1622" />
      <polygon points="67,67 125,95 105,115" fill="#1A1622" />
      <polygon points="0,95 16,145 -16,145" fill="#1A1622" />
      <polygon points="-67,67 -115,105 -95,125" fill="#1A1622" />
      <polygon points="-95,0 -145,16 -145,-16" fill="#1A1622" />
      <polygon points="-67,-67 -125,-95 -105,-115" fill="#1A1622" />

      <!-- Center Eyebolt Ring -->
      <circle cx="-55" cy="-55" r="16" fill="none" stroke="#CBD5E1" stroke-width="6" />
    </g>
  </g>

  <!-- ==================== PANEL 3: TWO-TIER BRANCHING SCHEMATIC (y: 990..1440) ==================== -->
  <g id="panel3" filter="url(#handDrawn)" stroke="#1A1622" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none">
    <!-- Panel divider line -->
    <line x1="80" y1="1450" x2="1000" y2="1450" stroke="#DFD0B8" stroke-width="4" stroke-dasharray="12 8" />

    <!-- Root Decision Node (Top Center: x=540, y=1030) -->
    <circle cx="540" cy="1030" r="32" fill="#EAD9BD" stroke="#1A1622" stroke-width="6" />
    <circle cx="540" cy="1030" r="14" fill="#4FC3F7" />

    <!-- Left Branch: First-Order Outcome (Short, Clean, Instant Win) -->
    <path d="M 515 1045 Q 360 1080 260 1150" stroke="#4FC3F7" stroke-width="6" />
    <polygon points="260,1150 282,1130 288,1148" fill="#4FC3F7" />

    <!-- First-Order Goal Node with Bright Checkmark -->
    <circle cx="230" cy="1170" r="42" fill="#EAD9BD" stroke="#4FC3F7" stroke-width="6" />
    <path d="M 212 1170 L 225 1184 L 250 1155" stroke="#10B981" stroke-width="7" />

    <!-- Right Branch: Second-Order Cascade (Long, Tangled, Spreading Downward) -->
    <path d="M 565 1045 Q 680 1080 780 1130" stroke="#D9534F" stroke-width="6" />
    <polygon points="780,1130 760,1115 754,1133" fill="#D9534F" />

    <!-- Second-Order Hub Node -->
    <circle cx="810" cy="1145" r="34" fill="#EAD9BD" stroke="#D9534F" stroke-width="6" />
    <circle cx="810" cy="1145" r="12" fill="#D9534F" />

    <!-- Secondary Branching Waves (Level 2 Ripples) -->
    <!-- Branch A (Left downward) -->
    <path d="M 790 1175 Q 680 1220 620 1280" stroke="#D9534F" stroke-width="5" stroke-dasharray="10 6" />
    <!-- Branch B (Center downward) -->
    <path d="M 810 1180 L 810 1270" stroke="#D9534F" stroke-width="5" stroke-dasharray="10 6" />
    <!-- Branch C (Right downward) -->
    <path d="M 830 1175 Q 910 1220 950 1280" stroke="#D9534F" stroke-width="5" stroke-dasharray="10 6" />

    <!-- Tertiary Failure Nodes & Warning Signs -->
    <!-- Node A -->
    <circle cx="600" cy="1310" r="28" fill="#EAD9BD" stroke="#D9534F" stroke-width="5" />
    <polygon points="600,1292 612,1320 588,1320" fill="#D9534F" />
    <circle cx="600" cy="1312" r="3" fill="#FFFFFF" />

    <!-- Node B -->
    <circle cx="810" cy="1310" r="28" fill="#EAD9BD" stroke="#D9534F" stroke-width="5" />
    <polygon points="810,1292 822,1320 798,1320" fill="#D9534F" />
    <circle cx="810" cy="1312" r="3" fill="#FFFFFF" />

    <!-- Node C -->
    <circle cx="960" cy="1310" r="28" fill="#EAD9BD" stroke="#D9534F" stroke-width="5" />
    <polygon points="960,1292 972,1320 948,1320" fill="#D9534F" />
    <circle cx="960" cy="1312" r="3" fill="#FFFFFF" />

    <!-- Tangled Cross-System Feedback Loops -->
    <path d="M 625 1325 Q 700 1370 785 1325" stroke="#D9534F" stroke-width="4" stroke-dasharray="6 6" />
    <path d="M 835 1325 Q 900 1370 940 1325" stroke="#D9534F" stroke-width="4" stroke-dasharray="6 6" />

    <!-- Jagged Lightning Bolts of Crisis -->
    <path d="M 700 1380 L 715 1400 L 705 1405 L 725 1430" stroke="#FF8A3D" stroke-width="4" />
    <path d="M 870 1380 L 885 1400 L 875 1405 L 895 1430" stroke="#FF8A3D" stroke-width="4" />
  </g>

  <!-- ==================== PANEL 4: BALANCE SCALE: SUGAR CUBE VS ANCHOR (y: 1470..1900) ==================== -->
  <g id="panel4" filter="url(#handDrawn)" stroke="#1A1622" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none">
    <!-- Stand Base Triangular Pillar (x: 540, y: 1650..1860) -->
    <polygon points="540,1630 460,1860 620,1860" fill="#EAD9BD" stroke="#1A1622" stroke-width="6" />
    <!-- Stand Plinth Base -->
    <rect x="420" y="1855" width="240" height="30" rx="8" fill="#DFCCA8" stroke="#1A1622" stroke-width="6" />
    <!-- Fulcrum Pivot Ring -->
    <circle cx="540" cy="1625" r="16" fill="#FF8A3D" stroke="#1A1622" stroke-width="5" />

    <!-- Tilted Beam (Left Pan High at y=1540, Right Pan Low at y=1710) -->
    <line x1="240" y1="1540" x2="840" y2="1710" stroke="#1A1622" stroke-width="10" stroke-linecap="round" />
    <circle cx="240" cy="1540" r="10" fill="#1A1622" />
    <circle cx="840" cy="1710" r="10" fill="#1A1622" />

    <!-- LEFT PAN (Riding High: x=240, pan at y=1630) -->
    <line x1="240" y1="1540" x2="160" y2="1630" stroke="#1A1622" stroke-width="4" />
    <line x1="240" y1="1540" x2="320" y2="1630" stroke="#1A1622" stroke-width="4" />
    <!-- Shallow Brass Pan -->
    <path d="M 150 1630 Q 240 1665 330 1630 Z" fill="#DFCCA8" stroke="#1A1622" stroke-width="5" />

    <!-- Tiny Featherweight Sugar Cube on Left Pan -->
    <g transform="translate(240, 1610)">
      <rect x="-20" y="-30" width="40" height="30" rx="4" fill="#FFFFFF" stroke="#1A1622" stroke-width="4" />
      <polygon points="-20,-30 0,-44 40,-44 20,-30" fill="#F8FAFC" stroke="#1A1622" stroke-width="3" />
      <polygon points="20,-30 40,-44 40,-14 20,0" fill="#E2E8F0" stroke="#1A1622" stroke-width="3" />
      <!-- Ephemeral Evaporating Steam Lines -->
      <path d="M -10 -48 Q -20 -70 -10 -90" stroke="#94A3B8" stroke-width="3" stroke-dasharray="6 4" />
      <path d="M 10 -48 Q 20 -70 10 -95" stroke="#94A3B8" stroke-width="3" stroke-dasharray="6 4" />
      <path d="M 0 -48 Q 0 -75 5 -105" stroke="#94A3B8" stroke-width="3" stroke-dasharray="6 4" />
    </g>

    <!-- RIGHT PAN (Heavy Down: x=840, pan at y=1800) -->
    <line x1="840" y1="1710" x2="750" y2="1800" stroke="#1A1622" stroke-width="4" />
    <line x1="840" y1="1710" x2="930" y2="1800" stroke="#1A1622" stroke-width="4" />
    <!-- Deep Heavy Pan -->
    <path d="M 740 1800 Q 840 1845 940 1800 Z" fill="#CBB590" stroke="#1A1622" stroke-width="6" />

    <!-- Massive Heavy Monolithic Iron Anchor on Right Pan (Plunging Deep) -->
    <g transform="translate(840, 1750)">
      <!-- Anchor Center Shank -->
      <line x1="0" y1="-85" x2="0" y2="35" stroke="#1A1622" stroke-width="14" stroke-linecap="round" />
      <!-- Anchor Crossbar -->
      <line x1="-48" y1="-50" x2="48" y2="-50" stroke="#1A1622" stroke-width="10" stroke-linecap="round" />
      <circle cx="-48" cy="-50" r="7" fill="#1A1622" />
      <circle cx="48" cy="-50" r="7" fill="#1A1622" />
      <!-- Curved Anchor Flukes -->
      <path d="M -70 -10 Q 0 65 70 -10" fill="none" stroke="#1A1622" stroke-width="16" stroke-linecap="round" />
      <!-- Arrow Fluke Tips -->
      <polygon points="-70,-10 -85,-25 -60,-22" fill="#1A1622" />
      <polygon points="70,-10 85,-25 60,-22" fill="#1A1622" />
      <!-- Question-Mark Ring at Top of Anchor -->
      <path d="M 0 -85 Q 25 -115 0 -135 Q -25 -155 0 -175 Q 30 -175 35 -145" fill="none" stroke="#D9534F" stroke-width="10" stroke-linecap="round" />
      <circle cx="0" cy="-95" r="5" fill="#D9534F" />

      <!-- Downward Heavy Force Arrows -->
      <path d="M -50 50 L -50 85 M -50 85 L -58 75 M -50 85 L -42 75" stroke="#D9534F" stroke-width="5" />
      <path d="M 50 50 L 50 85 M 50 85 L 42 75 M 50 85 L 58 75" stroke="#D9534F" stroke-width="5" />
      <path d="M 0 55 L 0 95 M 0 95 L -8 83 M 0 95 L 8 83" stroke="#D9534F" stroke-width="6" />
    </g>
  </g>
</svg>
"""

SVG_PATH.write_text(svg_content, encoding="utf-8")
print(f"Wrote SVG to {SVG_PATH}")

html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body, html {{
      margin: 0;
      padding: 0;
      width: 1080px;
      height: 1920px;
      overflow: hidden;
      background: #F5EBD7;
    }}
    svg {{
      width: 1080px;
      height: 1920px;
      display: block;
    }}
  </style>
</head>
<body>
{svg_content}
</body>
</html>
"""

HTML_PATH.write_text(html_content, encoding="utf-8")
print(f"Wrote HTML to {HTML_PATH}")

# Render to 1080x1920 PNG using chrome-headless-shell
cmd = [
    str(CHROME_SHELL),
    "--headless",
    "--disable-gpu",
    "--window-size=1080,1920",
    f"--screenshot={str(PNG_PATH)}",
    str(HTML_PATH),
]
print(f"Rendering PNG via chrome-headless-shell: {' '.join(cmd)}")
res = subprocess.run(cmd, capture_output=True, text=True, check=True)
print("Finished. Exists:", PNG_PATH.exists(), "Size:", PNG_PATH.stat().st_size if PNG_PATH.exists() else 0)
