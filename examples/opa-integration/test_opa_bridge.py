"""OPA (abac_policy.rego) & Docker Compose entegrasyon köprüsü testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

INTEGRATION_DIR = Path(__file__).resolve().parent
ENGINE_DIR = INTEGRATION_DIR.parent / "mini-ontology-engine"
for p in (INTEGRATION_DIR, ENGINE_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from engine import (  # noqa: E402
    REDACTED,
    Classification,
    OntologyEngine,
    OntologyObject,
    SecurityError,
    SecurityMarking,
    UserContext,
)
from opa_bridge import (  # noqa: E402
    OPAEnforcedOntologyGateway,
    OPAPolicyClient,
    create_opa_stub_server,
    run_integration_demo,
)


class TestOPABridge(unittest.TestCase):
    def setUp(self) -> None:
        self.server, self.opa_url = create_opa_stub_server()
        self.engine = OntologyEngine()
        self.engine.add_object(
            OntologyObject(
                object_id="asset-opa-1",
                object_type="Asset",
                properties={
                    "name": "Firkateyn-Deneme",
                    "status": "EN_ROUTE",
                    "last_known_region": "Dogu-Akdeniz",
                    "precise_coords": [35.12, 32.88],
                },
                object_marking=SecurityMarking(
                    Classification.RESTRICTED, frozenset({"OPS"})
                ),
                cell_markings={
                    "precise_coords": SecurityMarking(
                        Classification.SECRET, frozenset({"OPS", "SIGINT"})
                    )
                },
            )
        )
        self.analyst = UserContext(
            user_id="analyst-opa",
            role="analyst",
            clearance=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
        )
        self.commander_a = UserContext(
            user_id="cmd-opa-a",
            role="commander",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
        )
        self.commander_b = UserContext(
            user_id="cmd-opa-b",
            role="commander",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
        )
        self.gateway = OPAEnforcedOntologyGateway(
            self.engine, OPAPolicyClient(base_url=self.opa_url)
        )

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_cell_redaction_and_parity_via_opa_http(self) -> None:
        analyst_view = self.gateway.get_object_view(self.analyst, "asset-opa-1")
        self.assertIsNotNone(analyst_view)
        assert analyst_view is not None
        self.assertEqual(analyst_view["properties"]["precise_coords"], REDACTED)
        self.assertIn("precise_coords", analyst_view["redacted_fields"])

        cmd_view = self.gateway.get_object_view(self.commander_a, "asset-opa-1")
        self.assertIsNotNone(cmd_view)
        assert cmd_view is not None
        self.assertEqual(cmd_view["properties"]["precise_coords"], [35.12, 32.88])
        self.assertEqual(cmd_view["redacted_fields"], [])

    def test_separation_of_duties_enforced_by_opa(self) -> None:
        proposal = self.gateway.propose_action(
            self.commander_a,
            "reroute_asset",
            "asset-opa-1",
            {"new_region": "Ege-Guney", "justification": "Test"},
        )
        with self.assertRaises(SecurityError):
            self.gateway.approve_action(self.commander_a, proposal.proposal_id)

        executed = self.gateway.approve_action(self.commander_b, proposal.proposal_id)
        self.assertEqual(executed.status, "EXECUTED")
        self.assertTrue(self.engine.audit.verify_integrity())

    def test_fail_closed_when_opa_unreachable(self) -> None:
        broken_client = OPAPolicyClient(base_url="http://127.0.0.1:1", timeout_sec=0.15)
        broken_gateway = OPAEnforcedOntologyGateway(self.engine, broken_client)
        self.assertIsNone(broken_gateway.get_object_view(self.commander_a, "asset-opa-1"))
        with self.assertRaises(SecurityError):
            broken_gateway.propose_action(
                self.commander_a,
                "reroute_asset",
                "asset-opa-1",
                {"new_region": "Test", "justification": "Unreachable"},
            )

    def test_end_to_end_demo_succeeds(self) -> None:
        summary = run_integration_demo()
        self.assertTrue(summary["policy_file_exists"])
        self.assertEqual(summary["proposal_status"], "EXECUTED")
        self.assertTrue(summary["audit_integrity_ok"])
        self.assertIn("precise_coords", summary["analyst_redacted_fields"])
        self.assertEqual(summary["commander_redacted_fields"], [])


if __name__ == "__main__":
    unittest.main()
