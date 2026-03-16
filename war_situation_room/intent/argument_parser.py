"""Deterministic argument parser for /war-room slash command.

Replaces LLM-interpreted intent resolution with pure Python logic.
Country name extraction, trigger word stripping, and action determination
are ALL handled by dictionary lookup and string matching - zero LLM judgment.

The LLM is only used as a FALLBACK for user-facing error messages when
this parser cannot extract two country names from the input.

P1 Principle: "Tasks requiring exact, repeatable, 100% accurate results
MUST be deterministic Python, NOT LLM judgment."
"""

from __future__ import annotations

import re
from typing import Optional


# ═══════════════════════════════════════════════════════════════
# COUNTRY NAME DATABASE - Korean + English mappings
# Extensible: add new countries as key-value pairs
# ═══════════════════════════════════════════════════════════════

COUNTRY_DB: dict[str, str] = {
    # East Asia
    "한국": "한국", "대한민국": "한국", "south korea": "한국", "korea": "한국",
    "북한": "북한", "조선": "북한", "north korea": "북한", "dprk": "북한",
    "일본": "일본", "japan": "일본",
    "중국": "중국", "china": "중국",
    "대만": "대만", "타이완": "대만", "taiwan": "대만",
    "몽골": "몽골", "mongolia": "몽골",

    # Middle East
    "이스라엘": "이스라엘", "israel": "이스라엘",
    "이란": "이란", "iran": "이란",
    "이라크": "이라크", "iraq": "이라크",
    "시리아": "시리아", "syria": "시리아",
    "레바논": "레바논", "lebanon": "레바논",
    "사우디": "사우디아라비아", "사우디아라비아": "사우디아라비아", "saudi arabia": "사우디아라비아", "saudi": "사우디아라비아",
    "예멘": "예멘", "yemen": "예멘",
    "요르단": "요르단", "jordan": "요르단",
    "터키": "터키", "튀르키예": "터키", "turkey": "터키", "turkiye": "터키",
    "팔레스타인": "팔레스타인", "palestine": "팔레스타인",
    "하마스": "하마스", "hamas": "하마스",
    "헤즈볼라": "헤즈볼라", "hezbollah": "헤즈볼라",
    "후티": "후티", "houthi": "후티",

    # Europe
    "러시아": "러시아", "russia": "러시아",
    "우크라이나": "우크라이나", "ukraine": "우크라이나",
    "영국": "영국", "uk": "영국", "united kingdom": "영국", "britain": "영국",
    "프랑스": "프랑스", "france": "프랑스",
    "독일": "독일", "germany": "독일",
    "폴란드": "폴란드", "poland": "폴란드",
    "나토": "나토", "nato": "나토",

    # Americas
    "미국": "미국", "usa": "미국", "us": "미국", "united states": "미국", "america": "미국",
    "캐나다": "캐나다", "canada": "캐나다",
    "멕시코": "멕시코", "mexico": "멕시코",
    "브라질": "브라질", "brazil": "브라질",
    "아르헨티나": "아르헨티나", "argentina": "아르헨티나",
    "콜롬비아": "콜롬비아", "colombia": "콜롬비아",
    "베네수엘라": "베네수엘라", "venezuela": "베네수엘라",

    # South/Southeast Asia
    "인도": "인도", "india": "인도",
    "파키스탄": "파키스탄", "pakistan": "파키스탄",
    "방글라데시": "방글라데시", "bangladesh": "방글라데시",
    "미얀마": "미얀마", "myanmar": "미얀마", "burma": "미얀마",
    "태국": "태국", "thailand": "태국",
    "베트남": "베트남", "vietnam": "베트남",
    "필리핀": "필리핀", "philippines": "필리핀",
    "인도네시아": "인도네시아", "indonesia": "인도네시아",
    "말레이시아": "말레이시아", "malaysia": "말레이시아",

    # Africa
    "이집트": "이집트", "egypt": "이집트",
    "에티오피아": "에티오피아", "ethiopia": "에티오피아",
    "소말리아": "소말리아", "somalia": "소말리아",
    "수단": "수단", "sudan": "수단",
    "남수단": "남수단", "south sudan": "남수단",
    "리비아": "리비아", "libya": "리비아",
    "나이지리아": "나이지리아", "nigeria": "나이지리아",
    "콩고": "콩고", "congo": "콩고",

    # Central Asia / Caucasus
    "아프가니스탄": "아프가니스탄", "afghanistan": "아프가니스탄",
    "탈레반": "탈레반", "taliban": "탈레반",
    "조지아": "조지아", "georgia": "조지아",
    "아르메니아": "아르메니아", "armenia": "아르메니아",
    "아제르바이잔": "아제르바이잔", "azerbaijan": "아제르바이잔",
    "카자흐스탄": "카자흐스탄", "kazakhstan": "카자흐스탄",

    # Oceania
    "호주": "호주", "australia": "호주",
    "뉴질랜드": "뉴질랜드", "new zealand": "뉴질랜드",
}

