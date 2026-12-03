import json
import logging
import random
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import F, Q, Sum, Count
from django.utils import timezone
from datetime import timedelta

from .models import Customer, Order, AIInsight


logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────

def dashboard(request):
    """Trang tổng quan CRM."""
    # Thống kê tổng quan
    total_customers = Customer.objects.count()
    active_customers = Customer.objects.filter(status="active").count()
    vip_customers = Customer.objects.filter(status="vip").count()
    total_orders = Order.objects.count()

    # Doanh thu
    total_revenue = Order.objects.filter(
        status="completed", is_paid=True
    ).aggregate(total=Sum(F("unit_price") * F("quantity") - F("discount")))["total"] or 0

    # Đơn hàng đang xử lý
    pending_orders = Order.objects.filter(status__in=["pending", "processing"]).count()

    # Khách hàng mới trong 30 ngày
    thirty_days_ago = timezone.now() - timedelta(days=30)
    new_customers_30d = Customer.objects.filter(created_at__gte=thirty_days_ago).count()

    # Đơn hàng gần đây
    recent_orders = Order.objects.select_related("customer").order_by("-created_at")[:8]

    # Khách hàng mới nhất
    recent_customers = Customer.objects.order_by("-created_at")[:5]

    # Phân bố trạng thái khách hàng
    status_distribution = {
        "lead": Customer.objects.filter(status="lead").count(),
        "active": Customer.objects.filter(status="active").count(),
        "vip": Customer.objects.filter(status="vip").count(),
        "inactive": Customer.objects.filter(status="inactive").count(),
    }

    # Top khách hàng theo chi tiêu
    top_customers = Customer.objects.order_by("-total_spent")[:5]

    context = {
        "total_customers": total_customers,
        "active_customers": active_customers,
        "vip_customers": vip_customers,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "pending_orders": pending_orders,
        "new_customers_30d": new_customers_30d,
        "recent_orders": recent_orders,
        "recent_customers": recent_customers,
        "status_distribution": json.dumps(status_distribution),
        "top_customers": top_customers,
        "page_title": "Dashboard CRM",
    }
    return render(request, "home/dashboard.html", context)


def superset_analytics(request):
    """Trang nhúng Apache Superset Executive Dashboard."""
    context = {
        "page_title": "Phân tích Kinh doanh (Superset BI)",
        "superset_url": "http://localhost:8088/superset/dashboard/crm-executive-dashboard/?standalone=true",
        "superset_full_url": "http://localhost:8088/superset/dashboard/crm-executive-dashboard/",
    }
    return render(request, "home/superset_analytics.html", context)


# ─────────────────────────────────────────────
# CUSTOMER - CRUD & TÌM KIẾM
# ─────────────────────────────────────────────

