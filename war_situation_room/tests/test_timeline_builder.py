"""
Tests for war_situation_room/analyzer/timeline_builder.py - Timeline Construction Module.

Validates build_timeline function including date filtering, event type mapping,
priority resolution, sorting, deduplication, and output schema conformance.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest


# ---------------------------------------------------------------------------
# Helper: article factory
# ---------------------------------------------------------------------------

def _article(title, press, published_at,
             url="https://n.news.naver.com/article/001/1", snippet=""):
    """Create a minimal article dict."""
    return {
        "title": title,
        "press": press,
        "published_at": published_at,
        "url": url,
        "snippet": snippet,
    }


# ---------------------------------------------------------------------------
# Tests for return type and event schema
# ---------------------------------------------------------------------------

class TestReturnTypeAndSchema:
    """Tests for the return type and event dict schema."""

    def test_returns_list(self):
        from war_situation_room.analyzer.timeline_builder import build_timeline
        result = build_timeline([], None, "A", "B")
        assert isinstance(result, list)

    def test_each_event_has_8_fields(self):
        """Each event dict must have exactly 8 fields."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article(
                "\ud3ed\uaca9 \ubc1c\uc0dd",  # 폭격 발생
                "PressA",
                "2026-03-01 10:00",
            ),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1

        expected_keys = {"date", "time", "actor", "target", "event_type", "summary", "source", "url"}
        for event in result:
            assert set(event.keys()) == expected_keys, (
                f"Event has keys {set(event.keys())}, expected {expected_keys}"
            )

    def test_empty_input_returns_empty_list(self):
        from war_situation_room.analyzer.timeline_builder import build_timeline
        result = build_timeline([], None, "A", "B")
        assert result == []

    def test_articles_without_event_keywords_produce_empty(self):
        """Articles not containing any EVENT_KEYWORDS should not generate events."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("Weather is nice today", "PressA", "2026-03-01 10:00"),
            _article("Stock market update", "PressB", "2026-03-02 11:00"),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert result == []


# ---------------------------------------------------------------------------
# Tests for date filtering
# ---------------------------------------------------------------------------

class TestDateFiltering:
    """Tests for filtering articles on/after inferred_war_start_date."""

    def test_filters_articles_on_or_after_start_date(self):
        """Only articles on or after the inferred date should be included."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ud3ed\uaca9 \uc804", "PressA", "2026-02-28 10:00",
                     url="https://n.news.naver.com/1"),  # before start -> excluded
            _article("\ud3ed\uaca9 \ub2f9\uc77c", "PressB", "2026-03-01 10:00",
                     url="https://n.news.naver.com/2"),  # on start -> included
            _article("\ud3ed\uaca9 \ud6c4", "PressC", "2026-03-05 10:00",
                     url="https://n.news.naver.com/3"),  # after start -> included
        ]
        result = build_timeline(articles, "2026-03-01", "A", "B")

        dates = [e["date"] for e in result]
        assert "2026-02-28" not in dates
        # At least one event on or after start date
        assert len(result) >= 1
        for event in result:
            assert event["date"] >= "2026-03-01"

    def test_none_inferred_date_uses_all_articles(self):
        """When inferred_date is None, all articles should be used."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ud3ed\uaca9 \uae30\uc0ac", "PressA", "2026-01-15 10:00",
                     url="https://n.news.naver.com/1"),
            _article("\ubbf8\uc0ac\uc77c \uae30\uc0ac", "PressB", "2026-03-15 10:00",
                     url="https://n.news.naver.com/2"),
        ]
        result = build_timeline(articles, None, "A", "B")
        # Both articles contain event keywords and should produce events
        assert len(result) >= 1


# ---------------------------------------------------------------------------
# Tests for event type mapping
# ---------------------------------------------------------------------------

class TestEventTypeMapping:
    """Tests for keyword-to-event-type mapping."""

    def test_bombing_maps_to_attack(self):
        """'폭격' keyword should map to '공격' event type."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ud3ed\uaca9 \ubc1c\uc0dd", "PressA", "2026-03-01 10:00"),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1
        assert result[0]["event_type"] == "\uacf5\uaca9"  # 공격

    def test_counterattack_maps_to_counterattack(self):
        """'반격' keyword should map to '반격' event type."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ubc18\uaca9 \uac1c\uc2dc", "PressA", "2026-03-01 10:00"),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1
        assert result[0]["event_type"] == "\ubc18\uaca9"  # 반격

    def test_shootdown_maps_to_defense(self):
        """'격추' keyword should map to '방어' event type."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ub4dc\ub860 \uaca9\ucd94 \uc131\uacf5",  # 드론 격추 성공
                     "PressA", "2026-03-01 10:00"),
        ]
        result = build_timeline(articles, None, "A", "B")
        # Should have an event. "드론" maps to 공격, "격추" maps to 방어
        # But priority: 공격 > 방어, so it should be 공격
        # Let's test 격추 alone
        articles_only_shootdown = [
            _article("\uaca9\ucd94 \uc131\uacf5", "PressA", "2026-03-01 10:00"),
        ]
        result2 = build_timeline(articles_only_shootdown, None, "A", "B")
        assert len(result2) >= 1
        assert result2[0]["event_type"] == "\ubc29\uc5b4"  # 방어

    def test_engagement_maps_to_other(self):
        """'교전' keyword should map to '기타' event type."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\uad50\uc804 \ubc1c\uc0dd", "PressA", "2026-03-01 10:00"),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1
        assert result[0]["event_type"] == "\uae30\ud0c0"  # 기타


# ---------------------------------------------------------------------------
# Tests for priority resolution
# ---------------------------------------------------------------------------

class TestPriorityResolution:
    """Tests for multi-keyword event type priority."""

    def test_attack_wins_over_counterattack(self):
        """When both '폭격' (attack) and '반격' (counterattack) appear, '공격' wins."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article(
                "\ud3ed\uaca9\uacfc \ubc18\uaca9 \ub3d9\uc2dc \ubc1c\uc0dd",  # 폭격과 반격 동시 발생
                "PressA",
                "2026-03-01 10:00",
            ),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1
        # 공격 > 반격 priority
        assert result[0]["event_type"] == "\uacf5\uaca9"  # 공격

    def test_counterattack_wins_over_defense(self):
        """When both '반격' and '격추' appear, '반격' wins."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article(
                "\ubc18\uaca9\uacfc \uaca9\ucd94 \uc131\uacf5",  # 반격과 격추 성공
                "PressA",
                "2026-03-01 10:00",
            ),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1
        assert result[0]["event_type"] == "\ubc18\uaca9"  # 반격


# ---------------------------------------------------------------------------
# Tests for sorting
# ---------------------------------------------------------------------------

class TestSorting:
    """Tests for event sorting."""

    def test_events_sorted_by_date_ascending(self):
        """Events must be sorted by date in ascending order (oldest first)."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ud3ed\uaca9 C", "PressC", "2026-03-10 10:00",
                     url="https://n.news.naver.com/3"),
            _article("\ubbf8\uc0ac\uc77c A", "PressA", "2026-03-01 10:00",
                     url="https://n.news.naver.com/1"),
            _article("\ub4dc\ub860 B", "PressB", "2026-03-05 10:00",
                     url="https://n.news.naver.com/2"),
        ]
        result = build_timeline(articles, None, "A", "B")
        dates = [e["date"] for e in result]
        assert dates == sorted(dates), "Events must be sorted by date ascending"


