"""python tests/test_planner.py  -> prints ok.
Checks: good plan, every kind of bad plan, all errors listed at once, missing_stories."""
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import accounts as A
from studio import planner as P

root = Path(tempfile.mkdtemp())
A.ACCOUNTS, A.SECRETS, A.STORIES, A.VIDEOS = (root / n for n in ("accounts", "secrets", "stories", "videos"))
A.ACCOUNTS.mkdir()
base = {"name": "N", "niche": "n", "tone": "t", "language": "en", "voice": "v"}
for acc_id, ig in (("aa_one", True), ("bb_two", False)):
    (A.ACCOUNTS / f"{acc_id}.json").write_text(json.dumps({
        **base, "id": acc_id,
        "platforms": {"youtube": {"enabled": True}, "instagram": {"enabled": ig}}}))


def plan_file(data):
    f = root / "p.json"
    f.write_text(json.dumps(data), encoding="utf-8")
    return f


def item(**kw):
    return {"story": "icarus", "date": "2026-12-07", "platforms": ["youtube"], **kw}


def bad(data, *words):
    try:
        P.load_plan(plan_file(data))
    except P.PlanError as e:
        assert all(w in str(e) for w in words), str(e)
        return str(e)
    raise AssertionError(f"expected PlanError for {words}")


# good plan: sorted by date then account
good = {"week": "2026-12-07", "accounts": {
    "bb_two": [item(story="haunted_house", date="2026-12-08")],
    "aa_one": [item(platforms=["youtube", "instagram"]), item(story="thor", date="2026-12-13")]}}
plan = P.load_plan(plan_file(good))
assert plan.week == date(2026, 12, 7)
assert [(i.account_id, i.story) for i in plan.items] == [("aa_one", "icarus"), ("bb_two", "haunted_house"), ("aa_one", "thor")]
assert plan.items[0].platforms == ("youtube", "instagram")

# missing_stories: writer's to-do list
(A.STORIES / "aa_one").mkdir(parents=True)
(A.STORIES / "aa_one" / "icarus.py").write_text("x")
assert sorted(i.story for i in P.missing_stories(plan)) == ["haunted_house", "thor"]

# bad plans
bad({"accounts": {}}, "'week' is required", "'accounts' is required")
bad({"week": "07-12-2026", "accounts": {"aa_one": [item()]}}, "not a date")
bad({"week": "2026-12-07", "accounts": {"nope": [item()]}}, "No account")
bad({"week": "2026-12-07", "accounts": {"aa_one": [item(date="2026-12-14")]}}, "outside the week")
bad({"week": "2026-12-07", "accounts": {"bb_two": [item(platforms=["instagram"])]}}, "not enabled for bb_two")
bad({"week": "2026-12-07", "accounts": {"aa_one": [item(platforms=["tiktok"])]}}, "'tiktok'")
bad({"week": "2026-12-07", "accounts": {"aa_one": [item(story="..\\evil")]}}, "'story' must be")
bad({"week": "2026-12-07", "accounts": {"aa_one": [item(), item()]}}, "listed twice")
bad({"week": "2026-12-07", "accounts": {"aa_one": [item(colour="red")]}}, "unknown key")
bad({"week": "2026-12-07", "accounts": {"aa_one": []}}, "non-empty list")
bad({"week": "2026-12-07", "accounts": {"aa_one": [item()]}, "extra": 1}, "unknown key")

# all problems at once, not one by one
msg = bad({"week": "2026-12-07", "accounts": {"aa_one": [item(date="2027-01-01", platforms=["tiktok"])], "nope": []}},
          "3 problem(s)")

# file problems
try:
    P.load_plan(root / "missing.json")
except P.PlanError as e:
    assert "not found" in str(e)
(root / "p.json").write_text("{oops", encoding="utf-8")
try:
    P.load_plan(root / "p.json")
except P.PlanError as e:
    assert "not valid JSON" in str(e)

print("ok")
