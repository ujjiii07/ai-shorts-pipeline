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
  RAIL_EXPLOSION_FRAME,
  RAIL_SNAKE_FRAME,
  RailroadDiorama3DCanvas,
} from "./RailroadDiorama3D";
import { RAILROAD_TOTAL_FRAMES } from "./railroadLipSyncData";

const RailroadBGM: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  return (
    <Audio
      name="Frontier Story Score"
      src={staticFile("audio/railroad-bgm.wav")}
      volume={interpolate(
        frame,
        [
          0,
          0.5 * fps,
          50.5 * fps,
          56.0 * fps,
          durationInFrames - 1.0 * fps,
          durationInFrames,
        ],
        [0.07, 0.16, 0.16, 0.22, 0.18, 0],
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

  const snakeOpacity =
    frame >= RAIL_SNAKE_FRAME && frame <= RAIL_SNAKE_FRAME + 8
      ? interpolate(
          frame,
          [RAIL_SNAKE_FRAME, RAIL_SNAKE_FRAME + 2, RAIL_SNAKE_FRAME + 8],
          [0.35, 0.2, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
        )
      : 0;

  const boomOpacity =
    frame >= RAIL_EXPLOSION_FRAME && frame <= RAIL_EXPLOSION_FRAME + 14
      ? interpolate(
          frame,
          [RAIL_EXPLOSION_FRAME, RAIL_EXPLOSION_FRAME + 3, RAIL_EXPLOSION_FRAME + 14],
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

export const PerfectRailroadStory: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#0EA5E9" }}>
      <Sequence name="3D Railroad Diorama" durationInFrames={RAILROAD_TOTAL_FRAMES}>
        <RailroadDiorama3DCanvas />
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

      <Track name="Story Beats">
        <Sequence name="Beat 01 - Hook (Sawing Gaps)" durationInFrames={95}>
          <Audio
            name="Beat 01 - Hook VO"
            src={staticFile("audio/story-railroad-vo/beat-01-hook.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 01 - Hook Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "He", startMs: 77, endMs: 161, timestampMs: 119, confidence: null },
              { text: " sawed", startMs: 217, endMs: 438, timestampMs: 327, confidence: null },
              { text: " gaps", startMs: 485, endMs: 728, timestampMs: 606, confidence: null, pageBreakAfter: true },
              { text: " into", startMs: 752, endMs: 920, timestampMs: 836, confidence: null },
              { text: " a", startMs: 950, endMs: 1030, timestampMs: 990, confidence: null },
              { text: " railroad", startMs: 1030, endMs: 1568, timestampMs: 1299, confidence: null, pageBreakAfter: true },
              { text: " every", startMs: 1654, endMs: 1890, timestampMs: 1772, confidence: null },
              { text: " 39", startMs: 1965, endMs: 2438, timestampMs: 2201, confidence: null },
              { text: " feet.", startMs: 2509, endMs: 3017, timestampMs: 2763, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 02 - Canyon Race" from={95} durationInFrames={276}>
          <Audio
            name="Beat 02 - Race VO"
            src={staticFile("audio/story-railroad-vo/beat-02-race.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 02 - Race Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "You", startMs: 125, endMs: 217, timestampMs: 171, confidence: null },
              { text: " see,", startMs: 286, endMs: 564, timestampMs: 425, confidence: null, pageBreakAfter: true },
              { text: " two", startMs: 686, endMs: 841, timestampMs: 763, confidence: null, pageBreakAfter: true },
              { text: " companies", startMs: 888, endMs: 1302, timestampMs: 1095, confidence: null },
              { text: " are", startMs: 1345, endMs: 1434, timestampMs: 1389, confidence: null, pageBreakAfter: true },
              { text: " racing", startMs: 1482, endMs: 1837, timestampMs: 1659, confidence: null, pageBreakAfter: true },
              { text: " to", startMs: 1883, endMs: 1963, timestampMs: 1923, confidence: null },
              { text: " build", startMs: 1989, endMs: 2176, timestampMs: 2082, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 2207, endMs: 2287, timestampMs: 2247, confidence: null, pageBreakAfter: true },
              { text: " railroad", startMs: 2321, endMs: 2821, timestampMs: 2571, confidence: null },
              { text: " along", startMs: 2871, endMs: 3108, timestampMs: 2989, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 3139, endMs: 3219, timestampMs: 3179, confidence: null, pageBreakAfter: true },
              { text: " canyon", startMs: 3231, endMs: 3661, timestampMs: 3446, confidence: null },
              { text: " so", startMs: 3726, endMs: 3871, timestampMs: 3798, confidence: null, pageBreakAfter: true },
              { text: " deep", startMs: 3945, endMs: 4149, timestampMs: 4047, confidence: null, pageBreakAfter: true },
              { text: " you", startMs: 4194, endMs: 4288, timestampMs: 4241, confidence: null },
              { text: " can't", startMs: 4351, endMs: 4600, timestampMs: 4475, confidence: null, pageBreakAfter: true },
              { text: " see", startMs: 4666, endMs: 4808, timestampMs: 4737, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 4836, endMs: 4916, timestampMs: 4876, confidence: null },
              { text: " bottom.", startMs: 4933, endMs: 5707, timestampMs: 5320, confidence: null, pageBreakAfter: true },
              { text: " And", startMs: 5777, endMs: 5857, timestampMs: 5817, confidence: null, pageBreakAfter: true },
              { text: " whoever", startMs: 5891, endMs: 6181, timestampMs: 6036, confidence: null },
              { text: " finishes", startMs: 6240, endMs: 6661, timestampMs: 6450, confidence: null, pageBreakAfter: true },
              { text: " first", startMs: 6740, endMs: 7059, timestampMs: 6899, confidence: null, pageBreakAfter: true },
              { text: " gets", startMs: 7108, endMs: 7320, timestampMs: 7214, confidence: null },
              { text: " the", startMs: 7362, endMs: 7442, timestampMs: 7402, confidence: null, pageBreakAfter: true },
              { text: " whole", startMs: 7459, endMs: 7663, timestampMs: 7561, confidence: null, pageBreakAfter: true },
              { text: " country's", startMs: 7711, endMs: 8096, timestampMs: 7903, confidence: null },
              { text: " business.", startMs: 8143, endMs: 9114, timestampMs: 8628, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 03A - Purple Boss" from={371} durationInFrames={232}>
          <Audio
            name="Beat 03A - Boss VO"
            src={staticFile("audio/story-railroad-vo/beat-03a-boss.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 03A - Boss Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "And", startMs: 118, endMs: 206, timestampMs: 162, confidence: null },
              { text: " he's", startMs: 248, endMs: 419, timestampMs: 333, confidence: null },
              { text: " the", startMs: 463, endMs: 543, timestampMs: 503, confidence: null, pageBreakAfter: true },
              { text: " youngest", startMs: 604, endMs: 974, timestampMs: 789, confidence: null },
              { text: " engineer", startMs: 1019, endMs: 1554, timestampMs: 1286, confidence: null, pageBreakAfter: true },
              { text: " on the", startMs: 1625, endMs: 1780, timestampMs: 1702, confidence: null, pageBreakAfter: true },
              { text: " job.", startMs: 1829, endMs: 2524, timestampMs: 2176, confidence: null, pageBreakAfter: true },
              { text: " When", startMs: 2568, endMs: 2665, timestampMs: 2616, confidence: null },
              { text: " his", startMs: 2691, endMs: 2811, timestampMs: 2751, confidence: null, pageBreakAfter: true },
              { text: " boss", startMs: 2880, endMs: 3155, timestampMs: 3017, confidence: null, pageBreakAfter: true },
              { text: " sees", startMs: 3223, endMs: 3436, timestampMs: 3329, confidence: null },
              { text: " a", startMs: 3484, endMs: 3564, timestampMs: 3524, confidence: null, pageBreakAfter: true },
              { text: " finger-wide", startMs: 3640, endMs: 4202, timestampMs: 3921, confidence: null, pageBreakAfter: true },
              { text: " gap", startMs: 4257, endMs: 4521, timestampMs: 4389, confidence: null },
              { text: " between", startMs: 4568, endMs: 4843, timestampMs: 4705, confidence: null, pageBreakAfter: true },
              { text: " every", startMs: 4906, endMs: 5147, timestampMs: 5026, confidence: null, pageBreakAfter: true },
              { text: " single", startMs: 5220, endMs: 5503, timestampMs: 5361, confidence: null },
              { text: " rail,", startMs: 5551, endMs: 5992, timestampMs: 5771, confidence: null, pageBreakAfter: true },
              { text: " his", startMs: 6037, endMs: 6186, timestampMs: 6111, confidence: null },
              { text: " face", startMs: 6246, endMs: 6495, timestampMs: 6370, confidence: null },
              { text: " goes", startMs: 6542, endMs: 6747, timestampMs: 6644, confidence: null, pageBreakAfter: true },
              { text: " purple.", startMs: 6803, endMs: 7646, timestampMs: 7224, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 03B - Boss Yells" from={603} durationInFrames={45}>
          <Audio
            name="Beat 03B - Boss Yell VO"
            src={staticFile("audio/story-railroad-vo/beat-03b-boss-yell.wav")}
            volume={1.0}
          />
          <RailroadCaptions
            name="Beat 03B - Boss Yell Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "You're", startMs: 87, endMs: 196, timestampMs: 141, confidence: null },
              { text: " wrecking", startMs: 245, endMs: 537, timestampMs: 391, confidence: null, pageBreakAfter: true },
              { text: " my", startMs: 568, endMs: 708, timestampMs: 638, confidence: null, pageBreakAfter: true },
              { text: " railroad!", startMs: 756, endMs: 1331, timestampMs: 1043, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 03C - Engineer Refuses" from={648} durationInFrames={51}>
          <Audio
            name="Beat 03C - Refuse VO"
            src={staticFile("audio/story-railroad-vo/beat-03c-refuse.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 03C - Refuse Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "But", startMs: 50, endMs: 142, timestampMs: 96, confidence: null },
              { text: " he", startMs: 165, endMs: 245, timestampMs: 205, confidence: null },
              { text: " won't", startMs: 274, endMs: 439, timestampMs: 356, confidence: null, pageBreakAfter: true },
              { text: " close", startMs: 484, endMs: 731, timestampMs: 607, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 758, endMs: 838, timestampMs: 798, confidence: null },
              { text: " single", startMs: 866, endMs: 1141, timestampMs: 1003, confidence: null, pageBreakAfter: true },
              { text: " one.", startMs: 1176, endMs: 1566, timestampMs: 1371, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 04 - Clickety-Clack" from={699} durationInFrames={453}>
          <Audio
            name="Beat 04 - Clickety VO"
            src={staticFile("audio/story-railroad-vo/beat-04-clickety.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 04 - Clickety Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "The", startMs: 104, endMs: 184, timestampMs: 144, confidence: null },
              { text: " other", startMs: 227, endMs: 405, timestampMs: 316, confidence: null },
              { text: " company", startMs: 451, endMs: 835, timestampMs: 643, confidence: null, pageBreakAfter: true },
              { text: " lays", startMs: 884, endMs: 1115, timestampMs: 999, confidence: null },
              { text: " their", startMs: 1160, endMs: 1297, timestampMs: 1228, confidence: null },
              { text: " rails", startMs: 1354, endMs: 1718, timestampMs: 1536, confidence: null, pageBreakAfter: true },
              { text: " end", startMs: 1791, endMs: 2005, timestampMs: 1898, confidence: null },
              { text: " to", startMs: 2054, endMs: 2160, timestampMs: 2107, confidence: null },
              { text: " end,", startMs: 2228, endMs: 2677, timestampMs: 2452, confidence: null, pageBreakAfter: true },
              { text: " perfectly", startMs: 2737, endMs: 3191, timestampMs: 2964, confidence: null },
              { text: " smooth,", startMs: 3281, endMs: 3759, timestampMs: 3520, confidence: null, pageBreakAfter: true },
              { text: " and", startMs: 3803, endMs: 3883, timestampMs: 3843, confidence: null, pageBreakAfter: true },
              { text: " finishes", startMs: 3943, endMs: 4312, timestampMs: 4127, confidence: null },
              { text: " first.", startMs: 4376, endMs: 5075, timestampMs: 4725, confidence: null, pageBreakAfter: true },
              { text: " Their", startMs: 5132, endMs: 5235, timestampMs: 5183, confidence: null, pageBreakAfter: true },
              { text: " trains", startMs: 5282, endMs: 5640, timestampMs: 5461, confidence: null },
              { text: " glide", startMs: 5708, endMs: 5977, timestampMs: 5842, confidence: null, pageBreakAfter: true },
              { text: " across", startMs: 6004, endMs: 6281, timestampMs: 6142, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 6322, endMs: 6402, timestampMs: 6362, confidence: null },
              { text: " canyon", startMs: 6418, endMs: 6780, timestampMs: 6599, confidence: null, pageBreakAfter: true },
              { text: " without", startMs: 6820, endMs: 7029, timestampMs: 6924, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 7054, endMs: 7134, timestampMs: 7094, confidence: null },
              { text: " sound,", startMs: 7162, endMs: 7646, timestampMs: 7404, confidence: null, pageBreakAfter: true },
              { text: " while", startMs: 7697, endMs: 7816, timestampMs: 7756, confidence: null, pageBreakAfter: true },
              { text: " his", startMs: 7840, endMs: 7948, timestampMs: 7894, confidence: null },
              { text: " go", startMs: 7989, endMs: 8130, timestampMs: 8059, confidence: null, pageBreakAfter: true },
              { text: " clickety-clack", startMs: 8177, endMs: 8866, timestampMs: 8521, confidence: null, pageBreakAfter: true },
              { text: " over", startMs: 8894, endMs: 9082, timestampMs: 8988, confidence: null },
              { text: " every", startMs: 9129, endMs: 9362, timestampMs: 9245, confidence: null, pageBreakAfter: true },
              { text: " gap.", startMs: 9411, endMs: 10016, timestampMs: 9713, confidence: null, pageBreakAfter: true },
              { text: " The", startMs: 10075, endMs: 10155, timestampMs: 10115, confidence: null, pageBreakAfter: true },
              { text: " newspapers", startMs: 10174, endMs: 10724, timestampMs: 10449, confidence: null },
              { text: " start", startMs: 10769, endMs: 11015, timestampMs: 10892, confidence: null, pageBreakAfter: true },
              { text: " calling", startMs: 11064, endMs: 11352, timestampMs: 11208, confidence: null, pageBreakAfter: true },
              { text: " it", startMs: 11384, endMs: 11464, timestampMs: 11424, confidence: null },
              { text: " the", startMs: 11471, endMs: 11551, timestampMs: 11511, confidence: null, pageBreakAfter: true },
              { text: " clickety-clack", startMs: 11565, endMs: 12176, timestampMs: 11870, confidence: null, pageBreakAfter: true },
              { text: " line,", startMs: 12222, endMs: 12581, timestampMs: 12401, confidence: null },
              { text: " and", startMs: 12692, endMs: 12772, timestampMs: 12732, confidence: null, pageBreakAfter: true },
              { text: " everyone", startMs: 12804, endMs: 13159, timestampMs: 12981, confidence: null },
              { text: " switches", startMs: 13206, endMs: 13534, timestampMs: 13370, confidence: null },
              { text: " to", startMs: 13580, endMs: 13660, timestampMs: 13620, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 13660, endMs: 13736, timestampMs: 13698, confidence: null },
              { text: " quiet", startMs: 13751, endMs: 14041, timestampMs: 13896, confidence: null },
              { text: " trains.", startMs: 14087, endMs: 15022, timestampMs: 14554, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 05A - Summer Shrinking" from={1152} durationInFrames={308}>
          <Audio
            name="Beat 05A - Summer VO"
            src={staticFile("audio/story-railroad-vo/beat-05a-summer.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 05A - Summer Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "Then", startMs: 122, endMs: 273, timestampMs: 197, confidence: null },
              { text: " summer", startMs: 341, endMs: 596, timestampMs: 468, confidence: null },
              { text: " comes,", startMs: 662, endMs: 1036, timestampMs: 849, confidence: null, pageBreakAfter: true },
              { text: " and", startMs: 1070, endMs: 1150, timestampMs: 1110, confidence: null },
              { text: " something", startMs: 1191, endMs: 1498, timestampMs: 1344, confidence: null },
              { text: " weird", startMs: 1565, endMs: 1810, timestampMs: 1687, confidence: null, pageBreakAfter: true },
              { text: " happens.", startMs: 1856, endMs: 2565, timestampMs: 2210, confidence: null, pageBreakAfter: true },
              { text: " His", startMs: 2652, endMs: 2779, timestampMs: 2715, confidence: null },
              { text: " gaps", startMs: 2840, endMs: 3119, timestampMs: 2979, confidence: null, pageBreakAfter: true },
              { text: " start", startMs: 3164, endMs: 3432, timestampMs: 3298, confidence: null },
              { text: " shrinking.", startMs: 3506, endMs: 4221, timestampMs: 3863, confidence: null, pageBreakAfter: true },
              { text: " In", startMs: 4289, endMs: 4369, timestampMs: 4329, confidence: null, pageBreakAfter: true },
              { text: " May,", startMs: 4408, endMs: 4659, timestampMs: 4533, confidence: null },
              { text: " you", startMs: 4702, endMs: 4782, timestampMs: 4742, confidence: null, pageBreakAfter: true },
              { text: " can", startMs: 4816, endMs: 4934, timestampMs: 4875, confidence: null, pageBreakAfter: true },
              { text: " fit", startMs: 5003, endMs: 5112, timestampMs: 5057, confidence: null },
              { text: " a", startMs: 5138, endMs: 5218, timestampMs: 5178, confidence: null },
              { text: " coin", startMs: 5239, endMs: 5509, timestampMs: 5374, confidence: null, pageBreakAfter: true },
              { text: " in", startMs: 5546, endMs: 5626, timestampMs: 5586, confidence: null },
              { text: " them.", startMs: 5635, endMs: 5999, timestampMs: 5817, confidence: null },
              { text: " By", startMs: 6098, endMs: 6227, timestampMs: 6162, confidence: null, pageBreakAfter: true },
              { text: " July,", startMs: 6272, endMs: 6758, timestampMs: 6515, confidence: null },
              { text: " barely", startMs: 6887, endMs: 7168, timestampMs: 7027, confidence: null, pageBreakAfter: true },
              { text: " a", startMs: 7213, endMs: 7293, timestampMs: 7253, confidence: null, pageBreakAfter: true },
              { text: " sheet", startMs: 7345, endMs: 7512, timestampMs: 7428, confidence: null },
              { text: " of", startMs: 7536, endMs: 7616, timestampMs: 7576, confidence: null },
              { text: " paper.", startMs: 7639, endMs: 8257, timestampMs: 7948, confidence: null, pageBreakAfter: true },
              { text: " And", startMs: 8453, endMs: 8533, timestampMs: 8493, confidence: null },
              { text: " his", startMs: 8544, endMs: 8655, timestampMs: 8599, confidence: null },
              { text: " boss", startMs: 8722, endMs: 9018, timestampMs: 8870, confidence: null, pageBreakAfter: true },
              { text: " is", startMs: 9065, endMs: 9169, timestampMs: 9117, confidence: null },
              { text: " thrilled.", startMs: 9241, endMs: 10165, timestampMs: 9703, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 05B - Smug Boss" from={1460} durationInFrames={65}>
          <Audio
            name="Beat 05B - Boss Smug VO"
            src={staticFile("audio/story-railroad-vo/beat-05b-boss-smug.wav")}
            volume={1.0}
          />
          <RailroadCaptions
            name="Beat 05B - Boss Smug Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "See?", startMs: 148, endMs: 425, timestampMs: 286, confidence: null },
              { text: " Even", startMs: 570, endMs: 761, timestampMs: 665, confidence: null },
              { text: " your", startMs: 787, endMs: 870, timestampMs: 828, confidence: null, pageBreakAfter: true },
              { text: " gaps", startMs: 918, endMs: 1192, timestampMs: 1055, confidence: null },
              { text: " know", startMs: 1239, endMs: 1351, timestampMs: 1295, confidence: null },
              { text: " you", startMs: 1395, endMs: 1475, timestampMs: 1435, confidence: null, pageBreakAfter: true },
              { text: " were", startMs: 1494, endMs: 1574, timestampMs: 1534, confidence: null },
              { text: " wrong.", startMs: 1619, endMs: 1986, timestampMs: 1802, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>

        <Sequence name="Beat 06 - Snake Buckle Climax" from={1525} durationInFrames={532}>
          <Audio
            name="Beat 06 - Climax VO"
            src={staticFile("audio/story-railroad-vo/beat-06-climax.wav")}
            volume={0.98}
          />
          <RailroadCaptions
            name="Beat 06 - Climax Captions"
            width={900}
            combineTokensWithinMilliseconds={1600}
            style={{
              position: "absolute",
              bottom: 430,
              translate: "90px 0px",
            }}
            captions={[
              { text: "Meanwhile,", startMs: 105, endMs: 651, timestampMs: 378, confidence: null, pageBreakAfter: true },
              { text: " on the", startMs: 767, endMs: 908, timestampMs: 837, confidence: null },
              { text: " perfect", startMs: 955, endMs: 1277, timestampMs: 1116, confidence: null, pageBreakAfter: true },
              { text: " railroad,", startMs: 1322, endMs: 1815, timestampMs: 1568, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 1884, endMs: 1964, timestampMs: 1924, confidence: null },
              { text: " rails", startMs: 1991, endMs: 2271, timestampMs: 2131, confidence: null, pageBreakAfter: true },
              { text: " have", startMs: 2295, endMs: 2375, timestampMs: 2335, confidence: null },
              { text: " started", startMs: 2417, endMs: 2708, timestampMs: 2562, confidence: null },
              { text: " groaning", startMs: 2773, endMs: 3132, timestampMs: 2952, confidence: null, pageBreakAfter: true },
              { text: " in the", startMs: 3165, endMs: 3317, timestampMs: 3241, confidence: null },
              { text: " afternoon", startMs: 3374, endMs: 3860, timestampMs: 3617, confidence: null },
              { text: " sun,", startMs: 3930, endMs: 4376, timestampMs: 4153, confidence: null, pageBreakAfter: true },
              { text: " pushing", startMs: 4427, endMs: 4723, timestampMs: 4575, confidence: null },
              { text: " against", startMs: 4759, endMs: 5049, timestampMs: 4904, confidence: null },
              { text: " each", startMs: 5072, endMs: 5206, timestampMs: 5139, confidence: null, pageBreakAfter: true },
              { text: " other", startMs: 5232, endMs: 5434, timestampMs: 5333, confidence: null, pageBreakAfter: true },
              { text: " like", startMs: 5477, endMs: 5605, timestampMs: 5541, confidence: null },
              { text: " they", startMs: 5638, endMs: 5735, timestampMs: 5686, confidence: null, pageBreakAfter: true },
              { text: " want", startMs: 5781, endMs: 5923, timestampMs: 5852, confidence: null, pageBreakAfter: true },
              { text: " to", startMs: 5946, endMs: 6026, timestampMs: 5986, confidence: null },
              { text: " get", startMs: 6026, endMs: 6134, timestampMs: 6080, confidence: null, pageBreakAfter: true },
              { text: " out.", startMs: 6171, endMs: 6854, timestampMs: 6512, confidence: null, pageBreakAfter: true },
              { text: " On the", startMs: 6936, endMs: 7082, timestampMs: 7009, confidence: null },
              { text: " hottest", startMs: 7134, endMs: 7460, timestampMs: 7297, confidence: null, pageBreakAfter: true },
              { text: " day", startMs: 7488, endMs: 7650, timestampMs: 7569, confidence: null, pageBreakAfter: true },
              { text: " anyone", startMs: 7702, endMs: 8019, timestampMs: 7860, confidence: null },
              { text: " can", startMs: 8065, endMs: 8147, timestampMs: 8106, confidence: null, pageBreakAfter: true },
              { text: " remember,", startMs: 8187, endMs: 8688, timestampMs: 8437, confidence: null, pageBreakAfter: true },
              { text: " his", startMs: 8734, endMs: 8864, timestampMs: 8799, confidence: null },
              { text: " gaps", startMs: 8924, endMs: 9230, timestampMs: 9077, confidence: null, pageBreakAfter: true },
              { text: " finally", startMs: 9302, endMs: 9671, timestampMs: 9486, confidence: null },
              { text: " close,", startMs: 9741, endMs: 10227, timestampMs: 9984, confidence: null, pageBreakAfter: true },
              { text: " rail", startMs: 10298, endMs: 10577, timestampMs: 10437, confidence: null, pageBreakAfter: true },
              { text: " touching", startMs: 10624, endMs: 10959, timestampMs: 10791, confidence: null },
              { text: " rail.", startMs: 11005, endMs: 11638, timestampMs: 11321, confidence: null, pageBreakAfter: true },
              { text: " And", startMs: 11697, endMs: 11777, timestampMs: 11737, confidence: null, pageBreakAfter: true },
              { text: " halfway", startMs: 11814, endMs: 12119, timestampMs: 11966, confidence: null },
              { text: " across", startMs: 12153, endMs: 12428, timestampMs: 12290, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 12463, endMs: 12543, timestampMs: 12503, confidence: null, pageBreakAfter: true },
              { text: " canyon,", startMs: 12558, endMs: 13026, timestampMs: 12792, confidence: null, pageBreakAfter: true },
              { text: " the", startMs: 13118, endMs: 13198, timestampMs: 13158, confidence: null },
              { text: " perfect", startMs: 13217, endMs: 13552, timestampMs: 13384, confidence: null, pageBreakAfter: true },
              { text: " railroad", startMs: 13597, endMs: 13993, timestampMs: 13795, confidence: null, pageBreakAfter: true },
              { text: " kicks", startMs: 14055, endMs: 14244, timestampMs: 14149, confidence: null },
              { text: " sideways", startMs: 14313, endMs: 14803, timestampMs: 14558, confidence: null, pageBreakAfter: true },
              { text: " like", startMs: 14830, endMs: 14950, timestampMs: 14890, confidence: null },
              { text: " a", startMs: 14974, endMs: 15054, timestampMs: 15014, confidence: null },
              { text: " snake", startMs: 15079, endMs: 15422, timestampMs: 15250, confidence: null, pageBreakAfter: true },
              { text: " right", startMs: 15519, endMs: 15739, timestampMs: 15629, confidence: null },
              { text: " as", startMs: 15785, endMs: 15865, timestampMs: 15825, confidence: null },
              { text: " a", startMs: 15881, endMs: 15961, timestampMs: 15921, confidence: null, pageBreakAfter: true },
              { text: " train", startMs: 15965, endMs: 16221, timestampMs: 16093, confidence: null, pageBreakAfter: true },
              { text: " rolls", startMs: 16267, endMs: 16512, timestampMs: 16389, confidence: null },
              { text: " onto", startMs: 16559, endMs: 16803, timestampMs: 16681, confidence: null, pageBreakAfter: true },
              { text: " it!", startMs: 16851, endMs: 17289, timestampMs: 17070, confidence: null, pageBreakAfter: true },
            ]}
          />
        </Sequence>
      </Track>

      <Track name="BGM">
        <RailroadBGM />
      </Track>

      <Track name="SFX">
        <Audio
          name="Hacksaw Rail Cut"
          src={staticFile("sfx/rail-saw.wav")}
          from={4}
          volume={0.44}
        />
        <Audio
          name="Steam Train Pass"
          src={staticFile("sfx/rail-whistle.wav")}
          from={48}
          volume={0.56}
        />
        <Audio
          name="Boss Purple Steam Kettle"
          src={staticFile("sfx/rail-steam-angry.wav")}
          from={574}
          volume={0.52}
        />
        <Audio
          name="Clickety-Clack Track"
          src={staticFile("sfx/rail-clack.wav")}
          from={938}
          volume={0.6}
        />
        <Audio
          name="Hot Rail Groan"
          src={staticFile("sfx/rail-creak.wav")}
          from={1595}
          volume={0.5}
        />
        <Audio
          name="Snake Buckle Fireball Crash"
          src={staticFile("sfx/rail-explode.wav")}
          from={2014}
          volume={0.82}
        />
      </Track>
    </AbsoluteFill>
  );
};

export const PerfectRailroadCover: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#0EA5E9" }}>
      <RailroadDiorama3DCanvas overrideFrame={2042} />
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
            fontSize: 68,
            fontWeight: 700,
            lineHeight: 1.08,
            textAlign: "center",
            color: "#FFFFFF",
            WebkitTextStroke: "14px #0F172A",
            paintOrder: "stroke fill",
            filter: "drop-shadow(0px 8px 14px rgba(0, 0, 0, 0.52))",
          }}
        >
          WHY <span style={{ color: "#FACC15" }}>PERFECT RAILROADS</span>{" "}
          DON&apos;T WORK
        </div>
      </div>
    </AbsoluteFill>
  );
};
