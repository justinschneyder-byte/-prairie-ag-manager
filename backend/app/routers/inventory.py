"""Farm-wide yearly crop inventory (AFSC AgriStability Crop Inventory Worksheet, Schedule 2).

Three small resources, all scoped by farm_id like every other table:
  /crop-inventory            one row per crop (and grade) per crop year
  /inventory-year-summary    per-year totals from the bottom of the worksheet (one per year)
  /crop-name-map             editable inventory-crop ↔ field-record-crop name pairs
plus a read-only cross-check of inventory acres against field-level crop records:
  /crop-inventory/cross-check?crop_year=YYYY

Nothing here writes to fields, crops, sprays or any other existing table.
"""

import logging
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..crud_factory import _get_owned_or_404
from ..database import get_db
from ..farm import get_current_farm_id

logger = logging.getLogger(__name__)

CROSS_CHECK_THRESHOLD_ACRES = Decimal(10)

# Seeded once, when the crop_name_map table is first created. Editable afterwards via the API/UI.
DEFAULT_CROP_NAME_MAP = [
    ("Spring Wheat", "Hard Red Spring Wheat"),
    ("Small Red Lentils", "Red Lentils"),
    ("Yellow Peas", "Yellow Peas"),
    ("Green Peas", "Green Peas"),
    ("Winter Wheat", "Winter Wheat"),
    ("Barley", "Barley"),
    ("Canola", "Canola"),
]


def _norm(name: Optional[str]) -> str:
    return " ".join((name or "").split()).casefold()


# ---------- Crop inventory rows ----------

inventory_router = APIRouter(prefix="/crop-inventory", tags=["crop-inventory"])


