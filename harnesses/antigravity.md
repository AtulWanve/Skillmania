# Antigravity (T3 Code) - Harness Specification

## Overview

Antigravity is the AI coding assistant harness inside T3 Code. It reads skills from a provider-specific global directory, not from `~/.claude/skills`. It has no slash-command invocation system; skills are loaded from the filesystem by the runtime and injected into the system context automatically.

## Skill Format

Antigravity uses the **same `skill.md` format** as the canonical registry — no transformation needed.

### Directory Structure
```
~/.t3/userdata/providers/antigravity/<provider-hash>/config/skills/{skill-name}/
  skill.md              # Required: main skill file (lowercase, same as registry)
  references/           # Optional: supporting documents
    *.md
  scripts/              # Optional: executable helpers
```

On Windows the full path is:
```
C:\Users\{username}\.t3\userdata\providers\antigravity\<hash>\config\skills\{skill-name}\
```

### skill.md Format

Identical to the canonical registry format. Frontmatter fields recognized:

```yaml
---
name: skill-name
description: One-line summary
argument-hint: "<optional hint for invocation>"
---
```

Body is second-person imperative markdown instructions.

Files in `scripts/` are copied with the skill but are not loaded as instructions. The skill may invoke a helper only when the runtime exposes suitable execution tools and permissions; otherwise it must use a supported read-only fallback or report the limitation.

## Deploy Paths

### Global Skills (available in all Antigravity sessions)
```
~/.t3/userdata/providers/antigravity/<provider-hash>/config/skills/{skill-name}/
```

There is no project-level override for Antigravity skills. All skills are global.

> **Note:** The `<provider-hash>` segment is a fixed SHA256 derived from your Antigravity account. It does not change between sessions. On this machine:
> `ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32`

## Invocation

Antigravity does not have a slash-command skill system. Skills listed in the runtime's `config/skills/` directory are injected into the agent's available-skills listing in the system prompt. The model reads and applies them based on the `description` field matching the user's task, or when the user explicitly names the skill.

## Differences from Claude Code

| Feature | Claude Code | Antigravity |
|---------|------------|-------------|
| Global skills path | `~/.claude/skills/` | `~/.t3/.../config/skills/` |
| Project-level skills | `.claude/skills/` in project | No project-level override |
| Slash-command invocation | `/skill-name` | Not supported |
| Auto-trigger keywords | `trigger:` frontmatter field | Not supported |
| Filename convention | `SKILL.md` (uppercase) | `skill.md` (lowercase) |
| Reference files | `references/` subfolder | `references/` subfolder (supported) |
| Hooks system | `settings.json` hooks | Not supported |

## Adaptation Rules (from Canonical Registry)

When deploying from `registry/{skill}/` to Antigravity global skills:

1. **Keep filename lowercase** — `skill.md` (do NOT rename to `SKILL.md`)
2. Copy `references/` as-is if present
3. Copy `scripts/` as-is when present
4. No frontmatter changes needed; Antigravity reads the same fields
5. Deploy to: `~/.t3/userdata/providers/antigravity/<hash>/config/skills/{skill-name}/`

## Deployment

From the Skillmania repository root, use the canonical deployer. It reads the skill's targets from `meta.yaml`, preserves each harness's filename convention, and copies optional references and scripts:

```powershell
python scripts\deploy_skill.py --skill <skill-name> --antigravity-hash <provider-hash>
```

Add `--check` to report drift without writing. The Antigravity provider hash is required when Antigravity is one of the skill's targets.
