import io
import os
import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///./test_campusassist.db"

from fastapi.testclient import TestClient  # noqa: E402
from app.database.session import Base, engine, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import _run_seed  # noqa: E402


def _make_pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


@pytest.fixture(scope="module")
def client():
    if os.path.exists("test_campusassist.db"):
        try:
            os.remove("test_campusassist.db")
        except OSError:
            pass
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _run_seed(db)
    finally:
        db.close()

    with TestClient(app) as tc:
        yield tc

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_campusassist.db"):
        try:
            os.remove("test_campusassist.db")
        except OSError:
            pass


def _login(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_check(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_auth_and_rbac(client: TestClient):
    # Invalid password rejected
    bad = client.post("/api/v1/auth/login", json={"email": "student@campusassist.edu", "password": "wrong"})
    assert bad.status_code == 401

    student_token = _login(client, "student@campusassist.edu", "Student@123")
    # Student cannot access admin analytics
    forbidden = client.get("/api/v1/admin/analytics", headers=_headers(student_token))
    assert forbidden.status_code == 403

    # Admin can access analytics
    admin_token = _login(client, "admin@campusassist.edu", "Admin@123")
    ok = client.get("/api/v1/admin/analytics", headers=_headers(admin_token))
    assert ok.status_code == 200
    assert ok.json()["active_documents"] >= 7


def test_demo1_fee_deadline_rag_with_citations(client: TestClient):
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    resp = client.post(
        "/api/v1/chat/query",
        json={"query": "What is the fee payment deadline?"},
        headers=_headers(student_token),
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["assistant_message"]
    assert data["abstained"] is False
    assert "15 January 2027" in data["content"]
    assert len(data["citations"]) >= 1
    assert data["citations"][0]["page_number"] == 1
    # Expired 2025 circular must NOT be returned
    assert all("2025" not in c["document_title"] for c in data["citations"])


def test_demo2_hostel_application_retrieval(client: TestClient):
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    resp = client.post(
        "/api/v1/chat/query",
        json={"query": "How do I apply for a hostel?"},
        headers=_headers(student_token),
    )
    assert resp.status_code == 200
    data = resp.json()["assistant_message"]
    assert data["abstained"] is False
    assert "Hostel" in data["citations"][0]["document_title"]


def test_demo3_unsupported_question_abstains(client: TestClient):
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    resp = client.post(
        "/api/v1/chat/query",
        json={"query": "What is the secret cafeteria recipe for unicorn pasta on Mars?"},
        headers=_headers(student_token),
    )
    assert resp.status_code == 200
    data = resp.json()["assistant_message"]
    assert data["abstained"] is True
    assert "couldn't find sufficient verified information" in data["content"].lower()


def test_demo4_attendance_ticket_routing_and_resolution(client: TestClient):
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    # Create attendance ticket
    create = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Attendance correction needed",
            "description": "My attendance for Tuesday lecture shows absent despite biometric scan.",
            "priority": "high",
        },
        headers=_headers(student_token),
    )
    assert create.status_code == 201, create.text
    ticket = create.json()
    assert ticket["category"] == "Attendance"
    assert "Academic" in (ticket["department_name"] or "")

    # Staff from Accounts cannot access Academic ticket
    accounts_token = _login(client, "accounts@campusassist.edu", "Staff@123")
    denied = client.get(f"/api/v1/tickets/{ticket['id']}", headers=_headers(accounts_token))
    assert denied.status_code == 403

    # Staff from Academic can resolve it and add internal note
    acad_token = _login(client, "academics@campusassist.edu", "Staff@123")
    note = client.post(
        f"/api/v1/tickets/{ticket['id']}/comments",
        json={"body": "Internal verification with faculty complete.", "is_internal": True},
        headers=_headers(acad_token),
    )
    assert note.status_code == 200
    resolved = client.patch(
        f"/api/v1/tickets/{ticket['id']}",
        json={"status": "resolved"},
        headers=_headers(acad_token),
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    # Student should NOT see internal staff notes
    student_view = client.get(f"/api/v1/tickets/{ticket['id']}", headers=_headers(student_token))
    assert student_view.status_code == 200
    assert all(not c["is_internal"] for c in student_view.json()["comments"])


def test_demo5_document_version_update_invalidates_old(client: TestClient):
    admin_token = _login(client, "admin@campusassist.edu", "Admin@123")
    student_token = _login(client, "student@campusassist.edu", "Student@123")

    docs = client.get("/api/v1/documents", headers=_headers(admin_token)).json()
    fee_doc = next(d for d in docs if "Fee Circular — Spring 2027" in d["title"])

    new_pdf = _make_pdf_bytes([
        "REVISED SPRING 2027 SEMESTER FEE PAYMENT CIRCULAR",
        "Updated Regular Fee Payment Deadline: 29 January 2027 (extended by Accounts Office).",
        "Tuition Fee remains Rs. 1,00,000 per semester.",
    ])
    upload = client.post(
        "/api/v1/documents/upload",
        data={
            "title": "Fee Circular — Spring 2027 Semester (Revised)",
            "department_id": fee_doc["department_id"],
            "version_group_id": fee_doc["version_group_id"],
            "summary": "Extended fee deadline notice",
        },
        files={"file": ("fee_circular_spring_2027_v2.pdf", new_pdf, "application/pdf")},
        headers=_headers(admin_token),
    )
    assert upload.status_code == 201, upload.text
    new_doc = upload.json()
    assert new_doc["version"] == 2

    # Old version should now be superseded
    old_check = client.get(f"/api/v1/documents/{fee_doc['id']}", headers=_headers(admin_token))
    assert old_check.json()["status"] == "superseded"

    # Student query must return revised deadline (29 January 2027), NOT old 15 January 2027
    rag = client.post(
        "/api/v1/chat/query",
        json={"query": "What is the fee payment deadline?", "use_cache": True},
        headers=_headers(student_token),
    )
    assert rag.status_code == 200
    msg = rag.json()["assistant_message"]
    assert "29 January 2027" in msg["content"]
    assert msg["citations"][0]["version"] == 2


def test_multi_campus_isolation(client: TestClient):
    main_student = _login(client, "student@campusassist.edu", "Student@123")
    north_student = _login(client, "student.north@campusassist.edu", "Student@123")

    # Main campus student must NOT see North Campus exclusive shuttle doc
    main_docs = client.get("/api/v1/documents", headers=_headers(main_student)).json()
    assert all("North Campus Exclusive" not in d["title"] for d in main_docs)

    # North campus student sees their own exclusive doc
    north_docs = client.get("/api/v1/documents", headers=_headers(north_student)).json()
    assert any("North Campus Exclusive" in d["title"] for d in north_docs)

    # Main campus student cannot retrieve North Campus exclusive content via RAG
    rag = client.post(
        "/api/v1/chat/query",
        json={"query": "What is the North Campus Shuttle Fee?"},
        headers=_headers(main_student),
    )
    assert rag.status_code == 200
    assert "4,200" not in rag.json()["assistant_message"]["content"]

    # Main campus admin cannot download North Campus document by ID
    north_doc_id = next(d["id"] for d in north_docs if "North Campus Exclusive" in d["title"])
    main_admin = _login(client, "admin@campusassist.edu", "Admin@123")
    denied = client.get(f"/api/v1/documents/{north_doc_id}/download", headers=_headers(main_admin))
    assert denied.status_code == 404


def test_deadlines_option_c_opt_in(client: TestClient):
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    dls = client.get("/api/v1/deadlines", headers=_headers(student_token)).json()
    assert len(dls) >= 1
    first_id = dls[0]["id"]
    toggle = client.post(f"/api/v1/deadlines/{first_id}/reminder?enabled=true", headers=_headers(student_token))
    assert toggle.status_code == 200
    assert toggle.json()["reminder_enabled"] is True


def test_security_headers_and_logout(client: TestClient):
    resp = client.get("/health")
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "SAMEORIGIN"
    assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    token = _login(client, "student@campusassist.edu", "Student@123")
    out = client.post("/api/v1/auth/logout", headers=_headers(token))
    assert out.status_code == 200


def test_expired_and_invalid_jwt_rejected(client: TestClient):
    bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-valid-token"})
    assert bad.status_code == 401

    from datetime import timedelta
    from app.core.security import create_access_token
    expired = create_access_token(
        subject="fake-user",
        role="student",
        campus_id="fake-campus",
        expires_delta=timedelta(minutes=-5),
    )
    exp_resp = client.get("/api/v1/auth/me", headers=_headers(expired))
    assert exp_resp.status_code == 401


def test_password_reset_flow_and_non_enumeration(client: TestClient):
    unknown = client.post("/api/v1/auth/password-reset/request", json={"email": "nobody@demo.edu"})
    assert unknown.status_code == 200
    assert "dev_reset_token" not in unknown.json()

    req = client.post("/api/v1/auth/password-reset/request", json={"email": "student@campusassist.edu"})
    assert req.status_code == 200
    token = req.json().get("dev_reset_token")
    assert token

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewPassword@123"},
    )
    assert confirm.status_code == 200
    # Login works with new password
    new_tok = _login(client, "student@campusassist.edu", "NewPassword@123")
    assert new_tok

    # Reset back to documented demo password so subsequent tests remain consistent
    req2 = client.post("/api/v1/auth/password-reset/request", json={"email": "student@campusassist.edu"})
    client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": req2.json()["dev_reset_token"], "new_password": "Student@123"},
    )


