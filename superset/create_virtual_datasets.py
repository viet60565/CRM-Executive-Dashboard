import os, json, requests

session = requests.Session()
login_res = session.post(
    "http://127.0.0.1:8088/api/v1/security/login",
    json={"username": "admin", "password": "Admin_Superset_2026!", "provider": "db", "refresh": True}
)
token = login_res.json()["access_token"]
session.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
csrf_res = session.get("http://127.0.0.1:8088/api/v1/security/csrf_token/")
if csrf_res.status_code == 200:
    session.headers.update({"X-CSRFToken": csrf_res.json().get("result")})

res = session.get("http://127.0.0.1:8088/api/v1/dataset/?q=(page_size:100)")
existing = {d["table_name"]: d["id"] for d in res.json().get("result", [])}

# Virtual Dataset 1: CRM Sales Analysis
v_sql_1 = """SELECT
    o.id AS order_id,
    o.order_code,
    o.created_at AS order_date,
    o.status AS order_status,
    o.payment_method,
    o.total_amount,
    o.region,
    c.id AS customer_id,
    c.full_name AS customer_name,
    c.email AS customer_email,
    c.city,
    c.source AS customer_source,
    oi.id AS item_id,
    oi.quantity,
    oi.unit_price,
    oi.line_total,
    p.id AS product_id,
    p.name AS product_name,
    p.category AS product_category
FROM home_order o
JOIN home_customer c ON o.customer_id = c.id
LEFT JOIN home_orderitem oi ON oi.order_id = o.id
LEFT JOIN home_product p ON oi.product_id = p.id"""

# Virtual Dataset 2: CRM Repeat Customer Analysis (ratio 0 to 1)
v_sql_2 = """WITH customer_orders AS (
    SELECT customer_id, COUNT(*) AS completed_order_count
    FROM home_order
    WHERE status = 'completed'
    GROUP BY customer_id
)
SELECT
    ROUND(
        COUNT(CASE WHEN completed_order_count >= 2 THEN 1 END)::numeric /
        NULLIF(COUNT(*), 0),
        4
    ) AS repeat_customer_rate
FROM customer_orders"""

# Virtual Dataset 3: CRM Product Category Sales (Net completed revenue)
v_sql_3 = """SELECT
    p.category AS product_category,
    SUM(o.total_amount) AS category_revenue,
    COUNT(DISTINCT o.id) AS total_orders,
    SUM(o.quantity) AS total_items_sold
FROM home_order o
JOIN home_product p ON o.product_name = p.name
WHERE o.status = 'completed'
GROUP BY p.category
ORDER BY category_revenue DESC"""

v_datasets = [
    ("CRM Sales Analysis", v_sql_1),
    ("CRM Repeat Customer Analysis", v_sql_2),
    ("CRM Product Category Sales", v_sql_3)
]

for name, sql in v_datasets:
    if name in existing:
        did = existing[name]
        session.put(f"http://127.0.0.1:8088/api/v1/dataset/{did}", json={"sql": sql})
        print(f"Updated virtual dataset '{name}' (ID: {did})")
    else:
        payload = {"database": 1, "schema": "public", "table_name": name, "sql": sql}
        resp = session.post("http://127.0.0.1:8088/api/v1/dataset/", json=payload)
        if resp.status_code == 201:
            print(f"Created virtual dataset '{name}' ID: {resp.json().get('id')}")

print("VIRTUAL_DATASETS_SYNCED")
