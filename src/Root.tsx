import { Composition, Folder, Still } from "remotion";
import { BulletExplainer, BulletExplainerCover } from "./BulletExplainer";
import { InstagramReel } from "./InstagramReel";
import { ReelCover } from "./scenes/ReelCover";
import { Scene01Hook } from "./scenes/Scene01Hook";
import { Scene02VisualRule } from "./scenes/Scene02VisualRule";
import { Scene03PacingBeat } from "./scenes/Scene03PacingBeat";
import { Scene04PayoffCTA } from "./scenes/Scene04PayoffCTA";
import {
  BroughtonBridgeCover,
  BroughtonBridgeStory,
} from "./story/BroughtonBridgeStory";
import {
  PerfectRailroadCover,
  PerfectRailroadStory,
} from "./railroad/PerfectRailroadStory";
import {
  AutoStoryCover,
  AutoStoryVideo,
} from "./auto/AutoStoryVideo";
import {
  calculateAutoStoryMetadata,
  DEFAULT_AUTO_STORY_PROPS,
} from "./auto/types";
import {
  PerfectRailroadHinglishCover,
  PerfectRailroadHinglishStory,
} from "./railroad/PerfectRailroadHinglishStory";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="PerfectRailroadHinglishStory"
        component={PerfectRailroadHinglishStory}
        durationInFrames={2676}
        fps={30}
        width={1080}
        height={1920}
      />

      <Still
        id="PerfectRailroadHinglishCover"
        component={PerfectRailroadHinglishCover}
        width={1080}
        height={1920}
      />

      <Composition
        id="PerfectRailroadStory"
        component={PerfectRailroadStory}
        durationInFrames={2057}
        fps={30}
        width={1080}
        height={1920}
      />

      <Still
        id="PerfectRailroadCover"
        component={PerfectRailroadCover}
        width={1080}
        height={1920}
      />

      <Composition
        id="BroughtonBridgeStory"
        component={BroughtonBridgeStory}
        durationInFrames={1517}
        fps={30}
        width={1080}
        height={1920}
      />

      <Still
        id="BroughtonBridgeCover"
        component={BroughtonBridgeCover}
        width={1080}
        height={1920}
      />

      <Composition
        id="BulletSliceExplainer3D"
        component={BulletExplainer}
        durationInFrames={600}
        fps={30}
        width={1080}
        height={1920}
      />

      <Still
        id="BulletExplainerCover"
        component={BulletExplainerCover}
        width={1080}
        height={1920}
      />

      <Composition
        id="InstagramReel20s"
        component={InstagramReel}
        durationInFrames={600}
        fps={30}
        width={1080}
        height={1920}
      />

      <Still
        id="ReelCover"
        component={ReelCover}
        width={1080}
        height={1920}
        defaultProps={{
          title: "3 RULES FOR VIRAL REELS",
          subtitle: "Hook. Rhythm. Every frame earns its place.",
        }}
      />

      <Folder name="AutomationTemplates">
        <Composition
          id="AutoStoryVideo"
          component={AutoStoryVideo}
          durationInFrames={DEFAULT_AUTO_STORY_PROPS.totalFrames}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={DEFAULT_AUTO_STORY_PROPS}
          calculateMetadata={calculateAutoStoryMetadata}
        />
        <Still
          id="AutoStoryCover"
          component={AutoStoryCover}
          width={1080}
          height={1920}
          defaultProps={DEFAULT_AUTO_STORY_PROPS}
        />
      </Folder>

      <Folder name="ReelScenes">
        <Composition
          id="Scene01Hook"
          component={Scene01Hook}
          durationInFrames={105}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{
            badgeText: "CREATOR PLAYBOOK // 0:20",
            line1: "STOP LOSING",
            line2: "VIEWERS IN",
            circleWord: "3 SECONDS",
            statValue: "74%",
            statLabel: "scroll past before frame 90 without a hook",
            captionText: "Most viewers swipe away before second three.",
            accentColor: "#FFB800",
            style: {
              backgroundColor: "#080A12",
            },
          }}
        />
        <Composition
          id="Scene02VisualRule"
          component={Scene02VisualRule}
          durationInFrames={165}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{
            badgeText: "RULE 01 // VISUAL HOOK",
            line1: "LEAD WITH",
            highlightWord: "PURE MOTION",
            checklist1: "Close-up focal anchor in frame 1",
            checklist2: "0.3–0.5s decisive text entrances",
            checklist3: "Zero empty intros or dead air",
            captionText: "Open with movement or contrast in frame one.",
            accentColor: "#38BDF8",
            style: {
              backgroundColor: "#0B1020",
            },
          }}
        />
        <Composition
          id="Scene03PacingBeat"
          component={Scene03PacingBeat}
          durationInFrames={180}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{
            badgeText: "RULE 02 // RHYTHM & AUDIO",
            line1: "CUT ON",
            underlineWord: "THE DOWNBEAT",
            pill1: "Sync cuts to strong beats",
            pill2: "Keep captions in safe zones",
            pill3: "1 subtle SFX > noisy clutter",
            captionText: "Lock cuts to downbeats and keep text snappy.",
            accentColor: "#A3FF12",
            audioOffsetFrames: 240,
            style: {
              backgroundColor: "#110D1D",
            },
          }}
        />
        <Composition
          id="Scene04PayoffCTA"
          component={Scene04PayoffCTA}
          durationInFrames={195}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{
            badgeText: "RULE 03 // PAYOFF + CTA",
            line1: "EVERY FRAME",
            line2: "MUST EARN",
            highlightWord: "ITS PLACE",
            ctaLabel: "SAVE THIS REEL TEMPLATE",
            handleText: "@REMOTION.STUDIO • 1080×1920 • 30FPS",
            captionText: "Save this template and build your next Reel.",
            accentColor: "#A3FF12",
            style: {
              backgroundColor: "#081312",
            },
          }}
        />
      </Folder>
    </>
  );
};