def test_invalid_pdf_upload_rejected(client: TestClient):
    admin_token = _login(client, "admin@campusassist.edu", "Admin@123")
    # Non-PDF extension
    bad_ext = client.post(
        "/api/v1/documents/upload",
        data={"title": "Not a PDF"},
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        headers=_headers(admin_token),
    )
    assert bad_ext.status_code == 400

    # Fake .pdf without %PDF magic bytes
    fake_pdf = client.post(
        "/api/v1/documents/upload",
        data={"title": "Fake PDF"},
        files={"file": ("fake.pdf", b"not really a pdf", "application/pdf")},
        headers=_headers(admin_token),
    )
    assert fake_pdf.status_code == 400


def test_admin_department_mapping_crud(client: TestClient):
    admin_token = _login(client, "admin@campusassist.edu", "Admin@123")
    created = client.post(
        "/api/v1/admin/departments",
        json={
            "code": "LIBRARY",
            "name": "Library Services",
            "description": "Book borrowing, overdue fines, e-resources",
            "email": "library@demo.edu",
            "routing_keywords": "library,book,fine,overdue,journal",
            "sla_hours": 16,
            "is_active": True,
        },
        headers=_headers(admin_token),
    )
    assert created.status_code == 201, created.text
    dept_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/admin/departments/{dept_id}",
        json={"sla_hours": 12, "is_active": True},
        headers=_headers(admin_token),
    )
    assert updated.status_code == 200
    assert updated.json()["sla_hours"] == 12


