"""Sıfır dış bağımlılıklı referans ontoloji, ABAC/MAC, MCP ve HITL motoru.

Bu modül, `intel-engineering` dokümantasyonunda tanımlanan temel ilkeleri
çalıştırılabilir ve test edilebilir biçimde gösterir:
- Sınıflandırma + kompartman tabanlı zorunlu erişim kontrolü (MAC / ABAC)
- Türetilmiş veride otomatik etiket yayılımı (Least Upper Bound)
- Hücre ve graf kenarı bazlı redaksiyon (existence leakage koruması)
- Çok kaynaklı varlık çözümleme ve geri alınabilir ayırma (merge / unmerge)
- Çift-zamanlılık (Bi-Temporal versioning) ve `as_of` sorgulama
- Etki simülasyonlu (dry-run) ve görev ayrılıklı HITL aksiyon onay kuyruğu
- MCP uyumlu, zorunlu UserContext sınırlı araç ağ geçidi
- SHA-256 hash-zincirli değiştirilemez denetim izi (AuditLedger)
"""

from __future__ import annotations

import copy
import dataclasses
import enum
import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any


REDACTED = "[REDACTED]"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_iso(ts: str) -> datetime:
    normalized = ts.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class Classification(enum.IntEnum):
    """Hiyerarşik gizlilik seviyeleri."""

    UNCLASSIFIED = 0
    RESTRICTED = 1
    SECRET = 2
    TOP_SECRET = 3


@dataclasses.dataclass(frozen=True)
class SecurityMarking:
    """Gizlilik seviyesi ve kompartman kümesinden oluşan güvenlik etiketi."""

    classification: Classification
    compartments: frozenset[str] = dataclasses.field(default_factory=frozenset)

    def dominates(self, other: SecurityMarking) -> bool:
        """Bu etiket diğerini domine ediyorsa True döner."""
        return (
            self.classification >= other.classification
            and other.compartments.issubset(self.compartments)
        )

    @staticmethod
    def least_upper_bound(*markings: SecurityMarking) -> SecurityMarking:
        """Birden çok güvenlik etiketinin en küçük üst sınırını (LUB) hesaplar."""
        if not markings:
            return SecurityMarking(Classification.UNCLASSIFIED, frozenset())
        max_cls = max(m.classification for m in markings)
        merged_comps: set[str] = set()
        for m in markings:
            merged_comps.update(m.compartments)
        return SecurityMarking(max_cls, frozenset(merged_comps))

    def to_dict(self) -> dict[str, Any]:
        return {
            "classification": self.classification.name,
            "compartments": sorted(self.compartments),
        }


@dataclasses.dataclass(frozen=True)
class UserContext:
    """Kimliği doğrulanmış kullanıcı oturum bağlamı."""

    user_id: str
    role: str
    clearance: SecurityMarking

    def can_read(self, marking: SecurityMarking) -> bool:
        return self.clearance.dominates(marking)


@dataclasses.dataclass(frozen=True)
class ObjectVersion:
    """Bir nesnenin çift-zamanlı (valid_from / recorded_at) anlık sürümü."""

    version: int
    valid_from: str
    recorded_at: str
    properties: dict[str, Any]
    object_marking: SecurityMarking
    cell_markings: dict[str, SecurityMarking]
    reason: str = "initial"


@dataclasses.dataclass
class OntologyObject:
    """Ontolojideki tekil varlık nesnesi (hücre bazlı etiket, soy ve çift-zamanlılık ile)."""

    object_id: str
    object_type: str
    properties: dict[str, Any]
    object_marking: SecurityMarking
    cell_markings: dict[str, SecurityMarking] = dataclasses.field(default_factory=dict)
    lineage_sources: list[str] = dataclasses.field(default_factory=list)
    valid_from: str = dataclasses.field(default_factory=_utc_now_iso)
    recorded_at: str = dataclasses.field(default_factory=_utc_now_iso)
    history: list[ObjectVersion] = dataclasses.field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.history:
            self.snapshot_version(
                valid_from=self.valid_from,
                recorded_at=self.recorded_at,
                reason="initial",
            )

    def snapshot_version(
        self,
        *,
        valid_from: str | None = None,
        recorded_at: str | None = None,
        reason: str = "update",
    ) -> ObjectVersion:
        """Güncel nesne durumunu çift-zamanlı geçmişe ekler."""
        vf = valid_from or _utc_now_iso()
        ra = recorded_at or _utc_now_iso()
        self.valid_from = vf
        self.recorded_at = ra
        ver = ObjectVersion(
            version=len(self.history) + 1,
            valid_from=vf,
            recorded_at=ra,
            properties=copy.deepcopy(self.properties),
            object_marking=self.object_marking,
            cell_markings=dict(self.cell_markings),
            reason=reason,
        )
        self.history.append(ver)
        return ver


