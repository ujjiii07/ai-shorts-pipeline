import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import type React from "react";
import { createContext, useContext, useLayoutEffect, useMemo } from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import {
  drawStoryCharacter,
  type CharacterMood,
  type CharacterProp,
  type CharacterRole,
} from "./StoryCharacter2D";
import { getStoryMouthOpen, STORY_TOTAL_FRAMES } from "./storyLipSyncData";

const FrameOverrideContext = createContext<number | undefined>(undefined);

function useSceneFrame(): number {
  const frame = useCurrentFrame();
  const overrideFrame = useContext(FrameOverrideContext);
  return overrideFrame ?? frame;
}

// Story Beat Boundaries matching storyLipSyncData.ts (total 1517f @ 30fps)
const BEAT_1_END = 249; // Hook: Stop marching before bridge
const BEAT_2_END = 493; // 1831 Manchester bridge march
const BEAT_3_END = 777; // Whistling & deck starts bouncing
const BEAT_4_END = 975; // Snap at f849, splash at f928
const BEAT_5_END = 1312; // Scientist resonance workshop
const SNAP_FRAME = 849;
const WHISTLE_FRAME = 652;
const SPLASH_FRAME = 928;

interface StoryCharacter3DProps {
  readonly position: [number, number, number];
  readonly worldOffsetX?: number;
  readonly scale?: number;
  readonly yaw?: number;
  readonly tiltZ?: number;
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
  readonly showShadow?: boolean;
}

const StoryCharacterBillboard: React.FC<StoryCharacter3DProps> = ({
  position,
  worldOffsetX = 0,
  scale = 1,
  yaw,
  tiltZ = 0,
  role,
  mood,
  prop = "none",
  walkCycle,
  mouthOpen,
  armWave = 0,
  leanDeg = 0,
  headTiltDeg = 0,
  squashY = 1,
  walkAmplitude = 1,
  alertMark = false,
  blink = false,
  hatLiftPx = 0,
  hatTiltDeg = 0,
  facing = 1,
  shirtTint,
  showShadow = true,
}) => {
  const frame = useSceneFrame();
  const camPose = getCameraPoseForStory(frame);
  const billboardYaw =
    yaw ??
    Math.atan2(
      camPose.pos[0] - (position[0] + worldOffsetX),
      camPose.pos[2] - position[2]
    );

  const { canvas, texture } = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 680;
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.minFilter = THREE.LinearFilter;
    t.magFilter = THREE.LinearFilter;
    return { canvas: c, texture: t };
  }, []);

  useLayoutEffect(() => {
    return () => {
      texture.dispose();
    };
  }, [texture]);

  useLayoutEffect(() => {
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      return;
    }
    drawStoryCharacter(ctx, canvas.width, canvas.height, {
      role,
      mood,
      prop,
      walkCycle,
      mouthOpen,
      armWave,
      leanDeg,
      headTiltDeg,
      squashY,
      walkAmplitude,
      alertMark,
      blink,
      hatLiftPx,
      hatTiltDeg,
      facing,
      shirtTint,
    });
    texture.needsUpdate = true;
  }, [
    canvas,
    texture,
    role,
    mood,
    prop,
    walkCycle,
    mouthOpen,
    armWave,
    leanDeg,
    headTiltDeg,
    squashY,
    walkAmplitude,
    alertMark,
    blink,
    hatLiftPx,
    hatTiltDeg,
    facing,
    shirtTint,
  ]);

  return (
    <group
      position={position}
      rotation={[0, billboardYaw, tiltZ]}
      scale={[scale, scale, scale]}
    >
      <mesh position={[0, 1.08, 0]}>
        <planeGeometry args={[1.64, 2.18]} />
        <meshBasicMaterial
          map={texture}
          alphaTest={0.28}
          transparent={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      {showShadow && (
        <mesh position={[0, 0.03, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <circleGeometry args={[0.42, 20]} />
          <meshBasicMaterial
            color="#0F172A"
            transparent
            opacity={0.26}
            depthWrite={false}
          />
        </mesh>
      )}
    </group>
  );
};

function createSignTexture(title: string, subtitle: string): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 320;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#FEF3C7";
    ctx.fillRect(0, 0, 512, 320);
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 18;
    ctx.strokeRect(12, 12, 488, 296);

    ctx.fillStyle = "#B91C1C";
    ctx.fillRect(22, 22, 468, 76);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 44px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(title, 256, 62);

    ctx.fillStyle = "#0F172A";
    ctx.font = "900 58px sans-serif";
    ctx.fillText(subtitle, 256, 194);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

function createSkyGradientTexture(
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

function createChalkboardTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 320;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#13312A";
    ctx.fillRect(0, 0, 512, 320);

    // Subtle chalk grid
    ctx.strokeStyle = "rgba(226, 232, 240, 0.11)";
    ctx.lineWidth = 2;
    for (let x = 32; x < 512; x += 48) {
      ctx.beginPath();
      ctx.moveTo(x, 16);
      ctx.lineTo(x, 304);
      ctx.stroke();
    }
    for (let y = 32; y < 320; y += 48) {
      ctx.beginPath();
      ctx.moveTo(16, y);
      ctx.lineTo(496, y);
      ctx.stroke();
    }

    // Center dashed axis
    ctx.save();
    ctx.setLineDash([10, 8]);
    ctx.strokeStyle = "rgba(255, 255, 255, 0.35)";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(34, 162);
    ctx.lineTo(478, 162);
    ctx.stroke();
    ctx.restore();

    // Chalk labels
    ctx.fillStyle = "#FDE68A";
    ctx.font = "900 30px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("NATURAL FREQUENCY (f₀)", 256, 46);

    ctx.fillStyle = "rgba(186, 230, 253, 0.94)";
    ctx.font = "700 20px sans-serif";
    ctx.textAlign = "right";
    ctx.fillText("TINY STEPS × BEAT = GIANT SWING!", 486, 286);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

const WORLD_UP = new THREE.Vector3(0, 1, 0);

function catenaryYAtZ(z: number): number {
  const t = THREE.MathUtils.clamp((3.85 - z) / 8.5, 0, 1);
  return 2.88 - Math.sin(t * Math.PI) * 1.32;
}

const RodBetweenPoints: React.FC<{
  readonly start: [number, number, number];
  readonly end: [number, number, number];
  readonly radius: number;
  readonly color: string;
  readonly metalness?: number;
  readonly roughness?: number;
}> = ({ start, end, radius, color, metalness = 0.72, roughness = 0.3 }) => {
  const dx = end[0] - start[0];
  const dy = end[1] - start[1];
  const dz = end[2] - start[2];
  const len = Math.hypot(dx, dy, dz);
  if (len < 0.01) {
    return null;
  }
  const midX = (start[0] + end[0]) * 0.5;
  const midY = (start[1] + end[1]) * 0.5;
  const midZ = (start[2] + end[2]) * 0.5;
  const dir = new THREE.Vector3(dx / len, dy / len, dz / len);
  const quat = new THREE.Quaternion().setFromUnitVectors(WORLD_UP, dir);
  const euler = new THREE.Euler().setFromQuaternion(quat);

  return (
    <mesh position={[midX, midY, midZ]} rotation={[euler.x, euler.y, euler.z]}>
      <cylinderGeometry args={[radius, radius, len, 8]} />
      <meshStandardMaterial
        color={color}
        metalness={metalness}
        roughness={roughness}
      />
    </mesh>
  );
};

const SuspensionCableTube: React.FC<{
  readonly points: Array<[number, number, number]>;
  readonly radius?: number;
  readonly color?: string;
}> = ({ points, radius = 0.044, color = "#1E293B" }) => {
  const key = points
    .map((p) => `${p[0].toFixed(3)},${p[1].toFixed(3)},${p[2].toFixed(3)}`)
    .join("|");
  const geometry = useMemo(() => {
    const vecs = points.map((p) => new THREE.Vector3(p[0], p[1], p[2]));
    const curve = new THREE.CatmullRomCurve3(vecs);
    return new THREE.TubeGeometry(curve, 28, radius, 8, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, radius]);

  useLayoutEffect(() => {
    return () => {
      geometry.dispose();
    };
  }, [geometry]);

  return (
    <mesh geometry={geometry} castShadow>
      <meshStandardMaterial color={color} metalness={0.68} roughness={0.32} />
    </mesh>
  );
};

function getCameraPoseForStory(frame: number): {
  pos: [number, number, number];
  lookAt: [number, number, number];
  fov: number;
} {
  const breatheX = Math.sin(frame * 0.045) * 0.05;
  const breatheY = Math.cos(frame * 0.038) * 0.035;

  if (frame < BEAT_1_END) {
    // Beat 1: Open gateway framing down the bridge corridor — crisp halt right before bridge
    const p = interpolate(frame, [0, BEAT_1_END], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.sin),
    });
    return {
      pos: [
        0.44 - p * 0.34 + breatheX,
        2.34 + Math.sin(p * Math.PI) * 0.16 + breatheY,
        9.65 - p * 0.9,
      ],
      lookAt: [0.0, 1.06, 1.85 - p * 0.45],
      fov: 48,
    };
  }

  if (frame < BEAT_2_END) {
    // Beat 2: Elevated 3/4 side sweep dynamically tracking the proud 1831 march
    const p = interpolate(frame, [BEAT_1_END, BEAT_2_END], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.quad),
    });
    const trackZ = interpolate(frame, [BEAT_1_END, BEAT_2_END], [2.1, -1.5], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [-5.25 + p * 0.72 + breatheX, 3.24 - p * 0.2 + breatheY, trackZ + 3.45],
      lookAt: [0.0, 0.92, trackZ + 0.25],
      fov: 50,
    };
  }

  if (frame < BEAT_3_END) {
    // Beat 3: Elevated 3/4 front-right shot as deck flexes & officer whistles
    const p = interpolate(frame, [BEAT_2_END, BEAT_3_END], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.sin),
    });
    const trackZ = interpolate(frame, [BEAT_2_END, BEAT_3_END], [-0.55, -1.85], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const bounceCam =
      frame >= 540
        ? Math.sin((frame - 540) * 0.25) * (frame >= 690 ? 0.14 : 0.06)
        : 0;
    return {
      pos: [3.75 - p * 0.45 + breatheX, 3.16 + bounceCam, trackZ + 3.9],
      lookAt: [-0.05, 0.9 + bounceCam * 0.45, trackZ + 0.2],
      fov: 50,
    };
  }

  if (frame < BEAT_4_END) {
    // Beat 4: Wide dramatic 3/4 collapse + river plunge
    const snapAge = Math.max(0, frame - SNAP_FRAME);
    const shake =
      frame >= SNAP_FRAME && frame < SNAP_FRAME + 22
        ? Math.sin(snapAge * 2.5) * Math.exp(-snapAge * 0.14) * 0.24
        : 0;
    const zoomDrop = interpolate(
      frame,
      [BEAT_3_END, SNAP_FRAME, BEAT_4_END],
      [0, 0.42, 1.0],
      {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }
    );
    return {
      pos: [
        4.65 - zoomDrop * 0.35 + shake,
        3.05 - zoomDrop * 0.25 + shake * 0.6,
        3.65 - zoomDrop * 0.4,
      ],
      lookAt: [0.0, 0.25 - zoomDrop * 0.85, -1.55],
      fov: 52,
    };
  }

  if (frame < BEAT_5_END) {
    // Beat 5: Engineer's Resonance Chalkboard Stage at X = 40
    const p = interpolate(frame, [BEAT_4_END, BEAT_5_END], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.sin),
    });
    return {
      pos: [40.0 + (p - 0.5) * 0.38, 1.66 + breatheY * 0.5, 6.85 - Math.sin(p * Math.PI) * 0.48],
      lookAt: [40.0, 1.32, 0.0],
      fov: 46,
    };
  }

  // Beat 6: Clear gateway shot showing full "BREAK STEP!" sign + casual recruits
  const p = interpolate(frame, [BEAT_5_END, STORY_TOTAL_FRAMES], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.sin),
  });
  return {
    pos: [0.22 - p * 0.18 + breatheX, 2.25 + breatheY, 9.6 - p * 0.85],
    lookAt: [0.08, 1.02, 1.45 - p * 0.65],
    fov: 50,
  };
}

