import type React from "react";
import { interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { EnhancedCharacterSvg } from "./EnhancedCharacterSvg";
import { VectorEnvironmentSvg } from "./VectorEnvironmentSvg";
import { type AutoStoryProps, type AutoEnvironmentType, type AutoCharacterRole, type AutoCharacterMood, type AutoCharacterProp } from "./types";

function inferDefaultCuriosityEnv(topicTitle?: string): AutoEnvironmentType {
  const t = (topicTitle || "").toLowerCase();
  if (t.includes("train") || t.includes("rail") || t.includes("locomotive")) return "railroad_tracks";
  if (t.includes("bridge") || t.includes("gorge")) return "canyon_gorge";
  if (t.includes("plane") || t.includes("flight") || t.includes("aircraft") || t.includes("runway") || t.includes("air")) return "aviation_runway";
  if (t.includes("factory") || t.includes("plant") || t.includes("steel") || t.includes("crane")) return "factory_industrial";
  if (t.includes("rocket") || t.includes("space") || t.includes("orbit") || t.includes("apollo") || t.includes("saturn")) return "space_cosmos";
  if (t.includes("stadium") || t.includes("jump") || t.includes("run") || t.includes("sprint") || t.includes("sport") || t.includes("mile")) return "stadium_arena";
  if (t.includes("ship") || t.includes("boat") || t.includes("ocean") || t.includes("sea") || t.includes("naval")) return "ocean_coast";
  if (t.includes("medical") || t.includes("heart") || t.includes("surgery") || t.includes("doctor") || t.includes("dna")) return "medical_clinic";
  if (t.includes("computer") || t.includes("alarm") || t.includes("radar") || t.includes("control") || t.includes("telemetry")) return "control_room";
  if (t.includes("cold") || t.includes("ice") || t.includes("arctic") || t.includes("freeze")) return "arctic_tundra";
  if (t.includes("desert") || t.includes("sand") || t.includes("arid") || t.includes("dune")) return "desert_dunes";
  if (t.includes("mine") || t.includes("cavern") || t.includes("coal") || t.includes("cave")) return "underground_mine";
  return "workshop_lab";
}

interface ActiveBeatState {
  readonly beat: AutoStoryProps["beats"][number];
  readonly progress: number;
  readonly mouthOpen: number;
  readonly beatIndex: number;
}

function resolveActiveBeat(props: AutoStoryProps, frame: number): ActiveBeatState {
  const { beats, audioBeats, totalFrames } = props;
  if (audioBeats.length > 0 && beats.length > 0) {
    for (let i = 0; i < audioBeats.length; i++) {
      const ab = audioBeats[i];
      if (!ab) continue;
      if (frame < ab.fromFrame + ab.durationInFrames || i === audioBeats.length - 1) {
        const local = Math.max(0, frame - ab.fromFrame);
        const progress = Math.min(1, local / Math.max(1, ab.durationInFrames - 1));
        const mouthIdx = Math.min(
          Math.max(0, ab.mouthEnvelope.length - 1),
          Math.floor(local)
        );
        const mouthOpen = ab.mouthEnvelope[mouthIdx] ?? 0;
        const beat = beats[Math.min(i, beats.length - 1)] ?? beats[0];
        if (beat) {
          return { beat, progress, mouthOpen, beatIndex: i };
        }
      }
    }
  }

  const count = Math.max(1, beats.length);
  const beatDur = Math.max(1, totalFrames / count);
  const idx = Math.min(count - 1, Math.floor(frame / beatDur));
  const local = frame - idx * beatDur;
  const progress = Math.max(0, Math.min(1, local / Math.max(1, beatDur - 1)));
  return {
    beat: beats[idx]!,
    progress,
    mouthOpen: Math.abs(Math.sin(frame * 0.45)) * 0.75,
    beatIndex: idx,
  };
}

/** Vector Rigged Stick-Figure Character in the dusk-lit What-If genre style */
export const WhatIfCharacterSvg: React.FC<{
  x: number;
  y: number;
  scale: number;
  facing: 1 | -1;
  mouthOpen: number;
  frame: number;
  beatIndex: number;
  progress: number;
  theme?: string;
  role?: AutoCharacterRole | string;
  mood?: AutoCharacterMood | string;
  prop?: AutoCharacterProp | string;
  isSecondary?: boolean;
}> = ({
  x,
  y,
  scale,
  facing,
  mouthOpen,
  frame,
  beatIndex,
  progress,
  theme = "mythology",
  role = "narrator",
  mood = "determined",
  prop = "none",
  isSecondary = false,
}) => {
  const isCuriosity = theme === "curiosity";

  // Breathing & blinking
  const breathe = Math.sin(frame * 0.12 + (isSecondary ? 1.5 : 0)) * 6;
  const blink = (frame + (isSecondary ? 40 : 0)) % 85 >= 80;

  // Joint calculations
  const headY = y - 260 + breathe * 0.4;
  const chestY = y - 160 + breathe * 0.6;
  const hipY = y - 60;

  // Hand / Arm choreography based on role, prop and beats
  let leftArmD = `M ${x - 30 * facing} ${chestY} Q ${x - 70 * facing} ${chestY + 60} ${x - 45 * facing} ${hipY}`;
  let rightArmD = `M ${x + 30 * facing} ${chestY} Q ${x + 80 * facing} ${chestY + 50} ${x + 50 * facing} ${hipY}`;
  let wheelHolding = false;
  let telescope = false;
  let holdingScroll = prop === "scroll";
  let pointing = false;

  if (role === "royal_king") {
    // King commanding / demanding gesture
    const cmd = Math.sin(frame * 0.18) * 12;
    leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 65 * facing} ${hipY}`;
    rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 95 * facing} ${chestY - 40 + cmd} L ${x + 130 * facing} ${chestY - 55 + cmd}`;
  } else if (role === "engineer" || role === "scientist" || prop === "scroll") {
    // Engineer holding technical parchment / blueprints with both hands
    holdingScroll = true;
    leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 45 * facing} ${chestY + 30} L ${x - 20 * facing} ${chestY + 15}`;
    rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 45 * facing} ${chestY + 30} L ${x + 20 * facing} ${chestY + 15}`;
  } else if (isCuriosity) {
    if (beatIndex === 0) {
      telescope = true;
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 55 * facing} ${hipY}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 70 * facing} ${headY + 15} L ${x + 95 * facing} ${headY - 5}`;
    } else if (beatIndex === 1) {
      const gesture = Math.sin(frame * 0.2) * 12;
      leftArmD = `M ${x - 28 * facing} ${chestY} Q ${x - 75 * facing} ${chestY + 20} ${x - 35 * facing} ${chestY + 5 + gesture}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} Q ${x + 75 * facing} ${chestY + 20} ${x + 35 * facing} ${chestY + 5 - gesture}`;
    } else if (beatIndex === 2) {
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 60 * facing} ${hipY}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 55 * facing} ${chestY - 30} L ${x + 20 * facing} ${headY + 30}`;
    } else if (beatIndex === 3) {
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 85 * facing} ${chestY - 70} L ${x - 55 * facing} ${headY - 20}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 85 * facing} ${chestY - 70} L ${x + 55 * facing} ${headY - 20}`;
    } else if (beatIndex === 4) {
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 65 * facing} ${chestY + 50} L ${x - 40 * facing} ${hipY}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 65 * facing} ${chestY + 50} L ${x + 40 * facing} ${hipY}`;
    } else {
      pointing = true;
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 60 * facing} ${hipY}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 35 * facing} ${chestY - 15} L ${x + 10 * facing} ${chestY - 25}`;
    }
  } else {
    // Mythology Yodha
    if (beatIndex === 0) {
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 85 * facing} ${chestY + 50} L ${x - 30 * facing} ${hipY - 10}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 85 * facing} ${chestY + 50} L ${x + 30 * facing} ${hipY - 10}`;
    } else if (beatIndex === 1) {
      const gesture = Math.sin(frame * 0.2) * 15;
      leftArmD = `M ${x - 28 * facing} ${chestY} Q ${x - 65 * facing} ${chestY + 30} ${x - 20 * facing} ${chestY + 10 + gesture}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} Q ${x + 75 * facing} ${chestY + 40} ${x + 40 * facing} ${hipY}`;
    } else if (beatIndex === 2) {
      const chargeOffset = interpolate(progress, [0, 1], [-40, 40]);
      leftArmD = `M ${x - 30 * facing} ${chestY} L ${x - 110 * facing + chargeOffset} ${chestY - 20}`;
      rightArmD = `M ${x + 30 * facing} ${chestY} L ${x + 100 * facing} ${chestY + 60}`;
    } else if (beatIndex === 3) {
      wheelHolding = true;
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 70 * facing} ${chestY - 80} L ${x - 20 * facing} ${headY - 60}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 70 * facing} ${chestY - 80} L ${x + 20 * facing} ${headY - 60}`;
    } else if (beatIndex === 4) {
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 55 * facing} ${chestY + 80} L ${x - 35 * facing} ${hipY + 10}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 55 * facing} ${chestY + 80} L ${x + 35 * facing} ${hipY + 10}`;
    } else {
      pointing = true;
      leftArmD = `M ${x - 28 * facing} ${chestY} L ${x - 60 * facing} ${hipY}`;
      rightArmD = `M ${x + 28 * facing} ${chestY} L ${x + 35 * facing} ${chestY - 15} L ${x + 10 * facing} ${chestY - 25}`;
    }
  }

  const eyeGlintColor = role === "royal_king" ? "#FDE047" : isCuriosity ? "#38BDF8" : "#FEF08A";
  const shoeColor = role === "royal_king" ? "#78350F" : isCuriosity ? "#0284C7" : "#D97706";
  const vestFill = role === "royal_king" ? "#450A0A" : role === "engineer" ? "#0F172A" : isCuriosity ? "#1E293B" : "#2A2438";
  const accentColor = role === "royal_king" ? "#F59E0B" : role === "engineer" ? "#38BDF8" : isCuriosity ? "#38BDF8" : "#F59E0B";

  return (
    <g transform={`translate(${x} ${y}) scale(${scale}) translate(${-x} ${-y})`}>
      {/* Ground Contact Shadow */}
      <ellipse cx={x} cy={y + 10} rx={95} ry={22} fill="rgba(14, 10, 24, 0.65)" />

      {/* Royal Cape (King) */}
      {role === "royal_king" && (
        <path
          d={`M ${x - 25 * facing} ${chestY - 10} Q ${x - 75 * facing} ${chestY + 80} ${x - 90 * facing + Math.sin(frame * 0.15) * 10} ${y + 5} L ${x - 20 * facing} ${y} Z`}
          fill="#991B1B"
          stroke="#7F1D1D"
          strokeWidth={4}
          opacity={0.92}
        />
      )}

      {/* Lifted Chariot Wheel (Mythology Beat 4) */}
      {wheelHolding && (
        <g transform={`translate(${x} ${headY - 120}) rotate(${frame * 2.5})`}>
          <circle cx={0} cy={0} r={75} stroke="#D97706" strokeWidth={12} fill="none" />
          <circle cx={0} cy={0} r={22} fill="#B45309" stroke="#FDE68A" strokeWidth={5} />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => (
            <line
              key={deg}
              x1={0}
              y1={0}
              x2={70 * Math.cos((deg * Math.PI) / 180)}
              y2={70 * Math.sin((deg * Math.PI) / 180)}
              stroke="#F59E0B"
              strokeWidth={6}
            />
          ))}
          <circle cx={0} cy={0} r={95} stroke="rgba(254, 243, 199, 0.4)" strokeWidth={3} strokeDasharray="12 8" />
        </g>
      )}

      {/* Held Scroll / Blueprint (Engineer / Scientist) */}
      {holdingScroll && (
        <g transform={`translate(${x} ${chestY + 25}) rotate(${facing === 1 ? -10 : 10})`}>
          <rect x={-35} y={-45} width={70} height={90} rx={6} fill="#FEF3C7" stroke="#B45309" strokeWidth={4} />
          <line x1={-22} y1={-25} x2={22} y2={-25} stroke="#92400E" strokeWidth={3} />
          <line x1={-22} y1={-10} x2={22} y2={-10} stroke="#92400E" strokeWidth={3} />
          <line x1={-22} y1={5} x2={10} y2={5} stroke="#92400E" strokeWidth={3} />
        </g>
      )}

      {/* Brass Telescope (Explorer) */}
      {telescope && (
        <g transform={`translate(${x + 95 * facing} ${headY - 5}) rotate(${facing === 1 ? -18 : 18})`}>
          <polygon points="0,-10 65,-18 65,18 0,10" fill="#D97706" stroke="#FEF3C7" strokeWidth={2.5} />
          <rect x={65} y={-22} width={14} height={44} rx={3} fill="#B45309" stroke="#FDE68A" strokeWidth={2} />
          <rect x={-35} y={-8} width={35} height={16} rx={2} fill="#92400E" />
          <circle cx={72} cy={0} r={18} fill="rgba(56, 189, 248, 0.5)" />
        </g>
      )}

      {/* Legs */}
      <g stroke="#181324" strokeWidth={18} strokeLinecap="round" strokeLinejoin="round" fill="none">
        <path d={`M ${x - 18} ${hipY} L ${x - 35 * facing} ${hipY + 70} L ${x - 30 * facing} ${y}`} />
        <path d={`M ${x + 18} ${hipY} L ${x + 35 * facing} ${hipY + 70} L ${x + 35 * facing} ${y}`} />
      </g>
      <g stroke="#EFE2CC" strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" fill="none">
        <path d={`M ${x - 18} ${hipY} L ${x - 35 * facing} ${hipY + 70} L ${x - 30 * facing} ${y}`} />
        <path d={`M ${x + 18} ${hipY} L ${x + 35 * facing} ${hipY + 70} L ${x + 35 * facing} ${y}`} />
      </g>

      {/* Shoes */}
      <ellipse cx={x - 30 * facing} cy={y + 2} rx={22} ry={9} fill={shoeColor} stroke="#181324" strokeWidth={4} />
      <ellipse cx={x + 35 * facing} cy={y + 2} rx={22} ry={9} fill={shoeColor} stroke="#181324" strokeWidth={4} />

      {/* Arms (Outer dark stroke) */}
      <g stroke="#181324" strokeWidth={20} strokeLinecap="round" strokeLinejoin="round" fill="none">
        <path d={leftArmD} />
        <path d={rightArmD} />
      </g>
      {/* Arms (Inner lighter stroke) */}
      <g stroke="#EFE2CC" strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" fill="none">
        <path d={leftArmD} />
        <path d={rightArmD} />
      </g>

      {/* Torso / Vest / Hoodie */}
      <g>
        <path
          d={`M ${x - 38} ${chestY - 15} Q ${x} ${chestY - 20} ${x + 38} ${chestY - 15} L ${x + 28} ${hipY + 5} Q ${x} ${hipY + 12} ${x - 28} ${hipY + 5} Z`}
          fill={vestFill}
          stroke="#181324"
          strokeWidth={6}
        />
        {/* Accent Stripe / Sash */}
        <path
          d={`M ${x - 30} ${chestY - 10} L ${x + 22} ${hipY} L ${x + 10} ${hipY + 6} L ${x - 36} ${chestY - 4} Z`}
          fill={accentColor}
        />
        {/* Chest Medallion */}
        <circle cx={x} cy={chestY + 18} r={9} fill={eyeGlintColor} stroke="#181324" strokeWidth={2} />
      </g>

      {/* Head */}
      <g transform={`translate(${x} ${headY})`}>
        <circle cx={0} cy={0} r={46} fill="none" stroke={eyeGlintColor} strokeWidth={8} opacity={0.65} />
        <circle cx={0} cy={0} r={44} fill="#F6EFE3" stroke="#1D2033" strokeWidth={7} />

        {/* Golden Royal Crown (King) */}
        {role === "royal_king" && (
          <g transform="translate(0 -42)">
            <polygon points="-26,0 -15,-26 0,-8 15,-26 26,0" fill="#FACC15" stroke="#B45309" strokeWidth={3.5} />
            <circle cx={-15} cy={-26} r={3.5} fill="#EF4444" />
            <circle cx={0} cy={-8} r={3.5} fill="#3B82F6" />
            <circle cx={15} cy={-26} r={3.5} fill="#EF4444" />
          </g>
        )}

        {/* Engineer / Scientist Glasses */}
        {role === "engineer" && (
          <g>
            <circle cx={-12 * facing} cy={-4} r={9} fill="none" stroke="#38BDF8" strokeWidth={3} />
            <circle cx={14 * facing} cy={-4} r={9} fill="none" stroke="#38BDF8" strokeWidth={3} />
            <line x1={-3 * facing} y1={-4} x2={5 * facing} y2={-4} stroke="#38BDF8" strokeWidth={3} />
          </g>
        )}

        {/* Eyes & Eyebrows */}
        {blink ? (
          <line x1={-16 * facing} y1={-4} x2={16 * facing} y2={-4} stroke="#1D2033" strokeWidth={5} strokeLinecap="round" />
        ) : (
          <g>
            <circle cx={-12 * facing} cy={-4} r={6.5} fill="#1D2033" />
            <circle cx={14 * facing} cy={-4} r={6.5} fill="#1D2033" />
            <circle cx={-10 * facing} cy={-6} r={2.5} fill={eyeGlintColor} />
            <circle cx={16 * facing} cy={-6} r={2.5} fill={eyeGlintColor} />

            {/* Mood Eyebrows */}
            {mood === "worried" ? (
              // Worried eyebrows (inner edges up)
              <>
                <line x1={-22 * facing} y1={-10} x2={-4 * facing} y2={-16} stroke="#1D2033" strokeWidth={4} strokeLinecap="round" />
                <line x1={4 * facing} y1={-16} x2={22 * facing} y2={-10} stroke="#1D2033" strokeWidth={4} strokeLinecap="round" />
              </>
            ) : (
              // Determined / commanding eyebrows
              <>
                <line x1={-22 * facing} y1={-16} x2={-4 * facing} y2={-10} stroke="#1D2033" strokeWidth={4} strokeLinecap="round" />
                <line x1={4 * facing} y1={-10} x2={22 * facing} y2={-16} stroke="#1D2033" strokeWidth={4} strokeLinecap="round" />
              </>
            )}
          </g>
        )}

        {/* Synchronized Mouth Flap */}
        {mouthOpen > 0.08 ? (
          <ellipse
            cx={2 * facing}
            cy={18}
            rx={9 * (0.8 + mouthOpen * 0.4)}
            ry={5 + mouthOpen * 14}
            fill="#881337"
            stroke="#1D2033"
            strokeWidth={3.5}
          />
        ) : (
          <path
            d={`M ${-10 * facing} 18 Q ${2 * facing} 21 ${12 * facing} 18`}
            fill="none"
            stroke="#1D2033"
            strokeWidth={4.5}
            strokeLinecap="round"
          />
        )}
      </g>

      {/* Pointing Finger Glow */}
      {pointing && (
        <circle cx={x + 10 * facing} cy={chestY - 25} r={16} fill={isCuriosity ? "rgba(56, 189, 248, 0.7)" : "rgba(253, 230, 138, 0.7)"} />
      )}
    </g>
  );
};

