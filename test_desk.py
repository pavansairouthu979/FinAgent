import os, uuid, io
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
import pytest


def test_lifecycle(tmp_path, monkeypatch):
    import store, seed_database, desk, investigation, benchmark

    engine = store.create_engine("sqlite:///" + str(tmp_path / "check.db"))
    monkeypatch.setattr(seed_database, "engine", engine)
    monkeypatch.setattr(store.Session, "kw", {**store.Session.kw, "bind": engine})
    monkeypatch.setenv("USE_LLM", "0")
    monkeypatch.setenv("DEMO_PASSWORD", "Harbor!2026Demo")
    seed_database.seed()

    def client():
        c = TestClient(desk.app)
        c.headers["x-finagent"] = "desk"
        return c

    c, a, x = client(), client(), client()

    def login(conn, who):
        assert (
            conn.post(
                "/api/login",
                json=dict(email=who + "@demo.test", password="Harbor!2026Demo"),
            ).status_code
            == 200
        )

    assert c.get("/api/state").status_code == 401
    login(c, "customer")
    login(a, "analyst")
    assert x.post(
        "/api/register",
        json=dict(name="Test", email="isolate@example.org", password="Account!2026"),
    ).is_success
    assert (
        x.post(
            "/api/tickets", data=dict(payment="TX-01-001", message="Duplicate")
        ).status_code
        == 404
    )
    assert c.get("/api/metrics").status_code == 403
    assert a.get("/api/audit").status_code == 403
    assert a.get("/api/metrics").is_success
    assert a.get("/api/library").json()[0]["provider"] == "Stripe"
    for i, msg, label, expected in benchmark.cases:
        pid = f"TX-01-{i:03}"
        files = None
        if i == 7:
            with store.Session() as s:
                files = {
                    "file": (
                        "test.pdf",
                        benchmark.pdf(s.get(store.Payment, pid)),
                        "application/pdf",
                    )
                }
        res = c.post("/api/tickets", data={"payment": pid, "message": msg}, files=files)
        assert res.is_success, res.text
        t = c.get("/api/state").json()["tickets"][0]
        assert t["status"] == expected and t["category"] == label, t
        if i == 7:
            assert t["evidence"]["receipt"]["amount"] == "Conflict"
    assert x.get("/api/state").json()["tickets"] == []
    assert x.post("/api/chat/1", json={"text": "show status"}).status_code == 403
    assert c.post("/api/chat/1", json={"text": "what is next?"}).is_success
    path = "/api/review/1"
    payload = {"action": "Approve refund"}
    assert c.post(path, json=payload).status_code == 403
    assert a.post(
        path, json={"action": "Internal note", "note": "staff only"}
    ).is_success
    assert "staff only" not in c.get("/api/state").text
    assert a.post(path, json=payload).is_success
    assert a.post(path, json=payload).status_code == 409
    assert c.get("/api/state").json()["user"]["balance"] == 5200000
    assert c.post("/api/logout", json={}).is_success
    assert c.get("/api/state").status_code == 401
    login(c, "customer")
    assert c.get("/api/state").json()["user"]["balance"] == 5200000
    assert (
        c.post(
            "/api/tickets",
            data={"payment": "TX-01-002", "message": "receipt"},
            files={"file": ("f.txt", b"bad", "text/plain")},
        ).status_code
        == 422
    )


def test_ocr():
    from receipt import read
    from types import SimpleNamespace

    img = Image.new("RGB", (900, 300), "white")
    ImageDraw.Draw(img).text(
        (30, 60),
        "Amount: 99.00",
        font=ImageFont.truetype("DejaVuSans.ttf", 40),
        fill="black",
    )
    file = io.BytesIO()
    img.save(file, format="PNG")
    assert (
        read(
            file.getvalue(),
            "image/png",
            SimpleNamespace(
                id="T", amount=10000, merchant="Demo", date="2025", status="Failed"
            ),
        )["amount"]
        == "Conflict"
    )
