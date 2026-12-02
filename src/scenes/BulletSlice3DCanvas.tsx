import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import type React from "react";
import { createContext, useContext, useLayoutEffect, useMemo } from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";

const FrameOverrideContext = createContext<number | undefined>(undefined);

function useSceneFrame(): number {
  const frame = useCurrentFrame();
  const overrideFrame = useContext(FrameOverrideContext);
  return overrideFrame ?? frame;
}

const FIRE_FRAME = 45;
const IMPACT_FRAME = 345;
const AXE_EDGE_Y = 2.55;

interface ShardSeed {
  readonly id: number;
  readonly vx: number;
  readonly vy: number;
  readonly vz: number;
  readonly rx: number;
  readonly ry: number;
  readonly rz: number;
  readonly sx: number;
  readonly sy: number;
  readonly sz: number;
  readonly yOffset: number;
  readonly zOffset: number;
  readonly isCopper: boolean;
  readonly isEmber: boolean;
}

function pseudoRandom(seed: number): number {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

function createBulletLathePoints(): THREE.Vector2[] {
  return [
    new THREE.Vector2(0.0, -0.70),
    new THREE.Vector2(0.21, -0.70),
    new THREE.Vector2(0.235, -0.64),
    new THREE.Vector2(0.235, -0.40),
    new THREE.Vector2(0.215, -0.37),
    new THREE.Vector2(0.235, -0.34),
    new THREE.Vector2(0.24, -0.02),
    new THREE.Vector2(0.228, 0.20),
    new THREE.Vector2(0.19, 0.42),
    new THREE.Vector2(0.125, 0.60),
    new THREE.Vector2(0.055, 0.72),
    new THREE.Vector2(0.0, 0.80),
  ];
}

function createBulletProfileGeometry(scaleRadial = 1.0, scaleAxial = 1.0): THREE.ShapeGeometry {
  const profile: [number, number][] = [
    [-0.70, -0.21],
    [-0.64, -0.235],
    [-0.02, -0.24],
    [0.20, -0.228],
    [0.42, -0.19],
    [0.60, -0.125],
    [0.72, -0.055],
    [0.80, 0.0],
    [0.72, 0.055],
    [0.60, 0.125],
    [0.42, 0.19],
    [0.20, 0.228],
    [-0.02, 0.24],
    [-0.64, 0.235],
    [-0.70, 0.21],
  ];

  const shape = new THREE.Shape();
  shape.moveTo(profile[0][0] * scaleAxial, profile[0][1] * scaleRadial);
  for (let i = 1; i < profile.length; i += 1) {
    shape.lineTo(profile[i][0] * scaleAxial, profile[i][1] * scaleRadial);
  }
  shape.closePath();

  return new THREE.ShapeGeometry(shape);
}

function getBulletXBeforeImpact(frame: number): number {
  if (frame <= 240) {
    return interpolate(frame, [FIRE_FRAME, 240], [-6.2, -2.1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.quad),
    });
  }
  return interpolate(frame, [240, IMPACT_FRAME], [-2.1, -0.99], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.linear,
  });
}

