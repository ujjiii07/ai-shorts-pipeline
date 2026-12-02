# Daily WhatIf Verse & Draw The Concept Production Playbook

Every day at **7:00 PM IST**, produce and publish **2 brand-new, unique 9:16 vertical Reels/Shorts** (one for **WhatIf Verse**, one for **Draw The Concept**) from workspace `c:\Files\Python automation\Videos`.

## Strict Non-Negotiable Standing Rules
1. **ZERO Duplicate or Recycled Videos**: NEVER reuse `earth-rings`, `feynman-technique`, `no-gravity`, `abhimanyu`, or any topic already in `automation/state/topic-history.json` or `automation/state/publish-history.json`. Every single run MUST invent a fresh topic, fresh script, fresh audio, and fresh visuals.
2. **Native 9:16 Vertical (1080 × 1920) From Frame 0**: Both Remotion (`what-if-animation/studio`) and Whiteboard (`render_whiteboard.py`) render natively at `1080 × 1920`. Every visual element, title card, schematic, and sketch region MUST stay inside mobile safe zones (`x: 60..1020`, `y: 180..1580`). No letterbox, no pillarbox, no blurred bars.
3. **Zero Spurious Sounds**: NEVER use `cat_yowl`, `cat_chirp`, `meow`, `laugh`, `buzzer`, `cookie_crunch`, `shankh`, or `conch`. Use only clean atmospheric/cinematic SFX via `prep_whatif_audio.py`.
4. **Mandatory Dual Critic Gates (NO `flash` / `flash_lite` models)**:
   - **Screenplay & Audio Director Critic** (2-pass hash-locked: Round 1 `revise` with >=2 concrete fixes -> edit manifest -> Round 2 `approve` with score >=8).
   - **Visual Frame QA Critic** (reads all 6 extracted MP4 PNG frames via `read_file` and verifies script-to-visual alignment, native 9:16 framing, legibility, and zero clipping).
   - Never pass `Model: "flash"` or `"flash_lite"` to critic subagents (omit `Model` or use `"pro"`).
5. **Account Identity Safety**: NEVER modify `.env` to point `whatif-verse` at `thrillquestx`. `publish_social.py` strictly enforces live Instagram username matching (`what_if_verses`) and publishes only to platforms configured in `automation/config/channels.json`. Never run `publish_social.py` in parallel.

---

## Step-by-Step Daily Execution

### Phase 0: Date & Topic Discovery
1. Determine today's date `<YYYY-MM-DD>` in `Asia/Kolkata` and use `--slot evening`.
2. Read `automation/config/channels.json`, `automation/config/editorial_rules_whatif.json`, and `automation/config/editorial_rules_whiteboard.json`.
3. Run:
   - `python scripts/automation/topic_ledger.py next`
   - `python scripts/automation/topic_ledger.py recent`
4. Pick:
   - **1 fresh WhatIf topic** matching the recommended `whatif` category (high-stakes sci-fi / physics / biology / earth paradox with at least one concrete scientific number/formula).
   - **1 fresh Draw The Concept topic** matching the recommended `concept` category (actionable mental model, cognitive bias, learning framework, or systems principle with 4 concrete drawable physical metaphors).
5. Verify BOTH are unique:
   - `python scripts/automation/topic_ledger.py check --title "<whatif title>" --slug "<whatif-slug>"`
   - `python scripts/automation/topic_ledger.py check --title "<concept title>" --slug "<concept-slug>"`

---

### Phase 1: Channel 1 — WhatIf Verse (`whatif-verse`)
1. **Draft v1 Manifest**: Write `automation/episodes/<YYYY-MM-DD>/evening/whatif-<slug>.manifest.json` with:
   - `channelId: "whatif-verse"`, `engine: "whatif"`, `track: "whatif"`, `category`, `slug`, `title`, `voice: "en-US-ChristopherNeural"`, `rate: "+6%"`, `fullScript` (85–130 words, 7-beat escalation, real empirical physics/math metric, closing engagement question + `"Comment below!"`), `beats` (6–8 objects with `id`, `spoken`, `visualDescription`, `sfx`), `sfxPlan`, and `hashtags`.
2. **2-Pass Hash-Locked Script & Audio Critic**:
   - Run `python scripts/automation/whatif_concept_review.py script --manifest <manifest>` to generate the session packet & SHA-256.
   - Invoke a `whatif-screenplay-director` subagent (omit `Model` or use `pro`) -> Round 1 critique (`decision: "revise"`, >=2 concrete `issuesFound`) -> save JSON -> submit via `--submit-critique`.
   - Edit `<manifest>` into Draft v2 applying all Round 1 improvements.
   - Re-run `whatif_concept_review.py script --manifest <manifest>` -> invoke critic for Round 2 (`decision: "approve"`, score >=8, `soundDesignApproved: true`, `bannedSoundsDetected: []`) -> submit via `--submit-critique`.
3. **Synthesize Fresh Audio & Word Timings**:
   - Run `python scripts/automation/prep_whatif_audio.py --manifest <manifest>`.
   - Note the returned `beatTimings` (`f:<frame>` cues), `durationSec`, and `totalFrames`.
4. **Author Custom Native 9:16 Remotion Episode**:
   - Create `what-if-animation/studio/src/episodes/<slug>/episode.json` using the exact `f:<frame>` cut cues from `prep_whatif_audio.py`.
   - Create `what-if-animation/studio/src/episodes/<slug>/shots.tsx` with custom React/SVG scenes (`S1`..`SN`) specifically illustrating EVERY beat of the new script in native 1080×1920 vertical framing (`camT(cx, cy, s)` centered at `(540, 960)`, title card at `x=540, y=420`, schematic vertically stacked at `x=960`, all tags/chips within `[60..1020] x [180..1580]`).
   - Create `what-if-animation/studio/src/episodes/<slug>/index.tsx` exporting the camelCase episode definition (`defineEpisode('<PascalId>', ...)`), and register it in `what-if-animation/studio/src/episodes/index.ts`.
   - Run `cd "what-if-animation\studio"; npx tsc --noEmit` to verify zero TypeScript errors.
