"""LLM writes a story as JSON. We check it, then write stories/<slug>.py.

The LLM never writes code or drawing numbers. It picks names from the menus
below. This file maps the names to the scene tuples frames.py already draws,
so frames.py stays untouched.
"""
import json
import os
import re
from pathlib import Path

import requests

# Sky colours and positions are copied from stories that already render fine.
MOODS = {
    "night": ((8, 12, 35), (45, 65, 100)),
    "dawn": ((45, 55, 100), (155, 105, 95)),
    "dusk": ((35, 10, 35), (115, 45, 55)),
    "storm": ((10, 20, 45), (30, 65, 95)),
    "deep": ((5, 20, 45), (20, 65, 85)),
    "grim": ((20, 35, 40), (70, 80, 75)),
}
SUNS = {"none": None, "low": (540, 650, 180), "mid": (540, 450, 180)}
FIGURES = {"none": None, "center": (540, 900, 0), "left": (270, 950, 0)}

WORDS_PER_SECOND = 2.4  # shortcut: Piper speed guess, tune after a real render
TRIES = 3


def slugify(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def ask_llm(messages):
    """Ollama chat call. Needs LLM_MODEL in .env, e.g. llama3.2:3b."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    model = os.environ.get("LLM_MODEL")
    if not model:
        raise SystemExit("Set LLM_MODEL in .env, e.g. LLM_MODEL=llama3.2:3b")
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    r = requests.post(
        f"{url}/api/chat",
        json={"model": model, "messages": messages, "stream": False,
              "format": "json", "options": {"temperature": 0.8}},
        timeout=1800,  # CPU only, can be slow
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


def check(data, n):
    """Raise ValueError with a plain message the LLM can act on."""
    if not isinstance(data, dict):
        raise ValueError("reply must be one JSON object")
    for k in ("title", "description"):
        if not str(data.get(k, "")).strip():
            raise ValueError(f"missing {k}")
    tags = data.get("tags")
    if not isinstance(tags, list) or not tags:
        raise ValueError("tags must be a non-empty list")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != n:
        got = len(scenes) if isinstance(scenes, list) else "no"
        raise ValueError(f"need exactly {n} scenes, got {got}")
    for i, s in enumerate(scenes, 1):
        if not isinstance(s, dict) or not str(s.get("narration", "")).strip():
            raise ValueError(f"scene {i}: narration is empty")
        for key, menu in (("mood", MOODS), ("sun", SUNS), ("figure", FIGURES)):
            if s.get(key) not in menu:
                raise ValueError(f"scene {i}: {key} must be one of {list(menu)}")
        if not isinstance(s.get("sea"), bool):
            raise ValueError(f"scene {i}: sea must be true or false")


def to_py(data):
    """Story file text. Same names run.py and the uploaders read."""
    tags = [str(t).lower().strip() for t in data["tags"]]
    hashtags = " ".join("#" + re.sub(r"\W+", "", t) for t in tags[:7])
    desc = f"{data['description'].strip()}\n\n{hashtags}"
    rows = []
    for s in data["scenes"]:
        top, bottom = MOODS[s["mood"]]
        # tuple order is explained in studio/frames.py; tower, wings, feathers stay off
        row = (s["narration"].strip(), top, bottom, SUNS[s["sun"]], s["sea"],
               False, FIGURES[s["figure"]], False, False)
        rows.append(f"    {row!r},\n")
    return (f'"""Written by studio/writer.py."""\n\n'
            f"TITLE = {data['title'].strip()!r}\n\n"
            f"DESCRIPTION = {desc!r}\n\n"
            f"TAGS = {tags!r}\n\n"
            f"SCENES = [\n{''.join(rows)}]\n")


def prompt(item, cfg):
    n = item["scenes"]
    words = max(6, round(item["duration"] * WORDS_PER_SECOND / n))
    return f"""Write a short narrated story for a vertical video channel.
Channel niche: {cfg.get("niche", "")}
Tone: {cfg.get("tone", "")}
Language: {cfg.get("language", "English")}
Title idea: {item["title"]}
Story idea: {item["idea"]}

Write exactly {n} scenes. Each narration is about {words} words, simple spoken words.
Scene 1 is a hook. The last scene is a strong ending.

Reply with JSON only, this shape:
{{"title": "video title",
 "description": "2 or 3 sentences for the video description",
 "tags": ["6 to 9 lowercase tags"],
 "scenes": [{{"narration": "...", "mood": one of {list(MOODS)},
   "sun": one of {list(SUNS)}, "sea": true or false,
   "figure": one of {list(FIGURES)}}}]}}"""


def write_story(item, cfg, chat=ask_llm, out_dir="stories"):
    """Ask the LLM, check, retry with the error. Return the story file path."""
    n = item["scenes"]
    messages = [
        {"role": "system", "content": "You write story scripts. Reply with JSON only."},
        {"role": "user", "content": prompt(item, cfg)},
    ]
    err = None
    for attempt in range(1, TRIES + 1):
        raw = chat(messages)
        try:
            data = json.loads(raw)
            check(data, n)
            break
        except ValueError as e:  # JSONDecodeError is a ValueError too
            err = e
            print(f"  writer try {attempt}/{TRIES} rejected: {e}")
            messages += [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"Problem: {e}. Fix it and send the full JSON again."},
            ]
    else:
        raise RuntimeError(f"LLM could not write a valid story: {err}")

    slug = item.get("slug") or slugify(item["title"])
    path = Path(out_dir) / f"{slug}.py"
    path.parent.mkdir(exist_ok=True)
    path.write_text(to_py(data), encoding="utf-8")
    return path
