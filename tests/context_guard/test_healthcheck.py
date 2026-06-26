#!/usr/bin/env python3
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class HealthcheckTests(unittest.TestCase):
    def test_healthcheck_passes_schema(self):
        out = subprocess.check_output(
            [sys.executable, str(ROOT / "scripts/context_guard.py"), "healthcheck"],
            cwd=str(ROOT.parent),
            text=True,
        )
        result = json.loads(out)
        self.assertEqual(result["status"], "pass")


    def test_bootstrap_context_builds(self):
        out = subprocess.check_output(
            [sys.executable, str(ROOT / "scripts/build_bootstrap_context.py")],
            cwd=str(ROOT.parent),
            text=True,
        ).strip()
        path = Path(out)
        self.assertTrue(path.exists())
        text = path.read_text(encoding="utf-8")
        self.assertIn("当前持仓", text)
        self.assertIn("打野观察池", text)
        self.assertIn("培育钻石", text)


if __name__ == "__main__":
    unittest.main()
