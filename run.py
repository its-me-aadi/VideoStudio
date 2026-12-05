"""Make one Short.
  python run.py mythology icarus            real voice, keeps videos\\mythology\\icarus.mp4 + .wav
  python run.py mythology icarus --dry      silent test, no Piper, saved as icarus_dry
  python run.py mythology icarus --upload   also uploads to YouTube as PUBLIC (add --private to review first)
"""
import argparse
import importlib

from studio import frames, tts, video
from studio.channels import CHANNELS
from studio.jobs import job

ap = argparse.ArgumentParser()
ap.add_argument("channel", choices=CHANNELS)
ap.add_argument("story", help="file name in stories\\, without .py")
ap.add_argument("--dry", action="store_true")
ap.add_argument("--upload", action="store_true")
ap.add_argument("--private", action="store_true")
a = ap.parse_args()
if a.dry and a.upload:
    ap.error("--dry and --upload do not mix")

story = importlib.import_module(f"stories.{a.story}")
cfg = CHANNELS[a.channel]

with job(a.channel, a.story + ("_dry" if a.dry else "")) as j:
    clips = []
    for i, scene in enumerate(story.SCENES):
        png = frames.scene_png(scene, j.dir / f"f{i}.png")
        wav = tts.speak(scene[0], cfg["voice"], j.dir / f"v{i}.wav", dry=a.dry)
        clips.append(video.scene_clip(png, wav, j.dir / f"c{i}.mp4", i))
    video.join(clips, j.video)
    video.extract_audio(j.video, j.audio)
# scratch files are already gone here. j.result is the kept mp4.
print("Saved", j.result)

if a.upload:
    from studio.upload.youtube import upload
    print(upload(j.result, story.TITLE, story.DESCRIPTION, story.TAGS, channel=a.channel,
                 privacy="private" if a.private else "public", category=cfg["category"]))
