import { Highlight } from "@remotion/rough-notation";
import { Star } from "@remotion/shapes";
import {
  Easing,
  Interactive,
  Sequence,
  interpolate,
  useCurrentFrame,
} from "remotion";
import {
  AtmosphericGlow,
  LightLeakOverlay,
  LowerThirdCaption,
  SubtleGridBackdrop,
} from "../components/ReelPrimitives";
import { BODY_FONT } from "../fonts";

type Scene04PayoffCTAProps = {
  readonly badgeText: string;
  readonly line1: string;
  readonly line2: string;
  readonly highlightWord: string;
  readonly ctaLabel: string;
  readonly handleText: string;
  readonly captionText: string;
  readonly accentColor: string;
};

const FinaleHeadlineBlock: React.FC<{
  readonly badgeText: string;
  readonly line1: string;
  readonly line2: string;
  readonly highlightWord: string;
  readonly accentColor: string;
}> = ({ badgeText, line1, line2, highlightWord, accentColor }) => {
  const frame = useCurrentFrame();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <Interactive.Div
        name="Rule 3 badge"
        style={{
          alignSelf: "flex-start",
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 28,
          fontWeight: 700,
          letterSpacing: "0.08em",
          color: "#06100E",
          backgroundColor: accentColor,
          borderRadius: 999,
          paddingTop: 12,
          paddingBottom: 12,
          paddingLeft: 26,
          paddingRight: 26,
          marginBottom: 16,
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
        name="Finale headline"
        style={{
          fontFamily: '"Space Grotesk", sans-serif',
          fontSize: 92,
          fontWeight: 700,
          lineHeight: 1.03,
          letterSpacing: "-0.03em",
          color: "#FFFFFF",
          opacity: interpolate(frame, [6, 18], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [6, 18], ["0px 44px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        <div>{line1}</div>
        <div>{line2}</div>
        <div style={{ marginTop: 10 }}>
          <Highlight
            name="Payoff highlight"
            color="rgba(163, 255, 18, 0.44)"
            padding={{ top: 4, bottom: 4, left: 16, right: 16 }}
            progress={interpolate(frame, [20, 42], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            })}
          >
            <span style={{ color: "#F7FEE7" }}>{highlightWord}</span>
          </Highlight>
        </div>
      </Interactive.Div>
    </div>
  );
};

const RecapAndCTABlock: React.FC<{
  readonly ctaLabel: string;
  readonly handleText: string;
  readonly accentColor: string;
}> = ({ ctaLabel, handleText, accentColor }) => {
  const frame = useCurrentFrame();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 28, marginTop: 46 }}>
      <Interactive.Div
        name="Three-step recap strip"
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: 16,
          opacity: interpolate(frame, [34, 48], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [34, 48], ["0px 32px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        <div
          style={{
            flex: 1,
            borderRadius: 24,
            padding: 24,
            backgroundColor: "rgba(255, 255, 255, 0.06)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
          }}
        >
          <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 26, color: "#FF4D6D", fontWeight: 700 }}>
            01
          </div>
          <div style={{ fontFamily: '"Inter", sans-serif', fontSize: 44, color: "#FFFFFF", fontWeight: 700, marginTop: 6 }}>
            Hook
          </div>
        </div>

        <div
          style={{
            flex: 1,
            borderRadius: 24,
            padding: 24,
            backgroundColor: "rgba(255, 255, 255, 0.06)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
          }}
        >
          <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 26, color: "#38BDF8", fontWeight: 700 }}>
            02
          </div>
          <div style={{ fontFamily: '"Inter", sans-serif', fontSize: 44, color: "#FFFFFF", fontWeight: 700, marginTop: 6 }}>
            Beat
          </div>
        </div>

        <div
          style={{
            flex: 1,
            borderRadius: 24,
            padding: 24,
            backgroundColor: "rgba(255, 255, 255, 0.06)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
          }}
        >
          <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 26, color: accentColor, fontWeight: 700 }}>
            03
          </div>
          <div style={{ fontFamily: '"Inter", sans-serif', fontSize: 44, color: "#FFFFFF", fontWeight: 700, marginTop: 6 }}>
            Payoff
          </div>
        </div>
      </Interactive.Div>

      <Interactive.Div
        name="Save CTA pill"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          borderRadius: 32,
          paddingTop: 30,
          paddingBottom: 30,
          paddingLeft: 38,
          paddingRight: 38,
          backgroundColor: "#A3FF12",
          boxShadow: "0 24px 64px rgba(163, 255, 18, 0.28)",
          opacity: interpolate(frame, [78, 92], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          scale: interpolate(frame, [78, 92, 108, 122], [0.82, 1.05, 0.98, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: [
              Easing.spring({ damping: 200 }),
              Easing.bezier(0.25, 0.1, 0.25, 1),
              Easing.spring({ damping: 200 }),
            ],
            output: "perceptual-scale",
          }),
        }}
      >
        <div
          style={{
            fontFamily: '"Space Grotesk", sans-serif',
            fontSize: 46,
            fontWeight: 700,
            color: "#06100E",
            letterSpacing: "-0.02em",
          }}
        >
          {ctaLabel}
        </div>
        <Star
          name="CTA star badge"
          points={4}
          innerRadius={18}
          outerRadius={34}
          fill="#06100E"
          style={{
            rotate: interpolate(frame, [85, 190], ["0deg", "180deg"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
          }}
        />
      </Interactive.Div>

      <Interactive.Div
        name="Creator handle meta"
        style={{
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 30,
          fontWeight: 700,
          letterSpacing: "0.06em",
          color: "rgba(255, 255, 255, 0.68)",
          textAlign: "center",
          marginTop: 8,
          opacity: interpolate(frame, [96, 112], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        }}
      >
        {handleText}
      </Interactive.Div>
    </div>
  );
};

const Scene04PayoffCTAInner = ({
  badgeText,
  line1,
  line2,
  highlightWord,
  ctaLabel,
  handleText,
  captionText,
  accentColor,
}: Scene04PayoffCTAProps) => {
  return (
    <>
      <SubtleGridBackdrop lineColor="rgba(163, 255, 18, 0.055)" />
      <AtmosphericGlow color="rgba(163, 255, 18, 0.42)" top={-100} left={-140} size={820} />
      <AtmosphericGlow color="rgba(255, 184, 0, 0.36)" top={920} left={360} size={740} />

      <div
        style={{
          position: "absolute",
          top: 255,
          left: 96,
          right: 96,
          display: "flex",
          flexDirection: "column",
          fontFamily: BODY_FONT,
        }}
      >
        <FinaleHeadlineBlock
          badgeText={badgeText}
          line1={line1}
          line2={line2}
          highlightWord={highlightWord}
          accentColor={accentColor}
        />
        <RecapAndCTABlock
          ctaLabel={ctaLabel}
          handleText={handleText}
          accentColor={accentColor}
        />
      </div>

      <LowerThirdCaption text={captionText} accentColor="#A3FF12" />

      <Sequence durationInFrames={32} layout="none">
        <LightLeakOverlay
          name="Finale light leak"
          seed={4}
          hueShift={105}
          style={{
            mixBlendMode: "screen",
            opacity: 0.44,
            pointerEvents: "none",
          }}
        />
      </Sequence>
    </>
  );
};

export const Scene04PayoffCTA = Interactive.create({
  Component: Scene04PayoffCTAInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    badgeText: {
      type: "string",
      default: "RULE 03 // PAYOFF + CTA",
      description: "Badge",
    },
    line1: {
      type: "string",
      default: "EVERY FRAME",
      description: "Headline line 1",
    },
    line2: {
      type: "string",
      default: "MUST EARN",
      description: "Headline line 2",
    },
    highlightWord: {
      type: "string",
      default: "ITS PLACE",
      description: "Highlighted payoff",
    },
    ctaLabel: {
      type: "string",
      default: "SAVE THIS REEL TEMPLATE",
      description: "CTA label",
    },
    handleText: {
      type: "string",
      default: "@REMOTION.STUDIO • 1080×1920 • 30FPS",
      description: "Handle footer",
    },
    captionText: {
      type: "string",
      default: "Save this template and build your next Reel.",
      description: "Lower-third caption",
    },
    accentColor: {
      type: "color",
      default: "#A3FF12",
      description: "Accent color",
    },
  },
});
