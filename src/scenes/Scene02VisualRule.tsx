import { Highlight } from "@remotion/rough-notation";
import {
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
} from "remotion";
import {
  AtmosphericGlow,
  LowerThirdCaption,
  SubtleGridBackdrop,
} from "../components/ReelPrimitives";
import { BODY_FONT, MONO_FONT } from "../fonts";

type Scene02VisualRuleProps = {
  readonly badgeText: string;
  readonly line1: string;
  readonly highlightWord: string;
  readonly checklist1: string;
  readonly checklist2: string;
  readonly checklist3: string;
  readonly captionText: string;
  readonly accentColor: string;
};

const ViewfinderHookDemo: React.FC<{
  readonly accentColor: string;
  readonly checklist1: string;
  readonly checklist2: string;
  readonly checklist3: string;
}> = ({ accentColor, checklist1, checklist2, checklist3 }) => {
  const frame = useCurrentFrame();
  const hookTimer = Math.min(3.0, Math.max(0, ((frame - 18) / 30) * 1.2)).toFixed(1);

  return (
    <Interactive.Div
      name="Visual hook card"
      style={{
        marginTop: 48,
        borderRadius: 34,
        paddingTop: 38,
        paddingBottom: 38,
        paddingLeft: 40,
        paddingRight: 40,
        backgroundColor: "rgba(15, 23, 42, 0.72)",
        border: "2px solid rgba(56, 189, 248, 0.28)",
        boxShadow: "0 28px 64px rgba(0, 0, 0, 0.45)",
        opacity: interpolate(frame, [16, 28], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.16, 1, 0.3, 1),
        }),
        translate: interpolate(frame, [16, 28], ["0px 40px", "0px 0px"], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.spring({ damping: 200 }),
        }),
      }}
    >
      <div
        style={{
          position: "relative",
          borderRadius: 24,
          backgroundColor: "rgba(6, 10, 22, 0.9)",
          padding: 36,
          overflow: "hidden",
          border: "1px solid rgba(255, 255, 255, 0.08)",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 24,
            fontFamily: MONO_FONT,
            fontSize: 26,
            fontWeight: 700,
            color: accentColor,
          }}
        >
          <span>REC // HOOK WINDOW</span>
          <span>00:0{hookTimer}S</span>
        </div>

        <div
          style={{
            position: "relative",
            height: 220,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <Interactive.Svg
            name="Viewfinder frame brackets"
            width={480}
            height={210}
            viewBox="0 0 480 210"
            style={{
              position: "absolute",
              scale: interpolate(frame, [26, 40], [1.28, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.spring({ damping: 200 }),
                output: "perceptual-scale",
              }),
            }}
          >
            <Interactive.Path
              name="Top-left bracket"
              d="M 20 64 L 20 20 L 72 20"
              stroke="#38BDF8"
              strokeWidth={8}
              strokeLinecap="round"
              fill="none"
            />
            <Interactive.Path
              name="Top-right bracket"
              d="M 408 20 L 460 20 L 460 64"
              stroke="#38BDF8"
              strokeWidth={8}
              strokeLinecap="round"
              fill="none"
            />
            <Interactive.Path
              name="Bottom-left bracket"
              d="M 20 146 L 20 190 L 72 190"
              stroke="#38BDF8"
              strokeWidth={8}
              strokeLinecap="round"
              fill="none"
            />
            <Interactive.Path
              name="Bottom-right bracket"
              d="M 408 190 L 460 190 L 460 146"
              stroke="#38BDF8"
              strokeWidth={8}
              strokeLinecap="round"
              fill="none"
            />
          </Interactive.Svg>

          <Interactive.Div
            name="Focal subject target"
            style={{
              fontFamily: '"Space Grotesk", sans-serif',
              fontSize: 54,
              fontWeight: 700,
              color: "#FFFFFF",
              letterSpacing: "-0.02em",
              scale: interpolate(frame, [30, 44], [0.85, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.spring({ damping: 200 }),
                output: "perceptual-scale",
              }),
            }}
          >
            FRAME ONE SNAP
          </Interactive.Div>
        </div>

        <div
          style={{
            marginTop: 20,
            width: "100%",
            height: 12,
            borderRadius: 999,
            backgroundColor: "rgba(255, 255, 255, 0.12)",
            overflow: "hidden",
          }}
        >
          <div
            style={{
              width: `${interpolate(frame, [18, 96], [0, 100], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
                easing: Easing.bezier(0.16, 1, 0.3, 1),
              })}%`,
              height: "100%",
              borderRadius: 999,
              background: `linear-gradient(90deg, ${accentColor} 0%, #818CF8 100%)`,
            }}
          />
        </div>
      </div>

      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 18,
          marginTop: 32,
        }}
      >
        <Interactive.Div
          name="Checklist item 1"
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            fontFamily: '"Inter", sans-serif',
            fontSize: 44,
            fontWeight: 600,
            color: "#F8FAFC",
            opacity: interpolate(frame, [45, 57], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            translate: interpolate(frame, [45, 57], ["36px 0px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
            }),
          }}
        >
          <span
            style={{
              width: 18,
              height: 18,
              borderRadius: 6,
              backgroundColor: accentColor,
              flexShrink: 0,
            }}
          />
          <span>{checklist1}</span>
        </Interactive.Div>

        <Interactive.Div
          name="Checklist item 2"
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            fontFamily: '"Inter", sans-serif',
            fontSize: 44,
            fontWeight: 600,
            color: "#F8FAFC",
            opacity: interpolate(frame, [60, 72], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            translate: interpolate(frame, [60, 72], ["36px 0px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
            }),
          }}
        >
          <span
            style={{
              width: 18,
              height: 18,
              borderRadius: 6,
              backgroundColor: accentColor,
              flexShrink: 0,
            }}
          />
          <span>{checklist2}</span>
        </Interactive.Div>

        <Interactive.Div
          name="Checklist item 3"
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            fontFamily: '"Inter", sans-serif',
            fontSize: 44,
            fontWeight: 600,
            color: "#F8FAFC",
            opacity: interpolate(frame, [75, 87], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            translate: interpolate(frame, [75, 87], ["36px 0px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
            }),
          }}
        >
          <span
            style={{
              width: 18,
              height: 18,
              borderRadius: 6,
              backgroundColor: accentColor,
              flexShrink: 0,
            }}
          />
          <span>{checklist3}</span>
        </Interactive.Div>
      </div>
    </Interactive.Div>
  );
};

