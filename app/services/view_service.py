import uuid

from app.bind import record as bind_record


class ViewService:
    def __init__(self, db, cm):
        self.db = db
        self.cm = cm

    def create_view(self, name: str, match_clients: str, recursion: bool, allow_transfer: str) -> dict:
        bind_record.validate_view_name(name)
        bind_record.validate_acl(match_clients)

        if self.db.get_view_by_name(name):
            raise ValueError(f"view with name {name!r} already exists")

        view = {
            "id": str(uuid.uuid4()),
            "name": name,
            "match_clients": match_clients,
            "recursion": recursion,
            "allow_transfer": allow_transfer or "none",
        }
        self.db.create_view(view)
        self.cm.apply_changes("full", "")
        return self.db.get_view(view["id"])

    def get_view(self, view_id: str) -> dict | None:
        return self.db.get_view(view_id)

    def list_views(self, limit: int = 100, offset: int = 0) -> list[dict]:
        return self.db.list_views(limit=limit, offset=offset)

    def update_view(
        self,
        view_id: str,
        name: str | None,
        match_clients: str | None,
        recursion: bool | None,
        allow_transfer: str | None,
    ) -> dict:
        existing = self.db.get_view(view_id)
        if not existing:
            raise ValueError("view not found")

        name = name or existing["name"]
        match_clients = match_clients or existing["match_clients"]
        if recursion is None:
            recursion = existing["recursion"]
        allow_transfer = allow_transfer or existing["allow_transfer"]

        bind_record.validate_view_name(name)
        bind_record.validate_acl(match_clients)

        if existing["name"] != name and self.db.get_view_by_name(name):
            raise ValueError(f"view with name {name!r} already exists")

        existing["name"] = name
        existing["match_clients"] = match_clients
        existing["recursion"] = recursion
        existing["allow_transfer"] = allow_transfer
        self.db.update_view(existing)
        self.cm.apply_changes("full", "")
        return self.db.get_view(view_id)

    def delete_view(self, view_id: str) -> None:
        if not self.db.get_view(view_id):
            raise ValueError("view not found")
        self.db.delete_view(view_id)
        self.cm.apply_changes("full", "")
