#!/bin/sh

set -e

echo "Виконуємо міграції..."

python manage.py migrate

echo "Збираємо статичні файли..."

python manage.py collectstatic --noinput

echo "Запускаємо Django..."

exec "$@"