const VisualHeadlineBlock: React.FC<{
  readonly badgeText: string;
  readonly line1: string;
  readonly highlightWord: string;
  readonly accentColor: string;
}> = ({ badgeText, line1, highlightWord, accentColor }) => {
  const frame = useCurrentFrame();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <Interactive.Div
        name="Rule 1 badge"
        style={{
          alignSelf: "flex-start",
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 28,
          fontWeight: 700,
          letterSpacing: "0.08em",
          color: "#06121E",
          backgroundColor: accentColor,
          borderRadius: 999,
          paddingTop: 12,
          paddingBottom: 12,
          paddingLeft: 26,
          paddingRight: 26,
          marginBottom: 14,
          opacity: interpolate(frame, [2, 12], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [2, 12], ["-32px 0px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        {badgeText}
      </Interactive.Div>

      <Interactive.Div
        name="Rule 1 headline"
        style={{
          fontFamily: '"Space Grotesk", sans-serif',
          fontSize: 96,
          fontWeight: 700,
          lineHeight: 1.04,
          letterSpacing: "-0.03em",
          color: "#FFFFFF",
          opacity: interpolate(frame, [6, 18], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [6, 18], ["0px 40px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        <div>{line1}</div>
        <div style={{ marginTop: 10 }}>
          <Highlight
            name="Motion highlight"
            color="rgba(56, 189, 248, 0.44)"
            padding={{ top: 4, bottom: 4, left: 16, right: 16 }}
            progress={interpolate(frame, [18, 38], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            })}
          >
            <span style={{ color: "#F0F9FF" }}>{highlightWord}</span>
          </Highlight>
        </div>
      </Interactive.Div>
    </div>
  );
};

const Scene02VisualRuleInner = ({
  badgeText,
  line1,
  highlightWord,
  checklist1,
  checklist2,
  checklist3,
  captionText,
  accentColor,
}: Scene02VisualRuleProps) => {
  return (
    <>
      <SubtleGridBackdrop lineColor="rgba(56, 189, 248, 0.06)" />
      <AtmosphericGlow color="rgba(56, 189, 248, 0.55)" top={-120} left={-140} size={860} />
      <AtmosphericGlow color="rgba(129, 140, 248, 0.42)" top={920} left={360} size={760} />

      <div
        style={{
          position: "absolute",
          top: 230,
          left: 96,
          right: 96,
          display: "flex",
          flexDirection: "column",
          fontFamily: BODY_FONT,
        }}
      >
        <VisualHeadlineBlock
          badgeText={badgeText}
          line1={line1}
          highlightWord={highlightWord}
          accentColor={accentColor}
        />
        <ViewfinderHookDemo
          accentColor={accentColor}
          checklist1={checklist1}
          checklist2={checklist2}
          checklist3={checklist3}
        />
      </div>

      <LowerThirdCaption text={captionText} accentColor="#38BDF8" />
    </>
  );
};

export const Scene02VisualRule = Interactive.create({
  Component: Scene02VisualRuleInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    badgeText: {
      type: "string",
      default: "RULE 01 // VISUAL HOOK",
      description: "Badge",
    },
    line1: {
      type: "string",
      default: "LEAD WITH",
      description: "Headline line 1",
    },
    highlightWord: {
      type: "string",
      default: "PURE MOTION",
      description: "Highlighted headline",
    },
    checklist1: {
      type: "string",
      default: "Close-up focal anchor in frame 1",
      description: "Checklist item 1",
    },
    checklist2: {
      type: "string",
      default: "0.3–0.5s decisive text entrances",
      description: "Checklist item 2",
    },
    checklist3: {
      type: "string",
      default: "Zero empty intros or dead air",
      description: "Checklist item 3",
    },
    captionText: {
      type: "string",
      default: "Open with movement or contrast in frame one.",
      description: "Lower-third caption",
    },
    accentColor: {
      type: "color",
      default: "#38BDF8",
      description: "Accent color",
    },
  },
});
