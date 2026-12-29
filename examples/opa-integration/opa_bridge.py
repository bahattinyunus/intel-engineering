"""Canlı OPA (abac_policy.rego) ve Docker Compose Yığını Entegrasyon Köprüsü.

Bu modül, `examples/mini-ontology-engine/engine.py` çekirdeğini
`examples/policies/abac_policy.rego` politikası ve `examples/docker-compose.yml`
servisleriyle (Redpanda, MinIO, Neo4j, Qdrant, OPA, Ollama) bağlar:

- Canlı OPA REST API (`/v1/data/intel/abac`) üzerinden dış politika karar noktası (PDP)
- Fail-Closed güvenlik ilkesi: OPA erişilemezse veya hatalı yanıt verirse erişim reddedilir
- Savunma derinliği (Defense-in-Depth): OPA kararı + Python MAC çekirdeği eşlenikliği
- Air-gapped / CI doğrulaması için `abac_policy.rego` sözleşmesine birebir uyumlu yerel HTTP OPA stub sunucusu
- Docker Compose servis portları için hafif TCP sağlık kontrolü (sıfır dış bağımlılık)
"""

from __future__ import annotations

import dataclasses
import http.server
import json
import socket
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

INTEGRATION_DIR = Path(__file__).resolve().parent
ENGINE_DIR = INTEGRATION_DIR.parent / "mini-ontology-engine"
POLICY_PATH = INTEGRATION_DIR.parent / "policies" / "abac_policy.rego"

if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine import (  # noqa: E402
    REDACTED,
    Classification,
    OntologyEngine,
    OntologyObject,
    SecurityError,
    SecurityMarking,
    UserContext,
)

CLASSIFICATION_RANKS: dict[str, int] = {
    "UNCLASSIFIED": 0,
    "RESTRICTED": 1,
    "SECRET": 2,
    "TOP_SECRET": 3,
}

COMPOSE_SERVICES: dict[str, tuple[str, int]] = {
    "redpanda": ("127.0.0.1", 19092),
    "minio": ("127.0.0.1", 9000),
    "neo4j": ("127.0.0.1", 7474),
    "qdrant": ("127.0.0.1", 6333),
    "opa": ("127.0.0.1", 8181),
    "ollama": ("127.0.0.1", 11434),
}


@dataclasses.dataclass(frozen=True)
class OPADecision:
    """OPA politika karar noktasından (PDP) dönen yapılandırılmış sonuç."""

    allow_read_object: bool
    allow_read_field: frozenset[str]
    redacted_fields: frozenset[str]
    allow_propose_action: bool
    allow_approve_action: bool
    source: str
    error: str | None = None


def build_opa_input(
    user: UserContext,
    obj: OntologyObject,
    *,
    action_name: str | None = None,
    proposed_by: str | None = None,
) -> dict[str, Any]:
    """`abac_policy.rego` giriş sözleşmesine birebir uyan OPA `input` yükü üretir."""
    payload: dict[str, Any] = {
        "subject": {
            "user_id": user.user_id,
            "role": user.role,
            "classification": user.clearance.classification.name,
            "compartments": sorted(user.clearance.compartments),
        },
        "resource": {
            "object_id": obj.object_id,
            "object_type": obj.object_type,
            "object_marking": obj.object_marking.to_dict(),
            "properties": obj.properties,
            "cell_markings": {
                field: marking.to_dict()
                for field, marking in obj.cell_markings.items()
            },
        },
    }
    if action_name is not None:
        action_block: dict[str, Any] = {"name": action_name}
        if proposed_by is not None:
            action_block["proposed_by"] = proposed_by
        payload["action"] = action_block
    return payload


