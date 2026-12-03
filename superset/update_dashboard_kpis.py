import os
import json
import requests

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

# 1. Map datasets
ds_res = session.get("http://127.0.0.1:8088/api/v1/dataset/?q=(page_size:100)")
datasets = {d["table_name"]: d["id"] for d in ds_res.json().get("result", [])}
print("Datasets:", datasets)
order_ds = datasets["home_order"]
cust_ds = datasets["home_customer"]

# 2. Get existing charts
c_res = session.get("http://127.0.0.1:8088/api/v1/chart/?q=(page_size:100)")
existing_charts = {c["slice_name"]: c["id"] for c in c_res.json().get("result", [])}
print("Existing charts:", existing_charts)

# 3. Create 3 additional KPI cards if not present
kpis_to_create = [
    {
        "slice_name": "CRM - Total Customers",
        "viz_type": "big_number_total",
        "datasource_id": cust_ds,
        "datasource_type": "table",
        "description": "Total registered customers in CRM",
        "params": {
            "datasource": f"{cust_ds}__table",
            "viz_type": "big_number_total",
            "slice_name": "CRM - Total Customers",
            "metric": {
                "expressionType": "SQL",
                "sqlExpression": "COUNT(*)",
                "label": "Total Customers"
            },
            "subheader": "Total active and lead customers",
            "y_axis_format": ",d"
        },
        "query_context": {
            "datasource": {"id": cust_ds, "type": "table"},
            "queries": [{
                "columns": [],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "COUNT(*)",
                    "label": "Total Customers"
                }],
                "row_limit": 1
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Completed Revenue",
        "viz_type": "big_number_total",
        "datasource_id": order_ds,
        "datasource_type": "table",
        "description": "Total net revenue from completed orders",
        "params": {
            "datasource": f"{order_ds}__table",
            "viz_type": "big_number_total",
            "slice_name": "CRM - Completed Revenue",
            "metric": {
                "expressionType": "SQL",
                "sqlExpression": "SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END)",
                "label": "Completed Revenue"
            },
            "subheader": "Total completed revenue (VND)",
            "y_axis_format": ",.0f"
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
                "row_limit": 1
            }],
            "result_format": "json",
            "result_type": "full"
        }
    },
    {
        "slice_name": "CRM - Completed Orders",
        "viz_type": "big_number_total",
        "datasource_id": order_ds,
        "datasource_type": "table",
        "description": "Total number of completed orders",
        "params": {
            "datasource": f"{order_ds}__table",
            "viz_type": "big_number_total",
            "slice_name": "CRM - Completed Orders",
            "metric": {
                "expressionType": "SQL",
                "sqlExpression": "COUNT(CASE WHEN status = 'completed' THEN 1 END)",
                "label": "Completed Orders"
            },
            "subheader": "Total orders with status 'completed'",
            "y_axis_format": ",d"
        },
        "query_context": {
            "datasource": {"id": order_ds, "type": "table"},
            "queries": [{
                "columns": [],
                "metrics": [{
                    "expressionType": "SQL",
                    "sqlExpression": "COUNT(CASE WHEN status = 'completed' THEN 1 END)",
                    "label": "Completed Orders"
                }],
                "row_limit": 1
            }],
            "result_format": "json",
            "result_type": "full"
        }
    }
]

for kpi in kpis_to_create:
    s_name = kpi["slice_name"]
    payload = {
        "slice_name": s_name,
        "viz_type": kpi["viz_type"],
        "datasource_id": kpi["datasource_id"],
        "datasource_type": kpi["datasource_type"],
        "description": kpi["description"],
        "params": json.dumps(kpi["params"]),
        "query_context": json.dumps(kpi["query_context"])
    }
    if s_name in existing_charts:
        cid = existing_charts[s_name]
        upd = session.put(f"http://127.0.0.1:8088/api/v1/chart/{cid}", json=payload)
        print(f"Updated KPI chart '{s_name}' (ID {cid}): {upd.status_code}")
    else:
        c_res = session.post("http://127.0.0.1:8088/api/v1/chart/", json=payload)
        print(f"Created KPI chart '{s_name}': {c_res.status_code}")
        if c_res.status_code == 201:
            existing_charts[s_name] = c_res.json()["id"]

