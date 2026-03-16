"""
Tests for war_situation_room/storage/result_manager.py - Result Storage Module.

Validates check_existing, load_existing, and save_result functions
including atomicity, UTF-8 encoding, idempotency, and path normalization.
"""

import sys
import os
import json
import tempfile
import shutil

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_output_dir(tmp_path, monkeypatch):
    """
    Patch OUTPUT_DIR in config to use a temporary directory so tests
    do not pollute the real filesystem.
    """
    import war_situation_room.config as config
    monkeypatch.setattr(config, "OUTPUT_DIR", str(tmp_path))
    return tmp_path


def _make_sample_data():
    """Return a valid data dict suitable for save_result."""
    return {
        "metadata": {
            "last_run": "2026-03-15T14:30:00",
            "inferred_war_start_date": "2026-03-01",
            "total_articles_collected": 25,
            "queries_used": ["A B \uc804\uc7c1", "A B \uacf5\uaca9", "A B \uad50\uc804"],
            "date_range": {"start": "2026-02-13", "end": "2026-03-15"},
        },
        "raw_articles": [
            {
                "title": "\ud14c\uc2a4\ud2b8 \uae30\uc0ac",  # 테스트 기사
                "press": "\ud55c\uad6d\uc77c\ubcf4",          # 한국일보
                "published_at": "2026-03-01 10:00",
                "url": "https://n.news.naver.com/article/001/123",
                "snippet": "\ud14c\uc2a4\ud2b8 \ub0b4\uc6a9",  # 테스트 내용
            }
        ],
        "timeline": [
            {
                "date": "2026-03-01",
                "time": "10:00",
                "actor": "A",
                "target": "B",
                "event_type": "\uacf5\uaca9",  # 공격
                "summary": "\ud14c\uc2a4\ud2b8 \uae30\uc0ac",
                "source": "\ud55c\uad6d\uc77c\ubcf4",
                "url": "https://n.news.naver.com/article/001/123",
            }
        ],
        "report": "# \uc804\uc7c1\uc0c1\ud669\uc2e4 \ubcf4\uace0\uc11c: A vs B\n\nTest report content.",
    }


# ---------------------------------------------------------------------------
# Tests for check_existing
# ---------------------------------------------------------------------------

class TestCheckExisting:
    """Tests for check_existing function."""

    def test_returns_false_for_nonexistent_directory(self, temp_output_dir):
        from war_situation_room.storage.result_manager import check_existing
        result = check_existing("NonExistent1", "NonExistent2")
        assert result is False

    def test_returns_false_when_dir_exists_but_no_metadata(self, temp_output_dir):
        """Directory exists but metadata.json is missing."""
        from war_situation_room.storage.result_manager import check_existing
        dir_path = temp_output_dir / "X_vs_Y"
        dir_path.mkdir(parents=True)
        result = check_existing("X", "Y")
        assert result is False

    def test_returns_false_when_metadata_is_invalid_json(self, temp_output_dir):
        """metadata.json exists but contains invalid JSON."""
        from war_situation_room.storage.result_manager import check_existing
        dir_path = temp_output_dir / "X_vs_Y"
        dir_path.mkdir(parents=True)
        metadata_path = dir_path / "metadata.json"
        metadata_path.write_text("not valid json {{{", encoding="utf-8")
        result = check_existing("X", "Y")
        assert result is False

    def test_returns_false_when_metadata_missing_required_keys(self, temp_output_dir):
        """metadata.json is valid JSON but missing required keys."""
        from war_situation_room.storage.result_manager import check_existing
        dir_path = temp_output_dir / "X_vs_Y"
        dir_path.mkdir(parents=True)
        metadata_path = dir_path / "metadata.json"
        # Missing several required keys
        incomplete = {"last_run": "2026-03-15T14:30:00"}
        metadata_path.write_text(json.dumps(incomplete), encoding="utf-8")
        result = check_existing("X", "Y")
        assert result is False

    def test_returns_true_when_metadata_is_valid(self, temp_output_dir):
        """metadata.json exists, is valid JSON, and has all required keys."""
        from war_situation_room.storage.result_manager import check_existing
        dir_path = temp_output_dir / "X_vs_Y"
        dir_path.mkdir(parents=True)
        metadata = {
            "last_run": "2026-03-15T14:30:00",
            "inferred_war_start_date": "2026-03-01",
            "total_articles_collected": 25,
            "queries_used": [],
            "date_range": {"start": "2026-02-13", "end": "2026-03-15"},
        }
        metadata_path = dir_path / "metadata.json"
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        result = check_existing("X", "Y")
        assert result is True


# ---------------------------------------------------------------------------
# Tests for load_existing
# ---------------------------------------------------------------------------

