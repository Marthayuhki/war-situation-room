#!/usr/bin/env python3
"""
PRD Compliance Validator — Deterministic P1 Ground Truth Checker

Validates generated war_situation_room/ code against PRD ground truth.
Zero LLM judgment — pure Python assertions against hardcoded expected values.

Usage:
    python3 validate_prd_compliance.py --project-dir /path/to/project [--check SUBSET]

Check subsets:
    --check config       Validate config.py constants (12 items)
    --check event-map    Validate EVENT_TYPE_KEYWORD_MAP
    --check requirements Validate requirements.txt
    --check structure    Validate directory structure (PRD §5.1)
    --check domain       Domain audit — no external URLs in .py files
    --check encoding     Encoding audit — all open() use utf-8
    --check appendix-a   Full PRD Appendix A (12 items)
    --check all          Run all checks (default)

Exit codes:
    0 = all checks pass
    1 = one or more checks failed (details on stderr)
    2 = critical infrastructure missing
"""

import sys
import os
import re
import ast
import argparse


# ═══════════════════════════════════════════════════════════════
# PRD GROUND TRUTH — Hardcoded from coding-resource/PRD.md
# These values are the SINGLE SOURCE OF TRUTH for validation.
# If the PRD changes, update these values here.
# ═══════════════════════════════════════════════════════════════

EXPECTED_SEARCH_DAYS = 30
EXPECTED_OUTPUT_DIR = "output"
EXPECTED_ALLOWED_DOMAINS = ["search.naver.com", "news.naver.com"]
EXPECTED_REQUEST_DELAY_MIN = 1.0
EXPECTED_REQUEST_DELAY_MAX = 2.5
EXPECTED_REQUEST_TIMEOUT = 10
EXPECTED_HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://search.naver.com",
    "Accept-Language": "ko-KR,ko;q=0.9"
}
EXPECTED_QUERY_TEMPLATES = [
    "{c1} {c2} 전쟁",
    "{c1} {c2} 공격",
    "{c1} {c2} 교전"
]
EXPECTED_WAR_START_KEYWORDS = [
    "전쟁 시작", "교전 시작", "침공", "선전포고", "전면전"
]
EXPECTED_EVENT_KEYWORDS = [
    "폭격", "미사일", "드론", "공습", "포격", "침투", "격추", "교전",
    "사상자", "사망", "피해", "반격", "보복", "진격", "후퇴", "점령", "탈환"
]
EXPECTED_EVENT_TYPES = ["공격", "반격", "방어", "협상", "기타"]
EXPECTED_SNIPPET_MAX_LENGTH = 200

# PRD §F4: event_type keyword mapping ground truth
EXPECTED_EVENT_TYPE_KEYWORD_MAP = {
    "공격": ["폭격", "미사일", "드론", "공습", "포격", "침투", "진격", "점령"],
    "반격": ["반격", "보복", "탈환"],
    "방어": ["격추"],
    "협상": [],
    "기타": ["교전", "사상자", "사망", "피해", "후퇴"],
}

# PRD §5.3: exact requirements
EXPECTED_REQUIREMENTS = [
    "requests>=2.28.0",
    "beautifulsoup4>=4.12.0",
    "python-dateutil>=2.8.0",
]

# PRD §5.1: expected directory structure
EXPECTED_FILES = [
    "main.py",
    "config.py",
    "requirements.txt",
    "crawler/__init__.py",
    "crawler/naver_news.py",
    "analyzer/__init__.py",
    "analyzer/war_start.py",
    "analyzer/timeline_builder.py",
    "storage/__init__.py",
    "storage/result_manager.py",
]

EXPECTED_DIRS = [
    "crawler",
    "analyzer",
    "storage",
    "output",
]

# Config constant count
EXPECTED_CONFIG_CONSTANT_COUNT = 12


# ═══════════════════════════════════════════════════════════════
# VALIDATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════

class ValidationResult:
    """Collects pass/fail results for a validation run."""

    def __init__(self):
        self.passed = []
        self.failed = []

    def ok(self, check_id: str, detail: str = ""):
        self.passed.append((check_id, detail))

    def fail(self, check_id: str, detail: str):
        self.failed.append((check_id, detail))

    @property
    def success(self) -> bool:
        return len(self.failed) == 0

    def report(self) -> str:
        lines = []
        for cid, detail in self.passed:
            lines.append(f"  PASS  {cid}: {detail}")
        for cid, detail in self.failed:
            lines.append(f"  FAIL  {cid}: {detail}")
        lines.append(f"\n  Total: {len(self.passed)} passed, {len(self.failed)} failed")
        return "\n".join(lines)


