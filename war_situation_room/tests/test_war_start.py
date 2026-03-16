"""
Tests for war_situation_room/analyzer/war_start.py - War Start Date Inference Module.

Validates infer_war_start function including keyword filtering, press counting,
tie-breaking, zero-match edge cases, and output schema conformance.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest


# ---------------------------------------------------------------------------
# Helper: article factory
# ---------------------------------------------------------------------------

def _article(title, press, published_at, url="https://n.news.naver.com/article/001/1", snippet=""):
    """Create a minimal article dict."""
    return {
        "title": title,
        "press": press,
        "published_at": published_at,
        "url": url,
        "snippet": snippet,
    }


# ---------------------------------------------------------------------------
# Tests for infer_war_start
# ---------------------------------------------------------------------------

class TestInferWarStartReturnSchema:
    """Tests for the return value schema of infer_war_start."""

    def test_returns_dict_with_3_keys(self):
        """Return value must be a dict with keys: inferred_date, confidence, basis_articles."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5 \uc2dc\uc791", "A\uc5b8\ub860", "2026-03-01 10:00"),
        ]
        result = infer_war_start(articles)

        assert isinstance(result, dict)
        assert set(result.keys()) == {"inferred_date", "confidence", "basis_articles"}

    def test_inferred_date_is_yyyy_mm_dd_format(self):
        """inferred_date must be a string in YYYY-MM-DD format."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5 \ubc1c\uc0dd", "A\uc5b8\ub860", "2026-03-05 14:30"),
        ]
        result = infer_war_start(articles)

        date_str = result["inferred_date"]
        assert date_str is not None
        assert len(date_str) == 10
        assert date_str[4] == "-"
        assert date_str[7] == "-"

    def test_confidence_is_integer(self):
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5 \ubc1c\uc0dd", "A\uc5b8\ub860", "2026-03-05 14:30"),
        ]
        result = infer_war_start(articles)
        assert isinstance(result["confidence"], int)

    def test_basis_articles_is_list(self):
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5 \ubc1c\uc0dd", "A\uc5b8\ub860", "2026-03-05 14:30"),
        ]
        result = infer_war_start(articles)
        assert isinstance(result["basis_articles"], list)


class TestKeywordFiltering:
    """Tests for keyword-based article filtering."""

    def test_filters_by_war_start_keywords_in_title(self):
        """Articles containing WAR_START_KEYWORDS in title should be matched."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5 \uc18c\uc2dd", "PressA", "2026-03-01 10:00"),    # 침공 in title -> match
            _article("\ub0a0\uc528 \ub9d1\uc74c", "PressB", "2026-03-01 11:00"),    # no keyword -> no match
        ]
        result = infer_war_start(articles)
        assert result["inferred_date"] is not None
        assert result["confidence"] >= 1

    def test_filters_by_war_start_keywords_in_snippet(self):
        """Articles with keyword in snippet (not title) should still match."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article(
                "Regular Title",
                "PressA",
                "2026-03-02 10:00",
                snippet="\uc120\uc804\ud3ec\uace0\ub97c \ud588\ub2e4",  # 선전포고를 했다
            ),
        ]
        result = infer_war_start(articles)
        assert result["inferred_date"] == "2026-03-02"


class TestPressCountAndDateSelection:
    """Tests for unique press counting and date selection logic."""

    def test_counts_unique_press_per_date(self):
        """Confidence should equal the number of unique press sources on the selected date."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5", "PressA", "2026-03-01 10:00",
                     url="https://n.news.naver.com/1"),
            _article("\uce68\uacf5", "PressB", "2026-03-01 11:00",
                     url="https://n.news.naver.com/2"),
            _article("\uce68\uacf5", "PressA", "2026-03-01 12:00",
                     url="https://n.news.naver.com/3"),  # duplicate press
        ]
        result = infer_war_start(articles)
        # 2 unique press sources (PressA, PressB) on 2026-03-01
        assert result["confidence"] == 2

    def test_selects_date_with_highest_press_count(self):
        """The date with the most unique publishers should be selected."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            # March 1: 1 press
            _article("\uce68\uacf5", "PressA", "2026-03-01 10:00",
                     url="https://n.news.naver.com/1"),
            # March 5: 3 press sources
            _article("\uc804\uba74\uc804", "PressX", "2026-03-05 10:00",
                     url="https://n.news.naver.com/2"),
            _article("\uc804\uba74\uc804", "PressY", "2026-03-05 11:00",
                     url="https://n.news.naver.com/3"),
            _article("\uc804\uba74\uc804", "PressZ", "2026-03-05 12:00",
                     url="https://n.news.naver.com/4"),
        ]
        result = infer_war_start(articles)
        assert result["inferred_date"] == "2026-03-05"
        assert result["confidence"] == 3

    def test_tie_breaking_selects_earliest_date(self):
        """When multiple dates have the same press count, pick the EARLIEST."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            # March 10: 2 press
            _article("\uce68\uacf5", "PressA", "2026-03-10 10:00",
                     url="https://n.news.naver.com/1"),
            _article("\uce68\uacf5", "PressB", "2026-03-10 11:00",
                     url="https://n.news.naver.com/2"),
            # March 5: 2 press (same count, earlier date)
            _article("\uc804\uba74\uc804", "PressC", "2026-03-05 10:00",
                     url="https://n.news.naver.com/3"),
            _article("\uc804\uba74\uc804", "PressD", "2026-03-05 11:00",
                     url="https://n.news.naver.com/4"),
        ]
        result = infer_war_start(articles)
        # Both dates have 2 press, but March 5 is earlier
        assert result["inferred_date"] == "2026-03-05"


