import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from test_repository import create_fixture_repo  # noqa: E402


class InstallTargetsTests(unittest.TestCase):
    def test_install_links_plugin_and_skills_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp:
            repo = create_fixture_repo(pathlib.Path(repo_tmp))
            home = pathlib.Path(home_tmp)

            actions = repo.install(["all"], home=home)
            self.assertEqual(len(actions), 4)
            self.assertEqual((home / ".gemini/config/plugins/oh-my-agents").resolve(), repo.root.resolve())
            self.assertEqual((home / ".claude/skills/sample-skill").resolve(), (repo.root / "skills/sample-skill").resolve())
            self.assertEqual((home / ".agents/skills/sample-skill").resolve(), (repo.root / "skills/sample-skill").resolve())
            self.assertEqual((home / ".codebuddy/skills/sample-skill").resolve(), (repo.root / "skills/sample-skill").resolve())

            repeat = repo.install(["all"], home=home)
            self.assertTrue(all(a.kind == "unchanged" for a in repeat))

    def test_dry_run_makes_no_filesystem_changes(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp:
            repo = create_fixture_repo(pathlib.Path(repo_tmp))
            home = pathlib.Path(home_tmp)
            repo.install(["all"], home=home, dry_run=True)
            self.assertEqual(list(home.iterdir()), [])

    def test_preserves_non_symlink_and_foreign_symlinks(self) -> None:
        with (
            tempfile.TemporaryDirectory() as repo_tmp,
            tempfile.TemporaryDirectory() as home_tmp,
            tempfile.TemporaryDirectory() as other_tmp,
        ):
            repo = create_fixture_repo(pathlib.Path(repo_tmp))
            home = pathlib.Path(home_tmp)
            other = pathlib.Path(other_tmp)

            real_dir = home / ".claude/skills/sample-skill"
            real_dir.mkdir(parents=True)
            (real_dir / "keep.txt").write_text("preserve", encoding="utf-8")

            foreign_link = home / ".agents/skills/sample-skill"
            foreign_link.parent.mkdir(parents=True)
            foreign_link.symlink_to(other)

            self.assertTrue(any(a.kind == "skipped" for a in repo.install(["claude"], home=home)))
            self.assertTrue((real_dir / "keep.txt").is_file())

            self.assertTrue(any(a.kind == "skipped" for a in repo.install(["codex"], home=home, uninstall=True)))
            self.assertEqual(foreign_link.resolve(), other.resolve())

    def test_uninstall_removes_only_managed_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp:
            repo = create_fixture_repo(pathlib.Path(repo_tmp))
            home = pathlib.Path(home_tmp)

            repo.install(["all"], home=home)
            actions = repo.install(["all"], home=home, uninstall=True)
            self.assertTrue(any(a.kind == "removed" for a in actions))
            self.assertFalse((home / ".gemini/config/plugins/oh-my-agents").exists())
            self.assertFalse((home / ".claude/skills/sample-skill").exists())

    def test_install_cli_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as home_tmp:
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts/install.py"), "--target", "all", "--dry-run"],
                capture_output=True,
                text=True,
                env={"HOME": home_tmp, "PATH": "/usr/bin:/bin"},
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
            self.assertIn("elegant-tech-doc", result.stdout)


if __name__ == "__main__":
    unittest.main()