function getCameraPoseForFrame(frame: number): {
  pos: [number, number, number];
  lookAt: [number, number, number];
  fov: number;
} {
  let cx: number;
  let cy: number;
  let cz: number;
  let lx: number;
  let ly: number;
  let lz: number;
  let fov = 46;

  if (frame < 24) {
    // Frame 0..24: Hero forged battle axe + aiming beam directly centered
    const p = interpolate(frame, [0, 24], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    cx = interpolate(p, [0, 1], [-1.35, -1.55]);
    cy = interpolate(p, [0, 1], [2.75, 2.82]);
    cz = interpolate(p, [0, 1], [4.9, 5.15]);
    lx = interpolate(p, [0, 1], [0.15, 0.0]);
    ly = AXE_EDGE_Y;
    lz = 0;
    fov = 46;
  } else if (frame < 46) {
    // Fast whip-pan left framed slightly wider to see the full barrel rig + stand + muzzle blast
    const p = interpolate(frame, [24, 46], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.cubic),
    });
    cx = interpolate(p, [0, 1], [-1.55, -5.6]);
    cy = interpolate(p, [0, 1], [2.82, 3.05]);
    cz = interpolate(p, [0, 1], [5.15, 6.8]);
    lx = interpolate(p, [0, 1], [0.0, -5.8]);
    ly = interpolate(p, [0, 1], [AXE_EDGE_Y, 2.35]);
    lz = 0;
    fov = interpolate(p, [0, 1], [46, 48]);
  } else if (frame < 75) {
    // Hold briefly on barrel blast then launch cleanly into bullet chase
    const p = interpolate(frame, [46, 75], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.in(Easing.quad),
    });
    const bx = getBulletXBeforeImpact(frame);
    cx = interpolate(p, [0, 1], [-5.6, bx - 0.55]);
    cy = interpolate(p, [0, 1], [3.05, 2.95]);
    cz = interpolate(p, [0, 1], [6.8, 4.75]);
    lx = interpolate(p, [0, 1], [-5.8, bx + 0.15]);
    ly = interpolate(p, [0, 1], [2.35, AXE_EDGE_Y]);
    lz = 0;
    fov = interpolate(p, [0, 1], [48, 44]);
  } else if (frame < 240) {
    // Side-chase keeping spinning FMJ bullet + vapor cone dead-center
    const p = interpolate(frame, [75, 240], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.quad),
    });
    const bx = getBulletXBeforeImpact(frame);
    cx = bx + interpolate(p, [0, 1], [-0.55, -0.35]);
    cy = interpolate(p, [0, 1], [2.95, 2.85]);
    cz = interpolate(p, [0, 1], [4.75, 3.85]);
    lx = bx + interpolate(p, [0, 1], [0.15, 0.35]);
    ly = AXE_EDGE_Y;
    lz = 0;
    fov = interpolate(p, [0, 1], [44, 40]);
  } else if (frame < IMPACT_FRAME + 5) {
    // Bullet-time macro sweep right through the first 5 frames of spark strike on the edge
    const p = interpolate(frame, [240, IMPACT_FRAME + 5], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.sin),
    });
    const angle = interpolate(p, [0, 1], [0.65, -0.32]);
    const radius = interpolate(p, [0, 0.55, 1], [3.3, 2.95, 3.55]);
    cx = -0.3 + Math.sin(angle) * radius;
    cy = interpolate(p, [0, 1], [2.85, 3.2]);
    cz = Math.cos(angle) * radius + 0.4;
    lx = interpolate(p, [0, 1], [-0.85, 0.05]);
    ly = AXE_EDGE_Y;
    lz = 0;
    fov = interpolate(p, [0, 1], [40, 44]);
  } else if (frame < 425) {
    // Impact reaction angle cut at 350f -> elevated front-right 3/4 view framing axe LEFT + splitting halves RIGHT!
    const p = interpolate(frame, [IMPACT_FRAME + 5, 425], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    cx = interpolate(p, [0, 1], [2.95, 3.1]);
    cy = interpolate(p, [0, 1], [3.65, 3.4]);
    cz = interpolate(p, [0, 1], [5.15, 6.45]);
    lx = interpolate(p, [0, 1], [0.9, 1.3]);
    ly = interpolate(p, [0, 1], [2.35, 1.85]);
    lz = 0;
    fov = interpolate(p, [0, 1], [46, 48]);
  } else {
    // Hero physics recap showing battle axe + split bullet halves resting on cobalt grid floor
    const p = interpolate(frame, [425, 600], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.quad),
    });
    cx = interpolate(p, [0, 1], [3.1, 3.6]);
    cy = interpolate(p, [0, 1], [3.4, 3.45]);
    cz = interpolate(p, [0, 1], [6.45, 7.6]);
    lx = interpolate(p, [0, 1], [1.3, 1.4]);
    ly = interpolate(p, [0, 1], [1.85, 1.35]);
    lz = 0;
    fov = 48;
  }

  if (frame >= IMPACT_FRAME && frame < IMPACT_FRAME + 20) {
    const dt = frame - IMPACT_FRAME;
    const decay = Math.exp(-dt * 0.22);
    const sx = Math.sin(dt * 2.9) * 0.14 * decay;
    const sy = Math.cos(dt * 3.7) * 0.12 * decay;
    cx += sx;
    cy += sy;
    lx += sx * 0.35;
    ly += sy * 0.35;
  }

  return {
    pos: [cx, cy, cz],
    lookAt: [lx, ly, lz],
    fov,
  };
}

