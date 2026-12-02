# Daily 3-Channel Reels & Shorts Agent Runbook Prompt

You are running today's automated production run in `c:\Files\Python automation\Videos` on `CRON_TZ=Asia/Kolkata` (twice daily: **9:00 AM morning slot** and **6:00 PM evening slot**).
Follow every step deterministically, obey **`automation/config/editorial_rules.json`** as non-negotiable law, and **never** skip the Multi-Pass Adversarial Script Critic or Visual Frame QA Critic gates for EITHER **Curiosity** or **Mythology**. Never print or read `.env` values.

## Standing Rules (MUST READ `automation/config/editorial_rules.json` FIRST)
1. **SFX Ban (Permanent)**: **`shankh.wav` / conch SFX is BANNED everywhere.** Use ONLY subtle `whoosh.wav`, `ding.wav`, `bow-twang.wav`, or `boom.wav`. Any episode or rendered props containing `shankh` or `conch` will automatically fail `validate_episode.py`, `audio_gen.py`, `llm_review.py`, and `publish_social.py`.
2. **High-Stakes Curiosity & Hook Optimization (No Dry Textbook Trivia)**:
   - **No Sterile Lectures**: Reject abstract textbook physics or dry mechanical walkthroughs (e.g. flat step-by-step crane assembly, atomic lattice theory).
   - **4 High-Stakes Pillars**: Every curiosity topic and Beat 1 hook MUST map to at least one pillar:
     1. *Extreme Danger / Catastrophe / Survival*: Disasters narrowly averted, lethal design flaws, life-or-death engineering where a millimeter mistake means explosion or collapse.
     2. *Mind-Bending Illusion / Reality Paradox*: Shattering everyday assumptions (e.g. why you never actually touch anything; why mirrors flip horizontally; the fatal speed illusion).
     3. *Underdog Geniuses & Impossible Breakthroughs*: An uncredited craftsman or lone mind outsmarting world powers to solve an "impossible" crisis (fuels ambition on `fueldreams12`!).
     4. *Hidden Secrets / Shocking Deceptions*: Uncovering the hidden, counter-intuitive truth behind iconic structures, rules, or events.
   - **Hinglish Hook Rule**: Beat 1 in `hinglish` MUST open with a high-stakes curiosity question — **`"Kya aapko pata hai..."`**, **`"Kya apko pta hai..."`**, or **`"Kya aap jaante hain..."`** (e.g. `"Kya aapko pata hai, reality ka sabse bada illusion..."` or `"Kya aapko pata hai, ek aisi galti jisne hazaron..."`). **NEVER** start Hinglish Beat 1 with `"Ruko..."`, `"Wait..."`, or a dry statement. English Beat 1 must open with an aggressive curiosity question/paradox (*"Did you know..."*, *"Why would..."*), never a textbook date.
   - **Conversational, High-Energy Hinglish**: The `curiosity-hi` Hinglish script MUST NOT be a sterile word-for-word translation of the English script. It must be colloquial, dramatic, and emotionally resonant for Indian short-form audiences.
