"""Log analysis using collections and pandas."""

import collections
from typing import Iterable, List, Tuple

import pandas as pd

from parser import LogEntry


def entries_to_dataframe(entries: Iterable[LogEntry]) -> pd.DataFrame:
    """Convert an iterable of LogEntry objects to a pandas DataFrame.

    Args:
        entries: Iterable of parsed log entries.

    Returns:
        DataFrame with columns: timestamp, level, source, message.
    """
    records = [
        {
            "timestamp": e.timestamp,
            "level": e.level,
            "source": e.source,
            "message": e.message,
        }
        for e in entries
    ]
    if not records:
        return pd.DataFrame(columns=["timestamp", "level", "source", "message"])

    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


def count_by_level(df: pd.DataFrame) -> collections.Counter:
    """Count log entries by severity level.

    Args:
        df: DataFrame produced by entries_to_dataframe.

    Returns:
        Counter mapping level name → count.
    """
    return collections.Counter(df["level"].tolist())


def count_by_source(df: pd.DataFrame) -> collections.Counter:
    """Count log entries by source module.

    Args:
        df: DataFrame produced by entries_to_dataframe.

    Returns:
        Counter mapping source name → count.
    """
    return collections.Counter(df["source"].tolist())


def get_errors(df: pd.DataFrame) -> pd.DataFrame:
    """Return only ERROR and CRITICAL entries.

    Args:
        df: Full log DataFrame.

    Returns:
        Filtered DataFrame containing only ERROR/CRITICAL rows.
    """
    return df[df["level"].isin(["ERROR", "CRITICAL"])].copy()


def errors_per_hour(df: pd.DataFrame) -> pd.Series:
    """Count errors (ERROR + CRITICAL) grouped by calendar hour.

    Args:
        df: Full log DataFrame.

    Returns:
        Series indexed by hour with error counts.
    """
    errors = get_errors(df)
    if errors.empty:
        return pd.Series(dtype=int, name="errors")
    hourly = errors.set_index("timestamp").resample("h").size()
    hourly.name = "errors"
    return hourly


def top_error_messages(
    df: pd.DataFrame, n: int = 10
) -> List[Tuple[str, int]]:
    """Return the top N most frequent error/critical messages.

    Args:
        df: Full log DataFrame.
        n: Number of top messages to return.

    Returns:
        List of (message, count) tuples, most common first.
    """
    errors = get_errors(df)
    counter = collections.Counter(errors["message"].tolist())
    return counter.most_common(n)


def check_threshold(
    df: pd.DataFrame, threshold: int, window_minutes: int = 60
) -> List[dict]:
    """Detect time windows where the error count exceeds a threshold.

    Scans the timeline with a sliding window and returns non-overlapping
    alert intervals where errors >= threshold.

    Args:
        df: Full log DataFrame.
        threshold: Minimum number of errors in the window to trigger an alert.
        window_minutes: Width of the sliding window in minutes.

    Returns:
        List of dicts with keys: window_start, window_end, error_count.
    """
    errors = get_errors(df).copy()
    if errors.empty:
        return []

    errors = errors.set_index("timestamp").sort_index()
    window = pd.Timedelta(minutes=window_minutes)
    alerts = []

    for ts in errors.index:
        count = errors.loc[ts : ts + window].shape[0]  # noqa: E203
        if count >= threshold:
            alerts.append(
                {
                    "window_start": ts,
                    "window_end": ts + window,
                    "error_count": count,
                }
            )

    if not alerts:
        return []

    # Remove overlapping windows (keep the first occurrence).
    deduped = [alerts[0]]
    for alert in alerts[1:]:
        if alert["window_start"] > deduped[-1]["window_end"]:
            deduped.append(alert)
    return deduped
