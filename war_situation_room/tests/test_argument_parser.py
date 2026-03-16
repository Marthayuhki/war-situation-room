"""Tests for intent.argument_parser - deterministic country extraction."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from intent.argument_parser import parse_arguments, _determine_action, _extract_countries, _strip_trigger_words


class TestParseArguments:
    """End-to-end tests for the primary parse_arguments function."""

    def test_clean_two_countries_korean(self):
        result = parse_arguments("이스라엘 이란")
        assert result["country1"] == "이스라엘"
        assert result["country2"] == "이란"
        assert result["action"] == "default"
        assert result["error"] is None
        assert result["needs_llm_help"] is False

    def test_two_countries_with_trigger(self):
        result = parse_arguments("이스라엘 이란 실행하라")
        assert result["country1"] == "이스라엘"
        assert result["country2"] == "이란"
        assert result["needs_llm_help"] is False

    def test_two_countries_with_context(self):
        result = parse_arguments("이스라엘 이란 전쟁 분석해줘")
        assert result["country1"] == "이스라엘"
        assert result["country2"] == "이란"

    def test_english_country_names(self):
        result = parse_arguments("Israel Iran")
        assert result["country1"] == "이스라엘"
        assert result["country2"] == "이란"
        assert result["needs_llm_help"] is False

    def test_mixed_language(self):
        result = parse_arguments("이스라엘 Iran")
        assert result["country1"] == "이스라엘"
        assert result["country2"] == "이란"

    def test_ukraine_russia(self):
        result = parse_arguments("우크라이나 러시아")
        assert result["country1"] == "우크라이나"
        assert result["country2"] == "러시아"

    def test_multi_word_country_english(self):
        result = parse_arguments("south korea north korea")
        assert result["country1"] == "한국"
        assert result["country2"] == "북한"

    def test_empty_input(self):
        result = parse_arguments("")
        assert result["country1"] is None
        assert result["country2"] is None
        assert result["needs_llm_help"] is True
        assert result["error"] is not None

    def test_no_countries_found(self):
        result = parse_arguments("바나나 사과")
        assert result["country1"] is None
        assert result["needs_llm_help"] is True

    def test_single_country(self):
        result = parse_arguments("이란 전쟁")
        assert result["country1"] == "이란"
        assert result["country2"] is None
        assert result["needs_llm_help"] is True


class TestActionDetermination:
    """Tests for deterministic action classification."""

    def test_default_action(self):
        assert _determine_action("이스라엘 이란") == "default"

    def test_refresh_다시분석(self):
        assert _determine_action("이스라엘 이란 다시 분석") == "refresh"

    def test_refresh_새로수집(self):
        assert _determine_action("새로 수집 이스라엘 이란") == "refresh"

    def test_refresh_업데이트(self):
        assert _determine_action("이스라엘 이란 업데이트") == "refresh"

    def test_cache_다시보여줘(self):
        assert _determine_action("이스라엘 이란 다시 보여줘") == "cache"

    def test_cache_결과확인(self):
        assert _determine_action("결과 확인") == "cache"

    def test_cache_이전결과(self):
        assert _determine_action("이전 결과 이스라엘 이란") == "cache"

    def test_refresh_priority_over_cache(self):
        """'다시 분석' should win over '보여줘' since refresh is checked first."""
        assert _determine_action("다시 분석 보여줘") == "refresh"


class TestTriggerWordStripping:
    """Tests for trigger word removal."""

    def test_strips_실행하라(self):
        result = _strip_trigger_words("이스라엘 이란 실행하라")
        assert "실행하라" not in result
        assert "이스라엘" in result
        assert "이란" in result

    def test_strips_분석해줘(self):
        result = _strip_trigger_words("이스라엘 이란 분석해줘")
        assert "분석해줘" not in result

    def test_strips_전쟁(self):
        result = _strip_trigger_words("이스라엘 이란 전쟁")
        assert "전쟁" not in result

    def test_preserves_country_names(self):
        result = _strip_trigger_words("이스라엘 이란 전쟁 분석해줘 실행하라")
        assert "이스라엘" in result
        assert "이란" in result


class TestCountryExtraction:
    """Tests for deterministic country DB lookup."""

    def test_korean_countries(self):
        result = _extract_countries("이스라엘 이란")
        assert "이스라엘" in result
        assert "이란" in result

    def test_english_countries(self):
        result = _extract_countries("israel iran")
        assert "이스라엘" in result
        assert "이란" in result

    def test_case_insensitive_english(self):
        result = _extract_countries("ISRAEL IRAN")
        assert "이스라엘" in result
        assert "이란" in result

    def test_no_duplicates(self):
        result = _extract_countries("이스라엘 israel 이란 iran")
        assert len(result) == 2

    def test_multi_word_country(self):
        result = _extract_countries("united states china")
        assert "미국" in result
        assert "중국" in result

    def test_unknown_returns_empty(self):
        result = _extract_countries("바나나 사과 포도")
        assert len(result) == 0

    def test_non_state_actors(self):
        """Hamas, Hezbollah, Taliban should be recognized."""
        result = _extract_countries("이스라엘 하마스")
        assert "이스라엘" in result
        assert "하마스" in result


class TestRegionDetection:
    """Tests for region-to-country-pair suggestions."""

    def test_region_중동(self):
        result = parse_arguments("중동 전쟁")
        assert result["region_suggestions"] is not None
        assert len(result["region_suggestions"]) >= 2
        assert result["needs_llm_help"] is True

    def test_region_with_one_country(self):
        result = parse_arguments("중동 이란")
        assert result["country1"] == "이란"
        assert result["region_suggestions"] is not None


class TestEdgeCases:
    """Edge case tests."""

    def test_whitespace_only(self):
        result = parse_arguments("   ")
        assert result["needs_llm_help"] is True

    def test_none_input(self):
        result = parse_arguments("")
        assert result["needs_llm_help"] is True

    def test_country_with_vs(self):
        result = parse_arguments("이스라엘 vs 이란")
        assert result["country1"] == "이스라엘"
        assert result["country2"] == "이란"

    def test_returns_canonical_names(self):
        """Different aliases should resolve to the same canonical name."""
        r1 = parse_arguments("사우디 이란")
        r2 = parse_arguments("사우디아라비아 이란")
        assert r1["country1"] == r2["country1"] == "사우디아라비아"

    def test_deterministic_repeated_calls(self):
        """Same input must ALWAYS produce same output - P1 principle."""
        for _ in range(10):
            result = parse_arguments("이스라엘 이란 실행하라")
            assert result["country1"] == "이스라엘"
            assert result["country2"] == "이란"
            assert result["action"] == "default"
