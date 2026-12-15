"""
Tests for task and purchase order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def isolate_state():
    """These endpoints mutate module-level lists, so restore them after each test."""
    tasks_before = list(main.tasks)
    pos_before = list(main.purchase_orders)
    yield
    main.tasks[:] = tasks_before
    main.purchase_orders[:] = pos_before


def _po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Components",
        "quantity": 10,
        "unit_cost": 12.5,
        "expected_delivery_date": "2026-01-15",
        "notes": "rush",
    }
    payload.update(overrides)
    return payload


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks(self, client):
        """Test getting tasks returns a list."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task returns it as pending with an id."""
        response = client.post(
            "/api/tasks",
            json={"title": "Check stock", "priority": "high", "dueDate": "2026-01-02"},
        )
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Check stock"
        assert task["priority"] == "high"
        assert task["status"] == "pending"
        assert isinstance(task["id"], int)

        assert any(t["id"] == task["id"] for t in client.get("/api/tasks").json())

    def test_create_task_missing_title(self, client):
        """Test creating a task without a title fails validation."""
        response = client.post("/api/tasks", json={"dueDate": "2026-01-02"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task flips pending and completed."""
        task = client.post(
            "/api/tasks", json={"title": "t", "priority": "low", "dueDate": "2026-01-02"}
        ).json()

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it."""
        task = client.post(
            "/api/tasks", json={"title": "t", "priority": "low", "dueDate": "2026-01-02"}
        ).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert not any(t["id"] == task["id"] for t in client.get("/api/tasks").json())

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/999999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/999999")
        assert response.status_code == 404


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def _backlog_id(self, client):
        return client.get("/api/backlog").json()[0]["id"]

    def test_create_purchase_order(self, client):
        """Test creating a purchase order for a backlog item."""
        item_id = self._backlog_id(client)
        response = client.post("/api/purchase-orders", json=_po_payload(item_id))
        assert response.status_code == 201

        po = response.json()
        assert po["backlog_item_id"] == item_id
        assert po["status"] == "Pending"
        assert po["supplier_name"] == "Acme Components"
        assert "id" in po and "created_date" in po

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching a purchase order by its backlog item id."""
        item_id = self._backlog_id(client)
        created = client.post("/api/purchase-orders", json=_po_payload(item_id)).json()

        response = client.get(f"/api/purchase-orders/{item_id}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_backlog_reflects_purchase_order(self, client):
        """Test the backlog endpoint exposes purchase_order_id after creation."""
        item_id = self._backlog_id(client)
        po = client.post("/api/purchase-orders", json=_po_payload(item_id)).json()

        item = next(b for b in client.get("/api/backlog").json() if b["id"] == item_id)
        assert item["has_purchase_order"] is True
        assert item["purchase_order_id"] == po["id"]

    def test_create_duplicate_purchase_order(self, client):
        """Test a second purchase order for the same item is rejected."""
        item_id = self._backlog_id(client)
        client.post("/api/purchase-orders", json=_po_payload(item_id))
        response = client.post("/api/purchase-orders", json=_po_payload(item_id))
        assert response.status_code == 409

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test creating a purchase order for a missing backlog item."""
        response = client.post("/api/purchase-orders", json=_po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_invalid_quantity(self, client):
        """Test a non-positive quantity is rejected."""
        item_id = self._backlog_id(client)
        response = client.post("/api/purchase-orders", json=_po_payload(item_id, quantity=0))
        assert response.status_code == 400

    def test_get_nonexistent_purchase_order(self, client):
        """Test getting a purchase order that doesn't exist."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
