# Isolated 3-Channel MPT Automation Runbook

This pipeline (`automation_mpt/` + `scripts/automation_mpt/`) runs completely **independent of and non-destructive to** the legacy Remotion daily pipeline (`automation/` + `scripts/automation/`).

---

## Target Channels (`automation_mpt/config/channels_mpt.json`)

| Channel ID | Niche | Language / Voice | YouTube Channel | Facebook Page | Instagram Account |
|---|---|---|---|---|---|
| `hidden-ledger` | Behavioral Finance, Money Psychology, Corporate Collapse, Pricing Traps | English (`en-US-AndrewMultilingualNeural`) | **Hidden Ledger** | **Hidden Ledger** | `hiddenledger_hq` |
| `cold-case-history` | Forensic Mysteries, Extreme Survival, Engineering Disasters, Untold History | English (`en-US-AndrewMultilingualNeural`) | **Cold Case History** | **Cold Case History** | `coldcasehistoryhq` |
| `niti-vault` | Chanakya Niti, Mahabharata/Ramayana Strategy + Dark Persuasion & Cognitive Biases | Hinglish (`hi-IN-MadhurNeural` default; optional `auto_by_topic`) | **Niti Vault** | **Niti Vault** | `nitivaulthindi` |

---

## Core Design Highlights
1. **Channel-Aware Style Selection (`option-a` / `option-ad`) — Every Video Must Have Scene Images**:
   - **`niti-vault`** is locked to **`option-a`** (`allowedVisualModes: ["option-a"]`) — Pure GPU 2.5D Stratified Depth Parallax + Atmospheric VFX + Word Spotlight Captions with **no top HUD cards**.
   - **`hidden-ledger`** defaults to **`option-ad`** (`allowedVisualModes: ["option-ad", "option-a"]`) — Live 2.5D Parallax with full AI scenes + Compact Glass HUD Widgets (`cy=515, scale=0.76`). Widget keys strictly schema-checked against `widgets_mpt.py` by `validate_episode_mpt.py`.
   - **`cold-case-history`** defaults to **`option-a`** or **`option-ad`** (`allowedVisualModes: ["option-a", "option-ad"]`) — Pure GPU 2.5D Stratified Pull-Push Depth Parallax with full atmospheric scene images.
   - `option-d` (image-less) is **forbidden**: every single video must have full AI background scenes on all beats.
2. **Strict Duration & Pacing Guardrails (`automation_mpt/config/editorial_rules_mpt.json`)**:
   - Target runtime **`45–60s`**, hard min **`40s`**, hard max **`80s` (`1'20"`)** across `6–10` beats so episodes stay comfortably below Facebook Reels' strict **`90s`** Graph API limit.
   - BGM levels calibrated dynamically from **`automation_mpt/config/bgm_catalog.json`** (automatically skipping `output011.mp3` and trimming `0.45s` silence on `output010.mp3`) + sidechain ducking + `-14 LUFS` `48 kHz` stereo mastering.
   - Permanent ban on `shankh` / `conch` SFX (`whoosh.wav`, `ding.wav`, `bow-twang.wav`, `boom.wav` only).
3. **Sequential Image Generation (`Gemini First` -> `Local SDXL Fallback`)**:
   - **Tier 1 (Gemini First — 1 Video at a Time, `niti-vault` First):** Generate all scenes for **1 complete video at a time** — completing **`niti-vault` (`option-a`) 100% on Gemini (`image-generator` subagent) FIRST**, then generating scenes for `cold-case-history` and `hidden-ledger`.
   - **Tier 2 (Local SDXL Fallback When Gemini Quota Exhausted):** The moment Gemini hits quota, immediately finish all remaining missing scene images using the local SDXL model (`image_gen_mpt.py --fill-missing-sdxl`), keeping high-res background scenes on all 3 channels without exception.
   - Mandatory `llm_review_mpt.py scenes` pre-render inspection checks that every scene image (both Gemini and SDXL) matches the actual characters/story of that beat.
