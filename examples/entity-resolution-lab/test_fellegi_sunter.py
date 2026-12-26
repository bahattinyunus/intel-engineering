"""Fellegi-Sunter varlık çözümleme laboratuvarı birim ve benchmark testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from fellegi_sunter import (  # noqa: E402
    SourceRecord,
    haversine_km,
    jaro_winkler,
    run_benchmark,
    score_pair,
)


class TestFellegiSunterLab(unittest.TestCase):
    def test_jaro_winkler_and_haversine(self) -> None:
        self.assertEqual(jaro_winkler("KARADENIZ", "KARADENIZ"), 1.0)
        self.assertGreater(jaro_winkler("KARADENIZ", "KARADENZ"), 0.90)
        self.assertLess(jaro_winkler("KARADENIZ", "MARMARA"), 0.60)
        self.assertEqual(jaro_winkler("KARADENIZ", "XYZ123"), 0.0)

        # Aynı nokta 0 km
        self.assertAlmostEqual(haversine_km(41.0, 29.0, 41.0, 29.0), 0.0, places=4)
        # İstanbul - Ankara yaklaşık 350 km
        dist = haversine_km(41.0082, 28.9784, 39.9334, 32.8597)
        self.assertTrue(330.0 < dist < 370.0)

    def test_spoofing_impossible_speed_is_blocked(self) -> None:
        a = SourceRecord(
            "a1", "AIS", "MV-TEST", "IMO1234567", 41.20, 39.80,
            "2026-12-26T08:00:00Z", "CARGO", "E1",
        )
        b = SourceRecord(
            "a2", "AIS", "MV-TEST", "IMO1234567", 44.80, 36.20,
            "2026-12-26T08:15:00Z", "CARGO", "E-SPOOF",
        )
        ps = score_pair(a, b)
        self.assertFalse(ps.kinematic_ok)
        self.assertGreater(ps.implied_speed_kmh, 500.0)
        self.assertEqual(ps.decision, "NON_MATCH")

    def test_benchmark_meets_quality_thresholds(self) -> None:
        report = run_benchmark()
        self.assertGreaterEqual(report["precision"], 0.95)
        self.assertGreaterEqual(report["f1"], 0.90)
        self.assertGreaterEqual(report["spoof_blocked_pairs"], 1)
        self.assertGreater(report["blocking_reduction"], 0.50)


if __name__ == "__main__":
    unittest.main()
