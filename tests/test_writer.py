"""Offline check of the story writer. Run: python -m pytest tests\test_writer.py
Uses a fake LLM, so no Ollama needed."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from studio import writer

GOOD = {
    "title": "Test Story", "description": "Short text.", "tags": ["Test Tag", "myth"],
    "scenes": [{"narration": f"Scene {i}.", "mood": "night", "sun": "low",
                "sea": i % 2 == 0, "figure": "center"} for i in range(3)],
}


def test_retry_then_write():
    replies = [json.dumps({**GOOD, "scenes": GOOD["scenes"][:2]}),   # wrong count
               "not json at all",                                    # bad json
               json.dumps(GOOD)]                                     # good
    calls = []

    def fake(messages):
        calls.append(messages)
        return replies[len(calls) - 1]

    with tempfile.TemporaryDirectory() as d:
        path = writer.write_story({"title": "Test Story", "idea": "x", "duration": 10,
                                   "scenes": 3}, {}, chat=fake, out_dir=d)
        ns = {}
        exec(path.read_text(encoding="utf-8"), ns)
    assert len(calls) == 3
    assert ns["TITLE"] == "Test Story" and ns["TAGS"] == ["test tag", "myth"]
    assert "#testtag" in ns["DESCRIPTION"]
    assert len(ns["SCENES"]) == 3 and all(len(s) == 9 for s in ns["SCENES"])
    assert ns["SCENES"][0][3] == (540, 650, 180)  # sun "low"


def test_gives_up_after_three_bad_replies():
    try:
        writer.write_story({"title": "T", "idea": "x", "duration": 10, "scenes": 3}, {},
                           chat=lambda m: "{}", out_dir=tempfile.gettempdir())
    except RuntimeError:
        return
    raise AssertionError("should have raised")


if __name__ == "__main__":
    test_retry_then_write()
    test_gives_up_after_three_bad_replies()
    print("ok")
