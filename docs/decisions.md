# Decision log

| Date | Decision | Why | Alternatives considered |
|---|---|---|---|
| 2026-12-11 | Use Databricks Free Edition as the main environment | Free; internet access tested OK for GitHub, raw GitHub, Hugging Face and PyPI | |
| 2026-12-11	| Dedicated catalog clinical_data_assistant with schemas bronze, silver, gold	| Keeps this project separate from earlier ones; names without hyphens avoid quoting in SQL; layers map to the medallion pattern	| Reusing the default workspace catalog |
| 2026-12-11 | Start with Eunomia GiBleed, OMOP CDM v5.5 | Small, current default of Eunomia; physio module will use the same CDM version | CDM 5.3 (needed for the 10k Synthea sets) |
| 2026-12-11 | Build a small ICD-10 to concept mapping table ourselves | GiBleed ships only a minimal vocabulary subset (concept_relationship is almost empty) | Downloading full vocabularies from ATHENA (licence terms to check) |
| 2026-12-11 | Silver: try_cast with conversion-failure counts; lowercase column names; Gold: two analysis tables | Keeps raw data untouched in Bronze; failures are counted, not hidden | Failing the job on first bad value |
| 2026-12-19 | Build the ICD-10 mapping ourselves, starting from the source-code inventory (Q9) | GiBleed has almost no ICD-10 codes and a nearly empty concept_relationship | Download full vocabularies from ATHENA (licence terms to check) |
| 2026-12-19 | Physio module: generator with fixed seed (42), 500 patients, 8% injected anomalies, every anomaly written to anomaly_log.csv | Reproducible data and a known answer key to evaluate quality checks | Random data without a log |
| 2026-12-19 | Physio data kept to 6 diagnoses from an earlier project; M17.0 replaced by M17.9 (knee osteoarthritis, unspecified) | M17.0 is bilateral primary osteoarthritis, too specific | Keep M17.0 |
| 2026-12-19 | Silver for physio uses explicit per-column types; zero conversion failures despite 2,910 injected anomalies | Anomalies are semantic (e.g. pain 15, future dates), not type errors, so they need business rules (Phase 3) | Infer types from column names |
| 2026-12-19 | 15% of ICD-10 codes removed on purpose (84 of 692 = 12.1% in this seed); true codes kept in icd10_ground_truth | Test set for the future ICD-10 suggester; deviation from 15% is sampling noise (about 2 SD) | Remove exactly 15% |
| 2026-12-19 | Evaluate quality rules against the anomaly log and add rules not derived from it | Recall of 100% is circular; extra checks look for problems the generator was not designed to inject | Report 100% recall without caveats |
