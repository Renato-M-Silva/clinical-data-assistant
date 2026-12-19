# Data quality notes

Dataset: OHDSI Eunomia GiBleed (OMOP CDM v5.5), synthetic data.

| # | Finding | How it was found | Action |
|---|---------|------------------|--------|
| 1 | `age_at_obs_start` was 0 for every person | Gold table check: observation periods start on the birth date | Replaced by `age_at_obs_end` and `age_at_first_condition` |
| 2 | Osteoarthritis recorded for 100% of persons (2,694 of 2,694, one record each) | `top_conditions` table | Unrealistic prevalence; cause not confirmed. Do not use for prevalence analyses |
| 3 | 64 of 65,332 condition records (0.1%) have no visit link | Silver check | Open: verify whether the other records point to visits that exist (only 1,037 visits for 2,694 persons) |
| 4 | One person aged 110 at end of observation (person_id 42, born 1909) | `patient_overview` table | Add a plausibility rule (flag age > 100) in the Phase 3 checks |
| 3 | 64,717 of 65,332 condition records (99.1%) reference a visit_occurrence_id that does not exist in visit_occurrence (only 1,037 visits) | Orphan check (Q0) | Cause not confirmed; likely a partial sample. Never INNER JOIN conditions to visits; take dates from the condition table |
| 5 | drug_exposure: quantity and days_supply are 0 in the sampled rows | First rows of the table | To verify across the table in Phase 3 (completeness) |
| 6 | condition_source_value mixes code systems (ICD-10-like and SNOMED) | First rows of the table | Count by pattern (Q8); informs the ICD-10 mapping |
| 7 | Numeric values missing: 0% of the top 10 measurement concepts have value_as_number (e.g. oral temperature, 12,873 records) | Q7 completeness check | Source values are empty (no conversion failures). Measurements can be counted but not analysed by value |
| 8 | Only 479 of 65,332 condition records (0.7%) carry an ICD-10-like source code, all one code (K92.2); the other 64,853 use 79 distinct SNOMED-style codes | Q8 pattern check | ICD-10 mapping table will be built for the concepts used in the project; the physio module will carry ICD-10 codes natively |
