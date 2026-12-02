# 3-Channel Daily Reels & Shorts Automation Runbook

## Channels Covered
1. **`curiosity-en`** (**ThrillQuestX Shorts**) — Curiosity Shorts & Reels in English (`history`, `science`, `engineering`, `technology`, `sports`)
2. **`curiosity-hi`** (**ThrillQuestx Hindi** / `@ThrillQuestxHindi`) — Curiosity Shorts & Reels in Hinglish
3. **`mythology-hi`** (**Trinetra Tales** / `@TrinetraTales-x8g`) — Ramayana, Mahabharata & Vedas wisdom stories
4. **`whatif-verse`** (**WhatIf Verse** / `@thewhatifverse`) — 2D vector animation thought experiments, cosmic & physics paradoxes (driven by `what-if-animation` skill + Remotion SVG engine)
5. **`draw-the-concept`** (**Draw The Concept** / `@drawtheconcept`) — Hand-drawn whiteboard explainers, mental models, psychology, and physical mechanics (driven by `srt-whiteboard-animation` skill)

---

## Key Upgrades Included
- **Twice-Daily Slots (`9:00 AM` & `6:00 PM` IST)**: Morning (`--slot morning`) and Evening (`--slot evening`) runs write isolated manifests (`automation/episodes/YYYY-MM-DD/<slot>/`) and bundles (`out/daily/YYYY-MM-DD/<slot>/`).
- **Centralized Standing Editorial Rules (`automation/config/editorial_rules.json`)**: Permanently bans `shankh.wav`/conch SFX (`whoosh.wav`, `ding.wav`, `bow-twang.wav`, `boom.wav` only), bans `"Ruko"`/`"Wait"` Hinglish hooks (requiring `"Kya aapko pata hai..."`), enforces a closing viewer question followed by `"Comment below!"` (EN) or `"Comment kijiye!"` / `"Comment kijye!"` (Hinglish), bans modern anachronisms inside `Ramayana`/`Mahabharata`, blocks unmodeled physical subjects (such as airplanes or cars without 3D models in `AutoProps3D.tsx`), and validates `5–9` beats (`45–60s` target, `<=80s`).
- **High-Stakes Curiosity & Hook Optimization**: Eliminates dry textbook/academic trivia (e.g. flat step-by-step crane assembly, atomic lattices) on the curiosity track (`curiosity-en` & `curiosity-hi` / `fueldreams12`). Mandates framing real principles through 4 High-Stakes Pillars (extreme danger/catastrophes averted, mind-bending reality paradoxes, underdog genius breakthroughs, or hidden deceptions) with aggressive 2-second hook magnetism and conversational, emotionally gripping Hinglish.
- **Hash-Locked 2-Pass Adversarial Script Critic (`llm_review.py script --submit-critique`)**: Disables blind `--approve`; forces Draft v1 -> Round 1 Adversarial Critique (`decision: "revise"`, `>=2` concrete issues) -> Draft v2 edit (verified via canonical SHA-256 change) -> Round 2 Critique (`decision: "approve"`) before `build_episode.py` can render. Lightweight `flash`/`flash_lite` critic models are blocked.
- **Hash-Locked Visual QA Frame Inspector (`llm_review.py frames --submit-critique` + `--require-review`)**: Extracts per-beat mid/late keyframes via `ffmpeg` for inspection across all 3 channels and binds `.visual-review.json` to exact `mp4Sha256`, `propsSha256`, `episodeSha256`, per-beat observed objects, cover verification, and zero banned SFX before `publish_social.py --require-review` will upload (always locking YouTube `selfDeclaredMadeForKids: false`).
- **Automatic Post-Upload Recycle Bin Cleanup (`publish_social.py`)**: Enabled by default once YouTube, Instagram, and Facebook all succeed (`--no-cleanup` opts out for debugging). Moves every uploaded `.mp4` video and all its supporting files (`-cover.png`, `.props.json`, `frames/`, `.visual-session.json`, and generated `public/auto-audio/...` WAVs) to the **Windows Recycle Bin** (`cleanupMode: "recycle_bin"`) for manual review and cleanup while retaining lightweight JSON upload reports.
- **Strict Process Lock & Deduplication Ledger (`publish.lock` & `publish-history.json`)**: Enforces atomic single-process execution via `automation/state/publish.lock` and permanent historical tracking in `automation/state/publish-history.json` so that concurrent background commands or retry attempts can never publish duplicate videos to Instagram, Facebook, or YouTube.
- **Snappy VO pacing (`tighten_internal_pauses`)**: `scripts/automation/audio_gen.py` automatically detects interior pauses `> 175ms` inside multi-sentence Edge TTS cues and tightens them cleanly down to `120ms` while keeping word-level captions and 30fps lip-sync envelopes locked.
- **Broadcast warmth DSP (`apply_podcast_warmth`)**: Smooth 75 Hz rumble filter, 150 Hz body lift, glare/de-esser attenuation (`2.95 kHz` & `5.3 kHz`), 5.8 kHz velvety rolloff, and optical leveling.
- **Enhanced Script-Driven Vector Animation Engine (`WhatIfAnimationCanvas.tsx` & `EnhancedCharacterSvg.tsx`)**: The primary/default visual engine across all channels (`visualEngine: "whatif"`, `characterModel: "enhanced"`). Renders detailed, stylized 100% vector SVG characters (sculpted anatomy, era-specific clothing and armor, hairstyles, Tilak, jewelry, mustaches, and audio-synchronized lip-sync flaps), script-driven dynamic backgrounds (e.g. Colorado Springs midnight sky with 142ft mast and lightning discharges for science; Kurukshetra low sun, chariot, rotating celestial Chakravyuha, and yagna altar for epics), and prominent focal objects (Tesla coils, glowing wireless bulbs, golden Kavach, bows, Kamandalu). 3D diorama canvas (`AutoDiorama3DCanvas.tsx`) remains available via `"visualEngine": "3d"`.