4. **1-Video-at-a-Time Staggered Pre-Render Schedule (`Asia/Kolkata`)**:
   - Spreading each channel into its own dedicated run allows Gemini cloud image generation to handle **100% of scenes** with zero stress on the machine and zero quota exhaustion:
     - **`04:30 AM IST`** (`CRON_TZ=Asia/Kolkata 30 4 * * *`): Pre-render `niti-vault` (`option-a`, `--slot morning`, 8 Gemini images)
     - **`07:30 AM IST`** (`CRON_TZ=Asia/Kolkata 30 7 * * *`): Pre-render `cold-case-history` (`option-a`/`option-ad`, `--slot morning`, 8 Gemini images)
     - **`10:00 AM IST`** (`CRON_TZ=Asia/Kolkata 0 10 * * *`): Pre-render `hidden-ledger` (`option-ad`, `--slot morning`, 8 Gemini images)
     - **`12:00 PM IST`** (`CRON_TZ=Asia/Kolkata 0 12 * * *`): Publish morning bundles across YT + IG + FB
     - **`01:00 PM IST`** (`CRON_TZ=Asia/Kolkata 0 13 * * *`): Pre-render `niti-vault` (`option-a`, `--slot evening`, 8 Gemini images)
     - **`03:15 PM IST`** (`CRON_TZ=Asia/Kolkata 15 15 * * *`): Pre-render `cold-case-history` (`option-a`/`option-ad`, `--slot evening`, 8 Gemini images)
     - **`05:00 PM IST`** (`CRON_TZ=Asia/Kolkata 0 17 * * *`): Pre-render `hidden-ledger` (`option-ad`, `--slot evening`, 8 Gemini images; renders by 5:20 PM before 5:30 PM Webinar Bot)
     - **`07:30 PM IST`** (`CRON_TZ=Asia/Kolkata 30 19 * * *`): Publish evening bundles across YT + IG + FB (instant API upload; zero GPU rendering during webinar hours)
   - **3-Stage Adversarial Hash-Locked Gates**:
     1. `llm_review_mpt.py script` (`.script-review.json`): Script, screenplay, BGM, pacing, visualMode.
     2. `llm_review_mpt.py scenes` (`.scene-review.json`): Pre-render raw `scene_01..NN.jpg` inspection matching beat narration subjects (blocking generic diya/prop substitutes before rendering).
     3. `llm_review_mpt.py frames` (`.visual-review.json`): Rendered `.mp4` keyframe + cover verification before `publish_mpt.py --require-review --cleanup`.

---

## Credential Onboarding (`.env`)

1. **YouTube (reuses existing shared `YT_CLIENT_ID` & `YT_CLIENT_SECRET`)**:
   Run each command once and pick the matching brand/YouTube channel during browser consent:
   ```powershell
   python scripts/automation_mpt/yt_auth_mpt.py --channel hidden-ledger
   python scripts/automation_mpt/yt_auth_mpt.py --channel cold-case-history
   python scripts/automation_mpt/yt_auth_mpt.py --channel niti-vault
   ```
2. **Facebook Pages & Instagram Business Accounts**:
   Once you share a Meta access token with `pages_show_list`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`:
   ```powershell
   python scripts/automation_mpt/meta_discover_mpt.py --channel all
   ```
   (Automatically matches `Hidden Ledger` / `hiddenledger_hq`, `Cold Case History` / `coldcasehistoryhq`, and `Niti Vault` / `nitivaulthindi` and writes `FB_PAGE_ID_*`, `FB_PAGE_TOKEN_*`, `IG_USER_ID_*`, `IG_ACCESS_TOKEN_*` to `.env`.)

---

## Verification & CLI Quick Reference

```powershell
# Check OAuth & Meta readiness across the 3 new channels (zero secrets printed)
python scripts/automation_mpt/yt_auth_mpt.py --status
python scripts/automation_mpt/publish_mpt.py --check-credentials

# Check Webinar Bot + RTX 4060 GPU preflight
python scripts/automation_mpt/image_gen_mpt.py --preflight

# Check balanced next categories & cross-ledger deduplication (against both MPT & legacy ledgers)
python scripts/automation_mpt/topic_ledger_mpt.py next
python scripts/automation_mpt/topic_ledger_mpt.py check --title "Your Topic" --slug "your-topic" --tags tag1 tag2

# Validate episode manifest
python scripts/automation_mpt/validate_episode_mpt.py automation_mpt/examples/sample-diderot-hidden-ledger.episode.json
```
