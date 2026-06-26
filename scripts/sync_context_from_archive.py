#!/usr/bin/env python3
"""Initialization helper placeholder.

This script is intentionally conservative. It validates existing structured
context and prints the latest archive path; it does not overwrite structured
state automatically. Use it only for manual repair/initialization.
"""

from __future__ import annotations

import json

from context_guard import latest_daily_archive
from context_models import validate_context_tree


if __name__ == "__main__":
    warnings = validate_context_tree()
    print(
        json.dumps(
            {
                "status": "validated",
                "latestDailyArchive": latest_daily_archive(),
                "warnings": warnings,
                "note": "No files were overwritten. Manual sync only.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
