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
import { RailroadCaptions } from "./RailroadCaptions";
import {
  RailroadDiorama3DCanvas,
  type RailroadTimeline,
} from "./RailroadDiorama3D";
import {
  RAILROAD_HINGLISH_BEATS,
  RAILROAD_HINGLISH_CAPTIONS,
  RAILROAD_HINGLISH_TOTAL_FRAMES,
  getRailroadHinglishMouthOpen,
} from "./railroadHinglishLipSyncData";

export const RAILROAD_HINGLISH_TIMELINE: RailroadTimeline = {
  totalFrames: RAILROAD_HINGLISH_TOTAL_FRAMES,
  hopStart: 50,
  hopEnd: 67,
  locoStart: 22,
  hookEnd: 106,
  race2aEnd: 348,
  raceEnd: 456,
  crewEnd: 556,
  fingerDipStart: 578,
  fingerDipDown: 620,
  fingerHoldEnd: 668,
  fingerHide: 686,
  bossAngerFrame: 632,
  purpleFrame: 716,
  yellStart: 756,
  yellEnd: 826,
  refuseEnd: 897,
  clickety4aEnd: 1102,
  clickety4bEnd: 1193,
  clickety4cEnd: 1332,
  clickety4dSwitch: 1432,
  clicketyEnd: 1512,
  summer5aEnd: 1615,
  coinPeakFrame: 1678,
  calJulyStart: 1752,
  summer5bEnd: 1870,
  smugSpeakStart: 1870,
  summerEnd: 1996,
  groanEnd: 2252,
  gapCloseStart: 2295,
  gapCloseEnd: 2378,
  touchingEnd: 2430,
  snakeFrame: 2521,
  plungeStart: 2608,
  explosionFrame: 2642,
};

const HINGLISH_COVER_FRAME = 2660;

const RailroadHinglishBGM: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  return (
    <Audio
      name="Frontier Story Score (Hinglish Cut)"
      src={staticFile("audio/railroad-bgm-hinglish.wav")}
      volume={interpolate(
        frame,
        [
          0,
          0.6 * fps,
          66.5 * fps,
          71.5 * fps,
          durationInFrames - 1.2 * fps,
          durationInFrames,
        ],
        [0.04, 0.11, 0.11, 0.15, 0.12, 0],
        {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }
      )}
    />
  );
};

const ImpactFlashOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const { snakeFrame, explosionFrame } = RAILROAD_HINGLISH_TIMELINE;

  const snakeOpacity =
    frame >= snakeFrame && frame <= snakeFrame + 8
      ? interpolate(
          frame,
          [snakeFrame, snakeFrame + 2, snakeFrame + 8],
          [0.35, 0.2, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
        )
      : 0;

  const boomOpacity =
    frame >= explosionFrame && frame <= explosionFrame + 14
      ? interpolate(
          frame,
          [explosionFrame, explosionFrame + 3, explosionFrame + 14],
          [0.72, 0.45, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
        )
      : 0;

  const totalOpacity = Math.max(snakeOpacity, boomOpacity);
  if (totalOpacity <= 0.01) {
    return null;
  }

  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        background:
          "radial-gradient(circle at 50% 42%, rgba(254, 240, 138, 0.96) 0%, rgba(249, 115, 22, 0.48) 48%, rgba(249, 115, 22, 0) 88%)",
        opacity: totalOpacity,
      }}
    />
  );
};

