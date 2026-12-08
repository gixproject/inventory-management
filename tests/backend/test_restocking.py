"""
Tests for restocking API endpoints.
"""
import json

import pytest

import main
import mock_data


@pytest.fixture(autouse=True)
def reset_submitted_orders():
    """Keep the shared in-memory submitted orders list isolated per test."""
    main.submitted_orders.clear()
    yield
    main.submitted_orders.clear()


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_recommendations_structure(self, client):
        """Test the recommendation response shape."""
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        for field in ("budget", "items", "total_cost", "remaining", "max_budget"):
            assert field in data
        for item in data["items"]:
            for field in ("sku", "name", "quantity", "unit_cost", "line_total"):
                assert field in item
            assert isinstance(item["quantity"], int)
            assert item["quantity"] > 0

    def test_recommendations_within_budget(self, client):
        """Test totals never exceed the budget and add up."""
        for budget in (0, 100, 1000, 2500, 10000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(sum(i["line_total"] for i in data["items"]) - data["total_cost"]) < 0.01
            assert abs(data["budget"] - data["total_cost"] - data["remaining"]) < 0.01

    def test_recommendations_zero_budget(self, client):
        """Test a zero budget returns no items."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_recommendations_partial_fill_priority(self, client):
        """Test the top-priority increasing item is partially filled first."""
        data = client.get("/api/restocking/recommendations?budget=1000").json()
        # WDG-001 is increasing with the largest gap (150 @ 12.50); 1000 buys 80 units.
        assert data["items"] == [{
            "sku": "WDG-001", "name": "Industrial Widget Type A",
            "quantity": 80, "unit_cost": 12.5, "line_total": 1000.0,
        }]

    def test_recommendations_full_budget_covers_all_gaps(self, client):
        """Test max_budget covers every positive demand gap and skips shrinking demand."""
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()
        skus = {i["sku"] for i in data["items"]}
        assert "MTR-304" not in skus  # decreasing demand, no gap
        assert len(skus) == 8
        assert abs(data["total_cost"] - max_budget) < 0.01

    def test_recommendations_increasing_first(self, client):
        """Test increasing-trend items come before stable ones."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        trends = {f["item_sku"]: f["trend"] for f in client.get("/api/demand").json()}
        order = [trends[i["sku"]] == "increasing" for i in data["items"]]
        assert order == sorted(order, reverse=True)

    def test_recommendations_negative_budget(self, client):
        """Test a negative budget is rejected."""
        assert client.get("/api/restocking/recommendations?budget=-1").status_code == 422

    def test_recommendations_missing_budget(self, client):
        """Test budget is required."""
        assert client.get("/api/restocking/recommendations").status_code == 422


class TestRestockingOrders:
    """Test suite for restocking order submission and listing."""

    def test_place_order(self, client):
        """Test submitting a valid order uses server prices and a 14-day lead time."""
        response = client.post("/api/restocking/orders", json={
            "budget": 500, "items": [{"sku": "WDG-001", "quantity": 10}],
        })
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == 14
        assert order["total_cost"] == 125.0
        assert order["items"][0]["unit_cost"] == 12.5

        from datetime import datetime
        submitted = datetime.fromisoformat(order["submitted_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - submitted).days == 14

    def test_place_order_over_budget(self, client):
        """Test an order above the budget is rejected."""
        response = client.post("/api/restocking/orders", json={
            "budget": 100, "items": [{"sku": "WDG-001", "quantity": 10}],
        })
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"]

    def test_place_order_unknown_sku(self, client):
        """Test an unknown SKU is rejected."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}],
        })
        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]

    def test_place_order_empty(self, client):
        """Test an empty order is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_place_order_invalid_quantity(self, client):
        """Test non-positive quantities fail validation."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "WDG-001", "quantity": 0}],
        })
        assert response.status_code == 422

    def test_list_submitted_orders_newest_first(self, client):
        """Test submitted orders are listed newest first."""
        assert client.get("/api/restocking/orders").json() == []
        for qty in (1, 2):
            client.post("/api/restocking/orders", json={
                "budget": 1000, "items": [{"sku": "GSK-203", "quantity": qty}],
            })
        data = client.get("/api/restocking/orders").json()
        assert [o["order_number"] for o in data] == ["RST-0002", "RST-0001"]

    def test_default_does_not_write_file(self, client, tmp_path, monkeypatch):
        """Test orders stay in memory when persistence is off (the default)."""
        target = tmp_path / "submitted_orders.json"
        monkeypatch.setattr(mock_data, "SUBMITTED_ORDERS_FILE", str(target))
        monkeypatch.setattr(mock_data, "PERSIST_SUBMITTED_ORDERS", False)
        client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "GSK-203", "quantity": 1}],
        })
        assert not target.exists()

    def test_persistence_writes_file(self, client, tmp_path, monkeypatch):
        """Test orders are saved to JSON when persistence is enabled."""
        target = tmp_path / "submitted_orders.json"
        monkeypatch.setattr(mock_data, "SUBMITTED_ORDERS_FILE", str(target))
        monkeypatch.setattr(mock_data, "PERSIST_SUBMITTED_ORDERS", True)
        client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"sku": "GSK-203", "quantity": 1}],
        })
        saved = json.loads(target.read_text())
        assert len(saved) == 1
        assert saved[0]["order_number"] == "RST-0001"
