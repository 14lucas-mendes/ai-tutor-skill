"""The ``explainer`` template: a lesson told as one continuous illustrated story.

Standard library only. A story scene moves named pieces between named slots; a piece that enters
stays on screen, across scenes, until it leaves. ``validate_story`` checks the whole story and
``schedule`` turns its actions into events in lesson seconds, which ``remotion/src/explainer``
draws. The places and slots live in ``stage.json``, read by both sides.
"""

from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = "explainer"
_STAGE = json.loads((Path(__file__).resolve().parents[1] / "remotion" / "src" / "explainer" / "stage.json")
                    .read_text(encoding="utf-8"))
PLACES: dict[str, dict] = {name: place["slots"] for name, place in _STAGE["places"].items()}
EVERYWHERE: dict[str, dict] = _STAGE["everywhere"]

CHAPTERS = ("question", "how", "example", "summary")
MOODS = ("calm", "tired", "idea", "happy")
KINDS = {"paper": 5, "box": 7, "value": 8, "calendar": 10, "label": 14, "code": None}  # characters that fit
MAX_TITLE = 44
MAX_SHOW = 8  # on the machine's display

# action -> (required fields, optional fields); every action also takes ``at``
ACTIONS = {
    "enter": (("piece", "kind", "text", "to"), ("from", "language")),
    "move": (("piece", "to"), ()),
    "change": (("piece",), ("text", "mono", "line")),
    "leave": (("piece",), ()),
    "feed": (("text",), ("show",)),
    "deliver": (("piece", "text", "to"), ()),
    "go": (("to",), ()),
    "mood": (("to",), ()),
}
DURATIONS = {"enter": 0.5, "move": 0.7, "change": 0.4, "leave": 0.4, "feed": 1.95, "deliver": 2.05, "go": 2.0,
             "mood": 0.4}
JOIN_SECONDS = 1.3  # code born from labels
FEED_GAP = 0.9  # between two papers, or two boxes, on the belt
STAGGER = 0.25  # between actions without ``at``
LATE_SECONDS = 1.0

SCRIPT_FIELDS = {"schema_version", "template", "title", "lesson_id", "source_ids", "language", "subtitle_language",
                 "pronunciation", "pronunciation_cloud", "theme", "places", "music", "scenes"}
SCENE_FIELDS = {"story": {"type", "title", "chapter", "steps"}, "questions": {"type", "title", "items", "steps"}}
STEP_FIELDS = {"story": {"say", "actions"}, "questions": {"say", "show"}}


def is_story(script: dict) -> bool:
    return script.get("template") == TEMPLATE


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _undrawn(item: dict, known: set[str], where: str, errors: list[str]) -> None:
    for name in sorted(set(item) - known):
        errors.append(f"{where}the explainer does not draw {name}")


def _shape_error(action: object) -> str | None:
    """What is wrong with the action's own fields, before looking at the story."""

    if not isinstance(action, dict):
        return "each action is an object with do"
    do = action.get("do")
    if not isinstance(do, str) or do not in ACTIONS:
        return f"do must be one of {', '.join(ACTIONS)}"
    required, optional = ACTIONS[do]
    for name in required:
        if name not in action:
            return f"{do} needs {name}"
    for name in action:
        if name not in ("do", "at", *required, *optional):
            return f"{do} does not take {name}"
    for name in ("piece", "kind", "text", "to", "language", "show"):
        if name in action and not (isinstance(action[name], str) and action[name].strip()):
            return f"{name} must be text"
    if not isinstance(action.get("mono", False), bool):
        return "mono must be true or false"
    if "line" in action and (isinstance(action["line"], bool) or not isinstance(action["line"], int)):
        return "line must be a number"
    names = action.get("from", ["-"])
    if not isinstance(names, list) or not names or not all(isinstance(name, str) for name in names):
        return "from must list the names of labels"
    return None


def _text_error(kind: str, text: str) -> str | None:
    limit = KINDS[kind]
    if limit is not None and (len(text) > limit or "\n" in text):
        return f"a {kind} has at most {limit} characters, in one line"
    return None


