import { Underline } from "@remotion/rough-notation";
import {
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
} from "remotion";
import {
  AtmosphericGlow,
  BeatSpectrumBars,
  LowerThirdCaption,
  SubtleGridBackdrop,
} from "../components/ReelPrimitives";
import { BODY_FONT, MONO_FONT } from "../fonts";

type Scene03PacingBeatProps = {
  readonly badgeText: string;
  readonly line1: string;
  readonly underlineWord: string;
  readonly pill1: string;
  readonly pill2: string;
  readonly pill3: string;
  readonly captionText: string;
  readonly accentColor: string;
  readonly audioOffsetFrames: number;
};

const BeatStudioCard: React.FC<{
  readonly audioOffsetFrames: number;
  readonly accentColor: string;
  readonly pill1: string;
  readonly pill2: string;
  readonly pill3: string;
}> = ({ audioOffsetFrames, accentColor, pill1, pill2, pill3 }) => {
  const frame = useCurrentFrame();

  return (
    <Interactive.Div
      name="Audio beat card"
      style={{
        marginTop: 48,
        borderRadius: 34,
        paddingTop: 38,
        paddingBottom: 40,
        paddingLeft: 40,
        paddingRight: 40,
        backgroundColor: "rgba(24, 16, 38, 0.78)",
        border: "2px solid rgba(244, 63, 94, 0.34)",
        boxShadow: "0 28px 64px rgba(0, 0, 0, 0.5)",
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
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 16,
          fontFamily: MONO_FONT,
          fontSize: 26,
          fontWeight: 700,
          color: "#E2E8F0",
        }}
      >
        <span>120 BPM // AUDIO SYNC</span>
        <span style={{ color: accentColor }}>0.5S / BEAT</span>
      </div>

      <div
        style={{
          borderRadius: 24,
          backgroundColor: "rgba(9, 7, 16, 0.85)",
          paddingTop: 20,
          paddingBottom: 24,
          paddingLeft: 26,
          paddingRight: 26,
          border: "1px solid rgba(255, 255, 255, 0.08)",
        }}
      >
        <BeatSpectrumBars
          globalStartFrame={audioOffsetFrames}
          barCount={24}
          primaryColor="#F43F5E"
          secondaryColor={accentColor}
        />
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
          name="Pacing pill 1"
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderRadius: 20,
            paddingTop: 20,
            paddingBottom: 20,
            paddingLeft: 28,
            paddingRight: 28,
            backgroundColor: "rgba(255, 255, 255, 0.06)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
            fontFamily: '"Inter", sans-serif',
            fontSize: 44,
            fontWeight: 700,
            color: "#FFFFFF",
            opacity: interpolate(frame, [45, 57], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            scale: interpolate(frame, [45, 57], [0.9, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
              output: "perceptual-scale",
            }),
          }}
        >
          <span>{pill1}</span>
          <span style={{ color: accentColor }}>01</span>
        </Interactive.Div>

        <Interactive.Div
          name="Pacing pill 2"
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderRadius: 20,
            paddingTop: 20,
            paddingBottom: 20,
            paddingLeft: 28,
            paddingRight: 28,
            backgroundColor: "rgba(255, 255, 255, 0.06)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
            fontFamily: '"Inter", sans-serif',
            fontSize: 44,
            fontWeight: 700,
            color: "#FFFFFF",
            opacity: interpolate(frame, [60, 72], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            scale: interpolate(frame, [60, 72], [0.9, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
              output: "perceptual-scale",
            }),
          }}
        >
          <span>{pill2}</span>
          <span style={{ color: "#F43F5E" }}>02</span>
        </Interactive.Div>

        <Interactive.Div
          name="Pacing pill 3"
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderRadius: 20,
            paddingTop: 20,
            paddingBottom: 20,
            paddingLeft: 28,
            paddingRight: 28,
            backgroundColor: "rgba(255, 255, 255, 0.06)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
            fontFamily: '"Inter", sans-serif',
            fontSize: 44,
            fontWeight: 700,
            color: "#FFFFFF",
            opacity: interpolate(frame, [75, 87], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            scale: interpolate(frame, [75, 87], [0.9, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
              output: "perceptual-scale",
            }),
          }}
        >
          <span>{pill3}</span>
          <span style={{ color: "#A855F7" }}>03</span>
        </Interactive.Div>
      </div>
    </Interactive.Div>
  );
};

