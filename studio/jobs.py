"""One video = one job.

All scratch files (scene images, voice wavs, clips) live in tmp/<channel>_<name>.
When the `with` block ends without error: keep the final mp4 + one audio file,
delete the scratch folder. If the block crashes, the folder stays so you can
look inside. Wipe the tmp folder by hand then.

Only folders directly inside tmp can ever be deleted. Code and voices are safe.

Job manifest: videos\\<account>\\<story>.job.json remembers what happened to one video:
generate, youtube, instagram. Each has its own status: pending, uploading, done, failed.
Uploads are retried one by one. A platform that is "done" is never posted again.
"""
import json
import os
import shutil
from contextlib import contextmanager
from datetime import datetime, timezone

from .paths import TMP, VIDEOS

PLATFORMS = ("youtube", "instagram")
SECTIONS = ("generate",) + PLATFORMS
STATUSES = ("pending", "uploading", "done", "failed")

KEEP_AUDIO = True  # False = delete the wav too


def _wipe(path):
    if path.resolve().parent != TMP.resolve():
        raise RuntimeError(f"Refusing to delete {path}: not a folder directly inside tmp")
    shutil.rmtree(path, ignore_errors=True)


class Job:
    def __init__(self, channel, name):
        self.channel, self.name = channel, name
        self.dir = TMP / f"{channel}_{name}"
        self.audio = self.dir / "narration.wav"
        self.video = self.dir / "final.mp4"
        self.result = None  # kept mp4 path, set by finish()

    def finish(self):
        if not self.video.exists() or self.video.stat().st_size == 0:
            raise RuntimeError(f"No video made. Scratch files kept in {self.dir}")
        out = VIDEOS / self.channel
        out.mkdir(parents=True, exist_ok=True)
        self.result = out / f"{self.name}.mp4"
        shutil.move(str(self.video), self.result)
        if KEEP_AUDIO and self.audio.exists():
            shutil.move(str(self.audio), out / f"{self.name}.wav")
        _wipe(self.dir)  # scene images, voices, clips die here


@contextmanager
def job(channel, name):
    j = Job(channel, name)
    _wipe(j.dir)  # leftover from an old crash
    j.dir.mkdir(parents=True, exist_ok=True)
    yield j
    j.finish()  # only runs if the body had no error


# ---------- manifest ----------

def video_path(account_id, story):
    return VIDEOS / account_id / f"{story}.mp4"


def manifest_path(account_id, story):
    return VIDEOS / account_id / f"{story}.job.json"


def load_manifest(account_id, story):
    """The manifest dict, or None if there is none yet. A broken file is an error:
    guessing could post a video twice."""
    p = manifest_path(account_id, story)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise RuntimeError(f"{p} is damaged ({e}). Fix it by hand, or delete it to start the job fresh.") from None


def update(account_id, story, section, **fields):
    """Change one section (generate / youtube / instagram), stamp the time, save. Returns the manifest."""
    if section not in SECTIONS:
        raise ValueError(f"section must be one of {SECTIONS}")
    if fields.get("status") not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    m = load_manifest(account_id, story) or {
        "account": account_id, "story": story, "video": f"{story}.mp4",
        **{s: {"status": "pending"} for s in SECTIONS}}
    m[section].update(fields)
    m[section]["at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    p = manifest_path(account_id, story)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)  # a crash never leaves half a file
    return m