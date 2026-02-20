from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_loads():
    r = client.get("/")
    assert r.status_code == 200
    assert "PromptShield" in r.text


def test_analyze_detects_oversharing_and_email():
    prompt = (
        "Create a caricature of me based on everything you know about me. "
        "Email me at a@b.com"
    )
    r = client.post(
        "/analyze",
        data={
            "prompt": prompt,
            "name": "",
            "role": "",
            "vibe": "",
            "style": "",
        },
    )
    assert r.status_code == 200
    assert "High risk" in r.text or "Medium risk" in r.text
    assert "REDACTED_EMAIL" in r.text


def test_analyze_detects_token_like_strings():
    r = client.post(
        "/analyze",
        data={
            "prompt": "Here is my token ghp_1234567890ABCDEFGHijklmnOPQRST",
            "name": "",
            "role": "",
            "vibe": "",
            "style": "",
        },
    )
    assert r.status_code == 200
    assert "REDACTED_TOKEN" in r.text
