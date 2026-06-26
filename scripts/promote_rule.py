#!/usr/bin/env python3
"""Promote a pending memory event into active protocols after confirmation."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from context_models import ROOT, dump_json_atomic, load_json, load_jsonl


TZ = timezone(timedelta(hours=8))


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
        f.write("\n")


def promote(event_id: str) -> dict[str, Any]:
    pending_path = ROOT / "context/pending_memory_events.jsonl"
    processed_path = ROOT / "context/processed_pending_memory_events.jsonl"
    pending = load_jsonl(pending_path)
    event = next((row for row in pending if row.get("eventId") == event_id), None)
    if not event:
        raise SystemExit(f"pending event not found: {event_id}")

    protocols_path = ROOT / "context/active_protocols.json"
    protocols = load_json(protocols_path)
    content = event.get("content")
    if isinstance(content, str):
        protocols.setdefault("promotedRules", []).append(content)
    elif isinstance(content, dict):
        protocols.setdefault("promotedRules", []).append(content)
    else:
        protocols.setdefault("promotedRules", []).append({"eventId": event_id})
    protocols["updatedAt"] = datetime.now(TZ).isoformat(timespec="seconds")
    dump_json_atomic(protocols_path, protocols)

    remaining = [row for row in pending if row.get("eventId") != event_id]
    with pending_path.open("w", encoding="utf-8") as f:
        for row in remaining:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            f.write("\n")

    event["processedAt"] = datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")
    append_jsonl(processed_path, event)
    promote_event = {
        "eventId": f"{event_id}-promoted",
        "time": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"),
        "type": "rule_promoted",
        "source": "user_confirmed_pending_rule",
        "confidence": "confirmed",
        "requiresHumanReview": False,
        "content": event.get("content"),
        "effects": ["update_active_protocols", "process_pending_event"],
        "writtenTo": [
            "context/active_protocols.json",
            "context/processed_pending_memory_events.jsonl",
            "data/memory_events.jsonl"
        ],
    }
    append_jsonl(ROOT / "data/memory_events.jsonl", promote_event)
    return {"promoted": event_id, "updated": promote_event["writtenTo"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Promote pending rule")
    parser.add_argument("--event-id", required=True)
    args = parser.parse_args()
    print(json.dumps(promote(args.event_id), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
