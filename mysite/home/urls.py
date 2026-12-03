from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path("", views.dashboard, name="crm_dashboard"),
    path("analytics/", views.superset_analytics, name="crm_analytics"),

    # Khách hàng
    path("customers/", views.customer_list, name="customer_list"),
    path("customers/create/", views.customer_create, name="customer_create"),
    path("customers/<int:pk>/", views.customer_detail, name="customer_detail"),
    path("customers/<int:pk>/edit/", views.customer_edit, name="customer_edit"),
    path("customers/<int:pk>/delete/", views.customer_delete, name="customer_delete"),
    path("customers/<int:pk>/ai-analyze/", views.ai_analyze_customer, name="ai_analyze_customer"),

    # Đơn hàng
    path("orders/", views.order_list, name="order_list"),
    path("orders/create/", views.order_create, name="order_create"),
    path("orders/create/<int:customer_pk>/", views.order_create, name="order_create_for_customer"),
    path("orders/<int:pk>/edit/", views.order_edit, name="order_edit"),
    path("orders/<int:pk>/delete/", views.order_delete, name="order_delete"),

    # API
    path("api/search/", views.api_search_customers, name="api_search_customers"),
]
