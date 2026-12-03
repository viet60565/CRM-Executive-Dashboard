from django.db import models
from django.utils import timezone
from wagtail.models import Page
from wagtail.admin.panels import FieldPanel, MultiFieldPanel, InlinePanel
from wagtail.snippets.models import register_snippet
from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel


class HomePage(Page):
    """Trang chủ Wagtail - chuyển hướng đến CRM Dashboard."""

    class Meta:
        verbose_name = "Trang chủ"

    def serve(self, request):
        from django.shortcuts import redirect
        return redirect("crm_dashboard")


# ─────────────────────────────────────────────
# CUSTOMER (Khách hàng)
# ─────────────────────────────────────────────

@register_snippet
class Customer(ClusterableModel):
    """Model khách hàng CRM."""

    STATUS_CHOICES = [
        ("lead", "Tiềm năng"),
        ("active", "Đang hoạt động"),
        ("vip", "VIP"),
        ("inactive", "Không hoạt động"),
    ]

    SOURCE_CHOICES = [
        ("website", "Website"),
        ("referral", "Giới thiệu"),
        ("social", "Mạng xã hội"),
        ("ads", "Quảng cáo"),
        ("other", "Khác"),
    ]

    # Thông tin cơ bản
    full_name = models.CharField("Họ tên", max_length=200)
    email = models.EmailField("Email", unique=True)
    phone = models.CharField("Điện thoại", max_length=20, blank=True)
    company = models.CharField("Công ty", max_length=200, blank=True)
    job_title = models.CharField("Chức vụ", max_length=100, blank=True)
    avatar_url = models.URLField("Ảnh đại diện (URL)", blank=True)

    # Phân loại
    status = models.CharField(
        "Trạng thái", max_length=20, choices=STATUS_CHOICES, default="lead"
    )
    source = models.CharField(
        "Nguồn", max_length=20, choices=SOURCE_CHOICES, default="website"
    )
    tags = models.CharField("Tags", max_length=300, blank=True, help_text="Phân cách bằng dấu phẩy")

    # Địa chỉ
    address = models.TextField("Địa chỉ", blank=True)
    city = models.CharField("Thành phố", max_length=100, blank=True)

    # Tài chính
    total_spent = models.DecimalField(
        "Tổng chi tiêu (VNĐ)", max_digits=15, decimal_places=0, default=0
    )

    # Ghi chú & AI
    notes = models.TextField("Ghi chú", blank=True)
    ai_summary = models.TextField("AI Tóm tắt", blank=True, editable=False)

    # Thời gian
    created_at = models.DateTimeField("Ngày tạo", default=timezone.now)
    updated_at = models.DateTimeField("Cập nhật", auto_now=True)
    last_contact = models.DateTimeField("Liên hệ gần nhất", null=True, blank=True)

    panels = [
        MultiFieldPanel([
            FieldPanel("full_name"),
            FieldPanel("email"),
            FieldPanel("phone"),
            FieldPanel("avatar_url"),
        ], heading="Thông tin liên hệ"),
        MultiFieldPanel([
            FieldPanel("company"),
            FieldPanel("job_title"),
            FieldPanel("address"),
            FieldPanel("city"),
        ], heading="Thông tin công ty"),
        MultiFieldPanel([
            FieldPanel("status"),
            FieldPanel("source"),
            FieldPanel("tags"),
        ], heading="Phân loại"),
        MultiFieldPanel([
            FieldPanel("total_spent"),
            FieldPanel("last_contact"),
        ], heading="Hoạt động"),
        FieldPanel("notes"),
    ]

    class Meta:
        verbose_name = "Khách hàng"
        verbose_name_plural = "Khách hàng"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    def get_status_color(self):
        colors = {
            "lead": "#f59e0b",
            "active": "#10b981",
            "vip": "#8b5cf6",
            "inactive": "#6b7280",
        }
        return colors.get(self.status, "#6b7280")

    def get_status_label(self):
        return dict(self.STATUS_CHOICES).get(self.status, self.status)

    def order_count(self):
        return self.orders.count()

    def recent_orders(self):
        return self.orders.order_by("-created_at")[:5]


# ─────────────────────────────────────────────
# PRODUCT (Sản phẩm cho CRM & Analytics)
# ─────────────────────────────────────────────

