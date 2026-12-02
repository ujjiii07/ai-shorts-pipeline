#!/usr/bin/env python3
"""Multi-platform publisher for YouTube Shorts, Facebook Page Reels, and Instagram Reels (via ngrok)."""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import functools
import gc
import http.server
import json
import os
import pathlib
import re
import shutil
import socketserver
import sys
import threading
import time
from datetime import datetime
from typing import Any

import requests

_AUTOMATION_DIR = pathlib.Path(__file__).resolve().parent
if str(_AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(_AUTOMATION_DIR))

from llm_review import verify_script_review_artifact, verify_visual_review_artifact
from whatif_concept_review import (
    verify_whatif_concept_script_review,
    verify_whatif_concept_visual_review,
)
from validate_episode import (
    _find_banned_sfx_reason,
    compute_file_sha256,
    load_editorial_rules,
    validate_episode_data,
)

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
PUBLISH_LOCK_PATH = PROJECT_ROOT / "automation" / "state" / "publish.lock"
PUBLISH_HISTORY_PATH = PROJECT_ROOT / "automation" / "state" / "publish-history.json"


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = wintypes.DWORD()
        ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return bool(ok and code.value == 259)  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _acquire_publish_lock(max_age_sec: float = 3600.0) -> None:
    PUBLISH_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(str(PUBLISH_LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"pid": os.getpid(), "startedAt": time.time()}))
            return
        except FileExistsError:
            try:
                info = json.loads(PUBLISH_LOCK_PATH.read_text(encoding="utf-8"))
                age = time.time() - float(info.get("startedAt", 0.0))
                old_pid = int(info.get("pid", 0))
                if age > max_age_sec or not _pid_alive(old_pid):
                    PUBLISH_LOCK_PATH.unlink(missing_ok=True)
                    continue
            except Exception:
                PUBLISH_LOCK_PATH.unlink(missing_ok=True)
                continue
            raise RuntimeError(
                f"Another publish_social.py instance is already running ({PUBLISH_LOCK_PATH}, PID {old_pid}); aborting to prevent duplicate uploads."
            )


def _release_publish_lock() -> None:
    PUBLISH_LOCK_PATH.unlink(missing_ok=True)


def _load_publish_history() -> list[dict[str, Any]]:
    if not PUBLISH_HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(PUBLISH_HISTORY_PATH.read_text(encoding="utf-8"))
        return [e for e in data.get("uploads", []) if isinstance(e, dict)]
    except Exception:
        return []


