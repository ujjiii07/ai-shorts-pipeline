# Daily 3-Channel MPT Automation Prompt (`Hidden Ledger`, `Cold Case History`, `Niti Vault`)

You are running an automated production or publishing job in `c:\Files\Python automation\Videos` on `CRON_TZ=Asia/Kolkata`.
Follow **`automation_mpt/config/editorial_rules_mpt.json`** and **`automation_mpt/config/channels_mpt.json`** strictly. **Never print, echo, or inspect secret values in `.env`.**

---

## Channel-Dedicated Image Engine & Staggered Schedule (`CRON_TZ=Asia/Kolkata`)

To completely protect Gemini image quota from exhaustion, **100% of the account's Gemini image allocation is dedicated to Niti Vault**. The other channels run on the local RTX 4060 GPU:
- **`niti-vault`**: **Prioritizes Gemini Cloud Images** (`image-generator` subagent). Produces breathtaking ancient Indian, Vedic, and philosophical artwork without touching local GPU VRAM. In case of an API outage or quota exhaustion, seamlessly falls back to local SDXL so production is never blocked.
- **`cold-case-history`**: **Local RTX 4060 SDXL** (`--fill-missing-sdxl`). Generates dark forensic crime scenes, investigations, and disaster environments locally in under 3 minutes.
- **`hidden-ledger`**: **Local RTX 4060 SDXL** (`--fill-missing-sdxl`). Generates high-contrast corporate boardrooms, currency vaults, and behavioral economics scenes locally in under 3 minutes.

### Production Windows:
- **Morning Slot (`--slot morning`, Publish at `12:00 PM IST`):**
  - `04:30 AM IST` — Pre-render **`niti-vault`** (`option-a`, 8 Gemini cloud images, zero HUD cards)
  - `07:30 AM IST` — Pre-render **`cold-case-history`** (`option-a`/`option-ad`, 8 local SDXL scenes)
  - `10:00 AM IST` — Pre-render **`hidden-ledger`** (`option-ad`, 8 local SDXL scenes + glass widgets)
  - `12:00 PM IST` — Publish all 3 morning bundles across YouTube, Instagram, and Facebook
- **Evening Slot (`--slot evening`, Publish at `07:30 PM IST`):**
  - `01:00 PM IST` — Pre-render **`niti-vault`** (`option-a`, 8 Gemini cloud images, zero HUD cards)
  - `03:15 PM IST` — Pre-render **`cold-case-history`** (`option-a`/`option-ad`, 8 local SDXL scenes)
  - `05:00 PM IST` — Pre-render **`hidden-ledger`** (`option-ad`, 8 local SDXL scenes; finishes before 5:30 PM Webinar Bot)
  - `07:30 PM IST` — Publish all 3 evening bundles across YouTube, Instagram, and Facebook (instant API upload; zero GPU rendering during webinar hours)

---

### Step 0 — Guardrails & Slot Resolution
- Check GPU + Webinar Bot preflight BEFORE any local SDXL image fallback:
  ```powershell
  python scripts/automation_mpt/image_gen_mpt.py --preflight
  ```
- Episode manifests live under: `automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json` (`hidden-ledger`, `cold-case-history`, `niti-vault`).
- Render artifacts live under: `out/mpt-daily/<YYYY-MM-DD>/<slot>/`.
- Skip any target channel in this slot that already has BOTH a rendered `.publish.json` AND a valid hash-locked `.visual-review.json` (and do **NOT** run `--cleanup` during pre-render runs).

### Step 1 — Cross-Ledger Topic Selection & Research
1. Run:
   ```powershell
   python scripts/automation_mpt/topic_ledger_mpt.py next --slot <slot>
   python scripts/automation_mpt/topic_ledger_mpt.py recent
   ```
2. Use `search_web` to verify **unique, high-retention stories** for the target channel(s), checking BOTH ledgers:
   ```powershell
   python scripts/automation_mpt/topic_ledger_mpt.py check --title "<Title>" --slug "<slug>" --tags tag1 tag2
   ```
