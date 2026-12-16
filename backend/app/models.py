from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    Numeric,
    Text,
    ForeignKey,
    DateTime,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from .database import Base


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True)
    name = Column(Text, nullable=False, default="Prairie Ag Manager")
    location = Column(Text, default="Magrath, Alberta")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    name = Column(Text, nullable=False)
    email = Column(Text, unique=True)
    password_hash = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("farm_id", "name", name="uq_users_farm_name"),)


class Field(Base):
    __tablename__ = "fields"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    name = Column(Text, nullable=False)
    acres = Column(Numeric)
    soil_type = Column(Text)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Machine(Base):
    __tablename__ = "machines"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    name = Column(Text, nullable=False)
    model_year = Column(Integer)
    serial_number = Column(Text)
    hours = Column(Numeric)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), index=True)
    year = Column(Integer, nullable=False)
    crop = Column(Text)
    variety = Column(Text)
    seeded_date = Column(Text)
    harvested_date = Column(Text)
    bushels_per_acre = Column(Numeric)
    total_bushels = Column(Numeric)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("ix_crops_farm_year", "farm_id", "year"),)


class Input(Base):
    __tablename__ = "inputs"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), index=True)
    year = Column(Integer, nullable=False)
    date = Column(Text)
    type = Column(Text)
    product = Column(Text)
    rate_per_acre = Column(Text)
    total_amount = Column(Text)
    cost = Column(Numeric)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("ix_inputs_farm_year", "farm_id", "year"),)


class Spray(Base):
    __tablename__ = "sprays"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), index=True)
    year = Column(Integer, nullable=False)
    date = Column(Text)
    crop = Column(Text)
    products = Column(Text)
    acres = Column(Numeric)
    wind = Column(Text)
    temp = Column(Text)
    operator = Column(Text)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("ix_sprays_farm_year", "farm_id", "year"),)


class Maintenance(Base):
    __tablename__ = "maintenance"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"), index=True)
    year = Column(Integer, nullable=False)
    date = Column(Text)
    type = Column(Text)
    description = Column(Text)
    parts = Column(Text)
    cost = Column(Numeric)
    done_by = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("ix_maintenance_farm_year", "farm_id", "year"),)


class RainEvent(Base):
    __tablename__ = "rain_events"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    year = Column(Integer, nullable=False)
    date = Column(Text)
    month = Column(Integer)
    mm = Column(Numeric)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_rain_events_farm_year", "farm_id", "year"),)


class FrostEvent(Base):
    __tablename__ = "frost_events"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    year = Column(Integer, nullable=False)
    date = Column(Text)
    type = Column(Text)
    temp_c = Column(Numeric)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_frost_events_farm_year", "farm_id", "year"),)


class HailEvent(Base):
    __tablename__ = "hail_events"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    year = Column(Integer, nullable=False)
    date = Column(Text)
    severity = Column(Text)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_hail_events_farm_year", "farm_id", "year"),)


class WeatherCache(Base):
    """Cache for external Open-Meteo API responses — regional history/forecast,
    not the farm's own logged rain_events. Farm-agnostic (fixed Magrath coords)."""

    __tablename__ = "weather_cache"

    id = Column(Integer, primary_key=True)
    cache_key = Column(Text, unique=True, nullable=False, index=True)
    payload = Column(Text, nullable=False)
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())


class BlueBookDocument(Base):
    """Metadata for the farm's own uploaded copy of the Blue Book (Alberta Crop
    Protection Guide) PDF. The file itself lives on disk (blue_book_storage_dir),
    not in the database — this table just tracks what's there. One per farm;
    a new upload replaces the previous file and row. We never extract or store
    the document's actual content — it's copyrighted, this is just storage."""

    __tablename__ = "blue_book_documents"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), unique=True, index=True)
    original_filename = Column(Text, nullable=False)
    stored_path = Column(Text, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())


class ChatLog(Base):
    __tablename__ = "chat_log"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    role = Column(Text)
    content = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CropInventory(Base):
    """Farm-wide yearly crop inventory — one row per crop (and grade) per AFSC crop year,
    mirroring the AgriStability Crop Inventory Worksheet (Schedule 2). Whole-farm totals,
    deliberately separate from the field-level `crops` records, which it never touches."""

    __tablename__ = "crop_inventory"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    crop_year = Column(Integer, nullable=False)
    crop = Column(Text, nullable=False)
    grade = Column(Text)
    contract = Column(Boolean)
    unit = Column(Text, nullable=False, default="bu")
    acres = Column(Numeric)
    irrigated = Column(Boolean)
    yield_per_acre = Column(Numeric)
    starting_inventory = Column(Numeric)
    quantity_produced = Column(Numeric)
    landlord_share = Column(Numeric)
    purchases = Column(Numeric)
    sales = Column(Numeric)
    amount_fed = Column(Numeric)
    seed_used = Column(Numeric)
    ending_inventory = Column(Numeric)
    ending_fmv = Column(Numeric)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("ix_crop_inventory_farm_year", "farm_id", "crop_year"),)


class InventoryYearSummary(Base):
    """Per-crop-year totals from the bottom of the AFSC worksheet. One row per farm per year."""

    __tablename__ = "inventory_year_summary"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    crop_year = Column(Integer, nullable=False)
    total_acres_farmed = Column(Numeric)
    crop_share_acres = Column(Numeric)
    unseedable_acres = Column(Numeric)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (UniqueConstraint("farm_id", "crop_year", name="uq_inventory_year_summary_farm_year"),)


class CropNameMap(Base):
    """Editable mapping from an inventory crop name to a field-record crop name, used only by
    the inventory ↔ field-record acres cross-check (e.g. "Spring Wheat" ↔ "Hard Red Spring
    Wheat"). Names are compared case-insensitively; identical names always match."""

    __tablename__ = "crop_name_map"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), index=True)
    inventory_crop = Column(Text, nullable=False)
    record_crop = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("farm_id", "inventory_crop", "record_crop", name="uq_crop_name_map_farm_pair"),
    )
