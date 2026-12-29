"""k-LLM Egemen (Sovereign) Model Yönlendirici ve DDIL/Air-Gapped Düşüş Laboratuvarı.

`03-future-horizon/01-k-llm-sovereign-ai.md` belgesindeki model bağımsız yönlendirme
mimarisini sıfır dış bağımlılıkla uygular:
- Zorunlu MAC/ABAC gizlilik sınırı: RESTRICTED/SECRET/TOP_SECRET veya kompartmanlı
  veriler asla dış bulut modellerine yönlendirilemez (Zero Exfiltration).
- DDIL & Air-Gapped dayanıklılığı: Bağlantı kesildiğinde uç (edge) Q4 kuantize
  modellere kesintisiz düşüş (graceful degradation).
- Görev karmaşıklığı, gecikme bütçesi (p95), bağlam penceresi ve maliyet optimizasyonu.
- OpenTelemetry GenAI semantik iz (trace) kaydı ve SHA-256 AuditLedger denetim izi.
"""

from __future__ import annotations

import dataclasses
import enum
import json
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROUTER_DIR = Path(__file__).resolve().parent
ENGINE_DIR = ROUTER_DIR.parent / "mini-ontology-engine"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine import (  # noqa: E402
    AuditLedger,
    Classification,
    SecurityError,
    SecurityMarking,
    UserContext,
)


class ConnectivityMode(enum.Enum):
    """Ağ bağlantı durumu (DDIL / Air-Gapped spektrumu)."""

    CONNECTED = "CONNECTED"
    DEGRADED = "DEGRADED"
    DISCONNECTED_AIRGAP = "DISCONNECTED_AIRGAP"


class DeploymentTier(enum.Enum):
    """Model konuşlandırma katmanı."""

    EDGE_LOCAL = "EDGE_LOCAL"
    ON_PREM_SOVEREIGN = "ON_PREM_SOVEREIGN"
    CLOUD_EXTERNAL = "CLOUD_EXTERNAL"


class TaskProfile(enum.Enum):
    """İstihbarat iş akışı görev profili."""

    TRIAGE = "TRIAGE"
    SYNTHESIS = "SYNTHESIS"
    GRAPH_REASONING = "GRAPH_REASONING"
    CODE_PATCH = "CODE_PATCH"


@dataclasses.dataclass(frozen=True)
class ModelEndpoint:
    """Yönlendiriciye kayıtlı tekil açık ağırlıklı veya harici LLM uç noktası."""

    model_id: str
    tier: DeploymentTier
    quantization: str
    max_clearance: SecurityMarking
    max_context_tokens: int
    p95_latency_ms: int
    cost_per_1k_tokens: float
    reasoning_score: float
    supported_tasks: frozenset[TaskProfile]
    healthy: bool = True


@dataclasses.dataclass(frozen=True)
class RoutingRequest:
    """Yönlendirilecek ajan çıkarım isteği."""

    request_id: str
    actor: UserContext
    task: TaskProfile
    payload_marking: SecurityMarking
    context_tokens: int
    latency_budget_ms: int
    connectivity: ConnectivityMode = ConnectivityMode.CONNECTED
    prefer_low_cost: bool = False


@dataclasses.dataclass(frozen=True)
class RoutingDecision:
    """Seçilen model, elenen adaylar ve OpenTelemetry GenAI semantik özeti."""

    request_id: str
    selected_model: str
    selected_tier: str
    quantization: str
    estimated_latency_ms: int
    excluded_candidates: dict[str, str]
    otel_span: dict[str, Any]


