import logging

from django.shortcuts import render

logger = logging.getLogger(__name__)


def handler404(request, exception):
    return render(
        request,
        "errors/404.html",
        status=404,
    )


def handler500(request):
    logger.exception(
        "Внутрішня помилка сервера (500). Шлях: %s",
        request.path,
    )

    return render(
        request,
        "errors/500.html",
        status=500,
    )