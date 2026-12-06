"""Accounts. One JSON file per account in accounts\\<id>.json.
Secrets live in secrets\\<id>\\ and are read for ONE account, on request.
Nothing is put into os.environ, so one account can never use another one's token.

    from studio.accounts import load_account, instagram_credentials
    acc = load_account("myth_lantern")
    creds = instagram_credentials(acc)

Check all accounts (shows ok/missing, never shows a token):
    python -m studio.accounts
"""
import importlib.util
import json
import re
from dataclasses import dataclass, field
from typing import Optional

from .paths import ACCOUNTS, SECRET, SECRETS, STORIES, VIDEOS, VOICES

ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
STORY_RE = re.compile(r"^[a-z][a-z0-9_]{0,59}$")  # file name in stories\\<id>\\, no dots, no slashes
PRIVACY = ("public", "unlisted", "private")
# YouTube category name -> id. A plain id like "24" is also accepted.
CATEGORIES = {
    "film": "1", "autos": "2", "music": "10", "pets": "15", "sports": "17",
    "travel": "19", "gaming": "20", "people": "22", "comedy": "23",
    "entertainment": "24", "news": "25", "howto": "26", "education": "27",
    "science": "28",
}
_TOP = {"id", "name", "niche", "tone", "language", "voice", "content", "platforms"}
_CONTENT = {"hashtags", "youtube_tags"}
_PLATFORMS = {"youtube", "instagram"}
_YT = {"enabled", "privacy", "category"}


class AccountError(ValueError):
    """Bad or missing account config or credentials. The message says what to fix."""


@dataclass(frozen=True)
class Account:
    id: str
    name: str
    niche: str
    tone: str
    language: str
    voice: str
    hashtags: tuple
    youtube_tags: tuple
    youtube_enabled: bool
    youtube_privacy: str
    youtube_category: str       # category id, e.g. "24"
    instagram_enabled: bool

    @property
    def stories_dir(self):
        return STORIES / self.id

    @property
    def videos_dir(self):
        return VIDEOS / self.id

    @property
    def secrets_dir(self):
        return SECRETS / self.id

    def platforms(self):
        """Enabled platform names, in a fixed order."""
        return [p for p, on in (("youtube", self.youtube_enabled),
                                ("instagram", self.instagram_enabled)) if on]


@dataclass(frozen=True)
class InstagramCreds:
    access_token: str = field(repr=False)   # repr=False: a stray print() cannot leak it
    user_id: Optional[str] = None           # None = uploader finds it from the token
    host: str = "graph.facebook.com"
    api_version: str = "v25.0"

    @property
    def base(self):
        return f"https://{self.host}/{self.api_version}"


# ---------- account config ----------

def _check_id(account_id):
    if not isinstance(account_id, str) or not ID_RE.match(account_id):
        raise AccountError(f"Bad account id {account_id!r}. Use a-z, 0-9, _ ; start with a letter.")


def _only(d, allowed, where):
    extra = sorted(set(d) - allowed)
    if extra:
        raise AccountError(f"{where}: unknown key(s) {extra}. Allowed: {sorted(allowed)}")


def _text(d, key, where):
    v = d.get(key)
    if not isinstance(v, str) or not v.strip():
        raise AccountError(f"{where}: '{key}' is required and must be text.")
    return v.strip()


def _strings(d, key, where, prefix=""):
    v = d.get(key, [])
    if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
        raise AccountError(f"{where}: '{key}' must be a list of text.")
    if prefix and not all(x.startswith(prefix) for x in v):
        raise AccountError(f"{where}: every item in '{key}' must start with '{prefix}'.")
    return tuple(x.strip() for x in v)


def _enabled(d, key, where):
    v = d.get(key, False)  # off unless the file says on. Safe: no surprise posts.
    if not isinstance(v, bool):
        raise AccountError(f"{where}: '{key}' must be true or false.")
    return v


def parse_account(raw, expect_id=None):
    where = f"account {expect_id or '?'}"
    if not isinstance(raw, dict):
        raise AccountError(f"{where}: file must hold one JSON object.")
    _only(raw, _TOP, where)
    acc_id = _text(raw, "id", where)
    _check_id(acc_id)
    if expect_id and acc_id != expect_id:
        raise AccountError(f"{where}: 'id' is {acc_id!r} but file is {expect_id}.json. Make them match.")

    content = raw.get("content", {})
    plats = raw.get("platforms", {})
    if not isinstance(content, dict) or not isinstance(plats, dict):
        raise AccountError(f"{where}: 'content' and 'platforms' must be objects.")
    _only(content, _CONTENT, f"{where} content")
    _only(plats, _PLATFORMS, f"{where} platforms")
    yt, ig = plats.get("youtube", {}), plats.get("instagram", {})
    if not isinstance(yt, dict) or not isinstance(ig, dict):
        raise AccountError(f"{where}: platform entries must be objects.")
    _only(yt, _YT, f"{where} platforms.youtube")
    _only(ig, {"enabled"}, f"{where} platforms.instagram")

    privacy = yt.get("privacy", "private")  # private unless the file says otherwise
    if privacy not in PRIVACY:
        raise AccountError(f"{where}: youtube privacy must be one of {list(PRIVACY)}.")
    cat = str(yt.get("category", "entertainment")).strip().lower()
    cat = CATEGORIES.get(cat, cat)
    if not cat.isdigit():
        raise AccountError(f"{where}: youtube category {yt.get('category')!r} unknown. "
                           f"Use a number or one of {sorted(CATEGORIES)}.")

    return Account(
        id=acc_id, name=_text(raw, "name", where), niche=_text(raw, "niche", where),
        tone=_text(raw, "tone", where), language=_text(raw, "language", where),
        voice=_text(raw, "voice", where),
        hashtags=_strings(content, "hashtags", where, prefix="#"),
        youtube_tags=_strings(content, "youtube_tags", where),
        youtube_enabled=_enabled(yt, "enabled", where), youtube_privacy=privacy,
        youtube_category=cat, instagram_enabled=_enabled(ig, "enabled", where),
    )


