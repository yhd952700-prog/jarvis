#!/bin/sh
# Streaming replication needs a pg_hba entry for the replication
# pseudo-database from the replica's container address; initdb only
# writes loopback replication lines and the entrypoint's appended
# "host all all all" does not cover replication connections.
# Runs once at primary initdb time (docker-entrypoint-initdb.d).
printf '%s\n' \
  'host replication jarvis 0.0.0.0/0 scram-sha-256' \
  'host replication jarvis ::0/0 scram-sha-256' \
  >> "$PGDATA/pg_hba.conf"
