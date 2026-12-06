# Scripts

## Inputs
- Canonical skills from `registry/`, format specs from `harnesses/`, audit rules from `audit/`.

## Process
- `validate_registry.py`: Validates canonical skill definitions, relative markdown and internal skill links, optional Python helper syntax, and workspace context files.
- `test_validate_registry.py`: Unit tests for relative link and path-escape validation.
- `deploy_skill.py`: Deploys a canonical skill and its optional references/scripts to every harness in its `meta.yaml` targets; `--check` reports missing, changed, or extra managed files without writing.

## Outputs
- Validation reports and exit codes for CI and local health checks.
- Deployed skill files and optional executable helpers in harness-specific locations.
