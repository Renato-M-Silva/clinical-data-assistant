"""
Synthetic physiotherapy data generator (OMOP-style tables).

Generates synthetic patients, treatment episodes (injuries), sessions (visits)
and pain / mobility measurements, then injects known data quality problems and
records every one of them in an anomaly log, so later quality checks can be
evaluated against a known answer key.

All data are synthetic. No real patient data is used.
"""

import csv
import os
import random
from datetime import date, timedelta
import string

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SEED = 42                       # fixed seed: the same data on every run
N_PATIENTS = 500
ANOMALY_RATE = 0.08             # share of rows (per table) that get one injected anomaly
MISSING_CODE_RATE = 0.15        # share of diagnoses whose ICD-10 code is removed on purpose
REINJURY_RATE = 0.10            # chance of a second episode with the same diagnosis
NEW_INJURY_RATE = 0.30          # chance of an additional episode with another diagnosis
NON_RESPONDER_RATE = 0.10       # share of episodes where the patient barely improves
REFERENCE_DATE = date(2025, 1, 1)   # fixed "today"; nothing valid is generated after it
FIRST_YEAR, LAST_YEAR = 2012, 2023  # range of first injury dates
SIDE_MENTION_RATE = 0.5       # chance that the free text names the side (right / left / bilateral)
QUALIFIER_MENTION_RATE = 0.5  # chance that the free text names the qualifier (e.g. complete, lumbar)

# OMOP concept ids used below
GENDER_CONCEPTS = {"M": 8507, "F": 8532}
OUTPATIENT_VISIT_CONCEPT = 9202
PAIN_CONCEPT_ID = 2000000001       # local concept (ids above 2,000,000,000 are reserved for local use)
MOBILITY_CONCEPT_ID = 2000000002   # local concept
PERCENT_UNIT_CONCEPT = 8554

# Diagnoses with full ICD-10-CM codes from the Portuguese official catalogue (v11.0.0).
# standard_concept_id comes from the GiBleed concept subset (query Q9); 0 = no standard concept in our subset.
# Each code is a tuple (code, side, qualifier); side is "right", "left", "bilateral" or "" (unspecified).
# "texts" are templates that need the side and/or the qualifier; "plain" texts need nothing.
DIAGNOSES = [
    {"name": "Rotator Cuff Tear", "concept_id": 4146173, "typical_days": 60,
     "codes": [("M75100", "", "unspecified"), ("M75101", "right", "unspecified"), ("M75102", "left", "unspecified"),
               ("M75110", "", "incomplete"), ("M75111", "right", "incomplete"), ("M75112", "left", "incomplete"),
               ("M75120", "", "complete"), ("M75121", "right", "complete"), ("M75122", "left", "complete")],
     "texts": ["{qualifier} rotator cuff tear with {side} shoulder pain on overhead movement",
               "{side} shoulder pain and weakness, {qualifier} rotator cuff tear",
               "Rotator cuff tear, {qualifier}, limited elevation of the shoulder",
               "Shoulder pain on overhead movement, {side} rotator cuff tear"],
     "plain": ["Rotator cuff tear with shoulder pain on overhead movement",
               "Shoulder pain and weakness, suspected rotator cuff tear",
               "Rotator cuff tear with limited shoulder elevation"]},
    {"name": "ACL Injury", "concept_id": 40479768, "typical_days": 120,
     "codes": [("S83511D", "right", "anterior"), ("S83512D", "left", "anterior"), ("S83519D", "", "anterior"),
               ("S83501D", "right", ""), ("S83502D", "left", ""), ("S83509D", "", "")],
     "texts": ["{qualifier} cruciate ligament injury of the {side} knee after a twisting movement",
               "{side} knee pain and instability, {qualifier} cruciate ligament tear",
               "Knee instability after sports injury, {qualifier} cruciate ligament",
               "{side} knee injury with instability after a twist"],
     "plain": ["Knee injury with instability after a twisting movement",
               "Knee pain and instability, cruciate ligament tear",
               "Knee instability after sports injury"]},
    {"name": "Lumbar Disc Herniation", "concept_id": 0, "typical_days": 90,
     "codes": [("M5126", "", "lumbar"), ("M5127", "", "lumbosacral")],
     "texts": ["{qualifier} disc herniation with low back pain",
               "Low back pain with {qualifier} disc herniation",
               "Disc herniation on imaging at the {qualifier} level"],
     "plain": ["Disc herniation with low back pain",
               "Low back pain with disc herniation on imaging",
               "Disc herniation on imaging"]},
    {"name": "Cervical Radiculopathy", "concept_id": 0, "typical_days": 75,
     "codes": [("M5412", "", "cervical"), ("M5413", "", "cervicothoracic"), ("M5010", "", "cervical disc"),
               ("M50122", "", "C5-C6 disc"), ("M50123", "", "C6-C7 disc")],
     "texts": ["Neck pain radiating to the arm, {qualifier} radiculopathy",
               "{qualifier} nerve root compression with arm numbness and reduced neck mobility",
               "Cervical radicular pain, {qualifier}"],
     "plain": ["Neck pain radiating to the arm with arm numbness",
               "Cervical radicular pain",
               "Nerve root compression with arm numbness and reduced neck mobility"]},
    {"name": "Ankle Sprain", "concept_id": 81151, "typical_days": 45,
     "codes": [("S93401D", "right", ""), ("S93402D", "left", ""), ("S93409D", "", ""),
               ("S93491D", "right", "lateral"), ("S93492D", "left", "lateral"), ("S93499D", "", "lateral")],
     "texts": ["{qualifier} sprain of the {side} ankle after an inversion injury",
               "{side} ankle sprain with swelling and pain on weight bearing, {qualifier} ligament",
               "Acute {qualifier} ankle sprain with limited range of motion",
               "{side} ankle sprain after an inversion injury"],
     "plain": ["Ankle sprain after an inversion injury",
               "Ankle sprain with swelling and pain on weight bearing",
               "Acute ankle sprain with limited range of motion"]},
    {"name": "Knee Osteoarthritis", "concept_id": 0, "typical_days": 120,
     "codes": [("M170", "bilateral", "primary"), ("M1710", "", "primary"), ("M1711", "right", "primary"),
               ("M1712", "left", "primary"), ("M179", "", "")],
     "texts": ["{qualifier} osteoarthritis of the {side} knee with pain on walking and on stairs",
               "{side} knee pain and morning stiffness, {qualifier} osteoarthritis",
               "Degenerative disease of the knee, {qualifier}",
               "Osteoarthritis of the {side} knee with pain on walking"],
     "plain": ["Knee osteoarthritis with pain on walking and on stairs",
               "Knee pain and morning stiffness, osteoarthritis",
               "Degenerative disease of the knee joint"]},
]

