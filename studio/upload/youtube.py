"""Upload one mp4 to YouTube, for ONE account. Each account has its own login file:
secrets\\<account_id>\\youtube_token.json. First upload for an account opens a browser to log in.

From code:
  publish(acc, video_path, story)   -> YouTube video id
CLI:
  python -m studio.upload.youtube myth_lantern videos\\myth_lantern\\thor.mp4 --story thor [--privacy private]
"""
import argparse
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from ..accounts import (PRIVACY, load_account, load_story, youtube_client_secret_path,
                        youtube_token_path)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TAGS_MAX_CHARS = 500  # YouTube limit for all tags together


def _service(token_path, client_secret):
    """Log in with this account's token file. Refresh it if old. Save it back."""
    token_path, client_secret = Path(token_path), Path(client_secret)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES) if token_path.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        if not client_secret.exists():
            raise FileNotFoundError(f"Google app file not found: {client_secret}")
        print(f"No YouTube login yet for '{token_path.parent.name}'. A browser opens: "
              f"sign in and pick the channel that belongs to this account.")
        creds = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES).run_local_server(port=0)
    token_path.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def upload(path, title, description="", tags=(), *, token_path, client_secret,
           privacy="public", category="22", synthetic=False, shorts=True):
    """Upload one video. Returns the YouTube video id."""
    if shorts and "#shorts" not in description.lower():
        description = f"{description}\n\n#Shorts".strip()  # vertical + under 3 min = Short
    body = {
        "snippet": {"title": title[:100], "description": description,
                    "tags": list(tags), "categoryId": category},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": synthetic},
    }
    media = MediaFileUpload(str(path), chunksize=-1, resumable=True)
    req = _service(token_path, client_secret).videos().insert(
        part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=5)  # retries 500/502/503/504 with backoff
    return resp["id"]


def youtube_meta(acc, story):
    """(title, description, tags) = the story's own, plus the account's hashtags and tags it lacks."""
    description = story.DESCRIPTION.strip()
    extra = [h for h in acc.hashtags if h.lower() not in description.lower()]
    if extra:
        description += "\n\n" + " ".join(extra)
    tags, used, seen = [], 0, set()
    for t in [*story.TAGS, *acc.youtube_tags]:
        t = str(t).strip()
        if t and t.lower() not in seen and used + len(t) + 1 <= TAGS_MAX_CHARS:
            seen.add(t.lower())
            tags.append(t)
            used += len(t) + 1
    return story.TITLE.strip(), description, tags


def publish(acc, video_path, story, privacy=None):
    """Upload for one account, with that account's login and settings. Returns the video id.
    privacy=None uses the account's setting."""
    if not acc.youtube_enabled:
        raise RuntimeError(f"YouTube is switched off for {acc.id} (accounts\\{acc.id}.json).")
    title, description, tags = youtube_meta(acc, story)
    return upload(video_path, title, description, tags,
                  token_path=youtube_token_path(acc), client_secret=youtube_client_secret_path(acc),
                  privacy=privacy or acc.youtube_privacy, category=acc.youtube_category)


def main():
    ap = argparse.ArgumentParser(description="Upload a video to YouTube.")
    ap.add_argument("account", help="Account id, e.g. myth_lantern")
    ap.add_argument("video", help="Path to the mp4")
    ap.add_argument("--story", required=True, help="Story name in stories\\<account>\\, e.g. thor")
    ap.add_argument("--privacy", choices=PRIVACY, help="Override the account's privacy setting")
    a = ap.parse_args()
    acc = load_account(a.account)
    vid = publish(acc, a.video, load_story(acc, a.story), privacy=a.privacy)
    print(f"https://youtu.be/{vid}")


if __name__ == "__main__":
    main()