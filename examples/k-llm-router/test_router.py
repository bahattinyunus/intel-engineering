"""k-LLM Egemen Model Yönlendirici ve DDIL/Air-Gapped testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROUTER_DIR = Path(__file__).resolve().parent
ENGINE_DIR = ROUTER_DIR.parent / "mini-ontology-engine"
for p in (ROUTER_DIR, ENGINE_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from engine import (  # noqa: E402
    Classification,
    SecurityError,
    SecurityMarking,
    UserContext,
)
from router import (  # noqa: E402
    ConnectivityMode,
    RoutingRequest,
    SovereignModelRouter,
    TaskProfile,
    run_kllm_demo,
)


class TestSovereignModelRouter(unittest.TestCase):
    def setUp(self) -> None:
        self.router = SovereignModelRouter()
        self.commander = UserContext(
            user_id="cmd-test",
            role="commander",
            clearance=SecurityMarking(
                Classification.TOP_SECRET,
                frozenset({"OPS", "SIGINT", "IMINT", "LOGISTICS"}),
            ),
        )
        self.low_analyst = UserContext(
            user_id="analyst-low",
            role="analyst",
            clearance=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
        )

    def test_secret_payload_never_routes_to_cloud(self) -> None:
        decision = self.router.route(
            RoutingRequest(
                request_id="req-secret-1",
                actor=self.commander,
                task=TaskProfile.GRAPH_REASONING,
                payload_marking=SecurityMarking(
                    Classification.SECRET, frozenset({"OPS", "SIGINT"})
                ),
                context_tokens=16_000,
                latency_budget_ms=2_000,
                connectivity=ConnectivityMode.CONNECTED,
            )
        )
        self.assertEqual(decision.selected_model, "sovereign-intel-70b-fp8")
        self.assertEqual(
            decision.excluded_candidates["cloud-frontier-osint"],
            "MAC_CLEARANCE_EXCEEDED",
        )
        self.assertTrue(self.router.audit.verify_integrity())

    def test_airgap_forces_edge_local_model(self) -> None:
        decision = self.router.route(
            RoutingRequest(
                request_id="req-airgap-1",
                actor=self.commander,
                task=TaskProfile.TRIAGE,
                payload_marking=SecurityMarking(
                    Classification.RESTRICTED, frozenset({"OPS"})
                ),
                context_tokens=4_000,
                latency_budget_ms=500,
                connectivity=ConnectivityMode.DISCONNECTED_AIRGAP,
            )
        )
        self.assertEqual(decision.selected_model, "edge-tactical-8b-q4")
        self.assertEqual(decision.quantization, "Q4_K_M")
        self.assertEqual(
            decision.excluded_candidates["sovereign-intel-70b-fp8"],
            "AIRGAP_EDGE_ONLY",
        )

    def test_actor_cannot_route_above_own_clearance(self) -> None:
        with self.assertRaises(SecurityError):
            self.router.route(
                RoutingRequest(
                    request_id="req-unauth",
                    actor=self.low_analyst,
                    task=TaskProfile.TRIAGE,
                    payload_marking=SecurityMarking(
                        Classification.SECRET, frozenset({"OPS", "SIGINT"})
                    ),
                    context_tokens=1_000,
                    latency_budget_ms=1_000,
                )
            )
        self.assertTrue(self.router.audit.verify_integrity())

    def test_demo_scenarios_pass(self) -> None:
        out = run_kllm_demo()
        self.assertEqual(len(out["decisions"]), 3)
        self.assertEqual(out["decisions"][0]["selected_model"], "cloud-frontier-osint")
        self.assertEqual(out["decisions"][1]["selected_model"], "sovereign-intel-70b-fp8")
        self.assertEqual(out["decisions"][2]["selected_model"], "edge-tactical-8b-q4")
        self.assertTrue(out["audit_integrity_ok"])


if __name__ == "__main__":
    unittest.main()