const StoryCameraRig: React.FC = () => {
  const frame = useSceneFrame();
  const { camera } = useThree();

  useLayoutEffect(() => {
    const pose = getCameraPoseForStory(frame);
    camera.position.set(pose.pos[0], pose.pos[1], pose.pos[2]);
    camera.lookAt(pose.lookAt[0], pose.lookAt[1], pose.lookAt[2]);
    if (camera instanceof THREE.PerspectiveCamera && camera.fov !== pose.fov) {
      camera.fov = pose.fov;
      camera.updateProjectionMatrix();
    }
  }, [frame, camera]);

  return null;
};

interface SplashSeed {
  readonly id: number;
  readonly x: number;
  readonly z: number;
  readonly vx: number;
  readonly vy: number;
  readonly vz: number;
  readonly size: number;
}

function createSplashSeeds(): SplashSeed[] {
  const seeds: SplashSeed[] = [];
  for (let i = 0; i < 36; i += 1) {
    const angle = (i / 36) * Math.PI * 2;
    const r = 0.07 + ((i * 37) % 10) * 0.017;
    seeds.push({
      id: i,
      x: 1.05 + ((i % 5) - 2) * 0.26,
      z: -1.55 + ((i % 4) - 1.5) * 0.62,
      vx: Math.cos(angle) * r,
      vy: 0.2 + ((i * 19) % 10) * 0.019,
      vz: Math.sin(angle) * r,
      size: 0.08 + (i % 4) * 0.036,
    });
  }
  return seeds;
}

