-- 001_initial.sql: Base schema for DNS management

-- views: top-level BIND9 views
CREATE TABLE IF NOT EXISTS views (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    match_clients TEXT NOT NULL,
    recursion     INTEGER NOT NULL DEFAULT 0,
    allow_transfer TEXT NOT NULL DEFAULT 'none',
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- zones: DNS zones within a view
CREATE TABLE IF NOT EXISTS zones (
    id           TEXT PRIMARY KEY,
    view_id      TEXT NOT NULL REFERENCES views(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    type         TEXT NOT NULL DEFAULT 'master',
    file_path    TEXT,
    allow_update TEXT NOT NULL DEFAULT 'none',
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(view_id, name)
);

-- records: DNS resource records within a zone
CREATE TABLE IF NOT EXISTS records (
    id         TEXT PRIMARY KEY,
    zone_id    TEXT NOT NULL REFERENCES zones(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    type       TEXT NOT NULL,
    ttl        INTEGER NOT NULL DEFAULT 3600,
    priority   INTEGER,
    weight     INTEGER,
    port       INTEGER,
    target     TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- soa_params: SOA record parameters per zone (one row per zone)
CREATE TABLE IF NOT EXISTS soa_params (
    zone_id     TEXT PRIMARY KEY REFERENCES zones(id) ON DELETE CASCADE,
    primary_ns  TEXT NOT NULL DEFAULT 'ns1.',
    admin_email TEXT NOT NULL DEFAULT 'admin.',
    serial      INTEGER NOT NULL DEFAULT 1,
    refresh     INTEGER NOT NULL DEFAULT 3600,
    retry       INTEGER NOT NULL DEFAULT 900,
    expire      INTEGER NOT NULL DEFAULT 604800,
    minimum_ttl INTEGER NOT NULL DEFAULT 86400
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_records_zone_id ON records(zone_id);
CREATE INDEX IF NOT EXISTS idx_records_type ON records(type);
CREATE INDEX IF NOT EXISTS idx_zones_view_id ON zones(view_id);
CREATE INDEX IF NOT EXISTS idx_zones_name ON zones(name);
