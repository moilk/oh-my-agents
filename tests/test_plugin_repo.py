import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import plugin_repo  # noqa: E402


def create_valid_fixture_repo(root: pathlib.Path, version: str = "1.0.0") -> None:
    manifests = {
        "plugin.json": {
            "name": "oh-my-agents",
            "version": version,
            "description": "Plugin",
            "logo": "assets/logo.svg",
        },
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

    skill_dir = root / "skills/sample-skill"
    (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    (skill_dir / "references/guide.md").write_text("# Guide\n\nDetails.\n", encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: sample-skill\n"
        "description: Runs a sample workflow.\n"
        "---\n\n"
        "# Sample Skill\n\n"
        "See [guide](references/guide.md).\n",
        encoding="utf-8",
    )


class PluginRepoValidationTests(unittest.TestCase):
    def test_valid_fixture_passes_all_domain_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root)
            self.assertEqual(plugin_repo.validate_manifests(root), [])
            self.assertEqual(plugin_repo.validate_skills(root), [])
            self.assertEqual(plugin_repo.validate_policies(root), [])

    def test_manifest_version_mismatch_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root, version="1.0.0")
            claude_manifest = root / ".claude-plugin/plugin.json"
            data = json.loads(claude_manifest.read_text(encoding="utf-8"))
            data["version"] = "1.1.0"
            claude_manifest.write_text(json.dumps(data), encoding="utf-8")

            findings = plugin_repo.validate_manifests(root)
            self.assertTrue(any("mismatch" in f.message.lower() for f in findings))

    def test_manifest_invalid_semver_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root, version="v1.0")
            findings = plugin_repo.validate_manifests(root)
            self.assertTrue(any("semver" in f.message.lower() for f in findings))

    def test_skill_broken_relative_link_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root)
            skill_md = root / "skills/sample-skill/SKILL.md"
            skill_md.write_text(
                "---\nname: sample-skill\ndescription: Test.\n---\n\nSee [missing](references/missing.md).\n",
                encoding="utf-8",
            )
            findings = plugin_repo.validate_skills(root)
            self.assertTrue(any("missing.md" in f.message for f in findings))

    def test_skill_name_mismatch_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root)
            skill_md = root / "skills/sample-skill/SKILL.md"
            skill_md.write_text(
                "---\nname: wrong-name\ndescription: Test.\n---\n\n# Wrong\n",
                encoding="utf-8",
            )
            findings = plugin_repo.validate_skills(root)
            self.assertTrue(any("match" in f.message.lower() for f in findings))

    def test_policy_rejects_non_english_and_pii_but_allows_css_at_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root)
            (root / "README.md").write_text("Contains CJK text: \u4e2d\u6587\n", encoding="utf-8")
            (root / "notes.md").write_text(
                "Contact " + "alice" + "@" + "example.com or " + "/ho" + "me/alice/dev\n",
                encoding="utf-8",
            )
            (root / "style.css").write_text("@media (prefers-color-scheme:dark){}\n/* @etd:css */\n", encoding="utf-8")

            findings = plugin_repo.validate_policies(root)
            files = {f.file for f in findings}
            self.assertIn("README.md", files)
            self.assertIn("notes.md", files)
            self.assertNotIn("style.css", files)

    def test_policy_reports_broken_relative_links_in_root_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root)
            (root / "README.md").write_text("See [missing doc](./docs/nonexistent.md).\n", encoding="utf-8")

            findings = plugin_repo.validate_policies(root)
            self.assertTrue(any(f.file == "README.md" and "nonexistent.md" in f.message for f in findings))

    def test_release_cli_rejects_invalid_semver(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/release.py"), "bad-version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid SemVer", result.stderr)

    def test_bump_version_updates_all_versioned_manifests_and_rejects_bad_semver(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            create_valid_fixture_repo(root, version="0.1.0")

            with self.assertRaises(ValueError):
                plugin_repo.bump_version(root, "not-a-version")

            updated = plugin_repo.bump_version(root, "0.2.0")
            self.assertEqual(len(updated), 6)
            self.assertEqual(plugin_repo.validate_manifests(root), [])
            root_manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(root_manifest["version"], "0.2.0")

    def test_actual_repository_passes_validate_cli(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/validate.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