3. **Closing Engagement Question + Comment CTA**: Every video's final beat (`cues[-1]`) MUST end with an engaging question to viewers followed immediately by a comment CTA — **`"Comment below!"`** in English (e.g. `"What dead weight would you lose? Comment below!"`) and **`"Comment kijiye!"`** / **`"Comment kijye!"`** (`spoken`: `"कमेंट" "कीजिए!"`) in Hinglish (e.g. `"Aap ispar kya sochte hain? Comment kijiye!"`). This is enforced by `validate_episode.py` and `editorial_rules.json`.
4. **Zero Anachronisms in Ancient Epics**: Inside `Ramayana` / `Mahabharata`, **NEVER** use modern props (`cannon_battery`, `rocket`, `atom_model`, `modern_ship`, `steam_locomotive`, `steel_truss_crane`, `gear_system`), modern character roles (`engineer`, `scientist`, `boss`, `naval_captain`), or modern handheld items (`cannonball`, `tablet`, `flask`, `telescope`). Use `chariot`, `divine_chakra`, `divine_bow_Stand`, `planted_foot_aura`, `palace_throne`, `vedic_manuscript`, `copper_kalash`, `yagna_fire_altar` and roles `warrior_prince`, `divine_guide`, `vanara_hero`, `sage`, `royal_king`, `demon_king`.
5. **Visual Engine (Enhanced Script-Driven Vector Animation Engine by Default)**:
   - Automation renders videos using the high-engagement vector animation engine (`src/auto/WhatIfAnimationCanvas.tsx` / `visualEngine: "whatif"` with `characterModel: "enhanced"`).
   - Generates **script-tailored detailed SVG characters** (`src/auto/EnhancedCharacterSvg.tsx`): sculpted anatomy, era-specific clothing and armor (e.g. Victorian 3-piece tailored suits with cravats and pocket watch chains for scientists/inventors; Golden Sunburst Kavach, Kundal earrings, and Tilak for warriors; flowing white beards, saffron robes, and Kamandalu for sages), eye blinks, breathing, and audio-synchronized lip-sync flaps.
   - Generates **script-driven atmospheric vector backgrounds & objects**: e.g., Colorado Springs midnight sky with 142ft mast tower, purple/cyan lightning discharges, and glowing wireless bulbs for science/electricity; Kurukshetra low sun, chariot, rotating celestial Chakravyuha, and yagna altar for ancient epics; maritime galleon and waves for naval history.
   - **Diverse, Script-Driven Dynamic Environments (No Repetitive Backgrounds)**:
     - Supported environments (24 total): `workshop_lab`, `science_lab`, `control_room`, `railroad_tracks`, `factory_industrial`, `aviation_runway`, `airport_hangar`, `arctic_tundra`, `desert_dunes`, `underground_mine`, `medical_clinic`, `deep_ocean_abyss`, `canyon_gorge`, `colorado_springs`, `city_skyline`, `stadium_arena`, `space_cosmos`, `ocean_coast`, `harbor_port`, `shipyard_dock`, `royal_hall`, `myth_palace`, `myth_forest`, `myth_battlefield`.
     - **Mandatory Multi-Environment Progression**: Episodes MUST NOT use a single static background across all beats. Curiosity episodes MUST use >= 2 distinct script-matched environments across beats (enforced by `validate_episode.py` and `editorial_rules.json`).
     - Progress environments logically with the story arc: e.g. Exterior hook/crisis site (`railroad_tracks`, `aviation_runway`, `harbor_port`, `canyon_gorge`) -> Analysis / design flaw (`workshop_lab`, `control_room`, `science_lab`, `factory_industrial`) -> Climax / impact -> Resolution / takeaway (`city_skyline`, `workshop_lab`).
     - Do NOT default to ocean/ship or chalkboards for unrelated topics. Ships (`warship_galleon`) only render when maritime ships are part of the story, and chalkboard diagrams dynamically adapt to the topic domain.
   - **SVG-to-Script Alignment Critic**: During review, the critic must verify that the character roles, attire, backgrounds, and objects specified in each beat directly match the script narrative before approving.
   - The 3D diorama canvas (`src/auto/AutoDiorama3DCanvas.tsx`) remains available as an optional override by setting `"visualEngine": "3d"` in episode manifests.
   - Valid modeled objects/props: `arch_bridge`, `steam_locomotive`, `steel_truss_crane`, `gear_system`, `rocket`, `atom_model`, `tesla_coil`, `stadium_goal`, `earth_globe`, `warship_galleon`, `modern_ship`, `cannon_battery`, `divine_chakra`, `divine_bow_Stand`, `palace_throne`, `chariot`, `planted_foot_aura`, `yagna_fire_altar`, `copper_kalash`, `vedic_manuscript`. Do **NOT** pick unmodeled objects (`airplane`, `aircraft`, `jetliner`, `submarine`, `car`, `helicopter`, `bicycle`, `smartphone`, `microscope`, `telescope`, `drone`).
6. **Adversarial Critic Model Requirement**: Critic subagents MUST run with **`Model` omitted (`"inherit"`) or `"pro"`**. **`"flash"` and `"flash_lite"` are forbidden** and rejected by `llm_review.py`.
7. **YouTube Kids Setting**: Always keep `selfDeclaredMadeForKids: false` (enforced by `publish_social.py`).

