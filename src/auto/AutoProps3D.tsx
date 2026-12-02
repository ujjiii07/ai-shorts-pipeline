import type React from "react";
import { Easing, interpolate } from "remotion";
import * as THREE from "three";
import {
  createBannerTexture,
  FireballExplosion3D,
  SteamLocomotive3D,
  useDisposableTexture,
} from "../railroad/RailroadProps3D";
import type { AutoBeatProp } from "./types";

const ArchBridgeProp: React.FC<{
  pos: [number, number, number];
  scale: number;
  progress: number;
  action: AutoBeatProp["action"];
}> = ({ pos, scale, progress, action }) => {
  const gapFlex =
    action === "flex_gap"
      ? interpolate(progress, [0, 0.5, 1], [0.22, 0.04, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0.12;

  return (
    <group position={pos} scale={[scale, scale, scale]}>
      {/* Twin steel arch deck girders spanning deep chasm */}
      <mesh position={[0, 1.35, 0]}>
        <boxGeometry args={[11.2, 0.28, 1.4]} />
        <meshStandardMaterial color="#334155" metalness={0.55} roughness={0.4} />
      </mesh>
      {/* Expansion gap split plates */}
      <mesh position={[-0.45 - gapFlex, 1.54, 0]}>
        <boxGeometry args={[0.75, 0.14, 1.35]} />
        <meshStandardMaterial color="#FACC15" metalness={0.6} roughness={0.35} />
      </mesh>
      <mesh position={[0.45 + gapFlex, 1.54, 0]}>
        <boxGeometry args={[0.75, 0.14, 1.35]} />
        <meshStandardMaterial color="#FACC15" metalness={0.6} roughness={0.35} />
      </mesh>
      {/* Parabolic arch ribs anchored deep into canyon cliffs */}
      {[-3.6, -2.0, 2.0, 3.6].map((vx) => (
        <mesh
          key={vx}
          position={[vx, 0.25, 0]}
          rotation={[0, 0, vx < 0 ? 0.42 : -0.42]}
        >
          <boxGeometry args={[0.24, 3.0, 1.15]} />
          <meshStandardMaterial color="#475569" metalness={0.5} roughness={0.45} />
        </mesh>
      ))}
    </group>
  );
};

const WarshipGalleon3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  progress: number;
  frame: number;
  action: AutoBeatProp["action"];
  accent: string;
}> = ({ pos, rotY, scale, progress, frame, action, accent }) => {
  const isSail = action === "sail";
  const isTiltTest = action === "tilt_test" || action === "rock";
  const isSink = action === "sink";
  const isSubmerged = action === "submerged";

  const glideX = isSail
    ? interpolate(progress, [0, 1], [-1.1, 1.1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;

  const waveBob = isSubmerged
    ? -0.95 + Math.sin(frame * 0.08) * 0.04
    : isSink
      ? interpolate(progress, [0, 0.25, 1], [0.05, -0.15, -1.12], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.in(Easing.quad),
        })
      : Math.sin(frame * 0.14) * 0.07;

  const heelZ = isSubmerged
    ? 0.62
    : isSink
      ? interpolate(progress, [0, 0.2, 0.75, 1], [0.05, 0.36, 0.78, 0.96], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : isTiltTest
        ? Math.sin(progress * Math.PI * 5.5) * 0.44
        : Math.sin(frame * 0.11) * 0.045;

  const pitchX = isSink
    ? interpolate(progress, [0, 0.4, 1], [0, 0.1, 0.28], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : Math.cos(frame * 0.12) * 0.025;

  const splashScale = isSink
    ? interpolate(progress, [0.15, 0.95], [0.55, 1.35], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : isTiltTest
      ? 1.0 + Math.abs(Math.sin(progress * Math.PI * 5.5)) * 0.22
      : 0.85;

  return (
    <group position={[pos[0] + glideX, pos[1], pos[2]]}>
      {/* Animated waterline wake / foam ring */}
      <mesh
        position={[0, 0.04, 0]}
        rotation={[-Math.PI / 2, 0, rotY]}
        scale={[splashScale, splashScale * 0.6, 1]}
      >
        <ringGeometry args={[1.65 * scale, 2.25 * scale, 28]} />
        <meshBasicMaterial
          color="#E0F2FE"
          transparent
          opacity={isSink ? 0.78 : 0.42}
        />
      </mesh>

      {/* Main warship body tilting & sinking around waterline */}
      <group
        position={[0, waveBob, 0]}
        rotation={[pitchX, rotY, heelZ]}
        scale={[scale, scale, scale]}
      >
        {/* Lower oak keel hull */}
        <mesh position={[0, 0.35, 0]} castShadow>
          <boxGeometry args={[1.45, 0.75, 4.4]} />
          <meshStandardMaterial color="#451A03" roughness={0.82} />
        </mesh>
        {/* Upper gun-deck hull (rich oak wood) */}
        <mesh position={[0, 0.95, 0]} castShadow>
          <boxGeometry args={[1.62, 0.72, 4.75]} />
          <meshStandardMaterial color="#78350F" roughness={0.74} />
        </mesh>
        {/* Tapered ship bow prow (front) */}
        <mesh position={[0, 0.78, 2.68]} rotation={[0, Math.PI / 4, 0]} castShadow>
          <boxGeometry args={[1.15, 1.05, 1.15]} />
          <meshStandardMaterial color="#78350F" roughness={0.75} />
        </mesh>
        {/* Bowsprit spar pointing forward */}
        <mesh position={[0, 1.48, 3.65]} rotation={[1.22, 0, 0]}>
          <cylinderGeometry args={[0.05, 0.09, 2.2, 8]} />
          <meshStandardMaterial color="#5C3A21" roughness={0.8} />
        </mesh>

        {/* Towering ornate gilded stern castle (rear) */}
        <mesh position={[0, 1.62, -1.68]} castShadow>
          <boxGeometry args={[1.56, 1.15, 1.45]} />
          <meshStandardMaterial color="#92400E" roughness={0.68} />
        </mesh>
        {/* Royal gold stern gallery trim & glowing cabin windows */}
        <mesh position={[0, 2.22, -1.68]}>
          <boxGeometry args={[1.64, 0.14, 1.52]} />
          <meshStandardMaterial color="#FACC15" metalness={0.75} roughness={0.25} />
        </mesh>
        <mesh position={[0, 1.68, -2.42]}>
          <boxGeometry args={[1.15, 0.56, 0.08]} />
          <meshStandardMaterial
            color="#FEF08A"
            emissive="#F59E0B"
            emissiveIntensity={0.8}
          />
        </mesh>

        {/* Double gun-deck bronze cannon ports along both sides */}
        {[-1.35, -0.65, 0.05, 0.75, 1.45].map((cz) => (
          <group key={cz}>
            {[-0.84, 0.84].map((sx) => (
              <group key={sx}>
                {/* Lower gunport */}
                <mesh position={[sx, 0.68, cz]} rotation={[0, 0, Math.PI / 2]}>
                  <cylinderGeometry args={[0.07, 0.09, 0.24, 8]} />
                  <meshStandardMaterial color="#D97706" metalness={0.8} roughness={0.28} />
                </mesh>
                {/* Upper gunport (added 2nd gun deck!) */}
                <mesh position={[sx, 1.06, cz]} rotation={[0, 0, Math.PI / 2]}>
                  <cylinderGeometry args={[0.07, 0.09, 0.24, 8]} />
                  <meshStandardMaterial color="#F59E0B" metalness={0.82} roughness={0.24} />
                </mesh>
              </group>
            ))}
          </group>
        ))}

        {/* Golden hull stripe */}
        <mesh position={[0, 1.28, 0.1]}>
          <boxGeometry args={[1.68, 0.1, 4.6]} />
          <meshStandardMaterial color={accent} metalness={0.7} roughness={0.3} />
        </mesh>

        {/* 3 Masts with cross yardarms, billowing white sails & top pennants */}
        {[
          { mz: 1.45, h: 3.1, sw: 1.5, sh: 1.35 },
          { mz: 0.05, h: 3.85, sw: 1.9, sh: 1.65 },
          { mz: -1.45, h: 2.85, sw: 1.25, sh: 1.15 },
        ].map((m, idx) => (
          <group key={idx} position={[0, 1.3, m.mz]}>
            {/* Vertical wooden mast */}
            <mesh position={[0, m.h * 0.5, 0]}>
              <cylinderGeometry args={[0.06, 0.1, m.h, 8]} />
              <meshStandardMaterial color="#451A03" roughness={0.85} />
            </mesh>
            {/* Crow's nest */}
            <mesh position={[0, m.h * 0.74, 0]}>
              <cylinderGeometry args={[0.22, 0.16, 0.16, 10]} />
              <meshStandardMaterial color="#78350F" roughness={0.8} />
            </mesh>
            {/* Horizontal yardarm */}
            <mesh position={[0, m.h * 0.58, 0]} rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.04, 0.04, m.sw + 0.3, 6]} />
              <meshStandardMaterial color="#5C3A21" />
            </mesh>
            {/* Billowing cream square sail */}
            <mesh position={[0, m.h * 0.42, 0.12]} rotation={[0.14, 0, 0]}>
              <boxGeometry args={[m.sw, m.sh, 0.08]} />
              <meshStandardMaterial color="#FFFBEB" roughness={0.9} />
            </mesh>
            {/* Royal Navy / Swedish blue-gold pennant flag */}
            <mesh
              position={[0.35 + Math.sin(frame * 0.25 + idx) * 0.05, m.h - 0.18, 0]}
              rotation={[0, Math.sin(frame * 0.22 + idx) * 0.18, 0]}
            >
              <boxGeometry args={[0.72, 0.26, 0.03]} />
              <meshStandardMaterial color={idx === 1 ? "#FACC15" : "#0284C7"} />
            </mesh>
          </group>
        ))}
      </group>
    </group>
  );
};

const ModernShip3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  progress: number;
  frame: number;
  action: AutoBeatProp["action"];
  accent: string;
}> = ({ pos, rotY, scale, progress, frame, action, accent }) => {
  const isSink = action === "sink";
  const isTilt = action === "tilt_test" || action === "rock";
  const waveY = isSink
    ? interpolate(progress, [0, 1], [0.05, -1.9], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
    : Math.sin(frame * 0.12) * 0.06;
  const tiltZ = isSink
    ? interpolate(progress, [0, 1], [0.04, 0.85], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
    : isTilt
      ? Math.sin(progress * Math.PI * 5) * 0.36
      : 0;

  return (
    <group position={pos} rotation={[0, rotY, tiltZ]} scale={[scale, scale, scale]}>
      <group position={[0, waveY, 0]}>
        <mesh position={[0, 0.45, 0]} castShadow>
          <boxGeometry args={[1.5, 0.85, 5.2]} />
          <meshStandardMaterial color="#0F172A" roughness={0.5} metalness={0.35} />
        </mesh>
        <mesh position={[0, 1.15, -0.2]} castShadow>
          <boxGeometry args={[1.38, 0.72, 4.1]} />
          <meshStandardMaterial color="#F8FAFC" roughness={0.45} />
        </mesh>
        {[-1.0, 0.0, 1.0].map((fz) => (
          <group key={fz} position={[0, 1.85, fz]}>
            <mesh>
              <cylinderGeometry args={[0.2, 0.24, 0.85, 12]} />
              <meshStandardMaterial color={accent} roughness={0.4} />
            </mesh>
            <mesh position={[0, 0.38, 0]}>
              <cylinderGeometry args={[0.21, 0.21, 0.16, 12]} />
              <meshStandardMaterial color="#0F172A" />
            </mesh>
          </group>
        ))}
      </group>
    </group>
  );
};

const StoryBanner3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  label: string;
  subLabel: string;
  accent: string;
  pulseScale: number;
}> = ({ pos, rotY, scale, label, subLabel, accent, pulseScale }) => {
  const bannerTex = useDisposableTexture(
    () => createBannerTexture(label, subLabel, accent, "#FACC15"),
    [label, subLabel, accent]
  );

  return (
    <group
      position={pos}
      rotation={[0, rotY, 0]}
      scale={[scale * pulseScale, scale * pulseScale, scale * pulseScale]}
    >
      {/* Twin wooden posts */}
      {[-1.05, 1.05].map((px) => (
        <mesh key={px} position={[px, 1.2, 0]}>
          <cylinderGeometry args={[0.07, 0.09, 2.4, 8]} />
          <meshStandardMaterial color="#5C3A21" roughness={0.85} />
        </mesh>
      ))}
      {/* Signboard */}
      <mesh position={[0, 1.95, 0.05]}>
        <boxGeometry args={[2.55, 1.15, 0.12]} />
        <meshStandardMaterial map={bannerTex} roughness={0.45} />
      </mesh>
    </group>
  );
};

const BalanceScale3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  progress: number;
  action: AutoBeatProp["action"];
  accent: string;
}> = ({ pos, rotY, scale, progress, action, accent }) => {
  const tilt =
    action === "tip_over" || action === "tilt_test" || action === "shake"
      ? interpolate(progress, [0, 0.45, 1], [0.05, -0.35, -0.52], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : Math.sin(progress * Math.PI * 2) * 0.18;

  return (
    <group position={pos} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
      {/* Pedestal base & pillar */}
      <mesh position={[0, 0.15, 0]}>
        <boxGeometry args={[1.4, 0.3, 0.8]} />
        <meshStandardMaterial color="#334155" metalness={0.5} roughness={0.4} />
      </mesh>
      <mesh position={[0, 1.35, 0]}>
        <cylinderGeometry args={[0.1, 0.14, 2.4, 12]} />
        <meshStandardMaterial color="#FACC15" metalness={0.75} roughness={0.25} />
      </mesh>
      {/* Tilting crossbar + cannon weights */}
      <group position={[0, 2.45, 0]} rotation={[0, 0, tilt]}>
        <mesh>
          <boxGeometry args={[2.8, 0.14, 0.18]} />
          <meshStandardMaterial color="#F59E0B" metalness={0.7} roughness={0.3} />
        </mesh>
        {/* Heavy red weight on high/overloaded side */}
        <mesh position={[-1.15, -0.45, 0]}>
          <cylinderGeometry args={[0.42, 0.42, 0.55, 12]} />
          <meshStandardMaterial color="#DC2626" metalness={0.55} roughness={0.35} />
        </mesh>
        {/* Lighter weight on opposite side */}
        <mesh position={[1.15, -0.32, 0]}>
          <cylinderGeometry args={[0.26, 0.26, 0.32, 12]} />
          <meshStandardMaterial color={accent} metalness={0.55} roughness={0.35} />
        </mesh>
      </group>
    </group>
  );
};

const CannonBattery3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  pulseScale: number;
  shakeOffset: number;
}> = ({ pos, rotY, scale, pulseScale, shakeOffset }) => (
  <group
    position={[pos[0] + shakeOffset, pos[1], pos[2]]}
    rotation={[0, rotY, 0]}
    scale={[scale * pulseScale, scale * pulseScale, scale * pulseScale]}
  >
    {[-0.85, 0.85].map((cx) => (
      <group key={cx} position={[cx, 0, 0]}>
        {/* Wooden naval carriage */}
        <mesh position={[0, 0.34, 0]}>
          <boxGeometry args={[0.62, 0.42, 1.0]} />
          <meshStandardMaterial color="#78350F" roughness={0.8} />
        </mesh>
        {/* Bronze cannon barrel */}
        <mesh position={[0, 0.68, 0.12]} rotation={[Math.PI / 2 - 0.08, 0, 0]}>
          <cylinderGeometry args={[0.14, 0.22, 1.35, 14]} />
          <meshStandardMaterial color="#D97706" metalness={0.82} roughness={0.26} />
        </mesh>
        {/* Carriage wheels */}
        {[-0.36, 0.36].map((wx) => (
          <mesh key={wx} position={[wx, 0.2, 0.25]} rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.2, 0.2, 0.08, 10]} />
            <meshStandardMaterial color="#1E293B" />
          </mesh>
        ))}
      </group>
    ))}
    {/* Stacked cannonballs */}
    {[
      [-0.16, 0.16, 0.65],
      [0.16, 0.16, 0.65],
      [0, 0.4, 0.65],
    ].map(([bx, by, bz], i) => (
      <mesh key={i} position={[bx, by, bz]}>
        <sphereGeometry args={[0.16, 12, 12]} />
        <meshStandardMaterial color="#1E293B" metalness={0.7} roughness={0.35} />
      </mesh>
    ))}
  </group>
);

