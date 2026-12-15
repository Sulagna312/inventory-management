from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    category: Optional[str] = None
    unit_cost: Optional[float] = None

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False
    # Lets the dashboard show "View PO" after a reload (it keys off purchase_order_id)
    purchase_order_id: Optional[str] = None

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

class Task(BaseModel):
    id: int
    title: str
    priority: str
    dueDate: str
    status: str = "pending"

class CreateTaskRequest(BaseModel):
    title: str
    priority: str = "medium"
    dueDate: str

# In-memory tasks added through the UI. The client merges these with the mock tasks
# in useAuth.js, so ids start high to avoid colliding with those small mock ids.
tasks: list = []
_next_task_id = 1000

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        item_dict["purchase_order_id"] = next(
            (po["id"] for po in purchase_orders if po["backlog_item_id"] == item["id"]), None
        )
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports():
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in orders:
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends():
    """Get month-over-month trends"""
    months = {}

    for order in orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

# --- Restocking ---------------------------------------------------------------

# Supplier lead time in days per category. An order's lead time is the slowest
# line in it, since the order is only complete once every item has arrived.
CATEGORY_LEAD_TIME_DAYS = {
    'Power Supplies': 5,
    'Sensors': 7,
    'Circuit Boards': 10,
    'Controllers': 12,
    'Actuators': 14,
}
DEFAULT_LEAD_TIME_DAYS = 14

TREND_PRIORITY = {'increasing': 0, 'stable': 1, 'decreasing': 2}

# Submitted restock orders live in memory, like the rest of the app's data,
# so they reset when the server restarts.
restock_orders: list = []


class RestockLine(BaseModel):
    item_sku: str
    item_name: str
    category: str
    trend: str
    demand_gap: int
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int


class RestockRecommendation(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    lines: List[RestockLine]


class RestockOrderRequest(BaseModel):
    budget: float


class RestockOrder(BaseModel):
    id: str
    submitted_at: str
    expected_delivery: str
    lead_time_days: int
    budget: float
    total_cost: float
    status: str
    lines: List[RestockLine]


def build_restock_recommendation(budget: float) -> dict:
    """Fill each forecast's demand gap, highest priority first, until the budget runs out."""
    inventory_by_sku = {item['sku']: item for item in inventory_items}
    candidates = []
    for f in demand_forecasts:
        gap = f['forecasted_demand'] - f['current_demand']
        if gap <= 0:
            continue  # demand is flat or falling, nothing to restock
        inv = inventory_by_sku.get(f['item_sku'], {})
        # Prefer live inventory pricing; fall back to the cost on the forecast record
        # because most forecast SKUs are not stocked in inventory.json.
        unit_cost = inv.get('unit_cost', f.get('unit_cost'))
        if not unit_cost:
            continue
        category = inv.get('category', f.get('category') or 'Uncategorized')
        candidates.append((f, gap, float(unit_cost), category))

    # Rising demand first, then the biggest shortfall.
    candidates.sort(key=lambda c: (TREND_PRIORITY.get(c[0]['trend'], 3), -c[1]))

    remaining = max(budget, 0.0)
    lines = []
    for f, gap, unit_cost, category in candidates:
        # Buy as many units of the gap as the remaining budget allows; a partial
        # line is better than skipping a high-priority item entirely.
        qty = min(gap, int(remaining // unit_cost))
        if qty <= 0:
            continue
        line_total = round(qty * unit_cost, 2)
        remaining = round(remaining - line_total, 2)
        lines.append({
            'item_sku': f['item_sku'], 'item_name': f['item_name'], 'category': category,
            'trend': f['trend'], 'demand_gap': gap, 'quantity': qty, 'unit_cost': unit_cost,
            'line_total': line_total,
            'lead_time_days': CATEGORY_LEAD_TIME_DAYS.get(category, DEFAULT_LEAD_TIME_DAYS),
        })
    total = round(sum(l['line_total'] for l in lines), 2)
    return {'budget': budget, 'total_cost': total, 'remaining_budget': round(budget - total, 2), 'lines': lines}


@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = 25000):
    """Recommend restock quantities from demand forecasts within a budget"""
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be non-negative")
    return build_restock_recommendation(budget)


@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def place_restock_order(request: RestockOrderRequest):
    """Submit a restock order. Lines are recomputed server-side from the budget."""
    if request.budget <= 0:
        raise HTTPException(status_code=400, detail="Budget must be positive")
    rec = build_restock_recommendation(request.budget)
    if not rec['lines']:
        raise HTTPException(status_code=400, detail="Budget is too small to restock any item")
    lead_time = max(l['lead_time_days'] for l in rec['lines'])
    now = datetime.now()
    order = {
        'id': f"RST-{len(restock_orders) + 1:04d}",
        'submitted_at': now.isoformat(timespec='seconds'),
        'expected_delivery': (now + timedelta(days=lead_time)).date().isoformat(),
        'lead_time_days': lead_time,
        'budget': request.budget,
        'total_cost': rec['total_cost'],
        'status': 'Submitted',
        'lines': rec['lines'],
    }
    restock_orders.append(order)
    return order


@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """List submitted restock orders, newest first"""
    return list(reversed(restock_orders))

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """List UI-created tasks, newest first"""
    return list(reversed(tasks))


@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    global _next_task_id
    _next_task_id += 1
    task = {"id": _next_task_id, **request.model_dump(), "status": "pending"}
    tasks.append(task)
    return task


@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: int):
    """Toggle a task between pending and completed"""
    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "pending" if task["status"] == "completed" else "completed"
            return task
    raise HTTPException(status_code=404, detail="Task not found")


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    for i, task in enumerate(tasks):
        if task["id"] == task_id:
            tasks.pop(i)
            return {"deleted": task_id}
    raise HTTPException(status_code=404, detail="Task not found")


@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for a backlog item (one PO per item)"""
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail="Backlog item not found")
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(status_code=409, detail="Purchase order already exists for this item")
    if request.quantity <= 0 or request.unit_cost < 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive and unit cost non-negative")
    po = {
        "id": f"PO-{len(purchase_orders) + 1:04d}",
        **request.model_dump(),
        "status": "Pending",
        "created_date": datetime.now().date().isoformat(),
    }
    purchase_orders.append(po)
    return po


@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order(backlog_item_id: str):
    for po in purchase_orders:
        if po["backlog_item_id"] == backlog_item_id:
            return po
    raise HTTPException(status_code=404, detail="Purchase order not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
