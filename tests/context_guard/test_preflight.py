#!/usr/bin/env python3
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def run_guard(*args: str) -> dict:
    out = subprocess.check_output(
        [sys.executable, str(ROOT / "scripts/context_guard.py"), *args],
        cwd=str(ROOT.parent),
        text=True,
    )
    return json.loads(out)


class PreflightTests(unittest.TestCase):
    def test_youzi_preflight_contains_required_scans(self):
        result = run_guard("preflight", "--question", "打野看谁")
        self.assertEqual(result["intent"], "youzi_radar")
        self.assertIn("context/active_protocols.json", result["mustRead"])
        self.assertIn("context/current_state.json", result["mustRead"])
        checklist = "\n".join(result["answerChecklist"])
        self.assertIn("行业/概念涨幅榜", checklist)
        self.assertIn("局部题材前排涨停", checklist)
        self.assertIn("容量锚异动", checklist)
        self.assertIn("触发价", checklist)


    def test_position_review_preflight_detects_risk_question(self):
        result = run_guard("preflight", "--question", "示例持仓明天是不是要注意风险")
        self.assertEqual(result["intent"], "position_review")
        self.assertTrue(result["requiresRealtimeData"])


if __name__ == "__main__":
    unittest.main()
