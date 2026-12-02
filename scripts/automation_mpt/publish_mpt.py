#!/usr/bin/env python3
"""Isolated Multi-Platform Publisher for Hidden Ledger, Cold Case History, and Niti Vault."""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import datetime
import functools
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
from typing import Any, Callable, TypeVar

import requests

_MPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_MPT_DIR) not in sys.path:
    sys.path.insert(0, str(_MPT_DIR))

from llm_review_mpt import verify_script_review_artifact, verify_visual_review_artifact
from validate_episode_mpt import (
    PROJECT_ROOT,
    compute_file_sha256,
    find_banned_sfx_reason,
    load_rules,
    validate_episode_data,
)
from yt_auth_mpt import load_channels_cfg, load_dotenv

T = TypeVar("T")
PUBLISH_LOCK_PATH = PROJECT_ROOT / "automation_mpt" / "state" / "publish.lock"
PUBLISH_HISTORY_PATH = PROJECT_ROOT / "automation_mpt" / "state" / "publish-history.json"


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
                info = json.loads(PUBLISH_LOCK_PATH.read_text(encoding="utf-8-sig"))
                age = time.time() - float(info.get("startedAt", 0.0))
                old_pid = int(info.get("pid", 0))
                if age > max_age_sec or not _pid_alive(old_pid):
                    PUBLISH_LOCK_PATH.unlink(missing_ok=True)
                    continue
            except Exception:
                PUBLISH_LOCK_PATH.unlink(missing_ok=True)
                continue
            raise RuntimeError(
                f"Another publish_mpt.py instance is already running ({PUBLISH_LOCK_PATH}); aborting to prevent duplicate uploads."
            )


def _release_publish_lock() -> None:
    PUBLISH_LOCK_PATH.unlink(missing_ok=True)


def _load_publish_history() -> list[dict[str, Any]]:
    if not PUBLISH_HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(PUBLISH_HISTORY_PATH.read_text(encoding="utf-8-sig"))
        return [e for e in data.get("uploads", []) if isinstance(e, dict)]
    except Exception:
        return []


def _record_publish_history(entry: dict[str, Any]) -> None:
    PUBLISH_HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = _load_publish_history()
    rows.append(entry)
    PUBLISH_HISTORY_PATH.write_text(json.dumps({"uploads": rows[-500:]}, indent=2), encoding="utf-8")


def retry_call(fn: Callable[[], T], attempts: int = 3, base_delay: float = 3.0) -> T:
    last_err: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:
            last_err = exc
            if i == attempts - 1:
                raise
            time.sleep(base_delay * (2 ** i))
    assert last_err is not None
    raise last_err


def env_for_channel(prefix: str, key: str) -> str:
    return os.environ.get(f"{key}_{prefix}", "").strip()


class RangeHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP/1.1 handler supporting Byte-Range requests required by Meta video crawler."""

    def log_message(self, format: str, *args: Any) -> None:
        return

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


NGROK_STATE_PATH = PROJECT_ROOT / "automation_mpt" / "state" / "ngrok-state.json"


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
            json.dumps({"activeIndex": idx, "updatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat()}, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def start_ngrok_media_server(serve_dir: pathlib.Path, mp4_name: str) -> tuple[ThreadingHTTPServer, str, Any]:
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
                except Exception:
                    pass
                conf.get_default().auth_token = token
            tunnel = ngrok.connect(port, bind_tls=True)
            _save_ngrok_active_index(idx)
            public_url = tunnel.public_url.replace("http://", "https://").rstrip("/")
            return server, f"{public_url}/{mp4_name}", ngrok
        except Exception as exc:
            last_err = exc
            print(f"[ngrok] Token #{idx+1} failed ({exc}); switching to next auth token in pool...")
            try:
                ngrok.kill()
            except Exception:
                pass

    server.shutdown()
    server.server_close()
    raise RuntimeError(f"All ngrok auth tokens in pool failed. Last error: {last_err}")


def upload_youtube(bundle: dict[str, Any], channel_cfg: dict[str, Any], prefix: str, dry_run: bool) -> dict[str, Any]:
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
    title = str(meta["title"]).strip()[:100]
    if "#shorts" not in title.lower() and len(title) <= 92:
        title = f"{title} #Shorts"

    is_synth = bool(meta.get("containsSyntheticMedia", bundle.get("isAiVisual", True)))
    if dry_run:
        return {
            "platform": "youtube",
            "status": "dry_run_ready",
            "title": title,
            "categoryId": str(meta.get("categoryId") or channel_cfg.get("youtubeCategoryId", "27")),
            "containsSyntheticMedia": is_synth,
        }

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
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
    body: dict[str, Any] = {
        "snippet": {
            "title": title,
            "description": str(meta["description"]).strip(),
            "tags": [h.lstrip("#") for h in meta.get("hashtags", [])][:15],
            "categoryId": str(meta.get("categoryId") or channel_cfg.get("youtubeCategoryId", "27")),
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": is_synth,
        },
    }

    def _do_upload(upload_body: dict[str, Any]) -> dict[str, Any]:
        media = MediaFileUpload(bundle["mp4Path"], chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
        req = yt.videos().insert(part="snippet,status", body=upload_body, media_body=media)
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        return resp

    try:
        resp = retry_call(lambda: _do_upload(body), attempts=3, base_delay=4.0)
    except HttpError as err:
        if "containsSyntheticMedia" in str(err):
            body_fallback = {"snippet": body["snippet"], "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
            resp = retry_call(lambda: _do_upload(body_fallback), attempts=2, base_delay=3.0)
        else:
            raise

    return {
        "platform": "youtube",
        "status": "published",
        "videoId": resp.get("id"),
        "containsSyntheticMedia": is_synth,
    }


def upload_facebook_reel(bundle: dict[str, Any], prefix: str, dry_run: bool) -> dict[str, Any]:
    page_id = env_for_channel(prefix, "FB_PAGE_ID")
    page_token = env_for_channel(prefix, "FB_PAGE_TOKEN")
    if not (page_id and page_token):
        return {
            "platform": "facebook",
            "status": "skipped_missing_credentials",
            "neededEnv": [f"FB_PAGE_ID_{prefix}", f"FB_PAGE_TOKEN_{prefix}"],
        }

    dur = float(bundle.get("durationSec", 0.0) or 0.0)
    if dur > 89.0:
        raise RuntimeError(f"Facebook Reels hard max is 90s; bundle duration is {dur:.2f}s")

    meta = bundle["platforms"]["facebook"]
    if dry_run:
        return {"platform": "facebook", "status": "dry_run_ready", "pageId": page_id, "durationSec": dur}

    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"

    def _start() -> dict[str, Any]:
        res = requests.post(
            f"https://graph.facebook.com/{ver}/{page_id}/video_reels",
            data={"upload_phase": "start", "access_token": page_token},
            timeout=30,
        ).json()
        if "error" in res or "video_id" not in res:
            raise RuntimeError(f"FB Reel start failed: {res}")
        return res

    start_res = retry_call(_start)
    video_id = start_res["video_id"]
    upload_url = start_res["upload_url"]

    mp4_path = pathlib.Path(bundle["mp4Path"])
    fsize = mp4_path.stat().st_size

    def _transfer() -> None:
        with mp4_path.open("rb") as fh:
            up_res = requests.post(
                upload_url,
                headers={"Authorization": f"OAuth {page_token}", "offset": "0", "file_size": str(fsize)},
                data=fh,
                timeout=180,
            ).json()
        if not up_res.get("success", True) or "error" in up_res:
            raise RuntimeError(f"FB Reel transfer failed: {up_res}")

    retry_call(_transfer, attempts=3, base_delay=4.0)

    fin_payload: dict[str, Any] = {
        "upload_phase": "finish",
        "video_id": video_id,
        "video_state": "PUBLISHED",
        "description": str(meta["description"]).strip(),
        "access_token": page_token,
    }
    if meta.get("title"):
        fin_payload["title"] = str(meta["title"]).strip()[:255]

    def _finish() -> dict[str, Any]:
        res = requests.post(
            f"https://graph.facebook.com/{ver}/{page_id}/video_reels",
            data=fin_payload,
            timeout=30,
        ).json()
        if "error" in res:
            raise RuntimeError(f"FB Reel finish failed: {res}")
        return res

    fin_res = retry_call(_finish)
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

    mode = os.environ.get("IG_UPLOAD_MODE", "ngrok").strip().lower() or "ngrok"
    fallback_ngrok = os.environ.get("IG_RESUMABLE_FALLBACK_NGROK", "true").strip().lower() == "true"
    fallback_resumable = os.environ.get("IG_NGROK_FALLBACK_RESUMABLE", "true").strip().lower() == "true"
    meta = bundle["platforms"]["instagram"]

    if dry_run:
        return {"platform": "instagram", "status": "dry_run_ready", "mode": mode, "igUserId": ig_user_id}

    ver = os.environ.get("META_GRAPH_VERSION", "v22.0").strip() or "v22.0"
    mp4_path = pathlib.Path(bundle["mp4Path"])
    caption = str(meta["caption"]).strip()[:2200]

    def _run_resumable() -> dict[str, Any]:
        init_res = retry_call(
            lambda: requests.post(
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
        )
        if "error" in init_res or "id" not in init_res:
            raise RuntimeError(f"IG resumable container init failed: {init_res}")
        cid = init_res["id"]
        up_uri = init_res.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{ver}/{cid}"
        fsize = mp4_path.stat().st_size

        def _rupload() -> None:
            with mp4_path.open("rb") as fh:
                up_res = requests.post(
                    up_uri,
                    headers={
                        "Authorization": f"OAuth {ig_token}",
                        "offset": "0",
                        "file_size": str(fsize),
                        "Content-Type": "application/octet-stream",
                    },
                    data=fh,
                    timeout=180,
                ).json()
            if not up_res.get("success", False):
                raise RuntimeError(f"IG rupload failed: {up_res}")

        retry_call(_rupload, attempts=3, base_delay=4.0)
        _poll_ig_container(ver, cid, ig_token)
        pub_res = retry_call(
            lambda: requests.post(
                f"https://graph.facebook.com/{ver}/{ig_user_id}/media_publish",
                data={"creation_id": cid, "access_token": ig_token},
                timeout=30,
            ).json()
        )
        if "error" in pub_res or "id" not in pub_res:
            raise RuntimeError(f"IG media_publish failed: {pub_res}")
        return {"platform": "instagram", "status": "published", "transport": "rupload", "mediaId": pub_res.get("id")}

    def _run_ngrok() -> dict[str, Any]:
        server = None
        ngrok_mod = None
        media_url = ""
        try:
            server, media_url, ngrok_mod = start_ngrok_media_server(mp4_path.parent, mp4_path.name)
            probe = requests.head(media_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12, allow_redirects=True)
            ctype = probe.headers.get("Content-Type", "").lower()
            if probe.status_code != 200 or "video/" not in ctype:
                raise RuntimeError(f"ngrok probe returned error (status={probe.status_code}, ctype={ctype!r})")

            init_res = retry_call(
                lambda: requests.post(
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
            )
            if "error" in init_res or "id" not in init_res:
                raise RuntimeError(f"IG ngrok container init failed: {init_res}")
            cid = init_res["id"]

            _poll_ig_container(ver, cid, ig_token)
            pub_res = retry_call(
                lambda: requests.post(
                    f"https://graph.facebook.com/{ver}/{ig_user_id}/media_publish",
                    data={"creation_id": cid, "access_token": ig_token},
                    timeout=30,
                ).json()
            )
            if "error" in pub_res or "id" not in pub_res:
                raise RuntimeError(f"IG media_publish failed: {pub_res}")
            return {"platform": "instagram", "status": "published", "transport": "ngrok", "mediaId": pub_res.get("id")}
        finally:
            if server is not None:
                server.shutdown()
                server.server_close()
            if ngrok_mod is not None and media_url:
                try:
                    ngrok_mod.disconnect(media_url.rsplit("/", 1)[0])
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
    raw = str(raw_path or "").strip()
    if not raw:
        return None
    p = pathlib.Path(raw)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    return p


def _resolve_episode_path(bundle: dict[str, Any], bundle_path: pathlib.Path | None = None) -> pathlib.Path | None:
    explicit = _resolve_bundle_file(str(bundle.get("episodePath", "")))
    if explicit and explicit.exists():
        return explicit

    date_str = str(bundle.get("date", "")).strip()
    ch_id = str(bundle.get("channelId", "")).strip()
    ep_id = str(bundle.get("episodeId", "")).strip()

    candidates: list[pathlib.Path] = []
    if date_str and ch_id:
        slot = str(bundle.get("slot", "")).strip() or (bundle_path.parent.name if bundle_path and bundle_path.parent.name in ("morning", "evening") else "")
        if slot:
            candidates.append(PROJECT_ROOT / "automation_mpt" / "episodes" / date_str / slot / f"{ch_id}.episode.json")
        candidates.append(PROJECT_ROOT / "automation_mpt" / "episodes" / date_str / f"{ch_id}.episode.json")

    for cand in candidates:
        if cand.exists():
            try:
                if not ep_id or json.loads(cand.read_text(encoding="utf-8-sig")).get("episodeId") == ep_id:
                    return cand
            except Exception:
                pass

    if ep_id:
        for base_dir in (PROJECT_ROOT / "automation_mpt" / "episodes", PROJECT_ROOT / "automation_mpt" / "examples"):
            if not base_dir.exists():
                continue
            for cand in sorted(base_dir.rglob("*.episode.json")):
                try:
                    if json.loads(cand.read_text(encoding="utf-8-sig")).get("episodeId") == ep_id:
                        return cand
                except Exception:
                    continue
    return None


def _check_production_gates(bundle: dict[str, Any], bundle_path: pathlib.Path | None = None) -> tuple[bool, str]:
    rules = load_rules()
    mp4_path = _resolve_bundle_file(str(bundle.get("mp4Path", "")))
    if not mp4_path or not mp4_path.exists():
        return False, "Missing mp4Path file on disk"

    props_path = _resolve_bundle_file(str(bundle.get("propsPath", ""))) or mp4_path.with_name(mp4_path.stem + ".props.json")
    if not props_path.exists():
        return False, f"Rendered props JSON missing ({props_path.name})"

    props = json.loads(props_path.read_text(encoding="utf-8-sig"))
    hard_max = float(rules.get("duration", {}).get("hardMaxSec", 80.0))
    dur_s = float(props.get("durationSec", bundle.get("durationSec", 0.0)) or 0.0)
    if dur_s <= 0.0 or dur_s > hard_max:
        return False, f"Duration {dur_s:.2f}s violates (0s, {hard_max:.0f}s] guardrail"

    for sfx in props.get("sfxCues", []):
        sf = str(sfx.get("file", "")).strip()
        if sf:
            reason = find_banned_sfx_reason(sf, rules)
            if reason:
                return False, f"Publish blocked due to forbidden SFX in {props_path.name}: {reason}"

    ep_path = _resolve_episode_path(bundle, bundle_path)
    if not ep_path or not ep_path.exists():
        return False, f"Source episode manifest not found for {bundle.get('episodeId')!r}"

    episode = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    val_errs = validate_episode_data(episode, rules)
    if val_errs:
        return False, f"Publish blocked by editorial_rules_mpt validation: {val_errs[0]}"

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
        op.wFunc = 3
        op.pFrom = ctypes.cast(buf, wintypes.LPCWSTR)
        op.pTo = None
        op.fFlags = 0x0040 | 0x0010 | 0x0004 | 0x0400
        op.fAnyOperationsAborted = False
        op.hNameMappings = None
        op.lpszProgressTitle = None
        rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if rc == 0 and not op.fAnyOperationsAborted and not resolved.exists():
            return True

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
            raise RuntimeError(f"Failed moving {raw!r} to Recycle Bin (rc={rc})")
        return True

    if resolved.is_dir():
        shutil.rmtree(resolved, ignore_errors=False)
    else:
        resolved.unlink()
    return True


def prune_past_dates(keep_date: str | None = None, use_recycle_bin: bool = True) -> list[str]:
    """Prune any past date folders (YYYY-MM-DD strictly < today) from out/mpt-daily and automation_mpt/episodes."""
    if not keep_date:
        keep_date = datetime.datetime.now().strftime("%Y-%m-%d")
    pruned: list[str] = []
    targets = [
        PROJECT_ROOT / "out" / "mpt-daily",
        PROJECT_ROOT / "automation_mpt" / "episodes",
    ]
    for base in targets:
        if not base.exists():
            continue
        for child in list(base.iterdir()):
            if child.is_dir() and len(child.name) == 10 and child.name < keep_date:
                try:
                    datetime.date.fromisoformat(child.name)
                    if move_to_recycle_bin(child, use_recycle_bin=use_recycle_bin):
                        pruned.append(str(child))
                except ValueError:
                    pass
    return pruned


def cleanup_bundle_artifacts(
    bundle: dict[str, Any], bundle_path: pathlib.Path | None = None, use_recycle_bin: bool = True
) -> list[str]:
    removed: list[str] = []
    mp4_p = _resolve_bundle_file(str(bundle.get("mp4Path", "")))
    if mp4_p:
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

        # Associated review and critique JSONs for this video
        for f in [
            mp4_p.with_name(mp4_p.stem + ".visual-review.json"),
            mp4_p.with_name(mp4_p.stem + ".visual-critique.json"),
            mp4_p.with_name(mp4_p.stem + ".visual-session.json"),
            mp4_p.with_name(mp4_p.stem + ".props.json"),
        ]:
            if f.exists() and move_to_recycle_bin(f, use_recycle_bin=use_recycle_bin):
                removed.append(str(f))

    for key in ("coverPath", "propsPath", "workDir"):
        p = _resolve_bundle_file(str(bundle.get(key, "")))
        if p and p.exists() and move_to_recycle_bin(p, use_recycle_bin=use_recycle_bin):
            removed.append(str(p))

    # Clean bundle JSON and publish report JSON
    if bundle_path and bundle_path.exists():
        report_p = bundle_path.with_name(bundle_path.name.replace(".publish.json", ".publish-report.json"))
        if report_p.exists() and move_to_recycle_bin(report_p, use_recycle_bin=use_recycle_bin):
            removed.append(str(report_p))
        if move_to_recycle_bin(bundle_path, use_recycle_bin=use_recycle_bin):
            removed.append(str(bundle_path))

    # Clean source episode and script review artifacts for this channel
    ep_p = _resolve_episode_path(bundle, bundle_path)
    if ep_p and ep_p.exists():
        ep_dir = ep_p.parent
        ch_id = str(bundle.get("channelId", "")).strip()
        patterns = [f"{ep_p.stem.split('.')[0]}*"]
        if ch_id:
            patterns.append(f"{ch_id}*")
        for pat in patterns:
            for f in list(ep_dir.glob(pat)):
                if f.is_file() and move_to_recycle_bin(f, use_recycle_bin=use_recycle_bin):
                    removed.append(str(f))
        # If episode directory is now empty, prune it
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

    # Clean slot directory in out/mpt-daily if no remaining .publish.json files
    if bundle_path:
        slot_dir = bundle_path.parent
        rem_pub = list(slot_dir.glob("*.publish.json"))
        if not rem_pub:
            for orphan in list(slot_dir.glob("*.json")) + list(slot_dir.glob("*.png")):
                if move_to_recycle_bin(orphan, use_recycle_bin=use_recycle_bin):
                    removed.append(str(orphan))
            work_d = slot_dir / "work"
            if work_d.exists() and not any(work_d.iterdir()):
                try:
                    work_d.rmdir()
                except OSError:
                    pass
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

    return removed


def publish_bundle(
    bundle_path: pathlib.Path,
    channels_cfg: dict[str, Any],
    dry_run: bool,
    force: bool = False,
    require_review: bool = False,
    cleanup: bool | None = None,
) -> dict[str, Any]:
    rules = load_rules()
    if cleanup is None:
        cleanup = bool(rules.get("publishing", {}).get("requireCleanupAfterPublish", True))
    bundle = json.loads(bundle_path.read_text(encoding="utf-8-sig"))
    ch_id = bundle["channelId"]
    ch_cfg = channels_cfg[ch_id]
    prefix = ch_cfg["envPrefix"]
    report_path = bundle_path.with_name(bundle_path.name.replace(".publish.json", ".publish-report.json"))
    audience_lock = {
        "youtubeSelfDeclaredMadeForKids": False,
        "containsSyntheticMedia": bool(bundle.get("isAiVisual", True)),
    }

    prior_by_platform: dict[str, dict[str, Any]] = {}
    if not dry_run and not force and report_path.exists():
        try:
            prior = json.loads(report_path.read_text(encoding="utf-8-sig"))
            for item in prior.get("results", []):
                if isinstance(item, dict) and item.get("platform"):
                    prior_by_platform[item["platform"]] = item
        except Exception:
            prior_by_platform = {}

    mp4_path = _resolve_bundle_file(str(bundle.get("mp4Path", "")))
    mp4_sha = compute_file_sha256(mp4_path) if (mp4_path and mp4_path.exists()) else ""
    date_str = str(bundle.get("date", "")).strip()
    slot_str = str(bundle.get("slot", "")).strip()
    ep_id = str(bundle.get("episodeId", "")).strip()
    history_rows = _load_publish_history() if not force else []

    target_plats = ch_cfg.get("platforms", ["youtube", "instagram", "facebook"])
    all_already_published = (
        not dry_run
        and not force
        and all(prior_by_platform.get(p, {}).get("status") == "published" for p in target_plats)
    )

    if require_review and not all_already_published:
        ok, review_info = _check_production_gates(bundle, bundle_path)
        if not ok:
            if dry_run:
                print(f"[{ch_id}] [DRY-RUN WARN] {review_info}", file=sys.stderr)
            else:
                return {
                    "channelId": ch_id,
                    "bundle": str(bundle_path),
                    "audienceLock": audience_lock,
                    "results": [{"platform": p, "status": "error", "error": review_info} for p in target_plats],
                }

    results: list[dict[str, Any]] = []
    for plat in target_plats:
        prev = prior_by_platform.get(plat)
        if not dry_run and not force and prev and prev.get("status") == "published":
            results.append(prev)
            continue

        # Cross-episode duplicate guard (video hash OR normalized title)
        raw_title = str((bundle.get("seo") or {}).get("youtube", {}).get("title") or bundle.get("topicTitle") or bundle.get("title") or "").strip()
        norm_title = re.sub(r"[^a-z0-9]+", " ", raw_title.lower().replace("#shorts", "")).strip()
        dup_hash = (
            next(
                (
                    h
                    for h in history_rows
                    if h.get("channelId") == ch_id
                    and h.get("platform") == plat
                    and (
                        (mp4_sha and h.get("mp4Sha256") == mp4_sha)
                        or (norm_title and str(h.get("titleNorm", "")).strip() == norm_title)
                    )
                ),
                None,
            )
            if not force
            else None
        )
        if dup_hash is not None:
            results.append(
                {
                    "platform": plat,
                    "status": "skipped_duplicate_video_or_title",
                    "previousEpisodeId": dup_hash.get("episodeId"),
                    "previousDate": dup_hash.get("date"),
                }
            )
            continue

        try:
            if plat == "youtube":
                res = upload_youtube(bundle, ch_cfg, prefix, dry_run)
            elif plat == "instagram":
                res = upload_instagram_reel(bundle, prefix, dry_run)
            elif plat == "facebook":
                res = upload_facebook_reel(bundle, prefix, dry_run)
            else:
                res = {"platform": plat, "status": "error", "error": f"Unknown platform {plat}"}
        except Exception as exc:
            res = {"platform": plat, "status": "error", "error": str(exc)}
        results.append(res)
        if not dry_run:
            if res.get("status") == "published":
                remote_id = str(res.get("videoId") or res.get("mediaId") or "")
                try:
                    auto_dir = str(PROJECT_ROOT / "scripts" / "automation")
                    if auto_dir not in sys.path:
                        sys.path.insert(0, auto_dir)
                    from engagement import run_post_publish_engagement

                    ch_root = json.loads((PROJECT_ROOT / "automation_mpt" / "config" / "channels_mpt.json").read_text(encoding="utf-8-sig"))
                    res["engagement"] = run_post_publish_engagement(
                        plat, remote_id, ch_id, prefix, bundle, ch_root, load_rules()
                    )
                except Exception as eng_exc:
                    res["engagement"] = {"status": "comment_error", "error": str(eng_exc)}
                _record_publish_history(
                    {
                        "publishedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "channelId": ch_id,
                        "platform": plat,
                        "date": date_str,
                        "slot": slot_str,
                        "episodeId": ep_id,
                        "mp4Sha256": mp4_sha,
                        "remoteId": res.get("videoId") or res.get("mediaId"),
                    }
                )
                history_rows.append(
                    {
                        "channelId": ch_id,
                        "platform": plat,
                        "date": date_str,
                        "slot": slot_str,
                        "episodeId": ep_id,
                        "title": raw_title,
                        "titleNorm": norm_title,
                        "mp4Sha256": mp4_sha,
                    }
                )
            report_path.write_text(
                json.dumps({"channelId": ch_id, "bundle": str(bundle_path), "audienceLock": audience_lock, "results": results}, indent=2),
                encoding="utf-8",
            )
            time.sleep(1.0)

    cleaned: list[str] = []
    if cleanup and not dry_run and results and all(r.get("status") == "published" for r in results):
        cleaned = cleanup_bundle_artifacts(bundle, bundle_path=bundle_path, use_recycle_bin=True)

    out: dict[str, Any] = {"channelId": ch_id, "bundle": str(bundle_path), "audienceLock": audience_lock, "results": results}
    if cleaned:
        out["cleanupMode"] = "recycle_bin"
        out["recycledFiles"] = cleaned
    return out


def check_credentials_status(channels_cfg: dict[str, Any]) -> dict[str, Any]:
    has_yt_client = bool(os.environ.get("YT_CLIENT_ID", "").strip() and os.environ.get("YT_CLIENT_SECRET", "").strip())
    ig_mode = os.environ.get("IG_UPLOAD_MODE", "ngrok").strip().lower() or "ngrok"
    status: dict[str, Any] = {
        "igUploadMode": ig_mode,
        "hasNgrokAuthtoken": bool(os.environ.get("NGROK_AUTHTOKEN", "").strip()),
        "hasSharedYoutubeOAuthClient": has_yt_client,
        "channels": {},
    }
    for ch_id, ch in channels_cfg.items():
        prefix = ch["envPrefix"]
        yt_missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", f"YT_REFRESH_TOKEN_{prefix}") if not os.environ.get(k, "").strip()]
        ig_missing = [k for k in (f"IG_USER_ID_{prefix}", f"IG_ACCESS_TOKEN_{prefix}") if not os.environ.get(k, "").strip()]
        fb_missing = [k for k in (f"FB_PAGE_ID_{prefix}", f"FB_PAGE_TOKEN_{prefix}") if not os.environ.get(k, "").strip()]
        status["channels"][ch_id] = {
            "displayName": ch.get("displayName"),
            "youtubeChannelName": ch.get("youtubeChannelName"),
            "facebookPageName": ch.get("facebookPageName"),
            "instagramUsername": ch.get("instagramUsername"),
            "youtube": "ready" if not yt_missing else f"missing:{','.join(yt_missing)}",
            "instagram": "ready" if not ig_missing else f"missing:{','.join(ig_missing)}",
            "facebook": "ready" if not fb_missing else f"missing:{','.join(fb_missing)}",
        }
    return status


def main() -> None:
    load_dotenv()
    channels_cfg = load_channels_cfg()

    parser = argparse.ArgumentParser(description="Upload MPT Shorts/Reels bundles to YT, IG, and FB")
    parser.add_argument("--bundle", help="Path to a single *.publish.json bundle")
    parser.add_argument("--date", help="Publish all *.publish.json bundles inside out/mpt-daily/<YYYY-MM-DD>/")
    parser.add_argument("--slot", default="", choices=["", "morning", "evening"], help="Slot subfolder")
    parser.add_argument("--channel", default="", choices=[""] + list(channels_cfg.keys()), help="Optional filter to publish only 1 channel")
    parser.add_argument("--dry-run", action="store_true", help="Inspect credentials & metadata without posting")
    parser.add_argument("--force", action="store_true", help="Re-upload even if already published")
    parser.add_argument("--require-review", action="store_true", help="Enforce editorial_rules_mpt, script-review, and visual-review locks")
    parser.add_argument("--cleanup", dest="cleanup", action="store_true", default=None, help="Move video & intermediates to Recycle Bin after all platforms succeed")
    parser.add_argument("--no-cleanup", dest="cleanup", action="store_false", help="Retain files on disk after publishing")
    parser.add_argument("--check-credentials", action="store_true", help="Report credential readiness without printing secrets")
    args = parser.parse_args()

    if args.check_credentials:
        print(json.dumps(check_credentials_status(channels_cfg), indent=2))
        return

    bundles: list[pathlib.Path] = []
    if args.bundle:
        bundles.append(pathlib.Path(args.bundle))
    elif args.date:
        base_dir = PROJECT_ROOT / "out" / "mpt-daily" / args.date
        if args.slot:
            base_dir = base_dir / args.slot
        discovered = sorted(base_dir.glob("*.publish.json"))
        # Strictly enforce at most 1 bundle per channelId per slot run (prefer report-backed or newest mtime)
        per_channel: dict[str, pathlib.Path] = {}
        for cand in discovered:
            try:
                meta = json.loads(cand.read_text(encoding="utf-8-sig"))
                cid = str(meta.get("channelId", "")).strip()
            except Exception:
                cid = ""
            if args.channel and cid != args.channel:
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
                print(
                    f"[{cid}] Duplicate bundle ignored for slot {args.date}/{args.slot or '-'}: keeping {per_channel[cid].name}",
                    file=sys.stderr,
                )
        bundles = [per_channel[k] for k in sorted(per_channel.keys())]
    else:
        print("ERROR: Pass --bundle, --date, or --check-credentials", file=sys.stderr)
        raise SystemExit(1)

    if args.bundle and args.channel:
        meta = json.loads(bundles[0].read_text(encoding="utf-8-sig"))
        if meta.get("channelId") != args.channel:
            print(f"ERROR: Bundle channelId is {meta.get('channelId')!r}, not {args.channel!r}", file=sys.stderr)
            raise SystemExit(1)

    if not bundles:
        print("ERROR: No *.publish.json bundles found", file=sys.stderr)
        raise SystemExit(2)

    all_reports = []
    has_err = False
    if not args.dry_run:
        _acquire_publish_lock()
    try:
        for b in bundles:
            rep = publish_bundle(
                bundle_path=b,
                channels_cfg=channels_cfg,
                dry_run=args.dry_run,
                force=args.force,
                require_review=args.require_review,
                cleanup=args.cleanup,
            )
            all_reports.append(rep)
            if any(r.get("status") == "error" for r in rep["results"]):
                has_err = True
    finally:
        if not args.dry_run:
            _release_publish_lock()

    if (args.cleanup is not False) and not args.dry_run:
        pruned = prune_past_dates()
        if pruned:
            print(f"[CLEANUP] Automatically pruned past-date directories: {pruned}", file=sys.stderr)

    print(json.dumps(all_reports, indent=2))
    if has_err:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
