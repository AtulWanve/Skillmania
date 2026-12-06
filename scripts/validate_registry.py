"""Canonical skill registry and context architecture validator.

Validates that:
1. Primary workspace directories contain valid CONTEXT.md files.
2. Every skill in registry/ contains skill.md and a valid meta.yaml.
3. meta.yaml schema adheres to required fields and directory name matching.
"""

from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

PRIMARY_DIRECTORIES = [
    ".github",
    "audit",
    "docs",
    "harnesses",
    "registry",
    "scripts",
]

REQUIRED_META_FIELDS = {
    "name": str,
    "description": str,
    "status": str,
    "targets": list,
}

MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
BACKTICK_SKILL_PATH_RE = re.compile(
    r"`((?:references|scripts|runtime|system|standards|reviews|templates)/[A-Za-z0-9._/-]+)`"
)
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def _strip_fenced_code_blocks(text: str) -> str:
    """Remove fenced code blocks while preserving non-fenced markdown text."""
    kept: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in text.splitlines():
        match = FENCE_RE.match(line)
        if match:
            token = match.group(1)
            stripped = line.strip()
            if not in_fence:
                in_fence = True
                fence_char = token[0]
                fence_len = len(token)
                continue
            if stripped.startswith(fence_char * fence_len) and len(stripped) == fence_len:
                in_fence = False
                continue
        if not in_fence:
            kept.append(line)

    return "\n".join(kept)


def _exact_case_exists(candidate: Path, skill_root: Path) -> bool:
    """Return True if candidate exists under skill_root with exact filename casing."""
    if not candidate.exists():
        return False
    norm = Path(os.path.normpath(candidate))
    if not norm.is_relative_to(skill_root):
        return False
    cur = skill_root
    for part in norm.relative_to(skill_root).parts:
        try:
            names = {child.name for child in cur.iterdir()}
        except OSError:
            return False
        if part not in names:
            return False
        cur = cur / part
    return True


def validate_skill_links(skill_dir: Path, doc: Path, doc_text: str, errors: list[str]) -> None:
    """Verify relative markdown links and internal skill paths resolve inside skill_dir."""
    skill_name = skill_dir.name
    skill_root = skill_dir.resolve()
    doc_dir = doc.resolve().parent
    rel_doc = doc.relative_to(skill_dir)
    cleaned = _strip_fenced_code_blocks(doc_text)

    for raw_target in MD_LINK_RE.findall(cleaned):
        target = raw_target.split("#", 1)[0].strip()
        if not target or "://" in target or target.startswith("mailto:"):
            continue
        if "<" in target or ">" in target:
            continue
        candidate = doc_dir / target
        try:
            resolved = candidate.resolve()
        except OSError as exc:
            errors.append(f"[{skill_name}] {rel_doc} link {raw_target!r} invalid: {exc}")
            continue
        if not resolved.is_relative_to(skill_root):
            errors.append(
                f"[{skill_name}] {rel_doc} link {raw_target!r} escapes skill directory."
            )
            continue
        if not resolved.exists() or not _exact_case_exists(candidate, skill_root):
            errors.append(
                f"[{skill_name}] {rel_doc} links to missing file {raw_target!r}."
            )

    for ref in BACKTICK_SKILL_PATH_RE.findall(cleaned):
        if "*" in ref or "<" in ref or ">" in ref or ref.endswith("/"):
            continue
        candidate = skill_root / ref
        if (
            not candidate.resolve().is_relative_to(skill_root)
            or not candidate.exists()
            or not _exact_case_exists(candidate, skill_root)
        ):
            errors.append(
                f"[{skill_name}] {rel_doc} references missing internal path `{ref}`."
            )


def validate_context_files(errors: list[str]) -> None:
    """Validate presence and basic structure of CONTEXT.md files."""
    root_context = ROOT / "CONTEXT.md"
    if not root_context.is_file():
        errors.append("Missing root CONTEXT.md file.")

    for folder_name in PRIMARY_DIRECTORIES:
        folder = ROOT / folder_name
        if not folder.is_dir():
            errors.append(f"Primary directory not found: {folder_name}/")
            continue

        context_file = folder / "CONTEXT.md"
        if not context_file.is_file():
            errors.append(f"Missing CONTEXT.md in primary directory: {folder_name}/")
        elif context_file.stat().st_size == 0:
            errors.append(f"Empty CONTEXT.md in: {folder_name}/")


