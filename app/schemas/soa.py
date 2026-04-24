from pydantic import BaseModel


class SOAResponse(BaseModel):
    zone_id: str
    primary_ns: str
    admin_email: str
    serial: int
    refresh: int
    retry: int
    expire: int
    minimum_ttl: int


class UpdateSOARequest(BaseModel):
    primary_ns: str | None = None
    admin_email: str | None = None
    refresh: int | None = None
    retry: int | None = None
    expire: int | None = None
    minimum_ttl: int | None = None
