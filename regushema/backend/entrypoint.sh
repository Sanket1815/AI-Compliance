#!/bin/sh
set -e

# Only run migrations for the web server process, not the Celery worker.
# Both share the same image; skip migrations when the first arg is "celery".
if [ "${1#celery}" = "$1" ]; then
    echo "Running Alembic migrations..."
    alembic upgrade head
    echo "Migrations complete."
fi

exec "$@"
