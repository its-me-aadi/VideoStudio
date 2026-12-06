"""python tests/test_accounts.py  -> prints ok.
Checks: config parsing, bad config, per-account secrets, no token in repr, os.environ untouched."""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import accounts as A

root = Path(tempfile.mkdtemp())
A.ACCOUNTS, A.SECRETS, A.STORIES, A.VIDEOS = (root / n for n in ("accounts", "secrets", "stories", "videos"))
A.ACCOUNTS.mkdir()
env_before = dict(os.environ)

GOOD = {"id": "aa_one", "name": "A", "niche": "n", "tone": "t", "language": "en", "voice": "v",
        "content": {"hashtags": ["#x"], "youtube_tags": ["x"]},
        "platforms": {"youtube": {"enabled": True, "privacy": "public", "category": "entertainment"},
                      "instagram": {"enabled": True}}}


def put(name, data):
    (A.ACCOUNTS / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")


def bad(fn, *words):
    try:
        fn()
    except A.AccountError as e:
        assert all(w in str(e) for w in words), str(e)
        return
    raise AssertionError("expected AccountError")


# good config
put("aa_one", GOOD)
acc = A.load_account("aa_one")
assert acc.youtube_category == "24" and acc.platforms() == ["youtube", "instagram"]
assert acc.videos_dir == A.VIDEOS / "aa_one" and A.list_accounts() == ["aa_one"]

# defaults are safe: nothing enabled, private
put("aa_two", {k: v for k, v in GOOD.items() if k not in ("platforms", "content")} | {"id": "aa_two"})
two = A.load_account("aa_two")
assert two.platforms() == [] and two.youtube_privacy == "private"

# bad config
bad(lambda: A.load_account("nope"), "No account", "aa_one")
bad(lambda: A.load_account("..\\x"), "Bad account id")
put("aa_three", {**GOOD, "id": "other"})
bad(lambda: A.load_account("aa_three"), "Make them match")
put("aa_four", {**GOOD, "id": "aa_four", "colour": 1})
bad(lambda: A.load_account("aa_four"), "unknown key", "colour")
put("aa_five", {**GOOD, "id": "aa_five", "platforms": {"youtube": {"privacy": "everyone"}}})
bad(lambda: A.load_account("aa_five"), "privacy")
put("aa_six", {**GOOD, "id": "aa_six", "content": {"hashtags": ["nohash"]}})
bad(lambda: A.load_account("aa_six"), "must start with '#'")
(A.ACCOUNTS / "aa_seven.json").write_text("{oops", encoding="utf-8")
bad(lambda: A.load_account("aa_seven"), "not valid JSON")

# credentials: per account, BOM ok, never in repr, never in os.environ
bad(lambda: A.instagram_credentials(acc), "No Instagram credentials")
(A.SECRETS / "aa_one").mkdir(parents=True)
(A.SECRETS / "aa_one" / "instagram.env").write_text(
    "# c\nIG_ACCESS_TOKEN=\"SECRET123\"\nIG_USER_ID=42\n", encoding="utf-8-sig")
c = A.instagram_credentials(acc)
assert c.access_token == "SECRET123" and c.user_id == "42"
assert c.base == "https://graph.facebook.com/v25.0"
assert "SECRET123" not in repr(c) and "SECRET123" not in A.status(acc)
bad(lambda: A.instagram_credentials(A.load_account("aa_two")), "No Instagram credentials")  # no fallback
(A.SECRETS / "aa_one" / "instagram.env").write_text("IG_ACCESS_TOKEN=x\nIG_GRAPH_HOST=https://evil/x\n")
bad(lambda: A.instagram_credentials(acc), "host name")
(A.SECRETS / "aa_one" / "instagram.env").write_text("IG_USER_ID=42\n")
bad(lambda: A.instagram_credentials(acc), "IG_ACCESS_TOKEN")

# youtube paths
assert A.youtube_token_path(acc) == A.SECRETS / "aa_one" / "youtube_token.json"
assert A.youtube_client_secret_path(acc) == A.SECRET
(A.SECRETS / "aa_one" / "client_secret.json").write_text("{}")
assert A.youtube_client_secret_path(acc) == A.SECRETS / "aa_one" / "client_secret.json"

assert dict(os.environ) == env_before
print("ok")
