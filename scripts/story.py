"""The ``explainer`` template: a lesson told as one continuous movement of simple pieces.

Standard library only. The script says what happens (a number enters, three signs become a block, the
block opens); ``validate_story`` checks the whole story, and ``schedule`` decides when and where: it
turns the actions into pieces with their movements, in lesson seconds and pixels of the 1920x1080
screen. ``remotion/src/explainer`` only draws them. No script ever has a position: a piece goes to an
area, and each area arranges what it holds.
"""

from __future__ import annotations

import copy
import re

TEMPLATE = "explainer"
TONES = ("amber", "cyan", "orange", "gray")
# kind -> (characters that fit, font size, tone)
KINDS = {"chip": (10, 54, "amber"), "word": (16, 46, "gray"), "sign": (2, 84, "gray"), "block": (12, 46, "cyan"),
         "code": (None, 0, "")}
MAX_TITLE = 44
MAX_SYMBOL = 3

# area -> the kinds it takes
AREAS = {"loose": ("chip", "word", "sign"),
         **{f"row_{n}": ("chip", "word", "sign") for n in (1, 2, 3)},
         "left": ("chip", "word", "block"), "center": ("chip", "word", "block", "code"), "right": ("chip", "word", "block"),
         "over_left": ("word",), "over_center": ("word",), "over_right": ("word",), "below": ("word", "code")}
ROWS = ("row_1", "row_2", "row_3")
COLUMN_X = {"left": 350, "center": 960, "right": 1570}
# Far enough from each other for eight of the widest chips, floating.
LOOSE_SPOTS = ((470, 340), (1330, 270), (700, 770), (1480, 760), (930, 480), (400, 615), (1580, 460), (1180, 620))
CODE_ROOM = {"center": (8, 44), "block": (8, 44), "below": (1, 50)}  # lines, characters

BLOCK = 236
NAME_DROP = 168  # from the middle of a block to the middle of the name under it
MONO = 0.6  # width of a Geist Mono character, in font sizes
LINE = 1.36  # line height of the code

# action -> (required fields, optional fields); every action also takes ``at``
ACTIONS = {
    "enter": (("piece", "kind", "text", "to"), ("tone", "mono", "symbol", "language", "from", "out_of")),
    "move": (("piece", "to"), ()),
    "change": (("piece",), ("text", "tone", "mono", "line")),
    "leave": (("piece",), ()),
    "link": (("piece", "to"), ()),
    "send": (("piece", "to"), ()),
    "open": (("piece", "text", "language"), ()),
    "close": (("piece",), ()),
}
DURATIONS = {"enter": 0.7, "move": 1.1, "change": 0.5, "leave": 0.5, "link": 0.7, "send": 1.1, "open": 1.7, "close": 1.4}
JOIN_SECONDS = 1.5  # a piece born from others
STAGGER = 0.25  # between actions without ``at``
SPREAD = 0.12  # between the pieces of one action
LATE_SECONDS = 1.0

SCRIPT_FIELDS = {"schema_version", "template", "title", "lesson_id", "source_ids", "language", "subtitle_language",
                 "pronunciation", "pronunciation_cloud", "theme", "music", "scenes"}
SCENE_FIELDS = {"story": {"type", "title", "steps"}, "questions": {"type", "title", "items", "steps"}}
STEP_FIELDS = {"story": {"say", "actions"}, "questions": {"say", "show"}}


def is_story(script: dict) -> bool:
    return script.get("template") == TEMPLATE


def _names(value: object) -> list:
    return value if isinstance(value, list) else [value]


# ---------------------------------------------------------------------------
# Sizes and arrangement
# ---------------------------------------------------------------------------

def _text_width(text: str, size: float, mono: bool = False) -> float:
    """Width of one line, a little over the real one: Geist Mono, or bold Geist by kind of letter."""

    if mono:
        return len(text) * MONO * size
    return size * sum(1.1 if c > "\u2e80" else 1.02 if c in "WM@%" else 0.76 if c.isupper() else 0.92 if c in "mw"
                      else 0.42 if c in "iljtfr.,:;!|' " else 0.64 for c in text)


def _measure(piece: dict) -> None:
    """Set the width and height of a piece from its text."""

    kind, text = piece["kind"], piece["text"]
    if kind == "chip":
        piece.update(w=max(130, _text_width(text, 54) + 64), h=92)
    elif kind == "word":
        piece.update(w=_text_width(text, 46, piece["mono"]) + 8, h=60)
    elif kind == "sign":
        piece.update(w=max(60, _text_width(text, 84)), h=60)
    elif kind == "block":
        piece.update(w=BLOCK, h=BLOCK)


