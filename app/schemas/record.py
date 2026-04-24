from pydantic import BaseModel


class RecordResponse(BaseModel):
    id: str
    zone_id: str
    name: str
    type: str
    ttl: int = 3600
    priority: int | None = None
    weight: int | None = None
    port: int | None = None
    target: str
    created_at: str
    updated_at: str


class CreateRecordRequest(BaseModel):
    name: str
    type: str
    ttl: int = 3600
    priority: int | None = None
    weight: int | None = None
    port: int | None = None
    target: str


class UpdateRecordRequest(BaseModel):
    name: str | None = None
    type: str | None = None
    ttl: int | None = None
    priority: int | None = None
    weight: int | None = None
    port: int | None = None
    target: str | None = None
