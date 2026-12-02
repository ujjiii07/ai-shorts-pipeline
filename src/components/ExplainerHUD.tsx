import type { Caption } from "@remotion/captions";
import { createTikTokStyleCaptions } from "@remotion/captions";
import type React from "react";
import { useMemo } from "react";
import {
  AbsoluteFill,
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
  type InteractiveTransformProps,
  type InteractivitySchema,
  type SequenceProps,
} from "remotion";
import { BODY_FONT, DISPLAY_FONT, MONO_FONT } from "../fonts";

type WordPopCaptionsProps = InteractiveTransformProps &
  Pick<SequenceProps, "width"> & {
    readonly captions: Caption[];
    readonly combineTokensWithinMilliseconds?: number;
  };

const DEFAULT_COMBINE_MS = 950;
const DEFAULT_WIDTH = 888;

const wordPopCaptionsSchema = {
  ...Interactive.captionsSchema,
  width: {
    type: "number",
    min: 1,
    step: 1,
    default: DEFAULT_WIDTH,
    description: "Caption area width",
    hiddenFromList: false,
  },
  combineTokensWithinMilliseconds: {
    type: "number",
    min: 0,
    step: 50,
    default: DEFAULT_COMBINE_MS,
    description: "Page token combine window (ms)",
    hiddenFromList: false,
  },
} as const satisfies InteractivitySchema;

