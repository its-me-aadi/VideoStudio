"""python tests/test_jobs.py  -> prints ok.
Checks: scratch files deleted, mp4 + wav kept, code and voices never touched."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import jobs

root = Path(tempfile.mkdtemp())
jobs.TMP, jobs.VIDEOS = root / "tmp", root / "videos"
(root / "voices").mkdir()
(root / "voices/a.onnx").write_bytes(b"x")
(root / "run.py").write_bytes(b"x")


def safe():
    assert (root / "voices/a.onnx").exists() and (root / "run.py").exists()


# good run: scratch deleted, mp4 + wav kept
with jobs.job("c", "v1") as j:
    for n in ("f0.png", "v0.wav", "c0.mp4", "list.txt"):
        (j.dir / n).write_bytes(b"x")
    j.audio.write_bytes(b"x")
    j.video.write_bytes(b"x")
assert not j.dir.exists()
assert sorted(p.name for p in (root / "videos/c").iterdir()) == ["v1.mp4", "v1.wav"]
safe()

# crash: folder stays for debugging
try:
    with jobs.job("c", "v2") as j:
        (j.dir / "f0.png").write_bytes(b"x")
        raise ValueError("boom")
except ValueError:
    pass
assert j.dir.exists()

# no video made: raises, folder stays
try:
    with jobs.job("c", "v3") as j:
        (j.dir / "f0.png").write_bytes(b"x")
except RuntimeError:
    pass
assert j.dir.exists()

# bad name must never delete outside tmp
try:
    with jobs.job("c", "x/../../voices"):
        pass
except RuntimeError:
    pass
safe()
print("ok")
