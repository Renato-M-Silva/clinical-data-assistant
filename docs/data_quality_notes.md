# Data quality notes

Dataset: OHDSI Eunomia GiBleed (OMOP CDM v5.5), synthetic data.

| # | Finding | How it was found | Action |
|---|---------|------------------|--------|
| 1 | `age_at_obs_start` was 0 for every person | Gold table check: observation periods start on the birth date | Replaced by `age_at_obs_end` and `age_at_first_condition` |
| 2 | Osteoarthritis recorded for 100% of persons (2,694 of 2,694, one record each) | `top_conditions` table | Unrealistic prevalence; cause not confirmed. Do not use for prevalence analyses |
| 3 | 64 of 65,332 condition records (0.1%) have no visit link | Silver check | Open: verify whether the other records point to visits that exist (only 1,037 visits for 2,694 persons) |
| 4 | One person aged 110 at end of observation (person_id 42, born 1909) | `patient_overview` table | Add a plausibility rule (flag age > 100) in the Phase 3 checks |