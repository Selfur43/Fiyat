# Purchasing Quick Quote - UI and Outlook parser update

Deploy `app.py` on Streamlit. Dependencies: `requirements.txt`. Run tests with `python -m pytest -q tests`.

- Two separate, searchable Master tabs with approved alias mapping.
- Sequential MSG/EML ingestion; HTML tables and explicit plain-text offers supported.
- Source and line/table position retained, duplicates prevented by SHA-256.
- No automatic equivalence of supplier legal entities.

**Limitations:** This is a focused UI and parser repair, not the complete original six-source purchasing platform. Nested MSG attachments, quoted historical tables with nonstandard reply boundaries, and row-level revisions cannot be guaranteed without real anonymized acceptance samples. The local SQLite database is not durable on Streamlit Community Cloud after a server restart. Production requires IT-approved persistent storage and authentication.