def _record_publish_history(entry: dict[str, Any]) -> None:
    PUBLISH_HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = _load_publish_history()
    rows.append(entry)
    PUBLISH_HISTORY_PATH.write_text(
        json.dumps({"uploads": rows[-500:]}, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def load_dotenv(env_path: pathlib.Path = PROJECT_ROOT / ".env") -> dict[str, str]:
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        loaded[key] = val
        os.environ.setdefault(key, val)
    return loaded


def env_for_channel(prefix: str, key: str) -> str:
    return os.environ.get(f"{key}_{prefix}", "").strip()


class RangeHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP/1.1 handler supporting Byte-Range requests required by remote video ingest crawlers."""

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep automation output clean

    def guess_type(self, path: str) -> str:
        if path.lower().endswith(".mp4"):
            return "video/mp4"
        if path.lower().endswith(".png"):
            return "image/png"
        return super().guess_type(path)

    def send_head(self) -> Any:
        path = self.translate_path(self.path)
        if not os.path.isfile(path):
            self.send_error(404, "File not found")
            return None
        ctype = self.guess_type(path)
        file_size = os.path.getsize(path)
        range_hdr = self.headers.get("Range")
        f = open(path, "rb")
        if range_hdr:
            m = re.match(r"bytes=(\d+)-(\d*)", range_hdr)
            if m:
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else file_size - 1
                end = min(end, file_size - 1)
                length = max(0, end - start + 1)
                self.send_response(206)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(length))
                self.end_headers()
                f.seek(start)
                self._range_remaining = length
                return f
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(file_size))
        self.end_headers()
        self._range_remaining = file_size
        return f

    def copyfile(self, source: Any, outputfile: Any) -> None:
        remaining = getattr(self, "_range_remaining", None)
        if remaining is None:
            super().copyfile(source, outputfile)
            return
        bufsize = 64 * 1024
        while remaining > 0:
            chunk = source.read(min(bufsize, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


NGROK_STATE_PATH = PROJECT_ROOT / "automation" / "state" / "ngrok-state.json"


def get_ngrok_token_pool() -> list[str]:
    raw_pool = os.environ.get("NGROK_AUTHTOKENS", "").strip()
    tokens = [t.strip() for t in raw_pool.split(",") if t.strip()]
    single = os.environ.get("NGROK_AUTHTOKEN", "").strip()
    if single and single not in tokens:
        tokens.insert(0, single)
    return tokens


def _load_ngrok_active_index(pool_len: int) -> int:
    if pool_len <= 1:
        return 0
    if NGROK_STATE_PATH.exists():
        try:
            data = json.loads(NGROK_STATE_PATH.read_text(encoding="utf-8"))
            return int(data.get("activeIndex", 0)) % pool_len
        except Exception:
            pass
    return 0


def _save_ngrok_active_index(idx: int) -> None:
    try:
        NGROK_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        NGROK_STATE_PATH.write_text(
            json.dumps({"activeIndex": idx, "updatedAt": datetime.now().isoformat()}, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def start_ngrok_media_server(serve_dir: pathlib.Path, mp4_name: str) -> tuple[ThreadingHTTPServer, str, Any]:
    """Serve serve_dir cleanly via localhost RangeHTTP + ngrok HTTPS tunnel with automatic token pool failover."""
    from pyngrok import conf, ngrok

    pool = get_ngrok_token_pool()
    start_idx = _load_ngrok_active_index(len(pool)) if pool else 0

    handler = functools.partial(RangeHTTPRequestHandler, directory=str(serve_dir))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    tunnel = None
    last_err: Exception | None = None
    indices = [(start_idx + i) % len(pool) for i in range(len(pool))] if pool else [0]

    for idx in indices:
        token = pool[idx] if pool else ""
        try:
            if token:
                try:
                    ngrok.kill()
                except Exception:
                    pass
                try:
                    ngrok.set_auth_token(token)
                except Exception as tok_err:
                    if "already set" not in str(tok_err).lower():
                        raise
                conf.get_default().auth_token = token
            tunnel = ngrok.connect(port, bind_tls=True)
            _save_ngrok_active_index(idx)
            public_url = tunnel.public_url.replace("http://", "https://").rstrip("/")
            media_url = f"{public_url}/{mp4_name}?ngrok-skip-browser-warning=true"
            return server, media_url, ngrok
        except Exception as exc:
            last_err = exc
            print(f"[ngrok] Token #{idx+1} connect failed ({exc}); switching to next auth token in pool...")
            try:
                ngrok.kill()
            except Exception:
                pass

    server.shutdown()
    server.server_close()
    raise RuntimeError(f"All ngrok auth tokens in pool failed. Last error: {last_err}")


def upload_youtube(bundle: dict[str, Any], prefix: str, dry_run: bool) -> dict[str, Any]:
    client_id = os.environ.get("YT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    refresh_token = env_for_channel(prefix, "YT_REFRESH_TOKEN")

    if not (client_id and client_secret and refresh_token):
        return {
            "platform": "youtube",
            "status": "skipped_missing_credentials",
            "neededEnv": ["YT_CLIENT_ID", "YT_CLIENT_SECRET", f"YT_REFRESH_TOKEN_{prefix}"],
        }

    meta = bundle["platforms"]["youtube"]
    title = meta["title"][:100]
    if "#shorts" not in title.lower() and len(title) <= 92:
        title = f"{title} #Shorts"

    if dry_run:
        return {"platform": "youtube", "status": "dry_run_ready", "title": title}

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
    )
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)

    privacy = os.environ.get("YT_PRIVACY_STATUS", "public").strip() or "public"
    body = {
        "snippet": {
            "title": title,
            "description": meta["description"],
            "tags": [h.lstrip("#") for h in meta["hashtags"]][:15],
            "categoryId": str(meta.get("categoryId") or ("27" if bundle.get("track") == "curiosity" else "24")),
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(bundle["mp4Path"], chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return {"platform": "youtube", "status": "published", "videoId": resp.get("id")}


def upload_facebook_reel(bundle: dict[str, Any], prefix: str, dry_run: bool) -> dict[str, Any]:
    page_id = env_for_channel(prefix, "FB_PAGE_ID")
    page_token = env_for_channel(prefix, "FB_PAGE_TOKEN")
    if not (page_id and page_token):
        return {
            "platform": "facebook",
            "status": "skipped_missing_credentials",
            "neededEnv": [f"FB_PAGE_ID_{prefix}", f"FB_PAGE_TOKEN_{prefix}"],
        }

    meta = bundle["platforms"]["facebook"]
    if dry_run:
        return {"platform": "facebook", "status": "dry_run_ready", "pageId": page_id}

    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"

    # Hard identity guard: verify live FB Page name matches configured channel (prevent cross-account leaks)
    ch_id_fb = str(bundle.get("channelId", "")).strip()
    if ch_id_fb:
        try:
            all_ch = json.loads((PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8")).get("channels", {})
            expected_fb_name = str(all_ch.get(ch_id_fb, {}).get("facebookPageName", "")).strip()
            if expected_fb_name:
                live_fb = requests.get(
                    f"https://graph.facebook.com/{ver}/{page_id}",
                    params={"fields": "id,name", "access_token": page_token},
                    timeout=15,
                ).json()
                live_name = str(live_fb.get("name", "")).strip()
                norm_exp = re.sub(r"[^a-z0-9]", "", expected_fb_name.lower())
                norm_live = re.sub(r"[^a-z0-9]", "", live_name.lower())
                if live_name and norm_exp and norm_live != norm_exp:
                    raise RuntimeError(
                        f"META ACCOUNT MISMATCH BLOCKED: Channel '{ch_id_fb}' expects FB Page {expected_fb_name!r}, "
                        f"but FB_PAGE_ID_{prefix}={page_id} resolved to {live_name!r}. Refusing to post to wrong page!"
                    )
        except RuntimeError:
            raise
        except Exception:
            pass

    start_res = requests.post(
        f"https://graph.facebook.com/{ver}/{page_id}/video_reels",
        data={"upload_phase": "start", "access_token": page_token},
        timeout=30,
    ).json()
    if "error" in start_res or "video_id" not in start_res:
        raise RuntimeError(f"FB Reel start failed: {start_res}")
    video_id = start_res["video_id"]
    upload_url = start_res["upload_url"]

    mp4_path = pathlib.Path(bundle["mp4Path"])
    fsize = mp4_path.stat().st_size
    with mp4_path.open("rb") as fh:
        up_res = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {page_token}",
                "offset": "0",
                "file_size": str(fsize),
            },
            data=fh,
            timeout=180,
        ).json()
    if not up_res.get("success", True) or "error" in up_res:
        raise RuntimeError(f"FB Reel transfer failed: {up_res}")

    fin_payload: dict[str, Any] = {
        "upload_phase": "finish",
        "video_id": video_id,
        "video_state": "PUBLISHED",
        "description": meta["description"],
        "access_token": page_token,
    }
    if meta.get("title"):
        fin_payload["title"] = str(meta["title"])[:255]
    fin_res = requests.post(
        f"https://graph.facebook.com/{ver}/{page_id}/video_reels",
        data=fin_payload,
        timeout=30,
    ).json()
    if "error" in fin_res:
        raise RuntimeError(f"FB Reel finish failed: {fin_res}")
    return {"platform": "facebook", "status": "published", "videoId": video_id, "response": fin_res}


def _poll_ig_container(ver: str, container_id: str, token: str) -> None:
    for _ in range(40):
        st = requests.get(
            f"https://graph.facebook.com/{ver}/{container_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=20,
        ).json()
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code == "ERROR":
            raise RuntimeError(f"IG container failed: {st}")
        time.sleep(5)
    raise TimeoutError(f"IG container {container_id} did not finish processing in time")


def upload_instagram_reel(bundle: dict[str, Any], prefix: str, dry_run: bool) -> dict[str, Any]:
    ig_user_id = env_for_channel(prefix, "IG_USER_ID")
    ig_token = env_for_channel(prefix, "IG_ACCESS_TOKEN")
    if not (ig_user_id and ig_token):
        return {
            "platform": "instagram",
            "status": "skipped_missing_credentials",
            "neededEnv": [f"IG_USER_ID_{prefix}", f"IG_ACCESS_TOKEN_{prefix}"],
        }

    mode = os.environ.get("IG_UPLOAD_MODE", "resumable").strip().lower() or "resumable"
    fallback_ngrok = os.environ.get("IG_RESUMABLE_FALLBACK_NGROK", "true").strip().lower() == "true"
    fallback_resumable = os.environ.get("IG_NGROK_FALLBACK_RESUMABLE", "true").strip().lower() == "true"
    meta = bundle["platforms"]["instagram"]

    if dry_run:
        return {"platform": "instagram", "status": "dry_run_ready", "mode": mode, "igUserId": ig_user_id}

    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"

    # Hard identity guard: verify live IG username matches channels.json (prevent posting to wrong IG account!)
    ch_id_ig = str(bundle.get("channelId", "")).strip()
    if ch_id_ig:
        try:
            all_ch = json.loads((PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8")).get("channels", {})
            expected_ig = str(all_ch.get(ch_id_ig, {}).get("instagramUsername", "")).strip().lstrip("@").lower()
            if expected_ig:
                live_ig = requests.get(
                    f"https://graph.facebook.com/{ver}/{ig_user_id}",
                    params={"fields": "id,username", "access_token": ig_token},
                    timeout=15,
                ).json()
                live_user = str(live_ig.get("username", "")).strip().lstrip("@").lower()
                if live_user and live_user != expected_ig:
                    raise RuntimeError(
                        f"META ACCOUNT MISMATCH BLOCKED: Channel '{ch_id_ig}' expects Instagram @{expected_ig}, "
                        f"but IG_USER_ID_{prefix}={ig_user_id} resolved to @{live_user}. Refusing to post to wrong account!"
                    )
        except RuntimeError:
            raise
        except Exception:
            pass

    mp4_path = pathlib.Path(bundle["mp4Path"])
    caption = meta["caption"][:2200]

    def _run_resumable() -> dict[str, Any]:
        init_res = requests.post(
            f"https://graph.facebook.com/{ver}/{ig_user_id}/media",
            data={
                "media_type": "REELS",
                "upload_type": "resumable",
                "caption": caption,
                "share_to_feed": "true",
                "access_token": ig_token,
            },
            timeout=30,
        ).json()
        if "error" in init_res or "id" not in init_res:
            raise RuntimeError(f"IG resumable container init failed: {init_res}")
        cid = init_res["id"]
        up_uri = init_res.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{ver}/{cid}"
        fsize = mp4_path.stat().st_size
        with mp4_path.open("rb") as fh:
            up_res = requests.post(
                up_uri,
                headers={
                    "Authorization": f"OAuth {ig_token}",
                    "offset": "0",
                    "file_size": str(fsize),
                    "Content-Type": "video/mp4",
                },
                data=fh,
                timeout=180,
            ).json()
        if not up_res.get("success", False):
            raise RuntimeError(f"IG rupload failed: {up_res}")
        _poll_ig_container(ver, cid, ig_token)
        pub_res = requests.post(
            f"https://graph.facebook.com/{ver}/{ig_user_id}/media_publish",
            data={"creation_id": cid, "access_token": ig_token},
            timeout=30,
        ).json()
        if "error" in pub_res or "id" not in pub_res:
            raise RuntimeError(f"IG media_publish failed: {pub_res}")
        return {
            "platform": "instagram",
            "status": "published",
            "transport": "rupload",
            "mediaId": pub_res.get("id"),
        }

    def _run_ngrok() -> dict[str, Any]:
        server = None
        ngrok_mod = None
        media_url = ""
        try:
            server, media_url, ngrok_mod = start_ngrok_media_server(mp4_path.parent, mp4_path.name)
            probe = requests.head(
                media_url,
                headers={"User-Agent": "facebookexternalhit/1.1", "ngrok-skip-browser-warning": "true"},
                timeout=12,
                allow_redirects=True,
            )
            ctype = probe.headers.get("Content-Type", "")
            if "text/html" in ctype.lower() or probe.status_code >= 400:
                raise RuntimeError(
                    f"ngrok probe returned error/warning HTML (status={probe.status_code}, ctype={ctype!r})"
                )

            init_res = requests.post(
                f"https://graph.facebook.com/{ver}/{ig_user_id}/media",
                data={
                    "media_type": "REELS",
                    "video_url": media_url,
                    "caption": caption,
                    "share_to_feed": "true",
                    "access_token": ig_token,
                },
                timeout=30,
            ).json()
            if "error" in init_res or "id" not in init_res:
                raise RuntimeError(f"IG ngrok container init failed: {init_res}")
            cid = init_res["id"]
            _poll_ig_container(ver, cid, ig_token)
            pub_res = requests.post(
                f"https://graph.facebook.com/{ver}/{ig_user_id}/media_publish",
                data={"creation_id": cid, "access_token": ig_token},
                timeout=30,
            ).json()
            if "error" in pub_res or "id" not in pub_res:
                raise RuntimeError(f"IG media_publish failed: {pub_res}")
            return {
                "platform": "instagram",
                "status": "published",
                "transport": "ngrok",
                "mediaId": pub_res.get("id"),
            }
        finally:
            if server is not None:
                server.shutdown()
                server.server_close()
            if ngrok_mod is not None and media_url:
                try:
                    base_tunnel = media_url.rsplit("/", 1)[0]
                    ngrok_mod.disconnect(base_tunnel)
                except Exception:
                    pass

    # Inverted priority: Meta rupload is PRIMARY by default; falls back to ngrok after retries
    if mode in ("resumable", "rupload", "default"):
        rupload_err: Exception | None = None
        for attempt in range(1, 3):
            try:
                print(f"[IG] Uploading to Instagram via Meta direct rupload (attempt {attempt}/2)...")
                return _run_resumable()
            except Exception as exc:
                rupload_err = exc
                print(f"[IG] Meta rupload attempt {attempt}/2 failed: {exc}")
                if attempt < 2:
                    time.sleep(4)

        if fallback_ngrok:
            print(f"[IG] Meta rupload failed after 2 attempts ({rupload_err}); switching to ngrok tunnel fallback...")
            return _run_ngrok()
        raise RuntimeError(f"Meta rupload failed after 2 attempts: {rupload_err}")

    # If user explicitly opted for ngrok first
    try:
        print("[IG] Uploading to Instagram via ngrok tunnel...")
        return _run_ngrok()
    except Exception as exc:
        if fallback_resumable:
            print(f"[IG] ngrok upload failed ({exc}); switching to Meta rupload fallback...")
            return _run_resumable()
        raise


def _resolve_bundle_file(raw_path: str) -> pathlib.Path | None:
    raw = raw_path.strip()
    if not raw:
        return None
    p = pathlib.Path(raw)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    return p


def _resolve_episode_path(
    bundle: dict[str, Any], bundle_path: pathlib.Path | None = None
) -> pathlib.Path | None:
    explicit = _resolve_bundle_file(str(bundle.get("episodePath", "")))
    if explicit and explicit.exists():
        return explicit

    date_str = str(bundle.get("date", "")).strip()
    track = str(bundle.get("track", "")).strip()
    ep_id = str(bundle.get("episodeId", "")).strip()

    candidates: list[pathlib.Path] = []
    if date_str and track:
        if bundle_path and bundle_path.parent.name in ("morning", "evening"):
            candidates.append(
                PROJECT_ROOT / "automation" / "episodes" / date_str / bundle_path.parent.name / f"{track}.episode.json"
            )
        candidates.append(PROJECT_ROOT / "automation" / "episodes" / date_str / f"{track}.episode.json")

    for cand in candidates:
        if cand.exists():
            try:
                if not ep_id or json.loads(cand.read_text(encoding="utf-8")).get("episodeId") == ep_id:
                    return cand
            except Exception:
                pass

    if ep_id:
        for base_dir in (PROJECT_ROOT / "automation" / "episodes", PROJECT_ROOT / "automation" / "examples"):
            if not base_dir.exists():
                continue
            for cand in sorted(base_dir.rglob("*.json")):
                if cand.name.endswith((".script-review.json", ".script-session.json")):
                    continue
                try:
                    if json.loads(cand.read_text(encoding="utf-8")).get("episodeId") == ep_id:
                        return cand
                except Exception:
                    continue
    return None


def _check_production_gates(
    bundle: dict[str, Any], bundle_path: pathlib.Path | None = None
) -> tuple[bool, str]:
    rules = load_editorial_rules()
    mp4_path = _resolve_bundle_file(str(bundle.get("mp4Path", "")))
    if not mp4_path or not mp4_path.name:
        return False, "Missing mp4Path in publish bundle"

    engine = bundle.get("engine")
    if engine in ("whatif", "whiteboard"):
        if not mp4_path.exists():
            return False, f"Rendered MP4 file not found at {mp4_path}"
        manifest_raw = str(bundle.get("manifestPath") or bundle.get("episodePath") or "").strip()
        manifest_path = _resolve_bundle_file(manifest_raw) if manifest_raw else None
        if not manifest_path or not manifest_path.exists():
            return (
                False,
                f"Missing manifestPath for {engine} episode; every {engine} upload requires a fresh manifest with hash-locked 2-pass Script Critic + Visual QA approval.",
            )
        ok_sc, msg_sc, _ = verify_whatif_concept_script_review(manifest_path)
        if not ok_sc:
            return False, f"{engine} Script Critic gate blocked publish: {msg_sc}"
        ok_vis, msg_vis, _ = verify_whatif_concept_visual_review(mp4_path, manifest_path)
        if not ok_vis:
            return False, f"{engine} Visual QA Critic gate blocked publish: {msg_vis}"
        return True, f"script={pathlib.Path(msg_sc).name}, visual={pathlib.Path(msg_vis).name}"

    props_path = _resolve_bundle_file(str(bundle.get("propsPath", "")))
    if not props_path:
        props_path = mp4_path.with_name(mp4_path.stem + ".props.json")
    if not props_path.exists():
        return (
            False,
            f"Rendered props JSON missing ({props_path.name}); cannot verify SFX cues and hash-locked visual QA",
        )

    try:
        props = json.loads(props_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"Unreadable rendered props ({props_path.name}): {exc}"

    for sfx in props.get("sfxCues", []):
        sf = str(sfx.get("file", "")).strip()
        if sf:
            reason = _find_banned_sfx_reason(sf, rules)
            if reason:
                return False, f"Publish blocked due to forbidden SFX in {props_path.name}: {reason}"

    ep_path = _resolve_episode_path(bundle, bundle_path)
    if not ep_path or not ep_path.exists():
        return (
            False,
            f"Source episode manifest not found for {bundle.get('episodeId')!r}; cannot verify Script Critic approval",
        )

    try:
        episode = json.loads(ep_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"Unreadable episode JSON ({ep_path.name}): {exc}"

    val_errors = validate_episode_data(episode, rules)
    if val_errors:
        return False, f"Publish blocked by editorial_rules validation: {val_errors[0]}"

    ok_script, msg_script, _ = verify_script_review_artifact(ep_path, rules)
    if not ok_script:
        return False, f"Script QA gate blocked publish: {msg_script}"

    ok_vis, msg_vis, _ = verify_visual_review_artifact(mp4_path, props_path, ep_path, rules)
    if not ok_vis:
        return False, f"Visual QA gate blocked publish: {msg_vis}"

    return True, f"script={pathlib.Path(msg_script).name}, visual={pathlib.Path(msg_vis).name}"


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", ctypes.c_uint),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", wintypes.WORD),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]


def move_to_recycle_bin(path: pathlib.Path, use_recycle_bin: bool = True) -> bool:
    """Move a file or directory to the Windows Recycle Bin (with non-Windows fallback)."""
    resolved = path.resolve()
    if not resolved.exists():
        return False

    if not use_recycle_bin:
        if resolved.is_dir():
            shutil.rmtree(resolved, ignore_errors=False)
        else:
            resolved.unlink()
        return True

    if sys.platform == "win32":
        raw = str(resolved).replace("/", "\\").rstrip("\\")
        if raw.startswith("\\\\?\\"):
            raw = raw[4:]
        buf = ctypes.create_unicode_buffer(raw + "\0\0")
        op = _SHFILEOPSTRUCTW()
        op.hwnd = None
        op.wFunc = 3  # FO_DELETE
        op.pFrom = ctypes.cast(buf, wintypes.LPCWSTR)
        op.pTo = None
        # FOF_ALLOWUNDO (0x40) | FOF_NOCONFIRMATION (0x10) | FOF_SILENT (0x04) | FOF_NOERRORUI (0x0400)
        op.fFlags = 0x0040 | 0x0010 | 0x0004 | 0x0400
        op.fAnyOperationsAborted = False
        op.hNameMappings = None
        op.lpszProgressTitle = None
        rc = 0
        for attempt in range(6):
            gc.collect()
            rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
            if rc == 0 and not op.fAnyOperationsAborted and not resolved.exists():
                return True
            if rc == 32:  # ERROR_SHARING_VIOLATION - wait for socket/thread/handle release
                time.sleep(1.2)
            else:
                time.sleep(0.3)

        # Fallback for directories or locked items
        if resolved.is_dir():
            for sub in list(resolved.rglob("*")):
                if sub.is_file():
                    s_raw = str(sub.resolve()).replace("/", "\\").rstrip("\\")
                    s_buf = ctypes.create_unicode_buffer(s_raw + "\0\0")
                    s_op = _SHFILEOPSTRUCTW()
                    s_op.wFunc = 3
                    s_op.pFrom = ctypes.cast(s_buf, wintypes.LPCWSTR)
                    s_op.fFlags = 0x0040 | 0x0010 | 0x0004 | 0x0400
                    ctypes.windll.shell32.SHFileOperationW(ctypes.byref(s_op))
            shutil.rmtree(resolved, ignore_errors=True)
            return not resolved.exists()

        if resolved.exists():
            raise RuntimeError(
                f"Failed to move {raw!r} to Recycle Bin (SHFileOperationW rc={rc}, aborted={op.fAnyOperationsAborted})"
            )
        return True


def prune_past_dates(keep_date: str | None = None, use_recycle_bin: bool = True) -> list[str]:
    """Prune any past date folders (YYYY-MM-DD strictly < today) from out/daily and automation/episodes."""
    if not keep_date:
        keep_date = datetime.now().strftime("%Y-%m-%d")
    pruned: list[str] = []
    targets = [
        PROJECT_ROOT / "out" / "daily",
        PROJECT_ROOT / "automation" / "episodes",
    ]
    for base in targets:
        if not base.exists():
            continue
        for child in list(base.iterdir()):
            if child.is_dir() and len(child.name) == 10 and child.name < keep_date:
                try:
                    datetime.strptime(child.name, "%Y-%m-%d")
                    if move_to_recycle_bin(child, use_recycle_bin=use_recycle_bin):
                        pruned.append(str(child))
                except ValueError:
                    pass
    return pruned


def cleanup_bundle_artifacts(
    bundle: dict[str, Any], bundle_path: pathlib.Path | None = None, use_recycle_bin: bool | None = None
) -> list[str]:
    """Move uploaded MP4 and all supporting media/props/frames/audio/review artifacts to Recycle Bin."""
    time.sleep(1.5)
    gc.collect()
    if use_recycle_bin is None:
        rules = load_editorial_rules()
        use_recycle_bin = bool(rules.get("publishing", {}).get("sendCleanedFilesToRecycleBin", True))

    removed: list[str] = []
    mp4_raw = str(bundle.get("mp4Path", "")).strip()
    if mp4_raw:
        mp4_p = pathlib.Path(mp4_raw)
        if not mp4_p.is_absolute():
            mp4_p = PROJECT_ROOT / mp4_p
        if move_to_recycle_bin(mp4_p, use_recycle_bin=use_recycle_bin):
            removed.append(str(mp4_p))

        frames_dir = mp4_p.parent / "frames" / mp4_p.stem
        if move_to_recycle_bin(frames_dir, use_recycle_bin=use_recycle_bin):
            removed.append(str(frames_dir))
        frames_parent = mp4_p.parent / "frames"
        if frames_parent.exists() and not any(frames_parent.iterdir()):
            try:
                frames_parent.rmdir()
            except OSError:
                pass

        vis_sess = mp4_p.with_name(mp4_p.stem + ".visual-session.json")
        if move_to_recycle_bin(vis_sess, use_recycle_bin=use_recycle_bin):
            removed.append(str(vis_sess))

        vis_rev = mp4_p.with_name(mp4_p.stem + ".visual-review.json")
        if move_to_recycle_bin(vis_rev, use_recycle_bin=use_recycle_bin):
            removed.append(str(vis_rev))

        for critique_file in sorted(mp4_p.parent.glob(f"{mp4_p.stem}*critique*.json")):
            if move_to_recycle_bin(critique_file, use_recycle_bin=use_recycle_bin):
                removed.append(str(critique_file))

    props_audio_dirs: list[pathlib.Path] = []
    props_raw = str(bundle.get("propsPath", "")).strip()
    if props_raw:
        pp = pathlib.Path(props_raw)
        if not pp.is_absolute():
            pp = PROJECT_ROOT / pp
        if pp.exists():
            try:
                pdata = json.loads(pp.read_text(encoding="utf-8"))
                bgm_rel = str(pdata.get("bgmFile", "")).strip()
                if bgm_rel:
                    cand_dir = (PROJECT_ROOT / "public" / bgm_rel).resolve().parent
                    auto_audio_root = (PROJECT_ROOT / "public" / "auto-audio").resolve()
                    sfx_root = (auto_audio_root / "sfx").resolve()
                    if (
                        cand_dir != auto_audio_root
                        and cand_dir != sfx_root
                        and auto_audio_root in cand_dir.parents
                    ):
                        props_audio_dirs.append(cand_dir)
            except Exception:
                pass

    for key in ("coverPath", "propsPath"):
        raw = str(bundle.get(key, "")).strip()
        if raw:
            p = pathlib.Path(raw)
            if not p.is_absolute():
                p = PROJECT_ROOT / p
            if move_to_recycle_bin(p, use_recycle_bin=use_recycle_bin):
                removed.append(str(p))

    # Clean bundle JSON and publish report JSON
    if bundle_path and bundle_path.exists():
        report_p = bundle_path.with_name(bundle_path.name.replace(".publish.json", ".publish-report.json"))
        if report_p.exists() and move_to_recycle_bin(report_p, use_recycle_bin=use_recycle_bin):
            removed.append(str(report_p))
        if move_to_recycle_bin(bundle_path, use_recycle_bin=use_recycle_bin):
            removed.append(str(bundle_path))

    # Clean source episode files from automation/episodes only when no sibling bundle in the slot still needs it
    ep_p = _resolve_episode_path(bundle, bundle_path)
    if ep_p and ep_p.exists():
        ep_id = str(bundle.get("episodeId", "")).strip()
        still_needed = False
        if bundle_path and bundle_path.parent.exists():
            for sib in bundle_path.parent.glob("*.publish.json"):
                if sib.resolve() == bundle_path.resolve():
                    continue
                try:
                    s_data = json.loads(sib.read_text(encoding="utf-8"))
                    if s_data.get("episodeId") == ep_id:
                        s_rep = sib.with_name(sib.name.replace(".publish.json", ".publish-report.json"))
                        if not s_rep.exists():
                            still_needed = True
                            break
                        s_rep_data = json.loads(s_rep.read_text(encoding="utf-8"))
                        if not all(r.get("status") == "published" for r in s_rep_data.get("results", [])):
                            still_needed = True
                            break
                except Exception:
                    pass

        if not still_needed:
            ep_dir = ep_p.parent
            ch_id = str(bundle.get("channelId", "")).strip()
            patterns = [f"{ep_p.stem.split('.')[0]}*"]
            if ch_id:
                patterns.append(f"{ch_id}*")
            for pat in patterns:
                for f in list(ep_dir.glob(pat)):
                    if f.is_file() and move_to_recycle_bin(f, use_recycle_bin=use_recycle_bin):
                        removed.append(str(f))
            if ep_dir.exists() and not any(ep_dir.iterdir()):
                try:
                    ep_dir.rmdir()
                except OSError:
                    pass
            if ep_dir.parent.exists() and not any(ep_dir.parent.iterdir()):
                try:
                    ep_dir.parent.rmdir()
                except OSError:
                    pass

    # Clean empty slot directory in out/daily
    if bundle_path:
        slot_dir = bundle_path.parent
        rem_pub = list(slot_dir.glob("*.publish.json"))
        if not rem_pub:
            for orphan in list(slot_dir.glob("*.json")) + list(slot_dir.glob("*.png")):
                if move_to_recycle_bin(orphan, use_recycle_bin=use_recycle_bin):
                    removed.append(str(orphan))
            if slot_dir.exists() and not any(slot_dir.iterdir()):
                try:
                    slot_dir.rmdir()
                except OSError:
                    pass
            if slot_dir.parent.exists() and not any(slot_dir.parent.iterdir()):
                try:
                    slot_dir.parent.rmdir()
                except OSError:
                    pass

    date_str = str(bundle.get("date", "")).strip()
    ep_id = str(bundle.get("episodeId", "")).strip()
    var_name = str(bundle.get("variant", "")).strip()
    audio_dirs: list[pathlib.Path] = list(props_audio_dirs)
    if date_str and ep_id and var_name:
        audio_dirs.append(PROJECT_ROOT / "public" / "auto-audio" / date_str / f"{ep_id}-{var_name}")

    seen_audio: set[str] = set()
    for audio_dir in audio_dirs:
        key_str = str(audio_dir.resolve())
        if key_str in seen_audio:
            continue
        seen_audio.add(key_str)
        if move_to_recycle_bin(audio_dir, use_recycle_bin=use_recycle_bin):
            removed.append(str(audio_dir))
        date_audio_dir = audio_dir.parent
        if date_audio_dir.exists() and not any(date_audio_dir.iterdir()):
            try:
                date_audio_dir.rmdir()
            except OSError:
                pass

    return removed


def publish_bundle(
    bundle_path: pathlib.Path,
    channels_cfg: dict[str, Any],
    dry_run: bool,
    force: bool = False,
    require_review: bool = False,
    cleanup: bool | None = None,
) -> dict[str, Any]:
    rules = load_editorial_rules()
    if cleanup is None:
        cleanup = bool(rules.get("publishing", {}).get("requireCleanupAfterPublish", True))
    use_recycle_bin = bool(rules.get("publishing", {}).get("sendCleanedFilesToRecycleBin", True))
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    ch_id = bundle["channelId"]
    prefix = channels_cfg[ch_id]["envPrefix"]
    report_path = bundle_path.with_name(bundle_path.name.replace(".publish.json", ".publish-report.json"))
    audience_lock = {"youtubeSelfDeclaredMadeForKids": False}

    prior_by_platform: dict[str, dict[str, Any]] = {}
    if not dry_run and not force and report_path.exists():
        try:
            prior = json.loads(report_path.read_text(encoding="utf-8"))
            for item in prior.get("results", []):
                if isinstance(item, dict) and item.get("platform"):
                    prior_by_platform[item["platform"]] = item
        except Exception:
            prior_by_platform = {}

    target_platforms = channels_cfg[ch_id].get("platforms", ["youtube", "instagram", "facebook"])

    all_already_published = (
        not dry_run
        and not force
        and len(prior_by_platform) >= len(target_platforms)
        and all(prior_by_platform.get(p, {}).get("status") == "published" for p in target_platforms)
    )

    if require_review and not all_already_published:
        ok, review_info = _check_production_gates(bundle, bundle_path)
        if not ok:
            if dry_run:
                print(f"[{ch_id}] [DRY-RUN WARN] {review_info}", file=sys.stderr)
            else:
                blocked = [
                    {"platform": plat, "status": "error", "error": review_info}
                    for plat in target_platforms
                ]
                return {
                    "channelId": ch_id,
                    "bundle": str(bundle_path),
                    "audienceLock": audience_lock,
                    "results": blocked,
                }

    all_uploaders = [
        ("youtube", upload_youtube),
        ("instagram", upload_instagram_reel),
        ("facebook", upload_facebook_reel),
    ]
    uploaders = [(p, fn) for p, fn in all_uploaders if p in target_platforms]

    slot_str = str(bundle.get("slot", "")).strip()
    if not slot_str:
        for parent in bundle_path.parents:
            if parent.name in ("morning", "evening"):
                slot_str = parent.name
                break
    date_str = str(bundle.get("date", "")).strip()
    ep_id = str(bundle.get("episodeId") or bundle.get("slug") or "").strip()

    mp4_raw = str(bundle.get("mp4Path", "")).strip()
    mp4_p = pathlib.Path(mp4_raw) if mp4_raw else None
    if mp4_p and not mp4_p.is_absolute():
        mp4_p = PROJECT_ROOT / mp4_p
    mp4_sha = ""
    if mp4_p and mp4_p.exists():
        mp4_sha = compute_file_sha256(mp4_p)
    elif bundle.get("mp4Sha256"):
        mp4_sha = str(bundle.get("mp4Sha256"))

    history_rows = _load_publish_history() if not force else []
    results: list[dict[str, Any]] = []
    for plat, fn in uploaders:
        prev = prior_by_platform.get(plat)
        if not dry_run and not force and prev and prev.get("status") == "published":
            print(f"[{ch_id}] Skipping {plat}: already published in {report_path.name}", file=sys.stderr)
            results.append(prev)
            continue

        # Check cross-run publish-history.json duplicate by video hash
        dup_hash = (
            next(
                (
                    h
                    for h in history_rows
                    if mp4_sha
                    and h.get("channelId") == ch_id
                    and h.get("platform") == plat
                    and h.get("mp4Sha256") == mp4_sha
                ),
                None,
            )
            if not force
            else None
        )
        if dup_hash is not None:
            print(
                f"[{ch_id}] Skipping {plat}: video hash already published in {dup_hash.get('date')}/{dup_hash.get('slot') or ''}",
                file=sys.stderr,
            )
            results.append(
                {
                    "platform": plat,
                    "status": "published",
                    "skipped": "already_published_in_history",
                    "remoteId": dup_hash.get("remoteId"),
                    "previousDate": dup_hash.get("date"),
                }
            )
            continue

        # Check cross-run publish-history.json duplicate by episodeId/slug OR normalized title
        raw_title = str((bundle.get("seo") or {}).get("youtube", {}).get("title") or bundle.get("topicTitle") or bundle.get("title") or "").strip()
        norm_title = re.sub(r"[^a-z0-9]+", " ", raw_title.lower().replace("#shorts", "")).strip()
        dup_ep = (
            next(
                (
                    h
                    for h in history_rows
                    if h.get("channelId") == ch_id
                    and h.get("platform") == plat
                    and (
                        (ep_id and str(h.get("episodeId", "")).strip().lower() == ep_id.lower())
                        or (norm_title and str(h.get("titleNorm", "")).strip() == norm_title)
                    )
                ),
                None,
            )
            if not force
            else None
        )
        if dup_ep is not None:
            print(
                f"[{ch_id}] Skipping {plat}: duplicate title/episode '{raw_title or ep_id}' already published on {dup_ep.get('date')} (remoteId: {dup_ep.get('remoteId')}).",
                file=sys.stderr,
            )
            results.append(
                {
                    "platform": plat,
                    "status": "published",
                    "skipped": "duplicate_title_or_episode",
                    "remoteId": dup_ep.get("remoteId"),
                }
            )
            continue

        # Check cross-run publish-history.json duplicate by date/slot/channel
        try:
            res = fn(bundle, prefix, dry_run)
        except Exception as exc:
            res = {"platform": plat, "status": "error", "error": str(exc)}
        results.append(res)
        if not dry_run and res.get("status") == "published":
            remote_id = res.get("videoId") or res.get("mediaId") or ""
            try:
                from engagement import run_post_publish_engagement

                ch_root = json.loads((PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8"))
                res["engagement"] = run_post_publish_engagement(
                    plat, str(remote_id), ch_id, prefix, bundle, ch_root, load_editorial_rules()
                )
            except Exception as eng_exc:
                res["engagement"] = {"status": "comment_error", "error": str(eng_exc)}
            _record_publish_history(
                {
                    "publishedAt": datetime.now().isoformat(),
                    "channelId": ch_id,
                    "platform": plat,
                    "date": date_str,
                    "slot": slot_str,
                    "episodeId": ep_id,
                    "title": raw_title,
                    "titleNorm": norm_title,
                    "mp4Sha256": mp4_sha,
                    "remoteId": remote_id,
                }
            )
        if not dry_run:
            report_path.write_text(
                json.dumps(
                    {
                        "channelId": ch_id,
                        "bundle": str(bundle_path),
                        "audienceLock": audience_lock,
                        "results": results,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

    cleaned: list[str] = []
    cleanup_mode = "recycle_bin" if use_recycle_bin else "permanent_delete"
    if cleanup and not dry_run and results and all(r.get("status") == "published" for r in results):
        cleaned = cleanup_bundle_artifacts(bundle, bundle_path=bundle_path, use_recycle_bin=use_recycle_bin)
        if cleaned:
            dest_label = "Recycle Bin" if use_recycle_bin else "disk"
            print(f"[{ch_id}] Cleaned {len(cleaned)} video, review JSONs, & supporting artifact(s) to {dest_label}", file=sys.stderr)

    out: dict[str, Any] = {
        "channelId": ch_id,
        "bundle": str(bundle_path),
        "audienceLock": audience_lock,
        "results": results,
    }
    if cleaned:
        out["cleanupMode"] = cleanup_mode
        out["recycledFiles"] = cleaned
        out["cleanedFiles"] = cleaned
    return out


def check_credentials_status(channels_cfg: dict[str, Any]) -> dict[str, Any]:
    """Report ready/missing credential env var names (never printing secret values)."""
    has_yt_client = bool(os.environ.get("YT_CLIENT_ID", "").strip() and os.environ.get("YT_CLIENT_SECRET", "").strip())
    ig_mode = os.environ.get("IG_UPLOAD_MODE", "ngrok").strip().lower() or "ngrok"
    status: dict[str, Any] = {
        "igUploadMode": ig_mode,
        "hasNgrokAuthtoken": bool(os.environ.get("NGROK_AUTHTOKEN", "").strip()),
        "hasYoutubeOAuthClient": has_yt_client,
        "channels": {},
    }
    for ch_id, ch in channels_cfg.items():
        prefix = ch["envPrefix"]
        target_platforms = ch.get("platforms", ["youtube", "instagram", "facebook"])
        yt_missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", f"YT_REFRESH_TOKEN_{prefix}") if not os.environ.get(k, "").strip()]
        ig_missing = [k for k in (f"IG_USER_ID_{prefix}", f"IG_ACCESS_TOKEN_{prefix}") if not os.environ.get(k, "").strip()]
        fb_missing = [k for k in (f"FB_PAGE_ID_{prefix}", f"FB_PAGE_TOKEN_{prefix}") if not os.environ.get(k, "").strip()]
        status["channels"][ch_id] = {
            "displayName": ch.get("displayName"),
            "youtube": "ready" if not yt_missing else f"missing:{','.join(yt_missing)}",
            "instagram": "ready" if not ig_missing else ("not_configured" if "instagram" not in target_platforms else f"missing:{','.join(ig_missing)}"),
            "facebook": "ready" if not fb_missing else ("not_configured" if "facebook" not in target_platforms else f"missing:{','.join(fb_missing)}"),
        }
    return status


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload rendered Shorts/Reels bundles to YT, IG (ngrok), and FB")
    parser.add_argument("--bundle", help="Path to a single *.publish.json bundle")
    parser.add_argument("--date", help="Publish all *.publish.json bundles inside out/daily/<YYYY-MM-DD>/")
    parser.add_argument("--slot", default="", help="Optional schedule slot subfolder (e.g. 'morning' or 'evening')")
    parser.add_argument("--dry-run", action="store_true", help="Inspect credentials & metadata without posting")
    parser.add_argument("--force", action="store_true", help="Re-upload even if .publish-report.json already marks a platform published")
    parser.add_argument(
        "--require-review",
        action="store_true",
        help="Enforce editorial_rules, approved 2-round .script-review.json, and hash-locked .visual-review.json before uploading",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Enabled by default after all platforms publish: move MP4 & all supporting files (cover PNG, props, frames, WAVs) to Recycle Bin",
    )
    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        help="Opt out of automatic post-publish Recycle Bin cleanup (debugging only)",
    )
    parser.add_argument("--check-credentials", action="store_true", help="Check configured channels without printing secrets")
    parser.add_argument("--test-ngrok-server", action="store_true", help="Smoke-test local RangeHTTP + ngrok tunnel only")
    args = parser.parse_args()

    if not args.bundle and not args.date and not args.check_credentials:
        parser.error("Provide --bundle, --date, or --check-credentials")

    load_dotenv()

    if args.check_credentials:
        channels_cfg = json.loads((PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8"))["channels"]
        print(json.dumps(check_credentials_status(channels_cfg), indent=2))
        return

    if args.test_ngrok_server:
        bpath = pathlib.Path(args.bundle or ".")
        srv, url, ng = start_ngrok_media_server(bpath.parent, bpath.name)
        print(f"ngrok media URL active: {url}")
        srv.shutdown()
        srv.server_close()
        try:
            ng.disconnect(url.rsplit("/", 1)[0])
        except Exception:
            pass
        return

    channels_cfg = json.loads((PROJECT_ROOT / "automation" / "config" / "channels.json").read_text(encoding="utf-8"))["channels"]

    rules = load_editorial_rules()
    cleanup_flag = (not args.no_cleanup) and (
        bool(args.cleanup) or bool(rules.get("publishing", {}).get("requireCleanupAfterPublish", True))
    )

    if not args.dry_run:
        _acquire_publish_lock()
    try:
        if args.date:
            day_dir = PROJECT_ROOT / "out" / "daily" / args.date
            if args.slot:
                day_dir = day_dir / args.slot
            raw_bundles = sorted(day_dir.rglob("*.publish.json"))
            if not raw_bundles:
                print(f"No *.publish.json bundles found in {day_dir}", file=sys.stderr)
                raise SystemExit(1)
            per_channel: dict[str, pathlib.Path] = {}
            for cand in raw_bundles:
                try:
                    meta = json.loads(cand.read_text(encoding="utf-8"))
                    cid = str(meta.get("channelId", "")).strip()
                except Exception:
                    cid = ""
                if not cid:
                    continue
                if cid not in per_channel:
                    per_channel[cid] = cand
                else:
                    prev = per_channel[cid]
                    prev_rep = prev.with_name(prev.name.replace(".publish.json", ".publish-report.json"))
                    cand_rep = cand.with_name(cand.name.replace(".publish.json", ".publish-report.json"))
                    if cand_rep.exists() and not prev_rep.exists():
                        per_channel[cid] = cand
                    elif not prev_rep.exists() and cand.stat().st_mtime > prev.stat().st_mtime:
                        per_channel[cid] = cand
            bundles = [per_channel[k] for k in sorted(per_channel.keys())]
            all_reports = [
                publish_bundle(
                    bp,
                    channels_cfg,
                    args.dry_run,
                    force=args.force,
                    require_review=args.require_review,
                    cleanup=cleanup_flag,
                )
                for bp in bundles
            ]
            print(json.dumps(all_reports, indent=2))
            if any(r.get("status") == "error" for rep in all_reports for r in rep.get("results", [])):
                raise SystemExit(1)
            return

        bundle_path = pathlib.Path(args.bundle)
        report = publish_bundle(
            bundle_path,
            channels_cfg,
            args.dry_run,
            force=args.force,
            require_review=args.require_review,
            cleanup=cleanup_flag,
        )
        print(json.dumps(report, indent=2))
        if any(r.get("status") == "error" for r in report.get("results", [])):
            raise SystemExit(1)
    finally:
        if not args.dry_run:
            _release_publish_lock()

    if (cleanup_flag is not False) and not args.dry_run:
        pruned = prune_past_dates()
        if pruned:
            print(f"[CLEANUP] Automatically pruned past-date directories: {pruned}", file=sys.stderr)


if __name__ == "__main__":
    main()
