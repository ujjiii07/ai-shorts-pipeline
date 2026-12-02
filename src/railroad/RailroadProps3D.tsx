import type React from "react";
import { useLayoutEffect, useMemo } from "react";
import { Easing, interpolate } from "remotion";
import * as THREE from "three";

export function useDisposableTexture(
  factory: () => THREE.CanvasTexture,
  deps: React.DependencyList
): THREE.CanvasTexture {
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const tex = useMemo(factory, deps);
  useLayoutEffect(() => {
    return () => {
      tex.dispose();
    };
  }, [tex]);
  return tex;
}

export function createSkyGradientTexture(
  stops: Array<[number, string]>
): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 16;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const grad = ctx.createLinearGradient(0, 0, 0, 256);
    for (const [pos, col] of stops) {
      grad.addColorStop(pos, col);
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 16, 256);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createBannerTexture(
  topText: string,
  bottomText: string,
  bgHex = "#B91C1C",
  accentHex = "#FACC15"
): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 220;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#FEF3C7";
    ctx.fillRect(0, 0, 512, 220);
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 14;
    ctx.strokeRect(10, 10, 492, 200);

    ctx.fillStyle = bgHex;
    ctx.fillRect(18, 18, 476, 86);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 44px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(topText, 256, 62, 444);

    ctx.fillStyle = "#0F172A";
    ctx.font = "900 29px sans-serif";
    ctx.fillText(bottomText, 256, 156, 444);

    ctx.fillStyle = accentHex;
    ctx.fillRect(24, 106, 464, 6);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createNewspaperTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 640;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#F5F0E1";
    ctx.fillRect(0, 0, 512, 640);
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 14;
    ctx.strokeRect(10, 10, 492, 620);

    ctx.fillStyle = "#1E293B";
    ctx.fillRect(26, 26, 460, 62);
    ctx.fillStyle = "#FEF3C7";
    ctx.font = "900 30px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("THE RED MESA HERALD", 256, 66);

    ctx.fillStyle = "#B91C1C";
    ctx.font = "900 44px sans-serif";
    ctx.fillText("THE CLICKETY", 256, 146);
    ctx.fillText("CLACK LINE!", 256, 198);

    // Cartoon locomotive sketch panel
    ctx.fillStyle = "#E2E8F0";
    ctx.fillRect(42, 232, 428, 165);
    ctx.strokeStyle = "#334155";
    ctx.lineWidth = 6;
    ctx.strokeRect(42, 232, 428, 165);
    ctx.fillStyle = "#1E293B";
    ctx.fillRect(110, 290, 220, 62);
    ctx.fillRect(260, 258, 76, 48);
    ctx.fillStyle = "#B91C1C";
    ctx.beginPath();
    ctx.moveTo(110, 352);
    ctx.lineTo(74, 352);
    ctx.lineTo(110, 308);
    ctx.closePath();
    ctx.fill();
    for (const wx of [146, 206, 268, 316]) {
      ctx.fillStyle = "#0F172A";
      ctx.beginPath();
      ctx.arc(wx, 362, 18, 0, Math.PI * 2);
      ctx.fill();
    }

    // Fake article columns
    ctx.fillStyle = "#475569";
    for (let row = 0; row < 6; row += 1) {
      ctx.fillRect(42, 428 + row * 28, 198, 13);
      ctx.fillRect(272, 428 + row * 28, 198, 13);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createCalendarTexture(month: "MAY" | "JULY"): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 300;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, 256, 300);
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 12;
    ctx.strokeRect(6, 6, 244, 288);

    ctx.fillStyle = month === "JULY" ? "#DC2626" : "#B91C1C";
    ctx.fillRect(12, 12, 232, 82);
    ctx.fillStyle = "#FEF08A";
    ctx.font = "900 26px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("1880", 128, 46);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 22px sans-serif";
    ctx.fillText("SUMMER HEAT", 128, 76);

    ctx.fillStyle = month === "JULY" ? "#B91C1C" : "#0F172A";
    ctx.font = "900 72px sans-serif";
    ctx.fillText(month, 128, 184);

    // Calendar grid lines
    ctx.strokeStyle = "#CBD5E1";
    ctx.lineWidth = 3;
    for (let x = 36; x <= 220; x += 36) {
      ctx.beginPath();
      ctx.moveTo(x, 226);
      ctx.lineTo(x, 276);
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.moveTo(28, 250);
    ctx.lineTo(228, 250);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createCanyonStrataTexture(heatLevel = 0): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const grad = ctx.createLinearGradient(0, 0, 0, 256);
    if (heatLevel > 0.5) {
      grad.addColorStop(0, "#EA580C");
      grad.addColorStop(0.45, "#F97316");
      grad.addColorStop(0.85, "#C2410C");
      grad.addColorStop(1, "#7C2D12");
    } else {
      grad.addColorStop(0, "#C2410C");
      grad.addColorStop(0.35, "#D97706");
      grad.addColorStop(0.7, "#9A3412");
      grad.addColorStop(1, "#57241B");
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 256, 256);

    // Horizontal sedimentary strata bands
    const bands = [24, 52, 86, 118, 150, 188, 224];
    for (let i = 0; i < bands.length; i += 1) {
      ctx.fillStyle = i % 2 === 0 ? "rgba(255, 237, 213, 0.16)" : "rgba(67, 20, 7, 0.28)";
      ctx.fillRect(0, bands[i], 256, 8 + (i % 3) * 4);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.needsUpdate = true;
  return tex;
}

export const CanyonSkyDome: React.FC<{
  readonly mode: "canyon" | "abyss" | "indoor" | "hot" | "sunset";
}> = ({ mode }) => {
  const tex = useDisposableTexture(() => {
    if (mode === "indoor") {
      return createSkyGradientTexture([
        [0, "#2C1810"],
        [0.5, "#4A2511"],
        [1, "#78350F"],
      ]);
    }
    if (mode === "abyss") {
      return createSkyGradientTexture([
        [0, "#1D4ED8"],
        [0.35, "#60A5FA"],
        [0.72, "#7DD3FC"],
        [1, "#1E3A8A"],
      ]);
    }
    if (mode === "hot") {
      return createSkyGradientTexture([
        [0, "#0284C7"],
        [0.42, "#38BDF8"],
        [0.76, "#FDE68A"],
        [1, "#FB923C"],
      ]);
    }
    if (mode === "sunset") {
      return createSkyGradientTexture([
        [0, "#312E81"],
        [0.35, "#7C3AED"],
        [0.65, "#F97316"],
        [1, "#FEF08A"],
      ]);
    }
    return createSkyGradientTexture([
      [0, "#0369A1"],
      [0.45, "#38BDF8"],
      [0.82, "#BAE6FD"],
      [1, "#FED7AA"],
    ]);
  }, [mode]);

  return (
    <mesh>
      <sphereGeometry args={[85, 24, 16]} />
      <meshBasicMaterial map={tex} side={THREE.BackSide} depthWrite={false} />
    </mesh>
  );
};

export const CanyonMesaWall: React.FC<{
  readonly position: [number, number, number];
  readonly scale?: [number, number, number];
  readonly rotationY?: number;
  readonly heat?: number;
}> = ({ position, scale = [1, 1, 1], rotationY = 0, heat = 0 }) => {
  const strataTex = useDisposableTexture(() => createCanyonStrataTexture(heat), [heat]);
  return (
    <group position={position} rotation={[0, rotationY, 0]} scale={scale}>
      <mesh position={[0, 3.8, 0]} castShadow receiveShadow>
        <boxGeometry args={[8.5, 9.5, 7.5]} />
        <meshStandardMaterial map={strataTex} roughness={0.92} metalness={0.02} />
      </mesh>
      <mesh position={[-1.4, 8.9, -0.4]} castShadow>
        <boxGeometry args={[5.4, 2.2, 5.4]} />
        <meshStandardMaterial map={strataTex} roughness={0.9} />
      </mesh>
      <mesh position={[2.2, 6.2, 1.4]} castShadow>
        <boxGeometry args={[4.4, 4.8, 4.4]} />
        <meshStandardMaterial color="#B45309" roughness={0.92} />
      </mesh>
    </group>
  );
};

const RAIL_X = 0.68;

export const StraightTrackSegment: React.FC<{
  readonly zStart?: number;
  readonly zEnd?: number;
  readonly gapAtZ?: number;
  readonly gapSize?: number;
  readonly railColor?: string;
  readonly emissiveColor?: string;
  readonly emissiveIntensity?: number;
  readonly heatShimmer?: number;
  readonly sleeperStep?: number;
}> = ({
  zStart = -18,
  zEnd = 10,
  gapAtZ,
  gapSize = 0,
  railColor = "#94A3B8",
  emissiveColor = "#000000",
  emissiveIntensity = 0,
  sleeperStep = 0.72,
}) => {
  const ties = useMemo(() => {
    const arr: number[] = [];
    for (let z = zStart; z <= zEnd; z += sleeperStep) {
      arr.push(Number(z.toFixed(2)));
    }
    return arr;
  }, [zStart, zEnd, sleeperStep]);

  const len = zEnd - zStart;
  const centerZ = (zStart + zEnd) * 0.5;
  const halfGap = gapSize * 0.5;

  const railSpans: Array<[number, number]> =
    gapAtZ !== undefined && gapSize > 0.005
      ? [
          [zStart, gapAtZ - halfGap],
          [gapAtZ + halfGap, zEnd],
        ]
      : [[zStart, zEnd]];

  return (
    <group>
      {/* Desert ground & compacted gravel ballast mound */}
      <mesh position={[0, -0.14, centerZ]} receiveShadow>
        <boxGeometry args={[28, 0.24, len + 8]} />
        <meshStandardMaterial color="#D97706" roughness={0.96} />
      </mesh>
      <mesh position={[0, 0.02, centerZ]} receiveShadow>
        <boxGeometry args={[3.2, 0.14, len + 2]} />
        <meshStandardMaterial color="#9A8474" roughness={0.95} />
      </mesh>

      {/* Wooden Crossties */}
      {ties.map((z) => (
        <mesh key={z} position={[0, 0.11, z]} castShadow receiveShadow>
          <boxGeometry args={[2.08, 0.1, 0.22]} />
          <meshStandardMaterial color="#5C3A21" roughness={0.86} />
        </mesh>
      ))}

      {/* Steel Rails */}
      {railSpans.map(([a, b], sIdx) => {
        const spanLen = Math.max(0.05, b - a);
        const mid = (a + b) * 0.5;
        return [-RAIL_X, RAIL_X].map((rx) => (
          <group key={`${sIdx}-${rx}`} position={[rx, 0.23, mid]}>
            <mesh castShadow receiveShadow>
              <boxGeometry args={[0.11, 0.13, spanLen]} />
              <meshStandardMaterial
                color={railColor}
                emissive={emissiveColor}
                emissiveIntensity={emissiveIntensity}
                metalness={0.78}
                roughness={0.28}
              />
            </mesh>
            {/* Wide rail base flange */}
            <mesh position={[0, -0.05, 0]}>
              <boxGeometry args={[0.2, 0.03, spanLen]} />
              <meshStandardMaterial color="#475569" metalness={0.65} roughness={0.4} />
            </mesh>
          </group>
        ));
      })}
    </group>
  );
};

export const SteamLocomotive3D: React.FC<{
  readonly position: [number, number, number];
  readonly rotation?: [number, number, number];
  readonly scale?: number;
  readonly smokePhase?: number;
  readonly headlampGlow?: number;
  readonly cabColor?: string;
  readonly wheelSpin?: number;
}> = ({
  position,
  rotation = [0, 0, 0],
  scale = 1,
  smokePhase = 0,
  headlampGlow = 2.4,
  cabColor = "#991B1B",
  wheelSpin = 0,
}) => {
  const smokePuffs = [0, 1, 2, 3, 4, 5].map((i) => {
    const p = (smokePhase + i * 0.165) % 1;
    return {
      y: 2.35 + p * 2.8,
      z: -1.35 - p * 3.6,
      x: Math.sin(p * 7 + i) * 0.18,
      r: 0.24 + p * 0.52,
      opacity: Math.max(0.1, 0.86 * (1 - p * 0.78)),
    };
  });

  return (
    <group position={position} rotation={rotation} scale={scale}>
      {/* Main iron chassis frame */}
      <mesh position={[0, 0.56, 0]} castShadow>
        <boxGeometry args={[1.44, 0.36, 4.1]} />
        <meshStandardMaterial color="#1E293B" metalness={0.55} roughness={0.4} />
      </mesh>

      {/* Cylindrical Boiler */}
      <mesh position={[0, 1.18, 0.38]} rotation={[Math.PI / 2, 0, 0]} castShadow>
        <cylinderGeometry args={[0.64, 0.64, 2.7, 16]} />
        <meshStandardMaterial color="#111827" metalness={0.68} roughness={0.32} />
      </mesh>

      {/* Brass boiler bands */}
      {[-0.4, 0.4, 1.1].map((bz) => (
        <mesh key={bz} position={[0, 1.18, bz]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.655, 0.655, 0.08, 16]} />
          <meshStandardMaterial color="#F59E0B" metalness={0.85} roughness={0.22} />
        </mesh>
      ))}

      {/* Steam dome */}
      <mesh position={[0, 1.78, 0.15]} castShadow>
        <cylinderGeometry args={[0.24, 0.28, 0.42, 12]} />
        <meshStandardMaterial color="#F59E0B" metalness={0.82} roughness={0.22} />
      </mesh>

      {/* Tall Smokestack Funnel */}
      <mesh position={[0, 1.92, 1.25]} castShadow>
        <cylinderGeometry args={[0.26, 0.17, 0.74, 14]} />
        <meshStandardMaterial color="#0F172A" metalness={0.6} roughness={0.38} />
      </mesh>
      <mesh position={[0, 2.26, 1.25]}>
        <cylinderGeometry args={[0.29, 0.27, 0.08, 14]} />
        <meshStandardMaterial color="#F59E0B" metalness={0.82} roughness={0.25} />
      </mesh>

      {/* Warm Brass Headlamp + Volumetric Cone */}
      <mesh position={[0, 1.62, 1.76]}>
        <boxGeometry args={[0.38, 0.38, 0.26]} />
        <meshStandardMaterial color="#F59E0B" metalness={0.75} roughness={0.25} />
      </mesh>
      <mesh position={[0, 1.62, 1.9]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.16, 0.16, 0.05, 14]} />
        <meshStandardMaterial
          color="#FEF9C3"
          emissive="#FDE047"
          emissiveIntensity={headlampGlow}
          toneMapped={false}
        />
      </mesh>

      {/* Crimson Cowcatcher */}
      <mesh position={[0, 0.34, 2.15]} rotation={[0.58, 0, 0]} castShadow>
        <boxGeometry args={[1.38, 0.48, 0.65]} />
        <meshStandardMaterial color="#DC2626" roughness={0.5} />
      </mesh>

      {/* Engineer Cab */}
      <mesh position={[0, 1.48, -1.25]} castShadow>
        <boxGeometry args={[1.56, 1.48, 1.45]} />
        <meshStandardMaterial color={cabColor} roughness={0.52} />
      </mesh>
      {/* Arched Cab Roof */}
      <mesh position={[0, 2.26, -1.25]} castShadow>
        <boxGeometry args={[1.76, 0.14, 1.68]} />
        <meshStandardMaterial color="#1E293B" roughness={0.45} />
      </mesh>
      {/* Warm cab side window */}
      <mesh position={[0, 1.62, -1.25]}>
        <boxGeometry args={[1.6, 0.55, 0.72]} />
        <meshStandardMaterial color="#FEF08A" emissive="#F59E0B" emissiveIntensity={0.45} />
      </mesh>

      {/* Driving Wheels */}
      {[-1.35, -0.45, 0.55, 1.38].map((wz, idx) => (
        <group key={wz} position={[0, 0.38, wz]} rotation={[wheelSpin, 0, Math.PI / 2]}>
          <mesh position={[0, -0.76, 0]} castShadow>
            <cylinderGeometry args={[idx < 2 ? 0.38 : 0.28, idx < 2 ? 0.38 : 0.28, 0.12, 14]} />
            <meshStandardMaterial color="#DC2626" metalness={0.55} roughness={0.35} />
          </mesh>
          <mesh position={[0, 0.76, 0]} castShadow>
            <cylinderGeometry args={[idx < 2 ? 0.38 : 0.28, idx < 2 ? 0.38 : 0.28, 0.12, 14]} />
            <meshStandardMaterial color="#DC2626" metalness={0.55} roughness={0.35} />
          </mesh>
        </group>
      ))}

      {/* Rising Smoke Plume */}
      {smokePuffs.map((s, idx) => (
        <mesh key={idx} position={[s.x, s.y, 1.25 + s.z * 0.45]}>
          <sphereGeometry args={[s.r, 10, 10]} />
          <meshStandardMaterial
            color="#475569"
            roughness={0.95}
            transparent
            opacity={s.opacity}
            depthWrite={false}
          />
        </mesh>
      ))}
    </group>
  );
};

