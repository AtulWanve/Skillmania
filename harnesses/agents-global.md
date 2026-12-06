# ~/.agents/skills - Harness Specification

## Overview

`~/.agents/skills/` is the cross-provider global skill directory recognized by T3 Code, Codex, Kiro, and other providers that implement the shared `.agents` convention. Skills placed here are available globally across all projects for any supported provider — without needing a project-local copy.

This is distinct from `~/.claude/skills/` (Claude Code only) and `~/.t3/.../config/skills/` (Antigravity only).

## Skill Format

Same as the canonical registry format. No transformation needed.

### Directory Structure
```
~/.agents/skills/{skill-name}/
  skill.md              # Required: main skill file (lowercase)
  references/           # Optional: supporting documents
    *.md
  scripts/              # Optional: executable helpers
```

On Windows:
```
C:\Users\{username}\.agents\skills\{skill-name}\
```

### skill.md Format

Identical to registry canonical format:

```yaml
---
name: skill-name
description: One-line summary
---
```

Body: second-person imperative markdown instructions.

Files in `scripts/` are copied with the skill but are not loaded as instructions. Whether they can run depends on the active provider's tools and permissions; skills must include a supported fallback or report the limitation.

## Deploy Paths

### Global (all projects, all supported providers)
```
~/.agents/skills/{skill-name}/
```

### Project-Level Override
```
{project-root}/.agents/skills/{skill-name}/
```

Project-level takes precedence over global for the same skill name.

## Supported Providers

| Provider | Reads `~/.agents/skills/` |
|----------|--------------------------|
| T3 Code (Claude Code engine) | Yes |
| Codex | Yes |
| Kiro | Yes |
| Antigravity | No — uses `~/.t3/.../config/skills/` |
| Claude Code CLI | No — uses `~/.claude/skills/` |

## Differences from Claude Code

| Feature | Claude Code | ~/.agents/skills |
|---------|------------|-----------------|
| Scope | Claude Code CLI only | Cross-provider global |
| Path | `~/.claude/skills/` | `~/.agents/skills/` |
| Filename | `SKILL.md` (uppercase) | `skill.md` (lowercase) |
| Slash commands | `/skill-name` | Provider-dependent |
| Auto-triggers | `trigger:` frontmatter | Provider-dependent |
| Hooks | `settings.json` | Not part of this spec |

## Adaptation Rules (from Canonical Registry)

1. **Keep filename lowercase** — `skill.md`
2. Copy `references/` as-is if present
3. Copy `scripts/` as-is if present
4. No frontmatter transformation needed
5. Skip archived skills (`targets: []` in meta.yaml)

## Deployment

From the Skillmania repository root, use `python scripts\deploy_skill.py --skill <skill-name>`. The deployer reads `meta.yaml` and copies the skill to each declared target, including optional references and scripts. If Antigravity is also a target, provide `--antigravity-hash <provider-hash>`. Add `--check` to report drift without writing.
