import { Audio } from "@remotion/media";
import type React from "react";
import {
  AbsoluteFill,
  Sequence,
  Track,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  ExplainerTopHUD,
  ImpactFlashOverlay,
  WordPopCaptions,
} from "./components/ExplainerHUD";
import { DISPLAY_FONT } from "./fonts";
import { BulletSlice3DCanvas } from "./scenes/BulletSlice3DCanvas";

const ExplainerBGM: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  return (
    <Audio
      name="Tension Ballistics Score"
      src={staticFile("audio/bullet-tension-20s.wav")}
      volume={interpolate(
        frame,
        [
          0,
          0.35 * fps,
          10.6 * fps,
          11.4 * fps,
          11.7 * fps,
          17.2 * fps,
          durationInFrames - 0.7 * fps,
          durationInFrames,
        ],
        [0.14, 0.24, 0.24, 0.44, 0.24, 0.24, 0.34, 0],
        {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }
      )}
    />
  );
};

export const BulletExplainer: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#9ED0F6" }}>
      <Sequence name="3D Ballistics Viewport" durationInFrames={600}>
        <BulletSlice3DCanvas />
      </Sequence>

      <ImpactFlashOverlay />
      <ExplainerTopHUD />

      <WordPopCaptions
        name="Word-by-word captions"
        width={888}
        combineTokensWithinMilliseconds={1600}
        style={{
          position: "absolute",
          bottom: 295,
          translate: "96px 0px",
        }}
        captions={[
          { text: "CAN", startMs: 172, endMs: 269, timestampMs: 220, confidence: null },
          { text: " A", startMs: 293, endMs: 373, timestampMs: 333, confidence: null },
          { text: " STEEL", startMs: 373, endMs: 629, timestampMs: 501, confidence: null },
          { text: " AXE", startMs: 681, endMs: 872, timestampMs: 776, confidence: null, pageBreakAfter: true },
          { text: " SLICE", startMs: 921, endMs: 1202, timestampMs: 1061, confidence: null },
          { text: " A", startMs: 1230, endMs: 1310, timestampMs: 1270, confidence: null },
          { text: " BULLET", startMs: 1310, endMs: 1508, timestampMs: 1409, confidence: null },
          { text: " IN", startMs: 1535, endMs: 1615, timestampMs: 1575, confidence: null },
          { text: " HALF?", startMs: 1644, endMs: 2147, timestampMs: 1895, confidence: null, pageBreakAfter: true },

          { text: " FIRED", startMs: 2776, endMs: 3167, timestampMs: 2971, confidence: null },
          { text: " AT", startMs: 3266, endMs: 3385, timestampMs: 3325, confidence: null },
          { text: " OVER", startMs: 3421, endMs: 3631, timestampMs: 3526, confidence: null },
          { text: " 1,000", startMs: 3701, endMs: 4295, timestampMs: 3998, confidence: null },
          { text: " M/S,", startMs: 4340, endMs: 5469, timestampMs: 4904, confidence: null, pageBreakAfter: true },
          { text: " THIS", startMs: 5608, endMs: 5757, timestampMs: 5682, confidence: null },
          { text: " COPPER", startMs: 5811, endMs: 6124, timestampMs: 5967, confidence: null },
          { text: " BULLET", startMs: 6174, endMs: 6447, timestampMs: 6310, confidence: null, pageBreakAfter: true },
          { text: " PACKS", startMs: 6497, endMs: 6776, timestampMs: 6636, confidence: null },
          { text: " HUGE", startMs: 6838, endMs: 7135, timestampMs: 6986, confidence: null },
          { text: " FORCE.", startMs: 7195, endMs: 7918, timestampMs: 7556, confidence: null, pageBreakAfter: true },

          { text: " NOW", startMs: 8234, endMs: 8433, timestampMs: 8333, confidence: null },
          { text: " WATCH", startMs: 8483, endMs: 8726, timestampMs: 8604, confidence: null },
          { text: " THIS", startMs: 8765, endMs: 8920, timestampMs: 8842, confidence: null, pageBreakAfter: true },
          { text: " IN", startMs: 8958, endMs: 9038, timestampMs: 8998, confidence: null },
          { text: " ULTRA", startMs: 9072, endMs: 9356, timestampMs: 9214, confidence: null },
          { text: " SLOW", startMs: 9407, endMs: 9633, timestampMs: 9520, confidence: null },
          { text: " MOTION.", startMs: 9673, endMs: 10350, timestampMs: 10011, confidence: null, pageBreakAfter: true },

          { text: " CRACK!", startMs: 11682, endMs: 11957, timestampMs: 11819, confidence: null, pageBreakAfter: true },
          { text: " SPLIT", startMs: 12200, endMs: 12397, timestampMs: 12298, confidence: null },
          { text: " CLEAN", startMs: 12446, endMs: 12641, timestampMs: 12543, confidence: null, pageBreakAfter: true },
          { text: " DOWN", startMs: 12670, endMs: 12800, timestampMs: 12735, confidence: null },
          { text: " THE", startMs: 12825, endMs: 12905, timestampMs: 12865, confidence: null },
          { text: " CORE.", startMs: 12925, endMs: 13484, timestampMs: 13204, confidence: null, pageBreakAfter: true },

          { text: " HARDENED", startMs: 14888, endMs: 15197, timestampMs: 15042, confidence: null },
          { text: " STEEL", startMs: 15241, endMs: 15476, timestampMs: 15358, confidence: null },
          { text: " BEATS", startMs: 15521, endMs: 15720, timestampMs: 15620, confidence: null, pageBreakAfter: true },
          { text: " SOFT", startMs: 15771, endMs: 16033, timestampMs: 15902, confidence: null },
          { text: " LEAD.", startMs: 16083, endMs: 16633, timestampMs: 16358, confidence: null, pageBreakAfter: true },

          { text: " FOLLOW", startMs: 17547, endMs: 17865, timestampMs: 17706, confidence: null },
          { text: " FOR", startMs: 17913, endMs: 18011, timestampMs: 17962, confidence: null },
          { text: " MORE", startMs: 18052, endMs: 18206, timestampMs: 18129, confidence: null, pageBreakAfter: true },
          { text: " 3D", startMs: 18267, endMs: 18607, timestampMs: 18437, confidence: null },
          { text: " PHYSICS.", startMs: 18656, endMs: 19279, timestampMs: 18967, confidence: null, pageBreakAfter: true },
        ]}
      />

      <Track name="Voiceover">
        <Audio
          name="VO 01 - Hook"
          src={staticFile("audio/bullet-vo/cue-01-hook.wav")}
          from={3}
          volume={0.98}
        />
        <Audio
          name="VO 02 - Speed"
          src={staticFile("audio/bullet-vo/cue-02-speed.wav")}
          from={80}
          volume={0.98}
        />
        <Audio
          name="VO 03 - Slow Motion"
          src={staticFile("audio/bullet-vo/cue-03-slowmo.wav")}
          from={244}
          volume={0.98}
        />
        <Audio
          name="VO 04 - Impact Split"
          src={staticFile("audio/bullet-vo/cue-04-impact.wav")}
          from={348}
          volume={0.98}
        />
        <Audio
          name="VO 05 - Physics Proof"
          src={staticFile("audio/bullet-vo/cue-05-science.wav")}
          from={444}
          volume={0.98}
        />
        <Audio
          name="VO 06 - Follow CTA"
          src={staticFile("audio/bullet-vo/cue-06-cta.wav")}
          from={524}
          volume={0.98}
        />
      </Track>

      <Track name="BGM">
        <ExplainerBGM />
      </Track>

      <Track name="SFX">
        <Audio
          name="Muzzle launch crack"
          src={staticFile("sfx/whip.wav")}
          from={44}
          volume={0.48}
        />
        <Audio
          name="Bullet-time warp"
          src={staticFile("sfx/whoosh.wav")}
          from={237}
          volume={0.44}
        />
        <Audio
          name="Metallic blade slice"
          src={staticFile("sfx/metallic-slice.wav")}
          from={345}
          volume={0.56}
        />
        <Audio
          name="Physics reveal boom"
          src={staticFile("sfx/vine-boom.wav")}
          from={420}
          volume={0.44}
        />
        <Audio
          name="Outro follow pop"
          src={staticFile("sfx/switch.wav")}
          from={520}
          volume={0.42}
        />
      </Track>
    </AbsoluteFill>
  );
};

export const BulletExplainerCover: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#9ED0F6" }}>
      <BulletSlice3DCanvas overrideFrame={365} />
      <div
        style={{
          position: "absolute",
          top: 150,
          left: 96,
          right: 96,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            padding: "22px 34px",
            borderRadius: 28,
            backgroundColor: "rgba(9, 14, 28, 0.84)",
            border: "2px solid rgba(255, 255, 255, 0.22)",
            boxShadow: "0 20px 48px rgba(0, 0, 0, 0.4)",
            textAlign: "center",
            fontFamily: DISPLAY_FONT,
            fontSize: 66,
            fontWeight: 700,
            lineHeight: 1.08,
            color: "#FFFFFF",
            textTransform: "uppercase",
          }}
        >
          SLICING A <span style={{ color: "#FFB800" }}>BULLET</span> IN HALF?
        </div>
      </div>
    </AbsoluteFill>
  );
};
