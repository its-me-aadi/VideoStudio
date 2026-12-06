"""Make and post Shorts. Every command names the account.

  python run.py generate myth_lantern thor                       make the video (never remakes one that exists)
  python run.py generate myth_lantern thor --dry                 silent test, no Piper, saved as thor_dry
  python run.py upload   myth_lantern thor --platform instagram  one platform (youtube | instagram)
  python run.py upload   myth_lantern thor                       every platform switched on for the account
  python run.py publish  myth_lantern thor                       generate (if needed) + upload
  python run.py plan     plans\\week-2026-12-07.json [--date 2026-12-07] [--generate-only]
  python run.py status   myth_lantern                            what happened to each video
  python run.py mark     myth_lantern thor youtube done          fix a record (video was posted by hand)

Rules: a failed upload never remakes the video. A platform that is done is never posted twice.
Retry = run the same command again. Needs stories\\<account>\\<story>.py and accounts\\<account>.json.
"""
import argparse
import importlib
import sys
from datetime import date

from studio import jobs
from studio.accounts import PRIVACY, AccountError, load_account, load_story, voice_file
from studio.planner import PlanError, load_plan


class RunError(RuntimeError):
    """Something to fix by hand. The message says what."""


# ---------- generate ----------

def _adopt(acc, story_name):
    """A video exists but the manifest does not say so: trust the file, do not remake it."""
    m = jobs.load_manifest(acc.id, story_name)
    if not m or m["generate"]["status"] != "done":
        jobs.update(acc.id, story_name, "generate", status="done", error=None, note="existing video adopted")


def generate(acc, story_name, dry=False, force=False):
    """Make the mp4 for one story. Returns its path."""
    story = load_story(acc, story_name)
    name = story_name + ("_dry" if dry else "")
    video = acc.videos_dir / f"{name}.mp4"
    if not dry and video.exists() and not force:
        _adopt(acc, story_name)
        print(f"Video exists, not remade: {video}")
        return video
    if not dry:
        voice_file(acc)  # fail now if the voice file is missing, not after the frames
    from studio import frames, tts, video as vid  # heavy imports only when really generating
    try:
        with jobs.job(acc.id, name) as j:
            clips = []
            for i, scene in enumerate(story.SCENES):
                png = frames.scene_png(scene, j.dir / f"f{i}.png")
                wav = tts.speak(scene[0], acc.voice, j.dir / f"v{i}.wav", dry=dry)
                clips.append(vid.scene_clip(png, wav, j.dir / f"c{i}.mp4", i))
            vid.join(clips, j.video)
            vid.extract_audio(j.video, j.audio)
    except Exception as e:
        if not dry:
            jobs.update(acc.id, story_name, "generate", status="failed", error=f"{type(e).__name__}: {e}")
        raise
    if not dry:
        jobs.update(acc.id, story_name, "generate", status="done", error=None)
    # scratch files are already gone here. j.result is the kept mp4.
    print("Saved", j.result)
    return j.result


# ---------- upload ----------

def upload(acc, story_name, platforms=None, privacy=None):
    """Post to each platform that is not done yet. A failure on one does not stop the others.
    Returns True if every requested platform is done."""
    asked = list(platforms) if platforms else acc.platforms()
    if not asked:
        raise RunError(f"No platform is switched on for {acc.id}. Edit accounts\\{acc.id}.json")
    m = jobs.load_manifest(acc.id, story_name)
    video = jobs.video_path(acc.id, story_name)
    if not m or m["generate"]["status"] != "done" or not video.exists():
        raise RunError(f"No video yet for {acc.id}/{story_name}. Run: python run.py generate {acc.id} {story_name}")
    story = load_story(acc, story_name)

    ok = True
    for p in asked:
        if p not in jobs.PLATFORMS:
            raise RunError(f"Unknown platform {p!r}. Use one of {list(jobs.PLATFORMS)}.")
        if p not in acc.platforms():
            print(f"  {p}: switched off for {acc.id}. Skipped.")
            ok = False
            continue
        state = m[p]["status"]
        if state == "done":
            print(f"  {p}: already done ({m[p].get('id', '?')}). Skipped.")
            continue
        if state == "uploading":  # a hard stop mid-upload: it may or may not be live
            print(f"  {p}: last try did not finish. Look on {p}. If the post is there run:\n"
                  f"      python run.py mark {acc.id} {story_name} {p} done\n"
                  f"    if not, run:\n      python run.py mark {acc.id} {story_name} {p} pending")
            ok = False
            continue
        print(f"  {p}: uploading...")
        jobs.update(acc.id, story_name, p, status="uploading", error=None)
        module = importlib.import_module(f"studio.upload.{p}")
        try:
            result = (module.publish(acc, video, story, privacy=privacy) if p == "youtube"
                      else module.publish(acc, video, story))
        except BaseException as e:  # includes Ctrl+C: record it, then let it through
            jobs.update(acc.id, story_name, p, status="failed", error=f"{type(e).__name__}: {e}")
            if not isinstance(e, Exception):
                raise
            print(f"  {p}: FAILED: {type(e).__name__}: {e}")
            ok = False
            continue
        jobs.update(acc.id, story_name, p, status="done", id=str(result), error=None)
        print(f"  {p}: done ({result})")
        m = jobs.load_manifest(acc.id, story_name)
    return ok