export const LuxuryCoach3D: React.FC<{
  readonly position: [number, number, number];
  readonly rotation?: [number, number, number];
  readonly scale?: number;
  readonly bodyColor?: string;
  readonly trimColor?: string;
  readonly withWindows?: boolean;
}> = ({
  position,
  rotation = [0, 0, 0],
  scale = 1,
  bodyColor = "#064E3B",
  trimColor = "#FACC15",
  withWindows = true,
}) => {
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh position={[0, 1.35, 0]} castShadow>
        <boxGeometry args={[1.55, 1.48, 3.8]} />
        <meshStandardMaterial color={bodyColor} roughness={0.42} metalness={0.18} />
      </mesh>
      <mesh position={[0, 2.15, 0]} castShadow>
        <boxGeometry args={[1.68, 0.16, 3.96]} />
        <meshStandardMaterial color="#1E293B" roughness={0.5} />
      </mesh>
      <mesh position={[0, 1.98, 0]}>
        <boxGeometry args={[1.59, 0.1, 3.84]} />
        <meshStandardMaterial color={trimColor} metalness={0.78} roughness={0.26} />
      </mesh>
      <mesh position={[0, 0.68, 0]}>
        <boxGeometry args={[1.59, 0.1, 3.84]} />
        <meshStandardMaterial color={trimColor} metalness={0.78} roughness={0.26} />
      </mesh>
      {withWindows &&
        [-1.15, 0, 1.15].map((wz) => (
          <mesh key={wz} position={[0, 1.42, wz]}>
            <boxGeometry args={[1.59, 0.62, 0.72]} />
            <meshStandardMaterial
              color="#FEF08A"
              emissive="#F59E0B"
              emissiveIntensity={0.65}
            />
          </mesh>
        ))}
      {[-1.3, -0.6, 0.6, 1.3].map((wz) => (
        <group key={wz} position={[0, 0.34, wz]} rotation={[0, 0, Math.PI / 2]}>
          <mesh position={[0, -0.74, 0]}>
            <cylinderGeometry args={[0.26, 0.26, 0.1, 12]} />
            <meshStandardMaterial color="#334155" metalness={0.7} />
          </mesh>
          <mesh position={[0, 0.74, 0]}>
            <cylinderGeometry args={[0.26, 0.26, 0.1, 12]} />
            <meshStandardMaterial color="#334155" metalness={0.7} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

export const BucklingBridgeRails3D: React.FC<{
  readonly yLevel: number;
  readonly spanWidth: number;
  readonly buckleAmount: number;
  readonly hotGlow?: number;
}> = ({ yLevel, spanWidth, buckleAmount, hotGlow = 0.4 }) => {
  const segments = 24;
  const segLen = spanWidth / segments;

  const points = useMemo(() => {
    const arr: Array<{ x0: number; z0: number; x1: number; z1: number; bend: number }> = [];
    for (let i = 0; i < segments; i += 1) {
      const t0 = i / segments;
      const t1 = (i + 1) / segments;
      const x0 = -spanWidth * 0.5 + t0 * spanWidth;
      const x1 = -spanWidth * 0.5 + t1 * spanWidth;
      // Snake S-curve kicks violently sideways in mid-span!
      const env0 = Math.sin(Math.PI * Math.max(0, Math.min(1, (t0 - 0.15) / 0.7)));
      const env1 = Math.sin(Math.PI * Math.max(0, Math.min(1, (t1 - 0.15) / 0.7)));
      const z0 = Math.sin(t0 * Math.PI * 3.0) * env0 * env0 * buckleAmount * 2.15;
      const z1 = Math.sin(t1 * Math.PI * 3.0) * env1 * env1 * buckleAmount * 2.15;
      arr.push({ x0, z0, x1, z1, bend: (env0 + env1) * 0.5 * buckleAmount });
    }
    return arr;
  }, [spanWidth, buckleAmount]);

  return (
    <group position={[0, yLevel, 0]}>
      {points.map((p, i) => {
        const mx = (p.x0 + p.x1) * 0.5;
        const mz = (p.z0 + p.z1) * 0.5;
        const yaw = -Math.atan2(p.z1 - p.z0, p.x1 - p.x0);
        const len = Math.hypot(p.x1 - p.x0, p.z1 - p.z0) + 0.04;
        const glowColor = buckleAmount > 0.1 ? "#F97316" : "#FB7185";
        return (
          <group key={i} position={[mx, 0, mz]} rotation={[0, yaw, 0]}>
            {[-0.55, 0.55].map((rz) => (
              <mesh key={rz} position={[0, 0.08, rz]}>
                <boxGeometry args={[len, 0.14, 0.12]} />
                <meshStandardMaterial
                  color={buckleAmount > 0.15 ? "#FDBA74" : "#E11D48"}
                  emissive={glowColor}
                  emissiveIntensity={hotGlow + p.bend * 1.4}
                  metalness={0.55}
                  roughness={0.28}
                  toneMapped={false}
                />
              </mesh>
            ))}
            <mesh position={[0, -0.02, 0]}>
              <boxGeometry args={[segLen * 0.55, 0.08, 1.5]} />
              <meshStandardMaterial color="#78350F" roughness={0.85} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

export const FireballExplosion3D: React.FC<{
  readonly position: [number, number, number];
  readonly progress: number;
  readonly scale?: number;
}> = ({ position, progress, scale = 1 }) => {
  if (progress <= 0) {
    return null;
  }
  const stemScale = interpolate(progress, [0, 0.35, 1], [0.25, 1.0, 1.25], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const capRadius = interpolate(progress, [0, 0.45, 1], [0.4, 1.75, 2.25], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const smokeSpread = interpolate(progress, [0.15, 1], [0.45, 1.18], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const clouds: Array<[number, number, number, number, string, string]> = [
    [0, 3.05 * stemScale, 0.1, 0.85, "#EA580C", "#C2410C"],
    [-1.15 * smokeSpread, 2.9 * stemScale, 0.25, 0.72, "#7C2D12", "#451A03"],
    [1.15 * smokeSpread, 2.9 * stemScale, 0.25, 0.72, "#9A3412", "#451A03"],
    [-0.65 * smokeSpread, 3.55 * stemScale, -0.25, 0.68, "#451A03", "#1C1917"],
    [0.72 * smokeSpread, 3.58 * stemScale, -0.2, 0.68, "#78350F", "#292524"],
    [0, 3.85 * stemScale, 0.05, 0.7, "#57241B", "#292524"],
    [0, 2.65 * stemScale, 0.85 * smokeSpread, 0.62, "#F97316", "#EA580C"],
  ];

  return (
    <group position={position} scale={[scale, scale, scale]}>
      {/* Blazing core flash sphere */}
      <mesh position={[0, 0.85, 0.2]} scale={[stemScale * 0.95, stemScale * 0.95, stemScale * 0.95]}>
        <sphereGeometry args={[0.78, 24, 18]} />
        <meshStandardMaterial
          color="#FEF08A"
          emissive="#FACC15"
          emissiveIntensity={2.4}
          toneMapped={false}
        />
      </mesh>

      {/* Mushroom glowing stem */}
      <mesh position={[0, 1.65 * stemScale, 0]} scale={[0.72, 1.45 * stemScale, 0.72]}>
        <cylinderGeometry args={[0.68, 1.05, 1.75, 20]} />
        <meshStandardMaterial
          color="#FB923C"
          emissive="#EA580C"
          emissiveIntensity={1.65}
          toneMapped={false}
        />
      </mesh>

      {/* Smooth layered orange/brown/charcoal mushroom puffs */}
      {clouds.map(([px, py, pz, mult, col, em], i) => (
        <mesh key={i} position={[px, py, pz]}>
          <sphereGeometry args={[capRadius * 0.44 * mult, 20, 16]} />
          <meshStandardMaterial
            color={col}
            emissive={em}
            emissiveIntensity={i === 0 || i === 6 ? 1.25 : 0.22}
            roughness={0.94}
          />
        </mesh>
      ))}

      {/* Shockwave ring */}
      <mesh position={[0, 1.15, 0]} rotation={[Math.PI / 2, 0, 0]} scale={[capRadius * 1.15, capRadius * 1.15, 1]}>
        <torusGeometry args={[1.0, 0.1, 14, 36]} />
        <meshStandardMaterial
          color="#FEF08A"
          emissive="#FDE047"
          emissiveIntensity={1.8}
          transparent
          opacity={Math.max(0.12, 0.72 - progress * 0.55)}
        />
      </mesh>
    </group>
  );
};
