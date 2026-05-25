"""Tests for src/parser.py."""

from datetime import datetime

import pytest

from parser import LogEntry, parse_file, parse_line

# ---------------------------------------------------------------------------
# Fixtures / constants
# ---------------------------------------------------------------------------

VALID_ERROR = "2024-01-15 10:23:45,123 - ERROR - src.module - Connection failed"
VALID_INFO = "2024-01-15 08:00:00,000 - INFO - app.startup - Application started"
INVALID_LINE = "This is not a log line at all"
EMPTY_LINE = ""
WHITESPACE_LINE = "   "


# ---------------------------------------------------------------------------
# parse_line
# ---------------------------------------------------------------------------


class TestParseLine:
    def test_returns_log_entry_for_valid_line(self):
        assert isinstance(parse_line(VALID_ERROR), LogEntry)

    def test_level_extracted_correctly(self):
        assert parse_line(VALID_ERROR).level == "ERROR"

    def test_source_extracted_correctly(self):
        assert parse_line(VALID_ERROR).source == "src.module"

    def test_message_extracted_correctly(self):
        assert parse_line(VALID_ERROR).message == "Connection failed"

    def test_timestamp_is_datetime(self):
        entry = parse_line(VALID_ERROR)
        assert isinstance(entry.timestamp, datetime)

    def test_timestamp_values(self):
        entry = parse_line(VALID_ERROR)
        assert entry.timestamp.year == 2024
        assert entry.timestamp.month == 1
        assert entry.timestamp.day == 15
        assert entry.timestamp.hour == 10
        assert entry.timestamp.minute == 23

    def test_invalid_line_returns_none(self):
        assert parse_line(INVALID_LINE) is None

    def test_empty_line_returns_none(self):
        assert parse_line(EMPTY_LINE) is None

    def test_whitespace_line_returns_none(self):
        assert parse_line(WHITESPACE_LINE) is None

    @pytest.mark.parametrize(
        "level",
        ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    )
    def test_all_levels_parsed(self, level):
        line = f"2024-03-01 12:00:00,000 - {level} - mod - msg"
        entry = parse_line(line)
        assert entry is not None
        assert entry.level == level

    def test_raw_field_equals_input_stripped(self):
        entry = parse_line(VALID_ERROR + "\n")
        assert entry.raw == VALID_ERROR


# ---------------------------------------------------------------------------
# parse_file
# ---------------------------------------------------------------------------


class TestParseFile:
    def test_nonexistent_file_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            list(parse_file(tmp_path / "ghost.log"))

    def test_empty_file_yields_no_entries(self, tmp_path):
        f = tmp_path / "empty.log"
        f.write_text("", encoding="utf-8")
        assert list(parse_file(f)) == []

    def test_valid_file_yields_correct_count(self, tmp_path):
        f = tmp_path / "valid.log"
        f.write_text(
            "2024-01-01 00:00:00,000 - INFO - app - start\n"
            "2024-01-01 00:00:01,000 - ERROR - app - boom\n",
            encoding="utf-8",
        )
        entries = list(parse_file(f))
        assert len(entries) == 2

    def test_invalid_lines_are_skipped(self, tmp_path):
        f = tmp_path / "mixed.log"
        f.write_text(
            "2024-01-01 00:00:00,000 - INFO - app - ok\n"
            "garbage line\n"
            "2024-01-01 00:00:01,000 - ERROR - app - fail\n",
            encoding="utf-8",
        )
        entries = list(parse_file(f))
        assert len(entries) == 2

    def test_accepts_path_object(self, tmp_path):
        f = tmp_path / "path.log"
        f.write_text(
            "2024-01-01 00:00:00,000 - DEBUG - x - y\n",
            encoding="utf-8",
        )
        entries = list(parse_file(f))
        assert len(entries) == 1