# ---------- plan, status, mark ----------

def run_plan(path, day=None, generate_only=False, privacy=None):
    """Go through a weekly plan item by item. One bad item never stops the rest."""
    plan = load_plan(path)
    items = [i for i in plan.items if day is None or i.date == day]
    if not items:
        raise RunError(f"Nothing in {plan.path.name}" + (f" for {day}" if day else ""))
    failed = []
    for it in items:
        label = f"{it.account_id}/{it.story}"
        print(f"\n== {it.date} {label} -> {', '.join(it.platforms)}")
        try:
            acc = load_account(it.account_id)
            generate(acc, it.story)
            if not generate_only and not upload(acc, it.story, list(it.platforms), privacy):
                failed.append(label)
        except Exception as e:
            print(f"  FAILED: {type(e).__name__}: {e}")
            failed.append(label)
    print(f"\n{len(items) - len(failed)} of {len(items)} done.")
    if failed:
        print("Not done (run the same command again to retry only these):", ", ".join(failed))
    return not failed


def show_status(acc):
    files = sorted(acc.videos_dir.glob("*.job.json")) if acc.videos_dir.exists() else []
    if not files:
        print(f"No videos tracked for {acc.id} yet.")
    for f in files:
        try:
            m = jobs.load_manifest(acc.id, f.name[: -len(".job.json")])
        except RuntimeError as e:  # one damaged file must not hide the others
            print(f"{f.name[: -len('.job.json')]:<24} DAMAGED: {e}")
            continue
        cells = "  ".join(f"{s}: {m[s]['status']}" + (f" ({m[s]['id']})" if m[s].get("id") else "")
                          for s in jobs.SECTIONS)
        print(f"{m['story']:<24} {cells}")
        for s in jobs.SECTIONS:
            if m[s].get("error"):
                print(f"    {s} error: {m[s]['error'][:200]}")


def mark(acc, story_name, platform, status, media_id=None):
    """Fix a record by hand, e.g. the video was posted manually, so it must not be posted again."""
    if not jobs.video_path(acc.id, story_name).exists():
        raise RunError(f"No video {jobs.video_path(acc.id, story_name)}")
    _adopt(acc, story_name)
    jobs.update(acc.id, story_name, platform, status=status, error=None, **({"id": media_id} if media_id else {}))
    print(f"{acc.id}/{story_name}: {platform} marked {status}")


# ---------- command line ----------

def build_parser():
    ap = argparse.ArgumentParser(description="Make and post Shorts. Every command names the account.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, help_, story=True):
        p = sub.add_parser(name, help=help_)
        if name != "plan":
            p.add_argument("account", help="account id, e.g. myth_lantern")
        if story:
            p.add_argument("story", help="file name in stories\\<account>\\ without .py")
        return p

    g = add("generate", "make the video")
    g.add_argument("--dry", action="store_true", help="silent test, no Piper")
    g.add_argument("--force", action="store_true", help="make it again even if the mp4 exists")
    u = add("upload", "post an existing video")
    u.add_argument("--platform", choices=jobs.PLATFORMS, help="default: all switched on for the account")
    u.add_argument("--privacy", choices=PRIVACY, help="YouTube only. Default: the account's setting")
    pb = add("publish", "generate if needed, then upload")
    pb.add_argument("--platform", choices=jobs.PLATFORMS)
    pb.add_argument("--privacy", choices=PRIVACY)
    pl = sub.add_parser("plan", help="process a weekly plan file")
    pl.add_argument("file")
    pl.add_argument("--date", type=date.fromisoformat, help="only items on this day, YYYY-MM-DD")
    pl.add_argument("--generate-only", action="store_true")
    pl.add_argument("--privacy", choices=PRIVACY)
    add("status", "show what happened to each video", story=False)
    mk = add("mark", "set a platform to done or pending by hand")
    mk.add_argument("platform", choices=jobs.PLATFORMS)
    mk.add_argument("status", choices=("done", "pending"))
    mk.add_argument("--id", help="post id, if you want it on record")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "plan":
            return 0 if run_plan(a.file, a.date, a.generate_only, a.privacy) else 1
        acc = load_account(a.account)
        if a.cmd == "generate":
            generate(acc, a.story, dry=a.dry, force=a.force)
        elif a.cmd == "upload":
            return 0 if upload(acc, a.story, [a.platform] if a.platform else None, a.privacy) else 1
        elif a.cmd == "publish":
            generate(acc, a.story)
            return 0 if upload(acc, a.story, [a.platform] if a.platform else None, a.privacy) else 1
        elif a.cmd == "status":
            show_status(acc)
        elif a.cmd == "mark":
            mark(acc, a.story, a.platform, a.status, a.id)
    except (AccountError, PlanError, RunError) as e:
        print(f"Error: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())