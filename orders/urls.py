from django.urls import path

from .views import *


app_name = "orders"

urlpatterns = [
    path("cart/", cart_detail, name="cart"),
    path("cart/add/<int:book_id>/", cart_add, name="cart_add"),
    path("cart/update/<int:book_id>/", cart_update, name="cart_update",),
    path("checkout/", checkout, name="checkout"),
    path("success/<int:order_id>/", order_success, name="order_success",),
    path("my-orders/", my_orders, name="my_orders"),
]