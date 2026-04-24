from pydantic import BaseModel


class SOAParams(BaseModel):
    primary_ns: str = "ns1."
    admin_email: str = "admin."
    serial: int = 1
    refresh: int = 3600
    retry: int = 900
    expire: int = 604800
    minimum_ttl: int = 86400


class ZoneResponse(BaseModel):
    id: str
    view_id: str
    name: str
    type: str = "master"
    file_path: str | None = None
    allow_update: str = "none"
    created_at: str
    updated_at: str


class CreateZoneRequest(BaseModel):
    name: str
    type: str = "master"
    allow_update: str = "none"
    soa_params: SOAParams | None = None


class UpdateZoneRequest(BaseModel):
    name: str | None = None
    type: str | None = None
    allow_update: str | None = None
