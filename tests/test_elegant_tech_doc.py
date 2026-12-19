import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_ROOT = REPO_ROOT / "skills/elegant-tech-doc"


class ElegantTechDocSkillTests(unittest.TestCase):
    def test_build_lint_and_extract_fragment_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            built_html = out_dir / "doc.html"
            fragment_html = out_dir / "doc.frag.html"

            build = subprocess.run(
                [sys.executable, str(SKILL_ROOT / "scripts/build.py"), str(SKILL_ROOT / "assets/skeleton.html"), str(built_html)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(build.returncode, 0, msg=build.stdout + build.stderr)
            self.assertTrue(built_html.is_file())

            lint = subprocess.run(
                [sys.executable, str(SKILL_ROOT / "scripts/lint_doc.py"), str(built_html)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(lint.returncode, 0, msg=lint.stdout + lint.stderr)

            extract = subprocess.run(
                [sys.executable, str(SKILL_ROOT / "scripts/extract_fragment.py"), str(built_html), str(fragment_html)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(extract.returncode, 0, msg=extract.stdout + extract.stderr)
            fragment_text = fragment_html.read_text(encoding="utf-8")
            self.assertIn('<div class="etd">', fragment_text)
            self.assertNotIn("<html", fragment_text.lower())


if __name__ == "__main__":
    unittest.main()