def _code_shape(text: str, below: bool) -> dict:
    """Font size, line height and card of a piece of code."""

    lines = text.split("\n")
    columns = max(map(len, lines))
    size = min(56, 1400 / (MONO * columns)) if below else min(56, 1100 / (MONO * columns), 500 / (LINE * len(lines)))
    row = LINE * size
    return {"size": size, "row": row, "w": MONO * size * columns + 110, "h": row * len(lines) + (30 if below else 70)}


def _place_in_code(word: str, text: str) -> tuple[float, float] | None:
    """Character and line (from the middle of the code) of the middle of ``word``, or ``None``."""

    lines = text.split("\n")
    for number, line in enumerate(lines):
        if found := re.search(rf"(?<!\w){re.escape(word)}(?!\w)", line):
            return ((found.start() + found.end()) / 2 - max(map(len, lines)) / 2, number + 0.5 - len(lines) / 2)
    return None


def _group(area: str) -> str:
    return "rows" if area in ROWS else area


def _arrange(group: str, pieces: list[dict]) -> dict[int, tuple[float, float, float]] | None:
    """``id -> (x, y, scale)`` of the pieces of a group, in order of arrival; ``None`` when they do not fit."""

    if group == "loose":
        return {p["id"]: (x, y, 1) for p, (x, y) in zip(pieces, LOOSE_SPOTS)} if len(pieces) <= len(LOOSE_SPOTS) else None
    if group == "rows":
        return _arrange_rows(pieces)
    if group == "below" or group.startswith("over_"):
        x, y, room = (960, 890, 1640) if group == "below" else (COLUMN_X[group[5:]], 262, 520)
        return {p["id"]: (x, y, 1) for p in pieces} if len(pieces) <= 1 and all(p["w"] <= room for p in pieces) else None
    if any(p["kind"] == "code" for p in pieces):
        return {pieces[0]["id"]: (960, 520, 1)} if len(pieces) == 1 else None
    return _arrange_column(group, pieces)


def _arrange_rows(pieces: list[dict]) -> dict | None:
    """A table: the first pieces of each row share a column, then the second ones, and so on."""

    rows = [row for row in ([p for p in pieces if p["area"] == area] for area in ROWS) if row]
    widths = [max(row[n]["w"] for row in rows if n < len(row)) for n in range(max(map(len, rows), default=0))]
    gap = 44
    total = sum(widths) + gap * (len(widths) - 1)
    if total > 1640:
        return None
    places, x = {}, 960 - total / 2
    for n, width in enumerate(widths):
        for number, row in enumerate(rows):
            if n < len(row):
                places[row[n]["id"]] = (x + width / 2, 540 + 150 * (number - (len(rows) - 1) / 2), 1)
        x += width + gap
    return places


def _arrange_column(group: str, pieces: list[dict]) -> dict | None:
    """Words and blocks one under the other; chips too, or two by two when there are more than three."""

    pair = 2 if sum(p["kind"] == "chip" for p in pieces) > 3 else 1
    lines: list[list[dict]] = []
    for p in pieces:
        if p["kind"] == "chip" and lines and lines[-1][0]["kind"] == "chip" and len(lines[-1]) < pair:
            lines[-1].append(p)
        else:
            lines.append([p])

    def scale(p: dict) -> float:
        return 0.7 if p["kind"] == "block" and group != "center" else 1

    def height(p: dict) -> float:
        return (p["h"] + (68 if p["kind"] == "block" else 0)) * scale(p)

    gap, room = 34, 620 if group == "center" else 520
    total = sum(max(map(height, line)) for line in lines) + gap * (len(lines) - 1)
    if total > 480 or any(sum(p["w"] * scale(p) for p in line) + gap * (len(line) - 1) > room for line in lines):
        return None
    places, y = {}, 550 - total / 2
    for line in lines:
        x = COLUMN_X[group] - (sum(p["w"] * scale(p) for p in line) + gap * (len(line) - 1)) / 2
        for p in line:
            middle = p["h"] * scale(p) / 2 if p["kind"] == "block" else max(map(height, line)) / 2
            places[p["id"]] = (x + p["w"] * scale(p) / 2, y + middle, scale(p))
            x += p["w"] * scale(p) + gap
        y += max(map(height, line)) + gap
    return places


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
    for name in ("kind", "text", "to", "language", "out_of", "symbol", "tone"):
        if name in action and not (isinstance(action[name], str) and action[name].strip()):
            return f"{name} must be text"
    for name in ("piece", "from"):
        if name not in action:
            continue
        names = _names(action[name])
        if name == "from" and not isinstance(action[name], list) or not names or not all(isinstance(n, str) and n.strip() for n in names):
            return f"{name} must name pieces"
        if repeated := next((n for n in names if names.count(n) > 1), None):
            return f"{name} names {repeated} twice"
    if do in ("enter", "open", "close") and isinstance(action["piece"], list):
        return f"{do} takes one piece"
    if action.get("tone", TONES[0]) not in TONES:
        return f"tone must be one of {', '.join(TONES)}"
    if not isinstance(action.get("mono", False), bool):
        return "mono must be true or false"
    if "line" in action and (isinstance(action["line"], bool) or not isinstance(action["line"], int)):
        return "line must be a number"
    return None


