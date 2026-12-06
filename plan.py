"""Run a week of stories from a plan file.
  python plan.py write   plans\\week.json     LLM writes stories\\<slug>.py
  python plan.py render  plans\\week.json     run.py makes the mp4s
  python plan.py publish plans\\week.json     upload (add --private for YouTube review)
Add --only <slug> to run one item. Status is saved in the plan file after each
step, so a crash or a rerun picks up where it stopped.
"""
import argparse
import importlib
import json
import subprocess
import sys
from pathlib import Path

from studio.channels import CHANNELS
from studio.writer import slugify, write_story

STAGES = {  # stage: (status needed, status after)
    "write": ("planned", "written"),
    "render": ("written", "rendered"),
    "publish": ("rendered", "published"),
}
REQUIRED = ("channel", "title", "idea", "duration", "scenes")


def load(path):
    items = json.loads(path.read_text(encoding="utf-8"))
    for i, it in enumerate(items, 1):
        missing = [k for k in REQUIRED if k not in it]
        if missing:
            sys.exit(f"item {i}: missing {missing}")
        if it["channel"] not in CHANNELS:
            sys.exit(f"item {i}: unknown channel {it['channel']!r}, have {list(CHANNELS)}")
        it.setdefault("slug", slugify(it["title"]))
        it.setdefault("status", "planned")
    return items


def save(path, items):
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def publish(item, private, path, items):
    ch, slug = item["channel"], item["slug"]
    cfg = CHANNELS[ch]
    video = Path("videos") / ch / f"{slug}.mp4"
    if not video.exists():
        raise FileNotFoundError(video)
    story = importlib.import_module(f"stories.{slug}")
    done = item.setdefault("published_on", [])
    for platform in cfg.get("platforms", ["youtube", "instagram"]):
        if platform in done:  # a rerun must not post twice
            continue
        if platform == "youtube":
            from studio.upload.youtube import upload
            upload(video, story.TITLE, story.DESCRIPTION, story.TAGS, channel=ch,
                   privacy="private" if private else "public", category=cfg["category"])
        elif platform == "instagram":
            from studio.instagram import _story_caption, upload_reel
            upload_reel(video, _story_caption(slug), channel=ch)
        else:
            raise ValueError(f"unknown platform {platform!r} for channel {ch}")
        done.append(platform)
        save(path, items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("plan", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--private", action="store_true")
    a = ap.parse_args()

    items = load(a.plan)
    need, after = STAGES[a.stage]
    for it in items:
        if a.only and it["slug"] != a.only:
            continue
        if it["status"] != need:
            print(f"skip {it['slug']} (status {it['status']})")
            continue
        print(f"{a.stage} {it['slug']}")
        try:
            if a.stage == "write":
                write_story(it, CHANNELS[it["channel"]])
            elif a.stage == "render":
                subprocess.run([sys.executable, "run.py", it["channel"], it["slug"]], check=True)
            else:
                publish(it, a.private, a.plan, items)
            it["status"] = after
            it.pop("error", None)
        except Exception as e:  # one bad item must not stop the week
            it["error"] = str(e)
            print(f"  FAILED: {e}")
        save(a.plan, items)


if __name__ == "__main__":
    main()
