import type React from "react";
import { interpolate } from "remotion";
import {
  type AutoEnvironmentType,
  type AutoSkyMood,
  type AutoChannelTheme,
  type AutoBeatProp,
} from "./types";

export interface VectorEnvironmentProps {
  environment: AutoEnvironmentType | string;
  skyMood: AutoSkyMood | string;
  theme: AutoChannelTheme | string;
  beatIndex: number;
  frame: number;
  progress: number;
  props?: AutoBeatProp[];
  topicTitle?: string;
  hasMultipleCharacters?: boolean;
}

export const VectorEnvironmentSvg: React.FC<VectorEnvironmentProps> = ({
  environment,
  skyMood,
  theme,
  beatIndex,
  frame,
  progress,
  props = [],
  topicTitle = "",
  hasMultipleCharacters = false,
}) => {
  const titleLower = topicTitle.toLowerCase();

  // Determine if scene is indoors
  const isIndoor =
    environment === "myth_palace" ||
    environment === "royal_hall" ||
    environment === "workshop_lab" ||
    environment === "science_lab" ||
    environment === "medical_clinic" ||
    environment === "control_room" ||
    environment === "underground_mine" ||
    environment === "airport_hangar";

  // Check specific content triggers
  const hasChariot = props.some((p) => p.kind === "chariot");
  const hasYagna = props.some((p) => p.kind === "yagna_fire_altar");
  const hasChakra = props.some((p) => p.kind === "divine_chakra");
  const hasShip =
    props.some((p) => p.kind === "warship_galleon" || p.kind === "modern_ship") ||
    titleLower.includes("vasa") ||
    titleLower.includes("warship") ||
    titleLower.includes("galleon") ||
    titleLower.includes("titanic");
  const hasBridge =
    props.some((p) => p.kind === "arch_bridge") ||
    titleLower.includes("bridge") ||
    titleLower.includes("gorge");
  const hasTrain =
    props.some((p) => p.kind === "steam_locomotive") ||
    titleLower.includes("train") ||
    titleLower.includes("railroad") ||
    titleLower.includes("locomotive") ||
    titleLower.includes("track") ||
    titleLower.includes("rail");
  const hasPlane =
    titleLower.includes("plane") ||
    titleLower.includes("aircraft") ||
    titleLower.includes("flight") ||
    titleLower.includes("aviation") ||
    titleLower.includes("runway");
  const hasRocket =
    props.some((p) => p.kind === "rocket" || p.kind === "earth_globe") ||
    titleLower.includes("rocket") ||
    titleLower.includes("apollo") ||
    titleLower.includes("saturn") ||
    titleLower.includes("spacecraft") ||
    titleLower.includes("orbit");
  const isTeslaScience =
    environment === "colorado_springs" ||
    titleLower.includes("tesla") ||
    titleLower.includes("lightning") ||
    titleLower.includes("wireless");

  return (
    <g id="vector-environment-layer">
      <defs>
        {/* Sky Mood Gradients */}
        <linearGradient id="skyDaylight" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0284C7" />
          <stop offset="40%" stopColor="#38BDF8" />
          <stop offset="80%" stopColor="#BAE6FD" />
          <stop offset="100%" stopColor="#E0F2FE" />
        </linearGradient>

        <linearGradient id="skySunset" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#3B0764" />
          <stop offset="35%" stopColor="#701A75" />
          <stop offset="65%" stopColor="#C2410C" />
          <stop offset="85%" stopColor="#F97316" />
          <stop offset="100%" stopColor="#FBBF24" />
        </linearGradient>

        <linearGradient id="skyDuskCrimson" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1E1035" />
          <stop offset="40%" stopColor="#4A044E" />
          <stop offset="70%" stopColor="#991B1B" />
          <stop offset="90%" stopColor="#DC2626" />
          <stop offset="100%" stopColor="#F59E0B" />
        </linearGradient>

        <linearGradient id="skyNightCosmos" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#030712" />
          <stop offset="35%" stopColor="#0B0F19" />
          <stop offset="70%" stopColor="#1E1B4B" />
          <stop offset="100%" stopColor="#0F172A" />
        </linearGradient>

        <linearGradient id="skyGoldenDivine" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#2E1065" />
          <stop offset="35%" stopColor="#581C87" />
          <stop offset="65%" stopColor="#9A3412" />
          <stop offset="85%" stopColor="#D97706" />
          <stop offset="100%" stopColor="#FEF08A" />
        </linearGradient>

        <linearGradient id="skyStorm" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0B0F17" />
          <stop offset="40%" stopColor="#1E293B" />
          <stop offset="75%" stopColor="#334155" />
          <stop offset="100%" stopColor="#475569" />
        </linearGradient>

        {/* Ambient Sun & Glow */}
        <radialGradient id="envSunGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFFBEB" stopOpacity="1" />
          <stop offset="40%" stopColor="#FDE68A" stopOpacity="0.8" />
          <stop offset="75%" stopColor="#F59E0B" stopOpacity="0.25" />
          <stop offset="100%" stopColor="#EA580C" stopOpacity="0" />
        </radialGradient>

        {/* Floor & Ground Gradients */}
        <linearGradient id="palaceFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#27272A" />
          <stop offset="25%" stopColor="#18181B" />
          <stop offset="100%" stopColor="#09090B" />
        </linearGradient>

        <linearGradient id="forestFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#064E3B" />
          <stop offset="30%" stopColor="#065F46" />
          <stop offset="70%" stopColor="#022C22" />
          <stop offset="100%" stopColor="#011612" />
        </linearGradient>

        <linearGradient id="battlefieldFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#451A03" />
          <stop offset="30%" stopColor="#292524" />
          <stop offset="70%" stopColor="#1C1917" />
          <stop offset="100%" stopColor="#0C0A09" />
        </linearGradient>

        <linearGradient id="slateFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#334155" />
          <stop offset="40%" stopColor="#1E293B" />
          <stop offset="100%" stopColor="#0F172A" />
        </linearGradient>

        <linearGradient id="railroadGravel" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#475569" />
          <stop offset="20%" stopColor="#334155" />
          <stop offset="70%" stopColor="#1E293B" />
          <stop offset="100%" stopColor="#0F172A" />
        </linearGradient>

        <linearGradient id="asphaltFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#27272A" />
          <stop offset="40%" stopColor="#18181B" />
          <stop offset="100%" stopColor="#09090B" />
        </linearGradient>

        <linearGradient id="industrialFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#3F3F46" />
          <stop offset="30%" stopColor="#27272A" />
          <stop offset="100%" stopColor="#18181B" />
        </linearGradient>

        <linearGradient id="arcticIceFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#E0F2FE" />
          <stop offset="25%" stopColor="#BAE6FD" />
          <stop offset="60%" stopColor="#0284C7" />
          <stop offset="100%" stopColor="#075985" />
        </linearGradient>

        <linearGradient id="desertSandFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#F59E0B" />
          <stop offset="35%" stopColor="#D97706" />
          <stop offset="70%" stopColor="#B45309" />
          <stop offset="100%" stopColor="#78350F" />
        </linearGradient>

        <linearGradient id="clinicFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#E2E8F0" />
          <stop offset="40%" stopColor="#CBD5E1" />
          <stop offset="100%" stopColor="#94A3B8" />
        </linearGradient>

        <linearGradient id="controlRoomFloor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1E1B4B" />
          <stop offset="35%" stopColor="#0F172A" />
          <stop offset="100%" stopColor="#020617" />
        </linearGradient>

        <linearGradient id="auroraBorealis" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#10B981" stopOpacity="0" />
          <stop offset="30%" stopColor="#34D399" stopOpacity="0.45" />
          <stop offset="60%" stopColor="#38BDF8" stopOpacity="0.5" />
          <stop offset="85%" stopColor="#A855F7" stopOpacity="0.35" />
          <stop offset="100%" stopColor="#6366F1" stopOpacity="0" />
        </linearGradient>

        <radialGradient id="lanternGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FEF08A" stopOpacity="0.95" />
          <stop offset="35%" stopColor="#F59E0B" stopOpacity="0.6" />
          <stop offset="70%" stopColor="#B45309" stopOpacity="0.2" />
          <stop offset="100%" stopColor="transparent" stopOpacity="0" />
        </radialGradient>

        <radialGradient id="electricGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFFFFF" stopOpacity="1" />
          <stop offset="35%" stopColor="#C084FC" stopOpacity="0.85" />
          <stop offset="70%" stopColor="#6366F1" stopOpacity="0.4" />
          <stop offset="100%" stopColor="#312E81" stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* 1. SKY / ENCLOSED WALL BACKGROUND */}
      {isIndoor ? (
        <rect
          x={0}
          y={0}
          width={1080}
          height={1920}
          fill={
            environment === "myth_palace" || environment === "royal_hall"
              ? "#1A0F2E"
              : environment === "medical_clinic"
              ? "#0F172A"
              : environment === "control_room"
              ? "#0B0F19"
              : environment === "underground_mine"
              ? "#0C0A09"
              : environment === "airport_hangar"
              ? "#111827"
              : "#0F172A"
          }
        />
      ) : (
        <rect
          x={0}
          y={0}
          width={1080}
          height={1920}
          fill={
            skyMood === "daylight"
              ? "url(#skyDaylight)"
              : skyMood === "night_cosmos"
              ? "url(#skyNightCosmos)"
              : skyMood === "golden_divine"
              ? "url(#skyGoldenDivine)"
              : skyMood === "storm"
              ? "url(#skyStorm)"
              : skyMood === "dusk_crimson"
              ? "url(#skyDuskCrimson)"
              : "url(#skySunset)"
          }
        />
      )}

      {/* 2. CELESTIAL ELEMENTS (Sun / Moon - Outdoor only) */}
      {!isIndoor && environment !== "space_cosmos" && environment !== "deep_ocean_abyss" && (
        <g id="celestial-layer">
          {(skyMood === "sunset" || skyMood === "golden_divine" || skyMood === "daylight") && (
            <g
              transform={
                skyMood === "daylight"
                  ? "translate(780 420)"
                  : "translate(540 1140)"
              }
            >
              <circle cx={0} cy={0} r={skyMood === "daylight" ? 140 : 190} fill="url(#envSunGlow)" />
              <circle
                cx={0}
                cy={0}
                r={skyMood === "daylight" ? 55 : 75}
                fill="#FFFBEB"
                stroke={skyMood === "daylight" ? "#FACC15" : "#F59E0B"}
                strokeWidth={5}
              />
            </g>
          )}

          {(skyMood === "night_cosmos" || isTeslaScience) && (
            <g id="night-stars-moon">
              {[
                [140, 160, 2.5], [260, 240, 2], [390, 150, 3], [520, 280, 1.8],
                [670, 190, 2.5], [780, 310, 2.2], [910, 180, 3.2], [990, 290, 2],
                [180, 390, 2.2], [340, 480, 2.8], [490, 420, 1.9], [640, 510, 2.4],
                [820, 440, 2.6], [930, 560, 2], [160, 680, 2.2], [320, 720, 1.8]
              ].map(([sx, sy, sr], idx) => (
                <circle
                  key={idx}
                  cx={sx}
                  cy={sy}
                  r={sr}
                  fill="#FFFFFF"
                  opacity={0.4 + Math.sin(frame * 0.12 + idx) * 0.4}
                />
              ))}
              <g transform="translate(860 260)">
                <circle cx="0" cy="0" r={44} fill="#FEF3C7" />
                <circle cx="-14" cy="-8" r="40" fill="#0B0F19" />
              </g>
            </g>
          )}
        </g>
      )}

      {/* 3. ENVIRONMENT SPECIFIC SCENERY & MIDGROUND */}

      {/* SCENE A: MYTHOLOGY PALACE / ROYAL HALL */}
      {(environment === "myth_palace" || environment === "royal_hall") && (
        <g id="env-palace">
          <rect x={180} y={420} width={720} height={1060} fill="#23133D" stroke="#D97706" strokeWidth={3} rx={16} />
          <path d="M 280 1480 L 280 820 Q 540 620 800 820 L 800 1480 Z" fill="#140A28" stroke="#F59E0B" strokeWidth={4} />
          <circle cx={540} cy={950} r={110} fill="rgba(245, 158, 11, 0.25)" />
          <g id="left-column">
            <rect x={80} y={320} width={90} height={1160} fill="#FDF4E3" stroke="#B45309" strokeWidth={4} />
            <line x1={125} y1={320} x2={125} y2={1480} stroke="#D97706" strokeWidth={2.5} />
            <polygon points="60,320 190,320 170,360 80,360" fill="#F59E0B" stroke="#B45309" strokeWidth={3} />
            <rect x={65} y={1440} width={120} height={40} fill="#D97706" rx={4} />
          </g>
          <g id="right-column">
            <rect x={910} y={320} width={90} height={1160} fill="#FDF4E3" stroke="#B45309" strokeWidth={4} />
            <line x1={955} y1={320} x2={955} y2={1480} stroke="#D97706" strokeWidth={2.5} />
            <polygon points="890,320 1020,320 1000,360 910,360" fill="#F59E0B" stroke="#B45309" strokeWidth={3} />
            <rect x={895} y={1440} width={120} height={40} fill="#D97706" rx={4} />
          </g>
          <path d="M 0 320 Q 240 480 280 720 L 280 320 Z" fill="#7F1D1D" stroke="#991B1B" strokeWidth={3} />
          <path d="M 1080 320 Q 840 480 800 720 L 800 320 Z" fill="#7F1D1D" stroke="#991B1B" strokeWidth={3} />
          <rect x={0} y={1480} width={1080} height={440} fill="url(#palaceFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#D97706" strokeWidth={5} />
        </g>
      )}

      {/* SCENE B: MYTHOLOGY SACRED FOREST */}
      {environment === "myth_forest" && (
        <g id="env-forest">
          <path d="M 0 1280 Q 200 1140 420 1200 Q 640 1120 860 1180 Q 980 1100 1080 1160 L 1080 1480 L 0 1480 Z" fill="#064E3B" opacity={0.65} />
          <path d="M 0 1360 Q 240 1260 520 1310 Q 780 1240 1080 1290 L 1080 1480 L 0 1480 Z" fill="#065F46" opacity={0.8} />
          <g transform="translate(0 750)">
            <path d="M -40 730 Q 80 500 50 200 Q 20 -50 0 -250 L 140 -250 Q 180 50 140 380 Q 180 600 240 730 Z" fill="#29180C" stroke="#1C1008" strokeWidth={5} />
            <circle cx={140} cy={-120} r={280} fill="#022C22" opacity={0.92} />
          </g>
          <rect x={0} y={1480} width={1080} height={440} fill="url(#forestFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#052E16" strokeWidth={5} />
        </g>
      )}

      {/* SCENE C: MYTHOLOGY BATTLEFIELD (KURUKSHETRA) */}
      {environment === "myth_battlefield" && (
        <g id="env-battlefield">
          <path d="M 0 1260 Q 240 1190 480 1240 Q 780 1180 1080 1250 L 1080 1480 L 0 1480 Z" fill="#1E1730" />
          <path d="M 0 1340 Q 320 1280 640 1320 Q 920 1270 1080 1330 L 1080 1480 L 0 1480 Z" fill="#171126" />
          {hasChakra && (
            <g transform={`translate(540 850) rotate(${frame * 1.8})`}>
              <circle cx={0} cy={0} r={280} stroke="#FDE68A" strokeWidth={6} strokeDasharray="30 18" fill="none" />
              <circle cx={0} cy={0} r={220} stroke="#F59E0B" strokeWidth={5} strokeDasharray="22 14" fill="none" />
            </g>
          )}
          {hasChariot && (
            <g transform="translate(860 1360) scale(0.7)">
              <circle cx={0} cy={0} r={55} stroke="#D97706" strokeWidth={10} fill="none" />
              <polygon points="-70,-60 50,-60 40,0 -60,0" fill="#292524" stroke="#D97706" strokeWidth={5} />
            </g>
          )}
          {hasYagna && (
            <g transform="translate(760 1380)">
              <polygon points="-80,0 80,0 60,50 -60,50" fill="#292524" stroke="#78716C" strokeWidth={4} />
              <path d={`M -35 -25 Q 0 ${-85 - Math.sin(frame * 0.6) * 20} 0 ${-110 - Math.cos(frame * 0.5) * 25} Q 15 -70 35 -25 Z`} fill="#F97316" opacity={0.85} />
            </g>
          )}
          <rect x={0} y={1480} width={1080} height={440} fill="url(#battlefieldFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#292524" strokeWidth={5} />
        </g>
      )}

      {/* SCENE D: COLORADO SPRINGS (TESLA WIRELESS) */}
      {(environment === "colorado_springs" || (isTeslaScience && environment !== "science_lab")) && (
        <g id="env-colorado-springs">
          <g transform="translate(820 1340)">
            <polygon points="-110,0 110,0 75,-160 -75,-160" fill="#1E293B" stroke="#475569" strokeWidth={4} />
            <line x1="0" y1="-210" x2="0" y2="-720" stroke="#E2E8F0" strokeWidth={8} strokeLinecap="round" />
            <g transform="translate(0 -720)">
              <circle cx="0" cy="0" r="95" fill="url(#electricGlow)" />
              <circle cx="0" cy="0" r="42" fill="#F59E0B" stroke="#D97706" strokeWidth={4} />
            </g>
          </g>
          {(beatIndex === 1 || beatIndex === 2 || beatIndex === 3) && (
            <path
              d={`M 820 620 L 730 710 L 760 750 L 640 860 L 680 900 L ${540 + Math.sin(frame * 0.8) * 30} 1040`}
              stroke="#FFFFFF"
              strokeWidth={7}
              fill="none"
              style={{ filter: "drop-shadow(0px 0px 14px #C084FC)" }}
            />
          )}
          <rect x={0} y={1480} width={1080} height={440} fill="#0F172A" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#1E293B" strokeWidth={5} />
        </g>
      )}

      {/* SCENE E: WORKSHOP LAB / SCIENCE LAB (DYNAMIC DOMAIN-TAILORED CHALKBOARD) */}
      {(environment === "workshop_lab" || environment === "science_lab") && (
        <g id="env-workshop-lab">
          <rect x={120} y={380} width={840} height={1100} fill="#1E293B" stroke="#334155" strokeWidth={3} rx={10} />
          {/* Main Large Chalkboard */}
          <rect x={180} y={460} width={720} height={530} fill="#064E3B" stroke="#78350F" strokeWidth={10} rx={6} />
          
          {/* Dynamic Formulas & Diagrams based on topic domain */}
          {hasTrain || hasBridge || titleLower.includes("structural") || titleLower.includes("steel") ? (
            <g id="chalk-structural">
              <text x={220} y={530} fill="#FFFFFF" fontSize="32" fontFamily="monospace" opacity={0.9}>
                {"σ = E · ε (Stress-Strain)"}
              </text>
              <text x={220} y={580} fill="#FEF08A" fontSize="28" fontFamily="monospace" opacity={0.88}>
                {"F_shear = V·Q / (I·t)"}
              </text>
              <text x={220} y={630} fill="#BAE6FD" fontSize="26" fontFamily="monospace" opacity={0.85}>
                {"I = b·h³ / 12 (Bending Moment)"}
              </text>
              {/* Truss triangle sketch */}
              <polygon points="720,530 840,650 600,650" stroke="#FDE047" strokeWidth={3} fill="none" opacity={0.8} />
              <line x1="720" y1="530" x2="720" y2="650" stroke="#FDE047" strokeWidth={2} opacity={0.8} />
            </g>
          ) : hasPlane || titleLower.includes("aero") || titleLower.includes("flutter") || titleLower.includes("wind") ? (
            <g id="chalk-aero">
              <text x={220} y={530} fill="#FFFFFF" fontSize="32" fontFamily="monospace" opacity={0.9}>
                {"P + ½ρv² = const (Bernoulli)"}
              </text>
              <text x={220} y={580} fill="#FEF08A" fontSize="28" fontFamily="monospace" opacity={0.88}>
                {"Lift = ½ · C_L · ρ · v² · S"}
              </text>
              <text x={220} y={630} fill="#BAE6FD" fontSize="26" fontFamily="monospace" opacity={0.85}>
                {"St = f·d / v (Vortex Shedding)"}
              </text>
              {/* Airfoil curve sketch */}
              <path d="M 620 620 Q 720 540 840 610 Q 720 640 620 620 Z" stroke="#38BDF8" strokeWidth={3} fill="none" opacity={0.85} />
            </g>
          ) : titleLower.includes("atom") || titleLower.includes("nuclear") || titleLower.includes("core") ? (
            <g id="chalk-nuclear">
              <text x={220} y={530} fill="#FFFFFF" fontSize="32" fontFamily="monospace" opacity={0.9}>
                {"E = m · c²"}
              </text>
              <text x={220} y={580} fill="#FEF08A" fontSize="28" fontFamily="monospace" opacity={0.88}>
                {"k_eff = 1.0 (Critical Mass)"}
              </text>
              <text x={220} y={630} fill="#BAE6FD" fontSize="26" fontFamily="monospace" opacity={0.85}>
                {"Φ(r) = S / (4πDr) · e^(-r/L)"}
              </text>
              {/* Atomic orbits sketch */}
              <circle cx={740} cy={600} r={48} stroke="#C084FC" strokeWidth={2.5} fill="none" opacity={0.8} />
              <ellipse cx={740} cy={600} rx={60} ry={22} stroke="#38BDF8" strokeWidth={2} fill="none" opacity={0.7} />
              <circle cx={740} cy={600} r={8} fill="#FACC15" />
            </g>
          ) : titleLower.includes("heat") || titleLower.includes("steam") || titleLower.includes("thermo") || titleLower.includes("boiler") ? (
            <g id="chalk-thermo">
              <text x={220} y={530} fill="#FFFFFF" fontSize="32" fontFamily="monospace" opacity={0.9}>
                {"P · V = n · R · T"}
              </text>
              <text x={220} y={580} fill="#FEF08A" fontSize="28" fontFamily="monospace" opacity={0.88}>
                {"ΔU = Q - W (1st Law)"}
              </text>
              <text x={220} y={630} fill="#BAE6FD" fontSize="26" fontFamily="monospace" opacity={0.85}>
                {"η = 1 - T_cold / T_hot"}
              </text>
              {/* PV indicator diagram */}
              <path d="M 640 560 Q 720 570 820 640" stroke="#F97316" strokeWidth={3} fill="none" opacity={0.85} />
            </g>
          ) : (
            <g id="chalk-general">
              <text x={220} y={530} fill="#FFFFFF" fontSize="32" fontFamily="monospace" opacity={0.9}>
                {"W = F · d (Work Done)"}
              </text>
              <text x={220} y={580} fill="#FEF08A" fontSize="28" fontFamily="monospace" opacity={0.88}>
                {"F = m · a (Newton 2nd Law)"}
              </text>
              <text x={220} y={630} fill="#BAE6FD" fontSize="26" fontFamily="monospace" opacity={0.85}>
                {"τ = r × F (Torque & Leverage)"}
              </text>
              <circle cx={760} cy={600} r={52} stroke="#FFFFFF" strokeWidth={3} strokeDasharray="12 8" fill="none" opacity={0.7} />
              <circle cx={760} cy={600} r={20} stroke="#FFFFFF" strokeWidth={2} fill="none" opacity={0.7} />
            </g>
          )}

          {/* Laboratory Shelf with Flasks */}
          <g transform="translate(180 1050)">
            <rect x={0} y={0} width={720} height={18} fill="#78350F" />
            <path d="M 80 0 L 100 -50 L 110 -50 L 130 0 Z" fill="rgba(56, 189, 248, 0.6)" stroke="#0284C7" strokeWidth={2} />
            <path d="M 220 0 L 245 -65 L 255 -65 L 280 0 Z" fill="rgba(245, 158, 11, 0.6)" stroke="#D97706" strokeWidth={2} />
            <path d="M 520 0 L 540 -45 L 550 -45 L 570 0 Z" fill="rgba(168, 85, 247, 0.6)" stroke="#9333EA" strokeWidth={2} />
          </g>

          <rect x={80} y={1360} width={920} height={120} fill="#334155" stroke="#475569" strokeWidth={4} />
          <rect x={0} y={1480} width={1080} height={440} fill="url(#slateFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#64748B" strokeWidth={5} />
        </g>
      )}

      {/* SCENE F: CANYON GORGE (ENGINEERING BRIDGES & ROCK CHASM) */}
      {environment === "canyon_gorge" && (
        <g id="env-canyon-gorge">
          <path d="M 0 520 L 260 780 L 180 1140 L 280 1480 L 0 1480 Z" fill="#7C2D12" stroke="#451A03" strokeWidth={4} />
          <path d="M 1080 520 L 820 780 L 900 1140 L 800 1480 L 1080 1480 Z" fill="#7C2D12" stroke="#451A03" strokeWidth={4} />
          <path d="M 280 1480 Q 540 1440 800 1480 L 800 1620 Q 540 1580 280 1620 Z" fill="#0369A1" />

          {/* Arched Truss Bridge (ONLY if bridge topic) */}
          {hasBridge && (
            <g id="truss-bridge">
              <rect x={0} y={1460} width={1080} height={20} fill="#1E293B" stroke="#475569" strokeWidth={2} />
              <path d="M 180 1480 Q 540 1280 900 1480" stroke="#64748B" strokeWidth={10} fill="none" />
              {[260, 340, 420, 500, 580, 660, 740, 820].map((tx) => (
                <line key={tx} x1={tx} y1={1480} x2={tx} y2={1380} stroke="#94A3B8" strokeWidth={4} />
              ))}
              <line x1={0} y1={1420} x2={1080} y2={1420} stroke="#94A3B8" strokeWidth={3} />
            </g>
          )}

          <rect x={0} y={1480} width={1080} height={440} fill="#451A03" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#78350F" strokeWidth={5} />
        </g>
      )}

      {/* SCENE G: CITY SKYLINE (METROPOLIS / FACTORIES / CRANES) */}
      {environment === "city_skyline" && (
        <g id="env-city-skyline">
          <rect x={60} y={820} width={150} height={660} fill="#1E293B" stroke="#334155" strokeWidth={2} />
          <rect x={240} y={640} width={170} height={840} fill="#0F172A" stroke="#1E293B" strokeWidth={2} />
          <polygon points="325,480 315,640 335,640" fill="#E2E8F0" />
          <rect x={440} y={920} width={190} height={560} fill="#1E293B" stroke="#334155" strokeWidth={2} />
          <rect x={660} y={720} width={160} height={760} fill="#0F172A" stroke="#1E293B" strokeWidth={2} />
          <rect x={850} y={880} width={170} height={600} fill="#1E293B" stroke="#334155" strokeWidth={2} />

          {/* Lit Windows */}
          {[270, 310, 350].map((wx) =>
            [680, 740, 800, 860, 920, 980].map((wy) => (
              <rect key={`${wx}-${wy}`} x={wx} y={wy} width={20} height={32} fill="#FDE047" opacity={0.7} rx={2} />
            ))
          )}

          <rect x={0} y={1480} width={1080} height={440} fill="url(#asphaltFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#3F3F46" strokeWidth={6} />
        </g>
      )}

      {/* SCENE H: SPACE COSMOS (ORBIT / PLANETARY HORIZON) */}
      {environment === "space_cosmos" && (
        <g id="env-space-cosmos">
          <path d="M 120 720 Q 420 520 720 680 Q 940 820 780 1020 Q 480 1140 220 980 Z" fill="rgba(192, 132, 252, 0.22)" />
          <path d="M 340 820 Q 560 680 780 780 Q 860 920 680 1040 Q 440 1080 320 940 Z" fill="rgba(56, 189, 248, 0.25)" />

          {/* Earth Limb on Horizon */}
          <g transform="translate(820 860)">
            <circle cx={0} cy={0} r={110} fill="#0284C7" stroke="#38BDF8" strokeWidth={3} />
            <path d="M -60 -40 Q -20 -80 20 -40 Q 60 -10 20 40 Q -40 60 -60 -40 Z" fill="#15803D" opacity={0.85} />
            <circle cx={0} cy={0} r={120} stroke="rgba(186, 230, 253, 0.4)" strokeWidth={4} fill="none" />
          </g>

          {/* Spacecraft / Rocket in Orbit */}
          {hasRocket && (
            <g transform="translate(360 880) rotate(-42) scale(0.68)">
              <polygon points="0,-120 28,40 -28,40" fill="#F8FAFC" stroke="#CBD5E1" strokeWidth={3} />
              <polygon points="-28,20 -60,60 -28,50" fill="#EF4444" />
              <polygon points="28,20 60,60 28,50" fill="#EF4444" />
              <circle cx="0" cy="-30" r="14" fill="#38BDF8" stroke="#0284C7" strokeWidth={3} />
              <polygon points="-16,40 0,110 16,40" fill="#F97316" />
              <polygon points="-8,40 0,80 8,40" fill="#FEF08A" />
            </g>
          )}

          <rect x={0} y={1480} width={1080} height={440} fill="#0B0F19" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#38BDF8" strokeWidth={4} />
        </g>
      )}

      {/* SCENE I: OCEAN COAST / HARBOR / SHIP (SHIPS RENDERED ONLY ON NAVAL TOPICS) */}
      {(environment === "ocean_coast" ||
        environment === "harbor_port" ||
        environment === "shipyard_dock") && (
        <g id="env-ocean-coast">
          <path d="M 0 1280 Q 180 1220 380 1260 L 380 1480 L 0 1480 Z" fill="#0F172A" />
          <g transform="translate(180 1220)">
            <polygon points="-12,0 12,0 8,-70 -8,-70" fill="#E2E8F0" stroke="#94A3B8" strokeWidth={2} />
            <rect x="-10" y="-85" width="20" height="15" fill="#EF4444" />
            <circle cx="0" cy="-78" r="8" fill="#FEF3C7" />
          </g>

          {/* The Vasa Galleon Silhouette ONLY when naval topic */}
          {hasShip && (
            <g
              transform={`translate(${beatIndex === 3 ? 720 : 760} ${
                beatIndex === 3 ? 1220 + interpolate(progress, [0, 1], [0, 140]) : 1240
              }) rotate(${beatIndex === 2 ? 14 : beatIndex === 3 ? 38 : 0}) scale(${
                beatIndex === 3 ? 0.75 : 0.85
              })`}
            >
              <path d="M -160 0 L 150 0 Q 180 15 160 45 L -140 45 Q -170 30 -160 0 Z" fill="#0F172A" stroke="#38BDF8" strokeWidth={5} />
              {[-110, -60, -10, 40, 90].map((px) => (
                <rect key={px} x={px} y={15} width={18} height={14} fill="#FACC15" rx={2} />
              ))}
              <line x1={-80} y1={0} x2={-80} y2={-220} stroke="#1E293B" strokeWidth={9} />
              <line x1={0} y1={0} x2={0} y2={-260} stroke="#1E293B" strokeWidth={11} />
              <line x1={80} y1={0} x2={80} y2={-210} stroke="#1E293B" strokeWidth={8} />
              <path d="M -125 -180 Q -80 -150 -35 -180 L -35 -110 Q -80 -90 -125 -110 Z" fill="#F8FAFC" opacity={0.88} />
              <path d="M -50 -220 Q 0 -190 50 -220 L 50 -130 Q 0 -110 -50 -130 Z" fill="#F8FAFC" opacity={0.92} />
              <path d="M 40 -170 Q 80 -140 120 -170 L 120 -105 Q 80 -85 40 -105 Z" fill="#F8FAFC" opacity={0.85} />
            </g>
          )}

          {/* Waves */}
          <path d={`M 0 1340 Q 270 ${1360 + Math.sin(frame * 0.1) * 12} 540 1340 Q 810 ${1320 - Math.sin(frame * 0.1) * 12} 1080 1340 L 1080 1480 L 0 1480 Z`} fill="#075985" opacity={0.7} />
          <path d={`M 0 1410 Q 270 ${1430 - Math.cos(frame * 0.12) * 14} 540 1410 Q 810 ${1390 + Math.cos(frame * 0.12) * 14} 1080 1410 L 1080 1480 L 0 1480 Z`} fill="#0369A1" opacity={0.85} />
          <rect x={0} y={1480} width={1080} height={440} fill="#024E76" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#38BDF8" strokeWidth={4} />
        </g>
      )}

      {/* SCENE J: ATHLETIC STADIUM ARENA (OLYMPIC TRACK / PITCH / JUMP PIT) */}
      {environment === "stadium_arena" && (
        <g id="env-stadium">
          {/* Twin Stadium Floodlight Towers */}
          <g transform="translate(160 580)">
            <line x1={0} y1={0} x2={0} y2={900} stroke="#64748B" strokeWidth={8} />
            <line x1={-30} y1={250} x2={30} y2={250} stroke="#475569" strokeWidth={4} />
            <rect x={-50} y={-40} width={100} height={40} fill="#1E293B" stroke="#FDE047" strokeWidth={3} />
            <polygon points="-80,0 80,0 220,900 -220,900" fill="rgba(254, 240, 138, 0.12)" />
          </g>
          <g transform="translate(920 580)">
            <line x1={0} y1={0} x2={0} y2={900} stroke="#64748B" strokeWidth={8} />
            <rect x={-50} y={-40} width={100} height={40} fill="#1E293B" stroke="#FDE047" strokeWidth={3} />
            <polygon points="-80,0 80,0 220,900 -220,900" fill="rgba(254, 240, 138, 0.12)" />
          </g>

          {/* Running Track vs Football Pitch */}
          {titleLower.includes("mile") || titleLower.includes("run") || titleLower.includes("track") || titleLower.includes("sprint") ? (
            <g id="running-track">
              <rect x={0} y={1480} width={1080} height={440} fill="#991B1B" />
              <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#FFFFFF" strokeWidth={6} />
              {[1540, 1600, 1660, 1720, 1780].map((ly) => (
                <line key={ly} x1={0} y1={ly} x2={1080} y2={ly} stroke="#FFFFFF" strokeWidth={3} strokeDasharray="25 15" opacity={0.8} />
              ))}
            </g>
          ) : (
            <g id="football-pitch">
              <rect x={0} y={1480} width={1080} height={440} fill="#15803D" />
              <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#FFFFFF" strokeWidth={5} />
              <ellipse cx={540} cy={1650} rx={220} ry={70} stroke="#FFFFFF" strokeWidth={4} fill="none" opacity={0.7} />
            </g>
          )}
        </g>
      )}

      {/* SCENE K: RAILROAD TRACKS (TRAINS / LOCOMOTIVES / EXPANSION / DERAILMENT) */}
      {environment === "railroad_tracks" && (
        <g id="env-railroad-tracks">
          {/* Distant Telegraph Poles with Wire Swags */}
          <g id="telegraph-poles">
            {[180, 480, 840].map((px) => (
              <g key={px} transform={`translate(${px} 1180)`}>
                <line x1={0} y1={0} x2={0} y2={300} stroke="#475569" strokeWidth={6} />
                <line x1={-35} y1={40} x2={35} y2={40} stroke="#334155" strokeWidth={4} />
                <line x1={-35} y1={80} x2={35} y2={80} stroke="#334155" strokeWidth={4} />
                <circle cx={-35} cy={40} r={4} fill="#94A3B8" />
                <circle cx={35} cy={40} r={4} fill="#94A3B8" />
              </g>
            ))}
            <path d="M 0 1220 Q 330 1260 480 1220 Q 660 1260 840 1220 Q 960 1250 1080 1220" stroke="#64748B" strokeWidth={2} fill="none" />
          </g>

          {/* Railway Signal Semaphore Mast on Right */}
          <g transform="translate(900 1140)">
            <rect x={-8} y={0} width={16} height={340} fill="#334155" />
            <polygon points="-8,40 -60,15 -60,40 -8,65" fill="#EF4444" stroke="#DC2626" strokeWidth={2} />
            <circle cx={0} cy={50} r={12} fill="#22C55E" style={{ filter: "drop-shadow(0 0 10px #22C55E)" }} />
          </g>

          {/* Ballast Gravel Bed & Steel Tracks */}
          <rect x={0} y={1480} width={1080} height={440} fill="url(#railroadGravel)" />
          {/* Wooden Ties / Sleepers (Perspective Lines) */}
          {[1495, 1530, 1575, 1630, 1695, 1770, 1855].map((ty, idx) => (
            <polygon
              key={ty}
              points={`160,${ty} 920,${ty} 940,${ty + 18 + idx * 3} 140,${ty + 18 + idx * 3}`}
              fill="#29180C"
              stroke="#1C1008"
              strokeWidth={3}
            />
          ))}
          {/* Left Steel Rail */}
          <line x1={260} y1={1480} x2={180} y2={1920} stroke="#E2E8F0" strokeWidth={14} strokeLinecap="round" />
          <line x1={260} y1={1480} x2={180} y2={1920} stroke="#F8FAFC" strokeWidth={6} strokeLinecap="round" />
          {/* Right Steel Rail */}
          <line x1={820} y1={1480} x2={900} y2={1920} stroke="#E2E8F0" strokeWidth={14} strokeLinecap="round" />
          <line x1={820} y1={1480} x2={900} y2={1920} stroke="#F8FAFC" strokeWidth={6} strokeLinecap="round" />
        </g>
      )}

      {/* SCENE L: FACTORY INDUSTRIAL (MANUFACTURING / ASSEMBLY / STEEL / HEAVY EQUIPMENT) */}
      {environment === "factory_industrial" && (
        <g id="env-factory">
          {/* Sawtooth Roof Silhouettes & Brick Smokestacks */}
          <polygon points="60,680 180,520 180,680 300,520 300,680 420,520 420,680" fill="#1E293B" stroke="#334155" strokeWidth={3} />
          {/* Tall Smokestack with Smoke Plumes */}
          <rect x={820} y={380} width={70} height={1100} fill="#451A03" stroke="#78350F" strokeWidth={4} />
          <rect x={805} y={380} width={100} height={25} fill="#292524" />
          {/* Rising Smoke Plumes */}
          {[1, 2, 3].map((s) => (
            <circle
              key={s}
              cx={855 + Math.sin(frame * 0.15 + s) * 20}
              cy={320 - s * 70 - ((frame * 2 + s * 30) % 180)}
              r={24 + s * 14}
              fill="#94A3B8"
              opacity={0.35}
            />
          ))}

          {/* Overhead Steel Girder & Crane Rail */}
          <rect x={0} y={480} width={1080} height={36} fill="#0F172A" stroke="#334155" strokeWidth={4} />
          {/* Diagonal Truss Crosses */}
          {[120, 280, 440, 600, 760, 920].map((gx) => (
            <g key={gx}>
              <line x1={gx} y1={480} x2={gx + 120} y2={516} stroke="#F59E0B" strokeWidth={4} />
              <line x1={gx + 120} y1={480} x2={gx} y2={516} stroke="#F59E0B" strokeWidth={4} />
            </g>
          ))}

          {/* Yellow/Black Hazard Caution Striping above Floor */}
          <rect x={0} y={1455} width={1080} height={25} fill="#EAB308" />
          {[0, 80, 160, 240, 320, 400, 480, 560, 640, 720, 800, 880, 960, 1040].map((hx) => (
            <polygon key={hx} points={`${hx},1455 ${hx + 40},1455 ${hx + 15},1480 ${hx - 25},1480`} fill="#09090B" />
          ))}

          <rect x={0} y={1480} width={1080} height={440} fill="url(#industrialFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#F59E0B" strokeWidth={5} />
        </g>
      )}

      {/* SCENE M: AVIATION RUNWAY & AIRPORT HANGAR */}
      {(environment === "aviation_runway" || environment === "airport_hangar") && (
        <g id="env-aviation">
          {environment === "aviation_runway" ? (
            <g id="runway-exterior">
              {/* Distant Airport Control Tower */}
              <g transform="translate(240 1020)">
                <polygon points="-25,0 25,0 18,-320 -18,-320" fill="#334155" stroke="#475569" strokeWidth={2} />
                <rect x={-45} y={-380} width={90} height={60} fill="#1E293B" stroke="#38BDF8" strokeWidth={3} rx={4} />
                <circle cx={0} cy={-410} r={22} fill="#F8FAFC" />
                <circle cx={0} cy={-410} r={8} fill="#EF4444" style={{ filter: "drop-shadow(0 0 10px #EF4444)" }} />
              </g>

              {/* Striped Windsock on Mast */}
              <g transform="translate(860 1240)">
                <line x1={0} y1={0} x2={0} y2={240} stroke="#94A3B8" strokeWidth={4} />
                <polygon points="0,30 90,45 80,75 0,60" fill="#F97316" stroke="#FFFFFF" strokeWidth={2} />
              </g>

              {/* Asphalt Runway & Dashed Centerline */}
              <rect x={0} y={1480} width={1080} height={440} fill="url(#asphaltFloor)" />
              <line x1={540} y1={1480} x2={540} y2={1920} stroke="#FFFFFF" strokeWidth={24} strokeDasharray="70 50" />
              {/* Elevated Runway Edge Threshold Lights */}
              {[60, 220, 860, 1020].map((lx) => (
                <circle key={lx} cx={lx} cy={1475} r={8} fill="#38BDF8" style={{ filter: "drop-shadow(0 0 10px #38BDF8)" }} />
              ))}
            </g>
          ) : (
            <g id="hangar-interior">
              {/* Massive Structural Curved Hangar Arches */}
              <path d="M 0 1480 Q 540 380 1080 1480" stroke="#475569" strokeWidth={28} fill="none" />
              <path d="M 0 1480 Q 540 480 1080 1480" stroke="#334155" strokeWidth={18} fill="none" />
              <rect x={0} y={1480} width={1080} height={440} fill="url(#asphaltFloor)" />
              <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#FACC15" strokeWidth={6} />
            </g>
          )}
        </g>
      )}

      {/* SCENE N: ARCTIC TUNDRA (EXTREME COLD / ICE / FREEZING / GLACIERS) */}
      {environment === "arctic_tundra" && (
        <g id="env-arctic">
          {/* Aurora Borealis Curtain */}
          <path
            d={`M 0 680 Q 280 ${520 + Math.sin(frame * 0.08) * 45} 540 640 Q 820 ${760 - Math.sin(frame * 0.08) * 45} 1080 580 L 1080 940 L 0 940 Z`}
            fill="url(#auroraBorealis)"
          />
          {/* Jagged Icebergs in Midground */}
          <polygon points="40,1480 180,1080 320,1480" fill="#E0F2FE" stroke="#BAE6FD" strokeWidth={3} />
          <polygon points="260,1480 440,940 580,1480" fill="#F0F9FF" stroke="#38BDF8" strokeWidth={3} />
          <polygon points="760,1480 880,1120 1040,1480" fill="#E0F2FE" stroke="#BAE6FD" strokeWidth={3} />

          {/* Drifting Snow Particles */}
          {[120, 280, 460, 680, 890, 1010].map((sx, idx) => (
            <circle
              key={sx}
              cx={(sx + frame * 4) % 1080}
              cy={880 + (idx * 90 + frame * 3) % 600}
              r={3.5}
              fill="#FFFFFF"
              opacity={0.8}
            />
          ))}

          <rect x={0} y={1480} width={1080} height={440} fill="url(#arcticIceFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#E0F2FE" strokeWidth={6} />
        </g>
      )}

      {/* SCENE O: DESERT DUNES (ARID HEAT / SAND / EXTREME SURVIVAL) */}
      {environment === "desert_dunes" && (
        <g id="env-desert">
          {/* Distant Sandstone Mesa Silhouette */}
          <polygon points="120,1280 240,1180 480,1180 560,1280" fill="#78350F" opacity={0.6} />
          <polygon points="620,1280 720,1210 920,1210 990,1280" fill="#78350F" opacity={0.6} />

          {/* Rolling Golden Sand Dunes */}
          <path d="M 0 1380 Q 320 1260 640 1360 Q 880 1310 1080 1390 L 1080 1480 L 0 1480 Z" fill="#D97706" />
          <path d="M 0 1440 Q 240 1390 520 1420 Q 820 1380 1080 1430 L 1080 1480 L 0 1480 Z" fill="#F59E0B" />

          <rect x={0} y={1480} width={1080} height={440} fill="url(#desertSandFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#FDE68A" strokeWidth={5} />
        </g>
      )}

      {/* SCENE P: UNDERGROUND MINE / CAVERN (SUBTERRANEAN / TUNNEL / COAL) */}
      {environment === "underground_mine" && (
        <g id="env-mine">
          {/* Cavern Rock Ceiling & Jagged Stalactites */}
          <polygon points="0,0 1080,0 1080,480 940,320 820,520 680,360 540,560 380,340 220,500 80,360 0,460" fill="#1C1917" />
          {/* Heavy Square Timber Mine-Shaft Posts */}
          <g id="timber-frames">
            <rect x={120} y={380} width={40} height={1100} fill="#451A03" stroke="#29180C" strokeWidth={4} />
            <rect x={920} y={380} width={40} height={1100} fill="#451A03" stroke="#29180C" strokeWidth={4} />
            <rect x={100} y={420} width={880} height={45} fill="#451A03" stroke="#29180C" strokeWidth={4} />
          </g>

          {/* Hanging Miner's Lantern with Amber Warm Radial Glow */}
          <g transform="translate(540 465)">
            <line x1={0} y1={0} x2={0} y2={180} stroke="#78716C" strokeWidth={3} />
            <circle cx={0} cy={220} r={130} fill="url(#lanternGlow)" />
            <rect x={-20} y={180} width={40} height={60} fill="#78350F" stroke="#F59E0B" strokeWidth={3} rx={4} />
            <circle cx={0} cy={210} r={12} fill="#FEF08A" />
          </g>

          <rect x={0} y={1480} width={1080} height={440} fill="#1C1917" />
          {/* Narrow Gauge Ore Cart Rails in Floor */}
          <line x1={380} y1={1480} x2={340} y2={1920} stroke="#78716C" strokeWidth={10} />
          <line x1={700} y1={1480} x2={740} y2={1920} stroke="#78716C" strokeWidth={10} />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#44403C" strokeWidth={5} />
        </g>
      )}

      {/* SCENE Q: MEDICAL CLINIC / SURGICAL / CLEANROOM (BIOLOGY / MEDICINE / DNA) */}
      {environment === "medical_clinic" && (
        <g id="env-clinic">
          {/* Clean Sterile Medical Wall with Soft Grid */}
          <rect x={120} y={380} width={840} height={1100} fill="#0F172A" stroke="#1E293B" strokeWidth={3} rx={12} />
          {/* Wall Tiles */}
          {[520, 680, 840, 1000, 1160, 1320].map((wy) => (
            <line key={wy} x1={120} y1={wy} x2={960} y2={wy} stroke="#1E293B" strokeWidth={1.5} />
          ))}

          {/* Active Digital Heart Monitor / Oscilloscope Screen */}
          <rect x={240} y={540} width={600} height={340} fill="#020617" stroke="#38BDF8" strokeWidth={6} rx={8} />
          {/* Active Glowing Green EKG Pulse Wave */}
          <path
            d="M 270 710 L 390 710 L 415 620 L 435 790 L 455 670 L 475 710 L 590 710 L 615 620 L 635 790 L 655 670 L 675 710 L 810 710"
            stroke="#22C55E"
            strokeWidth={4.5}
            fill="none"
            style={{ filter: "drop-shadow(0 0 10px #22C55E)" }}
          />
          <text x={280} y={590} fill="#38BDF8" fontSize="24" fontFamily="monospace">
            {"HEART RATE: 72 BPM | O2: 99%"}
          </text>

          {/* Overhead Surgical Lamp Arm */}
          <g transform="translate(540 380)">
            <line x1={0} y1={0} x2={140} y2={120} stroke="#94A3B8" strokeWidth={8} />
            <circle cx={140} cy={120} r={55} fill="#CBD5E1" stroke="#64748B" strokeWidth={4} />
            <circle cx={140} cy={120} r={40} fill="#F8FAFC" style={{ filter: "drop-shadow(0 0 14px #FFFFFF)" }} />
          </g>

          <rect x={0} y={1480} width={1080} height={440} fill="url(#clinicFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#94A3B8" strokeWidth={6} />
        </g>
      )}

      {/* SCENE R: HIGH-TECH CONTROL ROOM (COMPUTERS / TELEMETRY / RADAR) */}
      {environment === "control_room" && (
        <g id="env-control-room">
          {/* Mission Control Wall Multi-Monitor Displays */}
          <rect x={140} y={440} width={380} height={240} fill="#020617" stroke="#38BDF8" strokeWidth={4} rx={6} />
          <circle cx={330} cy={560} r={80} stroke="#0284C7" strokeWidth={2} fill="none" />
          <line
            x1={330}
            y1={560}
            x2={330 + Math.cos(frame * 0.1) * 80}
            y2={560 + Math.sin(frame * 0.1) * 80}
            stroke="#38BDF8"
            strokeWidth={3}
          />
          <text x={160} y={480} fill="#38BDF8" fontSize="20" fontFamily="monospace">
            {"RADAR SWEEP // ACTIVE"}
          </text>

          {/* Right Telemetry Screen */}
          <rect x={560} y={440} width={380} height={240} fill="#020617" stroke="#A855F7" strokeWidth={4} rx={6} />
          <path d="M 580 640 L 640 600 L 700 620 L 760 540 L 820 580 L 920 490" stroke="#C084FC" strokeWidth={3.5} fill="none" />
          <text x={580} y={480} fill="#C084FC" fontSize="20" fontFamily="monospace">
            {"ORBITAL TELEMETRY"}
          </text>

          {/* Server Rack Status Blinkers */}
          <g transform="translate(80 720)">
            <rect x={0} y={0} width={120} height={760} fill="#0B0F19" stroke="#1E293B" strokeWidth={3} />
            {[40, 100, 160, 220, 280, 340, 400, 460, 520, 580].map((ry, idx) => (
              <circle
                key={ry}
                cx={40}
                cy={ry}
                r={6}
                fill={(frame + idx * 8) % 30 < 15 ? "#22C55E" : "#F59E0B"}
              />
            ))}
          </g>

          <rect x={0} y={1480} width={1080} height={440} fill="url(#controlRoomFloor)" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#38BDF8" strokeWidth={5} />
        </g>
      )}

      {/* SCENE S: DEEP OCEAN ABYSS (SUBMARINE / DEEP SEA TRENCH) */}
      {environment === "deep_ocean_abyss" && (
        <g id="env-abyss">
          {/* Expanding Sonar Ping Rings */}
          <circle cx={540} cy={920} r={(frame * 2.5) % 320} stroke="#38BDF8" strokeWidth={3} fill="none" opacity={Math.max(0, 1 - ((frame * 2.5) % 320) / 320)} />
          <circle cx={540} cy={920} r={((frame * 2.5) + 120) % 320} stroke="#38BDF8" strokeWidth={2} fill="none" opacity={Math.max(0, 1 - (((frame * 2.5) + 120) % 320) / 320)} />

          {/* Floating Bioluminescent Particles */}
          {[180, 340, 520, 740, 910].map((bx, idx) => (
            <circle
              key={bx}
              cx={bx + Math.sin(frame * 0.1 + idx) * 20}
              cy={680 + (idx * 80 + frame * 1.5) % 500}
              r={4}
              fill="#34D399"
              style={{ filter: "drop-shadow(0 0 8px #34D399)" }}
            />
          ))}

          <rect x={0} y={1480} width={1080} height={440} fill="#020617" />
          <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#0369A1" strokeWidth={5} />
        </g>
      )}

      {/* Fallback Ground Plane if Custom Environment */}
      {environment !== "myth_palace" &&
        environment !== "royal_hall" &&
        environment !== "myth_forest" &&
        environment !== "myth_battlefield" &&
        environment !== "colorado_springs" &&
        !isTeslaScience &&
        environment !== "workshop_lab" &&
        environment !== "science_lab" &&
        environment !== "canyon_gorge" &&
        environment !== "city_skyline" &&
        environment !== "space_cosmos" &&
        environment !== "ocean_coast" &&
        environment !== "harbor_port" &&
        environment !== "shipyard_dock" &&
        environment !== "stadium_arena" &&
        environment !== "railroad_tracks" &&
        environment !== "factory_industrial" &&
        environment !== "aviation_runway" &&
        environment !== "airport_hangar" &&
        environment !== "arctic_tundra" &&
        environment !== "desert_dunes" &&
        environment !== "underground_mine" &&
        environment !== "medical_clinic" &&
        environment !== "control_room" &&
        environment !== "deep_ocean_abyss" && (
          <g id="env-default-ground">
            <rect x={0} y={1480} width={1080} height={440} fill="#1E293B" />
            <line x1={0} y1={1480} x2={1080} y2={1480} stroke="#475569" strokeWidth={4} />
          </g>
        )}
    </g>
  );
};