def _text_error(kind: str, text: str) -> str | None:
    limit = KINDS[kind][0]
    if len(text) > limit or "\n" in text:
        return f"a {kind} has at most {limit} characters, in one line"
    return None


def _code_error(where: str, text: str) -> str | None:
    lines, columns = CODE_ROOM[where]
    if text.count("\n") + 1 > lines or max(map(len, text.split("\n"))) > columns:
        name = "a block" if where == "block" else where
        return f"{name} takes {lines} line{'s' if lines > 1 else ''} of up to {columns} characters"
    return None


class _Stage:
    """What is on screen after each action. The validator and the timeline read the same story from it."""

    def __init__(self) -> None:
        self.pieces: dict[str, dict] = {}  # name -> id, name, kind, text, tone, mono, symbol, area, order, w, h
        self.links: set[frozenset[str]] = set()
        self.focus: str | None = None  # the open block, or the code in the center: it has the screen for itself
        self.count = 0

    def apply(self, action: dict) -> str | None:
        """Run one action; returns what is wrong with it, and then changes nothing."""

        before = copy.deepcopy(self.__dict__)
        error = self._focus_error(action) or getattr(self, f"_{action['do']}")(action) or self._room_error(action)
        if error:
            self.__dict__.update(before)
        return error

    def group(self, name: str) -> list[dict]:
        return sorted((p for p in self.pieces.values() if _group(p["area"]) == name), key=lambda p: p["order"])

    def crowd(self) -> str | None:
        """Two arrangements that would cover each other if they stayed."""

        used = {"loose" if area == "loose" else "rows" if area in ROWS else "columns"
                for area in (p["area"] for name, p in self.pieces.items() if name != self.focus) if area != "below"}
        order = [name for name in ("loose", "rows", "columns") if name in used]
        return f"{order[0]} and {order[1]} share the screen when the step ends" if len(order) > 1 else None

    def _next(self) -> int:
        self.count += 1
        return self.count

    def _unknown(self, name: str) -> str | None:
        return None if name in self.pieces else f"no piece named {name!r} is on screen"

    def _focus_error(self, action: dict) -> str | None:
        if self.focus is None:
            return None
        do, names = action["do"], _names(action["piece"])
        below = [action["to"]] if "to" in action else []
        below += [self.pieces[n]["area"] for n in [*names, *action.get("from", [])] if n in self.pieces and n != self.focus]
        if self.focus in names and do in ("change", "close", "leave", "open") or do != "link" and below and set(below) == {"below"}:
            return None
        if any(n not in self.pieces for n in names) and do != "enter":
            return None  # the action itself says so
        block = self.pieces[self.focus]["kind"] == "block"
        return f"{self.focus} is open; close it first" if block else f"{self.focus} is on screen to be read; let it leave first"

    def _room_error(self, action: dict) -> str | None:
        if action["do"] not in ("enter", "move", "change"):
            return None
        names = _names(action["piece"])
        for area in dict.fromkeys(self.pieces[name]["area"] for name in names):
            if _arrange(_group(area), self.group(_group(area))) is None:
                return f"{area} has no room for {', '.join(names)}"
        return None

    def _enter(self, action: dict) -> str | None:
        name, kind, text, area = (action[key] for key in ("piece", "kind", "text", "to"))
        if kind not in KINDS:
            return f"kind must be one of {', '.join(KINDS)}"
        if name in self.pieces:
            return f"{name} is already on screen; let it leave or use another name"
        if error := self._area_error(area, kind):
            return error
        if kind != "code" and "language" in action:
            return "only code takes language"
        if kind != "block" and "symbol" in action:
            return "only a block takes symbol"
        if len(action.get("symbol", "")) > MAX_SYMBOL:
            return f"symbol has at most {MAX_SYMBOL} characters"
        if kind != "word" and "mono" in action:
            return "only a word takes mono"
        if kind == "code":
            if "tone" in action:
                return "code has its own colors"
            if error := _code_error(area, text):
                return error
            if "language" not in action:
                return "code needs its language (python, sql, ... or text)"
        elif error := _text_error(kind, text):
            return error
        if "from" in action and "out_of" in action:
            return "a piece is born from others or out of a block, not both"
        if "out_of" in action and (error := self._block_error(action["out_of"])):
            return error
        if error := self._parents_error(action):
            return error
        for part in action.get("from", []):
            if self.pieces[part]["kind"] != "block":
                self._remove(part)
        number = self._next()
        piece = {"id": number, "name": name, "kind": kind, "text": text, "tone": action.get("tone", KINDS[kind][2]),
                 "mono": action.get("mono", False), "symbol": action.get("symbol", text.strip()[0].upper()), "area": area, "order": number}
        if kind == "code":
            piece.update(_code_shape(text, area == "below"), language=action["language"])
            if area == "center":
                self.focus = name
        else:
            _measure(piece)
        self.pieces[name] = piece
        return None

    def _area_error(self, area: str, kind: str) -> str | None:
        if area not in AREAS:
            return f"to must be one of {', '.join(AREAS)}"
        return None if kind in AREAS[area] else f"{area} takes {', '.join(AREAS[area])}, not {kind}"

    def _block_error(self, name: str) -> str | None:
        if error := self._unknown(name):
            return error
        return None if self.pieces[name]["kind"] == "block" else f"{name} is a {self.pieces[name]['kind']}, not a block"

    def _parents_error(self, action: dict) -> str | None:
        for part in action.get("from", []):
            if error := self._unknown(part):
                return error
            parent = self.pieces[part]
            if action["kind"] == "code":
                if parent["kind"] not in ("word", "block"):
                    return f"{part} is a {parent['kind']}; code is born from words and blocks"
                if _place_in_code(parent["text"], action["text"]) is None:
                    return f"the code does not contain the word {parent['text']!r}, the text of {part}"
            elif parent["kind"] in ("block", "code"):
                return f"{part} is {'a block' if parent['kind'] == 'block' else 'code'}; it stays, and only lends its name to code"
        return None

    def _remove(self, name: str) -> None:
        del self.pieces[name]
        self.links = {link for link in self.links if name not in link}
        if self.focus == name:
            self.focus = None

    def _move(self, action: dict) -> str | None:
        for name in _names(action["piece"]):
            if error := self._unknown(name) or self._area_error(action["to"], self.pieces[name]["kind"]):
                return error
            if self.pieces[name]["kind"] == "code":
                return "code does not move; let it leave and enter again"
            self.pieces[name].update(area=action["to"], order=self._next())
        return None

    def _change(self, action: dict) -> str | None:
        given = {key for key in ("text", "tone", "mono", "line") if key in action}
        if not given:
            return "change needs text, tone, mono or line"
        for name in _names(action["piece"]):
            if error := self._unknown(name):
                return error
            piece = self.pieces[name]
            kind = piece["kind"]
            if kind == "code" and given != {"line"}:
                return "code changes only its line (the highlighted one; 0 for none)"
            if "line" in given:
                if kind not in ("code", "block"):
                    return "line is only for code"
                if kind == "block" and self.focus != name:
                    return f"{name} is closed; open it to highlight a line"
                if given != {"line"}:
                    return "change the line in an action of its own"
                total = (piece["code"] if kind == "block" else piece)["text"].count("\n") + 1
                if not 0 <= action["line"] <= total:
                    return f"line must be between 0 and {total}"
                continue
            if kind == "block" and given != {"tone"}:
                return "a block keeps its name; it changes only its tone"
            if "mono" in given and kind != "word":
                return "only a word takes mono"
            if "text" in given and (error := _text_error(kind, action["text"])):
                return error
            piece.update({key: action[key] for key in given})
            _measure(piece)
        return None

    def _leave(self, action: dict) -> str | None:
        for name in _names(action["piece"]):
            if error := self._unknown(name):
                return error
            if self.focus == name and self.pieces[name]["kind"] == "block":
                return f"{name} is open; close it first"
            self._remove(name)
        return None

    def _link(self, action: dict) -> str | None:
        for name in _names(action["piece"]):
            if error := self._unknown(name) or self._unknown(action["to"]):
                return error
            if name == action["to"]:
                return "a link needs two pieces"
            link = frozenset((name, action["to"]))
            if link in self.links:
                return f"{name} and {action['to']} are already linked"
            self.links.add(link)
        return None

    def _send(self, action: dict) -> str | None:
        if error := self._block_error(action["to"]):
            return error
        for name in _names(action["piece"]):
            if error := self._unknown(name):
                return error
            if self.pieces[name]["kind"] in ("block", "code"):
                return f"{name} cannot be sent; send a chip, a word or a sign"
            self._remove(name)
        return None

    def _open(self, action: dict) -> str | None:
        name = action["piece"]
        if self.focus == name:
            return f"{name} is already open"
        if error := self._block_error(name):
            return error
        if self.pieces[name]["area"] != "center" or len(self.group("center")) > 1:
            return "only a block in center opens, alone there"
        if error := _code_error("block", action["text"]):
            return error
        self.pieces[name]["code"] = {"text": action["text"], "language": action["language"], **_code_shape(action["text"], False)}
        self.focus = name
        return None

    def _close(self, action: dict) -> str | None:
        if error := self._unknown(action["piece"]):
            return error
        if self.focus != action["piece"] or self.pieces[action["piece"]]["kind"] != "block":
            return f"{action['piece']} is not open"
        self.focus = None
        return None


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
    stage = _Stage()
    for number, scene in scenes:
        where = f"scene {number}"
        kind = scene.get("type")
        if kind not in ("story", "questions") or (kind == "questions" and number != len(script["scenes"])):
            errors.append(f"{where}: the explainer takes story scenes and the final questions")
            continue
        _undrawn(scene, SCENE_FIELDS[kind], f"{where}: ", errors)
        if isinstance(scene.get("title"), str) and len(scene["title"].replace("`", "")) > MAX_TITLE:
            errors.append(f"{where}: title has at most {MAX_TITLE} characters")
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
            found = len(errors)
            for order, action in enumerate(actions, 1):
                if error := _shape_error(action) or stage.apply(action):
                    errors.append(f"{at} action {order}: {error}")
            if len(errors) == found and actions and (crowd := stage.crowd()):
                errors.append(f"{at}: {crowd}; move the pieces of one of them or let them leave")


