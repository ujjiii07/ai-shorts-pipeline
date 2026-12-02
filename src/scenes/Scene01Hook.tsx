import { Circle } from "@remotion/rough-notation";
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
import { BODY_FONT, DISPLAY_FONT, MONO_FONT } from "../fonts";

type Scene01HookProps = {
  readonly badgeText: string;
  readonly line1: string;
  readonly line2: string;
  readonly circleWord: string;
  readonly statValue: string;
  readonly statLabel: string;
  readonly captionText: string;
  readonly accentColor: string;
};

const RetentionStatCard: React.FC<{
  readonly statValue: string;
  readonly statLabel: string;
  readonly accentColor: string;
}> = ({ statValue, statLabel, accentColor }) => {
  const frame = useCurrentFrame();

  const displayedPct = Math.round(
    interpolate(frame, [26, 60], [0, 74], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    })
  );

  return (
    <Interactive.Div
      name="Retention stat card"
      style={{
        marginTop: 52,
        borderRadius: 32,
        paddingTop: 38,
        paddingBottom: 38,
        paddingLeft: 40,
        paddingRight: 40,
        backgroundColor: "rgba(255, 255, 255, 0.055)",
        border: "2px solid rgba(255, 255, 255, 0.14)",
        boxShadow: "0 28px 64px rgba(0, 0, 0, 0.45)",
        opacity: interpolate(frame, [22, 34], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.16, 1, 0.3, 1),
        }),
        translate: interpolate(frame, [22, 34], ["0px 44px", "0px 0px"], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.spring({ damping: 200 }),
        }),
        scale: interpolate(frame, [22, 34], [0.92, 1], {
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
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 24,
        }}
      >
        <div
          style={{
            fontFamily: DISPLAY_FONT,
            fontSize: 92,
            fontWeight: 700,
            lineHeight: 1,
            color: accentColor,
          }}
        >
          {statValue === "74%" ? `${displayedPct}%` : statValue}
        </div>
        <div
          style={{
            fontFamily: MONO_FONT,
            fontSize: 26,
            fontWeight: 700,
            color: "#FF4D6D",
            backgroundColor: "rgba(255, 77, 109, 0.16)",
            border: "1px solid rgba(255, 77, 109, 0.45)",
            borderRadius: 999,
            paddingTop: 10,
            paddingBottom: 10,
            paddingLeft: 20,
            paddingRight: 20,
          }}
        >
          DROP-OFF ZONE
        </div>
      </div>

      <Interactive.Svg
        name="Retention drop-off curve"
        width={800}
        height={130}
        viewBox="0 0 800 130"
        style={{ display: "block", width: "100%", height: "auto" }}
      >
        <Interactive.Path
          name="Grid baseline"
          d="M 10 112 L 790 112"
          stroke="rgba(255,255,255,0.18)"
          strokeWidth={3}
          fill="none"
        />
        <Interactive.Path
          name="Retention curve path"
          d="M 10 22 C 130 22, 190 28, 250 86 C 310 112, 520 110, 790 112"
          stroke="#FF4D6D"
          strokeWidth={8}
          strokeLinecap="round"
          fill="none"
          strokeDasharray={900}
          strokeDashoffset={interpolate(frame, [28, 68], [900, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          })}
        />
      </Interactive.Svg>

      <div
        style={{
          marginTop: 18,
          fontFamily: BODY_FONT,
          fontSize: 44,
          fontWeight: 600,
          lineHeight: 1.25,
          color: "rgba(248, 250, 252, 0.92)",
        }}
      >
        {statLabel}
      </div>
    </Interactive.Div>
  );
};

