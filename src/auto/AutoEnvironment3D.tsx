import type React from "react";
import * as THREE from "three";
import {
  createSkyGradientTexture,
  useDisposableTexture,
} from "../railroad/RailroadProps3D";
import type { AutoEnvironmentType, AutoSkyMood } from "./types";

function getSkyStops(mood: AutoSkyMood): Array<[number, string]> {
  switch (mood) {
    case "sunset":
      return [
        [0, "#312E81"],
        [0.35, "#A855F7"],
        [0.65, "#F97316"],
        [1, "#FDE68A"],
      ];
    case "dusk_crimson":
      return [
        [0, "#1E1B4B"],
        [0.4, "#7F1D1D"],
        [0.75, "#EA580C"],
        [1, "#FBBF24"],
      ];
    case "night_cosmos":
      return [
        [0, "#020617"],
        [0.45, "#0F172A"],
        [0.8, "#1E1B4B"],
        [1, "#312E81"],
      ];
    case "golden_divine":
      return [
        [0, "#7C2D12"],
        [0.38, "#D97706"],
        [0.72, "#FBBF24"],
        [1, "#FEF3C7"],
      ];
    case "storm":
      return [
        [0, "#0F172A"],
        [0.45, "#334155"],
        [0.8, "#64748B"],
        [1, "#94A3B8"],
      ];
    case "daylight":
    default:
      return [
        [0, "#0284C7"],
        [0.48, "#38BDF8"],
        [0.82, "#BAE6FD"],
        [1, "#FEF3C7"],
      ];
  }
}

function createStratifiedCanyonTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const strata = [
      "#9A3412",
      "#C2410C",
      "#EA580C",
      "#F97316",
      "#FDBA74",
      "#B45309",
      "#9A3412",
      "#7C2D12",
      "#D97706",
      "#FB923C",
      "#6B21A8",
      "#4338CA",
    ];
    let y = 0;
    let idx = 0;
    while (y < 512) {
      const bandH = 26 + ((idx * 17) % 34);
      ctx.fillStyle = strata[idx % strata.length] ?? "#C2410C";
      ctx.beginPath();
      ctx.moveTo(0, y);
      for (let x = 0; x <= 512; x += 32) {
        const wave = Math.sin(x * 0.025 + idx * 1.1) * 5;
        ctx.lineTo(x, y + wave);
      }
      ctx.lineTo(512, y + bandH + 14);
      ctx.lineTo(0, y + bandH + 14);
      ctx.closePath();
      ctx.fill();
      y += bandH;
      idx++;
    }

    // Subtle vertical sandstone fissures
    ctx.strokeStyle = "rgba(41, 15, 7, 0.28)";
    ctx.lineWidth = 2;
    for (let x = 24; x < 512; x += 48) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x + ((x % 3) - 1) * 8, 512);
      ctx.stroke();
    }

    // Deep canyon bottom atmospheric blue haze gradient
    const haze = ctx.createLinearGradient(0, 260, 0, 512);
    haze.addColorStop(0, "rgba(37, 99, 235, 0)");
    haze.addColorStop(0.55, "rgba(37, 99, 235, 0.36)");
    haze.addColorStop(1, "rgba(30, 64, 175, 0.88)");
    ctx.fillStyle = haze;
    ctx.fillRect(0, 260, 512, 252);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.repeat.set(3, 1);
  tex.needsUpdate = true;
  return tex;
}

function createGravelBallastTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#785742";
    ctx.fillRect(0, 0, 256, 256);
    const stones = ["#A8A29E", "#78716C", "#D6D3D1", "#9A6B4C", "#57534E"];
    for (let i = 0; i < 650; i++) {
      const px = (i * 73) % 256;
      const py = (i * 139) % 256;
      const r = 2 + (i % 4);
      ctx.fillStyle = stones[i % stones.length] ?? "#A8A29E";
      ctx.fillRect(px, py, r, r - 0.5);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 14);
  tex.needsUpdate = true;
  return tex;
}

const SkySphere: React.FC<{ skyMood: AutoSkyMood; showSun?: boolean }> = ({
  skyMood,
  showSun = true,
}) => {
  const skyTex = useDisposableTexture(
    () => createSkyGradientTexture(getSkyStops(skyMood)),
    [skyMood]
  );

  return (
    <group>
      <mesh>
        <sphereGeometry args={[75, 24, 20]} />
        <meshBasicMaterial map={skyTex} side={THREE.BackSide} />
      </mesh>
      {showSun && skyMood !== "night_cosmos" && (
        <mesh position={[0, 7.5, -42]}>
          <circleGeometry args={[5.4, 32]} />
          <meshBasicMaterial
            color={skyMood === "dusk_crimson" ? "#FBBF24" : "#FEF3C7"}
            transparent
            opacity={0.85}
          />
        </mesh>
      )}
    </group>
  );
};

