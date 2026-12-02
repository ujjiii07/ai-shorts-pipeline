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

type RailroadCaptionsProps = InteractiveTransformProps &
  Pick<SequenceProps, "width"> & {
    readonly captions: Caption[];
    readonly combineTokensWithinMilliseconds?: number;
  };

const DEFAULT_COMBINE_MS = 1350;
const DEFAULT_WIDTH = 900;

const railroadCaptionsSchema = {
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

const DANGER_WORDS = new Set([
  "GAPS",
  "GAP",
  "PURPLE",
  "WRECKING",
  "BARBAAD",
  "WRONG",
  "GALAT",
  "GROANING",
  "CHARMARA",
  "SIDEWAYS",
  "SNAKE",
  "SAANP",
  "GUSSE",
  "BACTERIA",
]);

const GOLD_WORDS = new Set([
  "39",
  "FEET",
  "FIRST",
  "PEHLE",
  "WHOLE",
  "COUNTRY'S",
  "COUNTRYS",
  "BUSINESS",
  "CLICKETYCLACK",
  "CLICKETY",
  "CLACK",
  "MAY",
  "JULY",
  "COIN",
  "SIKKA",
  "PAPER",
  "PERFECT",
  "HOTTEST",
  "MAKKHAN",
  "GARMI",
  "SURYA",
  "SURAJ",
  "TAMBE",
  "RIGVEDA",
  "ATHARVAVEDA",
  "SHRESTHA",
  "AUSHADHI",
  "DINCHARYA",
]);

const SKY_WORDS = new Set([
  "RAILROAD",
  "CANYON",
  "RAILS",
  "RAIL",
  "ENGINEER",
  "SMOOTH",
  "QUIET",
  "TRAIN",
  "TRAINS",
  "NEWSPAPERS",
  "TOUCH",
  "JAL",
  "PAANI",
  "PRISM",
  "COPPER",
  "IONS",
  "BODY",
  "CLOCK",
  "RESET",
  "IMMUNITY",
]);

const RailroadCaptionsContent: React.FC<RailroadCaptionsProps> = ({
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
  const pageScale = interpolate(pageAgeMs, [0, 90], [0.89, 1.0], {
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
          gap: "10px 28px",
          scale: pageScale,
          textAlign: "center",
          maxWidth: "100%",
        }}
      >
        {currentPage.tokens.map((token, idx) => {
          const isActive =
            currentTimeMs >= token.fromMs && currentTimeMs < token.toMs;
          const cleanUpper = token.text
            .trim()
            .toUpperCase()
            .replace(/[^A-Z0-9]/g, "");

          const isDanger = DANGER_WORDS.has(cleanUpper);
          const isGold = GOLD_WORDS.has(cleanUpper);
          const isSky = SKY_WORDS.has(cleanUpper);

          const activeAge = Math.max(0, currentTimeMs - token.fromMs);
          const tokenPop = isActive
            ? interpolate(activeAge, [0, 90], [1.06, 1.015], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.out(Easing.back(1.3)),
              })
            : 1;

          const activeFill = isDanger
            ? "#FB7185"
            : isGold
              ? "#FACC15"
              : isSky
                ? "#38BDF8"
                : "#FDE047";

          return (
            <span
              key={`${currentPage.startMs}-${idx}`}
              style={{
                display: "inline-block",
                fontFamily: DISPLAY_FONT,
                fontSize: 64,
                fontWeight: 700,
                lineHeight: 1.14,
                letterSpacing: "0em",
                color: isActive ? activeFill : "#FFFFFF",
                WebkitTextStroke: "11px #0F172A",
                paintOrder: "stroke fill",
                filter: isActive
                  ? "drop-shadow(0px 7px 14px rgba(15, 23, 42, 0.74))"
                  : "drop-shadow(0px 5px 10px rgba(15, 23, 42, 0.54))",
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

export const RailroadCaptions = Interactive.create({
  Component: RailroadCaptionsContent,
  layout: "none",
  schema: railroadCaptionsSchema,
});
