import { Audio } from "@remotion/media";
import { TransitionSeries, springTiming } from "@remotion/transitions";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import {
  AbsoluteFill,
  Track,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ReelProgressBar } from "./components/ReelPrimitives";
import { Scene01Hook } from "./scenes/Scene01Hook";
import { Scene02VisualRule } from "./scenes/Scene02VisualRule";
import { Scene03PacingBeat } from "./scenes/Scene03PacingBeat";
import { Scene04PayoffCTA } from "./scenes/Scene04PayoffCTA";

const ReelBGM: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  return (
    <Audio
      name="120 BPM Beat"
      src={staticFile("audio/bgm-120bpm.wav")}
      volume={interpolate(
        frame,
        [0, 0.5 * fps, durationInFrames - fps, durationInFrames],
        [0.2, 0.62, 0.62, 0],
        {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }
      )}
    />
  );
};

export const InstagramReel: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#080A12" }}>
      <TransitionSeries name="Reel Scenes">
        <TransitionSeries.Sequence name="01 Hook" durationInFrames={105}>
          <Scene01Hook
            name="Hook scene"
            badgeText="CREATOR PLAYBOOK // 0:20"
            line1="STOP LOSING"
            line2="VIEWERS IN"
            circleWord="3 SECONDS"
            statValue="74%"
            statLabel="scroll past before frame 90 without a hook"
            captionText="Most viewers swipe away before second three."
            accentColor="#FFB800"
            style={{ backgroundColor: "#080A12" }}
          />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={slide({ direction: "from-bottom" })}
          timing={springTiming({ config: { damping: 200 }, durationInFrames: 15 })}
        />

        <TransitionSeries.Sequence name="02 Visual Hook" durationInFrames={165}>
          <Scene02VisualRule
            name="Visual hook scene"
            badgeText="RULE 01 // VISUAL HOOK"
            line1="LEAD WITH"
            highlightWord="PURE MOTION"
            checklist1="Close-up focal anchor in frame 1"
            checklist2="0.3–0.5s decisive text entrances"
            checklist3="Zero empty intros or dead air"
            captionText="Open with movement or contrast in frame one."
            accentColor="#38BDF8"
            style={{ backgroundColor: "#0B1020" }}
          />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={wipe({ direction: "from-left" })}
          timing={springTiming({ config: { damping: 200 }, durationInFrames: 15 })}
        />

        <TransitionSeries.Sequence name="03 Pacing & Beat" durationInFrames={180}>
          <Scene03PacingBeat
            name="Pacing & audio scene"
            badgeText="RULE 02 // RHYTHM & AUDIO"
            line1="CUT ON"
            underlineWord="THE DOWNBEAT"
            pill1="Sync cuts to strong beats"
            pill2="Keep captions in safe zones"
            pill3="1 subtle SFX > noisy clutter"
            captionText="Lock cuts to downbeats and keep text snappy."
            accentColor="#A3FF12"
            audioOffsetFrames={240}
            style={{ backgroundColor: "#110D1D" }}
          />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={slide({ direction: "from-right" })}
          timing={springTiming({ config: { damping: 200 }, durationInFrames: 15 })}
        />

        <TransitionSeries.Sequence name="04 Payoff + CTA" durationInFrames={195}>
          <Scene04PayoffCTA
            name="Payoff & CTA scene"
            badgeText="RULE 03 // PAYOFF + CTA"
            line1="EVERY FRAME"
            line2="MUST EARN"
            highlightWord="ITS PLACE"
            ctaLabel="SAVE THIS REEL TEMPLATE"
            handleText="@REMOTION.STUDIO • 1080×1920 • 30FPS"
            captionText="Save this template and build your next Reel."
            accentColor="#A3FF12"
            style={{ backgroundColor: "#081312" }}
          />
        </TransitionSeries.Sequence>
      </TransitionSeries>

      <ReelProgressBar />

      <Track name="BGM">
        <ReelBGM />
      </Track>

      <Track name="SFX">
        <Audio
          name="Opening whoosh"
          src={staticFile("sfx/whoosh.wav")}
          volume={0.5}
        />
        <Audio
          name="Transition 1 whoosh"
          src={staticFile("sfx/whoosh.wav")}
          from={86}
          volume={0.46}
        />
        <Audio
          name="Viewfinder shutter"
          src={staticFile("sfx/shutter-modern.wav")}
          from={124}
          volume={0.6}
        />
        <Audio
          name="Wipe switch"
          src={staticFile("sfx/switch.wav")}
          from={236}
          volume={0.5}
        />
        <Audio
          name="Beat pill pop"
          src={staticFile("sfx/switch.wav")}
          from={315}
          volume={0.42}
        />
        <Audio
          name="Transition 3 whoosh"
          src={staticFile("sfx/whoosh.wav")}
          from={401}
          volume={0.5}
        />
        <Audio
          name="CTA save ding"
          src={staticFile("sfx/ding.wav")}
          from={495}
          volume={0.5}
        />
      </Track>
    </AbsoluteFill>
  );
};
