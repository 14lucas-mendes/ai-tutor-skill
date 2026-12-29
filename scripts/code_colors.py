"""Syntax colors of the code in a video lesson, for any language Pygments knows.

Both renderers draw what this module returns: each line as ``(kind, text)`` pieces, where ``kind``
is a key of their own palettes. Pygments is optional; without it the code is still drawn.
"""

from __future__ import annotations

# Pygments token name -> kind; the longest name that starts the token's own name wins.
KINDS = {
    "Token.Comment": "comment",
    "Token.Comment.Preproc": "keyword",
    "Token.Keyword": "keyword",
    "Token.Literal.Number": "number",
    "Token.Literal.String": "string",
    "Token.Name.Attribute": "func",
    "Token.Name.Builtin": "builtin",
    "Token.Name.Builtin.Pseudo": "keyword",
    "Token.Name.Class": "class",
    "Token.Name.Decorator": "func",
    "Token.Name.Function": "func",
    "Token.Name.Tag": "keyword",
    "Token.Operator": "operator",
    "Token.Operator.Word": "keyword",
}
Line = list[tuple[str, str]]


def token_kind(name: str) -> str:
    """The kind of a Pygments token, by its full name (``str(token_type)``)."""

    while name:
        if name in KINDS:
            return KINDS[name]
        name = name.rpartition(".")[0]
    return "text"


def _plain(code: str) -> list[Line]:
    return [[("text", line)] if line else [] for line in code.split("\n")]


def _lexer(language: str):
    """The Pygments lexer, or ``None`` when it does not know the language. Raises ``ImportError`` without Pygments."""

    from pygments.lexers import get_lexer_by_name  # optional dependency: pygments
    from pygments.util import ClassNotFound

    try:
        return get_lexer_by_name(language.strip(), stripnl=False, ensurenl=False)
    except ClassNotFound:
        return None


def line_tokens(code: str, language: str) -> list[Line] | None:
    """The lines of ``code`` in colored pieces that join back into the same text; ``None`` without Pygments.

    The code is drawn plain when the language is unknown, or when the lexer would change its text.
    """

    try:
        lexer = _lexer(language)
    except ImportError:
        return None
    if lexer is None:
        return _plain(code)
    rows: list[Line] = [[]]
    for token, value in lexer.get_tokens(code):
        for k, piece in enumerate(value.split("\n")):
            if k:
                rows.append([])
            if piece:
                rows[-1].append((token_kind(str(token)), piece))
    same = ["".join(text for _, text in row) for row in rows] == code.split("\n")
    return rows if same else _plain(code)


def code_lines_of(code: str, language: str) -> list[Line]:
    """Like :func:`line_tokens`, but plain lines without Pygments."""

    tokens = line_tokens(code, language)
    return _plain(code) if tokens is None else tokens


def _languages(scene: dict) -> list[str]:
    if scene.get("type") == "story":
        files = [action for step in scene["steps"] for action in step.get("actions", []) if "language" in action]
    else:
        files = [scene] if scene.get("type") == "code" else scene.get("files", []) if scene.get("type") == "ide" else []
    return list(dict.fromkeys(file["language"] for file in files))


def color_warnings(script: dict) -> list[str]:
    """What keeps the code of a valid script from being colored. Never an error."""

    scenes = [(number, language) for number, scene in enumerate(script["scenes"], 1) for language in _languages(scene)]
    try:
        return [f"scene {number}: no colors for the language {language!r}"
                for number, language in scenes if _lexer(language) is None]
    except ImportError:
        return ["pygments is not installed (requirements-video.txt); code may be drawn without the right colors"]
