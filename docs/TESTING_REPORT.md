# CampusAssist AI — Testing Report

**Date:** 2027-01-01

## 1. Backend Automated Tests (`pytest`)
Command:
```powershell
cd CampusAssist-AI/backend
.\.venv\Scripts\python.exe -m pytest -v
```
Result: **`20 passed in 69.43s`** (exit code `0`), live Gemini API active (`gemini-3.5-flash-lite` + `gemini-embedding-001` at 768 dims).

| # | Test Case | Result |
| :--- | :--- | :--- |
| 1 | `test_health_check` | PASSED |
| 2 | `test_auth_and_rbac` | PASSED |
| 3 | `test_demo1_fee_deadline_rag_with_citations` | PASSED |
| 4 | `test_demo2_hostel_application_retrieval` | PASSED |
| 5 | `test_demo3_unsupported_question_abstains` | PASSED |
| 6 | `test_demo4_attendance_ticket_routing_and_resolution` | PASSED |
| 7 | `test_demo5_document_version_update_invalidates_old` | PASSED |
| 8 | `test_multi_campus_isolation` | PASSED |
| 9 | `test_deadlines_option_c_opt_in` | PASSED |
| 10 | `test_security_headers_and_logout` | PASSED |
| 11 | `test_expired_and_invalid_jwt_rejected` | PASSED |
| 12 | `test_password_reset_flow_and_non_enumeration` | PASSED |
| 13 | `test_invalid_pdf_upload_rejected` | PASSED |
| 14 | `test_admin_department_mapping_crud` | PASSED |
| 15 | `test_cross_campus_ticket_isolation` | PASSED |
| 16 | `test_gemini_unavailable_graceful_fallback` | PASSED |
| 17 | `test_retrieval_failure_controlled_error` | PASSED |
| 18 | `test_conflicting_active_documents_abstain` | PASSED |
| 19 | `test_cache_key_isolation_across_campuses` | PASSED |
| 20 | `test_smart_routing_classification_accuracy` | PASSED |

## 2. Frontend Unit Tests (`Vitest`)
Command:
```powershell
cd CampusAssist-AI/frontend
npm test
```
Result: **`1 passed (1) | 4 passed (4)`** in `1.46s`.

## 3. Frontend Production Build (`tsc -b && vite build`)
Result: **Passed** (`2372 modules transformed`, 0 TypeScript or Vite errors).

## 4. Playwright E2E Tests
Status: **Not executed in this session.** (Built-in webview browser automation bridge was previously unavailable; Playwright spec suite is not yet added.)
