"""python tests/test_run.py  -> prints ok.   Offline: fake renderer and fake uploaders.
Checks: manifest, no remake after failed upload, per-platform retry, no double post,
stuck-upload guard, mark/adopt, dry run, plan (date filter, one bad item does not stop the rest)."""
import contextlib
import io
import json
import sys
import tempfile
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio
from studio import accounts as A
from studio import jobs

root = Path(tempfile.mkdtemp())
for mod in (A, jobs):
    mod.VIDEOS = root / "videos"
A.ACCOUNTS, A.SECRETS, A.STORIES = (root / n for n in ("accounts", "secrets", "stories"))
A.VOICES = root / "voices"
jobs.TMP = root / "tmp"
A.ACCOUNTS.mkdir()
A.VOICES.mkdir()
(A.VOICES / "v.onnx").write_bytes(b"x")

# fake renderer: counts calls
count = {"scenes": 0}


def _png(scene, path):
    count["scenes"] += 1
    Path(path).write_bytes(b"png")
    return path


def _speak(text, voice, out, dry=False):
    assert voice == "v"  # the account's voice, not a hard-coded one
    Path(out).write_bytes(b"wav")
    return out


def _join(clips, out):
    Path(out).write_bytes(b"mp4")


studio.frames = types.SimpleNamespace(scene_png=_png)
studio.tts = types.SimpleNamespace(speak=_speak)
studio.video = types.SimpleNamespace(scene_clip=lambda png, wav, out, i: Path(out), join=_join,
                                     extract_audio=lambda v, w: Path(w).write_bytes(b"wav"))

# fake uploaders: record every call, can be told to fail
posts, fail = [], set()


def fake(name):
    def publish(acc, video, story, privacy=None):
        posts.append((name, acc.id, Path(video).name))
        if name in fail:
            raise RuntimeError(f"{name} is down")
        return f"{name.upper()}_ID"
    return types.SimpleNamespace(publish=publish)


sys.modules["studio.upload.youtube"] = fake("youtube")
sys.modules["studio.upload.instagram"] = fake("instagram")

import run  # noqa: E402

base = {"name": "N", "niche": "n", "tone": "t", "language": "en", "voice": "v"}


def make_account(acc_id, ig=True, yt=True):
    (A.ACCOUNTS / f"{acc_id}.json").write_text(json.dumps({
        **base, "id": acc_id, "platforms": {"youtube": {"enabled": yt}, "instagram": {"enabled": ig}}}))
    d = A.STORIES / acc_id
    d.mkdir(parents=True)
    for s in ("thor", "icarus"):
        (d / f"{s}.py").write_text(f'TITLE="{s}"\nDESCRIPTION="d"\nTAGS=["t"]\nSCENES=[("a",),("b",)]\n')


make_account("aa_one")
make_account("bb_two", ig=False)


