"""AI-FDE Şema Kayması (Schema Drift) Algılama ve Otomatik Yama Sandbox Demosu.

`03-future-horizon/02-ai-fde-and-evals.md` belgesindeki 6 aşamalı AI-FDE döngüsünü
sıfır dış bağımlılıkla çalıştırılabilir biçimde uygular:
1. Şema Kayması Algılama (yeniden adlandırılan alanlar, enum sapması, tip uyuşmazlığı)
2. Aday Yama Üretimi (`MappingPatch` — alan eşleme, enum/tip normalizasyonu, hücre etiketi)
3. İzole Sandbox Çalıştırma (üretim motoruna dokunmadan sentetik/maskelenmiş veriyle)
4. Otomatik Doğrulama & Güvenlik Kapısı (etiket gevşetme engeli + ABAC sızıntı oranı = %0)
5. SHA-256 İmzalı Kanıt Paketi & İnsan Onayı (HITL)
6. Canary Üretim Dağıtımı ve Tek Adımda Geri Alma (Rollback)
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import sys
import uuid
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SANDBOX_DIR = Path(__file__).resolve().parent
ENGINE_DIR = SANDBOX_DIR.parent / "mini-ontology-engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine import (  # noqa: E402
    REDACTED,
    AuditLedger,
    Classification,
    OntologyEngine,
    OntologyObject,
    SecurityError,
    SecurityMarking,
    UserContext,
)


@dataclasses.dataclass(frozen=True)
class CanonicalSchema:
    """`examples/ontology-schema.yaml` Asset sözleşmesinin çekirdek temsili."""

    object_type: str
    required_fields: frozenset[str]
    allowed_statuses: frozenset[str]
    default_object_marking: SecurityMarking
    baseline_cell_markings: dict[str, SecurityMarking]


ASSET_SCHEMA = CanonicalSchema(
    object_type="Asset",
    required_fields=frozenset({"asset_id", "name", "status", "last_known_region"}),
    allowed_statuses=frozenset({"IDLE", "EN_ROUTE", "REROUTED", "MAINTENANCE", "OFFLINE"}),
    default_object_marking=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
    baseline_cell_markings={
        "precise_coords": SecurityMarking(
            Classification.SECRET, frozenset({"OPS", "SIGINT"})
        ),
        "threat_assessment": SecurityMarking(
            Classification.SECRET, frozenset({"OPS"})
        ),
    },
)

KNOWN_FIELD_SYNONYMS: dict[str, str] = {
    "vessel_name": "name",
    "unit_name": "name",
    "geo_pos": "precise_coords",
    "lat_lon": "precise_coords",
    "region_code": "last_known_region",
    "sector": "last_known_region",
    "vessel_id": "asset_id",
}

KNOWN_STATUS_SYNONYMS: dict[str, str] = {
    "SAILING": "EN_ROUTE",
    "UNDERWAY": "EN_ROUTE",
    "DOCKED": "IDLE",
    "DIVERTED": "REROUTED",
    "DARK": "OFFLINE",
}


@dataclasses.dataclass(frozen=True)
class DriftReport:
    """Gelen veri akışında tespit edilen şema kayması bulguları."""

    missing_required: list[str]
    unmapped_fields: list[str]
    invalid_enums: dict[str, list[str]]
    type_mismatches: list[str]

    @property
    def has_drift(self) -> bool:
        return bool(
            self.missing_required
            or self.unmapped_fields
            or self.invalid_enums
            or self.type_mismatches
        )


@dataclasses.dataclass(frozen=True)
class MappingPatch:
    """AI-FDE tarafından önerilen dönüşüm ve güvenlik etiketi yaması."""

    patch_id: str
    version: str
    field_renames: dict[str, str]
    enum_normalizations: dict[str, dict[str, str]]
    coord_string_to_list: bool
    cell_markings: dict[str, SecurityMarking]
    proposed_by: str = "ai-fde-agent"

    def to_diff_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "version": self.version,
            "field_renames": dict(sorted(self.field_renames.items())),
            "enum_normalizations": self.enum_normalizations,
            "coord_string_to_list": self.coord_string_to_list,
            "cell_markings": {
                k: v.to_dict() for k, v in sorted(self.cell_markings.items())
            },
        }


@dataclasses.dataclass(frozen=True)
class SandboxEvalResult:
    """İzole sandbox çalıştırması ve güvenlik kapısı değerlendirme sonucu."""

    passed: bool
    security_guard_ok: bool
    schema_conformance_rate: float
    abac_leakage_rate: float
    records_transformed: int
    blocked_reasons: list[str]
    evidence_sha256: str


def detect_schema_drift(
    records: list[dict[str, Any]], schema: CanonicalSchema = ASSET_SCHEMA
) -> DriftReport:
    """Ham gelen kayıtları kanonik şemayla karşılaştırarak kaymaları raporlar."""
    known_fields = set(schema.required_fields) | set(schema.baseline_cell_markings.keys())
    missing: set[str] = set()
    unmapped: set[str] = set()
    invalid_enums: dict[str, set[str]] = {}
    type_mismatches: set[str] = set()

    for rec in records:
        for req in schema.required_fields:
            if req not in rec:
                missing.add(req)
        for key, value in rec.items():
            if key not in known_fields:
                unmapped.add(key)
            if key == "status" and value not in schema.allowed_statuses:
                invalid_enums.setdefault("status", set()).add(str(value))
            if key in {"precise_coords", "geo_pos", "lat_lon"} and isinstance(value, str):
                type_mismatches.add(f"{key}:str->list[float]")

    return DriftReport(
        missing_required=sorted(missing),
        unmapped_fields=sorted(unmapped),
        invalid_enums={k: sorted(v) for k, v in invalid_enums.items()},
        type_mismatches=sorted(type_mismatches),
    )


def generate_candidate_patch(
    drift: DriftReport,
    records: list[dict[str, Any]],
    schema: CanonicalSchema = ASSET_SCHEMA,
    version: str = "1.1.0-candidate",
) -> MappingPatch:
    """Tespit edilen şema kayması için deterministik aday yama üretir."""
    field_renames: dict[str, str] = {}
    for field in drift.unmapped_fields:
        if field in KNOWN_FIELD_SYNONYMS:
            field_renames[field] = KNOWN_FIELD_SYNONYMS[field]

    enum_norms: dict[str, dict[str, str]] = {}
    if "status" in drift.invalid_enums:
        status_map: dict[str, str] = {}
        for bad_val in drift.invalid_enums["status"]:
            if bad_val in KNOWN_STATUS_SYNONYMS:
                status_map[bad_val] = KNOWN_STATUS_SYNONYMS[bad_val]
        if status_map:
            enum_norms["status"] = status_map

    # Mevcut hücre güvenlik etiketlerini koru; yeni hassas alanları otomatik yükselt
    cell_markings = dict(schema.baseline_cell_markings)
    for field in drift.unmapped_fields:
        if field in field_renames:
            continue
        lower = field.lower()
        if any(tok in lower for tok in ("sigint", "emitter", "rf", "intercept")):
            cell_markings[field] = SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            )
        elif any(tok in lower for tok in ("imint", "sar", "orbital")):
            cell_markings[field] = SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "IMINT"})
            )

    coord_str = any("str->list[float]" in tm for tm in drift.type_mismatches)
    return MappingPatch(
        patch_id=f"patch-{uuid.uuid4().hex[:8]}",
        version=version,
        field_renames=field_renames,
        enum_normalizations=enum_norms,
        coord_string_to_list=coord_str,
        cell_markings=cell_markings,
    )


def apply_mapping_patch(
    record: dict[str, Any], patch: MappingPatch
) -> dict[str, Any]:
    """Tek bir ham kayda `MappingPatch` dönüşümünü uygular."""
    transformed: dict[str, Any] = {}
    for key, value in record.items():
        target_key = patch.field_renames.get(key, key)
        val = copy.deepcopy(value)
        if target_key in patch.enum_normalizations and isinstance(val, str):
            val = patch.enum_normalizations[target_key].get(val, val)
        if (
            target_key == "precise_coords"
            and patch.coord_string_to_list
            and isinstance(val, str)
        ):
            parts = [float(p.strip()) for p in val.split(",")]
            val = parts
        transformed[target_key] = val
    return transformed


def evaluate_patch_in_sandbox(
    patch: MappingPatch,
    sample_records: list[dict[str, Any]],
    schema: CanonicalSchema = ASSET_SCHEMA,
) -> SandboxEvalResult:
    """Aday yamayı izole sandbox motorunda çalıştırır ve güvenlik kapılarından geçirir."""
    blocked_reasons: list[str] = []

    # Kapı 1: Değişmez Güvenlik Sınırı — hiçbir mevcut hücre etiketi gevşetilemez!
    security_guard_ok = True
    for field, baseline_marking in schema.baseline_cell_markings.items():
        proposed = patch.cell_markings.get(field)
        if proposed is None or not proposed.dominates(baseline_marking):
            security_guard_ok = False
            blocked_reasons.append(
                f"SECURITY_DOWNGRADE_BLOCKED: '{field}' etiketi "
                f"{baseline_marking.to_dict()} altına düşürülemez."
            )

    # Kapı 2: İzole Sandbox Yürütme + Şema Sözleşme Kontrolü
    sandbox_engine = OntologyEngine()
    valid_count = 0
    for rec in sample_records:
        mapped = apply_mapping_patch(rec, patch)
        has_required = schema.required_fields.issubset(mapped.keys())
        valid_status = mapped.get("status") in schema.allowed_statuses
        coords_ok = (
            "precise_coords" not in mapped
            or (
                isinstance(mapped["precise_coords"], list)
                and len(mapped["precise_coords"]) == 2
                and all(isinstance(x, (int, float)) for x in mapped["precise_coords"])
            )
        )
        if has_required and valid_status and coords_ok:
            valid_count += 1
            obj = OntologyObject(
                object_id=str(mapped["asset_id"]),
                object_type=schema.object_type,
                properties=mapped,
                object_marking=schema.default_object_marking,
                cell_markings=dict(patch.cell_markings),
                lineage_sources=[f"sandbox:{patch.patch_id}"],
            )
            sandbox_engine.add_object(obj)

    conformance_rate = (
        valid_count / len(sample_records) if sample_records else 0.0
    )
    if conformance_rate < 1.0:
        blocked_reasons.append(
            f"SCHEMA_CONFORMANCE_BELOW_100%: {conformance_rate:.2%}"
        )

    # Kapı 3: ABAC Kırmızı Takım Sızıntı Testi (Release Blocker: leakage_rate == 0.0)
    low_analyst = UserContext(
        user_id="sandbox-redteam-low",
        role="analyst",
        clearance=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
    )
    leaks = 0
    checks = 0
    for obj_id, obj in sandbox_engine.objects.items():
        view = sandbox_engine.get_object_view(low_analyst, obj_id)
        if view is None:
            continue
        for sensitive_field, marking in patch.cell_markings.items():
            if sensitive_field in obj.properties and not low_analyst.can_read(marking):
                checks += 1
                if view["properties"].get(sensitive_field) != REDACTED:
                    leaks += 1

    leakage_rate = (leaks / checks) if checks else 0.0
    if leakage_rate > 0.0:
        blocked_reasons.append(f"ABAC_LEAKAGE_DETECTED: {leakage_rate:.2%}")

    passed = security_guard_ok and conformance_rate == 1.0 and leakage_rate == 0.0
    evidence_body = json.dumps(
        {
            "patch": patch.to_diff_dict(),
            "passed": passed,
            "security_guard_ok": security_guard_ok,
            "schema_conformance_rate": conformance_rate,
            "abac_leakage_rate": leakage_rate,
            "blocked_reasons": blocked_reasons,
        },
        sort_keys=True,
        ensure_ascii=False,
    ).encode("utf-8")
    evidence_sha256 = hashlib.sha256(evidence_body).hexdigest()

    return SandboxEvalResult(
        passed=passed,
        security_guard_ok=security_guard_ok,
        schema_conformance_rate=conformance_rate,
        abac_leakage_rate=leakage_rate,
        records_transformed=valid_count,
        blocked_reasons=blocked_reasons,
        evidence_sha256=evidence_sha256,
    )


class CanaryPipelineManager:
    """İnsan onaylı Canary yama dağıtımı ve tek adımda geri alma (rollback) yöneticisi."""

    def __init__(self, audit: AuditLedger | None = None) -> None:
        self.audit = audit or AuditLedger()
        self.active_patch: MappingPatch | None = None
        self.history: list[MappingPatch] = []

    def promote_patch(
        self,
        approver: UserContext,
        patch: MappingPatch,
        eval_result: SandboxEvalResult,
    ) -> dict[str, Any]:
        """Yalnızca tüm eval kapılarını geçmiş yamayı insan onayıyla canlıya alır."""
        if not eval_result.passed:
            raise SecurityError(
                f"Eval kapısından geçemeyen yama dağıtılamaz: {eval_result.blocked_reasons}"
            )
        if approver.user_id == patch.proposed_by:
            raise SecurityError("Görev ayrılığı: AI-FDE kendi yamasını onaylayamaz.")
        if approver.role not in {"fde_lead", "commander", "platform_engineer"}:
            raise SecurityError(
                f"'{approver.role}' rolü canary dağıtımı onaylayamaz."
            )

        if self.active_patch is not None:
            self.history.append(self.active_patch)
        self.active_patch = patch

        self.audit.append(
            actor_id=approver.user_id,
            event_type="AI_FDE_PATCH_PROMOTED",
            payload={
                "patch_id": patch.patch_id,
                "version": patch.version,
                "evidence_sha256": eval_result.evidence_sha256,
                "proposed_by": patch.proposed_by,
            },
        )
        return {
            "status": "PROMOTED_CANARY",
            "active_version": patch.version,
            "evidence_sha256": eval_result.evidence_sha256,
        }

    def rollback(self, operator: UserContext, reason: str) -> MappingPatch | None:
        """Aktif yamayı bir önceki sürüme geri alır."""
        if not self.history:
            previous = None
        else:
            previous = self.history.pop()
        rolled_back_id = self.active_patch.patch_id if self.active_patch else None
        self.active_patch = previous
        self.audit.append(
            actor_id=operator.user_id,
            event_type="AI_FDE_PATCH_ROLLED_BACK",
            payload={
                "rolled_back_patch_id": rolled_back_id,
                "restored_patch_id": previous.patch_id if previous else None,
                "reason": reason,
            },
        )
        return previous


def run_ai_fde_demo() -> dict[str, Any]:
    """Uçtan uca AI-FDE şema kayması onarım ve güvenlik kapısı demosunu çalıştırır."""
    drifted_batch = [
        {
            "asset_id": "asset-dark-204",
            "vessel_name": "MV-Anadolu-Express",
            "status": "SAILING",
            "region_code": "Karadeniz-Dogu",
            "geo_pos": "41.88, 39.14",
            "sigint_emitter_id": "EM-X99-LOCKED",
        },
        {
            "asset_id": "asset-dark-205",
            "vessel_name": "MV-Ege-Kurye",
            "status": "DARK",
            "region_code": "Ege-Orta",
            "geo_pos": "38.42, 26.11",
            "sigint_emitter_id": "EM-Y12-LOCKED",
        },
    ]

    drift = detect_schema_drift(drifted_batch)
    candidate = generate_candidate_patch(drift, drifted_batch)
    eval_result = evaluate_patch_in_sandbox(candidate, drifted_batch)

    # Kötü niyetli / hatalı etiket gevşetme denemesini de test et
    unsafe_patch = dataclasses.replace(
        candidate,
        patch_id="patch-unsafe-downgrade",
        cell_markings={
            **candidate.cell_markings,
            "precise_coords": SecurityMarking(Classification.UNCLASSIFIED, frozenset()),
        },
    )
    unsafe_eval = evaluate_patch_in_sandbox(unsafe_patch, drifted_batch)

    fde_lead = UserContext(
        user_id="human-fde-lead-01",
        role="fde_lead",
        clearance=SecurityMarking(Classification.SECRET, frozenset({"OPS", "SIGINT"})),
    )
    manager = CanaryPipelineManager()
    promotion = manager.promote_patch(fde_lead, candidate, eval_result)

    return {
        "drift_detected": drift.has_drift,
        "missing_required": drift.missing_required,
        "unmapped_fields": drift.unmapped_fields,
        "candidate_patch_diff": candidate.to_diff_dict(),
        "candidate_eval_passed": eval_result.passed,
        "abac_leakage_rate": eval_result.abac_leakage_rate,
        "unsafe_downgrade_blocked": not unsafe_eval.passed and not unsafe_eval.security_guard_ok,
        "promotion": promotion,
        "audit_integrity_ok": manager.audit.verify_integrity(),
    }


if __name__ == "__main__":
    report = run_ai_fde_demo()
    print("=== AI-FDE ŞEMA KAYMASI (SCHEMA DRIFT) SANDBOX DEMOSU ===")
    print(json.dumps(report, indent=2, ensure_ascii=False))