5. **Render Native 9:16 Video**:
   - Run `python scripts/automation/pipeline.py --channel whatif-verse --manifest <manifest> --slot evening --date <YYYY-MM-DD> --skip-publish`.
6. **Hash-Locked Visual Frame QA Critic**:
   - Run `python scripts/automation/whatif_concept_review.py frames --mp4 <rendered_mp4> --manifest <manifest>`.
   - Invoke a `whatif-visual-critic` subagent (omit `Model` or use `pro`) to read ALL 6 extracted PNG frames with `read_file` and verify that the visuals match the script beats, have zero clipping/overlaps, and fill 9:16 cleanly.
   - If `decision == "revise"`, fix `shots.tsx`, re-render, and re-verify!
   - Submit approved visual critique via `--submit-critique`.
7. **Publish & Record**:
   - Run `python scripts/automation/publish_social.py --bundle <bundle_path> --require-review`.
   - On success, record in ledger: `python scripts/automation/topic_ledger.py record --track whatif --category <cat> --title "<title>" --slug "<slug>" --date <YYYY-MM-DD>`.
   - Clean up the temporary `what-if-animation/studio/out/<slug>.mp4` master copy if left behind.

---

### Phase 2: Channel 2 — Draw The Concept (`draw-the-concept`)
1. **Draft v1 Manifest**: Write `automation/episodes/<YYYY-MM-DD>/evening/concept-<slug>.manifest.json` with:
   - `channelId: "draw-the-concept"`, `engine: "whiteboard"`, `track: "concept"`, `category`, `slug`, `title`, `voice: "en-US-AndrewNeural"`, `rate: "+4%"`, `fullScript` (80–120 words, 4-step Napkin Model: counter-intuitive truth -> physical visual metaphor -> schematic breakdown -> actionable takeaway + closing engagement question CTA), `beats` (4 objects with `id`, `spoken`, `visualDescription` describing concrete drawable objects — scales, funnels, flywheels, gears, dominoes, ladders), `sfxPlan: []`, and `hashtags`.
2. **2-Pass Hash-Locked Script Critic**:
   - Run `python scripts/automation/whatif_concept_review.py script --manifest <manifest>`.
   - Invoke Script Critic subagent (omit `Model` or use `pro`) for Round 1 (`decision: "revise"`, >=2 concrete improvements) -> submit -> revise manifest -> Round 2 (`decision: "approve"`, score >=8) -> submit.
3. **Synthesize Fresh Voiceover & Draw Windows**:
   - Run `python scripts/automation/prep_whiteboard_audio.py --manifest <manifest>`.
   - Note `sceneDurationMs` and the 4 sequential `beatWindows` (`startMs`, `durationMs`).
4. **Generate Brand-New 1080×1920 Whiteboard Sketch PNG + Annotation JSON**:
   - Invoke the `image-generator` subagent to generate `whiteboard-projects/<slug>/scene-01-<slug>.png` at **9:16 vertical aspect ratio (1080×1920)**:
     - Prompt MUST specify: warm beige old-paper parchment background `#F5EBD7`, minimalist Notion-style hand-drawn dark charcoal ink sketch lines, ONLY subtle red/orange/blue conceptual highlight accents, **4 vertically stacked distinct visual metaphor panels with generous blank parchment margins between them** matching the 4 script beats from top to bottom, **STRICTLY ZERO embedded text, ZERO letters, ZERO numbers, ZERO 3D shading or photographic realism**.
   - Resize/verify exact `1080 × 1920` dimensions if needed (padding with `#F5EBD7` parchment color, never cropping) and inspect the PNG with `read_file` to verify clean 4-zone layout and zero garbled text.
   - Write `whiteboard-projects/<slug>/scene-01-<slug>.annotation.json` with `"canvas": {"width": 1080, "height": 1920}`, `"sceneDurationMs": <exact_ms>`, and 4 `elements` whose pixel `region` boxes accurately enclose the 4 visible sketch zones and whose `reveal.startMs` / `reveal.durationMs` match `beatWindows`.
5. **Render Native 9:16 Whiteboard Stream Video**:
   - Run `python scripts/automation/pipeline.py --channel draw-the-concept --manifest <manifest> --slot evening --date <YYYY-MM-DD> --skip-publish`.
6. **Hash-Locked Visual Frame QA Critic**:
   - Run `python scripts/automation/whatif_concept_review.py frames --mp4 <rendered_mp4> --manifest <manifest>`.
   - Invoke Visual QA Critic subagent (omit `Model` or use `pro`) to read ALL 6 extracted PNG frames with `read_file` and verify hand-drawn progression matches the script, warm `#F5EBD7` parchment fills 1080×1920 edge-to-edge, and zero artifacts/text corruption appear. Fix & re-render if needed.
   - Submit approved visual critique via `--submit-critique`.
7. **Publish & Record**:
   - Run `python scripts/automation/publish_social.py --bundle <bundle_path> --require-review`.
   - On success, record in ledger: `python scripts/automation/topic_ledger.py record --track concept --category <cat> --title "<title>" --slug "<slug>" --date <YYYY-MM-DD>`.
   - Remove the intermediate `{slug}-silent.mp4` file once published.

---

### Phase 3: Final Logging & Report
- Append a concise run summary to `automation/state/daily_automation.log` (date, both topics/slugs, Script Critic R1->R2 scores, Visual QA scores, and published platform URLs/IDs).
- Never print `.env` values.
