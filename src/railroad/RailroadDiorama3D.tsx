import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import type React from "react";
import { createContext, useContext, useLayoutEffect, useMemo } from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import {
  drawRailCharacter,
  type RailCharacterMood,
  type RailCharacterProp,
  type RailCharacterRole,
} from "./RailroadCharacter2D";
import {
  BucklingBridgeRails3D,
  CanyonMesaWall,
  CanyonSkyDome,
  createBannerTexture,
  createCalendarTexture,
  createNewspaperTexture,
  FireballExplosion3D,
  LuxuryCoach3D,
  SteamLocomotive3D,
  StraightTrackSegment,
  useDisposableTexture,
} from "./RailroadProps3D";
import {
  getRailroadMouthOpen,
  RAILROAD_TOTAL_FRAMES,
} from "./railroadLipSyncData";

const FrameOverrideContext = createContext<number | undefined>(undefined);

function useSceneFrame(): number {
  const frame = useCurrentFrame();
  const override = useContext(FrameOverrideContext);
  return override ?? frame;
}

export const RAIL_EXPLOSION_FRAME = 2026;
export const RAIL_SNAKE_FRAME = 1970;
export const RAIL_PURPLE_FRAME = 575;

export interface RailroadTimeline {
  readonly totalFrames: number;
  readonly hopStart: number;
  readonly hopEnd: number;
  readonly locoStart: number;
  readonly hookEnd: number;
  readonly race2aEnd: number;
  readonly raceEnd: number;
  readonly crewEnd: number;
  readonly fingerDipStart: number;
  readonly fingerDipDown: number;
  readonly fingerHoldEnd: number;
  readonly fingerHide: number;
  readonly bossAngerFrame: number;
  readonly purpleFrame: number;
  readonly yellStart: number;
  readonly yellEnd: number;
  readonly refuseEnd: number;
  readonly clickety4aEnd: number;
  readonly clickety4bEnd: number;
  readonly clickety4cEnd: number;
  readonly clickety4dSwitch: number;
  readonly clicketyEnd: number;
  readonly summer5aEnd: number;
  readonly coinPeakFrame: number;
  readonly calJulyStart: number;
  readonly summer5bEnd: number;
  readonly smugSpeakStart: number;
  readonly summerEnd: number;
  readonly groanEnd: number;
  readonly gapCloseStart: number;
  readonly gapCloseEnd: number;
  readonly touchingEnd: number;
  readonly snakeFrame: number;
  readonly plungeStart: number;
  readonly explosionFrame: number;
}

export const DEFAULT_RAILROAD_TIMELINE: RailroadTimeline = {
  totalFrames: RAILROAD_TOTAL_FRAMES,
  hopStart: 46,
  hopEnd: 62,
  locoStart: 22,
  hookEnd: 95,
  race2aEnd: 272,
  raceEnd: 371,
  crewEnd: 445,
  fingerDipStart: 470,
  fingerDipDown: 505,
  fingerHoldEnd: 550,
  fingerHide: 565,
  bossAngerFrame: 515,
  purpleFrame: RAIL_PURPLE_FRAME,
  yellStart: 603,
  yellEnd: 648,
  refuseEnd: 699,
  clickety4aEnd: 845,
  clickety4bEnd: 940,
  clickety4cEnd: 1002,
  clickety4dSwitch: 1086,
  clicketyEnd: 1152,
  summer5aEnd: 1255,
  coinPeakFrame: 1300,
  calJulyStart: 1335,
  summer5bEnd: 1412,
  smugSpeakStart: 1460,
  summerEnd: 1525,
  groanEnd: 1730,
  gapCloseStart: 1755,
  gapCloseEnd: 1815,
  touchingEnd: 1875,
  snakeFrame: RAIL_SNAKE_FRAME,
  plungeStart: 1998,
  explosionFrame: RAIL_EXPLOSION_FRAME,
};

const TimelineContext = createContext<RailroadTimeline>(DEFAULT_RAILROAD_TIMELINE);
const MouthGetterContext = createContext<(frame: number) => number>(getRailroadMouthOpen);

function useSceneTimeline(): RailroadTimeline {
  return useContext(TimelineContext);
}

function useSceneMouthGetter(): (frame: number) => number {
  return useContext(MouthGetterContext);
}

interface CameraPose {
  readonly pos: [number, number, number];
  readonly lookAt: [number, number, number];
  readonly fov: number;
}

