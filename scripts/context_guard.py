#!/usr/bin/env python3
"""Context Guard CLI for the trading assistant."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from context_models import ROOT, ValidationError, load_json, load_jsonl, validate_context_tree


TZ = timezone(timedelta(hours=8))


INTENT_PATTERNS: list[tuple[str, list[str]]] = [
    ("trade_record", ["买入", "卖出", "成交", "清仓", "减仓", "加仓了", "以", "价格"]),
    ("youzi_radar", ["打野", "短线", "小肉", "题材", "游资"]),
    ("trade_entry_gate", ["能不能买", "要不要追", "能不能加仓", "打板", "低吸", "开仓", "补仓"]),
    ("position_review", ["怎么办", "要不要卖", "止损", "持仓", "风险", "均线", "走坏", "割掉", "出局", "处理", "反抽卖", "减风险"]),
    ("daily_review", ["复盘", "总结", "明天", "明日", "盘前"]),
    ("dashboard_update", ["作战图", "作战台", "看板", "dashboard", "更新"]),
    ("intraday_market_scan", ["市场", "行情", "有没有机会", "资金去哪", "盘中", "再看看", "跟踪"]),
]


CHECKLIST_BY_INTENT: dict[str, list[str]] = {
    "youzi_radar": [
        "先列当前持仓纪律",
        "先过综合选股五道门：市场环境、美股/消息传导、板块热度、资金结构、个股买点",
        "扫描行业/概念涨幅榜",
        "扫描涨停/连板/炸板率",
        "扫描局部题材前排涨停",
        "扫描容量锚异动",
        "弱市必须提高低位、容量、辨识度、新鲜分支权重",
        "和当前持仓/主策略交叉",
        "输出1-3个候选，每个必须有触发价、无效价、仓位",
    ],
    "intraday_market_scan": [
        "先列当前持仓纪律",
        "先过综合选股五道门：市场环境、美股/消息传导、板块热度、资金结构、个股买点",
        "说明今日主线资金位置",
        "检查AI硬件四分支：封测/存储、玻纤布/电子布、PCB/CCL、CPO/通信",
        "检查显示面板/面板玻璃/玻璃基板扩散链容量锚",
        "扫描全市场行业/概念强度",
        "输出可以动/只能看/不能追",
    ],
    "trade_entry_gate": [
        "先检查账户与情绪门禁",
        "先过综合选股五道门：市场环境、美股/消息传导、板块热度、资金结构、个股买点",
        "验证是否当前主线",
        "识别龙头/中军/补涨",
        "检查09:35-09:45承接和量能",
        "给触发价、无效价、最大仓位",
    ],
    "position_review": [
        "先读取current_state当前持仓纪律",
        "先过综合选股五道门：市场环境、美股/消息传导、板块热度、资金结构、个股买点",
        "核对同板块核心锚点强弱",
        "区分风险预警、买点失败、硬无效",
        "给次日09:35-09:45验证条件",
    ],
    "trade_record": [
        "确认用户是否给出明确成交事实",
        "事实可自动写入current_state和memory_events",
        "不得把推断写成事实",
    ],
    "daily_review": [
        "读取最新daily archive和trading_memory",
        "总结真实交易、漏判、明日验证点",
        "判断哪些内容进入pending规则",
    ],
    "dashboard_update": [
        "dashboard不是事实源",
        "先读current_state",
        "再同步作战图展示层",
    ],
}


def now_text() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")


def detect_intent(question: str) -> str:
    for intent, patterns in INTENT_PATTERNS:
        if any(p in question for p in patterns):
            return intent
    return "intraday_market_scan"


def latest_daily_archive(root: Path = ROOT) -> str | None:
    daily_dir = root / "memory/daily"
    files = sorted(daily_dir.glob("*_chat_archive.md"))
    if not files:
        return None
    return str(files[-1].relative_to(root))


def resolve_read_requirements(protocols: dict[str, Any], intent: str) -> list[str]:
    reqs = protocols.get("intentReadRequirements", {}).get(intent)
    if not reqs:
        reqs = protocols.get("intentReadRequirements", {}).get("intraday_market_scan", [])
    latest = latest_daily_archive()
    out: list[str] = []
    for req in reqs:
        if req == "latest_daily_archive":
            if latest:
                out.append(latest)
        else:
            out.append(req)
    return out


def preflight(question: str) -> dict[str, Any]:
    intent = detect_intent(question)
    protocols = load_json(ROOT / "context/active_protocols.json")
    manifest = load_json(ROOT / "context/context_manifest.json")
    must_read = resolve_read_requirements(protocols, intent)
    missing = [rel for rel in must_read if not (ROOT / rel).exists()]
    requires_realtime = intent in protocols.get("realtimeRequiredIntents", [])
    warnings: list[str] = []
    if missing:
        warnings.append("missing required files: " + ", ".join(missing))
    if requires_realtime:
        warnings.append("若未接入实时行情，必须声明只能给条件清单，不能声称实时资金流向")
    if manifest.get("latestDailyArchive") != latest_daily_archive():
        warnings.append("context_manifest.latestDailyArchive is stale or differs from latest daily archive")
    return {
        "intent": intent,
        "mustRead": must_read,
        "requiresRealtimeData": requires_realtime,
        "answerChecklist": CHECKLIST_BY_INTENT.get(intent, CHECKLIST_BY_INTENT["intraday_market_scan"]),
        "warnings": warnings,
    }


def postflight(turn_log: str) -> dict[str, Any]:
    """Best-effort detector. It does not write by default."""
    text = turn_log
    detected: list[dict[str, Any]] = []
    if any(key in text for key in ["漏掉", "没扫描到", "没有检测到", "记下来", "规则"]):
        detected.append(
            {
                "type": "new_rule_or_missed_theme_candidate",
                "confidence": "needs_confirmation",
                "target": "context/pending_memory_events.jsonl",
                "summary": "用户可能指出漏判或新增规则，需要确认后再升级active_protocols",
            }
        )
    if re.search(r"(买入|卖出|成交|清仓|减仓).*(\d{6})", text):
        detected.append(
            {
                "type": "trade_execution_candidate",
                "confidence": "needs_parse_or_confirmation",
                "target": "scripts/record_trade.py",
                "summary": "可能包含真实成交，需要结构化记录",
            }
        )
    return {
        "detectedEvents": detected,
        "writes": [],
        "userVisibleDiff": [
            "postflight默认只检测不写入；真实交易请用record_trade.py，规则升级先进入pending"
        ],
    }


def healthcheck() -> dict[str, Any]:
    warnings: list[str] = []
    status = "pass"
    try:
        warnings.extend(validate_context_tree(ROOT))
    except ValidationError as exc:
        status = "fail"
        warnings.append(str(exc))

    pending = load_jsonl(ROOT / "context/pending_memory_events.jsonl")
    if pending:
        warnings.append(f"{len(pending)} pending memory event(s) need review")

    manifest = load_json(ROOT / "context/context_manifest.json")
    latest = latest_daily_archive()
    if latest and manifest.get("latestDailyArchive") != latest:
        warnings.append(f"latest daily archive differs: manifest={manifest.get('latestDailyArchive')} actual={latest}")

    return {
        "time": now_text(),
        "status": status,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Trading context guard")
    sub = parser.add_subparsers(dest="command", required=True)
    p_pre = sub.add_parser("preflight")
    p_pre.add_argument("--question", required=True)
    p_post = sub.add_parser("postflight")
    p_post.add_argument("--turn-log", required=True)
    sub.add_parser("healthcheck")
    args = parser.parse_args()

    if args.command == "preflight":
        result = preflight(args.question)
    elif args.command == "postflight":
        turn_log = args.turn_log
        path = Path(turn_log)
        if path.exists():
            turn_log = path.read_text(encoding="utf-8")
        result = postflight(turn_log)
    else:
        result = healthcheck()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
