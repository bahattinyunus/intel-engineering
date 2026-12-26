"""`mini-ontology-engine`, YAML şeması ve Docker Compose doğrulama testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml

ENGINE_DIR = Path(__file__).resolve().parent
EXAMPLES_DIR = ENGINE_DIR.parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine import (  # noqa: E402
    REDACTED,
    Classification,
    MCPToolGateway,
    OntologyEngine,
    OntologyLink,
    OntologyObject,
    SecurityError,
    SecurityMarking,
    UserContext,
)


class TestOntologyEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = OntologyEngine()
        self.gateway = MCPToolGateway(self.engine)

        self.analyst_ops = UserContext(
            user_id="u-analyst",
            role="analyst",
            clearance=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
        )
        self.analyst_no_comp = UserContext(
            user_id="u-nocomp",
            role="analyst",
            clearance=SecurityMarking(Classification.TOP_SECRET, frozenset()),
        )
        self.commander = UserContext(
            user_id="u-cmd",
            role="commander",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT", "LOGISTICS"})
            ),
        )
        self.second_commander = UserContext(
            user_id="u-cmd-2",
            role="commander",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT", "LOGISTICS"})
            ),
        )

        self.asset = OntologyObject(
            object_id="asset-1",
            object_type="Asset",
            properties={
                "name": "Birim-A",
                "status": "EN_ROUTE",
                "last_known_region": "R1",
                "precise_coords": [41.0, 39.0],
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
        self.secret_mission = OntologyObject(
            object_id="mission-1",
            object_type="Mission",
            properties={"title": "Gizli Gorev"},
            object_marking=SecurityMarking(Classification.SECRET, frozenset({"OPS"})),
        )
        self.public_order = OntologyObject(
            object_id="order-1",
            object_type="SupplyOrder",
            properties={"item_code": "BOLT-9"},
            object_marking=SecurityMarking(
                Classification.RESTRICTED, frozenset({"OPS"})
            ),
        )
        self.engine.add_object(self.asset)
        self.engine.add_object(self.secret_mission)
        self.engine.add_object(self.public_order)

        self.engine.add_link(
            OntologyLink(
                link_id="l-open",
                link_type="requires_part",
                source_id="asset-1",
                target_id="order-1",
                marking=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
            )
        )
        self.engine.add_link(
            OntologyLink(
                link_id="l-secret",
                link_type="assigned_to",
                source_id="asset-1",
                target_id="mission-1",
                marking=SecurityMarking(Classification.SECRET, frozenset({"OPS"})),
            )
        )

    def test_cell_level_abac_redaction_and_compartment(self) -> None:
        view_low = self.engine.get_object_view(self.analyst_ops, "asset-1")
        self.assertIsNotNone(view_low)
        assert view_low is not None
        self.assertEqual(view_low["properties"]["name"], "Birim-A")
        self.assertEqual(view_low["properties"]["precise_coords"], REDACTED)
        self.assertIn("precise_coords", view_low["redacted_fields"])

        # TOP_SECRET olsa bile OPS kompartmanı yoksa nesneye erişemez
        view_nocomp = self.engine.get_object_view(self.analyst_no_comp, "asset-1")
        self.assertIsNone(view_nocomp)

        # Komutan tüm hücreleri açık görür
        view_cmd = self.engine.get_object_view(self.commander, "asset-1")
        self.assertIsNotNone(view_cmd)
        assert view_cmd is not None
        self.assertEqual(view_cmd["properties"]["precise_coords"], [41.0, 39.0])

    def test_graph_traversal_prevents_existence_leakage(self) -> None:
        low_edges = self.engine.traverse_links(self.analyst_ops, "asset-1")
        self.assertEqual([e["to"] for e in low_edges], ["order-1"])

        cmd_edges = self.engine.traverse_links(self.commander, "asset-1")
        self.assertEqual(
            {e["to"] for e in cmd_edges},
            {"order-1", "mission-1"},
        )

    def test_entity_resolution_lub_propagation_and_lineage(self) -> None:
        obs1 = OntologyObject(
            object_id="obs-1",
            object_type="Observation",
            properties={"label": "Açık Gözlem"},
            object_marking=SecurityMarking(Classification.UNCLASSIFIED),
        )
        obs2 = OntologyObject(
            object_id="obs-2",
            object_type="Observation",
            properties={"coords": [40.1, 30.2]},
            object_marking=SecurityMarking(
                Classification.SECRET, frozenset({"SIGINT"})
            ),
        )
        merged, decision = self.engine.resolver.resolve_and_merge(
            self.commander, "entity-merged-1", "Asset", [obs1, obs2], match_score=0.95
        )
        self.assertEqual(merged.object_marking.classification, Classification.SECRET)
        self.assertEqual(merged.object_marking.compartments, frozenset({"SIGINT"}))
        self.assertEqual(merged.lineage_sources, ["obs-1", "obs-2"])
        self.assertTrue(decision.reversible)

    def test_mcp_gateway_cannot_exceed_user_clearance(self) -> None:
        res_denied = self.gateway.invoke_tool(
            self.analyst_ops, "get_object", {"object_id": "mission-1"}
        )
        self.assertFalse(res_denied["ok"])
        self.assertEqual(res_denied["error"], "ACCESS_DENIED_OR_NOT_FOUND")

        res_cell = self.gateway.invoke_tool(
            self.analyst_ops, "get_object", {"object_id": "asset-1"}
        )
        self.assertTrue(res_cell["ok"])
        self.assertEqual(res_cell["data"]["properties"]["precise_coords"], REDACTED)

    def test_hitl_simulation_separation_of_duties_and_execution(self) -> None:
        proposal = self.engine.propose_action(
            self.analyst_ops,
            "reroute_asset",
            "asset-1",
            {"new_region": "R2", "justification": "Risk azaltimi"},
        )
        self.assertEqual(proposal.status, "PENDING_APPROVAL")
        self.assertEqual(self.engine.objects["asset-1"].properties["status"], "EN_ROUTE")
        self.assertTrue(proposal.simulation_report["dry_run"])

        # Yetkisiz rol onaylayamaz
        with self.assertRaises(SecurityError):
            self.engine.approve_action(self.analyst_ops, proposal.proposal_id)

        # Komutan kendisinin önerdiği aksiyonu onaylayamaz (görev ayrılığı)
        self_prop = self.engine.propose_action(
            self.commander,
            "reroute_asset",
            "asset-1",
            {"new_region": "R3", "justification": "Kendi onerisi"},
        )
        with self.assertRaises(SecurityError):
            self.engine.approve_action(self.commander, self_prop.proposal_id)

        # Farklı yetkili komutan onaylar ve durum atomik güncellenir
        done = self.engine.approve_action(self.second_commander, proposal.proposal_id)
        self.assertEqual(done.status, "EXECUTED")
        self.assertEqual(self.engine.objects["asset-1"].properties["status"], "REROUTED")
        self.assertEqual(
            self.engine.objects["asset-1"].properties["last_known_region"], "R2"
        )

    def test_audit_ledger_detects_tampering(self) -> None:
        self.engine.get_object_view(self.analyst_ops, "asset-1")
        self.engine.get_object_view(self.commander, "asset-1")
        self.assertTrue(self.engine.audit.verify_integrity())

        # Kayıt içeriğini kurcala
        self.engine.audit.entries[0].payload["object_id"] = "tampered-id"
        self.assertFalse(self.engine.audit.verify_integrity())

    def test_yaml_schema_and_compose_validity(self) -> None:
        schema_path = EXAMPLES_DIR / "ontology-schema.yaml"
        compose_path = EXAMPLES_DIR / "docker-compose.yml"

        schema = yaml.safe_load(schema_path.read_text(encoding="utf-8"))
        for key in ("ontology", "version", "objects", "links", "actions"):
            self.assertIn(key, schema)
        obj_names = {o["name"] for o in schema["objects"]}
        self.assertTrue({"Asset", "SensorNode", "Observation", "Mission", "SupplyOrder"}.issubset(obj_names))
        self.assertGreaterEqual(len(schema["links"]), 4)
        self.assertGreaterEqual(len(schema["actions"]), 3)

        compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
        self.assertIn("services", compose)
        expected_services = {"redpanda", "minio", "neo4j", "qdrant", "opa", "ollama"}
        self.assertTrue(expected_services.issubset(set(compose["services"].keys())))
        self.assertEqual(compose["services"]["ollama"]["profiles"], ["ai"])


if __name__ == "__main__":
    unittest.main()