# ---------------------------------------------------------------------------
# Timeline
# ---------------------------------------------------------------------------

CHANNELS = ("x", "y", "s", "o", "w", "h", "f")  # middle, scale, opacity, size and how far a piece floats


class _Film:
    """The pieces as the drawing gets them: where each one starts and every movement it makes."""

    def __init__(self) -> None:
        self.pieces: dict[str, dict] = {}
        self.links: list[dict] = []
        self.effects: list[dict] = []
        self.now: dict[str, dict] = {}

    def add(self, key: str, name: str, kind: str, t: float, start: dict, **more) -> None:
        self.now[key] = {"s": 1, "o": 0, "w": 0, "h": 0, "f": 0, **start}
        self.pieces[key] = {"id": key, "name": name, "kind": kind, "t": round(t, 4),
                            "from": dict(self.now[key]), "stops": [], "looks": [], "pulses": [], "lines": [], **more}

    def go(self, key: str, t: float, d: float, ease: str = "inOut", arc: float = 0, **to) -> None:
        """One movement; it starts from wherever the piece is, even in the middle of another."""

        self.now[key].update(to)
        t = max([t, *(stop["t"] for stop in self.pieces[key]["stops"][-1:])])
        stop = {channel: round(self.now[key][channel], 3) for channel in CHANNELS}
        self.pieces[key]["stops"].append({"t": round(t, 4), "d": round(d, 4), "ease": ease, "arc": arc, **stop})

    def sound(self, name: str, t: float) -> None:
        self.effects.append({"name": name, "t": round(t, 4)})

    def parts(self, key: str) -> list[str]:
        """A block and what is drawn on it: its name and its symbol."""

        return [key, f"{key}n", f"{key}s"] if self.pieces[key]["kind"] == "block" else [key]

    def inside(self, key: str) -> str:
        """The code that the block opened last."""

        return [k for k, piece in self.pieces.items() if piece.get("of") == key and piece["kind"] == "code"][-1]

    def go_all(self, key: str, t: float, d: float, ease: str = "inOut", arc: float = 0, **to) -> None:
        self.go(key, t, d, ease, arc, **to)
        body = self.now[key]
        for part in self.parts(key)[1:]:
            drop = self.pieces[part]["drop"] * body["s"]
            self.go(part, t, d, ease, arc, x=body["x"], y=body["y"] + drop, s=body["s"], o=body["o"], f=body["f"])


