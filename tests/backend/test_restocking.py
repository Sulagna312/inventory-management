"""
Tests for restocking API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_restock_orders():
    """Restock orders are module-level state; clear them so tests stay independent."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestRestockingEndpoints:
    """Test suite for restocking-related endpoints."""

    def test_get_recommendations(self, client):
        """Test getting recommendations with the default budget."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "total_cost", "remaining_budget", "lines"]:
            assert field in data
        assert isinstance(data["lines"], list)
        assert len(data["lines"]) > 0

    def test_recommendations_within_budget(self, client):
        """Test that total cost never exceeds the budget."""
        for budget in [0, 500, 5000, 25000, 100000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.01
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_recommendations_zero_budget(self, client):
        """Test that a zero budget recommends nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["lines"] == []
        assert data["total_cost"] == 0

    def test_recommendations_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400

    def test_recommendation_line_calculation(self, client):
        """Test line totals and that quantities never exceed the demand gap."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for line in data["lines"]:
            assert isinstance(line["quantity"], int)
            assert 0 < line["quantity"] <= line["demand_gap"]
            assert abs(line["line_total"] - line["quantity"] * line["unit_cost"]) < 0.01
            assert line["lead_time_days"] > 0

    def test_recommendations_skip_decreasing_demand(self, client):
        """Test that items whose demand is not growing are never recommended."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        assert all(line["demand_gap"] > 0 for line in data["lines"])
        assert all(line["trend"].lower() != "decreasing" for line in data["lines"])

    def test_recommendations_prioritize_increasing(self, client):
        """Test that increasing-trend items come before stable ones."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        trends = [line["trend"] for line in data["lines"]]
        if "stable" in trends and "increasing" in trends:
            assert trends.index("stable") > max(
                i for i, t in enumerate(trends) if t == "increasing"
            )

    def test_place_restock_order(self, client):
        """Test submitting a restock order."""
        response = client.post("/api/restocking/orders", json={"budget": 25000})
        assert response.status_code == 201

        order = response.json()
        assert order["id"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == max(l["lead_time_days"] for l in order["lines"])
        assert "-" in order["expected_delivery"]
        assert order["total_cost"] <= 25000

    def test_place_restock_order_invalid_budget(self, client):
        """Test that a zero budget cannot place an order."""
        response = client.post("/api/restocking/orders", json={"budget": 0})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_place_restock_order_missing_budget(self, client):
        """Test that the request body is validated."""
        response = client.post("/api/restocking/orders", json={})
        assert response.status_code == 422

    def test_get_restock_orders(self, client):
        """Test that submitted orders are listed newest first."""
        assert client.get("/api/restocking/orders").json() == []
        client.post("/api/restocking/orders", json={"budget": 5000})
        client.post("/api/restocking/orders", json={"budget": 10000})

        data = client.get("/api/restocking/orders").json()
        assert len(data) == 2
        assert data[0]["id"] == "RST-0002"
        assert data[1]["id"] == "RST-0001"
