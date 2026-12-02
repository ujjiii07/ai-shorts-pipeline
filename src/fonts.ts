import { loadFont as loadDisplayFont } from "@remotion/google-fonts/SpaceGrotesk";
import { loadFont as loadBodyFont } from "@remotion/google-fonts/Inter";
import { loadFont as loadMonoFont } from "@remotion/google-fonts/JetBrainsMono";

const display = loadDisplayFont("normal", {
  weights: ["500", "700"],
  subsets: ["latin"],
});

const body = loadBodyFont("normal", {
  weights: ["400", "600", "700"],
  subsets: ["latin"],
});

const mono = loadMonoFont("normal", {
  weights: ["500", "700"],
  subsets: ["latin"],
});

export const DISPLAY_FONT = display.fontFamily;
export const BODY_FONT = body.fontFamily;
export const MONO_FONT = mono.fontFamily;