# Words to strip from input before country extraction
TRIGGER_WORDS: set[str] = {
    "실행하라", "분석해줘", "분석해주세요", "분석", "전쟁", "교전",
    "상황", "보고", "해줘", "해주세요", "시작", "알려줘",
    "알려주세요", "조사", "조사해줘", "확인", "확인해줘",
    "간", "사이", "vs", "versus",
}

# Action determination keywords
REFRESH_KEYWORDS: set[str] = {
    "다시 분석", "새로 수집", "업데이트", "재분석", "refresh",
    "새로 분석", "재수집", "다시 수집",
}

CACHE_KEYWORDS: set[str] = {
    "다시 보여줘", "결과 확인", "이전 결과", "보여줘",
    "결과 보여", "확인해줘", "이전 분석",
}

# Region-to-country-pair suggestions (deterministic mapping)
REGION_SUGGESTIONS: dict[str, list[tuple[str, str]]] = {
    "중동": [("이스라엘", "이란"), ("이스라엘", "하마스"), ("사우디아라비아", "예멘")],
    "동유럽": [("러시아", "우크라이나"), ("러시아", "조지아"), ("아르메니아", "아제르바이잔")],
    "동아시아": [("한국", "북한"), ("중국", "대만"), ("일본", "중국")],
    "남아시아": [("인도", "파키스탄"), ("인도", "중국"), ("미얀마", "미얀마")],
    "아프리카": [("에티오피아", "에티오피아"), ("수단", "남수단"), ("소말리아", "소말리아")],
    "middle east": [("이스라엘", "이란"), ("이스라엘", "하마스"), ("사우디아라비아", "예멘")],
    "eastern europe": [("러시아", "우크라이나")],
    "east asia": [("한국", "북한"), ("중국", "대만")],
}


def _determine_action(text: str) -> str:
    """Determine user action from input text.

    Returns:
        "refresh" - user wants to re-crawl
        "cache"   - user wants to see existing results
        "default" - normal execution (check existing first)
    """
    text_lower = text.lower().strip()

    # Check refresh keywords first (more specific)
    for kw in REFRESH_KEYWORDS:
        if kw in text_lower:
            return "refresh"

    # Check cache keywords
    for kw in CACHE_KEYWORDS:
        if kw in text_lower:
            return "cache"

    return "default"


def _strip_trigger_words(text: str) -> str:
    """Remove known trigger/action words from text to isolate country names.

    Uses word-boundary-aware replacement to prevent corrupting Korean words
    that contain trigger characters as syllables (e.g., "시간" contains "간").
    """
    result = text

    # Combine all keywords to strip
    all_keywords = sorted(
        TRIGGER_WORDS | REFRESH_KEYWORDS | CACHE_KEYWORDS,
        key=len, reverse=True  # longest first to avoid partial matches
    )

    for kw in all_keywords:
        # Use regex with word boundaries for single-character Korean triggers
        # \b doesn't work for Korean, so use lookaround with whitespace/start/end
        pattern = re.compile(
            r'(?:^|(?<=\s))' + re.escape(kw) + r'(?:$|(?=\s))'
        )
        result = pattern.sub(' ', result)

    # Collapse whitespace
    result = re.sub(r'\s+', ' ', result).strip()
    return result


def _is_word_boundary(text: str, start: int, end: int) -> bool:
    """Check if the match at text[start:end] has word boundaries on both sides.

    Word boundary = start/end of string, whitespace, or punctuation.
    Korean characters are always treated as word boundaries (each syllable
    is a self-contained unit, unlike Latin alphabet substrings).
    """
    # Check left boundary
    if start > 0:
        left_char = text[start - 1]
        # Korean Hangul range: U+AC00-U+D7A3, Jamo: U+1100-U+11FF, U+3130-U+318F
        is_korean = ('\uac00' <= left_char <= '\ud7a3' or
                     '\u1100' <= left_char <= '\u11ff' or
                     '\u3130' <= left_char <= '\u318f')
        if left_char.isalnum() and not is_korean:
            return False  # Latin letter/digit adjacent - not a word boundary

    # Check right boundary
    if end < len(text):
        right_char = text[end]
        is_korean = ('\uac00' <= right_char <= '\ud7a3' or
                     '\u1100' <= right_char <= '\u11ff' or
                     '\u3130' <= right_char <= '\u318f')
        if right_char.isalnum() and not is_korean:
            return False  # Latin letter/digit adjacent - not a word boundary

    return True