const CameraRig: React.FC = () => {
  const frame = useSceneFrame();
  const camera = useThree((state) => state.camera);
  const pose = getCameraPoseForFrame(frame);
  const [cx, cy, cz] = pose.pos;
  const [lx, ly, lz] = pose.lookAt;
  const targetFov = pose.fov;

  useLayoutEffect(() => {
    camera.position.set(cx, cy, cz);
    camera.lookAt(lx, ly, lz);
    if (camera instanceof THREE.PerspectiveCamera && Math.abs(camera.fov - targetFov) > 0.01) {
      camera.fov = targetFov;
      camera.updateProjectionMatrix();
    }
  }, [camera, cx, cy, cz, lx, ly, lz, targetFov]);

  return null;
};

const SkyStudioEnvironment: React.FC = () => {
  const skyTexture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 4;
    canvas.height = 256;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      const grad = ctx.createLinearGradient(0, 0, 0, 256);
      grad.addColorStop(0.0, "#4B97DC");
      grad.addColorStop(0.35, "#81BEF0");
      grad.addColorStop(0.52, "#CFE8FA");
      grad.addColorStop(0.56, "#377FE3");
      grad.addColorStop(1.0, "#1C59BA");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 4, 256);
    }
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }, []);

  return (
    <group>
      <mesh>
        <sphereGeometry args={[92, 32, 24]} />
        <meshBasicMaterial map={skyTexture} side={THREE.BackSide} fog={false} />
      </mesh>

      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <planeGeometry args={[180, 180]} />
        <meshStandardMaterial color="#2D78DF" roughness={0.62} metalness={0.08} />
      </mesh>

      <gridHelper args={[140, 140, "#4C95EB", "#3F87E6"]} position={[0, 0.004, 0]} />
      <gridHelper args={[140, 56, "#D6EEFF", "#7AC1FA"]} position={[0, 0.01, 0]} />
    </group>
  );
};

