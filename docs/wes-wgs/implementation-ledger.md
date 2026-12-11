# WES/WGS implementation ledger

No secrets. A phase is not complete until independent review accepts it.

| Phase | Status | Tests | Unresolved | Next |
| --- | --- | --- | --- | --- |
| TIM-56 Phases 1–7 | Accepted in prior review. Not reopened. | Regression 2026-12-06: 111 tests, exit 0, disposable Postgres on 127.0.0.1:55432. | None recorded in this pass. | — |
| TIM-56 Phase 8 corrective | Migration 0004 accepted in prior review. Migration 0005 is not accepted. The seal path no longer locks `source_artifact` after the extraction row. | Disposable Postgres 127.0.0.1:55432 on 2026-12-06: 0005 and rejection 24 tests, 43.633s, exit 0; evaluate and 0004 13 tests, 24.094s, exit 0; regression 111 tests, 182.976s, exit 0. No skips. | Rejection identity remains `(source_artifact_id, extraction_profile_id, derivation, suffix_class)`. Review asked whether same-code idempotency should also collapse different derivation or suffix values. That key was not changed. `derivation` is still a stored classification, not proof of byte inspection. | Wait for independent review of the lock-order correction and of the identity question. Do not start another phase. |
