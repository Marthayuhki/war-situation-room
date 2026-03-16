#!/usr/bin/env python3
"""
PostToolUse Hook: Domain Usage Validator
Scans .py files written/edited for URLs outside ALLOWED_DOMAINS.
Exit code 2 = block (domain violation found).
Exit code 0 = pass (no violations).
"""

import sys
import json
import os
import re
from urllib.parse import urlparse

ALLOWED_DOMAINS = ["search.naver.com", "news.naver.com"]

# Patterns to skip: template strings, comments with example URLs
SKIP_PATTERNS = [
    r'\{',       # Python f-string or format template
    r'#\s*',     # Comment lines
    r'"""',      # Docstring boundaries
    r"'''",      # Docstring boundaries
]


def extract_urls(content: str) -> list[str]:
    """Extract all http/https URLs from content."""
    url_pattern = r'https?://[^\s\'"\\>)\]},]+'
    return re.findall(url_pattern, content)


def is_template_url(url: str) -> bool:
    """Check if URL contains template placeholders like {query}."""
    return '{' in url or '}' in url


def is_allowed_domain(url: str) -> bool:
    """Check if URL's domain is in the allowed list."""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        return any(hostname == d or hostname.endswith("." + d) for d in ALLOWED_DOMAINS)
    except Exception:
        return False


def is_test_file(file_path: str) -> bool:
    """Check if file is a test file or in a tests directory — exempt from domain check."""
    normalized = file_path.replace('\\', '/')
    basename = os.path.basename(normalized)
    return (
        '/tests/' in normalized
        or '/test_' in normalized
        or basename.startswith('test_')
        or basename.startswith('_test_')
        or '/fixtures/' in normalized
        or '/build-artifacts/' in normalized
    )


def validate_file(file_path: str) -> list[str]:
    """Validate a .py file for domain violations. Returns list of violating URLs."""
    if not file_path.endswith('.py'):
        return []

    # Exempt test files and fixtures — they may contain URLs for test purposes
    if is_test_file(file_path):
        return []

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except (FileNotFoundError, PermissionError, UnicodeDecodeError):
        return []

    urls = extract_urls(content)
    violations = []

    for url in urls:
        if is_template_url(url):
            continue
        if is_allowed_domain(url):
            continue
        violations.append(url)

    return violations


def main():
    """Main entry point — reads tool input from stdin."""
    try:
        stdin_data = sys.stdin.read()
        if not stdin_data.strip():
            sys.exit(0)

        data = json.loads(stdin_data)
        tool_input = data.get('tool_input', {})

        # Handle both Write (file_path) and Edit (file_path) tools
        file_path = tool_input.get('file_path', '')
        if not file_path:
            sys.exit(0)

        violations = validate_file(file_path)

        if violations:
            msg = f"DOMAIN VIOLATION in {file_path}: {violations}\n"
            msg += f"Only URLs from {ALLOWED_DOMAINS} are permitted in .py files."
            print(msg, file=sys.stderr)
            sys.exit(2)

    except json.JSONDecodeError:
        # Not valid JSON input — skip gracefully
        pass
    except Exception as e:
        # Non-blocking: log but don't block on unexpected errors
        print(f"validate_domain_usage warning: {e}", file=sys.stderr)

    sys.exit(0)


if __name__ == '__main__':
    main()
