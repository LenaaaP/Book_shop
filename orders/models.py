import uuid

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db import models


class Status(models.TextChoices):
    NEW = "new", "Нове"
    CONFIRMED = "confirmed", "Підтверджено"
    PROCESSING = "processing", "В обробці"
    SHIPPED = "shipped", "Відправлено"
    DELIVERED = "delivered", "Доставлено"
    CANCELLED = "cancelled", "Скасовано"


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Очікує оплати"
    PAID = "paid", "Оплачено"
    FAILED = "failed", "Помилка оплати"
    REFUNDED = "refunded", "Повернення коштів"
    PARTIALLY_REFUNDED = "partially_refunded", "Часткове повернення"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Готівка"
    CARD = "card", "Банківська картка"
    BANK_TRANSFER = "bank_transfer", "Банківський переказ"
    CASH_ON_DELIVERY = "cash_on_delivery", "Післяплата"


class DeliveryMethod(models.TextChoices):
    NOVA_POSHTA = "nova_poshta", "Нова пошта"
    UKRPOSHTA = "ukrposhta", "Укрпошта"
    COURIER = "courier", "Кур'єрська доставка"
    PICKUP = "pickup", "Самовивіз"


class Order(models.Model):
    order_number = models.UUIDField(
        verbose_name="Номер замовлення", default=uuid.uuid4,
        unique=True, editable=False,
    )
    user = models.ForeignKey(
        get_user_model(), on_delete=models.SET_NULL,
        null=True, blank=True, related_name="orders",
        verbose_name="Користувач",
    )
    customer_name = models.CharField(
        verbose_name="Ім'я покупця", max_length=150, blank=True,
    )
    customer_phone = models.CharField(
        verbose_name="Номер телефону", max_length=30, blank=True,
    )
    customer_email = models.EmailField(
        verbose_name="Email покупця", blank=True,
    )
    status = models.CharField(
        verbose_name="Статус замовлення", max_length=20,
        choices=Status.choices, default=Status.NEW,
    )
    total_quantity = models.PositiveIntegerField(
        verbose_name="Загальна кількість книг", default=0,
    )
    total_amount = models.DecimalField(
        verbose_name="Загальна сума", max_digits=12,
        decimal_places=2, default=0,
    )
    comment = models.TextField(
        verbose_name="Коментар до замовлення", blank=True,
    )
    delivery_address = models.CharField(
        verbose_name="Адреса доставки", max_length=500, blank=True,
    )
    created_at = models.DateTimeField(
        verbose_name="Дата створення", auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        verbose_name="Дата редагування", auto_now=True,
    )
    payment_status = models.CharField(
        verbose_name="Статус оплати", max_length=20,
        choices=PaymentStatus.choices, default=PaymentStatus.PENDING,
    )
    payment_method = models.CharField(
        verbose_name="Спосіб оплати", max_length=20,
        choices=PaymentMethod.choices, blank=True,
    )
    delivery_method = models.CharField(
        verbose_name="Спосіб доставки", max_length=20,
        choices=DeliveryMethod.choices, blank=True,
    )
    tracking_number = models.CharField(
        verbose_name="Номер відстеження", max_length=100, blank=True,
    )

    class Meta:
        verbose_name = "Замовлення"
        verbose_name_plural = "Замовлення"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Замовлення {self.order_number}"

    def recalculate_totals(self):
        items = list(self.items.all())
        self.total_quantity = sum(item.quantity for item in items)
        self.total_amount = sum(
            (item.quantity * item.unit_price for item in items
             ), Decimal("0.00"),
        )
        self.save(
            update_fields=["total_quantity", "total_amount", "updated_at", ]
        )


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items",
        verbose_name="Замовлення",
    )
    book = models.ForeignKey(
        "books.Book", on_delete=models.PROTECT, related_name="order_items",
        verbose_name="Книга",
    )
    quantity = models.PositiveIntegerField(
        verbose_name="Кількість", validators=[MinValueValidator(1)],
    )
    unit_price = models.DecimalField(
        verbose_name="Ціна за одиницю на момент замовлення", max_digits=10,
        decimal_places=2, validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "Позиція замовлення"
        verbose_name_plural = "Позиції замовлення"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "book"], name="unique_book_per_order", ),
        ]

    def __str__(self):
        return f"{self.book} × {self.quantity}"

    @property
    def line_total(self):
        return self.quantity * self.unit_price