def _extract_countries(cleaned_text: str) -> list[str]:
    """Extract country names from cleaned text using DB lookup.

    Strategy: Try longest matches first (multi-word country names),
    then single-word matches. Word boundary enforcement prevents
    false positives from short keys like "us" matching inside "analysis".

    Korean characters always pass boundary checks because Korean syllables
    are self-contained (unlike Latin substrings).
    """
    text_lower = cleaned_text.lower()
    found: list[str] = []
    used_spans: list[tuple[int, int]] = []

    # Sort DB keys by length (longest first) for greedy matching
    sorted_keys = sorted(COUNTRY_DB.keys(), key=len, reverse=True)

    for key in sorted_keys:
        key_lower = key.lower()
        start = 0
        while True:
            idx = text_lower.find(key_lower, start)
            if idx == -1:
                break

            end = idx + len(key_lower)

            # Word boundary check - prevents "us" matching inside "analysis"
            if not _is_word_boundary(text_lower, idx, end):
                start = end
                continue

            # Check this span doesn't overlap with already-found matches
            overlaps = any(
                not (end <= us or idx >= ue)
                for us, ue in used_spans
            )

            if not overlaps:
                canonical = COUNTRY_DB[key]
                if canonical not in found:
                    found.append(canonical)
                    used_spans.append((idx, end))

            start = end

    return found


def _check_region(text: str) -> Optional[list[tuple[str, str]]]:
    """Check if input matches a known region name. Returns suggested pairs."""
    text_lower = text.lower().strip()
    for region, pairs in REGION_SUGGESTIONS.items():
        if region in text_lower:
            return pairs
    return None


def parse_arguments(raw_input: str) -> dict:
    """Parse /war-room arguments deterministically.

    This is the PRIMARY entry point. The slash command should call this
    function and only use LLM interpretation as a FALLBACK when this
    parser returns an error.

    Args:
        raw_input: The $ARGUMENTS value from the slash command invocation.
                   Example: "이스라엘 이란 실행하라"

    Returns:
        dict with keys:
        - country1: str | None - first country (canonical Korean name)
        - country2: str | None - second country (canonical Korean name)
        - action: "default" | "refresh" | "cache"
        - region_suggestions: list[tuple] | None - if a region was detected
        - error: str | None - user-facing error message (Korean)
        - needs_llm_help: bool - True if LLM should take over for disambiguation
    """
    if not raw_input or not raw_input.strip():
        return {
            "country1": None,
            "country2": None,
            "action": "default",
            "region_suggestions": None,
            "error": "분석할 두 교전국을 입력해주세요. 예: /war-room 이스라엘 이란",
            "needs_llm_help": True,
        }

    # Step 1: Determine action (deterministic keyword matching)
    action = _determine_action(raw_input)

    # Step 2: Check for region names
    region_pairs = _check_region(raw_input)

    # Step 3: Strip trigger words
    cleaned = _strip_trigger_words(raw_input)

    # Step 4: Extract country names (deterministic DB lookup)
    countries = _extract_countries(cleaned)

    # Step 5: Build result based on what was found
    if len(countries) >= 2:
        # Happy path: two countries found
        return {
            "country1": countries[0],
            "country2": countries[1],
            "action": action,
            "region_suggestions": None,
            "error": None,
            "needs_llm_help": False,
        }

    elif len(countries) == 1 and region_pairs:
        # One country + region → suggest pairs involving that country
        relevant = [p for p in region_pairs if countries[0] in p]
        return {
            "country1": countries[0],
            "country2": None,
            "action": action,
            "region_suggestions": relevant or region_pairs,
            "error": f"'{countries[0]}'과(와) 교전 중인 국가를 선택해주세요.",
            "needs_llm_help": True,
        }

    elif len(countries) == 1:
        # Single country, no region context
        return {
            "country1": countries[0],
            "country2": None,
            "action": action,
            "region_suggestions": None,
            "error": f"'{countries[0]}'과(와) 교전 중인 국가를 입력해주세요.",
            "needs_llm_help": True,
        }

    elif region_pairs:
        # No countries but region detected → suggest pairs
        return {
            "country1": None,
            "country2": None,
            "action": action,
            "region_suggestions": region_pairs,
            "error": "어느 두 국가 간 전쟁을 분석할까요?",
            "needs_llm_help": True,
        }

    else:
        # Nothing recognized
        return {
            "country1": None,
            "country2": None,
            "action": action,
            "region_suggestions": None,
            "error": "국가명을 인식할 수 없습니다. 예: /war-room 이스라엘 이란",
            "needs_llm_help": True,
        }
