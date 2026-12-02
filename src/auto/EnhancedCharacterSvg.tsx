import type React from "react";
import { type AutoCharacterMood, type AutoCharacterProp, type AutoCharacterRole } from "./types";

export interface EnhancedCharacterProps {
  x: number;
  y: number;
  scale: number;
  facing: 1 | -1;
  mouthOpen: number;
  frame: number;
  theme?: string;
  role?: AutoCharacterRole | string;
  mood?: AutoCharacterMood | string;
  prop?: AutoCharacterProp | string;
  isSecondary?: boolean;
  beatIndex?: number;
  progress?: number;
}

/**
 * Upgraded, highly stylized 100% Vector SVG Character Rig.
 * Features sculpted anatomy, hair, historical jewelry/armor, expressive eyes, and dynamic lip-sync.
 */
export const EnhancedCharacterSvg: React.FC<EnhancedCharacterProps> = ({
  x,
  y,
  scale,
  facing,
  mouthOpen,
  frame,
  theme = "mythology",
  role = "warrior_prince",
  mood = "determined",
  prop = "none",
  isSecondary = false,
  beatIndex = 0,
  progress = 0,
}) => {
  // Breathing & Blinking physics
  const breathe = Math.sin(frame * 0.12 + (isSecondary ? 1.5 : 0)) * 5;
  const blink = (frame + (isSecondary ? 42 : 0)) % 90 >= 85;

  const headY = y - 275 + breathe * 0.4;
  const chestY = y - 170 + breathe * 0.6;
  const hipY = y - 55;

  const isSage = role === "sage";
  const isScientist =
    role === "scientist" ||
    role === "engineer" ||
    role === "inventor" ||
    role === "modern_narrator" ||
    (theme === "curiosity" && !isSage && role !== "warrior_prince");
  const isWarrior = !isSage && !isScientist;

  // Arm positions based on role and beat
  let leftHand = { x: x - 55 * facing, y: chestY + 60 };
  let rightHand = { x: x + 55 * facing, y: chestY + 60 };
  let holdingWheel = false;

  if (isScientist) {
    // Scientist holding glowing wireless bulb in forward hand, blueprints in other
    const bulbBob = Math.sin(frame * 0.18) * 6;
    leftHand = { x: x + 65 * facing, y: chestY + 15 + bulbBob };
    rightHand = { x: x - 55 * facing, y: chestY + 45 };
  } else if (isSage) {
    // Sage holding wooden begging bowl in left hand, right hand raised in ashrivaad blessing
    leftHand = { x: x + 70 * facing, y: chestY + 30 }; // holding bowl forward
    rightHand = { x: x - 40 * facing, y: chestY - 20 }; // blessing hand
  } else if (beatIndex === 3 && isWarrior) {
    // Climax valor: holding armor/wheel aloft
    holdingWheel = true;
    leftHand = { x: x - 50 * facing, y: headY - 60 };
    rightHand = { x: x + 50 * facing, y: headY - 60 };
  } else if (beatIndex === 2 && isWarrior) {
    // Facing the sage, sword/blade drawn
    leftHand = { x: x - 75 * facing, y: chestY + 20 };
    rightHand = { x: x + 65 * facing, y: chestY - 10 };
  } else {
    // Default confident warrior stance
    const armBob = Math.sin(frame * 0.15) * 8;
    leftHand = { x: x - 65 * facing, y: chestY + 45 + armBob };
    rightHand = { x: x + 65 * facing, y: chestY + 45 - armBob };
  }

  return (
    <g transform={`translate(${x} ${y}) scale(${scale}) translate(${-x} ${-y})`}>
      <defs>
        {/* Golden Armor Gradient */}
        <linearGradient id="kavachGold" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#FEF08A" />
          <stop offset="30%" stopColor="#FACC15" />
          <stop offset="70%" stopColor="#D97706" />
          <stop offset="100%" stopColor="#92400E" />
        </linearGradient>

        {/* Golden Solar Sheen */}
        <linearGradient id="goldSheen" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#FFFBEB" />
          <stop offset="50%" stopColor="#FDE047" />
          <stop offset="100%" stopColor="#B45309" />
        </linearGradient>

        {/* Warrior Silk Dhoti */}
        <linearGradient id="dhotiCrimson" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#7F1D1D" />
          <stop offset="35%" stopColor="#DC2626" />
          <stop offset="70%" stopColor="#991B1B" />
          <stop offset="100%" stopColor="#450A0A" />
        </linearGradient>

        {/* Sage Saffron Robe */}
        <linearGradient id="sageSaffron" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#9A3412" />
          <stop offset="40%" stopColor="#EA580C" />
          <stop offset="80%" stopColor="#F97316" />
          <stop offset="100%" stopColor="#7C2D12" />
        </linearGradient>

        {/* Victorian Charcoal Coat */}
        <linearGradient id="victorianCoat" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#1E293B" />
          <stop offset="35%" stopColor="#334155" />
          <stop offset="70%" stopColor="#1E293B" />
          <stop offset="100%" stopColor="#0F172A" />
        </linearGradient>

        {/* Vest Charcoal */}
        <linearGradient id="vestDark" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#475569" />
          <stop offset="100%" stopColor="#1E293B" />
        </linearGradient>

        {/* Wireless Bulb Glow */}
        <radialGradient id="bulbGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="40%" stopColor="#BAE6FD" />
          <stop offset="80%" stopColor="rgba(56, 189, 248, 0.45)" />
          <stop offset="100%" stopColor="rgba(56, 189, 248, 0)" />
        </radialGradient>
      </defs>

      {/* Ground Contact Shadow */}
      <ellipse cx={x} cy={y + 12} rx={110} ry={25} fill="rgba(8, 4, 18, 0.72)" />

      {/* 1. Divine Celestial Golden Bow (Slung on Warrior's Back) */}
      {isWarrior && (
        <g transform={`translate(${x - 30 * facing} ${chestY - 30}) rotate(${facing === 1 ? -22 : 22})`}>
          {/* Recurve Bow Stave */}
          <path
            d="M -15 -140 Q 55 -60 35 40 Q 15 120 -15 200"
            fill="none"
            stroke="url(#kavachGold)"
            strokeWidth={9}
            strokeLinecap="round"
          />
          {/* Bow Tips (Carved Makara Horns) */}
          <circle cx="-15" cy="-140" r="7" fill="#FDE047" />
          <circle cx="-15" cy="200" r="7" fill="#FDE047" />
          {/* Bowstring */}
          <line x1="-15" y1="-138" x2="-15" y2="198" stroke="rgba(254, 240, 138, 0.75)" strokeWidth={2.5} />
          {/* Quiver of Arrows */}
          <rect x="5" y="-90" width="26" height="150" rx="4" fill="#78350F" stroke="#FACC15" strokeWidth="3" />
          {/* Arrow Fletchings */}
          <line x1="12" y1="-120" x2="12" y2="-90" stroke="#FEF08A" strokeWidth="3" />
          <polygon points="7,-110 12,-125 17,-110" fill="#EF4444" />
          <line x1="22" y1="-115" x2="22" y2="-90" stroke="#FEF08A" strokeWidth="3" />
          <polygon points="17,-105 22,-120 27,-105" fill="#EF4444" />
        </g>
      )}

      {/* 2. Flowing Hair Behind Shoulders (Warrior or Sage) */}
      {isWarrior && (
        <g>
          {/* Left Flowing Locks */}
          <path
            d={`M ${x - 22} ${headY + 15} Q ${x - 55 * facing} ${headY + 70} ${x - 45 * facing + Math.sin(frame * 0.15) * 8} ${chestY + 30}`}
            stroke="#171126"
            strokeWidth={14}
            strokeLinecap="round"
            fill="none"
          />
          {/* Right Flowing Locks */}
          <path
            d={`M ${x + 22} ${headY + 15} Q ${x + 55 * facing} ${headY + 70} ${x + 45 * facing - Math.sin(frame * 0.15) * 8} ${chestY + 30}`}
            stroke="#171126"
            strokeWidth={14}
            strokeLinecap="round"
            fill="none"
          />
        </g>
      )}

      {/* 3. Legs & Dhoti / Robes */}
      {isWarrior ? (
        // Warrior Pleated Dhoti & Armored Greaves
        <g>
          {/* Legs undergarment */}
          <path d={`M ${x - 24} ${hipY} L ${x - 32 * facing} ${y}`} stroke="#0F0B1A" strokeWidth={22} strokeLinecap="round" />
          <path d={`M ${x + 24} ${hipY} L ${x + 32 * facing} ${y}`} stroke="#0F0B1A" strokeWidth={22} strokeLinecap="round" />

          {/* Pleated Silk Dhoti */}
          <path
            d={`M ${x - 42} ${hipY - 10} Q ${x} ${hipY - 18} ${x + 42} ${hipY - 10} L ${x + 36 * facing} ${hipY + 80} Q ${x} ${hipY + 95} ${x - 36 * facing} ${hipY + 80} Z`}
            fill="url(#dhotiCrimson)"
            stroke="#991B1B"
            strokeWidth={3}
          />
          {/* Gold Embroidered Border */}
          <path
            d={`M ${x - 36 * facing} ${hipY + 80} Q ${x} ${hipY + 95} ${x + 36 * facing} ${hipY + 80}`}
            stroke="#FDE047"
            strokeWidth={5}
            fill="none"
          />
          {/* Center Vertical Pleat Drape */}
          <polygon
            points={`${x - 12},${hipY - 10} ${x + 12},${hipY - 10} ${x + 16},${hipY + 90} ${x},${hipY + 115} ${x - 16},${hipY + 90}`}
            fill="#B91C1C"
            stroke="#F59E0B"
            strokeWidth={2.5}
          />

          {/* Golden Armored Greaves / Boots */}
          <rect x={x - 40 * facing - 9} y={y - 45} width={20} height={46} rx={5} fill="url(#kavachGold)" stroke="#B45309" strokeWidth={3} />
          <rect x={x + 25 * facing - 9} y={y - 45} width={20} height={46} rx={5} fill="url(#kavachGold)" stroke="#B45309" strokeWidth={3} />
          {/* Royal Paduka Sandals */}
          <ellipse cx={x - 32 * facing} cy={y + 3} rx={22} ry={9} fill="#D97706" stroke="#78350F" strokeWidth={3} />
          <ellipse cx={x + 32 * facing} cy={y + 3} rx={22} ry={9} fill="#D97706" stroke="#78350F" strokeWidth={3} />
        </g>
      ) : isSage ? (
        // Sage Draped Saffron Robe Down to Feet
        <g>
          <path
            d={`M ${x - 45} ${hipY - 20} Q ${x} ${hipY - 25} ${x + 45} ${hipY - 20} L ${x + 55} ${y} Q ${x} ${y + 8} ${x - 55} ${y} Z`}
            fill="url(#sageSaffron)"
            stroke="#7C2D12"
            strokeWidth={4}
          />
          {/* Robe Folds Lines */}
          <path d={`M ${x - 30} ${hipY} Q ${x - 20} ${hipY + 80} ${x - 35} ${y}`} stroke="#7C2D12" strokeWidth={3} fill="none" opacity={0.6} />
          <path d={`M ${x} ${hipY} Q ${x + 10} ${hipY + 80} ${x} ${y}`} stroke="#7C2D12" strokeWidth={3} fill="none" opacity={0.6} />
          <path d={`M ${x + 30} ${hipY} Q ${x + 20} ${hipY + 80} ${x + 35} ${y}`} stroke="#7C2D12" strokeWidth={3} fill="none" opacity={0.6} />
          {/* Wooden Khadau Sandals */}
          <ellipse cx={x - 24} cy={y + 3} rx={18} ry={7} fill="#78350F" stroke="#451A03" strokeWidth={2.5} />
          <circle cx={x - 24} cy={y - 1} r={3.5} fill="#D97706" />
          <ellipse cx={x + 24} cy={y + 3} rx={18} ry={7} fill="#78350F" stroke="#451A03" strokeWidth={2.5} />
          <circle cx={x + 24} cy={y - 1} r={3.5} fill="#D97706" />
        </g>
      ) : isScientist ? (
        // Victorian Tailored Trousers & Leather Brogues
        <g>
          {/* Trousers */}
          <path d={`M ${x - 22} ${hipY} L ${x - 28 * facing} ${y}`} stroke="#1E293B" strokeWidth={24} strokeLinecap="round" />
          <path d={`M ${x + 22} ${hipY} L ${x + 28 * facing} ${y}`} stroke="#0F172A" strokeWidth={24} strokeLinecap="round" />
          {/* Crease lines */}
          <line x1={x - 28 * facing} y1={hipY + 15} x2={x - 28 * facing} y2={y - 10} stroke="#334155" strokeWidth={2} />
          <line x1={x + 28 * facing} y1={hipY + 15} x2={x + 28 * facing} y2={y - 10} stroke="#1E293B" strokeWidth={2} />
          {/* Polished Black Leather Shoes */}
          <ellipse cx={x - 28 * facing} cy={y + 3} rx={22} ry={9} fill="#09090B" stroke="#27272A" strokeWidth={2.5} />
          <ellipse cx={x + 28 * facing} cy={y + 3} rx={22} ry={9} fill="#09090B" stroke="#27272A" strokeWidth={2.5} />
        </g>
      ) : null}

      {/* 4. Torso & Armor (Kavach or Sage Robes) */}
      {isWarrior ? (
        // Detailed Golden Kavach (Sun Breastplate)
        <g>
          {/* Torso Base */}
          <path
            d={`M ${x - 48} ${chestY - 20} Q ${x} ${chestY - 28} ${x + 48} ${chestY - 20} L ${x + 38} ${hipY - 5} Q ${x} ${hipY + 5} ${x - 38} ${hipY - 5} Z`}
            fill="url(#kavachGold)"
            stroke="#92400E"
            strokeWidth={4}
          />

          {/* Sculpted Pectoral Plates */}
          <path
            d={`M ${x - 42} ${chestY - 14} Q ${x - 20} ${chestY - 18} ${x - 4} ${chestY} Q ${x - 22} ${chestY + 18} ${x - 40} ${chestY + 6} Z`}
            fill="url(#goldSheen)"
            stroke="#B45309"
            strokeWidth={2}
          />
          <path
            d={`M ${x + 42} ${chestY - 14} Q ${x + 20} ${chestY - 18} ${x + 4} ${chestY} Q ${x + 22} ${chestY + 18} ${x + 40} ${chestY + 6} Z`}
            fill="url(#goldSheen)"
            stroke="#B45309"
            strokeWidth={2}
          />

          {/* Sculpted Abdominal Armor Ridges */}
          <rect x={x - 24} y={chestY + 24} width={48} height={14} rx={4} fill="#B45309" opacity={0.65} />
          <rect x={x - 20} y={chestY + 44} width={40} height={14} rx={4} fill="#B45309" opacity={0.65} />

          {/* Sacred Surya Central Emblem (Radiant Golden Disc) */}
          <g transform={`translate(${x} ${chestY + 8})`}>
            <circle cx="0" cy="0" r="16" fill="#FFFBEB" stroke="#B45309" strokeWidth={3} />
            <circle cx="0" cy="0" r="11" fill="#FACC15" />
            <circle cx="0" cy="0" r="5" fill="#EF4444" />
            {/* 8 Sunburst rays on medallion */}
            {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => (
              <line
                key={deg}
                x1={0}
                y1={0}
                x2={14 * Math.cos((deg * Math.PI) / 180)}
                y2={14 * Math.sin((deg * Math.PI) / 180)}
                stroke="#B45309"
                strokeWidth={2}
              />
            ))}
          </g>

          {/* Crimson Warrior Sash Drape */}
          <path
            d={`M ${x - 42} ${chestY - 18} L ${x + 36} ${hipY - 2} L ${x + 22} ${hipY + 5} L ${x - 46} ${chestY - 10} Z`}
            fill="#DC2626"
            stroke="#991B1B"
            strokeWidth={2}
          />

          {/* Golden Pauldrons (Shoulder Plates) */}
          <path
            d={`M ${x - 46} ${chestY - 22} Q ${x - 72} ${chestY - 15} ${x - 68} ${chestY + 12} Q ${x - 42} ${chestY + 5} ${x - 44} ${chestY - 22} Z`}
            fill="url(#kavachGold)"
            stroke="#92400E"
            strokeWidth={3}
          />
          <path
            d={`M ${x + 46} ${chestY - 22} Q ${x + 72} ${chestY - 15} ${x + 68} ${chestY + 12} Q ${x + 42} ${chestY + 5} ${x + 44} ${chestY - 22} Z`}
            fill="url(#kavachGold)"
            stroke="#92400E"
            strokeWidth={3}
          />
        </g>
      ) : isSage ? (
        // Sage Draped Angavastra & Rudraksha Mala
        <g>
          <path
            d={`M ${x - 46} ${chestY - 20} Q ${x} ${chestY - 24} ${x + 46} ${chestY - 20} L ${x + 42} ${hipY - 10} Q ${x} ${hipY} ${x - 42} ${hipY - 10} Z`}
            fill="url(#sageSaffron)"
            stroke="#7C2D12"
            strokeWidth={3.5}
          />
          {/* Bare Ascetic Shoulder on Right */}
          <path
            d={`M ${x - 42} ${chestY - 20} L ${x + 38} ${hipY - 15} L ${x + 24} ${hipY - 10} L ${x - 48} ${chestY - 12} Z`}
            fill="#EA580C"
            stroke="#9A3412"
            strokeWidth={2}
          />
          {/* Sacred Rudraksha Beads Mala */}
          <path
            d={`M ${x - 26} ${chestY - 10} Q ${x} ${chestY + 50} ${x + 26} ${chestY - 10}`}
            fill="none"
            stroke="#78350F"
            strokeWidth={4}
            strokeDasharray="6 4"
          />
        </g>
      ) : isScientist ? (
        // Victorian Tailored 3-Piece Suit & Cravat
        <g>
          {/* Tailored Coat Body */}
          <path
            d={`M ${x - 46} ${chestY - 18} Q ${x} ${chestY - 24} ${x + 46} ${chestY - 18} L ${x + 36} ${hipY + 30} Q ${x} ${hipY + 25} ${x - 36} ${hipY + 30} Z`}
            fill="url(#victorianCoat)"
            stroke="#0F172A"
            strokeWidth={3}
          />
          {/* Double-Breasted Vest */}
          <polygon
            points={`${x - 24},${chestY - 10} ${x + 24},${chestY - 10} ${x + 20},${hipY} ${x - 20},${hipY}`}
            fill="url(#vestDark)"
            stroke="#0F172A"
            strokeWidth={2}
          />
          {/* Vest Brass Buttons */}
          <circle cx={x - 6} cy={chestY + 10} r={2.5} fill="#FACC15" />
          <circle cx={x + 6} cy={chestY + 10} r={2.5} fill="#FACC15" />
          <circle cx={x - 6} cy={chestY + 26} r={2.5} fill="#FACC15" />
          <circle cx={x + 6} cy={chestY + 26} r={2.5} fill="#FACC15" />
          <circle cx={x - 6} cy={chestY + 42} r={2.5} fill="#FACC15" />
          <circle cx={x + 6} cy={chestY + 42} r={2.5} fill="#FACC15" />

          {/* White Dress Shirt V-Neck & Black Cravat */}
          <polygon
            points={`${x - 16},${chestY - 18} ${x + 16},${chestY - 18} ${x},${chestY + 8}`}
            fill="#F8FAFC"
            stroke="#E2E8F0"
            strokeWidth={1}
          />
          <polygon
            points={`${x - 6},${chestY - 16} ${x + 6},${chestY - 16} ${x},${chestY + 6}`}
            fill="#0F172A"
          />

          {/* Golden Pocket Watch Chain */}
          <path
            d={`M ${x - 14} ${chestY + 28} Q ${x} ${chestY + 42} ${x + 12} ${chestY + 32}`}
            stroke="#FACC15"
            strokeWidth={2}
            fill="none"
          />

          {/* Notched Coat Lapels */}
          <path
            d={`M ${x - 46} ${chestY - 18} L ${x - 18} ${chestY + 14} L ${x - 26} ${chestY + 20} L ${x - 38} ${chestY - 4} Z`}
            fill="#0F172A"
            stroke="#334155"
            strokeWidth={1.5}
          />
          <path
            d={`M ${x + 46} ${chestY - 18} L ${x + 18} ${chestY + 14} L ${x + 26} ${chestY + 20} L ${x + 38} ${chestY - 4} Z`}
            fill="#0F172A"
            stroke="#334155"
            strokeWidth={1.5}
          />
        </g>
      ) : null}

      {/* 5. Arms with Golden Bracers & Weapons */}
      {isScientist ? (
        // Tailored Jacket Arms & Wireless Bulb
        <g>
          {/* Left Arm with Sleeve */}
          <path
            d={`M ${x - 46 * facing} ${chestY - 12} Q ${x - 65 * facing} ${chestY + 20} ${leftHand.x} ${leftHand.y}`}
            stroke="#1E293B"
            strokeWidth={18}
            strokeLinecap="round"
            fill="none"
          />
          {/* White Cuff */}
          <circle cx={leftHand.x} cy={leftHand.y} r={9} fill="#FFFFFF" />
          {/* Hand */}
          <circle cx={leftHand.x} cy={leftHand.y} r={7.5} fill="#D99B6A" />

          {/* Right Arm with Sleeve */}
          <path
            d={`M ${x + 46 * facing} ${chestY - 12} Q ${x + 65 * facing} ${chestY + 20} ${rightHand.x} ${rightHand.y}`}
            stroke="#1E293B"
            strokeWidth={18}
            strokeLinecap="round"
            fill="none"
          />
          {/* White Cuff */}
          <circle cx={rightHand.x} cy={rightHand.y} r={9} fill="#FFFFFF" />
          {/* Hand */}
          <circle cx={rightHand.x} cy={rightHand.y} r={7.5} fill="#D99B6A" />

          {/* Tesla's Glowing Wireless Vacuum Bulb held in hand */}
          <g transform={`translate(${leftHand.x} ${leftHand.y - 32})`}>
            {/* Ambient Aura */}
            <circle cx="0" cy="0" r={45} fill="url(#bulbGlow)" />
            {/* Glass Bulb Envelope */}
            <path
              d="M -14 20 L -8 30 L 8 30 L 14 20 Q 24 5 18 -16 Q 10 -32 0 -32 Q -10 -32 -18 -16 Q -24 5 -14 20 Z"
              fill="rgba(224, 242, 254, 0.78)"
              stroke="#38BDF8"
              strokeWidth={2.5}
            />
            {/* Brass Base */}
            <rect x="-8" y="28" width="16" height="8" rx="2" fill="#D97706" stroke="#92400E" strokeWidth={1.5} />
            {/* Glowing Filament */}
            <path
              d="M -5 22 L -3 -6 Q 0 -18 3 -6 L 5 22"
              stroke="#FEF08A"
              strokeWidth={3}
              fill="none"
            />
            {/* Center Plasma Spark */}
            <circle cx="0" cy="-6" r={5} fill="#FFFFFF" />
          </g>

          {/* Blueprint in Right Hand */}
          <g transform={`translate(${rightHand.x} ${rightHand.y}) rotate(-35)`}>
            <rect x="-10" y="-35" width="20" height="70" rx="5" fill="#E0F2FE" stroke="#0284C7" strokeWidth={2} />
            <line x1="-6" y1="-20" x2="6" y2="-20" stroke="#0369A1" strokeWidth={2} />
            <line x1="-6" y1="-5" x2="6" y2="-5" stroke="#0369A1" strokeWidth={2} />
            <line x1="-6" y1="10" x2="6" y2="10" stroke="#0369A1" strokeWidth={2} />
          </g>
        </g>
      ) : (
        <>
          {/* Left Arm */}
          <g>
            <path
              d={`M ${x - 48 * facing} ${chestY - 10} Q ${x - 65 * facing} ${chestY + 25} ${leftHand.x} ${leftHand.y}`}
              stroke={isWarrior ? "#C28854" : "#D99B6A"}
              strokeWidth={18}
              strokeLinecap="round"
              fill="none"
            />
            {/* Golden Bracer / Armlet */}
            {isWarrior && (
              <ellipse cx={(x - 48 * facing + leftHand.x) / 2} cy={(chestY + leftHand.y) / 2} rx={9} ry={14} fill="url(#kavachGold)" stroke="#B45309" strokeWidth={2} />
            )}
            {/* Hand */}
            <circle cx={leftHand.x} cy={leftHand.y} r={11} fill={isWarrior ? "#C28854" : "#D99B6A"} stroke="#78350F" strokeWidth={2} />
          </g>

          {/* Right Arm */}
          <g>
            <path
              d={`M ${x + 48 * facing} ${chestY - 10} Q ${x + 65 * facing} ${chestY + 25} ${rightHand.x} ${rightHand.y}`}
              stroke={isWarrior ? "#C28854" : "#D99B6A"}
              strokeWidth={18}
              strokeLinecap="round"
              fill="none"
            />
            {isWarrior && (
              <ellipse cx={(x + 48 * facing + rightHand.x) / 2} cy={(chestY + rightHand.y) / 2} rx={9} ry={14} fill="url(#kavachGold)" stroke="#B45309" strokeWidth={2} />
            )}
            {/* Hand */}
            <circle cx={rightHand.x} cy={rightHand.y} r={11} fill={isWarrior ? "#C28854" : "#D99B6A"} stroke="#78350F" strokeWidth={2} />
          </g>
        </>
      )}

      {/* Held Props (Sage Kamandalu or Warrior Armor Climax) */}
      {isSage && (
        // Wooden Kamandalu (Begging Bowl)
        <g transform={`translate(${leftHand.x} ${leftHand.y + 15})`}>
          <ellipse cx="0" cy="18" rx="22" ry="16" fill="#78350F" stroke="#451A03" strokeWidth={3} />
          <ellipse cx="0" cy="5" rx="14" ry="5" fill="#451A03" />
          <path d="M -12 6 Q 0 -12 12 6" fill="none" stroke="#D97706" strokeWidth={3.5} />
        </g>
      )}

      {holdingWheel && isWarrior && (
        // Lifted Divine Golden Armor / Chariot Shield aloft
        <g transform={`translate(${x} ${headY - 110}) rotate(${frame * 2.2})`}>
          <circle cx="0" cy="0" r="85" fill="url(#kavachGold)" stroke="#78350F" strokeWidth={10} />
          <circle cx="0" cy="0" r="65" stroke="#FDE68A" strokeWidth={5} strokeDasharray="20 12" fill="none" />
          <circle cx="0" cy="0" r="28" fill="#B45309" stroke="#FEF08A" strokeWidth={5} />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => (
            <line
              key={deg}
              x1={0}
              y1={0}
              x2={78 * Math.cos((deg * Math.PI) / 180)}
              y2={78 * Math.sin((deg * Math.PI) / 180)}
              stroke="#FDE047"
              strokeWidth={6}
            />
          ))}
          <circle cx="0" cy="0" r="105" stroke="rgba(254, 240, 138, 0.45)" strokeWidth={3} strokeDasharray="14 10" fill="none" />
        </g>
      )}

      {/* 6. Sculpted Head, Face, Facial Features & Expression */}
      <g transform={`translate(${x} ${headY})`}>
        {/* Muscular Neck */}
        <path d="M -16 28 L 16 28 L 22 55 L -22 55 Z" fill={isWarrior ? "#C28854" : "#D99B6A"} stroke="#78350F" strokeWidth={2} />

        {/* Head Shape (Clean stylized jawline) */}
        <path
          d="M -30 -30 Q 0 -45 30 -30 Q 36 10 24 35 Q 0 52 -24 35 Q -36 10 -30 -30 Z"
          fill={isWarrior ? "#E8B282" : "#E2B487"}
          stroke="#78350F"
          strokeWidth={3.5}
        />

        {/* Warrior Hair & Golden Mukut / Headband */}
        {isWarrior && (
          <g>
            {/* Top Hair Volume */}
            <path
              d="M -34 -25 Q 0 -58 34 -25 Q 24 -48 -8 -50 Q -24 -48 -34 -25 Z"
              fill="#171126"
            />
            {/* Topknot (Kshatriya Shikha) */}
            <ellipse cx="0" cy="-52" rx="16" ry="12" fill="#171126" stroke="#0F0B1A" strokeWidth={2} />
            <circle cx="0" cy="-48" r="6" fill="#FACC15" />

            {/* Golden Headband / Forehead Tiara */}
            <path
              d="M -32 -16 Q 0 -24 32 -16 L 31 -8 Q 0 -16 -31 -8 Z"
              fill="url(#kavachGold)"
              stroke="#B45309"
              strokeWidth={2}
            />
            {/* Center Ruby Jewel on Tiara */}
            <circle cx="0" cy="-14" r="5" fill="#DC2626" stroke="#FEF08A" strokeWidth={1.5} />

            {/* Celestial Golden Earrings (Kundal) */}
            <g transform={`translate(${-34 * facing} 12)`}>
              <circle cx="0" cy="0" r="8" fill="#FACC15" stroke="#B45309" strokeWidth={2} />
              <circle cx="0" cy="0" r="4" fill="#FEF08A" />
              <polygon points="-3,8 3,8 0,16" fill="#FACC15" />
            </g>
            <g transform={`translate(${34 * facing} 12)`}>
              <circle cx="0" cy="0" r="8" fill="#FACC15" stroke="#B45309" strokeWidth={2} />
              <circle cx="0" cy="0" r="4" fill="#FEF08A" />
              <polygon points="-3,8 3,8 0,16" fill="#FACC15" />
            </g>

            {/* Sacred Warrior Red Tilak */}
            <path d="M -3 -12 L 3 -12 L 0 5 Z" fill="#DC2626" />
            <circle cx="0" cy="8" r="2.5" fill="#FACC15" />
          </g>
        )}

        {/* Sage Jatta (High Ascetic Hair Knot) & Long White Beard */}
        {isSage && (
          <g>
            {/* High Jatta Knot */}
            <path d="M -22 -35 Q 0 -68 22 -35 Z" fill="#4B5563" stroke="#1F2937" strokeWidth={3} />
            <circle cx="0" cy="-46" r="7" fill="#78350F" stroke="#F59E0B" strokeWidth={2} />

            {/* Sacred Tripundra (Three White Ash Lines on Forehead) */}
            <line x1="-16" y1="-18" x2="16" y2="-18" stroke="#FFFFFF" strokeWidth={2} strokeLinecap="round" opacity={0.9} />
            <line x1="-16" y1="-14" x2="16" y2="-14" stroke="#FFFFFF" strokeWidth={2} strokeLinecap="round" opacity={0.9} />
            <line x1="-16" y1="-10" x2="16" y2="-10" stroke="#FFFFFF" strokeWidth={2} strokeLinecap="round" opacity={0.9} />
            <circle cx="0" cy="-14" r="2.5" fill="#DC2626" />

            {/* Massive Flowing Silver/White Beard */}
            <path
              d={`M -28 14 Q -35 55 0 95 Q 35 55 28 14 Q 18 22 0 22 Q -18 22 -28 14 Z`}
              fill="#F3F4F6"
              stroke="#D1D5DB"
              strokeWidth={3}
            />
            {/* Beard Texture Lines */}
            <path d="M -12 25 Q -15 60 0 85" stroke="#9CA3AF" strokeWidth={2} fill="none" />
            <path d="M 0 25 Q 0 65 0 90" stroke="#9CA3AF" strokeWidth={2.5} fill="none" />
            <path d="M 12 25 Q 15 60 0 85" stroke="#9CA3AF" strokeWidth={2} fill="none" />
            {/* Mustache */}
            <path d="M -20 18 Q 0 12 0 22 Q 0 12 20 18 Q 0 26 -20 18 Z" fill="#E5E7EB" stroke="#9CA3AF" strokeWidth={2} />
          </g>
        )}

        {/* Scientist Parted Dark Hair & Handlebar Mustache */}
        {isScientist && (
          <g>
            {/* Parted Sleek Dark Hair */}
            <path
              d="M -32 -20 Q -34 -52 0 -54 Q 34 -52 32 -20 Q 24 -40 0 -42 Q -24 -40 -32 -20 Z"
              fill="#18181B"
              stroke="#09090B"
              strokeWidth={2}
            />
            {/* Center Hair Parting */}
            <path d="M 0 -54 Q 0 -44 2 -40" stroke="#3F3F46" strokeWidth={2.5} fill="none" />
            {/* Sideburns */}
            <rect x="-31" y="-20" width="5" height="24" rx="2" fill="#18181B" />
            <rect x="26" y="-20" width="5" height="24" rx="2" fill="#18181B" />

            {/* Styled Dark Handlebar Mustache */}
            <path
              d={`M -22 18 Q -10 14 0 20 Q 10 14 22 18 Q 18 24 10 22 Q 0 22 -10 22 Q -18 24 -22 18 Z`}
              fill="#18181B"
              stroke="#09090B"
              strokeWidth={2}
            />
          </g>
        )}

        {/* Eyes & Eyebrows */}
        {blink ? (
          // Blinking Slit
          <g>
            <path d={`M ${-22 * facing} 2 Q ${-12 * facing} -2 ${-2 * facing} 2`} stroke="#171126" strokeWidth={4} fill="none" strokeLinecap="round" />
            <path d={`M ${2 * facing} 2 Q ${12 * facing} -2 ${22 * facing} 2`} stroke="#171126" strokeWidth={4} fill="none" strokeLinecap="round" />
          </g>
        ) : (
          // Almond Shaped Expressive Eyes
          <g>
            {/* Left Eye */}
            <path
              d={`M ${-23 * facing} 2 Q ${-12 * facing} -6 ${-3 * facing} 2 Q ${-12 * facing} 8 ${-23 * facing} 2 Z`}
              fill="#FFFFFF"
              stroke="#171126"
              strokeWidth={2.5}
            />
            <circle cx={-12 * facing} cy={2} r={5} fill="#451A03" />
            <circle cx={-12 * facing} cy={2} r={2.8} fill="#050308" />
            <circle cx={-14 * facing} cy={0} r={1.5} fill="#FFFFFF" />

            {/* Right Eye */}
            <path
              d={`M ${3 * facing} 2 Q ${12 * facing} -6 ${23 * facing} 2 Q ${12 * facing} 8 ${3 * facing} 2 Z`}
              fill="#FFFFFF"
              stroke="#171126"
              strokeWidth={2.5}
            />
            <circle cx={12 * facing} cy={2} r={5} fill="#451A03" />
            <circle cx={12 * facing} cy={2} r={2.8} fill="#050308" />
            <circle cx={10 * facing} cy={0} r={1.5} fill="#FFFFFF" />

            {/* Arched Expressive Eyebrows */}
            {mood === "determined" ? (
              // Sharp warrior focus
              <g>
                <path d={`M ${-25 * facing} -6 L ${-4 * facing} -2`} stroke="#171126" strokeWidth={4.5} strokeLinecap="round" />
                <path d={`M ${4 * facing} -2 L ${25 * facing} -6`} stroke="#171126" strokeWidth={4.5} strokeLinecap="round" />
              </g>
            ) : (
              // Calm / serene sage
              <g>
                <path d={`M ${-24 * facing} -4 Q ${-12 * facing} -10 ${-4 * facing} -4`} stroke="#171126" strokeWidth={3.5} fill="none" strokeLinecap="round" />
                <path d={`M ${4 * facing} -4 Q ${12 * facing} -10 ${24 * facing} -4`} stroke="#171126" strokeWidth={3.5} fill="none" strokeLinecap="round" />
              </g>
            )}
          </g>
        )}

        {/* Clean Chiseled Nose */}
        <path d={`M 0 -2 L ${3 * facing} 14 L -2 16`} stroke="#B45309" strokeWidth={2.5} fill="none" strokeLinecap="round" strokeLinejoin="round" />

        {/* Dynamic Lip-Sync Mouth */}
        {!isSage && (
          <g transform="translate(0 28)">
            {mouthOpen > 0.15 ? (
              // Open speaking mouth synced to audio
              <g>
                <ellipse cx="0" cy="0" rx={10} ry={Math.max(4, mouthOpen * 14)} fill="#581C1A" stroke="#260807" strokeWidth={2.5} />
                {/* Teeth accent */}
                <rect x="-6" y={-Math.max(3, mouthOpen * 10)} width="12" height="4" fill="#FFFFFF" rx="1" />
                {/* Tongue accent */}
                <ellipse cx="0" cy={Math.max(2, mouthOpen * 8)} rx="6" ry="3" fill="#DC2626" />
              </g>
            ) : (
              // Closed confident warrior smile
              <path d="M -9 0 Q 0 4 9 0" stroke="#78350F" strokeWidth={3.5} fill="none" strokeLinecap="round" />
            )}
          </g>
        )}
      </g>
    </g>
  );
};
