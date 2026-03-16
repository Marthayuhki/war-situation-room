# Implementation Design Document — WarTimeline Monitoring System

> **Author**: @code-architect
> **Date**: 2026-03-16
> **Source**: PRD v1.0.0 + spec-checklist.md + naver-html-guide.md
> **Purpose**: Sole blueprint for 4 parallel code implementers. Every detail specified — no guessing allowed.

---

## Table of Contents

1. [Cross-Module Data Flow](#1-cross-module-data-flow)
2. [Implementation Order](#2-implementation-order)
3. [Module 1: config.py](#3-module-1-configpy)
4. [Module 2: storage/result_manager.py](#4-module-2-storageresult_managerpy)
5. [Module 3: crawler/naver_news.py](#5-module-3-crawlernaver_newspy)
6. [Module 4: analyzer/war_start.py](#6-module-4-analyzerwar_startpy)
7. [Module 5: analyzer/timeline_builder.py](#7-module-5-analyzertimeline_builderpy)
8. [Module 6: main.py](#8-module-6-mainpy)
9. [/war-room Slash Command](#9-war-room-slash-command)
10. [Error Handling Matrix](#10-error-handling-matrix)
11. [Project Infrastructure](#11-project-infrastructure)

---

## 1. Cross-Module Data Flow

### 1.1 End-to-End Pipeline Diagram

```
┌───────────┐     ┌──────────────────┐     ┌───────────────────┐     ┌─────────────────────┐     ┌──────────────────┐     ┌──────────────┐
│ CLI Input │────>│  check_existing  │────>│      crawl()      │────>│  infer_war_start()  │────>│ build_timeline() │────>│ save_result()│
│ (country1,│     │  (c1, c2) ->bool │     │  (c1, c2)         │     │  (raw_articles)     │     │ (raw_articles,   │     │ (c1, c2,     │
│  country2,│     │                  │     │  -> list[dict]     │     │  -> dict            │     │  inferred_date,  │     │  data)       │
│  --refresh│     │  If exists &     │     │                   │     │  {inferred_date,    │     │  c1, c2)         │     │  -> None     │
│  )        │     │  no refresh:     │     │  3 sequential     │     │   confidence,       │     │  -> list[dict]   │     │              │
│           │     │  load_existing() │     │  queries          │     │   basis_articles}   │     │                  │     │  4 files     │
│           │     │  -> dict         │     │  URL dedup        │     │                     │     │  17 keywords     │     │  atomically  │
└───────────┘     └──────────────────┘     └───────────────────┘     └─────────────────────┘     └──────────────────┘     └──────┬───────┘
                                                                                                                                 │
                                                                                                                                 v
                                                                                                                          ┌──────────────┐
                                                                                                                          │  Report Gen  │
                                                                                                                          │  -> console  │
                                                                                                                          │  output      │
                                                                                                                          └──────────────┘
```

### 1.2 Data Types Flowing Between Modules

```
CLI args (str, str, bool)
       │
       v
check_existing(c1, c2) ─────────────── bool
load_existing(c1, c2) ──────────────── dict { metadata, raw_articles, timeline, report }
       │
       v
crawl(c1, c2) ──────────────────────── list[dict]   (article dicts, 5 fields each)
       │
       v
infer_war_start(raw_articles) ──────── dict { inferred_date: str|None, confidence: int, basis_articles: list }
       │
       v
build_timeline(raw_articles,
               inferred_date,
               c1, c2) ────────────── list[dict]   (event dicts, 8 fields each)
       │
       v
save_result(c1, c2, data) ─────────── None          (side effect: writes 4 files)
       │
       v
generate_report(c1, c2,
                metadata, timeline,
                war_start_result) ──── str           (markdown report content)
```

### 1.3 Article Dict Schema (output of crawl, input to analyzers)

```python
{
    "title": str,          # article title
    "press": str,          # publisher name (e.g., "한국일보")
    "published_at": str,   # "YYYY-MM-DD HH:MM" or relative time converted to absolute
    "url": str,            # Naver News internal URL only (n.news.naver.com/...)
    "snippet": str         # first 200 chars of body text
}
```

### 1.4 Event Dict Schema (output of build_timeline)

```python
{
    "date": str,           # "YYYY-MM-DD"
    "time": str,           # "HH:MM" or ""
    "actor": str,          # attacking/acting country
    "target": str,         # target country
    "event_type": str,     # one of: "공격", "반격", "방어", "협상", "기타"
    "summary": str,        # max 50 characters
    "source": str,         # publisher name
    "url": str             # article URL
}
```

---

## 2. Implementation Order

Dependencies-first ordering. Each module can be implemented only after its dependencies exist.

```
Phase 1 (no dependencies):
  └── config.py                        ← leaf dependency, imports nothing from project

Phase 2 (depends on config.py):
  ├── storage/result_manager.py        ← imports config
  ├── crawler/naver_news.py            ← imports config
  ├── analyzer/war_start.py            ← imports config
  └── analyzer/timeline_builder.py     ← imports config

Phase 3 (depends on all above):
  └── main.py                          ← imports config + all 4 modules above

Phase 4 (depends on main.py existing):
  └── .claude/commands/war-room.md     ← slash command invoking main.py
```

**Parallel implementation is possible** for all Phase 2 modules since they share only `config.py` as a dependency and do NOT import from each other.

---

## 3. Module 1: config.py

**File**: `war_situation_room/config.py`
**Dependencies**: NONE (this is the root dependency)
**Imported by**: ALL other modules

### 3.1 Complete Source Specification

```python
"""
Central configuration for the WarTimeline Monitoring System.
All constants are defined here. No other module defines shared constants.
This module has NO imports from other project modules.
"""

# ─── Search Scope ───
SEARCH_DAYS: int = 30  # how many days back from today to search

# ─── Paths ───
OUTPUT_DIR: str = "output"  # root directory for result storage

# ─── Crawling: Allowed Domains ───
ALLOWED_DOMAINS: list[str] = [
    "search.naver.com",
    "news.naver.com",
]

# ─── Crawling: Request Timing ───
REQUEST_DELAY_MIN: float = 1.0   # seconds
REQUEST_DELAY_MAX: float = 2.5   # seconds
REQUEST_TIMEOUT: int = 10        # seconds

# ─── Crawling: HTTP Headers ───
HTTP_HEADERS: dict[str, str] = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://search.naver.com",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

# ─── Query Templates ───
QUERY_TEMPLATES: list[str] = [
    "{c1} {c2} 전쟁",
    "{c1} {c2} 공격",
    "{c1} {c2} 교전",
]

# ─── Analysis: War Start Keywords ───
WAR_START_KEYWORDS: list[str] = [
    "전쟁 시작",
    "교전 시작",
    "침공",
    "선전포고",
    "전면전",
]

# ─── Analysis: Event Keywords (17 total) ───
EVENT_KEYWORDS: list[str] = [
    "폭격", "미사일", "드론", "공습", "포격", "침투", "격추",
    "교전", "사상자", "사망", "피해", "반격", "보복", "진격",
    "후퇴", "점령", "탈환",
]

# ─── Analysis: Event Types (5 total) ───
EVENT_TYPES: list[str] = [
    "공격",
    "반격",
    "방어",
    "협상",
    "기타",
]

# ─── Analysis: Keyword → Event Type Mapping ───
EVENT_TYPE_KEYWORD_MAP: dict[str, str] = {
    # 공격 (Attack) — 8 keywords
    "폭격": "공격",
    "미사일": "공격",
    "드론": "공격",
    "공습": "공격",
    "포격": "공격",
    "침투": "공격",
    "진격": "공격",
    "점령": "공격",
    # 반격 (Counterattack) — 3 keywords
    "반격": "반격",
    "보복": "반격",
    "탈환": "반격",
    # 방어 (Defense) — 1 keyword
    "격추": "방어",
    # 협상 (Negotiation) — 0 keywords (reserved for future expansion)
    # 기타 (Other) — 5 keywords
    "교전": "기타",
    "사상자": "기타",
    "사망": "기타",
    "피해": "기타",
    "후퇴": "기타",
}

# ─── Analysis: Event Type Priority (for multi-keyword resolution) ───
# When an article matches keywords from multiple event types,
# assign the SINGLE type with highest priority (index 0 = highest).
EVENT_TYPE_PRIORITY: list[str] = [
    "공격",    # highest priority
    "반격",
    "방어",
    "기타",    # lowest priority
    # "협상" omitted — has no keywords, so never conflicts
]

# ─── Snippet ───
SNIPPET_MAX_LENGTH: int = 200  # max characters for article snippet
```

### 3.2 Design Notes

- **12 named constants** plus 2 derived structures (`EVENT_TYPE_KEYWORD_MAP`, `EVENT_TYPE_PRIORITY`) = 14 total symbols exported.
- `EVENT_TYPE_KEYWORD_MAP` is a reverse lookup: given a keyword, get its event type. This is the primary lookup structure used by `timeline_builder.py`.
- `EVENT_TYPE_PRIORITY` defines resolution order when an article matches keywords from multiple types. Lower index = higher priority.
- All values are exact copies from the PRD/spec-checklist. No approximation.
- This module MUST NOT import from any other project module.

---

## 4. Module 2: storage/result_manager.py

**File**: `war_situation_room/storage/result_manager.py`
**Dependencies**: `config` (for `OUTPUT_DIR`)
**Imported by**: `main.py`

### 4.1 Imports

```python
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from war_situation_room.config import OUTPUT_DIR
```

### 4.2 Internal Helper: `_get_output_dir`

```python
def _get_output_dir(c1: str, c2: str) -> Path:
    """
    Construct the output directory path for a country pair.

    Args:
        c1: First country name
        c2: Second country name

    Returns:
        Path object: output/{c1}_vs_{c2}/
    """
    return Path(OUTPUT_DIR) / f"{c1}_vs_{c2}"
```

### 4.3 Function 1: `check_existing`

```python
def check_existing(c1: str, c2: str) -> bool:
    """
    Check if valid prior results exist for a country pair.

    Algorithm:
        1. Construct path: output/{c1}_vs_{c2}/
        2. Check if directory exists
        3. Check if metadata.json exists within that directory
        4. Attempt to parse metadata.json as valid JSON
        5. Verify metadata.json contains required keys:
           'last_run', 'inferred_war_start_date', 'total_articles_collected',
           'queries_used', 'date_range'
        6. Return True only if ALL checks pass

    Args:
        c1: First country name
        c2: Second country name

    Returns:
        bool: True if valid results exist, False otherwise
    """
    # PSEUDO-CODE:
    dir_path = _get_output_dir(c1, c2)

    # Step 1: Directory existence
    if not dir_path.is_dir():
        return False

    # Step 2: metadata.json existence
    metadata_path = dir_path / "metadata.json"
    if not metadata_path.is_file():
        return False

    # Step 3: Valid JSON parse
    try:
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
    except (json.JSONDecodeError, OSError):
        return False

    # Step 4: Required keys present
    required_keys = {"last_run", "inferred_war_start_date",
                     "total_articles_collected", "queries_used", "date_range"}
    if not required_keys.issubset(metadata.keys()):
        return False

    return True
```

### 4.4 Function 2: `load_existing`

```python
def load_existing(c1: str, c2: str) -> dict:
    """
    Load all existing results for a country pair.

    Algorithm:
        1. Construct directory path
        2. Read metadata.json -> parse JSON
        3. Read raw_articles.json -> parse JSON
        4. Read timeline.json -> parse JSON
        5. Read report.md -> read as plain text
        6. Return dict with all 4 components

    Args:
        c1: First country name
        c2: Second country name

    Returns:
        dict with keys:
            "metadata": dict (parsed metadata.json)
            "raw_articles": list[dict] (parsed raw_articles.json)
            "timeline": list[dict] (parsed timeline.json)
            "report": str (raw text of report.md)

    Raises:
        FileNotFoundError: if any required file is missing
        json.JSONDecodeError: if any JSON file is malformed
    """
    # PSEUDO-CODE:
    dir_path = _get_output_dir(c1, c2)

    result = {}

    # Load JSON files
    for key, filename in [("metadata", "metadata.json"),
                          ("raw_articles", "raw_articles.json"),
                          ("timeline", "timeline.json")]:
        file_path = dir_path / filename
        with open(file_path, "r", encoding="utf-8") as f:
            result[key] = json.load(f)

    # Load report.md as plain text
    report_path = dir_path / "report.md"
    with open(report_path, "r", encoding="utf-8") as f:
        result["report"] = f.read()

    return result
```

### 4.5 Function 3: `save_result`

```python
def save_result(c1: str, c2: str, data: dict) -> None:
    """
    Save all 4 result files atomically. No partial failures allowed.

    Atomic 4-File Write Strategy:
        1. Create a temporary directory (same filesystem as output)
        2. Write all 4 files into the temp directory
        3. If target directory exists, rename it to a backup name
        4. Rename temp directory to the target directory name
        5. Delete the backup directory
        6. If ANY step fails after backup rename, restore backup

    Args:
        c1: First country name
        c2: Second country name
        data: dict with keys:
            "metadata": dict   -> written as metadata.json
            "raw_articles": list[dict] -> written as raw_articles.json
            "timeline": list[dict] -> written as timeline.json
            "report": str -> written as report.md

    Raises:
        OSError: with Korean message "결과 저장 실패 — 디스크 공간/권한 확인"
    """
    # PSEUDO-CODE:
    target_dir = _get_output_dir(c1, c2)
    parent_dir = target_dir.parent

    # Ensure parent directory exists
    parent_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Create temp directory in same parent (same filesystem for atomic rename)
    temp_dir = Path(tempfile.mkdtemp(dir=parent_dir, prefix=f".tmp_{c1}_vs_{c2}_"))
    backup_dir = None

    try:
        # Step 2: Write all 4 files into temp directory
        # --- metadata.json ---
        with open(temp_dir / "metadata.json", "w", encoding="utf-8") as f:
            json.dump(data["metadata"], f, ensure_ascii=False, indent=2)

        # --- raw_articles.json ---
        with open(temp_dir / "raw_articles.json", "w", encoding="utf-8") as f:
            json.dump(data["raw_articles"], f, ensure_ascii=False, indent=2)

        # --- timeline.json ---
        with open(temp_dir / "timeline.json", "w", encoding="utf-8") as f:
            json.dump(data["timeline"], f, ensure_ascii=False, indent=2)

        # --- report.md ---
        with open(temp_dir / "report.md", "w", encoding="utf-8") as f:
            f.write(data["report"])

        # Step 3: If target directory exists, rename to backup
        if target_dir.exists():
            backup_dir = target_dir.with_name(f".backup_{c1}_vs_{c2}_{int(datetime.now().timestamp())}")
            target_dir.rename(backup_dir)

        # Step 4: Rename temp to target (atomic on same filesystem)
        temp_dir.rename(target_dir)

        # Step 5: Delete backup if exists
        if backup_dir and backup_dir.exists():
            shutil.rmtree(backup_dir)

    except Exception as e:
        # ROLLBACK: Restore backup if it exists
        if backup_dir and backup_dir.exists() and not target_dir.exists():
            backup_dir.rename(target_dir)

        # Clean up temp dir if it still exists
        if temp_dir.exists():
            shutil.rmtree(temp_dir)

        raise OSError("결과 저장 실패 — 디스크 공간/권한 확인") from e
```

### 4.6 `__init__.py` for storage package

```python
# war_situation_room/storage/__init__.py
```

Empty file. No imports needed.

---

## 5. Module 3: crawler/naver_news.py

**File**: `war_situation_room/crawler/naver_news.py`
**Dependencies**: `config` (for all crawling constants), `requests`, `beautifulsoup4`
**Imported by**: `main.py`

### 5.1 Imports

```python
import random
import re
import time
from datetime import datetime, timedelta
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup

from war_situation_room.config import (
    ALLOWED_DOMAINS,
    HTTP_HEADERS,
    QUERY_TEMPLATES,
    REQUEST_DELAY_MAX,
    REQUEST_DELAY_MIN,
    REQUEST_TIMEOUT,
    SEARCH_DAYS,
    SNIPPET_MAX_LENGTH,
)
```

### 5.2 Function: `validate_url`

```python
def validate_url(url: str) -> bool:
    """
    Validate that a URL's domain is in the ALLOWED_DOMAINS whitelist.

    CRITICAL SAFETY FUNCTION — called before every requests.get().

    Algorithm:
        1. Parse url using urllib.parse.urlparse
        2. Extract hostname from parsed result
        3. Check if hostname is in ALLOWED_DOMAINS
        4. If not: log error to stderr, return False
        5. If yes: return True

    Args:
        url: The URL to validate

    Returns:
        bool: True if domain is allowed, False if blocked

    Example:
        validate_url("https://search.naver.com/search.naver?query=test")  -> True
        validate_url("https://www.google.com/search?q=test")              -> False
    """
    # PSEUDO-CODE:
    parsed = urlparse(url)
    hostname = parsed.hostname

    if hostname is None:
        print(f"[수집] 오류: URL에서 도메인 추출 실패 — {url}")
        return False

    # Check against whitelist. Handle potential subdomain matching:
    # "n.news.naver.com" should match "news.naver.com"
    # Strategy: check if hostname equals or ends with ".{domain}" for each allowed domain
    for allowed_domain in ALLOWED_DOMAINS:
        if hostname == allowed_domain or hostname.endswith(f".{allowed_domain}"):
            return True

    print(f"[수집] 오류: 허용되지 않은 도메인 — {hostname} (URL: {url})")
    return False
```

**DESIGN NOTE on subdomain matching**: The URL `https://n.news.naver.com/...` has hostname `n.news.naver.com`. The allowed domain is `news.naver.com`. We need `n.news.naver.com` to pass because it is a subdomain of `news.naver.com`. The `endswith(".news.naver.com")` check handles this. Similarly, `search.naver.com` matches exactly.

### 5.3 Function: `_build_search_url`

```python
def _build_search_url(query: str, start_date: str, end_date: str) -> str:
    """
    Build a Naver News search URL.

    Args:
        query: Search query string (Korean text, will be URL-encoded)
        start_date: Start date in 'YYYY.MM.DD' format (e.g., '2026.02.14')
        end_date: End date in 'YYYY.MM.DD' format (e.g., '2026.03.16')

    Returns:
        str: Complete search URL

    URL template:
        https://search.naver.com/search.naver?where=news&query={query}&sort=1&ds={start}&de={end}

    Parameters:
        where=news  : news search type
        query       : URL-encoded search query
        sort=1      : sort by newest first
        ds          : date start (YYYY.MM.DD)
        de          : date end (YYYY.MM.DD)
    """
    # PSEUDO-CODE:
    encoded_query = quote(query)
    url = (
        f"https://search.naver.com/search.naver"
        f"?where=news"
        f"&query={encoded_query}"
        f"&sort=1"
        f"&ds={start_date}"
        f"&de={end_date}"
    )
    return url
```

### 5.4 Function: `_parse_naver_date`

```python
def _parse_naver_date(text: str, reference_time: datetime | None = None) -> str:
    """
    Parse Naver's date/time text into a standardized string.

    Handles two formats:
        1. Relative: "N분 전", "N시간 전", "N일 전"
        2. Absolute: "YYYY.MM.DD." (trailing dot)

    Args:
        text: Raw date/time text from Naver search results
        reference_time: Reference datetime for relative calculations.
                       Defaults to datetime.now() if None.

    Returns:
        str: Date string in 'YYYY-MM-DD HH:MM' format.
             Returns 'YYYY-MM-DD 00:00' for absolute dates (time unknown).
             Returns empty string if parsing fails.
    """
    # PSEUDO-CODE:
    if reference_time is None:
        reference_time = datetime.now()

    text = text.strip()

    # Pattern 1: "N분 전"
    m = re.match(r'(\d+)분\s*전', text)
    if m:
        dt = reference_time - timedelta(minutes=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 2: "N시간 전"
    m = re.match(r'(\d+)시간\s*전', text)
    if m:
        dt = reference_time - timedelta(hours=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 3: "N일 전"
    m = re.match(r'(\d+)일\s*전', text)
    if m:
        dt = reference_time - timedelta(days=int(m.group(1)))
        return dt.strftime('%Y-%m-%d %H:%M')

    # Pattern 4: "YYYY.MM.DD." (trailing dot optional)
    m = re.match(r'(\d{4})\.(\d{2})\.(\d{2})\.?', text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)} 00:00"

    # Unparseable
    return ""
```

### 5.5 Function: `_parse_search_results`

```python
def _parse_search_results(html: str) -> list[dict]:
    """
    Parse Naver News search result HTML into a list of article dicts.

    Uses stable CSS selectors based on data-heatmap-target attributes
    (from naver-html-guide.md Section 2 "Recommended Stable Selectors").

    Algorithm:
        1. Parse HTML with BeautifulSoup(html, "html.parser")
        2. Find all title links: soup.select('a[data-heatmap-target=".tit"]')
        3. For each title link, navigate UP to the article container block
        4. Within each article block, extract:
           a. title  — text of a[data-heatmap-target=".tit"] > span
           b. press  — text of a[data-heatmap-target=".prof"] > span (innermost)
           c. published_at — date text from profile-info-subtext divs
           d. url    — href of a[data-heatmap-target=".nav"] (Naver News link)
           e. snippet — text of a[data-heatmap-target=".body"] > span, truncated to 200 chars
        5. CRITICAL: Only include articles that have a Naver News URL (step 4d).
           Articles without a[data-heatmap-target=".nav"] are external-only and MUST be skipped.
        6. Return list of article dicts

    Args:
        html: Raw HTML string of the search results page

    Returns:
        list[dict]: List of article dicts, each with 5 fields:
            title (str), press (str), published_at (str), url (str), snippet (str)

    Raises:
        No exceptions raised — returns empty list on parse failure.
    """
    # PSEUDO-CODE:
    soup = BeautifulSoup(html, "html.parser")
    articles = []

    # Find all title links (most stable selector)
    title_links = soup.select('a[data-heatmap-target=".tit"]')

    for title_link in title_links:
        try:
            # --- Navigate to article container ---
            # Go up to the article block (the outermost vertical-layout
            # with class n8_DDlCjHxLYRO50CY50 — but that's a hash class)
            # Use fallback: find parent that is a direct child of fds-news-item-list-tab
            article_block = title_link.find_parent(
                "div",
                class_=lambda c: c and "n8_DDlCjHxLYRO50CY50" in c
            )
            if not article_block:
                # Fallback: navigate up through sds-comps-vertical-layout
                article_block = title_link.find_parent(
                    "div",
                    class_=lambda c: c and "sds-comps-full-layout" in c
                                     and "sds-comps-vertical-layout" in c
                )
            if not article_block:
                continue

            # --- Extract Naver News URL (MUST exist) ---
            nav_link = article_block.select_one('a[data-heatmap-target=".nav"]')
            if not nav_link:
                # No Naver News link → skip this article (only store news.naver.com URLs)
                continue
            naver_url = nav_link.get("href", "")

            # Validate that the URL is actually a news.naver.com URL
            parsed_url = urlparse(naver_url)
            if not parsed_url.hostname or not (
                parsed_url.hostname == "news.naver.com" or
                parsed_url.hostname.endswith(".news.naver.com")
            ):
                continue

            # --- Extract title ---
            title_span = title_link.select_one("span")
            title = title_span.get_text(strip=True) if title_span else title_link.get_text(strip=True)

            # --- Extract press name ---
            # Find the press link within the profile section
            # The press link has data-heatmap-target=".prof" and is inside
            # sds-comps-profile-info-title (not the thumbnail one)
            prof_links = article_block.select('a[data-heatmap-target=".prof"]')
            press = ""
            for prof_link in prof_links:
                # Get the innermost span text that is the press name
                inner_span = prof_link.select_one("span")
                if inner_span:
                    candidate = inner_span.get_text(strip=True)
                    if candidate:
                        press = candidate
                        break

            # --- Extract date/time ---
            # Date is in .sds-comps-profile-info-subtext elements,
            # excluding "네이버뉴스" text and newspaper section info (e.g., "31면 1단")
            published_at = ""
            subtext_elements = article_block.select(".sds-comps-profile-info-subtext")
            for subtext_el in subtext_elements:
                text = subtext_el.get_text(strip=True)
                # Skip "네이버뉴스" link text
                if text == "네이버뉴스":
                    continue
                # Check if this is a time/date string (not newspaper section info)
                if (re.match(r'(\d+)(분|시간|일)\s*전', text) or
                    re.match(r'\d{4}\.\d{2}\.\d{2}', text)):
                    published_at = _parse_naver_date(text)
                    break

            # --- Extract snippet ---
            body_link = article_block.select_one('a[data-heatmap-target=".body"]')
            snippet = ""
            if body_link:
                # .get_text() handles <mark> tags automatically (strips HTML, keeps text)
                snippet = body_link.get_text(strip=True)
                # Truncate to SNIPPET_MAX_LENGTH
                if len(snippet) > SNIPPET_MAX_LENGTH:
                    snippet = snippet[:SNIPPET_MAX_LENGTH]

            # --- Build article dict ---
            article = {
                "title": title,
                "press": press,
                "published_at": published_at,
                "url": naver_url,
                "snippet": snippet,
            }
            articles.append(article)

        except Exception:
            # Silently skip articles that fail to parse
            continue

    return articles
```

### 5.6 Function: `crawl`

```python
def crawl(country1: str, country2: str) -> list[dict]:
    """
    Crawl Naver News for articles about a conflict between two countries.

    Algorithm:
        1. Calculate date range: today - SEARCH_DAYS to today
        2. Format dates as YYYY.MM.DD
        3. For each of 3 QUERY_TEMPLATES:
           a. Format query with c1=country1, c2=country2
           b. Build search URL using _build_search_url()
           c. validate_url() — MANDATORY before requests.get()
           d. If validation fails: log error, skip this query
           e. Send GET request with HTTP_HEADERS, timeout=REQUEST_TIMEOUT
           f. If response.status_code != 200: log skip message, continue
           g. Parse response with _parse_search_results()
           h. If parse returns empty and response was 200: log parse failure
           i. Append results to collection
           j. Log: "[수집] 쿼리 {n}/3: '{query}' — {count}건 수집"
           k. Sleep random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
        4. URL-based deduplication:
           a. Use dict with URL as key → natural dedup
           b. When duplicate URL found, keep the first occurrence
        5. Log: "[정제] 중복 제거 후 총 {count}건"
        6. Return list of unique article dicts

    Args:
        country1: First country name (e.g., "이스라엘")
        country2: Second country name (e.g., "이란")

    Returns:
        list[dict]: Deduplicated list of article dicts (5 fields each).
                    Returns empty list if all queries fail.

    Error handling:
        - Network failure (requests.RequestException): log Korean error,
          skip that query, continue to next
        - HTML parse failure (empty result from 200 response): log warning
        - Non-200 HTTP status: skip without retry
    """
    # PSEUDO-CODE:
    today = datetime.now()
    start_date_dt = today - timedelta(days=SEARCH_DAYS)
    start_date = start_date_dt.strftime("%Y.%m.%d")
    end_date = today.strftime("%Y.%m.%d")

    all_articles_by_url = {}  # dict keyed by URL for natural dedup
    queries_used = []

    for i, template in enumerate(QUERY_TEMPLATES, start=1):
        query = template.format(c1=country1, c2=country2)
        queries_used.append(query)

        # Build URL
        search_url = _build_search_url(query, start_date, end_date)

        # CRITICAL: Domain validation BEFORE request
        if not validate_url(search_url):
            print(f"쿼리 '{query}' 수집 실패 — 건너뜀")
            continue

        # Send HTTP request
        try:
            response = requests.get(
                search_url,
                headers=HTTP_HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
        except requests.RequestException as e:
            print(f"쿼리 '{query}' 수집 실패 — 건너뜀")
            # Sleep even on failure to maintain rate limiting
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            continue

        # Check HTTP status
        if response.status_code != 200:
            print(f"쿼리 '{query}' 수집 실패 — 건너뜀")
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            continue

        # Parse HTML
        try:
            parsed_articles = _parse_search_results(response.text)
        except Exception:
            print("페이지 파싱 실패 — 네이버 구조 변경 가능성")
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
            continue

        if not parsed_articles and response.status_code == 200:
            # Got a 200 but parsed zero articles — possible structure change
            print("페이지 파싱 실패 — 네이버 구조 변경 가능성")

        # Add to collection (URL-based dedup via dict key)
        for article in parsed_articles:
            url = article["url"]
            if url not in all_articles_by_url:
                all_articles_by_url[url] = article

        count = len(parsed_articles)
        print(f"[수집] 쿼리 {i}/3: '{query}' — {count}건 수집")

        # Rate limiting: sleep between requests
        # Skip sleep after the last query
        if i < len(QUERY_TEMPLATES):
            time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))

    # Deduplicated results
    unique_articles = list(all_articles_by_url.values())
    print(f"[정제] 중복 제거 후 총 {len(unique_articles)}건")

    return unique_articles
```

### 5.7 Design Notes for Crawler

1. **validate_url() BEFORE every requests.get()**: This is an absolute safety requirement. No HTTP request may be sent without passing domain validation.

2. **Subdomain handling**: `n.news.naver.com` is a subdomain of `news.naver.com`. The validate_url function checks with `endswith(".news.naver.com")` to cover this.

3. **Naver News URL extraction**: The Naver News URL is in `a[data-heatmap-target=".nav"]`, NOT in the title link. The title link points to the external press site. This is critical — using the title link's href would store external URLs, violating the domain policy.

4. **Stable selectors**: We use `data-heatmap-target` attributes (`.tit`, `.body`, `.prof`, `.nav`) as primary selectors. Hash-based class names (e.g., `n8_DDlCjHxLYRO50CY50`) are used only as fallbacks. See naver-html-guide.md Section 10 "Stable Attributes".

5. **`<mark>` tag handling**: BeautifulSoup's `.get_text()` automatically strips `<mark>` tags and keeps the inner text. No special handling needed.

6. **Date parsing**: Newspaper section info (e.g., "31면 1단") appears in the same `.sds-comps-profile-info-subtext` elements as dates. We filter by regex to identify actual date/time strings vs section info.

7. **Rate limiting**: Sleep occurs between requests, not after the last one. Uses `random.uniform(1.0, 2.5)` as specified.

8. **No pagination**: The PRD does not specify multi-page crawling. We collect only the first page of results (10 articles) per query. This is intentional — 3 queries x 10 articles = up to 30 articles per run, which is sufficient for the 30-day window and avoids excessive load on Naver.

### 5.8 `__init__.py` for crawler package

```python
# war_situation_room/crawler/__init__.py
```

Empty file.

---

## 6. Module 4: analyzer/war_start.py

**File**: `war_situation_room/analyzer/war_start.py`
**Dependencies**: `config` (for `WAR_START_KEYWORDS`)
**Imported by**: `main.py`

### 6.1 Imports

```python
from collections import defaultdict

from war_situation_room.config import WAR_START_KEYWORDS
```

### 6.2 Function: `infer_war_start`

```python
def infer_war_start(raw_articles: list[dict]) -> dict:
    """
    Infer the war start date from collected articles using deterministic
    keyword matching and statistical aggregation.

    THIS IS NOT AI INFERENCE. It is deterministic keyword matching + press count
    aggregation. This design is mandated by P1 (hallucination containment).

    Algorithm:
        Step 1 — Keyword Filtering:
            For each article in raw_articles:
                combined_text = article["title"] + " " + article["snippet"]
                combined_text = combined_text.lower() (normalize)
                For each keyword in WAR_START_KEYWORDS (5 keywords):
                    If keyword is found in combined_text:
                        Add article to matched_articles list
                        Break (one match per article is enough)

        Step 2 — Group by Date:
            For each matched article:
                Extract date portion from article["published_at"]
                    If format is "YYYY-MM-DD HH:MM" -> take "YYYY-MM-DD"
                    If format is "YYYY-MM-DD" -> use as-is
                    If empty or unparseable -> skip this article
                Add article to date_groups[date]

        Step 3 — Count Unique Press per Date:
            For each date in date_groups:
                unique_press = set of article["press"] values for that date
                press_count[date] = len(unique_press)

        Step 4 — Select Inferred Date:
            If press_count is empty (no matches at all):
                Return failure result (see Step 5)
            Find the maximum press count value
            Collect all dates with that maximum count
            Sort those dates ascending (earliest first)
            inferred_date = first date (earliest with max press count)

        Step 5 — Build Result:
            If matched articles exist:
                confidence = press_count[inferred_date]
                basis_articles = collect up to 5 articles from inferred_date
                    Each basis article: {"title": str, "url": str}
                Return {
                    "inferred_date": inferred_date,  # "YYYY-MM-DD"
                    "confidence": confidence,          # int
                    "basis_articles": basis_articles    # list (max 5)
                }
            If NO matched articles:
                Return {
                    "inferred_date": None,
                    "confidence": 0,
                    "basis_articles": []
                }
                Log: "전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"

    Args:
        raw_articles: list[dict] — articles from crawl(), each with 5 fields

    Returns:
        dict with keys:
            inferred_date: str ("YYYY-MM-DD") or None if inference fails
            confidence: int — number of unique publishers on the inferred date
            basis_articles: list[dict] — up to 5 articles, each with "title" and "url"
    """
    # PSEUDO-CODE:

    # Step 1: Keyword filtering
    matched_articles = []
    for article in raw_articles:
        combined_text = (article.get("title", "") + " " + article.get("snippet", "")).lower()
        for keyword in WAR_START_KEYWORDS:
            if keyword in combined_text:
                matched_articles.append(article)
                break  # one match is enough

    # Step 2: Group by date
    date_groups = defaultdict(list)  # date_str -> list of articles
    for article in matched_articles:
        published_at = article.get("published_at", "")
        if not published_at:
            continue
        # Extract date portion: "YYYY-MM-DD HH:MM" -> "YYYY-MM-DD"
        date_str = published_at[:10]  # first 10 chars = "YYYY-MM-DD"
        # Validate format
        if len(date_str) == 10 and date_str[4] == '-' and date_str[7] == '-':
            date_groups[date_str].append(article)

    # Step 3: Count unique press per date
    press_count = {}
    for date_str, articles_on_date in date_groups.items():
        unique_press = set(a.get("press", "") for a in articles_on_date)
        unique_press.discard("")  # remove empty press names
        press_count[date_str] = len(unique_press)

    # Step 4: Select inferred date
    if not press_count:
        # Zero-match case
        print("전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성")
        return {
            "inferred_date": None,
            "confidence": 0,
            "basis_articles": [],
        }

    max_count = max(press_count.values())
    candidates = [d for d, c in press_count.items() if c == max_count]
    candidates.sort()  # ascending date sort
    inferred_date = candidates[0]  # earliest date with max press count

    # Step 5: Build result
    basis_articles_raw = date_groups[inferred_date][:5]  # up to 5
    basis_articles = [
        {"title": a.get("title", ""), "url": a.get("url", "")}
        for a in basis_articles_raw
    ]

    return {
        "inferred_date": inferred_date,
        "confidence": max_count,
        "basis_articles": basis_articles,
    }
```

### 6.3 Design Notes

1. **Case sensitivity**: `WAR_START_KEYWORDS` are Korean strings. Korean does not have case, but we still call `.lower()` on the combined text to handle any mixed-language content safely. The keywords themselves are lowercase by nature.

2. **Date extraction**: We take the first 10 characters of `published_at` which should be `YYYY-MM-DD`. This works for both `"YYYY-MM-DD HH:MM"` and `"YYYY-MM-DD"` formats.

3. **Tie-breaking**: When multiple dates have the same maximum press count, we pick the EARLIEST date (sort ascending, take first). This is specified in PRD section 4.2 step 5.

4. **basis_articles cap**: Maximum 5 articles as specified in PRD section 4.3.

5. **Deterministic nature**: No randomness, no ML, no LLM. Pure keyword matching + counting. This is the P1 hallucination containment design.

### 6.4 `__init__.py` for analyzer package

```python
# war_situation_room/analyzer/__init__.py
```

Empty file.

---

## 7. Module 5: analyzer/timeline_builder.py

**File**: `war_situation_room/analyzer/timeline_builder.py`
**Dependencies**: `config` (for `EVENT_KEYWORDS`, `EVENT_TYPE_KEYWORD_MAP`, `EVENT_TYPE_PRIORITY`, `SNIPPET_MAX_LENGTH`)
**Imported by**: `main.py`

### 7.1 Imports

```python
from collections import defaultdict

from war_situation_room.config import (
    EVENT_KEYWORDS,
    EVENT_TYPE_KEYWORD_MAP,
    EVENT_TYPE_PRIORITY,
)
```

### 7.2 Internal Helper: `_determine_event_type`

```python
def _determine_event_type(text: str) -> str | None:
    """
    Determine the event type of an article based on keyword matching.

    Algorithm:
        1. Search text for ALL 17 EVENT_KEYWORDS
        2. For each found keyword, look up its event type via EVENT_TYPE_KEYWORD_MAP
        3. Collect all matched event types
        4. If no keywords found: return None (article is not an event)
        5. If one event type matched: return it
        6. If multiple event types matched: apply priority rule
           Priority: 공격 > 반격 > 방어 > 기타 (EVENT_TYPE_PRIORITY index)
           Return the type with lowest index (highest priority)

    Args:
        text: Combined title + snippet text to search

    Returns:
        str: One of "공격", "반격", "방어", "기타" (never "협상" — no keywords map to it)
        None: If no event keywords found in text
    """
    # PSEUDO-CODE:
    text_lower = text.lower()
    matched_types = set()

    for keyword in EVENT_KEYWORDS:
        if keyword in text_lower:
            event_type = EVENT_TYPE_KEYWORD_MAP.get(keyword)
            if event_type:
                matched_types.add(event_type)

    if not matched_types:
        return None

    # Apply priority: return the type with the lowest index in EVENT_TYPE_PRIORITY
    for priority_type in EVENT_TYPE_PRIORITY:
        if priority_type in matched_types:
            return priority_type

    # Fallback (should not reach here if EVENT_TYPE_PRIORITY covers all mapped types)
    return matched_types.pop()
```

### 7.3 Internal Helper: `_determine_actor_target`

```python
def _determine_actor_target(title: str, snippet: str, country1: str, country2: str) -> tuple[str, str]:
    """
    Determine which country is the actor (attacker) and which is the target.

    Algorithm:
        1. Combine title + snippet into analysis text
        2. Find positions of country1 and country2 in the text
        3. HEURISTIC: The country mentioned FIRST in the headline is typically
           the actor (subject/agent of the sentence). In Korean news headlines,
           the subject tends to appear before the object.
           - If only country1 found: actor=country1, target=country2
           - If only country2 found: actor=country2, target=country1
           - If both found: actor = whichever appears first in title
           - If neither found: actor=country1, target=country2 (default)

    Args:
        title: Article title
        snippet: Article snippet
        country1: First country name
        country2: Second country name

    Returns:
        tuple[str, str]: (actor, target)
    """
    # PSEUDO-CODE:
    # Search in title first (higher signal for actor determination)
    c1_pos_title = title.find(country1)
    c2_pos_title = title.find(country2)

    # Both found in title — use position
    if c1_pos_title >= 0 and c2_pos_title >= 0:
        if c1_pos_title < c2_pos_title:
            return (country1, country2)
        else:
            return (country2, country1)

    # Only one found in title
    if c1_pos_title >= 0:
        return (country1, country2)
    if c2_pos_title >= 0:
        return (country2, country1)

    # Neither found in title — try snippet
    c1_pos_snip = snippet.find(country1)
    c2_pos_snip = snippet.find(country2)

    if c1_pos_snip >= 0 and c2_pos_snip >= 0:
        if c1_pos_snip < c2_pos_snip:
            return (country1, country2)
        else:
            return (country2, country1)

    if c1_pos_snip >= 0:
        return (country1, country2)
    if c2_pos_snip >= 0:
        return (country2, country1)

    # Neither found anywhere — default
    return (country1, country2)
```

### 7.4 Function: `build_timeline`

```python
def build_timeline(
    raw_articles: list[dict],
    inferred_war_start_date: str | None,
    country1: str,
    country2: str,
) -> list[dict]:
    """
    Build a chronological timeline of war events from articles.

    Algorithm:
        Step 1 — Date Filtering:
            If inferred_war_start_date is not None:
                Filter raw_articles to include ONLY articles with published_at
                date >= inferred_war_start_date (ON or AFTER)
            If inferred_war_start_date is None:
                Use ALL articles (no date filter)

        Step 2 — Event Keyword Matching:
            For each filtered article:
                combined_text = title + " " + snippet
                event_type = _determine_event_type(combined_text)
                If event_type is None: skip article (not an event)
                If event_type found: create event dict

        Step 3 — Event Dict Construction (8 fields):
            For each matched article:
                date = article["published_at"][:10]  ("YYYY-MM-DD")
                time = article["published_at"][11:16] if len >= 16 else ""  ("HH:MM")
                actor, target = _determine_actor_target(title, snippet, c1, c2)
                event_type = from Step 2
                summary = title[:50]  (truncate to 50 chars)
                source = article["press"]
                url = article["url"]

        Step 4 — Same-Date Deduplication:
            Group events by (date, event_type)
            Within each group, if multiple events exist:
                Count articles per press in the full raw_articles
                Keep the event whose source (press) has the highest article count
                Rationale: prioritize press with more coverage (more authoritative)

        Step 5 — Sorting:
            Sort all events by date ASCENDING (oldest first)

        Step 6 — Logging:
            Print: "[분석] 이벤트 기사 추출: {total_matched}건"
            Print: "[분석] 타임라인 구성: {final_count}개 이벤트"

    Args:
        raw_articles: list[dict] — all crawled articles
        inferred_war_start_date: str ("YYYY-MM-DD") or None
        country1: First country name
        country2: Second country name

    Returns:
        list[dict]: Timeline events sorted by date ascending.
            Each event dict has 8 fields:
                date, time, actor, target, event_type, summary, source, url
    """
    # PSEUDO-CODE:

    # Step 1: Date filtering
    if inferred_war_start_date is not None:
        filtered_articles = []
        for article in raw_articles:
            published_at = article.get("published_at", "")
            article_date = published_at[:10]
            # Compare date strings lexicographically (YYYY-MM-DD format allows this)
            if article_date >= inferred_war_start_date:
                filtered_articles.append(article)
    else:
        filtered_articles = list(raw_articles)  # use all

    # Step 2 & 3: Event keyword matching + event dict construction
    events = []
    for article in filtered_articles:
        title = article.get("title", "")
        snippet = article.get("snippet", "")
        combined_text = title + " " + snippet

        event_type = _determine_event_type(combined_text)
        if event_type is None:
            continue  # not an event article

        published_at = article.get("published_at", "")
        date_str = published_at[:10] if len(published_at) >= 10 else ""
        time_str = published_at[11:16] if len(published_at) >= 16 else ""

        actor, target = _determine_actor_target(title, snippet, country1, country2)

        summary = title[:50]

        event = {
            "date": date_str,
            "time": time_str,
            "actor": actor,
            "target": target,
            "event_type": event_type,
            "summary": summary,
            "source": article.get("press", ""),
            "url": article.get("url", ""),
        }
        events.append(event)

    total_matched = len(events)
    print(f"[분석] 이벤트 기사 추출: {total_matched}건")

    # Step 4: Same-date deduplication
    # Count total articles per press in the full raw_articles (for priority ranking)
    press_article_count = defaultdict(int)
    for article in raw_articles:
        press_name = article.get("press", "")
        if press_name:
            press_article_count[press_name] += 1

    # Group events by (date, event_type)
    event_groups = defaultdict(list)
    for event in events:
        key = (event["date"], event["event_type"])
        event_groups[key].append(event)

    deduplicated_events = []
    for key, group in event_groups.items():
        if len(group) == 1:
            deduplicated_events.append(group[0])
        else:
            # Keep the one with the highest press article count
            best = max(group, key=lambda e: press_article_count.get(e["source"], 0))
            deduplicated_events.append(best)

    # Step 5: Sort by date ascending
    deduplicated_events.sort(key=lambda e: e["date"])

    print(f"[분석] 타임라인 구성: {len(deduplicated_events)}개 이벤트")

    return deduplicated_events
```

### 7.5 Design Notes

1. **Date comparison**: Since dates are in `YYYY-MM-DD` format, lexicographic comparison (`>=`) is equivalent to chronological comparison. No date parsing needed.

2. **Same-date dedup key**: We group by `(date, event_type)` — same date AND same event type. This means a date can have multiple events of different types (e.g., one "공격" and one "반격" on the same day).

3. **Press priority for dedup**: When duplicates exist, we keep the event from the publisher with the highest overall article count in the entire `raw_articles` corpus. This prioritizes major outlets over smaller ones.

4. **Actor/target heuristic**: Uses position-based heuristic in the title. In Korean news headlines, the subject (actor) typically precedes the object (target). This is imperfect but deterministic and consistent.

5. **Summary truncation**: Title truncated to 50 characters. No ellipsis added — implementers may add "..." if the title exceeds 50 chars, but the PRD only specifies "max 50 characters".

6. **country1/country2 parameters**: Added to function signature (not in original PRD function signature) because actor/target determination requires knowing which countries are involved. The PRD section 5.3 event schema requires "actor" and "target" fields, which necessitate the country names.

---

## 8. Module 6: main.py

**File**: `war_situation_room/main.py`
**Dependencies**: ALL other modules
**Imported by**: None (entry point)

### 8.1 Imports

```python
import argparse
import sys
from datetime import datetime, timedelta

from war_situation_room.config import (
    OUTPUT_DIR,
    QUERY_TEMPLATES,
    SEARCH_DAYS,
)
from war_situation_room.crawler.naver_news import crawl
from war_situation_room.analyzer.war_start import infer_war_start
from war_situation_room.analyzer.timeline_builder import build_timeline
from war_situation_room.storage.result_manager import (
    check_existing,
    load_existing,
    save_result,
)
```

### 8.2 Function: `parse_args`

```python
def parse_args() -> argparse.Namespace:
    """
    Parse CLI arguments.

    Supported arguments:
        --country1: First country name (optional — triggers interactive mode if absent)
        --country2: Second country name (optional — triggers interactive mode if absent)
        --refresh: Force re-collection, ignoring existing results (flag, no value)

    Returns:
        argparse.Namespace with attributes: country1, country2, refresh
    """
    parser = argparse.ArgumentParser(
        description="전쟁상황실 — 두 국가 간 무력 충돌 분석 시스템"
    )
    parser.add_argument("--country1", type=str, default=None, help="첫 번째 국가명")
    parser.add_argument("--country2", type=str, default=None, help="두 번째 국가명")
    parser.add_argument("--refresh", action="store_true", help="기존 결과 무시하고 재수집")

    return parser.parse_args()
```

### 8.3 Function: `get_countries_interactive`

```python
def get_countries_interactive() -> tuple[str, str]:
    """
    Get country names via interactive prompts.

    Algorithm:
        1. Print prompt: "첫 번째 국가를 입력하세요: "
        2. Read input -> country1
        3. Print prompt: "두 번째 국가를 입력하세요: "
        4. Read input -> country2
        5. Validate both are non-empty
        6. Return (country1, country2)

    Returns:
        tuple[str, str]: (country1, country2)
    """
    country1 = input("첫 번째 국가를 입력하세요: ").strip()
    country2 = input("두 번째 국가를 입력하세요: ").strip()

    if not country1 or not country2:
        print("오류: 두 국가명을 모두 입력해야 합니다.")
        sys.exit(1)

    return country1, country2
```

### 8.4 Function: `generate_report`

```python
def generate_report(
    country1: str,
    country2: str,
    metadata: dict,
    war_start_result: dict,
    timeline: list[dict],
) -> str:
    """
    Generate the markdown report content.

    Report has exactly 5 sections with exact headings from PRD:

    Section 1 — Header:
        # 전쟁상황실 보고서: {c1} vs {c2}

    Section 2 — Meta:
        ## 개요
        - 생성 일시: {metadata["last_run"]}
        - 수집 기간: {metadata["date_range"]["start"]} ~ {metadata["date_range"]["end"]}
        - 데이터 출처: 네이버 뉴스
        - 총 수집 기사 수: {metadata["total_articles_collected"]}건

    Section 3 — War Start Inference:
        ## 전쟁 시작 시점 추론
        - 추론 날짜: {war_start_result["inferred_date"]} or "추론 불가"
        - 근거 언론사 수: {war_start_result["confidence"]}개
        - 근거 기사 (상위 3개):
          1. {basis_articles[0]["title"]}
          2. {basis_articles[1]["title"]}
          3. {basis_articles[2]["title"]}

    Section 4 — Timeline:
        ## 교전 타임라인
        | 날짜 | 공격주체 | 피격주체 | 이벤트 유형 | 요약 | 출처 |
        |------|---------|---------|------------|------|------|
        | {event["date"]} | {event["actor"]} | {event["target"]} | {event["event_type"]} | {event["summary"]} | [{event["source"]}]({event["url"]}) |
        ...

    Section 5 — Statistics:
        ## 통계
        - 총 이벤트 수: {len(timeline)}개
        - {country1} 주도 공격 수: {count}건
        - {country2} 주도 공격 수: {count}건
        - 이벤트 유형 분포:
          - 공격: {n}건
          - 반격: {n}건
          - 방어: {n}건
          - 협상: {n}건
          - 기타: {n}건

    Args:
        country1, country2: Country names
        metadata: metadata dict
        war_start_result: result from infer_war_start()
        timeline: list of event dicts from build_timeline()

    Returns:
        str: Complete markdown report content
    """
    # PSEUDO-CODE:
    lines = []

    # ─── Section 1: Header ───
    lines.append(f"# 전쟁상황실 보고서: {country1} vs {country2}")
    lines.append("")

    # ─── Section 2: Meta ───
    lines.append("## 개요")
    lines.append("")
    lines.append(f"- **생성 일시**: {metadata['last_run']}")
    date_range = metadata.get("date_range", {})
    lines.append(f"- **수집 기간**: {date_range.get('start', 'N/A')} ~ {date_range.get('end', 'N/A')}")
    lines.append(f"- **데이터 출처**: 네이버 뉴스")
    lines.append(f"- **총 수집 기사 수**: {metadata['total_articles_collected']}건")
    lines.append("")

    # ─── Section 3: War Start Inference ───
    lines.append("## 전쟁 시작 시점 추론")
    lines.append("")
    inferred_date = war_start_result.get("inferred_date")
    confidence = war_start_result.get("confidence", 0)
    basis_articles = war_start_result.get("basis_articles", [])

    if inferred_date:
        lines.append(f"- **추론 날짜**: {inferred_date}")
        lines.append(f"- **근거 언론사 수**: {confidence}개")
        if basis_articles:
            lines.append(f"- **근거 기사 (상위 {min(3, len(basis_articles))}개)**:")
            for i, ba in enumerate(basis_articles[:3], start=1):
                lines.append(f"  {i}. [{ba['title']}]({ba['url']})")
    else:
        lines.append("- **추론 결과**: 전쟁 시작 시점 추론 불가")
        lines.append("- 전체 기사로 타임라인을 구성하였습니다.")
    lines.append("")

    # ─── Section 4: Timeline ───
    lines.append("## 교전 타임라인")
    lines.append("")
    if timeline:
        lines.append("| 날짜 | 공격주체 | 피격주체 | 이벤트 유형 | 요약 | 출처 |")
        lines.append("|------|---------|---------|------------|------|------|")
        for event in timeline:
            source_link = f"[{event['source']}]({event['url']})"
            lines.append(
                f"| {event['date']} | {event['actor']} | {event['target']} "
                f"| {event['event_type']} | {event['summary']} | {source_link} |"
            )
    else:
        lines.append("타임라인 이벤트가 없습니다.")
    lines.append("")

    # ─── Section 5: Statistics ───
    lines.append("## 통계")
    lines.append("")
    lines.append(f"- **총 이벤트 수**: {len(timeline)}개")

    # Count country-led attacks
    c1_attacks = sum(1 for e in timeline if e["actor"] == country1 and e["event_type"] == "공격")
    c2_attacks = sum(1 for e in timeline if e["actor"] == country2 and e["event_type"] == "공격")
    lines.append(f"- **{country1} 주도 공격 수**: {c1_attacks}건")
    lines.append(f"- **{country2} 주도 공격 수**: {c2_attacks}건")

    # Event type distribution
    type_counts = {"공격": 0, "반격": 0, "방어": 0, "협상": 0, "기타": 0}
    for event in timeline:
        et = event.get("event_type", "기타")
        if et in type_counts:
            type_counts[et] += 1

    lines.append("- **이벤트 유형 분포**:")
    for event_type, count in type_counts.items():
        lines.append(f"  - {event_type}: {count}건")
    lines.append("")

    return "\n".join(lines)
```

### 8.5 Function: `main`

```python
def main() -> None:
    """
    Main entry point. Orchestrates the entire pipeline.

    Pipeline Flow:
        1. Parse CLI args or get countries interactively
        2. Check for existing results (unless --refresh)
        3. If exists and no --refresh:
           a. Load existing results
           b. Display summary (last run time, article count)
           c. Ask: "업데이트하시겠습니까? (y/n)"
           d. If "n": exit
           e. If "y": proceed to crawling
        4. Crawl Naver News
        5. Check for zero results -> abort
        6. Infer war start date
        7. Build timeline
        8. Prepare metadata
        9. Generate report
        10. Save all results
        11. Print report to console

    Error Handling (5 cases from PRD 6.2):
        - Network failure: handled inside crawl() — logs "쿼리 '{query}' 수집 실패 — 건너뜀"
        - HTML parse failure: handled inside crawl() — logs "페이지 파싱 실패 — 네이버 구조 변경 가능성"
        - Zero results: checked after crawl() — prints "최근 30일 내 관련 뉴스 없음" and exits
        - War start inference failure: handled inside infer_war_start() — logs message, returns None date
        - Save failure: handled inside save_result() — raises OSError with "결과 저장 실패 — 디스크 공간/권한 확인"
    """
    # PSEUDO-CODE:

    # ─── Step 1: Get country names ───
    args = parse_args()

    if args.country1 and args.country2:
        country1 = args.country1
        country2 = args.country2
    else:
        country1, country2 = get_countries_interactive()

    refresh = args.refresh

    # ─── Step 2: Check existing results ───
    if not refresh and check_existing(country1, country2):
        # Step 2a: Load and display summary
        existing = load_existing(country1, country2)
        metadata = existing["metadata"]
        last_run = metadata.get("last_run", "알 수 없음")
        total = metadata.get("total_articles_collected", 0)

        print(f"\n기존 분석 결과가 있습니다.")
        print(f"  마지막 실행: {last_run}")
        print(f"  수집 기사 수: {total}건")

        # Ask for update
        answer = input("업데이트하시겠습니까? (y/n): ").strip().lower()
        if answer != "y":
            # Display existing report and exit
            print("\n" + existing["report"])
            return
        # If "y", fall through to crawling

    # ─── Step 3: Crawl ───
    raw_articles = crawl(country1, country2)

    # ─── Step 4: Zero results check ───
    if not raw_articles:
        print("최근 30일 내 관련 뉴스 없음")
        sys.exit(0)

    # ─── Step 5: War start inference ───
    war_start_result = infer_war_start(raw_articles)
    inferred_date = war_start_result["inferred_date"]
    confidence = war_start_result["confidence"]

    if inferred_date:
        print(f"[분석] 전쟁 시작 추론: {inferred_date} (근거 언론사 {confidence}개)")

    # ─── Step 6: Build timeline ───
    timeline = build_timeline(raw_articles, inferred_date, country1, country2)

    # ─── Step 7: Prepare metadata ───
    today = datetime.now()
    start_date = today - timedelta(days=SEARCH_DAYS)

    queries_used = [
        t.format(c1=country1, c2=country2) for t in QUERY_TEMPLATES
    ]

    metadata = {
        "last_run": today.strftime("%Y-%m-%dT%H:%M:%S"),
        "inferred_war_start_date": inferred_date,  # None in JSON = null (ISO format preserved; Korean message goes in report only)
        "total_articles_collected": len(raw_articles),
        "queries_used": queries_used,
        "date_range": {
            "start": start_date.strftime("%Y-%m-%d"),
            "end": today.strftime("%Y-%m-%d"),
        },
    }

    # ─── Step 8: Generate report ───
    report_content = generate_report(
        country1, country2, metadata, war_start_result, timeline
    )

    # ─── Step 9: Save results ───
    save_data = {
        "metadata": metadata,
        "raw_articles": raw_articles,
        "timeline": timeline,
        "report": report_content,
    }

    try:
        save_result(country1, country2, save_data)
        print(f"[저장] {OUTPUT_DIR}/{country1}_vs_{country2}/ 에 저장 완료")
    except OSError as e:
        print(str(e))
        sys.exit(1)

    # ─── Step 10: Output report to console ───
    print(f"[보고서] report.md 생성 완료")
    print()
    print(report_content)


if __name__ == "__main__":
    main()
```

### 8.6 Console Logging Summary

All log messages with their exact prefixes, matching PRD section 12.2:

| Stage | Log Message | Source |
|-------|------------|--------|
| Crawl | `[수집] 쿼리 {n}/3: '{query}' — {count}건 수집` | `crawl()` in naver_news.py |
| Dedup | `[정제] 중복 제거 후 총 {count}건` | `crawl()` in naver_news.py |
| Analyze | `[분석] 전쟁 시작 추론: {date} (근거 언론사 {count}개)` | `main()` in main.py |
| Analyze | `[분석] 이벤트 기사 추출: {count}건` | `build_timeline()` in timeline_builder.py |
| Analyze | `[분석] 타임라인 구성: {count}개 이벤트` | `build_timeline()` in timeline_builder.py |
| Save | `[저장] output/{c1}_vs_{c2}/ 에 저장 완료` | `main()` in main.py |
| Report | `[보고서] report.md 생성 완료` | `main()` in main.py |

### 8.7 Design Notes

1. **Interactive mode trigger**: If either `--country1` or `--country2` is not provided, the system enters interactive mode. Both must be absent or both provided — if only one is provided, interactive mode still triggers for the missing one. (Actually, the current design falls into interactive mode only when both are missing. If only one is given, we still need the other. A more robust approach: enter interactive mode for whichever is missing.)

   **Revised approach**: If `args.country1` is None OR `args.country2` is None, call `get_countries_interactive()` which prompts for BOTH. This is simpler and matches the PRD's "conversation mode: sequential prompts when no arguments provided."

2. **Report generation location**: The `generate_report` function is defined in `main.py` because it is the orchestrator module and the report is tightly coupled to the pipeline output. It does NOT go in a separate module — the PRD project structure (section 5.1) does not include a report module.

3. **Exit on zero results**: The pipeline aborts cleanly with `sys.exit(0)` (not error code) after printing the Korean message. This is a normal termination — there is simply nothing to analyze.

4. **`--refresh` bypass**: When `--refresh` is set, we skip the `check_existing` call entirely and go straight to crawling.

---

## 9. /war-room Slash Command

**File**: `.claude/commands/war-room.md`

### 9.1 Slash Command Design

The slash command is a Claude Code prompt file that instructs Claude on how to handle `/war-room` invocations. It receives `$ARGUMENTS` as the user's natural language input.

### 9.2 Full Slash Command Specification

```markdown
# /war-room — War Situation Room

You are the War Situation Room operator. Your job is to analyze armed conflicts
between two countries by crawling Naver News, inferring the war start date, and
building an engagement timeline.

## Input

The user's input is: $ARGUMENTS

## Step 1: Intent Resolution

Parse the user input to extract two country names and determine the action.

### Extract Country Names

Analyze `$ARGUMENTS` and extract exactly two country names:

1. **Clean input**: "이스라엘 이란" → country1="이스라엘", country2="이란"
2. **With trigger word**: "이스라엘 이란 실행하라" → strip "실행하라", extract countries
3. **With context words**: "이스라엘 이란 전쟁 분석해줘" → strip context, extract countries
4. **English names**: "Israel Iran" → Use as-is (the Python pipeline handles Korean queries, but English country names work in Naver search)
5. **Single country**: "이란 전쟁" → Ask: "이란과 교전 중인 어느 국가를 분석할까요? (1) 이스라엘 (2) 미국 (3) 직접 입력"
6. **Region name**: "중동 전쟁" → Ask: "어느 두 국가 간 전쟁을 분석할까요? (1) 이스라엘 vs 이란 (2) 이스라엘 vs 하마스 (3) 직접 입력"
7. **No country / empty**: → Ask: "분석할 두 교전국을 입력해주세요. 예: 이스라엘 이란"
8. **Misspelled / unrecognized**: → Ask: "이 국가명이 맞습니까? [{input}] (y/n)"

Trigger words to strip (not country names):
실행하라, 분석해줘, 전쟁, 교전, 분석, 상황, 보고, 해줘, 해주세요, 시작, 알려줘

### Determine Action

Check for action keywords in `$ARGUMENTS`:

- **Refresh action** (re-crawl): "다시 분석", "새로 수집", "업데이트", "재분석", "refresh"
  → Set `--refresh` flag
- **Cache display action** (no crawl): "다시 보여줘", "결과 확인", "이전 결과", "보여줘", "결과"
  → Read and display existing report only. Do NOT run the pipeline.
- **Default action**: "분석해줘", "실행하라", "상황 보고", or no action keyword
  → Run pipeline normally (check existing first)

## Step 2: Country Pair Normalization

Before running the pipeline, check for existing results in BOTH orderings:
- `output/{c1}_vs_{c2}/metadata.json`
- `output/{c2}_vs_{c1}/metadata.json`

If either exists and the action is "cache display", use whichever exists.
If both exist, use the one with the more recent `last_run` timestamp.

## Step 3: Pipeline Execution

### For Default or Refresh Action:

1. Resolve the project root directory (find where `war_situation_room/` exists)
2. Run the pipeline:

```bash
python -m war_situation_room.main --country1 "{country1}" --country2 "{country2}" [--refresh]
```

Add `--refresh` flag if the action was determined as "refresh" in Step 1.

3. Stream the pipeline output to the user in real-time (it includes progress logs).

### For Cache Display Action:

1. Check if `output/{c1}_vs_{c2}/report.md` or `output/{c2}_vs_{c1}/report.md` exists
2. If exists: Read and display the report content
3. If not exists: Tell the user "기존 분석 결과가 없습니다. 새로 분석하시겠습니까?" and offer to run the pipeline

## Step 4: Result Delivery

After the pipeline completes (or after loading cached results):

1. Read `output/{c1}_vs_{c2}/report.md`
2. Display the full report content
3. Notify the user:
   "결과가 output/{c1}_vs_{c2}/ 디렉토리에 저장되었습니다."
   "포함 파일: metadata.json, raw_articles.json, timeline.json, report.md"

## Step 5: Error Handling

If the pipeline fails, interpret the error and provide recovery guidance:

| Error Output | User Message | Recovery |
|-------------|-------------|----------|
| "수집 실패" or network error | "네이버 뉴스 연결에 실패했습니다." | "네트워크 확인 후 `/war-room {c1} {c2} 다시 분석`으로 재시도해보세요." |
| "최근 30일 내 관련 뉴스 없음" | "{c1} {c2} 관련 뉴스가 최근 30일 내 없습니다." | "다른 국가명이나 검색 키워드를 시도해보세요." |
| "파싱 실패" or "구조 변경" | "네이버 뉴스 페이지 구조 변경이 감지되었습니다." | "크롤러 업데이트가 필요합니다. `naver_news.py`의 HTML 파서를 수정해야 합니다." |
| "저장 실패" | "결과 저장에 실패했습니다." | "디스크 공간과 파일 권한을 확인해주세요." |
| Any other error | "파이프라인 실행 중 오류가 발생했습니다." | "에러 로그를 확인해주세요. 부분 결과가 `output/` 디렉토리에 있을 수 있습니다." |
```

### 9.3 Design Notes for Slash Command

1. **Intent resolution is done by Claude, not by Python code.** The slash command is a Claude Code prompt — Claude's NLP capabilities handle natural language parsing (country extraction, trigger word detection, action disambiguation). The Python pipeline receives clean, structured input via CLI flags.

2. **Country pair normalization**: The slash command checks both `{c1}_vs_{c2}` and `{c2}_vs_{c1}` directories because users may not remember which order they used previously.

3. **Python module invocation**: Uses `python -m war_situation_room.main` instead of `python war_situation_room/main.py` for proper module resolution.

4. **P4 compliance**: Clarifying questions follow the P4 rule — maximum 4 questions, each with 3 choices.

---

## 10. Error Handling Matrix

Complete mapping of all 5 PRD section 6.2 error cases plus additional US-05 messages:

### 10.1 Primary Error Cases (PRD 6.2)

| # | Error Case | Detection Point | Korean Error Message | Behavior |
|---|-----------|-----------------|---------------------|----------|
| 1 | Network failure | `crawl()` — `requests.RequestException` | `"쿼리 '{query}' 수집 실패 — 건너뜀"` | Skip that query, proceed to next. Continue pipeline with whatever was collected. |
| 2 | HTML parse failure | `crawl()` — empty parse result on 200 response | `"페이지 파싱 실패 — 네이버 구조 변경 가능성"` | Skip that page. Continue pipeline. |
| 3 | Zero results collected | `main()` — `len(raw_articles) == 0` after all queries | `"최근 30일 내 관련 뉴스 없음"` | Abort pipeline. Exit cleanly. |
| 4 | War start inference failure | `infer_war_start()` — zero keyword matches | `"전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"` | Fallback: `build_timeline` receives `None` as date, uses ALL articles. |
| 5 | Save failure | `save_result()` — file I/O exception | `"결과 저장 실패 — 디스크 공간/권한 확인"` | Atomic rollback (restore backup). Exit with error. |

### 10.2 Additional Error Messages (US-05)

| # | Error Case | Korean Error Message | Used in |
|---|-----------|---------------------|---------|
| 6 | Network error (user-facing) | `"네이버 뉴스 연결 실패. 네트워크 상태를 확인하세요."` | Slash command error display |
| 7 | Search result 0 (user-facing) | `"{country1} {country2} 관련 뉴스가 최근 30일 내 없습니다."` | Slash command error display |
| 8 | HTML parse failure (user-facing) | `"네이버 뉴스 페이지 구조 변경 감지. 크롤러 업데이트가 필요합니다."` | Slash command error display |

### 10.3 Error Flow Diagram

```
crawl() starts
  │
  ├── Query 1 fails (network) ──> log "쿼리 '...' 수집 실패 — 건너뜀" ──> continue
  ├── Query 2 succeeds ──> parse HTML
  │     ├── Parse succeeds ──> collect articles
  │     └── Parse fails ──> log "페이지 파싱 실패 — 네이버 구조 변경 가능성" ──> continue
  └── Query 3 succeeds ──> parse + collect
  │
  v
main() checks raw_articles count
  ├── 0 articles ──> print "최근 30일 내 관련 뉴스 없음" ──> EXIT
  └── >0 articles ──> continue
  │
  v
infer_war_start() runs
  ├── 0 keyword matches ──> print "전쟁 시작 시점 추론 불가 — 전체 기사로 타임라인 구성"
  │                         return {inferred_date: None, ...}
  └── >0 matches ──> return {inferred_date: "YYYY-MM-DD", ...}
  │
  v
build_timeline() runs (handles None date by using all articles)
  │
  v
save_result() runs
  ├── Success ──> print "[저장] ..." ──> continue
  └── Failure ──> atomic rollback ──> print "결과 저장 실패 — 디스크 공간/권한 확인" ──> EXIT(1)
  │
  v
Report output ──> print "[보고서] report.md 생성 완료"
```

---

## 11. Project Infrastructure

### 11.1 Complete File Listing

```
war_situation_room/
├── __init__.py                  # (empty — makes war_situation_room a package)
├── main.py                      # CLI entry point + pipeline orchestrator + report generator
├── config.py                    # All constants (12+ symbols)
├── crawler/
│   ├── __init__.py              # (empty)
│   └── naver_news.py            # validate_url, _build_search_url, _parse_search_results, crawl
├── analyzer/
│   ├── __init__.py              # (empty)
│   ├── war_start.py             # infer_war_start
│   └── timeline_builder.py      # _determine_event_type, _determine_actor_target, build_timeline
├── storage/
│   ├── __init__.py              # (empty)
│   └── result_manager.py        # check_existing, load_existing, save_result
└── requirements.txt             # 3 packages only
```

**Note**: The PRD section 9.1 lists 10 files. The above listing includes 11 files (adding the top-level `__init__.py` for `war_situation_room/` to make it importable as a package via `python -m war_situation_room.main`). The PRD does not explicitly list a top-level `__init__.py`, but it is necessary for the `python -m` invocation pattern and for import resolution.

### 11.2 requirements.txt

```
requests>=2.28.0
beautifulsoup4>=4.12.0
python-dateutil>=2.8.0
```

Exactly 3 dependencies. No additional packages allowed.

### 11.3 `__init__.py` Files

All `__init__.py` files are empty (zero bytes). They exist solely to make their directories importable Python packages.

Files:
- `war_situation_room/__init__.py`
- `war_situation_room/crawler/__init__.py`
- `war_situation_room/analyzer/__init__.py`
- `war_situation_room/storage/__init__.py`

### 11.4 Encoding Mandate

Every file I/O operation across all modules MUST use `encoding='utf-8'` explicitly:

```python
# CORRECT:
with open(path, "r", encoding="utf-8") as f:
with open(path, "w", encoding="utf-8") as f:

# WRONG (never do this):
with open(path, "r") as f:      # system default encoding may not be UTF-8
with open(path) as f:           # same problem
```

This applies to:
- `result_manager.py`: all `json.load()`, `json.dump()`, report.md read/write
- `main.py`: any file reading
- No other module performs file I/O

### 11.5 Dependency Map (Verified Acyclic)

```
                   ┌───────────┐
                   │ config.py │ ← LEAF (imports nothing from project)
                   └─────┬─────┘
           ┌─────────────┼─────────────┬──────────────┐
           v             v             v              v
    ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌───────────┐
    │ crawler/ │  │ analyzer/│  │ analyzer/│  │ storage/  │
    │naver_news│  │war_start │  │ timeline │  │result_mgr │
    └──────────┘  └──────────┘  └──────────┘  └───────────┘
           │             │             │              │
           └─────────────┴──────┬──────┴──────────────┘
                                v
                          ┌──────────┐
                          │ main.py  │ ← ORCHESTRATOR (imports all)
                          └──────────┘
```

- `config.py` → imports nothing from project
- `crawler/naver_news.py` → imports only from `config`
- `analyzer/war_start.py` → imports only from `config`
- `analyzer/timeline_builder.py` → imports only from `config`
- `storage/result_manager.py` → imports only from `config`
- `main.py` → imports from `config` + all 4 modules above

No circular dependencies. No inter-module dependencies except through `config.py` and `main.py`.

### 11.6 Runtime Constraints

| Constraint | Value |
|-----------|-------|
| Python version | 3.9+ |
| OS support | Windows, macOS, Linux |
| Encoding | UTF-8 globally |
| External dependencies | exactly 3 (requests, beautifulsoup4, python-dateutil) |

### 11.7 Slash Command File

```
.claude/commands/war-room.md
```

This file is created as part of Phase A Step 9. It is NOT inside the `war_situation_room/` package — it lives in the Claude Code commands directory.

---

## Appendix A: Function Signature Quick Reference

| Module | Function | Signature | Returns |
|--------|----------|-----------|---------|
| `config.py` | (module-level constants) | N/A | N/A |
| `storage/result_manager.py` | `check_existing` | `(c1: str, c2: str) -> bool` | `bool` |
| `storage/result_manager.py` | `load_existing` | `(c1: str, c2: str) -> dict` | `dict` with 4 keys |
| `storage/result_manager.py` | `save_result` | `(c1: str, c2: str, data: dict) -> None` | `None` |
| `crawler/naver_news.py` | `validate_url` | `(url: str) -> bool` | `bool` |
| `crawler/naver_news.py` | `_build_search_url` | `(query: str, start_date: str, end_date: str) -> str` | `str` |
| `crawler/naver_news.py` | `_parse_naver_date` | `(text: str, reference_time: datetime \| None = None) -> str` | `str` |
| `crawler/naver_news.py` | `_parse_search_results` | `(html: str) -> list[dict]` | `list[dict]` |
| `crawler/naver_news.py` | `crawl` | `(country1: str, country2: str) -> list[dict]` | `list[dict]` |
| `analyzer/war_start.py` | `infer_war_start` | `(raw_articles: list[dict]) -> dict` | `dict` with 3 keys |
| `analyzer/timeline_builder.py` | `_determine_event_type` | `(text: str) -> str \| None` | `str` or `None` |
| `analyzer/timeline_builder.py` | `_determine_actor_target` | `(title: str, snippet: str, country1: str, country2: str) -> tuple[str, str]` | `tuple[str, str]` |
| `analyzer/timeline_builder.py` | `build_timeline` | `(raw_articles: list[dict], inferred_war_start_date: str \| None, country1: str, country2: str) -> list[dict]` | `list[dict]` |
| `main.py` | `parse_args` | `() -> argparse.Namespace` | `Namespace` |
| `main.py` | `get_countries_interactive` | `() -> tuple[str, str]` | `tuple[str, str]` |
| `main.py` | `generate_report` | `(country1: str, country2: str, metadata: dict, war_start_result: dict, timeline: list[dict]) -> str` | `str` |
| `main.py` | `main` | `() -> None` | `None` |

---

## Appendix B: PRD Traceability Matrix

Every design decision traces to a specific PRD requirement:

| Design Element | PRD Source |
|---------------|-----------|
| `ALLOWED_DOMAINS = [search.naver.com, news.naver.com]` | PRD 4.1, 7.1 |
| `validate_url()` before every `requests.get()` | PRD 4.4, 7.1 |
| 3 sequential queries | PRD 4.2 (F2 query strategy) |
| `random.uniform(1.0, 2.5)` delay | PRD 7.1 |
| `timeout=10` | PRD 7.1 |
| Non-200 skip (no retry) | PRD 7.1 |
| URL-based dedup | PRD 4.4 |
| 5 WAR_START_KEYWORDS | PRD 2.2 (F3) |
| 17 EVENT_KEYWORDS | PRD 2.2 (F4) |
| EVENT_TYPE_KEYWORD_MAP (17→5 mapping) | PRD 2.2 (F4 table) |
| Priority: 공격 > 반격 > 방어 > 기타 | PRD 2.2 (F4 note) |
| Tie-breaking: earliest date | PRD 2.2 (F3) |
| 8-field event dict | PRD 2.2 (F4) |
| Date ascending sort | PRD 2.2 (F4) |
| Same-date dedup by press count | PRD 2.2 (F4) |
| 4 output files (metadata, raw_articles, timeline, report) | PRD 2.2 (F5) |
| Atomic save with rollback | PRD 2.2 (F5) |
| `encoding='utf-8'` on all I/O | PRD 7.2 |
| 5 report sections with exact headings | PRD 2.2 (F6) |
| Statistics with event type distribution | PRD 3.2 (US-06) |
| `--refresh` flag | PRD 2.2 (F1), 3.2 (US-02) |
| Idempotency (check_existing → prompt → update) | PRD 2.2 (F1), 3.2 (US-02) |
| 5 error messages in Korean | PRD 6.2 |
| Console log prefixes [수집] [정제] [분석] [저장] [보고서] | PRD 12.2 |
| `requirements.txt` with exactly 3 packages | PRD 5.3 |
| Project structure (10+ files) | PRD 5.1 |
| Deterministic inference (no AI/LLM) | PRD 2.2 (F3 design rationale), 7.3 |

---

## Appendix C: Critical Implementation Warnings

### C.1 Naver News URL vs External URL

**The #1 most likely implementation bug.** The title link (`a[data-heatmap-target=".tit"]`) points to the EXTERNAL press site (e.g., `hankookilbo.com`). The Naver News URL is in `a[data-heatmap-target=".nav"]`. If an implementer uses the title link's href, they will store external URLs, violating the domain policy.

**Rule**: ONLY use `a[data-heatmap-target=".nav"]` href as the article URL. Skip articles that lack this element entirely.

### C.2 Hash-Based CSS Classes

Class names like `n8_DDlCjHxLYRO50CY50` are generated by Naver's build system and WILL change without notice. The implementation MUST use `data-heatmap-target` selectors as primary, with hash-based classes only as parent-finding aids (not as primary selectors for data extraction).

### C.3 Date Format in Search URL vs Article

- Search URL dates: `YYYY.MM.DD` (dots, e.g., `2026.02.14`)
- Article dates stored: `YYYY-MM-DD HH:MM` (dashes, e.g., `2026-02-14 15:30`)
- Metadata date_range: `YYYY-MM-DD` (dashes)

Do not confuse these formats. The search URL format is specified by Naver's API. The storage format is our internal standard.

### C.4 Atomic Save Is Non-Trivial on Windows

The `rename` operation on Windows is NOT atomic if the target already exists. The design uses a backup-rename-delete strategy to handle this:
1. Rename existing target to backup
2. Rename temp to target
3. Delete backup

If step 2 fails, restore from backup. This is safe but not truly atomic — there is a brief window where neither target nor backup exists. This is acceptable for this system.

### C.5 `python-dateutil` Usage

The `python-dateutil` package is listed in `requirements.txt` but is NOT currently used in any module design. It was included in the PRD as a dependency. Implementers MAY use it for robust date parsing if needed, but the current design handles dates with simple regex and string operations. Do not remove it from `requirements.txt` — it may be needed for edge cases.
