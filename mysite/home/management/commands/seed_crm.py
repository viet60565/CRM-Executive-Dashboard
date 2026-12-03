import random
import string
from datetime import datetime, date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from faker import Faker

from home.models import Customer, Order, OrderItem, Product, AIInsight


class Command(BaseCommand):
    help = "Seed realistic CRM data with Faker for Analytics and Superset testing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--customers",
            type=int,
            default=300,
            help="Number of customers to create (default: 300)",
        )
        parser.add_argument(
            "--products",
            type=int,
            default=30,
            help="Number of products to create (default: 30)",
        )
        parser.add_argument(
            "--orders",
            type=int,
            default=1500,
            help="Number of orders to create (default: 1500)",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing CRM data before seeding",
        )

    def handle(self, *args, **options):
        num_customers = max(300, options["customers"])
        num_products = max(30, options["products"])
        num_orders = max(1500, options["orders"])
        clear_data = options["clear"]

        fake = Faker(["vi_VN", "en_US"])

        self.stdout.write(self.style.NOTICE("[INFO] Bat dau qua trinh tao du lieu mau CRM..."))

        if clear_data:
            self.stdout.write("[INFO] Dang don dep du lieu cu...")
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            AIInsight.objects.all().delete()
            Customer.objects.all().delete()
            Product.objects.all().delete()
            self.stdout.write(self.style.SUCCESS("[SUCCESS] Da xoa du lieu cu."))

        with transaction.atomic():
            # ─────────────────────────────────────────────
            # 1. TẠO SẢN PHẨM (PRODUCTS) >= 30
            # ─────────────────────────────────────────────
            products = self._seed_products(num_products)
            self.stdout.write(self.style.SUCCESS(f"[SUCCESS] Da tao {len(products)} san pham."))

            # ─────────────────────────────────────────────
            # 2. TẠO KHÁCH HÀNG (CUSTOMERS) >= 300
            # ─────────────────────────────────────────────
            customers = self._seed_customers(fake, num_customers)
            self.stdout.write(self.style.SUCCESS(f"[SUCCESS] Da tao {len(customers)} khach hang."))

            # ─────────────────────────────────────────────
            # 3. TẠO ĐƠN HÀNG (ORDERS) & ORDER ITEMS (>= 1500 orders, >= 3000 items)
            # ─────────────────────────────────────────────
            orders, total_items = self._seed_orders(customers, products, num_orders)
            self.stdout.write(
                self.style.SUCCESS(
                    f"[SUCCESS] Da tao {len(orders)} don hang va {total_items} chi tiet don hang (OrderItems)."
                )
            )

            # ─────────────────────────────────────────────
            # 4. ĐỒNG BỘ CHÍNH XÁC TOTAL_SPENT CỦA CUSTOMERS
            # ─────────────────────────────────────────────
            self._update_all_customer_spending()
            self.stdout.write(self.style.SUCCESS("[SUCCESS] Da dong bo chinh xac total_spent cho khach hang."))

        self.stdout.write(
            self.style.SUCCESS(
                f"\n[COMPLETE] HOAN THANH SEED DU LIEU CRM!\n"
                f"  - Khach hang : {Customer.objects.count()}\n"
                f"  - San pham   : {Product.objects.count()}\n"
                f"  - Don hang   : {Order.objects.count()}\n"
                f"  - OrderItems : {OrderItem.objects.count()}\n"
            )
        )

    def _seed_products(self, count):
        catalog = [
            ("Dell XPS 15 Laptop", "electronics", 35000000),
            ("MacBook Air M2", "electronics", 28000000),
            ("Màn hình Dell UltraSharp 27", "electronics", 12500000),
            ("Bàn phím cơ Keychron K8 Pro", "accessory", 2400000),
            ("Chuột Logitech MX Master 3S", "accessory", 2200000),
            ("Tai nghe Sony WH-1000XM5", "electronics", 7900000),
            ("Máy in HP LaserJet Pro", "electronics", 6500000),
            ("Router Wifi 6 Asus RT-AX58U", "electronics", 3200000),
            ("Webcam Logitech Brio 4K", "accessory", 4500000),
            ("Ổ cứng SSD Samsung 980 Pro 1TB", "accessory", 2800000),
            ("Phần mềm CRM Doanh Nghiệp (Năm)", "software", 18000000),
            ("Gói Bản Quyền Microsoft 365 Business", "software", 3600000),
            ("Phần Mềm Kế Toán MISA Enterprise", "software", 12000000),
            ("Dịch Vụ Cloud Server VPS 8 Core", "service", 8500000),
            ("Dịch Vụ Thiết Kế UI/UX Portal", "service", 15000000),
            ("Dịch Vụ Tư Vấn Chuyển Đổi Số", "service", 20000000),
            ("Gói Bảo Trì Hệ Thống IT 12 Tháng", "service", 16000000),
            ("Cáp Kết Nối Type-C to HDMI 4K", "accessory", 450000),
            ("Giá Đỡ Laptop Nhôm Công Thái Học", "accessory", 650000),
            ("Hub Chuyển Đổi Anker 8-in-1", "accessory", 1200000),
            ("Phần Mềm Quản Trị Nhân Sự HRM", "software", 14000000),
            ("Phần Mềm Tổng Đài Ảo VoIP Cloud", "software", 9500000),
            ("Dịch Vụ Tích Hợp API Payment Gateway", "service", 11000000),
            ("Dịch Vụ Đào Tạo An Ninh Mạng Doanh Nghiệp", "service", 17500000),
            ("Thiết Bị Lưu Trữ NAS Synology 4 Bay", "electronics", 14800000),
            ("Loa Hội Nghị Jabra Speak 710", "electronics", 5800000),
            ("Bảng Vẽ Điện Tử Wacom Intuos Pro", "accessory", 8200000),
            ("Khóa Bảo Mật YubiKey 5 NFC", "accessory", 1350000),
            ("Gói Chữ Ký Số Doanh Nghiệp 3 Năm", "software", 2500000),
            ("Bảo Hiểm Thiết Bị Điện Tử Toàn Diện", "other", 1800000),
            ("Văn Phòng Phẩm Trọn Gói Quý", "other", 3500000),
            ("Đồng Phục Doanh Nghiệp Cao Cấp", "other", 5200000),
            ("Gói Đồ Uống & Pantry Văn Phòng", "other", 4800000),
        ]

        products = []
        for i in range(count):
            if i < len(catalog):
                name, cat, price = catalog[i]
            else:
                name = f"Giải Pháp Công Nghệ Tùy Chỉnh #{i + 1}"
                cat = random.choice(["electronics", "software", "service", "accessory", "other"])
                price = random.randint(5, 180) * 100000

            p = Product.objects.create(
                name=name,
                category=cat,
                price=Decimal(price),
                active=True,
            )
            products.append(p)
        return products

    def _seed_customers(self, fake, count):
        sources = ["website", "referral", "social", "ads", "other"]
        source_weights = [0.35, 0.20, 0.20, 0.15, 0.10]

        cities = ["Hanoi", "Hai Phong", "Da Nang", "Ho Chi Minh", "Can Tho", "Other"]
        city_weights = [0.35, 0.10, 0.15, 0.30, 0.05, 0.05]

        statuses = ["lead", "active", "vip", "inactive"]
        status_weights = [0.25, 0.45, 0.15, 0.15]

        first_names = [
            "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ",
            "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý", "Đoàn", "Trịnh"
        ]
        middle_names = ["Văn", "Thị", "Minh", "Hồng", "Đức", "Thanh", "Quang", "Anh", "Hoàng", "Phương"]
        last_names = [
            "Tuấn", "Lan", "Khoa", "Thảo", "Đức", "Mai", "Long", "Hương", "Nam",
            "Trang", "Duy", "Linh", "Cường", "Hà", "Hải", "Phương", "Phúc", "Yến"
        ]

        companies = [
            "Tập đoàn Bách Khoa", "FPT Software", "VNG Corporation", "Viettel Solutions",
            "Techcom Technology", "VinAI Research", "KMS Technology", "Rikkeisoft",
            "Sun Asterisk VN", "Tiki Corporation", "VNPay Technology", "MoMo FinTech",
            "Sendo Ecommerce", "Base.vn Enterprise", "MISA Group", "Sapo Technology",
            "TopCV Vietnam", "KiotViet Solutions", "Giaohangtietkiem", "FastGo Logistics",
            "Đức Thành Construction", "Fashion House VN", "EduViet Academy", "GreenFood VN"
        ]

        job_titles = [
            "Giám đốc Điều hành (CEO)", "Giám đốc Công nghệ (CTO)", "Trưởng phòng Mua hàng",
            "Giám đốc Marketing", "Trưởng phòng CNTT", "Quản lý Dự án (PM)",
            "Chuyên viên Phân tích Nghiệp vụ", "Giám đốc Vận hành (COO)", "Kỹ sư Trưởng"
        ]

        start_date = date(2025, 10, 1)
        end_date = date(2026, 9, 30)
        days_span = (end_date - start_date).days

        used_emails = set(Customer.objects.values_list("email", flat=True))
        customers = []

        for i in range(count):
            fn = f"{random.choice(first_names)} {random.choice(middle_names)} {random.choice(last_names)}"
            raw_email_prefix = f"user_{i + 1}_{fake.user_name()}"
            email = f"{raw_email_prefix}@crmdemo.vn".lower()
            while email in used_emails:
                email = f"user_{i + 1}_{random.randint(1000, 9999)}@crmdemo.vn".lower()
            used_emails.add(email)

            status = random.choices(statuses, weights=status_weights)[0]
            source = random.choices(sources, weights=source_weights)[0]
            city = random.choices(cities, weights=city_weights)[0]

            random_days = random.randint(0, days_span)
            created_dt = datetime.combine(
                start_date + timedelta(days=random_days),
                datetime.min.time(),
            ) + timedelta(seconds=random.randint(0, 86399))
            created_tz = timezone.make_aware(created_dt)

            c = Customer(
                full_name=fn,
                email=email,
                phone=f"09{random.randint(10000000, 99999999)}",
                company=random.choice(companies),
                job_title=random.choice(job_titles),
                status=status,
                source=source,
                city=city,
                address=f"{random.randint(1, 299)} Đường số {random.randint(1, 20)}, {city}",
                tags=f"{status}, {source}, B2B",
                notes=f"Khách hàng {fn} từ nguồn {source}. Quản lý tài khoản doanh nghiệp.",
                created_at=created_tz,
                updated_at=created_tz,
                total_spent=Decimal(0),
            )
            customers.append(c)

        Customer.objects.bulk_create(customers)
        return list(Customer.objects.all())

    def _seed_orders(self, customers, products, count):
        order_statuses = ["pending", "processing", "shipped", "completed", "cancelled", "refunded"]
        status_weights = [0.10, 0.12, 0.13, 0.50, 0.10, 0.05]

        payment_methods = ["transfer", "card", "cash", "vnpay", "momo"]
        payment_weights = [0.45, 0.25, 0.10, 0.12, 0.08]

        # Định nghĩa 12 tháng từ 2025-10 đến 2026-09
        months = [
            (2025, 10, 31),
            (2025, 11, 30),
            (2025, 12, 31),
            (2026, 1, 31),
            (2026, 2, 28),
            (2026, 3, 31),
            (2026, 4, 30),
            (2026, 5, 31),
            (2026, 6, 30),
            (2026, 7, 31),
            (2026, 8, 31),
            (2026, 9, 30),
        ]

        # Phân chia đều số đơn hàng qua 12 tháng
        base_per_month = count // len(months)
        remainder = count % len(months)
        month_quotas = [base_per_month + (1 if m < remainder else 0) for m in range(len(months))]

        orders_to_create = []
        order_items_map = []  # tuple: (order_index, items_list)

        # Phân nhóm khách hàng để có người mua nhiều, người mua ít
        vip_customers = [c for c in customers if c.status == "vip"]
        active_customers = [c for c in customers if c.status == "active"]
        other_customers = [c for c in customers if c.status not in ("vip", "active")]

        customer_pool = (
            vip_customers * 6 +
            active_customers * 3 +
            other_customers * 1
        )
        if not customer_pool:
            customer_pool = customers

        used_codes = set(Order.objects.values_list("order_code", flat=True))
        order_seq = 1

        for m_idx, (year, month, max_day) in enumerate(months):
            month_count = month_quotas[m_idx]
            for _ in range(month_count):
                day = random.randint(1, max_day)
                order_dt = datetime(
                    year, month, day,
                    random.randint(8, 21),
                    random.randint(0, 59),
                    random.randint(0, 59)
                )
                order_tz = timezone.make_aware(order_dt)

                customer = random.choice(customer_pool)
                # Đảm bảo created_at của customer luôn <= order_tz mà không làm order_tz nhảy sang tháng sau
                if customer.created_at > order_tz:
                    customer.created_at = order_tz - timedelta(hours=random.randint(1, 24))
                    Customer.objects.filter(pk=customer.pk).update(created_at=customer.created_at)

                while True:
                    code = f"ORD{year}{month:02d}{order_seq:05d}"
                    order_seq += 1
                    if code not in used_codes:
                        used_codes.add(code)
                        break

                status = random.choices(order_statuses, weights=status_weights)[0]
                payment = random.choices(payment_methods, weights=payment_weights)[0]
                is_paid = True if status == "completed" else (random.random() < 0.4)

                # Chọn 1 đến 5 item
                num_items = random.choices([1, 2, 3, 4, 5], weights=[0.20, 0.35, 0.25, 0.12, 0.08])[0]
                chosen_products = random.sample(products, k=min(num_items, len(products)))

                items_data = []
                for p in chosen_products:
                    qty = random.randint(1, 4)
                    u_price = p.price
                    items_data.append({
                        "product": p,
                        "product_name": p.name,
                        "quantity": qty,
                        "unit_price": u_price,
                        "line_total": u_price * qty,
                    })

                # Sản phẩm đại diện chính của đơn hàng
                main_item = items_data[0]
                order_product_name = main_item["product_name"]
                order_qty = main_item["quantity"]
                order_unit_price = main_item["unit_price"]

                # Discount từ 0 đến tối đa 15% của (unit_price * quantity)
                max_discount = int(order_unit_price * order_qty * Decimal("0.15"))
                discount_raw = (random.randint(0, max(0, max_discount // 100000))) * 100000 if max_discount >= 100000 else 0
                order_discount = Decimal(discount_raw)

                # total_amount tuyệt đối tuân thủ: unit_price * quantity - discount
                order_total_amount = (order_unit_price * order_qty) - order_discount

                region = customer.city if customer.city in [r[0] for r in Order.REGION_CHOICES] else "Hanoi"

                order = Order(
                    customer=customer,
                    order_code=code,
                    product_name=order_product_name,
                    quantity=order_qty,
                    unit_price=order_unit_price,
                    discount=order_discount,
                    total_amount=order_total_amount,
                    region=region,
                    status=status,
                    payment_method=payment,
                    is_paid=is_paid,
                    created_at=order_tz,
                    updated_at=order_tz,
                    due_date=(order_tz + timedelta(days=7)).date(),
                )
                orders_to_create.append((order, items_data))

        # Lưu Orders vào Database
        saved_orders = []
        for order, items_data in orders_to_create:
            order.save()
            saved_orders.append((order, items_data))

        # Lưu OrderItems
        order_items_to_create = []
        for order, items_data in saved_orders:
            for item in items_data:
                order_items_to_create.append(
                    OrderItem(
                        order=order,
                        product=item["product"],
                        product_name=item["product_name"],
                        quantity=item["quantity"],
                        unit_price=item["unit_price"],
                        line_total=item["line_total"],
                    )
                )

        OrderItem.objects.bulk_create(order_items_to_create)
        return [o for o, _ in saved_orders], len(order_items_to_create)

    def _update_all_customer_spending(self):
        """Tính toán và lưu total_spent = SUM(Order.total_amount WHERE status='completed')"""
        for customer in Customer.objects.all():
            total = customer.orders.filter(
                status="completed"
            ).aggregate(s=Sum("total_amount"))["s"] or Decimal(0)
            Customer.objects.filter(pk=customer.pk).update(total_spent=total)