def _look(piece: dict, t: float, d: float) -> dict:
    return {"t": round(t, 4), "d": d, "text": piece["text"], "tone": piece["tone"], "mono": piece["mono"]}


def _seconds(action: dict) -> float:
    if action.get("from"):
        return JOIN_SECONDS
    return 1.1 if "out_of" in action or action["do"] == "enter" and action["to"] == "loose" else DURATIONS[action["do"]]


def _touches(action: dict, before: dict[str, dict], after: dict[str, dict]) -> tuple[set[str], set[str]]:
    """Groups that the action takes pieces from, and groups where it puts or resizes them."""

    old = {p["id"]: (_group(p["area"]), p["order"]) for p in before.values()}
    new = {p["id"]: (_group(p["area"]), p["order"]) for p in after.values()}
    out = {group for number, (group, _) in old.items() if number not in new or new[number][0] != group}
    into = {group for number, (group, order) in new.items() if old.get(number) != (group, order)}
    if action["do"] == "change" and "text" in action:
        into |= {_group(after[name]["area"]) for name in _names(action["piece"])}
    return out, into


def _settled(group: str, k: int, touches: list[tuple[set[str], set[str]]], states: list[_Stage]) -> dict:
    """Where the group ends up after the arrivals that follow action ``k`` in the step, up to the next exit.

    With it a piece goes straight to its place, instead of being pushed by each one that comes next.
    """

    last, arrived = k, group in touches[k][1]
    for j in range(k + 1, len(touches)):
        out, into = touches[j]
        if group in out and arrived:
            break
        if group in out | into:
            last, arrived = j, arrived or group in into
    return _arrange(group, states[last].group(group)) or {}


