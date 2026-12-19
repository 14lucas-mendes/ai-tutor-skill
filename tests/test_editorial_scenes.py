import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from scripts.editorial_scenes import check_custom_files, needs_remotion
from scripts.video_lesson import main as video_main, validate_video_script
from tests.test_video_lesson import SCRIPT as OLD_SCRIPT


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "video" / "editorial.json"


def editorial() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def scene(script: dict, kind: str) -> dict:
    return next(s for s in script["scenes"] if s["type"] == kind)


class EditorialValidationTests(unittest.TestCase):
    def test_fixture_script_is_valid(self):
        self.assertEqual(validate_video_script(editorial()), [])

    def test_old_scripts_still_validate(self):
        self.assertEqual(validate_video_script(copy.deepcopy(OLD_SCRIPT)), [])

    def test_unknown_theme_is_rejected(self):
        script = editorial()
        script["theme"] = "culinaria"
        errors = validate_video_script(script)
        self.assertTrue(any("theme" in e for e in errors), errors)

    def test_cue_must_be_in_say(self):
        script = editorial()
        script["scenes"][1]["steps"][0]["rows"][0]["at"] = "inexistente"
        errors = validate_video_script(script)
        self.assertTrue(any("scene 2 step 1" in e and "at" in e for e in errors), errors)

    def test_cue_inside_custom_step_is_checked(self):
        script = editorial()
        scene(script, "custom")["steps"][0]["mark"]["at"] = "nada disso"
        errors = validate_video_script(script)
        self.assertTrue(any("scene 5 step 1" in e for e in errors), errors)

    def test_data_value_too_long(self):
        script = editorial()
        script["scenes"][1]["steps"][0]["rows"][0]["value"] = "x" * 29
        self.assertTrue(any("value" in e for e in validate_video_script(script)))

    def test_stat_value_too_long(self):
        script = editorial()
        script["scenes"][1]["steps"][2]["stat"]["value"] = "1234567"
        self.assertTrue(any("stat" in e for e in validate_video_script(script)))

    def test_data_rows_are_limited_to_eight(self):
        script = editorial()
        rows = [{"key": f"k{i}", "value": str(i)} for i in range(6)]
        script["scenes"][1]["steps"][0]["rows"] += rows
        self.assertTrue(any("rows" in e for e in validate_video_script(script)))

    def test_terminal_line_too_long(self):
        script = editorial()
        scene(script, "terminal")["steps"][0]["terminal"][0]["cmd"] = "x" * 91
        self.assertTrue(any("terminal" in e for e in validate_video_script(script)))

    def test_terminal_line_needs_one_kind(self):
        script = editorial()
        scene(script, "terminal")["steps"][0]["terminal"][0] = {"cmd": "a", "out": "b"}
        self.assertTrue(any("terminal" in e for e in validate_video_script(script)))

    def test_board_needs_exactly_one_class(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["role"] = "class"
        scene(script, "board")["blocks"][1]["fields"] = ["linha"]
        self.assertTrue(any("class" in e for e in validate_video_script(script)))

    def test_board_from_must_be_known(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["from"] = "fantasma"
        self.assertTrue(any("from" in e for e in validate_video_script(script)))

    def test_board_object_shown_before_class(self):
        script = editorial()
        scene(script, "board")["steps"][0]["show"] = ["manha", "molde"]
        self.assertTrue(any("before" in e for e in validate_video_script(script)))

    def test_board_object_fields_match_class(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["values"][0][0] = "rota"
        self.assertTrue(any("fields" in e for e in validate_video_script(script)))

    def test_board_highlight_needs_known_field(self):
        script = editorial()
        scene(script, "board")["steps"][1]["highlight"]["field"] = "cor"
        self.assertTrue(any("highlight" in e for e in validate_video_script(script)))

    def test_board_name_too_long(self):
        script = editorial()
        scene(script, "board")["blocks"][1]["name"] = "manha_de_domingo"
        self.assertTrue(any("name" in e for e in validate_video_script(script)))

    def test_custom_needs_component_and_style_version(self):
        script = editorial()
        del scene(script, "custom")["style_version"]
        scene(script, "custom")["component"] = "cenas/exemplo.js"
        errors = validate_video_script(script)
        self.assertTrue(any("style_version" in e for e in errors), errors)
        self.assertTrue(any(".tsx" in e for e in errors), errors)

    def test_needs_remotion_lists_new_types(self):
        self.assertEqual(needs_remotion(editorial()), [
            "scene 2 (data) needs the Remotion renderer",
            "scene 3 (terminal) needs the Remotion renderer",
            "scene 4 (board) needs the Remotion renderer",
            "scene 5 (custom) needs the Remotion renderer",
        ])
        self.assertEqual(needs_remotion(copy.deepcopy(OLD_SCRIPT)), [])


class FitOnScreenTests(unittest.TestCase):
    """Every validated text fits its place on screen (final review, Review Focus 5)."""

    def errors(self, change) -> list[str]:
        script = editorial()
        change(script)
        return validate_video_script(script)

    def test_data_row_key_and_value_fit_together(self):
        def long_row(script):
            script["scenes"][1]["steps"][0]["rows"][0] = {"key": "data_de_nascimento_compl", "value": '"2001-03-15T10:00"'}
        self.assertTrue(any("row" in e and "40" in e for e in self.errors(long_row)))

    def test_stat_fits_the_right_column(self):
        def wide(script):
            script["scenes"][1]["steps"][2]["stat"] = {"value": "100000", "label": "requisições por segundo hoje"}
        self.assertTrue(any("stat" in e and "wide" in e for e in self.errors(wide)))

        def long_detail(script):
            script["scenes"][1]["steps"][2]["stat"]["detail"] = "x" * 80
        self.assertTrue(any("stat" in e for e in self.errors(long_detail)))

    def test_data_terminal_fits_its_panel(self):
        def many(script):
            script["scenes"][1]["steps"][2]["terminal"] = [{"out": "y" * 70} for _ in range(3)]
        self.assertTrue(any("terminal" in e and "rows" in e for e in self.errors(many)))

    def test_stage_limits_warn_not_fail(self):
        from scripts.frame_fields import frame_warnings

        script = editorial()
        self.assertEqual(frame_warnings(script), [])
        # Three lines of 50: three rows on the old 60-column panel, six on the stage's 46 columns (5 fit).
        script["scenes"][1]["steps"][2]["terminal"] = [{"out": "y" * 50} for _ in range(3)]
        self.assertEqual(validate_video_script(script), [])
        self.assertTrue(any("terminal" in w and "46" in w for w in frame_warnings(script)), frame_warnings(script))
        # A data row of 36 characters fits the old card (40) and only warns on the stage (34).
        script = editorial()
        script["scenes"][1]["steps"][0]["rows"][0] = {"key": "passageiros_de_hoje", "value": '"quarenta e dois"'}
        self.assertEqual(validate_video_script(script), [])
        self.assertTrue(any("row" in w and "34" in w for w in frame_warnings(script)), frame_warnings(script))
        # 91 characters stays an error.
        script = editorial()
        script["scenes"][1]["steps"][2]["terminal"] = [{"out": "y" * 91}]
        self.assertTrue(any("terminal" in e for e in validate_video_script(script)))

    def test_terminal_cwd_is_short(self):
        def long_cwd(script):
            scene(script, "terminal")["cwd"] = "~/faculdade/projeto-final-de-curso"
        self.assertTrue(any("cwd" in e for e in self.errors(long_cwd)))

    def test_data_texts_are_limited(self):
        def long_note(script):
            script["scenes"][1]["steps"][1]["note"]["text"] = "z" * 70
        self.assertTrue(any("note" in e for e in self.errors(long_note)))

        def long_name(script):
            script["scenes"][1]["name"] = "uma_viagem_de_onibus_longa"
        self.assertTrue(any("name" in e for e in self.errors(long_name)))

    def test_board_chips_and_fields_are_limited(self):
        def many_chips(script):
            scene(script, "board")["steps"][1]["chips"] *= 3
        self.assertTrue(any("chips" in e for e in self.errors(many_chips)))

        def long_code(script):
            scene(script, "board")["steps"][1]["chips"][0]["code"] = "c" * 40
        self.assertTrue(any("chip" in e for e in self.errors(long_code)))

        def many_fields(script):
            board = scene(script, "board")
            extra = ["a", "b", "c"]
            board["blocks"][0]["fields"] += extra
            for block in board["blocks"][1:]:
                block["values"] += [[f, "1"] for f in extra]
        self.assertTrue(any("fields" in e for e in self.errors(many_fields)))


class CustomFileTests(unittest.TestCase):
    """The custom scene file: inside the script folder, a .tsx, only allowed imports (Review Focus 3)."""

    BASE = FIXTURE.parent

    def check(self, component: str, base: Path | None = None, style: str = "2.0.0"):
        script = editorial()
        scene(script, "custom")["component"] = component
        return check_custom_files(script, base or self.BASE, style)

    def test_fixture_custom_scene_passes(self):
        self.assertEqual(self.check("cenas/exemplo.tsx"), ([], []))

    def test_custom_path_must_stay_inside(self):
        for absolute in ("C:/Users/outro/cena.tsx", "/tmp/cena.tsx"):
            errors, _ = self.check(absolute)
            self.assertTrue(any("scene 5" in e and "relative" in e for e in errors), errors)
        errors, _ = self.check("../../x.tsx")
        self.assertTrue(any("scene 5" in e and "inside" in e for e in errors), errors)

    def test_custom_file_must_exist_and_be_tsx(self):
        errors, _ = self.check("cenas/nao-existe.tsx")
        self.assertTrue(any("not found" in e for e in errors), errors)
        errors, _ = self.check("cenas/exemplo.ts")
        self.assertTrue(any(".tsx" in e for e in errors), errors)

    def test_custom_imports_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "cenas").mkdir()
            body = "export default function Scene() { return null; }"
            cases = {
                "fs.tsx": ['import fs from "fs";', body],
                "lodash.tsx": ["import { map } from 'lodash';", body],
                "rede.tsx": ['import React from "react";', 'export default function Scene() { fetch("https://x"); return null; }'],
                "require.tsx": ['const fs = require("fs");', body],
            }
            for name, lines in cases.items():
                (base / "cenas" / name).write_text("\n".join(lines), encoding="utf-8")
                errors, _ = self.check(f"cenas/{name}", base=base)
                self.assertTrue(any("scene 5" in e for e in errors), (name, errors))
            fine = ['import React from "react";', 'import { useCurrentFrame } from "remotion";',
                    'import { C, type CustomSceneProps } from "../style";', body]
            (base / "cenas" / "ok.tsx").write_text("\n".join(fine), encoding="utf-8")
            self.assertEqual(self.check("cenas/ok.tsx", base=base), ([], []))

    def test_custom_style_version_warns(self):
        errors, warnings = self.check("cenas/exemplo.tsx", style="2.1.0")
        self.assertEqual(errors, [])
        self.assertEqual(warnings, ["scene 5: written for style 2.0.0, current is 2.1.0"])

    def test_cli_validate_checks_custom_file(self):
        self.assertEqual(video_main(["validate", str(FIXTURE)]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            moved = Path(tmp) / "roteiro.json"
            moved.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
            with self.assertRaises(SystemExit) as caught:
                video_main(["validate", str(moved)])
        self.assertIn("component file not found", str(caught.exception))

    def test_fixture_scene_is_current_style(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(video_main(["validate", str(FIXTURE)]), 0)
        self.assertNotIn("written for style", stderr.getvalue())

    def test_old_custom_scene_warns_against_current_style(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "cenas").mkdir()
            (base / "cenas" / "exemplo.tsx").write_text((FIXTURE.parent / "cenas" / "exemplo.tsx").read_text(encoding="utf-8"), encoding="utf-8")
            old = json.loads(FIXTURE.read_text(encoding="utf-8"))
            scene(old, "custom")["style_version"] = "1.0.0"
            (base / "roteiro.json").write_text(json.dumps(old), encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                self.assertEqual(video_main(["validate", str(base / "roteiro.json")]), 0)
        self.assertIn("scene 5: written for style 1.0.0, current is 2.0.0", stderr.getvalue())

    def test_cli_prints_style_warning(self):
        stderr = io.StringIO()
        with mock.patch("scripts.remotion_render.style_version", lambda: "9.9.9"), redirect_stderr(stderr):
            self.assertEqual(video_main(["validate", str(FIXTURE)]), 0)
        self.assertIn("scene 5: written for style 2.0.0, current is 9.9.9", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
