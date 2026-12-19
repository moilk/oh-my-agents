import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from domain import PluginRepository, SemVer  # noqa: E402


def create_fixture_repo(root: pathlib.Path, version: str = "1.0.0") -> PluginRepository:
    manifests = {
        "plugin.json": {"name": "oh-my-agents", "version": version, "logo": "assets/logo.svg"},
        ".claude-plugin/plugin.json": {"name": "oh-my-agents", "version": version},
        ".claude-plugin/marketplace.json": {
            "name": "oh-my-agents",
            "plugins": [{"name": "oh-my-agents", "version": version, "source": "./"}],
        },
        ".codex-plugin/plugin.json": {"name": "oh-my-agents", "version": version, "skills": "./skills/"},
        ".codebuddy-plugin/plugin.json": {"name": "oh-my-agents", "version": version},
        ".codebuddy-plugin/marketplace.json": {
            "name": "oh-my-agents",
            "plugins": [{"name": "oh-my-agents", "version": version, "source": "./"}],
        },
        ".agents/plugins/marketplace.json": {
            "name": "oh-my-agents",
            "plugins": [{"name": "oh-my-agents", "source": {"source": "local", "path": "./"}}],
        },
    }
    for rel, payload in manifests.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    (root / "assets").mkdir(parents=True, exist_ok=True)
    (root / "assets/logo.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>\n", encoding="utf-8")

    skill = root / "skills/sample-skill"
    (skill / "references").mkdir(parents=True, exist_ok=True)
    (skill / "references/guide.md").write_text("# Guide\n", encoding="utf-8")
    (skill / "SKILL.md").write_text(
        "---\nname: sample-skill\ndescription: Runs a sample workflow.\n---\n\nSee [guide](references/guide.md).\n",
        encoding="utf-8",
    )
    return PluginRepository(root)


class PluginRepositoryTests(unittest.TestCase):
    def test_valid_fixture_passes_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = create_fixture_repo(pathlib.Path(tmp))
            self.assertEqual(repo.validate(check_agy=False).findings, [])

    def test_manifest_version_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            repo = create_fixture_repo(root, version="1.0.0")
            path = root / ".claude-plugin/plugin.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["version"] = "1.1.0"
            path.write_text(json.dumps(data), encoding="utf-8")

            findings = repo.validate_manifests()
            self.assertTrue(any("mismatch" in f.message.lower() for f in findings))

    def test_invalid_semver_rejected_in_manifest_and_value_object(self) -> None:
        with self.assertRaises(ValueError):
            SemVer.parse("v1.0")
        with tempfile.TemporaryDirectory() as tmp:
            repo = create_fixture_repo(pathlib.Path(tmp), version="v1.0")
            self.assertTrue(any("semver" in f.message.lower() for f in repo.validate_manifests()))

    def test_skill_validation_catches_name_mismatch_and_broken_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            repo = create_fixture_repo(root)
            (root / "skills/sample-skill/SKILL.md").write_text(
                "---\nname: wrong-name\ndescription: Test.\n---\n\nSee [missing](references/missing.md).\n",
                encoding="utf-8",
            )
            messages = [f.message for f in repo.validate_skills()]
            self.assertTrue(any("match" in m.lower() for m in messages))
            self.assertTrue(any("missing.md" in m for m in messages))

    def test_policies_enforce_english_no_pii_and_root_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            repo = create_fixture_repo(root)
            (root / "README.md").write_text("CJK \u4e2d\u6587 and [dead](./missing.md)\n", encoding="utf-8")
            (root / "notes.md").write_text(
                "Contact " + "alice" + "@" + "example.com at " + "/ho" + "me/alice/dev\n",
                encoding="utf-8",
            )
            (root / "style.css").write_text("@media (prefers-color-scheme:dark){}\n/* @etd:css */\n", encoding="utf-8")

            findings = repo.validate_policies()
            files = {f.file for f in findings}
            self.assertIn("README.md", files)
            self.assertIn("notes.md", files)
            self.assertNotIn("style.css", files)
            self.assertTrue(any("missing.md" in f.message for f in findings))

    def test_release_updates_all_versioned_manifests_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            repo = create_fixture_repo(root, version="0.1.0")

            with self.assertRaises(ValueError):
                repo.release("bad-version")

            updated = repo.release("0.2.0")
            self.assertEqual(len(updated), 6)
            self.assertEqual(repo.validate_manifests(), [])
            self.assertEqual(json.loads((root / "plugin.json").read_text(encoding="utf-8"))["version"], "0.2.0")

    def test_actual_repository_passes_cli_checks(self) -> None:
        validate = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/validate.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(validate.returncode, 0, msg=validate.stdout + validate.stderr)

        bad_release = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/release.py"), "bad-version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(bad_release.returncode, 0)


if __name__ == "__main__":
    unittest.main()
