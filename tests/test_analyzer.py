"""Tests for src/analyzer.py."""

from datetime import datetime, timedelta

from analyzer import (
    check_threshold,
    count_by_level,
    count_by_source,
    entries_to_dataframe,
    get_errors,
    top_error_messages,
)
from parser import LogEntry

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_BASE_TIME = datetime(2024, 6, 1, 9, 0, 0)


def _entry(level: str, message: str = "msg", source: str = "app", offset_s: int = 0):
    return LogEntry(
        timestamp=_BASE_TIME + timedelta(seconds=offset_s),
        level=level,
        source=source,
        message=message,
        raw="",
    )


SAMPLE = [
    _entry("INFO", "start", "app.main", 0),
    _entry("DEBUG", "verbose", "app.db", 1),
    _entry("WARNING", "slow query", "app.db", 2),
    _entry("ERROR", "conn timeout", "app.net", 3),
    _entry("ERROR", "conn timeout", "app.net", 4),
    _entry("CRITICAL", "disk full", "app.io", 5),
]

# ---------------------------------------------------------------------------
# entries_to_dataframe
# ---------------------------------------------------------------------------


class TestEntriesToDataframe:
    def test_correct_row_count(self):
        df = entries_to_dataframe(SAMPLE)
        assert len(df) == len(SAMPLE)

    def test_required_columns_present(self):
        df = entries_to_dataframe(SAMPLE)
        assert {"timestamp", "level", "source", "message"}.issubset(df.columns)

    def test_empty_input_returns_empty_df(self):
        df = entries_to_dataframe([])
        assert df.empty

    def test_sorted_by_timestamp(self):
        shuffled = SAMPLE[::-1]
        df = entries_to_dataframe(shuffled)
        assert list(df["timestamp"]) == sorted(df["timestamp"])


# ---------------------------------------------------------------------------
# count_by_level
# ---------------------------------------------------------------------------


class TestCountByLevel:
    def test_error_count(self):
        df = entries_to_dataframe(SAMPLE)
        counts = count_by_level(df)
        assert counts["ERROR"] == 2

    def test_info_count(self):
        df = entries_to_dataframe(SAMPLE)
        counts = count_by_level(df)
        assert counts["INFO"] == 1

    def test_missing_level_is_zero(self):
        df = entries_to_dataframe(SAMPLE)
        counts = count_by_level(df)
        assert counts.get("NONEXISTENT", 0) == 0

    def test_total_matches_entry_count(self):
        df = entries_to_dataframe(SAMPLE)
        counts = count_by_level(df)
        assert sum(counts.values()) == len(SAMPLE)


# ---------------------------------------------------------------------------
# count_by_source
# ---------------------------------------------------------------------------


class TestCountBySource:
    def test_net_source_count(self):
        df = entries_to_dataframe(SAMPLE)
        counts = count_by_source(df)
        assert counts["app.net"] == 2

    def test_total_matches(self):
        df = entries_to_dataframe(SAMPLE)
        counts = count_by_source(df)
        assert sum(counts.values()) == len(SAMPLE)


# ---------------------------------------------------------------------------
# get_errors
# ---------------------------------------------------------------------------


class TestGetErrors:
    def test_only_error_and_critical_levels(self):
        df = entries_to_dataframe(SAMPLE)
        errors = get_errors(df)
        assert set(errors["level"].unique()) <= {"ERROR", "CRITICAL"}

    def test_correct_count(self):
        df = entries_to_dataframe(SAMPLE)
        errors = get_errors(df)
        assert len(errors) == 3  # 2 ERROR + 1 CRITICAL

    def test_empty_df_returns_empty(self):
        import pandas as pd

        df = pd.DataFrame(columns=["timestamp", "level", "source", "message"])
        assert get_errors(df).empty


# ---------------------------------------------------------------------------
# top_error_messages
# ---------------------------------------------------------------------------


class TestTopErrorMessages:
    def test_most_common_message_first(self):
        df = entries_to_dataframe(SAMPLE)
        top = top_error_messages(df, n=5)
        assert top[0][0] == "conn timeout"

    def test_count_of_most_common(self):
        df = entries_to_dataframe(SAMPLE)
        top = top_error_messages(df, n=5)
        assert top[0][1] == 2

    def test_n_limits_results(self):
        df = entries_to_dataframe(SAMPLE)
        top = top_error_messages(df, n=1)
        assert len(top) == 1

    def test_no_errors_returns_empty(self):
        only_info = [_entry("INFO", "ok")]
        df = entries_to_dataframe(only_info)
        assert top_error_messages(df) == []


# ---------------------------------------------------------------------------
# check_threshold
# ---------------------------------------------------------------------------


class TestCheckThreshold:
    def test_no_alert_when_below_threshold(self):
        df = entries_to_dataframe(SAMPLE)
        # 3 errors/criticals in sample — threshold of 10 should not fire
        assert check_threshold(df, threshold=10, window_minutes=60) == []

    def test_alert_when_above_threshold(self):
        df = entries_to_dataframe(SAMPLE)
        alerts = check_threshold(df, threshold=2, window_minutes=60)
        assert len(alerts) >= 1

    def test_alert_contains_required_keys(self):
        df = entries_to_dataframe(SAMPLE)
        alerts = check_threshold(df, threshold=1, window_minutes=60)
        assert alerts
        for a in alerts:
            assert "window_start" in a
            assert "window_end" in a
            assert "error_count" in a

    def test_no_errors_returns_empty(self):
        only_info = [_entry("INFO", "ok")]
        df = entries_to_dataframe(only_info)
        assert check_threshold(df, threshold=1) == []