@inventory_router.get("", response_model=list[schemas.CropInventoryOut])
def list_inventory(
    crop_year: Optional[int] = Query(None),
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    query = db.query(models.CropInventory).filter(models.CropInventory.farm_id == farm_id)
    if crop_year is not None:
        query = query.filter(models.CropInventory.crop_year == crop_year)
    return query.order_by(
        models.CropInventory.crop_year.desc(), models.CropInventory.crop, models.CropInventory.grade, models.CropInventory.id
    ).all()


@inventory_router.get("/cross-check", response_model=schemas.FieldCrossCheck)
def cross_check(
    crop_year: int = Query(...),
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    """Inventory acres per crop vs the sum of field acres on that year's field-level crop records.

    Inventory rows for the same crop (e.g. two grades) are added together. A field-record crop
    matches an inventory crop when the names are equal (ignoring case/extra spaces) or when the
    pair is listed in /crop-name-map. Each field counts once per inventory crop. Field-record
    crops that no inventory crop claims are listed with no inventory acres.
    """
    inv_rows = (
        db.query(models.CropInventory)
        .filter(models.CropInventory.farm_id == farm_id, models.CropInventory.crop_year == crop_year)
        .order_by(models.CropInventory.id)  # first-entered spelling is the display name
        .all()
    )
    inventory: dict[str, dict] = {}
    for r in inv_rows:
        entry = inventory.setdefault(_norm(r.crop), {"name": r.crop.strip(), "acres": None})
        if r.acres is not None:
            entry["acres"] = (entry["acres"] or Decimal(0)) + Decimal(r.acres)

    mapping: dict[str, set[str]] = {}
    for m in db.query(models.CropNameMap).filter(models.CropNameMap.farm_id == farm_id).all():
        mapping.setdefault(_norm(m.inventory_crop), set()).add(_norm(m.record_crop))

    record_rows = (
        db.query(models.Crop, models.Field)
        .outerjoin(models.Field, models.Crop.field_id == models.Field.id)
        .filter(models.Crop.farm_id == farm_id, models.Crop.year == crop_year)
        .all()
    )
    # normalised record crop name -> {"name": display name, "fields": {field_id: acres}}
    records: dict[str, dict] = {}
    for crop, field in record_rows:
        if not crop.crop:
            continue
        entry = records.setdefault(_norm(crop.crop), {"name": crop.crop.strip(), "fields": {}})
        if field is not None and field.farm_id == farm_id:
            entry["fields"][field.id] = Decimal(field.acres) if field.acres is not None else Decimal(0)

    def make_row(name, inv_acres, matched_keys):
        fields: dict[int, Decimal] = {}
        for key in matched_keys:
            fields.update(records[key]["fields"])
        has_records = bool(matched_keys)
        field_acres = sum(fields.values(), Decimal(0)) if has_records else None
        if inv_acres is None and field_acres is None:
            diff = None
        else:
            diff = (inv_acres or Decimal(0)) - (field_acres or Decimal(0))
        return schemas.FieldCrossCheckRow(
            crop=name,
            inventory_acres=inv_acres,
            field_record_acres=field_acres,
            difference=diff,
            flagged=diff is not None and abs(diff) > CROSS_CHECK_THRESHOLD_ACRES,
            matched_record_crops=sorted(records[k]["name"] for k in matched_keys),
            field_count=len(fields),
        )

    rows = []
    claimed: set[str] = set()
    for key, inv in inventory.items():
        candidates = {key} | mapping.get(key, set())
        matched = sorted(k for k in candidates if k in records)
        claimed.update(matched)
        rows.append(make_row(inv["name"], inv["acres"], matched))
    for key, rec in records.items():
        if key not in claimed:
            rows.append(make_row(rec["name"], None, [key]))

    rows.sort(key=lambda r: _norm(r.crop))
    return {"crop_year": crop_year, "threshold_acres": CROSS_CHECK_THRESHOLD_ACRES, "rows": rows}


@inventory_router.get("/{item_id}", response_model=schemas.CropInventoryOut)
def get_inventory(item_id: int, farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    return _get_owned_or_404(db, models.CropInventory, item_id, farm_id)


@inventory_router.post("", response_model=schemas.CropInventoryOut, status_code=status.HTTP_201_CREATED)
def create_inventory(
    payload: schemas.CropInventoryCreate,
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    item = models.CropInventory(**payload.model_dump(), farm_id=farm_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@inventory_router.put("/{item_id}", response_model=schemas.CropInventoryOut)
def update_inventory(
    item_id: int,
    payload: schemas.CropInventoryUpdate,
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    item = _get_owned_or_404(db, models.CropInventory, item_id, farm_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@inventory_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inventory(item_id: int, farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    item = _get_owned_or_404(db, models.CropInventory, item_id, farm_id)
    db.delete(item)
    db.commit()
    return None


# ---------- Per-year summary ----------

summary_router = APIRouter(prefix="/inventory-year-summary", tags=["crop-inventory"])

_DUPLICATE_YEAR = "A summary for this crop year already exists; edit it with PUT instead."


@summary_router.get("", response_model=list[schemas.InventoryYearSummaryOut])
def list_summaries(
    crop_year: Optional[int] = Query(None),
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    query = db.query(models.InventoryYearSummary).filter(models.InventoryYearSummary.farm_id == farm_id)
    if crop_year is not None:
        query = query.filter(models.InventoryYearSummary.crop_year == crop_year)
    return query.order_by(models.InventoryYearSummary.crop_year.desc()).all()


@summary_router.get("/{item_id}", response_model=schemas.InventoryYearSummaryOut)
def get_summary(item_id: int, farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    return _get_owned_or_404(db, models.InventoryYearSummary, item_id, farm_id)


@summary_router.post("", response_model=schemas.InventoryYearSummaryOut, status_code=status.HTTP_201_CREATED)
def create_summary(
    payload: schemas.InventoryYearSummaryCreate,
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    item = models.InventoryYearSummary(**payload.model_dump(), farm_id=farm_id)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_DUPLICATE_YEAR)
    db.refresh(item)
    return item


@summary_router.put("/{item_id}", response_model=schemas.InventoryYearSummaryOut)
def update_summary(
    item_id: int,
    payload: schemas.InventoryYearSummaryUpdate,
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    item = _get_owned_or_404(db, models.InventoryYearSummary, item_id, farm_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=_DUPLICATE_YEAR)
    db.refresh(item)
    return item


@summary_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_summary(item_id: int, farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    item = _get_owned_or_404(db, models.InventoryYearSummary, item_id, farm_id)
    db.delete(item)
    db.commit()
    return None


# ---------- Crop name map ----------

name_map_router = APIRouter(prefix="/crop-name-map", tags=["crop-inventory"])


@name_map_router.get("", response_model=list[schemas.CropNameMapOut])
def list_name_map(farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    return (
        db.query(models.CropNameMap)
        .filter(models.CropNameMap.farm_id == farm_id)
        .order_by(models.CropNameMap.inventory_crop, models.CropNameMap.record_crop)
        .all()
    )


@name_map_router.post("", response_model=schemas.CropNameMapOut, status_code=status.HTTP_201_CREATED)
def create_name_map(
    payload: schemas.CropNameMapCreate,
    farm_id: int = Depends(get_current_farm_id),
    db: Session = Depends(get_db),
):
    item = models.CropNameMap(**payload.model_dump(), farm_id=farm_id)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That name pair already exists.")
    db.refresh(item)
    return item


@name_map_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_name_map(item_id: int, farm_id: int = Depends(get_current_farm_id), db: Session = Depends(get_db)):
    item = _get_owned_or_404(db, models.CropNameMap, item_id, farm_id)
    db.delete(item)
    db.commit()
    return None


routers = [inventory_router, summary_router, name_map_router]


# ---------- Startup helpers ----------


def crop_name_map_exists(engine) -> bool:
    """Call before Base.metadata.create_all to learn whether the name-map table is new."""
    return inspect(engine).has_table(models.CropNameMap.__tablename__)


def seed_crop_name_map(db: Session) -> None:
    """Insert the default name pairs for the farm. Only called right after the table is created,
    so pairs the farm later deletes are not brought back on the next restart."""
    farm = db.query(models.Farm).order_by(models.Farm.id).first()
    if farm is None:
        return
    for inventory_crop, record_crop in DEFAULT_CROP_NAME_MAP:
        db.add(models.CropNameMap(farm_id=farm.id, inventory_crop=inventory_crop, record_crop=record_crop))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.warning("crop_name_map already seeded; skipping default pairs")