export const PerfectRailroadHinglishStory: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#0EA5E9" }}>
      <Sequence
        name="3D Railroad Diorama (Hinglish)"
        durationInFrames={RAILROAD_HINGLISH_TOTAL_FRAMES}
      >
        <RailroadDiorama3DCanvas
          timeline={RAILROAD_HINGLISH_TIMELINE}
          getMouthOpen={getRailroadHinglishMouthOpen}
        />
      </Sequence>

      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background:
            "linear-gradient(to top, rgba(15, 23, 42, 0.34) 0%, rgba(15, 23, 42, 0.06) 26%, rgba(15, 23, 42, 0) 42%)",
        }}
      />

      <ImpactFlashOverlay />

      <Track name="Story Beats (Hinglish)">
        <Sequence
          name="Beat 01 - Hook (Gaps Kaatna)"
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-01-hook"][1]}
        >
          <Audio
            name="Beat 01 - Hook VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-01-hook.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 01 - Hook Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-01-hook"]}
          />
        </Sequence>

        <Sequence
          name="Beat 02 - Canyon Race"
          from={RAILROAD_HINGLISH_BEATS["beat-02-race"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-02-race"][1]}
        >
          <Audio
            name="Beat 02 - Race VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-02-race.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 02 - Race Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-02-race"]}
          />
        </Sequence>

        <Sequence
          name="Beat 03A - Purple Boss"
          from={RAILROAD_HINGLISH_BEATS["beat-03a-boss"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-03a-boss"][1]}
        >
          <Audio
            name="Beat 03A - Boss VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-03a-boss.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 03A - Boss Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-03a-boss"]}
          />
        </Sequence>

        <Sequence
          name="Beat 03B - Boss Yells"
          from={RAILROAD_HINGLISH_BEATS["beat-03b-boss-yell"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-03b-boss-yell"][1]}
        >
          <Audio
            name="Beat 03B - Boss Yell VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-03b-boss-yell.wav")}
            volume={1.0}
          />
          <RailroadCaptions
            name="Beat 03B - Boss Yell Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-03b-boss-yell"]}
          />
        </Sequence>

        <Sequence
          name="Beat 03C - Engineer Refuses"
          from={RAILROAD_HINGLISH_BEATS["beat-03c-refuse"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-03c-refuse"][1]}
        >
          <Audio
            name="Beat 03C - Refuse VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-03c-refuse.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 03C - Refuse Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-03c-refuse"]}
          />
        </Sequence>

        <Sequence
          name="Beat 04 - Clickety-Clack"
          from={RAILROAD_HINGLISH_BEATS["beat-04-clickety"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-04-clickety"][1]}
        >
          <Audio
            name="Beat 04 - Clickety VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-04-clickety.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 04 - Clickety Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-04-clickety"]}
          />
        </Sequence>

        <Sequence
          name="Beat 05A - Summer Expansion"
          from={RAILROAD_HINGLISH_BEATS["beat-05a-summer"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-05a-summer"][1]}
        >
          <Audio
            name="Beat 05A - Summer VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-05a-summer.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 05A - Summer Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-05a-summer"]}
          />
        </Sequence>

        <Sequence
          name="Beat 05B - Smug Boss"
          from={RAILROAD_HINGLISH_BEATS["beat-05b-boss-smug"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-05b-boss-smug"][1]}
        >
          <Audio
            name="Beat 05B - Boss Smug VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-05b-boss-smug.wav")}
            volume={1.0}
          />
          <RailroadCaptions
            name="Beat 05B - Boss Smug Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-05b-boss-smug"]}
          />
        </Sequence>

        <Sequence
          name="Beat 06 - Snake Buckle Climax"
          from={RAILROAD_HINGLISH_BEATS["beat-06-climax"][0]}
          durationInFrames={RAILROAD_HINGLISH_BEATS["beat-06-climax"][1]}
        >
          <Audio
            name="Beat 06 - Climax VO"
            src={staticFile("audio/story-railroad-hinglish-vo/beat-06-climax.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 06 - Climax Captions"
            width={900}
            combineTokensWithinMilliseconds={2800}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={RAILROAD_HINGLISH_CAPTIONS["beat-06-climax"]}
          />
        </Sequence>
      </Track>

      <Track name="BGM">
        <RailroadHinglishBGM />
      </Track>

      <Track name="SFX">
        <Audio
          name="Hacksaw Rail Cut"
          src={staticFile("sfx/rail-saw.wav")}
          from={4}
          volume={0.34}
        />
        <Audio
          name="Steam Train Pass"
          src={staticFile("sfx/rail-whistle.wav")}
          from={52}
          volume={0.44}
        />
        <Audio
          name="Boss Purple Steam Kettle"
          src={staticFile("sfx/rail-steam-angry.wav")}
          from={714}
          volume={0.38}
        />
        <Audio
          name="Clickety-Clack Track"
          src={staticFile("sfx/rail-clack.wav")}
          from={1202}
          volume={0.48}
        />
        <Audio
          name="Hot Rail Groan"
          src={staticFile("sfx/rail-creak.wav")}
          from={2140}
          volume={0.42}
        />
        <Audio
          name="Snake Buckle Fireball Crash"
          src={staticFile("sfx/rail-explode.wav")}
          from={2630}
          volume={0.68}
        />
      </Track>
    </AbsoluteFill>
  );
};

export const PerfectRailroadHinglishCover: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#0EA5E9" }}>
      <RailroadDiorama3DCanvas
        overrideFrame={HINGLISH_COVER_FRAME}
        timeline={RAILROAD_HINGLISH_TIMELINE}
        getMouthOpen={getRailroadHinglishMouthOpen}
      />
      <div
        style={{
          position: "absolute",
          top: 78,
          left: 84,
          right: 84,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            fontFamily: DISPLAY_FONT,
            fontSize: 66,
            fontWeight: 700,
            lineHeight: 1.08,
            textAlign: "center",
            color: "#FFFFFF",
            WebkitTextStroke: "14px #0F172A",
            paintOrder: "stroke fill",
            filter: "drop-shadow(0px 8px 14px rgba(0, 0, 0, 0.52))",
          }}
        >
          <span style={{ color: "#FACC15" }}>PERFECT RAILROADS</span>{" "}
          FAIL KYUN HOTE HAIN?
        </div>
      </div>
    </AbsoluteFill>
  );
};
