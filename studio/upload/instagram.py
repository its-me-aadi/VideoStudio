
"""Upload a local MP4 to Instagram as a Reel.

The original video is never modified.
A temporary Instagram-optimised copy is created using FFmpeg.

Story metadata can be loaded directly from stories/<story>.py.

Env vars (put in .env):
  IG_ACCESS_TOKEN   required
  IG_USER_ID        optional, found from token if missing
  IG_GRAPH_HOST     optional, default graph.facebook.com
  IG_API_VERSION    optional, default v25.0

Requirements:
  pip install requests python-dotenv
  FFmpeg installed and available in PATH

Usage:
  python -m studio.instagram videos/mythology/thor.mp4 --story thor

  python -m studio.instagram videos/mythology/icarus.mp4 --story icarus

  python -m studio.instagram videos/mythology/thor.mp4 --caption "Thor #Mythology"
"""

import argparse
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests


class ProcessingFailedError(RuntimeError):
    """Meta rejected video processing during resumable upload."""
    pass


RUPLOAD = "https://rupload.facebook.com/ig-api-upload"


def _load_env():
    """Read .env without needing python-dotenv."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        return
    except ImportError:
        pass

    env = Path(".env")
    if not env.exists():
        return

    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(
                k.strip(),
                v.strip().strip('"').strip("'")
            )


def _cfg():
    _load_env()

    token = os.environ.get("IG_ACCESS_TOKEN")

    if not token:
        sys.exit("IG_ACCESS_TOKEN missing in .env")

    host = os.environ.get(
        "IG_GRAPH_HOST",
        "graph.facebook.com"
    )

    ver = os.environ.get("IG_API_VERSION", "v25.0")
    ig_id = os.environ.get("IG_USER_ID")

    print(f"Instagram User ID: {ig_id}")
    print(f"Instagram API Host: {host}")

    return token, f"https://{host}/{ver}", ig_id


def _check(r, step):
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text}

    if not r.ok or "error" in data:
        raise RuntimeError(
            f"Instagram {step} failed: {data}"
        )

    return data


def _user_id(base, token):
    r = requests.get(
        f"{base}/me/assigned_instagram_accounts",
        params={
            "fields": "id,username",
            "access_token": token,
        },
        timeout=30,
    )

    data = _check(r, "get Instagram accounts")
    accounts = data.get("data", [])

    if not accounts:
        raise RuntimeError(
            "No Instagram accounts assigned to this token. "
            "Check Unified Login configuration and asset permissions."
        )

    return accounts[0]["id"]


def _normalise_video(video, resolution="1080"):
    """
    Create an Instagram-optimised temporary MP4.

    1080: Preserve original 1080x1920 resolution.
    720: Generate a 720x1280 fallback.

    The original video is never modified.
    """

    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg was not found in PATH. "
            "Install FFmpeg and make sure it is available in PowerShell."
        )

    if resolution == "720":
        video_filter = (
            "scale=720:1280:force_original_aspect_ratio=decrease,"
            "pad=720:1280:(ow-iw)/2:(oh-ih)/2,"
            "setsar=1,fps=30"
        )
    else:
        video_filter = (
            "fps=30,"
            "pad=ceil(iw/2)*2:ceil(ih/2)*2"
        )

    fd, temp_path = tempfile.mkstemp(
        prefix=f"{video.stem}_instagram_{resolution}_",
        suffix=".mp4",
        dir=str(video.parent),
    )

    os.close(fd)
    output = Path(temp_path)

    print(f"\nNormalising video for Instagram ({resolution}p)...")
    print(f"  Original file: {video.name}")
    print(f"  Original size: {video.stat().st_size:,} bytes")

    command = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel", "error",

        "-i", str(video),

        "-map", "0:v:0",
        "-map", "0:a?",

        "-vf", video_filter,
        "-fps_mode", "cfr",

        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-profile:v", "high",
        "-pix_fmt", "yuv420p",
        "-maxrate", "20M",
        "-bufsize", "40M",

        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "48000",
        "-ac", "2",
        "-af", "aresample=async=1:first_pts=0",

        "-map_metadata", "0",
        "-movflags", "+faststart",

        str(output),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode != 0:
            raise RuntimeError(
                "FFmpeg normalisation failed:\n"
                f"{result.stderr[-4000:]}"
            )

        if not output.exists() or output.stat().st_size == 0:
            raise RuntimeError(
                "FFmpeg did not generate a valid output file."
            )

        print("  Normalisation successful!")
        print(f"  Instagram file: {output.name}")
        print(f"  Instagram size: {output.stat().st_size:,} bytes")

        return output

    except Exception:
        output.unlink(missing_ok=True)
        raise


def _upload_video(video, caption="", poll_seconds=10, max_wait=600):
    """Upload the prepared video and publish it as a Reel."""

    token, base, ig_id = _cfg()
    ig_id = ig_id or _user_id(base, token)

    auth = {
        "Authorization": f"Bearer {token}"
    }

    # 1. Create Instagram media container.
    r = requests.post(
        f"{base}/{ig_id}/media",
        headers=auth,
        data={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
        },
        timeout=60,
    )

    container = _check(r, "create container")

    print("\nContainer response:", container)

    cid = container["id"]

    # 2. Upload file bytes using the exact URI returned by Meta.
    size = video.stat().st_size

    upload_uri = container.get("uri")

    if not upload_uri:
        raise RuntimeError(
            f"Instagram did not return an upload URI: {container}"
        )

    print(f"  Upload URL: {upload_uri}")
    print(f"  Video size: {size:,} bytes")
    print(f"  Uploading: {video.name}")

    upload_start = time.perf_counter()

    with open(video, "rb") as f:
        r = requests.post(
            upload_uri,
            headers={
                "Authorization": f"OAuth {token}",
                "offset": "0",
                "file_size": str(size),
                "Content-Type": "application/octet-stream",
                "Content-Length": str(size),
            },
            data=f,
            timeout=600,
        )

    elapsed = time.perf_counter() - upload_start

    print(f"  Upload duration: {elapsed:.2f} seconds")
    print(f"  Upload HTTP status: {r.status_code}")
    print(f"  Upload response headers: {dict(r.headers)}")
    print(f"  Upload response: {r.text}")

    try:
        upload_data = r.json()
    except ValueError:
        upload_data = {}

    if not r.ok or "error" in upload_data:
        debug_info = upload_data.get("debug_info", {})

        if debug_info.get("type") == "ProcessingFailedError":
            raise ProcessingFailedError(
                f"Meta video processing failed: {upload_data}"
            )

        raise RuntimeError(
            f"Instagram upload video failed: {upload_data or r.text}"
        )

    # 3. Wait for Instagram to finish processing.
    waited = 0

    while True:
        r = requests.get(
            f"{base}/{cid}",
            params={
                "fields": "status_code,status",
                "access_token": token,
            },
            timeout=30,
        )

        st = _check(r, "check status")
        code = st.get("status_code")

        print(f"  Instagram status: {code}")

        if code == "FINISHED":
            break

        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(
                f"Instagram processing failed: {st}"
            )

        waited += poll_seconds

        if waited > max_wait:
            raise TimeoutError(
                "Instagram took too long to process video"
            )

        time.sleep(poll_seconds)

    # 4. Publish Reel.
    r = requests.post(
        f"{base}/{ig_id}/media_publish",
        headers=auth,
        data={"creation_id": cid},
        timeout=60,
    )

    media_id = _check(r, "publish")["id"]

    print(f"\nInstagram published: {media_id}")

    return media_id


def upload_reel(video_path, caption="", poll_seconds=10, max_wait=600):
    """
    Upload strategy:
      1. Normalise and upload at 1080p.
      2. If Meta returns ProcessingFailedError, try 720p.
      3. Each attempt gets a fresh Instagram container.
      4. Delete temporary files afterwards.
    """

    video = Path(video_path)

    if not video.exists():
        raise FileNotFoundError(video)

    if not video.is_file():
        raise ValueError(f"Not a file: {video}")

    instagram_video = None

    try:
        # First attempt: 1080p.
        instagram_video = _normalise_video(
            video,
            resolution="1080",
        )

        try:
            print("\n========== INSTAGRAM 1080P UPLOAD ==========")

            return _upload_video(
                instagram_video,
                caption=caption,
                poll_seconds=poll_seconds,
                max_wait=max_wait,
            )

        except ProcessingFailedError as exc:
            print("\n1080p upload failed with ProcessingFailedError.")
            print(f"Reason: {exc}")
            print("Switching to 720p fallback...")

            instagram_video.unlink(missing_ok=True)
            instagram_video = None

        # Second attempt: create a new 720p video.
        instagram_video = _normalise_video(
            video,
            resolution="720",
        )

        print("\n========== INSTAGRAM 720P FALLBACK ==========")

        return _upload_video(
            instagram_video,
            caption=caption,
            poll_seconds=poll_seconds,
            max_wait=max_wait,
        )

    finally:
        if instagram_video and instagram_video.exists():
            instagram_video.unlink()
            print(
                "\nTemporary Instagram video deleted: "
                f"{instagram_video.name}"
            )


def _story_caption(story_name):
    """Build Instagram caption using story TITLE and DESCRIPTION."""

    try:
        story = importlib.import_module(
            f"stories.{story_name}"
        )
    except ModuleNotFoundError as exc:
        if exc.name == f"stories.{story_name}":
            raise ValueError(
                f"Story '{story_name}' was not found in the stories folder."
            ) from exc
        raise

    title = getattr(story, "TITLE", "").strip()
    description = getattr(story, "DESCRIPTION", "").strip()

    caption_parts = [
        part for part in (title, description) if part
    ]

    if not caption_parts:
        raise ValueError(
            f"Story '{story_name}' does not contain TITLE or DESCRIPTION."
        )

    caption = "\n\n".join(caption_parts)

    print(f"\nStory loaded: {story_name}")
    print(f"Instagram caption:\n{caption}")

    return caption


def main():
    parser = argparse.ArgumentParser(
        description="Upload a video to Instagram as a Reel."
    )

    parser.add_argument(
        "video",
        help="Path to the generated MP4 video"
    )

    parser.add_argument(
        "--story",
        help="Story module name, e.g. thor or icarus"
    )

    parser.add_argument(
        "--caption",
        default=None,
        help="Manually override the Instagram caption"
    )

    args = parser.parse_args()

    # Manual caption takes priority over story metadata.
    if args.caption is not None:
        caption = args.caption
    elif args.story:
        caption = _story_caption(args.story)
    else:
        caption = ""

    upload_reel(
        args.video,
        caption=caption,
    )


if __name__ == "__main__":
    main()