3. Enforce channel language policy from `automation_mpt/config/channels_mpt.json`:
   - `hidden-ledger` -> `en` (`en-US-AndrewMultilingualNeural`)
   - `cold-case-history` -> `en` (`en-US-AndrewMultilingualNeural`)
   - `niti-vault` -> `fixed_hinglish` (`hinglish` / `hi-IN-MadhurNeural`; Roman `display` tokens paired 1:1 with clean Devanagari `spoken` tokens, spelled-out numbers).

### Step 2 — Channel-Locked Visual Mode + Draft v1 + Mandatory 2-Pass Adversarial Script Critic
For each target episode:
1. Respect `allowedVisualModes` / `preferredVisualModes` in `automation_mpt/config/channels_mpt.json`. Every video MUST have scene images on every beat — `option-d` (image-less) is STRICTLY FORBIDDEN:
   - **`niti-vault`** is **locked to `option-a`** (Pure GPU 2.5D Stratified Depth Parallax + VFX + Word Spotlight Captions — **zero top HUD cards**; `"widget": null` on every beat).
   - **`hidden-ledger`** defaults to **`option-ad`** (Full AI 2.5D parallax background scenes + compact glass HUD widgets matching exact `widgets_mpt.py` schemas) or **`option-a`**. Must ALWAYS have full background scene images on every beat.
   - **`cold-case-history`** defaults to **`option-a`** (Full atmospheric AI 2.5D parallax scenes) or **`option-ad`** (Full AI scenes + optional glass forensic/timeline HUDs). Must ALWAYS have full background scene images on every beat.
   - Every non-null `widget` MUST pass `validate_episode_mpt.py` using exact `widgets_mpt.py` keys (e.g., `stat_bars`: `title` + `rows[{label, ratio, valueLabel}]`; `dossier_card`: `subjectName` + `subtitle`/`highlight`; `step_grid_2x2`: `title` + `cards[{title, badge}]`; `quote_highlighter`: `lines[]`; `multiplier_columns`: `title` + `left`/`right{label, valueLabel}`; `split_versus`: `title` + `leftHeader`/`rightHeader` + `leftSub`/`leftPoints` + `rightSub`/`rightPoints`).
2. Respect hard editorial constraints:
   - `6–10` beats (`120–230` words, **`45–60s` target**, **`40s` hard min**, **`80s` / `1'20"` hard max**).
   - **Zero `shankh` / `conch` SFX** (`whoosh.wav`, `ding.wav`, `bow-twang.wav`, `boom.wav` only).
   - Curiosity-gap Beat 1 opener (`"Kya aapko pata hai..."` in Hinglish; never `"Ruko"`, `"Wait"`, or textbook dates).
   - Spoken tokens contain NO raw digits or currency (`$`, `₹`, `%`) — spell words out in `spoken`.
   - **Literal Beat-to-Image Alignment:** Every `imagePrompt` MUST depict the specific character, setting, or action in that beat's narration — NEVER substitute generic filler props (`oil diya`, `candle`, `flame`, empty altar/room) when a beat talks about Krishna, Arjuna, Chanakya, or specific events.
   - Pick `bgmSpec.track` cleanly from `automation_mpt/config/bgm_catalog.json` (excluding `output011.mp3`).
3. Validate & run 2-Pass Script Critic (`"inherit"` / `"pro"` — NEVER `flash`/`flash_lite`):
   ```powershell
   python scripts/automation_mpt/validate_episode_mpt.py automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json
   python scripts/automation_mpt/llm_review_mpt.py script automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json
   ```
   Round 1 `"revise"` (`>=2` concrete `issuesFound`) -> revise into Draft v2 -> re-validate -> Round 2 `"approve"` (`all scores >= 8`, `.script-review.json` hash-locked).

### Step 3 — Audio Mastering, Visual Generation & Pre-Render Raw Scene Critic (`scenes` Gate)
1. Synthesize mastered audio & timeline (`workDir = out/mpt-daily/<YYYY-MM-DD>/<slot>/work/<episodeId>`):
   ```powershell
   python scripts/automation_mpt/audio_gen_mpt.py --episode automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json --out-dir out/mpt-daily/<YYYY-MM-DD>/<slot>/work/<episodeId>/audio
   ```
