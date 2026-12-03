"""One video = one job.

All scratch files (scene images, voice wavs, clips) live in tmp/<channel>_<name>.
When the `with` block ends without error: keep the final mp4 + one audio file,
delete the scratch folder. If the block crashes, the folder stays so you can
look inside. Wipe the tmp folder by hand then.

Only folders directly inside tmp can ever be deleted. Code and voices are safe.
"""
import shutil
from contextlib import contextmanager

from .paths import TMP, VIDEOS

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
