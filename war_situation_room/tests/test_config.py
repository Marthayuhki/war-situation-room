"""
Tests for war_situation_room/config.py - Central Configuration Module.

Validates that all 12+ named constants exist with exact expected values,
correct types, and correct sizes. config.py must have NO project imports.
"""

import sys
import os

# Allow importing from the project root without package installation
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest


class TestSearchScopeConstants:
    """Tests for search scope constants."""

    def test_search_days_exists_and_equals_30(self):
        from war_situation_room.config import SEARCH_DAYS
        assert SEARCH_DAYS == 30

    def test_search_days_is_integer(self):
        from war_situation_room.config import SEARCH_DAYS
        assert isinstance(SEARCH_DAYS, int)


class TestPathConstants:
    """Tests for path constants."""

    def test_output_dir_exists_and_equals_output(self):
        from war_situation_room.config import OUTPUT_DIR
        assert OUTPUT_DIR == "output"

    def test_output_dir_is_string(self):
        from war_situation_room.config import OUTPUT_DIR
        assert isinstance(OUTPUT_DIR, str)


class TestAllowedDomains:
    """Tests for ALLOWED_DOMAINS constant."""

    def test_allowed_domains_has_exactly_2_entries(self):
        from war_situation_room.config import ALLOWED_DOMAINS
        assert len(ALLOWED_DOMAINS) == 2

    def test_allowed_domains_contains_search_naver(self):
        from war_situation_room.config import ALLOWED_DOMAINS
        assert "search.naver.com" in ALLOWED_DOMAINS

    def test_allowed_domains_contains_news_naver(self):
        from war_situation_room.config import ALLOWED_DOMAINS
        assert "news.naver.com" in ALLOWED_DOMAINS

    def test_allowed_domains_exact_values_and_order(self):
        from war_situation_room.config import ALLOWED_DOMAINS
        assert ALLOWED_DOMAINS == ["search.naver.com", "news.naver.com"]


class TestRequestTimingConstants:
    """Tests for request timing constants."""

    def test_request_delay_min_equals_1_0(self):
        from war_situation_room.config import REQUEST_DELAY_MIN
        assert REQUEST_DELAY_MIN == 1.0

    def test_request_delay_min_is_float(self):
        from war_situation_room.config import REQUEST_DELAY_MIN
        assert isinstance(REQUEST_DELAY_MIN, float)

    def test_request_delay_max_equals_2_5(self):
        from war_situation_room.config import REQUEST_DELAY_MAX
        assert REQUEST_DELAY_MAX == 2.5

    def test_request_delay_max_is_float(self):
        from war_situation_room.config import REQUEST_DELAY_MAX
        assert isinstance(REQUEST_DELAY_MAX, float)

    def test_request_timeout_equals_10(self):
        from war_situation_room.config import REQUEST_TIMEOUT
        assert REQUEST_TIMEOUT == 10

    def test_request_timeout_is_integer(self):
        from war_situation_room.config import REQUEST_TIMEOUT
        assert isinstance(REQUEST_TIMEOUT, int)


