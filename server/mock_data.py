"""
Mock data for the Factory Inventory Management System
This module loads sample data from JSON files for inventory items, orders, demand forecasts, and backlog items.
All data is from September 2025 and includes warehouse, category, and date fields for filtering.
"""

import json
import os

# Get the directory where this file is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')

def load_json_file(filename):
    """Load data from a JSON file in the data directory"""
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, 'r') as f:
        return json.load(f)

# Load all datasets from JSON files
inventory_items = load_json_file('inventory.json')
orders = load_json_file('orders.json')
demand_forecasts = load_json_file('demand_forecasts.json')
backlog_items = load_json_file('backlog_items.json')

# Load spending data
spending_data = load_json_file('spending.json')
spending_summary = spending_data['spending_summary']
monthly_spending = spending_data['monthly_spending']
category_spending = spending_data['category_spending']

# Load transactions
recent_transactions = load_json_file('transactions.json')

# Load purchase orders
purchase_orders = load_json_file('purchase_orders.json')

# Submitted restocking orders. In memory by default (reset on restart).
# Set PERSIST_SUBMITTED_ORDERS=1 to load from and save to data/submitted_orders.json.
SUBMITTED_ORDERS_FILE = os.path.join(DATA_DIR, 'submitted_orders.json')
PERSIST_SUBMITTED_ORDERS = os.environ.get('PERSIST_SUBMITTED_ORDERS', '').lower() in ('1', 'true', 'yes')

def _load_submitted_orders():
    if PERSIST_SUBMITTED_ORDERS and os.path.exists(SUBMITTED_ORDERS_FILE):
        return load_json_file('submitted_orders.json')
    return []

submitted_orders = _load_submitted_orders()

def save_submitted_orders(items):
    """Persist submitted orders when persistence is enabled; no-op otherwise."""
    if not PERSIST_SUBMITTED_ORDERS:
        return
    # Write to a temp file then rename, so a crash mid-write cannot corrupt the file.
    tmp_path = SUBMITTED_ORDERS_FILE + '.tmp'
    with open(tmp_path, 'w') as f:
        json.dump(items, f, indent=2)
    os.replace(tmp_path, SUBMITTED_ORDERS_FILE)

# All data is now loaded from JSON files in the data/ directory
# This allows for easier maintenance and updates of the sample data