@register_snippet
class Product(models.Model):
    """Model sản phẩm/dịch vụ cho CRM & Analytics."""

    CATEGORY_CHOICES = [
        ("electronics", "Điện tử"),
        ("software", "Phần mềm"),
        ("service", "Dịch vụ"),
        ("accessory", "Phụ kiện"),
        ("other", "Khác"),
    ]

    name = models.CharField("Tên sản phẩm", max_length=200)
    category = models.CharField(
        "Danh mục", max_length=50, choices=CATEGORY_CHOICES, default="other"
    )
    price = models.DecimalField("Giá niêm yết (VNĐ)", max_digits=15, decimal_places=0, default=0)
    active = models.BooleanField("Đang kinh doanh", default=True)
    created_at = models.DateTimeField("Ngày tạo", default=timezone.now)

    panels = [
        FieldPanel("name"),
        FieldPanel("category"),
        FieldPanel("price"),
        FieldPanel("active"),
    ]

    class Meta:
        verbose_name = "Sản phẩm"
        verbose_name_plural = "Sản phẩm"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"


# ─────────────────────────────────────────────
# ORDER (Đơn hàng)
# ─────────────────────────────────────────────

@register_snippet
class Order(models.Model):
    """Model đơn hàng."""

    STATUS_CHOICES = [
        ("pending", "Chờ xử lý"),
        ("processing", "Đang xử lý"),
        ("shipped", "Đang giao"),
        ("completed", "Hoàn thành"),
        ("cancelled", "Đã hủy"),
        ("refunded", "Hoàn tiền"),
    ]

    PAYMENT_CHOICES = [
        ("cash", "Tiền mặt"),
        ("transfer", "Chuyển khoản"),
        ("card", "Thẻ tín dụng"),
        ("momo", "MoMo"),
        ("vnpay", "VNPay"),
    ]

    REGION_CHOICES = [
        ("Hanoi", "Hà Nội"),
        ("Hai Phong", "Hải Phòng"),
        ("Da Nang", "Đà Nẵng"),
        ("Ho Chi Minh", "TP. Hồ Chí Minh"),
        ("Can Tho", "Cần Thơ"),
        ("Other", "Khác"),
    ]

    # Liên kết khách hàng
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="Khách hàng",
    )

    # Thông tin đơn hàng
    order_code = models.CharField("Mã đơn", max_length=50, unique=True)
    product_name = models.CharField("Sản phẩm/Dịch vụ", max_length=300)
    description = models.TextField("Mô tả", blank=True)
    quantity = models.PositiveIntegerField("Số lượng", default=1)
    unit_price = models.DecimalField("Đơn giá (VNĐ)", max_digits=15, decimal_places=0)
    discount = models.DecimalField("Giảm giá (VNĐ)", max_digits=15, decimal_places=0, default=0)
    total_amount = models.DecimalField("Tổng tiền (VNĐ)", max_digits=15, decimal_places=0, default=0)

    # Khu vực phân tích
    region = models.CharField(
        "Khu vực", max_length=30, choices=REGION_CHOICES, default="Hanoi"
    )

    # Trạng thái & thanh toán
    status = models.CharField(
        "Trạng thái", max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    payment_method = models.CharField(
        "Phương thức TT", max_length=20, choices=PAYMENT_CHOICES, default="transfer"
    )
    is_paid = models.BooleanField("Đã thanh toán", default=False)

    # Ghi chú
    notes = models.TextField("Ghi chú", blank=True)

    # Thời gian
    created_at = models.DateTimeField("Ngày tạo", default=timezone.now)
    updated_at = models.DateTimeField("Cập nhật", auto_now=True)
    due_date = models.DateField("Ngày hạn", null=True, blank=True)

    panels = [
        FieldPanel("customer"),
        MultiFieldPanel([
            FieldPanel("order_code"),
            FieldPanel("product_name"),
            FieldPanel("description"),
            FieldPanel("quantity"),
            FieldPanel("unit_price"),
            FieldPanel("discount"),
            FieldPanel("total_amount"),
            FieldPanel("region"),
        ], heading="Chi tiết đơn hàng"),
        MultiFieldPanel([
            FieldPanel("status"),
            FieldPanel("payment_method"),
            FieldPanel("is_paid"),
            FieldPanel("due_date"),
        ], heading="Thanh toán & Trạng thái"),
        FieldPanel("notes"),
    ]

    class Meta:
        verbose_name = "Đơn hàng"
        verbose_name_plural = "Đơn hàng"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_code} - {self.customer.full_name}"

    def get_status_label(self):
        return dict(self.STATUS_CHOICES).get(self.status, self.status)

    def get_status_color(self):
        colors = {
            "pending": "#f59e0b",
            "processing": "#3b82f6",
            "shipped": "#06b6d4",
            "completed": "#10b981",
            "cancelled": "#ef4444",
            "refunded": "#8b5cf6",
        }
        return colors.get(self.status, "#6b7280")

    def save(self, *args, **kwargs):
        # Tự động sinh mã đơn hàng nếu chưa có
        if not self.order_code:
            import random, string
            prefix = "ORD"
            suffix = "".join(random.choices(string.digits, k=6))
            self.order_code = f"{prefix}{suffix}"

        # Tự động đồng bộ region theo customer.city nếu region chưa set
        if self.customer_id and hasattr(self.customer, 'city') and self.customer.city:
            city_map = {
                "Hà Nội": "Hanoi", "Hanoi": "Hanoi",
                "Hải Phòng": "Hai Phong", "Hai Phong": "Hai Phong",
                "Đà Nẵng": "Da Nang", "Da Nang": "Da Nang",
                "TP. Hồ Chí Minh": "Ho Chi Minh", "Hồ Chí Minh": "Ho Chi Minh",
                "TP Hồ Chí Minh": "Ho Chi Minh", "HCM": "Ho Chi Minh",
                "Cần Thơ": "Can Tho", "Can Tho": "Can Tho",
            }
            matched = city_map.get(self.customer.city.strip())
            if matched and self.region == "Hanoi" and self.customer.city.strip() not in ("Hà Nội", "Hanoi"):
                self.region = matched

        # Tính toán total_amount thực tế
        if self.unit_price is not None and self.quantity is not None:
            discount = self.discount or 0
            self.total_amount = (self.unit_price * self.quantity) - discount

        super().save(*args, **kwargs)
        # Cập nhật tổng chi tiêu của khách hàng
        self._update_customer_total()

    def _update_customer_total(self):
        from django.db.models import Sum
        total = self.customer.orders.filter(
            status="completed"
        ).aggregate(s=Sum("total_amount"))["s"] or 0
        Customer.objects.filter(pk=self.customer_id).update(total_spent=total)