class TestHttpHeaders:
    """Tests for HTTP_HEADERS constant."""

    def test_http_headers_has_exactly_3_keys(self):
        from war_situation_room.config import HTTP_HEADERS
        assert len(HTTP_HEADERS) == 3

    def test_http_headers_user_agent_exact_value(self):
        from war_situation_room.config import HTTP_HEADERS
        assert HTTP_HEADERS["User-Agent"] == (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

    def test_http_headers_referer_exact_value(self):
        from war_situation_room.config import HTTP_HEADERS
        assert HTTP_HEADERS["Referer"] == "https://search.naver.com"

    def test_http_headers_accept_language_exact_value(self):
        from war_situation_room.config import HTTP_HEADERS
        assert HTTP_HEADERS["Accept-Language"] == "ko-KR,ko;q=0.9"

    def test_http_headers_is_dict(self):
        from war_situation_room.config import HTTP_HEADERS
        assert isinstance(HTTP_HEADERS, dict)


class TestQueryTemplates:
    """Tests for QUERY_TEMPLATES constant."""

    def test_query_templates_has_exactly_3_entries(self):
        from war_situation_room.config import QUERY_TEMPLATES
        assert len(QUERY_TEMPLATES) == 3

    def test_query_templates_first_template(self):
        from war_situation_room.config import QUERY_TEMPLATES
        assert QUERY_TEMPLATES[0] == "{c1} {c2} \uc804\uc7c1"  # "{c1} {c2} 전쟁"

    def test_query_templates_second_template(self):
        from war_situation_room.config import QUERY_TEMPLATES
        assert QUERY_TEMPLATES[1] == "{c1} {c2} \uacf5\uaca9"  # "{c1} {c2} 공격"

    def test_query_templates_third_template(self):
        from war_situation_room.config import QUERY_TEMPLATES
        assert QUERY_TEMPLATES[2] == "{c1} {c2} \uad50\uc804"  # "{c1} {c2} 교전"

    def test_query_templates_are_formattable(self):
        """Each template must accept c1 and c2 format parameters."""
        from war_situation_room.config import QUERY_TEMPLATES
        for template in QUERY_TEMPLATES:
            result = template.format(c1="A", c2="B")
            assert "A" in result
            assert "B" in result


class TestWarStartKeywords:
    """Tests for WAR_START_KEYWORDS constant."""

    def test_war_start_keywords_has_exactly_5(self):
        from war_situation_room.config import WAR_START_KEYWORDS
        assert len(WAR_START_KEYWORDS) == 5

    def test_war_start_keywords_exact_values(self):
        from war_situation_room.config import WAR_START_KEYWORDS
        expected = [
            "\uc804\uc7c1 \uc2dc\uc791",   # 전쟁 시작
            "\uad50\uc804 \uc2dc\uc791",     # 교전 시작
            "\uce68\uacf5",                   # 침공
            "\uc120\uc804\ud3ec\uace0",       # 선전포고
            "\uc804\uba74\uc804",             # 전면전
        ]
        assert WAR_START_KEYWORDS == expected

    def test_war_start_keywords_is_list(self):
        from war_situation_room.config import WAR_START_KEYWORDS
        assert isinstance(WAR_START_KEYWORDS, list)


class TestEventKeywords:
    """Tests for EVENT_KEYWORDS constant."""

    def test_event_keywords_has_exactly_17(self):
        from war_situation_room.config import EVENT_KEYWORDS
        assert len(EVENT_KEYWORDS) == 17

    def test_event_keywords_exact_values(self):
        from war_situation_room.config import EVENT_KEYWORDS
        expected = [
            "\ud3ed\uaca9",     # 폭격
            "\ubbf8\uc0ac\uc77c", # 미사일
            "\ub4dc\ub860",     # 드론
            "\uacf5\uc2b5",     # 공습
            "\ud3ec\uaca9",     # 포격
            "\uce68\ud22c",     # 침투
            "\uaca9\ucd94",     # 격추
            "\uad50\uc804",     # 교전
            "\uc0ac\uc0c1\uc790", # 사상자
            "\uc0ac\ub9dd",     # 사망
            "\ud53c\ud574",     # 피해
            "\ubc18\uaca9",     # 반격
            "\ubcf4\ubcf5",     # 보복
            "\uc9c4\uaca9",     # 진격
            "\ud6c4\ud1f4",     # 후퇴
            "\uc810\ub839",     # 점령
            "\ud0c8\ud658",     # 탈환
        ]
        assert EVENT_KEYWORDS == expected

    def test_event_keywords_is_list(self):
        from war_situation_room.config import EVENT_KEYWORDS
        assert isinstance(EVENT_KEYWORDS, list)


class TestEventTypes:
    """Tests for EVENT_TYPES constant."""

    def test_event_types_has_exactly_5(self):
        from war_situation_room.config import EVENT_TYPES
        assert len(EVENT_TYPES) == 5

    def test_event_types_exact_values(self):
        from war_situation_room.config import EVENT_TYPES
        expected = [
            "\uacf5\uaca9",     # 공격
            "\ubc18\uaca9",     # 반격
            "\ubc29\uc5b4",     # 방어
            "\ud611\uc0c1",     # 협상
            "\uae30\ud0c0",     # 기타
        ]
        assert EVENT_TYPES == expected


class TestEventTypeKeywordMap:
    """Tests for EVENT_TYPE_KEYWORD_MAP constant."""

    def test_event_type_keyword_map_has_17_entries(self):
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP
        assert len(EVENT_TYPE_KEYWORD_MAP) == 17

    def test_attack_type_maps_8_keywords(self):
        """8 keywords should map to '공격' (Attack)."""
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP
        attack_keywords = [
            k for k, v in EVENT_TYPE_KEYWORD_MAP.items() if v == "\uacf5\uaca9"
        ]
        assert len(attack_keywords) == 8
        expected_attack = {
            "\ud3ed\uaca9",     # 폭격
            "\ubbf8\uc0ac\uc77c", # 미사일
            "\ub4dc\ub860",     # 드론
            "\uacf5\uc2b5",     # 공습
            "\ud3ec\uaca9",     # 포격
            "\uce68\ud22c",     # 침투
            "\uc9c4\uaca9",     # 진격
            "\uc810\ub839",     # 점령
        }
        assert set(attack_keywords) == expected_attack

    def test_counterattack_type_maps_3_keywords(self):
        """3 keywords should map to '반격' (Counterattack)."""
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP
        counter_keywords = [
            k for k, v in EVENT_TYPE_KEYWORD_MAP.items() if v == "\ubc18\uaca9"
        ]
        assert len(counter_keywords) == 3
        expected = {"\ubc18\uaca9", "\ubcf4\ubcf5", "\ud0c8\ud658"}  # 반격, 보복, 탈환
        assert set(counter_keywords) == expected

    def test_defense_type_maps_1_keyword(self):
        """1 keyword should map to '방어' (Defense)."""
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP
        defense_keywords = [
            k for k, v in EVENT_TYPE_KEYWORD_MAP.items() if v == "\ubc29\uc5b4"
        ]
        assert len(defense_keywords) == 1
        assert defense_keywords[0] == "\uaca9\ucd94"  # 격추

    def test_negotiation_type_maps_0_keywords(self):
        """0 keywords should map to '협상' (Negotiation)."""
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP
        negotiation_keywords = [
            k for k, v in EVENT_TYPE_KEYWORD_MAP.items() if v == "\ud611\uc0c1"
        ]
        assert len(negotiation_keywords) == 0

    def test_other_type_maps_5_keywords(self):
        """5 keywords should map to '기타' (Other)."""
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP
        other_keywords = [
            k for k, v in EVENT_TYPE_KEYWORD_MAP.items() if v == "\uae30\ud0c0"
        ]
        assert len(other_keywords) == 5
        expected = {
            "\uad50\uc804",     # 교전
            "\uc0ac\uc0c1\uc790", # 사상자
            "\uc0ac\ub9dd",     # 사망
            "\ud53c\ud574",     # 피해
            "\ud6c4\ud1f4",     # 후퇴
        }
        assert set(other_keywords) == expected

    def test_all_event_keywords_are_mapped(self):
        """Every keyword in EVENT_KEYWORDS must appear in EVENT_TYPE_KEYWORD_MAP."""
        from war_situation_room.config import EVENT_KEYWORDS, EVENT_TYPE_KEYWORD_MAP
        for keyword in EVENT_KEYWORDS:
            assert keyword in EVENT_TYPE_KEYWORD_MAP, (
                f"Keyword '{keyword}' from EVENT_KEYWORDS is not in EVENT_TYPE_KEYWORD_MAP"
            )

    def test_all_mapped_values_are_valid_event_types(self):
        """Every value in EVENT_TYPE_KEYWORD_MAP must be a valid EVENT_TYPE."""
        from war_situation_room.config import EVENT_TYPE_KEYWORD_MAP, EVENT_TYPES
        for keyword, event_type in EVENT_TYPE_KEYWORD_MAP.items():
            assert event_type in EVENT_TYPES, (
                f"Keyword '{keyword}' maps to '{event_type}' which is not in EVENT_TYPES"
            )


class TestSnippetMaxLength:
    """Tests for SNIPPET_MAX_LENGTH constant."""

    def test_snippet_max_length_equals_200(self):
        from war_situation_room.config import SNIPPET_MAX_LENGTH
        assert SNIPPET_MAX_LENGTH == 200

    def test_snippet_max_length_is_integer(self):
        from war_situation_room.config import SNIPPET_MAX_LENGTH
        assert isinstance(SNIPPET_MAX_LENGTH, int)


class TestEventTypePriority:
    """Tests for EVENT_TYPE_PRIORITY constant."""

    def test_event_type_priority_exists(self):
        from war_situation_room.config import EVENT_TYPE_PRIORITY
        assert EVENT_TYPE_PRIORITY is not None

    def test_event_type_priority_order(self):
        """Priority order must be: 공격 > 반격 > 방어 > 협상 > 기타."""
        from war_situation_room.config import EVENT_TYPE_PRIORITY
        assert EVENT_TYPE_PRIORITY == [
            "\uacf5\uaca9",  # 공격
            "\ubc18\uaca9",  # 반격
            "\ubc29\uc5b4",  # 방어
            "\ud611\uc0c1",  # 협상
            "\uae30\ud0c0",  # 기타
        ]


class TestModuleIsolation:
    """Tests that config.py has no project imports."""

    def test_no_project_imports(self):
        """config.py must not import from any other project module."""
        import importlib
        import inspect

        config_module = importlib.import_module("war_situation_room.config")
        source = inspect.getsource(config_module)

        # Must not import from war_situation_room submodules
        assert "from war_situation_room." not in source, (
            "config.py must not import from other project modules"
        )
        assert "import war_situation_room." not in source, (
            "config.py must not import from other project modules"
        )

    def test_only_stdlib_imports(self):
        """config.py should have no imports at all (or only stdlib)."""
        import importlib
        import inspect

        config_module = importlib.import_module("war_situation_room.config")
        source = inspect.getsource(config_module)

        # Should not import third-party packages
        third_party = ["requests", "bs4", "beautifulsoup4", "dateutil"]
        for pkg in third_party:
            assert f"import {pkg}" not in source, (
                f"config.py must not import third-party package '{pkg}'"
            )
            assert f"from {pkg}" not in source, (
                f"config.py must not import third-party package '{pkg}'"
            )
