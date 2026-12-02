import type { CSSProperties } from "react";
import { lightLeak } from "@remotion/effects/light-leak";
import { useWindowedAudioData, visualizeAudio } from "@remotion/media-utils";
import {
  Easing,
  Interactive,
  Solid,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { BODY_FONT, MONO_FONT } from "../fonts";

const LightLeakOverlayInner = ({
  seed = 4,
  hueShift = 95,
  style,
}: {
  readonly seed?: number;
  readonly hueShift?: number;
  readonly style?: CSSProperties;
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames, height, width } = useVideoConfig();

  return (
    <Solid
      width={width}
      height={height}
      style={style}
      effects={[
        lightLeak({
          seed,
          hueShift,
          progress: interpolate(frame, [0, durationInFrames - 1], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        }),
      ]}
    />
  );
};

export const LightLeakOverlay = Interactive.create({
  Component: LightLeakOverlayInner,
  layout: "none",
  schema: {
    seed: {
      type: "number",
      default: 4,
      step: 1,
      min: 0,
      max: 50,
      description: "Seed",
      keyframable: false,
      hiddenFromList: false,
    },
    hueShift: {
      type: "number",
      default: 95,
      min: 0,
      max: 360,
      step: 1,
      description: "Hue Shift",
      hiddenFromList: false,
    },
  },
});

export const ReelProgressBar: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();
  const progress = Math.min(1, Math.max(0, frame / Math.max(1, durationInFrames - 1)));
  const currentSec = (frame / fps).toFixed(1);

  return (
    <div
      style={{
        position: "absolute",
        top: 112,
        left: 96,
        right: 96,
        display: "flex",
        flexDirection: "column",
        gap: 16,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          fontFamily: MONO_FONT,
          fontSize: 24,
          fontWeight: 700,
          letterSpacing: "0.08em",
          color: "rgba(255, 255, 255, 0.72)",
        }}
      >
        <span>REEL PLAYBOOK // 9:16</span>
        <span>{currentSec}S / 20.0S</span>
      </div>
      <div
        style={{
          width: "100%",
          height: 8,
          borderRadius: 999,
          backgroundColor: "rgba(255, 255, 255, 0.16)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${progress * 100}%`,
            height: "100%",
            borderRadius: 999,
            background: "linear-gradient(90deg, #FF4D6D 0%, #FFB800 50%, #A3FF12 100%)",
          }}
        />
      </div>
    </div>
  );
};

export const LowerThirdCaption: React.FC<{
  readonly text: string;
  readonly accentColor?: string;
}> = ({ text, accentColor = "#FFB800" }) => {
  const frame = useCurrentFrame();

  return (
    <div
      style={{
        position: "absolute",
        bottom: 245,
        left: 96,
        right: 96,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <Interactive.Div
        name="Lower-third caption"
        style={{
          maxWidth: "100%",
          backgroundColor: "rgba(8, 10, 18, 0.88)",
          border: "2px solid rgba(255, 255, 255, 0.16)",
          borderRadius: 24,
          paddingTop: 18,
          paddingBottom: 22,
          paddingLeft: 36,
          paddingRight: 36,
          boxShadow: "0 18px 48px rgba(0, 0, 0, 0.48)",
          opacity: interpolate(frame, [4, 15], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
          translate: interpolate(frame, [4, 15], ["0px 26px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
          scale: interpolate(frame, [4, 15], [0.94, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
            output: "perceptual-scale",
          }),
        }}
      >
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 12,
            fontFamily: BODY_FONT,
            fontSize: 36,
            fontWeight: 700,
            lineHeight: 1.28,
            color: "#F8FAFC",
            textAlign: "center",
          }}
        >
          <span
            style={{
              width: 56,
              height: 5,
              borderRadius: 999,
              backgroundColor: accentColor,
            }}
          />
          <span>{text}</span>
        </div>
      </Interactive.Div>
    </div>
  );
};

export const AtmosphericGlow: React.FC<{
  readonly color: string;
  readonly top?: number;
  readonly left?: number;
  readonly size?: number;
}> = ({ color, top = -180, left = 220, size = 760 }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  return (
    <div
      style={{
        position: "absolute",
        top,
        left,
        width: size,
        height: size,
        borderRadius: "50%",
        background: `radial-gradient(circle, ${color} 0%, rgba(0, 0, 0, 0) 70%)`,
        opacity: 0.46,
        pointerEvents: "none",
        scale: interpolate(frame, [0, durationInFrames], [0.92, 1.12], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          output: "perceptual-scale",
        }),
        translate: interpolate(frame, [0, durationInFrames], ["0px 0px", "-40px 55px"], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }),
      }}
    />
  );
};

export const SubtleGridBackdrop: React.FC<{
  readonly lineColor?: string;
}> = ({ lineColor = "rgba(255, 255, 255, 0.045)" }) => {
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        backgroundImage: `linear-gradient(${lineColor} 1px, transparent 1px), linear-gradient(90deg, ${lineColor} 1px, transparent 1px)`,
        backgroundSize: "72px 72px",
        pointerEvents: "none",
      }}
    />
  );
};

export const BeatSpectrumBars: React.FC<{
  readonly globalStartFrame: number;
  readonly barCount?: number;
  readonly primaryColor?: string;
  readonly secondaryColor?: string;
}> = ({
  globalStartFrame,
  barCount = 24,
  primaryColor = "#F43F5E",
  secondaryColor = "#A3FF12",
}) => {
  const localFrame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const audioFrame = globalStartFrame + localFrame;

  const { audioData, dataOffsetInSeconds } = useWindowedAudioData({
    src: staticFile("audio/bgm-120bpm.wav"),
    frame: audioFrame,
    fps,
    windowInSeconds: 20,
  });

  const frequencies = audioData
    ? visualizeAudio({
        fps,
        frame: audioFrame,
        audioData,
        numberOfSamples: 64,
        optimizeFor: "speed",
        dataOffsetInSeconds,
      })
    : null;

  const beatPhase = (audioFrame % 15) / 15;
  const fallbackPulse = Math.exp(-beatPhase * 4.5);

  return (
    <div
      style={{
        display: "flex",
        alignItems: "flex-end",
        justifyContent: "space-between",
        gap: 12,
        height: 240,
        width: "100%",
        paddingTop: 20,
      }}
    >
      {Array.from({ length: barCount }).map((_, index) => {
        const rawFreq = frequencies ? frequencies[index + 1] ?? 0 : 0.25 * fallbackPulse;
        const db = 20 * Math.log10(Math.max(rawFreq, 0.0005));
        const normalized = Math.min(1, Math.max(0.12, (db + 62) / 48));
        const barHeight = Math.round(normalized * 210);
        const isPeak = normalized > 0.72;

        return (
          <div
            key={index}
            style={{
              flex: 1,
              height: barHeight,
              borderRadius: 999,
              background: isPeak
                ? `linear-gradient(180deg, ${secondaryColor} 0%, ${primaryColor} 100%)`
                : `linear-gradient(180deg, ${primaryColor} 0%, rgba(168, 85, 247, 0.65) 100%)`,
              boxShadow: isPeak ? `0 0 18px ${secondaryColor}55` : "none",
            }}
          />
        );
      })}
    </div>
  );
};
