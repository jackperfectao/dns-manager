from pydantic import BaseModel, Field
from datetime import datetime


class ViewResponse(BaseModel):
    id: str
    name: str
    match_clients: str
    recursion: bool = False
    allow_transfer: str = "none"
    created_at: str
    updated_at: str


class CreateViewRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=63)
    match_clients: str
    recursion: bool = False
    allow_transfer: str = "none"


class UpdateViewRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=63)
    match_clients: str | None = None
    recursion: bool | None = None
    allow_transfer: str | None = None