const SkyGradientDome: React.FC = () => {
  const frame = useSceneFrame();
  const isWorkshop = frame >= BEAT_4_END && frame < BEAT_5_END;

  const outdoorTex = useMemo(
    () =>
      createSkyGradientTexture([
        [0.0, "#0284C7"],
        [0.34, "#38BDF8"],
        [0.52, "#BAE6FD"],
        [0.64, "#FEF3C7"],
        [0.78, "#DCFCE7"],
        [1.0, "#86EFAC"],
      ]),
    []
  );

  const workshopTex = useMemo(
    () =>
      createSkyGradientTexture([
        [0.0, "#CBD5E1"],
        [0.45, "#F1F5F9"],
        [0.75, "#FEF3C7"],
        [1.0, "#E2E8F0"],
      ]),
    []
  );

  useLayoutEffect(() => {
    return () => {
      outdoorTex.dispose();
      workshopTex.dispose();
    };
  }, [outdoorTex, workshopTex]);

  return (
    <group position={[isWorkshop ? 40 : 0, 2, -2]}>
      <mesh>
        <sphereGeometry args={[76, 24, 16]} />
        <meshBasicMaterial
          map={isWorkshop ? workshopTex : outdoorTex}
          side={THREE.BackSide}
          depthWrite={false}
          fog={false}
          toneMapped={false}
        />
      </mesh>
      {!isWorkshop && (
        <group position={[0.4, 8.9, -36]}>
          <mesh>
            <circleGeometry args={[2.1, 24]} />
            <meshBasicMaterial color="#FEF9C3" fog={false} toneMapped={false} />
          </mesh>
          <mesh position={[0, 0, -0.1]}>
            <circleGeometry args={[3.5, 24]} />
            <meshBasicMaterial
              color="#FDE68A"
              transparent
              opacity={0.32}
              fog={false}
              toneMapped={false}
            />
          </mesh>
        </group>
      )}
    </group>
  );
};

