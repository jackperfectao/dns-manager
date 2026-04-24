import uuid

from app.bind import record as bind_record


class ZoneService:
    VALID_ZONE_TYPES = {"master", "slave", "hint", "forward"}

    def __init__(self, db, cm):
        self.db = db
        self.cm = cm

    def create_zone(self, view_id: str, name: str, zone_type: str, allow_update: str, soa_params: dict | None) -> dict:
        bind_record.validate_zone_name(name)

        if not self.db.get_view(view_id):
            raise ValueError("view not found")
        if self.db.get_zone_by_view_and_name(view_id, name):
            raise ValueError(f"zone {name!r} already exists in this view")

        if zone_type not in self.VALID_ZONE_TYPES:
            zone_type = "master"

        zone = {
            "id": str(uuid.uuid4()),
            "view_id": view_id,
            "name": name,
            "type": zone_type,
            "allow_update": allow_update or "none",
        }

        if zone_type == "master":
            if soa_params is None:
                soa_params = {
                    "zone_id": zone["id"],
                    "primary_ns": "ns1.",
                    "admin_email": "admin.",
                    "serial": 1,
                    "refresh": 3600,
                    "retry": 900,
                    "expire": 604800,
                    "minimum_ttl": 86400,
                }
            soa_params["zone_id"] = zone["id"]
            self.cm.create_initial_zone(zone, soa_params)
            self.db.create_zone(zone)
            self.db.upsert_soa_params(soa_params)
        else:
            self.db.create_zone(zone)

        self.cm.apply_changes("full", "")
        return self.db.get_zone(zone["id"])

    def get_zone(self, zone_id: str) -> dict | None:
        return self.db.get_zone(zone_id)

    def list_zones(self, view_id: str, limit: int = 100, offset: int = 0) -> list[dict]:
        return self.db.list_zones_by_view(view_id, limit=limit, offset=offset)

    def update_zone(self, zone_id: str, name: str | None, zone_type: str | None, allow_update: str | None) -> dict:
        existing = self.db.get_zone(zone_id)
        if not existing:
            raise ValueError("zone not found")

        if name:
            bind_record.validate_zone_name(name)
            existing["name"] = name
        if zone_type:
            if zone_type not in self.VALID_ZONE_TYPES:
                raise ValueError(f"invalid zone type: {zone_type}")
            existing["type"] = zone_type
        if allow_update:
            existing["allow_update"] = allow_update

        self.db.update_zone(existing)
        self.cm.apply_changes("full", "")
        return self.db.get_zone(zone_id)

    def get_soa(self, zone_id: str) -> dict:
        zone = self.db.get_zone(zone_id)
        if not zone:
            raise ValueError("zone not found")
        if zone["type"] != "master":
            raise ValueError("SOA only available for master zones")
        soa = self.db.get_soa_params(zone_id)
        if not soa:
            raise ValueError("SOA params not found")
        return soa

    def update_soa(
        self,
        zone_id: str,
        primary_ns: str | None,
        admin_email: str | None,
        refresh: int | None,
        retry: int | None,
        expire: int | None,
        minimum_ttl: int | None,
    ) -> dict:
        existing = self.db.get_zone(zone_id)
        if not existing:
            raise ValueError("zone not found")
        if existing["type"] != "master":
            raise ValueError("SOA only available for master zones")
        soa = self.db.get_soa_params(zone_id)
        if not soa:
            raise ValueError("SOA params not found")

        if primary_ns is not None:
            soa["primary_ns"] = primary_ns
        if admin_email is not None:
            soa["admin_email"] = admin_email
        if refresh is not None:
            soa["refresh"] = refresh
        if retry is not None:
            soa["retry"] = retry
        if expire is not None:
            soa["expire"] = expire
        if minimum_ttl is not None:
            soa["minimum_ttl"] = minimum_ttl

        self.db.upsert_soa_params(soa)
        self._bump_and_reload_soa(zone_id)
        return self.db.get_soa_params(zone_id)

    def delete_zone(self, zone_id: str) -> None:
        zone = self.db.get_zone(zone_id)
        if not zone:
            raise ValueError("zone not found")
        self.db.delete_zone(zone_id)
        self.cm.apply_changes("full", "")

    def _bump_and_reload_soa(self, zone_id: str) -> None:
        self.db.increment_soa_serial(zone_id)
        self.cm.apply_changes("zone", zone_id)