def default_model_registry() -> list[ModelEndpoint]:
    """Referans 3 katmanlı (Edge / Sovereign On-Prem / External Cloud) model havuzu."""
    all_comps = frozenset({"OPS", "SIGINT", "IMINT", "LOGISTICS"})
    edge_comps = frozenset({"OPS", "SIGINT", "IMINT"})
    return [
        ModelEndpoint(
            model_id="edge-tactical-8b-q4",
            tier=DeploymentTier.EDGE_LOCAL,
            quantization="Q4_K_M",
            max_clearance=SecurityMarking(Classification.SECRET, edge_comps),
            max_context_tokens=32_000,
            p95_latency_ms=180,
            cost_per_1k_tokens=0.0,
            reasoning_score=0.78,
            supported_tasks=frozenset({TaskProfile.TRIAGE, TaskProfile.SYNTHESIS}),
        ),
        ModelEndpoint(
            model_id="sovereign-intel-70b-fp8",
            tier=DeploymentTier.ON_PREM_SOVEREIGN,
            quantization="FP8",
            max_clearance=SecurityMarking(Classification.TOP_SECRET, all_comps),
            max_context_tokens=128_000,
            p95_latency_ms=950,
            cost_per_1k_tokens=0.0004,
            reasoning_score=0.93,
            supported_tasks=frozenset(
                {
                    TaskProfile.TRIAGE,
                    TaskProfile.SYNTHESIS,
                    TaskProfile.GRAPH_REASONING,
                    TaskProfile.CODE_PATCH,
                }
            ),
        ),
        ModelEndpoint(
            model_id="cloud-frontier-osint",
            tier=DeploymentTier.CLOUD_EXTERNAL,
            quantization="API_MANAGED",
            max_clearance=SecurityMarking(Classification.UNCLASSIFIED, frozenset()),
            max_context_tokens=200_000,
            p95_latency_ms=1_400,
            cost_per_1k_tokens=0.008,
            reasoning_score=0.97,
            supported_tasks=frozenset(
                {
                    TaskProfile.SYNTHESIS,
                    TaskProfile.GRAPH_REASONING,
                    TaskProfile.CODE_PATCH,
                }
            ),
        ),
    ]


class SovereignModelRouter:
    """MAC/ABAC ve DDIL farkındalıklı k-LLM yönlendirici."""

    def __init__(
        self,
        models: list[ModelEndpoint] | None = None,
        audit: AuditLedger | None = None,
    ) -> None:
        self.models = list(models) if models is not None else default_model_registry()
        self.audit = audit or AuditLedger()

    def route(self, req: RoutingRequest) -> RoutingDecision:
        """İsteği güvenlik, bağlantı ve performans kısıtlarına göre en uygun modele yönlendirir."""
        if not req.actor.can_read(req.payload_marking):
            self.audit.append(
                actor_id=req.actor.user_id,
                event_type="KLLM_ROUTE_DENIED",
                payload={
                    "request_id": req.request_id,
                    "reason": "ACTOR_CLEARANCE_INSUFFICIENT",
                },
            )
            raise SecurityError(
                f"Kullanıcı '{req.actor.user_id}' bu veri etiketini işleyecek yetkiye sahip değil."
            )

        excluded: dict[str, str] = {}
        eligible: list[ModelEndpoint] = []

        for model in self.models:
            if not model.healthy:
                excluded[model.model_id] = "ENDPOINT_UNHEALTHY"
                continue
            if not model.max_clearance.dominates(req.payload_marking):
                excluded[model.model_id] = "MAC_CLEARANCE_EXCEEDED"
                continue
            if (
                req.connectivity == ConnectivityMode.DISCONNECTED_AIRGAP
                and model.tier != DeploymentTier.EDGE_LOCAL
            ):
                excluded[model.model_id] = "AIRGAP_EDGE_ONLY"
                continue
            if (
                req.connectivity == ConnectivityMode.DEGRADED
                and model.tier == DeploymentTier.CLOUD_EXTERNAL
            ):
                excluded[model.model_id] = "DDIL_CLOUD_BLOCKED"
                continue
            if req.task not in model.supported_tasks:
                excluded[model.model_id] = "TASK_UNSUPPORTED"
                continue
            if req.context_tokens > model.max_context_tokens:
                excluded[model.model_id] = "CONTEXT_WINDOW_EXCEEDED"
                continue
            if model.p95_latency_ms > req.latency_budget_ms:
                excluded[model.model_id] = "LATENCY_BUDGET_EXCEEDED"
                continue
            eligible.append(model)

        if not eligible:
            self.audit.append(
                actor_id=req.actor.user_id,
                event_type="KLLM_ROUTE_FAILED",
                payload={
                    "request_id": req.request_id,
                    "excluded_candidates": excluded,
                },
            )
            raise RuntimeError(
                f"İstek için uygun egemen model bulunamadı ({req.request_id}): {excluded}"
            )

        if req.prefer_low_cost:
            chosen = min(eligible, key=lambda m: (m.cost_per_1k_tokens, m.p95_latency_ms))
        else:
            chosen = max(
                eligible,
                key=lambda m: (m.reasoning_score, -m.p95_latency_ms, -m.cost_per_1k_tokens),
            )

        otel_span = {
            "gen_ai.system": "k-llm-sovereign-router",
            "gen_ai.request.model": chosen.model_id,
            "gen_ai.request.quantization": chosen.quantization,
            "gen_ai.request.context_tokens": req.context_tokens,
            "intel.deployment.tier": chosen.tier.value,
            "intel.connectivity.mode": req.connectivity.value,
            "intel.payload.marking": req.payload_marking.to_dict(),
            "policy.decision": "ALLOW_ROUTED",
        }
        self.audit.append(
            actor_id=req.actor.user_id,
            event_type="KLLM_ROUTED",
            payload={
                "request_id": req.request_id,
                "selected_model": chosen.model_id,
                "tier": chosen.tier.value,
                "excluded_candidates": excluded,
            },
        )
        return RoutingDecision(
            request_id=req.request_id,
            selected_model=chosen.model_id,
            selected_tier=chosen.tier.value,
            quantization=chosen.quantization,
            estimated_latency_ms=chosen.p95_latency_ms,
            excluded_candidates=excluded,
            otel_span=otel_span,
        )


