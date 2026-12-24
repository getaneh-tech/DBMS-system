#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  echo "Applying database migrations..."
  python manage.py migrate --noinput
  echo "Seeding baseline PBAC permissions and roles..."
  python manage.py seed_pbac
fi

exec "$@"
