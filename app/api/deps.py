from fastapi import Request

from app.bind.config_manager import ConfigManager
from app.services.record_service import RecordService
from app.services.view_service import ViewService
from app.services.zone_service import ZoneService


def get_db(request: Request):
    return request.app.state.db


def get_cm(request: Request) -> ConfigManager:
    return request.app.state.cm


def get_view_service(request: Request) -> ViewService:
    return request.app.state.view_svc


def get_zone_service(request: Request) -> ZoneService:
    return request.app.state.zone_svc


def get_record_service(request: Request) -> RecordService:
    return request.app.state.record_svc
