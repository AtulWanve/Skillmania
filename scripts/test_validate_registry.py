from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from validate_registry import validate_skill_links


class ValidateRegistryLinkTests(unittest.TestCase):
    def test_valid_relative_and_backtick_links_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            skill_dir = Path(temporary_directory) / "sample-skill"
            (skill_dir / "references").mkdir(parents=True)
            (skill_dir / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
            doc = skill_dir / "skill.md"
            text = (
                "See [guide](references/guide.md#section) and `references/guide.md`.\n"
                "```markdown\n"
                "Ignore [template](references/not-real.md)\n"
                "```\n"
            )
            doc.write_text(text, encoding="utf-8")

            errors: list[str] = []
            validate_skill_links(skill_dir, doc, text, errors)

            self.assertEqual(errors, [])

    def test_missing_links_and_escaping_paths_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "outside.md").write_text("outside", encoding="utf-8")
            skill_dir = root / "sample-skill"
            skill_dir.mkdir()
            doc = skill_dir / "skill.md"
            text = (
                "Broken [link](references/missing.md), "
                "missing `references/nope.md`, "
                "escape [leak](../outside.md).\n"
            )
            doc.write_text(text, encoding="utf-8")

            errors: list[str] = []
            validate_skill_links(skill_dir, doc, text, errors)

            self.assertEqual(len(errors), 3)
            self.assertIn("missing file", errors[0])
            self.assertIn("escapes skill directory", errors[1])
            self.assertIn("missing internal path", errors[2])

    def test_case_mismatched_links_fail_even_on_case_insensitive_fs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            skill_dir = Path(temporary_directory) / "sample-skill"
            (skill_dir / "references").mkdir(parents=True)
            (skill_dir / "skill.md").write_text("# Skill\n", encoding="utf-8")
            (skill_dir / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
            doc = skill_dir / "RESOURCES.md"
            text = "See [SKILL.md](./SKILL.md) and `references/GUIDE.md`.\n"
            doc.write_text(text, encoding="utf-8")

            errors: list[str] = []
            validate_skill_links(skill_dir, doc, text, errors)

            self.assertEqual(len(errors), 2)
            self.assertIn("missing file", errors[0])
            self.assertIn("missing internal path", errors[1])


if __name__ == "__main__":
    unittest.main()