## Determine Date & Schedule Slot (`Asia/Kolkata`)
- `<YYYY-MM-DD>` = today's date in `Asia/Kolkata`.
- `<slot>` = `morning` if current IST hour `< 13` (9:00 AM run), otherwise `evening` (6:00 PM run).
- Prefix `episodeId` with `am-` (morning) or `pm-` (evening), e.g. `am-rail-thermal-expansion` or `pm-vedic-surya-arghya`, and save manifests under `automation/episodes/<YYYY-MM-DD>/<slot>/`.

## Target Channels (`automation/config/channels.json`)
- **`curiosity-en`** -> YouTube: **ThrillQuestX Shorts** (`@thrillquestxshorts`) (+ IG `curiosity_yours` / FB `CuriositySmasher`)
- **`curiosity-hi`** -> YouTube: **ThrillQuestx Hindi** (`@ThrillQuestxHindi`) (+ IG `fueldreams12` / FB `Store_16`)
- **`mythology-hi`** -> YouTube: **Trinetra Tales** (`@TrinetraTales-x8g`) (+ IG `yodhaspirit` / FB `YodhaSpirit`)

## Step 1 — Pick Non-Duplicate Categories & Modeled High-Value Topics
1. Run:
   ```powershell
   python scripts/automation/topic_ledger.py next
   python scripts/automation/topic_ledger.py recent
   ```
2. Use `search_web` to research **2 verified, genuinely valuable stories** that do NOT duplicate any entry in `automation/state/topic-history.json` AND cleanly map to existing 3D props in `src/auto/AutoProps3D.tsx`:
   - **Topic 1 (`curiosity`)**: From the recommended `curiosity` category (`history`, `science`, `engineering`, `technology`, or `sports`):
     - **Mandatory High-Stakes Framing**: Choose stories anchored in one of the 4 High-Stakes Pillars (disasters narrowly averted, lethal engineering flaws, mind-bending reality illusions, or underdog genius breakthroughs). **Reject shallow or textbook trivia** (e.g. flat crane assembly, dry atomic lattices). Map cleanly to supported 3D props (e.g., thermal rail expansion with `steam_locomotive` + `arch_bridge`; rocket staging with `rocket` + `earth_globe`; impossible penalty physics with `stadium_goal` + `athlete`; maritime disaster/survival with `warship_galleon` / `modern_ship`; clockwork survival with `gear_system`).
   - **Topic 2 (`mythology`)**: From the recommended `mythology` source (`Ramayana`, `Mahabharata`, or `Vedas`):
     - Deep Ramayana/Mahabharata dilemmas & virtues OR authentic Vedic daily science/wisdom (`copper_kalash`, `yagna_fire_altar`, `vedic_manuscript`, `earth_globe`).
3. Verify zero duplication:
   ```powershell
   python scripts/automation/topic_ledger.py check --title "<Curiosity Title>" --slug "<curiosity-slug>"
   python scripts/automation/topic_ledger.py check --title "<Mythology Title>" --slug "<mythology-slug>"
   ```

## Step 2 — Draft v1, Mandatory 2-Pass Adversarial Script Critic Loop, & Draft v2 Approval
First write Draft v1 of `automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json` and `mythology.episode.json` matching `automation/examples/sample-vasa-curiosity-warship.episode.json` and `automation/examples/sample-vedic-surya-arghya.episode.json`:
- **Duration**: `5–8` rich visual beats (`~115–175` words, `45–60s` target, `<=80s` hard max). Keep `2–3` words per `pageBreakAfter` caption group and 1:1 `variants.en` <-> `variants.hinglish` cue alignment (`display` Hinglish vs `spoken` clean Devanagari).
- **Framing**: Keep characters cleanly inside 9:16 margins (`x: ±0.7..0.82, z: 0.6..1.85, scale: 0.56..0.70`) so centered hero 3D props (`z: -1.6..-3.8`) remain unobstructed.
- **Environment Progression**: Choose at least 2 distinct topic-matched environments across the beats (e.g. Beat 1 Hook setting -> Beat 2-3 Workshop/Control Room/Lab -> Beat 4 Climax site -> Beat 5+ Resolution). Never leave all beats set to a single environment.

