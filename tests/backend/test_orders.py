"""
Tests for orders API endpoints, including month/quarter filter edge cases.
"""
import json

import pytest


class TestOrdersEndpoints:
    """Test suite for /api/orders and /api/orders/{id}."""

    def test_get_all_orders(self, client):
        """Test getting all orders without filters."""
        response = client.get("/api/orders")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 250
        for field in ("id", "order_number", "status", "order_date", "total_value", "items"):
            assert field in data[0]

    @pytest.mark.xfail(strict=True, reason="Data bug: ids 201-210 are duplicated in orders.json, "
                       "so /api/orders/{id} can only return one of each pair")
    def test_order_ids_unique(self, client):
        """Test every order has a unique id."""
        ids = [o["id"] for o in client.get("/api/orders").json()]
        assert len(ids) == len(set(ids))

    def test_filter_all_values_return_everything(self, client):
        """Test 'all' for every filter behaves like no filter."""
        everything = client.get("/api/orders").json()
        response = client.get("/api/orders", params={
            "warehouse": "all", "category": "all", "status": "all", "month": "all"})
        assert response.json() == everything

    @pytest.mark.parametrize("status", ["Delivered", "Shipped", "Processing", "Backordered"])
    def test_filter_by_status(self, client, status):
        """Test status filter returns only matching orders."""
        data = client.get("/api/orders", params={"status": status}).json()
        assert data
        assert all(o["status"] == status for o in data)

    def test_filter_category_case_insensitive(self, client):
        """Test category filter ignores case."""
        lower = client.get("/api/orders", params={"category": "sensors"}).json()
        proper = client.get("/api/orders", params={"category": "Sensors"}).json()
        assert lower and lower == proper

    def test_filter_by_month(self, client):
        """Test a YYYY-MM month filter matches order_date prefix."""
        data = client.get("/api/orders", params={"month": "2025-03"}).json()
        assert len(data) == 24
        assert all(o["order_date"].startswith("2025-03") for o in data)

    def test_filter_by_quarter(self, client):
        """Test a quarter filter includes all three of its months."""
        data = client.get("/api/orders", params={"month": "Q1-2025"}).json()
        assert len(data) == 18 + 20 + 24
        assert {o["order_date"][:7] for o in data} == {"2025-01", "2025-02", "2025-03"}

    def test_quarters_partition_all_orders(self, client):
        """Test the four quarters together cover every order exactly once."""
        total = sum(len(client.get("/api/orders", params={"month": q}).json())
                    for q in ("Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"))
        assert total == 250

    def test_unknown_quarter_returns_all(self, client):
        """Test an unmapped quarter falls through to no month filtering (current behavior)."""
        data = client.get("/api/orders", params={"month": "Q9-2025"}).json()
        assert len(data) == 250

    def test_month_with_no_orders(self, client):
        """Test a month outside the data range returns an empty list, not an error."""
        response = client.get("/api/orders", params={"month": "2030-01"})
        assert response.status_code == 200
        assert response.json() == []

    def test_unknown_warehouse_returns_empty(self, client):
        """Test an unknown warehouse returns an empty list."""
        response = client.get("/api/orders", params={"warehouse": "Atlantis"})
        assert response.status_code == 200
        assert response.json() == []

    def test_combined_filters_are_intersection(self, client):
        """Test combined filters equal the intersection of single filters."""
        params = {"warehouse": "Tokyo", "status": "Delivered", "month": "Q2-2025"}
        # Key on the full record: order ids are not unique in the mock data.
        def keys(p):
            return {json.dumps(o, sort_keys=True) for o in client.get("/api/orders", params=p).json()}
        combined = keys(params)
        assert combined
        assert combined == keys({"warehouse": "Tokyo"}) & keys({"status": "Delivered"}) & keys({"month": "Q2-2025"})

    def test_get_order_by_id(self, client):
        """Test fetching a single order by id."""
        response = client.get("/api/orders/1")
        assert response.status_code == 200
        assert response.json()["id"] == "1"

    @pytest.mark.parametrize("order_id", ["does-not-exist", "0", "99999"])
    def test_get_order_not_found(self, client, order_id):
        """Test unknown order ids return 404."""
        response = client.get(f"/api/orders/{order_id}")
        assert response.status_code == 404
        assert response.json()["detail"] == "Order not found"