def cli(*args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        code = run.main(list(args))
    return code, out.getvalue()


def man(acc, story):
    return jobs.load_manifest(acc, story)


# ---- generate
code, _ = cli("generate", "aa_one", "thor")
assert code == 0 and count["scenes"] == 2
v = root / "videos" / "aa_one" / "thor.mp4"
assert v.exists() and (root / "videos" / "aa_one" / "thor.wav").exists()
assert not list((root / "tmp").iterdir())                      # scratch wiped
assert man("aa_one", "thor")["generate"]["status"] == "done"
cli("generate", "aa_one", "thor")
assert count["scenes"] == 2                                     # not remade
cli("generate", "aa_one", "thor", "--force")
assert count["scenes"] == 4                                     # --force remakes

# ---- upload: instagram works, youtube fails
fail.add("youtube")
code, out = cli("upload", "aa_one", "thor")
m = man("aa_one", "thor")
assert code == 1 and m["instagram"] == {**m["instagram"], "status": "done", "id": "INSTAGRAM_ID"}
assert m["youtube"]["status"] == "failed" and "youtube is down" in m["youtube"]["error"]
assert count["scenes"] == 4                                     # failed upload did not remake the video
# retry: only youtube is tried again, instagram is NOT posted twice
posts.clear()
fail.clear()
code, _ = cli("upload", "aa_one", "thor")
assert code == 0 and posts == [("youtube", "aa_one", "thor.mp4")], posts
assert man("aa_one", "thor")["youtube"]["id"] == "YOUTUBE_ID"
posts.clear()
assert cli("upload", "aa_one", "thor")[0] == 0 and posts == []   # all done: nothing posted

# ---- stuck "uploading" is never retried blindly
jobs.update("aa_one", "thor", "instagram", status="uploading")
code, out = cli("upload", "aa_one", "thor", "--platform", "instagram")
assert code == 1 and posts == [] and "mark aa_one thor instagram" in out
assert cli("mark", "aa_one", "thor", "instagram", "done", "--id", "X1")[0] == 0
assert man("aa_one", "thor")["instagram"]["id"] == "X1"

# ---- errors that must not touch anything
assert cli("upload", "aa_one", "icarus")[0] == 2                # no video yet
assert cli("upload", "nope", "thor")[0] == 2                    # unknown account
assert cli("generate", "aa_one", "missing")[0] == 2             # unknown story
code, out = cli("upload", "bb_two", "thor", "--platform", "instagram")
assert code == 2                                                # no video for bb_two yet
cli("generate", "bb_two", "thor")
posts.clear()
code, out = cli("upload", "bb_two", "thor", "--platform", "instagram")
assert code == 1 and "switched off" in out and posts == []      # instagram is off for bb_two

# ---- adopt: an old video made before manifests is not remade, and can be marked as posted
old = root / "videos" / "aa_one" / "icarus.mp4"
old.write_bytes(b"old")
before = count["scenes"]
assert cli("mark", "aa_one", "icarus", "youtube", "done")[0] == 0
assert count["scenes"] == before and man("aa_one", "icarus")["generate"]["status"] == "done"
posts.clear()
cli("upload", "aa_one", "icarus")
assert posts == [("instagram", "aa_one", "icarus.mp4")]         # youtube was marked done: skipped

# ---- dry run: own file, no manifest, no upload
assert cli("generate", "aa_one", "icarus", "--dry")[0] == 0
assert (root / "videos" / "aa_one" / "icarus_dry.mp4").exists()
assert not (root / "videos" / "aa_one" / "icarus_dry.job.json").exists()

# ---- generate failure is recorded and re-raised, scratch kept
studio.tts = types.SimpleNamespace(speak=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("piper died")))
try:
    cli("generate", "bb_two", "icarus")
    raise AssertionError("expected RuntimeError")
except RuntimeError:
    pass
assert man("bb_two", "icarus")["generate"]["status"] == "failed"
assert "piper died" in man("bb_two", "icarus")["generate"]["error"]
studio.tts = types.SimpleNamespace(speak=_speak)

# ---- damaged manifest stops everything (could cause a double post)
jobs.manifest_path("aa_one", "icarus").write_text("{oops")
try:
    cli("upload", "aa_one", "icarus")
    raise AssertionError("expected RuntimeError")
except RuntimeError as e:
    assert "damaged" in str(e)

# ---- publish = generate + upload; plan
posts.clear()
code, _ = cli("publish", "bb_two", "thor")
assert code == 0 and posts == [("youtube", "bb_two", "thor.mp4")], posts  # bb_two: youtube only, instagram is off
plan = root / "plan.json"
plan.write_text(json.dumps({"week": "2026-12-07", "accounts": {
    "aa_one": [{"story": "thor", "date": "2026-12-07", "platforms": ["youtube", "instagram"]},
               {"story": "ghost", "date": "2026-12-08", "platforms": ["youtube"]}],
    "bb_two": [{"story": "icarus", "date": "2026-12-08", "platforms": ["youtube"]}]}}))
posts.clear()
code, out = cli("plan", str(plan), "--date", "2026-12-08")
assert code == 1                                                # 'ghost' has no story file ...
assert ("youtube", "bb_two", "icarus.mp4") in posts             # ... but the next item still ran
assert "aa_one/ghost" in out and "1 of 2 done" in out
posts.clear()
code, _ = cli("plan", str(plan), "--date", "2026-12-07")        # thor already done everywhere
assert code == 0 and posts == []
count_before = count["scenes"]
cli("plan", str(plan), "--date", "2026-12-08", "--generate-only")
assert count["scenes"] == count_before
code, out = cli("status", "aa_one")
assert "thor" in out and "instagram: done" in out and "icarus" in out and "DAMAGED" in out
assert cli("plan", str(plan), "--date", "2030-01-01")[0] == 2   # nothing that day

print("ok")