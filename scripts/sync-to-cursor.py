#!/usr/bin/env python3
"""Sync skills from agent-skills (source of truth) to parallel-cursor-plugin.

Differences between the two repos:
- Cursor SKILL.md frontmatter omits Claude Code-specific fields:
  user-invocable, argument-hint, context, agent
- Cursor skills replace the trailing "## Setup" section (which has full
  install commands inline) with a brief "## If `parallel-cli` is not
  found" stanza that delegates to the cursor /parallel-setup command
- Cursor has seven CLI skills; setup/status/result are slash commands,
  not skills, so they are skipped. Search/extract descriptions use the CLI
  as the default because this package does not bundle the source's MCP.
- Missing command wrappers are generated; existing wrappers and version
  remain owned by the Cursor repository.

Usage:
    python3 scripts/sync-to-cursor.py [--dry-run] [--cursor-repo PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CURSOR_REPO = REPO_ROOT.parent / "parallel-cursor-plugin"

# Skills synced as cursor skills. setup/result/status exist in agent-skills as
# user-invocable skills, but cursor exposes those as commands — skip them.
SKILLS_TO_SYNC = [
    "parallel-web-search",
    "parallel-web-extract",
    "parallel-decide",
    "parallel-deep-research",
    "parallel-data-enrichment",
    "parallel-findall",
    "parallel-monitor",
]

# Frontmatter fields that only make sense in Claude Code agent-skills.
CC_ONLY_FIELDS = {"user-invocable", "argument-hint", "context", "agent"}

CURSOR_DESCRIPTIONS = {
    "parallel-web-search": (
        "CLI web search, the default for lookups, current information and research queries. "
        "Save retrieved sources as JSON and cite them. Only use parallel-deep-research "
        "when the user explicitly requests deep or exhaustive research."
    ),
    "parallel-web-extract": (
        "CLI content extraction from one or more URLs, including webpages, articles and PDFs. "
        "Save JSON, preserve successful content and report per-URL failures."
    ),
}

# Replacement for the agent-skills "## Setup" trailing section.
# Heading is intentionally specific to "binary not installed" so it doesn't
# get conflated with the in-body "errors with `no such command`" guidance,
# which covers a separate failure mode (stale CLI). Setup also explains
# installation-method-specific upgrades and authentication recovery.
CURSOR_SETUP_SECTION = """## If the `parallel-cli` binary is not installed

If the shell reports `command not found: parallel-cli`, stop and tell the user to run `/parallel-setup`, then retry their request. Do not substitute built-in search, another provider or an answer from memory.

### Command and authentication failures

`No such command`, `No such option` or `unrecognized arguments` from an installed CLI indicate a stale or mismatched interface. Check its version and upgrade through its installation method using `/parallel-setup`; `parallel-cli update` is for standalone installs only. Verify the required command in the same Cursor terminal before retrying.

For authentication errors, run `parallel-cli auth --json` and inspect `authenticated`; exit zero alone does not prove authentication. Use `/parallel-setup` for terminal login or environment-key guidance, without requesting credentials in chat. A `403` can be an authorization or billing error: report the actual error and do not assume insufficient balance or add funds automatically.

For other API/input errors, report the error without calling it a version problem. Reuse saved run IDs to resume asynchronous work. After an ambiguous creation failure, resolve whether a job exists before retrying creation.
"""

# Skill → cursor command wrapper config. Heading-label is the noun the
# command's body uses for $ARGUMENTS ("Query: ...", "URLs: ...", etc.).
COMMAND_WRAPPERS = {
    "parallel-decide": {
        "command": "parallel-decide",
        "title": "Web-grounded decisions",
        "description": "Answer a yes/no, choice, or score question using current web evidence. Usage: /parallel-decide <question>",
        "label": "Question",
    },
    "parallel-web-search": {
        "command": "parallel-search",
        "title": "Web Search",
        "description": "Web search for a given query (default for most research queries). Usage: /parallel-search <query>",
        "label": "Query",
    },
    "parallel-web-extract": {
        "command": "parallel-extract",
        "title": "URL Content Extraction",
        "description": "URL content extraction for webpages, articles, PDFs. Usage: /parallel-extract <url> [url2] [url3]",
        "label": "URLs",
    },
    "parallel-deep-research": {
        "command": "parallel-research",
        "title": "Deep Research",
        "description": "Exhaustive multi-source research on a topic (slower, use only when explicitly requested). Usage: /parallel-research <topic>",
        "label": "Topic",
    },
    "parallel-data-enrichment": {
        "command": "parallel-enrich",
        "title": "Data Enrichment",
        "description": "Bulk data enrichment with web-sourced fields. Usage: /parallel-enrich <file or entities> with <fields to add>",
        "label": "Request",
    },
    "parallel-findall": {
        "command": "parallel-findall",
        "title": "FindAll: Entity Discovery",
        "description": "Discover entities (companies, people, products) matching a natural-language description. Usage: /parallel-findall <objective>",
        "label": "Objective",
    },
    "parallel-monitor": {
        "command": "parallel-monitor",
        "title": "Web Monitor",
        "description": "Continuously track the web for changes on a recurring cadence. Usage: /parallel-monitor <action>",
        "label": "Request",
    },
}


def transform_frontmatter(fm: str) -> str:
    """Adapt platform fields and routing; retain all other source metadata."""
    name_match = re.search(r"(?m)^name:\s*([^\s]+)", fm)
    description = CURSOR_DESCRIPTIONS.get(name_match.group(1)) if name_match else None
    out: list[str] = []
    skip_continuation = False
    for line in fm.splitlines():
        m = re.match(r"^([a-zA-Z_-]+):", line)
        if m:
            skip_continuation = m.group(1) in CC_ONLY_FIELDS
            if skip_continuation:
                continue
            if m.group(1) == "description" and description is not None:
                out.append(f"description: {json.dumps(description)}")
                skip_continuation = True
                continue
        elif skip_continuation and (line.startswith((" ", "\t")) or line.strip() == ""):
            # multi-line value continuation of a skipped field
            continue
        else:
            skip_continuation = False
        out.append(line)
    return "\n".join(out).rstrip()


def transform_body(body: str) -> str:
    """Replace trailing '## Setup' section with cursor's variant."""
    m = re.search(r"\n## Setup\b", body)
    if m is None:
        return body.rstrip() + "\n"
    return body[: m.start()].rstrip() + "\n\n" + CURSOR_SETUP_SECTION