export const AutoEnvironment3D: React.FC<{
  environment: AutoEnvironmentType;
  skyMood: AutoSkyMood;
  frame: number;
}> = ({ environment, skyMood, frame }) => {
  const strataTex = useDisposableTexture(createStratifiedCanyonTexture, []);
  const ballastTex = useDisposableTexture(createGravelBallastTexture, []);

  if (environment === "canyon_gorge") {
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        <fog attach="fog" args={["#60A5FA", 18, 68]} />

        {/* Deep hazy blue canyon abyss floor far below */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -9.5, -18]}>
          <planeGeometry args={[120, 120]} />
          <meshBasicMaterial color="#1D4ED8" />
        </mesh>

        {/* Left & Right terraced red sandstone cliffs across wide chasm */}
        <mesh position={[-11.8, -0.5, -22]} rotation={[0, 0.16, 0]}>
          <boxGeometry args={[6.5, 21, 78]} />
          <meshStandardMaterial map={strataTex} roughness={0.92} />
        </mesh>
        <mesh position={[12.4, -0.2, -22]} rotation={[0, -0.18, 0]}>
          <boxGeometry args={[6.5, 22, 78]} />
          <meshStandardMaterial map={strataTex} roughness={0.92} />
        </mesh>

        {/* Distant far mesa ridge across horizon */}
        <mesh position={[0, -2.0, -52]}>
          <boxGeometry args={[64, 16, 8]} />
          <meshStandardMaterial map={strataTex} roughness={0.95} />
        </mesh>

        {/* Foreground canyon rim / gravel ballast ledge */}
        <mesh position={[0, -0.22, -6]}>
          <boxGeometry args={[4.6, 0.44, 34]} />
          <meshStandardMaterial map={ballastTex} roughness={0.95} />
        </mesh>

        {/* Receding telegraph poles along right rim */}
        {[4, -2, -8, -14, -20].map((pz) => (
          <group key={pz} position={[3.3, 0, pz]}>
            <mesh position={[0, 1.85, 0]}>
              <cylinderGeometry args={[0.06, 0.08, 3.7, 8]} />
              <meshStandardMaterial color="#451A03" roughness={0.9} />
            </mesh>
            <mesh position={[0, 3.35, 0]}>
              <boxGeometry args={[0.9, 0.08, 0.08]} />
              <meshStandardMaterial color="#451A03" roughness={0.9} />
            </mesh>
          </group>
        ))}

        {/* Fluffy drifting canyon clouds */}
        {[-7, 5].map((cx, i) => (
          <group
            key={cx}
            position={[cx + Math.sin(frame * 0.015 + i) * 0.8, 10.5 + i * 1.4, -36]}
          >
            <mesh>
              <sphereGeometry args={[1.6, 12, 12]} />
              <meshBasicMaterial color="#FFFFFF" transparent opacity={0.85} />
            </mesh>
            <mesh position={[1.4, -0.3, 0]}>
              <sphereGeometry args={[1.2, 12, 12]} />
              <meshBasicMaterial color="#FFFFFF" transparent opacity={0.85} />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (environment === "myth_palace") {
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        {/* Warm carved marble courtyard */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]}>
          <planeGeometry args={[50, 50]} />
          <meshStandardMaterial color="#F5E1C8" roughness={0.5} />
        </mesh>
        {/* Sacred crimson-gold courtyard walkway runner */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, -2.5]}>
          <planeGeometry args={[2.1, 16]} />
          <meshStandardMaterial color="#9A3412" roughness={0.78} />
        </mesh>
        {/* Golden Torana Pillars framed cleanly INSIDE the 9:16 portrait view */}
        {[-2.35, 2.35].map((px) => (
          <group key={px} position={[px, 0, -6.2]}>
            <mesh position={[0, 2.35, 0]}>
              <cylinderGeometry args={[0.32, 0.42, 4.7, 14]} />
              <meshStandardMaterial color="#D97706" roughness={0.35} metalness={0.35} />
            </mesh>
            <mesh position={[0, 4.8, 0]}>
              <boxGeometry args={[0.92, 0.34, 0.92]} />
              <meshStandardMaterial color="#FACC15" roughness={0.3} metalness={0.45} />
            </mesh>
          </group>
        ))}
        {/* Ornate Torana archway beam cleanly visible below top margin */}
        <mesh position={[0, 5.15, -6.2]}>
          <boxGeometry args={[5.8, 0.52, 0.95]} />
          <meshStandardMaterial color="#B45309" roughness={0.4} />
        </mesh>
        {/* Flickering golden diyas on outer courtyard pedestals (clear of center props & speaker heads) */}
        {[-1.88, 1.88].map((dx, i) => (
          <group key={dx} position={[dx, 0, -5.3]}>
            <mesh position={[0, 0.16, 0]}>
              <cylinderGeometry args={[0.14, 0.2, 0.32, 10]} />
              <meshStandardMaterial color="#B45309" roughness={0.45} metalness={0.3} />
            </mesh>
            <mesh position={[0, 0.39 + Math.sin(frame * 0.25 + i) * 0.025, 0]}>
              <sphereGeometry args={[0.14, 10, 10]} />
              <meshBasicMaterial color="#FDE047" />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (environment === "myth_battlefield") {
    return (
      <group>
        <SkySphere skyMood="dusk_crimson" />
        <fog attach="fog" args={["#7C2D12", 14, 52]} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -6]}>
          <planeGeometry args={[70, 70]} />
          <meshStandardMaterial color="#5C2D16" roughness={0.95} />
        </mesh>
        {/* Distant hills & battlefield flag masts */}
        {[-7.5, -4, 4.5, 8].map((bx, i) => (
          <group key={bx} position={[bx, 0, -10 - (i % 2) * 5]}>
            <mesh position={[0, 2.5, 0]}>
              <cylinderGeometry args={[0.05, 0.06, 5, 6]} />
              <meshStandardMaterial color="#291409" />
            </mesh>
            <mesh position={[0.45, 4.4, 0]}>
              <boxGeometry args={[0.9, 0.55, 0.04]} />
              <meshStandardMaterial color={i % 2 === 0 ? "#F97316" : "#DC2626"} />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (environment === "myth_forest") {
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -6]}>
          <planeGeometry args={[70, 70]} />
          <meshStandardMaterial color="#166534" roughness={0.92} />
        </mesh>
        {/* Grounded ashram trees with trunks & bushes visible inside portrait frame */}
        {[
          { x: -2.78, z: -7.5, sc: 0.92 },
          { x: 2.78, z: -7.5, sc: 0.92 },
          { x: -4.0, z: -12.0, sc: 1.05 },
          { x: 4.1, z: -12.0, sc: 1.05 },
        ].map((t, i) => (
          <group key={i} position={[t.x, 0, t.z]} scale={[t.sc, t.sc, t.sc]}>
            <mesh position={[0, 1.65, 0]}>
              <cylinderGeometry args={[0.2, 0.34, 3.3, 8]} />
              <meshStandardMaterial color="#451A03" roughness={0.95} />
            </mesh>
            <mesh position={[0, 3.55, 0]}>
              <sphereGeometry args={[1.38, 12, 12]} />
              <meshStandardMaterial color="#15803D" roughness={0.88} />
            </mesh>
            <mesh position={[t.x < 0 ? 0.55 : -0.55, 0.45, 0.4]}>
              <sphereGeometry args={[0.58, 10, 10]} />
              <meshStandardMaterial color="#166534" roughness={0.9} />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (environment === "space_cosmos") {
    return (
      <group>
        <SkySphere skyMood="night_cosmos" showSun={false} />
        {Array.from({ length: 28 }).map((_, idx) => {
          const sx = ((idx * 37) % 24) - 12;
          const sy = ((idx * 53) % 16) - 2;
          const sz = -18 - ((idx * 19) % 22);
          return (
            <mesh key={idx} position={[sx, sy, sz]}>
              <sphereGeometry args={[0.07 + (idx % 3) * 0.03, 6, 6]} />
              <meshBasicMaterial color="#F8FAFC" />
            </mesh>
          );
        })}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.05, -2]}>
          <planeGeometry args={[36, 36]} />
          <meshStandardMaterial color="#0F172A" roughness={0.7} />
        </mesh>
      </group>
    );
  }

  if (environment === "stadium_arena") {
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -6]}>
          <planeGeometry args={[60, 60]} />
          <meshStandardMaterial color="#16A34A" roughness={0.85} />
        </mesh>
        {[-6, 6].map((lx) => (
          <group key={lx} position={[lx, 0, -14]}>
            <mesh position={[0, 3.8, 0]}>
              <cylinderGeometry args={[0.12, 0.16, 7.6, 8]} />
              <meshStandardMaterial color="#CBD5E1" metalness={0.5} />
            </mesh>
            <mesh position={[0, 7.6, 0]}>
              <boxGeometry args={[1.6, 0.8, 0.3]} />
              <meshBasicMaterial color="#FEF9C3" />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (environment === "city_skyline") {
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -6]}>
          <planeGeometry args={[60, 60]} />
          <meshStandardMaterial color="#334155" roughness={0.88} />
        </mesh>
        {[-7, -4.5, -2, 2.4, 5, 7.5].map((bx, i) => (
          <mesh key={bx} position={[bx, 2.2 + (i % 3) * 1.4, -14 - (i % 2) * 3]}>
            <boxGeometry args={[2.1, 5 + (i % 3) * 2.8, 2.1]} />
            <meshStandardMaterial color={i % 2 === 0 ? "#1E293B" : "#475569"} roughness={0.7} />
          </mesh>
        ))}
      </group>
    );
  }

  if (environment === "ocean_coast" || environment === "harbor_port") {
    const isPort = environment === "harbor_port";
    const waveShift = Math.sin(frame * 0.08) * 0.16;
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        <fog attach="fog" args={[skyMood === "storm" ? "#475569" : "#93C5FD", 18, 65]} />

        {/* Deep ocean plane */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.12, -16]}>
          <planeGeometry args={[100, 80]} />
          <meshStandardMaterial
            color={skyMood === "storm" ? "#1E3A5F" : "#0369A1"}
            roughness={0.28}
            metalness={0.25}
          />
        </mesh>

        {/* Animated wave crests across water */}
        {[-12, -8, -4.5, -1.2, 0.8].map((wz, i) => (
          <mesh
            key={wz}
            position={[waveShift * (i % 2 === 0 ? 1 : -1), -0.06, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
          >
            <planeGeometry args={[36, 0.35]} />
            <meshBasicMaterial color="#BAE6FD" transparent opacity={0.34} />
          </mesh>
        ))}

        {/* Foreground harbor pier / timber deck where characters stand */}
        <mesh position={[0, -0.04, 3.3]} receiveShadow>
          <boxGeometry args={[16, 0.24, 3.5]} />
          <meshStandardMaterial color={isPort ? "#64748B" : "#78350F"} roughness={0.88} />
        </mesh>
        {/* Wooden dock bollards cleanly framed outside panning crop (no stray partial edge stubs) */}
        {isPort && [-1.85, 1.85].map((px) => (
          <mesh key={px} position={[px, 0.08, 1.72]}>
            <cylinderGeometry args={[0.14, 0.16, 0.72, 10]} />
            <meshStandardMaterial color="#451A03" roughness={0.9} />
          </mesh>
        ))}

        {/* Warm harbor dock lanterns on left/right pier posts */}
        {isPort && [-2.2, 2.2].map((lx) => (
          <group key={lx} position={[lx, 0, 1.75]}>
            <mesh position={[0, 1.15, 0]}>
              <cylinderGeometry args={[0.06, 0.08, 2.3, 8]} />
              <meshStandardMaterial color="#291409" />
            </mesh>
            <mesh position={[0, 2.3, 0]}>
              <sphereGeometry args={[0.16, 10, 10]} />
              <meshBasicMaterial color="#FDE047" />
            </mesh>
          </group>
        ))}

        {/* Distant harbor town buildings or clean coastal horizon lighthouse */}
        {isPort ? (
          <group position={[0, 0, -24]}>
            {[-9, -6, -3, 3.5, 6.5, 9.5].map((bx, i) => (
              <group key={bx} position={[bx, 0, (i % 2) * -3]}>
                <mesh position={[0, 1.8 + (i % 3) * 0.6, 0]}>
                  <boxGeometry args={[2.2, 3.6 + (i % 3) * 1.2, 2.0]} />
                  <meshStandardMaterial color={i % 2 === 0 ? "#78350F" : "#92400E"} roughness={0.85} />
                </mesh>
                <mesh position={[0, 3.8 + (i % 3) * 0.6, 0]} rotation={[0, Math.PI / 4, 0]}>
                  <coneGeometry args={[1.65, 1.5, 4]} />
                  <meshStandardMaterial color="#991B1B" roughness={0.8} />
                </mesh>
              </group>
            ))}
          </group>
        ) : (
          <group position={[-4.5, 0, -24]}>
            <mesh position={[0, 2.8, 0]}>
              <cylinderGeometry args={[0.6, 0.9, 5.6, 12]} />
              <meshStandardMaterial color="#F8FAFC" roughness={0.75} />
            </mesh>
            <mesh position={[0, 5.8, 0]}>
              <sphereGeometry args={[0.48, 12, 12]} />
              <meshBasicMaterial color="#FDE047" />
            </mesh>
          </group>
        )}
      </group>
    );
  }

  if (environment === "shipyard_dock") {
    return (
      <group>
        <SkySphere skyMood={skyMood} />
        {/* Timber shipyard deck */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 2.5]}>
          <planeGeometry args={[40, 10]} />
          <meshStandardMaterial color="#78350F" roughness={0.9} />
        </mesh>
        {/* Harbor slipway water behind dock */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, -14]}>
          <planeGeometry args={[80, 30]} />
          <meshStandardMaterial color="#0284C7" roughness={0.35} />
        </mesh>
        {/* Far shipyard crane towers framing slipway cleanly inside 9:16 view */}
        {[-2.8, 2.8].map((gx) => (
          <group key={gx} position={[gx, 0, -8.8]}>
            <mesh position={[0, 2.5, 0]}>
              <boxGeometry args={[0.32, 5.0, 0.32]} />
              <meshStandardMaterial color="#451A03" roughness={0.88} />
            </mesh>
            <mesh position={[gx < 0 ? 0.85 : -0.85, 4.7, 0]}>
              <boxGeometry args={[2.1, 0.26, 0.32]} />
              <meshStandardMaterial color="#5C3A21" roughness={0.85} />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  if (environment === "royal_hall") {
    return (
      <group>
        <SkySphere skyMood={skyMood} showSun={false} />
        {/* Checkered marble stone hall floor */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]}>
          <planeGeometry args={[44, 44]} />
          <meshStandardMaterial color="#334155" roughness={0.55} />
        </mesh>
        {/* Crimson royal carpet runner */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, -2]}>
          <planeGeometry args={[2.6, 18]} />
          <meshStandardMaterial color="#991B1B" roughness={0.82} />
        </mesh>
        {/* Stone palace back wall & royal rose window + hanging chandelier */}
        <mesh position={[0, 4.0, -9.8]}>
          <planeGeometry args={[24, 10]} />
          <meshStandardMaterial color="#1E293B" roughness={0.78} />
        </mesh>
        <mesh position={[0, 4.6, -9.5]}>
          <circleGeometry args={[1.15, 24]} />
          <meshBasicMaterial color="#F59E0B" />
        </mesh>
        <mesh position={[0, 4.6, -9.4]}>
          <circleGeometry args={[0.92, 24]} />
          <meshBasicMaterial color="#FEF08A" />
        </mesh>
        {/* Inner stone columns & crimson royal banners visible inside 9:16 portrait */}
        {[-1.95, 1.95].map((px) => (
          <group key={px} position={[px, 0, -6.5]}>
            <mesh position={[0, 3.2, 0]}>
              <cylinderGeometry args={[0.34, 0.42, 6.4, 12]} />
              <meshStandardMaterial color="#94A3B8" roughness={0.5} />
            </mesh>
            {/* Hanging royal banner */}
            <mesh position={[0, 3.8, 0.5]}>
              <boxGeometry args={[0.72, 1.85, 0.06]} />
              <meshStandardMaterial color="#B91C1C" />
            </mesh>
            {/* Golden wall torch */}
            <mesh position={[0, 2.9, 0.58]}>
              <sphereGeometry args={[0.16, 10, 10]} />
              <meshBasicMaterial color="#FDE047" />
            </mesh>
          </group>
        ))}
      </group>
    );
  }

  // workshop_lab default (warm architectural drafting room)
  return (
    <group>
      <SkySphere skyMood={skyMood} showSun={false} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -6]}>
        <planeGeometry args={[44, 44]} />
        <meshStandardMaterial color="#334155" roughness={0.72} />
      </mesh>
      <mesh position={[0, 3.2, -12]}>
        <planeGeometry args={[20, 10]} />
        <meshStandardMaterial color="#1E293B" roughness={0.82} />
      </mesh>
      {/* Drafting table & warm brass hanging lamps */}
      {[-3.2, 3.2].map((lx) => (
        <group key={lx} position={[lx, 4.4, -4]}>
          <mesh>
            <coneGeometry args={[0.42, 0.35, 12]} />
            <meshStandardMaterial color="#F59E0B" metalness={0.7} roughness={0.3} />
          </mesh>
          <mesh position={[0, -0.22, 0]}>
            <sphereGeometry args={[0.16, 10, 10]} />
            <meshBasicMaterial color="#FEF08A" />
          </mesh>
        </group>
      ))}
    </group>
  );
};
