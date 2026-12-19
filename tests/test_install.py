import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import plugin_repo  # noqa: E402
from test_plugin_repo import create_valid_fixture_repo  # noqa: E402


class InstallTargetsTests(unittest.TestCase):
    def test_install_all_links_plugin_and_skills_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp:
            repo = pathlib.Path(repo_tmp)
            home = pathlib.Path(home_tmp)
            create_valid_fixture_repo(repo)

            actions = plugin_repo.sync_targets(repo, ["all"], home=home)
            self.assertTrue(actions)

            agy_link = home / ".gemini/config/plugins/oh-my-agents"
            claude_link = home / ".claude/skills/sample-skill"
            codex_link = home / ".agents/skills/sample-skill"
            workbuddy_link = home / ".codebuddy/skills/sample-skill"

            self.assertEqual(agy_link.resolve(), repo.resolve())
            self.assertEqual(claude_link.resolve(), (repo / "skills/sample-skill").resolve())
            self.assertEqual(codex_link.resolve(), (repo / "skills/sample-skill").resolve())
            self.assertEqual(workbuddy_link.resolve(), (repo / "skills/sample-skill").resolve())

            # Second run is idempotent
            repeat_actions = plugin_repo.sync_targets(repo, ["all"], home=home)
            self.assertTrue(all(a.kind == "unchanged" for a in repeat_actions))

    def test_dry_run_makes_no_filesystem_changes(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp:
            repo = pathlib.Path(repo_tmp)
            home = pathlib.Path(home_tmp)
            create_valid_fixture_repo(repo)

            plugin_repo.sync_targets(repo, ["all"], home=home, dry_run=True)
            self.assertEqual(list(home.iterdir()), [])

    def test_preserves_non_symlink_and_foreign_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp, tempfile.TemporaryDirectory() as other_tmp:
            repo = pathlib.Path(repo_tmp)
            home = pathlib.Path(home_tmp)
            other = pathlib.Path(other_tmp)
            create_valid_fixture_repo(repo)

            # Existing real directory must not be overwritten
            real_dir = home / ".claude/skills/sample-skill"
            real_dir.mkdir(parents=True)
            (real_dir / "keep.txt").write_text("preserve", encoding="utf-8")

            # Foreign symlink must not be deleted on uninstall
            foreign_link = home / ".agents/skills/sample-skill"
            foreign_link.parent.mkdir(parents=True)
            foreign_link.symlink_to(other)

            install_actions = plugin_repo.sync_targets(repo, ["claude"], home=home)
            self.assertTrue(any(a.kind == "skipped" for a in install_actions))
            self.assertTrue((real_dir / "keep.txt").is_file())

            uninstall_actions = plugin_repo.sync_targets(repo, ["codex"], home=home, uninstall=True)
            self.assertTrue(any(a.kind == "skipped" for a in uninstall_actions))
            self.assertTrue(foreign_link.is_symlink())
            self.assertEqual(foreign_link.resolve(), other.resolve())

    def test_uninstall_removes_only_managed_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as home_tmp:
            repo = pathlib.Path(repo_tmp)
            home = pathlib.Path(home_tmp)
            create_valid_fixture_repo(repo)

            plugin_repo.sync_targets(repo, ["all"], home=home)
            uninstall_actions = plugin_repo.sync_targets(repo, ["all"], home=home, uninstall=True)
            self.assertTrue(any(a.kind == "removed" for a in uninstall_actions))
            self.assertFalse((home / ".gemini/config/plugins/oh-my-agents").exists())
            self.assertFalse((home / ".claude/skills/sample-skill").exists())

    def test_install_cli_dry_run_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as home_tmp:
            env = {"HOME": home_tmp, "PATH": "/usr/bin:/bin"}
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts/install.py"), "--target", "all", "--dry-run"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
            self.assertIn("elegant-tech-doc", result.stdout)


if __name__ == "__main__":
    unittest.main()
