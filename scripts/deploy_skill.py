"""Deploy one canonical skill to the harnesses listed in its meta.yaml."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
ANTIGRAVITY_HASH_PATTERN = re.compile(r"[0-9a-f]{64}")


def _target_directory(target: str, home: Path, antigravity_hash: str | None) -> tuple[Path, str]:
    if target == "claude-code":
        return home / ".claude" / "skills", "SKILL.md"
    if target == "agents-global":
        return home / ".agents" / "skills", "skill.md"
    if target == "antigravity":
        if not antigravity_hash or not ANTIGRAVITY_HASH_PATTERN.fullmatch(antigravity_hash):
            raise ValueError("antigravity target requires a 64-character lowercase provider hash")
        return (
            home
            / ".t3"
            / "userdata"
            / "providers"
            / "antigravity"
            / antigravity_hash
            / "config"
            / "skills",
            "skill.md",
        )
    raise ValueError(f"unsupported skill target: {target}")


def _reject_symlink_components(path: Path, boundary: Path) -> None:
    absolute_path = path.absolute()
    absolute_boundary = boundary.absolute()
    try:
        relative = absolute_path.relative_to(absolute_boundary)
    except ValueError as error:
        raise ValueError(f"deployment path escapes its base directory: {path}") from error
    current = absolute_boundary
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"deployment path contains a symlink: {current}")


def _copy_tree(source: Path, destination: Path, check: bool) -> list[str]:
    if destination.is_symlink():
        raise ValueError(f"installed skill directory is a symlink: {destination}")
    differences: list[str] = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"skill package contains a symlink: {path}")
        relative = path.relative_to(source)
        target = destination / relative
        _reject_symlink_components(target, destination)
        if path.is_dir():
            if not check:
                target.mkdir(parents=True, exist_ok=True)
            continue
        if not path.is_file():
            raise ValueError(f"skill package contains a non-file entry: {path}")
        if check:
            if not target.is_file() or target.read_bytes() != path.read_bytes():
                differences.append(relative.as_posix())
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    return differences


def _validate_package(skill_dir: Path) -> None:
    for folder_name in ("references", "scripts"):
        source = skill_dir / folder_name
        if source.is_symlink():
            raise ValueError(f"skill package entry is not a safe directory: {source}")
        if not source.exists():
            continue
        if not source.is_dir():
            raise ValueError(f"skill package entry is not a safe directory: {source}")
        for path in source.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"skill package contains a symlink: {path}")
            if not path.is_dir() and not path.is_file():
                raise ValueError(f"skill package contains a non-file entry: {path}")


def sync_skill(
    skill_dir: Path,
    destination_root: Path,
    skill_filename: str,
    check: bool = False,
) -> list[str]:
    skill_file = skill_dir / "skill.md"
    if not skill_file.is_file() or skill_file.is_symlink():
        raise ValueError(f"canonical skill is missing or unsafe: {skill_file}")
    destination = destination_root / skill_dir.name
    _reject_symlink_components(destination, destination_root)

    differences: list[str] = []
    installed_skill = destination / skill_filename
    _reject_symlink_components(installed_skill, destination)
    managed_files = {skill_filename}
    if check:
        if not installed_skill.is_file() or installed_skill.read_bytes() != skill_file.read_bytes():
            differences.append(skill_filename)
    else:
        destination.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(skill_file, installed_skill)

    for folder_name in ("references", "scripts"):
        source = skill_dir / folder_name
        if source.is_symlink():
            raise ValueError(f"skill package entry is not a safe directory: {source}")
        if not source.exists():
            continue
        if not source.is_dir():
            raise ValueError(f"skill package entry is not a safe directory: {source}")
        managed_files.update(
            f"{folder_name}/{path.relative_to(source).as_posix()}"
            for path in source.rglob("*")
            if path.is_file() and not path.is_symlink()
        )
        differences.extend(
            f"{folder_name}/{item}"
            for item in _copy_tree(source, destination / folder_name, check)
        )
    if check:
        for folder_name in ("references", "scripts"):
            installed_folder = destination / folder_name
            if installed_folder.is_symlink():
                raise ValueError(f"installed skill directory is a symlink: {installed_folder}")
            if not installed_folder.is_dir():
                continue
            for path in installed_folder.rglob("*"):
                if path.is_symlink():
                    raise ValueError(f"installed skill package contains a symlink: {path}")
                if path.is_file():
                    relative = path.relative_to(destination).as_posix()
                    if relative not in managed_files:
                        differences.append(relative)
    return differences


def _load_targets(skill_dir: Path) -> list[str]:
    meta_path = skill_dir / "meta.yaml"
    if meta_path.is_symlink() or not meta_path.is_file():
        raise ValueError(f"skill metadata is missing or unsafe: {meta_path}")
    try:
        metadata: Any = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ValueError(f"cannot read valid skill metadata at {meta_path}: {error}") from error
    if not isinstance(metadata, dict) or not isinstance(metadata.get("targets"), list):
        raise ValueError(f"skill metadata must declare a target list: {meta_path}")
    targets = metadata["targets"]
    if not targets and metadata.get("status") == "archived":
        return []
    if not targets or any(not isinstance(target, str) or not target for target in targets):
        raise ValueError(f"skill metadata contains no valid targets: {meta_path}")
    if len(set(targets)) != len(targets):
        raise ValueError(f"skill metadata contains duplicate targets: {meta_path}")
    return targets


def deploy(
    skill_name: str,
    home: Path,
    antigravity_hash: str | None = None,
    check: bool = False,
) -> list[str]:
    home = home.resolve()
    skill_dir = ROOT / "registry" / skill_name
    if not skill_dir.is_dir() or skill_dir.is_symlink():
        raise ValueError(f"canonical skill directory does not exist or is unsafe: {skill_dir}")
    _validate_package(skill_dir)
    targets = _load_targets(skill_dir)
    if not targets:
        return ["archived skill: no deployment targets"]
    destinations = [
        (target, *_target_directory(target, home, antigravity_hash))
        for target in targets
    ]

    results: list[str] = []
    for target, target_root, skill_filename in destinations:
        _reject_symlink_components(target_root / skill_name, home)
        differences = sync_skill(skill_dir, target_root, skill_filename, check)
        if differences:
            results.extend(f"{target}: {path}" for path in differences)
        elif check:
            results.append(f"{target}: up to date")
        else:
            results.append(f"{target}: deployed")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", required=True, help="canonical skill directory name")
    parser.add_argument("--antigravity-hash", help="provider hash required by antigravity targets")
    parser.add_argument("--home", type=Path, default=Path.home(), help=argparse.SUPPRESS)
    parser.add_argument("--check", action="store_true", help="report drift without writing files")
    args = parser.parse_args(argv)
    try:
        results = deploy(args.skill, args.home, args.antigravity_hash, args.check)
    except (OSError, ValueError) as error:
        print(f"deploy_skill: {error}", file=sys.stderr)
        return 2
    for result in results:
        print(result)
    if args.check and any(not result.endswith(": up to date") for result in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
