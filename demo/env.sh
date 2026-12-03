#!/bin/sh
set -eu
umask 077
for name in SUPERSET_SECRET_KEY ADMIN_PASSWORD DEMO_PASSWORD POSTGRES_PASSWORD CLICKHOUSE_PASSWORD; do
    if ! grep -qs "^${name}=" .env; then
        value=$(openssl rand -hex 24)
        printf '%s=%s\n' "$name" "$value" >> .env
    fi
done