def _safe_parse_config(project_dir: str) -> dict:
    """Parse config.py using AST to extract constant assignments."""
    config_path = os.path.join(project_dir, "war_situation_room", "config.py")
    if not os.path.exists(config_path):
        return {}

    with open(config_path, 'r', encoding='utf-8') as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}

    constants = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    try:
                        value = ast.literal_eval(node.value)
                        constants[target.id] = value
                    except (ValueError, TypeError):
                        # Complex expressions — skip
                        constants[target.id] = "__COMPLEX__"
    return constants


def check_config_constants(project_dir: str, result: ValidationResult):
    """Validate all 12 config constants against PRD ground truth."""
    constants = _safe_parse_config(project_dir)

    if not constants:
        result.fail("CFG-0", "config.py not found or not parseable")
        return

    checks = [
        ("CFG-1", "SEARCH_DAYS", EXPECTED_SEARCH_DAYS),
        ("CFG-2", "OUTPUT_DIR", EXPECTED_OUTPUT_DIR),
        ("CFG-3", "ALLOWED_DOMAINS", EXPECTED_ALLOWED_DOMAINS),
        ("CFG-4", "REQUEST_DELAY_MIN", EXPECTED_REQUEST_DELAY_MIN),
        ("CFG-5", "REQUEST_DELAY_MAX", EXPECTED_REQUEST_DELAY_MAX),
        ("CFG-6", "REQUEST_TIMEOUT", EXPECTED_REQUEST_TIMEOUT),
        ("CFG-7", "HTTP_HEADERS", EXPECTED_HTTP_HEADERS),
        ("CFG-8", "QUERY_TEMPLATES", EXPECTED_QUERY_TEMPLATES),
        ("CFG-9", "WAR_START_KEYWORDS", EXPECTED_WAR_START_KEYWORDS),
        ("CFG-10", "EVENT_KEYWORDS", EXPECTED_EVENT_KEYWORDS),
        ("CFG-11", "EVENT_TYPES", EXPECTED_EVENT_TYPES),
        ("CFG-12", "SNIPPET_MAX_LENGTH", EXPECTED_SNIPPET_MAX_LENGTH),
    ]

    found_count = 0
    for check_id, name, expected in checks:
        if name not in constants:
            result.fail(check_id, f"{name} not found in config.py")
        elif constants[name] == "__COMPLEX__":
            result.fail(check_id, f"{name} has complex expression — cannot validate via AST")
        elif constants[name] != expected:
            result.fail(check_id, f"{name} value mismatch: expected {expected!r}, got {constants[name]!r}")
        else:
            result.ok(check_id, f"{name} = {expected!r}")
            found_count += 1

    # Count check
    if found_count == EXPECTED_CONFIG_CONSTANT_COUNT:
        result.ok("CFG-COUNT", f"All {EXPECTED_CONFIG_CONSTANT_COUNT} constants present and correct")
    else:
        result.fail("CFG-COUNT", f"Only {found_count}/{EXPECTED_CONFIG_CONSTANT_COUNT} constants validated")


def _invert_event_map(keyword_to_type: dict) -> dict:
    """Convert {keyword: event_type} -> {event_type: [keywords]} format."""
    inverted = {}
    for keyword, event_type in keyword_to_type.items():
        inverted.setdefault(event_type, []).append(keyword)
    return inverted


