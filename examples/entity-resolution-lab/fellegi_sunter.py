"""Fellegi-Sunter olasılıksal varlık çözümleme ve kinematik tutarlılık laboratuvarı.

Sıfır dış bağımlılıkla (Python 3.12 stdlib) çalışır:
- Kaba coğrafi ızgara + 30 dk zaman penceresi + çağrı işareti öneki bloklaması
- Jaro-Winkler bulanık metin benzerliği
- Haversine mesafe + kinematik hız uygunluk kontrolü (AIS spoofing engeli)
- Fellegi-Sunter log-olabilirlik ağırlıkları (m/u olasılık oranları)
- Üçlü karar bandı (AUTO_MERGE / HUMAN_REVIEW / NON_MATCH) ve bağlı bileşen kümeleme
- Sentetik AIS + RF/SIGINT + IMINT + OSINT veri seti üzerinde benchmark
"""

from __future__ import annotations

import dataclasses
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


MAX_MARITIME_SPEED_KMH = 65.0  # Tipik lojistik/ticari gemi için sert üst sınır


@dataclasses.dataclass(frozen=True)
class SourceRecord:
    """Tekil sensör/kaynaktan gelen ham varlık gözlemi."""

    record_id: str
    source: str  # AIS, SIGINT, IMINT, OSINT
    name: str
    imo_or_id: str | None
    lat: float
    lon: float
    observed_at: str  # ISO UTC
    vessel_class: str
    ground_truth_entity: str  # Yalnızca benchmark değerlendirmesi için


@dataclasses.dataclass(frozen=True)
class PairScore:
    """İki kayıt arasındaki Fellegi-Sunter eşleştirme sonucu."""

    left_id: str
    right_id: str
    total_weight: float
    decision: str  # AUTO_MERGE | HUMAN_REVIEW | NON_MATCH
    kinematic_ok: bool
    implied_speed_kmh: float
    name_similarity: float
    distance_km: float


def normalize_name(name: str) -> str:
    """Çağrı/gemi adını karşılaştırma için sadeleştirir."""
    cleaned = name.upper().replace("M/V", "").replace("MV-", "").replace("MV ", "")
    return "".join(ch for ch in cleaned if ch.isalnum())


