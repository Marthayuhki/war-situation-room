#!/usr/bin/env python3
"""
Crawler Safety Validator — AST-Based Static Analysis

Validates war_situation_room/crawler/naver_news.py for safety compliance:
- ALLOWED_DOMAINS imported from config
- validate_url() function defined
- validate_url() called before every requests.get()
- timeout parameter in every requests.get() call
- random.uniform delay exists
- BeautifulSoup import present

Zero LLM judgment — pure AST analysis.

Usage:
    python3 validate_crawler_safety.py --project-dir /path/to/project

Exit codes:
    0 = all checks pass
    1 = one or more checks failed
    2 = crawler file not found
"""

import sys
import os
import ast
import argparse


class CrawlerSafetyAnalyzer(ast.NodeVisitor):
    """AST visitor that checks crawler safety patterns."""

    def __init__(self):
        self.has_allowed_domains_import = False
        self.has_validate_url_def = False
        self.has_beautifulsoup_import = False
        self.has_random_uniform = False
        self.requests_get_calls = []      # list of (lineno, has_timeout)
        self.validate_url_calls = set()   # set of lineno
        self.all_function_calls = {}      # lineno → function_name

    def visit_ImportFrom(self, node):
        """Check for 'from config import ALLOWED_DOMAINS'."""
        if node.module and 'config' in node.module:
            for alias in node.names:
                if alias.name == 'ALLOWED_DOMAINS':
                    self.has_allowed_domains_import = True
                elif alias.name == '*':
                    # Wildcard import — might include ALLOWED_DOMAINS
                    self.has_allowed_domains_import = True

        # Check for BeautifulSoup
        if node.module and 'bs4' in node.module:
            for alias in node.names:
                if 'BeautifulSoup' in alias.name:
                    self.has_beautifulsoup_import = True

        self.generic_visit(node)

    def visit_Import(self, node):
        """Check for 'import bs4' or 'import requests'."""
        for alias in node.names:
            if 'bs4' in alias.name:
                self.has_beautifulsoup_import = True
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        """Check for validate_url function definition."""
        if node.name == 'validate_url':
            self.has_validate_url_def = True
        self.generic_visit(node)

    def visit_Call(self, node):
        """Track function calls for safety analysis."""
        lineno = getattr(node, 'lineno', 0)

        # Check for requests.get() calls
        if isinstance(node.func, ast.Attribute):
            if node.func.attr == 'get':
                if isinstance(node.func.value, ast.Name) and node.func.value.id == 'requests':
                    has_timeout = any(kw.arg == 'timeout' for kw in node.keywords)
                    self.requests_get_calls.append((lineno, has_timeout))

        # Check for validate_url() calls
        if isinstance(node.func, ast.Name) and node.func.id == 'validate_url':
            self.validate_url_calls.add(lineno)
        elif isinstance(node.func, ast.Attribute) and node.func.attr == 'validate_url':
            self.validate_url_calls.add(lineno)

        # Check for random.uniform() calls
        if isinstance(node.func, ast.Attribute):
            if node.func.attr == 'uniform':
                if isinstance(node.func.value, ast.Name) and node.func.value.id == 'random':
                    self.has_random_uniform = True

        self.generic_visit(node)


def analyze_crawler(project_dir: str) -> tuple[list[str], list[str]]:
    """Analyze naver_news.py for safety compliance.

    Returns (passed: list[str], failed: list[str]).
    """
    crawler_path = os.path.join(
        project_dir, "war_situation_room", "crawler", "naver_news.py"
    )

    if not os.path.exists(crawler_path):
        return [], [f"CS-0: naver_news.py not found at {crawler_path}"]

    with open(crawler_path, 'r', encoding='utf-8') as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [], [f"CS-0: SyntaxError in naver_news.py: {e}"]

    analyzer = CrawlerSafetyAnalyzer()
    analyzer.visit(tree)

    passed = []
    failed = []

    # CS-1: ALLOWED_DOMAINS import
    if analyzer.has_allowed_domains_import:
        passed.append("CS-1: ALLOWED_DOMAINS imported from config")
    else:
        failed.append("CS-1: ALLOWED_DOMAINS not imported from config module")

    # CS-2: validate_url() function defined
    if analyzer.has_validate_url_def:
        passed.append("CS-2: validate_url() function defined")
    else:
        failed.append("CS-2: validate_url() function not defined")

    # CS-3: validate_url() called before every requests.get()
    if not analyzer.requests_get_calls:
        passed.append("CS-3: No requests.get() calls found (may be using a wrapper)")
    else:
        uncovered = []
        for req_line, _ in analyzer.requests_get_calls:
            # Check if validate_url() is called within 15 lines before requests.get()
            covered = any(
                (req_line - 15) <= vline <= req_line
                for vline in analyzer.validate_url_calls
            )
            if not covered:
                uncovered.append(req_line)

        if uncovered:
            failed.append(
                f"CS-3: requests.get() at line(s) {uncovered} "
                f"not preceded by validate_url() call"
            )
        else:
            passed.append(
                f"CS-3: All {len(analyzer.requests_get_calls)} requests.get() calls "
                f"preceded by validate_url()"
            )

    # CS-4: timeout in every requests.get()
    no_timeout = [line for line, has_to in analyzer.requests_get_calls if not has_to]
    if no_timeout:
        failed.append(f"CS-4: requests.get() at line(s) {no_timeout} missing timeout parameter")
    elif analyzer.requests_get_calls:
        passed.append(f"CS-4: All requests.get() calls include timeout parameter")
    else:
        passed.append("CS-4: No requests.get() calls to check (N/A)")

    # CS-5: Random delay
    if analyzer.has_random_uniform:
        passed.append("CS-5: random.uniform() delay found")
    else:
        # Fallback: check source text for any delay pattern
        if 'time.sleep' in source and 'random' in source:
            passed.append("CS-5: Delay pattern found (time.sleep + random)")
        else:
            failed.append("CS-5: No random.uniform() or delay pattern found")

    # CS-6: BeautifulSoup import
    if analyzer.has_beautifulsoup_import:
        passed.append("CS-6: BeautifulSoup imported from bs4")
    else:
        # Fallback: check source text
        if 'BeautifulSoup' in source:
            passed.append("CS-6: BeautifulSoup reference found in source")
        else:
            failed.append("CS-6: No BeautifulSoup import found")

    return passed, failed


def main():
    parser = argparse.ArgumentParser(description="Crawler Safety Validator")
    parser.add_argument("--project-dir", default=".",
                        help="Project root directory")
    args = parser.parse_args()

    passed, failed = analyze_crawler(args.project_dir)

    print(f"\n{'='*60}", file=sys.stderr)
    print("CRAWLER SAFETY ANALYSIS", file=sys.stderr)
    print(f"{'='*60}", file=sys.stderr)

    for msg in passed:
        print(f"  PASS  {msg}", file=sys.stderr)
    for msg in failed:
        print(f"  FAIL  {msg}", file=sys.stderr)

    total = len(passed) + len(failed)
    print(f"\n  Total: {len(passed)}/{total} passed, {len(failed)} failed", file=sys.stderr)
    print(f"{'='*60}", file=sys.stderr)

    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    main()
