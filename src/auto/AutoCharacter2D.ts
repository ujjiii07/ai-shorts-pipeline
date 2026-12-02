import type {
  AutoCharacterMood,
  AutoCharacterProp,
  AutoCharacterRole,
} from "./types";

export interface AutoCharacterRenderState {
  readonly role: AutoCharacterRole;
  readonly mood: AutoCharacterMood;
  readonly prop?: AutoCharacterProp;
  readonly walkCycle: number;
  readonly mouthOpen: number;
  readonly armWave?: number;
  readonly leanDeg?: number;
  readonly headTiltDeg?: number;
  readonly squashY?: number;
  readonly walkAmplitude?: number;
  readonly blink?: boolean;
  readonly facing?: 1 | -1;
}

const INK = "#141827";

function roundedRect(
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

function limbChain(
  ctx: CanvasRenderingContext2D,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  width = 11
) {
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.strokeStyle = INK;
  ctx.lineWidth = width;
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
}

interface RolePalette {
  skin: string;
  body: string;
  accent: string;
  trim: string;
  aura?: string;
}

function getPalette(role: AutoCharacterRole): RolePalette {
  switch (role) {
    case "engineer":
      return { skin: "#FFFFFF", body: "#0F766E", accent: "#DC2626", trim: "#FACC15" };
    case "boss":
      return { skin: "#FFFFFF", body: "#D97706", accent: "#1E293B", trim: "#FEF08A" };
    case "scientist":
      return { skin: "#FFFFFF", body: "#E2E8F0", accent: "#0284C7", trim: "#38BDF8" };
    case "athlete":
      return { skin: "#FFFFFF", body: "#EF4444", accent: "#F8FAFC", trim: "#FACC15" };
    case "explorer":
      return { skin: "#FFFFFF", body: "#92400E", accent: "#F59E0B", trim: "#FDE68A" };
    case "royal_king":
      return {
        skin: "#FEF3C7",
        body: "#991B1B",
        accent: "#FACC15",
        trim: "#FEF08A",
        aura: "rgba(250, 204, 21, 0.22)",
      };
    case "naval_captain":
      return {
        skin: "#FEF3C7",
        body: "#1E3A8A",
        accent: "#FACC15",
        trim: "#F8FAFC",
      };
    case "warrior_prince":
      return {
        skin: "#BAE6FD",
        body: "#EA580C",
        accent: "#FACC15",
        trim: "#FEF08A",
        aura: "rgba(250, 204, 21, 0.30)",
      };
    case "divine_guide":
      return {
        skin: "#7DD3FC",
        body: "#FACC15",
        accent: "#7C3AED",
        trim: "#FDE047",
        aura: "rgba(253, 224, 71, 0.36)",
      };
    case "vanara_hero":
      return {
        skin: "#FDBA74",
        body: "#DC2626",
        accent: "#FACC15",
        trim: "#FEF08A",
        aura: "rgba(249, 115, 22, 0.28)",
      };
    case "sage":
      return {
        skin: "#FDE68A",
        body: "#F97316",
        accent: "#78350F",
        trim: "#FEF3C7",
        aura: "rgba(253, 230, 138, 0.24)",
      };
    case "demon_king":
      return {
        skin: "#DDD6FE",
        body: "#4C1D95",
        accent: "#EF4444",
        trim: "#F59E0B",
      };
    case "narrator":
    default:
      return { skin: "#FFFFFF", body: "#2563EB", accent: "#FACC15", trim: "#F8FAFC" };
  }
}

export function drawAutoCharacter(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  state: AutoCharacterRenderState
) {
  ctx.clearRect(0, 0, w, h);

  const pal = getPalette(state.role);
  const cx = w * 0.5;
  const footY = h * 0.91;
  const amp = state.walkAmplitude ?? 0.35;
  const stride = Math.sin(state.walkCycle) * amp;
  const squashY = state.squashY ?? 1;
  const bounceY = Math.abs(Math.cos(state.walkCycle)) * 6 * amp;
  const facing = state.facing ?? 1;

  ctx.save();
  ctx.translate(cx, footY - bounceY);
  ctx.scale(facing, 1 / Math.max(0.75, squashY));
  ctx.scale(1, Math.max(0.78, squashY));
  ctx.rotate(((state.leanDeg ?? 0) * Math.PI) / 180);

  // Subtle divine halo for mythology heroes/sages
  if (pal.aura) {
    const grad = ctx.createRadialGradient(0, -h * 0.44, 18, 0, -h * 0.44, 175);
    grad.addColorStop(0, pal.aura);
    grad.addColorStop(1, "rgba(255, 255, 255, 0)");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(0, -h * 0.44, 175, 0, Math.PI * 2);
    ctx.fill();
  }

  // Soft contact shadow
  ctx.fillStyle = "rgba(15, 23, 42, 0.24)";
  ctx.beginPath();
  ctx.ellipse(0, bounceY + 4, 80, 18, 0, 0, Math.PI * 2);
  ctx.fill();

  const hipY = -88;
  const hipL = -24;
  const hipR = 24;
  limbChain(ctx, hipL, hipY, hipL - stride * 12, -45, hipL - stride * 24, 0, 12);
  limbChain(ctx, hipR, hipY, hipR + stride * 12, -45, hipR + stride * 24, 0, 12);
  // Feet
  ctx.strokeStyle = INK;
  ctx.lineWidth = 12;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(hipL - stride * 24, 0);
  ctx.lineTo(hipL - stride * 24 + 18, 0);
  ctx.moveTo(hipR + stride * 24, 0);
  ctx.lineTo(hipR + stride * 24 + 18, 0);
  ctx.stroke();

  // Torso
  const torsoW = state.role === "boss" || state.role === "demon_king" || state.role === "royal_king" ? 132 : 114;
  const torsoH = 148;
  const torsoX = -torsoW / 2;
  const torsoY = -232;

  // Vanara curved tail behind torso
  if (state.role === "vanara_hero") {
    ctx.strokeStyle = "#EA580C";
    ctx.lineWidth = 14;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(-28, -96);
    ctx.bezierCurveTo(-110, -108, -125, -240, -76, -262);
    ctx.stroke();
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    ctx.stroke();
  }

  // Royal cape behind torso
  if (state.role === "royal_king") {
    ctx.fillStyle = "#7F1D1D";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(torsoX + 12, torsoY + 12);
    ctx.lineTo(torsoX - 36, -54);
    ctx.lineTo(torsoX + torsoW + 36, -54);
    ctx.lineTo(torsoX + torsoW - 12, torsoY + 12);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  ctx.fillStyle = pal.body;
  ctx.strokeStyle = INK;
  ctx.lineWidth = 9;
  roundedRect(ctx, torsoX, torsoY, torsoW, torsoH, 52);
  ctx.fill();
  ctx.stroke();

  // Outfit accent stripe / sash / straps
  ctx.fillStyle = pal.accent;
  if (state.role === "warrior_prince" || state.role === "divine_guide" || state.role === "sage" || state.role === "vanara_hero") {
    ctx.beginPath();
    ctx.moveTo(torsoX + 18, torsoY + 18);
    ctx.lineTo(torsoX + torsoW - 24, torsoY + torsoH - 22);
    ctx.lineTo(torsoX + torsoW - 8, torsoY + torsoH - 38);
    ctx.lineTo(torsoX + 36, torsoY + 12);
    ctx.closePath();
    ctx.fill();
  } else if (state.role === "engineer") {
    roundedRect(ctx, -34, torsoY + 10, 15, torsoH - 24, 6);
    ctx.fill();
    roundedRect(ctx, 19, torsoY + 10, 15, torsoH - 24, 6);
    ctx.fill();
  } else if (state.role === "naval_captain") {
    // Naval coat double-breasted gold buttons + epaulettes
    roundedRect(ctx, torsoX - 10, torsoY + 4, 30, 14, 6);
    ctx.fill();
    roundedRect(ctx, torsoX + torsoW - 20, torsoY + 4, 30, 14, 6);
    ctx.fill();
    for (const by of [torsoY + 42, torsoY + 74, torsoY + 106]) {
      ctx.beginPath();
      ctx.arc(-16, by, 6, 0, Math.PI * 2);
      ctx.arc(16, by, 6, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (state.role === "royal_king") {
    // Ermine white & gold trim collar + belt
    ctx.fillStyle = "#FEF3C7";
    roundedRect(ctx, -torsoW * 0.36, torsoY + 4, torsoW * 0.72, 24, 10);
    ctx.fill();
    ctx.fillStyle = pal.accent;
    roundedRect(ctx, torsoX + 6, torsoY + torsoH - 34, torsoW - 12, 16, 6);
    ctx.fill();
  } else {
    roundedRect(ctx, -torsoW * 0.25, torsoY + 8, torsoW * 0.5, 22, 8);
    ctx.fill();
  }

  // Arms + Props
  const wave = state.armWave ?? Math.sin(state.walkCycle * 0.8) * 14;
  const shoulderY = torsoY + 34;
  const shoulderL = torsoX + 6;
  const shoulderR = torsoX + torsoW - 6;

  limbChain(ctx, shoulderL, shoulderY, shoulderL - 32, shoulderY + 34, shoulderL - 44, shoulderY + 62 - wave * 0.4, 10);
  const handRX = shoulderR + 48;
  const handRY = shoulderY + 56 - wave;
  limbChain(ctx, shoulderR, shoulderY, shoulderR + 28, shoulderY + 30 - wave * 0.4, handRX, handRY, 10);

  if (state.prop && state.prop !== "none") {
    ctx.save();
    ctx.translate(handRX, handRY);
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    if (state.prop === "bow") {
      ctx.strokeStyle = "#FACC15";
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.arc(-8, -10, 48, -Math.PI * 0.65, Math.PI * 0.65);
      ctx.stroke();
      ctx.strokeStyle = "#F8FAFC";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(-28, -50);
      ctx.lineTo(-28, 30);
      ctx.stroke();
    } else if (state.prop === "gada") {
      ctx.strokeStyle = "#FACC15";
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.moveTo(0, 20);
      ctx.lineTo(14, -42);
      ctx.stroke();
      ctx.fillStyle = "#EAB308";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(16, -54, 22, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "flute") {
      ctx.strokeStyle = "#92400E";
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(-36, -6);
      ctx.lineTo(28, 6);
      ctx.stroke();
    } else if (state.prop === "flask") {
      ctx.fillStyle = "#38BDF8";
      ctx.beginPath();
      ctx.moveTo(-14, 14);
      ctx.lineTo(14, 14);
      ctx.lineTo(5, -16);
      ctx.lineTo(-5, -16);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "scroll") {
      // Rolled ancient Vedic palm-leaf parchment scroll with wooden dowel rods & ink script
      ctx.fillStyle = "#FEF3C7";
      roundedRect(ctx, -18, -22, 42, 46, 5);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#78350F";
      roundedRect(ctx, -23, -25, 52, 8, 4);
      ctx.fill();
      ctx.stroke();
      roundedRect(ctx, -23, 18, 52, 8, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#FACC15";
      for (const kx of [-24, 28]) {
        for (const ky of [-21, 22]) {
          ctx.beginPath();
          ctx.arc(kx, ky, 4.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.strokeStyle = "#9A3412";
      ctx.lineWidth = 3;
      for (const ly of [-9, 0, 9]) {
        ctx.beginPath();
        ctx.moveTo(-11, ly);
        ctx.lineTo(17, ly);
        ctx.stroke();
      }
    } else if (state.prop === "tablet") {
      ctx.fillStyle = "#0F172A";
      roundedRect(ctx, -17, -24, 36, 48, 6);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#0284C7";
      roundedRect(ctx, -12, -18, 26, 10, 2);
      ctx.fill();
      ctx.strokeStyle = "#4ADE80";
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(-11, 12);
      ctx.lineTo(-3, 2);
      ctx.lineTo(4, 8);
      ctx.lineTo(12, -2);
      ctx.stroke();
    } else if (state.prop === "cane") {
      ctx.strokeStyle = "#92400E";
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(0, -10);
      ctx.lineTo(4, 65);
      ctx.stroke();
    } else if (state.prop === "trophy") {
      ctx.fillStyle = "#FACC15";
      ctx.beginPath();
      ctx.arc(0, -24, 16, 0, Math.PI);
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "saw") {
      ctx.fillStyle = "#CBD5E1";
      roundedRect(ctx, -6, -8, 62, 16, 3);
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "telescope") {
      ctx.fillStyle = "#F59E0B";
      ctx.beginPath();
      ctx.moveTo(-6, 4);
      ctx.lineTo(54, -22);
      ctx.lineTo(58, -10);
      ctx.lineTo(-2, 14);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "hammer") {
      ctx.strokeStyle = "#78350F";
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.moveTo(0, 14);
      ctx.lineTo(6, -34);
      ctx.stroke();
      ctx.fillStyle = "#64748B";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4;
      roundedRect(ctx, -14, -48, 42, 18, 4);
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "cannonball") {
      ctx.fillStyle = "#1E293B";
      ctx.beginPath();
      ctx.arc(4, -10, 20, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    } else if (state.prop === "trident") {
      ctx.strokeStyle = "#FACC15";
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(0, 42);
      ctx.lineTo(0, -52);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(-16, -24);
      ctx.lineTo(-16, -48);
      ctx.moveTo(16, -24);
      ctx.lineTo(16, -48);
      ctx.moveTo(-16, -24);
      ctx.lineTo(16, -24);
      ctx.stroke();
    } else if (state.prop === "crown") {
      ctx.fillStyle = "#FACC15";
      ctx.beginPath();
      ctx.moveTo(-18, 6);
      ctx.lineTo(-16, -20);
      ctx.lineTo(-4, -8);
      ctx.lineTo(0, -24);
      ctx.lineTo(4, -8);
      ctx.lineTo(16, -20);
      ctx.lineTo(18, 6);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();
  }

  // Head
  const headR = 76;
  const headY = torsoY - 70;
  ctx.save();
  ctx.translate(0, headY);
  ctx.rotate(((state.headTiltDeg ?? 0) * Math.PI) / 180);

  // Vanara round monkey ears
  if (state.role === "vanara_hero") {
    ctx.fillStyle = "#EA580C";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    for (const ex of [-headR - 8, headR + 8]) {
      ctx.beginPath();
      ctx.arc(ex, -8, 22, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
  }

  let faceColor = pal.skin;
  if (state.mood === "rage") {
    faceColor = "#A855F7";
  } else if (state.mood === "angry") {
    faceColor = "#FECACA";
  }

  ctx.fillStyle = faceColor;
  ctx.strokeStyle = INK;
  ctx.lineWidth = 9;
  ctx.beginPath();
  ctx.arc(0, 0, headR, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Royal beard for king
  if (state.role === "royal_king") {
    ctx.fillStyle = "#92400E";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(-42, 24);
    ctx.quadraticCurveTo(0, 86, 42, 24);
    ctx.quadraticCurveTo(0, 44, -42, 24);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  // Tilak for mythology characters
  if (
    state.role === "warrior_prince" ||
    state.role === "divine_guide" ||
    state.role === "sage" ||
    state.role === "vanara_hero"
  ) {
    ctx.fillStyle = state.role === "sage" ? "#F8FAFC" : "#EF4444";
    roundedRect(ctx, -4, -52, 8, 22, 3);
    ctx.fill();
  }

  // Headgear: Crown / Hair / Hat / Peacock Feather
  if (
    state.role === "warrior_prince" ||
    state.role === "divine_guide" ||
    state.role === "demon_king" ||
    state.role === "royal_king" ||
    state.role === "vanara_hero"
  ) {
    ctx.fillStyle = state.role === "demon_king" ? "#F59E0B" : "#FACC15";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(-48, -58);
    ctx.lineTo(-34, -108);
    ctx.lineTo(-10, -82);
    ctx.lineTo(0, -118);
    ctx.lineTo(10, -82);
    ctx.lineTo(34, -108);
    ctx.lineTo(48, -58);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    if (state.role === "divine_guide") {
      ctx.fillStyle = "#10B981";
      ctx.beginPath();
      ctx.ellipse(26, -126, 12, 22, 0.35, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#1D4ED8";
      ctx.beginPath();
      ctx.arc(28, -128, 6, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (state.role === "naval_captain") {
    // Classic bicorn naval admiral hat
    ctx.fillStyle = "#0F172A";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(-88, -48);
    ctx.quadraticCurveTo(0, -135, 88, -48);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#FACC15";
    roundedRect(ctx, -56, -58, 112, 12, 5);
    ctx.fill();
  } else if (state.role === "engineer") {
    ctx.fillStyle = "#1E3A8A";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    roundedRect(ctx, -56, -86, 112, 34, 16);
    ctx.fill();
    ctx.stroke();
    roundedRect(ctx, -38, -60, 108, 12, 6);
    ctx.fill();
    ctx.stroke();
  } else if (state.role === "boss") {
    ctx.fillStyle = "#1E293B";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    roundedRect(ctx, -42, -102, 84, 46, 20);
    ctx.fill();
    ctx.stroke();
    roundedRect(ctx, -64, -64, 128, 14, 7);
    ctx.fill();
    ctx.stroke();
  }

  // Eyes & Eyebrows
  const eyeY = -12;
  const eyeOffset = 25;
  const isCalmWise = state.mood === "serene";
  const isGentleSpeaker =
    state.mood === "serene" ||
    state.mood === "excited" ||
    state.mood === "smirk" ||
    state.mood === "neutral";
  if (state.blink) {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(-eyeOffset - 10, eyeY);
    ctx.lineTo(-eyeOffset + 10, eyeY);
    ctx.moveTo(eyeOffset - 10, eyeY);
    ctx.lineTo(eyeOffset + 10, eyeY);
    ctx.stroke();
  } else if (isCalmWise) {
    // Calm half-lidded almond eyes so Rishis look peaceful & wise, never startled
    for (const ex of [-eyeOffset, eyeOffset]) {
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(ex, eyeY + 1, 10.5, 7.5, 0, 0, Math.PI * 2);
      ctx.fillStyle = "#FFFFFF";
      ctx.fill();
      ctx.clip();
      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.arc(ex, eyeY + 1, 5.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      ctx.strokeStyle = INK;
      ctx.lineWidth = 3.6;
      ctx.beginPath();
      ctx.ellipse(ex, eyeY + 1, 10.5, 7.5, 0, 0, Math.PI * 2);
      ctx.stroke();
      // Calm upper eyelid line
      ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.moveTo(ex - 11.5, eyeY - 3);
      ctx.quadraticCurveTo(ex, eyeY - 9, ex + 11.5, eyeY - 3);
      ctx.stroke();
    }
  } else {
    const eyeR = isGentleSpeaker ? 11 : 12;
    const pupilR = isGentleSpeaker ? 5.8 : 5.5;
    for (const ex of [-eyeOffset, eyeOffset]) {
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(ex, eyeY, eyeR, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.arc(ex + 1.5, eyeY, pupilR, 0, Math.PI * 2);
      ctx.fill();
      if (isGentleSpeaker) {
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath();
        ctx.arc(ex + 3.2, eyeY - 2, 1.8, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  // Brows
  ctx.strokeStyle = INK;
  ctx.lineWidth = 6.5;
  ctx.lineCap = "round";
  const browTilt =
    state.mood === "angry" || state.mood === "rage" || state.mood === "determined"
      ? 9
      : state.mood === "worried"
        ? -8
        : 0;
  if (isCalmWise) {
    for (const dir of [-1, 1]) {
      const bx = dir * eyeOffset;
      ctx.beginPath();
      ctx.moveTo(bx - 13, eyeY - 17);
      ctx.quadraticCurveTo(bx, eyeY - 24, bx + 13, eyeY - 17);
      ctx.stroke();
    }
  } else {
    ctx.beginPath();
    ctx.moveTo(-eyeOffset - 14, eyeY - 22 - browTilt * 0.5);
    ctx.lineTo(-eyeOffset + 12, eyeY - 22 + browTilt);
    ctx.moveTo(eyeOffset - 12, eyeY - 22 + browTilt);
    ctx.lineTo(eyeOffset + 14, eyeY - 22 - browTilt * 0.5);
    ctx.stroke();
  }

  // Mouth (30fps lip-sync)
  const openAmt = Math.max(0, Math.min(1, state.mouthOpen));
  if (openAmt > 0.08) {
    if (isGentleSpeaker) {
      // Friendly warm D-smile speaking mouth (curved happy top lip + rounded lower jaw)
      const mw = 14 + openAmt * 5;
      const mh = 5 + openAmt * 11;
      ctx.fillStyle = "#7F1D1D";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.moveTo(-mw, 22);
      ctx.quadraticCurveTo(0, 25, mw, 22);
      ctx.quadraticCurveTo(mw * 0.72, 22 + mh, 0, 23 + mh);
      ctx.quadraticCurveTo(-mw * 0.72, 22 + mh, -mw, 22);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#FB7185";
      ctx.beginPath();
      ctx.ellipse(0, 22 + mh * 0.7, Math.min(8, mw * 0.45), Math.max(2.2, mh * 0.25), 0, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.fillStyle = "#1E293B";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.ellipse(0, 28, 16 + openAmt * 6, 6 + openAmt * 14, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#FB7185";
      ctx.beginPath();
      ctx.ellipse(0, 31 + openAmt * 6, 10, 4 + openAmt * 4, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5.5;
    ctx.beginPath();
    if (state.mood === "angry" || state.mood === "rage" || state.mood === "worried") {
      ctx.arc(0, 38, 14, Math.PI * 1.15, Math.PI * 1.85);
    } else if (state.mood === "serene" || state.mood === "excited" || state.mood === "smirk") {
      ctx.arc(0, 20, 16, Math.PI * 0.15, Math.PI * 0.85);
    } else {
      ctx.moveTo(-14, 28);
      ctx.lineTo(14, 28);
    }
    ctx.stroke();
  }

  ctx.restore();
  ctx.restore();
}
