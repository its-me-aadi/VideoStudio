"""All folders in one place. Works from any current directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT / "voices"
VIDEOS = ROOT / "videos"    # final mp4 (+ wav) per channel. Kept as backup.
TMP = ROOT / "tmp"          # frames and scratch. Deleted after each good render.
TOKENS = ROOT / "tokens"    # YouTube login, one file per channel
SECRET = ROOT / "client_secret.json"