# ---------------------------------------------------------------------------
# Tests for summary truncation
# ---------------------------------------------------------------------------

class TestSummaryTruncation:
    """Tests for summary field truncation."""

    def test_summary_max_50_characters(self):
        """summary field must be <= 50 characters."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        long_title = "\ud3ed\uaca9" + " " + "A" * 100  # 폭격 + long text
        articles = [
            _article(long_title, "PressA", "2026-03-01 10:00"),
        ]
        result = build_timeline(articles, None, "A", "B")
        assert len(result) >= 1
        assert len(result[0]["summary"]) <= 50


# ---------------------------------------------------------------------------
# Tests for same-date deduplication
# ---------------------------------------------------------------------------

class TestSameDateDedup:
    """Tests for same-date, same-event-type deduplication."""

    def test_same_date_same_type_keeps_higher_press_count(self):
        """
        When two events share the same date AND event_type,
        keep the one whose source (press) has more articles in raw_articles.
        """
        from war_situation_room.analyzer.timeline_builder import build_timeline

        # PressA has 3 total articles, PressB has 1 total article
        articles = [
            _article("\ud3ed\uaca9 from A1", "PressA", "2026-03-01 10:00",
                     url="https://n.news.naver.com/1"),
            _article("\ud3ed\uaca9 from B", "PressB", "2026-03-01 11:00",
                     url="https://n.news.naver.com/2"),
            _article("other by A2", "PressA", "2026-03-02 10:00",
                     url="https://n.news.naver.com/3"),
            _article("other by A3", "PressA", "2026-03-03 10:00",
                     url="https://n.news.naver.com/4"),
        ]
        result = build_timeline(articles, None, "A", "B")

        # On 2026-03-01 with event_type 공격, two events exist.
        # PressA has 3 articles total, PressB has 1.
        # After dedup, PressA's event should remain.
        events_on_march_01 = [
            e for e in result
            if e["date"] == "2026-03-01" and e["event_type"] == "\uacf5\uaca9"
        ]
        assert len(events_on_march_01) == 1
        assert events_on_march_01[0]["source"] == "PressA"

    def test_different_event_types_on_same_date_not_deduped(self):
        """Events of different types on the same date should NOT be deduped."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            _article("\ud3ed\uaca9 \ubc1c\uc0dd", "PressA", "2026-03-01 10:00",
                     url="https://n.news.naver.com/1"),  # 공격
            _article("\uad50\uc804 \ubc1c\uc0dd", "PressB", "2026-03-01 11:00",
                     url="https://n.news.naver.com/2"),  # 기타
        ]
        result = build_timeline(articles, None, "A", "B")

        # Both should remain since they have different event types
        events_on_march_01 = [e for e in result if e["date"] == "2026-03-01"]
        event_types = {e["event_type"] for e in events_on_march_01}
        assert len(event_types) >= 2
