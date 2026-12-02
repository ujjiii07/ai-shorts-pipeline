export type RailCharacterRole =
  | "engineer"
  | "boss"
  | "tycoon"
  | "passenger"
  | "rival";

export type RailCharacterMood =
  | "neutral"
  | "smirk"
  | "grin"
  | "angry"
  | "purpleRage"
  | "worried"
  | "panicked"
  | "smug";

export type RailCharacterProp =
  | "none"
  | "saw"
  | "cane"
  | "newspaper"
  | "sign"
  | "teacup"
  | "drink";

export interface RailCharacterRenderState {
  readonly role: RailCharacterRole;
  readonly mood: RailCharacterMood;
  readonly prop?: RailCharacterProp;
  readonly walkCycle: number;
  readonly mouthOpen: number;
  readonly armWave?: number;
  readonly leanDeg?: number;
  readonly headTiltDeg?: number;
  readonly squashY?: number;
  readonly walkAmplitude?: number;
  readonly alertMark?: boolean;
  readonly sweatDrops?: boolean;
  readonly blink?: boolean;
  readonly sitting?: boolean;
  readonly hatLiftPx?: number;
  readonly hatTiltDeg?: number;
  readonly hatLost?: boolean;
  readonly facing?: 1 | -1;
  readonly purpleAmount?: number;
  readonly steamPhase?: number;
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
    ctx.arc(x2, y2, thickness * 0.72, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.lineWidth = thickness * 1.05;
    ctx.beginPath();
    ctx.moveTo(x2, y2);
    ctx.lineTo(x2 + 28 * facing, y2 + 2 - toeLiftPx * 0.35);
    ctx.stroke();
  }
  ctx.restore();
}

function lerpChannel(a: number, b: number, t: number): number {
  return Math.round(a + (b - a) * Math.max(0, Math.min(1, t)));
}

function headFillColor(purpleAmount: number): string {
  const t = Math.max(0, Math.min(1, purpleAmount));
  if (t <= 0.01) {
    return "#FFFFFF";
  }
  // White -> vivid royal magenta-violet (#A855F7 / #9333EA)
  const r = lerpChannel(255, 168, t);
  const g = lerpChannel(255, 85, t);
  const b = lerpChannel(255, 247, t);
  return `rgb(${r}, ${g}, ${b})`;
}