def list_accounts():
    return sorted(p.stem for p in ACCOUNTS.glob("*.json")) if ACCOUNTS.exists() else []


def load_account(account_id):
    _check_id(account_id)  # also blocks "..\\x" style paths
    path = ACCOUNTS / f"{account_id}.json"
    if not path.exists():
        raise AccountError(f"No account {account_id!r}. Known: {list_accounts() or 'none'}. "
                           f"Add accounts\\{account_id}.json to create it.")
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise AccountError(f"{path.name} is not valid JSON: {e}") from None
    return parse_account(raw, expect_id=account_id)


def voice_file(acc):
    """Piper model for this account. Raises if the file is missing."""
    f = VOICES / f"{acc.voice}.onnx"
    if not f.exists():
        raise AccountError(f"Voice {acc.voice!r} not found: {f}")
    return f


# ---------- stories ----------

def load_story(acc, name):
    """Import stories\\<account id>\\<name>.py by file path. Two accounts can both have a 'thor'.
    Checks the four names every story must have: TITLE, DESCRIPTION, TAGS, SCENES."""
    if not isinstance(name, str) or not STORY_RE.match(name):
        raise AccountError(f"Bad story name {name!r}. Use a-z, 0-9, _ ; start with a letter.")
    path = acc.stories_dir / f"{name}.py"
    if not path.exists():
        raise AccountError(f"No story {name!r} for {acc.id}. Expected file: {path}")
    spec = importlib.util.spec_from_file_location(f"story_{acc.id}_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for attr, kind in (("TITLE", str), ("DESCRIPTION", str), ("TAGS", list), ("SCENES", list)):
        v = getattr(mod, attr, None)
        if not isinstance(v, kind) or not v:
            raise AccountError(f"{path.name}: {attr} is missing, empty, or not a {kind.__name__}.")
    return mod


# ---------- credentials ----------

def _read_env(path):
    """KEY=VALUE lines -> dict. Own parser on purpose: os.environ is never touched."""
    out = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():  # utf-8-sig: PowerShell may add a BOM
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def instagram_credentials(acc):
    path = acc.secrets_dir / "instagram.env"
    if not path.exists():
        raise AccountError(f"No Instagram credentials for {acc.id}. Create {path} "
                           f"(see secrets\\instagram.env.example).")
    env = _read_env(path)
    token = env.get("IG_ACCESS_TOKEN", "")
    if not token:
        raise AccountError(f"IG_ACCESS_TOKEN is missing or empty in {path}")
    host = env.get("IG_GRAPH_HOST") or "graph.facebook.com"
    ver = env.get("IG_API_VERSION") or "v25.0"
    if not re.fullmatch(r"[A-Za-z0-9.-]+", host):  # token is sent to this host: host name only
        raise AccountError(f"IG_GRAPH_HOST in {path} must be a host name, no https:// and no slash.")
    if not re.fullmatch(r"v\d+\.\d+", ver):
        raise AccountError(f"IG_API_VERSION in {path} must look like v25.0")
    return InstagramCreds(token, env.get("IG_USER_ID") or None, host, ver)


def youtube_token_path(acc):
    """Where this account's login is kept. May not exist yet: first upload opens a browser."""
    return acc.secrets_dir / "youtube_token.json"


def youtube_client_secret_path(acc):
    """Google app file. Shared (root client_secret.json) unless the account has its own."""
    own = acc.secrets_dir / "client_secret.json"
    return own if own.exists() else SECRET


# ---------- status check ----------

def status(acc):
    """One line per account. Says ok/missing only. Never reads a token into output."""
    ig = "off"
    if acc.instagram_enabled:
        try:
            instagram_credentials(acc)
            ig = "ok"
        except AccountError:
            ig = "MISSING"
    yt = "off"
    if acc.youtube_enabled:
        yt = "ok" if youtube_token_path(acc).exists() else "no login yet (browser on first upload)"
    stories = len(list(acc.stories_dir.glob("*.py"))) if acc.stories_dir.exists() else 0
    return f"{acc.id:<16} instagram: {ig:<8} youtube: {yt:<38} stories: {stories}"


if __name__ == "__main__":
    ids = list_accounts()
    if not ids:
        print("No accounts. Add accounts\\<id>.json")
    for i in ids:
        try:
            print(status(load_account(i)))
        except AccountError as e:
            print(f"{i:<16} BAD CONFIG: {e}")