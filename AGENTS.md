# Identity
You are helping user manage, audit, create, and distribute AI coding skills across multiple harnesses from this central hub.

# Folder Structure (The Map)
This project uses a folder-context architecture.

**ROUTING INSTRUCTION:**
When given a task, determine which folder it belongs to. Read that folder's `CONTEXT.md` BEFORE taking any action or modifying code inside it.

- `registry/` - Canonical skill sources organized by skill name, with optional references and executable helpers.
- `harnesses/` - Harness-specific format specs, deploy paths, and adapters (Claude Code, OpenCode, Cursor, Windsurf, Cline, etc.). One config per harness, not separate folders.
- `audit/` - Tooling and reports for skill health checks: staleness, redundancy, usage gaps.
- `docs/` - Skill authoring guides, format references, decision frameworks, and milestone records.
- `scripts/` - Registry validation and canonical skill deployment, including read-only drift checks.
- `.github/` - Issue and PR templates enforcing milestone gates and issue resolution linking.

## Directory Map
```
Skillmania/
├── .github/                 # Issue/PR templates and CI workflows
│   └── workflows/           # GitHub Actions CI pipeline
├── audit/                   # Skill health and language audit scripts
├── docs/                    # Authoring guides, frameworks, and milestones
│   └── milestones/          # Milestone tracking records
├── harnesses/               # Target harness specs and deploy path rules
├── registry/                # Canonical skill sources (28 skill folders)
│   └── {skill-name}/        # skill.md, meta.yaml, optional references/ and scripts/
└── scripts/                 # Registry validation, deployment, and helper tests
```

## Rules
- ALWAYS check for `CONTEXT.md` when entering or modifying a folder.
- **SYNC & ANTI-DRIFT RULES**:
  - If you add, remove, or rename a directory, update "The Map" and the Directory Map in both `CLAUDE.md` and `AGENTS.md` immediately.
  - If a code change alters a folder's core responsibilities, adds an entry point, or changes its input/output contract, update that folder's `CONTEXT.md` (Inputs/Process/Outputs) in the same turn before finishing.
  - **CLAUDE.md / AGENTS.md MIRROR**: Root `CLAUDE.md` and `AGENTS.md` must always remain exact copies of each other. Whenever updating either file, sync the other in the same turn so non-Claude harnesses stay in sync.
  - **HARNESS DEPLOY SYNC**: Whenever a skill in `registry/{skill}/` is updated or created, inspect its `meta.yaml` targets and sync to ALL applicable harness paths in the same turn so installed skills never drift from canonical sources:
    - `claude-code` → `~/.claude/skills/{skill}/SKILL.md` (uppercase filename)
    - `antigravity` → `~/.t3/userdata/providers/antigravity/ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32/config/skills/{skill}/skill.md` (lowercase filename)
    - `agents-global` → `~/.agents/skills/{skill}/skill.md` (lowercase filename)
    - Archived skills (`targets: []`) are never deployed to any harness.
  - Never let context files describe an outdated state.
- **Commands**:
  - Build: N/A
  - Test: `python scripts/test_deploy_skill.py`; `python scripts/test_validate_registry.py`; `python registry/project-architecture/test_analyze_python.py`
  - Lint: `ruff check .` ; `bandit -c pyproject.toml -r .` ; `python scripts/validate_registry.py`