const WordPopCaptionsContent: React.FC<WordPopCaptionsProps> = ({
  captions,
  combineTokensWithinMilliseconds = DEFAULT_COMBINE_MS,
  style,
  width = DEFAULT_WIDTH,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pages = useMemo(
    () =>
      createTikTokStyleCaptions({
        captions,
        combineTokensWithinMilliseconds,
      }).pages,
    [captions, combineTokensWithinMilliseconds]
  );

  const currentTimeMs = (frame / fps) * 1000;
  const currentPage = pages.find(
    (candidate) =>
      currentTimeMs >= candidate.startMs &&
      currentTimeMs < candidate.startMs + candidate.durationMs
  );

  if (!currentPage) {
    return null;
  }

  const pageAgeMs = Math.max(0, currentTimeMs - currentPage.startMs);
  const pageScale = interpolate(pageAgeMs, [0, 110], [0.9, 1.0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(1.5)),
  });

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        width,
        pointerEvents: "none",
        ...style,
      }}
    >
      <div
        style={{
          display: "inline-flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "baseline",
          gap: "4px 14px",
          padding: "14px 28px",
          borderRadius: 24,
          backgroundColor: "rgba(9, 14, 28, 0.56)",
          border: "2px solid rgba(255, 255, 255, 0.16)",
          boxShadow: "0 18px 42px rgba(0, 0, 0, 0.45)",
          scale: pageScale,
          textAlign: "center",
          maxWidth: "100%",
        }}
      >
        {currentPage.tokens.map((token, idx) => {
          const isActive =
            currentTimeMs >= token.fromMs && currentTimeMs < token.toMs;
          const isImpactWord = token.text.trim().toUpperCase().includes("CRACK");
          const activeAge = Math.max(0, currentTimeMs - token.fromMs);
          const tokenPop = isActive
            ? interpolate(activeAge, [0, 95], [1.14, 1.02], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.out(Easing.cubic),
              })
            : 1;

          const activeColor = isImpactWord ? "#FF4D6D" : "#FFB800";

          return (
            <span
              key={`${currentPage.startMs}-${idx}`}
              style={{
                display: "inline-block",
                fontFamily: DISPLAY_FONT,
                fontSize: 62,
                fontWeight: 700,
                lineHeight: 1.15,
                letterSpacing: "-0.02em",
                textTransform: "uppercase",
                color: isActive ? activeColor : "#FFFFFF",
                textShadow:
                  "0 4px 12px rgba(0, 0, 0, 0.85), 0 2px 0 rgba(8, 12, 24, 0.95)",
                scale: tokenPop,
                whiteSpace: "pre",
              }}
            >
              {token.text.trimStart()}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const WordPopCaptions = Interactive.create({
  Component: WordPopCaptionsContent,
  layout: "none",
  schema: wordPopCaptionsSchema,
});

export const ExplainerTopHUD: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  const progress = Math.min(1, Math.max(0, frame / Math.max(1, durationInFrames - 1)));
  const currentSec = (frame / fps).toFixed(1);

  const hookOpacity = interpolate(frame, [0, 8, 66, 80], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const hookScale = interpolate(frame, [0, 12], [0.92, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(1.4)),
  });

  const isBulletTime = frame >= 240 && frame < 345;
  const isPostImpact = frame >= 345;

  let pillText = "9MM COPPER FMJ  •  1,050 M/S";
  let pillDotColor = "#38BDF8";
  let pillOpacity = 0;

  if (frame >= 75 && frame < 240) {
    pillText = "VELOCITY: 1,050 M/S  •  MACH 3.0";
    pillDotColor = "#38BDF8";
    pillOpacity = interpolate(frame, [75, 86, 228, 239], [0, 1, 1, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  } else if (isBulletTime) {
    pillText = "BULLET TIME  •  10,000 FPS MACRO";
    pillDotColor = "#FF4D6D";
    pillOpacity = interpolate(frame, [240, 250, 336, 344], [0, 1, 1, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  } else if (frame >= 345 && frame < 445) {
    pillText = "SHEAR SPLIT  •  AXIAL CLEAVE AT 0.0001S";
    pillDotColor = "#FFB800";
    pillOpacity = interpolate(frame, [346, 355, 434, 444], [0, 1, 1, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  } else if (isPostImpact) {
    pillText = "HARDENED STEEL (HRC 60) ≫ SOFT LEAD CORE";
    pillDotColor = "#A3FF12";
    pillOpacity = interpolate(frame, [445, 456, 585, 598], [0, 1, 1, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  }

  const pulseDot = isBulletTime ? 0.55 + 0.45 * Math.sin((frame - 240) * 0.45) : 1;

  return (
    <div
      style={{
        position: "absolute",
        top: 108,
        left: 96,
        right: 96,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 18,
        pointerEvents: "none",
      }}
    >
      {/* Top lab telemetry progress bar */}
      <div
        style={{
          width: "100%",
          display: "flex",
          flexDirection: "column",
          gap: 10,
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontFamily: MONO_FONT,
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: "0.08em",
            color: "rgba(15, 23, 42, 0.85)",
            textShadow: "0 1px 0 rgba(255, 255, 255, 0.5)",
          }}
        >
          <span>3D PHYSICS LAB // BALLISTICS</span>
          <span>{currentSec}S / 20.0S</span>
        </div>
        <div
          style={{
            width: "100%",
            height: 7,
            borderRadius: 999,
            backgroundColor: "rgba(15, 23, 42, 0.22)",
            overflow: "hidden",
          }}
        >
          <div
            style={{
              width: `${progress * 100}%`,
              height: "100%",
              borderRadius: 999,
              background:
                "linear-gradient(90deg, #0284C7 0%, #FFB800 56%, #FF4D6D 100%)",
            }}
          />
        </div>
      </div>

      {/* Opening 3-second hook headline */}
      {hookOpacity > 0.01 && (
        <div
          style={{
            marginTop: 12,
            padding: "16px 28px",
            borderRadius: 24,
            backgroundColor: "rgba(9, 14, 28, 0.78)",
            border: "2px solid rgba(255, 255, 255, 0.2)",
            boxShadow: "0 18px 40px rgba(0, 0, 0, 0.36)",
            opacity: hookOpacity,
            scale: hookScale,
            textAlign: "center",
          }}
        >
          <div
            style={{
              fontFamily: DISPLAY_FONT,
              fontSize: 54,
              fontWeight: 700,
              lineHeight: 1.08,
              letterSpacing: "-0.02em",
              color: "#FFFFFF",
              textTransform: "uppercase",
            }}
          >
            CAN STEEL{" "}
            <span style={{ color: "#FFB800" }}>SLICE</span> A BULLET?
          </div>
          <div
            style={{
              marginTop: 6,
              fontFamily: BODY_FONT,
              fontSize: 25,
              fontWeight: 600,
              color: "#CBD5E1",
            }}
          >
            1,050 m/s Copper FMJ vs Forged Battle Axe
          </div>
        </div>
      )}

      {/* Phase-aware telemetry badge during chase, bullet-time & impact */}
      {pillOpacity > 0.01 && (
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 12,
            padding: "10px 22px",
            borderRadius: 999,
            backgroundColor: "rgba(9, 14, 28, 0.78)",
            border: "1.5px solid rgba(255, 255, 255, 0.2)",
            boxShadow: "0 10px 26px rgba(0, 0, 0, 0.28)",
            opacity: pillOpacity,
          }}
        >
          <span
            style={{
              width: 12,
              height: 12,
              borderRadius: "50%",
              backgroundColor: pillDotColor,
              opacity: pulseDot,
              boxShadow: `0 0 12px ${pillDotColor}`,
            }}
          />
          <span
            style={{
              fontFamily: MONO_FONT,
              fontSize: 23,
              fontWeight: 700,
              letterSpacing: "0.06em",
              color: "#F8FAFC",
            }}
          >
            {pillText}
          </span>
        </div>
      )}
    </div>
  );
};

export const ImpactFlashOverlay: React.FC = () => {
  const frame = useCurrentFrame();

  if (frame < 345 || frame > 356) {
    return null;
  }

  const opacity = interpolate(frame, [345, 346, 356], [0.58, 0.45, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        background:
          "radial-gradient(circle at 50% 48%, rgba(255, 224, 150, 0.95) 0%, rgba(255, 255, 255, 0.55) 45%, rgba(255, 255, 255, 0) 80%)",
        opacity,
      }}
    />
  );
};