def schedule(scenes: list[dict]) -> tuple[dict, list[str]]:
    """``(props, warnings)`` of a valid story, from the scenes of the props (``at`` already has ``at_s``).

    An action starts with its words, or as soon as what it needs is free: its pieces, its area, its block.
    Opening and closing a block wait for everything, and everything waits for them. An action that starts
    more than ``LATE_SECONDS`` after its words, or without a cue after its step, gives a warning.
    """

    film, stage, warnings = _Film(), _Stage(), []
    free: dict[str, float] = {}  # when each piece is free
    room: dict[str, float] = {}  # when the pieces that left a group are out of the way
    fed: dict[str, float] = {}  # when the last piece sent to a block is inside
    gate = busy = last = 0.0
    tones: dict[str, str] = {}  # names of the code that already have a color in this story

    for scene in scenes:
        for step in scene["steps"]:
            actions = step["step"].get("actions", [])
            states, touches = [], []
            for action in actions:
                before = copy.deepcopy(stage)
                stage.apply(action)
                states.append(copy.deepcopy(stage))
                touches.append(_touches(action, before.pieces, stage.pieces))
                touches[-1] = (*touches[-1], before)
            for k, action in enumerate(actions):
                out, into, before = touches[k]
                after, do, names = states[k], action["do"], _names(action["piece"])
                parents = action.get("from", [])
                seconds = _seconds(action)
                if "at_s" in action:
                    wanted = step["start"] + action["at_s"]
                else:
                    wanted = step["start"] + 0.1 if k == 0 else max(step["start"] + 0.1, last + STAGGER)
                needs = [wanted, gate, last, *(free.get(name, 0.0) for name in [*names, *parents]),
                         *(room.get(group, 0.0) for group in into)]
                if do in ("send", "link"):
                    needs.append(free.get(action["to"], 0.0))
                if "out_of" in action:
                    needs += [free.get(action["out_of"], 0.0), fed.get(action["out_of"], 0.0) + 0.15]
                reads = after.focus != before.focus
                if reads:
                    needs.append(busy)
                start = max(needs)
                if start - wanted > LATE_SECONDS if "at_s" in action else start > step["end"]:
                    late = f"{start - wanted:.1f} s after its words" if "at_s" in action else "after its step ended"
                    warnings.append(f"{step['id']} action {k + 1} ({do}) starts {late}; "
                                    "say more in the step or move the action to the next one")
                pairs = [(o, i) for o, i, _ in touches]
                places = {}
                for group in out | into:
                    here = {p["id"] for p in after.group(group)}
                    places.update((i, place) for i, place in _settled(group, k, pairs, states).items() if i in here)
                end = _play(film, action, before, after, places, start, seconds, tones)
                for name in [*names, *parents]:
                    free[name] = end
                for group in out:
                    room[group] = start + seconds / 2
                if do == "send":
                    fed[action["to"]] = end
                last, busy = start, max(busy, end)
                if reads:
                    gate = end

    start = max(scenes[-1]["start"], busy)
    for name, piece in stage.pieces.items():
        film.go_all(str(piece["id"]), start, 0.6, y=film.now[str(piece["id"])]["y"] - 40, o=0)
    if stage.pieces:
        film.sound("whoosh", start)
    if stage.focus and stage.pieces[stage.focus]["kind"] == "block":
        film.go(film.inside(str(stage.pieces[stage.focus]["id"])), start, 0.6, o=0)
    pieces = list(film.pieces.values())
    reading = [[p["t"], round(p["stops"][-1]["t"] + p["stops"][-1]["d"], 4)] for p in pieces if p["kind"] == "code"]
    return {"pieces": pieces, "links": film.links, "effects": sorted(film.effects, key=lambda e: e["t"]),
            "still": _merged(reading)}, warnings


