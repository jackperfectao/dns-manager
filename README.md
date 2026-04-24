# DNS Manager

REST API management layer for BIND9 9.20+ multi-view DNS server.

## Features

- **Multi-view DNS**: Different DNS responses based on client IP source
- **REST API**: Full CRUD for views, zones, and DNS records (A, AAAA, CNAME, MX, TXT, NS, SRV, PTR)
- **Runtime Updates**: Uses `rndc` for zero-downtime configuration changes
- **Auto-validation**: All configs validated with `named-checkconf` / `named-checkzone` before applying
- **Atomic Writes**: Config files written atomically (temp + rename)
- **API Authentication**: API key-based auth with admin/reader roles
- **OpenAPI Spec**: Complete API documentation

## Architecture

```
REST API (Python/FastAPI, port 8080)
  → SQLite (configuration store)
  → Config Manager (named.conf + zone file generation)
  → RNDC Executor (runtime BIND9 control)
     ↓
BIND9 named 9.20+ (port 53 UDP/TCP)
```

## Quick Start

### 1. Docker (Recommended)

```bash
# Start both BIND9 and dns-manager
docker compose up -d

# API is available at http://localhost:8080
# DNS is available at localhost:53
```

### 2. Bare Metal

#### Prerequisites

- Python 3.10+
- BIND9 9.20+
- Root access (for BIND9 setup)

#### Install BIND9

```bash
sudo ./scripts/setup-bind.sh
```

#### Install and Run

```bash
pip install -e .
uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8080 --reload
```

Or with custom configuration:

```bash
HTTP_PORT=9090 DB_PATH=/data/dns.db uvicorn app.main:create_app --factory
```

### 3. API Usage

```bash
# Create a view
curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{"name": "internal", "match_clients": "10.0.0.0/8;192.168.0.0/16", "recursion": true}'

# Create a zone
curl -X POST http://localhost:8080/api/v1/views/{view_id}/zones \
  -H "Content-Type: application/json" \
  -d '{"name": "example.com"}'

# Add an A record
curl -X POST http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records \
  -H "Content-Type: application/json" \
  -d '{"name": "www", "type": "A", "ttl": 300, "target": "192.168.1.10"}'

# Add a CNAME record
curl -X POST http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records \
  -H "Content-Type: application/json" \
  -d '{"name": "cdn", "type": "CNAME", "ttl": 3600, "target": "origin.example.com."}'

# List all records
curl http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records

# Manage SOA parameters
curl http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/soa

# Health check
curl http://localhost:8080/health
```

## Configuration

All configuration via environment variables or `.env` file:

| Variable | Default | Description |
|---|---|---|
| `HTTP_HOST` | `0.0.0.0` | HTTP bind address |
| `HTTP_PORT` | `8080` | HTTP port |
| `CORS_ORIGINS` | `*` | Comma-separated CORS origins |
| `DB_PATH` | `./data/dns-manager.db` | SQLite database path |
| `BIND9_CONFIG_PATH` | `/etc/named/named.conf` | BIND9 config file |
| `BIND9_ZONE_DIR` | `/etc/named/zones` | Zone file directory |
| `BIND9_RNDC_PATH` | `/usr/sbin/rndc` | RNDC binary path |
| `BIND9_RNDC_CONFIG` | `/etc/named/rndc.conf` | RNDC config path |
| `BIND9_NAMED_CHECKCONF` | `/usr/sbin/named-checkconf` | Config validator path |
| `BIND9_NAMED_CHECKZONE` | `/usr/sbin/named-checkzone` | Zone validator path |
| `LOG_LEVEL` | `info` | Log level (debug, info, warn, error) |
| `LOG_FORMAT` | `json` | Log format (json, text) |
| `AUTH_ENABLED` | `false` | Enable API authentication |
| `AUTH_ADMIN_KEY` | | Admin API key |
| `AUTH_READ_KEY` | | Read-only API key |

## Project Structure

```
dns-manager/
├── app/
│   ├── main.py                # FastAPI app factory
│   ├── config.py              # Pydantic Settings
│   ├── database.py            # SQLite database layer
│   ├── api/
│   │   ├── routes.py          # HTTP route handlers
│   │   ├── middleware.py      # Auth middleware
│   │   └── deps.py            # FastAPI dependencies
│   ├── bind/
│   │   ├── config_manager.py  # Config + zone file orchestration
│   │   ├── named_conf.py      # named.conf Jinja2 template
│   │   ├── zone_file.py       # Zone file Jinja2 template
│   │   ├── rndc.py            # RNDC wrapper
│   │   ├── record.py          # Record validators
│   │   └── validator.py       # named-checkconf/zone wrapper
│   ├── schemas/
│   │   ├── view.py            # View Pydantic models
│   │   ├── zone.py            # Zone Pydantic models
│   │   ├── record.py          # Record Pydantic models
│   │   └── soa.py             # SOA Pydantic models
│   └── services/
│       ├── view_service.py    # View business logic
│       ├── zone_service.py    # Zone business logic
│       └── record_service.py  # Record business logic
├── api/openapi.yaml           # OpenAPI 3.0 specification
├── migrations/                # Database migrations
├── scripts/                   # Setup and utility scripts
├── configs/                   # Configuration templates
├── templates/                 # Jinja2 templates
├── tests/                     # Test suite
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

## API Endpoints

### Views

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/views` | List all views |
| POST | `/api/v1/views` | Create a new view |
| GET | `/api/v1/views/{id}` | Get view details |
| PUT | `/api/v1/views/{id}` | Update a view |
| DELETE | `/api/v1/views/{id}` | Delete a view |

### Zones

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/views/{view_id}/zones` | List zones in a view |
| POST | `/api/v1/views/{view_id}/zones` | Create a zone |
| GET | `/api/v1/views/{view_id}/zones/{zone_id}` | Get zone details |
| PUT | `/api/v1/views/{view_id}/zones/{zone_id}` | Update a zone |
| DELETE | `/api/v1/views/{view_id}/zones/{zone_id}` | Delete a zone |
| GET | `/api/v1/views/{view_id}/zones/{zone_id}/soa` | Get SOA params |
| PUT | `/api/v1/views/{view_id}/zones/{zone_id}/soa` | Update SOA params |

### Records

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/views/{view_id}/zones/{zone_id}/records` | List records in a zone |
| POST | `/api/v1/views/{view_id}/zones/{zone_id}/records` | Create a record |
| GET | `/api/v1/views/{view_id}/zones/{zone_id}/records/{record_id}` | Get a record |
| PUT | `/api/v1/views/{view_id}/zones/{zone_id}/records/{record_id}` | Update a record |
| DELETE | `/api/v1/views/{view_id}/zones/{zone_id}/records/{record_id}` | Delete a record |

### Admin

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/admin/reload` | Force BIND9 reload |
| GET | `/api/v1/admin/status` | Get BIND9 status |

## Development

```bash
# Install dependencies
make install

# Run with live reload
make run

# Run tests
make test

# Run tests with coverage
make test-cov

# Lint and format
make lint
make format

# Full CI pipeline
make ci
```

## License

MIT
