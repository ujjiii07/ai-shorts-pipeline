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
import { DISPLAY_FONT } from "../fonts";
import { StoryCaptions } from "./StoryCaptions";
import { StoryDiorama3DCanvas } from "./StoryDiorama3D";
import { STORY_TOTAL_FRAMES } from "./storyLipSyncData";

const StoryBGM: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  return (
    <Audio
      name="Playful History Score"
      src={staticFile("audio/story-bridge-bgm.wav")}
      volume={interpolate(
        frame,
        [
          0,
          0.5 * fps,
          24.5 * fps,
          28.2 * fps,
          32.0 * fps,
          durationInFrames - 0.8 * fps,
          durationInFrames,
        ],
        [0.08, 0.18, 0.18, 0.25, 0.18, 0.2, 0],
        {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }
      )}
    />
  );
};

const SnapFlashOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  if (frame < 849 || frame > 860) {
    return null;
  }
  const opacity = interpolate(frame, [849, 851, 860], [0.52, 0.34, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        background:
          "radial-gradient(circle at 66% 42%, rgba(254, 240, 138, 0.95) 0%, rgba(254, 240, 138, 0.45) 45%, rgba(254, 240, 138, 0) 85%)",
        opacity,
      }}
    />
  );
};

export const BroughtonBridgeStory: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#38BDF8" }}>
      <Sequence name="3D Story Diorama" durationInFrames={STORY_TOTAL_FRAMES}>
        <StoryDiorama3DCanvas />
      </Sequence>

      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background:
            "linear-gradient(to top, rgba(15, 23, 42, 0.36) 0%, rgba(15, 23, 42, 0.08) 26%, rgba(15, 23, 42, 0) 42%)",
        }}
      />

      <SnapFlashOverlay />

      <Track name="Story Beats">
        <Sequence name="Beat 01 - Hook Question" durationInFrames={249}>
          <Audio
            name="Beat 01 - Hook Narration"
            src={staticFile("audio/story-bridge-vo/beat-01-hook.wav")}
            volume={0.98}
          />
          <StoryCaptions
            name="Beat 01 - Hook Captions"
            width={888}
            combineTokensWithinMilliseconds={1800}
            style={{
              position: "absolute",
              bottom: 425,
              translate: "96px 0px",
            }}
            captions={[
              { text: "Have", startMs: 143, endMs: 269, timestampMs: 206, confidence: null },
              { text: " you", startMs: 302, endMs: 395, timestampMs: 348, confidence: null },
              { text: " ever", startMs: 448, endMs: 648, timestampMs: 548, confidence: null, pageBreakAfter: true },
              { text: " noticed", startMs: 698, endMs: 1031, timestampMs: 864, confidence: null },
              { text: " soldiers", startMs: 1099, endMs: 1654, timestampMs: 1376, confidence: null, pageBreakAfter: true },
              { text: " suddenly", startMs: 1744, endMs: 2094, timestampMs: 1919, confidence: null },
              { text: " stop", startMs: 2165, endMs: 2495, timestampMs: 2330, confidence: null },
              { text: " marching", startMs: 2558, endMs: 2998, timestampMs: 2778, confidence: null, pageBreakAfter: true },
              { text: " right", startMs: 3080, endMs: 3373, timestampMs: 3226, confidence: null },
              { text: " before", startMs: 3423, endMs: 3701, timestampMs: 3562, confidence: null, pageBreakAfter: true },
              { text: " crossing", startMs: 3755, endMs: 4147, timestampMs: 3951, confidence: null },
              { text: " a", startMs: 4183, endMs: 4263, timestampMs: 4223, confidence: null },
              { text: " bridge?", startMs: 4272, endMs: 4981, timestampMs: 4626, confidence: null, pageBreakAfter: true },
              { text: " It's", startMs: 5084, endMs: 5205, timestampMs: 5144, confidence: null },
              { text: " actually", startMs: 5281, endMs: 5724, timestampMs: 5502, confidence: null, pageBreakAfter: true },
              { text: " because", startMs: 5774, endMs: 6092, timestampMs: 5933, confidence: null },
              { text: " of", startMs: 6135, endMs: 6229, timestampMs: 6182, confidence: null },
              { text: " one", startMs: 6310, endMs: 6496, timestampMs: 6403, confidence: null, pageBreakAfter: true },
              { text: " embarrassing", startMs: 6545, endMs: 7138, timestampMs: 6841, confidence: null },
              { text: " mistake.", startMs: 7179, endMs: 8144, timestampMs: 7661, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence
          name="Beat 02 - 1831 Manchester Bridge"
          from={249}
          durationInFrames={244}
        >
          <Audio
            name="Beat 02 - Setup Narration"
            src={staticFile("audio/story-bridge-vo/beat-02-setup.wav")}
            volume={0.98}
          />
          <StoryCaptions
            name="Beat 02 - Setup Captions"
            width={888}
            combineTokensWithinMilliseconds={1800}
            style={{
              position: "absolute",
              bottom: 425,
              translate: "96px 0px",
            }}
            captions={[
              { text: "In", startMs: 132, endMs: 221, timestampMs: 176, confidence: null },
              { text: " 1831,", startMs: 270, endMs: 1400, timestampMs: 835, confidence: null },
              { text: " 74", startMs: 1515, endMs: 2149, timestampMs: 1832, confidence: null, pageBreakAfter: true },
              { text: " British", startMs: 2199, endMs: 2456, timestampMs: 2327, confidence: null },
              { text: " soldiers", startMs: 2529, endMs: 3092, timestampMs: 2810, confidence: null, pageBreakAfter: true },
              { text: " marched", startMs: 3165, endMs: 3500, timestampMs: 3332, confidence: null },
              { text: " proudly", startMs: 3572, endMs: 4108, timestampMs: 3840, confidence: null, pageBreakAfter: true },
              { text: " onto", startMs: 4165, endMs: 4396, timestampMs: 4280, confidence: null },
              { text: " a", startMs: 4444, endMs: 4524, timestampMs: 4484, confidence: null },
              { text: " brand", startMs: 4568, endMs: 4957, timestampMs: 4762, confidence: null },
              { text: " new", startMs: 5011, endMs: 5184, timestampMs: 5097, confidence: null, pageBreakAfter: true },
              { text: " iron", startMs: 5261, endMs: 5577, timestampMs: 5419, confidence: null },
              { text: " suspension", startMs: 5627, endMs: 6204, timestampMs: 5915, confidence: null, pageBreakAfter: true },
              { text: " bridge", startMs: 6262, endMs: 6621, timestampMs: 6441, confidence: null },
              { text: " in", startMs: 6673, endMs: 6757, timestampMs: 6715, confidence: null },
              { text: " Manchester.", startMs: 6806, endMs: 7973, timestampMs: 7389, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence
          name="Beat 03 - Whistling & Bounce"
          from={493}
          durationInFrames={284}
        >
          <Audio
            name="Beat 03 - Rhythm Narration"
            src={staticFile("audio/story-bridge-vo/beat-03-rhythm.wav")}
            volume={0.98}
          />
          <StoryCaptions
            name="Beat 03 - Rhythm Captions"
            width={888}
            combineTokensWithinMilliseconds={1800}
            style={{
              position: "absolute",
              bottom: 425,
              translate: "96px 0px",
            }}
            captions={[
              { text: "Halfway", startMs: 169, endMs: 528, timestampMs: 348, confidence: null },
              { text: " across,", startMs: 578, endMs: 1079, timestampMs: 828, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 1223, endMs: 1303, timestampMs: 1263, confidence: null },
              { text: " bridge", startMs: 1340, endMs: 1632, timestampMs: 1486, confidence: null },
              { text: " started", startMs: 1682, endMs: 2004, timestampMs: 1843, confidence: null, pageBreakAfter: true },
              { text: " bouncing", startMs: 2059, endMs: 2538, timestampMs: 2298, confidence: null },
              { text: " slightly", startMs: 2649, endMs: 3111, timestampMs: 2880, confidence: null, pageBreakAfter: true },
              { text: " under", startMs: 3161, endMs: 3336, timestampMs: 3248, confidence: null },
              { text: " their", startMs: 3377, endMs: 3523, timestampMs: 3450, confidence: null },
              { text: " boots.", startMs: 3590, endMs: 4464, timestampMs: 4027, confidence: null, pageBreakAfter: true },
              { text: " Someone", startMs: 4555, endMs: 4877, timestampMs: 4716, confidence: null },
              { text: " began", startMs: 4926, endMs: 5252, timestampMs: 5089, confidence: null, pageBreakAfter: true },
              { text: " whistling", startMs: 5314, endMs: 5682, timestampMs: 5498, confidence: null },
              { text: " a", startMs: 5726, endMs: 5806, timestampMs: 5766, confidence: null },
              { text: " tune,", startMs: 5848, endMs: 6334, timestampMs: 6091, confidence: null, pageBreakAfter: true },
              { text: " and", startMs: 6494, endMs: 6574, timestampMs: 6534, confidence: null },
              { text: " the", startMs: 6596, endMs: 6676, timestampMs: 6636, confidence: null },
              { text: " soldiers", startMs: 6728, endMs: 7258, timestampMs: 6993, confidence: null, pageBreakAfter: true },
              { text: " playfully", startMs: 7334, endMs: 7763, timestampMs: 7548, confidence: null },
              { text: " stomped", startMs: 7839, endMs: 8262, timestampMs: 8050, confidence: null, pageBreakAfter: true },
              { text: " in", startMs: 8316, endMs: 8417, timestampMs: 8366, confidence: null },
              { text: " rhythm.", startMs: 8468, endMs: 9327, timestampMs: 8897, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence
          name="Beat 04 - Bolt Snaps!"
          from={777}
          durationInFrames={198}
        >
          <Audio
            name="Beat 04 - Snap Narration"
            src={staticFile("audio/story-bridge-vo/beat-04-snap.wav")}
            volume={0.98}
          />
          <StoryCaptions
            name="Beat 04 - Snap Captions"
            width={888}
            combineTokensWithinMilliseconds={1800}
            style={{
              position: "absolute",
              bottom: 425,
              translate: "96px 0px",
            }}
            captions={[
              { text: "Bad", startMs: 107, endMs: 339, timestampMs: 223, confidence: null },
              { text: " idea.", startMs: 390, endMs: 1017, timestampMs: 703, confidence: null, pageBreakAfter: true },
              { text: " A", startMs: 1214, endMs: 1294, timestampMs: 1254, confidence: null },
              { text: " giant", startMs: 1311, endMs: 1675, timestampMs: 1493, confidence: null },
              { text: " iron", startMs: 1739, endMs: 2013, timestampMs: 1876, confidence: null },
              { text: " bolt", startMs: 2063, endMs: 2326, timestampMs: 2194, confidence: null, pageBreakAfter: true },
              { text: " snapped", startMs: 2388, endMs: 2724, timestampMs: 2556, confidence: null },
              { text: " right", startMs: 2791, endMs: 2964, timestampMs: 2877, confidence: null },
              { text: " in", startMs: 2991, endMs: 3071, timestampMs: 3031, confidence: null },
              { text: " half,", startMs: 3108, endMs: 3560, timestampMs: 3334, confidence: null, pageBreakAfter: true },
              { text: " dropping", startMs: 3646, endMs: 4013, timestampMs: 3829, confidence: null },
              { text: " 60", startMs: 4089, endMs: 4398, timestampMs: 4243, confidence: null },
              { text: " men", startMs: 4448, endMs: 4629, timestampMs: 4538, confidence: null, pageBreakAfter: true },
              { text: " straight", startMs: 4711, endMs: 5026, timestampMs: 4868, confidence: null },
              { text: " into", startMs: 5052, endMs: 5207, timestampMs: 5129, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 5239, endMs: 5319, timestampMs: 5279, confidence: null },
              { text: " river", startMs: 5342, endMs: 5553, timestampMs: 5447, confidence: null },
              { text: " below!", startMs: 5603, endMs: 6429, timestampMs: 6016, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence
          name="Beat 05 - Resonance Lesson"
          from={975}
          durationInFrames={337}
        >
          <Audio
            name="Beat 05 - Science Narration"
            src={staticFile("audio/story-bridge-vo/beat-05-science.wav")}
            volume={0.98}
          />
          <StoryCaptions
            name="Beat 05 - Science Captions"
            width={888}
            combineTokensWithinMilliseconds={1800}
            style={{
              position: "absolute",
              bottom: 425,
              translate: "96px 0px",
            }}
            captions={[
              { text: "Thankfully", startMs: 158, endMs: 673, timestampMs: 415, confidence: null },
              { text: " nobody", startMs: 746, endMs: 1187, timestampMs: 966, confidence: null },
              { text: " died,", startMs: 1250, endMs: 1701, timestampMs: 1475, confidence: null, pageBreakAfter: true },
              { text: " and", startMs: 1747, endMs: 1827, timestampMs: 1787, confidence: null },
              { text: " engineers", startMs: 1866, endMs: 2455, timestampMs: 2160, confidence: null },
              { text: " learned", startMs: 2522, endMs: 2780, timestampMs: 2651, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 2817, endMs: 2897, timestampMs: 2857, confidence: null },
              { text: " huge", startMs: 2932, endMs: 3255, timestampMs: 3093, confidence: null },
              { text: " lesson.", startMs: 3305, endMs: 4074, timestampMs: 3689, confidence: null, pageBreakAfter: true },
              { text: " Every", startMs: 4149, endMs: 4410, timestampMs: 4279, confidence: null },
              { text: " bridge", startMs: 4487, endMs: 4869, timestampMs: 4678, confidence: null },
              { text: " has", startMs: 4919, endMs: 5056, timestampMs: 4987, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 5097, endMs: 5177, timestampMs: 5137, confidence: null },
              { text: " natural", startMs: 5199, endMs: 5615, timestampMs: 5407, confidence: null },
              { text: " frequency,", startMs: 5679, endMs: 6507, timestampMs: 6093, confidence: null, pageBreakAfter: true },
              { text: " and", startMs: 6611, endMs: 6691, timestampMs: 6651, confidence: null },
              { text: " matching", startMs: 6739, endMs: 7127, timestampMs: 6933, confidence: null },
              { text: " that", startMs: 7175, endMs: 7335, timestampMs: 7255, confidence: null, pageBreakAfter: true },
              { text: " beat", startMs: 7404, endMs: 7646, timestampMs: 7525, confidence: null },
              { text: " multiplies", startMs: 7703, endMs: 8400, timestampMs: 8051, confidence: null },
              { text: " tiny", startMs: 8479, endMs: 8858, timestampMs: 8668, confidence: null, pageBreakAfter: true },
              { text: " steps", startMs: 8932, endMs: 9304, timestampMs: 9118, confidence: null },
              { text: " into", startMs: 9333, endMs: 9513, timestampMs: 9423, confidence: null },
              { text: " giant", startMs: 9572, endMs: 9960, timestampMs: 9766, confidence: null },
              { text: " swings.", startMs: 10034, endMs: 11077, timestampMs: 10555, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence
          name="Beat 06 - Break Step Loop"
          from={1312}
          durationInFrames={205}
        >
          <Audio
            name="Beat 06 - Loop Narration"
            src={staticFile("audio/story-bridge-vo/beat-06-loop.wav")}
            volume={0.98}
          />
          <StoryCaptions
            name="Beat 06 - Loop Captions"
            width={888}
            combineTokensWithinMilliseconds={1800}
            style={{
              position: "absolute",
              bottom: 425,
              translate: "96px 0px",
            }}
            captions={[
              { text: "Ever", startMs: 106, endMs: 307, timestampMs: 206, confidence: null },
              { text: " since", startMs: 375, endMs: 569, timestampMs: 472, confidence: null },
              { text: " that", startMs: 619, endMs: 802, timestampMs: 710, confidence: null },
              { text: " swim,", startMs: 859, endMs: 1291, timestampMs: 1075, confidence: null, pageBreakAfter: true },
              { text: " armies", startMs: 1406, endMs: 1793, timestampMs: 1599, confidence: null },
              { text: " command", startMs: 1844, endMs: 2211, timestampMs: 2027, confidence: null, pageBreakAfter: true },
              { text: " troops", startMs: 2280, endMs: 2584, timestampMs: 2432, confidence: null },
              { text: " to", startMs: 2634, endMs: 2714, timestampMs: 2674, confidence: null },
              { text: " break", startMs: 2738, endMs: 2969, timestampMs: 2853, confidence: null },
              { text: " step", startMs: 3018, endMs: 3243, timestampMs: 3130, confidence: null, pageBreakAfter: true },
              { text: " on", startMs: 3273, endMs: 3407, timestampMs: 3340, confidence: null },
              { text: " bridges,", startMs: 3457, endMs: 4137, timestampMs: 3797, confidence: null, pageBreakAfter: true },
              { text: " which", startMs: 4217, endMs: 4357, timestampMs: 4287, confidence: null },
              { text: " makes", startMs: 4390, endMs: 4612, timestampMs: 4501, confidence: null },
              { text: " crossing", startMs: 4669, endMs: 5076, timestampMs: 4872, confidence: null, pageBreakAfter: true },
              { text: " look", startMs: 5126, endMs: 5301, timestampMs: 5213, confidence: null },
              { text: " pretty", startMs: 5355, endMs: 5583, timestampMs: 5469, confidence: null },
              { text: " hilarious.", startMs: 5632, endMs: 6689, timestampMs: 6160, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>
      </Track>

      <Track name="BGM">
        <StoryBGM />
      </Track>

      <Track name="SFX">
        <Audio
          name="Soldier whistle tune"
          src={staticFile("sfx/story-whistle.wav")}
          from={652}
          volume={0.46}
        />
        <Audio
          name="Iron bridge bolt snap"
          src={staticFile("sfx/story-snap.wav")}
          from={849}
          volume={0.76}
        />
        <Audio
          name="River plunge splash"
          src={staticFile("sfx/story-splash.wav")}
          from={928}
          volume={0.62}
        />
        <Audio
          name="Resonance chalkboard ping"
          src={staticFile("sfx/story-chalk.wav")}
          from={1145}
          volume={0.54}
        />
      </Track>
    </AbsoluteFill>
  );
};

export const BroughtonBridgeCover: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#38BDF8" }}>
      <StoryDiorama3DCanvas overrideFrame={876} />
      <div
        style={{
          position: "absolute",
          top: 155,
          left: 96,
          right: 96,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            fontFamily: DISPLAY_FONT,
            fontSize: 70,
            fontWeight: 700,
            lineHeight: 1.08,
            textAlign: "center",
            color: "#FFFFFF",
            WebkitTextStroke: "14px #0F172A",
            paintOrder: "stroke fill",
            filter: "drop-shadow(0px 8px 14px rgba(0, 0, 0, 0.48))",
          }}
        >
          WHY SOLDIERS CAN&apos;T MARCH ON{" "}
          <span style={{ color: "#FACC15" }}>BRIDGES</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};
