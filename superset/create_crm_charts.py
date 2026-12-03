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
session.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})

csrf_res = session.get("http://127.0.0.1:8088/api/v1/security/csrf_token/")
if csrf_res.status_code == 200:
    session.headers.update({"X-CSRFToken": csrf_res.json().get("result")})

# Map all datasets
ds_res = session.get("http://127.0.0.1:8088/api/v1/dataset/?q=(page_size:100)")
datasets = {d["table_name"]: d["id"] for d in ds_res.json().get("result", [])}

order_ds = datasets["home_order"]
cust_ds = datasets["home_customer"]
repeat_ds = datasets["CRM Repeat Customer Analysis"]
cat_ds = datasets["CRM Product Category Sales"]

chart_res = session.get("http://127.0.0.1:8088/api/v1/chart/?q=(page_size:100)")
existing_charts = {c["slice_name"]: c["id"] for c in chart_res.json().get("result", [])}

charts_def = [
    {
        "slice_name": "CRM - Revenue by Month",
        "viz_type": "echarts_timeseries_line",
        "datasource_id": order_ds,
        "datasource_type": "table",
        "description": "Monthly completed revenue for the past 12 months",
        "params": {
            "datasource": f"{order_ds}__table",
            "viz_type": "echarts_timeseries_line",
            "slice_name": "CRM - Revenue by Month",
            "granularity_sqla": "created_at",
            "time_grain_sqla": "P1M",
            "time_range": "No filter",
            "metrics": [{
                "expressionType": "SQL",
                "sqlExpression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
                "label": "Completed Revenue"
            }],
            "seriesType": "line",
            "show_value": True,
            "only_total": True,
            "order_desc": False,
            "color_scheme": "supersetColors",
            "y_axis_format": ",.0f",
            "rich_tooltip": True
        },
        "query_context": {
            "datasource": {"id": order_ds, "type": "table"},
            "queries": [{
                "columns": [],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
                    "label": "Completed Revenue"
                }],
                "is_timeseries": True,
                "granularity": "created_at",
                "extras": {"time_grain_sqla": "P1M"},
                "time_range": "No filter",
                "orderby": [],
                "row_limit": 100
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Top 10 Customers",
        "viz_type": "echarts_timeseries_bar",
        "datasource_id": cust_ds,
        "datasource_type": "table",
        "description": "Top 10 customers by total completed spent",
        "params": {
            "datasource": f"{cust_ds}__table",
            "viz_type": "echarts_timeseries_bar",
            "slice_name": "CRM - Top 10 Customers",
            "x_axis": "full_name",
            "metrics": [{
                "expressionType": "SQL",
                "sqlExpression": "SUM(total_spent)",
                "label": "Total Spent"
            }],
            "groupby": [],
            "row_limit": 10,
            "order_desc": True,
            "orientation": "vertical",
            "show_value": True,
            "color_scheme": "supersetColors",
            "y_axis_format": ",.0f"
        },
        "query_context": {
            "datasource": {"id": cust_ds, "type": "table"},
            "queries": [{
                "columns": ["full_name"],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(total_spent)",
                    "label": "Total Spent"
                }],
                "orderby": [[{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(total_spent)",
                    "label": "Total Spent"
                }, False]],
                "row_limit": 10
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Orders by Status",
        "viz_type": "pie",
        "datasource_id": order_ds,
        "datasource_type": "table",
        "description": "Order count distribution by status",
        "params": {
            "datasource": f"{order_ds}__table",
            "viz_type": "pie",
            "slice_name": "CRM - Orders by Status",
            "groupby": ["status"],
            "metric": {
                "expressionType": "SQL",
                "sqlExpression": "COUNT(*)",
                "label": "Order Count"
            },
            "is_donut": True,
            "show_labels": True,
            "label_type": "key_percent",
            "number_format": ",d",
            "color_scheme": "supersetColors"
        },
        "query_context": {
            "datasource": {"id": order_ds, "type": "table"},
            "queries": [{
                "columns": ["status"],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "COUNT(*)",
                    "label": "Order Count"
                }],
                "orderby": [[{
                    "expressionType": "SQL",
                    "sqlExpression": "COUNT(*)",
                    "label": "Order Count"
                }, False]],
                "row_limit": 100
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Revenue by Region",
        "viz_type": "echarts_timeseries_bar",
        "datasource_id": order_ds,
        "datasource_type": "table",
        "description": "Completed revenue by geographic region",
        "params": {
            "datasource": f"{order_ds}__table",
            "viz_type": "echarts_timeseries_bar",
            "slice_name": "CRM - Revenue by Region",
            "x_axis": "region",
            "metrics": [{
                "expressionType": "SQL",
                "sqlExpression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
                "label": "Completed Revenue"
            }],
            "groupby": [],
            "order_desc": True,
            "row_limit": 20,
            "show_value": True,
            "color_scheme": "supersetColors",
            "y_axis_format": ",.0f"
        },
        "query_context": {
            "datasource": {"id": order_ds, "type": "table"},
            "queries": [{
                "columns": ["region"],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
                    "label": "Completed Revenue"
                }],
                "orderby": [[{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
                    "label": "Completed Revenue"
                }, False]],
                "row_limit": 20
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - New Customers by Source",
        "viz_type": "echarts_timeseries_bar",
        "datasource_id": cust_ds,
        "datasource_type": "table",
        "description": "New customer acquisition count by source",
        "params": {
            "datasource": f"{cust_ds}__table",
            "viz_type": "echarts_timeseries_bar",
            "slice_name": "CRM - New Customers by Source",
            "x_axis": "source",
            "metrics": [{
                "expressionType": "SQL",
                "sqlExpression": "COUNT(*)",
                "label": "Customer Count"
            }],
            "groupby": [],
            "order_desc": True,
            "row_limit": 20,
            "show_value": True,
            "color_scheme": "supersetColors",
            "y_axis_format": ",d"
        },
        "query_context": {
            "datasource": {"id": cust_ds, "type": "table"},
            "queries": [{
                "columns": ["source"],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "COUNT(*)",
                    "label": "Customer Count"
                }],
                "orderby": [[{
                    "expressionType": "SQL",
                    "sqlExpression": "COUNT(*)",
                    "label": "Customer Count"
                }, False]],
                "row_limit": 20
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Average Order Value",
        "viz_type": "big_number_total",
        "datasource_id": order_ds,
        "datasource_type": "table",
        "description": "Average order value for completed orders",
        "params": {
            "datasource": f"{order_ds}__table",
            "viz_type": "big_number_total",
            "slice_name": "CRM - Average Order Value",
            "metric": {
                "expressionType": "SQL",
                "sqlExpression": "ROUND(AVG(CASE WHEN status = 'completed' THEN total_amount END), 0)",
                "label": "Average Order Value"
            },
            "subheader": "Average completed order value (VND)",
            "y_axis_format": ",.0f"
        },
        "query_context": {
            "datasource": {"id": order_ds, "type": "table"},
            "queries": [{
                "columns": [],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "ROUND(AVG(CASE WHEN status = 'completed' THEN total_amount END), 0)",
                    "label": "Average Order Value"
                }],
                "row_limit": 1
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Repeat Customer Rate",
        "viz_type": "big_number_total",
        "datasource_id": repeat_ds,
        "datasource_type": "table",
        "description": "Percentage of customers with at least 2 completed orders",
        "params": {
            "datasource": f"{repeat_ds}__table",
            "viz_type": "big_number_total",
            "slice_name": "CRM - Repeat Customer Rate",
            "metric": {
                "expressionType": "SQL",
                "sqlExpression": "AVG(repeat_customer_rate)",
                "label": "Repeat Customer Rate"
            },
            "subheader": "Percentage of customers with at least 2 completed orders",
            "y_axis_format": ".2%"
        },
        "query_context": {
            "datasource": {"id": repeat_ds, "type": "table"},
            "queries": [{
                "columns": [],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "AVG(repeat_customer_rate)",
                    "label": "Repeat Customer Rate"
                }],
                "row_limit": 1
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Revenue by Product Category",
        "viz_type": "echarts_timeseries_bar",
        "datasource_id": cat_ds,
        "datasource_type": "table",
        "description": "Completed revenue by product category",
        "params": {
            "datasource": f"{cat_ds}__table",
            "viz_type": "echarts_timeseries_bar",
            "slice_name": "CRM - Revenue by Product Category",
            "x_axis": "product_category",
            "metrics": [{
                "expressionType": "SQL",
                "sqlExpression": "SUM(category_revenue)",
                "label": "Category Revenue"
            }],
            "groupby": [],
            "order_desc": True,
            "row_limit": 20,
            "show_value": True,
            "color_scheme": "supersetColors",
            "y_axis_format": ",.0f"
        },
        "query_context": {
            "datasource": {"id": cat_ds, "type": "table"},
            "queries": [{
                "columns": ["product_category"],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(category_revenue)",
                    "label": "Category Revenue"
                }],
                "orderby": [[{
                    "expressionType": "SQL",
                    "sqlExpression": "SUM(category_revenue)",
                    "label": "Category Revenue"
                }, False]],
                "row_limit": 20
            }],
            "result_format": "json",
            "result_type": "full"
        }
    }
]

for c_info in charts_def:
    s_name = c_info["slice_name"]
    payload = {
        "slice_name": s_name,
        "viz_type": c_info["viz_type"],
        "datasource_id": c_info["datasource_id"],
        "datasource_type": c_info["datasource_type"],
        "description": c_info["description"],
        "params": json.dumps(c_info["params"]),
        "query_context": json.dumps(c_info["query_context"])
    }
    
    if s_name in existing_charts:
        cid = existing_charts[s_name]
        upd = session.put(f"http://127.0.0.1:8088/api/v1/chart/{cid}", json=payload)
        print(f"Updated chart '{s_name}' (ID {cid}): {upd.status_code}")
    else:
        create_res = session.post("http://127.0.0.1:8088/api/v1/chart/", json=payload)
        print(f"Created chart '{s_name}': {create_res.status_code}")

print("CHARTS_SYNCED_SUCCESSFULLY")