function getCameraPoseForRailroad(
  frame: number,
  tl: RailroadTimeline
): CameraPose {
  // Beat 1: Close up along canyon tracks, loco roaring in
  if (frame < tl.hookEnd) {
    const push = interpolate(frame, [0, tl.hopEnd, tl.hookEnd], [0, 0.75, 1.15], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const whooshStart = tl.hopEnd + 2;
    const whooshLen = Math.max(1, tl.hookEnd - whooshStart);
    const whooshShake =
      frame >= whooshStart
        ? Math.sin((frame - whooshStart) * 1.9) *
          0.08 *
          Math.max(0, 1 - (frame - whooshStart) / whooshLen)
        : 0;
    return {
      pos: [-0.28 + whooshShake, 1.42 + whooshShake * 0.4, 6.2 - push],
      lookAt: [-0.15, 0.98, 1.2],
      fov: 40,
    };
  }

  // Beat 2A: Panoramic aerial dive over deep canyon & opposing bridges
  if (frame < tl.race2aEnd) {
    const t = interpolate(frame, [tl.hookEnd, tl.race2aEnd], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.cubic),
    });
    return {
      pos: [
        interpolate(t, [0, 1], [-0.8, 0.8]),
        interpolate(t, [0, 0.6, 1], [5.8, 4.3, 3.8]),
        interpolate(t, [0, 1], [16.5, 13.2]),
      ],
      lookAt: [0, interpolate(t, [0, 1], [1.4, 2.0]), 0],
      fov: 48,
    };
  }

  // Beat 2B: Union Terminal prize & gold money bags
  if (frame < tl.raceEnd) {
    const push = interpolate(frame, [tl.race2aEnd, tl.raceEnd], [0, 0.65], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [0.0, 1.85, 8.2 - push],
      lookAt: [0, 1.55, 0],
      fov: 42,
    };
  }

  // Beat 3A: Crew sitting swinging legs on canyon steel girder
  if (frame < tl.crewEnd) {
    const drift = interpolate(frame, [tl.raceEnd, tl.crewEnd], [-0.25, 0.25], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [drift, 1.98, 6.8],
      lookAt: [0, 1.48, 0],
      fov: 42,
    };
  }

  // Beat 3B: Finger gap closeup -> Boss turns purple & yells!
  if (frame < tl.yellEnd) {
    const zoom = interpolate(
      frame,
      [tl.crewEnd, tl.purpleFrame - 10, tl.yellStart, tl.yellEnd],
      [0, 0.35, 0.55, 0.65],
      {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }
    );
    const yellShake =
      frame >= tl.yellStart ? Math.sin((frame - tl.yellStart) * 2.4) * 0.05 : 0;
    return {
      pos: [0.35 - zoom * 0.2 + yellShake, 1.42 + yellShake * 0.5, 6.75 - zoom * 0.35],
      lookAt: [0, 1.15, 1.35],
      fov: 42,
    };
  }

  // Beat 3C: Calm Engineer refuses to close a gap
  if (frame < tl.refuseEnd) {
    return {
      pos: [-0.28, 1.45, 6.45],
      lookAt: [-0.1, 1.18, 1.35],
      fov: 42,
    };
  }

  // Beat 4A: Rival smooth rails + celebration bunting
  if (frame < tl.clickety4aEnd) {
    const pan = interpolate(frame, [tl.refuseEnd, tl.clickety4aEnd], [-0.45, 0.45], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [pan, 1.65, 6.85],
      lookAt: [0, 1.28, 0.4],
      fov: 42,
    };
  }

  // Beat 4B: Luxury green/gold coach gliding smoothly (tea-sipping passenger)
  if (frame < tl.clickety4bEnd) {
    const glide = interpolate(frame, [tl.clickety4aEnd, tl.clickety4bEnd], [-0.55, 0.55], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [glide, 1.55, 4.9],
      lookAt: [glide, 1.32, 0],
      fov: 38,
    };
  }

  // Beat 4C: Shaking Hero wooden cab (Boss sweating over clickety-clack)
  if (frame < tl.clickety4cEnd) {
    const f = frame - tl.clickety4bEnd;
    const clackBounce = Math.abs(Math.sin(f * 0.68)) * 0.08;
    return {
      pos: [Math.sin(f * 1.1) * 0.03, 1.48 + clackBounce, 4.15],
      lookAt: [0, 1.35 + clackBounce * 0.5, 0],
      fov: 38,
    };
  }

  // Beat 4D: Brick station -> Herald newspaper -> ALL ABOARD sign
  if (frame < tl.clicketyEnd) {
    const pan = interpolate(
      frame,
      [tl.clickety4cEnd, tl.clickety4dSwitch - 1, tl.clicketyEnd],
      [-0.15, 0.0, 0.25],
      {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }
    );
    return {
      pos: [pan, 1.68, 7.35],
      lookAt: [0, 1.44, 0.3],
      fov: 42,
    };
  }

  // Beat 5A: Summer canyon heat + green toolbox thermometer & MAY calendar
  if (frame < tl.summer5aEnd) {
    const zoom = interpolate(frame, [tl.clicketyEnd, tl.summer5aEnd], [0, 0.45], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [0.22, 1.42, 5.25 - zoom],
      lookAt: [0.1, 1.08, 0.2],
      fov: 42,
    };
  }

  // Beat 5B: Macro closeup caliper + pink rails + coin (MAY) -> paper (JULY)
  if (frame < tl.summer5bEnd) {
    const slide = interpolate(frame, [tl.summer5aEnd, tl.summer5bEnd], [0.12, -0.06], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [slide, 1.32, 4.45],
      lookAt: [0.12, 0.72, 0.0],
      fov: 40,
    };
  }

  // Beat 5C: Thrilled Boss ("See? Even your gaps know you were wrong.")
  if (frame < tl.summerEnd) {
    return {
      pos: [-0.08, 1.5, 6.4],
      lookAt: [0.02, 1.24, 0.85],
      fov: 42,
    };
  }

  // Beat 6A: Rival smooth tracks groaning + Tycoon under umbrella
  if (frame < tl.groanEnd) {
    const drift = interpolate(frame, [tl.summerEnd, tl.groanEnd], [0, 0.5], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [0.18, 1.5, 6.95 - drift * 0.4],
      lookAt: [0.14, 1.16, 0.4],
      fov: 42,
    };
  }

  // Beat 6B: Engineer grinning as his gaps touch cleanly
  if (frame < tl.touchingEnd) {
    const push = interpolate(frame, [tl.groanEnd, tl.touchingEnd], [0, 0.38], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {
      pos: [-0.1, 1.42, 6.2 - push],
      lookAt: [0.05, 1.12, 0.9],
      fov: 42,
    };
  }

  // Beat 6C-1: High angled view over sunset Arch Bridge showing S-snake buckle & plunge!
  if (frame < tl.explosionFrame) {
    const push = interpolate(
      frame,
      [tl.touchingEnd, tl.snakeFrame, tl.explosionFrame],
      [0, 0.85, 1.45],
      {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
        easing: Easing.inOut(Easing.quad),
      }
    );
    const snakeJolt =
      frame >= tl.snakeFrame
        ? Math.sin((frame - tl.snakeFrame) * 2.1) * 0.06
        : 0;
    return {
      pos: [0.12 + snakeJolt, 4.35 - push * 0.25, 12.6 - push * 0.8],
      lookAt: [0.05, 1.72, -0.8],
      fov: 46,
    };
  }

  // Climax Payoff: Foreground Boss + Engineer shocked before Mushroom Fireball!
  const fExp = frame - tl.explosionFrame;
  const blastShake =
    fExp < 16 ? Math.sin(fExp * 2.8) * 0.1 * (1 - fExp / 16) : 0;
  return {
    pos: [-0.08 + blastShake, 1.98 + blastShake * 0.55, 11.4],
    lookAt: [-0.1, 1.85, -1.2],
    fov: 46,
  };
}

const CameraRig: React.FC = () => {
  const frame = useSceneFrame();
  const tl = useSceneTimeline();
  const { camera } = useThree();
  const pose = getCameraPoseForRailroad(frame, tl);

  useLayoutEffect(() => {
    camera.position.set(...pose.pos);
    camera.lookAt(...pose.lookAt);
    if (camera instanceof THREE.PerspectiveCamera && camera.fov !== pose.fov) {
      camera.fov = pose.fov;
      camera.updateProjectionMatrix();
    }
  }, [camera, pose.fov, pose.lookAt, pose.pos]);

  return null;
};

interface RailChar3DProps {
  readonly position: [number, number, number];
  readonly scale?: number;
  readonly yaw?: number;
  readonly role: RailCharacterRole;
  readonly mood: RailCharacterMood;
  readonly prop?: RailCharacterProp;
  readonly walkCycle: number;
  readonly mouthOpen?: number;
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
  readonly showShadow?: boolean;
}

