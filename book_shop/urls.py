
from django.contrib import admin
from django.urls import path, include
from debug_toolbar.toolbar import debug_toolbar_urls
from .settings import DEBUG

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include(('books.urls', 'books'), namespace='books')),
    path("orders/", include("orders.urls")),
    path("accounts/", include("allauth.urls")),
]
if DEBUG:
    urlpatterns += debug_toolbar_urls()

handler404 = "book_shop.handlers.handler404"
handler500 = "book_shop.handlers.handler500"