# ─────────────────────────────────────────────
# ORDER ITEM (Chi tiết đơn hàng cho Analytics)
# ─────────────────────────────────────────────

class OrderItem(models.Model):
    """Chi tiết từng sản phẩm trong đơn hàng (cho Analytics & Superset)."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Đơn hàng",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="Sản phẩm",
    )
    product_name = models.CharField("Tên sản phẩm", max_length=200, blank=True)
    quantity = models.PositiveIntegerField("Số lượng", default=1)
    unit_price = models.DecimalField("Đơn giá (VNĐ)", max_digits=15, decimal_places=0, default=0)
    line_total = models.DecimalField("Thành tiền (VNĐ)", max_digits=15, decimal_places=0, default=0)

    class Meta:
        verbose_name = "Chi tiết đơn hàng"
        verbose_name_plural = "Chi tiết đơn hàng"

    def __str__(self):
        name = self.product.name if self.product else self.product_name or "Sản phẩm"
        return f"{name} x {self.quantity}"

    def save(self, *args, **kwargs):
        if not self.product_name and self.product:
            self.product_name = self.product.name
        if not self.unit_price and self.product:
            self.unit_price = self.product.price
        self.line_total = (self.unit_price or 0) * (self.quantity or 0)
        super().save(*args, **kwargs)


# ─────────────────────────────────────────────
# AI INSIGHT (Phân tích AI)
# ─────────────────────────────────────────────

class AIInsight(models.Model):
    """Lưu kết quả phân tích AI cho khách hàng."""

    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name="ai_insight",
        verbose_name="Khách hàng",
    )
    summary = models.TextField("Tóm tắt hành vi", blank=True)
    recommendations = models.TextField("Gợi ý hành động", blank=True)
    risk_score = models.IntegerField("Điểm rủi ro (0-100)", default=0)
    opportunity_score = models.IntegerField("Điểm cơ hội (0-100)", default=0)
    generated_at = models.DateTimeField("Thời gian tạo", auto_now=True)

    class Meta:
        verbose_name = "AI Phân tích"
        verbose_name_plural = "AI Phân tích"

    def __str__(self):
        return f"AI Insight: {self.customer.full_name}"
