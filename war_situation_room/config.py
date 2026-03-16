"""
Central configuration module for the War Situation Room project.

Contains all named constants used across modules.
This module has NO imports from other project modules (leaf dependency).
"""

# ---------------------------------------------------------------------------
# Search Scope
# ---------------------------------------------------------------------------

SEARCH_DAYS = 30
"""Number of days back from today to search (int)."""

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

OUTPUT_DIR = "output"
"""Root directory for result storage (str)."""

# ---------------------------------------------------------------------------
# Crawling - Allowed Domains
# ---------------------------------------------------------------------------

ALLOWED_DOMAINS = ["search.naver.com", "news.naver.com"]
"""Whitelist of domains permitted for HTTP requests (list[str])."""

# ---------------------------------------------------------------------------
# Crawling - Request Timing
# ---------------------------------------------------------------------------

REQUEST_DELAY_MIN = 1.0
"""Minimum delay between requests in seconds (float)."""

REQUEST_DELAY_MAX = 2.5
"""Maximum delay between requests in seconds (float)."""

REQUEST_TIMEOUT = 10
"""HTTP request timeout in seconds (int)."""

# ---------------------------------------------------------------------------
# HTTP Headers
# ---------------------------------------------------------------------------

HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://search.naver.com",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
"""Headers sent with every HTTP request (dict[str, str])."""

# ---------------------------------------------------------------------------
# Query Templates
# ---------------------------------------------------------------------------

QUERY_TEMPLATES = [
    "{c1} {c2} 전쟁",
    "{c1} {c2} 공격",
    "{c1} {c2} 교전",
]
"""Format strings for search queries. Use .format(c1=..., c2=...) (list[str])."""

# ---------------------------------------------------------------------------
# War Start Keywords
# ---------------------------------------------------------------------------

WAR_START_KEYWORDS = [
    "전쟁 시작",
    "교전 시작",
    "침공",
    "선전포고",
    "전면전",
]
"""Keywords used to infer war start date from article titles/snippets (list[str])."""

# ---------------------------------------------------------------------------
# Event Keywords
# ---------------------------------------------------------------------------

EVENT_KEYWORDS = [
    "폭격",
    "미사일",
    "드론",
    "공습",
    "포격",
    "침투",
    "격추",
    "교전",
    "사상자",
    "사망",
    "피해",
    "반격",
    "보복",
    "진격",
    "후퇴",
    "점령",
    "탈환",
]
"""17 keywords used to classify articles into timeline events (list[str])."""

# ---------------------------------------------------------------------------
# Event Types
# ---------------------------------------------------------------------------

EVENT_TYPES = [
    "공격",
    "반격",
    "방어",
    "협상",
    "기타",
]
"""5 possible event type classifications (list[str])."""

# ---------------------------------------------------------------------------
# Snippet
# ---------------------------------------------------------------------------

SNIPPET_MAX_LENGTH = 200
"""Maximum character length for article snippets (int)."""

# ---------------------------------------------------------------------------
# Derived Structures
# ---------------------------------------------------------------------------

EVENT_TYPE_KEYWORD_MAP = {
    "폭격": "공격",
    "미사일": "공격",
    "드론": "공격",
    "공습": "공격",
    "포격": "공격",
    "침투": "공격",
    "진격": "공격",
    "점령": "공격",
    "반격": "반격",
    "보복": "반격",
    "탈환": "반격",
    "격추": "방어",
    "교전": "기타",
    "사상자": "기타",
    "사망": "기타",
    "피해": "기타",
    "후퇴": "기타",
}
"""Maps each of the 17 event keywords to its event type classification (dict[str, str]).

Priority resolution: when an article matches keywords from multiple types,
use EVENT_TYPE_PRIORITY order to select the single type.
"""

EVENT_TYPE_PRIORITY = [
    "공격",
    "반격",
    "방어",
    "협상",
    "기타",
]
"""Priority order for resolving multi-keyword conflicts, highest first (list[str])."""
