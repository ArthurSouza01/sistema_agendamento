#!/bin/sh
set -e

mkdir -p /app/logs

python manage.py migrate --check 2>/dev/null || python manage.py migrate --noinput

exec "$@"
