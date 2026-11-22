from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from books.models import Book
from .forms import CheckoutForm
from .models import Order, OrderItem, Status

CART_SESSION_ID = "cart"

__all__ = (
    "cart_detail", "cart_add", "cart_update", "checkout", "order_success", "my_orders",
)


def cart_detail(request):
    cart = request.session.get(CART_SESSION_ID, {})
    books = Book.objects.filter(pk__in=cart.keys(), in_stock=True, )

    items = []
    total = Decimal("0.00")

    for book in books:
        quantity = int(cart[str(book.pk)])
        line_total = book.price * quantity

        items.append({
            "book": book, "quantity": quantity, "line_total": line_total,
        })
        total += line_total

    return render(
        request, "orders/cart.html", {"items": items, "total": total},
    )


@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, pk=book_id, in_stock=True, )

    cart = request.session.get(CART_SESSION_ID, {})
    key = str(book.pk)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        messages.error(request, "Кількість має бути більшою за нуль.")
        return redirect("books:book_detail", pk=book.pk)

    cart[key] = int(cart.get(key, 0)) + quantity
    request.session[CART_SESSION_ID] = cart
    request.session.modified = True

    messages.success(request, "Книги додано до кошика.")
    return redirect("orders:cart")


@require_POST
def cart_update(request, book_id):
    cart = request.session.get(CART_SESSION_ID, {})
    key = str(book_id)

    if key not in cart:
        return redirect("orders:cart")

    action = request.POST.get("action")

    if action == "remove":
        cart.pop(key, None)
    else:
        try:
            quantity = int(request.POST.get("quantity", 1))
        except (TypeError, ValueError):
            quantity = 1

        if quantity < 1:
            cart.pop(key, None)
        else:
            cart[key] = quantity

    request.session[CART_SESSION_ID] = cart
    request.session.modified = True

    return redirect("orders:cart")


def checkout(request):
    cart = request.session.get(CART_SESSION_ID, {})

    if not cart:
        messages.warning(request, "Кошик порожній.")
        return redirect("orders:cart")

    if request.method == "POST":
        form = CheckoutForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    books = Book.objects.filter(
                        pk__in=cart.keys(), in_stock=True,
                    ).select_for_update()

                    books_by_id = {
                        str(book.pk): book for book in books
                    }

                    if set(cart.keys()) != set(books_by_id.keys()):
                        form.add_error(
                            None, "Деякі книги більше недоступні. "
                                  "Перевірте кошик.",
                        )
                        raise ValueError("Недоступні товари")

                    for book_id, book in books_by_id.items():
                        quantity = int(cart[book_id])

                        if quantity < 1:
                            form.add_error(
                                None, "Некоректна кількість книг"
                                      "Перевірте кошик."
                            )
                            raise ValueError("Некоректна кількість книг")
                    user = None
                    if request.user.is_authenticated:
                        user = request.user
                    order = Order.objects.create(
                        user=user, status=Status.NEW, **form.cleaned_data,
                    )

                    for book_id, book in books_by_id.items():
                        quantity = int(cart[book_id])

                        OrderItem.objects.create(
                            order=order, book=book, quantity=quantity,
                            unit_price=book.price,
                        )

                    order.recalculate_totals()

            except ValueError:
                pass
            else:
                request.session.pop(CART_SESSION_ID, None)
                return redirect("orders:order_success", order_id=order.pk, )
    else:
        form = CheckoutForm()

    return render(request, "orders/checkout.html", {"form": form}, )


def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id, )
    return render(request, "orders/order_success.html", {"order": order}, )


@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).prefetch_related(
        "items__book").order_by("-created_at")

    return render(request, "orders/my_orders.html", {"orders": orders})
