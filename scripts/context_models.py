#!/usr/bin/env python3
"""Pydantic models and schema validation for the trading context guard."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Literal


ROOT = Path(__file__).resolve().parents[1]
CODE_RE = re.compile(r"^\d{6}$")

try:
    from pydantic import BaseModel, ConfigDict, Field, field_validator
    from pydantic import ValidationError as PydanticValidationError
except ModuleNotFoundError:
    venv_python = ROOT / ".venv-context/bin/python"
    if venv_python.exists() and Path(sys.executable) != venv_python:
        os.execv(str(venv_python), [str(venv_python), *sys.argv])
    raise


class ValidationError(Exception):
    """Raised when a context file fails validation."""


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Position(StrictModel):
    code: str
    name: str
    shares: int = Field(ge=0)
    cost: float | None = None
    status: str
    role: str
    strategy: str | None = None
    defenseLines: list[str] = Field(default_factory=list)
    discipline: list[str] = Field(min_length=1)
    lastTradeTime: str | None = None
    updatedFrom: str | None = None

    @field_validator("code")
    @classmethod
    def code_must_be_six_digits(cls, value: str) -> str:
        if not CODE_RE.match(value):
            raise ValueError("stock code must be 6 digits")
        return value


class ClearedAnchor(StrictModel):
    code: str
    name: str
    status: str
    role: str
    discipline: list[str] = Field(default_factory=list)
    lastTradeTime: str | None = None

    @field_validator("code")
    @classmethod
    def code_must_be_six_digits(cls, value: str) -> str:
        if not CODE_RE.match(value):
            raise ValueError("stock code must be 6 digits")
        return value


class YouziWatchItem(StrictModel):
    theme: str
    reason: str
    status: str
    anchors: list[str] = Field(default_factory=list)


class CurrentState(StrictModel):
    schemaVersion: str
    updatedAt: str
    tradingDate: str
    sourcePriority: list[str] = Field(default_factory=list)
    positions: list[Position]
    clearedAnchors: list[ClearedAnchor] = Field(default_factory=list)
    activeMainLines: list[str]
    youziWatch: list[YouziWatchItem] = Field(default_factory=list)
    tomorrowValidation: list[str] = Field(default_factory=list)
    mustNot: list[str]


class ActiveProtocols(StrictModel):
    schemaVersion: str
    updatedAt: str
    intentReadRequirements: dict[str, list[str]]
    realtimeRequiredIntents: list[str] = Field(default_factory=list)
    intradayScanRequired: list[str]
    youziRadarRequired: list[str]
    tradeEntryGateRequired: list[str]
    mustRememberEvents: list[str]
    writePolicy: dict[str, str]
    answerChecklistText: dict[str, str] = Field(default_factory=dict)
    dashboardPolicy: dict[str, Any] = Field(default_factory=dict)
    promotedRules: list[Any] = Field(default_factory=list)

    @field_validator("intentReadRequirements")
    @classmethod
    def intents_must_not_be_empty(cls, value: dict[str, list[str]]) -> dict[str, list[str]]:
        if not value:
            raise ValueError("intentReadRequirements cannot be empty")
        return value


class HealthcheckSnapshot(StrictModel):
    time: str
    status: str
    warnings: list[str] = Field(default_factory=list)


class ContextManifest(StrictModel):
    schemaVersion: str
    updatedAt: str
    latestDailyArchive: str
    latestTradingDate: str
    requiredFiles: list[str]
    lastHealthcheck: HealthcheckSnapshot | None = None
    notes: list[str] = Field(default_factory=list)


class MemoryEvent(StrictModel):
    eventId: str
    time: str
    type: str
    source: str
    confidence: str
    requiresHumanReview: bool
    content: Any
    effects: list[str]
    writtenTo: list[str]
    relatedSymbols: list[str] = Field(default_factory=list)
    relatedThemes: list[str] = Field(default_factory=list)
    processedAt: str | None = None

    @field_validator("relatedSymbols")
    @classmethod
    def symbols_must_be_codes(cls, value: list[str]) -> list[str]:
        for symbol in value:
            if not CODE_RE.match(symbol):
                raise ValueError(f"related symbol must be 6 digits: {symbol}")
        return value


class PendingMemoryEvent(MemoryEvent):
    requiresHumanReview: Literal[True] = True
    suggestedTarget: str | None = None


def _format_pydantic_error(path: Path, exc: PydanticValidationError) -> str:
    return f"{path}: {exc}"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValidationError(f"{path} must contain a JSON object")
    return data


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValidationError(f"{path}:{line_no} invalid JSONL: {exc}") from exc
            if not isinstance(row, dict):
                raise ValidationError(f"{path}:{line_no} must be a JSON object")
            rows.append(row)
    return rows


def validate_current_state(data: dict[str, Any], path: Path | None = None) -> CurrentState:
    try:
        return CurrentState.model_validate(data)
    except PydanticValidationError as exc:
        raise ValidationError(_format_pydantic_error(path or Path("current_state"), exc)) from exc


def validate_active_protocols(data: dict[str, Any], path: Path | None = None) -> ActiveProtocols:
    try:
        return ActiveProtocols.model_validate(data)
    except PydanticValidationError as exc:
        raise ValidationError(_format_pydantic_error(path or Path("active_protocols"), exc)) from exc


def validate_manifest(data: dict[str, Any], path: Path | None = None) -> ContextManifest:
    try:
        return ContextManifest.model_validate(data)
    except PydanticValidationError as exc:
        raise ValidationError(_format_pydantic_error(path or Path("context_manifest"), exc)) from exc


def validate_memory_event(row: dict[str, Any], label: str) -> MemoryEvent:
    try:
        return MemoryEvent.model_validate(row)
    except PydanticValidationError as exc:
        raise ValidationError(f"{label}: {exc}") from exc


def validate_pending_memory_event(row: dict[str, Any], label: str) -> PendingMemoryEvent:
    try:
        return PendingMemoryEvent.model_validate(row)
    except PydanticValidationError as exc:
        raise ValidationError(f"{label}: {exc}") from exc


def validate_context_tree(root: Path = ROOT) -> list[str]:
    warnings: list[str] = []
    current_state_path = root / "context/current_state.json"
    protocols_path = root / "context/active_protocols.json"
    manifest_path = root / "context/context_manifest.json"

    validate_current_state(load_json(current_state_path), current_state_path)
    validate_active_protocols(load_json(protocols_path), protocols_path)
    manifest = validate_manifest(load_json(manifest_path), manifest_path)

    for rel in manifest.requiredFiles:
        if not (root / rel).exists():
            warnings.append(f"required file missing: {rel}")

    for idx, row in enumerate(load_jsonl(root / "data/memory_events.jsonl"), 1):
        validate_memory_event(row, f"memory_events[{idx}]")
    for idx, row in enumerate(load_jsonl(root / "context/pending_memory_events.jsonl"), 1):
        validate_pending_memory_event(row, f"pending_memory_events[{idx}]")
    return warnings


def dump_json_atomic(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(path)


def write_json_schemas(root: Path = ROOT) -> list[str]:
    schemas_dir = root / "context/schemas"
    schemas_dir.mkdir(parents=True, exist_ok=True)
    models: list[type[BaseModel]] = [
        CurrentState,
        Position,
        ActiveProtocols,
        MemoryEvent,
        PendingMemoryEvent,
        ContextManifest,
    ]
    written: list[str] = []
    for model in models:
        path = schemas_dir / f"{model.__name__}.schema.json"
        with path.open("w", encoding="utf-8") as f:
            json.dump(model.model_json_schema(), f, ensure_ascii=False, indent=2)
            f.write("\n")
        written.append(str(path.relative_to(root)))
    return written


if __name__ == "__main__":
    warnings = validate_context_tree()
    schemas = write_json_schemas()
    print(
        json.dumps(
            {"status": "pass", "warnings": warnings, "schemasWritten": schemas},
            ensure_ascii=False,
            indent=2,
        )
    )