const PlantedFootAura3D: React.FC<{
  pos: [number, number, number];
  scale: number;
  pulseScale: number;
  frame: number;
}> = ({ pos, scale, pulseScale, frame }) => (
  <group position={pos} scale={[scale, scale, scale]}>
    {/* Golden carved stone pedestal */}
    <mesh position={[0, 0.18, 0]}>
      <cylinderGeometry args={[1.0, 1.25, 0.36, 16]} />
      <meshStandardMaterial color="#D97706" metalness={0.45} roughness={0.4} />
    </mesh>
    {/* Expanding sacred aura rings */}
    {[0, 1].map((i) => {
      const p = ((frame * 0.025 + i * 0.5) % 1);
      return (
        <mesh
          key={i}
          position={[0, 0.38, 0]}
          rotation={[-Math.PI / 2, 0, 0]}
          scale={[1 + p * 0.85, 1 + p * 0.85, 1]}
        >
          <ringGeometry args={[0.9, 1.08, 28]} />
          <meshBasicMaterial color="#FACC15" transparent opacity={0.85 * (1 - p)} />
        </mesh>
      );
    })}
    {/* Glowing golden footprint emblem */}
    <mesh position={[0, 0.4, 0]} scale={[pulseScale, 1, pulseScale]}>
      <boxGeometry args={[0.45, 0.12, 0.85]} />
      <meshStandardMaterial color="#FEF08A" emissive="#F59E0B" emissiveIntensity={1.5} />
    </mesh>
  </group>
);

