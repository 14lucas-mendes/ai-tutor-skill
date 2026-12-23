import importlib.util
import json
import unittest
from unittest import mock

from scripts.code_colors import code_lines_of, color_warnings, line_tokens, token_kind
from scripts.remotion_render import build_props
from tests.test_frame_fields import editorial, moldura
from tests.test_remotion_render import IDE_SCRIPT, step_seconds_for

HAS_PYGMENTS = importlib.util.find_spec("pygments") is not None
SQL = "SELECT nome, COUNT(*)\nFROM alunos -- todos\nWHERE turma = 'A' AND nota >= 7;"


def without_pygments():
    return mock.patch.dict("sys.modules", {"pygments": None, "pygments.lexers": None})


def props_of(script: dict) -> dict:
    return build_props(script, step_seconds_for(script, [2.0] * 40), audio_file="a.wav")


def sql_script(language: str = "sql") -> dict:
    return {"schema_version": 1, "title": "SQL", "lesson_id": "lesson_01", "source_ids": ["s"], "scenes": [
        {"type": "code", "title": "Consulta", "file": "a.sql", "language": language, "code": SQL,
         "steps": [{"say": "Uma consulta."}]},
        {"type": "ide", "title": "Consulta", "files": [{"name": "b.sql", "language": language, "code": SQL}],
         "steps": [{"say": "Outra consulta, digitada.", "type": 3}]},
        {"type": "questions", "title": "Q", "items": ["O que faz?"], "steps": [{"say": "O que faz?"}]}]}


class TokenKindTests(unittest.TestCase):
    def test_the_most_specific_name_wins(self):
        for name, kind in (
            ("Token.Keyword.Constant", "keyword"), ("Token.Operator.Word", "keyword"), ("Token.Operator", "operator"),
            ("Token.Name.Function.Magic", "func"), ("Token.Name.Builtin", "builtin"),
            ("Token.Name.Builtin.Pseudo", "keyword"), ("Token.Name.Class", "class"), ("Token.Name", "text"),
            ("Token.Name.Tag", "keyword"), ("Token.Literal.String.Single", "string"),
            ("Token.Literal.Number.Integer", "number"), ("Token.Comment.Single", "comment"),
            ("Token.Comment.Preproc", "keyword"), ("Token.Punctuation", "text"), ("Token.Text", "text"),
        ):
            with self.subTest(name):
                self.assertEqual(kind, token_kind(name))


class FallbackTests(unittest.TestCase):
    def test_without_pygments_there_are_no_tokens_and_one_warning(self):
        with without_pygments():
            self.assertIsNone(line_tokens(SQL, "sql"))
            props = props_of(sql_script())
            warnings = color_warnings(sql_script())
            self.assertEqual([], color_warnings({"scenes": [{"type": "title"}]}))
        self.assertNotIn("tokens", props["scenes"][0]["scene"])
        self.assertNotIn("tokens", props["scenes"][1]["scene"]["files"][0])
        self.assertEqual(1, len(warnings))
        self.assertIn("pygments", warnings[0])

    def test_plain_lines_keep_the_text(self):
        with without_pygments():
            self.assertEqual([[("text", "a")], [], [("text", "b")]], code_lines_of("a\n\nb", "python"))


@unittest.skipUnless(HAS_PYGMENTS, "pygments is optional")
class LineTokensTests(unittest.TestCase):
    def test_sql_is_colored(self):
        tokens = [item for line in line_tokens(SQL, "sql") for item in line]
        for item in (("keyword", "SELECT"), ("comment", "-- todos"), ("string", "'A'"), ("number", "7")):
            self.assertIn(item, tokens)

    def test_every_line_keeps_its_text(self):
        for language, code in (
            ("python", '\nx = 1\n\n"""a\nb"""\n'), ("sql", SQL), ("python", "x = 1  \n\n"), ("html", "<a>\n\t</a>"),
            ("python", "x = 'aberta"), ("javascript", "const a = `x\ny`"),
        ):
            with self.subTest(code=code):
                self.assertEqual(code.split("\n"), ["".join(t for _, t in line) for line in line_tokens(code, language)])

    def test_blank_lines_at_the_ends_do_not_cost_the_colors(self):
        self.assertIn(("number", "1"), line_tokens("\n\nx = 1\n", "python")[2])

    def test_text_the_lexer_changes_is_drawn_plain(self):
        self.assertEqual([[("text", "x = 1\r")], [("text", "y = 2")]], line_tokens("x = 1\r\ny = 2", "python"))

    def test_unknown_language_is_plain_and_warned_by_scene(self):
        self.assertEqual([[("text", "x = 1")]], line_tokens("x = 1", "klingon"))
        self.assertEqual(
            ["scene 1: no colors for the language 'klingon'", "scene 2: no colors for the language 'klingon'"],
            color_warnings(sql_script("klingon")))
        self.assertEqual([], color_warnings(sql_script()))

    def test_props_carry_tokens_of_code_and_ide_scenes(self):
        props = json.loads(json.dumps(props_of(sql_script())))
        for tokens in (props["scenes"][0]["scene"]["tokens"], props["scenes"][1]["scene"]["files"][0]["tokens"]):
            self.assertEqual(["keyword", "SELECT"], tokens[0][0])
            self.assertEqual(3, len(tokens))

    def test_props_do_not_change_the_script(self):
        for script in (sql_script(), moldura(), editorial(), IDE_SCRIPT):
            before = json.dumps(script)
            props_of(script)
            self.assertEqual(before, json.dumps(script))


if __name__ == "__main__":
    unittest.main()
