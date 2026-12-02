import { AbsoluteFill } from "remotion";
import { AtmosphericGlow, SubtleGridBackdrop } from "../components/ReelPrimitives";
import { DISPLAY_FONT, MONO_FONT } from "../fonts";

export const ReelCover: React.FC<{
  readonly title: string;
  readonly subtitle: string;
}> = ({ title, subtitle }) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#080A12",
        justifyContent: "center",
        alignItems: "center",
        padding: 96,
      }}
    >
      <SubtleGridBackdrop />
      <AtmosphericGlow color="rgba(255, 77, 109, 0.72)" top={-140} left={220} size={860} />
      <AtmosphericGlow color="rgba(163, 255, 18, 0.45)" top={960} left={-140} size={780} />

      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          width: "100%",
          gap: 28,
        }}
      >
        <div
          style={{
            fontFamily: MONO_FONT,
            fontSize: 32,
            fontWeight: 700,
            letterSpacing: "0.08em",
            color: "#080A12",
            backgroundColor: "#FFB800",
            borderRadius: 999,
            padding: "14px 30px",
          }}
        >
          20-SECOND REEL GUIDE
        </div>

        <div
          style={{
            fontFamily: DISPLAY_FONT,
            fontSize: 118,
            fontWeight: 700,
            lineHeight: 0.98,
            letterSpacing: "-0.03em",
            color: "#FFFFFF",
          }}
        >
          {title}
        </div>

        <div
          style={{
            fontFamily: DISPLAY_FONT,
            fontSize: 52,
            fontWeight: 500,
            lineHeight: 1.25,
            color: "#A3FF12",
          }}
        >
          {subtitle}
        </div>
      </div>
    </AbsoluteFill>
  );
};
