#!/usr/bin/env python3
"""Demo container application that outputs a timestamped log message."""

import sys
from datetime import datetime, timezone


def main() -> int:
    """Output a timestamped log message and exit successfully."""
    timestamp = datetime.now(timezone.utc).isoformat()
    print(f"[{timestamp}] ECS Scheduled Task executed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