class LocalRegoPolicyEvaluator:
    """`examples/policies/abac_policy.rego` kurallarının deterministik Python karşılığı.

    Offline / air-gapped CI ortamlarında OPA HTTP sunucusunu birebir simüle etmek
    ve canlı OPA ile politika eşlenikliğini doğrulamak için kullanılır.
    """

    @staticmethod
    def dominates(subject: dict[str, Any], resource_marking: dict[str, Any]) -> bool:
        s_rank = CLASSIFICATION_RANKS.get(subject.get("classification", ""), -1)
        r_rank = CLASSIFICATION_RANKS.get(resource_marking.get("classification", ""), 99)
        if s_rank < r_rank:
            return False
        required = set(resource_marking.get("compartments", []))
        held = set(subject.get("compartments", []))
        return required.issubset(held)

    @classmethod
    def evaluate(cls, opa_input: dict[str, Any]) -> dict[str, Any]:
        subject = opa_input.get("subject", {})
        resource = opa_input.get("resource", {})
        action = opa_input.get("action", {})

        obj_marking = resource.get("object_marking", {})
        allow_read = cls.dominates(subject, obj_marking)

        properties = resource.get("properties", {})
        cell_markings = resource.get("cell_markings", {})

        allow_read_field: list[str] = []
        redacted_fields: list[str] = []

        if allow_read:
            for field_name in properties:
                if field_name not in cell_markings:
                    allow_read_field.append(field_name)
                elif cls.dominates(subject, cell_markings[field_name]):
                    allow_read_field.append(field_name)
                else:
                    redacted_fields.append(field_name)

        action_name = action.get("name")
        role = subject.get("role")
        allow_propose = False
        if allow_read and action_name == "reroute_asset" and role in {"analyst", "planner", "commander"}:
            allow_propose = True
        elif allow_read and action_name == "task_sensor" and role in {"analyst", "sensor_operator", "commander"}:
            allow_propose = True
        elif allow_read and action_name == "update_order_priority" and role in {"logistics_officer", "planner", "commander"}:
            allow_propose = True

        allow_approve = False
        if action_name == "reroute_asset":
            allow_approve = (
                role == "commander"
                and subject.get("user_id") != action.get("proposed_by")
                and cls.dominates(subject, obj_marking)
            )
        elif action_name == "task_sensor":
            allow_approve = (
                role in {"sensor_operator", "commander"}
                and cls.dominates(subject, obj_marking)
            )

        return {
            "allow_read_object": allow_read,
            "allow_read_field": sorted(set(allow_read_field)),
            "redacted_fields": sorted(set(redacted_fields)),
            "allow_propose_action": allow_propose,
            "allow_approve_action": allow_approve,
        }


