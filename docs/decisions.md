# Decision log

| Date | Decision | Why | Alternatives considered |
|---|---|---|---|
|2026-12-11 | Use Databricks Free Edition as the main environment | Free; internet access tested OK for GitHub, raw GitHub, Hugging Face and PyPI | |
|2026-12-11	| Dedicated catalog clinical_data_assistant with schemas bronze, silver, gold	| Keeps this project separate from earlier ones; names without hyphens avoid quoting in SQL; layers map to the medallion pattern	| Reusing the default workspace catalog |