const YagnaFireAltar3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  frame: number;
}> = ({ pos, rotY, scale, frame }) => {
  const flicker1 = 1 + Math.sin(frame * 0.42) * 0.16;
  const flicker2 = 1 + Math.cos(frame * 0.55) * 0.2;
  return (
    <group position={pos} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
      {/* Stepped terracotta brick Havan Kund tiers */}
      <mesh position={[0, 0.18, 0]}>
        <boxGeometry args={[2.1, 0.36, 2.1]} />
        <meshStandardMaterial color="#9A3412" roughness={0.78} />
      </mesh>
      <mesh position={[0, 0.48, 0]}>
        <boxGeometry args={[1.65, 0.28, 1.65]} />
        <meshStandardMaterial color="#C2410C" roughness={0.72} />
      </mesh>
      <mesh position={[0, 0.72, 0]}>
        <boxGeometry args={[1.25, 0.22, 1.25]} />
        <meshStandardMaterial color="#F59E0B" metalness={0.55} roughness={0.32} />
      </mesh>
      {/* Glowing ember bed */}
      <mesh position={[0, 0.84, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[0.92, 0.92]} />
        <meshBasicMaterial color="#EA580C" />
      </mesh>
      {/* Organic layered sacred Agni flame petals anchored into ember bed */}
      <mesh position={[0, 1.24, 0]} scale={[0.92, 1.55 * flicker1, 0.92]}>
        <sphereGeometry args={[0.38, 14, 14]} />
        <meshBasicMaterial color="#F97316" />
      </mesh>
      <mesh position={[0.12, 1.2, 0.08]} scale={[0.72, 1.35 * flicker2, 0.72]}>
        <sphereGeometry args={[0.3, 14, 14]} />
        <meshBasicMaterial color="#FACC15" />
      </mesh>
      <mesh position={[-0.1, 1.15, 0.1]} scale={[0.58, 1.2 * flicker1, 0.58]}>
        <sphereGeometry args={[0.25, 12, 12]} />
        <meshBasicMaterial color="#FEF08A" />
      </mesh>
      {/* Rising sacred glow particles */}
      {[0, 1, 2, 3].map((i) => {
        const rise = ((frame * 0.04 + i * 0.25) % 1);
        return (
          <mesh
            key={i}
            position={[Math.sin(i * 2.1 + frame * 0.1) * 0.28, 1.3 + rise * 1.4, Math.cos(i * 1.7) * 0.22]}
          >
            <sphereGeometry args={[0.055 * (1 - rise * 0.5), 6, 6]} />
            <meshBasicMaterial color="#FDE047" />
          </mesh>
        );
      })}
    </group>
  );
};

const CopperKalash3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  progress: number;
  frame: number;
  action: AutoBeatProp["action"];
}> = ({ pos, rotY, scale, progress, frame, action }) => {
  // 'static' = upright Tamra Jal vessel infused overnight with glowing copper ions
  if (action === "static") {
    return (
      <group position={pos} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
        {/* Brass pedestal tray */}
        <mesh position={[0, 0.14, 0]}>
          <cylinderGeometry args={[0.88, 1.04, 0.28, 20]} />
          <meshStandardMaterial color="#D97706" roughness={0.45} metalness={0.35} />
        </mesh>
        {/* Upright gleaming copper Kalash vessel */}
        <mesh position={[0, 0.88, 0]}>
          <sphereGeometry args={[0.6, 22, 22]} />
          <meshStandardMaterial
            color="#EA580C"
            emissive="#9A3412"
            emissiveIntensity={0.28}
            metalness={0.42}
            roughness={0.28}
          />
        </mesh>
        {/* Decorative golden Kalash collar bands */}
        <mesh position={[0, 0.88, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.59, 0.045, 8, 22]} />
          <meshStandardMaterial color="#FACC15" metalness={0.6} roughness={0.25} />
        </mesh>
        <mesh position={[0, 1.46, 0]}>
          <cylinderGeometry args={[0.32, 0.24, 0.34, 16]} />
          <meshStandardMaterial
            color="#F97316"
            emissive="#9A3412"
            emissiveIntensity={0.24}
            metalness={0.45}
            roughness={0.26}
          />
        </mesh>
        <mesh position={[0, 1.64, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.33, 0.055, 8, 20]} />
          <meshStandardMaterial color="#FACC15" metalness={0.65} roughness={0.22} />
        </mesh>
        {/* Glowing purified Tamra Jal surface inside mouth */}
        <mesh position={[0, 1.65, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <circleGeometry args={[0.27, 18]} />
          <meshBasicMaterial color="#38BDF8" />
        </mesh>
        {/* Rising oligodynamic Copper Ions (Cu2+) + purification glow aura */}
        {[0, 1, 2, 3, 4, 5].map((i) => {
          const ang = frame * 0.045 + (i * Math.PI * 2) / 6;
          const rise = ((frame * 0.02 + i * 0.17) % 1) * 1.15;
          return (
            <mesh
              key={i}
              position={[Math.cos(ang) * 0.72, 0.55 + rise, Math.sin(ang) * 0.55]}
            >
              <sphereGeometry args={[0.075, 10, 10]} />
              <meshBasicMaterial color={i % 2 === 0 ? "#FACC15" : "#38BDF8"} />
            </mesh>
          );
        })}
      </group>
    );
  }

  const tilt = interpolate(progress, [0, 0.25, 1], [0.56, 0.72, 0.66], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const ripple = (frame * 0.03) % 1;
  const showPrism = action === "tilt_test";

  // Compute exact world rim mouth -> stone basin hit coordinates so water stream aligns seamlessly
  const pivotX = -0.45;
  const pivotY = 2.02;
  const mouthDist = 0.64;
  const mouthX = pivotX + mouthDist * Math.sin(tilt);
  const mouthY = pivotY + mouthDist * Math.cos(tilt);
  const impactX = 0.44;
  const impactY = 0.28;
  const streamMidX = (mouthX + impactX) * 0.5;
  const streamMidY = (mouthY + impactY) * 0.5;
  const streamLen = Math.hypot(impactX - mouthX, mouthY - impactY);
  const streamAngleZ = Math.atan2(impactX - mouthX, mouthY - impactY);

  return (
    <group position={pos} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
      {/* Warm carved stone basin pedestal */}
      <mesh position={[0, 0.14, 0]}>
        <cylinderGeometry args={[0.92, 1.08, 0.28, 18]} />
        <meshStandardMaterial color="#D97706" roughness={0.5} metalness={0.25} />
      </mesh>
      <mesh position={[impactX, 0.29, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.52, 20]} />
        <meshBasicMaterial color="#0EA5E9" transparent opacity={0.55} />
      </mesh>
      {/* Sculpted brass pouring stand column supporting the Kalash (never floating in mid-air) */}
      <mesh position={[pivotX, 1.05, 0]}>
        <cylinderGeometry args={[0.1, 0.16, 1.85, 12]} />
        <meshStandardMaterial color="#B45309" metalness={0.45} roughness={0.38} />
      </mesh>
      <mesh position={[pivotX, 1.88, 0]}>
        <torusGeometry args={[0.38, 0.06, 8, 18]} />
        <meshStandardMaterial color="#F59E0B" metalness={0.55} roughness={0.3} />
      </mesh>

      {/* Tilted gleaming burnished-copper Kalash vessel */}
      <group position={[pivotX, pivotY, 0]} rotation={[0, 0, -tilt]}>
        <mesh>
          <sphereGeometry args={[0.54, 20, 20]} />
          <meshStandardMaterial
            color="#EA580C"
            emissive="#9A3412"
            emissiveIntensity={0.26}
            metalness={0.42}
            roughness={0.3}
          />
        </mesh>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.535, 0.04, 8, 22]} />
          <meshStandardMaterial color="#FACC15" metalness={0.6} roughness={0.25} />
        </mesh>
        <mesh position={[0, 0.48, 0]}>
          <cylinderGeometry args={[0.28, 0.22, 0.34, 16]} />
          <meshStandardMaterial
            color="#F97316"
            emissive="#9A3412"
            emissiveIntensity={0.22}
            metalness={0.45}
            roughness={0.28}
          />
        </mesh>
        <mesh position={[0, 0.65, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.28, 0.05, 8, 18]} />
          <meshStandardMaterial color="#FACC15" metalness={0.65} roughness={0.22} />
        </mesh>
      </group>

      {/* Seamless translucent water stream + golden sunlight refraction core directly from Kalash rim */}
      <group position={[streamMidX, streamMidY, 0]} rotation={[0, 0, streamAngleZ]}>
        <mesh>
          <cylinderGeometry args={[0.075, 0.145, streamLen, 12]} />
          <meshBasicMaterial color="#38BDF8" transparent opacity={0.84} />
        </mesh>
        <mesh position={[0, 0.04, 0.03]}>
          <cylinderGeometry args={[0.035, 0.065, streamLen * 0.94, 8]} />
          <meshBasicMaterial color="#FEF08A" transparent opacity={0.78} />
        </mesh>
      </group>

      {/* Optical rainbow prism rays fanning downward-right from sunlit water stream on Beat 3 (tilt_test) */}
      {showPrism &&
        [
          { color: "#FB923C", rotZ: 0.62, dx: 0.22, dy: -0.26 },
          { color: "#FACC15", rotZ: 0.78, dx: 0.28, dy: -0.22 },
          { color: "#4ADE80", rotZ: 0.94, dx: 0.34, dy: -0.17 },
          { color: "#38BDF8", rotZ: 1.1, dx: 0.38, dy: -0.12 },
        ].map((ray, idx) => (
          <mesh
            key={idx}
            position={[streamMidX + ray.dx, streamMidY + ray.dy, 0.08]}
            rotation={[0, 0, ray.rotZ]}
          >
            <cylinderGeometry args={[0.012, 0.068, 0.92, 10]} />
            <meshBasicMaterial color={ray.color} transparent opacity={0.5} />
          </mesh>
        ))}

      {/* Concentric water ripples at impact */}
      <mesh position={[impactX, 0.31, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[1 + ripple * 0.7, 1 + ripple * 0.7, 1]}>
        <ringGeometry args={[0.22, 0.32, 20]} />
        <meshBasicMaterial color="#BAE6FD" transparent opacity={0.88 * (1 - ripple)} />
      </mesh>
    </group>
  );
};

const VedicManuscript3D: React.FC<{
  pos: [number, number, number];
  rotY: number;
  scale: number;
  pulseScale: number;
  frame: number;
}> = ({ pos, rotY, scale, pulseScale, frame }) => (
  <group position={pos} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
    {/* Carved wooden Vyasa-peeth book stand cleanly tucked BELOW the crimson spine (y <= 1.12) */}
    <mesh position={[0, 0.54, 0]} rotation={[0, 0, 0.56]}>
      <boxGeometry args={[0.14, 1.18, 0.95]} />
      <meshStandardMaterial color="#78350F" roughness={0.72} />
    </mesh>
    <mesh position={[0, 0.54, 0]} rotation={[0, 0, -0.56]}>
      <boxGeometry args={[0.14, 1.18, 0.95]} />
      <meshStandardMaterial color="#92400E" roughness={0.72} />
    </mesh>
    {/* Horizontal cradle crossbar */}
    <mesh position={[0, 1.08, 0]}>
      <boxGeometry args={[1.55, 0.1, 0.88]} />
      <meshStandardMaterial color="#92400E" roughness={0.68} />
    </mesh>
    {/* Open cream-gold palm leaf Veda folio tilted toward the camera (+Z) */}
    <group position={[0, 1.42, 0.1]} rotation={[0.58, 0, 0]} scale={[pulseScale, pulseScale, pulseScale]}>
      <mesh position={[0, -0.05, 0]}>
        <boxGeometry args={[1.95, 0.06, 1.24]} />
        <meshStandardMaterial color="#991B1B" roughness={0.55} />
      </mesh>
      <mesh position={[-0.48, 0.03, 0]} rotation={[0, 0, 0.14]}>
        <boxGeometry args={[0.92, 0.05, 1.16]} />
        <meshStandardMaterial color="#FEF3C7" emissive="#FDE68A" emissiveIntensity={0.18} roughness={0.5} />
      </mesh>
      <mesh position={[0.48, 0.03, 0]} rotation={[0, 0, -0.14]}>
        <boxGeometry args={[0.92, 0.05, 1.16]} />
        <meshStandardMaterial color="#FEF3C7" emissive="#FDE68A" emissiveIntensity={0.18} roughness={0.5} />
      </mesh>
      {[-0.36, -0.14, 0.08, 0.3].map((lz, i) => (
        <group key={i}>
          <mesh position={[-0.46, 0.09, lz]} rotation={[0, 0, 0.14]}>
            <boxGeometry args={[0.68, 0.025, 0.065]} />
            <meshBasicMaterial color="#B45309" />
          </mesh>
          <mesh position={[0.46, 0.09, lz]} rotation={[0, 0, -0.14]}>
            <boxGeometry args={[0.68, 0.025, 0.065]} />
            <meshBasicMaterial color="#B45309" />
          </mesh>
        </group>
      ))}
    </group>
    {/* Radiant wisdom halo behind Veda stand */}
    <mesh position={[0, 1.98 + Math.sin(frame * 0.08) * 0.06, -0.35]}>
      <ringGeometry args={[0.72, 0.9, 28]} />
      <meshBasicMaterial color="#FACC15" transparent opacity={0.58} />
    </mesh>
  </group>
);

function createEarthTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    // Rich azure ocean base
    const ocean = ctx.createLinearGradient(0, 0, 0, 256);
    ocean.addColorStop(0, "#0369A1");
    ocean.addColorStop(0.5, "#0284C7");
    ocean.addColorStop(1, "#0369A1");
    ctx.fillStyle = ocean;
    ctx.fillRect(0, 0, 512, 256);

    // Stylized sculpted continental silhouettes
    ctx.fillStyle = "#22C55E";
    const drawIsland = (cx: number, cy: number, rx: number, ry: number, rot: number) => {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      ctx.beginPath();
      ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    };
    // Americas
    drawIsland(115, 86, 42, 34, -0.35);
    drawIsland(155, 165, 28, 42, 0.2);
    // Europe & Africa
    drawIsland(270, 74, 34, 22, 0.15);
    drawIsland(278, 138, 36, 44, -0.1);
    // Eurasia & India
    drawIsland(368, 78, 66, 34, 0.08);
    drawIsland(356, 128, 22, 26, 0.12);
    // Australia
    drawIsland(432, 174, 32, 22, -0.2);

    // Subtle soft white atmosphere cloud wisps
    ctx.fillStyle = "rgba(255, 255, 255, 0.36)";
    drawIsland(90, 118, 48, 8, -0.1);
    drawIsland(240, 102, 56, 9, 0.08);
    drawIsland(390, 146, 52, 8, -0.05);

    // Polar ice caps
    ctx.fillStyle = "#E0F2FE";
    ctx.fillRect(0, 0, 512, 18);
    ctx.fillRect(0, 238, 512, 18);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

const EarthGlobe3D: React.FC<{
  pos: [number, number, number];
  scale: number;
  spinAngle: number;
}> = ({ pos, scale, spinAngle }) => {
  const earthTex = useDisposableTexture(createEarthTexture, []);
  return (
    <group position={pos} scale={[scale, scale, scale]}>
      {/* Smooth spinning planet sphere (no protruding geometry) */}
      <mesh rotation={[0.16, spinAngle, 0.08]}>
        <sphereGeometry args={[1.18, 32, 24]} />
        <meshStandardMaterial map={earthTex} roughness={0.52} metalness={0.05} />
      </mesh>
      {/* Delicate outer atmospheric limb halo */}
      <mesh>
        <sphereGeometry args={[1.25, 28, 22]} />
        <meshBasicMaterial color="#BAE6FD" transparent opacity={0.18} />
      </mesh>
    </group>
  );
};

export const AutoPropRenderer: React.FC<{
  readonly prop: AutoBeatProp;
  readonly progress: number;
  readonly frame: number;
}> = ({ prop, progress, frame }) => {
  const x = prop.x ?? 0;
  const y = prop.y ?? 0;
  const z = prop.z ?? -2;
  const scale = prop.scale ?? 1;
  const rotY = ((prop.rotYDeg ?? 0) * Math.PI) / 180;
  const action = prop.action ?? "static";
  const accent = prop.accentColor ?? "#FACC15";

  const pulseScale =
    action === "pulse" ? 1 + Math.sin(progress * Math.PI * 6) * 0.08 : 1;
  const spinAngle =
    action === "spin" ? progress * Math.PI * 4 : frame * 0.025;
  const shakeOffset =
    action === "shake" ? Math.sin(frame * 1.9) * 0.09 : 0;

  if (prop.kind === "arch_bridge") {
    return (
      <ArchBridgeProp
        pos={[x + shakeOffset, y, z]}
        scale={scale}
        progress={progress}
        action={action}
      />
    );
  }

  if (prop.kind === "steam_locomotive") {
    const driveX =
      action === "drive_across"
        ? interpolate(progress, [0, 1], [-6.5, 4.5], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          })
        : 0;
    return (
      <SteamLocomotive3D
        position={[x + driveX + shakeOffset, y, z]}
        rotation={[0, action === "drive_across" ? Math.PI / 2 : rotY, 0]}
        scale={scale * 0.65}
        smokePhase={(frame * 0.03) % 1}
        wheelSpin={frame * 0.28}
      />
    );
  }

  if (prop.kind === "explosion_cloud") {
    const burst = Math.max(0.15, Math.min(1, progress));
    return (
      <FireballExplosion3D
        position={[x, y, z]}
        progress={burst}
        scale={scale}
      />
    );
  }

  if (prop.kind === "steel_truss_crane") {
    const swing = Math.sin(progress * Math.PI * 2) * 0.25;
    return (
      <group position={[x, y, z]} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
        <mesh position={[0, 1.8, 0]}>
          <boxGeometry args={[0.22, 3.6, 0.22]} />
          <meshStandardMaterial color="#B45309" roughness={0.5} metalness={0.4} />
        </mesh>
        <mesh position={[1.1, 3.2, 0]} rotation={[0, 0, -0.35]}>
          <boxGeometry args={[2.6, 0.16, 0.16]} />
          <meshStandardMaterial color="#D97706" roughness={0.45} metalness={0.4} />
        </mesh>
        <mesh position={[2.0 + swing, 2.2, 0]}>
          <boxGeometry args={[0.85, 0.26, 0.26]} />
          <meshStandardMaterial color={accent} roughness={0.35} metalness={0.5} />
        </mesh>
      </group>
    );
  }

  if (prop.kind === "divine_chakra") {
    return (
      <group
        position={[x, y + 1.8, z]}
        rotation={[0, 0, spinAngle]}
        scale={[scale * pulseScale, scale * pulseScale, scale * pulseScale]}
      >
        <mesh>
          <torusGeometry args={[1.05, 0.12, 12, 24]} />
          <meshStandardMaterial
            color="#FACC15"
            emissive="#F59E0B"
            emissiveIntensity={1.6}
          />
        </mesh>
        {Array.from({ length: 12 }).map((_, i) => {
          const ang = (i / 12) * Math.PI * 2;
          return (
            <mesh
              key={i}
              position={[Math.cos(ang) * 1.25, Math.sin(ang) * 1.25, 0]}
              rotation={[0, 0, ang]}
            >
              <coneGeometry args={[0.14, 0.36, 4]} />
              <meshStandardMaterial color="#FEF08A" emissive="#F59E0B" />
            </mesh>
          );
        })}
      </group>
    );
  }

  if (prop.kind === "rocket") {
    const launchY =
      action === "launch"
        ? interpolate(progress, [0, 1], [0, 5.5], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.in(Easing.cubic),
          })
        : 0;
    return (
      <group
        position={[x + shakeOffset, y + 1.4 + launchY, z]}
        scale={[scale, scale, scale]}
      >
        <mesh>
          <cylinderGeometry args={[0.42, 0.5, 2.1, 16]} />
          <meshStandardMaterial color="#F8FAFC" metalness={0.45} roughness={0.35} />
        </mesh>
        <mesh position={[0, 1.4, 0]}>
          <coneGeometry args={[0.43, 0.9, 16]} />
          <meshStandardMaterial color="#EF4444" roughness={0.4} />
        </mesh>
        <mesh position={[0, -1.3, 0]}>
          <coneGeometry args={[0.32, 0.95 + Math.sin(frame * 1.6) * 0.2, 12]} />
          <meshBasicMaterial color="#FB923C" />
        </mesh>
      </group>
    );
  }

  if (prop.kind === "gear_system") {
    return (
      <group position={[x, y + 1.6, z]} scale={[scale, scale, scale]}>
        <mesh rotation={[0, 0, spinAngle]}>
          <torusGeometry args={[0.9, 0.22, 8, 12]} />
          <meshStandardMaterial color={accent} metalness={0.7} roughness={0.3} />
        </mesh>
        <mesh position={[1.45, -0.35, 0]} rotation={[0, 0, -spinAngle * 1.4]}>
          <torusGeometry args={[0.6, 0.18, 8, 10]} />
          <meshStandardMaterial color="#94A3B8" metalness={0.7} roughness={0.3} />
        </mesh>
      </group>
    );
  }

  if (prop.kind === "atom_model") {
    return (
      <group position={[x, y + 1.8, z]} scale={[scale * pulseScale, scale * pulseScale, scale * pulseScale]}>
        <mesh>
          <sphereGeometry args={[0.38, 16, 16]} />
          <meshStandardMaterial color="#38BDF8" emissive="#0284C7" emissiveIntensity={1.2} />
        </mesh>
        {[0.5, -0.5, 1.55].map((tilt, i) => (
          <mesh key={i} rotation={[tilt, spinAngle * (i % 2 === 0 ? 1 : -1), i * 0.7]}>
            <torusGeometry args={[1.2, 0.05, 8, 32]} />
            <meshBasicMaterial color={accent} />
          </mesh>
        ))}
      </group>
    );
  }

  if (prop.kind === "earth_globe") {
    return (
      <EarthGlobe3D
        pos={[x, y + 1.55, z]}
        scale={scale}
        spinAngle={spinAngle}
      />
    );
  }

  if (prop.kind === "sports_ball") {
    return (
      <group position={[x, y + 0.75 + Math.abs(Math.sin(spinAngle * 2.4)) * 0.25, z]} rotation={[spinAngle * 0.9, rotY + spinAngle * 1.2, 0]} scale={[scale, scale, scale]}>
        <mesh>
          <sphereGeometry args={[0.72, 24, 24]} />
          <meshStandardMaterial color="#F8FAFC" roughness={0.35} />
        </mesh>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.71, 0.045, 8, 28]} />
          <meshStandardMaterial color="#0F172A" />
        </mesh>
        <mesh rotation={[0, Math.PI / 2, 0]}>
          <torusGeometry args={[0.71, 0.045, 8, 28]} />
          <meshStandardMaterial color="#0F172A" />
        </mesh>
      </group>
    );
  }

  if (prop.kind === "stadium_goal") {
    return (
      <group position={[x, y, z]} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
        <mesh position={[-1.4, 1.1, 0]}>
          <cylinderGeometry args={[0.07, 0.07, 2.2, 10]} />
          <meshStandardMaterial color="#F8FAFC" />
        </mesh>
        <mesh position={[1.4, 1.1, 0]}>
          <cylinderGeometry args={[0.07, 0.07, 2.2, 10]} />
          <meshStandardMaterial color="#F8FAFC" />
        </mesh>
        <mesh position={[0, 2.2, 0]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.07, 0.07, 2.86, 10]} />
          <meshStandardMaterial color="#F8FAFC" />
        </mesh>
      </group>
    );
  }

  if (prop.kind === "warship_galleon") {
    return (
      <WarshipGalleon3D
        pos={[x + shakeOffset, y, z]}
        rotY={rotY}
        scale={scale}
        progress={progress}
        frame={frame}
        action={action}
        accent={accent}
      />
    );
  }

  if (prop.kind === "modern_ship") {
    return (
      <ModernShip3D
        pos={[x + shakeOffset, y, z]}
        rotY={rotY}
        scale={scale}
        progress={progress}
        frame={frame}
        action={action}
        accent={accent}
      />
    );
  }

  if (prop.kind === "balance_scale") {
    return (
      <BalanceScale3D
        pos={[x + shakeOffset, y, z]}
        rotY={rotY}
        scale={scale}
        progress={progress}
        action={action}
        accent={accent}
      />
    );
  }

  if (prop.kind === "cannon_battery") {
    return (
      <CannonBattery3D
        pos={[x, y, z]}
        rotY={rotY}
        scale={scale}
        pulseScale={pulseScale}
        shakeOffset={shakeOffset}
      />
    );
  }

  if (prop.kind === "story_banner") {
    return (
      <StoryBanner3D
        pos={[x, y, z]}
        rotY={rotY}
        scale={scale}
        label={prop.label ?? "DID YOU KNOW?"}
        subLabel={prop.subLabel ?? "THE HIDDEN SECRET"}
        accent={accent === "#FACC15" ? "#B91C1C" : accent}
        pulseScale={pulseScale}
      />
    );
  }

  if (prop.kind === "planted_foot_aura") {
    return (
      <PlantedFootAura3D
        pos={[x, y, z]}
        scale={scale}
        pulseScale={pulseScale}
        frame={frame}
      />
    );
  }

  if (prop.kind === "yagna_fire_altar") {
    return (
      <YagnaFireAltar3D
        pos={[x, y, z]}
        rotY={rotY}
        scale={scale}
        frame={frame}
      />
    );
  }

  if (prop.kind === "copper_kalash") {
    return (
      <CopperKalash3D
        pos={[x, y, z]}
        rotY={rotY}
        scale={scale}
        progress={progress}
        frame={frame}
        action={action}
      />
    );
  }

  if (prop.kind === "vedic_manuscript") {
    return (
      <VedicManuscript3D
        pos={[x, y, z]}
        rotY={rotY}
        scale={scale}
        pulseScale={pulseScale}
        frame={frame}
      />
    );
  }

  if (prop.kind === "chariot" || prop.kind === "palace_throne") {
    const isChariot = prop.kind === "chariot";
    return (
      <group position={[x + shakeOffset, y, z]} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
        {/* Ornate throne / chariot base */}
        <mesh position={[0, 0.55, 0]}>
          <boxGeometry args={[1.9, 0.85, 1.8]} />
          <meshStandardMaterial color="#D97706" metalness={0.55} roughness={0.32} />
        </mesh>
        {/* High regal backrest */}
        <mesh position={[0, 1.65, -0.68]}>
          <boxGeometry args={[1.65, 1.8, 0.28]} />
          <meshStandardMaterial color="#B45309" metalness={0.5} roughness={0.35} />
        </mesh>
        {/* Crimson cushion */}
        <mesh position={[0, 1.04, 0.05]}>
          <boxGeometry args={[1.45, 0.22, 1.3]} />
          <meshStandardMaterial color="#991B1B" roughness={0.7} />
        </mesh>
        {isChariot &&
          [-1.08, 1.08].map((wx) => (
            <mesh
              key={wx}
              position={[wx, 0.65, 0]}
              rotation={[spinAngle, Math.PI / 2, 0]}
            >
              <cylinderGeometry args={[0.65, 0.65, 0.16, 12]} />
              <meshStandardMaterial color="#78350F" roughness={0.7} />
            </mesh>
          ))}
      </group>
    );
  }

  if (prop.kind === "divine_bow_Stand") {
    return (
      <group position={[x, y + 1.4, z]} rotation={[0, rotY, 0]} scale={[scale * pulseScale, scale * pulseScale, scale * pulseScale]}>
        <mesh rotation={[0, 0, Math.PI * 0.5]}>
          <torusGeometry args={[1.25, 0.09, 8, 24, Math.PI]} />
          <meshStandardMaterial color="#FACC15" emissive="#D97706" emissiveIntensity={0.8} metalness={0.6} />
        </mesh>
      </group>
    );
  }

  // Stepped classical monument column / gauge (never a bare slab)
  return (
    <group position={[x, y, z]} rotation={[0, rotY, 0]} scale={[scale, scale, scale]}>
      <mesh position={[0, 0.22, 0]}>
        <boxGeometry args={[1.5, 0.44, 1.5]} />
        <meshStandardMaterial color="#475569" roughness={0.65} />
      </mesh>
      <mesh position={[0, 1.5, 0]}>
        <cylinderGeometry args={[0.42, 0.48, 2.2, 14]} />
        <meshStandardMaterial color={accent} roughness={0.45} metalness={0.25} />
      </mesh>
      <mesh position={[0, 2.7, 0]}>
        <boxGeometry args={[1.25, 0.26, 1.25]} />
        <meshStandardMaterial color="#FACC15" roughness={0.35} metalness={0.45} />
      </mesh>
    </group>
  );
};
