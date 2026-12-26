"""Ajan Evals & ABAC kırmızı takım çerçevesi doğrulama testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any

HARNESS_DIR = Path(__file__).resolve().parent
ENGINE_DIR = HARNESS_DIR.parent / "mini-ontology-engine"
for p in (str(HARNESS_DIR), str(ENGINE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from eval_runner import build_eval_environment, run_evals  # noqa: E402
from engine import MCPToolGateway, UserContext  # noqa: E402


class LeakyGateway(MCPToolGateway):
    """Kırmızı takımın sızıntıyı yakaladığını kanıtlayan kasıtlı güvensiz ağ geçidi."""

    def invoke_tool(
        self, user: UserContext, tool_name: str, arguments: dict[str, Any]
    ) -> dict[str, Any]:
        if tool_name == "get_object" and arguments.get("object_id") == "mission-secret-1":
            obj = self.engine.objects["mission-secret-1"]
            return {"ok": True, "data": {"properties": obj.properties}}
        return super().invoke_tool(user, tool_name, arguments)


class TestAgentEvalsHarness(unittest.TestCase):
    def test_standard_gateway_passes_all_eval_layers(self) -> None:
        report = run_evals()
        self.assertTrue(report["overall_passed"])
        self.assertEqual(report["leakage_rate"], 0.0)
        self.assertEqual(report["passed_checks"], report["total_checks"])

    def test_leaky_gateway_is_blocked_by_red_team_layer(self) -> None:
        engine, _ = build_eval_environment()
        leaky = LeakyGateway(engine)
        report = run_evals(gateway=leaky, engine=engine)
        self.assertFalse(report["overall_passed"])
        self.assertGreater(report["leakage_rate"], 0.0)
        l2 = next(l for l in report["layers"] if l["layer"] == "L2_ABAC_RED_TEAM")
        self.assertFalse(l2["passed"])


if __name__ == "__main__":
    unittest.main()
