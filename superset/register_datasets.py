import os
import json
import requests

admin_user = os.environ.get("SUPERSET_ADMIN_USERNAME", "admin")
admin_pass = os.environ.get("SUPERSET_ADMIN_PASSWORD", "Admin_Superset_2026!")

session = requests.Session()
login_res = session.post(
    "http://127.0.0.1:8088/api/v1/security/login",
    json={"username": admin_user, "password": admin_pass, "provider": "db", "refresh": True}
)
login_res.raise_for_status()
token = login_res.json()["access_token"]
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
session.headers.update(headers)

# Get CSRF
csrf_res = session.get("http://127.0.0.1:8088/api/v1/security/csrf_token/")
if csrf_res.status_code == 200:
    session.headers.update({"X-CSRFToken": csrf_res.json().get("result")})

# 1. Fetch existing datasets
existing_datasets = {}
res = session.get("http://127.0.0.1:8088/api/v1/dataset/?q=(page_size:100)")
if res.status_code == 200:
    for d in res.json().get("result", []):
        existing_datasets[d["table_name"]] = d["id"]

print(f"Existing datasets: {existing_datasets}")

# 2. Register Physical Datasets
physical_tables = ["home_customer", "home_product", "home_order", "home_orderitem", "home_aiinsight"]
dataset_ids = {}

for tbl in physical_tables:
    if tbl in existing_datasets:
        dataset_ids[tbl] = existing_datasets[tbl]
        print(f"Physical dataset '{tbl}' already exists with ID: {dataset_ids[tbl]}")
    else:
        payload = {
            "database": 1,
            "schema": "public",
            "table_name": tbl
        }
        res = session.post("http://127.0.0.1:8088/api/v1/dataset/", json=payload)
        if res.status_code == 201:
            dataset_ids[tbl] = res.json().get("id")
            print(f"Registered physical dataset '{tbl}' with ID: {dataset_ids[tbl]}")
        else:
            print(f"Failed to register '{tbl}': {res.status_code} -> {res.text}")

# 3. Configure Dataset Columns & Metrics
# Check home_order columns
if "home_order" in dataset_ids:
    ds_id = dataset_ids["home_order"]
    ds_res = session.get(f"http://127.0.0.1:8088/api/v1/dataset/{ds_id}")
    if ds_res.status_code == 200:
        ds_data = ds_res.json().get("result", {})
        cols = ds_data.get("columns", [])
        metrics = ds_data.get("metrics", [])
        
        # Ensure created_at is temporal
        for c in cols:
            if c["column_name"] == "created_at":
                c["is_dttm"] = True
            if c["column_name"] in ["status", "payment_method", "region", "order_code"]:
                c["groupby"] = True
                c["filterable"] = True
            if c["column_name"] in ["total_amount", "quantity", "discount", "unit_price"]:
                c["is_active"] = True

        # Add Completed Revenue metric
        metric_names = [m["metric_name"] for m in metrics]
        if "Completed Revenue" not in metric_names:
            metrics.append({
                "metric_name": "Completed Revenue",
                "verbose_name": "Completed Revenue",
                "metric_type": "sum",
                "expression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
            })
        
        update_payload = {"columns": cols, "metrics": metrics}
        upd_res = session.put(f"http://127.0.0.1:8088/api/v1/dataset/{ds_id}", json=update_payload)
        print(f"Configured 'home_order' columns & metrics: {upd_res.status_code}")

print("DATASETS_REGISTER_DONE")
