"""Weekly plan: plans\\week-YYYY-MM-DD.json. Load and check only. No scheduler.

    from studio.planner import load_plan, missing_stories
    plan = load_plan("plans/week-2026-12-07.json")
    for item in plan.items:           # sorted by date, account, story
        print(item.date, item.account_id, item.story, item.platforms)

load_plan collects ALL problems and raises one PlanError that lists them,
so you fix the file once, not one error at a time.
Story files are NOT required to exist yet (the writer can make them).
Ask missing_stories(plan) which ones still need writing.
"""
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from .accounts import STORY_RE, AccountError, load_account

_TOP = {"week", "accounts"}
_ITEM = {"story", "date", "platforms"}


class PlanError(ValueError):
    """The plan file has problems. The message lists every one."""


@dataclass(frozen=True)
class PlanItem:
    account_id: str
    story: str
    date: date
    platforms: tuple


@dataclass(frozen=True)
class Plan:
    week: date          # first day of the week
    items: tuple        # PlanItem, sorted by date, account, story
    path: Path


def _day(text, where, errors):
    try:
        return date.fromisoformat(text) if isinstance(text, str) else None
    except ValueError:
        pass
    errors.append(f"{where}: {text!r} is not a date. Use YYYY-MM-DD.")
    return None


def load_plan(path):
    path = Path(path)
    if not path.exists():
        raise PlanError(f"Plan file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise PlanError(f"{path.name} is not valid JSON: {e}") from None
    if not isinstance(raw, dict):
        raise PlanError(f"{path.name}: file must hold one JSON object.")

    errors = []
    extra = sorted(set(raw) - _TOP)
    if extra:
        errors.append(f"unknown key(s) {extra}. Allowed: {sorted(_TOP)}")

    week = _day(raw.get("week"), "'week'", errors)
    if week is None and "week" not in raw:
        errors.append("'week' is required, like \"2026-12-07\".")
    last = week + timedelta(days=6) if week else None

    accounts = raw.get("accounts")
    if not isinstance(accounts, dict) or not accounts:
        errors.append("'accounts' is required: an object of account id -> list of items.")
        accounts = {}

    items, seen = [], set()
    for acc_id, entries in accounts.items():
        try:
            acc = load_account(acc_id)
        except AccountError as e:
            errors.append(f"{acc_id}: {e}")
            continue
        if not isinstance(entries, list) or not entries:
            errors.append(f"{acc_id}: needs a non-empty list of items.")
            continue
        for n, e in enumerate(entries, 1):
            where = f"{acc_id} item {n}"
            if not isinstance(e, dict):
                errors.append(f"{where}: must be an object.")
                continue
            extra = sorted(set(e) - _ITEM)
            if extra:
                errors.append(f"{where}: unknown key(s) {extra}. Allowed: {sorted(_ITEM)}")
            story = e.get("story")
            if not isinstance(story, str) or not STORY_RE.match(story):
                errors.append(f"{where}: 'story' must be a file name like icarus (a-z, 0-9, _), got {story!r}.")
                continue
            day = _day(e.get("date"), f"{where} 'date'", errors)
            if day and week and not week <= day <= last:
                errors.append(f"{where}: date {day} is outside the week {week} to {last}.")
            plats = e.get("platforms")
            if not isinstance(plats, list) or not plats or not all(isinstance(p, str) for p in plats):
                errors.append(f"{where}: 'platforms' must be a list like [\"youtube\", \"instagram\"].")
                continue
            if len(set(plats)) != len(plats):
                errors.append(f"{where}: 'platforms' has a repeat.")
            for p in plats:
                if p not in acc.platforms():  # unknown name or switched off in accounts\<id>.json
                    errors.append(f"{where}: platform {p!r} is not enabled for {acc_id}. "
                                  f"Enabled: {acc.platforms() or 'none'}.")
            if (acc_id, story, day) in seen:
                errors.append(f"{where}: story {story!r} is listed twice for {day}.")
            seen.add((acc_id, story, day))
            if day:
                items.append(PlanItem(acc_id, story, day, tuple(plats)))

    if errors:
        raise PlanError(f"{path.name} has {len(errors)} problem(s):\n  - " + "\n  - ".join(errors))
    items.sort(key=lambda i: (i.date, i.account_id, i.story))
    return Plan(week, tuple(items), path)


def missing_stories(plan):
    """Plan items whose stories\\<account>\\<story>.py does not exist yet (the writer's to-do list)."""
    return [i for i in plan.items
            if not (load_account(i.account_id).stories_dir / f"{i.story}.py").exists()]