def validate_skill_metadata(skill_dir: Path, errors: list[str]) -> None:
    """Validate skill.md and meta.yaml for a single skill directory."""
    skill_name = skill_dir.name

    skill_md = skill_dir / "skill.md"
    if not skill_md.is_file():
        errors.append(f"[{skill_name}] Missing skill.md entrypoint.")
    elif skill_md.stat().st_size == 0:
        errors.append(f"[{skill_name}] Empty skill.md file.")
    else:
        text = skill_md.read_text(encoding="utf-8")
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                try:
                    fm = yaml.safe_load(parts[1])
                    if isinstance(fm, dict):
                        prohibited_keys = {
                            "license", "author", "metadata", "credits", "version", "copyright"
                        }
                        found = prohibited_keys.intersection(fm.keys())
                        if found:
                            key_list = ", ".join(sorted(found))
                            errors.append(
                                f"[{skill_name}] skill.md frontmatter contains "
                                f"prohibited packaging field(s): {key_list}"
                            )
                except yaml.YAMLError as exc:
                    errors.append(f"[{skill_name}] Malformed YAML in skill.md frontmatter: {exc}")

        for doc in skill_dir.rglob("*.md"):
            try:
                doc_text = doc.read_text(encoding="utf-8")
                if re.search(r"[a-zA-Z]:[\\/]Users[\\/]", doc_text, re.IGNORECASE):
                    rel_path = doc.relative_to(skill_dir)
                    errors.append(
                        f"[{skill_name}] {rel_path} contains hardcoded local user path."
                    )
                validate_skill_links(skill_dir, doc, doc_text, errors)
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"[{skill_name}] Error reading {doc.name}: {exc}")

    meta_file = skill_dir / "meta.yaml"
    if not meta_file.is_file():
        errors.append(f"[{skill_name}] Missing meta.yaml.")
        return

    try:
        content = meta_file.read_text(encoding="utf-8")
        data = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        errors.append(f"[{skill_name}] Malformed YAML in meta.yaml: {exc}")
        return

    if not isinstance(data, dict):
        errors.append(f"[{skill_name}] meta.yaml must be a key-value mapping.")
        return

    for field, expected_type in REQUIRED_META_FIELDS.items():
        if field not in data:
            errors.append(f"[{skill_name}] meta.yaml missing required field: '{field}'")
        elif not isinstance(data[field], expected_type):
            errors.append(
                f"[{skill_name}] meta.yaml field '{field}' must be {expected_type.__name__}, "
                f"got {type(data[field]).__name__}"
            )

    declared_name = data.get("name")
    if declared_name and declared_name != skill_name:
        errors.append(
            f"[{skill_name}] meta.yaml 'name' ({declared_name!r}) does not match "
            f"directory name ({skill_name!r})."
        )

    status = data.get("status")
    targets = data.get("targets", [])
    if isinstance(targets, list):
        if len(targets) == 0 and status != "archived":
            errors.append(f"[{skill_name}] meta.yaml 'targets' list must not be empty.")
        for target in targets:
            if not isinstance(target, str) or not target.strip():
                errors.append(f"[{skill_name}] meta.yaml targets must contain non-empty strings.")

    validate_skill_scripts(skill_dir, errors)


def validate_skill_scripts(skill_dir: Path, errors: list[str]) -> None:
    """Validate optional executable helpers without importing or running them."""
    scripts_dir = skill_dir / "scripts"
    if not scripts_dir.exists():
        return
    if scripts_dir.is_symlink() or not scripts_dir.is_dir():
        errors.append(f"[{skill_dir.name}] scripts/ must be a regular directory.")
        return

    for script in sorted(scripts_dir.rglob("*")):
        relative = script.relative_to(skill_dir).as_posix()
        if script.is_symlink():
            errors.append(f"[{skill_dir.name}] {relative} must not be a symlink.")
            continue
        if script.is_dir():
            continue
        if not script.is_file():
            errors.append(f"[{skill_dir.name}] {relative} is not a regular file.")
            continue
        if script.suffix.casefold() != ".py":
            continue
        try:
            source = script.read_text(encoding="utf-8")
            ast.parse(source, filename=relative)
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            errors.append(f"[{skill_dir.name}] Invalid Python helper {relative}: {exc}")


def validate_registry(errors: list[str]) -> int:
    """Validate all skill folders inside registry/."""
    registry_dir = ROOT / "registry"
    if not registry_dir.is_dir():
        errors.append("Registry directory 'registry/' does not exist.")
        return 0

    skills = [p for p in registry_dir.iterdir() if p.is_dir()]
    if not skills:
        errors.append("Registry directory 'registry/' contains no skill subdirectories.")
        return 0

    for skill_dir in sorted(skills):
        validate_skill_metadata(skill_dir, errors)

    return len(skills)


def main() -> int:
    """Run validation checks and report outcome."""
    errors: list[str] = []

    validate_context_files(errors)
    skill_count = validate_registry(errors)

    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"Validation passed: Verified root architecture and {skill_count} "
        "canonical skills in registry/."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
