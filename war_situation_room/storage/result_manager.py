"""
Result storage module for the War Situation Room project.

Provides functions to check, load, and save analysis results
for country pairs. All file I/O uses encoding='utf-8'.
Saves are atomic: all 4 files are written to a temp directory
first, then swapped into place to prevent partial failures.
"""

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import war_situation_room.config as config


# ---------------------------------------------------------------------------
# Internal Helper
# ---------------------------------------------------------------------------

def _get_output_dir(c1: str, c2: str) -> Path:
    """
    Construct the output directory path for a country pair.

    Args:
        c1: First country name.
        c2: Second country name.

    Returns:
        Path object pointing to output/{c1}_vs_{c2}/.
    """
    return Path(config.OUTPUT_DIR) / f"{c1}_vs_{c2}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def find_existing_pair(c1: str, c2: str) -> tuple[str, str] | None:
    """Check both orderings of a country pair for existing results.

    Handles country pair normalization deterministically:
    checks {c1}_vs_{c2} and {c2}_vs_{c1} directories.
    If both exist, returns the one with the more recent last_run timestamp.

    Args:
        c1: First country name.
        c2: Second country name.

    Returns:
        (canonical_c1, canonical_c2) tuple if found, None if neither exists.
    """
    dir_fwd = _get_output_dir(c1, c2)
    dir_rev = _get_output_dir(c2, c1)

    fwd_exists = (dir_fwd / "metadata.json").is_file()
    rev_exists = (dir_rev / "metadata.json").is_file()

    if fwd_exists and rev_exists:
        # Both exist - compare last_run timestamps
        try:
            with open(dir_fwd / "metadata.json", 'r', encoding='utf-8') as f:
                fwd_meta = json.load(f)
            with open(dir_rev / "metadata.json", 'r', encoding='utf-8') as f:
                rev_meta = json.load(f)
            fwd_time = fwd_meta.get("last_run", "")
            rev_time = rev_meta.get("last_run", "")
            if rev_time > fwd_time:
                return (c2, c1)
        except (json.JSONDecodeError, OSError):
            pass
        return (c1, c2)
    elif fwd_exists:
        return (c1, c2)
    elif rev_exists:
        return (c2, c1)
    else:
        return None


def check_existing(c1: str, c2: str) -> bool:
    """
    Check if valid prior results exist for a country pair.

    Validates that the output directory exists, metadata.json is present
    and parseable as JSON, and contains all 5 required keys.

    Args:
        c1: First country name.
        c2: Second country name.

    Returns:
        True if valid results exist, False otherwise.
    """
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
    required_keys = {
        "last_run",
        "inferred_war_start_date",
        "total_articles_collected",
        "queries_used",
        "date_range",
    }
    if not required_keys.issubset(metadata.keys()):
        return False

    return True


def load_existing(c1: str, c2: str) -> dict:
    """
    Load all existing results for a country pair.

    Reads the 4 result files (metadata.json, raw_articles.json,
    timeline.json, report.md) and returns them in a single dict.

    Args:
        c1: First country name.
        c2: Second country name.

    Returns:
        Dict with keys:
            "metadata": dict (parsed metadata.json)
            "raw_articles": list[dict] (parsed raw_articles.json)
            "timeline": list[dict] (parsed timeline.json)
            "report": str (raw text of report.md)

    Raises:
        FileNotFoundError: If any required file is missing.
        json.JSONDecodeError: If any JSON file is malformed.
    """
    dir_path = _get_output_dir(c1, c2)

    result: dict = {}

    # Load JSON files
    for key, filename in [
        ("metadata", "metadata.json"),
        ("raw_articles", "raw_articles.json"),
        ("timeline", "timeline.json"),
    ]:
        file_path = dir_path / filename
        with open(file_path, "r", encoding="utf-8") as f:
            result[key] = json.load(f)

    # Load report.md as plain text
    report_path = dir_path / "report.md"
    with open(report_path, "r", encoding="utf-8") as f:
        result["report"] = f.read()

    return result


def save_result(c1: str, c2: str, data: dict) -> None:
    """
    Save all 4 result files atomically. No partial failures allowed.

    Strategy:
        1. Create a temporary directory on the same filesystem.
        2. Write all 4 files into the temp directory.
        3. If the target directory exists, rename it to a backup.
        4. Rename the temp directory to the target name.
        5. Delete the backup directory.
        6. On any failure after backup rename, restore the backup.

    Args:
        c1: First country name.
        c2: Second country name.
        data: Dict with keys:
            "metadata": dict -> written as metadata.json
            "raw_articles": list[dict] -> written as raw_articles.json
            "timeline": list[dict] -> written as timeline.json
            "report": str -> written as report.md

    Raises:
        TypeError: If data contains non-serializable objects.
        OSError: On filesystem errors, with Korean message.
    """
    target_dir = _get_output_dir(c1, c2)
    parent_dir = target_dir.parent

    # Ensure parent directory exists
    parent_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Create temp directory in same parent (same filesystem for atomic rename)
    temp_dir = Path(
        tempfile.mkdtemp(dir=str(parent_dir), prefix=f".tmp_{c1}_vs_{c2}_")
    )
    backup_dir: Path | None = None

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
            backup_dir = target_dir.with_name(
                f".backup_{c1}_vs_{c2}_{int(datetime.now().timestamp())}"
            )
            # Use shutil.move for cross-device compatibility on Windows
            shutil.move(str(target_dir), str(backup_dir))

        # Step 4: Rename temp to target
        shutil.move(str(temp_dir), str(target_dir))

        # Step 5: Delete backup if exists
        if backup_dir and backup_dir.exists():
            shutil.rmtree(str(backup_dir))

    except Exception as e:
        # ROLLBACK: Restore backup if it exists
        if backup_dir and backup_dir.exists() and not target_dir.exists():
            shutil.move(str(backup_dir), str(target_dir))

        # Clean up temp dir if it still exists
        if temp_dir.exists():
            shutil.rmtree(str(temp_dir))

        raise type(e)(str(e)) from e
