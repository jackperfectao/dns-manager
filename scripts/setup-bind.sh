#!/bin/bash
# setup-bind.sh - Initial BIND9 9.20.22 setup for dns-manager
# Run as root or with sudo

set -euo pipefail

NAMED_CONF_DIR="/etc/named"
ZONE_DIR="/etc/named/zones"
RNDC_CONF="/etc/named/rndc.conf"
RNDC_KEY="/etc/named/rndc.key"
NAMED_CONF="/etc/named/named.conf"
RUN_DIR="/run/named"
LOG_DIR="/var/log/named"

echo "=== BIND9 Setup for dns-manager ==="

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo "Error: This script must be run as root"
    exit 1
fi

# Check if BIND9 is installed
if ! command -v named &>/dev/null; then
    echo "BIND9 not found. Installing..."
    if command -v apt-get &>/dev/null; then
        apt-get update && apt-get install -y bind9 bind9utils
    elif command -v yum &>/dev/null; then
        yum install -y bind bind-utils
    elif command -v dnf &>/dev/null; then
        dnf install -y bind bind-utils
    elif command -v brew &>/dev/null; then
        brew install bind
    else
        echo "Error: Cannot install BIND9 automatically. Please install BIND9 9.20.22 manually."
        exit 1
    fi
fi

# Show installed version
NAMED_VERSION=$(named -v 2>/dev/null || echo "unknown")
echo "BIND9 version: $NAMED_VERSION"

# Create directories
echo "Creating directories..."
mkdir -p "$NAMED_CONF_DIR"
mkdir -p "$ZONE_DIR/internal"
mkdir -p "$ZONE_DIR/external"
mkdir -p "$RUN_DIR"
mkdir -p "$LOG_DIR"

# Generate RNDC key if not exists
if [ ! -f "$RNDC_KEY" ]; then
    echo "Generating RNDC key..."
    rndc-confgen -a -k rndc-key -A hmac-sha256 -b 256 2>/dev/null || \
    rndc-confgen -a -k rndc-key 2>/dev/null || {
        # Fallback: generate key manually
        KEY=$(openssl rand -base64 32 2>/dev/null || head -c 32 /dev/urandom | base64)
        cat > "$RNDC_KEY" <<EOF
key "rndc-key" {
    algorithm hmac-sha256;
    secret "$KEY";
};
EOF
    }
    chmod 640 "$RNDC_KEY"
    chown root:$(id -gn) "$RNDC_KEY" 2>/dev/null || true
fi

# Create RNDC config
echo "Creating RNDC config..."
cat > "$RNDC_CONF" <<EOF
options {
    default-key "rndc-key";
    default-server 127.0.0.1;
    default-port 953;
};

include "$RNDC_KEY";
EOF
chmod 640 "$RNDC_CONF"

# Create initial named.conf (will be managed by dns-manager)
echo "Creating initial named.conf..."
cat > "$NAMED_CONF" <<EOF
// Managed by dns-manager - DO NOT EDIT MANUALLY
// Run dns-manager to generate and manage this configuration

options {
    directory "$NAMED_CONF_DIR";
    listen-on port 53 { any; };
    listen-on-v6 port 53 { any; };
    allow-query { any; };
    recursion no;
    dnssec-validation auto;

    statistics-channel {
        address * port 8053;
    };
};

controls {
    inet 127.0.0.1 port 953 allow { 127.0.0.1; } keys { "rndc-key"; };
};

include "$RNDC_KEY";
EOF
chmod 640 "$NAMED_CONF"

# Set ownership
chown -R root:$(id -gn) "$NAMED_CONF_DIR" 2>/dev/null || true
chmod -R 750 "$ZONE_DIR"

# Validate configuration
echo "Validating configuration..."
if command -v named-checkconf &>/dev/null; then
    if named-checkconf "$NAMED_CONF"; then
        echo "Configuration is valid"
    else
        echo "Warning: Configuration validation failed"
    fi
fi

echo ""
echo "=== BIND9 Setup Complete ==="
echo "Named config: $NAMED_CONF"
echo "Zone directory: $ZONE_DIR"
echo "RNDC config: $RNDC_CONF"
echo ""
echo "Start BIND9: systemctl start named (or named -f -g)"
echo "Start dns-manager: ./dns-manager"