class _Walk:
    """The story as the validator reads it: where the robot is and which piece is in which slot."""

    def __init__(self, places: list[str]):
        self.places = places
        self.place = places[0]
        self.pieces: dict[str, dict] = {}  # name -> kind, text, slot, place (None in a slot that is everywhere)
        self.fed = False

    def apply(self, action: dict) -> str | None:
        """Run one action; returns what is wrong with it, and then changes nothing."""

        return getattr(self, f"_{action['do']}")(action)

    def _slot(self, name: str, kind: str) -> tuple[str | None, str | None]:
        """``(place, error)`` of a slot that a ``kind`` wants to take now."""

        here = PLACES[self.place]
        if name not in here and name not in EVERYWHERE:
            return None, f"{self.place} has no slot {name!r}; it has {', '.join([*here, *EVERYWHERE])}"
        slot = here.get(name) or EVERYWHERE[name]
        place = self.place if name in here else None
        if kind not in slot["kinds"]:
            return None, f"{name} takes {', '.join(slot['kinds'])}, not {kind}"
        holders = {p["slot"]: owner for owner, p in self.pieces.items() if p["place"] == place}
        count = sum(p["slot"] == name and p["place"] == place for p in self.pieces.values())
        if count >= slot.get("many", 1):
            return None, f"{name} already holds {holders[name]}"
        missing = [other for other in slot.get("needs", []) if other not in holders]
        if missing:
            return None, f"{name} needs {' and '.join(slot['needs'])} first"
        return place, None

    def _known(self, name: str) -> str | None:
        piece = self.pieces.get(name)
        if piece is None:
            return f"no piece named {name!r} is on screen"
        if piece["place"] not in (None, self.place):
            return f"{name} stayed in {piece['place']}, and the robot is in {self.place}"
        return None

    def _enter(self, action: dict) -> str | None:
        name, kind, text, to = (action[key] for key in ("piece", "kind", "text", "to"))
        if kind not in KINDS:
            return f"kind must be one of {', '.join(KINDS)}"
        if name in self.pieces:
            return f"{name} is already on screen; let it leave or use another name"
        place, error = self._slot(to, kind)
        if error := error or _text_error(kind, text):
            return error
        if kind == "code":
            if error := self._code_error(action, PLACES[self.place].get(to) or EVERYWHERE[to]):
                return error
        elif "from" in action or "language" in action:
            return "only code takes from and language"
        for part in action.get("from", []):
            self.pieces.pop(part, None)
        self.pieces[name] = {"kind": kind, "text": text, "slot": to, "place": place}
        return None

    def _code_error(self, action: dict, slot: dict) -> str | None:
        lines, limit, columns = action["text"].split("\n"), slot["lines"], slot["columns"]
        if len(lines) > limit or max(map(len, lines)) > columns:
            return f"{action['to']} takes {limit} line{'s' if limit > 1 else ''} of up to {columns} characters"
        if "language" not in action:
            return "code needs its language (python, sql, ... or text)"
        for part in action.get("from", []):
            if error := self._known(part):
                return error
            if self.pieces[part]["kind"] != "label":
                return f"{part} is a {self.pieces[part]['kind']}; code is born from labels"
            if self.pieces[part]["text"] not in action["text"]:
                return f"the code does not contain {self.pieces[part]['text']!r}, the text of {part}"
        return None

    def _move(self, action: dict) -> str | None:
        if error := self._known(action["piece"]):
            return error
        piece = self.pieces[action["piece"]]
        place, error = self._slot(action["to"], piece["kind"])
        if error:
            return error
        piece.update(slot=action["to"], place=place)
        return None

    def _change(self, action: dict) -> str | None:
        if error := self._known(action["piece"]):
            return error
        piece = self.pieces[action["piece"]]
        if piece["kind"] == "code":
            total = len(piece["text"].split("\n"))
            if "text" in action or "mono" in action or "line" not in action:
                return "code changes only its line (the highlighted one; 0 for none)"
            return None if 0 <= action["line"] <= total else f"line must be between 0 and {total}"
        if "text" not in action or "line" in action:
            return "change needs text (line is only for code)"
        if "mono" in action and piece["kind"] != "label":
            return "mono is only for labels"
        if error := _text_error(piece["kind"], action["text"]):
            return error
        piece["text"] = action["text"]
        return None

    def _leave(self, action: dict) -> str | None:
        if error := self._known(action["piece"]):
            return error
        del self.pieces[action["piece"]]
        return None

    def _feed(self, action: dict) -> str | None:
        if self.place != "factory":
            return "feed happens in the factory; go there first"
        if len(action.get("show", "")) > MAX_SHOW:
            return f"show has at most {MAX_SHOW} characters"
        if error := _text_error("paper", action["text"]):
            return error
        self.fed = True
        return None

    def _deliver(self, action: dict) -> str | None:
        if self.place != "factory" or not self.fed:
            return "deliver needs a feed before it"
        if error := self._enter({**action, "kind": "box"}):
            return error
        self.fed = False
        return None

    def _go(self, action: dict) -> str | None:
        if action["to"] not in self.places:
            return f"places does not list {action['to']!r}"
        if action["to"] == self.place:
            return f"the robot is already in {self.place}"
        self.place = action["to"]
        return None

    def _mood(self, action: dict) -> str | None:
        return None if action["to"] in MOODS else f"mood must be one of {', '.join(MOODS)}"