export const WhatIfAnimationCanvas: React.FC<{
  readonly storyProps: AutoStoryProps;
  readonly overrideFrame?: number;
}> = ({ storyProps, overrideFrame }) => {
  const realFrame = useCurrentFrame();
  const frame = overrideFrame ?? realFrame;
  const { width, height } = useVideoConfig();

  const active = resolveActiveBeat(storyProps, frame);
  const { beatIndex, progress, mouthOpen } = active;
  const isCuriosity = storyProps.theme === "curiosity";

  // Camera Shake on heavy SFX or impact beats (Beat 4)
  const isImpact = beatIndex === 3;
  const shakeX = isImpact ? Math.sin(frame * 2.8) * 14 * Math.max(0, 1 - progress * 1.5) : 0;
  const shakeY = isImpact ? Math.cos(frame * 3.4) * 10 * Math.max(0, 1 - progress * 1.5) : 0;

  // Camera Zoom per beat
  const zoom = interpolate(progress, [0, 1], [1, beatIndex === 5 ? 1.25 : 1.08]);

  // Characters from current active beat
  const beatCharacters = active.beat.characters ?? [];
  const hasMultipleCharacters = beatCharacters.length > 1;

  return (
    <div
      style={{
        width,
        height,
        position: "relative",
        overflow: "hidden",
        backgroundColor: isCuriosity ? "#030712" : "#0D0A1A",
      }}
    >
      <svg
        width={width}
        height={height}
        viewBox="0 0 1080 1920"
        style={{
          width: "100%",
          height: "100%",
          transform: `translate(${shakeX}px, ${shakeY}px) scale(${zoom})`,
          transformOrigin: "540px 1150px",
        }}
      >
        <defs>
          <radialGradient id="vignette" cx="50%" cy="50%" r="70%">
            <stop offset="60%" stopColor="transparent" />
            <stop offset="100%" stopColor="rgba(8, 4, 18, 0.72)" />
          </radialGradient>

          <linearGradient id="hybridLowerShadow" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="rgba(10, 6, 20, 0)" />
            <stop offset="38%" stopColor="rgba(10, 6, 20, 0.18)" />
            <stop offset="68%" stopColor="rgba(10, 6, 20, 0.62)" />
            <stop offset="100%" stopColor="rgba(10, 6, 20, 0.92)" />
          </linearGradient>
        </defs>

        {/* 1. Background Layer: AI Scene Image (Option 1 Hybrid) OR Procedural Vector Environment */}
        {active.beat.backgroundImage ? (
          <g>
            {/* Cinematic Ken Burns zoom & drift */}
            <image
              href={staticFile(active.beat.backgroundImage)}
              x={-60 + Math.sin(progress * Math.PI) * 24}
              y={-90 + progress * -35}
              width={1200}
              height={2100}
              preserveAspectRatio="xMidYMid slice"
              style={{
                filter: "brightness(0.96) contrast(1.05)",
              }}
            />
            {/* Lower-third vignette for sharp character & caption contrast */}
            <rect
              x={0}
              y={0}
              width={1080}
              height={1920}
              fill="url(#hybridLowerShadow)"
              pointerEvents="none"
            />
          </g>
        ) : (
          <VectorEnvironmentSvg
            environment={active.beat.environment ?? (isCuriosity ? inferDefaultCuriosityEnv(storyProps.topicTitle) : "myth_battlefield")}
            skyMood={active.beat.skyMood ?? (isCuriosity ? "daylight" : "dusk_crimson")}
            theme={storyProps.theme}
            beatIndex={beatIndex}
            frame={frame}
            progress={progress}
            props={active.beat.props}
            topicTitle={storyProps.topicTitle}
            hasMultipleCharacters={hasMultipleCharacters}
          />
        )}

        {/* 4. Multi-Character & Hero Rendering */}
        {storyProps.characterModel === "enhanced" ? (
          hasMultipleCharacters ? (
            <g>
              {beatCharacters.map((c, i) => {
                const charX = 540 + (c.x ?? 0) * 360;
                const groundBaseline = 1480;
                const isFloating =
                  (c as any)?.floating === true ||
                  c?.motion === "float" ||
                  (c?.y !== undefined && c.y <= -0.35);
                const hopOffset = c?.motion === "hop" ? -Math.abs(Math.sin(frame * 0.25)) * 18 : 0;
                const walkOffset = c?.motion === "walk" ? Math.sin(frame * 0.2) * 5 : 0;
                const charY = isFloating
                  ? groundBaseline + (c?.y ?? -0.6) * 320 + Math.sin(frame * 0.08) * 14
                  : groundBaseline + hopOffset + walkOffset;
                const charFacing = c.facing ?? (c.x > 0 ? -1 : 1);
                const charMouth = c.speaking !== false ? mouthOpen : 0;
                const charScale = (c.scale ?? 1.0) * 1.1;

                return (
                  <EnhancedCharacterSvg
                    key={c.id || i}
                    x={charX}
                    y={charY}
                    scale={charScale}
                    facing={charFacing}
                    mouthOpen={charMouth}
                    frame={frame}
                    theme={storyProps.theme}
                    role={c.role}
                    mood={c.mood}
                    prop={c.prop}
                    isSecondary={i > 0}
                    beatIndex={beatIndex}
                    progress={progress}
                  />
                );
              })}
            </g>
          ) : (
            (() => {
              const hero = beatCharacters[0];
              const groundBaseline = 1480;
              const isFloating =
                (hero as any)?.floating === true ||
                hero?.motion === "float" ||
                (hero?.y !== undefined && hero.y <= -0.35);
              const hopOffset = hero?.motion === "hop" ? -Math.abs(Math.sin(frame * 0.25)) * 18 : 0;
              const walkOffset = hero?.motion === "walk" ? Math.sin(frame * 0.2) * 5 : 0;
              const charY = isFloating
                ? groundBaseline + (hero?.y ?? -0.6) * 320 + Math.sin(frame * 0.08) * 14
                : groundBaseline + hopOffset + walkOffset;

              return (
                <EnhancedCharacterSvg
                  x={540 + (hero?.x ?? 0) * 360}
                  y={charY}
                  scale={(hero?.scale ?? 1.15) * 1.1}
                  facing={hero?.facing ?? 1}
                  mouthOpen={mouthOpen}
                  frame={frame}
                  theme={storyProps.theme}
                  role={hero?.role ?? (isCuriosity ? "scientist" : "warrior_prince")}
                  mood={hero?.mood ?? "determined"}
                  prop={hero?.prop ?? "none"}
                  beatIndex={beatIndex}
                  progress={progress}
                />
              );
            })()
          )
        ) : hasMultipleCharacters ? (
          // Two-shot or group dialog: Render each character specified in script
          <g>
            {beatCharacters.map((c, i) => {
              const charX = 540 + (c.x ?? 0) * 360;
              const groundBaseline = 1480;
              const isFloating =
                (c as any)?.floating === true ||
                c?.motion === "float" ||
                (c?.y !== undefined && c.y <= -0.35);
              const hopOffset = c?.motion === "hop" ? -Math.abs(Math.sin(frame * 0.25)) * 18 : 0;
              const walkOffset = c?.motion === "walk" ? Math.sin(frame * 0.2) * 5 : 0;
              const charY = isFloating
                ? groundBaseline + (c?.y ?? -0.6) * 320 + Math.sin(frame * 0.08) * 14
                : groundBaseline + hopOffset + walkOffset;
              const charFacing = c.facing ?? (c.x > 0 ? -1 : 1);
              const charMouth = c.speaking !== false ? mouthOpen : 0;
              const charScale = (c.scale ?? 1.0) * 1.1;

              return (
                <WhatIfCharacterSvg
                  key={c.id || i}
                  x={charX}
                  y={charY}
                  scale={charScale}
                  facing={charFacing}
                  mouthOpen={charMouth}
                  frame={frame}
                  beatIndex={beatIndex}
                  progress={progress}
                  theme={storyProps.theme}
                  role={c.role}
                  mood={c.mood}
                  prop={c.prop}
                  isSecondary={i > 0}
                />
              );
            })}
          </g>
        ) : (
          // Single Hero default
          (() => {
            const hero = beatCharacters[0];
            const groundBaseline = 1480;
            const isFloating =
              (hero as any)?.floating === true ||
              hero?.motion === "float" ||
              (hero?.y !== undefined && hero.y <= -0.35);
            const hopOffset = hero?.motion === "hop" ? -Math.abs(Math.sin(frame * 0.25)) * 18 : 0;
            const walkOffset = hero?.motion === "walk" ? Math.sin(frame * 0.2) * 5 : 0;
            const charY = isFloating
              ? groundBaseline + (hero?.y ?? -0.6) * 320 + Math.sin(frame * 0.08) * 14
              : groundBaseline + hopOffset + walkOffset;

            return (
              <WhatIfCharacterSvg
                x={540 + (hero?.x ?? 0) * 360}
                y={charY}
                scale={(hero?.scale ?? 1.15) * 1.1}
                facing={hero?.facing ?? 1}
                mouthOpen={mouthOpen}
                frame={frame}
                beatIndex={beatIndex}
                progress={progress}
                theme={storyProps.theme}
                role={hero?.role ?? "narrator"}
                mood={hero?.mood ?? "determined"}
                prop={hero?.prop ?? "none"}
              />
            );
          })()
        )}

        {/* 5. Floating Dust & Sparkles */}
        {[
          { x: 180, s: 0.8 },
          { x: 380, s: 1.1 },
          { x: 590, s: 0.9 },
          { x: 780, s: 1.2 },
          { x: 920, s: 0.7 },
        ].map((pt, idx) => {
          const dy = (frame * (1.2 + idx * 0.4) + idx * 240) % 1500;
          return (
            <circle
              key={idx}
              cx={pt.x + Math.sin(frame * 0.08 + idx) * 20}
              cy={1650 - dy}
              r={3.5 * pt.s}
              fill={isCuriosity ? "#BAE6FD" : "#FEF08A"}
              opacity={0.55}
            />
          );
        })}

        {/* 6. Soft Cinematic Vignette */}
        <rect x={0} y={0} width={1080} height={1920} fill="url(#vignette)" pointerEvents="none" />
      </svg>
    </div>
  );
};
