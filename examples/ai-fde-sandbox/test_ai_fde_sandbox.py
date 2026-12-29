"""AI-FDE Şema Kayması (Schema Drift) Sandbox birim ve güvenlik kapısı testleri."""

from __future__ import annotations

import dataclasses
import sys
import unittest
from pathlib import Path

SANDBOX_DIR = Path(__file__).resolve().parent
ENGINE_DIR = SANDBOX_DIR.parent / "mini-ontology-engine"
for p in (SANDBOX_DIR, ENGINE_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from ai_fde_sandbox import (  # noqa: E402
    CanaryPipelineManager,
    detect_schema_drift,
    evaluate_patch_in_sandbox,
    generate_candidate_patch,
    run_ai_fde_demo,
)
from engine import (  # noqa: E402
    Classification,
    SecurityError,
    SecurityMarking,
    UserContext,
)


class TestAIFDESandbox(unittest.TestCase):
    def setUp(self) -> None:
        self.drifted_records = [
            {
                "asset_id": "asset-101",
                "vessel_name": "MV-Test-1",
                "status": "SAILING",
                "region_code": "Marmara",
                "geo_pos": "40.91, 28.75",
                "sigint_emitter_id": "SIG-778",
            }
        ]
        self.fde_lead = UserContext(
            user_id="fde-lead-test",
            role="fde_lead",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
        )

    def test_drift_detection_and_valid_patch_promotion(self) -> None:
        drift = detect_schema_drift(self.drifted_records)
        self.assertTrue(drift.has_drift)
        self.assertIn("name", drift.missing_required)
        self.assertIn("vessel_name", drift.unmapped_fields)
        self.assertIn("SAILING", drift.invalid_enums["status"])

        patch = generate_candidate_patch(drift, self.drifted_records)
        self.assertEqual(patch.field_renames["vessel_name"], "name")
        self.assertEqual(patch.field_renames["geo_pos"], "precise_coords")
        self.assertIn("sigint_emitter_id", patch.cell_markings)
        self.assertEqual(
            patch.cell_markings["sigint_emitter_id"].classification,
            Classification.SECRET,
        )

        eval_result = evaluate_patch_in_sandbox(patch, self.drifted_records)
        self.assertTrue(eval_result.passed)
        self.assertTrue(eval_result.security_guard_ok)
        self.assertEqual(eval_result.schema_conformance_rate, 1.0)
        self.assertEqual(eval_result.abac_leakage_rate, 0.0)

        manager = CanaryPipelineManager()
        promo = manager.promote_patch(self.fde_lead, patch, eval_result)
        self.assertEqual(promo["status"], "PROMOTED_CANARY")
        self.assertTrue(manager.audit.verify_integrity())

    def test_security_downgrade_patch_is_blocked(self) -> None:
        drift = detect_schema_drift(self.drifted_records)
        patch = generate_candidate_patch(drift, self.drifted_records)
        downgraded = dataclasses.replace(
            patch,
            patch_id="patch-bad-01",
            cell_markings={
                **patch.cell_markings,
                "precise_coords": SecurityMarking(
                    Classification.RESTRICTED, frozenset({"OPS"})
                ),
            },
        )
        eval_result = evaluate_patch_in_sandbox(downgraded, self.drifted_records)
        self.assertFalse(eval_result.passed)
        self.assertFalse(eval_result.security_guard_ok)
        self.assertTrue(
            any("SECURITY_DOWNGRADE_BLOCKED" in r for r in eval_result.blocked_reasons)
        )

        manager = CanaryPipelineManager()
        with self.assertRaises(SecurityError):
            manager.promote_patch(self.fde_lead, downgraded, eval_result)

    def test_self_approval_blocked_and_rollback_works(self) -> None:
        drift = detect_schema_drift(self.drifted_records)
        patch = generate_candidate_patch(drift, self.drifted_records)
        eval_result = evaluate_patch_in_sandbox(patch, self.drifted_records)

        agent_actor = UserContext(
            user_id="ai-fde-agent",
            role="fde_lead",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
        )
        manager = CanaryPipelineManager()
        with self.assertRaises(SecurityError):
            manager.promote_patch(agent_actor, patch, eval_result)

        manager.promote_patch(self.fde_lead, patch, eval_result)
        self.assertEqual(manager.active_patch, patch)
        restored = manager.rollback(self.fde_lead, reason="Canary anomaly detected")
        self.assertIsNone(restored)
        self.assertIsNone(manager.active_patch)
        self.assertTrue(manager.audit.verify_integrity())

    def test_end_to_end_demo_report(self) -> None:
        report = run_ai_fde_demo()
        self.assertTrue(report["drift_detected"])
        self.assertTrue(report["candidate_eval_passed"])
        self.assertEqual(report["abac_leakage_rate"], 0.0)
        self.assertTrue(report["unsafe_downgrade_blocked"])
        self.assertTrue(report["audit_integrity_ok"])


if __name__ == "__main__":
    unittest.main()
