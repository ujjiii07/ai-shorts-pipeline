export type CharacterRole = "soldier" | "officer" | "scientist" | "modern";

export type CharacterMood =
  | "neutral"
  | "proud"
  | "whistling"
  | "worried"
  | "panicked"
  | "smug";

export type CharacterProp = "none" | "whistle" | "pointer" | "drumstick";

export interface CharacterRenderState {
  readonly role: CharacterRole;
  readonly mood: CharacterMood;
  readonly prop?: CharacterProp;
  readonly walkCycle: number;
  readonly mouthOpen: number;
  readonly armWave?: number;
  readonly leanDeg?: number;
  readonly headTiltDeg?: number;
  readonly squashY?: number;
  readonly walkAmplitude?: number;
  readonly alertMark?: boolean;
  readonly blink?: boolean;
  readonly hatLiftPx?: number;
  readonly hatTiltDeg?: number;
  readonly facing?: 1 | -1;
  readonly shirtTint?: string;
}

const INK = "#141827";

function drawRoundedRectPath(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.lineTo(x + w - rad, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
  ctx.lineTo(x + w, y + h - rad);
  ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
  ctx.lineTo(x + rad, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
  ctx.lineTo(x, y + rad);
  ctx.quadraticCurveTo(x, y, x + rad, y);
  ctx.closePath();
}

function drawLimbChain(
  ctx: CanvasRenderingContext2D,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  thickness: number,
  endType: "hand" | "boot",
  facing: 1 | -1,
  toeLiftPx = 0
) {
  ctx.save();
  ctx.strokeStyle = INK;
  ctx.lineWidth = thickness;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  if (endType === "hand") {
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.arc(x2, y2, thickness * 0.74, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.lineWidth = thickness * 1.05;
    ctx.beginPath();
    ctx.moveTo(x2, y2);
    ctx.lineTo(x2 + 26 * facing, y2 + 2 - toeLiftPx * 0.38);
    ctx.stroke();
  }
  ctx.restore();
}

export function drawStoryCharacter(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  state: CharacterRenderState
): void {
  const {
    role,
    mood,
    prop = "none",
    walkCycle,
    mouthOpen,
    armWave = 0,
    leanDeg = 0,
    headTiltDeg = 0,
    squashY = 1.0,
    walkAmplitude = 1.0,
    alertMark = false,
    blink = false,
    hatLiftPx = 0,
    hatTiltDeg = 0,
    facing = 1,
    shirtTint,
  } = state;

  ctx.clearRect(0, 0, width, height);

  const cx = width * 0.5;
  const footY = height * 0.94;
  const bounce = Math.abs(Math.sin(walkCycle)) * 13 * walkAmplitude;
  const clampedSquash = Math.max(0.84, Math.min(1.18, squashY));
  const stretchX = 1 / Math.sqrt(clampedSquash);

  ctx.save();
  ctx.translate(cx, footY);
  ctx.rotate((leanDeg * Math.PI) / 180);
  ctx.scale(stretchX, clampedSquash);
  ctx.translate(-cx, -footY);

  // Legs (attached below capsule hip)
  const hipY = height * 0.71 - bounce;
  const hipL = cx - 28;
  const hipR = cx + 28;

  const strideA = Math.sin(walkCycle) * walkAmplitude;
  const strideB = Math.sin(walkCycle + Math.PI) * walkAmplitude;
  const panicSpread = mood === "panicked" ? 1.38 : 1.0;

  const drawLeg = (hx: number, s: number) => {
    const lift = Math.max(0, -s) * 28;
    const kneeX = hx + s * 28 * panicSpread * facing;
    const kneeY = hipY + 78 - lift * 0.65;
    const ankleX = hx + s * 46 * panicSpread * facing;
    const ankleY = footY - lift;
    drawLimbChain(ctx, hx, hipY, kneeX, kneeY, ankleX, ankleY, 15, "boot", facing, lift);
  };

  drawLeg(hipL, strideA);
  drawLeg(hipR, strideB);

  // Back arm
  const shoulderY = height * 0.53 - bounce;
  const shoulderBack = cx - 64 * facing;
  const shoulderFront = cx + 64 * facing;

  const armBackSwing = mood === "panicked" ? -1.1 + Math.sin(armWave * 2) * 0.45 : -strideA * 0.55;
  const backElbowX = shoulderBack - 36 * facing + Math.sin(armBackSwing) * 22 * facing;
  const backElbowY = shoulderY + 48 - (mood === "panicked" ? 72 : 0);
  const backHandX = backElbowX - 18 * facing + Math.sin(armBackSwing) * 26 * facing;
  const backHandY = backElbowY + (mood === "panicked" ? -42 : 44);
  drawLimbChain(ctx, shoulderBack, shoulderY, backElbowX, backElbowY, backHandX, backHandY, 14, "hand", facing);

  // Torso Capsule
  const torsoW = 148;
  const torsoH = 198;
  const torsoX = cx - torsoW / 2;
  const torsoY = height * 0.51 - bounce;

  let tunicFill = shirtTint ?? "#C82333";
  if (!shirtTint) {
    if (role === "officer") tunicFill = "#8B1D2C";
    if (role === "scientist") tunicFill = "#F1F5F9";
    if (role === "modern") tunicFill = "#4D7C0F";
  }

  ctx.save();
  drawRoundedRectPath(ctx, torsoX, torsoY, torsoW, torsoH, 68);
  ctx.fillStyle = tunicFill;
  ctx.fill();

  // Clip inside torso for costume details & subtle cell shading
  ctx.save();
  ctx.clip();

  // Tunic depth highlights + cell shadow on torso
  ctx.fillStyle = "rgba(255, 255, 255, 0.14)";
  ctx.fillRect(torsoX, torsoY, torsoW * 0.28, torsoH);
  ctx.fillStyle = "rgba(15, 23, 42, 0.18)";
  ctx.fillRect(cx + 18, torsoY, torsoW * 0.5, torsoH);

  if (role === "soldier") {
    // White crossed leather shoulder straps
    ctx.strokeStyle = "#F8FAFC";
    ctx.lineWidth = 18;
    ctx.beginPath();
    ctx.moveTo(torsoX + 14, torsoY);
    ctx.lineTo(torsoX + torsoW - 14, torsoY + torsoH * 0.68);
    ctx.moveTo(torsoX + torsoW - 14, torsoY);
    ctx.lineTo(torsoX + 14, torsoY + torsoH * 0.68);
    ctx.stroke();

    // Belt + brass plate
    ctx.fillStyle = "#1E293B";
    ctx.fillRect(torsoX, torsoY + torsoH * 0.62, torsoW, 20);
    ctx.fillStyle = "#FBBF24";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    ctx.fillRect(cx - 18, torsoY + torsoH * 0.59, 36, 26);
    ctx.strokeRect(cx - 18, torsoY + torsoH * 0.59, 36, 26);
  } else if (role === "officer") {
    // Sash + brass buttons
    ctx.fillStyle = "#FBBF24";
    ctx.fillRect(torsoX, torsoY + torsoH * 0.64, torsoW, 18);
    ctx.fillStyle = "#F59E0B";
    for (let i = 0; i < 3; i += 1) {
      ctx.beginPath();
      ctx.arc(cx + 8 * facing, torsoY + 52 + i * 28, 7, 0, Math.PI * 2);
      ctx.fill();
    }
    // Gold epaulettes on shoulders
    ctx.fillStyle = "#FBBF24";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.ellipse(torsoX + 16, torsoY + 26, 26, 13, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(torsoX + torsoW - 16, torsoY + 26, 26, 13, 0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (role === "scientist") {
    // Vest & tie
    ctx.fillStyle = "#334155";
    ctx.beginPath();
    ctx.moveTo(cx - 34, torsoY);
    ctx.lineTo(cx + 34, torsoY);
    ctx.lineTo(cx + 42, torsoY + torsoH);
    ctx.lineTo(cx - 42, torsoY + torsoH);
    ctx.closePath();
    ctx.fill();

    // Red-gold tie
    ctx.fillStyle = "#D97706";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(cx, torsoY + 12);
    ctx.lineTo(cx - 14, torsoY + 62);
    ctx.lineTo(cx, torsoY + 126);
    ctx.lineTo(cx + 14, torsoY + 62);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else {
    // Modern recruit belt & collar pocket
    ctx.fillStyle = "#365314";
    ctx.fillRect(torsoX + 16, torsoY + 52, 34, 30);
    ctx.fillStyle = "#1E293B";
    ctx.fillRect(torsoX, torsoY + torsoH * 0.65, torsoW, 20);
  }

  ctx.restore();

  // Thick torso ink outline
  drawRoundedRectPath(ctx, torsoX, torsoY, torsoW, torsoH, 68);
  ctx.strokeStyle = INK;
  ctx.lineWidth = 15;
  ctx.stroke();
  ctx.restore();

  // Front arm + optional prop
  const waveLift = mood === "whistling" ? -68 : mood === "panicked" ? -82 + Math.sin(armWave * 2.2) * 32 : 0;
  const frontElbowX = shoulderFront + 38 * facing + strideA * 18 * facing;
  const frontElbowY = shoulderY + 46 + waveLift * 0.4;
  let frontHandX = frontElbowX + 18 * facing + strideA * 28 * facing;
  let frontHandY = frontElbowY + 42 + waveLift * 0.65;

  if (prop === "pointer") {
    frontHandX = cx + 96 * facing;
    frontHandY = shoulderY - 26 + Math.sin(armWave) * 14;
  } else if (prop === "whistle") {
    frontHandX = cx + 44 * facing;
    frontHandY = shoulderY - 46;
  }

  drawLimbChain(ctx, shoulderFront, shoulderY, frontElbowX, frontElbowY, frontHandX, frontHandY, 14, "hand", facing);

  if (prop === "pointer") {
    ctx.save();
    ctx.strokeStyle = "#92400E";
    ctx.lineWidth = 9;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(frontHandX, frontHandY);
    ctx.lineTo(frontHandX + 108 * facing, frontHandY - 62);
    ctx.stroke();
    ctx.restore();
  } else if (prop === "whistle") {
    ctx.save();
    ctx.fillStyle = "#E2E8F0";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(frontHandX + 12 * facing, frontHandY - 6, 13, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  // Head (signature large crisp white oval sphere with expressive neck tilt)
  const headR = 112;
  const headX = cx;
  const headY = height * 0.38 - bounce;
  const neckY = height * 0.48 - bounce;

  ctx.save();
  ctx.translate(headX, neckY);
  ctx.rotate((headTiltDeg * Math.PI) / 180);
  ctx.translate(-headX, -neckY);

  ctx.save();
  ctx.beginPath();
  ctx.ellipse(headX, headY, headR, headR * 0.94, 0, 0, Math.PI * 2);
  ctx.fillStyle = "#FFFFFF";
  ctx.fill();

  // Warm rim glow + soft 2.5D cell shadow inside head
  ctx.save();
  ctx.clip();
  ctx.fillStyle = "rgba(148, 163, 184, 0.25)";
  ctx.beginPath();
  ctx.ellipse(headX + 26, headY + 26, headR, headR * 0.94, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#FFFFFF";
  ctx.beginPath();
  ctx.ellipse(headX - 10, headY - 12, headR * 0.9, headR * 0.84, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "rgba(254, 249, 195, 0.45)";
  ctx.beginPath();
  ctx.ellipse(headX - 46, headY - 46, headR * 0.52, headR * 0.36, -0.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  ctx.strokeStyle = INK;
  ctx.lineWidth = 15;
  ctx.beginPath();
  ctx.ellipse(headX, headY, headR, headR * 0.94, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Subtle rosy cheeks on proud/whistling/smug moods
  if (mood === "proud" || mood === "whistling" || mood === "smug") {
    ctx.fillStyle = "rgba(251, 113, 133, 0.38)";
    ctx.beginPath();
    ctx.ellipse(headX - 42 + 12 * facing, headY + 18, 17, 9, 0, 0, Math.PI * 2);
    ctx.ellipse(headX + 42 + 12 * facing, headY + 18, 17, 9, 0, 0, Math.PI * 2);
    ctx.fill();
  }

  // Eyes (shifted slightly toward facing side with crisp white specular catchlight)
  const faceShiftX = 14 * facing;
  const eyeLx = headX - 28 + faceShiftX;
  const eyeRx = headX + 28 + faceShiftX;
  const eyeY = headY - 6;

  ctx.fillStyle = INK;
  ctx.strokeStyle = INK;
  ctx.lineWidth = 8;
  ctx.lineCap = "round";

  if (blink) {
    ctx.beginPath();
    ctx.moveTo(eyeLx - 10, eyeY);
    ctx.lineTo(eyeLx + 10, eyeY);
    ctx.moveTo(eyeRx - 10, eyeY);
    ctx.lineTo(eyeRx + 10, eyeY);
    ctx.stroke();
  } else if (mood === "panicked") {
    for (const ex of [eyeLx, eyeRx]) {
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.arc(ex, eyeY, 17, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.arc(ex + 2 * facing, eyeY + 2, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(ex + 2 * facing - 2, eyeY, 2.3, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    const rEye = mood === "smug" ? 9.5 : 11.5;
    for (const ex of [eyeLx, eyeRx]) {
      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.ellipse(ex, eyeY, rEye, rEye * 1.15, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(ex - 3.2, eyeY - 3.8, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Eyebrows
  ctx.strokeStyle = INK;
  ctx.lineWidth = 8;
  ctx.lineCap = "round";
  if (mood === "worried" || mood === "panicked") {
    ctx.beginPath();
    ctx.moveTo(eyeLx - 14, eyeY - 18);
    ctx.lineTo(eyeLx + 10, eyeY - 26);
    ctx.moveTo(eyeRx - 10, eyeY - 26);
    ctx.lineTo(eyeRx + 14, eyeY - 18);
    ctx.stroke();
  } else if (mood === "proud" || mood === "smug") {
    ctx.beginPath();
    ctx.moveTo(eyeLx - 14, eyeY - 22);
    ctx.lineTo(eyeLx + 12, eyeY - 18);
    ctx.moveTo(eyeRx - 12, eyeY - 18);
    ctx.lineTo(eyeRx + 14, eyeY - 24);
    ctx.stroke();
  }

  // Scientist round glasses
  if (role === "scientist") {
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(eyeLx, eyeY, 22, 0, Math.PI * 2);
    ctx.moveTo(eyeLx + 22, eyeY);
    ctx.lineTo(eyeRx - 22, eyeY);
    ctx.moveTo(eyeRx + 22, eyeY);
    ctx.arc(eyeRx, eyeY, 22, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Officer mustache
  if (role === "officer") {
    ctx.fillStyle = "#334155";
    ctx.beginPath();
    ctx.ellipse(headX + faceShiftX - 10, headY + 20, 18, 8, -0.25, 0, Math.PI * 2);
    ctx.ellipse(headX + faceShiftX + 10, headY + 20, 18, 8, 0.25, 0, Math.PI * 2);
    ctx.fill();
  }

  // Mouth (Lip-synced with mouthOpen + mood)
  const mx = headX + faceShiftX;
  const my = headY + 34 + (role === "officer" ? 6 : 0);
  if (mood === "panicked") {
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.ellipse(mx, my + 2, 18, 22 + mouthOpen * 10, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#EF4444";
    ctx.beginPath();
    ctx.ellipse(mx, my + 14, 11, 7, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (mood === "whistling") {
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.arc(mx + 6 * facing, my, 9, 0, Math.PI * 2);
    ctx.fill();
  } else if (mouthOpen > 0.16) {
    const mh = 8 + mouthOpen * 20;
    const mw = 14 + mouthOpen * 10;
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.ellipse(mx, my, mw, mh, 0, 0, Math.PI * 2);
    ctx.fill();
    if (mouthOpen > 0.42) {
      ctx.fillStyle = "#EF4444";
      ctx.beginPath();
      ctx.ellipse(mx, my + mh * 0.45, mw * 0.62, mh * 0.45, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (mood === "worried") {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.arc(mx, my + 12, 16, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();
  } else {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.arc(mx, my - 6, 17, Math.PI * 0.15, Math.PI * 0.85);
    ctx.stroke();
  }
  ctx.restore();

  // Headgear (drawn in separate transform so hat pops/flies off cleanly inside upper headroom)
  ctx.save();
  ctx.translate(headX, headY - headR * 0.72 - Math.min(54, hatLiftPx));
  ctx.rotate((hatTiltDeg * Math.PI) / 180);

  if (role === "soldier" || role === "officer") {
    // Tall 1831 Shako hat
    const isOfficer = role === "officer";
    const hatW = isOfficer ? 176 : 156;
    const hatH = isOfficer ? 132 : 122;

    // Red/white feather plume
    ctx.fillStyle = isOfficer ? "#FBBF24" : "#EF4444";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.ellipse(16 * facing, -hatH - 12, 16, 30, 0.15 * facing, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Hat body trapezoid
    ctx.fillStyle = "#1E293B";
    ctx.beginPath();
    ctx.moveTo(-hatW * 0.44, 18);
    ctx.lineTo(-hatW * 0.52, -hatH + 10);
    ctx.quadraticCurveTo(0, -hatH - 14, hatW * 0.52, -hatH + 10);
    ctx.lineTo(hatW * 0.44, 18);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Gold band + crest
    ctx.fillStyle = "#FBBF24";
    ctx.fillRect(-hatW * 0.44, -6, hatW * 0.88, 16);
    ctx.beginPath();
    ctx.arc(12 * facing, -hatH * 0.46, 17, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Glossy visor brim
    ctx.fillStyle = "#0F172A";
    ctx.beginPath();
    ctx.ellipse(22 * facing, 18, 92, 18, 0.08 * facing, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (role === "modern") {
    // Green patrol / combat helmet
    ctx.fillStyle = "#3F6212";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 12;
    ctx.beginPath();
    ctx.arc(0, 14, 114, Math.PI, 0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#365314";
    ctx.beginPath();
    ctx.ellipse(24 * facing, 16, 98, 16, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else {
    // Scientist hair tufts
    ctx.fillStyle = "#CBD5E1";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.arc(-84, 24, 26, Math.PI * 0.6, Math.PI * 1.9);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(84, 24, 26, Math.PI * 1.1, Math.PI * 2.4);
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();

  // Panic sweat drops / whistling music notes / braking exclamation overlays!
  if (mood === "panicked") {
    ctx.fillStyle = "#38BDF8";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    for (const [sx, sy] of [
      [headX - headR - 18, headY - 34],
      [headX + headR + 18, headY - 22],
    ]) {
      ctx.beginPath();
      ctx.moveTo(sx, sy - 20);
      ctx.quadraticCurveTo(sx + 16, sy + 6, sx, sy + 16);
      ctx.quadraticCurveTo(sx - 16, sy + 6, sx, sy - 20);
      ctx.fill();
      ctx.stroke();
    }
  } else if (mood === "whistling") {
    ctx.save();
    const bobA = Math.sin(armWave * 0.9) * 8;
    const bobB = Math.cos(armWave * 0.9) * 9;

    const drawNote = (
      nx: number,
      ny: number,
      fill: string,
      doubleBeam: boolean
    ) => {
      ctx.save();
      ctx.translate(nx, ny);
      ctx.lineWidth = 5;
      ctx.strokeStyle = INK;
      ctx.fillStyle = fill;
      // Notehead 1
      ctx.beginPath();
      ctx.ellipse(-6, 10, 9, 6.5, -0.35, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Stem 1
      ctx.beginPath();
      ctx.moveTo(2, 8);
      ctx.lineTo(2, -18);
      if (doubleBeam) {
        ctx.lineTo(20, -22);
        ctx.lineTo(20, 4);
      }
      ctx.stroke();
      if (!doubleBeam) {
        // Flag
        ctx.beginPath();
        ctx.moveTo(2, -18);
        ctx.quadraticCurveTo(15, -13, 12, -2);
        ctx.stroke();
      } else {
        // Notehead 2 + thicker beam bar
        ctx.beginPath();
        ctx.ellipse(12, 6, 9, 6.5, -0.35, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.moveTo(1, -17);
        ctx.lineTo(21, -21);
        ctx.stroke();
      }
      ctx.restore();
    };

    const nx1 = headX + (headR + 12) * facing;
    const ny1 = headY - 56 + bobA;
    drawNote(nx1, ny1, "#FACC15", false);

    const nx2 = headX + (headR + 38) * facing;
    const ny2 = headY - 88 + bobB;
    drawNote(nx2, ny2, "#38BDF8", true);
    ctx.restore();
  } else if (alertMark) {
    ctx.save();
    const ax = headX + (headR + 18) * -facing;
    const ay = headY - headR * 0.88;
    ctx.font = "900 64px sans-serif";
    ctx.textAlign = "center";
    ctx.lineWidth = 10;
    ctx.strokeStyle = INK;
    ctx.fillStyle = "#FACC15";
    ctx.strokeText("!", ax, ay);
    ctx.fillText("!", ax, ay);
    ctx.restore();
  }

  ctx.restore(); // close headTilt transform
  ctx.restore(); // close spine lean/squash transform
}