const PacingHeadlineBlock: React.FC<{
  readonly badgeText: string;
  readonly line1: string;
  readonly underlineWord: string;
  readonly accentColor: string;
}> = ({ badgeText, line1, underlineWord, accentColor }) => {
  const frame = useCurrentFrame();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <Interactive.Div
        name="Rule 2 badge"
        style={{
          alignSelf: "flex-start",
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 28,
          fontWeight: 700,
          letterSpacing: "0.08em",
          color: "#FFFFFF",
          backgroundColor: "#F43F5E",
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
        name="Rule 2 headline"
        style={{
          fontFamily: '"Space Grotesk", sans-serif',
          fontSize: 96,
          fontWeight: 700,
          lineHeight: 1.05,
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
        <div style={{ marginTop: 8 }}>
          <Underline
            name="Beat underline"
            color={accentColor}
            strokeWidth={10}
            padding={{ top: 8 }}
            progress={interpolate(frame, [18, 38], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            })}
          >
            <span style={{ color: accentColor }}>{underlineWord}</span>
          </Underline>
        </div>
      </Interactive.Div>
    </div>
  );
};

const Scene03PacingBeatInner = ({
  badgeText,
  line1,
  underlineWord,
  pill1,
  pill2,
  pill3,
  captionText,
  accentColor,
  audioOffsetFrames,
}: Scene03PacingBeatProps) => {
  return (
    <>
      <SubtleGridBackdrop lineColor="rgba(244, 63, 94, 0.06)" />
      <AtmosphericGlow color="rgba(244, 63, 94, 0.56)" top={-100} left={280} size={820} />
      <AtmosphericGlow color="rgba(168, 85, 247, 0.45)" top={920} left={-140} size={780} />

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
        <PacingHeadlineBlock
          badgeText={badgeText}
          line1={line1}
          underlineWord={underlineWord}
          accentColor={accentColor}
        />
        <BeatStudioCard
          audioOffsetFrames={audioOffsetFrames}
          accentColor={accentColor}
          pill1={pill1}
          pill2={pill2}
          pill3={pill3}
        />
      </div>

      <LowerThirdCaption text={captionText} accentColor="#F43F5E" />
    </>
  );
};

export const Scene03PacingBeat = Interactive.create({
  Component: Scene03PacingBeatInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    badgeText: {
      type: "string",
      default: "RULE 02 // RHYTHM & AUDIO",
      description: "Badge",
    },
    line1: {
      type: "string",
      default: "CUT ON",
      description: "Headline line 1",
    },
    underlineWord: {
      type: "string",
      default: "THE DOWNBEAT",
      description: "Underlined headline",
    },
    pill1: {
      type: "string",
      default: "Sync cuts to strong beats",
      description: "Rule pill 1",
    },
    pill2: {
      type: "string",
      default: "Keep captions in safe zones",
      description: "Rule pill 2",
    },
    pill3: {
      type: "string",
      default: "1 subtle SFX > noisy clutter",
      description: "Rule pill 3",
    },
    captionText: {
      type: "string",
      default: "Lock cuts to downbeats and keep text snappy.",
      description: "Lower-third caption",
    },
    accentColor: {
      type: "color",
      default: "#A3FF12",
      description: "Accent color",
    },
    audioOffsetFrames: {
      type: "number",
      default: 240,
      min: 0,
      max: 600,
      step: 1,
      description: "Audio offset frames",
      keyframable: false,
      hiddenFromList: true,
    },
  },
});
