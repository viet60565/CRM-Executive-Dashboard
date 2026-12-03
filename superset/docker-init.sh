#!/bin/sh
set -e

echo "==> 1. Upgrading Superset metadata DB..."
superset db upgrade

echo "==> 2. Creating default admin account..."
superset fab create-admin \
  --username "${SUPERSET_ADMIN_USERNAME}" \
  --firstname Admin \
  --lastname User \
  --email "${SUPERSET_ADMIN_EMAIL}" \
  --password "${SUPERSET_ADMIN_PASSWORD}" || true

echo "==> 3. Initializing Superset roles and permissions..."
superset init

echo "==> 4. Superset initialization finished successfully."