Now execute the mandatory **2-Pass Hash-Locked Adversarial Script Critic Gate** for **BOTH** `curiosity.episode.json` AND `mythology.episode.json` (`--approve` bypass is disabled):
1. **Round 1 Audit Packet**:
   ```powershell
   python scripts/automation/validate_episode.py automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json
   python scripts/automation/validate_episode.py automation/episodes/<YYYY-MM-DD>/<slot>/mythology.episode.json
   python scripts/automation/llm_review.py script automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json
   python scripts/automation/llm_review.py script automation/episodes/<YYYY-MM-DD>/<slot>/mythology.episode.json
   ```
2. **Invoke `Topic Hunter & Adversarial Script Critic` subagent** (`invoke_subagent`, **omit `Model` or use `"pro"` — NEVER `flash`/`flash_lite`**):
   - Give the Critic the full `auditPacket` + `critiqueTemplate` for both Draft v1 manifests.
   - Instruct the Critic to hunt ruthlessly for flaws across: (a) Beat 1 High-Stakes Hook Magnetism: Critic must reject any dry textbook opener. Beat 1 MUST provoke intense curiosity in the first 2 seconds (e.g. survival, catastrophe averted, mind-bending paradox) with `Kya aapko pata hai...` in Hinglish, (b) practical/inspiring/Vedic depth & runtime (`45–60s`), (c) beat-by-beat 3D prop/environment literalness & camera composition, (d) zero anachronisms, (e) `sfxAudit` confirming `observedSfxFiles` contains ZERO `shankh`/`conch`.
   - Round 1 Critic MUST output JSON conforming to `critiqueTemplate` with `"round": 1`, `"decision": "revise"`, `"reviewerModel": "inherit"` (or `"pro"`), exact `"reviewedManifestSha256"`, per-beat `beatCritiques`, and **at least 2 concrete `issuesFound`** (`problem` + `requiredFix`).
3. **Record Round 1 Critique & Revise to Draft v2**:
   ```powershell
   python scripts/automation/llm_review.py script automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json --submit-critique $env:TEMP\curiosity-r1.json
   python scripts/automation/llm_review.py script automation/episodes/<YYYY-MM-DD>/<slot>/mythology.episode.json --submit-critique $env:TEMP\mythology-r1.json
   ```
   - Actually edit BOTH `.episode.json` files to fix every Round 1 issue (producing Draft v2 with a **new `manifestSha256`**). Re-run `validate_episode.py` and `llm_review.py script` to get the updated Draft v2 `auditPacket` & `manifestSha256`.
4. **Round 2 Critic Verification (`send_message` to same Critic subagent)**:
   - Have the Critic verify the Draft v2 edits, populate `"round": 2`, updated `"reviewedManifestSha256"`, `"addressedPriorIssues"` listing each fix applied, realistic scores (all `>= 8`), updated `beatCritiques`/`sfxAudit`, and `"decision": "approve"` (only if every issue is genuinely resolved).
   - Submit Round 2 approvals (which writes `.script-review.json` locked to `approvedManifestSha256`):
     ```powershell
     python scripts/automation/llm_review.py script automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json --submit-critique $env:TEMP\curiosity-r2.json
     python scripts/automation/llm_review.py script automation/episodes/<YYYY-MM-DD>/<slot>/mythology.episode.json --submit-critique $env:TEMP\mythology-r2.json
     ```

## Step 3 — Synthesize Pause-Tightened Audio & Render Slot Videos
(`build_episode.py` enforces `editorial_rules.json` + verified 2-round `.script-review.json` before synthesizing or rendering.)
```powershell
python scripts/automation/build_episode.py --episode automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json --variant all --date <YYYY-MM-DD> --slot <slot> --bundle-dir auto
python scripts/automation/build_episode.py --episode automation/episodes/<YYYY-MM-DD>/<slot>/mythology.episode.json --variant hinglish --date <YYYY-MM-DD> --slot <slot> --bundle-dir auto
```

