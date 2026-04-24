from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_cm, get_record_service, get_view_service, get_zone_service
from app.schemas.record import CreateRecordRequest, RecordResponse, UpdateRecordRequest
from app.schemas.soa import SOAResponse, UpdateSOARequest
from app.schemas.view import CreateViewRequest, UpdateViewRequest, ViewResponse
from app.schemas.zone import CreateZoneRequest, UpdateZoneRequest, ZoneResponse

router = APIRouter()


# === Views ===


@router.get("/views", response_model=list[ViewResponse])
async def list_views(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    svc=Depends(get_view_service),
):
    return svc.list_views(limit=limit, offset=offset)


@router.post("/views", response_model=ViewResponse, status_code=201)
async def create_view(req: CreateViewRequest, svc=Depends(get_view_service)):
    try:
        return svc.create_view(req.name, req.match_clients, req.recursion, req.allow_transfer)
    except ValueError as e:
        if "already exists" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/views/{view_id}", response_model=ViewResponse)
async def get_view(view_id: str, svc=Depends(get_view_service)):
    view = svc.get_view(view_id)
    if not view:
        raise HTTPException(status_code=404, detail="View not found")
    return view


@router.put("/views/{view_id}", response_model=ViewResponse)
async def update_view(view_id: str, req: UpdateViewRequest, svc=Depends(get_view_service)):
    try:
        return svc.update_view(view_id, req.name, req.match_clients, req.recursion, req.allow_transfer)
    except ValueError as e:
        if "not found" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/views/{view_id}", status_code=204)
async def delete_view(view_id: str, svc=Depends(get_view_service)):
    svc.delete_view(view_id)


# === Zones ===


@router.get("/views/{view_id}/zones", response_model=list[ZoneResponse])
async def list_zones(
    view_id: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    svc=Depends(get_zone_service),
):
    return svc.list_zones(view_id, limit=limit, offset=offset)


@router.post("/views/{view_id}/zones", response_model=ZoneResponse, status_code=201)
async def create_zone(view_id: str, req: CreateZoneRequest, svc=Depends(get_zone_service)):
    soa = req.soa_params.model_dump() if req.soa_params else None
    try:
        return svc.create_zone(view_id, req.name, req.type, req.allow_update, soa)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/views/{view_id}/zones/{zone_id}", response_model=ZoneResponse)
async def get_zone(view_id: str, zone_id: str, svc=Depends(get_zone_service)):
    zone = svc.get_zone(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@router.put("/views/{view_id}/zones/{zone_id}", response_model=ZoneResponse)
async def update_zone(view_id: str, zone_id: str, req: UpdateZoneRequest, svc=Depends(get_zone_service)):
    try:
        return svc.update_zone(zone_id, req.name, req.type, req.allow_update)
    except ValueError as e:
        if "not found" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/views/{view_id}/zones/{zone_id}", status_code=204)
async def delete_zone(view_id: str, zone_id: str, svc=Depends(get_zone_service)):
    svc.delete_zone(zone_id)


# === SOA ===


@router.get("/views/{view_id}/zones/{zone_id}/soa", response_model=SOAResponse)
async def get_soa(zone_id: str, svc=Depends(get_zone_service)):
    try:
        return svc.get_soa(zone_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/views/{view_id}/zones/{zone_id}/soa", response_model=SOAResponse)
async def update_soa(zone_id: str, req: UpdateSOARequest, svc=Depends(get_zone_service)):
    try:
        return svc.update_soa(
            zone_id,
            req.primary_ns,
            req.admin_email,
            req.refresh,
            req.retry,
            req.expire,
            req.minimum_ttl,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# === Records ===


@router.get("/views/{view_id}/zones/{zone_id}/records", response_model=list[RecordResponse])
async def list_records(
    zone_id: str,
    type: str | None = Query(None),
    limit: int = Query(500, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    svc=Depends(get_record_service),
):
    return svc.list_records(zone_id, type or "", limit=limit, offset=offset)


@router.post("/views/{view_id}/zones/{zone_id}/records", response_model=RecordResponse, status_code=201)
async def create_record(zone_id: str, req: CreateRecordRequest, svc=Depends(get_record_service)):
    try:
        return svc.create_record(zone_id, req.name, req.type, req.target, req.ttl, req.priority, req.weight, req.port)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/views/{view_id}/zones/{zone_id}/records/{record_id}", response_model=RecordResponse)
async def get_record(zone_id: str, record_id: str, svc=Depends(get_record_service)):
    record = svc.get_record(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


@router.put("/views/{view_id}/zones/{zone_id}/records/{record_id}", response_model=RecordResponse)
async def update_record(zone_id: str, record_id: str, req: UpdateRecordRequest, svc=Depends(get_record_service)):
    try:
        return svc.update_record(record_id, req.name, req.type, req.target, req.ttl, req.priority, req.weight, req.port)
    except ValueError as e:
        if "not found" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/views/{view_id}/zones/{zone_id}/records/{record_id}", status_code=204)
async def delete_record(zone_id: str, record_id: str, svc=Depends(get_record_service)):
    svc.delete_record(record_id)


# === Admin ===


@router.post("/admin/reload")
async def admin_reload(cm=Depends(get_cm)):
    cm.apply_changes("full", "")
    return {"status": "reload triggered"}


@router.get("/admin/status")
async def admin_status(cm=Depends(get_cm)):
    return {"status": cm.status()}
