"""Script tạo dữ liệu demo cho CRM."""
import os, sys, io, django

# Fix encoding for Windows console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mysite.settings.dev")
django.setup()

from django.utils import timezone
from datetime import timedelta, date
import random

from home.models import Customer, Order, AIInsight

print("🚀 Đang tạo dữ liệu demo...")

# Xóa dữ liệu cũ
Order.objects.all().delete()
AIInsight.objects.all().delete()
Customer.objects.all().delete()

customers_data = [
    {"full_name": "Nguyễn Thị Lan", "email": "lan.nguyen@techcorp.vn", "phone": "0901234567",
     "company": "TechCorp Vietnam", "job_title": "Giám đốc Marketing", "status": "vip",
     "source": "referral", "city": "Hà Nội", "tags": "vip, enterprise, long-term",
     "notes": "Khách hàng thân thiết 3 năm, ưu tiên cao."},

    {"full_name": "Trần Minh Khoa", "email": "khoa.tran@startup.io", "phone": "0912345678",
     "company": "StartupHub", "job_title": "CTO", "status": "active",
     "source": "website", "city": "TP. Hồ Chí Minh", "tags": "tech, startup",
     "notes": "Quan tâm đến giải pháp SaaS."},

    {"full_name": "Lê Phương Thảo", "email": "thao.le@fashion.com", "phone": "0923456789",
     "company": "Fashion House VN", "job_title": "Trưởng phòng Mua hàng", "status": "active",
     "source": "ads", "city": "Đà Nẵng", "tags": "retail, fashion",
     "notes": "Đặt hàng đều đặn hàng tháng."},

    {"full_name": "Phạm Văn Đức", "email": "duc.pham@construction.vn", "phone": "0934567890",
     "company": "Đức Thành Construction", "job_title": "Giám đốc", "status": "lead",
     "source": "social", "city": "Hà Nội", "tags": "construction, b2b",
     "notes": "Liên hệ qua Facebook, cần follow-up."},

    {"full_name": "Hoàng Thị Mai", "email": "mai.hoang@edu.vn", "phone": "0945678901",
     "company": "EduViet Academy", "job_title": "Quản lý đào tạo", "status": "active",
     "source": "referral", "city": "Cần Thơ", "tags": "education, training",
     "notes": "Quan tâm đến gói doanh nghiệp."},

    {"full_name": "Vũ Thanh Long", "email": "long.vu@logistics.vn", "phone": "0956789012",
     "company": "FastShip Logistics", "job_title": "Trưởng phòng Vận hành", "status": "vip",
     "source": "website", "city": "TP. Hồ Chí Minh", "tags": "logistics, vip, bulk",
     "notes": "Đơn hàng khối lượng lớn, cần ưu đãi đặc biệt."},

    {"full_name": "Đỗ Thị Hương", "email": "huong.do@food.vn", "phone": "0967890123",
     "company": "GreenFood Vietnam", "job_title": "CEO", "status": "active",
     "source": "ads", "city": "Hà Nội", "tags": "food, organic",
     "notes": "Đối tác chiến lược mảng thực phẩm sạch."},

    {"full_name": "Bùi Văn Hùng", "email": "hung.bui@freelance.vn", "phone": "0978901234",
     "company": "", "job_title": "Freelancer", "status": "inactive",
     "source": "website", "city": "Đà Lạt", "tags": "freelance",
     "notes": "Không phản hồi 3 tháng qua."},

    {"full_name": "Ngô Thị Bích", "email": "bich.ngo@healthcare.vn", "phone": "0989012345",
     "company": "HealthCare Plus", "job_title": "Giám đốc Y tế", "status": "lead",
     "source": "referral", "city": "TP. Hồ Chí Minh", "tags": "healthcare, medical",
     "notes": "Tiềm năng cao, đang thảo luận hợp đồng."},

    {"full_name": "Đinh Công Sơn", "email": "son.dinh@realestate.vn", "phone": "0990123456",
     "company": "Sun Real Estate", "job_title": "Phó Giám đốc", "status": "active",
     "source": "social", "city": "Hà Nội", "tags": "realestate, premium",
     "notes": "Mua sắm cao cấp, cần dịch vụ VIP."},
]

created_customers = []
for i, data in enumerate(customers_data):
    c = Customer(**data)
    c.created_at = timezone.now() - timedelta(days=random.randint(5, 180))
    c.save()
    created_customers.append(c)
    print(f"  ✅ Tạo khách hàng: {c.full_name}")

# Tạo đơn hàng
products = [
    ("Gói phần mềm CRM Premium", 5_000_000),
    ("Dịch vụ tư vấn kinh doanh", 3_500_000),
    ("Gói hỗ trợ kỹ thuật 1 năm", 12_000_000),
    ("Module báo cáo nâng cao", 2_800_000),
    ("Đào tạo nhân viên (5 người)", 8_000_000),
    ("Tích hợp API hệ thống", 15_000_000),
    ("Gói thiết kế website", 6_500_000),
    ("Bảo trì hệ thống 6 tháng", 4_200_000),
    ("Giải pháp cloud hosting", 9_800_000),
    ("Ứng dụng mobile app", 25_000_000),
]

order_statuses = ["pending", "processing", "completed", "completed", "completed", "shipped", "cancelled"]
payment_methods = ["transfer", "transfer", "card", "momo", "vnpay", "cash"]

order_count = 0
for c in created_customers:
    num_orders = random.randint(0, 5)
    for _ in range(num_orders):
        product, price = random.choice(products)
        qty = random.randint(1, 3)
        discount = random.choice([0, 0, 0, 200_000, 500_000, 1_000_000])
        status = random.choice(order_statuses)
        is_paid = status in ["completed", "shipped"]
        order = Order(
            customer=c,
            product_name=product,
            quantity=qty,
            unit_price=price,
            discount=discount,
            status=status,
            payment_method=random.choice(payment_methods),
            is_paid=is_paid,
            notes="Đơn hàng tự động tạo cho demo.",
        )
        order.created_at = timezone.now() - timedelta(days=random.randint(1, 90))
        order.save()
        order_count += 1

print(f"\n✅ Đã tạo {len(created_customers)} khách hàng, {order_count} đơn hàng!")
print("🎉 Dữ liệu demo sẵn sàng!")