const AxeAndRigAssembly: React.FC = () => {
  const frame = useSceneFrame();

  const { bladeGeom, edgeBevelGeom } = useMemo(() => {
    const bladeShape = new THREE.Shape();
    bladeShape.moveTo(-0.02, -0.78);
    bladeShape.quadraticCurveTo(-0.14, 0.0, -0.02, 0.80);
    bladeShape.quadraticCurveTo(0.32, 0.52, 0.50, 0.42);
    bladeShape.lineTo(0.92, 0.54);
    bladeShape.quadraticCurveTo(0.80, 0.0, 0.94, -0.52);
    bladeShape.lineTo(0.50, -0.38);
    bladeShape.quadraticCurveTo(0.32, -0.52, -0.02, -0.78);

    const extrudedBlade = new THREE.ExtrudeGeometry(bladeShape, {
      depth: 0.10,
      bevelEnabled: true,
      bevelSegments: 5,
      steps: 1,
      bevelSize: 0.055,
      bevelThickness: 0.055,
    });
    extrudedBlade.translate(0, 0, -0.05);

    const edgeShape = new THREE.Shape();
    edgeShape.moveTo(-0.04, -0.77);
    edgeShape.quadraticCurveTo(-0.175, 0.0, -0.04, 0.79);
    edgeShape.lineTo(0.08, 0.68);
    edgeShape.quadraticCurveTo(-0.01, 0.0, 0.08, -0.66);
    edgeShape.closePath();

    const extrudedEdge = new THREE.ExtrudeGeometry(edgeShape, {
      depth: 0.025,
      bevelEnabled: true,
      bevelSegments: 3,
      steps: 1,
      bevelSize: 0.02,
      bevelThickness: 0.03,
    });
    extrudedEdge.translate(0, 0, -0.0125);

    return { bladeGeom: extrudedBlade, edgeBevelGeom: extrudedEdge };
  }, []);

  let recoilRotZ = 0;
  let recoilOffsetX = 0;
  if (frame >= IMPACT_FRAME) {
    const dt = frame - IMPACT_FRAME;
    const envelope = Math.exp(-dt * 0.13);
    recoilRotZ = Math.sin(dt * 1.45) * 0.052 * envelope - 0.014 * Math.exp(-dt * 0.06);
    recoilOffsetX = Math.sin(dt * 1.45) * 0.04 * envelope;
  }

  return (
    <group position={[0, 0, 0]}>
      <group position={[0.52, 0, 0]}>
        <mesh position={[0, 0.12, 0]} castShadow receiveShadow>
          <boxGeometry args={[1.65, 0.24, 1.35]} />
          <meshStandardMaterial color="#273449" metalness={0.74} roughness={0.35} />
        </mesh>
        <mesh position={[0, 0.34, 0]} castShadow receiveShadow>
          <boxGeometry args={[0.92, 0.28, 0.78]} />
          <meshStandardMaterial color="#475569" metalness={0.78} roughness={0.3} />
        </mesh>
        <mesh position={[0, 0.60, 0.16]} castShadow receiveShadow>
          <boxGeometry args={[0.52, 0.32, 0.18]} />
          <meshStandardMaterial color="#64748B" metalness={0.82} roughness={0.28} />
        </mesh>
        <mesh position={[0, 0.60, -0.16]} castShadow receiveShadow>
          <boxGeometry args={[0.52, 0.32, 0.18]} />
          <meshStandardMaterial color="#64748B" metalness={0.82} roughness={0.28} />
        </mesh>
        {[
          [-0.64, 0.26, 0.5],
          [0.64, 0.26, 0.5],
          [-0.64, 0.26, -0.5],
          [0.64, 0.26, -0.5],
        ].map(([bx, by, bz], idx) => (
          <mesh key={idx} position={[bx, by, bz]} castShadow>
            <cylinderGeometry args={[0.06, 0.06, 0.08, 6]} />
            <meshStandardMaterial color="#CBD5E1" metalness={0.9} roughness={0.22} />
          </mesh>
        ))}
      </group>

      <group position={[0.52 + recoilOffsetX, 0.72, 0]} rotation={[0, 0, recoilRotZ]}>
        <mesh position={[0, 1.38, 0]} castShadow receiveShadow>
          <cylinderGeometry args={[0.105, 0.125, 2.86, 20]} />
          <meshStandardMaterial color="#713F24" roughness={0.62} metalness={0.05} />
        </mesh>
        <mesh position={[0, 0.42, 0]} castShadow>
          <cylinderGeometry args={[0.132, 0.136, 0.62, 20]} />
          <meshStandardMaterial color="#3E2416" roughness={0.8} metalness={0.04} />
        </mesh>
        <mesh position={[0, 1.24, 0]} castShadow>
          <cylinderGeometry args={[0.14, 0.13, 0.12, 20]} />
          <meshStandardMaterial color="#94A3B8" metalness={0.85} roughness={0.24} />
        </mesh>
        <mesh position={[0, 2.40, 0]} castShadow>
          <cylinderGeometry args={[0.13, 0.14, 0.12, 20]} />
          <meshStandardMaterial color="#94A3B8" metalness={0.85} roughness={0.24} />
        </mesh>
        <mesh position={[0, 2.84, 0]} castShadow>
          <cylinderGeometry args={[0.13, 0.11, 0.14, 20]} />
          <meshStandardMaterial color="#94A3B8" metalness={0.88} roughness={0.22} />
        </mesh>

        <group position={[-0.52, AXE_EDGE_Y - 0.72, 0]}>
          <mesh geometry={bladeGeom} castShadow receiveShadow>
            <meshStandardMaterial color="#7C8BA1" metalness={0.72} roughness={0.26} />
          </mesh>
          <mesh geometry={edgeBevelGeom} castShadow>
            <meshStandardMaterial color="#E2E8F0" metalness={0.92} roughness={0.14} />
          </mesh>
          {[0.108, -0.108].map((zFace, idx) => (
            <group key={idx} position={[0.38, 0, zFace]}>
              <mesh rotation={[0, 0, 0.55]}>
                <boxGeometry args={[0.36, 0.032, 0.014]} />
                <meshStandardMaterial color="#334155" metalness={0.8} roughness={0.38} />
              </mesh>
              <mesh rotation={[0, 0, -0.55]}>
                <boxGeometry args={[0.36, 0.032, 0.014]} />
                <meshStandardMaterial color="#334155" metalness={0.8} roughness={0.38} />
              </mesh>
            </group>
          ))}
        </group>
      </group>
    </group>
  );
};

