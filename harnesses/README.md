# Harnesses

Each file in this directory describes one AI coding harness: its skill format, deploy paths, and how to adapt a canonical skill from `registry/` into that harness's native format. Optional `references/` and `scripts/` directories are deployed with a skill; helper execution depends on the harness's available tools and permissions.

## Currently Supported
- **claude-code.md** - Claude Code (Anthropic CLI) — `~/.claude/skills/`
- **antigravity.md** - Antigravity / T3 Code — `~/.t3/userdata/providers/antigravity/<hash>/config/skills/`
- **agents-global.md** - Cross-provider global (`~/.agents/skills/`) — T3 Code, Codex, Kiro
- **opencode.md** - OpenCode (open-source terminal AI) — project-level `AGENTS.md` only

## Adding a New Harness
1. Create `{harness-name}.md` in this directory
2. Follow the same structure: Format, Deploy Paths, Adaptation Rules
3. Update the list above
4. Add the harness name to relevant `meta.yaml` target lists in `registry/`

## Core principle
The canonical skill in `registry/` is the single source of truth. Harness specs describe the transformation, not the content. Use `python scripts/deploy_skill.py --skill <skill-name>` to deploy a skill to the harnesses in its `meta.yaml` targets. Add `--check` to report missing, changed, or extra managed files without writing; deployment never deletes installed files. Antigravity targets also require `--antigravity-hash <64-character-provider-hash>`.
