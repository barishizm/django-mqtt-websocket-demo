#!/usr/bin/env bash
# Generate a self-signed development certificate for localhost (used by the wss:8084 listener).
# Needs OpenSSL 1.1.1+ (-addext). Development only; never commit the key.
set -e
cd "$(dirname "$0")"
mkdir -p certs
openssl req -x509 -newkey rsa:2048 -nodes -keyout certs/localhost.key -out certs/localhost.crt \
  -days 30 -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
echo "created tools/certs/localhost.crt and localhost.key"