# Column lists for each output file
FIELDS = {
    "person": ["person_id", "gender_concept_id", "year_of_birth", "month_of_birth", "day_of_birth",
               "race_concept_id", "ethnicity_concept_id", "person_source_value", "gender_source_value"],
    "observation_period": ["observation_period_id", "person_id", "observation_period_start_date",
                           "observation_period_end_date", "period_type_concept_id"],
    "visit_occurrence": ["visit_occurrence_id", "person_id", "visit_concept_id", "visit_start_date",
                         "visit_end_date", "visit_type_concept_id"],
    "condition_occurrence": ["condition_occurrence_id", "person_id", "condition_concept_id",
                             "condition_start_date", "condition_end_date", "condition_type_concept_id",
                             "visit_occurrence_id", "condition_source_value", "condition_source_concept_id"],
    "measurement": ["measurement_id", "person_id", "measurement_concept_id", "measurement_date",
                    "measurement_type_concept_id", "value_as_number", "unit_concept_id",
                    "visit_occurrence_id", "measurement_source_value", "unit_source_value"],
    "condition_text": ["condition_occurrence_id", "diagnosis_text"],
    "icd10_ground_truth": ["condition_occurrence_id", "true_icd10", "true_diagnosis", "code_removed"],
    "icd10_mapping": ["source_code", "diagnosis_name", "standard_concept_id", "mapping_status", "mapping_note"],
    "concept_local": ["concept_id", "concept_name", "domain_id", "vocabulary_id", "concept_class_id"],
    "anomaly_log": ["table", "row_id", "column", "anomaly_type", "original_value", "injected_value"],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def random_date(rng, first_year, last_year):
    """Return a random date between 1 Jan of first_year and 31 Dec of last_year."""
    start = date(first_year, 1, 1)
    end = date(last_year, 12, 31)
    return start + timedelta(days=rng.randint(0, (end - start).days))


def clamp(value, low, high):
    """Keep a value inside [low, high]."""
    return max(low, min(high, value))

def render_text(rng, diagnosis, side, qualifier):
    """
    Build the free-text diagnosis. The side and the qualifier are mentioned only part of the time.
    Only templates whose placeholders can all be filled are used; otherwise a plain text is chosen,
    so there are never gaps like 'of the  knee' in the generated text.
    """
    fields = {}
    if side and rng.random() < SIDE_MENTION_RATE:
        fields["side"] = side
    if qualifier and rng.random() < QUALIFIER_MENTION_RATE:
        fields["qualifier"] = qualifier

    usable_templates = []
    for template in diagnosis["texts"]:
        needed = {name for _, name, _, _ in string.Formatter().parse(template) if name}
        if needed and needed.issubset(fields):      # every placeholder of this template is available
            usable_templates.append(template)

    chosen = rng.choice(usable_templates) if usable_templates else rng.choice(diagnosis["plain"])
    text = chosen.format(**fields)
    return text[0].upper() + text[1:]

def write_csv(path, rows, fieldnames):
    """Write a list of dicts to CSV (None becomes an empty cell, i.e. NULL)."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def simulate_episode(rng, diagnosis, start_date):
    """
    Simulate one treatment episode and return a list of (date, pain, mobility).

    Pain falls and mobility rises over the sessions; "non-responders" barely change.
    Sessions after REFERENCE_DATE are dropped. Several sessions can share a date
    when the typical recovery time is short; that is acceptable for synthetic data.
    """
    n_sessions = max(4, int(rng.randint(10, 24) * rng.uniform(0.7, 1.3)))
    base_pain = rng.randint(5, 8)
    base_mobility = rng.randint(20, 50)
    responder = rng.random() > NON_RESPONDER_RATE
    pain_drop = 0.5 if responder else 0.05
    mobility_gain = 1.0 if responder else 0.05

    sessions = []
    for number in range(1, n_sessions + 1):
        fraction = number / n_sessions
        session_date = start_date + timedelta(days=int(diagnosis["typical_days"] * fraction))
        if session_date > REFERENCE_DATE:
            break
        pain = base_pain * (1 - pain_drop * fraction) + rng.uniform(-1, 1)
        mobility = base_mobility * (1 + mobility_gain * fraction) + rng.uniform(-5, 5)
        sessions.append((session_date, clamp(round(pain), 0, 10), clamp(round(mobility), 0, 100)))
    return sessions


# ---------------------------------------------------------------------------
# Clean data
# ---------------------------------------------------------------------------
def build_clean_data(rng):
    """Build all OMOP-style tables without any injected problem."""
    persons, periods, visits, conditions, measurements = [], [], [], [], []
    condition_texts, ground_truth = [], []
    visit_id = condition_id = measurement_id = 1

    for person_id in range(1, N_PATIENTS + 1):
        sex = rng.choice(["M", "F"])
        first_injury_date = random_date(rng, FIRST_YEAR, LAST_YEAR)
        birth_year = first_injury_date.year - rng.randint(18, 85)

        persons.append({
            "person_id": person_id,
            "gender_concept_id": GENDER_CONCEPTS[sex],
            "year_of_birth": birth_year,
            "month_of_birth": rng.randint(1, 12),
            "day_of_birth": rng.randint(1, 28),
            "race_concept_id": 0,
            "ethnicity_concept_id": 0,
            "person_source_value": f"PHYSIO-{person_id:04d}",
            "gender_source_value": sex,
        })

        # One base episode, plus an optional re-injury and an optional new injury
        base = rng.choice(DIAGNOSES)
        base_code = rng.choice(base["codes"])
        episodes = [(base, base_code, first_injury_date)]
        if rng.random() < REINJURY_RATE:
            episodes.append((base, base_code, first_injury_date + timedelta(days=rng.randint(60, 400))))
        if rng.random() < NEW_INJURY_RATE:
            other = rng.choice(DIAGNOSES)
            episodes.append((other, rng.choice(other["codes"]),
                             first_injury_date + timedelta(days=rng.randint(120, 900))))

        person_dates = []  # used to build the observation period
        for diagnosis, (code, side, qualifier), start_date in episodes:
            sessions = simulate_episode(rng, diagnosis, start_date)
            if not sessions:
                continue  # the episode falls entirely after the reference date

            first_visit_id = visit_id
            for session_date, pain, mobility in sessions:
                visits.append({
                    "visit_occurrence_id": visit_id, "person_id": person_id,
                    "visit_concept_id": OUTPATIENT_VISIT_CONCEPT,
                    "visit_start_date": session_date, "visit_end_date": session_date,
                    "visit_type_concept_id": 0,
                })
                for concept_id, source_value, value, unit_concept, unit_text in (
                    (PAIN_CONCEPT_ID, "PAIN_NRS", pain, 0, "score_0_10"),
                    (MOBILITY_CONCEPT_ID, "MOBILITY_PCT", mobility, PERCENT_UNIT_CONCEPT, "percent"),
                ):
                    measurements.append({
                        "measurement_id": measurement_id, "person_id": person_id,
                        "measurement_concept_id": concept_id, "measurement_date": session_date,
                        "measurement_type_concept_id": 0, "value_as_number": value,
                        "unit_concept_id": unit_concept, "visit_occurrence_id": visit_id,
                        "measurement_source_value": source_value, "unit_source_value": unit_text,
                    })
                    measurement_id += 1
                person_dates.append(session_date)
                visit_id += 1
            person_dates.append(start_date)

            # The condition starts at the injury date and ends at the last session
            conditions.append({
                "condition_occurrence_id": condition_id, "person_id": person_id,
                "condition_concept_id": diagnosis["concept_id"],
                "condition_start_date": start_date, "condition_end_date": sessions[-1][0],
                "condition_type_concept_id": 0, "visit_occurrence_id": first_visit_id,
                "condition_source_value": code, "condition_source_concept_id": 0,
            })
            condition_texts.append({"condition_occurrence_id": condition_id,
                                    "diagnosis_text": render_text(rng, diagnosis, side, qualifier)})
            ground_truth.append({"condition_occurrence_id": condition_id, "true_icd10": code,
                                 "true_diagnosis": diagnosis["name"], "code_removed": 0})
            condition_id += 1

        periods.append({
            "observation_period_id": person_id, "person_id": person_id,
            "observation_period_start_date": min(person_dates),
            "observation_period_end_date": max(person_dates),
            "period_type_concept_id": 0,
        })

    return {"person": persons, "observation_period": periods, "visit_occurrence": visits,
            "condition_occurrence": conditions, "measurement": measurements,
            "condition_text": condition_texts, "icd10_ground_truth": ground_truth}


def remove_some_icd10_codes(rng, tables):
    """
    Remove the ICD-10 code from a share of diagnoses (the text is kept).
    These records are the test set for the future ICD-10 suggester.
    """
    truth_by_id = {row["condition_occurrence_id"]: row for row in tables["icd10_ground_truth"]}
    for row in tables["condition_occurrence"]:
        if rng.random() < MISSING_CODE_RATE:
            row["condition_source_value"] = ""
            row["condition_concept_id"] = 0   # no code, so no standard concept either
            truth_by_id[row["condition_occurrence_id"]]["code_removed"] = 1


# ---------------------------------------------------------------------------
# Anomaly injection
# ---------------------------------------------------------------------------
def set_value(row, column, new_value):
    """Change one column and return (column, original, new) for the anomaly log."""
    original = row[column]
    row[column] = new_value
    return column, original, new_value


def shift_to_future(row, rng, start_column, end_column):
    """Move a start date after the reference date (the end date follows it)."""
    original = row[start_column]
    new_start = REFERENCE_DATE + timedelta(days=rng.randint(30, 400))
    row[start_column] = new_start
    row[end_column] = new_start
    return start_column, original, new_start


# Each handler changes one row and returns (column, original, new),
# or None when the anomaly does not apply to that row.
HANDLERS = {
    "person": {
        "future_birth_year": lambda r, g: set_value(r, "year_of_birth", REFERENCE_DATE.year + g.randint(1, 30)),
        "implausible_birth_year": lambda r, g: set_value(r, "year_of_birth", g.randint(1800, 1880)),
        "invalid_gender_concept": lambda r, g: set_value(r, "gender_concept_id", 99999),
        "missing_birth_year": lambda r, g: set_value(r, "year_of_birth", None),
    },
    "visit_occurrence": {
        "end_before_start": lambda r, g: set_value(r, "visit_end_date", r["visit_start_date"] - timedelta(days=g.randint(1, 30))),
        "future_visit_date": lambda r, g: shift_to_future(r, g, "visit_start_date", "visit_end_date"),
        "missing_person_id": lambda r, g: set_value(r, "person_id", None),
        "orphan_person_id": lambda r, g: set_value(r, "person_id", 999999),
    },
    "condition_occurrence": {
        "invalid_icd10_code": lambda r, g: set_value(r, "condition_source_value", "XXX") if r["condition_source_value"] else None,
        "end_before_start": lambda r, g: set_value(r, "condition_end_date", r["condition_start_date"] - timedelta(days=g.randint(1, 30))),
        "orphan_visit_id": lambda r, g: set_value(r, "visit_occurrence_id", 9999999),
        "future_start_date": lambda r, g: shift_to_future(r, g, "condition_start_date", "condition_end_date"),
    },
    "measurement": {
        "pain_out_of_range": lambda r, g: set_value(r, "value_as_number", g.randint(11, 20)) if r["measurement_source_value"] == "PAIN_NRS" else None,
        "mobility_out_of_range": lambda r, g: set_value(r, "value_as_number", g.randint(101, 200)) if r["measurement_source_value"] == "MOBILITY_PCT" else None,
        "missing_value": lambda r, g: set_value(r, "value_as_number", None),
        "negative_value": lambda r, g: set_value(r, "value_as_number", -abs(r["value_as_number"]) - 1),
    },
}
ID_COLUMNS = {"person": "person_id", "visit_occurrence": "visit_occurrence_id",
              "condition_occurrence": "condition_occurrence_id", "measurement": "measurement_id"}


def inject_anomalies(rng, tables):
    """Inject at most one anomaly into about ANOMALY_RATE of the rows of each table and log it."""
    log = []
    for table_name, handlers in HANDLERS.items():
        for row in tables[table_name]:
            if rng.random() >= ANOMALY_RATE:
                continue
            row_id = row[ID_COLUMNS[table_name]]    # read the id before any change
            names = list(handlers)
            rng.shuffle(names)
            for anomaly_name in names:              # try until one applies to this row
                result = handlers[anomaly_name](row, rng)
                if result is not None:
                    column, original, injected = result
                    log.append({"table": table_name, "row_id": row_id, "column": column,
                                "anomaly_type": anomaly_name, "original_value": original,
                                "injected_value": injected})
                    break
    return log


# ---------------------------------------------------------------------------
# Reference files and main entry point
# ---------------------------------------------------------------------------
def build_reference_tables():
    """ICD-10-CM mapping table (one row per code) and the local concepts for pain and mobility."""
    mapping = [{"source_code": code, "diagnosis_name": d["name"],
                "standard_concept_id": d["concept_id"],
                "mapping_status": "mapped" if d["concept_id"] else "unmapped",
                "mapping_note": "diagnosis-level mapping; laterality and episode are not in the concept"}
               for d in DIAGNOSES for (code, _side, _qualifier) in d["codes"]]
    local_concepts = [
        {"concept_id": PAIN_CONCEPT_ID, "concept_name": "Pain intensity, numeric rating scale 0-10 (local)",
         "domain_id": "Measurement", "vocabulary_id": "LOCAL", "concept_class_id": "Clinical Observation"},
        {"concept_id": MOBILITY_CONCEPT_ID, "concept_name": "Joint mobility, percent of normal range (local)",
         "domain_id": "Measurement", "vocabulary_id": "LOCAL", "concept_class_id": "Clinical Observation"},
    ]
    return mapping, local_concepts


def generate_physio_omop(output_dir="data/generated/physio_omop"):
    """Generate all files into output_dir and return the number of rows per file."""
    rng = random.Random(SEED)
    os.makedirs(output_dir, exist_ok=True)

    tables = build_clean_data(rng)
    remove_some_icd10_codes(rng, tables)
    anomaly_log = inject_anomalies(rng, tables)
    mapping, local_concepts = build_reference_tables()

    outputs = dict(tables)
    outputs["icd10_mapping"] = mapping
    outputs["concept_local"] = local_concepts
    outputs["anomaly_log"] = anomaly_log

    summary = {}
    for name, rows in outputs.items():
        write_csv(os.path.join(output_dir, f"{name}.csv"), rows, FIELDS[name])
        summary[name] = len(rows)
    return summary


if __name__ == "__main__":
    for file_name, n_rows in generate_physio_omop().items():
        print(f"{file_name:22s} {n_rows:>8,d}")