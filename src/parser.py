"""Log file parser using regex patterns."""

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Generator, Optional


@dataclass
class LogEntry:
    """Represents a single parsed log entry."""

    timestamp: datetime
    level: str
    source: str
    message: str
    raw: str


# Standard Python logging format:
# 2024-01-15 10:23:45,123 - ERROR - src.module - Message text
PYTHON_LOG_PATTERN = re.compile(
    r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}[,\.]\d{3})"
    r"\s+-\s+(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL)"
    r"\s+-\s+(?P<source>[\w\.]+)"
    r"\s+-\s+(?P<message>.+)"
)

_TIMESTAMP_FORMATS = [
    "%Y-%m-%d %H:%M:%S,%f",
    "%Y-%m-%d %H:%M:%S.%f",
]


def _parse_timestamp(ts_str: str) -> datetime:
    """Parse timestamp string into datetime object."""
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(ts_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse timestamp: {ts_str!r}")


def parse_line(line: str) -> Optional[LogEntry]:
    """Parse a single log line into a LogEntry.

    Returns None if the line does not match the expected format.
    """
    line = line.strip()
    if not line:
        return None
    match = PYTHON_LOG_PATTERN.match(line)
    if not match:
        return None
    return LogEntry(
        timestamp=_parse_timestamp(match.group("timestamp")),
        level=match.group("level"),
        source=match.group("source"),
        message=match.group("message"),
        raw=line,
    )


def parse_file(filepath: "str | Path") -> Generator[LogEntry, None, None]:
    """Parse a log file, yielding LogEntry for each valid line.

    Skips lines that do not match the log format.

    Args:
        filepath: Path to the log file.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Log file not found: {filepath}")

    with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            entry = parse_line(line)
            if entry is not None:
                yield entry