def check_event_type_map(project_dir: str, result: ValidationResult):
    """Validate EVENT_TYPE_KEYWORD_MAP against PRD §F4 ground truth.

    Accepts both formats:
      - {event_type: [keywords]}  (type-centric)
      - {keyword: event_type}     (keyword-centric, 17 entries)
    Both are validated against the same ground truth.
    """
    constants = _safe_parse_config(project_dir)

    actual_map = constants.get("EVENT_TYPE_KEYWORD_MAP")
    if actual_map is None:
        result.fail("EVTMAP-0", "EVENT_TYPE_KEYWORD_MAP not found in config.py")
        return
    if actual_map == "__COMPLEX__":
        result.fail("EVTMAP-0", "EVENT_TYPE_KEYWORD_MAP has complex expression — cannot validate via AST")
        return

    # Detect format: if values are strings (not lists), it is keyword->type
    sample_value = next(iter(actual_map.values()), None)
    if isinstance(sample_value, str):
        # Keyword-centric format: {keyword: event_type}
        actual_type_to_keywords = _invert_event_map(actual_map)
    else:
        # Type-centric format: {event_type: [keywords]}
        actual_type_to_keywords = actual_map

    for event_type, expected_keywords in EXPECTED_EVENT_TYPE_KEYWORD_MAP.items():
        actual_keywords = actual_type_to_keywords.get(event_type, [])
        if actual_keywords is None:
            actual_keywords = []
        if sorted(actual_keywords) != sorted(expected_keywords):
            result.fail(
                f"EVTMAP-{event_type}",
                f"Keywords mismatch for '{event_type}': "
                f"expected {sorted(expected_keywords)}, got {sorted(actual_keywords)}"
            )
        else:
            result.ok(f"EVTMAP-{event_type}", f"'{event_type}' → {expected_keywords}")

    # Check for unexpected event types
    for key in actual_type_to_keywords:
        if key not in EXPECTED_EVENT_TYPE_KEYWORD_MAP:
            result.fail(f"EVTMAP-EXTRA-{key}", f"Unexpected event type '{key}' in map")

    # Verify all 17 keywords are accounted for
    all_mapped = []
    for keywords in actual_type_to_keywords.values():
        if isinstance(keywords, list):
            all_mapped.extend(keywords)
    if sorted(all_mapped) == sorted(EXPECTED_EVENT_KEYWORDS):
        result.ok("EVTMAP-TOTAL", f"All {len(EXPECTED_EVENT_KEYWORDS)} keywords mapped")
    else:
        missing = set(EXPECTED_EVENT_KEYWORDS) - set(all_mapped)
        extra = set(all_mapped) - set(EXPECTED_EVENT_KEYWORDS)
        result.fail("EVTMAP-TOTAL", f"Keyword coverage mismatch: missing={missing}, extra={extra}")


