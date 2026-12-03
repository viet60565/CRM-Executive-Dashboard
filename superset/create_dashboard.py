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

# Get chart IDs
c_res = session.get("http://127.0.0.1:8088/api/v1/chart/?q=(page_size:100)")
charts = {c["slice_name"]: c["id"] for c in c_res.json().get("result", [])}
print("Charts mapping:", charts)

# Define position_json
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
            "ROW-kpi",
            "ROW-revenue",
            "ROW-region-source",
            "ROW-customer",
            "ROW-product"
        ],
        "parents": ["ROOT_ID"]
    },
    "ROW-kpi": {
        "type": "ROW",
        "id": "ROW-kpi",
        "children": ["CHART-aov", "CHART-repeat"],
        "parents": ["ROOT_ID", "GRID_ID"],
        "meta": {"background": "BACKGROUND_TRANSPARENT"}
    },
    "CHART-aov": {
        "type": "CHART",
        "id": "CHART-aov",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi"],
        "meta": {
            "chartId": charts["CRM - Average Order Value"],
            "sliceName": "CRM - Average Order Value",
            "width": 6,
            "height": 30
        }
    },
    "CHART-repeat": {
        "type": "CHART",
        "id": "CHART-repeat",
        "children": [],
        "parents": ["ROOT_ID", "GRID_ID", "ROW-kpi"],
        "meta": {
            "chartId": charts["CRM - Repeat Customer Rate"],
            "sliceName": "CRM - Repeat Customer Rate",
            "width": 6,
            "height": 30
        }
    },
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

# Define native filter configuration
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

# Check if dashboard already exists
d_res = session.get("http://127.0.0.1:8088/api/v1/dashboard/?q=(page_size:100)")
existing_dash = {d["slug"]: d["id"] for d in d_res.json().get("result", [])}

payload = {
    "dashboard_title": "CRM Executive Dashboard",
    "slug": "crm-executive-dashboard",
    "published": True,
    "position_json": json.dumps(position_json),
    "json_metadata": json.dumps(json_metadata)
}

if "crm-executive-dashboard" in existing_dash:
    dash_id = existing_dash["crm-executive-dashboard"]
    upd = session.put(f"http://127.0.0.1:8088/api/v1/dashboard/{dash_id}", json=payload)
    print(f"Updated dashboard {dash_id}: status = {upd.status_code}")
else:
    create_res = session.post("http://127.0.0.1:8088/api/v1/dashboard/", json=payload)
    print(f"Created dashboard: status = {create_res.status_code}")
    if create_res.status_code == 201:
        dash_id = create_res.json()["id"]
        print("Dashboard ID:", dash_id)
    else:
        print("Error:", create_res.text)

# Also associate charts to dashboard
all_chart_ids = list(charts.values())
for cid in all_chart_ids:
    session.put(f"http://127.0.0.1:8088/api/v1/chart/{cid}", json={"dashboards": [dash_id]})
print("Associated all 8 charts to dashboard ID:", dash_id)
