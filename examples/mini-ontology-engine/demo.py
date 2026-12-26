"""`mini-ontology-engine` için 6 aşamalı uçtan uca senaryo demosu."""

from __future__ import annotations

import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine import (  # noqa: E402
    Classification,
    MCPToolGateway,
    OntologyEngine,
    OntologyLink,
    OntologyObject,
    SecurityMarking,
    UserContext,
)


def _banner(step: str) -> None:
    print(f"\n{'=' * 72}\n{step}\n{'=' * 72}")


def main() -> None:
    engine = OntologyEngine()
    gateway = MCPToolGateway(engine)

    data_eng = UserContext(
        user_id="eng-01",
        role="analyst",
        clearance=SecurityMarking(
            Classification.TOP_SECRET, frozenset({"OPS", "SIGINT", "IMINT", "LOGISTICS"})
        ),
    )
    analyst_low = UserContext(
        user_id="analyst-low",
        role="analyst",
        clearance=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
    )
    commander = UserContext(
        user_id="cmd-01",
        role="commander",
        clearance=SecurityMarking(
            Classification.SECRET, frozenset({"OPS", "SIGINT", "LOGISTICS"})
        ),
    )

    # 1. Çok kaynaklı gözlemlerden varlık çözümleme + LUB etiket yayılımı
    _banner("1) Varlık Çözümleme ve Least Upper Bound (LUB) Etiket Yayılımı")
    obs_osint = OntologyObject(
        object_id="obs-osint-101",
        object_type="Observation",
        properties={
            "name": "Kuzey-1 Lojistik Gemisi",
            "domain": "MARITIME",
            "status": "EN_ROUTE",
            "last_known_region": "Dogu-Karadeniz-A",
        },
        object_marking=SecurityMarking(Classification.UNCLASSIFIED),
    )
    obs_sigint = OntologyObject(
        object_id="obs-sigint-202",
        object_type="Observation",
        properties={
            "precise_coords": [41.21, 39.84],
            "threat_note": "Beklenmeyen rota sapmasi ve RF sessizligi",
        },
        object_marking=SecurityMarking(
            Classification.RESTRICTED, frozenset({"OPS"})
        ),
        cell_markings={
            "precise_coords": SecurityMarking(
                Classification.SECRET, frozenset({"OPS", "SIGINT"})
            ),
            "threat_note": SecurityMarking(
                Classification.SECRET, frozenset({"OPS"})
            ),
        },
    )

    merged_asset, merge_decision = engine.resolver.resolve_and_merge(
        actor=data_eng,
        canonical_id="asset-kuzey-1",
        object_type="Asset",
        observations=[obs_osint, obs_sigint],
        match_score=0.97,
    )
    initial_recorded_at = merged_asset.recorded_at
    engine.add_object(merged_asset)
    engine.add_object(
        OntologyObject(
            object_id="order-501",
            object_type="SupplyOrder",
            properties={"item_code": "TURBINE-SEAL", "status": "IN_TRANSIT"},
            object_marking=SecurityMarking(
                Classification.RESTRICTED, frozenset({"OPS"})
            ),
        )
    )
    engine.add_object(
        OntologyObject(
            object_id="mission-900",
            object_type="Mission",
            properties={"title": "Koridor Guvenlik Destegi", "priority": "HIGH"},
            object_marking=SecurityMarking(Classification.SECRET, frozenset({"OPS"})),
        )
    )
    engine.add_link(
        OntologyLink(
            link_id="lnk-1",
            link_type="requires_part",
            source_id="asset-kuzey-1",
            target_id="order-501",
            marking=SecurityMarking(Classification.RESTRICTED, frozenset({"OPS"})),
            confidence=0.95,
        )
    )
    engine.add_link(
        OntologyLink(
            link_id="lnk-2",
            link_type="assigned_to",
            source_id="asset-kuzey-1",
            target_id="mission-900",
            marking=SecurityMarking(Classification.SECRET, frozenset({"OPS"})),
            confidence=0.99,
        )
    )

    print(f"Birleştirilen Varlık : {merged_asset.object_id}")
    print(f"Gözlem Kaynakları    : {merge_decision.observation_ids}")
    print(f"Türetilen LUB Etiket : {merge_decision.derived_marking.to_dict()}")
    print(f"Geri Alınabilir mi?  : {merge_decision.reversible}")

    # 2. Düşük vs Yüksek yetkili kullanıcı MCP sorgusu
    _banner("2) MCP Araç Ağ Geçidi: Hücre Bazlı Redaksiyon ve Graf Filtreleme")
    low_view = gateway.invoke_tool(
        analyst_low, "get_object", {"object_id": "asset-kuzey-1"}
    )
    high_view = gateway.invoke_tool(
        commander, "get_object", {"object_id": "asset-kuzey-1"}
    )
    low_edges = gateway.invoke_tool(
        analyst_low, "traverse_links", {"start_object_id": "asset-kuzey-1"}
    )
    high_edges = gateway.invoke_tool(
        commander, "traverse_links", {"start_object_id": "asset-kuzey-1"}
    )

    print("[Düşük Yetkili Analist - RESTRICTED/OPS]")
    print(json.dumps(low_view["data"]["properties"], ensure_ascii=False, indent=2))
    print(f"  Görünür Graf Bağlantı Sayısı: {len(low_edges['data'])}")

    print("\n[Yüksek Yetkili Komutan - SECRET/OPS+SIGINT+LOGISTICS]")
    print(json.dumps(high_view["data"]["properties"], ensure_ascii=False, indent=2))
    print(f"  Görünür Graf Bağlantı Sayısı: {len(high_edges['data'])}")

    # 3. Riskli aksiyon önerisi -> Simülasyon + HITL kuyruğu
    _banner("3) HITL Aksiyon Önerisi ve Etki Simülasyonu (Dry-Run)")
    prop_res = gateway.invoke_tool(
        analyst_low,
        "propose_action",
        {
            "action_name": "reroute_asset",
            "target_id": "asset-kuzey-1",
            "parameters": {
                "new_region": "Guvenli-Liman-B",
                "justification": "Anomali bildirimi sonrasi tedbir amacli rota degisikligi",
            },
        },
    )
    proposal_id = prop_res["data"]["proposal_id"]
    print(json.dumps(prop_res["data"], ensure_ascii=False, indent=2))
    print(
        f"Onay öncesi canlı durum: {engine.objects['asset-kuzey-1'].properties['status']}"
    )

    # 4. Görev ayrılığı + Komutan onayı
    _banner("4) Görev Ayrılığı Kontrolü ve Komutan Onayı")
    approved = engine.approve_action(commander, proposal_id, approve=True)
    print(f"Öneri Durumu         : {approved.status}")
    print(f"Onaylayan            : {approved.approved_by}")
    print(
        f"Güncel Varlık Durumu : {engine.objects['asset-kuzey-1'].properties['status']}"
    )
    print(
        f"Güncel Bölge         : {engine.objects['asset-kuzey-1'].properties['last_known_region']}"
    )

    # 5. Hash-zincirli denetim izi doğrulaması
    _banner("5) SHA-256 Hash-Zincirli Denetim İzi Bütünlük Doğrulaması")
    print(f"Toplam Denetim Kaydı : {len(engine.audit.entries)}")
    print(f"Zincir Bütünlüğü     : {engine.audit.verify_integrity()}")
    print(f"Son Kayıt Özeti      : {engine.audit.entries[-1].entry_hash[:24]}...")

    # 6. Çift-zamanlı `as_of` sorgusu ve geri alınabilir `unmerge`
    _banner("6) Çift-Zamanlı As-Of Sorgusu ve Geri Alınabilir Unmerge")
    past_view = gateway.invoke_tool(
        commander,
        "get_object_as_of",
        {"object_id": "asset-kuzey-1", "as_of_iso": initial_recorded_at},
    )
    print(
        f"İlk Anlık Görüntü (v{past_view['data']['version']}) Durumu: "
        f"{past_view['data']['properties']['status']} / "
        f"{past_view['data']['properties']['last_known_region']}"
    )
    restored = engine.resolver.unmerge(
        commander, merge_decision.merge_id, reason="Analist manuel inceleme ayrımı"
    )
    print(
        f"Unmerge Sonrası Geri Dönen Ham Gözlemler: {[o.object_id for o in restored]}"
    )
    print(
        f"Güncel Zincir Bütünlüğü (Unmerge Dahil) : {engine.audit.verify_integrity()}"
    )


if __name__ == "__main__":
    main()
