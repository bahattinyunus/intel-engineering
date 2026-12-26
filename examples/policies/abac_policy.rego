package intel.abac

import future.keywords.if
import future.keywords.in

# Sınıflandırma hiyerarşisi (MAC çekirdek sınırı)
classification_ranks := {
    "UNCLASSIFIED": 0,
    "RESTRICTED": 1,
    "SECRET": 2,
    "TOP_SECRET": 3,
}

default allow_read_object := false
default allow_propose_action := false
default allow_approve_action := false

# Yardımcı kural: kullanıcı etiketi kaynak etiketini domine ediyor mu?
dominates(subject, resource_marking) if {
    subject_rank := classification_ranks[subject.classification]
    resource_rank := classification_ranks[resource_marking.classification]
    subject_rank >= resource_rank
    required := {c | some c in resource_marking.compartments}
    held := {c | some c in subject.compartments}
    required == (required & held)
}

# Nesne düzeyinde okuma izni
allow_read_object if {
    dominates(input.subject, input.resource.object_marking)
}

# Hücre bazlı okuma izni (nesne izni olmadan hücre açılamaz)
allow_read_field[field_name] if {
    allow_read_object
    some field_name, _ in input.resource.properties
    not input.resource.cell_markings[field_name]
}

allow_read_field[field_name] if {
    allow_read_object
    some field_name, marking in input.resource.cell_markings
    dominates(input.subject, marking)
}

# Redakte edilmesi gereken alanlar
redacted_fields[field_name] if {
    allow_read_object
    some field_name, marking in input.resource.cell_markings
    not dominates(input.subject, marking)
}

# Aksiyon önerme yetkisi
allow_propose_action if {
    allow_read_object
    input.action.name == "reroute_asset"
    input.subject.role in {"analyst", "planner", "commander"}
}

allow_propose_action if {
    allow_read_object
    input.action.name == "task_sensor"
    input.subject.role in {"analyst", "sensor_operator", "commander"}
}

allow_propose_action if {
    allow_read_object
    input.action.name == "update_order_priority"
    input.subject.role in {"logistics_officer", "planner", "commander"}
}

# HITL onay yetkisi (reroute_asset için görev ayrılığı zorunlu)
allow_approve_action if {
    input.action.name == "reroute_asset"
    input.subject.role == "commander"
    input.subject.user_id != input.action.proposed_by
    dominates(input.subject, input.resource.object_marking)
}

allow_approve_action if {
    input.action.name == "task_sensor"
    input.subject.role in {"sensor_operator", "commander"}
    dominates(input.subject, input.resource.object_marking)
}

# Türetilmiş veri için En Küçük Üst Sınır (Least Upper Bound) hesabı
lub_marking(markings) := result if {
    ranks := [classification_ranks[m.classification] | some m in markings]
    max_rank := max(ranks)
    max_class := [name | some name, r in classification_ranks; r == max_rank][0]
    merged_comps := {c | some m in markings; some c in m.compartments}
    result := {
        "classification": max_class,
        "compartments": merged_comps,
    }
}