class OPAPolicyClient:
    """OPA REST API istemcisi (Fail-Closed güvenlik garantili)."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8181",
        policy_path: str = "/v1/data/intel/abac",
        timeout_sec: float = 2.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.policy_path = policy_path
        self.timeout_sec = timeout_sec

    def evaluate(self, opa_input: dict[str, Any]) -> OPADecision:
        """OPA'ya karar isteği gönderir; herhangi bir ağ/şema hatasında fail-closed döner."""
        url = f"{self.base_url}{self.policy_path}"
        body = json.dumps({"input": opa_input}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                if resp.status != 200:
                    return self._fail_closed(f"HTTP_{resp.status}")
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            return self._fail_closed(f"OPA_UNREACHABLE_FAIL_CLOSED: {exc}")

        result = parsed.get("result")
        if not isinstance(result, dict):
            return self._fail_closed("OPA_MALFORMED_RESULT")

        return OPADecision(
            allow_read_object=bool(result.get("allow_read_object", False)),
            allow_read_field=frozenset(result.get("allow_read_field", [])),
            redacted_fields=frozenset(result.get("redacted_fields", [])),
            allow_propose_action=bool(result.get("allow_propose_action", False)),
            allow_approve_action=bool(result.get("allow_approve_action", False)),
            source=url,
        )

    def _fail_closed(self, reason: str) -> OPADecision:
        return OPADecision(
            allow_read_object=False,
            allow_read_field=frozenset(),
            redacted_fields=frozenset(),
            allow_propose_action=False,
            allow_approve_action=False,
            source=f"{self.base_url}{self.policy_path}",
            error=reason,
        )


class OPAEnforcedOntologyGateway:
    """`OntologyEngine` önünde harici OPA PDP + yerel MAC ikili doğrulama ağ geçidi."""

    def __init__(self, engine: OntologyEngine, opa_client: OPAPolicyClient) -> None:
        self.engine = engine
        self.opa = opa_client

    def get_object_view(
        self, user: UserContext, object_id: str
    ) -> dict[str, Any] | None:
        obj = self.engine.objects.get(object_id)
        if obj is None:
            return None

        opa_input = build_opa_input(user, obj)
        decision = self.opa.evaluate(opa_input)
        self.engine.audit.append(
            actor_id=user.user_id,
            event_type="OPA_POLICY_DECISION",
            payload={
                "operation": "read_object",
                "object_id": object_id,
                "allow_read_object": decision.allow_read_object,
                "redacted_fields": sorted(decision.redacted_fields),
                "error": decision.error,
                "pdp": decision.source,
            },
        )
        if not decision.allow_read_object:
            return None

        # Savunma derinliği: Yerel MAC çekirdeği de aynı nesneyi filtreler
        view = self.engine.get_object_view(user, object_id)
        if view is None:
            return None

        # OPA tarafından redakte edilen her alanın mutlaka [REDACTED] olduğunu garanti et
        for field_name in decision.redacted_fields:
            if field_name in view["properties"]:
                view["properties"][field_name] = REDACTED
                if field_name not in view["redacted_fields"]:
                    view["redacted_fields"].append(field_name)
        view["redacted_fields"] = sorted(set(view["redacted_fields"]))
        return view

    def propose_action(
        self,
        user: UserContext,
        action_name: str,
        target_id: str,
        parameters: dict[str, Any],
    ):
        obj = self.engine.objects.get(target_id)
        if obj is None:
            raise SecurityError(f"Hedef nesne bulunamadı: {target_id}")

        opa_input = build_opa_input(user, obj, action_name=action_name)
        decision = self.opa.evaluate(opa_input)
        self.engine.audit.append(
            actor_id=user.user_id,
            event_type="OPA_POLICY_DECISION",
            payload={
                "operation": "propose_action",
                "action_name": action_name,
                "target_id": target_id,
                "allow_propose_action": decision.allow_propose_action,
                "error": decision.error,
            },
        )
        if not decision.allow_propose_action:
            raise SecurityError(
                f"OPA politika reddi: '{user.user_id}' '{action_name}' aksiyonunu öneremez "
                f"({decision.error or 'POLICY_DENY'})."
            )
        return self.engine.propose_action(user, action_name, target_id, parameters)

    def approve_action(
        self, approver: UserContext, proposal_id: str, approve: bool = True
    ):
        proposal = self.engine.proposals.get(proposal_id)
        if proposal is None:
            raise KeyError(f"Öneri bulunamadı: {proposal_id}")
        obj = self.engine.objects[proposal.target_id]

        opa_input = build_opa_input(
            approver,
            obj,
            action_name=proposal.action_name,
            proposed_by=proposal.proposed_by,
        )
        decision = self.opa.evaluate(opa_input)
        self.engine.audit.append(
            actor_id=approver.user_id,
            event_type="OPA_POLICY_DECISION",
            payload={
                "operation": "approve_action",
                "proposal_id": proposal_id,
                "action_name": proposal.action_name,
                "allow_approve_action": decision.allow_approve_action,
                "error": decision.error,
            },
        )
        if not decision.allow_approve_action:
            raise SecurityError(
                f"OPA HITL/SoD reddi: '{approver.user_id}' '{proposal_id}' önerisini onaylayamaz "
                f"({decision.error or 'POLICY_DENY'})."
            )
        return self.engine.approve_action(approver, proposal_id, approve=approve)


def create_opa_stub_server(host: str = "127.0.0.1", port: int = 0) -> tuple[http.server.ThreadingHTTPServer, str]:
    """`abac_policy.rego` API sözleşmesini uygulayan yerel air-gapped HTTP stub sunucusu başlatır."""

    class _OPAStubHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/v1/data/intel/abac":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            body = json.loads(raw)
            result = LocalRegoPolicyEvaluator.evaluate(body.get("input", {}))
            payload = json.dumps({"result": result}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = http.server.ThreadingHTTPServer((host, port), _OPAStubHandler)
    actual_port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://{host}:{actual_port}"


def probe_compose_stack(timeout_sec: float = 0.25) -> dict[str, dict[str, Any]]:
    """`docker-compose.yml` servislerinin yerel port erişilebilirliğini kontrol eder."""
    status: dict[str, dict[str, Any]] = {}
    for name, (host, port) in COMPOSE_SERVICES.items():
        reachable = False
        try:
            with socket.create_connection((host, port), timeout=timeout_sec):
                reachable = True
        except OSError:
            reachable = False
        status[name] = {
            "host": host,
            "port": port,
            "status": "ONLINE" if reachable else "OFFLINE",
        }
    return status


def run_integration_demo() -> dict[str, Any]:
    """Canlı OPA varsa ona, yoksa yerel air-gapped OPA stub sunucusuna bağlanarak akışı doğrular."""
    stack = probe_compose_stack()
    opa_online = stack["opa"]["status"] == "ONLINE"
    stub_server: http.server.ThreadingHTTPServer | None = None

    if opa_online:
        opa_url = "http://127.0.0.1:8181"
        mode = "LIVE_DOCKER_OPA"
    else:
        stub_server, opa_url = create_opa_stub_server()
        mode = "AIRGAPPED_OPA_STUB"

    try:
        engine = OntologyEngine()
        vessel = OntologyObject(
            object_id="asset-marmara-07",
            object_type="Asset",
            properties={
                "name": "MV-Kuzey-Yildizi",
                "status": "EN_ROUTE",
                "last_known_region": "Karadeniz-Bati",
                "precise_coords": [41.72, 29.18],
            },
            object_marking=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
            cell_markings={
                "precise_coords": SecurityMarking(
                    Classification.SECRET, frozenset({"OPS", "SIGINT"})
                )
            },
            lineage_sources=["obs-ais-11", "obs-sigint-42"],
        )
        engine.add_object(vessel)

        analyst = UserContext(
            user_id="analyst-01",
            role="analyst",
            clearance=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
        )
        commander = UserContext(
            user_id="commander-01",
            role="commander",
            clearance=SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
        )

        gateway = OPAEnforcedOntologyGateway(engine, OPAPolicyClient(base_url=opa_url))

        analyst_view = gateway.get_object_view(analyst, "asset-marmara-07")
        commander_view = gateway.get_object_view(commander, "asset-marmara-07")

        proposal = gateway.propose_action(
            analyst,
            "reroute_asset",
            "asset-marmara-07",
            {"new_region": "Ege-Kuzey", "justification": "SAR/RF sapma uyarisi"},
        )
        approved = gateway.approve_action(commander, proposal.proposal_id, approve=True)

        return {
            "mode": mode,
            "opa_url": opa_url,
            "policy_file_exists": POLICY_PATH.exists(),
            "compose_stack": stack,
            "analyst_redacted_fields": analyst_view["redacted_fields"] if analyst_view else [],
            "commander_redacted_fields": commander_view["redacted_fields"] if commander_view else [],
            "proposal_status": approved.status,
            "audit_entries": len(engine.audit.entries),
            "audit_integrity_ok": engine.audit.verify_integrity(),
        }
    finally:
        if stub_server is not None:
            stub_server.shutdown()
            stub_server.server_close()


if __name__ == "__main__":
    summary = run_integration_demo()
    print("=== OPA & DOCKER COMPOSE ENTEGRASYON KÖPRÜSÜ ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
