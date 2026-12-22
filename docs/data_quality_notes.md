# Data quality notes

Dataset: OHDSI Eunomia GiBleed (OMOP CDM v5.5), synthetic data.

| # | Finding | How it was found | Action |
|---|---------|------------------|--------|
| 1 | `age_at_obs_start` was 0 for every person | Gold table check: observation periods start on the birth date | Replaced by `age_at_obs_end` and `age_at_first_condition` |
| 2 | Osteoarthritis recorded for 100% of persons (2,694 of 2,694, one record each) | `top_conditions` table | Unrealistic prevalence; cause not confirmed. Do not use for prevalence analyses |
| 3 | 64 of 65,332 condition records (0.1%) have no visit link | Silver check | Open: verify whether the other records point to visits that exist (only 1,037 visits for 2,694 persons) |
| 4 | 47 of 2,694 persons (1.7%) are older than 100 at the end of observation (oldest: person_id 42, 110 years) | Quality check on patient_overview | Possible cause (unconfirmed): the death table is empty, so nobody dies in the data. Flag age > 100 in plausibility checks |
| 3 | 64,717 of 65,332 condition records (99.1%) reference a visit_occurrence_id that does not exist in visit_occurrence (only 1,037 visits) | Orphan check (Q0) | Cause not confirmed; likely a partial sample. Never INNER JOIN conditions to visits; take dates from the condition table |
| 5 | drug_exposure: quantity and days_supply are 0 in the sampled rows | First rows of the table | To verify across the table in Phase 3 (completeness) |
| 6 | condition_source_value mixes code systems (ICD-10-like and SNOMED) | First rows of the table | Count by pattern (Q8); informs the ICD-10 mapping |
| 7 | None of the 55 measurement concepts has a numeric value (0 of 44,053 records have value_as_number) | Q7 and Q10 completeness checks | Source values are empty (no conversion failures). Measurements can be counted but not analysed by value |
| 8 | Only 479 of 65,332 condition records (0.7%) carry an ICD-10-like source code, all one code (K92.2); the other 64,853 use 79 distinct SNOMED-style codes | Q8 pattern check | ICD-10 mapping table will be built for the concepts used in the project; the physio module will carry ICD-10 codes natively |
| 9 | drug_exposure: quantity is 0 or missing in 100% of records (67,707) | Completeness check, notebook 10 | Systematic, a property of the sample. Exposures can be counted but not dosed |

## Physio module: rule-based checks vs injected anomalies

| Result | Value |
|--------|-------|
| Injected anomalies (anomaly_log) | 2,910 across 4 tables, 16 types |
| Detected by rules | 2,910 (recall 100% for every type) |
| False positives | 0 |
| ICD-10 codes missing in data vs removed by generator | 84 vs 84 |
| Cross-table check | 494 measurements have a date different from their visit; all 494 belong to the 247 visits whose date was shifted into the future (247 x 2 measurements) | An error injected in one table leaves inconsistencies in another; the anomaly log records causes, not downstream effects |
| Same-day visits | 10 person-days with two visits (20 of 11,573 visits) | Rare; probably overlapping episodes of the same person (to confirm) |
| Evaluation lesson | A faulty ICD-10 format rule flagged 545 valid rows (false positives) while recall stayed at 100% | Precision check against the anomaly log | Always report precision together with recall |

Limitation: the rules were written from the list of injected anomaly types, so the 100% recall is circular. It shows the rules work as specified, not that they would catch unknown problems in real data. Checks 5 and 6 were added as rules that do not come from the answer key.

Contrast between datasets: GiBleed shows systematic problems (99-100% of rows affected by a single issue), while the physio module shows sparse random errors (1-3% per rule). Systematic issues point to dataset limitations; sparse ones to record-level errors to correct.

![Data quality dashboard](img/dq_dashboard.png)

## ICD-10 suggester

| Method | Level | Top-1 | Top-3 | n |
|---|---|---|---|---|
| TF-IDF baseline | category | 63.7% | 78.0% | 91 |
| TF-IDF baseline | full code | 37.4% | 58.2% | 91 |
| TF-IDF tuned | category | 76.9% | 86.8% | 91 |
| TF-IDF tuned | full code | 37.4% | 56.0% | 91 |

With 91 test records the sampling error is about +/-10 points. Only the category-level gain is clearly above noise. Results changed noticeably between two generated datasets (full-code top-1 of the baseline: 29.7% vs 37.4%), so small differences should not be over-read.
Typical errors: herniation texts mentioning "low back pain" are assigned to M5450 (the symptom instead of the diagnosis); a generic "knee injury with instability" text, which carries no ligament information, is assigned to knee osteoarthritis. The latter is a limit of the generated text, not of the method.
Embeddings (91 test records): all-MiniLM-L6-v2 reached 87.9% top-1 at category level (TF-IDF tuned: 76.9%); at full-code level no method exceeded ~37% because the free text mentions the side in only part of the cases. A biomedical sentence model (S-PubMedBert-MS-MARCO) scored lower (69.2%) than the small general model. Abstaining on the least similar 50% of cases raised MiniLM category accuracy from 87.9% to 96% (50 answered cases, threshold chosen on the same data, so optimistic); the PubMedBERT score is not a reliable confidence signal.