def transform_skill(content: str) -> str:
    fm_match = re.match(r"^---\n(.*?)\n---\n(.*)", content, re.DOTALL)
    if fm_match is None:
        raise ValueError("no frontmatter found")
    fm, body = fm_match.group(1), fm_match.group(2)
    return f"---\n{transform_frontmatter(fm)}\n---\n\n{transform_body(body).lstrip()}"


def make_command_wrapper(skill: str) -> str:
    cfg = COMMAND_WRAPPERS[skill]
    return (
        f"---\n"
        f"name: {cfg['command']}\n"
        f"description: \"{cfg['description']}\"\n"
        f"---\n"
        f"\n"
        f"# {cfg['title']}\n"
        f"\n"
        f"## {cfg['label']}: $ARGUMENTS\n"
        f"\n"
        f"Use the **{skill}** skill. Follow the skill instructions exactly.\n"
    )


def sync(cursor_repo: Path, dry_run: bool) -> int:
    if not cursor_repo.exists():
        print(f"error: cursor repo not found at {cursor_repo}", file=sys.stderr)
        return 1

    src_skills = REPO_ROOT / "skills"
    dst_skills = cursor_repo / "skills"
    dst_commands = cursor_repo / "commands"
    plugin_json_path = cursor_repo / ".cursor-plugin" / "plugin.json"

    plugin_json = json.loads(plugin_json_path.read_text())
    existing_commands = list(plugin_json.get("commands", []))

    changed: list[str] = []

    for skill in SKILLS_TO_SYNC:
        src = src_skills / skill / "SKILL.md"
        if not src.exists():
            print(f"warn: source missing: {src}", file=sys.stderr)
            continue

        dst = dst_skills / skill / "SKILL.md"
        new_content = transform_skill(src.read_text())
        old_content = dst.read_text() if dst.exists() else None

        if old_content != new_content:
            changed.append(str(dst.relative_to(cursor_repo)))
            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(new_content)

        # Ensure a command wrapper exists for this skill.
        cmd_cfg = COMMAND_WRAPPERS.get(skill)
        if cmd_cfg is None:
            continue
        cmd_path = dst_commands / f"{cmd_cfg['command']}.md"
        if not cmd_path.exists():
            wrapper = make_command_wrapper(skill)
            changed.append(str(cmd_path.relative_to(cursor_repo)))
            if not dry_run:
                cmd_path.parent.mkdir(parents=True, exist_ok=True)
                cmd_path.write_text(wrapper)

            cmd_rel = f"commands/{cmd_cfg['command']}.md"
            if cmd_rel not in existing_commands:
                existing_commands.append(cmd_rel)

    if existing_commands != plugin_json.get("commands", []):
        plugin_json["commands"] = existing_commands
        changed.append(str(plugin_json_path.relative_to(cursor_repo)))
        if not dry_run:
            plugin_json_path.write_text(json.dumps(plugin_json, indent=2) + "\n")

    if changed:
        verb = "Would update" if dry_run else "Updated"
        print(f"{verb} {len(changed)} file(s) in {cursor_repo.name}:")
        for f in changed:
            print(f"  {f}")
    else:
        print(f"No changes — {cursor_repo.name} is already in sync.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cursor-repo", type=Path, default=DEFAULT_CURSOR_REPO)
    p.add_argument("--dry-run", action="store_true", help="show what would change without writing")
    args = p.parse_args()
    return sync(args.cursor_repo, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