2. For all episodes (`option-a` or `option-ad`), EVERY BEAT MUST HAVE A SCENE IMAGE (`scene_01.jpg`..`scene_NN.jpg`):
   - **Channel-Locked Image Routing (Quota Preservation Strategy):**
     - **`niti-vault` (`imageEngine: "gemini-primary-sdxl-fallback"`):** Prioritizes Gemini cloud images (`image-generator` subagent) for all 8 scenes. Because Niti Vault has priority rights to the account's Gemini quota, available weekly capacity (~70 images/week) is reserved for Niti Vault's epic ancient Indian aesthetics. In the event of an API outage or quota exhaustion, immediately fall back to local RTX 4060 SDXL (`image_gen_mpt.py --fill-missing-sdxl`) so rendering is never blocked and every beat has high-res scene visuals.
     - **`cold-case-history` & `hidden-ledger` (`imageEngine: "local-sdxl"`):** ALWAYS generate all 8 scenes directly using local RTX 4060 SDXL (`image_gen_mpt.py --fill-missing-sdxl`). They do NOT touch Gemini image quota, eliminating any possibility of depleting Gemini's weekly pool.
   - **MANDATORY Pre-Render Raw Scene Critic (`llm_review_mpt.py scenes`):** Inspect EVERY raw `scene_01..NN.jpg` (both Gemini and SDXL scenes) via `read_file` AND the **Adversarial Critic subagent** (`"inherit"`/`"pro"` — never `flash`) against each beat's narration:
     ```powershell
     python scripts/automation_mpt/llm_review_mpt.py scenes --episode automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json --scenes-dir out/mpt-daily/<YYYY-MM-DD>/<slot>/work/<episodeId>/scenes
     ```
     **Fail and regenerate** any scene that substitutes generic filler props (`diya`/`fire`/`candle`) instead of the beat's actual subject/characters, or shows garbled text/anachronisms/bad anatomy. Submit `.scene-review.json` via `--submit-critique` BEFORE rendering!

### Step 4 — GPU 2.5D / Motion-Graphic Render & Final Video Visual QA
1. Render video (`render_mpt.py` verifies both `.script-review.json` and `.scene-review.json` before rendering):
   ```powershell
   python scripts/automation_mpt/render_mpt.py --episode automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json --date <YYYY-MM-DD> --slot <slot>
   ```
2. Extract rendered keyframes and verify every beat + `-cover.png` visually via `read_file` + **Adversarial Visual QA Critic subagent** (`"inherit"`/`"pro"` — never `flash`):
   ```powershell
   python scripts/automation_mpt/llm_review_mpt.py frames --mp4 out/mpt-daily/<YYYY-MM-DD>/<slot>/<channelId>-<episodeId>.mp4 --props out/mpt-daily/<YYYY-MM-DD>/<slot>/<channelId>-<episodeId>.props.json --episode automation_mpt/episodes/<YYYY-MM-DD>/<slot>/<channelId>.episode.json
   ```
3. Submit Visual QA approval (`--submit-critique`), then record the topic in the ledger immediately so subsequent slots/days never duplicate it:
   ```powershell
   python scripts/automation_mpt/topic_ledger_mpt.py record --channel <channelId> --category <cat> --title "<Title>" --slug "<slug>" --language <en|hinglish> --visual-mode <mode> --tags <t1> <t2> --date <YYYY-MM-DD>
   ```

### Step 5 — Publish & Recycle Bin Cleanup (Publish Runs Only: `12:00 PM IST` / `7:30 PM IST`)
Publish all 3 approved bundles for the target slot (`selfDeclaredMadeForKids: false`, `containsSyntheticMedia: true/false`, strict `<90s` FB guard, automatic Windows Recycle Bin cleanup once YT+IG+FB succeed):
```powershell
python scripts/automation_mpt/publish_mpt.py --date <YYYY-MM-DD> --slot <slot> --require-review --cleanup
```
Report per-channel upload status (`youtube`, `instagram`, `facebook`), durations (`45–80s`), Critic revisions, Raw Scene + Visual QA scores, any fallback notes, and Recycle Bin cleanup results.