def _places_error(places: object) -> bool:
    return (not isinstance(places, list) or not places or not all(isinstance(p, str) and p in PLACES for p in places)
            or len(set(places)) != len(places))


def validate_story(script: dict, errors: list[str]) -> None:
    """The rules of the ``explainer`` template; without it, only that no story scene is there."""

    scenes = [(number, scene) for number, scene in enumerate(script["scenes"], 1) if isinstance(scene, dict)]
    if "template" in script and script["template"] != TEMPLATE:
        errors.append(f"template must be {TEMPLATE}, or absent for the classroom look")
        return
    if not is_story(script):
        if any(scene.get("type") == "story" for _, scene in scenes):
            errors.append(f'story scenes need "template": "{TEMPLATE}" at the top of the script')
        return
    _undrawn(script, SCRIPT_FIELDS, "", errors)
    if not isinstance(script.get("music", True), bool):
        errors.append("music must be true or false")
    places = script.get("places")
    if bad_places := _places_error(places):
        errors.append(f"places must list each place of the story once, from left to right: {', '.join(PLACES)}")
    walk = None if bad_places else _Walk(places)
    reached = 0
    for number, scene in scenes:
        where = f"scene {number}"
        kind = scene.get("type")
        if kind not in ("story", "questions") or (kind == "questions" and number != len(script["scenes"])):
            errors.append(f"{where}: the explainer takes story scenes and the final questions")
            continue
        _undrawn(scene, SCENE_FIELDS[kind], f"{where}: ", errors)
        if isinstance(scene.get("title"), str) and len(scene["title"].replace("`", "")) > MAX_TITLE:
            errors.append(f"{where}: title has at most {MAX_TITLE} characters")
        if kind == "story":
            chapter = scene.get("chapter")
            if not isinstance(chapter, str) or chapter not in CHAPTERS:
                errors.append(f"{where}: chapter must be one of {', '.join(CHAPTERS)}")
            elif CHAPTERS.index(chapter) < reached:
                errors.append(f"{where}: chapter {chapter} comes after {CHAPTERS[reached]}; chapters never go back")
            else:
                reached = CHAPTERS.index(chapter)
        steps = scene.get("steps")
        for index, step in enumerate(steps if isinstance(steps, list) else [], 1):
            if not isinstance(step, dict):
                continue
            at = f"{where} step {index}"
            _undrawn(step, STEP_FIELDS[kind], f"{at}: ", errors)
            actions = step.get("actions", [])
            if not isinstance(actions, list):
                errors.append(f"{at}: actions must be a list")
                continue
            for order, action in enumerate(actions, 1):
                error = _shape_error(action) or (walk.apply(action) if walk else None)
                if error:
                    errors.append(f"{at} action {order}: {error}")


