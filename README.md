# Purchasing Quick Quote - UI and Outlook parser update

Deploy `app.py` on Streamlit. Dependencies: `requirements.txt`. Run tests with `python -m pytest -q tests`.

- Two separate, searchable Master tabs with approved alias mapping.
- Sequential MSG/EML ingestion; HTML tables and explicit plain-text offers supported.
- Source and line/table position retained, duplicates prevented by SHA-256.
- No automatic equivalence of supplier legal entities.

**Limitations:** This is a focused UI and parser repair, not the complete original six-source purchasing platform. Nested MSG attachments, quoted historical tables with nonstandard reply boundaries, and row-level revisions cannot be guaranteed without real anonymized acceptance samples. The local SQLite database is not durable on Streamlit Community Cloud after a server restart. Production requires IT-approved persistent storage and authentication.

## Integrated workflow
`app.py` now includes sequential Excel import, source-driven material/supplier approval, MSG/EML/CBD quote candidate import, manual verified-price savings and BI overview. Run `streamlit run app.py`.

This is a development release, not production-certified. Source readers cover common layouts; real source reconciliation is pending. SQLite on Community Cloud is not durable after restarts. Outlook forwarded/nested historical HTML may need manual review. FX conversion is not automated; different currencies must not be directly compared. The dashboard explicitly labels unconverted source prices.
