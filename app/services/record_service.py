import uuid

from app.bind import record as bind_record


class RecordService:
    def __init__(self, db, cm):
        self.db = db
        self.cm = cm

    def create_record(
        self,
        zone_id: str,
        name: str,
        rtype: str,
        target: str,
        ttl: int,
        priority: int | None,
        weight: int | None,
        port: int | None,
    ) -> dict:
        rtype = rtype.upper()
        bind_record.validate_record_type(rtype)
        bind_record.validate_record_name(name)
        bind_record.validate_ttl(ttl)
        bind_record.validate_record(rtype, target)

        zone = self.db.get_zone(zone_id)
        if not zone:
            raise ValueError("zone not found")
        if zone["type"] != "master":
            raise ValueError("cannot add records to non-master zone")

        record = {
            "id": str(uuid.uuid4()),
            "zone_id": zone_id,
            "name": name,
            "type": rtype,
            "ttl": ttl or 3600,
            "target": target,
            "priority": priority,
            "weight": weight,
            "port": port,
        }
        self.db.create_record(record)
        self._bump_and_reload(zone_id)
        return self.db.get_record(record["id"])

    def get_record(self, record_id: str) -> dict | None:
        return self.db.get_record(record_id)

    def list_records(self, zone_id: str, record_type: str = "", limit: int = 500, offset: int = 0) -> list[dict]:
        records = self.db.list_records_by_zone(zone_id, limit=limit, offset=offset)
        if record_type:
            record_type = record_type.upper()
            records = [r for r in records if r["type"] == record_type]
        return records

    def update_record(
        self,
        record_id: str,
        name: str | None,
        rtype: str | None,
        target: str | None,
        ttl: int | None,
        priority: int | None,
        weight: int | None,
        port: int | None,
    ) -> dict:
        existing = self.db.get_record(record_id)
        if not existing:
            raise ValueError("record not found")

        if name:
            bind_record.validate_record_name(name)
            existing["name"] = name
        if rtype:
            rtype = rtype.upper()
            bind_record.validate_record_type(rtype)
            existing["type"] = rtype
        if target:
            bind_record.validate_record(existing["type"], target)
            existing["target"] = target
        if ttl:
            bind_record.validate_ttl(ttl)
            existing["ttl"] = ttl
        if priority is not None:
            existing["priority"] = priority
        if weight is not None:
            existing["weight"] = weight
        if port is not None:
            existing["port"] = port

        self.db.update_record(existing)
        self._bump_and_reload(existing["zone_id"])
        return self.db.get_record(record_id)

    def delete_record(self, record_id: str) -> None:
        record = self.db.get_record(record_id)
        if not record:
            raise ValueError("record not found")
        self.db.delete_record(record_id)
        self._bump_and_reload(record["zone_id"])

    def bulk_create_records(self, zone_id: str, records: list[dict]) -> list[dict]:
        created = []
        for r in records:
            rec = self.create_record(
                zone_id,
                r["name"],
                r["type"],
                r["target"],
                r.get("ttl", 3600),
                r.get("priority"),
                r.get("weight"),
                r.get("port"),
            )
            created.append(rec)
        return created

    def _bump_and_reload(self, zone_id: str) -> None:
        self.db.increment_soa_serial(zone_id)
        self.cm.apply_changes("zone", zone_id)