def test_cross_campus_ticket_isolation(client: TestClient):
    main_student = _login(client, "student@campusassist.edu", "Student@123")
    north_admin = _login(client, "admin.north@campusassist.edu", "Admin@123")

    t = client.post(
        "/api/v1/tickets",
        json={"subject": "Main campus private ticket", "description": "Testing isolation across campuses."},
        headers=_headers(main_student),
    )
    assert t.status_code == 201
    ticket_id = t.json()["id"]

    # North Campus admin must NOT access Main Campus ticket
    denied = client.get(f"/api/v1/tickets/{ticket_id}", headers=_headers(north_admin))
    assert denied.status_code == 404


def test_gemini_unavailable_graceful_fallback(client: TestClient, monkeypatch):
    from app.services.rag import llm as llm_module

    class _FailingModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("Simulated Gemini outage")

    class _FailingClient:
        models = _FailingModels()

    original_client = llm_module.llm_service._client
    monkeypatch.setattr(llm_module.llm_service, "_client", _FailingClient())
    try:
        student_token = _login(client, "student@campusassist.edu", "Student@123")
        resp = client.post(
            "/api/v1/chat/query",
            json={"query": "What is the hostel application deadline?", "use_cache": False},
            headers=_headers(student_token),
        )
        assert resp.status_code == 200
        msg = resp.json()["assistant_message"]
        assert msg["degraded_mode"] is True
        assert msg["abstained"] is False
        assert len(msg["citations"]) >= 1
    finally:
        monkeypatch.setattr(llm_module.llm_service, "_client", original_client)


def test_retrieval_failure_controlled_error(client: TestClient, monkeypatch):
    from app.services.rag import pipeline as rag_pipeline

    def _boom(*args, **kwargs):
        raise RuntimeError("Simulated vector store failure")

    monkeypatch.setattr(rag_pipeline, "retrieve_relevant_chunks", _boom)
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    resp = client.post(
        "/api/v1/chat/query",
        json={"query": "What are the library timings today?", "use_cache": False},
        headers=_headers(student_token),
    )
    assert resp.status_code == 200
    msg = resp.json()["assistant_message"]
    assert msg["degraded_mode"] is True
    assert msg["abstained"] is True
    assert msg["suggested_department"] is not None


def test_conflicting_active_documents_abstain(client: TestClient):
    from app.database.session import SessionLocal
    from app.models.entities import Document, DocumentChunk
    from app.services.rag.pipeline import _detect_conflict

    sample_chunks = [
        {
            "document_id": "doc-a",
            "version_group_id": "grp-shared",
            "department_id": "dept-1",
            "score": 0.85,
            "content": "The tuition fee deadline is 15 January 2027.",
        },
        {
            "document_id": "doc-b",
            "version_group_id": "grp-shared",
            "department_id": "dept-1",
            "score": 0.83,
            "content": "The tuition fee deadline is 29 January 2027.",
        },
    ]
    assert _detect_conflict(sample_chunks) is True


def test_cache_key_isolation_across_campuses():
    from app.core.cache import cache_service

    k1 = cache_service.make_query_key("campus-main", "What is the fee deadline?")
    k2 = cache_service.make_query_key("campus-north", "What is the fee deadline?")
    assert k1 != k2


def test_smart_routing_classification_accuracy(client: TestClient):
    student_token = _login(client, "student@campusassist.edu", "Student@123")
    cases = [
        ("I need a refund on my semester tuition fee payment", "Accounts"),
        ("How do I apply for hostel room change?", "Hostel"),
        ("Which documents for merit scholarship renewal?", "Scholarships"),
        ("Where can I renew my shuttle bus pass?", "Transport"),
        ("When will endsem examination hall tickets be released?", "Examinations"),
        ("My attendance shows absent incorrectly", "Attendance"),
    ]
    for query, expected_cat in cases:
        resp = client.post(
            "/api/v1/tickets/classify",
            json={"query": query},
            headers=_headers(student_token),
        )
        assert resp.status_code == 200
        assert resp.json()["category"] == expected_cat, f"{query} -> {resp.json()}"

