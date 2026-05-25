"""Entry point — Log File Analyzer CLI.

Usage:
    python src/main.py data/sample.log
    python src/main.py data/sample.log --top 5 --threshold 3 --window 30
    python src/main.py data/sample.log --chart report/errors.png --csv report/log.csv
"""

import argparse
import sys
from pathlib import Path

# Allow running directly from project root or from src/
sys.path.insert(0, str(Path(__file__).parent))

from analyzer import (  # noqa: E402
    check_threshold,
    count_by_level,
    count_by_source,
    entries_to_dataframe,
    errors_per_hour,
    top_error_messages,
)
from parser import parse_file  # noqa: E402
from reporter import (  # noqa: E402
    print_alerts,
    print_source_stats,
    print_summary,
    print_top_errors,
    save_error_chart,
)


def _build_arg_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    p = argparse.ArgumentParser(
        prog="log_analyzer",
        description="Analyze log files: statistics, top errors, spike detection, charts.",
    )
    p.add_argument("logfile", help="Path to the log file to analyze")
    p.add_argument(
        "--top",
        type=int,
        default=10,
        metavar="N",
        help="Show top N error messages (default: 10)",
    )
    p.add_argument(
        "--threshold",
        type=int,
        default=0,
        metavar="N",
        help="Alert when more than N errors occur in --window minutes (0 = off)",
    )
    p.add_argument(
        "--window",
        type=int,
        default=60,
        metavar="MIN",
        help="Sliding window width in minutes for threshold check (default: 60)",
    )
    p.add_argument(
        "--chart",
        metavar="FILE.png",
        help="Save errors-per-hour bar chart to this PNG file",
    )
    p.add_argument(
        "--csv",
        metavar="FILE.csv",
        help="Export parsed log entries to a CSV file",
    )
    return p


def main() -> None:
    """Run the log analyzer."""
    args = _build_arg_parser().parse_args()

    print(f"\nParsing: {args.logfile}")
    try:
        entries = list(parse_file(args.logfile))
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if not entries:
        print("No valid log entries found in the file.")
        sys.exit(0)

    df = entries_to_dataframe(entries)
    levels = count_by_level(df)
    sources = count_by_source(df)

    print_summary(df, levels)
    print_source_stats(sources)
    print_top_errors(top_error_messages(df, n=args.top))

    if args.threshold > 0:
        alerts = check_threshold(df, args.threshold, args.window)
        print_alerts(alerts)

    if args.chart:
        Path(args.chart).parent.mkdir(parents=True, exist_ok=True)
        save_error_chart(errors_per_hour(df), args.chart)

    if args.csv:
        Path(args.csv).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.csv, index=False, encoding="utf-8")
        print(f"  CSV exported: {args.csv}")

    print()


if __name__ == "__main__":
    main()