def run_kllm_demo() -> dict[str, Any]:
    """3 farklı senaryoda (OSINT bulut, SECRET on-prem, Air-Gap edge) yönlendirmeyi gösterir."""
    router = SovereignModelRouter()
    commander = UserContext(
        user_id="cmd-router-01",
        role="commander",
        clearance=SecurityMarking(
            Classification.TOP_SECRET, frozenset({"OPS", "SIGINT", "IMINT", "LOGISTICS"})
        ),
    )

    scenarios = [
        RoutingRequest(
            request_id="req-osint-open",
            actor=commander,
            task=TaskProfile.GRAPH_REASONING,
            payload_marking=SecurityMarking(Classification.UNCLASSIFIED, frozenset()),
            context_tokens=24_000,
            latency_budget_ms=2_000,
            connectivity=ConnectivityMode.CONNECTED,
        ),
        RoutingRequest(
            request_id="req-secret-sigint",
            actor=commander,
            task=TaskProfile.GRAPH_REASONING,
            payload_marking=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
            context_tokens=48_000,
            latency_budget_ms=1_500,
            connectivity=ConnectivityMode.CONNECTED,
        ),
        RoutingRequest(
            request_id="req-ddil-airgap-triage",
            actor=commander,
            task=TaskProfile.TRIAGE,
            payload_marking=SecurityMarking(Classification.SECRET, frozenset({"OPS"})),
            context_tokens=6_000,
            latency_budget_ms=400,
            connectivity=ConnectivityMode.DISCONNECTED_AIRGAP,
        ),
    ]

    decisions = [dataclasses.asdict(router.route(s)) for s in scenarios]
    return {
        "decisions": decisions,
        "audit_entries": len(router.audit.entries),
        "audit_integrity_ok": router.audit.verify_integrity(),
    }


if __name__ == "__main__":
    output = run_kllm_demo()
    print("=== k-LLM EGEMEN MODEL YÖNLENDİRİCİ DEMOSU ===")
    print(json.dumps(output, indent=2, ensure_ascii=False))
