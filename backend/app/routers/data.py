from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..farm import get_current_farm_id

router = APIRouter(tags=["data"])

EXPORT_TABLES = {
    "fields": models.Field,
    "machines": models.Machine,
    "crops": models.Crop,
    "inputs": models.Input,
    "sprays": models.Spray,
    "maintenance": models.Maintenance,
    "rain_events": models.RainEvent,
    "frost_events": models.FrostEvent,
    "hail_events": models.HailEvent,
    "crop_inventory": models.CropInventory,
    "inventory_year_summary": models.InventoryYearSummary,
    "crop_name_map": models.CropNameMap,
}

# Columns that are server-managed and should not be copied back in on import.
SKIP_COLUMNS = {"id", "farm_id", "created_at", "updated_at"}


def _jsonable(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _row_to_dict(row) -> dict:
    return {c.name: _jsonable(getattr(row, c.name)) for c in row.__table__.columns}


@router.get("/export")
def export_data(farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    dump = {"exported_at": datetime.utcnow().isoformat(), "farm_id": farm_id}
    for key, model in EXPORT_TABLES.items():
        rows = db.query(model).filter(model.farm_id == farm_id).all()
        dump[key] = [_row_to_dict(r) for r in rows]
    return dump


@router.post("/import")
def import_data(payload: dict, farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    """Restore records from a JSON dump produced by GET /export.

    Inserts rows as NEW records scoped to the current farm (original ids are not reused,
    to avoid colliding with existing data). Safe to run multiple times; it will duplicate
    rows if run twice with the same file, so only import a given backup once.
    """
    _check_inventory_year_conflicts(payload, farm_id, db)

    counts = {}
    for key, model in EXPORT_TABLES.items():
        rows = payload.get(key) or []
        inserted = 0
        for row in rows:
            clean = {k: v for k, v in row.items() if k not in SKIP_COLUMNS}
            if model is models.CropNameMap and _name_pair_exists(db, farm_id, clean):
                continue
            db.add(model(**clean, farm_id=farm_id))
            inserted += 1
        counts[key] = inserted
    db.commit()
    return {"imported": counts}


def _check_inventory_year_conflicts(payload: dict, farm_id: int, db: Session) -> None:
    """inventory_year_summary allows one row per crop year. Refuse the whole import up front
    (nothing written) rather than failing halfway on the unique constraint."""
    years = [r.get("crop_year") for r in payload.get("inventory_year_summary") or []]
    clashes = sorted({y for y in years if years.count(y) > 1})
    if years:
        existing = (
            db.query(models.InventoryYearSummary.crop_year)
            .filter(
                models.InventoryYearSummary.farm_id == farm_id,
                models.InventoryYearSummary.crop_year.in_([y for y in years if y is not None]),
            )
            .all()
        )
        clashes = sorted(set(clashes) | {y for (y,) in existing})
    if clashes:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"inventory_year_summary already has crop year(s) {clashes}; nothing was imported.",
        )


def _name_pair_exists(db: Session, farm_id: int, row: dict) -> bool:
    """The default name pairs are seeded automatically, so a backup restored into a fresh
    database would otherwise collide with them. Skip pairs that are already present."""
    return (
        db.query(models.CropNameMap.id)
        .filter(
            models.CropNameMap.farm_id == farm_id,
            models.CropNameMap.inventory_crop == row.get("inventory_crop"),
            models.CropNameMap.record_crop == row.get("record_crop"),
        )
        .first()
        is not None
    )