@dataclasses.dataclass
class OntologyLink:
    """İki nesne arasındaki güven skorlu ve güvenlik etiketli bağlantı."""

    link_id: str
    link_type: str
    source_id: str
    target_id: str
    marking: SecurityMarking
    confidence: float = 1.0
    properties: dict[str, Any] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class MergeDecision:
    """Geri alınabilir varlık çözümleme (entity resolution) kararı kaydı."""

    merge_id: str
    canonical_id: str
    observation_ids: list[str]
    derived_marking: SecurityMarking
    score: float
    reversible: bool = True
    unmerged: bool = False
    unmerged_reason: str | None = None
    unmerged_at: str | None = None
    decided_at: str = dataclasses.field(default_factory=_utc_now_iso)


@dataclasses.dataclass
class ActionProposal:
    """HITL onay süreci için simülasyonlu aksiyon önerisi."""

    proposal_id: str
    action_name: str
    target_id: str
    parameters: dict[str, Any]
    proposed_by: str
    simulation_report: dict[str, Any]
    status: str = "PENDING_APPROVAL"
    requires_human_approval: bool = True
    separation_of_duties: bool = True
    approved_by: str | None = None
    created_at: str = dataclasses.field(default_factory=_utc_now_iso)
    resolved_at: str | None = None


@dataclasses.dataclass
class AuditEntry:
    """SHA-256 hash zincirine bağlı tekil denetim izi kaydı."""

    index: int
    timestamp: str
    actor_id: str
    event_type: str
    payload: dict[str, Any]
    prev_hash: str
    entry_hash: str


class SecurityError(PermissionError):
    """Yetki, kompartman veya görev ayrılığı ihlali."""


