#!/usr/bin/env python3
"""
TaskCompleted Hook: Task Quality Gate
Verifies task output meets minimum quality standards before allowing completion.

TaskCompleted stdin schema (team lifecycle event):
  { "task_id": "N", "task_subject": "...", "task_description": "..." }

Strategy: Parse task description for output file paths (patterns like
"save to path/file.md" or "implement path/file.py"), then validate those files.

Exit code 2 = block completion (quality gate failed).
Exit code 0 = pass (quality verified).
"""

import sys
import json
import os
import re
import subprocess

MIN_FILE_SIZE_BYTES = 100

# Patterns to extract file paths from task descriptions
FILE_PATH_PATTERNS = [
    r'(?:save\s+to|output[:\s]+|implement\s+|create\s+|write\s+to\s+)["`\']?([^\s"`\']+\.\w+)',
    r'(war_situation_room/[^\s"`\']+\.\w+)',
    r'(build-artifacts/[^\s"`\']+\.\w+)',
    r'(\.claude/[^\s"`\']+\.\w+)',
]


def extract_output_paths(description: str) -> list[str]:
    """Extract file paths from task description text."""
    paths = []
    for pattern in FILE_PATH_PATTERNS:
        matches = re.findall(pattern, description, re.IGNORECASE)
        paths.extend(matches)
    return list(set(paths))  # deduplicate


def check_file_exists_and_size(file_path: str) -> tuple[bool, str]:
    """Check if file exists and meets minimum size requirement."""
    if not os.path.exists(file_path):
        return False, f"Output file does not exist: {file_path}"

    size = os.path.getsize(file_path)
    if size < MIN_FILE_SIZE_BYTES:
        return False, f"Output file too small ({size} bytes < {MIN_FILE_SIZE_BYTES}): {file_path}"

    return True, ""


def check_pytest_if_python(file_path: str) -> tuple[bool, str]:
    """If the output is a Python module, check if its tests pass."""
    if not file_path.endswith('.py'):
        return True, ""

    # Derive test file path
    dir_name = os.path.dirname(file_path)
    base_name = os.path.basename(file_path)

    # Look for test file in tests/ directory relative to project
    possible_test_paths = [
        os.path.join(dir_name, '..', 'tests', f'test_{base_name}'),
        os.path.join(dir_name, 'tests', f'test_{base_name}'),
    ]

    test_file = None
    for path in possible_test_paths:
        normalized = os.path.normpath(path)
        if os.path.exists(normalized):
            test_file = normalized
            break

    if test_file is None:
        # No test file found — pass (test may not be written yet)
        return True, ""

    try:
        result = subprocess.run(
            [sys.executable, '-m', 'pytest', test_file, '-v', '--tb=short'],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=os.path.dirname(os.path.abspath(file_path))
        )
        if result.returncode != 0:
            return False, f"Tests failed for {file_path}:\n{result.stdout}\n{result.stderr}"
    except subprocess.TimeoutExpired:
        return False, f"Test execution timed out for {file_path}"
    except FileNotFoundError:
        # pytest not installed — pass gracefully
        return True, ""

    return True, ""


def main():
    """Main entry point — reads TaskCompleted event data from stdin.

    TaskCompleted stdin schema (team lifecycle event):
      { "task_id": "N", "task_subject": "...", "task_description": "..." }

    Unlike PostToolUse events, TaskCompleted does NOT have tool_input.file_path.
    We extract file paths from the task description instead.
    """
    try:
        stdin_data = sys.stdin.read()
        if not stdin_data.strip():
            sys.exit(0)

        data = json.loads(stdin_data)

        # TaskCompleted schema: extract from task fields (NOT tool_input)
        description = (
            data.get('task_description', '')
            or data.get('task', {}).get('description', '')
            or data.get('description', '')
            or ''
        )
        subject = (
            data.get('task_subject', '')
            or data.get('task', {}).get('subject', '')
            or data.get('subject', '')
            or ''
        )

        combined_text = f"{subject} {description}"

        # Extract output file paths from task description
        output_paths = extract_output_paths(combined_text)

        if not output_paths:
            # No recognizable file paths in description — pass gracefully
            sys.exit(0)

        # Validate each output file
        for file_path in output_paths:
            # Skip paths that are clearly references, not outputs
            if file_path.startswith('coding-resource/') or file_path.startswith('prompt/'):
                continue

            ok, msg = check_file_exists_and_size(file_path)
            if not ok:
                print(f"QUALITY GATE FAILED: {msg}", file=sys.stderr)
                sys.exit(2)

            ok, msg = check_pytest_if_python(file_path)
            if not ok:
                print(f"QUALITY GATE FAILED: {msg}", file=sys.stderr)
                sys.exit(2)

    except json.JSONDecodeError:
        # Not valid JSON — might be a different event format; pass gracefully
        pass
    except Exception as e:
        # Non-blocking: log but don't block on unexpected errors
        print(f"verify_task_quality warning: {e}", file=sys.stderr)

    sys.exit(0)


if __name__ == '__main__':
    main()
