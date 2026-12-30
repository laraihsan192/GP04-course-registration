# Group 04 — Traceability Matrix

| Requirement ID | Use Case / Design Element | Increment / Version | Implementation Module(s) | Checks | Status |
| --- | --- | --- | --- | --- | --- |
| FR-01 · Demo sign-in | [Sign-in flow](architecture.md#sign-in-and-course-search-flows) | `v0.1.0-design` → `v0.1.0` | [Sign-in](../src/app.py) | Valid details open the catalog. Invalid details show an error and allow a retry. | Verified in [prototype tests](../tests/test_auth_catalog.py). |
| FR-02 · Course search | [Search flow](architecture.md#sign-in-and-course-search-flows), [Data model](../uml/data_model.md) | `v0.1.0-design` → `v0.1.0` | [Catalog](../src/app.py) | Search by name and code. Check that results show meeting times and available seats. Check the no-results message. | Verified in [prototype tests](../tests/test_auth_catalog.py). |
