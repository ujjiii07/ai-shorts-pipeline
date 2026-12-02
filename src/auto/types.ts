import type { Caption } from "@remotion/captions";
import type { CalculateMetadataFunction } from "remotion";

export type AutoChannelTheme = "curiosity" | "mythology";

export type AutoEnvironmentType =
  | "canyon_gorge"
  | "workshop_lab"
  | "science_lab"
  | "colorado_springs"
  | "city_skyline"
  | "stadium_arena"
  | "space_cosmos"
  | "ocean_coast"
  | "harbor_port"
  | "shipyard_dock"
  | "railroad_tracks"
  | "factory_industrial"
  | "aviation_runway"
  | "airport_hangar"
  | "arctic_tundra"
  | "desert_dunes"
  | "underground_mine"
  | "medical_clinic"
  | "control_room"
  | "deep_ocean_abyss"
  | "royal_hall"
  | "myth_palace"
  | "myth_forest"
  | "myth_battlefield";

export type AutoSkyMood =
  | "daylight"
  | "sunset"
  | "dusk_crimson"
  | "night_cosmos"
  | "golden_divine"
  | "storm";

export type AutoCameraPreset =
  | "wide_establishing"
  | "track_push_in"
  | "low_hero"
  | "two_shot_dialogue"
  | "close_detail"
  | "overhead_reveal"
  | "dramatic_orbit";

export type AutoCharacterRole =
  | "narrator"
  | "engineer"
  | "boss"
  | "scientist"
  | "athlete"
  | "explorer"
  | "royal_king"
  | "naval_captain"
  | "warrior_prince"
  | "divine_guide"
  | "vanara_hero"
  | "sage"
  | "demon_king";

export type AutoCharacterMood =
  | "neutral"
  | "excited"
  | "smirk"
  | "angry"
  | "rage"
  | "worried"
  | "determined"
  | "serene";

export type AutoCharacterProp =
  | "none"
  | "saw"
  | "cane"
  | "flask"
  | "scroll"
  | "tablet"
  | "trophy"
  | "bow"
  | "flute"
  | "gada"
  | "trident"
  | "crown"
  | "telescope"
  | "hammer"
  | "cannonball";

export type AutoPropKind =
  | "arch_bridge"
  | "steam_locomotive"
  | "steel_truss_crane"
  | "gear_system"
  | "rocket"
  | "atom_model"
  | "tesla_coil"
  | "stadium_goal"
  | "sports_ball"
  | "divine_chakra"
  | "divine_bow_Stand"
  | "palace_throne"
  | "chariot"
  | "explosion_cloud"
  | "comparison_gauge"
  | "monument_pillar"
  | "earth_globe"
  | "warship_galleon"
  | "modern_ship"
  | "balance_scale"
  | "story_banner"
  | "cannon_battery"
  | "planted_foot_aura"
  | "yagna_fire_altar"
  | "copper_kalash"
  | "vedic_manuscript";

export type AutoBeatCharacter = {
  readonly id: string;
  readonly role: AutoCharacterRole;
  readonly mood: AutoCharacterMood;
  readonly prop?: AutoCharacterProp;
  readonly x: number;
  readonly y?: number;
  readonly z: number;
  readonly facing?: 1 | -1;
  readonly scale?: number;
  readonly speaking?: boolean;
  readonly motion?: "idle" | "walk" | "hop" | "float";
};

export type AutoBeatProp = {
  readonly kind: AutoPropKind;
  readonly x?: number;
  readonly y?: number;
  readonly z?: number;
  readonly scale?: number;
  readonly rotYDeg?: number;
  readonly action?:
    | "static"
    | "drive_across"
    | "spin"
    | "launch"
    | "pulse"
    | "shake"
    | "explode"
    | "flex_gap"
    | "sail"
    | "tilt_test"
    | "rock"
    | "sink"
    | "submerged"
    | "tip_over";
  readonly accentColor?: string;
  readonly label?: string;
  readonly subLabel?: string;
};

export type AutoBeatSpec = {
  readonly id: string;
  readonly environment: AutoEnvironmentType;
  readonly skyMood: AutoSkyMood;
  readonly camera: AutoCameraPreset;
  readonly backgroundImage?: string;
  readonly headlineBadge?: string;
  readonly actionLabel?: string;
  readonly characters: AutoBeatCharacter[];
  readonly props: AutoBeatProp[];
  readonly flashAtProgress?: number;
  readonly shakeAmount?: number;
};

export type RenderedBeatAudio = {
  readonly id: string;
  readonly fromFrame: number;
  readonly durationInFrames: number;
  readonly audioFile: string;
  readonly captions: Caption[];
  readonly mouthEnvelope: number[];
};

export type AutoSfxCue = {
  readonly file: string;
  readonly fromFrame: number;
  readonly volume: number;
  readonly name?: string;
};

export type AutoStoryProps = {
  readonly episodeId: string;
  readonly topicTitle?: string;
  readonly visualEngine?: "3d" | "whatif";
  readonly characterModel?: "stick" | "enhanced";
  readonly theme: AutoChannelTheme;
  readonly language: "en" | "hinglish";
  readonly coverHeadline: string;
  readonly coverHighlightWords: string[];
  readonly coverFrame: number;
  readonly fps: number;
  readonly totalFrames: number;
  readonly bgmFile: string;
  readonly bgmVolume: number;
  readonly climaxStartFrame: number;
  readonly beats: AutoBeatSpec[];
  readonly audioBeats: RenderedBeatAudio[];
  readonly sfxCues: AutoSfxCue[];
};

export const DEFAULT_AUTO_STORY_PROPS: AutoStoryProps = {
  episodeId: "template-canyon-preview",
  topicTitle: "Why Canyon Bridges Need Expansion Joints",
  visualEngine: "whatif",
  characterModel: "enhanced",
  theme: "curiosity",
  language: "en",
  coverHeadline: "WHY CANYON BRIDGES NEED EXPANSION JOINTS",
  coverHighlightWords: ["CANYON", "EXPANSION"],
  coverFrame: 42,
  fps: 30,
  totalFrames: 180,
  bgmFile: "audio/railroad-bgm.wav",
  bgmVolume: 0.14,
  climaxStartFrame: 120,
  beats: [
    {
      id: "beat-01-preview",
      environment: "canyon_gorge",
      skyMood: "daylight",
      camera: "wide_establishing",
      headlineBadge: "ENGINEERING SECRET",
      characters: [
        {
          id: "eng",
          role: "engineer",
          mood: "excited",
          prop: "scroll",
          x: -1.15,
          y: 0,
          z: 3.1,
          facing: 1,
          speaking: true,
          motion: "idle",
        },
        {
          id: "boss",
          role: "boss",
          mood: "worried",
          prop: "cane",
          x: 1.15,
          y: 0,
          z: 3.2,
          facing: -1,
          speaking: false,
          motion: "idle",
        },
      ],
      props: [
        { kind: "arch_bridge", x: 0, y: 0, z: -3.5, action: "static" },
        { kind: "steel_truss_crane", x: 0, y: 0, z: -2.2, action: "pulse" },
      ],
    },
  ],
  audioBeats: [],
  sfxCues: [],
};

export const calculateAutoStoryMetadata: CalculateMetadataFunction<
  AutoStoryProps
> = async ({ props }) => {
  const safeFrames = Math.max(60, Math.round(props.totalFrames || 180));
  return {
    durationInFrames: safeFrames,
    fps: props.fps || 30,
    width: 1080,
    height: 1920,
  };
};
