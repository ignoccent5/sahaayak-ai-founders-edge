from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_pressure_test():
    health = client.get("/health")
    assert health.status_code == 200

    res = client.post(
        "/api/pressure-test",
        json={
            "founder_name": "Anita",
            "language": "hi",
            "city": "Indore",
            "idea": "Call me at 9876543210 for homemade spice mixes",
            "unit_cost_inr": 60,
            "selling_price_inr": 120,
            "fixed_monthly_cost_inr": 5000,
            "initial_budget_inr": 25000,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "[REDACTED_PHONE]" in data["sanitized_idea"]
    assert data["unit_economics"]["gross_margin_pct"] == 50.0


def test_pitch_and_inventory():
    pitch = client.post(
        "/api/pitch-draft",
        json={
            "language": "te",
            "business_name": "Godavari Foods",
            "target_customer": "local families",
            "value_prop": "fresh millet snacks",
            "ask_inr": 50000,
        },
    )
    assert pitch.status_code == 200
    assert "Godavari Foods" in pitch.json()["pitch"]

    inv = client.post(
        "/api/inventory",
        json={
            "founder_id": 1,
            "sku": "PICKLE-500G",
            "unit_cost_inr": 90,
            "selling_price_inr": 160,
            "stock_qty": 5,
            "reorder_level": 15,
        },
    )
    assert inv.status_code == 200
    assert inv.json()["reorder_alert"] is True
