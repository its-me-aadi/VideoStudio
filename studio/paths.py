"""All folders in one place. Works from any current directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT / "voices"
VIDEOS = ROOT / "videos"        # videos\<account_id>\ : final mp4 + wav + job json. Kept as backup.
TMP = ROOT / "tmp"              # frames and scratch. Deleted after each good render.
ACCOUNTS = ROOT / "accounts"    # one <account_id>.json per account
SECRETS = ROOT / "secrets"      # secrets\<account_id>\ : instagram.env, youtube_token.json. Gitignored.
STORIES = ROOT / "stories"      # stories\<account_id>\<story>.py
PLANS = ROOT / "plans"          # weekly plan files
SECRET = ROOT / "client_secret.json"  # Google OAuth app. Shared by all accounts unless an account has its own.

TOKENS = ROOT / "tokens"        # OLD: tokens\<channel>.json. Only until Stage 2 moves YouTube to secrets\.
