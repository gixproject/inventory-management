"""
Tests for reports API endpoints.
"""


class TestReportsEndpoints:
    """Test suite for /api/reports/*."""

    def test_quarterly_reports(self, client):
        """Test quarterly reports return the four 2025 quarters in order."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200
        data = response.json()
        assert [q["quarter"] for q in data] == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]

    def test_quarterly_totals_match_orders(self, client):
        """Test quarterly order counts and revenue sum to the full order set."""
        quarters = client.get("/api/reports/quarterly").json()
        orders = client.get("/api/orders").json()
        assert sum(q["total_orders"] for q in quarters) == len(orders)
        assert round(sum(q["total_revenue"] for q in quarters), 2) == \
            round(sum(o["total_value"] for o in orders), 2)

    def test_quarterly_derived_metrics(self, client):
        """Test avg order value and fulfillment rate are consistent with raw counts."""
        for q in client.get("/api/reports/quarterly").json():
            assert q["avg_order_value"] == round(q["total_revenue"] / q["total_orders"], 2)
            assert q["fulfillment_rate"] == round(q["delivered_orders"] / q["total_orders"] * 100, 1)
            assert 0 <= q["fulfillment_rate"] <= 100
            assert q["delivered_orders"] <= q["total_orders"]

    def test_quarterly_matches_quarter_filter(self, client):
        """Test each quarter's count matches the orders quarter filter."""
        for q in client.get("/api/reports/quarterly").json():
            filtered = client.get("/api/orders", params={"month": q["quarter"]}).json()
            assert q["total_orders"] == len(filtered)

    def test_monthly_trends(self, client):
        """Test monthly trends cover 12 sorted months of 2025."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200
        months = [m["month"] for m in response.json()]
        assert months == sorted(months)
        assert months == [f"2025-{i:02d}" for i in range(1, 13)]

    def test_monthly_trends_consistency(self, client):
        """Test monthly counts sum to total orders and delivered never exceeds count."""
        data = client.get("/api/reports/monthly-trends").json()
        assert sum(m["order_count"] for m in data) == 250
        for m in data:
            assert 0 <= m["delivered_count"] <= m["order_count"]
            assert m["revenue"] >= 0

    def test_monthly_matches_quarterly(self, client):
        """Test three months of trends add up to their quarter."""
        months = {m["month"]: m for m in client.get("/api/reports/monthly-trends").json()}
        q1 = client.get("/api/reports/quarterly").json()[0]
        q1_months = [months[f"2025-0{i}"] for i in (1, 2, 3)]
        assert sum(m["order_count"] for m in q1_months) == q1["total_orders"]
        assert sum(m["delivered_count"] for m in q1_months) == q1["delivered_orders"]