const HookHeadlineBlock: React.FC<{
  readonly badgeText: string;
  readonly line1: string;
  readonly line2: string;
  readonly circleWord: string;
  readonly accentColor: string;
}> = ({ badgeText, line1, line2, circleWord, accentColor }) => {
  const frame = useCurrentFrame();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <Interactive.Div
        name="Hook badge"
        style={{
          alignSelf: "flex-start",
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 28,
          fontWeight: 700,
          letterSpacing: "0.08em",
          color: "#080A12",
          backgroundColor: "#FFB800",
          borderRadius: 999,
          paddingTop: 12,
          paddingBottom: 12,
          paddingLeft: 26,
          paddingRight: 26,
          marginBottom: 18,
          opacity: interpolate(frame, [0, 10], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
          translate: interpolate(frame, [0, 10], ["0px -24px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        {badgeText}
      </Interactive.Div>

      <Interactive.Div
        name="Hook line 1"
        style={{
          fontFamily: '"Space Grotesk", sans-serif',
          fontSize: 104,
          fontWeight: 700,
          lineHeight: 1.0,
          letterSpacing: "-0.03em",
          color: "#FFFFFF",
          opacity: interpolate(frame, [0, 11], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
          translate: interpolate(frame, [0, 11], ["0px 48px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        {line1}
      </Interactive.Div>

      <Interactive.Div
        name="Hook line 2"
        style={{
          fontFamily: '"Space Grotesk", sans-serif',
          fontSize: 104,
          fontWeight: 700,
          lineHeight: 1.0,
          letterSpacing: "-0.03em",
          color: "rgba(255, 255, 255, 0.88)",
          opacity: interpolate(frame, [5, 16], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
          translate: interpolate(frame, [5, 16], ["0px 48px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
          }),
        }}
      >
        {line2}
      </Interactive.Div>

      <Interactive.Div
        name="Hook line 3"
        style={{
          alignSelf: "flex-start",
          fontFamily: '"Space Grotesk", sans-serif',
          fontSize: 96,
          fontWeight: 700,
          lineHeight: 1.08,
          letterSpacing: "-0.03em",
          color: accentColor,
          marginTop: 10,
          marginLeft: 34,
          opacity: interpolate(frame, [10, 21], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
          scale: interpolate(frame, [10, 21], [0.88, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 200 }),
            output: "perceptual-scale",
          }),
        }}
      >
        <Circle
          name="Three seconds circle"
          color="#FF4D6D"
          strokeWidth={9}
          padding={{ top: 12, bottom: 12, left: 16, right: 16 }}
          progress={interpolate(frame, [16, 38], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          })}
        >
          {circleWord}
        </Circle>
      </Interactive.Div>
    </div>
  );
};

const Scene01HookInner = ({
  badgeText,
  line1,
  line2,
  circleWord,
  statValue,
  statLabel,
  captionText,
  accentColor,
}: Scene01HookProps) => {
  return (
    <>
      <SubtleGridBackdrop />
      <AtmosphericGlow color="rgba(255, 77, 109, 0.65)" top={-140} left={280} size={820} />
      <AtmosphericGlow color="rgba(255, 184, 0, 0.48)" top={740} left={-140} size={720} />

      <div
        style={{
          position: "absolute",
          top: 230,
          left: 96,
          right: 96,
          display: "flex",
          flexDirection: "column",
          fontFamily: DISPLAY_FONT,
        }}
      >
        <HookHeadlineBlock
          badgeText={badgeText}
          line1={line1}
          line2={line2}
          circleWord={circleWord}
          accentColor={accentColor}
        />
        <RetentionStatCard
          statValue={statValue}
          statLabel={statLabel}
          accentColor={accentColor}
        />
      </div>

      <LowerThirdCaption text={captionText} accentColor="#FF4D6D" />
    </>
  );
};

export const Scene01Hook = Interactive.create({
  Component: Scene01HookInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    badgeText: {
      type: "string",
      default: "CREATOR PLAYBOOK // 0:20",
      description: "Badge",
    },
    line1: {
      type: "string",
      default: "STOP LOSING",
      description: "Headline line 1",
    },
    line2: {
      type: "string",
      default: "VIEWERS IN",
      description: "Headline line 2",
    },
    circleWord: {
      type: "string",
      default: "3 SECONDS",
      description: "Circled highlight",
    },
    statValue: {
      type: "string",
      default: "74%",
      description: "Stat value",
    },
    statLabel: {
      type: "string",
      default: "scroll past before frame 90 without a hook",
      description: "Stat description",
    },
    captionText: {
      type: "string",
      default: "Most viewers swipe away before second three.",
      description: "Lower-third caption",
    },
    accentColor: {
      type: "color",
      default: "#FFB800",
      description: "Accent color",
    },
  },
});
