#!/bin/bash
set -euo pipefail

echo "=== DNS Manager Docker Setup ==="

if ! command -v docker &>/dev/null; then
    echo "Error: Docker is not installed"
    exit 1
fi

# Create directories
mkdir -p data/bind-config data/bind-zones data/dns-manager

# Generate rndc key if not exists
if [ ! -f data/bind-config/rndc.key ]; then
    echo "Generating RNDC key..."
    if command -v openssl &>/dev/null; then
        KEY=$(openssl rand -base64 32)
        cat > data/bind-config/rndc.key <<KEYEOF
key "rndc-key" {
    algorithm hmac-sha256;
    secret "$KEY";
};
KEYEOF
    else
        echo "Error: openssl is required to generate RNDC key"
        exit 1
    fi
    chmod 640 data/bind-config/rndc.key
fi

# Copy initial BIND9 configs if not present
if [ ! -f data/bind-config/named.conf ]; then
    cp configs/bind/named.conf data/bind-config/named.conf
fi
if [ ! -f data/bind-config/rndc.conf ]; then
    cp configs/bind/rndc.conf data/bind-config/rndc.conf
fi

# Build and start
docker compose build
docker compose up -d

echo ""
echo "=== DNS Manager is running ==="
echo "API:  http://localhost:8080"
echo "DNS:  localhost:53"
echo ""
echo "Health check: curl http://localhost:8080/health"
echo "Create a view: curl -X POST http://localhost:8080/api/v1/views -H 'Content-Type: application/json' -d '{\"name\":\"internal\",\"match_clients\":\"10.0.0.0/8\"}'"