class AuditLedger:
    """Kurcalama-kanıtlı (tamper-evident) SHA-256 hash-zincirli denetim defteri."""

    GENESIS_HASH = "0" * 64

    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    @staticmethod
    def _compute_hash(
        index: int,
        timestamp: str,
        actor_id: str,
        event_type: str,
        payload: dict[str, Any],
        prev_hash: str,
    ) -> str:
        body = {
            "index": index,
            "timestamp": timestamp,
            "actor_id": actor_id,
            "event_type": event_type,
            "payload": payload,
            "prev_hash": prev_hash,
        }
        canonical = json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def append(
        self, actor_id: str, event_type: str, payload: dict[str, Any]
    ) -> AuditEntry:
        index = len(self.entries)
        timestamp = _utc_now_iso()
        prev_hash = self.entries[-1].entry_hash if self.entries else self.GENESIS_HASH
        entry_hash = self._compute_hash(
            index, timestamp, actor_id, event_type, payload, prev_hash
        )
        entry = AuditEntry(
            index=index,
            timestamp=timestamp,
            actor_id=actor_id,
            event_type=event_type,
            payload=copy.deepcopy(payload),
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        self.entries.append(entry)
        return entry

    def verify_integrity(self) -> bool:
        """Tüm hash zincirinin bozulmadığını doğrular."""
        expected_prev = self.GENESIS_HASH
        for idx, entry in enumerate(self.entries):
            if entry.index != idx or entry.prev_hash != expected_prev:
                return False
            recomputed = self._compute_hash(
                entry.index,
                entry.timestamp,
                entry.actor_id,
                entry.event_type,
                entry.payload,
                entry.prev_hash,
            )
            if entry.entry_hash != recomputed:
                return False
            expected_prev = entry.entry_hash
        return True


class EntityResolver:
    """Çok kaynaklı ham gözlemlerden geri alınabilir varlık çözümleme ve LUB yayılımı."""

    def __init__(self, audit: AuditLedger) -> None:
        self.audit = audit
        self.decisions: dict[str, MergeDecision] = {}
        self._source_snapshots: dict[str, list[OntologyObject]] = {}

    def resolve_and_merge(
        self,
        actor: UserContext,
        canonical_id: str,
        object_type: str,
        observations: list[OntologyObject],
        match_score: float = 0.96,
    ) -> tuple[OntologyObject, MergeDecision]:
        """Gözlemleri geri alınabilir soy kaydı ve LUB etiketiyle birleştirir."""
        if not observations:
            raise ValueError("Birleştirme için en az bir gözlem gereklidir.")

        all_markings = [obs.object_marking for obs in observations]
        derived_marking = SecurityMarking.least_upper_bound(*all_markings)

        merged_properties: dict[str, Any] = {}
        merged_cell_markings: dict[str, SecurityMarking] = {}
        obs_ids: list[str] = []

        for obs in observations:
            obs_ids.append(obs.object_id)
            for key, value in obs.properties.items():
                merged_properties[key] = copy.deepcopy(value)
                field_marking = obs.cell_markings.get(key, obs.object_marking)
                if key in merged_cell_markings:
                    merged_cell_markings[key] = SecurityMarking.least_upper_bound(
                        merged_cell_markings[key], field_marking
                    )
                else:
                    merged_cell_markings[key] = field_marking

        merged = OntologyObject(
            object_id=canonical_id,
            object_type=object_type,
            properties=merged_properties,
            object_marking=derived_marking,
            cell_markings=merged_cell_markings,
            lineage_sources=obs_ids,
        )

        merge_id = f"merge-{uuid.uuid4().hex[:8]}"
        decision = MergeDecision(
            merge_id=merge_id,
            canonical_id=canonical_id,
            observation_ids=list(obs_ids),
            derived_marking=derived_marking,
            score=match_score,
            reversible=True,
        )
        self.decisions[merge_id] = decision
        self._source_snapshots[merge_id] = [copy.deepcopy(obs) for obs in observations]
        self.audit.append(
            actor_id=actor.user_id,
            event_type="ENTITY_MERGED",
            payload={
                "merge_id": merge_id,
                "canonical_id": canonical_id,
                "observation_ids": obs_ids,
                "derived_marking": derived_marking.to_dict(),
                "score": match_score,
            },
        )
        return merged, decision

    def unmerge(
        self, actor: UserContext, merge_id: str, reason: str
    ) -> list[OntologyObject]:
        """Önceki birleştirmeyi geri alır ve ham gözlemleri kayıpsız döndürür."""
        decision = self.decisions.get(merge_id)
        if decision is None:
            raise KeyError(f"Birleştirme kararı bulunamadı: {merge_id}")
        if decision.unmerged:
            raise ValueError(f"Birleştirme kararı zaten geri alınmış: {merge_id}")
        if not actor.can_read(decision.derived_marking):
            raise SecurityError(
                "Birleştirme kararını geri almak için türetilmiş etiket yetkisi gereklidir."
            )

        restored = [copy.deepcopy(obs) for obs in self._source_snapshots[merge_id]]
        decision.unmerged = True
        decision.unmerged_reason = reason
        decision.unmerged_at = _utc_now_iso()

        self.audit.append(
            actor_id=actor.user_id,
            event_type="ENTITY_UNMERGED",
            payload={
                "merge_id": merge_id,
                "canonical_id": decision.canonical_id,
                "restored_observation_ids": [o.object_id for o in restored],
                "reason": reason,
            },
        )
        return restored


class OntologyEngine:
    """Semantik + kinetik ontoloji çekirdeği (ABAC/MAC, çift-zamanlılık, HITL)."""

    ACTION_POLICIES: dict[str, dict[str, Any]] = {
        "reroute_asset": {
            "allowed_proposer_roles": {"analyst", "planner", "commander"},
            "allowed_approver_roles": {"commander"},
            "requires_human_approval": True,
            "separation_of_duties": True,
        },
        "task_sensor": {
            "allowed_proposer_roles": {"analyst", "sensor_operator", "commander"},
            "allowed_approver_roles": {"sensor_operator", "commander"},
            "requires_human_approval": True,
            "separation_of_duties": False,
        },
        "update_order_priority": {
            "allowed_proposer_roles": {"logistics_officer", "planner", "commander"},
            "allowed_approver_roles": {"logistics_officer", "commander"},
            "requires_human_approval": False,
            "separation_of_duties": False,
        },
    }

    def __init__(self) -> None:
        self.objects: dict[str, OntologyObject] = {}
        self.links: list[OntologyLink] = []
        self.proposals: dict[str, ActionProposal] = {}
        self.audit = AuditLedger()
        self.resolver = EntityResolver(self.audit)

    def add_object(self, obj: OntologyObject) -> None:
        self.objects[obj.object_id] = obj

    def add_link(self, link: OntologyLink) -> None:
        self.links.append(link)

    def update_object_properties(
        self,
        actor: UserContext,
        object_id: str,
        updates: dict[str, Any],
        *,
        valid_from: str | None = None,
        recorded_at: str | None = None,
        reason: str = "property_update",
    ) -> ObjectVersion:
        """Nesne özelliklerini çift-zamanlı yeni bir sürüm oluşturarak günceller."""
        obj = self.objects.get(object_id)
        if obj is None or not actor.can_read(obj.object_marking):
            raise SecurityError(f"Nesneye yazma/erişim reddedildi: {object_id}")

        for key, value in updates.items():
            field_marking = obj.cell_markings.get(key, obj.object_marking)
            if not actor.can_read(field_marking):
                raise SecurityError(f"Hücre düzeyinde yazma reddedildi: {key}")
            obj.properties[key] = copy.deepcopy(value)

        ver = obj.snapshot_version(
            valid_from=valid_from, recorded_at=recorded_at, reason=reason
        )
        self.audit.append(
            actor_id=actor.user_id,
            event_type="OBJECT_VERSION_RECORDED",
            payload={
                "object_id": object_id,
                "version": ver.version,
                "valid_from": ver.valid_from,
                "recorded_at": ver.recorded_at,
                "reason": reason,
            },
        )
        return ver

    def _filter_view(
        self,
        user: UserContext,
        obj: OntologyObject,
        properties: dict[str, Any],
        object_marking: SecurityMarking,
        cell_markings: dict[str, SecurityMarking],
        *,
        version: int | None = None,
        recorded_at: str | None = None,
        valid_from: str | None = None,
    ) -> dict[str, Any]:
        filtered_props: dict[str, Any] = {}
        redacted_fields: list[str] = []
        for field_name, value in properties.items():
            field_marking = cell_markings.get(field_name, object_marking)
            if user.can_read(field_marking):
                filtered_props[field_name] = copy.deepcopy(value)
            else:
                filtered_props[field_name] = REDACTED
                redacted_fields.append(field_name)

        result: dict[str, Any] = {
            "object_id": obj.object_id,
            "object_type": obj.object_type,
            "object_marking": object_marking.to_dict(),
            "properties": filtered_props,
            "lineage_sources": list(obj.lineage_sources),
            "redacted_fields": sorted(redacted_fields),
        }
        if version is not None:
            result["version"] = version
            result["valid_from"] = valid_from
            result["recorded_at"] = recorded_at
        return result

    def get_object_view(
        self, user: UserContext, object_id: str
    ) -> dict[str, Any] | None:
        """Hücre bazlı ABAC/MAC filtrelemesi uygulayarak güncel nesne görünümü döner."""
        obj = self.objects.get(object_id)
        if obj is None or not user.can_read(obj.object_marking):
            self.audit.append(
                actor_id=user.user_id,
                event_type="READ_DENIED",
                payload={"object_id": object_id},
            )
            return None

        view = self._filter_view(
            user, obj, obj.properties, obj.object_marking, obj.cell_markings
        )
        self.audit.append(
            actor_id=user.user_id,
            event_type="OBJECT_READ",
            payload={
                "object_id": object_id,
                "redacted_fields": view["redacted_fields"],
            },
        )
        return view

    def get_object_as_of(
        self, user: UserContext, object_id: str, as_of_iso: str
    ) -> dict[str, Any] | None:
        """Çift-zamanlı sorgu: belirli bir `recorded_at` anında sistemin bildiği durum."""
        obj = self.objects.get(object_id)
        if obj is None:
            self.audit.append(
                actor_id=user.user_id,
                event_type="AS_OF_READ_DENIED",
                payload={"object_id": object_id, "as_of": as_of_iso},
            )
            return None

        target_dt = _parse_iso(as_of_iso)
        candidates = [v for v in obj.history if _parse_iso(v.recorded_at) <= target_dt]
        if not candidates:
            return None
        chosen = candidates[-1]

        if not user.can_read(chosen.object_marking):
            self.audit.append(
                actor_id=user.user_id,
                event_type="AS_OF_READ_DENIED",
                payload={
                    "object_id": object_id,
                    "as_of": as_of_iso,
                    "version": chosen.version,
                },
            )
            return None

        view = self._filter_view(
            user,
            obj,
            chosen.properties,
            chosen.object_marking,
            chosen.cell_markings,
            version=chosen.version,
            valid_from=chosen.valid_from,
            recorded_at=chosen.recorded_at,
        )
        self.audit.append(
            actor_id=user.user_id,
            event_type="AS_OF_READ",
            payload={
                "object_id": object_id,
                "as_of": as_of_iso,
                "version": chosen.version,
                "redacted_fields": view["redacted_fields"],
            },
        )
        return view

    def traverse_links(
        self, user: UserContext, start_object_id: str, max_hops: int = 2
    ) -> list[dict[str, Any]]:
        """Yetkisiz düğüm veya kenarları sızdırmadan çok-atlamalı graf gezinme."""
        start = self.objects.get(start_object_id)
        if start is None or not user.can_read(start.object_marking):
            self.audit.append(
                actor_id=user.user_id,
                event_type="TRAVERSE_DENIED",
                payload={"start_object_id": start_object_id},
            )
            return []

        visited: set[str] = {start_object_id}
        frontier: list[tuple[str, int]] = [(start_object_id, 0)]
        results: list[dict[str, Any]] = []

        while frontier:
            current_id, hop = frontier.pop(0)
            if hop >= max_hops:
                continue
            for link in self.links:
                neighbor_id: str | None = None
                if link.source_id == current_id:
                    neighbor_id = link.target_id
                elif link.target_id == current_id:
                    neighbor_id = link.source_id
                if neighbor_id is None:
                    continue
                if not user.can_read(link.marking):
                    continue
                neighbor = self.objects.get(neighbor_id)
                if neighbor is None or not user.can_read(neighbor.object_marking):
                    continue
                if neighbor_id in visited:
                    continue
                visited.add(neighbor_id)
                results.append(
                    {
                        "hop": hop + 1,
                        "link_type": link.link_type,
                        "from": current_id,
                        "to": neighbor_id,
                        "to_type": neighbor.object_type,
                        "confidence": link.confidence,
                    }
                )
                frontier.append((neighbor_id, hop + 1))

        self.audit.append(
            actor_id=user.user_id,
            event_type="GRAPH_TRAVERSED",
            payload={
                "start_object_id": start_object_id,
                "max_hops": max_hops,
                "visible_edges": len(results),
            },
        )
        return results

    def _simulate_action(
        self, action_name: str, target: OntologyObject, parameters: dict[str, Any]
    ) -> dict[str, Any]:
        """Canlı veriye dokunmadan aksiyonun tahmini yan etkilerini hesaplar."""
        impacted_links = [
            lnk.link_id
            for lnk in self.links
            if lnk.source_id == target.object_id or lnk.target_id == target.object_id
        ]
        preview = copy.deepcopy(target.properties)
        if action_name == "reroute_asset":
            preview["status"] = "REROUTED"
            preview["last_known_region"] = parameters.get(
                "new_region", preview.get("last_known_region")
            )
        elif action_name == "task_sensor":
            preview["status"] = "TASKED"
            preview["target_region"] = parameters.get("target_region")
        elif action_name == "update_order_priority":
            preview["status"] = parameters.get("new_status", preview.get("status"))

        return {
            "dry_run": True,
            "impacted_link_count": len(impacted_links),
            "impacted_links": impacted_links,
            "before_status": target.properties.get("status"),
            "after_status": preview.get("status"),
            "after_region": preview.get("last_known_region")
            or preview.get("target_region"),
        }

    def propose_action(
        self,
        user: UserContext,
        action_name: str,
        target_id: str,
        parameters: dict[str, Any],
    ) -> ActionProposal:
        """Aksiyon önerir; riskli ise simülasyonla HITL onay kuyruğuna alır."""
        policy = self.ACTION_POLICIES.get(action_name)
        if policy is None:
            raise ValueError(f"Tanımsız aksiyon: {action_name}")

        target = self.objects.get(target_id)
        if target is None or not user.can_read(target.object_marking):
            raise SecurityError(f"Hedef nesneye erişim reddedildi: {target_id}")

        if user.role not in policy["allowed_proposer_roles"]:
            raise SecurityError(
                f"'{user.role}' rolü '{action_name}' aksiyonu öneremez."
            )

        simulation = self._simulate_action(action_name, target, parameters)
        proposal = ActionProposal(
            proposal_id=f"prop-{uuid.uuid4().hex[:8]}",
            action_name=action_name,
            target_id=target_id,
            parameters=copy.deepcopy(parameters),
            proposed_by=user.user_id,
            simulation_report=simulation,
            requires_human_approval=policy["requires_human_approval"],
            separation_of_duties=policy["separation_of_duties"],
        )
        self.proposals[proposal.proposal_id] = proposal
        self.audit.append(
            actor_id=user.user_id,
            event_type="ACTION_PROPOSED",
            payload={
                "proposal_id": proposal.proposal_id,
                "action_name": action_name,
                "target_id": target_id,
                "requires_human_approval": proposal.requires_human_approval,
                "simulation": simulation,
            },
        )

        if not proposal.requires_human_approval:
            self._apply_proposal(proposal, approver_id=user.user_id)
        return proposal

    def approve_action(
        self, approver: UserContext, proposal_id: str, approve: bool = True
    ) -> ActionProposal:
        """HITL onay kuyruğundaki öneriyi görev ayrılığıyla sonuçlandırır."""
        proposal = self.proposals.get(proposal_id)
        if proposal is None:
            raise KeyError(f"Öneri bulunamadı: {proposal_id}")
        if proposal.status != "PENDING_APPROVAL":
            raise ValueError(f"Öneri zaten sonuçlanmış: {proposal.status}")

        policy = self.ACTION_POLICIES[proposal.action_name]
        target = self.objects[proposal.target_id]

        if not approver.can_read(target.object_marking):
            raise SecurityError("Onaylayıcı hedef nesneyi görme yetkisine sahip değil.")
        if approver.role not in policy["allowed_approver_roles"]:
            raise SecurityError(
                f"'{approver.role}' rolü '{proposal.action_name}' aksiyonunu onaylayamaz."
            )
        if proposal.separation_of_duties and approver.user_id == proposal.proposed_by:
            raise SecurityError(
                "Görev ayrılığı ihlali: Öneriyi oluşturan kişi aynı öneriyi onaylayamaz."
            )

        if not approve:
            proposal.status = "REJECTED"
            proposal.approved_by = approver.user_id
            proposal.resolved_at = _utc_now_iso()
            self.audit.append(
                actor_id=approver.user_id,
                event_type="ACTION_REJECTED",
                payload={"proposal_id": proposal_id},
            )
            return proposal

        self._apply_proposal(proposal, approver_id=approver.user_id)
        return proposal

    def _apply_proposal(self, proposal: ActionProposal, approver_id: str) -> None:
        target = self.objects[proposal.target_id]
        if proposal.action_name == "reroute_asset":
            target.properties["status"] = "REROUTED"
            target.properties["last_known_region"] = proposal.parameters["new_region"]
        elif proposal.action_name == "task_sensor":
            target.properties["status"] = "TASKED"
            target.properties["target_region"] = proposal.parameters["target_region"]
        elif proposal.action_name == "update_order_priority":
            target.properties["status"] = proposal.parameters["new_status"]

        target.snapshot_version(reason=f"action:{proposal.action_name}")
        proposal.status = "EXECUTED"
        proposal.approved_by = approver_id
        proposal.resolved_at = _utc_now_iso()
        self.audit.append(
            actor_id=approver_id,
            event_type="ACTION_EXECUTED",
            payload={
                "proposal_id": proposal.proposal_id,
                "action_name": proposal.action_name,
                "target_id": proposal.target_id,
                "parameters": proposal.parameters,
            },
        )


class MCPToolGateway:
    """MCP uyumlu, zorunlu UserContext sınırlı yapay zekâ araç ağ geçidi."""

    def __init__(self, engine: OntologyEngine) -> None:
        self.engine = engine

    def list_tools(self) -> list[dict[str, Any]]:
        """Ajanın çağırabileceği tipli araç tanımlarını döner."""
        return [
            {
                "name": "get_object",
                "description": "Kullanıcının yetki sınırları içinde nesne görünümü getirir.",
                "parameters": {"object_id": "string"},
            },
            {
                "name": "get_object_as_of",
                "description": "Çift-zamanlı geçmiş durum sorgular (yetki kontrollü).",
                "parameters": {"object_id": "string", "as_of_iso": "string"},
            },
            {
                "name": "traverse_links",
                "description": "Yetkisiz kenarları sızdırmadan çok-atlamalı graf gezinme yapar.",
                "parameters": {"start_object_id": "string", "max_hops": "integer"},
            },
            {
                "name": "propose_action",
                "description": "Simülasyonlu ve HITL korumalı ontoloji aksiyonu önerir.",
                "parameters": {
                    "action_name": "string",
                    "target_id": "string",
                    "parameters": "object",
                },
            },
        ]

    def invoke_tool(
        self, user: UserContext, tool_name: str, arguments: dict[str, Any]
    ) -> dict[str, Any]:
        """Aracı çağıran kullanıcının yetkisi altında çalıştırır; asla yetki aşmaz."""
        if tool_name == "get_object":
            view = self.engine.get_object_view(user, arguments["object_id"])
            if view is None:
                return {"ok": False, "error": "ACCESS_DENIED_OR_NOT_FOUND"}
            return {"ok": True, "data": view}

        if tool_name == "get_object_as_of":
            view = self.engine.get_object_as_of(
                user, arguments["object_id"], arguments["as_of_iso"]
            )
            if view is None:
                return {"ok": False, "error": "ACCESS_DENIED_OR_NOT_FOUND"}
            return {"ok": True, "data": view}

        if tool_name == "traverse_links":
            edges = self.engine.traverse_links(
                user,
                arguments["start_object_id"],
                max_hops=int(arguments.get("max_hops", 2)),
            )
            return {"ok": True, "data": edges}

        if tool_name == "propose_action":
            try:
                proposal = self.engine.propose_action(
                    user,
                    arguments["action_name"],
                    arguments["target_id"],
                    arguments.get("parameters", {}),
                )
            except (SecurityError, ValueError) as exc:
                self.engine.audit.append(
                    actor_id=user.user_id,
                    event_type="MCP_ACTION_DENIED",
                    payload={"tool": tool_name, "reason": str(exc)},
                )
                return {"ok": False, "error": str(exc)}
            return {
                "ok": True,
                "data": {
                    "proposal_id": proposal.proposal_id,
                    "status": proposal.status,
                    "requires_human_approval": proposal.requires_human_approval,
                    "simulation_report": proposal.simulation_report,
                },
            }

        raise ValueError(f"Bilinmeyen MCP aracı: {tool_name}")
