# Creating Skills

> Part of [The Atelier](https://alejandromeyerhans.com/atelier/) by Alejandro Meyerhans
> **Category:** Operations

Generates high-quality, predictable AI skill directories from user requirements. Use this to build new agent capabilities that can be persisted as reusable instructions.

## Quick Start

1. Download this folder into your agent's skills directory
2. Tell your agent: *"Create a new skill for [task]"* or *"Build an agent capability for [workflow]"*

## Output Structure

Every skill generated follows this hierarchy:

```
<skill-name>/
  ├── README.md          # Main logic and instructions (required)
  ├── scripts/           # Helper scripts (optional)
  ├── examples/          # Reference implementations (optional)
  └── resources/         # Templates or assets (optional)
```

## Naming Standards

- **Name:** Gerund form (e.g., `testing-code`, `managing-databases`). Max 64 chars. Lowercase, numbers, hyphens only.
- **Description:** Third person. Must include specific triggers/keywords. Max 1024 chars.

## Writing Principles

- **Conciseness** — Assume the agent is smart. Focus on the unique logic.
- **Progressive Disclosure** — Keep README under 500 lines. Link to secondary files if needed.
- **Forward Slashes** — Always use `/` for paths.
- **Degrees of Freedom:**
  - **Bullet points** for high-freedom tasks (heuristics)
  - **Code blocks** for medium-freedom (templates)
  - **Specific commands** for low-freedom (fragile operations)

## Workflow Patterns

For complex skills, include:
1. **Checklists** — Markdown checklist the agent can copy and update
2. **Validation Loops** — Plan-Validate-Execute pattern
3. **Error Handling** — Scripts as "black boxes" with `--help` fallback