# Refresh existing charts mapping
c_res = session.get("http://127.0.0.1:8088/api/v1/chart/?q=(page_size:100)")
charts = {c["slice_name"]: c["id"] for c in c_res.json().get("result", [])}

# 4. Construct updated position_json with 2 rows of KPI at the top:
# ROW-kpi-1: Total Customers (4), Completed Revenue (4), Completed Orders (4) = 12
# ROW-kpi-2: Average Order Value (6), Repeat Customer Rate (6) = 12
# ROW-revenue: Revenue by Month (8), Orders by Status (4) = 12
# ROW-region-source: Revenue by Region (6), New Customers by Source (6) = 12
# ROW-customer: Top 10 Customers (12)
# ROW-product: Revenue by Product Category (12)

position_json = {
    "DASHBOARD_VERSION_KEY": "v2",
    "ROOT_ID": {
        "type": "ROOT",
        "id": "ROOT_ID",
        "children": ["GRID_ID"]
    },
    "GRID_ID": {
        "type": "GRID",
        "id": "GRID_ID",
        "children": [
            "ROW-kpi-1",
            "ROW-kpi-2",
            "ROW-revenue",
            "ROW-region-source",
            "ROW-customer",
            "ROW-product"
        ],
        "parents": ["ROOT_ID"]
    },
    # ROW-kpi-1
    "ROW-kpi-1": {
        "type": "ROW",
        "id": "ROW-kpi-1",
        "children": ["CHART-total-cust", "CHART-comp-rev", "CHART-comp-orders"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-total-cust": {
        "type": "CHART",
        "id": "CHART-total-cust",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi-1"],
        "meta": {
            "chartId": charts["CRM - Total Customers"],
            "sliceName": "CRM - Total Customers",
            "width": 4,
            "height": 26
        }
    },
    "CHART-comp-rev": {
        "type": "CHART",
        "id": "CHART-comp-rev",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi-1"],
        "meta": {
            "chartId": charts["CRM - Completed Revenue"],
            "sliceName": "CRM - Completed Revenue",
            "width": 4,
            "height": 26
        }
    },
    "CHART-comp-orders": {
        "type": "CHART",
        "id": "CHART-comp-orders",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi-1"],
        "meta": {
            "chartId": charts["CRM - Completed Orders"],
            "sliceName": "CRM - Completed Orders",
            "width": 4,
            "height": 26
        }
    },
    # ROW-kpi-2
    "ROW-kpi-2": {
        "type": "ROW",
        "id": "ROW-kpi-2",
        "children": ["CHART-aov", "CHART-repeat"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-aov": {
        "type": "CHART",
        "id": "CHART-aov",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi-2"],
        "meta": {
            "chartId": charts["CRM - Average Order Value"],
            "sliceName": "CRM - Average Order Value",
            "width": 6,
            "height": 26
        }
    },
    "CHART-repeat": {
        "type": "CHART",
        "id": "CHART-repeat",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi-2"],
        "meta": {
            "chartId": charts["CRM - Repeat Customer Rate"],
            "sliceName": "CRM - Repeat Customer Rate",
            "width": 6,
            "height": 26
        }
    },
    # ROW-revenue
    "ROW-revenue": {
        "type": "ROW",
        "id": "ROW-revenue",
        "children": ["CHART-month", "CHART-status"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-month": {
        "type": "CHART",
        "id": "CHART-month",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-revenue"],
        "meta": {
            "chartId": charts["CRM - Revenue by Month"],
            "sliceName": "CRM - Revenue by Month",
            "width": 8,
            "height": 50
        }
    },
    "CHART-status": {
        "type": "CHART",
        "id": "CHART-status",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-revenue"],
        "meta": {
            "chartId": charts["CRM - Orders by Status"],
            "sliceName": "CRM - Orders by Status",
            "width": 4,
            "height": 50
        }
    },
    # ROW-region-source
    "ROW-region-source": {
        "type": "ROW",
        "id": "ROW-region-source",
        "children": ["CHART-region", "CHART-source"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-region": {
        "type": "CHART",
        "id": "CHART-region",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-region-source"],
        "meta": {
            "chartId": charts["CRM - Revenue by Region"],
            "sliceName": "CRM - Revenue by Region",
            "width": 6,
            "height": 50
        }
    },
    "CHART-source": {
        "type": "CHART",
        "id": "CHART-source",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-region-source"],
        "meta": {
            "chartId": charts["CRM - New Customers by Source"],
            "sliceName": "CRM - New Customers by Source",
            "width": 6,
            "height": 50
        }
    },
    # ROW-customer
    "ROW-customer": {
        "type": "ROW",
        "id": "ROW-customer",
        "children": ["CHART-top-cust"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-top-cust": {
        "type": "CHART",
        "id": "CHART-top-cust",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-customer"],
        "meta": {
            "chartId": charts["CRM - Top 10 Customers"],
            "sliceName": "CRM - Top 10 Customers",
            "width": 12,
            "height": 50
        }
    },
    # ROW-product
    "ROW-product": {
        "type": "ROW",
        "id": "ROW-product",
        "children": ["CHART-category"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-category": {
        "type": "CHART",
        "id": "CHART-category",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-product"],
        "meta": {
            "chartId": charts["CRM - Revenue by Product Category"],
            "sliceName": "CRM - Revenue by Product Category",
            "width": 12,
            "height": 50
        }
    }
}

# Preserve Native Filters
native_filters = [
    {
        "id": "NATIVE_FILTER-time-range",
        "name": "Time Range",
        "filterType": "filter_time",
        "targets": [
            {
                "datasetId": 3,
                "column": {"name": "created_at"}
            }
        ],
        "defaultDataMask": {
            "filterState": {
                "value": "No filter"
            }
        },
        "controlValues": {
            "enableEmptyFilter": False,
            "defaultToFirstItem": False,
            "multiSelect": False,
            "searchAllOptions": False,
            "inverseSelection": False
        },
        "cascadeParentIds": [],
        "scope": {
            "rootPath": ["ROOT_ID"],
            "excluded": []
        },
        "type": "NATIVE_FILTER",
        "description": "Global time range filter"
    },
    {
        "id": "NATIVE_FILTER-region",
        "name": "Region",
        "filterType": "filter_select",
        "targets": [
            {
                "datasetId": 3,
                "column": {"name": "region"}
            }
        ],
        "defaultDataMask": {
            "filterState": {
                "value": None
            }
        },
        "controlValues": {
            "enableEmptyFilter": False,
            "defaultToFirstItem": False,
            "multiSelect": True,
            "searchAllOptions": True,
            "inverseSelection": False
        },
        "cascadeParentIds": [],
        "scope": {
            "rootPath": ["ROOT_ID"],
            "excluded": []
        },
        "type": "NATIVE_FILTER",
        "description": "Filter by geographic region"
    }
]

json_metadata = {
    "native_filter_configuration": native_filters,
    "color_scheme": "supersetColors",
    "timed_refresh_immune_slices": [],
    "expanded_slices": {},
    "refresh_frequency": 0,
    "default_filters": "{}"
}

# Update Dashboard 1
d_payload = {
    "dashboard_title": "CRM Executive Dashboard",
    "slug": "crm-executive-dashboard",
    "published": True,
    "position_json": json.dumps(position_json),
    "json_metadata": json.dumps(json_metadata)
}

upd_dash = session.put("http://127.0.0.1:8088/api/v1/dashboard/1", json=d_payload)
print(f"Updated Dashboard 1 status: {upd_dash.status_code}")

# Associate all charts to Dashboard 1
all_cids = list(charts.values())
for cid in all_cids:
    session.put(f"http://127.0.0.1:8088/api/v1/chart/{cid}", json={"dashboards": [1]})
print(f"Associated all {len(all_cids)} charts to Dashboard 1")