def jaro_winkler(s1: str, s2: str, prefix_weight: float = 0.1) -> float:
    """Standart Jaro-Winkler benzerlik skoru [0.0, 1.0]."""
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0

    match_dist = max(0, max(len1, len2) // 2 - 1)
    s1_matches = [False] * len1
    s2_matches = [False] * len2
    matches = 0

    for i in range(len1):
        start = max(0, i - match_dist)
        end = min(i + match_dist + 1, len2)
        for j in range(start, end):
            if s2_matches[j] or s1[i] != s2[j]:
                continue
            s1_matches[i] = True
            s2_matches[j] = True
            matches += 1
            break

    if matches == 0:
        return 0.0

    transpositions = 0
    k = 0
    for i in range(len1):
        if not s1_matches[i]:
            continue
        while not s2_matches[k]:
            k += 1
        if s1[i] != s2[k]:
            transpositions += 1
        k += 1

    jaro = (
        matches / len1 + matches / len2 + (matches - transpositions / 2) / matches
    ) / 3.0

    prefix = 0
    for c1, c2 in zip(s1[:4], s2[:4]):
        if c1 == c2:
            prefix += 1
        else:
            break

    return min(1.0, jaro + prefix * prefix_weight * (1.0 - jaro))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """İki WGS84 koordinatı arasındaki büyük daire mesafesi (km)."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _parse_ts(iso_ts: str) -> datetime:
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _ll_weight(matched: bool, m: float, u: float) -> float:
    """Fellegi-Sunter log2 olabilirlik ağırlığı."""
    if matched:
        return math.log2(m / u)
    return math.log2((1.0 - m) / (1.0 - u))


def score_pair(
    a: SourceRecord,
    b: SourceRecord,
    *,
    auto_merge_threshold: float = 4.2,
    review_threshold: float = 1.6,
    max_speed_kmh: float = MAX_MARITIME_SPEED_KMH,
) -> PairScore:
    """İki gözlem arasındaki Fellegi-Sunter ve kinematik eşleşme skorunu hesaplar."""
    dist_km = haversine_km(a.lat, a.lon, b.lat, b.lon)
    dt_hours = abs((_parse_ts(a.observed_at) - _parse_ts(b.observed_at)).total_seconds()) / 3600.0
    implied_speed = dist_km / max(dt_hours, 1.0 / 60.0)
    kinematic_ok = implied_speed <= max_speed_kmh

    n1, n2 = normalize_name(a.name), normalize_name(b.name)
    name_sim = jaro_winkler(n1, n2)

    weight = 0.0

    # 1. Deterministik IMO/ID (ikisi de mevcutsa)
    if a.imo_or_id and b.imo_or_id:
        weight += _ll_weight(a.imo_or_id == b.imo_or_id, m=0.98, u=0.005)

    # 2. İsim benzerliği (transliterasyon ve yazım hatalarına toleranslı)
    weight += _ll_weight(name_sim >= 0.84, m=0.90, u=0.04)

    # 3. Sınıf uyumu
    weight += _ll_weight(a.vessel_class == b.vessel_class, m=0.92, u=0.25)

    # 4. Mekânsal yakınlık
    weight += _ll_weight(dist_km <= 25.0, m=0.91, u=0.06)

    # 5. Kinematik uygulanabilirlik (spoofing/klonlama sert cezası)
    if not kinematic_ok:
        weight -= 12.0

    if not kinematic_ok:
        decision = "NON_MATCH"
    elif weight >= auto_merge_threshold:
        decision = "AUTO_MERGE"
    elif weight >= review_threshold:
        decision = "HUMAN_REVIEW"
    else:
        decision = "NON_MATCH"

    return PairScore(
        left_id=a.record_id,
        right_id=b.record_id,
        total_weight=round(weight, 3),
        decision=decision,
        kinematic_ok=kinematic_ok,
        implied_speed_kmh=round(implied_speed, 2),
        name_similarity=round(name_sim, 3),
        distance_km=round(dist_km, 2),
    )


def generate_candidate_pairs(
    records: list[SourceRecord],
) -> list[tuple[SourceRecord, SourceRecord]]:
    """Coğrafi ızgara + zaman kovası + çağrı işareti öneki ile aday bloklaması."""
    buckets: dict[str, list[SourceRecord]] = defaultdict(list)
    for rec in records:
        ts = _parse_ts(rec.observed_at)
        time_bucket = int(ts.timestamp()) // 1800  # 30 dakikalık kova
        lat_bin = int(math.floor(rec.lat / 0.5))
        lon_bin = int(math.floor(rec.lon / 0.5))
        prefix = normalize_name(rec.name)[:3]

        # Çoklu bloklama anahtarı: yüksek recall için iki bağımsız anahtar
        buckets[f"geo:{lat_bin}:{lon_bin}:{time_bucket}"].append(rec)
        if prefix:
            buckets[f"name:{prefix}:{time_bucket}"].append(rec)

    seen_pairs: set[tuple[str, str]] = set()
    by_id = {r.record_id: r for r in records}
    pairs: list[tuple[SourceRecord, SourceRecord]] = []
    for bucket_recs in buckets.values():
        n = len(bucket_recs)
        for i in range(n):
            for j in range(i + 1, n):
                id1, id2 = sorted((bucket_recs[i].record_id, bucket_recs[j].record_id))
                if (id1, id2) in seen_pairs:
                    continue
                seen_pairs.add((id1, id2))
                pairs.append((by_id[id1], by_id[id2]))
    return pairs


def build_clusters(
    records: list[SourceRecord], pair_scores: list[PairScore]
) -> dict[str, set[str]]:
    """AUTO_MERGE kenarlarından bağlı bileşen (connected component) kümeleri üretir."""
    parent = {r.record_id: r.record_id for r in records}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for ps in pair_scores:
        if ps.decision == "AUTO_MERGE":
            union(ps.left_id, ps.right_id)

    clusters: dict[str, set[str]] = defaultdict(set)
    for r in records:
        clusters[find(r.record_id)].add(r.record_id)
    return dict(clusters)


def build_synthetic_dataset() -> list[SourceRecord]:
    """AIS, SIGINT, IMINT, OSINT ve kasıtlı spoofing tuzağı içeren benchmark seti."""
    return [
        # Gerçek Varlık 1: E-KARADENIZ
        SourceRecord("r1", "AIS", "MV-KARADENIZ", "IMO9811001", 41.20, 39.80, "2026-12-26T08:00:00Z", "CARGO", "E-KARADENIZ"),
        SourceRecord("r2", "OSINT", "M/V Kara Deniz", "IMO9811001", 41.24, 39.83, "2026-12-26T08:15:00Z", "CARGO", "E-KARADENIZ"),
        SourceRecord("r3", "IMINT", "KARADENZ", None, 41.26, 39.85, "2026-12-26T08:20:00Z", "CARGO", "E-KARADENIZ"),
        # Spoofing Tuzağı: Aynı IMO ve isim ama 15 dk'da ~450 km uzakta!
        SourceRecord("r4", "AIS", "MV-KARADENIZ", "IMO9811001", 44.80, 36.20, "2026-12-26T08:15:00Z", "CARGO", "E-SPOOF-CLONE"),
        # Gerçek Varlık 2: E-ANADOLU
        SourceRecord("r5", "AIS", "ANADOLU-STAR", "IMO9822002", 40.95, 29.02, "2026-12-26T08:02:00Z", "TANKER", "E-ANADOLU"),
        SourceRecord("r6", "SIGINT", "ANADOLU STR", None, 40.97, 29.05, "2026-12-26T08:12:00Z", "TANKER", "E-ANADOLU"),
        SourceRecord("r7", "OSINT", "M/V Anadolu-Star", "IMO9822002", 40.99, 29.07, "2026-12-26T08:24:00Z", "TANKER", "E-ANADOLU"),
        # Gerçek Varlık 3: E-TRAKYA
        SourceRecord("r8", "AIS", "TRAKYA-04", "IMO9833003", 38.42, 27.14, "2026-12-26T08:05:00Z", "SUPPLY", "E-TRAKYA"),
        SourceRecord("r9", "IMINT", "TRAKYA 04", "IMO9833003", 38.45, 27.16, "2026-12-26T08:18:00Z", "SUPPLY", "E-TRAKYA"),
        # Gerçek Varlık 4: E-EGE (ayrı, tekil iz)
        SourceRecord("r10", "AIS", "EGE-MARINER", "IMO9844004", 36.88, 30.70, "2026-12-26T08:10:00Z", "CARGO", "E-EGE"),
        # Gerçek Varlık 5: E-MARMARA (iki kaynak, benzer ad ama farklı sınıf yok)
        SourceRecord("r11", "AIS", "MARMARA-EXPRESS", "IMO9855005", 40.75, 29.50, "2026-12-26T08:04:00Z", "CARGO", "E-MARMARA"),
        SourceRecord("r12", "SIGINT", "MARMARA EXPRES", "IMO9855005", 40.78, 29.52, "2026-12-26T08:21:00Z", "CARGO", "E-MARMARA"),
    ]


def run_benchmark(records: list[SourceRecord] | None = None) -> dict[str, Any]:
    """Tam benchmark çalıştırır ve Precision / Recall / F1 / Human Review metriklerini döner."""
    dataset = records if records is not None else build_synthetic_dataset()
    by_id = {r.record_id: r for r in dataset}
    candidates = generate_candidate_pairs(dataset)
    scored = [score_pair(a, b) for a, b in candidates]

    tp = fp = fn = review_count = spoof_blocked = 0
    all_pairs_total = len(dataset) * (len(dataset) - 1) // 2

    # Tüm gerçek eş çiftleri say
    true_pairs: set[tuple[str, str]] = set()
    for i in range(len(dataset)):
        for j in range(i + 1, len(dataset)):
            if dataset[i].ground_truth_entity == dataset[j].ground_truth_entity:
                pair_key = tuple(sorted((dataset[i].record_id, dataset[j].record_id)))
                true_pairs.add(pair_key)  # type: ignore[arg-type]

    predicted_pairs: set[tuple[str, str]] = set()
    for ps in scored:
        key = (ps.left_id, ps.right_id)
        if not ps.kinematic_ok:
            spoof_blocked += 1
        if ps.decision == "AUTO_MERGE":
            predicted_pairs.add(key)
        elif ps.decision == "HUMAN_REVIEW":
            review_count += 1

    tp = len(predicted_pairs & true_pairs)
    fp = len(predicted_pairs - true_pairs)
    fn = len(true_pairs - predicted_pairs)

    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    blocking_reduction = 1.0 - (len(candidates) / max(1, all_pairs_total))
    clusters = build_clusters(dataset, scored)

    return {
        "record_count": len(dataset),
        "all_pairs_total": all_pairs_total,
        "candidate_pairs": len(candidates),
        "blocking_reduction": round(blocking_reduction, 4),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "human_review_pairs": review_count,
        "spoof_blocked_pairs": spoof_blocked,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "cluster_count": len(clusters),
        "scored_pairs": scored,
    }


def main() -> None:
    report = run_benchmark()
    print("=" * 72)
    print("Fellegi-Sunter Tüm Kaynaklı Varlık Çözümleme Benchmark Raporu")
    print("=" * 72)
    print(f"Toplam Kayıt         : {report['record_count']}")
    print(f"Ham Çift / Aday Çift : {report['all_pairs_total']} -> {report['candidate_pairs']} "
          f"(Bloklama Azalması: %{report['blocking_reduction'] * 100:.1f})")
    print(f"Engellenen Spoofing  : {report['spoof_blocked_pairs']} kinematik imkânsız çift")
    print(f"İnsan İnceleme Bandı : {report['human_review_pairs']} çift")
    print(f"Oluşan Varlık Kümesi : {report['cluster_count']}")
    print("-" * 72)
    print(f"Precision            : {report['precision']:.4f}")
    print(f"Recall               : {report['recall']:.4f}")
    print(f"F1 Score             : {report['f1']:.4f}")
    print("=" * 72)
    print("\nAday Çift Karar Örnekleri:")
    print(f"{'Çift':<10} {'Ağırlık':>8} {'İsim':>7} {'Mesafe':>9} {'Hız(km/h)':>10} {'Karar':<14}")
    for ps in sorted(report["scored_pairs"], key=lambda x: -x.total_weight):
        print(
            f"{ps.left_id}+{ps.right_id:<7} {ps.total_weight:>8.2f} {ps.name_similarity:>7.2f} "
            f"{ps.distance_km:>8.1f}k {ps.implied_speed_kmh:>10.1f} {ps.decision:<14}"
        )


if __name__ == "__main__":
    main()