const MuzzleAndLaserRig: React.FC = () => {
  const frame = useSceneFrame();

  const flashScale =
    frame >= FIRE_FRAME && frame <= FIRE_FRAME + 16
      ? interpolate(frame, [FIRE_FRAME, FIRE_FRAME + 3, FIRE_FRAME + 16], [0.2, 0.92, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  const laserOpacity = interpolate(frame, [0, FIRE_FRAME - 2, FIRE_FRAME + 10], [0.85, 0.85, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <group position={[-8.2, 0, 0]}>
      <mesh position={[0, 1.25, 0]} castShadow receiveShadow>
        <cylinderGeometry args={[0.14, 0.24, 2.5, 16]} />
        <meshStandardMaterial color="#334155" metalness={0.78} roughness={0.34} />
      </mesh>
      <mesh position={[0, 0.08, 0]} receiveShadow>
        <cylinderGeometry args={[0.68, 0.74, 0.16, 20]} />
        <meshStandardMaterial color="#475569" metalness={0.82} roughness={0.3} />
      </mesh>

      <mesh position={[0.65, AXE_EDGE_Y, 0]} rotation={[0, 0, -Math.PI / 2]} castShadow>
        <cylinderGeometry args={[0.31, 0.36, 2.1, 24]} />
        <meshStandardMaterial color="#334155" metalness={0.85} roughness={0.26} />
      </mesh>
      <mesh position={[1.68, AXE_EDGE_Y, 0]} rotation={[0, 0, -Math.PI / 2]} castShadow>
        <cylinderGeometry args={[0.35, 0.35, 0.18, 24]} />
        <meshStandardMaterial color="#94A3B8" metalness={0.9} roughness={0.2} />
      </mesh>

      {laserOpacity > 0.01 && (
        <mesh position={[4.85, AXE_EDGE_Y, 0]} rotation={[0, 0, -Math.PI / 2]}>
          <cylinderGeometry args={[0.02, 0.02, 6.4, 8]} />
          <meshBasicMaterial color="#FF3B5C" transparent opacity={laserOpacity} />
        </mesh>
      )}

      {flashScale > 0.02 && (
        <group position={[1.75, AXE_EDGE_Y, 0]} scale={[flashScale, flashScale, flashScale]}>
          <mesh rotation={[0, 0, -Math.PI / 2]} position={[0.45, 0, 0]}>
            <coneGeometry args={[0.52, 1.45, 28]} />
            <meshBasicMaterial color="#FF9F1C" transparent opacity={0.72} />
          </mesh>
          <mesh rotation={[0, 0, -Math.PI / 2]} position={[0.25, 0, 0]}>
            <coneGeometry args={[0.32, 0.95, 24]} />
            <meshBasicMaterial color="#FFF3B0" transparent opacity={0.92} />
          </mesh>
          <mesh rotation={[0, Math.PI / 2, 0]} position={[0.22, 0, 0]}>
            <torusGeometry args={[0.48, 0.08, 16, 32]} />
            <meshBasicMaterial color="#E2E8F0" transparent opacity={0.48} />
          </mesh>
        </group>
      )}
    </group>
  );
};

const BulletAssembly: React.FC = () => {
  const frame = useSceneFrame();

  const { fullGeom, frontHalfGeom, backHalfGeom, jacketRimGeom, leadCoreGeom } = useMemo(() => {
    const pts = createBulletLathePoints();
    const full = new THREE.LatheGeometry(pts, 36, 0, Math.PI * 2);
    full.rotateZ(-Math.PI / 2);

    const front = new THREE.LatheGeometry(pts, 28, -Math.PI / 2, Math.PI);
    front.rotateZ(-Math.PI / 2);

    const back = new THREE.LatheGeometry(pts, 28, Math.PI / 2, Math.PI);
    back.rotateZ(-Math.PI / 2);

    const jacketRim = createBulletProfileGeometry(1.0, 1.0);
    // Inset silvery-gray lead core leaving outer copper jacket wall clearly visible around the slice edge!
    const leadCore = createBulletProfileGeometry(0.76, 0.88);

    return {
      fullGeom: full,
      frontHalfGeom: front,
      backHalfGeom: back,
      jacketRimGeom: jacketRim,
      leadCoreGeom: leadCore,
    };
  }, []);

  if (frame < FIRE_FRAME) {
    return null;
  }

  const bulletX = getBulletXBeforeImpact(frame);

  const spinAngle =
    frame <= 240
      ? (frame - FIRE_FRAME) * 0.42
      : (240 - FIRE_FRAME) * 0.42 + (frame - 240) * 0.045;

  if (frame < IMPACT_FRAME) {
    const shockOpacity = interpolate(frame, [FIRE_FRAME + 8, FIRE_FRAME + 28, 240, 344], [0, 0.36, 0.32, 0.14], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <group position={[bulletX, AXE_EDGE_Y, 0]}>
        <mesh geometry={fullGeom} rotation={[spinAngle, 0, 0]} castShadow receiveShadow>
          <meshStandardMaterial color="#E07D36" metalness={0.88} roughness={0.2} />
        </mesh>
        <mesh position={[-0.702, 0, 0]} rotation={[0, -Math.PI / 2, 0]}>
          <circleGeometry args={[0.20, 24]} />
          <meshStandardMaterial color="#94A3B8" metalness={0.65} roughness={0.42} />
        </mesh>
        <mesh position={[-0.25, 0, 0]} rotation={[0, 0, -Math.PI / 2]}>
          <coneGeometry args={[0.68, 1.9, 28, 1, true]} />
          <meshBasicMaterial
            color="#E0F2FE"
            transparent
            opacity={shockOpacity}
            side={THREE.DoubleSide}
          />
        </mesh>
        <mesh position={[-0.85, 0, 0]} rotation={[0, 0, -Math.PI / 2]}>
          <coneGeometry args={[0.92, 2.35, 28, 1, true]} />
          <meshBasicMaterial
            color="#BAE6FD"
            transparent
            opacity={shockOpacity * 0.65}
            side={THREE.DoubleSide}
          />
        </mesh>
      </group>
    );
  }

  // Post-impact split kinematics: wedge angle cleanly splits +Z (front-right) and -Z (back-left)
  // with strong lateral opening right across frames 346..365 so blade cleavage is crystal clear!
  const dtFrames = frame - IMPACT_FRAME;
  const forwardX = interpolate(dtFrames, [0, 8, 20, 130, 255], [-0.35, 1.15, 1.68, 2.3, 2.75], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.quad),
  });
  const wedgeZ = interpolate(dtFrames, [0, 8, 20, 130, 255], [0.16, 0.56, 0.84, 1.25, 1.48], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.quad),
  });

  // Arc onto cobalt studio floor, resting flush cleanly
  const arcP = interpolate(dtFrames, [0, 145], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.in(Easing.quad),
  });
  const dropY = interpolate(arcP, [0, 1], [AXE_EDGE_Y, 0.24]);
  const grounded = arcP >= 0.99;

  const heatGlow = interpolate(frame, [IMPACT_FRAME, IMPACT_FRAME + 90], [1.7, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Peel rotation so front half deflects cleanly front-left (+Z) and back half exposes silver lead core (+Z face)
  const frontRotX = interpolate(dtFrames, [0, 145], [0.18, 0.0], { extrapolateRight: "clamp" });
  const frontRotY = interpolate(dtFrames, [0, 145], [-0.36, -0.78], { extrapolateRight: "clamp" });
  const frontRotZ = grounded ? 0.0 : interpolate(dtFrames, [0, 145], [0.18, -0.15]);

  const backRotX = interpolate(dtFrames, [0, 145], [-0.22, -Math.PI * 0.36], {
    extrapolateRight: "clamp",
  });
  const backRotY = interpolate(dtFrames, [0, 145], [0.34, 0.55], { extrapolateRight: "clamp" });
  const backRotZ = grounded ? 0.0 : interpolate(dtFrames, [0, 145], [-0.14, 0.0]);

  // Adjust resting Y for back half lying cut-face up at ~PI/2
  const backY = grounded ? 0.24 : Math.max(0.24, dropY);

  return (
    <group>
      {/* Front (+Z) sliced half: exterior copper jacket */}
      <group
        position={[forwardX, dropY, wedgeZ]}
        rotation={[frontRotX, frontRotY, frontRotZ]}
      >
        <mesh geometry={frontHalfGeom} castShadow receiveShadow>
          <meshStandardMaterial color="#E07D36" metalness={0.88} roughness={0.2} />
        </mesh>
        <mesh geometry={jacketRimGeom} position={[0, 0, -0.002]} rotation={[0, Math.PI, 0]}>
          <meshStandardMaterial
            color="#D97736"
            metalness={0.85}
            roughness={0.26}
            emissive="#FF6B1A"
            emissiveIntensity={heatGlow * 0.65}
          />
        </mesh>
        <mesh geometry={leadCoreGeom} position={[-0.04, 0, -0.005]} rotation={[0, Math.PI, 0]}>
          <meshStandardMaterial color="#8A96A8" metalness={0.62} roughness={0.44} />
        </mesh>
      </group>

      {/* Back (-Z) sliced half: cut-face angled toward camera showing copper rim + recessed lead core! */}
      <group
        position={[forwardX - 0.14, backY, -wedgeZ]}
        rotation={[backRotX, backRotY, backRotZ]}
      >
        <mesh geometry={backHalfGeom} castShadow receiveShadow>
          <meshStandardMaterial color="#E07D36" metalness={0.88} roughness={0.2} />
        </mesh>
        <mesh geometry={jacketRimGeom} position={[0, 0, 0.002]}>
          <meshStandardMaterial
            color="#D97736"
            metalness={0.85}
            roughness={0.26}
            emissive="#FF6B1A"
            emissiveIntensity={heatGlow * 0.65}
          />
        </mesh>
        <mesh geometry={leadCoreGeom} position={[-0.04, 0, 0.005]}>
          <meshStandardMaterial color="#8A96A8" metalness={0.62} roughness={0.44} />
        </mesh>
      </group>
    </group>
  );
};

const ShatterDebrisSystem: React.FC = () => {
  const frame = useSceneFrame();

  const shards: ShardSeed[] = useMemo(() => {
    return Array.from({ length: 54 }, (_, idx) => {
      const r1 = pseudoRandom(idx + 11);
      const r2 = pseudoRandom(idx + 73);
      const r3 = pseudoRandom(idx + 157);
      const r4 = pseudoRandom(idx + 241);
      const isEmber = idx >= 30;
      const speed = isEmber ? 3.8 + r1 * 5.8 : 1.2 + r1 * 3.0;
      return {
        id: idx,
        vx: speed * (0.55 + r2 * 0.8),
        vy: (r2 - 0.34) * (isEmber ? 5.6 : 3.4),
        vz: (r3 - 0.5) * (isEmber ? 5.8 : 3.8),
        rx: (r1 - 0.5) * 16,
        ry: (r2 - 0.5) * 16,
        rz: (r3 - 0.5) * 16,
        sx: isEmber ? 0.045 + r4 * 0.05 : 0.036 + r4 * 0.05,
        sy: isEmber ? 0.012 + r3 * 0.014 : 0.014 + r3 * 0.025,
        sz: isEmber ? 0.012 + r1 * 0.014 : 0.028 + r2 * 0.045,
        yOffset: (r3 - 0.5) * 0.25,
        zOffset: (r4 - 0.5) * 0.14,
        isCopper: r4 > 0.28,
        isEmber,
      };
    });
  }, []);

  if (frame < IMPACT_FRAME) {
    return null;
  }

  const dtFrames = frame - IMPACT_FRAME;
  const t = dtFrames < 45 ? (dtFrames / 30) * 0.55 : (45 / 30) * 0.55 + (dtFrames - 45) / 30;
  const gravity = 3.6;

  return (
    <group>
      {shards.map((s) => {
        const px = -0.1 + s.vx * t * (1 - 0.12 * Math.min(2.2, t));
        const rawY = AXE_EDGE_Y + s.yOffset + s.vy * t - 0.5 * gravity * t * t;
        const py = Math.max(0.05, rawY);
        const pz = s.zOffset + s.vz * t;
        const settled = rawY <= 0.05;

        if (s.isEmber && t > 1.35) {
          return null;
        }

        const emberGlow = s.isEmber
          ? Math.max(0.25, 2.8 * Math.exp(-t * 1.6))
          : 0.28 * Math.exp(-t * 2.2);

        return (
          <mesh
            key={s.id}
            position={[px, py, pz]}
            rotation={[settled ? 0 : s.rx * t, s.ry * t, settled ? 0 : s.rz * t]}
            scale={[s.sx, s.sy, s.sz]}
            castShadow={!s.isEmber}
          >
            {s.isEmber ? <boxGeometry args={[1, 1, 1]} /> : <tetrahedronGeometry args={[1, 0]} />}
            <meshStandardMaterial
              color={s.isEmber ? "#FFE066" : s.isCopper ? "#D97736" : "#8A96A8"}
              metalness={s.isEmber ? 0.1 : 0.9}
              roughness={s.isEmber ? 0.15 : 0.24}
              emissive={s.isEmber ? "#FF7B00" : "#FF8822"}
              emissiveIntensity={emberGlow}
            />
          </mesh>
        );
      })}
    </group>
  );
};

export const BulletSlice3DCanvas: React.FC<{
  readonly overrideFrame?: number;
}> = ({ overrideFrame }) => {
  const currentFrame = useCurrentFrame();
  const frame = overrideFrame ?? currentFrame;
  const { width, height } = useVideoConfig();
  const initialPose = getCameraPoseForFrame(overrideFrame ?? 0);

  const impactSparkLight =
    frame >= IMPACT_FRAME
      ? interpolate(frame, [IMPACT_FRAME, IMPACT_FRAME + 35], [14, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  return (
    <ThreeCanvas
      width={width}
      height={height}
      shadows
      dpr={[1, 2]}
      camera={{ fov: initialPose.fov, position: initialPose.pos, near: 0.1, far: 160 }}
      gl={{ antialias: true }}
    >
      <FrameOverrideContext.Provider value={overrideFrame}>
        <color attach="background" args={["#9ED0F6"]} />
        <fog attach="fog" args={["#B8DDF8", 24, 72]} />

        <hemisphereLight args={["#E6F4FF", "#2364C7", 1.1]} />
        <directionalLight
          position={[7, 15, 10]}
          intensity={2.2}
          castShadow
          shadow-mapSize={[2048, 2048]}
          shadow-camera-left={-18}
          shadow-camera-right={18}
          shadow-camera-top={16}
          shadow-camera-bottom={-12}
          shadow-camera-near={1}
          shadow-camera-far={45}
        />
        <directionalLight position={[-3, 7, 12]} intensity={1.35} color="#EFF8FF" />
        <directionalLight position={[-10, 6, -7]} intensity={1.1} color="#BAE6FD" />
        <pointLight
          position={[0.2, AXE_EDGE_Y, 1.8]}
          intensity={impactSparkLight}
          distance={9}
          color="#FF922B"
        />

        <CameraRig />
        <SkyStudioEnvironment />
        <MuzzleAndLaserRig />
        <AxeAndRigAssembly />
        <BulletAssembly />
        <ShatterDebrisSystem />
      </FrameOverrideContext.Provider>
    </ThreeCanvas>
  );
};
