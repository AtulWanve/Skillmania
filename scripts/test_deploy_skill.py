from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from deploy_skill import deploy, sync_skill


class DeploySkillTests(unittest.TestCase):
    def test_deploys_skill_and_supporting_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "canonical"
            (source / "references").mkdir(parents=True)
            (source / "scripts").mkdir()
            (source / "skill.md").write_text("skill", encoding="utf-8")
            (source / "references" / "guide.md").write_text("guide", encoding="utf-8")
            (source / "scripts" / "helper.py").write_text("print('helper')\n", encoding="utf-8")
            destination = root / "installed"

            differences = sync_skill(source, destination, "SKILL.md")
            installed = destination / "canonical"

            self.assertEqual(differences, [])
            self.assertEqual((installed / "SKILL.md").read_text(encoding="utf-8"), "skill")
            self.assertEqual(
                (installed / "references" / "guide.md").read_text(encoding="utf-8"), "guide"
            )
            self.assertEqual(
                (installed / "scripts" / "helper.py").read_text(encoding="utf-8"),
                "print('helper')\n",
            )
            self.assertEqual(sync_skill(source, destination, "SKILL.md", check=True), [])

    def test_check_reports_missing_or_changed_packaged_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "canonical"
            source.mkdir()
            (source / "skill.md").write_text("canonical", encoding="utf-8")
            installed = root / "installed" / "canonical"
            installed.mkdir(parents=True)
            (installed / "SKILL.md").write_text("stale", encoding="utf-8")

            differences = sync_skill(source, root / "installed", "SKILL.md", check=True)

        self.assertEqual(differences, ["SKILL.md"])

    def test_check_reports_extra_helper_files_without_deleting_them(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "canonical"
            source.mkdir()
            (source / "skill.md").write_text("canonical", encoding="utf-8")
            installed = root / "installed" / "canonical"
            (installed / "scripts").mkdir(parents=True)
            (installed / "SKILL.md").write_text("canonical", encoding="utf-8")
            stale_helper = installed / "scripts" / "old.py"
            stale_helper.write_text("pass\n", encoding="utf-8")

            differences = sync_skill(source, root / "installed", "SKILL.md", check=True)

            self.assertTrue(stale_helper.exists())

        self.assertEqual(differences, ["scripts/old.py"])

    def test_deploy_uses_metadata_targets_and_preserves_filename_adaptations(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            skill = root / "registry" / "example"
            (skill / "scripts").mkdir(parents=True)
            (skill / "skill.md").write_text("canonical", encoding="utf-8")
            (skill / "meta.yaml").write_text(
                "targets:\n  - claude-code\n  - agents-global\n", encoding="utf-8"
            )
            (skill / "scripts" / "helper.py").write_text("pass\n", encoding="utf-8")
            home = root / "home"
            home.mkdir()

            with patch("deploy_skill.ROOT", root):
                results = deploy("example", home)

            self.assertEqual(results, ["claude-code: deployed", "agents-global: deployed"])
            self.assertEqual(
                (home / ".claude" / "skills" / "example" / "SKILL.md").read_text(
                    encoding="utf-8"
                ),
                "canonical",
            )
            self.assertEqual(
                (home / ".agents" / "skills" / "example" / "scripts" / "helper.py").read_text(
                    encoding="utf-8"
                ),
                "pass\n",
            )

    def test_antigravity_target_requires_hash_and_uses_its_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            skill = root / "registry" / "example"
            skill.mkdir(parents=True)
            (skill / "skill.md").write_text("canonical", encoding="utf-8")
            (skill / "meta.yaml").write_text("targets:\n  - antigravity\n", encoding="utf-8")
            home = root / "home"
            home.mkdir()

            with patch("deploy_skill.ROOT", root):
                with self.assertRaisesRegex(ValueError, "provider hash"):
                    deploy("example", home)
                results = deploy("example", home, "a" * 64)

            installed = (
                home
                / ".t3"
                / "userdata"
                / "providers"
                / "antigravity"
                / ("a" * 64)
                / "config"
                / "skills"
                / "example"
                / "skill.md"
            )
            self.assertEqual(results, ["antigravity: deployed"])
            self.assertEqual(installed.read_text(encoding="utf-8"), "canonical")

    def test_archived_skills_are_not_deployed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            skill = root / "registry" / "archived"
            skill.mkdir(parents=True)
            (skill / "skill.md").write_text("archived", encoding="utf-8")
            (skill / "meta.yaml").write_text(
                "status: archived\ntargets: []\n", encoding="utf-8"
            )
            home = root / "home"
            home.mkdir()

            with patch("deploy_skill.ROOT", root):
                results = deploy("archived", home)

        self.assertEqual(results, ["archived skill: no deployment targets"])
        self.assertFalse((home / ".claude").exists())


if __name__ == "__main__":
    unittest.main()