def _drift(area: str) -> int:
    return 16 if area == "loose" else 6


def _play(film: _Film, action: dict, before: _Stage, after: _Stage, places: dict, start: float, seconds: float,
          tones: dict[str, str]) -> float:
    """Put one action on film; returns when it is over."""

    do, names = action["do"], _names(action["piece"])
    acting = {stage.pieces[name]["id"] for stage in (before, after) for name in names if name in stage.pieces}
    for number, (x, y, s) in places.items():
        key = str(number)
        if key in film.now and (number not in acting or do == "change"):
            if (x, y, s) != tuple(film.now[key][channel] for channel in "xys"):
                film.go_all(key, start, 0.9, x=x, y=y, s=s)
    if before.focus != after.focus:
        shown = after.focus is None
        for name, piece in after.pieces.items():
            if name in before.pieces and name not in (before.focus, after.focus) and piece["area"] != "below":
                film.go_all(str(piece["id"]), start + (0.7 if shown else 0), 0.5, o=1 if shown else 0)
    if do == "enter":
        _play_enter(film, action, before, after.pieces[action["piece"]], places, start, seconds, tones)
        return start + seconds
    if do in ("open", "close"):
        _play_block(film, after, after.pieces[action["piece"]], do == "open", start, tones)
        return start + seconds
    if do == "send":  # the nearest one first, so nothing goes through its neighbour
        block = film.now[str(after.pieces[action["to"]]["id"])]
        names = sorted(names, key=lambda n: abs(film.now[str(before.pieces[n]["id"])]["x"] - block["x"]))
    for order, name in enumerate(names):
        t = start + order * SPREAD
        key = str(before.pieces[name]["id"])
        if do == "move":
            x, y, s = places[before.pieces[name]["id"]]
            film.go_all(key, t, seconds, arc=28, x=x, y=y, s=s, f=_drift(action["to"]))
            film.sound("tick", t)
        elif do == "leave":
            film.go_all(key, t, seconds, y=film.now[key]["y"] - 30, o=0)
        elif do == "link":
            film.links.append({"a": key, "b": str(after.pieces[action["to"]]["id"]), "t": round(t, 4), "d": seconds})
            film.sound("tick", t)
        elif do == "send":
            film.go(key, t, seconds - 0.15, arc=24, x=block["x"], y=block["y"], s=0.4)
            film.go(key, t + seconds - 0.15, 0.15, o=0)
            film.pieces[str(after.pieces[action["to"]]["id"])]["pulses"].append(round(t + seconds - 0.2, 4))
            film.sound("pop", t + seconds - 0.2)
        elif "line" in action:
            code = key if before.pieces[name]["kind"] == "code" else film.inside(key)
            film.pieces[code]["lines"].append({"t": round(t, 4), "d": seconds, "line": action["line"]})
            film.sound("tick", t)
        else:
            _play_change(film, key, after.pieces[name], t, seconds, "tone" in action)
    if do == "move" and len(names) > 2:
        film.sound("whoosh", start)
    return start + seconds + SPREAD * (len(names) - 1)


def _play_change(film: _Film, key: str, piece: dict, t: float, d: float, tone: bool) -> None:
    for part in film.parts(key):
        look = _look({**piece, "text": film.pieces[part]["looks"][-1]["text"] if part != key else piece["text"],
                      "mono": part != key or piece["mono"]}, t, d)
        film.pieces[part]["looks"].append(look)
    film.go(key, t, d, w=piece["w"])
    if tone:
        film.pieces[key]["pulses"].append(round(t, 4))
    film.sound("tick", t)


