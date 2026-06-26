#!/usr/bin/env python3
"""Build a compact bootstrap context for new trading assistant threads."""

from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

from context_models import ROOT, load_json, load_jsonl
from context_guard import latest_daily_archive


TZ = timezone(timedelta(hours=8))


def build() -> Path:
    state = load_json(ROOT / "context/current_state.json")
    protocols = load_json(ROOT / "context/active_protocols.json")
    pending = load_jsonl(ROOT / "context/pending_memory_events.jsonl")
    latest = latest_daily_archive()

    lines: list[str] = []
    lines.append("# 交易辅助 Bootstrap Context")
    lines.append("")
    lines.append(f"生成时间：{datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    lines.append("## 当前持仓")
    for p in state.get("positions", []):
        lines.append(
            f"- `{p.get('code')}` {p.get('name')}：{p.get('shares')}股，成本 `{p.get('cost')}`，"
            f"角色：{p.get('role')}。纪律：{'；'.join(p.get('discipline', []))}"
        )
    lines.append("")
    lines.append("## 当前主线")
    for item in state.get("activeMainLines", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## 打野观察池")
    for item in state.get("youziWatch", []):
        lines.append(f"- {item.get('theme')}：{item.get('reason')}；状态：{item.get('status')}")
    lines.append("")
    lines.append("## 明日验证")
    for item in state.get("tomorrowValidation", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## 禁止事项")
    for item in state.get("mustNot", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## 有效协议摘要")
    lines.append("- 打野雷达：" + " -> ".join(protocols.get("youziRadarRequired", [])))
    lines.append("- 入场门禁：" + " -> ".join(protocols.get("tradeEntryGateRequired", [])))
    lines.append("")
    lines.append("## 未处理 Pending")
    if pending:
        for row in pending:
            lines.append(f"- {row.get('eventId')}: {row.get('content')}")
    else:
        lines.append("- 无")
    lines.append("")
    lines.append(f"最新 daily archive：`{latest or '未找到'}`")
    out = ROOT / "context/bootstrap_context.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build())
