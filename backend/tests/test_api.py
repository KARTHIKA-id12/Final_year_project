from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)


def test_health():
    assert c.get("/api/health").json()["status"] == "ok"


def test_upload_rejects_bad_type():
    r = c.post("/api/audio", files={"file": ("x.txt", b"hi", "text/plain")})
    assert r.status_code == 415


def test_full_flow():
    up = c.post("/api/audio", files={"file": ("call.wav", b"RIFFfake", "audio/wav")})
    assert up.status_code == 200
    a = c.post("/api/analyze", params={"audio_id": up.json()["audio_id"]}).json()
    assert a["verdict"] in ("HIGH RISK", "MEDIUM RISK", "LOW RISK")
    n = c.post("/api/family/notify", json={"analysis_id": a["analysis_id"]}).json()
    assert n["status"] == "pending"
    r = c.post(f"/api/family/respond/{n['request_id']}", json={"answer": "no"}).json()
    assert r["status"] == "not_me"
    assert c.get(f"/api/report/{a['analysis_id']}").status_code == 200
    assert c.delete(f"/api/analysis/{a['analysis_id']}").json()["audio_removed"] is True
    assert c.get(f"/api/analysis/{a['analysis_id']}").status_code == 404


def test_unknown_ids():
    assert c.post("/api/analyze", params={"audio_id": "nope"}).status_code == 404
    assert c.get("/api/family/status/nope").status_code == 404


def test_contacts_and_add_contact():
    # 1. Check default contacts include specified emails
    contacts = c.get("/api/family/contacts").json()
    emails = [c["email"] for c in contacts]
    assert "kenn62612@gmail.com" in emails
    assert "karthikav929@gmail.com" in emails
    assert "karthika_23aia46@kgkite.ac.in" in emails

    # 2. Add new contact externally
    res = c.post("/api/family/contacts", json={
        "name": "Dr. Suresh",
        "relation": "Family Doctor",
        "email": "doctor.suresh@example.com"
    })
    assert res.status_code == 200
    new_contact = res.json()
    assert new_contact["name"] == "Dr. Suresh"
    assert new_contact["email"] == "doctor.suresh@example.com"

    # Verify updated list
    contacts_after = c.get("/api/family/contacts").json()
    assert any(c["email"] == "doctor.suresh@example.com" for c in contacts_after)

    # 3. Validation rejection
    bad_res = c.post("/api/family/contacts", json={"name": "", "email": "test@test.com"})
    assert bad_res.status_code == 400
    bad_res2 = c.post("/api/family/contacts", json={"name": "Alice", "email": "invalidemail"})
    assert bad_res2.status_code == 400


def test_demo_notify_and_pdf():
    # Notify demo analysis
    n = c.post("/api/family/notify", json={"analysis_id": "demo"}).json()
    assert n["status"] == "pending"
    assert "pdf_url" in n
    assert n["email_status"]["success"] is True
    assert "kenn62612@gmail.com" in n["recipients"]

    # Download PDF
    pdf_res = c.get("/api/report/pdf/demo")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert len(pdf_res.content) > 1000
    assert pdf_res.content.startswith(b"%PDF")