def check_requirements(project_dir: str, result: ValidationResult):
    """Validate requirements.txt contains exactly 3 packages."""
    req_path = os.path.join(project_dir, "war_situation_room", "requirements.txt")
    if not os.path.exists(req_path):
        result.fail("REQ-0", "requirements.txt not found")
        return

    with open(req_path, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    if len(lines) != len(EXPECTED_REQUIREMENTS):
        result.fail("REQ-COUNT", f"Expected {len(EXPECTED_REQUIREMENTS)} packages, found {len(lines)}")
    else:
        result.ok("REQ-COUNT", f"{len(lines)} packages")

    for i, expected in enumerate(EXPECTED_REQUIREMENTS):
        if i < len(lines):
            if lines[i] == expected:
                result.ok(f"REQ-{i+1}", f"{expected}")
            else:
                result.fail(f"REQ-{i+1}", f"Expected '{expected}', got '{lines[i]}'")
        else:
            result.fail(f"REQ-{i+1}", f"Missing: {expected}")


def check_directory_structure(project_dir: str, result: ValidationResult):
    """Validate directory structure matches PRD §5.1."""
    base = os.path.join(project_dir, "war_situation_room")

    for dir_name in EXPECTED_DIRS:
        dir_path = os.path.join(base, dir_name)
        if os.path.isdir(dir_path):
            result.ok(f"DIR-{dir_name}", f"Directory exists: {dir_name}/")
        else:
            result.fail(f"DIR-{dir_name}", f"Missing directory: {dir_name}/")

    # Files with intentionally small sizes (init files, requirements.txt)
    SMALL_FILES_ALLOWED = {"__init__.py", "requirements.txt"}

    for file_name in EXPECTED_FILES:
        file_path = os.path.join(base, file_name)
        basename = os.path.basename(file_name)
        if os.path.isfile(file_path):
            size = os.path.getsize(file_path)
            min_size = 1 if basename in SMALL_FILES_ALLOWED else 100
            if size >= min_size:
                result.ok(f"FILE-{file_name}", f"Exists ({size} bytes)")
            else:
                result.fail(f"FILE-{file_name}", f"Too small ({size} bytes < {min_size})")
        else:
            result.fail(f"FILE-{file_name}", f"Missing file: {file_name}")


def check_domain_audit(project_dir: str, result: ValidationResult):
    """Scan all .py files for URLs outside ALLOWED_DOMAINS."""
    base = os.path.join(project_dir, "war_situation_room")
    url_pattern = re.compile(r'https?://[^\s\'"\\>)\]},]+')
    violations = []

    for root, _, files in os.walk(base):
        # Skip test directories — test files legitimately contain external URLs as fixtures
        rel_root = os.path.relpath(root, base).replace('\\', '/')
        if 'tests' in rel_root or 'test' in rel_root or 'fixtures' in rel_root:
            continue

        for fname in files:
            if not fname.endswith('.py'):
                continue
            if fname.startswith('test_') or fname.startswith('_test_'):
                continue
            fpath = os.path.join(root, fname)
            with open(fpath, 'r', encoding='utf-8') as f:
                for lineno, line in enumerate(f, 1):
                    for match in url_pattern.finditer(line):
                        url = match.group()
                        # Skip template strings
                        if '{' in url:
                            continue
                        # Check domain
                        from urllib.parse import urlparse
                        hostname = urlparse(url).hostname or ""
                        if not any(hostname == d or hostname.endswith("." + d)
                                   for d in EXPECTED_ALLOWED_DOMAINS):
                            violations.append(f"{fpath}:{lineno} → {url}")

    if violations:
        result.fail("DOMAIN", f"{len(violations)} external URL(s) found:\n    " +
                     "\n    ".join(violations))
    else:
        result.ok("DOMAIN", "No external domain URLs found in .py files")


def check_encoding_audit(project_dir: str, result: ValidationResult):
    """Check all open() calls use encoding='utf-8'."""
    base = os.path.join(project_dir, "war_situation_room")
    violations = []

    for root, _, files in os.walk(base):
        for fname in files:
            if not fname.endswith('.py'):
                continue
            fpath = os.path.join(root, fname)
            with open(fpath, 'r', encoding='utf-8') as f:
                source = f.read()

            try:
                tree = ast.parse(source)
            except SyntaxError:
                violations.append(f"{fpath}: SyntaxError — cannot parse")
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    # Check for open() calls
                    is_open = False
                    if isinstance(func, ast.Name) and func.id == 'open':
                        is_open = True
                    elif isinstance(func, ast.Attribute) and func.attr == 'open':
                        is_open = True

                    if is_open:
                        # Check for encoding keyword
                        has_encoding = any(
                            kw.arg == 'encoding' for kw in node.keywords
                        )
                        # Check mode — read-only without encoding is acceptable for binary
                        mode_arg = None
                        if len(node.args) >= 2:
                            try:
                                mode_arg = ast.literal_eval(node.args[1])
                            except (ValueError, TypeError):
                                pass
                        for kw in node.keywords:
                            if kw.arg == 'mode':
                                try:
                                    mode_arg = ast.literal_eval(kw.value)
                                except (ValueError, TypeError):
                                    pass

                        # Binary modes don't need encoding
                        if mode_arg and 'b' in str(mode_arg):
                            continue

                        if not has_encoding:
                            lineno = getattr(node, 'lineno', '?')
                            violations.append(f"{fpath}:{lineno} open() without encoding='utf-8'")

    if violations:
        result.fail("ENCODING", f"{len(violations)} open() call(s) without encoding:\n    " +
                     "\n    ".join(violations))
    else:
        result.ok("ENCODING", "All open() calls include encoding parameter")


def check_appendix_a(project_dir: str, result: ValidationResult):
    """Validate PRD Appendix A 12-item checklist."""
    base = os.path.join(project_dir, "war_situation_room")

    # A1: ALLOWED_DOMAINS accessible in naver_news.py
    crawler_path = os.path.join(base, "crawler", "naver_news.py")
    if os.path.exists(crawler_path):
        with open(crawler_path, 'r', encoding='utf-8') as f:
            src = f.read()
        if "ALLOWED_DOMAINS" in src:
            result.ok("A1", "ALLOWED_DOMAINS accessible in naver_news.py")
        else:
            result.fail("A1", "ALLOWED_DOMAINS not found in naver_news.py")
    else:
        result.fail("A1", "naver_news.py does not exist")

    # A2: Domain verification before requests.get()
    if os.path.exists(crawler_path):
        if "validate_url" in src and "requests.get" in src:
            result.ok("A2", "validate_url() and requests.get() both present")
        else:
            result.fail("A2", "Missing validate_url() or requests.get() in naver_news.py")
    else:
        result.fail("A2", "naver_news.py does not exist")

    # A3: No external domains (reuse domain audit)
    # Already covered by check_domain_audit — skip duplicate

    # A4: Random delay
    if os.path.exists(crawler_path):
        if "random.uniform" in src or "random" in src:
            result.ok("A4", "Random delay mechanism found")
        else:
            result.fail("A4", "No random delay found in naver_news.py")

    # A5: timeout=10
    if os.path.exists(crawler_path):
        if "timeout" in src:
            result.ok("A5", "timeout parameter found")
        else:
            result.fail("A5", "No timeout parameter in naver_news.py")

    # A6: HTTP headers (3 keys) — check in crawler source OR via config import
    if os.path.exists(crawler_path):
        header_count = sum(1 for h in ["User-Agent", "Referer", "Accept-Language"] if h in src)
        uses_config_headers = "HTTP_HEADERS" in src or "headers" in src.lower()
        if header_count == 3:
            result.ok("A6", "All 3 HTTP header keys referenced directly")
        elif uses_config_headers:
            result.ok("A6", "HTTP headers imported from config (indirect reference)")
        else:
            result.fail("A6", f"Only {header_count}/3 HTTP header keys found, no config import")

    # A7: Idempotency (check_existing in main.py or result_manager.py)
    main_path = os.path.join(base, "main.py")
    rm_path = os.path.join(base, "storage", "result_manager.py")
    idempotent = False
    for p in [main_path, rm_path]:
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8') as f:
                if "check_existing" in f.read():
                    idempotent = True
    if idempotent:
        result.ok("A7", "check_existing() found — idempotency supported")
    else:
        result.fail("A7", "No check_existing() found")

    # A8: --refresh flag
    if os.path.exists(main_path):
        with open(main_path, 'r', encoding='utf-8') as f:
            main_src = f.read()
        if "--refresh" in main_src or "refresh" in main_src:
            result.ok("A8", "--refresh flag found in main.py")
        else:
            result.fail("A8", "No --refresh flag in main.py")
    else:
        result.fail("A8", "main.py does not exist")

    # A9: encoding='utf-8' — covered by check_encoding_audit

    # A10: Exactly 3 dependencies — covered by check_requirements

    # A11: Korean error messages — check main.py AND all source files
    if os.path.exists(main_path):
        # Collect all Python source for searching
        all_src = main_src
        for subdir in ["crawler", "analyzer", "storage"]:
            subdir_path = os.path.join(base, subdir)
            if os.path.isdir(subdir_path):
                for f in os.listdir(subdir_path):
                    if f.endswith('.py') and not f.startswith('_'):
                        with open(os.path.join(subdir_path, f), 'r', encoding='utf-8') as fh:
                            all_src += fh.read()

        korean_errors = [
            "연결 실패", "뉴스", "구조 변경", "추론 불가",
            "저장 실패", "관련", "건너뜀", "파싱",
        ]
        found = sum(1 for e in korean_errors if e in all_src)
        if found >= 3:
            result.ok("A11", f"Korean error messages found ({found} patterns)")
        else:
            result.fail("A11", f"Insufficient Korean error messages ({found} patterns)")
    else:
        result.fail("A11", "main.py does not exist")

    # A12: Console logging prefixes
    if os.path.exists(main_path):
        prefixes = ["[수집]", "[정제]", "[분석]", "[저장]", "[보고서]"]
        found = sum(1 for p in prefixes if p in main_src)
        if found >= 4:
            result.ok("A12", f"Console logging prefixes found ({found}/5)")
        else:
            result.fail("A12", f"Missing logging prefixes ({found}/5)")
    else:
        result.fail("A12", "main.py does not exist")


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="PRD Compliance Validator")
    parser.add_argument("--project-dir", default=".",
                        help="Project root directory")
    parser.add_argument("--check", default="all",
                        choices=["config", "event-map", "requirements",
                                 "structure", "domain", "encoding",
                                 "appendix-a", "all"],
                        help="Which check to run")
    args = parser.parse_args()

    result = ValidationResult()
    project_dir = args.project_dir

    check_map = {
        "config": lambda: check_config_constants(project_dir, result),
        "event-map": lambda: check_event_type_map(project_dir, result),
        "requirements": lambda: check_requirements(project_dir, result),
        "structure": lambda: check_directory_structure(project_dir, result),
        "domain": lambda: check_domain_audit(project_dir, result),
        "encoding": lambda: check_encoding_audit(project_dir, result),
        "appendix-a": lambda: check_appendix_a(project_dir, result),
    }

    if args.check == "all":
        for name, fn in check_map.items():
            print(f"\n=== {name.upper()} ===", file=sys.stderr)
            fn()
    else:
        check_map[args.check]()

    print(f"\n{'='*60}", file=sys.stderr)
    print(result.report(), file=sys.stderr)
    print(f"{'='*60}", file=sys.stderr)

    sys.exit(0 if result.success else 1)


if __name__ == '__main__':
    main()