const RailCharacterBillboard: React.FC<RailChar3DProps> = ({
  position,
  scale = 1,
  yaw,
  role,
  mood,
  prop = "none",
  walkCycle,
  mouthOpen = 0,
  armWave = 0,
  leanDeg = 0,
  headTiltDeg = 0,
  squashY = 1,
  walkAmplitude = 1,
  alertMark = false,
  sweatDrops = false,
  blink = false,
  sitting = false,
  hatLiftPx = 0,
  hatTiltDeg = 0,
  hatLost = false,
  facing = 1,
  purpleAmount,
  steamPhase = 0,
  showShadow = true,
}) => {
  const frame = useSceneFrame();
  const tl = useSceneTimeline();
  const camPose = getCameraPoseForRailroad(frame, tl);
  const billboardYaw =
    yaw ??
    Math.atan2(camPose.pos[0] - position[0], camPose.pos[2] - position[2]);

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
    if (!ctx) return;
    drawRailCharacter(ctx, canvas.width, canvas.height, {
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
      sweatDrops,
      blink,
      sitting,
      hatLiftPx,
      hatTiltDeg,
      hatLost,
      facing,
      purpleAmount,
      steamPhase,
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
    sweatDrops,
    blink,
    sitting,
    hatLiftPx,
    hatTiltDeg,
    hatLost,
    facing,
    purpleAmount,
    steamPhase,
  ]);

  return (
    <group position={position} rotation={[0, billboardYaw, 0]} scale={[scale, scale, scale]}>
      <mesh position={[0, 1.06, 0]}>
        <planeGeometry args={[1.64, 2.18]} />
        <meshBasicMaterial
          map={texture}
          alphaTest={0.28}
          transparent={false}
          side={THREE.DoubleSide}
          toneMapped={false}
        />
      </mesh>
      {showShadow && !sitting && (
        <mesh position={[0, 0.03, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <circleGeometry args={[0.42, 18]} />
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

// =========================================================================
// Beat 1: Sawing Gaps Every 39 Feet + Charging Steam Locomotive
// =========================================================================
const Beat1HookScene: React.FC<{ readonly frame: number }> = ({ frame }) => {
  const tl = useSceneTimeline();
  const hopT = interpolate(frame, [tl.hopStart, tl.hopEnd], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const engX = interpolate(hopT, [0, 1], [-0.55, -1.25]);
  const engY = 0.14 + Math.sin(hopT * Math.PI) * 0.56;
  const engLean = frame < tl.hopStart ? 20 : frame < tl.hopEnd ? -10 : 4;

  const locoZ = interpolate(frame, [tl.locoStart, tl.hookEnd], [-16.0, 8.2], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.in(Easing.quad),
  });

  return (
    <group>
      <CanyonSkyDome mode="canyon" />
      <StraightTrackSegment zStart={-22} zEnd={10} gapAtZ={1.8} gapSize={0.28} />
      <CanyonMesaWall position={[-8.8, -0.5, -2]} rotationY={0.18} />
      <CanyonMesaWall position={[9.2, -0.5, -5]} rotationY={-0.25} />
      <CanyonMesaWall position={[-7.5, -0.2, -14]} scale={[1.3, 1.4, 1.2]} />
      <CanyonMesaWall position={[8.0, -0.2, -16]} scale={[1.2, 1.3, 1.2]} />

      {/* Warm sparks popping while sawing */}
      {frame < tl.hopStart &&
        [0, 1, 2, 3].map((i) => {
          const sp = (frame * 0.18 + i * 0.25) % 1;
          return (
            <mesh
              key={i}
              position={[
                -0.65 + Math.sin(i * 2.1 + frame) * 0.22 * sp,
                0.28 + Math.sin(sp * Math.PI) * 0.35,
                1.8 + Math.cos(i * 1.7) * 0.22 * sp,
              ]}
            >
              <sphereGeometry args={[0.045 * (1 - sp * 0.5), 6, 6]} />
              <meshBasicMaterial color="#FDE047" />
            </mesh>
          );
        })}

      <RailCharacterBillboard
        position={[engX, engY, 2.05]}
        scale={0.82}
        role="engineer"
        mood={frame < tl.hopStart - 2 ? "neutral" : "smirk"}
        prop={frame < tl.hopStart ? "saw" : "none"}
        walkCycle={frame * 0.22}
        walkAmplitude={frame >= tl.hopStart && frame <= tl.hopEnd ? 1.2 : 0.08}
        armWave={frame * 0.36}
        leanDeg={engLean}
        facing={1}
        blink={frame > tl.hookEnd - 17 && frame < tl.hookEnd - 13}
      />

      <SteamLocomotive3D
        position={[0.1, 0.24, locoZ]}
        smokePhase={frame * 0.045}
        headlampGlow={2.9}
        wheelSpin={frame * 0.55}
      />
      <LuxuryCoach3D position={[0.1, 0.24, locoZ - 4.2]} bodyColor="#7C2D12" />
    </group>
  );
};

// =========================================================================
// Beat 2: Deep Canyon Bridge Race + Union Terminal Gold Prize
// =========================================================================
const Beat2RaceScene: React.FC<{ readonly frame: number }> = ({ frame }) => {
  const tl = useSceneTimeline();
  const bannerTex = useDisposableTexture(
    () => createBannerTexture("UNION TERMINAL", "FIRST LINE IN GETS IT ALL!"),
    []
  );
  const moneyTex = useDisposableTexture(() => {
    const c = document.createElement("canvas");
    c.width = 160;
    c.height = 160;
    const ctx = c.getContext("2d");
    if (ctx) {
      ctx.clearRect(0, 0, 160, 160);
      ctx.fillStyle = "#FEF08A";
      ctx.beginPath();
      ctx.arc(80, 80, 68, 0, Math.PI * 2);
      ctx.fill();
      ctx.lineWidth = 10;
      ctx.strokeStyle = "#B45309";
      ctx.stroke();
      ctx.fillStyle = "#1E293B";
      ctx.font = "900 88px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("$", 80, 84);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  }, []);

  if (frame < tl.race2aEnd) {
    // 2A: Towering chasm with opposing steel truss bridges racing across gorge
    const buildProgress = interpolate(frame, [tl.hookEnd, tl.race2aEnd - 12], [0.58, 0.9], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const spanLen = 2.05 * buildProgress;
    const craneSwing = Math.sin(frame * 0.08) * 0.18;

    return (
      <group>
        <CanyonSkyDome mode="abyss" />
        {/* Deep gorge winding river below */}
        <mesh position={[0, -5.8, -1.5]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[60, 60]} />
          <meshBasicMaterial color="#1D4ED8" transparent opacity={0.82} />
        </mesh>

        {/* Wide-framed Canyon Cliffs & Abutments */}
        <CanyonMesaWall position={[-6.45, -6.2, -0.5]} scale={[0.92, 1.85, 1.25]} />
        <CanyonMesaWall position={[6.45, -6.2, -0.5]} scale={[0.92, 1.85, 1.25]} />

        {/* Left Steel Truss Cantilever Bridge (Hero Teal Company) */}
        <group position={[-2.45, 2.25, 0]}>
          {/* Stone pier & vertical trestle leg */}
          <mesh position={[0.15, -2.6, 0]}>
            <boxGeometry args={[0.95, 5.4, 1.3]} />
            <meshStandardMaterial color="#78350F" roughness={0.85} />
          </mesh>
          {/* Main bridge steel deck */}
          <mesh position={[spanLen * 0.5, 0.02, 0]} castShadow>
            <boxGeometry args={[spanLen, 0.24, 1.35]} />
            <meshStandardMaterial color="#334155" metalness={0.68} roughness={0.32} />
          </mesh>
          {/* Steel rail bars along top of deck */}
          {[-0.36, 0.36].map((rz) => (
            <mesh key={rz} position={[spanLen * 0.5, 0.17, rz]}>
              <boxGeometry args={[spanLen, 0.08, 0.09]} />
              <meshStandardMaterial color="#CBD5E1" metalness={0.85} roughness={0.22} />
            </mesh>
          ))}
          {/* Under-deck truss struts */}
          {[0.3, 0.9, 1.5]
            .filter((sx) => sx < spanLen)
            .map((sx, idx) => (
              <mesh key={idx} position={[sx, -0.45, 0]} rotation={[0, 0, 0.55]}>
                <boxGeometry args={[0.14, 1.1, 1.05]} />
                <meshStandardMaterial color="#1E293B" metalness={0.65} />
              </mesh>
            ))}
          {/* Derrick crane lowering yellow girder */}
          <mesh position={[0.25, 0.95, -0.25]}>
            <boxGeometry args={[0.2, 1.8, 0.2]} />
            <meshStandardMaterial color="#B91C1C" />
          </mesh>
          <group position={[0.25, 1.65, -0.25]} rotation={[0, craneSwing, -0.42]}>
            <mesh position={[0.68, 0.08, 0]}>
              <boxGeometry args={[1.55, 0.18, 0.18]} />
              <meshStandardMaterial color="#FACC15" />
            </mesh>
          </group>
          <RailCharacterBillboard
            position={[spanLen * 0.72, 0.21, 0.18]}
            scale={0.66}
            role="engineer"
            mood="grin"
            walkCycle={frame * 0.22}
            walkAmplitude={0.35}
          />
        </group>

        {/* Right Steel Truss Cantilever Bridge (Rival Navy Company) */}
        <group position={[2.45, 2.25, 0]}>
          <mesh position={[-0.15, -2.6, 0]}>
            <boxGeometry args={[0.95, 5.4, 1.3]} />
            <meshStandardMaterial color="#78350F" roughness={0.85} />
          </mesh>
          <mesh position={[-spanLen * 0.5, 0.02, 0]} castShadow>
            <boxGeometry args={[spanLen, 0.24, 1.35]} />
            <meshStandardMaterial color="#1E3A8A" metalness={0.68} roughness={0.32} />
          </mesh>
          {[-0.36, 0.36].map((rz) => (
            <mesh key={rz} position={[-spanLen * 0.5, 0.17, rz]}>
              <boxGeometry args={[spanLen, 0.08, 0.09]} />
              <meshStandardMaterial color="#38BDF8" metalness={0.85} roughness={0.22} />
            </mesh>
          ))}
          {[0.3, 0.9, 1.5]
            .filter((sx) => sx < spanLen)
            .map((sx, idx) => (
              <mesh key={idx} position={[-sx, -0.45, 0]} rotation={[0, 0, -0.55]}>
                <boxGeometry args={[0.14, 1.1, 1.05]} />
                <meshStandardMaterial color="#1E293B" metalness={0.65} />
              </mesh>
            ))}
          <mesh position={[-0.25, 0.95, -0.25]}>
            <boxGeometry args={[0.2, 1.8, 0.2]} />
            <meshStandardMaterial color="#1D4ED8" />
          </mesh>
          <group position={[-0.25, 1.65, -0.25]} rotation={[0, -craneSwing, 0.42]}>
            <mesh position={[-0.68, 0.08, 0]}>
              <boxGeometry args={[1.55, 0.18, 0.18]} />
              <meshStandardMaterial color="#FACC15" />
            </mesh>
          </group>
          <RailCharacterBillboard
            position={[-spanLen * 0.72, 0.21, 0.18]}
            scale={0.66}
            role="rival"
            mood="smug"
            facing={-1}
            walkCycle={frame * 0.25}
            walkAmplitude={0.4}
          />
        </group>
      </group>
    );
  }

  // 2B (272..371): Grand Union Terminal + Red Carpet + Gold Bullion & Moneybags + Tycoon
  return (
    <group>
      <CanyonSkyDome mode="canyon" />
      <mesh position={[0, -0.1, 0]} receiveShadow>
        <boxGeometry args={[26, 0.2, 20]} />
        <meshStandardMaterial color="#EAB308" roughness={0.9} />
      </mesh>
      <mesh position={[0, 0.02, 1.4]} receiveShadow>
        <boxGeometry args={[2.2, 0.04, 6.2]} />
        <meshStandardMaterial color="#DC2626" roughness={0.65} />
      </mesh>

      <group position={[0, 0, -2.0]}>
        <mesh position={[0, 2.3, 0]} castShadow>
          <boxGeometry args={[7.4, 4.6, 1.4]} />
          <meshStandardMaterial color="#9A3412" roughness={0.85} />
        </mesh>
        <mesh position={[0, 1.45, 0.72]}>
          <boxGeometry args={[2.5, 2.7, 0.14]} />
          <meshStandardMaterial
            color="#FEF08A"
            emissive="#F59E0B"
            emissiveIntensity={0.75}
          />
        </mesh>
        {/* Crisp centered Terminal Banner */}
        <mesh position={[0, 3.35, 0.78]}>
          <planeGeometry args={[3.2, 1.38]} />
          <meshBasicMaterial map={bannerTex} toneMapped={false} />
        </mesh>
      </group>

      {/* Stacked Gold Coin Columns + Canvas Money Sacks with crisp "$" medallions */}
      {[
        [0.42, 0.44, 0.8],
        [0.86, 0.44, 0.8],
        [0.64, 0.96, 0.65],
      ].map(([bx, by, bz], i) => (
        <group key={i} position={[bx, by, bz]}>
          <mesh castShadow scale={[1, 1.15, 0.85]}>
            <cylinderGeometry args={[0.24, 0.3, 0.56, 16]} />
            <meshStandardMaterial color="#D97706" roughness={0.65} metalness={0.35} />
          </mesh>
          <mesh position={[0, 0.32, 0]}>
            <cylinderGeometry args={[0.16, 0.22, 0.12, 14]} />
            <meshStandardMaterial color="#B45309" roughness={0.7} />
          </mesh>
          <mesh position={[0, 0.25, 0]}>
            <torusGeometry args={[0.17, 0.03, 8, 16]} />
            <meshStandardMaterial color="#B91C1C" />
          </mesh>
          <mesh position={[0, 0.0, 0.26]}>
            <planeGeometry args={[0.32, 0.32]} />
            <meshBasicMaterial map={moneyTex} transparent alphaTest={0.2} toneMapped={false} />
          </mesh>
        </group>
      ))}
      {/* Stacked Gold Ingot Bars in front */}
      {[
        [0.26, 0.14, 1.35],
        [0.68, 0.14, 1.35],
        [0.47, 0.36, 1.35],
      ].map(([gx, gy, gz], i) => (
        <mesh key={i} position={[gx, gy, gz]} castShadow>
          <boxGeometry args={[0.38, 0.18, 0.22]} />
          <meshStandardMaterial color="#FACC15" metalness={0.85} roughness={0.2} />
        </mesh>
      ))}

      <RailCharacterBillboard
        position={[-0.64, 0.04, 0.95]}
        scale={0.84}
        role="tycoon"
        mood="smug"
        facing={1}
        walkCycle={frame * 0.08}
        walkAmplitude={0.05}
        headTiltDeg={Math.sin(frame * 0.14) * 5}
        blink={frame >= tl.race2aEnd + 60 && frame <= tl.race2aEnd + 68}
      />
    </group>
  );
};

// =========================================================================
// Beat 3: High Girder Sit -> Finger Gap -> Boss Turns Purple -> Refusal
// =========================================================================
const Beat3BossPurpleScene: React.FC<{ readonly frame: number }> = ({ frame }) => {
  const tl = useSceneTimeline();
  const getMouthOpen = useSceneMouthGetter();

  if (frame < tl.crewEnd) {
    // 3A: Crew tightly grouped sitting on red steel girder swinging legs
    return (
      <group>
        <CanyonSkyDome mode="canyon" />
        <CanyonMesaWall position={[-6.8, -2.5, -5]} scale={[1.1, 1.5, 1.2]} />
        <CanyonMesaWall position={[6.8, -2.5, -6]} scale={[1.1, 1.6, 1.2]} />

        <mesh position={[0, 1.14, 0]} castShadow>
          <boxGeometry args={[6.8, 0.24, 0.44]} />
          <meshStandardMaterial color="#B91C1C" metalness={0.62} roughness={0.38} />
        </mesh>
        <mesh position={[0, 1.28, 0]}>
          <boxGeometry args={[6.8, 0.08, 0.56]} />
          <meshStandardMaterial color="#991B1B" metalness={0.65} />
        </mesh>

        <RailCharacterBillboard
          position={[-0.78, 0.88, 0.34]}
          scale={0.72}
          role="boss"
          mood="neutral"
          sitting
          walkCycle={frame * 0.14}
          facing={1}
        />
        <RailCharacterBillboard
          position={[0.0, 0.88, 0.34]}
          scale={0.72}
          role="rival"
          mood="grin"
          sitting
          walkCycle={frame * 0.14 + 1.2}
          facing={1}
        />
        <RailCharacterBillboard
          position={[0.78, 0.88, 0.34]}
          scale={0.72}
          role="engineer"
          mood="grin"
          sitting
          walkCycle={frame * 0.17 + 2.4}
          facing={-1}
          mouthOpen={getMouthOpen(frame)}
        />
      </group>
    );
  }

  // 3B & 3C: Trackside Finger Gap -> Boss Purple Steam -> Calm Refusal (both inside frame!)
  const purpleAmount = interpolate(
    frame,
    [tl.purpleFrame - 6, tl.purpleFrame + 6],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const isBossYelling = frame >= tl.yellStart && frame < tl.yellEnd;
  const fingerDip = interpolate(
    frame,
    [tl.fingerDipStart, tl.fingerDipDown, tl.fingerHoldEnd, tl.fingerHide],
    [1.4, 0.52, 0.52, 1.6],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const birdX = interpolate(frame, [tl.yellEnd, tl.refuseEnd], [-2.5, 2.5], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <group>
      <CanyonSkyDome mode="canyon" />
      <StraightTrackSegment zStart={-14} zEnd={8} gapAtZ={2.05} gapSize={0.34} />
      <CanyonMesaWall position={[-7.8, -0.4, -4]} rotationY={0.22} />
      <CanyonMesaWall position={[8.2, -0.4, -6]} rotationY={-0.18} />

      {frame >= tl.fingerDipStart - 5 && frame < tl.fingerHide + 3 && (
        <group position={[0.68, fingerDip, 2.05]}>
          <mesh position={[0, 0.32, 0]} castShadow>
            <capsuleGeometry args={[0.14, 0.52, 6, 12]} />
            <meshStandardMaterial color="#FDE68A" roughness={0.45} />
          </mesh>
          <mesh position={[0, 0.04, 0]}>
            <sphereGeometry args={[0.145, 10, 10]} />
            <meshStandardMaterial color="#FFFBEB" roughness={0.3} />
          </mesh>
        </group>
      )}

      <RailCharacterBillboard
        position={[0.46, 0.14, 1.28]}
        scale={0.78}
        role="boss"
        mood={
          frame >= tl.purpleFrame
            ? "purpleRage"
            : frame > tl.bossAngerFrame
              ? "angry"
              : "worried"
        }
        prop="cane"
        walkCycle={frame * 0.12}
        walkAmplitude={0.04}
        leanDeg={frame < tl.fingerHoldEnd - 15 ? -16 : frame >= tl.yellStart ? 8 : 2}
        armWave={frame * 0.28}
        mouthOpen={isBossYelling ? getMouthOpen(frame) : 0}
        facing={-1}
        purpleAmount={frame >= tl.yellEnd ? 0.65 : purpleAmount}
        steamPhase={frame * 0.055}
        hatLiftPx={frame >= tl.purpleFrame ? Math.abs(Math.sin(frame * 0.5)) * 26 : 0}
      />

      <RailCharacterBillboard
        position={[-0.58, 0.14, 1.38]}
        scale={0.76}
        role="engineer"
        mood="smirk"
        walkCycle={frame * 0.08}
        walkAmplitude={0.03}
        headTiltDeg={frame >= tl.yellEnd ? Math.sin((frame - tl.yellEnd) * 0.45) * 14 : -4}
        facing={1}
      />

      {frame >= tl.yellEnd && (
        <group position={[birdX, 2.75 + Math.sin(frame * 0.25) * 0.2, -1.5]}>
          <mesh rotation={[0, 0, Math.sin(frame * 0.55) * 0.5]}>
            <boxGeometry args={[0.38, 0.06, 0.18]} />
            <meshStandardMaterial color="#2563EB" />
          </mesh>
        </group>
      )}
    </group>
  );
};

// =========================================================================
// Beat 4: Rival Seamless Track vs Clickety-Clack & Newspapers
// =========================================================================
const Beat4ClicketyScene: React.FC<{ readonly frame: number }> = ({ frame }) => {
  const tl = useSceneTimeline();
  const newsTex = useDisposableTexture(() => createNewspaperTexture(), []);

  if (frame < tl.clickety4aEnd) {
    const buntingColors = ["#EF4444", "#FACC15", "#38BDF8", "#22C55E", "#A855F7"];
    return (
      <group>
        <CanyonSkyDome mode="canyon" />
        <StraightTrackSegment
          zStart={-14}
          zEnd={8}
          railColor="#38BDF8"
          emissiveColor="#0284C7"
          emissiveIntensity={0.25}
        />
        <CanyonMesaWall position={[-8.2, -0.4, -3]} />
        <CanyonMesaWall position={[8.2, -0.4, -5]} />

        {[-1.35, 1.35].map((px) => (
          <mesh key={px} position={[px, 1.75, 0.2]} castShadow>
            <cylinderGeometry args={[0.07, 0.08, 3.5, 8]} />
            <meshStandardMaterial color="#78350F" />
          </mesh>
        ))}
        {[-1.0, -0.5, 0.0, 0.5, 1.0].map((fx, i) => (
          <mesh
            key={fx}
            position={[fx, 3.05 - Math.sin(((fx + 1.35) / 2.7) * Math.PI) * 0.28, 0.2]}
            rotation={[0, 0, Math.PI]}
          >
            <coneGeometry args={[0.2, 0.36, 3]} />
            <meshStandardMaterial color={buntingColors[i % buntingColors.length]} />
          </mesh>
        ))}

        <group position={[1.15, 0.2, -2.5]} rotation={[0, -0.2, 0.28]}>
          <mesh position={[0, 2.0, 0]}>
            <boxGeometry args={[0.28, 4.2, 0.28]} />
            <meshStandardMaterial color="#F59E0B" />
          </mesh>
        </group>

        <RailCharacterBillboard
          position={[-0.64, 0.14, 0.72]}
          scale={0.8}
          role="tycoon"
          mood="grin"
          walkCycle={frame * 0.15}
          walkAmplitude={0.18}
          armWave={frame * 0.25}
          facing={1}
        />
        <RailCharacterBillboard
          position={[0.64, 0.14, 0.72]}
          scale={0.78}
          role="rival"
          mood="grin"
          walkCycle={frame * 0.18}
          walkAmplitude={0.24}
          facing={-1}
        />
      </group>
    );
  }

  if (frame < tl.clickety4bEnd) {
    const bgScroll = ((frame - tl.clickety4aEnd) * 0.35) % 8;
    return (
      <group>
        <CanyonSkyDome mode="canyon" />
        <StraightTrackSegment
          zStart={-14}
          zEnd={10}
          railColor="#38BDF8"
          emissiveColor="#0284C7"
          emissiveIntensity={0.22}
        />
        <CanyonMesaWall position={[-7.5, -0.5, -10 + bgScroll]} />
        <CanyonMesaWall position={[7.5, -0.5, -14 + bgScroll]} />

        <group position={[0, 0.15, 0]}>
          <mesh position={[0, 0.65, 0]}>
            <boxGeometry args={[7.4, 1.0, 0.42]} />
            <meshStandardMaterial color="#064E3B" roughness={0.4} />
          </mesh>
          <mesh position={[0, 2.55, 0]}>
            <boxGeometry args={[7.4, 0.56, 0.42]} />
            <meshStandardMaterial color="#064E3B" roughness={0.4} />
          </mesh>
          <mesh position={[-2.4, 1.65, 0]}>
            <boxGeometry args={[2.6, 1.6, 0.42]} />
            <meshStandardMaterial color="#064E3B" roughness={0.4} />
          </mesh>
          <mesh position={[2.4, 1.65, 0]}>
            <boxGeometry args={[2.6, 1.6, 0.42]} />
            <meshStandardMaterial color="#064E3B" roughness={0.4} />
          </mesh>
          <mesh position={[0, 2.25, 0.18]}>
            <boxGeometry args={[7.5, 0.12, 0.12]} />
            <meshStandardMaterial color="#FACC15" metalness={0.8} roughness={0.2} />
          </mesh>
          <mesh position={[0, 1.12, 0.18]}>
            <boxGeometry args={[2.4, 0.12, 0.14]} />
            <meshStandardMaterial color="#FACC15" metalness={0.8} roughness={0.2} />
          </mesh>
          <mesh position={[0, 1.65, -0.65]}>
            <boxGeometry args={[3.2, 1.85, 0.15]} />
            <meshStandardMaterial color="#991B1B" emissive="#7F1D1D" emissiveIntensity={0.45} />
          </mesh>
          {[-0.85, 0.85].map((lx) => (
            <mesh key={lx} position={[lx, 2.1, -0.45]}>
              <sphereGeometry args={[0.13, 10, 10]} />
              <meshBasicMaterial color="#FEF08A" />
            </mesh>
          ))}
        </group>

        <RailCharacterBillboard
          position={[0.02, 0.92, -0.22]}
          scale={0.78}
          role="passenger"
          mood="smug"
          prop="teacup"
          sitting
          walkCycle={0}
          walkAmplitude={0}
          armWave={Math.sin(frame * 0.08) * 0.3}
          facing={-1}
        />
      </group>
    );
  }

  if (frame < tl.clickety4cEnd) {
    const f = frame - tl.clickety4bEnd;
    const clackJolt = Math.abs(Math.sin(f * 0.68)) * 0.18;
    const passStripe = ((f * 0.6) % 4) - 2;
    return (
      <group>
        <CanyonSkyDome mode="canyon" />
        {/* Scrolling canyon rock backdrop visible outside rattling wooden cab */}
        <mesh position={[passStripe, 1.55, -2.5]}>
          <boxGeometry args={[2.2, 2.4, 0.2]} />
          <meshStandardMaterial color="#C2410C" />
        </mesh>

        <group position={[0, clackJolt, 0]}>
          <mesh position={[-1.15, 1.55, 0.2]}>
            <boxGeometry args={[1.1, 2.4, 0.3]} />
            <meshStandardMaterial color="#92400E" roughness={0.8} />
          </mesh>
          <mesh position={[1.15, 1.55, 0.2]}>
            <boxGeometry args={[1.1, 2.4, 0.3]} />
            <meshStandardMaterial color="#92400E" roughness={0.8} />
          </mesh>
          <mesh position={[0, 0.65, 0.2]}>
            <boxGeometry args={[3.6, 0.85, 0.35]} />
            <meshStandardMaterial color="#78350F" roughness={0.85} />
          </mesh>
          <mesh position={[0, 2.45, 0.2]}>
            <boxGeometry args={[3.6, 0.48, 0.35]} />
            <meshStandardMaterial color="#78350F" roughness={0.85} />
          </mesh>
        </group>

        <RailCharacterBillboard
          position={[0, 0.88 + clackJolt * 1.15, -0.15]}
          scale={0.86}
          role="boss"
          mood="worried"
          sweatDrops
          sitting
          walkCycle={f * 0.4}
          leanDeg={Math.sin(f * 0.9) * 7}
          hatLiftPx={clackJolt * 140}
          hatTiltDeg={Math.sin(f * 0.7) * 9}
          facing={1}
        />
      </group>
    );
  }

  // 4D: Brick station -> Herald Newspaper + Empty ALL ABOARD platform!
  const isSwitchSub = frame >= tl.clickety4dSwitch;
  const paxWalk = interpolate(frame, [tl.clickety4dSwitch, tl.clicketyEnd], [-0.15, 1.5], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <group>
      <CanyonSkyDome mode="canyon" />
      <mesh position={[0, -0.05, 0.6]} receiveShadow>
        <boxGeometry args={[20, 0.16, 12]} />
        <meshStandardMaterial color="#CBD5E1" roughness={0.88} />
      </mesh>
      <group position={[0, 0, -2.1]}>
        <mesh position={[0, 2.2, 0]} castShadow>
          <boxGeometry args={[8.5, 4.4, 0.9]} />
          <meshStandardMaterial color="#9A3412" roughness={0.88} />
        </mesh>
        {[-2.2, 0, 2.2].map((ax) => (
          <mesh key={ax} position={[ax, 1.5, 0.48]}>
            <boxGeometry args={[1.45, 2.5, 0.14]} />
            <meshStandardMaterial color="#1E293B" />
          </mesh>
        ))}
      </group>

      {!isSwitchSub ? (
        <>
          <RailCharacterBillboard
            position={[-0.64, 0.04, 0.65]}
            scale={0.82}
            role="boss"
            mood="panicked"
            prop="newspaper"
            walkCycle={frame * 0.1}
            walkAmplitude={0.04}
            facing={1}
          />
          <mesh position={[0.52, 1.52, 0.95]} rotation={[0, -0.12, -0.04]}>
            <planeGeometry args={[1.22, 1.52]} />
            <meshBasicMaterial map={newsTex} toneMapped={false} />
          </mesh>
        </>
      ) : (
        <>
          <RailCharacterBillboard
            position={[-0.68, 0.04, 0.85]}
            scale={0.82}
            role="boss"
            mood="worried"
            prop="sign"
            walkCycle={frame * 0.08}
            walkAmplitude={0.04}
            facing={1}
          />
          <RailCharacterBillboard
            position={[paxWalk, 0.04, 0.25]}
            scale={0.72}
            role="passenger"
            mood="neutral"
            walkCycle={frame * 0.34}
            walkAmplitude={1.1}
            facing={1}
          />
          <RailCharacterBillboard
            position={[paxWalk + 0.55, 0.04, -0.2]}
            scale={0.68}
            role="rival"
            mood="smirk"
            walkCycle={frame * 0.34 + 1.4}
            walkAmplitude={1.1}
            facing={1}
          />
          <LuxuryCoach3D
            position={[2.1, 0.08, -0.9]}
            rotation={[0, Math.PI / 2, 0]}
            bodyColor="#064E3B"
            scale={0.78}
          />
        </>
      )}
    </group>
  );
};

// =========================================================================
// Beat 5: Summer Heat (MAY -> JULY) & Shrinking Gaps + Caliper
// =========================================================================
const Beat5SummerHeatScene: React.FC<{ readonly frame: number }> = ({ frame }) => {
  const tl = useSceneTimeline();
  const getMouthOpen = useSceneMouthGetter();
  const calMayTex = useDisposableTexture(() => createCalendarTexture("MAY"), []);
  const calJulyTex = useDisposableTexture(() => createCalendarTexture("JULY"), []);
  const isJuly = frame >= tl.calJulyStart;

  const heatProgress = interpolate(
    frame,
    [tl.clicketyEnd, tl.calJulyStart - 55, tl.summer5bEnd - 32],
    [0.25, 0.65, 1.0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const railColor = heatProgress > 0.72 ? "#FB7185" : "#F472B6";
  const gapSize = interpolate(
    frame,
    [tl.clicketyEnd, tl.calJulyStart - 60, tl.calJulyStart + 10, tl.summerEnd - 75],
    [0.42, 0.28, 0.06, 0.04],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.cubic),
    }
  );

  if (frame < tl.summer5aEnd) {
    const mercuryRise = interpolate(frame, [tl.clicketyEnd, tl.summer5aEnd - 5], [0.25, 0.88], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return (
      <group>
        <CanyonSkyDome mode="hot" />
        <StraightTrackSegment
          zStart={-14}
          zEnd={8}
          gapAtZ={1.2}
          gapSize={gapSize}
          railColor={railColor}
          emissiveColor="#EC4899"
          emissiveIntensity={0.42}
        />
        <CanyonMesaWall position={[-7.5, -0.4, -4]} heat={1} />
        <CanyonMesaWall position={[7.8, -0.4, -5]} heat={1} />

        <mesh position={[-1.4, 4.4, -16]}>
          <circleGeometry args={[1.6, 24]} />
          <meshBasicMaterial color="#FEF08A" />
        </mesh>

        <group position={[0.05, 0.25, -0.4]}>
          <mesh position={[0, 0.65, 0]} castShadow>
            <boxGeometry args={[1.85, 1.25, 0.55]} />
            <meshStandardMaterial color="#15803D" roughness={0.5} />
          </mesh>
          <mesh position={[-0.48, 0.68, 0.3]}>
            <boxGeometry args={[0.2, 0.96, 0.08]} />
            <meshStandardMaterial color="#F8FAFC" />
          </mesh>
          <mesh position={[-0.48, 0.26 + mercuryRise * 0.42, 0.34]}>
            <boxGeometry args={[0.09, mercuryRise * 0.84, 0.08]} />
            <meshStandardMaterial color="#EF4444" emissive="#DC2626" emissiveIntensity={0.9} />
          </mesh>
          <mesh position={[0.32, 0.68, 0.32]}>
            <planeGeometry args={[0.78, 0.94]} />
            <meshBasicMaterial map={calMayTex} toneMapped={false} />
          </mesh>
        </group>
      </group>
    );
  }

  if (frame < tl.summer5bEnd) {
    const caliperGap = gapSize + 0.12;
    const coinDropY = interpolate(
      frame,
      [tl.summer5aEnd + 10, tl.coinPeakFrame, tl.calJulyStart - 5],
      [1.45, 0.56, 1.65],
      {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }
    );
    const paperDropY = interpolate(
      frame,
      [tl.calJulyStart + 3, tl.calJulyStart + 37, tl.summer5bEnd],
      [1.45, 0.54, 0.54],
      {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }
    );

    return (
      <group>
        <CanyonSkyDome mode="hot" />
        <CanyonMesaWall position={[-5.2, -0.3, -4]} heat={1} />
        <CanyonMesaWall position={[5.6, -0.3, -4]} heat={1} />

        <mesh position={[0, -0.1, 0]} receiveShadow>
          <boxGeometry args={[12, 0.2, 6]} />
          <meshStandardMaterial color="#A8A29E" roughness={0.95} />
        </mesh>
        {[-1, 1].map((side) => {
          const halfW = 3.2;
          const xCenter = side * (gapSize * 0.5 + halfW * 0.5);
          return (
            <mesh key={side} position={[xCenter, 0.25, 0]} castShadow>
              <boxGeometry args={[halfW, 0.42, 0.38]} />
              <meshStandardMaterial
                color={isJuly ? "#FB7185" : "#F472B6"}
                emissive={isJuly ? "#F97316" : "#EC4899"}
                emissiveIntensity={isJuly ? 0.82 : 0.48}
                metalness={0.55}
                roughness={0.28}
                toneMapped={false}
              />
            </mesh>
          );
        })}
        <mesh position={[0, 0.21, -0.22]}>
          <boxGeometry args={[2.1, 0.28, 0.1]} />
          <meshStandardMaterial color="#78350F" metalness={0.65} />
        </mesh>
        {[-0.62, 0.62].map((bx) => (
          <mesh key={bx} position={[bx, 0.21, 0.2]} rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.09, 0.09, 0.16, 10]} />
            <meshStandardMaterial color="#44403C" metalness={0.7} />
          </mesh>
        ))}

        {/* Vernier Caliper Sliding Jaws above joint */}
        <group position={[0, 0.62, 0.04]}>
          <mesh position={[0.35, 0.24, 0]}>
            <boxGeometry args={[1.9, 0.13, 0.08]} />
            <meshStandardMaterial color="#CBD5E1" metalness={0.82} roughness={0.22} />
          </mesh>
          <mesh position={[-caliperGap * 0.5 - 0.05, 0.05, 0]}>
            <boxGeometry args={[0.1, 0.42, 0.09]} />
            <meshStandardMaterial color="#94A3B8" metalness={0.85} roughness={0.2} />
          </mesh>
          <mesh position={[caliperGap * 0.5 + 0.05, 0.05, 0]}>
            <boxGeometry args={[0.1, 0.42, 0.09]} />
            <meshStandardMaterial color="#E2E8F0" metalness={0.85} roughness={0.2} />
          </mesh>
        </group>

        {/* Bright Golden Dollar Coin (MAY) or Thin White Paper Sheet (JULY) */}
        {!isJuly ? (
          <mesh position={[0, coinDropY, 0.06]} rotation={[0, Math.PI / 2, 0]}>
            <cylinderGeometry args={[0.28, 0.28, 0.085, 24]} />
            <meshStandardMaterial
              color="#FDE047"
              emissive="#D97706"
              emissiveIntensity={0.22}
              metalness={0.85}
              roughness={0.18}
            />
          </mesh>
        ) : (
          <mesh position={[0, paperDropY, 0.04]}>
            <boxGeometry args={[0.025, 0.68, 0.42]} />
            <meshStandardMaterial color="#FFFFFF" roughness={0.35} />
          </mesh>
        )}

        {/* Green Toolbox & Flip Calendar centered cleanly above caliper */}
        <group position={[0.16, 1.38, -1.25]}>
          <mesh position={[0, 0, -0.06]}>
            <boxGeometry args={[0.92, 1.06, 0.08]} />
            <meshStandardMaterial color="#15803D" />
          </mesh>
          <mesh position={[0, 0, 0.02]}>
            <planeGeometry args={[0.78, 0.92]} />
            <meshBasicMaterial map={isJuly ? calJulyTex : calMayTex} toneMapped={false} />
          </mesh>
        </group>
      </group>
    );
  }

  // 5C: Thrilled Boss smugly tapping cane beside nearly-touching hot rails
  const isBossSpeaking = frame >= tl.smugSpeakStart && frame < tl.summerEnd;
  return (
    <group>
      <CanyonSkyDome mode="hot" />
      <StraightTrackSegment
        zStart={-14}
        zEnd={8}
        gapAtZ={1.8}
        gapSize={0.04}
        railColor="#FB7185"
        emissiveColor="#F97316"
        emissiveIntensity={0.62}
      />
      <CanyonMesaWall position={[-7.5, -0.4, -4]} heat={1} />
      <CanyonMesaWall position={[7.8, -0.4, -5]} heat={1} />

      <RailCharacterBillboard
        position={[-0.54, 0.14, 1.2]}
        scale={0.8}
        role="boss"
        mood="smug"
        prop="cane"
        walkCycle={frame * 0.08}
        walkAmplitude={0.04}
        armWave={frame * 0.25}
        mouthOpen={isBossSpeaking ? getMouthOpen(frame) : 0}
        facing={1}
      />
      <RailCharacterBillboard
        position={[0.58, 0.14, 1.25]}
        scale={0.76}
        role="engineer"
        mood="smirk"
        walkCycle={frame * 0.06}
        walkAmplitude={0.02}
        headTiltDeg={6}
        facing={-1}
      />
    </group>
  );
};

// =========================================================================
// Beat 6: Groaning Sunbaked Track -> Touching Rails -> Snake Buckle Crash!
// =========================================================================
const Beat6ClimaxScene: React.FC<{ readonly frame: number }> = ({ frame }) => {
  const tl = useSceneTimeline();
  if (frame < tl.groanEnd) {
    const groanShake = Math.sin(frame * 1.45) * 0.025;
    const umbrellaSlices = ["#EAB308", "#DC2626", "#F97316", "#FACC15"];
    return (
      <group>
        <CanyonSkyDome mode="hot" />
        <StraightTrackSegment
          zStart={-22}
          zEnd={10}
          railColor="#FB7185"
          emissiveColor="#EA580C"
          emissiveIntensity={0.78 + Math.sin(frame * 0.35) * 0.18}
        />
        <mesh position={[-0.68 + groanShake, 0.25, 0]}>
          <boxGeometry args={[0.14, 0.14, 24]} />
          <meshStandardMaterial
            color="#FDA4AF"
            emissive="#F43F5E"
            emissiveIntensity={1.1}
            toneMapped={false}
          />
        </mesh>

        <mesh position={[-1.4, 4.6, -18]}>
          <circleGeometry args={[1.8, 24]} />
          <meshBasicMaterial color="#FEF08A" />
        </mesh>

        {/* Deck Chair + Striped Umbrella + Side Table right beside track inside 9:16! */}
        <group position={[0.52, 0.06, 0.9]}>
          <mesh position={[-0.14, 1.35, -0.18]}>
            <cylinderGeometry args={[0.035, 0.035, 2.6, 8]} />
            <meshStandardMaterial color="#D97706" />
          </mesh>
          <group position={[-0.14, 2.55, -0.18]}>
            {umbrellaSlices.map((col, idx) => (
              <mesh key={idx} rotation={[0, (idx * Math.PI) / 2, 0]}>
                <coneGeometry args={[1.15, 0.4, 4, 1, false, 0, Math.PI / 2]} />
                <meshStandardMaterial color={col} side={THREE.DoubleSide} />
              </mesh>
            ))}
          </group>

          <mesh position={[0, 0.35, 0]} rotation={[0.35, 0, 0]}>
            <boxGeometry args={[0.66, 0.72, 0.09]} />
            <meshStandardMaterial color="#FACC15" />
          </mesh>
          <mesh position={[0, 0.24, 0.24]}>
            <boxGeometry args={[0.66, 0.09, 0.5]} />
            <meshStandardMaterial color="#1E293B" />
          </mesh>

          <RailCharacterBillboard
            position={[0.0, 0.02, 0.1]}
            scale={0.74}
            role="tycoon"
            mood="smug"
            prop="drink"
            sitting
            walkCycle={0}
            walkAmplitude={0}
            facing={-1}
          />

          <mesh position={[0.42, 0.34, 0.22]}>
            <cylinderGeometry args={[0.18, 0.18, 0.05, 14]} />
            <meshStandardMaterial color="#F97316" />
          </mesh>
          <mesh position={[0.42, 0.17, 0.22]}>
            <cylinderGeometry args={[0.035, 0.035, 0.34, 8]} />
            <meshStandardMaterial color="#F97316" />
          </mesh>
        </group>
      </group>
    );
  }

  if (frame < tl.touchingEnd) {
    const closingGap = interpolate(frame, [tl.gapCloseStart, tl.gapCloseEnd], [0.22, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    return (
      <group>
        <CanyonSkyDome mode="hot" />
        <StraightTrackSegment
          zStart={-16}
          zEnd={8}
          gapAtZ={1.65}
          gapSize={closingGap}
          railColor="#F59E0B"
          emissiveColor="#EA580C"
          emissiveIntensity={0.68}
        />
        <CanyonMesaWall position={[-7.6, -0.4, -4]} heat={1} />
        <CanyonMesaWall position={[7.8, -0.4, -5]} heat={1} />

        {[0, 1, 2, 3].map((i) => {
          const p = (frame * 0.035 + i * 0.25) % 1;
          return (
            <mesh
              key={i}
              position={[-0.68 + Math.sin(p * 8 + i) * 0.14, 0.42 + p * 1.15, 1.65]}
            >
              <sphereGeometry args={[0.14 * (1 - p * 0.4), 10, 10]} />
              <meshBasicMaterial
                color="#FDBA74"
                transparent
                opacity={0.42 * (1 - p)}
                depthWrite={false}
              />
            </mesh>
          );
        })}

        <RailCharacterBillboard
          position={[0.5, 0.14, 1.25]}
          scale={0.78}
          role="engineer"
          mood="grin"
          walkCycle={frame * 0.14}
          walkAmplitude={0.08}
          squashY={closingGap < 0.02 ? 1.06 : 1}
          facing={-1}
        />
      </group>
    );
  }

  // 6C: Sunset Arch Bridge -> Snake Buckle -> Train Plunge -> FIREBALL + Shocked Duo!
  const buckleAmount = interpolate(frame, [tl.snakeFrame, tl.snakeFrame + 24], [0, 1.2], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(1.5)),
  });

  const trainX = interpolate(
    frame,
    [tl.touchingEnd, tl.plungeStart + 4, tl.explosionFrame + 2],
    [-6.6, -0.35, 0.45],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const plungeT = interpolate(frame, [tl.plungeStart, tl.explosionFrame + 2], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.in(Easing.quad),
  });
  const trainY = 2.42 - plungeT * 4.4;
  const trainPitch = -plungeT * 1.25;
  const showTrain = frame < tl.explosionFrame + 2;

  const explosionProgress =
    frame >= tl.explosionFrame
      ? interpolate(frame, [tl.explosionFrame, tl.explosionFrame + 26], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  const hatT =
    frame >= tl.explosionFrame
      ? interpolate(frame, [tl.explosionFrame, tl.explosionFrame + 28], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  return (
    <group>
      <CanyonSkyDome mode="sunset" />
      <CanyonMesaWall position={[-10.2, -3.5, -1.5]} scale={[1.2, 1.8, 1.4]} heat={1} />
      <CanyonMesaWall position={[10.4, -3.5, -1.5]} scale={[1.2, 1.8, 1.4]} heat={1} />

      <mesh position={[0, 3.2, -16]}>
        <circleGeometry args={[3.1, 24]} />
        <meshBasicMaterial color="#FEF08A" transparent opacity={0.82} />
      </mesh>

      <group position={[0, 0, -2.0]}>
        <mesh position={[0, 2.32, 0]} castShadow>
          <boxGeometry args={[15.5, 0.28, 1.8]} />
          <meshStandardMaterial color="#78716C" metalness={0.62} roughness={0.35} />
        </mesh>
        {[-4.8, -3.2, -1.6, 0, 1.6, 3.2, 4.8].map((ax, i) => {
          const t = ax / 6.0;
          const archY = 2.05 * (1 - t * t) - 0.1;
          const colH = Math.max(0.25, 2.3 - archY);
          return (
            <group key={i}>
              <mesh position={[ax, (2.3 + archY) * 0.5, 0]}>
                <boxGeometry args={[0.16, colH, 1.55]} />
                <meshStandardMaterial color="#A8A29E" metalness={0.58} />
              </mesh>
              <mesh position={[ax, archY, 0]} rotation={[0, 0, -t * 0.45]}>
                <boxGeometry args={[1.9, 0.24, 1.65]} />
                <meshStandardMaterial color="#57534E" metalness={0.65} />
              </mesh>
            </group>
          );
        })}

        <BucklingBridgeRails3D
          yLevel={2.48}
          spanWidth={14.8}
          buckleAmount={buckleAmount}
          hotGlow={0.85}
        />

        {showTrain && (
          <group
            position={[trainX, trainY, 0]}
            rotation={[0, Math.PI / 2, trainPitch]}
            scale={0.66}
          >
            <SteamLocomotive3D
              position={[0, 0, 0]}
              smokePhase={frame * 0.06}
              cabColor="#064E3B"
              wheelSpin={frame * 0.45}
            />
            <LuxuryCoach3D
              position={[0, plungeT * 0.65, -4.1]}
              rotation={[plungeT * 0.35, 0, 0]}
              bodyColor="#065F46"
            />
            <LuxuryCoach3D
              position={[0, plungeT * 1.15, -8.1]}
              rotation={[plungeT * 0.18, 0, 0]}
              bodyColor="#065F46"
            />
          </group>
        )}

        <FireballExplosion3D
          position={[0.42, 1.48, -0.4]}
          progress={explosionProgress}
          scale={0.78}
        />
      </group>

      {/* Climax Payoff Foreground Catwalk with BOTH Shocked Boss & Engineer! */}
      {frame >= tl.explosionFrame && (
        <group position={[0, 0, 6.1]}>
          <mesh position={[-0.3, 0.08, 0.5]} receiveShadow>
            <boxGeometry args={[3.4, 0.14, 1.6]} />
            <meshStandardMaterial color="#78350F" roughness={0.88} />
          </mesh>
          <RailCharacterBillboard
            position={[-0.82, 0.15, 0.55]}
            scale={0.78}
            role="boss"
            mood="panicked"
            hatLost
            facing={1}
            walkCycle={frame * 0.25}
            walkAmplitude={0.12}
            squashY={1.06}
          />
          <RailCharacterBillboard
            position={[0.16, 0.15, 0.62]}
            scale={0.74}
            role="engineer"
            mood="panicked"
            facing={1}
            walkCycle={frame * 0.25}
            walkAmplitude={0.12}
          />

          {/* Flying bowler hat spinning off Boss's bald head in real 3D silhouette */}
          <group
            position={[
              -0.78 - hatT * 0.28,
              1.78 + Math.sin(hatT * Math.PI * 0.85) * 0.62,
              0.68,
            ]}
            rotation={[0.25, 0.15, hatT * 1.1]}
            scale={0.68}
          >
            <mesh position={[0, 0.03, 0]}>
              <sphereGeometry args={[0.17, 14, 12, 0, Math.PI * 2, 0, Math.PI / 2]} />
              <meshStandardMaterial color="#1E293B" />
            </mesh>
            <mesh position={[0, 0.02, 0]}>
              <cylinderGeometry args={[0.26, 0.26, 0.03, 18]} />
              <meshStandardMaterial color="#0F172A" />
            </mesh>
          </group>
        </group>
      )}
    </group>
  );
};

// =========================================================================
// Main Diorama World & ThreeCanvas Entry Point
// =========================================================================
const RailroadSceneWorld: React.FC = () => {
  const frame = useSceneFrame();
  const tl = useSceneTimeline();

  return (
    <>
      <ambientLight intensity={1.15} color="#FFFBEB" />
      <directionalLight
        position={[7, 13, 8]}
        intensity={1.75}
        color={frame >= tl.summerEnd ? "#FDE68A" : "#FFFBEB"}
        castShadow
      />
      <directionalLight position={[-6, 5, -5]} intensity={0.65} color="#BAE6FD" />

      <CameraRig />

      {frame < tl.hookEnd && <Beat1HookScene frame={frame} />}
      {frame >= tl.hookEnd && frame < tl.raceEnd && <Beat2RaceScene frame={frame} />}
      {frame >= tl.raceEnd && frame < tl.refuseEnd && (
        <Beat3BossPurpleScene frame={frame} />
      )}
      {frame >= tl.refuseEnd && frame < tl.clicketyEnd && (
        <Beat4ClicketyScene frame={frame} />
      )}
      {frame >= tl.clicketyEnd && frame < tl.summerEnd && (
        <Beat5SummerHeatScene frame={frame} />
      )}
      {frame >= tl.summerEnd && frame <= tl.totalFrames && (
        <Beat6ClimaxScene frame={frame} />
      )}
    </>
  );
};

export interface RailroadDiorama3DProps {
  readonly overrideFrame?: number;
  readonly timeline?: RailroadTimeline;
  readonly getMouthOpen?: (frame: number) => number;
}

export const RailroadDiorama3DCanvas: React.FC<RailroadDiorama3DProps> = ({
  overrideFrame,
  timeline = DEFAULT_RAILROAD_TIMELINE,
  getMouthOpen = getRailroadMouthOpen,
}) => {
  const { width, height } = useVideoConfig();

  return (
    <FrameOverrideContext.Provider value={overrideFrame}>
      <TimelineContext.Provider value={timeline}>
        <MouthGetterContext.Provider value={getMouthOpen}>
          <ThreeCanvas
            width={width}
            height={height}
            shadows
            dpr={[1, 1.5]}
            camera={{ fov: 40, near: 0.1, far: 160, position: [-0.28, 1.42, 6.2] }}
          >
            <RailroadSceneWorld />
          </ThreeCanvas>
        </MouthGetterContext.Provider>
      </TimelineContext.Provider>
    </FrameOverrideContext.Provider>
  );
};