---

## Adding Your API Secrets Later (`.env`)
Copy `.env.example` to `.env` in the workspace root (`c:\Files\Python automation\Videos\.env`):

1. **YouTube Data API v3 (`100` uploads/day default quota)**
   - Create one OAuth 2.0 Desktop Client in Google Cloud Console (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`).
   - Run the interactive OAuth helper once per channel and select the matching YouTube channel in your browser (it verifies channel title & saves the refresh token to `.env` automatically):
     ```powershell
     python scripts/automation/yt_auth.py --channel curiosity-en
     python scripts/automation/yt_auth.py --channel curiosity-hi
     python scripts/automation/yt_auth.py --channel mythology-hi
     ```
2. **Facebook Page Reels & Instagram Reels (`ngrok` enabled)**
   - Run the interactive Meta discovery helper (typing hidden) to save your token and auto-map `FB_PAGE_ID_*`, dedicated `FB_PAGE_TOKEN_*`, and `IG_USER_ID_*` into `.env`. Pass `--channel all` if one User token is granted access to all 3 Pages & IG accounts, or bind individually:
     ```powershell
     python scripts/automation/meta_discover.py --channel all
     ```
   - `publish_social.py` and `publish_mpt.py` upload Instagram Reels directly via Meta's native `rupload.facebook.com/ig-api-upload` binary protocol as the **PRIMARY mode** (`IG_UPLOAD_MODE=resumable`), consuming 0 MB of ngrok bandwidth. If Meta direct upload encounters an error after retries, the automation automatically stops and switches to local RangeHTTP + ngrok HTTPS tunnel fallback (`IG_RESUMABLE_FALLBACK_NGROK=true`) with multi-account auth token pool failover (`NGROK_AUTHTOKENS`), ensuring 100% upload reliability without bandwidth blocks.

---

## Useful CLI Commands
- **Daily 1-Video Automated Routine (7:00 PM IST Alternating Dispatcher)**:
  ```powershell
  # Test dry-run:
  python scripts/automation/daily_auto_upload.py --dry-run
  # Run live production & upload:
  python scripts/automation/daily_auto_upload.py
  # Setup Windows Task Scheduler (runs natively at 19:00 IST every day):
  powershell -ExecutionPolicy Bypass -File scripts/automation/setup_daily_task.ps1
  ```
- Run Unified Production Pipeline for a specific channel:
  ```powershell
  python scripts/automation/pipeline.py --channel whatif-verse --dry-run
  python scripts/automation/pipeline.py --channel draw-the-concept --dry-run
  ```
- Run Unified Production Pipeline for all channels on morning/evening slots:
  ```powershell
  python scripts/automation/pipeline.py --all --slot morning
  python scripts/automation/pipeline.py --all --slot evening
  ```
- Check credential readiness across all channels without printing secret values:
  ```powershell
  python scripts/automation/publish_social.py --check-credentials
  ```
- Validate & inspect example episode manifests without rendering video:
  ```powershell
  python scripts/automation/validate_episode.py automation/examples/sample-curiosity-episode.json
  python scripts/automation/build_episode.py --episode automation/examples/sample-curiosity-episode.json --dry-run
  ```
- Inspect upload credentials & formatted titles/hashtags cleanly:
  ```powershell
  python scripts/automation/publish_social.py --bundle out/daily/YYYY-MM-DD/curiosity-en-....publish.json --dry-run
  ```