def customer_list(request):
    """Danh sách khách hàng với tìm kiếm & lọc."""
    queryset = Customer.objects.prefetch_related("orders").all()

    # Tìm kiếm
    search_query = request.GET.get("q", "").strip()
    if search_query:
        queryset = queryset.filter(
            Q(full_name__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(phone__icontains=search_query)
            | Q(company__icontains=search_query)
        )

    # Lọc theo trạng thái
    status_filter = request.GET.get("status", "")
    if status_filter:
        queryset = queryset.filter(status=status_filter)

    # Lọc theo nguồn
    source_filter = request.GET.get("source", "")
    if source_filter:
        queryset = queryset.filter(source=source_filter)

    # Sắp xếp
    sort_by = request.GET.get("sort", "-created_at")
    valid_sorts = ["full_name", "-full_name", "created_at", "-created_at", "total_spent", "-total_spent"]
    if sort_by in valid_sorts:
        queryset = queryset.order_by(sort_by)

    context = {
        "customers": queryset,
        "search_query": search_query,
        "status_filter": status_filter,
        "source_filter": source_filter,
        "sort_by": sort_by,
        "total_count": queryset.count(),
        "status_choices": Customer.STATUS_CHOICES,
        "source_choices": Customer.SOURCE_CHOICES,
        "page_title": "Danh sách Khách hàng",
    }
    return render(request, "home/customer_list.html", context)


def customer_detail(request, pk):
    """Chi tiết khách hàng."""
    customer = get_object_or_404(Customer, pk=pk)
    orders = customer.orders.order_by("-created_at")
    ai_insight = getattr(customer, "ai_insight", None)

    context = {
        "customer": customer,
        "orders": orders,
        "ai_insight": ai_insight,
        "page_title": f"Chi tiết: {customer.full_name}",
    }
    return render(request, "home/customer_detail.html", context)


def customer_create(request):
    """Thêm khách hàng mới."""
    if request.method == "POST":
        try:
            customer = Customer(
                full_name=request.POST.get("full_name", "").strip(),
                email=request.POST.get("email", "").strip(),
                phone=request.POST.get("phone", "").strip(),
                company=request.POST.get("company", "").strip(),
                job_title=request.POST.get("job_title", "").strip(),
                status=request.POST.get("status", "lead"),
                source=request.POST.get("source", "website"),
                tags=request.POST.get("tags", "").strip(),
                address=request.POST.get("address", "").strip(),
                city=request.POST.get("city", "").strip(),
                notes=request.POST.get("notes", "").strip(),
            )
            customer.full_clean()
            customer.save()
            messages.success(request, f"✅ Đã thêm khách hàng {customer.full_name} thành công!")
            return redirect("customer_detail", pk=customer.pk)
        except Exception:
            logger.exception("Không thể tạo khách hàng")
            messages.error(request, "❌ Dữ liệu khách hàng không hợp lệ. Vui lòng kiểm tra lại.")

    context = {
        "status_choices": Customer.STATUS_CHOICES,
        "source_choices": Customer.SOURCE_CHOICES,
        "action": "Thêm mới",
        "page_title": "Thêm Khách hàng",
    }
    return render(request, "home/customer_form.html", context)


def customer_edit(request, pk):
    """Sửa thông tin khách hàng."""
    customer = get_object_or_404(Customer, pk=pk)

    if request.method == "POST":
        try:
            customer.full_name = request.POST.get("full_name", "").strip()
            customer.email = request.POST.get("email", "").strip()
            customer.phone = request.POST.get("phone", "").strip()
            customer.company = request.POST.get("company", "").strip()
            customer.job_title = request.POST.get("job_title", "").strip()
            customer.status = request.POST.get("status", "lead")
            customer.source = request.POST.get("source", "website")
            customer.tags = request.POST.get("tags", "").strip()
            customer.address = request.POST.get("address", "").strip()
            customer.city = request.POST.get("city", "").strip()
            customer.notes = request.POST.get("notes", "").strip()
            customer.full_clean()
            customer.save()
            messages.success(request, f"✅ Đã cập nhật thông tin {customer.full_name}!")
            return redirect("customer_detail", pk=customer.pk)
        except Exception:
            logger.exception("Không thể cập nhật khách hàng", extra={"customer_id": customer.pk})
            messages.error(request, "❌ Dữ liệu khách hàng không hợp lệ. Vui lòng kiểm tra lại.")

    context = {
        "customer": customer,
        "status_choices": Customer.STATUS_CHOICES,
        "source_choices": Customer.SOURCE_CHOICES,
        "action": "Cập nhật",
        "page_title": f"Sửa: {customer.full_name}",
    }
    return render(request, "home/customer_form.html", context)


@require_http_methods(["POST"])
def customer_delete(request, pk):
    """Xóa khách hàng."""
    customer = get_object_or_404(Customer, pk=pk)
    name = customer.full_name
    customer.delete()
    messages.success(request, f"🗑️ Đã xóa khách hàng {name}!")
    return redirect("customer_list")


# ─────────────────────────────────────────────
# ORDER - CRUD
# ─────────────────────────────────────────────

def order_list(request):
    """Danh sách đơn hàng."""
    queryset = Order.objects.select_related("customer").all()

    # Tìm kiếm
    search_query = request.GET.get("q", "").strip()
    if search_query:
        queryset = queryset.filter(
            Q(order_code__icontains=search_query)
            | Q(product_name__icontains=search_query)
            | Q(customer__full_name__icontains=search_query)
        )

    # Lọc trạng thái
    status_filter = request.GET.get("status", "")
    if status_filter:
        queryset = queryset.filter(status=status_filter)

    context = {
        "orders": queryset.order_by("-created_at"),
        "search_query": search_query,
        "status_filter": status_filter,
        "status_choices": Order.STATUS_CHOICES,
        "total_count": queryset.count(),
        "page_title": "Danh sách Đơn hàng",
    }
    return render(request, "home/order_list.html", context)


def order_create(request, customer_pk=None):
    """Tạo đơn hàng mới."""
    customer = get_object_or_404(Customer, pk=customer_pk) if customer_pk else None

    if request.method == "POST":
        try:
            cust_pk = request.POST.get("customer_id") or customer_pk
            cust = get_object_or_404(Customer, pk=cust_pk)
            order = Order(
                customer=cust,
                product_name=request.POST.get("product_name", "").strip(),
                description=request.POST.get("description", "").strip(),
                quantity=int(request.POST.get("quantity", 1)),
                unit_price=int(request.POST.get("unit_price", 0)),
                discount=int(request.POST.get("discount", 0)),
                status=request.POST.get("status", "pending"),
                payment_method=request.POST.get("payment_method", "transfer"),
                is_paid=request.POST.get("is_paid") == "on",
                notes=request.POST.get("notes", "").strip(),
            )
            due_date = request.POST.get("due_date")
            if due_date:
                order.due_date = due_date
            if order.quantity <= 0 or order.unit_price < 0 or order.discount < 0:
                raise ValueError("Số lượng và giá trị đơn hàng không hợp lệ.")
            if order.discount > order.unit_price * order.quantity:
                raise ValueError("Giảm giá không được lớn hơn tổng tiền đơn hàng.")
            order.full_clean(exclude=["order_code"])
            order.save()
            messages.success(request, f"✅ Đã tạo đơn hàng {order.order_code}!")
            return redirect("customer_detail", pk=cust.pk)
        except Exception:
            logger.exception("Không thể tạo đơn hàng")
            messages.error(request, "❌ Dữ liệu đơn hàng không hợp lệ. Vui lòng kiểm tra lại.")

    customers = Customer.objects.all().order_by("full_name")
    context = {
        "customer": customer,
        "customers": customers,
        "status_choices": Order.STATUS_CHOICES,
        "payment_choices": Order.PAYMENT_CHOICES,
        "action": "Tạo đơn hàng",
        "page_title": "Tạo Đơn hàng mới",
    }
    return render(request, "home/order_form.html", context)


def order_edit(request, pk):
    """Sửa đơn hàng."""
    order = get_object_or_404(Order, pk=pk)

    if request.method == "POST":
        try:
            order.product_name = request.POST.get("product_name", "").strip()
            order.description = request.POST.get("description", "").strip()
            order.quantity = int(request.POST.get("quantity", 1))
            order.unit_price = int(request.POST.get("unit_price", 0))
            order.discount = int(request.POST.get("discount", 0))
            order.status = request.POST.get("status", "pending")
            order.payment_method = request.POST.get("payment_method", "transfer")
            order.is_paid = request.POST.get("is_paid") == "on"
            order.notes = request.POST.get("notes", "").strip()
            due_date = request.POST.get("due_date")
            order.due_date = due_date if due_date else None
            if order.quantity <= 0 or order.unit_price < 0 or order.discount < 0:
                raise ValueError("Số lượng và giá trị đơn hàng không hợp lệ.")
            if order.discount > order.unit_price * order.quantity:
                raise ValueError("Giảm giá không được lớn hơn tổng tiền đơn hàng.")
            order.full_clean()
            order.save()
            messages.success(request, f"✅ Đã cập nhật đơn hàng {order.order_code}!")
            return redirect("customer_detail", pk=order.customer.pk)
        except Exception:
            logger.exception("Không thể cập nhật đơn hàng", extra={"order_id": order.pk})
            messages.error(request, "❌ Dữ liệu đơn hàng không hợp lệ. Vui lòng kiểm tra lại.")

    context = {
        "order": order,
        "status_choices": Order.STATUS_CHOICES,
        "payment_choices": Order.PAYMENT_CHOICES,
        "action": "Cập nhật",
        "page_title": f"Sửa đơn hàng: {order.order_code}",
    }
    return render(request, "home/order_form.html", context)


@require_http_methods(["POST"])
def order_delete(request, pk):
    """Xóa đơn hàng."""
    order = get_object_or_404(Order, pk=pk)
    customer_pk = order.customer.pk
    code = order.order_code
    order.delete()
    messages.success(request, f"🗑️ Đã xóa đơn hàng {code}!")
    return redirect("customer_detail", pk=customer_pk)


# ─────────────────────────────────────────────
# AI - PHÂN TÍCH KHÁCH HÀNG
# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# AI - PHÂN TÍCH KHÁCH HÀNG & FALLBACK ENGINE
# ─────────────────────────────────────────────

def _generate_heuristic_insight(customer, orders, customer_data):
    """
    Bộ phân tích dự phòng thông minh (Heuristic CRM Engine).
    Đảm bảo luôn phản hồi siêu nhanh (<0.1s) khi dịch vụ AI bên ngoài bị nghẽn mạng hoặc quá tải.
    """
    total_spent = float(customer.total_spent or 0)
    order_count = len(orders)
    status = customer.status
    source = customer.source
    company = customer.company or "Cá nhân"
    tags = customer.tags or ""

    # 1. Tính toán điểm cơ hội (Opportunity) & rủi ro (Risk)
    opp = 50
    risk = 25

    if status == "vip":
        opp += 35
        risk -= 15
    elif status == "active":
        opp += 20
        risk -= 5
    elif status == "lead":
        opp += 15
        risk += 20
    elif status == "inactive":
        opp -= 25
        risk += 45

    if total_spent >= 100_000_000:
        opp += 20
        risk -= 10
    elif total_spent >= 30_000_000:
        opp += 15
        risk -= 5
    elif total_spent == 0 and status != "lead":
        risk += 20

    if order_count >= 5:
        opp += 15
        risk -= 10
    elif order_count >= 2:
        opp += 10

    opp = max(10, min(98, opp))
    risk = max(5, min(95, risk))

    # 2. Xây dựng bản tóm tắt phân tích hành vi
    status_display = dict(Customer.STATUS_CHOICES).get(status, status)
    source_display = dict(Customer.SOURCE_CHOICES).get(source, source)

    spent_str = f"{total_spent:,.0f} đ" if total_spent > 0 else "Chưa phát sinh chi tiêu"
    summary_parts = [
        f"Khách hàng thuộc phân nhóm '{status_display}', đơn vị công tác: {company}.",
        f"Kênh tiếp cận chính qua '{source_display}', đã thực hiện {order_count} giao dịch với tổng doanh số {spent_str}."
    ]

    if status == "vip":
        summary_parts.append("Hành vi mua hàng đều đặn, độ trung thành thương hiệu cao, mang lại giá trị vòng đời lớn cho doanh nghiệp.")
    elif status == "lead":
        summary_parts.append("Khách hàng đang trong giai đoạn tìm hiểu, mức độ quan tâm cao nhưng cần thúc đẩy chốt đơn bằng đề xuất phù hợp.")
    elif status == "inactive":
        summary_parts.append("Có dấu hiệu suy giảm tương tác gần đây, nguy cơ chuyển sang đối thủ cạnh tranh nếu không có can thiệp kịp thời.")
    else:
        summary_parts.append("Tương tác ổn định, có nhiều tiềm năng upsell và cross-sell thêm các dòng sản phẩm/dịch vụ giá trị gia tăng.")

    summary = " ".join(summary_parts)

    # 3. Gợi ý hành động thực thi
    recs = []
    if status == "vip":
        recs.append("Phân công nhân sự Account Manager chuyên trách, gửi quà tri ân và chính sách chiết khấu đặc quyền VIP.")
        recs.append("Giới thiệu sớm các gói tính năng mới hoặc sản phẩm cao cấp (exclusive preview).")
        recs.append("Khảo sát mức độ hài lòng định kỳ quý để tối ưu chất lượng trải nghiệm dịch vụ.")
    elif status == "lead":
        recs.append("Đặt lịch gọi điện follow-up trong 24h, giải đáp các thắc mắc về báo giá và chính sách triển khai.")
        recs.append("Gửi tài liệu giới thiệu giải pháp (case study doanh nghiệp tương tự) và bản dùng thử/bản demo.")
        recs.append("Đề xuất gói khuyến mãi khởi điểm (welcome package) để thúc đẩy tạo đơn hàng đầu tiên.")
    elif status == "inactive":
        recs.append("Gửi email re-engagement kèm mã ưu đãi kích hoạt lại tài khoản đặc biệt trong 7 ngày.")
        recs.append("Liên hệ thăm dò ý kiến để tìm hiểu nguyên nhân ngừng giao dịch (giá cả, chất lượng hay dịch vụ hỗ trợ).")
        recs.append("Điều chỉnh phân loại khách hàng sang diện chăm sóc đặc biệt để có kịch bản kích hoạt riêng.")
    else:
        recs.append("Tư vấn mở rộng gói sản phẩm/dịch vụ bổ trợ (Cross-sell) dựa trên lịch sử mua sắm.")
        recs.append("Thiết lập chu kỳ chăm sóc tự động qua Email/Zalo vào các cột mốc quan trọng.")
        recs.append("Mời tham gia chương trình khách hàng thân thiết để tích lũy điểm thưởng.")

    return {
        "opportunity_score": opp,
        "risk_score": risk,
        "summary": summary,
        "recommendations": recs[:3],
    }


@require_http_methods(["POST"])
def ai_analyze_customer(request, pk):
    """
    Phân tích dữ liệu khách hàng CRM.
    Thử gọi Gemini với timeout ngắn (5s), tự động fallback sang bộ phân tích Heuristic CRM nếu API nghẽn mạng/503.
    """
    customer = get_object_or_404(Customer, pk=pk)
    orders = list(customer.orders.values(
        "product_name", "status", "quantity", "unit_price", "discount", "created_at"
    ))
    customer_data = {
        "company": customer.company,
        "job_title": customer.job_title,
        "status": customer.status,
        "source": customer.source,
        "tags": customer.tags,
        "city": customer.city,
        "total_spent": str(customer.total_spent),
        "notes": customer.notes,
        "orders": [
            {
                **order,
                "unit_price": str(order["unit_price"]),
                "discount": str(order["discount"]),
                "created_at": order["created_at"].isoformat() if hasattr(order["created_at"], "isoformat") else str(order["created_at"]),
            }
            for order in orders
        ],
    }

    result = None
    api_key = getattr(settings, "GEMINI_API_KEY", "")

    # Thử gọi Gemini AI nếu có cấu hình API Key
    if api_key:
        prompt = f"""
        Bạn là hệ thống hỗ trợ phân tích CRM.
        Dựa CHỈ trên dữ liệu khách hàng được cung cấp:
        {json.dumps(customer_data, ensure_ascii=False)}

        Hãy:
        1. Đánh giá cơ hội khách hàng từ 0-100.
        2. Đánh giá rủi ro khách hàng từ 0-100.
        3. Viết tóm tắt ngắn bằng tiếng Việt dựa trên dữ liệu.
        4. Đưa ra tối đa 3 hành động chăm sóc khách hàng cụ thể.

        Không tự tạo thêm dữ liệu khách hàng.
        Chỉ trả về JSON hợp lệ, không thêm Markdown hoặc nội dung giải thích bên ngoài:
        {{
            "opportunity_score": 0,
            "risk_score": 0,
            "summary": "",
            "recommendations": []
        }}""".strip()

        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode("utf-8")

        model_name = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
        api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"

        try:
            api_request = Request(
                api_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            # Giới hạn timeout 5s để không làm treo giao diện người dùng
            with urlopen(api_request, timeout=5) as response:
                response_data = json.loads(response.read().decode("utf-8"))
                response_text = response_data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(response_text)
                if parsed.get("summary") and parsed.get("recommendations"):
                    result = {
                        "opportunity_score": max(0, min(100, int(parsed.get("opportunity_score", 0)))),
                        "risk_score": max(0, min(100, int(parsed.get("risk_score", 0)))),
                        "summary": str(parsed.get("summary", "")).strip(),
                        "recommendations": parsed.get("recommendations", []) if isinstance(parsed.get("recommendations"), list) else [parsed.get("recommendations")],
                    }
        except Exception as e:
            logger.warning("Gemini AI API không khả dụng (%s), chuyển sang phân tích Heuristic", e)

    # Nếu Gemini không trả về kết quả (lỗi 503, timeout, hoặc không có API key) -> Sử dụng bộ phân tích Heuristic CRM
    if not result:
        result = _generate_heuristic_insight(customer, orders, customer_data)

    opportunity = result["opportunity_score"]
    risk = result["risk_score"]
    summary = result["summary"]
    recommendations = result["recommendations"]

    # Lưu kết quả insight vào database
    insight, _ = AIInsight.objects.update_or_create(
        customer=customer,
        defaults={
            "summary": summary,
            "recommendations": "\n".join(f"• {rec}" for rec in recommendations),
            "risk_score": risk,
            "opportunity_score": opportunity,
        },
    )

    return JsonResponse({
        "success": True,
        "summary": insight.summary,
        "recommendations": insight.recommendations,
        "risk_score": insight.risk_score,
        "opportunity_score": insight.opportunity_score,
    })


# ─────────────────────────────────────────────
# API - QUICK SEARCH (JSON)
# ─────────────────────────────────────────────

def api_search_customers(request):
    """API tìm kiếm khách hàng nhanh cho autocomplete."""
    q = request.GET.get("q", "").strip()
    if len(q) < 2:
        return JsonResponse({"results": []})

    customers = Customer.objects.filter(
        Q(full_name__icontains=q) | Q(email__icontains=q)
    )[:10]

    results = [
        {
            "id": c.pk,
            "name": c.full_name,
            "email": c.email,
            "status": c.status,
            "url": f"/crm/customers/{c.pk}/",
        }
        for c in customers
    ]
    return JsonResponse({"results": results})