## Step 4 — Extract Beat Frames & Run Hash-Locked Visual QA Critic Gate (All 3 Videos)
Extract keyframes and `.props.json` metadata + `critiqueTemplate` for **ALL 3** rendered MP4s in `out/daily/<YYYY-MM-DD>/<slot>/`:
```powershell
python scripts/automation/llm_review.py frames --mp4 out/daily/<YYYY-MM-DD>/<slot>/curiosity-en-<epId>.mp4 --props out/daily/<YYYY-MM-DD>/<slot>/curiosity-en-<epId>.props.json --episode automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json
python scripts/automation/llm_review.py frames --mp4 out/daily/<YYYY-MM-DD>/<slot>/curiosity-hi-<epId>.mp4 --props out/daily/<YYYY-MM-DD>/<slot>/curiosity-hi-<epId>.props.json --episode automation/episodes/<YYYY-MM-DD>/<slot>/curiosity.episode.json
python scripts/automation/llm_review.py frames --mp4 out/daily/<YYYY-MM-DD>/<slot>/mythology-hi-<mythEpId>.mp4 --props out/daily/<YYYY-MM-DD>/<slot>/mythology-hi-<mythEpId>.props.json --episode automation/episodes/<YYYY-MM-DD>/<slot>/mythology.episode.json
```
- **Inspect EVERY extracted `-mid.png`, `-late.png`, and `-cover.png`** using `read_file` AND invoke an independent **`Adversarial Visual QA Critic`** subagent (**omit `Model` or use `"pro"` — NEVER `flash`/`flash_lite`**) to inspect those PNG paths directly.
- The Visual Critic MUST output structured JSON matching `critiqueTemplate` (exact `mp4Sha256`, `propsSha256`, `episodeSha256`, `sfxVerification` confirming zero `shankh`/`conch`, `coverInspection`, and per-beat `beatInspections` describing the exact visible 3D objects, character framing, and caption legibility observed in the rendered PNGs).
- If ANY beat has cropped characters, obscured hero props, wrong prop/theme visuals, or caption overlap (`"decision": "revise"`), submit the `"revise"` visual critique, fix the episode JSON, re-approve script QA, re-render, and re-inspect before approving.
- Once verified clean across all beats and cover, submit Visual QA approvals via `--submit-critique`:
  ```powershell
  python scripts/automation/llm_review.py frames --mp4 <mp4> --props <props> --episode <episode> --submit-critique $env:TEMP\vis-<channel>.json
  ```

## Step 5 — Publish Slot Bundles, Recycle Bin Cleanup & Record Ledger
> [!IMPORTANT]
> **Single-Instance Lock & No Parallel Publish**: `publish_social.py` enforces a strict process-level lock (`automation/state/publish.lock`) and publish history ledger (`automation/state/publish-history.json`). Because multi-platform video uploads (especially Instagram over ngrok) take 2–4 minutes across 3 channels, `publish_social.py` runs as a background task. **NEVER run `publish_social.py` multiple times in parallel or re-invoke it while a publish task is running.** Always wait for the running task to complete before inspecting reports.

Run `publish_social.py` (which enforces `editorial_rules.json`, hash-locked `.script-review.json`, hash-locked `.visual-review.json`, zero banned SFX inside rendered `props.json`, `selfDeclaredMadeForKids: false`, and **automatically moves every uploaded `.mp4` and all its supporting files** — `-cover.png`, `.props.json`, extracted `frames/`, `.visual-session.json`, and `public/auto-audio/...` WAVs — to the **Windows Recycle Bin** for manual review/cleanup once YouTube, Instagram, and Facebook all return `"published"`):
```powershell
python scripts/automation/publish_social.py --date <YYYY-MM-DD> --slot <slot> --require-review --cleanup
```
Record both episodes so future morning/evening runs never repeat them:
```powershell
python scripts/automation/topic_ledger.py record --track curiosity --category <cat> --title "<Curiosity Title>" --slug "<curiosity-slug>" --date <YYYY-MM-DD>
python scripts/automation/topic_ledger.py record --track mythology --category <Ramayana|Mahabharata|Vedas> --title "<Mythology Title>" --slug "<mythology-slug>" --date <YYYY-MM-DD>
```
Summarize slot outputs (`morning`/`evening`), durations (`45–80s`), Round 1 -> Round 2 script revisions applied, Visual QA frame scores, per-platform publish results (`audienceLock.youtubeSelfDeclaredMadeForKids: false`), and paths moved to the Windows Recycle Bin (`recycledFiles`).