export function drawRailCharacter(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  state: RailCharacterRenderState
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
    sweatDrops = false,
    blink = false,
    sitting = false,
    hatLiftPx = 0,
    hatTiltDeg = 0,
    hatLost = false,
    facing = 1,
    purpleAmount = mood === "purpleRage" ? 1 : 0,
    steamPhase = 0,
  } = state;

  ctx.clearRect(0, 0, width, height);

  const cx = width * 0.5;
  const footY = height * 0.94;
  const bounce = sitting ? 0 : Math.abs(Math.sin(walkCycle)) * 12 * walkAmplitude;
  const clampedSquash = Math.max(0.84, Math.min(1.18, squashY));
  const stretchX = 1 / Math.sqrt(clampedSquash);

  ctx.save();
  ctx.translate(cx, footY);
  ctx.rotate((leanDeg * Math.PI) / 180);
  ctx.scale(stretchX, clampedSquash);
  ctx.translate(-cx, -footY);

  // Legs
  const hipY = height * 0.71 - bounce;
  const hipL = cx - 26;
  const hipR = cx + 26;

  const strideA = Math.sin(walkCycle) * walkAmplitude;
  const strideB = Math.sin(walkCycle + Math.PI) * walkAmplitude;
  const panicSpread = mood === "panicked" ? 1.32 : 1.0;

  if (sitting) {
    // Dangling legs sitting on bridge girder / booth / deck chair
    const swingA = Math.sin(walkCycle) * 26;
    const swingB = Math.sin(walkCycle + 0.9) * 26;
    drawLimbChain(
      ctx,
      hipL,
      hipY - 8,
      hipL + 42 * facing,
      hipY + 26,
      hipL + (52 + swingA) * facing,
      hipY + 118,
      15,
      "boot",
      facing,
      0
    );
    drawLimbChain(
      ctx,
      hipR,
      hipY - 8,
      hipR + 46 * facing,
      hipY + 22,
      hipR + (58 + swingB) * facing,
      hipY + 114,
      15,
      "boot",
      facing,
      0
    );
  } else {
    const drawLeg = (hx: number, s: number) => {
      const lift = Math.max(0, -s) * 26;
      const kneeX = hx + s * 28 * panicSpread * facing;
      const kneeY = hipY + 78 - lift * 0.65;
      const ankleX = hx + s * 44 * panicSpread * facing;
      const ankleY = footY - lift;
      drawLimbChain(ctx, hx, hipY, kneeX, kneeY, ankleX, ankleY, 15, "boot", facing, lift);
    };
    drawLeg(hipL, strideA);
    drawLeg(hipR, strideB);
  }

  // Back arm
  const shoulderY = height * 0.53 - bounce;
  const shoulderBack = cx - 64 * facing;
  const shoulderFront = cx + 64 * facing;

  const armBackSwing =
    mood === "panicked" || mood === "purpleRage"
      ? -0.9 + Math.sin(armWave * 2) * 0.42
      : -strideA * 0.55;
  const backElbowX = shoulderBack - 36 * facing + Math.sin(armBackSwing) * 20 * facing;
  const backElbowY = shoulderY + 46 - (mood === "panicked" ? 66 : 0);
  const backHandX = backElbowX - 18 * facing + Math.sin(armBackSwing) * 22 * facing;
  const backHandY = backElbowY + (mood === "panicked" ? -38 : 42);
  drawLimbChain(ctx, shoulderBack, shoulderY, backElbowX, backElbowY, backHandX, backHandY, 14, "hand", facing);

  // Torso Capsule
  const torsoW = role === "boss" ? 162 : 148;
  const torsoH = 198;
  const torsoX = cx - torsoW / 2;
  const torsoY = height * 0.51 - bounce;

  let tunicFill = "#0D9488"; // engineer teal
  if (role === "boss") tunicFill = "#CA8A04"; // gold waistcoat
  if (role === "tycoon") tunicFill = "#1E293B"; // dark charcoal tux
  if (role === "passenger") tunicFill = "#7F1D1D"; // warm maroon coat
  if (role === "rival") tunicFill = "#1D4ED8"; // rival blue foreman

  ctx.save();
  drawRoundedRectPath(ctx, torsoX, torsoY, torsoW, torsoH, 70);
  ctx.fillStyle = tunicFill;
  ctx.fill();

  ctx.save();
  ctx.clip();

  // Subtle highlight & cell shade
  ctx.fillStyle = "rgba(255, 255, 255, 0.14)";
  ctx.fillRect(torsoX, torsoY, torsoW * 0.28, torsoH);
  ctx.fillStyle = "rgba(15, 23, 42, 0.18)";
  ctx.fillRect(cx + 22, torsoY, torsoW * 0.5, torsoH);

  if (role === "engineer") {
    // White collar triangle + red kerchief bandana
    ctx.fillStyle = "#DC2626";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(cx - 24 * facing, torsoY + 6);
    ctx.lineTo(cx + 32 * facing, torsoY + 6);
    ctx.lineTo(cx + 12 * facing, torsoY + 68);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Dark overalls / suspenders strips
    ctx.fillStyle = "#0F172A";
    ctx.fillRect(torsoX + 26, torsoY, 18, torsoH * 0.72);
    ctx.fillRect(torsoX + torsoW - 44, torsoY, 18, torsoH * 0.72);
    // Brass suspender buttons
    ctx.fillStyle = "#FACC15";
    ctx.beginPath();
    ctx.arc(torsoX + 35, torsoY + 76, 6, 0, Math.PI * 2);
    ctx.arc(torsoX + torsoW - 35, torsoY + 76, 6, 0, Math.PI * 2);
    ctx.fill();
  } else if (role === "boss") {
    // Crisp white shirt V-front & black bowtie
    ctx.fillStyle = "#F8FAFC";
    ctx.beginPath();
    ctx.moveTo(cx - 28, torsoY + 2);
    ctx.lineTo(cx + 28, torsoY + 2);
    ctx.lineTo(cx + 6 * facing, torsoY + 66);
    ctx.closePath();
    ctx.fill();

    // Bowtie
    ctx.fillStyle = "#0F172A";
    ctx.beginPath();
    ctx.moveTo(cx - 22, torsoY + 8);
    ctx.lineTo(cx, torsoY + 18);
    ctx.lineTo(cx - 22, torsoY + 28);
    ctx.closePath();
    ctx.moveTo(cx + 22, torsoY + 8);
    ctx.lineTo(cx, torsoY + 18);
    ctx.lineTo(cx + 22, torsoY + 28);
    ctx.closePath();
    ctx.fill();

    // Brass waistcoat buttons down center
    ctx.fillStyle = "#FEF08A";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    for (let i = 0; i < 4; i += 1) {
      ctx.beginPath();
      ctx.arc(cx + 12 * facing, torsoY + 78 + i * 24, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    // Gold pocket-watch chain drape
    ctx.strokeStyle = "#FEF08A";
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(cx + 12 * facing, torsoY + 114);
    ctx.quadraticCurveTo(cx + 38 * facing, torsoY + 144, cx + 56 * facing, torsoY + 112);
    ctx.stroke();
  } else if (role === "tycoon") {
    // White shirt triangle + crimson tie + cream lapel stripes
    ctx.fillStyle = "#F8FAFC";
    ctx.beginPath();
    ctx.moveTo(cx - 24, torsoY);
    ctx.lineTo(cx + 24, torsoY);
    ctx.lineTo(cx + 4 * facing, torsoY + 80);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = "#BE123C";
    ctx.beginPath();
    ctx.moveTo(cx - 8, torsoY + 14);
    ctx.lineTo(cx + 8, torsoY + 14);
    ctx.lineTo(cx + 4 * facing, torsoY + 76);
    ctx.closePath();
    ctx.fill();
  } else if (role === "passenger") {
    ctx.fillStyle = "#FEF3C7";
    ctx.beginPath();
    ctx.moveTo(cx - 22, torsoY);
    ctx.lineTo(cx + 22, torsoY);
    ctx.lineTo(cx, torsoY + 64);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "#F59E0B";
    ctx.fillRect(torsoX, torsoY + torsoH * 0.66, torsoW, 14);
  } else {
    // Rival railman overalls/belt
    ctx.fillStyle = "#FBBF24";
    ctx.fillRect(torsoX, torsoY + torsoH * 0.65, torsoW, 16);
    ctx.fillStyle = "#1E3A8A";
    ctx.fillRect(torsoX + 24, torsoY + 38, 30, 26);
  }

  ctx.restore();

  drawRoundedRectPath(ctx, torsoX, torsoY, torsoW, torsoH, 70);
  ctx.strokeStyle = INK;
  ctx.lineWidth = 15;
  ctx.stroke();
  ctx.restore();

  // Front arm + props
  const angryLift =
    mood === "angry" || mood === "purpleRage"
      ? -44 + Math.sin(armWave * 2) * 16
      : mood === "panicked"
        ? -78 + Math.sin(armWave * 2) * 26
        : 0;
  const frontElbowX = shoulderFront + 38 * facing + strideA * 14 * facing;
  const frontElbowY = shoulderY + 42 + angryLift * 0.45;
  let frontHandX = frontElbowX + 18 * facing + strideA * 22 * facing;
  let frontHandY = frontElbowY + 42 + angryLift * 0.55;

  if (prop === "saw") {
    const strokeOffset = Math.sin(armWave * 1.4) * 26;
    frontHandX = cx + (74 + strokeOffset) * facing;
    frontHandY = shoulderY + 86;
  } else if (prop === "cane") {
    frontHandX = cx + 88 * facing;
    frontHandY = shoulderY + 44 + Math.sin(armWave) * 8;
  } else if (prop === "newspaper" || prop === "sign") {
    frontHandX = cx + 96 * facing;
    frontHandY = shoulderY - 10 + Math.sin(armWave * 0.5) * 6;
  } else if (prop === "teacup" || prop === "drink") {
    frontHandX = cx + 82 * facing;
    frontHandY = shoulderY + 12 + Math.sin(armWave) * 5;
  }

  drawLimbChain(ctx, shoulderFront, shoulderY, frontElbowX, frontElbowY, frontHandX, frontHandY, 14, "hand", facing);

  // Prop illustrations
  if (prop === "saw") {
    ctx.save();
    ctx.translate(frontHandX, frontHandY);
    ctx.scale(facing, 1);
    // U-shaped carpenter hacksaw frame + metallic blade
    ctx.strokeStyle = "#D97706";
    ctx.lineWidth = 12;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(-8, -8);
    ctx.lineTo(18, -14);
    ctx.stroke();

    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.moveTo(14, -12);
    ctx.lineTo(14, -36);
    ctx.lineTo(148, -36);
    ctx.lineTo(148, 4);
    ctx.stroke();

    // Steel blade
    ctx.strokeStyle = "#E2E8F0";
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(14, 2);
    ctx.lineTo(148, 2);
    ctx.stroke();
    ctx.restore();
  } else if (prop === "cane") {
    ctx.save();
    ctx.strokeStyle = "#92400E";
    ctx.lineWidth = 11;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(frontHandX, frontHandY);
    ctx.lineTo(frontHandX + 18 * facing, footY - 8);
    ctx.stroke();
    // Brass ferrule tip
    ctx.strokeStyle = "#FACC15";
    ctx.lineWidth = 12;
    ctx.beginPath();
    ctx.moveTo(frontHandX + 15 * facing, footY - 30);
    ctx.lineTo(frontHandX + 18 * facing, footY - 8);
    ctx.stroke();
    ctx.restore();
  } else if (prop === "newspaper") {
    ctx.save();
    ctx.translate(frontHandX + 38 * facing, frontHandY - 12);
    ctx.fillStyle = "#F8FAFC";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    drawRoundedRectPath(ctx, -64, -52, 128, 108, 10);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#B91C1C";
    ctx.fillRect(-54, -40, 108, 20);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 13px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("HERALD", 0, -25);
    ctx.fillStyle = "#0F172A";
    ctx.font = "900 16px sans-serif";
    ctx.fillText("CLICKETY", 0, -4);
    ctx.fillText("CLACK!", 0, 15);
    ctx.fillStyle = "#94A3B8";
    ctx.fillRect(-52, 24, 48, 22);
    ctx.fillRect(4, 26, 48, 6);
    ctx.fillRect(4, 38, 48, 6);
    ctx.restore();
  } else if (prop === "sign") {
    ctx.save();
    ctx.translate(frontHandX + 24 * facing, frontHandY - 22);
    ctx.strokeStyle = "#78350F";
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.moveTo(0, 62);
    ctx.lineTo(0, -14);
    ctx.stroke();
    ctx.fillStyle = "#FEF3C7";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    drawRoundedRectPath(ctx, -68, -68, 136, 68, 8);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#B91C1C";
    ctx.font = "900 20px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("ALL", 0, -38);
    ctx.fillText("ABOARD!", 0, -14);
    ctx.restore();
  } else if (prop === "teacup") {
    ctx.save();
    ctx.translate(frontHandX + 14 * facing, frontHandY - 8);
    ctx.fillStyle = "#F8FAFC";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.roundRect(-14, -12, 28, 22, 6);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  } else if (prop === "drink") {
    ctx.save();
    ctx.translate(frontHandX + 12 * facing, frontHandY - 14);
    ctx.fillStyle = "#FDE047";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.roundRect(-12, -22, 24, 38, 4);
    ctx.fill();
    ctx.stroke();
    ctx.strokeStyle = "#EF4444";
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(2, -22);
    ctx.lineTo(14, -40);
    ctx.stroke();
    ctx.restore();
  }

  // Head
  const headR = 110;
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
  ctx.fillStyle = headFillColor(purpleAmount);
  ctx.fill();

  // Shading inside head
  ctx.save();
  ctx.clip();
  ctx.fillStyle = "rgba(15, 23, 42, 0.14)";
  ctx.beginPath();
  ctx.ellipse(headX + 26, headY + 26, headR, headR * 0.94, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = headFillColor(purpleAmount * 0.86);
  ctx.beginPath();
  ctx.ellipse(headX - 10, headY - 12, headR * 0.9, headR * 0.84, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "rgba(255, 255, 255, 0.25)";
  ctx.beginPath();
  ctx.ellipse(headX - 44, headY - 46, headR * 0.5, headR * 0.34, -0.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  ctx.strokeStyle = INK;
  ctx.lineWidth = 15;
  ctx.beginPath();
  ctx.ellipse(headX, headY, headR, headR * 0.94, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Rosy cheeks on proud/smirk/grin
  if (mood === "grin" || mood === "smirk" || mood === "smug") {
    ctx.fillStyle = "rgba(251, 113, 133, 0.34)";
    ctx.beginPath();
    ctx.ellipse(headX - 42 + 12 * facing, headY + 18, 16, 8.5, 0, 0, Math.PI * 2);
    ctx.ellipse(headX + 42 + 12 * facing, headY + 18, 16, 8.5, 0, 0, Math.PI * 2);
    ctx.fill();
  }

  // Side-swept brown bangs on Engineer (and grey bald-fringe hair when Boss loses hat!)
  if (role === "engineer") {
    ctx.fillStyle = "#5C3A21";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.ellipse(headX - 58 * facing, headY - 52, 46, 26, -0.45 * facing, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (role === "boss" && hatLost) {
    ctx.fillStyle = "#334155";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.arc(headX - 88, headY - 22, 22, Math.PI * 0.4, Math.PI * 1.6);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(headX + 88, headY - 22, 22, Math.PI * 1.4, Math.PI * 0.6);
    ctx.fill();
    ctx.stroke();
  }

  // Eyes
  const faceShiftX = 14 * facing;
  const eyeLx = headX - 28 + faceShiftX;
  const eyeRx = headX + 28 + faceShiftX;
  const eyeY = headY - 6;

  if (blink) {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(eyeLx - 10, eyeY);
    ctx.lineTo(eyeLx + 10, eyeY);
    ctx.moveTo(eyeRx - 10, eyeY);
    ctx.lineTo(eyeRx + 10, eyeY);
    ctx.stroke();
  } else if (mood === "panicked" || mood === "purpleRage") {
    for (const ex of [eyeLx, eyeRx]) {
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.arc(ex, eyeY, mood === "panicked" ? 17 : 15, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.arc(ex + 2 * facing, eyeY + 1, mood === "panicked" ? 5.5 : 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(ex + 2 * facing - 2, eyeY - 1, 2.2, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    const rEye = mood === "smug" || mood === "smirk" ? 10 : 11.5;
    for (const ex of [eyeLx, eyeRx]) {
      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.ellipse(ex, eyeY, rEye, rEye * 1.12, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(ex - 3, eyeY - 3.6, 3.1, 0, Math.PI * 2);
      ctx.fill();
    }
    if (mood === "smirk" || mood === "smug") {
      // Half-lid smug brow slice
      ctx.fillStyle = headFillColor(purpleAmount);
      ctx.fillRect(eyeLx - 14, eyeY - 18, 28, 10);
      ctx.fillRect(eyeRx - 14, eyeY - 18, 28, 10);
    }
  }

  // Eyebrows
  ctx.strokeStyle = INK;
  ctx.lineWidth = 8.5;
  ctx.lineCap = "round";
  if (mood === "angry" || mood === "purpleRage") {
    ctx.beginPath();
    ctx.moveTo(eyeLx - 16, eyeY - 26);
    ctx.lineTo(eyeLx + 12, eyeY - 15);
    ctx.moveTo(eyeRx - 12, eyeY - 15);
    ctx.lineTo(eyeRx + 16, eyeY - 26);
    ctx.stroke();
  } else if (mood === "worried" || mood === "panicked") {
    ctx.beginPath();
    ctx.moveTo(eyeLx - 14, eyeY - 18);
    ctx.lineTo(eyeLx + 10, eyeY - 27);
    ctx.moveTo(eyeRx - 10, eyeY - 27);
    ctx.lineTo(eyeRx + 14, eyeY - 18);
    ctx.stroke();
  } else if (mood === "smug" || mood === "smirk" || mood === "grin") {
    ctx.beginPath();
    ctx.moveTo(eyeLx - 13, eyeY - 22);
    ctx.lineTo(eyeLx + 12, eyeY - 19);
    ctx.moveTo(eyeRx - 12, eyeY - 19);
    ctx.lineTo(eyeRx + 13, eyeY - 24);
    ctx.stroke();
  }

  // Boss mustache
  if (role === "boss" || role === "tycoon") {
    ctx.fillStyle = role === "boss" ? "#334155" : "#1E293B";
    ctx.beginPath();
    ctx.ellipse(headX + faceShiftX - 11, headY + 20, 18, 7.5, -0.22, 0, Math.PI * 2);
    ctx.ellipse(headX + faceShiftX + 11, headY + 20, 18, 7.5, 0.22, 0, Math.PI * 2);
    ctx.fill();
  }

  // Mouth
  const mx = headX + faceShiftX;
  const my = headY + 34 + (role === "boss" || role === "tycoon" ? 6 : 0);
  if (mood === "panicked") {
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.ellipse(mx, my + 2, 18, 22 + mouthOpen * 8, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#EF4444";
    ctx.beginPath();
    ctx.ellipse(mx, my + 14, 11, 7, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (mood === "purpleRage" && mouthOpen < 0.2) {
    // Gritting teeth scowl!
    ctx.fillStyle = "#FFFFFF";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.roundRect(mx - 24, my - 10, 48, 20, 7);
    ctx.fill();
    ctx.stroke();
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(mx - 22, my);
    ctx.lineTo(mx + 22, my);
    ctx.moveTo(mx - 8, my - 9);
    ctx.lineTo(mx - 8, my + 9);
    ctx.moveTo(mx + 8, my - 9);
    ctx.lineTo(mx + 8, my + 9);
    ctx.stroke();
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
  } else if (mood === "angry" || mood === "worried") {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.arc(mx, my + 12, 16, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();
  } else if (mood === "grin") {
    ctx.fillStyle = "#FFFFFF";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(mx, my - 4, 24, 0.1, Math.PI - 0.1);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.arc(mx, my - 6, 17, Math.PI * 0.15, Math.PI * 0.85);
    ctx.stroke();
  }

  ctx.restore();

  // Headgear
  if (!hatLost) {
    ctx.save();
    ctx.translate(headX, headY - headR * 0.72 - Math.min(54, hatLiftPx));
    ctx.rotate((hatTiltDeg * Math.PI) / 180);

    if (role === "engineer") {
      // Striped Blue/White Railroad Engineer Cap
      ctx.fillStyle = "#F8FAFC";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.ellipse(0, -14, 96, 46, 0, Math.PI, Math.PI * 2);
      ctx.closePath();
      ctx.fill();

      ctx.save();
      ctx.clip();
      ctx.strokeStyle = "#1E3A8A";
      ctx.lineWidth = 10;
      for (let sx = -84; sx <= 84; sx += 22) {
        ctx.beginPath();
        ctx.moveTo(sx, -64);
        ctx.quadraticCurveTo(sx + 6, -24, sx + 12, 8);
        ctx.stroke();
      }
      ctx.restore();

      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.ellipse(0, -14, 96, 46, 0, Math.PI, Math.PI * 2);
      ctx.closePath();
      ctx.stroke();

      // Cap band + front visor brim
      ctx.fillStyle = "#1E3A8A";
      ctx.beginPath();
      ctx.roundRect(-94, -18, 188, 22, 8);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = "#1E293B";
      ctx.beginPath();
      ctx.ellipse(40 * facing, 2, 76, 15, 0.08 * facing, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    } else if (role === "boss") {
      // Round black derby / bowler hat
      ctx.fillStyle = "#1E293B";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.arc(0, 6, 78, Math.PI, 0);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Ribbon band
      ctx.fillStyle = "#0F172A";
      ctx.fillRect(-76, -8, 152, 16);

      // Curved bowler brim
      ctx.fillStyle = "#0F172A";
      ctx.beginPath();
      ctx.ellipse(0, 8, 106, 16, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    } else if (role === "tycoon" || role === "passenger") {
      // Tall silk top hat
      ctx.fillStyle = "#111827";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.moveTo(-66, 6);
      ctx.lineTo(-76, -112);
      ctx.quadraticCurveTo(0, -124, 76, -112);
      ctx.lineTo(66, 6);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Gold/crimson hat band
      ctx.fillStyle = role === "tycoon" ? "#F59E0B" : "#991B1B";
      ctx.fillRect(-67, -14, 134, 18);

      // Brim
      ctx.fillStyle = "#0F172A";
      ctx.beginPath();
      ctx.ellipse(0, 8, 108, 15, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    } else {
      // Rival blue railroad foreman peaked cap
      ctx.fillStyle = "#1D4ED8";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.ellipse(0, -10, 92, 42, 0, Math.PI, Math.PI * 2);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#0F172A";
      ctx.beginPath();
      ctx.ellipse(36 * facing, 2, 72, 14, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();
  }

  // Cartoon steam jets erupting out both sides when Boss turns purple!
  if (purpleAmount > 0.35) {
    ctx.save();
    for (const dir of [-1, 1]) {
      const originX = headX + dir * (headR + 8);
      const originY = headY - 38;
      for (let k = 0; k < 3; k += 1) {
        const p = ((steamPhase + k * 0.33) % 1);
        const px = originX + dir * (14 + p * 68);
        const py = originY - p * 34 + Math.sin(p * 8) * 6;
        const r = 14 + (1 - p) * 18;
        ctx.fillStyle = `rgba(248, 250, 252, ${0.85 * (1 - p)})`;
        ctx.strokeStyle = `rgba(20, 24, 39, ${0.75 * (1 - p)})`;
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.arc(px, py, r, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  // Sweat drops (for nervous cab ride or panic)
  if (sweatDrops || mood === "panicked") {
    ctx.fillStyle = "#38BDF8";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5;
    for (const [sx, sy] of [
      [headX - headR - 14, headY - 30],
      [headX + headR + 14, headY - 22],
    ]) {
      ctx.beginPath();
      ctx.moveTo(sx, sy - 18);
      ctx.quadraticCurveTo(sx + 15, sy + 6, sx, sy + 15);
      ctx.quadraticCurveTo(sx - 15, sy + 6, sx, sy - 18);
      ctx.fill();
      ctx.stroke();
    }
  }

  if (alertMark) {
    ctx.save();
    const ax = headX + (headR + 18) * -facing;
    const ay = headY - headR * 0.88;
    ctx.font = "900 62px sans-serif";
    ctx.textAlign = "center";
    ctx.lineWidth = 10;
    ctx.strokeStyle = INK;
    ctx.fillStyle = "#FACC15";
    ctx.strokeText("!", ax, ay);
    ctx.fillText("!", ax, ay);
    ctx.restore();
  }

  ctx.restore(); // headTilt
  ctx.restore(); // lean/squash
}