class TestLoadExisting:
    """Tests for load_existing function."""

    def test_load_existing_returns_dict_with_4_keys(self, temp_output_dir):
        """load_existing must return a dict with keys: metadata, raw_articles, timeline, report."""
        from war_situation_room.storage.result_manager import save_result, load_existing

        data = _make_sample_data()
        save_result("A", "B", data)
        loaded = load_existing("A", "B")

        assert isinstance(loaded, dict)
        assert set(loaded.keys()) == {"metadata", "raw_articles", "timeline", "report"}

    def test_load_existing_metadata_matches_saved(self, temp_output_dir):
        from war_situation_room.storage.result_manager import save_result, load_existing

        data = _make_sample_data()
        save_result("A", "B", data)
        loaded = load_existing("A", "B")

        assert loaded["metadata"]["last_run"] == data["metadata"]["last_run"]
        assert loaded["metadata"]["total_articles_collected"] == data["metadata"]["total_articles_collected"]

    def test_load_existing_report_is_string(self, temp_output_dir):
        from war_situation_room.storage.result_manager import save_result, load_existing

        data = _make_sample_data()
        save_result("A", "B", data)
        loaded = load_existing("A", "B")

        assert isinstance(loaded["report"], str)
        assert len(loaded["report"]) > 0


# ---------------------------------------------------------------------------
# Tests for save_result
# ---------------------------------------------------------------------------

class TestSaveResult:
    """Tests for save_result function."""

    def test_save_result_creates_4_files(self, temp_output_dir):
        """save_result must create exactly 4 files in output/{c1}_vs_{c2}/."""
        from war_situation_room.storage.result_manager import save_result

        data = _make_sample_data()
        save_result("Alpha", "Beta", data)

        output_dir = temp_output_dir / "Alpha_vs_Beta"
        assert output_dir.is_dir()

        expected_files = {"metadata.json", "raw_articles.json", "timeline.json", "report.md"}
        actual_files = {f.name for f in output_dir.iterdir()}
        assert expected_files.issubset(actual_files)

    def test_save_result_uses_utf8_encoding(self, temp_output_dir):
        """All saved files must be valid UTF-8 with Korean content preserved."""
        from war_situation_room.storage.result_manager import save_result

        data = _make_sample_data()
        save_result("A", "B", data)

        output_dir = temp_output_dir / "A_vs_B"

        # Read metadata.json and verify Korean content is preserved
        with open(output_dir / "metadata.json", "r", encoding="utf-8") as f:
            metadata = json.load(f)
        # The queries_used should contain Korean characters
        assert any("\uc804\uc7c1" in q for q in metadata["queries_used"])  # 전쟁

        # Read raw_articles.json and verify Korean content
        with open(output_dir / "raw_articles.json", "r", encoding="utf-8") as f:
            articles = json.load(f)
        assert articles[0]["title"] == "\ud14c\uc2a4\ud2b8 \uae30\uc0ac"  # 테스트 기사

    def test_save_result_idempotent(self, temp_output_dir):
        """Calling save_result twice with the same data must not crash."""
        from war_situation_room.storage.result_manager import save_result

        data = _make_sample_data()
        save_result("A", "B", data)
        # Second call should overwrite cleanly
        save_result("A", "B", data)

        output_dir = temp_output_dir / "A_vs_B"
        assert output_dir.is_dir()
        expected_files = {"metadata.json", "raw_articles.json", "timeline.json", "report.md"}
        actual_files = {f.name for f in output_dir.iterdir()}
        assert expected_files.issubset(actual_files)

    def test_save_result_atomic_no_corrupt_on_partial_failure(self, temp_output_dir, monkeypatch):
        """
        If a write fails mid-way, the original data must not be corrupted.
        We first save valid data, then attempt a save that will fail,
        and verify the original data is still intact.
        """
        from war_situation_room.storage.result_manager import save_result, load_existing

        # First: save valid data
        original_data = _make_sample_data()
        save_result("A", "B", original_data)

        # Second: attempt save with bad data that will cause a write error
        bad_data = {
            "metadata": {"last_run": "BAD"},
            "raw_articles": object(),  # not JSON-serializable
            "timeline": [],
            "report": "bad report",
        }
        with pytest.raises((TypeError, OSError)):
            save_result("A", "B", bad_data)

        # Verify original data is still intact
        loaded = load_existing("A", "B")
        assert loaded["metadata"]["last_run"] == original_data["metadata"]["last_run"]

    def test_save_result_handles_korean_country_names(self, temp_output_dir):
        """Korean country names in the directory path must work correctly."""
        from war_situation_room.storage.result_manager import save_result, check_existing

        data = _make_sample_data()
        c1 = "\uc774\uc2a4\ub77c\uc5d8"  # 이스라엘
        c2 = "\uc774\ub780"              # 이란
        save_result(c1, c2, data)

        assert check_existing(c1, c2) is True

        output_dir = temp_output_dir / f"{c1}_vs_{c2}"
        assert output_dir.is_dir()

    def test_save_result_directory_path_format(self, temp_output_dir):
        """Output directory must follow output/{c1}_vs_{c2}/ pattern."""
        from war_situation_room.storage.result_manager import save_result

        data = _make_sample_data()
        save_result("USA", "China", data)

        expected_dir = temp_output_dir / "USA_vs_China"
        assert expected_dir.is_dir()

    def test_save_result_metadata_json_content(self, temp_output_dir):
        """metadata.json must contain all 5 required fields."""
        from war_situation_room.storage.result_manager import save_result

        data = _make_sample_data()
        save_result("A", "B", data)

        output_dir = temp_output_dir / "A_vs_B"
        with open(output_dir / "metadata.json", "r", encoding="utf-8") as f:
            metadata = json.load(f)

        required_keys = {
            "last_run",
            "inferred_war_start_date",
            "total_articles_collected",
            "queries_used",
            "date_range",
        }
        assert required_keys.issubset(set(metadata.keys()))