# ---------------------------------------------------------------------------
# Timeline
# ---------------------------------------------------------------------------

def _duration(action: dict) -> float:
    return JOIN_SECONDS if action.get("from") else DURATIONS[action["do"]]


def _walk_seconds(place: int, other: int) -> float:
    """Two seconds to the next place and one more for each place in between, so the camera never runs."""

    return DURATIONS["go"] + abs(other - place) - 1


def schedule(scenes: list[dict], places: list[str]) -> tuple[list[dict], list[str]]:
    """``(events, warnings)`` of a valid story, from the scenes of the props (``at`` already has ``at_s``).

    An action starts with its words, or as soon as what it needs is free: its piece, its slot, the
    machine, the robot. Walking waits for everything, and everything waits for walking. An action that
    starts more than ``LATE_SECONDS`` after its words, or without a cue after its step, gives a warning.
    """

    events: list[dict] = []
    warnings: list[str] = []
    pieces: dict[str, float] = {}  # when each piece is free
    slots: dict[tuple[int | None, str], float] = {}  # when each slot is free
    held: dict[str, tuple[int | None, str]] = {}
    place, walked, busy, last = 0, 0.0, 0.0, 0.0
    last_feed = last_box = -DURATIONS["deliver"]

    for scene in scenes:
        for step in scene["steps"]:
            for order, action in enumerate(step["step"].get("actions", []), 1):
                do, name, seconds = action["do"], action.get("piece"), _duration(action)
                if "at_s" in action:
                    wanted = step["start"] + action["at_s"]
                else:
                    wanted = step["start"] + 0.1 if order == 1 else max(step["start"] + 0.1, last + STAGGER)
                needs = [wanted, walked, last]
                if name:
                    needs.append(pieces.get(name, 0.0))
                needs += [pieces.get(part, 0.0) for part in action.get("from", [])]
                slot = None
                if do in ("enter", "move", "deliver"):
                    slot = (place if action["to"] in PLACES[places[place]] else None, action["to"])
                    needs.append(slots.get(slot, 0.0))
                if do == "feed":
                    needs += [last_feed + FEED_GAP, last_box + 0.2]
                if do == "deliver":
                    needs += [last_feed + DURATIONS["feed"], last_box + FEED_GAP]
                if do == "go":
                    needs.append(busy)
                    seconds = _walk_seconds(place, places.index(action["to"]))
                    place = places.index(action["to"])
                start = max(needs)
                end = start + seconds
                if start - wanted > LATE_SECONDS if "at_s" in action else start > step["end"]:
                    late = f"{start - wanted:.1f} s after its words" if "at_s" in action else "after its step ended"
                    warnings.append(f"{step['id']} action {order} ({do}) starts {late}; "
                                    "say more in the step or move the action to the next one")
                if do == "feed":
                    last_feed = start
                if do == "deliver":
                    last_box = start
                if do == "go":
                    walked = end
                if name:
                    pieces[name] = end
                    if name in held and do in ("move", "leave"):
                        slots[held.pop(name)] = start + seconds / 2
                    if slot:
                        held[name] = slot
                for part in action.get("from", []):
                    if part in held:
                        slots[held.pop(part)] = end
                event = {key: value for key, value in action.items() if key not in ("at", "at_s", "to")}
                event.update(t=round(start, 4), d=seconds, place=place)
                if slot:
                    event["slot"] = action["to"]
                if do == "deliver":
                    event["kind"] = "box"
                if do == "mood":
                    event["mood"] = action["to"]
                events.append(event)
                last, busy = start, max(busy, end)

    # The questions have a place of their own at the end of the road; the strip would cover them.
    start = round(max(scenes[-1]["start"], busy), 4)
    events.append({"do": "go", "t": start, "d": _walk_seconds(place, len(places)), "place": len(places)})
    events += [{"do": "leave", "piece": name, "t": start, "d": DURATIONS["leave"], "place": len(places)}
               for name, (where, _) in held.items() if where is None]
    return events, warnings
