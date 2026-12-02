import type { Caption } from "@remotion/captions";
import { createTikTokStyleCaptions } from "@remotion/captions";
import type React from "react";
import { useMemo } from "react";
import {
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
  type InteractiveTransformProps,
  type InteractivitySchema,
  type SequenceProps,
} from "remotion";
import { DISPLAY_FONT } from "../fonts";

type StoryCaptionsProps = InteractiveTransformProps &
  Pick<SequenceProps, "width"> & {
    readonly captions: Caption[];
    readonly combineTokensWithinMilliseconds?: number;
  };

const DEFAULT_COMBINE_MS = 1400;
const DEFAULT_WIDTH = 888;

const storyCaptionsSchema = {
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

const StoryCaptionsContent: React.FC<StoryCaptionsProps> = ({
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
  const pageScale = interpolate(pageAgeMs, [0, 95], [0.88, 1.0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(1.6)),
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
          gap: "4px 16px",
          scale: pageScale,
          textAlign: "center",
          maxWidth: "100%",
        }}
      >
        {currentPage.tokens.map((token, idx) => {
          const isActive =
            currentTimeMs >= token.fromMs && currentTimeMs < token.toMs;
          const cleanUpper = token.text.trim().toUpperCase().replace(/[^A-Z0-9]/g, "");

          const isDangerWord =
            cleanUpper === "STOP" ||
            cleanUpper === "SNAPPED" ||
            cleanUpper === "BAD" ||
            cleanUpper === "DROPPING" ||
            cleanUpper === "EMBARRASSING" ||
            cleanUpper === "MISTAKE" ||
            cleanUpper === "BELOW";

          const isGoldWord =
            cleanUpper === "1831" ||
            cleanUpper === "74" ||
            cleanUpper === "60" ||
            cleanUpper === "GIANT" ||
            cleanUpper === "NATURAL" ||
            cleanUpper === "FREQUENCY" ||
            cleanUpper === "SWINGS" ||
            cleanUpper === "BREAK" ||
            cleanUpper === "STEP" ||
            cleanUpper === "WHISTLING" ||
            cleanUpper === "RHYTHM" ||
            cleanUpper === "HILARIOUS";

          const isSkyWord =
            cleanUpper === "BRIDGE" ||
            cleanUpper === "BRIDGES" ||
            cleanUpper === "SUSPENSION" ||
            cleanUpper === "IRON" ||
            cleanUpper === "RIVER" ||
            cleanUpper === "MULTIPLIES";

          const activeAge = Math.max(0, currentTimeMs - token.fromMs);
          const tokenPop = isActive
            ? interpolate(activeAge, [0, 95], [1.16, 1.03], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.out(Easing.back(1.4)),
              })
            : 1;

          const activeFill = isDangerWord
            ? "#FB7185"
            : isGoldWord
              ? "#FACC15"
              : isSkyWord
                ? "#38BDF8"
                : "#FDE047";

          return (
            <span
              key={`${currentPage.startMs}-${idx}`}
              style={{
                display: "inline-block",
                fontFamily: DISPLAY_FONT,
                fontSize: 68,
                fontWeight: 700,
                lineHeight: 1.12,
                letterSpacing: "-0.02em",
                color: isActive ? activeFill : "#FFFFFF",
                WebkitTextStroke: "14px #0F172A",
                paintOrder: "stroke fill",
                filter: isActive
                  ? "drop-shadow(0px 7px 14px rgba(15, 23, 42, 0.72))"
                  : "drop-shadow(0px 6px 10px rgba(15, 23, 42, 0.52))",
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

export const StoryCaptions = Interactive.create({
  Component: StoryCaptionsContent,
  layout: "none",
  schema: storyCaptionsSchema,
});