const BroughtonValleyStage: React.FC = () => {
  const frame = useSceneFrame();
  const mouthOpen = getStoryMouthOpen(frame);
  const blinkNow = frame % 112 >= 106;

  const splashSeeds = useMemo(() => createSplashSeeds(), []);
  const signTex = useMemo(() => createSignTexture("NOTICE", "BREAK STEP!"), []);

  useLayoutEffect(() => {
    return () => {
      signTex.dispose();
    };
  }, [signTex]);

  const inBeat1 = frame < BEAT_1_END;
  const inBeat2 = frame >= BEAT_1_END && frame < BEAT_2_END;
  const inBeat3 = frame >= BEAT_2_END && frame < BEAT_3_END;
  const inBeat4 = frame >= BEAT_3_END && frame < BEAT_4_END;
  const inBeat6 = frame >= BEAT_5_END;

  const isCollapsed = inBeat4 && frame >= SNAP_FRAME;
  const snapProgress = isCollapsed
    ? interpolate(frame, [SNAP_FRAME, SNAP_FRAME + 42], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
        easing: Easing.out(Easing.cubic),
      })
    : 0;

  // Marching progression along Z
  let squadZ = 0;
  let marchPhase = frame * 0.24;
  if (inBeat1) {
    // Walk briskly up to the bridge then awkwardly STOP right before entering (at z = 2.18, "stop" @ f65!)
    const walkFrac = interpolate(frame, [0, 66], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.quad),
    });
    squadZ = 4.45 - walkFrac * 2.27;
    marchPhase = frame < 66 ? frame * 0.28 : Math.floor(66 * 0.28);
  } else if (inBeat2) {
    squadZ = interpolate(frame, [BEAT_1_END, BEAT_2_END], [2.1, -1.5], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  } else if (inBeat3) {
    squadZ = interpolate(frame, [BEAT_2_END, BEAT_3_END], [-0.55, -1.85], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    marchPhase = frame * 0.31;
  } else if (inBeat4) {
    squadZ = -1.6;
    marchPhase = frame < SNAP_FRAME ? frame * 0.32 : frame * 0.56;
  } else if (inBeat6) {
    squadZ = interpolate(frame, [BEAT_5_END, STORY_TOTAL_FRAMES], [2.85, -0.8], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  }

  // Bridge oscillation wave (Beat 3 resonance + Beat 4 collapse!)
  const swayIntensity = inBeat3
    ? interpolate(frame, [520, 640, 720, BEAT_3_END], [0.02, 0.16, 0.32, 0.44], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : inBeat4 && frame < SNAP_FRAME
      ? 0.48
      : 0;

  const swayPhase = frame * 0.25;
  const plankIndices = useMemo(() => Array.from({ length: 16 }, (_, i) => i), []);

  const deckHeightAtZ = (zVal: number): { y: number; tilt: number } => {
    const spanT = THREE.MathUtils.clamp((3.6 - zVal) / 8.0, 0, 1);
    const arch = Math.sin(spanT * Math.PI);
    const waveY = Math.sin(swayPhase) * swayIntensity * arch;
    const collapseDrop = isCollapsed ? snapProgress * 1.48 * arch : 0;
    const collapseTilt = isCollapsed ? -snapProgress * 0.56 * arch : 0;
    return {
      y: waveY - collapseDrop,
      tilt: collapseTilt + Math.sin(swayPhase) * swayIntensity * 0.08 * arch,
    };
  };

  // Bolt glow stress before SNAP
  const boltHeat =
    inBeat4 && frame < SNAP_FRAME
      ? interpolate(frame, [BEAT_3_END, SNAP_FRAME - 1], [0.2, 1.0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  // Compact staggered 4-lane formation so all 4 characters keep unobstructed faces in front & side shots
  const squadMembers: Array<{
    id: string;
    role: CharacterRole;
    dx: number;
    dz: number;
    phaseShift: number;
    speedMul: number;
    ampMul: number;
  }> = [
    { id: "officer", role: "officer", dx: 0.46, dz: -0.62, phaseShift: 0, speedMul: 1.0, ampMul: 1.0 },
    {
      id: "sol1",
      role: "soldier",
      dx: -0.46,
      dz: -0.22,
      phaseShift: inBeat6 ? 1.4 : 0,
      speedMul: inBeat6 ? 0.82 : 1.0,
      ampMul: inBeat6 ? 1.24 : 1.0,
    },
    {
      id: "sol2",
      role: "soldier",
      dx: 0.16,
      dz: 0.44,
      phaseShift: inBeat6 ? 2.7 : 0,
      speedMul: inBeat6 ? 1.28 : 1.0,
      ampMul: inBeat6 ? 0.72 : 1.0,
    },
    {
      id: "sol3",
      role: "soldier",
      dx: -0.18,
      dz: 1.05,
      phaseShift: inBeat6 ? 4.2 : 0,
      speedMul: inBeat6 ? 1.06 : 1.0,
      ampMul: inBeat6 ? 1.32 : 1.0,
    },
  ];

  // Main catenary curve control points for continuous TubeGeometry
  const leftCablePoints = useMemo<Array<[number, number, number]>>(
    () =>
      Array.from({ length: 17 }, (_, idx) => {
        const z = 3.85 - (idx / 16) * 8.5;
        return [-1.82, catenaryYAtZ(z), z];
      }),
    []
  );
  const rightIntactPoints = useMemo<Array<[number, number, number]>>(
    () =>
      Array.from({ length: 17 }, (_, idx) => {
        const z = 3.85 - (idx / 16) * 8.5;
        return [1.82, catenaryYAtZ(z), z];
      }),
    []
  );

  // Backstay anchor cables anchoring bridge pylon saddles cleanly to bank stone anchors
  const leftNearBackstayPoints = useMemo<Array<[number, number, number]>>(
    () => [
      [-1.82, 2.88, 3.85],
      [-2.04, 1.54, 5.15],
      [-2.22, 0.24, 6.45],
    ],
    []
  );
  const leftFarBackstayPoints = useMemo<Array<[number, number, number]>>(
    () => [
      [-1.82, 2.88, -4.65],
      [-2.04, 1.54, -5.95],
      [-2.22, 0.24, -7.25],
    ],
    []
  );
  const rightFarBackstayPoints = useMemo<Array<[number, number, number]>>(
    () => [
      [1.82, 2.88, -4.65],
      [2.04, 1.54, -5.95],
      [2.22, 0.24, -7.25],
    ],
    []
  );
  const rightNearBackstayIntact = useMemo<Array<[number, number, number]>>(
    () => [
      [1.82, 2.88, 3.85],
      [2.04, 1.54, 5.15],
      [2.22, 0.24, 6.45],
    ],
    []
  );
  const rightNearBackstaySnapped: Array<[number, number, number]> = isCollapsed
    ? [
        [1.82 + snapProgress * 0.35, 2.88 - snapProgress * 1.45, 3.85 + snapProgress * 0.85],
        [2.04, 1.2 - snapProgress * 0.65, 5.15],
        [2.22, 0.24, 6.45],
      ]
    : [];

  const rightBrokenNearPoints: Array<[number, number, number]> = isCollapsed
    ? [
        [1.82, 2.88, 3.85],
        [1.82, 2.55 - snapProgress * 0.9, 3.1],
        [1.82, 1.95 - snapProgress * 1.9, 2.35],
        [1.82, Math.max(-0.5, 1.35 - snapProgress * 2.15), 1.65],
      ]
    : [];

  const rightBrokenFarPoints: Array<[number, number, number]> = isCollapsed
    ? [
        [1.82, 2.88, -4.65],
        [1.82, 2.45 - snapProgress * 0.9, -3.8],
        [1.82, 1.85 - snapProgress * 1.85, -3.05],
        [1.82, Math.max(-0.6, 1.25 - snapProgress * 2.1), -2.25],
      ]
    : [];

  // Precompute plank poses & curb post tips for connected flexing safety handrails + exact vertical hangers
  const plankStates = plankIndices.map((idx) => {
    const z = 3.35 - idx * 0.5;
    const { y, tilt } = deckHeightAtZ(z);
    const plankCenterY = y - 0.08;
    const cosT = Math.cos(tilt);
    const sinT = Math.sin(tilt);
    const leftEdgeX = -1.72 * cosT;
    const leftEdgeY = plankCenterY - 1.72 * sinT;
    const rightEdgeX = 1.72 * cosT;
    const rightEdgeY = plankCenterY + 1.72 * sinT;
    const railH = 0.42;
    const leftRailTop: [number, number, number] = [
      leftEdgeX - railH * sinT,
      leftEdgeY + railH * cosT,
      z,
    ];
    const rightRailTop: [number, number, number] = [
      rightEdgeX - railH * sinT,
      rightEdgeY + railH * cosT,
      z,
    ];
    return {
      idx,
      z,
      y,
      tilt,
      plankCenterY,
      leftEdge: [leftEdgeX, leftEdgeY, z] as [number, number, number],
      rightEdge: [rightEdgeX, rightEdgeY, z] as [number, number, number],
      leftRailTop,
      rightRailTop,
    };
  });

  // Stomp dust puff timing during Beat 3
  const dustPhase = inBeat3 && frame >= 530 ? Math.abs(Math.sin(swayPhase)) : 0;

  return (
    <group position={[0, 0, 0]}>
      {/* Stylized Soft Layered Clouds */}
      {[
        [-8.5, 6.4, -15, 1.45],
        [4.2, 7.4, -17, 1.9],
        [10.2, 5.8, -14, 1.3],
        [-1.8, 7.9, -20, 1.6],
      ].map(([cx, cy, cz, cs], i) => (
        <group
          key={`cloud-${i}`}
          position={[cx + Math.sin(frame * 0.008 + i * 1.3) * 0.5, cy, cz]}
          scale={[cs, cs, cs]}
        >
          <mesh position={[0, 0, 0]}>
            <sphereGeometry args={[0.92, 14, 14]} />
            <meshStandardMaterial color="#FFFFFF" roughness={0.95} />
          </mesh>
          <mesh position={[-0.75, -0.15, 0]}>
            <sphereGeometry args={[0.68, 14, 14]} />
            <meshStandardMaterial color="#F8FAFC" roughness={0.95} />
          </mesh>
          <mesh position={[0.75, -0.18, 0]}>
            <sphereGeometry args={[0.65, 14, 14]} />
            <meshStandardMaterial color="#FEFCE8" roughness={0.95} />
          </mesh>
        </group>
      ))}

      {/* Distant Atmospheric Hills + Midground Emerald Hills */}
      <mesh position={[0, -3.2, -22]} scale={[2.6, 1.0, 1.1]}>
        <sphereGeometry args={[8.5, 24, 18]} />
        <meshStandardMaterial color="#6EE7B7" roughness={0.95} />
      </mesh>
      <mesh position={[-12, -2.6, -12]} scale={[1.6, 0.9, 1.1]} receiveShadow>
        <sphereGeometry args={[7.5, 24, 18]} />
        <meshStandardMaterial color="#22C55E" roughness={0.92} />
      </mesh>
      <mesh position={[12, -2.8, -13]} scale={[1.5, 0.85, 1.2]} receiveShadow>
        <sphereGeometry args={[7.5, 24, 18]} />
        <meshStandardMaterial color="#16A34A" roughness={0.92} />
      </mesh>

      {/* Near & Far Green River Banks with Rich Earthy Canyon Strata Underneath */}
      <mesh position={[0, -0.22, 7.2]} receiveShadow>
        <boxGeometry args={[28, 0.44, 7.2]} />
        <meshStandardMaterial color="#4ADE80" roughness={0.9} />
      </mesh>
      <mesh position={[0, -1.28, 7.2]} receiveShadow>
        <boxGeometry args={[28, 1.7, 7.15]} />
        <meshStandardMaterial color="#785233" roughness={0.95} />
      </mesh>

      <mesh position={[0, -0.22, -8.2]} receiveShadow>
        <boxGeometry args={[28, 0.44, 7.6]} />
        <meshStandardMaterial color="#22C55E" roughness={0.9} />
      </mesh>
      <mesh position={[0, -1.28, -8.2]} receiveShadow>
        <boxGeometry args={[28, 1.7, 7.55]} />
        <meshStandardMaterial color="#6B4423" roughness={0.95} />
      </mesh>

      {/* Warm Gravel Approach Road & Curbs leading cleanly onto Bridge Deck */}
      <mesh position={[0, 0.015, 7.2]} receiveShadow>
        <boxGeometry args={[3.25, 0.04, 7.2]} />
        <meshStandardMaterial color="#D6B48C" roughness={0.94} />
      </mesh>
      <mesh position={[0, 0.015, -8.2]} receiveShadow>
        <boxGeometry args={[3.25, 0.04, 7.5]} />
        <meshStandardMaterial color="#C8A57B" roughness={0.94} />
      </mesh>
      {[-1.72, 1.72].map((cx, idx) => (
        <group key={`curb-${idx}`}>
          <mesh position={[cx, 0.05, 7.2]} receiveShadow>
            <boxGeometry args={[0.18, 0.1, 7.2]} />
            <meshStandardMaterial color="#94A3B8" roughness={0.88} />
          </mesh>
          <mesh position={[cx, 0.05, -8.2]} receiveShadow>
            <boxGeometry args={[0.18, 0.1, 7.5]} />
            <meshStandardMaterial color="#64748B" roughness={0.88} />
          </mesh>
        </group>
      ))}

      {/* River Water Below Bridge (deep teal base + shiny water surface + scrolling shoreline foam) */}
      <mesh position={[0, -2.08, -0.5]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[28, 9.6]} />
        <meshStandardMaterial color="#0369A1" roughness={0.4} metalness={0.18} />
      </mesh>
      <mesh position={[0, -2.03, -0.5]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[26, 8.8]} />
        <meshStandardMaterial
          color="#0EA5E9"
          roughness={0.22}
          metalness={0.2}
          transparent
          opacity={0.78}
        />
      </mesh>
      {[-3.4, -1.8, -0.2, 1.5, 2.8].map((rz, idx) => (
        <mesh
          key={`ripple-${idx}`}
          position={[Math.sin(frame * 0.055 + idx * 1.4) * 1.7, -2.0, rz]}
          rotation={[-Math.PI / 2, 0, 0]}
        >
          <planeGeometry args={[3.4 - (idx % 2) * 0.7, 0.14]} />
          <meshBasicMaterial color="#BAE6FD" transparent opacity={0.58} />
        </mesh>
      ))}

      {/* Shoreline River Boulders */}
      {[
        [-3.2, -1.9, 3.35, 0.42],
        [3.4, -1.88, 3.3, 0.48],
        [-3.6, -1.9, -4.15, 0.52],
        [3.2, -1.86, -4.1, 0.46],
        [-5.4, 0.08, 4.4, 0.35],
        [5.2, 0.08, 4.5, 0.32],
      ].map(([bx, by, bz, bs], idx) => (
        <mesh key={`rock-${idx}`} position={[bx, by, bz]} scale={[bs * 1.3, bs * 0.85, bs]}>
          <dodecahedronGeometry args={[1, 0]} />
          <meshStandardMaterial color={idx % 2 === 0 ? "#64748B" : "#94A3B8"} roughness={0.92} />
        </mesh>
      ))}

      {/* Multi-Cluster Lush Stylized Trees & Bank Shrubs */}
      {[
        [-4.8, 0, 5.4, 1.05],
        [5.2, 0, 5.7, 0.95],
        [-6.2, 0, -5.8, 1.25],
        [4.9, 0, -5.5, 1.15],
        [-9.2, 0, -6.5, 1.3],
      ].map(([tx, ty, tz, ts], i) => (
        <group key={`tree-${i}`} position={[tx, ty, tz]} scale={[ts, ts, ts]}>
          <mesh position={[0, 0.7, 0]} castShadow>
            <cylinderGeometry args={[0.15, 0.22, 1.4, 10]} />
            <meshStandardMaterial color="#78350F" roughness={0.9} />
          </mesh>
          <mesh position={[0, 1.85, 0]} castShadow>
            <dodecahedronGeometry args={[0.88, 1]} />
            <meshStandardMaterial color="#15803D" roughness={0.85} />
          </mesh>
          <mesh position={[-0.62, 1.48, 0.24]} castShadow>
            <dodecahedronGeometry args={[0.56, 1]} />
            <meshStandardMaterial color="#16A34A" roughness={0.86} />
          </mesh>
          <mesh position={[0.62, 1.54, -0.2]} castShadow>
            <dodecahedronGeometry args={[0.54, 1]} />
            <meshStandardMaterial color="#15803D" roughness={0.86} />
          </mesh>
        </group>
      ))}

      {/* Stone Anchor Blocks for Backstay Cables */}
      {[
        [-2.22, 0.18, 6.45],
        [2.22, 0.18, 6.45],
        [-2.22, 0.18, -7.25],
        [2.22, 0.18, -7.25],
      ].map(([ax, ay, az], idx) => (
        <group key={`anchor-${idx}`} position={[ax, ay, az]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[0.58, 0.42, 0.62]} />
            <meshStandardMaterial color="#CBD5E1" roughness={0.88} />
          </mesh>
          <mesh position={[0, 0.16, 0]}>
            <cylinderGeometry args={[0.12, 0.12, 0.24, 10]} />
            <meshStandardMaterial color="#334155" metalness={0.7} roughness={0.32} />
          </mesh>
        </group>
      ))}

      {/* Open Twin Stone Suspension Pylon Piers + Iron Cable Saddles */}
      {[3.85, -4.65].map((pz, bankIdx) => (
        <group key={`pylon-${bankIdx}`} position={[0, 0, pz]}>
          {[-2.08, 2.08].map((px, sideIdx) => (
            <group key={`col-${sideIdx}`} position={[px, 1.45, 0]}>
              <mesh position={[0, -1.25, 0]} castShadow receiveShadow>
                <boxGeometry args={[0.68, 0.56, 0.68]} />
                <meshStandardMaterial color="#B89B72" roughness={0.9} />
              </mesh>
              <mesh castShadow receiveShadow>
                <boxGeometry args={[0.48, 3.1, 0.48]} />
                <meshStandardMaterial color="#D6B288" roughness={0.88} />
              </mesh>
              <mesh position={[0, 1.62, 0]} castShadow>
                <boxGeometry args={[0.62, 0.22, 0.62]} />
                <meshStandardMaterial color="#94A3B8" metalness={0.5} roughness={0.4} />
              </mesh>
              <mesh position={[0, 1.84, 0]} castShadow>
                <coneGeometry args={[0.36, 0.34, 4]} />
                <meshStandardMaterial color="#C89F72" roughness={0.86} />
              </mesh>
              {/* Iron Cable Saddle Clamp connecting pier cleanly into x = ±1.82 cable */}
              <mesh position={[px > 0 ? -0.26 : 0.26, 1.43, 0]} castShadow>
                <boxGeometry args={[0.28, 0.22, 0.34]} />
                <meshStandardMaterial color="#334155" metalness={0.7} roughness={0.32} />
              </mesh>
            </group>
          ))}
          {/* Subtle slender top iron tie-rod ONLY on far tower for authentic skyline silhouette */}
          {bankIdx === 1 && (
            <mesh position={[0, 3.04, 0]} castShadow>
              <boxGeometry args={[4.1, 0.12, 0.14]} />
              <meshStandardMaterial color="#334155" metalness={0.65} roughness={0.35} />
            </mesh>
          )}
        </group>
      ))}

      {/* Backstay Anchor Cables & Overhead Catenary Suspension Cables */}
      <SuspensionCableTube points={leftCablePoints} />
      <SuspensionCableTube points={leftNearBackstayPoints} radius={0.036} />
      <SuspensionCableTube points={leftFarBackstayPoints} radius={0.036} />
      <SuspensionCableTube points={rightFarBackstayPoints} radius={0.036} />
      {!isCollapsed ? (
        <>
          <SuspensionCableTube points={rightIntactPoints} />
          <SuspensionCableTube points={rightNearBackstayIntact} radius={0.036} />
        </>
      ) : (
        <>
          <SuspensionCableTube points={rightBrokenNearPoints} />
          <SuspensionCableTube points={rightBrokenFarPoints} />
          <SuspensionCableTube points={rightNearBackstaySnapped} radius={0.036} />
        </>
      )}

      {/* Segmented Iron & Warm Oak Suspension Deck */}
      {plankStates.map((ps) => (
        <group
          key={`plank-${ps.idx}`}
          position={[0, ps.plankCenterY, ps.z]}
          rotation={[0, 0, ps.tilt]}
        >
          <mesh castShadow receiveShadow>
            <boxGeometry args={[3.55, 0.16, 0.44]} />
            <meshStandardMaterial
              color={ps.idx % 2 === 0 ? "#B45309" : "#92400E"}
              roughness={0.8}
            />
          </mesh>
          {/* Steel Deck Edge Stringers */}
          <mesh position={[-1.74, 0.01, 0]}>
            <boxGeometry args={[0.08, 0.18, 0.46]} />
            <meshStandardMaterial color="#334155" metalness={0.6} roughness={0.38} />
          </mesh>
          <mesh position={[1.74, 0.01, 0]}>
            <boxGeometry args={[0.08, 0.18, 0.46]} />
            <meshStandardMaterial color="#334155" metalness={0.6} roughness={0.38} />
          </mesh>
          {/* Low curb posts (every 3rd plank) */}
          {ps.idx % 3 === 0 && (
            <>
              <mesh position={[-1.72, 0.22, 0]}>
                <boxGeometry args={[0.06, 0.42, 0.06]} />
                <meshStandardMaterial color="#1E293B" metalness={0.6} roughness={0.35} />
              </mesh>
              <mesh position={[1.72, 0.22, 0]}>
                <boxGeometry args={[0.06, 0.42, 0.06]} />
                <meshStandardMaterial color="#1E293B" metalness={0.6} roughness={0.35} />
              </mesh>
            </>
          )}
        </group>
      ))}

      {/* Connected Flexing Safety Handrails */}
      {plankStates.slice(0, -1).map((ps, idx) => {
        const next = plankStates[idx + 1];
        if (isCollapsed && (idx === 7 || idx === 8)) {
          return null;
        }
        return (
          <group key={`raillink-${idx}`}>
            <RodBetweenPoints
              start={ps.leftRailTop}
              end={next.leftRailTop}
              radius={0.026}
              color="#334155"
            />
            <RodBetweenPoints
              start={ps.rightRailTop}
              end={next.rightRailTop}
              radius={0.026}
              color="#334155"
            />
          </group>
        );
      })}

      {/* Exact Vertical Hanger Wires */}
      {plankStates.map((ps) => {
        if (ps.idx % 4 !== 2) {
          return null;
        }
        const topY = catenaryYAtZ(ps.z);
        const showRightHanger = !isCollapsed || ps.idx < 3 || ps.idx > 12;
        return (
          <group key={`hangers-${ps.idx}`}>
            <RodBetweenPoints
              start={[-1.82, topY, ps.z]}
              end={ps.leftEdge}
              radius={0.017}
              color="#475569"
            />
            {showRightHanger && (
              <RodBetweenPoints
                start={[1.82, topY, ps.z]}
                end={ps.rightEdge}
                radius={0.017}
                color="#475569"
              />
            )}
          </group>
        );
      })}

      {/* Strained Iron Anchor Bolt at Right Near Pylon (+1.82, 2.88, 3.72) */}
      {(!isCollapsed || frame < SNAP_FRAME + 22) && (
        <mesh
          position={[
            1.82 +
              (isCollapsed
                ? snapProgress * 2.1
                : Math.sin(frame * 1.4) * boltHeat * 0.03),
            2.88 +
              (isCollapsed
                ? snapProgress * 1.3 - snapProgress * snapProgress * 2.4
                : 0),
            3.72,
          ]}
          rotation={[0, 0, isCollapsed ? snapProgress * 6 : 0]}
        >
          <cylinderGeometry args={[0.14, 0.14, 0.36, 10]} />
          <meshStandardMaterial
            color={boltHeat > 0.1 ? "#EF4444" : "#475569"}
            emissive={boltHeat > 0.1 ? "#F97316" : "#000000"}
            emissiveIntensity={boltHeat * 1.6}
            metalness={0.7}
            roughness={0.3}
          />
        </mesh>
      )}

      {/* Expanding crack ring + radial stress sparks right at bolt SNAP! */}
      {isCollapsed && frame < SNAP_FRAME + 20 && (
        <group position={[1.82, 2.88, 3.72]}>
          <mesh
            scale={[
              1 + (frame - SNAP_FRAME) * 0.35,
              1 + (frame - SNAP_FRAME) * 0.35,
              1 + (frame - SNAP_FRAME) * 0.35,
            ]}
          >
            <torusGeometry args={[0.35, 0.06, 10, 24]} />
            <meshBasicMaterial
              color="#FEF08A"
              transparent
              opacity={Math.max(0, 1 - (frame - SNAP_FRAME) / 20)}
            />
          </mesh>
          {Array.from({ length: 8 }, (_, spIdx) => {
            const age = frame - SNAP_FRAME;
            const ang = (spIdx / 8) * Math.PI * 2 + 0.3;
            const dist = 0.25 + age * 0.16;
            const op = Math.max(0, 1 - age / 18);
            return (
              <mesh
                key={`spark-${spIdx}`}
                position={[Math.cos(ang) * dist, Math.sin(ang) * dist, 0.12]}
                rotation={[0, 0, ang]}
              >
                <boxGeometry args={[0.26, 0.05, 0.05]} />
                <meshBasicMaterial
                  color={spIdx % 2 === 0 ? "#FACC15" : "#FB923C"}
                  transparent
                  opacity={op}
                />
              </mesh>
            );
          })}
        </group>
      )}

      {/* Boot Stomp Dust Puffs in Beat 3 */}
      {inBeat3 && dustPhase > 0.45 && (
        <group position={[0, deckHeightAtZ(squadZ).y + 0.06, squadZ]}>
          {[-0.55, 0.55, -0.25, 0.25].map((dx, dIdx) => (
            <mesh
              key={`dust-${dIdx}`}
              position={[
                dx + (dIdx % 2 === 0 ? -0.18 : 0.18) * (1 - dustPhase),
                (1 - dustPhase) * 0.16,
                (dIdx - 1.5) * 0.45,
              ]}
              scale={[0.14 * dustPhase, 0.1 * dustPhase, 0.14 * dustPhase]}
            >
              <icosahedronGeometry args={[1, 1]} />
              <meshBasicMaterial color="#FEF3C7" transparent opacity={0.62 * dustPhase} />
            </mesh>
          ))}
        </group>
      )}

      {/* Beat 6 "BREAK STEP!" Wooden Signpost scaled and mounted cleanly on rear post */}
      {inBeat6 && (
        <group position={[0.92, 0, 2.55]} rotation={[0, -0.26, 0]}>
          <mesh position={[0, 0.45, -0.055]} castShadow>
            <cylinderGeometry args={[0.045, 0.055, 0.9, 10]} />
            <meshStandardMaterial color="#78350F" roughness={0.9} />
          </mesh>
          <mesh position={[0, 1.02, 0]} castShadow>
            <boxGeometry args={[0.92, 0.58, 0.07]} />
            <meshStandardMaterial color="#78350F" roughness={0.85} />
          </mesh>
          <mesh position={[0, 1.02, 0.04]}>
            <planeGeometry args={[0.88, 0.54]} />
            <meshBasicMaterial map={signTex} toneMapped={false} />
          </mesh>
        </group>
      )}

      {/* Redcoat / Modern Squad Characters with Expressive Squash, Lean, Head-Tilt & Gait */}
      {squadMembers.map((m, idx) => {
        const z = squadZ + m.dz;
        const deck = deckHeightAtZ(z);
        const charRole: CharacterRole = inBeat6 ? "modern" : m.role;

        let mood: CharacterMood = "proud";
        let prop: CharacterProp = "none";
        let charY = deck.y;
        let charX = m.dx;
        let tiltZ = 0;
        let hatLiftPx = 0;
        let hatTiltDeg = 0;
        let shirtTint: string | undefined;
        let leanDeg = 0;
        let headTiltDeg = 0;
        let squashY = 1.0;
        let walkAmplitude = 1.0;
        let alertMark = false;

        if (inBeat1) {
          const haltStopFrame = 66;
          walkAmplitude = interpolate(frame, [52, haltStopFrame + 4], [1.06, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          if (frame < haltStopFrame) {
            mood = "proud";
            leanDeg = 4;
            squashY = 1 - Math.abs(Math.cos(marchPhase)) * 0.035;
          } else {
            mood = "worried";
            const stopAge = frame - haltStopFrame;
            // Expressive braking recoil + settle!
            leanDeg =
              stopAge < 14
                ? interpolate(stopAge, [0, 5, 14], [9, -5, 0], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  })
                : 0;
            squashY =
              stopAge < 16
                ? interpolate(stopAge, [0, 4, 10, 16], [0.9, 1.06, 0.98, 1.0], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  })
                : 1.0;
            headTiltDeg = idx % 2 === 0 ? 10 : -7;
            alertMark = m.role === "officer" && frame >= 58 && frame <= 95;
          }
        } else if (inBeat2) {
          walkAmplitude = 1.08;
          headTiltDeg = -4;
          squashY = 1 - Math.abs(Math.cos(marchPhase)) * 0.04;
        } else if (inBeat3) {
          walkAmplitude = 1.18;
          squashY = 0.93 + 0.07 * Math.sin(swayPhase * 2);
          headTiltDeg = Math.sin(swayPhase + idx * 0.5) * 9;
          if (m.role === "officer" && frame >= WHISTLE_FRAME) {
            mood = "whistling";
            prop = "whistle";
          } else {
            mood = frame >= 705 ? "smug" : "proud";
          }
        } else if (inBeat4) {
          if (frame < SNAP_FRAME) {
            mood = "worried";
            leanDeg = Math.sin(swayPhase + idx * 0.4) * 14;
            headTiltDeg = -10;
            walkAmplitude = 0.85;
          } else {
            mood = "panicked";
            walkAmplitude = 1.42;
            const fallP = interpolate(
              frame,
              [SNAP_FRAME + idx * 3, SNAP_FRAME + 70],
              [0, 1],
              {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.in(Easing.quad),
              }
            );
            const plankSurfaceY = deck.y + m.dx * Math.sin(deck.tilt);
            const hopArc = Math.sin(fallP * Math.PI) * 0.72;
            charX = m.dx + fallP * 1.18;
            charY = Math.max(-2.12, plankSurfaceY + hopArc - fallP * 1.68);
            tiltZ = fallP * (idx % 2 === 0 ? -0.45 : 0.42);
            squashY = 1.0 + fallP * 0.12;
            hatLiftPx = 22 + fallP * 68;
            hatTiltDeg = fallP * (idx % 2 === 0 ? -32 : 36);
          }
        } else if (inBeat6) {
          mood = idx % 2 === 0 ? "smug" : "proud";
          charX = m.dx - 0.28;
          walkAmplitude = m.ampMul;
          headTiltDeg = Math.sin(frame * 0.15 + idx * 1.9) * 11;
          leanDeg = Math.cos(frame * 0.11 + idx * 1.3) * 6;
          shirtTint =
            idx === 0
              ? "#1D4ED8"
              : idx === 1
                ? "#4D7C0F"
                : idx === 2
                  ? "#B45309"
                  : "#6D28D9";
        }

        const effectiveMouth =
          m.role === "officer" ? mouthOpen : Math.max(0, mouthOpen * 0.45 - 0.15);

        return (
          <StoryCharacterBillboard
            key={m.id}
            position={[charX, charY, z]}
            scale={m.role === "officer" ? 0.86 : 0.8}
            tiltZ={tiltZ}
            role={charRole}
            mood={mood}
            prop={prop}
            walkCycle={marchPhase * m.speedMul + m.phaseShift}
            mouthOpen={effectiveMouth}
            armWave={frame * 0.35 + idx}
            leanDeg={leanDeg}
            headTiltDeg={headTiltDeg}
            squashY={squashY}
            walkAmplitude={walkAmplitude}
            alertMark={alertMark}
            blink={blinkNow}
            hatLiftPx={hatLiftPx}
            hatTiltDeg={hatTiltDeg}
            facing={-1}
            shirtTint={shirtTint}
            showShadow={!isCollapsed}
          />
        );
      })}

      {/* 3D Cartoon Water Splash Spheres + Rippling Surface Foam when soldiers hit river (~f928) */}
      {inBeat4 && frame >= SPLASH_FRAME && (
        <group position={[0, -1.96, 0]}>
          {splashSeeds.map((s) => {
            const age = frame - SPLASH_FRAME;
            const t = age / 22;
            const px = s.x + s.vx * age * 0.35;
            const py = Math.max(0.02, s.vy * age - 0.015 * age * age);
            const pz = s.z + s.vz * age * 0.35;
            const sc = Math.max(0.01, s.size * (1 - t * 0.25));
            return (
              <mesh
                key={`sp-${s.id}`}
                position={[px, py, pz]}
                scale={[sc, sc, sc]}
              >
                <icosahedronGeometry args={[1, 1]} />
                <meshBasicMaterial
                  color={
                    s.id % 3 === 0
                      ? "#7DD3FC"
                      : s.id % 3 === 1
                        ? "#BAE6FD"
                        : "#FFFFFF"
                  }
                />
              </mesh>
            );
          })}
          {[0.82, 1.35].map((rx, rIdx) => {
            const age = frame - SPLASH_FRAME;
            const ringScale = 0.65 + age * 0.085;
            return (
              <mesh
                key={`wring-${rIdx}`}
                position={[rx, -0.04, -1.55 + rIdx * 0.65]}
                rotation={[-Math.PI / 2, 0, 0]}
                scale={[ringScale, ringScale, 1]}
              >
                <ringGeometry args={[0.55, 0.78, 24]} />
                <meshBasicMaterial
                  color="#FFFFFF"
                  transparent
                  opacity={Math.max(0, 0.85 - age * 0.032)}
                />
              </mesh>
            );
          })}
        </group>
      )}
    </group>
  );
};

const ResonanceLabStage: React.FC = () => {
  const frame = useSceneFrame();
  const mouthOpen = getStoryMouthOpen(frame);
  const blinkNow = frame % 95 >= 90;

  const chalkTex = useMemo(() => createChalkboardTexture(), []);
  useLayoutEffect(() => {
    return () => {
      chalkTex.dispose();
    };
  }, [chalkTex]);

  const beatProgress = interpolate(frame, [BEAT_4_END, BEAT_5_END], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Dramatic wave growth at "natural frequency ... giant swings" (~frame 1145+)
  const waveAmp = interpolate(
    frame,
    [1095, 1145, 1245, BEAT_5_END],
    [0.12, 0.28, 0.62, 0.68],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const waveDots = useMemo(() => Array.from({ length: 24 }, (_, i) => i), []);

  const miniDeckY = 0.9 + Math.sin(frame * 0.22) * waveAmp * 0.18;
  const miniDeckTilt = Math.sin(frame * 0.22) * waveAmp * 0.26;

  return (
    <group position={[40, 0, 0]}>
      {/* Cozy Engineer's Workshop Room (Warm Wood Floor + Wainscoting Wall + Sunbeam) */}
      <mesh position={[0, -0.05, 0]} receiveShadow>
        <boxGeometry args={[12, 0.1, 10]} />
        <meshStandardMaterial color="#B47B48" roughness={0.85} />
      </mesh>
      {/* Sunlit Warm Floor Light Patch */}
      <mesh position={[-0.9, 0.01, 0.5]} rotation={[-Math.PI / 2, 0, 0.25]}>
        <planeGeometry args={[2.8, 3.6]} />
        <meshBasicMaterial color="#FEF3C7" transparent opacity={0.28} depthWrite={false} />
      </mesh>

      {/* Rear Wall Upper Plaster & Lower Oak Wainscoting */}
      <mesh position={[0, 4.1, -3.2]} receiveShadow>
        <boxGeometry args={[14, 5.6, 0.25]} />
        <meshStandardMaterial color="#F8FAFC" roughness={0.92} />
      </mesh>
      <mesh position={[0, 0.72, -3.14]} receiveShadow>
        <boxGeometry args={[14, 1.45, 0.28]} />
        <meshStandardMaterial color="#92400E" roughness={0.85} />
      </mesh>
      <mesh position={[0, 1.47, -3.1]}>
        <boxGeometry args={[14, 0.12, 0.34]} />
        <meshStandardMaterial color="#78350F" roughness={0.8} />
      </mesh>

      {/* Giant Slate Chalkboard with Illustrated Chalk Formula + Live 3D Glowing Wave */}
      <group position={[0.25, 2.38, -2.35]}>
        <mesh castShadow>
          <boxGeometry args={[3.55, 2.25, 0.14]} />
          <meshStandardMaterial color="#78350F" roughness={0.78} />
        </mesh>
        <mesh position={[0, 0, 0.085]}>
          <planeGeometry args={[3.26, 1.96]} />
          <meshBasicMaterial map={chalkTex} toneMapped={false} />
        </mesh>

        {/* Chalk Tray at bottom of board */}
        <mesh position={[0, -1.12, 0.15]}>
          <boxGeometry args={[3.1, 0.09, 0.16]} />
          <meshStandardMaterial color="#92400E" roughness={0.8} />
        </mesh>

        {/* Live Glowing 3D Resonance Wave */}
        {waveDots.map((idx) => {
          const u = (idx / 23) * 2 - 1;
          const x = u * 1.38;
          const envelope = Math.cos(u * Math.PI * 0.5);
          const y = Math.sin(u * Math.PI * 2.0 + frame * 0.22) * waveAmp * envelope;
          return (
            <mesh key={`w-${idx}`} position={[x, y, 0.16]}>
              <sphereGeometry args={[0.072, 10, 10]} />
              <meshBasicMaterial
                color={waveAmp > 0.4 ? "#FACC15" : "#38BDF8"}
              />
            </mesh>
          );
        })}
      </group>

      {/* Scientist Stick-Bean Narrator Tapping Pointer cleanly inside frame */}
      <StoryCharacterBillboard
        position={[-0.84, 0, 0.52]}
        worldOffsetX={40}
        scale={0.9}
        role="scientist"
        mood={beatProgress > 0.45 ? "smug" : "proud"}
        prop="pointer"
        walkCycle={0.25}
        walkAmplitude={0}
        mouthOpen={mouthOpen}
        armWave={frame * 0.25}
        headTiltDeg={Math.sin(frame * 0.18) * 6}
        squashY={1 + mouthOpen * 0.03}
        blink={blinkNow}
        facing={1}
      />

      {/* Miniature Suspension Bridge Test Model on Right Workbench */}
      <group position={[0.92, 0, 0.65]}>
        <mesh position={[0, 0.4, 0]} castShadow receiveShadow>
          <boxGeometry args={[1.34, 0.8, 0.84]} />
          <meshStandardMaterial color="#78350F" roughness={0.85} />
        </mesh>
        {/* Mini towers at ends of workbench */}
        {[-0.48, 0.48].map((mx, i) => (
          <mesh key={`mtower-${i}`} position={[mx, 0.98, 0]} castShadow>
            <boxGeometry args={[0.09, 0.42, 0.42]} />
            <meshStandardMaterial color="#CBD5E1" roughness={0.85} />
          </mesh>
        ))}
        {/* Mini catenary cable arch connecting workbench bridge towers */}
        <SuspensionCableTube
          points={[
            [-0.48, 1.18, 0.14],
            [-0.24, 1.06, 0.14],
            [0.0, 1.01, 0.14],
            [0.24, 1.06, 0.14],
            [0.48, 1.18, 0.14],
          ]}
          radius={0.014}
          color="#1E293B"
        />
        {/* Oscillating Mini Bridge Deck */}
        <mesh
          position={[0, miniDeckY, 0]}
          rotation={[0, 0, miniDeckTilt]}
          castShadow
        >
          <boxGeometry args={[0.96, 0.09, 0.4]} />
          <meshStandardMaterial color="#F59E0B" roughness={0.45} />
        </mesh>
      </group>
    </group>
  );
};

const StoryLightsAndAtmosphere: React.FC = () => {
  const frame = useSceneFrame();
  const isWorkshop = frame >= BEAT_4_END && frame < BEAT_5_END;
  const skyColor = isWorkshop ? "#E2E8F0" : "#38BDF8";
  const fogColor = isWorkshop ? "#E2E8F0" : "#BAE6FD";

  return (
    <>
      <color attach="background" args={[skyColor]} />
      <fog attach="fog" args={[fogColor, 20, 48]} />
      <ambientLight intensity={1.08} color="#FFFBEB" />
      <hemisphereLight args={["#E0F2FE", "#16A34A", 0.78]} />
      <directionalLight
        position={[10, 14, 10]}
        intensity={1.6}
        color="#FFF7ED"
        castShadow
        shadow-mapSize={[1024, 1024]}
      />
      <directionalLight position={[42, 10, 8]} intensity={1.45} color="#FFFBEB" />
    </>
  );
};

export const StoryDiorama3DCanvas: React.FC<{
  readonly overrideFrame?: number;
}> = ({ overrideFrame }) => {
  const { width, height } = useVideoConfig();

  return (
    <FrameOverrideContext.Provider value={overrideFrame}>
      <ThreeCanvas
        width={width}
        height={height}
        shadows
        camera={{ fov: 45, position: [3.6, 2.35, 6.9], near: 0.1, far: 120 }}
      >
        <StoryCameraRig />
        <StoryLightsAndAtmosphere />
        <SkyGradientDome />
        <BroughtonValleyStage />
        <ResonanceLabStage />
      </ThreeCanvas>
    </FrameOverrideContext.Provider>
  );
};
