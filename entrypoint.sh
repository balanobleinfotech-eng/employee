#!/bin/sh
set -e

echo "=========================================================="
echo " Starting NETCOM Employee Management Pro Production Server"
echo "=========================================================="

# 1. Run migrations & verify production seed data in background so Gunicorn binds immediately
(
    echo "[*] Running database migrations..."
    python manage.py migrate --no-input || echo "[!] Warning: Database migration failed, continuing..."
    echo "[*] Verifying production credentials & seed data..."
    python manage.py init_production_data || echo "[!] Warning: Init production data failed, continuing..."
) &

# 2. Resolve Port and launch Gunicorn immediately for instant healthcheck response
PORT=$(echo "$PORT" | tr -d '\r' | tr -d ' ')
PORT="${PORT:-8000}"

if [ -n "$PORT" ] && [ "$PORT" != "8000" ]; then
    echo "[*] Launching Gunicorn web server on 0.0.0.0:${PORT} and 0.0.0.0:8000..."
    exec gunicorn config.wsgi:application \
        --bind "0.0.0.0:${PORT}" \
        --bind "0.0.0.0:8000" \
        --workers 2 \
        --timeout 120 \
        --access-logfile - \
        --error-logfile -
else
    echo "[*] Launching Gunicorn web server on 0.0.0.0:${PORT}..."
    exec gunicorn config.wsgi:application \
        --bind "0.0.0.0:${PORT}" \
        --workers 2 \
        --timeout 120 \
        --access-logfile - \
        --error-logfile -
fi