class TestZeroMatchCase:
    """Tests for the zero-match edge case."""

    def test_zero_match_returns_none_date(self):
        """When no articles match any keyword, inferred_date should be None."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("Unrelated weather news", "PressA", "2026-03-01 10:00"),
            _article("Sports results today", "PressB", "2026-03-02 11:00"),
        ]
        result = infer_war_start(articles)
        assert result["inferred_date"] is None

    def test_zero_match_returns_confidence_0(self):
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("No keywords here", "PressA", "2026-03-01 10:00"),
        ]
        result = infer_war_start(articles)
        assert result["confidence"] == 0

    def test_zero_match_returns_empty_basis_articles(self):
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("No keywords here", "PressA", "2026-03-01 10:00"),
        ]
        result = infer_war_start(articles)
        assert result["basis_articles"] == []

    def test_empty_input_returns_zero_match(self):
        """Empty list input should return zero-match result."""
        from war_situation_room.analyzer.war_start import infer_war_start

        result = infer_war_start([])
        assert result == {
            "inferred_date": None,
            "confidence": 0,
            "basis_articles": [],
        }


class TestBasisArticlesCap:
    """Tests for the basis_articles max-5 cap."""

    def test_basis_articles_max_5_items(self):
        """basis_articles should contain at most 5 items even if more match."""
        from war_situation_room.analyzer.war_start import infer_war_start

        # Create 10 articles on the same date, all matching keywords
        articles = [
            _article(
                f"\uce68\uacf5 \uae30\uc0ac {i}",
                f"Press{i}",
                "2026-03-01 10:00",
                url=f"https://n.news.naver.com/article/00{i}/1",
            )
            for i in range(10)
        ]
        result = infer_war_start(articles)
        assert len(result["basis_articles"]) <= 5

    def test_basis_articles_contain_title_and_url(self):
        """Each basis article must have 'title' and 'url' keys."""
        from war_situation_room.analyzer.war_start import infer_war_start

        articles = [
            _article("\uce68\uacf5 \ubc1c\uc0dd", "PressA", "2026-03-01 10:00"),
        ]
        result = infer_war_start(articles)
        for ba in result["basis_articles"]:
            assert "title" in ba
            assert "url" in ba
