"""Text and chart report generation."""

import collections
from pathlib import Path
from typing import List, Tuple

import pandas as pd

try:
    import matplotlib
    import matplotlib.pyplot as plt

    matplotlib.use("Agg")  # non-interactive backend for saving to file
    _MATPLOTLIB_AVAILABLE = True
except ImportError:
    _MATPLOTLIB_AVAILABLE = False

_LEVEL_COLORS = {
    "CRITICAL": "\033[35m",
    "ERROR": "\033[31m",
    "WARNING": "\033[33m",
    "INFO": "\033[32m",
    "DEBUG": "\033[36m",
}
_RESET = "\033[0m"
# ASCII bar character — safe on all terminals/encodings
_BAR_CHAR = "#"


def _colored(text: str, level: str) -> str:
    color = _LEVEL_COLORS.get(level, "")
    return f"{color}{text}{_RESET}" if color else text


def print_summary(df: pd.DataFrame, level_counts: collections.Counter) -> None:
    """Print a formatted summary table to stdout.

    Args:
        df: Full log DataFrame.
        level_counts: Counter from count_by_level.
    """
    total = len(df)
    print("=" * 62)
    print("   LOG ANALYSIS REPORT")
    print("=" * 62)
    print(f"  Total entries : {total}")
    if not df.empty:
        print(f"  From          : {df['timestamp'].min()}")
        print(f"  To            : {df['timestamp'].max()}")
    print()
    print("  Entries by level:")
    for level in ["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"]:
        count = level_counts.get(level, 0)
        bar = _BAR_CHAR * min(count, 40)
        print(f"  {level:<10} {count:>6}  {bar}")
    print()


def print_top_errors(top_errors: List[Tuple[str, int]]) -> None:
    """Print the most frequent error messages.

    Args:
        top_errors: List of (message, count) from top_error_messages.
    """
    if not top_errors:
        print("  No errors found.")
        return
    print("  Top error messages:")
    for rank, (msg, count) in enumerate(top_errors, start=1):
        truncated = msg[:68] + "..." if len(msg) > 68 else msg
        print(f"  {rank:>2}. [{count:>4}x] {truncated}")
    print()


def print_source_stats(source_counts: collections.Counter, top: int = 5) -> None:
    """Print per-source entry counts.

    Args:
        source_counts: Counter from count_by_source.
        top: How many top sources to show.
    """
    print(f"  Top {top} noisiest sources:")
    for source, count in source_counts.most_common(top):
        print(f"    {source:<30} {count}")
    print()


def print_alerts(alerts: list) -> None:
    """Print threshold breach alerts.

    Args:
        alerts: List returned by check_threshold.
    """
    if not alerts:
        print("  No threshold alerts triggered.")
        return
    print(f"  ALERTS -- {len(alerts)} threshold breach(es):")
    for alert in alerts:
        print(
            f"    {alert['window_start']}  ->  {alert['window_end']}"
            f"   ({alert['error_count']} errors)"
        )
    print()


def save_error_chart(hourly: pd.Series, output_path: "str | Path") -> None:
    """Save an errors-per-hour bar chart to a PNG file.

    Args:
        hourly: Series from errors_per_hour.
        output_path: Destination PNG path.
    """
    if not _MATPLOTLIB_AVAILABLE:
        print("  matplotlib not installed — chart skipped.")
        return
    if hourly.empty:
        print("  No error data — chart skipped.")
        return

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(
        range(len(hourly)),
        hourly.values,
        color="crimson",
        edgecolor="darkred",
        width=0.7,
    )
    ax.set_xticks(range(len(hourly)))
    ax.set_xticklabels(
        [str(t)[:16] for t in hourly.index], rotation=45, ha="right", fontsize=8
    )
    ax.set_title("Errors per Hour", fontsize=14, fontweight="bold")
    ax.set_xlabel("Hour")
    ax.set_ylabel("Error count")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()
    print(f"  Chart saved: {output_path}")
