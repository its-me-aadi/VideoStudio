"""Upload one mp4 to YouTube. First run per channel opens a browser to log in.
CLI: python -m studio.upload.youtube videos\\x.mp4 "Title" "Description" tag1,tag2 [channel]
"""
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from ..paths import SECRET, TOKENS

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _service(channel):
    TOKENS.mkdir(exist_ok=True)
    tok = TOKENS / f"{channel}.json"  # one token file per channel
    creds = Credentials.from_authorized_user_file(str(tok), SCOPES) if tok.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        creds = InstalledAppFlow.from_client_secrets_file(str(SECRET), SCOPES).run_local_server(port=0)
    tok.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def upload(path, title, description="", tags=(), channel="main",
           privacy="public", category="22", synthetic=False, shorts=True):
    # shortcut: no retry on network or quota errors, add backoff when runs go unattended
    if shorts and "#shorts" not in description.lower():
        description = f"{description}\n\n#Shorts".strip()  # vertical + under 3 min = Short
    body = {
        "snippet": {"title": title[:100], "description": description,
                    "tags": list(tags), "categoryId": category},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": synthetic},
    }
    media = MediaFileUpload(str(path), chunksize=-1, resumable=True)
    req = _service(channel).videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return f"https://youtu.be/{resp['id']}"


if __name__ == "__main__":
    f, title, desc, tags, *ch = sys.argv[1:]
    print(upload(f, title, desc, tags.split(","), ch[0] if ch else "main", privacy="private"))
