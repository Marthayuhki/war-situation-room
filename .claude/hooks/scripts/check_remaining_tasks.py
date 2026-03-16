#!/usr/bin/env python3
"""
TeammateIdle Hook: Remaining Tasks Checker
When a teammate goes idle, checks if there are pending tasks to keep them working.

Primary data source: SOT (.claude/state.yaml) active_team.tasks_pending
Fallback: Claude Code's internal task storage (~/.claude/tasks/)

Exit code 2 = keep working (pending tasks exist, feedback sent via stderr).
Exit code 0 = allow idle (no remaining tasks).
"""

import sys
import json
import os
import glob


def read_sot_pending_tasks(project_dir: str = None) -> list[str]:
    """Read pending tasks from SOT (state.yaml) — primary, documented source."""
    if project_dir is None:
        project_dir = os.environ.get('CLAUDE_PROJECT_DIR', os.getcwd())

    sot_path = os.path.join(project_dir, '.claude', 'state.yaml')

    if not os.path.exists(sot_path):
        return []

    try:
        # Lightweight YAML parsing (avoid PyYAML dependency)
        with open(sot_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract tasks_pending list from active_team section
        # Pattern: "tasks_pending: [item1, item2]" or multi-line "- item"
        import re

        # Try inline list format: tasks_pending: ["T1", "T2"]
        inline_match = re.search(r'tasks_pending:\s*\[([^\]]*)\]', content)
        if inline_match:
            items_str = inline_match.group(1).strip()
            if items_str:
                items = [i.strip().strip('"').strip("'") for i in items_str.split(',')]
                return [i for i in items if i]

        # Try multi-line list format
        in_pending = False
        pending = []
        for line in content.split('\n'):
            stripped = line.strip()
            if 'tasks_pending:' in line:
                in_pending = True
                continue
            if in_pending:
                if stripped.startswith('- '):
                    pending.append(stripped[2:].strip().strip('"').strip("'"))
                elif stripped and not stripped.startswith('#'):
                    break  # End of list

        return pending

    except Exception:
        return []


def read_internal_tasks(team_name: str = None) -> list[dict]:
    """Fallback: Read from Claude Code's internal task storage."""
    pending = []
    home = os.path.expanduser("~")
    task_dirs = []

    if team_name:
        task_dirs.append(os.path.join(home, ".claude", "tasks", team_name))
    task_dirs.append(os.path.join(home, ".claude", "tasks"))

    for task_dir in task_dirs:
        if not os.path.isdir(task_dir):
            continue

        for task_file in glob.glob(os.path.join(task_dir, "*.json")):
            try:
                with open(task_file, 'r', encoding='utf-8') as f:
                    task = json.load(f)
                    status = task.get('status', '')
                    owner = task.get('owner', '')
                    blocked_by = task.get('blockedBy', [])

                    if status == 'pending' and not owner and not blocked_by:
                        pending.append({
                            'id': task.get('id', os.path.basename(task_file)),
                            'subject': task.get('subject', 'Unknown task'),
                        })
            except (json.JSONDecodeError, PermissionError):
                continue

    return pending


def main():
    """Main entry point — reads teammate idle event from stdin."""
    try:
        stdin_data = sys.stdin.read()
        team_name = None

        if stdin_data.strip():
            try:
                data = json.loads(stdin_data)
                team_name = data.get('team_name', None)
            except json.JSONDecodeError:
                pass

        # Primary: SOT-based task check (documented schema)
        sot_pending = read_sot_pending_tasks()

        if sot_pending:
            task_list = "\n".join(f"  - {t}" for t in sot_pending[:5])
            msg = (
                f"There are {len(sot_pending)} pending task(s) in SOT:\n"
                f"{task_list}\n"
                f"Please claim and work on the next available task."
            )
            print(msg, file=sys.stderr)
            sys.exit(2)  # Keep teammate working

        # Fallback: Claude Code internal task storage
        internal_pending = read_internal_tasks(team_name)

        if internal_pending:
            task_list = "\n".join(
                f"  - [{t['id']}] {t['subject']}" for t in internal_pending[:5]
            )
            msg = (
                f"There are {len(internal_pending)} pending task(s) available:\n"
                f"{task_list}\n"
                f"Please claim and work on the next available task."
            )
            print(msg, file=sys.stderr)
            sys.exit(2)  # Keep teammate working

    except Exception as e:
        print(f"check_remaining_tasks warning: {e}", file=sys.stderr)

    sys.exit(0)  # Allow idle — no tasks remaining


if __name__ == '__main__':
    main()
