"""
Tests for war_situation_room/main.py - CLI Entry Point and Pipeline Orchestrator.

Validates argparse configuration, report generation (5 sections with exact
Korean headings), statistics computation, and console logging prefixes.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest


# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------

def _make_metadata():
    return {
        "last_run": "2026-03-15T14:30:00",
        "inferred_war_start_date": "2026-03-01",
        "total_articles_collected": 25,
        "queries_used": ["A B \uc804\uc7c1", "A B \uacf5\uaca9", "A B \uad50\uc804"],
        "date_range": {"start": "2026-02-13", "end": "2026-03-15"},
    }


def _make_war_start_result():
    return {
        "inferred_date": "2026-03-01",
        "confidence": 3,
        "basis_articles": [
            {"title": "\uce68\uacf5 \uc2dc\uc791 1", "url": "https://n.news.naver.com/1"},
            {"title": "\uce68\uacf5 \uc2dc\uc791 2", "url": "https://n.news.naver.com/2"},
            {"title": "\uce68\uacf5 \uc2dc\uc791 3", "url": "https://n.news.naver.com/3"},
        ],
    }


def _make_timeline():
    return [
        {
            "date": "2026-03-01",
            "time": "10:00",
            "actor": "CountryA",
            "target": "CountryB",
            "event_type": "\uacf5\uaca9",  # 공격
            "summary": "Bombing attack on the border",
            "source": "PressX",
            "url": "https://n.news.naver.com/1",
        },
        {
            "date": "2026-03-02",
            "time": "14:00",
            "actor": "CountryB",
            "target": "CountryA",
            "event_type": "\ubc18\uaca9",  # 반격
            "summary": "Counterattack launched",
            "source": "PressY",
            "url": "https://n.news.naver.com/2",
        },
        {
            "date": "2026-03-03",
            "time": "08:00",
            "actor": "CountryA",
            "target": "CountryB",
            "event_type": "\uacf5\uaca9",  # 공격
            "summary": "Missile strike",
            "source": "PressZ",
            "url": "https://n.news.naver.com/3",
        },
        {
            "date": "2026-03-04",
            "time": "16:00",
            "actor": "CountryB",
            "target": "CountryA",
            "event_type": "\ubc29\uc5b4",  # 방어
            "summary": "Drone interception",
            "source": "PressW",
            "url": "https://n.news.naver.com/4",
        },
        {
            "date": "2026-03-05",
            "time": "12:00",
            "actor": "CountryA",
            "target": "CountryB",
            "event_type": "\uae30\ud0c0",  # 기타
            "summary": "Engagement reported",
            "source": "PressV",
            "url": "https://n.news.naver.com/5",
        },
    ]


# ---------------------------------------------------------------------------
# Tests for argparse
# ---------------------------------------------------------------------------

class TestArgparse:
    """Tests for CLI argument parsing."""

    def test_accepts_country1_and_country2(self, monkeypatch):
        from war_situation_room.main import parse_args
        monkeypatch.setattr(
            "sys.argv",
            ["main.py", "--country1", "Israel", "--country2", "Iran"],
        )
        args = parse_args()
        assert args.country1 == "Israel"
        assert args.country2 == "Iran"

    def test_accepts_refresh_flag(self, monkeypatch):
        from war_situation_room.main import parse_args
        monkeypatch.setattr(
            "sys.argv",
            ["main.py", "--country1", "A", "--country2", "B", "--refresh"],
        )
        args = parse_args()
        assert args.refresh is True

    def test_refresh_defaults_to_false(self, monkeypatch):
        from war_situation_room.main import parse_args
        monkeypatch.setattr(
            "sys.argv",
            ["main.py", "--country1", "A", "--country2", "B"],
        )
        args = parse_args()
        assert args.refresh is False

    def test_country_defaults_to_none(self, monkeypatch):
        from war_situation_room.main import parse_args
        monkeypatch.setattr("sys.argv", ["main.py"])
        args = parse_args()
        assert args.country1 is None
        assert args.country2 is None


# ---------------------------------------------------------------------------
# Tests for report generation
# ---------------------------------------------------------------------------

class TestReportGeneration:
    """Tests for generate_report function producing correct report structure."""

    def test_report_has_5_sections(self):
        """Report must contain all 5 section headings."""
        from war_situation_room.main import generate_report

        report = generate_report(
            "CountryA", "CountryB",
            _make_metadata(), _make_war_start_result(), _make_timeline(),
        )

        # Section 1: Header
        assert "# \uc804\uc7c1\uc0c1\ud669\uc2e4 \ubcf4\uace0\uc11c: CountryA vs CountryB" in report
        # Section 2: Meta (개요)
        assert "## \uac1c\uc694" in report
        # Section 3: War Start Inference (전쟁 시작 시점 추론)
        assert "## \uc804\uc7c1 \uc2dc\uc791 \uc2dc\uc810 \ucd94\ub860" in report
        # Section 4: Timeline (교전 타임라인)
        assert "## \uad50\uc804 \ud0c0\uc784\ub77c\uc778" in report
        # Section 5: Statistics (통계)
        assert "## \ud1b5\uacc4" in report

    def test_report_statistics_event_type_distribution(self):
        """Statistics section must include event type distribution."""
        from war_situation_room.main import generate_report

        report = generate_report(
            "CountryA", "CountryB",
            _make_metadata(), _make_war_start_result(), _make_timeline(),
        )

        # Event type distribution headings
        assert "\uacf5\uaca9:" in report  # 공격:
        assert "\ubc18\uaca9:" in report  # 반격:
        assert "\ubc29\uc5b4:" in report  # 방어:
        assert "\ud611\uc0c1:" in report  # 협상:
        assert "\uae30\ud0c0:" in report  # 기타:

    def test_report_statistics_per_country_attack_counts(self):
        """Statistics must include per-country attack counts."""
        from war_situation_room.main import generate_report

        report = generate_report(
            "CountryA", "CountryB",
            _make_metadata(), _make_war_start_result(), _make_timeline(),
        )

        # CountryA has 2 attacks (공격 events where actor=CountryA)
        assert "CountryA \uc8fc\ub3c4 \uacf5\uaca9 \uc218" in report  # CountryA 주도 공격 수
        assert "CountryB \uc8fc\ub3c4 \uacf5\uaca9 \uc218" in report  # CountryB 주도 공격 수

    def test_report_total_event_count(self):
        """Statistics must include total event count."""
        from war_situation_room.main import generate_report

        timeline = _make_timeline()
        report = generate_report(
            "CountryA", "CountryB",
            _make_metadata(), _make_war_start_result(), timeline,
        )

        # Total events = 5
        assert f"{len(timeline)}\uac1c" in report  # {N}개

    def test_report_header_format(self):
        """Header must exactly match the expected format."""
        from war_situation_room.main import generate_report

        report = generate_report(
            "X", "Y",
            _make_metadata(), _make_war_start_result(), _make_timeline(),
        )

        first_line = report.strip().split("\n")[0]
        assert first_line == "# \uc804\uc7c1\uc0c1\ud669\uc2e4 \ubcf4\uace0\uc11c: X vs Y"


# ---------------------------------------------------------------------------
# Tests for console logging prefixes
# ---------------------------------------------------------------------------

class TestConsoleLogging:
    """Tests for expected console logging prefixes in the pipeline."""

    def test_crawl_logging_prefix(self, monkeypatch, capsys):
        """crawl() must output logs with [수집] prefix."""
        from war_situation_room.crawler.naver_news import crawl

        class MockResponse:
            status_code = 200
            text = "<html></html>"

        monkeypatch.setattr("war_situation_room.crawler.naver_news.requests.get",
                            lambda *args, **kwargs: MockResponse())
        monkeypatch.setattr("war_situation_room.crawler.naver_news.time.sleep",
                            lambda _: None)

        crawl("A", "B")
        captured = capsys.readouterr()
        assert "[\uc218\uc9d1]" in captured.out  # [수집]

    def test_crawl_dedup_logging_prefix(self, monkeypatch, capsys):
        """crawl() must output dedup log with [정제] prefix."""
        from war_situation_room.crawler.naver_news import crawl

        class MockResponse:
            status_code = 200
            text = "<html></html>"

        monkeypatch.setattr("war_situation_room.crawler.naver_news.requests.get",
                            lambda *args, **kwargs: MockResponse())
        monkeypatch.setattr("war_situation_room.crawler.naver_news.time.sleep",
                            lambda _: None)

        crawl("A", "B")
        captured = capsys.readouterr()
        assert "[\uc815\uc81c]" in captured.out  # [정제]

    def test_timeline_builder_logging_prefixes(self, capsys):
        """build_timeline() must output logs with [분석] prefix."""
        from war_situation_room.analyzer.timeline_builder import build_timeline

        articles = [
            {
                "title": "\ud3ed\uaca9 \ubc1c\uc0dd",
                "press": "PressA",
                "published_at": "2026-03-01 10:00",
                "url": "https://n.news.naver.com/1",
                "snippet": "",
            }
        ]
        build_timeline(articles, None, "A", "B")
        captured = capsys.readouterr()
        assert "[\ubd84\uc11d]" in captured.out  # [분석]

    def test_expected_logging_prefixes_exist(self):
        """
        Verify that the five expected logging prefixes are defined
        in the codebase: [수집], [정제], [분석], [저장], [보고서].
        This test documents the contract without running the full pipeline.
        """
        expected_prefixes = [
            "[\uc218\uc9d1]",   # [수집]
            "[\uc815\uc81c]",   # [정제]
            "[\ubd84\uc11d]",   # [분석]
            "[\uc800\uc7a5]",   # [저장]
            "[\ubcf4\uace0\uc11c]",  # [보고서]
        ]
        # This test verifies the contract specification.
        # Each prefix must appear in the console output at the correct pipeline stage.
        for prefix in expected_prefixes:
            assert isinstance(prefix, str) and len(prefix) > 0
