#!/bin/sh
set -eu

database_exists() {
  psql -X -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '$1'" | grep -q '^1$'
}

if database_exists eke_ops_dev; then
  echo 'Development database already exists.'
  exit 0
fi

if database_exists eke_ops; then
  echo 'Copying the existing database to eke_ops_dev.'
  pg_dump --format=custom --no-owner --no-privileges -d eke_ops -f /tmp/eke-ops.dump
  createdb -T template0 eke_ops_dev
  if ! pg_restore --exit-on-error --no-owner --no-privileges -d eke_ops_dev /tmp/eke-ops.dump; then
    echo 'Database copy failed; removing the incomplete new database.' >&2
    dropdb eke_ops_dev
    exit 1
  fi
  rm -f /tmp/eke-ops.dump
else
  echo 'Creating an empty development database.'
  createdb -T template0 eke_ops_dev
fi
