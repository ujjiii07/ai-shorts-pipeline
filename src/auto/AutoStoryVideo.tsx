import { Audio } from "@remotion/media";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import type React from "react";
import { useLayoutEffect, useMemo } from "react";
import {
  AbsoluteFill,
  Sequence,
  Track,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import * as THREE from "three";
import { DISPLAY_FONT } from "../fonts";
import { RailroadCaptions } from "../railroad/RailroadCaptions";
import { drawAutoCharacter } from "./AutoCharacter2D";
import { AutoEnvironment3D } from "./AutoEnvironment3D";
import { AutoPropRenderer } from "./AutoProps3D";
import { WhatIfAnimationCanvas } from "./WhatIfAnimationCanvas";
import {
  type AutoBeatCharacter,
  type AutoBeatSpec,
  type AutoCameraPreset,
  type AutoStoryProps,
} from "./types";

interface ActiveBeatState {
  readonly beat: AutoBeatSpec;
  readonly progress: number;
  readonly mouthOpen: number;
}

function getCameraPose(
  preset: AutoCameraPreset,
  progress: number,
  shakeAmount: number,
  frame: number
): { pos: [number, number, number]; lookAt: [number, number, number]; fov: number } {
  const shakeX =
    shakeAmount > 0 ? Math.sin(frame * 2.1) * 0.08 * shakeAmount : 0;
  const shakeY =
    shakeAmount > 0 ? Math.cos(frame * 1.7) * 0.05 * shakeAmount : 0;

  switch (preset) {
    case "track_push_in": {
      const z = interpolate(progress, [0, 1], [8.8, 5.4], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return { pos: [shakeX, 1.85 + shakeY, z], lookAt: [0, 1.4, -2], fov: 44 };
    }
    case "low_hero": {
      const pan = interpolate(progress, [0, 1], [-0.4, 0.4], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return { pos: [pan + shakeX, 1.05 + shakeY, 6.2], lookAt: [0, 1.65, 0], fov: 42 };
    }
    case "two_shot_dialogue": {
      const pan = Math.sin(progress * Math.PI) * 0.25;
      return { pos: [pan + shakeX, 1.5 + shakeY, 6.7], lookAt: [0, 1.35, 1.2], fov: 42 };
    }
    case "close_detail": {
      const zoom = interpolate(progress, [0, 1], [5.8, 4.4], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return { pos: [0.15 + shakeX, 1.55 + shakeY, zoom], lookAt: [0, 1.25, -1], fov: 40 };
    }
    case "overhead_reveal": {
      const y = interpolate(progress, [0, 1], [3.6, 2.4], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return { pos: [shakeX, y + shakeY, 8.6], lookAt: [0, 0.9, -2.5], fov: 46 };
    }
    case "dramatic_orbit": {
      const x = interpolate(progress, [0, 1], [-1.8, 1.8], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return { pos: [x + shakeX, 2.05 + shakeY, 7.2], lookAt: [0, 1.45, -1.2], fov: 44 };
    }
    case "wide_establishing":
    default: {
      const x = interpolate(progress, [0, 1], [-0.55, 0.55], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return { pos: [x + shakeX, 2.0 + shakeY, 8.4], lookAt: [0, 1.35, -2.5], fov: 45 };
    }
  }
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
          return { beat, progress, mouthOpen };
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
  };
}

const CameraRig: React.FC<{
  preset: AutoCameraPreset;
  progress: number;
  shakeAmount: number;
  frame: number;
}> = ({ preset, progress, shakeAmount, frame }) => {
  const { camera } = useThree();
  const pose = getCameraPose(preset, progress, shakeAmount, frame);

  useLayoutEffect(() => {
    camera.position.set(pose.pos[0], pose.pos[1], pose.pos[2]);
    if (camera instanceof THREE.PerspectiveCamera) {
      camera.fov = pose.fov;
      camera.updateProjectionMatrix();
    }
    camera.lookAt(pose.lookAt[0], pose.lookAt[1], pose.lookAt[2]);
  }, [camera, pose]);

  return null;
};

const AutoCharacterBillboard: React.FC<{
  char: AutoBeatCharacter;
  mouthOpen: number;
  frame: number;
  camPos: [number, number, number];
}> = ({ char, mouthOpen, frame, camPos }) => {
  const baseY = char.y ?? 0;
  const floatOffset =
    char.motion === "float"
      ? Math.sin(frame * 0.14) * 0.18
      : char.motion === "hop"
        ? Math.abs(Math.sin(frame * 0.3)) * 0.25
        : 0;
  const walkAmp =
    char.motion === "walk" ? 0.95 : char.motion === "hop" ? 0.6 : 0.18;
  const yaw = Math.atan2(camPos[0] - char.x, camPos[2] - char.z);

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
    const isSpeaking = char.speaking !== false;
    const gestureAmp = isSpeaking ? 26 + mouthOpen * 22 : 8;
    const armWave =
      char.mood === "excited" || char.mood === "rage" || char.mood === "worried"
        ? Math.sin(frame * 0.34) * gestureAmp + 18
        : Math.sin(frame * 0.2) * (isSpeaking ? 18 : 6);
    const headTiltDeg =
      char.mood === "worried"
        ? -7 + Math.sin(frame * 0.18) * 3
        : char.mood === "excited"
          ? Math.sin(frame * 0.22) * 5
          : 0;
    drawAutoCharacter(ctx, canvas.width, canvas.height, {
      role: char.role,
      mood: char.mood,
      prop: char.prop,
      walkCycle: frame * 0.28,
      mouthOpen: isSpeaking ? mouthOpen : 0,
      armWave,
      headTiltDeg,
      walkAmplitude: walkAmp,
      blink: frame % 95 >= 91,
      facing: char.facing ?? 1,
    });
    texture.needsUpdate = true;
  }, [canvas, texture, char, mouthOpen, frame, walkAmp]);

  const sc = char.scale ?? 1;
  return (
    <mesh
      position={[char.x, baseY + 1.45 * sc + floatOffset, char.z]}
      rotation={[0, yaw, 0]}
    >
      <planeGeometry args={[2.15 * sc, 2.85 * sc]} />
      <meshBasicMaterial map={texture} transparent alphaTest={0.05} side={THREE.DoubleSide} />
    </mesh>
  );
};

const AutoDiorama3DCanvas: React.FC<{
  readonly storyProps: AutoStoryProps;
  readonly overrideFrame?: number;
}> = ({ storyProps, overrideFrame }) => {
  const realFrame = useCurrentFrame();
  const frame = overrideFrame ?? realFrame;
  const { width, height } = useVideoConfig();

  const active = resolveActiveBeat(storyProps, frame);
  const camPose = getCameraPose(
    active.beat.camera,
    active.progress,
    active.beat.shakeAmount ?? 0,
    frame
  );

  return (
    <ThreeCanvas
      width={width}
      height={height}
      linear={false}
      dpr={1}
      style={{ width: "100%", height: "100%" }}
    >
      <CameraRig
        preset={active.beat.camera}
        progress={active.progress}
        shakeAmount={active.beat.shakeAmount ?? 0}
        frame={frame}
      />
      <ambientLight intensity={1.1} />
      <directionalLight
        position={[6, 12, 8]}
        intensity={storyProps.theme === "mythology" ? 1.8 : 1.5}
        color={storyProps.theme === "mythology" ? "#FDE68A" : "#FFFBEB"}
      />
      <AutoEnvironment3D
        environment={active.beat.environment}
        skyMood={active.beat.skyMood}
        frame={frame}
      />
      {active.beat.props.map((prop, idx) => (
        <AutoPropRenderer
          key={`${active.beat.id}-prop-${idx}`}
          prop={prop}
          progress={active.progress}
          frame={frame}
        />
      ))}
      {active.beat.characters.map((ch) => (
        <AutoCharacterBillboard
          key={`${active.beat.id}-${ch.id}`}
          char={ch}
          mouthOpen={active.mouthOpen}
          frame={frame}
          camPos={camPose.pos}
        />
      ))}
    </ThreeCanvas>
  );
};

const AutoBGM: React.FC<{
  readonly bgmFile: string;
  readonly baseVol: number;
  readonly climaxStartFrame: number;
}> = ({ bgmFile, baseVol, climaxStartFrame }) => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  const t0 = 0;
  const t1 = Math.max(t0 + 1, Math.min(0.5 * fps, durationInFrames * 0.1));
  const t2 = Math.max(t1 + 1, Math.min(Math.max(fps, climaxStartFrame), durationInFrames * 0.6));
  const t3 = Math.max(t2 + 1, Math.min(climaxStartFrame + 3 * fps, durationInFrames * 0.85));
  const t4 = Math.max(t3 + 1, Math.min(durationInFrames - 1.2 * fps, durationInFrames - 2));
  const t5 = Math.max(t4 + 1, durationInFrames);

  return (
    <Audio
      name="Automated Story Score"
      src={staticFile(bgmFile)}
      volume={interpolate(
        frame,
        [t0, t1, t2, t3, t4, t5],
        [baseVol * 0.4, baseVol, baseVol, baseVol * 1.28, baseVol, 0],
        { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
      )}
    />
  );
};

export const AutoStoryVideo: React.FC<AutoStoryProps> = (props) => {
  const frame = useCurrentFrame();
  const active = resolveActiveBeat(props, frame);
  const badge = active.beat.headlineBadge;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A" }}>
      <Sequence name="Visual Story Engine" durationInFrames={props.totalFrames}>
        {props.visualEngine === "3d" ? (
          <AutoDiorama3DCanvas storyProps={props} />
        ) : (
          <WhatIfAnimationCanvas storyProps={props} />
        )}
      </Sequence>

      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background:
            "linear-gradient(to top, rgba(15, 23, 42, 0.36) 0%, rgba(15, 23, 42, 0.06) 28%, rgba(15, 23, 42, 0) 44%)",
        }}
      />

      {badge && (
        <div
          style={{
            position: "absolute",
            top: 86,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              backgroundColor:
                props.theme === "mythology"
                  ? "rgba(124, 45, 18, 0.85)"
                  : "rgba(15, 23, 42, 0.78)",
              border: `2px solid ${props.theme === "mythology" ? "#FACC15" : "#38BDF8"}`,
              color: "#FEF3C7",
              fontFamily: DISPLAY_FONT,
              fontSize: 28,
              fontWeight: 700,
              letterSpacing: "0.08em",
              padding: "8px 22px",
              borderRadius: 999,
            }}
          >
            {badge}
          </div>
        </div>
      )}

      {props.audioBeats.length > 0 && (
        <Track name="Automated Story Beats">
          {props.audioBeats.map((ab) => (
            <Sequence
              key={ab.id}
              name={`Beat - ${ab.id}`}
              from={ab.fromFrame}
              durationInFrames={ab.durationInFrames}
            >
              <Audio
                name={`VO - ${ab.id}`}
                src={staticFile(ab.audioFile)}
                volume={0.98}
              />
              <RailroadCaptions
                name={`Captions - ${ab.id}`}
                width={900}
                combineTokensWithinMilliseconds={2800}
                style={{
                  position: "absolute",
                  bottom: 305,
                  translate: "90px 0px",
                }}
                captions={ab.captions}
              />
            </Sequence>
          ))}
        </Track>
      )}

      <Track name="Automated BGM">
        <AutoBGM
          bgmFile={props.bgmFile}
          baseVol={props.bgmVolume}
          climaxStartFrame={props.climaxStartFrame}
        />
      </Track>

      {props.sfxCues.length > 0 && (
        <Track name="Automated SFX">
          {props.sfxCues.map((sfx, idx) => (
            <Audio
              key={`${sfx.file}-${idx}`}
              name={sfx.name ?? `SFX ${idx + 1}`}
              src={staticFile(sfx.file)}
              from={sfx.fromFrame}
              volume={sfx.volume}
            />
          ))}
        </Track>
      )}
    </AbsoluteFill>
  );
};

export const AutoStoryCover: React.FC<AutoStoryProps> = (props) => {
  const highlights = new Set(
    props.coverHighlightWords.map((w) => w.trim().toUpperCase())
  );
  const words = props.coverHeadline.split(/\s+/).filter(Boolean);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A" }}>
      {props.visualEngine === "3d" ? (
        <AutoDiorama3DCanvas storyProps={props} overrideFrame={props.coverFrame} />
      ) : (
        <WhatIfAnimationCanvas storyProps={props} overrideFrame={props.coverFrame} />
      )}
      <div
        style={{
          position: "absolute",
          top: 84,
          left: 80,
          right: 80,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            fontFamily: DISPLAY_FONT,
            fontSize: 66,
            fontWeight: 700,
            lineHeight: 1.08,
            textAlign: "center",
            color: "#FFFFFF",
            WebkitTextStroke: "14px #0F172A",
            paintOrder: "stroke fill",
            filter: "drop-shadow(0px 8px 14px rgba(0, 0, 0, 0.55))",
          }}
        >
          {words.map((w, idx) => {
            const clean = w.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
            const isHL = highlights.has(clean);
            return (
              <span
                key={idx}
                style={{ color: isHL ? "#FACC15" : "#FFFFFF" }}
              >
                {idx > 0 ? " " : ""}
                {w}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