def _play_enter(film: _Film, action: dict, before: _Stage, piece: dict, places: dict, start: float, seconds: float,
                tones: dict[str, str]) -> None:
    key, kind, parents = str(piece["id"]), piece["kind"], action.get("from", [])
    x, y, s = places[piece["id"]]
    size = piece.get("size", KINDS[kind][1])
    end = {"x": x, "y": y, "w": piece["w"], "h": piece["h"]}
    born, begin = start, {**end, "y": y + 36, "s": 0.6 * s}
    if parents:
        born, begin = start + seconds - 0.6, {**end, "s": 0.5 * s if kind != "code" else s}
    elif "out_of" in action:
        block = film.now[str(before.pieces[action["out_of"]]["id"])]
        begin = {**end, "x": block["x"], "y": block["y"], "s": 0.4, "o": 1}
    elif action["to"] == "loose":
        begin = {**end, "x": x + 0.25 * (x - 960), "y": y + 80, "s": 0.4}
    elif kind == "code":
        begin["s"] = s
    for order, name in enumerate(parents):
        _play_parent(film, before.pieces[name], piece, order, start, seconds, (x, y, size), tones)
    begin["f"] = end["f"] = 0 if kind == "code" else _drift(action["to"])
    if kind == "code":
        film.add(key, piece["name"], kind, start, begin, size=size, row=piece["row"], text=piece["text"],
                 language=piece["language"], words=dict(tones))
    else:
        film.add(key, piece["name"], kind, born, begin, size=size)
        film.pieces[key]["looks"].append(_look(piece, born, 0))
    if kind == "block":
        tones[piece["text"]] = piece["tone"]
        symbol = piece["symbol"]
        parts = (("n", "word", piece["text"], NAME_DROP, 46), ("s", "sign", symbol, 0, 170 if len(symbol) == 1 else 80))
        for suffix, look, text, drop, letters in parts:
            film.add(key + suffix, piece["name"], look, born, {**begin, "y": begin["y"] + drop * begin["s"], "w": 0, "h": 0},
                     of=key, drop=drop, size=letters)
            film.pieces[key + suffix]["looks"].append(_look({**piece, "text": text, "mono": True}, born, 0))
    film.go_all(key, born, 0.6 if parents else seconds, ease="pop" if kind != "code" and "out_of" not in action else "inOut",
                arc=24 if "out_of" in action else 0, **end, s=s, o=1)
    film.sound("bell" if parents or "out_of" in action else "pop", born + (0.1 if parents else 0))


def _play_parent(film: _Film, parent: dict, child: dict, order: int, start: float, seconds: float,
                 spot: tuple[float, float, float], tones: dict[str, str]) -> None:
    """A piece on its way to become part of another one: a word goes to its place in the code."""

    key, (x, y, size) = str(parent["id"]), spot
    t, scale = start + order * SPREAD, 0.45
    if parent["kind"] == "block":  # it stays and lends its name
        name = film.pieces[f"{key}n"]
        flying = f"{key}n{child['id']}"
        film.add(flying, parent["name"], "word", t, {**film.now[f"{key}n"], "o": 1, "f": 0}, of=key, size=name["size"])
        film.pieces[flying]["looks"].append({**name["looks"][-1], "t": round(t, 4), "d": 0})
        key = flying
    if child["kind"] == "code":
        column, line = _place_in_code(parent["text"], child["text"])
        x, y, scale = x + column * MONO * size, y + line * child["row"], size / film.pieces[key]["size"]
        if parent["tone"] != "gray":
            tones[parent["text"]] = parent["tone"]
        if not film.pieces[key]["looks"][-1]["mono"]:
            film.pieces[key]["looks"].append(_look({**parent, "mono": True}, t, 0.5))
    fade = start + seconds - 0.3
    film.go(key, t, fade - t, arc=-30, x=x, y=y, s=scale)
    film.go(key, fade, 0.3, o=0)


def _play_block(film: _Film, after: _Stage, piece: dict, opens: bool, start: float, tones: dict[str, str]) -> None:
    """The block grows until its code fits; its name goes to its place in the code, and comes back later."""

    key, code = str(piece["id"]), piece["code"]
    name, symbol = f"{key}n", f"{key}s"
    if opens:
        inside = f"{key}c{sum(p.get('of') == key for p in film.pieces.values())}"
        body = {"x": 960, "y": 520, "w": code["w"], "h": code["h"]}
        film.go(key, start + 0.1, 1.2, **body, s=1)
        film.add(inside, piece["name"], "code", start, body, of=key, size=code["size"], row=code["row"],
                 text=code["text"], language=code["language"], words=dict(tones))
        film.go(inside, start + 1.2, 0.5, o=1)
        if place := _place_in_code(piece["text"], code["text"]):
            film.go(name, start + 0.1, 1.2, x=960 + place[0] * MONO * code["size"], y=520 + place[1] * code["row"],
                    s=code["size"] / film.pieces[name]["size"])
            film.go(name, start + 1.4, 0.3, o=0)
        else:
            film.go(name, start, 0.4, o=0)
        film.go(symbol, start, 0.4, x=960, y=520, o=0)
    else:
        x, y, s = _arrange("center", after.group("center"))[piece["id"]]
        film.go(film.inside(key), start, 0.4, o=0)
        film.go(name, start, 0.3, o=1)
        film.go(key, start + 0.3, 1.0, x=x, y=y, s=s, w=BLOCK, h=BLOCK)
        film.go(name, start + 0.3, 1.0, x=x, y=y + film.pieces[name]["drop"] * s, s=s)
        film.go(symbol, start + 0.9, 0.4, x=x, y=y, s=s, o=1)
    film.sound("whoosh", start)


def _merged(spans: list[list[float]]) -> list[list[float]]:
    merged: list[list[float]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
